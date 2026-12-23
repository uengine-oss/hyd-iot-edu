"""B6: 구성 내보내기 · 가져오기 = "내 구성 파일", 하나의 "기준으로 되돌리기".

구성 파일을 받으면 포털에서 한 번에 불러와 같은 지점에서 시작한다. 망쳐도 다시 불러오면 된다.
구성 파일에는 **학생이 만든 것만** 담는다(B1~B4 가 origin='user' 등으로 구분한 것). 기준(seed) 것은 담지 않는다.

  GET  /api/config/export   → 파일 하나(JSON): 형식 이름 · 판수 · 만든 시각 · 내용
        mcp_servers   B2 학생 서버(포털 등록 · 포털 밖 추가). 설정에 그대로 적힌 비밀값(비밀 이름의 접속 헤더 값, 주소의 비밀번호 ·
                      비밀 매개변수)은 값 대신 칸 자리표시 ${HYD_SECRET:<칸>} 와 secrets 목록 — 파일에 비밀값이 남지 않는다.
                      비밀 값 표를 가리키는 참조 ${SECRET:이름} 은 비밀이 아니라 그대로 담는다(mcp_check.is_secret_value 한 판정) —
                      불러올 때 이 PC 의 비밀 값 표에 그 이름이 있어야 한다(없으면 검증이 사유와 함께 멈춘다).
        skills        B1 학생 스킬(SKILL.md 본문 그대로)
        agents        B1 학생 에이전트(id · 프로필 · 스킬 이름 · 도구 서버 이름). id 를 그대로 담아 단계 배정이 같은 에이전트를 가리킨다.
        roles         B1 학생이 만든 역할(id · 이름 · 종류). id 를 그대로 담아 흐름의 레인이 같은 역할을 가리킨다. 「역할 ← 사람」은 담지 않는다 —
                      사람은 이 PC의 담당자 한 명이고 모든 역할의 구성원이라, 역할을 만들 때 저절로 구성원이 된다(agent_authoring.create_role).
        flows         B3 가져온 흐름: 판본마다 .bpmn 원본 + 매핑 + 정의 해시, 마지막 초안
        assignments   B1 단계 → 에이전트 배정
        deployments   B4 경보 경로에 올린 흐름(배포 순서대로, 강사가 배포한 수업 흐름은 class_flow: true) · 기준 흐름의 운영 판본이 기준 판본이 아니면 그 판본
  POST /api/config/import   {bundle, secrets?, skip_missing_secrets?, by, request_id?}
        1) 검증(아무것도 바꾸지 않음): 형식 · 판수 · 칸 · 이름 겹침 · 참조(스킬 · 도구 서버 · 에이전트 · 흐름 · 판본) ·
           흐름은 B3 사전 검사를 그대로 돌리고 다시 만든 정의가 파일의 해시와 같은지 · 비밀값 필요 → 422 사유
        2) 진행 중 처리 건 확인(아래 reset 과 같은 조건) → 409, 아무것도 바꾸지 않음
        3) 지금 학생 구성을 안에서만 보관(비밀값 포함, 응답에 싣지 않음) — 저장소 행 그대로(snapshot_rows · mcp_registry.snapshot) →
           되돌리기(B4 · B3 · B1 · B2 — 비밀 값 표 · 질문 기록 · 채점 · 시험 기록은 구성이 아니라 그대로)
        4) 순서대로 적용: MCP → 스킬 → 에이전트 → 역할 → 흐름 등록(B3 경로, 사전 검사 통과해야) → 단계 배정 → 배포
        5) 다시 내보내 파일 내용과 같은지 대조(빈 성공 금지)
        실패하면 어디서 왜 실패했는지 + 적용된 것 · 안 된 것, 그리고 3)의 보관본으로 적용 전 상태를 다시 세운다(rolled_back).
        보관본은 저장소의 행 그대로다(snapshot_rows · mcp_registry.snapshot) — 다시 만들거나 다시 검사하지 않고 같은 행을 도로 쓴다. 전에는 보관본을
        파일과 같은 검사로 다시 세워, 기준 흐름이 바뀌었거나 옛 판본의 에이전트를 지운 PC 에서는 되살리지 못하고 학생이 만든 것이 사라졌다.
        같은 파일을 두 번 가져와도 되돌리기 → 적용이라 같은 결과다.
  POST /api/config/reset    하나의 "기준으로 되돌리기" — 학생이 만든 것을 한 번에 처음 상태로: 지식(포털에서 적재한 문서 판본 · 업무 DB 표 정의 묶음 ·
        화면에서 만든 조치 방법 — 이미 있는 묶음별 되돌리기를 그대로 부른다, knowledge_reset) → B4 deploy-reset → B3 flows reset →
        B1 agents reset → B2 mcp reset(비밀 값 포함) → B5 ask reset → 판단 채점(정답표 · 실행 기록) → 시험 비교 기록.
        남는 것: 기본 제공 것(에이전트 · 스킬 · 역할 · 도구 서버 · 흐름 · 기본 제공 문서의 지식), 처리 건과 그 기록, 모의 업무 시스템 · 가상 설비의
        상태(그것은 결함 시뮬레이션의 [초기화]가 되돌린다). 응답의 removed · kept 가 실제로 한 일을 말한다.
        도구 서버를 만들 수 없는 단계(course_policy 의 tool_servers.register)에서는 내 도구 서버 · 비밀 값을 지우지 않는다 — 지우면 되살릴 길이 없다.
        강사가 배포한 수업 흐름은 남긴다(흐름 배포 화면의 [기준 흐름으로 되돌리기]와 같다). 불러오기 3)의 되돌리기는 수업 흐름까지 지운다.
        먼저 409 조건을 모두 점검한다(되돌리기가 지울 판본을 쓰는 진행 중 처리 건 — 남기는 수업 흐름의 처리 건은 세지 않는다 ·
        학생 에이전트가 실행 중인 작업). 하나라도 있으면 아무것도 지우지 않고 사유.
  불러오기 · 되돌리기는 request_id(화면이 만든 UUID)를 실으면 단계가 시작 · 끝날 때마다 진행 기록(progress.py)에 적는다 —
        화면이 도는 동안 GET /api/progress/{request_id} 로 읽는다.

원본 대조: process-gpt-vue3 에는 구성 묶음 내보내기가 없다(정의는 ProcessDefinitionChatHeader.vue 의 BPMN 파일 내보내기/가져오기,
MCP 비밀값은 MCPEnvSecret.vue 의 별도 저장소). HYD 는 구성을 한 번에 옮기는 것이 목적이라 B1~B4 저장소를 묶어 한 파일로 만든다.
"""
from __future__ import annotations

from hydcommon.words import josa, particle
import hashlib
import json
import logging
import re
import threading
import urllib.parse
from copy import deepcopy
from datetime import datetime, timezone

from . import agent_authoring as A
from . import bpmn_import, mcp_check, mcp_registry, mcp_secrets, student_cases
from . import progress as progress_log
from .agents_store import SKILL_NAME_RE, csv_list
from .bpmn_store import FlowStore, next_version
from .definition_registry import content_of

log = logging.getLogger("process.config_bundle")

FORMAT = "hyd-config-bundle"
# 2: 흐름 판본 번호는 파일 안 꼬리표 · 정의 해시는 판본 번호를 뺀 내용(P3-01 — 되돌린 PC 는 같은 번호를 다시 쓰지 않는다)
# 3: 학생이 만든 역할(roles)을 담고 「역할 ← 사람」(role_members)은 담지 않는다. 판수 2 파일은 역할 없이 그 역할의 구성원 줄만 있어
#    불러오면 흐름의 레인이 가리킬 역할이 없다 — 읽지 않고 다시 내보내라고 거절한다(옛 칸을 읽어 주는 길을 두지 않는다).
# 4: 정의 해시가 기준 흐름의 판본 번호를 넣지 않는다(definition_registry.content_of). 판수 3 은 그 해시 하나만 다르다 — 해시를 버리고 읽는다. 흐름은 어차피 그림과
#    단계 설정으로 다시 검사해 만들고, 포털을 새 판으로 올리기 전에 받아 둔 파일은 다시 받을 곳이 없다.
FORMAT_VERSION = 4
HASH_CHANGED = 3
ROLE_ID_PREFIX = "role:"
SECRET_RE = re.compile(r"\$\{HYD_SECRET:([^}]+)\}")
AGENT_ID_RE = re.compile(r"^agent:u-[0-9a-f]{4,32}$")
CONTENT_KEYS = ("mcp_servers", "skills", "agents", "roles", "flows", "assignments", "deployments")
STEPS = (("mcp", "도구 서버"), ("skills", "스킬"), ("agents", "에이전트"), ("roles", "역할"),
         ("flows", "흐름 등록"), ("assignments", "단계 배정"), ("deployments", "배포"))
STEP_LABEL = dict(STEPS) | {"reset": "지금 구성 지우기", "verify": "파일과 같은지 확인"}
CHECK_STEP = ("check", "진행 중인 처리 건 확인")
RESET_STEPS = (("knowledge_reset", "등록한 문서 · 업무 DB 표 정의 · 화면에서 만든 조치 방법 되돌리기"),
               ("deploy_reset", "경보를 기본 제공 흐름으로 되돌리기"), ("flows_reset", "가져온 흐름 지우기"),
               ("agents_reset", "내가 만든 에이전트 · 스킬 · 역할 · 단계 배정 지우기"),
               ("mcp_reset", "내가 등록한 도구 서버 · 비밀 값 지우기"),
               ("ask_reset", "끝난 질문 기록 지우기"), ("eval_reset", "판단 채점 정답표 · 실행 기록 지우기"),
               ("trials_reset", "시험 비교 기록 지우기"))
_LOCK = threading.Lock()          # 되돌리기 · 불러오기는 한 번에 하나(두 번 누름 · 두 탭)


class BundleError(Exception):
    """HTTP 상태 + 사람이 읽을 사유 + 덧붙일 칸(problems · applied · needs_secrets …)."""

    def __init__(self, status: int, reason: str, **extra):
        super().__init__(reason)
        self.status, self.reason, self.extra = status, reason, extra

    def detail(self) -> dict:
        return {"reason": self.reason, **self.extra}


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def definition_hash(raw: dict) -> str:
    """정의 내용의 해시 — 무엇을 빼는지는 definition_registry.content_of(판본 번호 · 기준 흐름 판본 기록)."""
    return hashlib.sha256(json.dumps(content_of(raw), sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()


def _token(slot: str) -> str:
    return "${HYD_SECRET:" + slot + "}"


# ---------------------------------------------------------------- MCP 서버: 파일 칸 ↔ 등록 본문 (비밀값 자리표시)
def server_item(name: str, entry: dict, *, include_secrets: bool = False) -> dict:
    """tenants.mcp 한 칸 → 파일 칸. 설정에 그대로 적힌 비밀값은 자리표시(${HYD_SECRET:칸})로 바꾸고 secrets 에 칸 이름 · 설명을 적는다.
    비밀 판정은 화면 가림과 같은 한 함수(mcp_check.is_secret_value) — ${SECRET:이름} 참조는 비밀이 아니라 그대로 담는다."""
    spec = mcp_check.normalize(entry)
    item: dict = {"name": name, "origin": mcp_registry.origin_of(name, entry), "transport": spec["transport"]}
    secrets: list[dict] = []

    def hide(slot: str, label: str, value: str) -> str:
        if include_secrets:
            return value
        secrets.append({"slot": slot, "label": label})
        return _token(slot)

    url = spec["url"]
    p = urllib.parse.urlsplit(url)
    if p.password and not include_secrets:
        host = (p.hostname or "") + (f":{p.port}" if p.port else "")
        user = urllib.parse.unquote(p.username) if p.username else ""
        url = urllib.parse.urlunsplit((p.scheme, f"{user}:{hide('url.password', '주소의 비밀번호', '')}@{host}", p.path, p.query, p.fragment))
    # Preserve order, repeated keys and nonsecret bytes. Slots use the pair
    # index so two credentials with the same key remain distinct.
    p = urllib.parse.urlsplit(url)
    query = []
    for i, pair in enumerate(p.query.split('&')):
        key, sep, value = pair.partition('=')
        if sep and mcp_check.is_secret_value(urllib.parse.unquote_plus(key), urllib.parse.unquote_plus(value)):
            pair = key + '=' + hide(f'url.query.{i}', f'주소 매개변수 {urllib.parse.unquote_plus(key)} ({i + 1})', value)
        query.append(pair)
    item["url"] = urllib.parse.urlunsplit((p.scheme, p.netloc, p.path, '&'.join(query), p.fragment))
    item["headers"] = {k: (hide(f"headers.{k}", f"접속 헤더 {k}", v) if mcp_check.is_secret_value(k, v) else v)
                       for k, v in (spec.get("headers") or {}).items()}
    if isinstance(entry, dict) and entry.get("description"):
        item["description"] = entry["description"]
    item["secrets"] = secrets
    return item


def _fill(text: str, values: dict) -> str:
    return SECRET_RE.sub(lambda m: values[m.group(1)], text)


def register_body(item: dict, values: dict | None = None) -> dict:
    """파일 칸 → B2 등록 본문. values = {칸: 비밀값}. 자리표시가 남으면 KeyError(칸)."""
    values = values or {}
    body = {"name": item.get("name"), "transport": item.get("transport")}
    if item.get("command") not in (None, ""):
        body["command"] = item["command"]           # 옛 구성 파일의 명령형 서버 — 등록 검사가 학생이 읽을 사유로 거절한다
    url = str(item.get("url") or "")
    if "url.password" in values and _token("url.password") in url:
        url = url.replace(_token("url.password"), urllib.parse.quote(values["url.password"], safe=""))
    for slot in SECRET_RE.findall(url):
        if slot.startswith('url.query.'):
            url = url.replace(_token(slot), urllib.parse.quote(values[slot], safe=""))
    body["url"] = url
    body["headers"] = {k: _fill(str(v), values) for k, v in (item.get("headers") or {}).items()}
    if item.get("description"):
        body["description"] = item["description"]
    return body


def _slots_in(item: dict) -> list[str]:
    text = json.dumps({k: item.get(k) for k in ("url", "headers")}, ensure_ascii=False)
    return sorted(set(SECRET_RE.findall(text)))


# ---------------------------------------------------------------- 내보내기
def export_bundle(rt, base_loader, *, include_secrets: bool = False) -> dict:
    """학생이 만든 것만 담은 구성 파일. include_secrets=True 는 안에서만(불러오기 실패 때 적용 전 상태로 되돌리는 보관본) 쓴다."""
    from . import flow_deploy
    repo, tenant = rt.repo, rt.tenant_id
    store = mcp_registry.store_for(repo)
    not_included: list[dict] = []
    servers = []
    for name, entry in sorted(store.servers(tenant).items()):
        if name in mcp_registry.BASE_SERVERS:
            continue
        try:
            servers.append(server_item(name, entry, include_secrets=include_secrets))
        except ValueError as e:
            not_included.append({"what": f"도구 서버 「{name}」", "reason": f"설정이 잘못돼 담지 않았습니다. {e}"})
    skills = [{"skill_name": s["skill_name"], "description": s.get("description") or "", "content": s.get("content") or ""}
              for s in repo.list_skills(tenant) if A.origin_of(s) == A.USER]
    agents = []
    for u in sorted(repo.list_users(None, tenant), key=lambda u: u["id"]):
        if not (u.get("is_agent") and A.origin_of(u) == A.USER):
            continue
        agents.append({"id": u["id"], "name": u.get("username") or "", "role": u.get("role") or "", "goal": u.get("goal") or "",
                       "persona": u.get("persona") or "", "model": u.get("model") or "", "tools": csv_list(u.get("tools")),
                       "work_rules": u.get("work_rules") or "",
                       "skills": [r["skill_name"] for r in repo.list_agent_skills(tenant, u["id"])]})
    roles = [{"id": u["id"], "name": u.get("username") or "", "kind": u.get("role") or ""} for u in A.user_roles(repo, tenant)]
    fstore = FlowStore(repo, tenant)
    flows: dict[str, dict] = {}
    for v in fstore.versions():
        row = repo.get_proc_def(v["id"], tenant, version=v["version"]) or {}
        raw = row.get("definition") or {}
        imp = raw.get("bpmnImport") or {}
        flows.setdefault(v["id"], {"definition_id": v["id"], "versions": [], "draft": None})["versions"].append(
            {"version": v["version"], "file_name": imp.get("fileName"), "bpmn": fstore.bpmn_of(v["id"], v["version"]) or "",
             "mapping": imp.get("mapping") or {}, "definition_sha256": definition_hash(raw)})
    for d in fstore.drafts():
        full = fstore.get_draft(d["proc_def_id"]) or {}
        flows.setdefault(d["proc_def_id"], {"definition_id": d["proc_def_id"], "versions": [], "draft": None})["draft"] = {
            "file_name": full.get("file_name"), "bpmn": full.get("bpmn") or "", "mapping": full.get("mapping") or {}}
    for f in flows.values():
        f["versions"].sort(key=lambda v: int(v["version"]) if str(v["version"]).isdigit() else 0)
    assignments = [{"definition_id": m["proc_def_id"], "activity_id": m["activity_id"], "agent_id": m["agent_id"]}
                   for m in repo.list_agent_map(tenant)]
    routes = flow_deploy.routes(rt)
    deployed = []
    for f in reversed(routes["flows"]):                      # 배포한 순서(오래된 것 먼저) — 같은 패턴은 나중 배포가 이긴다
        versions = {v["version"] for v in (flows.get(f["definition"]) or {}).get("versions", [])}
        if f["version"] in versions:
            deployed.append({"definition_id": f["definition"], "version": f["version"], "patterns": f["patterns"],
                             **({"class_flow": True} if f.get("class_flow") else {})})   # 불러오기가 수업 흐름으로 다시 배포한다
        else:
            not_included.append({"what": f"배포된 흐름 「{f['definition']}」 판본 {f['version']}",
                                 "reason": "[흐름 가져오기]로 넣은 그림이 아니라 담지 않았습니다"})
    ref = routes["reference"]
    reference = {"definition_id": ref["definition"], "version": ref["deployed_version"]} if ref.get("changed") else None
    base = base_loader(rt) or {}
    content = {"mcp_servers": servers, "skills": skills, "agents": agents, "roles": roles,
               "flows": [flows[k] for k in sorted(flows)], "assignments": assignments,
               "deployments": {"flows": deployed, "reference": reference}}
    # 기본 제공 흐름(시작할 때 설치되는 흐름 — 배포의 주인 표시 class_flow)도 지금 배포된 판본이 파일에 담긴다: 불러오기가 흐름을 모두 내리고 파일대로
    # 다시 세우기 때문이다. 요약은 내가 만든 것과 그것을 갈라 센다 — 전에는 아무것도 만들지 않은 PC 도 「흐름 3 · 배포 3」으로 셌다.
    provided = class_flow_ids(rt) & set(flows)
    mine = [f for k, f in flows.items() if k not in provided]
    return {"format": FORMAT, "format_version": FORMAT_VERSION, "created_at": _now(), "tenant": tenant,
            "base": {"definition": rt.defn.id, "version": getattr(rt, "base_version", None) or rt.defn.raw.get("version"),
                     "parts_from": {"id": base.get("processDefinitionId"), "version": base.get("version")}},
            "note": "내가 만든 것을 담은 구성 파일입니다. 기본 제공 에이전트 · 스킬 · 역할 · 도구 서버는 담지 않습니다. 기본 제공 흐름은 지금 배포된 "
                    "판본을 함께 담습니다. 불러오면 지금 흐름을 모두 지우고 이 파일의 흐름으로 바꿉니다. "
                    "도구 서버의 비밀 값은 담지 않습니다. 불러올 때 다시 적습니다.",
            "summary": {"mcp_servers": len(servers), "skills": len(skills), "agents": len(agents), "roles": len(roles),
                        "flows": len(mine), "flow_versions": sum(len(f["versions"]) for f in mine),
                        "assignments": len(assignments),
                        "deployments": sum(1 for d in deployed if not d.get("class_flow")) + (1 if reference else 0),
                        "provided_flows": len(provided),
                        "secrets_needed": sum(len(s["secrets"]) for s in servers)},
            "not_included": not_included, "content": content, "case_tags": student_cases.live_tags(rt, content)}


# ---------------------------------------------------------------- 진행 중 확인 · 하나의 되돌리기
def class_flow_ids(rt) -> set[str]:
    """강사가 배포한 수업 흐름(시작할 때 설치되는 A · B · C)의 정의 id. 판정은 배포의 주인 표시 하나다(repo.deployed_heads 의 class_flow —
    flow_deploy.deploy_reset 이 남기는 흐름 · flows_api 가 읽기 전용으로 두는 흐름과 같은 표시)."""
    return {h["id"] for h in rt.repo.deployed_heads(rt.tenant_id) if h.get("class_flow")}


def blocking(rt, *, keep_class: bool) -> list[dict]:
    """되돌리기를 막는 것(409 조건)을 모두 점검한다 — 아무것도 바꾸지 않는다.
    keep_class 는 이어서 할 _reset_steps 와 같은 값이어야 한다: True(관리 탭 [기준으로 되돌리기])면 수업 흐름은 지우지 않으므로 그 흐름으로
    진행 중인 처리 건은 세지 않는다. False(구성 파일 불러오기)면 수업 흐름도 지우므로 센다."""
    out = []
    running = FlowStore(rt.repo, rt.tenant_id).running(keep=class_flow_ids(rt) if keep_class else frozenset())
    if running:
        whose = "내가 가져온 흐름" if keep_class else "내가 가져온 흐름이나 기본 제공 흐름(불러오면 기본 제공 흐름도 파일의 것으로 바뀝니다)"
        out.append({"step": "flows_reset", "reason": f"{whose}으로 진행 중인 처리 건이 {len(running)}건 있습니다. 끝내거나 닫은 뒤 다시 하세요",
                    "items": running})
    mine = [u["id"] for u in rt.repo.list_users(None, rt.tenant_id) if u.get("is_agent") and A.origin_of(u) == A.USER]
    busy = A.running_rows(rt.repo, rt.tenant_id, mine)
    if busy:
        out.append({"step": "agents_reset", "reason": f"내가 만든 에이전트가 지금 하고 있는 작업이 {len(busy)}건 있습니다. 끝난 뒤 다시 하세요",
                    "items": [{"proc_inst_id": w.get("proc_inst_id"), "activity_id": w.get("activity_id"), "agent_id": w.get("user_id")} for w in busy]})
    return out


def _refuse_if_busy(rt, verb: str, *, keep_class: bool) -> None:
    found = blocking(rt, keep_class=keep_class)
    if found:
        raise BundleError(409, f"진행 중인 처리 건이 있어 {verb} 않았습니다. 아무것도 바꾸지 않았습니다. " + " ".join(b["reason"] + "." for b in found),
                          blocking=found)


def reset_plan(records: bool) -> list[tuple[str, str]]:
    """_reset_steps(records) 가 하는 단계(열쇠 · 이름) — 진행 기록에 미리 적는 목록."""
    return [s for s in RESET_STEPS if records or s[0] in ("deploy_reset", "flows_reset", "agents_reset", "mcp_reset")]


def _graph_session(fn):
    """지식 그래프 세션 하나로 fn(session) — 문서 등록 · 데이터 원천 API 와 같은 연결(hydcommon.graphdb, 설정은 그 한 곳)."""
    from hydcommon import graphdb
    with graphdb.connect() as driver, driver.session() as session:
        return fn(session)


class KnowledgeResetStopped(Exception):
    """지식 되돌리기가 멈춘 까닭(학생이 읽는 문장)과 그때까지 되돌린 것."""

    def __init__(self, reason: str, partial: dict):
        super().__init__(reason)
        self.reason, self.partial = reason, partial


def knowledge_reset(graph, tenant: str, by: str) -> dict:
    """학생이 넣은 지식을 처음 상태로 — 새 되돌리기 장치를 두지 않고 이미 있는 묶음별 되돌리기를 부른다(graph(fn) = fn(session)):
      ① 포털의 검토 화면으로 적재한 문서 판본(manual_graph.rollback) — 문서마다 최신 판본부터, 기본 제공 판본(시작할 때 넣는 판본)이 맨 위가 될 때까지.
         기본 제공 판은 서명 묶음의 검토 방식(review_method)을 실어 적재한 판이다(scripts/class_knowledge.py). 포털의 검토 화면은 그 칸을 보내지
         않는다 — 이름(누가 넣었나)으로 가르지 않는다.
      ② 화면(조치 방법)에서 만든 조치 방법(skill_graph.remove).
      ③ 업무 DB 표 정의 묶음(graph_ingest.clear — 시작 상태에는 없다).
    ① · ② 는 서로 기댄다: 화면에서 만든 조치 방법이 문서의 고장 유형에 이어져 있으면 그 문서는 조치 방법을 지운 뒤에야 되돌려지고, 문서의
    규칙이 화면의 조치 방법을 가리키면 그 문서를 되돌린 뒤에야 조치 방법이 지워진다. 문서끼리도 쓰는 쪽부터 되돌려야 한다. 그래서 되돌릴
    수 있는 것부터 되돌리고, 막힌 것은 다른 것이 되돌려진 뒤 다시 해 본다. 한 바퀴 동안 아무것도 되돌려지지 않으면 KnowledgeResetStopped
    (무엇이 왜, 그때까지 되돌린 것) — 조용히 건너뛰지 않는다.
    돌려줌 = {documents: [{filename, batch, restored_batch}], skills: [{id, sopId, name, decision_cases}], ddl_batches: [묶음 id],
    base_missing: [파일 이름]}. base_missing = 기본 제공 판이 있었는데 지금은 맨 위 판이 없는 문서(학생이 문서 등록 이력에서 기본 제공 판까지
    되돌려 비운 문서). 되돌리기도 시작도 그 문서를 다시 채우지 않는다(scripts/class_knowledge.py 는 이 PC에서 한 번도 적재되지 않은 문서만 넣는다) —
    학생이 「지식 › 문서 등록」의 제공 문서에서 다시 넣는다."""
    from hydcommon.words import josa
    from . import graph_ingest, manual_graph, skill_graph
    out = {"documents": [], "skills": [], "ddl_batches": [], "base_missing": []}

    def stop(what: str, reason: str):
        raise KnowledgeResetStopped(f"{josa(what, '을')} 되돌리지 못했습니다. 까닭: {reason}", out)

    def one_pass(session) -> tuple[bool, list[tuple[str, str]]]:
        progressed, blocked = False, []
        heads = [r for r in manual_graph.history(session, tenant)             # 최신 적재부터(history 의 차례)
                 if r.get("current") and r.get("status") == "ACTIVE" and not r.get("review_method")]
        for r in heads:
            try:
                done = manual_graph.rollback(session, tenant, r["batch"], by)
            except manual_graph.Conflict as e:
                blocked.append((f"등록한 문서 「{r.get('filename') or r['batch']}」", f"{e} (「지식 › 문서 등록」의 등록 이력에서 그 문서를 확인하세요)"))
                continue
            out["documents"].append({"filename": r.get("filename"), "batch": r["batch"], "restored_batch": done.get("restored_batch")})
            progressed = True
        for k in skill_graph.screen_skills(session):
            try:
                done = skill_graph.remove(session, k["id"], by=by)
            except skill_graph.Conflict as e:
                blocked.append((f"화면에서 만든 조치 방법 「{k.get('name') or k['id']}」", str(e)))
                continue
            out["skills"].append({"id": k["id"], "sopId": k.get("sopId"), "name": k.get("name"), "decision_cases": done.get("decision_cases", 0)})
            progressed = True
        return progressed, blocked

    def authored(session):
        while True:
            progressed, blocked = one_pass(session)
            if not progressed:
                if blocked:
                    stop(*blocked[0])
                break
        rows = manual_graph.history(session, tenant)
        live = {r.get("document_id") for r in rows if r.get("current")}
        out["base_missing"] = sorted({r.get("filename") for r in rows if r.get("review_method") and r.get("document_id") not in live} - {None})

    def ddl(session):
        graph_ingest.ensure_schema(session)
        for batch in [r["batch"] for r in session.run("MATCH (b:IngestionBatch {status:'ACTIVE'}) RETURN b.id AS batch ORDER BY b.createdAt DESC").data()]:
            try:
                graph_ingest.clear(session, batch)
            except graph_ingest.Conflict as e:
                stop(f"업무 DB 표 정의 묶음 {batch}", str(e))
            out["ddl_batches"].append(batch)

    for part in (authored, ddl):
        graph(part)
    return out


def _reset_steps(rt, by: str, *, records: bool, keep_class: bool, progress=progress_log.SILENT, graph=None,
                 servers_locked: str | None = None) -> list[dict]:
    """records=True(관리 탭 [기준으로 되돌리기]): 지식 · 구성과 함께 학생 기록(비밀 값 · 끝난 질문 · 판단 채점 · 시험 비교)도 지운다.
    records=False(구성 파일 불러오기 · 그 실패 복원): 구성만 — 지식은 건드리지 않고, 비밀 값은 이 PC 의 자격 증명이라 남긴다(불러온 서버의
    ${SECRET:이름} 이 쓴다).
    graph: 지식 그래프 세션을 여는 함수 graph(fn) = fn(session)(기본은 _graph_session).
    servers_locked: 지금 단계에서 내 도구 서버를 지울 수 없는 까닭(course_policy 의 tool_servers.register 가 막힌 단계) — 있으면 도구 서버 ·
    비밀 값을 지우지 않고 그 까닭을 단계 결과로 남긴다(만들 수 없는 단계에서 지우면 되살릴 길이 없다).
    progress: 진행 기록(reset_plan(records) 의 단계가 적혀 있어야 한다) — 단계마다 시작 · 끝(지운 것 한 줄) · 실패를 적는다."""
    from . import agent_trials, judgment_eval
    from . import ask as ask_mod
    from . import flow_deploy
    done = []
    # keep_class=True(관리 탭 [기준으로 되돌리기]): 흐름 배포 화면의 [기준 흐름으로 되돌리기](P9)와 같이 강사가 배포한 수업 흐름은 경보 경로와
    # 흐름 목록에 남긴다(2026-10-23 사용자 결정 — 학생이 자기 구성을 지우다 B · C 버튼이 멈추지 않게). keep_class=False(구성 파일 불러오기 · 그
    # 실패 복원): 파일 내용으로 통째로 다시 세우는 일이라 수업 흐름까지 내리고 지운다 — 파일이 수업 흐름 표시를 실어 다시 배포한다.
    kept: set[str] = set()

    def deploy_reset():
        out = flow_deploy.deploy_reset(rt, by, "구성 전체를 기준으로 되돌리기", include_class=not keep_class)
        kept.update(k["definition"] for k in out.get("kept") or [])
        return out

    def mcp_reset():
        store = mcp_registry.store_for(rt.repo)
        if servers_locked:
            mine = [n for n in store.servers(rt.tenant_id) if n not in mcp_registry.BASE_SERVERS]
            return {"removed_servers": [], "removed_checks": 0, "removed_secrets": 0, "kept_servers": mine,
                    "kept_secrets": len(mcp_secrets.load(rt.repo, rt.tenant_id)), "locked": servers_locked}
        return mcp_registry.reset(store, rt.tenant_id, secrets=records)

    work = [("deploy_reset", deploy_reset),
            ("flows_reset", lambda: FlowStore(rt.repo, rt.tenant_id).reset(keep=kept)),
            ("agents_reset", lambda: A.reset(rt, by=by)),
            ("mcp_reset", mcp_reset)]
    if records:
        # 지식을 먼저 되돌린다: 조치 방법이 승인 역할로 쓰던 내 역할이 그 뒤의 역할 지우기에서 함께 지워지고, 여기서 멈추면 구성은 손대지 않은 채다
        work.insert(0, ("knowledge_reset", lambda: knowledge_reset(graph or _graph_session, rt.tenant_id, by)))
        work += [("ask_reset", lambda: ask_mod.reset(rt)),
                 ("eval_reset", lambda: judgment_eval.PgEvalStore(rt.repo.dsn, rt.tenant_id).reset()),
                 ("trials_reset", lambda: agent_trials.store_for(rt.repo).reset(rt.tenant_id))]
    labels = dict(RESET_STEPS)
    for step, fn in work:
        progress.start(step)
        try:
            result = fn()
        except Exception as e:  # noqa: BLE001 — 어느 단계에서 왜 멈췄는지 사람이 읽을 사유로(빈 성공 금지)
            reason = getattr(e, "message", None) or getattr(e, "reason", None) or str(e)
            progress.fail(step, reason)
            conflict = getattr(e, "status", None) == 409 or type(e).__name__ in ("FlowBusy", "KnowledgeResetStopped")
            raise BundleError(409 if conflict else 500,
                              f"「{labels[step]}」에서 멈췄습니다. 까닭: {reason}", done=done, failed_step=step,
                              partial=getattr(e, "partial", None),          # 멈춘 단계가 그때까지 한 일(지식: 이미 되돌린 문서 · 조치 방법 · 묶음)
                              not_done=[s for s, _ in work if s not in {d['step'] for d in done} and s != step]) from e
        if step == "deploy_reset":
            result = {k: result.get(k) for k in ("changes", "already_reference", "message")}
        if step == "flows_reset":
            for pid in result.pop("projection_instances", []):
                rt._project({"proc_inst_id": pid})
            rt.cleanup_removed_definitions()
        done.append({"step": step, "label": labels[step], "result": result, "text": _reset_text(step, result)})
        progress.done(step, done[-1]["text"])
    return done


def _reset_text(step: str, r: dict) -> str:
    """되돌리기 단계 결과를 사람이 읽는 한 줄로(화면에 영문 칸 이름을 보이지 않게)."""
    if step == "knowledge_reset":
        docs = r.get("documents") or []
        back = sum(1 for d in docs if d.get("restored_batch"))
        return (f"등록한 문서 판본 {len(docs)}개" + (f"(그 가운데 {back}개는 앞 판본으로 돌아감)" if back else "")
                + f" · 화면에서 만든 조치 방법 {len(r.get('skills') or [])}개 · 업무 DB 표 정의 묶음 {len(r.get('ddl_batches') or [])}개")
    if step == "deploy_reset":
        return r.get("message") or ""
    if step == "flows_reset":
        return f"판본 {r.get('versions', 0)} · 흐름 {r.get('definitions', 0)} · 초안 {r.get('drafts', 0)} · 목록에서 숨긴 끝난 처리 건 {r.get('hidden_instances', 0)}"
    if step == "agents_reset":
        return (f"에이전트 {r.get('agents', 0)} · 스킬 {r.get('skills', 0)} · 스킬 붙이기 {r.get('attachments', 0)} · 단계 배정 {r.get('assignments', 0)} · "
                f"역할 {r.get('roles', 0)}" + (f"(흐름이 쓰는 역할 {len(r['kept_roles'])}개는 남김)" if r.get('kept_roles') else '')
                + (f" · 흐름이 쓰는 에이전트 {len(r['kept_agents'])}개는 남김" if r.get('kept_agents') else '')
                + f" · 기본 담당으로 돌린 열린 단계 {len(r.get('returned_tasks') or [])}")
    if step == "mcp_reset":
        if r.get("locked"):
            kept = r.get("kept_servers") or []
            return ((f"내 도구 서버 {len(kept)}개({', '.join(kept)})와 비밀 값 {r.get('kept_secrets', 0)}개는 지우지 않고 남겼습니다" if kept or r.get("kept_secrets")
                     else "지울 내 도구 서버 · 비밀 값이 없습니다") + f". {r['locked']}")
        return (f"서버 {len(r.get('removed_servers') or [])}({', '.join(r.get('removed_servers') or []) or '없음'}) · 검사 기록 {r.get('removed_checks', 0)} · "
                f"비밀 값 {r.get('removed_secrets', 0)}")
    if step == "eval_reset":
        return f"정답표 항목 {r.get('golden_items', 0)} · 채점 실행 {r.get('runs', 0)}"
    if step == "trials_reset":
        return f"시험 {r.get('trials', 0)} · 저장된 입력 {r.get('snapshots', 0)}"
    return r.get("note") or ""


#: 되돌리기가 손대지 않는 것 — 응답의 kept 에 그대로 싣는다(화면이 「남는 것」을 이 목록으로 말할 수 있다)
RESET_KEPT = (
    "기본 제공 에이전트 · 스킬 · 역할 · 도구 서버 · 흐름과 기본 제공 문서에서 넣은 지식",
    "처리 건과 처리 건 기록(지운 흐름으로 끝난 처리 건은 목록에서 숨깁니다)",
    "모의 업무 시스템에 생긴 발주 · 정비 요청과 가상 설비의 상태(「유압 설비 › 결함 시뮬레이션」의 [설비 초기화] · [업무 데이터 초기화]로 되돌립니다)",
)


def reset_summary(steps: list[dict]) -> dict:
    """되돌리기가 실제로 한 일 → {removed: [지운 것 한 줄씩], kept: [남긴 것 한 줄씩]}. 단계 결과에서 만든다(하지 않은 일을 말하지 않는다)."""
    by_step = {s["step"]: s["result"] for s in steps}
    k, a, m = by_step.get("knowledge_reset") or {}, by_step.get("agents_reset") or {}, by_step.get("mcp_reset") or {}
    f = by_step.get("flows_reset") or {}
    removed = [text for n, text in (
        (len(k.get("documents") or []), f"등록한 문서 판본 {len(k.get('documents') or [])}개"),
        (len(k.get("skills") or []), f"화면에서 만든 조치 방법 {len(k.get('skills') or [])}개"),
        (len(k.get("ddl_batches") or []), f"업무 DB 표 정의 묶음 {len(k.get('ddl_batches') or [])}개"),
        (f.get("definitions", 0), f"내가 가져온 흐름 {f.get('definitions', 0)}개(판본 {f.get('versions', 0)}개)"),
        (a.get("agents", 0), f"내가 만든 AI 에이전트 {a.get('agents', 0)}개"),
        (a.get("skills", 0), f"내가 만든 스킬 {a.get('skills', 0)}개"),
        (a.get("roles", 0), f"내가 만든 역할 {a.get('roles', 0)}개"),
        (a.get("assignments", 0), f"단계 배정 {a.get('assignments', 0)}건"),
        (len(m.get("removed_servers") or []), f"내 도구 서버 {len(m.get('removed_servers') or [])}개"),
        (m.get("removed_secrets", 0), f"비밀 값 {m.get('removed_secrets', 0)}개"),
    ) if n]
    kept = list(RESET_KEPT)
    if a.get("kept_roles"):
        kept.append(f"흐름이나 조치 방법이 쓰는 내 역할 {len(a['kept_roles'])}개")
    if a.get("kept_agents"):
        kept.append(f"흐름이 단계를 맡긴 내 AI 에이전트 {len(a['kept_agents'])}개({' · '.join(x['name'] for x in a['kept_agents'])})와 그 스킬")
    if m.get("locked") and (m.get("kept_servers") or m.get("kept_secrets")):
        kept.append(f"내 도구 서버 {len(m.get('kept_servers') or [])}개와 비밀 값 {m.get('kept_secrets', 0)}개. {m['locked']}")
    return {"removed": removed, "kept": kept, "base_missing": list(k.get("base_missing") or [])}


def reset_all(rt, *, by: str, audit=None, progress=progress_log.SILENT, graph=None, servers_locked: str | None = None) -> dict:
    """하나의 '기준으로 되돌리기'. 먼저 409 조건을 모두 점검하고, 하나라도 있으면 아무것도 지우지 않는다.
    graph · servers_locked 는 _reset_steps 의 것(지식 그래프 세션 · 도구 서버를 지울 수 없는 단계의 까닭)."""
    if not _LOCK.acquire(blocking=False):
        raise BundleError(409, "다른 되돌리기나 불러오기가 진행 중입니다. 끝난 뒤 다시 하세요")
    try:
        progress.plan([CHECK_STEP, *reset_plan(True)])
        progress.start("check")
        _refuse_if_busy(rt, "되돌리지", keep_class=True)
        progress.done("check", "진행 중인 처리 건 없음")
        steps = _reset_steps(rt, by, records=True, keep_class=True, progress=progress, graph=graph, servers_locked=servers_locked)
    finally:
        _LOCK.release()
    if audit:
        audit("-", by, "CONFIG_RESET", {"steps": [s["step"] for s in steps]})
    from hydcommon.words import josa
    summary = reset_summary(steps)
    return {"steps": steps, **summary,
            "message": ("기준으로 되돌렸습니다. " + (josa(", ".join(summary["removed"]), "을") + " 지웠습니다" if summary["removed"] else "지울 것이 없었습니다")
                        + ". 끝난 질문 기록, 판단 채점의 정답표와 실행 기록, 에이전트 시험 비교 기록도 비웠습니다. 기본으로 제공한 것과 처리 건 기록은 그대로입니다"
                        + (f". 기본 제공 문서 {', '.join(summary['base_missing'])}의 지식은 문서 등록 이력에서 지운 채라 지금 없습니다. "
                           "「지식 › 문서 등록」의 제공 문서에서 골라 다시 넣으세요"
                           if summary["base_missing"] else ""))}


# ---------------------------------------------------------------- 검증(아무것도 바꾸지 않음)
def _problem(where: str, reason: str) -> dict:
    return {"where": where, "reason": reason}


def _text(v) -> str:
    return "" if v is None else str(v)


def validate(rt, base_loader, bundle, secrets: dict | None = None, skip_missing_secrets: bool = False) -> dict:
    """파일을 검사해 적용 계획을 돌려준다. 문제가 있으면 BundleError(422, problems | needs_secrets)."""
    problems: list[dict] = []
    if not isinstance(bundle, dict):
        raise BundleError(422, "구성 파일을 읽을 수 없습니다. [구성 파일 받기]로 받은 파일을 고르세요", problems=[_problem("파일", "구성 파일의 모양이 아닙니다")])
    if bundle.get("format") != FORMAT:
        raise BundleError(422, "이 파일은 포털의 구성 파일이 아닙니다. [구성 파일 받기]로 받은 파일을 고르세요",
                          problems=[_problem("파일", "구성 파일의 모양이 아닙니다")])
    version = bundle.get("format_version")
    if isinstance(version, int) and not isinstance(version, bool) and version < HASH_CHANGED:
        raise BundleError(422, f"이 구성 파일은 옛 형식({version})입니다. 이 포털이 읽는 형식은 {FORMAT_VERSION}입니다. 파일을 만든 PC의 포털을 최신으로 올린 뒤 다시 받으세요",
                          problems=[_problem("파일 형식", f"{version}입니다. 이 포털은 {FORMAT_VERSION}만 읽습니다")])
    if version not in (HASH_CHANGED, FORMAT_VERSION) or isinstance(version, bool):
        raise BundleError(422, f"이 포털이 읽는 형식은 {FORMAT_VERSION}입니다. 이 PC의 포털을 최신으로 올리거나, 파일을 만든 PC에서 다시 받으세요",
                          problems=[_problem("파일 형식", f"이 포털은 {FORMAT_VERSION}만 읽습니다")])
    content = bundle.get("content")
    if not isinstance(content, dict):
        raise BundleError(422, "구성 파일에 내용이 없습니다. 다시 받은 파일을 고르세요", problems=[_problem("파일", "내용이 없습니다")])
    for key in CONTENT_KEYS:
        want = dict if key == "deployments" else list
        if not isinstance(content.get(key, want()), want):
            problems.append(_problem(f"내용의 {CONTENT_WORDS[key]}", "읽을 수 없습니다"))
    if problems:
        raise BundleError(422, f"구성 파일에 맞지 않는 곳이 {len(problems)}개 있어 불러오지 않았습니다. {problems[0]['where']}: {problems[0]['reason']}", problems=problems)
    repo, tenant = rt.repo, rt.tenant_id
    secrets = secrets if isinstance(secrets, dict) else {}
    users = repo.list_users(None, tenant)
    seed_users = {u["id"]: u for u in users if A.origin_of(u) != A.USER}      # 학생이 만든 것(에이전트 · 역할)은 되돌리기가 지운다 — 파일의 것으로 다시 선다
    tenant_servers = mcp_registry.store_for(repo).servers(tenant)
    stored_secrets = None                                  # 비밀 값 표의 이름들 — ${SECRET:이름} 참조가 있을 때만 읽는다

    # -- MCP
    plan_servers, skipped, needs = [], [], []
    if version == HASH_CHANGED:
        old = [v for f in content.get("flows") or [] if isinstance(f, dict) for v in f.get("versions") or [] if isinstance(v, dict) and v.pop("definition_sha256", None)]
        if old:
            skipped.append({"what": "흐름이 내보낼 때와 똑같은지 대조", "reason": "포털을 새 판으로 올리기 전에 받은 파일이라 대조할 값의 계산이 다릅니다. 그림과 단계 설정은 지금 포털의 검사로 다시 확인했습니다"})
    seen = set()
    for i, item in enumerate(content.get("mcp_servers") or []):
        where = f"도구 서버 {i + 1}번째"
        if not isinstance(item, dict):
            problems.append(_problem(where, "읽을 수 없습니다")); continue
        name = _text(item.get("name")).strip()
        where = f"도구 서버 「{name or i + 1}」"
        if not mcp_registry.NAME_RE.match(name):
            problems.append(_problem(where, "이름은 영문 소문자나 숫자로 시작해 소문자 · 숫자 · 하이픈(-)으로 40자까지 적습니다")); continue
        if name in mcp_registry.BASE_SERVERS:
            problems.append(_problem(where, "기본 제공 서버의 이름입니다. 구성 파일에는 내가 등록한 서버만 담습니다")); continue
        if name in seen:
            problems.append(_problem(where, "같은 이름의 서버가 파일에 두 번 있습니다")); continue
        seen.add(name)
        slots = _slots_in(item)
        given = secrets.get(name) if isinstance(secrets.get(name), dict) else {}
        missing = [s for s in slots if not _text(given.get(s)).strip()]
        labels = {s.get("slot"): s.get("label") for s in item.get("secrets") or [] if isinstance(s, dict)}
        if missing:
            if skip_missing_secrets:
                skipped.append({"what": f"도구 서버 「{name}」", "server": name,
                                "reason": "비밀 값(" + ", ".join(labels.get(s) or s for s in missing) + ")을 넣지 않아 이 서버만 건너뛰었습니다"})
                continue
            needs.append({"server": name, "slots": [{"slot": s, "label": labels.get(s) or s} for s in missing]})
            continue
        try:
            body = register_body(item, {s: _text(given.get(s)) for s in slots})
            entry = mcp_registry.entry_from_body(body)
        except KeyError as e:
            problems.append(_problem(where, f"비밀 값 「{labels.get(e.args[0]) or e.args[0]}」을 적고 다시 불러오세요")); continue
        except mcp_registry.RegistryError as e:
            problems.append(_problem(where, e.reason)); continue
        refs = mcp_secrets.references(entry)
        if refs:
            if stored_secrets is None:
                stored_secrets = set(mcp_secrets.load(repo, tenant))
            absent = [k for k in refs if k not in stored_secrets]
            if absent:
                problems.append(_problem(where, mcp_secrets.missing_reason(name, absent))); continue
        plan_servers.append({"name": name, "body": dict(body, name=name)})
    skipped_servers = {s["server"] for s in skipped if "server" in s}      # 건너뛴 것에는 서버가 아닌 것도 있다(옛 파일의 흐름 대조)
    file_servers = {s["name"] for s in plan_servers} | {n["server"] for n in needs}     # 비밀값을 기다리는 서버도 파일에 있는 서버

    # -- 스킬
    plan_skills, seen = [], set()
    for i, s in enumerate(content.get("skills") or []):
        if not isinstance(s, dict):
            problems.append(_problem(f"스킬 {i + 1}번째", "읽을 수 없습니다")); continue
        name = _text(s.get("skill_name")).strip()
        where = f"스킬 「{name or i + 1}」"
        if not SKILL_NAME_RE.match(name):
            problems.append(_problem(where, "스킬 이름은 영문 소문자 · 숫자 · 하이픈(-)으로 64자까지 적습니다")); continue
        if name in seen:
            problems.append(_problem(where, "같은 이름의 스킬이 파일에 두 번 있습니다")); continue
        seen.add(name)
        old = repo.get_skill(tenant, name)
        if old is not None and A.origin_of(old) != A.USER:
            problems.append(_problem(where, "기본 제공 스킬과 이름이 같습니다. 기본 제공 스킬은 덮어쓰지 않습니다")); continue
        try:
            A.skill_fields(name, {"description": s.get("description"), "content": s.get("content")})
        except A.AuthoringError as e:
            problems.append(_problem(where, e.message)); continue
        plan_skills.append({"skill_name": name, "description": _text(s.get("description")), "content": _text(s.get("content"))})
    seed_skills = {s["skill_name"] for s in repo.list_skills(tenant) if A.origin_of(s) != A.USER}
    file_skills = {s["skill_name"] for s in plan_skills}

    # -- 에이전트
    plan_agents, ids, names = [], set(), set()
    seed_names = {(u.get("username") or "").strip().lower() for u in seed_users.values() if u.get("is_agent")}
    for i, a in enumerate(content.get("agents") or []):
        if not isinstance(a, dict):
            problems.append(_problem(f"에이전트 {i + 1}번째", "읽을 수 없습니다")); continue
        aid, name = _text(a.get("id")).strip(), _text(a.get("name")).strip()
        where = f"에이전트 「{name or aid or i + 1}」"
        if not AGENT_ID_RE.match(aid):
            problems.append(_problem(where, f"에이전트 id 「{aid[:40]}」의 형식이 맞지 않습니다")); continue
        if aid in seed_users:
            problems.append(_problem(where, f"id 「{aid}」{particle(aid, '이')} 기본 제공 사용자와 겹칩니다")); continue
        if aid in ids or name.lower() in names:
            problems.append(_problem(where, "id나 이름이 같은 에이전트가 파일에 두 번 있습니다")); continue
        ids.add(aid); names.add(name.lower())
        if name.lower() in seed_names:
            problems.append(_problem(where, "기본 제공 에이전트와 이름이 같습니다. 다른 이름을 쓰세요")); continue
        model = _text(a.get("model")).strip()
        rules_key = _text(a.get("work_rules")).strip()
        try:                      # 저장과 같은 칸 규칙(이름 · 목표 필수, 길이, 수업 모델, 업무 규칙) — 적용 단계에서 칸 규칙으로 실패하지 않게
            A.agent_text_fields({"name": name, "goal": _text(a.get("goal")), "role": _text(a.get("role")), "persona": _text(a.get("persona")),
                                 "model": model, "work_rules": rules_key})
        except A.AuthoringError as e:
            problems.append(_problem(where, e.message))
        tools, dropped = [], []
        for t in csv_list(a.get("tools")):
            if t in skipped_servers:
                dropped.append(t)
            elif t in file_servers or (t in mcp_registry.BASE_SERVERS and t in tenant_servers):
                tools.append(t)
            else:
                problems.append(_problem(where, f"이 에이전트가 쓰는 도구 서버 「{t}」{particle(t, '이')} 파일에 없습니다"))
        if dropped:
            skipped.append({"what": f"에이전트 「{name}」의 도구 서버 {', '.join(dropped)}", "agent": aid,
                            "reason": "건너뛴 서버라 이 에이전트의 도구에서 뺐습니다"})
        for sk in csv_list(a.get("skills")):
            if sk not in file_skills and sk not in seed_skills:
                problems.append(_problem(where, f"이 에이전트에 붙은 스킬 「{sk}」{particle(sk, '이')} 파일에 없습니다"))
        plan_agents.append({"id": aid, "body": {"name": name, "goal": _text(a.get("goal")), "role": _text(a.get("role")),
                                                "persona": _text(a.get("persona")), "model": model, "tools": tools, "work_rules": rules_key},
                            "skills": list(dict.fromkeys(csv_list(a.get("skills"))))})
    agent_ids = {a["id"] for a in plan_agents} | {u for u, r in seed_users.items() if r.get("is_agent") and (r.get("agent_type") or "agent") == "agent"}

    # -- 역할(학생이 만든 것): 흐름보다 먼저 만든다. 이 PC의 담당자는 만들 때 구성원이 된다 — 「역할 ← 사람」은 파일에 없다
    seed_role_names = {(u.get("username") or "").strip().casefold() for u in seed_users.values()
                       if str(u["id"]).startswith(ROLE_ID_PREFIX) and not u.get("is_agent")}
    plan_roles, ids, names = [], set(), set()
    for i, r in enumerate(content.get("roles") or []):
        if not isinstance(r, dict):
            problems.append(_problem(f"역할 {i + 1}번째", "읽을 수 없습니다")); continue
        rid, name = _text(r.get("id")).strip(), _text(r.get("name")).strip()
        where = f"역할 「{name or rid or i + 1}」"
        if not rid.startswith(ROLE_ID_PREFIX) or not rid[len(ROLE_ID_PREFIX):]:
            problems.append(_problem(where, f"역할 id 「{rid[:40]}」의 형식이 맞지 않습니다")); continue
        try:                      # 만들기와 같은 칸 규칙(이름 필수 · 길이, 키 모양, 종류) — 적용 단계에서 칸 규칙으로 실패하지 않게
            name, key, kind = A.role_fields({"name": name, "key": rid[len(ROLE_ID_PREFIX):], "kind": r.get("kind")})
        except A.AuthoringError as e:
            problems.append(_problem(where, e.message)); continue
        if ROLE_ID_PREFIX + key != rid:
            problems.append(_problem(where, f"역할 id 「{rid[:40]}」{particle(rid[:40], '은')} 소문자로 적어야 합니다")); continue
        if rid in seed_users:
            problems.append(_problem(where, f"id 「{rid}」{particle(rid, '이')} 기본 제공 역할과 겹칩니다. 기본 제공 역할은 덮어쓰지 않습니다")); continue
        if rid in ids or name.casefold() in names:
            problems.append(_problem(where, "id나 이름이 같은 역할이 파일에 두 번 있습니다")); continue
        ids.add(rid); names.add(name.casefold())
        if name.casefold() in seed_role_names:
            problems.append(_problem(where, "기본 제공 역할과 이름이 같습니다. 흐름 그림의 레인은 이름으로 역할을 찾으므로 다른 이름을 써야 합니다")); continue
        plan_roles.append({"id": rid, "name": name, "kind": kind})

    # -- 흐름: B3 사전 검사를 적용 뒤의 에이전트 · 역할 목록으로 미리 돌리고, 다시 만든 정의가 파일의 해시와 같은지
    refs = set(getattr(rt, "reference_ids", None) or {rt.defn.id})
    after_users = (list(seed_users.values())
                   + [{"id": a["id"], "username": a["body"]["name"], "goal": a["body"]["goal"], "is_agent": True,
                       "agent_type": "agent", "tenant_id": tenant} for a in plan_agents]
                   + [{"id": r["id"], "username": r["name"], "role": r["kind"], "is_agent": False, "agent_type": None, "tenant_id": tenant,
                       "origin": A.USER} for r in plan_roles])
    plan_flows, flow_steps, flow_versions = [], {}, {}
    try:
        cat = bpmn_import.catalog(base_loader(rt), after_users)
    except Exception as e:  # noqa: BLE001
        cat = None
        if content.get("flows"):
            problems.append(_problem("흐름", f"단계 종류 목록을 읽지 못했습니다. 까닭: {e}"))
    seen = set()
    fstore = FlowStore(repo, tenant)
    for i, f in enumerate(content.get("flows") or []):
        if not isinstance(f, dict):
            problems.append(_problem(f"흐름 {i + 1}번째", "읽을 수 없습니다")); continue
        did = _text(f.get("definition_id")).strip()
        where = f"흐름 「{did or i + 1}」"
        if not bpmn_import.valid_definition_id(did):
            problems.append(_problem(where, "흐름 구분 이름은 영문자로 시작하고 영문 · 숫자 · _ . - 만 씁니다")); continue
        if did in refs or (did not in seen and fstore.is_protected(did)):
            problems.append(_problem(where, "기본 제공 흐름이 쓰는 이름이라 불러올 수 없습니다")); continue
        if did in seen:
            problems.append(_problem(where, "같은 흐름이 파일에 두 번 있습니다")); continue
        seen.add(did)
        versions = f.get("versions") if isinstance(f.get("versions"), list) else []
        draft = f.get("draft") if isinstance(f.get("draft"), dict) else None
        if not versions and not draft:
            problems.append(_problem(where, "등록한 판본도, 단계를 정하던 그림도 없습니다")); continue
        plan_v, existing, ok = [], [], True
        first = int(fstore.next_version(did))               # 이 PC 가 매길 번호(미리 보기) — 파일의 번호는 그 파일 안의 꼬리표다
        for v in versions:
            vwhere = f"{where} 판본 {_text(v.get('version')) if isinstance(v, dict) else '?'}"
            if not isinstance(v, dict) or not _text(v.get("bpmn")).strip() or not isinstance(v.get("mapping"), dict):
                problems.append(_problem(vwhere, "그림과 단계 설정이 모두 있어야 합니다")); ok = False; break
            label = _text(v.get("version")).strip()
            if not label or label in existing:
                problems.append(_problem(vwhere, "판본 번호가 비었거나 같은 흐름에 두 번 있습니다")); ok = False; break
            existing.append(label)
            want = str(first + len(plan_v))
            try:
                parsed = bpmn_import.parse_bpmn(v["bpmn"])
            except bpmn_import.BpmnError as e:
                problems.append(_problem(vwhere, f"그림을 읽을 수 없습니다. {e}")); ok = False; break
            if cat is None:
                ok = False; break
            result = bpmn_import.check(parsed, v["mapping"], {"catalog": cat, "definition_id": did, "version": want,
                                                               "file_name": v.get("file_name"), "xml_sha256": bpmn_import.xml_sha256(v["bpmn"]), "name": None})
            if not result["ok"]:
                wrong = result["problems"][0]
                at = (wrong.get("where") or {})
                at_text = f"{at.get('kind_label', '')} 「{at['name']}」" if at.get("name") else at.get("kind_label", "")
                problems.append(_problem(vwhere, f"고칠 곳이 {len(result['problems'])}개 있습니다. {at_text + ': ' if at_text else ''}{wrong['reason']}"))
                ok = False; break
            sha = _text(v.get("definition_sha256"))
            if sha and definition_hash(result["definition"]) != sha:
                problems.append(_problem(vwhere, "이 포털에서 다시 만든 흐름이 내보낼 때와 다릅니다. 파일을 만든 PC와 이 PC의 포털을 같은 "
                                                  "판으로 맞춘 뒤 다시 하세요")); ok = False; break
            flow_steps[did] = A.agent_steps_of(did, result["definition"])
            plan_v.append({"label": label, "version": want, "bpmn": v["bpmn"], "file_name": v.get("file_name"), "mapping": v["mapping"], "sha": sha})
        if not ok:
            continue
        if draft is not None:
            try:
                bpmn_import.parse_bpmn(_text(draft.get("bpmn")))
            except bpmn_import.BpmnError as e:
                problems.append(_problem(f"{where} 등록 전 그림", f"그림을 읽을 수 없습니다. {e}")); continue
            if not isinstance(draft.get("mapping"), dict):
                problems.append(_problem(f"{where} 등록 전 그림", "단계 설정을 읽을 수 없습니다")); continue
        flow_versions[did] = set(existing)
        plan_flows.append({"definition_id": did, "versions": plan_v,
                           "draft": {"bpmn": _text(draft.get("bpmn")), "file_name": draft.get("file_name"), "mapping": draft["mapping"]} if draft else None})

    # -- 단계 배정
    for d in A.current_definitions(rt):
        if d["id"] not in flow_steps and (d["id"] in refs or not fstore.versions(d["id"])):
            flow_steps.setdefault(d["id"], A.agent_steps_of(d["id"], d.get("definition") or {}))
    plan_maps, seen = [], set()
    for i, m in enumerate(content.get("assignments") or []):
        did, act, aid = (_text(m.get("definition_id")), _text(m.get("activity_id")), _text(m.get("agent_id"))) if isinstance(m, dict) else ("", "", "")
        where = f"단계 배정 {did} · {act}"
        steps = {s["activity_id"]: s for s in flow_steps.get(did, [])}
        if did not in flow_steps:
            problems.append(_problem(where, f"흐름 「{did}」{particle(did, '이')} 파일에 없습니다")); continue
        if act not in steps:
            problems.append(_problem(where, "AI가 맡는 단계가 아니거나 없는 단계입니다")); continue
        if aid not in agent_ids:
            problems.append(_problem(where, f"이 단계를 맡을 에이전트가 파일에 없습니다({aid})")); continue
        if aid in steps[act]["default_agents"]:
            problems.append(_problem(where, "이 단계의 기본 담당이라 배정하지 않아도 됩니다")); continue
        if (did, act) in seen:
            problems.append(_problem(where, "같은 단계 배정이 파일에 두 번 있습니다")); continue
        seen.add((did, act))
        plan_maps.append({"definition_id": did, "activity_id": act, "agent_id": aid})

    # -- 배포
    dep = content.get("deployments") or {}
    plan_deploys = []
    for d in dep.get("flows") or []:
        did, ver = (_text(d.get("definition_id")), _text(d.get("version"))) if isinstance(d, dict) else ("", "")
        if ver not in flow_versions.get(did, set()):
            problems.append(_problem(f"배포 {did} 판본 {ver}", "그 흐름 판본이 파일에 없습니다")); continue
        plan_deploys.append({"definition_id": did, "label": ver, "class_flow": d.get("class_flow") is True})
    ref = dep.get("reference")
    plan_ref = None
    if isinstance(ref, dict) and ref.get("version"):
        did, ver = _text(ref.get("definition_id")), _text(ref.get("version"))
        if did != rt.defn.id:
            problems.append(_problem(f"배포 기준 흐름 {did}", f"이 포털의 기준 흐름은 「{rt.defn.id}」입니다"))
        elif not repo.get_proc_def(did, tenant, version=ver):
            problems.append(_problem(f"배포 기준 흐름 판본 {ver}", "이 PC에 등록되지 않은 판본입니다"))
        else:
            plan_ref = {"definition_id": did, "version": ver}

    if problems:
        raise BundleError(422, f"구성 파일에 맞지 않는 곳이 {len(problems)}개 있어 불러오지 않았습니다. {problems[0]['where']}: {problems[0]['reason']}",
                          problems=problems, needs_secrets=needs or None)
    if needs:
        raise BundleError(422, "비밀 값을 적어야 하는 도구 서버가 있습니다: " + ", ".join(f"{n['server']}({', '.join(s['label'] for s in n['slots'])})" for n in needs)
                          + ". 값을 적어 다시 불러오거나 그 서버만 건너뛰세요. 아무것도 바꾸지 않았습니다", needs_secrets=needs)
    case_tags = student_cases.validate_tags(bundle.get('case_tags', []), content)
    return {"mcp": plan_servers, "skills": plan_skills, "agents": plan_agents, "roles": plan_roles, "flows": plan_flows,
            "assignments": plan_maps, "deployments": plan_deploys, "reference": plan_ref, "skipped": skipped,
            "case_tags": [r for r in case_tags if r['kind'] != 'mcp_servers' or r['asset_id'] in {s['name'] for s in plan_servers}]}


# ---------------------------------------------------------------- 적용
def _apply(rt, base_loader, plan: dict, by: str, *, progress=progress_log.SILENT) -> list[dict]:
    """계획을 순서대로 적용한다. 실패하면 _StepFailed(어느 단계 · 무엇이 적용됐는지).
    progress: 진행 기록(STEPS 의 단계가 적혀 있어야 한다) — 단계가 시작 · 끝날 때 적는다(실패는 부른 쪽이 적는다)."""
    repo, tenant = rt.repo, rt.tenant_id
    applied: list[dict] = []
    current = {"step": None, "items": []}
    plan["version_map"] = {}

    def begin(step):
        current.update(step=step, items=[])
        progress.start(step)

    def done():
        applied.append({"step": current["step"], "label": STEP_LABEL[current["step"]], "count": len(current["items"]), "items": list(current["items"])})
        progress.done(current["step"], f"{len(current['items'])}건")

    try:
        begin("mcp")
        store = mcp_registry.store_for(repo)
        for n, s in enumerate(plan["mcp"], 1):
            progress.note("mcp", f"{s['name']} 서버에 연결해 검사하는 중 ({n}/{len(plan['mcp'])})")
            out = mcp_registry.register(store, tenant, s["body"], by)
            current["items"].append(f"{s['name']} (읽기 도구 {len(out['gate']['read_tools'])}개)")
        done()
        begin("skills")
        for s in plan["skills"]:                     # 되돌리기가 남긴 스킬(흐름이 쓰는 에이전트의 것)은 파일의 내용으로 고친다
            (A.create_skill(repo, tenant, s, by=by) if repo.get_skill(tenant, s["skill_name"]) is None else A.update_skill(repo, tenant, s["skill_name"], s, by=by))
            current["items"].append(s["skill_name"])
        done()
        begin("agents")
        for a in plan["agents"]:
            left = bool(repo.list_users([a["id"]], tenant))       # 되돌리기가 남긴 에이전트(흐름이 단계를 맡긴 것)는 파일의 내용으로 고친다
            f = A.agent_fields(repo, tenant, {**a["body"], "skills": a["skills"]}, self_id=a["id"])
            f.pop("skills")
            repo.write_agent({"id": a["id"], **f, "is_agent": True, "agent_type": "agent", "tenant_id": tenant, "origin": A.USER}, [], create=not left)
            for sk in a["skills"]:                   # 붙인 순서를 지킨다(실행 지시문의 스킬 순서)
                repo.link_skill(tenant, a["id"], sk, True)
            current["items"].append(a["body"]["name"])
        done()
        begin("roles")
        left = {u["id"] for u in A.user_roles(repo, tenant)}       # 되돌리기가 남긴 역할(포털 흐름 가져오기 밖에서 등록한 정의가 쓰는 역할)
        for r in plan["roles"]:
            if r["id"] in left:
                current["items"].append(f"{r['name']}(지우지 않고 남아 있던 역할)")
                continue
            A.create_role(repo, tenant, {"name": r["name"], "key": r["id"][len(ROLE_ID_PREFIX):], "kind": r["kind"]}, by=by)
            current["items"].append(r["name"])
        if plan["roles"]:
            A.sync_roles(rt)              # 다시 세운 역할을 지식 그래프의 Role 로(못 옮기면 주기 반복이 맞춘다 — 불러오기를 멈추지 않는다)
        done()
        begin("flows")
        fstore = FlowStore(repo, tenant)
        cat = bpmn_import.catalog(base_loader(rt), repo.list_users(None, tenant))
        for f in plan["flows"]:
            did = f["definition_id"]
            if fstore.is_protected(did):
                raise ValueError(f"「{did}」{particle(did, '은')} 기본 제공 흐름이 쓰는 이름입니다")
            for v in f["versions"]:
                fstore.save_draft(did, v["bpmn"], v["file_name"], v["mapping"])
                existing = [x["version"] for x in fstore.versions(did)]
                ctx = {"catalog": cat, "definition_id": did, "version": next_version(existing), "file_name": v["file_name"],
                       "xml_sha256": bpmn_import.xml_sha256(v["bpmn"]), "name": None}
                result = bpmn_import.check(bpmn_import.parse_bpmn(v["bpmn"]), v["mapping"], ctx)
                if not result["ok"]:
                    raise ValueError(f"흐름 「{did}」 판본 {v['version']}: {result['problems'][0]['reason']}")
                raw = fstore.register(result["definition"], v["bpmn"], v["file_name"])
                plan["version_map"][(did, v["label"])] = raw["version"]       # 파일 꼬리표 → 이 PC 가 매긴 번호(배포 · 대조가 쓴다)
                if v["sha"] and definition_hash(raw) != v["sha"]:
                    raise ValueError(f"흐름 「{did}」 판본 {v['label']}: 등록한 흐름이 파일과 다릅니다")
                current["items"].append(f"{raw.get('processDefinitionName') or did} 판본 {raw['version']}")
            if f["draft"]:
                fstore.save_draft(did, f["draft"]["bpmn"], f["draft"]["file_name"], f["draft"]["mapping"])
        done()
        begin("assignments")
        steps = {(s["definition_id"], s["activity_id"]): s for s in A.agent_activities(rt)} if plan["assignments"] else {}
        for m in plan["assignments"]:
            out = A.set_assignment(rt, m["definition_id"], m["activity_id"], m["agent_id"], by=by)
            st = steps.get((m["definition_id"], m["activity_id"])) or {}
            current["items"].append(f"{st.get('definition_name') or m['definition_id']} · {st.get('name') or m['activity_id']} → {out.get('name')}")
        done()
        begin("deployments")
        for d in plan["deployments"]:
            version = plan["version_map"][(d["definition_id"], d["label"])]
            rt.deploy_definition(d["definition_id"], version, by, "내 구성 파일 불러오기", class_flow=d["class_flow"])
            row = repo.get_proc_def(d["definition_id"], tenant, version=version) or {}
            current["items"].append(f"{row.get('name') or d['definition_id']} 판본 {version}, 다음 경보부터")
        if plan.get("reference"):
            r = plan["reference"]
            rt.deploy_definition(r["definition_id"], r["version"], by, "내 구성 파일 불러오기")
            current["items"].append(f"{r['definition_id']} 판본 {r['version']}")
        done()
        student_cases.Store(repo, tenant).replace(plan.get('case_tags', []))
    except Exception as e:  # noqa: BLE001 — 어느 단계 · 어느 항목에서 왜 실패했는지 그대로 올린다
        reason = getattr(e, "message", None) or getattr(e, "reason", None) or str(e)
        raise _StepFailed(current["step"], reason, applied, list(current["items"])) from e
    return applied


class _StepFailed(Exception):
    def __init__(self, step, reason, applied, partial):
        super().__init__(reason)
        self.step, self.reason, self.applied, self.partial = step, reason, applied, partial


def _comparable(content: dict) -> dict:
    """대조용: 출처 표시(origin)는 빼고, 비밀값 칸은 그대로(자리표시가 채워진 값으로)."""
    c = deepcopy(content)
    for s in c.get("mcp_servers") or []:
        s.pop("origin", None); s.pop("secrets", None)
    for d in (c.get("deployments") or {}).get("flows") or []:
        d.pop("patterns", None)
    return c


def _expected(bundle_content: dict, plan: dict) -> dict:
    """적용 뒤 내보내기가 돌려줘야 할 내용(건너뛴 서버 · 도구는 빼고, 비밀값은 넣은 값으로, 비어 있어도 되는 칸은 기본값으로)."""
    c = deepcopy(bundle_content)
    for key in CONTENT_KEYS:
        c.setdefault(key, {} if key == "deployments" else [])
    for s in c["skills"]:
        s["description"] = _text(s.get("description"))
    for a in c["agents"]:
        for k in ("role", "persona", "model", "work_rules"):
            a[k] = _text(a.get(k))
        a["skills"] = list(dict.fromkeys(csv_list(a.get("skills"))))
    c["roles"] = sorted(({"id": r["id"], "name": r["name"], "kind": r["kind"]} for r in plan["roles"]), key=lambda r: r["id"])   # 검증이 고른 값(종류 기본값 포함)
    numbers = plan.get("version_map") or {}                 # 파일 꼬리표 → 등록한 번호(_apply 가 채움)
    for f in c["flows"]:
        f.setdefault("draft", None)
        for v in f.setdefault("versions", []):
            v.setdefault("file_name", None)
            v["version"] = numbers.get((f.get("definition_id"), _text(v.get("version")).strip()), v.get("version"))
        if f["draft"]:
            f["draft"].setdefault("file_name", None)
    filled = {s["name"]: s["body"] for s in plan["mcp"]}
    c["mcp_servers"] = []
    for s in bundle_content.get("mcp_servers") or []:
        body = filled.get(s.get("name"))
        if body is None:
            continue
        item = server_item(s["name"], mcp_registry.entry_from_body(body), include_secrets=True)
        c["mcp_servers"].append(item)
    tools = {a["id"]: a["body"]["tools"] for a in plan["agents"]}
    for a in c.get("agents") or []:
        a["tools"] = tools.get(a.get("id"), a.get("tools"))
    for f in c.get("flows") or []:
        for v in f.get("versions") or []:
            v.setdefault("definition_sha256", None)
    dep = c.setdefault("deployments", {})
    dep.setdefault("flows", []); dep.setdefault("reference", None)
    for d in dep["flows"]:
        d["version"] = numbers.get((d.get("definition_id"), _text(d.get("version")).strip()), d.get("version"))
    return _comparable(c)


def _diff_paths(a, b, path="") -> list[str]:
    if type(a) is not type(b):
        return [path or "(전체)"]
    if isinstance(a, dict):
        out = []
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                out.append(f"{path}.{k}".lstrip("."))
            else:
                out += _diff_paths(a[k], b[k], f"{path}.{k}")
        return out
    if isinstance(a, list):
        if len(a) != len(b):
            return [f"{path} (개수 {len(a)} → {len(b)})".lstrip(".")]
        out = []
        for i, (x, y) in enumerate(zip(a, b)):
            out += _diff_paths(x, y, f"{path}[{i}]")
        return out
    return [] if a == b else [path.lstrip(".")]


CONTENT_WORDS = {"mcp_servers": "도구 서버", "skills": "스킬", "agents": "에이전트", "roles": "역할", "flows": "흐름",
                 "assignments": "단계 배정", "deployments": "배포"}


def _say(path: str) -> str:
    """'roles (개수 1 ≠ 0)' → '역할 (개수 1 ≠ 0)', 'agents[0].tools' → '에이전트[0].tools'."""
    m = re.match(r"^([a-z_]+)(.*)$", path)
    return (CONTENT_WORDS.get(m.group(1), m.group(1)) + m.group(2)) if m else path


def _verify(rt, base_loader, bundle_content: dict, plan: dict) -> list[str]:
    got = _comparable(export_bundle(rt, base_loader, include_secrets=True)["content"])
    want = _expected(bundle_content, plan)
    for f in want.get("flows") or []:                     # 해시가 없는 옛 파일은 등록된 해시를 그대로 받아들인다
        mine = next((x for x in got.get("flows") or [] if x["definition_id"] == f["definition_id"]), None)
        for i, v in enumerate(f.get("versions") or []):
            if v.get("definition_sha256") is None and mine and i < len(mine["versions"]):
                v["definition_sha256"] = mine["versions"][i]["definition_sha256"]
    labels = student_cases.Store(rt.repo, rt.tenant_id).rows()
    return [_say(p) for p in _diff_paths(want, got)] + ([] if labels == plan.get('case_tags', []) else ['사례 이름'])


IMPORT_HEAD = (("validate", "파일 검사"), CHECK_STEP, ("backup", "지금 구성 보관"))
VERIFY_STEP = ("verify", "파일과 같은지 확인")
RESTORE_STEP = ("restore", "불러오기 전 상태로 되돌리기")


def import_bundle(rt, base_loader, body: dict, *, audit=None, progress=progress_log.SILENT) -> dict:
    body = body if isinstance(body, dict) else {}
    bundle = body.get("bundle")
    from .inbox import actor_or_400
    by = actor_or_400(body.get("by"))[:60]
    if not _LOCK.acquire(blocking=False):
        raise BundleError(409, "다른 되돌리기나 불러오기가 진행 중입니다. 끝난 뒤 다시 하세요")
    try:
        progress.plan([*IMPORT_HEAD, *reset_plan(False), *STEPS, VERIFY_STEP])
        progress.start("validate")
        plan = validate(rt, base_loader, bundle, body.get("secrets"), bool(body.get("skip_missing_secrets")))
        progress.done("validate")
        progress.start("check")
        _refuse_if_busy(rt, "불러오지", keep_class=False)
        progress.done("check", "진행 중인 처리 건 없음")
        progress.start("backup")
        before = export_bundle(rt, base_loader, include_secrets=True)          # 실패하면 이 상태로 다시 세운다(응답에 싣지 않음)
        before_mcp = mcp_registry.snapshot(mcp_registry.store_for(rt.repo), rt.tenant_id)   # 저장소 행 그대로(검사 없이 다시 쓴다)
        before_rows = snapshot_rows(rt)
        progress.done("backup")
        try:
            try:
                reset_done = _reset_steps(rt, by, records=False, keep_class=False, progress=progress)
            except BundleError as e:
                raise _StepFailed("reset", e.reason, [], [d["label"] for d in e.extra.get("done") or []]) from e
            applied = _apply(rt, base_loader, plan, by, progress=progress)
            progress.start("verify")
            diff = _verify(rt, base_loader, bundle["content"], plan)
            if diff:
                raise _StepFailed("verify", "불러온 구성이 파일과 다릅니다: " + ", ".join(diff[:8]) + (" …" if len(diff) > 8 else ""),
                                  applied, [])
            progress.done("verify", "파일과 같음")
        except _StepFailed as e:
            progress.fail_running(e.reason)                       # 멈춘 단계(되돌리기 단계는 _reset_steps 가 이미 적었다)
            progress.plan([RESTORE_STEP])
            progress.start("restore")
            rolled_back, rollback_error = _restore(rt, base_loader, before, before_mcp, before_rows, by)
            if rolled_back:
                progress.done("restore", "불러오기 전과 같습니다")
            else:
                progress.fail("restore", rollback_error)
            failed_label = STEP_LABEL[e.step]
            applied_steps = {a["step"] for a in e.applied}
            not_applied = [{"step": s, "label": l} for s, l in STEPS if s not in applied_steps and s != e.step]
            if audit:
                audit("-", by, "CONFIG_IMPORT_FAILED", {"step": e.step, "reason": e.reason, "rolled_back": rolled_back})
            raise BundleError(422, f"구성 파일을 불러오다가 「{failed_label}」에서 멈췄습니다. 까닭: {e.reason}. "
                                   + ("불러오기 전 상태로 되돌려 놓았습니다." if rolled_back else f"불러오기 전 상태로 되돌리지 못했습니다. 까닭: {rollback_error}"),
                              failed_step=e.step, failed_label=failed_label, applied=e.applied,
                              partially_applied=e.partial, not_applied=not_applied,
                              rolled_back=rolled_back, rollback_error=rollback_error) from None
    finally:
        _LOCK.release()
    if audit:
        audit("-", by, "CONFIG_IMPORTED", {"applied": {a["step"]: a["count"] for a in applied}, "skipped": len(plan["skipped"])})
    total = sum(a["count"] for a in applied)
    return {"ok": True, "message": f"구성 파일을 불러왔습니다. {total}건을 넣었습니다" + (f"({len(plan['skipped'])}건 건너뜀)" if plan["skipped"] else ""),
            "reset": reset_done, "applied": applied, "skipped": plan["skipped"], "verified": True}


#: 되살릴 때 도로 쓰는 표와 그 표에서 학생이 만든 행 — 서로 가리키는 차례(가리켜지는 쪽 먼저)
_STUDENT_ROWS = (
    ("users", "t.origin = 'user'"), ("tenant_skills", "t.origin = 'user'"),
    ("agent_skills", "exists (select 1 from public.users u where u.id = t.user_id and u.origin = 'user') or exists (select 1 from public.tenant_skills s "
                     "where s.tenant_id = t.tenant_id and s.skill_name = t.skill_name and s.origin = 'user')"),
    ("role_members", "t.origin = 'user'"), ("proc_def_version", "t.origin = 'user'"), ("proc_def", "t.origin = 'user'"),
    ("proc_bpmn_draft", "true"), ("activity_agent_map", "true"), ("hyd_student_case_tags", "true"))


def snapshot_rows(rt) -> dict:
    """되돌리기 전 학생 구성의 저장소 행 그대로 {표: [행]}, 배포(오래된 것 먼저), 흐름을 지우면 숨는 처리 건."""
    with rt.repo._conn() as c:
        rows = {table: [r["row"] for r in c.execute(f"select to_jsonb(t) as row from public.{table} t where t.tenant_id = %s and ({mine})", (rt.tenant_id,)).fetchall()]
                for table, mine in _STUDENT_ROWS}
        cases = [r["proc_inst_id"] for r in c.execute("select proc_inst_id from bpm_proc_inst where tenant_id = %s and not is_deleted", (rt.tenant_id,)).fetchall()]
    heads = [h for h in reversed(rt.repo.deployed_heads(rt.tenant_id))]
    return {"rows": rows, "heads": heads, "cases": cases}


def put_back_rows(rt, saved: dict, by: str) -> None:
    """snapshot_rows 의 행을 도로 쓴다(되돌리기 뒤에 부른다). 배포는 기록까지 함께 남도록 배포 함수로 다시 올린다 — 경보는 마지막 기록이 배포인 흐름이 받는다."""
    repo, tenant = rt.repo, rt.tenant_id
    with repo._conn() as c, c.transaction():
        for table, _ in _STUDENT_ROWS:
            rows = [dict(r, prod_version=None, owner=None) for r in saved["rows"][table]] if table == "proc_def" else saved["rows"][table]
            c.execute(f"insert into public.{table} select * from jsonb_populate_recordset(null::public.{table}, %s) on conflict do nothing", (repo._Jsonb(rows),))
        c.execute("update bpm_proc_inst set is_deleted = false where tenant_id = %s and is_deleted and proc_inst_id = any(%s)", (tenant, saved["cases"]))
    for head in saved["heads"]:
        if repo.deployed_version(head["id"], tenant) != head["prod_version"]:
            repo.record_deployment(head["id"], head["prod_version"], tenant, action=head.get("last_action") or "deploy", actor=by,
                                   reason="구성 파일을 불러오지 못해 앞 상태로 되돌림", class_flow=bool(head.get("class_flow")))


def _restore(rt, base_loader, before: dict, before_mcp: dict, before_rows: dict, by: str) -> tuple[bool, str | None]:
    """불러오기 실패 → 지금 것을 되돌리고 보관한 행을 그대로 도로 쓴 뒤, 다시 읽은 구성이 불러오기 전과 같은지 본다."""
    try:
        _reset_steps(rt, by, records=False, keep_class=False)
        put_back_rows(rt, before_rows, by)
        mcp_registry.restore(mcp_registry.store_for(rt.repo), rt.tenant_id, before_mcp, by)
        A.sync_roles(rt)
        after = export_bundle(rt, base_loader, include_secrets=True)
        diff = _diff_paths(_comparable(before["content"]), _comparable(after["content"]))
        if diff:
            return False, "되살린 구성이 불러오기 전과 다릅니다: " + ", ".join(_say(p) for p in diff[:5])
        return True, None
    except BundleError as e:
        return False, e.reason
    except Exception as e:  # noqa: BLE001
        log.exception("config restore failed")
        return False, getattr(e, "reason", None) or str(e)


# ---------------------------------------------------------------- HTTP
def register(app, *, runtime_factory, audit=lambda *a, **k: None, base_loader=None):
    import asyncio

    from fastapi import HTTPException
    from fastapi.responses import JSONResponse

    if base_loader is None:
        from .flows_api import default_base_loader as base_loader

    def runtime():
        rt = runtime_factory()
        if rt is None:
            from .instances import NOT_READY      # 런타임 모듈 — 이 모듈이 먼저 읽혀도 순환 import 가 되지 않게 여기서
            raise HTTPException(503, NOT_READY)
        return rt

    async def run(fn):
        try:
            return await asyncio.get_running_loop().run_in_executor(None, fn)
        except BundleError as e:
            raise HTTPException(e.status, e.detail()) from e

    @app.get("/api/config/export")
    async def config_export(case: str | None = None):
        rt = runtime()
        def make():
            bundle = export_bundle(rt, base_loader)
            return student_cases.select_bundle(rt, bundle, case) if case is not None else bundle
        out = await run(make)
        stamp = out["created_at"][:16].replace(":", "").replace("-", "").replace("T", "-")
        return JSONResponse(out, headers={"Content-Disposition": f'attachment; filename="hyd-starter-{stamp}.json"'})

    student_cases.register(app, runtime, base_loader, run)

    def tracked(body, kind: str, work):
        return progress_log.tracked((body or {}).get("request_id"), kind, work)

    @app.post("/api/config/import")
    async def config_import(body: dict | None = None):
        rt = runtime()
        from .inbox import actor_or_400
        actor_or_400((body or {}).get("by"))               # 진행 기록을 열기 전에 — 담당자 없이 온 요청은 아무것도 시작하지 않는다
        return await run(tracked(body, "config_import", lambda p: import_bundle(rt, base_loader, body or {}, audit=audit, progress=p)))

    @app.post("/api/config/reset")
    async def config_reset(body: dict | None = None):
        rt = runtime()
        from .inbox import actor_or_400
        by = actor_or_400((body or {}).get("by"))[:60]
        locked = None
        policy = getattr(app.state, "course", None)            # 수업 경계 정본(course_policy) — 도구 서버를 만들 수 없는 단계면 지우지도 않는다
        if policy is not None:
            from .course_policy import AccessDenied
            try:
                policy.action("tool_servers.register")
            except AccessDenied as e:
                locked = str(e)
        return await run(tracked(body, "config_reset", lambda p: reset_all(rt, by=by, audit=audit, progress=p, servers_locked=locked)))
