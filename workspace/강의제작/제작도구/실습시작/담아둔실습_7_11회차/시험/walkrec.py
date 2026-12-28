import sys, warnings; warnings.filterwarnings('ignore')
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(channel='msedge', args=['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist']); x = b.new_context(viewport={'width': 1280, 'height': 720}, record_video_dir='robot/rec_walk', record_video_size={'width': 1280, 'height': 720}); g = x.new_page()
    g.goto('http://localhost:8137/walk.html'); g.wait_for_function('window.준비===true', timeout=20000); g.wait_for_timeout(5200); g.screenshot(path='robot/walk1.png'); g.wait_for_timeout(6300); x.close(); b.close(); print('끝')
