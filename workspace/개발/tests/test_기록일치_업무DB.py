"""업무 DB 의 여러 자리가 같은 일을 같게 말하는가(마이그레이션 20261226000401) — 정비 이름 · 예약한 설비 · 정비 시간. 실제 Supabase PostgreSQL 이 있어야 돈다(HYD_TEST_DSN).

세 곳이 다르게 말하던 동안 교대 인계안을 쓰는 AI 는 「정비 범위가 서로 다르다」 「예약 3개의 출처를 모르겠다」 「정비 시각이 충돌한다」를 요약에 올렸다(2026-12-26 11회차, 실제 AI 두 번)."""
import json
import re

import psycopg
import pytest

from conftest import MIGRATIONS, SEED
from test_entsim_supabase_backend import decision, ent, ent_dsn, sql  # noqa: F401 — 같은 업무 DB 준비(픽스처)
from test_판단업무_업무DB import _plan

VERSION = '20261226000401'
BASE = '2,000 h 정기 점검 (축 씰 · 리턴 필터 교체, 잔압 해제, 시운전)'
PLANNED = '4,000 h 정기 점검 (SOP-PM-22) — 누적 운전시간 12,000 h 차례, 6번째 정기 정비'
SEAL, FILTER = 'P-PMP-SEAL', 'P-RTN-FLT'


@pytest.fixture
def plant(ent, ent_dsn):
    """처음 상태의 업무 데이터(다른 시험이 남긴 정비 요청 · 예약을 푼다)."""
    ent.reset_pm_counters(None, '시험')
    ent.reset_spare_stock(None, '시험')
    ent.reanchor()
    return ent


def register(dsn, execute):
    """2호기의 이번 정기 정비를 승인한 대로 등록 → 거래."""
    plan = json.loads(json.dumps(_plan(dsn, None, 2, scope='single'), ensure_ascii=False, default=str))
    return execute({'decision': decision(), 'option': 'opt-1', 'skill': 'skill:schedule-maintenance-scoped', 'asset': 'HYD-02', 'by': 'user:me', 'params': {'plan': plan}})


def cancel(ent, tx):
    return ent.execute({'decision': tx['decision'], 'skill': 'skill:cancel-maintenance-scoped', 'asset': 'HYD-02', 'by': 'user:me', 'params': {'ref': tx['ref']}, 'compensates': tx['id']})


def packages(dsn):
    return dict(sql(dsn, 'SELECT asset, package FROM ent.pm_status'))


def held(dsn):
    """부품 → 예약한 설비. 적힌 수를 합치면 늘 그 부품의 예약 수량이다."""
    rows = sql(dsn, 'SELECT part_no, reserved, reserved_for FROM ent.spare_stock')
    for part, reserved, said in rows:
        assert sum(map(int, re.findall(r'(\d+)개', said or ''))) == reserved, (part, reserved, said)
    return {part: said for part, _, said in rows}


# ---------------------------------------------------------------- 1. 정비 이름
def test_정기_정비를_등록하면_정비_상태도_그_정비의_이름과_차례를_말한다(plant, ent_dsn):
    assert set(packages(ent_dsn).values()) == {BASE}, '등록 전에는 설정의 기본 정비 묶음이다'
    tx = register(ent_dsn, plant.execute)
    [(task,)] = sql(ent_dsn, 'SELECT task FROM ent.work_orders WHERE id=%s', tx['ref'])
    now = packages(ent_dsn)
    assert now == {'HYD-01': BASE, 'HYD-02': PLANNED, 'HYD-03': BASE} and PLANNED.startswith(task), '정비 요청의 이름과 같은 이름이다'
    cancel(plant, tx)
    assert set(packages(ent_dsn).values()) == {BASE}


def test_판단이_읽는_한_줄의_정비_묶음은_등록한_뒤에도_설정의_기본_묶음이고_등록한_정비는_따로_싣는다(plant, ent_dsn):
    """package_semantics 가 「등록된 기본 정비 설정(이번 차례에 고른 정비 묶음은 아님)」이라고 말하는 줄이라, 여기서 값이 바뀌면 그 말이 거짓이 된다."""
    register(ent_dsn, plant.execute)
    row = plant.read('pm_status', asset='HYD-02')['facts']
    assert (row['package'], row['configured_base_package'], row['package_semantics']) == (BASE, BASE, 'base_interval_configuration')
    assert row['selected_service']['package_name'] == '4,000 h 정기 점검' and row['existing_pm_order']['id'] == row['pm_planned_wo']


# ---------------------------------------------------------------- 2. 예약한 설비
def test_예약한_설비는_어느_설비가_몇_개_잡았는지_말하고_등록과_취소와_초기화를_따라간다(plant, ent_dsn):
    """취소는 재고를 먼저 고치고 예약을 나중에 푼다 — 재고를 고치는 자리에서 적으면 취소한 정비의 설비가 남는다."""
    start = held(ent_dsn)
    assert start == {SEAL: 'HYD-03 2개', FILTER: None, 'P-FAN-BRG': None, 'P-CLR-CORE': None}, '예약이 없는 부품에는 설비도 없다'
    tx = register(ent_dsn, plant.execute)
    booked = start | {SEAL: 'HYD-02 1개 · HYD-03 2개', FILTER: 'HYD-02 1개'}
    assert held(ent_dsn) == booked
    cancel(plant, tx)
    assert held(ent_dsn) == start, '함께 등록한 요청 취소'
    register(ent_dsn, plant.execute)
    plant.reset_spare_stock(None, '시험')
    assert held(ent_dsn) == booked, '재고 초기화는 진행 중인 정비의 예약을 남긴다'
    plant.reset_pm_counters('HYD-02', '시험')
    assert held(ent_dsn) == start, '정기 정비 초기화'
    assert plant.read('spare_stock', part=SEAL)['facts']['reserved_for'] == 'HYD-03 2개', '업무 시스템의 읽기도 같은 값이다'


def test_같은_설비가_전부터_잡은_것과_정비_요청으로_잡은_것은_한_수로_합친다(plant, ent_dsn):
    sql(ent_dsn, "UPDATE ent.spare_stock SET base_reserved_for='HYD-02' WHERE part_no=%s", SEAL)
    try:
        register(ent_dsn, plant.execute)
        assert held(ent_dsn)[SEAL] == 'HYD-02 3개'
    finally:
        sql(ent_dsn, "UPDATE ent.spare_stock SET base_reserved_for='HYD-03' WHERE part_no=%s", SEAL)


# ---------------------------------------------------------------- 3. 정비 시간
NIGHT = 'SELECT night_window_id, night_window_at, hours_at_next_window, round(night_window_in_h::numeric, 1) FROM ent.pm_status WHERE asset=%s'


def earlier(dsn, minutes):
    """그만큼 앞서 기준을 잡은 업무 데이터(그 뒤 그만큼 흘렀다)."""
    sql(dsn, 'UPDATE ent.pm_counters SET read_at = read_at - make_interval(mins => %s)', minutes)
    sql(dsn, 'UPDATE ent.maintenance_window_rules SET first_at = first_at - make_interval(mins => %s)', minutes)


def test_다른_설비를_되돌려도_등록해_둔_정비의_시간은_옮겨지지_않는다(plant, ent_dsn):
    """2호기 정비를 23:06 으로 등록하고 44분 뒤 3호기를 되돌리면, 2호기의 다음 야간 정비가 23:50 이 됐다."""
    earlier(ent_dsn, 44)
    tx = register(ent_dsn, plant.execute)
    [booked] = sql(ent_dsn, 'SELECT window_id, window_starts_at FROM ent.work_orders WHERE id=%s', tx['ref'])
    [before] = sql(ent_dsn, NIGHT, 'HYD-02')
    plant.reanchor()
    [after] = sql(ent_dsn, NIGHT, 'HYD-02')
    assert after[:3] == before[:3] and after[:2] == booked and float(after[2]) == 1959.0
    [other] = sql(ent_dsn, NIGHT, 'HYD-03')
    assert float(other[3]) == 9.0, '정비를 등록하지 않은 설비는 전처럼 지금부터 아홉 시간 뒤다'
    # 그 설비를 되돌리면 정비 요청이 먼저 취소돼 전처럼 옮겨진다
    plant.reset_pm_counters('HYD-02', '시험')
    plant.reanchor()
    [again] = sql(ent_dsn, NIGHT, 'HYD-02')
    assert float(again[3]) == 9.0 and again[0] != booked[0]


@pytest.mark.parametrize('release', ['취소', '초기화'])
def test_정비_요청이_풀린_설비는_기준을_다시_옮기지_않아도_나머지_설비와_같은_정비_시간으로_돌아간다(plant, ent_dsn, release):
    """두 대를 함께 정비하려면 두 설비의 정비 시간이 같아야 한다. 다른 처리 건이 진행 중이면 기준을 옮기지 않아, 붙잡아 둔 채 풀리면 2호기 혼자 44분 앞서 남는다."""
    earlier(ent_dsn, 44)
    tx = register(ent_dsn, plant.execute)
    plant.reanchor()
    assert sql(ent_dsn, NIGHT, 'HYD-02')[0][1] != sql(ent_dsn, NIGHT, 'HYD-03')[0][1]
    cancel(plant, tx) if release == '취소' else plant.reset_pm_counters('HYD-02', '시험')
    [two], [three] = sql(ent_dsn, NIGHT, 'HYD-02'), sql(ent_dsn, NIGHT, 'HYD-03')
    assert two[1] == three[1] and float(two[2]) == pytest.approx(1959.0, abs=0.05)


def test_함께_등록한_두_대는_둘_다_등록한_정비_시간을_지키고_한_대도_갈라지지_않는다(plant, ent_dsn):
    # 3호기의 다음 정비가 8,000 h 묶음이면 수량을 적지 않은 작동유 때문에 함께 정비할 수 없다 — 2,000 h 차례로 둔다(test_판단업무_업무DB 와 같은 준비)
    sql(ent_dsn, "UPDATE ent.pm_counters SET total_h = 9880 WHERE asset = 'HYD-03'")
    sql(ent_dsn, "UPDATE ent.spare_stock SET on_hand = on_hand + 20")
    try:
        earlier(ent_dsn, 44)
        plan = json.loads(json.dumps(_plan(ent_dsn, 4, 2), ensure_ascii=False, default=str))
        tx = plant.execute({'decision': decision(), 'option': 'opt-1', 'skill': 'skill:schedule-maintenance-scoped', 'asset': 'HYD-02', 'by': 'user:me', 'params': {'plan': plan}})
        booked = dict(sql(ent_dsn, "SELECT asset, window_id FROM ent.work_orders WHERE status='접수됨' AND scope_group IS NOT NULL"))
        assert set(booked) == {'HYD-02', 'HYD-03'} and held(ent_dsn)[SEAL] == 'HYD-02 1개 · HYD-03 3개'
        plant.reanchor()
        assert {a: sql(ent_dsn, NIGHT, a)[0][0] for a in booked} == booked
        assert packages(ent_dsn)['HYD-03'].startswith('2,000 h 정기 점검 (SOP-PM-21) — 누적 운전시간 ')
        cancel(plant, tx)
        assert len({sql(ent_dsn, NIGHT, a)[0][1] for a in ('HYD-01', 'HYD-02', 'HYD-03')}) == 1 and held(ent_dsn)[SEAL] == 'HYD-03 2개'
    finally:
        sql(ent_dsn, "UPDATE ent.spare_stock SET on_hand = on_hand - 20")
        sql(ent_dsn, "UPDATE ent.pm_counters SET total_h = base_total_h WHERE asset = 'HYD-03'")


def test_정비_시간이_이미_지난_등록은_붙잡지_않는다(plant, ent_dsn):
    """며칠 뒤 다시 켠 PC: 지난 정비 시간에 묶어 두면 다음 정비 시간이 업무 시각의 기준과 따로 흐른다."""
    tx = register(ent_dsn, plant.execute)
    sql(ent_dsn, "UPDATE ent.work_orders SET window_starts_at = now() - interval '1 minute' WHERE id=%s", tx['ref'])
    earlier(ent_dsn, 44)
    plant.reanchor()
    [row] = sql(ent_dsn, NIGHT, 'HYD-02')
    assert float(row[3]) == 9.0


# ---------------------------------------------------------------- 4. 이미 쓰던 DB
def migration():
    return next(MIGRATIONS.glob(VERSION + '_*.sql')).read_text(encoding='utf8')


@pytest.fixture
def used(scratch_db):
    """새 마이그레이션 앞까지 넣은 이미 쓰던 DB — 2호기 정비를 등록했고, 44분 뒤 다른 설비를 되돌려 정비 일정이 어긋나 있다 → 연결."""
    with psycopg.connect(scratch_db, autocommit=True) as conn:
        for path in sorted(MIGRATIONS.glob('*.sql')):
            if path.name < VERSION:
                conn.execute(path.read_text(encoding='utf8'))
        conn.execute(SEED.read_text(encoding='utf8'))
        earlier(scratch_db, 44)
        register(scratch_db, lambda body: conn.execute('SELECT ent.exec_skill(%s::jsonb)', (json.dumps(body, ensure_ascii=False),)).fetchone()[0])
        conn.execute('SELECT ent.reanchor_scenario_times()')
        yield conn


def test_이미_쓰던_DB는_등록한_정비와_재고_수량을_그대로_두고_서로_다르게_말하던_곳만_맞춘다(used, scratch_db):
    order = "SELECT to_jsonb(w) FROM ent.work_orders w WHERE asset='HYD-02'"
    stock = 'SELECT part_no, on_hand, reserved, on_order, updated_at FROM ent.spare_stock ORDER BY part_no'
    [(kept,)], counts = used.execute(order).fetchall(), used.execute(stock).fetchall()
    [off] = sql(scratch_db, NIGHT, 'HYD-02')
    assert off[0] != kept['window_id'] and packages(scratch_db)['HYD-02'] == BASE, '전에는 어긋나 있었다'
    assert dict(sql(scratch_db, 'SELECT part_no, reserved_for FROM ent.spare_stock'))[SEAL] == 'HYD-03', '예약은 3개인데 설비는 하나였다'
    for _ in range(2):                                                     # 다시 적용해도 같다
        used.execute(migration())
        [now] = sql(scratch_db, NIGHT, 'HYD-02')
        assert now[0] == kept['window_id'] and float(now[2]) == 1959.0
        assert packages(scratch_db)['HYD-02'] == PLANNED
        assert held(scratch_db) == {SEAL: 'HYD-02 1개 · HYD-03 2개', FILTER: 'HYD-02 1개', 'P-FAN-BRG': None, 'P-CLR-CORE': None}
        assert (used.execute(order).fetchall(), used.execute(stock).fetchall()) == ([(kept,)], counts)
        [other] = sql(scratch_db, NIGHT, 'HYD-03')
        assert float(other[3]) == 9.0, '정비를 등록하지 않은 설비의 일정은 그대로다'


def test_서로_달라_보이는_열의_설명은_맞는_값이_어디_있는지_말하고_표_머리글이_될_이름은_짧다(ent_dsn):
    """AI 는 두 기록이 달라 보일 때 이 설명을 먼저 읽는다. 같은 설명이 「지식 › 데이터 원천」의 표 머리글에도 쓰인다 — 줄표 앞의 이름만(fabric.js)."""
    from conftest import ent_reader
    from enterprise_mcp.catalog import CATALOG_SQL
    with psycopg.connect(ent_reader(ent_dsn)) as db:
        relations = db.execute(CATALOG_SQL).fetchone()[0]['relations']
        assert db.execute("SELECT package FROM ent.pm_status WHERE asset='HYD-01'").fetchone() == (BASE,), '읽기 계정도 새 뷰를 읽는다'
    said = {f"{r['name']}.{c['name']}": c['comment'] or '' for r in relations for c in r['columns']}
    points = {'pm_settings.package': 'ent.pm_status.package', 'pm_counters.cycle': 'ent.pm_status.package', 'spare_stock.reserved': 'reserved_for', 'spare_stock.reserved_for': 'ent.pm_part_reservations',
              'work_orders.option_id': 'sop', 'suppliers.part_no': 'ent.part_quotes'}
    assert {k: v for k, v in points.items() if v not in said[k]} == {}
    assert {k: v for k, v in said.items() if k in points and len(v.split(' — ')[0]) > 20} == {}
