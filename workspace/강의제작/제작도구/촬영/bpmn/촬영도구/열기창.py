"""브라우저가 띄우는 것과 같은 Windows 「열기」 창을 찍는다(1150×640 그림). 쓰는 법: 열기창('휴학신청.bpmn', 파일, '2026-12-26 10:14')
화면 밖에 둔 빈 창을 주인으로 삼아 띄우고, 뜨자마자 밖으로 밀어 찍은 뒤 닫는다. 화면에는 안 보여도 4초쯤 맨 앞 창이 되어 그동안 친 글자를 가져가므로(2026-12-26에 쟀다),
사용자가 손을 뗀 지 1분이 넘었을 때만 찍는다. 주소 칸의 임시 폴더 경로와 왼쪽의 개인 계정 이름은 그림에서 걷는다."""
import datetime, os, shutil, tempfile, threading, time
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import win32con, win32gui
from 창찍기 import 창, 창들, 밖, 손뗀초


def 열기창(이름, 파일, 때, 폭=1150, 높이=640):
    if 손뗀초() < 60: raise SystemExit('열기 창은 맨 앞으로 나와 입력을 가져간다 — 사용자가 PC에서 손을 뗀 뒤(1분)에 다시 부른다')
    d = Path(tempfile.mkdtemp(prefix='hyd열기_')) / '다운로드'; d.mkdir(); f = d / 이름; shutil.copy(파일, f); t = datetime.datetime.strptime(때, '%Y-%m-%d %H:%M').timestamp(); os.utime(f, (t, t))
    wc = win32gui.WNDCLASS(); wc.lpszClassName = 'hydOwner'; wc.lpfnWndProc = lambda h, m, w, l: win32gui.DefWindowProc(h, m, w, l); win32gui.RegisterClass(wc)
    주인 = win32gui.CreateWindow('hydOwner', '', win32con.WS_OVERLAPPEDWINDOW, 밖, 0, 1200, 800, 0, 0, 0, None); 찍힘 = []
    def 찍기():
        h = None
        for _ in range(400):
            time.sleep(.01); L = 창들({os.getpid()}, '#32770')
            if L: h = L[0]; break
        if not h: os._exit(1)      # 창이 안 떴는데 기다리면 끝나지 않는다
        win32gui.SetWindowPos(h, 0, 밖, 0, 폭, 높이, win32con.SWP_NOACTIVATE | win32con.SWP_NOZORDER); w = 창(h, 폭, 높이); time.sleep(2.5); 찍힘.append(w.찍기()); win32gui.PostMessage(h, win32con.WM_CLOSE, 0, 0)
    threading.Thread(target=찍기, daemon=True).start()
    try: win32gui.GetOpenFileNameW(hwndOwner=주인, InitialDir=str(d), Filter='모든 파일 (*.*)\0*.*\0', Title='열기', Flags=win32con.OFN_EXPLORER | win32con.OFN_NOCHANGEDIR | 0x02000000)
    except win32gui.error: pass      # 닫은 것이다
    time.sleep(.5); win32gui.DestroyWindow(주인); shutil.rmtree(d.parent, ignore_errors=True)
    im = 찍힘[0].convert('RGB'); g = ImageDraw.Draw(im); g.rectangle([210, 52, 790, 88], fill=(255, 255, 255)); g.text((228, 58), '내 PC   ›   다운로드', fill=(32, 32, 32), font=ImageFont.truetype('C:/Windows/Fonts/malgun.ttf', 18)); g.rectangle([3, 230, 175, 270], fill=(255, 255, 255)); return im
