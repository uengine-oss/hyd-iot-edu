"""공장 화면을 멈추라는 파일이 생길 때까지 녹화한다. python plantrec.py <폴더>  (멈춤: <폴더>/멈춤, 길어도 6분)"""
import sys, time, warnings; warnings.filterwarnings('ignore')
from pathlib import Path
from playwright.sync_api import sync_playwright
D = Path(sys.argv[1]); D.mkdir(exist_ok=True); (D / '멈춤').unlink(missing_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(channel='msedge', args=['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist']); x = b.new_context(viewport={'width': 1280, 'height': 720}, record_video_dir=str(D), record_video_size={'width': 1280, 'height': 720}); g = x.new_page()
    g.goto('http://localhost:8137/'); g.wait_for_function('window.준비===true', timeout=30000); (D / '시작').write_text('1'); print('녹화 시작', flush=True); t = time.time()
    while time.time() - t < 360 and not (D / '멈춤').exists(): g.wait_for_timeout(300)
    n = g.video.path(); x.close(); b.close(); (D / '파일.txt').write_text(str(n), encoding='utf-8'); print('녹화 끝', round(time.time() - t), '초', n)
