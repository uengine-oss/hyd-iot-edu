"""사건(Incident)의 상태 표 · 시한 · 에스컬레이션 사유 문장 — machine.py 가 사건을 이 상태들로 옮긴다.

    GUIDE_RECEIVED → AWAITING_APPROVAL → CMD_ISSUED → AWAITING_ACK → ACKED → RE_OBSERVING → RESOLVED(회복 확인)
    설비 명령 없이 실행하는 승인: AWAITING_APPROVAL → APPROVED_EXECUTING → (정비 요청 접수) WORK_ORDER_CREATED → (효과 확인) RE_OBSERVING → RESOLVED
    승인 단계가 둘 이상이면 사건은 마지막 승인에서 옮긴다(instances._incident_approved). 앞 조치가 듣지 않아 흐름이 다시 판단으로 돌아가면 앞 명령은
    이력(Incident.superseded)으로 옮기고 AWAITING_APPROVAL 로 돌아간다(machine.on_recheck_reopen).
    닫는 일(CLOSED · ESCALATED · REJECTED_BY_OPERATOR · AWAITING_CLEAR)은 결과 보고와 처리 건의 끝이 machine.closing 표 하나로 한다.
    RESOLVED_WITHOUT_ACTION 은 승인 전에 경보가 스스로 풀린 끝이다.

회복 기준(태그 · 비교 · 한계)은 처리 건 정의의 alertPolicy 하나가 갖는다(코드에 사본을 두지 않는다 — P1-20). 상태 · 사유의 사람 이름은
이 파일 하나가 갖고 다른 모듈은 state_label · escalation_cause 로 읽는다.
"""
from hydcommon.words import particle

# (state id, 사람 이름, BPMN element type)
# APPROVED_EXECUTING: 사람이 승인했고 승인한 안에 이 흐름이 낼 설비 명령이 없다 — 흐름의 승인 뒤 단계(정비 요청 · 발주 · 내 시스템 호출 · 기다림 ·
# 효과 확인)가 실행하는 중이다(machine.on_flow_approved). 승인 전에만 여는 문(판단 접수 · 원인 진단 바꾸기 · 승인 · 반려 · 설비 명령)은 이 상태에서
# 닫히고, 이 상태의 경보 해제는 「조치 전 자연 회복」이 아니다. 설비 명령이 있는 승인은 명령 단계가 CMD_ISSUED 로 바로 옮긴다
# ACKED: 설비가 명령을 실행했다고 답했다. 효과를 재는 단계가 시작해야 RE_OBSERVING 이 된다(machine.on_reobserve_started)
# WORK_ORDER_CREATED: 정비 요청을 등록했다 — 정비를 한 것도 사건이 끝난 것도 아니다. 끝은 machine.closing 표가 정한다
STEPS = [
    ("GUIDE_RECEIVED", "경보 받음", "startEvent"),
    ("AWAITING_APPROVAL", "담당자 승인 대기", "userTask"),
    ("APPROVED_EXECUTING", "승인 — 흐름이 실행 중", "serviceTask"),
    ("CMD_ISSUED", "설비 명령 보냄(유효 120초)", "serviceTask"),
    ("AWAITING_ACK", "설비 응답 기다림(30초)", "receiveTask"),
    ("ACKED", "설비 응답 받음", "intermediateEvent"),
    ("RE_OBSERVING", "효과 확인 중(설비 시간 15분)", "timerEvent"),
    ("RESOLVED", "회복 판정(경보 해제 · 회복 기준 충족)", "exclusiveGateway"),
    ("WORK_ORDER_CREATED", "정비 요청 등록", "serviceTask"),
    ("AWAITING_CLEAR", "결과 보고 뒤 경보 해제 기다림", "intermediateEvent"),
    ("CLOSED", "종결", "endEvent"),
]
FAILURE_STATES = {
    "ESCALATED": "책임자 확인",
    "REJECTED_BY_OPERATOR": "담당자 반려",
    "RESOLVED_WITHOUT_ACTION": "조치 전 자연 회복(경보 해제)",
}
TERMINAL = {"CLOSED", "ESCALATED", "REJECTED_BY_OPERATOR", "RESOLVED_WITHOUT_ACTION"}

ACK_TIMEOUT_S = 30           # wall clock (v3 7.3) — 명령 단계 행의 마감(due_date)으로 저장해 폴링이 판정한다
CMD_EXPIRY_S = 120           # wall clock (v3 7.2)
REOBSERVE_SIM_S = 15 * 60    # simulated seconds; divided by TIME_SCALE — 재관측 단계 행의 마감으로 저장한다(service_parts._reobserve)
REOBSERVE_MAX_EXTENSIONS = 3   # extra third-windows while the value is already inside the limit but the detector CLEAR (hysteresis held 60 s)
                               # has not landed yet. A072 run 4 (1x): one extension ended 3 s before CLEAR arrived → MITIGATION_FAILED on a recovered plant.
#: 결과 보고가 정상(ok)인데 원천 경보가 아직 켜져 있을 때 해제를 기다리는 시간(machine.on_result_report → AWAITING_CLEAR). 결과 보고는 흐름이 정한
#: 판정이라 따르지만, 경보가 켜진 채 「종결」로 닫으면 학생은 보고만 하면 고쳐진다고 믿는다(2026-11-25 감사 — 학생 현장 흐름: 승인 → 도구 호출 →
#: 결과 보고). 시계는 경보를 내는 쪽의 시계다(engine 머리말 「시간 규칙」 — clear_wait_s): 가상 설비 사건은 설비 시간(감지기가 설비 시간으로 해제한다),
#: 그 밖의 현장은 벽시계(실제 현장의 30분은 30분이다). 효과 확인 창(REOBSERVE_SIM_S)과 그 연장을 모두 덮는 길이다.
CLEAR_WAIT_S = 30 * 60


def state_label(state: str | None) -> str:
    """사건 상태 → 사람 이름(처리 기록 · 거절 사유 · 작업지시 문장이 같은 이름을 쓴다). 표에 없는 상태는 사건 기록이 어긋난 것 — 실패한다."""
    names = dict((s, label) for s, label, _ in STEPS) | FAILURE_STATES
    if state not in names:
        raise ValueError(f"사건 상태 {state!r}{particle(state, '은')} 사건 상태 표(definition.STEPS · FAILURE_STATES)에 없습니다")
    return names[state]


def clear_wait_s(asset: str, time_scale: float) -> float:
    """결과 보고 뒤 원천 경보 해제를 기다리는 벽시계 초(CLEAR_WAIT_S). 가상 설비 셋(hydcommon.topics.ASSETS — engine.plant_case 와 같은 기준)의
    사건은 설비 시간이라 배속(TIME_SCALE)으로 나누고, 그 밖의 설비 · 시스템의 사건은 그대로(벽시계)다."""
    from hydcommon.topics import ASSETS
    return CLEAR_WAIT_S / time_scale if asset in ASSETS else float(CLEAR_WAIT_S)


def clear_wait_words(asset: str) -> str:
    """해제 시한을 사람 말로 — 사유 문장(CLEAR_TIMEOUT)과 사건 이력이 같은 말을 쓴다."""
    from hydcommon.topics import ASSETS
    return f"설비 시간 {CLEAR_WAIT_S // 60}분" if asset in ASSETS else f"{CLEAR_WAIT_S // 60}분"


def as_json() -> dict:
    return {"steps": [{"id": s, "label": l, "type": t} for s, l, t in STEPS],
            "failure": [{"id": k, "label": v} for k, v in FAILURE_STATES.items()],
            "terminal": sorted(TERMINAL),
            "timers": {"ack_timeout_s": ACK_TIMEOUT_S, "cmd_expiry_s": CMD_EXPIRY_S,
                       "reobserve_sim_s": REOBSERVE_SIM_S, "reobserve_max_extensions": REOBSERVE_MAX_EXTENSIONS,
                       "clear_wait_s": CLEAR_WAIT_S}}


#: ESCALATED(책임자 확인) 사유 코드 — Incident.reason 은 「코드: 뒤에 붙는 말」이다. 문장은 escalation_cause 하나가 갖는다.
PROCESS_ENDED = "PROCESS_ENDED"            # 처리 건이 조치를 끝내지 못하고 끝났다(사람이 닫음 · 시한 …) — 뒤에 끝난 곳의 이름
GATEWAY_REJECTED = "GATEWAY_REJECTED"      # 명령 관문이 명령을 설비로 보내지 않았다 — 뒤에 관문의 까닭
TRIPPED_BEFORE_ACTION = "TRIPPED_BEFORE_ACTION"   # 승인 전에 경보가 풀렸는데 설비가 보호 정지 중이었다 — 뒤에 보호 정지 이름
TRIPPED_AFTER_ACTION = "TRIPPED_AFTER_ACTION"     # 승인 뒤 설비가 보호 정지했다 — 식은 값은 조치의 효과가 아니다. 뒤에 보호 정지 이름
RESULT_REPORT = "RESULT_REPORT"            # 결과 보고가 미달 · 지연으로 사건을 닫았다 — 결과 보고의 글이 그 문장이다
OUTSIDE_CHANGE = "OUTSIDE_CHANGE"          # 처리 건이 열린 뒤 설비가 승인한 길 밖에서 바뀌었다(machine.outside_change) — 뒤에 그 변화
OUTSIDE_UNKNOWN = "OUTSIDE_UNKNOWN"        # 승인 전에 경보가 풀렸는데 그때까지 바깥 변화가 있었는지 모른다(main.outside_at_clear) — 뒤에 무엇이 끊겼는지
CLEAR_TIMEOUT = "CLEAR_TIMEOUT"            # 결과 보고(정상) 뒤 원천 경보가 CLEAR_WAIT_S 안에 풀리지 않았다 — 뒤에 시한(clear_wait_words)
CLEAR_UNPROVEN = "CLEAR_UNPROVEN"          # 경보는 풀렸지만 승인한 조치의 효과인지 알 수 없다 — 뒤에 그 까닭(문장)
BUSINESS_OPEN = "BUSINESS_OPEN"            # 재고 · 정기 정비 일이 끝났다는데 업무 시스템의 값은 아직 그대로다 — 뒤에 그 값(문장)

#: 명령이 설비에서 실행되지 않은 것이 확실한 사유와, 실행됐는지 알 수 없는 사유 — 결과 보고가 「정상」이라고 적지 못하게 하는 자리(service_parts)와
#: 냉각 명령 단계의 결과(instances)가 이 표를 읽는다
NOT_EXECUTED = {"PLC REJECTED": "REJECTED", GATEWAY_REJECTED: "BLOCKED"}
EXECUTION_UNKNOWN = {"ACK_TIMEOUT": "NO_ANSWER", "CMD_SEND_FAILED": "NOT_SENT", "PROCESS_RESTART_REVIEW": "NO_ANSWER"}


def command_result(reason: str | None) -> str | None:
    """사건이 책임자 확인이 된 까닭이 「명령이 실행되지 않음 · 실행됐는지 모름」이면 그 갈래(REJECTED · BLOCKED · NO_ANSWER · NOT_SENT), 아니면 None."""
    code = str(reason or "").partition(":")[0]
    return NOT_EXECUTED.get(code) or EXECUTION_UNKNOWN.get(code)


def command_unrun(reason: str | None) -> str | None:
    """승인한 설비 명령이 실행되지 않았다(실행됐는지 모른다)는 사실 한 문장 — 그 뒤에 한 정비로 결과가 따로 정해진 보고에 붙인다. 그런 까닭이 아니면 None."""
    result, detail = command_result(reason), str(reason or "").partition(":")[2].strip()
    return {"REJECTED": f"승인한 설비 명령은 설비가 거절해 실행되지 않았습니다({detail or '까닭 없음'})",
            "BLOCKED": f"승인한 설비 명령은 명령 관문이 막아 실행되지 않았습니다({detail or '까닭 없음'})",
            "NO_ANSWER": "승인한 설비 명령은 설비의 답을 받지 못해 실행됐는지 알 수 없습니다",
            "NOT_SENT": "승인한 설비 명령은 보내는 중에 연결이 끊겨 설비에 닿았는지 알 수 없습니다"}.get(result)


#: 끝난(CLOSED) 사건을 왜 그렇게 닫았는가 — Incident.closing 의 kind → 문장(alert_on 만 책임자 확인이 된 사건의 것이다 — machine.on_reobservation). 뒤에 붙는 말(detail)이 있으면 {detail} 자리에 든다.
CLOSING = {
    "recovered": "효과 확인에서 회복을 확인하고 끝냈습니다",
    "cleared": "경보가 풀린 것을 확인하고 끝냈습니다",
    "settled": "업무 시스템의 값으로 확인하고 끝냈습니다({detail})",
    "recheck": "승인한 일은 마쳤습니다. {detail}",
    "effect_unchecked": "설비 명령은 실행됐지만 효과는 확인하지 않고 끝났습니다",
    "result_unchecked": "승인한 일은 냈고 결과는 확인하지 않고 끝났습니다{detail}",
    "taken_over": "같은 경보가 다시 울려 지금 이 경보를 받는 「{detail}」 흐름이 새 처리 건으로 이어받았습니다",
    "late": "새 승인을 기다리는 동안 경보가 풀려 끝냈습니다. 앞서 실행한 조치가 늦게 효과를 냈을 수 있습니다",
    "alert_on": "효과 확인에서 값은 기준 안으로 돌아왔지만 경보가 꺼지지 않았습니다",
}


def close_note(state: str | None, reason: str | None, closing: dict | None) -> str | None:
    """끝난 사건을 왜 그렇게 닫았는지 한 문장(사건 응답의 closeNote · 결과 보고의 incident_note). 끝나지 않았거나 할 말이 없으면 None."""
    if state == "ESCALATED":
        if reason == "MITIGATION_FAILED":
            return CLOSING["alert_on"] if (closing or {}).get("kind") == "alert_on" else "효과 확인에서 값이 기준 안으로 돌아오지 않았습니다"
        cause = escalation_cause(reason)
        return cause[0] if cause else None
    if state == "CLOSED" and closing:
        return CLOSING[closing["kind"]].format(detail=closing.get("detail") or "")
    return None


def escalation_cause(reason: str | None) -> tuple[str, bool] | None:
    """ESCALATED 사건의 사유(Incident.reason) → (사람이 읽는 까닭, 효과 확인으로 판정했는가).
    효과 확인 미달(MITIGATION_FAILED)과 결과 보고가 직접 올린 것(RESULT_REPORT)은 None — 흐름의 보고 글이 맞다.
    명령 거절 · 응답 없음 · 다시 켜짐 같은 다른 사유는 미달이 아니므로 결과 보고가 이 문장을 싣는다. 모르는 사유 코드는 사건 기록이
    어긋난 것이라 좌표를 붙여 실패한다(코드를 문장에 그대로 싣지 않는다 — P1-26)."""
    if reason in (None, "MITIGATION_FAILED", RESULT_REPORT):     # None: 결과 보고가 사유 없이 닫던 고침 전 기록(P1-31) — 같은 뜻
        return None
    if not isinstance(reason, str) or not reason:
        raise ValueError(f"책임자 확인 사유 {reason!r}{particle(reason, '을')} 읽을 수 없습니다")
    code, _, detail = reason.partition(":")
    detail = detail.strip()
    if code == "PLC REJECTED":
        return (f"설비가 명령을 거절했습니다({detail or '까닭 없음'}). 명령이 실행되지 않아 효과를 확인하지 않았습니다. 운전 모드와 안전 연동(인터록)을 확인하세요", False)
    if code == GATEWAY_REJECTED:
        return (f"명령 관문이 명령을 설비로 보내지 않았습니다({detail or '까닭 없음'}). 명령이 실행되지 않아 효과를 확인하지 않았습니다", False)
    if code == "ACK_TIMEOUT":
        return (f"설비가 {ACK_TIMEOUT_S}초 안에 답하지 않아 명령이 실행됐는지 알 수 없습니다. 효과를 확인하지 않았습니다. 설비 상태와 통신 연결을 확인하세요", False)
    if code == "CMD_SEND_FAILED":
        return ("명령을 보내는 중에 연결이 끊겨 설비에 닿았는지 알 수 없습니다. 같은 명령을 다시 보내지 않았고 효과도 확인하지 않았습니다. 설비 상태를 확인하세요", False)
    if code == "PROCESS_RESTART_REVIEW":
        return ("설비의 답을 기다리는 중에 흐름 엔진이 다시 켜져 명령이 실행됐는지 알 수 없습니다. 효과를 확인하지 않았습니다. 설비 상태를 확인하세요", False)
    if code == "UNSUPPORTED_RECOVERY_CRITERION":
        return ("이 경보에는 회복 기준이 없어 효과 확인으로 판정하지 못했습니다", True)
    if code == "UNSUPPORTED_ALERT_PATTERN":
        # 이 사건을 연 흐름이 이 경보 종류를 받지 않는다(Incident.supported — 경보 정책의 triage 길). 회복 기준(시계열 태그)은 선택이라 까닭이 아니다
        return ("이 경보를 받는 배포된 흐름이 없어 현장 검토로 넘겼습니다. 현장 검토에서 처리하거나, 이 경보를 받는 흐름을 배포하세요", False)
    if code == TRIPPED_BEFORE_ACTION:
        return (f"승인 전에 경보가 풀렸지만 설비가 보호 정지({detail or '까닭 없음'}) 중이었습니다. 나아진 것이 아니라 설비가 멈춰 값이 내려간 것입니다. "
                "보호 정지의 원인과 설비 상태를 확인하세요", False)
    if code == TRIPPED_AFTER_ACTION:
        return (f"승인한 뒤 설비가 보호 정지({detail or '까닭 없음'})했습니다. 값이 내려간 것은 조치의 효과가 아니라 설비가 멈췄기 때문이라 회복으로 "
                "보지 않습니다. 보호 정지의 원인과 설비 상태를 확인하세요", True)
    if code == OUTSIDE_CHANGE:
        return (f"처리 건이 열린 뒤 승인한 조치가 아닌 다른 조작으로 설비가 바뀌었습니다({detail or '무엇인지 기록 없음'}). 바뀐 뒤의 값으로는 저절로 나아졌는지도, "
                "승인한 조치가 효과를 냈는지도 알 수 없습니다. 설비 상태를 확인하세요", False)
    if code == OUTSIDE_UNKNOWN:
        return (f"승인 전에 경보가 풀렸지만, 그 전에 다른 조작으로 설비가 바뀌었는지 알 수 없습니다({detail or '무엇이 끊겼는지 기록 없음'}). "
                "그동안 현장 조작이나 설비 초기화가 있었는지 확인하세요", False)
    if code == CLEAR_TIMEOUT:
        return (f"결과 보고는 정상이었지만 경보가 {detail or '정한 시간'} 안에 풀리지 않았습니다. 조치가 효과를 냈는지 확인되지 않았습니다. 설비 상태와 "
                "경보를 보낸 쪽을 확인하세요", False)
    if code == CLEAR_UNPROVEN:
        return (f"경보는 풀렸지만 {detail or '그 까닭을 알 수 없습니다'}. 승인한 조치의 효과인지 알 수 없습니다. 설비 상태를 확인하세요", False)
    if code == BUSINESS_OPEN:
        return (f"처리 건은 끝났지만 업무 시스템의 값은 아직 그대로입니다({detail or '값 없음'}). 남은 일을 확인하세요", False)
    if code == PROCESS_ENDED:
        return (f"조치를 끝내지 못하고 처리 건이 끝났습니다(끝난 곳: {detail or '기록 없음'}). 설비 상태를 확인하세요", False)
    raise ValueError(f"책임자 확인 사유 {reason!r}의 문장이 없습니다(definition.escalation_cause)")
