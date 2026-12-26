"""hyd-dmn MCP: 결정론 판단 엔진(agentsvc)을 도구로 내는 FastMCP 서버, 같은 프로세스에서 수업 neo4j 조회 도구도 함께 낸다.

    docker: NEO4J_URI · NEO4J_AUTH · TSDB_READ_DSN · DAQ_PROFILE · PROCESS_URL · ENTERPRISE_URL · ENTERPRISE_READ_DSN · INGEST_URL   MCP_PORT=8198
    주소  : /mcp        hyd-dmn — 아래 @mcp.tool 전부. 쓰기는 submit_decision · submit_purchase 둘(판단 카드를 process에 올린다, 설비 명령 없음)
            /neo4j/mcp  neo4j  — hydcommon.neo4j_mcp의 읽기 도구 둘(read_neo4j_cypher · get_neo4j_schema)
            /healthz    Neo4j 연결
    neo4j 도구는 예전에 process · 워커가 부를 때마다 파이썬을 새로 띄우는 stdio 서버라 목록 한 번에 1.8~3.6초가 들어 4초 한도를 넘겼다(H-4,
    학생 질문이 「연결 확인 필요」로 끝남). 새 컨테이너를 늘리지 않고(학생 PC 메모리) 이미 떠 있는 이 프로세스가 HTTP로 낸다.
"""
from __future__ import annotations

import json
import os
from contextlib import asynccontextmanager
from typing import Annotated

from fastmcp import FastMCP
from fastmcp.server.dependencies import get_http_headers
from pydantic import Field, StringConstraints

from hydcommon import graphdb, neo4j_mcp
from hydcommon.fabric import CROSS_QUERIES, ENT, TS

from .tools import DmnTools, enveloped

#: 워커가 이번 실행의 연결 설정(.mcp.json headers)에 싣는 process_scope. 2026-10-25 수업 한 바퀴: 모델이 process_scope 를 옮겨 적다
#: 처리 건 UUID 한 글자를 틀려(b43b → b43c) 판단 등록이 409로 거절되고 학생 흐름이 보류됐다 — 헤더가 있으면 모델이 적은 값 대신 쓴다.
SCOPE_HEADER = "x-hyd-process-scope"


def run_scope(given: dict | None) -> dict | None:
    raw = get_http_headers().get(SCOPE_HEADER)
    if not raw:
        return given
    try:
        scope = json.loads(raw)
    except ValueError as exc:
        raise ValueError("실행 헤더의 process_scope가 JSON이 아닙니다") from exc
    if not isinstance(scope, dict):
        raise ValueError("실행 헤더의 process_scope가 객체가 아닙니다")
    return scope


mcp = FastMCP("hyd-dmn", instructions=(
    "유압 설비 공장의 결정론 판단 서비스다. 원인 진단(diagnose)은 후보 원인의 사전 확률 × 실제 증거 가중치로 순위를 매기고, 문서의 진단 규칙 "
    "dec:diagnose-cause(PRIORITY)가 발화하면 그 원인을 1순위로 둔다(진단 규칙이 있는데 하나도 맞지 않으면 원인을 정하지 않고 보류). "
    "조치 판단은 온톨로지 v2의 DMN 결정표 dec:action-candidates(COLLECT) · dec:compliance(COLLECT) · dec:rank-actions(UNIQUE)를 "
    "실제 사실에 대어 같은 입력이면 같은 결과를 낸다. submit_decision은 지금 진단의 1순위 원인으로만 등록한다. "
    "규칙을 임의로 해석하지 말고 이 도구의 결과를 인용하라. "
    "submit_decision·submit_purchase는 판단 카드를 쓰며(process /api/decisions), 설비 명령은 어디서도 나가지 않는다. "
    "FM 없는 원문 구매 SOP는 실제 ERP 부족부품과 Part 범위를 purchase_context/evaluate_purchase로 확인하고 submit_purchase로 제출한다. "
    "Cause/FM을 추정하거나 reference 절차를 실행 후보로 만들지 않는다. 모든 도구는 {result: ok|error, document} 봉투로 답한다."))
tools = DmnTools()
READ = {"readOnlyHint": True, "destructiveHint": False}       # MCP ToolAnnotations — 포털 도구 써 보기는 readOnlyHint=true 만 부른다 (procsvc/mcp_check.py)
WRITE = {"readOnlyHint": False, "destructiveHint": False}     # submit_decision · submit_purchase: process 에 판단 카드를 쓴다(설비 명령 아님)

# 설비 · 이상 패턴은 빈 글을 받지 않는다(그 칸 이름이 든 입력 오류) — 빈 패턴이 진단까지 가서 「원인 지식이 지식 지도에 없어 …매뉴얼을 적재」로
# 엉뚱한 까닭을 냈다(agent 의 규칙 판단 요청과 같은 규칙, 2026-11-24)
Asset = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1), Field(description="설비 코드 (HYD-01 | HYD-02 | HYD-03)")]
Pattern = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1), Field(description="이상 패턴 코드 (예: COOLER_DEGRADATION, PUMP_LEAKAGE, FAN_VIBRATION)")]
Cause = Annotated[str, Field(description="원인 노드 id (cause:… 꼴 — diagnose가 준 causeId를 그대로)")]
FailureMode = Annotated[str, Field(description="고장 유형 노드 id (fm:… 꼴 — diagnose가 준 failureModeId를 그대로)")]
Overrides = Annotated[dict | None, Field(description="가정 실험용 사실 덮어쓰기 (예: {\"plc_mode\": \"REMOTE_MANUAL\"}). 보통 비움")]


@mcp.tool(annotations=READ)
def diagnose(asset: Asset, pattern: Pattern,
             alert_id: Annotated[str | None, Field(description="처리 중인 경보 id (입력의 alert.alertId). 사람 입력 경보(오일 분석 등)는 서버가 이 경보의 입력 결과를 근거로 읽는다. 비우면 그 설비 · 패턴의 처리 중인 사람 입력 경보")] = None) -> dict:
    """원인 진단: 신선도→후보(T1)→증거 SQL→순위(문서 진단 규칙이 고른 원인이 1순위)→SOP/가이드. withheld=true이면 근거 미확인 또는 지지 근거 없음이므로 원인을 임의로 골라 후속 조치 판단을 하지 않는다. 원천/규칙을 확인한 뒤 재조회하거나 사람 확인을 요청한다. Evidence의 PASS/FAIL/UNKNOWN과 오류 근거를 보존한다. 센서 증거 규칙이 없는 원인(사람 입력 패턴)은 사람이 입력한 분석 결과(process 서버 기록)가 증거다."""
    return enveloped(lambda: tools.diagnose(asset, pattern, alert_id))()


@mcp.tool(annotations=READ)
def dmn_rules(decision: Annotated[str | None, Field(description="판단 id로 거르기 (dec:action-candidates 등). 비우면 전체")] = None) -> dict:
    """DMN 결정표의 규칙들: 임계치 검사(TESTS), 출력, 적용 대상, 근거 출처."""
    return enveloped(lambda: tools.dmn_rules(decision))()


@mcp.tool(annotations=READ)
def inputs() -> dict:
    """판단 입력 데이터(InputData)와 그 출처 시스템 · 센서 (어느 사실을 어디서 가져오는가)."""
    return enveloped(lambda: tools.inputs())()


@mcp.tool(annotations=READ)
def gather_facts(asset: Asset, pattern: Pattern, cause: Cause, failure_mode: FailureMode) -> dict:
    """규칙이 검사할 사실을 온톨로지가 정한 출처(시계열 · PLC 상태 · MES 등)에서 실제로 가져온다. 값마다 어디서 어떻게 얻었는지 provenance를 함께 준다."""
    return enveloped(lambda: tools.gather_facts(asset, pattern, cause, failure_mode))()


@mcp.tool(annotations=READ)
def timeseries_schema() -> dict:
    """센서 원천 TimescaleDB의 실제 테이블/열/타입과 최근5분 관측 설비·태그 목록. 먼저 읽고 SQL을 생성한다. 센서 단위/의미는 온톨로지 inputs와 대조한다."""
    return enveloped(tools.timeseries_schema)()


@mcp.tool(annotations=READ)
def timeseries_query(sql: Annotated[str, Field(description="timeseries_schema로 확인한 public.tag_1s/feat_1s/tag_1m 대상 PostgreSQL SELECT. 시간범위·설비·태그를 명시하고 지속 조건에는 관측 간격/누락/신선도를 함께 검사한다.")]) -> dict:
    """에이전트가 생성한 센서 SQL을 실제 읽기 전용 원천에 실행한다. 최대200행/5초. rows 의 한 줄은 {열: 값}이고, 큰 결과는 columns 차례의 값 목록이다. 빈 결과는 정상0행이며 조건 불일치·미관측은 쿼리 의미에 따라 구분한다. 쓰기/원천 밖/미허용 함수는 거절한다."""
    return enveloped(lambda: tools.timeseries_query(sql))()


@mcp.tool(annotations=READ)
def evaluate_cards(asset: Asset, pattern: Pattern, cause: Cause, failure_mode: FailureMode, overrides: Overrides = None,
                   detail_option: Annotated[str | None, Field(description="카드 하나의 전체 근거(순위 근거 · 득실 평가 · 단계 · 예측 맥락)가 필요할 때 그 카드 id 또는 SOP ID. 보통 비움")] = None) -> dict:
    """후보 선택 → 규정 판정(제외 · 감점 · 경고) → 예측 · BSC 상충 · 선례 → 순위. 제출하지 않는다 (task:candidates · task:compliance 용).
    outcome · notice가 후보 0개 · 전부 제외 · 가드레일 거절을 밝힌다. id(EVAL-)는 저장되지 않으며 decision_id가 아니다. 계산 오류는 오류 봉투다."""
    return enveloped(lambda: tools.evaluate_cards(asset, pattern, cause, failure_mode, overrides, detail_option))()


@mcp.tool(annotations=READ)
def read_evaluation_evidence(evidence_ref: Annotated[str, Field(description='평가 응답의 evidence_ref. 평가 ID로 대체할 수 없음')],
                             field: Annotated[str, Field(description='rankingEvidence, tradeoffEvaluation, steps, forecastContext, facts, precedent, selectedBy 또는 provenance. facts는 option=null이면 전체 평가 원천 사실, 카드 지정이면 해당 카드 사실')],
                             option: Annotated[str | None, Field(description='같은 평가의 카드 id 또는 SOP ID. provenance는 생략 가능')] = None,
                             offset: Annotated[int, Field(ge=0, description='처음은 0, 이어 읽기는 직전 next_offset')] = 0) -> dict:
    """같은 평가 시점의 전체 근거를 JSON 문자열 조각으로 읽는다. next_offset이 null일 때 끝이며 조각을 순서대로 합치면 원래 JSON이다.
    재계산·제출·실행하지 않는다. 만료/없는 참조는 오류다. 최신 판단에는 새 평가가 필요하다."""
    return enveloped(lambda: tools.read_evaluation_evidence(evidence_ref, option, field, offset))()


@mcp.tool(annotations=READ)
def forecast_actions(asset: Asset, actions: Annotated[list[dict], Field(description="검토할 원자 조치 목록: kind=command, code, value. 예: FAN_SET=100, LOAD_SET=80")],
                     horizon_s: Annotated[float, Field(description="예측할 시뮬레이션 시간(초)", gt=0, le=86400)] = 900) -> dict:
    """현재 설비의 명시된 모델 입력으로 조치 후 온도·압력·진동을 예측한다. 입력/가정/범위/인터록 가능성을 반환한다. 실행·승인·카드 제출은 하지 않으며 미지원 모델/조치/오래된 입력이면 오류다."""
    return enveloped(lambda: tools.forecast_actions(asset, actions, horizon_s))()


@mcp.tool(annotations=WRITE)
def submit_decision(asset: Asset, pattern: Pattern, cause: Cause, failure_mode: FailureMode,
                    incident: Annotated[str, Field(description="이 인스턴스의 Incident id (task.json inputs.incident)")],
                    alert_id: Annotated[str | None, Field(description="경보 id")] = None, overrides: Overrides = None,
                    process_scope: Annotated[dict | None, Field(description="context/task.json의 process_scope 객체를 그대로 전달: tenant/instance/workitem/generation/version/consumer")] = None) -> dict:
    """순위를 매긴 조치 카드 묶음을 process에 제출한다 (사람이 고를 카드). 쓰기 도구(구매는 submit_purchase). 돌려준 id가 decision_id 다.
    센서 경보는 지금 원인 진단의 1순위 원인(diagnose의 top_cause · failure_mode)으로만 등록한다 — 진단이 보류면 등록하지 않는다.
    process가 등록을 거절했거나(사유 포함) 연결 실패 · 후보 0개 · 가드레일 거절이면 성공이 아니라 오류 봉투다.
    돌려주는 것은 evaluate_cards와 같은 카드 비교 칸(카드마다 규정 판정)이다."""
    return enveloped(lambda: tools.submit_decision(asset, pattern, cause, failure_mode, incident, alert_id, overrides, run_scope(process_scope)))()


@mcp.tool(annotations=READ)
def business_causes(asset: Asset, pattern: Pattern) -> dict:
    """정기 정비 도래 경보(PM_DUE)의 원인 후보 — 센서 증상이 없어 diagnose 대신 쓴다. 이 설비의 고장 가운데 정비가 막는(PREVENTED_BY) 고장의 원인.
    돌려준 top_cause · failure_mode를 evaluate_cards · submit_decision에 넘긴다. 재고 기준 이탈(SPARE_BELOW_MIN)은 원인이 아니라
    부품이 근거라 purchase_context · evaluate_purchase · submit_purchase를 쓴다."""
    return enveloped(lambda: tools.business_causes(asset, pattern))()


@mcp.tool(annotations=READ)
def purchase_context(asset: Asset, part_no: Annotated[str, Field(description='실제 ERP 재주문점 아래 부품 번호')]) -> dict:
    """FM 없는 원문 구매 SOP의 명시 Part 범위·참고/실행 절차를 읽는다. Cause/FM을 추정하지 않는다."""
    return enveloped(lambda: tools.purchase_context(asset, part_no))()


@mcp.tool(annotations=READ)
def evaluate_purchase(asset: Asset, part_no: Annotated[str, Field(description='실제 ERP 부족부품 번호')], overrides: Overrides = None,
                      detail_option: Annotated[str | None, Field(description='상세 근거를 볼 카드 id 또는 SOP ID')] = None) -> dict:
    """명시 Part 범위의 실행 구매 SOP만 계산한다. 조회/계산이며 ERP 발주·메일 발송을 하지 않는다."""
    return enveloped(lambda: tools.evaluate_purchase(asset, part_no, overrides, detail_option))()


@mcp.tool(annotations=WRITE)
def submit_purchase(asset: Asset, part_no: Annotated[str, Field(description='실제 ERP 부족부품 번호')],
                    incident: Annotated[str, Field(description='현재 처리 건 incident id')], alert_id: str | None = None,
                    process_scope: Annotated[dict | None, Field(description='현재 task.json의 process_scope 원문')] = None) -> dict:
    """원문 구매 카드의 판단 결과만 process에 제출한다. 실제 ERP/입고 효과는 사람 승인 뒤 시스템이 수행한다."""
    return enveloped(lambda: tools.submit_purchase(asset, part_no, incident, alert_id, run_scope(process_scope)))()


@mcp.tool(annotations=READ)
def precedents(failure_mode: FailureMode) -> dict:
    """같은 고장 유형에서 사람이 과거에 고른 카드(DecisionCase) 통계. 지금 지식에 있는 선례만 센다 — 승인해도 늘지 않는다."""
    return enveloped(lambda: tools.precedents(failure_mode))()


@mcp.tool(annotations=READ)
def tradeoffs(skill_ids: Annotated[list[str], Field(description="스킬 id 목록")]) -> dict:
    """스킬 → 첫 BSC 지표까지 개별 경로/관계/소유자/원문 조건과 명시 조건식. 목록만으로 조건이 참이라고 가정하지 않는다. evaluate_cards의 tradeoffEvaluation이 현재 사실/후보 예측으로 TRUE/FALSE/UNKNOWN을 판정한다."""
    return enveloped(lambda: tools.tradeoffs(skill_ids))()


@mcp.tool(annotations=READ)
def fabric_query(asset: Asset,
                 query: Annotated[str, Field(description="asset(설비 하나로 두 원천의 연결된 값 합치기) | " + " | ".join(
                     f"{k}({v['title']})" for k, v in CROSS_QUERIES.items()) + " | sql(원천별 SELECT 직접 작성)")] = "asset",
                 limit: Annotated[int, Field(description="원천 조회마다 최대 행 수 (1~200)", ge=1, le=200)] = 50,
                 sql: Annotated[dict | None, Field(description=f"query=sql 일 때만: {{'{ENT}': 'ent 스키마 SELECT', '{TS}': 'tag_1s/feat_1s/tag_1m SELECT'}}. "
                                                               "%(asset)s로 설비 코드를 받는다. 쓰기 · 다른 스키마 · 다중 문장은 연결 전에 거절")] = None) -> dict:
    """데이터 패브릭(읽기 전용): 업무 DB(Supabase ent: 주문 · 계약 · 정비 · 품질)와 시계열 DB(TimescaleDB: 센서 1초 기록)를 한 질문으로 묶는다. 값마다 출처(원천 · 표 · 열 · 조건 · 실행 SQL · 관측 시각)를 준다. parts 의 rows 한 줄은 {열: 값}이고, 큰 결과는 columns 차례의 값 목록이다. 한 원천이 실패하면 partial=true와 그 사유, 둘 다 실패하면 error. 전용 읽기 계정 · 읽기 전용 트랜잭션 · 5초 · 행 제한."""
    return enveloped(lambda: tools.fabric_query(asset, query, limit, sql))()


@mcp.custom_route("/healthz", methods=["GET"])
async def healthz(_request):
    from starlette.responses import JSONResponse
    h = tools.health()
    return JSONResponse({"ok": h["neo4j"], **h}, status_code=200 if h["neo4j"] else 503)


#: 수업 neo4j 조회 도구(tenants.mcp 의 neo4j = http://dmn-mcp:8198/neo4j/mcp). 드라이버는 hydcommon.graphdb 한 곳에서 연다.
NEO4J_PATH = "/neo4j"
neo4j_tools = neo4j_mcp.create_server(graphdb.connect(asynchronous=True), database=os.getenv("NEO4J_DATABASE", "neo4j"))


def app():
    """두 MCP 앱을 한 ASGI 앱으로: hyd-dmn은 /mcp · /healthz, neo4j는 /neo4j/mcp. 두 앱의 세션 관리자(lifespan)를 함께 켠다."""
    from starlette.applications import Starlette
    from starlette.routing import Mount
    dmn, neo = mcp.http_app(path="/mcp"), neo4j_tools.http_app(path="/mcp")

    @asynccontextmanager
    async def lifespan(parent):
        async with dmn.lifespan(parent), neo.lifespan(parent):
            yield
    return Starlette(routes=[Mount(NEO4J_PATH, app=neo), Mount("/", app=dmn)], lifespan=lifespan)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app(), host="0.0.0.0", port=int(os.getenv("MCP_PORT", "8198")), ws="none")
