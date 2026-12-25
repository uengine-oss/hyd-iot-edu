"""실제 프로그램 창(워드 · 파워포인트 · 엑셀 · 한글 · 윈도우 탐색기)을 띄워 그 창만 1920×1080 사진으로 찍는다 — 웹 VS Code 녹화가 닿지 않는 화면을 사진엮기.py로 엮을 때의 재료.
사진찍기.sh는 「지금 주 화면」 한 장을 찍고, 이 파일은 그 화면을 만드는 일(파일 열기 · 장 고르기 · 칸 고르기 · 굴리기 · 창을 맨 앞으로)까지 한다 — 파일은 학생처럼 열고, 그 뒤는 프로그램의 자동화 길(COM)로.
화면을 누르지 않으니 붉은 조작 표시나 커서가 찍히지 않고, 같은 사진을 언제든 다시 찍는다. 단추를 눌러야 뜨는 화면(메뉴 · 허락 창)은 찍지 못한다.

쓰는 법: 편마다 이 파일을 불러 쓰는 짧은 파이썬 파일을 편 폴더(합성/<편>/창사진_<편>.py)에 두고, 저장소 루트에서 <py> <그 파일> [장면 이름 …]로 돌린다.
  from 창사진 import 사진, 워드, 파워포인트, 엑셀, 한글, 탐색기
  with 사진('작업/촬영/vscode/사진/<편>') as s:
      with 워드(경로) as w: print(w.자리('합계 2,060')); s.찍기('w01', w)
- 찍는 곳은 주 화면(왼쪽 위 0,0에서 1920×1080). 아래 작업 표시줄(60px)은 창 맨 아랫줄의 바탕색으로 덮어 저장하니, 장면 json의 "src_h"는 1080으로 둔다
  (사진엮기가 덜어 낸 자리를 맨 아랫줄로 늘려 채우면, 상태 줄에서 눌린 단추의 색이 세로 띠로 번진다).
- 오피스 창 오른쪽 위에 로그인한 사람 이름이 뜬다 → 찍은 뒤 그 자리를 같은 줄의 바탕색으로 덮는다(이름가림). 덮은 자리는 사진마다 눈으로 본다.
- 그 오피스 프로그램이 이미 떠 있으면 멈춘다(사용자 문서를 건드리지 않는다). 연 문서는 저장하지 않고 닫고, 이 파일이 띄운 프로그램만 끈다. 뜬 프로그램을 작업 관리자로 끄지 않는다 — 다음에 열 때 「안전 모드」를 묻는다.
- 사용자가 PC를 만진 지 얼마 되지 않았으면(기본 180초) 멈춘다 — 창이 작업 위로 튀어나오기 때문이다. 그래도 찍으려면 사진(…, 기다림=0).
"""
import contextlib, ctypes, os, subprocess, sys, time
from pathlib import Path

ctypes.windll.shcore.SetProcessDpiAwareness(2)      # 배율 125% 화면에서도 실제 픽셀로 재고 찍는다
import numpy as np
import pythoncom, win32api, win32com.client, win32con, win32gui, win32process
from PIL import Image, ImageGrab

sys.stdout.reconfigure(encoding='utf-8')
W, H, 표시줄 = 1920, 1080, 60


def 멈춤(m):
    sys.exit(f'창 사진 멈춤: {m} (창사진.py)')


내입력 = Path(os.environ['TEMP']) / '창사진_내입력.txt'      # 이 도구가 바퀴를 굴린 때 — 다음 실행이 그것을 사용자 손으로 잘못 알지 않게


def 손댄지():
    """사람이 마지막으로 자판 · 마우스를 만진 지 몇 초인가. 마지막 입력이 이 도구가 굴린 바퀴면 사람 손이 아니라고 본다(그 앞에 언제 만졌는지는 알 수 없어 크게 돌려준다)."""
    class LII(ctypes.Structure):
        _fields_ = [('cbSize', ctypes.c_uint), ('dwTime', ctypes.c_uint)]
    x = LII(8, 0); ctypes.windll.user32.GetLastInputInfo(ctypes.byref(x))
    초 = ((ctypes.windll.kernel32.GetTickCount() - x.dwTime) & 0xffffffff) / 1000
    with contextlib.suppress(Exception):
        if abs(time.time() - 초 - float(내입력.read_text())) < 1.5:
            return 1e6
    return 초


def 맨앞(h):
    """창을 주 화면에 가득 띄우고 맨 앞에 세운다. 다른 창이 앞을 지키고 있으면 접었다 편다(윈도우는 그때 그 창을 앞에 세운다)."""
    win32gui.ShowWindow(h, win32con.SW_RESTORE)
    win32gui.SetWindowPos(h, win32con.HWND_TOP, 60, 40, 1500, 900, 0)
    win32gui.ShowWindow(h, win32con.SW_MAXIMIZE)
    for _ in range(4):
        if win32gui.GetForegroundWindow() == h:
            return
        with contextlib.suppress(Exception):
            win32gui.SetForegroundWindow(h)
        time.sleep(.3)
        if win32gui.GetForegroundWindow() == h:
            return
        win32gui.ShowWindow(h, win32con.SW_MINIMIZE); time.sleep(.4)
        win32gui.ShowWindow(h, win32con.SW_MAXIMIZE); time.sleep(.6)
    멈춤(f'창을 맨 앞에 세우지 못함: {win32gui.GetWindowText(h)} — 앞에 선 창 {win32gui.GetWindowText(win32gui.GetForegroundWindow())}')


def 이름가림(im, 칸):
    """제목 줄에서 로그인한 사람 이름이 선 칸 [x0, y0, x1, y1]을 그 칸 바로 왼쪽의 바탕색으로 줄마다 덮는다."""
    a = np.asarray(im).copy(); x0, y0, x1, y1 = 칸
    a[y0:y1, x0:x1] = a[y0:y1, x0 - 6:x0 - 5]
    return Image.fromarray(a)


def 표시줄덮기(im):
    """아래 작업 표시줄을 창 맨 아랫줄에서 가장 많이 나온 색으로 덮는다."""
    a = np.asarray(im).copy(); 줄 = a[H - 표시줄 - 4]
    색, 수 = np.unique(줄, axis=0, return_counts=True); a[H - 표시줄:] = 색[수.argmax()]
    return Image.fromarray(a)


class 사진:
    def __init__(s, 폴더, 기다림=180):
        s.dir = Path(폴더); s.dir.mkdir(parents=True, exist_ok=True)
        if 손댄지() < 기다림:
            멈춤(f'{손댄지():.0f}초 전에 누가 PC를 만졌다 — 창이 작업 위로 튀어나온다. 비었을 때 다시 하거나 기다림=0')

    def __enter__(s):
        pythoncom.CoInitialize(); return s

    def __exit__(s, *a):
        pythoncom.CoUninitialize()

    def 녹화화면(s, 이름, 앞, 뒤, 앞바탕=False):
        """녹화한 구간 「앞」의 끝 화면을 화살표 없이 사진으로 — 사진 장면이 웹 VS Code 화면에서 시작하거나 그리로 돌아올 때(사진엮기가 화살표를 새로 그린다).
        바로 다음 구간 「뒤」는 같은 화면에서 화살표를 옮기며 시작한다. 그 첫 이동의 끝자락 프레임(화살표가 떠난 자리에서 멀다)을 바탕으로 삼고, 거기 찍힌 화살표 자리는 「앞」의 끝 프레임으로 메운다.
        두 구간 사이에 녹화 밖에서 파일을 넣거나 지웠으면 앞바탕=True — 「앞」의 끝 프레임을 바탕으로 두고 화살표가 서 있던 자리만 「뒤」로 메운다."""
        import json
        from common import WORK as W_
        읽기 = lambda t: json.loads((W_ / t / 'timing.json').read_text(encoding='utf-8'))
        그림 = lambda t, f: np.asarray(Image.open(W_ / t / f['file']).convert('RGB')).astype(np.int16)
        a, b = 읽기(앞), 읽기(뒤); 끝 = 그림(앞, a['frames'][-1]); k = W / 1843                    # 기록의 자리는 CSS px(config.json viewport 1843)
        x0, y0 = (a['pointerEnd'][c] * k for c in 'xy'); m = b['motions'][0]; 시작 = b['start'] or 0
        때 = [(f['sourceTimestamp'] * 1000 - 시작, f) for f in b['frames']]
        for t, f in reversed(때):                        # 이동이 끝나기 바로 앞(아직 누르지 않은 때) — 지나온 칸의 밝아진 줄 · 시각 표시가 사라진 뒤다
            u = (t - m['start']) / max(1, m['end'] - m['start'])
            if not .8 < u <= 1:
                continue
            v = u * u * (3 - 2 * u); x, y = x0 + (m['x'] * k - x0) * v, y0 + (m['y'] * k - y0) * v
            멀다 = max(abs(x - x0), abs(y - y0))
            if 멀다 < 90:
                continue
            옆, 위, 아래 = (130, 70, 90) if 멀다 >= 200 else (45, 24, 52)      # 화살표는 이 상자 안(이동 중 한두 프레임의 어긋남까지). 가까우면 상자를 줄인다 — 떠난 자리의 화살표를 다시 들이지 않게
            g = 그림(뒤, f); r = (int(max(0, y - 위)), int(min(H, y + 아래)), int(max(0, x - 옆)), int(min(W, x + 옆)))
            if x < 425:                                  # 탐색기 위의 화살표는 그 줄을 밝힌다 — 줄을 통째로 메운다
                r = (max(0, r[0] - 14), min(H, r[1] + 14), 52, 424)
            if 앞바탕:
                r = (int(max(0, y0 - 12)), int(y0 + 50), int(max(0, x0 - 12)), int(x0 + 44)); g, 끝 = 끝, g
            밖 = np.abs(g - 끝).max(axis=2) > 40; 밖[r[0]:r[1], r[2]:r[3]] = False; 밖[int(max(0, y0 - 12)):int(y0 + 50), int(max(0, x0 - 12)):int(x0 + 44)] = False
            g[r[0]:r[1], r[2]:r[3]] = 끝[r[0]:r[1], r[2]:r[3]]
            Image.fromarray(g.astype(np.uint8)).save(s.dir / f'{이름}.png'); print('녹화 화면', f'{이름}.png', '—', 앞, '끝, 바탕', 뒤, f['file'], '· 그 밖에 다른 점', int(밖.sum()), '· 화살표가 서 있던 자리', (round(x0), round(y0))); return
        멈춤(f'{뒤}의 첫 이동에서 화살표가 멀리 간 프레임을 찾지 못함 — 화살표 밑이 빈 바탕이면 빈바탕화면을 쓴다')

    def 빈바탕화면(s, 이름, take):
        """다음 구간에서도 화살표가 같은 자리에 서 있어 녹화화면이 지우지 못하는 끝 화면 — 화살표 밑이 빈 바탕일 때만, 바로 오른쪽 칸으로 메운다."""
        import json
        from common import WORK as W_
        t = json.loads((W_ / take / 'timing.json').read_text(encoding='utf-8')); f = t['frames'][-1]['file']; g = np.asarray(Image.open(W_ / take / f).convert('RGB')).copy()
        x, y = (round(t['pointerEnd'][c] * W / 1843) for c in 'xy'); 줄 = slice(y - 8, min(H, y + 36)); 옆 = g[줄, x + 44:x + 84]
        if np.ptp(옆.astype(int), axis=1).max() >= 14: 멈춤(f'{take}: 화살표 옆이 빈 바탕이 아니다')
        g[줄, x - 6:x + 34] = 옆; Image.fromarray(g).save(s.dir / f'{이름}.png'); print('녹화 화면', f'{이름}.png', '—', take, '끝', f, '· 화살표', (x, y), '를 옆 칸으로 메움')

    def 굴리기(s, 창, 눈금, 자리=(960, 640)):
        """마우스 바퀴를 「눈금」만큼 굴린다(아래로 = 음수). 누르지 않으니 고른 칸 · 커서 자리가 그대로다."""
        if win32gui.GetForegroundWindow() != 창.h:
            창.놓기()
        win32api.SetCursorPos(자리); time.sleep(.2)
        for _ in range(abs(눈금)):
            win32api.mouse_event(win32con.MOUSEEVENTF_WHEEL, 0, 0, 120 if 눈금 > 0 else -120, 0); 내입력.write_text(str(time.time())); time.sleep(.12)
        time.sleep(.5)

    def 찍기(s, 이름, 창, 쉼=.8):
        if win32gui.GetForegroundWindow() != 창.h:
            창.놓기()
        win32api.SetCursorPos((W - 2, 400))            # 커서는 사진에 찍히지 않지만, 위에 올려 둔 단추의 설명 상자가 뜨지 않게 비켜 둔다
        time.sleep(쉼)
        im = ImageGrab.grab(bbox=(0, 0, W, H))
        if im.size != (W, H):
            멈춤(f'사진 크기가 {im.size}')
        for 칸 in 창.가릴칸():
            im = 이름가림(im, 칸)
        im = 표시줄덮기(im)
        p = s.dir / f'{이름}.png'; im.save(p); print('찍음', p.name, '—', win32gui.GetWindowText(창.h)); return p


def 새창(찾기, 앞=(), 초=25):
    """「찾기(창 번호)」가 참인 보이는 창 가운데 앞(이미 있던 것)에 없던 것 하나."""
    t = time.time()
    while time.time() - t < 초:
        out = [h for h in 창들(찾기) if h not in 앞]
        if out:
            return out[0]
        time.sleep(.3)
    멈춤('기다린 창이 뜨지 않음')


def 창들(찾기):
    out = []
    win32gui.EnumWindows(lambda h, _: out.append(h) if win32gui.IsWindowVisible(h) and 찾기(h) else None, None)
    return out


class _오피스:
    """오피스 프로그램 하나 — 학생처럼 파일로 열고(프로그램을 자동화로 켜면 첫 알림 창에서 답 없이 멈춘다), 뜬 뒤에 자동화 객체를 붙인다.
    그 프로그램이 이미 떠 있으면 멈춘다(사용자 문서를 건드리지 않는다). 끝나면 저장하지 않고 닫고 프로그램을 끈다."""
    prog = exe = 꼴 = 문서들 = None
    이름칸 = [1560, 2, 1694, 42]                        # 창 오른쪽 위 로그인한 이름과 동그란 그림(2026-12-25 이 PC의 오피스 2019, 배율 125%)

    def __init__(s, 경로):
        s.path = str(Path(경로).resolve())
        if not Path(s.path).is_file():
            멈춤('파일 없음: ' + s.path)

    def __enter__(s):
        for _ in range(20):
            if s.exe.lower() not in subprocess.run(['tasklist', '/FI', 'IMAGENAME eq ' + s.exe, '/NH'], capture_output=True).stdout.decode('cp949', 'replace').lower():
                break
            if 창들(lambda h: win32gui.GetClassName(h) == s.꼴) or not s.빈것끄기():
                멈춤(s.exe + '가 이미 떠 있다 — 사용자가 연 문서일 수 있어 손대지 않는다. 닫힌 뒤 다시')
            time.sleep(.7)
        else:
            멈춤(s.exe + '가 닫히지 않음')
        subprocess.Popen([os.path.join(r'C:\Program Files\Microsoft Office\Root\Office16', s.exe), *(['/q'] if s.exe == 'WINWORD.EXE' else []), s.path])
        s.h = 새창(lambda h: win32gui.GetClassName(h) == s.꼴 and Path(s.path).stem in win32gui.GetWindowText(h)); time.sleep(1.5)
        for _ in range(20):
            try:
                s.app = s.붙기(); break
            except pythoncom.com_error:
                time.sleep(.4)
        else:
            멈춤(s.prog + '에 붙지 못함')
        s.열린뒤(); s.놓기(); time.sleep(.8)
        return s

    def __exit__(s, *a):
        with contextlib.suppress(Exception):
            s.닫기()
        with contextlib.suppress(Exception):
            s.app.Quit()
        s.app = s.doc = None

    def 붙기(s):
        return win32com.client.GetActiveObject(s.prog)

    def 빈것끄기(s):
        """탐색기의 「미리 보기」 칸이 뒤에서 켠 것(보이지 않고 열린 문서가 없다)이면 끄고 True. 문서가 있으면 손대지 않고 False."""
        try:
            a = win32com.client.GetActiveObject(s.prog)
            if getattr(a, s.문서들).Count:
                return False
            a.Quit()
        except pythoncom.com_error:
            pass                                        # 아직 켜지는 중이거나 이미 꺼지는 중 — 조금 뒤 다시 본다
        return True

    def 열린뒤(s):
        pass

    def 놓기(s):
        맨앞(s.h)

    def 가릴칸(s):
        return [s.이름칸]


class 워드(_오피스):
    prog, exe, 꼴, 문서들 = 'Word.Application', 'WINWORD.EXE', 'OpusApp', 'Documents'

    def 열린뒤(s):
        s.doc = s.app.ActiveDocument; w = s.app.ActiveWindow
        s.전 = (w.View.ShowAll, w.DocumentMap)            # 사용자 화면 설정(편집 기호 · 탐색 창)은 닫기 앞에 되돌린다
        w.View.ShowAll = False; w.View.ShowParagraphs = False; w.DocumentMap = False; w.View.Type = 3

    def 배율(s, n):
        s.app.ActiveWindow.View.Zoom.Percentage = n; time.sleep(.4)

    def 자리(s, 글, 굴리기=True):
        """그 글을 화면 안으로 들이고 화면 자리 [x, y, w, h](실제 픽셀)를 돌려준다. 고르지는 않는다."""
        r = s.doc.Content; r.Find.ClearFormatting()
        if not r.Find.Execute(FindText=글, Forward=True, Wrap=0):
            멈춤(f'워드 문서에 「{글}」이 없음')
        if 굴리기:
            s.app.ActiveWindow.ScrollIntoView(r, True); time.sleep(.4)
        return [int(v) for v in s.app.ActiveWindow.GetPoint(0, 0, 0, 0, r)]

    def 닫기(s):
        w = s.app.ActiveWindow; w.View.ShowAll, w.DocumentMap = s.전; w.View.ShowParagraphs = True
        s.doc.Close(SaveChanges=0)


class 파워포인트(_오피스):
    prog, exe, 꼴, 문서들 = 'PowerPoint.Application', 'POWERPNT.EXE', 'PPTFrameClass', 'Presentations'

    def 열린뒤(s):
        s.doc = s.app.ActivePresentation

    def 장(s, n):
        s.app.ActiveWindow.View.GotoSlide(n); time.sleep(.5)

    def 노트칸(s, 장높이):
        """장 칸의 높이를 창의 「장높이」%로 — 작을수록 아래 노트 칸이 커진다(100이면 접힌다)."""
        s.app.ActiveWindow.SplitVertical = 장높이; time.sleep(.5)

    def 제목들(s):
        return [next((x.TextFrame.TextRange.Text for x in p.Shapes if x.HasTextFrame and x.TextFrame.HasText), '') for p in s.doc.Slides]

    def 닫기(s):
        s.doc.Saved = True; s.doc.Close()


class 나란히(파워포인트):
    """발표 자료 둘을 왼쪽 · 오른쪽 반씩에 놓는다. 창마다 리본을 접어 장이 크게 보이게 한다. 장(왼쪽 몇째, 오른쪽 몇째)로 넘긴다."""
    def __init__(s, 왼쪽, 오른쪽, 보기='장'):
        super().__init__(왼쪽); s.둘째, s.보기 = str(Path(오른쪽).resolve()), 보기
        if not Path(s.둘째).is_file():
            멈춤('파일 없음: ' + s.둘째)

    def 열린뒤(s):
        super().열린뒤(); s.doc2 = s.app.Presentations.Open(s.둘째); time.sleep(1.5)
        s.창둘 = [d.Windows(1) for d in (s.doc, s.doc2)]

    def 놓기(s):
        s.hs = []
        for i, w in enumerate(s.창둘):
            w.Activate(); time.sleep(.4)
            h = win32gui.GetForegroundWindow() if win32gui.GetClassName(win32gui.GetForegroundWindow()) == s.꼴 else None
            h = h or next(x for x in 창들(lambda x: win32gui.GetClassName(x) == s.꼴) if Path([s.path, s.둘째][i]).stem in win32gui.GetWindowText(x))
            win32gui.ShowWindow(h, win32con.SW_RESTORE); win32gui.SetWindowPos(h, win32con.HWND_TOP, i * W // 2 - 9 * (1 - i) - (9 if i else 0), 0, W // 2 + 18, H - 표시줄 + 9, 0)
            if s.app.CommandBars.GetPressedMso('MinimizeRibbon') == 0:
                s.app.CommandBars.ExecuteMso('MinimizeRibbon'); s.접음 = True
            w.ViewType = 7 if s.보기 == '여러 장' else 9
            if s.보기 != '여러 장':
                w.SplitVertical = 100                   # 장 아래 노트 칸을 접어 장을 크게
            s.hs.append(h); time.sleep(.5)
        s.h = s.hs[1]

    def 장(s, 왼쪽, 오른쪽):
        for w, n in zip(s.창둘, (왼쪽, 오른쪽)):
            w.Activate(); w.View.GotoSlide(n); time.sleep(.3)

    def 가릴칸(s):
        return [[606, 2, 728, 42], [1566, 2, 1694, 42]]     # 두 창의 로그인한 이름

    def 닫기(s):
        if getattr(s, '접음', False):                     # 리본을 접은 것은 사용자 설정으로 남으니 되돌린다
            s.app.CommandBars.ExecuteMso('MinimizeRibbon'); time.sleep(.4)
        for d in (s.doc2, s.doc):
            d.Saved = True; d.Close()


class 엑셀(_오피스):
    prog, exe, 꼴, 문서들 = 'Excel.Application', 'EXCEL.EXE', 'XLMAIN', 'Workbooks'

    def 붙기(s):                                         # 엑셀은 앞에 떠 있는 동안 자기를 알리지 않는다 — 열린 파일 이름으로 붙는다
        return win32com.client.GetObject(s.path).Application

    def 열린뒤(s):
        s.doc = s.app.ActiveWorkbook

    def 닫기(s):
        s.doc.Close(SaveChanges=False)


class 창:
    """창 번호만 아는 창(탐색기 · 한글) — 찍기에 쓴다."""
    def __init__(s, h, 칸=()):
        s.h, s.칸 = h, list(칸)

    def 놓기(s):
        맨앞(s.h)

    def 가릴칸(s):
        return s.칸


탐색기가릴칸 = [[36, 572, 196, 690], [1572, 161, 1920, 992]]      # 왼쪽 「바로 가기」에 사용자가 고정해 둔 폴더 이름 세 줄 · 오른쪽 「미리 보기」 칸(2026-12-25 이 PC)


@contextlib.contextmanager
def 탐색기(경로, 고를것=None):
    """윈도우 탐색기로 그 폴더를 연다. 고를것을 주면 그 파일을 고른 채 — VS Code의 「파일 탐색기에 표시」가 여는 모습 그대로."""
    맞나 = lambda h: win32gui.GetClassName(h) == 'CabinetWClass'; 있던 = 창들(맞나)
    p = str((Path(경로) / 고를것 if 고를것 else Path(경로)).resolve())
    subprocess.Popen(f'explorer.exe /select,"{p}"' if 고를것 else f'explorer.exe "{p}"')
    h = 새창(맞나, 있던); time.sleep(1.5); 맨앞(h); time.sleep(.8)
    try:
        yield 창(h, 탐색기가릴칸)
    finally:
        with contextlib.suppress(Exception):
            win32gui.PostMessage(h, win32con.WM_CLOSE, 0, 0)


class 한글:
    """한글로 문서를 연다 — 오피스처럼 학생이 여는 길로 열고, 뜬 뒤에 실행 중인 한글 객체에 붙는다(자동화로 열면 보안 창이 뜬다)."""
    exe = r'D:\etc\Hnc\Office 2022\HOffice120\bin\Hwp.exe'
    맞나 = staticmethod(lambda h: 'Hwp.exe' in win32gui.GetClassName(h) and win32gui.GetWindowText(h).endswith('한글'))

    def __init__(s, 경로):
        s.path = str(Path(경로).resolve())
        if not Path(s.path).is_file():
            멈춤('파일 없음: ' + s.path)

    def __enter__(s):
        if 창들(s.맞나):
            멈춤('한글이 이미 떠 있다 — 사용자가 연 문서일 수 있어 손대지 않는다. 닫힌 뒤 다시')
        subprocess.Popen([s.exe, s.path])
        s.h = 새창(lambda h: s.맞나(h) and Path(s.path).name in win32gui.GetWindowText(h), 초=60); time.sleep(1.5)
        rot, ctx = pythoncom.GetRunningObjectTable(), pythoncom.CreateBindCtx(0)
        m = next((m for m in rot if 'hwpobject' in m.GetDisplayName(ctx, None).lower()), None) or 멈춤('실행 중인 한글 객체가 없음')
        s.app = win32com.client.Dispatch(rot.GetObject(m).QueryInterface(pythoncom.IID_IDispatch))
        맨앞(s.h); time.sleep(.8)
        return s

    def 놓기(s):
        맨앞(s.h)

    def 보이기(s, 글):
        """그 글이 화면에 들어오게 굴린다(커서가 그 글 뒤로 간다 — 고른 채로 두지 않는다)."""
        s.app.HAction.Run('MoveDocBegin'); f = s.app.HParameterSet.HFindReplace
        s.app.HAction.GetDefault('RepeatFind', f.HSet); f.FindString, f.IgnoreMessage, f.Direction = 글, 1, 0
        if not s.app.HAction.Execute('RepeatFind', f.HSet):
            멈춤(f'한글 문서에 「{글}」이 없음')
        s.app.HAction.Run('Cancel'); time.sleep(.6)

    def 굴리기(s, 사진, 눈금):
        사진.굴리기(s, 눈금)

    def 배율(s, n):
        v = s.app.HParameterSet.HViewProperties; s.app.HAction.GetDefault('ViewZoom', v.HSet)
        v.ZoomType, v.ZoomRatio = 0, n; s.app.HAction.Execute('ViewZoom', v.HSet); time.sleep(.5)

    def 가릴칸(s):
        return []

    def __exit__(s, *a):
        with contextlib.suppress(Exception):
            s.app.Clear(1); s.app.Quit()
        s.app = None
        for _ in range(40):                              # 창이 다 닫힌 뒤에 돌아간다 — 바로 다음 문서를 열면 「이미 떠 있다」로 멈춘다
            if not 창들(s.맞나):
                break
            time.sleep(.3)
