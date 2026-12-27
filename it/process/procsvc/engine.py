"""Process-instance engine (pure logic) — the ProcessGPT completion semantics on a definition JSON.

Shapes and rules follow the product so the lecture can end with "this is what ProcessGPT productises"
(sources: uengine-oss process-gpt-completion polling_service/{process_definition,workitem_processor,database}.py):

  definition   it/process/definitions/*.json — activities[id,name,type,role,agent,agentMode,orchestration,tool,instruction,
               inputData,outputData,checkpoints,attachedEvents,duration], events, gateways, sequences[source,target,condition,
               properties{default,priority}], roles[name,endpoint,resolutionRule], data[name,type,description]
               실행하는 활동 종류는 userTask · manualTask(사람, agentMode 가 있으면 에이전트)와 serviceTask(process 가 실행) 셋이다.
  instance     bpm_proc_inst row — status RUNNING from creation, role_bindings from the roles, variables_data as the product's
               list [{key, name, value}], current_activity_ids, participants
  work item    todolist row — one per activity, created TODO for every reachable activity when the instance starts
               (예정 업무, upsert_todo_workitems), flipped to IN_PROGRESS when the flow reaches it (upsert_next_workitems),
               SUBMITTED when a person / the agent worker / a service turns it in, DONE when the engine has created the
               next work items (upsert_completed_workitem), CANCELLED for the branch not taken, PENDING when the
               outgoing conditions are not met (run_completed_determination). Boundary timers are work items too
               (inject_boundary_events_as_next) with a due_date the housekeeping loop fires.

Gateway conditions are small boolean expressions over the instance variables, evaluated by a whitelisted AST walker
(the product's conditionFunction eval with restricted builtins; natural-language conditions judged by an LLM are
deliberately not supported here — decisions stay deterministic).

시간 규칙(이 파일이 정본 — 다른 모듈은 가리키기만 한다): 경계 타이머는 그 타이머가 감싼 일의 시계로 잰다(timer_scale).
  사람 단계 · 에이전트 단계 · IT 시스템 단계(명령 ACK · 작업지시 · 발주 · 메일 · 결과 보고) — 벽시계(사람이 읽고 고르는 시간, AI · 업무 시스템이
  실제로 걸리는 시간). 재관측 · 시운전 — 배속(TIME_SCALE, 가상 설비 시간). 기다리는 부품(시간 대기 · 입고 확인 · 정비 수행) — 배속 × 수업
  압축(PROCESS_WAIT_COMPRESSION, configure_wait_compression).
  배속과 압축은 가상 설비 · 모의 업무 시스템을 다루는 처리 건에만 건다(plant_case — 처리 건의 설비가 가상 설비 셋 중 하나). 그 밖의 설비 ·
  시스템(학생 현장 — 실설비 · 학생 시스템, 설비 없는 처리 건)을 다루는 처리 건은 모든 대기 · 타이머가 벽시계다: 그 현장의 「30분 뒤 다시
  읽기」는 실제 30분 뒤다(압축하면 0.25초 뒤에 읽어 조치 효과가 아직 없는 값으로 판정했다).
  값은 compose.yaml 한 곳: 배속 20 × 압축 360 = 7200배 — 업무 시간 하루가 벽시계 12초다(납기 5일 = 1분, 납기 초과 타이머 6일 = 72초,
  예정된 정비 시간까지 9시간 = 4.5초). 학생이 「발주 중」을 보고 바깥 사건([공급사 납기 지연])을 넣어 볼 만큼만 기다리게 한 값이다.
"""
from __future__ import annotations

from hydcommon.words import particle
import ast
import json
import re
import uuid
from copy import deepcopy
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

USER_TYPES = {"userTask", "manualTask"}
SERVICE_TYPES = {"serviceTask"}
# A116 (r14 B5, ProcessGPT shape): an agent activity is a userTask carrying agentMode DRAFT|COMPLETE (+ orchestration), the
# way the product's designer (GPTUserTaskPanel) and polling service (database.determine_agent_mode) read it.
AGENT_MODES = ("DRAFT", "COMPLETE")
AGENT_ORCH = "cliagents"              # the only agent orchestration HYD executes (the product defaults to crewai-deep-research)
NO_MODE = (None, "", "none", "None", "null")


def agent_mode_of(activity: dict) -> str | None:
    mode = str(activity.get("agentMode") or "").upper()
    return mode if mode in AGENT_MODES else None


def is_agent(activity: dict) -> bool:
    return activity.get("type") in USER_TYPES and agent_mode_of(activity) is not None


def is_human(activity: dict) -> bool:
    return activity.get("type") in USER_TYPES and agent_mode_of(activity) is None


TERMINAL_STATUSES = {"DONE", "CANCELLED"}
LIVE_STATUSES = {"IN_PROGRESS", "SUBMITTED", "PENDING"}
STATUS_WORDS = {"DONE": "끝났습니다", "CANCELLED": "취소됐습니다"}       # 끝난 단계를 다시 제출 · 발화할 때 거절 문장
PROCESS_ORCH = "hyd-process"          # service tasks the process service executes itself
SYSTEM_USER = "sys:process"           # performer of event work items (the product writes nextUserEmail="system")
# C2 (확정 TODO C): 기다리는 부품(시간 대기 · 입고 확인 · 정비 수행)은 업무 시간(예정된 정비 시간까지 몇 시간, 납기 며칠)을 기다린다.
# 배속(TIME_SCALE)만으로는 20배속에서도 납기 5일이 6시간이라 수업에서 볼 수 없으므로, 그 부품과 그 부품에 붙은 경계 타이머에만 수업용 압축
# 배율을 한 번 더 곱한다. 값은 instance_mode.build 가 PROCESS_WAIT_COMPRESSION 으로 정한다. 부품 tool 이름의 주인은 effect_parts 다.
#: 가상 설비 시간을 재는 시스템 단계 — 그 단계에 붙은 타이머는 배속(TIME_SCALE)으로 잰다(재관측 창 · 시운전 안정 시간과 같은 시계)
VIRTUAL_TIME_TOOLS = ("incident:reobserve", "plant:test-run")
_WAIT_COMPRESSION = [1.0]


def configure_wait_compression(factor: float) -> float:
    """수업용 대기 압축 배율(1 이상)을 정한다. 돌려준 값이 이후 기다리는 부품 · 그 경계 타이머에 쓰인다."""
    value = float(factor)
    if not value >= 1.0 or value != value or value == float("inf"):
        raise ValueError("대기 압축 배율은 1 이상의 유한한 수여야 합니다")
    _WAIT_COMPRESSION[0] = value
    return value


def wait_compression() -> float:
    return _WAIT_COMPRESSION[0]


def wait_tools() -> tuple[str, ...]:
    """기다리는 부품의 tool(시간 대기 · 입고 확인 · 정비 수행) — 이름은 effect_parts 가 갖는다(effect_parts 가 이 모듈을 가져오므로 늦게 읽는다)."""
    from . import effect_parts
    return (effect_parts.WAIT_TOOL, effect_parts.GR_TOOL, effect_parts.RESTORE_TOOL)


def plant_case(inst: dict) -> bool:
    """이 처리 건이 가상 설비 · 모의 업무 시스템을 다루는가 — 처리 건의 설비(asset 값)가 가상 설비 셋(hydcommon.topics.ASSETS) 중 하나.
    배속 · 수업 압축을 거는지 가르는 한 곳이다(머리말 「시간 규칙」). 가상 설비 전용 단계(PLANT_ONLY_TOOLS)를 할 수 있는지도 이것으로 가른다."""
    from hydcommon.topics import ASSETS
    return variables(inst).get("asset") in ASSETS


#: 가상 설비 전용 시스템 단계(tool → 단계 이름, 하는 일). 정비 수행은 설비 시뮬레이터의 결함 상태를 되돌리고, 시운전 확인 · 효과 확인은 가상 설비
#: 시계열의 값을 읽는다 — 설비가 가상 설비가 아닌 처리 건(학생 현장)에서는 할 일이 없어, 전에는 엉뚱한 까닭으로 실패하거나(정비 수행 → 설비
#: 시뮬레이터에 없는 설비 → 「설비 시뮬레이터에 정비 복구를 요청하지 못했습니다 — 시작.bat …」) 값 없음을 「미달」로 판정했다(시운전 확인).
#: 흐름 가져오기(bpmn_import.plant_only_problems)와 실행(instances._run_service)이 이 표 하나로 막는다. tool 이름의 주인은 effect_parts ·
#: 기준 정의 부품이다(VIRTUAL_TIME_TOOLS 와 같이 이름만 적는다).
PLANT_ONLY_TOOLS = {"plant:restore": ("정비 수행", "가상 설비의 결함 상태를 되돌리는"),
                    "plant:test-run": ("시운전 확인", "가상 설비 시계열의 태그 값을 읽어 판정하는"),
                    "incident:reobserve": ("효과 확인", "가상 설비 시계열의 회복 기준 값으로 회복을 재는")}
#: 학생 현장에서 같은 일을 하는 길 — 가져오기 · 실행의 거절 문장이 같은 말로 끝난다
PLANT_ONLY_INSTEAD = ("내 설비 · 시스템의 정비와 확인은 그 시스템을 부르는 「승인 뒤 MCP 호출」 단계로 그리세요"
                      "(값을 읽어 확인하는 단계는 읽기 확인)")


def plant_only_words(tool: str) -> str:
    """가상 설비 전용 단계 하나의 머리 문장 — 「정비 수행은 가상 설비의 결함 상태를 되돌리는 단계라 가상 설비(HYD-01 · …)의 처리 건에서만 합니다」."""
    from hydcommon.topics import ASSETS
    name, does = PLANT_ONLY_TOOLS[tool]
    return f"{name}{particle(name, '은')} {does} 단계라 가상 설비({' · '.join(ASSETS)})의 처리 건에서만 합니다"


def plant_only_refusal(tool: str | None, inst: dict) -> str | None:
    """이 처리 건에서 그 시스템 단계를 할 수 없는 까닭(가상 설비 전용 단계인데 처리 건의 설비가 가상 설비가 아니다) — 할 수 있으면 None."""
    if tool not in PLANT_ONLY_TOOLS or plant_case(inst):
        return None
    asset = variables(inst).get("asset")
    where = (f"이 처리 건의 설비 {asset}{particle(str(asset), '은')} 가상 설비가 아닙니다" if asset not in (None, "")
             else "이 처리 건에는 설비 값(asset)이 없습니다")
    return f"{plant_only_words(tool)}. {where}"


def timer_scale(activity: dict | None, time_scale: float, *, plant: bool) -> float:
    """경계 타이머의 배율 = 그 타이머가 감싼 일의 시계(머리말 「시간 규칙」): 기다리는 부품은 배속 × 수업 압축, 재관측 · 시운전은 배속,
    그 밖(사람 · 에이전트 · IT 시스템 단계)은 1(벽시계). 전에는 에이전트 · 시스템 단계 타이머에 배속을 곱해 PT10M 이 벽시계 30초가 됐다
    — 벽시계로 일하는 AI · ACK 30초 명령 단계가 일을 끝내기 전에 끊겼다(P1-12). plant = plant_case(그 처리 건) — 아니면 모두 1(벽시계)."""
    tool = (activity or {}).get("tool")
    if not plant:
        return 1.0
    if tool in wait_tools():
        return max(1.0, time_scale) * wait_compression()
    if tool in VIRTUAL_TIME_TOOLS:
        return time_scale
    return 1.0


def now_iso(now: datetime | None = None) -> str:
    return (now or datetime.now(timezone.utc)).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


# ---------------------------------------------------------------- definition
@dataclass
class Definition:
    raw: dict
    id: str
    name: str
    activities: dict[str, dict] = field(default_factory=dict)
    events: dict[str, dict] = field(default_factory=dict)
    gateways: dict[str, dict] = field(default_factory=dict)
    roles: dict[str, dict] = field(default_factory=dict)
    data: dict[str, dict] = field(default_factory=dict)
    sequences: list[dict] = field(default_factory=list)

    @classmethod
    def from_dict(cls, d: dict) -> "Definition":
        defn = cls(raw=d, id=d["processDefinitionId"], name=d.get("processDefinitionName", d["processDefinitionId"]))
        defn.activities = {a["id"]: a for a in d.get("activities", [])}
        defn.events = {e["id"]: e for e in d.get("events", [])}
        defn.gateways = {g["id"]: g for g in d.get("gateways", [])}
        defn.roles = {r["name"]: r for r in d.get("roles", [])}
        defn.data = {v["name"]: v for v in d.get("data", [])}
        defn.sequences = list(d.get("sequences", []))
        defn.validate()
        return defn

    @classmethod
    def load(cls, path: str | Path) -> "Definition":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))

    # ---- structure
    def validate(self) -> None:
        nodes = set(self.activities) | set(self.events) | set(self.gateways)
        for s in self.sequences:
            for end in ("source", "target"):
                if s[end] not in nodes:
                    raise ValueError(f"연결 {s.get('id')}{particle(s.get('id'), '이')} 정의에 없는 요소 {s[end]}{particle(s[end], '을')} 가리킵니다")
        if len(self.start_events()) != 1:
            raise ValueError(f"시작 이벤트는 하나여야 합니다(지금 {len(self.start_events())}개)")
        for a in self.activities.values():
            if a.get("role") and a["role"] not in self.roles:
                raise ValueError(f"단계 {a['id']}의 담당 역할 {a['role']!r}{particle(a['role'], '이')} 정의의 역할(roles)에 없습니다")
            # A143 (remaining-sweep 17, R13 C03): subProcess/callActivity 등 실행 갈래가 없는 종류는 파일을 바로 읽을 때(Definition.load)도
            # 등록 경로와 같이 거절한다.
            if a.get("type") not in USER_TYPES | SERVICE_TYPES:
                raise ValueError(f"단계 {a['id']}의 종류 {a.get('type')!r}{particle(a.get('type'), '은')} 실행하지 않습니다. 사람 · 에이전트 단계는 userTask "
                                 "(에이전트는 agentMode DRAFT/COMPLETE), 시스템 단계는 serviceTask로 쓰세요")
            for ev_id in a.get("attachedEvents") or []:
                if ev_id not in self.events:
                    raise ValueError(f"단계 {a['id']}에 붙인 이벤트 {ev_id}{particle(ev_id, '이')} 정의에 없습니다")
        for s in self.sequences:
            if s.get("condition"):
                compile_condition(s["condition"])           # fail at load time, not at runtime

    def start_events(self) -> list[dict]:
        return [e for e in self.events.values() if e.get("type") == "startEvent"]

    def node_kind(self, node_id: str) -> str:
        if node_id in self.activities:
            return "activity"
        if node_id in self.gateways:
            return "gateway"
        if node_id in self.events:
            return "event"
        raise KeyError(node_id)

    def outgoing(self, node_id: str) -> list[dict]:
        return [s for s in self.sequences if s["source"] == node_id]

    def incoming(self, node_id: str) -> list[dict]:
        return [s for s in self.sequences if s["target"] == node_id]

    def attached_events(self, activity_id: str) -> list[dict]:
        """Boundary events of an activity — the product keeps the list on the activity (attachedEvents); the event's
        own attachedTo is accepted too so either spelling works."""
        ids = list(self.activities.get(activity_id, {}).get("attachedEvents") or [])
        ids += [e["id"] for e in self.events.values() if e.get("type") == "boundaryEvent" and e.get("attachedTo") == activity_id and e["id"] not in ids]
        return [self.events[i] for i in ids]

    def attached_activity(self, event_id: str) -> dict | None:
        for a in self.activities.values():
            if event_id in (a.get("attachedEvents") or []):
                return a
        ev = self.events.get(event_id) or {}
        return self.activities.get(ev.get("attachedTo") or "")

    def role_binding(self, role_name: str | None) -> dict | None:
        r = self.roles.get(role_name or "")
        return {"name": r["name"], "endpoint": r.get("endpoint"), "resolutionRule": r.get("resolutionRule")} if r else None

    def role_endpoint(self, role_name: str | None) -> str | None:
        r = self.roles.get(role_name or "")
        return r.get("endpoint") if r else None

    def downstream_activities(self, from_node: str) -> list[str]:
        """Every activity reachable from a node following all branches (the product's find_all_downstream_activities)."""
        out, seen, queue = [], set(), [s["target"] for s in self.outgoing(from_node)]
        while queue:
            n = queue.pop(0)
            if n in seen:
                continue
            seen.add(n)
            if n in self.activities and n not in out:
                out.append(n)
            if n in self.events and self.events[n].get("type") == "endEvent":
                continue
            queue += [s["target"] for s in self.outgoing(n)]
        return out


# ---------------------------------------------------------------- conditions
_ALLOWED = (ast.Expression, ast.BoolOp, ast.UnaryOp, ast.Compare, ast.Name, ast.Constant, ast.Load,
            ast.And, ast.Or, ast.Not, ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.In, ast.NotIn, ast.Is, ast.IsNot,
            ast.List, ast.Tuple)


def compile_condition(expr: str) -> ast.Expression:
    """Parse a sequence condition and refuse anything but comparisons of variables and literals."""
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as e:
        raise ValueError(f"분기 조건 {expr!r}{particle(expr, '을')} 읽을 수 없습니다({e.msg}, {e.offset}번째 글자). 「값 비교 연산 값」 꼴로 쓰세요") from e
    for node in ast.walk(tree):
        if not isinstance(node, _ALLOWED):
            raise ValueError(f"분기 조건 {expr!r}에는 값 · 비교(== != < <= > >= in) · and · or · not만 쓸 수 있습니다 "
                             f"(쓸 수 없는 부분: {_NODE_WORDS.get(type(node).__name__, type(node).__name__)})")
    return tree


#: 조건에 쓸 수 없는 식의 종류 → 학생이 읽는 이름(compile_condition 거절 문장)
_NODE_WORDS = {"Call": "함수 호출", "Attribute": "점(.)으로 안쪽 값 읽기", "Subscript": "대괄호 []로 값 꺼내기",
               "BinOp": "계산(+ - * /)", "Lambda": "함수 정의", "Dict": "사전 {}", "Set": "집합 {}", "IfExp": "조건식(… if … else …)",
               "ListComp": "목록 만들기", "NamedExpr": "대입(:=)"}


class ConditionTypeError(ValueError):
    """분기 조건이 값의 자료형과 맞지 않는 비교를 했다(예: 글 값 '75' > 70). 등록 검사가 선언한 자료형으로 먼저 막고, 실행 중 값이 선언과
    다르면 이 오류가 그 흐름 선 · 조건 · 값을 말한다(전에는 TypeError 로 사람 제출이 500 이 되고 값이 사라졌다 — P1-03)."""


def eval_condition(expr: str, variables: dict) -> bool:
    """조건 하나를 판정한다. 자료형이 맞지 않는 비교(글 < 수, 수 in 수 …)는 ConditionTypeError(어느 비교 · 어느 값)."""
    tree = compile_condition(expr)

    def compare(op, a, b):
        try:
            return op(a, b)
        except TypeError:
            raise ConditionTypeError(f"분기 조건 {expr!r}의 비교에 쓴 값의 자료형이 맞지 않습니다: {a!r}({type(a).__name__}) · "
                                     f"{b!r}({type(b).__name__})") from None

    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant):
            return n.value
        if isinstance(n, ast.Name):
            return variables.get(n.id)
        if isinstance(n, (ast.List, ast.Tuple)):
            return [ev(x) for x in n.elts]
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.Not):
            return not ev(n.operand)
        if isinstance(n, ast.BoolOp):
            vals = [ev(v) for v in n.values]
            return all(vals) if isinstance(n.op, ast.And) else any(vals)
        if isinstance(n, ast.Compare):
            left = ev(n.left)
            for op, comp in zip(n.ops, n.comparators):
                right = ev(comp)
                ok = compare({ast.Eq: lambda a, b: a == b, ast.NotEq: lambda a, b: a != b,
                              ast.Lt: lambda a, b: a is not None and b is not None and a < b,
                              ast.LtE: lambda a, b: a is not None and b is not None and a <= b,
                              ast.Gt: lambda a, b: a is not None and b is not None and a > b,
                              ast.GtE: lambda a, b: a is not None and b is not None and a >= b,
                              ast.In: lambda a, b: b is not None and a in b, ast.NotIn: lambda a, b: b is None or a not in b,
                              ast.Is: lambda a, b: a is b, ast.IsNot: lambda a, b: a is not b}[type(op)], left, right)
                if not ok:
                    return False
                left = right
            return True
        raise ValueError(f"분기 조건 {expr!r}에서 판정할 수 없는 부분이 있습니다({type(n).__name__})")
    return bool(ev(tree))


_ISO_DURATION = re.compile(r"^P(?:(?P<d>\d+)D)?(?:T(?:(?P<h>\d+)H)?(?:(?P<m>\d+)M)?(?:(?P<s>\d+)S)?)?$")


def iso_duration_seconds(text: str) -> float:
    m = _ISO_DURATION.match(text or "")
    if not m:
        raise ValueError(f"시간 길이 {text!r}{particle(text, '을')} 읽을 수 없습니다. ISO-8601 꼴(예: PT10M = 10분, P1DT2H = 1일 2시간)로 쓰세요")
    g = {k: int(v or 0) for k, v in m.groupdict().items()}
    return g["d"] * 86400 + g["h"] * 3600 + g["m"] * 60 + g["s"]


def sequence_properties(seq: dict) -> dict:
    """흐름 선의 properties(default · priority). 깨진 JSON 은 조용히 빈 값으로 바꾸지 않는다(A-11) — 그 선 id 를 붙인 오류로 실패한다
    (등록 검사 · 흐름 가져오기 · 그래프 반영이 모두 이 함수 하나를 쓴다)."""
    p = seq.get("properties")
    if p is None:
        return {}
    if isinstance(p, str):
        try:
            p = json.loads(p)
        except json.JSONDecodeError as e:
            raise ValueError(f"흐름 선 {seq.get('id') or '(id 없음)'}의 properties가 올바른 JSON이 아닙니다: {e.msg}") from e
    if not isinstance(p, dict):
        raise ValueError(f"흐름 선 {seq.get('id') or '(id 없음)'}의 properties는 객체여야 합니다")
    return p



# ---------------------------------------------------------------- variables (product shape: list of {key, name, value})
def variables(inst: dict) -> dict:
    return {v["key"]: v.get("value") for v in (inst.get("variables_data") or []) if isinstance(v, dict) and "key" in v}


def set_variables(defn: Definition, inst: dict, values: dict, *, source: dict | None = None) -> None:
    """Merge values into variables_data by key (the product's _update_process_variables)."""
    rows = inst.setdefault("variables_data", [])
    for key, value in values.items():
        inst.setdefault('variable_sources', {})[key] = deepcopy(source or {'kind': 'runtime'})
        name = (defn.data.get(key) or {}).get("description") or key
        for row in rows:
            if row.get("key") == key:
                row["value"], row["name"] = value, row.get("name") or name
                break
        else:
            rows.append({"key": key, "name": name, "value": value})


def clear_variables(inst: dict, keys) -> None:
    """처리 건 값을 지운다 — 반려했거나 흐름이 다시 판단으로 돌아가 앞 승인 · 앞 결과가 지금 사실이 아닐 때. 빈 값으로 덮지 않는다: 빈 값은 「누가 비웠는지
    모르는 값」으로 남아 그 처리 건의 다시 수행을 막았다."""
    gone = set(keys)
    inst['variables_data'] = [v for v in inst.get('variables_data') or [] if v.get('key') not in gone]
    for key in gone:
        (inst.get('variable_sources') or {}).pop(key, None)


# ---------------------------------------------------------------- instances and work items
def new_instance_id(def_id: str) -> str:
    return f"{def_id}.{uuid.uuid4()}"


def new_instance(defn: Definition, values: dict, name: str | None = None, now: datetime | None = None,
                 tenant_id: str = "hyd", root: str | None = None) -> dict:
    """bpm_proc_inst row. RUNNING from creation (the product's _create_or_get_process_instance)."""
    iid = new_instance_id(defn.id)
    inst = {"proc_inst_id": iid, "proc_def_id": defn.id, "proc_inst_name": name or f"{defn.name} {values.get('asset', '')}".strip(),
            "status": "RUNNING", "variables_data": [], "current_activity_ids": [], "participants": [],
            "role_bindings": [b for b in (defn.role_binding(r) for r in defn.roles) if b],
            "root_proc_inst_id": root or iid, "parent_proc_inst_id": None, "execution_scope": None, "tenant_id": tenant_id,
            "proc_def_version": defn.raw.get("version"), "version": defn.raw.get("version"), "version_tag": None,
            "start_date": now_iso(now), "end_date": None, "due_date": None, "end_event": None,
            "initial_variables": deepcopy(values), "variable_sources": {}, "rework_generation": 0,
            "flow_state": {"end_arrivals": []}}
    set_variables(defn, inst, deepcopy(values), source={'kind': 'input'})
    return inst


def instance_binding(defn: Definition, inst: dict | None, role_name: str | None) -> dict | None:
    """B5: the instance's role binding wins over the definition's default (ProcessGPT keeps role_bindings per instance).
    new_instance copies the definition's bindings, so this is the definition's binding unless the start chose another
    performer for a role (start_definition(role_endpoints=…), e.g. the agent a person picked to answer a question)."""
    for b in (inst or {}).get("role_bindings") or []:
        if isinstance(b, dict) and b.get("name") == role_name and b.get("endpoint"):
            return {"name": b["name"], "endpoint": b["endpoint"], "resolutionRule": b.get("resolutionRule")}
    return defn.role_binding(role_name)


#: 작업 행 지시(query)의 꼴: 지시 글 → 「\n\n[InputData]\n」 + 입력 JSON 한 줄(입력이 있을 때) → 「\n\n[ConditionData]\n」 + 조건 값 JSON 한 줄
#: (재작업 계획의 조건이 있을 때 — dependency_schedule). 붙이는 곳은 reach 한 곳, 읽는 곳은 query_parts 한 곳이다.
INPUT_MARK, CONDITION_MARK = '[InputData]', '[ConditionData]'


def query_parts(query: str) -> tuple[str, dict | None, dict | None]:
    """작업 행 지시의 세 부분 → (지시 글, [InputData] 값, [ConditionData] 값 — 없는 부분은 None). 워커의 지시(worker/prompt.input_files)와
    재생의 작업 기록(worker/ai_replay._task_context)이 이것만 쓴다 — 전에는 워커가 [InputData] 뒤를 통째로 JSON 하나로 읽어, 조건 값이 붙은
    단계(다시 수행의 재작업 계획)는 「Extra data」로 늘 실패했다(2026-11-24 검토). 꼴에 맞지 않으면 그 자리를 대며 ValueError."""
    decoder = json.JSONDecoder()
    head, mark, rest = query.partition(INPUT_MARK)
    inputs = None
    if mark:
        rest = rest.lstrip()
        inputs, end = decoder.raw_decode(rest)
        rest = rest[end:].strip()
    else:
        head, mark, rest = query.partition(CONDITION_MARK)
        rest = (CONDITION_MARK + rest).strip() if mark else ''
    condition = None
    if rest:
        if not rest.startswith(CONDITION_MARK):
            raise ValueError(f'작업 지시의 {INPUT_MARK} 값 뒤에 모르는 글이 있습니다: {rest[:80]!r}')
        rest = rest[len(CONDITION_MARK):].lstrip()
        condition, end = decoder.raw_decode(rest)
        if rest[end:].strip():
            raise ValueError(f'작업 지시의 {CONDITION_MARK} 값 뒤에 모르는 글이 있습니다: {rest[end:].strip()[:80]!r}')
    return head.rstrip(), inputs, condition


def _query_text(activity: dict) -> str:
    """The product's query column: [Description] + [Instruction] (the agent's brief); [InputData] is appended when reached."""
    parts = []
    if activity.get("description"):
        parts.append(f"[Description]\n{activity['description']}\n")
    if activity.get("instruction"):
        parts.append(f"[Instruction]\n{activity['instruction']}\n")
    return "\n".join(parts)


def new_workitem(defn: Definition, inst: dict, activity: dict, now: datetime | None = None, status: str = "TODO") -> dict:
    """todolist row for one activity, TODO (예정 업무) unless told otherwise. agent_mode: COMPLETE/DRAFT for agents, NULL for people."""
    is_user = is_human(activity)
    binding = instance_binding(defn, inst, activity.get("role"))
    default = defn.role_binding(activity.get("role"))
    if not is_user and activity.get("agent") and (binding is None or default is None or binding.get("endpoint") == default.get("endpoint")):
        # C3: 흐름 가져오기가 task 에 고른 에이전트(시나리오 에이전트 — 자기 SKILL · MCP 서버)를 담당자로 둔다. 역할 기본 담당(sys:agent)으로
        # 두면 워커가 그 행의 담당자 프로필(context.agent_profile)을 읽어 기본 에이전트의 도구로 돈다(라이브 B · C 에서 확인).
        # 처리 건을 시작할 때 그 역할의 담당을 따로 고른 경우(B5 role_endpoints, 예: 질문에 답할 에이전트)는 그 선택이 이긴다.
        binding = {"name": activity.get("role"), "endpoint": activity["agent"], "resolutionRule": "activity.agent"}
    agent_mode = agent_mode_of(activity)
    orch = activity.get("orchestration")
    if orch in NO_MODE:
        orch = None if is_user else (AGENT_ORCH if agent_mode else (PROCESS_ORCH if activity.get("type") in SERVICE_TYPES else None))
    tool = activity.get("tool")          # 등록 검사가 사람 · 에이전트 단계(formHandler:<폼>) · 시스템 단계(서비스 tool) 모두에 tool 을 요구한다
    return {"id": str(uuid.uuid4()), "proc_inst_id": inst["proc_inst_id"], "root_proc_inst_id": inst.get("root_proc_inst_id"),
            "proc_def_id": defn.id, "activity_id": activity["id"], "activity_name": activity.get("name"),
            "status": status, "user_id": binding.get("endpoint") if binding else None, "username": activity.get("role"),
            "assignees": [binding] if binding else [], "tool": tool, "description": activity.get("description") or activity.get("instruction"),
            "query": _query_text(activity), "agent_mode": agent_mode, "agent_orch": orch,
            "duration": activity.get("duration"), "output": None, "draft": None, "draft_status": None, "log": None, "retry": 0,
            "consumer": None, "reference_ids": [], "gateway_decisions": None, "tenant_id": inst.get("tenant_id", "hyd"),
            "version": defn.raw.get("version"), "start_date": now_iso(now), "end_date": None, "due_date": None, "execution_scope": None,
            "generation": inst.get('rework_generation', 0), "rework_count": 0,
            "rework_request_id": inst.get('rework_request_id')}


def new_event_workitem(defn: Definition, inst: dict, event: dict, now: datetime | None = None, time_scale: float = 1.0) -> dict:
    """A boundary/intermediate event as a work item (the product injects attached events into nextActivities, user 'system').
    A timer event carries its due_date; the housekeeping loop fires it."""
    due = None
    if event.get("eventDefinition") == "timer" and event.get("timer"):
        secs = iso_duration_seconds(event["timer"]) / max(1.0, time_scale)
        due = now_iso((now or datetime.now(timezone.utc)) + timedelta(seconds=secs))
    return {"id": str(uuid.uuid4()), "proc_inst_id": inst["proc_inst_id"], "root_proc_inst_id": inst.get("root_proc_inst_id"),
            "proc_def_id": defn.id, "activity_id": event["id"], "activity_name": event.get("name"), "status": "IN_PROGRESS",
            "user_id": SYSTEM_USER, "username": "system", "assignees": [], "tool": None, "description": event.get("description"),
            "query": None, "agent_mode": None, "agent_orch": PROCESS_ORCH, "duration": None, "output": None, "draft": None,
            "draft_status": None, "log": None, "retry": 0, "consumer": None, "reference_ids": [], "gateway_decisions": None,
            "tenant_id": inst.get("tenant_id", "hyd"), "version": defn.raw.get("version"), "start_date": now_iso(now), "end_date": None,
            "due_date": due, "execution_scope": None, "generation": inst.get('rework_generation', 0),
            "rework_request_id": inst.get('rework_request_id')}


@dataclass
class Advance:
    """What one engine step did: rows to insert, rows to update, and the instance's new state."""
    created: list[dict] = field(default_factory=list)       # new rows (event work items)
    updated: list[dict] = field(default_factory=list)       # existing rows whose status changed (TODO→IN_PROGRESS, CANCELLED, DONE …)
    reached: list[dict] = field(default_factory=list)       # the rows the flow arrived at (subset of created+updated)
    ended: str | None = None                                 # end event id if the instance finished
    visited: list[str] = field(default_factory=list)        # gateways/events passed, for the log
    pending: bool = False                                    # the completed item could not proceed (conditions not met)
    waiting_joins: list[str] = field(default_factory=list)  # A100: parallel joins this path arrived at that still wait for other paths


def workitem_order(row: dict) -> tuple:
    """같은 단계 행의 앞뒤: 세대 → 시작 시각. 같은 세대에서 다시 들어간 단계의 새 행은 옛 행보다 늦게 시작한다(_later — 한 전이 사슬이 같은
    시각을 넘겨도 순서가 갈리지 않게, P1-32)."""
    return (int(row.get('generation') or 0), row.get('start_date') or '')


def _later(previous: dict | None, row: dict) -> None:
    """row 가 같은 단계 · 같은 세대의 previous 뒤에 들어갔다 — 시작 시각이 같거나 앞서면 previous 의 시각 + 1밀리초로 둔다(단조 증가).
    시스템 단계 사슬(서비스 → 서비스 → 다시 같은 단계)이 폴링 한 번의 시각을 그대로 넘겨 두 행의 시작이 같아지면, DB 순서에 따라 옛 행을
    「마지막」으로 읽어 같은 단계를 또 만들거나 합류를 잘못 판정했다."""
    if not previous or int(previous.get('generation') or 0) != int(row.get('generation') or 0):
        return
    before, mine = previous.get('start_date') or '', row.get('start_date') or ''
    if mine <= before:
        row['start_date'] = now_iso(datetime.fromisoformat(before.replace('Z', '+00:00')) + timedelta(milliseconds=1))


def _by_activity(workitems: list[dict]) -> dict[str, dict]:
    """Latest row per activity id (a re-run activity has several rows)."""
    out: dict[str, dict] = {}
    for w in sorted(workitems, key=workitem_order):
        out[w["activity_id"]] = w
    return out


def start(defn: Definition, inst: dict, now: datetime | None = None, time_scale: float = 1.0) -> Advance:
    """Open the instance: every reachable activity becomes a TODO row (예정 업무), then the flow reaches the first ones."""
    adv = Advance()
    start_ev = defn.start_events()[0]
    adv.visited.append(start_ev["id"])
    rows = [new_workitem(defn, inst, defn.activities[aid], now) for aid in defn.downstream_activities(start_ev["id"])]
    adv.created.extend(rows)
    _advance(defn, inst, start_ev["id"], rows, adv, now, time_scale)
    return adv


def reach(defn: Definition, inst: dict, row: dict, workitems: list[dict], now: datetime | None = None,
          time_scale: float = 1.0) -> list[dict]:
    """The flow arrived at an activity: TODO → IN_PROGRESS (service tasks go straight to SUBMITTED for the engine to run),
    the performer is bound, [InputData] is appended to the query, attached boundary events become live event rows.
    Returns the new event rows."""
    activity = defn.activities[row["activity_id"]]
    row["status"] = "SUBMITTED" if activity.get("type") in SERVICE_TYPES else "IN_PROGRESS"
    row["start_date"] = now_iso(now)
    inst.setdefault('flow_state',{}).setdefault('activity_arrivals',{})[row['id']] = {
        'activity':row['activity_id'],'generation':int(row.get('generation') or 0),'at':now_iso(now)}
    binding = instance_binding(defn, inst, activity.get("role"))
    if binding and not row.get("user_id"):
        row["user_id"], row["assignees"] = binding.get("endpoint"), [binding]
    inputs = {k: v for k, v in variables(inst).items() if k in (activity.get("inputData") or [])}
    base = (row.get("query") or _query_text(activity)).split(INPUT_MARK)[0].split(CONDITION_MARK)[0].rstrip()
    row["query"] = f"{base}\n\n{INPUT_MARK}\n{json.dumps(inputs, ensure_ascii=False)}" if inputs else base
    prev = [w["id"] for w in _by_activity(workitems).values() if w["activity_id"] in _immediate_prev(defn, activity["id"]) and w["status"] == "DONE"]
    row["reference_ids"] = prev
    from . import dependency_schedule
    dependency_schedule.opened(inst, row)
    condition_names=(dependency_schedule.entry(inst,row) or {}).get('condition_names',[])
    if condition_names:
        condition_data={key:variables(inst)[key] for key in condition_names if key in variables(inst)}
        row['query']+=f'\n\n{CONDITION_MARK}\n'+json.dumps(condition_data,ensure_ascii=False)
        inst['flow_state'].setdefault('condition_snapshots',{})[row['id']]={
            'inputs':deepcopy(condition_data),
            'sources':{key:deepcopy((inst.get('variable_sources') or {}).get(key)) for key in condition_data}}
    if row.get("user_id") and row["user_id"] not in inst.setdefault("participants", []):
        inst["participants"].append(row["user_id"])
    events = [new_event_workitem(defn, inst, ev, now, timer_scale(activity, time_scale, plant=plant_case(inst)))
              for ev in defn.attached_events(activity["id"])]
    for event in events:
        prior = _by_activity(workitems).get(event['activity_id'])
        if prior and event['generation'] > int(prior.get('generation') or 0):
            event['supersedes_id'] = prior['id']
        _later(prior, event)
    return events


def _immediate_prev(defn: Definition, activity_id: str) -> set[str]:
    out, queue, seen = set(), [s["source"] for s in defn.sequences if s["target"] == activity_id], set()
    while queue:
        n = queue.pop(0)
        if n in seen:
            continue
        seen.add(n)
        if n in defn.activities:
            out.add(n)
        elif n in defn.gateways:
            queue += [s["source"] for s in defn.sequences if s["target"] == n]
    return out


def submit(defn: Definition, inst: dict, workitem: dict, output: dict | None, now: datetime | None = None) -> dict:
    """A work item is turned in (person's form, agent's save_task_result, service result): output stored, status SUBMITTED.
    Only the activity's declared outputData keys are accepted — the engine refuses outputs the definition did not name."""
    name = workitem.get("activity_name") or workitem["activity_id"]
    if workitem["status"] in TERMINAL_STATUSES:
        raise ValueError(f"「{name}」{particle(name, '은')} 이미 {STATUS_WORDS[workitem['status']]}. 화면을 새로 고쳐 지금 단계를 보세요")
    if workitem['status'] == 'TODO':
        raise ValueError(f"「{name}」{particle(name, '은')} 아직 차례가 아닙니다. 앞 단계가 끝난 뒤 제출하세요")
    if workitem["proc_inst_id"] != inst["proc_inst_id"]:
        raise ValueError(f"「{name}」{particle(name, '은')} 이 처리 건의 단계가 아닙니다")
    activity = defn.activities.get(workitem["activity_id"])
    output = dict(output or {})
    if activity is not None:
        declared = set(activity.get("outputData") or [])
        unknown = set(output) - declared
        if unknown and declared:
            raise ValueError(f"「{name}」 단계가 낼 수 있는 값은 {', '.join(sorted(declared))}뿐입니다(흐름에 없는 값: {', '.join(sorted(unknown))})")
    workitem.update(status="SUBMITTED", output=output, consumer=None)
    return workitem


def process_submitted(defn: Definition, inst: dict, workitem: dict, workitems: list[dict], now: datetime | None = None,
                      time_scale: float = 1.0) -> Advance:
    """The engine's turn (the product's handle_workitem): merge the output into the variables, judge the outgoing
    conditions (gateway_decisions), mark DONE or PENDING, cancel the alternatives, reach the next activities."""
    if workitem["status"] != "SUBMITTED":
        raise ValueError(f"'{workitem.get('activity_name') or workitem['activity_id']}' 단계는 제출된 상태가 아니라 처리하지 않습니다(지금 {workitem['status']})")
    if workitem["proc_inst_id"] != inst["proc_inst_id"]:
        raise ValueError(f"「{workitem.get('activity_name') or workitem['activity_id']}」 단계는 이 처리 건의 단계가 아닙니다")
    adv = Advance()
    node_id = workitem["activity_id"]
    activity = defn.activities.get(node_id)
    output = workitem.get("output") or {}
    if activity is not None:
        declared = activity.get("outputData") or []
        values = {k: v for k, v in output.items() if k in declared} if declared else {}
        from .effect_parts import final_report          # effect_parts 가 이 모듈을 가져오므로 늦게 읽는다
        report = values.get("result_report")
        if isinstance(report, dict) and report.get("notice") and final_report(variables(inst)) is not None:
            del values["result_report"]                 # 알림은 이미 난 결과를 덮지 않는다(그 단계의 결과로는 남는다)
        set_variables(defn, inst, values,
                      source={'kind': 'workitem', 'id': workitem['id'], 'activity': node_id, 'version': workitem.get('version')})
    from . import dependency_schedule
    missing=dependency_schedule.completion_missing(defn,inst,workitem,workitems)
    if missing:
        decisions, ok, reasons = {}, False, [f"갈림에 쓰는 새 값({_value_names(missing)})이 아직 없습니다. 그 값을 내는 앞 단계가 끝나야 합니다"]
    else:
        decisions, ok, reasons = _judge(defn, node_id, variables(inst), workitems)
    if decisions:
        workitem["gateway_decisions"] = decisions
    if not ok:
        workitem["status"] = "PENDING"
        workitem["log"] = (workitem.get("log") or "") + " ".join(f"[진행 멈춤] {r};" for r in reasons) + " "
        adv.updated.append(workitem)
        adv.pending = True
        return adv
    workitem.update(status="DONE", end_date=now_iso(now), consumer=None)
    adv.updated.append(workitem)
    if workitem.get("user_id") and workitem["user_id"] not in inst.setdefault("participants", []):
        inst["participants"].append(workitem["user_id"])
    inst["current_activity_ids"] = [a for a in inst.get("current_activity_ids") or [] if a != node_id]
    # the alternatives die with the winner: an activity's attached events, or an event's attached activity.
    # C2: a non-interrupting boundary timer (BPMN cancelActivity="false", e.g. 승인 지연 알림) leaves its activity running —
    # its path is a second token; the activity's own completion later retires the (already fired) timer row.
    alternatives = [] if non_interrupting(defn, node_id) else _alternatives(defn, node_id)
    for other in alternatives:
        row = _by_activity(workitems).get(other)
        if row and row["status"] not in TERMINAL_STATUSES:
            row.update(status="CANCELLED", end_date=now_iso(now), log=(row.get("log") or "") + f"cancelled: {node_id} completed first; ")
            adv.updated.append(row)
            inst['current_activity_ids'] = [a for a in inst.get('current_activity_ids') or [] if a != other]
    _advance(defn, inst, node_id, workitems, adv, now, time_scale)
    return adv


def non_interrupting(defn: Definition, node_id: str) -> bool:
    ev = defn.events.get(node_id) or {}
    return ev.get("type") == "boundaryEvent" and ev.get("cancelActivity") is False


def side_path(defn: Definition) -> set[str]:
    """곁가지 — 점선 시계(non_interrupting)가 울려야만 가고, 알리기만 하는 길의 상자들(그 시계도 든다). 붙은 단계를 끊지 않고 소식을 보내는 길이라, 처리 건이 어디서
    끝났고(where_ended) 무슨 결과인지(service_parts._run_report)는 본 흐름이 정한다. 두 길은 끝 이벤트 말고는 만나지 못하므로(등록 검사
    definition_registry.uncollected_splits · stuck_joins) 어느 길인지는 그림만으로 갈린다. 점선 시계의 길이라도 승인하거나 실행하는 단계가 있으면(「늦으면 팀장이 대신 승인」)
    알리는 길이 아니라 그 일을 함께 하는 길이다 — 곁가지에 들지 않는다."""
    def reach(starts) -> set[str]:
        seen, todo = set(), list(starts)
        while todo:
            node = todo.pop()
            if node not in seen and not non_interrupting(defn, node):
                seen.add(node)
                todo += [s["target"] for s in defn.outgoing(node)] + [e["id"] for e in defn.attached_events(node)]
        return seen
    main = reach(e["id"] for e in defn.start_events())
    for clock in defn.events:
        if non_interrupting(defn, clock):
            way = reach(s["target"] for s in defn.outgoing(clock))
            if any(_decides_or_acts(defn.activities.get(node)) for node in way):
                main |= way | {clock}
    return (set(defn.activities) | set(defn.events) | set(defn.gateways)) - main


def _decides_or_acts(activity: dict | None) -> bool:
    """그 일을 승인하거나 바깥을 움직이는 단계인가(설비 명령 · 정비 요청 · 발주 · 쓰는 도구 호출 …) — 알리고 묻고 기다리기만 하는 단계가 아니다."""
    from . import approval_part, effect_parts          # 둘 다 이 모듈을 가져오므로 늦게 읽는다
    tools = (approval_part.CARD_TOOL, approval_part.TOOL, "incident:command", "enterprise:WO_CREATE", *effect_parts.EFFECTS)
    return bool(activity) and activity.get("tool") in tools and not effect_parts.is_read_check(activity)


def way_to(defn: Definition, node_id: str) -> set[str]:
    """이 상자로 오는 길에 먼저 지나는 상자들(거슬러 시작까지). 시계는 붙은 단계를 하는 도중에 울리므로 그 단계 자신은 들지 않는다(되돌아오는 길로 앞서 지났으면 든다)."""
    seen, todo = set(), [node_id]
    while todo:
        node = todo.pop()
        host = defn.attached_activity(node) if node in defn.events else None
        before = {s["source"] for s in defn.incoming(host["id"] if host else node)} - seen
        seen |= before
        todo += before
    return seen


def only_through(defn: Definition, gate: str, node_id: str) -> bool:
    """gate 를 거치지 않고는 node_id 에 갈 수 없는가."""
    seen, todo = {gate}, [e["id"] for e in defn.start_events()]
    while todo:
        node = todo.pop()
        if node not in seen:
            seen.add(node)
            todo += [s["target"] for s in defn.outgoing(node)] + [e["id"] for e in defn.attached_events(node)]
    return node_id == gate or node_id not in seen


def _alternatives(defn: Definition, node_id: str) -> list[str]:
    if node_id in defn.activities:
        return [e["id"] for e in defn.attached_events(node_id)]
    attached = defn.attached_activity(node_id)
    if attached is None:
        return []
    return [attached["id"]] + [e["id"] for e in defn.attached_events(attached["id"]) if e["id"] != node_id]


def _advance(defn: Definition, inst: dict, node_id: str, workitems: list[dict], adv: Advance, now, time_scale: float) -> None:
    """Follow the flow from a finished node to the next activities / end events (resolve_next_activity_payloads + execute_next_activity)."""
    from . import dependency_schedule
    rows = _by_activity(workitems)
    for target in _next_nodes(defn, node_id, variables(inst), adv, workitems):
        if target in defn.activities:
            row = rows.get(target)
            previous = None
            if row is None or row["status"] in TERMINAL_STATUSES:
                previous = row
                made_by = ((inst.get('variable_sources') or {}).get('result_report') or {}).get('activity')
                if previous is not None and made_by and only_through(defn, target, made_by):
                    # 이 단계를 거쳐야만 가는 곳에서 결과를 낸 뒤 이 단계로 다시 왔다 — 되돌아온 것이라 그 결과(「반려: 내용이 모자랍니다」)는 앞 바퀴의 것이다. 남겨 두면
                    # 허가로 끝난 건이 반려된 것으로 보인다. 이 고리 밖에서 난 결과(나란한 길의 「정상」)가 있었으면 그것으로 돌아간다
                    from .effect_parts import final_report
                    clear_variables(inst, ['result_report'])
                    outside = [w for w in rows.values() if w['status'] == 'DONE' and final_report(w.get('output') or {}) and not only_through(defn, target, w['activity_id'])]
                    for w in sorted(outside, key=lambda w: w.get('end_date') or '')[-1:]:
                        set_variables(defn, inst, {'result_report': w['output']['result_report']},
                                      source={'kind': 'workitem', 'id': w['id'], 'activity': w['activity_id'], 'version': w.get('version')})
                row = new_workitem(defn, inst, defn.activities[target], now)       # re-entry (loop) → a fresh row
                adv.created.append(row)
                rows[target] = row
            elif row["status"] != "TODO":
                continue                                                           # already live
            else:
                adv.updated.append(row)
            scheduled = dependency_schedule.entry(inst, row)
            if scheduled is not None:
                scheduled['flow_arrived'] = True
                scheduled['arrival_source'] = node_id
            if not dependency_schedule.ready(inst, row, list(rows.values())):
                continue
            events = reach(defn, inst, row, list(rows.values()), now, time_scale)
            _later(previous, row)
            adv.created.extend(events)
            adv.reached += [row] + events
            if target not in inst.setdefault("current_activity_ids", []):
                inst["current_activity_ids"].append(target)
        else:
            ev = defn.events[target]
            adv.visited.append(target)
            if ev.get("type") == "endEvent":
                # An ordinary end consumes this path, not other admitted work.
                # Persist the arrival in the same transaction as task completion
                # so a new runtime can close only after the remaining paths finish.
                arrivals = inst.setdefault('flow_state', {}).setdefault('end_arrivals', [])
                source = rows.get(node_id)
                arrival = {'event': target, 'source': node_id,
                           'workitem': source['id'] if source else None,
                           'generation': int((source or inst).get('generation', inst.get('rework_generation')) or 0)}
                if arrival not in arrivals:
                    arrivals.append(arrival)
            else:
                row = new_event_workitem(defn, inst, ev, now, time_scale)
                adv.created.append(row)
                adv.reached.append(row)
    # A producer on a different control path can release already-admitted work.
    # This mutation and the producer's DONE/output commit in one transaction.
    for row in list(rows.values()):
        if (row['status'] != 'TODO' or dependency_schedule.entry(inst, row) is None
                or not dependency_schedule.ready(inst, row, list(rows.values()))):
            continue
        events = reach(defn, inst, row, list(rows.values()), now, time_scale)
        if row not in adv.updated and row not in adv.created:
            adv.updated.append(row)
        adv.created.extend(events)
        adv.reached += [row] + events
        if row['activity_id'] not in inst.setdefault('current_activity_ids', []):
            inst['current_activity_ids'].append(row['activity_id'])
    live = any(row['status'] in {'IN_PROGRESS', 'SUBMITTED', 'PENDING'}
               for row in list(rows.values()) + adv.created)
    if live or dependency_schedule.waiting(inst, list(rows.values())):
        return
    end = where_ended(defn, inst, list(rows.values()))
    if end:
        _end(defn, inst, rows, adv, end, now)


# ---------------------------------------------------------------- 처리 건의 끝
#: 기술 끝 — 흐름의 업무 끝 이벤트가 아니라 엔진 · 사람이 처리 건을 닫은 까닭. 이름(화면 · 기록에 보이는 말)은 이 표 하나가 갖고,
#: 화면은 서버가 준 end_label 만 쓴다(P1-08: 이름이 네 군데 흩어져 있어 화면이 둘만 알고 나머지는 영문 id 가 보였다).
HUMAN_CLOSE_END_EVENT = 'closed-by-human'                       # 사람이 멈춘 단계를 [닫기] (instances.close_agent_task · #15 합류)
JOIN_UNREACHABLE_END_EVENT = 'join-unreachable'                 # 흐름 모양 때문에 병렬 합류가 열릴 수 없다
BEFORE_ACTION_END_EVENT = 'incident-ended-before-action'        # 승인 · 조치 전에 사건이 끝났다 — 이름은 그 결과(결과 보고의 outcome)
APPROVAL_DISCARD_END_EVENT = 'administrative:approval-discard'  # 전달 못 한 승인을 사람이 폐기 (approval_delivery)
DUPLICATE_END_EVENT = 'duplicate-closed'                        # 같은 사건에 둘째로 열린 처리 건 정리 (마이그레이션 068)
TECHNICAL_ENDS = {HUMAN_CLOSE_END_EVENT: '사람이 닫음', JOIN_UNREACHABLE_END_EVENT: '합류할 수 없어 닫음',
                  BEFORE_ACTION_END_EVENT: '조치 전 종료', APPROVAL_DISCARD_END_EVENT: '승인 폐기로 닫음',
                  DUPLICATE_END_EVENT: '중복으로 열려 닫음'}


def where_ended(defn: Definition, inst: dict, workitems: list[dict]) -> str | None:
    """더 할 일이 없는 처리 건이 끝난 곳 — 본 흐름이 정하고, 곁가지(side_path)가 언제 끝났는지는 상관없다. 전에는 마지막에 닿은 끝이라, PC 가 바빠 지연 알림이 승인 · 명령 ·
    결과 보고보다 늦게 끝나면 다 끝난 건이 「알림 보냄」에서 끝난 것이 됐다(2026-12-27).
      사람이 본 흐름의 단계를 닫았다  「사람이 닫음」 — 나란한 다른 길이 끝까지 갔어도 그 일은 끝까지 가지 않았다. 먼저 닫았는지 나중에 닫았는지는 상관없다(전에는 멈춘 냉각 명령을
        먼저 닫고 나란한 일을 마치면, 명령이 나가지 않은 사건이 끝까지 간 것으로 종결되고 닫은 까닭이 사라졌다)
      본 흐름이 끝 이벤트에 닿았다  그 끝(나란히 간 길이 여럿이면 마지막에 닿은 것)
      닫히거나 취소된 가지가 병렬 합류로 들어간다  그 합류는 영영 열리지 않는다(#15). 사람이 닫은 가지면 「사람이 닫음」, 아니면 「합류할 수 없어 닫음」(P1-07 — 등록 검사가 막지만
        그 전에 등록된 판본이 남을 수 있다)
    None = 끝나지 않았다. 닿은 곳이 하나도 없는데 끝내지 않는다. (본 흐름이 끝 이벤트로 이어지지 않는 옛 판본이면 곁가지의 끝이라도 끝이다 — 열린 일 없이 진행 중으로 두지 않는다)"""
    side, rows = side_path(defn), _by_activity(workitems)
    arrivals = (inst.get('flow_state') or {}).get('end_arrivals') or []
    main, closed = [a for a in arrivals if a['source'] not in side], closed_by_person(defn, workitems, side)
    if main and not closed:
        return main[-1]['event']
    blocked = [g for g in defn.gateways if _join_blocked(defn, g, workitems)]
    if closed or any(_closed_by_person(rows.get(s['source'])) for g in blocked for s in defn.incoming(g)):
        return HUMAN_CLOSE_END_EVENT
    if blocked:
        return JOIN_UNREACHABLE_END_EVENT
    return arrivals[-1]['event'] if arrivals else None


def end_label(defn: Definition, inst: dict) -> str | None:
    """처리 건이 끝난 곳의 사람 이름. 업무 끝 이벤트면 정의의 이름, 기술 끝이면 TECHNICAL_ENDS(조치 전 종료는 그 결과 — 「조치 전 해소」 ·
    「조치 전 반려」 …). 끝나지 않았으면 None. 정의에도 표에도 없는 끝은 처리 건 기록이 어긋난 것이라 좌표를 붙여 실패한다."""
    end = inst.get('end_event')
    if not end:
        return None
    if end in defn.events:
        return defn.events[end].get('name') or end
    if end == BEFORE_ACTION_END_EVENT:
        outcome = (variables(inst).get('result_report') or {}).get('outcome')
        if outcome:
            return outcome
    if end in TECHNICAL_ENDS:
        # P1-29: 기술 끝으로 닫기 전에 본 흐름의 한 길이 이미 업무 끝에 닿았으면 그것도 말한다(나란히 가던 길이 멈춰 닫은 건). 곁가지의 끝(「알림 보냄」)은 본 흐름이
        # 어디까지 갔는지가 아니라 적지 않는다.
        side = side_path(defn)
        reached = [defn.events[a['event']].get('name') or a['event'] for a in (inst.get('flow_state') or {}).get('end_arrivals') or []
                   if a.get('event') in defn.events and a['source'] not in side]
        reached = list(dict.fromkeys(reached))
        return TECHNICAL_ENDS[end] + (f" (흐름이 닿은 끝: {', '.join(reached)})" if reached else '')
    raise ValueError(f"처리 건 {inst.get('proc_inst_id')}의 끝 {end!r}{particle(end, '이')} 정의 {defn.id}@{defn.raw.get('version')}에도 기술 끝 표에도 없습니다")


#: 사람이 [닫기]로 닫은 행의 기록 머리 — instances.close_agent_task 가 적고 여기서 읽는다(화면은 ui.js logText 가 사람 말로 바꾼다)
CLOSED_MARK = '[Closed by '


def _closed_by_person(row: dict | None) -> bool:
    """사람이 [닫기]로 닫은 행. 상태만으로는 가를 수 없다 — [실행 취소]만 한 AI 단계를 시계나 조치 전 종료가 끊어도 상태와 실행 상태가 모두 CANCELLED 다."""
    return bool(row) and row.get('status') == 'CANCELLED' and CLOSED_MARK in (row.get('log') or '')


def closed_by_person(defn: Definition, workitems: list[dict], side: set[str]) -> list[dict]:
    """사람이 닫아 본 흐름의 길이 거기서 끊긴 단계 행들(먼저 닫은 것부터). side = side_path(defn)."""
    rows = [w for node, w in _by_activity(workitems).items() if node in defn.activities and node not in side and _closed_by_person(w)]
    return sorted(rows, key=lambda w: w.get('end_date') or '')


def _end(defn: Definition, inst: dict, rows: dict[str, dict], adv: Advance, end_event: str, now) -> None:
    adv.ended = end_event
    adv.updated.extend(r for r in finish(defn, inst, list(rows.values()), end_event, now) if r not in adv.updated and r not in adv.created)


def finish(defn: Definition, inst: dict, workitems: list[dict], end_event: str, now, reason: str | None = None) -> list[dict]:
    """처리 건을 끝낸다(업무 끝 · 기술 끝 한 벌 — P1-19 (2)): 닿지 않은 예정 행(TODO)과 아직 열린 이벤트 행(타이머)을 사유와 함께 취소하고
    처리 건을 COMPLETED 로. 돌려줌 = 바꾼 행들(호출자가 저장한다)."""
    if end_event not in defn.events and end_event not in TECHNICAL_ENDS:
        raise ValueError(f"처리 건을 끝낼 곳 {end_event!r}{particle(end_event, '이')} 정의의 끝 이벤트도 기술 끝(TECHNICAL_ENDS)도 아닙니다")
    stamp = now_iso(now)
    inst.update(status="COMPLETED", end_event=end_event, end_date=stamp, current_activity_ids=[])
    changed = []
    # 작업 행 기록은 학생이 읽는다 — 끝은 id 가 아니라 끝 이름(end_label 과 같은 정본, E3: 전에는 「처리 건 끝(closed-by-human)」)
    why = reason or f"처리 건이 끝남 — {end_label(defn, inst)}"
    for row in workitems:
        if row["status"] == "TODO" or (row["status"] == "IN_PROGRESS" and row["activity_id"] in defn.events):
            row.update(status="CANCELLED", end_date=stamp, log=(row.get("log") or "") + f"취소: {why}; ")
            changed.append(row)
    return changed


def _join_blocked(defn: Definition, gateway_id: str, workitems: list[dict]) -> bool:
    """병렬 합류로 들어오는 가지 중 하나의 마지막 행이 취소됐다 — 다시 수행하지 않는 한 이 합류는 열리지 않는다."""
    rows = _by_activity(workitems)
    return is_parallel_join(defn, gateway_id) and any(
        seq["source"] in defn.activities and (rows.get(seq["source"]) or {}).get("status") == "CANCELLED"
        for seq in defn.sequences if seq["target"] == gateway_id)


def _join_ready(defn: Definition, gateway_id: str, workitems: list[dict]) -> bool:
    """A100 (process-gpt-completion check_task_status: a parallel join waits for every incoming path). The join is ready
    when the latest row of every incoming source is finished — an activity DONE, a boundary/timer event fired. Readiness
    is computed from the rows, never stored, so a reworked branch (new generation) must finish again before the join
    fires again while the other branch's DONE row still counts."""
    rows = _by_activity(workitems)
    for seq in defn.sequences:
        if seq["target"] != gateway_id:
            continue
        src = seq["source"]
        row = rows.get(src)
        if src in defn.activities:
            if not row or row["status"] != "DONE":
                return False
        elif src in defn.events:
            if not row or row["status"] not in ("SUBMITTED", "DONE"):
                return False
        else:                                                   # a gateway feeding a join is refused at registration
            return False
    return True


def is_parallel_join(defn: Definition, gateway_id: str) -> bool:
    return defn.gateways.get(gateway_id, {}).get("type") == "parallelGateway" and len(defn.incoming(gateway_id)) > 1


def _next_nodes(defn: Definition, node_id: str, values: dict, adv: Advance, workitems: list[dict] | None = None) -> list[str]:
    """Targets after a node, expanding gateways with the product's rules: XOR takes exactly one (true → priority → default),
    inclusive takes every allowed branch, parallel takes all. A parallel join (≥2 incoming) is expanded only when every
    incoming path has finished (`_join_ready`); otherwise this path stops here and the last arriving path fires it."""
    out: list[str] = []
    queue = [node_id]
    seen: set[str] = set()
    while queue:
        cur = queue.pop(0)
        if cur in seen:
            continue
        seen.add(cur)
        if cur in defn.gateways and cur != node_id:
            if is_parallel_join(defn, cur) and not _join_ready(defn, cur, workitems or []):
                adv.waiting_joins.append(cur)
                continue
            adv.visited.append(cur)
        for tgt in _allowed_targets(defn, cur, values):
            if tgt in defn.gateways:
                queue.append(tgt)
            elif tgt not in out:
                out.append(tgt)
    return out


def _allowed_targets(defn: Definition, source: str, values: dict) -> list[str]:
    outs = defn.outgoing(source)
    if source not in defn.gateways:
        return [s["target"] for s in outs if _state(s, values) is not False]
    gtype = defn.gateways[source].get("type", "exclusiveGateway")
    if gtype == "exclusiveGateway":
        # BPMN default flow: an outgoing sequence without a condition (or marked properties.default) is taken only when
        # no conditioned sequence is true. Several true → lowest priority number, then id (the product's tie-break).
        conditioned = [s for s in outs if s.get("condition") and not sequence_properties(s).get("default")]
        true_seqs = [s for s in conditioned if _state(s, values) is True]
        default = next((s for s in outs if sequence_properties(s).get("default") is True), None) or next((s for s in outs if not s.get("condition")), None)
        if len(true_seqs) == 1:
            chosen = true_seqs
        elif true_seqs:
            chosen = [sorted(true_seqs, key=lambda s: (int(sequence_properties(s).get("priority") or 0), s.get("id") or ""))[0]]
        else:
            chosen = [default] if default else []
        return [s["target"] for s in chosen]
    return [s["target"] for s in outs if _state(s, values) is not False]


def _state(seq: dict, values: dict) -> bool | None:
    """True/False for a conditioned sequence, True when it has no condition (the product treats "empty as true")."""
    cond = seq.get("condition")
    if not cond:
        return True
    try:
        return eval_condition(cond, values)
    except ConditionTypeError as e:
        raise ConditionTypeError(f"흐름 선 {seq.get('id') or '(id 없음)'}: {e}. 앞 단계가 낸 값의 자료형을 분기 조건에 맞추세요") from None


def condition_names(expr: str) -> list[str]:
    """분기 조건이 읽는 처리 건 값 이름(나온 차례, 겹침 없이)."""
    return list(dict.fromkeys(n.id for n in ast.walk(compile_condition(expr)) if isinstance(n, ast.Name)))


def _value_names(names) -> str:
    """값 이름들 → 사람이 읽는 이름(흐름 화면이 갈림의 칸에 쓰는 이름과 같다 — flow_words). 학생이 지은 이름은 그대로."""
    from .flow_words import value_label
    return ", ".join(dict.fromkeys(value_label(n) for n in names))


def reachable_activities(defn: Definition, from_node: str, known: dict, stop: set[str] | frozenset = frozenset()) -> list[str]:
    """from_node 가 끝난 뒤 처리 건이 닿을 수 있는 단계(차례대로). 분기 조건이 읽는 값을 known 이 모두 가지면 엔진과 같은 판정(_allowed_targets 의
    규칙: 배타 분기는 참인 선, 없으면 기본 선)으로 길을 고르고, 하나라도 모르면(효과 확인의 회복처럼 아직 나오지 않은 값) 그 선도 갈 수 있는 길로
    본다. 지나는 단계에 붙은 경계 타이머 뒤의 길도 닿을 수 있는 길이다 — from_node 자신의 타이머는 그 단계가 끝나면 취소되므로 뺀다.
    stop 에 든 단계는 목록에 넣되 그 뒤로는 가지 않는다(「다음 승인까지」 · 「첫 실행 단계까지」)."""
    def state(seq):
        cond = seq.get("condition")
        if not cond:
            return True
        return eval_condition(cond, known) if all(n in known for n in condition_names(cond)) else None

    out, seen, queue = [], set(), [s["target"] for s in defn.outgoing(from_node)]
    while queue:
        n = queue.pop(0)
        if n in seen:
            continue
        seen.add(n)
        outs = defn.outgoing(n)
        if n in defn.gateways and defn.gateways[n].get("type", "exclusiveGateway") == "exclusiveGateway":
            conditioned = [s for s in outs if s.get("condition") and not sequence_properties(s).get("default")]
            states = [(s, state(s)) for s in conditioned]
            default = next((s for s in outs if sequence_properties(s).get("default") is True), None) or next((s for s in outs if not s.get("condition")), None)
            nxt = [s for s, st in states if st is not False] + ([default] if default and not any(st is True for _, st in states) else [])
        else:
            nxt = [s for s in outs if state(s) is not False]
        if n in defn.activities:
            out.append(n)
            if n in stop:
                continue
            queue += [e["id"] for e in defn.attached_events(n)]
        if n in defn.events and defn.events[n].get("type") == "endEvent":
            continue
        queue += [s["target"] for s in nxt]
    return out


def _judge(defn: Definition, node_id: str, values: dict, workitems: list[dict] | None = None) -> tuple[dict, bool, list[dict]]:
    """run_completed_determination: can the flow leave this node? Returns (gateway_decisions, ok, cannotProceedErrors).
    판정은 흐름이 실제로 갈 길을 따라 이어진 분기마다 한다 — 길을 고르는 규칙은 _next_nodes 와 같다(_allowed_targets: 참인 선, 없으면 기본 선 ·
    아직 열리지 않는 병렬 합류에서 그 길은 기다림). 지나는 분기의 조건이 읽는 값이 처리 건에 없으면(앞 단계가 그 값을 내지 않았다 — 선택 칸을
    비운 에이전트 결과 등) 판정하지 않고 멈춘다. 없는 값을 「아님」으로 쳐 「그 밖의 경우」 선으로 보내면, 값이 빠진 것이 흐름의 정상 결과로
    남는다. 나갈 선이 없는 분기에서도 멈춘다. 전에는 바로 이어진 분기만 보아, 그 뒤 분기(승인? → 위험?)는 없는 값을 「아님」으로 쳐 기본 선으로
    갔고, 나갈 선이 없는 뒤 분기는 아무 단계에도 닿지 않은 채 단계를 끝냈다(열린 일 없이 진행 중인 처리 건). workitems = 이 처리 건의 행 —
    병렬 합류가 열리는지를 이 단계가 끝난 뒤의 행으로 본다(_advance 가 같은 판정을 한다)."""
    decisions: dict = {}
    if not defn.outgoing(node_id):
        return decisions, True, []
    after = [dict(w, status="DONE") if w.get("activity_id") == node_id else w for w in workitems or []]
    absent: dict[str, list[str]] = {}
    stuck: list[str] = []
    leaves = False
    queue, seen = [node_id], set()
    while queue:
        cur = queue.pop(0)
        if cur in seen:
            continue
        seen.add(cur)
        if cur != node_id and is_parallel_join(defn, cur) and not _join_ready(defn, cur, after):
            leaves = True                   # 이 길은 합류에서 기다린다 — 합류 뒤 분기는 마지막으로 닿는 길이 판정한다
            continue
        judged = [s for s in defn.outgoing(cur)
                  if s.get("condition") and (cur == node_id or sequence_properties(s).get("default") is not True)]
        missing = [n for s in judged for n in condition_names(s["condition"]) if values.get(n) is None]
        if missing:
            absent[cur] = missing           # 어느 길로 갈지 모른다 — 이 분기 뒤는 보지 않는다
            continue
        if cur in defn.gateways:
            decisions[cur] = _gateway_decision(defn, cur, values)
        targets = _allowed_targets(defn, cur, values)
        if cur in defn.gateways and not targets:
            stuck.append(cur)
        for tgt in targets:
            if tgt in defn.gateways:
                queue.append(tgt)
            else:
                leaves = True

    def names(nodes) -> str:
        return ", ".join((defn.gateways.get(n) or {}).get("name") or n for n in nodes)
    if absent:
        missing = list(dict.fromkeys(n for ns in absent.values() for n in ns))
        return decisions, False, [f"갈림 「{names(absent)}」에 쓰는 값({_value_names(missing)})을 앞 단계가 내지 않아 어느 길로 갈지 정하지 못했습니다. 그 값을 내는 앞 단계부터 "
                                  "다시 수행하세요"]
    if stuck or not leaves:
        return decisions, False, [f"갈림 「{names(stuck or list(decisions) or [node_id])}」에서 나가는 선의 조건이 하나도 맞지 않아 다음으로 가지 못했습니다. 흐름에 "
                                  "「그 밖의 경우」 선이 있어야 합니다"]
    return decisions, True, []


def _gateway_decision(defn: Definition, gateway_id: str, values: dict) -> dict:
    """분기 하나의 판정 기록 {selected, sequences, default} — 단계 행의 gateway_decisions 에 남는다. 기본 선은 판정하지 않는다(the product records
    conditionEval only). 병렬 분기는 모든 가지를 연다(등록 검사가 병렬 선의 조건을 금지 — A-11)."""
    out: dict = {"selected": [], "sequences": {}}
    for gs in defn.outgoing(gateway_id):
        if sequence_properties(gs).get("default") is True or not gs.get("condition"):
            out["default"] = gs["id"]
            continue
        st = _state(gs, values)
        out["sequences"][gs["id"]] = {"target": gs["target"], "condition": gs.get("condition") or gs.get("name"), "eval": bool(st)}
        if st:
            out["selected"].append(gs["id"])
    return out


def fire_event(defn: Definition, inst: dict, event_row: dict, workitems: list[dict], now: datetime | None = None,
               time_scale: float = 1.0) -> Advance:
    """A live event work item fired (timer due): it completes, its attached activity is cancelled, its flow is followed."""
    if event_row["activity_id"] not in defn.events:
        raise ValueError(f"{event_row['activity_id']}{particle(event_row['activity_id'], '은')} 이벤트가 아닙니다")
    if event_row["status"] in TERMINAL_STATUSES:
        raise ValueError(f"이벤트 '{event_row.get('activity_name') or event_row['activity_id']}'{particle(event_row.get('activity_name') or event_row['activity_id'], '은')} 이미 {STATUS_WORDS[event_row['status']]}")
    event_row.update(status="SUBMITTED", output={}, log=(event_row.get("log") or "") + f"fired at {now_iso(now)}; ")
    return process_submitted(defn, inst, event_row, workitems, now, time_scale)



def reached_at(defn: Definition, row: dict, arrivals: dict) -> str | None:
    """흐름이 이 행의 단계에 닿은 시각, 닿은 적이 없으면 None. 단계 행은 reach 가 남긴 도착 기록(flow_state.activity_arrivals)이 정본이다.
    붙은 이벤트 행(타이머 등)은 그 단계에 닿을 때 만들어지므로 만든 시각이 닿은 시각이다. 도착 기록이 없는 단계 행은 예정(TODO)인 채
    있거나 그대로 취소된 행이다 — 다만 도착 기록을 남기기 전 판이 만든 처리 건의 끝난 · 진행 중 행은 시작 시각으로 읽는다."""
    arrival = arrivals.get(row.get('id'))
    if arrival:
        return arrival.get('at')
    if row.get('activity_id') in defn.events or row.get('status') not in ('TODO', 'CANCELLED'):
        return row.get('start_date')
    return None


def abort_to(defn: Definition, inst: dict, workitems: list[dict], target_activity_id: str, reason: str,
             now: datetime | None = None, time_scale: float = 1.0) -> Advance:
    """The case ended outside the flow (A074: the Incident reached a terminal state before any action was issued — alert
    cleared, operator rejected, escalated). Every open work item is cancelled with the reason and the flow jumps to the
    named human activity so a person records the outcome and the instance ends through the definition's own end event.
    Nothing is invented: no output is written for the cancelled work, agent claims are released by the CANCELLED status."""
    if target_activity_id not in defn.activities:
        raise ValueError(f"{target_activity_id}{particle(target_activity_id, '은')} 이 흐름의 단계가 아닙니다")
    adv = Advance()
    # the engine pre-creates a TODO row per activity: the target's own waiting row is reached, never cancelled and re-created
    waiting = [w for w in workitems if w["activity_id"] == target_activity_id and w["status"] == "TODO"]
    target = max(waiting, key=workitem_order) if waiting else None
    for row in workitems:
        if row["status"] in TERMINAL_STATUSES or row is target:
            continue
        row.update(status="CANCELLED", end_date=now_iso(now), consumer=None, log=(row.get("log") or "") + f"cancelled: {reason}; ")
        adv.updated.append(row)
    if target is None:
        target = new_workitem(defn, inst, defn.activities[target_activity_id], now)
        adv.created.append(target)
    else:
        adv.updated.append(target)
    target["log"] = (target.get("log") or "") + f"reached by abort: {reason}; "
    events = reach(defn, inst, target, workitems, now, time_scale)
    adv.created += events
    adv.reached = [target]
    inst["current_activity_ids"] = [target_activity_id]
    return adv


# ---------------------------------------------------------------- views
def flow_order(defn: Definition) -> dict[str, int]:
    """단계 id → 흐름 순서(0부터). 처리 건 화면이 같은 시각에 끝난 단계들(한 전이 사슬)의 앞뒤를 이 값으로 가른다(W1-01 — 시각만으로 줄을 세워
    결과 보고가 작업지시 등록보다 먼저 보였다). 붙은 이벤트는 그 단계 바로 뒤, 반복 경로 위의 단계는 정의 순서."""
    return {aid: i for i, aid in enumerate(_topological(defn))}


def _topological(defn: Definition) -> list[str]:
    """Activities in flow order (Kahn): a node is listed only after every node that can reach it, ties in sequence order.
    A boundary event sits after the activity it is attached to. Nodes on a cycle fall back to definition order."""
    edges = [(s["source"], s["target"]) for s in defn.sequences]
    edges += [(a["id"], e["id"]) for a in defn.activities.values() for e in defn.attached_events(a["id"])]
    nodes = list(defn.events) + list(defn.gateways) + list(defn.activities)
    succ: dict[str, list[str]] = {n: [] for n in nodes}
    indeg: dict[str, int] = {n: 0 for n in nodes}
    for a, b in edges:
        succ[a].append(b)
        indeg[b] += 1
    ready = [n for n in nodes if indeg[n] == 0]
    order: list[str] = []
    while ready:
        cur = ready.pop(0)
        order.append(cur)
        for nxt in succ[cur]:
            indeg[nxt] -= 1
            if indeg[nxt] == 0:
                ready.append(nxt)
    order += [n for n in nodes if n not in order]
    return [n for n in order if n in defn.activities or n in defn.events]
