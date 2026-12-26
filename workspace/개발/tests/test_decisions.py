"""조치 카드 판단(procsvc/decisions.py) — 승인 대기 → 승인 · 거절, 역할 등급, 한 작업 · 세대 한 판단."""
import copy

import pytest

from procsvc import decisions

ROLES = {'role:operator': {'name': '운전원', 'level': 1}, 'role:supervisor': {'name': '반장', 'level': 2},
         'role:maint-mgr': {'name': '설비보전팀장', 'level': 3}}


def _option(oid, approver='role:operator', feasible=True, **extra):
    return {'id': oid, 'name': f'카드 {oid}', 'sopId': f'sop:{oid}', 'feasible': feasible, 'evaluation_mode': 'execution',
            'execution_checked': True, 'approver': {'id': approver, 'name': ROLES[approver]['name'], 'level': ROLES[approver]['level']},
            'actions': [{'code': 'FAN_SET', 'kind': 'command', 'param': 'fan_pct', 'value': 100, 'target': 'sys:scada'},
                        {'code': 'WO_CREATE', 'kind': 'transaction', 'target': 'sys:cmms'}], **extra}


def _decision(**extra):
    return decisions.new({'id': 'D-1', 'asset': 'HYD-01', 'recommended': 'a', 'roles': ROLES, 'evaluation_mode': 'execution',
                          'execution_checked': True,
                          'options': [_option('a'), _option('b', approver='role:supervisor'), _option('c', feasible=False,
                                      violations=[{'annotation': '재고 부족'}])], **extra})


@pytest.mark.parametrize('option, role, ok', [
    ('a', 'role:operator', True), ('a', 'role:supervisor', True),        # 그 역할 또는 더 높은 역할
    ('b', 'role:operator', False), ('b', 'role:maint-mgr', True),
])
def test_카드의_승인_역할_또는_더_높은_역할만_승인한다(option, role, ok):
    d = _decision()
    if ok:
        plan = decisions.approve(d, option, 'user:x', role, '확인')
        assert d['state'] == 'APPROVED' and d['chosen'] == option and d['override'] is (option != 'a')
        assert plan == {'option': next(o for o in d['options'] if o['id'] == option)}, plan       # 승인은 안을 정할 뿐 — 명령 · 거래는 흐름 단계가 낸다
    else:
        with pytest.raises(PermissionError, match='반장 이상'):
            decisions.approve(d, option, 'user:x', role)
        assert d['state'] == 'PENDING_APPROVAL'


def test_규정상_고를_수_없는_카드는_그_까닭으로_거절한다():
    with pytest.raises(ValueError, match='재고 부족'):
        decisions.approve(_decision(), 'c', 'user:x', 'role:maint-mgr')


@pytest.mark.parametrize('act', [lambda d: decisions.approve(d, 'a', 'user:x', 'role:operator'),
                                 lambda d: decisions.reject(d, 'user:x', '다시')])
def test_이미_처리한_판단은_다시_승인_거절하지_않고_쉬운_말로_말한다(act):
    """P1-10: 전에는 「decision is APPROVED」 같은 영문이 학생에게 갔다."""
    d = _decision()
    decisions.reject(d, 'user:x', '현장 확인')
    with pytest.raises(ValueError, match='이미 반려됐습니다'):
        act(d)


def test_승인_없이_처리_건이_끝나면_판단도_끝나고_그_뒤_승인은_쉬운_말로_거절한다():
    d = _decision()
    decisions.close_unapproved(d, '조치 전 해소')
    assert (d['state'], d['history'][-1]['state'], d['history'][-1]['reason']) == ('CLOSED_UNAPPROVED', 'CLOSED_UNAPPROVED', '조치 전 해소')
    with pytest.raises(ValueError, match='승인이 끝나기 전에 처리 건이 끝났습니다'):
        decisions.approve(d, 'a', 'user:x', 'role:operator')


def _two_people():
    """구매 담당이 승인할 안 둘과, 그 뒤에 구매팀장 승인 단계가 하나 더 있는 판단."""
    roles = {'role:buyer': {'name': '구매 담당', 'level': 2}, 'role:boss': {'name': '구매팀장', 'level': 3}, 'role:op': {'name': '운전원', 'level': 1}}
    options = [{'id': i, 'name': i, 'feasible': True, 'approver': {'id': 'role:buyer', 'name': '구매 담당', 'level': 2}, 'actions': [],
                'evaluation_mode': 'execution', 'execution_checked': True} for i in ('a', 'b')]
    return decisions.new({'id': 'D-2', 'recommended': 'a', 'roles': roles, 'options': options, 'evaluation_mode': 'execution', 'execution_checked': True})


BOSS = {'todo': 'w-2', 'name': '구매팀장 승인', 'role': 'role:boss', 'role_name': '구매팀장'}


def test_승인은_단계마다_하나씩_남고_다음_승인이_있는_동안_판단은_승인_대기다():
    d = _two_people()
    decisions.approve(d, 'b', 'user:x', 'role:buyer', '납기', step={'todo': 'w-1', 'name': '구매 담당 승인', 'role': 'role:buyer'})
    assert d['state'] == 'APPROVED'
    decisions.await_next(d, BOSS)
    assert d['state'] == 'PENDING_APPROVAL' and [decisions.approver_roles(d, o) for o in d['options']] == [[], ['role:boss']]
    with pytest.raises(ValueError, match='앞에서 승인한 안은 「b」입니다'):
        decisions.approve(d, 'a', 'user:x', 'role:boss', step=BOSS)
    with pytest.raises(PermissionError, match='이 승인은 구매팀장 이상의 역할이 합니다'):
        decisions.approve(d, 'b', 'user:x', 'role:buyer', step=BOSS)
    decisions.approve(d, 'b', 'user:y', 'role:boss', '예산 확인', step=BOSS)
    assert d['state'] == 'APPROVED' and [(a['todo'], a['role'], a['reason']) for a in d['approvals']] == [
        ('w-1', 'role:buyer', '납기'), ('w-2', 'role:boss', '예산 확인')]
    assert (d['approvedBy'], d['approvedRole']) == ('user:x', 'role:buyer'), '안을 고른 사람은 첫 승인자다'


def test_다음_승인자가_반려하면_앞_승인은_이력으로_남고_판단은_반려다():
    d = _two_people()
    decisions.approve(d, 'a', 'user:x', 'role:buyer', step={'todo': 'w-1', 'role': 'role:buyer'})
    decisions.await_next(d, BOSS)
    assert decisions.may_reject(d, 'role:boss', BOSS) and not decisions.may_reject(d, 'role:buyer', BOSS)
    decisions.reject(d, 'user:y', '예산 없음', role='role:boss', step=BOSS)
    assert d['state'] == 'REJECTED' and d['rejected']['role'] == 'role:boss' and len(d['approvals']) == 1
    with pytest.raises(ValueError, match='이미 반려됐습니다'):
        decisions.approve(d, 'a', 'user:y', 'role:boss', step=BOSS)


def test_흐름이_더_높은_역할에게_맡긴_첫_승인은_그_역할이_한다():
    with pytest.raises(PermissionError, match='구매팀장 이상'):
        decisions.approve(_two_people(), 'a', 'user:x', 'role:buyer', step=BOSS)


def test_같은_판단의_승인으로_돌아오면_앞_승인을_이력으로_옮기고_다시_고르게_한다():
    d = _two_people()
    decisions.approve(d, 'a', 'user:x', 'role:buyer')
    assert decisions.reissue(d, {d['id']: d}) is None and decisions.ask_again(d)
    assert (d['state'], d['chosen'], d['approvals'], len(d['past_approvals'])) == ('PENDING_APPROVAL', None, [], 1)
    decisions.approve(d, 'b', 'user:x', 'role:buyer')
    assert d['chosen'] == 'b'


def test_거래를_이미_낸_판단은_열지_않고_같은_안을_새_번호로_다시_묻는다():
    """업무 시스템은 한 판단의 같은 거래를 한 번만 받는다 — 같은 번호로 다시 물으면 둘째 발주 · 정비 요청이 거절된다."""
    d = _two_people()
    decisions.approve(d, 'a', 'user:x', 'role:buyer')
    d['executions'] = [{'ref': 'PR-1'}]
    before = {k: d[k] for k in ('state', 'chosen', 'executions')}
    assert not decisions.ask_again(d)
    book = {d['id']: d}
    again = decisions.reissue(d, book)
    assert (again['id'], again['state'], again['chosen'], again['approvals'], again['executions']) == (d['id'] + '-2', 'PENDING_APPROVAL', None, [], [])
    assert again['options'] == d['options'] and {k: d[k] for k in before} == before and len(d['approvals']) == 1
    book[again['id']] = again
    assert decisions.reissue(d, book) is again                      # 도중에 끊겨 다시 불려도 하나
    decisions.approve(again, 'b', 'user:x', 'role:buyer')
    again['executions'] = [{'ref': 'PR-2'}]
    assert decisions.reissue(again, book)['id'] == d['id'] + '-3'


@pytest.mark.parametrize('sent', [False, True], ids=['낸 거래 없음', '정비 요청을 냄'])
def test_값을_바꿔_승인한_판단으로_돌아오면_바꾼_안_하나가_아니라_처음의_안을_모두_다시_고른다(sent):
    """2026-12-23 진짜 서버: 팬 80 %로 바꿔 승인한 뒤 미달로 되돌아온 승인 화면이 고를 안 없이 「을(를) 승인할까요?」로 비어 있었다."""
    first = _two_people()
    changed = dict(copy.deepcopy(first), options=[dict(first['options'][0], name='바꾼 안')], original_decision=copy.deepcopy(first), review_id='REV-1')
    decisions.approve(changed, 'a', 'user:x', 'role:buyer')
    if sent:
        changed['executions'] = [{'ref': 'WO-1'}]
        again = decisions.reissue(changed, {changed['id']: changed})
    else:
        again = changed
        assert decisions.ask_again(again) and len(again['past_approvals']) == 1 and again['id'] == first['id'] and len(again['history']) > 1
    assert (again['options'], again['state'], again['approvals'], again['chosen']) == (first['options'], 'PENDING_APPROVAL', [], None)
    assert 'original_decision' not in again and 'review_id' not in again


@pytest.mark.parametrize('option, fan_pct, first_now, said', [
    ('a', None, None, 'as_proposed'), ('b', None, None, 'other'),
    ('a', 70, 'b', 'tuned'), ('a', 95, 'a', 'tuned'), ('a', 80, 'a', 'tuned'),      # 바꾼 값으로 다시 매긴 순위에서 밀리든 그대로 1등이든, 사람은 추천안을 골라 값을 바꿨다
    ('a', 100, 'b', 'as_proposed'),                            # 값은 그대로 두고 예측만 다시 보는 사이 순위가 바뀌었다
    ('b', 70, 'b', 'other'),                                   # 다른 안의 값을 바꿨더니 다시 매긴 순위에서 1등이 됐다
])
def test_추천을_따랐는지는_사람이_보고_고른_처음_추천과_견준다(option, fan_pct, first_now, said):
    """2026-12-26 9회차: 추천받은 팬 100 %를 70 %로 바꿔 승인했더니, 다시 매긴 순위에서 1등이 된 다른 안이 「추천」으로 기록돼 화면이 「추천안 그대로」라고 했다가 몇 초 뒤 「추천안 대신 골라」라고 했다.
    둘 다 사실이 아니다. 바꾼 값으로 다시 매긴 순위는 사람이 승인할 때 본 적이 없다. 값도 AI 가 낸 안의 값과 견준다 — 승인을 기다리는 동안 문서의 값이 바뀔 수 있다(여기서는 80)."""
    d = _decision()
    if fan_pct is not None:                                    # 값을 바꿔 다시 본 판단에는 그 안 하나만 남고, 처음 판단은 original_decision 에 있다(decision_reviews)
        card = next(o for o in d['options'] if o['id'] == option)
        at = lambda v: [dict(a, value=v) if a.get('param') == 'fan_pct' else a for a in card['actions']]      # noqa: E731
        d = dict(copy.deepcopy(d), recommended=first_now, original_decision=copy.deepcopy(d),
                 options=[dict(card, actions=at(float(fan_pct)), reviewed_choice={'parameters': {'fan_pct': float(fan_pct)}, 'reference_name': card['name'], 'reference_actions': at(80)})])
    plan = decisions.approve(d, option, 'user:x', 'role:maint-mgr')
    assert decisions.choice(d, plan['option']) == said and d['override'] is (said != 'as_proposed')


def test_추천이_없던_판단과_앞사람이_고른_안을_이어_승인한_사람에게는_추천을_따랐는지를_말하지_않는다():
    d = _decision(recommended=None)
    assert decisions.choice(d, decisions.approve(d, 'a', 'user:x', 'role:operator')['option']) is None
    d = _two_people()
    assert decisions.choice(d, decisions.approve(d, 'b', 'user:x', 'role:buyer')['option']) == 'other'       # 안을 고른 사람
    decisions.await_next(d, BOSS)
    assert decisions.choice(d, decisions.approve(d, 'b', 'user:y', 'role:boss', step=BOSS)['option']) is None and d['override'] is True


def test_없는_카드를_고르면_판단과_카드_id_를_말한다():
    with pytest.raises(ValueError, match='D-1.*zz'):
        decisions.approve(_decision(), 'zz', 'user:x', 'role:operator')


def test_거절은_실행_준비와_상관없이_승인할_역할이면_한다():
    """모든 카드가 제외된 판단도 승인할 역할이 닫을 수 있다(2026-10-23 B 가 승인 단계에서 멈춘 것)."""
    d = _decision()
    assert decisions.holds_approver_role(d, d['options'][2], 'role:operator')
    assert not decisions.may_approve(d, dict(d['options'][0], execution_checked=False), 'role:operator')


@pytest.mark.parametrize('origin, scope', [
    ({'process_scope': {'tenant': 'hyd', 'instance': 'p', 'workitem': 'w', 'generation': 1, 'version': '1'}}, ('hyd', 'p', 'w', 1, '1')),
    ({'process_scope': {'tenant': 'hyd'}}, None),          # 작업이 없으면 범위가 아니다
    ({}, None),
])
def test_한_작업_세대는_판단_하나를_가진다(origin, scope):
    assert decisions.submission_scope({'origin': origin}) == scope


@pytest.mark.parametrize('option, roles', [
    ('a', ['role:operator', 'role:supervisor', 'role:maint-mgr']),       # 운전원 안 — 그 역할과 더 높은 역할 모두
    ('b', ['role:supervisor', 'role:maint-mgr']),                       # 반장 안 — 운전원은 빠진다
])
def test_안마다_승인할_수_있는_역할은_역할_등급_규칙으로_서버가_정한다(option, roles):
    """W1-11 · W1-25: 전에는 화면이 같은 규칙의 사본(instances.js signs)으로 단추를 껐다 — 서버가 이 목록을 실어 사본을 지운다."""
    d = _decision()
    opt = next(o for o in d['options'] if o['id'] == option)
    assert decisions.approver_roles(d, opt) == roles
    assert all(decisions.holds_approver_role(d, opt, r) == (r in roles) for r in ROLES)
