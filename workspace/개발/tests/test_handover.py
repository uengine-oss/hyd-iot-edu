"""교대 인수인계 계약(procsvc/handover.py) — 시작 입력 · 인계안 네 영역 · 근거 번호 · 인계자/인수자 선택."""
import pytest

from procsvc import handover as h

START = {'asset': 'HYD-01', 'shift_label': '야간 → 주간', 'as_of': '2026-10-30T06:00:00+09:00', 'work_notes': '쿨러 정비 완료라고 전달받음'}


@pytest.mark.parametrize('values, error', [
    (START, None),
    (dict(START, asset='아무 설비'), '「아무 설비」는 없는 설비입니다'),
    (dict(START, inspector='김 대리'), None),           # 학생이 시작 칸을 더 만든 흐름 — 그 칸은 흐름의 시작 폼이 본다
    ({k: v for k, v in START.items() if k != 'work_notes'}, '작업 메모를 적으세요'),
    (dict(START, shift_label='  '), '인계할 교대를 적으세요'),
    (dict(START, work_notes='가' * 4001), '작업 메모는 4,000자까지 적습니다'),
    (dict(START, as_of='2026-10-30T06:00:00'), '기준 시각을 읽을 수 없습니다'),
    (dict(START, as_of='어제 밤'), '기준 시각을 읽을 수 없습니다'),
], ids=['정상', '없는 설비', '더 만든 칸', '빠진 칸', '빈 교대 이름', '메모 4001자', '시간대 없음', '시각 아님'])
def test_인수인계_시작은_있는_설비와_시간대가_있는_기준시각만_받는다(values, error):
    """P4-23: 전에는 설비 칸이 아무 글이나 받아 없는 설비로 인계안을 만들었다(AI 호출 낭비)."""
    if error is None:
        h.validate_start(values)
    else:
        with pytest.raises(ValueError, match=error):
            h.validate_start(values)


def _check(area, state='observed', refs=(0,)):
    return {'area': area, 'state': state, 'finding': '확인한 것', 'next_action': '다음 근무자가 볼 것', 'evidence_indices': list(refs)}


EVIDENCE = [{'tool': 'enterprise/query', 'query': {'sql': 'select 1'}, 'result': '1행'}]
DRAFT = {'handover_summary': '요약', 'evidence': EVIDENCE,
         'checks': [_check('equipment'), _check('work_orders'), _check('parts'), _check('work_notes', refs=())]}


def _draft(**changes):
    return dict(DRAFT, **changes)


@pytest.mark.parametrize('output, error', [
    (DRAFT, None),
    (_draft(text='전송 글', cliagents_session_id='s1'), None),
    (_draft(extra=1), 'handover_summary·checks·evidence만'),
    (_draft(checks=DRAFT['checks'][:3]), '각각 한 번씩'),
    (_draft(checks=DRAFT['checks'][:3] + [_check('equipment')]), '각각 한 번씩'),
    (_draft(checks=DRAFT['checks'][:3] + [_check('work_notes', state='done')]), 'work_notes 항목의 state에는 .*"observed"\\(확인함\\).*지금 적은 것: .done'),
    (_draft(checks=DRAFT['checks'][:3] + [_check('work_notes', state=['observed'])]), 'work_notes 항목의 state에는'),
    (_draft(checks=[_check('equipment', refs=(5,))] + DRAFT['checks'][1:]), '유효한 번호'),
    (_draft(checks=[_check('equipment', refs=())] + DRAFT['checks'][1:]), '확인 필요\\(needs_check\\)로'),
    (_draft(checks=[_check('equipment', state='needs_check', refs=())] + DRAFT['checks'][1:]), None),
    (_draft(evidence=EVIDENCE * 41), '40개 이하'),
], ids=['정상', '전송 칸은 무시', '모르는 칸', '영역 셋', '영역 겹침', '모르는 상태', '글이 아닌 상태', '없는 근거 번호', '근거 없이 확인됨', '근거 없으면 확인 필요', '근거 41개'])
def test_인계안은_네_영역을_한_번씩_근거_번호와_함께_낸다(output, error):
    form = {'contract': h.DRAFT}
    if error is None:
        h.validate_result(form, {}, output)
    else:
        with pytest.raises(ValueError, match=error):
            h.validate_result(form, {}, output)


FORM = {'contract': h.DRAFT}


def _labelled(area, state='확인함'):
    return _draft(checks=[dict(c, area=a, state=state) for c, a in zip(DRAFT['checks'], area)])


@pytest.mark.parametrize('area, state', [
    (('설비 상태', '정비 요청', '부품 · 재고', '작업 메모'), '확인함'),
    (('설비 상태', '정비 요청', '부품과 재고', '작업 메모'), '확인함'),
    (('설비', '작업지시', '부품', '작업메모'), 'observed'),
    ([f'"{key}"({names[0]})' for key, names in h.AREAS.items()], '"observed"(확인함)'),
    ([f'{key}({names[0]})' for key, names in h.AREAS.items()], '확인함(observed)'),
], ids=['화면의 이름', '학생 스킬이 부르는 이름', '2026-12-26 실제 AI 가 적은 이름', '지시가 보인 글자 그대로', '따옴표만 뺀 것'])
def test_이름표_자리에_뜻을_적거나_둘을_함께_적어도_같은_항목으로_읽는다(area, state):
    """학생이 스킬에 「영어를 쓰지 마」라고만 적어도 AI 는 이름표까지 한국어로 적는다. 돌려보내는 글이 「설비·열린 작업지시·부품·작업 메모를 각각 한 번씩 확인하세요」뿐이라 AI 는 맞게
    적은 줄 알고 세 번 다 같은 데서 틀리고 멈췄다(2026-12-26 11회차, 실제 AI)."""
    wrote = _labelled(area, state)
    got = h.tidy(FORM, wrote)
    h.validate_result(FORM, {}, got)
    assert [c['area'] for c in got['checks']] == list(h.AREAS) and {c['state'] for c in got['checks']} == {'observed'}
    assert wrote['checks'][0]['area'] == area[0], '낸 결과 자체는 바꾸지 않는다'
    assert h.tidy({'contract': h.SENDER}, wrote) is wrote


def test_모르는_이름표는_짐작하지_않고_무엇을_글자_그대로_적어야_하는지와_지금_적은_것을_말한다():
    with pytest.raises(ValueError) as caught:
        h.validate_result(FORM, {}, h.tidy(FORM, _labelled(('설비', '정비', '부품', '작업 메모'))))
    said = str(caught.value)
    assert all(f'"{key}"' in said for key in h.AREAS) and '글자 그대로' in said and '"정비"' in said, said


@pytest.mark.parametrize('wrote, reads', [
    ('정비는 2026-12-26T14:06:07.422059Z에 잡혀 있고', '정비는 12-26 23:06에 잡혀 있고'),
    ('2026-12-26 14:50:08 UTC에', '12-26 23:50에'), ('2026-12-26 14:50:08 UTC(23:50 KST)이고', '12-26 23:50이고'),                          # 같은 시각을 괄호에 다시 적은 것까지 한 덩어리
    ('관측은 2026-12-26T06:54:18Z ~ 2026-12-26T06:54:27Z(UTC)입니다', '관측은 12-26 15:54 ~ 12-26 15:54입니다'),
    ('2026-12-26T17:10:07+00:00부터', '12-27 02:10부터'),                                   # 자정을 넘긴다
    ('2026-12-26T23:06:07+09:00부터', '12-26 23:06부터'),
    ('최근 5분 관측(15:53~15:58 KST)', '최근 5분 관측(15:53~15:58)'),
    ('야간 정비 시간 12-26 23:06', '야간 정비 시간 12-26 23:06'),
    ('2026-12-26T14:06:07(시간대 없음), 2026-13-45T99:00:00Z, 05:06 UTC', '2026-12-26T14:06:07(시간대 없음), 2026-13-45T99:00:00Z, 05:06 UTC'),      # 모르는 것은 지어 바꾸지 않는다
])
def test_사람이_읽는_칸의_세계_표준시는_한국_시각으로_바꾸고_근거의_원문은_그대로_둔다(wrote, reads):
    """아홉 시간을 더하는 일을 AI 에게 맡기면, 자정을 넘기는 시각을 틀려도 아무도 모른다."""
    evidence = [dict(EVIDENCE[0], result=wrote)]
    got = h.tidy(FORM, dict(_draft(evidence=evidence), handover_summary=wrote, checks=[dict(DRAFT['checks'][0], finding=wrote, next_action=wrote)]))
    assert (got['handover_summary'], got['checks'][0]['finding'], got['checks'][0]['next_action']) == (reads,) * 3 and got['evidence'] == evidence
    assert h.tidy(FORM, got) == got


def test_꼴이_틀린_결과는_정리하다_넘어지지_않고_검사가_까닭을_말한다():
    for broken in ({'handover_summary': None, 'checks': '글'}, {'handover_summary': 3, 'checks': [None, {'area': ['equipment'], 'state': {}}], 'evidence': []}):
        assert h.raw_words(broken) == {}
        with pytest.raises(ValueError):
            h.validate_result(FORM, {}, h.tidy(FORM, broken))


def test_사람이_읽는_칸에_남은_표와_열_이름만_짚고_사람이_찾아볼_번호는_짚지_않는다():
    finding = ('야간 정비 시간 12-26 23:06(window_id는 MW-HYD-02-N-202612261406, window_starts_at 2026-12-26T14:06:07.422059Z)입니다. ent.assets와 mcp__enterprise__query로 봤고 '
               '절차는 skill:sop-hi-01, 최근 관측은 06:58 UTC입니다.')
    plain = ('정비 요청 WO-1226-0B7F67DD200F와 발주 PR-1226-CDA36BDB90F8, 부품 P-PMP-SEAL, 절차 SOP-PM-22, HYD-02, A정밀, B-OEM, 승인 공급사(AVL), 유온(TS1) 48 ℃, 유량 9.0 l/min, '
             '12-26 23:06, 2026-12-26T14:06:07Z, 우리 시스템의 wo_1023과 pump_01, 첨부 daily_report.xlsx')
    assert h.raw_words(_draft(checks=[dict(_check('equipment'), finding=finding)])) == {('equipment', 'finding'): [
        'window_id', 'MW-HYD-02-N-202612261406', 'window_starts_at', 'ent.assets', 'mcp__enterprise__query', 'skill:sop-hi-01', '06:58 UTC']}
    assert h.raw_words({'handover_summary': plain, 'checks': [{'finding': plain, 'next_action': plain}], 'evidence': [{'query': finding}]}) == {}, '근거에는 원문이 그대로 있어야 한다'


def test_다시_받은_글은_짚은_자리에만_끼우고_다른_글과_근거와_상태는_처음_것을_지킨다():
    """글을 다듬어 달라고 했을 때 AI 가 근거를 줄이거나, 「기록이 서로 다름」을 「확인함」으로 바꾸거나, 한 줄씩 나눠 적은 메모를 한 덩어리로 뭉쳐 내도 형식 검사는 그것을 잡지 못한다."""
    memo = '메모 1 맞다\n메모 2 다르다\n메모 3 확인하지 못했다'
    first = _draft(handover_summary='정비는 window_label에', checks=[dict(_check('equipment', state='conflict'), next_action='on_hand를 다시 봅니다')] + DRAFT['checks'][1:3]
                   + [dict(DRAFT['checks'][3], finding=memo)])
    places = h.raw_words(first)
    assert set(places) == {('', 'handover_summary'), ('equipment', 'next_action')}
    again = {'handover_summary': '새 요약', 'evidence': [], 'checks': [{'area': names[0], 'state': 'observed', 'finding': '뭉친 글', 'next_action': '새 할 일', 'evidence_indices': []}
                                                                    for names in reversed(h.AREAS.values())]}
    got = h.with_wording(first, again, places)
    assert got == dict(first, handover_summary='새 요약', checks=[dict(first['checks'][0], next_action='새 할 일'), *first['checks'][1:]])
    assert h.with_wording(first, {'handover_summary': '새 요약', 'checks': [{'area': 'equipment', 'next_action': '새 할 일'}]}, places) == got, '부탁한 자리만 와도 된다'
    for lacking in ({'handover_summary': '새 요약'}, dict(again, handover_summary=' '), {'checks': '글'}, {}):
        with pytest.raises(ValueError, match='다시 달라고 한 글'):
            h.with_wording(first, lacking, places)


@pytest.mark.parametrize('contract, output, error', [
    (h.SENDER, {'sender_decision': 'approve', 'sender_notes': '확인함'}, None),
    (h.SENDER, {'sender_decision': 'confirm', 'sender_notes': '확인함'}, '검토 결과를 다시 고르세요'),
    (h.RECEIVER, {'receiver_decision': 'confirm', 'receiver_notes': '받음', 'communication_only': True}, None),
    (h.RECEIVER, {'receiver_decision': 'confirm', 'receiver_notes': '받음'}, '설비 조치 · 발주 · 정비를 끝냈다는 뜻이 아님'),
    (h.RECEIVER, {'receiver_decision': 'revise', 'receiver_notes': ' '}, '보완 · 반려하는 까닭을 적으세요'),
], ids=['인계자 승인', '인계자에게 없는 선택', '인수 확인', '전달만이라는 확인 없음', '빈 보완 사유'])
def test_인계자와_인수자의_선택은_정해진_값과_사유만_받는다(contract, output, error):
    if error is None:
        h.validate_result({'contract': contract}, {}, output)
    else:
        with pytest.raises(ValueError, match=error):
            h.validate_result({'contract': contract}, {}, output)


@pytest.mark.parametrize('contract, optional', [(h.DRAFT, {'sender_notes', 'receiver_notes'}), (h.SENDER, {'receiver_notes'}),
                                                (h.RECEIVER, set()), (None, set())],
                         ids=['인계안 작성', '인계자 검토', '인수자 확인', '다른 폼'])
def test_보완_메모는_그_단계가_받을_때만_선택_입력이다(contract, optional):
    assert h.optional_inputs({'contract': contract}) == optional


def _tool_events(row, calls):
    """워커가 남기는 도구 호출 기록(시작 · 끝 한 쌍씩) — 인자와 응답 전체가 기록 안에 있다."""
    events = []
    for n, (tool, arguments) in enumerate(calls):
        common = {'job_id': 'run-1', 'todo_id': row['id'], 'proc_inst_id': row['proc_inst_id'], 'crew_type': 'agent'}
        events += [dict(common, event_type='tool_usage_started', data={'tool': tool, 'tool_use_id': f'u-{n}', 'input': arguments}),
                   dict(common, event_type='tool_usage_finished', data={'tool': tool, 'tool_use_id': f'u-{n}', 'output': {'result': 'ok'}})]
    return events


def test_돌려보내는_글은_맞지_않는_근거와_그_도구를_실제로_부른_인자를_짚는다(course):
    """2026-11-23 실습 17: 근거 14개 중 하나가 실제 호출에 없는 인자(offset 0)를 적어 돌려보내졌는데, 글이 어느 근거인지 말하지 않아 AI가
    차례마다 모든 조회를 다시 하고 같은 곳을 또 틀렸다(세 번째 차례가 한 번 실행의 입력 한도에 닿음). 실제 DB 의 호출 기록으로 판정한다."""
    from conftest import start_handover
    start_handover(course.rt)
    [row] = course.rt.repo.fetch_pending_task('cliagents', 'test-worker:trace', tenant_id='hyd')
    catalog = 'mcp__enterprise__describe_catalog'
    course.rt.repo.record_events(_tool_events(row, [
        (catalog, {'limit': 20, 'table': 'ent.work_orders'}),
        (catalog, {'limit': 20, 'table': 'ent.purchase_requests'}),
        ('mcp__enterprise__query', {'sql': 'select 1'}),
        ('mcp__hyd-dmn__inputs', {}),
    ]))
    form = {'contract': h.DRAFT}
    right = [{'tool': 'enterprise/query', 'query': {'sql': 'select 1'}, 'result': '1행'},
             {'tool': catalog, 'query': {'table': 'ent.purchase_requests', 'limit': 20}, 'result': '열 목록'}]
    h.validate_trace(course.rt.repo, row, form, _draft(evidence=right))          # 인자가 실제 호출과 같으면(열쇠 순서는 무관) 통과
    dotted = [dict(e, tool=name) for e, name in zip(right, ('enterprise.query', 'enterprise.describe_catalog'))]
    h.validate_trace(course.rt.repo, row, form, _draft(evidence=dotted))         # 서버.도구로 적어도 같은 도구다 — 근거 15개가 모두 이 꼴이라 한 번 돌려보내졌다(2026-12-26)
    kept, changes = h.reconcile_trace(course.rt.repo, row, form, _draft(evidence=dotted))
    assert [e['tool'] for e in kept['evidence']] == ['enterprise/query', 'enterprise/describe_catalog'] and changes == []      # 저장하는 것은 실제로 부른 이름 — 적은 글자 그대로면 화면이 「도구 이름 없음」이라고 한다
    assert [e['tool'] for e in dotted] == ['enterprise.query', 'enterprise.describe_catalog']                                   # AI 가 낸 원래 결과는 고치지 않는다
    wrong = [right[0], dict(right[1], query={'table': 'ent.purchase_requests', 'offset': 0, 'limit': 20}),
             {'tool': 'mcp__hyd-dmn__timeseries_query', 'query': {'sql': 'select 2'}, 'result': '없음'}]
    with pytest.raises(ValueError) as caught:
        h.validate_trace(course.rt.repo, row, form, _draft(evidence=wrong))
    text = str(caught.value)
    assert '맞지 않는 근거 2개' in text and 'evidence[0]' not in text
    # 틀린 근거의 번호 · 적은 인자와, 그 도구를 이 작업에서 실제로 부른 인자(옮겨 적으면 통과하는 값)
    assert 'evidence[1] enterprise/describe_catalog 에 적은 query {"limit": 20, "offset": 0, "table": "ent.purchase_requests"}' in text
    assert '성공적으로 부른 인자: {"limit": 20, "table": "ent.work_orders"} · {"limit": 20, "table": "ent.purchase_requests"})' in text
    # 그 이름의 도구를 부른 적이 없으면 인자가 아니라 이름을 고치게, 실제로 부른 도구를 보인다
    assert 'evidence[2] hyd-dmn/timeseries_query' in text and '성공한 도구: enterprise/describe_catalog · enterprise/query · hyd-dmn/inputs)' in text
