"""승인 판(it/portal/www/instances.js · approvalCard.js · enterprise.js optionDetail · taskDetail.js) — 학생이 [승인]을 누르기 바로 앞에서 읽는 것이 옳은가(2026-12-23 화면 검토).
화면 파일은 실제 브라우저에 실은 그대로이고 서버의 답만 대역이다(case_world — 실제 흐름 정의 + 저장된 AI 판단). 설비의 지금 값 · 다시 본 예측 · 거절은 시험이 정한다."""
import copy
import json
import re
from datetime import datetime, timedelta, timezone

import pytest

import case_world as S
from www_node import run

FILES = ['ui.js', 'plainWords.js', 'approvalCard.js', 'taskDetail.js']


class Panel(S.World):
    """units: {설비: {tags, status}} 지금 설비 값(도중에 바꿀 수 있다) · snapshot(parameters) → 다시 본 안에 덮을 칸 · refuse → [승인]의 거절 까닭"""

    def __init__(self, key):
        super().__init__(key)
        self.units, self.snapshot, self.refuse = {}, None, None

    def answer(self, route):
        url = route.request.url
        reply = lambda body, status=200: route.fulfill(status=status, content_type='application/json', body=json.dumps(body, ensure_ascii=False))      # noqa: E731
        if 'plant-sim' in url and '/api/state' in url:
            unit = lambda a: {'tags': {'TS1': 53.4, 'FanSpeedSP': 60, 'LoadSP': 90, **self.units.get(a, {}).get('tags', {})}, 'status': {'state': 'RUN', 'mode': 'REMOTE_AUTO', **self.units.get(a, {}).get('status', {})}, 'faults': []}      # noqa: E731
            return reply({'units': {a: unit(a) for a in ('HYD-01', 'HYD-02', 'HYD-03')}, 'time_scale': 20})
        if url.endswith('/decision-preview'):
            body = route.request.post_data_json
            d = copy.deepcopy(S.DEC[body['decision']])
            o = next(x for x in d['options'] if x['id'] == body['option'])
            for a in o['actions']:
                a['value'] = body['parameters'].get(a.get('param'), a.get('value'))
            o.update(reviewed_choice={'parameters': body['parameters'], 'reference_name': o['name'], 'reference_actions': []}, **self.snapshot(body['parameters']))
            return reply({'id': 'rev-1', 'created': S.T(1), 'scope': {'decision': body['decision'], 'option': body['option'], 'workitem': S.unquote(url.split('/todolist/')[1].split('/')[0])}, 'snapshot': {**d, 'options': [o]}})
        if url.endswith('/select') and self.refuse:
            self.sent.append(('select', route.request.post_data))
            return reply({'detail': {'code': 'review_required', 'reason': self.refuse, 'needs_new_preview': False}}, 409)
        return super().answer(route)


@pytest.fixture(scope='module')
def browser():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


@pytest.fixture
def panel(browser):
    made = []

    def make(key, width=1366, **more):
        w = key if isinstance(key, S.World) else Panel(key)
        for k, v in more.items():
            setattr(w, k, v)
        p = browser.new_page(viewport={'width': width, 'height': 1000}); made.append(p); p.w = w
        p.errors = []; p.on('pageerror', lambda e: p.errors.append(str(e)[:200]))
        p.add_init_script(S.ES); p.route('**/*', w.answer); p.goto('http://127.0.0.1:18/index.html')
        p.wait_for_function('() => window.hydMenu && window.hydInbox && hydInbox.me()', timeout=20000)
        S.opened(p, w)
        return p
    yield make
    for p in made:
        assert p.errors == [], p.errors
        p.close()


text = lambda p, sel='#todoPanel': re.sub(r'\s+', ' ', p.inner_text(sel)).strip()      # noqa: E731
CELLS = "() => [...document.querySelectorAll('#todoPanel > section > dl.turn-facts > div')].map(c => { const dd = c.querySelector('dd').cloneNode(true), note = dd.querySelector('.fact-note'); note?.remove(); return [c.querySelector('dt').innerText.trim(), dd.innerText.replace(/\\s+/g, ' ').trim(), note ? note.innerText.trim() : '']; })"
until = lambda p, js, ms=8000: p.wait_for_function(js, timeout=ms)      # noqa: E731


# ---------------------------------------------------------------- 막혔으면 왜 막혔고 무엇을 하면 풀리는가
MODE = 'HYD-01의 운전 모드가 지금 「현장 제어」라 원격 명령을 받지 않습니다.'


def test_설비가_현장_제어면_누르기_전부터_까닭과_푸는_자리를_말하고_풀면_그_말이_사라진다(panel):
    p = panel('승인', units={'HYD-01': {'status': {'mode': 'LOCAL'}}}, refuse=f'지금 조건에서는 이 승인을 받을 수 없습니다. {MODE}')
    before = text(p)
    assert before.count(MODE) == 1 and '지금 승인하면 막힙니다' in before and '「결함 시뮬레이션」 화면의 HYD-01 [현장 패널]에서 「원격 자동」으로 바꾼 뒤 승인하세요' in before, before
    p.wait_for_timeout(2500); p.w.units = {}; until(p, "() => !/현장 제어/.test(document.querySelector('#todoPanel').innerText)")      # 다른 화면에서 풀면 누르지 않아도 사라지고
    p.w.units = {'HYD-01': {'status': {'mode': 'LOCAL'}}}; until(p, "() => /현장 제어/.test(document.querySelector('#todoPanel').innerText)")      # 다시 바꾸면 다시 말한다
    p.click('#tdGo'); until(p, "() => /승인하지 못했습니다/.test(document.querySelector('#todoPanel').innerText)")
    after = text(p)
    assert after.count(MODE) == 1 and 'REMOTE_AUTO' not in after and '[예측 다시 보기]' not in after, after      # 같은 말을 되풀이하지 않고, 풀리지 않을 일을 시키지 않는다
    p.w.units, p.w.refuse = {}, None
    until(p, "() => !/현장 제어/.test(document.querySelector('#todoPanel').innerText)")
    assert '다시 원격 명령을 받습니다. 승인할 수 있습니다.' in text(p) and p.locator('#tdGo').is_enabled()


def test_현장_제어일_때_다시_본_안은_제외된_까닭을_그_자리에서_말하고_돌아오면_다시_확인하라고_한다(panel):
    rule = {'rule': 'rule:hm-8-8-remote-auto-only', 'effect': 'EXCLUDE', 'when': 'plc_mode != REMOTE_AUTO', 'annotation': 'PLC 운전 모드가 REMOTE_AUTO가 아니면 원격 조치를 쓰지 않는다.'}
    p = panel('승인', units={'HYD-01': {'status': {'mode': 'LOCAL'}}}, snapshot=lambda params: {'feasible': False, 'violations': [rule], 'facts': {'plc_mode': 'LOCAL'}})
    p.click('#tdMore'); p.locator('summary', has_text='미리 보기').first.click(); p.click('#tdPreview')
    until(p, "() => /지금은 이 안을 승인할 수 없습니다/.test(document.querySelector('#todoPanel').innerText)")
    t = text(p)
    assert MODE in t and p.locator('#tdGo').is_disabled() and '(지금 현장 제어)' in t and 'REMOTE_AUTO가' not in t, t[-700:]      # 제외 사유에도 이 판단이 본 값이 붙는다
    p.w.units = {}
    until(p, "() => /돌아왔습니다. \\[예측 다시 보기\\]/.test(document.querySelector('#todoPanel').innerText)")
    p.w.snapshot = lambda params: {'feasible': True, 'violations': []}
    p.click('#tdPreviewNow'); until(p, "() => !document.querySelector('#tdGo').disabled")


@pytest.mark.parametrize('status, said', [({'mode': 'REMOTE_MANUAL'}, '「원격 수동」이라 원격 명령을 받지 않습니다'), ({'mode': 'REMOTE_AUTO', 'state': 'TRIP'}, 'HYD-01이 지금 보호 정지로 서 있어'), ({}, '')])
def test_명령을_받지_못하는_까닭은_설비의_지금_상태에서만_나온다(status, said):
    unit = {'units': {'HYD-01': {'tags': {}, 'status': {'mode': 'REMOTE_AUTO', 'state': 'RUN', **status}}}}
    fan, order = {'actions': [{'code': 'FAN_SET', 'kind': 'command'}]}, {'actions': [{'code': 'WO_CREATE', 'kind': 'transaction'}]}
    got = run(FILES, "globalThis.state = { plant: DATA.plant }; out([hydApprove.plantBlock(DATA.fan, 'HYD-01'), hydApprove.plantBlock(DATA.order, 'HYD-01'), hydApprove.plantBlock(DATA.fan, '내 설비')])", {'plant': unit, 'fan': fan, 'order': order})
    assert (said in got[0] and bool(got[0]) == bool(said)) and got[1:] == ['', ''], got      # 명령이 없는 안 · 가상 설비가 아닌 설비에는 지어내지 않는다


# ---------------------------------------------------------------- 고른 값대로 하면 무슨 일이 나는가
def _fan(ts1, steady, **more):
    return lambda params: {'forecast': [{'name': '평형 유온', 'variable': 'sv:ts1', 'value': steady, 'unit': '℃'}], 'forecastContext': {'horizon_s': 900, 'values': {'ts1': ts1, 'ts1_peak': max(62.4, ts1), 'ps1': 182, 'vs1': .58}, **more.pop('ctx', {})}, **more}


def _tune(p, value):
    if not p.locator('#tdFan').is_visible():
        if not p.locator('#tdFan').count():
            p.click('#tdMore')
        p.locator('summary', has_text='미리 보기').first.click()
    p.fill('#tdFan', str(value)); until(p, "() => document.querySelector('#tdGo').disabled")


def test_값을_바꾼_안은_바꾼_값으로_부르고_효과_확인에_못_들_예측이면_미달이_될_수_있다고_말한다(panel):
    p = panel('승인', snapshot=_fan(55.88, 53.4))
    title = lambda: p.inner_text('#todoPanel h3')      # noqa: E731
    assert title() == '팬 최대 운전을 승인할까요?' and '미달' not in text(p)
    _tune(p, 85)
    assert title() == '팬 속도 85 %로 바꾼 안을 승인할까요?' and '승인하면 쿨러 팬 속도를 85 %로 올립니다' in text(p), text(p)[:300]
    assert dict((k, v) for k, v, _ in p.evaluate(CELLS))['조치 뒤 예측 평형 유온'] == '–'      # 다시 보기 전에는 100 %의 예측을 85 %의 것처럼 두지 않는다
    p.click('#tdPreview'); until(p, "() => !document.querySelector('#tdGo').disabled")
    cell = next(c for c in p.evaluate(CELLS) if c[0].startswith('조치 뒤 예측'))
    assert cell[1:] == ['53.4℃', '15분 뒤 55.9 ℃'], cell
    assert '15분 뒤에도 유온이 55.9 ℃라 효과 확인 기준(55 ℃ 아래)에 들지 못합니다. 승인하면 「미달」로 끝날 수 있습니다.' in text(p), text(p)[:600]


@pytest.mark.parametrize('ts1, steady, warns', [(54.9, 53.4, True), (51.2, 49.8, False)], ids=['경보가 꺼지는 온도까지 못 감', '꺼지는 온도까지 감'])
def test_값은_기준에_들어도_경보가_꺼지지_않을_안이면_승인하기_전에_말한다(panel, ts1, steady, warns):
    """2026-12-23 진짜 서버: 팬 85 %는 「15분 뒤 54.9 ℃」로 기준(55 ℃ 아래) 안이라 아무 말이 없었는데, 경보가 꺼지는 52 ℃까지 내려가지 못해 늘 미달로 끝났다."""
    w = Panel('승인')
    w.view = copy.deepcopy(w.view); alert = next(v for v in w.view['instance']['variables_data'] if v['key'] == 'alert')['value']
    alert.setdefault('evidence', {}).setdefault('definition', {})['clearRule'] = 'TS1 < 52 and slope(TS1) <= 0'
    assert w.view['definition']['alertPolicy']['patterns']['COOLER_DEGRADATION']['requireClear'] is True      # 회복은 경보 해제까지다(기본 흐름)
    p = panel(w, snapshot=_fan(ts1, steady))
    _tune(p, 85); p.click('#tdPreview'); until(p, "() => !document.querySelector('#tdGo').disabled")
    said = '경보는 유온이 52 ℃ 아래로 내려가야 꺼집니다. 지금 계산으로는 이 안으로 유온이 53.4 ℃에서 멈춥니다. 승인하면 「미달」로 끝날 수 있습니다.'
    assert (said in text(p)) is warns, text(p)[:600]


def test_낮추는_안은_최대_운전이라_묻지_않고_보호_정지에_걸리는_까닭을_설비_코드_없이_값으로_말한다(panel):
    trip = [{'rule': 'forecast:predicted-interlock', 'effect': 'EXCLUDE', 'annotation': '이 조치대로 운전하면 보호 정지(인터록)에 걸린다고 예측했습니다: OVERTEMP'},
            {'rule': 'rule:ts1-hard', 'effect': 'EXCLUDE', 'when': 'forecast_ts1 >= 65', 'annotation': '예측 유온이 인터록 한계 이상이면 제외'}]
    p = panel('승인', snapshot=_fan(72.9, 85.9, feasible=False, violations=trip, ctx={'predicted_interlocks': ['OVERTEMP']}))
    _tune(p, 30); p.click('#tdPreview'); until(p, "() => /승인할 수 없습니다/.test(document.querySelector('#todoPanel').innerText)")
    t, foot = text(p), p.locator('#todoPanel .turn-msg[data-tone=danger]').inner_text()
    assert p.inner_text('#todoPanel h3') == '팬 속도 30 %로 바꾼 안을 승인할까요?' and '쿨러 팬 속도를 30 %로 낮춥니다' in t
    assert '15분 안에 보호 정지에 걸린다고 예측했습니다 (유온 72.9 ℃까지 오름, 보호 정지는 65 ℃)' in foot and '반려하세요' in foot and p.locator('#tdGo').is_disabled(), foot
    assert 'OVERTEMP' not in t and '승인하면 「미달」로' not in t, t[:500]


# ---------------------------------------------------------------- 지금 상태 · 늦음
def test_승인_판의_유온은_경보_때와_지금을_함께_보이고_화면을_다시_그리지_않아도_따라_오른다(panel):
    p = panel('승인', units={'HYD-01': {'tags': {'TS1': 58.2}}})
    assert p.evaluate(CELLS)[0] == ['유온 (경보 때 → 지금)', '55.7 → 58.2℃', '보호 정지 65 ℃'], p.evaluate(CELLS)
    p.click('#tdMore'); p.fill('#tdReason', '생각하는 중')      # 사유를 쓰는 중이면 판을 다시 그리지 않는다 — 유온 칸만 바뀐다
    p.w.units = {'HYD-01': {'tags': {'TS1': 62.4}}}
    until(p, "() => /55.7 → 62.4/.test(document.querySelector('#todoPanel [data-live]').innerText)")
    assert p.input_value('#tdReason') == '생각하는 중' and p.evaluate("document.activeElement.id") == 'tdReason'


def _late(minutes):
    """지연 알림이 이미 나간 승인: 알리기만 하는 타이머는 울리면 끝난다(DONE)"""
    w = Panel('승인')
    ago = lambda sec: S.T(sec - (datetime.now(timezone.utc) - S.NOW).total_seconds())      # noqa: E731 — S.T 는 시험을 불러들인 때부터 센다. 묶음이 길면 그 사이 몇 분이 지난다
    for x in w.view['workitems']:
        if x['activity_id'] == 'T_approve': x['start_date'] = ago((10 + minutes) * 60)
        if x['activity_id'] == 'B_overdue': x.update(status='DONE', start_date=ago((10 + minutes) * 60), due_date=ago(minutes * 60 + 5), end_date=ago(minutes * 60))
    return w


def test_한_시간이_넘게_남은_기한은_시간으로_말한다(panel):
    """2026-12-24 10회차 실습 그림: 기한을 반나절 · 하루로 정한 승인 화면이 「지연 알림까지 720분」 · 「1440분」이라고 했다."""
    w = Panel('승인')
    for x in w.view['workitems']:
        if x['activity_id'] == 'B_overdue': x['due_date'] = S.T(-12 * 3600 - (datetime.now(timezone.utc) - S.NOW).total_seconds())
    shown = text(panel(w), '#todoPanel .turn-eyebrow')
    assert re.search(r'지연 알림까지 1[12]시간( 5\d분)?$', shown.strip()), shown


def test_기한이_지나면_남은_시간이_있던_자리와_목록에_얼마나_늦었는지가_온다(panel):
    before = panel('승인')
    assert '지연 알림까지' in text(before, '#todoPanel .turn-eyebrow') and '늦음' not in text(before, '#instList')
    p = panel(_late(3))
    assert '승인 3분 늦음' in text(p, '#todoPanel .turn-eyebrow') and '승인 3분 늦음' in text(p, '#instList .row'), (text(p, '#todoPanel .turn-eyebrow'), text(p, '#instList .row'))
    color = "s => getComputedStyle(document.querySelector(s)).color"
    assert p.evaluate(color, '#todoPanel .late') == p.evaluate(color, '#instList [data-over]') != before.evaluate(color, '#todoPanel .late')      # 남은 시간보다 또렷한 색


# ---------------------------------------------------------------- 네 값의 차례 · 이름
@pytest.mark.parametrize('key, first', [('승인', '유온 (경보 때 → 지금)'), ('구매1', '발주 금액'), ('정비승인', '마지막 정비 뒤 운전시간')])
def test_안을_바꿔_골라도_위쪽_네_값의_이름과_차례가_같다(panel, key, first):
    p = panel(key); p.click('#tdMore')
    shape = lambda: [re.sub(r'^(조치 뒤|정비하는 동안|정비하기 전) ', '', k) for k, _, _ in p.evaluate(CELLS)]      # noqa: E731
    want, n = shape(), p.locator('input[name=hopt]').count()
    assert want[0] == first and len(want) == 4 and not [k for k in want if '보상' in k], want
    for i in range(n):
        if p.locator('input[name=hopt]').nth(i).is_enabled():
            p.locator('input[name=hopt]').nth(i).check(); p.wait_for_timeout(150)
            assert [re.sub(r'\([^)]*\)$', '', k).strip() for k in shape()] == [re.sub(r'\([^)]*\)$', '', k).strip() for k in want], (i, shape(), want)


def test_정비_승인의_값은_운전시간이고_정비와_상관없는_유온이_아니다(panel):
    p = panel('정비승인'); cells = p.evaluate(CELLS)
    assert cells[0] == ['마지막 정비 뒤 운전시간', '1,950시간', '정비 주기 2,000시간'] and cells[1] == ['정비할 때의 운전시간', '1,958시간 59분', '허용 상한 2,200시간'], cells
    p.click('#tdMore'); assert '유온' not in text(p), text(p)


@pytest.mark.parametrize('gap, want', [(-2, ['가용 재고', '0개', '재주문점 2개']), (-1, ['재주문점과의 차이', '1개 모자람', ''])], ids=['경보가 실어 온 재고와 맞음', '경보 뒤에 재고가 달라짐'])
def test_재주문점_아래의_재고를_마이너스_개수로_적지_않는다(panel, monkeypatch, gap, want):
    monkeypatch.setitem(S.DEC, 'DEC-BUY', {**S.DEC['DEC-BUY'], 'facts': {**S.DEC['DEC-BUY']['facts'], 'spare_gap': gap}})      # 경보: 가용 0개 · 재주문점 2개
    stock = [c for c in panel('구매1').evaluate(CELLS) if '재고' in c[0] or '재주문점' in c[0]]
    assert stock == [want], stock


# ---------------------------------------------------------------- 득과 실 · 제외 까닭 · 정비 근거 (화면 모듈의 글)
def _effect(name, good, way, cond=()):
    return {'name': name, 'good': good, 'dir': way, 'conditional': bool(cond), 'conds': list(cond), 'owner': '생산팀', 'weight': 1}


FAN = {'id': 'skill:fan', 'name': '팬 최대 운전', 'kind': 'control', 'feasible': True, 'score': 3.4, 'actions': [{'code': 'FAN_SET', 'kind': 'command', 'param': 'fan_pct', 'value': 100}],
       'gains': [_effect('작동유 잔여 수명', True, 1, ['유온 60 ℃ 이상에서 크게']), _effect('인터록 여유', True, 1)],
       'losses': [_effect('설비 가동률', False, -1, ['VS1 ≥ 2.0 mm/s 진동 인터록']), _effect('전력 사용량', False, 1)]}


def test_좋아지는_것과_감수할_것은_늘고_주는_쪽과_조건을_함께_말한다():
    got = run(FILES, r"out(hydApprove.whyLines(DATA, { options: [DATA], recommended: DATA.id }).replace(/<\/span><span class=.opts-line.>/g, ' | ').replace(/<[^>]+>/g, '').replace(/\u00a0/g, ' '))", FAN)
    assert got == '좋아지는 것 인터록 여유 ↑ | 감수할 것 전력 사용량 ↑ | 조건에 따라 달라지는 것 — 작동유 잔여 수명 ↑(유온 60 ℃ 이상에서 크게) · 설비 가동률 ↓(진동 2.0 mm/s 이상이면 진동 인터록)', got


PM_FACTS = {'hours_at_following_window': 2230.0, 'hours_since_pm': 1950, 'pm_limit_hours': 2200}
PLAN = '정비 시간에 닿을 때의 운전시간이 허용 상한을 넘거나 확인되지 않습니다'
ROW = lambda asset, pack, parts=(): {'asset': asset, 'service': {'package_name': pack, 'interval_h': 2000}, 'parts': list(parts), 'applicability': {'limit_hours': 2200.0, 'observed_hours': 1950}}      # noqa: E731


def test_미룰_수_없는_안의_까닭은_몇_시간이_되는지를_말하고_모른다고_하지_않는다():
    limit = {'rule': 'rule:pm-following-window-over-hours-limit', 'when': 'hours_at_following_window > 2200', 'annotation': '그다음 예정된 정비 시간까지 미룰 때의 운전시간이 2,200 h를 넘으면 미루지 않는다.'}
    late = {'id': 'a', 'name': '그다음 예정된 정비 시간으로 미루기', 'feasible': False, 'window': {'basis': 'hours_at_following_window'}, 'violations': [limit, {'rule': 'execution:pm-plan', 'annotation': PLAN}],
            'maintenanceDiagnostics': {'scope': 'single', 'ready': False, 'assets': [ROW('HYD-02', '4,000 h 정기 점검'), ROW('HYD-03', '8,000 h 정기 점검')]}}
    why, alone, html = run(FILES, "const d = { facts: DATA.facts, options: [DATA.late], asset: 'HYD-02' }; out([hydApprove.excludedWhy(DATA.late, d), hydApprove.excludedWhy({ ...DATA.late, violations: DATA.late.violations.slice(1) }, d), hydWords.maintenanceHtml(DATA.late, { told: true, asset: 'HYD-02' })])",
                          {'late': late, 'facts': PM_FACTS})
    assert why == ['그다음 예정된 정비 시간까지 미룰 때의 운전시간이 2,200 h를 넘으면 미루지 않는다 (그때 2,230시간)'], why      # 같은 사실을 두 번 말하지 않는다
    assert alone == ['그때의 운전시간이 2,230시간이라 허용 상한 2,200시간을 넘습니다'], alone
    seen = html.split('정비 실행 계획 · 제외 근거 원문')[0]
    assert '대상 1대' in seen and 'HYD-03' not in seen and '확인되지 않습니다' not in seen, seen      # 한 대만 미루는 안에 다른 설비의 근거를 세우지 않는다(원문에는 그대로 있다)


def test_두_대를_묶을_수_없는_안은_어느_설비의_무엇을_모르는지와_모자라는_인원을_접지_않고_말한다():
    oil = {'name': '작동유', 'qty': None, 'part_no': None, 'verified': False}
    both = {'id': 'b', 'name': '같은 기종 두 대 묶어 시행', 'feasible': False, 'violations': [{'rule': 'execution:pm-plan', 'annotation': '정비에 쓰는 부품의 수량이나 재고를 확인할 수 없습니다: 작동유; 정비에 쓰는 부품의 가용 재고가 모자랍니다: 펌프 축 씰 키트'}],
            'maintenanceDiagnostics': {'scope': 'bundle', 'ready': False, 'assets': [ROW('HYD-02', '4,000 h 정기 점검'), ROW('HYD-03', '8,000 h 정기 점검', [oil])], 'staffing': {'required': 4, 'available': 2, 'shortfall': 2, 'arrangement_required': True, 'confirmed': False}}}
    got = run(FILES, r"out(hydApprove.whyLines(DATA, { options: [DATA], facts: {} }).replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim())", both)
    assert got.startswith('제외 — HYD-03은 이번이 「8,000 h 정기 점검」 차례라 작동유가 드는데, 문서에 얼마나 드는지가 없어 재고가 되는지 확인할 수 없습니다'), got
    assert '가용 재고가 모자랍니다: 펌프 축 씰 키트' in got and '정비 인원이 2명 모자랍니다(4명이 드는데 2명)' in got, got


def test_납기를_넘기면_내는_돈은_어디서나_납기_지연_위약금이다():
    got = run(FILES, "out([hydWords.fieldName('order_penalty_per_h'), hydWords.fieldName('penalty_per_h'), hydWords.inputName({ variable: 'order_penalty_per_h', name: '납기 지연 시 시간당 보상' }), UI.idText('지체상금'), hydWords.inputName({ variable: 'po_amount', name: '발주 금액 (만원)' })])", {})
    assert got == ['납기 지연 위약금'] * 4 + ['발주 금액'], got
    names = json.loads((S.WWW / 'names.json').read_text(encoding='utf8'))
    assert names['in:order-penalty'] == names['msr:penalty'] == '납기 지연 위약금'


# ---------------------------------------------------------------- 옆 판 「데이터 · 지식」
def _edges(*nodes):
    return {'nodes': list(nodes), 'edges': [{'source': a, 'target': b} for a, b in zip(nodes, nodes[1:])]}


def test_데이터_지식_판은_폭_안에서_줄을_바꾸고_길을_빠뜨리지_않으며_같은_인용을_되풀이하지_않는다(panel, monkeypatch):
    d = copy.deepcopy(S.DEC['DEC-COOL']); rec = d['options'][0]
    quote = '유온이 기준을 넘으면 팬을 최대로 돌린다. ' * 6
    rec['steps'] = [{'order': i, 'text': f'{i}번째 단계', 'manual': {'ref': 'HM-8.5', 'title': '즉시 완화', 'excerpt': quote}} for i in (1, 2, 3)]
    rec['tradeoffEvaluation'] = [dict(_effect(n, good, way, cond), **_edges(rec['id'], 'sv:fan-speed', f'msr:x{i}')) for i, (n, good, way, cond) in enumerate([
        ('작동유 잔여 수명', True, 1, ['유온 60 ℃ 이상에서 크게']), ('인터록 여유', True, 1, ()), ('평균 고장 간격', False, -1, ['베어링 마모 시 크게']), ('설비 가동률', False, -1, ['VS1 ≥ 2.0 mm/s 진동 인터록']), ('전력 사용량', False, 1, ())])]
    d['provenance'] = [{'variable': 'order_penalty_per_h', 'name': '납기 지연 시 시간당 보상', 'value': 120, 'source': 'sys:erp', 'how': 'ERP 계약 조건 (지연 시 시간당 보상 · 고객 등급)'},
                       {'variable': 'hours_at_next_window', 'name': '이번 예정된 정비 시간에 닿을 때의 운전시간 (h)', 'value': 1509.0, 'source': 'sys:cmms', 'how': 'CMMS 정기 정비 계획 · 운전시간 계수기 (예정된 정비 시간까지의 운전시간 · 인원 · 정비 키트 재고)'},
                       {'variable': 'pattern', 'name': '경보 패턴', 'value': 'COOLER_DEGRADATION', 'source': 'sys:cep', 'how': '경보 · 진단에서 이미 정해진 값'}]
    monkeypatch.setitem(S.DEC, 'DEC-COOL', d)
    p = panel('승인', width=1366); S.opened(p, p.w, 'T_agent', 'data')
    sheet = 'dialog.sheet[open]'
    spill = p.evaluate("s => [...document.querySelectorAll(s + ' .table-container')].filter(n => n.offsetParent && n.scrollWidth > n.clientWidth + 1).length", sheet)
    t = text(p, sheet)
    assert spill == 0 and '정비 키트 재고)' in t, spill
    assert t.count(quote.strip()) == 1 and t.count('HM-8.5 (위와 같은 절)') == 2, t
    names = p.evaluate("s => [...document.querySelectorAll(s + ' .cr-effects tr')].map(r => r.innerText.replace(/\\s+/g, ' ').trim())", sheet)
    assert len(names) == 5 and names[0].startswith('좋아짐 인터록 여유 ↑') and names[1].startswith('나빠짐 전력 사용량 ↑') and all(n.startswith('조건에 따라') for n in names[2:]), names
    assert '납기 지연 위약금' in t and '보상' not in t and '센서 경보 감지기' in t, t[:600]


def test_사람이_단추로_연_정기_정비의_경보를_센서_감지기가_냈다고_하지_않는다(panel, monkeypatch):
    d = copy.deepcopy(S.DEC['DEC-PM']); d['provenance'] = [{'variable': 'pattern', 'name': '경보 패턴', 'value': 'PM_DUE', 'source': 'sys:cep', 'how': '경보 · 진단에서 이미 정해진 값'}]
    monkeypatch.setitem(S.DEC, 'DEC-PM', d)
    w = Panel('정비승인')
    alert = next(r['value'] for r in w.view['instance']['variables_data'] if r['key'] == 'alert')
    alert['evidence'].update(trigger='결함 시뮬레이션의 [정기 정비 시작]', requested_by='담당자', requested_user='user:me')
    p = panel(w); S.opened(p, w, 'T_agent', 'data'); t = text(p, 'dialog.sheet[open]')
    assert '센서 경보 감지기' not in t and '결함 시뮬레이션의 [정기 정비 시작]을 눌러 열었습니다' in t, t[:400]


# ---------------------------------------------------------------- 후보의 근거 판
def test_조건을_계산하지_못했다는_말은_한_번만_하고_바꾼_안의_절차가_바꾸기_전_문서의_것임을_밝힌다(browser, panel):
    o = {**FAN, 'steps': [{'text': '팬 속도를 100 %로 올린다.', 'manual': {'ref': 'HM-8.5'}}], 'reviewed_choice': {'reference_name': '팬 최대 운전', 'reference_actions': []},
         'tradeoffEvaluation': [{**e, **_edges('skill:fan', 'sv:fan-speed', f'msr:{i}'), 'status': 'UNKNOWN' if e['conditional'] else 'TRUE',
                                 'checks': [{'status': 'UNKNOWN', 'description': c, 'error': '조건이 글로만 적혀 있어 맞는지 계산하지 못했습니다'} for c in e['conds']]} for i, e in enumerate(FAN['gains'] + FAN['losses'])]}
    p = panel('승인')
    got = p.evaluate("o => { const n = document.createElement('div'); n.innerHTML = hydCards.optionDetail(o, { decision: { options: [o], facts: {} } }); document.body.append(n); return n.innerText.replace(/\\s+/g, ' '); }", o)
    assert got.count('계산하지 못했습니다') == 1 and '진동 2.0 mm/s 이상이면 진동 인터록' in got and '문서의 절차 (값을 바꾸기 전)' in got, got
    for k in ('인터록 여유 ↑', '전력 사용량 ↑', '작동유 잔여 수명 ↑(유온 60 ℃ 이상에서 크게)'):      # 승인 판의 후보 표와 같은 목록 · 같은 말
        assert k in got, (k, got)


# ---------------------------------------------------------------- 사람이 적거나 확인하는 판
VIEW = {'instance': {'variables_data': [{'key': 'alert', 'value': {}}], 'variable_sources': {k: {'kind': 'input'} for k in ('asset', 'alert', 'pattern', 'incident')}}, 'definition': {'forms': {'s': {'fields_json': [
    {'key': 'sender_decision', 'text': '인계자 검토', 'type': 'select', 'items': [{'approve': '인수자에게 전달'}, {'revise': '보완 요청'}]}]}}}}
READ = r"out(hydTaskDetail.reading(DATA.values, DATA.view).replace(/<[^>]+>/g, '|').replace(/\|+/g, '|').replace(/&gt;/g, '>'))"


def test_경보를_검토하는_카드에_무엇이_얼마였는지와_누가_기준_이탈로_봤는지가_있다():
    alert = {'source': 'human_input', 'pattern': 'OIL_ANALYSIS', 'enteredBy': {'name': '담당자'}, 'evidence': {'item': 'tan', 'item_name': '산가 TAN', 'unit': 'mgKOH/g', 'value': 0.1, 'out_of_spec': True, 'memo': '냄새가 남'}}
    got = run(FILES, "UI.patterns = { OIL_ANALYSIS: '오일 분석 기준 이탈 (사람 입력)' }; " + READ, {'view': VIEW, 'values': {'asset': 'HYD-02', 'alert': alert, 'pattern': 'OIL_ANALYSIS', 'incident': 'INC-1'}})
    assert '|측정값|산가 TAN 0.1 mgKOH/g|' in got and '|기준 이탈 여부|담당자가 「기준 이탈」로 골랐습니다|' in got and '|메모|냄새가 남|' in got, got
    assert got.count('오일 분석 기준 이탈') == 1 and 'INC-1' not in got and '|기준|' not in got, got      # 경보가 싣지 않은 기준을 지어내지 않는다
    alert['evidence'].update(item_name='청정도 (NAS · ISO 4406)', unit='등급', value='18/16/13', criterion='ISO 4406 등급이 2단계 나빠졌으면 기준 이탈')      # 등급은 수가 아니라 글로 온다
    got = run(FILES, "UI.patterns = {}; " + READ, {'view': VIEW, 'values': {'alert': alert}})
    assert '|측정값|청정도 (NAS · ISO 4406) 18/16/13|기준|ISO 4406 등급이 2단계 나빠졌으면 기준 이탈|' in got, got


def test_센서_경보를_검토하는_카드에는_그때_값과_경보_조건이_있다():
    alert = {'source': 'detector', 'pattern': 'FAN_VIBRATION', 'evidence': {'values': {'VS1': 1.31}, 'definition': {'rule': 'VS1 > 1.2 and slope(VS1) > 0'}}}
    got = run(FILES, "UI.patterns = { FAN_VIBRATION: '팬 진동 상승' }; " + READ, {'view': VIEW, 'values': {'alert': alert, 'pattern': 'FAN_VIBRATION'}})
    assert '|그때 값|진동 1.31 mm/s|' in got and '|경보 조건|진동 > 1.2 mm/s 그리고 진동 오르는 중|' in got, got


def test_앞사람이_고른_것은_양식에_적힌_말로_보인다():
    got = run(FILES, READ, {'view': VIEW, 'values': {'sender_decision': 'approve'}})
    assert '|인계자 검토|인수자에게 전달|' in got and 'approve' not in got, got


def test_확인하는_말은_예_아니요가_아니라_표시하는_칸이고_표시한_대로_보낸다(panel):
    """「설비 조치·발주·정비 완료가 아닌 인계 확인입니다」는 묻는 말이 아닌데 예 · 아니요를 고르게 했고, 「아니요」를 내면 화면에 없는 「확인란에 표시하세요」라고 했다."""
    w = Panel('인계검토')
    v = w.view; d = v['definition'] = copy.deepcopy(v['definition'])
    form = next(f for f in d['forms'].values() if any(x['key'] == 'communication_only' for x in f['fields_json']))
    task = next(x for x in v['workitems'] if x['status'] == 'IN_PROGRESS')
    d['forms'][str(task['tool']).split(':')[-1]] = {**form, 'fields_json': form['fields_json'] + [{'key': 'ready', 'text': '다음 교대가 준비됐나요?', 'type': 'boolean'}]}
    p = panel(w)
    kinds = p.evaluate("() => [...document.querySelectorAll('#todoPanel [id^=tdField]')].map(n => n.type)")
    assert kinds == ['select-one', 'textarea', 'checkbox', 'select-one'], kinds      # 묻는 말은 그대로 예 · 아니요를 고른다
    p.select_option('#tdField0', 'confirm'); p.fill('#tdField1', '받았습니다'); p.check('#tdField2'); p.select_option('#tdField3', 'false')
    p.click('#tdDone'); p.wait_for_timeout(600)
    sent = json.loads(next(body for api, body in w.sent if api.endswith('/submit')))['output']
    assert sent == {'receiver_decision': 'confirm', 'receiver_notes': '받았습니다', 'communication_only': True, 'ready': False}, sent


def test_처리_건_값에_영문_칸_이름이나_같은_사람을_두_번_적지_않는다(panel):
    w = Panel('정상')
    rows = w.view['instance']['variables_data']
    for k, x in (('approved_by_name', '담당자'), ('approved_role_name', '운전원')):
        rows[:] = [r for r in rows if r['key'] != k] + [{'key': k, 'name': k, 'value': x}]
    p = panel(w)
    read = "() => { const n = document.createElement('div'); n.innerHTML = hydInstances.valuesPane(hydInstances.I.view, UI.valuesOf(hydInstances.I.view.instance)); return [...n.querySelectorAll('.io-name')].map(x => x.textContent); }"
    names = p.evaluate(read)
    assert not [n for n in names if re.search(r'[a-z]{3,}', n)] and names.count('승인자') == 1 and '승인자 이름' not in names and '승인 역할 이름' not in names, names
    p.evaluate("() => { hydInstances.I.view.instance.variables_data.find(r => r.key === 'approved_role_name').value = '야간 조장'; }")      # 이름이 역할과 다르면 따로 보인다 — 그 칸 이름도 우리말이다
    names = p.evaluate(read)
    assert '승인 역할 이름' in names and not [n for n in names if re.search(r'[a-z]{3,}', n)], names


# ---------------------------------------------------------------- 저장된 AI 글과 지금 값
@pytest.mark.parametrize('scene, step, kinds, said, fold', [
    ('승인', 'T_agent', ['values_differ', 'reads_unchecked'], 'AI가 쓴 글에 지금 값과 다른 곳이 있습니다. 이 카드는 지금 값으로 계산했습니다.', '다른 곳 2건 보기'),
    ('인계검토', 'A1', ['reads_differ'], 'AI가 쓴 글에 지금 값과 다른 곳이 있습니다.', '다른 곳 1건 보기'),      # 이 카드는 AI가 쓴 인계안 그 자체다 — 지금 값으로 계산했다고 하지 않는다
    ('승인', 'T_agent', ['reads_unchecked'], 'AI가 쓴 글의 값이 지금도 같은지 확인하지 못한 곳이 있습니다.', '확인하지 못한 곳 1건 보기'),
], ids=['다른 곳을 찾은 승인 카드', 'AI 글을 읽는 카드', '견주지 못한 것뿐'])
def test_이미_찾은_다른_값을_다를_수_있다고_흐리지_않고_카드의_값이_언제_것인지_말한다(panel, scene, step, kinds, said, fold):
    w = Panel(scene); pid = w.view['instance']['proc_inst_id']
    at = next(e['timestamp'] for e in reversed(w.view['events']) if e['todo_id'] == f'{pid}#{step}')
    w.view['events'] = [e for e in w.view['events'] if (e.get('data') or {}).get('type') != 'notice'] + [{'id': 'ev-n', 'job_id': 'n9', 'todo_id': f'{pid}#{step}', 'proc_inst_id': pid, 'crew_type': 'agent', 'event_type': 'task_working',
        'timestamp': at, 'data': {'type': 'notice', 'kind': 'replay', 'content': 'x', 'parts': [{'kind': k, 'text': f'{k} 한 줄'} for k in kinds]}}]
    p = panel(w)
    assert p.locator('#todoPanel .turn-notice').first.inner_text().strip() == said and p.locator('#todoPanel .turn-notice + details > summary').inner_text().strip() == fold


def test_승인하기_전의_카드는_정비의_때를_즉시라고_부르지_않는다(panel):
    """서버가 주는 정비 시점의 이름은 「즉시 (지금 정지하고 시행)」이다. 문서의 절 제목(「즉시 완화」)은 원문이라 그대로다."""
    p = panel('정비승인'); p.click('#tdMore'); p.locator('input[name=hopt]').nth(1).check(); p.wait_for_timeout(300)
    seen = p.evaluate("() => { const n = document.querySelector('#todoPanel').cloneNode(true); n.querySelectorAll('pre, .raw').forEach(x => x.remove()); return n.textContent; }")
    assert '즉시' not in seen and '정비 시점 지금 바로 (설비를 세우고)' in seen and '설비를 세우고 하는 정비, 시기는 지금 바로' in seen, seen[:900]
