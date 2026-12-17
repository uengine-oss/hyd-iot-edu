"""What-if 화면(it/portal/www/whatif.js): 「1순위가 바뀌는 값」 계산이 공용 요청 함수의 쓰기 한도(30초)를 넘겨도 끊지 않고 결과를 보인다.

실제 index.html · whatif.js 를 실제 브라우저(Playwright Chromium)로 연다. 브라우저 밖의 응답(설비 상태 · 이상 패턴 · 시험 기준 · 1순위가 바뀌는 값)은
감독 임시 스택(2026-12-18, hyd-verify-1218)이 실제로 돌려준 응답을 data/whatif/ 에 그대로 담아 이 시험이 준다. 1순위가 바뀌는 값은 그 PC가
한가할 때 5초쯤이었고, 영상 굽기로 CPU가 꽉 찬 3회차 녹화(2026-12-17)에서는 30초를 넘겨 「응답 시간 초과」가 떴다 — 여기서는 31초 뒤에 답한다."""
import json
from pathlib import Path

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
