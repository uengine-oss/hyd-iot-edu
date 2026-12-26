"""포털의 유압 설비 · 시스템 구성 화면(it/portal/www/app.js · oilInput.js · enterprise.js 의 업무 시스템 기록) — 실제 포털 파일을 이 PC 포트에 띄우고 실제 브라우저(Playwright Chromium)로 연다.
서비스(/svc/…)는 띄우지 않고 그 응답만 이 시험이 정한다(시스템 밖의 것) — 화면 코드는 고치지 않은 그대로 돈다.
 - 결함 주입 뒤의 과정(hydLive.follow)은 사실이 실제로 올 때만 다음 줄로 넘어간다(시간으로 넘기지 않는다). 다른 경보의 사건으로는 넘어가지 않는다.
 - 구조 그림은 부품 표(layers.js)의 부품을 모두 놓고, 응답 없는 부품을 그 이름으로 말하며, 선택 도구는 응답 없음으로 세지 않는다.
 - 추이의 기준선은 감지기의 조건식에서 읽는다(태그와 숫자를 바로 견주는 항만)."""
import json

import pytest
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from conftest import WWW, Served, open_screen


@pytest.fixture(scope='module')
def served():
    app = FastAPI()
    app.mount('/', StaticFiles(directory=WWW, html=True))
    s = Served(app)
    yield s
    s.close()


@pytest.fixture(scope='module')
def browser():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


# 설비 결함 주입의 범위 — 서버(scenario_buttons.fault_scope)가 상태에 싣는 그대로. 화면은 이 값으로 결함 카드를 그린다(손으로 적지 않는다)
FAULT = {'asset': 'HYD-01', 'fault': 'cooler_degradation', 'severity': 'moderate', 'pattern': 'COOLER_DEGRADATION',
         'buttons': {'degrade': '쿨러 열화 주입', 'restore': '쿨러 복구'}}


def unit(asset, ts1=48.0, health=1.0, faults=()):
    return {'tags': {'TS1': ts1, 'TS3': 39.0, 'CE': 84.0, 'CP': 8.1, 'PS1': 182.0, 'FS1': 9.0, 'VS1': 0.58, 'EPS1': 2.9, 'FanSpeedSP': 60.0, 'LoadSP': 90.0},
            'status': {'asset': asset, 'mode': 'REMOTE_AUTO', 'state': 'RUN', 'cooler_health': health, 'pump': 'A', 'cmdId': None, 'result': None, 'reason': None, 'trip_text': '–'},
            'faults': list(faults), 'disturbances': {'cooler_health': health, 'leak': 0.0, 'bearing_wear': 0.0}}


class World:
    """시험이 정하는 서비스 응답: 설비 상태 · 감지기 상태 · 사건 목록 · 서비스 응답 여부."""
    def __init__(self):
        self.units = {a: unit(a) for a in ('HYD-01', 'HYD-02', 'HYD-03')}
        self.phase, self.alert, self.incidents, self.down, self.extra = 'IDLE', None, [], set(), {}
        self.broker, self.left_out, self.asked = {'plant-sim', 'connect-ingest', 'cmd-gateway'}, [], []      # 자기 브로커에 붙었다고 답하는 서비스(가상 설비 = 공장 브로커, 나머지 = DMZ 브로커) · 감지기가 뺀 패턴 · 화면이 부른 주소
        self.legs = {'broker': True, 'dmz': True}      # DMZ 의 두 서비스가 DMZ 브로커에서 들었다고 답하는 공장 쪽 브리지의 다리 상태
        self.scen = {'scenarios': {}, 'presses': {}, 'fault': FAULT}      # 결함 시뮬레이션의 사건 상태(GET /api/scenario/status — 설비 결함 범위 포함)
        self.catalog = {'source': {'ready': True}, 'applied': {'names': {'COOLER_DEGRADATION': '쿨러 성능 저하'}, 'catalog': {'COOLER_DEGRADATION': {'condition': 'CE < 70.0 and TS1 > 55.0 and slope(TS1) > 0.0'}}}}
        self.conflict, self.oil, self.sent_oil = None, None, None      # 시작을 409 로 거절할 때의 응답 · 오일 분석 입력의 응답 · 화면이 보낸 입력

    def answer(self, route):
        req = route.request
        path = req.url.split('://', 1)[1].split('/', 1)[1].split('?')[0] if '/' in req.url.split('://', 1)[1] else ''
        path = '/' + path
        self.asked.append(req.url)
        send = lambda body, status=200: route.fulfill(status=status, content_type='application/json', body=json.dumps(body))
        if not path.startswith('/svc/'):
            return route.fulfill(status=200, body='') if ':' in req.url.split('://', 1)[1].split('/')[0] and not req.url.startswith(self.base) else route.continue_()
        service = path.split('/')[2]
        if path == '/svc/redpanda/v1/status/ready':                    # 포털이 넘기는 이벤트 저장(Redpanda)의 준비 상태(it/portal/nginx.conf)
            return send({'status': 'booting'} if service in self.down else {'status': 'ready'}, 503 if service in self.down else 200)
        if path.endswith('/healthz'):
            if service in self.down:
                return send({'detail': 'down'}, 503)
            body = {'ok': True}
            if service in ('plant-sim', 'connect-ingest', 'cmd-gateway'):
                body['mqtt'] = service in self.broker
            if service in ('connect-ingest', 'cmd-gateway'):          # hydcommon.mqtt.Link.health(behind_bridge) 의 꼴 — 붙지 못했으면 다리 상태를 모른다
                legs = self.legs if body['mqtt'] else {'broker': None, 'dmz': None}
                body.update(ot_bridge=all(v is True for v in legs.values()), ot_bridge_legs=legs)
                body['ok'] = body['mqtt'] and body['ot_bridge']
                return send(body, 200 if body['ok'] else 503)         # 서비스는 건강하지 않으면 503 으로 같은 본문을 낸다(hydcommon.service)
            if service == 'detector':
                body['patterns'] = {'ready': True, 'error': None, 'rejected': self.left_out}
            return send(body)
        if path == '/svc/plant-sim/api/state':
            return send({'time_scale': 20.0, 'sim_t': 100.0, 'units': self.units})
        if path == '/svc/detector/api/detector/state':
            pat = lambda a: {'COOLER_DEGRADATION': {'phase': self.phase if a == 'HYD-01' else 'IDLE', 'alert_id': self.alert if a == 'HYD-01' else None}}
            return send({'time_scale': 20.0, 'assets': {a: {'patterns': pat(a)} for a in self.units}})
        if path == '/svc/detector/api/detector/patterns':
            return send(self.catalog, 200 if self.catalog else 503)
        if path == '/svc/process/api/incidents':
            return send(self.incidents)
        if path == '/svc/process/api/scenario/status':
            return send(self.scen)
        if path.startswith('/svc/process/api/scenario/') and path.endswith('/start') and self.conflict:
            return send(self.conflict, 409)
        if path == '/svc/process/api/human-alerts' and req.method == 'POST':
            self.sent_oil = json.loads(req.post_data)
            return send(self.oil)
        if path == '/svc/process/api/scenario/A/degrade':
            return send({'at': '2026-01-01T00:00:00Z', 'button': '쿨러 열화 주입'})
        if path == '/svc/process/api/todolist':
            return send([])
        if path == '/svc/cmd-gateway/api/gateway/log':
            return send([])
        if path in self.extra:
            return send(self.extra[path])
        return send({'detail': 'Not Found'}, 404)


@pytest.fixture
def world(browser, served):
    w = World(); w.base = served.url
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.route('**/*', w.answer)
    w.page = page
    yield w
    page.close()


def steps(page):
    return page.eval_on_selector_all('#labFollow .lv-step', "ns => ns.map(n => [n.dataset.step, n.className.replace('lv-step ', '')])")


def wait_step(page, key, state):
    page.wait_for_function("([k, s]) => document.querySelector(`#labFollow .lv-step[data-step='${k}']`)?.classList.contains(s)", arg=[key, state], timeout=8000)


def test_결함_주입_뒤의_과정은_사실이_올_때만_다음_줄로_넘어간다(world):
    w, page = world, world.page
    page.goto(w.base + '/index.html#/scenario')
    page.wait_for_selector("#units .unit[data-asset='HYD-01'] button[data-act='degrade']")
    assert not page.is_visible('#labFollowPanel')                       # 누르기 전에는 과정 판이 없다
    page.click("#units .unit[data-asset='HYD-01'] button[data-act='degrade']")
    wait_step(page, 'inject', 'run')
    # 주입의 결과는 이 과정 칸이 말한다 — 카드 아래 한 줄로 「HYD-01 쿨러 열화 주입 · 담당자 · 시각」을 또 적지 않고, 조작 기록에만 남긴다(사용자 2026-11-20 「다 처리해줘」)
    page.wait_for_function("!document.querySelector('#scenarioMsg').textContent.includes('보내는 중')", timeout=8000)
    assert page.inner_text('#scenarioMsg').strip() == ''
    assert 'HYD-01 쿨러 열화 주입 · ' in page.text_content('#gwLog'), page.text_content('#gwLog')
    page.wait_for_timeout(3500)                                           # 사실이 없으면 시간이 지나도 넘어가지 않는다
    assert steps(page) == [['inject', 'run'], ['rise', 'wait'], ['detect', 'wait'], ['alert', 'wait'], ['case', 'wait']]
    w.units['HYD-01'] = unit('HYD-01', ts1=49.0, health=0.9, faults=['cooler_degradation'])
    wait_step(page, 'inject', 'ok'); wait_step(page, 'rise', 'run')
    page.wait_for_timeout(2500)
    assert steps(page)[1:] == [['rise', 'run'], ['detect', 'wait'], ['alert', 'wait'], ['case', 'wait']]      # 유온이 기준 아래면 그대로
    w.units['HYD-01'] = unit('HYD-01', ts1=56.2, health=0.6, faults=['cooler_degradation'])
    wait_step(page, 'rise', 'ok'); wait_step(page, 'detect', 'run')
    w.phase = 'CANDIDATE'
    wait_step(page, 'detect', 'ok'); wait_step(page, 'alert', 'run')
    w.phase, w.alert = 'RAISED', 'ALT-new'
    wait_step(page, 'alert', 'ok'); wait_step(page, 'case', 'run')
    # 다른 경보로 열린 사건(지난 것)으로는 「처리 건이 열렸습니다」가 되지 않는다
    w.incidents = [{'id': 'INC-old', 'asset': 'HYD-01', 'alertId': 'ALT-old', 'state': 'AWAITING_APPROVAL', 'terminal': False, 'created': '2026-01-01T00:00:00Z'}]
    page.wait_for_timeout(4500)
    assert steps(page)[-1] == ['case', 'run']
    w.incidents.append({'id': 'INC-new', 'asset': 'HYD-01', 'alertId': 'ALT-new', 'state': 'GUIDE_RECEIVED', 'terminal': False, 'created': '2026-01-01T00:01:00Z'})
    wait_step(page, 'case', 'ok')
    assert page.inner_text("#labFollow .lv-step[data-step='case'] [data-lv-go]") == '처리 건에서 보기'
    # 그 길은 카드의 「처리 건에서 보기 →」와 같은 링크 모양이다(화살표 · 손가락 모양 · 올리면 글 색이 바뀐다 — 굵은 글처럼 보이지 않는다)
    go = page.locator("#labFollow .lv-step[data-step='case'] [data-lv-go]")
    rest = go.evaluate("n => [getComputedStyle(n, '::after').content, getComputedStyle(n).cursor, getComputedStyle(n).color, getComputedStyle(n).fontWeight]")
    go.hover(); page.wait_for_timeout(200)
    assert '→' in rest[0] and rest[1] == 'pointer' and int(rest[3]) < 600 and go.evaluate('n => getComputedStyle(n).color') != rest[2], rest
    page.mouse.move(1, 1)
    # 과정 판은 설비 카드 아래에 펼쳐진다 — 누른 카드를 아래로 밀어내지 않는다
    assert page.evaluate("document.getElementById('labFollowPanel').getBoundingClientRect().top >= document.getElementById('units').getBoundingClientRect().bottom")
    assert '56.2' in page.inner_text("#labFollow .lv-step[data-step='rise']")      # 넘어간 때의 값이 그 줄에 남는다


def test_구조_그림은_부품_표의_부품을_모두_놓고_응답_없는_부품을_이름으로_말한다(world):
    w, page = world, world.page
    w.down = {'detector'}
    page.goto(w.base + '/index.html#/home')
    page.wait_for_function("document.getElementById('sysSum').textContent.includes('응답 없음')", timeout=15000)
    table = page.evaluate("LAYERS.flatMap((L, i) => L.comps.map(c => ({key: c.name.split(' ')[0], role: c.role, real: c.real || '', optional: !!c.optional, health: !!c.health, layer: `Layer ${LAYERS.length - i}`, nets: c.nets, netNames: c.nets.map(id => (NETS.find(n => n.id === id) || {}).name || id)})))")
    drawn = page.eval_on_selector_all('#stack .sys-nd', 'ns => Object.fromEntries(ns.map(n => [n.dataset.key, n.dataset.st]))')
    assert sorted(drawn) == sorted(c['key'] for c in table)              # 표의 부품이 빠짐없이, 표에 없는 부품 없이
    assert drawn['detector'] == 'down' and page.inner_text('#sysSum') == '응답 없음 1개: 이상 탐지' and page.get_attribute('#sysSum', 'title') == '이상 탐지 (detector)'
    assert all(drawn[c['key']] == 'opt' for c in table if c['optional'])      # 선택 도구는 응답 없음으로 세지 않는다
    # 그림이 읽히는가: 부품 상자끼리 8px 넘게 떨어져 있고, 길의 이름표가 어느 상자와도 겹치지 않으며, 상자 안의 이름이 상자 밖으로 나가지 않는다
    geo = page.evaluate('''() => { const r = e => { const b = e.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom]; };
      return { boxes: [...document.querySelectorAll('#stack .sys-nd')].map(n => ({ key: n.dataset.key, box: r(n.querySelector('.box')), texts: [...n.querySelectorAll('text')].map(r) })),
               labels: [...document.querySelectorAll('#stack .sys-p-t')].map(t => ({ text: t.textContent, box: r(t) })) }; }''')
    hit = lambda a, b, pad=0: a[0] < b[2] + pad and b[0] < a[2] + pad and a[1] < b[3] + pad and b[1] < a[3] + pad
    boxes = geo['boxes']
    assert len(boxes) >= 17 and geo['labels']
    assert not [(a['key'], b['key']) for i, a in enumerate(boxes) for b in boxes[i + 1:] if hit(a['box'], b['box'], 8)]
    assert not [(lab['text'], b['key']) for lab in geo['labels'] for b in boxes if hit(lab['box'], b['box'])]
    assert not [b['key'] for b in boxes for t in b['texts'] if t[0] < b['box'][0] or t[2] > b['box'][2] - 4]
    # 그림 전체가 창(1440 × 900) 안에 스크롤 없이 들어오고, 그렇게 맞춰도 부품 이름이 화면에서 14px 아래로 내려가지 않는다(사용자: 「시스템구성은 아직 여유가 너무 없어보이고」)
    fit = page.evaluate('''() => { const s = document.querySelector('#stack svg').getBoundingClientRect(), st = document.getElementById('stack'), t = document.querySelector('#stack .sys-nd .t'), bx = document.querySelector('#stack .sys-nd .box');
      return { svg: [s.left, s.top, s.right, s.bottom], win: [innerWidth, innerHeight], pan: st.scrollWidth - st.clientWidth, name: parseFloat(getComputedStyle(t).fontSize) * bx.getBoundingClientRect().width / bx.width.baseVal.value }; }''')
    assert fit['svg'][0] >= 232 and fit['svg'][1] >= 48 and fit['svg'][2] <= fit['win'][0] and fit['svg'][3] <= fit['win'][1] and fit['pan'] <= 1, fit
    assert fit['name'] >= 14, fit
    # 밝은 캔버스에서 읽히는가: 부품 이름 · 서비스 이름은 상자 면과, 길의 이름표 · 영역 이름 · 계층 이름은 캔버스 바탕과 대비 4.5 이상
    low = page.evaluate(r'''() => { const lum = c => { let m = /^rgba?\(([^)]+)\)/.exec(c), v; if (m) v = m[1].split(/[, /]+/).slice(0, 3).map(x => Number(x) / 255); else { m = /^color\(srgb ([^)]+)\)/.exec(c); if (!m) throw new Error('모르는 색: ' + c); v = m[1].split(/[ /]+/).slice(0, 3).map(Number); }
        const [r, g, b] = v.map(x => x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
      const ratio = (a, b) => { const x = lum(a), y = lum(b); return +((Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05)).toFixed(2); };
      const fill = e => getComputedStyle(e).fill, bg = getComputedStyle(document.querySelector('.sys-arch')).backgroundColor, out = [];
      document.querySelectorAll('#stack .sys-nd').forEach(n => n.querySelectorAll('text').forEach(t => out.push([n.dataset.key + ' ' + t.getAttribute('class'), ratio(fill(t), fill(n.querySelector('.box')))])));
      document.querySelectorAll('#stack .sys-p-t, #stack .sys-row-t, #stack .sys-row-cap, #stack .sys-row-n, #stack .sys-band-s, #stack .sys-band-n, #stack .sys-lg-t').forEach(t => out.push([t.textContent, ratio(fill(t), bg)]));
      return out.filter(x => x[1] < 4.5); }''')
    assert not low, low
    assert all(drawn[c['key']] == 'none' for c in table if not c['health'])   # 상태를 재지 않는 부품은 점이 없다
    assert all(drawn[c['key']] == 'ok' for c in table if c['health'] and not c['optional'] and c['key'] != 'detector')
    # 올리면 정보 띠에 그 부품의 하는 일 · 현업 대응 · 계층 · 붙은 망(모두 부품 표의 글)과 상태가 보인다
    for key in ('detector', 'cmd-gateway', 'agent-worker', 'ot-broker', 'plant-sim', 'TimescaleDB'):
        c = next(x for x in table if x['key'] == key)
        page.hover(f"#stack .sys-nd[data-key='{key}']")
        info = page.inner_text('#sysInfo')
        assert c['role'] in info and f"현업에서는 {c['real']}" in info and c['layer'] in info and all(n in info for n in c['netNames']), info      # 계층은 왼쪽 줄 이름과 같은 번호(Layer n)로
        assert page.evaluate("(() => { const i = document.getElementById('sysInfo'); return i.scrollHeight - i.clientHeight; })()") <= 0, key      # 카드 안을 굴리지 않고 다 읽힌다
        assert ('응답 없음' if key == 'detector' else '상태 확인 대상 아님' if key == 'TimescaleDB' else '정상') in info
        # 정보 카드는 그림의 빈 칸에 뜬다 — 어느 부품 상자도 가리지 않는다
        card = page.evaluate("(() => { const b = document.getElementById('sysInfo').getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom]; })()")
        now = page.evaluate("[...document.querySelectorAll('#stack .sys-nd')].map(n => { const b = n.querySelector('.box').getBoundingClientRect(); return { key: n.dataset.key, box: [b.left, b.top, b.right, b.bottom] }; })")
        assert not [b['key'] for b in now if hit(card, b['box'])], (key, card)
    # 다시 응답하면 요약이 정상으로 돌아온다
    w.down = set()
    # 머리의 요약은 응답 없는 서비스가 있을 때만 보인다 — 정상일 때의 「서비스 n/n」은 메뉴 줄 아래 한 곳에 있다
    page.wait_for_function("document.getElementById('sysSum').hidden", timeout=15000)
    assert not page.is_visible('#sysSum')


def test_여는_화면이_없는_브로커_둘과_브리지의_상태는_거기_붙는_서비스들이_말한_것으로_읽는다(world):
    """공장 브로커 · DMZ 브로커 · 공장 쪽 브리지는 셋 다 mosquitto 라 여는 화면(관리 화면)도 상태 주소도 없다. 화면이 없는 주소의
    상태를 읽으면 늘 「응답 없음」이 되어, 시작 창이 「서비스 상태 점이 초록이면 됩니다」라고 한 학생은 설치가 실패했다고 읽는다. 세 부품의 상태는
    거기 붙는 서비스의 /healthz 본문으로 읽는다(503 이어도 본문은 읽는다): 공장 브로커 = 가상 설비의 mqtt 와 브리지의 공장 브로커 쪽 다리,
    DMZ 브로커 = 수집 중계 · 명령 관문의 mqtt, 브리지 = 그 둘이 들은 두 다리. 브리지가 끊기면 「응답 있음」인 채 값만 멈추지 않고 그 부품이 응답 없음이다.
    세 상자는 아랫줄에 같은 제품 이름(mosquitto)을 보이고, 올리면 정보 카드가 그 부품의 서비스 이름(docker compose 의 이름)을 보인다."""
    w, page = world, world.page
    page.goto(w.base + '/index.html#/home')
    state = lambda key: page.get_attribute(f"#stack .sys-nd[data-key='{key}']", 'data-st')
    states = lambda: {key: state(key) for key in ('ot-broker', 'ot-bridge', 'dmz-broker')}
    reach = lambda want: page.wait_for_function("want => Object.entries(want).every(([k, v]) => document.querySelector(`#stack .sys-nd[data-key='${k}']`).dataset.st === v)", arg=want, timeout=15000)
    reach({'ot-broker': 'ok', 'ot-bridge': 'ok', 'dmz-broker': 'ok'})
    assert '16/16' in page.inner_text('#healthDots') and page.get_attribute('#healthDot', 'data-tone') == 'ok'
    for key, title in (('ot-broker', '공장 브로커'), ('ot-bridge', '공장 쪽 브리지'), ('dmz-broker', 'DMZ 브로커')):
        assert page.get_attribute(f"#stack .sys-nd[data-key='{key}']", 'href') is None          # 누르면 열리는 화면이 없다
        assert page.eval_on_selector_all(f"#stack .sys-nd[data-key='{key}'] text", 'ts => ts.map(t => t.textContent)') == [title, 'mosquitto']
        page.hover(f"#stack .sys-nd[data-key='{key}']")
        info = page.inner_text('#sysInfo')
        assert '여는 화면이 없습니다' in info and key in info and page.locator('#sysInfo [data-sys-open]').count() == 0
    w.legs = {'broker': True, 'dmz': False}                                               # 브리지의 DMZ 쪽 다리가 끊겼다 — 두 서비스는 503 으로 그 사실을 말한다
    reach({'ot-broker': 'ok', 'ot-bridge': 'down', 'dmz-broker': 'ok'})
    assert page.inner_text('#sysSum') == '응답 없음 3개: 공장 쪽 브리지, 수집 중계, 명령 관문' and '13/16' in page.inner_text('#healthDots')
    w.legs = {'broker': False, 'dmz': True}                                               # 브리지가 공장 브로커와 끊겼다 — 가상 설비는 공장 브로커에 붙어 있다
    reach({'ot-broker': 'ok', 'ot-bridge': 'down', 'dmz-broker': 'ok'})
    w.broker = {'connect-ingest', 'cmd-gateway'}                                          # 가상 설비도 공장 브로커에 붙지 못했다 → 공장 브로커가 응답 없음
    reach({'ot-broker': 'down', 'ot-bridge': 'down', 'dmz-broker': 'ok'})
    w.legs, w.broker = {'broker': True, 'dmz': True}, {'plant-sim', 'cmd-gateway'}        # 한 서비스만 붙어 있어도 DMZ 브로커는 살아 있다
    reach({'ot-broker': 'ok', 'ot-bridge': 'ok', 'dmz-broker': 'ok'})
    w.broker = {'plant-sim'}                                                              # 둘 다 DMZ 브로커에 붙지 못했다 → DMZ 브로커는 응답 없음, 브리지는 볼 자리가 없어 모른다
    reach({'ot-broker': 'ok', 'ot-bridge': 'wait', 'dmz-broker': 'down'})


def test_이벤트_저장의_상태는_포털이_넘기는_준비_상태_한_주소로_읽는다(world):
    """이벤트 저장(Redpanda)의 관리 포트(9644)는 이 PC 에 열지 않는다(compose.yaml 머리 — 열면 다른 망의 컨테이너도 닿는다). 포털이 그 준비 상태
    한 주소(/svc/redpanda/v1/status/ready)만 넘기고 화면은 그 응답 코드로 읽는다 — 준비가 아니면(503 · 꺼져서 502) 응답 없음이다. 거기 붙는 우리
    서비스의 /healthz kafka 는 처음 붙은 뒤로 Redpanda 가 죽어도 true 로 남아(2026-11-25 독립 검토) 쓰지 않는다."""
    w, page = world, world.page
    page.goto(w.base + '/index.html#/home')
    reach = lambda want: page.wait_for_function("want => document.querySelector(\"#stack .sys-nd[data-key='Redpanda']\").dataset.st === want", arg=want, timeout=15000)
    reach('ok')
    assert not [u for u in w.asked if ':9644' in u], w.asked                                # 열지 않은 관리 포트를 부르지 않는다
    w.down.add('redpanda')
    reach('down')
    assert '이벤트 저장' in page.inner_text('#sysSum') and 'Redpanda' in page.get_attribute('#sysSum', 'title')
    w.down.discard('redpanda')
    reach('ok')


def test_감지기가_감지에서_뺀_이상_패턴은_서비스_점이_초록인_채로_묻히지_않는다(world):
    """조건식이 틀린 이상 패턴은 그것만 감지에서 빠지고 감지기는 정상으로 답한다(/healthz 의 patterns.rejected). 화면이 그 칸을 읽지 않으면 서비스 점은
    초록이고, 그 패턴의 결함은 넣어도 조용히 경보가 나지 않는다. 메뉴 줄 · 시스템 구성 머리 · 결함 시뮬레이션이 빠진 패턴과 까닭을 말한다."""
    w, page = world, world.page
    page.goto(w.base + '/index.html#/scenario')
    page.wait_for_function("document.getElementById('healthDots').textContent.includes('16/16')", timeout=15000)
    assert page.is_hidden('#labLeftOut') and page.get_attribute('#healthDot', 'data-tone') == 'ok'
    w.left_out = [{'code': 'MY_PATTERN', 'id': 'pattern:my', 'reason': "DefinitionError: unknown tag 'TS9'"}, {'code': None, 'id': 'pattern:two', 'reason': '지속 시간이 0초입니다'}]
    page.wait_for_function("!document.getElementById('labLeftOut').hidden", timeout=15000)
    said = page.inner_text('#labLeftOut')
    assert '이상 패턴 2개가 감지에서 빠져 있습니다' in said and 'MY_PATTERN' in said
    assert "조건식을 읽지 못했습니다(원문: DefinitionError: unknown tag 'TS9')" in said      # 영문 까닭은 한국어 틀 + 원문 그대로
    assert 'pattern:two: 지속 시간이 0초입니다' in said                                       # 한국어 까닭은 그대로
    assert page.get_attribute('#healthDot', 'data-tone') == 'warn' and '감지에서 빠진 패턴 2' in page.inner_text('#healthDots')
    page.goto(w.base + '/index.html#/home')
    page.wait_for_function("!document.getElementById('sysSum').hidden", timeout=15000)
    assert page.inner_text('#sysSum') == '감지에서 빠진 이상 패턴 2개'
    w.left_out = []
    page.wait_for_function("document.getElementById('sysSum').hidden", timeout=15000)


def test_추이의_기준선은_감지기_조건식에서_태그와_숫자를_바로_견주는_항만_읽는다(world):
    page = world.page
    page.goto(world.base + '/index.html')
    page.wait_for_function("typeof limitsFromCatalog === 'function'")
    got = page.evaluate("""limitsFromCatalog({applied: {names: {A: '쿨러 성능 저하', B: '펌프 내부 누설'}, catalog: {
        A: {condition: 'CE < 70.0 and TS1 > 55.0 and slope(TS1) > 0.0'},
        B: {condition: 'FS1 < 8.0 and LoadSP >= 80.0 and PLC.state == "RUN" and PS1 < 165.0'}}}})""")
    assert got == {'CE': [{'value': 70, 'below': True, 'pattern': '쿨러 성능 저하'}], 'TS1': [{'value': 55, 'below': False, 'pattern': '쿨러 성능 저하'}],
                   'FS1': [{'value': 8, 'below': True, 'pattern': '펌프 내부 누설'}], 'PS1': [{'value': 165, 'below': True, 'pattern': '펌프 내부 누설'}]}


SYS_GEO = r'''() => { const svg = document.querySelector('#stack svg'), k = svg.getScreenCTM().a;
  const R = e => { const b = e.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom]; };
  const pts = p => { const n = p.getTotalLength(), m = p.getScreenCTM(), out = []; for (let d = 0; d <= n; d += 2) { const q = p.getPointAtLength(d); out.push([q.x * m.a + m.e, q.y * m.d + m.f]); } return out; };
  return { scale: k,
    labels: [...svg.querySelectorAll('.sys-p-t')].map(t => ({ text: t.textContent, i: t.dataset.i, box: R(t), font: parseFloat(getComputedStyle(t).fontSize) * k })),
    boxes: [...svg.querySelectorAll('.sys-nd')].map(n => ({ key: n.dataset.key, box: R(n.querySelector('.box')) })),
    paths: [...svg.querySelectorAll('path.sys-p[data-i]')].map(p => ({ i: p.dataset.i, kind: p.dataset.k, pts: pts(p) })),
    words: [...svg.querySelectorAll('.sys-band-t, .sys-band-s, .sys-band-n, .sys-row-t, .sys-row-cap, .sys-row-n, .sys-lg-t')].map(t => ({ text: t.textContent, box: R(t) })),
    small: [...svg.querySelectorAll('text')].filter(t => t.textContent.trim()).map(t => [t.textContent, +(parseFloat(getComputedStyle(t).fontSize) * k).toFixed(2)]).filter(x => x[1] < 13) }; }'''


def _gap(a, b):
    """두 상자 사이의 가장 가까운 거리(겹치면 0)."""
    dx, dy = max(a[0] - b[2], b[0] - a[2], 0), max(a[1] - b[3], b[1] - a[3], 0)
    return (dx * dx + dy * dy) ** 0.5


def test_명령이_내려가는_길과_그_이름표는_다른_선_상자_이름표와_겹치지_않고_글자_높이만큼_떨어져_있다(world):
    """사용자: 「검증할 명령 수행 화살표를 세로로 좀 높여서」 — 「검증할 명령」 · 「검증을 통과한 명령」 길이 상자 사이의 좁은 틈에 이름표와 함께 끼어 있었다.
    1440 × 900 창의 실제 브라우저에서 잰다: 두 길이 다른 길과 나란히 포개지지 않고(가로지르는 것은 길이 아니다) 지나는 상자가 없으며, 그림의 모든 이름표가 상자 · 다른 이름표 · 다른 길과
    겹치지 않고, 두 이름표는 가장 가까운 상자 · 다른 이름표에서 그 글자 높이 이상 떨어져 있다. 그림의 글자는 그 창에서 13px 아래로 줄지 않는다."""
    w, page = world, world.page
    page.goto(w.base + '/index.html#/home')
    page.wait_for_selector('#stack .sys-nd')
    page.wait_for_timeout(400)
    g = page.evaluate(SYS_GEO)
    hit = lambda a, b: a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
    inside = lambda p, b, pad=0: b[0] + pad < p[0] < b[2] - pad and b[1] + pad < p[1] < b[3] - pad
    labels = {x['text']: x for x in g['labels']}
    assert {'검증할 명령', '검증을 통과한 명령'} <= set(labels), list(labels)
    paths = {p['i']: p for p in g['paths']}
    for name in ('검증할 명령', '검증을 통과한 명령'):
        lab, own = labels[name], paths[labels[name]['i']]
        assert own['kind'] == 'cmd'
        # 길: 어느 상자도 지나지 않는다(끝은 상자의 가장자리에 닿는다)
        assert not [(name, b['key']) for b in g['boxes'] for p in own['pts'] if inside(p, b['box'], 3)]
        # 길: 다른 길과 나란히 포개지지 않는다 — 4px 안에 다른 길이 있는 구간이 가로지르는 폭(12px)보다 길지 않다
        for other in g['paths']:
            if other['i'] == own['i']:
                continue
            run = longest = 0
            for p in own['pts']:
                near = any(abs(p[0] - q[0]) < 4 and abs(p[1] - q[1]) < 4 for q in other['pts'])
                run = run + 2 if near else 0
                longest = max(longest, run)
            assert longest <= 12, (name, other['i'], longest)
        # 이름표: 가장 가까운 상자 · 다른 이름표(길의 이름표와 영역 · 계층 · 범례의 글)에서 글자 높이 이상
        near_box = min(_gap(lab['box'], b['box']) for b in g['boxes'])
        near_word = min(_gap(lab['box'], o['box']) for o in g['labels'] + g['words'] if o is not lab)
        assert near_box >= lab['font'] and near_word >= lab['font'], (name, round(near_box, 1), round(near_word, 1), round(lab['font'], 1))
    # 모든 이름표: 상자 · 다른 이름표 · 다른 길(제 길은 빼고) 위에 놓이지 않는다
    for lab in g['labels']:
        assert not [b['key'] for b in g['boxes'] if hit(lab['box'], b['box'])], lab['text']
        assert not [o['text'] for o in g['labels'] + g['words'] if o is not lab and hit(lab['box'], o['box'])], lab['text']
        assert not [p['i'] for p in g['paths'] if p['i'] != lab['i'] and any(inside(q, lab['box'], 2) for q in p['pts'])], lab['text']
    assert not g['small'], g['small']      # 그림의 글자(부품 이름 · 서비스 이름 · 계층 · 망 · 길의 이름표 · 범례)가 화면에서 13px 이상
    # 범례는 그림 안에 있다 — 캔버스 위에 줄을 따로 차지하지 않고, 영역 띠 · 상자와 겹치지 않는다
    lg = page.evaluate("[...document.querySelectorAll('#stack .sys-lg-t')].map(t => t.textContent)")
    assert lg == ['값이 올라가는 길', '승인된 명령이 내려가는 길', 'AI가 지식을 읽는 길', '명령 길 밖의 조작']
    assert page.locator('#view-home .canvas-bar').count() == 0


def test_설비_회로는_세_대를_같은_크기로_세로로_쌓아_캔버스를_채우고_진행_중인_처리_건이_있는_설비에만_가는_길을_둔다(world):
    """고른 설비 하나만 크게 두던 것을 세 대 같은 크기로 바꿨다(학생이 「왜 01만 크지」 하지 않게). 카드는 누르는 것이 아니다 — 손가락 모양도 올림 표시도 없고, 누르는 것은 링크 하나다.
    같은 것을 두 이름 · 두 색으로 보이지 않는다: 처리 건의 건수 · 상태 이름(반려 · 종결 · 효과 확인 중 …)은 처리 건 화면에만 있고, 이 화면은 진행 중인 건이 있는 설비의 머리 줄에 그리로 가는 길 하나만 둔다."""
    w, page = world, world.page
    w.units['HYD-01'] = unit('HYD-01', ts1=56.2, health=0.6, faults=['cooler_degradation'])
    w.incidents = [
        {'id': 'INC-a', 'asset': 'HYD-01', 'alertId': 'ALT-a', 'state': 'REJECTED_BY_OPERATOR', 'terminal': True, 'created': '2026-01-01T00:00:00Z', 'closed': '2026-01-01T00:05:00Z'},
        {'id': 'INC-b', 'asset': 'HYD-01', 'alertId': 'ALT-b', 'state': 'RE_OBSERVING', 'terminal': False, 'created': '2026-01-01T01:00:00Z'},
        {'id': 'INC-c', 'asset': 'HYD-02', 'alertId': 'ALT-c', 'state': 'CLOSED', 'terminal': True, 'created': '2026-01-01T02:00:00Z', 'closed': '2026-01-01T02:05:00Z'}]
    page.goto(w.base + '/index.html#/incidents')
    page.wait_for_selector("#scada [data-asset='HYD-01'] .go")
    # 가는 길: 진행 중인 건이 있는 HYD-01 의 머리 줄에만 하나(그 처리 건을 연다). 끝난 건만 있는 HYD-02 · 건이 없는 HYD-03 은 자리를 지키는 글도 두지 않는다
    links = page.evaluate("[...document.querySelectorAll('#view-incidents a, #view-incidents button')].filter(n => n.getBoundingClientRect().width > 0).map(n => [n.closest('[data-asset]')?.dataset.asset || '', n.dataset.openIncident || '', n.innerText.trim().replace(/\\s*→$/, '')])")
    assert links == [['HYD-01', 'INC-b', '처리 건에서 보기']], links
    text = page.inner_text('#view-incidents')
    assert not any(word in text for word in ('반려', '종결', '효과 확인', '재관측', '사건', '열린 처리 건', '없음')), text
    seen = page.evaluate(r'''() => { const lum = c => { let m = /^rgba?\(([^)]+)\)/.exec(c), v; if (m) v = m[1].split(/[, /]+/).slice(0, 3).map(x => Number(x) / 255); else { m = /^color\(srgb ([^)]+)\)/.exec(c); if (!m) throw new Error('모르는 색: ' + c); v = m[1].split(/[ /]+/).slice(0, 3).map(Number); }
        const [r, g, b] = v.map(x => x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
      const ratio = (a, b) => { const x = lum(a), y = lum(b); return +((Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05)).toFixed(2); };
      const R = e => e.getBoundingClientRect(), inside = e => { const b = R(e); return b.width > 0 && b.top >= 0 && b.bottom <= innerHeight && b.left >= 0 && b.right <= innerWidth; };
      const cards = [...document.querySelectorAll('#scada .ucard')], cv = R(document.querySelector('.hc-canvas'));
      const texts = c => [...c.querySelectorAll('svg text')].filter(t => t.textContent.trim() && R(t).width > 0);
      const hit = (a, b) => R(a).left < R(b).right - 1 && R(b).left < R(a).right - 1 && R(a).top < R(b).bottom - 1 && R(b).top < R(a).bottom - 1;
      return { cards: cards.map(inside), scroll: document.documentElement.scrollHeight - innerHeight,
        box: cards.map(c => [c.dataset.asset, Math.round(R(c).left), Math.round(R(c).width), Math.round(R(c).height), Math.round(R(c).top)]),
        svg: cards.map(c => { const b = R(c.querySelector('svg')); return [Math.round(b.width), Math.round(b.height)]; }),
        used: (R(cards[2]).bottom - R(cards[0]).top) / (cv.bottom - R(cards[0]).top),
        small: cards.flatMap(c => { const k = c.querySelector('svg').getScreenCTM().a; return texts(c).flatMap(t => [t, ...t.querySelectorAll('tspan')]).map(n => [c.dataset.asset, n.textContent, +(parseFloat(getComputedStyle(n).fontSize) * k).toFixed(1)]).filter(x => x[2] < 13); }),
        names: cards.map(c => texts(c).map(t => t.textContent.replace(/\s+/g, ' ').trim())),
        hit: cards.flatMap(c => { const ts = texts(c); return ts.flatMap((a, i) => ts.slice(i + 1).filter(b => hit(a, b)).map(b => [a.textContent, b.textContent])); }),
        low: cards.flatMap(c => texts(c).filter(t => !t.closest('.hc-sensor')).flatMap(t => [t, ...t.querySelectorAll('tspan')]).map(n => [n.textContent, ratio(getComputedStyle(n).fill, getComputedStyle(c).backgroundColor)]).filter(x => x[1] < 4.5)),
        look: cards.map(c => [getComputedStyle(c).cursor, c.getAttribute('role'), c.getAttribute('tabindex'), c.getAttribute('aria-pressed')]),
        vals: cards.map(c => R(c.querySelector('.hc-vals')).height) }; }''')
    # 세 카드: 같은 왼쪽 선 · 같은 폭 · 같은 높이로 위에서 아래로 쌓이고, 창(1440 × 900) 안에 스크롤 없이 다 보이며 캔버스의 위아래를 채운다
    assert seen['cards'] == [True, True, True] and seen['scroll'] <= 0, seen
    assert [b[0] for b in seen['box']] == ['HYD-01', 'HYD-02', 'HYD-03']
    assert len({tuple(b[1:4]) for b in seen['box']}) == 1 and seen['box'][0][4] < seen['box'][1][4] < seen['box'][2][4], seen['box']
    assert len({tuple(x) for x in seen['svg']}) == 1, seen['svg']
    assert seen['used'] >= 0.9, seen['used']
    # 회로의 글자(부품 이름 · 값 · 센서 이름)는 세 카드 모두 13px 이상이고 흰 카드 위에서 읽히며 서로 겹치지 않는다. 좁은 폭용 값 줄은 보이지 않는다(같은 값을 두 번 보이지 않는다)
    assert not seen['small'] and not seen['low'] and not seen['hit'], seen
    assert seen['names'][1] == ['탱크 온도 39 ℃', '부하 90 % · 2.9 kW', '냉각 효율 84 %', '팬 60 %', 'PS1', '압력 182 bar', 'TS1', '쿨러 입구 유온 48.0 ℃'], seen['names'][1]
    assert seen['vals'] == [0, 0, 0], seen['vals']
    # 카드는 누르는 것이 아니다: 손가락 모양 · 단추 역할 · 고른 상태가 없고, 올려도 · 눌러도 모양과 크기가 그대로다
    assert all(c in ('auto', 'default') for c, *_ in seen['look']) and all(rest == [None, None, None] for _, *rest in seen['look']), seen['look']
    shape = "() => [...document.querySelectorAll('#scada .ucard')].map(c => { const b = c.getBoundingClientRect(), s = getComputedStyle(c); return [Math.round(b.width), Math.round(b.height), s.borderTopColor, s.backgroundColor, s.boxShadow]; })"
    before = page.evaluate(shape)
    page.hover("#scada [data-asset='HYD-03'] .hc-head h2"); page.wait_for_timeout(250)
    assert page.evaluate(shape) == before
    page.click("#scada [data-asset='HYD-03'] .hc-head h2"); page.wait_for_timeout(250)
    assert page.evaluate(shape) == before and page.evaluate('state.tab') == 'incidents'
    # 경보 조건을 넘은 유온은 그 설비에서만 빨강이고 센서 뒤에 빛이 켜진다
    hot = page.evaluate("[...document.querySelectorAll('#scada .ucard')].map(c => [c.querySelector('svg .v-ts1').classList.contains('hot'), getComputedStyle(c.querySelector('.hc-glow[data-part=ts1]')).display !== 'none'])")
    assert hot == [[True, True], [False, False], [False, False]], hot
    # 링크는 누를 수 있게 보이고(손가락 · 올리면 글 색이 바뀐다) 진행 중인 그 처리 건을 연다
    go = page.locator("#scada [data-asset='HYD-01'] .go")
    ink = go.evaluate('n => getComputedStyle(n).color')
    go.hover(); page.wait_for_timeout(250)
    assert go.evaluate('n => getComputedStyle(n).cursor') == 'pointer' and go.evaluate('n => getComputedStyle(n).color') != ink
    page.mouse.move(1, 1)
    # 진행 중인 건이 하나도 없으면 캔버스 발치에 다음 할 일로 가는 길 하나(결함 시뮬레이션)만 나오고, 그래도 세 카드는 같은 크기로 창 안에 있다
    w.incidents = [i for i in w.incidents if i['terminal']]
    page.wait_for_selector('#incList .go')
    assert page.locator('#view-incidents a:visible, #view-incidents button:visible').count() == 1
    assert page.get_attribute('#incList .go', 'data-go-tab') == 'scenario' and '결함 시뮬레이션에서 결함 넣기' in page.inner_text('#incList .go')
    foot = page.evaluate("(() => { const c = [...document.querySelectorAll('#scada .ucard')].map(x => Math.round(x.getBoundingClientRect().height)), f = document.querySelector('#incList .go').getBoundingClientRect(); return [new Set(c).size, f.bottom <= innerHeight, document.documentElement.scrollHeight <= innerHeight]; })()")
    assert foot == [1, True, True], foot
    # 좁은 폭: 한 줄에 하나, 같은 크기. 그림 안에 13px 글자가 들어가는 폭(900 · 640)에서는 그림에 값이 있고, 들어가지 않는 폭(390)에서는 그림의 글자를 지우고 같은 여섯 값을 그림 아래 줄에 13px 이상으로 보인다
    try:
        for width in (900, 640, 390):
            page.set_viewport_size({'width': width, 'height': 844})
            page.wait_for_timeout(400)
            got = page.evaluate(r'''() => { const R = e => e.getBoundingClientRect(), cards = [...document.querySelectorAll('#scada .ucard')];
              const hit = (a, b) => R(a).left < R(b).right - 1 && R(b).left < R(a).right - 1 && R(a).top < R(b).bottom - 1 && R(b).top < R(a).bottom - 1;
              const per = cards.map(c => { const k = c.querySelector('svg').getScreenCTM().a, ts = [...c.querySelectorAll('svg text')].filter(t => t.textContent.trim() && R(t).width > 0), dd = [...c.querySelectorAll('.hc-vals dd')].filter(n => R(n).width > 0);
                return { tight: c.hasAttribute('data-tight'), drawn: ts.length, small: ts.flatMap(t => [t, ...t.querySelectorAll('tspan')]).map(n => [n.textContent, +(parseFloat(getComputedStyle(n).fontSize) * k).toFixed(1)]).filter(x => x[1] < 13),
                  hit: ts.flatMap((a, i) => ts.slice(i + 1).filter(b => hit(a, b)).map(b => [a.textContent, b.textContent])), out: ts.filter(t => R(t).left < R(c).left || R(t).right > R(c).right).map(t => t.textContent),
                  vals: dd.map(n => n.textContent), valPx: dd.map(n => parseFloat(getComputedStyle(n).fontSize)), size: [Math.round(R(c).left), Math.round(R(c).width), Math.round(R(c).height)] }; });
              return { per, over: document.documentElement.scrollWidth - innerWidth }; }''')
            assert got['over'] <= 0 and len({tuple(c['size']) for c in got['per']}) == 1, (width, got)
            for c in got['per']:
                assert not c['small'] and not c['hit'] and not c['out'], (width, c)
                assert (c['drawn'] == 0 and len(c['vals']) == 6 and min(c['valPx']) >= 13) if c['tight'] else (c['drawn'] >= 6 and not c['vals']), (width, c)
            assert got['per'][0]['tight'] is (width == 390), (width, got['per'][0]['tight'])
            if width == 390:
                assert got['per'][1]['vals'] == ['48.0 ℃', '39 ℃', '182 bar', '90 % · 2.9 kW', '84 %', '60 %'], got['per'][1]['vals']
    finally:
        page.set_viewport_size({'width': 1440, 'height': 900})


@pytest.mark.parametrize('width', [1366, 1024])
def test_거래_기록의_칸은_잘리지_않고_정비_시점은_야간이_아니라_예정된_정비_시간과_화면의_시각_꼴로_읽힌다(world, width):
    """2026-12-23 화면 검토 3절 · 1-20: 폭 1366에서 「설비별 정비 요청…」 · 「지금 바로 정지하고 …」 · 「WO-1222-61C15744C…」가 한 줄에 함께 잘렸고, 낮 2시 36분을 「야간 정비 시간
    12-23 14:36」이라고 했다. 거래의 꼴은 그때 떠 있던 업무 시스템의 답이다(정기 정비는 거래 하나에 설비마다의 요청이 묶여 있다)."""
    w, page = world, world.page
    order = lambda ref, asset, window, task='4,000 h 정기 점검 (SOP-PM-22)': {'id': ref, 'ref': ref, 'sop': 'SOP-PM-22', 'task': task, 'asset': asset, 'status': '접수됨', 'window_label': window, 'window_starts_at': None}
    night, now = order('WO-1222-25A931A45822', 'HYD-02', '야간 정비 시간 12-23 14:36'), order('WO-1222-61C15744CB3C', 'HYD-02', '즉시')
    tx = lambda ref, skill, option, after: {'id': 'TX-' + ref, 't': '2026-12-22T19:58:50Z', 'system': 'sys:cmms', 'skill': skill, 'ref': ref, 'detail': '', 'asset': after.get('asset') or 'HYD-02', 'option': option,
                                            'decision': 'DEC-1', 'by': 'user:me', 'compensates': None, 'before': None, 'after': after}
    wash = order('WO-1222-22EF91826EE0', 'HYD-01', '즉시', '쿨러 핀 세척 (SOP-COOL-14)')
    buy = {'id': 'PR-1222-918C7A1E644B', 'qty': 7, 'part': '펌프 축 씰 키트', 'asset': 'HYD-03', 'delay_d': 0, 'supplier_name': 'B-OEM (순정)'}
    w.extra = {'/svc/enterprise-sim/api/state': {'mes': {'orders': []}, 'cmms': {'work_orders': [night, now]}, 'erp': {'purchase_requests': [], 'goods_receipts': []}},
               '/svc/enterprise-sim/api/transactions': [tx(night['ref'], 'skill:schedule-maintenance-scoped', 'skill:sop-pm-11', {'orders': [night]}), tx(now['ref'], 'skill:schedule-maintenance-scoped', 'skill:sop-pm-12', {'orders': [now]}),
                                                         tx('PM-SCOPE-1', 'skill:schedule-maintenance-scoped', 'skill:sop-pm-14', {'orders': [night, dict(night, asset='HYD-03')]}), tx(wash['ref'], 'skill:complete-maintenance', 'skill:sop-cool-14', wash),
                                                         dict(tx('PR-1222-918C7A1E644B', 'skill:delay-delivery', None, dict(buy, delay_d=5)), before=buy, decision=None)],
               '/svc/process/api/decisions': [{'id': 'DEC-1', 'origin': {'incident': 'INC-1', 'process_scope': {'instance': 'c3_pm.1'}}}]}
    page.set_viewport_size({'width': width, 'height': 900})
    try:
        page.goto(w.base + '/index.html#/process'); page.wait_for_selector('#txList .event-record')
        page.wait_for_function("document.querySelector('#txList').innerText.includes('지금 바로 정지하고 시행')", timeout=8000)
        cells = page.eval_on_selector_all('#txList details.tx > summary', "ss => ss.map(s => Object.fromEntries([...s.querySelectorAll(':scope > span[data-col]')].map(n => [n.dataset.col, [n.textContent, n.scrollWidth > n.clientWidth + 1]])))")
        assert not [(k, v) for row in cells for k, v in row.items() if v[1]], cells
        assert [row['내용'][0] for row in cells] == ['4,000 h 정기 점검 · 예정된 정비 시간 12. 23. 14:36', '4,000 h 정기 점검 · 요청한 때 바로', '4,000 h 정기 점검 · 예정된 정비 시간 12. 23. 14:36 · HYD-02 · HYD-03', '쿨러 핀 세척 · 요청한 때 바로', '펌프 축 씰 키트 7개 · 납기 5일 늦어짐']
        one_line = page.eval_on_selector_all('#txList .mono, #txList .nowrap', 'ns => ns.map(n => n.getClientRects().length)'); assert set(one_line) == {1}, one_line      # 번호와 시각은 줄 가운데에서 꺾이지 않는다
        assert cells[1]['번호'][0] == 'WO-1222-61C15744CB3C' and page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.click('#bzTabs [role=tab]:nth-child(2)')
        assert [t.strip() for t in page.locator('#sysBoards tbody tr td:nth-child(4)').all_inner_texts()] == ['예정된 정비 시간 12. 23. 14:36', '요청한 때 바로']
        page.click('#bzTabs [role=tab]:nth-child(1)'); page.locator('#txList details.tx > summary').nth(3).click()
        assert '야간' not in page.inner_text('#view-process') and '즉시' not in page.inner_text('#txList .tx-body')
    finally:
        page.set_viewport_size({'width': 1440, 'height': 900})


def test_거래_기록은_무엇을_어느_설비에_어느_조치_방법으로_언제를_칸으로_나눠_보이고_그_처리_건으로_가는_링크를_준다(world):
    """서버가 이어 붙인 문장(detail)과 영문 제품 이름이 줄의 머리에 나오지 않는다 — 원문은 접기 안에만 있다. 건수는 보기 탭의 이름 뒤 한 곳에만 있다(탭과 겹치던 숫자 카드 넷은 없다)."""
    w, page = world, world.page
    detail = 'HYD-01 오일 쿨러 점검(팬 최대 운전 뒤) · 일정 미정 — 정비 담당자가 정함'
    order = {'id': 'WO-1', 'asset': 'HYD-01', 'task': '오일 쿨러 점검(팬 최대 운전 뒤)', 'status': '접수됨', 'option_id': 'skill:x', 'window_label': '일정 미정 — 정비 담당자가 정함'}
    pr = {'id': 'PR-1', 'qty': 6, 'lead_d': 2, 'part': '펌프 축 씰 키트', 'part_no': 'P-PMP-SEAL', 'asset': 'HYD-03', 'status': '발주함 · 입고 대기', 'supplier': 'sup:a', 'supplier_name': 'A정밀 (저가)', 'option_id': 'skill:y', 'requested_by': 'user:me'}
    gr = {'id': 'GR-1', 'qty': 5, 'ordered_qty': 6, 'rejected_qty': 1, 'fail_rate': 0.12, 'inspection': '1개 불합격 · 반품', 'pr_id': 'PR-1', 'part_no': 'P-PMP-SEAL'}
    tx = lambda n, skill, ref, asset, option, dec, before, after: {'id': f'TX-{n}', 't': f'2026-01-01T00:0{n}:00Z', 'system': 'sys:cmms' if ref.startswith('WO') else 'sys:erp', 'skill': skill, 'ref': ref,
                                                                 'detail': detail, 'asset': asset, 'option': option, 'decision': dec, 'by': 'user:me', 'compensates': None, 'before': before, 'after': after}
    w.extra = {'/svc/enterprise-sim/api/state': {'mes': {'orders': []}, 'cmms': {'work_orders': [order]}, 'erp': {'purchase_requests': [dict(pr, supplierName='A정밀 (저가)')], 'goods_receipts': [gr]}},
               '/svc/enterprise-sim/api/transactions': [tx(3, 'skill:receive-goods', 'GR-1', 'HYD-03', 'skill:y', 'DEC-2', pr, gr), tx(2, 'skill:procure-part', 'PR-1', 'HYD-03', 'skill:y', 'DEC-2', None, pr),
                                                         tx(1, 'skill:schedule-maintenance', 'WO-1', 'HYD-01', 'skill:x', 'DEC-1', None, order)] + [tx(0, 'skill:schedule-maintenance', f'WO-old{i}', 'HYD-02', 'skill:x', 'DEC-none', None, order) for i in range(5)],
               '/svc/process/api/decisions': [{'id': 'DEC-1', 'origin': {'incident': 'INC-1', 'process_scope': {'instance': 'anomaly.1'}}}, {'id': 'DEC-2', 'origin': {'incident': 'INC-2', 'process_scope': {'instance': 'c3_spare.2'}}}]}
    page.goto(w.base + '/index.html#/process')
    page.wait_for_selector('#txList .event-record')
    page.evaluate("UI.names['skill:x'] = '팬 최대 운전'; UI.names['skill:y'] = '대체 승인 공급사 발주'; UI.namesVersion += 1")
    page.wait_for_function("document.querySelector('#txList').innerText.includes('대체 승인 공급사 발주')", timeout=8000)      # 이름 사전이 온 뒤
    # 표의 머리 줄과 그 줄의 칸이 같은 차례 · 같은 세로선이다 — 칸 이름으로 값을 읽는다
    assert page.eval_on_selector_all('#txList .tx-head span', 'ns => ns.map(n => n.textContent).filter(Boolean)') == ['시각', '종류', '설비', '승인한 조치', '내용', '번호']
    rows = page.eval_on_selector_all('#txList details.tx > summary', "ss => ss.map(s => Object.fromEntries([...s.querySelectorAll(':scope > span[data-col]')].map(n => [n.dataset.col, n.textContent])))")
    assert len(rows) == 6      # 여섯 줄까지 보이고 나머지는 「n건 더 보기」
    assert {k: rows[2][k] for k in ('종류', '설비', '승인한 조치', '내용', '번호')} == {'종류': '정비 요청', '설비': 'HYD-01', '승인한 조치': '팬 최대 운전', '내용': '오일 쿨러 점검(팬 최대 운전 뒤) · 일정 미정', '번호': 'WO-1'}
    assert rows[1]['내용'] == '펌프 축 씰 키트 6개 · A정밀 (저가)' and rows[0]['내용'].startswith('5개 입고 (발주 6개) · 검수'), rows[:2]      # 고른 공급사와 그 결과(일부 불합격)가 줄에서 읽힌다
    # 입고 기록에는 부품 번호와 발주 번호만 있다 — 지금 기록의 입고 줄도 발주 줄과 같은 품목 이름과 공급사로 읽힌다(2026-12-24 10회차 실습: 발주 줄은 「펌프 축 씰 키트」, 입고 줄은 「P-PMP-SEAL」 · 공급사 「–」였다)
    stock = page.evaluate("s => hydEnt.systemBoards(s)[2][1].map(x => [x.what, x.part, x.from])", w.extra['/svc/enterprise-sim/api/state'])
    assert stock == [['발주', '펌프 축 씰 키트', 'A정밀 (저가)'], ['입고', '펌프 축 씰 키트', 'A정밀 (저가)']], stock
    assert '리드타임2일' in page.evaluate("document.querySelectorAll('#txList details.tx')[1].textContent"), '수에는 단위가 붙는다(「리드타임 2」로는 무엇이 둘인지 모른다)'
    lefts = page.evaluate("[...document.querySelectorAll('#txList .tx-head span')].map((h, i) => [...document.querySelectorAll('#txList details.tx > summary')].every(s => Math.abs(s.querySelectorAll(':scope > span[data-col]')[i].getBoundingClientRect().left - h.getBoundingClientRect().left) < 1))")
    assert all(lefts), lefts
    shown = page.inner_text('#txList')
    assert '작업지시' not in shown and 'CMMS' not in shown and 'ERP' not in shown
    # 줄의 오른쪽 끝: 그 거래를 낳은 판단의 처리 건으로 가는 링크(모르는 판단의 거래에는 없다) — 누르면 줄이 펴지지 않고 그 처리 건이 열린다
    links = page.eval_on_selector_all('#txList details.tx > summary', "ss => ss.map(s => (s.querySelector('.go') || {dataset: {}}).dataset.openInst || '')")
    assert links == ['c3_spare.2', 'c3_spare.2', 'anomaly.1', '', '', ''], links
    page.locator('#txList details.tx > summary .go').nth(2).click()
    page.wait_for_function("state.tab === 'instances'")
    assert page.evaluate("location.hash").startswith('#/instances')
    page.goto(w.base + '/index.html#/process')
    page.wait_for_selector('#txList .event-record')
    assert page.evaluate("document.querySelectorAll('#txList details.tx[open]').length") == 0
    # 건수는 탭 이름 뒤에만: 숫자 카드가 없고, 탭이 거래 8건 · 지금 기록 3건을 말한다
    assert page.locator('#view-process .stat').count() == 0
    assert page.eval_on_selector_all('#bzTabs [role=tab]', 'ns => ns.map(n => n.innerText.replace(/\\s+/g, " ").trim())') == ['거래 기록 8', '지금 기록 3']
    page.click('#txList [data-tx-more]')
    assert page.locator('#txList details.tx').count() == 8 and page.locator('#txList [data-tx-more]').count() == 0
    # 줄을 누르면 그 줄 아래에 업무 시스템 · 누가, 남긴 기록(칸 이름과 값이 화면 말)과 원문(접힌 채)이 열린다. 입고는 발주를 고친 것이 아니라 새로 생긴 기록이다 — 발주와 견주는 표로 두면
    # 스물한 줄 가운데 열네 줄이 「–」이고 공급사 · 금액이 지워진 것처럼 읽혔다(2026-12-24 11회차 실습). 무엇을 누구에게서 받았는지만 발주에서 가져온다
    page.locator('#txList details.tx > summary').nth(0).click()
    opened = page.evaluate("(() => { const d = document.querySelector('#txList details.tx'); return [d.open, d.querySelector('.tx-body details.raw').open, d.querySelector('.tx-body > p').textContent, [...d.querySelectorAll('.tx-body tbody tr')].map(r => [...r.children].map(c => c.textContent))]; })()")
    assert opened[0] and not opened[1] and '담당자' in opened[2] and 'user:me' not in opened[2], opened[:3]
    diff = {r[0]: r[1:] for r in opened[3]}
    assert diff['수량'] == ['5개'] and diff['견적 불량률'] == ['12 %'] and '불량률' not in diff and diff['공급사'] and '조치 방법' not in diff and ['–'] not in diff.values(), diff
    page.wait_for_function("document.querySelector('#txList details.tx[open] .tx-body').innerText.includes('발주 PR-1의 물건을 받아 새로 만든 기록입니다')", timeout=5000)
    assert not [k for k in diff if k.isascii()], list(diff)      # 영문 칸 이름이 남지 않는다
    page.click('#bzTabs [data-bz-view="now"]')
    # 정비 관리 표도 같은 칸으로 — 정비 시점이 보인다
    assert page.eval_on_selector_all('#sysBoards table tbody tr:first-child td', 'ns => ns.map(n => n.textContent)')[:5] == ['WO-1', 'HYD-01', '오일 쿨러 점검(팬 최대 운전 뒤)', '일정 미정 — 정비 담당자가 정함', '접수됨']      # 할 일 자리에 승인한 조치의 이름을 쓰지 않는다 · 업무 DB의 상태 글(접수됨)은 화면 이름으로


SCEN_B = {'key': 'B', 'asset': 'HYD-02', 'pattern': 'PM_DUE', 'label': '정기 점검 도래', 'button': '정기 정비 시작', 'title': '정기 정비', 'alert': True,
          'facts': {'pm_since_h': 1950, 'pm_interval_h': 2000, 'pm_due_in_h': 50}, 'running': None, 'last': None, 'events': []}
SCEN_C = {'key': 'C', 'asset': 'HYD-03', 'pattern': 'SPARE_BELOW_MIN', 'label': '재고 보충 필요', 'button': '예비품 구매 시작', 'title': '예비품 구매', 'alert': True,
          'facts': {'part_no': 'P-PMP-SEAL', 'name': '펌프 축 씰 키트', 'available': 1, 'reorder_point': 2, 'need_qty': 6, 'on_order': 0}, 'running': None, 'last': None,
          'events': [{'act': 'delay', 'button': '공급사 납기 지연', 'enabled': False, 'why': '진행 중인 예비품 구매 처리 건이 없어 늦출 발주가 없습니다', 'path': '/api/scenario/C/delay'}]}

LAB_ROWS = '''() => [...document.querySelectorAll('#units .unit')].map(c => { const cb = c.getBoundingClientRect();
  const at = e => { const b = e.getBoundingClientRect(); return [Math.round(b.top - cb.top), Math.round(b.left - cb.left)]; };
  const kind = b => ({ degrade: '일으키기', 'biz-start': '일으키기', 'biz-event': '바깥 사건', restore: '되돌리기', 'biz-reset': '되돌리기' })[b.dataset.act];
  const btns = [...c.querySelectorAll('.lab-buttons > button')];
  return { asset: c.dataset.asset, top: Math.round(cb.top), height: Math.round(cb.height), buttons: btns.map(b => [kind(b), ...at(b)]), rows: new Set([...c.querySelectorAll('.lab-buttons > *')].map(b => at(b)[0])).size,
    lines: ['.card > header, :scope > header', '.lab-what', '.lab-fact', '.lab-buttons', '.lab-field > summary'].map(s => at(c.querySelector(s))[0]), fold: at(c.querySelector('.lab-field > summary')) }; })'''


def lab_world(w, **more):
    w.scen = {'scenarios': {'B': dict(SCEN_B, **more.get('B', {})), 'C': dict(SCEN_C, **more.get('C', {}))}, 'presses': {}, 'reset_button': '업무 데이터 초기화',
              'fault': FAULT}


def test_결함_시뮬레이션_카드_셋은_같은_종류의_단추가_같은_줄_같은_차례에_서고_줄_수가_같다(world):
    """사용자: 「업무데이터 초기화 등등은 일관성 있게 배치를 — 요소에 따라서 위치가 다르면 일관성 문제」. 바깥 사건 단추가 있는 HYD-03 카드만 단추가 두 줄이 되어
    [업무 데이터 초기화]의 자리가 카드마다 달랐다. 실제 브라우저에서 단추의 카드 안 자리로 잰다: 일으키기 · 되돌리기가 세 카드에서 같은 높이 · 같은 왼쪽 선에 서고,
    바깥 사건은 일으키기와 같은 줄의 둘째 칸에 서며(없는 카드는 그 자리가 빈다), 단추 줄 수와 카드 안의 줄 차례(머리 · 사건 이름 · 값 한 줄 · 단추 · 현장 패널)가 같다."""
    w, page = world, world.page
    lab_world(w)
    page.goto(w.base + '/index.html#/scenario')
    page.wait_for_selector("#units .unit[data-asset='HYD-03'] button[data-act='biz-event']")
    page.evaluate('document.fonts.ready')
    page.wait_for_timeout(300)

    def check(cards, rows):
        assert [c['asset'] for c in cards] == ['HYD-01', 'HYD-02', 'HYD-03']
        by = lambda c, kind: [b[1:] for b in c['buttons'] if b[0] == kind]
        assert [[b[0] for b in c['buttons']] for c in cards] == [['일으키기', '되돌리기'], ['일으키기', '되돌리기'], ['일으키기', '바깥 사건', '되돌리기']]      # 같은 차례(없는 것은 빠진다)
        for kind in ('일으키기', '되돌리기'):
            assert len({tuple(by(c, kind)[0]) for c in cards}) == 1, (kind, [by(c, kind) for c in cards])      # 카드 안 같은 높이 · 같은 왼쪽 선
        start, undo, event = by(cards[2], '일으키기')[0], by(cards[2], '되돌리기')[0], by(cards[2], '바깥 사건')[0]
        assert undo[0] > start[0] and undo[1] == start[1]                                               # 되돌리기는 일으키기 아랫줄의 같은 왼쪽 선
        assert [c['rows'] for c in cards] == [rows] * 3, [c['rows'] for c in cards]                         # 단추 줄 수가 세 카드에서 같다
        assert len({tuple(c['lines']) for c in cards}) == 1 and cards[0]['lines'] == sorted(cards[0]['lines']), [c['lines'] for c in cards]      # 줄의 차례와 높이가 같다
        return start, undo, event

    cards = page.evaluate(LAB_ROWS)
    start, undo, event = check(cards, 2)
    assert event[0] == start[0] and event[1] > start[1]                                                 # 바깥 사건은 일으키기와 같은 줄의 오른쪽 칸
    assert len({c['top'] for c in cards}) == 1 and len({c['height'] for c in cards}) == 1                   # 한 줄에 나란한 카드 셋은 높이가 같다
    # 카드가 좁아 단추 둘이 나란히 못 서는 폭: 단추가 한 칸으로 쌓여도 줄 수 · 차례가 같다(없는 바깥 사건의 자리는 빈 줄)
    page.set_viewport_size({'width': 1040, 'height': 900})
    try:
        page.wait_for_timeout(300)
        narrow = page.evaluate(LAB_ROWS)
        if len({c['top'] for c in narrow}) == 1:
            s2, u2, e2 = check(narrow, 3)
            assert s2[0] < u2[0] < e2[0] and s2[1] == e2[1] == u2[1]
            assert page.evaluate('document.documentElement.scrollWidth - innerWidth') <= 0
    finally:
        page.set_viewport_size({'width': 1440, 'height': 900})


def test_결함_시뮬레이션의_단추_이름은_잘리지_않고_되돌리기는_첫_칸보다_좁아지지_않는다(world):
    """06 화면 훑기(2026-11-20): 되돌리기 단추가 첫 칸 폭에 묶여 「업무 데이터 초…」로 잘려, 무엇을 되돌리는 단추인지 안 보였다(되돌리는 단추라 잘못 누르기 쉽다).
    실제 브라우저에서 화면 폭 넷(1280 — 실습 영상 녹화의 CSS 폭, 1366 · 1440 · 1920)마다 단추 글이 상자보다 넓은지 재고, 되돌리기가 첫 칸(일으키기)보다
    좁지 않으며 같은 왼쪽 선에 서는지 본다."""
    w, page = world, world.page
    lab_world(w)
    page.goto(w.base + '/index.html#/scenario')
    page.wait_for_selector("#units .unit[data-asset='HYD-03'] button[data-act='biz-event']")
    page.evaluate('document.fonts.ready')
    probe = """() => [...document.querySelectorAll('#units .unit')].map(c => { const b = a => c.querySelector(`.lab-buttons > button[data-act="${a}"]`);
      const start = b('degrade') || b('biz-start'), undo = b('restore') || b('biz-reset'), r = e => e.getBoundingClientRect();
      return { asset: c.dataset.asset, cut: [...c.querySelectorAll('.lab-buttons > button > span')].filter(s => s.scrollWidth > s.clientWidth + 1).map(s => s.textContent),
               undo: undo.innerText.trim(), wide: Math.round(r(undo).width) >= Math.round(r(start).width), left: Math.round(r(undo).left) === Math.round(r(start).left) }; })"""
    try:
        for width in (1280, 1366, 1440, 1920):
            page.set_viewport_size({'width': width, 'height': 900})
            page.wait_for_timeout(300)
            got = page.evaluate(probe)
            assert [c['undo'] for c in got] == ['쿨러 복구', '업무 데이터 초기화', '업무 데이터 초기화'], (width, got)
            assert all(not c['cut'] and c['wide'] and c['left'] for c in got), (width, got)
    finally:
        page.set_viewport_size({'width': 1440, 'height': 900})


def test_결함_시뮬레이션은_범위를_한_번만_말하고_단추의_도움말은_카드의_사건_이름과_값_줄을_덮지_않는다(world):
    """화면은 읽는 곳이 아니라 보고 누르는 곳이다: 「승인과 명령 관문을 거치지 않는다」는 화면에 한 번만 보이고, 설명 문단 대신 단추마다 도움말(올리거나 초점을 주면 나온다)이 있다.
    도움말은 뜨는 조각이 아니라 단추 줄 아래의 제자리 줄에 나온다 — 위에 뜨면 카드의 사건 이름 · 값 줄을, 아래에 뜨면 「현장 패널」 줄을 덮는다. 설비의 큰 값(큰 유온 · 눈금 막대 · 값 세 칸)은 이 화면에 없다(실시간 모니터링 한 곳)."""
    w, page = world, world.page
    lab_world(w)
    page.goto(w.base + '/index.html#/scenario')
    page.wait_for_selector("#units .unit[data-asset='HYD-03'] button[data-act='biz-event']")
    page.evaluate('document.fonts.ready')
    for card in page.locator('#units .unit details').all():      # 접기를 모두 펴도 되풀이되지 않는다
        card.evaluate('d => { d.open = true; }')
    page.wait_for_function("() => [...document.querySelectorAll('#units .unit')].every(c => c.querySelector('.lab-hint').getBoundingClientRect().top >= c.querySelector('.lab-panel').getBoundingClientRect().bottom)", timeout=5000)      # 접기가 다 펴진 뒤에 잰다(펴지는 동안에는 아래 줄이 따라 내려오는 중이다)
    text = page.inner_text('#view-scenario')
    assert text.count('승인과 명령 관문을 거치지 않고 가상 설비에 바로 적용됩니다') == 1 and text.count('명령 관문') == 1
    assert page.locator('#units .unit-big, #units .gauge, #units .unit-grid').count() == 0
    # 카드에 늘 보이는 글은 사건 이름 한 줄과 그 사건이 보는 값 한 줄 — 문단이 없다
    assert page.eval_on_selector_all("#units .lab-what, #units .lab-fact", "ns => ns.length === 6 && ns.every(n => n.getBoundingClientRect().height <= (n.matches('.lab-fact') ? 41 : 26) && n.scrollHeight <= n.clientHeight + 1)")      # 값 줄은 두 줄까지 — 말줄임으로 자르지 않는다
    assert page.inner_text("#units .unit[data-asset='HYD-01'] .lab-fact") == '유온 48.0 ℃ · 쿨러 성능 100 %'
    assert page.inner_text("#units .unit[data-asset='HYD-02'] .lab-fact") == '운전 1,950시간 · 정비 주기 2,000시간 · 기한까지 50시간'
    assert page.inner_text("#units .unit[data-asset='HYD-01'] .repeat-guide") == ''      # 그 상황이 아니면 안내 줄이 없다
    # 아래 고정 줄(처리 건으로 가는 길)은 진행 중인 처리 건이 있는 카드에만 나타난다 — 「열린 처리 건 없음」으로 빈 자리를 지키지 않는다
    assert page.eval_on_selector_all('#units .unit > footer', 'fs => fs.length === 3 && fs.every(f => f.getBoundingClientRect().height === 0)') and '열린 처리 건 없음' not in text
    # 도움말: 주입 단추에 초점을 주면(키보드로도 닿는다) 그 단추가 하는 일이 단추 아래에 뜬다 — 카드의 머리 줄 · 사건 이름 · 값 줄과 겹치지 않는다
    button = "#units .unit[data-asset='HYD-01'] button[data-act='degrade']"
    tip = page.get_attribute(button, 'data-tooltip')
    assert tip and '경보' in tip
    page.focus(button)
    page.keyboard.press('Shift+Tab'); page.keyboard.press('Tab')      # 키보드로 옮겨 온 초점
    assert page.evaluate("sel => document.activeElement === document.querySelector(sel) && document.activeElement.matches(':focus-visible')", button)
    # 도움말은 뜨는 조각이 아니라 단추 줄 아래의 제자리 줄에 나온다: 카드의 머리 줄 · 사건 이름 · 값 줄 · 단추 · 「현장 패널」 줄 어느 것도 덮지 않고, 글이 나와도 아래 줄이 밀리지 않는다
    seen = """sel => { const b = document.querySelector(sel), card = b.closest('.unit'), hint = card.querySelector('.lab-hint'), R = n => { const q = n.getBoundingClientRect(); return [q.left, q.top, q.right, q.bottom]; }, h = R(hint);
      const others = [...card.querySelectorAll(':scope > header, .lab-what, .lab-fact, .lab-buttons > *, details > summary, .lab-panel .field, .lab-manual > *, .lab-panel dl')].map(R);
      return { text: hint.textContent, bubble: getComputedStyle(b, '::before').display, box: h, fold: R(card.querySelector('details > summary'))[1], card: Math.round(card.getBoundingClientRect().height),
        ink: parseFloat(getComputedStyle(hint).fontSize), lines: Math.round(hint.scrollHeight / parseFloat(getComputedStyle(hint).lineHeight)), fits: hint.scrollHeight <= hint.clientHeight + 1,
        covers: others.filter(q => q[0] < h[2] && h[0] < q[2] && q[1] < h[3] - 0.5 && h[1] < q[3] - 0.5).length }; }"""
    shown = page.evaluate(seen, button)
    assert shown['text'] == tip and shown['bubble'] == 'none' and shown['covers'] == 0 and shown['fits'] and shown['ink'] >= 12, shown
    page.mouse.move(1, 1); page.keyboard.press('Shift+Tab')
    gone = page.evaluate(seen, button)
    assert gone['text'] == '' and gone['fold'] == shown['fold'] and gone['box'] == shown['box'], (gone, shown)      # 초점이 떠나면 비우고, 줄은 제자리다
    page.hover(button)
    assert page.evaluate(seen, button)['text'] == tip      # 마우스를 올려도 같은 줄에 나온다
    page.mouse.move(1, 1)
    assert page.evaluate(seen, button)['text'] == ''
    # 「현장 패널」 안 단추의 도움말도 같은 제자리 줄에 나온다(뜨는 조각이면 옆 단추를 덮는다 — 2026-11-16). 운전 모드 칸 · 옆 단추 · 상태 줄 어느 것도 덮지 않는다
    fan = "#units .unit[data-asset='HYD-01'] button[data-act='fan']"
    page.hover(fan)
    inside = page.evaluate(seen, fan)
    assert inside['text'] == page.get_attribute(fan, 'data-tooltip') and inside['bubble'] == 'none' and inside['covers'] == 0 and inside['fits'], inside
    assert inside['card'] == shown['card']      # 글이 나와도 카드 높이가 바뀌지 않는다
    page.mouse.move(1, 1)
    # 도움말 자리를 단추 줄과 「현장 패널」 사이에 비워 두지 않는다(카드 가운데의 빈 띠) — 「현장 패널」 줄은 마지막 단추 줄 바로 아래에 붙는다
    gaps = page.eval_on_selector_all('#units .unit', "cs => cs.map(c => Math.round(c.querySelector('details > summary').getBoundingClientRect().top - Math.max(...[...c.querySelectorAll('.lab-buttons > .btn')].map(b => b.getBoundingClientRect().bottom))))")
    assert len(set(gaps)) == 1 and 0 <= gaps[0] <= 16, gaps
    # 결함이 걸린 채 새 경보가 나지 않는 상황이 되면 그때만 한 줄
    w.units['HYD-01'] = unit('HYD-01', ts1=50.0, health=0.55)
    page.wait_for_function("document.querySelector(\"#units .unit[data-asset='HYD-01'] .repeat-guide\").textContent.includes('쿨러 복구')", timeout=8000)
    assert page.inner_text("#units .unit[data-asset='HYD-01'] .lab-fact") == '유온 50.0 ℃ · 쿨러 성능 55 %'
    # 설비 초기화는 화면 머리의 더 보기(「…」) 안에 있다 — 누르면 먼저 묻는다
    assert not page.is_visible('#btnReset')
    page.click('#scenarioHeadMore-trigger'); page.click('#btnReset')
    page.wait_for_selector('dialog.confirm-dialog[open] button[value=ok]', state='attached')
    assert '설비 3기를 정상 운전점으로' in page.inner_text('dialog.confirm-dialog[open] form')


RESET_DONE = {'ok': True, 'button': '설비 초기화', 'at': '2026-11-24T01:00:00+00:00'}
NOT_RECORDED = '진행 중인 처리 건 1건에 이 누름을 기록하지 못했습니다 — 까닭: OperationalError: 업무 DB 연결이 끊김'


@pytest.mark.parametrize('status, answer, line, failed', [
    (200, dict(RESET_DONE, instances=['c3_cooling.7'], record_error=None), '설비 3기를 정상 운전점으로 되돌렸습니다 · 진행 중인 처리 건 1건에 기록했습니다', False),
    (200, dict(RESET_DONE, instances=[], record_error=NOT_RECORDED), f'설비 3기를 정상 운전점으로 되돌렸습니다. 다만 {NOT_RECORDED}', True),
    (502, {'detail': '설비 시뮬레이터(plant-sim)에 닿지 못했습니다(/api/reset): URLError: 연결 거부'},
     '설비를 되돌리지 못했습니다: 설비 시뮬레이터(plant-sim)에 닿지 못했습니다(/api/reset): URLError: 연결 거부', True),
], ids=['되돌리고 기록함', '되돌렸지만 처리 건에 기록하지 못함', '되돌리지 못함'])
def test_설비_초기화의_결과_줄은_설비를_되돌렸는지와_처리_건에_기록했는지를_따로_말한다(world, status, answer, line, failed):
    """검토 나-3: 서버가 설비를 되돌린 뒤 처리 건 기록에 실패하면 화면이 「설비 초기화 실패」라고 했다 — 설비는 이미 되돌려졌다. 서버는 설비를 먼저
    되돌리고(되돌리지 못했으면 요청이 실패한다), 되돌린 뒤 기록하지 못한 까닭은 record_error 로 준다. 화면의 한 줄이 그 둘을 따로 말한다."""
    w, page = world, world.page
    lab_world(w)
    page.route('**/svc/process/api/scenario/plant-reset', lambda route: route.fulfill(status=status, content_type='application/json', body=json.dumps(answer)))
    page.goto(w.base + '/index.html#/scenario')
    page.wait_for_selector("#units .unit[data-asset='HYD-01'] button[data-act='degrade']")
    page.click('#scenarioHeadMore-trigger'); page.click('#btnReset')
    page.click('dialog.confirm-dialog[open] button[value=ok]')
    page.wait_for_function("!document.querySelector('#scenarioMsg').textContent.includes('되돌리는 중') && document.querySelector('#scenarioMsg').textContent.trim()", timeout=8000)
    assert page.inner_text('#scenarioMsg').strip() == line
    assert (page.get_attribute('#scenarioMsg', 'data-tone') == 'danger') is failed


def test_진행_중인_처리_건이_있는_업무_사건의_시작_단추는_꺼져_있고_서버가_겹쳐_열기를_거절하면_그_처리_건으로_가는_길을_준다(world):
    """한 바퀴 23: 정기 정비 처리 건이 진행 중인데 [정기 정비 시작]이 켜져 있어 누르면 409 가 났다. 누를 수 없으면 꺼 두고 까닭을 한 줄로 말하며,
    그 건으로 가는 길(카드 아래 고정 줄 「처리 건에서 보기」)을 둔다. 화면이 아직 모르는 사이에 눌러 서버가 409 로 거절하면, 까닭 옆에 그 처리 건으로 가는 링크가 붙는다."""
    w, page = world, world.page
    running = {'instance': 'c3_pm.1', 'status': 'RUNNING', 'started_at': '2026-11-14T00:08:43Z', 'ended_at': None, 'outcome': None}
    posts = []
    page.on('request', lambda r: posts.append(r.url) if r.method == 'POST' else None)
    lab_world(w, B={'running': running, 'last': running})
    page.goto(w.base + '/index.html#/scenario')
    start = page.locator("#units .unit[data-asset='HYD-02'] button[data-act='biz-start']")
    start.wait_for(timeout=8000)
    assert start.get_attribute('aria-disabled') == 'true' and '진행 중인 처리 건이 있어' in start.get_attribute('data-tooltip')
    go = page.locator("#units .unit[data-asset='HYD-02'] > footer .go")
    assert go.is_visible() and go.inner_text().strip() == '처리 건에서 보기' and go.get_attribute('data-open-inst') == 'c3_pm.1'      # 그 건으로 가는 길
    assert not page.locator("#units .unit[data-asset='HYD-03'] > footer").is_visible()                                            # 진행 중인 건이 없는 카드에는 그 줄이 없다
    # 아래 고정 줄이 있는 카드와 없는 카드에서 단추 · 현장 패널 접기의 높이가 같다
    cards = page.evaluate(LAB_ROWS)
    assert len({tuple(c['lines']) for c in cards}) == 1 and len({c['height'] for c in cards}) == 1, cards
    start.click(force=True)
    page.wait_for_function("document.querySelector('#scenarioMsg').textContent.includes('진행 중인 처리 건이 있어')", timeout=8000)
    assert not any('/api/scenario/B/start' in u for u in posts), posts                   # 서버에 409 를 받으러 가지 않는다
    # 화면이 아직 모를 때(다른 창에서 막 시작했다): 눌리고, 서버의 409 를 까닭 + 그 처리 건 링크로 보인다
    lab_world(w)
    w.conflict = {'detail': 'HYD-02 정기 정비 처리 건이 이미 진행 중입니다', 'instance': 'c3_pm.1', 'started_at': '2026-11-14T00:08:43Z'}
    page.wait_for_function("document.querySelector(\"#units .unit[data-asset='HYD-02'] button[data-act='biz-start']\").getAttribute('aria-disabled') !== 'true'", timeout=8000)
    page.click("#units .unit[data-asset='HYD-02'] button[data-act='biz-start']")
    page.wait_for_selector('#scenarioMsg a.go')
    assert '이미 진행 중입니다' in page.inner_text('#scenarioMsg') and page.get_attribute('#scenarioMsg', 'data-tone') == 'danger'
    assert page.get_attribute('#scenarioMsg a.go', 'href') == '#/instances/c3_pm.1' and page.inner_text('#scenarioMsg a.go').strip().endswith('처리 건에서 보기')
    page.click('#scenarioMsg a.go')
    page.wait_for_function("location.hash === '#/instances/c3_pm.1'")


def test_누르자마자_다른_화면으로_옮겨도_돌아오면_보내는_중이_아니라_결과가_적혀_있다(world):
    """11회차 녹화(2026-12-26): [예비품 구매 시작]을 누르고 바로 처리 건 화면으로 옮겼더니, 서버의 답이 그 뒤에 와서 그 건이 다 끝난 뒤 돌아와도 「HYD-03 요청을 보내는 중」이 남아 있었다."""
    w, page = world, world.page
    lab_world(w)
    held = []
    page.route('**/svc/process/api/scenario/C/start', lambda route: held.append(route))      # 서버의 답을 붙잡아 둔다
    page.goto(w.base + '/index.html#/scenario')
    page.click("#units .unit[data-asset='HYD-03'] button[data-act='biz-start']")
    page.wait_for_function("document.querySelector('#scenarioMsg').textContent === 'HYD-03 요청을 보내는 중'")
    page.click("#sidebar a[data-tab='instances']")
    page.wait_for_selector('#view-instances.active')
    held[0].fulfill(status=200, content_type='application/json', body=json.dumps(
        {'scenario': 'C', 'alertId': 'SPARE-1', 'definition': 'c3_spare', 'instance': 'c3_spare.1', 'incident': 'INC-1', 'evidence': {'available': 1}}))
    page.wait_for_function("!document.querySelector('#scenarioMsg').textContent.includes('보내는 중')", timeout=8000)
    open_screen(page, 'scenario')
    assert page.inner_text('#scenarioMsg').strip() == 'HYD-03 예비품 구매 처리 건 시작 · 가용 1개'


def test_실시간_모니터링의_설비_카드는_열린_처리_건이_있을_때만_아래_줄을_갖는다(world):
    """「열린 처리 건 없음」 줄로 빈 자리를 지키지 않는다(상태일 때만 나타난다). 설비의 큰 값은 이 화면에 있다."""
    w, page = world, world.page
    w.incidents = [{'id': 'INC-b', 'asset': 'HYD-02', 'alertId': 'ALT-b', 'state': 'AWAITING_APPROVAL', 'terminal': False, 'created': '2026-01-01T01:00:00Z'}]
    page.goto(w.base + '/index.html#/trends')
    page.wait_for_selector("#monUnits .unit[data-asset='HYD-02'] > footer .go")
    page.wait_for_function("document.querySelector(\"#monUnits .unit[data-asset='HYD-02'] > footer\").getBoundingClientRect().height > 0", timeout=8000)
    feet = page.eval_on_selector_all('#monUnits .unit', "cs => Object.fromEntries(cs.map(c => [c.dataset.asset, c.querySelector(':scope > footer').getBoundingClientRect().height > 0]))")
    assert feet == {'HYD-01': False, 'HYD-02': True, 'HYD-03': False}
    assert page.get_attribute("#monUnits .unit[data-asset='HYD-02'] > footer .go", 'data-open-incident') == 'INC-b' and '열린 처리 건 없음' not in page.inner_text('#view-trends')
    big = page.eval_on_selector_all('#monUnits .unit-big', 'ns => ns.map(n => n.innerText.replace(/\\s+/g, ""))')
    assert big == ['48.0℃'] * 3 and page.locator('#monUnits .gauge').count() == 3
    tops = page.eval_on_selector_all('#monUnits .unit', "cs => cs.map(c => [Math.round(c.getBoundingClientRect().top), Math.round(c.querySelector('.unit-grid').getBoundingClientRect().top)])")
    assert len({tuple(t) for t in tops}) == 1, tops      # 아래 줄이 있는 카드와 없는 카드에서 값의 자리가 같다
    w.incidents = []
    page.wait_for_function("document.querySelector(\"#monUnits .unit[data-asset='HYD-02'] > footer\").getBoundingClientRect().height === 0", timeout=8000)


def test_오일_분석_입력은_폼_한_칸이고_보낸_결과가_폼_아래에_나오며_처리_건이_열리면_그리로_가는_길을_준다(world):
    """빈 오른쪽 결과 칸을 두지 않는다 — 결과는 보낸 뒤에만, 폼 바로 아래에 나타난다. 기준 이탈을 보내 처리 건이 열리면 결과 카드의 아래 고정 줄에 「처리 건에서 보기」가 있다."""
    w, page = world, world.page
    w.extra['/svc/process/api/human-alerts/form'] = {'assets': ['HYD-01', 'HYD-02', 'HYD-03'], 'patterns': [{'code': 'OIL_ANALYSIS', 'items': [{'key': 'tan', 'text': '산가 TAN', 'unit': 'mgKOH/g'}, {'key': 'water', 'text': '수분', 'unit': 'ppm'}]}]}
    w.extra['/svc/process/api/users/me'] = {'id': 'user:me', 'name': '담당자', 'roles': []}
    errors = []
    page.on('console', lambda m: errors.append(m.text) if m.type == 'error' and 'UI.toast' in m.text else None)
    page.goto(w.base + '/index.html#/oil')
    page.wait_for_selector('#oilSend')
    page.evaluate("window.hydInbox.me = () => ({ id: 'user:me', name: '담당자', roles: [] }); window.dispatchEvent(new Event('hyd:me'))")
    page.wait_for_function("!document.querySelector('#oilSend').disabled")
    # 폼 한 칸: 결과 자리(빈 상태 문단 · 오른쪽 칸)가 없고, 입력 칸의 왼쪽 선 · 폭이 같으며, 주 단추가 칸 맨 아래 칸 폭 가득이다
    assert page.locator('#oilView .oil-result, #oilView .empty, #oilView .io-out').count() == 0
    shape = page.evaluate("""() => { const f = document.querySelector('.oil-form').getBoundingClientRect(), R = e => e.getBoundingClientRect();
      const ins = [...document.querySelectorAll('.oil-form select, .oil-form input[type=number], .oil-form textarea')].map(R), b = R(document.querySelector('#oilSend'));
      return { lefts: new Set(ins.map(r => Math.round(r.left))).size, widths: new Set(ins.map(r => Math.round(r.width))).size, full: Math.abs(b.width - f.width) < 2, last: b.top > Math.max(...ins.map(r => r.bottom)), w: f.width }; }""")
    assert shape['lefts'] == 1 and shape['widths'] == 1 and shape['full'] and shape['last'] and shape['w'] <= 520, shape
    # 필수 칸을 비운 채 보내면 요청 없이 그 자리에 까닭
    page.click('#oilSend')
    assert '설비를 고르세요' in page.inner_text('.oil-why')
    page.select_option('#oilAsset', 'HYD-02'); page.select_option('#oilItem', 'tan'); page.check("input[name=oilOut][value='1']")
    w.oil = {'raised': True, 'reason': '산가 TAN 기준 이탈 — 센서 경보와 같은 경로로 경보를 보냈습니다', 'definition': {'name': '받는 흐름이 없는 경보 검토', 'version': '1.1'}, 'route': 'triage', 'route_text': '이 경보를 여는 배포 흐름이 없어 사람 검토로 갔습니다', 'instance': 'alert_triage.9'}
    page.click('#oilSend')
    page.wait_for_selector('.oil-result footer .go')
    out = page.evaluate("""() => { const f = document.querySelector('.oil-form').getBoundingClientRect(), r = document.querySelector('.oil-result').getBoundingClientRect(); return { below: r.top >= f.bottom, left: Math.round(r.left - f.left), w: Math.round(r.width - f.width) }; }""")
    assert out == {'below': True, 'left': 0, 'w': 0}, out
    assert '경보를 만들었습니다' in page.inner_text('.oil-result header') and '받는 흐름이 없는 경보 검토' in page.inner_text('.oil-result')
    assert w.sent_oil['asset'] == 'HYD-02' and w.sent_oil['out_of_spec'] is True and w.sent_oil['by'] == 'user:me'
    assert not errors, errors      # 보낸 뒤의 알림이 모르는 색 이름으로 콘솔 오류를 내지 않는다
    go = page.locator('.oil-result footer .go')
    assert go.inner_text().strip() == '처리 건에서 보기' and go.get_attribute('data-open-inst') == 'alert_triage.9'
    go.click()
    page.wait_for_function("state.tab === 'instances'")
    # 기준 안: 경보를 만들지 않았다는 결과가 같은 자리에, 가는 길 없이
    page.goto(w.base + '/index.html#/oil')
    page.wait_for_selector('#oilSend')
    page.evaluate("window.hydInbox.me = () => ({ id: 'user:me', name: '담당자', roles: [] }); window.dispatchEvent(new Event('hyd:me'))")
    page.select_option('#oilAsset', 'HYD-02'); page.select_option('#oilItem', 'tan'); page.check("input[name=oilOut][value='0']")
    w.oil = {'raised': False, 'reason': '산가 TAN이 기준 안이라 경보를 만들지 않았습니다'}
    page.click('#oilSend')
    page.wait_for_selector('.oil-result')
    assert '경보를 만들지 않았습니다' in page.inner_text('.oil-result header') and page.locator('.oil-result footer').count() == 0


def test_목록과_상세_조건과_결과는_같은_두_칸_뼈대다(world):
    """화면 정돈 6단계: 목록 + 상세(.split)와 조건 → 결과(.io)는 한 뼈대다 — 왼쪽 칸 │ 세로 선 하나 │ 오른쪽 칸. 화면마다 칸 폭 · 선의 자리가 같고, 칸을 상자(테두리)에 넣지 않는다.
    전에는 조건 칸만 테두리 상자(320px)였고 목록 화면은 선으로 가른 칸(340px)이라 같은 틀의 화면이 서로 다른 제품처럼 보였다."""
    w, page = world, world.page

    def frame(tab, sel):
        page.goto(w.base + f'/index.html#/{tab}')
        page.wait_for_selector(f'#view-{tab}.active {sel}')
        return page.evaluate("""sel => { const f = document.querySelector(sel), [a, b] = f.children, ra = a.getBoundingClientRect(), rb = b.getBoundingClientRect(), ca = getComputedStyle(a), cb = getComputedStyle(b);
          const first = [...a.querySelectorAll('*')].find(n => n.getBoundingClientRect().height > 0) || a;      // 왼쪽 칸에서 처음 보이는 것(거르기 · 묶음 머리 · 목록 · 칸 이름 — 화면마다 다르다)
          return { left: Math.round(ra.left), split: Math.round(rb.left), line: cb.borderLeftWidth,
                   boxed: [ca.borderTopWidth, ca.borderRightWidth, ca.borderBottomWidth, ca.borderLeftWidth, cb.borderTopWidth, cb.borderRightWidth, cb.borderBottomWidth].some(x => x !== '0px'),
                   firstTop: Math.round(first.getBoundingClientRect().top - ra.top) }; }""", f'#view-{tab} {sel}')
    frames = [frame('skills', '.split'), frame('instances', '.split'), frame('decision', '.io')]
    assert len({(f['left'], f['split']) for f in frames}) == 1, frames      # 왼쪽 선과 세로 선의 자리가 세 화면에서 같다
    assert all(f['line'] == '1px' and not f['boxed'] for f in frames), frames
    assert all(f['firstTop'] == 0 for f in frames), str([f['firstTop'] for f in frames]) + ' '                # 왼쪽 칸의 첫 줄(거르기 · 칸 이름)이 칸 맨 위에서 시작한다
    # 좁은 폭에서는 두 칸이 위아래로 쌓이고 세로 선 대신 가로 선 하나
    page.set_viewport_size({'width': 900, 'height': 900})
    try:
        f = frame('decision', '.io')
        stacked = page.evaluate("() => { const [a, b] = document.querySelector('#view-decision .io').children; return b.getBoundingClientRect().top >= a.getBoundingClientRect().bottom && getComputedStyle(b).borderTopWidth === '1px'; }")
        assert stacked and f['line'] == '0px', f
    finally:
        page.set_viewport_size({'width': 1440, 'height': 900})


def test_시스템_구성_그림_아래에_현업_공장과_다른_곳_여섯_줄이_가려지지_않고_보인다(world):
    """화면이 범위를 정직하게 말하는 자리(layers.js SYS_DIFFS — 인증 · 영역 경계 · 한 프로그램 · 탐지 …). 목록이 사전에만 있고 화면에 안 그려지거나,
    그려졌는데 그림 · 다른 줄에 가려져 읽히지 않으면 학생은 이 구성을 현업 그대로라고 믿는다. 실제 브라우저에서 여섯 줄이 저마다 이름과 한 문장을 갖고,
    창 폭 안에 있으며, 서로 겹치지 않고, 그림(#stack) 아래에 놓이는지 잰다. 무엇을 말하는지는 사전의 줄 수와 화면의 줄 수 · 글을 대어 본다."""
    w, page = world, world.page
    page.goto(w.base + '/index.html#/home')
    page.wait_for_selector('#sysDiffs .sys-diff', timeout=15000)
    page.evaluate('document.fonts.ready')
    want = page.evaluate("SYS_DIFFS.map(d => [d.name, [...d.here, '현업 ' + d.real].join('\\n\\n')])")
    got = page.evaluate('''() => { const stack = document.querySelector('#stack').getBoundingClientRect();
      const rows = [...document.querySelectorAll('#sysDiffs .sys-diff')];
      const out = rows.map(n => { const b = n.getBoundingClientRect(), c = getComputedStyle(n);      // 자리는 스크롤하기 전 한 번에 잰다(같은 기준)
        return { name: n.querySelector('dt').innerText.trim(), text: n.querySelector('dd').innerText.trim(), box: [b.left, b.top, b.right, b.bottom],
                 shown: c.display !== 'none' && c.visibility !== 'hidden' && b.width > 40 && b.height > 10, inView: b.left >= 0 && b.right <= innerWidth + 1,
                 clipped: n.querySelector('dd').scrollWidth > n.querySelector('dd').clientWidth + 1, belowStack: b.top >= stack.bottom - 1 }; });
      rows.forEach((n, i) => { n.scrollIntoView({ block: 'center', behavior: 'instant' }); const b = n.getBoundingClientRect(), top = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2);
        out[i].onTop = !!top && n.contains(top); });      // 그 줄을 창 가운데로 데려왔을 때 맨 위에 그려진 것이 그 줄이다(다른 것에 덮이지 않는다)
      return out; }''')
    assert len(want) == 6 and [[g['name'], g['text']] for g in got] == want                    # 사전의 여섯 줄이 그대로, 빠짐없이
    bad = [(g['name'], k) for g in got for k in ('shown', 'onTop', 'inView', 'belowStack') if not g[k]] + [(g['name'], 'clipped') for g in got if g['clipped']]
    assert not bad, bad
    hit = lambda a, b: a[0] < b[2] - 1 and b[0] < a[2] - 1 and a[1] < b[3] - 1 and b[1] < a[3] - 1
    assert not [(a['name'], b['name']) for i, a in enumerate(got) for b in got[i + 1:] if hit(a['box'], b['box'])]      # 줄끼리 겹치지 않는다
    said = ' '.join(g['name'] + ' ' + g['text'] for g in got)
    assert all(k in said for k in ('인증', '영역', '한 프로그램', '탐지')), said                  # 인증 · 영역 경계 · 한 프로그램 · 탐지를 말한다


@pytest.mark.parametrize('facts, want, never', [
    ({'available': 1, 'reorder_point': 2, 'need_qty': 6, 'on_order': 0}, ['가용 1개 < 재주문점 2개', '필요 수량 6개'], ['≥', '읽지 못했습니다']),
    ({'available': 7, 'reorder_point': 2, 'need_qty': 0, 'on_order': 6}, ['가용 7개 ≥ 재주문점 2개', '보충할 수량 없음', '발주 중 6개'], ['<', '필요 수량']),
    ({'available': 2, 'reorder_point': 2, 'need_qty': 0, 'on_order': 0}, ['가용 2개 ≥ 재주문점 2개', '보충할 수량 없음'], ['<', '발주 중', '필요 수량']),
    ({'available': None, 'reorder_point': None, 'need_qty': None, 'on_order': None}, ['재고 값을 읽지 못했습니다'], ['<', '≥', '필요 수량', '없음']),
])
def test_결함_시뮬레이션의_재고_줄은_가용과_재주문점의_크기에_따라_갈리고_값이_없으면_읽지_못했다고_말한다(world, facts, want, never):
    """전에는 재고가 재주문점 위로 올라온 뒤(발주가 열린 뒤 · 입고 뒤)에도 「가용 7개 < 재주문점 2개 — 필요 수량 0개」를 그렸다 — 숫자와 부등호가 서로 어긋난다.
    서버가 준 값(GET /api/scenario/status 의 facts)에 따라 실제 화면의 HYD-03 카드 값 줄이 무엇을 말하는지 본다."""
    w, page = world, world.page
    lab_world(w, C={'facts': {'part_no': 'P-PMP-SEAL', 'name': '펌프 축 씰 키트', **facts}})
    page.goto(w.base + '/index.html#/scenario')
    page.wait_for_selector("#units .unit[data-asset='HYD-03'] button[data-act='biz-start']")
    line = page.evaluate('''() => { const card = document.querySelector("#units .unit[data-asset='HYD-03']"); const start = card.querySelector("button[data-act='biz-start']").getBoundingClientRect();
      const ps = [...card.querySelectorAll('.lab-exp > p')].filter(n => (n.textContent || '').includes('펌프 축 씰 키트') && n.getBoundingClientRect().bottom <= start.top + 1);
      return ps.map(n => n.textContent.trim()); }''')
    assert len(line) == 1, line                                                              # 값 줄은 단추 위 한 줄
    assert all(x in line[0] for x in want) and not [x for x in never if x in line[0]], line


@pytest.mark.parametrize('state, want', [
    ({'alert': True, 'last': {'instance': 'c3.1', 'status': 'COMPLETED', 'ended_at': '2026-01-01T00:05:00Z', 'outcome': '반려'}}, 'label'),      # 반려 뒤에도 표시가 켜져 있다 — 알약은 그 표시다
    ({'alert': False, 'last': {'instance': 'c3.1', 'status': 'COMPLETED', 'ended_at': '2026-01-01T00:05:00Z', 'outcome': '정상'}}, ''),          # 처리돼 표시가 꺼졌다 — 알약이 없다
    ({'alert': True, 'running': {'instance': 'c3.2'}, 'last': {'instance': 'c3.1', 'status': 'COMPLETED', 'ended_at': '2026-01-01T00:05:00Z', 'outcome': '미달'}}, '처리 중'),
])
def test_업무_사건_카드의_알약은_지금_표시와_처리_중만_말하고_끝난_처리_건의_결과를_따로_보이지_않는다(world, state, want):
    """대역(2026-11-16): 반려 뒤 HYD-02 · HYD-03 카드의 알약이 「반려」였고, 그 아래 값 줄(「가용 1개 < 재주문점 2개」)과 함께 「반려돼서 재고가 그대로」로 읽혔다. 서버는 그때도
    표시가 켜져 있다고 말한다(alert). 사건 한 건의 결과는 처리 건 화면 한 곳에 있다 — 카드의 알약은 서버가 준 지금 표시(alert · label)와 진행 중인 건(running)만 따른다."""
    w, page = world, world.page
    lab_world(w, B=state, C=state)
    page.goto(w.base + '/index.html#/scenario')
    page.wait_for_selector("#units .unit[data-asset='HYD-03'] button[data-act='biz-start']")
    page.wait_for_timeout(300)
    for asset, scen in (('HYD-02', w.scen['scenarios']['B']), ('HYD-03', w.scen['scenarios']['C'])):
        card = page.locator(f"#units .unit[data-asset='{asset}']")
        assert card.locator('.biz-alert').inner_text().strip() == (scen['label'] if want == 'label' else want), asset
        assert scen['last']['outcome'] not in card.locator('.lab-exp').inner_text(), asset      # 끝난 건의 결과 낱말이 카드에 없다
        assert card.locator(':scope > footer a.go').is_visible() == bool(scen.get('running')), asset      # 처리 건으로 가는 길은 진행 중인 건이 있을 때만


def test_표시가_꺼진_업무_사건의_시작_단추는_꺼져_있고_까닭이_이미_처리됐다는_것과_초기화를_말하며_표시를_모를_때는_켜_둔다(world):
    """대역 뒤(2026-11-16): 처리가 끝나 표시가 꺼진 카드에서 [정기 정비 시작]이 눌렸고 서버가 409(「표시가 없습니다 — 이미 처리됐습니다」)로 거절했다. 끝난 건의 결과 알약을 걷은 뒤로는
    누르기 전에 알 길이 값 한 줄뿐이었다. 서버가 준 상태(alert 가 false · 진행 중인 건 없음)면 단추가 꺼져 있고, 올렸을 때의 줄과 누른 뒤의 한 줄이 까닭과 되돌리는 단추의 이름(서버가 준 reset_button)을
    말하며 서버로 가지 않는다. 표시가 켜진 카드는 그대로 눌리고, 업무 시스템을 못 읽어 표시를 모르는 카드(alert 가 null · error)는 「이미 처리됨」이라고 지어내지 않고 켜 둔다."""
    w, page = world, world.page
    done = {'instance': 'c3_pm.1', 'status': 'COMPLETED', 'ended_at': '2026-01-01T00:05:00Z', 'outcome': '정상'}
    lab_world(w, B={'alert': False, 'last': done})
    posts = []
    page.on('request', lambda r: posts.append(r.url) if r.method == 'POST' else None)
    page.goto(w.base + '/index.html#/scenario')
    off = page.locator("#units .unit[data-asset='HYD-02'] button[data-act='biz-start']")
    on = page.locator("#units .unit[data-asset='HYD-03'] button[data-act='biz-start']")
    off.wait_for(timeout=8000)
    cur = lambda loc: loc.evaluate('b => getComputedStyle(b).cursor')
    assert off.get_attribute('aria-disabled') == 'true' and cur(off) != 'pointer', cur(off)
    assert on.get_attribute('aria-disabled') is None and cur(on) == 'pointer'                       # 표시가 켜진 사건은 그대로 누를 수 있다
    off.hover()
    hint = page.locator("#units .unit[data-asset='HYD-02'] .lab-hint")
    page.wait_for_function("""() => document.querySelector("#units .unit[data-asset='HYD-02'] .lab-hint").innerText.includes('이미 처리됐습니다')""", timeout=4000)
    said = hint.inner_text()
    assert '「정기 점검 도래」 표시가 꺼져 있습니다' in said and '[업무 데이터 초기화]' in said, said
    cards = page.evaluate(LAB_ROWS)
    assert len({c['height'] for c in cards}) == 1 and len({c['top'] for c in cards}) == 1, cards      # 까닭 글이 도움말 줄(두 줄)에 들어가 그 카드만 길어지지 않는다
    off.click(force=True)
    page.wait_for_function("document.querySelector('#scenarioMsg').textContent.includes('이미 처리됐습니다')", timeout=8000)
    msg = page.inner_text('#scenarioMsg')
    assert '[정기 정비 시작]을 지금 누를 수 없습니다' in msg and '[업무 데이터 초기화]' in msg and page.get_attribute('#scenarioMsg', 'data-tone') == 'danger', msg
    assert not any('/api/scenario/B/start' in u for u in posts), posts                               # 서버에 409 를 받으러 가지 않는다
    # 초기화로 표시가 다시 켜지면(서버 상태) 단추가 다시 켜진다
    lab_world(w)
    page.wait_for_function("document.querySelector(\"#units .unit[data-asset='HYD-02'] button[data-act='biz-start']\").getAttribute('aria-disabled') !== 'true'", timeout=8000)
    # 표시를 모를 때(업무 시스템 응답 없음): 끄지 않는다 — 누르면 서버가 까닭을 말한다
    lab_world(w, B={'alert': None, 'error': 'CMMS 응답 없음', 'facts': {}})
    page.wait_for_function("document.querySelector(\"#units .unit[data-asset='HYD-02'] .biz-alert\").innerText.includes('업무 시스템 응답 없음')", timeout=8000)
    assert page.get_attribute("#units .unit[data-asset='HYD-02'] button[data-act='biz-start']", 'aria-disabled') is None


RAIL_TEXT = r"""() => { const btn = document.getElementById('railStatus'), clip = btn.querySelector(':scope > span').getBoundingClientRect(), box = btn.getBoundingClientRect();
  const walk = document.createTreeWalker(btn, NodeFilter.SHOW_TEXT), seen = [];
  for (let n; (n = walk.nextNode());) { for (let i = 0; i < n.data.length; i++) { const ch = n.data[i]; if (!ch.trim()) continue;
    const r = document.createRange(); r.setStart(n, i); r.setEnd(n, i + 1); const b = r.getBoundingClientRect(); if (!b.width) continue;
    seen.push({ ch, left: b.left, mid: Math.round((b.top + b.bottom) / 2), shown: b.left >= clip.left - 0.5 && b.right <= clip.right + 0.5 && b.top >= box.top - 0.5 && b.bottom <= box.bottom + 0.5 }); } }
  const lines = {}; for (const c of seen.filter(c => c.shown)) (lines[c.mid] = lines[c.mid] || []).push(c);
  return { text: btn.textContent.trim(), ellipsis: getComputedStyle(btn.querySelector(':scope > span')).textOverflow, cut: seen.filter(c => !c.shown && c.ch !== '·').map(c => c.ch).join(''),
    lines: Object.keys(lines).sort((a, b) => a - b).map(k => lines[k].sort((a, b) => a.left - b.left).map(c => c.ch).join('')),
    inRail: box.right <= document.getElementById('sidebar').getBoundingClientRect().right + 0.5 && box.bottom <= innerHeight }; }"""


def test_메뉴_줄_아래_서비스_상태_글은_가장_긴_때에도_말줄임_없이_끝까지_보인다(world):
    """대역(2026-11-16, 1440 폭): 감지에서 빠진 패턴이 있을 때 「서비스 16/16 · 감지에서 빠진 패턴 1 · 20배속」의 끝(배속)이 말줄임으로 잘렸다. 실제 브라우저에서 그 줄의 글자 하나하나가
    보이는 자리 안에 있는지 잰다(RAIL_TEXT — 글자 상자가 잘라 내는 상자 밖으로 나가면 잘린 글자다). 넘치면 조각 단위로 다음 줄로 가고, 어느 줄도 가름 점 「·」으로 시작하거나 끝나지 않는다.
    짧을 때는 한 줄 그대로다."""
    w, page = world, world.page
    page.goto(w.base + '/index.html#/scenario')
    page.wait_for_function("(t => t.includes('20배속') && t.includes('16/16'))(document.getElementById('railStatus').textContent)", timeout=15000)
    got = page.evaluate(RAIL_TEXT)
    assert got['text'] == '서비스 16/16 · 20배속' and got['lines'] == ['서비스16/16·20배속'] and not got['cut'], got      # 짧을 때는 한 줄
    w.left_out = [{'code': f'P{i}', 'id': f'pattern:p{i}', 'reason': '지속 시간이 0초입니다'} for i in range(12)]
    page.wait_for_function("document.getElementById('railStatus').textContent.includes('감지에서 빠진 패턴 12')", timeout=15000)
    got = page.evaluate(RAIL_TEXT)
    assert got['text'] == '서비스 16/16 · 감지에서 빠진 패턴 12개 · 20배속', got
    assert not got['cut'] and got['ellipsis'] != 'ellipsis' and got['inRail'], got                              # 한 글자도 잘리지 않는다
    assert ''.join(got['lines']).replace('·', '') == '서비스16/16감지에서빠진패턴12개20배속', got
    assert all(not ln.startswith('·') and not ln.endswith('·') for ln in got['lines']), got                     # 줄이 가름 점으로 시작하거나 끝나지 않는다
    w.left_out, w.down = [], {'detector'}
    page.wait_for_function("document.getElementById('railStatus').textContent.includes('응답 없음')", timeout=20000)
    got = page.evaluate(RAIL_TEXT)
    assert got['text'] == '서비스 15/16 · 1개 응답 없음 · 20배속' and not got['cut'], got
    assert all(not ln.startswith('·') and not ln.endswith('·') for ln in got['lines']), got

def test_지금_누를_수_없는_단추는_손가락_모양이_아니고_눌러도_요청을_보내지_않으며_그_자리에_까닭이_있다(world):
    """디자인 기준 1-6: 누를 수 없는 것은 누를 수 있게 보이지 않는다. 진행 중인 예비품 구매가 없을 때의 [공급사 납기 지연]은 흐린 단추(aria-disabled)인데 올리면 손가락 모양이었다
    (켜진 단추와 같은 모양). 켜진 단추와 꺼진 단추의 마우스 모양이 달라야 하고, 꺼진 단추를 눌러도 서버로 아무것도 가지 않으며, 올렸을 때 까닭이 카드 안에 보여야 한다."""
    w, page = world, world.page
    lab_world(w)
    page.goto(w.base + '/index.html#/scenario')
    off = page.locator("#units .unit[data-asset='HYD-03'] button[data-act='biz-event']")
    on = page.locator("#units .unit[data-asset='HYD-03'] button[data-act='biz-start']")
    off.wait_for()
    cur = lambda loc: loc.evaluate('b => getComputedStyle(b).cursor')
    assert off.get_attribute('aria-disabled') == 'true' and cur(on) == 'pointer' and cur(off) != 'pointer', (cur(on), cur(off))
    before = len([u for u in w.asked if '/api/scenario/C/' in u])
    off.hover()
    page.wait_for_function("""() => document.querySelector("#units .unit[data-asset='HYD-03'] .lab-hint").innerText.includes('늦출 발주가 없습니다')""", timeout=4000)      # 까닭이 그 카드의 제자리 줄에
    off.click(force=True)
    page.wait_for_timeout(500)
    assert len([u for u in w.asked if '/api/scenario/C/' in u]) == before                         # 눌러도 요청이 나가지 않는다


def test_경보가_꺼지지_않아_새_처리_건이_열리지_않을_때의_안내는_그_화면의_상태_알약에_실제로_나오는_말로_언제_다시_넣을지_말한다(world):
    """[쿨러 복구]를 누르고 곧바로 다시 주입하면 경보가 아직 꺼지지 않아 새 처리 건이 열리지 않는다(실측: 복구 뒤 알약이 「운전 중」으로 돌아오기까지 약 50초).
    전에는 카드가 「[쿨러 복구]를 누른 뒤 주입하세요」라고만 했고, 과정 판은 이 화면에 없는 말(「감시 중」 — 설비 회로 화면의 말)을 기다리라고 했다.
    지금은 되돌리기 전 · 되돌리는 중 · 경보가 아직 꺼지지 않음을 따로 말하고 그동안 단추가 꺼져 있다. 안내가 꺽쇠로 가리키는 상태 이름은 조용한 설비의 카드 머리 알약에 실제로 보이는 말과 같아야 한다."""
    w, page = world, world.page
    lab_world(w)
    w.units['HYD-01'] = unit('HYD-01', ts1=57.0, health=0.55)
    w.phase, w.alert = 'RAISED', 'ALT-1'
    w.incidents = [{'id': 'INC-1', 'asset': 'HYD-01', 'alertId': 'ALT-1', 'pattern': 'COOLER_DEGRADATION', 'terminal': True, 'state': 'CLOSED'}]
    page.goto(w.base + '/index.html#/scenario')
    says = lambda text: page.wait_for_function("""t => document.querySelector("#units .unit[data-asset='HYD-01'] .repeat-guide")?.innerText.includes(t)""", arg=text, timeout=15000)
    off = lambda: page.get_attribute("#units .unit[data-asset='HYD-01'] button[data-act='degrade']", 'aria-disabled') == 'true'
    says('[쿨러 복구]를 먼저 누르세요')
    assert off()
    w.units['HYD-01'] = unit('HYD-01', ts1=56.0, health=0.8, faults=['restore'])
    says('쿨러 성능이 100 %가 되면')
    assert off() and '되돌리는 중' in page.inner_text("#units .unit[data-asset='HYD-01'] .lab-fact")
    w.units['HYD-01'] = unit('HYD-01', ts1=54.0, health=1.0)
    says('앞의 경보가 아직 꺼지지 않았습니다')
    guide = page.inner_text("#units .unit[data-asset='HYD-01'] .repeat-guide")
    idle = page.evaluate("""() => { const head = document.querySelector("#units .unit[data-asset='HYD-02'] header"); return [...head.querySelectorAll('*')].filter(n => !n.children.length).map(n => n.innerText.trim()).filter(Boolean); }""")
    named = __import__('re').findall(r'「([^」]+)」', guide)
    assert off() and named and all(n in idle for n in named), (guide, idle)      # 기다릴 상태 이름 = 조용한 설비의 알약 글
    w.phase, w.alert, w.units['HYD-01'] = 'IDLE', None, unit('HYD-01', ts1=51.0, health=1.0)
    page.wait_for_function("""() => { const c = document.querySelector("#units .unit[data-asset='HYD-01']"); return !c.querySelector('.repeat-guide').textContent && !c.querySelector("button[data-act='degrade']").hasAttribute('aria-disabled'); }""", timeout=9000)


@pytest.mark.parametrize('leave', ['history.back()', "location.hash = '#/main'"], ids=['브라우저 뒤로', '주소 바꿈'])
def test_화면을_옮기면_앞_화면이_연_옆_판이_닫혀_새_화면과_메뉴를_덮지_않는다(world, leave):
    """2026-12-11 전수 점검: 처리 건 단계 상세(모달 옆 판)를 연 채 브라우저 「뒤로」 · 주소로 다른 화면에 가면 옆 판이 남아 그 화면과 메뉴를 덮었다 —
    메뉴를 눌러도 옆 판이 받아 아무것도 할 수 없었다. 모달은 연 화면의 것이므로 화면을 옮기면 닫힌다. 여기서는 지식 지도의 쿼리 판(같은 모달)으로 잰다."""
    page = world.page
    page.goto(world.base + '/index.html#/main')
    page.wait_for_selector('#view-main.active')
    page.evaluate("history.pushState(null, '', '#/ontology'); dispatchEvent(new HashChangeEvent('hashchange'))")
    page.wait_for_selector('#view-ontology.active')
    page.click('#ontoTplOpen')
    page.wait_for_function("() => document.getElementById('ontoTplSheet').open")
    page.evaluate(leave)
    page.wait_for_selector('#view-main.active')
    assert page.evaluate("() => document.querySelectorAll('dialog[open]').length") == 0
    hit = page.evaluate("""() => { const a = document.querySelector('#sidebar a[data-tab="instances"]'), r = a.getBoundingClientRect();
      return a.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2)); }""")
    assert hit                                                                                     # 메뉴가 다시 눌린다


def test_결함_카드와_과정_판의_경보_이름은_이름_사전이_늦게_와도_우리말로_바뀐다(world):
    """이름 사전(지식 지도의 이상 패턴)의 답이 화면보다 늦으면 결함 카드 · 과정 판이 경보 코드(COOLER_DEGRADATION)를 그린 채 남았다(5회차 앞 점검)."""
    w, page, held = world, world.page, []
    w.units['HYD-01'], w.phase = unit('HYD-01', 53.0, .7, ['cooler_degradation']), 'CANDIDATE'
    page.route('**/api/ontology/patterns', lambda r: held.append(r))
    shown = "text => document.querySelector('#units').innerText.includes(text) && document.querySelector('#labFollowTitle').textContent.includes(text)"
    page.goto(w.base + '/index.html#/scenario')
    page.wait_for_function(shown, arg='COOLER_DEGRADATION', timeout=15000)      # 이름이 아직 오지 않았다
    for r in held:
        r.fulfill(json=[{'id': 'pattern:cool', 'code': 'COOLER_DEGRADATION', 'name': '쿨러 성능 저하', 'failureModes': []}])
    page.wait_for_function(shown, arg='쿨러 성능 저하', timeout=15000)
    assert 'COOLER_DEGRADATION' not in page.inner_text('#view-scenario')
