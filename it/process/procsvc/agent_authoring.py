"""B1: 포털에서 에이전트 · 스킬 · 역할을 만들고 고치고 붙이기, 단계 → 에이전트 배정, 되돌리기.
사람은 이 PC의 담당자 한 명이고 모든 역할의 구성원이다(migration 000072) — 역할에 사람을 넣고 빼는 길은 없다. 역할을 만들면 담당자가
구성원이 된다(create_role 한 곳).

원천은 U2 와 같다(읽는 쪽은 agents_store.agent_settings — 워커와 포털이 같은 함수를 부른다):
  에이전트 public.users(is_agent) · 스킬 public.tenant_skills · 붙이기 public.agent_skills · 업무분장 public.role_members.
여기서 더한 것(migration 20261008000041):
  origin          'seed'(기본, 보호) | 'user'(포털에서 만든 것). 기본 행은 고치기 · 지우기를 사유와 함께 거절 → "복제해서 고치기"만.
  activity_agent_map  (정의 id, 단계 id) → 에이전트. 정의(BPMN) 원본은 그대로 두고, 흐름이 그 단계에 닿을 때 작업 행의 user_id 를
                  그 에이전트로 쓴다(apply_agent_map — inbox.apply_advance 가 엔진의 다섯 자리에서 부른다). 워커는 작업 행 user_id 로
                  프로필을 읽으므로(agent-worker context.prepare) 배정 = 실제 실행 담당. 적용 기록은 task_assignments(kind='agent_map').
  reset           포털에서 만든 것(origin='user' 에이전트 · 스킬 · 스킬 붙이기 · 업무분장 · 역할, 모든 단계 배정)만 지운다. 기본은 그대로.
  역할 만들기     G10(전체 과정 랩업): users 의 role:<키> 행(사람 아님, origin='user'). 흐름 가져오기는 레인 이름 = 역할 이름이면 그 역할로
                  잇는다(bpmn_import.merge_mapping) — 그래서 역할 이름은 테넌트 안에서 겹치지 않게 받는다. 흐름 정의나 조치 방법(지식)이
                  쓰는 역할은 지우지 않는다(지우기 · 되돌리기 모두).
  역할의 정본     어떤 역할이 있고 누가 그 역할인지는 업무 DB(users 의 role:* 행 · role_members) 한 곳이 정한다. 지식 그래프의 Role 노드는 그
                  투영이다(project_roles — 업무 DB 의 공급사 · 견적을 그래프로 옮기는 scm_sync 와 같은 방식): DB 에 있는 역할은 그래프에 있고,
                  DB 에 없는 역할은 그래프에도 없다. 전에는 두 목록이 따로여서 포털에서 만든 역할은 문서의 승인 역할로 쓸 수 없었고(문서 적재 검사 ·
                  조치 방법 화면이 그래프를 본다), 문서가 말하는 그래프의 역할(품질팀장 · 공장장)은 DB 에 없어 승인이 「구성원 아님」으로 막혔다.
                  그래프가 아는 것은 역할의 지식 속성뿐이다: 승인 권한의 크기(level)와 소속 부서(MEMBER_OF — 시드가 넣는다).

원본(process-gpt-vue3@867e8cf): AgentField.vue:64-170(이름 · 역할 · 목표 · 성격 · 도구(등록된 MCP 서버) · 스킬 · 모델),
ProcessGPTBackend.ts:4250-4306(putAgent · deleteAgent), :4393-4441(replaceAgentSkills · deleteAgentSkill · deleteAgentSkillsBySkill),
AgentSelectField.vue(단계의 담당 에이전트 — 제품은 정의 activity 에 쓴다; HYD 는 정의 고정이라 배정 표), /work-assignment(역할 → 사람).
"""
from __future__ import annotations

from hydcommon.words import josa, particle
import logging
import re
import secrets

from .agents_store import SKILL_NAME_RE, csv_list, split_frontmatter

log = logging.getLogger("process.agent_authoring")

USER = "user"
SEED = "seed"
KIND_MAP = "agent_map"
ROLE_KEY_RE = re.compile(r"^[a-z0-9](?:[a-z0-9]|-(?!-)){0,39}$")
ROLE_KINDS = ("manager", "operator")          # users.role — agents_store.ROLE_WORDS 의 사람 쪽 두 낱말(시드와 같은 값)
LIMITS = {"name": 60, "role": 200, "goal": 500, "persona": 2000, "description": 300, "content": 60000}


class AuthoringError(Exception):
    """사람이 읽을 사유와 HTTP 상태. 조용한 성공 · 빈 성공 금지 — 거절은 모두 이 예외로."""
    status = 422

    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.message = message
        if status is not None:
            self.status = status


def origin_of(row: dict | None) -> str:
    return (row or {}).get("origin") or SEED


def _text(body: dict, key: str, label: str, *, required: bool = False) -> str:
    value = body.get(key)
    value = "" if value is None else str(value).strip()
    if required and not value:
        raise AuthoringError(f"{josa(label, '을')} 적으세요")
    if len(value) > LIMITS[key]:
        raise AuthoringError(f"{josa(label, '은')} {LIMITS[key]:,}자까지 적습니다(지금 {len(value):,}자)")
    return value


# ---------------------------------------------------------------- 읽기 도우미
def server_options(repo, tenant_id: str) -> list[dict]:
    """에이전트 폼의 "쓸 도구" 선택지 = 등록된 서버와 그 서버를 붙일 수 있는지(mcp_registry.selectable — 저장 검사와 같은 판정).
    붙일 수 없는 서버는 까닭과 함께 보여 폼에서 고르기 전에 안다(저장할 때야 422 로 거절되지 않게)."""
    from . import mcp_registry
    return [{"name": s["name"], "description": s.get("description") or "", "origin": s["origin"], "selectable": s["selectable"],
             "reason": s["reason"], "check": s["check"]}
            for s in mcp_registry.selectable(mcp_registry.store_for(repo), tenant_id)["servers"]]


def agents_of(repo, tenant_id: str) -> list[dict]:
    """AI 에이전트(시스템 수행자 제외)."""
    return [u for u in repo.list_users(None, tenant_id) if u.get("is_agent") and (u.get("agent_type") or "agent") == "agent"]


def get_agent(repo, tenant_id: str, agent_id: str) -> dict:
    row = next((u for u in repo.list_users([agent_id], tenant_id) if u.get("is_agent")), None)
    if row is None:
        raise AuthoringError("이 에이전트가 없습니다. 지워졌을 수 있으니 목록을 새로 고치세요", 404)
    return row


def _name(row: dict) -> str:
    return row.get("username") or row.get("id") or ""


def _protect(row: dict, what: str) -> None:
    if origin_of(row) != USER:
        system = (row.get("agent_type") or "agent") == "system"
        raise AuthoringError(f"「{_name(row)}」{particle(_name(row), '은')} " + (f"정해진 일만 하는 시스템이라 {what} 수 없습니다" if system else
                             f"기본 제공 에이전트라 {what} 수 없습니다. [복제해서 고치기]로 사본을 만들어 쓰세요"), 403)


# ---------------------------------------------------------------- 에이전트
#: 고치기(PUT)에 꼭 있어야 하는 칸 — 빠진 칸을 빈 값으로 읽어 도구 · 스킬 · 성격을 말없이 지우지 않는다(P3-26)
AGENT_FIELDS = ("name", "role", "goal", "persona", "model", "tools", "skills", "work_rules")


def agent_text_fields(body: dict) -> dict:
    """저장소를 읽지 않는 칸 검사 — 이름 · 목표(필수) · 역할 · 성격 길이, 수업 모델, 업무 규칙 키. 출발본 검증(config_bundle.validate)도
    같은 함수를 불러, 검증을 통과한 파일이 적용 단계에서 칸 규칙으로 실패하지 않는다."""
    name = _text(body, "name", "이름", required=True)
    goal = _text(body, "goal", "목표", required=True)
    role = _text(body, "role", "역할")
    persona = _text(body, "persona", "성격 · 말투")
    model = str(body.get("model") or "").strip()
    from .course_policy import Policy
    reason = Policy.agent_model_error(model)        # 수업 모델 밖 모델은 두 단계 모두 악용 지점(course_policy)
    if reason:
        raise AuthoringError(reason, 403)
    key = str(body.get("work_rules") or "").strip() or None
    from . import work_rules
    try:
        work_rules.rules_for(key)
    except work_rules.UnknownWorkRules as e:
        raise AuthoringError(str(e)) from e
    return {"username": name, "goal": goal, "role": role or None, "persona": persona or None, "model": model or None, "work_rules": key}


def agent_fields(repo, tenant_id: str, body: dict, *, self_id: str | None = None) -> dict:
    out = agent_text_fields(body)
    name = out["username"]
    same = [u for u in repo.list_users(None, tenant_id)
            if u.get("is_agent") and u.get("id") != self_id and _name(u).strip().lower() == name.lower()]
    if same:
        raise AuthoringError(f"이름이 「{name}」인 에이전트가 이미 있습니다. 다른 이름을 적으세요", 409)
    from . import mcp_registry   # B2 게이트: 연결 검사를 통과한(또는 기준) 서버만 에이전트 도구로 붙인다
    store = mcp_registry.store_for(repo)
    servers = store.servers(tenant_id)
    tools = list(dict.fromkeys(csv_list(body.get("tools"))))
    unknown = [t for t in tools if t not in servers]
    if unknown:
        raise AuthoringError(f"등록하지 않은 도구 서버입니다: {', '.join(unknown)}. [도구 연결]에 먼저 등록하거나 목록에서 고르세요")
    refused = mcp_registry.refuse_reasons(store, tenant_id, tools)
    if refused:
        raise AuthoringError("붙일 수 없는 도구 서버가 있습니다. " + " / ".join(refused))
    skills = list(dict.fromkeys(csv_list(body.get("skills"))))
    if skills:
        stored = {s["skill_name"] for s in repo.list_skills(tenant_id, skills)}
        missing = [s for s in skills if s not in stored]
        if missing:
            raise AuthoringError(f"이 스킬이 없습니다: {', '.join(missing)}. 지워졌을 수 있으니 목록에서 다시 고르세요")
    out.update(tools=",".join(tools) if tools else None, skills=skills)
    return out


def _new_agent_id(repo, tenant_id: str) -> str:
    for _ in range(20):
        candidate = f"agent:u-{secrets.token_hex(4)}"
        if not repo.list_users([candidate], tenant_id):
            return candidate
    raise AuthoringError("에이전트를 만들지 못했습니다. 다시 하세요", 500)


def create_agent(repo, tenant_id: str, body: dict, *, by: str | None = None) -> dict:
    f = agent_fields(repo, tenant_id, body)
    skills = f.pop("skills")
    row = {"id": _new_agent_id(repo, tenant_id), **f, "is_agent": True, "agent_type": "agent", "tenant_id": tenant_id, "origin": USER}
    repo.write_agent(row, skills, create=True)
    log.info("agent created %s by %s", row["id"], by)
    return get_agent(repo, tenant_id, row["id"])


def update_agent(repo, tenant_id: str, agent_id: str, body: dict, *, by: str | None = None) -> dict:
    """고치기는 전 칸을 받는다(AGENT_FIELDS) — 빠진 칸은 사유와 함께 거절한다(빈 값으로 지우지 않는다)."""
    missing = [k for k in AGENT_FIELDS if k not in body]
    if missing:
        raise AuthoringError(f"빠진 칸이 있어 고치지 않았습니다: {', '.join(missing)}. 비우려면 빈 값으로 보내세요")
    row = get_agent(repo, tenant_id, agent_id)
    _protect(row, "고칠")
    f = agent_fields(repo, tenant_id, body, self_id=agent_id)
    skills = f.pop("skills")
    repo.write_agent({**row, **f}, skills, create=False)
    log.info("agent updated %s by %s", agent_id, by)
    return get_agent(repo, tenant_id, agent_id)


def clone_agent(repo, tenant_id: str, agent_id: str, body: dict | None = None, *, by: str | None = None) -> dict:
    """기본이든 내가 만든 것이든 사본(origin=user)을 만든다. 시스템 수행자(SCADA · CMMS …)는 에이전트 설정이 없어 복제하지 않는다."""
    src = get_agent(repo, tenant_id, agent_id)
    if (src.get("agent_type") or "agent") != "agent":
        raise AuthoringError(f"「{_name(src)}」{particle(_name(src), '은')} 정해진 일만 하는 시스템이라 복제할 수 없습니다", 403)
    taken = {_name(u).strip().lower() for u in repo.list_users(None, tenant_id) if u.get("is_agent")}
    name = str((body or {}).get("name") or "").strip()
    if not name:
        base = f"{_name(src)} 사본"
        name, n = base, 2
        while name.lower() in taken:
            name, n = f"{base} {n}", n + 1
    skills = [r["skill_name"] for r in repo.list_agent_skills(tenant_id, agent_id)]
    payload = {"name": name, "goal": src.get("goal") or "", "role": src.get("role") or "", "persona": src.get("persona") or "",
               "model": src.get("model") or "", "tools": csv_list(src.get("tools")), "skills": skills,
               "work_rules": src.get("work_rules") or ""}             # G9: 사본도 원본과 같은 업무 규칙 아래에서 돈다
    if not payload["goal"].strip():
        payload["goal"] = f"{_name(src)}의 사본"
    return create_agent(repo, tenant_id, payload, by=by)


def running_rows(repo, tenant_id: str, agent_ids: list[str]) -> list[dict]:
    """지금 워커(또는 내장 경로)가 실행 중인 작업 — 이것이 있으면 지우기를 거절한다(실행 중에 프로필이 사라지지 않게)."""
    out = []
    for aid in agent_ids:
        out += [w for w in repo.list_workitems(status="IN_PROGRESS", user_id=aid, tenant_id=tenant_id, limit=None)
                if w.get("draft_status") == "STARTED"]
    return out


def _default_endpoint(rt, row):
    """작업 행 단계의 정의상 기본 담당(역할 endpoint)과 그 이름. 정의 · 역할을 못 읽으면 (None, None)."""
    try:
        defn = rt.definition_for_workitem(row)
        binding = defn.role_binding((defn.activities.get(row["activity_id"]) or {}).get("role"))
    except (LookupError, ValueError):
        binding = None
    return (binding or {}).get("endpoint"), (binding or {}).get("name")


def return_open_rows(rt, agent_ids: list[str], reason: str, by: str) -> list[dict]:
    """열려 있지만 아직 집히지 않은 단계(IN_PROGRESS, 실행 전)를 정의의 역할 담당으로 되돌린다 — 지워진 에이전트 id 로 남아
    프로필 없이 실행되는 조용한 대체를 막는다. 되돌린 기록은 task_assignments(kind=agent_map).
    기본 담당을 찾을 수 없는 열린 단계가 하나라도 있으면 아무것도 옮기지 않고 409 로 거절한다(지운 뒤 그 단계가 주인 없이 남지 않게)."""
    orphans = [w for aid in agent_ids
               for w in rt.repo.list_workitems(status="IN_PROGRESS", user_id=aid, tenant_id=rt.tenant_id, limit=None)
               if w.get("draft_status") != "STARTED" and not _default_endpoint(rt, w)[0]]
    if orphans:
        names = ", ".join(sorted({str(w.get("activity_name") or w.get("activity_id")) for w in orphans}))
        raise AuthoringError(f"넘겨받을 기본 담당이 없는 단계가 {len(orphans)}건 열려 있습니다({names}). 그 처리 건을 끝내거나 닫은 뒤 다시 하세요. "
                             "아무것도 바꾸지 않았습니다", 409)
    moved = []
    for aid in agent_ids:
        for w in rt.repo.list_workitems(status="IN_PROGRESS", user_id=aid, tenant_id=rt.tenant_id, limit=None):
            if w.get("draft_status") == "STARTED":
                continue
            with rt._transition(w["proc_inst_id"]):
                row = rt.repo.get_workitem(w["id"])
                if not row or row.get("user_id") != aid or row.get("status") != "IN_PROGRESS" or row.get("draft_status") == "STARTED":
                    continue
                endpoint, label = _default_endpoint(rt, row)
                if not endpoint:                 # 앞에서 모두 확인했다 — 그 사이 정의가 바뀌었으면 여기서 멈춘다(반만 옮긴 채 지우지 않게)
                    raise AuthoringError(f"「{row.get('activity_name') or row['activity_id']}」 단계를 넘겨받을 기본 담당이 없어 멈췄습니다", 409)
                row["user_id"], row["username"] = endpoint, label or row.get("username")
                row["assignees"] = list(row.get("assignees") or []) + [{"endpoint": endpoint, "kind": "agent", "via": aid, "resolution": "agent-map-removed"}]
                rt.repo.update_workitem(row)
                rt.repo.insert_assignment({"tenant_id": rt.tenant_id, "proc_inst_id": row["proc_inst_id"], "todo_id": row["id"], "from_user_id": aid,
                                           "to_user_id": endpoint, "kind": KIND_MAP, "by_user": by, "reason": reason})
                moved.append({"todo_id": row["id"], "proc_inst_id": row["proc_inst_id"], "activity_id": row["activity_id"], "to": endpoint})
    return moved


def flow_steps_of_agents(rt, agent_ids) -> dict[str, list[dict]]:
    """에이전트 id → 그 에이전트가 맡는 흐름 단계 [{definition_name, version, activity_name, running}]. 보는 판본은 앞으로 실제로 도는 것이다: 다음 처리 건이
    쓰는 판본(flow_deploy.next_versions)과 진행 중인 처리 건이 붙들고 있는 판본(running = 그 처리 건 수). 단계별 담당으로 배정한 것은 세지 않는다 —
    에이전트를 지우면 배정도 지워지고 그 단계는 기본 담당으로 돌아간다."""
    from .flow_deploy import next_versions
    ids = set(agent_ids)
    running: dict[tuple, int] = {}
    for inst in rt.repo.list_instances(status="RUNNING", limit=None, tenant_id=rt.tenant_id) if ids else []:
        key = (inst.get("proc_def_id"), str(inst.get("proc_def_version")))
        running[key] = running.get(key, 0) + 1
    following = {(d, str(r["prod_version"])) for d, r in next_versions(rt.repo, rt.tenant_id).items()} if ids else set()
    out: dict[str, list[dict]] = {}
    for r in rt.repo.list_definitions(rt.tenant_id) if ids else []:
        key = (r["id"], str(r["prod_version"]))
        if key not in following and key not in running:
            continue
        raw = r.get("definition") or {}
        for step in agent_steps_of(r["id"], raw):
            for aid in ids.intersection(step["default_agents"]):
                out.setdefault(aid, []).append({"definition_name": r.get("name") or raw.get("processDefinitionName") or r["id"], "version": key[1],
                                                "activity_name": step["name"], "running": running.get(key, 0)})
    return out


def _steps_said(steps: list[dict]) -> str:
    """「내 교대 인수인계」 판본 2의 「인계안 작성」 — 같은 흐름 · 판본은 묶어서."""
    grouped: dict[tuple, list[str]] = {}
    for s in steps:
        names = grouped.setdefault((s["definition_name"], s["version"], s["running"]), [])
        if s["activity_name"] not in names:
            names.append(s["activity_name"])
    return ", ".join(f"「{flow}」 판본 {version}의 " + " · ".join(f"「{n}」" for n in names) + (f"(진행 중인 처리 건 {live}건)" if live else "")
                     for (flow, version, live), names in grouped.items())


def missing_agents(rt, raw: dict) -> list[str]:
    """이 정의의 AI 단계를 맡기로 한 에이전트 가운데 이제 없는 것이 있는 단계의 이름 — 배포하기 전에 본다(등록한 뒤 지운 에이전트)."""
    known = {u["id"] for u in rt.repo.list_users(None, rt.tenant_id)}
    return [s["name"] for s in agent_steps_of(str(raw.get("processDefinitionId")), raw) if not set(s["default_agents"]) & known]


def delete_agent(rt, agent_id: str, *, by: str) -> dict:
    """by: 지운 사람 — 열린 단계를 기본 담당으로 돌린 기록(task_assignments.by_user)에 남는다. HTTP 는 inbox.actor_or_400 으로 받는다.
    흐름이 이 에이전트에게 맡긴 단계가 있으면 지우지 않는다 — 전에는 그대로 지워져, 다음에 그 흐름을 돌리면 목표도 스킬도 없는 AI 가 말없이 일했다."""
    repo, tenant_id = rt.repo, rt.tenant_id
    row = get_agent(repo, tenant_id, agent_id)
    _protect(row, "지울")
    busy = running_rows(repo, tenant_id, [agent_id])
    if busy:
        raise AuthoringError(f"「{_name(row)}」{particle(_name(row), '이')} 지금 하고 있는 작업이 {len(busy)}건 있습니다. 끝난 뒤 다시 지우세요", 409)
    used = flow_steps_of_agents(rt, [agent_id]).get(agent_id)
    if used:
        raise AuthoringError(f"「{_name(row)}」{particle(_name(row), '을')} 쓰는 흐름이 있어 지우지 않았습니다: {_steps_said(used)}. 그 단계의 AI 에이전트를 바꿔 새 판본을 "
                             "등록 · 배포하거나 흐름을 지운 뒤 다시 하세요", 409)
    moved = return_open_rows(rt, [agent_id], f"「{_name(row)}」 에이전트를 지워 기본 담당으로 돌림", by)
    maps = [m for m in repo.list_agent_map(tenant_id) if m["agent_id"] == agent_id]
    repo.remove_agent(tenant_id, agent_id)
    from .student_cases import Store
    Store(repo, tenant_id).remove('agents', agent_id)
    log.info("agent deleted %s by %s", agent_id, by)
    return {"deleted": agent_id, "name": _name(row), "returned_tasks": moved,
            "removed_assignments": [{"definition_id": m["proc_def_id"], "activity_id": m["activity_id"]} for m in maps]}


# ---------------------------------------------------------------- 스킬
def skill_fields(name: str, body: dict) -> dict:
    content = str(body.get("content") or "")
    if len(content) > LIMITS["content"]:
        raise AuthoringError(f"스킬 본문은 {LIMITS['content']:,}자까지 적습니다(지금 {len(content):,}자)")
    meta, text = split_frontmatter(content)
    if not text.strip():
        raise AuthoringError("스킬 본문이 비어 있습니다. 에이전트가 따를 절차를 적으세요")
    if meta.get("name") and meta["name"] != name:
        raise AuthoringError(f"본문 맨 위의 name({meta['name']})이 스킬 이름({name})과 다릅니다. 같게 맞추세요")
    description = _text(body, "description", "설명") or meta.get("description") or ""
    if not description:
        heading = next((ln.lstrip("#").strip() for ln in text.splitlines() if ln.startswith("#")), "")
        description = heading
    if not description.strip():
        raise AuthoringError("설명을 적으세요. 에이전트는 이 설명을 보고 언제 이 스킬을 쓸지 정합니다")
    return {"description": description[:LIMITS["description"]], "content": content}


def create_skill(repo, tenant_id: str, body: dict, *, by: str | None = None) -> dict:
    name = str(body.get("skill_name") or "").strip()
    if not name:
        raise AuthoringError("스킬 이름을 적으세요(예: fan-vibration-check)")
    if not SKILL_NAME_RE.match(name):
        raise AuthoringError(f"스킬 이름 「{name[:70]}」{particle(name[:70], '은')} 쓸 수 없습니다. 영문 소문자 · 숫자 · 하이픈(-)으로 64자까지 적으세요")
    if repo.get_skill(tenant_id, name) is not None:
        raise AuthoringError(f"「{name}」 스킬이 이미 있습니다. 다른 이름을 적으세요", 409)
    f = skill_fields(name, body)
    repo.write_skill({"tenant_id": tenant_id, "skill_name": name, **f, "owner_id": by, "origin": USER}, create=True)
    return repo.get_skill(tenant_id, name)


def update_skill(repo, tenant_id: str, name: str, body: dict, *, by: str | None = None) -> dict:
    row = repo.get_skill(tenant_id, name)
    if row is None:
        raise AuthoringError(f"「{name}」 스킬이 없습니다. 지워졌을 수 있으니 목록을 새로 고치세요", 404)
    if origin_of(row) != USER:
        raise AuthoringError(f"「{name}」{particle(name, '은')} 기본 제공 스킬이라 고칠 수 없습니다. 새 이름으로 스킬을 만들어 쓰세요", 403)
    f = skill_fields(name, body)
    repo.write_skill({**row, **f}, create=False)
    return repo.get_skill(tenant_id, name)


def delete_skill(repo, tenant_id: str, name: str, *, by: str | None = None) -> dict:
    row = repo.get_skill(tenant_id, name)
    if row is None:
        raise AuthoringError(f"「{name}」 스킬이 없습니다. 지워졌을 수 있으니 목록을 새로 고치세요", 404)
    if origin_of(row) != USER:
        raise AuthoringError(f"「{name}」{particle(name, '은')} 기본 제공 스킬이라 지울 수 없습니다", 403)
    attached = [r["user_id"] for r in repo.list_agent_skills(tenant_id) if r["skill_name"] == name]
    repo.remove_skill(tenant_id, name)
    from .student_cases import Store
    Store(repo, tenant_id).remove('skills', name)
    return {"deleted": name, "detached_from": attached}


def attach_skill(repo, tenant_id: str, agent_id: str, skill_name: str) -> dict:
    row = get_agent(repo, tenant_id, agent_id)
    _protect(row, "스킬을 붙일")
    if repo.get_skill(tenant_id, skill_name) is None:
        raise AuthoringError(f"「{skill_name}」 스킬이 없습니다. 지워졌을 수 있으니 목록을 새로 고치세요", 404)
    if any(r["skill_name"] == skill_name for r in repo.list_agent_skills(tenant_id, agent_id)):
        raise AuthoringError(f"「{skill_name}」 스킬은 이미 「{_name(row)}」에 붙어 있습니다", 409)
    repo.link_skill(tenant_id, agent_id, skill_name, True)
    return {"agent_id": agent_id, "skills": [r["skill_name"] for r in repo.list_agent_skills(tenant_id, agent_id)]}


def detach_skill(repo, tenant_id: str, agent_id: str, skill_name: str) -> dict:
    row = get_agent(repo, tenant_id, agent_id)
    _protect(row, "스킬을 뗄")
    if not any(r["skill_name"] == skill_name for r in repo.list_agent_skills(tenant_id, agent_id)):
        raise AuthoringError(f"「{skill_name}」 스킬은 「{_name(row)}」에 붙어 있지 않습니다", 404)
    repo.link_skill(tenant_id, agent_id, skill_name, False)
    return {"agent_id": agent_id, "skills": [r["skill_name"] for r in repo.list_agent_skills(tenant_id, agent_id)]}


# ---------------------------------------------------------------- 단계 → 에이전트
def current_definitions(rt) -> list[dict]:
    """등록된 흐름마다 다음 처리 건이 쓰는 판본 하나(flow_deploy.next_versions), 등록된 것이 없으면 실행 중인 기준 정의. 에이전트 카드 · 단계별 담당 · 도구
    지도 · 구성 파일이 같이 쓴다."""
    from .flow_deploy import next_versions
    rows = next_versions(rt.repo, rt.tenant_id)
    rows.setdefault(rt.defn.id, {"id": rt.defn.id, "name": rt.defn.name, "prod_version": rt.defn.raw.get("version"), "definition": rt.defn.raw})
    return list(rows.values())


def is_agent_activity(a: dict) -> bool:
    """코딩 에이전트 워커가 실행하는 단계(agentMode + cliagents 또는 오케스트레이션 없음) — 배정 · 실행 설정 · 출발본의 한 판정."""
    from . import engine
    if not isinstance(a, dict) or not a.get("id") or not engine.agent_mode_of(a):
        return False
    orch = a.get("orchestration")
    return orch in engine.NO_MODE or orch == engine.AGENT_ORCH


def default_performers(raw: dict, a: dict) -> list[str]:
    """단계의 기본 담당: 단계의 agent 칸(제품 AgentSelectField), 없으면 그 레인 역할의 endpoint."""
    roles = {r.get("name"): r for r in raw.get("roles") or [] if isinstance(r, dict)}
    return csv_list(a.get("agent")) or csv_list((roles.get(a.get("role")) or {}).get("endpoint"))


def agent_steps_of(def_id: str, raw: dict) -> list[dict]:
    """정의 하나에서 에이전트가 맡는 단계."""
    return [{"definition_id": def_id, "activity_id": a["id"], "name": a.get("name") or a["id"], "default_agents": default_performers(raw, a)}
            for a in raw.get("activities") or [] if is_agent_activity(a)]


def agent_activities(rt) -> list[dict]:
    """배정할 수 있는 단계 = 코딩 에이전트 워커가 실행하는 단계 — 다음 처리 건이 쓰는 판본 기준."""
    out = []
    for d in current_definitions(rt):
        raw = d.get("definition") or {}
        for s in agent_steps_of(d["id"], raw):
            out.append({**s, "definition_name": d.get("name") or raw.get("processDefinitionName"), "version": d.get("prod_version")})
    return out


def assignment_board(rt) -> dict:
    repo, tenant_id = rt.repo, rt.tenant_id
    names = {u["id"]: _name(u) for u in repo.list_users(None, tenant_id)}
    maps = {(m["proc_def_id"], m["activity_id"]): m for m in repo.list_agent_map(tenant_id)}
    steps = []
    for s in agent_activities(rt):
        m = maps.pop((s["definition_id"], s["activity_id"]), None)
        steps.append({**s, "default_names": [names.get(a, a) for a in s["default_agents"]],
                      "assigned": {"agent_id": m["agent_id"], "name": names.get(m["agent_id"], m["agent_id"]), "by": m.get("by_user"),
                                   "updated_at": m.get("updated_at")} if m else None})
    from . import inbox
    members = repo.list_role_members(tenant_id)
    roles = [{"id": r["id"], "name": _name(r), "origin": origin_of(r),
              "members": [{"id": m["user_id"], "name": names.get(m["user_id"], m["user_id"]), "origin": origin_of(m)}
                          for m in members if m["role_id"] == r["id"]]} for r in inbox.role_users(repo, tenant_id)]
    return {"steps": steps, "roles": roles, "people": [{"id": u["id"], "name": _name(u)} for u in inbox.person_users(repo, tenant_id)],
            "orphans": [{"definition_id": k[0], "activity_id": k[1], "agent_id": m["agent_id"]} for k, m in maps.items()],
            "agents": [{"id": u["id"], "name": _name(u), "origin": origin_of(u)} for u in sorted(agents_of(repo, tenant_id), key=_name)]}


def set_assignment(rt, definition_id: str, activity_id: str, agent_id: str, *, by: str, course=None) -> dict:
    """course = 수업 경계 판정(course_policy.Policy) — 학생 흐름의 단계는 저장된 답이 있는 에이전트에게만 맡긴다. 실행 때 거절될 배정을 여기서 먼저 말한다."""
    repo, tenant_id = rt.repo, rt.tenant_id
    step = next((s for s in agent_activities(rt) if s["definition_id"] == definition_id and s["activity_id"] == activity_id), None)
    if step is None:
        raise AuthoringError("AI가 맡는 단계가 아닙니다. 목록을 새로 고친 뒤 다시 고르세요", 404)
    row = get_agent(repo, tenant_id, agent_id)
    if (row.get("agent_type") or "agent") != "agent":
        raise AuthoringError(f"「{_name(row)}」{particle(_name(row), '은')} 정해진 일만 하는 시스템이라 AI 단계를 맡을 수 없습니다")
    if agent_id in step["default_agents"]:
        raise AuthoringError(f"「{_name(row)}」{particle(_name(row), '은')} 이 단계의 기본 담당입니다. 기본으로 돌리려면 배정을 지우세요")
    from .course_policy import AccessDenied, student_flow
    if course is not None and student_flow(definition_id):
        from .flow_deploy import alert_patterns
        raw = next(d.get("definition") or {} for d in current_definitions(rt) if d["id"] == definition_id)
        tool = next((a.get("tool") for a in raw.get("activities") or [] if a.get("id") == activity_id), None)
        names = {u["id"]: _name(u) for u in repo.list_users(None, tenant_id)}
        try:
            for pattern in alert_patterns(raw) or [None]:
                course.student_slot(definition_id, tool, agent_id, pattern, names=names)
        except AccessDenied as e:
            raise AuthoringError(str(e), 409) from None
    repo.put_agent_map({"tenant_id": tenant_id, "proc_def_id": definition_id, "activity_id": activity_id, "agent_id": agent_id,
                        "origin": USER, "by_user": by})
    return {"definition_id": definition_id, "activity_id": activity_id, "agent_id": agent_id, "name": _name(row)}


def clear_assignment(rt, definition_id: str, activity_id: str) -> dict:
    if not rt.repo.drop_agent_map(rt.tenant_id, definition_id, activity_id):
        raise AuthoringError("이 단계에는 배정한 에이전트가 없습니다. 목록을 새로 고치세요", 404)
    return {"definition_id": definition_id, "activity_id": activity_id, "agent_id": None}


def apply_agent_map(rt, inst: dict, adv) -> None:
    """흐름이 에이전트 단계에 닿았을 때(IN_PROGRESS) 배정 표를 보고 작업 행 담당을 배정 에이전트로 쓴다(저장 전, 같은 트랜잭션).
    배정이 없으면 아무것도 하지 않는다 — 정의의 역할 담당(new_workitem 이 쓴 user_id)이 그대로 실행한다."""
    from . import engine
    rows = [r for r in adv.reached if r.get("status") == "IN_PROGRESS" and r.get("agent_mode") and r.get("agent_orch") == engine.AGENT_ORCH]
    if not rows:
        return
    for row in rows:
        m = rt.repo.get_agent_map(rt.tenant_id, row.get("proc_def_id"), row["activity_id"])
        if not m or m["agent_id"] == row.get("user_id"):
            continue
        agent = next((u for u in rt.repo.list_users([m["agent_id"]], rt.tenant_id) if u.get("is_agent")), None)
        if agent is None:                     # FK cascade 로 생기지 않지만, 생기면 기본 담당 그대로 두고 남긴다
            log.warning("agent map %s/%s points to a missing agent %s — default performer kept", row.get("proc_def_id"), row["activity_id"], m["agent_id"])
            continue
        before = row.get("user_id")
        row["user_id"], row["username"] = agent["id"], _name(agent)
        row["assignees"] = list(row.get("assignees") or []) + [{"endpoint": agent["id"], "kind": "agent", "via": before, "resolution": "agent-map"}]
        rt.repo.insert_assignment({"tenant_id": rt.tenant_id, "proc_inst_id": row["proc_inst_id"], "todo_id": row["id"], "from_user_id": before,
                                   "to_user_id": agent["id"], "kind": KIND_MAP, "by_user": m.get("by_user"),      # 배정한 사람(set_assignment 가 받는다)
                                   "reason": f"단계별 담당 배정에 따라 「{_name(agent)}」{particle(_name(agent), '이')} 맡음"})
        participants = inst.setdefault("participants", [])
        if agent["id"] not in participants:
            participants.append(agent["id"])


# ---------------------------------------------------------------- G10 역할 만들기 · 지우기
def _role_rows(repo, tenant_id: str) -> list[dict]:
    from . import inbox
    return [u for u in inbox.role_users(repo, tenant_id) if not u.get("is_agent")]


def user_roles(repo, tenant_id: str) -> list[dict]:
    """학생이 만든 역할(origin='user') — 출발본에 담는 것(config_bundle)."""
    return sorted((u for u in _role_rows(repo, tenant_id) if origin_of(u) == USER), key=lambda u: u["id"])


def roles_in_definitions(rt) -> dict[str, list[str]]:
    """흐름 정의(모든 판본)의 roles[].endpoint → 그 역할을 쓰는 정의 이름. 쓰는 역할은 지우지 않는다(작업이 갈 곳을 잃는다)."""
    out: dict[str, list[str]] = {}
    rows = list(rt.repo.list_definitions(rt.tenant_id)) + [{"id": rt.defn.id, "name": rt.defn.name, "definition": rt.defn.raw}]
    for d in rows:
        raw = d.get("definition") or {}
        for r in raw.get("roles") or []:
            ep = str((r or {}).get("endpoint") or "") if isinstance(r, dict) else ""
            for one in csv_list(ep):
                name = d.get("name") or raw.get("processDefinitionName") or d.get("id")
                if one.startswith("role:") and name not in out.setdefault(one, []):
                    out[one].append(name)
    return out


#: 아직 끝나지 않은 작업 — 기다림(TODO) · 진행(IN_PROGRESS) · 제출 뒤 처리 대기(SUBMITTED) · 보류(PENDING). 그 담당 역할을 지우면 작업이 갈 곳을 잃는다
OPEN_STATUSES = ("TODO", "IN_PROGRESS", "SUBMITTED", "PENDING")


def role_open_rows(repo, tenant_id: str, role_id: str) -> list[dict]:
    """이 역할이 담당(user_id — 여러 담당이면 쉼표 목록)인 끝나지 않은 작업."""
    return [w for status in OPEN_STATUSES for w in repo.list_workitems(status=status, tenant_id=tenant_id, limit=None)
            if role_id in csv_list(w.get("user_id") or "")]


def role_fields(body: dict) -> tuple[str, str, str]:
    """저장소를 읽지 않는 역할 칸 검사 → (이름, 키(비면 ''), 종류). 출발본 검증(config_bundle.validate)도 같은 함수를 부른다."""
    name = _text(body, "name", "역할 이름", required=True)
    key = str(body.get("key") or "").strip().lower()
    if key and not ROLE_KEY_RE.match(key):
        raise AuthoringError("역할 구분 이름은 영문 소문자나 숫자로 시작해 소문자 · 숫자 · 하이픈(-)으로 40자까지 적으세요(예: s01-organizer)")
    kind = str(body.get("kind") or "manager").strip()
    if kind not in ROLE_KINDS:
        raise AuthoringError(f"역할 종류를 {' · '.join(ROLE_KINDS)} 가운데서 고르세요")
    return name, key, kind


def create_role(repo, tenant_id: str, body: dict, *, by: str | None = None) -> dict:
    """학생 흐름의 레인(담당자)을 받을 역할을 만든다: users 행 role:<키>, 사람 아님, origin='user'.
    키를 비우면 role:u-<6자리>. 이름은 테넌트 안 역할끼리 겹치면 거절 — 흐름 가져오기가 레인 이름으로 역할을 잇기 때문.
    지식 그래프에는 부른 쪽이 옮긴다(sync_roles — HTTP 경로 · 출발본 불러오기)."""
    name, key, kind = role_fields(body)
    existing = _role_rows(repo, tenant_id)
    taken = {u["id"] for u in repo.list_users(None, tenant_id)}
    if not key:
        key = "u-" + secrets.token_hex(3)
        while "role:" + key in taken:
            key = "u-" + secrets.token_hex(3)
    rid = "role:" + key
    if rid in taken:
        raise AuthoringError(f"구분 이름 「{rid}」{particle(rid, '을')} 쓰는 역할이 이미 있습니다. 다르게 적으세요", 409)
    same = next((u for u in existing if _name(u).strip().casefold() == name.casefold()), None)
    if same is not None:
        raise AuthoringError(f"「{_name(same)}」 역할이 이미 있습니다. 흐름 그림의 레인은 이름으로 역할을 찾으므로 이름이 겹치면 안 됩니다. 다른 이름을 적으세요", 409)
    row = {"id": rid, "username": name, "role": kind, "is_agent": False, "agent_type": None, "tenant_id": tenant_id, "origin": USER}
    repo.write_role(row)
    # 사람은 담당자 한 명이고 모든 역할의 구성원이다(migration 000072) — 새 역할에도 넣어야 그 역할의 사람 단계가 작업함에 뜨고 승인된다
    from . import inbox
    members = [u["id"] for u in inbox.person_users(repo, tenant_id)]
    for user_id in members:
        repo.put_role_member(tenant_id, rid, user_id, USER)
    log.info("role %s (%s) created by %s", rid, name, by)
    return {"id": rid, "name": name, "kind": kind, "origin": USER, "members": members}


def delete_role(rt, role_id: str, *, by: str | None = None) -> dict:
    repo, tenant_id = rt.repo, rt.tenant_id
    row = next((u for u in _role_rows(repo, tenant_id) if u["id"] == role_id), None)
    if row is None:
        raise AuthoringError("이 역할이 없습니다. 지워졌을 수 있으니 목록을 새로 고치세요", 404)
    if origin_of(row) != USER:
        raise AuthoringError(f"「{_name(row)}」{particle(_name(row), '은')} 기본 제공 역할이라 지울 수 없습니다", 403)
    used = roles_in_definitions(rt).get(role_id)
    if used:
        raise AuthoringError(f"{' · '.join(f'「{n}」' for n in used)} 흐름의 단계를 이 역할이 맡고 있어 지우지 않았습니다. 그 흐름을 지운 뒤 다시 하세요", 409)
    try:
        skills = roles_in_knowledge(rt.hooks.query_cypher, [role_id]).get(role_id)
    except Exception as e:  # noqa: BLE001 — 지식이 이 역할을 쓰는지 모르는 채로 지우지 않는다
        raise AuthoringError(f"지식 그래프를 읽지 못해, 이 역할이 승인하는 조치 방법이 있는지 확인하지 못했습니다. 지우지 않았습니다. 까닭: {str(e)[:160]}", 503) from e
    if skills:
        from hydcommon.words import josa
        raise AuthoringError(f"이 역할이 승인하는 조치 방법이 있어 지우지 않았습니다: {', '.join(skills)}. 그 조치 방법의 승인 역할을 바꾸거나 "
                             "그 문서의 등록을 되돌린 뒤 지우세요", 409)
    open_rows = role_open_rows(repo, tenant_id, role_id)
    if open_rows:
        raise AuthoringError(f"이 역할이 끝내지 않은 작업이 {len(open_rows)}건 있습니다. 끝난 뒤 지우세요", 409)
    repo.remove_role(tenant_id, role_id)
    log.info("role %s deleted by %s", role_id, by)
    return {"id": role_id, "deleted": True, "knowledge": sync_roles(rt)}


# ---------------------------------------------------------------- 역할 → 지식 그래프(Role 노드) 투영
#: 그래프 Role.level(승인 권한의 크기 — 판단 카드 승인에서 다른 역할이 대신 승인하려면 등급이 더 높아야 한다)의 기본값. 시드의 역할은 시드가
#: 정한 등급을 그대로 두고, 포털에서 만든 역할 · 시드가 등급을 넣지 않은 역할만 종류에서 정한다
ROLE_LEVEL = {"operator": 1, "manager": 2}
GRAPH_ROLES_Q = "MATCH (r:Role) RETURN r.id AS id, r.name AS name, r.level AS level"
SET_ROLE_Q = ("UNWIND $rows AS x MERGE (r:Role {id: x.id}) SET r.name = x.name, r.level = coalesce(r.level, x.level) "
              "RETURN count(r) AS n")
DROP_ROLE_Q = "UNWIND $ids AS id MATCH (r:Role {id: id}) DETACH DELETE r RETURN count(*) AS n"
ROLE_SKILLS_Q = ("MATCH (k:Skill)-[:APPROVED_BY]->(r:Role) WHERE $ids IS NULL OR r.id IN $ids "
                 "RETURN r.id AS role, coalesce(k.name, k.sopId, k.id) AS skill ORDER BY role, skill")


def project_roles(repo, tenant_id: str, q) -> dict:
    """업무 DB 의 역할을 지식 그래프의 Role 노드로 옮긴다(q = 그래프 질의 함수 q(cypher, **params) → 행 목록). 바뀐 것만 쓴다.
      * DB 에 있고 그래프에 없는 역할 → 만든다(이름, 등급은 종류에서: operator 1 · manager 2).
      * 이름이 다른 역할 → DB 의 이름으로(등급 · 소속 부서는 그래프의 것을 둔다 — 지식 속성).
      * 그래프에만 있는 역할 → 지운다. 조치 방법(Skill)이 승인 역할로 쓰는 것은 지우지 않고 kept 로 알린다 — 역할 지우기(delete_role ·
        reset)가 그 전에 거절하므로 남는 것은 포털 밖에서 DB 행을 지운 경우뿐이다.
    돌려줌 = {created, renamed, removed, kept}(역할 id 목록)."""
    want = {u["id"]: {"id": u["id"], "name": _name(u), "level": ROLE_LEVEL.get(u.get("role"), ROLE_LEVEL["manager"])}
            for u in _role_rows(repo, tenant_id)}
    have = {r["id"]: r for r in q(GRAPH_ROLES_Q)}
    created = [w for rid, w in want.items() if rid not in have]
    renamed = [w for rid, w in want.items() if rid in have and (have[rid].get("name") != w["name"] or have[rid].get("level") is None)]
    gone = sorted(set(have) - set(want))
    used = {r["role"] for r in q(ROLE_SKILLS_Q, ids=gone)} if gone else set()
    removed = [rid for rid in gone if rid not in used]
    if created or renamed:
        q(SET_ROLE_Q, rows=created + renamed)
    if removed:
        q(DROP_ROLE_Q, ids=removed)
    return {"created": sorted(w["id"] for w in created), "renamed": sorted(w["id"] for w in renamed), "removed": removed,
            "kept": sorted(used)}


def roles_in_knowledge(q, role_ids: list[str] | None = None) -> dict[str, list[str]]:
    """역할 id → 그 역할을 승인 역할로 쓰는 조치 방법 이름(지식 그래프의 Skill -APPROVED_BY-> Role). 쓰는 역할은 지우지 않는다."""
    out: dict[str, list[str]] = {}
    for r in q(ROLE_SKILLS_Q, ids=role_ids):
        out.setdefault(r["role"], []).append(r["skill"])
    return out


def sync_roles(rt) -> dict:
    """이 런타임의 그래프 연결로 project_roles 를 한 번 — 역할을 만들고 지운 직후에 부른다(60초 주기 반복을 기다리지 않고 바로 문서 · 조치 방법의
    승인 역할로 고를 수 있게). 그래프에 닿지 못하면 역할 변경은 그대로 두고 그 까닭을 돌려준다 — 주기 반복(main._role_sync_once)이 다시 맞춘다."""
    try:
        return dict(project_roles(rt.repo, rt.tenant_id, rt.hooks.record_cypher), synced=True)
    except Exception as e:  # noqa: BLE001 — 그래프가 꺼져 있어도 DB 의 역할 변경은 유효하다(정본은 DB)
        log.warning("role projection to the knowledge graph failed: %s", e)
        return {"synced": False, "reason": "지식 그래프에는 아직 반영하지 못했습니다. 1분 안에 다시 반영합니다. 그동안 조치 방법의 승인 역할 목록에는 바뀌기 전 역할이 "
                                           f"보입니다. 까닭: {str(e)[:160]}"}


# ---------------------------------------------------------------- 되돌리기
def reset(rt, *, by: str) -> dict:
    """포털에서 만든 것만 지운다: origin=user 에이전트 · 스킬 · 역할(과 그 구성원 행), 단계 배정 전부(배정은 모두 포털에서 만든다). 흐름이 쓰는 역할과
    에이전트(그 에이전트에 붙은 스킬까지)는 남기고 kept_roles · kept_agents 로 말한다 — 흐름을 지우면 다음 되돌리기에서 지워진다.
    기본(seed) 행은 건드리지 않는다. 실행 중인 작업이 학생 에이전트에 있으면 아무것도 지우지 않고 거절한다.
    by: 되돌린 사람 — 열린 단계를 기본 담당으로 돌린 기록에 남는다. HTTP 는 inbox.actor_or_400 으로 받는다."""
    repo, tenant_id = rt.repo, rt.tenant_id
    agents = [u for u in repo.list_users(None, tenant_id) if u.get("is_agent") and origin_of(u) == USER]
    busy = running_rows(repo, tenant_id, [u["id"] for u in agents])
    if busy:
        raise AuthoringError(f"내가 만든 에이전트가 지금 하고 있는 작업이 {len(busy)}건 있습니다. 끝난 뒤 다시 하세요. 아무것도 지우지 않았습니다", 409)
    kept_agents = sorted(flow_steps_of_agents(rt, [u["id"] for u in agents]))      # 흐름이 단계를 맡긴 에이전트는 스킬과 함께 남긴다(역할과 같은 규칙)
    ids = [u["id"] for u in agents if u["id"] not in kept_agents]
    moved = return_open_rows(rt, ids, "기준으로 되돌려 기본 담당으로 돌림", by)
    used = set(roles_in_definitions(rt))                  # G10: 흐름 정의가 쓰는 역할은 남긴다(흐름을 지우면 다음 되돌리기에서 지워진다)
    try:                                                  # 조치 방법(지식)이 승인 역할로 쓰는 역할도 남긴다 — 지우면 그 조치의 승인 역할이 사라진다
        used |= set(roles_in_knowledge(rt.hooks.query_cypher))
    except Exception as e:  # noqa: BLE001 — 지식이 쓰는 역할을 모르는 채로 역할을 지우지 않는다
        raise AuthoringError(f"지식 그래프를 읽지 못해, 조치 방법을 승인하는 역할을 확인하지 못했습니다. 아무것도 지우지 않았습니다. 까닭: {str(e)[:160]}", 503) from e
    kept_roles = [u["id"] for u in _role_rows(repo, tenant_id) if origin_of(u) == USER and u["id"] in used]
    kept_skills = sorted({r["skill_name"] for aid in kept_agents for r in repo.list_agent_skills(tenant_id, aid)})
    counts = repo.reset_user_authoring(tenant_id, keep_roles=kept_roles, keep_agents=kept_agents, keep_skills=kept_skills)
    from .student_cases import Store
    tags = Store(repo, tenant_id)
    for kind, kept in (('agents', kept_agents), ('skills', kept_skills)):
        for t in tags.rows():
            if t['kind'] == kind and t['asset_id'] not in kept:
                tags.remove(kind, t['asset_id'])
    log.info("agents reset by %s: %s", by, counts)
    return {**counts, "kept_roles": kept_roles, "kept_agents": [{"id": u["id"], "name": _name(u)} for u in agents if u["id"] in kept_agents], "returned_tasks": moved, "knowledge": sync_roles(rt)}


# ---------------------------------------------------------------- 저장소 (PostgreSQL)
class PgAuthoring:
    AGENT_COLS = ("username", "role", "goal", "persona", "model", "tools", "work_rules")

    def write_agent(self, row: dict, skills: list[str], *, create: bool) -> None:
        with self._conn() as c, c.transaction():
            if create:
                c.execute("insert into users (id, username, role, is_agent, agent_type, goal, persona, model, tools, work_rules, tenant_id, origin, updated_at) "
                          "values (%s, %s, %s, true, 'agent', %s, %s, %s, %s, %s, %s, %s, now())",
                          (row["id"], row["username"], row.get("role"), row.get("goal"), row.get("persona"), row.get("model"), row.get("tools"),
                           row.get("work_rules"), row.get("tenant_id") or "hyd", row.get("origin") or USER))
            else:
                n = c.execute("update users set username=%s, role=%s, goal=%s, persona=%s, model=%s, tools=%s, work_rules=%s, updated_at=now() "
                              "where id=%s and tenant_id=%s and is_agent and origin='user'",
                              (row["username"], row.get("role"), row.get("goal"), row.get("persona"), row.get("model"), row.get("tools"),
                               row.get("work_rules"), row["id"], row.get("tenant_id") or "hyd")).rowcount
                if n != 1:
                    raise AuthoringError("그사이 지워졌거나 기본 제공 에이전트라 고치지 않았습니다", 409)
            c.execute("delete from agent_skills where user_id=%s and tenant_id=%s", (row["id"], row.get("tenant_id") or "hyd"))
            for s in skills:
                c.execute("insert into agent_skills (user_id, tenant_id, skill_name) values (%s, %s, %s)", (row["id"], row.get("tenant_id") or "hyd", s))

    def remove_agent(self, tenant_id: str, agent_id: str) -> None:
        with self._conn() as c:      # agent_skills · activity_agent_map 은 FK on delete cascade
            if c.execute("delete from users where id=%s and tenant_id=%s and is_agent and origin='user'", (agent_id, tenant_id)).rowcount != 1:
                raise AuthoringError("그사이 지워졌거나 기본 제공 에이전트라 지우지 않았습니다", 409)

    def write_skill(self, row: dict, *, create: bool) -> None:
        with self._conn() as c:
            if create:
                c.execute("insert into tenant_skills (tenant_id, skill_name, description, content, owner_id, origin) values (%s, %s, %s, %s, %s, %s)",
                          (row["tenant_id"], row["skill_name"], row["description"], row["content"], row.get("owner_id"), row.get("origin") or USER))
            elif c.execute("update tenant_skills set description=%s, content=%s, updated_at=now() where tenant_id=%s and skill_name=%s and origin='user'",
                           (row["description"], row["content"], row["tenant_id"], row["skill_name"])).rowcount != 1:
                raise AuthoringError("그사이 지워졌거나 기본 제공 스킬이라 고치지 않았습니다", 409)

    def remove_skill(self, tenant_id: str, name: str) -> None:
        with self._conn() as c:      # agent_skills 는 FK on delete cascade
            if c.execute("delete from tenant_skills where tenant_id=%s and skill_name=%s and origin='user'", (tenant_id, name)).rowcount != 1:
                raise AuthoringError("그사이 지워졌거나 기본 제공 스킬이라 지우지 않았습니다", 409)

    def link_skill(self, tenant_id: str, agent_id: str, name: str, on: bool) -> None:
        with self._conn() as c:
            if on:
                c.execute("insert into agent_skills (user_id, tenant_id, skill_name) values (%s, %s, %s) on conflict do nothing", (agent_id, tenant_id, name))
            else:
                c.execute("delete from agent_skills where user_id=%s and tenant_id=%s and skill_name=%s", (agent_id, tenant_id, name))

    def list_agent_map(self, tenant_id: str) -> list[dict]:
        with self._conn() as c:
            return [self._row(r) for r in c.execute("select * from activity_agent_map where tenant_id=%s order by proc_def_id, activity_id",
                                                    (tenant_id,)).fetchall()]

    def get_agent_map(self, tenant_id: str, proc_def_id: str | None, activity_id: str) -> dict | None:
        with self._conn() as c:
            return self._row(c.execute("select * from activity_agent_map where tenant_id=%s and proc_def_id=%s and activity_id=%s",
                                       (tenant_id, proc_def_id, activity_id)).fetchone())

    def put_agent_map(self, row: dict) -> None:
        with self._conn() as c:
            c.execute("insert into activity_agent_map (tenant_id, proc_def_id, activity_id, agent_id, origin, by_user) values (%s, %s, %s, %s, %s, %s) "
                      "on conflict (tenant_id, proc_def_id, activity_id) do update set agent_id=excluded.agent_id, origin=excluded.origin, "
                      "by_user=excluded.by_user, updated_at=now()",
                      (row["tenant_id"], row["proc_def_id"], row["activity_id"], row["agent_id"], row.get("origin") or USER, row.get("by_user")))

    def drop_agent_map(self, tenant_id: str, proc_def_id: str, activity_id: str) -> bool:
        with self._conn() as c:
            return c.execute("delete from activity_agent_map where tenant_id=%s and proc_def_id=%s and activity_id=%s",
                             (tenant_id, proc_def_id, activity_id)).rowcount == 1

    def put_role_member(self, tenant_id: str, role_id: str, user_id: str, origin: str) -> None:
        with self._conn() as c:
            c.execute("insert into role_members (tenant_id, role_id, user_id, origin) values (%s, %s, %s, %s) on conflict do nothing",
                      (tenant_id, role_id, user_id, origin))

    def write_role(self, row: dict) -> None:
        with self._conn() as c:
            n = c.execute("insert into users (id, username, role, is_agent, agent_type, tenant_id, origin, updated_at) "
                          "values (%s, %s, %s, false, null, %s, 'user', now()) on conflict (id) do nothing",
                          (row["id"], row["username"], row.get("role"), row.get("tenant_id") or "hyd")).rowcount
        if n != 1:
            raise AuthoringError(f"구분 이름 「{row['id']}」{particle(row['id'], '을')} 쓰는 역할이 이미 있습니다. 다르게 적으세요", 409)

    def remove_role(self, tenant_id: str, role_id: str) -> None:
        with self._conn() as c:      # role_members 는 FK on delete cascade
            if c.execute("delete from users where id=%s and tenant_id=%s and not is_agent and id like 'role:%%' and origin='user'",
                         (role_id, tenant_id)).rowcount != 1:
                raise AuthoringError("그사이 지워졌거나 기본 제공 역할이라 지우지 않았습니다", 409)

    def reset_user_authoring(self, tenant_id: str, keep_roles: list[str] | tuple = (), keep_agents: list[str] | tuple = (),
                             keep_skills: list[str] | tuple = ()) -> dict:
        agents_kept, skills_kept = list(keep_agents), list(keep_skills)
        with self._conn() as c, c.transaction():
            maps = c.execute("delete from activity_agent_map where tenant_id=%s", (tenant_id,)).rowcount
            attachments = c.execute("""delete from agent_skills a where a.tenant_id=%s and not (a.user_id = any(%s::text[])) and (
                    exists (select 1 from users u where u.id=a.user_id and u.origin='user')
                    or exists (select 1 from tenant_skills s where s.tenant_id=a.tenant_id and s.skill_name=a.skill_name and s.origin='user'
                               and not (s.skill_name = any(%s::text[]))))""", (tenant_id, agents_kept, skills_kept)).rowcount
            agents = c.execute("delete from users where tenant_id=%s and is_agent and origin='user' and not (id = any(%s::text[]))", (tenant_id, agents_kept)).rowcount
            skills = c.execute("delete from tenant_skills where tenant_id=%s and origin='user' and not (skill_name = any(%s::text[]))", (tenant_id, skills_kept)).rowcount
            # 남기는 역할의 구성원(담당자)은 남긴다 — 역할만 남고 맡을 사람이 없어지지 않게. 지운 구성원 수는 돌려주지 않는다: 구성원은 늘 담당자
            # 한 명이라 지운 역할 수와 같고, 화면 · 되돌리기 요약 어디도 읽지 않았다
            c.execute("delete from role_members where tenant_id=%s and origin='user' and not (role_id = any(%s))", (tenant_id, list(keep_roles)))
            roles = c.execute("delete from users where tenant_id=%s and not is_agent and id like 'role:%%' and origin='user' and not (id = any(%s))",
                              (tenant_id, list(keep_roles))).rowcount
        return {"agents": agents, "skills": skills, "attachments": attachments, "assignments": maps, "roles": roles}
