"""판단을 등록하는 단계가 결과에 적는 판단 요약(common/hydcommon/process_contracts.validate_decision_summary)과, 화면이 그 요약으로 그 단계의 판단을 찾는 길.

2026-12-10 수업 스택(AI 실제 호출)의 냉각 처리 건: AI 가 order 를 카드 id 글자 목록(["skill:sop-cool-11", …])으로 적어 결과 검사를 통과했고, 화면은
그 요약을 {id, rank, score} 객체로만 맞춰 봐 판단을 버렸다 — 처리 건 단계 상세 「데이터 · 지식」 탭이 「판단 기록을 읽지 못했습니다 — 이유 모름」이 되어
5회차 포털 실습의 「가져온 데이터」 표가 뜨지 않았고, 「받은 값 · 넘긴 값」의 추천안은 글자가 낱자로 쪼개져 「대안 표시 이름 기록 없음」 네 줄이었다.
이 묶음은 요약의 꼴을 한 곳(DECISION_SUMMARY)에서 정하고, 그 꼴을 받은 화면이 판단을 찾는지 실제 강사 녹화의 결과로 잰다.
"""
import gzip
import json

import pytest

from conftest import DEFINITIONS, REPLAY_DIR
from hydcommon import process_contracts
from www_node import run

UI_FILES = ['ui.js', 'plainWords.js', 'trace.js', 'instanceSteps.js', 'approvalCard.js', 'resultReport.js', 'caseRecord.js', 'taskDetail.js']


def _rank_form():
    definition = json.loads((DEFINITIONS / 'anomaly_response_v22.json').read_text(encoding='utf-8'))
    return process_contracts.pinned_form(definition, 'formHandler:rank')


def _recorded_results():
    """강사 녹화(키 없는 PC 가 재생하는 결과) 가운데 판단을 등록한 단계의 결과 — 재생도 같은 검사를 지나므로 하나라도 거절되면 키 없는 PC 가 멈춘다."""
    found = []
    for path in sorted(REPLAY_DIR.glob('*.json.gz')):
        doc = json.loads(gzip.open(path, 'rt', encoding='utf-8').read())
        for run_ in doc['runs']:
            result = json.loads(run_['result_file']) if isinstance(run_.get('result_file'), str) else run_.get('result_file')
            if isinstance(result, dict) and {'decision', 'decision_id'} <= set(result):
                found.append((f"{doc['slot']}", result))
    return found


def test_강사_녹화의_판단_결과는_모두_요약_계약을_지난다():
    found = _recorded_results()
    assert {slot for slot, _ in found} >= {'c3_cooling/T_agent', 'c3_pm/T_agent', 'c3_spare/T_agent'}, found      # 냉각 · 정기 정비 · 예비품 구매
    for slot, result in found:
        process_contracts.validate_output(_rank_form(), result)


ORDER_2026_12_10 = ['skill:sop-cool-11', 'skill:sop-cool-13', 'skill:sop-cool-12', 'skill:sop-cool-14']      # 그날 AI 가 적은 꼴 그대로


def _summary(**change):
    s = {'recommended': 'skill:sop-cool-11', 'explanation': '팬 최대 운전이 1순위입니다.',
         'order': [{'id': 'skill:sop-cool-11', 'rank': 1, 'score': 3.38}, {'id': 'skill:sop-cool-13', 'rank': 2, 'score': 3.05}]}
    s.update(change)
    return {'decision': s, 'decision_id': 'DEC-1', 'cause': 'cause:fin', 'failure_mode': 'fm:cool', 'guide_card': {}}


@pytest.mark.parametrize('change', [{}, {'order': [{'id': 'skill:sop-pur-11', 'rank': 1, 'score': None}], 'recommended': 'skill:sop-pur-11'},
                                    {'order': [{'id': 'skill:sop-pur-11', 'rank': 1}], 'recommended': 'skill:sop-pur-11'},
                                    {'recommended': None}, {'order': None}],
                         ids=['점수 있음', '점수 null(구매)', '점수 칸 없음', '추천할 카드 없음', '순위 없이 추천만'])
def test_꼴에_맞는_판단_요약은_받는다(change):
    process_contracts.validate_output(_rank_form(), _summary(**change))


@pytest.mark.parametrize('change, word', [
    ({'order': ORDER_2026_12_10}, 'order[0]'),
    ({'order': ['1. SOP-COOL-11 (3.38)']}, 'order[0]'),
    ({'order': 'skill:sop-cool-11'}, '목록'),
    ({'order': [{'id': 'skill:sop-cool-11', 'rank': '1'}]}, 'order[0]'),
    ({'order': [{'id': 'skill:sop-cool-11', 'rank': True}]}, 'order[0]'),
    ({'order': [{'id': 'skill:sop-cool-11', 'rank': 0}]}, 'order[0]'),
    ({'order': [{'id': '', 'rank': 1}]}, 'order[0]'),
    ({'order': [{'id': 'skill:sop-cool-11', 'rank': 1, 'score': '3.38'}]}, 'order[0]'),
    ({'order': [{'id': 'skill:sop-cool-11', 'rank': 1}, {'id': 'skill:sop-cool-11', 'rank': 2}]}, '겹칩니다'),
    ({'order': [{'id': 'skill:sop-cool-11', 'rank': 1}, {'id': 'skill:sop-cool-13', 'rank': 1}]}, '겹칩니다'),
    ({'recommended': 'skill:sop-cool-14'}, 'order에 없습니다'),
    ({'recommended': ''}, 'recommended'),
    ({'recommended': ['skill:sop-cool-11']}, 'recommended'),
], ids=['2026-12-10 id 글자 목록', '순위 글', '목록 아님', '순위가 글', '순위가 참거짓', '순위 0', 'id 빔', '점수가 글', 'id 겹침', '순위 겹침',
        '추천이 순위에 없음', '추천 빈 글', '추천이 목록'])
def test_꼴이_다른_판단_요약은_고칠_꼴과_함께_거절한다(change, word):
    with pytest.raises(ValueError) as caught:
        process_contracts.validate_output(_rank_form(), _summary(**change))
    said = str(caught.value)
    assert word in said and '"rank": 1' in said and 'options' in said, said      # 거절 글이 그대로 AI 의 교정 지시가 된다(runner format_correction)


def test_판단_칸이_없는_폼에는_이_검사를_하지_않는다():
    process_contracts.validate_output({'fields_json': [{'key': 'decision', 'type': 'object'}]}, {'decision': {'order': ORDER_2026_12_10}})


def test_워커가_판단_단계에_주는_지시에_요약의_꼴이_있다():
    from worker import prompt
    text = prompt.build({'activity_name': '원인 진단', 'query': '진단하라'},
                        {'form_fields': [{'key': 'decision', 'type': 'object', 'text': '순위 결과 요약'}, {'key': 'decision_id', 'type': 'text', 'text': 'id'}],
                         'process_scope': {'instance': 'p.1'}}, workdir='/w')
    assert process_contracts.DECISION_SUMMARY in text


# ---------------------------------------------------------------- 화면: 계약을 지난 요약이면 그 단계의 판단을 찾는다

def _decision_from(result):
    """녹화 결과가 적은 순위와 같은 판단 기록(서버가 돌려주는 꼴 — options 마다 id · rank · score)."""
    order = result['decision']['order']
    return {'id': result['decision_id'], 'recommended': result['decision']['recommended'],
            'options': [{'id': o['id'], 'rank': o['rank'], 'score': o.get('score'), 'name': o.get('name') or o['id'], 'feasible': True} for o in order]}


def test_계약을_지난_녹화_요약으로는_화면이_그_단계의_판단을_찾는다():
    pairs = [{'decision': _decision_from(r), 'recorded': r['decision'], 'id': r['decision_id']} for _, r in _recorded_results()]
    got = run(['ui.js'], "out(DATA.map(p => !!UI.recordedDecision(p.decision, p.recorded, p.id)))", pairs)
    assert got and all(got), got


def _agent_case(order, steps=None):
    """2026-12-10 냉각 처리 건의 꼴: AI 단계 하나가 원인 · 판단을 냈고, 판단 기록(서버)에는 가져온 데이터와 후보 넷이 있다."""
    opts = [{'id': f'skill:sop-cool-1{i}', 'name': n, 'rank': r, 'score': s, 'feasible': True, 'actions': [], 'kind': 'control'}
            for r, (i, n, s) in enumerate([(1, '팬 최대 운전', 3.38), (3, '야간 핀 세척 · 부하 70 %', 3.05), (2, '팬 최대 · 부하 80 %', 2.57), (4, '쿨러 핀 세척', 2.18)], 1)]
    if steps:
        opts[0].update(steps=steps, failureMode='fm:cool', cause='cause:fin', relation='MITIGATED_BY', cause_route='diagnosis')
    d = {'id': 'DEC-1', 'recommended': 'skill:sop-cool-11', 'options': opts, 'evaluation_mode': 'execution', 'execution_checked': True,
         'origin': {'cause_route': 'diagnosis', 'cause': 'cause:fin', 'failureMode': 'fm:cool'}, 'facts': {}, 'explanation': '팬 최대 운전이 1순위입니다.',
         'provenance': [{'variable': 'TS1', 'value': 55.6, 'source': 'sys:tsdb', 'how': '최근 값'}, {'variable': 'order_due_h', 'value': 5.99, 'source': 'sys:mes', 'how': '납기 오더'}],
         'scenario': {'cause': '쿨러 핀 오염', 'failureMode': '쿨러 냉각 성능 상실'}}
    T = '2026-12-09T19:39:35Z'
    w = {'id': 'wa', 'activity_id': 'T_agent', 'activity_name': '원인 진단 · 냉각 조치 제안', 'start_date': T, 'end_date': T, 'status': 'DONE',
         'agent_orch': 'cliagents', 'agent_mode': 'COMPLETE', 'user_id': 'agent:cooling', 'reached_at': T,
         'output': {'decision': {'recommended': 'skill:sop-cool-11', 'explanation': '…', 'order': order}, 'decision_id': 'DEC-1', 'cause': 'cause:fin'}}
    v = {'instance': {'proc_inst_id': 'c.1', 'proc_def_id': 'c3_cooling', 'status': 'COMPLETED', 'start_date': T, 'end_date': T,
                      'variables_data': [{'key': 'decision_id', 'value': 'DEC-1'}, {'key': 'cause', 'value': 'cause:fin'}],
                      'variable_sources': {k: {'kind': 'workitem', 'id': 'wa'} for k in ('decision', 'decision_id', 'cause')}},
         'definition': {'id': 'c3_cooling', 'roles': [], 'gateways': [], 'activities': [{'id': 'T_agent', 'name': w['activity_name'], 'type': 'serviceTask', 'tool': ''}],
                        'events': [], 'sequences': []},
         'workitems': [w], 'flow_order': {'T_agent': 0}, 'events': [], 'approvals': []}
    return run(UI_FILES, """const m = hydRecord.build(DATA.v, { agents: [], people: [], decision: DATA.d }, []); const s = m.steps.find(x => x.type === 'agent');
      const g = hydRecord.detailGroups(s, [], m), text = k => { const x = g.find(y => y.key === k); return x ? x.html.replace(/<[^>]+>/g, ' ').replace(/\\s+/g, ' ') : ''; };
      out({ data: text('data'), judge: text('judge'), sentence: s.sentence })""", {'v': v, 'd': d})


def test_객체_순위를_적은_AI_단계는_데이터_지식_탭에_가져온_데이터와_비교한_대안이_보인다():
    got = _agent_case([{'id': 'skill:sop-cool-11', 'rank': 1, 'score': 3.38}, {'id': 'skill:sop-cool-13', 'rank': 2, 'score': 3.05},
                       {'id': 'skill:sop-cool-12', 'rank': 3, 'score': 2.57}, {'id': 'skill:sop-cool-14', 'rank': 4, 'score': 2.18}])
    assert '가져온 데이터 2건' in got['data'] and '유온 55.6 ℃' in got['data'] and '읽지 못했습니다' not in got['data'], got
    assert '후보 비교' in got['judge'] and '쿨러 핀 세척' in got['judge'], got      # 비교한 대안은 「판단」 보기의 후보 비교에(데이터 탭에 또 두지 않는다)
    assert '팬 최대 운전' in got['sentence'] and '추천했습니다' in got['sentence'], got


def test_계약_전에_받은_글자_순위_기록은_이유_모름이_아니라_맞지_않는_까닭을_말한다():
    """2026-12-11 전에 이 PC 가 받은 결과(그날 꼴)는 지워지지 않는다 — 그 단계는 판단을 보이지 못한 까닭을 사실대로 말한다."""
    got = _agent_case(ORDER_2026_12_10)
    assert '이유 모름' not in got['data'] and '읽지 못했습니다' not in got['data'], got
    assert '결과에 적은 판단 요약(추천 · 후보 순위)이 판단 기록' in got['data'] and '맞지 않아' in got['data'], got


def test_판단_규칙_글은_이름_사전이_먼저라_그래프의_영문_섞인_원래_글이_보이지_않는다():
    """2026-12-11 전수 점검: 승인 단계 상세 「순위 규칙」과 처리 기록 「점수를 매기는 법」이 그래프의 원래 글(「강도의 곱 — high 1 · medium 0.6 · low 0.3」)을
    그대로 보였다 — 이름 사전(names.json)에 학생 말로 옮긴 글이 있는데 거치지 않았다. 제외 · 감점 · 후보로 고른 규칙도 같은 함수(UI.ruleText)를 쓴다."""
    got = run(['ui.js'], """UI.names['rule:rank-value'] = '점수 = 성과 득실(경로마다 강도의 곱 — 높음 1 · 중간 0.6 · 낮음 0.3)';
      out([UI.ruleText({ rule: 'rule:rank-value', annotation: '점수 = 성과 득실(high 1 · medium 0.6 · low 0.3)' }),
           UI.ruleText({ rule: 'rule:new-from-doc', annotation: '문서에서 넣은 규칙' }), UI.ruleText({ message: '경고 글' }), UI.ruleText(null),
           UI.ruleText({ id: 'rule:rank-value', effect: 'PENALTY', annotation: '점수 = 성과 득실(high 1 · medium 0.6 · low 0.3)' }),
           (UI.patterns.PM_DUE = '정기 정비 도래', UI.names['rule:pm-due'] = '정기 정비 도래(PM_DUE)로 열린 처리 건에서 비교 후보를 낸다.',
            UI.ruleText({ rule: 'rule:pm-due', annotation: '원래 글' }))])""")
    # 마지막: 조치 방법 화면(/api/kg/skills)의 연결된 규칙은 id 칸에 규칙 id 를 싣는다 — 그 꼴도 사전이 먼저(12-11 화면 재확인에서 감점 규칙의 작업자 메모가 남아 있었다)
    assert got == ['점수 = 성과 득실(경로마다 강도의 곱 — 높음 1 · 중간 0.6 · 낮음 0.3)', '문서에서 넣은 규칙', '경고 글', '',
                   '점수 = 성과 득실(경로마다 강도의 곱 — 높음 1 · 중간 0.6 · 낮음 0.3)',
                   '정기 정비 도래로 열린 처리 건에서 비교 후보를 낸다.'], got      # 사전 글의 경보 코드 괄호도 이름 뒤면 지운다(D14와 같은 길)


def test_추천안의_SOP_단계_글은_문서에서_넣은_글_그대로_보인다():
    """2026-12-11: 처리 기록이 SOP 단계 글에 화면 사전을 걸어 「15분 재관측으로 …」를 「15분 효과 확인으로 …」로 바꿔 적었다 — 바로 아래 원문 인용 · 조치 방법 화면과 말이 달랐다."""
    got = _agent_case([{'id': 'skill:sop-cool-11', 'rank': 1, 'score': 3.38}], steps=[{'order': 3, 'text': '15분 재관측으로 HM-8.6 회복 판정을 한다.'}])
    assert '15분 재관측으로 HM-8.6 회복 판정을 한다.' in got['data'] and '15분 효과 확인으로' not in got['data'], got['data']


def test_이름_뒤_괄호_속_경보_코드는_이름으로_바꾸지_않고_지운다():
    """2026-12-11 규칙 판단 「적용한 규칙」: 「정기 정비 도래(PM_DUE)로 열린 처리 건에서 …」가 「정기 정비 도래(정기 정비 도래)로 …」로 겹쳤다."""
    got = run(['ui.js'], "UI.patterns = { PM_DUE: '정기 정비 도래', COOLER_DEGRADATION: '쿨러 성능 저하' }; out([UI.words('정기 정비 도래(PM_DUE)로 열린 처리 건'), UI.words('COOLER_DEGRADATION 경보'), UI.words('경보(PM_DUE)')])")
    assert got == ['정기 정비 도래로 열린 처리 건', '쿨러 성능 저하 경보', '경보(정기 정비 도래)'], got
