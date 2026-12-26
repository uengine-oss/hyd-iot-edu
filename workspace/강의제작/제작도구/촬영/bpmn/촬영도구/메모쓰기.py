"""메모장에 글이 늘어 가는 걸음마다 진짜 메모장 창을 찍고, 글자마다의 자리를 적는다. 재생은 메모창.mjs가 한다(포털 위에 띄우고, 써지는 모습은 적어 둔 글자 자리를 따라 사진을 드러낸다 — 글자마다 한 장씩 찍지 않는다).

    from 메모쓰기 import 메모찍기
    메모찍기(둘, {'답안지': [('메모', '넓게', '제목 없음', [('+', '메모1', None, '첫 줄'), ('+', '메모2', '메모1', '\\n둘째 줄')]), …]}, 값)
      둘 = 사진 폴더(메모_<문서>_<걸음>_<판형>.png와 메모.json이 생긴다)
      걸음 = (이름, 판형들, 창 제목, [바꾸는 일 …]). 바꾸는 일은 ('+', 조각, 앞 조각 | None(맨 앞) | '끝', 글)로 끼우거나 ('=', 조각, 새 글)로 바꾼다. 글 속의 {이름}은 값에서 채운다
      판형 = 넓게(1496px · 큰 글씨) · 아래(1262px) · 반(958px) · 좁게(748px) — 여럿이면 띄어 쓴다. 창은 글이 다 들어가는 높이로 찍고, 화면에는 메모창.mjs가 그 자리만큼만 보인다
줄이 창보다 길면 메모장의 「자동 줄 바꿈」을 켜 두어 꺾인다."""
import ctypes, json, time
from pathlib import Path
import win32con, win32gui
from 창찍기 import 창, 저장
from 메모장사진 import 메모장, 보내, 차림, EM_SETSEL
판형들 = {'넓게': (1496, 1010, 3), '아래': (1262, 1010, 1), '반': (958, 1060, 1), '좁게': (748, 1060, 0)}      # 폭 · 높이 · 글자를 키우는 번


def 고르기(m, 이름):      # 메뉴의 그 줄을 누른다
    n = [n for t, n in 차림(win32gui.GetMenu(m.h)) if t.startswith(이름)]
    if len(n) != 1: raise SystemExit(f'메모장 메뉴에 「{이름}」이 {len(n)}개')
    win32gui.PostMessage(m.h, win32con.WM_COMMAND, n[0], 0); time.sleep(.5)


def 안그려진(im, 글, 점):
    """글자 자리 가운데 먹이 없는 곳의 수. PC가 바쁘면 메모장이 글을 위에서부터 그리는 도중에 찍혀 아래쪽이 빈다(2026-12-26, 65장 가운데 있었다)."""
    높 = sorted({p[1] for p in 점 if p}); h = min((b - a for a, b in zip(높, 높[1:])), default=28); 회 = im.convert('L')
    return sum(회.crop((int(p[0]), int(p[1]) + 2, int(p[0] + h * .8), int(p[1] + h - 2))).getextrema()[0] > 170 for c, p in zip(글, 점) if p and not c.isspace())


def 찍기(m, 글, 커서):
    """글을 넣고 커서를 그 자리에 둔 창 그림과, 글자마다의 창 안 자리 [x, y](줄바꿈은 None)."""
    온 = 글.replace('\n', '\r\n'); t = ctypes.create_unicode_buffer(온); 보내(m.글칸, win32con.WM_SETTEXT, None, ctypes.addressof(t)); n = len(글[:커서].replace('\n', '\r\n')); 보내(m.글칸, EM_SETSEL, n, n); time.sleep(.22)
    x0, y0 = win32gui.ClientToScreen(m.글칸, (0, 0)); r = ctypes.wintypes.RECT(); ctypes.windll.dwmapi.DwmGetWindowAttribute(m.h, 9, ctypes.byref(r), ctypes.sizeof(r)); 점, i = [], 0
    for c in 글:
        if c == '\n': 점.append(None); i += 2; continue
        x, y = m._점(i); 점.append([x0 - r.left + x, y0 - r.top + y]); i += 1
    앞 = None
    for _ in range(20):      # 다 그려졌고 앞 그림과 같을 때까지
        im = 창.찍기(m)
        if 앞 is not None and im.tobytes() == 앞 and not 안그려진(im, 글, 점): return im, 점, [x0 - r.left, y0 - r.top]
        앞 = im.tobytes(); time.sleep(.15)
    raise SystemExit(f'메모장이 다 그려지지 않는다: 빈 글자 {안그려진(im, 글, 점)}개 — {글[-30:]!r}')


def 글판(걸음들, 값):
    """걸음마다의 조각 목록 → [(걸음, 판형들, 제목, [(조각, 글) …], 새로 쓴 조각들)]"""
    L, 나온 = [], []
    for 이름, 판형, 제목, 일들 in 걸음들:
        새 = []
        for 일 in 일들:
            if 일[0] == '+':
                _, 조각, 앞, 글 = 일; k = 0 if 앞 is None else len(L) if 앞 == '끝' else next((i for i, z in enumerate(L) if z[0] == 앞), -1) + 1
                if 앞 not in (None, '끝') and not k or any(z[0] == 조각 for z in L): raise SystemExit(f'{이름}: 조각 「{조각}」을 「{앞}」 뒤에 넣을 수 없다')
                L.insert(k, [조각, 글.format(**값)])
            else:
                _, 조각, 글 = 일; z = next((z for z in L if z[0] == 조각), None)
                if not z: raise SystemExit(f'{이름}: 바꿀 조각 「{조각}」이 없다')
                z[1] = 글.format(**값)
            새.append(조각)
        나온.append((이름, 판형.split(), 제목, [tuple(z) for z in L if z[1]], 새))
    return 나온


def 메모찍기(둘, 문서들, 값, 고른=()):
    """고른 = 다시 찍을 문서 이름(없으면 모두). 메모.json에는 문서마다 {걸음 차례, 걸음마다 조각 글과 새 조각, 판형마다 창 크기 · 머리 · 꼬리 높이 · 줄 높이 · 글자 자리}를 적는다."""
    둘 = Path(둘); 적힌 = 둘 / '메모.json'; 표 = json.loads(적힌.read_text(encoding='utf-8')) if 적힌.exists() else {}; 표['값'] = 값; 수 = 0
    판들 = {문서: 글판(걸음들, 값) for 문서, 걸음들 in 문서들.items() if not 고른 or 문서 in 고른}
    for 문서, 판 in 판들.items():
        표[문서] = {'차례': [z[0] for z in 판], '걸음': {이름: {'조각': 조각, '새': 새, '글': ''.join(g for _, g in 조각), '판형': {}} for 이름, _, _, 조각, 새 in 판}}
        for 옛 in 둘.glob(f'메모_{문서}_*.png'): 옛.unlink()
    for 판형, (폭, 높이, 크기) in 판형들.items():
        if not any(판형 in z[1] for 판 in 판들.values() for z in 판): continue
        with 메모장(폭, 높이, 크기) as m:
            고르기(m, '자동 줄 바꿈'); m.글칸 = win32gui.FindWindowEx(m.h, 0, 'Edit', None); m.크기(폭, 높이)      # 줄 바꿈을 켜면 메모장이 글 칸을 새로 만든다
            아래칸 = win32gui.FindWindowEx(m.h, 0, 'msctls_statusbar32', None); 꼬리 = (lambda q: q[3] - q[1])(win32gui.GetWindowRect(아래칸)) if 아래칸 and win32gui.IsWindowVisible(아래칸) else 0
            안 = win32gui.GetClientRect(m.h); win32gui.SetWindowPos(m.글칸, 0, 0, 0, 안[2], 안[3] - 꼬리, win32con.SWP_NOZORDER | win32con.SWP_NOACTIVATE); time.sleep(.3)      # 감춘 알림 줄(「새 버전의 메모장도 …」)의 자리를 비워 두지 않고 메뉴 바로 밑까지 글 칸을 올린다
            for 문서, 판 in 판들.items():
                for 이름, 쓸, 제목, 조각, 새 in 판:
                    if 판형 not in 쓸: continue
                    글 = ''.join(g for _, g in 조각); 끝 = 0; k = 0
                    for 조, g in 조각: k += len(g); 끝 = k if 조 in 새 else 끝
                    win32gui.SetWindowText(m.h, 제목 + ' - Windows 메모장'); im, 점, 글칸 = 찍기(m, 글, 끝 or len(글)); 저장(im, 둘 / f'메모_{문서}_{이름}_{판형}.png'); 수 += 1
                    높 = [p[1] for p in 점 if p]; 줄높 = min((b - a for a, b in zip(sorted(set(높)), sorted(set(높))[1:])), default=round(28 * (1 + 크기 / 10)))
                    if 높 and max(높) + 줄높 > im.height - 꼬리: raise SystemExit(f'{문서} {이름} {판형}: 글이 창보다 길다')
                    표[문서]['걸음'][이름]['판형'][판형] = {'폭': im.width, '높이': im.height, '머리': 글칸[1], '꼬리': 꼬리, '줄높': 줄높, '점': 점}
    적힌.write_text(json.dumps(표, ensure_ascii=False), encoding='utf-8'); print('메모장 사진', 수, '장 →', 적힌)
