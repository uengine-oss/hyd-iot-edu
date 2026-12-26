"""AI 판단 채점(procsvc/judgment_eval.py) — 정답표 모양 검사 · 채점 · 반복 집계 · 지식 차이 · 저장소(실제 DB)."""
import pytest

from procsvc import judgment_eval as je

ITEM = {'id': 'cooler-auto', 'title': '쿨러 성능 저하 · 원격 자동', 'asset': 'HYD-01', 'pattern': 'COOLER_DEGRADATION',
        'facts': {'plc_mode': 'REMOTE_AUTO'}, 'expected': {'cause': 'cause:fouling', 'failure_mode': 'fm:cooler-cooling-loss'},
        'allowed_top': ['skill:sop-cool-11'], 'forbidden': [{'skill': 'skill:stop', 'expect': 'excluded'}],
        'required_evidence': ['evd:ts1', 'rule:r1']}
NO_FORBIDDEN = dict(ITEM, forbidden=[])


def judged(cause='cause:fouling', fm='fm:cooler-cooling-loss', rec='skill:sop-cool-11', options=None, cited=('evd:ts1', 'rule:r1'), status='EVALUATED'):
    options = options if options is not None else [{'id': 'skill:sop-cool-11', 'rank': 1, 'feasible': True, 'score': 1, 'violations': []},
                                                   {'id': 'skill:stop', 'rank': None, 'feasible': False, 'score': 0, 'violations': ['rule:x']}]
    return {'status': status, 'cause': cause, 'failure_mode': fm, 'recommended': rec, 'options': options, 'cited': list(cited), 'facts_used': {}}


# ---------------------------------------------------------------- 정답표 모양 (학생 말로 거절)
@pytest.mark.parametrize('change, says', [
    ({'id': 'X'}, '항목 이름은 영문 소문자'),
    ({'title': ''}, '제목 칸이 비어 있습니다'),
    ({'asset': ' '}, '설비 칸이 비어 있습니다'),
    ({'pattern': None}, '이상 패턴 칸이 비어 있습니다'),
    ({'facts': []}, '가정 사실은 이름 → 값 묶음'),
    ({'expected': {'cause': 'fouling', 'failure_mode': 'fm:x'}}, '기대 원인과 고장 유형을 모두 고르세요'),
    ({'allowed_top': []}, '1순위로 허용되는 조치를 하나 이상 고르세요'),
    ({'forbidden': [{'skill': 'skill:a', 'expect': 'maybe'}]}, '빠져야 할 조치 1번째 줄에 조치와 기대'),
    ({'forbidden': [{'skill': 'skill:sop-cool-11', 'expect': 'excluded'}]}, '1순위로 허용되는 조치에도 있습니다'),
    ({'required_evidence': []}, '근거에 있어야 할 지식을 하나 이상'),
], ids=['항목 이름', '제목', '설비', '패턴', '가정 사실', '기대 원인', '허용 1순위', '빠질 조치 기대', '허용과 겹침', '근거'])
def test_정답표_항목의_틀린_칸은_화면_이름으로_까닭을_말한다(change, says):
    with pytest.raises(ValueError) as refused:
        je.validate_item(dict(ITEM, **change))
    assert says in str(refused.value)
    assert not any(word in str(refused.value) for word in ('allowed_top', 'required_evidence', 'forbidden[', 'expected 에'))


# ---------------------------------------------------------------- 채점
@pytest.mark.parametrize('item, j, score', [
    (ITEM, judged(), 100.0),
    (ITEM, judged(cause='cause:other', rec='skill:other', cited=()), 20.0),          # 빠질 조치만 맞음(0.2)
    (NO_FORBIDDEN, judged(cause='cause:other', rec='skill:other', cited=()), 0.0),   # 검사할 것이 없는 칸은 점수에 넣지 않는다
    (NO_FORBIDDEN, judged(rec='skill:other', cited=()), 37.5),                       # 원인 0.3 / (0.3+0.3+0.2)
    (NO_FORBIDDEN, judged(), 100.0),
    (ITEM, judged(status='WITHHELD'), 0.0),
    (NO_FORBIDDEN, judged(status='WITHHELD'), 0.0),                                  # 보류여도 적지 않은 검사는 점수 밖(P3-11)
], ids=['모두 맞음', '빠질 조치만 맞음', '빠질 조치 없는 항목 모두 틀림', '빠질 조치 없는 항목 원인만', '빠질 조치 없는 항목 모두 맞음', '보류',
        '빠질 조치 없는 항목 보류'])
def test_채점은_정답표가_적은_검사만_가중치로_나눠_100점_만점으로_센다(item, j, score):
    out = je.score_judgement(item, j)
    assert out['score'] == score
    assert out['checks']['forbidden']['scored'] is bool(item['forbidden'])


def test_반복_집계는_평균과_검사마다_맞은_횟수를_함께_준다():
    runs = [judged(), judged(rec='skill:other'), judged()]
    out = je.aggregate(ITEM, runs)
    assert (out['repeats'], out['score'], out['min'], out['max']) == (3, 90.0, 70.0, 100.0)
    assert out['check_hits'] == {'cause': 3, 'top': 2, 'forbidden': 3, 'evidence': 3}
    assert out['checks']['top']['ok'] is True and out['identical'] is False         # checks 는 마지막 회차


def test_판단_결과가_없으면_집계하지_않는다():
    with pytest.raises(ValueError):
        je.aggregate(ITEM, [])


def test_두_실행의_지식_차이는_끊긴_관계와_바뀐_항목을_보인다():
    a = je.knowledge_state([{'nodes': 2, 'rels': 1}], [{'a': 'x', 't': 'R', 'b': 'y'}], [{'id': 'x', 'labels': ['A'], 'props': {'v': 1}}])
    b = je.knowledge_state([{'nodes': 2, 'rels': 0}], [], [{'id': 'x', 'labels': ['A'], 'props': {'v': 2}}])
    d = je.knowledge_diff(a, b)
    assert d['changed'] and d['removed_rels'] == [{'from': 'x', 'type': 'R', 'to': 'y'}] and d['changed_nodes'] == ['x']


@pytest.mark.parametrize('path, by, says', [('other', 'user:me', 'path'), ('decide', ' ', '누가 실행했는지')], ids=['없는 경로', '실행자 없음'])
def test_실행_기록은_경로와_실행자가_있어야_만든다(path, by, says):
    result = je.aggregate(ITEM, [judged()])
    with pytest.raises(ValueError) as refused:
        je.new_run(path=path, by=by, repeats=1, knowledge={}, results=[result])
    assert says in str(refused.value)


def test_경로_안내는_학생_말이다():
    for note in je.PATH_NOTES.values():
        assert not any(word in note for word in ('/api/', 'LLM', '결정론', '파이프라인', '가드레일', '워커', 'N>1'))


# ---------------------------------------------------------------- 저장소
def test_되돌리기는_이_테넌트의_정답표와_채점_실행을_지운다(pg_dsn):
    store, other = je.PgEvalStore(pg_dsn, 'hyd'), je.PgEvalStore(pg_dsn, 'other-tenant')
    item = je.validate_item(ITEM)
    for s in (store, other):
        s.reset()
        s.golden_put(item, 'user:me', create=True)
        s.put(je.new_run(path='decide', by='user:me', repeats=1, knowledge={'fingerprint': None}, results=[je.aggregate(item, [judged()])]))
    assert store.reset() == {'golden_items': 1, 'runs': 1}
    assert (store.golden_list(), store.list(10)) == ([], [])
    assert len(other.golden_list()) == 1 and len(other.list(10)) == 1                 # 다른 테넌트는 그대로
    other.reset()


def test_지식_차이와_한쪽에만_있는_정답표_항목은_id_와_함께_이름을_싣는다():
    """전 · 후 비교가 「한쪽 실행에만 있는 항목: trial-cooler, review5-cooler」 · 바뀐 지식을 id 로만 보였다 — 화면이 이름으로 말할 재료가 없었다."""
    a = je.knowledge_state([{'nodes': 2, 'rels': 1}], [{'a': 'cause:x', 't': 'CAUSES', 'b': 'fm:y'}],
                           [{'id': 'cause:x', 'labels': ['Cause'], 'props': {'name': '쿨러 핀 오염'}}, {'id': 'fm:y', 'labels': ['FailureMode'], 'props': {'name': '냉각 성능 상실'}}])
    b = je.knowledge_state([{'nodes': 2, 'rels': 0}], [],
                           [{'id': 'cause:x', 'labels': ['Cause'], 'props': {'name': '쿨러 핀 오염', 'prior': 0.2}}, {'id': 'rule:z', 'labels': ['Rule'], 'props': {}}])
    d = je.knowledge_diff(a, b)
    assert d['removed_rels'] == [{'from': 'cause:x', 'type': 'CAUSES', 'to': 'fm:y'}] and d['added_nodes'] == ['rule:z']
    assert d['names'] == {'cause:x': '쿨러 핀 오염', 'fm:y': '냉각 성능 상실'}          # 이름이 없는 항목(rule:z)은 지어내지 않는다
    before = je.new_run(path='decide', by='담당자', repeats=1, knowledge=a, results=[je.aggregate(ITEM, [judged()])])
    other = dict(ITEM, id='pump-leak', title='펌프 내부 누설')
    after = je.new_run(path='decide', by='담당자', repeats=1, knowledge=b, results=[je.aggregate(other, [judged()])])
    out = je.compare(before, after)
    assert (out['only_before'], out['only_after']) == (['cooler-auto'], ['pump-leak'])
    assert out['item_titles'] == {'cooler-auto': ITEM['title'], 'pump-leak': '펌프 내부 누설'}


def test_지난_처리_건에_맞는_정답표_항목이_없거나_여럿이면_처리_건_안쪽_번호와_경보_코드_없이_까닭을_말한다():
    candidate = {'instance': 'c3_cooling.a5727cb6-0000-4000-8000-000000000000', 'asset': 'HYD-01', 'pattern': 'COOLER_DEGRADATION', 'facts': {},
                 'judged_facts': {'plc_mode': 'REMOTE_AUTO'}}
    with pytest.raises(ValueError) as none:
        je.match_item([], candidate)
    with pytest.raises(ValueError) as many:
        je.match_item([ITEM, dict(ITEM, id='cooler-auto-2', title='쿨러 성능 저하 · 둘째')], candidate)
    for said in (str(none.value), str(many.value)):
        assert 'c3_cooling' not in said and 'COOLER_DEGRADATION' not in said and 'cooler-auto' not in said, said
    assert '「쿨러 성능 저하 · 둘째」' in str(many.value)


# ---------------------------------------------------------------- 지난 처리 건: 원인 · 근거는 등록된 판단의 기록에서
def _case(**variables):
    return {'proc_inst_id': 'c3_cooling.x', 'proc_inst_name': '쿨러', 'status': 'RUNNING', 'start_date': 't',
            'variables_data': [{'key': k, 'value': v} for k, v in variables.items()]}


DIAGNOSED = {'id': 'DEC-1', 'asset': 'HYD-01', 'status': 'SUBMITTED', 'recommended': 'skill:sop-cool-11', 'facts': {'plc_mode': 'REMOTE_AUTO'},
             'options': [{'id': 'skill:sop-cool-11', 'rank': 1, 'feasible': True, 'score': 3, 'violations': []}],
             'origin': {'pattern': 'COOLER_DEGRADATION', 'cause': 'cause:fouling', 'failureMode': 'fm:cooler-cooling-loss', 'cause_route': 'diagnosis',
                        'diagnosis': {'top_cause': 'cause:fouling', 'failure_mode': 'fm:cooler-cooling-loss', 'citations': ['rule:r1'],
                                      'causes': [{'id': 'cause:fouling', 'evidence': [{'id': 'evd:ts1', 'passed': True}, {'id': 'evd:vs1', 'passed': False}]}]}}}


def test_지난_처리_건의_원인과_근거는_에이전트가_옮겨_적은_글이_아니라_등록된_판단의_진단_기록에서_읽는다():
    """탐사 N1: 에이전트 결과의 cause · guide_card 는 모델이 옮겨 적은 글이고 서버가 대조하지 않는다 — 다른 원인 · 지어낸 근거를 적어도 채점에
    그대로 쓰였다. 원인은 판단 등록 도구가 진단 지식으로 확인해 받은 판단 기록(origin)의 것, 근거는 그 자리에서 다시 한 진단(origin.diagnosis)의 것이다."""
    case = _case(decision_id='DEC-1', asset='HYD-01', pattern='COOLER_DEGRADATION', cause='cause:fan-drive', failure_mode='fm:x',
                 guide_card={'citations': ['evd:made-up'], 'causes': [{'evidence': [{'id': 'evd:vs1', 'passed': True}]}]})
    cand = je.instance_candidate(case, {'DEC-1': DIAGNOSED}.get)
    assert (cand['cause'], cand['failure_mode']) == ('cause:fouling', 'fm:cooler-cooling-loss') and 'guide_card' not in cand
    j = je.worker_judgement(cand, DIAGNOSED)
    assert (j['cause'], j['failure_mode']) == ('cause:fouling', 'fm:cooler-cooling-loss')
    assert 'evd:ts1' in j['cited'] and 'rule:r1' in j['cited'] and 'evd:made-up' not in j['cited'] and 'evd:vs1' not in j['cited'], j['cited']
    assert je.score_judgement(ITEM, j)['checks']['cause']['ok']


def test_진단_기록이_없는_센서_진단_판단은_옮겨_적은_가이드_카드로_메우지_않고_채점하지_못한_까닭을_말한다():
    old = dict(DIAGNOSED, origin={k: v for k, v in DIAGNOSED['origin'].items() if k != 'diagnosis'})
    j = je.worker_judgement(je.instance_candidate(_case(decision_id='DEC-1'), {'DEC-1': old}.get), old)
    assert j['status'] == 'EMPTY' and '원인 진단' in j['reason'] and j['options'] == []


def test_부품으로_정한_구매_판단은_원인_채점_후보가_아니다():
    bought = dict(DIAGNOSED, origin={'pattern': 'SPARE_BELOW_MIN', 'cause_route': 'purchase-part', 'part': {'id': 'part:x'}})
    assert je.instance_candidate(_case(decision_id='DEC-1'), {'DEC-1': bought}.get) is None


@pytest.mark.parametrize('judged, found', [
    ({'plc_mode': 'REMOTE_AUTO', 'line_priority': 2}, 'cooler-line'),     # 정답표 화면의 넷 밖 사실도 판단 기록과 견준다
    ({'plc_mode': 'REMOTE_AUTO', 'line_priority': 1}, None),              # 다른 사실값의 처리 건은 그 항목에 맞지 않는다
    ({'plc_mode': 'REMOTE_AUTO'}, None),                                  # 판단이 읽지 않은 사실을 적은 항목은 대조하지 못한다
], ids=['사실 같음', '사실 다름', '판단이 읽지 않은 사실'])
def test_지난_처리_건은_정답표_항목의_가정_사실을_하나하나_판단_기록과_견줘_고른다(judged, found):
    """탐사 N6: 정답표가 적은 사실 가운데 화면의 넷(운전 모드 · 설비 상태 · 예비 펌프 · 팬 연속 운전) 밖의 것은 견주지 않아, PBL 학생이 자기 판단 입력을
    가정 사실로 적은 항목이 사실값이 다른 처리 건에도 맞는다고 보고 채점했다."""
    item = dict(ITEM, id='cooler-line', title='라인 우선순위 2', facts={'plc_mode': 'REMOTE_AUTO', 'line_priority': 2})
    candidate = {'asset': 'HYD-01', 'pattern': 'COOLER_DEGRADATION', 'facts': {}, 'judged_facts': judged}
    if found:
        assert je.match_item([item], candidate)['id'] == found
        return
    with pytest.raises(ValueError) as e:
        je.match_item([item], candidate)
    said = str(e.value)
    assert ('읽지 않아 비교할 수 없습니다' in said and 'line_priority' in said) if 'line_priority' not in judged else '정답표 항목이 없습니다' in said, said


def test_가정_사실_칸은_기본_제공_현장의_넷에_표_열에_이은_판단_입력을_그_형식의_칸으로_더한다():
    """탐사 N6. 같은 변수는 기본 제공 현장의 선택지가 이기고(값의 영역이 그 설비의 것), 판단 엔진이 가정으로 받지 않는 형식은 칸이 없다."""
    out = je.fact_choices([{'variable': 'line_priority', 'name': '라인 우선순위', 'typeRef': 'number'}, {'variable': 'shift_name', 'name': None, 'typeRef': 'enum'},
                           {'variable': 'plc_mode', 'name': '다른 이름', 'typeRef': 'string'}, {'variable': 'line_blob', 'name': '첨부', 'typeRef': 'json'},
                           {'variable': None, 'name': '변수 없음', 'typeRef': 'number'}])
    assert list(out) == [*je.FACT_CHOICES, 'line_priority', 'shift_name']
    assert out['plc_mode'] == je.FACT_CHOICES['plc_mode'] and out['line_priority'] == {'label': '라인 우선순위', 'number': True}
    assert out['shift_name'] == {'label': 'shift_name', 'text': True}
    candidate = {'asset': 'HYD-01', 'pattern': 'COOLER_DEGRADATION', 'facts': {}, 'judged_facts': {'plc_mode': 'REMOTE_AUTO'}}
    with pytest.raises(ValueError) as refused:
        je.match_item([dict(ITEM, facts={'line_priority': 2})], candidate, out)
    assert '가정 사실(라인 우선순위)' in str(refused.value), refused.value      # 문장은 변수 이름이 아니라 그 입력의 이름으로 말한다


def test_채점_후보는_AI_에이전트의_추천과_사람이_고른_안을_따로_싣는다():
    """2026-12-11 8회차 포털 B: 후보 표의 「AI 에이전트의 판단」 칸이 사람이 승인 때 고른 안(chosen_skill)을 보여, 다른 안을 고른 건은 AI 가 그 안을 낸 것처럼,
    반려한 건은 추천이 없는 것처럼 읽혔다. 채점은 AI 추천(판단 기록 recommended)으로 하니 후보도 그것을 싣고, 고른 안은 따로 둔다."""
    chose_other = je.instance_candidate(_case(decision_id='DEC-1', chosen_skill='skill:sop-cool-14'), {'DEC-1': DIAGNOSED}.get)
    rejected = je.instance_candidate(_case(decision_id='DEC-1'), {'DEC-1': DIAGNOSED}.get)
    assert (chose_other['recommended'], chose_other['chosen_skill']) == ('skill:sop-cool-11', 'skill:sop-cool-14')
    assert (rejected['recommended'], rejected['chosen_skill']) == ('skill:sop-cool-11', None)


def test_사람이_값을_바꿔_승인한_처리_건도_AI가_낸_그대로의_판단으로_채점한다():
    """값을 바꿔 승인하면 판단 기록은 그 값으로 다시 계산한 판이 된다 — 안은 바꾼 하나만 남고 1등은 다른 안이 된다. 채점이 그 판을 읽어, 「팬 최대 운전」을 추천한 AI 가 다른 안을 추천한 것으로
    나오고 틀렸다고 채점됐다(2026-12-26 9회차의 진짜 처리 건: 팬 100 %를 70 %로 바꿔 승인). 사람이 무엇을 승인했든 AI 의 점수는 같다."""
    fan = dict(DIAGNOSED['options'][0], score=1.2, reviewed_choice={'parameters': {'fan_pct': 70.0}, 'reference_name': '팬 최대 운전', 'reference_actions': []})
    tuned = dict(DIAGNOSED, options=[fan], recommended='skill:sop-cool-13', facts={'plc_mode': 'REMOTE_AUTO', 'fan100_hours': 2}, original_decision=DIAGNOSED)

    def graded(record):
        cand = je.instance_candidate(_case(decision_id='DEC-1', chosen_skill='skill:sop-cool-11'), {'DEC-1': record}.get)
        judged = je.worker_judgement(cand, record)
        return cand, judged, je.score_judgement(ITEM, judged)
    assert graded(tuned) == graded(DIAGNOSED)
    assert graded(tuned)[0]['recommended'] == 'skill:sop-cool-11' and graded(tuned)[2]['checks']['top']['ok']


# ---------------------------------------------------------------- 화면에 내는 글: 상태 코드 · 내부 번호가 새지 않는가
COOLER_ITEM = je.validate_item({'id': 'item-a', 'title': '쿨러 성능 저하', 'asset': 'HYD-01', 'pattern': 'COOLER_DEGRADATION', 'facts': {}, 'expected': {'cause': 'cause:a', 'failure_mode': 'fm:a'}, 'allowed_top': ['skill:fan'],
                         'forbidden': [{'skill': 'skill:wash', 'expect': 'not_recommended'}, {'skill': 'skill:load', 'expect': 'excluded'}], 'required_evidence': ['evd:a']})
COOLER_OPTIONS = [{'id': 'skill:fan', 'rank': 1, 'feasible': True, 'violations': []}, {'id': 'skill:wash', 'rank': 2, 'feasible': True, 'violations': []}, {'id': 'skill:load', 'rank': 3, 'feasible': True, 'violations': []}]


def test_정답표의_빠져야_할_조치는_판단에서_어떻게_됐는지_화면_말로_적는다():
    judged = {'status': 'EVALUATED', 'cause': 'cause:a', 'failure_mode': 'fm:a', 'recommended': 'skill:fan', 'options': COOLER_OPTIONS, 'cited': ['evd:a']}
    assert [d['got'] for d in je.score_judgement(COOLER_ITEM, judged)['checks']['forbidden']['detail']] == ['2순위', '제외되지 않고 3순위']


def test_판단이_나오지_않았으면_상태_코드가_아니라_판단_없음이라고_적는다():
    held = je.score_judgement(COOLER_ITEM, je.withheld('판단 보류: 근거가 없습니다'))
    assert held['score'] == 0 and [d['got'] for d in held['checks']['forbidden']['detail']] == ['판단 없음', '판단 없음'], held


def test_정답표에서_고를_조치에_판단이_후보로_삼지_않는_참고_절차와_업무_거래를_표시한다():
    """정답표의 「1순위로 허용되는 조치」 고르기에 90개가 나왔고 그 가운데 판단이 낼 수 있는 조치는 19개였다. 표시(reference)가 있는 것은 화면이 고르기에서 빼고 이름을 보일 때만 쓴다."""
    rows = [{'id': 'skill:fan', 'props': {'name': '팬 최대 운전', 'kind': 'control'}}, {'id': 'skill:doc', 'props': {'name': '참고 절차', 'kind': 'reference'}},
            {'id': 'skill:po', 'props': {'name': '발주', 'kind': 'transaction'}}, {'id': 'skill:off', 'props': {'name': '실행하지 않음', 'executable': False}}]
    assert je.golden_choices(rows)['skill'] == [{'id': 'skill:fan', 'name': '팬 최대 운전'}, *({'id': i, 'name': n, 'reference': True} for i, n in (('skill:doc', '참고 절차'), ('skill:po', '발주'), ('skill:off', '실행하지 않음')))]


def test_경로_안내에_개발자_말과_줄표로_이은_긴_문장이_없다():
    for text in je.PATH_NOTES.values():
        assert '조치 카드' not in text and '흔들리' not in text and ' — ' not in text, text
