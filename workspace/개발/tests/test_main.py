"""process HTTP · 기동(procsvc/main.py) — 학생 PC 의 단 하나의 구성(옛 처리 엔진 · 메모리판 경로 없음).

판단 접수는 처리 건의 에이전트 단계 안에서만(사건 + 지금 점유된 생산 작업), 바깥 서비스의 거절 까닭은 버리지 않고, 감사 기록은 사건으로 거른다.
"""
import asyncio
import base64
import json
import time
import urllib.error
import urllib.request
import uuid

import psycopg
import pytest

from conftest import COOLING, _docker, _run_async
from procsvc import flow_deploy, scenario_buttons as sb


@pytest.mark.parametrize('method, path, status', [
    ('POST', '/api/incidents', 405),                               # 옛 자동 파이프라인의 가이드 카드 진입 — 그 주소는 읽기(GET)만 남았다
    ('POST', '/api/incidents/INC-x/approve', 404), ('POST', '/api/incidents/INC-x/reject', 404),
    ('POST', '/api/incidents/INC-x/decide', 404), ('POST', '/api/incidents/INC-x/decision-preview', 404),
    ('POST', '/api/incidents/INC-x/work-order-retry', 404),
    ('POST', '/api/decisions/D-x/approve', 404), ('POST', '/api/decisions/D-x/reject', 404),
    ('GET', '/api/summary', 404), ('GET', '/api/definition', 404),     # 쓰는 곳 0 — 지웠다(P5-13 · P5-14)
    ('POST', '/api/kg/rules/sql', 404), ('POST', '/api/kg/ddl/sync', 404), ('POST', '/api/kg/scm/sync', 404),   # 공급 동기화 요청은 /api/kg/scm-sync 하나
    ('GET', '/api/kg/ranking-policy/rule:x', 404), ('GET', '/api/kg/bsc/conditions', 404),
])
def test_처리_건_밖의_옛_경로와_쓰는_곳_없는_경로는_없다(world, method, path, status):
    got, _ = world.api(method, path, {} if method == 'POST' else None)
    assert got == status


def test_배속은_한_곳에서_읽는다(world):
    status, out = world.api('GET', '/api/time-scale')
    assert status == 200 and out == {'time_scale': world.main.TIME_SCALE}


def test_사건_판단_조회와_경보_정책은_처리_엔진으로_답한다(world):
    alert, pid = world.raise_alert(*COOLING)
    status, incidents = world.api('GET', '/api/incidents')
    assert status == 200 and any(i['id'] == world.values(pid)['incident'] for i in incidents)
    status, policy = world.api('GET', '/api/alerts/policy?pattern=COOLER_DEGRADATION')
    assert status == 200 and policy['target']['definition'] == 'c3_cooling'


# ---------------------------------------------------------------- 판단 접수(P5-01 · P1-20 · W3-05 · P5-08)
@pytest.fixture
def producing(world):
    """냉각 처리 건 하나의 판단 단계를 워커처럼 점유한 상태 → (사건 id, 맞는 process_scope, 경보)."""
    alert, pid = world.raise_alert(*COOLING)
    consumer = 'decision-test:' + uuid.uuid4().hex[:8]
    [wi] = world.rt.repo.fetch_pending_task('cliagents', consumer, limit=1, tenant_id='hyd', proc_inst_id=pid)
    inst = world.inst(pid)
    scope = {'tenant': 'hyd', 'instance': pid, 'workitem': wi['id'], 'generation': int(wi.get('generation') or 0),
             'version': inst['proc_def_version'], 'consumer': consumer}
    return world.values(pid)['incident'], scope, alert


CHECKED = {'evaluation_mode': 'execution', 'execution_checked': True}      # 판단 엔진이 판단과 카드에 늘 싣는 실행 검사 표시


def _decision(incident, scope, alert, **change):
    body = {'id': 'DEC-TEST-' + uuid.uuid4().hex[:10], 'schema': 'v2', 'asset': alert['asset'],
            'origin': {'kind': 'alert', 'incident': incident, 'alertId': alert['alertId'], 'pattern': alert['pattern'], 'process_scope': scope},
            'options': [{'id': 'skill:sop-cool-11', 'sopId': 'SOP-COOL-11', **CHECKED}, {'id': 'skill:sop-cool-14', 'sopId': 'SOP-COOL-14', **CHECKED}],
            'recommended': 'skill:sop-cool-11', **CHECKED}
    for key, value in change.items():
        if value is ...:
            body.pop(key, None)
        else:
            body[key] = value
    return body


def _origin(body, **change):
    origin = dict(body['origin'])
    for key, value in change.items():
        if value is ...:
            origin.pop(key)
        else:
            origin[key] = value
    return origin


def test_점유된_판단_단계가_낸_판단은_승인_대기로_접수된다(world, producing):
    body = _decision(*producing)
    status, out = world.api('POST', '/api/decisions', body)
    assert status == 200 and out == {'id': body['id'], 'state': 'PENDING_APPROVAL'}, out
    status, again = world.api('POST', '/api/decisions', body)              # 같은 판단을 다시 보내면 새로 만들지 않는다
    assert status == 200 and again == {'id': body['id'], 'state': 'PENDING_APPROVAL', 'duplicate': True}
    assert world.api('GET', f"/api/decisions/{body['id']}")[1]['origin']['incident'] == producing[0]


@pytest.mark.parametrize('change, field', [
    ({'id': ...}, 'id'),
    ({'id': ['DEC-x']}, 'id'),                                    # 글이 아닌 id(전에는 500 · 장부에 남음)
    ({'id': 'D' * 201}, 'id'),
    ({'asset': ...}, 'asset'),
    ({'options': []}, 'options'),
    ({'options': 'abc'}, 'options'),
    ({'options': [{'sopId': 'SOP-COOL-11'}]}, 'options[0]'),
    ({'options': [{'id': 'skill:a'}, {'id': 'skill:a'}]}, 'options'),
    ({'recommended': 'skill:none'}, 'recommended'),
    ({'origin': 'alert'}, 'origin'),
])
def test_모양이_틀린_판단은_400_과_칸_이름으로_거절하고_장부에_남기지_않는다(world, producing, change, field):
    body = _decision(*producing, **change)
    status, out = world.api('POST', '/api/decisions', body)
    assert status == 400 and field in [p['field'] for p in out['detail']['problems']], out
    assert field in out['detail']['reason']
    if isinstance(body.get('id'), str):
        assert world.api('GET', f"/api/decisions/{body['id']}")[0] == 404          # 거절한 판단은 장부에 남지 않는다


@pytest.mark.parametrize('origin, words', [
    ({'incident': ...}, '처리 건의 에이전트 단계 안에서만'),                   # 사건 없음 — 승인할 길이 없는 판단(W3-05)
    ({'incident': '  '}, '처리 건의 에이전트 단계 안에서만'),
    ({'process_scope': ...}, '처리 건의 에이전트 단계 안에서만'),              # 0세대도 생산 작업 범위 필수(P1-20)
    ({'incident': 'INC-NONE'}, '맡은 처리 건이 없습니다'),
    ({'process_scope': {'workitem': 'not-a-uuid'}}, '단계 번호 꼴이 아닙니다'),
    ({'process_scope': {'workitem': str(uuid.uuid4())}}, '판단을 낸 단계가 이 처리 건의 단계가 아니거나'),            # 다른 작업(없는 작업)
])
def test_처리_건_작업_범위가_맞지_않는_판단은_409_로_거절한다(world, producing, origin, words):
    body = _decision(*producing)
    body['origin'] = _origin(body, **origin)
    status, out = world.api('POST', '/api/decisions', body)
    assert status == 409 and words in out['detail'], out
    assert world.api('GET', f"/api/decisions/{body['id']}")[0] == 404


def test_그_작업을_점유한_워커가_아니면_판단을_쓸_수_없다(world, producing):
    """P5-08: 판단 접수는 에이전트 전용 쓰기 — 작업 · 세대가 맞아도 점유한 워커(consumer)가 다르면 받지 않는다."""
    incident, scope, alert = producing
    body = _decision(incident, dict(scope, consumer='someone-else'), alert)
    status, out = world.api('POST', '/api/decisions', body)
    assert status == 409 and '지금 맡고 있는 AI 에이전트의 판단이 아니라 접수하지 않았습니다' in out['detail']


# ---------------------------------------------------------------- 감사 기록(W2-06)
def test_사건의_감사_기록은_전체의_최근_100줄_밖이어도_그_사건으로_걸러_돌려준다(world):
    mine, other = 'INC-AUDIT-' + uuid.uuid4().hex[:6], 'INC-NOISE-' + uuid.uuid4().hex[:6]
    audit = world.main.instance_context().audit             # 감사 기록을 쓰는 길(처리 엔진 · 라우트가 받는 그 함수)
    audit('HYD-01', 'test', 'TEST_EVENT', {'n': 0}, incident=mine)
    for n in range(150):
        audit('HYD-01', 'test', 'TEST_EVENT', {'n': n}, incident=other)
    status, latest = world.api('GET', '/api/audit')
    assert status == 200 and len(latest) == 100 and all(e['incident'] == other for e in latest)
    status, rows = world.api('GET', f'/api/audit?incident={mine}')
    assert status == 200 and [e['incident'] for e in rows] == [mine]


@pytest.mark.parametrize('limit, status', [(1, 200), (500, 200), (0, 400), (501, 400)])
def test_감사_기록_한_번에_읽는_줄_수의_경계(world, limit, status):
    got, out = world.api('GET', f'/api/audit?limit={limit}')
    assert got == status
    if status == 200:
        assert len(out) <= limit
    else:
        assert '1~500' in out['detail']


# ---------------------------------------------------------------- 바깥 서비스의 거절 까닭(P5-04 · G2-12)
def test_업무_시스템이_거래를_거절하면_그_까닭을_그대로_실패_사유로_남긴다(world):
    d = {'id': 'DEC-EXEC-' + uuid.uuid4().hex[:8], 'asset': 'HYD-03', 'chosen': 'skill:purchase', 'approvedBy': 'user:me',
         'options': [{'id': 'skill:purchase', 'name': '씰 키트', **CHECKED}], 'origin': {'pattern': 'SPARE_BELOW_MIN'}, **CHECKED}
    item = {'skill': 'skill:purchase', 'code': 'PR_CREATE', 'system': 'sys:erp', 'value': 'sup:none', 'part_no': 'P-PMP-SEAL', 'qty': 1,
            'amount': 1}
    body = {'decision': d['id'], 'option': 'skill:purchase', 'skill': 'skill:procure-part', 'system': 'sys:erp', 'asset': 'HYD-03',
            'by': 'user:me', 'params': {'supplier': 'sup:none', 'part': '씰 키트', 'part_no': 'P-PMP-SEAL', 'qty': 1, 'amount': 1}}
    request = urllib.request.Request(world.main.ENTERPRISE_URL + '/api/exec', data=json.dumps(body).encode(), method='POST',
                                     headers={'Content-Type': 'application/json', **world.instance_mode.caller_headers()})
    with pytest.raises(urllib.error.HTTPError) as direct:                 # 업무 시스템이 스스로 주는 거절 까닭(바깥에서 직접)
        urllib.request.urlopen(request, timeout=10)
    detail = json.loads(direct.value.read())['detail']
    out = world.main.exec_skill(d, item)
    assert out['ok'] is False and detail in out['error'], out
    assert f'HTTP {direct.value.code}' in out['error'] and 'Bad Request' not in out['error']


def test_정비_시점을_싣지_않은_정비_요청은_때를_지어내지_않고_등록하지_않으며_정한_때는_그대로_실린다(world):
    """G2-09: 정비 시점이 없으면 카드 id 에 night 가 들어 있는지로 「야간」을 짐작했고, 그 뒤로는 「즉시」로 채웠다 — 팬만 돌리고 남긴 쿨러 점검 요청까지
    「즉시」가 됐다(2026-12-22). 아무도 정하지 않은 때는 적지 않는다."""
    d = {'id': 'DEC-WO-' + uuid.uuid4().hex[:8], 'asset': 'HYD-01', 'chosen': 'skill:sop-cool-night', 'approvedBy': 'user:me',
         'options': [{'id': 'skill:sop-cool-night', 'name': '쿨러 핀 세척', 'sopId': 'SOP-COOL-14', **CHECKED}], 'origin': {'pattern': 'COOLER_DEGRADATION'}, **CHECKED}
    item = {'skill': 'skill:sop-cool-night', 'code': 'WO_CREATE', 'system': 'sys:cmms', 'value': '핀 세척', 'sop': 'SOP-COOL-14'}
    refused = world.main.exec_skill(d, item)
    assert refused['ok'] is False and '언제 할지가 정해져 있지 않아 정비 요청을 등록하지 않았습니다' in refused['error'], refused
    with psycopg.connect(world.dsn) as db:
        assert db.execute('SELECT count(*) FROM ent.work_orders WHERE decision_id=%s', (d['id'],)).fetchone()[0] == 0
    out = world.main.exec_skill(d, dict(item, window={'label': '즉시'}))
    assert out['ok'] is True, out
    with psycopg.connect(world.dsn) as db:
        assert db.execute('SELECT window_label FROM ent.work_orders WHERE id=%s', (out['ref'],)).fetchone()[0] == '즉시'


# ---------------------------------------------------------------- 원천 접수(P2-01)
def test_어느_사건에도_없는_명령_응답은_기다리지_않고_할_일_없음으로_끝난다(world):
    receipt = world.ack('HYD-01', 'FUXA-' + str(int(time.time() * 1000)))
    assert receipt['status'] == 'HANDLED', receipt
    assert receipt['result']['disposition'] == '흐름 엔진이 낸 명령의 응답이 아님 — 할 일 없음'


# ---------------------------------------------------------------- 시계열 읽기(P5-05)
def test_시계열_최신값은_행이_없으면_None_이고_읽지_못하면_까닭과_함께_실패한다(world):
    world.stack.timescale.clear()
    assert world.main.latest_tag('HYD-02', 'PS1') is None
    world.tag('HYD-02', 'PS1', 171.5)
    assert world.main.latest_tag('HYD-02', 'PS1') == 171.5
    name = world.stack.timescale.box.name
    _docker('pause', name)
    try:
        with pytest.raises(world.main.TagReadError) as caught:
            world.main.latest_tag('HYD-02', 'PS1')
    finally:
        _docker('unpause', name)
    assert 'HYD-02 PS1' in str(caught.value) and '읽지 못했습니다' in str(caught.value)


# ---------------------------------------------------------------- DDL 미리보기(P5-03 · P2-21)
@pytest.mark.parametrize('body', [{'filename': 'schema.sql'}, {'filename': 'schema.sql', 'data': base64.b64encode(b'   ').decode()},
                                  {'filename': 'schema.sql', 'data': base64.b64encode(b'-- no table').decode()}])
def test_DDL_미리보기는_글이_비면_쉬운_말로_거절한다(world, body):
    """파일은 바이트(base64 data)로 받는다 — 브라우저가 글로 읽어 보내던 때는 윈도우 한글(CP949) 파일의 한글이 깨졌다."""
    status, out = world.api('POST', '/api/kg/ddl/preview', body)
    assert status == 400 and 'CREATE TABLE' in out['detail'] and 'not defined' not in out['detail']


def _ddl(tables):
    return '\n'.join(f'CREATE TABLE t{i} (id int primary key, name text, qty numeric(8,2), at timestamptz);' for i in range(tables))


def test_DDL_미리보기는_수업_글자_한도를_넘으면_해석하지_않고_거절한다(world):
    from procsvc.course_policy import TEXT_MAX
    text = _ddl(4000)
    assert len(text) > TEXT_MAX
    status, out = world.api('POST', '/api/kg/ddl/preview', {'filename': 'big.sql', 'data': base64.b64encode(text.encode()).decode()})
    assert status == 400 and f'{TEXT_MAX:,}자 이하' in out['detail'] and f'{len(text):,}자' in out['detail']


def test_제공_DDL은_미리보기에서_표와_열을_돌려준다(world):
    from procsvc.course_policy import DEFINITIONS
    text = (DEFINITIONS.parent.parent / 'portal' / 'www' / 'samples' / 'legacy-plant-db.sql').read_text(encoding='utf8')
    status, plan = world.api('POST', '/api/kg/ddl/preview', {'filename': 'legacy-plant-db.sql', 'data': base64.b64encode(text.encode()).decode()})
    assert status == 200 and plan['chars'] == len(text) and plan['inputs'], plan


def test_큰_DDL을_해석하는_동안에도_process는_다른_요청에_답한다(world):
    """P5-03: 해석을 이벤트 루프에서 돌려 몇 초 동안 상태 확인 · 원천 접수가 멈췄다 — 이제 작업 스레드에서 돈다."""
    import httpx
    from procsvc.course_policy import TEXT_MAX
    n = 1
    while len(_ddl(n * 2)) <= TEXT_MAX:
        n *= 2
    text = _ddl(n)

    async def measure():
        """미리보기 한 번이 도는 동안 이벤트 루프가 얼마나 오래 멈췄는가(10 ms 마다 깨는 눈금의 가장 긴 틈)."""
        gaps, done = [], asyncio.Event()

        async def ticker():
            last = time.monotonic()
            while not done.is_set():
                await asyncio.sleep(0.01)
                now = time.monotonic()
                gaps.append(now - last)
                last = now
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=world.main.app), base_url='http://process', timeout=120) as client:
            tick = asyncio.create_task(ticker())
            started = time.monotonic()
            response = await client.post('/api/kg/ddl/preview', json={'filename': 'big.sql', 'data': base64.b64encode(text.encode()).decode()})
            took = time.monotonic() - started
            done.set()
            await tick
        return response, took, max(gaps)
    response, took, longest = _run_async(measure())
    assert response.status_code == 200, response.text
    # 그동안 루프는 계속 돌았다(전에는 가장 긴 틈 ≈ 해석 시간). 해석 시간의 하한(1초)은 두지 않는다 — 빠른 PC 에서는 재려는 것과 상관없이 실패했다
    # (13B-13). 받는 글의 상한 크기(TEXT_MAX)라 이보다 무거운 요청은 없다: 해석이 루프를 멈췄다면 가장 긴 틈이 해석 시간만큼 나온다.
    assert longest < max(took / 3, 0.1), (longest, took)


# ---------------------------------------------------------------- 수업 버튼(P5-18 · P4-24)
def _night_anchor(dsn):
    with psycopg.connect(dsn) as db:
        return db.execute("SELECT first_at FROM ent.maintenance_window_rules WHERE kind='N'").fetchone()[0]


def test_거절된_재고_보충_누름은_업무_시각을_옮기지_않고_감사_기록에_까닭이_남는다(world):
    flow_deploy.deploy_reset(world.rt, 'user:me', '거절 확인', include_class=True)      # 재고 보충 흐름이 배포돼 있지 않은 상태
    try:
        # 재고 보충 표시가 있는 수업 시작 상태 — 앞 테스트가 흐름 C 를 끝내 표시를 지웠으면 「이미 처리됐습니다」로 다른 까닭의 거절이 된다(전체 테스트 1)
        path, body = sb.SCENARIOS['C']['reset']
        world.main._entsim_post(path, dict(body, by='담당자'))
        before = _night_anchor(world.dsn)
        status, out = world.api('POST', '/api/scenario/C/start', {'by': 'user:me'})
        assert status == 409 and '배포되어 있지 않습니다' in out['detail'], out
        assert _night_anchor(world.dsn) == before
        press = next(e for e in world.main.audit_log if e['event'] == 'SCENARIO_BUTTON')
        assert press['detail']['refused'] is True and press['detail']['error'] == out['detail'] and press['detail']['reanchored'] is False
    finally:
        world.install_course_flows()


# ---------------------------------------------------------------- 기동(G5b-03) · 끄기 감시(P5-16)
def test_다시_켜면_저장한_사건_판단_감사가_같은_사전으로_돌아온다(world):
    alert, pid = world.raise_alert(*COOLING)
    incident = world.values(pid)['incident']
    incidents, book, audit = world.main.incidents, world.main.book, world.main.audit_log
    world.restart()
    assert world.main.incidents is incidents and incident in incidents      # 다른 모듈이 쥔 사전(ProcessContext)이 그대로 새 값을 본다
    assert world.main.book is book and world.main.audit_log is audit
    assert any(e.get('incident') == incident for e in audit)


def test_백그라운드_반복이_끝나면_상태_확인이_그_이름과_까닭을_싣는다(world):
    async def broken():
        raise RuntimeError('시험: 반복이 멈춤')

    async def run():
        task = world.main.background(broken(), '시험 반복')
        await asyncio.gather(task, return_exceptions=True)
        await asyncio.sleep(0)                              # 끝남 알림(_watch)이 불릴 차례를 준다
    try:
        _run_async(run())
        status, out = world.api('GET', '/healthz')
        assert status == 503 and out['stopped_loops']['시험 반복'] == 'RuntimeError: 시험: 반복이 멈춤'
    finally:
        world.main.state.get('stopped_loops', {}).pop('시험 반복', None)      # 다음 테스트의 상태 확인에 남지 않게


def test_공급사_견적_동기화를_요청하면_한_번_옮기고_보고를_돌려준다(world):
    """G3a-25(FB 넘김): 수업 지식 적재(scripts/class_knowledge.py)가 매뉴얼을 넣기 전에 부르는 길 — 60초 반복을 기다리지 않는다.
    보고는 동기화 그대로(missing_part = 그래프에 없는 부품의 견적 — 부른 쪽이 그 좌표로 멈춘다)."""
    status, first = world.api('POST', '/api/kg/scm-sync', {})
    assert status == 200, first
    assert first['source_rows'] > 0 and isinstance(first['missing_part'], list)
    status, again = world.api('POST', '/api/kg/scm-sync', {})
    assert status == 200 and again['changed'] == 0, again                  # 이미 옮긴 것은 다시 쓰지 않는다


def test_판단_조회는_안마다_승인할_수_있는_역할을_싣고_장부_원본은_그대로다(world, producing):
    """FA1 넘김(W1-11 · W1-25): 화면이 역할 규칙 사본 없이 단추를 켜고 끄게 — 그 안의 승인 역할이거나 그보다 높은 역할, 등급 낮은 순."""
    roles = {'role:operator': {'level': 1}, 'role:maint-mgr': {'level': 2}, 'role:plant-mgr': {'level': 3}}
    body = _decision(*producing, roles=roles, options=[
        {'id': 'skill:sop-cool-11', 'sopId': 'SOP-COOL-11', 'approver': {'id': 'role:maint-mgr', 'level': 2}},
        {'id': 'skill:sop-cool-14', 'sopId': 'SOP-COOL-14'}])                            # 승인 역할이 없는 안 = 역할 표 전부
    status, out = world.api('POST', '/api/decisions', body)
    assert status == 200, out
    status, got = world.api('GET', f"/api/decisions/{body['id']}")
    assert status == 200
    assert [o['approvable_roles'] for o in got['options']] == [['role:maint-mgr', 'role:plant-mgr'],
                                                               ['role:operator', 'role:maint-mgr', 'role:plant-mgr']]
    assert all('approvable_roles' not in o for o in world.main.book[body['id']]['options'])


def test_명령_관문이_감사_토픽에_낸_거절을_process_가_Kafka_에서_받아_접수한다(world, brokers, monkeypatch):
    """G3b-9: 관문 거절(audit · CMD_REJECTED)은 process 가 구독해야 원천 접수(REJECT)가 된다 — 실제 Redpanda 에 내고 실제 consume() 이 받는다."""
    from aiokafka import AIOKafkaProducer
    from conftest import until
    from hydcommon import topics
    main = world.main
    cmd = 'CMD-KAFKA-' + uuid.uuid4().hex[:8]
    rejected = {'t': '2026-11-02T09:00:00Z', 'incident': None, 'asset': 'HYD-01', 'actor': 'cmd-gateway', 'event': 'CMD_REJECTED',  # gw/main.py 의 꼴
                'detail': {'cmdId': cmd, 'check': 'MODE', 'reason': 'mode LOCAL', 'reason_text': '설비가 현장 조작 상태라 원격 명령을 받지 않습니다'}}
    monkeypatch.setenv('KAFKA_BOOTSTRAP', brokers.kafka)

    def received():
        with psycopg.connect(world.dsn) as db:
            return db.execute("SELECT kind FROM process_source_inbox WHERE topic=%s AND event_key=%s",
                              (topics.K_AUDIT, json.dumps(['command-reject', cmd], separators=(',', ':')))).fetchall()

    async def run():
        task = asyncio.create_task(main.consume())
        sender = AIOKafkaProducer(bootstrap_servers=brokers.kafka, value_serializer=lambda v: json.dumps(v).encode())
        await sender.start()
        try:
            await sender.send_and_wait(topics.K_AUDIT, rejected, key=topics.asset_key('HYD-01').encode())
            await asyncio.to_thread(until, received, 'process 가 감사 토픽의 관문 거절을 60초 안에 접수하지 않았다', 60)
        finally:
            await sender.stop()
            task.cancel()
            for client in (main.consumer_client, main.producer):
                if client is not None and client is not world.kafka:
                    await client.stop()
    try:
        _run_async(run())
    finally:
        main.producer = world.kafka            # world 의 송신 기록기로 되돌린다(consume 이 실제 송신기로 바꿨다)
    assert received() == [('REJECT',)]


def test_경보_접수가_업무_DB_에서_수_초_밀리는_동안에도_설비_최신_상태는_1초마다_오는_새_보고를_따라간다(world, brokers, monkeypatch):
    """2026-11-14 01:01 처리 건: 원천 접수 반복이 경보 정책 조회 · 접수 커밋을 기다리는 동안 다음 레코드를 가져오지 않아, Kafka 에 1초마다 들어온
    설비 상태를 process 가 15초 넘게 반영하지 못했다(그 값으로 낸 판단의 안이 모두 제외됐다). 실제 Redpanda · 실제 consume() · watch_status()
    로 본다 — 지연은 바깥(업무 DB)에서 만든다: 경보 정책 조회가 읽는 proc_def 표를 HELD_S 초 동안 잠근다."""
    import threading
    from datetime import datetime, timezone
    from aiokafka import AIOKafkaProducer
    from hydcommon import topics
    from hydcommon.timeutil import now_iso
    main, asset, HELD_S = world.main, 'HYD-01', 6.0
    alert = {'alertId': f'ALT-{asset}-{uuid.uuid4().hex[:10]}', 'asset': asset, 'pattern': COOLING[0], 'state': 'RAISE', 'severity': 'WARN'}
    monkeypatch.setenv('KAFKA_BOOTSTRAP', brokers.kafka)

    def age(stamp):
        return (datetime.now(timezone.utc) - datetime.fromisoformat(stamp.replace('Z', '+00:00'))).total_seconds()

    def held_age():                      # process 가 판단 · 승인 검사에 내주는 설비 상태(GET /api/plant/{asset}/status 의 함수)의 나이
        return age(main.get_plant_status(asset)['t']) if asset in main.plant_status else None

    def stored_age():                    # 원천 접수 반복이 업무 DB 에 커밋한 최신 상태의 나이 — 접수 반복이 밀린 것을 다 따라잡았는지 본다
        with psycopg.connect(world.dsn) as db:
            row = db.execute('SELECT source_time FROM process_source_state WHERE asset=%s', (asset,)).fetchone()
        return None if row is None else (datetime.now(timezone.utc) - row[0]).total_seconds()

    def raise_receipt():
        with psycopg.connect(world.dsn) as db:
            return db.execute("SELECT received_at FROM process_source_inbox WHERE topic=%s AND event_key=%s",
                              (topics.K_ALERTS, json.dumps(['alert', alert['alertId'], 'RAISE'], separators=(',', ':')))).fetchone()

    locked, lock_times = threading.Event(), {}

    def hold_policy_table():
        with psycopg.connect(world.dsn) as db:
            db.execute('LOCK TABLE proc_def IN ACCESS EXCLUSIVE MODE')
            lock_times['from'] = datetime.now(timezone.utc)
            locked.set()
            time.sleep(HELD_S)

    async def until_true(condition, what, timeout):
        deadline = time.monotonic() + timeout
        while not await asyncio.to_thread(condition):
            assert time.monotonic() < deadline, what
            await asyncio.sleep(0.2)

    async def run():
        tasks = [asyncio.create_task(main.consume()), asyncio.create_task(main.watch_status())]
        sender = AIOKafkaProducer(bootstrap_servers=brokers.kafka, value_serializer=lambda v: json.dumps(v).encode())
        await sender.start()

        async def plant():               # 설비의 1초 보고(plant-sim edge.tick 과 같은 주기 · 벽시계 시각)
            while True:
                await sender.send_and_wait(topics.K_STATUS, {'asset': asset, 't': now_iso(), 'mode': 'REMOTE_AUTO', 'state': 'RUN'},
                                           key=topics.asset_key(asset).encode())
                await asyncio.sleep(1)
        reporting = asyncio.create_task(plant())
        holder = threading.Thread(target=hold_policy_table)
        try:
            await until_true(lambda: (stored_age() or 99) < 2.5 and (held_age() or 99) < 2.5,
                             'process 가 Kafka 의 설비 상태를 60초 안에 따라잡지 못했다', 60)
            holder.start()
            await asyncio.to_thread(locked.wait, 30)
            await sender.send_and_wait(topics.K_ALERTS, dict(alert, t=now_iso()), key=topics.asset_key(asset).encode())
            await asyncio.sleep(1.5)     # 접수 반복이 그 경보를 받아 정책 조회에서 기다리기 시작한다
            ages = []
            while holder.is_alive():
                ages.append(held_age())
                await asyncio.sleep(0.2)
            await until_true(lambda: raise_receipt() is not None, '잠금이 풀린 뒤 30초 안에 경보가 접수되지 않았다', 30)
            return ages
        finally:
            reporting.cancel()
            await sender.stop()
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            for client in (main.consumer_client, main.producer):
                if client is not None and client is not world.kafka:
                    await client.stop()
            holder.join(HELD_S + 5) if holder.is_alive() else None
    try:
        ages = _run_async(run())
    finally:
        main.producer = world.kafka
    (received_at,) = raise_receipt()
    blocked_s = (received_at - lock_times['from']).total_seconds()      # 경보 접수는 잠금이 풀릴 즈음에야 됐다(시험 조건이 섰는가)
    assert blocked_s >= HELD_S - 0.5, f'시험 조건이 서지 않았다: 경보 접수가 잠금에 {blocked_s:.1f}초만 막혔다'
    assert len(ages) >= 10 and max(ages) < 2.5, f'경보 접수가 {HELD_S:g}초 막힌 동안 설비 최신 상태가 낡았다: 가장 낡았을 때 {max(ages):.1f}초'


def test_다른_사이트의_양식이_본문_없는_수업_버튼_경로를_부르면_403이고_실행하지_않는다():
    """넘김 FA2 → FO(보안): /api/scenario/A/{act} 는 본문이 없어도 된다 — 다른 사이트 페이지의 양식 POST(단순 요청)로 설비 주입이 일어났다."""
    from fastapi.testclient import TestClient
    from hydcommon.service import CROSS_SITE_REFUSED
    from procsvc import main
    r = TestClient(main.app).post('/api/scenario/A/inject', headers={'Sec-Fetch-Site': 'cross-site'})
    assert (r.status_code, r.json()) == (403, {'detail': CROSS_SITE_REFUSED})


class _DbLine:
    """process 와 업무 DB 사이의 연결선(바깥 — 호스트 망): 처음 refusals 번 들어온 연결은 받자마자 끊고(망이 잠깐 끊김 — 맺는 순간의 연결 오류),
    그 뒤 연결은 실제 업무 DB 로 잇는다. dsn = 그 선을 지나는 업무 DB 주소."""

    def __init__(self, dsn, refusals):
        import socket
        import threading
        from urllib.parse import urlsplit, urlunsplit
        parts = urlsplit(dsn)
        self.target, self.refusals = (parts.hostname, parts.port), refusals
        self.server = socket.create_server(('127.0.0.1', 0))
        port = self.server.getsockname()[1]
        self.dsn = urlunsplit(parts._replace(netloc=f'{parts.username}:{parts.password}@127.0.0.1:{port}'))
        threading.Thread(target=self._accept, daemon=True).start()

    def _accept(self):
        import socket
        import threading
        while True:
            try:
                client, _ = self.server.accept()
            except OSError:
                return
            if self.refusals > 0:
                self.refusals -= 1
                client.close()
                continue
            upstream = socket.create_connection(self.target)
            for src, dst in ((client, upstream), (upstream, client)):
                threading.Thread(target=self._pipe, args=(src, dst), daemon=True).start()

    @staticmethod
    def _pipe(src, dst):
        try:
            while data := src.recv(65536):
                dst.sendall(data)
        except OSError:
            pass
        for sock in (src, dst):
            try:
                sock.close()
            except OSError:
                pass

    def close(self):
        self.server.close()


@pytest.mark.parametrize('refusals', [2, 99], ids=['잠깐 끊김 — 다시 맺어 그 요청이 된다', '계속 끊김 — 503 과 읽을 문장'])
def test_업무_DB_연결이_잠깐_끊기면_요청이_되고_계속_끊기면_503과_읽을_문장으로_답한다(world, monkeypatch, refusals):
    """2026-11-23: 호스트 망이 잠깐 늦어 연결 한 번이 시간 초과였을 때 GET /api/todolist/<id> 가 raw 500(포털 「서버 내부 오류」)이었다. 실제 처리
    엔진(world — 실행 중인 처리 건의 단계)과 실제 업무 DB 사이에 끊기는 연결선을 둔다(바깥만 대체). 다시 맺는 쉬는 시간은 실제 시계로 지난다."""
    from conftest import start_handover
    pid = start_handover(world.rt)['proc_inst_id']
    wid = world.rows(pid)[0]['id']
    line = _DbLine(world.dsn, refusals)
    monkeypatch.setattr(world.rt.repo, 'dsn', line.dsn)          # 업무 DB 를 그 연결선 너머에서 부른다
    try:
        status, body = world.api('GET', f'/api/todolist/{wid}')   # 처리기가 없으면 예외가 그대로 올라와 여기서 실패한다
    finally:
        line.close()
    if refusals < 99:
        assert status == 200 and (body['id'], body['proc_inst_id']) == (wid, pid), (status, body)
        assert line.refusals == 0, '연결선이 끊은 연결이 없다 — 다시 맺기를 재지 못했다'
    else:
        assert (status, body) == (503, {'detail': '업무 DB에 지금 연결되지 않습니다. 잠시 뒤 다시 해 보세요. 계속 이러면 시작 파일을 다시 실행하거나, '
                                                  '점검 파일로 업무 DB가 켜져 있는지 확인하세요.'})


def test_끄기는_작업_스레드에_맡긴_처리_건_갱신이_끝날_때까지_기다린다(world):
    """FA1 검증 §4-6 · FA2 검증 P5-17: 끄기(main._shutdown)와 world 닫기가 작업 스레드의 사건 갱신(instance_mode._schedule)을 기다리지 않고
    저장소를 닫아, 끄는 순간의 갱신이 닫힌 저장소에 부딪히거나 다음 테스트 준비 중에 앞 world 의 갱신이 돌았다."""
    import threading
    from procsvc import instance_mode
    started, gate, finished = threading.Event(), threading.Event(), []

    def update():                                   # 작업 스레드에서 도는 처리 건 갱신 하나(끝을 시험이 정한다)
        started.set()
        gate.wait(30)
        finished.append(world.main.store.db.execute('SELECT 1').fetchone()[0])    # 저장소가 아직 열려 있어야 한다
    instance_mode._schedule(update)
    assert started.wait(30), '갱신이 작업 스레드에서 시작하지 않았다'
    import concurrent.futures
    drain = asyncio.run_coroutine_threadsafe(world.main.drain_scheduled_updates(), world.loop_thread.loop)
    with pytest.raises(concurrent.futures.TimeoutError):           # 도는 갱신이 있는 동안 끝나지 않아야 한다
        drain.result(timeout=1)
    gate.set()
    drain.result(timeout=30)
    assert finished == [1]


def test_끄기는_송신기를_보낸_뒤_닫고_폴링을_멈추고_사건_저장소를_닫는다(world):
    """FA2 검증 P5-17: 끄기(main._shutdown)의 저장소 · 송신기 정리에 시험이 없었다 — 끈 뒤 저장소에 쓰면 닫힌 저장소 오류여야 한다."""
    import sqlite3
    from procsvc import instance_mode
    recorder = world.main.producer
    asyncio.run_coroutine_threadsafe(world.main._shutdown(), world.loop_thread.loop).result(timeout=120)
    assert recorder.stopped is True and world.main.producer is None and instance_mode._poll_task is None
    with pytest.raises(sqlite3.ProgrammingError):
        world.main.store.db.execute('SELECT 1')


def test_설비의_일이_아닌_감사_기록은_HYD_01_의_키로_보내지_않는다(world):
    """가짜 · 해피패스 조사 8: 설비 코드가 아닌 감사 기록(조치 방법 편집 · 설정 되돌리기 — asset '-')을 HYD-01 의 Kafka 키로 바꿔 보냈다."""
    from conftest import until
    from hydcommon import topics
    world.main._audit('-', 'user:me', 'KEY_TEST_NO_ASSET', {})
    world.main._audit('HYD-02', 'user:me', 'KEY_TEST_ASSET', {})

    def keys():
        return {v['event']: k for t, k, v in world.kafka.sent if t == topics.K_AUDIT and v['event'].startswith('KEY_TEST')}
    until(lambda: len(keys()) == 2, '감사 기록 둘이 송신기에 닿음')
    assert keys() == {'KEY_TEST_NO_ASSET': None, 'KEY_TEST_ASSET': 'hyd02'}


# ---------------------------------------------------------------- 다시 켠 뒤 늦게 처리한 해제(검토 나-2) — 바깥 변화를 모르면 모른다고 남긴다
PRESS = {'by': '담당자', 'user_id': 'user:me', 'roles': ['role:operator']}


def _receive_clear(world, alert):
    """감지기의 해제 하나를 원천 접수로 받기만 한다(처리기는 아직 돌지 않는다 — 접수 처리 대기 · 다시 켬 사이에 남은 해제). 해제의 시각은 감지기가
    싣는 설비 시계(벽시계)다. 앞뒤의 바깥 변화와 시각이 겹치지 않게 앞뒤로 조금 쉰다."""
    from datetime import datetime, timezone
    from types import SimpleNamespace
    from hydcommon import topics
    time.sleep(0.01)
    cleared = dict(alert, state='CLEAR', t=datetime.now(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z'))
    record = SimpleNamespace(topic=topics.K_ALERTS, partition=0, offset=next(world.offsets), value=json.dumps(cleared, ensure_ascii=False).encode())
    _run_async(world.main.receive_records([record]))
    time.sleep(0.01)


def test_다시_켠_뒤_늦게_처리한_해제는_그_전의_바깥_변화_기록이_끊겼으면_자연_회복이라_하지_않고_모른다고_책임자_확인이다(world):
    """검토 나-2: 바깥 변화 기록은 설비가 보고할 때 메모리에만 쌓인다. 해제를 접수한 뒤 처리하기 전에 process 가 다시 켜지면 업무 DB 의 최신 상태가
    실은 기록 하나(해제 뒤의 것)만 남아, 해제 전에 누른 [설비 초기화]가 사라진 채 「조치 전 자연 회복」으로 닫혔다. 처리 건이 열릴 때의 기록과 해제 뒤
    처음 받은 기록 사이의 번호가 비면 받지 못한 변화가 있다 — 해제 전인지 뒤인지 알 수 없으므로 그 까닭으로 책임자 확인이다(다시 오지 않으니 기다리지 않는다).
    설비 · 원천 접수 · 업무 DB · 다시 켬은 모두 실제 길이다."""
    from procsvc import definition
    alert, pid, decision = world.start_cooling()
    world.plant.reset(button='설비 초기화', by=PRESS['by'])          # 해제 전의 바깥 변화 — 설비가 보고해 process 도 받는다
    world.report('HYD-01')
    _receive_clear(world, alert)
    world.plant.reset(button='설비 초기화', by=PRESS['by'])          # 해제 뒤에 한 번 더 — 업무 DB 의 최신 상태는 이 기록을 싣는다
    world.report('HYD-01')
    assert not world.incident(pid).cleared
    world.restart()                                                 # 메모리의 기록이 사라진다
    world.deliver()                                                 # 이제 해제를 처리한다
    inc = world.incident(pid)
    assert inc.cleared and inc.state == 'ESCALATED' and inc.reason.startswith(definition.OUTSIDE_UNKNOWN + ':'), (inc.state, inc.reason)
    text = definition.escalation_cause(inc.reason)[0]
    assert '알 수 없습니다' in text and '앞의 변화 1건을 받지 못해' in text and '[설비 초기화]' in text and 'OUTSIDE' not in text, text


@pytest.mark.parametrize('while_down, state, reason', [
    (False, 'RESOLVED_WITHOUT_ACTION', None),
    (True, 'ESCALATED', 'OUTSIDE_CHANGE:'),
], ids=['꺼져 있던 동안 바깥 조작 없음', '꺼져 있던 동안 해제 전에 설비 초기화'])
def test_다시_켠_뒤_그_설비의_상태를_아직_받지_못했으면_해제를_기다렸다가_처음_받은_상태로_가른다(world, while_down, state, reason):
    """검토 나-2: 다시 켠 process 가 가진 설비 상태는 꺼지기 전에 업무 DB 에 남긴 것뿐이다 — 그 뒤(꺼져 있던 동안)의 바깥 변화는 모른다. 전에는 그
    상태의 기록만 보고 해제를 「조치 전 자연 회복」으로 닫아, 꺼져 있던 동안 해제 전에 누른 [설비 초기화]가 사라졌다. 설비는 1초마다 보고하므로 해제를
    기다리게 두고(원천 접수 WAITING — 그 까닭), 다시 켠 뒤 설비가 처음 보고한 상태로 가른다: 그 뒤로 바뀐 적이 없으면 자연 회복, 해제 전에
    바뀌었으면 그 바깥 변화로 책임자 확인."""
    alert, pid, decision = world.start_cooling()
    if while_down:
        world.plant.reset(button='설비 초기화', by=PRESS['by'])      # process 가 받지 못한 바깥 변화(그 상태가 오기 전에 꺼졌다)
    _receive_clear(world, alert)
    world.restart()
    world.deliver()
    [waiting] = world.main.source_inbox.list(status='WAITING')
    assert waiting['kind'] == 'CLEAR' and '다음 설비 상태를 기다립니다' in waiting['error'], waiting
    assert not world.incident(pid).cleared and world.incident(pid).state == 'AWAITING_APPROVAL'
    world.report('HYD-01')                                          # 다시 켠 뒤 설비가 처음 보고한다
    deadline = time.monotonic() + 30
    while not world.incident(pid).cleared and time.monotonic() < deadline:     # 원천 처리기는 기다리는 접수를 5초 뒤 다시 한다
        time.sleep(0.5)
        world.deliver()
    inc = world.incident(pid)
    assert inc.cleared and inc.state == state, (inc.state, inc.reason)
    assert (inc.reason is None) if reason is None else (inc.reason.startswith(reason) and '[설비 초기화]' in inc.reason), inc.reason
