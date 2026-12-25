"""진짜 크롬 창과 윈도우 탐색기 창을 화면 밖에 띄워 그 창만 사진으로 찍는다 — 페이지만 찍는 녹화기에 안 잡히는 것(주소창 · 새 탭 · 즐겨찾기 별 · 다운로드 폴더 · 나란히 놓은 두 창)을 층.mjs의 사진으로 쓰려고.
사용자 화면에 아무것도 튀어나오지 않는다(창은 화면 왼쪽 밖에 두고, 앞으로 가져오거나 누르지 않는다). 크롬은 빈 새 프로필로 띄워 로그인 · 즐겨찾기 · 방문 기록이 없다. 이 파일이 띄운 창만 닫는다.

쓰는 법: 편마다 이 파일을 불러 쓰는 짧은 파이썬(../사진_<편>.py)에서
    from 창찍기 import 크롬, 탐색기, 바탕, 붙이기, 저장
    with 크롬('chrome://newtab') as w: 새탭 = w.찍기()                       # 1920×1080 PIL 그림
    with 크롬('demo.bpmn.io') as w: w.쉼(4); 첫화면 = w.찍기()
    with 크롬('demo.bpmn.io', 막기=True) as w: 주소 = w.찍기()               # 그 주소로 가는 중(아직 빈 화면) — 엔터를 막 친 모습
    with 크롬('chrome://newtab', 즐겨찾기=[('이름', 'https://…')]) as w: 줄 = w.찍기()      # 주소창 밑에 즐겨찾기 줄이 보이는 새 탭
    with 탐색기(폴더, 폭=900, 높이=560) as w: 목록 = w.찍기()
창 크기는 실제 픽셀이고 이 PC의 배율(125%)로 그려져, 녹화 프레임(1.25배)과 글자 크기가 같다.
"""
import contextlib, ctypes, ctypes.wintypes, json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path
ctypes.windll.shcore.SetProcessDpiAwareness(2)
import numpy as np
import win32con, win32gui, win32process, win32ui
from PIL import Image
sys.stdout.reconfigure(encoding='utf-8')
크롬길 = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
밖 = -4200      # 창을 둘 x(주 화면 왼쪽 밖)
뒤색 = (222, 231, 241)      # 비치는 제목 줄 뒤에 있다고 칠 색


def 창그림(h):
    """가려져 있거나 화면 밖에 있어도 그 창이 지금 그린 것을 받는다. 보이지 않는 테두리(윈도우 11의 그림자 자리)는 잘라 낸다."""
    x0, y0, x1, y1 = win32gui.GetWindowRect(h); w, hh = x1 - x0, y1 - y0
    dc = win32gui.GetWindowDC(h); src = win32ui.CreateDCFromHandle(dc); mem = src.CreateCompatibleDC(); bmp = win32ui.CreateBitmap(); bmp.CreateCompatibleBitmap(src, w, hh); mem.SelectObject(bmp)
    ok = ctypes.windll.user32.PrintWindow(h, mem.GetSafeHdc(), 2)
    b = np.frombuffer(bmp.GetBitmapBits(True), np.uint8).reshape(hh, w, 4).astype(np.uint16); 색, 투명 = b[..., 2::-1], b[..., 3:]
    if 투명.max() and 투명.min() < 255: 색 = np.minimum(255, 색 + np.array(뒤색, np.uint16) * (255 - 투명) // 255)      # 탐색기 제목 줄처럼 뒤가 비치는 창은 밝은 바탕 위에 놓은 것으로 셈한다
    im = Image.fromarray(색.astype(np.uint8), 'RGB').copy()
    win32gui.DeleteObject(bmp.GetHandle()); mem.DeleteDC(); src.DeleteDC(); win32gui.ReleaseDC(h, dc)
    if not ok: raise SystemExit('창 그림을 받지 못했다(PrintWindow)')
    r = ctypes.wintypes.RECT(); ctypes.windll.dwmapi.DwmGetWindowAttribute(h, 9, ctypes.byref(r), ctypes.sizeof(r))      # 실제로 보이는 테두리
    return im.crop((r.left - x0, r.top - y0, r.right - x0, r.bottom - y0))


def 창들(pids=None, 종류=None):
    L = []
    def 하나(h, _):
        if win32gui.IsWindowVisible(h) and (not 종류 or win32gui.GetClassName(h) == 종류) and (not pids or win32process.GetWindowThreadProcessId(h)[1] in pids): L.append(h)
    win32gui.EnumWindows(하나, None); return L


class 창:
    def __init__(s, h, 폭, 높이): s.h, s.폭, s.높이 = h, 폭, 높이; s.크기(폭, 높이)

    def 크기(s, 폭, 높이):
        """보이는 크기가 폭×높이가 되게 놓는다(그림자 자리를 더한다)."""
        win32gui.ShowWindow(s.h, win32con.SW_SHOWNOACTIVATE); win32gui.SetWindowPos(s.h, 0, 밖, 0, 폭, 높이, win32con.SWP_NOACTIVATE | win32con.SWP_NOZORDER); time.sleep(.4)
        x0, y0, x1, y1 = win32gui.GetWindowRect(s.h); r = ctypes.wintypes.RECT(); ctypes.windll.dwmapi.DwmGetWindowAttribute(s.h, 9, ctypes.byref(r), ctypes.sizeof(r))
        dw, dh = (x1 - x0) - (r.right - r.left), (y1 - y0) - (r.bottom - r.top); win32gui.SetWindowPos(s.h, 0, 밖, 0, 폭 + dw, 높이 + dh, win32con.SWP_NOACTIVATE | win32con.SWP_NOZORDER); time.sleep(.6)

    def 쉼(s, 초): time.sleep(초)

    def 찍기(s):
        im = 창그림(s.h)
        if im.size != (s.폭, s.높이): im = im.resize((s.폭, s.높이), Image.LANCZOS) if abs(im.width - s.폭) + abs(im.height - s.높이) < 6 else im
        return im


@contextlib.contextmanager
def 크롬(주소, 폭=1920, 높이=1080, 막기=False, 기다림=3.0, 포트=None, 즐겨찾기=()):
    d = tempfile.mkdtemp(prefix='hyd창찍기_')
    if 즐겨찾기:
        b = Path(d) / 'Default'; b.mkdir(); 칸 = lambda i, 이름, 것: {'children': 것, 'id': str(i), 'name': 이름, 'type': 'folder'}
        (b / 'Bookmarks').write_text(json.dumps({'roots': {'bookmark_bar': 칸(1, '북마크바', [{'id': str(10 + i), 'name': n, 'type': 'url', 'url': u} for i, (n, u) in enumerate(즐겨찾기)]), 'other': 칸(2, '기타 북마크', []), 'synced': 칸(3, '모바일 북마크', [])}, 'version': 1}), encoding='utf-8')
        (b / 'Preferences').write_text(json.dumps({'bookmark_bar': {'show_on_all_tabs': True}}), encoding='utf-8')
    a = [크롬길, f'--user-data-dir={d}', '--no-first-run', '--no-default-browser-check', '--disable-sync', '--lang=ko', '--disable-features=Translate,CalculateNativeWinOcclusion', '--disable-backgrounding-occluded-windows',
         f'--window-position={밖},0', f'--window-size={폭},{높이}', '--new-window']
    if 막기: a.append('--host-resolver-rules=MAP * 10.255.255.1')
    if 포트: a.append(f'--remote-debugging-port={포트}')
    p = subprocess.Popen(a + [주소]); h = None
    try:
        for _ in range(60):
            time.sleep(.25); L = [h for h in 창들({p.pid}, 'Chrome_WidgetWin_1') if win32gui.GetWindowText(h)]
            if L: h = L[0]; break
        if not h: raise SystemExit('크롬 창이 뜨지 않았다')
        w = 창(h, 폭, 높이); time.sleep(기다림); yield w
    finally:
        subprocess.run(['taskkill', '/PID', str(p.pid), '/T', '/F'], capture_output=True); time.sleep(.5); shutil.rmtree(d, ignore_errors=True)


def 연폴더(h):
    """그 탐색기 창이 열고 있는 폴더의 길(아직 다 안 떴으면 None)."""
    import win32com.client
    for w in win32com.client.Dispatch('Shell.Application').Windows():
        try:
            if w.HWND == h: return str(Path(w.Document.Folder.Self.Path).resolve())
        except Exception: continue      # 막 뜨거나 닫히는 창은 다음 번에 다시 본다
    return None


@contextlib.contextmanager
def 탐색기(폴더, 폭=1000, 높이=640, 기다림=2.0):
    폴더 = str(Path(폴더).resolve()); 전 = set(창들(종류='CabinetWClass')); os.startfile(폴더, 'explore') if False else subprocess.Popen(['explorer.exe', '/n,', 폴더]); h = None
    for _ in range(60):
        time.sleep(.25); L = [x for x in 창들(종류='CabinetWClass') if x not in 전 and 연폴더(x) == 폴더]      # 같은 때에 다른 작업자가 띄운 탐색기 창을 집지 않게 열린 폴더까지 본다
        if L: h = L[0]; break
    if not h: raise SystemExit('탐색기 창이 뜨지 않았다')
    try:
        w = 창(h, 폭, 높이); time.sleep(기다림); yield w
    finally: win32gui.PostMessage(h, win32con.WM_CLOSE, 0, 0); time.sleep(.4)


def 알림지우기(im):
    """크롬 오른쪽 위의 「조치 필요」를 지우고 점 셋만 남긴다 — 새로 만든 빈 프로필이라 뜨는 것이고 학생 화면에는 없다."""
    from PIL import ImageDraw
    W = im.width; g = ImageDraw.Draw(im); g.rectangle([W - 124, 54, W - 6, 104], fill=im.getpixel((W - 128, 60)))
    for y in (72, 79, 86): g.ellipse([W - 30, y - 2, W - 26, y + 2], fill=(71, 71, 71))
    return im


def 바탕(색=(214, 224, 236)): return Image.new('RGB', (1920, 1080), 색)


def 붙이기(밑, 위, x, y):
    """창 하나를 바탕 위에 그림자와 함께 놓는다."""
    from PIL import ImageFilter
    그 = Image.new('L', 밑.size, 0); 그.paste(110, (x + 4, y + 10, x + 위.width - 4, y + 위.height + 10)); 그 = 그.filter(ImageFilter.GaussianBlur(16)); 밑.paste((40, 55, 80), (0, 0), 그); 밑.paste(위, (x, y)); return 밑


def 저장(im, f): f = Path(f); f.parent.mkdir(parents=True, exist_ok=True); im.convert('RGB').save(f); print(f.name, im.size); return im
