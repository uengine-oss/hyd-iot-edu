"""흐름 그림(it/portal/www/flow.js hydFlow) — 처리 건의 상태 표시와 그림 원본 만들기. node 에서 실제 화면 모듈을 싣고 부른다(www_node).
그리기(bpmn-js)는 브라우저 몫이라 여기서는 그림에 얹는 값(어느 요소가 끝남 · 지금 · 멈춤인가)과 정의에서 만든 BPMN 을 본다."""
import re
from datetime import datetime, timedelta, timezone

from fastapi.encoders import jsonable_encoder

from memory_world import COURSE, fan
from procsvc import engine
from student_drawing import COOL1, L, MSG, OK, S6, make, report
from test_engine_scenes import two_approvals, world      # noqa: F401 — world 는 pytest 가 이름으로 찾는 준비물이다
from www_node import run

FILES = ['ui.js', 'instanceSteps.js', 'flow.js']

DEF = {'processDefinitionId': 'cool', 'version': '1', 'processDefinitionName': '냉각 대응',
       'roles': [{'name': 'AI 에이전트', 'endpoint': 'sys:agent'}, {'name': '운전원', 'endpoint': 'role:operator'}, {'name': '프로세스', 'endpoint': 'sys:process'}],
       'events': [{'id': 'Start', 'type': 'startEvent', 'name': '경보', 'eventDefinition': 'message'}, {'id': 'E_end', 'type': 'endEvent', 'name': '끝'},
                  {'id': 'E_rej', 'type': 'endEvent', 'name': '거절 종결'},
                  {'id': 'B_late', 'type': 'boundaryEvent', 'name': '승인 지연', 'attachedTo': 'T_approve', 'cancelActivity': False, 'eventDefinition': 'timer'}],
       'activities': [{'id': 'T_agent', 'name': '원인 진단', 'type': 'userTask', 'role': 'AI 에이전트', 'agent': 'agent:cooling'},
                      {'id': 'T_approve', 'name': '운전원 승인', 'type': 'userTask', 'role': '운전원'},
                      {'id': 'T_cmd', 'name': '냉각 명령', 'type': 'serviceTask', 'role': '프로세스'},
                      {'id': 'R_rej', 'name': '결과 보고: 거절', 'type': 'serviceTask', 'role': '프로세스'},
                      {'id': 'T_notice', 'name': '승인 지연 알림', 'type': 'serviceTask', 'role': '프로세스'}],
       'gateways': [{'id': 'G', 'name': '승인?', 'type': 'exclusiveGateway'}],
       'sequences': [{'id': 'F1', 'source': 'Start', 'target': 'T_agent'}, {'id': 'F2', 'source': 'T_agent', 'target': 'T_approve'}, {'id': 'F3', 'source': 'T_approve', 'target': 'G'},
                     {'id': 'F_ok', 'name': '승인', 'source': 'G', 'target': 'T_cmd', 'condition': "approval == '승인'"}, {'id': 'F_no', 'name': '거절', 'source': 'G', 'target': 'R_rej'},
                     {'id': 'F5', 'source': 'T_cmd', 'target': 'E_end'}, {'id': 'F6', 'source': 'R_rej', 'target': 'E_rej'}, {'id': 'F7', 'source': 'B_late', 'target': 'T_notice'}]}


def wi(activity, status, start, **more):
    return {'id': 'w-' + activity, 'activity_id': activity, 'status': status, 'start_date': start, **more}


def marks(workitems, status='RUNNING', end_event=None):
    view = {'definition': DEF, 'instance': {'proc_inst_id': 'p', 'status': status, 'end_event': end_event, 'flow_state': {'end_arrivals': [{'event': end_event}] if end_event else []}}, 'workitems': workitems}
    return run(FILES, "const m = hydFlow.marksOf(DATA); out({ st: m.st, now: m.now, lastDone: m.lastDone })", view)


def test_승인을_기다리는_동안_걸어_둔_기한_타이머는_지금_단계로_표시하지_않는다():
    """승인 단계와 그 단계에 걸린 경계 타이머가 함께 진행 중 작업 행으로 온다 — 그림의 「지금」 꼬리표는 승인 단계 하나에만 붙어야 한다."""
    got = marks([wi('T_agent', 'DONE', '01'), wi('T_approve', 'IN_PROGRESS', '02'), wi('B_late', 'IN_PROGRESS', '02'), wi('T_cmd', 'TODO', None)])
    assert got['now'] == ['T_approve']
    assert got['st']['T_agent'] == 'done' and got['st']['F2'] == 'done' and got['st']['T_approve'] == 'now'
    assert 'B_late' not in got['st'] and 'T_cmd' not in got['st'] and 'F3' not in got['st']      # 아직 가지 않은 곳은 남음(표시 없음)


def test_끝난_건은_실제로_지나간_가지만_끝남으로_표시한다():
    """반려로 끝난 건: 갈림에서 거절 가지와 그 끝만 끝남이고, 승인 가지(냉각 명령 · 끝)는 남음으로 흐리게 둔다. 엔진이 시작 전에 취소한 가지는 지나온 것이 아니다."""
    got = marks([wi('T_agent', 'DONE', '01'), wi('T_approve', 'DONE', '02'), wi('R_rej', 'DONE', '03', end_date='04'),
                 wi('T_cmd', 'CANCELLED', None, reached_at=None, log='cancelled: 가지 않은 가지'), wi('B_late', 'CANCELLED', '02', reached_at='02')], status='COMPLETED', end_event='E_rej')
    st = got['st']
    assert [st.get(k) for k in ('G', 'F_no', 'R_rej', 'F6', 'E_rej')] == ['done'] * 5
    assert [k for k in ('T_cmd', 'F_ok', 'F5', 'E_end', 'B_late', 'F7', 'T_notice') if k in st] == []
    assert got['now'] == [] and got['lastDone'] == 'R_rej'


# ---- 지나온 길은 엔진이 단계 행에 적은 판정(gateway_decisions)대로 칠한다. 아래 시험은 진짜 엔진이 낸 행을 그대로 그림에 넣는다 — 엔진이 적는 꼴이 바뀌면 여기서 드러난다
def passed(view, *kinds):
    """그림이 지나온 것으로 칠한 요소(kinds: 정의의 sequences · gateways · events)."""
    st = run(FILES, 'out(hydFlow.marksOf(DATA).st)', jsonable_encoder(view))
    return [x for k in kinds for x in view['definition'][k] if st.get(x['id']) == 'done']


def road(view):
    """지나온 선과 갈림의 id."""
    return {x['id'] for x in passed(view, 'sequences', 'gateways')}


def ends(view):
    """닿은 끝 동그라미의 이름."""
    return {x['name'] for x in passed(view, 'events') if x['type'] == 'endEvent'}


def test_갈림이_바로_이어져도_지나온_갈림과_선을_칠하고_같은_단계로_가는_가지_않은_선은_칠하지_않는다(world):      # noqa: F811
    """2026-12-26 10회차: 「승인?」 바로 뒤에 「300만 원 이하?」가 있는 그림에서 두 갈림과 선이 회색이었고, 팀장이 반려한 건에서는 가지 않은 「승인?」 → 「반려 보고」 선까지 초록이었다 — 양 끝이
    지나갔는지만 보고 짐작해, 이어진 갈림은 서로를 기다렸다."""
    c = two_approvals(world)
    c.approve('구매 담당 승인', 'skill:buy-oem', 'role:purchasing')
    way = {'F1', 'F2', 'F3', 'G1', 'F4', 'G2', 'F6'}
    assert road(c.view) == way                                                                  # 큰 금액: 구매팀장이 승인할 차례
    c.reject('구매팀장 승인', 'role:purchasing-mgr', '비싸다')
    world.settle()
    assert road(c.view) == way | {'F8', 'G3', 'F10', 'F14'}                                     # F5(구매 담당의 반려)는 가지 않았다


def test_작은_금액은_이어진_두_갈림을_지나_발주로_간_길이_칠해진다(world):      # noqa: F811
    c = two_approvals(world)
    c.approve('구매 담당 승인', 'skill:buy-cheap', 'role:purchasing')
    world.settle()
    assert road(c.view) == {'F1', 'F2', 'F3', 'G1', 'F4', 'G2', 'F7', 'F11', 'F12', 'F13'}


def test_승인을_기다리는_동안_갈라져_나간_알림의_길은_그_끝까지_칠한다(world):      # noqa: F811
    """2026-12-26 9회차: 운전원 승인에 붙인 시계가 울려 알림이 나갔는데, 그 뒤 「알림 보냄」 동그라미와 화살표가 처리 건이 끝난 뒤에도 회색(남음)이었다. 그림이 처리 건의 마지막 끝 하나만 칠해,
    이미 간 알림이 아직 안 간 것으로 읽혔다. 닿지 않은 끝(반려 종결)과, 시계가 울리기 전에 승인한 건의 알림 길은 그대로 남음이다."""
    world.deploy(COOL1, S6, 'Process_1')
    late, soon = world.alert(), world.alert(asset='HYD-02')
    for c in (late, soon):
        c.judge([fan()])
    notice = {'Flow_9', 'Flow_10'}                                                               # 시계 → 승인 지연 알림 → 알림 보냄
    soon.approve('운전원 승인', 'skill:fan-max', 'role:operator')
    world.ack()
    world.settle()
    assert soon.inst['status'] == 'COMPLETED' and ends(soon.view) == {'처리 완료'} and not notice & road(soon.view)
    assert ends(late.view) == set() and not notice & road(late.view)
    world.advance(10 * 60 + 1)
    assert late.status('운전원 승인') == 'IN_PROGRESS' and ends(late.view) == {'알림 보냄'} and notice <= road(late.view)      # 알림은 갔고, 승인은 아직 기다린다
    late.approve('운전원 승인', 'skill:fan-max', 'role:operator')
    world.ack()
    world.settle()
    assert late.inst['status'] == 'COMPLETED' and ends(late.view) == {'알림 보냄', '처리 완료'} and notice <= road(late.view)


def test_알림의_길이_본_흐름과_한_끝으로_모이면_본_흐름이_닿을_때까지_그_끝은_남음이다(world):      # noqa: F811
    """학생이 그릴 수 있는 그림: 알림을 따로 끝내지 않고 「처리 완료」로 잇고, 본 흐름은 나란히 간 두 일이 모여 바로 그 끝으로 간다. 알림이 먼저 닿았다고 끝을 칠하면 승인을 기다리는데 「처리 완료」가
    초록이고, 냉각 명령이 아직 답을 기다리는데 모이는 갈림과 그 뒤 화살표까지 지나온 것이 된다."""
    n = [('startEvent', 'S', '경보', 0, 0, MSG), ('task', 'A1', '판단', 0, 1), ('userTask', 'A2', '승인', 1, 2), ('exclusiveGateway', 'G', '승인?', 1, 3), ('parallelGateway', 'P', '나란히', 2, 4), ('serviceTask', 'C', '냉각 명령', 2, 5),
         ('serviceTask', 'W', '정비 요청', 1, 5), ('parallelGateway', 'J', '모임', 2, 6), ('endEvent', 'E', '처리 완료', 2, 8), ('serviceTask', 'X', '반려 보고', 0, 5), ('serviceTask', 'N', '승인 지연 알림', 0, 4)]
    f = [('F1', 'S', 'A1'), ('F2', 'A1', 'A2'), ('F3', 'A2', 'G'), ('F4', 'G', 'P', '승인'), ('FX', 'G', 'X', '반려'), ('P1', 'P', 'C'), ('P2', 'P', 'W'), ('J1', 'C', 'J'), ('J2', 'W', 'J'), ('JE', 'J', 'E'), ('FY', 'X', 'E'), ('FT', 'B', 'N'), ('FN', 'N', 'E')]
    part = COURSE['c3_cooling'][2]['tasks']
    m = {'name': '모이는 끝', 'start': {'kind': 'alert', 'patterns': ['COOLER_DEGRADATION']}, 'lanes': {}, 'timers': {'B': 'PT10M'}, 'flows': {'F4': OK, 'FX': {'default': True}},
         'tasks': {'A1': part['T_agent'], 'A2': part['T_approve'], 'C': part['T_cmd'], 'W': part['T_wo'], 'X': report('반려', '반려'), 'N': report('승인 지연', '늦음')}}
    world.deploy(make('Process_5', '모이는 끝', L, n, f, [('B', 'A2', '10분')], {'G': 'FX'}), m, 'Process_5')
    c = world.alert()
    c.judge([fan()])
    world.advance(10 * 60 + 1)
    waiting = {'F1', 'F2', 'FT', 'FN'}
    assert (ends(c.view), road(c.view)) == (set(), waiting)                                      # 알림은 갔고(화살표), 승인은 아직이다(동그라미)
    c.approve('승인', 'skill:fan-max', 'role:operator')
    assert (c.status('정비 요청'), c.status('냉각 명령')) == ('DONE', 'SUBMITTED')                # 정비 요청은 끝났고 냉각 명령은 설비의 답을 기다린다
    parted = waiting | {'F3', 'G', 'F4', 'P', 'P1', 'P2'}
    assert (ends(c.view), road(c.view)) == (set(), parted)
    world.ack()
    world.settle()
    assert c.inst['status'] == 'COMPLETED' and (ends(c.view), road(c.view)) == ({'처리 완료'}, parted | {'J1', 'J2', 'J', 'JE'})


def drive(steps, activities, sequences, gateways, values=None):
    """작은 흐름을 엔진의 규칙만으로 돌린다: steps = [(단계, 낸 값), …] 차례로 끝낸다. 돌려줌 = 화면이 읽는 처리 건 답(정의 · 작업 행)."""
    raw = {'processDefinitionId': 'probe', 'processDefinitionName': 'probe', 'version': '1', 'roles': [{'name': '담당', 'endpoint': 'user:me'}], 'data': [{'name': 'said', 'type': 'Text'}],
           'events': [{'id': 'start', 'type': 'startEvent'}, {'id': 'end', 'type': 'endEvent', 'name': '끝'}], 'activities': [{'id': a, 'name': a, 'type': 'userTask', 'role': '담당', 'tool': 'formHandler:f', 'outputData': ['said']} for a in activities],
           'gateways': [{'id': g, 'type': kind} for g, kind in gateways.items()], 'sequences': [{'id': f'{a}>{b}', 'source': a, 'target': b, **more} for a, b, more in sequences]}
    at, defn = datetime(2026, 12, 26, 6, 0, tzinfo=timezone.utc), engine.Definition.from_dict(raw)
    inst = engine.new_instance(defn, values or {}, now=at)
    rows = list(engine.start(defn, inst, now=at).created)
    for n, (aid, out) in enumerate(steps, 1):
        row, now = next(w for w in reversed(rows) if w['activity_id'] == aid and w['status'] == 'IN_PROGRESS'), at + timedelta(minutes=n)
        engine.submit(defn, inst, row, out, now=now)
        got = engine.process_submitted(defn, inst, row, rows, now=now)
        assert not got.pending, row['log']
        rows += [w for w in got.created if w not in rows]
    return {'definition': raw, 'instance': inst, 'workitems': rows}


def test_되돌아가는_화살표는_정말_되돌아간_건에서만_칠한다():
    """교대 그림: 한 번에 넘긴 건에서도 「다시 써 와」 화살표가 초록이라 다시 쓴 것처럼 보였다. 되돌아갔다가 넘긴 건은 두 길을 모두 지났다."""
    flow = (['write', 'check'], [('start', 'write', {}), ('write', 'check', {}), ('check', 'ok?', {}), ('ok?', 'write', {'condition': "said == '다시'"}), ('ok?', 'end', {'properties': {'default': True}})], {'ok?': 'exclusiveGateway'})
    once = {'start>write', 'write>check', 'check>ok?', 'ok?', 'ok?>end'}
    assert road(drive([('write', {}), ('check', {'said': '좋다'})], *flow)) == once
    assert road(drive([('write', {}), ('check', {'said': '다시'}), ('write', {}), ('check', {'said': '좋다'})], *flow)) == once | {'ok?>write'}


def test_참인_선이_여럿이면_엔진이_고른_선만_칠한다():
    """엔진은 참인 선이 여럿이면 priority 가 작은 것 하나로 간다. 두 선이 같은 단계로 들어가면 양 끝만 봐서는 어느 선으로 갔는지 알 수 없다."""
    flow = (['ask', 'buy'], [('start', 'ask', {}), ('ask', 'g', {}), ('g', 'buy', {'id': 'big', 'condition': "said != '싸다'", 'properties': {'priority': 2}}), ('g', 'buy', {'id': 'rush', 'condition': "said == '급하다'", 'properties': '{"priority": 1}'}),
                             ('g', 'end', {'properties': {'default': True}}), ('buy', 'end', {})], {'g': 'exclusiveGateway'})
    assert road(drive([('ask', {'said': '급하다'})], *flow)) == {'start>ask', 'ask>g', 'g', 'rush'}
    # 앞섬이 적혀 있지 않으면 정의에 적힌 차례다(2026-12-30) — id 글자 순이면 화면은 a_late 를, 엔진은 z_first 를 골라 어긋난다
    plain = (flow[0], [*flow[1][:2], ('g', 'buy', {'id': 'z_first', 'condition': "said != '싸다'"}), ('g', 'buy', {'id': 'a_late', 'condition': "said == '급하다'"}), *flow[1][4:]], flow[2])
    assert road(drive([('ask', {'said': '급하다'})], *plain)) == {'start>ask', 'ask>g', 'g', 'z_first'}


def test_시작_바로_뒤의_갈림과_나란히_갈라졌다_모이는_길도_지나온_만큼만_칠한다():
    """시작에는 작업 행이 없어 바로 뒤 갈림의 판정이 남지 않는다 — 그 갈림만 지나간 곳으로 이어지는 선을 간 것으로 본다. 모이는 갈림은 모든 가지가 닿아야 지나간 것이다."""
    flow = (['a', 'x', 'y', 'last'], [('start', 'a', {}), ('a', 'split', {}), ('split', 'x', {}), ('split', 'y', {}), ('x', 'join', {}), ('y', 'join', {}), ('join', 'last', {}), ('last', 'end', {})], {'split': 'parallelGateway', 'join': 'parallelGateway'})
    opened = {'start>a', 'a>split', 'split', 'split>x', 'split>y'}
    assert road(drive([('a', {}), ('x', {})], *flow)) == opened                                 # y 가 끝날 때까지 모이는 갈림에서 기다린다
    assert road(drive([('a', {}), ('x', {}), ('y', {})], *flow)) == opened | {'x>join', 'y>join', 'join', 'join>last'}
    fork = (['hurry', 'usual'], [('start', 'g', {}), ('g', 'hurry', {'condition': "said == '급하다'"}), ('g', 'usual', {'properties': {'default': True}}), ('hurry', 'end', {}), ('usual', 'end', {})], {'g': 'exclusiveGateway'})
    assert road(drive([], *fork, values={'said': '급하다'})) == {'start>g', 'g', 'g>hurry'}


def test_실패한_AI_단계는_멈춤으로_표시되고_그_단계가_지금_자리다():
    got = marks([wi('T_agent', 'IN_PROGRESS', '01', draft_status='FAILED')])
    assert got['st']['T_agent'] == 'fail' and got['now'] == ['T_agent']


def test_그림_원본이_없는_흐름은_정의의_단계_갈림_선으로_BPMN_을_만든다():
    """정의(JSON)로만 등록된 흐름: 요소 id 가 정의와 같아야 상태 표시가 그 요소에 얹힌다. 경계 타이머는 붙은 단계와 「멈추지 않음」을 그대로 싣는다."""
    xml = run(FILES, "out(hydFlow.defToXml(DATA))", DEF)
    assert 'BPMNDiagram' not in xml      # 배치 정보는 없다 — 화면이 자동으로 놓고 그 사실을 알린다
    ids = set(re.findall(r'<bpmn:(?:\w+) id="([^"]+)"', xml))
    assert {'Start', 'E_end', 'E_rej', 'B_late', 'T_agent', 'T_approve', 'T_cmd', 'R_rej', 'T_notice', 'G', 'F1', 'F_ok', 'F7'} <= ids
    assert '<bpmn:boundaryEvent id="B_late" name="승인 지연" attachedToRef="T_approve" cancelActivity="false"><bpmn:timerEventDefinition/>' in xml
    assert '<bpmn:sequenceFlow id="F_ok" name="승인" sourceRef="G" targetRef="T_cmd"/>' in xml
    assert '<bpmn:startEvent id="Start" name="경보"><bpmn:messageEventDefinition/></bpmn:startEvent>' in xml


def test_남은_길은_정해진_데까지만_잇고_갈림_뒤는_가지마다_따로_낸다():
    """독립 검토 가-1: 승인 전에도 「… → 결과 보고: 정상」처럼 한 길을 골라 끝까지 적어 결과가 정해진 것처럼 읽혔다. 갈림에서 멈추고 가지를 모두 낸다."""
    view = {'definition': DEF, 'instance': {'status': 'RUNNING'}, 'workitems': [wi('T_agent', 'DONE', '01'), wi('T_approve', 'IN_PROGRESS', '02')]}
    got = run(FILES, "const m = hydFlow.pathModel(DATA.definition, DATA.workitems, DATA.instance); out([m.nodes.map(n => [n.id, n.state, n.who]), m.end, m.fork])", view)
    assert got[0] == [['T_agent', 'done', 'agent'], ['T_approve', 'now', 'human']] and got[1] is None      # 승인 뒤의 단계는 「남은 단계」 한 줄에 넣지 않는다
    assert got[2] == {'name': '승인?', 'branches': [{'label': '승인', 'steps': ['냉각 명령'], 'more': None, 'end': '끝'},
                                                   {'label': '거절', 'steps': ['결과 보고: 거절'], 'more': None, 'end': '거절 종결'}]}


def test_갈림이_없는_남은_길은_끝까지_잇는다():
    view = {'definition': DEF, 'instance': {'status': 'RUNNING'}, 'workitems': [wi('T_agent', 'DONE', '01'), wi('T_approve', 'DONE', '02'), wi('T_cmd', 'IN_PROGRESS', '03')]}
    got = run(FILES, "const m = hydFlow.pathModel(DATA.definition, DATA.workitems, DATA.instance); out([m.nodes.map(n => [n.id, n.state]), m.end && m.end.id, m.fork])", view)
    assert got == [[['T_agent', 'done'], ['T_approve', 'done'], ['T_cmd', 'now']], 'E_end', None]


FILE_XML = '<bpmn:definitions xmlns:bpmn="b" xmlns:bpmndi="d"><bpmn:process id="p"/><bpmndi:BPMNDiagram id="D"/></bpmn:definitions>'      # 배치 정보가 든 그림(자동 배치를 거치지 않는다)
ASK = """const calls = [];
fetch = async u => { calls.push(u); return { status: DATA.status, ok: DATA.status === 200, text: async () => DATA.xml }; };
UI.need = async () => {}; window.hydBpmnLayout = { ensureLayout: async xml => ({ xml, laidOut: true }) };      // 브라우저 부품(자동 배치) 대역 — 정의에서 만든 그림은 이 길로 간다
let got; try { const s = await hydFlow.xmlOf(DATA.def); got = { source: s.source, file: s.xml === DATA.xml, laidOut: !!s.laidOut }; } catch (e) { got = { error: e.message }; }
out({ got, calls, back: hydFlow.defIdOf('task_x3a_draft'), seq: hydFlow.defIdOf('seq_x3a_0') });"""


def ask(status, **more):
    d = {'processDefinitionId': 'c3_cooling', 'version': '2', 'events': [{'id': 'ev:start', 'type': 'startEvent'}], 'gateways': [],
         'activities': [{'id': 'task:draft', 'name': '초안', 'type': 'userTask'}], 'sequences': [{'id': 'seq:0', 'source': 'ev:start', 'target': 'task:draft'}], **more}
    return run(FILES, ASK, {'def': d, 'status': status, 'xml': FILE_XML}, prelude="var API = { process: '' };")      # API 주소 표(app.js)의 대역


def test_흐름_그림은_가져온_흐름이_아니어도_서버에_먼저_묻고_받은_그림의_id를_정의의_id와_잇는다():
    """기본 제공 흐름에도 사람이 배치한 그림이 서버에 있다 — 전에는 정의에 bpmnImport 가 있을 때만 물어 기본 제공 흐름이 늘 자동 배치로 그려졌다.
    서버는 그림의 id 를 xid 규칙(task:draft → task_x3a_draft)으로 바꿔 내주므로, 받은 그림을 쓸 때 정의의 모든 id 의 대응을 채워야 상태 표시와 누름이 그 단계를 찾는다."""
    got = ask(200)      # bpmnImport 가 없는 흐름
    assert got['calls'] == ['/api/flows/c3_cooling/versions/2/bpmn']
    assert got['got'] == {'source': 'file', 'file': True, 'laidOut': False}
    assert got['back'] == 'task:draft' and got['seq'] == 'seq:0'


def test_서버에_그림이_없으면_정의에서_만들어_자동으로_놓고_그_밖의_실패는_오류로_드러낸다():
    for status in (204, 404):
        got = ask(status)
        assert got['got'] == {'source': 'definition', 'file': False, 'laidOut': True} and len(got['calls']) == 1, (status, got)
    assert ask(500)['got'] == {'error': '흐름 그림 원본을 읽지 못했습니다(500)'}


def test_끝_이름이_처리_완료이면_어디서_끝났는지를_따로_말하지_않는다():
    """새 판본의 끝 이벤트 이름은 「처리 완료」다 — 「처리 건은 「처리 완료」에서 끝났습니다」 같은 문장이 나오지 않게 한 곳(UI.plainEnd)에서 가른다."""
    assert run(['ui.js'], "out(['처리 완료', '끝', ' 종료 ', '', null, '반려 종결', '책임자 확인으로 종료'].map(x => UI.plainEnd(x)))") == [True, True, True, True, True, False, False]


def test_옛_판본으로_돈_처리_건의_옛_단계_이름은_지금_이름으로_보인다():
    assert run(['ui.js'], "out(['재관측', '작업지시 등록', '결과 보고: 거절', '거절 종결', '원인 진단'].map(x => UI.flowName(x)))") == ['효과 확인', '정비 요청 등록', '결과 보고: 반려', '반려 종결', '원인 진단']


def test_가지_않은_길의_취소_줄은_지나온_것도_멈춤도_아니고_다시_수행_뒤에는_앞_차수의_닫힌_줄이_지금_단계를_가리지_않는다():
    """서버가 취소 까닭을 한국어(「취소: 처리 건이 끝남 — …」)로 적기 시작하자, 글머리 「cancelled:」로 가르던 화면이 가지 않은 길의 줄을 모두
    「멈춤」으로 그렸다. 판정은 까닭 글도 시작 시각도 아니고 서버가 줄마다 싣는 reached_at(흐름이 그 단계에 닿은 시각, 닿은 적 없으면 null) 하나다. 다시 수행 뒤에는 앞 차수의 닫힌 줄이 남아 머리 줄이
    「1번째 단계 … 에서 멈춤」이라고 했다 — 지금 차수의 줄만 지금 상태다."""
    T0, T1, T2 = '2026-11-14T06:33:04.882Z', '2026-11-14T06:33:07.835Z', '2026-11-14T06:34:37.270Z'
    rows = [   # 반려로 끝난 건: 냉각 명령은 처리 건이 열릴 때 만들어져 한 번도 시작되지 않고 닫혔다(까닭 글은 한국어)
        wi('T_agent', 'DONE', T0, end_date=T1), wi('T_approve', 'DONE', T1, end_date=T2),
        wi('T_cmd', 'CANCELLED', T0, end_date=T2, reached_at=None, log='취소: 처리 건이 끝남 — 거절 종결; '), wi('R_rej', 'DONE', T2, end_date=T2)]
    got = marks(rows, status='COMPLETED', end_event='E_rej')
    assert 'T_cmd' not in got['st'] and got['st']['R_rej'] == 'done' and got['now'] == []
    # 다시 수행: 앞 차수(0)의 승인 줄은 기다리던 중에 닫혔고(시작된 적 있음), 새 차수(1)의 승인 줄이 지금 내가 할 일이다
    again = [dict(wi('T_agent', 'DONE', T0, end_date=T1), id='a0', generation=0), dict(wi('T_approve', 'CANCELLED', T1, end_date=T2, reached_at=T1, log='rework superseded: r1; '), id='p0', generation=0),
             dict(wi('T_cmd', 'CANCELLED', T1, end_date=T2, reached_at=T1, log='rework superseded: r1; '), id='c0', generation=0),      # 앞 차수에서 시작됐다가 닫힌 줄 — 새 차수의 같은 단계는 아직 예정이다
             dict(wi('T_agent', 'DONE', T2, end_date=T2), id='a1', generation=1), dict(wi('T_approve', 'IN_PROGRESS', T2), id='p1', generation=1), dict(wi('T_cmd', 'TODO', T2), id='c1', generation=1)]
    view = {'definition': DEF, 'instance': {'proc_inst_id': 'p', 'status': 'RUNNING'}, 'workitems': again}
    nodes = run(FILES, "const m = hydFlow.pathModel(DATA.definition, DATA.workitems, DATA.instance); out(m.nodes.map(n => [n.id, n.state]))", view)
    assert ['T_approve', 'now'] in nodes and not any(state == 'fail' for _, state in nodes), nodes
    assert marks(again)['now'] == ['T_approve']


def test_가려진_화면에서_그린_흐름_그림은_오류_없이_실리고_보이는_순간_읽을_크기로_놓인다():
    """2026-11-14 한 바퀴: 관리 화면에서 [기준으로 되돌리기]를 하면 흐름 화면이 가려진 채 목록을 다시 읽어 그림을 그린다. 캔버스 크기가 0 이라 bpmn-js 의
    배율이 0 이 되고 「흐름 그림을 그리지 못했습니다 — … non-finite」로 끝나, 그 뒤 흐름 화면을 열면 그림 대신 오류 판이 보였다.
    실제 index.html · flow.js · bpmn-js 를 실제 브라우저로 연다(브라우저 밖의 process 응답만 빈 값으로 준다)."""
    from fastapi import FastAPI
    from fastapi.staticfiles import StaticFiles
    from playwright.sync_api import sync_playwright
    from conftest import ROOT, WWW, Served
    app = FastAPI()
    app.mount('/', StaticFiles(directory=WWW, html=True))
    served = Served(app)
    xml = (ROOT / 'it/process/definitions/shift_handover.bpmn').read_text(encoding='utf-8')
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            page = b.new_page(viewport={'width': 1440, 'height': 900})
            errors = []
            page.on('console', lambda m: m.type == 'error' and 'hydFlow' in m.text and errors.append(m.text))
            page.route('**/svc/**', lambda route: route.fulfill(json={}))
            page.goto(served.url + '/index.html')
            page.wait_for_function("() => typeof hydFlow !== 'undefined' && typeof UI !== 'undefined'")
            page.evaluate("""xml => { const box = document.createElement('div'); box.id = 'hiddenFlow'; box.style.display = 'none';
                const host = document.createElement('div'); host.id = 'hiddenFlowHost'; box.appendChild(host); document.querySelector('main').appendChild(box);
                hydFlow.show(host, { key: 'k1', title: '교대', cap: '판본 1', mine: false, load: async () => ({ xml }) }); }""", xml)
            page.wait_for_function("() => window.BpmnJS", timeout=20000); page.wait_for_timeout(800)
            assert errors == [] and page.locator('#hiddenFlowHost .alert').count() == 0          # 가려진 동안에는 기다리고 오류를 내지 않는다(글자 크기를 칸의 폭에 맞춰 정한다)
            page.evaluate("() => { document.querySelector('#hiddenFlow').style.display = ''; }")
            page.wait_for_function("() => { const D = document.querySelector('#hiddenFlowHost')._flow.D; if (!D) return false; const z = D.viewer.get('canvas').zoom(); return Number.isFinite(z) && z > 0; }", timeout=10000)
            page.wait_for_timeout(300)
            got = page.evaluate("""() => { const host = document.querySelector('#hiddenFlowHost'), c = host._flow.D.viewer.get('canvas'), vb = c.viewbox();
                const text = host.querySelector('.djs-shape[data-element-id] text'), px = parseFloat(getComputedStyle(text).fontSize) * c.zoom();
                return { px, inside: vb.x <= vb.inner.x && vb.inner.x < vb.x + vb.width, boxes: host.querySelectorAll('.djs-shape').length }; }""")
            assert 11.4 <= got['px'] <= 16 and got['inside'] and got['boxes'] > 5, got                # 보이는 순간 상자의 글자가 읽을 크기(화면에서 11.5px 이상)로, 그림의 시작 쪽이 판 안에 놓인다
            assert errors == []
            b.close()
    finally:
        served.close()


def test_진행_길의_끝남_지금_남음은_밝은_캔버스에서_서로_다른_색으로_또렷이_보인다():
    """흐름 그림은 밝은 캔버스(옅은 회색 바탕 · 흰 상자)에 그린다. 상태색이 바탕에 묻히면 「어디까지 왔는가」를 읽을 수 없다:
    끝남 · 지금 · 남음의 테두리가 서로 다른 색이고 저마다 캔버스 바탕과 대비 3 이상(글자가 아닌 그림의 기준), 상자 안의 글자는 그 상자의 면과 대비 4.5 이상,
    지금 단계의 꼬리표 글자도 꼬리표 바탕과 4.5 이상이어야 한다. 차선 틀은 상자보다 옅다(상자와 선이 주인공).
    실제 index.html · flow.js · bpmn-js 를 실제 브라우저로 연다(그림 원본이 없는 흐름 — 정의에서 만들어 자동으로 놓는 길)."""
    import json

    from fastapi import FastAPI
    from fastapi.staticfiles import StaticFiles
    from playwright.sync_api import sync_playwright
    from conftest import WWW, Served
    app = FastAPI()
    app.mount('/', StaticFiles(directory=WWW, html=True))
    served = Served(app)
    view = {'definition': DEF, 'instance': {'proc_inst_id': 'p1', 'status': 'RUNNING', 'end_event': None},
            'workitems': [wi('T_agent', 'DONE', '01'), wi('T_approve', 'IN_PROGRESS', '02'), wi('T_cmd', 'TODO', None)]}
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            page = b.new_page(viewport={'width': 1440, 'height': 900})
            page.route('**/svc/**', lambda route: route.fulfill(status=404, body='') if '/bpmn' in route.request.url else route.fulfill(json={}))
            page.goto(served.url + '/index.html')
            page.wait_for_function("() => typeof hydFlow !== 'undefined' && typeof UI !== 'undefined'")
            page.evaluate("""view => { const host = document.createElement('div'); host.id = 'stateFlowHost'; host.style.cssText = 'position:fixed;left:0;top:0;width:1100px;z-index:999';
                document.body.appendChild(host); hydFlow.mount(host, view, { mine: ['T_approve'] }); }""", view)
            page.wait_for_function("() => { const h = document.querySelector('#stateFlowHost'); return h._flow && h._flow.D; }", timeout=20000)
            page.wait_for_timeout(300)
            got = page.evaluate(r"""() => {
              // 색 글(rgb · color(srgb …) · oklch — 키트의 색은 oklch 다)을 브라우저가 실제로 칠하는 값으로 읽는다: 흰 바탕 위에 칠한 한 점
              const lum = c => { const x = document.createElement('canvas').getContext('2d'); x.fillStyle = '#fff'; x.fillRect(0, 0, 1, 1); x.fillStyle = c; x.fillRect(0, 0, 1, 1);
                const [r, g, b] = [...x.getImageData(0, 0, 1, 1).data].slice(0, 3).map(v => v / 255).map(x => x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
              const ratio = (a, b) => { const x = lum(a), y = lum(b); return +((Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05)).toFixed(2); };
              const host = document.querySelector('#stateFlowHost'), bg = getComputedStyle(host.querySelector('.canvas')).backgroundColor;
              const of = id => { const g = host.querySelector(`.djs-shape[data-element-id="${hydFlow.xid(id)}"]`), box = g.querySelector('.djs-visual > rect'), s = getComputedStyle(box), text = g.querySelector('.djs-visual text');
                const fade = parseFloat(getComputedStyle(g.querySelector('.djs-visual')).opacity);
                return { cls: g.getAttribute('class'), stroke: s.stroke, edge: ratio(s.stroke, bg), text: ratio(getComputedStyle(text).fill, s.fill), fade }; };
              const tip = host.querySelector('.bpmn-tip'), ts = getComputedStyle(tip);
              return { done: of('T_agent'), now: of('T_approve'), todo: of('T_cmd'), tip: { text: tip.textContent, ratio: ratio(ts.color, ts.backgroundColor) }, check: host.querySelectorAll('.bpmn-check').length }; }""")
            assert 'is-done' in got['done']['cls'] and 'is-now' in got['now']['cls'] and 'is-todo' in got['todo']['cls'], got
            assert len({got[k]['stroke'] for k in ('done', 'now', 'todo')}) == 3, got                     # 세 상태의 테두리색이 서로 다르다
            assert all(got[k]['edge'] >= 3 for k in ('done', 'now')), got                                 # 끝남 · 지금의 테두리는 캔버스 바탕 위에서 또렷하다
            assert all(got[k]['text'] >= 4.5 for k in ('done', 'now', 'todo')), got                       # 상자 안 글자는 그 상자의 면 위에서 읽힌다
            assert got['todo']['fade'] < 1 and got['done']['fade'] == 1 and got['now']['fade'] == 1, got  # 남은 단계만 흐리다
            assert got['tip']['text'] == '지금 · 내가 할 일' and got['tip']['ratio'] >= 4.5 and got['check'] == 1, got
            b.close()
    finally:
        served.close()


def test_누르면_열리는_흐름_그림의_상자는_손가락_모양이고_올리면_그림자가_지며_누를_수_없는_그림의_상자는_그렇지_않다():
    """처리 건의 흐름 그림은 상자를 누르면 그 단계의 옆 판이 열린다(onPick). 누를 수 있다는 것이 그림에서 보여야 한다(디자인기준 1-6):
    상자(끝남 · 지금 · 남음 모두 — 남은 단계도 눌리면 정의가 열린다)는 손가락 모양이고 올리면 그림자가 지며 올려 두면 뜨는 한 줄이 있다. 갈림 · 시작 · 끝은 눌리지 않으므로 손가락 모양이 아니다.
    누름 처리가 없는 그림(흐름 화면의 보기)의 상자는 손가락 모양도 올림 표시도 없다."""
    from fastapi import FastAPI
    from fastapi.staticfiles import StaticFiles
    from playwright.sync_api import sync_playwright
    from conftest import WWW, Served
    app = FastAPI()
    app.mount('/', StaticFiles(directory=WWW, html=True))
    served = Served(app)
    view = {'definition': DEF, 'instance': {'proc_inst_id': 'p1', 'status': 'RUNNING', 'end_event': None},
            'workitems': [wi('T_agent', 'DONE', '01'), wi('T_approve', 'IN_PROGRESS', '02'), wi('T_cmd', 'TODO', None)]}
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            page = b.new_page(viewport={'width': 1440, 'height': 900})
            page.route('**/svc/**', lambda route: route.fulfill(status=404, body='') if '/bpmn' in route.request.url else route.fulfill(json={}))
            page.goto(served.url + '/index.html')
            page.wait_for_function("() => typeof hydFlow !== 'undefined' && typeof UI !== 'undefined'")
            page.evaluate("""view => { window.picked = []; for (const [id, top, opts] of [['pickHost', 0, { mine: ['T_approve'], onPick: x => window.picked.push(x) }], ['plainHost', 430, { mine: ['T_approve'] }]]) {
                const host = document.createElement('div'); host.id = id; host.style.cssText = `position:fixed;left:0;top:${top}px;width:1100px;z-index:999`; document.body.appendChild(host); hydFlow.mount(host, view, opts); } }""", view)
            page.wait_for_function("() => ['pickHost', 'plainHost'].every(id => { const h = document.getElementById(id); return h._flow && h._flow.D; })", timeout=20000)
            page.wait_for_timeout(400)
            look = """([host, id]) => { const g = document.querySelector(`#${host} .djs-shape[data-element-id="${hydFlow.xid(id)}"]`), v = g.querySelector('.djs-visual');
              return { cursor: getComputedStyle(g).cursor, filter: getComputedStyle(v).filter, tip: (g.querySelector(':scope > title') || {}).textContent || '' }; }"""
            center = """([host, id]) => { const r = document.querySelector(`#${host} .djs-shape[data-element-id="${hydFlow.xid(id)}"] .djs-visual > rect`).getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }"""
            for step in ('T_agent', 'T_approve', 'T_cmd'):
                page.mouse.move(1, 899); page.wait_for_timeout(200)
                rest = page.evaluate(look, ['pickHost', step])
                page.mouse.move(*page.evaluate(center, ['pickHost', step])); page.wait_for_timeout(250)
                over = page.evaluate(look, ['pickHost', step])
                assert rest['cursor'] == 'pointer' and '자세한 내용' in rest['tip'], (step, rest)
                assert over['filter'] != rest['filter'] and 'drop-shadow' in over['filter'], (step, rest, over)
            page.mouse.click(*page.evaluate(center, ['pickHost', 'T_agent']))
            assert page.evaluate('window.picked') == ['T_agent']
            # 갈림 · 시작 · 끝은 누르는 것이 아니다
            others = page.evaluate("""() => [...document.querySelectorAll('#pickHost .djs-shape')].filter(g => !g.classList.contains('can-pick') && g.querySelector('.djs-visual > :is(polygon, circle)')).map(g => getComputedStyle(g).cursor)""")
            assert others and 'pointer' not in others, others
            # 누름 처리가 없는 그림: 손가락 모양도 올림 표시도 없다
            page.mouse.move(1, 899); page.wait_for_timeout(200)
            rest = page.evaluate(look, ['plainHost', 'T_agent'])
            page.mouse.move(*page.evaluate(center, ['plainHost', 'T_agent'])); page.wait_for_timeout(250)
            over = page.evaluate(look, ['plainHost', 'T_agent'])
            assert rest['cursor'] != 'pointer' and over == rest and not rest['tip'], (rest, over)
            b.close()
    finally:
        served.close()


def test_흐름_그림은_도구_막대가_그림_칸_밖에_서므로_맨_위_상자_위에_빈_띠를_남기지_않는다():
    """흐름 화면 작업자가 찾은 것(2026-11-16): 긴 흐름을 읽을 크기로 열 때(fitPlan) 그림 위에 56px 를 비웠다 — 도구 막대가 그림에 겹쳐 뜨던 때의 값이다.
    지금 막대는 그림 칸 위에 따로 서므로 그 자리가 60px 쯤의 빈 띠로 남았다. 흐름 화면의 그림(show)을 실제 브라우저로 잰다: 그림 칸의 윗선에서 보이는 맨 위 상자(차선 틀 포함)까지가
    상자 한 개 높이의 절반을 넘지 않는다. 처리 건의 흐름 그림은 test_www_instances.py 의 진행 상황 시험이 같은 것을 잰다."""
    from fastapi import FastAPI
    from fastapi.staticfiles import StaticFiles
    from playwright.sync_api import sync_playwright
    from conftest import ROOT, WWW, Served
    app = FastAPI()
    app.mount('/', StaticFiles(directory=WWW, html=True))
    served = Served(app)
    xml = (ROOT / 'it/process/definitions/shift_handover.bpmn').read_text(encoding='utf-8')
    gap = """sel => { const stage = document.querySelector(sel + ' .bpmn').getBoundingClientRect();
        const all = [...document.querySelectorAll(sel + ' .djs-shape')].map(g => g.getBoundingClientRect()).filter(b => b.width > 0 && b.right > stage.left && b.left < stage.right && b.bottom > stage.top);
        const tasks = [...document.querySelectorAll(sel + ' .djs-shape')].filter(g => !g.classList.contains('is-lane') && g.querySelector('.djs-visual > rect')).map(g => g.getBoundingClientRect()).filter(b => b.width > 30);
        return { top: Math.round(Math.min(...all.map(b => b.top)) - stage.top), box: Math.round(Math.max(...tasks.map(b => b.height))) }; }"""
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            page = b.new_page(viewport={'width': 1440, 'height': 900})
            page.route('**/svc/**', lambda route: route.fulfill(json={}))
            page.goto(served.url + '/index.html')
            page.wait_for_function("() => typeof hydFlow !== 'undefined' && typeof UI !== 'undefined'")
            page.evaluate("""xml => { const host = document.createElement('div'); host.id = 'longFlowHost'; host.style.width = '480px'; document.querySelector('main .view.active').prepend(host);
                hydFlow.show(host, { key: 'k2', title: '교대', cap: '판본 1', mine: false, load: async () => ({ xml }) }); }""", xml)
            page.wait_for_function("() => { const h = document.querySelector('#longFlowHost'); return h._flow && h._flow.D && h._flow.D.viewer.get('canvas').zoom() > 0; }", timeout=20000)
            page.wait_for_timeout(500)
            shown = page.evaluate(gap, '#longFlowHost')
            partial = page.evaluate("() => document.querySelector('#longFlowHost')._flow.D.partial")
            assert partial is True, '이 시험은 긴 흐름(시작 쪽만 여는 경우)을 재야 한다'
            assert 0 <= shown['top'] <= shown['box'] / 2, shown
            b.close()
    finally:
        served.close()


def test_끝난_건의_그림은_닿은_끝이_보이고_전체_흐름은_이름대로_전체가_보이며_대화상자_안의_알림은_가려지지_않는다():
    """2026-12-24 9~11회차: ① 끝 원을 줄 오른쪽 끝에 놓은 그림은 마지막 단계 둘레만 보여 끝이 화면 밖이었다 — 끝까지 갔는지 눈으로 볼 수 없다. ② [전체 흐름]을 눌러도 긴 그림은 한쪽만 나와
    [화면에 맞춤]을 한 번 더 눌러야 했다. ③ 옆 판(모달 대화상자)이 열려 있을 때 뜬 알림은 그 밑에 깔려 보이지 않았다. 실제 index.html · flow.js · bpmn-js 를 실제 브라우저로 잰다."""
    import student_drawing as d
    from fastapi import FastAPI
    from fastapi.staticfiles import StaticFiles
    from playwright.sync_api import sync_playwright
    from conftest import WWW, Served
    n = [('startEvent', 'S', '정비 알림', 0, 0), ('task', 'A', '정비 계획 제안', 0, 1), ('userTask', 'B', '설비보전팀장 승인', 1, 2), ('exclusiveGateway', 'G', '승인?', 1, 3), ('serviceTask', 'W', '정비 요청 등록', 2, 4), ('serviceTask', 'R', '반려 보고', 1, 4),
         ('endEvent', 'E', '정비팀에 넘김', 2, 11), ('endEvent', 'E2', '반려 종결', 1, 5)]
    f = [('F1', 'S', 'A'), ('F2', 'A', 'B'), ('F3', 'B', 'G'), ('F4', 'G', 'W', '승인'), ('F5', 'G', 'R', '반려'), ('F6', 'W', 'E'), ('F7', 'R', 'E2')]
    xml, act = d.make('Process_pm', '내 정기 정비', d.L, n, f, (), {'G': 'F5'}), [x for x in n if 'ask' in x[0]]
    view = {'definition': {'processDefinitionId': 'Process_pm', 'version': '1', 'processDefinitionName': '내 정기 정비', 'roles': [], 'activities': [{'id': x[1], 'name': x[2], 'type': x[0]} for x in act],
                           'events': [{'id': x[1], 'name': x[2], 'type': x[0]} for x in n if 'Event' in x[0]], 'gateways': [{'id': 'G', 'name': '승인?', 'type': 'exclusiveGateway'}], 'sequences': [{'id': x[0], 'source': x[1], 'target': x[2]} for x in f]},
            'instance': {'proc_inst_id': 'p1', 'proc_inst_name': '내 정기 정비 HYD-02', 'status': 'COMPLETED', 'end_event': 'E'},
            'workitems': [wi(i, 'DONE', f'2026-12-24T00:0{k}:00Z', end_date=f'2026-12-24T00:0{k + 1}:00Z') for k, i in enumerate('ABW')]}
    app = FastAPI()
    app.mount('/', StaticFiles(directory=WWW, html=True))
    served = Served(app)
    inside = """([sel, ids]) => { const box = document.querySelector(sel).getBoundingClientRect(), of = id => { const g = [...document.querySelectorAll(`${sel} [data-element-id="${id}"]`)].pop(); return g && g.getBoundingClientRect(); };
        return Object.fromEntries(ids.map(id => { const r = of(id); return [id, !!r && r.left >= box.left - 1 && r.right <= box.right + 1 && r.top >= box.top - 1 && r.bottom <= box.bottom + 1]; })); }"""
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            for width in (1280, 1440):
                page = b.new_page(viewport={'width': width, 'height': 900})
                page.route('**/svc/**', lambda route: route.fulfill(body=xml, content_type='application/xml') if route.request.url.endswith('/bpmn') else route.fulfill(json={}))
                page.goto(served.url + '/index.html')
                page.wait_for_function("() => typeof hydFlow !== 'undefined' && typeof UI !== 'undefined'")
                page.evaluate("""view => { const host = document.createElement('div'); host.id = 'doneFlow'; host.style.width = innerWidth === 1280 ? '620px' : '780px'; document.querySelector('main .view.active').prepend(host); hydFlow.mount(host, view, { autoHeight: true }); }""", view)
                page.wait_for_function("() => { const h = document.querySelector('#doneFlow'); return h._flow && h._flow.D && h._flow.D.viewer.get('canvas').zoom() > 0; }", timeout=20000)
                page.wait_for_timeout(300)
                assert page.evaluate(inside, ['#doneFlow .bpmn', ['E', 'E_label']]) == {'E': True, 'E_label': True}, width
                page.locator('#doneFlow [data-flow-all]').click()
                page.wait_for_function("() => { const w = document.querySelector('dialog.flow-dialog [data-flow-wait]'); return !w && document.querySelector('dialog.flow-dialog .djs-shape'); }", timeout=20000)
                page.wait_for_timeout(300)
                whole = page.evaluate(inside, ['dialog.flow-dialog .bpmn', [x[1] for x in n]])
                assert all(whole.values()), (width, whole)
                px = page.evaluate("() => Math.min(...[...document.querySelectorAll('dialog.flow-dialog .djs-shape:not(.is-lane) .djs-visual > rect ~ .djs-label')].map(t => t.getBoundingClientRect().height / t.querySelectorAll('tspan').length))")
                assert px >= 9, (width, px)                                    # 전체를 맞춰도 상자의 글자는 줄어든 만큼 키워 그린다
                page.evaluate("() => UI.toast('판 안에서 난 일', { tone: 'ok', timeout: 0 })")
                page.wait_for_timeout(500)
                seen = "() => { const t = document.querySelector('.toast'), r = t.getBoundingClientRect(), at = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return t.contains(at); }"
                assert page.evaluate(seen), '알림이 열린 대화상자 밑에 깔렸다'
                page.locator('dialog.flow-dialog [data-fd-close]').click()
                page.wait_for_function("() => !document.querySelector('dialog.flow-dialog')")
                page.wait_for_timeout(500)
                assert page.evaluate("() => document.querySelector('#toaster').parentElement === document.body") and page.evaluate(seen)      # 닫힌 뒤에도 남은 시간만큼 보이고, 다음 알림은 제자리에 뜬다
                page.close()
            b.close()
    finally:
        served.close()
