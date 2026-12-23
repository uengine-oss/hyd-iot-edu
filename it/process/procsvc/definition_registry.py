"""Publishing executable definitions, with their forms inside the immutable version.

Product reference: vue3 ProcessGPTBackend.putRawDefinition/getExecutionDefinition.
HYD deliberately requires an exact version and rejects unsupported execution shapes.
"""
from hydcommon.words import particle
import json
from copy import deepcopy
from hydcommon.process_contracts import pinned_form, validate_fields
from . import engine, alert_policy, effect_parts, approval_part

# C2: 승인 뒤 실행 부품(effect_parts.TOOLS — MCP 호출 · ERP 발주 · 시간 대기 · 정비 수행 모사 · 입고 확인)도 process 가 실행하는 서비스다
SERVICE_TOOLS = {'incident:command', 'incident:reobserve', 'enterprise:WO_CREATE', *effect_parts.TOOLS}
# C2: 승인 경로가 승인한 카드의 발주 값(공급사 · 부품 · 수량 · 단가 · 금액)을 확정해 넣는다 — 금액 분기(구매팀장 추가 승인)의 근거라 task 가 낼 수 없다
# 캡스톤 G1: 일반 사람 승인(approval_part)이 고른 안의 사본(approved_option)도 승인 경로만 넣는다
PROTECTED_OUTPUTS = {'incident','commands','approved_by','approved_by_name','approved_role','approved_role_name','chosen_option', *approval_part.SERVER_VALUES,
                     *effect_parts.PURCHASE_VALUES}


#: 정의 하나의 크기 상한(P1-16 — 큰 JSON 하나가 정의 판본 표에 남아 판본 목록 · 비교를 무겁게 하고, 긴 정의는 재귀 깊이 한도로 사유 없는 500 이었다).
#: 제공 정의 · 수업 흐름은 노드 30개 · 글 40,000자 안쪽이다(test_definition_registry 가 잰다).
MAX_NODES = 500
MAX_DEFINITION_CHARS = 500_000
_COLLECTION_WORDS = {'activities': '단계', 'events': '이벤트', 'gateways': '분기점', 'sequences': '연결'}


class DefinitionRefused(ValueError):
    """등록 거절 — node = 고칠 자리(단계 · 갈림 · 이벤트의 id). 흐름 가져오기가 이 자리에 까닭을 붙인다."""
    def __init__(self, reason, node=None):
        super().__init__(reason)
        self.node = node


def validate_definition(raw):
    """등록 문지기 하나(JSON 등록 · 흐름 가져오기 · 배포 · 판본 상태가 모두 이것을 부른다). raw 는 고치지 않고, 저장할 모양(에이전트 단계를
    제품 모양으로 맞춘 사본)을 담은 Definition 을 돌려준다(defn.raw). 실패는 무엇이 · 어디서를 담은 ValueError."""
    if not isinstance(raw, dict):
        raise ValueError('정의는 JSON 객체여야 합니다')
    try:
        size = len(json.dumps(raw, ensure_ascii=False))
    except (TypeError, ValueError) as e:
        raise ValueError(f'정의를 JSON으로 쓸 수 없습니다: {e}') from e
    if size > MAX_DEFINITION_CHARS:
        raise ValueError(f'정의가 너무 큽니다({size:,}자 — 한도 {MAX_DEFINITION_CHARS:,}자). 흐름을 나누거나 설명을 줄이세요')
    raw = deepcopy(raw)
    alert_policy.validate(raw)
    for key in ('processDefinitionId', 'processDefinitionName', 'version'):
        if not isinstance(raw.get(key), str) or not raw[key].strip():
            raise ValueError(f'{key}는 비어 있지 않은 문자열이어야 합니다')
    if not isinstance(raw.get('forms'), dict):
        raise ValueError('forms에 버전별 폼 계약을 포함해야 합니다 (폼이 없으면 {})')
    all_ids = []
    for collection in ('activities','events','gateways','sequences','roles','data'):
        values = raw.get(collection, [])
        if not isinstance(values, list) or any(not isinstance(v, dict) for v in values):
            raise ValueError(f'{collection}은 객체 목록이어야 합니다')
        field = 'name' if collection in ('roles','data') else 'id'
        ids = [v.get(field) for v in values]
        if collection in ('activities', 'events', 'gateways', 'sequences') and len(values) > MAX_NODES:
            raise ValueError(f'{_COLLECTION_WORDS[collection]}{particle(_COLLECTION_WORDS[collection], "이")} {len(values)}개로 한도 {MAX_NODES}개를 넘습니다. 흐름을 나누세요')
        if any(not isinstance(i,str) or not i.strip() for i in ids) or len(set(ids)) != len(ids):
            raise ValueError(f'{collection}의 {field}가 없거나 중복됩니다')
        if collection in ('activities','events','gateways'):
            all_ids.extend(ids)
    if len(set(all_ids)) != len(all_ids):
        raise ValueError('흐름 노드 ID는 정의 내에서 유일해야 합니다')
    for a in raw.get('activities',[]):
        for field in ('inputData','outputData','attachedEvents'):
            values=a.get(field,[])
            if not isinstance(values,list) or any(not isinstance(v,str) for v in values) or len(set(values))!=len(values):
                raise ValueError(f'{field}는 중복 없는 문자열 목록이어야 합니다')
    for s in raw.get('sequences',[]):
        if s.get('condition') is not None and not isinstance(s['condition'],str):
            raise ValueError('분기 condition은 문자열이어야 합니다')
        props=engine.sequence_properties(s)
        if 'priority' in props and type(props['priority']) is not int:
            raise ValueError('분기 priority는 정수여야 합니다')
        if 'default' in props and type(props['default']) is not bool:
            raise ValueError('분기 default는 boolean이어야 합니다')
    _normalize_agent_activities(raw)
    try:
        defn = engine.Definition.from_dict(raw)
    except (KeyError, TypeError) as e:
        raise ValueError(f'정의 구조가 올바르지 않습니다: {e}') from e
    for form in raw['forms'].values():
        if not isinstance(form, dict):
            raise ValueError('폼은 fields_json을 가진 객체여야 합니다')
        validate_fields(form.get('fields_json'))
        if any(f['key'] == '__human_input__' for f in form['fields_json']):
            raise ValueError('__human_input__은 에이전트 질문 제어용 예약 필드입니다')
    for a in defn.activities.values():
        kind = a['type']
        if PROTECTED_OUTPUTS.intersection(a.get('outputData') or []):
            raise ValueError('Incident와 승인 명령 값은 서버 승인 경로에서만 만들 수 있습니다')
        if kind == 'serviceTask':
            if a.get('tool') not in SERVICE_TOOLS:
                raise ValueError(f"지원하지 않는 서비스 도구: {a.get('tool')}")
            if a.get('agentMode') not in engine.NO_MODE or a.get('orchestration') not in (None,'hyd-process'):
                raise ValueError('서비스 작업은 hyd-process에서 실행합니다')
            effect_parts.validate(a)
        else:
            form = pinned_form(raw, a.get('tool'))
            if form is None:
                raise ValueError(f"활동 {a['id']}에는 formHandler 도구와 버전별 폼이 필요합니다")
            fields = {f['key'] for f in form['fields_json']}
            if fields != set(a.get('outputData') or []):
                raise ValueError(f"활동 {a['id']}의 outputData와 폼 key가 다릅니다")
            if a.get('tool') == approval_part.TOOL:
                approval_part.validate(a)
                approval_part.validate_form(form, a['id'])
            if engine.is_agent(a):
                if a.get('orchestration') != engine.AGENT_ORCH:
                    raise ValueError(f"에이전트 활동 {a['id']}: HYD는 orchestration {engine.AGENT_ORCH}만 실행합니다 ({a.get('orchestration')})")
                if a.get('agent') is not None and (not isinstance(a['agent'], str) or not a['agent'].strip()):
                    raise ValueError(f"에이전트 활동 {a['id']}의 agent는 비어 있지 않은 문자열이어야 합니다")
            elif a.get('orchestration') not in engine.NO_MODE:
                raise ValueError('사람 작업에는 orchestration을 지정할 수 없습니다')
    for g in defn.gateways.values():
        if g.get('type') == 'parallelGateway':
            # A100: a parallel split takes every outgoing flow (no conditions); a parallel join (≥2 incoming) waits for every
            # incoming path, so each incoming source must be an activity or an event whose row can finish (not a gateway).
            if any(s.get('condition') for s in defn.outgoing(g['id'])):
                raise ValueError(f"병렬 게이트웨이 {g['id']}의 나가는 흐름에는 조건을 둘 수 없습니다 (모든 가지를 동시에 시작)")
            if len(defn.incoming(g['id'])) > 1 and any(s['source'] in defn.gateways for s in defn.incoming(g['id'])):
                raise ValueError(f"병렬 합류 {g['id']}로 들어오는 흐름의 출발은 활동 또는 이벤트여야 합니다 (게이트웨이 직결 불가)")
        elif g.get('type') != 'exclusiveGateway':
            raise ValueError('등록 경로는 현재 exclusiveGateway와 parallelGateway만 검증되었습니다')
        else:
            _exclusive_shape(defn, g)
    for e in defn.events.values():
        if e.get('type') not in {'startEvent','endEvent','boundaryEvent'}:
            raise ValueError(f"지원하지 않는 이벤트: {e.get('type')}")
        if e['type'] == 'boundaryEvent':
            if e.get('eventDefinition') != 'timer' or not defn.attached_activity(e['id']):
                raise ValueError('boundaryEvent는 활동에 연결된 timer여야 합니다')
            if engine.iso_duration_seconds(e.get('timer')) <= 0:
                raise ValueError('timer 기간은 0보다 커야 합니다')
            if 'cancelActivity' in e and not isinstance(e['cancelActivity'], bool):
                raise ValueError('boundaryEvent cancelActivity는 true/false입니다 (false = 멈추지 않는 알림 타이머)')
    # Loop re-entry exists in the engine; joins/cancellation across iterations still need integration coverage before the
    # public registration contract accepts it. B3: a definition that declares loopPolicy "guarded" (bpmn_import writes it for
    # a drawn back edge) is checked by _guarded_loops instead — every cycle leaves through an exclusive gateway and holds no
    # parallel gateway. 순회는 반복문이다(P1-16: 재귀는 긴 직선 흐름 1,600단계에서 RecursionError 로 사유 없는 500 이었다).
    policy = raw.get('loopPolicy')
    if policy is not None and policy != 'guarded':
        raise ValueError("loopPolicy는 'guarded'만 지원합니다")
    if policy is None and _has_cycle(defn, all_ids):
        raise ValueError('등록 경로의 반복 실행은 아직 검증되지 않았습니다 — 되돌아가는 선이 있는 흐름은 흐름 가져오기로 등록하세요(반복 검사를 거친다)')
    _exclusive_after_boundary_joins(defn)
    if policy == 'guarded':
        _guarded_loops(defn)
    if not any(e['type'] == 'endEvent' for e in defn.events.values()):
        raise ValueError('endEvent가 필요합니다')
    _static_connectivity(defn, all_ids)
    _condition_variables(defn)
    return defn


def content_of(raw: dict) -> dict:
    """정의의 내용 — 판본 번호와 「어느 기준 흐름 판본에서 단계 종류를 가져왔나」 기록(bpmnImport.base)을 뺀 것. 번호는 등록하는 PC 가 정하고, 기준 흐름의 판본만
    오르고 가져온 단계가 그대로면 내용은 같다(가져온 단계가 바뀌었으면 그 내용이 달라 걸린다). 시작 때의 기본 제공 흐름 견주기(course_bootstrap)와
    구성 파일의 정의 해시(config_bundle)가 같이 쓴다 — 전에는 구성 파일만 기준 번호까지 넣어, 새 판을 받은 PC 는 제가 내보낸 파일도 다시 읽지 못했다."""
    out = {k: v for k, v in raw.items() if k != 'version'}
    if isinstance(out.get('bpmnImport'), dict):
        out['bpmnImport'] = {k: v for k, v in out['bpmnImport'].items() if k != 'base'}
    return out


def _normalize_agent_activities(raw):
    """A116 (r14 B5): store agent activities in the product's shape — userTask + agentMode DRAFT|COMPLETE + orchestration —
    so a definition made with the ProcessGPT designer registers here unchanged and a definition made here runs on the
    product's polling service (which handles userTask/manualTask only). agentMode none/null/'' is dropped; an agent activity
    without orchestration gets cliagents (the product would default to crewai-deep-research). businessRuleTask(A116 전 HYD 모양)는
    받지 않는다 — 활동 종류 검사가 「userTask + agentMode 로 쓰세요」로 거절한다(옛 모양을 고쳐 받던 호환 갈래를 지움, P1-20)."""
    for a in raw.get('activities', []):
        if not isinstance(a, dict):
            continue
        if a.get('agentMode') in engine.NO_MODE:
            a.pop('agentMode', None)
        elif isinstance(a.get('agentMode'), str) and a['agentMode'].upper() in engine.AGENT_MODES:
            a['agentMode'] = a['agentMode'].upper()
        else:
            raise ValueError(f"활동 {a.get('id')}의 agentMode는 none, DRAFT, COMPLETE 중 하나여야 합니다")
        if a.get('orchestration') in engine.NO_MODE:
            a.pop('orchestration', None)
        if a.get('type') in engine.USER_TYPES and 'agentMode' in a and 'orchestration' not in a:
            a['orchestration'] = engine.AGENT_ORCH


def _is_default(seq) -> bool:
    """배타 분기의 「그 밖의 경우」 선: properties.default 가 참이거나 조건이 없는 선(엔진 _allowed_targets 와 같은 기준)."""
    return engine.sequence_properties(seq).get('default') is True or not seq.get('condition')


def _called(defn, node):
    """거절 문장에 쓰는 이름 — 단계 · 이벤트 · 갈림의 이름, 없으면 id."""
    item = defn.activities.get(node) or defn.events.get(node) or defn.gateways.get(node) or {}
    return f"「{item.get('name') or node}」"


def _exclusive_shape(defn, g):
    """배타 분기의 모양(P1-36 · #16). 엔진은 참인 조건 선 하나(여럿이면 priority · id 순)를, 없으면 기본 선을 탄다.
    ① 기본 선은 하나뿐이어야 한다 — 둘 이상이면 엔진이 첫째를 조용히 골랐다(흐름 가져오기는 이미 거절했다 — 그 규칙이 이 한 곳으로 왔다).
    ② 분기 앞이 단계가 아니면(다른 분기 · 시작 · 경계 타이머) 기본 선이 꼭 있어야 한다 — 단계 뒤 분기는 조건이 모두 거짓이면 그 단계가
       「진행 멈춤」(PENDING)으로 남아 사람이 다시 수행 · 닫기로 다룰 수 있지만, 앞이 분기 · 이벤트면 멈출 행이 없거나(흐름이 오류 없이 사라짐)
       아무도 닫을 수 없는 이벤트 행이 남는다."""
    name = _called(defn, g['id'])
    defaults = [s['id'] for s in defn.outgoing(g['id']) if _is_default(s)]
    if len(defaults) > 1:
        raise DefinitionRefused(f"갈림 {name}에 「그 밖의 경우」인 화살표(조건 없는 화살표)가 {len(defaults)}개입니다({', '.join(defaults)}). 하나만 두세요", g['id'])
    feeders = [s['source'] for s in defn.incoming(g['id']) if s['source'] not in defn.activities]
    if feeders and not defaults:
        raise DefinitionRefused(f"갈림 {name}에 「그 밖의 경우」인 화살표가 없어, 조건에 하나도 맞지 않으면 흐름이 갈 곳이 없습니다. 화살표 하나를 「그 밖의 경우」로 두세요", g['id'])


def _forward(defn, starts, stop):
    """starts 에서 앞으로 닿는 노드(붙은 이벤트 포함), stop 노드에서 멈춘다."""
    host_of = {ev['id']: a['id'] for a in defn.activities.values() for ev in defn.attached_events(a['id'])}
    seen, stack = set(), list(starts)
    while stack:
        n = stack.pop()
        if n in seen or n == stop:
            continue
        seen.add(n)
        stack.extend([s['target'] for s in defn.outgoing(n)] + [ev for ev, host in host_of.items() if host == n])
    return seen


def _exclusive_after_boundary_joins(defn):
    """P1-07: 한 단계와 그 단계를 끊는 경계 타이머는 서로를 취소한다(단계가 끝나면 타이머 취소, 타이머가 울리면 단계 취소). 둘의 길이 같은
    병렬 합류의 다른 입구로 들어가면 그 합류는 처음부터 열릴 수 없다 — 등록하면 실행 때 아무도 닫지 않았는데 처리 건이 끝났다."""
    for a in defn.activities.values():
        for ev in defn.attached_events(a['id']):
            if ev.get('cancelActivity') is False:
                continue
            for g in defn.gateways.values():
                if not engine.is_parallel_join(defn, g['id']):
                    continue
                # 단계가 끝난 길(단계 자신 + 나가는 선 뒤)과 시한이 울린 길(시한 자신 + 그 뒤) — 단계에서 붙은 시한으로 건너가지 않는다
                done = {a['id']} | _forward(defn, [s['target'] for s in defn.outgoing(a['id'])], g['id'])
                fired = {ev['id']} | _forward(defn, [s['target'] for s in defn.outgoing(ev['id'])], g['id'])
                entries = {s['source'] for s in defn.incoming(g['id'])}
                if entries & (done - fired) and entries & (fired - done):
                    raise DefinitionRefused(f"+ 마름모 {_called(defn, g['id'])}에 {_called(defn, a['id'])}의 길과 그 단계를 끊는 시계 {_called(defn, ev['id'])}의 길이 함께 "
                                            "들어갑니다. 둘 중 하나만 일어나므로 + 마름모가 열리지 않습니다. 시계 쪽 길은 X 마름모로 모으거나 따로 끝나게 그리세요", g['id'])


def _has_cycle(defn, nodes) -> bool:
    """되돌아가는 선이 있는가(반복문 DFS — 깊은 흐름에서도 재귀 한도에 걸리지 않는다)."""
    state = {}
    for root in nodes:
        if root in state:
            continue
        state[root] = 1
        stack = [(root, iter([s['target'] for s in defn.outgoing(root)]))]
        while stack:
            node, children = stack[-1]
            nxt = next(children, None)
            if nxt is None:
                state[node] = 2
                stack.pop()
            elif state.get(nxt) == 1:
                return True
            elif nxt not in state:
                state[nxt] = 1
                stack.append((nxt, iter([s['target'] for s in defn.outgoing(nxt)])))
    return False


#: 정의 data 의 자료형 이름 → 조건 자료형 검사(effect_parts.condition_type_problems)의 이름. 그 밖(Object · Array)은 비교 규칙이 없어 보지 않는다
_CONDITION_TYPES = {'text': 'Text', 'string': 'Text', 'number': 'Number', 'integer': 'Number', 'float': 'Number', 'boolean': 'Boolean'}


def _condition_variables(defn):
    """A098 (bpmn-process-generation-skill 08-reference-info: a gateway condition may only read a variable some earlier
    task writes). Every name a sequence condition reads must be a declared process variable (data) that an activity
    produces (outputData) or the server sets (PROTECTED_OUTPUTS); otherwise the gateway would judge on a value that
    can never exist and the instance would stall at 'cannot proceed'.

    A143 (remaining-sweep 19, D01 "outputData of the activity before the gateway"): the producer must also be able to run
    before the gateway judges. HYD allows a producer on another branch of the same instance (condition-recheck-v1: `a` on
    a parallel path writes x, `g` after `b` reads it — the engine waits for it, dependency_schedule), so the rule is
    not "ancestor of the gateway" but "reachable from the start without passing through the gateway". A variable whose
    every producer sits behind the gateway (reachable only through it) can never exist when the gateway first judges,
    and the instance would wait forever."""
    import ast
    # 시작할 때 이미 있는 값(시작 칸 · 경보가 넣는 값)도 가를 수 있다 — 흐름 가져오기의 고르기 목록과 같은 기준이다. 전에는 단계가 내는 값만 세어,
    # 화면이 고르라고 내준 시작 금액 · 경보의 설비로 만든 갈림을 등록이 막았다
    given = start_values(defn)
    produced = {o for a in defn.activities.values() for o in (a.get('outputData') or [])} | PROTECTED_OUTPUTS | given
    host_of = {ev['id']: a['id'] for a in defn.activities.values() for ev in defn.attached_events(a['id'])}
    def reachable_without(blocked):
        reach, stack = set(), [e['id'] for e in defn.start_events()]
        while stack:
            n = stack.pop()
            if n in reach or n == blocked:
                continue
            reach.add(n)
            stack.extend([t['target'] for t in defn.outgoing(n)] + [ev for ev, host in host_of.items() if host == n])
        return reach
    for s in defn.sequences:
        cond = s.get('condition')
        if not cond:
            continue
        names = {n.id for n in ast.walk(engine.compile_condition(cond)) if isinstance(n, ast.Name)} - {'True', 'False', 'None'}
        where = _called(defn, s['source'])
        undeclared = sorted(n for n in names if n not in defn.data)
        if undeclared:
            raise DefinitionRefused(f"갈림 {where}의 조건이 정의의 data에 없는 값을 읽습니다: {', '.join(undeclared)}", s['source'])
        # P1-03: 선언한 자료형과 맞지 않는 비교(글 값 > 70 · 수 값 in 수)는 실행 때 판정할 수 없다 — 등록 전에 거절한다. 검사기는 흐름 가져오기와
        # 같은 하나(effect_parts.condition_type_problems)다.
        types = {n: _CONDITION_TYPES[str(defn.data[n].get('type') or '').lower()] for n in names
                 if str(defn.data[n].get('type') or '').lower() in _CONDITION_TYPES}
        problems = effect_parts.condition_type_problems(cond, types)
        if problems:
            raise DefinitionRefused(f"갈림 {where}의 조건 {cond!r}{particle(cond, '이')} 값의 종류와 맞지 않습니다: {'; '.join(problems)}", s['source'])
        unproduced = sorted(n for n in names if n not in produced)
        if unproduced:
            raise DefinitionRefused(f"갈림 {where}의 조건이 읽는 값 {', '.join(unproduced)}{particle(unproduced[-1], '을')} 내는 단계가 없습니다", s['source'])
        gateway = s['source']
        before = reachable_without(gateway)
        producers = {n: sorted(a['id'] for a in defn.activities.values() if n in (a.get('outputData') or [])) for n in names - PROTECTED_OUTPUTS - given}
        behind = sorted(n for n, acts in producers.items() if acts and not any(a in before for a in acts))
        if behind:
            raise DefinitionRefused(f"갈림 {where}의 조건이 읽는 값 {', '.join(behind)}{particle(behind[-1], '은')} 이 갈림 뒤의 "
                                    f"{' · '.join(_called(defn, a) for n in behind for a in producers[n])}에서만 나옵니다. 갈림에 왔을 때는 아직 없는 값입니다", gateway)


#: 경보로 열린 처리 건이 시작할 때 이미 갖는 값(instances.start_definition 이 경보에서 넣는다)
ALERT_START_VALUES = ('asset', 'alert', 'pattern', 'alert_id', 'incident')


def start_values(defn) -> set:
    """처리 건이 시작하자마자 있는 값 — 경보로 시작하면 경보가 넣는 값, 사람이 시작하면 시작 칸."""
    if any(e.get('eventDefinition') == 'message' for e in defn.start_events()):
        return set(ALERT_START_VALUES)
    return {f.get('key') for f in (defn.raw.get('startForm') or {}).get('fields_json') or [] if isinstance(f, dict)}


def _static_connectivity(defn, all_ids):
    """A096 (process-gpt-bpmn-extractor process_validator._static_check · bpmn-process-generation-skill, R13 2차): a
    definition is refused when a node cannot be reached from the start, cannot reach an end, or an endEvent is never
    entered. A boundary event (activity.attachedEvents or event.attachedTo) is reached through its host activity. The
    extractor's fourth rule (no fan-out off a non-gateway) is `_gatewayless_splits` (A115)."""
    host_of = {ev['id']: a['id'] for a in defn.activities.values() for ev in defn.attached_events(a['id'])}
    def next_of(n):
        return [s['target'] for s in defn.outgoing(n)] + [ev for ev, host in host_of.items() if host == n]
    reach, stack = set(), [e['id'] for e in defn.start_events()]
    while stack:
        n = stack.pop()
        if n in reach:
            continue
        reach.add(n); stack.extend(next_of(n))
    unreached = [n for n in all_ids if n not in reach]
    if unreached:
        raise DefinitionRefused(f"시작에서 갈 수 없는 상자가 있습니다: {' · '.join(_called(defn, n) for n in unreached)}", unreached[0])
    ends = {e['id'] for e in defn.events.values() if e['type'] == 'endEvent'}
    # B3: backward reachability from the ends (a memoised DFS marked a node on a guarded loop dead when its only way out
    # went back through a node already on the trail)
    pred = {}
    for n in all_ids:
        for m in next_of(n):
            pred.setdefault(m, []).append(n)
    alive, stack = set(), list(ends)
    while stack:
        n = stack.pop()
        if n in alive:
            continue
        alive.add(n); stack.extend(pred.get(n, []))
    dead = [n for n in all_ids if n not in alive]
    if dead:
        raise DefinitionRefused(f"끝까지 갈 수 없는 상자가 있습니다: {' · '.join(_called(defn, n) for n in dead)}", dead[0])
    entered = {s['target'] for s in defn.sequences}
    never = sorted(e for e in ends if e not in entered)
    if never:
        raise DefinitionRefused(f"들어오는 화살표가 없는 끝이 있습니다: {' · '.join(_called(defn, n) for n in never)}", never[0])
    _gatewayless_splits(defn)
    _mixed_joins(defn, next_of, ends)


def _gatewayless_splits(defn):
    """A115 (r14 A6; bpmn-extractor process_validator._static_check `uncontrolled_split`). The engine fires every
    non-false outgoing flow of a non-gateway node, so a split without a gateway that meets again downstream runs the
    meeting activity once per branch (g1_probe: D DONE, then D created again when C finishes). The extractor only warns
    (score 1, fed to its repair loop) and skips start events; registration here refuses it, start events included,
    because the duplicate run happens the same way from a start event. Branches go through an exclusiveGateway
    (choose one) or a parallelGateway (all, joined by a parallel join)."""
    for n in [*defn.activities, *defn.events]:
        targets = sorted({s['target'] for s in defn.outgoing(n)})
        if len(targets) > 1:
            raise DefinitionRefused(f"{_called(defn, n)}에서 화살표가 {len(targets)}개로 바로 갈라집니다(→ {' · '.join(_called(defn, t) for t in targets)}). "
                                    "하나만 고르면 X 마름모, 모두 함께 하면 + 마름모에서 나누세요", n)


def _walk(edges, starts, stop=frozenset(), cut=None) -> list:
    """starts 에서 닿는 노드(가까운 차례). stop 에는 닿되 그 뒤는 가지 않는다. cut = 없는 것으로 칠 화살표 (에서, 로)."""
    order, seen, queue = [], set(), list(starts)
    while queue:
        n = queue.pop(0)
        if n in seen:
            continue
        seen.add(n)
        order.append(n)
        if n not in stop:
            queue.extend(m for m in edges.get(n, []) if (n, m) != cut)
    return order


def uncollected_splits(edges, joins, splits, alarms, ends) -> list[tuple]:
    """함께 도는 두 길이 + 합류를 거치지 않고 같은 노드에 닿는 곳 [(갈라진 곳, 만난 곳, 길의 첫 노드, 다른 길의 첫 노드)]. 엔진은 끝난 단계에 다시 닿으면
    되돌아온 것으로 보고 새로 여므로(engine._advance) 만난 뒤의 단계가 길마다 한 번씩 돈다 — 보고가 두 번 나가고 사람은 같은 일을 두 번 받는다.
      edges  노드 → 다음 노드(붙은 시계 포함) · joins + 합류 · splits 둘 이상으로 나가는 + 마름모
      alarms 끊지 않는 시계 → 붙은 단계(알림 길은 본래 길과 함께 돈다) · ends 끝 이벤트(여기서 만나는 것은 괜찮다)"""
    found = []
    pairs = [(s, a, b) for s in splits for i, a in enumerate(edges.get(s, [])) for b in edges.get(s, [])[i + 1:]]
    pairs += [(t, a, b) for t, host in alarms.items() for a in edges.get(t, []) for b in edges.get(host, []) if b not in alarms]
    for split, a, b in pairs:
        # 갈라진 곳에 다시 닿으면 거기서 멈춘다: 판단으로 되돌아가는 화살표가 있으면 본래 길이 한 바퀴 돌아 그 시계에 다시 닿는데, 다시 울리는 시계는 다음 바퀴의
        # 것이지 이번 알림 길과 만나는 것이 아니다(2026-12-23 포털 점검: 되돌아가는 그림의 멀쩡한 알림 길을 「두 번 실행된다」고 막았다)
        both = set(joins) & set(_walk(edges, [a], {split})) & set(_walk(edges, [b], {split}))        # 두 길이 함께 들어가는 + 합류 — 여기서 하나가 된다
        stop = both | {split}
        other = set(_walk(edges, [b], stop))
        meet = next((n for n in _walk(edges, [a], stop) if n in other and n not in stop and n not in ends), None)
        if meet is not None and not any(m == meet for _, m, _, _ in found):
            found.append((split, meet, a, b))
    return found


def stuck_joins(edges, joins, choosers, timers, start) -> list[tuple]:
    """들어오는 길 가운데 하나가 오지 않을 수 있는 + 합류 [(합류, 갈리는 곳, 오지 않는 길의 끝 노드)]. + 합류는 들어오는 길을 모두 기다리므로, X 마름모가 다른
    길을 고르거나 시계가 울리지 않으면 영영 열리지 않는다.
      choosers 둘 이상으로 나가는 X 마름모 · timers 붙은 시계(울릴 수도, 안 울릴 수도 있다)"""
    found = []
    for join in joins:
        sources = [n for n in edges if join in edges[n]]
        cuts = [(c, (c, d)) for c in choosers for d in edges.get(c, [])] + [(t, (n, t)) for t in timers for n in edges if t in edges[n]]
        for choice, cut in cuts:
            left = set(_walk(edges, [start], {join}, cut))
            missing = [n for n in sources if n not in left]
            if missing and len(missing) < len(sources):
                found.append((join, choice, missing[0]))
                break
    return found


def _mixed_joins(defn, next_of, ends):
    """+ 와 X 를 섞은 모임. 그림을 가져올 때는 흐름 가져오기가 같은 두 함수로 먼저 알리고, JSON 등록 · 배포는 여기서 멈춘다."""
    edges = {n: next_of(n) for n in [*defn.activities, *defn.events, *defn.gateways]}
    parallel = [g for g, x in defn.gateways.items() if x.get('type') == 'parallelGateway']
    joins = {g for g in parallel if len(defn.incoming(g)) > 1}
    alarms = {ev['id']: a['id'] for a in defn.activities.values() for ev in defn.attached_events(a['id']) if ev.get('cancelActivity') is False}
    for split, meet, a, b in uncollected_splits(edges, joins, [g for g in parallel if len(defn.outgoing(g)) > 1], alarms, ends):
        raise DefinitionRefused(f"함께 시작한 {_called(defn, a)} 쪽과 {_called(defn, b)} 쪽이 + 마름모 없이 {_called(defn, meet)}에서 만나, 그 뒤가 두 번 실행됩니다. "
                                "+로 나눈 길은 + 마름모로 모으고, 알리는 길은 따로 끝내세요", meet)
    choosers = {g for g, x in defn.gateways.items() if x.get('type') == 'exclusiveGateway' and len(defn.outgoing(g)) > 1}
    timers = {e['id'] for e in defn.events.values() if e.get('type') == 'boundaryEvent'}
    for join, choice, missing in stuck_joins(edges, joins, choosers, timers, defn.start_events()[0]['id']):
        raise DefinitionRefused(f"+ 마름모 {_called(defn, join)}{particle(_called(defn, join), '은')} 들어오는 화살표를 모두 기다리는데, {_called(defn, choice)}에 따라 {_called(defn, missing)} 쪽이 "
                                "오지 않을 수 있습니다. 하나만 오는 길을 모을 때는 X 마름모를 쓰세요", join)


def _guarded_loops(defn):
    """B3 (bpmn.io import, engine re-entry engine.py `_advance` "re-entry (loop) → a fresh row"): a cycle is accepted only
    when one of its exclusive gateways has a flow leaving the cycle (the loop can end) and it holds no parallel gateway
    (a join across iterations has no integration coverage). Effects inside a cycle need a fresh human approval each time —
    bpmn_import checks that before registration; the engine's Incident path refuses a second command anyway."""
    nodes = [*defn.activities, *defn.events, *defn.gateways]
    host_of = {ev['id']: a['id'] for a in defn.activities.values() for ev in defn.attached_events(a['id'])}
    succ = {n: [s['target'] for s in defn.outgoing(n)] + [ev for ev, host in host_of.items() if host == n] for n in nodes}
    comps = _strong_components(nodes, succ)
    for comp in comps:
        exits = [n for n in comp if defn.gateways.get(n, {}).get('type') == 'exclusiveGateway'
                 and any(s['target'] not in comp for s in defn.outgoing(n))]
        if not exits:
            raise DefinitionRefused(f"되돌아가는 길({' · '.join(_called(defn, n) for n in sorted(comp))})에서 빠져나올 X 마름모가 없습니다", sorted(comp)[0])
        if any(defn.gateways.get(n, {}).get('type') == 'parallelGateway' for n in comp):
            raise DefinitionRefused(f"되돌아가는 길({' · '.join(_called(defn, n) for n in sorted(comp))}) 안에는 + 마름모를 둘 수 없습니다", sorted(comp)[0])


def _strong_components(nodes, succ):
    """강한 연결 요소(Tarjan, 반복문) 중 반복을 이루는 것(크기 2 이상 또는 자기 자신으로 돌아가는 노드)."""
    index, low, on, stack, comps, counter = {}, {}, set(), [], [], 0
    for root in nodes:
        if root in index:
            continue
        work = [(root, 0)]
        while work:
            v, i = work.pop()
            if i == 0:
                index[v] = low[v] = counter
                counter += 1
                stack.append(v)
                on.add(v)
            children = succ.get(v, [])
            if i > 0:
                low[v] = min(low[v], low[children[i - 1]])
            while i < len(children) and children[i] in index:
                w = children[i]
                if w in on:
                    low[v] = min(low[v], index[w])
                i += 1
            if i < len(children):
                work.append((v, i + 1))
                work.append((children[i], 0))
                continue
            if low[v] == index[v]:
                comp = set()
                while True:
                    w = stack.pop()
                    on.discard(w)
                    comp.add(w)
                    if w == v:
                        break
                if len(comp) > 1 or v in children:
                    comps.append(comp)
    return comps
