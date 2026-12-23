"""성과 지표(procsvc/kpi.py) — 부품 구매비 · 부품 단가 · 부품 품질 · 보전비를 실제 업무 DB(마이그레이션 + 시드가 들어간 테스트 DB)에서 계산한다.

발주 행은 업무 DB 의 실제 ERP 실행 함수(ent.exec_skill, skill:procure-part)로 만든다 — 학생 흐름 C 의 승인 뒤 발주와 같은 길이고,
그 함수가 견적(ent.quote_rows) · AVL 을 다시 확인해 수량 · 단가 · 금액을 행에 남긴다. 작업지시도 같은 함수(skill:schedule-maintenance)로 만든다.
정답은 규칙에서 낸다: 부품 구매비 = Σ 수량 × 그 공급사 견적 단가, 단가 = 발주 건별 견적 단가 평균, 품질 = 발주 공급사 품질 점수 평균,
보전비 = Σ 작업지시 SOP 의 표준 작업비(세척 SOP 는 그 설비 정비 기준표의 세척 비용). 견적 · 기준 값은 테스트가 업무 DB 표에서 직접 읽는다.

각 테스트는 자기 행만 세도록 DB 시계로 잰 기간(행을 넣기 직전 ~ 직후)으로 지표 함수를 부른다(같은 DB 를 다른 테스트와 나눠 써도 같은 결과).
"""
import json
import uuid
from contextlib import contextmanager
from datetime import timedelta

import psycopg
import pytest
from psycopg.rows import dict_row

from procsvc import kpi


@pytest.fixture
def db(pg_dsn):
    with psycopg.connect(pg_dsn, autocommit=True, row_factory=dict_row) as conn:
        yield conn


def _now(db):
    return db.execute('SELECT clock_timestamp() AS t').fetchone()['t']


@contextmanager
def _window(db):
    """with 블록 안에서 넣은 행만 담는 기간 — 끝나면 box['w'] 에 kpi.Window."""
    box = {}
    t0 = _now(db)
    yield box
    box['w'] = kpi.Window('custom', 'test', t0, _now(db) + timedelta(milliseconds=1))


def _calc(pg_dsn, fn, w):
    src = kpi.PgSources(pg_dsn, pg_dsn, driver_factory=None)
    try:
        return fn(kpi.Fetch(src), w, {})
    finally:
        src.close()


def _exec(db, skill, asset, params):
    body = {'decision': 'test-' + uuid.uuid4().hex, 'option': 'test-option', 'skill': skill, 'asset': asset, 'by': 'kpi-test', 'params': params}
    return db.execute('SELECT ent.exec_skill(%s::jsonb) AS r', [json.dumps(body)]).fetchone()['r']


def _order(db, supplier, part_no, qty, asset='HYD-03'):
    return _exec(db, 'skill:procure-part', asset, {'supplier': supplier, 'part_no': part_no, 'qty': qty})


def _quote(db, part_no, supplier):
    """그 공급사의 그 부품 견적 단가(만원) — ERP 가 발주 때 쓰는 같은 견적 함수."""
    return float(db.execute('SELECT price FROM ent.quote_rows(%s) WHERE supplier_id = %s', [part_no, supplier]).fetchone()['price'])


def _quality(db, supplier):
    return float(db.execute('SELECT quality_score FROM ent.suppliers WHERE id = %s', [supplier]).fetchone()['quality_score'])


# ------------------------------------------------------------------ 부품 구매비 · 단가 · 품질 (발주 행)
ORDERS = {
    '발주 0건': [],
    '씰 키트 1개': [('sup:b', 'P-PMP-SEAL', 1)],
    '씰 키트 7개(수업 흐름 C 의 보충량)': [('sup:b', 'P-PMP-SEAL', 7)],
    '쿨러 코어 2개(견적이 공급사 표에만 있는 부품)': [('sup:a', 'P-CLR-CORE', 2)],
    '씰 키트 3개 + 쿨러 코어 1개(공급사 둘)': [('sup:a', 'P-PMP-SEAL', 3), ('sup:b', 'P-CLR-CORE', 1)],
}


@pytest.mark.parametrize('orders', ORDERS.values(), ids=ORDERS.keys())
def test_부품_구매비는_발주마다_수량_곱하기_견적단가를_더한_값이다(db, pg_dsn, orders):
    with _window(db) as box:
        for supplier, part_no, qty in orders:
            _order(db, supplier, part_no, qty)
    expected = round(sum(qty * _quote(db, part_no, supplier) for supplier, part_no, qty in orders), 2)
    calc = _calc(pg_dsn, kpi.calc_part_cost, box['w'])
    assert calc.status is None, calc.reason
    assert calc.value == expected
    assert [d['금액 (만 원)'] for d in calc.detail] == [qty * _quote(db, p, s) for s, p, qty in orders]


@pytest.mark.parametrize('orders', [v for v in ORDERS.values() if v], ids=[k for k, v in ORDERS.items() if v])
def test_부품_단가는_발주_건별_견적단가의_평균이다(db, pg_dsn, orders):
    with _window(db) as box:
        for supplier, part_no, qty in orders:
            _order(db, supplier, part_no, qty)
    prices = [_quote(db, part_no, supplier) for supplier, part_no, _ in orders]
    calc = _calc(pg_dsn, kpi.calc_part_price, box['w'])
    assert calc.status is None, calc.reason
    assert calc.value == round(sum(prices) / len(prices), 3)


@pytest.mark.parametrize('orders', [v for v in ORDERS.values() if v], ids=[k for k, v in ORDERS.items() if v])
def test_부품_품질은_발주한_공급사_품질점수의_평균이다(db, pg_dsn, orders):
    with _window(db) as box:
        for supplier, part_no, qty in orders:
            _order(db, supplier, part_no, qty)
    scores = [_quality(db, supplier) for supplier, _, _ in orders]
    calc = _calc(pg_dsn, kpi.calc_part_quality, box['w'])
    assert calc.status is None, calc.reason
    assert calc.value == round(sum(scores) / len(scores), 3)


@pytest.mark.parametrize('fn', [kpi.calc_part_price, kpi.calc_part_quality], ids=['부품 단가', '부품 품질'])
def test_발주가_없으면_단가와_품질은_기록_없음이다(db, pg_dsn, fn):
    with _window(db) as box:
        pass
    calc = _calc(pg_dsn, fn, box['w'])
    assert (calc.value, calc.status, calc.reason) == (None, 'no_data', '기간 안 발주가 없습니다')


def test_수량_금액_없이_들어온_구매요청은_금액을_지어내지_않고_부분_실적이다(db, pg_dsn):
    """G5b-23: 「옛 길」이 아니다 — 승인 전달(approval_hooks.deliver)이 카드의 PR_CREATE 를 부품 번호 · 수량 없이 내는 꼴이 지금도 있다
    (decisions.approve 의 실행 항목에 수량이 없고, 발주 task 가 없는 흐름의 구매 카드가 이 길로 간다)."""
    with _window(db) as box:
        _order(db, 'sup:b', 'P-PMP-SEAL', 2)
        _exec(db, 'skill:procure-part', 'HYD-01', {'supplier': 'sup:a', 'part': '쿨러 코어'})   # 카드 승인 전달과 같은 인자(공급사 · 부품 이름)
    calc = _calc(pg_dsn, kpi.calc_part_cost, box['w'])
    assert calc.status == 'partial'
    assert calc.value == 2 * _quote(db, 'P-PMP-SEAL', 'sup:b')
    assert calc.reason.startswith('발주 2건 중 1건은 수량 · 금액 없이 기록된 구매 요청이라 금액을 셀 수 없습니다: 쿨러 코어(')
    assert 'ent.' not in calc.reason          # 학생에게 표 이름을 보이지 않는다


def test_비승인_공급사_발주는_업무_DB가_거절해_지표에_들어가지_않는다(db, pg_dsn):
    with _window(db) as box:
        with pytest.raises(psycopg.Error, match='승인 공급사 목록\(AVL\)에 없어 발주하지 않습니다'):
            _order(db, 'sup:c', 'P-PMP-SEAL', 1)
    assert _calc(pg_dsn, kpi.calc_part_cost, box['w']).value == 0


# ------------------------------------------------------------------ 보전비 (작업지시 → SOP → 정비 표준 작업비, 조건별 손익과 같은 원천)
def _work_order(db, asset, sop, name):
    """process 가 남기는 정비 요청(할 일 '<이름> (<SOP>)' + 절차 칸 sop — main._work_task)을 만든다."""
    return _exec(db, 'skill:schedule-maintenance', asset, {'task': f'{name} ({sop})', 'sop': sop, 'window': '즉시'})


def _clean_cost(db, asset):
    return float(db.execute('SELECT clean_cost FROM ent.maintenance_profiles WHERE asset = %s', [asset]).fetchone()['clean_cost'])


def _labor(db, sop):
    return float(db.execute('SELECT labor_cost FROM ent.task_standards WHERE sop = %s', [sop]).fetchone()['labor_cost'])


def test_세척_작업지시의_보전비는_그_설비_정비_기준표의_세척_비용이다(db, pg_dsn):
    with _window(db) as box:
        _work_order(db, 'HYD-01', 'SOP-COOL-14', '쿨러 핀 세척')
    calc = _calc(pg_dsn, kpi.calc_maint_cost, box['w'])
    assert (calc.status, calc.value) == (None, _clean_cost(db, 'HYD-01'))


def test_표준_작업표의_작업비로_세고_원문에_작업비가_없는_팬_점검은_지어내지_않고_부분_실적이다(db, pg_dsn):
    """070 이 SOP-FAN-11 · 12 작업비를 지웠다(강사 서명 원문에 없는 값) — 그 작업지시는 셀 수 없음으로 남고 다른 오더는 작업비로 센다."""
    with _window(db) as box:
        _work_order(db, 'HYD-02', 'SOP-COOL-15', '캐비닛 환기 보강')
        _work_order(db, 'HYD-03', 'SOP-FAN-11', '쿨러 팬 점검 절차')
    calc = _calc(pg_dsn, kpi.calc_maint_cost, box['w'])
    assert calc.status == 'partial' and calc.reason.endswith(': 쿨러 팬 점검 절차 (SOP-FAN-11)'), calc.reason
    assert calc.value == _labor(db, 'SOP-COOL-15') and calc.per_asset == {'HYD-02': _labor(db, 'SOP-COOL-15')}


def test_표준_작업표에_없는_SOP는_비용을_지어내지_않고_그_SOP를_사유에_적는다(db, pg_dsn):
    with _window(db) as box:
        _work_order(db, 'HYD-01', 'SOP-COOL-14', '쿨러 핀 세척')
        _work_order(db, 'HYD-01', 'SOP-COOL-11', '팬 최대 운전')   # 매뉴얼에서 온 조치 — 표준 작업표에 작업비가 없다
    calc = _calc(pg_dsn, kpi.calc_maint_cost, box['w'])
    assert calc.status == 'partial'
    assert calc.value == _clean_cost(db, 'HYD-01')
    assert calc.reason.startswith('정비 요청 2건 중 1건은 작업비를 셀 수 없습니다') and calc.reason.endswith(': 팬 최대 운전 (SOP-COOL-11)'), calc.reason


def test_정기_정비_범위_오더는_실제_정비_패키지의_SOP로_찾는다(db, pg_dsn):
    """정기 정비 요청의 절차 칸(sop)은 승인한 시행 방식(SOP-PM-11)이 아니라 이번 차례 정비 패키지의 SOP 다(업무 DB exec_skill 이 적는다).
    패키지는 흐름 B 가 실제로 싣는 것(강사 서명 정책의 2,000 h 정기 점검 SOP-PM-21 — maintenance_policy.service)이다. 그 작업비는 표준 작업표에
    없어(069 §9: 정기 정비 패키지는 그 표에 두지 않는다) 흐름 B 의 보전비는 지어내지 않고 「셀 수 없음」으로 남는다."""
    wo = 'WO-TEST-' + uuid.uuid4().hex[:12].upper()
    with _window(db) as box:
        db.execute("""INSERT INTO ent.work_orders (id, asset, task, window_label, decision_id, option_id, requested_by, package, sop)
                      VALUES (%s, 'HYD-02', '2,000 h 정기 점검 (SOP-PM-21)', '즉시', 'test', 'test', 'kpi-test', %s::jsonb, 'SOP-PM-21')""",
                   [wo, json.dumps({'package_sop': 'SOP-PM-21', 'package_name': '2,000 h 정기 점검'})])
    calc = _calc(pg_dsn, kpi.calc_maint_cost, box['w'])
    assert calc.detail[0]['절차(SOP)'] == 'SOP-PM-21'                       # 할 일 글이 아니라 절차 칸으로 찾았다
    assert (calc.status, calc.value) == ('partial', 0) and calc.reason.endswith(': 2,000 h 정기 점검 (SOP-PM-21)'), calc.reason    # 그 패키지 작업비는 표준 작업표에 없다(069 §9)


def test_작업지시가_없으면_보전비는_0이다(db, pg_dsn):
    with _window(db) as box:
        pass
    calc = _calc(pg_dsn, kpi.calc_maint_cost, box['w'])
    assert (calc.status, calc.value, calc.note) == (None, 0, '기간 합계 · 정비 요청 0건')


# ------------------------------------------------------------------ 판정 · 합성 · 사유 문장
def _evaluate(pg_dsn, measure, others=()):
    src = kpi.PgSources(pg_dsn, pg_dsn, driver_factory=None)
    try:
        measures = {m['id']: m for m in (measure, *others)}
        w = kpi.window(start='2001-01-01T00:00:00Z', end='2001-01-02T00:00:00Z')      # 다른 테스트의 행이 없는 기간(실적 0)
        return kpi.evaluate(measure, kpi.Fetch(src), w, {'measures': measures, 'tenant': 'hyd', 'time_scale': 20.0, 'window': w}, {})
    finally:
        src.close()


@pytest.mark.parametrize('mid', ['msr:maint-cost', 'msr:part-cost'], ids=['보전비', '부품 구매비'])
def test_기간_합계_실적은_월_목표와_비교하지_않고_까닭을_적는다(pg_dsn, mid):
    """W2-24: 전에는 1시간 · 30일 합계를 같은 월 목표와 비교해 기간을 바꾸면 판정이 뒤집혔다."""
    out = _evaluate(pg_dsn, {'id': mid, 'name': '비용', 'unit': '만원/월', 'target': 100.0, 'direction': 'DOWN'})
    assert out['status'] == 'incomparable' and out['met'] is None and out['rate'] is None
    assert out['reason'] == '실적의 단위는 만원 (기간 합계), 목표의 단위는 만원/월입니다. 단위가 달라 달성 여부를 판정하지 않습니다'


def test_같은_단위의_목표면_달성과_미달을_판정한다(pg_dsn):
    out = _evaluate(pg_dsn, {'id': 'msr:part-cost', 'name': '부품 구매비', 'unit': '만원 (기간 합계)', 'target': 10 ** 9, 'direction': 'DOWN'})
    assert out['status'] == 'met' and out['met'] is True


def test_단위가_다른_구성_지표는_합성_지표에서_더하지_않는다(pg_dsn):
    """P4-18: 전에는 기간 합계(보전비)와 다른 단위의 값을 더해 합성 지표로 냈다."""
    maint = {'id': 'msr:maint-cost', 'name': '보전비', 'unit': '만원/월'}
    stock = {'id': 'msr:inventory', 'name': '완제품 재고', 'unit': '개'}
    total = {'id': 'msr:test-total', 'name': '시험 합계', 'unit': '만원/월', 'formula': 'msr:maint-cost + msr:inventory'}
    out = _evaluate(pg_dsn, total, (maint, stock))
    assert out['status'] == 'unavailable' and out['value'] is None
    assert out['reason'] == '구성 지표의 단위가 달라 더할 수 없습니다: 보전비 = 만원 (기간 합계) / 완제품 재고 = 개'
    assert [d['지표'] for d in out['detail']] == ['보전비', '완제품 재고'], '계산 근거 표는 한국어 열 이름'


def test_같은_단위의_구성_지표는_합성_지표로_더하고_그_단위를_쓴다(pg_dsn):
    maint = {'id': 'msr:maint-cost', 'name': '보전비', 'unit': '만원/월'}
    parts = {'id': 'msr:part-cost', 'name': '부품 구매비', 'unit': '만원/월'}
    total = {'id': 'msr:test-total', 'name': '시험 합계', 'unit': '만원 (기간 합계)', 'formula': 'msr:maint-cost + msr:part-cost'}
    out = _evaluate(pg_dsn, total, (maint, parts))
    assert out['displayUnit'] == '만원 (기간 합계)' and out['value'] == round(sum(d['실적'] for d in out['detail']), 2)


@pytest.mark.parametrize('mid', sorted(m for m, d in kpi.DEFINITIONS.items() if 'reason' in d))
def test_계산_불가_사유는_업무_말로_적고_표_열_이름을_쓰지_않는다(mid):
    """W2-04: 전에는 사유를 표 · 열 이름으로 쓰고 화면이 단어를 갈아 끼워 「유온 유온 은」 같은 문장이 나왔다."""
    import re
    reason = kpi.DEFINITIONS[mid]['reason']
    assert not re.search(r'\b[a-z]+_[a-z_0-9]+\b|ent\.|\b(?:TS1|EPS1|LoadSP)\b', reason), reason


# ---------------------------------------------------------------- API: 없는 지표와 코드 결함을 같은 말로 답하지 않는다
@pytest.fixture
def kpi_api(pg_dsn, seeded_graph):
    """실제 등록 함수(kpi.register)를 실제 지식 그래프 · 업무 DB 에 붙인 API. 처리되지 않은 예외는 서버가 답하는 것과 같이 500 으로 받는다."""
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from hydcommon import graphdb
    app = FastAPI()
    kpi.register(app, ts_dsn=pg_dsn, biz_dsn=pg_dsn, driver_factory=graphdb.connect, time_scale=20.0, tenant='hyd')
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client


def test_지식에_없는_성과_지표를_찾으면_그_지표가_없다고_답한다(kpi_api):
    r = kpi_api.get('/api/kpi/trace', params={'measure': 'msr:no-such-measure'})
    assert r.status_code == 404 and r.json()['detail'] == '성과 지표 msr:no-such-measure 를 지식 그래프에서 찾을 수 없습니다'


def test_코드가_낸_KeyError는_없는_성과_지표_404로_보이지_않는다(kpi_api, monkeypatch):
    """전수 대조 12-12: 성과 지표 API 가 KeyError 를 모두 404 「성과 지표 '<열쇠>' 를 … 찾을 수 없습니다」로 바꿔, 코드가 사전에서 없는 칸을 읽은
    고장도 학생에게 「없는 지표」로 보였다. 404 는 찾는 지표가 지식에 없을 때(MeasureNotFound)만이다."""
    def broken(sources):
        return {}['rows']                                  # 코드 결함 대역: 없는 열쇠 읽기
    monkeypatch.setattr(kpi, 'definitions', broken)
    assert kpi_api.get('/api/kpi/definitions').status_code == 500


@pytest.mark.parametrize('extra', [0, 1], ids=['한도까지', '한도를 하나 넘음'])
def test_기간의_처리_건이_읽는_한도를_넘으면_잘라_세지_않고_까닭을_말한다(extra):
    """전수검사 12-13: 처리 건을 2,000건에서 조용히 잘라 판단 선례 축적 지표가 실제보다 작게 나왔고 잘렸다는 표시가 없었다."""
    from datetime import datetime
    count, asked = kpi.INSTANCE_LIMIT + extra, {}

    def fetch(kind, name, query, params=None):
        if name != 'instances':
            return []
        asked.update(params)
        return [{'proc_inst_id': f'p{n}', 'proc_def_id': 'c3_cooling', 'status': 'COMPLETED', 'start_date': datetime(2026, 11, 1), 'end_date': None,
                 'end_event': None, 'variables_data': [{'key': 'asset', 'value': 'HYD-01'}, {'key': 'chosen_skill', 'value': 'skill:x'}]}
                for n in range(min(count, params['limit']))]
    w = kpi.window('24h')
    if extra:
        with pytest.raises(kpi.SourceError, match='넘어 모두 읽지 못했습니다'):
            kpi.calc_precedent(fetch, w, {'tenant': 'hyd'})
    else:
        assert kpi.calc_precedent(fetch, w, {'tenant': 'hyd'}).value == kpi.INSTANCE_LIMIT
    assert asked['limit'] == kpi.INSTANCE_LIMIT + 1


def test_처리_건_읽기는_한도를_인자로_받는_질의로_실제_DB에서_돈다(pg_dsn):
    """한도를 질의 인자로 넘기게 바꾼 질의(LIMIT %(limit)s)가 실제 업무 DB 에서 도는지 — 가짜 조회만으로는 질의문이 틀려도 통과한다."""
    src = kpi.PgSources(pg_dsn, pg_dsn, driver_factory=None)
    try:
        found = kpi.instances(kpi.Fetch(src), kpi.window('24h'), 'hyd-no-such-tenant')
    finally:
        src.close()
    assert found == []


def test_인터록_여유의_최고값_글은_센서_태그가_아니라_관측_변수_이름으로_적는다():
    """2026-12-11 전수 점검: 성과 지표 「미달 원인」이 「HYD-01 최고 TS1 62.5 ℃」로 센서 태그를 보였다 — 같은 판의 다른 글(「유온 한계 …」 ·
    「기간 안 유온 센서의 …」)과 처리 건 화면은 그래프의 이름(유온)을 쓴다. 계산은 실제 함수(calc_safety_margin), 원천만 고정 값이다."""
    from datetime import datetime, timezone
    at = datetime(2026, 12, 11, 7, 50, tzinfo=timezone.utc)

    def fetch(kind, name, query, params):
        if kind == 'graph':
            return [{'id': 'sv:oil-temp', 'name': '유온', 'limit': 65, 'unit': '℃', 'tag': 'TS1'}]
        return [{'asset': 'HYD-01', 'peak': 62.47, 'at': at, 'n': 60}]

    window = kpi.Window('24h', '최근 24시간', at - timedelta(hours=24), at + timedelta(minutes=5))
    got = kpi.calc_safety_margin(fetch, window, {'measure': {'id': 'msr:interlock-margin'}})
    assert [e['label'] for e in got.events] == ['HYD-01 최고 유온 62.5 ℃ (2026-12-11T07:50:00+00:00)']      # 시각은 화면이 한국 시각 「12. 11. 16:50」으로 읽는다(ui.js timeText)
    assert [list(d) for d in got.detail] == [['설비', '최고 유온', '한계', '여유']]


# ---------------------------------------------------------------- 미달 원인 찾기: 무엇을 원인과 나간 조치로 세는가
class Site:
    """원천 대역: 인터록 여유(유온 65 ℃까지의 여유, 목표 10 ℃)와 전력 사용량. 계산 · 역추적은 실제 코드(kpi.trace)이고 표의 행만 이 시험이 준다."""

    MEASURES = [dict(id='msr:safety-margin', name='인터록 여유', unit='℃', direction='UP', target=10), dict(id='msr:energy-use', name='전력 사용량', unit='kWh/일', direction='DOWN', target=100)]
    COOLER, WASH = {'kind': 'command', 'code': 'FAN_SET'}, {'kind': 'transaction', 'code': 'WO_CREATE'}

    def __init__(self, peaks=None):
        self.peaks, self.cases, self.approved, self.acted = peaks or {'HYD-01': 64.0, 'HYD-02': 48.0}, [], [], []

    def case(self, pid, asset, pattern, start, end, **values):
        """처리 건 하나. start · end 는 12시부터 잰 분."""
        keys = dict(asset=asset, pattern=pattern, alert_id='ALT-' + pid, **values)
        self.cases.append(dict(proc_inst_id=pid, proc_def_id='c3', status='COMPLETED', start_date=self.at(start), end_date=self.at(end), end_event='E_end',
                               variables_data=[{'key': k, 'value': v} for k, v in keys.items()]))

    def approve(self, pid, minute, decision, name, *actions, skill='skill:x'):
        self.approved.append(dict(proc_inst_id=pid, decision_id=decision, skill=skill, name=name, actions=list(actions), at=self.at(minute)))

    def act(self, pid, minute, tool, command=None):
        self.acted.append(dict(proc_inst_id=pid, tool=tool, at=self.at(minute), command=command))

    @staticmethod
    def at(minute):
        from datetime import datetime
        return datetime(2026, 12, 22, 12) + timedelta(minutes=minute)

    def ts(self, name, sql, params):
        if name.startswith('tag_avg'):
            return [{'asset': a, 'mean': 4.0, 'n': 60} for a in self.peaks]
        return [{'asset': a, 'peak': v, 'at': self.at(30), 'n': 60} for a, v in self.peaks.items()]      # 최고 유온은 12:30

    def biz(self, name, sql, params):
        return {'instances': self.cases, 'approved': self.approved, 'acted': self.acted}[name]

    def graph(self, name, cypher, params):
        state = lambda i, n: {'id': i, 'name': n, 'kind': 'state'}      # noqa: E731
        if name == 'measures':
            return [dict(m, formula=None, objective='obj:x', objectiveName='무재해 운전') for m in self.MEASURES]
        if name == 'limit':
            return [{'id': 'sv:ts1', 'name': '유온', 'limit': 65, 'unit': '℃', 'tag': 'TS1'}]
        if name.startswith('paths:'):
            end = dict(id=params['id'], name='인터록 여유' if params['id'] == 'msr:safety-margin' else '전력 사용량', kind='measure')
            chain = [state('sv:fouling', '쿨러 핀 오염도'), state('sv:ce', '냉각 효율'), state('sv:ts1', '유온'), end]
            return [{'nodes': chain[k:], 'rels': [{'sign': -1}] * (len(chain) - 1 - k)} for k in (2, 1, 0)]
        return {'patterns': [{'id': 'pattern:c', 'code': 'COOLER_DEGRADATION', 'name': '쿨러 성능 저하', 'via': ['sv:ce', 'sv:ts1']}],
                'pattern_names': [{'code': 'COOLER_DEGRADATION', 'name': '쿨러 성능 저하', 'mode': 'held'}, {'code': 'OVERHEAT_TRIP', 'name': '과열 인터록 트립', 'mode': 'plc-trip'},
                                  {'code': 'PM_DUE', 'name': '정기 정비 도래', 'mode': None}],
                'causes': [{'id': 'cause:f', 'name': '쿨러 핀 오염', 'via': ['sv:fouling']}], 'objectives': [],
                'skills': [{'id': 'skill:fan', 'name': '팬 최대 운전', 'sopId': 'SOP-COOL-11', 'target': 'sv:ts1', 'sign': -1}]}[name.split(':')[0]]

    def trace(self, measure='msr:safety-margin'):
        return kpi.trace(self, measure, start='2026-12-22T11:00:00Z', end='2026-12-22T14:00:00Z')


def test_미달의_원인은_미달인_설비의_건만이고_같은_때_열려_있던_정기_정비는_원인이_아니다():
    """2026-12-23 화면 검토 1-11: 인터록 여유(HYD-01 0.01 ℃ 미달 · HYD-02 17 ℃ 달성)의 「원인 처리 건」 셋째가 달성한 HYD-02 의 정기 정비였다 — 그 설비의 최고 유온 48 ℃를
    「지표가 낮아진 때」로 보았다."""
    site = Site()
    site.case('hot', 'HYD-01', 'COOLER_DEGRADATION', 20, 50, cause='cause:f')
    site.case('trip', 'HYD-01', 'OVERHEAT_TRIP', 29, 40)            # 그때 보호 정지로 열린 건은 원인이다
    site.case('pm-1', 'HYD-01', 'PM_DUE', 10, 60)                   # 미달인 설비지만 운전시간이 차서 연 정비 건 — 유온을 움직인 일이 아니다
    site.case('pm-2', 'HYD-02', 'PM_DUE', 10, 60)
    site.case('cool-2', 'HYD-02', 'COOLER_DEGRADATION', 70, 80, cause='cause:f')      # 달성한 설비의 쿨러 건
    got = site.trace()
    assert [i['id'] for i in got['instances']] == ['hot', 'trip'] and got['instanceTotal'] == 2
    assert got['missedAssets'] == ['HYD-01'] and got['instancesRead'] == 3      # 그 설비의 처리 건 셋 가운데 둘
    assert {a['asset']: (a['met'], a['instances']) for a in got['assets']} == {'HYD-01': (False, 2), 'HYD-02': (True, 0)}
    # 까닭: 어느 값이 어떤 길로 지표에 닿는지. 그때 진행 중이던 사실은 따로
    assert got['instances'][0]['reasons'] == ['경보를 낸 값(냉각 효율 · 유온)의 영향 경로: 냉각 효율 → 유온 → 인터록 여유', '판정 원인 「쿨러 핀 오염」의 영향 경로: 쿨러 핀 오염도 → 냉각 효율 → 유온 → 인터록 여유']
    assert '최고 유온 64.0 ℃' in got['instances'][0]['event'] and got['instances'][1]['reasons'] == [] and '최고 유온 64.0 ℃' in got['instances'][1]['event']


def test_나간_조치는_승인한_안이_아니라_실제로_나간_안으로_세고_다시_판단한_건은_두_번_다_센다():
    """1-11: 명령 단계에서 멈춰 사람이 닫은 「쿨러 핀 세척」이 고른 조치로 세이고(「쿨러 핀 세척 2회 (지표가 좋아짐)」), 다시 판단하다 반려로 끝난 건은 앞서 나간 팬 명령이 있는데도
    「고른 조치 없음」이었다 — 처리 건 값 chosen_skill 하나만 보았다. 진짜 처리 기록 22건에 붙여 보니 나간 팬 명령 13번이 8번으로 세였다."""
    site = Site()
    COMMAND, ORDER, REPAIR = 'incident:command', 'enterprise:WO_CREATE', 'plant:restore'
    for n, pid in enumerate(['fan', 'closed', 'again', 'refused', 'repair', 'two', 'rejected']):
        site.case(pid, 'HYD-01', 'COOLER_DEGRADATION', 40 + n, 60 + n, cause='cause:f', approval='반려' if pid in ('again', 'rejected') else '승인', chosen_skill=None if pid == 'again' else 'skill:fan')
    site.approve('fan', 41, 'D1', '팬 최대 운전', Site.COOLER, skill='skill:fan'); site.act('fan', 41, COMMAND, 'DONE'); site.act('fan', 43, ORDER)
    site.approve('closed', 42, 'D2', '쿨러 핀 세척', Site.WASH)                                                     # 설비 명령이 없는 안이라 명령 단계에서 멈춤 → 닫음
    site.approve('again', 43, 'D3', '팬 최대 운전(팬 속도 설정 70 %로 바꿈)', Site.COOLER, skill='skill:fan'); site.act('again', 43, COMMAND, 'DONE')
    site.approve('again', 46, 'D4', '팬 최대 운전', Site.COOLER, skill='skill:fan'); site.act('again', 46, COMMAND)      # 결과 칸이 없는 옛 기록
    site.approve('refused', 44, 'D5', '팬 최대 운전', Site.COOLER, skill='skill:fan'); site.act('refused', 44, COMMAND, 'REJECTED'); site.act('refused', 45, ORDER)      # 설비가 거절, 뒤따르는 점검 요청만
    site.approve('repair', 45, 'D6', '쿨러 핀 세척', Site.WASH); site.act('repair', 45, REPAIR)                         # 정비 요청 단계 없이 정비 수행만 그린 흐름
    site.approve('two', 46, 'D7', '쿨러 핀 세척', Site.WASH); site.approve('two', 47, 'D7', '쿨러 핀 세척', Site.WASH); site.act('two', 47, ORDER)      # 같은 판단을 두 사람이 차례로 승인
    got = site.trace()
    assert {i['id']: [(a['name'], a['out']) for a in i['actions']] for i in got['instances']} == {
        'fan': [('팬 최대 운전', True)], 'closed': [('쿨러 핀 세척', False)], 'again': [('팬 최대 운전(팬 속도 설정 70 %로 바꿈)', True), ('팬 최대 운전', True)],
        'refused': [('팬 최대 운전', False)], 'repair': [('쿨러 핀 세척', True)], 'two': [('쿨러 핀 세척', True)], 'rejected': []}
    assert [(a['name'], a['out'], a['count'], a['effect']) for a in got['actions']] == [
        ('쿨러 핀 세척', True, 2, None), ('팬 최대 운전', True, 2, 1), ('팬 최대 운전(팬 속도 설정 70 %로 바꿈)', True, 1, 1), ('쿨러 핀 세척', False, 1, None), ('팬 최대 운전', False, 1, 1)]


def test_설비_값의_합인_지표는_설비_한_대를_공장_목표로_판정하지_않고_모든_설비의_건을_본다():
    """전력 사용량은 세 설비의 합이다. 설비마다의 몫(96)을 공장 목표(100)와 비교하면 모두 「달성」이라, 미달인데 미달인 설비가 없다고 말하게 된다."""
    site = Site()
    site.case('a', 'HYD-01', 'COOLER_DEGRADATION', 20, 50, cause='cause:f')
    site.case('b', 'HYD-02', 'COOLER_DEGRADATION', 20, 50, cause='cause:f')
    got = site.trace('msr:energy-use')
    assert got['measure']['status'] == 'missed' and 'perAssetMet' not in got['measure'] and got['missedAssets'] == []
    assert sorted(i['id'] for i in got['instances']) == ['a', 'b'] and [a['met'] for a in got['assets']] == [None, None]


def test_승인과_실행_단계의_질의는_실제_업무_DB에서_읽기_확인을_빼고_승인_단계가_끝난_때를_낸다(db, pg_dsn):
    """대역만으로는 질의문이 틀려도 통과한다. 처리 건 하나(승인 → 읽기 확인 → 승인 뒤 MCP 호출 → 설비 명령 거절)를 실제 표에 넣고 읽는다."""
    tenant, pid, step = 'kpi-' + uuid.uuid4().hex[:8], 'flow.' + uuid.uuid4().hex, str(uuid.uuid4())
    db.execute('INSERT INTO public.tenants (id) VALUES (%s)', [tenant])
    acts = [{'id': 'look', 'service': {'effect': False}}, {'id': 'write', 'service': {'server': 'mine'}}]
    db.execute('INSERT INTO public.proc_def_version (arcv_id, proc_def_id, version, definition, tenant_id) VALUES (%s, %s, %s, %s::jsonb, %s)',
               ['flow_1', 'flow', '1', json.dumps({'activities': acts}), tenant])
    db.execute("INSERT INTO public.bpm_proc_inst (proc_def_id, proc_inst_id, proc_def_version, tenant_id, status, start_date, variables_data) VALUES ('flow', %s, '1', %s, 'RUNNING', now() AT TIME ZONE 'utc', '[]')", [pid, tenant])
    row = "INSERT INTO public.todolist (id, proc_inst_id, tenant_id, activity_id, tool, status, start_date, end_date, output) VALUES (%s, %s, %s, %s, %s, 'DONE', now() AT TIME ZONE 'utc' + %s * interval '1 second', now() AT TIME ZONE 'utc' + %s * interval '1 second', %s::jsonb)"
    for sid, activity, tool, a, b, output in [(step, 'ok', 'formHandler:select_card', 0, 5, {}), (str(uuid.uuid4()), 'look', 'mcp:call', 5, 6, {}), (str(uuid.uuid4()), 'write', 'mcp:call', 6, 7, {}),
                                              (str(uuid.uuid4()), 'cmd', 'incident:command', 7, 8, {'command': {'cmdId': 'C', 'result': 'REJECTED'}})]:
        db.execute(row, [sid, pid, tenant, activity, tool, a, b, json.dumps(output)])
    payload = {'option': 'skill:fan', 'plan': {'option': {'name': '팬 최대 운전', 'actions': [Site.COOLER]}}}
    db.execute("INSERT INTO public.process_approval_outbox (todo_id, proc_inst_id, tenant_id, decision_id, payload, status) VALUES (%s, %s, %s, 'D1', %s::jsonb, 'DELIVERED')", [step, pid, tenant, json.dumps(payload)])
    src = kpi.PgSources(pg_dsn, pg_dsn, driver_factory=None)
    try:
        f, w = kpi.Fetch(src), kpi.window('24h', now=_now(db) + timedelta(minutes=1))
        insts = kpi.instances(f, w, tenant)
        got = kpi._actions(f, w, tenant, insts)
        scope = {**w.naive, 'tenant': tenant}
        steps = src.biz('acted', kpi.SQL_ACTED, {**scope, 'tools': ['mcp:call', 'incident:command']})
        approved = src.biz('approved', kpi.SQL_APPROVED, scope)
    finally:
        src.close()
    assert [(s['tool'], s['command']) for s in steps] == [('mcp:call', None), ('incident:command', 'REJECTED')]      # 읽기 확인은 나간 것이 아니다
    assert approved[0]['at'] < steps[0]['at'] and approved[0]['actions'] == [Site.COOLER]
    assert got == {pid: [{'skill': 'skill:fan', 'name': '팬 최대 운전', 'out': True}]}      # 명령은 거절됐지만 승인 뒤 내 시스템에는 썼다
