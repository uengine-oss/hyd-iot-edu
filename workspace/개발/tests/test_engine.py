"""처리 건 엔진의 순수 규칙(procsvc/engine.py) — DB 없이 정의 · 행으로 판정한다."""
import json
from datetime import datetime, timedelta, timezone

import pytest

from procsvc import approval_part, effect_parts, engine

T0 = datetime(2026, 10, 30, 9, 0, tzinfo=timezone.utc)


def _defn(activities, sequences, gateways=(), events=None, roles=(('담당', 'user:me'),), data=()):
    events = events or [{'id': 'start', 'type': 'startEvent'}, {'id': 'end', 'type': 'endEvent', 'name': '끝'}]
    return engine.Definition.from_dict({
        'processDefinitionId': 'probe', 'processDefinitionName': 'probe', 'version': '1',
        'activities': activities, 'events': events, 'gateways': list(gateways), 'data': list(data),
        'roles': [{'name': n, 'endpoint': e} for n, e in roles],
        'sequences': [{'id': f's{i}', **s} for i, s in enumerate(sequences)]})


def _human(aid, **extra):
    return dict(id=aid, name=aid, type='userTask', role='담당', tool='formHandler:f', **extra)


def _agent(aid, **extra):
    return dict(id=aid, name=aid, type='userTask', role='담당', agentMode='COMPLETE', orchestration='cliagents', tool='formHandler:f', **extra)


def _service(aid, tool):
    return dict(id=aid, name=aid, type='serviceTask', tool=tool)


def _run(defn, values=None):
    inst = engine.new_instance(defn, values or {}, now=T0)
    adv = engine.start(defn, inst, now=T0)
    return inst, {w['activity_id']: w for w in adv.created}


@pytest.fixture
def compression():
    """수업용 대기 압축 60 — 테스트가 끝나면 앞 값으로 되돌린다(G5b-11: 전에는 전역에 남겨 뒤 테스트가 그 값으로 돌았다)."""
    before = engine.wait_compression()
    engine.configure_wait_compression(60)
    yield 60
    engine.configure_wait_compression(before)


# ---------------------------------------------------------------- 시간 규칙: 경계 타이머 = 그 타이머가 감싼 일의 시계
@pytest.mark.parametrize('activity, scale, expected_s', [
    (_human('approve'), 20, 600),                                         # 사람 단계 — 벽시계(#2)
    (_human('approve'), 1, 600),
    (_agent('think'), 20, 600),                                           # 에이전트 단계 — 벽시계(P1-12: 전에는 배속을 곱해 30초)
    (_service('cmd', 'incident:command'), 20, 600),                       # 명령 ACK — 벽시계(ACK 30초 자체가 벽시계)
    (_service('mail', 'mcp:call'), 20, 600),                              # IT 시스템 단계 — 벽시계
    (_service('reobs', 'incident:reobserve'), 20, 30),                    # 재관측 — 배속(가상 설비 시간)
    (_service('test', 'plant:test-run'), 20, 30),                         # 시운전 — 배속
    (_service('wait', 'process:wait'), 20, 600 / (20 * 60)),              # 기다리는 부품 — 배속 × 수업 압축
    (_service('gr', 'enterprise:GR_CONFIRM'), 20, 600 / (20 * 60)),
    (_service('fix', 'plant:restore'), 20, 600 / (20 * 60)),
    (_service('wait', 'process:wait'), 0.5, 600 / 60),                   # 배속이 1보다 작아도 압축은 배속 1 기준
])
def test_경계_타이머의_마감은_그_타이머가_감싼_일의_시계로_잰다(compression, activity, scale, expected_s):
    event = {'id': 'late', 'type': 'boundaryEvent', 'eventDefinition': 'timer', 'timer': 'PT10M'}
    defn = _defn([activity], [], events=[{'id': 'start', 'type': 'startEvent'}, {'id': 'end', 'type': 'endEvent'}, event])
    plant = {'proc_inst_id': 'p', 'tenant_id': 'hyd', 'variables_data': [{'key': 'asset', 'value': 'HYD-01'}]}
    row = engine.new_event_workitem(defn, plant, event, T0, engine.timer_scale(activity, scale, plant=engine.plant_case(plant)))
    due = datetime.fromisoformat(row['due_date'].replace('Z', '+00:00'))
    assert due - T0 == timedelta(seconds=expected_s)
    # S-A: 가상 설비 밖(학생 현장)의 설비를 다루는 처리 건 · 설비 없는 처리 건은 어느 단계든 벽시계(PT10M = 600초)
    for values in ([{'key': 'asset', 'value': 'APU-01'}], []):
        site = dict(plant, variables_data=values)
        row = engine.new_event_workitem(defn, site, event, T0, engine.timer_scale(activity, scale, plant=engine.plant_case(site)))
        assert datetime.fromisoformat(row['due_date'].replace('Z', '+00:00')) - T0 == timedelta(seconds=600)


@pytest.mark.parametrize('factor', [0.5, 0, -1, float('nan'), float('inf')])
def test_수업_대기_압축은_1_이상의_유한한_수만_받는다(compression, factor):
    with pytest.raises(ValueError, match='1 이상의 유한한 수'):
        engine.configure_wait_compression(factor)
    assert engine.wait_compression() == compression


# ---------------------------------------------------------------- #15 · P1-07 닫힌 가지로 병렬 합류가 막히면 처리 건을 닫는다 — 끝 이름은 까닭대로
CLOSED = dict(status='CANCELLED', draft_status='CANCELLED', log=engine.CLOSED_MARK + 'user:me] 시험; ')          # 사람이 [닫기]로 닫은 행(instances.close_agent_task)


def _parallel():
    return _defn([_agent('x'), _agent('y'), _agent('z'), _human('after')],
                 [dict(source='start', target='split'), dict(source='split', target='x'), dict(source='split', target='y'),
                  dict(source='split', target='z'), dict(source='x', target='join'), dict(source='y', target='join'),
                  dict(source='z', target='join'), dict(source='join', target='after'), dict(source='after', target='end')],
                 gateways=[{'id': 'split', 'type': 'parallelGateway'}, {'id': 'join', 'type': 'parallelGateway'}])


def _finish(defn, inst, rows, aid):
    engine.submit(defn, inst, rows[aid], {}, now=T0)
    return engine.process_submitted(defn, inst, rows[aid], list(rows.values()), now=T0)


@pytest.mark.parametrize('closed, end', [
    (CLOSED, engine.HUMAN_CLOSE_END_EVENT),                                                   # 사람이 [닫기]
    (dict(status='CANCELLED', draft_status=None), engine.JOIN_UNREACHABLE_END_EVENT),        # 사람이 닫지 않았는데 취소된 가지
    (dict(status='CANCELLED', draft_status='CANCELLED', log='[Cancel requested by user:me] 잘못 눌렀음; cancelled: late completed first; '), engine.JOIN_UNREACHABLE_END_EVENT),      # 실행만 취소했는데 시계가 끊은 가지
])
def test_닫힌_가지가_병렬_합류로_들어가면_남은_가지가_끝날_때_까닭대로_기술_끝으로_닫는다(closed, end):
    """#15: 전에는 남은 가지가 합류에 닿아도 합류가 영영 열리지 않아 처리 건이 RUNNING 인데 열린 일 0으로 남았다.
    P1-07: 사람이 닫지 않았는데도 「사람이 닫음」으로 끝났다."""
    defn = _parallel()
    inst, rows = _run(defn)
    rows['x'].update(**closed)
    _finish(defn, inst, rows, 'y')
    adv = _finish(defn, inst, rows, 'z')
    assert adv.ended == end and inst['status'] == 'COMPLETED' and inst['end_event'] == end
    assert rows['after']['status'] == 'CANCELLED', '닿지 않은 다음 단계는 취소로 정리한다'
    # E3: 학생이 읽는 작업 행 기록은 끝 id 가 아니라 끝 이름(end_label 과 같은 정본)으로 까닭을 적는다
    label = engine.TECHNICAL_ENDS[end]
    assert f'취소: 처리 건이 끝남 — {label}' in rows['after']['log'] and end not in rows['after']['log']


def test_가지가_모두_끝나면_병렬_합류가_열린다():
    defn = _parallel()
    inst, rows = _run(defn)
    for aid in ('x', 'y', 'z'):
        adv = _finish(defn, inst, rows, aid)
    assert adv.ended is None and rows['after']['status'] == 'IN_PROGRESS' and inst['status'] == 'RUNNING'


def test_다른_가지가_아직_진행_중이면_닫은_가지가_있어도_기다린다():
    defn = _parallel()
    inst, rows = _run(defn)
    rows['x'].update(CLOSED)
    adv = _finish(defn, inst, rows, 'y')                         # z 는 아직 진행 중
    assert adv.ended is None and inst['status'] == 'RUNNING' and rows['z']['status'] == 'IN_PROGRESS'


# ---------------------------------------------------------------- A-11 깨진 흐름 선 속성은 조용히 빈 값이 되지 않는다
@pytest.mark.parametrize('properties, result', [
    (None, {}), ({'default': True}, {'default': True}), (json.dumps({'priority': 2}), {'priority': 2}),
    ('{"default": tr', ValueError), ('[1, 2]', ValueError), (7, ValueError),
])
def test_흐름_선_properties는_객체만_받고_깨진_값은_선_id를_붙여_실패한다(properties, result):
    seq = {'id': 'flow-9', 'source': 'a', 'target': 'b', 'properties': properties}
    if result is ValueError:
        with pytest.raises(ValueError, match='flow-9'):
            engine.sequence_properties(seq)
    else:
        assert engine.sequence_properties(seq) == result


# ---------------------------------------------------------------- 조건 둘이 함께 맞을 때 · 비켜 간 합류(2026-12-30)
@pytest.mark.parametrize('ids', [('Flow_0aa', 'Flow_1bb'), ('Flow_1bb', 'Flow_0aa'), (None, None)])
def test_맞는_조건이_여럿이면_화살표의_id가_아니라_정의에_적힌_차례로_간다(ids):
    """전에는 id 글자 순이었다 — bpmn.io 가 그릴 때마다 id 를 새로 지어, 같은 그림이 그릴 때마다 다른 사람의 승인으로 갔다."""
    first, second = (dict(source='g', target=t, condition=c, **({'id': i} if i else {})) for i, t, c in zip(ids, ('lead', 'boss'), ('won > 100', 'won > 1000')))
    defn = _defn([_human('ask', outputData=['won']), _human('lead'), _human('boss'), _human('go')],
                 [dict(source='start', target='ask'), dict(source='ask', target='g'), first, second, dict(source='g', target='go'), *(dict(source=x, target='end') for x in ('lead', 'boss', 'go'))],
                 gateways=[{'id': 'g', 'type': 'exclusiveGateway'}])
    assert engine._allowed_targets(defn, 'g', {'won': 5000}) == ['lead']
    second['properties'] = {'priority': -1}                                  # 정의가 앞섬을 적었으면 그것이 먼저다
    assert engine._allowed_targets(engine.Definition.from_dict(dict(defn.raw, sequences=[*defn.raw['sequences'][:2], first, second, *defn.raw['sequences'][4:]])), 'g', {'won': 5000}) == ['boss']


@pytest.mark.parametrize('a, b, both', [
    ('won > 100', 'won > 1000', {'won': 1001}), ('won > 100', 'won <= 100', None), ('won > 1', 'won < 2', {'won': 1.5}), ("x == '가'", "x == '나'", None),
    ("x in ('가', '나')", "x != '가'", {'x': '나'}), ('done == True', 'done == False', None), ('done == True', 'won > 3', {'done': True, 'won': 4}),
    ('won > 3 and won < 5', 'won == 5', None), ('not won > 3', 'won == 3', {'won': 3}), ("won > 3", "won == '많음'", None), ('a > b', 'a < b', None), ('a > b', 'a > 3', {'a': 4, 'b': 2}),
])
def test_조건_둘이_함께_맞는_값을_찾는다(a, b, both):
    assert engine.both_true(a, b) == both
    if both:
        assert engine.eval_condition(a, both) and engine.eval_condition(b, both)


def _around():
    """x 와 y 를 나란히 하고 둘 다 끝나면 after. x 의 끊는 시계가 울리면 told 로 끝난다 — 등록 검사가 거절하는 모양이지만, 그 전에 등록된 판본이 남아 있을 수 있다."""
    late = {'id': 'late', 'type': 'boundaryEvent', 'eventDefinition': 'timer', 'timer': 'PT10M', 'attachedTo': 'x', 'cancelActivity': True}
    return _defn([_human('x'), _human('y'), _human('n'), _human('after')],
                 [dict(source='start', target='split'), dict(source='split', target='x'), dict(source='split', target='y'), dict(source='x', target='join'), dict(source='y', target='join'),
                  dict(source='join', target='after'), dict(source='after', target='end'), dict(source='late', target='n'), dict(source='n', target='told')],
                 gateways=[{'id': 'split', 'type': 'parallelGateway'}, {'id': 'join', 'type': 'parallelGateway'}],
                 events=[{'id': 'start', 'type': 'startEvent'}, {'id': 'end', 'type': 'endEvent'}, {'id': 'told', 'type': 'endEvent'}, late])


@pytest.mark.parametrize('order', [('y', 'n'), ('n', 'y')], ids=['합류에 먼저 닿음', '시계 길이 먼저 끝남'])
def test_끊는_시계로_합류를_비켜_간_옛_판본은_하지_않은_일을_두고_완료라고_하지_않는다(order):
    defn = _around()
    inst, rows = _run(defn)
    rows.update({w['activity_id']: w for w in engine.fire_event(defn, inst, rows['late'], list(rows.values()), now=T0).created})
    for aid in order:
        adv = _finish(defn, inst, rows, aid)
    assert adv.ended == engine.JOIN_UNREACHABLE_END_EVENT and rows['after']['status'] == 'CANCELLED', (adv.ended, inst['end_event'])


def test_고르지_않은_갈래_안의_합류는_끝난_곳을_바꾸지_않는다():
    """합류를 비켜 갔다고 보는 것은 기다리는 길이 하나라도 온 합류뿐이다 — 고르지 않은 갈래의 합류는 두 길이 모두 취소로 남는다."""
    defn = _defn([_human('ask', outputData=['won']), _human('x'), _human('y'), _human('z')],
                 [dict(source='start', target='ask'), dict(source='ask', target='g'), dict(source='g', target='split', condition='won > 3'), dict(source='g', target='z'), dict(source='split', target='x'), dict(source='split', target='y'),
                  dict(source='x', target='join'), dict(source='y', target='join'), dict(source='join', target='end'), dict(source='z', target='other')],
                 gateways=[{'id': 'g', 'type': 'exclusiveGateway'}, {'id': 'split', 'type': 'parallelGateway'}, {'id': 'join', 'type': 'parallelGateway'}],
                 events=[{'id': 'start', 'type': 'startEvent'}, {'id': 'end', 'type': 'endEvent'}, {'id': 'other', 'type': 'endEvent'}])
    inst, rows = _run(defn)
    engine.submit(defn, inst, rows['ask'], {'won': 1}, now=T0)
    engine.process_submitted(defn, inst, rows['ask'], list(rows.values()), now=T0)
    assert _finish(defn, inst, rows, 'z').ended == 'other'


# ---------------------------------------------------------------- P1-03 분기 조건과 값의 자료형
def _gauge():
    return _defn([_human('read', outputData=['reading']), _human('high'), _human('low')],
                 [dict(source='start', target='read'), dict(source='read', target='g'),
                  dict(id='hot', source='g', target='high', condition='reading > 70'), dict(id='else', source='g', target='low'),
                  dict(source='high', target='end'), dict(source='low', target='end')],
                 gateways=[{'id': 'g', 'type': 'exclusiveGateway'}], data=[{'name': 'reading', 'type': 'Number'}])


@pytest.mark.parametrize('reading, reached', [(75, 'high'), (70, 'low'), (None, None), ('75', TypeError)])
def test_분기_조건은_값의_자료형이_맞으면_가지를_고르고_다르면_흐름_선_id를_붙여_실패한다(reading, reached):
    """P1-03: 전에는 글 값 '75' > 70 이 TypeError 로 사람 제출을 500 으로 만들고 값이 사라졌다.
    새10: 조건이 읽는 값이 없으면(앞 단계가 내지 않음) 「그 밖의 경우」로 보내지 않고 그 값 이름과 함께 멈춘다 — 전에는 없는 값이 「아님」이 되어
    「낮음」 가지로 갔다(예: 에이전트가 위험도를 빠뜨리면 결과 보고 「정상」)."""
    defn = _gauge()
    inst, rows = _run(defn)
    engine.submit(defn, inst, rows['read'], {'reading': reading}, now=T0)
    if reached is TypeError:
        with pytest.raises(engine.ConditionTypeError, match="흐름 선 hot.*'75'"):
            engine.process_submitted(defn, inst, rows['read'], list(rows.values()), now=T0)
        return
    adv = engine.process_submitted(defn, inst, rows['read'], list(rows.values()), now=T0)
    assert [w['activity_id'] for w in adv.reached] == ([reached] if reached else [])
    if reached is None:
        assert adv.pending and rows['read']['status'] == 'PENDING' and '쓰는 값(reading)을 앞 단계가 내지 않아 어느 길로 갈지 정하지 못했습니다' in rows['read']['log'], rows['read']['log']


def _approve_then_risk(otherwise=True):
    """에이전트(선택 칸 risk) → 승인 → 승인? → 위험?: 승인이면 위험 분기로 가고, 위험 분기는 risk == 'high' 면 긴급 보고, 그 밖이면 일반 보고
    (otherwise=False 면 「그 밖의 경우」 선 대신 risk == 'low' 조건 선)."""
    tail = (dict(id='else', source='g_risk', target='normal') if otherwise
            else dict(id='cold', source='g_risk', target='normal', condition="risk == 'low'"))
    return _defn([_agent('assess', outputData=['risk']), _human('approve', outputData=['approval']),
                  _human('urgent'), _human('normal'), _human('rejected')],
                 [dict(source='start', target='assess'), dict(source='assess', target='approve'), dict(source='approve', target='g_ok'),
                  dict(id='ok', source='g_ok', target='g_risk', condition="approval == '승인'"), dict(id='no', source='g_ok', target='rejected'),
                  dict(id='hot', source='g_risk', target='urgent', condition="risk == 'high'"), tail,
                  dict(source='urgent', target='end'), dict(source='normal', target='end'), dict(source='rejected', target='end')],
                 gateways=[{'id': 'g_ok', 'type': 'exclusiveGateway', 'name': '승인?'},
                           {'id': 'g_risk', 'type': 'exclusiveGateway', 'name': '위험?'}],
                 data=[{'name': 'risk', 'type': 'Text'}, {'name': 'approval', 'type': 'Text'}])


@pytest.mark.parametrize('risk, approval, otherwise, reached, says', [
    (None, '승인', True, None, '갈림 「위험?」에 쓰는 값(risk)을 앞 단계가 내지 않아'),
    (None, '반려', True, 'rejected', None),            # 반려 길은 위험 분기를 지나지 않는다 — 그 값이 없어도 멈추지 않는다
    ('high', '승인', True, 'urgent', None),
    ('low', '승인', True, 'normal', None),
    ('mid', '승인', False, None, '갈림 「위험?」에서 나가는 선의 조건이 하나도 맞지 않아 다음으로 가지 못했습니다'),
], ids=['승인 뒤 분기의 값이 없음', '반려 길', '위험 높음', '그 밖의 경우', '뒤 분기에 나갈 선이 없음'])
def test_없는_값으로는_이어진_분기_어디에서도_판정하지_않고_나갈_선이_없는_뒤_분기에서도_멈춘다(risk, approval, otherwise, reached, says):
    """검토 가-3: 「없는 값으로 분기하지 않는다」가 단계 바로 뒤 분기 하나만 보았다 — 에이전트가 선택 칸 risk 를 비우고 사람이 승인하면, 승인 분기
    뒤의 위험 분기는 없는 값을 「아님」으로 쳐 「그 밖의 경우」(일반 보고)로 갔다(값이 빠진 호출이 기본값으로 도는 해피패스). 나갈 선이 없는 뒤
    분기는 아무 단계에도 닿지 않은 채 승인 단계를 끝냈다. 판정은 흐름이 실제로 갈 길을 따라 이어진 분기마다 한다 — 가지 않는 길(반려)의 값은
    묻지 않는다."""
    defn = _approve_then_risk(otherwise)
    inst, rows = _run(defn)
    engine.submit(defn, inst, rows['assess'], {} if risk is None else {'risk': risk}, now=T0)     # 선택 칸 risk 를 비운 에이전트 결과
    assert not engine.process_submitted(defn, inst, rows['assess'], list(rows.values()), now=T0).pending
    engine.submit(defn, inst, rows['approve'], {'approval': approval}, now=T0)
    adv = engine.process_submitted(defn, inst, rows['approve'], list(rows.values()), now=T0)
    assert [w['activity_id'] for w in adv.reached if w['activity_id'] in defn.activities] == ([reached] if reached else [])
    if says:
        assert adv.pending and rows['approve']['status'] == 'PENDING' and says in rows['approve']['log'], rows['approve']['log']
        assert inst['status'] == 'RUNNING' and rows['normal']['status'] == 'TODO'
    else:
        assert not adv.pending and rows['approve']['status'] == 'DONE'
        assert rows['approve']['gateway_decisions']['g_ok']['selected'] == (['ok'] if approval == '승인' else [])
        if approval == '승인':
            assert rows['approve']['gateway_decisions']['g_risk']['selected'] == (['hot'] if risk == 'high' else []), rows['approve']['gateway_decisions']


@pytest.mark.parametrize('condition, words', [
    ("len(reading) > 1", '함수 호출'), ("reading.value > 1", '점'), ("reading[0] > 1", '대괄호'), ("reading + 1 > 2", '계산'),
    ("reading >", '읽을 수 없습니다'),
])
def test_분기_조건은_값_비교만_받고_거절_까닭을_쉬운_말로_말한다(condition, words):
    with pytest.raises(ValueError, match=words):
        engine.compile_condition(condition)


@pytest.mark.parametrize('expr, values, result', [
    ("x > 3", {}, False), ("x > 3", {'x': 4}, True), ("x in ['a', 'b']", {'x': 'a'}, True), ("x not in ['a']", {'x': 'b'}, True),
    ("x == 1 and not y", {'x': 1, 'y': False}, True), ("x is None", {}, True),
])
def test_분기_조건_판정_표(expr, values, result):
    assert engine.eval_condition(expr, values) is result


@pytest.mark.parametrize('text, seconds', [('PT10M', 600), ('P1DT2H', 93600), ('PT1S', 1), ('PT', 0)])
def test_ISO_시간_길이를_초로_읽는다(text, seconds):
    assert engine.iso_duration_seconds(text) == seconds


@pytest.mark.parametrize('text', ['P1W', 'PT1.5S', '10M', ''])
def test_읽을_수_없는_ISO_시간_길이는_예를_들어_거절한다(text):
    with pytest.raises(ValueError, match='PT10M'):
        engine.iso_duration_seconds(text)


# ---------------------------------------------------------------- 실행하는 활동 종류
@pytest.mark.parametrize('kind', ['businessRuleTask', 'scriptTask', 'sendTask', 'receiveTask', 'subProcess'])
def test_실행하지_않는_활동_종류의_정의는_읽지_않는다(kind):
    """P1-20 · P1-21: A116 전 모양(businessRuleTask)과 실행 갈래가 없는 종류를 받던 호환 갈래를 지웠다."""
    with pytest.raises(ValueError, match='userTask'):
        _defn([dict(_human('a'), type=kind)], [dict(source='start', target='a'), dict(source='a', target='end')])


def test_끝난_단계를_다시_제출하면_단계_이름으로_거절한다():
    defn = _defn([_human('a')], [dict(source='start', target='a'), dict(source='a', target='end')])
    inst, rows = _run(defn)
    _finish(defn, inst, rows, 'a')
    with pytest.raises(ValueError, match="「a」는 이미 끝났습니다"):
        engine.submit(defn, inst, rows['a'], {}, now=T0)


def test_정의에_없는_값을_내면_낼_수_있는_값을_말하며_거절한다():
    defn = _defn([_human('a', outputData=['ok'])], [dict(source='start', target='a'), dict(source='a', target='end')])
    inst, rows = _run(defn)
    with pytest.raises(ValueError, match='ok뿐입니다.*extra'):
        engine.submit(defn, inst, rows['a'], {'extra': 1}, now=T0)


# ---------------------------------------------------------------- P1-32 같은 전이 사슬에서 다시 들어간 단계는 옛 행보다 늦게 시작한다
def test_같은_시각에_다시_들어간_단계의_새_행은_옛_행보다_늦게_시작해_마지막_행이_갈리지_않는다():
    defn = _defn([_human('a', outputData=['again'])],
                 [dict(source='start', target='a'), dict(source='a', target='g'),
                  dict(source='g', target='a', condition='again == True'), dict(source='g', target='end')],
                 gateways=[{'id': 'g', 'type': 'exclusiveGateway'}], data=[{'name': 'again', 'type': 'Boolean'}])
    inst, rows = _run(defn)
    first = rows['a']
    engine.submit(defn, inst, first, {'again': True}, now=T0)
    adv = engine.process_submitted(defn, inst, first, [first], now=T0)        # 같은 시각(T0) 그대로
    fresh = next(w for w in adv.created if w['activity_id'] == 'a')
    assert fresh['status'] == 'IN_PROGRESS'
    assert engine.workitem_order(fresh) > engine.workitem_order(first), (fresh['start_date'], first['start_date'])


# ---------------------------------------------------------------- P1-08 · P1-29 처리 건이 끝난 곳의 이름
def _ended(end_event, **variables):
    defn = _defn([_human('a')], [dict(source='start', target='a'), dict(source='a', target='end')])
    inst, rows = _run(defn, variables)
    engine.finish(defn, inst, list(rows.values()), end_event, T0)
    return defn, inst


def test_업무_끝이면_정의의_끝_이름이고_기술_끝이면_표의_이름이다():
    defn, inst = _ended('end')
    assert engine.end_label(defn, inst) == '끝'
    for end, name in engine.TECHNICAL_ENDS.items():
        defn, inst = _ended(end)
        assert engine.end_label(defn, inst) == name


def test_조치_전_종료는_그_결과를_이름으로_쓴다():
    defn, inst = _ended(engine.BEFORE_ACTION_END_EVENT, result_report={'outcome': '조치 전 해소'})
    assert engine.end_label(defn, inst) == '조치 전 해소'


def test_사람이_닫기_전에_흐름이_업무_끝에_닿았으면_그_끝도_함께_말한다():
    defn = _defn([_human('a')], [dict(source='start', target='a'), dict(source='a', target='end')])
    inst, rows = _run(defn)
    inst['flow_state']['end_arrivals'].append({'event': 'end', 'source': 'a', 'workitem': rows['a']['id'], 'generation': 0})
    engine.finish(defn, inst, list(rows.values()), engine.HUMAN_CLOSE_END_EVENT, T0)
    assert engine.end_label(defn, inst) == '사람이 닫음 (흐름이 닿은 끝: 끝)'


def _side():
    """시작 → a(점선 시계 late → n → told) → b(실선 시계 cut → stopped) → end. 점선 시계의 길에는 단계가 하나 더 있고, 그 단계에도 점선 시계(again → told)가 붙어 있다."""
    clock = lambda i, on, **more: {'id': i, 'type': 'boundaryEvent', 'eventDefinition': 'timer', 'timer': 'PT10M', 'attachedTo': on, **more}
    end = lambda i: {'id': i, 'type': 'endEvent', 'name': i}
    return _defn([_human('a'), _human('b'), _human('n')],
                 [dict(source='start', target='a'), dict(source='a', target='b'), dict(source='b', target='end'), dict(source='late', target='n'), dict(source='n', target='told'),
                  dict(source='again', target='told'), dict(source='cut', target='stopped')],
                 events=[{'id': 'start', 'type': 'startEvent'}, end('end'), end('told'), end('stopped'), clock('late', 'a', cancelActivity=False), clock('again', 'n', cancelActivity=False), clock('cut', 'b')])


def test_곁가지는_점선_시계가_울려야만_갈_수_있는_상자들이고_실선_시계의_길은_본_흐름이다():
    defn = _side()
    assert engine.side_path(defn) == {'late', 'n', 'again', 'told'}
    assert (engine.way_to(defn, 'n'), engine.way_to(defn, 'told'), engine.way_to(defn, 'stopped')) == ({'late', 'start'}, {'n', 'again', 'late', 'start'}, {'cut', 'a', 'start'})


@pytest.mark.parametrize('step, only_tells', [
    (_service('n', 'process:report'), True), (_agent('n'), True), (dict(_service('n', effect_parts.MCP_TOOL), service={'effect': False}), True),      # 알리고 묻고 읽어 보기만 하는 단계
    (_service('n', effect_parts.MCP_TOOL), False), (_service('n', 'incident:command'), False), (_service('n', 'enterprise:WO_CREATE'), False), (_service('n', effect_parts.PR_TOOL), False),
    (dict(_human('n'), tool=approval_part.TOOL), False), (dict(_human('n'), tool=approval_part.CARD_TOOL), False)])
def test_승인하거나_실행하는_단계가_든_길은_점선_시계의_길이라도_곁가지가_아니다(step, only_tells):
    """「늦으면 팀장이 대신 승인」처럼 그 일을 함께 하는 길이다 — 그 길의 끝과 결과도 처리 건의 끝과 결과다."""
    base = _side()
    raw = dict(base.raw, activities=[step if x['id'] == 'n' else x for x in base.raw['activities']])
    assert engine.side_path(engine.Definition.from_dict(raw)) == ({'late', 'n', 'again', 'told'} if only_tells else {'again'})


@pytest.mark.parametrize('arrivals, end', [(['a:x', 'n:told', 'b:end'], 'end'), (['b:end', 'n:told'], 'end'), (['b:end', 'again:told'], 'end'), (['n:told', 'cut:stopped'], 'stopped'), (['n:told'], 'told'), ([], None)])
def test_처리_건이_끝난_곳은_본_흐름이_마지막에_닿은_끝이다(arrivals, end):
    defn = _side()
    inst, rows = _run(defn)
    inst['flow_state']['end_arrivals'] = [{'event': e, 'source': s, 'workitem': None, 'generation': 0} for s, e in (x.split(':') for x in arrivals)]
    assert engine.where_ended(defn, inst, list(rows.values())) == end


def test_사람이_닫은_단계는_본_흐름의_것만_먼저_닫은_것부터():
    defn = _side()
    inst, rows = _run(defn)
    for aid, when in (('b', '2026-10-30T09:20:00.000Z'), ('n', '2026-10-30T09:30:00.000Z'), ('a', '2026-10-30T09:40:00.000Z')):
        rows[aid] = dict(engine.new_workitem(defn, inst, defn.activities[aid], T0), **CLOSED, end_date=when)
    assert [w['activity_id'] for w in engine.closed_by_person(defn, list(rows.values()), engine.side_path(defn))] == ['b', 'a']


@pytest.mark.parametrize('closed_at', ['09:10', '09:30'], ids=['먼저 닫음', '나중에 닫음'])
def test_나란한_길_하나를_닫은_건은_언제_닫았든_사람이_닫은_건이다(closed_at):
    """멈춘 단계는 바로 보이니 먼저 닫는 것이 자연스러운데, 그러면 다른 길이 끝까지 간 것만 남아 닫은 일이 사라졌다."""
    late = {'id': 'late', 'type': 'boundaryEvent', 'eventDefinition': 'timer', 'timer': 'PT10M', 'attachedTo': 'x', 'cancelActivity': False}
    defn = _defn([_human('x'), _human('y'), _human('n')], [dict(source='start', target='split'), dict(source='split', target='x'), dict(source='split', target='y'), dict(source='x', target='other'), dict(source='y', target='end'),
                                                           dict(source='late', target='n'), dict(source='n', target='told')],
                 gateways=[{'id': 'split', 'type': 'parallelGateway'}], events=[{'id': 'start', 'type': 'startEvent'}, *({'id': e, 'type': 'endEvent'} for e in ('end', 'other', 'told')), late])
    inst, rows = _run(defn)
    rows['x'].update(CLOSED, end_date=f'2026-10-30T{closed_at}:00.000Z')
    rows['y'].update(status='DONE', end_date='2026-10-30T09:20:00.000Z')
    inst['flow_state']['end_arrivals'] = [{'event': 'end', 'source': 'y', 'workitem': rows['y']['id'], 'generation': 0}, {'event': 'told', 'source': 'n', 'workitem': None, 'generation': 0}]
    assert engine.where_ended(defn, inst, list(rows.values())) == engine.HUMAN_CLOSE_END_EVENT
    engine.finish(defn, inst, list(rows.values()), engine.HUMAN_CLOSE_END_EVENT, T0)
    assert engine.end_label(defn, inst) == '사람이 닫음 (흐름이 닿은 끝: end)'


def test_실행만_취소한_단계가_끊긴_건은_사람이_닫은_건이_아니다():
    """[실행 취소]를 누르고 둔 AI 진단을 실선 시계가 끊거나, 그 사이 사건이 끝나 책임자 확인으로 넘어갔다. 그 뒤 사람이 끝까지 처리했으면 그 끝에서 끝난 것이다."""
    defn = _defn([_agent('x'), _human('hand')], [dict(source='start', target='x'), dict(source='x', target='end'), dict(source='hand', target='by-hand'), dict(source='cut', target='hand')],
                 events=[{'id': 'start', 'type': 'startEvent'}, {'id': 'end', 'type': 'endEvent'}, {'id': 'by-hand', 'type': 'endEvent'},
                         {'id': 'cut', 'type': 'boundaryEvent', 'eventDefinition': 'timer', 'timer': 'PT20M', 'attachedTo': 'x'}])
    for how in ('시계가 끊음', '조치 전에 넘김'):
        inst, rows = _run(defn)
        rows['x'].update(draft_status='CANCELLED', log='[Cancel requested by user:me] 잘못 눌렀음; ')
        adv = engine.fire_event(defn, inst, rows['cut'], list(rows.values()), now=T0) if how == '시계가 끊음' else engine.abort_to(defn, inst, list(rows.values()), 'hand', '사건이 끝남', now=T0)
        rows.update({w['activity_id']: w for w in [*adv.created, *adv.updated]})
        assert (rows['x']['status'], rows['x']['draft_status'], rows['hand']['status']) == ('CANCELLED', 'CANCELLED', 'IN_PROGRESS')
        assert _finish(defn, inst, rows, 'hand').ended == 'by-hand', how


@pytest.mark.parametrize('left', [True, False], ids=['결과가 있으면 고리 밖의 것으로', '지운 결과는 되살리지 않는다'])
def test_되돌아오면_고리_밖에서_난_마지막_결과로_돌아간다(left):
    """시작 → p(보고) → w → b(보고) → g → (다시) w · 끝. 경보로 연 건이 다시 판단하면 앞 결과를 일부러 지운다(instances.ROUND_VALUES) — 그 뒤에는 고리 밖의 것도 되살리지 않는다."""
    defn = _defn([_human('p'), _human('w', outputData=['ok']), _human('b')], [dict(source='start', target='p'), dict(source='p', target='w'), dict(source='w', target='b'), dict(source='b', target='g'),
                 dict(source='g', target='w', condition="ok == 'n'"), dict(source='g', target='end', properties={'default': True})], gateways=[{'id': 'g', 'type': 'exclusiveGateway'}], data=[{'name': 'ok', 'type': 'Text'}])
    inst, rows = _run(defn, {'ok': 'n'})
    said = lambda outcome: {'result_report': {'outcome': outcome, 'level': 'ok' if outcome == '정상' else 'rejected'}}
    for aid, outcome in (('p', '정상'), ('w', None), ('b', '반려')):
        rows[aid]['output'] = said(outcome) if outcome else {}
        rows[aid].update(status='SUBMITTED', start_date=rows[aid]['start_date'])
        if outcome and left:
            engine.set_variables(defn, inst, said(outcome), source={'kind': 'workitem', 'id': rows[aid]['id'], 'activity': aid})
        engine.process_submitted(defn, inst, rows[aid], list(rows.values()), now=T0)
    assert engine.variables(inst).get('result_report', {}).get('outcome') == ('정상' if left else None) and inst['current_activity_ids'] == ['w']


def test_거쳐야만_갈_수_있는_단계를_안다():
    """시작 → w → p → v → (다시) w · (됐음) end. p 의 결과가 난 뒤 w 로 다시 오면 되돌아온 것이고, v 로 가면 앞으로 간 것이다(v 가 앞 바퀴에 끝난 단계여도)."""
    defn = _defn([_human('w'), _human('p'), _human('v')], [dict(source='start', target='w'), dict(source='w', target='p'), dict(source='p', target='v'), dict(source='v', target='g'), dict(source='g', target='w'),
                                                           dict(source='g', target='end')], gateways=[{'id': 'g', 'type': 'exclusiveGateway'}])
    assert [engine.only_through(defn, gate, node) for gate, node in (('w', 'v'), ('w', 'p'), ('w', 'w'), ('v', 'p'), ('v', 'w'), ('p', 'v'))] == [True, True, True, False, False, True]


def test_곁가지의_끝은_사람이_닫은_처리_건의_이름에_적지_않는다():
    """「사람이 닫음 (흐름이 닿은 끝: 알림 보냄)」이라고 하면 본 흐름이 거기까지 간 것처럼 읽힌다."""
    defn = _side()
    inst, rows = _run(defn)
    rows['a'].update(CLOSED)
    inst['flow_state']['end_arrivals'] = [{'event': 'told', 'source': 'n', 'workitem': None, 'generation': 0}]
    assert engine.where_ended(defn, inst, list(rows.values())) == engine.HUMAN_CLOSE_END_EVENT
    engine.finish(defn, inst, list(rows.values()), engine.HUMAN_CLOSE_END_EVENT, T0)
    assert engine.end_label(defn, inst) == '사람이 닫음'


def test_본_흐름이_합류에서_막힌_뒤_곁가지가_끝나도_합류할_수_없어_닫은_것이다():
    """막힌 합류에 닿은 때에는 알림이 남아 끝나지 않고, 알림이 끝나는 때에는 합류에 닿지 않는다 — 전에는 그래서 「알림 보냄」에서 끝났다."""
    late = {'id': 'late', 'type': 'boundaryEvent', 'eventDefinition': 'timer', 'timer': 'PT10M', 'attachedTo': 'y', 'cancelActivity': False}
    base = _parallel()
    defn = _defn([*base.activities.values(), _human('n')], [{k: s[k] for k in ('source', 'target')} for s in base.sequences] + [dict(source='late', target='n'), dict(source='n', target='told')],
                 gateways=list(base.gateways.values()), events=[*base.events.values(), {'id': 'told', 'type': 'endEvent'}, late])
    inst, rows = _run(defn)
    rows['x'].update(status='CANCELLED', draft_status=None)
    rows.update({w['activity_id']: w for w in engine.fire_event(defn, inst, rows['late'], list(rows.values()), now=T0).created})
    for aid in ('y', 'z'):
        assert _finish(defn, inst, rows, aid).ended is None
    assert _finish(defn, inst, rows, 'n').ended == engine.JOIN_UNREACHABLE_END_EVENT


def test_정의에도_기술_끝_표에도_없는_끝은_좌표를_붙여_실패한다():
    defn, inst = _ended('end')
    inst['end_event'] = 'nowhere'
    with pytest.raises(ValueError, match="'nowhere'.*probe@1"):
        engine.end_label(defn, inst)
    with pytest.raises(ValueError, match='nowhere'):
        engine.finish(defn, inst, [], 'nowhere', T0)


def test_처리_건을_끝내면_닿지_않은_단계와_열린_시한_행을_취소한다():
    timer = {'id': 'late', 'type': 'boundaryEvent', 'eventDefinition': 'timer', 'timer': 'PT10M', 'attachedTo': 'a'}
    defn = _defn([_human('a', attachedEvents=['late']), _human('b')],
                 [dict(source='start', target='a'), dict(source='a', target='b'), dict(source='b', target='end'),
                  dict(source='late', target='end')],
                 events=[{'id': 'start', 'type': 'startEvent'}, {'id': 'end', 'type': 'endEvent'}, timer])
    inst = engine.new_instance(defn, {}, now=T0)
    adv = engine.start(defn, inst, now=T0)
    rows = adv.created
    changed = engine.finish(defn, inst, rows, engine.HUMAN_CLOSE_END_EVENT, T0, reason='시험')
    assert {w['activity_id'] for w in changed} == {'b', 'late'} and all(w['status'] == 'CANCELLED' for w in changed)
    assert next(w for w in rows if w['activity_id'] == 'a')['status'] == 'IN_PROGRESS', '살아 있는 단계는 호출자가 다룬다'


# ---------------------------------------------------------------- W1-01 흐름 순서
def test_흐름_순서는_앞_단계가_먼저이고_붙은_이벤트는_그_단계_뒤다():
    timer = {'id': 'late', 'type': 'boundaryEvent', 'eventDefinition': 'timer', 'timer': 'PT10M', 'attachedTo': 'b'}
    defn = _defn([_human('c'), _human('b', attachedEvents=['late']), _human('a')],
                 [dict(source='start', target='a'), dict(source='a', target='b'), dict(source='b', target='c'),
                  dict(source='c', target='end'), dict(source='late', target='end')],
                 events=[{'id': 'start', 'type': 'startEvent'}, {'id': 'end', 'type': 'endEvent'}, timer])
    order = engine.flow_order(defn)
    assert order['a'] < order['b'] < order['late'] and order['b'] < order['c']


# ---------------------------------------------------------------- 승인 뒤 닿을 수 있는 단계(승인 화면 · 결과 보고의 「이 흐름은 이 안의 ○○를 실행하지 않습니다」)
def test_승인_뒤_닿을_수_있는_단계는_아는_값으로_분기를_판정하고_모르는_값의_분기는_두_길_모두다():
    """instances.skipped_actions 가 쓰는 길 찾기: 승인 결과(조치 종류)는 알고, 효과 확인의 회복은 아직 모른다. 아는 값의 분기는 엔진과 같은 판정
    (참인 선, 없으면 기본 선), 모르는 값의 분기는 두 길 모두 갈 수 있다. 승인 단계 자신의 경계 타이머 길은 승인하면 취소되므로 빼고, 지나는 단계의
    타이머 길은 넣는다."""
    defn = _defn(
        [_human('approve'), _service('cmd', 'incident:command'), _service('reobs', 'incident:reobserve'), _service('wo', 'enterprise:WO_CREATE'),
         _service('fail', 'process:report'), _service('buy', 'enterprise:PR_CREATE'), _service('late', 'process:report'),
         _service('other', 'process:report'), _human('chief')],
        [{'source': 'start', 'target': 'approve'}, {'source': 'approve', 'target': 'kind'},
         {'source': 'kind', 'target': 'cmd', 'condition': "chosen_skill_kind == 'control'"},
         {'source': 'kind', 'target': 'buy', 'condition': "chosen_skill_kind == 'purchase'"},
         {'source': 'kind', 'target': 'other', 'properties': {'default': True}},
         {'source': 'cmd', 'target': 'reobs'}, {'source': 'reobs', 'target': 'ok'},
         {'source': 'ok', 'target': 'wo', 'condition': 'recovered == True'}, {'source': 'ok', 'target': 'fail', 'properties': {'default': True}},
         {'source': 'wo', 'target': 'end'}, {'source': 'fail', 'target': 'end'}, {'source': 'buy', 'target': 'end'},
         {'source': 'other', 'target': 'end'}, {'source': 'timeout', 'target': 'chief'}, {'source': 'chief', 'target': 'end'},
         {'source': 'late_t', 'target': 'late'}, {'source': 'late', 'target': 'end'}],
        gateways=[{'id': 'kind', 'type': 'exclusiveGateway'}, {'id': 'ok', 'type': 'exclusiveGateway'}],
        events=[{'id': 'start', 'type': 'startEvent'}, {'id': 'end', 'type': 'endEvent', 'name': '처리 완료'},
                {'id': 'timeout', 'type': 'boundaryEvent', 'eventDefinition': 'timer', 'timer': 'PT10M', 'attachedTo': 'approve'},
                {'id': 'late_t', 'type': 'boundaryEvent', 'eventDefinition': 'timer', 'timer': 'PT1H', 'attachedTo': 'reobs'}],
        data=[{'name': 'chosen_skill_kind', 'type': 'Text'}, {'name': 'recovered', 'type': 'Boolean'}])
    control = engine.reachable_activities(defn, 'approve', {'chosen_skill_kind': 'control'})
    assert sorted(control) == ['cmd', 'fail', 'late', 'reobs', 'wo'], control        # 회복을 모른다 — 두 길 모두 · 효과 확인의 타이머 길
    assert engine.reachable_activities(defn, 'approve', {'chosen_skill_kind': 'purchase'}) == ['buy']
    assert engine.reachable_activities(defn, 'approve', {'chosen_skill_kind': 'other'}) == ['other']
    assert sorted(engine.reachable_activities(defn, 'approve', {'chosen_skill_kind': 'control', 'recovered': True})) == ['cmd', 'late', 'reobs', 'wo']
    assert 'chief' not in control, '승인 단계 자신의 시한 길은 승인하면 취소된다'
