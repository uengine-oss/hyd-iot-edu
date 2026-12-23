"""흐름 화면(it/portal/www/flows.js) — 다른 화면에서 바뀐 카탈로그(에이전트)가 다시 열 때 보인다.

실제 index.html · flows.js 를 실제 브라우저(Playwright Chromium)로 열고, 화면의 process 요청(/svc/process/…)은 실제 process 앱(world —
같은 라우트 · 같은 수업 경계)으로 넘긴다. 다른 서비스 요청은 빈 응답이다 — 이 판정과 무관하다."""
import json
from urllib.parse import urlsplit

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from conftest import WWW, Served, open_screen
from procsvc.course_policy import HANDOVER

FLOW = 'ShiftHandover'
ME = 'user:me'


def test_파일_고르기_칸은_감싸기_전에_이미_고른_파일이_있으면_그_이름을_보인다():
    """감독 걷기 그림(D3b)과 이 일의 그림: 파일을 골라 [가져오기]까지 눌렀는데 칸에는 「선택한 파일 없음」이었다. 한국어 파일 고르기(ui.js enhanceFiles)는 칸이 그려진
    조금 뒤에 붙는데, 그 전에 고른 파일은 이름이 반영되지 않았다(change 를 놓침). 파일이 든 칸을 감싸면 그 이름으로 시작하고, 빈 칸은 「선택한 파일 없음」이다."""
    from playwright.sync_api import sync_playwright
    app = FastAPI()
    app.mount('/', StaticFiles(directory=WWW, html=True))
    served = Served(app)
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            page = b.new_page()
            page.route('**/svc/**', lambda route: route.fulfill(json={}))
            page.goto(served.url + '/index.html')
            page.wait_for_function("typeof UI !== 'undefined' && !!UI.enhanceFiles")
            got = page.evaluate("""() => {
              const make = file => { const host = document.createElement('div'), input = document.createElement('input'); input.type = 'file';      // 문서에 붙이지 않은 칸(저절로 감싸지지 않는다)
                if (file) { const dt = new DataTransfer(); dt.items.add(new File(['x'], file)); input.files = dt.files; }
                host.append(input); UI.enhanceFiles(host); return host.querySelector('.file-name').textContent; };
              return [make('my-own.bpmn'), make('')];
            }""")
            b.close()
    finally:
        served.close()
    assert got == ['my-own.bpmn', '선택한 파일 없음'], got


def test_흐름_목록에서_말줄임으로_잘린_이름에_마우스를_올리면_전체_이름이_말풍선으로_나온다():
    """2026-11-25 실제 브라우저 탐사: 1366 · 1920 모두 흐름 목록의 「에이전트에게 질…」 「문서 원천의 에이전…」처럼 상태 알약에 밀려 잘린 이름에 마우스를 올려도
    전체 이름이 나오지 않았다. 잘린 글의 말풍선은 셸(shell.js) 한 곳이 단다 — 잘린 이름에만 달고, 다 보이는 이름에는 달지 않는다.
    이 판정은 목록의 모양만 보므로 process 응답(흐름 목록 · 정의 목록)은 이 시험이 준다(꼴은 procsvc GET /api/flows · GET /api/process/definitions)."""
    from playwright.sync_api import sync_playwright
    long_name = '교대 인수인계 — 야간조에서 주간조로 넘기는 설비 상태와 미완료 정비 확인'
    drafts = [{'proc_def_id': 'my_long', 'name': long_name, 'mapping': {}}, {'proc_def_id': 'my_short', 'name': '짧은 흐름', 'mapping': {}}]
    app = FastAPI()
    app.mount('/', StaticFiles(directory=WWW, html=True))
    served = Served(app)

    def answer(route):
        path = urlsplit(route.request.url).path
        if path == '/svc/process/api/flows':
            return route.fulfill(json={'drafts': drafts, 'versions': [], 'deployed': []})
        if path == '/svc/process/api/process/definitions':
            return route.fulfill(json=[])
        if path.startswith('/svc/process/api/flows/my_'):
            return route.fulfill(status=404, json={'detail': '없음'})
        return route.fulfill(json={})
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            page = b.new_page(viewport={'width': 1366, 'height': 768})
            page.route('**/svc/**', answer)
            page.goto(served.url + '/index.html')
            open_screen(page, 'flows')
            page.wait_for_selector("#flowList [data-open='my_short'] .row-title", timeout=15000)
            rows = page.evaluate(r"""() => [...document.querySelectorAll('#flowList .row-title')].map(n => [n.closest('.row').dataset.open, n.textContent.trim(), n.scrollWidth > n.clientWidth + 1])""")
            assert rows == [['my_long', long_name, True], ['my_short', '짧은 흐름', False]], rows
            cut = page.locator("#flowList [data-open='my_long'] .row-title")
            cut.hover()
            assert cut.get_attribute('title') == long_name
            whole = page.locator("#flowList [data-open='my_short'] .row-title")
            whole.hover()
            assert whole.get_attribute('title') is None
            b.close()
    finally:
        served.close()
