"""L8 action-card decision (IO side of cards.py), traced step by step like the guide-card run.

ontology (T3 DMN rules) -> inputs (InputData -SOURCED_FROM-> System | Sensor) -> facts (TSDB · process · MES, 이 판단이 쓰는
변수만 — cards.needed_variables) -> candidates (dec:action-candidates) -> compliance (dec:compliance) -> forecasts · BSC trade-offs ·
precedents -> rank (dec:rank-actions) -> guardrail -> submit (dmn-mcp 의 submit_decision · submit_purchase 만: POST process
/api/decisions — 에이전트의 유일한 쓰기, 승인 대기 카드 등록).

원천 읽기가 실패하면 판단은 그 자리의 까닭으로 실패한다(FactUnavailable — 어느 판단 변수 · 어느 원천 · 왜). 값 없음(None)으로 바꿔
뒤 검사가 엉뚱한 까닭을 말하게 하지 않는다(검진 H-8). 원천이 값을 주지 않은 것(빈 칸)만 「미확인」으로 규칙에 간다.
"""
from __future__ import annotations

import json
import logging
import math
import os
import secrets
import threading
import urllib.error
import urllib.request
from datetime import datetime, timezone

from . import card as cardlib, cards, guardrail
from hydcommon import graphdb
from hydcommon.timeutil import KOREA
from hydcommon.words import josa, particle
from hydcommon.maintenance_policy import PM_PATTERN
from hydcommon.skill_scope import PURCHASE_PATTERN
from .tools import mcp_ent
from .tools.physical import binding, is_physical, read_physical, read_physical_fact

log = logging.getLogger("agent.decide")
PROCESS_URL = os.getenv("PROCESS_URL", "http://process:8080")
# C2 (확정 2026-10-09): 업무 경보 시나리오의 판단 입력 — 온톨로지 InputData 의 변수 이름(scenario_structure.cypher) 그대로.
#   B 정기 정비: CMMS 정기 정비 계획 · 운전시간 계수기 한 행(GET /cmms/pm_status — ent.pm_status)
#   C 예비품 구매: ERP 예비품 재고(GET /erp/spare_stock) — 구매 판단이 명시한 부품(재주문점 아래)의 한 행
CMMS_PM_FACTS = ("hours_since_pm", "hours_at_next_window", "hours_at_following_window", "pm_crew_available", "spare_available")
ERP_SPARE_FACTS = ("spare_gap", "need_qty", "need_by_days")
SENSOR_TAGS = {"ts1": "TS1", "ce": "CE", "ps1": "PS1", "fs1": "FS1", "vs1": "VS1", "load": "LoadSP"}
MAX_APPROVAL_FACT_AGE_S = 15.0       # 승인 · 예측에 쓰는 설비 값의 최대 나이(벽시계 초) — 환경 변수 손잡이를 두지 않는다(아무도 주지 않았다)


class FactUnavailable(RuntimeError):
    """판단 변수를 원천에서 읽지 못했다 — 문장은 학생이 읽는다(무엇 · 어디 · 왜 · 다시 시도). variable · source 는 기록용.
    transient: 곧 풀릴 수 있는 까닭(값이 아직 없음 · 낡음 · 원천에 닿지 못함 · 원천의 5xx)인가. 그럴 때만 부른 쪽이 같은 인자로 다시 부를 만하다 —
    계약 위반 · 지식 결함은 다시 불러도 같다(판단 기록의 retryable → 판단 도구의 error_kind UNAVAILABLE)."""

    def __init__(self, variable: str, name: str | None, source: str | None, reason: str, *, transient: bool = False):
        self.variable, self.source, self.transient = variable, source, transient
        super().__init__(f"판단 사실 {josa(f'「{name or variable}」', '을')} 원천({source or '출처 미상'})에서 읽지 못해 판단을 멈췄습니다 — {reason}")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


ID_KINDS = ("DEC", "EVAL")
#: Which service minted a decision id. The agent service (main.py) and dmn-mcp (DmnTools) each keep their own registry and
#: post to the same process decision book, so the id says which one it came from.
ID_SERVICES = ("agent", "mcp")


class DecisionRegistry:
    """판단 id 를 만든다(서비스 이름 + 순번 + 48비트). 판단 기록은 보관하지 않는다 — 저장된 판단의 정본은 process 의 판단 장부이고,
    이 서비스 안의 사본(최근 200건)은 읽는 곳이 없이 메모리만 차지했다(검진 G1-15)."""

    def __init__(self, service: str = "agent"):
        if service not in ID_SERVICES:
            raise ValueError(f"판단 id를 만드는 서비스는 {', '.join(ID_SERVICES)} 중 하나입니다 (받은 값: {service!r})")
        self.service = service
        self._lock = threading.Lock()
        self._seq = 0

    def new_id(self, kind: str) -> str:
        """kind: DEC = process 에 제출해 저장되는 판단(GET /api/decisions/{id}), EVAL = 제출하지 않는 읽기 평가(evaluate_cards · 가정 실험).
        라이브 3차: 읽기 평가도 DEC- id 를 받아 처리 기록에 '저장되지 않은 판단 id'(GET 404)가 판단처럼 보였다.
        2026-10-23 검수: `{kind}-MMDD-{seq}-{2바이트}` 는 서비스 · 재시작마다 seq 가 1부터 다시 시작하고, process 판단 장부(book)는
        재시작 뒤에도 남는다. 같은 날 같은 seq 면 4자리 16진수(65,536가지)로만 갈려, 새 판단이 409(다른 작업 · 세대) 또는
        legacy 경로의 duplicate 응답(옛 판단을 돌려주고 새 카드는 저장 안 됨)이 됐다. 서비스 이름과 12자리 16진수(48비트)를 붙인다."""
        if kind not in ID_KINDS:
            raise ValueError(f"판단 기록 id 종류는 {', '.join(ID_KINDS)} 중 하나입니다 (받은 값: {kind!r})")
        with self._lock:
            self._seq += 1
            return f"{kind}-{datetime.now(KOREA):%m%d}-{self.service}-{self._seq:03d}-{secrets.token_hex(6)}"      # 한국 날짜(사건 번호와 같은 규칙 — procsvc.machine.new_incident_id)


def _get_json(url: str, timeout: float = 5.0) -> dict:
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.loads(r.read())


class SubmitRefused(RuntimeError):
    """The process service refused the decision — carries its status and reason (FastAPI `detail`)."""


def submit(payload: dict) -> dict:
    req = urllib.request.Request(f"{PROCESS_URL}/api/decisions", data=json.dumps(payload, ensure_ascii=False).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            res = json.loads(r.read())
    except urllib.error.HTTPError as e:
        # 2026-10-23 live: only "HTTP Error 409: Conflict" reached the agent and the case record — the reason the process gave was dropped.
        body = e.read().decode("utf-8", "replace")
        try:
            detail = json.loads(body).get("detail", body)
        except ValueError:
            detail = body
        refused = SubmitRefused(f"흐름 엔진(process)이 판단 등록을 거절했습니다 (HTTP {e.code}): {detail}"[:600])
        refused.status = e.code
        raise refused from e
    # 2026-10-23 검수: process 는 같은 작업 · 세대(process_scope)의 판단이 이미 장부에 있으면 새 카드를 저장하지 않고 그 판단을
    # `duplicate: true` 로 돌려준다(procsvc/main · decisions). 이 판단 id 는 방금 새로 만든 것이라, 그 응답은 이 작업 · 세대에 앞선 판단이
    # 있다는 뜻이다 — id 가 겹친 것이 아니다(검진 G1-11).
    if not isinstance(res, dict) or res.get('id') != payload['id'] or res.get('duplicate'):
        refused = SubmitRefused('흐름 엔진(process)이 이 판단을 새로 저장하지 않았습니다: 이 단계의 이번 차수에는 이미 등록한 판단이 있습니다 '
                                f"({res.get('id') if isinstance(res, dict) else '-'}) — 새 판단은 「다시 수행」이나 새 처리 건에서 냅니다"[:600])
        refused.status = 409
        raise refused
    return res


def source_time(response: dict, asset: str) -> dict:
    """A085 (R05, meeting L75~79): when a business fact was read, and the source's own time for the asset's row when the
    source gives one (records[].updated_at). A source without row times is recorded as such — never filled in."""
    stamps = sorted(str(r['updated_at']) for r in response.get('records') or []
                    if isinstance(r, dict) and r.get('asset') in (asset, None) and r.get('updated_at'))
    return {'observed_at': _now(), 'source_as_of': stamps[-1] if stamps else None,
            'source_time': 'record updated_at' if stamps else '이 원천은 기록마다의 시각을 주지 않습니다'}


def gather_facts(inputs: list[dict], asset: str, known: dict, tsdb, *, variables=None, strict: bool = False) -> tuple[dict, list[dict]]:
    """Fetch the InputData facts, each from the source the ontology names for it.
    known: facts the caller already has (pattern, cause, failure_mode, alert evidence, purchase part). variables: the judgment
    variables to read (cards.needed_variables — a decision reads only what its rules · policy test); None = every declared
    InputData (dmn-mcp 의 gather_facts 도구 — 그 도구의 목적이 「판단 사실 전부 보기」다). Returns (facts, provenance).
    A source that cannot be read raises FactUnavailable with its reason — never a silent None (H-8)."""
    facts, prov = dict(known), []
    plant = erp = qms = pm = spare = None
    identities = {}
    for item in inputs:
        identities.setdefault(item['variable'], set()).add(json.dumps(binding(item), sort_keys=True))
    for i in inputs:
        var, src, kind = i["variable"], i["source"], i["sourceKind"]
        if variables is not None and var not in variables:
            continue
        row = {"variable": var, "name": i["name"], "source": src, "sourceName": i["sourceName"], "represents": i.get("representsName")}
        physical = is_physical(i)
        if physical:
            row['binding'] = binding(i)
        try:
            if len(identities[var]) != 1:
                raise ValueError(f'지식 그래프에 판단 변수 {var}의 출처 정의(InputData)가 여러 개라 어느 것을 읽을지 정할 수 없습니다 — 지식 작성자가 하나로 정리해야 합니다')
            if physical:
                if not src:
                    raise ValueError('지식에 이 값이 업무 DB의 어느 열인지는 적혀 있는데 어느 시스템의 것인지(SOURCED_FROM)가 없습니다')
                if i.get('sourceState') not in (None, 'OK'):
                    # A087: the business DDL changed under this binding (column gone or meaning changed) — never read it
                    raise ValueError(f"업무 DB의 열이 지식에 적힌 것과 달라({i['sourceState']}) 판단에 쓰지 않습니다"
                                     f" (지식 {i.get('sqlType')}, 지금 {i.get('sourceLiveType') or '없음'}). 「지식 › 데이터 원천」에서 표 정의(DDL)를 다시 적재하세요")
                facts[var], anchor = read_physical_fact(i, asset) if i.get('derive') else (read_physical(i, asset), None)
                row.update(value=facts[var], how='업무 DB에서 이 설비의 한 행' + (' (시각 칸을 지금부터 남은 시간으로 바꿈)' if i.get('derive') else ''),
                           observed_at=_now(), **({'anchor': anchor} if i.get('derive') else {}))
            elif var in facts and facts[var] is not None:
                row.update(value=facts[var], how="경보 · 진단에서 이미 정해진 값")
            elif kind == "Sensor" or var in SENSOR_TAGS and src in ("sys:scada",):
                tag = i.get("tag") or SENSOR_TAGS.get(var)
                v, age = tsdb.latest(asset, tag)
                row['age_seconds'] = age
                if strict and (age is None or not -2 <= age <= MAX_APPROVAL_FACT_AGE_S):
                    raise ValueError(f'센서 {tag} 최신값이 ' + ('없습니다' if age is None else f'{age:.0f}초 전 값입니다')
                                     + f' — 승인 검사는 {MAX_APPROVAL_FACT_AGE_S:g}초 이내 값만 씁니다')
                facts[var] = None if v is None else round(v, 3)
                row.update(value=facts[var], how=f"설비 센서 「{i.get('name') or tag}」 최신값({age:.0f}초 전)" if v is not None else f"설비 센서 「{i.get('name') or tag}」 값 없음")
            elif src == "sys:scada" and var in ("plc_mode", "plc_state"):
                if plant is None:
                    plant = _get_json(f"{PROCESS_URL}/api/plant/{asset}/status")
                if strict:
                    observed = datetime.fromisoformat(str(plant.get('t') or '').replace('Z', '+00:00'))
                    if observed.tzinfo is None:
                        raise ValueError('PLC 상태 시각에 시간대가 없습니다')
                    age = (datetime.now(timezone.utc) - observed).total_seconds()
                    row.update(age_seconds=age, observed_at=plant['t'])
                    if not -2 <= age <= MAX_APPROVAL_FACT_AGE_S:
                        raise ValueError(f'PLC 상태가 {age:.0f}초 전 값입니다 — 승인 검사는 {MAX_APPROVAL_FACT_AGE_S:g}초 이내 값만 씁니다')
                facts[var] = plant.get("mode" if var == "plc_mode" else "state")
                row.update(value=facts[var], how="PLC 운전 상태 최신값")
            elif src == "sys:historian" and var == "fan100_hours":
                if strict:
                    _, age = tsdb.latest(asset, 'FanSpeedSP')
                    row['age_seconds'] = age
                    if age is None or not -2 <= age <= MAX_APPROVAL_FACT_AGE_S:
                        raise ValueError('팬 운전 이력의 최신 수집을 확인할 수 없습니다')
                from .forecasting import stack_time_scale
                scale = stack_time_scale()
                facts[var] = tsdb.fan100_hours(asset, time_scale=scale)
                row.update(value=facts[var], time_scale=scale,
                           how=f"팬 99 % 이상 연속 운전 시간(설비 시간 = 실제 시간 × 배속 {scale:g} — 관측이 없으면 미확인)")
            elif src == "sys:mes" and var == "order_due_h":
                mes = mcp_ent.fetch("/mes/orders?asset={asset}", asset)
                facts[var] = (mes.get("facts") or {}).get("due_in_h")
                # A086: the hours are computed from the MES due date at read time; the due date itself is the business record
                row.update(value=facts[var], how="MES 생산오더 납기까지 남은 시간 (납기 일시 기준, 조회 시각에 계산)",
                           anchor=(mes.get("facts") or {}).get("due_at"), **source_time(mes, asset))
            elif src == 'sys:mes' and var == 'production_running':
                mes = mcp_ent.fetch('/mes/orders?asset={asset}', asset)
                rows = mes.get('records')
                if not isinstance(rows, list) or any(not isinstance(r, dict) or not isinstance(r.get('status'), str) for r in rows):
                    raise ValueError('MES 응답에 생산 오더의 상태가 없습니다')
                facts[var] = any(r.get('asset') == asset and r['status'] == 'RUNNING' for r in rows)
                row.update(value=facts[var], how='MES 현재 설비 생산 오더가 생산 중(RUNNING)인가', **source_time(mes, asset))
            elif src == "sys:erp" and var in ("order_penalty_per_h", "order_customer_tier"):
                # 회의 L385~404: 납기 상충은 설비 상태만이 아니라 계약(지연 보상 · 고객 등급)을 같이 봐야 판단된다
                if erp is None:
                    erp = mcp_ent.fetch("/erp/contract?asset={asset}", asset)
                facts[var] = (erp.get("facts") or {}).get("penalty_per_h" if var == "order_penalty_per_h" else "customer_tier")
                row.update(value=facts[var], how="ERP 계약 조건 (지연 시 시간당 보상 · 고객 등급)", **source_time(erp, asset))
            elif src == "sys:qms" and var in ("hot_lot_claim", "hot_lot_qty"):
                if qms is None:
                    qms = mcp_ent.fetch("/qms/lots?asset={asset}", asset)
                lots = qms.get("facts") or {}
                qty = lots.get("auto_qty")
                if not isinstance(qty, (float, int)) or isinstance(qty, bool) or qty < 0:
                    facts[var] = None
                else:
                    facts[var] = qty if var == "hot_lot_qty" else (lots.get("auto_claim") if qty > 0 else 0)
                row.update(value=facts[var], how="QMS에 지난 근무 때 고온으로 기록된 출하 대기 로트 (OEM 클레임 위험)", **source_time(qms, asset))
            elif src == "sys:cmms" and var == "standby_ready":
                cmms = mcp_ent.fetch('/cmms/history?asset={asset}', asset)
                value = (cmms.get('facts') or {}).get('standby_ready')
                facts[var] = value if type(value) is bool else None
                row.update(value=facts[var], how='CMMS 설비별 예비 펌프 준비 상태 (값이 없으면 미확인)', **source_time(cmms, asset))
            elif src == "sys:cmms" and var in CMMS_PM_FACTS:
                if pm is None:
                    pm = mcp_ent.fetch('/cmms/pm_status?asset={asset}', asset)
                    facts.setdefault("windows_by_variable", pm_windows(pm.get('facts') or {}))
                    pmfacts = pm.get('facts') or {}
                    facts.update(existing_pm_order=pmfacts.get('existing_pm_order'),
                                 pm_planned_wo=pmfacts.get('pm_planned_wo'), pm_cycle=pmfacts.get('pm_cycle'),
                                 pm_limit_hours=(pmfacts.get('pm_interval_h') * (1 + pmfacts.get('pm_tolerance_pct') / 100)
                                     if type(pmfacts.get('pm_interval_h')) in (int, float) and type(pmfacts.get('pm_tolerance_pct')) in (int, float) else None))
                facts[var] = (pm.get('facts') or {}).get(var)
                row.update(value=facts[var], how='CMMS 정기 정비 계획 · 운전시간 계수기 (예정된 정비 시간까지의 운전시간 · 인원 · 정비 키트 재고)',
                           **source_time(pm, asset))
            elif src == "sys:erp" and var in ERP_SPARE_FACTS:
                if spare is None:
                    if not known.get('purchase_part_no'):
                        raise ValueError('구매할 부품이 정해지지 않은 판단이라 ERP 예비품 재고를 읽지 않습니다 — 예비품 구매 판단(submit_purchase · '
                                         'evaluate_purchase)은 부족 부품 번호를 명시합니다')
                    spare = spare_facts(asset, known['purchase_part_no'])
                    facts.update({k: spare.get(k) for k in ("spare_part_no", "spare_quotes", "need_qty", "need_by_days") if k not in facts})
                facts[var] = spare.get(var)
                row.update(value=facts[var], how=f"ERP 예비품 재고 {spare.get('spare_part_no')} (가용 = 실물 − 예약 + 입고 예정, 재주문점 · 목표 · 필요일)",
                           observed_at=_now())
            elif src in ("sys:agent", "sys:scm", "sys:process", "sys:cep"):
                row.update(value=facts.get(var), how="조치 후보마다 따로 계산합니다" if facts.get(var) is None else "경보나 판단에서 정해진 값")
            else:
                # 여기까지 온 입력: 물리 출처(업무 DB 의 표 · 열)가 없고, 위의 기본 제공 갈래(센서 · PLC · 기본 업무 시스템 값)에도 없다
                raise ValueError(f"판단 입력 「{i.get('name') or var}」({var}, 출처 {i.get('sourceName') or src or '없음'})을 읽을 길이 없습니다 — "
                                 '판단 서비스는 업무 DB의 어느 표 · 열에서 읽는지가 정해진 입력만 읽습니다. 지식 › 데이터 원천에서 그 값이 든 표 정의(DDL)를 '
                                 '적재하면 표 · 열이 이어진 입력이 만들어집니다. 그렇게 만든 입력이 아니면 이 판단에서 이 입력을 빼야 합니다')
        except FactUnavailable:
            raise
        except mcp_ent.SourceUnavailable as e:
            raise FactUnavailable(var, i.get('name'), i.get('sourceName') or src, str(e), transient=e.transient) from e
        except (OSError, urllib.error.URLError) as e:
            raise FactUnavailable(var, i.get('name'), i.get('sourceName') or src,
                                  f'원천에 닿지 못했습니다({type(e).__name__}: {str(e)[:160]}) — 잠시 뒤 다시 시도하세요', transient=True) from e
        except Exception as e:  # noqa: BLE001 — 계약 위반 · 지식 결함도 그 변수의 까닭으로(조용히 None 으로 두지 않는다)
            fact = graphdb.unreached_fact(e)      # 지식 그래프가 늦거나 끊긴 것은 곧 풀릴 수 있다 — 결함과 가른다
            raise FactUnavailable(var, i.get('name'), i.get('sourceName') or src, fact or str(e)[:300] or type(e).__name__,
                                  transient=fact is not None) from e
        prov.append(row)
    return facts, prov


def pm_windows(row: dict) -> dict:
    """C3: 정기 정비 판단 변수 → 그 변수가 가리키는 예정된 정비 시간(CMMS ent.pm_status 한 행). 카드가 고른 시점을 작업지시에 싣는 데 쓴다
    (cards.option_window). 창 id 가 없으면 빼서, 모르는 창을 지어내지 않는다."""
    out = {}
    for var, key, name in (("hours_at_next_window", "night_window", "이번 예정된 정비 시간"),
                           ("hours_at_following_window", "following_window", "그다음 예정된 정비 시간")):
        if row.get(f"{key}_id"):
            out[var] = {"id": row[f"{key}_id"], "starts_at": row.get(f"{key}_at"), "name": name}
    return out


def pm_context(asset):
    """Actual all-asset counters and all-part availability; no master values inferred."""
    response=mcp_ent.fetch('/cmms/pm_status',asset)
    stock=mcp_ent.fetch('/erp/spare_stock',asset)
    rows=response.get('records');parts=stock.get('records')
    if not isinstance(rows,list) or not isinstance(parts,list):
        raise ValueError('정비 시스템(CMMS)의 설비별 정비 상태나 ERP의 재고 목록을 받지 못했습니다')
    return dict(asset=asset,records=rows,parts=parts,source='CMMS/ERP',
                observed_at=_now(),source_as_of=response.get('as_of'))


def spare_facts(asset: str, part_no: str) -> dict:
    """C 판단의 재고 사실: 구매 판단이 명시한 부품(재주문점 아래)의 한 행과 그 부품의 공급사 견적
    (spare_quotes: 공급사 → 단가 · 리드타임 · 불량률 · AVL — 카드마다 발주 금액 · 납기 여유를 계산하는 데 쓴다, cards.candidate_facts).
    부품을 고르지 않는다 — 예전의 「재주문점 아래 첫 부품, 없으면 P-PMP-SEAL」은 판단과 무관한 부품을 근거에 실었다(검진 G1-24)."""
    if not isinstance(part_no, str) or not part_no:
        raise ValueError('ERP 예비품 재고는 구매할 부품 번호가 있어야 읽습니다')
    stock = mcp_ent.fetch('/erp/spare_stock', asset)
    rows = [r for r in stock.get('records') or [] if isinstance(r, dict)]
    matches = [r for r in rows if r.get('part_no') == part_no and r.get('below_reorder_point')]
    if len(matches) != 1:
        raise ValueError(f'ERP 재고에서 {part_no}의 재주문점 이탈 행을 ' + ('찾지 못했습니다 — 지금은 재주문점 아래가 아닙니다' if not matches
                                                                   else f'{len(matches)}개 찾아 하나로 정할 수 없습니다'))
    row = matches[0]
    quotes = {}
    for q in (mcp_ent.fetch(f'/scm/quotes?part={part_no}', asset).get('records') or []):
        quotes[q['supplier']] = {k: q.get(k) for k in ('price', 'lead_d', 'fail_rate', 'avl', 'name')}
    return {'spare_part_no': part_no, 'spare_gap': row.get('spare_gap'), 'need_qty': row.get('need_qty'),
            'need_by_days': row.get('need_by_days'), 'spare_quotes': quotes}


def check_overrides(inputs: list[dict], overrides: dict | None) -> dict:
    """가정 실험(읽기 전용)에서 사람이 바꿔 넣는 사실: 지식에 있는 판단 변수만, 그 변수의 형식(typeRef)으로. 음수 시간 · 형식이 다른 값을
    그대로 규칙에 넣어 「한국어로 답했으니 통과」가 되던 빈틈(검진 G5a-7 ③)을 여기서 거절한다."""
    out = {}
    declared = {i['variable']: i for i in inputs}
    for key, value in (overrides or {}).items():
        item = declared.get(key)
        if item is None:
            raise ValueError(f'바꿔 넣을 수 없는 사실입니다: {key} — 지식 그래프의 판단 입력(InputData) 변수만 바꿀 수 있습니다')
        kind, name = item.get('typeRef'), item.get('name') or key
        if kind == 'number':
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ValueError(f'「{name}」에는 숫자를 넣습니다(받은 값: {value!r})')
            if value < 0 and (key.endswith(('_h', '_hours', '_qty', '_days')) or key.startswith(('hours_', 'hot_lot_'))):
                raise ValueError(f'「{name}」{particle(name, "은")} 시간 · 수량이라 음수일 수 없습니다(받은 값: {value:g})')
        elif kind == 'boolean':
            if type(value) is not bool:
                raise ValueError(f'「{name}」에는 참 · 거짓을 넣습니다(받은 값: {value!r})')
        elif kind in ('string', 'enum'):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f'「{name}」에는 비어 있지 않은 글을 넣습니다(받은 값: {value!r})')
        else:
            raise ValueError(f'「{name}」의 형식({kind})은 가정 실험에서 바꿀 수 없습니다')
        out[key] = value
    return out


def judgment_variables(dmn, skills, known, pattern, purchase) -> set[str]:
    """이 판단이 원천에서 읽을 변수: 규칙 · 정책이 시험하는 것(cards.needed_variables) + 엔진이 그 패턴에서 쓰는 업무 사실."""
    need = cards.needed_variables(dmn, skills, known)
    if pattern == PM_PATTERN:
        need |= set(CMMS_PM_FACTS)                   # hydcommon.maintenance_plan 이 정비 계획을 이 사실로 짠다
    if purchase:
        need |= set(ERP_SPARE_FACTS)                 # 총비용 비교의 필요 수량 · 필요일
    return need


def knowledge_of(dmn, skills, cand_ids, tradeoffs) -> dict:
    """한 판단을 계산한 지식 {rules: 규칙 id, candidates: 조치 후보 id, digest: 그 내용의 지문}. 지문은 판단을 정하는 내용만 잰다 — 규칙의 조건(변수 ·
    비교 · 기준값) · 효과 · 감점 · 순위식 · 가리키는 조치, 조치 후보의 종류 · 관계 · 원자 조치와 값 · 승인 역할 · 정책, 성과 지표 경로. 설명 글과 출처
    (문서 판본 id 는 PC 마다 다르다)는 넣지 않는다. 목록(id)만으로는 같은 규칙의 기준값을 고친 지식을 가리지 못한다 — 두 판단의 지문이 같으면 그 차이는
    지식이 아니라 설비 · 업무 상태에서 온 것이다. 지문으로 무엇을 하는지는 쓰는 쪽(워커 ai_replay.decision_gap · check_decision)이 정한다."""
    import hashlib

    def policy(value):
        # 절차의 정책(JSON 글)에서 원문 인용 자리(anchor · …_anchor — 문서 판본 id 가 들어 PC 마다 다르다)를 뺀 내용
        if isinstance(value, str):
            try:
                value = json.loads(value)
            except ValueError:
                return value
        if isinstance(value, dict):
            return {k: policy(v) for k, v in value.items() if k != 'anchor' and not k.endswith('_anchor')}
        return [policy(v) for v in value] if isinstance(value, list) else value

    def rule(r):
        return {'decision': r.get('decision'), 'hitPolicy': r.get('hitPolicy'), 'effect': r.get('effect'), 'penalty': r.get('penalty'),
                'rankingPolicy': r.get('rankingPolicy'),
                'tests': sorted(([t.get('variable'), t.get('operator'), t.get('value'), t.get('unit')] for t in r.get('tests') or []), key=repr),
                **{k: sorted(r.get(k) or []) for k in ('outputs', 'applies', 'penalizes')}}

    def skill(k):
        return {'kind': k.get('kind'), 'scope': k.get('scope'), 'executable': k.get('executable'), 'relation': k.get('relation'),
                'approver': (k.get('approver') or {}).get('id'), 'addresses': sorted(k.get('addresses') or []), 'parts': sorted(k.get('parts') or []),
                'actions': [[a.get('code'), a.get('kind'), a.get('param'), a.get('value'), a.get('target')] for a in k.get('actions') or []],
                # 정비를 세우고 하는지 · 언제 하는지는 단계 글에서 읽는다(cards.option_window) — 그 문장이 바뀌면 판단이 달라진다
                'timing': cards.option_window([], None, k, None),
                **{p: policy(k.get(p)) for p in ('supplier_policy', 'maintenance_policy', 'purchase_comparison_policy')}}
    def tradeoff(t):
        # 성과 지표 경로의 관계마다 판단을 정하는 칸만 — 관계의 DB 내부 번호(key = elementId, DB · 적재마다 다르다)와 설명 글(note)은 넣지 않는다.
        # 전에는 그 둘까지 재어 같은 지식이어도 PC · 다시 적재마다 지문이 달라, 「지식은 같다」 판정이 쓰이지 않았다(2026-11-24 검토 나-1)
        edge = ('type', 'source', 'target', 'sign', 'strength', 'delta', 'unit', 'condition')
        return {**{k: v for k, v in t.items() if k != 'edges'}, 'edges': [{k: e.get(k) for k in edge} for e in t.get('edges') or []]}
    content = {'rules': {r['rule']: rule(r) for r in dmn}, 'candidates': {sid: skill(skills[sid]) for sid in cand_ids if sid in skills},
               'tradeoffs': sorted((json.dumps(tradeoff(t), ensure_ascii=False, sort_keys=True, default=str) for t in tradeoffs or []))}
    digest = hashlib.sha256(json.dumps(content, ensure_ascii=False, sort_keys=True, separators=(',', ':'), default=str).encode()).hexdigest()
    return {'rules': sorted({r['rule'] for r in dmn}), 'candidates': list(cand_ids), 'digest': digest}


def judgment_context(kg, known: dict) -> dict:
    """한 판단의 지식 묶음(규칙 · 입력 정의 · 후보 스킬 · 성과 지표 경로)과 그 판단이 읽을 변수 — decide · 승인 검사 · 시험 실행 ·
    dmn-mcp 의 판단 사실 도구가 같은 함수로 같은 변수를 같은 원천에서 읽는다."""
    pattern, purchase = known.get('pattern'), known.get('purchase_part')
    dmn, inputs = kg.dmn(), kg.inputs()
    ids = sorted({sid for r in dmn if r["decision"] == "dec:action-candidates" for sid in r.get("outputs") or []})
    skills = cards.scoped_skills(pattern, cards.with_relation({r["skillId"]: r for r in kg.skills(ids)}, known.get('failure_mode')), purchase)
    ids = [sid for sid in ids if sid in skills]
    tradeoffs = kg.tradeoffs(ids)
    return dict(dmn=dmn, inputs=inputs, skills=skills, candidate_ids=ids, tradeoffs=tradeoffs,
                variables=judgment_variables(dmn, skills, known, pattern, bool(purchase)))


def diagnosis_rules(kg, tsdb, asset: str, pattern: str, t1: list[dict]) -> tuple[list[dict], dict]:
    """문서의 진단 규칙(결정표 dec:diagnose-cause) 가운데 이 경보의 원인 후보를 고르는 것과, 그 규칙이 시험하는 사실(경보 종류 · 설비 값 —
    판단 입력과 같은 원천에서 같은 함수로). 원인 진단을 하는 곳(dmn-mcp diagnose · 읽기 평가 · 수동 판단 · 판단 실험)이 모두 이 함수로 읽어
    card.rank_causes 에 넘긴다. 원천에서 값을 읽지 못하면 그 값을 모르는 채로 넘겨, 그 규칙은 판정하지 못한 것(보류)이 된다 — 까닭은 로그에 남는다.
    판단 실험(trial)은 지식(diagnosis_table)과 설비 값(diagnosis_facts)을 따로 읽는다 — 값만 입력 묶음에 고정한다."""
    rules = diagnosis_table(kg, t1)
    return rules, diagnosis_facts(kg, tsdb, asset, pattern, rules)


def diagnosis_table(kg, t1: list[dict]) -> list[dict]:
    """진단 결정표의 규칙 가운데 이 원인 후보(T1)를 고르는 것 — 지식."""
    ids = {r.get("causeId") for r in t1}
    return [r for r in kg.dmn() if r.get("decision") == cardlib.DIAGNOSIS and set(r.get("outputs") or []) & ids]


def diagnosis_facts(kg, tsdb, asset: str, pattern: str, rules: list[dict]) -> dict:
    """진단 규칙이 시험하는 사실(경보 종류 · 설비 값) — 관측."""
    if not rules:
        return {}
    variables = {t.get("variable") for r in rules for t in r.get("tests") or []}
    try:
        return gather_facts(kg.inputs(), asset, {"pattern": pattern}, tsdb, variables=variables)[0]
    except FactUnavailable as exc:
        log.warning("진단 규칙이 보는 값을 읽지 못했습니다(그 규칙은 판정하지 못한 것으로 보류): %s", exc)
        return {"pattern": pattern}


def facts_for(kg, tsdb, asset: str, known: dict, *, strict: bool = False) -> tuple[dict, list[dict]]:
    """known(경보 종류 · 원인 · 고장 유형 · 구매 부품)에 대한 판단이 쓰는 사실만 읽는다(원천 실패는 FactUnavailable)."""
    ctx = judgment_context(kg, known)
    return gather_facts(ctx['inputs'], asset, known, tsdb, variables=ctx['variables'], strict=strict)


def decide(kg, registry: DecisionRegistry, tsdb, asset: str, pattern: str, cause: dict, origin: dict | None = None,
           overrides: dict | None = None, do_submit: bool = True, capture: dict | None = None,
           purchase_part: dict | None = None) -> dict:
    """cause: the top ranked cause of the guide card ({id, name, failureModeId, failureMode}). overrides: facts set by a person
    (portal 'what if' — e.g. plc_mode REMOTE_MANUAL) to watch the DMN rules react. capture: A7 what-if — receives the exact
    inputs cards.evaluate used, so trials re-rank the same snapshot (read-only)."""
    if overrides and do_submit:
        raise ValueError('가정 facts는 읽기 전용 evaluate_cards에서만 사용할 수 있습니다')
    from . import forecasting
    steps: list[dict] = []

    def step(name, output, note, status="DONE"):
        steps.append({"name": name, "status": status, "t": _now(), "note": note, "output": output})

    rec = {"id": registry.new_id("EVAL"), "created": _now(), "schema": "v2", "asset": asset, "origin": origin or {"kind": "manual"},
           "status": "RUNNING", "steps": steps}
    try:
        known = {"pattern": pattern, "cause": cause["id"], "failure_mode": cause.get("failureModeId"),
                 "failure_mode_name": cause.get("failureMode")}
        if cause.get("component"):
            known["failure_component"] = cause["component"]      # 고장이 난 구성 요소 이름 — 냉각 조치 뒤 정비 요청의 할 일(cards 의 component)
        if purchase_part is not None:
            if pattern != PURCHASE_PATTERN:
                raise ValueError('부품을 정해 구매를 판단하는 길은 재고 기준 이탈 경보에서만 씁니다')
            known.update(purchase_part=purchase_part['id'], purchase_part_no=purchase_part['partNo'],
                         purchase_part_name=purchase_part.get('name'))
        ctx = judgment_context(kg, known)
        dmn, inputs, skills, cand_ids, tradeoffs = ctx['dmn'], ctx['inputs'], ctx['skills'], ctx['candidate_ids'], ctx['tradeoffs']
        # 이 판단을 계산한 지식의 목록(규칙 · 조치 후보)과 그 내용의 지문 — 다른 때 계산한 판단과 견줄 때 차이가 지식 때문인지 가른다(워커 ai_replay.decision_gap)
        rec['knowledge'] = knowledge_of(dmn, skills, cand_ids, tradeoffs)
        step("ontology", {"decisions": sorted({r["decision"] for r in dmn}), "rules": len(dmn),
                          "candidateRules": [r["rule"] for r in dmn if r["decision"] == "dec:action-candidates"]},
             "mcp-kg T3-b: DMN 판단 → 결정표 → 규칙(임계값 TESTS · OUTPUTS · APPLIES_TO · 근거)")
        try:
            overrides = check_overrides(inputs, overrides)
        except ValueError:
            rec['error_code'] = 'INVALID_FACT'           # 사람이 넣은 사실이 틀렸다 — 수동 판단 API 는 4xx 로 돌려준다(main._manual_decide)
            raise
        if pattern == PM_PATTERN and not skills:
            rec['error_code'] = 'BUSINESS_CANDIDATES_MISSING'
            raise ValueError(cardlib.business_knowledge_missing(kg, pattern))     # 고장 대응 카드로 대체하지 않는다
        if pattern == PURCHASE_PATTERN and not skills:
            rec['error_code'] = 'BUSINESS_CANDIDATES_MISSING'
            raise ValueError(cardlib.business_knowledge_missing(kg, pattern))     # 운전 · 정비 카드로 대체하지 않는다
        variables = ctx['variables'] | set(overrides)
        try:
            facts, prov = gather_facts(inputs, asset, known, tsdb, variables=variables)
            if pattern == PM_PATTERN:
                facts['pm_context'] = pm_context(asset)
        except (FactUnavailable, mcp_ent.SourceUnavailable) as exc:
            rec['error_code'], rec['retryable'] = 'SOURCE_UNAVAILABLE', bool(exc.transient)
            step("facts", {"error": str(exc)}, "판단에 쓰는 값을 원천에서 읽지 못해 판단을 멈췄습니다", status="FAILED")
            raise
        if overrides:
            facts.update(overrides)
            for p in prov:
                if p["variable"] in overrides:
                    p.update(value=overrides[p["variable"]], how="사람이 바꿔 넣은 값 (가정 실험)")
        step("facts", prov, "T3-h: InputData -SOURCED_FROM-> 시스템 · 센서 — 이 판단의 규칙 · 정책이 보는 값만 온톨로지가 정한 출처에서 가져옵니다")
        if pattern == PURCHASE_PATTERN:
            missing = [key for key in ERP_SPARE_FACTS if type(facts.get(key)) not in (int, float)
                       or not math.isfinite(facts[key])]
            if missing or facts['need_qty'] <= 0:
                rec['error_code'] = 'BUSINESS_FACTS_MISSING'
                named = {i['variable']: i.get('name') or i['variable'] for i in inputs}
                raise ValueError('예비품 구매 판단에 쓰는 업무 값을 확인할 수 없습니다: ' + ', '.join(named.get(k, k) for k in missing or ['need_qty']))
        compliance = [r for r in dmn if r['decision'] == 'dec:compliance']
        timing = cards.option_windows(compliance, skills, facts.get('windows_by_variable'))
        try:
            forecasts, forecast_contexts = ({}, None) if purchase_part is not None else forecasting.candidates(kg, asset, skills, timing)
        except FactUnavailable as exc:
            # 예측에 쓸 설비 상태를 받지 못했거나 값이 아직 바뀌는 중이다 — 판단 사실을 못 읽은 것과 같은 길로 멈춘다(모든 안을 「예측 미확인」
            # 제외로 채운 판단을 내지 않는다)
            rec['error_code'], rec['retryable'] = 'SOURCE_UNAVAILABLE', bool(exc.transient)
            step('forecast', {"error": str(exc)}, "예측에 쓸 설비 상태를 확인하지 못해 판단을 멈췄습니다", status="FAILED")
            raise
        step('forecast', forecast_contexts, '구매안은 설비 예측을 하지 않고, 문서의 총비용 식에 부품 견적을 넣어 비교합니다' if purchase_part is not None
             else '설비 모델에 지금 설비 상태를 넣어 조치마다 예측합니다(지금 세우고 정비하는 조치는 정지한 설비로)')
        precedents = kg.precedents(cause.get("failureModeId") or "")
        suppliers = kg.suppliers()
        if purchase_part is not None:
            for skill in skills.values():
                if skill.get('supplier_policy'):
                    from hydcommon.skill_scope import SupplierUnresolved, resolve_supplier
                    try:
                        resolve_supplier(skill, facts)
                    except SupplierUnresolved:
                        pass        # that card alone is impossible; cards.evaluate records why
                    continue
                supplier = skill['actions'][0].get('value')
                quote = (facts.get('spare_quotes') or {}).get(supplier)
                if not isinstance(quote, dict) or type(quote.get('avl')) is not bool or any(
                        type(quote.get(key)) not in (int, float) or not math.isfinite(quote[key])
                        for key in ('price', 'lead_d', 'fail_rate')):
                    rec['error_code'] = 'BUSINESS_FACTS_MISSING'
                    raise ValueError(f'이 부품의 공급사 견적(단가 · 리드타임 · 불량률)이나 승인 공급사 목록(AVL) 등록 여부를 확인할 수 없습니다: {supplier}')
                if quote['price'] < 0 or quote['lead_d'] < 0 or not 0 <= quote['fail_rate'] <= 1:
                    rec['error_code'] = 'BUSINESS_FACTS_MISSING'
                    raise ValueError(f'공급사 견적의 값이 있을 수 없는 범위입니다(단가 · 리드타임은 0 이상, 불량률은 0~1): {supplier}')
        result = cards.evaluate(dmn, skills, facts, forecasts, tradeoffs, precedents, suppliers, forecast_contexts, evaluation_mode='execution')
        if pattern == PURCHASE_PATTERN and not result['options']:
            rec['error_code'] = 'BUSINESS_CANDIDATES_MISSING'
            step('candidates', result['trace'], '지금 재고 값에 맞는 구매 후보가 없습니다', status='FAILED')
            raise ValueError('지금 재고 값에 맞는 구매 후보가 없습니다. 「지식 › 조치 방법」에서 구매 절차와 그 후보 규칙을 확인하세요')
        if capture is not None:
            capture.update(dmn=dmn, skills=skills, facts=dict(facts), forecasts=forecasts, tradeoffs=tradeoffs, precedents=precedents,
                           suppliers=suppliers, forecast_contexts=forecast_contexts)
        step("candidates", [{"rule": t["rule"], "when": t["when"], "fired": t["fired"], "unknown": t["unknown"]}
                            for t in result["trace"] if t["decision"] == "dec:action-candidates"],
             "dec:action-candidates: 고장 유형 · PLC 상태 규칙 → 후보 SOP 스킬 (원인 한정 스킬은 원인으로 거름)")
        step("compliance", [{"skill": o["sopId"] + " " + o["name"], "excluded": [v["annotation"] for v in o["violations"]],
                             "penalty": [p["annotation"] for p in o["penalties"]], "warn": [w["annotation"] for w in o["warnings"]]}
                            for o in result["options"]],
             "dec:compliance: 후보마다 예측 유온 · 스킬 종류 · 명령 코드 · 공급사 승인을 규칙 임계값과 비교해 제외 · 감점 · 경고")
        step("tradeoffs", [{"skill": o["sopId"], "forecast": [f"{f['name']} {f['value']}{f['unit']}" for f in o["forecast"]],
                            "gains": [g["name"] for g in o["gains"]], "losses": [l["name"] for l in o["losses"]],
                            "precedent": o["precedent"]} for o in result["options"]],
             "T3-c/d/e: BSC 상충(스킬 → 성과 지표, 소유 부서) · 조치별 예측 · 같은 고장 유형의 선례")
        step("rank", {"recommended": result["recommended"], "order": [f"{o['rank']}. {o['sopId']} ({o['score']})" for o in result["options"]],
                      "rule": (result.get("rankRule") or {}).get("annotation"), "explanation": result["explanation"]},
             "dec:rank-actions: 온톨로지 순위 규칙의 식으로 점수 · 순위")
        violations = guardrail.check_cards(result)
        step("guardrail", {"violations": violations}, "가드레일: 규칙 인용 · 권고 카드의 규정 · 승인 역할 · SOP 단계",
             status="DONE" if not violations else "FAILED")
        roles = {r["id"]: {"name": r["name"], "level": r["level"], "dept": r["deptName"]} for r in kg.roles()}
        subject = (purchase_part.get('name') or purchase_part['partNo']) + ' 구매' if purchase_part is not None else cause.get('failureMode') or ''
        scenario = {"id": "dec:rank-actions", "name": f"{subject} 판단" if purchase_part is not None else f"{subject} 조치 판단",
                    "pattern": pattern, "cause": cause.get("name"), "failureMode": cause.get("failureMode")}
        rec.update(scenario=scenario, result=result, facts=facts, provenance=prov, roles=roles,
                   recommended=result["recommended"], explanation=result["explanation"], applicable=bool(result["options"]))
        if violations:
            rec["status"] = "REJECTED_BY_GUARDRAIL"
            return rec
        if not result["recommended"]:
            rec["status"] = "NO_FEASIBLE_OPTION"
        if do_submit and result["options"]:
            decision_id = registry.new_id("DEC")
            payload = {"id": decision_id, "schema": "v2", "scenario": scenario, "asset": asset, "origin": rec["origin"],
                       "recommended": result["recommended"], "explanation": result["explanation"], "options": result["options"],
                       "rankRule": result.get("rankRule"), "roles": roles, "facts": facts,
                       "evaluation_mode": result['evaluation_mode'], "execution_checked": result['execution_checked'],
                       "provenance": prov, "applicable": True}
            try:
                res = submit(payload)
            except SubmitRefused as exc:
                # the process looked at the cards and said no (scope · state · duplicate id): its reason is the failure
                rec['error_code'], rec['submit_status'] = 'SUBMIT_REFUSED', getattr(exc, 'status', None)
                raise
            except Exception:
                rec['error_code'] = 'SUBMIT_FAILED'      # unreachable process, timeout, unreadable reply
                raise
            rec["id"] = res['id']     # only a confirmed process submission earns a persisted-decision id (submit checked it is decision_id)
            step("submit", res, "흐름 엔진(process)에 판단을 등록합니다(에이전트가 하는 유일한 쓰기) — 실행은 사람이 고른 뒤 흐름 엔진이 합니다")
            rec["status"] = "SUBMITTED"
        elif rec["status"] == "RUNNING":
            rec["status"] = "EVALUATED"
        return rec
    except Exception as e:  # noqa: BLE001
        if purchase_part is not None and isinstance(e, ValueError) and not rec.get('error_code'):
            rec['error_code'] = 'PURCHASE_MODEL_INVALID'
        # 지식 그래프가 늦거나 끊겨 멈췄다 — 그래프 읽기는 모두 제출(submit) 앞이라 아무것도 등록되지 않았고 곧 풀릴 수 있다. 판단 사실을
        # 원천에서 못 읽은 것과 같은 표시로 두어, 판단 도구가 UNAVAILABLE 로 답하고 재생 워커가 다시 부른다(graphdb.unreached_fact)
        graph_fact = None if rec.get('error_code') else graphdb.unreached_fact(e)
        if graph_fact:
            rec['error_code'], rec['retryable'] = 'SOURCE_UNAVAILABLE', True
        log.exception("decision %s failed", rec["id"])
        step("error", {"error": str(e)}, "실패", status="FAILED")
        rec["status"] = "FAILED"
        rec["error"] = graph_fact or str(e)
        return rec
