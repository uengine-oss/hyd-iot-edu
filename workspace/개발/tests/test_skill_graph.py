"""조치 방법(스킬) 지식 쓰기(procsvc/skill_graph.py) — 실제 그래프(compose neo4j 이미지 + kg-seed 와 같은 시드). 한 트랜잭션 · 영수증 · 낙관적 판본."""
import uuid

import pytest

from procsvc import skill_graph
from procsvc.main import SKILL_Q

VALUES = {'name': '시험 조치', 'description': '시험', 'kind': 'work_order', 'sopId': 'SOP-TEST-01', 'failureMode': None, 'relation': 'REMEDIED_BY',
          'steps': ['본다', '적는다'], 'approver': 'role:maint-mgr', 'affects': None}


@pytest.fixture
def session(course_graph):                                   # 수업 지식(FailureMode 등)이 든 학생 PC 그래프 — kg-seed 만으로는 대상이 없다
    with course_graph.driver.session() as s:
        yield s, course_graph


def fm_id(graph):
    return graph.query('MATCH (f:FailureMode) RETURN f.id AS id ORDER BY f.id LIMIT 1')[0]['id']


def test_같은_요청을_다시_보내면_같은_결과를_돌려주고_두_번_만들지_않는다(session):
    s, graph = session
    rid, values = str(uuid.uuid4()), dict(VALUES, failureMode=fm_id(graph))
    first = skill_graph.write(s, SKILL_Q, 'skill:test-once', values, create=True, request_id=rid, by='user:me')
    again = skill_graph.write(s, SKILL_Q, 'skill:test-once', values, create=True, request_id=rid, by='user:me')
    assert first == again
    assert graph.query("MATCH (k:Skill {id:'skill:test-once'}) RETURN count(k) AS n")[0]['n'] == 1


def test_같은_요청_번호로_다른_내용을_보내면_충돌로_거절한다(session):
    s, graph = session
    rid, values = str(uuid.uuid4()), dict(VALUES, failureMode=fm_id(graph))
    skill_graph.write(s, SKILL_Q, 'skill:test-two', values, create=True, request_id=rid, by='user:me')
    with pytest.raises(skill_graph.Conflict):
        skill_graph.write(s, SKILL_Q, 'skill:test-two', dict(values, name='다른 이름'), create=True, request_id=rid, by='user:me')


def test_쓸_수_없는_관계는_학생이_고를_말로_거절한다(session):
    s, graph = session
    with pytest.raises(ValueError) as refused:
        skill_graph.write(s, SKILL_Q, 'skill:test-rel', dict(VALUES, failureMode=fm_id(graph), relation='CAUSED_BY'), create=True, by='user:me')
    assert "관계 'CAUSED_BY'" in str(refused.value) and '근본 조치 · 완화 조치 · 예방 조치' in str(refused.value)


def test_다른_설비의_고장에는_이_시스템_정비_시스템의_조치_방법을_만들지_않고_까닭과_길을_말한다(session):
    """화면 조치 방법은 이 시스템의 CMMS 가 정비 요청을 내는 조치다 — 문서가 새 항목으로 넣은 다른 설비(설비에 딸리지 않은 구성 요소)의 고장에 만들면
    그 설비의 정비를 이 시스템 CMMS 가 한다고 지식 지도에 적게 된다(문서 적재의 수행 시스템 판정과 같은 규칙). 이 시스템 설비의 고장은 그대로 만들어진다."""
    s, graph = session
    graph.query("CREATE (:Component {id:'comp:test-apu-piping', name:'시험 배관'}) "
                "WITH 1 AS x MATCH (c:Component {id:'comp:test-apu-piping'}) "
                "CREATE (:FailureMode {id:'fm:test-apu-leak', name:'시험 공기 누설'})-[:OCCURS_IN]->(c)")
    with pytest.raises(ValueError) as refused:
        skill_graph.write(s, SKILL_Q, 'skill:test-apu', dict(VALUES, failureMode='fm:test-apu-leak'), create=True, by='user:me')
    assert '이 시스템이 운영하는 설비의 고장이 아니라' in str(refused.value) and '승인 뒤 MCP 호출' in str(refused.value)
    assert graph.query("MATCH (k:Skill {id:'skill:test-apu'}) RETURN k.id AS id") == []
    made = skill_graph.write(s, SKILL_Q, 'skill:test-plant', dict(VALUES, failureMode=fm_id(graph), sopId='SOP-TEST-02'), create=True, by='user:me')
    assert made and graph.query("MATCH (:System {id:'sys:cmms'})-[:HAS_SKILL]->(k:Skill {id:'skill:test-plant'}) RETURN k.id AS id")
    # 만든 조치 방법을 다른 고장 유형으로 옮기는 길(고치기)도 같은 판정이다 — 그 길로 다른 설비의 고장에 붙이면 만들기에서 막은 것과 같은 지식이 됐다.
    # 거절 문장은 고장 유형을 이름으로 부르고, 조치 방법은 원래 고장 유형에 그대로 이어져 있다
    with pytest.raises(ValueError) as moved:
        skill_graph.write(s, SKILL_Q, 'skill:test-plant', dict(name='시험 조치', description='시험', failureMode='fm:test-apu-leak', relation='REMEDIED_BY'),
                          expected_revision=made['revision'], by='user:me')
    assert '고장 유형 「시험 공기 누설」은 이 시스템이 운영하는 설비의 고장이 아니라' in str(moved.value) and '옮길 수 없습니다' in str(moved.value), str(moved.value)
    assert graph.query("MATCH (f:FailureMode)-[:REMEDIED_BY]->(:Skill {id:'skill:test-plant'}) RETURN f.id AS id") == [{'id': fm_id(graph)}]
    with pytest.raises(ValueError, match='고른 고장 유형이 지금 지식에 없거나'):
        skill_graph.write(s, SKILL_Q, 'skill:test-plant', dict(name='시험 조치', description='시험', failureMode='fm:test-none', relation='REMEDIED_BY'),
                          expected_revision=made['revision'], by='user:me')


def test_없는_스킬을_고치면_그_스킬_이름으로_KeyError(session):
    s, _ = session
    with pytest.raises(KeyError) as missing:
        skill_graph.write(s, SKILL_Q, 'skill:no-such', dict(VALUES), create=False, expected_revision='x', by='user:me')
    assert missing.value.args == ('skill:no-such',)


def test_쓰기마다_영수증_유일_제약을_새로_만들지_않는다(neo4j_graph):
    with neo4j_graph.driver.session() as s:
        with pytest.raises((ValueError, KeyError)):          # 빈 그래프 — 고장 유형이 없어 쓰기는 사유로 멈춘다(제약을 만드는지만 본다). 인자 실수(TypeError)로는 지나가지 않는다
            skill_graph.write(s, SKILL_Q, 'skill:x', dict(VALUES, failureMode='fm:none'), create=True, by='user:me')
    names = [r['name'] for r in neo4j_graph.query('SHOW CONSTRAINTS YIELD name RETURN name')]
    assert 'knowledge_edit_id' not in names                 # 제약은 그래프 적재 때 한 곳(constraints.cypher v2_knowledgeedit_id)


# ---------------------------------------------------------------- 화면에서 만든 조치 방법이 판단까지 닿는가 (전수검사 10-G1 · G2 · G3)
COOLING_LOSS = 'fm:cooler-cooling-loss'


def _new_skill(world, **change):
    body = dict(name='쿨러 호스 교체', description='시험', sopId='SOP-MY-21', failureMode=COOLING_LOSS, relation='REMEDIED_BY', kind='work_order',
                steps='호스를 잠근다\n호스를 바꾼다', approver='role:maint-mgr', by='user:me', request_id=str(uuid.uuid4()))
    return world.api('POST', '/api/kg/skills', dict(body, **change))


def test_화면에서_고장_유형에_연결한_작업지시_조치_방법은_그_고장의_판단_후보로_나오고_그_SOP_로_작업지시를_낸다(world, course_graph):
    """수업 지식의 후보 규칙은 문서가 경보 · 원인 조건으로 진술한 것뿐이라, 화면에서 만든 조치 방법은 저장만 되고 어느 판단에도 나오지 않았다
    (적용 규칙 칸 「없음」). 원자 조치도 없어, 나왔더라도 승인 뒤 그 SOP 가 아니라 일반 점검 오더가 나갔다."""
    import json, urllib.request
    from test_neo4j_seed import problems
    status, made = _new_skill(world)
    assert status == 200, made
    assert [r['id'] for r in made['rules']] == ['rule:cand-cooler-cooling-loss'], '이 고장 유형으로 고르는 후보 규칙에 합류한다'
    assert made['actions'] == [{'code': 'WO_CREATE', 'name': '정비 작업지시 발행', 'kind': 'transaction', 'value': 'SOP-MY-21'}]
    assert problems(course_graph) == [], '만든 규칙이 다음 시작의 지식 되읽기 검사(seed_checks)를 지나야 한다 — 걸리면 시스템이 켜지지 않는다'
    world.plant.inject('HYD-01', 'cooler_degradation', severity='moderate')
    world.settle(1800)
    world.reported_for('HYD-01')
    req = urllib.request.Request(world.stack.services['agent'].url + '/api/agent/decide',
                                 data=json.dumps({'asset': 'HYD-01', 'pattern': 'COOLER_DEGRADATION'}).encode(),
                                 headers={'Content-Type': 'application/json'}, method='POST')
    with urllib.request.urlopen(req, timeout=120) as r:
        judged = json.loads(r.read())
    assert judged['status'] == 'EVALUATED', judged.get('error') or judged.get('explanation')
    cards = {o['id']: o for o in judged['result']['options']}
    mine = cards.get('skill:sop-my-21')
    assert mine, f"화면에서 만든 조치 방법이 후보에 없다: {sorted(cards)}"
    assert {'skill:sop-cool-11', 'skill:sop-cool-14'} <= set(cards), '수업 문서의 후보는 그대로다'
    assert mine['feasible'] and mine['approver']['id'] == 'role:maint-mgr'
    assert mine['window'].get('undecided') is True and 'immediate' not in mine['window'], mine['window']      # 단계에 설비를 세우는지도 언제인지도 적지 않았다 — 「즉시」로 채우지 않는다
    assert [(a['code'], a['value']) for a in mine['actions']] == [('WO_CREATE', 'SOP-MY-21')]
    from procsvc.instances import action_kind
    from procsvc.work_orders import request_for_option
    assert action_kind(mine) == 'work_order'
    item = request_for_option(mine)
    assert (item['sop'], item['value'], item['source']) == ('SOP-MY-21', 'SOP-MY-21', 'approved-action')


def test_같은_고장_유형에_둘째_조치_방법을_연결하면_같은_후보_규칙에_합류한다(world, course_graph):
    assert _new_skill(world)[0] == 200
    status, second = _new_skill(world, sopId='SOP-MY-22', name='쿨러 호스 점검', relation='MITIGATED_BY')
    assert status == 200 and [r['id'] for r in second['rules']] == ['rule:cand-cooler-cooling-loss'], second
    rules = course_graph.query("MATCH (:DecisionTable {id:'dt:action-candidates'})-[:HAS_RULE]->(r:Rule)-[t:TESTS]->(:InputData {id:'in:failure-mode'}) "
                                    "WHERE t.value = $fm RETURN r.id AS id, r.`when` AS w", fm=COOLING_LOSS)
    assert rules == [{'id': 'rule:cand-cooler-cooling-loss', 'w': "failure_mode == 'fm:cooler-cooling-loss'"}]


def test_문서가_고장_유형만으로_고르는_후보_규칙을_적재했어도_화면_조치_방법은_화면_몫의_규칙에만_잇는다(world, course_graph):
    """탐사 C4 · 2026-11-13 03-19: 화면 조치 방법이 「고장 유형만 보는 후보 규칙 전부」(문서가 적재한 것 포함)에 OUTPUTS 로 이어져, 그 관계가 문서
    그래프의 것으로 세어져 문서의 개정 · 되돌리기를 묶었다. 화면 몫의 규칙(rule:cand-…)을 따로 두고 그것에만 잇는다."""
    course_graph.query("MATCH (t:DecisionTable {id:'dt:action-candidates'}), (i:InputData {id:'in:failure-mode'}) "
                       "CREATE (r:Rule {id:'rule:doc-cooling-loss-any', order:900, effect:'SELECT', `when`:\"failure_mode == 'fm:cooler-cooling-loss'\", "
                       "_manual_document:'doc-x'}) CREATE (t)-[:HAS_RULE]->(r) CREATE (r)-[:TESTS {operator:'==', value:$fm}]->(i)", fm=COOLING_LOSS)
    status, made = _new_skill(world)
    assert status == 200 and [r['id'] for r in made['rules']] == ['rule:cand-cooler-cooling-loss'], made
    assert course_graph.query("MATCH (r:Rule {id:'rule:doc-cooling-loss-any'})-[:OUTPUTS]->(k:Skill {sopId:'SOP-MY-21'}) RETURN k.id AS id") == [],         '문서의 후보 규칙에 화면 조치 방법을 이었다'


@pytest.mark.parametrize('relation', [None, ''], ids=['관계 없음', '빈 관계'])
def test_조치_방법을_고장_유형에_다시_이을_때_관계가_비면_근본_조치로_채우지_않고_고르라고_한다(session, relation):
    """전수검사 02-4 · 코디네이터(F1 → F3): 고치기 길이 관계가 비면 「근본 조치」를 넣었다 — 사람이 고르지 않은 값이 후보 규칙 합류와 근본 조치
    판정을 정했다. 그래프 쓰기는 비어 있는 관계를 받지 않는다 — 포털의 고치기 길이 먼저 거치는 관계 검사(kgadmin.validate_skill)도 같은 기본값을 지우고 비면
    거절한다(그 판정은 test_kgadmin 이 본다)."""
    s, graph = session
    fm = fm_id(graph)
    made = skill_graph.write(s, SKILL_Q, 'skill:test-relink', dict(VALUES, sopId='SOP-TEST-09', failureMode=fm), create=True, by='user:me')
    rev = next(r['revision'] for r in made if r['skillId'] == 'skill:test-relink') if isinstance(made, list) else made['revision']
    with pytest.raises(ValueError) as refused:
        skill_graph.write(s, SKILL_Q, 'skill:test-relink', dict(VALUES, failureMode=fm, relation=relation), create=False, expected_revision=rev, by='user:me')
    assert '관계를 고르세요' in str(refused.value), refused.value
    assert graph.query("MATCH (:FailureMode {id:$fm})-[m]->(:Skill {id:'skill:test-relink'}) RETURN type(m) AS t", fm=fm) == [{'t': 'REMEDIED_BY'}]


def test_예방_조치로_연결한_조치_방법은_경보_대응_후보_규칙을_만들지_않는다(world, course_graph):
    status, made = _new_skill(world, relation='PREVENTED_BY')
    assert status == 200 and made['rules'] == [], made
    assert course_graph.query("MATCH (r:Rule {id:'rule:cand-cooler-cooling-loss'}) RETURN r.id AS id") == []


@pytest.mark.parametrize('change, says', [
    ({'kind': 'control'}, '설비 명령 조치 방법은 이 화면에서 만들 수 없습니다'),
    ({'approver': ''}, '승인 역할을 고르세요'),
], ids=['설비 명령 종류 — 명령 · 값을 정할 칸이 없다', '승인 역할 없음 — 서버가 지어 넣지 않는다'])
def test_화면에서_만들_수_없는_조치_방법은_저장하지_않고_까닭과_길을_말한다(world, course_graph, change, says):
    status, out = _new_skill(world, **change)
    assert status == 400 and says in out['detail'], out
    assert course_graph.query("MATCH (k:Skill {sopId:'SOP-MY-21'}) RETURN k.id AS id") == []
    assert course_graph.query("MATCH (r:Rule {id:'rule:cand-cooler-cooling-loss'}) RETURN r.id AS id") == [], '거절한 저장이 규칙을 남겼다'


# ---------------------------------------------------------------- 화면에서 만든 조치 방법 지우기
def _shape(graph):
    """조치 방법 둘레의 그래프 모양(영수증 · 잠금 노드는 뺀다): 종류별 노드 수와 관계 수."""
    nodes = graph.query('MATCH (n) WHERE n:Skill OR n:Step OR n:Rule OR n:FailureMode UNWIND labels(n) AS l RETURN l, count(*) AS n ORDER BY l')
    rels = graph.query('MATCH (a)-[r]->(b) WHERE a:Skill OR b:Skill OR a:Rule OR b:Rule RETURN type(r) AS t, count(*) AS n ORDER BY t')
    return nodes, rels


def test_화면에서_만든_조치_방법을_지우면_그_단계와_화면이_만든_후보_규칙까지_없어져_만들기_전_지식으로_돌아간다(session):
    """전에는 화면에서 만든 조치 방법을 지우는 길이 없어 목록과 판단 후보에 영구히 남았다."""
    s, graph = session
    before = _shape(graph)
    made = skill_graph.write(s, SKILL_Q, 'skill:sop-test-01', dict(VALUES, failureMode=fm_id(graph)), create=True, by='user:me')
    assert made['rules'] and _shape(graph) != before
    rid = str(uuid.uuid4())
    out = skill_graph.remove(s, 'skill:sop-test-01', by='user:me', request_id=rid)
    assert (out['deleted'], out['sopId'], out['decision_cases']) == (True, 'SOP-TEST-01', 0) and out['removed_rules']
    assert _shape(graph) == before
    assert skill_graph.remove(s, 'skill:sop-test-01', by='user:me', request_id=rid) == out           # 같은 요청을 다시 보내도 같은 결과(영수증)
    with pytest.raises(KeyError):
        skill_graph.remove(s, 'skill:sop-test-01', by='user:me')                                     # 이미 없는 것은 없다고 말한다


def test_같은_고장_유형에_다른_화면_조치_방법이_남아_있으면_후보_규칙은_남긴다(session):
    s, graph = session
    fm = fm_id(graph)
    skill_graph.write(s, SKILL_Q, 'skill:sop-test-01', dict(VALUES, failureMode=fm), create=True, by='user:me')
    skill_graph.write(s, SKILL_Q, 'skill:sop-test-02', dict(VALUES, sopId='SOP-TEST-02', name='둘째 조치', failureMode=fm), create=True, by='user:me')
    out = skill_graph.remove(s, 'skill:sop-test-01', by='user:me')
    assert out['removed_rules'] == []
    assert graph.query("MATCH (r:Rule)-[:OUTPUTS]->(k:Skill) WHERE r.id STARTS WITH 'rule:cand-' RETURN k.id AS id") == [{'id': 'skill:sop-test-02'}]


def test_문서에서_적재한_조치_방법과_문서의_규칙이_가리키는_조치_방법은_지우지_않고_그_문서를_되돌리라고_말한다(session):
    s, graph = session
    owned = graph.query('MATCH (k:Skill) WHERE k._manual_document IS NOT NULL RETURN k.id AS id ORDER BY k.id LIMIT 1')[0]['id']
    with pytest.raises(skill_graph.Conflict, match='문서 등록'):
        skill_graph.remove(s, owned, by='user:me')
    skill_graph.write(s, SKILL_Q, 'skill:sop-test-01', dict(VALUES, failureMode=fm_id(graph)), create=True, by='user:me')
    graph.query("MATCH (k:Skill {id:'skill:sop-test-01'}) CREATE (:Rule {id:'rule:doc-warns', effect:'WARN'})-[:APPLIES_TO]->(k)")
    with pytest.raises(skill_graph.Conflict, match='rule:doc-warns'):
        skill_graph.remove(s, 'skill:sop-test-01', by='user:me')
    assert graph.query("MATCH (k:Skill) WHERE k.id IN [$a, 'skill:sop-test-01'] RETURN count(k) AS n", a=owned)[0]['n'] == 2


def test_화면에서_만든_조치_방법_목록은_문서에서_온_것을_빼고_준다(session):
    s, graph = session
    assert skill_graph.screen_skills(s) == []                                    # 시작 지식의 조치 방법은 모두 문서의 것이다
    skill_graph.write(s, SKILL_Q, 'skill:sop-test-01', dict(VALUES, failureMode=fm_id(graph)), create=True, by='user:me')
    assert skill_graph.screen_skills(s) == [{'id': 'skill:sop-test-01', 'sopId': 'SOP-TEST-01', 'name': '시험 조치'}]
