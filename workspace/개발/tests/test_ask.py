"""에이전트에게 질문하기(procsvc/ask.py) — 학생 화면에 보이는 준비 · 실패 문장(내부어 없이 할 일), 고를 수 있는 에이전트가 질문에 쓰는 도구 서버,
답의 수치 · ID 대조 표기."""
import json
import re
import uuid
from datetime import timedelta

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from conftest import DEFINITIONS, ask_question, task_of
from hydcommon.handover_tools import QUESTION_READS
from hydcommon.timeutil import parse_iso
from procsvc import ask, procdb

INTERNAL = re.compile(r'AGENT_BRIDGE|PROCESS_MODE|legacy|\.env|http://|Error\b|Exception|[A-Z][a-z]+Error|RuntimeError|워커|일꾼|엔진|계약|세션')


@pytest.mark.parametrize('probe, ready', [
    ({'reachable': True, 'health': {'status': 'ok', 'ai_mode': 'replay', 'replay_questions': ['질문 하나']}}, True),
    ({'reachable': False, 'url': 'http://agent-worker:8097', 'error': 'HTTPError: HTTP Error 503: Service Unavailable'}, False),
    ({'reachable': False, 'url': 'http://agent-worker:8097', 'error': 'URLError: <urlopen error [Errno 111] Connection refused>'}, False),
], ids=['켜짐(재생)', '켜지는 중(503)', '꺼짐'])
def test_질문_준비_상태는_AI_실행기_상태만으로_정하고_학생이_할_일을_말한다(probe, ready):
    out = ask.readiness(lambda: probe)
    assert out['ready'] is ready
    if ready:
        assert out['reason'] is None and out['worker']['replay_questions'] == ['질문 하나']
    else:
        assert out['reason'] == ask.NOT_READY and not INTERNAL.search(out['reason'])
        assert probe['url'] not in str(out) and probe['error'] not in str(out)


def test_처리_흐름_서비스가_켜지는_중이면_질문_화면은_기다리라고만_말한다():
    app = FastAPI()
    ask.register(app, runtime_factory=lambda: None, definitions_dir=DEFINITIONS, worker_probe=lambda: {'reachable': True})
    response = TestClient(app).get('/api/ask/status')
    assert (response.status_code, response.json()['detail']) == (503, ask.RUNTIME_NOT_READY)


@pytest.mark.parametrize('value', ['not-a-uuid', '1234'], ids=['글', '짧은 수'])
def test_요청_번호_형식이_틀리면_라이브러리_영문_대신_학생_문장으로_거절한다(value):
    with pytest.raises(ValueError) as refused:
        ask.request_uuid(value)
    assert str(refused.value) == ask.BAD_REQUEST_ID


# ---------------------------------------------------------------- 수치 · ID 대조 — 답에 적힌 그대로 보인다
@pytest.mark.parametrize('claimed, output, missing', [
    ('HYD-01 온도는 61.5도이고 내일은 70도로 오릅니다', '{"asset": "HYD-01", "temp": 61.5}', ['70']),
    ('0.5% 증가, 2026-10-30 기준', '{"rate": 0.5}', ['2026-10-30']),                         # 날짜는 통째로 하나의 값
    ('70.0도 · 1,200건', '{"t": 70, "n": 1200}', []),                                        # 표기만 다른 같은 수
    ('11:45 에 기록됨', '{"at": "2026-10-30T10:30:00"}', ['11:45']),
    ('SOP-COOL-13이며 HYD-02', '{"sop": "SOP-COOL-13", "asset": "HYD-02"}', []),
], ids=['수 하나 없음', '날짜 없음', '표기만 다름', '시각 없음', 'ID 와 한국어 조사'])
def test_조회_결과에_없는_수치와_ID는_답에_적힌_글자_그대로_보인다(claimed, output, missing):
    call = {'_output': output, 'output_complete': True}
    out = ask.result_comparison(claimed, [call])
    assert out.get('missing', []) == missing
    assert not any('E+' in m for m in out.get('missing', []))


# 2026-12-17 5회차 포털 질문하기: 시계열 도구는 평균을 반올림하지 않은 수로, 시각을 UTC 로 돌려주고(도구 봉투 · psycopg 꼴 둘 다),
# 에이전트는 학생이 읽는 꼴(0.56 · 한국 시각)로 옮겨 적는다 — 강사가 읽는 맞는 값 밑에 「잘못 옮긴 값인지 확인하세요」가 떴다.
ROWS = '{"columns": ["time", "vib", "ts4"], "rows": [["2026-12-09T10:33:50.412345+00:00", 0.5583333333, 27.9666667]]}'
ROWS_SPACE = '{"rows": [["2026-12-09 10:33:50.412345+00:00", 0.5583333333]]}'


@pytest.mark.parametrize('claimed, output, missing', [
    ('팬 진동 0.56, 캐비닛 28.0 °C', ROWS, []),                                              # 그 자리에서 반올림한 같은 값
    ('측정 시각 2026-12-09 19:33:50', ROWS, []),                                            # 같은 순간을 한국 시각으로
    ('측정 시각 2026-12-09 19:33:50', ROWS_SPACE, []),
    ('2026-12-09T10:33:50Z 에 잰 값', ROWS, []),                                            # 원문의 UTC 를 그대로
    ('19:33 에 잰 값, 날짜는 2026-12-09', ROWS, []),                                        # 분까지만 · 날짜만
    ('10:30 에 기록됨', '{"at": "2026-10-30T10:30:00"}', []),                                # 시간대 없는 원문 시각은 UTC
    ('팬 진동 0.57', ROWS, ['0.57']),                                                       # 반올림해도 다른 값은 잡는다
    ('캐비닛 28 °C', ROWS, ['28']),                                                         # 정수는 반올림으로 맞히지 않는다
    ('측정 시각 2026-12-09 19:34:50', ROWS, ['2026-12-09 19:34:50']),                       # 1분 다른 시각
    ('2026-12-09 19:33:50+00:00 에 잰 값', ROWS, ['2026-12-09 19:33:50+00:00']),            # 시간대를 붙여 틀리게 적은 시각
    ('원인 5개 중 쿨러 관련 3개', '{"causes": ["fouling", "fan", "ambient", "pump", "valve"]}', ['3', '5']),   # 센 개수는 계산한 값이라 짚는다
    ('00:00 에 기록됨', '{"day": "2026-12-09"}', ['00:00']),                                  # 날짜만 있는 원문은 시각을 맞히지 않는다
    ('rule:hm-8-4-fouling-diagnosis: 경보 패턴이 맞으면', '{"rule": "rule:hm-8-4-fouling-diagnosis"}', []),   # ID 뒤 쌍점은 ID 가 아니다(실제 스택에서 찾음)
    ('rule:hm-8-4-fouling-check: 경보 패턴이 맞으면', '{"rule": "rule:hm-8-4-fouling-diagnosis"}', ['rule:hm-8-4-fouling-check']),
    ('19:33: 캐비닛 28.0 °C', ROWS, []), ('19:35: 캐비닛 28.0 °C', ROWS, ['19:35']),            # 시각 바로 뒤의 쌍점은 글의 것이다 — 19 · 35 두 수로 쪼개지 않는다
], ids=['반올림', '한국 시각', '한국 시각(빈칸 꼴 원문)', 'UTC 그대로', '분까지 · 날짜', '시간대 없는 원문',
        '반올림해도 다름', '정수', '다른 시각', '시간대를 틀리게', '센 개수', '날짜만 있는 원문', 'ID 뒤 쌍점', '다른 ID', '시각 뒤 쌍점', '다른 시각 뒤 쌍점'])
def test_원문을_학생이_읽는_꼴로_옮긴_같은_값은_짚지_않고_다른_값과_계산한_값은_짚는다(claimed, output, missing):
    out = ask.result_comparison(claimed, [{'_output': output, 'output_complete': True}])
    assert (out['missing'], out['status']) == (missing, 'review' if missing else 'literal_match')


@pytest.mark.parametrize('claimed, tool', [
    ('enterprise.query', 'enterprise/query'), ('hyd_dmn/timeseries_query', 'hyd-dmn/timeseries_query'), ('mcp__enterprise__query', 'enterprise/query'), ('enterprise/describe_catalog', 'enterprise/describe_catalog'),
], ids=['점으로 적음', '밑줄로 적음', '원래 이름', '부른 적 없음'])
def test_근거의_도구_이름은_실제로_부른_이름으로_보인다(claimed, tool):
    """화면은 「서버/도구」로 이름표를 찾는다. 적은 글자를 그대로 돌려주면 맞는 근거인데도 「도구 이름 없음」으로 보인다(2026-12-26 검토)."""
    calls = [{'id': str(i), 'tool': t, 'data': True, 'ok': True, '_input': {'sql': 'select 1'}, '_output': '{"rows": []}', 'output_complete': True}
             for i, t in enumerate(('enterprise/query', 'hyd-dmn/timeseries_query'))]
    out = ask.verdict({'answer': '답', 'evidence': [{'tool': claimed, 'query': {'sql': 'select 1'}, 'result': '0행'}, {'tool': 'enterprise/query', 'query': {'sql': 'select 1'}, 'result': '0행'}]}, calls)
    assert out['evidence'][0]['tool'] == tool and out['evidence'][0]['verified'] is (claimed != 'enterprise/describe_catalog')


def test_조회_원문이_없으면_대조하지_못했다고_말한다():
    assert ask.result_comparison('70', [{'_output': 'x', 'output_complete': False}])['status'] == 'unavailable'


# ---------------------------------------------------------------- 고를 수 있는 에이전트 — 질문에 실제로 쓰는 도구 서버
def test_에이전트마다_질문에_쓰는_도구_서버와_쓰지_않는_서버를_서버가_정해_준다(pg_dsn):
    agents = {a['id']: a for a in ask.agents(procdb.PgRepo(pg_dsn), 'hyd')}
    pm = agents['agent:pm-plan']                                   # 시드: neo4j · hyd-dmn · enterprise-maint
    assert (pm['servers'], pm['left_out']) == (['neo4j', 'hyd-dmn'], ['enterprise-maint'])
    assert set(agents['sys:agent']['servers']) <= set(QUESTION_READS) and agents['sys:agent']['default']
    assert all(a['id'] != 'sys:scada' for a in agents.values())     # 시스템 수행자는 고르지 않는다


# ---------------------------------------------------------------- 실제 처리 건(학생 PC 구성)
def test_AI_실행기가_닿지_않으면_질문을_처리_건으로_만들지_않는다(course):
    with pytest.raises(ask.WorkerUnavailable) as caught:
        ask.start(course.rt, '설비 HYD-01 의 최근 경보는?', None, 'user:me', definitions_dir=DEFINITIONS,
                  worker_probe=lambda: {'reachable': False, 'error': 'URLError: refused'})
    assert str(caught.value) == ask.NOT_READY
    assert course.rt.repo.list_source_runs('hyd', ask.DEFINITION_ID, ask.EVENT_PREFIX, limit=10) == []


def test_실패한_질문은_AI_실행기가_적은_학생_문장만_보이고_원문은_보이지_않는다(course):
    """B-09: 옛 화면은 hint 가 없으면 raw_error(「RuntimeConnectionError: …」 같은 예외 이름)를 그대로 보였다."""
    view = ask_question(course.rt, '설비 HYD-01 의 최근 경보는?')
    task = task_of(course.rt, view['id'])
    [row] = course.rt.repo.fetch_pending_task('cliagents', 'test-worker:' + uuid.uuid4().hex, tenant_id='hyd')
    course.rt.repo.update_task_error(row['id'], expected_consumer=row['consumer'])
    course.rt.repo.record_events([{'job_id': 'TASK_ERROR', 'todo_id': task['id'], 'proc_inst_id': view['id'], 'crew_type': 'agent',
                                   'event_type': 'error', 'data': {'name': '연결 확인 필요', 'friendly': 'AI 에이전트의 실행기 인증 파일을 읽지 못했습니다.',
                                                                   'raw_error': 'RuntimeConnectionError: key file /run/hyd-credentials/runtime.key'}}])
    after = ask.view(course.rt, view['id'])
    assert (after['state'], after['message']) == ('failed', 'AI 에이전트의 실행기 인증 파일을 읽지 못했습니다.')


@pytest.mark.parametrize('reachable, expected', [(False, ask.NOT_PICKED), (True, ask.BUSY)], ids=['실행기 꺼짐', '실행기 바쁨'])
def test_아무도_맡지_않은_질문은_그_시간과_AI_실행기_상태로_까닭을_말한다(course, reachable, expected):
    view = ask_question(course.rt, '설비 HYD-01 의 최근 경보는?')
    started = parse_iso(task_of(course.rt, view['id'])['start_date'])
    later = started + timedelta(seconds=ask.WAIT_PROBE_AFTER_S + 5)
    after = ask.view(course.rt, view['id'], worker_probe=lambda: {'reachable': reachable, 'url': 'http://agent-worker:8097'}, now=later)
    assert after['message'] == expected.format(age=ask.WAIT_PROBE_AFTER_S + 5)
    assert not INTERNAL.search(after['message'])


def test_실행기_상태를_확인하는_동안_에이전트가_질문을_맡으면_확인_뒤의_상태로_답한다(course):
    """화면 쪽 실측(2026-11-14): 처리 과정에는 이미 에이전트의 조회가 흘러나오는데 질문 상태는 뒤늦게 「대기 — 아직 질문을 맡지 않았습니다」로
    왔다. 상태를 읽은 뒤에 실행기 연결을 확인하는데(바쁜 실행기는 몇 초 뒤에 답한다), 그 확인 전에 읽은 상태를 그대로 돌려줬기 때문이다.
    확인하는 동안 실행기가 질문을 집으면(실제 점유 — claim_process_workitems) 확인 뒤에 다시 읽은 상태로 답한다."""
    view = ask_question(course.rt, '설비 HYD-01 의 최근 경보는?')
    started = parse_iso(task_of(course.rt, view['id'])['start_date'])
    later = started + timedelta(seconds=ask.WAIT_PROBE_AFTER_S + 5)

    def slow_probe():
        [claimed] = course.rt.repo.fetch_pending_task('cliagents', 'agent-worker:test', tenant_id=course.rt.tenant_id, proc_inst_id=view['id'])
        assert claimed['draft_status'] == 'STARTED'
        return {'reachable': True}
    after = ask.view(course.rt, view['id'], worker_probe=slow_probe, now=later)
    assert (after['state'], after['message']) == ('running', '에이전트가 조회하는 중')
    assert '_waited_s' not in after and '_waited_s' not in ask.view(course.rt, view['id'])


def test_맡기_전_질문의_상태_문장에는_내부어가_없다(course):
    view = ask_question(course.rt, '설비 HYD-01 의 최근 경보는?')
    assert (view['state'], view['message']) == ('waiting', 'AI 에이전트가 질문을 받기를 기다리는 중입니다')


def test_재생_모드에서_저장된_답이_없는_질문은_실패로_남고_끝난_기록_지우기가_그_처리_건을_닫아_지운다(course, worker):
    """화면은 「실패」인데 그 질문의 처리 건은 진행 중으로 남아 [끝난 기록 지우기]를 눌러도 목록에 그대로였다(눌러도 아무 일이 없음) — 처리 건
    목록에도 끝나지 않은 질문으로 남았다. 실제 재생 워커가 낸 실패를, 실제 지우기 경로(POST /api/ask/reset)로 지운다. 아직 도는 질문은 남는다."""
    from student_words import JARGON, WORKER_TALK
    failed = ask_question(course.rt, '저장된 답이 없는 질문 하나')
    assert worker('replay').poll_once() == 1
    said = ask.view(course.rt, failed['id'])
    assert said['state'] == 'failed' and said['message'].startswith('AI 키가 없을 때 쓰는 재생 모드에서는'), said
    assert not WORKER_TALK.search(said['message']) and not JARGON.search(said['message']), said['message']
    assert course.rt.repo.get_instance(failed['id'])['status'] == 'RUNNING'           # 실패는 자동으로 닫지 않는다(다시 시도할 수 있다)
    waiting = ask_question(course.rt, '아직 아무도 맡지 않은 질문')
    status, out = course.world.api('POST', '/api/ask/reset')
    assert status == 200 and (out['closed_stopped'], out['kept_running']) == (1, 1), out
    assert course.rt.repo.get_instance(failed['id'])['status'] != 'RUNNING'
    status, left = course.world.api('GET', '/api/ask')
    assert status == 200 and [q['id'] for q in left] == [waiting['id']], left
    closed = [e for e in course.rt.repo.list_events(proc_inst_id=failed['id']) if e['job_id'] == 'TASK_CLOSED']
    assert closed and closed[-1]['data']['by'] == 'user:me' and closed[-1]['data']['reason'] == ask.STOPPED_CLOSE_REASON, closed



@pytest.mark.parametrize('tool, output, failed', [
    ('mcp__apu-ops__get_status', '{"state": "RUN", "error": "E-104"}', False),     # 학생 도구 결과 안의 설비 오류 코드 — 조회한 데이터
    ('mcp__apu-ops__inspect', '{"result": "NG"}', False),                           # 검사 결과 「NG」 — 데이터
    ('mcp__apu-ops__get_status', '{"isError": true, "message": "설비에 닿지 못함"}', True),   # MCP 의 오류 표시는 어느 서버든 실패
    ('mcp__enterprise__query', '{"result": "error", "message": "표가 없습니다"}', True),      # 기준 서버의 결과 봉투
    ('mcp__enterprise__query', '{"error": "권한 없음"}', True),
], ids=['학생_error_칸', '학생_result_NG', '학생_isError', '기준_봉투_result', '기준_봉투_error'])
def test_도구_결과의_실패는_MCP_오류_표시로_가르고_결과_봉투는_기준_서버에만_댄다(tool, output, failed):
    """2026-11-25 감사: 결과 봉투(error 칸 · result 가 ok 가 아닌 글)를 모든 서버에 대어, 학생 도구의 맞는 조회를 「조회 실패」로 세고 근거 없는 답이라며
    답을 숨겼다 — 「{"result":"OK"}」까지 「도구가 거절했습니다」였다."""
    assert (ask._failed(output, False, tool) is not None) is failed


CAUSE_ROWS = [{'cause': n, 'prior': p, 'why': '원문 ' * 80} for n, p in (('쿨러 핀 오염', .6), ('주변 온도 상승', .2), ('팬 구동 불량', .2))]


@pytest.mark.parametrize('wrapped', [
    CAUSE_ROWS, json.dumps(CAUSE_ROWS, ensure_ascii=False), {'result': json.dumps(CAUSE_ROWS, ensure_ascii=False)}, json.dumps({'result': json.dumps(CAUSE_ROWS)}),
    [{'type': 'text', 'text': json.dumps(CAUSE_ROWS)}],
], ids=['값', '글', '껍데기', '두 겹', 'TextContent'])
def test_실제_조회_결과는_껍데기만_벗기고_끝까지_보낸다(wrapped):
    out = ask.result_text(wrapped)
    assert json.loads(out) == CAUSE_ROWS and '팬 구동 불량' in out and '…' not in out


def test_실제_조회_결과는_데이터를_껍데기로_잘못_벗기지_않고_한도를_넘으면_말한다():
    assert json.loads(ask.result_text({'result': 'NG', 'code': 'E-104'})) == {'result': 'NG', 'code': 'E-104'}
    assert ask.result_text('TS1 48.0 ℃\nCE 84 %') == 'TS1 48.0 ℃\nCE 84 %'                     # 글 결과의 줄바꿈이 남는다
    long = ask.result_text('가' * (ask.RESULT_MAX + 7))
    assert long.endswith('(뒤 7자는 싣지 않았습니다)')
