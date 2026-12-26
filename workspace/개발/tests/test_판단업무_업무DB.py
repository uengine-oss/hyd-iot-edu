"""2026-12-22 포털 점검 — 업무 DB(마이그레이션 20261223000201)의 장면들. 실제 Supabase PostgreSQL 이 있어야 돈다(HYD_TEST_DSN — conftest).

이미 쓰던 DB 는 앞 마이그레이션까지 넣은 새 DB 에 옛 판이 남겼을 줄을 넣고 새 마이그레이션을 실제로 적용해 본다."""
import json

import psycopg
import pytest

from conftest import MIGRATIONS
from test_entsim_supabase_backend import decision, ent, ent_dsn, sql, work_order  # noqa: F401 — 같은 업무 DB 준비(픽스처)

FACTS_AS_KNOWN = '20261223000201'


@pytest.fixture
def before(scratch_db):
    """새 마이그레이션 바로 앞까지 넣은 DB(이미 쓰던 학생 PC) → 연결."""
    with psycopg.connect(scratch_db, autocommit=True) as conn:
        for path in sorted(MIGRATIONS.glob('*.sql')):
            if path.name < FACTS_AS_KNOWN:
                conn.execute(path.read_text(encoding='utf8'))
        yield conn


def apply(conn):
    conn.execute(next(MIGRATIONS.glob(FACTS_AS_KNOWN + '_*.sql')).read_text(encoding='utf8'))


def one(conn, query, *args):
    return conn.execute(query, args).fetchone()


# ---------------------------------------------------------------- 생산 오더 잔량
def test_오더_잔량은_기준_시각부터_계획_속도로_만든_만큼_줄고_기준_시각에는_처음_값이다(ent, ent_dsn):
    """전에는 납기까지 남은 시간만 흐르고 잔량 1,500개는 그대로라, 고장을 내고 두 시간 뒤에는 생산을 줄이지 않는 조치에도 지연 위약금이 붙었다."""
    ent.reanchor()
    start = ent.read('mes_orders', asset='HYD-01')['facts']
    assert (start['remaining_qty'], round(start['due_in_h'], 1)) == (1500, 6.0)
    sql(ent_dsn, "UPDATE ent.production_order_base SET counted_at = now() - interval '2 hours', due_at = now() + interval '4 hours' WHERE asset='HYD-01'")
    later = ent.read('mes_orders', asset='HYD-01')['facts']
    assert later['remaining_qty'] == 900 and round(later['due_in_h'], 1) == 4.0, '300개/시간 × 2시간 = 600개를 만들었다'
    assert sql(ent_dsn, "SELECT remaining_qty FROM ent.production_orders WHERE asset='HYD-01'") == [(900,)], '표를 바로 읽어도 같은 값이다'
    assert next(o for o in ent.snapshot()['mes']['orders'] if o['asset'] == 'HYD-01')['remaining_qty'] == 900
    sql(ent_dsn, "UPDATE ent.production_order_base SET counted_at = now() - interval '9 hours' WHERE asset='HYD-01'")
    assert sql(ent_dsn, "SELECT remaining_qty FROM ent.production_orders WHERE asset='HYD-01'") == [(0,)], '음수로 내려가지 않는다'
    ent.reanchor()
    assert ent.read('mes_orders', asset='HYD-01')['facts']['remaining_qty'] == 1500


def test_읽기_계정은_지금_잔량을_내는_뷰만_읽는다(ent_dsn):
    from conftest import ent_reader
    with psycopg.connect(ent_reader(ent_dsn)) as db:
        assert len(db.execute('SELECT remaining_qty FROM ent.production_orders').fetchall()) == 3
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            db.execute('SELECT counted_qty FROM ent.production_order_base')


def test_센_수량이_든_표는_감추고_설비의_표와_외래_키는_지금_잔량을_내는_뷰의_이름으로_말한다(ent_dsn):
    """뷰에는 외래 키가 걸리지 않아, 표를 뷰로 바꾸면 「두 DB 묶어 보기」(설비 코드를 가리키는 표만 모음)에서 생산 오더가 말없이 빠진다."""
    from conftest import ent_reader
    from enterprise_mcp.catalog import CATALOG_SQL
    from hydcommon import fabric
    with psycopg.connect(ent_reader(ent_dsn)) as db:
        fk = {(t, c): to for t, _, _, c, _, _, _, _, to in db.execute(fabric.CATALOG_SQL, {'schema': 'ent', 'tables': None}).fetchall() if to}
        document = json.dumps(db.execute(CATALOG_SQL).fetchone()[0], ensure_ascii=False)
    assert fk[('production_orders', 'asset')] == 'assets.code' and fk[('sales_contracts', 'order_id')] == 'production_orders.order_id'
    assert not any(t == 'pm_status' for t, _ in fk), '읽을 수 있는 표 위의 뷰까지 넣으면 같은 값이 두 번 나온다'
    assert 'production_order_base' not in document and 'REFERENCES production_orders(order_id)' in document


# ---------------------------------------------------------------- 정기 정비 운전시간
def test_정비_시간에_닿을_때의_운전시간은_기다려도_줄지_않고_지금_운전시간_1950은_그대로다(ent, ent_dsn):
    ent.reanchor()
    first = ent.read('pm_status', asset='HYD-02')['facts']
    assert (float(first['pm_since_h']), float(first['hours_at_next_window'])) == (1950.0, 1959.0)
    # 세 시간이 흐른 모습: 기준점(계수기를 읽은 시각 · 정비 시간)이 함께 세 시간 앞에 있다
    sql(ent_dsn, "UPDATE ent.pm_counters SET read_at = read_at - interval '3 hours'")
    sql(ent_dsn, "UPDATE ent.maintenance_window_rules SET first_at = first_at - interval '3 hours'")
    later = ent.read('pm_status', asset='HYD-02')['facts']
    assert (float(later['pm_since_h']), float(later['hours_at_next_window'])) == (1950.0, 1959.0), '전에는 1,956 으로 줄었다'
    assert later['night_window_in_h'] < first['night_window_in_h'] and 'bundle_crew_ok' not in later


# ---------------------------------------------------------------- 정비 요청
def test_정비_요청은_절차_번호를_칸에_싣고_할_일과_시기를_한_번씩만_말한다(ent):
    tx = ent.execute(work_order(task='쿨러 핀 세척 (SOP-COOL-14)', sop='SOP-COOL-14'))
    assert tx['detail'] == 'HYD-01 쿨러 핀 세척 (SOP-COOL-14) · 즉시' and tx['after']['sop'] == 'SOP-COOL-14'
    follow = ent.execute(work_order(task='오일 쿨러 점검(팬 최대 운전 뒤)', window='일정 미정 — 정비 담당자가 정함'))
    assert follow['detail'] == 'HYD-01 오일 쿨러 점검(팬 최대 운전 뒤) · 일정 미정 — 정비 담당자가 정함' and follow['after']['sop'] is None


def test_정비한_세척은_정비_이력의_세척_횟수에_들어간다(ent):
    """전에는 이력의 할 일이 「SOP-COOL-14 쿨러 핀 세척 → …」으로 시작해, 「쿨러 핀 세척」으로 시작하는 이력만 세는 횟수에서 빠졌다."""
    count = ent.read('cmms_history', asset='HYD-01')['facts']['cleans_60d']
    wo = ent.execute(work_order(task='쿨러 핀 세척 (SOP-COOL-14)', sop='SOP-COOL-14'))
    ent.execute({'decision': decision(), 'skill': 'skill:complete-maintenance', 'asset': 'HYD-01', 'by': 'user:me', 'params': {'ref': wo['ref'], 'sop': 'SOP-COOL-14'}})
    facts = ent.read('cmms_history', asset='HYD-01')['facts']
    assert (facts['cleans_60d'], facts['last_clean_days']) == (count + 1, 0)


# ---------------------------------------------------------------- 정비 인원
def _plan(ent_dsn, required, crew, scope='bundle'):
    """승인한 정비 계획 — maintenance_policy.scope 가 내는 꼴을 지금 업무 DB 값으로. bundle = 함께 정비할 두 대(HYD-02 · HYD-03), single = HYD-02 한 대. 부품은 예약한다."""
    from hydcommon import maintenance_policy as mp
    signed = json.loads((MIGRATIONS.parents[1] / 'process' / 'procsvc' / 'course_extractions.json').read_text(encoding='utf8'))
    found = []

    def walk(x):
        if isinstance(x, dict):
            p = x.get('maintenance_policy')
            if isinstance(p, dict) and (p.get('scope'), p.get('stock_effect')) == (scope, 'reserve'):
                found.append(p)
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(signed)
    with psycopg.connect(ent_dsn) as db:
        rows = [r for (r,) in db.execute('SELECT ent.pm_scope_row(asset) FROM ent.pm_counters ORDER BY asset').fetchall()]
        parts = [dict(zip(('part_no', 'name', 'on_hand', 'reserved', 'available'), r)) for r in db.execute(
            'SELECT part_no, part_no, on_hand, reserved, on_hand - reserved + on_order FROM ent.spare_stock').fetchall()]
    row = next(r for r in rows if r['asset'] == 'HYD-02')
    window = {'id': row['night_window_id'], 'starts_at': row['night_window_at'], 'basis': 'hours_at_next_window'}
    contract = mp.policy(found[0])
    plan = mp.scope(contract, {'asset': 'HYD-02', 'records': rows, 'parts': parts}, 'HYD-02', window, crew_required=required)
    assert plan['staffing']['available'] == crew
    return dict(code='WO_CREATE', window=window, source_id=contract['anchor']['source_id'], policy=contract, **plan)


@pytest.mark.parametrize('required', [4, 3], ids=['문서의 4명', '3명으로 고친 문서'])
def test_정비_인원은_승인한_계획이_문서에서_읽은_수로_검사한다(ent, ent_dsn, required):
    """전에는 업무 DB 에 4명이 적혀 있어, 문서의 「두 대는 4명」을 3명으로 고쳐 적재하면 승인한 뒤 등록에서 거절됐다."""
    sql(ent_dsn, "UPDATE ent.spare_stock SET on_hand = on_hand + 20")
    # 3호기의 다음 정비가 8,000 h 묶음이면 수량을 적지 않은 작동유 때문에 함께 정비할 수 없다(따로 지키는 규칙) — 여기서는 인원만 보게 2,000 h 차례로 둔다
    sql(ent_dsn, "UPDATE ent.pm_counters SET total_h = 9880 WHERE asset = 'HYD-03'")
    plan = json.dumps(_plan(ent_dsn, required, 2), ensure_ascii=False, default=str)
    sql(ent_dsn, "SELECT ent.pm_scope_check(%s::jsonb, 'HYD-02', true)", plan)          # 거절이면 psycopg.Error
    wrong = json.loads(plan)
    wrong['staffing']['shortfall'] = 0
    with pytest.raises(psycopg.Error, match='정비 인원이 바뀌었습니다'):
        sql(ent_dsn, "SELECT ent.pm_scope_check(%s::jsonb, 'HYD-02', true)", json.dumps(wrong, ensure_ascii=False))


# ---------------------------------------------------------------- 초기화
def test_업무_데이터_초기화는_누른_담당자를_적는다(ent, ent_dsn):
    ent.reset_spare_stock('P-PMP-SEAL', '홍길동')
    ent.reset_pm_counters(None, '홍길동')
    assert sql(ent_dsn, "SELECT by_whom, reason FROM ent.stock_movements WHERE kind='RESET' ORDER BY id DESC LIMIT 1") == [('홍길동', '업무 데이터 초기화')]
    assert {r[0] for r in sql(ent_dsn, "SELECT by_whom FROM ent.pm_counter_log WHERE kind='BASE' ORDER BY id DESC LIMIT 3")} == {'홍길동'}
    with pytest.raises(psycopg.Error, match='누가 초기화하는지'):
        ent.reset_spare_stock(None, '')


def test_되돌릴_수_없는_까닭은_합니다_꼴이다(ent_dsn):
    reasons = [r for (r,) in sql(ent_dsn, 'SELECT irreversible_reason FROM ent.skill_contracts WHERE irreversible_reason IS NOT NULL')]
    assert len(reasons) == 4 and all(r.endswith('다') and ('습니다' in r or '합니다' in r) for r in reasons), reasons


# ---------------------------------------------------------------- 이미 쓰던 DB
def test_이미_쓰던_DB의_정비_요청은_할_일과_절차로_나뉘고_정하지_않은_즉시는_일정_미정이_된다(before):
    before.execute("INSERT INTO ent.assets(code, name) VALUES ('HYD-01', '1호기') ON CONFLICT DO NOTHING")
    before.execute("INSERT INTO ent.work_orders(id, asset, task, window_label) VALUES "
                   "('WO-A', 'HYD-01', 'SOP-COOL-14 쿨러 핀 세척 → 정비 요청 SOP-COOL-14', '즉시'), "
                   "('WO-B', 'HYD-01', 'SOP-COOL-11 팬 최대 운전 → 정비 요청 선택한 조치 이후 정비 점검: 팬 최대 운전', '즉시'), "
                   "('WO-C', 'HYD-01', 'SOP-COOL-14 쿨러 핀 세척 → 작업지시 SOP-COOL-14', '야간 정비 시간 12-20 22:00')")
    before.execute("INSERT INTO ent.maintenance_history(asset, wo, task, performed_at) VALUES ('HYD-01', 'WO-A', 'SOP-COOL-14 쿨러 핀 세척 → 정비 요청 SOP-COOL-14', now())")
    apply(before)
    rows = {r[0]: r[1:] for r in before.execute('SELECT id, task, sop, window_label FROM ent.work_orders').fetchall()}
    assert rows == {'WO-A': ('쿨러 핀 세척 (SOP-COOL-14)', 'SOP-COOL-14', '즉시'),
                    'WO-B': ('고장 원인 점검(팬 최대 운전 뒤)', None, '일정 미정 — 정비 담당자가 정함'),
                    'WO-C': ('쿨러 핀 세척 (SOP-COOL-14)', 'SOP-COOL-14', '야간 정비 시간 12-20 22:00')}
    assert one(before, "SELECT task FROM ent.maintenance_history WHERE wo='WO-A'") == ('쿨러 핀 세척 (SOP-COOL-14)',)


def test_이미_쓰던_DB의_잔량과_운전시간은_그_DB의_기준점부터_센다(before):
    seed = (MIGRATIONS.parent / 'seed.sql').read_text(encoding='utf8')
    assert 'insert into ent.production_order_base' in seed and 'insert into ent.production_orders ' not in seed, '새 DB 의 시드는 새 표에 넣는다'
    before.execute("INSERT INTO ent.assets(code, name) VALUES ('HYD-01', '1호기'), ('HYD-02', '2호기'), ('HYD-03', '3호기') ON CONFLICT DO NOTHING")
    before.execute("INSERT INTO ent.production_orders(order_id, asset, item, customer, due_at, remaining_qty, rate_per_h, hour_value) "
                   "VALUES ('MO-0930-0412', 'HYD-01', 'FG', 'C', now() + interval '4 hours', 1500, 300, 50)")          # 기준점이 두 시간 전(납기 6시간)
    before.execute("UPDATE ent.maintenance_window_rules SET first_at = now() + interval '7 hours' WHERE kind='N'")
    apply(before)
    assert one(before, "SELECT remaining_qty, counted_qty FROM ent.production_orders WHERE order_id='MO-0930-0412'") == (900, 1500)
    since, at_next = one(before, "SELECT pm_since_h, hours_at_next_window FROM ent.pm_status WHERE asset='HYD-02'")
    assert float(at_next) - float(since) == pytest.approx(9.0, abs=0.01)
