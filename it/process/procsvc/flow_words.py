"""흐름 화면이 보이는 말 한 곳 — 그림의 요소 · 단계 종류 · 설정 칸 · 갈림에 쓰는 값 · 처리 결과의 우리말 이름과 설명. 순수 자료(DB · HTTP 없음).

bpmn_import 가 단계 종류 목록(catalog)과 검사 결과(check)에 이 말을 실어 보내고, 화면(flows.js)은 그대로 보인다 — 화면에 같은 사전을 따로 두지 않는다.
단계 종류의 계약(받는 값 · 내는 값 · 폼 · 설정 검사)은 여기에 없다: 기준 정의 파일과 effect_parts · approval_part 가 갖는다.

말의 기준: 9회차가 그림을 부르는 말(마름모 · 화살표 · 빗금 · 시계 · 레인)과 화면의 칸 이름(단계 종류 · 담당 · 처리 결과)으로 쓴다. 값의 원래 이름
(approval · recovered)과 BPMN 요소 이름(cancelActivity)은 학생이 읽는 문장에 넣지 않는다.
"""
from __future__ import annotations

import re

from hydcommon.topics import ASSETS

# ---------------------------------------------------------------- 그림의 요소
KIND_LABEL = {"task": "단계", "event": "이벤트", "start": "시작", "end": "끝", "boundary": "시계", "gateway": "갈림", "flow": "화살표",
              "lane": "레인", "process": "흐름"}
TASK_TYPES = {"task": "작업", "userTask": "사용자 작업", "manualTask": "수작업", "serviceTask": "서비스 작업",
              "scriptTask": "스크립트 작업", "businessRuleTask": "규칙 작업", "sendTask": "보내기 작업", "receiveTask": "받기 작업"}
GATEWAY_TYPES = {"exclusiveGateway": "X 마름모", "parallelGateway": "+ 마름모"}
#: 그리면 실행하지 않는 요소 → 대신 그리는 법
UNSUPPORTED = {
    "subProcess": "하위 프로세스는 실행하지 않습니다. 안의 단계를 펼쳐 한 흐름으로 그리세요",
    "adHocSubProcess": "하위 프로세스는 실행하지 않습니다. 안의 단계를 펼쳐 한 흐름으로 그리세요",
    "transaction": "하위 프로세스는 실행하지 않습니다. 안의 단계를 펼쳐 한 흐름으로 그리세요",
    "callActivity": "다른 흐름을 부르는 단계는 실행하지 않습니다. 필요한 단계를 이 그림에 그리세요",
    "inclusiveGateway": "O 마름모는 실행하지 않습니다. 하나만 고르면 X 마름모, 모두 함께 하면 + 마름모로 바꾸세요",
    "eventBasedGateway": "이벤트로 갈리는 마름모는 실행하지 않습니다. 기다리는 단계에 시계를 붙이세요",
    "complexGateway": "이 마름모는 실행하지 않습니다. X 마름모나 + 마름모로 바꾸세요",
    "intermediateCatchEvent": "화살표 중간의 원은 실행하지 않습니다. 기다림은 단계의 테두리에 붙인 시계나 「시간 대기」 단계로 그리세요",
    "intermediateThrowEvent": "화살표 중간의 원은 실행하지 않습니다. 이 원을 지우고 필요한 일은 단계로 그리세요",
}

# ---------------------------------------------------------------- 경보
#: 이 포털에 등록된 경보의 화면 이름 — 지식 그래프의 AnomalyPattern 이름과 같다(화면의 names.json pattern:* 과도 같다: test_flow_words 가 맞댄다)
PATTERN_NAMES = {"COOLER_DEGRADATION": "쿨러 성능 저하", "PUMP_LEAKAGE": "펌프 내부 누설", "FAN_VIBRATION": "팬 진동 상승",
                 "OIL_ANALYSIS": "오일 분석 기준 이탈 (사람 입력)", "SPARE_BELOW_MIN": "예비품 재고 기준 이탈", "PM_DUE": "정기 정비 도래"}

# ---------------------------------------------------------------- 단계 종류
PLANT_ONLY = "가상 설비(" + " · ".join(ASSETS) + ")에서만 됩니다."
#: 단계 종류 → (화면 이름, 한 줄 설명)
PARTS = {
    "task:select-or-reject": ("조치 후보 승인 · 반려", "AI가 낸 조치 후보에서 하나를 골라 승인하거나 반려합니다."),
    "human": ("담당자 입력", "담당자가 채울 칸을 만들고, 적은 값을 다음 단계로 넘깁니다."),
    "human:approve": ("AI가 낸 안 승인 · 반려", "내 지시문으로 일한 AI가 낸 안 목록에서 하나를 골라 승인하거나 반려합니다."),
    "task:escalate": ("책임자 확인", "책임자가 결과를 확인하고 메모를 남깁니다."),
    "handover:task:sender": ("교대 · 인계자 검토", "인계안을 읽고 인수자에게 전달하거나, 보완을 요청하거나, 인계를 반려합니다."),
    "handover:task:receiver": ("교대 · 인수자 확인", "넘겨받은 인계안을 읽고 확인하거나 보완을 요청합니다."),
    "task:decide": ("판단 · 제안", "경보의 원인을 진단하고 조치 후보를 비교해 추천안을 냅니다."),
    "agent": ("AI 에이전트 작업", "지시문을 직접 적고, 어떤 값을 받아 올지 정합니다."),
    "handover:task:draft": ("교대 · 인계안 작성", "작업 메모를 설비 · 정비 요청 · 부품 기록과 맞춰 보고 인계안을 씁니다."),
    "task:diagnose": ("원인 진단", "「판단 · 제안」을 넷으로 나눌 때의 첫 단계입니다. 경보의 원인을 찾습니다."),
    "task:candidates": ("조치 후보 조회", "「판단 · 제안」을 넷으로 나눌 때의 둘째 단계입니다. 원인에 맞는 조치 후보를 찾습니다."),
    "task:compliance": ("규정 검토", "「판단 · 제안」을 넷으로 나눌 때의 셋째 단계입니다. 후보마다 회사 규정에 걸리는지 봅니다."),
    "task:rank": ("조치 후보 정리", "「판단 · 제안」을 넷으로 나눌 때의 마지막 단계입니다. 후보의 순위를 매겨 추천안을 냅니다."),
    "task:command": ("설비에 명령", "승인한 안의 명령을 설비에 보냅니다."),
    "task:work-order": ("정비 요청 등록", "승인한 안의 정비 요청을 업무 시스템에 등록합니다."),
    "svc:erp-po": ("ERP 발주", "승인한 안의 공급사 · 수량 · 금액으로 발주를 넣습니다."),
    "task:reobserve": ("효과 확인", "설비 시간으로 15분 동안 값을 지켜보고 회복했는지 판정합니다. " + PLANT_ONLY),
    "svc:goods-receipt": ("입고 확인", "입고 예정일까지 기다렸다가 들어온 수량과 검수 결과를 확인합니다."),
    "svc:report": ("결과 보고", "내가 고른 처리 결과를 담당자에게 알리고 기록으로 남깁니다."),
    "svc:maintenance": ("정비 수행", "승인한 정비를 한 것으로 처리하고, 그 조치가 고치는 결함만 정상으로 되돌립니다. " + PLANT_ONLY),
    "svc:test-run": ("시운전 확인", "정비한 뒤 설비 값이 내가 적은 기준 안인지 잽니다. " + PLANT_ONLY),
    "svc:wait": ("시간 대기", "정한 시간만큼, 또는 앞 단계가 낸 시각까지 기다립니다."),
    "svc:mcp-call": ("승인 뒤 MCP 호출", "등록한 도구 서버의 도구 하나를 부릅니다. 메일을 보내거나 내 시스템에 값을 쓸 때 씁니다."),
}
#: 단계가 하는 일(정의의 tool) → 단계 종류. 여기에 없는 것은 effect_parts.PARTS 가 갖거나 학생이 칸을 만든 단계다(tool_title)
TOOL_PART = {
    "formHandler:select_card": "task:select-or-reject", "formHandler:decide": "task:decide", "formHandler:diagnose": "task:diagnose",
    "formHandler:candidates": "task:candidates", "formHandler:compliance": "task:compliance", "formHandler:rank": "task:rank",
    "formHandler:escalate": "task:escalate", "incident:command": "task:command", "enterprise:WO_CREATE": "task:work-order",
    "incident:reobserve": "task:reobserve", "formHandler:handover_draft": "handover:task:draft",
    "formHandler:handover_sender": "handover:task:sender", "formHandler:handover_receiver": "handover:task:receiver",
}
#: 단계 종류가 앞 단계에서 받아야 하는 값 → 그 값을 내는 단계를 말하는 글(여럿이면 먼저 나온 것 하나로 말한다)
NEEDS = {
    "decision": "앞에 AI가 조치 후보를 내는 「판단 · 제안」 단계가 있어야 합니다",
    "chosen_skill": "앞에 「조치 후보 승인 · 반려」 단계가 있어야 합니다",
    "approved_amount": "앞에 발주할 안을 승인하는 「조치 후보 승인 · 반려」 단계가 있어야 합니다",
    "purchase_order": "앞에 「ERP 발주」 단계가 있어야 합니다",
    "recovered": "앞에 「효과 확인」 단계가 있어야 합니다",
    "handover_summary": "앞에 「교대 · 인계안 작성」 단계가 있어야 합니다",
    "sender_decision": "앞에 「교대 · 인계자 검토」 단계가 있어야 합니다",
    "candidates": "앞에 「조치 후보 조회」 단계가 있어야 합니다",
    "compliance": "앞에 「규정 검토」 단계가 있어야 합니다",
    "cause": "앞에 「원인 진단」 단계가 있어야 합니다",
    "incident": "경보로 시작하는 흐름이어야 합니다",
    "alert": "경보로 시작하는 흐름이어야 합니다",
    "pattern": "경보로 시작하는 흐름이어야 합니다",
    "asset": "시작 조건이 경보이거나, 시작 칸에 설비(asset)가 있어야 합니다",
}
#: 그림의 상자 모양 → 먼저 보일 쪽(None = 누가 하는지 먼저 묻는다)
SHAPES = {"userTask": "human", "manualTask": "human", "serviceTask": "service", "scriptTask": "service", "sendTask": "service",
          "receiveTask": "service", "businessRuleTask": "agent", "task": None}
#: 하는 쪽 → (화면 이름, 시작 조건마다 먼저 보일 단계 종류). 나머지는 「다른 종류」로 접는다
WHO = (("human", "사람", {"alert": ("task:select-or-reject", "human"), "human": ("handover:task:sender", "handover:task:receiver", "human")}),
       ("agent", "AI", {"alert": ("task:decide", "agent"), "human": ("handover:task:draft", "agent")}),
       ("service", "시스템", {"alert": ("task:command", "task:work-order", "svc:erp-po", "task:reobserve", "svc:goods-receipt", "svc:report"),
                              "human": ("svc:report", "svc:mcp-call", "svc:wait")}))

# ---------------------------------------------------------------- 설정 칸
#: 처리 결과(effect_parts.REPORT_OUTCOMES 의 열쇠) → 한 줄 설명
OUTCOMES = {
    "정상": "잘 끝났다고 알리고 사건을 닫습니다", "입고 완료": "부품이 모두 들어왔다고 알리고 사건을 닫습니다",
    "정비 요청 등록": "정비 요청을 등록했다고 알리고 사건을 닫습니다", "미달": "기준에 못 미쳤다고 알리고 책임자에게 넘깁니다",
    "지연": "기한을 넘겼다고 알리고 책임자에게 넘깁니다", "실행하지 않음": "아무 조치도 하지 않았다고 알리고 책임자에게 넘깁니다",
    "반려": "반려했다고 알리고 사건을 닫습니다", "승인 지연": "승인이 늦어진다고 알립니다. 사건은 그대로 둡니다",
    "알림": "알리기만 합니다. 사건은 그대로 둡니다",
}
#: 확인 기준으로 고를 수 있는 설비 값(가상 설비 시계열의 태그)
CRITERIA_TAGS = ({"value": "TS1", "label": "유온", "unit": "℃"}, {"value": "PS1", "label": "토출 압력", "unit": "bar"},
                 {"value": "FS1", "label": "유량", "unit": "l/min"}, {"value": "VS1", "label": "팬 진동", "unit": "mm/s"},
                 {"value": "CE", "label": "냉각 효율", "unit": "%"})
_MAIL = {"label": "메일로도 알리기", "kind": "mail", "hint": "받는 사람과 제목을 적으면 이 단계 뒤에 메일을 보냅니다. 이 PC의 시험 메일함으로만 갑니다."}
#: 단계 종류 → 설정 칸. 정본은 effect_parts.PARTS · approval_part.CONFIG 의 칸 이름이고, 여기는 그 칸을 화면이 어떻게 묻는지만 말한다
FIELDS = {
    "svc:report": {
        "outcome": {"label": "처리 결과", "kind": "outcome", "required": True},
        # empty = 비워 두었을 때 무엇이 가는가. 시계가 울려 가는 보고는 누가 무엇을 기다리는지로 저절로 만든 글을 대신 보인다(bpmn_import.late_report)
        "title": {"label": "보고 제목", "kind": "text", "placeholder": "HYD-01 처리 결과",
                  "hint": "처리 결과는 제목 앞에 저절로 붙습니다.", "empty": "비워 두면 설비 이름으로 제목을 만듭니다."},
        "summary": {"label": "보고 내용", "kind": "long", "hint": "{approved_by_name}처럼 값 이름을 중괄호로 감싸면 그 값이 들어갑니다.", "empty": "비워 두면 제목만 갑니다."},
        "notify": {"label": "더 알릴 사람", "kind": "notify", "hint": "이 처리 건에 참여한 사람에게는 늘 갑니다. 더 알릴 역할을 고릅니다."},
    },
    "svc:mcp-call": {
        "server": {"label": "도구 서버", "kind": "server", "required": True, "hint": "[도구 연결]에 등록한 서버 이름입니다."},
        "tool": {"label": "도구", "kind": "tool", "required": True},
        "arguments": {"label": "도구에 보낼 값", "kind": "json", "hint": "{asset}처럼 값 이름을 중괄호로 감싸면 그 값이 들어갑니다."},
        "effect": {"label": "이 도구가 하는 일", "kind": "yesno", "hint": "고르지 않으면 값을 바꾸는 도구로 보고 승인 뒤에만 부릅니다.",
                   "choices": [{"value": True, "label": "값을 바꾸거나 보냅니다"}, {"value": False, "label": "값을 읽기만 합니다"}]},
        "output": {"label": "결과를 담을 값 이름", "kind": "text", "placeholder": "mcp_receipt"},
        "extract": {"label": "결과에서 꺼낼 값", "kind": "json", "hint": "갈림에 쓸 값을 꺼낼 때만 적습니다."},
    },
    "svc:erp-po": {"mail": _MAIL}, "task:work-order": {
        "window_var": {"label": "정비 시각이 담긴 값", "kind": "value", "hint": "비워 두면 승인한 안의 정비 시각을 씁니다."}, "mail": _MAIL},
    "svc:wait": {
        "duration": {"label": "기다릴 시간", "kind": "duration", "hint": "시간을 정하거나, 아래에서 시각이 담긴 값을 고릅니다."},
        "until": {"label": "기다릴 시각이 담긴 값", "kind": "value"},
        "label": {"label": "기다리는 동안 보일 이름", "kind": "text"}},
    "svc:maintenance": {"work_order_var": {"label": "정비 요청이 담긴 값", "kind": "value", "placeholder": "work_order"}},
    "svc:goods-receipt": {"purchase_order_var": {"label": "발주가 담긴 값", "kind": "value", "placeholder": "purchase_order"}},
    "svc:test-run": {
        "criteria": {"label": "확인 기준", "kind": "criteria", "required": True, "choices": list(CRITERIA_TAGS),
                     "hint": "고친 결함이 드러나는 값으로 정합니다. 쿨러를 고쳤으면 유온입니다."},
        "settle": {"label": "안정될 때까지 기다릴 시간", "kind": "duration", "placeholder": "PT10M", "hint": "비워 두면 설비 시간 10분입니다."}},
    "human:approve": {
        "options": {"label": "고를 안 목록이 담긴 값", "kind": "value", "required": True, "hint": "앞 단계가 낸 목록입니다. 예: proposal.options"},
        "key": {"label": "안을 구분하는 칸 이름", "kind": "text", "placeholder": "slot"},
        "recommended": {"label": "추천안이 담긴 값", "kind": "value", "hint": "예: proposal.recommended"},
        "losers": {"label": "추천하지 않은 안이 담긴 값", "kind": "value", "hint": "예: proposal.losers"},
        "docs": {"label": "근거 자료가 담긴 값", "kind": "value", "hint": "예: proposal.docs"}},
}

# ---------------------------------------------------------------- 갈림에 쓰는 값
_YES_NO = "boolean"
#: 값 이름 → (화면 이름, 종류, 고를 값[(저장하는 값, 화면 이름)] 또는 단위). 학생이 만든 칸은 여기에 없다 — 칸에 적은 이름과 종류를 쓴다
VALUES = {
    "approval": ("승인 결과", "select", [("승인", "승인"), ("반려", "반려")]),
    "chosen_skill_kind": ("승인한 조치의 종류", "select", [("control", "설비 명령"), ("work_order", "정비 요청만"), ("purchase", "발주만"), ("other", "실행할 조치 없음")]),
    "recovered": ("설비가 회복했는가", _YES_NO, None), "received": ("모두 입고됐는가", _YES_NO, None), "passed": ("시운전을 통과했는가", _YES_NO, None),
    "approved_amount": ("승인한 금액", "number", "만 원"), "approved_qty": ("승인한 수량", "number", "개"), "approved_unit_price": ("승인한 단가", "number", "만 원"),
    "sender_decision": ("인계자 검토", "select", None), "receiver_decision": ("인수자 확인", "select", None),
    "communication_only": ("인계 확인 동의", _YES_NO, None),
    "asset": ("설비", "text", None), "pattern": ("경보 종류", "select", None),
    "approval_reason": ("승인 · 반려 사유", "text", None), "approved_by": ("승인한 사람 ID", "text", None),
    "approved_by_name": ("승인한 사람", "text", None), "approved_role": ("승인한 역할 ID", "text", None), "approved_role_name": ("승인한 역할", "text", None),
    "approved_supplier": ("승인한 공급사 ID", "text", None), "approved_supplier_name": ("승인한 공급사", "text", None),
    "approved_part_no": ("승인한 부품 번호", "text", None), "approved_option": ("승인한 안", "object", None), "chosen_option": ("승인한 조치 후보", "object", None),
    "chosen_skill": ("승인한 조치 방법 ID", "text", None), "commands": ("승인한 명령", "array", None),
    "cause": ("진단한 원인 ID", "text", None), "failure_mode": ("고장 유형 ID", "text", None), "guide_card": ("진단 기록", "object", None),
    "candidates": ("조치 후보 목록", "array", None), "compliance": ("규정 검토 결과", "object", None),
    "decision": ("AI가 낸 조치 후보", "object", None), "decision_id": ("판단 번호", "text", None),
    "alert": ("경보 원문", "object", None), "alert_id": ("경보 번호", "text", None), "incident": ("사건 번호", "text", None),
    "work_order": ("정비 요청 기록", "object", None), "purchase_order": ("발주 기록", "object", None), "goods_receipt": ("입고 기록", "object", None),
    "maintenance": ("정비 수행 기록", "object", None), "test_run": ("시운전 기록", "object", None), "result_report": ("결과 보고 기록", "object", None),
    "mcp_receipt": ("도구를 부른 결과", "object", None), "waited": ("기다린 기록", "object", None), "note": ("책임자 확인 메모", "text", None),
    "shift_label": ("인계할 교대", "text", None), "as_of": ("기준 시각", "text", None), "work_notes": ("작업 메모", "text", None),
    "handover_summary": ("인계안", "text", None), "checks": ("대조 결과", "array", None), "evidence": ("조회 근거", "array", None),
    "sender_notes": ("인계자 메모", "text", None), "receiver_notes": ("인수자 메모", "text", None),
}
#: 갈림에서 먼저 보일 값 — 길을 가르려고 낸 값이다. 학생이 만든 칸은 늘 먼저 보인다
BRANCH_FIRST = ("approval", "sender_decision", "receiver_decision", "recovered", "received", "passed", "approved_amount", "chosen_skill_kind", "asset", "pattern")
#: 시스템끼리 쓰는 ID(cause:… · role:… · user:…) — 사람이 읽거나 갈림의 기준으로 적을 수 없어 고르는 목록에 권하지 않는다. 앞 단계가 낸 값인 것은 그대로라
#: 이미 이 값을 쓰는 단계 설정은 계속 통과하고 화면에도 보인다
ID_VALUES = ("approved_by", "approved_role", "approved_supplier", "chosen_skill", "cause", "failure_mode")
#: 처리 건마다 새로 매기는 번호 — 보고 글에는 넣을 수 있지만, 늘 달라서 갈림의 기준이 되지 못한다
NUMBER_VALUES = ("decision_id", "alert_id", "incident")
OP_LABEL = {"==": "같음", "!=": "다름", ">": "초과", ">=": "이상", "<": "미만", "<=": "이하"}
#: 교대 인계안 작성이 시작할 때 받는 값을 시작 창이 어떻게 묻는지(칸의 정본은 handover.START_INPUTS)
START_INPUT = {"asset": {"input": "asset", "choices": list(ASSETS)}, "as_of": {"input": "datetime"}}


def tool_title(activity: dict) -> str:
    """정의의 단계 → 단계 종류의 화면 이름. 학생이 칸을 만든 단계(formHandler:u_…)는 누가 하는지로 말한다."""
    from . import approval_part, effect_parts      # 두 모듈이 이 사전을 읽어도 순환하지 않게
    tool = str(activity.get("tool") or "")
    key = TOOL_PART.get(tool) or effect_parts.BY_TOOL.get(tool)
    if key is None:
        key = "agent" if activity.get("agentMode") else approval_part.KEY if activity.get("approval") else "human"
    return PARTS[key][0]


def duration_text(value) -> str | None:
    """「PT10M」 → 「10분」, 「P6D」 → 「6일」, 「PT1H30M」 → 「1시간 30분」. 시간 꼴이 아니면 None."""
    m = re.fullmatch(r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?", value) if isinstance(value, str) else None
    said = " ".join(f"{int(n)}{unit}" for n, unit in zip(m.groups(), ("일", "시간", "분", "초")) if n) if m else ""
    return said or None


_DRAWN_SPAN = re.compile(r"(?:(\d+)\s*일)?\s*(?:(\d+)\s*시간)?\s*(?:(\d+)\s*분)?\s*(?:(\d+)\s*초)?\s*(?:뒤|후|경과|초과|이내|안에|대기)?")


def drawn_seconds(name) -> int | None:
    """그림의 시계에 적은 글이 시간뿐이면(「10분」 · 「1시간 30분 뒤」) 그 초, 아니면(「승인 지연」 · 빈 글) None — 시간은 단계의 이름이 아니다."""
    m = _DRAWN_SPAN.fullmatch(name.strip()) if isinstance(name, str) else None
    if not m or not any(m.groups()):
        return None
    return sum(int(n) * k for n, k in zip(m.groups(), (86400, 3600, 60, 1)) if n)


def late_name(host: str) -> str:
    """시계가 붙은 단계(host)가 기한을 넘긴 일의 이름 — 그림의 시계에 이름이 없거나 시간만 적혀 있을 때 처리 건의 진행 상황이 이 이름으로 보인다."""
    return f"{host} 지연" if host else "시간 초과"


def value_label(name: str) -> str:
    """값의 화면 이름. 사전에 없으면(학생이 지은 이름) 이름 그대로."""
    return VALUES[name][0] if name in VALUES else name
