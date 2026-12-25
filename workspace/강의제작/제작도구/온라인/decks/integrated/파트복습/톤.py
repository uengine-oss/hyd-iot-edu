"""모든 장에 한 번에 거는 화면의 결. 큰 진한 면을 옅은 면으로 바꾸고(덜기), 뜻 없는 넓은 회색 칸을 걷고(벗기기), 글자 크기와 선 굵기를 네 단계에 맞춘다(맞추기). 교재.py가 그림 목록을 덜기전부()로 감싸 쓴다.
작은 알약 · 번호 동그라미 · 짚을 한 칸의 진한 색은 그대로 둔다. 회색이 뜻을 가진 칸은 그 그림에서 f.둔칸, 뜻이 다른 하늘색 칸은 f.하늘로 남긴다. 크기와 여백을 장마다 따로 정하면 한 장에 크기가 열 가지까지 는다."""
import functools
import re
from 새그림 import NAVY, SKY, BLUE, PALE, LIGHT, WHITE, GREY   # noqa: F401
from 조각 import MUTED, 옅은글
import 새꼴
W, H = 새꼴.W, 새꼴.H
흐린선 = '#B4BDCA'
한단계 = '#D0E6F9'      # 옅은 파랑 곁이나 회색 위에 놓여 갈려 보여야 하는 면
속남 = {'#22395C': WHITE, '#2B4570': '#D5DEE8', '#8FA3BD': '#CBD6E2'}
가름 = {'#5E9BD8', '#3A4F70', '#4A5F80'}
_요소 = re.compile(r'<(rect|circle|ellipse|path|polygon|line)\b[^>]*?/>')
_수 = re.compile(r'-?\d+(?:\.\d+)?')


def _값(s, k, 없=None):
    m = re.search(rf'(?<![\w-]){k}="([^"]*)"', s)
    return m[1] if m else 없


def _상자(s, 꼴):
    v = lambda k: float(_값(s, k, 0) or 0)      # noqa: E731
    if 꼴 == 'rect':
        return v('x'), v('y'), v('x') + v('width'), v('y') + v('height')
    if 꼴 == 'circle':
        return v('cx') - v('r'), v('cy') - v('r'), v('cx') + v('r'), v('cy') + v('r')
    if 꼴 == 'ellipse':
        return v('cx') - v('rx'), v('cy') - v('ry'), v('cx') + v('rx'), v('cy') + v('ry')
    if 꼴 == 'line':
        X, Y = sorted((v('x1'), v('x2'))), sorted((v('y1'), v('y2')))
        return X[0], Y[0], X[1], Y[1]
    if 꼴 == 'polygon':
        n = [float(x) for x in _수.findall(_값(s, 'points', ''))]
        return min(n[::2]), min(n[1::2]), max(n[::2]), max(n[1::2])
    P, d = [], _값(s, 'd', '')
    for 명, 수 in re.findall(r'([MLQCAHVZ])([^MLQCAHVZ]*)', d):
        n = [float(x) for x in _수.findall(수)]
        P += [(n[i + 5], n[i + 6]) for i in range(0, len(n) - 6, 7)] if 명 == 'A' else [] if 명 in 'HVZ' else list(zip(n[::2], n[1::2]))
    X, Y = [p[0] for p in P] or [0], [p[1] for p in P] or [0]
    return min(X), min(Y), max(X), max(Y)


def 덜기(f, 넓이=45000):
    짚 = getattr(f, '짚', ())      # 결론이 서는 남색 칸의 한 점. 그 칸은 회색이 아니라 한 단계 진한 파랑이 된다
    짚나 = lambda b: any(b[0] <= x <= b[2] and b[1] <= y <= b[3] for x, y in 짚)      # noqa: E731
    판들, 큰 = [], []       # 판들: (상자, 꼴, 이름) — 위에 그린 것이 뒤

    def 밑(x, y):
        for b, 꼴, 이름 in reversed(판들):
            if b[0] - 1 <= x <= b[2] + 1 and b[1] - 1 <= y <= b[3] + 1:
                if 꼴 in ('circle', 'ellipse'):
                    rx, ry = (b[2] - b[0]) / 2 + 1, (b[3] - b[1]) / 2 + 1
                    if ((x - (b[0] + b[2]) / 2) / rx) ** 2 + ((y - (b[1] + b[3]) / 2) / ry) ** 2 > 1:
                        continue
                return 이름
        return None

    def 바꿈(m):
        s, 꼴 = m[0], m[1]
        b = _상자(s, 꼴)
        fill, stroke = _값(s, 'fill', 'none'), _값(s, 'stroke', 'none')
        가, 세 = b[2] - b[0], b[3] - b[1]
        x, y = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        놓 = lambda s, k, v: re.sub(rf'(?<![\w-]){k}="[^"]*"', f'{k}="{v}"', s, count=1)      # noqa: E731
        둥 = 3.1416 / 4 if 꼴 in ('circle', 'ellipse') else 1
        if fill in (BLUE, NAVY) and 가 * 세 * 둥 >= 넓이:
            이름 = '옅파' if fill == BLUE else '옅짚' if 짚나(b) else '옅남'
            s = 놓(s, 'fill', (파랑 if 짚나(b) else LIGHT) if fill == NAVY else 한단계 if 밑(x, y) == '옅남' else 파랑)
            판들.append((b, 꼴, 이름)); 큰.append((b, 이름))
            return s
        if 꼴 == 'polygon' and fill in (BLUE, NAVY) and 가 * 세 > 700:      # 옅어진 면에 붙은 꼬리 · 이음 조각
            n = [float(z) for z in _수.findall(_값(s, 'points', ''))]; 점 = list(zip(n[::2], n[1::2]))
            for 판, 색 in 미리:
                if len(점) <= 4 and sum(판[0] - 6 <= a <= 판[2] + 6 and 판[1] - 6 <= c <= 판[3] + 6 for a, c in 점) >= 2:
                    return 놓(s, 'fill', 색)
        아래 = 밑(x, y)
        위인가 = 아래 in ('옅파', '옅남', '옅짚', '속흰')
        if 위인가 and fill in 속남:
            판들.append((b, 꼴, '속흰'))
            return 놓(s, 'fill', 속남[fill])
        if 위인가:
            원래 = {'옅파': BLUE, '옅남': NAVY, '옅짚': NAVY}.get(아래)
            if fill == 원래 and stroke in (WHITE, SKY, 옅은글):          # 진한 바탕을 비워 보이던 테 → 흰 속에 진한 테
                판들.append((b, 꼴, '속흰'))
                return 놓(놓(s, 'fill', WHITE), 'stroke', {WHITE: NAVY, SKY: BLUE}.get(stroke, 흐린선))
            if 꼴 == 'polygon' and fill == WHITE and 가 * 세 < 5200:
                return 놓(s, 'fill', NAVY)
            굵 = float(_값(s, 'stroke-width', 0) or 0)
            if 꼴 == 'path' and stroke == WHITE and 굵 == 0 and fill in (WHITE, PALE):      # 테 없던 흰 종이
                s = 놓(놓(s, 'stroke', 흐린선), 'stroke-width', '2.5')
            elif stroke == 원래 and fill != 'none' and not (fill == WHITE and 꼴 != 'rect'):
                s = 놓(s, 'stroke', PALE if 아래 != '옅남' else LIGHT)
            elif stroke in 가름:
                s = 놓(s, 'stroke', '#BFD9EF' if 아래 != '옅남' else GREY)
            elif stroke == WHITE:
                s = 놓(s, 'stroke', 흐린선 if fill == WHITE else NAVY)
            elif stroke == 옅은글:
                s = 놓(s, 'stroke', 흐린선)
        if fill != 'none' and 가 * 세 > 400:
            판들.append((b, 꼴, '진함' if fill in (BLUE, NAVY) else '밝음'))
        return s

    새, 깊 = [], 0
    옅 = any(_값(m[0], 'fill') == PALE and (lambda b: (b[2] - b[0]) * (b[3] - b[1]))(_상자(m[0], m[1])) >= 넓이 for s in f.body for m in _요소.finditer(s))
    파랑 = 한단계 if 옅 else PALE
    미리 = []                              # 옅어질 면을 먼저 찾아 둔다(말풍선 꼬리는 면보다 먼저 그린다)
    for s in f.body:
        여, 닫 = s.count('<g'), s.count('</g>')
        if 깊 == 0 and 여 == 0:
            for m in _요소.finditer(s):
                b, fill = _상자(m[0], m[1]), _값(m[0], 'fill', 'none')
                if fill in (BLUE, NAVY) and (b[2] - b[0]) * (b[3] - b[1]) * (.785 if m[1] in ('circle', 'ellipse') else 1) >= 넓이:
                    미리.append((b, 파랑 if fill == BLUE or 짚나(b) else LIGHT))
        깊 += 여 - 닫
    깊 = 0
    for s in f.body:
        여, 닫 = s.count('<g'), s.count('</g>')
        if 깊 == 0 and 여 == 닫 == 1 and 'translate' in s:            # 아이콘 하나
            t = re.search(r'translate\(([-\d.]+),\s*([-\d.]+)\)\s*scale\(([-\d.]+)\)', s)
            if t:
                x, y, k = map(float, t.groups()); c = 밑(x + 12 * k, y + 12 * k)
                if c in ('옅파', '옅남', '옅짚', '속흰'):
                    s = s.replace(f'stroke="{WHITE}"', f'stroke="{NAVY}"').replace(f'stroke="{SKY}"', f'stroke="{BLUE}"').replace(f'stroke="{옅은글}"', 'stroke="#8A94A6"')
            새.append(s); continue
        if 깊 == 0 and 여 == 0:
            s = _요소.sub(바꿈, s)
        깊 += 여 - 닫
        새.append(s)
    f.body = 새
    글자리 = []
    for it, st in zip(f.items, f.styles):
        제, 설, 곳 = [z.strip() for z in re.fullmatch(r'(.*?) ?\|(.*?)\| ?([-\d.]+,[-\d.]+,[-\d.]+)', it, re.S).groups()]
        x, y, w = (float(z) for z in 곳.split(','))
        t, d, al, tc, dc = st
        n = (제.count(' // ') + 1) * 새꼴.줄높이(t) if 제 else 0
        m = (설.count(' / ') + 1) * 새꼴.줄높이(d) if 설 else 0
        cx, cy = x * W / 100, y * H / 100 + 5 + (n + m) / 2
        글 = max((제 or 설).split(' // '), key=len)
        반 = min(w * W / 200, len(글) * (t if 제 else d) * 1.2 / 2)
        cx = x * W / 100 - w * W / 200 + 반 if al == 'l' else x * W / 100 + w * W / 200 - 반 if al == 'r' else cx
        글자리.append((밑(cx, cy), cx, cy, t))
    for b, 이름 in 큰:                      # 파랗던 면의 가장 큰 제목만 파랗게
        안 = [i for i, (c, x, y, t) in enumerate(글자리) if c == 이름 and b[0] <= x <= b[2] and b[1] <= y <= b[3] and f.items[i].split(' | ')[0].strip()]
        으뜸 = max((글자리[i][3] for i in 안), default=0)      # 같은 크기의 제목은 함께 파랗게 둔다
        for i in 안:
            if f.styles[i][3] == WHITE:
                f.styles[i][3] = BLUE if 글자리[i][3] == 으뜸 and 이름 != '옅남' else NAVY
    for (c, *_), st in zip(글자리, f.styles):
        if c in ('옅파', '옅남', '옅짚', '속흰'):
            st[3] = {WHITE: NAVY, SKY: BLUE, 옅은글: MUTED}.get(st[3], st[3])
            st[4] = {WHITE: NAVY, SKY: BLUE, 옅은글: None}.get(st[4], st[4])
    return f


def 하늘글(f):
    """하늘색 면에 진한 글이 얹히면 면을 파랑으로, 글을 희게 바꾼다(본보기 「화면 꼴」 — 사용자가 걸린 것은 하늘색 바탕에 얹은 검은 글자다). 같은 그림의 파란 칸과 뜻이 다른 칸은 그 그림에서 f.하늘 = (면 색, 글 색)으로 정한다."""
    면색, 글색 = getattr(f, '하늘', (BLUE, WHITE))
    판 = [(i, m[0], _상자(m[0], m[1]), _값(m[0], 'fill', 'none')) for i, x in enumerate(f.body) if '<g' not in x for m in _요소.finditer(x) if m[1] in ('rect', 'circle', 'path', 'polygon', 'ellipse')]
    판 = [q for q in 판 if q[3] != 'none']
    for it, st in zip(f.items, f.styles):
        제, 설, 곳 = [z.strip() for z in re.fullmatch(r'(.*?) ?\|(.*?)\| ?([-\d.]+,[-\d.]+,[-\d.]+)', it, re.S).groups()]
        x, y, w = (float(z) for z in 곳.split(','))
        t, d, al, tc, _ = st
        높 = ((제.count(' // ') + 1) * 새꼴.줄높이(t) if 제 else 0) + ((설.count(' / ') + 1) * 새꼴.줄높이(d) if 설 else 0)
        cx, cy = x * W / 100, y * H / 100 + 5 + 높 / 2
        반 = len((제 or 설).split(' // ')[0]) * (t if 제 else d) * .6
        cx = cx - w * W / 200 + 10 + 반 if al == 'l' else cx + w * W / 200 - 10 - 반 if al == 'r' else cx
        밑 = [q for q in 판 if q[2][0] <= cx <= q[2][2] and q[2][1] <= cy <= q[2][3]]
        if 밑 and 밑[-1][3] == SKY and tc != WHITE:
            k, 옛 = 밑[-1][:2]
            f.body[k] = f.body[k].replace(옛, 옛.replace(f'fill="{SKY}"', f'fill="{면색}"'))
            st[3], st[4] = 글색, 글색
    return f


def 벗기기(f):
    """파란 칸이 있는 그림에서 넓은 회색 칸을 걷어 흰 바탕으로 둔다. 그 위에 있던 테 없는 흰 칸은 가는 회색 테를, 흰 동그라미는 옅은 파랑을 받는다. 회색 칸이 뜻을 가질 때(파란 칸과 짝인 칸 · 업무 흐름의 줄 · 계단의 첫 칸)는 그 그림에서 f.둔칸 = True(다 둔다)나 [(x, y)](그 점이 든 칸만 둔다)로 정한다."""
    둔 = getattr(f, '둔칸', ())
    if 둔 is True:
        return f
    둔나 = lambda b: any(b[0] <= x <= b[2] and b[1] <= y <= b[3] for x, y in 둔)      # noqa: E731
    넓 = lambda b: (b[2] - b[0]) * (b[3] - b[1])      # noqa: E731
    조 = [(i, m) for i, x in enumerate(f.body) if '<g' not in x for m in [_요소.fullmatch(x.strip())] if m]
    칸 = [(i, _상자(m[0], m[1]), _값(m[0], 'fill')) for i, m in 조 if m[1] in ('rect', 'path')]
    if not any(c in (PALE, 한단계) and 넓(b) >= 45000 for _, b, c in 칸):
        return f
    걷 = [(i, b) for i, b, c in 칸 if c == LIGHT and 넓(b) >= 45000 and not 둔나(b)]
    빼 = {i for i, _ in 걷}
    for i, m in 조:
        if i in 빼 or m[1] not in ('rect', 'circle', 'path') or _값(m[0], 'fill') != WHITE or _값(m[0], 'stroke', 'none') != 'none':
            continue
        b = _상자(m[0], m[1]); x, y = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        if not any(j < i and c[0] - 1 <= x <= c[2] + 1 and c[1] - 1 <= y <= c[3] + 1 for j, c in 걷):
            continue
        if m[1] == 'circle':
            f.body[i] = f.body[i].replace(f'fill="{WHITE}"', f'fill="{PALE}"')
        else:
            f.body[i] = re.sub(r'(?<![\w-])stroke="[^"]*"', 'stroke="#C9D3DF"', f.body[i], count=1)
            f.body[i] = re.sub(r'stroke-width="[^"]*"', 'stroke-width="2.6"', f.body[i], count=1)
    f.body = [x for i, x in enumerate(f.body) if i not in 빼]
    return f


# ── 글자 단계와 여백(사용자 2026-12-24 「글자크기 막 뒤죽박죽 …」, 기준은 그 뒤 「1~5회차 교재 스타이릉ㄹ 따라라」) ──
# 1~3회차 본문은 이름 16 굵게 · 설명 13이 거의 전부이고, 닫는 말 20 · 큰 수 34가 드물게 나온다. 4회차(사용자 「4회차가 진짜 엄청 잘나옴 참고하셈」)는 14 · 15~17 · 20이고,
# 그림이 제목과 왼쪽 줄을 맞추며, 결론이 선 칸 하나만 옅은 파랑이고 나머지는 흰 바탕에 그냥 놓인다.
_옛lab, _옛write = 새꼴.Fig.lab, 새꼴.Fig.write


def _lab(self, title, desc, x, y, w, t=16, d=13, al='c', tc=None, dc=None, mid=False):
    if not hasattr(self, '가운데'):
        self.가운데 = {}
    _옛lab(self, title, desc, x, y, w, t=t, d=d, al=al, tc=tc, dc=dc, mid=mid)
    self.가운데[id(self.styles[-1])] = mid
    return self


def _write(self, folder):
    k = getattr(self, '배', 1)
    if k == 1:
        return _옛write(self, folder)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{W / 2 - W / 2 / k:.2f} {H / 2 - H / 2 / k:.2f} {W / k:.2f} {H / k:.2f}" width="{W}" height="{H}">\n' + '\n'.join(self.body) + '\n</svg>\n')
    새꼴.Path(folder, self.name).write_bytes(새꼴.점선_펴기(svg).encode('utf-8'))


새꼴.Fig.lab, 새꼴.Fig.write = _lab, _write


def 단계(t, 글=''):
    return 34 if t >= 40 and re.search(r'\d', 글) else 20 if t >= 26 else 17 if t >= 19 else 14      # 34는 수에만


def 맞추기(f, k=1.0):
    """글자를 네 단계(34 · 20 · 17 · 14)로 고르고, 그림을 가운데로 조금 줄여 둘레에 여백을 둔다. 한 장만 달리 두려면 f.배를 먼저 정한다."""
    k = f.배 = getattr(f, '배', k)
    얇 = lambda m: f'stroke-width="{float(m[1]) * .74:.2f}"' if float(m[1]) >= 5.5 else m[0]      # 1~3회차의 선은 이보다 가늘다      # noqa: E731
    f.body = [re.sub(r'stroke-width="([\d.]+)"', 얇, x) if x.startswith(('<line', '<path', '<polyline')) else x for x in f.body]      # 동그라미 테는 두께가 뜻을 가르니(BPMN 시작 · 끝) 건드리지 않는다
    L = 새꼴.줄높이
    X = lambda x: W / 2 + (x - W / 2) * k      # noqa: E731
    Y = lambda y: H / 2 + (y - H / 2) * k      # noqa: E731
    for i, (it, st) in enumerate(zip(f.items, f.styles)):
        제, 설, 곳 = re.fullmatch(r'(.*?) ?\|(.*?)\| ?([-\d.]+,[-\d.]+,[-\d.]+)', it, re.S).groups()
        cx, y, w = (float(z) for z in 곳.split(','))
        cx, y, w = cx * W / 100, y * H / 100, w * W / 100
        t, d, al = st[:3]
        nt, nd = 단계(t, 제), 14
        m, n = (제.count(' // ') + 1 if 제.strip() else 0), (설.count(' / ') + 1 if 설.strip() else 0)
        nw = w * k + 14
        if al == 'l':
            cx2 = X(cx - w / 2) + nw / 2
        elif al == 'r':
            cx2 = X(cx + w / 2) - nw / 2
        else:
            cx2 = X(cx)
        if f.가운데.get(id(st)):
            y2 = Y(y + 5 + (m * L(t) + n * L(d)) / 2) - (m * L(nt) + n * L(nd)) / 2 - 5
        else:
            y2 = Y(y)
        st[0], st[1] = nt, nd
        f.items[i] = f'{제} | {설.strip()} | {max(0, cx2) / W * 100:.2f},{max(0, y2) / H * 100:.2f},{nw / W * 100:.2f}'.replace(' |  | ', ' | | ')
    return f


def 덜기전부(figs):
    def 감(g):
        @functools.wraps(g)
        def h():
            return 맞추기(벗기기(하늘글(덜기(g()))))
        return h
    return {k: 감(g) for k, g in figs.items()}
