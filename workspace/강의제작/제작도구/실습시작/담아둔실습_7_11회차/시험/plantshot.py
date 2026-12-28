"""공장 화면 한 장을 찍는다. python plantshot.py <파일> [보일 것 JSON]"""
import sys, warnings; warnings.filterwarnings('ignore')
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(channel='msedge', args=['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist']); g = b.new_page(viewport={'width': 1280, 'height': 720}); g.on('console', lambda m: print('화면:', m.text[:200])); g.on('pageerror', lambda e: print('오류:', str(e)[:300]))
    g.goto('http://localhost:8137/'); g.wait_for_function('window.준비===true', timeout=30000); g.wait_for_timeout(2500); g.screenshot(path=sys.argv[1]); b.close(); print('찍음')
