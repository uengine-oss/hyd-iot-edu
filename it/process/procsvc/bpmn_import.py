"""B3: bpmn.io 에서 그린 `.bpmn`(BPMN 2.0 XML) → task 별 부품 · 담당 매핑 → 사전 검사 → 실행 가능한 정의 JSON.

순수 로직(DB · HTTP 없음). 저장은 bpmn_store.py, API 는 flows_api.py.

  parse_bpmn(xml)            표준 xml 파서(xml.etree)로 task · 시작/끝/경계 타이머 · exclusive/parallel gateway · sequenceFlow ·
                             lane 을 읽는다. 지원하지 않는 요소는 요소 id · 이름과 사유로 problems 에, 빠져도 흐름이 도는 것(다른 풀로 가는
                             점선 화살표)은 notices 에 남긴다. order 는 시작에서 그림의 차례대로 늘어놓은 id 다.
  catalog(base, users)       부품 목록. 시나리오 부품은 **기준 정의 파일의 activity 에서 읽어 만든다**(폼 · 입출력 · orchestration
                             계약을 그대로) — 코드에 부품 내용을 복사해 두지 않는다. 일반 부품: 사람 task · 에이전트 task ·
                             사람 승인(안 고르기, approval_part) · 승인 뒤 실행 부품(effect_parts).
  merge_mapping(parsed, old) 다시 가져오기: 같은 task id(·lane · 선 · 타이머 id)의 앞선 매핑을 유지한다.
  check(parsed, mapping, ctx) 정의 JSON 을 만들고 사전 검사(칸 위치와 사유): 부품 · 담당 · 값 연결 · 설비 명령 앞 사람 승인 ·
                             끝 닫힘 · 분기 조건 · 끊긴 선 · 되돌아가는 선(루프) · + 와 X 를 섞은 모임 · AI 단계에 저장된 답이 있는가.
                             돌렸을 때 틀어질 그림은 problems 로 막고, 돌기는 하지만 미리 알 것은 notices 로 알린다. 통과하면 등록
                             검사(validate_definition)까지.

학생이 읽는 말(요소 이름 · 단계 종류 이름과 설명 · 값의 이름)은 flow_words 한 곳에 있다.

크기 한도 · 정의 폴더는 수업 경계 정본(course_policy.TEXT_MAX · DEFINITIONS) 하나를 쓴다 — 가져오기 · 출발본 · 수업 판정이 같은 값.

참고 원본(데이터로만 읽음): process-gpt-bpmn-extractor src/pdf2bpmn/bpmn_to_json.py:155-370(lane → role, task · event ·
gateway · sequenceFlow 추출), process-gpt-vue3 src/components/api/ProcessGPTBackend.ts:573-685(proc_def.bpmn · 판본 snapshot 에
XML 원본). 차이는 git 이력 39f447ce:문서/시스템/검증_기록/2026-10-08/b3-bpmn.md.
"""
from __future__ import annotations

from hydcommon.topics import ASSETS
from hydcommon.words import josa, particle
import ast
import hashlib
import json
import keyword
import math
import re
import xml.etree.ElementTree as ET
from copy import deepcopy

from . import engine, effect_parts, approval_part, flow_words
from .course_policy import DECIDE_TOOL, DEFINITIONS, HANDOVER_TOOL, TEXT_MAX
from .definition_registry import ALERT_START_VALUES, PROTECTED_OUTPUTS, stuck_joins, uncollected_splits, validate_definition
from .flow_words import GATEWAY_TYPES, KIND_LABEL, PATTERN_NAMES, TASK_TYPES, UNSUPPORTED

BPMN_NS = "http://www.omg.org/spec/BPMN/20100524/MODEL"
IGNORED = {"laneSet", "textAnnotation", "association", "group", "dataObject", "dataObjectReference", "dataStoreReference",
           "extensionElements", "documentation", "category", "property", "ioSpecification"}

# 시작 조건별로 처리 건이 시작될 때 이미 있는 값.
#   경보: instances.InstanceRuntime.start_definition 이 경보에서 넣는 값(values.update(asset, alert, alert_id, pattern, incident)).
#   사람 입력/직접 시작: 시작 폼 칸. 목록의 정본은 definition_registry.ALERT_START_VALUES · start_values
# 사람 승인(조치 선택)이 끝나면 서버 승인 경로가 넣는 값(PROTECTED_OUTPUTS 중 Incident 와 일반 승인의 고른 안을 뺀 것).
# 일반 사람 승인(안 고르기)이 넣는 값은 approval_part.SERVER_VALUES — 부품마다 server_values 로 싣는다.
SELECT_SERVER_VALUES = tuple(sorted(PROTECTED_OUTPUTS - {"incident", "approved_option"}))
# 부품 성질은 tool 계약으로 판정한다(이름 · id 로 판정하지 않음).
APPROVAL_TOOL = "formHandler:select_card"                 # 역할 검사가 있는 /select 경로로만 제출되는 사람 승인
ESCALATE_TOOL = "formHandler:escalate"                    # 기준 흐름의 책임자 확인(instances.InstanceRuntime.ESCALATE_TOOL 과 같음)
# 조치 카드 승인 · 거절(실라버스 92 · 101 · 102 · 104행): 기준 흐름의 승인 단계(task:select) 계약 그대로 — 조치 카드 계약(chosen_skill ·
# chosen_skill_kind)에 일반 사람 승인과 같은 값(approval '승인'|'반려' · approval_reason)이 있다. 승인은 /select, 거절은 /reject-card 로만
# 제출된다(둘 다 역할 검사). 기준 흐름 2.3 까지는 승인 단계가 거절 값을 내지 않았다 — 그 판본과 그것으로 등록한 흐름의 처리 건은 자기 판본대로
# 끝나고 거절 요청을 받지 않는다(instances.reject_card 가 까닭을 말한다). 단계 종류 목록에는 이것 하나로 싣는다(같은 것이 두 이름으로 나왔다).
SELECT_PART, REJECTABLE_SELECT_PART = "task:select", "task:select-or-reject"
EFFECT_TOOLS = {"incident:command": "설비 명령", "enterprise:WO_CREATE": "정비 요청",   # 바깥 시스템에 효과를 내는 서비스
                **effect_parts.EFFECTS}                                                 # C2: MCP 쓰기 · ERP 발주 · 정비 수행 모사 · 입고 확인
# C2: 승인 경로가 확정하는 발주 값의 자료형 (분기 조건 approved_amount > 300 의 값)
SERVER_VALUE_TYPES = {"approved_amount": "Number", "approved_qty": "Number", "approved_unit_price": "Number",
                      "approved_supplier": "Text", "approved_supplier_name": "Text", "approved_part_no": "Text",
                      "approved_option": "Object"}
FIELD_TYPES = ("text", "textarea", "number", "integer", "boolean", "select", "object", "array")
DATA_TYPE = {"text": "Text", "textarea": "Text", "select": "Text", "number": "Number", "integer": "Number",
             "boolean": "Boolean", "object": "Object", "array": "Array"}
OPS = ("==", "!=", ">", ">=", "<", "<=")
DEF_ID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_.-]{0,62}$")


class BpmnError(ValueError):
    """XML 을 읽을 수 없거나 흐름이 없어 매핑 화면을 열 수 없음."""
    def __init__(self, reason: str, problems: list[dict] | None = None):
        super().__init__(reason)
        self.problems = problems or [problem(None, "xml", reason)]


DECISION_SERVER = "hyd-dmn"      # 판단 · 제안(task:decide)이 부르는 판단 서비스(mcp_registry.BASE_SERVERS)


#: 그림을 고쳐야 풀리는 문제의 칸 이름 — 화면이 단계 줄이 아니라 그림 위에 모아 보이고 [고친 그림 가져오기]로 이끈다(그 밖의 이름은 단계 설정으로 푼다)
DRAWING_FIELDS = ("flow", "loop", "element", "event", "attached", "id", "end")


def problem(where: dict | None, field: str, reason: str, **at) -> dict:
    """사전 검사 한 줄: where = {kind, id, name}(그림의 자리), field = 매핑 칸 이름, reason = 사람이 읽는 사유. at = 그 칸 안의 자리(row = 칸 목록의
    몇 번째 줄 · key = 설정 칸 이름). where.at 은 화면의 「정할 것」 줄이다 — 화살표의 문제는 그 갈림, 레인 · 끝 · 흐름 전체의 문제는 없음."""
    out = {"field": field, "reason": reason, **{k: v for k, v in at.items() if v is not None}}
    if where:
        kind = where.get("kind")
        out["where"] = {"kind": kind, "kind_label": KIND_LABEL.get(kind, ""), "id": where.get("id"), "name": where.get("name") or "",
                        "at": where.get("gateway") if kind == "flow" else where.get("id") if kind in ("task", "start", "boundary", "gateway") else None}
    return out


def _local(tag: str) -> tuple[str | None, str]:
    if tag.startswith("{"):
        ns, _, name = tag[1:].partition("}")
        return ns, name
    return None, tag


def _name(el) -> str:
    return " ".join(str(el.get("name") or "").split())


def _label(item: dict) -> str:
    return f"「{item['name']}」" if item.get("name") else f"이름 없는 {KIND_LABEL.get(item.get('kind'), '상자')}"


# ---------------------------------------------------------------- 1. 읽기
def parse_bpmn(xml_text: str) -> dict:
    if not isinstance(xml_text, str) or not xml_text.strip():
        raise BpmnError("빈 파일입니다. bpmn.io에서 [Download BPMN diagram]으로 받은 .bpmn 파일을 고르세요")
    if len(xml_text) > TEXT_MAX:
        raise BpmnError(f"흐름 그림(.bpmn)은 {TEXT_MAX:,}자 이하여야 합니다(지금 {len(xml_text):,}자)")
    upper = xml_text.upper()
    # 파일 어디에 있든(P5-15 — 앞부분만 보면 긴 주석 뒤의 DOCTYPE 이 지나갔다). 이 검사가 흐름 XML 을 읽는 모든 길(가져오기 · 출발본 · 수업 판정)의 하나다
    if "<!DOCTYPE" in upper or "<!ENTITY" in upper:
        raise BpmnError("DOCTYPE · ENTITY 선언이 있는 XML은 읽지 않습니다. bpmn.io에서 받은 파일에는 이 선언이 없습니다")
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as e:
        line, col = getattr(e, "position", (None, None))
        # 파서 원문(영문 'unclosed token …')은 학생이 읽을 글이 아니다 — 위치와 할 일만 말한다(2026-10-25 수업 한 바퀴)
        raise BpmnError(f"XML을 읽을 수 없습니다 ({line}행 {col}열). 파일이 잘렸거나 고치다 깨졌습니다. bpmn.io에서 [Download BPMN diagram]으로 다시 받아 가져오세요") from e
    ns, tag = _local(root.tag)
    if ns != BPMN_NS or tag != "definitions":
        # 학생 문장 — XML 요소 이름(bpmn:definitions)을 보이지 않고 할 일을 말한다(한바퀴3 13 실습)
        raise BpmnError("BPMN 2.0 흐름 그림 파일이 아닙니다. bpmn.io에서 [Download BPMN diagram]으로 받은 .bpmn 파일을 고르세요")
    processes = [p for p in root.findall(f"{{{BPMN_NS}}}process")]
    with_nodes = [p for p in processes if any(_local(c.tag)[1] not in IGNORED for c in p)]
    names = {}
    for part in root.iter(f"{{{BPMN_NS}}}participant"):
        if part.get("processRef"):
            names[part.get("processRef")] = _name(part)
    if not with_nodes:
        raise BpmnError("그림이 비어 있습니다. 시작 원 · 단계 · 끝 원을 그린 뒤 다시 가져오세요")
    if len(with_nodes) > 1:
        listed = " · ".join(f"「{names[p.get('id')]}」" if names.get(p.get("id")) else "이름 없는 풀" for p in with_nodes)
        raise BpmnError(f"단계가 든 풀이 {len(with_nodes)}개입니다({listed}). 풀 하나 안에 레인으로 나눠 그리세요")
    proc = with_nodes[0]
    out = {"process": {"id": proc.get("id") or "", "name": _name(proc) or names.get(proc.get("id")) or ""},
           "tasks": [], "starts": [], "ends": [], "boundaries": [], "gateways": [], "flows": [], "lanes": [], "problems": [],
           "notices": _outside_notices(root)}
    seen: dict[str, str] = {}

    def node(el, kind: str) -> dict | None:
        nid = el.get("id")
        item = {"id": nid or "", "name": _name(el), "kind": kind}
        if not nid:
            out["problems"].append(problem(item, "id", "그림 파일에서 이 요소의 id가 빠졌습니다. 지우고 다시 그리세요"))
            return None
        if nid in seen:
            out["problems"].append(problem(item, "id", f"그림 파일에 같은 id({nid})가 두 번 있습니다. 하나를 지우고 다시 그리세요"))
            return None
        seen[nid] = kind
        return item

    def definitions_of(el) -> list[str]:
        return [_local(c.tag)[1] for c in el if _local(c.tag)[1].endswith("EventDefinition")]

    for el in proc:
        ns, tag = _local(el.tag)
        if ns != BPMN_NS:
            continue                                   # 확장 요소(bioc · color 등)는 그림 정보일 뿐
        if tag in TASK_TYPES:
            item = node(el, "task")
            if item is None:
                continue
            item["bpmn_type"], item["type_label"] = tag, TASK_TYPES[tag]
            if any(_local(c.tag)[1] in ("standardLoopCharacteristics", "multiInstanceLoopCharacteristics") for c in el):
                out["problems"].append(problem(item, "loop", "단계 아래의 반복 표시는 실행하지 않습니다. 표시를 지우고, 되돌아가는 화살표와 X 마름모로 그리세요"))
            out["tasks"].append(item)
        elif tag == "startEvent":
            item = node(el, "start")
            if item is None:
                continue
            defs = definitions_of(el)
            item["definition"] = "message" if defs == ["messageEventDefinition"] else "none" if not defs else None
            if item["definition"] is None:
                out["problems"].append(problem(item, "event", "이 모양의 시작 원은 쓰지 않습니다. 경보로 시작하면 봉투가 든 원, 사람이 시작하면 빈 원으로 바꾸세요"))
            out["starts"].append(item)
        elif tag == "endEvent":
            item = node(el, "end")
            if item is None:
                continue
            defs = definitions_of(el)
            item["definition"] = ("none" if not defs else "escalation" if defs == ["escalationEventDefinition"] else None)
            if item["definition"] is None:
                out["problems"].append(problem(item, "event", ("다른 길까지 모두 멈추는 끝 원은 실행하지 않습니다" if "terminateEventDefinition" in defs
                                                               else "이 모양의 끝 원은 쓰지 않습니다") + ". 빈 끝 원으로 바꾸세요"))
            out["ends"].append(item)
        elif tag == "boundaryEvent":
            item = node(el, "boundary")
            if item is None:
                continue
            item["attached_to"] = el.get("attachedToRef") or ""
            item["interrupting"] = (el.get("cancelActivity") or "true").lower() != "false"
            defs = [c for c in el if _local(c.tag)[1].endswith("EventDefinition")]
            timer = None
            if len(defs) != 1 or _local(defs[0].tag)[1] != "timerEventDefinition":
                out["problems"].append(problem(item, "event", "단계의 테두리에는 시계만 붙일 수 있습니다. 시계로 바꾸거나 지우세요"))
            else:
                parts = {_local(c.tag)[1]: (c.text or "").strip() for c in defs[0]}
                if parts.get("timeDate") or parts.get("timeCycle"):
                    out["problems"].append(problem(item, "event", "시계는 「몇 분 뒤」로만 씁니다. 날짜나 되풀이로 정한 시계는 실행하지 않습니다. 그림에서 Duration으로 바꾸세요"))
                timer = parts.get("timeDuration") or None
            # C2: 멈추지 않는(점선) 경계 타이머 = 알림 가지(예: 승인 지연 알림). 붙은 task 는 계속 기다리고, 타이머 가지가 따로 흐른다(engine.non_interrupting)
            item["timer"] = timer
            out["boundaries"].append(item)
        elif tag in GATEWAY_TYPES:
            item = node(el, "gateway")
            if item is None:
                continue
            item["gateway_type"], item["type_label"], item["default"] = tag, GATEWAY_TYPES[tag], el.get("default") or None
            out["gateways"].append(item)
        elif tag == "sequenceFlow":
            item = node(el, "flow")
            if item is None:
                continue
            item["source"], item["target"] = el.get("sourceRef") or "", el.get("targetRef") or ""
            cond = el.find(f"{{{BPMN_NS}}}conditionExpression")
            item["condition_xml"] = (cond.text or "").strip() if cond is not None and (cond.text or "").strip() else None
            out["flows"].append(item)
        elif tag == "laneSet":
            _lanes(el, out["lanes"])
        elif tag in UNSUPPORTED:
            item = {"id": el.get("id") or "", "name": _name(el),
                    "kind": "gateway" if tag.endswith("Gateway") else "event" if "Event" in tag else "task"}
            seen.setdefault(item["id"], item["kind"])
            out["problems"].append(problem(item, "element", UNSUPPORTED[tag]))
            out.setdefault("unsupported", []).append(item["id"])
        elif tag not in IGNORED:
            out["problems"].append(problem({"kind": "process", "id": el.get("id") or "", "name": _name(el)}, "element",
                                           f"이 요소({tag})는 실행하지 않습니다. 지우고 단계 · 마름모 · 시계로 그리세요"))
    nodes = {i["id"] for k in ("tasks", "starts", "ends", "boundaries", "gateways") for i in out[k]}
    for f in out["flows"]:
        for end, label in ((f["source"], "출발"), (f["target"], "도착")):
            if end not in nodes:
                if end in seen:
                    continue                          # 실행하지 않는 상자에 이어진 화살표 — 그 상자의 문제가 이미 말한다
                out["problems"].append(problem(f, "flow", f"화살표의 {label} 쪽이 끊겨 있습니다. 상자에 다시 이으세요"))
    tasks = {t["id"] for t in out["tasks"]}
    for b in out["boundaries"]:
        if b["attached_to"] not in tasks:
            out["problems"].append(problem(b, "attached", "시계가 단계의 테두리에 붙어 있지 않습니다. 단계 위로 끌어다 붙이세요"))
    lane_of = {}
    for lane in out["lanes"]:
        for n in lane["nodes"]:
            lane_of[n] = lane["id"]
    for k in ("tasks", "starts", "ends", "boundaries", "gateways"):
        for item in out[k]:
            item["lane"] = lane_of.get(item["id"]) or (lane_of.get(item.get("attached_to")) if k == "boundaries" else None)
    gateways = {g["id"] for g in out["gateways"]}
    for f in out["flows"]:                             # 화살표의 문제를 붙일 갈림(problem 의 where.at)
        f["gateway"] = f["source"] if f["source"] in gateways else None
    out["order"] = _drawn_order(out)
    return out


def _outside_notices(root) -> list[dict]:
    """풀 밖으로 이어진 점선 화살표(메시지 흐름) — 실행하지 않는다. 전에는 말없이 빠졌다."""
    lines = [m for m in root.iter(f"{{{BPMN_NS}}}messageFlow")]
    if not lines:
        return []
    pools = {p.get("id"): _name(p) for p in root.iter(f"{{{BPMN_NS}}}participant")}
    outside = list(dict.fromkeys(f"「{pools[m.get(end)]}」" for m in lines for end in ("sourceRef", "targetRef") if pools.get(m.get(end))))
    return [problem({"kind": "process", "id": "", "name": ""}, "element",
                    f"다른 풀{'(' + ' · '.join(outside) + ')' if outside else ''}과 주고받는 점선 화살표 {len(lines)}개는 그림에만 남고 실행하지 않습니다. "
                    "바깥에 알리거나 물어볼 일은 「승인 뒤 MCP 호출」 단계로 그리세요")]


def _drawn_order(parsed: dict) -> list[str]:
    """화면의 「정할 것」 줄 차례: 시작에서 화살표를 따라 만나는 차례(시작 · 단계 · 그 단계에 붙은 시계 · 나가는 화살표가 둘 이상인 X 갈림).
    이어지지 않은 것은 그림에 적힌 차례로 뒤에 붙는다."""
    g = _Graph(parsed)
    shown = lambda n: g.nodes[n]["kind"] in ("start", "task", "boundary") or (
        g.nodes[n]["kind"] == "gateway" and g.nodes[n]["gateway_type"] == "exclusiveGateway" and len(g.out[n]) > 1)
    out, seen, queue = [], set(), [s["id"] for s in parsed["starts"]] + [n for n in g.nodes]
    while queue:
        n = queue.pop(0)
        if n in seen:
            continue
        seen.add(n)
        if shown(n):
            out.append(n)
        for b in g.attached.get(n, []):
            if b not in seen:
                seen.add(b)
                out.append(b)
        # 바로 뒤를 먼저 — 한 길을 따라가다 갈림을 만나면 그 가지들을 차례로
        queue[:0] = [m for m in g.succ(n) if m not in seen] + [f["target"] for b in g.attached.get(n, []) for f in g.out.get(b, []) if f["target"] not in seen]
    return out


def _lanes(lane_set, out: list) -> None:
    """레인은 가장 안쪽 레인이 담당이다(childLaneSet 안쪽이 바깥을 덮어쓴다)."""
    for lane in lane_set.findall(f"{{{BPMN_NS}}}lane"):
        refs = [(r.text or "").strip() for r in lane.findall(f"{{{BPMN_NS}}}flowNodeRef") if (r.text or "").strip()]
        out.append({"id": lane.get("id") or "", "name": _name(lane), "kind": "lane", "nodes": refs})
        child = lane.find(f"{{{BPMN_NS}}}childLaneSet")
        if child is not None:
            _lanes(child, out)


def xml_sha256(xml_text: str) -> str:
    return hashlib.sha256(xml_text.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------- 2. 부품 목록 (기준 정의에서 읽음)
def _part_kind(a: dict) -> str:
    if engine.is_agent(a):
        return "agent"
    return "service" if a.get("type") == "serviceTask" else "human"


def catalog(base: dict, users: list[dict] | None = None, *, include_handover=True) -> dict:
    """기준 정의(it/process/definitions/<운영판>.json)의 activity → 시나리오 부품. 부품은 그 activity 의 계약(type · role · agent ·
    agentMode · orchestration · decision · tool · instruction · inputData · outputData · checkpoints · duration)과 폼을 그대로 쓴다.
    시계는 그림에 그린 것만 쓴다. include_handover=False 는 교대 정의의 단계를 이 목록에 옮길 때의 안쪽 호출이다."""
    handover_catalog = None
    if include_handover and base.get('processDefinitionId') != 'shift_handover':
        source = DEFINITIONS / 'shift_handover_v1.json'
        handover_catalog = catalog(json.loads(source.read_text(encoding='utf8')), users, include_handover=False)
    forms = base.get("forms") or {}
    roles = {r["name"]: r for r in base.get("roles") or []}
    events = base.get("events") or []
    parts = []
    for a in base.get("activities") or []:
        tool = a.get("tool") or ""
        if tool in effect_parts.BY_TOOL:        # 기준 흐름이 쓰는 승인 뒤 실행 부품(결과 보고 등)은 아래 일반 부품 목록이 설정과 함께 싣는다
            continue
        if any(p["tool"] == tool for p in parts):
            # 같은 부품을 두 갈래에 둔 기준 흐름(설비 명령 뒤 · 정비 요청만의 정비 요청 등록과 효과 확인)은 부품 하나다 — 단계는 tool 로 판정한다
            # (instances.CONTROL_TOOLS). 첫 단계의 계약을 부품으로 싣는다
            continue
        form_id = tool.split(":", 1)[1] if tool.startswith("formHandler:") else None
        contract = {k: deepcopy(v) for k, v in a.items() if k not in ("id", "name", "attachedEvents")}
        parts.append({"key": a["id"], "group": "scenario", "name": a.get("name") or a["id"], "kind": _part_kind(a),
                      "role": a.get("role"), "agent": a.get("agent"), "tool": tool, "form_id": form_id,
                      "form": deepcopy(forms.get(form_id)) if form_id else None,
                      "inputs": list(a.get("inputData") or []), "outputs": list(a.get("outputData") or []),
                      "approval": tool == APPROVAL_TOOL, "effect": EFFECT_TOOLS.get(tool),
                      "server_values": list(SELECT_SERVER_VALUES) if tool == APPROVAL_TOOL else [],
                      "contract": contract})
    for part in parts:
        if part["tool"] == "enterprise:WO_CREATE":
            part["config"] = {"window_var": "정비 예정 시간이 담긴 값", "mail": "정비 요청 뒤 공지 메일"}
    # 조치 카드 승인은 거절도 내는 것(task:select-or-reject) 하나로 싣는다 — 기준 흐름의 승인 단계를 그 이름으로 바꿔 넣는다
    parts = [_rejectable(p) if p["key"] == SELECT_PART and p["tool"] == APPROVAL_TOOL else p for p in parts]
    if handover_catalog:
        for part in handover_catalog['parts']:
            if part['key'] not in ('task:draft', 'task:sender', 'task:receiver'):
                continue
            item = deepcopy(part)
            item.update(key='handover:'+part['key'], name='교대 · '+part['name'])
            parts.append(item)
    # C2 (확정 흐름 2026-10-09): '판단 · 제안' 에이전트 task 하나 — 기준의 순위 · 카드 작성(task:rank) 계약을 그대로 쓰되(같은 폼 · 같은 결과
    # decision · decision_id, 승인 경로가 믿는 값), 앞 단계 없이 경보 값만 받는다. 에이전트가 그 안에서 진단 → 후보 → 규정 → 순위(evaluate_cards)를
    # 하고 카드를 낸다(submit_decision). 과정은 실행 화면의 실시간 기록으로 보인다. 지시문은 매핑의 instruction 으로 바꿀 수 있다.
    rank = next((p for p in parts if p["key"] == "task:rank" and p["kind"] == "agent"), None)
    diag = next((p for p in parts if p["key"] == "task:diagnose" and p["kind"] == "agent"), None)
    if rank is not None and diag is not None and rank.get("form") and diag.get("form"):
        # 결과 = 진단(cause · failure_mode · guide_card) + 카드(decision · decision_id). 진단 칸은 선택(업무 경보 — 재고 · 운전시간 — 에는 센서
        # 진단이 없을 수 있다). 처리 건의 원인 진단 · 사건 카드는 AI 가 옮겨 적은 guide_card 가 아니라 등록한 판단 기록의 서버 진단이고
        # (instances.incident_card), cause · failure_mode 는 그 판단의 원인과 같아야 한다(instances.decision_cause_gaps). 승인하는 명령의
        # 기준은 판단 카드다(machine — 가이드 카드는 명령을 싣지 않는다)
        fields = [dict(f, required=False) for f in deepcopy(diag["form"].get("fields_json") or [])] + deepcopy(rank["form"].get("fields_json") or [])
        outs = [f["key"] for f in fields]
        contract = deepcopy(rank["contract"])
        contract.update(name="판단 · 제안", description="판단 · 제안", inputData=list(ALERT_START_VALUES), outputData=outs,
                        tool=DECIDE_TOOL,
                        instruction="이 처리 건의 근거를 모두 조회해 원인 · 상황을 진단하고(diagnose), 후보 조치를 규정 · 회사 목표(BSC) · 성과 지표로 "
                                    "비교해 순위를 매긴 뒤(evaluate_cards) 추천 1장과 지는 대안을 카드로 제출한다(submit_decision). "
                                    "승인 전에는 조회 · 계산만 한다.")
        parts.append(dict(deepcopy(rank), key="task:decide", name="판단 · 제안 (에이전트 한 번)", inputs=list(ALERT_START_VALUES),
                          outputs=outs, tool=DECIDE_TOOL, form_id="decide", form={"fields_json": fields},
                          contract=contract, group="general"))
    general = [{"key": "human", "group": "general", "name": "담당자 입력", "kind": "human"},
               {"key": "agent", "group": "general", "name": "AI 에이전트 작업", "kind": "agent"},
               deepcopy(approval_part.PART)]                  # 캡스톤 G1: 에이전트가 낸 안 중 하나를 고르고 승인 · 반려
    # C2: 승인 뒤 실행 부품(시스템 task) — 시나리오에 묶이지 않은 일반 부품. 설정은 매핑의 tasks[<id>].config (effect_parts.PARTS 의 config 설명)
    general += [{"key": key, "group": "general", "name": spec["name"], "kind": "service", "tool": spec["tool"],
                 "effect": EFFECT_TOOLS.get(spec["tool"]), "approval": False, "outputs": list(spec["outputs"]),
                 "inputs": list(spec.get("inputs") or []), "config": deepcopy(spec["config"]), "help": spec["help"]}
                for key, spec in effect_parts.PARTS.items()]
    role_list = []
    for r in base.get("roles") or []:
        role_list.append({"name": r["name"], "endpoint": r.get("endpoint"), "resolutionRule": r.get("resolutionRule"),
                          "human": str(r.get("endpoint") or "").startswith("role:")})
    if handover_catalog:
        for role in handover_catalog['roles']:
            if role['name'] not in {r['name'] for r in role_list}:
                role_list.append(dict(role, human=str(role.get('endpoint') or '').startswith(('role:', 'user:'))))
    known = {r["endpoint"] for r in role_list}
    agents = []
    for u in sorted(users or [], key=lambda u: str(u.get("id"))):
        uid = str(u.get("id") or "")
        if uid.startswith("role:") and not u.get("is_agent") and uid not in known:
            role_list.append({"name": u.get("username") or uid, "endpoint": uid, "human": True,
                              "resolutionRule": f"users 표 역할 {uid} (흐름 가져오기에서 고름)"})
            known.add(uid)
        if u.get("is_agent") and (u.get("agent_type") or "agent") == "agent":
            agents.append({"id": uid, "name": u.get("username") or uid, "goal": u.get("goal"),
                           "tools": [t.strip() for t in str(u.get("tools") or "").split(",") if t.strip()]})   # 비면 등록된 서버 전부
    base_agents = {p["agent"] for p in parts if p["kind"] == "agent" and p.get("agent")}
    for aid in sorted(base_agents - {a["id"] for a in agents}):
        agents.insert(0, {"id": aid, "name": aid, "goal": None})
    agent_role = next((p["role"] for p in parts if p["kind"] == "agent" and p.get("role") in roles), None)
    policy = deepcopy(base.get("alertPolicy") or {})
    start_event = next((e for e in events if e.get("type") == "startEvent"), {})
    # B7: 사람 입력 경보 패턴(오일 분석 등, human_alert.PATTERNS)도 경보 시작으로 고를 수 있다 — 기준 정의의 경보 정책은 그대로 두고
    # 이 목록에만 보탠다(기준 흐름은 이 패턴을 받지 않으므로 배포 흐름이 없으면 사람 검토로 간다).
    from . import human_alert, business_monitor
    # C2: 업무 데이터 감시 경보(ERP 재고 기준 이탈 SPARE_BELOW_MIN)도 같은 방식으로 보탠다(business_monitor.PATTERNS)
    offered = policy.get("patterns") and start_event.get("eventDefinition") == "message"
    human = ({p: c for p, c in human_alert.policy_patterns().items() if p not in (policy.get("patterns") or {})} if offered else {})
    business = ({p: c for p, c in business_monitor.policy_patterns().items() if p not in (policy.get("patterns") or {})}
                if offered else {})
    if human or business:
        policy["patterns"] = dict(policy["patterns"], **human, **business)
    return {"base": {"id": base.get("processDefinitionId"), "version": base.get("version"), "name": base.get("processDefinitionName")},
            "parts": [_shown(p) for p in parts + general] if include_handover else parts + general, "choices": _choices(parts + general),
            "roles": role_list, "agents": agents, "agent_role": agent_role,
            "notify_roles": [{"id": r["endpoint"], "name": r["name"]} for r in role_list if str(r.get("endpoint") or "").startswith("role:")],
            "patterns": list((policy.get("patterns") or {}).keys()), "alert_policy": policy, "human_patterns": list(human),
            "business_patterns": list(business),
            "alert_start": {k: deepcopy(v) for k, v in start_event.items() if k not in ("id", "name")} if start_event.get("eventDefinition") == "message" else None,
            "data": {**(handover_catalog['data'] if handover_catalog else {}),
                     **{d["name"]: deepcopy(d) for d in base.get("data") or [] if isinstance(d, dict) and d.get("name")}},
            "field_types": list(FIELD_TYPES), "ops": list(OPS), "alert_start_values": list(ALERT_START_VALUES),
            "patterns_info": [{"pattern": p, "name": PATTERN_NAMES.get(p) or p, "measured": bool(c.get("tag")), "command": bool(c.get("tag"))}
                              for p, c in (policy.get("patterns") or {}).items()],
            "drawing_fields": list(DRAWING_FIELDS), "report_outcomes": list(effect_parts.REPORT_OUTCOMES),       # 결과 보고의 결과 고르기 — 정본은 effect_parts 한 곳
            "outcomes": [{"value": o, "desc": flow_words.OUTCOMES[o]} for o in effect_parts.REPORT_OUTCOMES]}


def _shown(part: dict) -> dict:
    """단계 종류 하나에 화면이 보일 것을 붙인다: 이름 · 한 줄 설명 · 앞에 있어야 할 단계 · 설정 칸 · 시작 칸(flow_words). 이름이 없는 단계 종류를
    목록에 실으면 여기서 멈춘다(KeyError) — 화면에 원래 이름이 새지 않게."""
    title, desc = flow_words.PARTS[part["key"]]
    config = part.get("config") or {}
    fields = flow_words.FIELDS.get(part["key"], {})
    needs = [v for v in part.get("inputs") or [] if v not in ("sender_notes", "receiver_notes")]
    out = dict(part, title=title, desc=desc, config_fields=[{"key": k, "required": False, **fields[k]} for k in fields if k in config],
               needs={"values": needs, "text": _needs_text(needs)} if needs else None)
    if part.get("tool") == HANDOVER_TOOL:                     # 앞 단계가 아니라 시작 칸에서 받는다
        from .course_policy import HANDOVER
        out["needs"] = None
        out["start_fields"] = [dict(f, **flow_words.START_INPUT.get(f["key"], {})) for f in deepcopy(HANDOVER["mapping"]["start"]["fields"])]
    return out


def _needs_text(values) -> str:
    """받는 값 가운데 무엇이 없으면 어느 단계를 앞에 그려야 하는가 — 여럿이면 만드는 단계가 분명한 것(flow_words.NEEDS 의 차례) 하나로 말한다."""
    first = next((v for v in flow_words.NEEDS if v in values), None)
    return flow_words.NEEDS[first] if first else "앞 단계가 " + " · ".join(f"「{flow_words.value_label(v)}」" for v in values) + " 값을 내야 합니다"


def _choices(parts: list[dict]) -> dict:
    """단계마다 무엇을 먼저 보일지: 그림의 상자 모양 → 하는 쪽(사람 · AI · 시스템), 하는 쪽 → 시작 조건마다 먼저 보일 단계 종류와 접어 둘 것."""
    kinds = {p["key"]: p["kind"] for p in parts}
    who = [{"kind": kind, "label": label,
            **{start: {"first": [k for k in first if k in kinds], "more": [k for k in flow_words.PARTS if kinds.get(k) == kind and k not in first]}
               for start, first in firsts.items()}}
           for kind, label, firsts in flow_words.WHO]
    return {"shapes": dict(flow_words.SHAPES), "who": who}


# ---------------------------------------------------------------- 3. 매핑 (기본값 · 다시 가져오기)
def empty_mapping() -> dict:
    return {"name": "", "start": {}, "lanes": {}, "tasks": {}, "timers": {}, "flows": {}}


def merge_mapping(parsed: dict, old: dict | None, cat: dict) -> tuple[dict, dict]:
    """같은 id 의 앞선 선택을 유지하고, 그림에서 사라진 id 의 선택은 버린다. 새 단계는 비워 둔다(단계 종류는 사람이 고른다). 그림이 이미 말한 것은
    채운다: 흐름 이름, 역할 이름과 같은 레인, 빗금 그은 화살표의 「그 밖의 경우」."""
    old = old if isinstance(old, dict) else {}
    m = empty_mapping()
    m["name"] = str(old.get("name") or "").strip() or parsed["process"]["name"]
    ids = {"tasks": {t["id"] for t in parsed["tasks"]}, "lanes": {l["id"] for l in parsed["lanes"]},
           "timers": {b["id"] for b in parsed["boundaries"]}, "flows": {f["id"] for f in parsed["flows"]}}
    report = {"kept": [], "dropped": [], "new": []}
    for key, known in ids.items():
        for k, v in (old.get(key) or {}).items():
            if k in known:
                m[key][k] = deepcopy(v)
            if key == "tasks":
                report["kept" if k in known else "dropped"].append(k)
    report["new"] = [t["id"] for t in parsed["tasks"] if t["id"] not in m["tasks"]]
    start = old.get("start") if isinstance(old.get("start"), dict) else {}
    if start.get("kind") in ("alert", "human"):
        m["start"] = deepcopy(start)
    else:
        # 메시지 시작은 경보 시작이되, 어느 경보로 시작할지는 사람이 고른다(비워 두면 사전 검사가 고르라고 말한다) — 전에는 감지기
        # 경보 전부를 미리 채워, 고르지 않은 흐름이 배포되면 모든 센서 경보의 경로를 가져갔다
        message = any(s.get("definition") == "message" for s in parsed["starts"])
        m["start"] = {"kind": "alert", "patterns": []} if message else {"kind": "human", "fields": []}
    people = {r["name"] for r in cat["roles"] if r["human"]}
    for lane in parsed["lanes"]:
        if lane["id"] not in m["lanes"] and lane["name"] in people:
            m["lanes"][lane["id"]] = lane["name"]          # 레인 이름이 사람 역할 이름과 같으면 그 역할(사람이 바꿀 수 있음)
    for gw in parsed["gateways"]:
        marked = gw.get("default")
        if gw["gateway_type"] != "exclusiveGateway" or marked not in ids["flows"] or m["flows"].get(marked):
            continue
        for f in parsed["flows"]:                          # 빗금을 다른 화살표로 옮긴 그림: 앞 그림에서 온 「그 밖의 경우」는 걷는다
            if f["source"] == gw["id"] and (m["flows"].get(f["id"]) or {}).get("default"):
                del m["flows"][f["id"]]
        m["flows"][marked] = {"default": True}
    return m, report


def mostly_different(parsed: dict, report: dict) -> bool:
    """앞 그림의 단계가 절반보다 적게 남았는가 — 고친 그림이 아니라 새 흐름일 수 있어 먼저 묻는다(flows_api). 앞 그림이 단계 하나뿐이면 묻지 않는다."""
    before = len(report["kept"]) + len(report["dropped"])
    return before >= 2 and len(report["kept"]) * 2 < before


def suggest_definition_id(parsed: dict) -> str:
    raw = parsed["process"]["id"] or ""
    cand = re.sub(r"[^A-Za-z0-9_.-]", "_", raw).strip("_.-")
    if cand and DEF_ID_RE.match(cand):
        return cand
    return "flow_" + hashlib.sha1(raw.encode()).hexdigest()[:8]


def valid_definition_id(def_id) -> bool:
    return isinstance(def_id, str) and bool(DEF_ID_RE.match(def_id))


# ---------------------------------------------------------------- 4. 정의 만들기 + 사전 검사
def _identifier(name) -> bool:
    return isinstance(name, str) and name.isidentifier() and not keyword.iskeyword(name) and name not in ("True", "False", "None")


def _fields(spec, where: dict, field: str, problems: list) -> list[dict]:
    """칸 목록 [{key, text, type, items?}] 검사. 틀린 줄은 problems 에 몇 번째 줄(row)인지와 까닭을 남기고, 맞는 줄은 돌려준다 — 한 줄이 틀렸다고
    뒤 단계의 「앞에 그 값을 내는 단계가 없다」까지 함께 뜨지 않게."""
    if spec in (None, ""):
        return []
    if not isinstance(spec, list):
        problems.append(problem(where, field, "칸 목록을 읽을 수 없습니다. 칸을 다시 만드세요"))
        return []
    out, keys = [], set()
    for row, f in enumerate(spec):
        f = f if isinstance(f, dict) else {}
        said = lambda reason: problems.append(problem(where, field, reason, row=row))  # noqa: B023 — 이 줄 안에서만 부른다
        key, kind = str(f.get("key") or "").strip(), f.get("type") or "text"
        if not key:
            said("값 이름을 적으세요. 쓰지 않을 칸이면 빼세요"); continue
        if keyword.iskeyword(key):
            said(f"「{key}」{particle(key, '은')} 쓸 수 없는 낱말입니다. 다른 이름을 적으세요"); continue
        if not _identifier(key):
            said(f"「{key}」{particle(key, '은')} 값 이름으로 쓸 수 없습니다. 글자로 시작하고 띄어쓰기와 기호를 빼세요(예: amount)"); continue
        if key in keys:
            said(f"값 이름 「{key}」{particle(key, '이')} 두 번 있습니다. 하나를 다른 이름으로 바꾸세요"); continue
        if key in PROTECTED_OUTPUTS or key == "decision_id":
            said(f"「{key}」{particle(key, '은')} 승인할 때 시스템이 넣는 값의 이름입니다. 다른 이름을 적으세요"); continue
        if kind not in FIELD_TYPES:
            said("칸의 종류를 다시 고르세요"); continue
        item = {"key": key, "text": str(f.get("text") or "").strip() or key, "type": kind}
        if kind == "select":
            items = [str(x).strip() for x in (f.get("items") or []) if str(x).strip()]
            if not items:
                said("고를 값을 적으세요(예: 예, 아니요)"); continue
            if len(set(items)) != len(items):
                said("고를 값이 겹칩니다. 같은 값은 하나만 두세요"); continue
            item["items"] = items
        if f.get("required") is False:
            item["required"] = False
        keys.add(key)
        out.append(item)
    return out


def condition_text(spec: dict) -> str:
    """{var, op, value} → 엔진 조건식(앞 단계 값 기준). 틀리면 ValueError(학생이 읽는 까닭)."""
    var, op, value = spec.get("var"), spec.get("op") or "==", spec.get("value")
    if not _identifier(var):
        raise ValueError("무엇으로 길을 가를지 고르세요")
    if op not in OPS:
        raise ValueError("비교 방법을 다시 고르세요")
    if value is None or isinstance(value, str) and not value.strip():
        raise ValueError(f"「{flow_words.value_label(var)}」{particle(flow_words.value_label(var), '이')} 무엇일 때 이 길로 갈지 정하세요")
    if isinstance(value, (bool, int, float)) and not (isinstance(value, float) and not math.isfinite(value)):
        text = f"{var} {op} {value!r}"
    elif isinstance(value, str) and op in ("==", "!="):
        text = f"{var} {op} {value!r}"
    else:
        raise ValueError("크기를 비교하려면 숫자를 적으세요")
    engine.compile_condition(text)
    return text


_AST_OPS = {ast.Eq: "==", ast.NotEq: "!=", ast.Gt: ">", ast.GtE: ">=", ast.Lt: "<", ast.LtE: "<="}


def comparisons(text: str) -> list[tuple]:
    """조건식 안의 비교 [(값 이름, 비교, 기준)] — 「값 비교 기준」 꼴만. 그 밖의 식(값 둘 · in)은 등록 검사가 본다."""
    out = []
    for n in ast.walk(engine.compile_condition(text)):
        if isinstance(n, ast.Compare) and len(n.ops) == 1 and isinstance(n.left, ast.Name) and isinstance(n.comparators[0], ast.Constant) \
                and type(n.ops[0]) in _AST_OPS:
            out.append((n.left.id, _AST_OPS[type(n.ops[0])], n.comparators[0].value))
    return out


def comparison_problem(info: dict, op: str, value) -> str | None:
    """갈림의 비교 하나가 그 값의 종류와 고를 값에 맞는가 → 까닭 또는 None. 전에는 고를 값에 없는 글이나 종류가 다른 값도 통과해, 돌리면 늘
    「그 밖의 경우」로 갔다."""
    label, kind = info["label"], info["type"]
    if kind == "select":
        names = {x["value"]: x["label"] for x in info["items"]}
        if op not in ("==", "!="):
            return f"「{label}」{particle(label, '은')} 고르는 값이라 「같음」이나 「다름」으로만 비교합니다"
        if value not in names:
            shown = {True: "예", False: "아니요"}.get(value, value) if isinstance(value, bool) else value
            return f"「{shown}」{particle(str(shown), '은')} 「{label}」에서 고를 수 있는 값이 아닙니다. 고를 수 있는 값: {' · '.join(names.values())}"
    elif kind == "boolean" and (not isinstance(value, bool) or op not in ("==", "!=")):
        return f"「{label}」{particle(label, '은')} 예 또는 아니요로 고르세요"
    elif kind == "number" and (isinstance(value, bool) or not isinstance(value, (int, float))):
        return f"「{label}」{particle(label, '은')} 숫자입니다. 기준도 숫자로 적으세요"
    elif kind == "text" and (not isinstance(value, str) or op not in ("==", "!=")):
        return f"「{label}」{particle(label, '은')} 글이라 「같음」이나 「다름」으로만 비교합니다. 크기를 비교하려면 그 칸의 종류를 숫자로 바꾸세요"
    elif not info["branch"]:
        return f"「{label}」{particle(label, '은')} 여러 값이 묶인 기록이라 길을 가르는 데 쓸 수 없습니다. 다른 값을 고르세요"
    return None


class _Graph:
    def __init__(self, parsed: dict):
        self.nodes = {i["id"]: i for k in ("tasks", "starts", "ends", "boundaries", "gateways") for i in parsed[k]}
        self.out, self.inc = {n: [] for n in self.nodes}, {n: [] for n in self.nodes}
        for f in parsed["flows"]:
            if f["source"] in self.nodes and f["target"] in self.nodes:
                self.out[f["source"]].append(f)
                self.inc[f["target"]].append(f)
        self.attached = {}
        for b in parsed["boundaries"]:
            if b["attached_to"] in self.nodes:
                self.attached.setdefault(b["attached_to"], []).append(b["id"])
        self.pred = {n: [] for n in self.nodes}
        for n in self.nodes:
            for m in self.succ(n):
                self.pred[m].append(n)

    def succ(self, n, through=True) -> list[str]:
        return [f["target"] for f in self.out.get(n, [])] + (self.attached.get(n, []) if through else [])

    def reach(self, starts, stop=lambda n: False) -> set[str]:
        """starts 에서 닿는 노드. stop(n) 이면 n 에는 닿되 그 뒤 선은 따르지 않는다(경계 타이머는 따른다 — 승인이 안 된 갈래)."""
        seen, stack = set(), list(starts)
        while stack:
            n = stack.pop()
            if n in seen or n not in self.nodes:
                continue
            seen.add(n)
            stack.extend(self.attached.get(n, []) if stop(n) else self.succ(n))
        return seen

    def components(self) -> list[set[str]]:
        """강한 연결 요소 전부(Tarjan) — 재귀 대신 반복문이라 긴 사슬에서도 재귀 한도로 멈추지 않는다(P5-02: task 1,500개에서 RecursionError).
        나오는 차례 = 뒤 요소 먼저(어떤 요소도 그것이 닿는 요소들보다 늦게 나온다)."""
        index, low, onstack, stack, out, counter = {}, {}, set(), [], [], 0
        for root in self.nodes:
            if root in index:
                continue
            index[root] = low[root] = counter; counter += 1
            stack.append(root); onstack.add(root)
            work = [(root, iter(self.succ(root)))]
            while work:
                v, todo = work[-1]
                for w in todo:
                    if w not in index:
                        index[w] = low[w] = counter; counter += 1
                        stack.append(w); onstack.add(w)
                        work.append((w, iter(self.succ(w))))
                        break
                    if w in onstack:
                        low[v] = min(low[v], index[w])
                else:
                    work.pop()
                    if work:
                        parent = work[-1][0]
                        low[parent] = min(low[parent], low[v])
                    if low[v] == index[v]:
                        comp = set()
                        while True:
                            w = stack.pop(); onstack.discard(w); comp.add(w)
                            if w == v:
                                break
                        out.append(comp)
        return out

    def cyclic(self, comp: set[str]) -> bool:
        return len(comp) > 1 or next(iter(comp)) in self.succ(next(iter(comp)))

    def edges(self) -> dict[str, list[str]]:
        """노드마다 다음 노드 — 등록 검사와 같이 쓰는 모임 검사(definition_registry.uncollected_splits · stuck_joins)의 입력."""
        return {n: self.succ(n) for n in self.nodes}

    def sccs(self) -> list[set[str]]:
        """되돌아가는 선이 만든 요소(둘 이상이거나 자기 자신으로 가는 선)."""
        return [c for c in self.components() if self.cyclic(c)]

    def all_ancestors(self) -> dict[str, set[str]]:
        """노드마다 그 노드에 닿는 모든 앞 노드(되돌아가는 선 안의 노드는 자기 자신도). 강한 연결 요소를 한 덩어리로 묶어 앞에서 뒤로 한 번만
        훑는다 — 노드마다 따로 거슬러 오르면 단계 수의 제곱으로 느려졌다(P5-02)."""
        comps = self.components()
        of = {n: i for i, comp in enumerate(comps) for n in comp}
        anc: dict[int, set[str]] = {}
        for i in reversed(range(len(comps))):            # 앞 요소 먼저(components 차례의 거꾸로)
            got = set(comps[i]) if self.cyclic(comps[i]) else set()
            for n in comps[i]:
                for p in self.pred[n]:
                    j = of[p]
                    if j != i:
                        got |= anc[j]
                        got |= comps[j]
            anc[i] = got
        return {n: anc[of[n]] for n in self.nodes}


class _ValueGraph(_Graph):
    """「여기에 왔을 때 어떤 단계가 끝나 있나」의 그래프: 시계가 울렸을 때 그 시계가 붙은 단계는 아직 끝나지 않았다 — 시계의 앞은 붙은 단계가 아니라
    그 단계의 앞이다. 전에는 붙은 단계가 내는 값(승인 결과)을 시계 뒤의 단계가 쓸 수 있는 것으로 보았다."""
    def succ(self, n, through=True) -> list[str]:
        targets = [f["target"] for f in self.out.get(n, [])]
        return targets + [b for t in targets for b in self.attached.get(t, [])]


def unobservable_patterns(alert_policy: dict | None, cat: dict) -> list[str]:
    """흐름을 여는 경보 가운데 시계열 회복 기준이 없는 것의 이름(alert_policy 머리말 — 회복은 원천의 해제뿐): 사람 입력 경보 · 업무 경보 · 내 시스템이
    보내는 경보(start.declared). 효과 확인(재관측)은 그 기준의 시계열 값으로 회복을 재므로, 그런 흐름에 두면 맞는 조치를 골라도 늘 미달로 끝난다.
    설비 명령도 회복 기준이 있는 경보에서만 낸다(machine — 명령 뒤 회복을 잴 수 없으면 명령을 받지 않는다)."""
    return [c.get("name") or PATTERN_NAMES.get(p) or p for p, c in ((alert_policy or {}).get("patterns") or {}).items() if not c.get("tag")]


def offsite_patterns(alert_policy: dict | None, cat: dict) -> list[str]:
    """흐름을 여는 경보 가운데 가상 설비 밖(내 시스템)에서 오는 것의 이름 — 이 포털이 아는 경보(기준 흐름 · 사람 입력 · 업무 경보)가 아닌 선언한
    경보. 그 설비의 값은 가상 설비 시계열(tag_1s)에 없어, 시계열을 읽는 시운전 확인으로 잴 수 없다."""
    return [c.get("name") or p for p, c in ((alert_policy or {}).get("patterns") or {}).items() if p not in cat["patterns"]]


#: 회복 기준이 있는 경보에서만 하는 단계 → 까닭
_NEEDS_CRITERION = {
    "incident:reobserve": "효과 확인은 경보마다 정해 둔 회복 기준으로 판정하는데, {alerts} 경보에는 그 기준이 없어 늘 미달로 끝납니다. "
                          "결과는 「입고 확인」이나 「담당자 입력」으로 확인하고, 내 시스템의 값이면 「승인 뒤 MCP 호출」로 읽으세요",
    "incident:command": "{alerts} 경보에는 회복 기준이 없어 설비에 명령을 낼 수 없습니다. 이대로 등록하면 승인한 뒤에 멈춥니다. "
                        "설비 명령은 쿨러 · 펌프 · 팬처럼 센서가 낸 경보의 흐름에 두세요"}


def plant_only_problems(activities: list[dict], nodes: dict, alert_policy: dict | None, cat: dict, kind: str | None,
                        start_form: dict | None) -> list[dict]:
    """가상 설비 전용 단계(engine.PLANT_ONLY_TOOLS — 정비 수행 · 시운전 확인 · 효과 확인)를 처리 건의 설비가 가상 설비가 아닐 수 있는 흐름에 두면
    그 칸에서 막는다. 실행(instances._run_service)도 같은 표로 막는다 — 여기는 등록하기 전에 말하는 자리다.
      * 가상 설비 밖(내 시스템)의 경보로 여는 흐름(start.declared): 그 경보의 설비는 가상 설비에 없다.
      * 사람 입력으로 시작하는 흐름: 설비는 시작할 때 사람이 적는다 — 시작 칸 asset 이 가상 설비 셋 중에서 고르는 칸이 아니면 내 설비로도 시작된다.
    효과 확인과 설비 명령은 시계열 회복 기준이 없는 경보(사람 입력 · 업무 경보 — 설비는 가상 설비)로 여는 흐름에서도 막는다(_NEEDS_CRITERION).
    전에는 내 시스템 경보 흐름의 효과 확인 · 시운전만 막아, 그 흐름의 정비 수행과 사람 입력 흐름의 세 단계는 등록 · 배포된 뒤 실행 때 엉뚱한
    까닭으로 실패하거나(설비 시뮬레이터에 없는 설비 → 「시작.bat 으로 시스템을 다시 켠 뒤」) 값 없음을 미달로 판정했다(시운전 확인)."""
    out = []
    blind, offsite = unobservable_patterns(alert_policy, cat), offsite_patterns(alert_policy, cat)
    asset_field = next((f for f in (start_form or {}).get("fields_json") or [] if f.get("key") == "asset"), None)
    fixed = bool(asset_field) and asset_field.get("type") == "select" and set(asset_field.get("items") or []) <= set(ASSETS)
    for a in activities:
        tool = a.get("tool")
        where = nodes[a["id"]]
        if blind and tool in _NEEDS_CRITERION and not (offsite and tool in engine.PLANT_ONLY_TOOLS):
            out.append(problem(where, "part", _NEEDS_CRITERION[tool].format(alerts=" · ".join(f"「{x}」" for x in blind))))
        elif tool not in engine.PLANT_ONLY_TOOLS:
            continue
        elif offsite:
            out.append(problem(where, "part", f"{engine.plant_only_words(tool)}. 이 흐름을 시작하는 {' · '.join(f'「{x}」' for x in offsite)} 경보는 내 시스템의 "
                                              f"경보입니다. {engine.PLANT_ONLY_INSTEAD}"))
        elif kind == "human" and start_form is not None and not fixed:
            out.append(problem(where, "part", f"{engine.plant_only_words(tool)}. 시작 칸 asset의 종류를 「고르기」로 하고 고를 값을 {', '.join(ASSETS)}로 "
                                              f"적으세요. {engine.PLANT_ONLY_INSTEAD}"))
    return out


def _declared(spec, cat: dict, start_node, problems: list) -> list[dict] | None:
    """start.declared(내 시스템이 보내는 경보 종류 [{pattern, name}]) 검사. 돌려줌 = 받을 목록(없으면 []), 문제가 있으면 None(문제는 problems 에)."""
    from .alert_policy import PATTERN_RE
    if spec in (None, []):
        return []
    where = start_node or {"kind": "start", "id": "", "name": ""}
    if not isinstance(spec, list) or len(spec) > 20:
        problems.append(problem(where, "start.declared", "내 경보 종류는 20개까지 적습니다"))
        return None
    out, seen, wrong = [], set(), False
    for row, d in enumerate(spec):
        code = d.get("pattern") if isinstance(d, dict) else None
        name = str(d.get("name") or "").strip() if isinstance(d, dict) else ""
        why = (f"코드 「{code or ''}」{particle(str(code or '빈칸'), '은')} 쓸 수 없습니다. 영문 대문자로 시작하고 대문자 · 숫자 · 밑줄(_)만 씁니다(예: APU_AIR_LEAK). "
               "내 시스템이 보내는 경보의 pattern 값과 같아야 합니다" if not isinstance(code, str) or not PATTERN_RE.match(code) else
               f"{code}{particle(code, '은')} 포털에 등록된 경보입니다. 위 목록에서 고르세요" if code in cat["patterns"] else
               f"{code}의 이름을 적으세요(80자 이내, 예: 공기 누설 의심)" if not name or len(name) > 80 else
               f"{code}{particle(code, '이')} 두 번 있습니다. 하나를 빼세요" if code in seen else None)
        if why:
            problems.append(problem(where, "start.declared", why, row=row))
            wrong = True
            continue
        seen.add(code)
        out.append({"pattern": code, "name": name})
    return None if wrong else out


def check(parsed: dict, mapping: dict, ctx: dict) -> dict:
    """정의 JSON 을 만들고 사전 검사한다. ctx = {catalog, definition_id, version, name, file_name, xml_sha256, taken_names?, other_names?, ai?}
      taken_names  기본 제공 흐름의 이름 → 그 흐름 id(다른 흐름은 그 이름을 쓰지 못한다) · other_names 내 다른 흐름의 이름(같으면 알리기만 한다)
      ai           저장된 답이 있는 AI 단계인가 — ai(tool, agent, pattern, names) 가 AccessDenied 를 내면 그 까닭을 그 단계에 적는다(수업 경계)
    돌려줌: {ok, problems, notices(막지 않는 알림), definition, available:{상자 id: [값]}, texts:{단계 id: 그 단계의 글에 먼저 권할 값}, steps:{단계 id: 실제 담당}, branches, loops}."""
    cat = ctx["catalog"]
    mapping = mapping if isinstance(mapping, dict) else {}
    problems, notices = list(parsed.get("problems") or []), list(parsed.get("notices") or [])
    g = _Graph(parsed)
    whole = {"kind": "process", "id": parsed["process"]["id"], "name": parsed["process"]["name"]}
    parts = {p["key"]: p for p in cat["parts"]}
    roles = {r["name"]: r for r in cat["roles"]}
    agents = {a["id"]: a for a in cat["agents"]}
    lanes = {l["id"]: l for l in parsed["lanes"]}
    lane_role = {k: v for k, v in (mapping.get("lanes") or {}).items() if k in lanes and v}
    task_map = mapping.get("tasks") if isinstance(mapping.get("tasks"), dict) else {}
    activities, forms, used_roles, produced_by, steps = [], {}, [], {}, {}
    refused = set()                                    # 단계 종류나 에이전트를 바꿔야 하는 AI 단계
    made: dict[tuple, dict] = {}                       # (단계 id 또는 'start', 값 이름) → 학생이 만든 칸
    start_spec = mapping.get("start") if isinstance(mapping.get("start"), dict) else {}
    start_values: list[str] = []
    start_form = None

    # -- 시작 조건
    starts = parsed["starts"]
    if not starts:
        problems.append(problem(whole, "event", "시작 원이 없습니다. 왼쪽 끝에 시작 원을 그리고 첫 단계로 이으세요"))
    for s in starts[1:]:
        problems.append(problem(s, "event", "시작 원은 하나만 둡니다. 나머지를 지우세요"))
    start_node = starts[0] if starts else None
    alert_policy = None
    kind = start_spec.get("kind")
    if kind == "alert":
        chosen = [p for p in (start_spec.get("patterns") or []) if isinstance(p, str)]
        unknown = [p for p in chosen if p not in cat["patterns"]]
        declared = _declared(start_spec.get("declared"), cat, start_node, problems)
        if not cat["alert_start"] or not cat["patterns"]:
            problems.append(problem(start_node, "start", "이 포털의 기준 흐름에 경보로 시작하는 조건이 없어 경보로 시작할 수 없습니다"))
        elif unknown:
            # 고르는 목록(patterns)은 이 포털에 등록된 경보다 — 모르는 코드를 조용히 새 경보로 받으면 오타가 아무 경보도 받지 않는 흐름이 된다.
            # 내 시스템이 보내는 새 경보 종류는 따로 선언한다(start.declared — 코드와 이름)
            problems.append(problem(start_node, "start.patterns",
                                    f"포털에 등록된 경보가 아닙니다: {', '.join(unknown)}. 고를 수 있는 경보는 "
                                    f"{' · '.join(PATTERN_NAMES.get(p) or p for p in cat['patterns'])}입니다. 내 시스템이 보내는 경보면 「내 경보 종류」에 코드와 이름을 적으세요"))
        elif declared is not None and not chosen and not declared:
            problems.append(problem(start_node, "start.patterns", "어떤 경보가 나면 시작할지 하나 이상 고르세요. 내 시스템이 보내는 경보면 「내 경보 종류」에 적으세요"))
        elif declared is not None:
            policy = cat["alert_policy"]
            alert_policy = {"patterns": {**{p: deepcopy(policy["patterns"][p]) for p in cat["patterns"] if p in chosen},
                                         **{d["pattern"]: {"requireClear": True, "name": d["name"]} for d in declared}},
                            "unsupported": deepcopy(policy.get("unsupported"))}
        start_values = list(ALERT_START_VALUES)
    elif kind == "human":
        fields = _fields(start_spec.get("fields"), start_node or {"kind": "start", "id": "", "name": ""}, "start.fields", problems)
        start_form = {"fields_json": fields}
        start_values = [f["key"] for f in fields]
        made.update({("start", f["key"]): f for f in fields})
    else:
        problems.append(problem(start_node, "start", "언제 시작할지 고르세요. 경보가 나면 시작하거나, 사람이 직접 시작합니다"))
    patterns = list((alert_policy or {}).get("patterns") or {})
    names = {**{a["id"]: a["name"] for a in cat["agents"]}, **{p: c["name"] for p, c in ((alert_policy or {}).get("patterns") or {}).items() if c.get("name")}}

    def person(t, m, own=None) -> dict | None:
        """사람 단계를 맡을 역할: 그 단계에서 고른 역할 → 레인의 역할 → 그 단계 종류가 정한 역할(own). 정한 곳을 steps 에 남겨 화면이 「구매 담당(레인에서)」
        처럼 보인다. 전에는 계약이 있는 단계 종류가 레인을 보지 않아, 레인에 구매 담당을 골라도 승인이 운전원에게 갔다."""
        lane = lane_role.get(t.get("lane") or "")
        rname, source = (m["role"], "step") if m.get("role") else (lane, "lane") if lane else (own, "part")
        r = roles.get(rname or "")
        if rname and (r is None or not r["human"]):
            problems.append(problem(t, "role", f"{'레인에서 고른 ' if source == 'lane' else ''}「{rname}」{particle(rname, '은')} "
                                               f"{'역할 목록에 없습니다' if r is None else '사람이 맡는 역할이 아닙니다'}. 이 단계를 맡을 역할을 고르세요"))
            return None
        if r is None:
            problems.append(problem(t, "role", "누가 맡을지 고르세요. 레인에 역할을 정해 두면 그 레인의 사람 단계가 모두 따릅니다"))
            return None
        steps[t["id"]] = {"role": r["name"], "role_from": source}
        return r

    def performer(t, m) -> dict | None:
        """AI 단계를 맡을 에이전트 — 비었으면 비었다고, 없는 에이전트면 없다고 말한다(대신 고르지 않는다). 전에는 판단 · 제안과 교대 초안만 비워 둬도 검사를
        통과해 기본 에이전트가 돌았다."""
        aid = m.get("agent")
        if not aid:
            problems.append(problem(t, "agent", "어느 AI 에이전트가 맡을지 고르세요")); return None
        if aid not in agents:
            problems.append(problem(t, "agent", "고른 AI 에이전트가 이제 없습니다. 다른 에이전트를 고르세요")); return None
        steps[t["id"]] = {"agent": aid, "agent_name": agents[aid]["name"]}
        return agents[aid]

    # -- 단계 → 단계 종류
    for t in parsed["tasks"]:
        m = task_map.get(t["id"]) if isinstance(task_map.get(t["id"]), dict) else {}
        key = m.get("part")
        if not key:
            problems.append(problem(t, "part", "이 단계에서 무엇을 하는지 단계 종류를 고르세요")); continue
        p = parts.get(key)
        if p is None:
            problems.append(problem(t, "part", "고른 단계 종류가 이제 없습니다. 다시 고르세요")); continue
        inputs = [v for v in (m.get("inputs") or []) if isinstance(v, str) and v.strip()]
        bad = [v for v in inputs if not _identifier(v)]
        if bad:
            problems.append(problem(t, "inputs", f"받을 값 {' · '.join(f'「{v}」' for v in bad)}의 이름을 읽을 수 없습니다. 목록에서 다시 고르세요")); continue
        config = m.get("config") if isinstance(m.get("config"), dict) else {}
        wrong = _config_problems(p, config, cat)
        problems.extend(problem(t, "config", reason, key=k) for k, reason in wrong)
        title = t["name"] or p["title"]
        if p["group"] == "scenario" or p.get("contract"):     # 기준 정의의 단계와 그 계약을 쓰는 일반 단계(판단 · 제안, 조치 후보 승인 · 반려)
            a = deepcopy(p["contract"])
            a["id"], a["name"] = t["id"], title
            if p["kind"] == "human":
                # 승인은 누가 하는지가 그 흐름의 내용이라 기준 흐름의 역할(운전원)로 대신 채우지 않는다. 책임자 확인 · 교대는 단계 종류가 곧 역할이다
                r = person(t, m, None if p.get("approval") else p.get("role"))
                if r is None:
                    continue
                a["role"] = r["name"]
            if p["kind"] == "agent":
                agent = performer(t, m)
                if agent is None:
                    continue
                # 2026-10-23 점검: 판단 · 제안은 판단 서비스의 evaluate_cards · submit_decision 을 부른다. 도구를 골라 둔 에이전트에
                # 판단 서비스가 없으면 사전 검사는 통과하고 실행 때 그 단계가 실패했다(실습 6-5 · 6-7: 4회차 에이전트를 붙인다)
                if p["key"] == "task:decide" and agent.get("tools") and DECISION_SERVER not in agent["tools"]:
                    problems.append(problem(t, "agent", f"「{agent['name']}」{particle(agent['name'], '은')} 판단 서비스({DECISION_SERVER})를 쓰지 않아 이 단계를 할 수 없습니다. "
                                                        f"[AI 에이전트] 화면에서 도구 서버에 {DECISION_SERVER}{particle(DECISION_SERVER, '을')} 더하거나 다른 에이전트를 고르세요")); continue
                a["agent"] = agent["id"]
                if p["key"] == "task:decide" and str(m.get("instruction") or "").strip():
                    a["instruction"] = str(m["instruction"]).strip()          # C2: 시나리오마다 판단 지시문(시나리오 에이전트)을 바꾼다
            if p["form_id"]:
                forms[p["form_id"]] = deepcopy(p["form"])
            # 시스템 · 에이전트 단계의 담당은 단계 종류가 정한다(레인 이름은 그림 정보) — 사람 단계만 위에서 역할을 바꾼다
            if p["tool"] == "enterprise:WO_CREATE" and config:
                a["service"] = deepcopy(config)               # C2: 정비 요청의 선택 설정 — 정비 시각이 담긴 값(window_var) · 공지 메일(mail)
        elif key in effect_parts.PARTS:                        # C2: 승인 뒤 실행 단계
            sys_role = next((r["name"] for r in cat["roles"] if r.get("endpoint") == engine.SYSTEM_USER), None)
            a = effect_parts.activity_for(key, dict(t, name=title), config, inputs, sys_role)
        elif key == approval_part.KEY:                       # 캡스톤 G1: 일반 사람 승인(안 고르기) — 설정은 tasks[<id>].config
            r = person(t, m)
            if r is None:
                continue
            a = approval_part.activity_for(dict(t, name=title), m.get("config"), inputs, r["name"])
            forms[approval_part.FORM_ID] = deepcopy(approval_part.FORM)
        elif key == "human":
            r = person(t, m)
            fields = _fields(m.get("fields"), t, "fields", problems)
            if r is None:
                continue
            fid = _form_id(t["id"], forms)
            forms[fid] = {"fields_json": fields}
            made.update({(t["id"], f["key"]): f for f in fields})
            a = {"id": t["id"], "name": title, "type": "userTask", "role": r["name"], "tool": f"formHandler:{fid}",
                 "agent": None, "instruction": str(m.get("instruction") or ""), "inputData": inputs,
                 "outputData": [f["key"] for f in fields], "checkpoints": [], "duration": 1, "description": title}
        else:                                                   # agent
            agent = performer(t, m)
            instruction = str(m.get("instruction") or "").strip()
            if not instruction:
                problems.append(problem(t, "instruction", "AI 에이전트가 할 일을 지시문에 적으세요"))
            outs = _fields([o if isinstance(o, dict) else {"key": o} for o in (m.get("outputs") or [])], t, "outputs", problems)
            if not outs and not m.get("outputs"):
                problems.append(problem(t, "outputs", "AI 에이전트가 낼 값을 하나 이상 적으세요. 다음 단계가 이 값을 받습니다"))
            if agent is None or not instruction or not outs:
                continue
            fid = _form_id(t["id"], forms)
            forms[fid] = {"fields_json": outs}
            made.update({(t["id"], f["key"]): f for f in outs})
            a = {"id": t["id"], "name": title, "type": "userTask", "role": cat["agent_role"], "agent": agent["id"],
                 "agentMode": "COMPLETE", "orchestration": engine.AGENT_ORCH, "tool": f"formHandler:{fid}", "instruction": instruction,
                 "inputData": inputs, "outputData": [o["key"] for o in outs],
                 "checkpoints": ["승인 전에는 조회 · 계산 · 보고서만 한다 (설비 명령 · 업무 쓰기 없음)"], "duration": 1,
                 "description": title}
        if a.get("service") is not None or a.get("approval") is not None:
            if wrong:
                continue
            try:
                (approval_part if a.get("approval") is not None else effect_parts).validate(a)
            except ValueError as e:
                problems.append(problem(t, "config", str(e).split(": ", 1)[-1])); continue
        if ctx.get("ai") and p["kind"] == "agent":
            # AI 가 답을 낼 수 있는 단계인가 — 저장된 답이 없는 에이전트 · 경보면 여기서 말한다. 전에는 등록 · 배포를 다 지나 경보가 난 뒤 AI 단계에서 거절됐다
            for pattern in patterns or [None]:
                try:
                    ctx["ai"](a["tool"], a["agent"], pattern, names)
                except ValueError as e:
                    problems.append(problem(t, "agent" if a["tool"] in (DECIDE_TOOL, HANDOVER_TOOL) else "part", str(e)))
                    refused.add(t["id"])
                    break
        attached = [b["id"] for b in parsed["boundaries"] if b["attached_to"] == t["id"]]
        if attached:
            a["attachedEvents"] = attached
        else:
            a.pop("attachedEvents", None)
        a["_part"] = p
        activities.append(a)
        if a.get("role") and a["role"] not in used_roles:
            used_roles.append(a["role"])
        for v in list(a.get("outputData") or []) + list(p.get("server_values") or []):
            produced_by.setdefault(v, []).append(t["id"])
    acts = {a["id"]: a for a in activities}
    problems.extend(plant_only_problems(activities, g.nodes, alert_policy, cat, kind, start_form))
    # 정기 정비 도래 경보만 받는 흐름의 정비 수행: 그 경보의 조치 후보는 늘 원문 정비 범위로 부품을 예약하는 정비 요청이고, 업무 시스템은 그 요청의
    # 완료를 받지 않는다(예약 부품을 출고하는 거래가 없다 — 현장 쪽의 한계, 마이그레이션 080 의 거절). 그리면 승인 뒤에야 정비 수행이 실패한다
    from . import business_monitor
    if set(patterns) == {business_monitor.PM_PATTERN}:
        for a in activities:
            if a.get("tool") == effect_parts.RESTORE_TOOL:
                problems.append(problem(g.nodes[a["id"]], "part",
                                        "정기 정비 도래 경보의 정비 요청은 등록까지만 합니다. 이 업무 시스템은 그 요청의 정비 완료를 받지 않아, 승인한 뒤 이 단계에서 "
                                        "멈춥니다. 이 단계를 지우고 「정비 요청 등록」 다음에 「결과 보고」로 끝내세요"))
    # 교대 인계안은 설비 · 교대 · 기준 시각 · 메모를 시작할 때 받는다 — 하나라도 없으면 등록은 되는데 시작이 되지 않았다
    lacking = []
    drafts = [a for a in activities if a.get("tool") == HANDOVER_TOOL]
    if drafts and kind == "alert":
        problems.append(problem(g.nodes[drafts[0]["id"]], "part", "인계안은 사람이 교대할 때 작업 메모를 적어 시작합니다. 시작 조건을 「사람이 직접 시작」으로 바꾸거나 다른 단계 종류를 고르세요"))
        refused.update(a["id"] for a in drafts)
    if drafts and start_node and kind == "human":
        from .handover import START_INPUTS
        lacking = [k for k in flow_words.VALUES if k in START_INPUTS - set(start_values)]
        if lacking:
            problems.append(problem(start_node, "start.fields", "「교대 · 인계안 작성」이 받을 " + " · ".join(f"「{flow_words.value_label(k)}」({k})" for k in lacking)
                                    + " 칸을 시작 칸에 더하세요"))

    undecided = ({t["id"] for t in parsed["tasks"]} - set(acts)) | refused      # 아직 다 정하지 않은 단계 — 이 단계 때문에 뒤에서 함께 뜨는 문제는 말하지 않는다

    # -- 이벤트
    events = []
    if start_node:
        ev = {"id": start_node["id"], "name": start_node["name"] or "시작", "type": "startEvent"}
        if kind == "alert" and cat["alert_start"]:
            ev.update(deepcopy(cat["alert_start"]))
        else:
            ev["eventDefinition"] = "none"
        events.append(ev)
        for s in starts[1:]:
            events.append({"id": s["id"], "name": s["name"], "type": "startEvent", "eventDefinition": "none"})
    for e in parsed["ends"]:
        events.append({"id": e["id"], "name": e["name"] or "끝", "type": "endEvent", "eventDefinition": e.get("definition") or "none"})
    timers = mapping.get("timers") if isinstance(mapping.get("timers"), dict) else {}
    rings = {}                                         # 시계 id → 울릴 시간(읽을 수 있는 것만)
    for b in parsed["boundaries"]:
        timer = timers.get(b["id"]) or b.get("timer")
        try:
            ok = bool(timer) and engine.iso_duration_seconds(timer) > 0
        except Exception:  # noqa: BLE001 — 읽을 수 없는 기간
            ok = False
        if not ok:
            problems.append(problem(b, "timer", "몇 분 뒤에 울릴지 정하세요" if not timer else "시계의 시간을 읽을 수 없습니다. 몇 분 뒤에 울릴지 다시 정하세요"))
        # 그림의 시계에 적은 글이 시간뿐이면(「10분」) 그것은 이름이 아니라 그린 사람의 메모다 — 처리 건에 「10분」이라는 단계가 생기고, 다르게 정한 시간과
        # 어긋났다(「기한 2분을 넘겨 ‘10분’으로 이어졌습니다」). 무엇이 늦었는지로 부른다
        drawn = flow_words.drawn_seconds(b["name"])
        if ok:
            rings[b["id"]] = timer
            if drawn is not None and drawn != engine.iso_duration_seconds(timer) and flow_words.duration_text(timer):
                notices.append(problem(b, "timer", f"그림의 시계에는 「{b['name']}」{particle(b['name'], '이라')}고 적혀 있지만, 여기서 정한 "
                                                   f"{josa(flow_words.duration_text(timer), '이')} 지나면 울립니다"))
        ev = {"id": b["id"], "name": b["name"] if b["name"] and drawn is None else flow_words.late_name((g.nodes.get(b["attached_to"]) or {}).get("name") or ""),
              "type": "boundaryEvent", "eventDefinition": "timer",
              "timer": timer, "attachedTo": b["attached_to"]}
        if b.get("interrupting") is False:
            ev["cancelActivity"] = False
        events.append(ev)

    # -- 여기에 왔을 때 이미 있는 값: 앞 단계(와 시작)가 내는 값
    extracted = {k: t for a in activities for k, t in effect_parts.extract_types(a).items()}
    before = _ValueGraph(parsed)
    ancestors = before.all_ancestors() if start_node else {}
    plant = kind == "alert" and patterns and not offsite_patterns(alert_policy, cat)
    available = {}
    for nid in g.nodes:
        anc, near = ancestors.get(nid, set()), _nearest(before, nid)
        rows = [_value_info(v, "start", g, made, extracted, acts, near, plant, patterns, names) for v in start_values]
        for v, producers in produced_by.items():
            src = [pid for pid in producers if pid in anc]
            if src and v not in start_values:
                rows.append(_value_info(v, next((pid for pid in src if pid in near), src[0]), g, made, extracted, acts, near, plant, patterns, names))
        first = {v: i for i, v in enumerate(flow_words.BRANCH_FIRST)}
        available[nid] = sorted(rows, key=lambda x: (not x["main"], not x["near"], first.get(x["value"], len(first))))
    have = {nid: {x["value"]: x for x in rows} for nid, rows in available.items()}

    # -- 갈림 · 화살표
    flow_map = mapping.get("flows") if isinstance(mapping.get("flows"), dict) else {}
    gateways, sequences, cond_of, branches = [], [], {}, {}
    for gw in parsed["gateways"]:
        outs = g.out.get(gw["id"], [])
        exclusive = gw["gateway_type"] == "exclusiveGateway"
        item = {"id": gw["id"], "name": gw["name"] or ("분기" if exclusive else "함께 진행"), "type": gw["gateway_type"]}
        named = {f["id"]: dict(f, name=f["name"] or (g.nodes.get(f["target"]) or {}).get("name") or "") for f in outs}
        if exclusive and len(outs) > 1:
            defaults, seen = [], {}
            blocked = bool(ancestors.get(gw["id"], set()) & undecided)
            for f in outs:
                where = named[f["id"]]
                spec = flow_map.get(f["id"]) if isinstance(flow_map.get(f["id"]), dict) else None
                if not spec and gw.get("default") == f["id"]:
                    spec = {"default": True}
                if not spec and f.get("condition_xml"):
                    try:
                        engine.compile_condition(f["condition_xml"])
                    except (ValueError, SyntaxError):      # 틀린 식을 「조건 없음」으로 바꾸지 않는다(P5-19)
                        problems.append(problem(where, "condition", f"그림에 적은 조건 「{f['condition_xml'][:120]}」{particle(f['condition_xml'][:120], '을')} 읽을 수 없습니다. "
                                                                    "무엇이 어떤 값일 때 이 길로 갈지 고르세요"))
                        continue
                    spec = {"text": f["condition_xml"]}
                if not spec:
                    problems.append(problem(where, "condition", "언제 이 길로 갈지 정하세요. 나머지 경우에 갈 길이면 「그 밖의 경우」로 두세요"))
                    continue
                if spec.get("default"):
                    cond_of[f["id"]] = {"default": True}
                    defaults.append(f["id"])
                    continue
                try:
                    text = spec["text"] if spec.get("text") else condition_text(spec)
                except (ValueError, SyntaxError) as e:
                    problems.append(problem(where, "condition", str(e)))
                    continue
                cond_of[f["id"]] = {"condition": text}
                miss = [n for n in engine.condition_names(text) if n not in have[gw["id"]] and n not in ("True", "False", "None")] if start_node else []
                if miss:
                    cond_of[f["id"]]["wrong"] = True
                    if not blocked:
                        problems.append(problem(where, "condition", f"{' · '.join(f'「{flow_words.value_label(n)}」' for n in miss)} 값을 내는 단계가 이 갈림 앞에 없습니다. "
                                                                    "앞 단계가 낸 값에서 고르세요"))
                    continue
                said = next(filter(None, (comparison_problem(have[gw["id"]][n], op, v) for n, op, v in comparisons(text) if n in have[gw["id"]])), None)
                if said:
                    cond_of[f["id"]]["wrong"] = True
                    problems.append(problem(where, "condition", said))
                elif text in seen:
                    problems.append(problem(where, "condition", f"「{named[seen[text]]['name'] or '다른 화살표'}」{particle(named[seen[text]]['name'] or '다른 화살표', '과')} 조건이 같습니다. "
                                                                "한쪽의 조건을 바꾸세요"))
                seen.setdefault(text, f["id"])
            for extra in defaults[1:]:
                problems.append(problem(named[extra], "condition", "「그 밖의 경우」는 갈림마다 하나만 둡니다. 이 길은 언제 갈지 조건을 정하세요"))
            decided = all(f["id"] in cond_of and not cond_of[f["id"]].get("wrong") for f in outs)
            branches[gw["id"]] = {"default": defaults[0] if defaults else None, "complete": decided and len(defaults) < 2}
            if decided and not defaults:
                gap = _uncovered([cond_of[f["id"]]["condition"] for f in outs], have.get(gw["id"], {}))
                feeders = [f["source"] for f in g.inc.get(gw["id"], []) if g.nodes[f["source"]]["kind"] != "task"]
                if feeders:                       # 앞이 갈림 · 시작 · 시계면 멈춰 세울 단계가 없다(definition_registry._exclusive_shape)
                    problems.append(problem(gw, "condition", "조건에 하나도 맞지 않을 때 갈 길이 없습니다. 화살표 하나를 「그 밖의 경우」로 두세요"))
                elif gap:
                    notices.append(problem(gw, "condition", f"{gap} 갈 길이 없어 처리 건이 이 갈림 앞에서 멈춥니다. 화살표 하나를 「그 밖의 경우」로 두면 멈추지 않습니다"))
            if decided and len(defaults) == 1:
                # 사람이 고른 것 둘 이상이 「그 밖의 경우」 한 길로 가면 등록 전에 말한다: 교대 그림에서 「보완 요청」 길을 빠뜨려도 등록은 되고, 돌릴 때 「보완 요청」을 누르면 말없이 반려로 끝났다
                left = _left_over([cond_of[f["id"]]["condition"] for f in outs if f["id"] != defaults[0]], have.get(gw["id"], {}))
                src = left and left[0]["from"]
                if left and len(left[1]) > 1 and (steps.get(src) or {}).get("role") and ((src, left[0]["value"]) in made or _form_items(acts.get(src), left[0]["value"])):
                    notices.append(problem(named[defaults[0]], "condition", f"「{left[0]['from_name']}」에서 {' · '.join(f'「{x}」' for x in left[1])}{particle(left[1][-1], '을')} 고르면 모두 이 길로 갑니다. "
                                                                            "따로 보내려면 화살표를 하나 더 그리고 언제 그 길로 갈지 고르세요"))
            item["conditionData"] = sorted({n for f in outs for n in engine.condition_names((cond_of.get(f["id"]) or {}).get("condition") or "True")
                                            if n not in ("True", "False", "None")})
        elif exclusive:
            item["conditionData"] = []
        else:
            # 병렬 분기는 나가는 선을 모두 탄다 — 선에 조건이 있으면(매핑 · 그림) 조용히 버리지 않고 사유로 멈춘다(P5-11: 배타를 병렬로 바꾼 그림이
            # 「검사 통과」로 거절 · 확인 가지를 함께 열었다)
            for f in outs:
                spec = flow_map.get(f["id"]) if isinstance(flow_map.get(f["id"]), dict) else None
                if (spec and not spec.get("default")) or f.get("condition_xml"):
                    problems.append(problem(named[f["id"]], "flow", "+ 마름모에서는 나가는 화살표로 모두 갑니다. 하나만 고르려면 X 마름모로 바꾸고, 모두 가게 하려면 이 화살표를 지우고 "
                                                                    "다시 그리세요"))
        gateways.append(item)
    for f in parsed["flows"]:
        if f["source"] not in g.nodes or f["target"] not in g.nodes:
            continue
        s = {"id": f["id"], "source": f["source"], "target": f["target"]}
        if f["name"]:
            s["name"] = f["name"]
        c = cond_of.get(f["id"])
        if c and c.get("condition"):
            s["condition"] = c["condition"]
        elif c and c.get("default"):
            s["properties"] = {"default": True}
        sequences.append(s)

    # -- 그림의 모양: 끊긴 화살표 · 닿지 않음 · 끝 닫힘 · 갈림과 모임
    shape = _graph_problems(parsed, g, start_node)
    problems.extend(shape)

    # -- 값 연결: 다음 단계가 기다리는 값을 앞 단계(또는 시작)가 내는가
    from .handover import optional_inputs
    arrived, texts = g.reach([start_node["id"]]) if start_node else set(), {}
    for a in activities:
        t, here = g.nodes[a["id"]], have.get(a["id"], {})
        # 그 단계의 글(메일 · 보고)에 먼저 권할 값: 발주면 승인한 부품 · 수량 · 금액, 그다음 업무 시스템 기록의 칸. 단계 뒤에 보내는 메일은 그 단계가 막 낸 기록(own)까지
        # 읽는다(instances · service_parts — dict(v, work_order=…))
        own = [v for v in a.get("outputData") or [] if v in effect_parts.RECEIPT_TEXTS]
        bought = [n for n in effect_parts.ORDER_TEXTS if a.get("tool") == effect_parts.PR_TOOL and n in here]
        texts[a["id"]] = [{"value": n, "label": flow_words.value_label(n)} for n in bought] + [
                          {"value": path, "label": label} for v in [*own, *(x for x in effect_parts.RECEIPT_TEXTS if x in here and x not in own)]
                          for path, label in effect_parts.RECEIPT_TEXTS[v].items()]
        if a["id"] not in arrived or ancestors.get(a["id"], set()) & undecided:      # 이어지지 않은 단계는 화살표부터 이을 일이다
            continue
        optional = optional_inputs(forms.get(str(a.get('tool') or '').removeprefix('formHandler:')))
        missing = [v for v in a.get("inputData") or [] if v not in here and v not in optional and v not in lacking]    # 모자란 시작 칸은 시작에서 이미 말했다
        contract = set(a["_part"].get("inputs") or [])
        fixed = [v for v in missing if v in contract]
        if fixed:
            problems.append(problem(t, "inputs", _needs_text(fixed)))
        for v in [v for v in missing if v not in contract]:
            problems.append(problem(t, "inputs", f"받을 값 「{flow_words.value_label(v)}」{particle(flow_words.value_label(v), '을')} 내는 단계가 앞에 없습니다"))
        cfg = a.get("service") or {}
        for key in ("window_var", "until", "work_order_var", "purchase_order_var"):
            root = str(cfg.get(key) or "").split(".", 1)[0]
            if root and root not in here:
                problems.append(problem(t, "config", f"「{flow_words.value_label(root)}」{particle(flow_words.value_label(root), '을')} 내는 단계가 앞에 없습니다. 다른 값을 고르세요", key=key))
        if a.get("tool") == effect_parts.MCP_TOOL:
            # 「승인 뒤 MCP 호출」의 인자 틀이 쓰는 {값}: 앞 단계(또는 시작 · 승인 경로)가 내는 값이어야 한다. 틀린 이름(오타)은 실행 때에야
            # 「처리 건에 없습니다」로 멈췄다 — 등록 전에 그 칸에서 알린다. 처리 건 이름 등은 실행이 늘 넣는 값이다(service_parts._call_mcp)
            unknown = effect_parts.unknown_names(cfg.get("arguments") or {}, set(here) | set(effect_parts.MCP_CONTEXT_VALUES))
            if unknown:
                problems.append(problem(t, "config", f"보낼 값에 적은 {' · '.join('{' + n + '}' for n in unknown)}{particle(unknown[-1], '을')} 내는 단계가 앞에 없습니다. "
                                                     f"이 단계에서 쓸 수 있는 값 이름: {', '.join(sorted(here)) or '없음'}", key="arguments"))
        lost = effect_parts.unknown_names(cfg.get("mail") or {}, set(here) | set(own) | set(effect_parts.MCP_CONTEXT_VALUES))
        if lost:
            problems.append(problem(t, "config", f"메일에 적은 {' · '.join('{' + n + '}' for n in lost)}{particle(lost[-1], '은')} 여기서 쓸 수 없는 이름입니다. 그대로 두면 「{_label(t)}」{particle(_label(t), '을')} 한 뒤에 메일을 "
                                                 "보내지 못해 멈춥니다. 「넣을 값」에서 눌러 넣거나 이름을 고치세요", key="mail"))
        if a.get("tool") == effect_parts.REPORT_TOOL:
            for i, notice in enumerate(cfg.get("notify") or []):
                unknown = [n for n in engine.condition_names(notice["when"]) if n not in here and n not in ("True", "False", "None")]
                if notice["role"] not in {r["id"] for r in cat["notify_roles"]}:
                    problems.append(problem(t, "config", "알릴 역할이 역할 목록에 없습니다. 목록에서 다시 고르세요", key="notify", row=i))
                elif unknown:
                    problems.append(problem(t, "config", f"알리는 조건의 {' · '.join(f'「{flow_words.value_label(n)}」' for n in unknown)} 값을 내는 단계가 앞에 없습니다", key="notify", row=i))
            for key in ("title", "summary"):
                unknown = effect_parts.unknown_names(cfg.get(key) or "", set(here) | {"proc_inst_id", "proc_inst_name", "outcome"})
                if unknown:
                    notices.append(problem(t, "config", f"보고에 적은 {' · '.join('{' + n + '}' for n in unknown)}{particle(unknown[-1], '을')} 내는 단계가 앞에 없어 "
                                                        "그 자리가 「(없음)」으로 나갑니다", key=key))

    # -- 시계가 울려 가는 보고의 제목 · 내용: 학생이 비워 두면 누가 무엇을 얼마나 기다리는지로 만든다
    reports = {}
    for a in activities:
        cfg = a.get("service")
        late = late_report(g, a, acts, rings, have.get(a["id"], {})) if a.get("tool") == effect_parts.REPORT_TOOL and cfg else None
        if late:
            reports[a["id"]] = late
            a["service"] = {**cfg, **{k: v for k, v in late.items() if not str(cfg.get(k) or "").strip()}}

    # -- 안전: 바깥을 움직이는 단계(설비 명령 · 정비 요청 …) 앞 경로에 사람 승인이 있는가
    if start_node:
        problems.extend(_approval_problems(parsed, g, activities, cond_of, kind, undecided))
        notices.extend(_no_command_notices(parsed, g, activities, cond_of, alert_policy))
        notices.extend(_dashed_clock_notices(parsed, g, activities, start_node))

    # -- 되돌아가는 화살표(루프): 빠져나올 X 마름모가 있어야, + 마름모는 안에 둘 수 없음
    loops = g.sccs()
    for comp in loops:
        first = next((g.nodes[n] for n in parsed.get("order") or [] if n in comp), g.nodes[sorted(comp)[0]])
        if not any(g.nodes[n]["kind"] == "gateway" and g.nodes[n]["gateway_type"] == "exclusiveGateway"
                   and any(f["target"] not in comp for f in g.out.get(n, [])) for n in comp):
            problems.append(problem(first, "loop", "되돌아가는 화살표에서 빠져나올 X 마름모가 없어 끝없이 되풀이합니다. 언제 그만둘지 X 마름모로 그리세요"))
        par = [n for n in comp if g.nodes[n]["kind"] == "gateway" and g.nodes[n]["gateway_type"] == "parallelGateway"]
        if par:
            problems.append(problem(g.nodes[par[0]], "loop", "+ 마름모는 되돌아가는 길 안에 둘 수 없습니다. 되돌아가는 화살표를 + 마름모 바깥으로 옮기세요"))

    # -- 정의 JSON
    used = []
    for v in [v for a in activities for v in list(a.get("inputData") or []) + list(a.get("outputData") or [])] \
            + [v for gw in gateways for v in gw.get("conditionData") or []] + (start_values if kind == "human" else []):
        if v not in used:
            used.append(v)
    made_type = {key: DATA_TYPE[f["type"]] for (_, key), f in made.items()}
    form_type = {f["key"]: f["type"] for form in forms.values() for f in form["fields_json"]}
    data = []
    for v in used:
        known = cat["data"].get(v)
        # 학생이 만든 칸이면 학생이 고른 종류다 — 전에는 이름이 기준 흐름의 값과 같으면(note · cause) 그쪽 종류로 선언해 숫자 칸을 크기로 비교하지 못했다
        kind_of = made_type.get(v) or (known or {}).get("type") or SERVER_VALUE_TYPES.get(v) or effect_parts.OUTPUT_TYPES.get(v) or extracted.get(v) \
            or DATA_TYPE.get(form_type.get(v), "Text")
        data.append(deepcopy(known) if known and known.get("type") == kind_of else {"name": v, "type": kind_of})
    role_rows = []
    for rname in used_roles:
        r = roles.get(rname)
        if r:
            row = {"name": r["name"], "endpoint": r["endpoint"]}
            if r.get("resolutionRule"):
                row["resolutionRule"] = r["resolutionRule"]
            role_rows.append(row)
    for a in activities:
        a.pop("_part", None)
    flow_name = str(mapping.get("name") or "").strip() or ctx.get("name") or parsed["process"]["name"] or ctx.get("definition_id") or ""
    raw = {"processDefinitionId": ctx.get("definition_id") or "", "processDefinitionName": flow_name,
           "version": ctx.get("version") or "draft", "description": f"bpmn.io 그림 '{ctx.get('file_name') or ''}'에서 가져온 흐름",
           "data": data, "roles": role_rows, "events": events, "activities": activities, "gateways": gateways,
           "sequences": sequences, "forms": forms}
    if alert_policy:
        raw["alertPolicy"] = alert_policy
    if start_form is not None:
        raw["startForm"] = start_form
    if loops:
        raw["loopPolicy"] = "guarded"
    raw["bpmnImport"] = {"processId": parsed["process"]["id"], "fileName": ctx.get("file_name"),
                         "sha256": ctx.get("xml_sha256"), "base": {"id": cat["base"]["id"], "version": cat["base"]["version"]},
                         "mapping": deepcopy(mapping)}
    # 처리 건 화면은 흐름 이름으로 어느 흐름이 돌았는지 보인다 — 기본 제공 흐름(수업 흐름 · 기준 흐름)과 같은 이름이면 내 흐름의 배포가 빠져
    # 기본 제공 흐름이 열려도 내 흐름이 돈 줄 안다(제공 그림을 고쳐 가져오면 그림의 프로세스 이름이 그대로 흐름 이름이 된다)
    owner = {n.strip(): did for n, did in (ctx.get("taken_names") or {}).items()}.get(flow_name)
    if not flow_name:
        problems.append(problem(whole, "name", "흐름 이름을 적으세요"))
    elif owner and owner != raw["processDefinitionId"]:
        problems.append(problem(whole, "name", f"「{flow_name}」{particle(flow_name, '은')} 기본 제공 흐름의 이름입니다. 처리 건 화면에서 어느 흐름이 돌았는지 구별할 수 있게 "
                                               f"다른 이름을 적으세요(예: 내 {flow_name})"))
    elif flow_name in (ctx.get("other_names") or ()):
        notices.append(problem(whole, "name", f"내 다른 흐름의 이름도 「{flow_name}」입니다. 목록과 처리 건에서 구별되지 않습니다"))

    # -- 등록 검사(엔진 계약). 위 검사를 통과했을 때만 — 같은 사유를 두 번 보이지 않게.
    if not problems:
        try:
            validate_definition(deepcopy(raw))
        except ValueError as e:
            at = getattr(e, "node", None)
            problems.append(problem(g.nodes.get(at) or whole, "registration", str(e)))
    return {"ok": not problems, "problems": problems, "notices": notices, "definition": raw, "available": available, "steps": steps,
            "branches": branches, "loops": [sorted(c) for c in loops], "reports": reports, "texts": texts}


def late_report(g: _Graph, activity: dict, acts: dict, rings: dict, here: dict) -> dict | None:
    """시계가 울려 바로 가는 결과 보고(승인 지연 · 지연 · 알림)의 제목과 내용 — 시계에서 온 보고가 아니면 None. 전에는 비워 두면 다른 보고와 같은 「HYD-01 처리
    결과」로 나가, 받은 사람이 누가 무엇을 기다리는지 알 수 없었다. 기본 제공 흐름의 지연 알림과 같은 말로 쓴다."""
    if effect_parts.REPORT_OUTCOMES.get(activity["service"].get("outcome")) not in ("info", "fail"):
        return None
    from_, todo = set(), list(g.pred.get(activity["id"], []))
    while todo:                                        # 갈림은 건너 거슬러 올라간다
        n = todo.pop()
        if g.nodes[n]["kind"] == "gateway":
            todo.extend(g.pred.get(n, []))
        else:
            from_.add(n)
    clock = next(iter(from_)) if len(from_) == 1 else None
    if clock not in rings:
        return None
    host = g.nodes.get(g.nodes[clock]["attached_to"]) or {}
    name, span, act = host.get("name"), flow_words.duration_text(rings[clock]), acts.get(host.get("id")) or {}
    if not name or not span:
        return None
    if g.nodes[clock].get("interrupting"):
        said = f"{josa(name, '이')} {span} 안에 끝나지 않아, 기다리기를 멈추고 다음 단계로 넘어갔습니다"
    else:
        said = f"{josa(name, '을')} {span}째 기다리고 있습니다" + (". 처리 건에서 승인하거나 반려하세요" if (act.get("_part") or {}).get("approval") else "")
    return {"title": ("{asset} " if "asset" in here else "") + name, "summary": said}


def _nearest(g: _Graph, nid: str) -> set[str]:
    """바로 앞 단계(와 시작) — 마름모와 시계는 건너 거슬러 올라간다."""
    out, seen, queue = set(), set(), list(g.pred.get(nid, []))
    while queue:
        n = queue.pop()
        if n in seen:
            continue
        seen.add(n)
        if g.nodes[n]["kind"] == "task":
            out.add(n)
        elif g.nodes[n]["kind"] == "start":
            out.add("start")
        else:
            queue.extend(g.pred.get(n, []))
    return out


def _value_info(name: str, src: str, g: _Graph, made: dict, extracted: dict, acts: dict, near: set, plant: bool, patterns: list, names: dict) -> dict:
    """그 자리에 와 있는 값 하나 — 화면 이름 · 종류 · 고를 값(flow_words 와 학생이 만든 칸). 갈림을 정하는 화면과 갈림 검사가 같은 것을 쓴다."""
    field = made.get((src, name))
    label, kind, extra = flow_words.VALUES.get(name) or (name, {"Boolean": "boolean", "Number": "number"}.get(extracted.get(name), "text"), None)
    items = unit = None
    if field:
        label = field["text"] if field["text"] != field["key"] else label
        kind = {"textarea": "text", "integer": "number"}.get(field["type"], field["type"])
        items = [{"value": x, "label": x} for x in field.get("items") or []]
    elif name == "asset" and plant:
        kind, items = "select", [{"value": x, "label": x} for x in ASSETS]
    elif name == "pattern":
        items = [{"value": p, "label": names.get(p) or PATTERN_NAMES.get(p) or p} for p in patterns]
    elif kind == "select":
        items = [{"value": v, "label": l} for v, l in extra or []] or _form_items(acts.get(src), name)
    elif kind == "number":
        unit = extra
    source = g.nodes.get(src) or {}
    out = {"value": name, "label": label, "type": kind, "from": src, "from_name": "시작" if src == "start" else source.get("name") or "",
           "near": src in near, "main": bool(field) or name in flow_words.BRANCH_FIRST, "branch": kind not in ("object", "array")}
    # 고르는 목록에 권할 값인가: 갈림의 기준(pick_branch) · 보고 글에 넣을 값(pick_text). 학생이 만든 칸은 이름이 같아도 권한다
    out["pick_text"] = out["branch"] and (bool(field) or name not in flow_words.ID_VALUES)
    out["pick_branch"] = out["pick_text"] and (bool(field) or name not in flow_words.NUMBER_VALUES)
    if kind == "select":
        out["items"] = items
    if unit:
        out["unit"] = unit
    return out


def _form_items(activity: dict | None, name: str) -> list[dict]:
    """기준 단계의 폼에 적힌 고를 값 [{저장하는 값: 화면 이름}]."""
    fields = ((activity or {}).get("_part") or {}).get("form") or {}
    field = next((f for f in fields.get("fields_json") or [] if f.get("key") == name), {})
    return [{"value": k, "label": v} for x in field.get("items") or [] for k, v in (x.items() if isinstance(x, dict) else [(x, x)])]


def _left_over(conditions: list[str], values: dict) -> tuple[dict, list[str]] | None:
    """한 값을 「같음」으로만 견주는 갈림에서 어느 조건에도 맞지 않는 고를 값 (값 정보, [화면 이름]). 그런 갈림이 아니면 None."""
    pairs = [c for text in conditions for c in comparisons(text)]
    if len(pairs) != len(conditions) or len({n for n, _, _ in pairs}) != 1 or any(op != "==" for _, op, _ in pairs):
        return None
    info, picked = values.get(pairs[0][0]) or {}, {v for _, _, v in pairs}
    choices = {"select": [(x["value"], x["label"]) for x in info.get("items") or []], "boolean": [(True, "예"), (False, "아니요")]}.get(info.get("type"))
    return None if choices is None else (info, [label for v, label in choices if v not in picked])


def _uncovered(conditions: list[str], values: dict) -> str | None:
    """「그 밖의 경우」가 없는 갈림에서 어느 조건에도 맞지 않을 수 있는 경우를 말하는 글 — 모든 경우가 덮였으면 None."""
    left = _left_over(conditions, values)
    if left is None:
        return "조건에 하나도 맞지 않으면"
    info, words = left
    return f"「{info['label']}」{particle(info['label'], '이')} {' · '.join(f'「{x}」' for x in words)}일 때" if words else None


def _config_problems(part: dict, config: dict, cat: dict) -> list[tuple[str, str]]:
    """설정 칸 가운데 꼭 정해야 하는 것과 흔히 틀리는 것 [(칸 이름, 까닭)] — 화면이 그 칸 바로 아래에 보인다. 나머지는 effect_parts · approval_part 의
    validate 가 본다."""
    out = []
    for f in part.get("config_fields") or []:
        value = config.get(f["key"])
        if f["required"] and value in (None, "", {}, []):
            label = f["label"]
            ask = {"outcome": "처리 결과를 어떻게 보고할지 고르세요", "criteria": "무엇이 얼마여야 통과인지 확인 기준을 하나 이상 적으세요"}.get(f["kind"])
            out.append((f["key"], ask or f"{label}{particle(label, '을')} 정하세요"))
        elif f["kind"] == "outcome" and value not in effect_parts.REPORT_OUTCOMES:
            out.append((f["key"], "처리 결과를 목록에서 다시 고르세요"))
        elif f["kind"] == "notify" and value is not None:
            rows = value if isinstance(value, list) else [None]
            for row in rows:
                try:
                    engine.compile_condition(row["when"])
                    if set(row) != {"role", "when"} or not isinstance(row["role"], str) or not row["role"]:
                        raise ValueError
                except (KeyError, TypeError, ValueError, SyntaxError):
                    out.append((f["key"], "더 알릴 사람을 목록에서 다시 고르세요"))
                    break
    if part["key"] == "svc:wait" and bool(config.get("duration")) == bool(config.get("until")):
        out.append(("duration", "기다릴 시간과 시각 가운데 하나만 정하세요" if config.get("duration") else "얼마나 기다릴지, 또는 언제까지 기다릴지 정하세요"))
    return out


def _approval_problems(parsed: dict, g: _Graph, activities: list[dict], cond_of: dict, kind: str | None, undecided: set) -> list[dict]:
    """승인 없이 바깥을 움직이거나, 반려했는데 움직이거나, 사건을 열어 둔 채 끝나는 길. 아직 정하지 않은 단계를 지나는 길은 말하지 않는다."""
    out = []
    effect_of = {a["id"]: a["_part"]["effect"] for a in activities if a["_part"].get("effect") and not effect_parts.is_read_check(a)}    # G3: 읽기 확인은 효과가 아니다
    approvals = {a["id"] for a in activities if a["_part"].get("approval")}
    ends = {e["id"] for e in parsed["ends"]}
    outcome = {a["id"]: (a.get("service") or {}).get("outcome") for a in activities if a.get("tool") == effect_parts.REPORT_TOOL}
    level = {n: effect_parts.REPORT_OUTCOMES.get(o) for n, o in outcome.items()}
    rejected = {n for n, x in level.items() if x == "rejected"}
    free = g.reach([parsed["starts"][0]["id"]], stop=lambda n: n in approvals or n in undecided)
    people = [a["id"] for a in activities if engine.is_human(a) and a["id"] in free and a["id"] not in approvals]
    guarded = set().union(*(g.reach(g.succ(a)) for a in approvals))      # 승인 뒤에 닿는 단계 — 여기 들면서 승인 없이도 닿으면 승인을 건너뛰는 옆길이 있다
    again = {n: g.reach(g.succ(n), stop=lambda x: x in approvals or x in undecided) for n in effect_of}
    for n in effect_of:
        if n in free:
            name, rule = _label(g.nodes[n]), "승인 없이 설비나 업무 시스템을 움직이는 흐름은 등록할 수 없습니다. "
            if n in guarded:
                skip = _label(g.nodes[next(p for p in g.pred[n] if p in free and p not in approvals)])
                out.append(problem(g.nodes[n], "flow", f"사람 승인을 거치지 않고 여기로 오는 길이 있습니다. {rule}{skip}에서 바로 오는 화살표를 지우거나, 그 길도 승인 단계를 거치게 그리세요"))
                continue
            said = f"{name} 앞에 사람 승인 단계가 없습니다. {rule}"
            before = next((p for p in people if n in g.reach(g.succ(p), stop=lambda x: x in approvals or x in undecided)), None)
            out.append(problem(g.nodes[n], "part", said + f"{_label(g.nodes[before])}{particle(_label(g.nodes[before]), '이')} 승인하는 단계면 그 단계 종류를 승인으로 바꾸세요") if before else
                       problem(g.nodes[n], "flow", said + "이 단계 앞에 승인할 사람 단계와 X 마름모를 그리세요"))
        elif n in again[n]:
            out.append(problem(g.nodes[n], "flow", f"되돌아가는 화살표가 승인 없이 {_label(g.nodes[n])}{particle(_label(g.nodes[n]), '을')} 다시 실행합니다. 승인 단계를 다시 거치게 그리세요"))
    # 설비 명령보다 먼저 도는 다른 효과: 설비 명령이 든 안을 승인한 사건은 그 명령이 나갈 때까지 승인 대기로 남는다(그 사이 경보가 풀리면
    # 설비에 명령을 내지 않고 「조치 전 해소」로 닫으려고 — instances._incident_approved). 승인과 설비 명령 사이에 다른 효과가 돌면 그 효과가
    # 나간 뒤의 해제가 「조치 전」으로 적힌다 — 그런 차례는 받지 않는다(설비 명령 → 다른 효과 차례로 그리면 된다)
    commands = {a["id"] for a in activities if a.get("tool") == "incident:command"}
    if commands and approvals:
        between = set().union(*(g.reach(g.succ(ap), stop=lambda n: n in commands or n in approvals) for ap in approvals))
        for n in effect_of:
            reached = g.reach(g.succ(n), stop=lambda x: x in approvals) & commands
            if n in commands or n not in between or not reached:
                continue
            command = _label(g.nodes[sorted(reached)[0]])
            out.append(problem(g.nodes[n], "flow", f"{_label(g.nodes[n])}{particle(_label(g.nodes[n]), '이')} 승인과 {command} 사이에 있습니다. {command}{particle(command, '을')} 승인 바로 뒤로 옮기세요. "
                                                   "명령이 나가기 전에 경보가 풀리면, 이 단계가 이미 한 일이 있는데도 「조치 전 해소」로 끝납니다"))
    # 사람 승인은 반려도 낸다 — 그 뒤 효과까지의 모든 길이 '승인' 조건을 지나야 한다
    for a in activities:
        if not _rejects(a):
            continue
        who = _label(g.nodes[a["id"]])
        for eid, path in _reached_past_rejection(g, a["id"], approvals | undecided, cond_of, set(effect_of)):
            gate = next((g.nodes[n] for n in path if g.nodes[n]["kind"] == "gateway" and g.nodes[n]["gateway_type"] == "exclusiveGateway" and len(g.out[n]) > 1), None)
            if gate is not None and any(f["id"] not in cond_of or cond_of[f["id"]].get("wrong") for f in g.out[gate["id"]]):
                continue                              # 그 갈림을 아직 다 정하지 않았다 — 정하라는 말이 이미 있다
            target = _label(g.nodes[eid])
            out.append(problem(gate, "condition", f"{who}에서 반려해도 {target}{particle(target, '으로')} 갑니다. 이 갈림에서 「승인 결과」가 「승인」일 때만 그쪽으로 가게 정하세요") if gate else
                       problem(g.nodes[eid], "flow", f"{who}에서 반려해도 {target}{particle(target, '으로')} 갑니다. 승인 뒤에 X 마름모를 그려 승인일 때만 이 단계로 가게 하세요"))
        if kind != "alert":
            continue
        # 경보로 열린 처리 건에는 사건이 있다 — 반려한 길이 결과 보고(반려) 없이 끝나면 사건이 승인 대기로 열린 채 남는다
        for eid, path in _reached_past_rejection(g, a["id"], approvals | rejected | set(effect_of) | undecided, cond_of, ends):
            wrong = next((n for n in path if n in outcome), None)
            if wrong:
                out.append(problem(g.nodes[wrong], "config", f"{who}에서 반려했을 때 오는 보고입니다. 처리 결과가 「{outcome[wrong]}」{particle(outcome[wrong], '으로')} 되어 있습니다. 「반려」로 고르세요", key="outcome"))
            elif not any(f["id"] not in cond_of for n in path if g.nodes[n]["kind"] == "gateway" and len(g.out[n]) > 1 and g.nodes[n]["gateway_type"] == "exclusiveGateway" for f in g.out[n]):
                out.append(problem(g.nodes[a["id"]], "flow", f"{who}에서 반려하면 보고 없이 {_label(g.nodes[eid])}에서 끝나, 사건이 승인을 기다리는 채로 남습니다. 그 끝 앞에 「결과 보고」를 그리고 "
                                                             "처리 결과를 「반려」로 고르세요"))
    if kind == "alert":
        # P7 (audit2): 사람 승인에 붙은 끊는 타이머(bpmn.io 기본값)는 기한에 승인 task 를 취소한다. 그 가지가 사건을 닫는 결과 보고
        # (정상 · 미달 · 지연 · 반려 — 알림 · 승인 지연은 닫지 않는다) 없이 끝나면 처리 건만 끝나고 사건은 승인 대기로 열린 채 남는다(반려 경로와 같은 검사).
        # 사건을 맡는 단계: 사건을 닫는 결과 보고, 그리고 사람 단계(기준 흐름의 책임자 확인 · 학생 흐름의 '생산관리자 확인' 같은 넘김 — 사람이 이어받는
        # 가지는 이 검사가 아니라 그 사람이 판단한다). 시스템 일만 있는 가지(알림 등)를 잡는다
        closes = {n for n, x in level.items() if x in ("ok", "fail", "rejected")} | {a["id"] for a in activities if a.get("tool") == ESCALATE_TOOL or engine.is_human(a)}
        for b in parsed["boundaries"]:
            if b.get("interrupting") is False or b["attached_to"] not in approvals or b["id"] not in g.nodes:
                continue
            if _reached_past_rejection(g, b["id"], approvals | closes | set(effect_of) | undecided, cond_of, ends):
                host = _label(g.nodes[b["attached_to"]])
                out.append(problem(g.nodes[b["id"]], "flow", f"이 시계는 실선이라, 울리면 {host}{particle(host, '이')} 취소되고 사건이 승인을 기다리는 채로 남습니다. 승인을 계속 기다리면서 알리기만 하려면 "
                                                             "그림에서 시계를 점선(Non-interrupting)으로 바꾸세요. 거기서 끝내려면 끝 앞에 「결과 보고」를 그려 처리 결과를 「지연」으로 고르세요"))
    return out


def _no_command_notices(parsed: dict, g: _Graph, activities: list[dict], cond_of: dict, alert_policy: dict | None) -> list[dict]:
    """승인한 안에 설비 명령이 없을 수 있는데(정비 요청만 있는 안) 조치의 종류로 가르지 않고 설비 명령으로 이어지는 그림 — 막지 않고 미리 알린다.
    그 안을 승인하면 명령 단계가 까닭을 말하고 멈춘다(instances._run_command)."""
    measured = any(c.get("tag") for c in ((alert_policy or {}).get("patterns") or {}).values())
    commands = {a["id"] for a in activities if a.get("tool") == "incident:command"}
    if not measured or not commands:
        return []
    asks = lambda text: any(n == "chosen_skill_kind" for n, _, _ in comparisons(text))
    hit = set()
    for a in activities:
        if a.get("tool") == APPROVAL_TOOL:
            hit |= {n for n, _ in _reached_past_rejection(g, a["id"], set(), cond_of, commands, passed=asks)}
    return [problem(g.nodes[n], "part", "승인한 안에 설비 명령이 없으면(정비 요청만 있는 안) 이 단계에서 멈춥니다. 그런 안도 처리하려면 승인 뒤에 X 마름모를 하나 더 그려 "
                                        "「승인한 조치의 종류」로 길을 나누세요") for n in sorted(hit)]


def _dashed_clock_notices(parsed: dict, g: _Graph, activities: list[dict], start: dict) -> list[dict]:
    """점선 시계의 길이 그린 사람의 생각과 다르게 도는 두 경우 — 막지 않고 미리 알린다. 실선으로 그릴 시계를 점선으로 그린 실수가 여기서 드러난다.
      알리기만 하는 길(engine.side_path)의 보고를 「지연」 · 「정상」처럼 끝맺는 결과로 골랐다  골라도 알리기만 한다(service_parts._run_report)
      승인 단계의 시계가 다른 승인으로 간다(「늦으면 팀장이 대신 승인」)  늦은 사람의 승인도 그대로 열려 있어, 한쪽이 처리한 뒤에도 다른 쪽이 남는다"""
    dashed = {b["id"]: b["attached_to"] for b in parsed["boundaries"] if b.get("interrupting") is False and b["id"] in g.nodes}
    main = g.reach([start["id"]], stop=lambda n: n in dashed)
    approvals = {a["id"] for a in activities if a["_part"].get("approval")}
    acts = approvals | {a["id"] for a in activities if a["_part"].get("effect") and not effect_parts.is_read_check(a)}
    out, told = [], set()
    for clock, host_id in dashed.items():
        way, host = g.reach(g.succ(clock), stop=lambda n: n in dashed) - main - told, _label(g.nodes[host_id])
        told |= way
        only_tells = not (way & acts)
        for a in [a for a in activities if a["id"] in way]:
            outcome = (a.get("service") or {}).get("outcome")
            if a["id"] in approvals and host_id in approvals:
                out.append(problem(g.nodes[a["id"]], "flow", f"점선 시계가 울려도 {host}{particle(host, '은')} 계속 열려 있습니다. 한쪽이 승인해 실행한 뒤에도 다른 쪽이 남아, 거기서 반려하면 결과가 "
                                                             "「반려」가 됩니다. 늦으면 이 사람이 대신하게 하려면 그림에서 시계를 실선으로 바꾸세요"))
            elif only_tells and a.get("tool") == effect_parts.REPORT_TOOL and effect_parts.REPORT_OUTCOMES.get(outcome) not in (None, "info"):
                out.append(problem(g.nodes[a["id"]], "config", f"점선 시계가 울려서 가는 보고라 알리기만 합니다. 「{outcome}」{particle(outcome, '으로')} 골라도 사건을 닫거나 책임자에게 넘기지 않고, "
                                                               f"{host}{particle(host, '을')} 계속 기다립니다. 시계가 울릴 때 끝내려면 그림에서 시계를 실선으로 바꾸세요", key="outcome"))
    return out


def _rejectable(select: dict) -> dict:
    """기준 흐름의 조치 카드 승인 단계(task:select) → 단계 종류 「조치 후보 승인 · 반려」(task:select-or-reject). 계약 · 폼은 기준 흐름 그대로다:
    결과 = chosen_skill · chosen_skill_kind + approval · approval_reason(거절에는 고른 조치가 없으므로 앞의 둘은 선택 칸, approval 은 필수).
    기준 흐름의 승인 단계가 거절 값을 내지 않으면(2.3 까지의 모양) 싣지 않고 ValueError — 거절 값을 지어 붙이지 않는다."""
    part = deepcopy(select)
    keys = [f.get("key") for f in (part.get("form") or {}).get("fields_json") or []]
    missing = [k for k in approval_part.OUTPUTS if k not in part["outputs"] or k not in keys]
    if missing:
        raise ValueError(f"기준 흐름의 조치 카드 승인 단계({SELECT_PART})가 거절 값({', '.join(missing)})을 내지 않습니다 — "
                         "기준 정의 파일의 승인 단계 결과(outputData)와 폼(select_card)을 확인하세요")
    name = flow_words.PARTS[REJECTABLE_SELECT_PART][0]
    part.update(key=REJECTABLE_SELECT_PART, group="general", name=name)
    part["contract"].update(name=name, description=name)
    return part


def _rejects(activity: dict) -> bool:
    """거절(반려) 값을 내는 사람 승인인가 — 일반 사람 승인과, 거절 값을 함께 내는 조치 카드 승인."""
    return approval_part.OUTPUTS[0] in (activity.get("outputData") or [])


def _approves(text: str) -> bool:
    """분기 조건이 사람 승인(안 고르기)의 '승인'을 요구하는가: approval == '승인' · approval != '반려' (그리고 다른 조건과 and 로 묶여도)."""
    def ok(n) -> bool:
        if isinstance(n, ast.Expression):
            return ok(n.body)
        if isinstance(n, ast.BoolOp) and isinstance(n.op, ast.And):
            return any(ok(v) for v in n.values)
        if isinstance(n, ast.Compare) and len(n.ops) == 1 and isinstance(n.comparators[0], ast.Constant):
            sides = (n.left, n.comparators[0].value)
            if isinstance(sides[0], ast.Name) and sides[0].id == approval_part.OUTPUTS[0]:
                return ((isinstance(n.ops[0], ast.Eq) and sides[1] == approval_part.APPROVE)
                        or (isinstance(n.ops[0], ast.NotEq) and sides[1] == approval_part.REJECT))
        return False
    return ok(engine.compile_condition(text))


def _reached_past_rejection(g: _Graph, start: str, stops: set, cond_of: dict, targets: set, passed=_approves) -> list[tuple[str, list[str]]]:
    """사람 승인 start 에서 나가 '승인' 조건 선(passed 가 참인 조건)을 지나지 않고 닿는 targets(효과 부품 · 끝 이벤트)와 그 경로(노드 id). stops(다른
    승인 부품 — 그 승인이 다시 정한다 —, 반려를 닫는 결과 보고)에서는 멈춘다. start 의 경계 타이머 가지는 승인 결정 전이라 여기서 보지 않는다
    (앞의 '승인 없는 효과' 검사가 본다)."""
    parent: dict[str, str | None] = {start: None}
    todo, hits = [start], []
    while todo:
        n = todo.pop(0)
        edges = [(f["id"], f["target"]) for f in g.out.get(n, [])] + ([(None, b) for b in g.attached.get(n, [])] if n != start else [])
        for fid, m in edges:
            cond = (cond_of.get(fid) or {}).get("condition") if fid else None
            if (cond and passed(cond)) or m in parent:
                continue
            parent[m] = n
            if m in targets:
                path, x = [], m
                while x is not None:
                    path.append(x); x = parent[x]
                hits.append((m, path[::-1]))
            elif m not in stops:
                todo.append(m)
    return hits


def _form_id(task_id: str, forms: dict) -> str:
    base = "u_" + (re.sub(r"[^A-Za-z0-9_]", "_", task_id).strip("_") or hashlib.sha1(task_id.encode()).hexdigest()[:8])
    fid, n = base, 2
    while fid in forms:
        fid, n = f"{base}_{n}", n + 1
    return fid


def _graph_problems(parsed: dict, g: _Graph, start_node: dict | None) -> list[dict]:
    """그림의 모양만 보고 알 수 있는 것 — 단계 종류를 정하기 전에 먼저 알린다(그림을 고쳐 다시 가져와야 하는 것이라)."""
    out = []
    lone = {n for n, item in g.nodes.items() if not g.inc[n] and not g.out[n] and item["kind"] != "boundary"}
    # 실행하지 않는 상자(하위 프로세스 …)에 이어진 화살표: 그 상자를 바꾸라는 말이 이미 있다 — 화살표가 없다고 또 말하지 않는다
    dropped = {f[end] for f in parsed["flows"] for end, other in (("source", "target"), ("target", "source")) if f[other] in (parsed.get("unsupported") or [])}
    for nid, item in g.nodes.items():
        kind, inc, outs = item["kind"], g.inc[nid], g.out[nid]
        said = lambda reason: out.append(problem(item, "flow", reason))  # noqa: B023 — 이 상자 안에서만 부른다
        if nid in dropped:
            continue
        if nid in lone:
            said("아무것도 이어지지 않은 상자입니다. 화살표로 잇거나 지우세요")
            continue
        if kind == "start" and inc:
            said("시작 원으로 들어오는 화살표가 있습니다. 되돌아갈 곳은 시작 다음 단계로 이으세요")
        if kind == "end" and outs:
            said("끝 원에서 나가는 화살표가 있습니다. 지우세요")
        if kind not in ("start", "boundary") and not inc:
            said("들어오는 화살표가 없습니다. 앞 단계와 이으세요")
        if kind != "end" and not outs:
            said("시계가 울린 뒤 갈 곳이 없습니다. 시계에서 화살표를 이으세요" if kind == "boundary" else "나가는 화살표가 없습니다. 다음 단계나 끝 원으로 이으세요")
        if kind in ("task", "start", "boundary") and len({f["target"] for f in outs}) > 1:
            said(f"화살표가 {len(outs)}개로 바로 갈라집니다. 하나만 고르면 X 마름모, 모두 함께 하면 + 마름모를 놓고 거기서 나누세요")
    if not parsed["ends"]:
        out.append(problem({"kind": "process", "id": parsed["process"]["id"], "name": parsed["process"]["name"]}, "end", "끝 원이 없습니다. 마지막 단계 뒤에 끝 원을 그리세요"))
    if start_node is None:
        return out
    if not any(x["field"] in ("flow", "end") for x in out) and not parsed.get("unsupported"):
        reach = g.reach([start_node["id"]])
        circling = set().union(*g.sccs())              # 끝없는 되풀이는 check 가 따로 말한다
        to_end, stack = set(), [e["id"] for e in parsed["ends"]]
        while stack:
            n = stack.pop()
            if n not in to_end:
                to_end.add(n)
                stack.extend(g.pred[n])
        for nid, item in g.nodes.items():
            if item["kind"] != "start" and nid not in reach:
                out.append(problem(item, "flow", "시작에서 이 상자로 오는 길이 없습니다. 화살표를 이으세요"))
            elif nid in reach and nid not in to_end and nid not in circling:
                out.append(problem(item, "flow", "여기서 끝 원까지 가는 길이 없습니다. 화살표를 이으세요"))
    # + 와 X 를 섞은 모임 — 등록 검사(definition_registry)와 같은 두 함수
    name = lambda n: _label(g.nodes[n])
    parallel = {n for n, x in g.nodes.items() if x["kind"] == "gateway" and x["gateway_type"] == "parallelGateway"}
    joins = {n for n in parallel if len(g.inc[n]) > 1}
    edges, ends = g.edges(), {e["id"] for e in parsed["ends"]}
    for j in sorted(joins):
        if any(g.nodes[f["source"]]["kind"] == "gateway" for f in g.inc[j]):
            out.append(problem(g.nodes[j], "flow", "이 + 마름모 바로 앞에 다른 마름모가 붙어 있습니다. 길을 모으는 + 마름모 앞에는 단계가 와야 합니다"))
    alarms = {b["id"]: b["attached_to"] for b in parsed["boundaries"] if b.get("interrupting") is False and b["attached_to"] in g.nodes}
    for split, meet, a, b in uncollected_splits(edges, joins, {n for n in parallel if len(g.out[n]) > 1}, alarms, ends):
        if split in alarms:
            out.append(problem(g.nodes[split], "flow", f"알리러 나간 길이 {name(meet)}에서 본래 길과 다시 만나, {name(meet)} 뒤가 두 번 실행됩니다. 알리는 길은 따로 끝 원으로 끝내세요"))
        else:
            out.append(problem(g.nodes[meet], "flow", f"+ 마름모에서 함께 시작한 {name(a)}{particle(name(a), '과')} {name(b)}{particle(name(b), '이')} 여기서 + 없이 모여, 이 뒤가 두 번 실행됩니다. "
                                                      "+로 나눈 길은 + 마름모로 모으세요"))
    choosers = {n for n, x in g.nodes.items() if x["kind"] == "gateway" and x["gateway_type"] == "exclusiveGateway" and len(g.out[n]) > 1}
    for join, choice, missing in stuck_joins(edges, joins, choosers, {b["id"] for b in parsed["boundaries"]}, start_node["id"]):
        why = f"{name(choice)}{particle(name(choice), '이')} 울리지 않으면" if g.nodes[choice]["kind"] == "boundary" else f"{name(choice)}에서 다른 길로 가면"
        out.append(problem(g.nodes[join], "flow", f"+ 마름모는 들어오는 화살표가 모두 올 때까지 기다립니다. {why} {name(missing)} 쪽이 오지 않아 여기서 멈춥니다. "
                                                  "하나만 오는 길을 모을 때는 X 마름모를 쓰세요"))
    return out
