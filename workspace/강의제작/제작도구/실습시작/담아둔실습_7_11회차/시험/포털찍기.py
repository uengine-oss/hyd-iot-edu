"""시험용 포털 화면 찍기. python 포털찍기.py <저장할 파일> <#/주소> [누를 글 | 채울 칸=값 …]  — 차례대로 하고 마지막에 찍는다"""
import sys, warnings; warnings.filterwarnings('ignore')
from playwright.sync_api import sync_playwright
out, hash_, *acts = sys.argv[1:]
with sync_playwright() as p:
    b = p.chromium.launch(channel='msedge'); g = b.new_page(viewport={'width': 1280, 'height': 820}, device_scale_factor=1.25, locale='ko-KR')
    g.goto('http://localhost:18088/', wait_until='load'); g.wait_for_timeout(2500); g.evaluate('h => { location.hash = h }', hash_); g.wait_for_timeout(3000)
    for a in acts:
        if a.startswith('굴림='): g.mouse.move(800, 500); g.mouse.wheel(0, int(a[3:]))
        elif a.startswith('글='): print(g.inner_text('body')[:int(a[2:])])
        elif a.startswith('고름='): k, v = a[3:].split('|'); g.locator(k).last.select_option(label=v)
        elif a.startswith('적음='): k, v = a[3:].split('|'); g.locator(k).last.fill(v)
        elif a.startswith('누름='): g.locator(a[3:]).last.click(timeout=6000)
        elif a.startswith('기다림='): g.wait_for_timeout(int(a[4:]))
        else: g.get_by_text(a, exact=False).locator('visible=true').last.click(timeout=6000)
        g.wait_for_timeout(900)
    g.screenshot(path=out, type='jpeg', quality=88); print('찍음', out, g.url); b.close()
