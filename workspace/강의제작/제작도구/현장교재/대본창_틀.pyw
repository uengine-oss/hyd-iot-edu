"""현장 실습 대본 창 — 내 화면에만 뜨고 빔(학생 화면)에는 나가지 않는다. 두 번 눌러 켠다. Windows에 들어 있는 기능과 파이썬만 쓴다.

F9 다음 · F8 이전 · F6 복사(부탁 글, 명령) · F7 빔에 내 화면 내보내기/그만두기 · F10 대본 잠깐 숨기기

처음에는 작업 표시줄처럼 화면 한쪽에 붙는다. 가득 채운 창(VS Code · 브라우저)은 윈도우가 남은 자리에 맞춰 주니 대본이 실습 화면을 가리지 않는다. 「띄우기」를 누르면 떠 있는 창이 된다.
빔은 「확장」으로 붙은 두 번째 화면이다. 실습을 시작하면 그 화면에 내 화면을 비추되(윈도우 돋보기 기능) 이 창은 뺀다. 붙어 있을 때는 대본이 차지한 칸을 빼고 남은 자리만 빔에 꽉 차게 비춘다.
복제로 바뀌면(파워포인트가 쇼를 끝내며 되돌리기도 한다) 대본을 먼저 숨기고 확장으로 다시 바꾼다.
흐린 글({{ … }})은 시간이 모자랄 때 건너뛰어도 되는 말이다. 「빠르게」를 누르면 그 말이 사라지고, 건너뛰어도 되는 장면과 단계는 F9가 지나친다.
전에 켜 둔 대본 창이 있으면 닫고 이어받는다. 「▶」 줄을 누르면 수업에 쓸 프로그램을 켜거나, 내가 방금 푼 실습 폴더에 키를 넣어 준다.
이 파일은 `실습대본.py`가 대본과 사진을 채워 만든다. 고칠 때는 대본 원고나 `대본창_틀.pyw`를 고쳐 다시 만든다."""
import atexit
import ctypes
import http.server
import json
import os
import queue
import re
import shutil
import socket
import sys
import threading
import time
import tkinter as tk
import traceback
import webbrowser
import winreg
from base64 import b64decode
from ctypes import wintypes as w
from pathlib import Path
from tkinter import messagebox
from urllib.parse import quote

자료 = None      # {'제목', '판', '실습': [{'번호', '이름', '안내', '주소', '가이드파일', '끝말', '빔', '장면': [...]}], '사진': {이름: PNG base64}} — 실습대본.py가 채운다
기억자리 = Path.home() / '.현장실습대본창.json'
여기 = Path(__file__).resolve().parent if '__file__' in globals() else Path()      # 교재와 실습 폴더, 학생에게 줄 키가 이 창 옆에 있다

u = ctypes.WinDLL('user32', use_last_error=True)
돋 = ctypes.WinDLL('Magnification', use_last_error=True)
k = ctypes.WinDLL('kernel32', use_last_error=True)
셸 = ctypes.WinDLL('shell32')
데 = ctypes.WinDLL('dwmapi')
핸들 = w.HWND
for 이름, 답, 받기 in (
        ('GetAncestor', 핸들, [핸들, w.UINT]), ('GetDpiForSystem', w.UINT, []), ('SetWindowDisplayAffinity', w.BOOL, [핸들, w.DWORD]),
        ('GetWindowLongPtrW', ctypes.c_ssize_t, [핸들, ctypes.c_int]), ('SetWindowLongPtrW', ctypes.c_ssize_t, [핸들, ctypes.c_int, ctypes.c_ssize_t]),
        ('SetWindowPos', w.BOOL, [핸들, 핸들] + [ctypes.c_int] * 4 + [w.UINT]), ('InvalidateRect', w.BOOL, [핸들, ctypes.c_void_p, w.BOOL]), ('RedrawWindow', w.BOOL, [핸들, ctypes.c_void_p, ctypes.c_void_p, w.UINT]),
        ('CreateWindowExW', 핸들, [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD] + [ctypes.c_int] * 4 + [핸들, w.HMENU, w.HINSTANCE, w.LPVOID]),
        ('GetMonitorInfoW', w.BOOL, [w.HMONITOR, ctypes.c_void_p]), ('MonitorFromPoint', w.HMONITOR, [w.POINT, w.DWORD]),
        ('MonitorFromWindow', w.HMONITOR, [핸들, w.DWORD]), ('GetForegroundWindow', 핸들, []), ('SetForegroundWindow', w.BOOL, [핸들]), ('GetAsyncKeyState', w.SHORT, [ctypes.c_int]), ('RegisterHotKey', w.BOOL, [핸들, ctypes.c_int, w.UINT, w.UINT]), ('GetMessageW', ctypes.c_int, [ctypes.POINTER(w.MSG), 핸들, w.UINT, w.UINT])):
    함수 = getattr(u, 이름)
    함수.restype, 함수.argtypes = 답, 받기
돋.MagSetWindowSource.argtypes = [핸들, w.RECT]
돋.MagSetWindowTransform.argtypes = [핸들, ctypes.c_void_p]
돋.MagSetWindowFilterList.argtypes = [핸들, w.DWORD, ctypes.c_int, ctypes.POINTER(핸들)]
k.GetModuleHandleW.restype, k.GetModuleHandleW.argtypes = w.HMODULE, [w.LPCWSTR]
k.GlobalAlloc.restype, k.GlobalAlloc.argtypes = ctypes.c_void_p, [w.UINT, ctypes.c_size_t]
k.GlobalLock.restype, k.GlobalLock.argtypes, k.GlobalUnlock.argtypes = ctypes.c_void_p, [ctypes.c_void_p], [ctypes.c_void_p]
u.OpenClipboard.argtypes, u.SetClipboardData.restype, u.SetClipboardData.argtypes = [핸들], w.HANDLE, [w.UINT, w.HANDLE]
k.CreateMutexW.restype, k.CreateMutexW.argtypes = w.HANDLE, [w.LPVOID, w.BOOL, w.LPCWSTR]

남색, 파랑, 글색, 흐림, 종이, 연파랑, 형광, 초록, 빨강, 갈색, 옅음 = '#12284B', '#1B5FAA', '#1d2733', '#5D6876', '#fffdf7', '#e6eff9', '#ffe98a', '#1c7c4a', '#b3261e', '#8a5a00', '#7d8896'


# ── 화면 ─────────────────────────────────────────────
class 화면정보(ctypes.Structure):
    _fields_ = [('cbSize', w.DWORD), ('rcMonitor', w.RECT), ('rcWork', w.RECT), ('dwFlags', w.DWORD)]


def 화면(h):
    m = 화면정보(cbSize=ctypes.sizeof(화면정보))
    u.GetMonitorInfoW(h, ctypes.byref(m))
    a, b = m.rcMonitor, m.rcWork
    return (a.left, a.top, a.right, a.bottom), (b.left, b.top, b.right, b.bottom)


def 화면들():
    모음 = []
    꼴 = ctypes.WINFUNCTYPE(ctypes.c_int, w.HMONITOR, w.HDC, ctypes.POINTER(w.RECT), w.LPARAM)
    u.EnumDisplayMonitors(None, None, 꼴(lambda h, *_: 모음.append(h) or 1), 0)
    return [화면(h)[0] for h in 모음]


def 보이는창들():
    """화면에 떠 있는 프로그램 창들. 윈도우가 뒤에 숨겨 둔 앱 창은 뺀다."""
    모음, 꼴 = [], ctypes.WINFUNCTYPE(w.BOOL, 핸들, w.LPARAM)

    def 보기(h, _):
        숨음 = w.DWORD()
        데.DwmGetWindowAttribute(핸들(h), 14, ctypes.byref(숨음), 4)
        if u.IsWindowVisible(핸들(h)) and not 숨음.value:
            모음.append(h)
        return True
    u.EnumWindows(꼴(보기), 0)
    return 모음


def 클립보드에(창, 글):
    """글을 그 자리에서 넣는다. Tk의 복사는 `update()`로 마무리해야 하는데, 빔을 비추는 동안에는 할 일이 끊이지 않아 `update()`가 돌아오지 않는다 — 단추가 「복사됨」으로 바뀌지 않고, 창을 닫을 때 오류가 났다."""
    b = (글.replace('\r\n', '\n').replace('\n', '\r\n') + '\0').encode('utf-16-le')
    for _ in range(20):      # 다른 프로그램이 쓰는 중이면 잠깐 기다린다
        if u.OpenClipboard(창):
            break
        time.sleep(.01)
    else:
        return False
    try:
        u.EmptyClipboard()
        칸 = k.GlobalAlloc(2, len(b))
        ctypes.memmove(k.GlobalLock(칸), b, len(b))
        k.GlobalUnlock(칸)
        return bool(u.SetClipboardData(13, 칸))
    finally:
        u.CloseClipboard()


def 앞창닫기():
    """전에 켜 둔 대본 창을 닫는다 — 숨어 있어서 안 보일 때도 있다. 다시 켠 사람은 지금 누른 것이 나오기를 바란다."""
    모음, 꼴 = [], ctypes.WINFUNCTYPE(w.BOOL, 핸들, w.LPARAM)

    def 보기(h, _):
        이름, 종류 = ctypes.create_unicode_buffer(99), ctypes.create_unicode_buffer(40)
        u.GetWindowTextW(핸들(h), 이름, 99)
        u.GetClassNameW(핸들(h), 종류, 40)
        if 종류.value == 'TkTopLevel' and re.search(r'현장 \d+회 실습 대본', 이름.value):
            모음.append(h)
        return True
    u.EnumWindows(꼴(보기), 0)
    for h in 모음:
        u.PostMessageW(핸들(h), 0x10, 0, 0)
    return len(모음)


def 받는곳():
    """인터넷에서 받은 파일이 쌓이는 폴더. 다른 드라이브로 옮겨 쓰는 PC도 있어 윈도우에 물어본다."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders') as 칸:
            return Path(os.path.expandvars(winreg.QueryValueEx(칸, '{374DE290-123F-4565-9164-39C4925E467B}')[0]))
    except OSError:
        return Path.home() / 'Downloads'


def 마우스화면():
    p = w.POINT()
    u.GetCursorPos(ctypes.byref(p))
    return 화면(u.MonitorFromPoint(p, 2))


class 연결길(ctypes.Structure):      # DISPLAYCONFIG_PATH_INFO(72바이트)에서 어느 그림을 내보내는지만 읽는다
    _fields_ = [('낮은', w.DWORD), ('높은', w.LONG), ('번호', w.DWORD), ('나머지', w.DWORD * 15)]


def 복제인가():
    """같은 그림을 두 화면에 내보내고 있으면 참 — 그때는 이 창도 빔에 보인다."""
    n, m = w.UINT(), w.UINT()
    if u.GetDisplayConfigBufferSizes(2, ctypes.byref(n), ctypes.byref(m)):
        return False
    길, 꼴 = (연결길 * n.value)(), (ctypes.c_byte * 64 * max(1, m.value))()
    if u.QueryDisplayConfig(2, ctypes.byref(n), 길, ctypes.byref(m), 꼴, None):
        return False
    return n.value > len({(x.낮은, x.높은, x.번호) for x in 길[:n.value]})


def 화면바꾸기(어떻게):
    """1 내 화면만 · 2 복제 · 4 확장. 윈도우 키+P와 같다."""
    return u.SetDisplayConfig(0, None, 0, None, 0x80 | 어떻게) == 0


# ── 화면 한쪽에 붙기 ───────────────────────────────────
class 붙임자료(ctypes.Structure):      # APPBARDATA — 작업 표시줄처럼 화면 한쪽을 차지할 때 윈도우와 주고받는 것
    _fields_ = [('크기', w.DWORD), ('창', 핸들), ('알림', w.UINT), ('쪽', w.UINT), ('자리', w.RECT), ('덤', w.LPARAM)]


class 붙기:
    """윈도우에 자리를 맡아 두고 돌려준다. 돌려주지 않고 끝나면 그 자리가 빈 채로 남으니, 어떻게 끝나든 떼기()를 부른다."""
    def __init__(s):
        s.자료 = None
        atexit.register(s.떼기)

    def 붙이기(s, 창, 화면칸, 쪽, 폭):
        """차지한 자리 (왼, 위, 오른, 아래)를 돌려준다."""
        s.떼기()
        l, t, r, b = 화면칸
        s.자료 = x = 붙임자료(ctypes.sizeof(붙임자료), 창, 0x8001, 0 if 쪽 == '왼쪽' else 2)
        셸.SHAppBarMessage(0, ctypes.byref(x))
        x.자리 = w.RECT(l, t, l + 폭, b) if 쪽 == '왼쪽' else w.RECT(r - 폭, t, r, b)
        셸.SHAppBarMessage(2, ctypes.byref(x))      # 작업 표시줄과 겹치지 않게 위아래를 줄여 준다
        if 쪽 == '왼쪽':
            x.자리.right = x.자리.left + 폭
        else:
            x.자리.left = x.자리.right - 폭
        셸.SHAppBarMessage(3, ctypes.byref(x))
        return x.자리.left, x.자리.top, x.자리.right, x.자리.bottom

    def 떼기(s):
        if s.자료 is not None:
            셸.SHAppBarMessage(1, ctypes.byref(s.자료))
        s.자료 = None


# ── 빔에 내보내기 ─────────────────────────────────────
class 빔:
    def __init__(s, 뿌리):
        s.뿌리, s.판, s.렌즈 = 뿌리, None, None
        if not 돋.MagInitialize():
            raise OSError('윈도우 돋보기 기능을 켜지 못했습니다')

    @property
    def 켜짐(s):
        return s.판 is not None

    def 켜기(s, 내, 빔쪽, 뺄창):
        """내 화면을 빔 화면 가득 비춘다. 뺄 창을 빼지 못하면 켜지 않는다."""
        s.끄기()
        내폭, 내높이, 폭, 높이 = 내[2] - 내[0], 내[3] - 내[1], 빔쪽[2] - 빔쪽[0], 빔쪽[3] - 빔쪽[1]
        배 = min(폭 / 내폭, 높이 / 내높이)
        W, H = round(내폭 * 배), round(내높이 * 배)
        판 = tk.Toplevel(s.뿌리, bg='black')
        판.overrideredirect(True)
        판.attributes('-topmost', True)
        판.geometry(f'{폭}x{높이}+{빔쪽[0]}+{빔쪽[1]}')
        판.update_idletasks()      # update()를 쓰면 다 만들기 전에 돌기()가 끼어든다
        s.렌즈 = u.CreateWindowExW(0, 'Magnifier', '빔', 0x50000001, (폭 - W) // 2, (높이 - H) // 2, W, H, 판.winfo_id(), None, k.GetModuleHandleW(None), None)
        if not s.렌즈 or not s.빼기(뺄창):
            판.destroy()
            s.렌즈 = None
            return False
        if abs(배 - 1) > .001:
            돋.MagSetWindowTransform(s.렌즈, ctypes.byref((ctypes.c_float * 9)(배, 0, 0, 0, 배, 0, 0, 0, 1)))
        s.어디, s.판 = w.RECT(*내), 판
        s.비추기()
        return True

    def 빼기(s, 창들):
        return bool(돋.MagSetWindowFilterList(s.렌즈, 0, len(창들), (핸들 * len(창들))(*창들)))

    def 비추기(s):
        돋.MagSetWindowSource(s.렌즈, s.어디)
        u.InvalidateRect(s.렌즈, None, True)

    def 끄기(s):
        if s.판 is not None:
            s.판.destroy()
            u.ClipCursor(None)
        s.판 = s.렌즈 = None


# ── 어느 창에 있든 듣는 키 ─────────────────────────────
class 키듣기(threading.Thread):
    글쇠 = {0x75: '복사', 0x76: '빔', 0x77: '이전', 0x78: '다음', 0x79: '숨김'}      # F6 ~ F10

    def __init__(s):
        super().__init__(daemon=True)
        s.줄, s.못쓰는것, s.준비 = queue.Queue(), [], threading.Event()

    def run(s):
        for n, v in enumerate(s.글쇠, 1):
            if not u.RegisterHotKey(None, n, 0x4000, v):      # 누르고 있어도 한 번만
                s.못쓰는것.append(f'F{v - 0x6F}')
        s.준비.set()
        m, 이름들 = w.MSG(), list(s.글쇠.values())
        while u.GetMessageW(ctypes.byref(m), None, 0, 0) > 0:
            if m.message == 0x312:
                s.줄.put(이름들[m.wParam - 1])


# ── 창 ───────────────────────────────────────────────
def 겉창(창):
    return u.GetAncestor(창.winfo_id(), 2)


def 숨은창으로(창):
    """화면 공유 · 녹화 · 비추기에 안 찍히고, 작업 표시줄에도 안 나오는 창으로 만든다."""
    창.update_idletasks()
    h = 겉창(창)
    u.SetWindowLongPtrW(h, -20, u.GetWindowLongPtrW(h, -20) | 0x08000000 | 0x80)
    u.SetWindowDisplayAffinity(h, 0x11)
    return h


# 열어 둔 가이드가 대본을 따라온다. 뒤에 있는 탭은 브라우저가 시계를 늦추니, 앞으로 나올 때 바로 한 번 더 묻는다
따라가기 = '''<script>{ let 앞 = ''; const 가기 = async () => {
  const 글 = await (await fetch('/where')).text(); if (글 === 앞) return; 앞 = 글; const [무엇, 몇] = JSON.parse(글), e = document.querySelectorAll(무엇)[몇]; if (!e) return;
  for (let d = e; d; d = d.parentElement) if (d.tagName === 'DETAILS') d.open = true;
  e.scrollIntoView({ behavior: 'instant', block: 몇 || 무엇 === 'figure' ? 'center' : 'start' }); };      // 가이드는 천천히 굴러가게 돼 있어, 그대로 두면 먼 자리로 가는 동안 엉뚱한 사진이 빔에 보인다
setInterval(() => 가기().catch(() => 0), 500); document.addEventListener('visibilitychange', () => document.hidden || 가기().catch(() => 0)); 가기(); }</script>'''


class 가이드문(http.server.BaseHTTPRequestHandler):
    """이 창 옆에 둔 가이드 한 파일만, 이 PC 안에서만 보여 준다. 열어 둔 탭은 하나면 된다 — 장면을 넘기면 그 장면의 단계나 사진으로 스스로 옮겨 간다."""
    def do_GET(s):
        글, 꼴 = (json.dumps(s.server.곳).encode(), 'application/json') if s.path == '/where' else (s.server.파일.read_bytes() + 따라가기.encode(), 'text/html; charset=utf-8')
        s.send_response(200)
        s.send_header('Content-Type', 꼴)
        s.send_header('Cache-Control', 'no-store')
        s.send_header('Content-Length', str(len(글)))
        s.end_headers()
        s.wfile.write(글)

    def log_message(s, *_):      # 콘솔 없이 켠 창에는 적을 곳이 없어 오류가 난다
        pass


class 대본창(tk.Tk):
    def __init__(s):
        s.쓰던창 = u.GetForegroundWindow()
        super().__init__()
        s.맞추는중, s.글꼴들 = False, {}
        s.withdraw()
        s.protocol('WM_DELETE_WINDOW', s.끝내기)
        s.배 = u.GetDpiForSystem() / 96
        s.기억 = {'글자': 19, '사진': True, '어디까지': {}, '붙임': '오른쪽', '폭': 420, '크기': [440, 640], '자리': None, '사진자리': None}      # 어디까지: {대본 이름: 몇 번째 실습} — 회마다 창이 따로라 따로 적는다
        s.시작, s.쉼, s.떠난 = {}, {}, {}      # {교재 장: 그 장의 실습을 시작한 때 · 쉬기 시작한 때 · 첫 화면으로 나온 때}
        s.붙음, s.하던, s.크게, s.어긋난 = None, None, False, 0      # 붙어서 차지한 자리 · 「막히면」을 보기 전의 장면 · 사진을 크게 띄웠나 · 자리가 틀어진 채 지난 횟수
        try:
            s.기억.update(json.loads(기억자리.read_text(encoding='utf-8')))
        except (OSError, ValueError):
            pass
        s.i, s.j, s.복사차례, s.바퀴, s.원함, s.감춤, s.목차중, s.되돌릴, s.탈 = None, 0, 0, 0, False, False, False, None, ''
        s.문 = None      # 가이드를 처음 열 때 만든다
        s.빠름 = False      # 적어 두지 않는다 — 다음에 켤 때는 늘 다 보인다
        s.확장하기()
        s.내, s.일터 = 마우스화면()
        s.그림들 = []
        s.짓기()
        s.사진창짓기()
        s.빔, s.붙는일 = 빔(s), 붙기()
        s.붙이기(s.기억['붙임'])
        s.키 = 키듣기()
        s.키.start()
        s.키.준비.wait(2)
        s.복제중 = False
        s.처음()
        s.나타내기()
        s.돌기()

    def px(s, n):
        return round(n * s.배)

    # 화면 상태
    def 확장하기(s):
        """복제이거나 화면이 하나로만 잡혀 있으면 확장으로 바꿔 본다. 빔이 없으면 아무 일도 일어나지 않는다."""
        복제 = 복제인가()
        if len(화면들()) > 1 and not 복제:
            return
        if 화면바꾸기(4):
            끝 = time.time() + 5
            while time.time() < 끝 and len(화면들()) < 2:
                time.sleep(.1)
            if len(화면들()) > 1 and s.되돌릴 is None:
                s.되돌릴 = 2 if 복제 else 1

    def 빔쪽(s):
        return next((x for x in 화면들() if x != s.내), None)

    def 볼곳(s):
        """빔에 비출 자리 — 떠 있으면 내 화면 전부, 붙어 있으면 대본과 작업 표시줄을 뺀 나머지."""
        if not s.붙음:
            return s.내
        (l, _, r, _), (a, t, c, b) = s.내, s.붙음
        return (c, t, r, b) if s.기억['붙임'] == '왼쪽' else (l, t, a, b)

    def 붙이기(s, 쪽):
        """화면 한쪽에 붙거나(왼쪽 · 오른쪽) 떼어 띄운다(None)."""
        s.기억['붙임'], s.크게 = 쪽, False
        if 쪽:
            반 = (s.내[2] - s.내[0]) // 2
            s.붙음 = l, t, r, b = s.붙는일.붙이기(겉창(s), s.내, 쪽, min(반, max(s.px(400), s.px(s.기억['폭']))))
            s.geometry(f'{r - l}x{b - t}+{l}+{t}')
        elif s.붙음:
            s.붙는일.떼기()
            s.붙음 = None
            s.update_idletasks()
            W, H = (s.px(n) for n in s.기억['크기'])
            x, y = s.기억['자리'] or (s.일터[0] + s.px(10), s.일터[3] - H - s.px(10))
            s.놓기(s, x, y, W, H)
        s.붙임단추.configure(text='띄우기' if 쪽 else '붙이기')
        s.손잡이.pack_forget()
        s.손잡이.configure(text='◣' if 쪽 == '오른쪽' else '◢', cursor='sb_h_double_arrow' if 쪽 else 'size_nw_se')
        s.손잡이.pack(side='left' if 쪽 == '오른쪽' else 'right')
        if s.원함 and s.빔.켜짐:
            s.빔켜기()
        for 때 in (60, 400):
            s.after(때, s.다시칠하기)

    def 다시칠하기(s):
        """창 크기가 바뀌면 자리를 옮긴 단추들이 뒤가 비쳐 보이는 채로 남을 수 있다 — 캡처에서 뺀 창이라 윈도우가 옮겨 붙인 그림이 비어 있는 것으로 보인다. 통째로 다시 칠하게 한다."""
        for 창 in (s, s.사진창):
            u.RedrawWindow(겉창(창), None, None, 0x485)      # 무효로 하고 · 지우고 · 안의 창 모두 · 테두리까지

    def 붙임바꾸기(s):
        s.붙이기(None if s.붙음 else s.기억.get('붙던쪽', '오른쪽'))
        s.사진보이기()
        s.맞추기()
        s.적어두기()

    def 복제막기(s):
        """복제로 바뀌면 대본을 먼저 숨기고, 확장으로 되돌린 뒤 다시 띄운다."""
        s.withdraw()
        s.사진창.withdraw()
        s.빔.끄기()
        s.확장하기()
        s.복제중 = 복제인가()
        if s.복제중:      # 확장이 안 되는 자리다 — 글은 지우고 알림만 띄운다
            s.처음()
            s.쓰기('대본을 숨겼습니다')
            s.글.insert('end', '화면이 「복제」라서 이 창이 학생에게도 보입니다.\n\n윈도우 키 + P를 누르고 「확장」을 고르면 대본이 다시 나옵니다. 확장이 안 되면 탭으로 보세요.', '말')
            s.다씀()
        s.나타내기()

    def 살피기(s):
        """반 초마다: 내 화면의 크기가 바뀌었나, 빔이 빠지거나 새로 붙었나."""
        if s.내 not in 화면들():
            s.내, s.일터 = 화면(u.MonitorFromWindow(겉창(s), 2))
            s.빔.끄기()
            s.붙이기(s.기억['붙임']) if s.붙음 else s.놓기(s, *s.자리(s))
        elif s.붙음:      # 화면을 꽂고 뽑으면 윈도우가 맡아 둔 자리를 잊기도 한다
            일터 = 화면(u.MonitorFromWindow(겉창(s), 2))[1]
            s.어긋난 = 0 if (일터[0] == s.붙음[2] if s.기억['붙임'] == '왼쪽' else 일터[2] == s.붙음[0]) else s.어긋난 + 1
            if s.어긋난 == 4:
                s.어긋난 = 0
                s.붙이기(s.기억['붙임'])
        쪽 = s.빔쪽()
        if s.빔.켜짐 and 쪽 is None:
            s.빔.끄기()
        elif s.원함 and not s.빔.켜짐 and 쪽:
            s.빔켜기()
        if not s.감춤:
            for 창 in [s] + ([s.사진창] if s.사진창.winfo_viewable() else []):
                u.SetWindowPos(겉창(창), 핸들(-1), 0, 0, 0, 0, 0x13)
        if s.빔.켜짐:
            u.SetWindowPos(겉창(s.빔.판), 핸들(-1), 0, 0, 0, 0, 0x13)
            if not u.GetAsyncKeyState(1) & 0x8000:      # 창을 끌고 있는 동안은 기다린다
                for h in 보이는창들():
                    s.데려오기(h)
        s.빔상태()

    def 데려오기(s, h):
        """빔에 비추는 동안 그 화면에 열린 프로그램은 그림에 덮여 보이지 않는다(VS Code는 전에 쓰던 화면에 다시 열린다). 그래서 내 화면으로 옮긴다. 앞에 있던 창은 그대로 앞에 있다.
        제목 줄이 없는 창(교재 쇼, 카톡)은 두고 — 옮기면 내 화면을 덮거나 빔에 보인다."""
        임자, 칸 = w.DWORD(), w.RECT()
        u.GetWindowThreadProcessId(핸들(h), ctypes.byref(임자))
        if not h or 임자.value == k.GetCurrentProcessId() or u.GetWindowLongPtrW(핸들(h), -16) & 0xC00000 != 0xC00000 or u.IsIconic(핸들(h)):
            return
        if 화면(u.MonitorFromWindow(핸들(h), 2))[0] != s.빔쪽():
            return
        커짐, 앞 = u.IsZoomed(핸들(h)), h == u.GetForegroundWindow()
        if 커짐:
            u.ShowWindow(핸들(h), 9 if 앞 else 4)      # 뒤에 있던 창은 앞으로 나서지 않게 크기만 되돌린다
        u.GetWindowRect(핸들(h), ctypes.byref(칸))
        l, t, r, b = s.볼곳() if s.붙음 else s.일터
        폭, 높이 = (r - l, b - t) if 커짐 and not 앞 else (min(칸.right - 칸.left, r - l), min(칸.bottom - 칸.top, b - t))
        u.SetWindowPos(핸들(h), 핸들(0), l + (r - l - 폭) // 2, t + (b - t - 높이) // 2, 폭, 높이, 0x14)
        if 커짐 and 앞:
            u.ShowWindow(핸들(h), 3)

    def 빔켜기(s):
        s.원함 = True
        쪽 = s.빔쪽()
        if 쪽 and not s.빔.켜기(s.볼곳(), 쪽, [겉창(s), 겉창(s.사진창)]):
            s.원함 = False
            s.알림('대본 창을 빼지 못해서 빔에 내보내지 않았습니다. 창을 껐다가 다시 켜 주세요.', 빨강)
        s.빔상태()

    def 빔끄기(s):
        s.원함 = False
        s.빔.끄기()
        s.빔상태()

    def 빔상태(s):
        글, 색 = (('F7 빔 켜짐', 초록) if s.빔.켜짐 else ('빔 없음', 흐림) if s.빔쪽() is None else ('F7 빔 꺼짐', 흐림))
        s.빔글.configure(text=글, fg=색)
        장 = 자료['실습'][s.i]['장'] if s.i is not None else None
        때, 쉼 = s.시작.get(장), s.쉼.get(장)
        s.시계.configure(text='' if 때 is None else f'{int(((쉼 or time.time()) - 때) // 60)}분째' + (' · 쉬는 중' if 쉼 else ''))
        남음 = 자료['실습'][s.i]['장면'][s.j]['남음'] if s.i is not None and not s.목차중 else None      # 이 실습을 마칠 때까지 몇 분이 드나 — 남은 수업 시간보다 길면 「빠르게」를 누른다
        s.남은글.configure(text='' if not 남음 else f'빠르게 끝까지 {남음[1]}분' if s.빠름 else f'끝까지 {남음[0]}분 · 빠르게 {남음[1]}분')

    def 쉬기(s, 쉼):
        """쉬는 동안은 몇 분째인지 세지 않는다. 다음 장면으로 가면 이어서 센다."""
        장 = 자료['실습'][s.i]['장']
        if 쉼 and 장 in s.시작:
            s.쉼.setdefault(장, time.time())
        elif 장 in s.쉼:
            s.시작[장] += time.time() - s.쉼.pop(장)
        s.빔상태()

    # 창 모양
    def 단추(s, 어디, 글, 할일, 크게=False, **더):
        b = tk.Label(어디, text=글, bg=파랑 if 크게 else 연파랑, fg='white' if 크게 else 파랑, font=('Malgun Gothic', -s.px(16 if 크게 else 14), 'bold'), padx=s.px(10 if 크게 else 7), pady=s.px(7 if 크게 else 4), cursor='hand2')
        b.bind('<Button-1>', lambda e: 할일())
        return b

    def 짓기(s):
        s.title(자료['제목'])
        s.overrideredirect(True)
        s.attributes('-topmost', True)
        s.configure(bg=파랑, padx=2, pady=2)
        머리 = tk.Frame(s, bg=남색)
        머리.pack(fill='x')
        s.닫기 = tk.Label(머리, text='✕', bg=남색, fg='white', font=('Malgun Gothic', -s.px(15)), padx=s.px(12), pady=s.px(7), cursor='hand2')
        s.닫기.pack(side='right')
        s.닫기.bind('<Button-1>', lambda e: s.끝내기())
        s.셈 = tk.Label(머리, bg=남색, fg='#c9d6e8', font=('Malgun Gothic', -s.px(14)))
        s.셈.pack(side='right')
        s.제목 = tk.Label(머리, bg=남색, fg='white', anchor='w', font=('Malgun Gothic', -s.px(16), 'bold'), padx=s.px(12), pady=s.px(8), cursor='fleur')
        s.제목.pack(side='left', fill='x', expand=True)
        s.참고 = tk.Label(s, bg='#fff3d6', fg='#7a4b00', anchor='w', font=('Malgun Gothic', -s.px(14), 'bold'), padx=s.px(14), pady=s.px(4))
        발 = tk.Frame(s, bg=종이, padx=s.px(8), pady=s.px(6))
        발.pack(side='bottom', fill='x')
        s.발 = 발
        큰 = tk.Frame(발, bg=종이)
        큰.pack(fill='x')
        s.단추(큰, 'F8 이전', s.이전, True).pack(side='left')
        s.단추(큰, '다음 F9', s.다음, True).pack(side='left', padx=s.px(6))
        s.복사단추 = s.단추(큰, '', s.복사, True)
        작은 = tk.Frame(발, bg=종이, pady=s.px(5))
        작은.pack(fill='x')
        s.빠름단추 = s.단추(작은, '빠르게', s.빠름바꾸기)
        s.빠름단추.pack(side='left', padx=(0, s.px(5)))
        for 글, 할일 in (('목차', s.목차), ('사진', s.사진바꾸기), ('가이드', s.가이드), ('가−', lambda: s.글자(-1)), ('가+', lambda: s.글자(1))):
            s.단추(작은, 글, 할일).pack(side='left', padx=(0, s.px(5)))
        s.붙임단추 = s.단추(작은, '띄우기', s.붙임바꾸기)
        s.붙임단추.pack(side='left')
        상태 = tk.Frame(발, bg=종이)
        상태.pack(fill='x')
        s.손잡이 = tk.Label(상태, text='◢', bg=종이, fg=흐림, font=('Malgun Gothic', -s.px(14)))
        s.손잡이.pack(side='right')
        s.빔글 = tk.Label(상태, bg=종이, font=('Malgun Gothic', -s.px(13), 'bold'), cursor='hand2')
        s.빔글.pack(side='right', padx=s.px(6))
        s.빔글.bind('<Button-1>', lambda e: s.눌림('빔'))
        s.시계 = tk.Label(상태, bg=종이, fg=흐림, font=('Malgun Gothic', -s.px(13)), cursor='hand2')
        s.시계.pack(side='right')
        s.시계.bind('<Button-1>', lambda e: s.i is not None and s.쉬기(자료['실습'][s.i]['장'] not in s.쉼))
        s.남은글 = tk.Label(상태, bg=종이, fg=흐림, font=('Malgun Gothic', -s.px(13)))
        s.남은글.pack(side='right', padx=s.px(8))
        s.안사진 = tk.Frame(s, bg=종이, padx=s.px(8))      # 붙어 있을 때 사진이 들어가는 칸 — 글이 길면 비켜 준다
        s.글 = tk.Text(s, wrap='word', bg=종이, fg=글색, relief='flat', bd=0, highlightthickness=0, padx=s.px(16), pady=s.px(10), cursor='arrow', state='disabled', takefocus=0, width=1, height=1)
        s.글.pack(fill='both', expand=True)
        s.글.bind('<Button-1>', lambda e: 'break')
        s.글.bind('<B1-Motion>', lambda e: 'break')
        s.폭 = 0
        s.글.bind('<Configure>', s.폭바뀜)
        s.글꼴()
        for 손, 창 in ((s.제목, s), (s.셈, s)):
            s.끌기(손, 창)
        s.손잡이.bind('<Button-1>', lambda e: setattr(s, '잡음', (e.x_root - s.winfo_width(), e.y_root - s.winfo_height())))
        s.손잡이.bind('<B1-Motion>', s.크기끌기)
        s.손잡이.bind('<ButtonRelease-1>', s.크기놓기)
        W, H = (s.px(n) for n in s.기억['크기'])
        x, y = s.기억['자리'] or (s.일터[0] + s.px(10), s.일터[3] - H - s.px(10))
        s.놓기(s, x, y, W, H)

    def 크기끌기(s, e):
        if not s.붙음:
            s.놓기(s, *s.자리(s), max(s.px(380), e.x_root - s.잡음[0]), max(s.px(260), e.y_root - s.잡음[1]))

    def 크기놓기(s, e):
        """붙어 있을 때는 손을 뗀 자리까지 칸을 넓히거나 좁힌다."""
        if s.붙음:
            s.기억['폭'] = round((e.x_root - s.내[0] if s.기억['붙임'] == '왼쪽' else s.내[2] - e.x_root) / s.배)
            s.기억['폭'] = max(400, min(700, s.기억['폭']))
            s.붙이기(s.기억['붙임'])
        s.맞추기()
        s.적어두기()

    def 사진창짓기(s):
        s.사진창 = c = tk.Toplevel(s, bg=파랑, padx=2, pady=2)
        c.withdraw()
        c.overrideredirect(True)
        c.attributes('-topmost', True)
        머리 = tk.Frame(c, bg=남색)
        머리.pack(fill='x')
        x = tk.Label(머리, text='✕', bg=남색, fg='white', font=('Malgun Gothic', -s.px(14)), padx=s.px(10), pady=s.px(4), cursor='hand2')
        x.pack(side='right')
        x.bind('<Button-1>', lambda e: s.사진바꾸기())
        s.사진제목 = t = tk.Label(머리, bg=남색, fg='white', anchor='w', font=('Malgun Gothic', -s.px(13), 'bold'), padx=s.px(12), pady=s.px(5), cursor='fleur')
        t.pack(side='left', fill='x', expand=True)
        s.끌기(t, c)
        s.사진판 = tk.Frame(c, bg='white')
        s.사진판.pack()

    def 끌기(s, 손, 창):
        def 움직임(e):
            if 창 is s and s.붙음:      # 붙은 채로 끌면, 화면 가운데를 넘어갈 때 반대쪽에 붙는다
                쪽 = '왼쪽' if e.x_root < (s.내[0] + s.내[2]) // 2 else '오른쪽'
                if 쪽 != s.기억['붙임']:
                    s.기억['붙던쪽'] = 쪽
                    s.붙이기(쪽)
            else:
                s.놓기(창, e.x_root - s.잡음[0], e.y_root - s.잡음[1])
        손.bind('<Button-1>', lambda e: setattr(s, '잡음', (e.x_root - 창.winfo_x(), e.y_root - 창.winfo_y())))
        손.bind('<B1-Motion>', 움직임)

    def 폭바뀜(s, e):
        if (e.width, e.height) != s.폭:
            s.폭 = (e.width, e.height)
            s.after(60, s.다시칠하기)
            if not s.맞추는중:
                s.after_idle(s.글맞추기)

    def 자리(s, 창):
        return 창.winfo_x(), 창.winfo_y()

    def 놓기(s, 창, x, y, W=None, H=None):
        """창은 내 화면 밖으로 나가지 않는다 — 빔 쪽으로 끌려가면 학생에게 보인다."""
        l, t, r, b = s.일터 if 창 is s or not s.붙음 else s.볼곳()
        w0, h0 = W or 창.winfo_width(), H or 창.winfo_height()
        w0, h0 = min(w0, r - l), min(h0, b - t)
        x, y = max(l, min(x, r - w0)), max(t, min(y, b - h0))
        창.geometry((f'{w0}x{h0}' if W else '') + f'+{x}+{y}')

    def 글꼴(s, 줄임=0):
        n = s.px(s.기억['글자']) - 줄임
        f = 'Malgun Gothic'
        for 이름, 값 in {
                '할일': dict(font=(f, -round(n * .82), 'bold'), foreground=파랑, background=연파랑, lmargin1=s.px(8), lmargin2=s.px(24), spacing1=s.px(3), spacing3=s.px(3)),
                '명령': dict(font=('Consolas', -round(n * .88), 'bold'), foreground=글색, background='white'),
                '긴명령': dict(font=('Consolas', -round(n * .82), 'bold'), foreground=글색, background='white', lmargin1=s.px(24), lmargin2=s.px(24)),
                '말': dict(font=(f, -n), spacing1=round(n * .5), spacing2=round(n * .28), spacing3=round(n * .2)),
                '굵게': dict(font=(f, -n, 'bold'), background=형광),
                '소리': dict(font=(f, -round(n * .62)), foreground=흐림, background=종이),
                '흐린말': dict(foreground=옅음, background=종이),
                '흐린일': dict(foreground=옅음),
                '작게': dict(font=(f, -round(n * .8)), foreground=흐림, spacing1=s.px(6)),
                '누름': dict(font=(f, -round(n * .95), 'bold'), foreground=파랑, spacing1=round(n * .5), spacing3=s.px(2)),
                '풀이': dict(font=(f, -round(n * .88)), foreground=글색, spacing1=s.px(3), spacing2=s.px(4), lmargin1=s.px(2), lmargin2=s.px(2)),
                '줄': dict(font=(f, -round(n * .85)), foreground=글색, spacing1=s.px(5), lmargin1=s.px(4), lmargin2=s.px(28))}.items():
            if 'font' in 값 and 값['font'] not in s.글꼴들:      # 쓰는 데가 없어진 글꼴은 버려져 장면을 넘길 때마다 새로 만든다 — 이름표 하나에 걸어 둔다
                s.글꼴들[값['font']] = tk.Label(s, font=값['font'])
            s.글.tag_configure(이름, **값)
        s.글.configure(font=(f, -n))

    def 글자(s, d):
        s.기억['글자'] = max(13, min(34, s.기억['글자'] + d))
        s.맞추기()

    def 맞추기(s):
        """붙어 있으면 사진을 아래 칸에 넣는다. 글이 다 안 들어가면 사진을 하나씩 뺀다 — 글이 먼저다."""
        s.맞추는중 = True
        try:
            s.칸나누기()
        finally:
            s.맞추는중 = False

    def 칸나누기(s):
        s.안사진.pack_forget()
        그림 = s.안그림() if s.붙음 and s.기억['사진'] and s.i is not None and not s.목차중 else []
        while 그림:
            for x in s.안사진.winfo_children():
                x.destroy()
            for g, 설명 in 그림:
                for x in (tk.Label(s.안사진, image=g, bg=종이, bd=0, cursor='hand2'), tk.Label(s.안사진, text=설명, bg=종이, fg=흐림, wraplength=s.winfo_width() - s.px(24), justify='left', font=('Malgun Gothic', -s.px(12)))):
                    x.pack(anchor='w')
                    x.bind('<Button-1>', lambda e: s.사진바꾸기())
            s.안사진.pack(side='bottom', fill='x', before=s.글)
            if s.글맞추기():
                return
            그림 = 그림[:-1]
            s.안사진.pack_forget()
        s.글맞추기()

    def 글맞추기(s, 끝=None):
        """한 장면이 창에 다 보이게 글자를 조금 줄인다. 그래도 넘치면 F9가 먼저 아래로 내린다. 다 들어가면 참."""
        표 = s.i is not None and not s.목차중 and 자료['실습'][s.i]['장면'][s.j]['막힘']
        끝 = 끝 if 끝 is not None else 0 if s.i is None or s.목차중 else s.px(7 if 표 else 5)
        다 = False
        s.update_idletasks()      # 사진이 들고 난 칸의 높이가 여기서 정해진다. 글자 크기마다 다시 그리지는 않는다 — 한 번 그리는 데 100ms가 넘어 F9가 굼떠진다
        for 줄임 in range(0, 끝 + 1):
            s.글꼴(줄임)
            s.tk.call(s.글._w, 'count', '-update', '-ypixels', '1.0', 'end')      # 줄 높이를 다 잰 뒤에 묻는다 — 안 재고 물으면 어림한 값이 온다
            다 = s.글.yview()[1] >= .999
            if 다:
                break
        else:
            s.글꼴()
        자리들, 줄끝 = s.글.tag_ranges('굵게'), []      # 줄이 바뀌는 빈칸까지 형광이 번지면 줄 끝까지 칠해진다
        for a, b in zip(자리들[::2], 자리들[1::2]):
            for n, c in enumerate(s.글.get(a, b)):
                x = f'{a}+{n}c'
                앞, 뒤 = (s.글.bbox(x), s.글.bbox(x + '+1c')) if c == ' ' else (None, None)
                if 앞 and 뒤 and 뒤[1] - 앞[1] > 앞[3] // 2:
                    줄끝.append(x)
        for x in 줄끝:
            s.글.tag_remove('굵게', x)
        return 다

    def 안그림(s):
        """[(그림, 설명)] — 칸보다 넓으면 줄인다(만들 때의 화면 배율과 다른 PC)."""
        칸, 답 = s.winfo_width() - s.px(20), []
        for 표, 설명 in 자료['실습'][s.i]['장면'][s.j]['사진']:
            g = tk.PhotoImage(master=s, data=b64decode(자료['작은사진'][표]))
            for 위, 아래 in ((1, 1), (9, 10), (4, 5), (3, 4), (2, 3), (1, 2)):
                if g.width() * 위 / 아래 <= 칸:
                    break
            답.append((g if 위 == 아래 else g.zoom(위).subsample(아래), 설명))
        s.작은그림들 = [g for g, _ in 답]
        return 답

    def 나타내기(s):
        if s.감춤:
            return
        s.deiconify()
        숨은창으로(s)
        s.사진보이기()

    # 내용
    def 쓰기(s, 제목, 셈='', 참고=''):
        s.제목.configure(text=제목)
        s.셈.configure(text=셈)
        s.참고.pack_forget()
        if 참고:
            s.참고.configure(text=참고, wraplength=s.winfo_width() - s.px(40), justify='left')
            s.참고.pack(fill='x', before=s.발)
        for t in s.글.tag_names():
            if t.startswith('가기'):
                s.글.tag_delete(t)
        s.글.configure(state='normal')
        s.글.delete('1.0', 'end')

    def 다씀(s):
        s.글.configure(state='disabled')
        s.글.yview_moveto(0)
        s.맞추기()

    def 누를줄(s, 글, 할일, 꼴):
        t = f'가기{s.글.index("end")}'
        s.글.insert('end', 글 + '\n', (꼴, t))
        s.글.tag_bind(t, '<Button-1>', lambda e: 할일())
        s.글.tag_bind(t, '<Enter>', lambda e: s.글.configure(cursor='hand2'))
        s.글.tag_bind(t, '<Leave>', lambda e: s.글.configure(cursor='arrow'))

    def 알림(s, 글, 색=초록):
        s.참고.configure(text=글, fg='white', bg=색, wraplength=s.winfo_width() - s.px(40), justify='left')
        s.참고.pack(fill='x', before=s.발)

    def 처음(s):
        """실습을 고르는 첫 화면. 빔에는 아무것도 내보내지 않는다."""
        if s.i is not None and 자료['실습'][s.i]['장'] is not None:
            s.떠난[자료['실습'][s.i]['장']] = time.time()
        s.i, s.목차중, s.크게 = None, False, False
        s.빔끄기()
        s.사진창.withdraw()
        s.복사단추.pack_forget()
        s.쓰기(자료['제목'])
        다음것 = s.차례()
        for n, 실습 in enumerate(자료['실습']):
            표 = '▶ ' if n == 다음것 else '     '
            s.누를줄(f'{표}{실습["이름"]}', lambda n=n: s.열기(n), '누름')
            s.글.insert('end', '        ' + 실습['안내'] + '\n', '작게')
        s.글.insert('end', '\nF9를 누르면 ▶ 표시가 있는 것부터 시작합니다. 파란 글은 하고, 검은 글은 그대로 읽으면 됩니다.', '작게')
        s.글.insert('end', '\n흐린 글은 시간이 모자라면 건너뛰어도 되는 말입니다. 「빠르게」를 누르면 꼭 할 말만 남고, 한 번 더 누르면 다시 다 나옵니다.', '작게')
        s.글.insert('end', '\n실습을 시작하면 빔에 내 화면이 나갑니다. 이 창은 빔에 나가지 않습니다.', '작게')
        s.글.insert('end', '\n맨 위 남색 줄을 반대쪽으로 끌면 그쪽에 붙고, 「띄우기」를 누르면 떠 있는 창이 됩니다.', '작게')
        s.글.insert('end', '\n실습을 하는 동안 아래쪽에 몇 분째인지 나옵니다. 쉴 때 그 글자를 누르면 멈추고, F9를 누르면 이어서 셉니다.', '작게')
        s.글.insert('end', '\n키를 눌러도 가만히 있으면 Fn 키와 함께 누르세요.', '작게')
        if s.키.못쓰는것:
            s.글.insert('end', f'\n{", ".join(s.키.못쓰는것)} 키는 다른 프로그램이 쓰고 있어서 아래 단추를 누르셔야 합니다.', '작게')
        s.다씀()
        s.빔상태()

    def 차례(s, n=None):
        """다음에 할 실습. n을 주면 적어 둔다. 대본을 새로 만들면 처음부터 다시 센다."""
        끝, 이름 = len(자료['실습']) - 1, f'{자료["제목"]} {자료["판"]}'
        if n is not None:
            s.기억['어디까지'] = {k: v for k, v in s.기억['어디까지'].items() if not k.startswith(자료['제목'])} | {이름: min(n, 끝)}
        return min(s.기억['어디까지'].get(이름, 0), 끝)

    def 열기(s, n, j=0):
        s.i, s.j, s.하던 = n, j, None
        s.차례(n + 1 if n == 0 and 자료['실습'][-1]['장'] else n)      # 맨 앞의 준비는 보다가 닫아도, 다시 켜면 첫 실습부터다
        if 자료['실습'][n]['빔']:
            장 = 자료['실습'][n]['장']
            if j == 0 and time.time() - s.떠난.pop(장, time.time()) > 180:      # 수업 전에 열어 보고 나온 것이다 — 처음부터 다시 센다
                s.시작.pop(장, None)
                s.쉼.pop(장, None)
            s.시작.setdefault(장, time.time())
            s.빔켜기()
        else:
            s.빔끄기()
        s.장면(j)

    def 할줄(s, 앞글, 명령, 흐림):
        """내가 할 일 한 줄 — 읽을 말과 색으로 갈린다."""
        흐린 = ('흐린일',) if 흐림 else ()
        s.글.insert('end', '▸ ' + 앞글 + ('\n' if len(명령) > 20 else ''), ('할일', *흐린))
        s.글.insert('end', 명령, ('할일', '긴명령' if len(명령) > 20 else '명령', *흐린))
        s.글.insert('end', '\n', '할일')

    def 빼나(s, 장):
        """이 장면에서 흐린 말을 빼고 보일까. 통째로 건너뛰어도 되는 장면을 일부러 열었으면 다 보인다."""
        return s.빠름 and not 장['빼도됨']

    def 빠름바꾸기(s):
        """시간이 모자랄 때 누른다 — 꼭 할 말만 남는다. 한 번 더 누르면 다시 다 나온다."""
        s.빠름 = not s.빠름
        s.빠름단추.configure(bg=갈색 if s.빠름 else 연파랑, fg='white' if s.빠름 else 파랑)
        if s.i is not None and not s.목차중:
            s.장면(s.j)
        s.빔상태()

    def 갈장면(s, d):
        """F9 · F8이 갈 장면. 「빠르게」면 건너뛰어도 되는 것을 지나친다. 바꿔 본 숫자를 되돌리는 일이 끝에 있는 단계는, 하던 중이면 끝까지 간다."""
        장면들, 지금 = 자료['실습'][s.i]['장면'], 자료['실습'][s.i]['장면'][s.j]
        j = s.j + d
        while s.빠름 and 0 < j < len(장면들) - 1 and (장면들[j]['빼도됨'] or 장면들[j]['건너뜀'] and not (장면들[j]['묶음'] and 장면들[j]['묶음'] == 지금['묶음'])):
            j += d
        return j

    def 장면(s, j):
        실습 = 자료['실습'][s.i]
        s.j, s.목차중, s.크게 = j, False, False
        장 = 실습['장면'][j]
        s.복사차례 = 0
        s.참고.configure(fg='#7a4b00', bg='#fff3d6')
        if s.문 and 장['보일곳']:
            s.문.곳 = 장['보일곳']
        s.쓰기(장['제목'], f'{j + 1} / {len(실습["장면"])}', 장['참고'])
        if 장['막힘'] and s.하던 is not None:
            s.누를줄('◀ F8 하던 장면으로 돌아가기', s.이전, '줄')
        빼 = s.빼나(장)
        for 앞글, 명령, 누르면, 흐림 in 장['할일']:
            if not (흐림 and 빼):
                s.누를줄('▶ ' + 앞글, getattr(s, 누르면), '누름') if 누르면 else s.할줄(앞글, 명령, 흐림)
        if 장['갈곳'] is not None and not 장['정리로'] and not s.빠름:
            s.누를줄('▶ 추가 단계부터 하기', lambda: s.장면(장['갈곳']), '누름')
        for 문단 in 장['말']:
            if isinstance(문단, list):
                if not (문단[3] and 빼):
                    s.할줄(*문단[1:])
                continue
            토막 = re.split(r'\{\{(.+?)\}\}', 문단)      # 홀수째가 건너뛰어도 되는 말이다
            if 빼:
                토막 = [' '.join(t.strip() for t in 토막[::2] if t.strip())]
                if not 토막[0]:
                    continue
            for 흐림, 글 in ((n % 2, t) for n, t in enumerate(토막)):
                for n, 조각 in enumerate(글.split('**')):
                    for m, t in enumerate(re.split('⟦(.+?)⟧', 조각)):      # ⟦…⟧는 영어 이름을 읽는 소리
                        s.글.insert('end', t, ('말', *(['소리'] if m % 2 else ['굵게'] if n % 2 else []), *(['흐린말'] if 흐림 else [])))
            s.글.insert('end', '\n', '말')
        for 무엇, 어떻게 in 장['막힘']:
            s.글.insert('end', 무엇 + '\n', '누름')
            s.글.insert('end', 어떻게 + '\n', '풀이')
        if 장['끝']:
            s.글.insert('end', f'\nF9를 누르면 빔에서 내 화면이 빠집니다. {실습["끝말"]}\n', '작게')
        if 장['이어서']:
            s.글.insert('end', f'\nF9를 누르면 바로 {자료["실습"][s.i + 1]["이름"]}로 이어집니다. ' + ('빔은 켜져 있습니다.' if 실습['빔'] else '옆 모니터가 빔처럼 바뀝니다.') + '\n', '작게')
        if 장['정리로']:
            s.글.insert('end', '\nF9를 누르면 정리 장으로 돌아갑니다.\n', '작게')
        s.다씀()
        s.복사글()
        s.사진보이기()
        s.쉬기(장['쉼'])
        s.적어두기()

    def 목차(s):
        if s.i is None:
            return
        if s.목차중:
            return s.장면(s.j)
        실습 = 자료['실습'][s.i]
        if not 실습['장면'][s.j]['막힘']:
            s.하던 = s.j
        s.목차중 = True
        s.복사단추.pack_forget()
        s.쓰기(실습['이름'])
        s.누를줄('◀ 처음 화면으로', s.처음, '누름')
        앞 = None
        for j, 장 in enumerate(실습['장면']):
            if 장['제목'] != 앞:
                s.누를줄(장['제목'] + ('   (추가)' if 장['추가'] else f'   ({장["참고"].split(" 꼭")[0]} 꼭)' if '했으면 꼭' in 장['참고'] else '   (건너뛰어도 됨)' if 장['건너뜀'] else ''), lambda j=j: s.장면(j), '줄')
            앞 = 장['제목']
        s.다씀()

    def 다음(s):
        if s.i is None:
            return None if s.복제중 else s.열기(s.차례())
        if s.목차중:
            return s.장면(s.j)
        if s.글.yview()[1] < .999:      # 아직 안 보인 글이 있으면 먼저 내린다
            return s.글.yview_scroll(1, 'pages')
        장면들 = 자료['실습'][s.i]['장면']
        if 장면들[s.j]['정리로']:
            return s.장면(장면들[s.j]['갈곳'])
        if 장면들[s.j]['이어서']:
            return s.열기(s.i + 1)
        if 장면들[s.j]['막힘'] and s.하던 is not None and s.j + 1 >= len(장면들):
            return s.장면(s.하던)
        if 장면들[s.j]['끝'] or s.j + 1 >= len(장면들):
            s.차례(s.i + 1 if s.i + 1 < len(자료['실습']) else 0 if 자료['실습'][-1]['장'] else 1)      # 다 보았으면 맨 앞으로. 준비가 맨 뒤에 있으면 다음은 수업 날의 첫 실습이다
            return s.처음()
        s.장면(s.갈장면(1))

    def 이전(s):
        if s.i is None:
            return
        if s.목차중:
            return s.장면(s.j)
        if s.글.yview()[0] > .001:
            return s.글.yview_scroll(-1, 'pages')
        if 자료['실습'][s.i]['장면'][s.j]['막힘'] and s.하던 is not None:
            return s.장면(s.하던)
        if s.j == 0:
            앞 = next((j for j, x in enumerate(자료['실습'][s.i - 1]['장면']) if x['이어서']), None) if s.i else None      # 앞 실습에서 이어받았으면 그 끝으로
            return s.처음() if 앞 is None else s.열기(s.i - 1, 앞)
        s.장면(s.갈장면(-1))

    # 복사 · 사진 · 가이드
    def 복사할것(s):
        if s.i is None or s.목차중:
            return []
        장 = 자료['실습'][s.i]['장면'][s.j]
        return [(이름, 글) for 이름, 글, 흐림 in 장['복사'] if not (흐림 and s.빼나(장))]

    def 복사글(s):
        것 = s.복사할것()
        if not 것:
            return s.복사단추.pack_forget()
        이름 = 것[s.복사차례 % len(것)][0]
        s.복사단추.configure(text='F6 복사: ' + (이름 if len(이름) < 21 else 이름[:19] + '…'), bg=갈색)
        s.복사단추.pack(side='right')

    def 복사(s):
        것 = s.복사할것()
        if not 것:
            return
        이름, 글 = 것[s.복사차례 % len(것)]
        if isinstance(글, list):      # 이 창 옆의 파일에서 읽어 온다 — 학생에게 줄 키처럼 대본에 적어 둘 수 없는 글
            파일 = 여기.joinpath(*글)
            if not 파일.is_file():
                return s.알림(f'{파일.name}이 없습니다. 이 창이 있는 폴더에서 찾아보세요.', 빨강)
            글 = 파일.read_text(encoding='utf-8-sig').strip()
        if not 클립보드에(겉창(s), 글):
            s.복사단추.configure(text='한 번 더 누르세요', bg=빨강)
            return
        s.복사차례 += 1
        s.복사단추.configure(text='복사됨 → Ctrl+V', bg=초록)
        s.after(1500, lambda j=(s.i, s.j): j == (s.i, s.j) and not s.목차중 and s.복사글())

    # 「▶」 줄
    def 비켜두기(s, 오늘):
        """전에 풀어 둔 실습 폴더는 이름을 바꿔 비켜 둔다 — 그 자리에 새로 풀면 전에 한 것과 섞인다. 오늘 푼 것은 수업에서 쓰는 것이라 두고, 쓰는 중이라 못 바꾼 것을 돌려준다."""
        못바꿈 = []
        for 랩 in 여기.glob('수업용/*/'):
            옛 = 받는곳() / 랩.name
            날 = time.strftime('%Y-%m-%d', time.localtime(옛.stat().st_birthtime)) if 옛.is_dir() else 오늘
            try:
                if 날 < 오늘:
                    옛.rename(옛.with_name(f'{랩.name} (지난 것 {날})'))
            except OSError:
                못바꿈.append(랩.name)
        return 못바꿈

    def 켜기(s):
        """수업에 쓸 것을 한꺼번에 켠다. VS Code는 빈 창으로 연다 — 그냥 켜면 전에 열던 폴더와 파일이 그대로 나온다."""
        묵은것 = s.비켜두기(time.strftime('%Y-%m-%d'))
        if 묵은것:
            return s.알림(f'다운로드 폴더에 전에 쓰던 실습 폴더({" · ".join(묵은것)})가 열려 있습니다. VS Code를 모두 닫고 이 줄을 한 번 더 누르세요.', 빨강)
        못켬 = []
        for 이름, 자리들, 붙일 in (('Docker Desktop', ['%ProgramFiles%/Docker/Docker/Docker Desktop.exe'], ''), ('VS Code', ['%LOCALAPPDATA%/Programs/Microsoft VS Code/Code.exe', '%ProgramFiles%/Microsoft VS Code/Code.exe'], '--new-window'),
                                ('교재', sorted(x for x in 여기.glob('*교재.pptx') if x.name[0] != '~'), '')):
            자리 = next((p for p in (Path(os.path.expandvars(x)) for x in 자리들) if p.is_file()), None)
            try:
                os.startfile(자리, arguments=붙일) if 자리 else 못켬.append(이름)
            except OSError:
                못켬.append(이름)
        포털 = Path(자료.get('포털') or '없음') / 'setup/시작.bat'
        if 포털.is_file():      # 켜지는 몇 분 동안 까만 창이 화면을 가리지 않게 작업 표시줄에만 둔다
            os.startfile(포털, show_cmd=7)
        s.알림(f'{" · ".join(못켬)} — 켜지 못했습니다. 바탕화면에서 두 번 눌러 켜 주세요.' if 못켬 else '교재 · VS Code · Docker Desktop을 켰습니다. 다 뜰 때까지 1분쯤 걸려요.' + (' 포털은 까만 창에서 4분쯤 켜집니다.' if 포털.is_file() else ''), 빨강 if 못켬 else 초록)

    def 포털열기(s):
        """포털의 결함 시뮬레이션 화면을 연다. 꺼져 있으면 열지 않는다 — 빔에 오류 화면이 나가지 않게, 대본의 사진으로 하라고 알린다."""
        try:
            socket.create_connection(('127.0.0.1', 8088), 1.5).close()
        except OSError:
            return s.알림('포털이 켜져 있지 않습니다. 사진을 보면서 적힌 말을 그대로 읽으세요.', 빨강)
        webbrowser.open('http://localhost:8088/#/scenario')

    def 완성본열기(s):
        """이 창 옆 `완성본/`에 담아 둔 것을 켠다. 켜는 검은 창은 작업 표시줄에만 둔다. 한 번 더 누르면 처음 모습으로 하나 더 열린다."""
        파일 = next(여기.glob('완성본/*/열기.bat'), None)
        if 파일 is None:
            return s.알림('이 창이 있는 폴더에 「완성본」이 없습니다. 폴더를 통째로 옮겼는지 보세요.', 빨강)
        os.startfile(파일, show_cmd=7)
        s.알림('켰습니다. 10초쯤 뒤에 브라우저에 나타납니다. 멈춘 것처럼 보여도 기다리세요.')

    def 키넣기(s):
        """내가 방금 받아서 푼 실습 폴더마다 키를 넣는다. ‘수업용’의 같은 이름 폴더에 미리 넣어 둔 .env를 그대로 옮기니 키가 화면에 나오지 않는다."""
        원본들, 넣음 = list(여기.glob('수업용/*/.env')), []
        if not 원본들:
            return s.알림('‘수업용’ 폴더에 키가 없습니다. F7로 빔을 끄고, 학생들처럼 .env를 만들어 주세요.', 빨강)
        for 원본 in 원본들:
            이름 = 원본.parent.name
            for 폴더 in (p for 뿌리 in (받는곳(), 여기.parent) for 꼴 in (이름, f'*/{이름}') for p in 뿌리.glob(꼴)):
                if (폴더 / 'run.py').is_file():
                    shutil.copyfile(원본, 폴더 / '.env')
                    넣음.append(폴더)
        s.알림(f'키를 넣었습니다: {" · ".join(str(p) for p in 넣음)}' if 넣음 else '받아서 푼 폴더를 찾지 못했습니다. VS Code로 ‘수업용’의 폴더를 열어 쓰세요. 거기에는 키가 들어 있습니다.', 초록 if 넣음 else 갈색)

    def 가이드(s):
        if s.i is not None:
            실습, 장 = 자료['실습'][s.i], 자료['실습'][s.i]['장면'][s.j]
            if 실습['가이드파일']:
                if s.문 is None:
                    s.문 = http.server.ThreadingHTTPServer(('127.0.0.1', 0), 가이드문)
                    s.문.파일, s.문.곳 = 여기 / 실습['가이드파일'], 장['보일곳'] or ['body', 0]
                    threading.Thread(target=s.문.serve_forever, daemon=True).start()
                webbrowser.open(f'http://127.0.0.1:{s.문.server_port}/{quote(실습["가이드파일"])}{장["앵커"]}')
            elif 장['주소'] or 실습['주소']:
                webbrowser.open(장['주소'] or 실습['주소'] + 장['앵커'])

    def 사진바꾸기(s):
        """떠 있을 때는 사진을 켜고 끈다. 붙어 있을 때는 큰 사진을 띄웠다 닫는다."""
        if s.붙음:
            s.크게 = not s.크게
        else:
            s.기억['사진'] = not s.기억['사진']
        s.사진보이기()
        s.적어두기()

    def 사진보이기(s):
        사진들 = 자료['실습'][s.i]['장면'][s.j]['사진'] if s.i is not None else []
        if s.감춤 or not 사진들 or not (s.크게 if s.붙음 else s.기억['사진']):
            return s.사진창.withdraw()
        for x in s.사진판.winfo_children():
            x.destroy()
        s.그림들 = [tk.PhotoImage(master=s, data=b64decode(자료['사진'][x])) for x, _ in 사진들]
        s.사진제목.configure(text=사진들[0][1], wraplength=max(s.px(200), s.그림들[0].width() - s.px(70)), justify='left')
        for g, (_, 설명) in zip(s.그림들, 사진들):
            if g is not s.그림들[0]:
                tk.Label(s.사진판, text=설명, bg='white', fg=흐림, anchor='w', font=('Malgun Gothic', -s.px(13), 'bold')).pack(fill='x', padx=s.px(10), pady=(s.px(4), s.px(2)))
            tk.Label(s.사진판, image=g, bg='white', bd=0).pack()
        s.사진창.update_idletasks()
        W, H = s.사진창.winfo_reqwidth(), s.사진창.winfo_reqheight()
        x, y = (s.기억['사진자리'] if not s.붙음 else None) or (s.볼곳()[2] - W - s.px(10), s.일터[1] + s.px(50))      # Codex 대화의 위쪽 — 지난 글이라 덜 본다
        s.놓기(s.사진창, x, y, W, H)
        if not s.사진창.winfo_viewable():      # 이미 떠 있으면 다시 띄우지 않는다 — 띄울 때마다 커서가 온다
            s.사진창.deiconify()
        숨은창으로(s.사진창)
        if s.빔.켜짐:
            s.빔.빼기([겉창(s), 겉창(s.사진창)])

    # 도는 것
    def 눌림(s, 이름):
        if 이름 == '숨김':
            s.감춤 = not s.감춤
            if s.감춤:
                s.withdraw()
                s.사진창.withdraw()
            else:
                s.나타내기()
        elif 이름 == '빔':
            s.빔끄기() if s.원함 else s.빔켜기()
        else:
            {'다음': s.다음, '이전': s.이전, '복사': s.복사}[이름]()

    def 커서돌려주기(s):
        """단추를 마우스로 누르면 커서가 이 창으로 온다 — 손을 떼면 쓰던 창(VS Code)에 바로 돌려준다."""
        앞 = u.GetForegroundWindow()
        if 앞 not in [겉창(s), 겉창(s.사진창)] + ([겉창(s.빔.판)] if s.빔.켜짐 else []):
            s.쓰던창 = 앞
        elif s.쓰던창 and u.GetAsyncKeyState(1) >= 0:
            u.SetForegroundWindow(s.쓰던창)

    def 돌기(s):
        try:
            s.한바퀴()
        finally:      # 비추는 데 한 화면(16ms)이 넘게 걸리면 쉴 틈이 없어 이 창의 글이 그려지지 않는다 — 돌 때마다 밀린 그리기를 먼저 하고, 다음은 다 돈 뒤에 건다
            s.update_idletasks()
            s.after(12, s.돌기)

    def 한바퀴(s):
        s.커서돌려주기()
        while not s.키.줄.empty():
            s.눌림(s.키.줄.get())
        if 복제인가() != s.복제중:
            if s.복제중:
                s.복제중 = False
                s.처음()
            else:
                s.복제막기()
        if s.빔.켜짐:
            s.빔.비추기()
            u.ClipCursor(ctypes.byref(w.RECT(*s.내)))      # 마우스가 빔 쪽으로 넘어가면 강사 눈에는 사라진 것처럼 보인다. 다른 창이 앞에 올 때마다 풀려서 돌 때마다 건다
        s.바퀴 += 1
        if s.바퀴 % 30 == 0:
            s.살피기()

    def 적어두기(s):
        if not s.붙음 and s.winfo_viewable():
            s.기억['크기'], s.기억['자리'] = [round(s.winfo_width() / s.배), round(s.winfo_height() / s.배)], list(s.자리(s))
        if not s.붙음 and s.사진창.winfo_viewable():
            s.기억['사진자리'] = list(s.자리(s.사진창))
        기억자리.write_text(json.dumps(s.기억, ensure_ascii=False), encoding='utf-8')

    def 끝내기(s):
        s.적어두기()
        s.빔.끄기()
        s.붙는일.떼기()
        돋.MagUninitialize()
        if s.되돌릴:
            화면바꾸기(s.되돌릴)
        s.destroy()

    def report_callback_exception(s, *오류):
        """창이 조용히 멈추지 않게, 빔부터 끄고 무엇이 잘못됐는지 보인다."""
        s.원함 = False
        s.빔.끄기()
        글 = ''.join(traceback.format_exception(*오류))[-1500:]
        if 글 != s.탈:      # 같은 문제로 알림이 쌓이지 않게
            s.탈 = 글
            messagebox.showerror('대본 창에 문제가 생겼습니다', 글)


def 준비():
    u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    k.GetCurrentProcess.restype, k.SetPriorityClass.argtypes = w.HANDLE, [w.HANDLE, w.DWORD]
    k.SetPriorityClass(k.GetCurrentProcess(), 0x8000)      # Docker나 Codex가 바쁠 때도 F9가 바로 먹게 한 단계 먼저 일한다


if __name__ == '__main__':
    try:
        준비()
        끝 = time.time() + 6
        while True:
            하나 = k.CreateMutexW(None, False, '현장실습대본창')
            if k.GetLastError() != 183:
                break
            k.CloseHandle(w.HANDLE(하나))
            if time.time() > 끝:
                messagebox.showinfo('이미 켜져 있습니다', '전에 켠 대본 창이 닫히지 않습니다. 그 창의 ✕를 누르고 다시 켜 주세요. 안 보이면 PC를 껐다 켜 주세요.')
                sys.exit(0)
            앞창닫기()
            time.sleep(.3)
        대본창().mainloop()
    except Exception:      # 파이썬 창 없이 돌아가므로, 켜지지 못한 까닭을 창으로 보인다
        messagebox.showerror('대본 창을 켜지 못했습니다', traceback.format_exc()[-1500:])
        sys.exit(1)
