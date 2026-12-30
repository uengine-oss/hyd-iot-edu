"""학생이 bpmn.io 에서 흔히 그릴 그림을 실제 검사(bpmn_import.check)에 넣는다 — 맞는 것은 통과하고, 틀린 것은 학생이 고칠 수 있는 말로 그 자리를 짚는다.

그림은 학생이 받은 파일과 같은 모양이다(student_drawing.make: 풀 · 레인 · 좌표 · 저절로 붙은 id · 시간이 없는 시계). 단계 설정은 화면이 저장하는 모양 그대로.
AI 단계는 수업 단계의 실제 규칙(course_policy.Policy.student_slot)으로 본다.
"""
import copy
import json
import re

import pytest

from conftest import DEFINITIONS, WWW
from hydcommon.words import particle
from memory_flows import seed_users
from procsvc import bpmn_import as B, course_policy as CP
from student_drawing import BUY, COOL1, COOL2, L, MSG, SHIFT, cool_f, cool_n, cool_t, make

A, H, S = ('alert', 'human', 'service')
APPROVED, OTHER = {'var': 'approval', 'op': '==', 'value': '승인'}, {'default': True}
eq = lambda v, x: {'var': v, 'op': '==', 'value': x}
report = lambda outcome, **more: {'part': 'svc:report', 'config': {'outcome': outcome, **more}}
decide = lambda agent='agent:cooling': {'part': 'task:decide', 'agent': agent}
approve = lambda role='운전원': {'part': 'task:select-or-reject', 'role': role}
human = lambda *fields, role='운전원': {'part': 'human', 'role': role, 'fields': list(fields)}
text = lambda key, label=None: {'key': key, 'text': label or key, 'type': 'text'}
pick = lambda key, label, *items: {'key': key, 'text': label, 'type': 'select', 'items': list(items)}
number = lambda key, label: {'key': key, 'text': label, 'type': 'number'}
alert = lambda *patterns: {'kind': 'alert', 'patterns': list(patterns)}
direct = lambda *fields: {'kind': 'human', 'fields': list(fields)}


@pytest.fixture(scope='module')
def cat():
    return B.catalog(json.loads((DEFINITIONS / 'anomaly_response_v22.json').read_text(encoding='utf8')), seed_users())


@pytest.fixture(scope='module')
def run(cat):
    policy = CP.Policy(CP.Phase('course'))

    def run(xml, mapping, did='my_flow', **ctx):
        parsed = B.parse_bpmn(xml)
        merged, _ = B.merge_mapping(parsed, None, cat)          # 가져온 직후의 단계 설정 위에 학생이 고른 것을 얹는다
        for key, value in mapping.items():
            merged[key] = {**merged[key], **value} if isinstance(merged.get(key), dict) and key != 'start' else value
        return B.check(parsed, merged, {'catalog': cat, 'definition_id': did, 'version': '1', 'file_name': 'a.bpmn', 'xml_sha256': B.xml_sha256(xml),
                                        'ai': lambda tool, agent, pattern, names: policy.student_slot(tool, agent, pattern, names=names), **ctx})
    return run


def said(result, at=None):
    return [p['reason'] for p in result['problems'] if at is None or p['where'].get('id') == at or p['where'].get('at') == at]


def ok(result):
    assert result['ok'], '\n'.join(f"{p['where'].get('name')}: {p['reason']}" for p in result['problems'])
    return result['definition']


#: 학생이 읽는 문장에 새면 안 되는 말 — 값의 원래 이름 · BPMN 요소 이름 · 개발자끼리 쓰는 말
INSIDE = re.compile(r"부품을 고르|부품 목록|task\b|approval|recovered|chosen_skill|cancelActivity|exclusiveGateway|게이트웨이|outputData|매핑|칸\(레인\)|배타|병렬|경계 타이머|True|False|Flow_|Activity_|Event_|Gateway_")

COOL = {'start': alert('COOLER_DEGRADATION'), 'timers': {'Event_4b': 'PT1M'}, 'flows': {'Flow_4': APPROVED},
        'tasks': {'Activity_0ai': decide(), 'Activity_1ok': approve(), 'Activity_2cm': {'part': 'task:command'}, 'Activity_3rp': report('정상'),
                  'Activity_4rj': report('반려'), 'Activity_5nt': report('승인 지연', notify=[{'role': 'role:prod-mgr', 'when': 'True'}])}}
COOL_AGAIN = {**COOL, 'flows': {**COOL['flows'], 'Flow_13': eq('recovered', True)},
              'tasks': {**COOL['tasks'], 'Activity_6ob': {'part': 'task:reobserve'}, 'Activity_7wo': {'part': 'task:work-order'}, 'Activity_8bd': report('미달')}}


def changed(base, **parts):
    out = copy.deepcopy(base)
    for key, value in parts.items():
        out[key] = {**out[key], **value} if key != 'start' else value
    return out


# ---------------------------------------------------------------- 맞는 그림은 통과한다
def test_9회차_쿨러_첫_그림과_효과_확인을_더한_그림이_통과한다(run):
    first = ok(run(COOL1, COOL))
    assert next(a['agent'] for a in first['activities'] if a['id'] == 'Activity_0ai') == 'agent:cooling'
    assert first['processDefinitionName'] == '쿨러 경보 처리'                      # 이름을 따로 적지 않으면 그림(풀)의 이름이다
    assert [e.get('cancelActivity') for e in first['events'] if e['id'] == 'Event_4b'] == [False]
    ok(run(COOL2, COOL_AGAIN))


def test_재지_않았는데도_정상으로_보고하는_그림은_막지_않는다(run):
    """9회차 실습 5가 바로 이것을 찾아내는 실습이다 — 막거나 바꾸면 실습이 없어진다. 명령이 없는 안을 승인하면 멈춘다는 것만 미리 알린다."""
    out = run(COOL1, changed(COOL, timers={'Event_4b': 'PT10M'}))
    assert out['ok'] and [n['where']['id'] for n in out['notices']] == ['Activity_2cm'] and '설비 명령이 없으면' in out['notices'][0]['reason']


# ---------------------------------------------------------------- 시계: 그림에 적은 시간은 이름이 아니다 · 늦었다는 보고
def clock_of(out, i='Event_4b'):
    return next(e['name'] for e in out['definition']['events'] if e['id'] == i)


def report_of(out, i='Activity_5nt'):
    return next(a['service'] for a in out['definition']['activities'] if a['id'] == i)


@pytest.mark.parametrize('drawn, shown', [('10분', '운전원 승인 지연'), ('1시간 30분 뒤', '운전원 승인 지연'), ('', '운전원 승인 지연'), ('승인 지연', '승인 지연'), ('2분마다 확인', '2분마다 확인')])
def test_시계에_시간만_적은_그림은_그_글이_단계_이름이_되지_않고_무엇이_늦었는지로_부른다(run, drawn, shown):
    """2026-12-23 화면 검토: 처리 건의 진행 상황에 「10분」이라는 단계가 생기고 「기한 2분을 넘겨 ‘10분’으로 이어졌습니다」라고 했다."""
    assert clock_of(run(COOL1.replace('name="10분"', f'name="{drawn}"'), changed(COOL, timers={'Event_4b': 'PT2M'}))) == shown


def test_그림에_적은_시간과_다르게_정하면_어느_시간에_울리는지_그_시계에서_말한다(run):
    said = lambda iso: [n['reason'] for n in run(COOL1, changed(COOL, timers={'Event_4b': iso}))['notices'] if n['where']['id'] == 'Event_4b']
    assert said('PT2M') == ['그림의 시계에는 「10분」이라고 적혀 있지만, 여기서 정한 2분이 지나면 울립니다'] and said('PT10M') == []


def test_늦었다는_보고는_비워_두어도_누가_무엇을_얼마나_기다리는지_말하고_적은_것은_그대로다(run):
    """전에는 비워 두면 「[승인 지연] HYD-01 처리 결과 / HYD-01 처리 결과」로 나갔다(2026-12-23 화면 검토 1-22)."""
    late = {'title': '{asset} 운전원 승인', 'summary': '운전원 승인을 2분째 기다리고 있습니다. 처리 건에서 승인하거나 반려하세요'}
    two = changed(COOL, timers={'Event_4b': 'PT2M'})
    out = run(COOL1, two)
    assert {k: report_of(out)[k] for k in late} == late and out['reports'] == {'Activity_5nt': late}
    assert 'title' not in report_of(out, 'Activity_3rp') and 'title' not in two['tasks']['Activity_5nt']['config']      # 시계에서 온 보고가 아닌 것 · 학생의 설정은 건드리지 않는다
    mine = run(COOL1, changed(two, tasks={'Activity_5nt': report('승인 지연', title='빨리 봐 주세요')}))
    assert (report_of(mine)['title'], report_of(mine)['summary']) == ('빨리 봐 주세요', late['summary'])


def test_기다리기를_끝내는_시계의_보고는_넘어갔다고_말한다(run):
    solid = COOL1.replace(' cancelActivity="false"', '')
    out = run(solid, changed(COOL, timers={'Event_4b': 'PT1H'}, tasks={'Activity_5nt': report('지연')}))
    assert out['reports']['Activity_5nt']['summary'] == '운전원 승인이 1시간 안에 끝나지 않아, 기다리기를 멈추고 다음 단계로 넘어갔습니다'


def test_갈림에서_고르라고_권하는_값에_시스템끼리_쓰는_ID와_번호가_없고_이미_쓰는_설정은_통과한다(run):
    """「승인한 사람(원래 이름)」처럼 뜻을 알 수 없는 줄이 스물한 줄 가운데 여섯이었다. 값 자체는 앞 단계가 낸 것이라 그대로 있고, 이미 이 값으로 가르는 흐름을 막지 않는다."""
    out = run(COOL1, COOL)
    here = out['available']['Gateway_1a']
    pick = {v['label'] for v in here if v['pick_branch']}
    assert {'승인 결과', '승인한 조치의 종류', '승인한 사람', '승인한 역할', '승인한 공급사'} <= pick and not [x for x in pick if 'ID' in x or '번호' in x and x != '승인한 부품 번호'], pick
    assert {'사건 번호', '판단 번호'} <= {v['label'] for v in here if v['pick_text']}
    assert run(COOL1, changed(COOL, flows={'Flow_4': APPROVED, 'Flow_7': {'default': True}}, tasks={'Activity_1ok': approve()}))['ok']
    used = run(COOL1, changed(COOL, flows={'Flow_4': {'var': 'cause', 'op': '==', 'value': 'cause:cooler-fin-fouling'}}))
    assert not [p for p in used['problems'] if '고를 수 있는 값이 아닙니다' in p['reason'] or '묶인 기록' in p['reason']]


BUYING = {'start': alert('SPARE_BELOW_MIN'), 'flows': {'F4': APPROVED, 'F6': {'var': 'approved_amount', 'op': '>', 'value': 300}, 'F9': APPROVED},
          'tasks': {'A1': decide('agent:spare-buy'), 'A2': approve('구매 담당'), 'A3': approve('구매팀장'), 'A4': {'part': 'svc:erp-po'}, 'A5': {'part': 'svc:goods-receipt'},
                    'A6': report('입고 완료'), 'A7': report('반려')}}


def test_10회차_금액이_크면_두_사람이_차례로_승인하는_그림이_통과한다(run):
    out = run(BUY, BUYING)
    assert {a['id']: a['role'] for a in ok(out)['activities'] if a['id'] in ('A2', 'A3')} == {'A2': '구매 담당', 'A3': '구매팀장'}
    assert out['notices'] == []


def test_10회차_정기_정비_그림이_통과한다(run):
    n = [('startEvent', 'S1', '정기 정비 도래', 0, 0, MSG), ('task', 'A1', '정비 시기 제안', 0, 1), ('userTask', 'A2', '팀장 승인', 1, 2), ('exclusiveGateway', 'G1', '승인?', 1, 3),
         ('serviceTask', 'A3', '정비 요청', 2, 4), ('serviceTask', 'A4', '결과 보고', 2, 5), ('endEvent', 'E1', '끝', 2, 6), ('serviceTask', 'A5', '반려 보고', 1, 5), ('endEvent', 'E2', '반려', 1, 6)]
    f = [('F1', 'S1', 'A1'), ('F2', 'A1', 'A2'), ('F3', 'A2', 'G1'), ('F4', 'G1', 'A3'), ('F5', 'G1', 'A5'), ('F6', 'A3', 'A4'), ('F7', 'A4', 'E1'), ('F8', 'A5', 'E2')]
    m = {'start': alert('PM_DUE'), 'flows': {'F4': APPROVED}, 'tasks': {'A1': decide('agent:pm-plan'), 'A2': approve('설비보전팀장'), 'A3': {'part': 'task:work-order'},
                                                                        'A4': report('정비 요청 등록'), 'A5': report('반려')}}
    ok(run(make('Process_pm', '내 정기 정비', L, n, f, (), {'G1': 'F5'}), m))


FOUR = CP.HANDOVER['mapping']['start']['fields']
SHIFTING = {'start': direct(*FOUR), 'flows': {'F4': eq('sender_decision', 'approve'), 'F5': eq('sender_decision', 'revise'), 'F8': eq('receiver_decision', 'confirm'), 'F9': eq('receiver_decision', 'revise')},
            'tasks': {'A1': {'part': 'handover:task:draft', 'agent': 'agent:handover'}, 'A2': {'part': 'handover:task:sender'}, 'A3': {'part': 'handover:task:receiver'}}}


def test_11회차_다시_써_오라고_되돌아가는_교대_그림이_통과하고_레인의_이름이_역할이면_저절로_잇는다(run):
    out = run(SHIFT, SHIFTING)
    assert ok(out)['loopPolicy'] == 'guarded'
    assert out['steps']['A2'] == {'role': '인계자', 'role_from': 'lane'} and out['steps']['A3'] == {'role': '인수자', 'role_from': 'lane'}
    assert out['notices'] == [], '길마다 고른 것이 하나씩이면 알릴 것이 없다'


def test_다시_써_오라는_길을_빠뜨린_교대_그림은_등록되지만_어느_길로_가는지_미리_알린다(run):
    """등록은 되고, 돌릴 때 「보완 요청」을 누르면 말없이 취소로 끝났다(2026-12-23 11회차 실습 그림 점검)."""
    from student_drawing import SHIFT_F, SHIFT_N
    xml = make('Process_shift', '내 교대 인수인계', ['AI 에이전트', '인계자', '인수자'], SHIFT_N, [f for f in SHIFT_F if f[0] != 'F5'], (), {'G1': 'F6'})
    out = run(xml, {**SHIFTING, 'flows': {k: v for k, v in SHIFTING['flows'].items() if k != 'F5'}})
    ok(out)
    assert [(n['where']['id'], n['reason']) for n in out['notices']] == [('F6', '「인계자 검토」에서 「보완 요청」 · 「인계 반려」를 고르면 모두 이 길로 갑니다. 따로 보내려면 화살표를 하나 더 그리고 언제 그 길로 갈지 고르세요')], out['notices']


@pytest.mark.parametrize('body, lost', [
    ('{work_order.said.plan}. 네 시간 세웁니다.', None), ('{work_order.ref} · {approval_reason}', None), ('{asset}를 세웁니다', None),
    ('{work_order.sad.plan}', '{work_order.sad.plan}'), ('{work_order.said.when}', '{work_order.said.when}'), ('{workorder.said.plan}', '{workorder.said.plan}'), ('{goods_receipt.said}', '{goods_receipt.said}')])
def test_메일에_틀린_값_이름을_적으면_등록하기_전에_짚고_넣을_값을_권한다(run, body, lost):
    """2026-12-24 9~11회차: 이름이 틀려도 등록이 되고, 정비 요청을 등록한 뒤에 메일을 못 보내 그 단계가 멈췄다."""
    n = [('startEvent', 'S1', '정비 알림', 0, 0, MSG), ('task', 'A1', '계획', 0, 1), ('userTask', 'A2', '승인', 1, 2), ('exclusiveGateway', 'G1', '승인?', 1, 3), ('serviceTask', 'A3', '정비 요청 등록', 2, 4), ('endEvent', 'E1', '정비팀에 넘김', 2, 5),
         ('serviceTask', 'A5', '반려 보고', 1, 5), ('endEvent', 'E2', '반려', 1, 6)]
    f = [('F1', 'S1', 'A1'), ('F2', 'A1', 'A2'), ('F3', 'A2', 'G1'), ('F4', 'G1', 'A3'), ('F5', 'G1', 'A5'), ('F6', 'A3', 'E1'), ('F7', 'A5', 'E2')]
    m = {'start': alert('PM_DUE'), 'flows': {'F4': APPROVED}, 'tasks': {'A1': decide('agent:pm-plan'), 'A2': approve('설비보전팀장'), 'A5': report('반려'),
                                                                        'A3': {'part': 'task:work-order', 'config': {'mail': {'to': 'production@hyd.local', 'subject': '안내', 'body': body}}}}}
    out = run(make('Process_pm', '내 정기 정비', L, n, f, (), {'G1': 'F5'}), m)
    assert {'value': 'work_order.said.plan', 'label': '언제 세우고 정비하는지'} in out['texts']['A3'], out['texts']
    if lost is None:
        return ok(out)
    said = [p for p in out['problems'] if p.get('key') == 'mail']
    assert not out['ok'] and len(said) == 1 and said[0]['where']['id'] == 'A3' and lost in said[0]['reason'] and '「넣을 값」에서 눌러 넣거나' in said[0]['reason'], out['problems']


def test_발주_단계의_글에는_부품_번호_수량_금액을_맨_앞에_권한다(run):
    """2026-12-24 10회차: 발주 메일에는 부품 번호와 개수가 꼭 들어가는데 「넣을 값」이 여덟 개에서 잘려 두 값이 보이지 않아, 학생이 {approved_part_no} · {approved_qty} 를 손으로 쳤다."""
    n = [('startEvent', 'S1', '부족 알림', 0, 0, MSG), ('task', 'A1', '발주안', 0, 1), ('userTask', 'A2', '승인', 1, 2), ('exclusiveGateway', 'G1', '승인?', 1, 3), ('serviceTask', 'A3', '발주 넣기', 2, 4), ('endEvent', 'E1', '발주 끝', 2, 5),
         ('serviceTask', 'A5', '반려 보고', 1, 5), ('endEvent', 'E2', '반려', 1, 6)]
    f = [('F1', 'S1', 'A1'), ('F2', 'A1', 'A2'), ('F3', 'A2', 'G1'), ('F4', 'G1', 'A3'), ('F5', 'G1', 'A5'), ('F6', 'A3', 'E1'), ('F7', 'A5', 'E2')]
    m = {'start': alert('SPARE_BELOW_MIN'), 'flows': {'F4': APPROVED}, 'tasks': {'A1': decide('agent:spare-buy'), 'A2': approve('구매 담당'), 'A5': report('반려'),
                                                                         'A3': {'part': 'svc:erp-po', 'config': {'mail': {'to': 'supply@hyd.local', 'subject': '발주', 'body': '{approved_part_no} {approved_qty}개를 주문합니다'}}}}}
    out = run(make('Process_spare', '내 예비품 구매', L, n, f, (), {'G1': 'F5'}), m)
    assert [x['label'] for x in out['texts']['A3']] == ['승인한 부품 번호', '승인한 수량', '승인한 금액', '승인한 공급사', '발주 번호'], out['texts']['A3']
    assert not [x for x in out['texts']['A5'] if x['value'].startswith('approved_')] and not [p for p in out['problems'] if p.get('key') == 'mail'], out


def test_효과가_모자라면_다시_판단으로_되돌아가는_그림이_통과한다(run):
    n = [('startEvent', 'S1', '경보', 0, 0, MSG), ('task', 'A1', '판단', 0, 1), ('userTask', 'A2', '승인', 1, 2), ('exclusiveGateway', 'G1', '승인?', 1, 3), ('serviceTask', 'A3', '냉각 명령', 2, 4), ('serviceTask', 'A4', '효과 확인', 2, 5),
         ('exclusiveGateway', 'G2', '식었나?', 2, 6), ('serviceTask', 'A5', '보고', 2, 7), ('endEvent', 'E1', '끝', 2, 8), ('serviceTask', 'A6', '반려 보고', 1, 5), ('endEvent', 'E2', '반려', 1, 6)]
    f = [('F1', 'S1', 'A1'), ('F2', 'A1', 'A2'), ('F3', 'A2', 'G1'), ('F4', 'G1', 'A3'), ('F5', 'G1', 'A6'), ('F6', 'A3', 'A4'), ('F7', 'A4', 'G2'), ('F8', 'G2', 'A5', '예'), ('F9', 'G2', 'A1', '아니요'), ('F10', 'A5', 'E1'), ('F11', 'A6', 'E2')]
    m = {'start': alert('COOLER_DEGRADATION'), 'flows': {'F4': APPROVED, 'F8': eq('recovered', True)},
         'tasks': {'A1': decide(), 'A2': approve(), 'A3': {'part': 'task:command'}, 'A4': {'part': 'task:reobserve'}, 'A5': report('정상'), 'A6': report('반려')}}
    assert ok(run(make('P', '다시 판단', L, n, f, (), {'G1': 'F5', 'G2': 'F9'}), m))['loopPolicy'] == 'guarded'


# ---------------------------------------------------------------- 길을 가르는 값
TWO_N = [('startEvent', 'S', '시작', 0, 0), ('userTask', 'A', '점검', 0, 1), ('exclusiveGateway', 'G', '어느 쪽?', 0, 2), ('userTask', 'B', '한쪽', 0, 3), ('userTask', 'C', '다른 쪽', 1, 3), ('endEvent', 'E', '끝', 0, 4), ('endEvent', 'E2', '끝', 1, 4)]
TWO_F = [('f1', 'S', 'A'), ('f2', 'A', 'G'), ('f3', 'G', 'B'), ('f4', 'G', 'C'), ('f5', 'B', 'E'), ('f6', 'C', 'E2')]
TWO = make('P', '두 갈래', ['사람', '시스템'], TWO_N, TWO_F, (), {'G': 'f4'})
DIRECT = make('P', '바로 갈림', ['사람', '시스템'], [n for n in TWO_N if n[1] != 'A'], [('f1', 'S', 'G')] + TWO_F[2:], (), {'G': 'f4'})
AGAIN = pick('again', '다시 써야 하나요?', '예', '아니요')


def two(cond, field=text('memo', '메모'), start=direct(text('memo', '메모')), **more):
    return {'start': start, 'tasks': {'A': human(field), 'B': human(text('b')), 'C': human(text('c'))}, 'flows': {'f3': cond, **more}}


@pytest.mark.parametrize('xml, mapping', [
    (TWO, two({'var': 'amount', 'op': '>', 'value': 300}, start=direct(number('amount', '금액')))),
    (DIRECT, {**two({'var': 'amount', 'op': '>', 'value': 300}, start=direct(number('amount', '금액'))), 'tasks': {'B': human(text('b')), 'C': human(text('c'))}}),
    (TWO, two(eq('asset', 'HYD-01'), start=alert('COOLER_DEGRADATION'))),
    (TWO, two(eq('pattern', 'PUMP_LEAKAGE'), start=alert('COOLER_DEGRADATION', 'PUMP_LEAKAGE'))),
    (TWO, two(eq('again', '예'), AGAIN)),
    (TWO, two({'var': 'again', 'op': '!=', 'value': '아니요'}, AGAIN)),
    (TWO, two(eq('level', '1'), pick('level', '등급', '1', '2'))),
    (TWO, two({'var': 'note', 'op': '>', 'value': 3}, number('note', '점검 수'))),
], ids=['시작 때 적은 금액', '시작 바로 뒤의 갈림', '경보가 난 설비', '경보 종류', '예/아니요 칸', '아니요가 아닐 때', '숫자처럼 생긴 고를 값', '기준 흐름과 이름이 같은 숫자 칸'])
def test_시작_값과_내가_만든_칸으로_길을_가를_수_있다(run, xml, mapping):
    ok(run(xml, mapping))


@pytest.mark.parametrize('cond, field, words', [
    (eq('again', True), AGAIN, '「예」는 「다시 써야 하나요?」에서 고를 수 있는 값이 아닙니다'),                 # 옛 화면이 「예」를 참으로 바꿔 보낸 것
    (eq('again', '네'), AGAIN, '「네」는 「다시 써야 하나요?」에서 고를 수 있는 값이 아닙니다. 고를 수 있는 값: 예 · 아니요'),
    (eq('again', ''), AGAIN, '무엇일 때 이 길로 갈지 정하세요'),
    ({'var': 'again', 'op': '=='}, AGAIN, '무엇일 때 이 길로 갈지 정하세요'),                                # 화면이 저절로 저장한, 쓰다 만 갈림
    ({'op': '==', 'value': '예'}, AGAIN, '무엇으로 길을 가를지 고르세요'),
    ({'var': 'again', 'op': '>', 'value': 3}, AGAIN, '「같음」이나 「다름」으로만 비교합니다'),
    ({'var': 'count', 'op': '>', 'value': '많음'}, number('count', '개수'), '크기를 비교하려면 숫자를 적으세요'),
    (eq('count', '3'), number('count', '개수'), '「개수」는 숫자입니다'),
    ({'var': 'memo', 'op': '>', 'value': 3}, text('memo', '메모'), '그 칸의 종류를 숫자로 바꾸세요'),
    (eq('approval', '승인'), text('memo', '메모'), '「승인 결과」 값을 내는 단계가 이 갈림 앞에 없습니다'),
], ids=['참/거짓', '고를 값에 없음', '빈 글', '기준 없음', '값 없음', '고르기의 크기 비교', '글로 크기 비교', '글인 숫자', '글의 크기 비교', '앞에 없는 값'])
def test_갈림의_기준이_틀리면_돌리기_전에_그_갈림에서_말한다(run, cond, field, words):
    """전에는 빈 기준 · 고를 값에 없는 기준이 통과해, 돌리면 무엇을 골라도 「그 밖의 경우」로 갔다."""
    out = run(TWO, two(cond, field))
    assert [p for p in out['problems'] if p['where']['at'] == 'G' and p['field'] == 'condition'] and any(words in r for r in said(out, 'G')), said(out)
    assert len(out['problems']) == 1 and out['branches']['G']['complete'] is False


def test_두_길의_조건이_같거나_그_밖의_경우가_둘이면_그_화살표를_짚는다(run):
    no_mark = make('P', '두 갈래', ['사람', '시스템'], TWO_N, TWO_F)
    out = run(no_mark, two(eq('again', '예'), AGAIN, f4=eq('again', '예')))
    assert [(p['where']['id'], p['where']['at']) for p in out['problems']] == [('f4', 'G')] and '조건이 같습니다' in said(out)[0]
    out = run(no_mark, two(OTHER, AGAIN, f4=OTHER))
    assert [p['where']['id'] for p in out['problems']] == ['f4'] and '하나만 둡니다' in said(out)[0]


over = lambda n, var='amount': {'var': var, 'op': '>', 'value': n}
AMOUNT = number('amount', '금액')
NO_MARK = make('P', '두 갈래', ['사람', '시스템'], TWO_N, TWO_F)


@pytest.mark.parametrize('field, a, b, example', [
    (AMOUNT, over(100), over(1000), '「금액」이 1001이면'),                                                       # 「100 초과는 팀장, 1000 초과는 관리자」
    (AMOUNT, over(100), {'var': 'amount', 'op': '<=', 'value': 300}, '「금액」이 200이면'),
    (AMOUNT, {'var': 'amount', 'op': '>=', 'value': 5}, eq('amount', 5), '「금액」이 5이면'),
    (AGAIN, eq('again', '예'), {'var': 'again', 'op': '!=', 'value': '아니요'}, '「다시 써야 하나요?」가 「예」이면'),
    (text('memo', '메모'), {'var': 'memo', 'op': '!=', 'value': '가'}, {'var': 'memo', 'op': '!=', 'value': '나'}, '「메모」가 다른 글이면'),
], ids=['더 큰 기준', '걸친 구간', '끝이 닿음', '고르기', '글'])
def test_두_길의_조건이_함께_맞을_수_있으면_어떤_값에서_그런지_그_화살표에서_말한다(run, field, a, b, example):
    """2026-12-30: 전에는 검사를 말없이 지나가고, 돌리면 화살표에 저절로 붙은 id 가 길을 골랐다 — 같은 그림을 새로 그릴 때마다 승인하는 사람이 바뀌었다."""
    out = run(NO_MARK, two(a, field, f4=b))
    assert [(p['where']['id'], p['where']['at'], p['field']) for p in out['problems']] == [('f4', 'G', 'condition')], said(out)
    assert example in said(out)[0] and '「한쪽」' in said(out)[0] and not INSIDE.search(said(out)[0]), said(out)
    assert out['branches']['G']['complete'] is False


@pytest.mark.parametrize('field, a, b', [
    (AMOUNT, over(100), {'var': 'amount', 'op': '<=', 'value': 100}),
    (AMOUNT, {'var': 'amount', 'op': '<', 'value': 3}, over(7)),
    (AMOUNT, eq('amount', 1), eq('amount', 2)),
    (AGAIN, eq('again', '예'), {'var': 'again', 'op': '!=', 'value': '예'}),
], ids=['맞닿은 구간', '떨어진 구간', '다른 값', '아닐 때'])
def test_함께_맞을_수_없는_조건은_막지_않는다(run, field, a, b):
    out = run(NO_MARK, two(a, field, f4=b))
    assert not said(out), said(out)


def test_다른_값을_보는_조건_둘은_막지_않고_함께_맞으면_어디로_가는지_알린다(run):
    m = two(over(100), AMOUNT, start=direct(pick('kind', '종류', '긴급', '보통')), f4=eq('kind', '긴급'))
    out = run(NO_MARK, m)
    assert out['ok'] and [n['where']['id'] for n in out['notices'] if '함께 맞으면' in n['reason']] == ['f4'], (said(out), out['notices'])
    assert '「한쪽」 쪽으로 갑니다' in next(n['reason'] for n in out['notices'] if '함께 맞으면' in n['reason'])


def test_고르지_않은_경우에_갈_길이_없으면_알리고_모두_덮였으면_알리지_않는다(run):
    no_mark = make('P', '두 갈래', ['사람', '시스템'], TWO_N, TWO_F)
    three = pick('again', '검토 결과', '좋음', '보완', '취소')
    out = run(no_mark, two(eq('again', '좋음'), three, f4=eq('again', '보완')))
    assert out['ok'] and ['「검토 결과」가 「취소」일 때' in n['reason'] for n in out['notices']] == [True], out['notices']
    out = run(no_mark, two(eq('again', '예'), AGAIN, f4=eq('again', '아니요')))
    assert out['ok'] and out['notices'] == [] and out['branches']['G'] == {'default': None, 'complete': True}


def test_갈림에_쓸_값은_바로_앞_단계의_것부터_우리말_이름과_고를_값으로_온다(run):
    rows = run(COOL2, COOL_AGAIN)['available']
    first = rows['Gateway_1a'][0]
    assert (first['value'], first['label'], first['type'], first['from_name'], first['near']) == ('approval', '승인 결과', 'select', '운전원 승인', True)
    assert [x['value'] for x in first['items']] == ['승인', '반려']
    assert rows['Gateway_2b'][0]['value'] == 'recovered' and rows['Gateway_2b'][0]['type'] == 'boolean'
    assert not any(x['label'] == x['value'] for x in rows['Gateway_2b']), [x for x in rows['Gateway_2b'] if x['label'] == x['value']]
    assert {x['value'] for x in rows['Gateway_2b'] if not x['branch']} >= {'alert', 'decision', 'commands'}
    mine = run(TWO, two(eq('again', '예'), AGAIN))['available']['G'][0]
    assert (mine['label'], mine['items'][0]) == ('다시 써야 하나요?', {'value': '예', 'label': '예'})


def test_시계가_울렸을_때_아직_끝나지_않은_단계의_값은_쓸_수_없다(run):
    out = run(COOL1, COOL)
    assert 'approval' not in {x['value'] for x in out['available']['Activity_5nt']} and 'decision' in {x['value'] for x in out['available']['Activity_5nt']}


# ---------------------------------------------------------------- + 와 X 를 섞은 그림
def fan(join, split='parallelGateway', extra=(), flows=()):
    n = [('startEvent', 'S', '시작', 0, 0), (split, 'P', '', 0, 1), ('userTask', 'A', '현장 확인', 0, 2), ('userTask', 'B', '부품 확인', 1, 2), *([(join, 'J', '', 0, 3)] if join else []), ('userTask', 'C', '정리', 0, 4), ('endEvent', 'E', '끝', 0, 5), *extra]
    to = 'J' if join else 'C'
    f = [('f1', 'S', 'P'), ('f2', 'P', 'A'), ('f3', 'P', 'B'), ('f4', 'A', to), ('f5', 'B', to), *([('f6', 'J', 'C')] if join else []), ('f7', 'C', 'E'), *flows]
    return make('P', '함께 확인', ['사람', '시스템'], n, f, (), {'P': 'f3'} if split == 'exclusiveGateway' else {})


ABC = {'start': direct(text('memo', '메모')), 'tasks': {k: human(text('v' + k)) for k in 'ABC'}}


def test_더하기로_나눠_더하기로_모으면_통과한다(run):
    ok(run(fan('parallelGateway'), ABC))


@pytest.mark.parametrize('join, at', [('exclusiveGateway', 'J'), (None, 'C')], ids=['X로 모음', '단계에서 바로 만남'])
def test_더하기로_나눈_길을_더하기_없이_모으면_두_번_실행된다고_말한다(run, join, at):
    out = run(fan(join), ABC)
    assert said(out, at) and '두 번 실행됩니다. +로 나눈 길은 + 마름모로 모으세요' in said(out, at)[0] and '「현장 확인」' in said(out, at)[0], said(out)


def test_X로_고른_길을_더하기로_모으면_오지_않을_길을_기다린다고_말한다(run):
    out = run(fan('parallelGateway', 'exclusiveGateway'), changed({**ABC, 'flows': {}}, flows={'f2': eq('memo', '현장')}))
    assert len(said(out, 'J')) == 1 and 'X 마름모를 쓰세요' in said(out, 'J')[0] and '오지 않아 여기서 멈춥니다' in said(out, 'J')[0], said(out)


CUT = ('T', 'A', '3일')            # 그림의 시계는 실선(끊는 시계)이다 — make 는 점선만 그리므로 아래에서 바꾼다
WAIT_N = [('startEvent', 'S', '시작', 0, 0), ('parallelGateway', 'P', '', 0, 1), ('userTask', 'A', '입고 확인', 0, 2), ('userTask', 'A2', '검수', 0, 3), ('userTask', 'B', '작업자 배정', 1, 2),
          ('parallelGateway', 'J', '', 0, 4), ('userTask', 'C', '부품 교체', 0, 5), ('endEvent', 'E', '끝', 0, 6), ('userTask', 'D', '지연 보고', 1, 4), ('endEvent', 'E2', '납기 지연', 1, 5)]
WAIT_F = [('f1', 'S', 'P'), ('f2', 'P', 'A'), ('f3', 'P', 'B'), ('f4', 'A', 'A2'), ('f4b', 'A2', 'J'), ('f5', 'B', 'J'), ('f6', 'J', 'C'), ('f7', 'C', 'E'), ('t1', 'T', 'D')]
WAIT = {'start': direct(text('memo', '메모')), 'timers': {'T': 'P3D'}, 'tasks': {k: human(text('v' + k.lower())) for k in ('A', 'A2', 'B', 'C', 'D')}}


def waiting(late, solid=True):
    """late = 지연 보고 뒤에 가는 곳. solid = 시계가 단계를 끊는다(실선)."""
    xml = make('P', '기다리며 배정', ['사람', '시스템'], [n for n in WAIT_N if late == 'E2' or n[1] != 'E2'], [*WAIT_F, ('t2', 'D', late)], (CUT,))
    return xml.replace('cancelActivity="false"', 'cancelActivity="true"') if solid else xml


def test_나란한_길_하나가_끊는_시계로_합류를_비켜_가면_등록_전에_말한다(run):
    """2026-12-30: 전에는 검사를 지나가고, 시계가 울리면 「부품 교체」를 하지 않은 채 처리 건이 「납기 지연」으로 완료됐다."""
    out = run(waiting('E2'), WAIT)
    assert len(said(out, 'J')) == 1 and '울리면' in said(out, 'J')[0] and '「검수」 쪽이 오지 않아' in said(out, 'J')[0] and '점선' in said(out, 'J')[0], said(out)
    assert not INSIDE.search(said(out, 'J')[0])


def test_말한_대로_고치면_통과한다(run):
    ok(run(waiting('E2', solid=False), WAIT))            # 점선 시계 — 알리기만 하고 본래 길은 그대로
    ok(run(waiting('A2'), WAIT))                         # 시계가 울린 길도 합류 앞 단계로 다시 온다


def test_이어진_갈림_둘을_모두_비켜야_막히는_합류도_말한다(run):
    n = [('startEvent', 'S', '시작', 0, 0), ('parallelGateway', 'P', '', 0, 1), ('userTask', 'A', '확인', 0, 2), ('exclusiveGateway', 'X1', '괜찮나?', 0, 3), ('userTask', 'A1', '다시 확인', 0, 4), ('exclusiveGateway', 'X2', '이번엔?', 0, 5),
         ('userTask', 'OKAY', '가동 준비', 0, 6), ('userTask', 'STOP', '중지 보고', 1, 6), ('userTask', 'B', '배정', 1, 2), ('parallelGateway', 'J', '', 0, 7), ('userTask', 'C', '가동', 0, 8), ('endEvent', 'E', '끝', 0, 9), ('endEvent', 'E2', '중지', 1, 7)]
    f = [('f1', 'S', 'P'), ('f2', 'P', 'A'), ('f3', 'P', 'B'), ('f4', 'A', 'X1'), ('f5', 'X1', 'OKAY'), ('f6', 'X1', 'A1'), ('f7', 'A1', 'X2'), ('f8', 'X2', 'OKAY'), ('f9', 'X2', 'STOP'), ('f10', 'STOP', 'E2'),
         ('f11', 'OKAY', 'J'), ('f12', 'B', 'J'), ('f13', 'J', 'C'), ('f14', 'C', 'E')]
    m = {'start': direct(text('memo', '메모')), 'flows': {'f5': eq('va', '예'), 'f8': eq('va1', '예')},
         'tasks': {k: human(pick('v' + k.lower(), k, '예', '아니요')) for k in ('A', 'A1', 'OKAY', 'STOP', 'B', 'C')}}
    out = run(make('P', '두 번 묻기', ['사람', '시스템'], n, f, (), {'X1': 'f6', 'X2': 'f9'}), m)
    assert len(said(out, 'J')) == 1 and '「이번엔?」에서 다른 길로 가면' in said(out, 'J')[0] and '「가동 준비」 쪽이 오지 않아' in said(out, 'J')[0], said(out)


def test_더하기로_나눈_길이_저마다_끝나는_것은_괜찮다(run):
    n = [('startEvent', 'S', '시작', 0, 0), ('parallelGateway', 'P', '', 0, 1), ('userTask', 'A', '가', 0, 2), ('userTask', 'B', '나', 1, 2), ('endEvent', 'E', '끝', 0, 3)]
    f = [('f1', 'S', 'P'), ('f2', 'P', 'A'), ('f3', 'P', 'B'), ('f4', 'A', 'E'), ('f5', 'B', 'E')]
    ok(run(make('P', '저마다', ['사람', '시스템'], n, f), {'start': direct(), 'tasks': {'A': human(text('a')), 'B': human(text('b'))}}))


def test_알리러_나간_길이_본래_길과_다시_만나면_말한다(run):
    joined = [f if f[0] != 'Flow_10' else ('Flow_10', 'Activity_5nt', 'Activity_3rp') for f in cool_f]
    out = run(make('P', '쿨러', L, [n for n in cool_n if n[1] != 'Event_3e'], joined, cool_t, {'Gateway_1a': 'Flow_7'}), COOL)
    assert said(out, 'Event_4b') and '알리는 길은 따로 끝 원으로 끝내세요' in said(out, 'Event_4b')[0], said(out)


def test_회복하지_못하면_판단으로_되돌아가는_그림에서도_따로_끝나는_알림_길을_막지_않는다(run):
    """2026-12-23 진짜 서버: 「회복 안 됨 → 판단으로」를 그리자 본래 길이 한 바퀴 돌아 승인 단계의 시계에 다시 닿는 것을, 알림 길이 본래 길과 만난 것으로 보고 등록을 막았다."""
    nodes = [*[n for n in cool_n if n[1] not in ('Activity_3rp', 'Event_1e')], ('serviceTask', 'Activity_6ob', '효과 확인', 2, 5), ('exclusiveGateway', 'Gateway_2b', '유온 정상?', 2, 6),
             ('serviceTask', 'Activity_3rp', '결과 보고', 2, 7), ('endEvent', 'Event_1e', '처리 완료', 2, 8)]
    flows = [*[f for f in cool_f if f[0] != 'Flow_5'], ('X1', 'Activity_2cm', 'Activity_6ob'), ('X2', 'Activity_6ob', 'Gateway_2b'), ('X3', 'Gateway_2b', 'Activity_3rp', '예'), ('X4', 'Gateway_2b', 'Activity_0ai', '아니요')]
    told = changed(COOL, tasks={'Activity_6ob': {'part': 'task:reobserve'}}, flows={'X3': eq('recovered', True), 'X4': OTHER})
    ok(run(make('P', '쿨러', L, nodes, flows, cool_t, {'Gateway_1a': 'Flow_7', 'Gateway_2b': 'X4'}), told))
    joined = [f if f[0] != 'Flow_10' else ('Flow_10', 'Activity_5nt', 'Activity_3rp') for f in flows]      # 되돌아가는 그림이라도 알림 길이 정말 다시 만나면 말한다
    out = run(make('P', '쿨러', L, [n for n in nodes if n[1] != 'Event_3e'], joined, cool_t, {'Gateway_1a': 'Flow_7', 'Gateway_2b': 'X4'}), told)
    assert said(out, 'Event_4b') and '알리는 길은 따로 끝 원으로 끝내세요' in said(out, 'Event_4b')[0], said(out)


# ---------------------------------------------------------------- 단계를 빼먹은 그림 · 틀리게 고른 단계
def without(xml_nodes, xml_flows, gone, link):
    return [n for n in xml_nodes if n[1] not in gone], [f for f in xml_flows if f[1] not in gone and f[2] not in gone] + link


def test_승인을_빼먹은_그림은_승인_없이_움직인다고_말한다(run):
    n, f = without(cool_n, cool_f, {'Activity_1ok', 'Gateway_1a', 'Activity_4rj', 'Event_2e', 'Activity_5nt', 'Event_3e', 'Event_4b'}, [('X1', 'Activity_0ai', 'Activity_2cm')])
    out = run(make('P', '승인 없음', L, n, f), COOL)
    assert any('「냉각 명령」 앞에 사람 승인 단계가 없습니다. 승인 없이 설비나 업무 시스템을 움직이는 흐름은 등록할 수 없습니다' in r for r in said(out, 'Activity_2cm')), said(out)


def test_승인을_건너뛰는_옆길이_있으면_그_화살표를_짚는다(run):
    """2026-12-24 9회차 실습 그림: 승인 단계가 있는데 판단에서 명령으로 바로 가는 화살표를 하나 더 그리면, 이미 승인으로 정한 단계를 「승인으로 바꾸세요」라고 했다."""
    out = run(make('P', '옆길', L, cool_n, [*cool_f, ('X9', 'Activity_0ai', 'Activity_2cm')], cool_t, {'Gateway_1a': 'Flow_7'}), COOL)
    assert said(out, 'Activity_2cm') == ['사람 승인을 거치지 않고 여기로 오는 길이 있습니다. 승인 없이 설비나 업무 시스템을 움직이는 흐름은 등록할 수 없습니다. '
                                         '「원인 진단 · 조치 제안」에서 바로 오는 화살표를 지우거나, 그 길도 승인 단계를 거치게 그리세요'], said(out)
    late = [f if f[0] != 'Flow_10' else ('Flow_10', 'Activity_5nt', 'Activity_2cm') for f in cool_f]      # 승인이 늦어 알리러 나간 길이 명령으로 이어진 것도 승인을 거치지 않은 길이다
    out = run(make('P', '늦으면 명령', L, [n for n in cool_n if n[1] != 'Event_3e'], late, cool_t, {'Gateway_1a': 'Flow_7'}), COOL)
    assert any('「승인 지연 알림」에서 바로 오는 화살표를 지우거나' in x for x in said(out, 'Activity_2cm')), said(out)


def test_승인_자리의_사람_단계를_다른_종류로_정하면_승인으로_바꾸라고_한다(run):
    out = run(make('P', '종류', L, cool_n, cool_f, cool_t, {'Gateway_1a': 'Flow_7'}), changed(COOL, tasks={'Activity_1ok': human(text('a'), role='운전원')}))
    assert any('「운전원 승인」이 승인하는 단계면 그 단계 종류를 승인으로 바꾸세요' in x for x in said(out, 'Activity_2cm')), said(out)


def test_마름모를_빼먹은_그림은_반려해도_명령이_나간다고_말한다(run):
    n, f = without(cool_n, cool_f, {'Gateway_1a', 'Activity_4rj', 'Event_2e'}, [('X1', 'Activity_1ok', 'Activity_2cm')])
    out = run(make('P', '마름모 없음', L, n, f, cool_t), COOL)
    assert said(out, 'Activity_2cm') == ['「운전원 승인」에서 반려해도 「냉각 명령」으로 갑니다. 승인 뒤에 X 마름모를 그려 승인일 때만 이 단계로 가게 하세요'], said(out)


@pytest.mark.parametrize('change, at, words', [
    (dict(flows={'Flow_4': OTHER, 'Flow_7': APPROVED}), 'Gateway_1a', '「운전원 승인」에서 반려해도 「냉각 명령」으로 갑니다. 이 갈림에서'),
    (dict(tasks={'Activity_4rj': report('정상')}), 'Activity_4rj', '처리 결과가 「정상」으로 되어 있습니다. 「반려」로 고르세요'),
    (dict(tasks={'Activity_4rj': {'part': 'svc:report'}}), 'Activity_4rj', '처리 결과를 어떻게 보고할지 고르세요'),
    (dict(tasks={'Activity_1ok': {'part': 'task:select-or-reject'}}), 'Activity_1ok', '누가 맡을지 고르세요'),
    (dict(tasks={'Activity_0ai': {'part': 'task:decide'}}), 'Activity_0ai', '어느 AI 에이전트가 맡을지 고르세요'),
    (dict(tasks={'Activity_0ai': decide('agent:gone')}), 'Activity_0ai', '고른 AI 에이전트가 이제 없습니다'),
    (dict(tasks={'Activity_0ai': decide('agent:pm-plan')}), 'Activity_0ai', '「쿨러 성능 저하」 경보의 판단은 「냉각 긴급 대응 에이전트」에게 맡기세요'),
    (dict(tasks={'Activity_0ai': {'part': 'agent', 'agent': 'agent:cooling', 'instruction': '원인을 찾는다', 'outputs': [text('why')]}}), 'Activity_0ai', '이 종류의 AI 단계는 PBL 기간에 실행합니다'),
    (dict(start=alert('PUMP_LEAKAGE')), 'Activity_0ai', '「펌프 내부 누설」 경보를 AI가 판단하는 단계는 PBL 기간에 실행합니다'),
    (dict(timers={'Event_4b': ''}), 'Event_4b', '몇 분 뒤에 울릴지 정하세요'),
    (dict(start=alert('SPARE_BELOW_MIN'), tasks={'Activity_0ai': decide('agent:spare-buy')}), 'Activity_2cm', '「예비품 재고 기준 이탈」 경보에는 회복 기준이 없어 설비에 명령을 낼 수 없습니다'),
    (dict(tasks={'Activity_5nt': report('승인 지연', notify=[{'role': 'role:leader', 'when': 'True'}])}), 'Activity_5nt', '알릴 역할이 역할 목록에 없습니다'),
    (dict(tasks={'Activity_5nt': report('승인 지연', notify=[{'role': 'role:prod-mgr', 'when': 'aproved_amount > 3'}])}), 'Activity_5nt', '「aproved_amount」 값을 내는 단계가 앞에 없습니다'),
    (dict(tasks={'Activity_2cm': {'part': 'svc:goods-receipt'}}), 'Activity_2cm', '앞에 「ERP 발주」 단계가 있어야 합니다'),
], ids=['승인과 반려를 바꿔 고름', '반려를 정상으로 보고', '처리 결과 안 고름', '승인할 사람 안 고름', '에이전트 안 고름', '없는 에이전트', '다른 일의 에이전트', '내 지시문', '답이 없는 경보',
        '시계 시간 없음', '명령을 낼 수 없는 경보', '없는 역할', '앞에 없는 값', '앞 단계가 빠짐'])
def test_틀리게_고른_곳을_그_단계에서_한_번만_말한다(run, change, at, words):
    out = run(COOL1, changed(COOL, **change))
    assert any(words in r for r in said(out, at)), said(out)
    assert {p['where']['at'] for p in out['problems']} == {at}, [(p['where']['name'], p['reason']) for p in out['problems']]


def test_설정_칸의_문제는_칸_이름과_줄을_함께_준다(run):
    out = run(COOL1, changed(COOL, tasks={'Activity_4rj': {'part': 'svc:report'}, 'Activity_5nt': report('승인 지연', notify=[{'role': 'role:prod-mgr', 'when': 'True'}, {'role': 'role:x', 'when': 'True'}])}))
    assert sorted((p['where']['id'], p['key'], p.get('row')) for p in out['problems']) == [('Activity_4rj', 'outcome', None), ('Activity_5nt', 'notify', 1)]


def test_실선_시계는_점선으로_바꾸는_법을_말하고_점선이면_괜찮다(run):
    solid = COOL1.replace('cancelActivity="false"', 'cancelActivity="true"')
    out = run(solid, COOL)
    assert len(out['problems']) == 1 and '점선(Non-interrupting)으로 바꾸세요' in said(out, 'Event_4b')[0], said(out)


def side_notes(run, xml, outcome):
    """점선 시계의 보고(Activity_5nt)를 이 결과로 골랐을 때 미리 말하는 것 — 설비 명령이 없는 안의 알림(Activity_2cm)은 뺀다."""
    out = run(xml, changed(COOL, timers={'Event_4b': 'PT10M'}, tasks={'Activity_5nt': report(outcome)}))
    return [(n['where']['id'], n.get('key'), n['reason']) for n in out['notices'] if n['where']['id'] != 'Activity_2cm']


@pytest.mark.parametrize('outcome', ['지연', '정상', '미달', '반려'])
def test_점선_시계의_보고를_끝맺는_결과로_고르면_알리기만_한다고_미리_말한다(run, outcome):
    """「지연」의 설명은 「책임자에게 넘깁니다」인데 점선이면 넘기지 않고 계속 기다린다. 실선으로 그릴 시계를 점선으로 그린 실수(10회차 「약속한 날」)도 등록하기 전에 여기서 보인다."""
    assert side_notes(run, COOL1, outcome) == [('Activity_5nt', 'outcome', f'점선 시계가 울려서 가는 보고라 알리기만 합니다. 「{outcome}」{particle(outcome, "으로")} 골라도 사건을 닫거나 책임자에게 넘기지 않고, '
                                                '「운전원 승인」을 계속 기다립니다. 시계가 울릴 때 끝내려면 그림에서 시계를 실선으로 바꾸세요')]


def test_알리는_결과를_골랐거나_실선_시계거나_본_흐름의_보고면_그_말을_하지_않는다(run):
    assert side_notes(run, COOL1, '승인 지연') == side_notes(run, COOL1, '알림') == [] and side_notes(run, COOL1.replace(' cancelActivity="false"', ''), '지연') == []
    # 알림 길을 따로 끝내지 않고 본 흐름의 「결과 보고」로 이은 그림: 그 보고는 본 흐름의 것이다(두 길이 만난다는 것은 고칠 곳이 말한다)
    joined = make('Process_1', '쿨러 경보 처리', L, [x for x in cool_n if x[1] != 'Event_3e'], [x if x[0] != 'Flow_10' else ('Flow_10', 'Activity_5nt', 'Activity_3rp') for x in cool_f], cool_t, {'Gateway_1a': 'Flow_7'})
    assert side_notes(run, joined, '승인 지연') == [] and any('「결과 보고」에서 본래 길과 다시 만나' in x for x in said(run(joined, changed(COOL, timers={'Event_4b': 'PT10M'}))))


def test_레인에_고른_역할이_승인을_맡고_단계에서_고른_역할이_먼저다(run):
    """전에는 레인에 「구매 담당」을 골라도 승인이 「운전원」에게 갔다."""
    lane = changed(COOL, tasks={'Activity_1ok': {'part': 'task:select-or-reject'}})
    lane['lanes'] = {'Lane_1': '구매 담당'}
    out = run(COOL1, lane)
    assert next(a['role'] for a in ok(out)['activities'] if a['id'] == 'Activity_1ok') == '구매 담당' and out['steps']['Activity_1ok']['role_from'] == 'lane'
    lane['tasks']['Activity_1ok']['role'] = '생산관리자'
    assert run(COOL1, lane)['steps']['Activity_1ok'] == {'role': '생산관리자', 'role_from': 'step'}


def test_내가_만든_교대_에이전트는_내가_그린_그림에도_제공_그림에도_붙는다(run, cat, monkeypatch):
    """11회차: 자기 스킬을 붙인 자기 에이전트를 자기가 그린 교대 그림에 붙여 한 건을 돌린다. 흐름 이름은 판정에 쓰지 않는다 — 전에는 그림이 달라도
    「흐름 구분 이름」을 ShiftHandover 로 적으면 통과하고, 다른 이름이면 막혔다."""
    monkeypatch.setitem(cat, 'agents', cat['agents'] + [{'id': 'agent:u-1', 'name': '내 인계 에이전트', 'goal': '', 'tools': []}])
    mine = changed(SHIFTING, tasks={'A1': {'part': 'handover:task:draft', 'agent': 'agent:u-1'}})
    for did in ('Process_shift', 'ShiftHandover'):
        ok(run(SHIFT, mine, did))
    given = copy.deepcopy(CP.HANDOVER['mapping'])
    for task in given['tasks'].values():
        if task.get('agent'):
            task['agent'] = 'agent:u-1'
    ok(run(CP.HANDOVER['xml'], given, 'ShiftHandover'))


@pytest.mark.parametrize('fields, words', [
    ([], '「설비」(asset) · 「인계할 교대」(shift_label) · 「기준 시각」(as_of) · 「작업 메모」(work_notes) 칸을 시작 칸에 더하세요'),
    (FOUR[:3], '「작업 메모」(work_notes) 칸을 시작 칸에 더하세요'),
    (FOUR + [text('inspector', '점검자')], None),
], ids=['칸 없음', '하나 빠짐', '하나 더'])
def test_교대_그림의_시작_칸이_모자라면_검사가_말하고_더_만든_것은_괜찮다(run, fields, words):
    from procsvc import handover
    out = run(SHIFT, {**SHIFTING, 'start': direct(*fields)})
    if words:
        assert said(out, 'S1') and words in said(out, 'S1')[0] and len(out['problems']) == 1, said(out)
    else:
        ok(out)
        handover.validate_start({'asset': 'HYD-01', 'shift_label': '주간', 'as_of': '2026-12-22T18:00:00+09:00', 'work_notes': '메모', 'inspector': '김'})


@pytest.mark.parametrize('field, words', [
    ({'key': '', 'text': '금액', 'type': 'text'}, '값 이름을 적으세요'), ({'key': 'class', 'type': 'text'}, '「class」는 쓸 수 없는 낱말입니다. 다른 이름을 적으세요'),
    ({'key': '금 액', 'type': 'text'}, '띄어쓰기와 기호를 빼세요'), ({'key': 'approval_x', 'type': 'select', 'items': []}, '고를 값을 적으세요'),
    ({'key': 'approved_by', 'type': 'text'}, '승인할 때 시스템이 넣는 값의 이름입니다'), ({'key': 'memo', 'type': 'text'}, '두 번 있습니다'),
], ids=['이름 없음', '예약된 낱말', '띄어쓰기', '고를 값 없음', '시스템 값', '겹침'])
def test_칸의_문제는_몇_번째_줄인지와_함께_말하고_맞는_줄은_그대로_쓴다(run, field, words):
    out = run(TWO, two(eq('memo', '큼'), text('later'), start=direct(text('memo', '메모'), field)))
    assert [(p['field'], p['row'], p['where']['at']) for p in out['problems']] == [('start.fields', 1, 'S')] and words in said(out)[0], out['problems']


# ---------------------------------------------------------------- 그림의 모양
def test_이어지지_않은_그림은_어디를_이을지_말하고_같은_말을_되풀이하지_않는다(run):
    out = run(make('P', '끊김', L, cool_n, [f for f in cool_f if f[0] != 'Flow_5'], cool_t, {'Gateway_1a': 'Flow_7'}), COOL)
    assert said(out, 'Activity_2cm') == ['나가는 화살표가 없습니다. 다음 단계나 끝 원으로 이으세요'] and said(out, 'Activity_3rp') == ['들어오는 화살표가 없습니다. 앞 단계와 이으세요'], said(out)
    assert len(out['problems']) == 2


def test_다른_풀로_가는_점선_화살표는_빠진다고_알린다(run):
    outside = COOL1.replace('</bpmn:collaboration>', '<bpmn:participant id="P_out" name="공급사" /><bpmn:messageFlow id="MF1" sourceRef="Activity_3rp" targetRef="P_out" /></bpmn:collaboration>')
    out = run(outside, COOL)
    assert out['ok'] and any('다른 풀(「공급사」)과 주고받는 점선 화살표 1개는 그림에만 남고 실행하지 않습니다' in n['reason'] for n in out['notices']), out['notices']


@pytest.mark.parametrize('tag, words', [('subProcess', '한 흐름으로 그리세요'), ('inclusiveGateway', 'O 마름모는 실행하지 않습니다'), ('intermediateCatchEvent', '「시간 대기」 단계로 그리세요')])
def test_실행하지_않는_상자는_대신_그리는_법을_한_번만_말한다(run, tag, words):
    xml = COOL1.replace('<bpmn:serviceTask id="Activity_3rp"', f'<bpmn:{tag} id="Activity_3rp"', 1)
    head, tail = xml.split(f'<bpmn:{tag} id="Activity_3rp"', 1)
    out = run(head + f'<bpmn:{tag} id="Activity_3rp"' + tail.replace('</bpmn:serviceTask>', f'</bpmn:{tag}>', 1), COOL)
    assert len(out['problems']) == 1 and words in said(out)[0], said(out)


# ---------------------------------------------------------------- 말
def test_아무것도_정하지_않은_그림의_고칠_곳에_내부_이름이_새지_않는다(run):
    texts = []
    for xml, m in ((COOL1, {}), (COOL2, {}), (SHIFT, {}), (BUY, {}), (TWO, {}), (fan('exclusiveGateway'), ABC), (COOL1, changed(COOL, tasks={'Activity_1ok': human(text('memo'))}))):
        out = run(xml, m)
        texts += [p['reason'] for p in out['problems'] + out['notices']]
        assert all(p['where']['kind_label'] for p in out['problems'])
    leaked = {t for t in texts if INSIDE.search(t)}
    assert texts and not leaked, leaked


def test_단계_종류마다_이름과_한_줄_설명이_있고_같은_것이_두_이름으로_나오지_않는다(cat):
    parts = {p['key']: p for p in cat['parts']}
    assert B.SELECT_PART not in parts and len({p['title'] for p in cat['parts']}) == len(cat['parts'])
    for p in cat['parts']:
        assert p['title'] and p['desc'].endswith('.') and not INSIDE.search(p['title'] + p['desc'] + (p['needs'] or {}).get('text', '')), p['key']
        assert {f['key'] for f in p['config_fields']} == set(p.get('config') or {}), p['key']
        assert all(f['label'] and f['kind'] and not INSIDE.search(f['label']) for f in p['config_fields']), p['key']
    listed = [k for w in cat['choices']['who'] for k in w['alert']['first'] + w['alert']['more']]
    assert sorted(listed) == sorted(parts) and [k for w in cat['choices']['who'] for k in w['human']['first'] + w['human']['more']].__len__() == len(parts)
    assert set(cat['choices']['shapes']) == set(B.TASK_TYPES)
    assert {'id': 'role:prod-mgr', 'name': '생산관리자'} in cat['notify_roles'] and not any('조장' in r['name'] for r in cat['notify_roles'])
    assert [o['value'] for o in cat['outcomes']] == cat['report_outcomes']


def test_경보의_이름은_화면의_이름표와_같다():
    names = json.loads((WWW / 'names.json').read_text(encoding='utf8'))
    flat = json.dumps(names, ensure_ascii=False)
    for code, name in B.PATTERN_NAMES.items():
        assert f'"pattern:{code.lower().replace("_", "-")}": "{name}"' in flat, (code, name)
