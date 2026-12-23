"""업무 DB 마이그레이션(it/supabase/migrations) — 이미 쓰던 학생 PC의 DB에 새 마이그레이션이 들어갈 때 시작.bat 이 멈추지 않고 정해진 규칙으로 정리되는가.

새 DB를 따로 만들어 앞 마이그레이션까지 넣고, 옛 판이 남겼을 수 있는 데이터를 넣은 뒤 그 마이그레이션 파일을 실제로 적용해 결과를 본다.
"""
import pytest

from conftest import MIGRATIONS, SEED

AUDIT_CLEANUP = '20261030000068'
HEALTH_FIXES = '20261030000069'


@pytest.fixture
def db_before_068(scratch_db):
    """마이그레이션 067까지 넣은 버릴 DB(테스트마다 새로 — conftest scratch_db) → psycopg 연결."""
    import psycopg
    with psycopg.connect(scratch_db, autocommit=True) as conn:
        for sql in sorted(MIGRATIONS.glob('*.sql')):
            if sql.name >= AUDIT_CLEANUP:
                break
            conn.execute(sql.read_text(encoding='utf8'))
        conn.execute("INSERT INTO tenants(id, name) VALUES ('hyd', '시험 공장')")     # 처리 건 · 작업 행이 가리키는 테넌트
        yield conn


def apply_068(conn):
    path = next(MIGRATIONS.glob(AUDIT_CLEANUP + '_*.sql'))
    conn.execute(path.read_text(encoding='utf8'))


def running(conn, pid, incident, started, *, status='RUNNING'):
    from psycopg.types.json import Jsonb
    conn.execute("INSERT INTO bpm_proc_inst(proc_inst_id, proc_def_id, tenant_id, status, start_date, variables_data, current_activity_ids) "
                 "VALUES (%s, 'c3_cooling', 'hyd', %s, %s, %s, %s)",
                 (pid, status, started, Jsonb([{'key': 'incident', 'value': incident}]), ['T_approve']))
    conn.execute("INSERT INTO todolist(id, proc_inst_id, activity_id, status, tenant_id) VALUES (gen_random_uuid(), %s, 'T_approve', 'IN_PROGRESS', 'hyd')",
                 (pid,))


def state(conn, pid):
    inst = conn.execute('SELECT status, end_event FROM bpm_proc_inst WHERE proc_inst_id=%s', (pid,)).fetchone()
    todo = conn.execute('SELECT status FROM todolist WHERE proc_inst_id=%s', (pid,)).fetchone()
    note = conn.execute("SELECT data->>'friendly' FROM events WHERE proc_inst_id=%s AND job_id='INSTANCE_DUPLICATE_CLOSED'", (pid,)).fetchone()
    return (str(inst[0]), inst[1], str(todo[0]), note[0] if note else None)


@pytest.mark.parametrize('copies', [2, 3])
def test_같은_사건의_진행_중_처리_건이_여럿이면_가장_먼저_열린_것만_남기고_나머지는_까닭과_함께_닫는다(db_before_068, copies):
    pids = [f'c3_cooling.dup{n}' for n in range(copies)]
    for n, pid in enumerate(pids):
        running(db_before_068, pid, 'INC-1029-01', f'2026-10-29 10:0{n}:00')
    apply_068(db_before_068)
    assert state(db_before_068, pids[0]) == ('RUNNING', None, 'IN_PROGRESS', None)
    for pid in pids[1:]:
        status, end_event, todo, note = state(db_before_068, pid)
        assert (status, end_event, todo) == ('CANCELLED', 'duplicate-closed', 'CANCELLED')
        assert '먼저 열린 처리 건만 남기고' in note


@pytest.mark.parametrize('second', [
    dict(incident='INC-1029-02'),                     # 다른 사건
    dict(incident='INC-1029-01', status='COMPLETED'),  # 같은 사건이지만 이미 끝난 처리 건
])
def test_중복이_아닌_처리_건은_건드리지_않는다(db_before_068, second):
    running(db_before_068, 'c3_cooling.first', 'INC-1029-01', '2026-10-29 10:00:00')
    running(db_before_068, 'c3_cooling.other', second['incident'], '2026-10-29 10:05:00', status=second.get('status', 'RUNNING'))
    apply_068(db_before_068)
    assert state(db_before_068, 'c3_cooling.first')[0] == 'RUNNING'
    assert state(db_before_068, 'c3_cooling.other')[0] == second.get('status', 'RUNNING')


def test_정리_뒤에는_같은_사건에_진행_중_처리_건을_하나_더_열_수_없다(db_before_068):
    import psycopg
    running(db_before_068, 'c3_cooling.first', 'INC-1029-01', '2026-10-29 10:00:00')
    apply_068(db_before_068)
    with pytest.raises(psycopg.errors.UniqueViolation):
        running(db_before_068, 'c3_cooling.second', 'INC-1029-01', '2026-10-29 10:09:00')


# ---------------------------------------------------------------- 069 건강검진 고침(이미 쓰던 DB 에 들어갈 때)
STDIO_NEO4J = {"command": "python", "args": ["-m", "hydcommon.neo4j_mcp"],
               "env": {"NEO4J_URI": "bolt://neo4j:7687", "NEO4J_USERNAME": "neo4j", "NEO4J_PASSWORD": "hydpass123"}}
NEO4J_URL = {"type": "url", "url": "http://dmn-mcp:8198/neo4j/mcp", "transport": "streamable_http"}


@pytest.fixture
def db_before_069(scratch_db):
    """마이그레이션 068까지 넣은 버릴 DB(옛 판 학생 PC 의 업무 DB 자리) → psycopg 연결."""
    import psycopg
    with psycopg.connect(scratch_db, autocommit=True) as conn:
        for sql in sorted(MIGRATIONS.glob('*.sql')):
            if sql.name >= HEALTH_FIXES:
                break
            conn.execute(sql.read_text(encoding='utf8'))
        yield conn


def apply_069(conn):
    conn.execute(next(MIGRATIONS.glob(HEALTH_FIXES + '_*.sql')).read_text(encoding='utf8'))


def seed_text(skill):
    import re
    seed = (MIGRATIONS.parent / 'seed.sql').read_text(encoding='utf8')
    return re.search(r"'" + skill + r"', '[^']*', \$skill\$(.*?)\$skill\$", seed, re.S).group(1)


def text_053_new():
    import re
    src = next(MIGRATIONS.glob('20261012000053_*.sql')).read_text(encoding='utf8')
    return re.search(r"new_content text := \$new\$(.*?)\$new\$", src, re.S).group(1)


@pytest.mark.parametrize('before, after', [
    (STDIO_NEO4J, NEO4J_URL),                                                     # 기준 stdio 설정 → dmn-mcp 의 HTTP 주소
    (dict(STDIO_NEO4J, command='python3'), NEO4J_URL),                            # 같은 기준(python3)
    ({"command": "python", "args": ["-m", "my_neo4j"]}, {"command": "python", "args": ["-m", "my_neo4j"]}),   # 학생이 바꾼 설정은 그대로
    ({"type": "url", "url": "http://other:1/mcp", "transport": "streamable_http"},
     {"type": "url", "url": "http://other:1/mcp", "transport": "streamable_http"}),
], ids=['기준_stdio', '기준_python3', '학생_명령', '학생_주소'])
def test_수업_neo4j_도구가_기준_stdio_설정이면_dmn_mcp의_HTTP_주소로_바뀌고_다른_설정은_그대로다(db_before_069, before, after):
    from psycopg.types.json import Jsonb
    db_before_069.execute("INSERT INTO tenants(id, name, mcp) VALUES ('hyd', '시험', %s)", (Jsonb({'mcpServers': {'neo4j': before}}),))
    apply_069(db_before_069)
    (mcp,) = db_before_069.execute("SELECT mcp FROM tenants WHERE id='hyd'").fetchone()
    assert mcp['mcpServers']['neo4j'] == after


@pytest.mark.parametrize('content, origin, changed', [
    ('053', 'seed', True),          # 053 이 올린 판 그대로 → 지금 seed 본문
    ('student', 'seed', False),     # 강사 · 학생이 고친 본문은 그대로
    ('053', 'user', False),         # 포털에서 만든(origin=user) 같은 이름 스킬은 그대로
], ids=['053_기준_본문', '고친_본문', '학생_스킬'])
def test_예비품_구매_기준_스킬이_053_판이면_seed_본문으로_바뀐다(db_before_069, content, origin, changed):
    old = text_053_new() if content == '053' else '# 학생이 고친 구매 스킬'
    db_before_069.execute("INSERT INTO tenants(id, name) VALUES ('hyd', '시험')")
    db_before_069.execute("INSERT INTO tenant_skills(tenant_id, skill_name, description, content, origin) VALUES ('hyd', 'spare-purchase-planning', 'd', %s, %s)",
                          (old, origin))
    apply_069(db_before_069)
    apply_between(db_before_069, HEALTH_FIXES, SKILL_PLAIN_NAMES)        # 069 가 올린 본문의 제목 꼬리표는 078 이 뗀다 — 그 뒤가 지금 seed 본문이다
    (now,) = db_before_069.execute("SELECT content FROM tenant_skills WHERE skill_name='spare-purchase-planning'").fetchone()
    assert now == (seed_text('spare-purchase-planning') if changed else old)


# ---------------------------------------------------------------- 078 기본 제공 스킬의 설명 · 문서 제목
SKILL_PLAIN_NAMES = '20261114000078'
OLD_SKILL_NAMES = {      # 077 까지의 seed.sql 이 넣던 설명과 문서 제목(작업자끼리 쓰던 꼬리표가 붙어 있었다)
    'cooling-emergency-response': ('쿨러 과열 경보 — 원인 진단 · 냉각 조치 카드 (시나리오 A)', '# 냉각 긴급 대응 (시나리오 A)'),
    'pm-schedule-planning': ('정기 정비 도래 — 언제 정비할지 카드 (시나리오 B)', '# 정기 정비 계획 (시나리오 B)'),
    'spare-purchase-planning': ('예비품 재고 기준 이탈 — 발주 카드 (시나리오 C)', '# 예비품 구매 (시나리오 C)'),
}


#: 084 전의 쿨러 경보 이름(스킬 본문 · 에이전트 목표) — 경보 패턴 이름(쿨러 성능 저하) 하나로 맞췄다
OLD_COOLER = ('쿨러 과열 경보(COOLER_DEGRADATION) 한 건에서', '쿨러 성능 저하 경보(COOLER_DEGRADATION) 한 건에서')
OLD_COOLING_GOAL = '쿨러 과열 경보의 원인을 진단하고, 냉각 조치 후보를 규정 · 회사 목표로 비교해 추천 카드 한 장과 지는 대안을 올린다'


def seed_goal(agent):
    import re
    seed = (MIGRATIONS.parent / 'seed.sql').read_text(encoding='utf8')
    return re.search(r"\('" + re.escape(agent) + r"',\s*null,\s*'[^']*',\s*'agent',\s*true,\s*'agent',\s*'([^']*)'", seed).group(1)


def apply_between(conn, after, upto):
    """after 판 다음부터 upto 판까지의 마이그레이션을 차례로 넣는다."""
    for sql in sorted(MIGRATIONS.glob('*.sql')):
        if after < sql.name[:len(after)] <= upto:
            conn.execute(sql.read_text(encoding='utf8'))


def seed_skill(skill):
    """seed.sql 의 그 스킬 행 → (설명, 문서)."""
    import re
    seed = (MIGRATIONS.parent / 'seed.sql').read_text(encoding='utf8')
    m = re.search(r"'" + skill + r"', '([^']*)', \$skill\$(.*?)\$skill\$", seed, re.S)
    return m.group(1), m.group(2)


def test_새_DB의_기본_제공_스킬_설명과_문서에는_작업자끼리_쓰던_꼬리표가_없다(pg_dsn):
    import psycopg
    from student_words import WORKER_TALK
    with psycopg.connect(pg_dsn) as db:
        rows = db.execute("SELECT skill_name, description, content FROM tenant_skills WHERE tenant_id='hyd' AND origin='seed'").fetchall()
    assert {name for name, _, _ in rows} >= set(OLD_SKILL_NAMES)
    for name, description, content in rows:
        assert not WORKER_TALK.search(description) and '카드' not in description, (name, description)
        assert not WORKER_TALK.search(content.split('\n', 1)[0]), (name, content.split('\n', 1)[0])


def test_이미_쓰던_DB의_기본_제공_스킬은_지금_seed와_같아지고_고친_설명과_내가_만든_스킬은_그대로다(scratch_db):
    """seed.sql 은 새로 만든 DB 에만 들어간다 — 쓰던 DB 는 078 과 그 뒤의 마이그레이션(084 — 쿨러 경보를 경보 패턴 이름 하나로)이 같은 내용으로 맞춘다.
    에이전트 목표도 같다(084). 고친 설명 · 다른 테넌트 · 내가 만든 스킬 · 다른 테넌트의 에이전트 목표는 건드리지 않는다."""
    import psycopg
    with psycopg.connect(scratch_db, autocommit=True) as conn:
        for sql in sorted(MIGRATIONS.glob('*.sql')):
            if sql.name >= SKILL_PLAIN_NAMES:
                break
            conn.execute(sql.read_text(encoding='utf8'))
        conn.execute("INSERT INTO tenants(id, name) VALUES ('hyd', '시험 공장'), ('other', '다른 공장')")
        for skill, (old_description, old_title) in OLD_SKILL_NAMES.items():
            _, body = seed_skill(skill)
            old_body = (old_title + body[body.index('\n'):]).replace(OLD_COOLER[1], OLD_COOLER[0])     # 084 전의 본문은 옛 경보 이름
            for tenant, name, description, origin in (('hyd', skill, old_description, 'seed'), ('other', skill, old_description, 'seed'),
                                                      ('hyd', skill + '-mine', old_description, 'user')):
                conn.execute('INSERT INTO tenant_skills(tenant_id, skill_name, description, content, origin) VALUES (%s, %s, %s, %s, %s)',
                             (tenant, name, description, old_body, origin))
        conn.execute("UPDATE tenant_skills SET description='내가 고친 설명' WHERE tenant_id='hyd' AND skill_name='pm-schedule-planning'")
        conn.execute("INSERT INTO users(id, username, role, is_agent, goal, tenant_id) VALUES ('agent:cooling', '냉각 긴급 대응 에이전트', 'agent', true, %s, 'hyd'), "
                     "('agent:other-cooling', '다른 에이전트', 'agent', true, %s, 'other')", (OLD_COOLING_GOAL, OLD_COOLING_GOAL))
        for sql in sorted(MIGRATIONS.glob('*.sql')):           # 078 과 그 뒤 — 쓰던 DB 가 새 판을 받으면 시작이 차례로 적용한다
            if sql.name >= SKILL_PLAIN_NAMES:
                conn.execute(sql.read_text(encoding='utf8'))
        goals = dict(conn.execute("SELECT id, goal FROM users WHERE id LIKE 'agent:%cooling'").fetchall())
        now = {(t, n): (d, c) for t, n, d, c in conn.execute('SELECT tenant_id, skill_name, description, content FROM tenant_skills').fetchall()}
    assert goals == {'agent:cooling': seed_goal('agent:cooling'), 'agent:other-cooling': OLD_COOLING_GOAL}, goals
    for skill, (old_description, old_title) in OLD_SKILL_NAMES.items():
        description, body = seed_skill(skill)
        want_description = '내가 고친 설명' if skill == 'pm-schedule-planning' else description
        assert now[('hyd', skill)] == (want_description, body), skill
        assert now[('other', skill)][0] == old_description and now[('other', skill)][1].startswith(old_title), '다른 테넌트의 스킬은 건드리지 않는다'
        assert now[('hyd', skill + '-mine')][0] == old_description and now[('hyd', skill + '-mine')][1].startswith(old_title), '내가 만든 스킬은 건드리지 않는다'


def outbox(conn, pid, decision):
    import uuid
    from psycopg.types.json import Jsonb
    todo = str(uuid.uuid4())
    conn.execute("INSERT INTO todolist(id, proc_inst_id, activity_id, status, tenant_id) VALUES (%s, %s, 'T_approve', 'DONE', 'hyd')", (todo, pid))
    conn.execute("INSERT INTO process_approval_outbox(todo_id, proc_inst_id, tenant_id, decision_id, payload, status) VALUES (%s, %s, 'hyd', %s, %s, 'PENDING')",
                 (todo, pid, decision, Jsonb({'decision': decision})))
    return todo


@pytest.mark.parametrize('end_event, status', [('duplicate-closed', 'DISCARDED'), (None, 'PENDING')], ids=['068이_닫은_중복', '진행_중_처리_건'])
def test_068이_닫은_중복_처리_건의_승인_전달_대기는_폐기되고_다른_처리_건은_그대로다(db_before_069, end_event, status):
    db_before_069.execute("INSERT INTO tenants(id, name) VALUES ('hyd', '시험')")
    running(db_before_069, 'c3_cooling.x', 'INC-1029-09', '2026-10-29 10:00:00',
            status='CANCELLED' if end_event else 'RUNNING')
    db_before_069.execute('UPDATE bpm_proc_inst SET end_event=%s WHERE proc_inst_id=%s', (end_event, 'c3_cooling.x'))
    todo = outbox(db_before_069, 'c3_cooling.x', 'DEC-dup')
    apply_069(db_before_069)
    got, history = db_before_069.execute('SELECT status, history FROM process_approval_outbox WHERE todo_id=%s', (todo,)).fetchone()
    assert got == status
    if status == 'DISCARDED':
        assert history[-1]['previous_status'] == 'PENDING' and '068' in history[-1]['reason']


WRITES = [
    ("INSERT INTO public.tenants(id, name) VALUES ('evil', 'x')", 'tenants'),
    ("UPDATE public.tenants SET mcp = '{}'::jsonb", 'tenants'),
    ("INSERT INTO public.todolist(id, proc_inst_id, activity_id, status, tenant_id) VALUES (gen_random_uuid(), 'p', 'a', 'TODO', 'hyd')", 'todolist'),
    ("DELETE FROM public.process_rework_receipt", 'process_rework_receipt'),
    ("SELECT * FROM public.process_rework_receipt", 'process_rework_receipt'),
]


@pytest.mark.parametrize('role', ['anon', 'authenticated'])
@pytest.mark.parametrize('sql, table', WRITES, ids=[f'{w[1]}_{w[0].split()[0]}' for w in WRITES])
def test_공개_키_역할은_업무_표에_쓰거나_재작업_영수증을_읽지_못한다(pg_dsn, role, sql, table):
    """G2-02: 시드까지 들어간 학생 PC 의 업무 DB(묶음 DB)에서 Supabase 공개 키 역할(anon · 가입한 사용자 authenticated)로 해 본다."""
    import psycopg
    with psycopg.connect(pg_dsn) as conn:
        conn.execute(f'SET LOCAL ROLE {role}')
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute(sql)


def test_CMMS_표준_작업은_지금_지식의_SOP_번호이고_옛_번호는_없다(db_before_069):
    """FG 넘김: 표준 작업이 옛 SOP 번호(037)라 손익이 모든 작업지시 카드에서 「미확인」이었다."""
    apply_069(db_before_069)
    rows = dict(db_before_069.execute('SELECT sop, part_no FROM ent.task_standards').fetchall())
    assert rows == {'SOP-COOL-14': None, 'SOP-COOL-15': None, 'SOP-FAN-11': 'P-FAN-BRG', 'SOP-FAN-12': 'P-FAN-BRG'}


def inbox(conn, kind, status, parent=None, semantic='a'):
    row = conn.execute(
        "INSERT INTO process_source_inbox(tenant_id, source, delivery_key, topic, partition_no, offset_no, event_key, asset, kind, payload, "
        "payload_sha, semantic_sha, wire_kind, wire_base64, wire_sha, policy, status, parent_id) "
        "VALUES ('hyd', 'kafka', gen_random_uuid()::text, 'plant.status', 0, (random() * 1e9)::bigint, 'ack:CMD-1', 'HYD-01', %s, '{}', "
        "repeat('0', 64), repeat(%s, 64), 'decoded', '', repeat('0', 64), '{}', %s, %s) RETURNING id",
        (kind, semantic, status, parent)).fetchone()
    return row[0]


def test_쌓인_같은_명령_응답_중복_접수는_지우고_설비_상태는_원래_접수를_가리킨다(db_before_069):
    """P2-01: 설비 상태에 실린 같은 명령 응답이 1초마다 「중복 접수」 행으로 쌓였다(코드는 FB 가 고침 — 이미 쌓인 행)."""
    first = inbox(db_before_069, 'ACK', 'HANDLED')
    dups = [inbox(db_before_069, 'ACK', 'DUPLICATE', first) for _ in range(3)]
    conflicts = [inbox(db_before_069, 'ACK', 'CONFLICT', first, semantic='b') for _ in range(2)]
    db_before_069.execute("INSERT INTO process_source_state(tenant_id, asset, source_time, receipt_id, payload) VALUES ('hyd', 'HYD-01', now(), %s, '{}')",
                          (dups[-1],))
    apply_069(db_before_069)
    left = [r for (r,) in db_before_069.execute('SELECT id FROM process_source_inbox ORDER BY id').fetchall()]
    (state,) = db_before_069.execute("SELECT receipt_id FROM process_source_state WHERE asset='HYD-01'").fetchone()
    assert left == [first, conflicts[0]] and state == first


def test_처리_기록_위치는_옛_위치를_이어받고_새_기록은_시각_순서로_다음_번호를_받는다(db_before_069):
    """G2-11: 스트림 위치를 찾으려 조회마다 events 전체를 훑었다 — 위치를 events 칸 하나와 「위치 없음」 부분 색인으로."""
    for n, at in enumerate(('2026-10-30 10:00', '2026-10-30 10:01')):
        db_before_069.execute("INSERT INTO events(id, job_id, event_type, data, \"timestamp\") VALUES (%s, 'j', 'task_started', '{}', %s)", (f'old{n}', at))
        db_before_069.execute('INSERT INTO event_stream_positions(event_id) VALUES (%s)', (f'old{n}',))
    apply_069(db_before_069)
    db_before_069.execute("INSERT INTO events(id, job_id, event_type, data, \"timestamp\") VALUES ('new-late', 'j', 'task_started', '{}', '2026-10-30 10:05'), "
                          "('new-early', 'j', 'task_started', '{}', '2026-10-30 10:03')")
    (count,) = db_before_069.execute('SELECT public.publish_event_positions()').fetchone()
    order = [r for (r,) in db_before_069.execute('SELECT id FROM events ORDER BY stream_position').fetchall()]
    assert count == 2 and order == ['old0', 'old1', 'new-early', 'new-late']
    assert db_before_069.execute("SELECT to_regclass('public.event_stream_positions')").fetchone() == (None,)


FOLLOWUPS = '20261030000070'


@pytest.fixture
def db_before_070(scratch_db):
    """마이그레이션 069까지 넣은 버릴 DB → psycopg 연결."""
    import psycopg
    with psycopg.connect(scratch_db, autocommit=True) as conn:
        for sql in sorted(MIGRATIONS.glob('*.sql')):
            if sql.name >= FOLLOWUPS:
                break
            conn.execute(sql.read_text(encoding='utf8'))
        yield conn


def apply_070(conn):
    conn.execute(next(MIGRATIONS.glob(FOLLOWUPS + '_*.sql')).read_text(encoding='utf8'))


@pytest.mark.parametrize('topic, kind', [('audit', 'REJECT'), ('plant.status', 'ACK')], ids=['관문_거절', '명령_응답'])
def test_원천_접수는_명령_관문의_거절을_받는다(db_before_070, topic, kind):
    """G3b-9: 관문 거절(감사 토픽)이 접수 종류 · 토픽 검사에 없어 insert 에서 실패했다."""
    apply_070(db_before_070)
    (n,) = db_before_070.execute(
        "INSERT INTO process_source_inbox(tenant_id, source, delivery_key, topic, partition_no, offset_no, event_key, asset, kind, payload, "
        "payload_sha, semantic_sha, wire_kind, wire_base64, wire_sha, policy, status) VALUES ('hyd', 'kafka', gen_random_uuid()::text, %s, 0, 1, "
        "'k', 'HYD-01', %s, '{}', repeat('0', 64), repeat('0', 64), 'decoded', '', repeat('0', 64), '{}', 'PENDING') RETURNING id",
        (topic, kind)).fetchone()
    assert n


def test_순정_공급사_여부는_공급사_원장에_있고_견적_읽기에_실린다(db_before_070):
    """G3b-27: 순정 여부를 표시 이름 글자로 가렸다 — 주인은 업무 DB 공급사 원장."""
    db_before_070.execute("INSERT INTO ent.suppliers(id, key, name, part_no, price, fail_rate, lead_d, avl, quality_score) VALUES "
                          "('sup:a','a','A','P-CLR-CORE',1,0,1,true,1), ('sup:b','b','B','P-CLR-CORE',1,0,1,true,1)")
    apply_070(db_before_070)
    oem = dict(db_before_070.execute("SELECT supplier, oem FROM jsonb_to_recordset(ent.part_quotes_read('P-PMP-SEAL')->'records') "
                                     "AS r(supplier text, oem boolean)").fetchall())
    assert oem == {'sup:a': False, 'sup:b': True}


def test_원문에_값이_없는_표준_작업과_쓰는_길_없는_업무_표는_없다(db_before_070):
    """069 §9 가 팬 점검 · 벨트 교체에 베어링 소모를 지어 넣었다 — 강사 서명 원문에 그 값이 없다."""
    apply_070(db_before_070)
    sops = {s for (s,) in db_before_070.execute('SELECT sop FROM ent.task_standards').fetchall()}
    tables = db_before_070.execute("SELECT to_regclass('ent.shipments'), to_regclass('ent.lot_dispositions'), to_regclass('ent.ems_actions')").fetchone()
    assert sops == {'SOP-COOL-14', 'SOP-COOL-15'} and tables == (None, None, None)


# ---------------------------------------------------------------- 073 기준 흐름 2.4 의 폼
BASE_FLOW_FORMS = '20261114000073'
OLD_FORMS = {       # 072 까지의 seed.sql 이 넣던 두 행(시나리오 A 의 정답 id 가 예시였고, 승인 폼에는 거절 칸이 없었다)
    'diagnose': [{'key': 'cause', 'type': 'text', 'text': '판정한 원인 노드 id (예: cause:cooler-fin-fouling)'},
                 {'key': 'failure_mode', 'type': 'text', 'text': '고장 유형 노드 id (예: fm:cooler-cooling-loss)'},
                 {'key': 'guide_card', 'type': 'object', 'text': 'hyd-dmn diagnose 도구가 돌려준 가이드 카드 객체 그대로 (alert · causes · recommended · skills · citations · summary)'}],
    'select_card': [{'key': 'chosen_skill', 'type': 'text', 'text': '고른 스킬(SOP) id'},
                    {'key': 'chosen_skill_kind', 'type': 'select', 'text': '스킬 종류', 'items': [{'control': '즉시 제어'}, {'work_order': '작업지시만'}]}],
    'escalate': [{'key': 'note', 'type': 'textarea', 'text': '생산관리자 확인 메모'}],
}


def base_flow_forms():
    import json
    from conftest import DEFINITIONS
    raw = json.loads((DEFINITIONS / 'anomaly_response_v22.json').read_text(encoding='utf8'))
    return {fid: form['fields_json'] for fid, form in raw['forms'].items()}


def test_새_DB의_폼_표는_기준_흐름_정의의_폼과_같다(pg_dsn):
    """폼의 정본은 정의 판본 안의 forms 다 — 시드의 폼 표가 따로 놀면(전에는 승인 폼의 조치 종류가 정의는 넷, 시드는 둘이었다) 정의에 묶이지 않은
    작업 행이 다른 계약을 읽는다."""
    import psycopg
    with psycopg.connect(pg_dsn) as db:
        rows = dict(db.execute("SELECT id, fields_json FROM form_def WHERE tenant_id='hyd' AND proc_def_id='anomaly_response'").fetchall())
    assert rows == base_flow_forms()


def test_이미_쓰던_DB의_진단_폼과_승인_폼은_지금_기준_흐름의_폼으로_바뀌고_다른_폼은_그대로다(scratch_db):
    import psycopg
    from psycopg.types.json import Jsonb
    with psycopg.connect(scratch_db, autocommit=True) as conn:
        for sql in sorted(MIGRATIONS.glob('*.sql')):
            if sql.name >= BASE_FLOW_FORMS:
                break
            conn.execute(sql.read_text(encoding='utf8'))
        conn.execute("INSERT INTO tenants(id, name) VALUES ('hyd', '시험 공장'), ('other', '다른 공장')")
        for tenant in ('hyd', 'other'):
            for fid, fields in OLD_FORMS.items():
                conn.execute("INSERT INTO form_def(id, tenant_id, proc_def_id, activity_id, fields_json) VALUES (%s, %s, 'anomaly_response', %s, %s)",
                             (fid, tenant, 'task:' + fid, Jsonb(fields)))
        conn.execute(next(MIGRATIONS.glob(BASE_FLOW_FORMS + '_*.sql')).read_text(encoding='utf8'))
        after_073 = dict(conn.execute("SELECT id, fields_json FROM form_def WHERE tenant_id='hyd'").fetchall())
        for sql in sorted(MIGRATIONS.glob('*.sql')):          # 그 뒤 판이 폼을 다시 맞춘다(079 — 승인 폼의 칸 설명을 화면 용어로)
            if sql.name > next(MIGRATIONS.glob(BASE_FLOW_FORMS + '_*.sql')).name:
                conn.execute(sql.read_text(encoding='utf8'))
        now = {(t, i): f for t, i, f in conn.execute('SELECT tenant_id, id, fields_json FROM form_def').fetchall()}
    assert '거절하면 비운다' in str(after_073['select_card']) and '반려하면 비운다' in str(now[('hyd', 'select_card')])   # 079 가 바꾼 것
    want = base_flow_forms()
    assert now[('hyd', 'diagnose')] == want['diagnose'] and now[('hyd', 'select_card')] == want['select_card']
    assert 'cooler-fin-fouling' not in str(now[('hyd', 'diagnose')]) and 'fm:cooler' not in str(now[('hyd', 'diagnose')])
    assert now[('hyd', 'escalate')] == OLD_FORMS['escalate'], '바뀌지 않은 폼은 건드리지 않는다'
    assert {i: now[('other', i)] for i in OLD_FORMS} == OLD_FORMS, '다른 테넌트의 폼은 건드리지 않는다'


# ---------------------------------------------------------------- 076 역할의 정본을 업무 DB 하나로
ROLES_ONE_SOURCE = '20261114000076'


def _db_before_076(scratch_db):
    import psycopg
    conn = psycopg.connect(scratch_db, autocommit=True)
    for sql in sorted(MIGRATIONS.glob('*.sql')):
        if sql.name >= ROLES_ONE_SOURCE:
            break
        conn.execute(sql.read_text(encoding='utf8'))
    return conn


def _roles(conn):
    return (sorted(r for (r,) in conn.execute("SELECT id FROM users WHERE id LIKE 'role:%' AND NOT is_agent").fetchall()),
            sorted(r for (r,) in conn.execute("SELECT role_id FROM role_members WHERE user_id='user:me'").fetchall()))


def test_이미_쓰던_DB에_지식이_가리키는_두_역할이_생기고_담당자가_그_구성원이_된다(scratch_db):
    """지식 그래프에는 있는데 업무 DB 에 없던 역할(품질팀장 · 공장장) — 문서가 그 역할의 승인을 말하면 승인이 「구성원 아님」으로 막혔다.
    새 DB 는 시드가 같은 모습을 넣는다(시드 ↔ 지식 그래프의 대조는 test_agent_authoring 의 역할 목록 시험)."""
    with _db_before_076(scratch_db) as conn:
        conn.execute("INSERT INTO tenants(id, name) VALUES ('hyd', '시험 공장')")
        conn.execute("INSERT INTO users(id, username, role, is_agent, tenant_id) VALUES ('role:operator', '운전원', 'operator', false, 'hyd'), "
                     "('user:me', '담당자', 'manager', false, 'hyd'), ('role:u-mine', '내가 만든 역할', 'manager', false, 'hyd')")
        conn.execute("INSERT INTO role_members(tenant_id, role_id, user_id) VALUES ('hyd', 'role:operator', 'user:me'), ('hyd', 'role:u-mine', 'user:me')")
        path = next(MIGRATIONS.glob(ROLES_ONE_SOURCE + '_*.sql'))
        conn.execute(path.read_text(encoding='utf8'))
        roles, mine = _roles(conn)
        assert roles == mine == ['role:operator', 'role:plant-mgr', 'role:quality-mgr', 'role:u-mine']       # 있던 역할 · 구성원은 그대로
        conn.execute(path.read_text(encoding='utf8'))                                                        # 다시 적용해도 같다
        assert _roles(conn) == (roles, mine)


def test_테넌트가_없는_새_DB에서는_역할_마이그레이션이_아무것도_넣지_않는다(scratch_db):
    """새 DB 에서는 마이그레이션이 시드보다 먼저 돈다 — 테넌트 없이 사용자 행을 넣으면 그 자리에서 멈춘다(시드가 같은 모습을 넣는다)."""
    with _db_before_076(scratch_db) as conn:
        conn.execute(next(MIGRATIONS.glob(ROLES_ONE_SOURCE + '_*.sql')).read_text(encoding='utf8'))
        assert _roles(conn) == ([], [])


PM_PLAN_ORDER_ONLY = '20261123000082'
HANDOVER_ROLE_BINDINGS = '20261123000083'


def _db_before(scratch_db, cut):
    import psycopg
    conn = psycopg.connect(scratch_db, autocommit=True)
    for sql in sorted(MIGRATIONS.glob('*.sql')):
        if sql.name >= cut:
            break
        conn.execute(sql.read_text(encoding='utf8'))
    return conn


def test_이미_쓰던_DB에서_정기_정비가_아닌_요청에_붙은_이번_회차_표시는_지워지고_원문_정비_범위_요청의_표시는_남는다(scratch_db):
    """047 의 트리거가 도래 설비의 예정된 정비 시간 요청이면 무엇이든 이번 회차 정기 정비 요청으로 표시해 둔 DB — 082 가 트리거를 지우고, 정기 정비가
    아닌 요청(원문 정비 범위가 없는 요청)을 가리키는 표시만 비운다. 그 설비의 「정기 점검 도래」가 다시 켜진다."""
    with _db_before(scratch_db, PM_PLAN_ORDER_ONLY) as conn:
        conn.execute("UPDATE ent.pm_counters SET since_pm_h=1960, plan_wo=NULL, plan_window=NULL, planned_at=NULL WHERE asset IN ('HYD-02', 'HYD-03')")
        window = conn.execute("SELECT id, starts_at FROM ent.next_maintenance_windows('HYD-03', 14) ORDER BY starts_at LIMIT 1").fetchone()
        conn.execute("INSERT INTO ent.work_orders(id, asset, task, window_label, window_id, window_starts_at) "
                     "VALUES ('WO-COOLER', 'HYD-03', 'SOP-COOL-14 쿨러 핀 세척', '야간', %s, %s)", window)
        assert conn.execute("SELECT plan_wo FROM ent.pm_counters WHERE asset='HYD-03'").fetchone() == ('WO-COOLER',), '옛 트리거가 표시한다(고치기 전 상태)'
        conn.execute("INSERT INTO ent.work_orders(id, asset, task, window_label, maintenance_plan) "
                     "VALUES ('WO-PM-SCOPE', 'HYD-02', '2,000 h 정기 점검', '야간', '{\"scope\": \"single\"}'::jsonb)")
        conn.execute("UPDATE ent.pm_counters SET plan_wo='WO-PM-SCOPE', plan_window='야간', planned_at=now() WHERE asset='HYD-02'")
        path = next(MIGRATIONS.glob(PM_PLAN_ORDER_ONLY + '_*.sql'))
        conn.execute(path.read_text(encoding='utf8'))
        marks = dict(conn.execute("SELECT asset, plan_wo FROM ent.pm_counters WHERE asset IN ('HYD-02', 'HYD-03')").fetchall())
        assert marks == {'HYD-02': 'WO-PM-SCOPE', 'HYD-03': None}
        alerts = dict(conn.execute("SELECT asset, pm_alert FROM ent.pm_status WHERE asset IN ('HYD-02', 'HYD-03')").fetchall())
        assert alerts == {'HYD-02': False, 'HYD-03': True}
        conn.execute("INSERT INTO ent.work_orders(id, asset, task, window_label, window_id, window_starts_at) "
                     "VALUES ('WO-COOLER-2', 'HYD-03', 'SOP-COOL-14 쿨러 핀 세척', '야간', %s, %s)", window)
        assert conn.execute("SELECT plan_wo FROM ent.pm_counters WHERE asset='HYD-03'").fetchone() == (None,), '082 뒤에는 표시하지 않는다'
        conn.execute(path.read_text(encoding='utf8'))                                                        # 다시 적용해도 같다
        assert dict(conn.execute("SELECT asset, plan_wo FROM ent.pm_counters WHERE asset IN ('HYD-02', 'HYD-03')").fetchall()) == marks


def test_진행_중이던_교대_처리_건의_역할_묶음에_남은_지운_직원은_역할로_바뀌고_끝난_처리_건은_그대로다(scratch_db):
    """04 D5: 072 는 열린 작업 · 알림만 담당자에게 넘겼다 — 진행 중 교대 처리 건이 들고 있는 역할 묶음(처리 건의 묶음이 정의의 묶음보다 먼저다)에는
    지운 직원 id 가 남아, 다음 사람 단계가 없는 사람 앞으로 열렸다."""
    from psycopg.types.json import Jsonb
    old = [{'name': '인계자', 'endpoint': 'user:kim-op', 'resolutionRule': '옛 판'}, {'name': '인수자', 'endpoint': 'user:choi-op'},
           {'name': '에이전트', 'endpoint': 'agent:handover'}]
    with _db_before(scratch_db, HANDOVER_ROLE_BINDINGS) as conn:
        conn.execute("INSERT INTO tenants(id, name) VALUES ('hyd', '시험 공장')")
        for pid, status, bindings in (('P-RUN', 'RUNNING', old), ('P-DONE', 'COMPLETED', old), ('P-NULL', 'RUNNING', None),
                                      ('P-OTHER', 'RUNNING', [{'name': '운전원', 'endpoint': 'role:operator'}])):
            conn.execute("INSERT INTO bpm_proc_inst(proc_inst_id, proc_def_id, tenant_id, status, start_date, variables_data, current_activity_ids, role_bindings) "
                         "VALUES (%s, 'shift_handover', 'hyd', %s, now(), %s, %s, %s)",
                         (pid, status, Jsonb([]), ['T'], Jsonb(bindings) if bindings is not None else None))
        path = next(MIGRATIONS.glob(HANDOVER_ROLE_BINDINGS + '_*.sql'))
        conn.execute(path.read_text(encoding='utf8'))
        now = dict(conn.execute('SELECT proc_inst_id, role_bindings FROM bpm_proc_inst').fetchall())
        assert now['P-RUN'] == [{'name': '인계자', 'endpoint': 'role:shift-out', 'resolutionRule': '옛 판'}, {'name': '인수자', 'endpoint': 'role:shift-in'},
                                {'name': '에이전트', 'endpoint': 'agent:handover'}]
        assert now['P-DONE'] == old and now['P-NULL'] is None and now['P-OTHER'] == [{'name': '운전원', 'endpoint': 'role:operator'}]


STATUS_NAMES = '20261224000301'
OLD_NAMES = ('배정됨', '승인됨 → 발주')


def test_이미_쓰던_DB의_정비_요청과_발주는_화면과_같은_상태_이름이_되고_그_뒤에도_취소되며_AI가_쓴_글은_그때_그대로다(scratch_db):
    """2026-12-24 11회차: 같은 상태를 사람은 화면에서 「접수됨」으로, AI 에이전트는 업무 DB 에서 「배정됨」으로 읽었다. 옛 이름으로 등록한 요청 · 발주를 실제 업무 함수로 만들어 두고
    새 마이그레이션을 넣은 뒤, 되돌리기가 지금 줄을 그대로 받아들이는지까지 본다."""
    import uuid
    from datetime import datetime, timezone
    import psycopg
    from psycopg.types.json import Jsonb
    from entsim.supabase_backend import SupabaseEnterprise
    ent = SupabaseEnterprise(lambda: psycopg.connect(scratch_db, connect_timeout=5))
    act = lambda skill, asset, **more: {'decision': 'DEC-' + uuid.uuid4().hex[:12], 'option': 'opt-1', 'skill': skill, 'asset': asset, 'by': 'user:me', **more}      # noqa: E731
    said, when = '정비 요청 1건은 ‘배정됨’ 상태입니다', datetime(2026, 12, 1, tzinfo=timezone.utc)
    with _db_before(scratch_db, STATUS_NAMES) as conn:
        conn.execute(SEED.read_text(encoding='utf8'))
        order = ent.execute(act('skill:schedule-maintenance', 'HYD-01', params={'task': '쿨러 핀 세척', 'window': '즉시'}))
        buy = ent.execute(act('skill:procure-part', 'HYD-03', params={'supplier': 'sup:b', 'part_no': 'P-PMP-SEAL', 'qty': 6}))
        assert (order['after']['status'], buy['after']['status']) == OLD_NAMES, '고치기 전 상태'
        conn.execute("INSERT INTO bpm_proc_inst(proc_inst_id, proc_def_id, tenant_id, status, start_date, variables_data, current_activity_ids, updated_at) "
                     "VALUES ('P-1', 'c3_cooling', 'hyd', 'COMPLETED', now(), %s, %s, %s)", (Jsonb([{'key': 'work_order', 'value': {'after': order['after']}}, {'key': 'handover_summary', 'value': said}]), [], when))
        conn.execute("INSERT INTO todolist(id, proc_inst_id, activity_id, status, tenant_id, output) VALUES (gen_random_uuid(), 'P-1', 'T_wo', 'DONE', 'hyd', %s)",
                     (Jsonb({'work_order': {'after': order['after']}, 'text': said}),))
        conn.execute("ALTER TABLE bpm_proc_inst DISABLE TRIGGER USER"); conn.execute("UPDATE bpm_proc_inst SET updated_at=%s", (when,)); conn.execute("ALTER TABLE bpm_proc_inst ENABLE TRIGGER USER")
        path = next(MIGRATIONS.glob(STATUS_NAMES + '_*.sql'))
        for _ in range(2):                                                     # 다시 적용해도 같다
            conn.execute(path.read_text(encoding='utf8'))
        assert conn.execute('SELECT status FROM ent.work_orders WHERE id=%s', (order['ref'],)).fetchone() == ('접수됨',)
        assert conn.execute('SELECT status FROM ent.purchase_requests WHERE id=%s', (buy['ref'],)).fetchone() == ('발주함 · 입고 대기',)
        same = [conn.execute(f'SELECT to_jsonb(w) = t.after FROM {table} w JOIN ent.transactions t ON t.id = %s WHERE w.id = %s', (tx['id'], tx['ref'])).fetchone()[0]
                for table, tx in (('ent.work_orders', order), ('ent.purchase_requests', buy))]
        assert same == [True, True], '함께 취소하기 · 일정 변경은 지금 줄을 거래 때의 사진과 통째로 견준다'
        values, touched = conn.execute("SELECT variables_data, updated_at FROM bpm_proc_inst WHERE proc_inst_id='P-1'").fetchone()
        output = conn.execute("SELECT output FROM todolist WHERE proc_inst_id='P-1'").fetchone()[0]
        assert values[0]['value']['after']['status'] == output['work_order']['after']['status'] == '접수됨' and values[1]['value'] == output['text'] == said, (values, output)
        assert touched == when, '이름만 바뀐 처리 건이 방금 고친 것처럼 되지 않는다'
        on = conn.execute("SELECT count(*) FROM pg_trigger WHERE NOT tgisinternal AND tgenabled = 'D' AND tgrelid IN ('todolist'::regclass, 'bpm_proc_inst'::regclass)").fetchone()
        assert on == (0,), '잠깐 끈 트리거가 꺼진 채 남지 않는다'
        left = conn.execute("SELECT p.proname FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace WHERE n.nspname = 'ent' AND p.prosrc ~ %s UNION ALL "
                            "SELECT table_name || '.' || column_name FROM information_schema.columns WHERE table_schema = 'ent' AND column_default ~ %s", ('|'.join(OLD_NAMES),) * 2).fetchall()
        assert left == [], left
        for tx, back in ((order, 'skill:cancel-work-order'), (buy, 'skill:cancel-purchase-request')):
            assert ent.execute({'decision': tx['decision'], 'skill': back, 'by': 'user:me', 'params': {'ref': tx['ref']}, 'compensates': tx['id']})['compensates'] == tx['id']
        assert ent.execute(act('skill:schedule-maintenance', 'HYD-01', params={'task': '쿨러 핀 세척', 'window': '즉시'}))['after']['status'] == '접수됨'
