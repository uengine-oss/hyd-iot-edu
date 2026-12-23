"""2026-12-22 포털 점검 — 시스템이 정하지 않은 것을 정한 듯 채우던 장면들(판단 계산 · 업무 시스템 · 지표 서버). DB · 그래프 없이 도는 것만.

장면마다: 고치기 전 코드에서 실패하고, 고친 코드에서 통과한다. 업무 DB 가 있어야 하는 것은 test_판단업무_업무DB.py 에 있다."""
import copy
import importlib
import json
import sqlite3
import time
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

import pytest

from agentsvc import cards, decide, forecasting, whatif
from test_whatif import CARDS, MF

WINDOW = {'id': 'MW-HYD-01-N-1', 'starts_at': '2026-12-23T14:20:00+00:00', 'name': '이번 예정된 정비 시간', 'basis': 'hours_at_next_window'}


def _mf(tasks=None, **values):
    mf = copy.deepcopy(MF)
    for k, v in values.items():
        mf['values'][k.replace('__', '.')]['value'] = v
    mf['tasks'].update(tasks or {})
    return mf


def _items(card, mf):
    out = whatif.card_money(card, mf)
    return {i['key']: i for i in out['items']}, out


# ---------------------------------------------------------------- 손익
def test_납기가_지나면_생산_손실_0원이_아니라_납기가_지났다고_말한다():
    """납기가 지난 오더는 기간이 0시간이 되어, 지금 세우는 세척도 생산 손실이 0원이고 모든 조치에 지연 위약금이 붙었다."""
    items, out = _items(CARDS['SOP-COOL-14'], _mf(mes__due_in_h=-2.0))
    assert items['production']['value_won'] is None and items['delay']['value_won'] is None and not out['complete']
    for key in ('production', 'delay', 'energy'):
        assert items[key].get('missing') == '생산 오더의 납기가 2시간 지났습니다' or items[key]['value_won'] is not None, items[key]
    assert out['notice'] == '생산 오더의 납기가 2시간 지났습니다'
    said = whatif.period_notice(_mf(mes__due_in_h=-2.0))
    assert said.startswith('생산 오더의 납기가 2시간 지났습니다') and '납기가 새로 잡힙니다' in said and whatif.period_notice(MF) is None


def test_기준_시각의_손익은_그대로이고_잔량이_함께_줄면_팬_조치에_지연이_붙지_않는다():
    """두 시간 뒤: 전에는 잔량 1,500개가 그대로라 팬 최대 운전(생산을 줄이지 않는 조치)에도 지연 위약금이 붙었다. 업무 DB 가 잔량을 계획 속도로 줄여
    주면(1,500 − 300 × 2 = 900) 붙지 않는다. 고장 직후의 값은 전과 같다."""
    at_start = _items(CARDS['SOP-COOL-11'], MF)[1]['total_won']
    stuck = _items(CARDS['SOP-COOL-11'], _mf(mes__due_in_h=3.98))[0]['delay']['value_won']
    moving = _items(CARDS['SOP-COOL-11'], _mf(mes__due_in_h=3.98, mes__remaining_qty=900))[0]['delay']['value_won']
    assert at_start == -round((800 * 5.98 / 1260 + 4 * 5.98 * 0.02) * 10_000) and stuck < -1_000_000 and moving == 0


def test_원문에_정지도_때도_없는_정비의_손익은_정지했다고_보지_않는다():
    card = {'id': '15', 'actions': [{'code': 'WO_CREATE', 'kind': 'transaction', 'value': 'SOP-COOL-15'}], 'relation': 'REMEDIED_BY',
            'forecast': [{'variable': 'sv:ts1', 'value': 62.5}], 'window': {'undecided': True, 'name': '정지 여부 미확인 · 시기 미정', 'label': '일정 미정 — 정비 담당자가 정함'}}
    task = lambda stop: {'SOP-COOL-15': {'sop': 'SOP-COOL-15', 'name': '캐비닛 환기 보강', 'stop_h': stop, 'labor_cost': 10.0, 'part_no': None, 'part_qty': 0,
                                         'table': 'maintenance_profiles', 'path': '/cmms/tasks'}}
    items, _ = _items(card, _mf(tasks=task(0.0)))
    assert items['production']['value_won'] == 0 and items['delay']['value_won'] == 0, '설비를 세우지 않는 표준 작업이면 때를 몰라도 생산은 그대로다'
    items, _ = _items(card, _mf(tasks=task(3.0)))
    assert items['production']['value_won'] is None and '언제 정비하는지가 없어' in items['production']['missing'], items['production']


def test_4주_내내_팬을_최대로_돌리는_가정은_매뉴얼_한계를_넘는다고_말한다():
    rules = [{'decision': 'dec:compliance', 'rule': 'rule:hm-8-8-fan-life-penalty', 'applies': ['11', '12'], 'annotation': '24시간',
              'tests': [{'variable': 'fan100_hours', 'operator': '>', 'value': 24}]}]
    beyond = whatif.beyond_manual(rules, CARDS['SOP-COOL-11'], 4, {})
    assert len(beyond) == 1 and '매뉴얼 한계를 넘는 가정입니다' in beyond[0]['text'] and '24시간' in beyond[0]['text']
    assert whatif.beyond_manual(rules, CARDS['SOP-COOL-14'], 4, {}) == [] == whatif.beyond_manual([], CARDS['SOP-COOL-11'], 4, {})


# ---------------------------------------------------------------- 설비 값이 바뀌는 중
def _snapshot(ramps):
    return {'asset': 'HYD-01', 't': datetime.now(timezone.utc).isoformat(), 'disturbance_ramps': ramps}


def test_설비_값이_바뀌는_중이면_가라앉을_때까지_다시_읽는다(monkeypatch):
    """AI 가 판단하는 몇 초 사이에 [쿨러 복구]를 누르면 네 조치가 모두 「예측할 수 없음」으로 제외돼 등록되고, 값이 가라앉은 뒤에도 고를 것이 없었다."""
    reads = iter([_snapshot([{'var': 'cooler_health'}]), _snapshot([{'var': 'cooler_health'}]), _snapshot([])])
    monkeypatch.setattr(decide, '_get_json', lambda url: next(reads))
    monkeypatch.setattr(forecasting, 'SOURCE_REREAD_EVERY_S', 0.01)
    snapshot, _ = forecasting.source('HYD-01')
    assert snapshot['disturbance_ramps'] == []


def test_끝내_가라앉지_않으면_판단하지_않고_다시_할_수_있는_까닭으로_멈춘다(monkeypatch):
    monkeypatch.setattr(decide, '_get_json', lambda url: _snapshot([{'var': 'cooler_health'}]))
    monkeypatch.setattr(forecasting, 'SOURCE_REREAD_EVERY_S', 0.01)
    monkeypatch.setattr(forecasting, 'SOURCE_REREAD_FOR_S', 0.05)
    with pytest.raises(decide.FactUnavailable) as stopped:
        forecasting.source('HYD-01')
    assert stopped.value.transient is True and '아직 바뀌는 중입니다' in str(stopped.value) and '읽지 못' not in str(stopped.value), str(stopped.value)


# ---------------------------------------------------------------- 늦은 것과 고장
class _Tsdb:
    def latest(self, asset, tag):
        return 45.0, 0.5


def _freshness(monkeypatch, url, **more):
    monkeypatch.setenv('INGEST_URL', url)
    from agentsvc.tools import mcp_prom
    prom = importlib.reload(mcp_prom)
    for k, v in more.items():
        monkeypatch.setattr(prom, k, v, raising=False)
    return prom.freshness(_Tsdb(), 'HYD-01')


def test_수집기가_늦게_답하는_것을_고장이라고_하지_않고_몇_번_더_묻는다(monkeypatch):
    asked = []

    class Slow(BaseHTTPRequestHandler):
        def do_GET(self):
            asked.append(1)
            if len(asked) < 3:
                time.sleep(0.4)
            try:
                self.send_response(200); self.end_headers(); self.wfile.write(b'{"ok": true}')
            except OSError:
                pass

        def log_message(self, *a):
            pass
    server = HTTPServer(('127.0.0.1', 0), Slow)
    Thread(target=server.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{server.server_address[1]}/healthz'
    try:
        got = _freshness(monkeypatch, url, INGEST_TIMEOUT_S=0.15, INGEST_TRIES=6)
        assert got['ok'] is True and got['reason'] is None and len(asked) >= 3
        asked.clear()
        late = _freshness(monkeypatch, url, INGEST_TIMEOUT_S=0.05, INGEST_TRIES=2)
        assert late['ok'] is False and '제때 답하지 않았습니다' in late['reason'] and '정상이 아니' not in late['reason']
    finally:
        server.shutdown()
    away = _freshness(monkeypatch, 'http://127.0.0.1:9/healthz', INGEST_TRIES=2)
    assert '닿지 못했습니다' in away['reason'] and '정상이 아니' not in away['reason']


# ---------------------------------------------------------------- 정비 요청의 할 일 · 시기 · 절차
@pytest.fixture
def main():
    from procsvc import main as module
    return module


def _decision(chosen):
    options = [{'id': 'skill:sop-cool-11', 'sopId': 'SOP-COOL-11', 'name': '팬 최대 운전', 'component': '오일 쿨러', 'actions': [{'kind': 'command', 'code': 'FAN_SET', 'value': 100}]},
               {'id': 'skill:sop-cool-13', 'sopId': 'SOP-COOL-13', 'name': '부하 70 %와 야간 핀 세척', 'window': WINDOW,
                'actions': [{'kind': 'command', 'code': 'LOAD_SET', 'value': 70}, {'kind': 'transaction', 'code': 'WO_CREATE', 'target': 'sys:cmms', 'value': 'SOP-COOL-14'}]},
               {'id': 'skill:sop-cool-14', 'sopId': 'SOP-COOL-14', 'name': '쿨러 핀 세척', 'window': {'immediate': True, 'label': '즉시', 'name': '즉시 (지금 정지하고 시행)'},
                'actions': [{'kind': 'transaction', 'code': 'WO_CREATE', 'target': 'sys:cmms', 'value': 'SOP-COOL-14'}]}]
    checked = {'evaluation_mode': 'execution', 'execution_checked': True}
    return dict(checked, id='DEC-1', asset='HYD-01', chosen=chosen, approvedBy='담당자', options=[dict(o, **checked) for o in options])


@pytest.mark.parametrize('chosen, params', [
    ('skill:sop-cool-11', {'task': '오일 쿨러 점검(팬 최대 운전 뒤)', 'window': '일정 미정 — 정비 담당자가 정함'}),
    ('skill:sop-cool-13', {'task': '쿨러 핀 세척 (SOP-COOL-14)', 'sop': 'SOP-COOL-14', 'window_id': WINDOW['id']}),
    ('skill:sop-cool-14', {'task': '쿨러 핀 세척 (SOP-COOL-14)', 'sop': 'SOP-COOL-14', 'window': '즉시'}),
], ids=['팬만 돌린 뒤의 점검', '부하를 낮추고 야간에 세척', '지금 정지하고 세척'])
def test_업무_시스템에_보내는_정비_요청은_할_일과_시기를_승인한_대로만_말한다(main, monkeypatch, chosen, params):
    """사용자가 짚은 장면: 팬 최대 운전만 승인했는데 정비 요청이 「SOP-COOL-11 팬 최대 운전 → 정비 요청 선택한 조치 이후 정비 점검: 팬 최대 운전 — 즉시」로 남았다."""
    from procsvc import work_orders
    d, sent = _decision(chosen), []
    monkeypatch.setattr(main, '_enterprise', lambda path, body: sent.append(body) or {'ref': 'WO-1', 'detail': '등록', 'after': {}})
    opt = next(o for o in d['options'] if o['id'] == chosen)
    item = work_orders.request_for_option(opt)
    if opt.get('window'):
        item['window'] = dict(opt['window'])                    # 등록 단계(instances._run_work_order)가 승인한 후보의 때를 싣는다
    assert main.exec_skill(d, item)['ok'] is True
    assert sent[0]['params'] == params


def test_시기가_비어_오면_즉시로_채우지_않고_까닭을_말하며_보내지_않는다(main, monkeypatch):
    from procsvc import work_orders
    d = _decision('skill:sop-cool-14')
    monkeypatch.setattr(main, '_enterprise', lambda *a: pytest.fail('때를 모르는 정비 요청을 업무 시스템에 보냈다'))
    out = main.exec_skill(d, work_orders.request_for_option(d['options'][2]))
    assert out['ok'] is False and '정비를 언제 할지가 정해져 있지 않아 정비 요청을 등록하지 않았습니다' in out['error']


def test_거절과_닿지_않음을_가려_돌려준다(main, monkeypatch):
    from procsvc import work_orders
    from procsvc.service_call import ServiceRefused
    d = _decision('skill:sop-cool-11')
    item = work_orders.request_for_option(d['options'][0])
    for status, away in ((400, False), (503, True), (None, True)):
        def refuse(*a, status=status):
            raise ServiceRefused('까닭', status)
        monkeypatch.setattr(main, '_enterprise', refuse)
        out = main.exec_skill(d, item)
        assert (out['ok'], out['unreachable'], out['error']) == (False, away, '까닭')


# ---------------------------------------------------------------- 사건 목록 · 저장
def _incident(n, state):
    from procsvc import machine
    inc = machine.Incident.from_card(f'INC-{n:05d}', {'alert': {'alertId': f'ALT-{n}', 'asset': 'HYD-01', 'pattern': 'COOLER_DEGRADATION'}, 'recommended': []},
                                     recovery_policy={'pattern': 'COOLER_DEGRADATION', 'criterion': ('TS1', '<', 55.0)})
    inc.state, inc.created = state, (datetime(2026, 12, 1, tzinfo=timezone.utc) + timedelta(minutes=n)).isoformat()
    return inc


def test_사건_목록은_열린_것_전부와_끝난_것_최근_것만_주고_이어서_더_읽을_수_있다(main, monkeypatch):
    from fastapi import Response
    rows = {i.id: i for i in [_incident(0, 'AWAITING_APPROVAL')] + [_incident(n, 'CLOSED') for n in range(1, 131)]}
    monkeypatch.setattr(main, 'incidents', rows)
    first = Response()
    page = main.list_incidents(first)
    assert [page[0]['id'], page[-1]['id'], len(page)] == ['INC-00130', 'INC-00000', main.INCIDENT_PAGE + 1], '열린 사건은 오래됐어도 빠지지 않는다'
    seen, before = {i['id'] for i in page}, first.headers['X-Incidents-Next']
    while before:
        nxt = Response()
        page = main.list_incidents(nxt, before=before)
        assert page and not seen & {i['id'] for i in page}
        seen |= {i['id'] for i in page}
        before = nxt.headers.get('X-Incidents-Next')
    assert seen == set(rows)


def test_사건_하나가_바뀌면_그_사건만_저장하고_다시_켜면_모두_그대로다(tmp_path):
    from dataclasses import asdict
    from procsvc.store import Store
    path = tmp_path / 'p.sqlite3'
    store = Store(str(path))
    incidents = {i.id: i for i in (_incident(n, 'CLOSED') for n in range(300))}
    book = {f'DEC-{n}': {'id': f'DEC-{n}', 'state': 'APPROVED', 'origin': {'incident': f'INC-{n:05d}'}, 'options': [{'id': 'x', 'text': '가' * 500}]} for n in range(300)}
    audit = [{'event': 'E', 'n': n} for n in range(20)]
    store.save(incidents, book, audit)
    written = []
    store.db.set_trace_callback(lambda sql: written.append(sql) if sql.lstrip().upper().startswith(('INSERT INTO CASES', 'UPDATE', 'INSERT INTO SNAPSHOT', 'INSERT OR REPLACE')) else None)
    incidents['INC-00007'].reason = '바뀜'
    book['DEC-9']['executions'] = [{'ok': True}]
    audit.insert(0, {'event': 'NEW'})
    del audit[20:]
    store.save(incidents, book, audit)
    store.db.set_trace_callback(None)
    cases = [w for w in written if 'CASES' in w.upper().split('VALUES')[0]]
    assert len(cases) == 2 and sum(len(w) for w in cases) < 6000, [w[:80] for w in cases]
    again, book2, audit2 = Store(str(path)).restore()
    plain = lambda rows: {k: json.loads(json.dumps(asdict(v))) for k, v in rows.items()}      # 저장하면 묶음(tuple)이 목록이 된다
    assert plain(again) == plain(incidents) and list(again) == list(incidents)
    assert book2 == book and audit2 == audit
    del incidents['INC-00003']
    store.save(incidents, book, audit)
    assert 'INC-00003' not in Store(str(path)).restore()[0]


def test_저장이_되돌려지면_다음_저장이_같은_변화를_다시_쓴다(tmp_path, monkeypatch):
    from procsvc.store import Store
    path = tmp_path / 'p.sqlite3'
    store, incidents = Store(str(path)), {'INC-00001': _incident(1, 'AWAITING_APPROVAL')}
    store.save(incidents, {}, [])
    incidents['INC-00001'].reason = '새 까닭'
    monkeypatch.setattr(store, '_enqueue_cases', lambda changed: (_ for _ in ()).throw(sqlite3.OperationalError('disk')))
    with pytest.raises(sqlite3.OperationalError):
        store.save(incidents, {}, [{'event': 'A'}])
    monkeypatch.undo()
    store.save(incidents, {}, [{'event': 'A'}])
    again, _, audit = Store(str(path)).restore()
    assert again['INC-00001'].reason == '새 까닭' and audit == [{'event': 'A'}]


def test_끝난_사건의_안쪽_목록이_늘어도_놓치지_않는다(tmp_path):
    from procsvc.store import Store
    path = tmp_path / 'p.sqlite3'
    store, inc = Store(str(path)), _incident(1, 'CLOSED')
    book = {'D': {'id': 'D', 'state': 'EXECUTED', 'origin': {'incident': inc.id}, 'executions': [{'ok': False}]}}
    store.save({inc.id: inc}, book, [])
    inc.history.append({'state': 'CLOSED', 'note': '덧붙임'})
    book['D']['executions'].append({'ok': True})
    store.save({inc.id: inc}, book, [])
    again, book2, _ = Store(str(path)).restore()
    assert again[inc.id].history[-1]['note'] == '덧붙임' and len(book2['D']['executions']) == 2


def test_한_덩어리로_저장하던_옛_파일을_처음_열_때_그대로_옮긴다(tmp_path):
    from dataclasses import asdict
    from procsvc.store import Store
    path = tmp_path / 'p.sqlite3'
    old = sqlite3.connect(path)
    old.execute('CREATE TABLE snapshot (id INTEGER PRIMARY KEY, body TEXT)')
    inc = _incident(5, 'CLOSED')
    body = {'incidents': [asdict(inc)], 'book': {'D-1': {'id': 'D-1', 'state': 'REJECTED'}}, 'audit': [{'event': 'B'}, {'event': 'A'}]}
    old.execute('INSERT INTO snapshot VALUES (1, ?)', (json.dumps(body, ensure_ascii=False),))
    old.commit(); old.close()
    incidents, book, audit = Store(str(path)).restore()
    assert list(incidents) == [inc.id] and book == body['book'] and audit == body['audit']
    left = sqlite3.connect(path).execute("SELECT name FROM sqlite_master WHERE name='snapshot'").fetchall()
    assert left == [], '옛 표는 옮긴 뒤 지운다'


# ---------------------------------------------------------------- 지표 · 업무 시스템 서버
def test_절차를_정하지_않은_점검_요청은_정비비를_지어내지_않고_할_일_이름으로_말한다():
    from procsvc import kpi
    rows = [{'id': 'WO-1', 'asset': 'HYD-01', 'task': '쿨러 핀 세척 (SOP-COOL-14)', 'option_id': 'x', 'decision_id': 'd', 'created_at': None, 'sop': 'SOP-COOL-14',
             'std_name': '쿨러 핀 세척', 'labor_cost': 40},
            {'id': 'WO-2', 'asset': 'HYD-01', 'task': '오일 쿨러 점검(팬 최대 운전 뒤)', 'option_id': 'x', 'decision_id': 'd', 'created_at': None, 'sop': None,
             'std_name': None, 'labor_cost': None}]
    window = kpi.Window('24h', '최근 24시간', datetime.now(timezone.utc) - timedelta(hours=24), datetime.now(timezone.utc))
    calc = kpi.calc_maint_cost(lambda *a: rows, window, None)
    assert calc.value == 40 and calc.status == 'partial' and '오일 쿨러 점검(팬 최대 운전 뒤)' in calc.reason and '정하지 않은 요청' in calc.reason, calc.reason
    assert 'w.sop' in kpi.SQL_WORK_ORDERS and 'substring' not in kpi.SQL_WORK_ORDERS, '할 일 글을 정규식으로 읽지 않는다'


@pytest.fixture
def entsim(monkeypatch):
    from fastapi.testclient import TestClient
    monkeypatch.setenv('SUPABASE_DSN', 'postgresql://unused@127.0.0.1:9/none')
    monkeypatch.setenv('PROCESS_CALLER_TOKEN', 'test-caller')
    import entsim.main as module
    module = importlib.reload(module)
    client = TestClient(module.app, headers={'X-HYD-Process-Caller': 'test-caller'})      # with 없이 — 시작 훅(업무 DB 기다림)을 돌리지 않는다
    return module, client


@pytest.mark.parametrize('path, fn, body, args', [
    ('/erp/spare/reset', 'reset_spare_stock', {'part_no': 'P-PMP-SEAL'}, ('P-PMP-SEAL', '담당자')),
    ('/cmms/pm/reset', 'reset_pm_counters', {}, (None, '담당자')),
])
def test_업무_데이터_초기화는_단추를_누른_담당자를_적고_없으면_거절한다(entsim, monkeypatch, path, fn, body, args):
    """전에는 재고 이동 · 계수기 기록의 적은 사람이 누가 눌러도 instructor 였다."""
    module, client = entsim
    called = []
    monkeypatch.setattr(module.ent, fn, lambda *a: called.append(a) or {'facts': {}})
    assert client.post(path, json=body).status_code == 400 and called == []
    assert client.post(path, json=dict(body, by='담당자')).status_code == 200 and called == [args]
