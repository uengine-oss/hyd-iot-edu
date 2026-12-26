"""판단 하나의 상태와 승인 (pure, ontology v2): PENDING_APPROVAL → APPROVED | REJECTED | CLOSED_UNAPPROVED(승인 없이 처리 건이 끝남). 승인 뒤 실행 결과
(EXECUTED · PARTIAL)는 approval_hooks.record_execution 이 같은 판단에 적는다.

조치 후보 하나 = 조치 방법(Skill = SOP) 하나와 그 원자 조치들이다. 누가 승인할 수 있는가는 지식이 말한다: Skill -APPROVED_BY-> Role, Role.level —
그 역할이거나 더 높은 역할. 승인은 고른 안을 정할 뿐 아무것도 내지 않는다 — 정비 요청 · 발주 · 설비 명령은 흐름의 단계가 낸다.

승인은 흐름의 승인 단계마다 하나씩이다(approvals — 단계 · 역할 · 사람 · 사유 · 시각). 첫 승인이 안을 고르고, 뒤의 승인은 앞사람이 고른 그 안을
승인하거나 반려한다. 다음 승인이 남아 있는 동안 판단은 「승인 대기」이고, 마지막 승인에서 APPROVED 가 된다 — 전에는 판단 하나에 승인이 하나뿐이라
구매 담당이 승인하면 구매팀장은 「이미 승인됐습니다」만 보고 처리 건이 끝나지 않았다.
"""
from __future__ import annotations

from hydcommon.words import particle
from datetime import datetime, timezone

from .machine import _transition   # A143: decision mutations share the Incident state lock (see machine.STATE_LOCK)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def new(payload: dict) -> dict:
    d = dict(payload)
    d.update(state="PENDING_APPROVAL", created=d.get("created") or _now(), chosen=None, approvedBy=None, approvedRole=None,
             override=False, executions=[], approvals=[], next_approval=None, history=[{"state": "PENDING_APPROVAL", "t": _now()}])
    return d


def submission_scope(payload):
    """A producer task/generation owns one decision, independent of retries and leases."""
    origin = payload.get('origin') or {}
    scope = origin.get('process_scope')
    if isinstance(scope, dict) and scope.get('workitem'):
        return tuple(scope.get(k) for k in ('tenant', 'instance', 'workitem', 'generation', 'version'))
    return None


def _level(d: dict, role: str) -> int:
    r = (d.get("roles") or {}).get(role)
    return int(r["level"]) if r else 0


def may_approve(d: dict, opt: dict, role: str) -> bool:
    """The option's approver role itself, or any role ranked above it (ontology Skill -APPROVED_BY-> Role and role levels)."""
    from hydcommon.execution_scope import require_decision_option
    try:
        require_decision_option(d, opt)
    except ValueError:
        return False
    return holds_approver_role(d, opt, role)


def holds_approver_role(d: dict, opt: dict, role: str) -> bool:
    """Role only: the option's approver role or a higher one. Execution readiness is not checked — rejection uses this, so a decision whose
    options were all excluded (stock · rules) can still be closed by the role that would have approved it (2026-10-23 live: B stuck at approval)."""
    need = (opt.get("approver") or {}).get("id")
    need_level = int((opt.get("approver") or {}).get("level") or _level(d, need or ""))
    return not need or role == need or _level(d, role) > need_level


def holds_step_role(d: dict, role: str, step: dict) -> bool:
    """흐름의 승인 단계가 맡긴 역할(step['role'])이거나 그보다 높은 역할인가. 등급은 판단에 실린 역할 표가 말하고, 표에 없는 역할(학생이 만든 역할 등)은
    바로 그 역할만 된다."""
    need = step.get("role")
    return not need or role == need or _level(d, role) > _level(d, need) > 0


def _step_name(step: dict) -> str:
    return step.get("role_name") or step.get("role") or "이 단계의 담당"


def approver_roles(d: dict, opt: dict) -> list[str]:
    """지금 이 안을 승인할 수 있는 역할 id 들(등급 낮은 순) — 화면이 역할 규칙 사본 없이 단추를 켜고 끄게 응답에 싣는 값(W1-11 · W1-25). 앞 승인이 있으면
    그 안만, 지금 승인 단계가 맡긴 역할 이상이다. 접수는 서버가 approve 로 다시 판정한다."""
    following = d.get("next_approval")
    if d.get("approvals") and following:
        if opt["id"] != d.get("chosen"):
            return []
        known = [r for r in (d.get("roles") or {}) if holds_step_role(d, r, following)]
        roles = known if following.get("role") in known or not following.get("role") else [following["role"], *known]
        return sorted(roles, key=lambda r: (_level(d, r), r))
    roles = d.get("roles") or {}
    return [r for r in sorted(roles, key=lambda r: (_level(d, r), r)) if holds_approver_role(d, opt, r)]


STATE_WORDS = {"APPROVED": "이미 승인됐습니다", "REJECTED": "이미 반려됐습니다", "CLOSED_UNAPPROVED": "승인이 끝나기 전에 처리 건이 끝났습니다", "EXECUTED": "이미 실행됐습니다", "PARTIAL": "이미 일부 실행됐습니다"}


def _pending(d: dict) -> None:
    if d["state"] != "PENDING_APPROVAL":
        raise ValueError(f"이 판단은 {STATE_WORDS.get(d['state'], d['state'])}. 다시 승인하거나 반려할 수 없습니다")


def _open(d: dict) -> None:
    """앞 승인이 있는 판단의 다음 승인 · 반려를 받을 수 있는가. 앞 승인과 이 승인 사이에 흐름이 한 일(정비 요청 등록 …)이 있으면 판단은 이미 「승인됨 ·
    실행 완료」일 수 있다 — 그래도 흐름이 이 승인 단계를 열었으면 받는다. 반려됐거나 승인 없이 끝난 판단만 받지 않는다."""
    if not d.get("approvals") or d["state"] in ("REJECTED", "CLOSED_UNAPPROVED"):
        _pending(d)


def approved(d: dict) -> bool:
    """이 판단이 지금 승인된 판단인가 — 승인 뒤의 업무 거래를 낼 수 있는가를 이것으로 가른다. 승인 대기(다음 승인 · 다시 승인을 기다림) · 반려 · 승인 없이 끝난
    판단은 아니다."""
    return bool(d.get("chosen") and d.get("approvedBy")) and d.get("state") in ("APPROVED", "PARTIAL", "EXECUTED")


def _option(d: dict, option_id: str) -> dict:
    opt = next((o for o in d.get("options", []) if o["id"] == option_id), None)
    if opt is None:
        raise ValueError(f"판단 {d.get('id')}에 조치 후보 {option_id}{particle(option_id, '이')} 없습니다")
    return opt


def choice(d: dict, opt: dict) -> str | None:
    """승인한 사람이 AI 의 추천안을 어떻게 했나: 'as_proposed'(그대로) · 'tuned'(값을 바꿈) · 'other'(다른 안을 고름). AI 가 추천을 내지 못했거나, 앞사람이 고른 안을 이어 승인한 것이면 None —
    안을 고르는 것은 첫 승인자뿐이다. 견주는 것은 사람이 보고 고른 처음 판단의 추천과 설비 값이다(as_proposed). 다시 계산한 판과 견주면, 추천받은 팬 100 %를 70 %로 낮춰 승인했을 때 다른 안이
    1등이 되어 화면이 「추천안 그대로」라고 했다가 몇 초 뒤 「추천안 대신 골라」라고 했다(2026-12-26 9회차). 둘 다 아니다."""
    first = as_proposed(d)
    if not first.get("recommended") or len(d.get("approvals") or []) > 1:
        return None
    if opt["id"] != first["recommended"]:
        return "other"

    def settings(o: dict) -> dict:                 # 사람이 승인 판에서 바꿀 수 있는 것은 설비 명령의 값뿐이다
        return {a.get("param"): a.get("value") for a in o.get("actions") or [] if a.get("kind") == "command"}
    return "as_proposed" if settings(opt) == settings(_option(first, opt["id"])) else "tuned"


@_transition
def approve(d: dict, option_id: str, by: str, role: str, reason: str = "", *, step: dict | None = None) -> dict:
    """승인 하나를 판단에 적는다. step = 이 승인 단계 {todo, name, role, role_name}(흐름이 맡긴 역할). 다음 승인이 남았으면 이어서 await_next 를 부른다.
    첫 승인: 그 안의 승인 역할 이상이어야 하고, 흐름이 더 높은 역할에 맡겼으면 그 역할 이상이어야 한다. 뒤의 승인: 앞사람이 고른 안만, 그 단계가 맡긴
    역할 이상이 승인한다(안의 승인 역할은 앞사람이 이미 채웠다)."""
    _open(d)
    opt = _option(d, option_id)
    step = step or {}
    earlier = d.get("approvals") or []
    from hydcommon.execution_scope import require_decision_option
    require_decision_option(d, opt)
    if earlier:
        if option_id != d.get("chosen"):
            chosen = _option(d, d["chosen"])
            raise ValueError(f"앞에서 승인한 안은 「{chosen['name']}」입니다. 이 단계에서는 그 안을 승인하거나 반려합니다. 다른 안이 필요하면 반려하고 새 판단을 받으세요")
        if not holds_step_role(d, role, step):
            raise PermissionError(f"이 승인은 {_step_name(step)} 이상의 역할이 합니다")
    else:
        if not opt.get("feasible", False):
            why = "; ".join(v.get("annotation") or v.get("name") or v.get("rule", "") for v in opt.get("violations") or []) or "실행 조건에 맞지 않음"
            raise ValueError(f"'{opt['name']}'{particle(opt['name'], '은')} 규정상 고를 수 없습니다: {why}")
        if not may_approve(d, opt, role):
            need = (opt.get("approver") or {}).get("id")
            raise PermissionError(f"'{opt['name']}'{particle(opt['name'], '은')} {(opt.get('approver') or {}).get('name', need)} 이상의 역할이 승인합니다")
        need_level = int((opt.get("approver") or {}).get("level") or _level(d, (opt.get("approver") or {}).get("id") or ""))
        if _level(d, step.get("role") or "") > need_level and not holds_step_role(d, role, step):
            raise PermissionError(f"이 승인은 {_step_name(step)} 이상의 역할이 합니다")
        # 안을 고른 사람 · 역할 · 사유 — 승인 뒤 현재 조건 검사와 업무 거래의 요청자가 이 값을 읽는다
        d.update(chosen=option_id, approvedBy=by, approvedRole=role, override=choice(d, opt) != "as_proposed", reason=reason)
    entry = {"t": _now(), "by": by, "role": role, "option": option_id, "reason": reason, "todo": step.get("todo"), "step": step.get("name")}
    d["approvals"] = [*earlier, entry]
    d["next_approval"] = None
    if d["state"] == "PENDING_APPROVAL":
        d["state"] = "APPROVED"
    d["history"].append({"state": "APPROVED", **entry})
    # 승인은 고른 안을 정할 뿐 효과를 내지 않는다 — 그 안의 설비 명령 · 업무 거래는 흐름의 단계가 낸다(instances.skipped_actions)
    return {"option": opt}


def require_same_authority(snapshot: dict, by: str, role: str, step: dict | None = None) -> None:
    """이미 한 승인을 다시 전달 · 다시 보내기 · 물리기 할 수 있는 역할인가 — 승인 원문(snapshot)의 마지막 승인을 이 역할이 했어도 됐는지 같은 규칙으로 다시
    본다. 원문은 고치지 않는다. step = 그 승인 단계가 맡긴 역할 {role, role_name}."""
    from copy import deepcopy
    d = deepcopy(snapshot)
    last = d["approvals"][-1] if d.get("approvals") else {"option": d.get("chosen")}
    d["approvals"] = (d.get("approvals") or [])[:-1]
    d["state"] = "PENDING_APPROVAL"
    approve(d, last["option"], by, role, "same approval", step=step)


@_transition
def await_next(d: dict, step: dict) -> None:
    """승인했지만 다음 승인 단계가 남았다 — 누가 승인할 차례인지 적고(approver_roles 가 읽는다), 낸 거래가 없으면 판단을 승인 대기로 둔다. 승인할 때
    다음이 승인 단계로 정해졌으면 그때, 아니면 흐름이 그 단계를 열 때 부른다."""
    if not d.get("approvals") or d["state"] in ("REJECTED", "CLOSED_UNAPPROVED"):
        return
    d["next_approval"] = dict(step)
    if not d.get("executions"):
        d["state"] = "PENDING_APPROVAL"


def as_proposed(d: dict | None) -> dict | None:
    """AI가 낸 그대로의 판단 — AI 의 추천 · 낸 안 · 판단할 때의 값을 말하는 자리는 모두 이것을 읽는다. 값을 바꾸거나 예측을 다시 보고 승인하면 판단 기록은 미리 본 그 안 하나로 바뀌고
    recommended 도 그때 다시 매긴 순위가 된다. 처음 판은 original_decision 에 남는다(decision_reviews). 그것을 모르고 읽어, 되돌아온 승인에 고를 안이 없었고(ask_again), 추천을 따랐는지가
    뒤집혔고(choice), AI 가 내지 않은 안을 AI 의 추천으로 채점했고(judgment_eval), 정비 요청의 할 일이 승인한 안의 이름이 됐다(main._work_task)."""
    while d and isinstance(d.get("original_decision"), dict):
        d = d["original_decision"]
    return d


@_transition
def ask_again(d: dict) -> bool:
    """흐름이 새 판단 없이 같은 판단의 승인으로 돌아왔다(효과 확인 미달 → 다시 승인, 구매팀장 반려 → 구매 담당이 다시 고름) — 앞 승인은 past_approvals 에,
    반려는 history 에 이력으로 남기고, 어느 안이든 처음처럼 새로 고르게 한다. 다시 묻는 것은 흐름이 승인 단계를 다시 열었을 때뿐이다. 전에는 반려된 판단을
    열지 않아, 돌아온 담당자가 승인도 반려도 할 수 없었다. 이미 거래를 낸 판단은 열지 않는다(reissue). 바꿨으면 True."""
    if d["state"] == "CLOSED_UNAPPROVED" or not (d.get("approvals") or d["state"] == "REJECTED") or d.get("executions"):
        return False
    from copy import deepcopy
    d["past_approvals"] = [*(d.get("past_approvals") or []), *(d.get("approvals") or [])]
    first = as_proposed(d)
    if first is not d:
        kept = {k: d[k] for k in ("id", "created", "past_approvals", "history", "asked_first", "asked_nth") if k in d}
        d.clear()
        d.update(deepcopy(first), **kept)
    d.pop("rejected", None)
    d.update(state="PENDING_APPROVAL", approvals=[], next_approval=None, chosen=None, approvedBy=None, approvedRole=None, override=False, reason=None)
    d["history"].append({"state": "PENDING_APPROVAL", "t": _now()})
    return True


def reissue(d: dict, book: dict) -> dict | None:
    """정비 요청 · 발주를 이미 낸 판단의 승인으로 흐름이 돌아왔다(미달 → 다시 승인, 입고 지연 → 다시 승인) — 같은 안 목록을 새 번호의 판단으로 다시 묻는다.
    업무 시스템은 한 판단의 같은 거래를 한 번만 받으므로(중복 발주를 막는 규칙), 같은 번호로 다른 안을 승인하면 둘째 정비 요청 · 발주가 거절돼 그 단계가 멈췄다.
    앞 판단은 승인 · 거래 기록과 함께 그대로 남는다. 번호는 앞 번호에서 정해지므로(…-2, …-3) 도중에 끊겨 다시 불려도 판단이 둘 생기지 않는다.
    낸 거래가 없으면 None(ask_again 이 같은 판단을 연다)."""
    from copy import deepcopy
    if d["state"] == "CLOSED_UNAPPROVED" or not d.get("executions"):
        return None
    first, nth = d.get("asked_first") or d["id"], int(d.get("asked_nth") or 1) + 1
    if f"{first}-{nth}" in book:
        return book[f"{first}-{nth}"]
    again = {k: deepcopy(v) for k, v in as_proposed(d).items() if k not in ("rejected", "past_approvals", "process_approval_id", "created", "reason")}
    return new(dict(again, id=f"{first}-{nth}", asked_first=first, asked_nth=nth))


@_transition
def finalize(d: dict) -> bool:
    """다음 승인이 있을 줄 알고 승인 대기로 두었는데 흐름이 그 단계를 지나지 않고 실행으로 갔다(금액이 작아 팀장 승인을 거치지 않는 갈래 등) — 한 승인으로
    승인이 끝난 것이다. 바꿨으면 True."""
    if d["state"] != "PENDING_APPROVAL" or not d.get("approvals"):
        return False
    d.update(state="APPROVED", next_approval=None)
    return True


def may_reject(d: dict, role: str, step: dict | None = None) -> bool:
    """이 판단을 지금 반려할 수 있는 역할인가. 첫 승인 자리: 안 하나라도 승인할 수 있는 역할(실행 준비는 보지 않는다 — 모든 안이 재고 · 규정으로 빠진
    판단도 닫을 수 있어야 한다, 2026-10-23). 뒤의 승인 자리: 그 단계가 맡긴 역할 이상."""
    if d.get("approvals"):
        return holds_step_role(d, role, step or {})
    return any(holds_approver_role(d, option, role) for option in d.get("options") or [])


@_transition
def reject(d: dict, by: str, reason: str, *, role: str | None = None, step: dict | None = None) -> None:
    _open(d)
    step = step or {}
    if not d.get("approvals"):
        d.update(approvedBy=by)
    d.update(state="REJECTED", next_approval=None, reason=reason, rejected={"by": by, "role": role, "reason": reason, "t": _now(), "step": step.get("name")})
    d["history"].append({"state": "REJECTED", "t": _now(), "by": by, "role": role, "reason": reason, "todo": step.get("todo"), "step": step.get("name")})


@_transition
def close_unapproved(d: dict, reason: str) -> None:
    """승인을 기다리던 판단의 처리 건이 승인 없이 끝났다(조치 전 해소 · 사람이 닫음 · 시한 초과 등) — 판단도 끝낸다(전에는 「승인 대기」로
    남아 화면이 끝난 처리 건의 판단을 승인할 것처럼 보였다). reason = 처리 건이 끝난 곳."""
    _pending(d)
    d.update(state="CLOSED_UNAPPROVED", next_approval=None, reason=reason)
    d["history"].append({"state": "CLOSED_UNAPPROVED", "t": _now(), "by": "sys:process", "reason": reason})
