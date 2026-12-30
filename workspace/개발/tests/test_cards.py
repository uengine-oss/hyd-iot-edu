"""조치 카드 판단의 순수 계산(it/agent/agentsvc/cards.py) — 정비 시점 · 생산 영향 · 읽을 판단 변수 · 설명 문장.

카드 모양은 지식 그래프 t3_skills 행 그대로(수업 지식 HM-8 의 SOP-COOL-11~14, PM-02 의 SOP-PM-12)."""
import re

import pytest

from agentsvc import cards

CMD = 'command'
COOL = {
    'skill:sop-cool-11': {'skillId': 'skill:sop-cool-11', 'sopId': 'SOP-COOL-11', 'name': '팬 최대 운전', 'kind': 'control', 'relation': 'MITIGATED_BY',
                          'actions': [{'code': 'FAN_SET', 'kind': CMD, 'value': 100}]},
    'skill:sop-cool-13': {'skillId': 'skill:sop-cool-13', 'sopId': 'SOP-COOL-13', 'name': '부하 70 %와 야간 핀 세척', 'kind': 'control',
                          'relation': 'MITIGATED_BY',
                          'steps': [{'order': 1, 'text': '부하를 70 %로 내리고 야간 예정된 정비 시간에 쿨러 핀을 세척한다.'}], 'actions': [{'code': 'LOAD_SET', 'kind': CMD, 'value': 70},
                                                                   {'code': 'WO_CREATE', 'kind': 'transaction', 'value': 'SOP-COOL-14'}]},
    'skill:sop-cool-14': {'skillId': 'skill:sop-cool-14', 'sopId': 'SOP-COOL-14', 'name': '쿨러 핀 세척', 'kind': 'work_order', 'relation': 'REMEDIED_BY',
                          'addresses': ['cause:cooler-fin-fouling'],
                          'steps': [{'order': 1, 'text': '설비를 정지하고 전원을 차단한 뒤 잠금(LOTO)을 건다.'}, {'order': 2, 'text': '핀을 세척한다.'}],
                          'actions': [{'code': 'WO_CREATE', 'kind': 'transaction', 'value': 'SOP-COOL-14'}]},
    'skill:sop-cool-15': {'skillId': 'skill:sop-cool-15', 'sopId': 'SOP-COOL-15', 'name': '캐비닛 환기 보강', 'kind': 'work_order', 'relation': 'REMEDIED_BY',
                          'steps': [{'order': 1, 'text': '캐비닛 흡기 필터를 청소한다.'}, {'order': 2, 'text': '배기 팬이 도는지 확인한다.'}],
                          'actions': [{'code': 'WO_CREATE', 'kind': 'transaction', 'value': 'SOP-COOL-15'}]},
    'skill:pm-stop': {'skillId': 'skill:pm-stop', 'sopId': 'SOP-PM-X', 'name': '정지 명령 뒤 정비', 'kind': 'work_order',
                      'actions': [{'code': 'STOP', 'kind': CMD}, {'code': 'WO_CREATE', 'kind': 'transaction', 'value': 'SOP-PM-X'}]},
}
NIGHT = {'id': 'MW-HYD-01-N-202610301510', 'starts_at': '2026-10-30T15:10:00+00:00', 'name': '이번 예정된 정비 시간'}
WINDOWS = {'hours_at_next_window': NIGHT}
UNDECIDED = {'undecided': True, 'name': '정지 여부 미확인 · 시기 미정', 'label': '일정 미정 — 정비 담당자가 정함'}


@pytest.mark.parametrize('sid, windows, expect', [
    ('skill:sop-cool-11', WINDOWS, None),
    ('skill:sop-cool-13', WINDOWS, dict(NIGHT, basis='hours_at_next_window')),
    ('skill:sop-cool-13', {}, None),
    ('skill:sop-cool-14', WINDOWS, dict(cards.IMMEDIATE, said='설비를 정지하고 전원을 차단한 뒤 잠금(LOTO)을 건다.')),
    ('skill:sop-cool-14', None, dict(cards.IMMEDIATE, said='설비를 정지하고 전원을 차단한 뒤 잠금(LOTO)을 건다.')),
    ('skill:sop-cool-15', WINDOWS, UNDECIDED),
    ('skill:pm-stop', WINDOWS, {'immediate': True, 'label': '즉시', 'name': '설비 정지 명령 뒤 즉시 정비'}),
], ids=['명령만(팬) — 정비 없음', '완화 + 작업지시 → 다음 예정된 정비 시간', '완화 + 작업지시인데 창을 모름 → 지어내지 않음',
        '원문이 정지하고 한다는 작업 → 지금 정지하고 시행', '창이 없어도 즉시', '원문에 정지도 때도 없음 → 미정', '정지 명령 + 작업지시 → 즉시'])
def test_카드의_정비_시점은_조치의_모양과_예정된_정비_시간에서_한_곳이_정한다(sid, windows, expect):
    assert cards.option_window([], sid, COOL[sid], windows) == expect


@pytest.mark.parametrize('text, kind', [
    ('설비를 정지하고 잠금(LOTO)을 건다.', 'immediate'),
    ('생산 중인 오더를 멈추고 설비를 정지한다.', 'immediate'),
    ('펌프를 끈 뒤 필터를 교체한다.', 'immediate'),
    ('다음 정기 점검 때 필터를 교체한다.', 'window'),
    ('야간 예정된 정비 시간에 핀을 세척한다.', 'window'),
    ('진동이 크면 설비를 정지하고 점검한다.', 'undecided'),
    ('설비를 정지하지 않고 시료를 채취한다.', 'undecided'),
    ('정지 시간은 3시간으로 본다.', 'undecided'),
    ('작동유 시료를 채취해 분석을 맡긴다.', 'undecided'),
    ('오일 온도를 확인하고 기록한다.', 'undecided'),
], ids=['정지하고', '오더를 멈추고', '끈 뒤', '다음 정기 점검 때', '야간 정비 시간에', '조건이 붙은 정지', '정지하지 않고', '정지 시간이라는 이름', '시료 채취', '확인'])
def test_정비를_세우고_하는지_언제_하는지는_원문_단계_글에_적힌_것만_읽는다(text, kind):
    """2026-12-22 찾음: 정비 요청만 내는 조치는 모두 「즉시 (지금 정지하고 시행)」이 됐다 — 원문에 정지도 때도 없는 「시료 채취」까지 설비를 세운 것으로 예측 ·
    생산 · 순위를 계산하고 업무 시스템에 「즉시」로 등록했다."""
    skill = dict(COOL['skill:sop-cool-15'], steps=[{'order': 1, 'text': text}])
    got = cards.option_window([], 'skill:x', skill, WINDOWS)
    assert (cards.stops_now(got), cards.undecided(got), bool(got.get('id'))) == (kind == 'immediate', kind == 'undecided', kind == 'window')
    assert 'said' not in got or got['said'] == text


@pytest.mark.parametrize('steps, kind', [
    (['설비를 정지하고 잠금(LOTO)을 건다.', '핀을 세척한다.', '세척 뒤 다음 정비까지 유온을 매일 기록한다.'], 'immediate'),
    (['설비를 정지하고 오일을 교환한다.', '다음 점검 때 오일 시료를 다시 채취한다.'], 'immediate'),
    (['라인을 정지하고 베어링을 교체한다. 계획 정비 일정에 교체 이력을 적는다.'], 'immediate'),
    (['야간 점검 때 발견한 누설 부위를 확인한다.', '펌프를 정지하고 씰을 교체한다.'], 'immediate'),
    (['다음 정비 때 교체할 부품을 적는다.', '펌프를 정지하고 씰을 교체한다.'], 'immediate'),
    (['설비를 정지하고 하는 작업이 아니다. 운전 중에 필터를 청소한다.'], 'undecided'),
    (['이 절차는 LOTO 확인 없이 할 수 있다.'], 'undecided'),
    (['설비를 정지한 상태에서는 할 수 없으므로 운전 중에 진동을 잰다.'], 'undecided'),
    (['주말 정지 기간에 벨트를 교환합니다.', '설비를 정지하고 잠금(LOTO)을 건다.'], 'window'),
    (['야간 예정된 정비 시간에 핀 세척 작업지시를 건다.'], 'window'),
], ids=['다음 정비까지 기록', '다음 점검 때 시료', '일정에 이력', '야간 점검 때 발견', '다음 때 교체할 부품', '정지하는 작업이 아님', 'LOTO 없이', '정지 상태에서는 못 함', '주말 정지 기간에', '작업지시를 건다'])
def test_때를_적었어도_그_정비를_하는_때가_아니면_정비_시점으로_읽지_않는다(steps, kind):
    """2026-12-23 새 눈 검토: 다른 회사 문서에 「다음 정비까지 유온을 매일 기록한다」 한 줄이 있으면, 지금 세우고 하는 세척이 다음 야간 창으로 밀려 예측 · 손익 · 정비 요청이 모두 조용히 틀렸다."""
    skill = dict(COOL['skill:sop-cool-15'], steps=[{'order': n, 'text': t} for n, t in enumerate(steps, 1)])
    got = cards.option_window([], 'skill:x', skill, WINDOWS)
    assert (cards.stops_now(got), cards.undecided(got), bool(got.get('id'))) == (kind == 'immediate', kind == 'undecided', kind == 'window'), got


def test_정지_여부를_모르는_조치는_생산도_납기_점수도_정한_것처럼_계산하지_않는다():
    policy = {'inputs': {'due': 'order_due_h', 'pen': 'order_penalty_per_h'},
              'components': {'delivery': "clamp((24 - due) / 24, 0, 1) * (pen / 60) * (1 if production == 'keep' else (0.4 if production == 'reduce' else -1))",
                             'base': '1.5'}}
    facts = {'pattern': 'CABINET_HOT', 'cause': 'cause:ambient', 'order_due_h': 6.0, 'order_penalty_per_h': 120, 'windows_by_variable': WINDOWS}
    dmn = [{'decision': 'dec:action-candidates', 'rule': 'rule:cab', 'effect': 'SELECT', 'tests': [{'variable': 'pattern', 'operator': '==', 'value': 'CABINET_HOT'}],
            'outputs': ['skill:sop-cool-15']},
           {'decision': 'dec:rank-actions', 'rule': 'rule:rank', 'effect': 'RANK', 'tests': [], 'rankingPolicy': dict(policy, version=1, tieBreak='lower_approver')}]
    card, = cards.evaluate(dmn, {'skill:sop-cool-15': COOL['skill:sop-cool-15']}, facts, {}, [], [], {})['options']
    assert (card['window'], card['production'], card['feasible']) == (UNDECIDED, 'unknown', True)
    assert card['scoreParts'] == {'delivery': 0, 'base': 1.5} and card['uncounted'] == ['delivery']
    said = cards.explain([card], card, dict(facts, failure_mode_name='캐비닛 과열'))
    assert '정비 시기는 정하지 않았습니다' in said and '납기는 점수에 넣지 않았습니다' in said and '정지한 설비' not in said, said


@pytest.mark.parametrize('actions, scope, kind', [
    ([{'code': 'PR_CREATE', 'kind': 'transaction', 'value': 'sup:a'}], 'purchase', 'purchase'),
    ([{'code': 'WO_CREATE', 'kind': 'transaction', 'value': 'SOP-X'}], None, 'work_order'),
    ([{'code': 'PR_CREATE', 'kind': 'transaction'}, {'code': 'WO_CREATE', 'kind': 'transaction'}], None, 'work_order'),
], ids=['발주만', '정비 요청', '발주와 정비 요청'])
def test_발주만_내는_조치의_종류는_정비_요청이_아니라_구매다(actions, scope, kind):
    assert cards.card_kind({'kind': 'work_order', 'actions': actions, 'scope': scope}) == kind


@pytest.mark.parametrize('due, said', [(5.99, '납기까지 5시간 59분'), (-2.1, '납기가 2시간 6분 지남'), (None, '납기까지 남은 시간 미확인')])
def test_지난_납기는_음수_시간이_아니라_지났다고_말한다(due, said):
    assert cards.due_text(due) == said


def test_카드에만_걸린_규정이_시험하는_창_변수가_있으면_그_창이_먼저다():
    rules = [{'rule': 'r', 'applies': ['skill:sop-cool-14'], 'tests': [{'variable': 'hours_at_following_window'}]}]
    later = {'id': 'MW-M', 'starts_at': '2026-11-09T04:00:00+00:00', 'name': '그다음 예정된 정비 시간'}
    assert cards.option_window(rules, 'skill:sop-cool-14', COOL['skill:sop-cool-14'], {'hours_at_following_window': later})['id'] == 'MW-M'


@pytest.mark.parametrize('option, expect', [
    (dict(COOL['skill:sop-cool-14'], window=cards.IMMEDIATE), 'stop'),
    (dict(COOL['skill:sop-cool-13'], window=dict(NIGHT)), 'reduce'),
    (dict(COOL['skill:sop-cool-11']), 'keep'),
    (dict(COOL['skill:sop-cool-15'], window=UNDECIDED), 'unknown'),
    ({'actions': [{'code': 'PR_CREATE', 'kind': 'transaction'}], 'losses': [{'measure': 'msr:availability'}]}, 'stop'),
], ids=['지금 정지하고 세척 → 정지(납기 가점 없음)', '부하 70 + 야간 세척 → 감산', '팬만 → 유지', '정지 여부를 모름 → 모름', '명령 · 작업지시 없는 카드 → 성과 지표 손실'])
def test_생산_영향은_지금_설비를_세우는지에서_읽는다(option, expect):
    """G1-05: 「지금 정지하고 세척」 카드가 명령이 없다고 생산 유지로 계산돼 납기 가점을 받았다."""
    assert cards.production_effect(option) == expect


DMN = [
    {'decision': 'dec:action-candidates', 'rule': 'rule:cool', 'effect': 'SELECT', 'tests': [{'variable': 'pattern', 'operator': '==', 'value': 'COOLER_DEGRADATION'}],
     'outputs': ['skill:sop-cool-11', 'skill:sop-cool-13']},
    {'decision': 'dec:action-candidates', 'rule': 'rule:fin', 'effect': 'SELECT', 'tests': [{'variable': 'cause', 'operator': '==', 'value': 'cause:cooler-fin-fouling'}],
     'outputs': ['skill:sop-cool-14']},
    {'decision': 'dec:action-candidates', 'rule': 'rule:spare', 'effect': 'SELECT',
     'tests': [{'variable': 'pattern', 'operator': '==', 'value': 'SPARE_BELOW_MIN'}, {'variable': 'spare_gap', 'operator': '<', 'value': 0}], 'outputs': []},
    {'decision': 'dec:compliance', 'rule': 'rule:auto', 'effect': 'EXCLUDE', 'applies': ['skill:sop-cool-11'],
     'tests': [{'variable': 'plc_mode', 'operator': '!=', 'value': 'REMOTE_AUTO'}]},
    {'decision': 'dec:compliance', 'rule': 'rule:pm', 'effect': 'EXCLUDE', 'applies': ['skill:sop-pm-11'],
     'tests': [{'variable': 'hours_at_following_window', 'operator': '>', 'value': 2200}]},
    {'decision': 'dec:rank-actions', 'rule': 'rule:rank', 'effect': 'RANK', 'tests': [],
     'rankingPolicy': {'version': 1, 'inputs': {'due': 'order_due_h'}, 'components': {'x': '0'}, 'tieBreak': 'lower_approver'}},
]


def test_판단이_읽을_변수는_맞을_수_있는_규칙과_그_후보의_규정과_순위_입력과_정비_시점뿐이다():
    """G1-24 · H-8: 냉각 판단이 모든 판단 입력을 읽어 펌프 씰 재고 · 견적을 근거에 싣고, 쓰지 않는 원천이 끊겨도 멈췄다."""
    need = cards.needed_variables(DMN, COOL, {'pattern': 'COOLER_DEGRADATION', 'cause': 'cause:cooler-fin-fouling'})
    assert need == {'pattern', 'cause', 'plc_mode', 'order_due_h', 'hours_at_next_window'}
    assert 'spare_gap' not in need and 'hours_at_following_window' not in need


def test_원인이_다르면_그_원인의_후보와_규정만_읽는다():
    need = cards.needed_variables(DMN, COOL, {'pattern': 'COOLER_DEGRADATION', 'cause': 'cause:fan-drive-fault'})
    assert 'hours_at_next_window' in need           # SOP-COOL-13 의 작업지시가 남는다
    assert cards.candidate_skills(DMN, COOL, {'pattern': 'COOLER_DEGRADATION', 'cause': 'cause:fan-drive-fault'}).keys() == {'skill:sop-cool-11', 'skill:sop-cool-13'}


@pytest.mark.parametrize('rules, needle', [
    ([], '0개입니다'),
    ([DMN[-1], dict(DMN[-1], rule='rule:rank2')], '2개입니다'),
    ([dict(DMN[-1], effect='SELECT')], '순위(RANK)가 아닌 규칙'),
], ids=['순위 규칙 없음', '순위 규칙 둘', 'RANK 가 아닌 규칙'])
def test_순위_규칙_오류는_학생이_읽는_말로_까닭을_말한다(rules, needle):
    with pytest.raises(ValueError) as e:
        cards.rank_policy(rules, {})
    assert needle in str(e.value)


def test_설명_문장은_이어_붙인_사유의_마침표를_겹치지_않고_예측_유온은_소수_한_자리다():
    """G1-18: 「… 미루지 않는다.; '같은 기종 …' — … 있어야 한다.. 납기」 · 「예측 유온 48.001 ℃」."""
    rec = {'id': 'a', 'sopId': 'SOP-PM-11', 'name': '이번 예정된 정비 시간에 단독 시행', 'score': 1.54, 'feasible': True, 'gains': [], 'losses': [],
           'forecast': [{'variable': 'sv:ts1', 'value': 48.001, 'unit': '℃'}], 'precedent': None, 'scoreParts': {}, 'production': 'keep'}
    out = [dict(rec, id='b', name='미루기', feasible=False, violations=[{'annotation': '2,200 h를 넘으면 미루지 않는다.'}]),
           dict(rec, id='c', name='묶어 시행', feasible=False, violations=[{'annotation': '씰 키트가 2개 이상 있어야 한다.'}])]
    text = cards.explain([rec, *out], rec, {'failure_mode_name': '주 펌프 체적 효율 저하'})
    assert '.;' not in text and '..' not in text and '예측 유온은 48.0 ℃입니다.' in text and '(점수 1.54)' in text


@pytest.mark.parametrize('due, said', [(5.99, '오더 납기까지 5시간 59분, 늦으면'), (0.75, '오더 납기까지 45분, 늦으면'), (6, '오더 납기까지 6시간, 늦으면')])
def test_설명_문장의_납기까지는_소수_시간이_아니라_시간과_분이고_선례는_지금_지식에_있는_것만_센다고_말한다(due, said):
    """06 화면 훑기(2026-11-20): 승인 판의 「납기까지 5.99 시간」과 같은 값이 판단 설명에 「납기까지 5.99시간」으로 나왔다 — 화면과 같은 꼴(5시간 59분, 1시간
    미만은 분만)로 적는다. 선례 문장의 「미리 넣은 사례 기준」은 작업자 말이다: 지금 지식에 있는 선례만 세고 승인해도 늘지 않는다는 사실로 말한다."""
    rec = {'id': 'a', 'sopId': 'SOP-COOL-11', 'name': '팬 최대 운전', 'score': 3.38, 'feasible': True, 'gains': [], 'losses': [], 'forecast': [],
           'precedent': {'n': 2, 'share': 0.5, 'reasons': []}, 'scoreParts': {'delivery': 0.5}, 'production': 'keep'}
    text = cards.explain([rec], rec, {'failure_mode_name': '쿨러 냉각 성능 상실', 'order_due_h': due, 'order_penalty_per_h': 120})
    assert said in text and '5.99' not in text and '0.75' not in text, text
    assert '선례는 2건입니다(50 % — 지금 지식에 있는 선례만 셉니다. 승인해도 늘지 않습니다).' in text and '미리 넣은' not in text, text


def test_설명_문장은_같은_제외_까닭을_한_번만_적고_권장하는_조치를_첫_문장에서_말한다():
    """규칙 판단 · 처리 건 · 시험 비교의 설명문이 「… 후보 4장 중 'SOP-COOL-14 쿨러 핀 세척'을 권한다」였고, 같은 규칙이 세 후보를 막으면
    그 까닭 문장(「PLC 운전 모드가 …가 아니면 원격 조치 …을 쓰지 않는다」)이 한 문단에 세 번 되풀이됐다."""
    why = '운전 모드가 원격 자동이 아니면 원격 조치를 쓰지 않는다.'
    rec = {'id': 'd', 'sopId': 'SOP-COOL-14', 'name': '쿨러 핀 세척', 'score': 2.16, 'feasible': True, 'gains': [], 'losses': [], 'forecast': [],
           'precedent': None, 'scoreParts': {}, 'production': 'stop'}
    out = [dict(rec, id=i, name=name, feasible=False, violations=[{'annotation': why}]) for i, name in (('a', '팬 최대 운전'), ('b', '부하 70 %'), ('c', '부하 70 %와 야간 핀 세척'))]
    text = cards.explain([rec, *out], rec, {'failure_mode_name': '쿨러 냉각 성능 상실'})
    assert text.startswith("쿨러 냉각 성능 상실 — 조치 후보 4개 가운데 'SOP-COOL-14 쿨러 핀 세척'을 추천합니다(점수 2.16)."), text
    assert text.count(why.rstrip('.')) == 1 and all(name in text for _, name in (('a', '팬 최대 운전'), ('b', '부하 70 %'), ('c', '부하 70 %와 야간 핀 세척'))), text
    none = cards.explain(out, None, {'failure_mode_name': '쿨러 냉각 성능 상실'})
    assert none.startswith('쿨러 냉각 성능 상실 — 조치 후보 3개 모두 규정상 제외됐습니다:') and none.count(why.rstrip('.')) == 1, none


def test_구매_카드_설명은_점수가_아니라_비교_총비용으로_말한다():
    rec = {'id': 'p', 'sopId': 'SOP-PUR-11', 'name': '승인 공급사 최저가', 'score': -420.0, 'feasible': True, 'gains': [], 'losses': [], 'forecast': [],
           'precedent': None, 'scoreParts': {}, 'economicComparison': {'purchase_amount': 330, 'expected_failure_cost': 40, 'inspection_cost': 50,
                                                                       'total_cost': 420, 'supplier': 'sup:b', 'quantity': 6}}
    text = cards.explain([rec], rec, {'purchase_part': 'part:seal', 'purchase_part_name': '펌프 축 씰 키트'})
    assert '(비교 총비용 420만 원)' in text and '점수 -420' not in text


@pytest.mark.parametrize('windows, feasible', [(WINDOWS, True), ({}, False)], ids=['다음 예정된 정비 시간을 앎', '모름'])
def test_작업지시를_언제_할지_모르는_카드는_승인_전에_그_까닭으로_실행_후보에서_빠진다(windows, feasible):
    """완화 조치 뒤 다음 예정된 정비 시간에 작업하는 카드(SOP-COOL-13)인데 정비 시스템에 그 시간이 없으면 카드에 정비 시점이 실리지 않는다.
    그대로 승인되면 작업지시는 「즉시」로 등록되고 정비 단계는 「언제 할지 모른다」로 멈췄다 — 사람이 승인 전에 보고 다른 카드를 고르게 한다.
    지금 정지하고 시행하는 카드(SOP-COOL-14)와 작업지시가 없는 카드(SOP-COOL-11)는 그 시간과 무관하다."""
    facts = {'pattern': 'COOLER_DEGRADATION', 'cause': 'cause:cooler-fin-fouling', 'plc_mode': 'REMOTE_AUTO', 'order_due_h': 6.0,
             'windows_by_variable': windows}
    out = {o['id']: o for o in cards.evaluate(DMN, COOL, facts, {}, [], [], {})['options']}
    card = out['skill:sop-cool-13']
    assert card['feasible'] is feasible and ('window' in card) is feasible
    said = [v['annotation'] for v in card['violations'] if v['rule'] == 'execution:maintenance-window']
    assert said == ([] if feasible else [cards.NO_MAINTENANCE_WINDOW]) and '예정된 정비 시간' in cards.NO_MAINTENANCE_WINDOW
    assert out['skill:sop-cool-14']['feasible'] and cards.stops_now(out['skill:sop-cool-14']['window'])
    assert out['skill:sop-cool-11']['feasible'] and 'window' not in out['skill:sop-cool-11']


def test_순위_근거의_점수_계산_방법_한_줄은_화면이_쓰는_말로_쓴_문장이다():
    """V 8절 2(2026-11-16): 조치 후보 근거의 「점수 계산 방법」 줄에 「명시 조건 TRUE만 확정 반영; FALSE 제외; UNKNOWN의 …」가 그대로 나왔다(rankingEvidence.conditionMode —
    화면은 서버 문장을 그대로 적는다). 실제 판단(cards.evaluate)이 낸 카드의 그 칸을 본다: 조건 판정은 화면 말(적용 · 미적용 · 미확인)이고 안쪽 값(TRUE · FALSE · UNKNOWN)이 없다."""
    facts = {'pattern': 'COOLER_DEGRADATION', 'cause': 'cause:fin', 'windows_by_variable': WINDOWS}
    options = cards.evaluate(DMN, COOL, facts, {}, [], [], {})['options']
    modes = {o['rankingEvidence']['conditionMode'] for o in options}
    assert modes == {cards.CONDITION_MODES['tradeoff']}, modes
    for text in cards.CONDITION_MODES.values():
        assert not re.search(r'TRUE|FALSE|UNKNOWN|;', text) and text.endswith('니다.'), text
    assert all(word in cards.CONDITION_MODES['tradeoff'] for word in ('적용', '미적용', '미확인'))


@pytest.mark.parametrize('failure_mode, relation', [
    ('fm:pump-volumetric-efficiency-loss', 'PREVENTED_BY'), ('fm:pump-seal-leak', 'REMEDIED_BY'), ('fm:other', None), (None, None),
], ids=['정비가 막는 고장', '근본 조치하는 고장', '이어지지 않은 고장', '고장 유형 없음'])
def test_조치_방법의_관계는_이_판단의_고장_유형에_대한_것이다(failure_mode, relation):
    """탐사 N13: 지식 질의가 (고장 유형, 관계) 짝 가운데 하나를 임의로 골라, 고장 유형 둘에 이어진 조치 방법의 관계가 다른 고장 유형의 것이 될 수
    있었다 — 정기 정비 후보 거름(PREVENTED_BY)과 손익의 근본 조치 판정(REMEDIED_BY)이 그 값을 쓴다."""
    skills = {'skill:x': {'skillId': 'skill:x', 'relations': [{'failureModeId': 'fm:pump-volumetric-efficiency-loss', 'relation': 'PREVENTED_BY'},
                                                             {'failureModeId': 'fm:pump-seal-leak', 'relation': 'REMEDIED_BY'}]}}
    got = cards.with_relation(skills, failure_mode)['skill:x']
    assert (got['relation'], got['failureModeId']) == (relation, failure_mode if relation else None)
    pm = cards.scoped_skills('PM_DUE', cards.with_relation(skills, failure_mode))
    assert ('skill:x' in pm) is (relation == 'PREVENTED_BY')


def test_판단_기록의_규칙_줄은_그_규칙의_설명을_싣는다():
    """2026-11-24 3회차 실습 04: 규칙 판단의 「적용한 규칙」 표에 「규칙 표시 이름 미등록」 줄이 여덟 보였다. 판단 기록(trace)이 규칙 id 만 실어, 화면이
    고정 이름 사전(names.json — 수업 문서의 규칙만 담긴 생성물)에서 이름을 찾았고, 학생이 올린 다른 설비 문서의 규칙은 그 사전에 없다. 규칙에는 이름이
    없고 지식의 설명(Rule.annotation — t3_dmn 의 annotation)이 그 규칙의 사람 말이다 — 후보 규칙 · 규정 규칙 줄마다 그 규칙의 설명을 싣는다."""
    student = {'decision': 'dec:action-candidates', 'rule': 'rule:apu-drain-action', 'effect': 'SELECT',
               'tests': [{'variable': 'cause', 'operator': '==', 'value': 'cause:apu-drain-valve-stuck'}], 'outputs': []}
    dmn = [dict(r, annotation=f"{r['rule']} 를 문서가 설명한 문장") for r in DMN + [student]]
    said = {r['rule']: r['annotation'] for r in dmn}
    facts = {'pattern': 'COOLER_DEGRADATION', 'cause': 'cause:cooler-fin-fouling', 'plc_mode': 'REMOTE_MANUAL', 'order_due_h': 6.0,
             'windows_by_variable': WINDOWS}
    trace = cards.evaluate(dmn, COOL, facts, {}, [], [], {})['trace']
    assert {t['decision'] for t in trace} == {'dec:action-candidates', 'dec:compliance'} and 'rule:apu-drain-action' in {t['rule'] for t in trace}, trace
    assert [t['annotation'] for t in trace] == [said[t['rule']] for t in trace], trace


@pytest.mark.parametrize('want, have, equal, differs', [
    (False, False, True, False), (False, True, False, True), (True, True, True, False),
    ('false', True, None, None), ('false', False, None, None), ('true', False, None, None), (False, 'false', None, None), (1, True, None, None), (True, None, None, None),
])
def test_참_거짓은_참_거짓하고만_견주고_글자가_섞이면_모름이다(want, have, equal, differs):
    """2026-12-30: 규칙 값이 글자 "false" 로 적재되면 참으로 읽혀, 「예비 펌프가 준비되지 않았으면 뺀다」가 준비됐을 때 빼고 안 됐을 때 남겼다."""
    said = lambda op: cards.test_ok({'variable': 'standby_ready', 'operator': op, 'value': want}, {'standby_ready': have})
    assert (said('=='), said('!=')) == (equal, differs)
    assert said('<') is None
