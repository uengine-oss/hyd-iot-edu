"""Incident state machine (L9, pure logic). IO happens through the Effects interface so it can be unit-tested.

v3 section 9 sequence: approve → action.cmd (expiresAt = +120 s) → ACK within 30 s → re-observe 15 min (÷ TIME_SCALE)
→ CLEAR and the pattern's recovery criterion → work order → close. Failures escalate; the process never retries a command.

사건을 닫는 일은 한 표가 한다(closing): 결과 보고가 났을 때(on_result_report)와 처리 건이 끝났을 때(on_process_ended)가 같은 표를 지난다. 전에는
정비 요청 등록 · 입고 확인 · 결과 보고 · 처리 건의 끝이 저마다 닫아, 정비도 하기 전에 「종결」이 되거나 회복을 확인한 건이 「책임자 확인」이 됐다.

시한은 여기서 재지 않는다(메모리 타이머 없음). ACK 마감(ack_due_at)은 사건에 적고, 명령 단계 작업 행이 그 시각을 저장해 폴링이
판정한다(on_ack_timeout). 재관측 창 · 연장 · 판정 규칙은 재관측 단계 하나(service_parts._reobserve)가 갖고, 이 기계는 그 시작과 판정을
사건에 적기만 한다(on_reobserve_started · on_reobservation). 그래서 process 가 다시 켜져도 재관측은 저장한 마감으로 이어진다.
결과 보고(정상) 뒤 원천 경보 해제를 기다리는 마감(clear_due_at)도 사건에 적고, 처리 건이 끝난 뒤라 폴링이 사건 기록으로 판정한다(on_clear_timeout).
"""
from hydcommon.words import particle
from dataclasses import dataclass, field
from copy import deepcopy
from datetime import datetime, timezone
import functools
import itertools
import secrets
import threading

from hydcommon.timeutil import KOREA, korea_text, now_iso, parse_iso, plus_seconds, to_iso
from . import definition as d

_cmd_seq = itertools.count(1)
_inc_seq = itertools.count(1)

# A143 (remaining-sweep 13): Incidents and decisions are mutated on the event-loop thread (legacy handlers, timers) and on
# executor threads (instance-mode hooks, approval delivery), and store.save() snapshots them from either side. Every
# transition below and every snapshot capture (store.Store.save) holds this lock, so a snapshot never contains a state
# that disagrees with its own history and a decision is never captured between clear() and update(). Re-entrant: a
# transition's Effects may persist. Nothing blocking (network, DB) runs under it — the callers do their I/O before or
# after the transition (command: Kafka between on_approve and on_command_sent; re-observation: tag reads before
# on_reobservation; enterprise: exec_skill before record_execution / on_work_order).
STATE_LOCK = threading.RLock()


def _transition(fn):
    @functools.wraps(fn)
    def locked(*args, **kwargs):
        with STATE_LOCK:
            return fn(*args, **kwargs)
    return locked


def new_incident_id(now: datetime | None = None) -> str:
    """INC-MMDD-NN plus a random suffix: unique across container restarts (the id keys audit rows and the ontology Incident node).
    MMDD 는 한국 날짜다 — 컨테이너 시계(UTC)의 날짜로 적으면 한국 시각 새벽 사건의 번호가 전날로 보였다(2026-11-25 감사의 시각 규칙, hydcommon.timeutil.KOREA)."""
    now = (now or datetime.now(timezone.utc)).astimezone(KOREA)
    return f"INC-{now.strftime('%m%d')}-{next(_inc_seq):02d}-{secrets.token_hex(2)}"


class Effects:
    def emit_audit(self, evt: dict) -> None: ...


@dataclass
class Incident:
    id: str
    asset: str
    alert_id: str
    card: dict
    state: str = "GUIDE_RECEIVED"
    reason: str | None = None
    history: list[dict] = field(default_factory=list)
    cmd_id: str | None = None
    approval_id: str | None = None      # A148: the approval ledger record id the gateway matches the command against
    expires_at: str | None = None
    ack_due_at: str | None = None       # 명령을 보낸 뒤 ACK 를 기다리는 마감(벽시계, definition.ACK_TIMEOUT_S) — 명령 단계 행이 이 시각을 저장한다
    clear_due_at: str | None = None     # 결과 보고(정상) 뒤 원천 경보 해제를 기다리는 마감(definition.clear_wait_s) — 폴링이 사건 기록으로 판정한다
    approved_by: str | None = None
    actions: list[dict] = field(default_factory=list)
    ack: dict | None = None
    cleared: bool = False
    work_order: dict | None = None
    work_order_request: dict | None = None
    reobs_extensions: int = 0
    created: str = field(default_factory=now_iso)
    closed: str | None = None
    recovery_policy: dict | None = None
    superseded: list[dict] = field(default_factory=list)   # commands/work orders of generations retired by rework (A072)
    reobs_series: dict | None = None    # A161-G3: the recovery tag's sampled values during the re-observation window (reobs_series.py)
    outside_at_open: dict | None = None  # 이 판단이 시작된 때(since)의 그 설비 바깥 변화 기록(plant.status outside) — outside_change 가 이것과 견준다
    since_at: str | None = None         # 다시 판단으로 돌아간 때(on_recheck_reopen · on_rework_reopen). 보호 정지 · 바깥 변화는 이 뒤의 것만 본다(since)
    repeats: list[dict] = field(default_factory=list)   # 이 건이 열려 있는 동안 또 울린 같은 경보 [{alertId, t, cleared}] (on_repeat)
    repeat_count: int = 0               # 또 울린 횟수 전체(repeats 는 최근 REPEATS_KEPT 건만 든다)
    clear_doubt: str | None = None      # 경보가 풀렸지만 조치의 효과라고 볼 수 없는 까닭(보호 정지) — closing 이 읽는다
    closing: dict | None = None         # 왜 그렇게 닫았는가 {kind, detail} — 문장은 definition.close_note
    taken_over: dict | None = None      # 같은 경보를 이어받은 새 처리 건 {instance, incident, name, t} — 새로 배포한 흐름이 그 뒤의 경보를 맡았다(on_taken_over)

    @property
    def since(self) -> str:
        """지금 판단이 시작된 때 — 처음이면 사건이 열린 때, 흐름이 다시 판단으로 돌아갔으면 그때."""
        return self.since_at or self.created

    @property
    def executed(self) -> bool:
        """지금 판단의 설비 명령이 실행됐는가(설비가 실행 완료로 답함)."""
        return bool(self.cmd_id) and (self.ack or {}).get("result") == "DONE"

    @property
    def recovered(self) -> bool:
        """지금 판단의 마지막 효과 확인이 회복이었는가 — 그 뒤 다시 재기 시작했거나 다시 판단으로 돌아갔으면 아니다."""
        for h in reversed(self.history):
            if h.get("state") == "RESOLVED":
                return True
            if h.get("state") in ("RE_OBSERVING", "AWAITING_APPROVAL"):
                return False
        return False

    @property
    def acted(self) -> bool:
        """지금 판단에서 승인한 조치가 실행에 들어갔는가 — 마지막 승인 대기 뒤에 실행 쪽 상태를 지났다. 조치 전에 책임자 확인이 된 사건(보호 정지로 풀림 …)은 아니다."""
        for h in reversed(self.history):
            if h.get("state") == "AWAITING_APPROVAL":
                return False
            if h.get("state") not in d.TERMINAL and h.get("state") != "GUIDE_RECEIVED":
                return True
        return False

    def owns_alert(self, alert_id: str | None) -> bool:
        """이 사건을 연 경보이거나, 이 사건이 열려 있는 동안 또 울려 여기에 적힌 경보인가."""
        return alert_id is not None and (alert_id == self.alert_id or any(x.get("alertId") == alert_id for x in self.repeats))

    def outlived(self, alert: dict) -> bool:
        """이 사건에 또 울림으로 적혔다가 번호가 잘려 나갔을(REPEATS_KEPT) 경보인가 — 같은 설비 · 같은 종류의 경보가 그만큼 울린 사건이 이것이다. 그
        뒤에 울린 경보가 켜졌는지는 남은 번호가 말하므로, 잘린 경보의 해제로 바꿀 것은 없다(on_alert)."""
        return (self.repeat_count > len(self.repeats) and alert.get("asset") == self.asset and alert.get("pattern", self.pattern) == self.pattern
                and not self.owns_alert(alert.get("alertId")))

    @property
    def pattern(self) -> str | None:
        return ((self.card or {}).get("alert") or {}).get("pattern")

    @property
    def recovery(self) -> tuple[str, str, float] | None:
        """(tag, op, limit) the re-observation reads for this incident's alert pattern — 사건을 연 흐름의 경보 정책(alertPolicy)이 정한
        기준 하나(코드 상수로 대신하지 않는다 — P1-20). 정책의 패턴이 다르거나 기준이 없으면 None(재관측으로 판정할 기준이 없다)."""
        policy = self.recovery_policy or {}
        if policy.get('pattern') != self.pattern:
            return None
        criterion = policy.get('criterion')
        return tuple(criterion) if criterion else None

    @property
    def supported(self) -> bool:
        """이 사건을 연 흐름이 이 경보 종류를 받는가(경보 정책의 response 길). 시계열 회복 기준(recovery)은 선택이다 — 없으면 회복은 원천의
        해제뿐이고(alert_policy 머리말), 그래도 받는 경보다. 받지 않는 경보(triage)의 사건은 처음부터 현장 검토다."""
        policy = self.recovery_policy or {}
        return policy.get('pattern') == self.pattern and policy.get('route') == 'response'

    @classmethod
    def from_card(cls, incident_id: str, card: dict, recovery_policy: dict) -> "Incident":
        """경보 하나의 사건. recovery_policy = 그 경보를 받은 흐름의 경보 정책(alert_policy.for_definition) — 없으면 만들지 않는다."""
        alert = card.get("alert") or {}
        card = dict(deepcopy(card), incident=incident_id)
        if not isinstance(recovery_policy, dict) or 'criterion' not in recovery_policy:
            raise ValueError(f"사건 {incident_id}: 경보 정책(회복 기준)이 없는 사건은 만들지 않습니다")
        return cls(id=incident_id, asset=alert.get("asset", "?"), alert_id=alert.get("alertId", "?"), card=card,
                   recovery_policy=deepcopy(recovery_policy))

    def to_dict(self) -> dict:
        # pattern: 이 사건을 연 경보의 종류(이상 패턴 코드) — 목록 응답은 card 를 싣지 않으므로(크다) 화면이 이름을 쓰려면 이 칸이 있어야 한다
        return {"id": self.id, "asset": self.asset, "alertId": self.alert_id, "pattern": self.pattern, "state": self.state, "reason": self.reason,
                "history": self.history, "cmdId": self.cmd_id, "approvalId": self.approval_id, "expiresAt": self.expires_at,
                "ackDueAt": self.ack_due_at, "clearDueAt": self.clear_due_at, "approvedBy": self.approved_by,
                "actions": self.actions, "ack": self.ack, "cleared": self.cleared, "workOrder": self.work_order,
                "workOrderRequest": self.work_order_request,
                "reobsExtensions": self.reobs_extensions,
                "recoveryPolicy": self.recovery_policy, "superseded": self.superseded, "reobsSeries": self.reobs_series,
                "repeats": repeats_view(self.repeat_count, self.repeats),
                "closeNote": d.close_note(self.state, self.reason, self.closing), "takenOver": self.taken_over,
                "created": self.created, "closed": self.closed, "card": self.card, "terminal": self.state in d.TERMINAL}


#: 사건이 들고 있는 또 울린 경보의 수 — 감지 프로그램이 잘못돼 분마다 백 번을 보내도 사건 기록이 끝없이 자라지 않게. 횟수는 repeat_count 가 센다
REPEATS_KEPT = 200


def repeats_view(count: int, repeats: list[dict]) -> dict | None:
    """화면이 읽는 「또 울림」: 횟수 · 마지막 때 · 최근 스무 번의 때와 경보 번호. 없으면 None."""
    if not count:
        return None
    times = [x.get("t") for x in repeats[-20:]]
    return {"count": count, "last_at": times[-1] if times else None, "times": times, "alerts": [x.get("alertId") for x in repeats[-20:]]}


def _go(inc: Incident, state: str, note: str | None = None, reobservation: dict | None = None) -> None:
    """사건 이력 한 줄. reobservation = 재관측 시작 · 판정의 칸(화면이 문장에서 뽑지 않게): tag · op · limit · sim_s, 판정이면 value(못 읽었으면
    None) · cleared · recovered · extensions."""
    inc.state = state
    if state not in d.TERMINAL:
        inc.closed, inc.closing = None, None         # 효과를 다시 재거나 다시 판단하면 앞서 적은 끝은 지금 사실이 아니다(이력에는 남는다)
    entry = {"state": state, "t": now_iso(), "note": note}
    if reobservation is not None:
        entry["reobservation"] = dict(reobservation)
    inc.history.append(entry)
    if state in d.TERMINAL:
        inc.closed = now_iso()


def _audit(inc: Incident, fx: Effects, actor: str, event: str, detail: dict | None = None) -> None:
    fx.emit_audit({"t": now_iso(), "incident": inc.id, "asset": inc.asset, "actor": actor, "event": event, "detail": detail or {}})


# ---------------------------------------------------------------- transitions
@_transition
def on_card(inc: Incident) -> None:
    inc.history.append({"state": "GUIDE_RECEIVED", "t": now_iso(), "note": f"alert {inc.alert_id}"})
    if not inc.supported:
        inc.reason='UNSUPPORTED_ALERT_PATTERN'
        _go(inc,'ESCALATED',inc.reason)
    else:
        _go(inc, "AWAITING_APPROVAL")


@_transition
def on_repeat(inc: Incident, alert: dict, fx: Effects) -> bool:
    """이 건이 아직 열려 있는데 같은 설비에서 같은 종류의 경보가 또 왔다 — 새 사건을 만들지 않고 여기에 때를 적는다. 경보가 지금 켜져 있으므로
    앞서 풀린 것으로 적었어도 다시 켜진 것으로 되돌린다. 같은 경보 번호를 다시 받은 것이면 그대로(False)."""
    if inc.owns_alert(alert.get("alertId")):
        return False
    if alert.get("asset") != inc.asset or alert.get("pattern") != inc.pattern:
        raise ValueError(f"사건 {inc.id}에 다른 설비 · 다른 종류의 경보를 또 울림으로 적지 않습니다")
    inc.repeat_count += 1
    inc.repeats.append({"alertId": alert["alertId"], "t": alert.get("t") or now_iso(), "cleared": False})
    del inc.repeats[:-REPEATS_KEPT]
    inc.cleared, inc.clear_doubt = False, None
    _audit(inc, fx, "detector", "ALERT_REPEATED", {"alertId": alert["alertId"], "count": inc.repeat_count})
    return True


@_transition
def on_taken_over(inc: Incident, by: dict, fx: Effects) -> bool:
    """이 사건이 열려 있는데 같은 경보가 또 왔고, 지금 그 경보를 받는 흐름(새로 배포한 흐름 · 새 판본)이 새 처리 건으로 이어받았다. by = 그 처리 건
    {instance, incident, name(흐름 이름)}. 여기서는 적기만 한다 — 이미 한 조치의 뒷일은 이 처리 건이 마치고, 새 승인은 받지 않는다(on_yielded)."""
    if inc.taken_over is not None:
        return False
    inc.taken_over = dict(by, t=now_iso())
    _audit(inc, fx, "process", "ALERT_TAKEN_OVER", inc.taken_over)
    return True


@_transition
def on_yielded(inc: Incident, fx: Effects) -> bool:
    """같은 경보를 새 처리 건이 이어받은 사건이 승인을 기다리고 있다 — 두 처리 건이 저마다 승인받아 같은 조치를 두 번 내지 않게 이쪽을 끝낸다. 승인을 기다리는
    사건이 아니면 그대로(False): 이미 승인한 조치는 끝까지 간다."""
    if inc.taken_over is None or inc.state != "AWAITING_APPROVAL" or not inc.supported:
        return False
    _audit(inc, fx, "process", "INCIDENT_CLOSED", {"closing": "taken_over", **inc.taken_over})
    _close(inc, "taken_over", "같은 경보를 새 처리 건이 이어받음", inc.taken_over["name"])
    return True


def _commanded_at(inc: Incident) -> str | None:
    """이 사건의 지금 명령을 낸 때(없으면 None)."""
    return next((h["t"] for h in reversed(inc.history) if h.get("state") == "CMD_ISSUED"), None) if inc.cmd_id else None


def other_command(inc: Incident, incidents) -> dict | None:
    """이 사건의 조치(명령이 없으면 지금 판단의 시작) 뒤에, 같은 경보로 연 다른 사건이 같은 설비에 낸 명령 — 바깥 변화와 같은 꼴 {what, at}. 그 뒤의 값은 이
    조치만의 효과가 아니다. 새로 배포한 흐름이 경보를 이어받으면 앞 처리 건이 효과를 재는 동안 새 처리 건이 명령을 낼 수 있다(식히는 일을 막지는 않는다).
    설비가 거절한 명령은 설비를 바꾸지 않았으니 세지 않는다."""
    since = _commanded_at(inc) or inc.since
    for other in incidents:
        at = _commanded_at(other) if other is not inc and other.asset == inc.asset and other.pattern == inc.pattern else None
        if at is not None and at > since and (other.ack or {}).get("result") != "REJECTED":
            return {"what": "같은 경보로 연 다른 처리 건의 설비 명령", "at": at}
    return None


def _validate_actions(option: dict, actions: list[dict]) -> list[dict]:
    """승인한 명령마다 승인한 판단 카드(조치 방법 한 장 — decisions 의 option)의 설비 명령이고, 값이 그 조치의 온톨로지 범위(min · max)
    안이어야 한다. 기준은 판단 카드 하나다 — 가이드 카드는 원인 · 근거와 조치 방법 목록까지라 명령을 싣지 않는다(검진 G1-04, 한바퀴3 고침 1)."""
    name = f"{option.get('sopId') or option.get('id')} {option.get('name') or ''}".strip()
    by_code = {a["code"]: a for a in option.get("actions") or [] if a.get("kind") == "command" and a.get("code")}
    out = []
    for a in actions:
        rec = by_code.get(a.get("code"))
        if not rec:
            raise ValueError(f"승인한 조치 「{name}」에 없는 설비 명령({a.get('code')})은 보낼 수 없습니다. 처리 건 화면을 새로 고쳐 조치 후보를 다시 고르세요")
        param = rec.get("param")
        if not param:                       # e.g. RESET: a command without a parameter
            out.append({"code": a["code"]})
            continue
        val = a.get(param)
        if val is None:
            raise ValueError(f"설비 명령 「{rec.get('name') or a['code']}」에 값이 없습니다. 조치 후보의 조치 값을 확인하세요")
        lo, hi = rec.get("min"), rec.get("max")
        if lo is not None and hi is not None and not (lo <= float(val) <= hi):
            raise ValueError(f"설비 명령 「{rec.get('name') or a['code']}」의 값 {val}{particle(val, '이')} 허용 범위 {lo}~{hi} 밖입니다")
        out.append({"code": a["code"], param: val})
    if not out:
        raise ValueError(f"승인한 조치 「{name}」에는 보낼 설비 명령이 없습니다")
    return out


#: 사람이 조치 후보를 승인 · 반려할 수 있는 사건 상태 — 첫 승인은 승인 대기, 뒤의 승인은 그 사이 흐름이 한 일(정비 요청 · 명령 뒤 효과 확인 …)이 있는
#: 상태도 된다. 끝난 사건과 명령이 오가는 중에는 승인하지 않는다. 다만 승인한 조치를 하고 나서 책임자 확인이 된 사건(식히지 못함 · 설비가 거절 …)은 다음 승인을
#: 받는다(approvable) — 「식히지 못했으면 팀장이 승인해 정비를 부른다」로 그린 흐름이 그 자리에서 막히지 않게
APPROVABLE = {"AWAITING_APPROVAL", "APPROVED_EXECUTING", "ACKED", "RE_OBSERVING", "RESOLVED", "WORK_ORDER_CREATED"}


def approvable(inc: Incident) -> bool:
    """앞 승인이 있는 판단의 다음 승인을 이 사건에서 받을 수 있는가."""
    return inc.state in APPROVABLE or (inc.state == "ESCALATED" and inc.acted)

#: 회복 기준(시계열 태그)이 없는 경보 — 설비 명령도 효과 확인도 할 수 없다. 단계(instances._run_command · _run_reobserve)와 이 기계가 같은 말을 쓴다
NO_CRITERION = "이 경보에는 온도 · 압력 같은 회복 기준이 정해져 있지 않습니다"


#: 승인한 설비 명령을 낼 수 있는 사건 상태 — 승인 대기, 또는 앞 승인으로 업무 처리(발주 · 정비 요청 …)를 한 뒤 다음 승인이 명령을 승인한 때. 이 판단의
#: 명령을 이미 냈으면(cmd_id) 또 내지 않는다
COMMANDABLE = {"AWAITING_APPROVAL", "APPROVED_EXECUTING", "WORK_ORDER_CREATED"}


@_transition
def on_approve(inc: Incident, approved_by: str, option: dict, actions: list[dict], now: datetime, fx: Effects) -> dict:
    """승인한 판단 카드(option)의 명령을 사건에 적고(CMD_ISSUED) 보낼 action.cmd 를 돌려준다. 보내는 일은 호출자가 이 전이 밖에서 한다 — 승인 원장 송신이
    확인된 뒤에 명령을 보내고(A148: cmd-gateway 는 원장 기록이 있는 명령만 넘긴다), 결과를 on_command_sent / on_command_send_failed 로 적는다."""
    if inc.state not in COMMANDABLE or inc.cmd_id:
        raise ValueError(f"지금 사건 상태({d.state_label(inc.state)})에서는 설비 명령을 내지 않습니다")
    if inc.recovery is None:
        raise ValueError(NO_CRITERION)
    acts = _validate_actions(option, actions)
    inc.approved_by, inc.actions = approved_by, acts
    # v3 form CMD-MMDD-NNNN plus a random suffix: the gateway and PLC de-duplicate on cmdId, and an in-memory
    # counter restarts with the container, so a bare sequence number would be rejected as DUPLICATE after a restart.
    inc.cmd_id = f"CMD-{now.strftime('%m%d')}-{next(_cmd_seq):04d}-{secrets.token_hex(2)}"
    inc.approval_id = f"APR-{now.strftime('%m%d')}-{secrets.token_hex(4)}"
    inc.expires_at = to_iso(plus_seconds(now, d.CMD_EXPIRY_S))
    cmd = {"cmdId": inc.cmd_id, "asset": inc.asset, "incident": inc.id, "source": "HITL", "actions": acts,
           "approvedBy": approved_by, "approvalId": inc.approval_id, "issuedAt": to_iso(now), "expiresAt": inc.expires_at}
    _audit(inc, fx, "operator", "GUIDE_APPROVED", {"approvedBy": approved_by, "actions": acts})
    _go(inc, "CMD_ISSUED", inc.cmd_id)
    return cmd


@_transition
def on_flow_approved(inc: Incident, approved_by: str, fx: Effects) -> bool:
    """마지막 승인이 끝났고 승인한 안에 이 흐름이 낼 설비 명령이 없다(정비 요청만 · 발주 · 승인 뒤 MCP 호출 …) — 승인 대기를 끝내고 「승인 — 흐름이
    실행 중」(APPROVED_EXECUTING)으로 간다. 그 뒤 끝은 효과 확인(on_reobservation)과 결과 보고 · 처리 건의 끝(closing)이 정한다.
    승인 대기가 아닌 사건(이미 이 상태 — 같은 승인 단계를 다시 처리 · 끝난 사건)은 그대로 둔다(False)."""
    if inc.state != "AWAITING_APPROVAL":
        return False
    if not isinstance(approved_by, str) or not approved_by.strip():
        raise ValueError(f"사건 {inc.id}: 승인한 사람 기록이 없는 승인은 적지 않습니다")
    inc.approved_by = approved_by
    _audit(inc, fx, "operator", "GUIDE_APPROVED", {"approvedBy": approved_by, "actions": []})
    _go(inc, "APPROVED_EXECUTING", "사람 승인 — 설비 명령 없이 흐름이 실행")
    return True


@_transition
def on_command_sent(inc: Incident, cmd_id: str, now: datetime, fx: Effects) -> None:
    """원장과 명령이 Kafka 에 실린 것을 확인한 뒤: ACK 를 기다린다. 마감은 사건에 적고(벽시계 ACK_TIMEOUT_S) 명령 단계 행이 저장한다."""
    if inc.state != "CMD_ISSUED" or inc.cmd_id != cmd_id:
        raise ValueError(f"명령 {cmd_id}{particle(cmd_id, '을')} 보낸 사건 상태가 아닙니다 (지금 {inc.state}, 명령 {inc.cmd_id})")
    inc.ack_due_at = to_iso(plus_seconds(now, d.ACK_TIMEOUT_S))
    _audit(inc, fx, "process", "CMD_PUBLISHED", {"cmdId": inc.cmd_id, "expiresAt": inc.expires_at, "ackDueAt": inc.ack_due_at})
    _go(inc, "AWAITING_ACK")


@_transition
def on_command_send_failed(inc: Incident, cmd_id: str, error: str, fx: Effects) -> bool:
    """승인 원장이나 명령을 Kafka 에 싣지 못했다 — 설비에 닿았는지 알 수 없으므로 다시 보내지 않고 사람 검토로 넘긴다."""
    if inc.state != "CMD_ISSUED" or inc.cmd_id != cmd_id:
        return False
    inc.reason = "CMD_SEND_FAILED"
    _audit(inc, fx, "process", "CMD_SEND_FAILED", {"cmdId": cmd_id, "error": error[:500]})
    _go(inc, "ESCALATED", "설비 명령을 보내는 중에 연결이 끊김")
    return True


#: 재작업이 다시 열 수 있는 사건 상태 — 이 표 하나(재작업 효과 판정 effect_compensation 도 이것을 쓴다, P4-10). 끝난 사건(definition.TERMINAL)과
#: 명령이 오가는 중(CMD_ISSUED · AWAITING_ACK)은 다시 열지 않는다 — 끝난 사건은 새 경보가 새 처리 건으로 다룬다.
REOPENABLE = {"AWAITING_APPROVAL", "APPROVED_EXECUTING", "ACKED", "RE_OBSERVING", "RESOLVED", "WORK_ORDER_CREATED", "AWAITING_CLEAR"}


def _start_over(inc: Incident, record: dict, note: str, outside: dict | None) -> None:
    """앞 판단의 명령 · 설비 응답 · 정비 요청 · 결말을 이력(superseded)으로 옮기고 새 승인을 기다린다. 설비에는 아무것도 보내지 않는다. 보호 정지 · 바깥
    변화는 지금부터 다시 센다(since_at · outside_at_open) — 앞 조치 때의 보호 정지가 다음 조치의 회복을 영영 막지 않게."""
    inc.superseded.append({**record, "state_before": inc.state, "cmdId": inc.cmd_id, "actions": inc.actions, "ack": inc.ack,
                           "expiresAt": inc.expires_at, "approvedBy": inc.approved_by, "workOrder": inc.work_order,
                           "workOrderRequest": inc.work_order_request, "reason_before": inc.reason, "closed_before": inc.closed,
                           "closing_before": inc.closing, "t": now_iso()})
    inc.cmd_id, inc.approval_id, inc.expires_at, inc.ack_due_at, inc.approved_by, inc.actions, inc.ack = None, None, None, None, None, [], None
    inc.clear_due_at = None                               # 물린 판단의 결과 보고가 건 해제 기다림도 함께 물린다
    inc.work_order, inc.work_order_request, inc.reobs_extensions, inc.reason, inc.closed = None, None, 0, None, None
    inc.since_at, inc.outside_at_open, inc.clear_doubt = now_iso(), outside, None
    _go(inc, "AWAITING_APPROVAL", note)


@_transition
def on_rework_reopen(inc: Incident, request_id: str, by: str, role: str, reason: str, effects: dict, fx: Effects,
                     outside: dict | None = None) -> bool:
    """A rework retired the generation that issued this incident's command. Nothing is sent to the PLC: the command,
    its ACK and any work order move to `superseded` and the incident waits for the next generation's approval.
    Idempotent per request id. AWAITING_ACK (command in flight) and CLOSED are refused. outside = 지금 그 설비의 바깥 변화 기록."""
    if any(s.get("request_id") == request_id and s.get("kind") != "recheck" for s in inc.superseded):
        return False                                      # 같은 요청 id 는 한 번만(요청 id 는 superseded 기록에 남는다)
    if inc.state not in REOPENABLE:
        raise ValueError(f"지금 사건 상태({d.state_label(inc.state)})에서는 다시 수행으로 사건을 열 수 없습니다")
    cmd = inc.cmd_id
    _start_over(inc, {"request_id": request_id, "effects": effects, "by": by, "role": role, "reason": reason},
                "다시 수행으로 사건을 다시 엶 — 새 판단과 승인을 기다림", outside)
    _audit(inc, fx, "operator", "INCIDENT_REOPENED", {"request_id": request_id, "by": by, "role": role, "reason": reason,
                                                       "superseded": cmd, "effects": effects})
    return True


#: 흐름이 스스로 다시 판단으로 돌아갈 수 없는 상태 — 이미 승인을 기다리는 중이거나(할 일 없음), 명령이 설비에 가 있어 응답을 기다린다
NOT_RECHECKABLE = {"GUIDE_RECEIVED", "AWAITING_APPROVAL", "CMD_ISSUED", "AWAITING_ACK", "RESOLVED_WITHOUT_ACTION"}


@_transition
def on_recheck_reopen(inc: Incident, request_id: str, by: str, reason: str, fx: Effects, outside: dict | None = None) -> bool:
    """흐름이 그림대로 다시 판단 단계로 돌아갔다(효과 확인 미달 → 다시 판단, 정비 뒤 재분석 → 다시 판단, 반려 보고 → 다시 제안 …). 앞 명령 · 정비
    요청 · 미달 판정은 superseded 에 이력으로 남고(되돌리지 않는다) 사건은 새 승인을 기다린다. 첫 조치가 듣지 않으면 다음 조치를 새로 승인받아
    실행한다 — 사람이 누른 다시 수행이 아니라 등록된 흐름이 정한 길이라 앞 조치의 정리를 먼저 묻지 않는다. 같은 단계 행(request_id)은 한 번만.
    outside = 지금 그 설비의 바깥 변화 기록(다음 판정이 여기서부터 견준다)."""
    if any(s.get("request_id") == request_id and s.get("kind") == "recheck" for s in inc.superseded):
        return False
    if inc.state in NOT_RECHECKABLE or not inc.supported:
        raise ValueError(f"지금 사건 상태({d.state_label(inc.state)})에서는 흐름이 다시 판단으로 돌아갈 수 없습니다")
    cmd, order = inc.cmd_id, inc.work_order
    _start_over(inc, {"request_id": request_id, "kind": "recheck", "by": by, "reason": reason},
                "흐름이 다시 판단으로 돌아감 — 새 승인을 기다림", outside)
    _audit(inc, fx, "operator", "INCIDENT_REOPENED", {"request_id": request_id, "by": by, "reason": reason, "kind": "recheck",
                                                       "superseded": cmd, "superseded_work_order": (order or {}).get("id")})
    return True


@_transition
def on_reject(inc: Incident, by: str, reason: str, fx: Effects) -> None:
    if inc.state != "AWAITING_APPROVAL":
        raise ValueError(f"승인 대기 중인 사건이 아니라 반려를 적지 않았습니다(지금 사건: {d.state_label(inc.state)})")
    inc.reason = reason
    _audit(inc, fx, "operator", "GUIDE_REJECTED", {"by": by, "reason": reason})
    _go(inc, "REJECTED_BY_OPERATOR", reason)


@_transition
def on_status(inc: Incident, status: dict, now: datetime, fx: Effects) -> None:
    """plant.status carries the PLC ACK as cmdId/result. Only the incident's own cmdId counts (stale/retained ids are ignored).
    ACK DONE 이면 「설비 응답 받음」(ACKED)이다 — 효과를 재는 일은 흐름의 효과 확인 단계가 시작할 때 적는다(on_reobserve_started). 전에는 답이 오면 곧
    「효과 확인 중」으로 가, 효과를 재지 않는 흐름의 사건도 끝난 뒤까지 재는 중이라고 말했다."""
    if inc.state != "AWAITING_ACK" or not inc.cmd_id or status.get("cmdId") != inc.cmd_id:
        return
    result = status.get("result")
    if result not in ("DONE", "REJECTED"):
        return
    said = None
    if result == "REJECTED":
        # 사유 코드(MODE_MISMATCH …)는 감사 · ack 에 두고, 사람이 읽는 사유는 PLC 가 상태에 함께 싣는 문장(plc.status_payload reason_text —
        # 「운전 모드 확인 필요」)이다. 전에는 코드가 결과 보고 문장에 그대로 실렸다(「…(사유 MODE_MISMATCH)」 — 2026-11-22 F4)
        # 문장 없이 온 거절도 거절이다 — 실패로 던지면 사건이 응답 대기로 남아 뒤에 「설비 응답이 오지 않음」(ACK 시간 초과)이라는 틀린 까닭으로
        # 닫힌다(설비는 응답했다). 문장이 없다는 사실과 사유 코드를 그대로 적는다(가상 설비는 늘 문장을 싣는다 — plc.TEXT)
        said = status.get("reason_text")
        if not isinstance(said, str) or not said.strip() or said.strip() == "–":
            said = f"설비가 까닭 문장을 보내지 않음, 코드 {status.get('reason') or '없음'}"
        said = said.strip()
    inc.ack = {"result": result, "reason": status.get("reason"), "interlock": status.get("interlock"), "t": status.get("t"),
               **({"reason_text": said} if said else {})}
    if result == "DONE":
        _audit(inc, fx, "plc", "ACK_DONE", {"cmdId": inc.cmd_id})
        _go(inc, "ACKED", "설비가 명령을 실행함")
    else:
        inc.reason = f"PLC REJECTED: {inc.ack['reason_text']}"
        _audit(inc, fx, "plc", "ACK_REJECTED", {"cmdId": inc.cmd_id, "reason": status.get("reason"), "reason_text": inc.ack["reason_text"]})
        _go(inc, "ESCALATED", f"설비가 명령을 거절함 — {inc.ack['reason_text']}")


@_transition
def on_gateway_rejected(inc: Incident, cmd_id: str, check: str, text: str, fx: Effects) -> bool:
    """G3b-9: 명령 관문(cmd-gateway)이 이 사건의 명령을 설비로 넘기지 않고 거절했다(audit CMD_REJECTED — check: MODE · APPROVAL … ,
    text: 관문의 학생 문장). 실행되지 않은 것이 확실하므로 30초 응답 없음(ACK 시간 초과)을 기다리지 않고 그 까닭으로 닫는다. 다른 명령
    (재작업으로 바뀐 것)의 거절이나 이미 응답이 온 명령이면 그대로 둔다(False)."""
    if inc.state not in ("CMD_ISSUED", "AWAITING_ACK") or not inc.cmd_id or inc.cmd_id != cmd_id:
        return False
    if not isinstance(text, str) or not text.strip():
        raise ValueError(f"명령 관문의 거절 {cmd_id}에 까닭 문장이 없습니다(check {check!r})")
    inc.ack = {"result": "REJECTED", "reason": check, "rejectedBy": "cmd-gateway", "text": text}
    inc.reason = f"{d.GATEWAY_REJECTED}: {text.strip()}"
    _audit(inc, fx, "cmd-gateway", "CMD_REJECTED", {"cmdId": inc.cmd_id, "check": check})
    _go(inc, "ESCALATED", f"명령 관문이 명령을 거절함 — {text.strip()[:200]}")
    return True


def active_trip(asset: str, incidents, since: str | None = None) -> str | None:
    """그 설비가 보호 정지 중이거나, since(이 판단이 시작된 시각 — Incident.since) 뒤에 보호 정지가 있었으면 그 사유. 보호 정지는 감지기가 따로 경보(근거
    {"trip": 사유})를 올리고 PLC 가 TRIP 을 벗어날 때 같은 경보를 해제한다(detector cep.trip_alert). 사람이 보호 정지를 먼저 풀고 냉각 경보가
    나중에 풀려도 그 사이 설비가 멈춰 식은 값이다 — 회복이 아니다(독립 검증 2026-11-02). 돌려주는 사유는 그 보호 정지 경보의 이름(감지기가
    지식 지도의 패턴 이름을 싣는다 — 「과열 인터록 트립」)이고, 이름이 없는 경보(지식 지도에 없는 보호 정지 사유)만 PLC 의 사유 코드다 — 그 밖에
    아는 말이 없다. 전에는 늘 코드(OVERTEMP)가 결과 보고 문장에 실렸다."""
    for other in incidents:
        alert = (other.card or {}).get("alert") or {}
        evidence = alert.get("evidence") or {}
        if other.asset == asset and evidence.get("trip") and (not other.cleared or (since is not None and other.created >= since)):
            return str(alert.get("name") or evidence["trip"])
    return None


def outside_change(before: dict | None, now: dict | None) -> dict | None:
    """설비의 바깥 변화 기록(plant.status outside — 가상 설비가 싣는다: boot · seq · what · by · at) 둘을 견준다. before(사건이 열릴 때 ·
    효과 확인 창이 시작될 때) 뒤에 승인한 길(명령 관문을 지난 명령 · 승인 뒤 정비 복구) 밖에서 설비가 바뀌었으면 지금 기록, 아니면 None.
    한쪽이라도 기록이 없으면(그 기록을 싣지 않는 원천 — 실설비 등, 또는 사건이 열릴 때 설비 상태를 아직 받지 못함) 견줄 것이 없어 None 이다 —
    그런 설비의 수동 조작은 PLC 가 운전 모드(원격 수동 · 현장 제어)와 마지막 명령 출처로 알린다."""
    if not isinstance(before, dict) or not isinstance(now, dict):
        return None
    if (now.get("boot"), now.get("seq")) == (before.get("boot"), before.get("seq")):
        return None
    return dict(now)


def outside_words(change: dict) -> str:
    """바깥 변화 기록 → 사유 문장에 싣는 말(가상 설비의 what · 누가 · 언제). 현장 패널 · 운전 화면의 수동 쓰기는 what 이 이미 어디서 했는지를 말하고 by 는 그곳의
    코드(LOCAL · FUXA)라 붙이지 않는다."""
    what = str(change.get("what") or change.get("kind") or "기록 없음")
    who = f" · {change['by']}" if change.get("by") and change.get("kind") != "manual" else ""
    return f"{what}{who}" + (f" · {korea_text(change['at'])}" if change.get("at") else "")      # 화면과 같은 한국 시각(기계용 ISO 를 문장에 싣지 않는다)


@_transition
def on_alert(inc: Incident, alert: dict, fx: Effects, trip: str | None = None, outside: dict | None = None,
             outside_unknown: str | None = None) -> None:
    """경보 해제. trip = 같은 설비가 지금(또는 이 판단이 시작된 뒤) 보호 정지했으면 그 사유(풀리지 않은 보호 정지 경보의 근거 —
    main._apply_source_event). 보호 정지 중의 해제는 회복이 아니다(설비가 멈춰 값이 내려갔다) — 「조치 전 자연 회복」으로 끝내지 않고 책임자 확인으로.
    outside = 사건이 열린 뒤 설비가 승인한 길 밖에서 바뀐 기록(outside_change — [설비 초기화] · [쿨러 복구] · 현장 패널 · 가상 설비 재시작).
    그 뒤의 해제는 자연 회복이 아니다(바깥에서 설비를 되돌렸다) — 책임자 확인으로.
    outside_unknown = 해제가 난 때까지 바뀌었는지 모르는 까닭(받은 바깥 변화 기록이 끊겼다 — main.outside_at_clear). 모르면 자연 회복이라고
    단정하지 않는다 — 그 까닭으로 책임자 확인으로.
    또 울린 경보(on_repeat)가 있으면 그것까지 모두 풀려야 풀린 것이다. 오래돼 번호를 잘라 낸 또 울림의 해제(outlived)는 받았다고만 남긴다.
    「조치 전」은 승인 대기(AWAITING_APPROVAL)뿐이다. 사람이 승인한 뒤의 사건은 해제만 적고, 끝은 효과 확인과 결과 보고 · 처리 건의 끝이 정한다. 앞
    조치가 듣지 않아 다시 승인을 기다리는 동안(superseded 가 있음) 풀렸으면 「조치 전」이 아니라 앞 조치가 늦게 들은 것일 수 있다 — 그렇게 닫는다.
    결과 보고(정상) 뒤 해제를 기다리는 사건(AWAITING_CLEAR)은 해제로 종결한다 — 같은 까닭(보호 정지 · 바깥 변화 · 그 변화를 모름)이 있으면 그 해제는
    승인한 조치의 효과라고 말할 수 없어 책임자 확인(CLEAR_UNPROVEN)으로."""
    alert_id = alert.get("alertId")
    if alert.get("state") != "CLEAR":
        return
    if inc.outlived(alert):
        _audit(inc, fx, "detector", "ALERT_CLEARED", {"alertId": alert_id, "outlived": True})
        return
    if not inc.owns_alert(alert_id):
        return
    for again in inc.repeats:
        if again.get("alertId") == alert_id:
            again["cleared"] = True
    # 처음 경보의 해제가 뒤늦게 와도, 그 뒤 또 울린 경보가 켜져 있으면 아직 켜진 것이다
    if inc.repeats and not inc.repeats[-1].get("cleared"):
        _audit(inc, fx, "detector", "ALERT_CLEARED", {"alertId": alert_id, "still_on": inc.repeats[-1]["alertId"]})
        return
    inc.cleared = True
    inc.clear_doubt = f"설비가 보호 정지({trip}) 중이었습니다" if trip else None
    _audit(inc, fx, "detector", "ALERT_CLEARED",
           {"alertId": alert_id, **({"trip": trip} if trip else {}), **({"outside": outside} if outside else {}),
            **({"outside_unknown": outside_unknown} if outside_unknown else {}),
            **({"after_approval": True} if inc.state == "APPROVED_EXECUTING" else {})})
    if inc.state == "AWAITING_APPROVAL":
        if not inc.supported:
            inc.reason='UNSUPPORTED_ALERT_PATTERN'
            _go(inc,'ESCALATED',inc.reason)
        elif trip:
            inc.reason = f"{d.TRIPPED_BEFORE_ACTION}: {trip}"
            _go(inc, "ESCALATED", f"승인 전에 경보가 풀렸지만 설비가 보호 정지 중({trip})")
        elif outside:
            inc.reason = f"{d.OUTSIDE_CHANGE}: {outside_words(outside)}"
            _go(inc, "ESCALATED", f"승인 전에 경보가 풀렸지만 그 전에 다른 조작으로 설비가 바뀜({outside_words(outside)})"[:300])
        elif outside_unknown:
            inc.reason = f"{d.OUTSIDE_UNKNOWN}: {outside_unknown}"
            _go(inc, "ESCALATED", f"승인 전에 경보가 풀렸지만 그 전에 다른 조작으로 설비가 바뀌었는지 모름({outside_unknown})"[:300])
        elif any(x.get("cmdId") or x.get("workOrder") for x in inc.superseded):
            _close(inc, "late", "새 승인을 기다리는 동안 경보가 풀림 — 앞서 실행한 조치가 있음")
        else:
            _go(inc, "RESOLVED_WITHOUT_ACTION", "조치 전에 경보가 풀림")
    elif inc.state == "AWAITING_CLEAR":
        why = (inc.clear_doubt or (f"그 전에 다른 조작으로 설비가 바뀌었습니다({outside_words(outside)})" if outside else
                                   f"그 전에 다른 조작으로 설비가 바뀌었는지 알 수 없습니다({outside_unknown})" if outside_unknown else None))
        if why:
            _escalate(inc, fx, f"{d.CLEAR_UNPROVEN}: {why}"[:300], f"결과 보고 뒤 경보가 풀렸지만 {why}", {"alertId": inc.alert_id, "after": "result_report"})
        else:
            _audit(inc, fx, "process", "INCIDENT_CLOSED", {"alertId": inc.alert_id, "after": "result_report"})
            _close(inc, "cleared", "결과 보고 뒤 경보가 풀려 종결")


def _close(inc: Incident, kind: str, note: str, detail: str | None = None) -> None:
    """CLOSED — 왜 그렇게 닫는지(kind)를 함께 남긴다(문장은 definition.close_note)."""
    if kind not in d.CLOSING:
        raise ValueError(f"사건 {inc.id}: 끝의 종류 {kind!r}가 표(definition.CLOSING)에 없습니다")
    inc.reason = None
    _go(inc, "CLOSED", note[:300])
    inc.closing = {"kind": kind, **({"detail": detail} if detail else {})}


def _escalate(inc: Incident, fx: Effects, reason: str, note: str, detail: dict | None = None) -> None:
    inc.reason = reason
    _audit(inc, fx, "process", "INCIDENT_ESCALATED", dict(detail or {}, reason=reason))
    _go(inc, "ESCALATED", note[:300])


@_transition
def on_ack_timeout(inc: Incident, cmd_id: str, fx: Effects) -> bool:
    """명령 단계 행이 저장한 ACK 마감이 지났는데 그 명령의 ACK 가 오지 않았다. 다른 명령(재작업으로 바뀐 것)의 마감은 무시한다."""
    if inc.state != "AWAITING_ACK" or inc.cmd_id != cmd_id:
        return False
    inc.reason = "ACK_TIMEOUT"
    _audit(inc, fx, "process", "ACK_TIMEOUT", {"cmdId": inc.cmd_id, "ackDueAt": inc.ack_due_at})
    _go(inc, "ESCALATED", f"설비가 {d.ACK_TIMEOUT_S}초 안에 답하지 않음")
    return True


def _series_summary(series: dict | None) -> dict:
    """A161-G3: the compact audit summary {"series": {samples · min · max · first · last · inside_share}} — the points stay on the Incident."""
    if not series:
        return {}
    return {"series": {k: series.get(k) for k in ("samples", "min", "max", "first", "last", "inside_share", "from", "to", "error")
                       if k != "error" or series.get("error")}}


#: 효과 확인을 시작할 수 있는 사건 상태 — 승인한 일이 무엇이든(설비 명령 · 정비 요청 · 정비 수행 · 내 시스템 호출 · 기다림) 한 뒤면 잴 수 있다. 앞의 확인이
#: 미달이었어도 흐름이 다시 재면(「조금 더 기다렸다 다시 확인」) 다시 잰다(measurable).
MEASURABLE = {"APPROVED_EXECUTING", "ACKED", "RE_OBSERVING", "RESOLVED", "WORK_ORDER_CREATED", "AWAITING_CLEAR", "CLOSED"}


def measurable(state: str | None, reason: str | None, repaired: bool = False) -> bool:
    """repaired: 설비 명령이 실행되지 않아(거절 · 답 없음) 책임자 확인이 된 뒤에 승인한 정비를 수행했다 — 그 정비의 효과는 잴 수 있다."""
    return state in MEASURABLE or (state == "ESCALATED" and (reason == "MITIGATION_FAILED" or repaired))


@_transition
def on_reobserve_started(inc: Incident, cmd_id: str | None, fx: Effects, repaired: bool = False) -> bool:
    """흐름의 효과 확인 단계가 재기 시작했다 — 사건을 「효과 확인 중」으로 옮긴다. 이미 그 상태면 그대로(False)."""
    if inc.state == "RE_OBSERVING":
        return False
    if not measurable(inc.state, inc.reason, repaired) or inc.cmd_id != cmd_id:
        raise ValueError(f"지금 사건 상태({d.state_label(inc.state)})에서는 효과를 잴 수 없습니다")
    if inc.recovery is None:
        raise ValueError(NO_CRITERION)
    tag, op, limit = inc.recovery
    inc.reason, inc.clear_due_at = None, None
    _go(inc, "RE_OBSERVING", f"효과 확인 시작 — 설비 시간 {d.REOBSERVE_SIM_S // 60}분 동안 지켜봄",
        reobservation={"tag": tag, "op": op, "limit": limit, "sim_s": d.REOBSERVE_SIM_S})
    return True


@_transition
def on_reobservation_extended(inc: Incident, cmd_id: str | None, reading: dict, extension: int, seconds: float, fx: Effects) -> bool:
    """재관측 단계가 창을 늘렸다(값은 기준 안, 감지기 해제 대기) — 사건에는 연장 횟수와 감사 기록만 남는다."""
    if inc.state != "RE_OBSERVING" or inc.cmd_id != cmd_id:
        return False
    inc.reobs_extensions = extension
    if reading.get("series"):
        inc.reobs_series = dict(reading["series"], extensions=extension)
    _audit(inc, fx, "process", "REOBSERVATION_EXTENDED", {
        "tag": reading.get("tag"), "value": reading.get("value"), "ts1": reading.get("value") if reading.get("tag") == "TS1" else None,
        "cleared": reading.get("cleared"), "extension": extension, "seconds": round(seconds, 1), **_series_summary(reading.get("series"))})
    return True


@_transition
def on_reobservation(inc: Incident, cmd_id: str | None, passed: bool, reading: dict, extensions: int, fx: Effects) -> bool:
    """재관측 단계의 판정을 사건에 적는다: 회복(기준 안 + 경보 해제)이면 RESOLVED, 아니면 ESCALATED. 판정 규칙은 재관측
    단계 하나가 갖는다 — 여기서는 다시 재지 않는다. 다른 명령의 창이었으면(재작업) 적지 않는다(False). cmd_id = 이 창이 잰 명령(설비 명령 없이
    승인한 일을 한 흐름이면 None)."""
    if inc.state != "RE_OBSERVING" or inc.cmd_id != cmd_id:
        return False
    inc.reobs_extensions = extensions
    if reading.get("series"):
        inc.reobs_series = dict(reading["series"], extensions=extensions)
    tag, value, criterion = reading.get("tag"), reading.get("value"), reading.get("criterion")
    shown = "값 없음" if value is None else value
    _audit(inc, fx, "process", "REOBSERVATION", {"cleared": reading.get("cleared"), "tag": tag, "value": value, "criterion": criterion,
                                                 "ts1": value if tag == "TS1" else None, "passed": bool(passed), "extensions": extensions,
                                                 **({"trip": reading["trip"]} if reading.get("trip") else {}),
                                                 **({"outside": reading["outside"]} if reading.get("outside") else {}),
                                                 **_series_summary(reading.get("series"))})
    fields = {"tag": tag, "op": reading.get("op"), "limit": reading.get("limit"), "value": value, "cleared": reading.get("cleared"),
              "recovered": bool(passed), "extensions": extensions, "sim_s": d.REOBSERVE_SIM_S * (1 + extensions / 3)}
    if reading.get("trip"):
        # 승인 뒤 설비가 보호 정지했다 — 펌프가 서서 식은 값이지 조치의 효과가 아니다
        inc.reason = f"{d.TRIPPED_AFTER_ACTION}: {reading['trip']}"
        _go(inc, "ESCALATED", f"회복 아님 — 승인 뒤 설비가 보호 정지함({reading['trip']})"[:300], reobservation=fields)
    elif reading.get("outside"):
        # 효과 확인 창 동안(또는 사건이 열린 뒤) 설비가 승인한 조치 밖에서 바뀌었다 — 창의 값은 조치의 효과가 아니다(service_parts._reobserve)
        inc.reason = f"{d.OUTSIDE_CHANGE}: {outside_words(reading['outside'])}"
        _go(inc, "ESCALATED", f"효과를 잴 수 없음 — 다른 조작으로 설비가 바뀜({outside_words(reading['outside'])})"[:300], reobservation=fields)
    elif not passed:
        inc.reason = "MITIGATION_FAILED"
        _go(inc, "ESCALATED", f"회복 미달 — {tag} {shown} (기준 {criterion}, 경보 {'해제' if reading.get('cleared') else '그대로'})", reobservation=fields)
        if reading.get("inside") and not reading.get("cleared"):
            inc.closing = {"kind": "alert_on"}      # 값은 기준 안이다 — 「값이 돌아오지 않았다」고 말하지 않게(definition.close_note)
    else:
        inc.reason = None
        _go(inc, "RESOLVED", f"회복 — {tag} {shown} (기준 {criterion})", reobservation=fields)
    return True


@_transition
def record_reobs_series(inc: Incident, series: dict | None) -> None:
    """A161-G3: 재관측 창의 값 흐름을 사건에 남긴다(상태는 바꾸지 않는다)."""
    if series:
        inc.reobs_series = dict(series)


#: 지금 판단에서 승인한 것이 없는 사건 상태 — 아직 승인 전이거나(다시 판단으로 돌아간 뒤도), 승인 없이 끝났다. 정비 요청을 내지 않는 것은 이 넷뿐이다: 지키려는
#: 것은 「사람이 승인했는가」이지 그 뒤에 사건이 어떻게 됐는가가 아니다. 전에는 승인 뒤의 상태를 골라 적어, 식히지 못해 정비를 부르는 흐름(미달 → 정비 요청)과
#: 명령과 나란히 요청하는 흐름이 승인했는데도 「승인한 뒤에만 냅니다」로 멈췄다. 이 판단이 승인됐는지는 판단 기록이 말한다(decisions.approved).
UNAPPROVED_STATES = {"GUIDE_RECEIVED", "AWAITING_APPROVAL", "REJECTED_BY_OPERATOR", "RESOLVED_WITHOUT_ACTION"}
#: 영수증을 받으면 「정비 요청 등록」으로 옮기는 상태. 그 밖(설비의 답을 기다리는 중 · 효과를 재는 중 · 책임자 확인 · 해제 기다림 · 종결)은 더 중요한 사실을 말하고
#: 있으므로 덮지 않고 영수증만 적는다 — 덮으면 뒤에 온 설비의 답이 갈 곳을 잃고, 미달이 등록으로 보인다.
SHOWN_AS_ORDERED = {"APPROVED_EXECUTING", "ACKED", "RESOLVED", "WORK_ORDER_CREATED"}


@_transition
def on_work_order(inc: Incident, receipt: dict, fx: Effects) -> None:
    """업무 시스템이 정비 요청을 받았다 — 영수증을 사건에 적는다. 등록은 정비를 한 것이 아니므로 사건을 닫지 않는다(닫는 일은 closing 표가 한다): 전에는
    등록하는 순간 「종결」이 되어, 정비도 효과 확인도 하기 전에 고쳐진 것처럼 읽혔다. 명령이 실행됐는지 · 회복을 확인했는지는 상태가 아니라 기록이
    말한다(Incident.executed · recovered)."""
    ref = receipt.get('ref')
    if receipt.get('ok') is not True or not isinstance(ref, str) or not ref.strip():
        raise ValueError('정비 요청의 접수 번호가 없는 응답이라 등록된 것으로 적지 않습니다')
    if inc.work_order:
        if inc.work_order.get('id') != ref:
            raise ValueError(f"같은 사건에 다른 정비 요청 번호가 왔습니다({inc.work_order.get('id')} · {ref}). 업무 시스템의 거래 기록을 확인하세요")
        return
    if inc.state in UNAPPROVED_STATES:
        raise ValueError(f'지금 사건 상태({d.state_label(inc.state)})에서는 정비 요청을 적지 않습니다')
    inc.work_order = dict(receipt, id=ref, t=now_iso())
    _audit(inc, fx, 'process', 'WORK_ORDER_CREATED', inc.work_order)
    if inc.state in SHOWN_AS_ORDERED:
        _go(inc, 'WORK_ORDER_CREATED', f"정비 요청 {ref} 등록")


# ---------------------------------------------------------------- 사건을 닫는 표
#: 사건이 스스로 다음 상태로 갈 상태 — 명령이 설비에 가 있거나(응답 · 응답 시한), 결과 보고 뒤 경보 해제를 기다린다(해제 · 해제 시한). 표가 닫지 않는다
IN_FLIGHT = {"CMD_ISSUED", "AWAITING_ACK", "AWAITING_CLEAR"}
#: 무엇이 닫으라고 하는가: 결과 보고의 등급(ok 정상 · fail 미달 · rejected 반려)과 결과가 「정비 요청 등록」인 보고(registered), 처리 건이 업무 끝
#: 이벤트에 닿음(end), 사람이 닫음 · 시한 · 폐기처럼 끝까지 가지 못하고 끝남(stopped)
HOW = ("ok", "registered", "fail", "rejected", "end", "stopped")


def closing(inc: Incident, how: str, *, approved: bool, alert_end: dict | None) -> tuple[str, str | None, str | None] | None:
    """결과 보고가 났거나 처리 건이 끝났을 때 사건을 어떻게 닫는가 — 모든 길이 이 표 하나를 지난다. 상태를 바꾸지 않는 순수 판정이다.

    | 사건 / 무엇이 | 정상 보고 | 정비 요청 등록 보고 | 미달 · 지연 보고 | 반려 보고 | 업무 끝에 닿음 | 끝까지 못 감 |
    |---|---|---|---|---|---|---|
    | 승인 대기(승인한 적 없음) | 값 · 해제로 | 결과 확인 안 함 | 책임자 확인 | 반려 | 책임자 확인 | 책임자 확인 |
    | 승인 — 실행 중 · 정비 요청 등록 | 값 · 해제로 | 값 · 없으면 결과 확인 안 함 | 책임자 확인 | 반려 | 값 · 없으면 결과 확인 안 함 | 책임자 확인 |
    | 명령이 실행됨(재지 않음) | 효과 확인 안 함 | 효과 확인 안 함 | 책임자 확인 | 반려 | 효과 확인 안 함 | 책임자 확인 |
    | 회복 확인 | 종결(회복) | 종결(회복) | 책임자 확인 | 반려 | 종결(회복) | 종결(회복) |
    | 명령이 오가는 중 · 해제 기다림 · 이미 끝남 | 그대로 | 그대로 | 그대로 | 그대로 | 그대로 | 그대로 |

    「값 · 해제로」: 경보가 풀렸으면 종결(보호 정지로 풀린 것이면 책임자 확인). 재고 · 정기 정비처럼 해제를 보내는 곳이 없는 일은 업무 시스템의 지금
    값으로 가리고(alert_end — business_monitor.alert_end), 오일 분석처럼 사람이 다시 재야 하는 일은 그렇게 말하며 종결한다. 해제를 보내는 원천의 경보가
    아직 켜져 있으면 정상 보고는 해제를 기다리고, 보고 없이 끝난 흐름은 「결과는 확인하지 않고 끝났다」로 종결한다.

    approved = 이 판단에서 사람이 승인했는가(처리 건 값) — 다음 승인이 남아 사건이 승인 대기인 채 끝난 때와 승인한 적 없는 때를 가른다.
    돌려줌 (상태, 사유 코드 또는 끝의 종류, 뒤에 붙는 말), 그대로 둘 것이면 None."""
    if how not in HOW:
        raise ValueError(f"사건을 닫는 까닭 {how!r}는 {', '.join(HOW)} 중 하나입니다")
    if inc.state in d.TERMINAL or inc.state in IN_FLIGHT:
        return None
    if how == "rejected":
        return ("REJECTED_BY_OPERATOR", None, None)
    if how == "fail":
        return ("ESCALATED", d.RESULT_REPORT, None)
    if inc.recovered and inc.cleared:
        return ("CLOSED", "recovered", None)
    if how == "stopped":
        return ("ESCALATED", d.PROCESS_ENDED, None)
    if inc.executed and not inc.recovered:
        return ("CLOSED", "effect_unchecked", None)
    if how == "end" and not approved and inc.state == "AWAITING_APPROVAL":
        return ("ESCALATED", d.PROCESS_ENDED, None)
    if inc.cleared:
        return ("ESCALATED", d.CLEAR_UNPROVEN, inc.clear_doubt) if inc.clear_doubt else ("CLOSED", "cleared", None)
    if alert_end is not None:
        if alert_end["kind"] == "person":
            return ("CLOSED", "recheck", alert_end["text"])
        return ("CLOSED", "settled", alert_end["text"]) if alert_end["cleared"] else ("ESCALATED", d.BUSINESS_OPEN, alert_end["text"])
    if how == "ok":
        return ("AWAITING_CLEAR", None, None)
    return ("CLOSED", "result_unchecked", ". 경보는 아직 켜져 있습니다")


def _settle(inc: Incident, how: str, said: str, fx: Effects, *, approved: bool, alert_end: dict | None, clear_wait_s: float, now: datetime,
            detail: dict) -> bool:
    verdict = closing(inc, how, approved=approved, alert_end=alert_end)
    if verdict is None:
        return False
    state, code, extra = verdict
    if state == "AWAITING_CLEAR":
        inc.clear_due_at = to_iso(plus_seconds(now, clear_wait_s))
        _audit(inc, fx, 'process', 'INCIDENT_AWAITING_CLEAR', dict(detail, clearDueAt=inc.clear_due_at))
        _go(inc, state, f"{said}"[:300] + f" — 경보가 아직 켜져 있어 풀리기를 기다림({korea_text(inc.clear_due_at)}까지)")
    elif state == "REJECTED_BY_OPERATOR":
        inc.reason = said
        _audit(inc, fx, 'process', 'GUIDE_REJECTED', detail)
        _go(inc, state, said[:300])
    elif state == "ESCALATED":
        _escalate(inc, fx, f"{code}: {extra or said}"[:300] if code != d.RESULT_REPORT else code, said, detail)
    else:
        if alert_end and alert_end.get("cleared"):
            inc.cleared = True
        _audit(inc, fx, 'process', 'INCIDENT_CLOSED', dict(detail, closing=code))
        _close(inc, code, said, extra)
    return True


@_transition
def on_result_report(inc: Incident, level: str, summary: str, fx: Effects, *, clear_wait_s: float, now: datetime, registered: bool = False,
                     approved: bool = True, alert_end: dict | None = None, measured_later: bool = False) -> bool:
    """결과 보고(svc:report)가 사건을 닫는다 — 어떻게 닫는지는 closing 표가 정한다. registered = 결과가 「정비 요청 등록」(등록했다는 것만 말한다 — 풀리기를
    기다리지 않는다). alert_end = 해제를 보내는 곳이 없는 경보의 끝(business_monitor.alert_end). measured_later = 이 보고 뒤에 효과 확인 단계가 남았다
    (명령 → 중간 보고 → 효과 확인) — 그 확인이 정하게 그대로 둔다. 돌려줌 = 사건을 바꿨는가."""
    if level not in ('ok', 'fail', 'rejected'):
        raise ValueError('결과 보고 등급은 ok · fail · rejected 입니다')
    if measured_later and level == 'ok':
        return False
    return _settle(inc, 'registered' if level == 'ok' and registered else level, f"결과 보고: {summary}", fx, approved=approved, alert_end=alert_end,
                   clear_wait_s=clear_wait_s, now=now, detail={'resultReport': summary, 'level': level})


@_transition
def on_clear_timeout(inc: Incident, now: datetime, fx: Effects) -> bool:
    """결과 보고(정상) 뒤 해제를 기다리던 사건의 마감(clear_due_at)이 지났는데 원천 경보가 풀리지 않았다 — 조치가 효과를 냈다는 확인이 없으니
    책임자 확인으로. 해제를 기다리는 사건이 아니거나 마감 전이면 그대로(False)."""
    if inc.state != 'AWAITING_CLEAR' or inc.cleared or not inc.clear_due_at or parse_iso(inc.clear_due_at) > now:
        return False
    wait = d.clear_wait_words(inc.asset)
    inc.reason = f"{d.CLEAR_TIMEOUT}: {wait}"
    _audit(inc, fx, 'process', 'CLEAR_TIMEOUT', {'alertId': inc.alert_id, 'clearDueAt': inc.clear_due_at})
    _go(inc, 'ESCALATED', f"결과 보고 뒤 경보가 {wait} 안에 풀리지 않음")
    return True


@_transition
def on_process_ended(inc: Incident, end_label: str, fx: Effects, *, reached_end: bool, approved: bool, alert_end: dict | None = None) -> bool:
    """사건을 맡은 처리 건이 끝났는데 결과 보고가 사건을 닫지 않았다 — closing 표로 닫는다. reached_end = 흐름이 업무 끝 이벤트에 닿았는가(사람이 닫음 ·
    승인 폐기 · 합류 불가 같은 기술 끝이면 거짓). 전에는 회복까지 확인한 건도 「조치가 끝까지 가지 않았으니」라며 책임자 확인으로 닫고, 효과를 재지 않은
    건은 「효과 확인 중」인 채 영영 열어 두었다. 명령이 오가는 중 · 해제를 기다리는 사건은 그대로(False)."""
    return _settle(inc, 'end' if reached_end else 'stopped', end_label, fx, approved=approved, alert_end=alert_end, clear_wait_s=0.0,
                   now=datetime.now(timezone.utc), detail={'processEnded': end_label, 'stateBefore': inc.state})
