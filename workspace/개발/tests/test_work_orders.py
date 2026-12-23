"""CMMS 작업지시 요청(procsvc/work_orders.py) — 승인한 카드에서 요청을 만들고, 저장한 그 요청만 다시 보내며, 거절은 학생 문장으로."""
import re
from types import SimpleNamespace

import pytest

from procsvc import definition, machine, work_orders as wo
from procsvc.step_errors import StepNeedsPerson

CARD = {'id': 'skill:sop-cool-11', 'sopId': 'SOP-COOL-11', 'name': '팬 최대 운전', 'executable': True,
        'actions': [{'kind': 'command', 'code': 'FAN_SET', 'param': 'fan_pct', 'value': 100}]}
WO_CARD = dict(CARD, id='skill:sop-cool-14', sopId='SOP-COOL-14', name='쿨러 핀 세척',
               actions=[{'kind': 'transaction', 'code': 'WO_CREATE', 'name': '정비 작업지시', 'target': 'sys:cmms', 'value': '야간'}])
LATIN = re.compile(r'[A-Za-z]{4,} [a-z]{3,} [a-z]{3,}')     # 영문 문장(내부 사유)이 학생에게 가지 않는다


@pytest.mark.parametrize('card, value, source', [
    (dict(CARD, component='오일 쿨러'), '오일 쿨러 점검(팬 최대 운전 뒤)', 'process-definition-followup'),
    (CARD, '고장 원인 점검(팬 최대 운전 뒤)', 'process-definition-followup'),
    (dict(CARD, component='오일 쿨러', name='팬 최대 운전(팬 속도 설정 85 %로 바꿈)', reviewed_choice={'parameters': {'fan_pct': 85}, 'reference_name': '팬 최대 운전'}),
     '오일 쿨러 점검(팬 최대 운전 뒤)', 'process-definition-followup'),
    (WO_CARD, '야간', 'approved-action'),
], ids=['명령 카드 뒤 점검', '구성 요소를 모르는 점검', '값을 바꿔 승인한 뒤 점검', '작업지시 카드'])
def test_작업지시_요청은_승인한_카드의_조치_방법과_값으로_만든다(card, value, source):
    item = wo.request_for_option(card)
    assert (item['skill'], item['sop'], item['code'], item['value'], item['source'], item['system']) == \
        (card['id'], card['sopId'], 'WO_CREATE', value, source, 'sys:cmms')


def test_조치_뒤에_남기는_점검_요청은_아무도_정하지_않은_때를_즉시라고_하지_않는다():
    """2026-12-22 사용자: 팬만 돌리고 정비 날짜는 아무도 정하지 않았는데 업무 시스템의 정비 요청이 「팬 최대 운전 · 즉시」로 남았다."""
    item = wo.request_for_option(CARD)
    assert item['window'] == {'undecided': True, 'label': '일정 미정 — 정비 담당자가 정함'}
    assert 'window' not in wo.request_for_option(WO_CARD), '정비를 고른 조치의 때는 승인한 후보가 정한다(등록 단계가 싣는다)'


@pytest.mark.parametrize('card, error', [
    (dict(WO_CARD, actions=WO_CARD['actions'] * 2), '정비 요청 동작이 둘 이상'),
    (dict(CARD, sopId=None), '조치 방법\\(SOP\\)이 없어'),
    (dict(WO_CARD, actions=[dict(WO_CARD['actions'][0], target='sys:erp')]), '정비 시스템\\(CMMS\\)으로만'),
    (dict(CARD, source_id='doc:1', actions=[]), '실행할 동작이 없어'),
], ids=['동작 둘', 'SOP 없음', '대상이 ERP', '원문 절차의 빈 동작'])
def test_작업지시로_낼_수_없는_카드는_학생이_읽는_까닭과_함께_거절한다(card, error):
    """P4-22: 전에는 영문 사유가 학생 화면에서 「내부 오류(ValueError)」가 됐다."""
    with pytest.raises(ValueError, match=error) as caught:
        wo.request_for_option(card)
    assert not LATIN.search(str(caught.value)), str(caught.value)


def _ctx(state, card=CARD):
    inc = machine.Incident(id='inc-1', asset='HYD-01', alert_id='ALT-1', card={'alert': {'pattern': 'COOLER_DEGRADATION'}}, state=state)
    saved = []
    ctx = SimpleNamespace(incidents={'inc-1': inc}, persist=lambda: saved.append(True))
    decision = {'id': 'dec-1', 'asset': 'HYD-01', 'origin': {'incident': 'inc-1'}, 'chosen': card['id'], 'options': [card],
                'approvedBy': 'user:me', 'state': 'APPROVED'}
    return ctx, inc, decision, saved


@pytest.mark.parametrize('state, card, error', [
    ('RESOLVED', CARD, None),
    ('APPROVED_EXECUTING', WO_CARD, None),
    ('ACKED', CARD, None),
    ('AWAITING_ACK', CARD, None),
    ('ESCALATED', CARD, None),
    ('CLOSED', CARD, None),
    ('AWAITING_APPROVAL', WO_CARD, '승인한 뒤에만 냅니다'),
    ('AWAITING_APPROVAL', CARD, '승인한 뒤에만 냅니다'),
    ('REJECTED_BY_OPERATOR', CARD, '승인한 뒤에만 냅니다'),
    ('RESOLVED_WITHOUT_ACTION', CARD, '승인한 뒤에만 냅니다'),
], ids=['명령 뒤 회복 확인', '작업지시만 고른 승인', '명령을 보낸 뒤(효과 확인 전 — 학생이 그린 차례)', '설비의 답을 기다리는 중(명령과 나란히)', '식히지 못함(미달)', '정상 보고 뒤',
        '새 승인을 기다리는 중', '명령 카드의 새 승인을 기다리는 중', '반려', '조치 전 해소'])
def test_작업지시는_승인_뒤에_요청을_저장하고_보낸다(state, card, error):
    ctx, inc, decision, saved = _ctx(state, card)
    item = wo.request_for_option(card)
    if error is None:
        assert wo.prepare(ctx, decision, item) is inc
        assert inc.work_order_request['item'] == item and saved == [True], '부르기 전에 그 요청을 저장한다'
    else:
        with pytest.raises(ValueError, match=error) as caught:
            wo.prepare(ctx, decision, item)
        assert inc.work_order_request is None and not LATIN.search(str(caught.value))


@pytest.mark.parametrize('state', ['PENDING_APPROVAL', 'REJECTED', 'CLOSED_UNAPPROVED'])
def test_사건이_어떤_상태든_지금_승인되지_않은_판단으로는_정비_요청을_내지_않는다(state):
    for incident in definition.TERMINAL | {s for s, *_ in definition.STEPS}:
        ctx, inc, decision, saved = _ctx(incident)
        decision['state'] = state
        with pytest.raises(StepNeedsPerson, match='승인한 뒤에만 냅니다'):
            wo.prepare(ctx, decision, wo.request_for_option(CARD))
        assert inc.work_order_request is None and not saved


def test_다시_보내는_정비_요청은_같은_판단의_같은_안이면_지금_보낼_내용으로_바꿔_적고_다른_안이면_보내지_않는다():
    """포털을 새 판으로 올리면 같은 요청을 적는 꼴(할 일 글 · 때 · 칸)이 달라진다 — 그것을 다른 요청으로 보면 올리기 전에 멈춘 요청을 다시 보낼 길이 없다."""
    ctx, inc, decision, _ = _ctx('RESOLVED')
    item = wo.request_for_option(CARD)
    wo.prepare(ctx, decision, dict(item, value='팬 최대 운전', work_order_only=True))
    assert wo.prepare(ctx, decision, item) is inc and inc.work_order_request['item'] == item, '저장한 요청 = 실제로 보내는 요청'
    other = dict(decision, chosen=WO_CARD['id'], options=[CARD, WO_CARD])
    with pytest.raises(StepNeedsPerson, match='다른 조치로 저장해 둔 정비 요청'):
        wo.prepare(ctx, other, wo.request_for_option(WO_CARD))
    assert inc.work_order_request['item'] == item


@pytest.mark.parametrize('state', ['AWAITING_ACK', 'RE_OBSERVING', 'ESCALATED', 'AWAITING_CLEAR', 'CLOSED'])
def test_영수증은_설비의_답이나_미달처럼_더_중요한_사실을_말하는_상태를_덮지_않는다(state):
    ctx, inc, decision, _ = _ctx(state)
    ctx.audit = lambda *a, **k: None
    item = wo.request_for_option(CARD)
    wo.prepare(ctx, decision, item)
    wo.confirm(ctx, inc, item, {'ok': True, 'ref': 'WO-1', 'detail': '등록'})
    assert inc.state == state and inc.work_order['ref'] == 'WO-1'


def test_승인한_사람이_없는_판단으로는_작업지시를_내지_않는다():
    ctx, inc, decision, _ = _ctx('RESOLVED')
    decision['approvedBy'] = None
    with pytest.raises(ValueError, match='승인한 사람 기록이 없어'):
        wo.prepare(ctx, decision, wo.request_for_option(CARD))


def test_작업지시_영수증은_사건에_적히고_감사_기록을_남긴다():
    ctx, inc, decision, _ = _ctx('RESOLVED')
    item = wo.request_for_option(CARD)
    wo.prepare(ctx, decision, item)
    audits = []
    ctx.audit = lambda *a, **k: audits.append(a[2])
    wo.confirm(ctx, inc, item, {'ok': True, 'ref': 'WO-1', 'detail': '등록'})
    assert inc.state == 'WORK_ORDER_CREATED' and inc.work_order['ref'] == 'WO-1' and inc.approved_by == 'user:me' and audits


def test_작업지시_영수증을_저장하지_못하면_사건은_영수증_전_그대로다():
    from copy import deepcopy
    ctx, inc, decision, _ = _ctx('RESOLVED')
    item = wo.request_for_option(CARD)
    wo.prepare(ctx, decision, item)
    before = deepcopy(inc.__dict__)

    def broken():
        raise OSError('저장소 실패')
    ctx.persist = broken
    with pytest.raises(OSError):
        wo.confirm(ctx, inc, item, {'ok': True, 'ref': 'WO-2', 'detail': '등록'})
    assert inc.__dict__ == before
