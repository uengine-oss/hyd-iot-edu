"""C2 (확정 TODO C) 승인 뒤 실행 부품 — BPMN 시스템 · 서비스 task 로 고르는 일반 부품(시나리오에 묶이지 않음). 순수 로직(IO 없음).

사람 승인 1회 뒤 process 가 실행한다(CLAUDE.md §4). 에이전트는 읽기 도구만 쓰고, 아래 쓰기는 모두 이 부품(시스템 task)이 한다.

  부품(카탈로그 key)        tool                      하는 일                                              효과?
  svc:mcp-call             mcp:call                  등록된 MCP 서버의 도구 하나를 부른다(메일 · 일정 · 기록) — 인자 틀에 처리 건 값 치환   예 (effect: false 면 읽기 확인)
  svc:erp-po               enterprise:PR_CREATE      ERP 발주 — 승인 경로가 확정한 공급사 · 수량 · 금액(approved_*)으로             예
  svc:wait                 process:wait              시간 대기 — 기간(ISO) 또는 처리 건 값의 시각까지. 배속 × 수업 압축 배율        아니오
  svc:maintenance          plant:restore             정비 수행 모사 — 승인한 안의 정비 시간까지 기다렸다가 작업지시 완료(부품 소모) + 승인한 조치가 다루는 것만 시뮬레이터 복구 + 완료 공지   예
  svc:goods-receipt        enterprise:GR_CONFIRM     입고 확인 — 발주의 입고 예정까지 기다렸다가 입고 · 검수 기록   예
  svc:test-run             plant:test-run            시운전 확인 — 정비 뒤 안정 시간이 지나면 흐름이 적은 기준 태그를 비교해 판정      예(승인 뒤 단계)
  svc:report               process:report            결과 보고 — 결과(정상 · 미달 · 지연 · 알림)를 담당자에게 알리고 사건을 닫는다    아니오

활동(activity) 모양: {"type": "serviceTask", "tool": <tool>, "service": {<부품 설정>}, "inputData": [...], "outputData": [...]}.
설정 · 출력 이름은 validate(activity)가 검사하고(등록 · 가져오기 검사), 실행은 instances.InstanceRuntime 의 부품 처리기가 한다.

시간: 업무 시간(예정된 정비 시간까지 9 h, 리드타임 5일)은 가상 시간이다. 시간 규칙의 정본은 engine.py 머리말 「시간 규칙」이다 — 여기
대기 계산(wait_plan)은 그 규칙의 「기다리는 부품 = 배속 × 수업 압축」을 쓴다. 엔진은 기다리는 부품을 아래 WAIT_TOOL · GR_TOOL · RESTORE_TOOL 로 안다.
"""
from __future__ import annotations

from hydcommon.words import particle
import ast
import json
import re
from copy import deepcopy
from datetime import datetime, timedelta, timezone

from . import engine

MCP_TOOL = "mcp:call"
PR_TOOL = "enterprise:PR_CREATE"
WAIT_TOOL = "process:wait"
RESTORE_TOOL = "plant:restore"
GR_TOOL = "enterprise:GR_CONFIRM"
TEST_RUN_TOOL = "plant:test-run"
REPORT_TOOL = "process:report"
TOOLS = (MCP_TOOL, PR_TOOL, WAIT_TOOL, RESTORE_TOOL, GR_TOOL, TEST_RUN_TOOL, REPORT_TOOL)
#: 바깥(업무 시스템 · 메일 · 설비 시뮬레이터)에 효과를 내는 부품 — 앞 경로에 사람 승인이 있어야 등록된다(bpmn_import.check)
#: 시운전 확인은 승인한 정비의 결과를 재는 단계라 승인 뒤에만 돈다(값을 읽어 판정만 한다). 전에는 통과하면 CMMS 운전시간 계수기를 리셋하는 칸이
#: 있었다 — 그 거래는 정기 정비 요청을 끝낸 뒤에만 받는데 이 업무 시스템은 정기 정비 요청의 완료를 받지 않아 성공할 길이 없었다(마이그레이션 082 가
#: 거래째 지웠다)
EFFECTS = {MCP_TOOL: "MCP 쓰기(메일 등)", PR_TOOL: "ERP 발주", RESTORE_TOOL: "정비 수행 모사", GR_TOOL: "입고 확인",
           TEST_RUN_TOOL: "시운전 확인"}
#: 시운전 기준에는 기본값이 없다 — 무엇을 재야 고친 것이 드러나는지는 그 흐름이 고치는 결함이 정한다(쿨러 정비 뒤면 유온, 펌프 정비 뒤면 토출 압력 ·
#: 유량). 전에는 기본값이 유압 운전점(압력 · 유량 · 진동)이라 쿨러 결함을 다루지 않는 조치를 승인해도 시운전이 통과했다.
TEST_RUN_OPS = (">=", ">", "<=", "<")
#: 결과 보고의 결과 → 등급(ok 정상 종결 · fail 미달 종결 · rejected 반려 종결 · info 알림만, 사건은 그대로)
#: 반려(캡스톤 G1 사람 승인의 반려 가지)도 처리 건의 끝이다 — 사건이 있으면 사건 모델의 '운전원 거부'(REJECTED_BY_OPERATOR)로 닫는다
REPORT_OUTCOMES = {"정상": "ok", "입고 완료": "ok", "정비 요청 등록": "ok", "미달": "fail", "지연": "fail", "실행하지 않음": "fail",
                   "알림": "info", "승인 지연": "info", "반려": "rejected"}

NAME_RE = re.compile(r"^[a-z0-9](?:[a-z0-9]|-(?!-)){0,39}$")         # mcp_registry.NAME_RE 와 같음
#: 「승인 뒤 MCP 호출」의 인자 틀이 처리 건 값 말고도 쓸 수 있는 값 — 실행이 늘 넣는다(service_parts._call_mcp 의 context)
MCP_CONTEXT_VALUES = ("proc_inst_id", "proc_inst_name", "task_name")
TOOL_RE = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")
IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
PATH_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z0-9_]+)*$")
PLACEHOLDER = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z0-9_]+)*)\}")
#: 승인 경로(select)가 카드에서 확정해 처리 건 값으로 넣는 발주 값 — ERP 발주 · 공급사 메일 · 결과 보고가 쓴다. 2차 승인은 없다
#: (확정 2026-10-09: 담당자 승인 1회. 전결 기준 300만 원 초과는 에이전트 요약 · 승인 화면에 표시만 한다 — PR-07 규칙 rule:pur-amount WARN)
#: approved_supplier_name = 업무 DB 공급사 원장의 이름(견적 읽기가 싣는 ent.suppliers.name) — 화면이 공급사 이름을 사전에 박지 않고 이 값을 쓴다
PURCHASE_VALUES = ("approved_amount", "approved_qty", "approved_supplier", "approved_supplier_name", "approved_unit_price", "approved_part_no")

PARTS = {
    "svc:mcp-call": {
        "tool": MCP_TOOL, "name": "승인 뒤 MCP 호출 (메일 등)", "outputs": ["mcp_receipt"],
        "help": "등록된 도구 서버의 도구 하나를 사람 승인 뒤에 부릅니다(쓰기 도구도 됨, 에이전트에게는 보이지 않음). 내 시스템에 값을 쓰는 "
                "자리는 이 단계 하나입니다. [도구 연결]에 등록해 연결 검사를 통과한 내 서버의 이름을 적습니다. "
                "인자 값의 {값 이름}은 처리 건 값으로 바뀝니다. 기본 제공 서버 hyd-effects: send_mail(메일 → 모의 메일함 Inbucket, 실제 발송 없음).",
        "config": {"server": "도구 서버 이름 — [도구 연결]에 등록한 이름 (예: my-stock, 기본 제공은 hyd-effects)", "tool": "도구 이름 (예: send_mail)",
                   "arguments": "인자 틀 {이름: 값} — 문자열 안 {asset} · {approved_amount} · {work_order.ref} 처럼 처리 건 값을 넣는다",
                   "output": "결과를 담을 값 이름 (기본 mcp_receipt)",
                   "extract": "결과(JSON)에서 꺼내 처리 건 값으로 낼 것 {값 이름: {path: 'attendees.0.status', type: Boolean · Number · Text}} — "
                              "분기 조건에 쓴다. 못 읽거나 경로가 없거나 자료형이 다르면 이 task가 사유와 함께 실패한다",
                   "effect": "false 면 읽기 확인 — 효과로 세지 않아 승인 앞에 둘 수 있고, 부르기 직전 다시 받은 도구 목록에서 "
                             "읽기 도구로 판정된 것만 부른다(쓰기 도구면 부르지 않고 실패). 기본 true"},
    },
    "svc:erp-po": {
        "tool": PR_TOOL, "name": "ERP 발주", "outputs": ["purchase_order"], "inputs": ["approved_amount"],
        "help": "사람이 승인한 안의 공급사 · 수량 · 금액(approved_supplier · approved_qty · approved_amount)으로 ERP 발주를 냅니다. "
                "ERP가 견적 · 승인 공급사(AVL) · 금액을 다시 확인하고 입고 예정을 올립니다. mail을 정하면 발주 뒤 공급사 · 입고 부서에 메일을 보냅니다.",
        "config": {"mail": "발주 뒤 보낼 메일 {to, subject, body} (선택, 이 PC의 시험 메일함으로만 갑니다). {purchase_order.ref} 같은 값을 넣는다"},
    },
    "svc:wait": {
        "tool": WAIT_TOOL, "name": "시간 대기", "outputs": ["waited"],
        "help": "정해진 업무 시간(예: PT9H)이나 처리 건 값의 시각(예: work_order.window_starts_at)까지 기다립니다. "
                "가상 설비 · 모의 업무 시스템을 다루는 처리 건(설비 HYD-01~03)은 배속 × 대기 압축 배율로 줄여 기다리고(기본 설정에서 업무 시간 "
                "하루가 12초), 그 밖의 설비 · 시스템(내 현장)을 다루는 처리 건은 벽시계 그대로 기다립니다. 경계 타이머를 붙이면 같은 시계가 적용됩니다.",
        "config": {"duration": "기다릴 업무 시간 ISO-8601 (예: PT9H, P5D)", "until": "기다릴 시각이 든 처리 건 값 (예: work_order.window_starts_at)",
                   "label": "화면에 보일 이름 (예: 예정된 정비 시간까지 대기)"},
    },
    "svc:maintenance": {
        "tool": RESTORE_TOOL, "name": "정비 수행 (모사)", "outputs": ["maintenance"], "inputs": ["asset"],
        "help": f"{engine.plant_only_words(RESTORE_TOOL)}. {engine.PLANT_ONLY_INSTEAD}. "
                "승인한 조치 후보의 정비 시간까지 기다렸다가 정비한 것으로 처리합니다. 앞에서 등록한 정비 요청이 있으면 완료로 바꾸고 표준 부품을 재고에서 뺍니다. "
                "가상 설비에서는 승인한 조치가 고친다고 지식 지도에 적힌 결함만 정상으로 되돌립니다. 점검만 하는 조치를 승인했으면 결함은 그대로 남고, 뒤에 "
                "둔 효과 확인이나 시운전에서 미달로 드러납니다.",
        "config": {"work_order_var": "정비 요청 영수증 값 이름 (기본 work_order)"},
    },
    "svc:goods-receipt": {
        "tool": GR_TOOL, "name": "입고 확인", "outputs": ["goods_receipt", "received"], "inputs": ["purchase_order"],
        "help": "발주의 입고 예정(공급사 리드타임, 공급사가 납기 지연을 알렸으면 그만큼 더)까지 기다린 뒤 입고 · 검수를 ERP에 기록하고 합격분을 "
                "재고에 올립니다. 검수 결과는 업무 시스템이 그 공급사 견적의 불량률로 정합니다. 발주 수량이 모두 합격이면 received = true, "
                "불합격 · 반품이 있으면 false 입니다(분기로 미달 결과 보고를 그립니다). 납기 초과를 보이려면 경계 타이머(예: P6D)를 붙입니다"
                "(같은 배속 × 대기 압축).",
        "config": {"purchase_order_var": "발주 영수증 값 이름 (기본 purchase_order)"},
    },
    "svc:test-run": {
        "tool": TEST_RUN_TOOL, "name": "시운전 확인", "outputs": ["test_run", "passed"], "inputs": ["asset"],
        "help": f"{engine.plant_only_words(TEST_RUN_TOOL)} — {engine.PLANT_ONLY_INSTEAD}. "
                "정비 뒤 설비를 안정시킨 다음(배속만 적용) 기준에 적은 태그의 최신값을 기준과 비교합니다. 기준은 고친 결함이 드러나는 값으로 "
                "적습니다(예: 쿨러 정비 뒤 유온 {\"TS1\": [\"<\", 55]}, 펌프 정비 뒤 토출 압력 {\"PS1\": [\">=\", 165]}). 기본값은 없습니다. 안정 "
                "시간 동안 설비가 승인한 조치 밖에서 바뀌면(설비 초기화 · 수동 조작 등) 미달입니다. 값을 읽어 판정만 하고 설비 · 업무 시스템은 바꾸지 "
                "않습니다. 결과 passed로 정상/미달 분기를 그립니다.",
        "config": {"criteria": "기준 {태그: [연산, 값]} — 꼭 적습니다 (예: {\"TS1\": [\"<\", 55]})", "settle": "안정 시간 ISO-8601 (기본 PT10M, 배속만 적용)"},
    },
    "svc:report": {
        "tool": REPORT_TOOL, "name": "결과 보고", "outputs": ["result_report"],
        "help": "처리 결과(정상 · 미달 · 지연 · 알림)를 담당자 화면에 알리고 기록합니다. 정상 · 미달은 사건을 닫고, 알림은 사건을 그대로 둡니다. "
                "담당자가 할 일은 없습니다. 보기만 합니다.",
        "config": {"outcome": "결과: 정상 · 입고 완료 · 정비 요청 등록 · 미달 · 지연 · 실행하지 않음 · 알림 · 승인 지연 · 반려", "title": "제목 틀 (예: {asset} 정기 정비 결과)",
                   "summary": "요약 틀 — 처리 건 값 {이름} 을 넣는다. 없는 값은 '(없음)'",
                   "notify": "추가 보고 대상 목록: role(역할 ID), when(처리 건 값 조건). 승인을 추가하지 않습니다."},
    },
}
BY_TOOL = {p["tool"]: k for k, p in PARTS.items()}
#: 부품이 내는 참/거짓 값의 자료형 — 가져오기(bpmn_import)가 정의의 data 에 이 자료형으로 선언한다. 선언이 없으면 글(Text)로 선언돼
#: 「received == True」 · 「passed == True」 분기가 등록 검사에서 자료형 불일치로 거절됐다(부품 설명은 그 값으로 분기를 그리라고 한다).
OUTPUT_TYPES = {"received": "Boolean", "passed": "Boolean"}


# ---------------------------------------------------------------- 등록 검사
NOTICE_SERVER, NOTICE_TOOL = "hyd-effects", "send_mail"


def notice_spec(mail) -> dict | None:
    """시스템 task 끝에 붙는 메일 공지 설정 → MCP 호출 설정. 없으면 None. {to, subject, body} 또는 {server, tool, arguments}."""
    if mail in (None, {}, ""):
        return None
    if not isinstance(mail, dict):
        raise ValueError("메일 공지(mail)는 {to, subject, body} 객체여야 합니다")
    if "arguments" in mail:
        spec = {"server": mail.get("server") or NOTICE_SERVER, "tool": mail.get("tool") or NOTICE_TOOL, "arguments": mail["arguments"]}
    else:
        spec = {"server": NOTICE_SERVER, "tool": NOTICE_TOOL, "arguments": {k: v for k, v in mail.items() if k in ("to", "cc", "subject", "body")}}
    if not NAME_RE.match(str(spec["server"])) or not TOOL_RE.match(str(spec["tool"])) or not isinstance(spec["arguments"], dict):
        raise ValueError("메일 공지의 서버 · 도구 · 인자가 올바르지 않습니다")
    if spec["tool"] == NOTICE_TOOL and not all(spec["arguments"].get(k) for k in ("to", "subject")):
        raise ValueError("메일 공지에는 받는 사람(to)과 제목(subject)이 있어야 합니다")
    for name in placeholders(spec["arguments"]):
        if not PATH_RE.match(name):
            raise ValueError(f"메일 공지 틀의 {{{name}}}{particle(name, '을')} 읽을 수 없습니다")
    return spec


def validate(activity: dict) -> None:
    """부품 설정 · 출력 이름 검사. 틀리면 ValueError(사람이 읽는 사유)."""
    tool = activity.get("tool")
    aid = activity.get("id")
    if tool == "enterprise:WO_CREATE":               # 기준 부품(CMMS 작업지시)의 선택 설정: 정비 시점 값 이름 · 생산팀 공지 메일
        cfg = activity.get("service") or {}
        if not isinstance(cfg, dict) or set(cfg) - {"window_var", "mail"}:
            raise ValueError(f"활동 {aid}: 정비 요청 설정은 window_var · mail만 받습니다")
        if cfg.get("window_var") is not None and (not isinstance(cfg["window_var"], str) or not PATH_RE.match(cfg["window_var"])):
            raise ValueError(f"활동 {aid}: window_var는 처리 건 값 이름(점으로 안쪽 칸, 예: alert.evidence.night_window_id)이어야 합니다")
        try:
            notice_spec(cfg.get("mail"))
        except ValueError as e:
            raise ValueError(f"활동 {aid}: {e}") from e
        return
    if tool not in TOOLS:
        return
    cfg = activity.get("service") if activity.get("service") is not None else {}
    if not isinstance(cfg, dict):
        raise ValueError(f"활동 {aid}: service 설정은 객체여야 합니다")
    known = PARTS[BY_TOOL[tool]]["config"]
    if tool == RESTORE_TOOL and "until" in cfg:
        raise ValueError(f"활동 {aid}: 「먼저 기다릴 시각(until)」 칸은 없어졌습니다. 승인한 조치 후보의 정비 시간까지 기다립니다. 단계 설정에서 이 칸을 지우세요")
    unknown = sorted(str(k) for k in cfg if k not in known)
    if unknown:                     # 오타(extarct 등)가 조용히 무시되어 설정한 줄 알게 하지 않는다
        raise ValueError(f"활동 {aid}: 모르는 설정 칸 {', '.join(unknown)} — {PARTS[BY_TOOL[tool]]['name']}{particle(PARTS[BY_TOOL[tool]]['name'], '이')} 받는 칸: {', '.join(known)}")
    if tool == PR_TOOL:
        try:
            notice_spec(cfg.get("mail"))
        except ValueError as e:
            raise ValueError(f"활동 {aid}: {e}") from e
    outs = list(activity.get("outputData") or [])
    if tool == MCP_TOOL:
        if not isinstance(cfg.get("server"), str) or not NAME_RE.match(cfg["server"]):
            raise ValueError(f"활동 {aid}: MCP 서버 이름을 정하세요 (영소문자 · 숫자 · '-')")
        if not isinstance(cfg.get("tool"), str) or not TOOL_RE.match(cfg["tool"]):
            raise ValueError(f"활동 {aid}: MCP 도구 이름을 정하세요")
        args = cfg.get("arguments", {})
        if not isinstance(args, dict) or any(not isinstance(k, str) or not k for k in args):
            raise ValueError(f"활동 {aid}: MCP 인자 틀은 이름 → 값 객체여야 합니다")
        for name in placeholders(args):
            if not PATH_RE.match(name):
                raise ValueError(f"활동 {aid}: 인자 틀의 {{{name}}}{particle(name, '을')} 읽을 수 없습니다")
        output = cfg.get("output", "mcp_receipt")
        if not isinstance(output, str) or not IDENT_RE.match(output):
            raise ValueError(f"활동 {aid}: 결과 값 이름이 올바르지 않습니다")
        if "effect" in cfg and not isinstance(cfg["effect"], bool):
            raise ValueError(f"활동 {aid}: effect는 true/false 입니다 (false = 읽기 도구만 부르는 확인)")
        types = _extract_types(aid, cfg.get("extract"), output)
        # extract is a JSON object: PostgreSQL JSONB may reorder its keys. The
        # primary receipt stays first; named extracted values form an exact set.
        if not outs or outs[0] != output or len(outs) != 1 + len(types) or set(outs[1:]) != set(types):
            raise ValueError(f"활동 {aid}: MCP 호출의 outputData는 {[output, *types]} 이어야 합니다")
        return
    if tool == WAIT_TOOL:
        has_d, has_u = cfg.get("duration") not in (None, ""), cfg.get("until") not in (None, "")
        if has_d == has_u:
            raise ValueError(f"활동 {aid}: 시간 대기는 duration(기간) 또는 until(시각 값) 하나를 정합니다")
        if has_d:
            try:
                ok = engine.iso_duration_seconds(cfg["duration"]) > 0
            except (ValueError, TypeError):
                ok = False
            if not ok:
                raise ValueError(f"활동 {aid}: 대기 기간 '{cfg['duration']}'{particle(cfg['duration'], '을')} 읽을 수 없습니다 (예: PT9H, P5D)")
        elif not isinstance(cfg["until"], str) or not PATH_RE.match(cfg["until"]):
            raise ValueError(f"활동 {aid}: until은 처리 건 값 이름(점으로 안쪽 칸, 예: work_order.window_starts_at)이어야 합니다")
    if tool == TEST_RUN_TOOL:
        crit = cfg.get("criteria")
        if crit in (None, {}, ""):
            raise ValueError(f"활동 {aid}: 시운전 기준을 적으세요. 고친 결함이 드러나는 태그 {{태그: [연산, 값]}} (예: 쿨러 정비 뒤 "
                             '{"TS1": ["<", 55]}). 기본값은 없습니다')
        if not isinstance(crit, dict) or any(not isinstance(t, str) or not re.match(r"^[A-Za-z][A-Za-z0-9_]{0,31}$", t)
                                                          or not isinstance(c, (list, tuple)) or len(c) != 2 or c[0] not in TEST_RUN_OPS
                                                          or isinstance(c[1], bool) or not isinstance(c[1], (int, float)) for t, c in crit.items()):
            raise ValueError(f"활동 {aid}: 시운전 기준은 {{태그: [연산(>=, >, <=, <), 값]}} 이어야 합니다")
        if cfg.get("settle") not in (None, ""):
            try:
                ok = engine.iso_duration_seconds(cfg["settle"]) >= 0
            except (ValueError, TypeError):
                ok = False
            if not ok:
                raise ValueError(f"활동 {aid}: 안정 시간 '{cfg['settle']}'{particle(cfg['settle'], '을')} 읽을 수 없습니다 (예: PT10M)")
    if tool == REPORT_TOOL:
        notices = cfg.get("notify", [])
        if not isinstance(notices, list) or len(notices) > 10:
            raise ValueError(f"활동 {aid}: notify는 최대 10개 보고 대상 목록입니다")
        for notice in notices:
            if (not isinstance(notice, dict) or set(notice) != {"role", "when"}
                    or not isinstance(notice["role"], str) or not re.fullmatch(r"role:[A-Za-z0-9_-]+", notice["role"])
                    or not isinstance(notice["when"], str) or not notice["when"].strip()):
                raise ValueError(f"활동 {aid}: notify에 역할(role)과 조건(when)이 필요합니다")
            try:
                engine.compile_condition(notice["when"])
            except (ValueError, SyntaxError) as exc:
                raise ValueError(f"활동 {aid}: notify 조건 오류: {exc}") from exc
        if cfg.get("outcome") not in REPORT_OUTCOMES:
            raise ValueError(f"활동 {aid}: 결과 보고의 결과(outcome)는 {', '.join(REPORT_OUTCOMES)} 중 하나입니다")
        for key in ("title", "summary"):
            if cfg.get(key) is not None and not isinstance(cfg[key], str):
                raise ValueError(f"활동 {aid}: {key} 는 글이어야 합니다")
            for name in placeholders(cfg.get(key) or ""):
                if not PATH_RE.match(name):
                    raise ValueError(f"활동 {aid}: {key} 틀의 {{{name}}}{particle(name, '을')} 읽을 수 없습니다")
    for key in ("work_order_var", "purchase_order_var"):
        if cfg.get(key) is not None and (not isinstance(cfg[key], str) or not IDENT_RE.match(cfg[key])):
            raise ValueError(f"활동 {aid}: {key} 는 값 이름이어야 합니다")
    expected = PARTS[BY_TOOL[tool]]["outputs"]
    if outs != expected:
        raise ValueError(f"활동 {aid}: {PARTS[BY_TOOL[tool]]['name']} 의 outputData는 {expected} 이어야 합니다")


def activity_for(key: str, task: dict, config: dict | None, inputs: list[str], role: str | None) -> dict:
    """가져오기(bpmn_import)가 그림의 task 하나를 이 부품의 활동으로 만든다. 검사는 validate 가 한다."""
    part = PARTS[key]
    cfg = deepcopy(config) if isinstance(config, dict) else {}
    if part["tool"] == MCP_TOOL:
        extract = cfg.get("extract")
        outs = [cfg.get("output") or "mcp_receipt", *(extract if isinstance(extract, dict) else {})]
    else:
        outs = list(part["outputs"])
    ins = list(dict.fromkeys([*(part.get("inputs") or []), *inputs]))
    act = {"id": task["id"], "name": task.get("name") or part["name"], "type": "serviceTask", "tool": part["tool"], "service": cfg,
           "inputData": ins, "outputData": outs, "checkpoints": [], "duration": 1, "description": task.get("name") or part["name"]}
    if part["tool"] in EFFECTS:
        act["checkpoints"] = [READ_CHECKPOINT] if is_read_check(act) else ["사람이 승인한 뒤 흐름 엔진이 실행합니다"]
    if role:
        act["role"] = role
    return act


# ---------------------------------------------------------------- G3: MCP 결과 → 처리 건 값 · 읽기 확인
#: 꺼낸 값의 자료형(정의 data 의 type 과 같은 이름) → 받는 JSON 값. bool 은 int 의 하위형이라 Number 에서 뺀다
EXTRACT_TYPES = {"Boolean": lambda x: isinstance(x, bool),
                 "Number": lambda x: isinstance(x, (int, float)) and not isinstance(x, bool),
                 "Text": lambda x: isinstance(x, str)}
JSON_PATH_RE = re.compile(r"^[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)*$")          # 점으로 안쪽 칸 · 숫자는 목록 순번 (예: attendees.0.responseStatus)
RESULT_HEAD_CHARS = 200                                                  # 실패 사유에 싣는 결과 앞부분 글자 수
READ_CHECKPOINT = "읽기 도구만 부릅니다. 쓰기 도구면 부르지 않고 멈춥니다"


def _extract_types(aid, extract, output: str) -> dict:
    """extract 설정 검사 → {값 이름: 자료형}. 이름은 처리 건 값 이름이고, 서버 승인 경로 값(approved_* · decision_id …)은 낼 수 없다."""
    if extract in (None, {}):
        return {}
    if not isinstance(extract, dict):
        raise ValueError(f"활동 {aid}: extract는 {{값 이름: {{path, type}}}} 객체여야 합니다")
    from .definition_registry import PROTECTED_OUTPUTS          # 지연 읽기 — definition_registry 가 이 모듈을 읽는다
    out = {}
    for name, spec in extract.items():
        if not isinstance(name, str) or not IDENT_RE.match(name) or name == output:
            raise ValueError(f"활동 {aid}: extract의 값 이름 '{name}'{particle(name, '을')} 쓸 수 없습니다 (글자로 시작, 결과 값 이름과 달라야 함)")
        if name in PROTECTED_OUTPUTS or name == "decision_id":
            raise ValueError(f"활동 {aid}: 값 이름 '{name}'{particle(name, '은')} 서버 승인 경로만 만들 수 있습니다")
        if not isinstance(spec, dict) or set(spec) - {"path", "type"}:
            raise ValueError(f"활동 {aid}: extract.{name} 은 {{path, type}} 이어야 합니다")
        if not isinstance(spec.get("path"), str) or not JSON_PATH_RE.match(spec["path"]):
            raise ValueError(f"활동 {aid}: extract.{name} 의 JSON 경로 '{spec.get('path')}'{particle(spec.get('path'), '을')} 읽을 수 없습니다 (예: attendees.0.status)")
        if spec.get("type") not in EXTRACT_TYPES:
            raise ValueError(f"활동 {aid}: extract.{name} 의 자료형은 {', '.join(EXTRACT_TYPES)} 중 하나입니다")
        out[name] = spec["type"]
    return out


def extract_types(activity: dict) -> dict:
    """MCP 호출 활동이 결과에서 꺼내 내는 값의 자료형 {값 이름: Boolean · Number · Text}. 다른 부품은 {}."""
    if activity.get("tool") != MCP_TOOL:
        return {}
    extract = (activity.get("service") or {}).get("extract")
    return {name: spec["type"] for name, spec in extract.items()} if isinstance(extract, dict) else {}


def is_read_check(activity: dict) -> bool:
    """MCP 호출에 effect: false 를 적은 읽기 확인인가 — 효과로 세지 않는(승인 앞에 둘 수 있는) 대신, 실행 때 읽기 판정을 통과한 도구만 부른다."""
    return activity.get("tool") == MCP_TOOL and (activity.get("service") or {}).get("effect") is False


def extract_values(extract: dict, result: dict | None) -> dict:
    """MCP 결과(mcp_check.shape_result 모양: text · json · truncated)에서 값을 꺼낸다. 못 꺼내면 ValueError(경로 · 결과 앞부분) —
    빈 값으로 넘기지 않는다."""
    text = str((result or {}).get("text") or "")
    head = text[:RESULT_HEAD_CHARS] or "(빈 결과)"
    if (result or {}).get("truncated"):
        raise ValueError(f"결과가 {result.get('size_chars')}자로 커서 일부만 받았습니다. 결과 앞부분: {head}")
    try:
        doc = json.loads(text)
    except ValueError:
        raise ValueError(f"결과가 JSON이 아니라 값을 꺼낼 수 없습니다. 결과 앞부분: {head}") from None
    out = {}
    for name, spec in extract.items():
        try:
            value = _walk(doc, spec["path"].split("."), spec["path"])
        except KeyError:
            raise ValueError(f"결과에 경로 '{spec['path']}'(값 {name}){particle(name, '이')} 없습니다. 결과 앞부분: {head}") from None
        if not EXTRACT_TYPES[spec["type"]](value):
            raise ValueError(f"결과의 '{spec['path']}' 값 {json.dumps(value, ensure_ascii=False)[:60]}{particle(json.dumps(value, ensure_ascii=False)[:60], '은')} {spec['type']} 가 아닙니다 (값 {name}). 결과 앞부분: {head}")
        out[name] = value
    return out


_OP_TEXT_AST = {ast.Eq: "==", ast.NotEq: "!=", ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=", ast.In: "in", ast.NotIn: "not in",
                ast.Is: "is", ast.IsNot: "is not"}
_COMPARE_OK = {"Boolean": (ast.Eq, ast.NotEq, ast.Is, ast.IsNot),
               "Number": (ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE),
               "Text": (ast.Eq, ast.NotEq, ast.In, ast.NotIn)}


def condition_type_problems(text: str, types: dict) -> list[str]:
    """분기 조건이 꺼낸 값을 선언한 자료형대로 쓰는가. 예: Boolean 값을 > 3 과 비교 · Number 값을 '예' 와 비교 · Text 값을 그대로 참/거짓으로."""
    tree = engine.compile_condition(text)
    problems, compared = [], set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Compare):
            continue
        operands = [node.left, *node.comparators]
        for op, a, b in zip(node.ops, operands, operands[1:]):
            compared |= {id(a), id(b)}
            for named, other in ((a, b), (b, a)):
                kind = types.get(named.id) if isinstance(named, ast.Name) else None
                if kind is None:
                    continue
                if not isinstance(op, _COMPARE_OK[kind]):
                    problems.append(f"{named.id}({kind})에는 '{_OP_TEXT_AST[type(op)]}' 비교를 쓸 수 없습니다")
                elif isinstance(other, ast.Constant) and not (other.value is None or EXTRACT_TYPES[kind](other.value)):
                    problems.append(f"{named.id}({kind}){particle(kind, '을')} {other.value!r} 와 비교합니다. 자료형이 다릅니다")
                elif isinstance(other, ast.Name) and other.id in types and types[other.id] != kind:
                    problems.append(f"{named.id}({kind}){particle(kind, '을')} {other.id}({types[other.id]})와 비교합니다. 자료형이 다릅니다")
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and id(node) not in compared and types.get(node.id) not in (None, "Boolean"):
            problems.append(f"{node.id}({types[node.id]}){particle(types[node.id], '은')} 참/거짓 값이 아니라 그대로 조건으로 쓸 수 없습니다")
    return problems


# ---------------------------------------------------------------- 값 읽기 · 인자 틀
def _column(part: str, row, columns: list) -> str:
    """조회 결과 한 줄에서 part 가 가리키는 칸. 줄은 {열: 값}이고 큰 결과는 값 목록이라(hydcommon.tool_result.with_names), 열 이름으로 적든 차례로 적든 같은 칸을
    찾는다 — 하나만 받으면 줄 수가 늘어난 날 잘 되던 단계가 멈춘다."""
    if isinstance(row, dict) and part not in row and part.isdigit() and int(part) < len(columns):
        return columns[int(part)]
    return str(columns.index(part)) if isinstance(row, list) and part in columns else part


def _walk(cur, parts: list[str], path: str):
    above: list = []      # 지나온 묶음
    for part in parts:
        table = above[-2] if len(above) > 1 else None
        if isinstance(table, dict) and isinstance(table.get("columns"), list) and above[-1] is table.get("rows"):
            part = _column(part, cur, table["columns"])
        if isinstance(cur, dict) and part in cur:
            found = cur[part]
        elif isinstance(cur, list) and part.isdigit() and int(part) < len(cur):
            found = cur[int(part)]
        else:
            raise KeyError(path)
        above.append(cur)
        cur = found
    return cur


def lookup(values: dict, path: str):
    """'work_order.after.window_starts_at' → 처리 건 값 안쪽. 없으면 KeyError(경로)."""
    head, *rest = path.split(".")
    if head not in values:
        raise KeyError(path)
    return _walk(values[head], rest, path)


def placeholders(value) -> list[str]:
    out = []
    if isinstance(value, str):
        out += PLACEHOLDER.findall(value)
    elif isinstance(value, dict):
        for v in value.values():
            out += placeholders(v)
    elif isinstance(value, list):
        for v in value:
            out += placeholders(v)
    return out


#: 업무 시스템 단계가 남기는 기록(정비 요청 · 발주 · 입고)의 칸. 글에는 {work_order.said.plan}처럼 적는다. 틀린 이름은 실행 때에야 드러나고, 메일은 요청을 등록한 뒤라
#: 요청은 들어갔는데 단계만 멈춘다 — 그래서 등록하기 전에 이 표로 본다(unknown_names)
RECEIPT_KEYS = {k: {"ok", "ref", "code", "detail", "after", "system", "skill", *more} for k, more in (
    ("work_order", ("said", "notice")), ("purchase_order", ("notice",)), ("goods_receipt", ("said", "stock_after")))}
#: 그 가운데 사람이 읽는 글(메일 · 보고)에 권할 것: 경로 → 화면 이름. 화면의 「넣을 값」 단추 맨 앞에 선다
RECEIPT_TEXTS = {"work_order": {"work_order.said.plan": "언제 세우고 정비하는지", "work_order.said.task": "할 일", "work_order.said.refs": "정비 요청 번호", "work_order.said.assets": "정비할 설비"},
                 "purchase_order": {"purchase_order.ref": "발주 번호"},
                 "goods_receipt": {"goods_receipt.said": "몇 개가 들어왔는지", "goods_receipt.ref": "입고 번호"}}
#: 발주하는 단계의 글(공급사에 보내는 메일)에 먼저 권할 값 — 무엇을 몇 개 · 얼마에 시키는지가 그 글의 본론이다
ORDER_TEXTS = ("approved_part_no", "approved_qty", "approved_amount", "approved_supplier_name")


def unknown_names(value, given) -> list[str]:
    """글 · 인자 틀에 적은 {이름} 가운데 그 자리에 없을 것: 앞 단계가 내지 않는 값이거나(given 밖), 업무 시스템 기록에 없는 칸."""
    def wrong(name):
        head, *rest = name.split(".")
        if head not in given or head not in RECEIPT_KEYS or not rest:
            return head not in given
        return rest[0] not in RECEIPT_KEYS[head] or (rest[0] == "said" and len(rest) > 1 and name not in RECEIPT_TEXTS[head])
    return sorted({n for n in placeholders(value) if wrong(n)})


# 글 틀의 값 자리와 바로 뒤의 마침표(문장 끝일 때만)
_IN_TEXT = re.compile(PLACEHOLDER.pattern + r"(\.(?=\s|$))?")


def _fill(template: str, said) -> str:
    """글 속의 {이름}마다 said(이름)의 글을 넣는다. 사람이 적은 글은 흔히 마침표로 끝나고 틀도 그 뒤에 마침표를 찍는다 — 문장부호가 겹치지 않게
    값이 이미 문장부호로 끝나면 틀의 마침표를 뺀다(「지금은 어렵습니다.. 설비 명령을 …」이 되지 않게)."""
    def put(m):
        text, dot = said(m.group(1)), m.group(2) or ""
        return text.rstrip() if dot and text.rstrip().endswith((".", "!", "?", "…")) else text + dot
    return _IN_TEXT.sub(put, template)


def render(value, values: dict):
    """인자 틀 → 실제 인자. 문자열 전체가 {이름} 하나면 그 값을 그대로(숫자 · 객체), 섞여 있으면 글자로 바꿔 넣는다.
    없는 값은 KeyError — 빈 메일을 보내지 않는다. 글 안에 넣을 값이 비어 있어도(null) 같다(「발주 {purchase_order.ref}」가 「발주 」가 되지 않게)."""
    if isinstance(value, str):
        whole = PLACEHOLDER.fullmatch(value)
        if whole:
            return deepcopy(lookup(values, whole.group(1)))
        def text(name):
            v = lookup(values, name)
            if v is None:
                raise KeyError(name)
            return v if isinstance(v, str) else _text(v)
        return _fill(value, text)
    if isinstance(value, dict):
        return {k: render(v, values) for k, v in value.items()}
    if isinstance(value, list):
        return [render(v, values) for v in value]
    return deepcopy(value)


def render_report(template: str | None, values: dict) -> str:
    """결과 보고 글: 없는 값은 '(없음)' — 보고는 값이 모자라도 나가야 한다(실패로 막지 않는다)."""
    def text(name):
        try:
            v = lookup(values, name)
        except KeyError:
            return "(없음)"
        return v if isinstance(v, str) else ("(없음)" if v is None else _text(v))
    return _fill(template or "", text)


def test_run_verdict(criteria: dict, readings: dict) -> tuple[bool, list[dict]]:
    """시운전 판정: 기준마다 최신값이 기준 안인지. 값이 없으면 미달(모르는 것을 통과로 치지 않는다)."""
    rows, ok_all = [], True
    for tag, (op, limit) in criteria.items():
        v = readings.get(tag)
        ok = v is not None and {">=": v >= limit, ">": v > limit, "<=": v <= limit, "<": v < limit}[op]
        ok_all = ok_all and ok
        rows.append({"tag": tag, "op": op, "limit": limit, "value": v, "ok": ok})
    return ok_all, rows


# C3: 결과 보고 카드의 측정값(포털 resultReport.js 계약 values:[{name, value, unit?, limit?, ok?}]) — 태그 이름 · 단위는 온톨로지 센서
# (it/neo4j/v2/instances.cypher Sensor · StateVariable — 유온 · 토출 압력 · 유량 · 팬 진동)와 설비 모형(ot/plant-sim thermal: 모터 전력 kW)의 값
TAG_LABELS = {"TS1": ("유온", "℃"), "PS1": ("토출 압력", "bar"), "FS1": ("유량", "l/min"), "VS1": ("팬 진동", "mm/s"),
              "CE": ("냉각 효율", "%"), "CP": ("냉각 동력", "kW"), "EPS1": ("모터 전력", "kW")}


def tag_name(tag: str | None) -> str:
    return f"{TAG_LABELS[tag][0]}({tag})" if tag in TAG_LABELS else str(tag or "회복 기준")


_SIDE_TEXT = {"<": "아래", "<=": "이하", ">": "위", ">=": "이상"}      # 진행 상황의 「기준(55 ℃ 아래)」과 같은 말(caseRecord.js SIDE)


def _value_row(tag: str, value, op: str | None, limit, ok) -> dict:
    name, unit = TAG_LABELS.get(tag, (tag, ""))
    row = {"name": f"{name} ({tag})", "value": round(value, 1) if isinstance(value, float) else ("값 없음" if value is None else value)}
    if unit and value is not None:
        row["unit"] = " " + unit
    if op and limit is not None:
        row["limit"] = f"{_text(limit)}{(' ' + unit) if unit else ''} {_SIDE_TEXT[op]}"
    if ok is not None:
        row["ok"] = bool(ok)
    return row


def report_values(v: dict) -> list[dict]:
    """처리 건 값에서 결과 확인의 실제 측정값을 뽑는다: 재관측(reobservation: 회복 기준 태그 하나) · 시운전(test_run.readings) ·
    입고(goods_receipt 수량). 없는 것은 빼고, 값을 지어내지 않는다."""
    rows: list[dict] = []
    ro = v.get("reobservation")
    if isinstance(ro, dict) and ro.get("tag"):
        rows.append(_value_row(ro["tag"], ro.get("value"), ro.get("op"), ro.get("limit"), ro.get("inside")))
        if ro.get("cleared") is not None:
            rows.append({"name": "경보 해제", "value": "예" if ro.get("cleared") else "아니요", "ok": bool(ro.get("cleared"))})
        if isinstance(ro.get("outside"), dict):
            rows.append(_outside_row(ro["outside"]))
    tr = v.get("test_run")
    if isinstance(tr, dict):
        for r in tr.get("readings") or []:
            if isinstance(r, dict) and r.get("tag"):
                rows.append(_value_row(r["tag"], r.get("value"), r.get("op"), r.get("limit"), r.get("ok")))
        if isinstance(tr.get("outside"), dict):
            rows.append(_outside_row(tr["outside"]))
    gr = v.get("goods_receipt")
    if isinstance(gr, dict):
        after = gr.get("after") if isinstance(gr.get("after"), dict) else {}
        stock = gr.get("stock_after") if isinstance(gr.get("stock_after"), dict) else {}
        ordered = after.get("ordered_qty")
        for key, name in (("qty", "입고 수량"), ("rejected_qty", "검수 불합격 · 반품"), ("available", "가용 재고")):
            val = gr.get(key, after.get(key, stock.get(key)))
            if key == "rejected_qty" and not val:
                continue                                   # 반품이 없으면 줄을 두지 않는다
            if isinstance(val, (int, float)) and not isinstance(val, bool):
                row = {"name": name, "value": val, "unit": "개"}
                if key == "qty" and isinstance(ordered, (int, float)):
                    row.update(limit=f"발주한 {_text(ordered)}개", ok=val == ordered)       # 입고 완료 기준: 입고 수량 = 발주 수량
                if key == "rejected_qty":
                    row.update(ok=False)
                if key == "available" and isinstance(stock.get("reorder_point"), (int, float)):
                    row.update(limit=f"재주문점 {_text(stock['reorder_point'])}개 이상", ok=val >= stock["reorder_point"])
                if key == "available" and available_words(stock):
                    row["note"] = available_words(stock)
                rows.append(row)
    # C3 B · C 단순화: 정기 정비는 정비 오더 등록 · 공지로 끝난다 — 오더 번호 · 정비 시점 · 공지 메일을 결과 값으로
    wo = v.get("work_order")
    if isinstance(wo, dict) and wo.get("ref") and not isinstance(tr, dict) and not (isinstance(ro, dict) and ro.get("tag")):
        after = wo.get("after") if isinstance(wo.get("after"), dict) else {}
        rows.append({"name": "정비 요청", "value": wo["ref"]})
        when = after.get("window_label") or after.get("window")
        if when:
            rows.append({"name": "정비 시점", "value": "요청한 때 바로" if when == "즉시" else when})      # 「즉시」는 보고를 읽는 지금으로 읽힌다(화면은 어디서나 이 말)
        notice = wo.get("notice") if isinstance(wo.get("notice"), dict) else None
        if notice is not None:
            rows.append({"name": "공지 메일", "value": "보냄", "ok": True})
    po = v.get("purchase_order")
    if isinstance(po, dict) and isinstance(po.get("notice"), dict):
        rows.append({"name": "공급사 메일", "value": "보냄", "ok": True})
    return rows


def available_words(stock: dict) -> str:
    """가용 재고가 현재고와 다른 까닭 「현재고 8개 − 예약 2개 + 입고 예정 1개」 — 여섯 개가 들어왔는데 현재고가 왜 여덟인지, 그런데 쓸 수 있는 것은 왜 여섯인지.
    칸이 없으면 빈 글."""
    held, reserved, coming = (stock.get(k) for k in ("on_hand", "reserved", "on_order"))
    if held is None or reserved is None:
        return ""
    return f"현재고 {_text(held)}개 − 예약 {_text(reserved)}개" + (f" + 입고 예정 {_text(coming)}개" if coming else "")


def work_order_said(receipt: dict, asset: str | None) -> dict:
    """정비 요청 영수증 → 메일 · 결과 보고가 읽는 말. assets 「HYD-02 · HYD-03」(승인한 정비 계획의 설비 전부), refs 「WO-… · WO-…」, plan 언제부터 무엇을
    세우고 정비하도록 요청했는지 한 문장(이 단계가 한 일은 요청이다 — 전에는 「지금 세우고 정비합니다」라고 해, 멀쩡히 돌고 있는 설비를 세운 것처럼 읽혔다),
    task 할 일 「오일 쿨러 점검」. 설비 · 번호 · 때는 업무 시스템의 영수증(after)에서만 읽는다 — 여러 대를 묶은 계획은 orders 에 설비마다 하나씩 있다."""
    from hydcommon.timeutil import korea_text
    after = receipt.get("after") if isinstance(receipt.get("after"), dict) else {}
    orders = [o for o in after.get("orders") or [] if isinstance(o, dict)] or [dict(after, ref=receipt.get("ref"))]
    assets = " · ".join(dict.fromkeys(str(o.get("asset") or asset) for o in orders))
    first = orders[0]
    if first.get("window_starts_at"):
        plan = f"{assets}{particle(assets, '을')} {korea_text(first['window_starts_at'])}부터 세우고 정비하도록 요청했습니다"
    elif first.get("window_label") == "즉시":
        plan = f"{assets}{particle(assets, '을')} 바로 세우고 정비하도록 요청했습니다"
    else:
        plan = f"{assets} 정비 시기: {first.get('window_label') or '정해지지 않음'}"
    return {"assets": assets, "refs": " · ".join(str(o.get("ref") or o.get("id")) for o in orders), "plan": plan,
            "task": str(first.get("task") or "정비").split("(")[0].strip()}      # 괄호는 절차 번호 · 어느 조치 뒤인지다


def receipt_said(receipt: dict, part: str | None) -> str:
    """입고 영수증 → 결과 보고 · 알림이 읽는 말: 몇 개가 들어왔고 몇 개를 돌려보냈는지, 가용 재고가 얼마인지. 모자라게 들어왔으면 지금 다시 발주할 일이
    있는지를 재주문점으로 가려 말한다 — 전에는 늘 「모자란 수량은 다시 발주해야 합니다」라고 했는데, 가용이 재주문점을 넘으면 발주를 시작할 수 없다."""
    after, stock = receipt.get("after") or {}, receipt.get("stock_after") or {}
    name, qty, ordered, rejected = stock.get("name") or part or "부품", after.get("qty"), after.get("ordered_qty"), after.get("rejected_qty")
    said = (f"{name} {_text(qty)}개가 모두 검수를 통과해 입고됐습니다" if not rejected else
            f"{name} {_text(ordered)}개를 발주했지만 {_text(qty)}개만 입고됐습니다. {_text(rejected)}개는 검수에서 불합격해 반품했습니다")
    left, floor = stock.get("available"), stock.get("reorder_point")
    if left is None or floor is None:
        return said
    if not rejected:
        return f"{said}. 가용 재고 {_text(left)}개, 재주문점 {_text(floor)}개"
    if stock.get("below_reorder_point", left < floor):
        return f"{said}. 가용 재고 {_text(left)}개가 재주문점 {_text(floor)}개보다 적어 다시 발주해야 합니다"
    return f"{said}. 가용 재고 {_text(left)}개가 재주문점 {_text(floor)}개{'보다 많아' if left > floor else '와 같아'} 지금 다시 발주할 것은 없습니다"


def _hours_words(hours) -> str:
    """시간 수 → 「5시간 59분」."""
    minutes = round(float(hours) * 60)
    return " ".join(x for x in (f"{minutes // 60}시간" if minutes >= 60 else "", f"{minutes % 60}분" if minutes % 60 or minutes < 60 else "") if x)


def choice_price(option: dict | None, decision: dict | None, *, plant: bool) -> list[dict]:
    """승인한 안이 치르는 것 [{name, value}] — 결과가 좋게 끝난 안이 공짜로 좋아 보이지 않게, 판단이 그 안에 실어 둔 것만 말한다(생산을 멈추거나 줄이는가 · 판단할
    때의 납기와 위약금 · 추천안과의 점수나 비교 총비용). 가상 설비(plant)는 정비하는 동안 서지 않으므로 멈춤의 손실이 잰 값에 나타나지 않는다는 것도 말한다.
    예정된 정비 시간에 세우는 안은 언제 세우는지를 정비 요청이 말하므로 넣지 않는다. 말할 것이 없으면 빈 목록."""
    option, decision = option or {}, decision or {}
    facts, rows = decision.get("facts") or {}, []
    window = option.get("window") if isinstance(option.get("window"), dict) else {}
    production = option.get("production")
    if production == "reduce" or (production == "stop" and window.get("immediate") is True):
        rows.append({"name": "생산", "value": "부하를 낮춰 생산이 줄어드는 안입니다" if production == "reduce" else "설비를 바로 세워야 하는 안입니다"
                     + (". 가상 설비는 정비하는 동안 서지 않아, 멈춘 만큼의 손실은 이 결과에 나타나지 않습니다" if plant else "")})
        due, penalty = facts.get("order_due_h"), facts.get("order_penalty_per_h")
        if isinstance(due, (int, float)) and due > 0:
            rows.append({"name": "납기", "value": f"판단할 때 {_hours_words(due)} 남음"
                         + (f" · 늦으면 납기 지연 위약금 시간당 {_text(penalty)}만 원" if isinstance(penalty, (int, float)) and penalty > 0 else "")})
    best = next((o for o in decision.get("options") or [] if o.get("id") == decision.get("recommended")), None)
    if best and option.get("id") and best["id"] != option["id"]:
        costs = [(o.get("economicComparison") or {}).get("total_cost") for o in (option, best)]
        name, scores = best.get("name") or "이름 없음", [option.get("score"), best.get("score")]
        if all(isinstance(c, (int, float)) for c in costs):
            rows.append({"name": "추천안과 견주면", "value": f"비교 총비용 {costs[0]:,g}만 원 · 추천안 「{name}」 {costs[1]:,g}만 원"})
        elif all(isinstance(s, (int, float)) for s in scores):
            rows.append({"name": "추천안과 견주면", "value": f"점수 {scores[0]:g}점 · 추천안 「{name}」 {scores[1]:g}점"})
    return rows


def _outside_row(change: dict) -> dict:
    """처리 건이 열린 뒤 설비가 승인한 조치 밖에서 바뀐 기록 한 줄 — 위 측정값이 조치의 효과가 아니라는 근거(machine.outside_change)."""
    return {"name": "승인한 조치 밖의 설비 변화", "value": str(change.get("what") or change.get("kind") or "기록 없음"), "ok": False}


def _text(v) -> str:
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return v if isinstance(v, str) else json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else str(v)


def final_report(values: dict) -> dict | None:
    """이 처리 건의 결과로 읽을 결과 보고. 곁가지의 알림과 처리 건이 이어지는 도중에 나간 알림(notice — service_parts._run_report 가 정한다)은 결과가 아니다: 전에는 그
    알림이 결과 자리에 남아, 승인하고 나서 사람이 닫은 건의 결과가 「승인 지연」이 됐다."""
    report = (values or {}).get("result_report")
    return report if isinstance(report, dict) and not report.get("notice") else None


def settled(values: dict) -> bool:
    """일이 어떻게 됐는지를 말한 보고(정상 · 미달 · 반려 …)가 이미 있는가. 「알림」은 결과 자리에 있어도 일의 결과를 말한 것이 아니다."""
    return (final_report(values) or {}).get("level") not in (None, "info")


# ---------------------------------------------------------------- 시간
def parse_time(value) -> datetime:
    if isinstance(value, datetime):
        t = value
    elif isinstance(value, str) and value.strip():
        t = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    else:
        raise ValueError(f"시각으로 읽을 수 없는 값입니다: {value!r}")
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def wait_plan(virtual_seconds: float, now: datetime, time_scale: float, *, plant: bool, label: str | None = None, source: str | None = None) -> dict:
    """업무 시간 → 실제 끝 시각. 음수(이미 지난 시각)는 0. plant = 가상 설비 · 모의 업무 시스템을 다루는 처리 건(engine.plant_case) — 그때만
    배속 × 수업 압축으로 줄이고, 그 밖(학생 현장)은 벽시계 그대로다(engine 머리말 「시간 규칙」)."""
    virtual = max(0.0, float(virtual_seconds))
    scale, compression = (max(1.0, float(time_scale)), engine.wait_compression()) if plant else (1.0, 1.0)
    real = virtual / (scale * compression)
    return {"label": label, "source": source, "virtual_s": round(virtual, 1), "real_s": round(real, 1),
            "time_scale": scale, "compression": compression, "clock": "가상 설비 · 모의 업무 시간" if plant else "벽시계",
            "started_at": engine.now_iso(now), "due_at": engine.now_iso(now + timedelta(seconds=real))}


def wait_for(cfg: dict, values: dict, now: datetime, time_scale: float, *, plant: bool) -> dict:
    """시간 대기 부품의 계획: duration(ISO 업무 기간) 또는 until(처리 건 값의 시각, 지금부터의 업무 시간). plant — wait_plan."""
    if cfg.get("duration"):
        return wait_plan(engine.iso_duration_seconds(cfg["duration"]), now, time_scale, plant=plant, label=cfg.get("label"), source=cfg["duration"])
    raw = lookup(values, cfg["until"])
    if isinstance(raw, dict):
        raw = raw.get("starts_at") or raw.get("window_starts_at") or raw.get("expected_at")
    target = parse_time(raw)
    return wait_plan((target - now).total_seconds(), now, time_scale, plant=plant, label=cfg.get("label"), source=f"{cfg['until']} = {engine.now_iso(target)}")


def due(plan: dict, now: datetime) -> bool:
    return parse_time(plan["due_at"]) <= now


# ---------------------------------------------------------------- 발주 값 (승인 경로)
def purchase_action(option: dict) -> dict | None:
    """카드의 발주 동작(PR_CREATE, 값 = 공급사 id). 없으면 None."""
    if option.get('kind') == 'reference' or option.get('executable') is False:
        raise ValueError('문서에서 참고로 가져온 절차라 발주할 수 없습니다')
    return next((a for a in option.get("actions") or [] if a.get("code") == "PR_CREATE"), None)


def purchase_inputs(values: dict) -> tuple[str | None, int | None]:
    """발주할 부품 · 수량: 처리 건 값(part_no · need_qty — 에이전트 산정이나 시작 입력)이 먼저, 없으면 ERP 재고 경보의 근거."""
    evidence = ((values.get("alert") or {}).get("evidence") or {}) if isinstance(values.get("alert"), dict) else {}
    part = values.get("part_no") or evidence.get("part_no")
    qty = values.get("need_qty") if values.get("need_qty") is not None else evidence.get("need_qty")
    if isinstance(qty, str) and qty.strip().isdigit():
        qty = int(qty.strip())
    if isinstance(qty, float) and qty.is_integer():
        qty = int(qty)
    return (part if isinstance(part, str) and part else None,
            qty if isinstance(qty, int) and not isinstance(qty, bool) and qty > 0 else None)


def purchase_quote(option: dict, values: dict, quotes: list[dict]) -> dict | None:
    """승인한 카드의 발주 값을 확정한다. 카드에 발주가 없으면 None. 부품 · 수량 · 견적을 모르면 ValueError —
    금액을 모르는 채 승인하면 사람이 무엇을 승인했는지(얼마를 발주하는지) 기록이 없으므로 승인을 받지 않는다."""
    action = purchase_action(option)
    if action is None:
        return None
    supplier = action.get("value")
    part, qty = purchase_inputs(values)
    if not supplier or not part or qty is None:
        missing = " · ".join(w for w, v in (("공급사", supplier), ("부품", part), ("수량", qty)) if not v)
        raise ValueError(f"이 처리 건에 발주할 {missing}{particle(missing, '이')} 없어 발주 금액을 계산할 수 없습니다. 발주가 없는 다른 안을 고르거나 반려하세요")
    if option.get('supplier_policy'):
        evidence = option.get('resolvedSupplier')
        if not isinstance(evidence, dict) or evidence.get('policy') != option['supplier_policy'] or \
                evidence.get('id') != supplier or evidence.get('partNo') != part:
            raise ValueError('이 안의 공급사가 판단할 때 정한 공급사와 다릅니다. 판단을 다시 받으세요')
        current = {q.get('supplier'): {k: q.get(k) for k in ('price', 'lead_d', 'fail_rate', 'avl', 'name')}
                   for q in quotes or []}
        if len(current) != len(quotes or []) or current != evidence.get('quoteSet'):
            raise ValueError('판단한 뒤 공급사 견적이 바뀌었습니다. 판단을 다시 받아 승인하세요')
        if current.get(supplier) != evidence.get('quote'):
            raise ValueError('이 안에 적힌 견적이 지금 공급사 견적과 다릅니다. 판단을 다시 받아 승인하세요')
    quote = next((q for q in quotes or [] if q.get("supplier") == supplier), None)
    if quote is None:
        raise ValueError(f"구매 · 재고 관리에 {part}의 {supplier} 견적이 없어 발주 금액을 정할 수 없습니다")
    price = quote["price"]
    amount = price * qty
    if not quote.get("name"):
        raise ValueError(f"구매 · 재고 관리의 {part} · {supplier} 견적에 공급사 이름이 없어 발주할 수 없습니다")
    # 사람이 승인 화면에서 본 금액 = 판단이 계산해 안에 실은 발주 금액(판단 때의 ERP 필요 수량 × 견적). 발주는 이 처리 건의 수량(경보 근거 · 시작 입력)으로
    # 나간다 — 경보 뒤 재고가 바뀌어 둘이 다르면 본 금액과 다른 금액이 발주된다. 다르면 승인을 받지 않는다
    shown = (option.get("facts") or {}).get("po_amount") if isinstance(option.get("facts"), dict) else None
    if isinstance(shown, (int, float)) and not isinstance(shown, bool) and abs(shown - amount) > 0.01:
        raise ValueError(f"화면에 보인 발주 금액은 {shown:g}만 원인데, 지금 발주하면 {qty}개 × {price:g}만 원으로 {amount:g}만 원입니다. 그 사이 필요한 수량이 "
                         "달라졌습니다. 이 처리 건은 반려하고 새 처리 건을 시작하세요")
    return {"approved_supplier": supplier, "approved_supplier_name": quote["name"], "approved_part_no": part, "approved_qty": qty, "approved_unit_price": price,
            "approved_amount": int(amount) if float(amount).is_integer() else amount,
            "quote": {"supplier": supplier, "name": quote.get("name"), "price": price, "lead_d": quote.get("lead_d"),
                      "avl": quote.get("avl"), "fail_rate": quote.get("fail_rate")}}
