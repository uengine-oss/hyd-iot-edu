"""설비 화면 · 홈 · 업무 시스템 기록 · 오일 분석 입력 — 값과 상태를 오해 없이 읽는가. 대역 세상(world)은 test_www_app.py 의 것을 쓴다.
결함을 넣고 되돌리는 시험은 설비 값을 지어내지 않고 실제 가상 설비(ot/plant-sim plant.Plant)를 돌려 얻는다(live_plant)."""
import json

import pytest

import test_www_app as app_world
from hydcommon import plant_model
from plantsim import plant as sim
from procsvc import human_alert, scenario_buttons
from test_www_app import browser, served, world  # noqa: F401  (픽스처)


def test_유온_경보_기준은_감지기에서_읽고_못_읽었으면_못_읽었다고_말한다(world):  # noqa: F811
    """눈금 막대 · 회로 · 홈이 화면에 적힌 55를 썼다. 지식에서 기준을 60으로 바꾸면 감지는 60으로 하면서 화면은 56 ℃를 빨갛게 보였다."""
    w, page = world, world.page
    w.catalog['applied']['catalog']['COOLER_DEGRADATION']['condition'] = 'CE < 70.0 and TS1 > 60.0'
    w.units['HYD-01'] = app_world.unit('HYD-01', ts1=57.0, health=0.55)
    page.goto(w.base + '/index.html#/trends')
    page.wait_for_function("(document.querySelector(\"#monUnits [data-asset='HYD-01'] [data-f='hot']\") || {}).textContent === '경보 60'", timeout=8000)
    clash = page.evaluate("[...document.querySelectorAll('#monUnits .gauge-scale')].map(s => { const [, a, b] = [...s.children].map(n => n.getBoundingClientRect()); return a.right <= b.left + 1; })")
    assert all(clash), clash                                                                          # 두 기준이 가까워도 「경보 60」과 「정지 65」가 겹치지 않는다
    page.goto(w.base + '/index.html#/main')
    page.wait_for_function("document.querySelectorAll('#mainStages > .stat')[1]?.innerText.includes('경보 기준 60 ℃')", timeout=8000)
    assert page.locator('#mainStages > .stat').nth(1).locator('.stat-value').inner_text().startswith('0')      # 57 ℃는 60 아래다
    w.catalog = None                                                                                  # 감지기가 답하지 않는다
    page.goto(w.base + '/index.html#/trends')
    page.wait_for_function("document.querySelector('#trendsNotice').innerText.includes('감지기의 경보 기준을 읽지 못했습니다')", timeout=25000)      # 감지기처럼 15초마다 다시 읽는다
    assert page.eval_on_selector_all("#monUnits [data-f='hot']", 'ns => ns.map(n => n.textContent)') == ['', '', '']


def test_결함이_걸린_채_유온이_오르는_중이면_다시_하라고_하지_않는다(world):  # noqa: F811
    """결함이 다 들어간 뒤에도 기름은 천천히 데워진다. 그동안 감지기는 조용해서, 곧 경보가 날 참인데 「다시 하려면 [쿨러 복구]를 누르고…」가 떠 학생이 되돌려 버렸다."""
    w, page = world, world.page
    app_world.lab_world(w)
    w.units['HYD-01'] = app_world.unit('HYD-01', ts1=49.0, health=0.55)
    page.goto(w.base + '/index.html#/scenario')
    page.wait_for_selector("#units .unit[data-asset='HYD-01'] button[data-act='degrade']")
    guide = page.locator("#units .unit[data-asset='HYD-01'] .repeat-guide")
    seen = []
    for i in range(8):
        w.units['HYD-01'] = app_world.unit('HYD-01', ts1=49.0 + i * .4, health=0.55); page.wait_for_timeout(1000); seen.append(guide.inner_text())
    assert all('쿨러 복구' not in s for s in seen[4:]) and '유온이 오르는 중입니다' in seen[-1], seen
    page.wait_for_function("document.querySelector(\"#units .unit[data-asset='HYD-01'] .repeat-guide\").textContent.includes('쿨러 복구')", timeout=9000)      # 더 오르지 않으면 그때 말한다


def test_보호_정지로_선_설비_카드는_무엇을_눌러야_다시_도는지_말한다(world):  # noqa: F811
    """2026-12-23 포털 점검: 보호 정지한 설비는 [쿨러 복구]를 눌러도 서 있고, 서 있는 동안에는 결함을 넣어도 유온이 오르지 않아 경보가 나지 않는다. 카드는 아무 말이 없었다."""
    w, page = world, world.page
    app_world.lab_world(w)
    for asset in ('HYD-01', 'HYD-02'):
        w.units[asset] = app_world.unit(asset, ts1=35.0, health=1.0); w.units[asset]['status']['state'] = 'TRIP'
    page.goto(w.base + '/index.html#/scenario')
    guides = lambda: page.eval_on_selector_all('#units .unit', "ns => ns.map(n => n.querySelector('.repeat-guide').innerText.trim())")      # noqa: E731
    page.wait_for_function("document.querySelector(\"#units .unit[data-asset='HYD-01'] .repeat-guide\")?.textContent.includes('[설비 초기화]')", timeout=9000)
    first, second, third = guides()
    assert first == second == '보호 정지로 설비가 서 있습니다. 화면 위 「…」의 [설비 초기화]를 누르면 다시 돕니다.' and third == '', guides()
    w.units['HYD-01'] = app_world.unit('HYD-01', ts1=48.0, health=1.0)
    page.wait_for_function("document.querySelector(\"#units .unit[data-asset='HYD-01'] .repeat-guide\").textContent === ''", timeout=9000)


def test_앞_건이_열려_있을_때_또_울린_경보는_새_처리_건을_기다리지_않고_그_건을_가리킨다(world):  # noqa: F811
    """같은 경보가 또 울리면 서버는 새 건을 열지 않고 열려 있는 건에 때를 적는다(repeats). 과정 판은 새 경보 번호의 사건만 찾아 「처리 건이 열리기를 기다리는 중」에 끝없이 머물렀다."""
    w, page = world, world.page
    app_world.lab_world(w)
    inc = {'id': 'INC-1', 'asset': 'HYD-01', 'pattern': 'COOLER_DEGRADATION', 'alertId': 'ALT-1', 'state': 'AWAITING_APPROVAL', 'terminal': False, 'created': '2026-01-01T00:00:00Z', 'repeats': None}
    w.incidents = [inc]
    page.goto(w.base + '/index.html#/scenario')
    page.wait_for_selector("#units .unit[data-asset='HYD-01'] button[data-act='degrade']")
    page.click("#units .unit[data-asset='HYD-01'] button[data-act='degrade']")
    w.units['HYD-01'] = app_world.unit('HYD-01', ts1=57.0, health=0.55); w.phase, w.alert = 'RAISED', 'ALT-2'
    app_world.wait_step(page, 'case', 'run'); page.wait_for_timeout(2500)
    assert app_world.steps(page)[-1] == ['case', 'run']                      # 아직 그 건에 적히지 않았다
    inc['repeats'] = {'count': 1, 'last_at': '2026-01-01T00:05:00Z', 'times': ['2026-01-01T00:05:00Z'], 'alerts': ['ALT-2']}
    app_world.wait_step(page, 'case', 'ok')
    assert '이미 열려 있는 처리 건에 「또 울림」으로 적었습니다' in page.inner_text('#labFollow')


def test_설비가_거절한_명령을_반려라고_부르지_않는다(world):  # noqa: F811
    w, page = world, world.page
    app_world.lab_world(w)
    page.goto(w.base + '/index.html#/scenario')
    page.wait_for_selector("#units .unit[data-asset='HYD-01'] button[data-act='degrade']")
    page.route('**/svc/plant-sim/api/manual', lambda r: r.fulfill(status=200, content_type='application/json', body=json.dumps({'result': 'REJECTED', 'reason_text': '보호 정지 상태입니다'})))
    page.locator("#units .unit[data-asset='HYD-01'] .lab-field > summary").click(); page.locator("#units .unit[data-asset='HYD-01'] button[data-act='fan']").click()
    page.wait_for_function("document.querySelector('#scenarioMsg').innerText.includes('수동 팬 80 %')", timeout=8000)
    said = page.inner_text('#scenarioMsg')
    assert '거절' in said and '반려' not in said and '보호 정지 상태입니다' in said, said


def test_업무_시스템_기록은_상태를_화면_이름으로_보이고_여섯_줄_뒤도_펼쳐_볼_수_있다(world):  # noqa: F811
    """「승인됨 → 발주」 · 「배정됨」은 업무 DB의 글이라 누가 승인했고 무엇이 배정됐다는 것인지 알 수 없었고, 「지금 기록」은 여섯 줄 뒤를 볼 길이 없었다. DB 값은 바꾸지 않는다."""
    w, page = world, world.page
    orders = [{'id': f'WO-{i}', 'asset': 'HYD-01', 'task': '쿨러 점검', 'status': '배정됨', 'window_label': '일정 미정'} for i in range(9)]
    pr = {'id': 'PR-1', 'qty': 6, 'part': '펌프 축 씰 키트', 'status': '승인됨 → 발주', 'supplier': 'sup:a', 'supplier_name': 'A정밀', 'expected_at': '2026-01-05T00:00:00Z', 'created_at': '2026-01-01T00:00:00Z'}
    w.extra = {'/svc/enterprise-sim/api/state': {'mes': {'orders': []}, 'cmms': {'work_orders': orders}, 'erp': {'purchase_requests': [pr], 'goods_receipts': []}},
               '/svc/enterprise-sim/api/transactions': [{'id': 'TX-1', 't': '2026-01-01T00:01:00Z', 'system': 'sys:erp', 'skill': 'skill:procure-part', 'ref': 'PR-1', 'detail': 'x', 'asset': 'HYD-03', 'option': None, 'decision': None, 'by': 'user:me', 'compensates': None, 'before': None, 'after': pr}],
               '/svc/process/api/decisions': []}
    page.goto(w.base + '/index.html#/process')
    page.wait_for_selector('#txList details.tx')
    page.locator('#txList details.tx > summary').first.click()
    head = page.eval_on_selector_all('#txList .tx-body thead th', 'ns => ns.map(n => n.textContent)')
    rows = {k: v for k, v in page.eval_on_selector_all('#txList .tx-body tbody tr', 'rs => rs.map(r => [r.children[0].textContent, r.children[1].textContent])')}
    assert len(head) == 2 and rows['상태'] == '발주함 · 입고 대기' and rows['공급사'] == 'A정밀' and 'sup:a' not in rows.values(), (head, rows)      # 새로 만든 기록에 「–」로 찬 「변경 전」 칸이 없다
    page.click('#bzTabs [data-bz-view="now"]')
    text = page.inner_text('#sysBoards')
    assert '접수됨' in text and '배정됨' not in text and '승인됨' not in text and '아직 기록이 없습니다' in text
    assert page.locator('#sysBoards tr', has_text='WO-').count() == 6
    page.locator('#sysBoards [data-bz-more="정비 관리"]').click()
    assert page.locator('#sysBoards tr', has_text='WO-').count() == 9 and page.locator('#sysBoards [data-bz-more]').count() == 0


@pytest.mark.parametrize('ready', [False, True], ids=['읽는 중', '읽기 실패'])
def test_홈은_아직_읽지_않은_것과_읽지_못한_것을_가른다(world, ready):  # noqa: F811
    """포털을 처음 연 순간(첫 응답 전)에 「2 고장 내기」가 빨간 「읽기 실패」였다."""
    w, page = world, world.page
    held = []
    page.route('**/svc/plant-sim/api/state', (lambda r: r.fulfill(status=503, content_type='application/json', body='{"detail": "설비 시뮬레이터가 응답하지 않습니다"}')) if ready else (lambda r: held.append(r)))
    page.goto(w.base + '/index.html#/main')
    page.wait_for_function("document.querySelectorAll('#mainStages > .stat').length === 4", timeout=8000); page.wait_for_timeout(1500)
    card = page.locator('#mainStages > .stat').nth(1)
    assert ('읽기 실패' in card.inner_text()) is ready, card.inner_text()
    assert ('연결 끊김' in page.locator('#mLive').text_content()) is ready


def live_plant(w, step=2.0):
    """HYD-01 을 실제 가상 설비로: 화면이 설비 상태를 한 번 읽을 때마다 step 초가 흐르고(20배속), 두 단추는 서버가 보내는 것과 같은 결함(scenario_buttons.A_BUTTONS)을 그 설비에 넣는다.
    감지기는 쿨러 성능 저하의 조건(유온 55 초과 · 냉각 효율 70 미만 · 오르는 중 → 해제는 52 미만)을 그 값으로 본다. 돌려주는 것은 그 설비와, 화면이 누른 단추의 목록이다."""
    p, pressed, last = sim.Plant(20.0), [], {'ts1': 48.0}

    def state(route):
        p.tick(step)
        units, u = p.snapshot()['units'], p.units['HYD-01'].state
        if w.phase == 'IDLE' and u.ts1 > 55 and u.ce < 70 and u.ts1 > last['ts1']:
            w.phase, w.alert = 'RAISED', f'ALT-{len(pressed)}'
            w.incidents = [{'id': f'INC-{len(pressed)}', 'asset': 'HYD-01', 'pattern': 'COOLER_DEGRADATION', 'alertId': w.alert, 'state': 'AWAITING_APPROVAL', 'terminal': False, 'created': '2026-01-01T00:00:00Z'}] + w.incidents
        elif w.phase == 'RAISED' and u.ts1 < 52:
            w.phase, w.alert = 'IDLE', None
        last['ts1'] = u.ts1
        route.fulfill(json={'time_scale': 20.0, 'sim_t': p.sim_t, 'units': units})

    def press(route):
        act = route.request.url.rsplit('/', 1)[1]; spec = scenario_buttons.A_BUTTONS[act]; pressed.append(act)
        f = dict(spec['fault']); p.inject('HYD-01', f.pop('type'), **f)
        route.fulfill(json={'ok': True, 'button': spec['button'], 'at': '2026-01-01T00:00:00Z', 'instance': None})
    w.page.route('**/svc/plant-sim/api/state', state); w.page.route('**/svc/process/api/scenario/A/*', press)
    return p, pressed


CARD = "#units .unit[data-asset='HYD-01']"


def wait_long(page, key, state):
    page.wait_for_function("([k, s]) => document.querySelector(`#labFollow .lv-step[data-step='${k}']`)?.classList.contains(s)", arg=[key, state], timeout=90000)      # 설비가 실제로 데워지는 동안


def write(p, source='HITL', **writes):
    from hydcommon.timeutil import now_iso
    import datetime as dt
    later = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=5)).isoformat()
    r = p.command('HYD-01', {'cmdId': f'CMD-{source}-{now_iso()}', 'expiresAt': later, 'writes': [{'res': k, 'v': v} for k, v in writes.items()]}, source=source)
    assert r.result == 'DONE', r


def test_정상으로_끝낸_뒤에는_쿨러를_되돌리기_전까지_결함을_다시_넣을_수_없고_되돌리면_다시_경보까지_간다(world):  # noqa: F811
    """2026-12-23 화면 검토 1-1: 팬을 올려 「정상」으로 끝낸 학생이 [쿨러 열화 주입]을 또 누르면, 쿨러 성능은 이미 55 %라 더 떨어지지 않고 유온은 내려가는데 화면은 「유온이 오르는 중」으로 끝없이 돌았다.
    단추가 꺼져 까닭(쿨러가 고장 난 채)과 할 일([쿨러 복구])을 말하고, 되돌리는 동안에도 꺼져 있다가, 다 되돌아오면 켜져 눌렀을 때 실제로 경보와 처리 건까지 간다."""
    w, page = world, world.page
    app_world.lab_world(w); p, pressed = live_plant(w, step=3.0)
    page.goto(w.base + '/index.html#/scenario')
    degrade = page.locator(f"{CARD} button[data-act='degrade']")
    degrade.click()
    wait_long(page, 'case', 'ok')      # 처음에는 경보와 처리 건까지 간다
    write(p, FanSpeedSP=100)                      # 승인한 조치: 팬 최대 운전
    page.wait_for_function("state.det.assets['HYD-01'].patterns.COOLER_DEGRADATION.phase === 'IDLE'", timeout=60000)
    w.incidents[0].update(terminal=True, state='CLOSED')
    page.wait_for_function("c => document.querySelector(c + ' .repeat-guide').innerText.includes('쿨러는 고장 난 채입니다(쿨러 성능 55 %)')", arg=CARD, timeout=20000)
    assert page.locator(f'{CARD} header').inner_text().split() == ['HYD-01', '운전', '중']      # 상태는 멀쩡해 보인다 — 그래서 안내가 필요하다
    assert '[쿨러 복구]를 먼저 누르세요' in page.inner_text(f'{CARD} .repeat-guide') and degrade.get_attribute('aria-disabled') == 'true'
    degrade.click(force=True)
    page.wait_for_function("document.querySelector('#scenarioMsg').innerText.includes('[쿨러 열화 주입]을 지금 누를 수 없습니다')", timeout=5000)
    assert pressed == ['degrade'], pressed      # 눌러도 설비에 닿지 않는다
    page.locator(f"{CARD} button[data-act='restore']").click()
    page.wait_for_function("c => document.querySelector(c + ' .repeat-guide').innerText.includes('쿨러를 되돌리는 중입니다')", arg=CARD, timeout=8000)
    page.wait_for_function("c => !document.querySelector(c + \" button[data-act='degrade']\").hasAttribute('aria-disabled')", arg=CARD, timeout=60000)
    assert p.units['HYD-01'].state.cooler_health > 0.999 and page.inner_text(f'{CARD} .repeat-guide') == ''
    degrade.click()
    wait_long(page, 'case', 'ok')
    assert pressed == ['degrade', 'restore', 'degrade'] and w.incidents[0]['alertId'] == 'ALT-3'


def test_팬을_올려_둔_설비에서는_넣기_전에_경보가_나지_않는다고_말하고_넣으면_유온이_멈춘_것을_말하며_기다리기를_멈춘다(world):  # noqa: F811
    """현장 패널의 [팬 80 %]를 누르고 결함을 넣으면 유온은 54.8 ℃에서 멈춰 경보 조건 55 ℃에 닿지 못한다. 넣을 수는 있지만(미리 식혀 두면 경보가 안 난다는 것도 볼 수 있는 일이다) 그 사실을 누르기 전에
    말하고, 넣은 뒤에는 오르지 않는 유온을 「오르는 중」이라고 하지 않으며 끝없이 기다리지 않는다."""
    w, page = world, world.page
    app_world.lab_world(w); p, pressed = live_plant(w, step=4.0)
    write(p, 'LOCAL', FanSpeedSP=80)
    page.goto(w.base + '/index.html#/scenario')
    page.wait_for_function("c => (document.querySelector(c + ' .repeat-guide') || {}).innerText?.includes('경보 조건 55 ℃를 넘지 않습니다(팬 속도 80 %, 펌프 부하 90 %)')", arg=CARD, timeout=15000)
    assert '54.8 ℃쯤에서 멈춰' in page.inner_text(f'{CARD} .repeat-guide')
    page.locator(f"{CARD} button[data-act='degrade']").click()
    wait_long(page, 'rise', 'fail')
    said = page.inner_text('#labFollow')
    assert '유온이 경보 조건까지 오르지 않습니다' in said and '54.8 ℃쯤에서 멈춰 경보 조건 55 ℃를 넘지 않습니다' in said and '[쿨러 복구]' in said and '중' not in said.split('유온이 경보 조건까지')[1], said
    before = page.inner_html('#labFollow'); page.wait_for_timeout(2500)
    assert page.inner_html('#labFollow') == before and pressed == ['degrade'] and p.units['HYD-01'].state.ts1 < 55      # 걸린 시간이 더 돌지 않는다


def test_넣은_결함을_곧바로_되돌리면_경보를_기다리지_않는다고_말한다(world):  # noqa: F811
    w, page = world, world.page
    app_world.lab_world(w); live_plant(w)
    page.goto(w.base + '/index.html#/scenario')
    page.locator(f"{CARD} button[data-act='degrade']").click()
    app_world.wait_step(page, 'rise', 'run')
    page.locator(f"{CARD} button[data-act='restore']").click()
    wait_long(page, 'rise', 'fail')
    assert '쿨러를 되돌려 경보가 나지 않습니다' in page.inner_text('#labFollow')


def test_아직_차례가_오지_않은_단계는_하는_중이라고_하지_않는다(world):  # noqa: F811
    """결함을 넣자마자 「조건이 이어지는지 지켜보는 중」 · 「처리 건이 열리기를 기다리는 중」이 함께 떠, 이미 시작한 일로 읽혔다. 차례가 오면 그때 하는 일을 말한다."""
    w, page = world, world.page
    app_world.lab_world(w)
    page.goto(w.base + '/index.html#/scenario')
    page.locator(f"{CARD} button[data-act='degrade']").click()
    app_world.wait_step(page, 'inject', 'run')
    rows = lambda state: page.eval_on_selector_all(f'#labFollow .lv-step.{state} b', 'ns => ns.map(n => n.textContent)')      # noqa: E731
    assert rows('wait') == ['유온 상승', '이상 패턴 감지', '경보 발생', '처리 건 열림'] and rows('run') == ['결함을 넣는 중']
    w.units['HYD-01'] = app_world.unit('HYD-01', ts1=56.0, health=0.6, faults=['cooler_degradation']); w.phase = 'CANDIDATE'
    app_world.wait_step(page, 'alert', 'run')
    assert rows('run') == ['조건이 이어지는지 지켜보는 중'] and rows('wait') == ['처리 건 열림']


def test_화면이_말하는_유온의_멈추는_값은_설비_모형의_답과_같다(world):  # noqa: F811
    """app.js settleTs1 은 설비 모형(plant_model.steady_ts1)의 식을 화면에 옮긴 것이다 — 한쪽의 상수나 결함 세기만 바뀌면 여기서 실패한다."""
    page = world.page
    page.goto(world.base + '/index.html'); page.wait_for_function("typeof settleTs1 === 'function'")
    grid = [(load, leak, fan, health, pump) for load in (60, 70, 90, 100) for leak in (0.0, 0.15) for fan in (30, 60, 80, 100) for health in (0.43, 0.55, 1.0) for pump in 'AB']
    got = page.evaluate("grid => grid.map(([LoadSP, leak, FanSpeedSP, health, pump]) => settleTs1({ tags: { LoadSP, FanSpeedSP }, status: {}, disturbances: { leak, pump } }, health))", [list(g) for g in grid])
    want = [plant_model.steady_ts1(load, plant_model.effective_leak(leak, pump), fan, health, True) for load, leak, fan, health, pump in grid]
    assert got == pytest.approx(want, abs=1e-6)
    assert page.evaluate('PLANT_MODEL.health') == sim.SEVERITY['cooler_degradation']


# 그림의 부품 상자(화면 좌표) — 설비 회로 한 대와 홈 그림
CIRCUIT = """() => { const c = document.querySelector("#scada [data-asset='HYD-01']"), R = n => { const b = n.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom]; };
  const sensor = t => R([...c.querySelectorAll('.hc-sensor')].find(g => g.querySelector('text').textContent === t).querySelector('circle'));
  return { tank: R(c.querySelector('.hc-oil')), ps1: sensor('PS1'), ts1: sensor('TS1'), cooler: R(c.querySelector('g[data-part=ce] .hc-steel')),
    names: [...c.querySelectorAll('.hc-sensor')].map(g => { const t = g.querySelector('text').getBoundingClientRect(), o = g.querySelector('circle').getBoundingClientRect();
      return [g.querySelector('text').textContent, t.width > 0 && t.left >= o.left && t.right <= o.right, parseFloat(getComputedStyle(g.querySelector('text')).fontSize) * c.querySelector('svg').getScreenCTM().a]; }) }; }"""


def test_유온_센서는_설비_회로와_홈_그림에서_모두_쿨러로_들어가는_자리에_있다(world):  # noqa: F811
    """TS1 은 쿨러 입구 작동유의 온도다(thermal.py ts1 · 지식 지도의 센서 TS1 은 오일 쿨러에 붙어 있다). 홈은 탱크 안, 설비 회로는 펌프 바로 뒤에 그려 두 그림이 서로 다르고 둘 다 틀렸다."""
    w, page = world, world.page
    page.goto(w.base + '/index.html#/incidents'); page.wait_for_selector("#scada [data-asset='HYD-01'] svg"); page.wait_for_timeout(300)
    g = page.evaluate(CIRCUIT)
    assert g['tank'][2] < g['ps1'][0] and g['ps1'][2] < g['ts1'][0] and g['ts1'][2] < g['cooler'][0], g      # 탱크 → 토출 압력 → 유온 → 쿨러
    text = page.inner_text("#scada [data-asset='HYD-01']")
    assert '쿨러 입구 유온' in text and '탱크 온도' in text      # 두 온도의 이름이 다르다
    page.goto(w.base + '/index.html#/main'); page.wait_for_selector('#mainHero svg'); page.wait_for_timeout(300)
    ts1, oil, on = page.evaluate("""() => { const R = n => { const b = n.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom]; }, c = document.querySelector('#mTs1 circle'), p = document.querySelector('#mHotPipe');
      const at = p.getPointAtLength(p.getTotalLength()), svg = document.querySelector('#mainHero svg');
      return [R(c), R([...svg.querySelectorAll('rect')].find(r => r.getAttribute('fill') === 'url(#mOil)')), [Math.abs(at.x - c.cx.baseVal.value), at.y - c.cy.baseVal.value]]; }""")
    assert ts1[3] < oil[1] and on[0] < 1 and 0 < on[1] < 60, (ts1, oil, on)      # 탱크 밖, 쿨러로 들어가는 배관의 끝 바로 앞


def test_쿨러가_고장_나면_회로는_쿨러와_냉각_효율도_붉게_짚고_정상_설비는_짚지_않는다(world):  # noqa: F811
    """쿨러 고장 때 붉은 것이 유온뿐이라, 고장 난 곳의 「냉각 효율 46 %」가 정상 설비의 84 %와 같은 검은 글씨였다. 실시간 모니터링의 작은 값도 같다. 기준은 감지기의 조건에서 읽는다."""
    w, page = world, world.page
    w.units['HYD-01'] = app_world.unit('HYD-01', ts1=62.2, health=0.55); w.units['HYD-01']['tags'].update(CE=46.2, FS1=7.0, LoadSP=70.0)
    w.units['HYD-01']['status'].update(cmdId='CMD-1', result='DONE', source='HITL')
    w.catalog['applied']['catalog']['PUMP_LEAKAGE'] = {'condition': "PLC.state == 'RUN' and PS1 < 165.0 and FS1 < 8.0 and LoadSP >= 80.0"}
    page.goto(w.base + '/index.html#/incidents')
    page.wait_for_selector("#scada [data-asset='HYD-01'] .hc-glow.on")
    look = lambda: page.evaluate("""() => Object.fromEntries([...document.querySelectorAll('#scada .ucard')].map(c => [c.dataset.asset, { lit: [...c.querySelectorAll('.hc-glow')].filter(g => getComputedStyle(g).display !== 'none').map(g => g.dataset.part),
      ce: getComputedStyle(c.querySelector('svg .v-ce')).fill, edge: getComputedStyle(c.querySelector('g[data-part=ce] .hc-steel')).stroke, head: c.querySelector('.hc-mode').textContent }]))""")      # noqa: E731
    got = look()
    assert sorted(got['HYD-01']['lit']) == ['ce', 'ts1'] and got['HYD-02']['lit'] == [], got
    assert got['HYD-01']['ce'] != got['HYD-02']['ce'] and got['HYD-01']['edge'] != got['HYD-02']['edge'], got
    assert '최근 명령' not in got['HYD-01']['head']      # 무슨 명령인지 없는 「최근 명령 결과 완료」를 여기 두지 않는다
    page.evaluate("selectTab('trends')")
    page.wait_for_function("document.querySelector(\"#monUnits [data-asset='HYD-01'] dd[data-off]\")", timeout=8000)
    off = page.evaluate("[...document.querySelectorAll('#monUnits dd[data-off]')].map(d => [d.closest('[data-asset]').dataset.asset, d.previousElementSibling.textContent, d.title])")
    assert off == [['HYD-01', '냉각 효율', '「쿨러 성능 저하」 경보 조건: 70 % 미만']], off      # 부하를 낮춰 준 유량(7.0)은 고장이 아니다
    w.units['HYD-01'] = app_world.unit('HYD-01', ts1=40.0, health=0.55); w.units['HYD-01']['tags'].update(CE=46.2, PS1=155.0); w.units['HYD-01']['status']['state'] = 'TRIP'      # 서 있는 설비의 값은 재지 않는다
    page.wait_for_function("!document.querySelector('#monUnits dd[data-off]')", timeout=8000)


def test_폭_1024에서도_회로의_센서_이름이_원_안에_읽히고_재고_줄이_잘리지_않는다(world):  # noqa: F811
    w, page = world, world.page
    app_world.lab_world(w, C={'alert': False, 'facts': dict(app_world.SCEN_C['facts'], available=7, on_order=7, need_qty=0)})
    try:
        page.set_viewport_size({'width': 1024, 'height': 768})
        page.goto(w.base + '/index.html#/incidents'); page.wait_for_selector("#scada [data-asset='HYD-01'] svg"); page.wait_for_timeout(400)
        names = page.evaluate(CIRCUIT)['names']
        assert [n[0] for n in names] == ['PS1', 'TS1'] and all(inside and px >= 13 for _, inside, px in names), names
        page.evaluate("selectTab('scenario')"); page.wait_for_selector("#units .unit[data-asset='HYD-03'] .lab-fact")
        cut = page.evaluate("""() => [...document.querySelectorAll('#units .lab-fact')].flatMap(p => { const box = p.getBoundingClientRect(); return [...p.querySelectorAll('span')].filter(s => { const b = s.getBoundingClientRect(); return b.right > box.right + 1 || b.bottom > box.bottom + 1; }).map(s => s.textContent); })""")
        assert not cut and '(발주 중 7개 포함)' in page.inner_text("#units .unit[data-asset='HYD-03'] .lab-fact"), cut
    finally:
        page.set_viewport_size({'width': 1440, 'height': 900})


def test_현장_패널은_최근_명령이_누구의_것인지와_거절한_까닭을_우리말로_말하고_되돌리는_것을_결함이라_하지_않는다(world):  # noqa: F811
    """「최근 명령 결과 완료」는 무슨 명령인지 알 수 없었고, 거절의 까닭은 영문 코드(MODE_MISMATCH)였다. [쿨러 복구]를 누르면 「결함 진행 중: 복구」라고 했다."""
    w, page = world, world.page
    app_world.lab_world(w)
    w.units['HYD-01'] = app_world.unit('HYD-01', health=1.0, faults=['restore'])
    w.units['HYD-01']['status'].update(cmdId='CMD-1', result='REJECTED', source='HITL', reason='MODE_MISMATCH', reason_text='운전 모드 확인 필요')
    w.units['HYD-02'] = app_world.unit('HYD-02', faults=['restore'])
    page.goto(w.base + '/index.html#/scenario')
    page.locator(f'{CARD} .lab-field > summary').click()
    page.wait_for_function("c => document.querySelector(c + ' .ack').textContent === '거절: 운전 모드 확인 필요 (승인한 명령)'", arg=CARD, timeout=8000)
    assert '결함 진행 중' not in page.inner_text('#units') and '결함을 되돌리는 중' in page.inner_text("#units .unit[data-asset='HYD-02'] .fault")


def oil(w):
    page = w.page
    w.extra['/svc/process/api/human-alerts/form'] = human_alert.form()
    w.oil = {'raised': False, 'reason': '경보를 만들지 않았습니다'}
    page.goto(w.base + '/index.html#/oil'); page.wait_for_selector('#oilSend')
    page.evaluate("window.hydInbox.me = () => ({ id: 'user:me', name: '담당자', roles: [] }); window.dispatchEvent(new Event('hyd:me'))")
    page.wait_for_function("!document.querySelector('#oilSend').disabled")
    page.select_option('#oilAsset', 'HYD-02')
    return page


@pytest.mark.parametrize('item, value, out, odd', [
    ('water', '650', '1', '넘지 않는데 「예 (기준 이탈)」'), ('water', '2600', '0', '넘는데 「아니요 (기준 안)」'), ('water', '2600', '1', ''), ('water', '2500', '0', ''),
    ('tan', '0.1', '1', '이상 올랐을 수 없는데'), ('tan', '5', '0', '지난 분석이 3 mgKOH/g 이하였다면'), ('tan', '5', '1', ''), ('tan', '1.2', '0', ''),
    ('water', '', '1', ''), ('viscosity', '12', '0', ''),
])
def test_오일_분석_입력은_기준을_보이고_측정값과_고른_것이_어긋나면_보내기_전에_한_번_묻는다(world, item, value, out, odd):  # noqa: F811
    """산가 0.1을 「기준 이탈」로, 5를 「기준 안」으로 보내도 화면은 기준이 얼마인지도, 어긋난다는 것도 말하지 않았다. 고르는 것은 사람이라 막지는 않는다."""
    w, page = world, world.page
    oil(w); page.select_option('#oilItem', item)
    rule = next(i for i in human_alert.PATTERNS['OIL_ANALYSIS']['items'] if i['key'] == item)['criterion']
    assert rule['text'] in page.inner_text('#oilRule') and rule.get('note', '') in page.inner_text('#oilRule')
    if value:
        page.fill('#oilValue', value)
    page.check(f"input[name=oilOut][value='{out}']")
    assert (odd in page.inner_text('#oilOdd')) if odd else page.inner_text('#oilOdd') == '', page.inner_text('#oilOdd')
    page.click('#oilSend')
    if odd:
        ok = page.locator('dialog.confirm-dialog[open] button[value=ok]'); ok.wait_for(state='attached', timeout=5000)
        assert odd in page.inner_text('dialog.confirm-dialog[open] form') and w.sent_oil is None      # 아직 보내지 않았다
        ok.click()
    page.wait_for_selector('.oil-result[role=status]')
    assert w.sent_oil['out_of_spec'] is (out == '1') and w.sent_oil['value'] == (float(value) if value else None), w.sent_oil


def test_청정도는_등급_코드로_넣을_수_있고_항목을_바꾸면_앞_항목의_값과_고른_것이_남지_않는다(world):  # noqa: F811
    """청정도(ISO 4406)는 「18/16/13」처럼 쓰는 값인데 숫자 칸이라 넣지 못했다. 서버도 그 글을 그대로 받는다(test_human_alert.py)."""
    w, page = world, world.page
    oil(w); page.select_option('#oilItem', 'water'); page.fill('#oilValue', '900'); page.check("input[name=oilOut][value='0']")
    page.select_option('#oilItem', 'cleanliness')
    assert page.input_value('#oilValue') == '' and page.locator('input[name=oilOut]:checked').count() == 0
    page.fill('#oilValue', '18/16/13'); page.check("input[name=oilOut][value='0']"); page.click('#oilSend')
    page.wait_for_selector('.oil-result[role=status]')
    assert w.sent_oil['value'] == '18/16/13' and human_alert._value(human_alert.PATTERNS['OIL_ANALYSIS']['items'][2], w.sent_oil['value']) == '18/16/13'


def test_재고가_재주문점보다_모자란_수를_마이너스_재고로_읽히게_적지_않는다(world):  # noqa: F811
    """승인 카드의 「재주문점 대비 가용 재고 −2개」는 재고가 마이너스로 읽혔다. 업무 값(spare_gap = 가용 − 재주문점)은 그대로 두고 화면 말만 바꾼다."""
    page = world.page
    page.goto(world.base + '/index.html'); page.wait_for_function("window.hydWords && typeof UI === 'object'")
    assert page.evaluate("[-2, 0, 5].map(v => `${hydWords.fieldName('spare_gap')} ${UI.valueText('spare_gap', v)}`)") == ['재주문점과의 차이 2개 모자람', '재주문점과의 차이 없음', '재주문점과의 차이 5개 남음']
