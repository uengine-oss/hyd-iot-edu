"""What-if 화면(it/portal/www/whatif.js): 「1순위가 바뀌는 값」 계산이 공용 요청 함수의 쓰기 한도(30초)를 넘겨도 끊지 않고 결과를 보인다.

실제 index.html · whatif.js 를 실제 브라우저(Playwright Chromium)로 연다. 브라우저 밖의 응답(설비 상태 · 이상 패턴 · 시험 기준 · 1순위가 바뀌는 값)은
감독 임시 스택(2026-12-18, hyd-verify-1218)이 실제로 돌려준 응답을 data/whatif/ 에 그대로 담아 이 시험이 준다. 1순위가 바뀌는 값은 그 PC가
한가할 때 5초쯤이었고, 영상 굽기로 CPU가 꽉 찬 3회차 녹화(2026-12-17)에서는 30초를 넘겨 「응답 시간 초과」가 떴다 — 여기서는 31초 뒤에 답한다."""
import copy
import json
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from conftest import WWW, Served, open_screen

DATA = Path(__file__).parent / 'data' / 'whatif'
SLOW_S = 31


def test_1순위가_바뀌는_값_계산이_30초를_넘겨도_끊지_않고_결과를_보인다():
    from playwright.sync_api import sync_playwright
    load = lambda name: json.loads((DATA / name).read_text(encoding='utf-8'))      # noqa: E731
    state, patterns, base, bounds = load('plant_state.json'), load('patterns.json'), load('base.json'), load('boundaries.json')
    app = FastAPI()
    app.mount('/', StaticFiles(directory=WWW, html=True))
    served = Served(app)
    held = []      # 1순위가 바뀌는 값 요청 — 잡아 두었다가 SLOW_S 뒤에 답한다(응답 함수 안에서 쉬면 시험 스크립트가 함께 멈춘다)

    def answer(route):
        url, method = route.request.url.split('?')[0], route.request.method
        if url.endswith('/svc/plant-sim/api/state'):
            return route.fulfill(json=state)
        if url.endswith('/svc/agent/api/ontology/patterns'):
            return route.fulfill(json=patterns)
        if url.endswith('/svc/agent/api/agent/whatif') and method == 'POST':
            return route.fulfill(json=base)
        if url.endswith(f"/svc/agent/api/agent/whatif/{base['id']}/boundaries") and method == 'POST':
            held.append(route)
            return None
        return route.fulfill(json={})
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            page = b.new_page()
            page.route('**/svc/**', answer)
            page.goto(served.url + '/index.html')
            open_screen(page, 'whatif')
            page.wait_for_selector("#wiPattern option[value='COOLER_DEGRADATION']", state='attached', timeout=15000)
            page.select_option('#wiAsset', 'HYD-01')
            page.select_option('#wiPattern', 'COOLER_DEGRADATION')
            page.click('#wiLoad')
            page.locator("[data-wi-tab='values']").click(timeout=15000)      # 1순위가 바뀌는 값 표는 「업무 값」 탭에 있다
            page.wait_for_function("document.querySelector('#view-whatif').innerText.includes('1순위가 바뀌는 값을 찾는 중')", timeout=15000)
            assert held, '1순위가 바뀌는 값 요청이 나가지 않았다'
            page.wait_for_timeout(SLOW_S * 1000)      # 브라우저 안의 요청 한도(쓰기 30초)가 지나간다
            try:
                held[0].fulfill(json=bounds)
            except Exception:      # noqa: BLE001 — 옛 코드는 이미 요청을 끊어 답할 곳이 없다; 아래 화면 판정이 실패를 말한다
                pass
            page.wait_for_function("document.querySelector('[data-wi-bound]') || document.querySelector('#view-whatif').innerText.includes('계산하지 못했습니다')", timeout=15000)
            text = page.inner_text('#view-whatif')
            assert '계산하지 못했습니다' not in text and '시간 초과' not in text, text[:300]
            assert bounds['boundaries'][0]['label'] in text
            b.close()
    finally:
        served.close()


#: 「납기까지 남은 시간 14.77시간」을 [이 값으로 계산]한 결과 — 2026-12-23 화면 검토가 폭 1366에서 끝자리가 잘린 것을 본 그 금액(판단 순위 · 손익 순위 · 점수 · 예상 손익)
TRIED = {'skill:sop-cool-13': (1, 4, 2.83, -2955589), 'skill:sop-cool-11': (2, 1, 2.83, -108243), 'skill:sop-cool-14': (3, 3, 2.73, -1900000), 'skill:sop-cool-12': (4, 2, 2.35, -928790)}


@pytest.mark.parametrize('width', [1366, 1024])
def test_시험값으로_계산한_금액과_단추는_노트북_폭에서도_판_안에_온전히_보인다(width):
    """1-6: 「기준 → 시험값」을 한 줄로 늘어놓아 폭 1366에서 「−2,355,597원 → −2,955,58」로 끝나고(열 배 작은 값으로 읽힌다) 머리글도 「예상」만 남았다.
    1024에서는 시험값 금액이 통째로, 「1순위가 바뀌는 값」 표에서는 [이 값으로 계산] 단추가 판 밖에 있었다. 옆으로 밀 수 있다는 표시도 없었다."""
    from playwright.sync_api import sync_playwright
    load = lambda name: json.loads((DATA / name).read_text(encoding='utf-8'))      # noqa: E731
    base, tried = load('base.json'), copy.deepcopy(load('base.json'))
    for c in tried['cards']:
        c['decisionRank'], c['moneyRank'], c['score'], c['money']['total_won'] = TRIED[c['id']]
    tried['top'] = {'decision': 'skill:sop-cool-13', 'money': 'skill:sop-cool-11'}
    answers = {'/plant-sim/api/state': load('plant_state.json'), '/api/ontology/patterns': load('patterns.json'), '/try': tried, '/boundaries': load('boundaries.json'), '/api/agent/whatif': base}
    app = FastAPI()
    app.mount('/', StaticFiles(directory=WWW, html=True))
    served = Served(app)
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            page = b.new_page(viewport={'width': width, 'height': 900})
            page.route('**/svc/**', lambda route: route.fulfill(json=next((v for k, v in answers.items() if route.request.url.split('?')[0].endswith(k)), {})))
            page.goto(served.url + '/index.html')
            open_screen(page, 'whatif')
            page.wait_for_selector("#wiPattern option[value='COOLER_DEGRADATION']", state='attached', timeout=15000)
            page.select_option('#wiPattern', 'COOLER_DEGRADATION')
            page.click('#wiLoad')
            page.locator("[data-wi-tab='values']").click(timeout=15000)
            page.locator('[data-wi-bound]').first.click(timeout=15000)
            page.wait_for_selector('#wiReset', timeout=15000)
            # 판(표를 자르는 칸)의 오른쪽 끝을 넘는 글 · 단추가 없다
            cut = page.evaluate("""() => [...document.querySelectorAll('#whatifView .io-out .table-container')].flatMap(box => { const r = box.getBoundingClientRect();
              return [...box.querySelectorAll('th, td, td button')].filter(x => { const n = document.createRange(); n.selectNodeContents(x); return n.getBoundingClientRect().right > r.right + 1; }).map(x => x.textContent.trim()); })""")
            assert cut == [], f'폭 {width}에서 판 밖으로 잘린 칸: {cut}'
            money = page.locator('#whatifView .wi-cards tbody td:last-child').all_inner_texts()
            assert [m.split() for m in money] == [['−2,355,597원', '−2,955,589원'], ['−38,988원', '−108,243원'], ['−5,116,000원', '−1,900,000원'], ['−700,544원', '−928,790원']], money
            assert page.locator('#whatifView [data-wi-bound]').count() == 3 and all(x.is_visible() for x in page.locator('#whatifView [data-wi-bound]').all())
            b.close()
    finally:
        served.close()
