"""판단 엔진 도구 본체(it/dmn-mcp/dmn_mcp/tools.py) — 봉투 · 등록 판정 · 카드 비교 칸 · 근거 조각 읽기, 그리고 kg-seed 그래프(seeded_graph)에
대어 보는 업무 원인 · 지식 확인. 엔진(agentsvc)과 그래프는 실제, 바깥(시계열 · 업무 시스템)은 부르지 않는 경로만 고른다.
"""
import importlib

import psycopg
import pytest

from conftest import ROOT, _compose_default, _compose_service, _dockerfile, _image_env, here


@pytest.fixture(scope='module')
def dmn():
    """dmn-mcp 컨테이너가 받는 환경(compose dmn-mcp environment, 주소만 이 PC)으로 도구 모듈을 가져온다 — 감지기와 같은 수집 계약
    (DAQ_PROFILE) 등을 가져올 때 읽는다."""
    copies, image_env, _ = _dockerfile('dmn-mcp')
    env = dict(_image_env(copies, image_env))          # 이미지 ENV(KG_TEMPLATES 등 — 저장소 자리로)
    env.update({k: here(_compose_default(v)) for k, v in _compose_service('dmn-mcp')['environment'].items() if not k.startswith('NEO4J_')})
    with pytest.MonkeyPatch.context() as mp:
        for k, v in env.items():
            mp.setenv(k, v)
        # 판단 엔진은 지식 질의 자리(KG_TEMPLATES)를 부를 때 읽으므로 이 모듈의 테스트가 도는 동안 환경을 그대로 둔다
        yield importlib.import_module('dmn_mcp.tools')


def raises(error):
    def fn():
        raise error
    return fn


@pytest.mark.parametrize('error, kind', [
    (ValueError('인자 틀림'), 'INVALID'),
    (('UNKNOWN', 'process 거절'), 'UNKNOWN'),          # NotRegistered(종류, 까닭) — 종류 그대로
    (('INVALID', '후보 0개'), 'INVALID'),
    (KeyError('options'), 'UNKNOWN'),                     # G2-18: 엔진 · 그래프 결함 — 옛 판은 INVALID 라 에이전트가 자기 인자 탓으로 알았다
    (TypeError('NoneType'), 'UNKNOWN'),
    (psycopg.errors.UndefinedColumn('column x does not exist'), 'INVALID'),   # 생성한 SQL 은 메타데이터로 고칠 수 있다(42xxx)
    (psycopg.OperationalError('connection refused'), 'UNKNOWN'),
    (RuntimeError('graph down'), 'UNKNOWN'),
], ids=['값_오류', '미등록_UNKNOWN', '미등록_INVALID', 'KeyError', 'TypeError', 'SQL_42', 'DB_연결', '그_밖'])
def test_도구는_어떤_실패든_같은_봉투로_답하고_종류를_가른다(dmn, error, kind):
    error = dmn.NotRegistered(*error) if isinstance(error, tuple) else error
    out = dmn.enveloped(raises(error))()
    assert out['result'] == 'error' and out['error_kind'] == kind and out['message']


def test_도구가_성공하면_ok_봉투다(dmn):
    assert dmn.enveloped(lambda: {'x': 1})() == {'result': 'ok', 'document': {'x': 1}}


@pytest.fixture
def graph_errors(neo4j_graph):
    """실제 Neo4j 드라이버가 낸 오류 둘: 부른 쪽이 준 질의 시간 한도를 넘김(바쁜 PC에서 막 켠 그래프의 첫 질의가 이랬다) · 질의 문법 결함."""
    import neo4j
    from neo4j import unit_of_work
    from hydcommon import graphdb

    @unit_of_work(timeout=0.05)
    def slow(tx):       # Neo4j 는 시간 한도를 몇 초 간격으로 검사한다 — 그 간격보다 확실히 긴 질의여야 늘 넘긴다(5천만은 한 번 한도 안에 끝났다)
        return tx.run('UNWIND range(1, 1000000000) AS x RETURN count(x) AS n').single()
    with graphdb.connect() as driver, driver.session() as s:
        with pytest.raises(neo4j.exceptions.ClientError) as late:
            s.execute_read(slow)
        with pytest.raises(neo4j.exceptions.CypherSyntaxError) as broken:
            s.run('MATCH (n RETURN n').consume()
    assert 'TransactionTimedOut' in late.value.code
    return late.value, broken.value


def test_그래프가_제때_답하지_않으면_도구는_다시_부를_수_있다고_답하고_원문은_학생_글에_싣지_않는다(dmn, graph_errors):
    """2026-12-17 3회차 포털 녹화: 막 켠 그래프의 첫 질의가 5초 한도를 넘긴 한 번이 「ClientError: {neo4j_code: …}」 UNKNOWN 으로 나가, 재생
    워커가 다시 불러 볼 새 없이 「AI 판단 등록 실패」로 굳었다. 그래프가 늦은 것은 아무것도 등록되지 않은 곧 풀릴 일(UNAVAILABLE)이고,
    질의 결함은 그대로 UNKNOWN 이다(「잠시 뒤 다시」로 가리지 않는다)."""
    late, broken = graph_errors
    out = dmn.enveloped(raises(late))()
    assert out == {'result': 'error', 'error_kind': 'UNAVAILABLE', 'message': '지식 그래프(Neo4j)가 제때 답하지 않았습니다'}
    assert dmn.enveloped(raises(broken))()['error_kind'] == 'UNKNOWN'


def test_판단_계산_중_그래프가_늦으면_아무것도_등록하지_않고_다시_부를_수_있는_실패로_남긴다(dmn, graph_errors):
    """판단 엔진이 계산 도중(지식 묶음 읽기) 그래프의 시간 한도 넘김을 만나면 — 그래프 읽기는 모두 제출 앞이다 — 판단 기록이
    SOURCE_UNAVAILABLE · retryable 이 되어 쓰기 도구가 UNAVAILABLE 로 답한다. 그래프는 실제 드라이버가 낸 오류를 돌려주는 자리만 바꿨다."""
    decide = importlib.import_module('agentsvc.decide')
    late, _ = graph_errors

    class LateGraph:
        def dmn(self):
            raise late
    rec = decide.decide(LateGraph(), decide.DecisionRegistry(), None, 'HYD-01', 'COOLER_DEGRADATION', {'id': 'cause:cooler-fouling'})
    assert (rec['status'], rec['error_code'], rec['retryable']) == ('FAILED', 'SOURCE_UNAVAILABLE', True)
    assert rec['error'] == '지식 그래프(Neo4j)가 제때 답하지 않았습니다' and 'submit' not in [s['name'] for s in rec['steps']]
    with pytest.raises(dmn.NotRegistered) as err:
        dmn.registered(rec, '조치 카드 판단')
    assert err.value.kind == 'UNAVAILABLE'


@pytest.mark.parametrize('rec, kind, phrase', [
    ({'status': 'FAILED', 'error_code': 'SUBMIT_REFUSED', 'submit_status': 409, 'error': '처리 범위가 다릅니다'}, 'INVALID', '처리 범위가 다릅니다'),
    ({'status': 'FAILED', 'error_code': 'SUBMIT_REFUSED', 'submit_status': 503, 'error': '잠시 뒤'}, 'UNKNOWN', '잠시 뒤'),
    ({'status': 'FAILED', 'error_code': 'SUBMIT_FAILED', 'error': 'timeout'}, 'UNKNOWN', 'process에 연결하거나'),
    # 판단에 쓸 값을 아직 받지 못함(곧 풀릴 수 있다) — 엔진 결함(UNKNOWN)과 갈라야 부른 쪽이 같은 인자로 다시 부를지 정한다
    ({'status': 'FAILED', 'error_code': 'SOURCE_UNAVAILABLE', 'retryable': True, 'error': '설비 상태가 16초 전 값에서 새로 들어오지 않았습니다'},
     'UNAVAILABLE', '새로 들어오지 않았습니다'),
    ({'status': 'FAILED', 'error_code': 'SOURCE_UNAVAILABLE', 'retryable': False, 'error': '설비 상태 응답이 HYD-01의 것이 아닙니다'},
     'UNKNOWN', 'HYD-01의 것이 아닙니다'),
    ({'status': 'REJECTED_BY_GUARDRAIL', 'steps': [{'name': 'guardrail', 'output': {'violations': ['V1']}}]}, 'UNKNOWN', 'V1'),
    ({'status': 'EVALUATED', 'result': {'options': []}, 'explanation': '규칙 불일치'}, 'INVALID', '후보가 0개'),
], ids=['process_거절_4xx', 'process_거절_5xx', '연결_실패', '값_아직_못_받음', '값을_읽을_수_없는_결함', '가드레일', '후보_0개'])
def test_쓰기_도구는_process가_저장한_판단만_성공으로_돌려준다(dmn, rec, kind, phrase):
    with pytest.raises(dmn.NotRegistered) as err:
        dmn.registered(rec, '조치 카드 판단')
    assert err.value.kind == kind and phrase in str(err.value)


def test_process가_저장한_판단은_그대로_돌려준다(dmn):
    rec = {'status': 'SUBMITTED', 'id': 'DEC-1'}
    assert dmn.registered(rec, '판단') is rec


@pytest.mark.parametrize('rec, outcome', [
    ({'status': 'EVALUATED', 'id': 'EVAL-1', 'result': {'options': [{'id': 'o1'}]}, 'recommended': 'o1'}, 'ranked'),
    ({'status': 'EVALUATED', 'id': 'EVAL-1', 'result': {'options': [{'id': 'o1'}]}, 'recommended': None}, 'no_feasible_option'),
    ({'status': 'EVALUATED', 'id': 'EVAL-1', 'result': {'options': []}}, 'no_candidates'),
    ({'status': 'REJECTED_BY_GUARDRAIL', 'id': 'EVAL-1', 'result': {'options': [{'id': 'o1'}]}}, 'guardrail_rejected'),
], ids=['순위', '전부_제외', '후보_없음', '가드레일'])
def test_읽기_평가는_결과_종류를_밝히고_저장되지_않은_id임을_알린다(dmn, rec, outcome):
    out = dmn.read_outcome(rec, '평가')
    assert out['outcome'] == outcome and 'EVAL-1' in out['notice'] and 'decision_id로 쓰지 않습니다' in out['notice']


def test_카드_비교_칸은_큰_근거를_빼고_뺀_것과_받는_법을_알린다(dmn):
    option = {'rank': 1, 'id': 'o1', 'sopId': 'SOP-1', 'name': '세척', 'feasible': True, 'score': 0.9,
              'rankingEvidence': ['x' * 9000], 'steps': [{'n': 1}], 'approver': {'name': '설비보전팀장'}}
    rec = {'id': 'EVAL-1', 'status': 'EVALUATED', 'result': {'options': [option]}, 'facts': {'a': 1, 'pm_context': {'big': 1}},
           'provenance': [{'variable': 'a', 'source': 'sys:mes', 'error': '닿지 않음', 'how': 'GET'}]}
    view = dmn.agent_view(rec)
    card = view['options'][0]
    assert 'rankingEvidence' not in card and 'steps' not in card and card['approver'] == '설비보전팀장'
    assert view['facts'] == {'a': 1} and view['facts_omitted'] == ['pm_context'] and view['source_errors'][0]['error'] == '닿지 않음'
    detail = dmn.agent_view(rec, 'SOP-1')['options'][0]['detail']
    assert detail['rankingEvidence'].endswith('…[truncated]') and len(detail['rankingEvidence']) <= dmn.DETAIL_FIELD_MAX_CHARS + 20


@pytest.fixture
def tools(dmn, seeded_graph):
    return dmn.DmnTools(kg=importlib.import_module('agentsvc.tools.mcp_kg').KnowledgeGraph())


@pytest.mark.parametrize('ref, field, offset, phrase', [
    ('없는참조', 'facts', 0, '없거나 만료'), ('없는참조', 'secret', 0, '조회 가능한 근거 칸'), ('없는참조', 'facts', -1, '0 이상의 정수'),
], ids=['없는_참조', '없는_칸', '음수_offset'])
def test_평가_근거_조각_읽기는_잘못된_참조_칸_자리를_거절한다(dmn, tools, ref, field, offset, phrase):
    with pytest.raises(ValueError, match=phrase):
        tools.read_evaluation_evidence(ref, None, field, offset)


def test_정기_정비_도래의_원인은_정비가_막는_고장의_원인이다(dmn, course_graph):
    """PREVENTED_BY 는 시작이 넣는 수업 지식(정기 정비 원문)에서 온다 — 학생 PC 의 시작 뒤 그래프(course_graph)로 본다. 기대값은 도구와 같은 질의를
    다시 돌려 얻지 않고(전수검사 02-11 — 같은 질의를 정답으로 지켰다) 그 지식을 넣은 문서(제공 문서 서명 묶음의 제안)에서 읽는다: 정기 정비 절차가
    막는 고장 유형과, 문서가 그 고장 유형의 원인으로 적은 것(사전 확률 순). 정비가 막지 않는 고장(쿨러 냉각 성능 상실)의 원인은 들지 않는다."""
    import json
    tools = dmn.DmnTools(kg=importlib.import_module('agentsvc.tools.mcp_kg').KnowledgeGraph())
    bundle = json.loads((ROOT / 'it/process/procsvc/course_extractions.json').read_text(encoding='utf-8'))['payload']['documents'].values()
    proposals = [doc['proposal'] for doc in bundle]
    prevented = {(p.get('link') or {}).get('failureMode') for pr in proposals for p in pr.get('procedures') or []
                 if (p.get('link') or {}).get('relation') == 'PREVENTED_BY'}
    causes = sorted(((c['prior'], c['id'], c['failure_mode']) for pr in proposals for c in (pr.get('knowledge') or {}).get('causes') or []
                     if c['failure_mode'] in prevented), reverse=True)
    assert prevented == {'fm:pump-volumetric-efficiency-loss'} and causes, '제공 문서의 정기 정비가 막는 고장 · 그 원인이 바뀌었다 — 이 시험의 기대도 함께 본다'
    out = tools.business_causes('HYD-02', 'PM_DUE')
    assert [(c['causeId'], c['failureModeId']) for c in out['causes']] == [(cid, fm) for _, cid, fm in causes]
    assert (out['top_cause'], out['failure_mode']) == (causes[0][1], causes[0][2])
    assert 'cause:cooler-fin-fouling' not in {c['causeId'] for c in out['causes']}
    # 다른 설비(문서가 새 항목으로 넣은 설비 — 가상 설비에 딸리지 않은 구성 요소)의 예방 절차가 막는 고장의 원인은 이 설비 정기 정비의 후보가 아니다.
    # 사전 확률이 가장 높아도 들지 않는다(전수검사 02-11 — 설비를 묻지 않던 질의는 이 원인을 1순위로 냈다)
    course_graph.query("CREATE (a:Asset {id:'asset:test-apu', code:'APU-T1', name:'시험 압축기'})-[:HAS_COMPONENT]->(c:Component {id:'comp:test-apu-valve', name:'시험 밸브'}) "
                       "CREATE (fm:FailureMode {id:'fm:test-apu-valve-stuck', name:'시험 밸브 고착'})-[:OCCURS_IN]->(c) "
                       "CREATE (fm)-[:PREVENTED_BY]->(:Skill {id:'skill:test-apu-pm', sopId:'SOP-TEST-APU-PM', kind:'work_order'}) "
                       "CREATE (:Cause {id:'cause:test-apu-valve-wear', name:'시험 밸브 마모', prior:0.99})-[:CAUSES]->(fm)")
    again = tools.business_causes('HYD-02', 'PM_DUE')
    assert again == out, [c['causeId'] for c in again['causes']]
    other = tools.business_causes('APU-T1', 'PM_DUE')
    assert [(c['causeId'], c['failureModeId']) for c in other['causes']] == [('cause:test-apu-valve-wear', 'fm:test-apu-valve-stuck')]


@pytest.mark.parametrize('call', ['business_causes', 'evaluate_cards'])
def test_재고_기준_이탈은_원인_경로가_아니라_구매_도구로_보낸다(dmn, tools, call):
    """G2-26: 옛 원인 경로는 경보의 부품이 아니라 모자란 모든 부품에서 사전 확률 1순위를 골랐다 — 구매는 부품이 근거다."""
    args = ('HYD-02', 'SPARE_BELOW_MIN') if call == 'business_causes' else ('HYD-02', 'SPARE_BELOW_MIN', 'cause:x', 'fm:x')
    with pytest.raises(ValueError, match='purchase_context'):
        getattr(tools, call)(*args)


@pytest.mark.parametrize('call, args, phrase', [
    ('business_causes', ('HYD-01', 'COOLER_DEGRADATION'), '업무 경보가 아닙니다'),
    ('dmn_rules', ('dec:없는-판단',), '등록되지 않은 Decision id'),
    ('precedents', ('fm:없는-고장',), '등록되지 않은 FailureMode id'),
    ('tradeoffs', (['skill:없는-스킬'],), '등록되지 않은 Skill id'),
], ids=['센서_경보', '없는_판단', '없는_고장', '없는_스킬'])
def test_지식에_없는_id는_빈_결과가_아니라_까닭과_함께_거절한다(dmn, tools, call, args, phrase):
    with pytest.raises(ValueError, match=phrase):
        getattr(tools, call)(*args)


def test_업무_근거에_없는_원인은_빈_결과가_아니라_까닭과_함께_거절한다(dmn, course_graph):
    """정기 정비 도래의 원인은 정비가 막는 고장의 원인만 받는다 — 그 지식(정기 정비 원문)은 시작이 넣는 수업 지식이라 시작 뒤 그래프로 본다
    (기본 시드만 있는 그래프에서는 예방 정비 지식이 없다는 까닭이 먼저 나온다 — card.business_knowledge_missing)."""
    tools = dmn.DmnTools(kg=importlib.import_module('agentsvc.tools.mcp_kg').KnowledgeGraph())
    with pytest.raises(ValueError, match='업무 근거'):
        tools.evaluate_cards('HYD-02', 'PM_DUE', 'cause:없는-원인', 'fm:x')


@pytest.mark.parametrize('incident', ['', '  ', None], ids=['빈_값', '공백', '없음'])
def test_처리_건_incident_없이는_판단도_구매도_제출하지_않는다(dmn, tools, incident):
    with pytest.raises(ValueError, match='incident'):
        tools.submit_decision('HYD-01', 'COOLER_DEGRADATION', 'cause:x', 'fm:x', incident)
    with pytest.raises(ValueError, match='incident'):
        tools.submit_purchase('HYD-02', 'P-PMP-SEAL', incident)


def test_가정_사실로는_판단을_제출하지_않는다(dmn, tools):
    with pytest.raises(ValueError, match='가정 facts'):
        tools.submit_decision('HYD-01', 'COOLER_DEGRADATION', 'cause:x', 'fm:x', 'INC-1', overrides={'plc_mode': 'LOCAL'})


@pytest.mark.parametrize('reachable', [True, False], ids=['그래프_있음', '그래프_없음'])
def test_건강은_지금_그래프에_닿는지다(dmn, seeded_graph, monkeypatch, reachable):
    if not reachable:
        monkeypatch.setenv('NEO4J_URI', 'bolt://127.0.0.1:9')      # 바깥(그래프)이 꺼진 자리
    assert dmn.DmnTools(kg=importlib.import_module('agentsvc.tools.mcp_kg').KnowledgeGraph()).health() == {'neo4j': reachable}



# ---------------------------------------------------------------- 판단 등록은 지금 진단의 1순위 원인으로만(실제 dmn-mcp · 설비 · 그래프)
from test_decide import cooling  # noqa: E402,F401 — HYD-01 쿨러 오염이 진행돼 유온이 경보선 위에 머문 설비(30분 보고)


def _submit(cooling, asset, cause):
    from procsvc import mcp_check
    cooling.report(asset)                    # 설비는 1초마다 보고한다 — 등록 도구가 그 자리에서 하는 원인 진단의 관측 구간이 지금까지 이어진다
    spec = mcp_check.normalize({'type': 'http', 'url': cooling.stack.tools['hyd-dmn']['url']})
    out = mcp_check.call_effect(spec, 'submit_decision', {'asset': asset, 'pattern': 'COOLER_DEGRADATION', 'cause': cause,
                                                          'failure_mode': 'fm:cooler-cooling-loss', 'incident': 'INC-없는-사건'}, timeout=60)
    assert out['status'] == 'ok', out
    import json
    return json.loads(out['result']['text'])


def test_판단_등록은_지금_원인_진단의_1순위가_아닌_원인이나_보류된_진단으로는_하지_않는다(dmn, cooling):
    """전수검사 02-2 · 탐사 N1: 판단 등록은 원인이 진단 지식(T1)에 있기만 하면 받아, 보류된 진단 뒤에도 · 1순위가 아닌 원인으로도 판단이 등록됐다.
    등록 도구가 그 자리에서 진단을 다시 해 1순위 원인만 받는다. 1순위 원인은 진단을 지나 카드를 process 에 보내는 데까지 간다 — 처리 건의 에이전트
    단계 밖에서 부른 등록이라 process 가 그 까닭으로 접수하지 않는다(다른 까닭으로 막혔으면 그 문장이 아니다).
    냉각 효율이 정상인 설비(HYD-03)는 문서의 진단 규칙(냉각 효율 70 % 미만이면 핀 오염)이 맞지 않아 진단이 보류다(탐사 C1)."""
    not_top = _submit(cooling, 'HYD-01', 'cause:fan-drive-fault')
    assert not_top['result'] == 'error' and '1순위가 아닙니다' in not_top['message'] and '「쿨러 핀 오염」' in not_top['message'], not_top
    top = _submit(cooling, 'HYD-01', 'cause:cooler-fin-fouling')
    assert top['result'] == 'error' and top['message'].startswith('판단을 등록하지 못했습니다 — 흐름 엔진(process)이 판단 등록을 거절했습니다 (HTTP 409): '
                                                                  '판단은 경보로 열린 처리 건의 에이전트 단계 안에서만 접수합니다'), top
    healthy = _submit(cooling, 'HYD-03', 'cause:cooler-fin-fouling')
    assert healthy['result'] == 'error' and '원인 진단이 보류라' in healthy['message'] and '진단 규칙' in healthy['message'], healthy


# ---------------------------------------------------------------- 보류된 진단: 다시 부를 수 있는가(UNAVAILABLE) · 다시 불러도 같은가(INVALID)
class _Tsdb:
    """시계열 DB 자리(판단 엔진 밖): 그 설비의 유온(TS1) 최신 값과 나이(초). age=None 이면 그 설비의 값이 하나도 없다."""
    def __init__(self, age):
        self.age = age

    def latest(self, asset, tag):
        return (None, None) if self.age is None else (55.0, self.age)


@pytest.fixture
def ingest(dmn, monkeypatch):
    """설비 데이터 수집기(connect-ingest)의 /healthz 자리(판단 엔진 밖) — 실제 HTTP 로 답한다. state['ok'] 로 정상 · 이상을 바꾼다."""
    import http.server
    import json
    import threading
    from agentsvc.tools import mcp_prom
    state = {'ok': True}

    class Health(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            body = json.dumps({'ok': state['ok']}).encode()
            self.send_response(200 if state['ok'] else 503)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Health)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setattr(mcp_prom, 'INGEST_URL', f'http://127.0.0.1:{server.server_port}/healthz')
    yield state
    server.shutdown()


@pytest.mark.parametrize('asset, age, ingest_ok, kind, phrase', [
    ('APU-01', None, True, 'INVALID', '이 시스템이 수집하지 않는 설비는'),     # 학생 현장의 설비 — 유온 값이 앞으로도 없다
    ('HYD-01', None, True, 'UNAVAILABLE', '유온(TS1) 값이 시계열 DB에 없습니다'),  # 수집하는 설비의 첫 값이 아직(켜진 직후)
    ('HYD-01', 999, True, 'UNAVAILABLE', '초 전 것입니다'),                       # 낡은 값 — 수집이 다시 돌면 풀린다
    ('APU-01', None, False, 'UNAVAILABLE', '수집기(connect-ingest)가 정상이 아니라고'),   # 수집기 이상 — 그 까닭으로 말한다
], ids=['수집하지_않는_설비', '수집하는_설비_첫_값_전', '낡은_값', '수집기_이상'])
def test_보류된_진단은_다시_불러도_같을_때만_INVALID이고_풀릴_수_있으면_UNAVAILABLE이다(dmn, ingest, asset, age, ingest_ok, kind, phrase):
    """판단 등록 도구는 원인 진단이 보류면 등록하지 않는다. 다시 부를 수 있다(UNAVAILABLE)고 하면 에이전트가 같은 호출을 되풀이한다 — 이 시스템이
    수집하지 않는 설비는 유온 값이 아예 없어 다시 불러도 같은데도 늘 UNAVAILABLE 이었다. 진단(diagnose)과 등록 검사는 실제 코드다."""
    ingest['ok'] = ingest_ok
    tools = dmn.DmnTools(kg=object(), tsdb=_Tsdb(age))            # 데이터 신뢰 검사에서 보류되므로 지식 지도는 부르지 않는다
    out = dmn.enveloped(lambda: tools._submitted_diagnosis(asset, 'COOLER_DEGRADATION', 'cause:x', 'fm:x', None))()
    assert out['result'] == 'error' and out['error_kind'] == kind, out
    assert '원인 진단이 보류라 판단을 등록하지 않았습니다' in out['message'] and phrase in out['message'], out
