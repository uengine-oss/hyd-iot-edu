"""B1 HTTP routes: 에이전트 · 스킬 · 역할 만들기 · 고치기 · 지우기 · 붙이기, 단계 → 에이전트 배정, 되돌리기. 로직은 agent_authoring.py.

    GET    /api/agent-authoring/options                  폼 선택지: 등록된 도구 서버와 붙일 수 있는지(mcp_registry.selectable) · 스킬 · 수업 모델
    POST   /api/agents                                   새 에이전트 {name, role, goal, persona, model, tools[], skills[]} → origin=user
    PUT    /api/agents/{id}                              고치기(내가 만든 것만 — 기본은 403 + 사유). 모든 칸을 보낸다(빠진 칸은 422)
    DELETE /api/agents/{id}?by=                          지우기(내가 만든 것만; 실행 중이거나 흐름이 단계를 맡겼으면 409, 열린 단계는 기본 담당으로 되돌림)
    POST   /api/agents/{id}/clone                        복제해서 고치기 {name?} — 기본 에이전트도 됨(사본은 origin=user)
    POST   /api/agents/{id}/skills                       {skill_name} 붙이기  ·  DELETE /api/agents/{id}/skills/{name} 떼기
    POST   /api/skills                                   새 스킬 {skill_name, description, content(SKILL.md)} — 빈 본문 · 이름 중복은 거절
    PUT    /api/skills/{name} · DELETE /api/skills/{name}  내가 만든 스킬만
    GET    /api/agent-assignments                        단계 → 담당 에이전트(기본 · 배정) 표
    PUT    /api/agent-assignments                        {definition_id, activity_id, agent_id, by}
    DELETE /api/agent-assignments/{definition_id}/{activity_id}   배정 지우기 → 다음에 열리는 단계부터 기본 담당
    POST   /api/roles                                    {name, key?, kind?} 역할 만들기(G10 — 이 PC의 담당자가 구성원이 된다) ·
                                                         DELETE /api/roles/{role_id} (만든 것 · 흐름이 안 쓰는 것만)
    POST   /api/agents/reset                             {by} 기준으로 되돌리기: 내가 만든 에이전트 · 스킬 · 역할 · 배정만 지움

지우기 · 되돌리기 · 배정은 「누가」(by — 이 PC의 담당자)를 받는다: 열린 단계의 담당이 바뀐 기록에 남는다. 비면 이름을 지어 넣지 않고 400.
거절은 모두 사람이 읽을 사유(detail)와 함께: 403 기본 보호 · 404 없음 · 409 중복/실행 중 · 422 입력 · 503 처리 흐름 서비스가 켜지는 중(instances.NOT_READY).
"""
from __future__ import annotations

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from . import agent_authoring as A
from . import work_rules
from .agents_store import skill_title
from .inbox import actor_or_400
from .instance_mode import _in_executor, _rt


class AgentReq(BaseModel):
    name: str = ""
    role: str = ""
    goal: str = ""
    persona: str = ""
    model: str = ""
    tools: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    work_rules: str | None = None
    by: str | None = None


class CloneReq(BaseModel):
    name: str = ""
    by: str | None = None


class SkillReq(BaseModel):
    skill_name: str = ""
    description: str = ""
    content: str = ""
    by: str | None = None


class AttachReq(BaseModel):
    skill_name: str = Field(min_length=1, max_length=64)


class MapReq(BaseModel):
    definition_id: str = Field(min_length=1, max_length=200)
    activity_id: str = Field(min_length=1, max_length=200)
    agent_id: str = Field(min_length=1, max_length=200)
    by: str | None = None


class RoleReq(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    key: str | None = Field(default=None, max_length=40)
    kind: str | None = Field(default=None, max_length=20)
    by: str | None = None


class ResetReq(BaseModel):
    by: str | None = None


async def _call(fn, *args, **kwargs):
    try:
        return await _in_executor(lambda: fn(*args, **kwargs))
    except A.AuthoringError as e:
        raise HTTPException(e.status, e.message)


def mount(app: FastAPI) -> None:
    @app.get("/api/agent-authoring/options")
    async def options():
        rt = _rt()

        def work():
            from .course_policy import COURSE_MODEL
            servers = A.server_options(rt.repo, rt.tenant_id)
            models = [COURSE_MODEL]                  # 수업 모델 하나(course_policy) — 다른 모델은 저장 때 거절된다
            return {"servers": servers,
                    "skills": [{"skill_name": s["skill_name"], "title": skill_title(s),
                                "description": s.get("description") or "", "origin": A.origin_of(s)}
                               for s in rt.repo.list_skills(rt.tenant_id)],
                    "models": models,
                    "work_rules": [work_rules.rule_card(key) for key in sorted(work_rules.RULES)]}
        return await _in_executor(work)

    @app.post("/api/agents/reset")
    async def reset(req: ResetReq | None = None):
        rt = _rt()
        return await _call(A.reset, rt, by=actor_or_400(req.by if req else None))

    @app.post("/api/agents", status_code=201)
    async def create_agent(req: AgentReq):
        rt = _rt()
        return await _call(A.create_agent, rt.repo, rt.tenant_id, req.model_dump(exclude_unset=True), by=req.by)

    @app.put("/api/agents/{agent_id}")
    async def update_agent(agent_id: str, req: AgentReq):
        rt = _rt()
        return await _call(A.update_agent, rt.repo, rt.tenant_id, agent_id, req.model_dump(exclude_unset=True), by=req.by)

    @app.delete("/api/agents/{agent_id}")
    async def delete_agent(agent_id: str, by: str | None = None):
        rt = _rt()
        return await _call(A.delete_agent, rt, agent_id, by=actor_or_400(by))

    @app.post("/api/agents/{agent_id}/clone", status_code=201)
    async def clone_agent(agent_id: str, req: CloneReq | None = None):
        rt = _rt()
        body = req.model_dump() if req else {}
        return await _call(A.clone_agent, rt.repo, rt.tenant_id, agent_id, body, by=body.get("by"))

    @app.post("/api/agents/{agent_id}/skills")
    async def attach_skill(agent_id: str, req: AttachReq):
        rt = _rt()
        return await _call(A.attach_skill, rt.repo, rt.tenant_id, agent_id, req.skill_name)

    @app.delete("/api/agents/{agent_id}/skills/{skill_name}")
    async def detach_skill(agent_id: str, skill_name: str):
        rt = _rt()
        return await _call(A.detach_skill, rt.repo, rt.tenant_id, agent_id, skill_name)

    @app.post("/api/skills", status_code=201)
    async def create_skill(req: SkillReq):
        rt = _rt()
        return await _call(A.create_skill, rt.repo, rt.tenant_id, req.model_dump(), by=req.by)

    @app.put("/api/skills/{name}")
    async def update_skill(name: str, req: SkillReq):
        rt = _rt()
        return await _call(A.update_skill, rt.repo, rt.tenant_id, name, req.model_dump(), by=req.by)

    @app.delete("/api/skills/{name}")
    async def delete_skill(name: str):
        rt = _rt()
        return await _call(A.delete_skill, rt.repo, rt.tenant_id, name)

    @app.get("/api/agent-assignments")
    async def assignments():
        rt = _rt()
        return await _call(A.assignment_board, rt)

    @app.put("/api/agent-assignments")
    async def set_assignment(req: MapReq):
        rt = _rt()
        return await _call(A.set_assignment, rt, req.definition_id, req.activity_id, req.agent_id, by=actor_or_400(req.by),
                           course=getattr(app.state, "course", None))

    @app.delete("/api/agent-assignments/{definition_id}/{activity_id}")
    async def clear_assignment(definition_id: str, activity_id: str):
        rt = _rt()
        return await _call(A.clear_assignment, rt, definition_id, activity_id)

    @app.post("/api/roles", status_code=201)
    async def create_role(req: RoleReq):
        """G10: 학생 흐름의 레인을 받을 역할 만들기 — users role:<키>(origin user). 흐름 가져오기 역할 목록에 바로 보인다."""
        rt = _rt()

        def work():
            out = A.create_role(rt.repo, rt.tenant_id, req.model_dump(), by=req.by)
            return dict(out, knowledge=A.sync_roles(rt))       # 지식 그래프의 Role 로 바로 옮긴다 — 문서 · 조치 방법의 승인 역할로 곧 고를 수 있게
        return await _call(work)

    @app.delete("/api/roles/{role_id}")
    async def delete_role(role_id: str, by: str | None = None):
        rt = _rt()
        return await _call(A.delete_role, rt, role_id, by=by)

