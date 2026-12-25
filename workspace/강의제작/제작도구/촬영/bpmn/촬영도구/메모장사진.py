"""메모장 창 사진. 진짜 메모장을 화면 밖에 띄워 글을 넣고 찍는다(09_06 · 10_04 첫 절의 다섯 줄).
이 PC의 새 메모장은 전에 열어 둔 탭까지 함께 열어 사용자의 글이 찍힐 수 있다. 그래서 윈도우에 함께 든 옛 메모장(System32의 notepad.exe)을 임시 폴더에 베껴 그 사본을 띄운다 — 사용자의 메모장과 그 글은 건드리지 않는다. 다 찍으면 임시 폴더째 지운다.

    from 메모장사진 import 메모장
    with 메모장(폭=960, 높이=900, 크기=5) as m:      # 크기 = 글자를 키우는 번(한 번에 10%씩)
        빈 = m.찍기(''); 다섯 = m.찍기(글)            # 커서는 글 끝에 둔다(커서='…'를 주면 그 글 바로 뒤)
        x, y, w, h = m.자리(글, '운전원:')           # 바로 앞에 찍은 글에서, 그 글로 시작하는 한 줄이 창 그림에서 차지하는 자리
        x, y, w, h = m.자리(글, '3.', 묶음=True)     # 그 줄부터 빈 줄 앞까지
"""
import contextlib, ctypes, ctypes.wintypes, os, shutil, subprocess, tempfile, time
from pathlib import Path
import win32con, win32gui
from 창찍기 import 창, 창들
윈 = Path(os.environ['WINDIR']) / 'System32'; 보내 = ctypes.windll.user32.SendMessageW; 보내.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p]; 보내.restype = ctypes.c_ssize_t
EM_SETSEL, EM_LINEINDEX, EM_POSFROMCHAR = 0xB1, 0xBB, 0xD6


def 차림(메뉴):      # 메뉴의 (글, 번호)를 모두
    L = []
    for i in range(win32gui.GetMenuItemCount(메뉴)):
        밑 = win32gui.GetSubMenu(메뉴, i); b = ctypes.create_unicode_buffer(200); ctypes.windll.user32.GetMenuStringW(ctypes.c_void_p(메뉴), i, b, 200, 0x400); L += 차림(밑) if 밑 else [(b.value, win32gui.GetMenuItemID(메뉴, i))]
    return L


class 메모창(창):
    def 준비(s, 크기):
        s.글칸 = win32gui.FindWindowEx(s.h, 0, 'Edit', None); 키움 = [n for t, n in 차림(win32gui.GetMenu(s.h)) if t.startswith('확대')][0]
        for _ in range(크기): win32gui.PostMessage(s.h, win32con.WM_COMMAND, 키움, 0); time.sleep(.12)
        알림 = win32gui.FindWindowEx(s.h, 0, 'BannerClass', None)      # 「새 버전의 메모장도 …」 노란 줄은 학생 화면에 없다 — 감추고 글 칸을 그 자리까지 올린다
        if 알림:
            a, r = win32gui.GetWindowRect(알림), win32gui.GetWindowRect(s.글칸); win32gui.ShowWindow(알림, win32con.SW_HIDE); x, y = win32gui.ScreenToClient(s.h, (r[0], a[1])); win32gui.SetWindowPos(s.글칸, 0, x, y, r[2] - r[0], r[3] - a[1], win32con.SWP_NOZORDER | win32con.SWP_NOACTIVATE)
        time.sleep(.4)

    def 찍기(s, 글, 커서=None):
        t = ctypes.create_unicode_buffer(글.replace('\n', '\r\n')); 보내(s.글칸, win32con.WM_SETTEXT, None, ctypes.addressof(t)); n = t.value.index(커서) + len(커서) if 커서 else len(t.value); 보내(s.글칸, EM_SETSEL, n, n); time.sleep(.5); return super().찍기()

    def _점(s, i): q = 보내(s.글칸, EM_POSFROMCHAR, i, None); return ctypes.c_short(q & 0xFFFF).value, ctypes.c_short(q >> 16 & 0xFFFF).value

    def 자리(s, 글, 앞, 묶음=False):
        온 = 글.replace('\n', '\r\n')
        if 온.count(앞) != 1: raise SystemExit(f'메모에 「{앞}」이 {온.count(앞)}번')
        a = 온.index(앞); 끝 = 온.find('\r\n\r\n' if 묶음 else '\r\n', a); 끝 = len(온) if 끝 < 0 else 끝; 줄높 = s._점(보내(s.글칸, EM_LINEINDEX, 1, None))[1] - s._점(0)[1]
        L = [s._점(i) for i in range(a, 끝) if 온[i] not in '\r\n ']; x0, y0 = win32gui.ClientToScreen(s.글칸, (0, 0)); r = ctypes.wintypes.RECT(); ctypes.windll.dwmapi.DwmGetWindowAttribute(s.h, 9, ctypes.byref(r), ctypes.sizeof(r))
        x, y = min(p[0] for p in L), min(p[1] for p in L); return x0 - r.left + x, y0 - r.top + y, max(p[0] for p in L) - x + round(줄높 * .8), max(p[1] for p in L) - y + 줄높


@contextlib.contextmanager
def 메모장(폭=960, 높이=900, 크기=5):
    d = Path(tempfile.mkdtemp(prefix='hyd메모_')); shutil.copy(윈 / 'notepad.exe', d); (d / 'ko-KR').mkdir(); shutil.copy(윈 / 'ko-KR/notepad.exe.mui', d / 'ko-KR')
    뒤로 = subprocess.STARTUPINFO(dwFlags=subprocess.STARTF_USESHOWWINDOW, wShowWindow=win32con.SW_SHOWNOACTIVATE)      # 앞으로 나와 사용자가 치던 글자를 가져가지 않게
    p = subprocess.Popen([str(d / 'notepad.exe')], startupinfo=뒤로); h = None
    try:
        for _ in range(60):
            time.sleep(.2); L = 창들({p.pid}, 'Notepad')
            if L: h = L[0]; break
        if not h: raise SystemExit('메모장 창이 뜨지 않았다')
        m = 메모창(h, 폭, 높이); m.준비(크기); yield m
    finally:
        subprocess.run(['taskkill', '/PID', str(p.pid), '/F'], capture_output=True); time.sleep(.5); shutil.rmtree(d, ignore_errors=True)
