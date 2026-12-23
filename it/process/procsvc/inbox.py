"""U5 (mini ProcessGPT TODO 5): 역할 → 사람 · 내 작업함 · 알림.

HYD 에는 로그인이 없다. 이 PC 를 쓰는 사람은 늘 담당자(user:me) 한 명이고 모든 역할의 구성원이다(migration 000072). 포털은 그 사람 id 를
요청마다 실어 보내고, 이 모듈이 흐름 정의의 역할 바인딩과 그 사람 사이를 잇는다.

    업무분장  role_members(역할 → 사람). 사람 단계의 작업 행 user_id 는 정의가 적은 역할 바인딩 그대로다(role:operator …,
             engine.new_workitem) — 화면과 기록이 「어느 역할의 일인가」를 보여야 하므로 구성원이 한 명이어도 사람 id 로 바꿔 적지 않는다
             (resolve). 정의가 사람(user:*)을 직접 가리키면 그 사람이다. 역할에 구성원이 없으면 누구의 작업함에도 뜨지 않고, 작업함 응답의
             unassigned_roles 가 그 역할과 열린 일의 수를 알린다(조용한 성공 금지).
    내 작업함 inbox_view 는 user_id 가 나인 단계, 내가 구성원인 역할의 단계, 에이전트의 되물음(답할 사람 · 닫을 사람은 question_people 한 곳 —
             그 처리 건의 역할 · 참여자 · 질문한 사람, 사람이 하나도 묶이지 않은 처리 건이면 등록된 사람 누구나)을 모은다.
    사람 확인 사람이 한 일(승인 · 거절 · 제출 · 닫기 · 다시 전달 · 폐기 · 다시 수행 · 오일 분석 입력)은 등록된 사람 사용자(user:*)만 한다 —
             require_person 이 사람인지, check_actor 가 그 사람이 내세운 역할의 구성원인지 본다(아니면 PermissionError → 403). 요청에
             「누가」가 비어 있으면 actor_or_400 이 400(NOT_A_PERSON)으로 거절한다. 조치 카드의 역할 등급 검사(Skill -APPROVED_BY-> Role,
             hooks.approve_decision)는 따로 그대로다.
    알림      notifications. 사람 단계가 열리면 그 역할의 구성원 모두(정의가 사람을 가리키면 그 사람)에게, 단계가 멈추면 · 처리 건이 끝나면 참여자에게 쓴다.
             알림은 그때 있었던 일을 적고, 그 일이 끝나면(승인 · 제출 · 다시 하기 · 닫기) 읽음이 된다(instances._transition).
             에이전트의 질문 알림은 워커가 쓴다(agent-worker runner._asker_of → role:operator). 역할 id 로 온 알림은 그 역할 사람이 모두 본다.

엔진 훅: 흐름이 단계에 닿는 다섯 자리(process_workitem · _fire_timeout · _abort_before_action · start_definition · rework)에서
apply_advance(rt, inst, adv) 를 저장 전에 부른다 — 에이전트 단계의 담당 배정(agent_authoring.apply_agent_map)은 같은 트랜잭션에 쓰이고
알림은 커밋 뒤(_after_commit) 쓴다.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from hydcommon.timeutil import parse_iso

from . import approval_part

log = logging.getLogger("process.inbox")

PERSON = "user:"
ROLE = "role:"
TYPE_TASK = "task_assigned"          # 사람 단계가 나에게 옴
TYPE_END = "instance_completed"      # 내 처리 건이 끝남
TYPE_QUESTION = "workitem_bpm"       # 에이전트의 질문 (agent-worker 가 쓰는 type)
TYPE_STUCK = "step_stuck"            # 단계가 멈춰 사람이 조치해야 함
TYPE_LATE = "task_late"              # 사람 단계가 늦다(흐름의 「승인 지연」 보고) — 그 단계로 가고, 그 단계를 처리하면 읽음이 된다


# ---------------------------------------------------------------- 업무분장 조회
def person_users(repo, tenant_id: str) -> list[dict]:
    """사람 사용자: is_agent 가 아니고 id 가 user:* 인 행(역할 사용자 role:* 는 온톨로지 Role 이지 사람이 아니다)."""
    return [u for u in repo.list_users(None, tenant_id) if not u.get("is_agent") and str(u.get("id", "")).startswith(PERSON)]


def role_users(repo, tenant_id: str) -> list[dict]:
    return [u for u in repo.list_users(None, tenant_id) if str(u.get("id", "")).startswith(ROLE)]


def members_of(repo, tenant_id: str, role_id: str) -> list[str]:
    return sorted({m["user_id"] for m in repo.list_role_members(tenant_id, role_id)})


def roles_of(repo, tenant_id: str, user_id: str) -> list[str]:
    return sorted({m["role_id"] for m in repo.list_role_members(tenant_id) if m["user_id"] == user_id})


def resolve(repo, tenant_id: str, endpoint: str | None) -> dict:
    """역할 바인딩 하나의 구성원을 읽는다. {'kind': 'person'|'role'|'none', 'user_id': 단계에 적을 user_id, 'members': [...]}.
    역할에 묶인 단계는 역할 그대로 둔다(role) — 화면과 기록이 「어느 역할의 일인가」를 보여야 하기 때문이다. 구성원이 한 명일 때
    사람으로 바꿔 적던 규칙은 2026-11-13 에 없앴다(사람은 담당자 한 명이고 모든 역할의 구성원이다 — migration 000072).
    구성원이 없으면 none(작업함에 안 뜸). 정의가 사람(user:*)을 직접 가리키면 person 이다."""
    if not endpoint:
        return {"kind": "none", "user_id": endpoint, "members": []}
    if endpoint.startswith(PERSON):
        return {"kind": "person", "user_id": endpoint, "members": [endpoint]}
    if endpoint.startswith(ROLE):
        members = members_of(repo, tenant_id, endpoint)
        return {"kind": "role" if members else "none", "user_id": endpoint, "members": members}
    return {"kind": "none", "user_id": endpoint, "members": []}


def is_human_row(row: dict) -> bool:
    return not row.get("agent_orch") and not row.get("agent_mode") and not str(row.get("user_id") or "").startswith("sys:")


def notification_targets(repo, tenant_id: str, endpoint: str | None) -> list[str]:
    """알림을 받을 사람들. 사람이면 그 사람, 역할이면 구성원 모두, 구성원이 없으면 역할 id 그대로(나중에 역할에 들어온 사람이 본다)."""
    r = resolve(repo, tenant_id, endpoint)
    return r["members"] or ([endpoint] if endpoint else [])


# ---------------------------------------------------------------- 엔진 훅
def apply_advance(rt, inst: dict, adv) -> None:
    """흐름이 닿은 사람 단계의 알림을 커밋 뒤에 예약한다(단계의 user_id 는 정의가 적은 역할 그대로다 — resolve)."""
    tenant = rt.tenant_id
    from .agent_authoring import apply_agent_map
    apply_agent_map(rt, inst, adv)        # B1: 에이전트 단계 → 배정 표(activity_agent_map)의 에이전트(없으면 정의의 역할 담당 그대로)
    for row in adv.reached:
        if row.get("status") != "IN_PROGRESS" or not is_human_row(row):
            continue
        endpoint = row.get("user_id")
        rt._after_commit(_notify_task, rt.repo, tenant, inst, dict(row), endpoint)
    if adv.ended:
        try:
            end_name = (rt.definition_for(inst).events.get(adv.ended) or {}).get("name") or "종료"
        except (LookupError, ValueError):
            end_name = "종료"
        rt._after_commit(_notify_end, rt.repo, tenant, dict(inst), end_name)


def task_url(proc_inst_id: str, todo_id: str) -> str:
    """포털 주소(해시 뒤): 처리 건 하나의 단계 하나. 알림·작업함 링크가 같은 모양을 쓴다."""
    return f"/instances/{proc_inst_id}/task/{todo_id}"


def _notify_task(repo, tenant, inst, row, endpoint):
    name = inst.get("proc_inst_name") or inst.get("proc_inst_id")
    targets = notification_targets(repo, tenant, endpoint)
    asks = "승인을" if row.get("tool") in (approval_part.CARD_TOOL, approval_part.TOOL) else "입력을"
    for user_id in targets:
        repo.insert_notification({"title": row.get("activity_name") or row.get("activity_id"), "type": TYPE_TASK,   # 제목 = 단계 이름(포털이 화면 이름으로 바꾼다)
                                  "description": f"{name} · {asks} 요청했습니다",
                                  "user_id": user_id, "tenant_id": tenant, "url": task_url(row["proc_inst_id"], row["id"]), "from_user_id": "sys:process"})


TYPE_NOTICE = "process_notice"         # C2: 시스템 task 의 공지(정비 완료 · 입고 확인) — 처리 건 참여자에게


def notify_participants(repo, tenant, inst, title, description, url=None, kind=None) -> int:
    """C2: 처리 건 참여자(사람)에게 포털 알림 한 줄씩. 알림을 받은 사람 수를 돌려준다 — 구성원이 없는 역할로 남긴 알림은 받은 사람이 없으므로 세지 않는다."""
    seen = _people(repo, tenant, inst)
    for user_id in seen:
        repo.insert_notification({"title": title, "type": kind or TYPE_NOTICE, "description": description, "user_id": user_id, "tenant_id": tenant,
                                  "url": url or f"/instances/{inst['proc_inst_id']}", "from_user_id": "sys:process"})
    return sum(str(u).startswith(PERSON) for u in seen)


def notify_stuck(repo, tenant, inst, row, why) -> None:
    """단계가 멈췄다 — 다른 화면에 있어도 알게. 받을 사람은 참여자이고, 사람이 하나도 묶이지 않은 처리 건이면 등록된 사람 모두다(question_people 과 같은 까닭)."""
    name = inst.get("proc_inst_name") or inst.get("proc_inst_id")
    for user_id in _people(repo, tenant, inst) or [u["id"] for u in person_users(repo, tenant)]:
        repo.insert_notification({"title": f"「{row.get('activity_name') or row['activity_id']}」 단계가 멈췄습니다", "type": TYPE_STUCK,
                                  "description": f"{name} · {why}" if why else str(name), "user_id": user_id, "tenant_id": tenant,
                                  "url": task_url(row["proc_inst_id"], row["id"]), "from_user_id": "sys:process"})


def _people(repo, tenant, inst) -> list[str]:
    """이 처리 건의 참여자가 알림을 받을 id 들(겹침 없이, 시스템 · 에이전트 제외)."""
    seen: list[str] = []
    for p in inst.get("participants") or []:
        if not str(p).startswith((PERSON, ROLE)):
            continue
        for user_id in notification_targets(repo, tenant, p):
            if user_id not in seen:
                seen.append(user_id)
    return seen


def _notify_end(repo, tenant, inst, end_name):
    """처리 건이 끝났다는 알림 — 결과 보고가 이미 결과를 알렸으면 보내지 않는다. 전에는 「[미달] 긴급 대응 결과」 바로 뒤에 「처리 완료」가 또 와, 미달인 건이
    잘 끝난 것처럼 읽혔다."""
    from . import engine
    report = engine.variables(inst).get("result_report")
    if isinstance(report, dict) and report.get("level") != "info":
        return
    name = inst.get("proc_inst_name") or inst.get("proc_inst_id")
    for user_id in _people(repo, tenant, inst):
        repo.insert_notification({"title": f"{name} 처리 건이 끝났습니다", "type": TYPE_END, "description": _end_words(end_name),
                                  "user_id": user_id, "tenant_id": tenant, "url": f"/instances/{inst['proc_inst_id']}", "from_user_id": "sys:process"})


#: 끝 이벤트의 이름이 이런 말이면 결과로 따로 말할 것이 없다(「끝난 곳: 끝」이 알림에 나갔다 — 화면 resultReport.js 의 PLAIN_END 와 같은 뜻)
PLAIN_END = frozenset({"", "끝", "종료", "완료", "처리 완료", "end"})


def _end_words(end_name) -> str:
    """끝 알림의 설명 한 줄: 끝 이벤트의 이름이 결과를 말하면 그 이름, 아니면 결과를 어디서 보는지."""
    name = str(end_name or "").strip()
    return "처리 건에서 한 일을 확인하세요" if name.lower() in PLAIN_END else f"끝난 곳: {name}"


# ---------------------------------------------------------------- 승인자 = "나"
NOT_A_PERSON = "담당자 정보 없이 온 요청이라 처리하지 않았습니다. 포털 화면을 새로 고친 뒤 다시 하세요"


def actor_or_400(by) -> str:
    """기록에 남길 「누가」(담당자 이름이나 id). 비어 있으면 이름을 지어 넣지 않고 400 으로 거절한다 —
    「지식 관리자」 · 「수강생」 · 「포털」 · 「나 미선택」 같은 자리표가 감사 · 처리 기록에 사람처럼 남지 않게(2026-11-13).
    포털은 늘 담당자를 실어 보낸다(www/inbox.js me). 사람인지까지 보는 자리는 require_person 을 쓴다."""
    who = str(by or "").strip()
    if not who:
        from fastapi import HTTPException
        raise HTTPException(400, NOT_A_PERSON)
    return who


def require_person(repo, tenant_id: str, by: str | None) -> dict:
    """사람이 한 일인지 확인하는 한 곳(승인 · 거절 · 제출 · 닫기 · 실행 취소 · 다시 평가): 포털의 "나"(사람 사용자 user:*)이고 사용자 표에 있는
    사람이어야 한다. → 그 사용자 행. 아니면 PermissionError(→ 403) — 이름만 적은 자유 입력은 받지 않는다."""
    if not str(by or "").startswith(PERSON):
        raise PermissionError(NOT_A_PERSON)
    user = next(iter(repo.list_users([by], tenant_id)), None)
    if user is None or user.get("is_agent"):
        raise PermissionError(f"등록되지 않은 사용자입니다: {by}")
    return user


def check_actor(repo, tenant_id: str, by: str | None, role: str | None) -> str:
    """승인자 확인: 사람(require_person)이고 그 사람이 내세운 역할의 구성원이어야 한다(역할 등급 검사 approve_decision 은 따로 그대로).
    통과하면 사람 id, 아니면 PermissionError(→ 403)."""
    user = require_person(repo, tenant_id, by)
    mine = roles_of(repo, tenant_id, by)
    if role not in mine:
        names = {r["id"]: r.get("username") or r["id"] for r in role_users(repo, tenant_id)}
        held = ", ".join(names.get(r, r) for r in mine) or "없음"
        raise PermissionError(f"{user.get('username') or by} 님은 {names.get(role, role) or '고른'} 역할이 아니어서 그 역할로 할 수 없습니다(내 역할: {held})")
    return by


def question_people(inst) -> set[str] | None:
    """에이전트가 사람에게 되물은 질문을 보고(내 작업함의 asked) 답하거나(human_response) 답하지 않고 닫을(close_agent_task) 사람 — 이 한 곳이
    정한다: 그 처리 건의 역할 담당 · 참여자, 그리고 질문하기로 그 처리 건을 연 사람(처리 건 값 asked_by — 사람 id 일 때). 질문하기 처리 건의
    담당 · 참여자는 답변 에이전트뿐이라, 전에는 에이전트가 되물으면 질문한 사람조차 답하면 「배정된 담당자만」으로 거절됐다(2026-11-24).
    사람(user:*)이나 역할(role:*)이 하나도 묶이지 않은 처리 건(에이전트만 있는 흐름 — 직접 시작 · 경보 시작은 시작한 사람을 남기지 않는다)은
    None: 이 PC 에 등록된 사람 누구나다. 워커가 그런 흐름의 되물음에 「사람 단계가 없어 알림을 보내지 않았습니다 — 처리 건 화면에서
    답하세요」라고 적는데(agent-worker runner._askers_of 가 빈 목록), 서버가 그 답을 403 으로 막아 질문이 영영 남았다(2026-11-24 적대 검토)."""
    from . import engine
    asker = engine.variables(inst).get('asked_by')
    people = ({b.get('endpoint') for b in inst.get('role_bindings') or []} | set(inst.get('participants') or [])
              | ({asker} if isinstance(asker, str) and asker.startswith(PERSON) else set()))
    return people if any(str(p).startswith((PERSON, ROLE)) for p in people) else None


def require_task_actor(repo, tenant_id, inst, wi, by, *, question=False):
    """Use the same assignment rules for submission as for the person's inbox."""
    require_person(repo, tenant_id, by)
    mine = set(roles_of(repo, tenant_id, by)) | {by}
    allowed = question_people(inst) if question else {wi.get('user_id')}
    if allowed is not None and not mine & allowed:
        raise PermissionError('이 단계나 질문을 맡은 사람만 제출할 수 있습니다')


def person_name(repo, tenant_id: str, by: str | None) -> str:
    """승인자 이름(메일 · 결과 보고 틀의 {approved_by_name}) — 사람 사용자(user:*)의 사용자 표 이름. 사람 id 가 아니면 PermissionError
    (check_actor 와 같은 규칙), 사용자 표에 이름이 없으면 LookupError(좌표: id)."""
    user = require_person(repo, tenant_id, by)
    if not user.get("username"):
        raise LookupError(f"승인한 사람({by})의 이름이 사용자 목록에 없습니다")
    return user["username"]


# ---------------------------------------------------------------- 내 작업함
def inbox_view(rt, user_id: str, now=None) -> dict:
    """나에게 배정된 것 · 내 역할 공용인 것 · 내 역할에 온 에이전트 질문. 각 항목은 처리 건 이름 · 단계 이름 · 기한(붙은 타이머)을 품는다."""
    repo, tenant = rt.repo, rt.tenant_id
    user = next((u for u in repo.list_users([user_id], tenant)), None)
    if user is None or not str(user_id).startswith(PERSON):
        raise LookupError(f"등록되지 않은 사용자입니다: {user_id}")
    my_roles = roles_of(repo, tenant, user_id)
    mine = set(my_roles) | {user_id}
    # 진행 중인 처리 건 · 열린 작업 전부(자르지 않는다 — 자르면 오래된 「내가 할 일」 작업이 말없이 사라진다). 열린 것만 읽으므로 크기는 지금 열린 일의 수다
    instances = {i["proc_inst_id"]: i for i in repo.list_instances(status="RUNNING", limit=None, tenant_id=tenant)}
    rows = repo.list_workitems(status="IN_PROGRESS", limit=None, tenant_id=tenant)
    tasks, asked, unassigned = [], [], {}
    timers: dict[str, list[dict]] = {}
    for w in rows:
        timers.setdefault(w["proc_inst_id"], []).append(w)
    for w in rows:
        inst = instances.get(w["proc_inst_id"])
        if inst is None:
            continue
        if w.get("draft_status") == "HUMAN_ASKED":
            people = question_people(inst)
            if people is None or people & mine:
                asked.append(_item(rt, inst, w, timers, "question", "role", now))
            continue
        if not is_human_row(w):
            continue
        owner = w.get("user_id")
        if owner == user_id:
            tasks.append(_item(rt, inst, w, timers, _kind(rt, inst, w), "me", now))
        elif owner in my_roles:
            tasks.append(_item(rt, inst, w, timers, _kind(rt, inst, w), "role", now))
        elif str(owner or "").startswith(ROLE) and not members_of(repo, tenant, owner):
            unassigned[owner] = unassigned.get(owner, 0) + 1
    tasks.sort(key=lambda t: (t["assignment"] != "me", t.get("due_date") or "9", t["start_date"]))
    return {"user": user, "roles": my_roles, "tasks": tasks, "asked": asked,
            "unassigned_roles": [{"role_id": r, "open_tasks": n} for r, n in sorted(unassigned.items())],
            "unread": repo.count_unread_notifications(tenant, sorted(mine))}


def _kind(rt, inst, w) -> str:
    try:
        tool = (rt.definition_for(inst).activities.get(w["activity_id"]) or {}).get("tool") or ""
    except (LookupError, ValueError):
        tool = ""
    return {approval_part.CARD_TOOL: "select", approval_part.TOOL: "approve"}.get(tool, "form")


def _item(rt, inst, w, timers, kind, assignment, now=None) -> dict:
    due = None
    try:
        attached = {e["id"] for e in rt.definition_for(inst).attached_events(w["activity_id"])}
    except (LookupError, ValueError):
        attached = set()
    for t in timers.get(w["proc_inst_id"], []):
        if t["activity_id"] in attached and t.get("due_date"):
            due = t["due_date"] if due is None else min(due, t["due_date"])
    return {"id": w["id"], "proc_inst_id": w["proc_inst_id"], "proc_inst_name": inst.get("proc_inst_name"), "proc_def_id": inst.get("proc_def_id"),
            "activity_id": w["activity_id"], "activity_name": w.get("activity_name"), "status": w["status"], "draft_status": w.get("draft_status"),
            "user_id": w.get("user_id"), "username": w.get("username"), "start_date": w.get("start_date"), "due_date": due,
            "kind": kind, "assignment": assignment, "generation": w.get("generation") or 0,
            "elapsed_s": _elapsed(w.get("start_date"), now), "link": "#" + task_url(w["proc_inst_id"], w["id"])}


def _elapsed(start, now=None) -> int | None:
    """단계가 열린 뒤 지난 실제 초(벽시계). 시작 시각이 없거나 읽을 수 없으면 None — 화면은 '–'로 보인다."""
    if not start:
        return None
    try:
        began = start if isinstance(start, datetime) else parse_iso(str(start))
    except ValueError:
        return None
    if began.tzinfo is None:
        began = began.replace(tzinfo=timezone.utc)
    return max(0, int(((now or datetime.now(timezone.utc)) - began).total_seconds()))


# ---------------------------------------------------------------- 알림
def with_links(repo, notes: list[dict]) -> list[dict]:
    """알림마다 포털 링크(link)를 붙인다. 워커의 질문 알림은 url 이 /todolist/<id> 라 처리 건 id 를 작업에서 찾는다.
    작업이 지워졌으면 link 는 None 이고 link_error 에 사유를 둔다(빈 링크로 조용히 두지 않는다)."""
    out = []
    for n in notes:
        n = dict(n)
        url = str(n.get("url") or "")
        if url.startswith("/instances/"):
            n["link"] = "#" + url
        elif url.startswith("/todolist/"):
            wi = repo.get_workitem(url.rsplit("/", 1)[-1])
            n["link"] = "#" + task_url(wi["proc_inst_id"], wi["id"]) if wi else None
            if not wi:
                n["link_error"] = "알림이 가리키는 작업을 찾지 못했습니다"
        else:
            n["link"] = None
        out.append(n)
    return out


def user_ids_for(repo, tenant_id: str, user_id: str) -> list[str]:
    """알림 조회 대상 id: 나 + 내 역할(역할 id 로 온 알림, 예: 워커의 질문 알림)."""
    return sorted({user_id, *roles_of(repo, tenant_id, user_id)})


def assignment_board(repo, tenant_id: str) -> dict:
    """업무분장 화면: 역할마다 구성원, 사람마다 역할."""
    members = repo.list_role_members(tenant_id)
    roles = [{"id": r["id"], "name": r.get("username") or r["id"], "members": sorted({m["user_id"] for m in members if m["role_id"] == r["id"]})}
             for r in role_users(repo, tenant_id)]
    people = [{"id": u["id"], "name": u.get("username") or u["id"], "email": u.get("email"), "roles": sorted({m["role_id"] for m in members if m["user_id"] == u["id"]})}
              for u in person_users(repo, tenant_id)]
    return {"roles": roles, "people": people}
