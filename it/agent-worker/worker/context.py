"""What the work item row does not carry: the form (output contract), the people and agents, the tenant's MCP servers.

The product's ProcessGPTRequestContext.prepare_context (processgpt_agent_sdk/processgpt_agent_framework.py) gathers the
same bundle: form_def by the row's tool, users split into agents/users, tenants.mcp, feedback. (그 묶음의 form html · 알림 메일 ·
참고 자료 칸은 프롬프트 · 열쇠 어디서도 읽지 않아 지웠다 — 검진 G1-23.)
"""
from __future__ import annotations

from hydcommon.words import particle
import logging
from dataclasses import dataclass, field
from typing import Any
from hydcommon.process_contracts import pinned_form
from procsvc import mcp_secrets
from procsvc.agents_store import activity_capabilities as _activity_capabilities

from . import bridge
from .course_access import Stop
from .outcome import FREEFORM_KEY

log = logging.getLogger("worker.context")

FREEFORM_FIELDS = [{"key": FREEFORM_KEY, "type": "textarea", "text": "자유형식 입력"}]


class AgentGone(Stop):
    """이 단계를 맡기로 한 에이전트가 사용자 표에 없다. 프로필 없이 돌리면 목표도 스킬도 없이, 고른 도구 서버도 무시한 채 끝나 아무도 모른다."""
    title = '맡은 AI 에이전트 없음'


@dataclass
class Context:
    row: dict
    form_id: str
    form_fields: list[dict]
    agents: list[dict] = field(default_factory=list)
    users: list[dict] = field(default_factory=list)
    tenant_mcp: dict | None = None
    feedback: str = ""                 # the product summarises long feedback with an LLM; here the text is passed as is
    human_answer: str = ""             # a person's answer to the agent's question (HITL resume)
    definition: dict | None = None     # proc_def.definition — the designer's agentConfig/skills per activity live here
    profile: dict | None = None        # U2: the agent this item is assigned to (users row) — its settings: agents_store.agent_settings
    form_contract: str | None = None
    course: dict | None = None          # 서버의 수업 경계 판정 {'slot', 'phase', 'agent'} — Runner.handle 이 실행 직전에 채운다

    @property
    def extras(self) -> dict[str, Any]:
        return {"id": self.row.get("id"), "proc_inst_id": self.row.get("root_proc_inst_id") or self.row.get("proc_inst_id"),
                "activity_name": self.row.get("activity_name"), "agents": self.agents, "users": self.users, "tenant_mcp": bridge.without_secrets(self.tenant_mcp),
                "form_fields": self.form_fields, "form_id": self.form_id, "form_contract": self.form_contract,
                "summarized_feedback": self.feedback, "process_scope": process_scope(self.row)}


def process_scope(row):
    return {'tenant': row.get('tenant_id'), 'instance': row.get('proc_inst_id'), 'workitem': row.get('id'),
            'generation': int(row.get('generation') or 0), 'version': row.get('version'), 'consumer': row.get('consumer')}


def prepare(repo, row: dict, tenant_id: str) -> Context:
    """Read the bundle for one claimed row. Version-owned forms are authoritative; pre-contract definitions use the legacy form table."""
    if row.get('tenant_id',tenant_id) != tenant_id:
        raise ValueError('다른 테넌트의 작업입니다')
    definition = None
    form = None
    tool = row.get('tool') or ''
    if row.get('proc_def_id'):
        if not row.get('version'):
            raise LookupError('작업의 고정 정의 버전이 없습니다')
        definition = (repo.get_proc_def(row['proc_def_id'],tenant_id,version=row['version']) or {}).get('definition')
        if not definition:
            raise LookupError('작업의 고정 정의를 찾을 수 없습니다')
        activity = next((a for a in definition.get('activities',[]) if a['id']==row['activity_id']),None)
        if activity is None:
            raise ValueError('정의에 없는 작업입니다')
        tool = activity.get('tool') or tool
        form = pinned_form(definition,tool)
    form_id = tool.split(':',1)[1] if tool.startswith('formHandler:') else tool
    if form is None and form_id:
        form = repo.get_form(form_id,tenant_id)
    fields = (form or {}).get('fields_json')
    if fields is None:
        # 폼을 이름으로 가리켰는데 그 폼이 정의에도 폼 표에도 없으면 자유형식으로 돌리지 않는다 — 결과 계약 없이 AI 가 아무 글이나 내고 「성공」한다.
        # 폼을 가리키지 않은 작업(도구 없음)만 자유형식 한 칸이다(2026-11-14).
        if tool.startswith('formHandler:'):
            raise LookupError(f'작업이 가리키는 결과 폼 {form_id}{particle(form_id, "을")} 찾을 수 없습니다 — 흐름 정의의 폼 이름을 확인하세요')
        fields = FREEFORM_FIELDS
    user_ids = [u.strip() for u in (row.get("user_id") or "").split(",") if u.strip()]
    people = repo.list_users(user_ids, tenant_id) if user_ids else []
    agents = [u for u in people if u.get("is_agent")]
    users = [u for u in people if not u.get("is_agent")]
    gone = [i for i in user_ids if i.startswith("agent:") and i not in {u.get("id") for u in people}]
    if gone:
        raise AgentGone("이 단계를 맡은 AI 에이전트가 지워졌습니다. 이 처리 건을 닫고, 흐름의 단계 설정에서 AI 에이전트를 다시 골라 새 판본을 등록 · 배포한 뒤 "
                        "새로 시작하세요", raw=", ".join(gone))
    tenant = repo.get_tenant(tenant_id) or {}
    tenant_mcp = with_secrets(repo, tenant_id, tenant.get("mcp"))
    feedback = row.get("feedback") or {}
    if isinstance(feedback, str):
        feedback = {"text": feedback}
    return Context(row=row, form_id=form_id or "freeform", form_fields=fields, agents=agents, users=users,
                   tenant_mcp=tenant_mcp, feedback=str(feedback.get("text") or "") if feedback else "", human_answer=str(feedback.get("human_answer") or "") if feedback else "",
                   definition=definition, profile=agent_profile(agents), form_contract=(form or {}).get('contract'))


def with_secrets(repo, tenant_id: str, tenant_mcp: dict | None) -> dict | None:
    """G2: the values of the `${SECRET:KEY}` placeholders the tenant's servers name — the secret table is their one source
    (procsvc/mcp_secrets.load). Only bridge.install writes them. A lookup failure does not fail the claim (the other servers still
    run): no value is filled, and the failure travels with the config so the gate's drop reason — reported on the case by the
    runner — says the table could not be read, not just that a value is missing."""
    servers = tenant_mcp.get("mcpServers") if isinstance(tenant_mcp, dict) else None
    if not isinstance(servers, dict) or not any(mcp_secrets.references(s) for s in servers.values()):
        return tenant_mcp
    try:
        values, error = mcp_secrets.load(repo, tenant_id), None
    except Exception as e:  # noqa: BLE001 — a missing table or a DB hiccup must not fail the claim; it is named on the drop reason
        error = getattr(e, "reason", None) or f"{type(e).__name__}: {str(e)[:200]}"
        log.warning("MCP secret lookup failed for tenant %s: %s", tenant_id, error)
        values = {}
    return bridge.attach_secrets(tenant_mcp, values, error=error)


def agent_profile(agents: list[dict]) -> dict | None:
    """The agent this work item is assigned to (row.user_id → users). A system performer (SCADA · process · CMMS) is not a
    profile; among several, the first real agent wins (the product's root agent is agents[0] as well)."""
    for a in agents:
        if (a.get("agent_type") or "agent") == "agent":
            return a
    return None


def activity_capabilities(definition: dict | None, activity_id: str) -> dict:
    """The designer's choices for this activity: agentConfig{cli, model, permission}, skills, tools (shared with the
    process service — procsvc/agents_store.py; the runner looks it up here so a test can replace it)."""
    return _activity_capabilities(definition, activity_id)
