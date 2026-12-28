"""로봇 개 화면을 정한 시간만큼 녹화한다. python dogrec.py <폴더> <초>"""
import sys, time, warnings; warnings.filterwarnings('ignore')
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(channel='msedge', args=['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist']); x = b.new_context(viewport={'width': 1280, 'height': 720}, record_video_dir=sys.argv[1], record_video_size={'width': 1280, 'height': 720}); g = x.new_page()
    g.goto('http://localhost:8137/'); g.wait_for_function('window.준비===true', timeout=30000); print('녹화 시작', flush=True); t = time.time()
    while time.time() - t < float(sys.argv[2]): g.wait_for_timeout(500)
    x.close(); b.close(); print('녹화 끝')
