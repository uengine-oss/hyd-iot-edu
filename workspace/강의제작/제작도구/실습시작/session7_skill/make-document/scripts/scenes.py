"""관계를 그림으로 보이는 장들 — 고리, 갈래, 문제와 해결, 시간 흐름, 역할 나누기, 두 장면, 한눈에, 실물, 용어, 목차, 나눔.
칸은 shapes.json이, 색과 글자 크기는 design.json이 정한다. 그리는 도구(글 · 면 · 고리 · 화살표)는 slides.py의 Page가 갖는다."""
import math

from common import INK, LINE, WHITE, shade, wrap


def panel(p, x, y, w, h, strong=False, fill=None):
    return p.shape('면', x, y, w, h, fill=fill or (p.d.pale if strong else p.d.panel), round_=0.2)


def box(p, x, y, w, h, name, note=None, size=17, strong=False, white=False, align='center', least=None):
    """말이 든 상자. strong이면 중심색으로 채운다. note는 아래에 작게."""
    d = p.d
    back = d.main if strong else WHITE if white else d.pale
    p.shape('면', x, y, w, h, fill=back, round_=0.13)
    ink, soft = (d.on(d.main), d.on(d.main)) if strong else (d.dark, d.muted)
    pad = 0.16
    if not note:
        p.text(x + pad, y, w - 2 * pad, h, name, size, ink, bold=True, align=align, anchor='middle', least=least, what='말', even=True)
        return
    small = max(13, size - 3)
    while h < 0.72 and small > 11 and (size + small) * LINE / 72 > h - 0.06:      # 낮은 상자에서는 둘을 함께 줄인다
        size, small = size - 0.5, small - 0.5
    a = len(wrap(name, size, w - 2 * pad - 0.06, True)) * size * LINE / 72
    b = len(wrap(note, small, w - 2 * pad - 0.06)) * small * LINE / 72
    top = y + max(0.04, (h - a - b - 0.03) / 2)
    p.text(x + pad, top, w - 2 * pad, a + 0.02, name, size, ink, bold=True, align=align, least=size, what='말')
    p.text(x + pad, top + a + 0.03, w - 2 * pad, y + h - top - a - 0.02, note, small, soft, align=align, least=11, what='설명')


def notes(p, x, y, w, h, items, name='말', number=False):
    """오른쪽 면에 세로로 놓는 풀이. 아이콘이 있으면 고리로, 없으면 번호로."""
    d, n = p.d, len(items)
    rh = h / n
    size = p.same([it[name] for it in items], w - 1.45, 0.42, d.size['본문'] + 3, True, 15)
    note = p.same([it.get('설명') or '' for it in items], w - 1.45, rh - 0.6, d.size['본문'], least=12)
    if number and n > 1:
        p.rule(x + 0.62, y + rh / 2, x + 0.62, y + h - rh / 2, d.light, 2)
    for i, it in enumerate(items):
        cy = y + rh * (i + 0.5)
        if it.get('아이콘'):
            p.ring(x + 0.68, cy, 0.44, it['아이콘'])
        else:
            p.dot(x + 0.62, cy, 0.23, str(i + 1))
        tall = 0.36 + (len(wrap(it['설명'], note, w - 1.51)) * note * LINE / 72 if it.get('설명') else 0)
        top = cy - tall / 2
        p.text(x + 1.3, top, w - 1.45, 0.4, it[name], size, d.dark, bold=True, least=size, what=name)
        if it.get('설명'):
            p.text(x + 1.3, top + 0.38, w - 1.45, rh - 0.5, it['설명'], note, INK, least=note, what='설명')
        if i and not number:
            p.rule(x + 0.3, y + rh * i, x + w - 0.3, y + rh * i, d.grey, 0.75)


def draw_loop(p, c):
    d, items = p.d, c['마디']
    y0, y1 = p.room(c)
    n, cx, cy = len(items), MX + 2.75, (y0 + y1) / 2 + (0.18 if len(items) == 3 else 0)
    r, k = min(1.62, (y1 - y0) / 2 - 0.85), 0.52
    at = [(cx + r * 1.12 * math.cos(a), cy + r * math.sin(a), a) for a in (-math.pi / 2 + 2 * math.pi * i / n for i in range(n))]
    for i, (x, y, a) in enumerate(at):                          # 마디 사이의 휜 화살표
        b = a + 2 * math.pi / n
        gap = 0.44 if n == 3 else 0.52
        p.path([(cx + r * 1.12 * math.cos(t), cy + r * math.sin(t)) for t in (a + gap + (b - a - 2 * gap) * j / 18 for j in range(19))])
    for i, (x, y, a) in enumerate(at):
        p.ring(x, y, k, items[i]['아이콘'], strong=False)
        side = 0 if abs(math.cos(a)) < 0.3 else 1 if math.cos(a) > 0 else -1
        if not side:
            top = y - k - 0.4 if math.sin(a) < 0 else y + k + 0.08
            p.text(x - 1.3, top, 2.6, 0.34, items[i]['이름'], 17, d.dark, bold=True, align='center', what='이름')
        else:
            p.text(x - 1.0 + side * 0.34, y + k + 0.08, 2.0, 0.34, items[i]['이름'], 17 if n == 3 else 15, d.dark, bold=True, align='center', least=12, what='이름')
    half = 0.95 if n == 3 else 0.72
    p.text(cx - half, cy - 0.5 + (0.1 if n == 3 else 0), 2 * half, 1.0, c['가운데'], 21 if n == 3 else 19, d.text, bold=True, align='center', anchor='middle', least=14, what='가운데', even=True)
    x = MX + 5.95
    panel(p, x, y0, W - MX - x, y1 - y0, True)
    notes(p, x + 0.15, y0 + 0.15, W - MX - x - 0.3, y1 - y0 - 0.3, c['풀이'], '이름', number=True)


def draw_branch(p, c):
    d, ways, s = p.d, c['길'], c['시작']
    y0, y1 = p.room(c)
    cy, x = (y0 + y1) / 2, MX + 5.1
    p.halo(MX + 1.55, cy - 0.3, 0.86, s['아이콘'])
    p.text(MX, cy + 0.92, 3.1, 0.4, s['이름'], 20, d.dark, bold=True, align='center', what='시작')
    if s.get('설명'):
        p.text(MX + 0.1, cy + 1.34, 2.9, 0.75, s['설명'], 15, d.muted, align='center', least=13, what='시작 설명', even=True)
    n, gap = len(ways), 0.24
    h = (y1 - y0 - gap * (n - 1)) / n
    size = p.same([w['이름'] for w in ways], W - MX - x - 1.75, 0.45, 20, True, 16)
    for i, w in enumerate(ways):
        y, strong = y0 + i * (h + gap), c.get('강조') == i + 1
        mid = y + h / 2
        a, b = (MX + 2.62, cy - 0.3), (x - 0.1, mid)
        p.path([(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * (3 * t * t - 2 * t ** 3)) for t in (j / 20 for j in range(21))])
        if w.get('조건'):
            wide = min(1.75, max(0.9, p.wide(w['조건'], 14, True) + 0.3))
            tx, ty = a[0] + (b[0] - a[0]) * 0.6, a[1] + (b[1] - a[1]) * 0.648
            p.shape('면', tx - wide / 2, ty - 0.19, wide, 0.38, fill=WHITE, line=d.light, thick=1, round_=0.19)
            p.text(tx - wide / 2, ty - 0.19, wide, 0.38, w['조건'], 14, d.text, bold=True, align='center', anchor='middle', least=11, what='조건')
        back = d.main if strong else d.pale
        p.shape('면', x, y, W - MX - x, h, fill=back, round_=0.2)
        p.ring(x + 0.82, mid, min(0.5, h * 0.36), w['아이콘'])
        ink = d.on(d.main) if strong else d.dark
        note = w.get('설명')
        lines = len(wrap(note, 16, W - MX - x - 1.81)) if note else 0
        tall = 0.4 + lines * 16 * LINE / 72
        p.text(x + 1.55, mid - tall / 2, W - MX - x - 1.75, 0.45, w['이름'], size, ink, bold=True, least=size, what='이름')
        if note:
            p.text(x + 1.55, mid - tall / 2 + 0.42, W - MX - x - 1.75, h / 2 + 0.1, note, 16, ink if strong else INK, least=13, what='설명', even=True)


def draw_solve(p, c):
    d, rows = p.d, c['짝']
    y0, y1 = p.room(c)
    n = len(rows)
    top = 0.5 if c.get('왼쪽 이름') or c.get('오른쪽 이름') else 0.18
    panel(p, MX, y0, CW, y1 - y0)
    lw, rx = 4.75, MX + 6.0
    rw = W - MX - rx - 0.3
    if top > 0.2:
        p.text(MX + 0.3, y0 + 0.1, lw, 0.36, c.get('왼쪽 이름') or '', 15, d.muted, bold=True, align='center', anchor='middle', what='왼쪽 이름')
        p.text(rx, y0 + 0.1, rw, 0.36, c.get('오른쪽 이름') or '', 15, d.text, bold=True, align='center', anchor='middle', what='오른쪽 이름')
    gap = 0.16
    h = (y1 - y0 - top - 0.18 - gap * (n - 1)) / n
    tall = {1: 2.2, 2: 1.75, 3: 1.35}.get(n, 1.2)                 # 짝이 적으면 상자를 키워 판을 채운다
    h, y = min(h, tall), y0 + top + max(0, (y1 - y0 - top - 0.18 - gap * (n - 1) - min(h, tall) * n) / 2)
    big = {1: 22, 2: 20, 3: 18}.get(n, 17)
    a = p.same([r['문제'] for r in rows], lw - 0.4, h - 0.06, big, True, 14)
    b = p.same([r['해결'] for r in rows], rw - 0.4, 0.42, big, True, 15)
    for i, r in enumerate(rows):
        yy = y + i * (h + gap)
        box(p, MX + 0.3, yy, lw, h, r['문제'], size=a, white=True, least=a)
        p.path([(MX + 0.3 + lw + 0.14, yy + h / 2), (rx - 0.14, yy + h / 2)])
        box(p, rx, yy, rw, h, r['해결'], r.get('설명'), size=b, strong=True, least=b)


def draw_time(p, c):
    d, items, pick = p.d, c['때'], c.get('강조')
    y0, y1 = p.room(c)
    n, gap = len(items), 0.22
    w = (CW - gap * (n - 1)) / n
    xs = [MX + (w + gap) * i + w / 2 for i in range(n)]
    note = p.same([it.get('설명') or '' for it in items], w - 0.4, 2.0, d.size['본문'] + {1: 4, 2: 4, 3: 3, 4: 1}.get(n, 0), least=13)
    size = p.same([it['이름'] for it in items], w - 0.3, 0.75, {1: 24, 2: 24, 3: 22, 4: 20}.get(n, 17), True, 14)
    lines = max([len(wrap(it['설명'], note, w - 0.46)) for it in items if it.get('설명')] or [0])
    two = max(len(wrap(it['이름'], size, w - 0.36, True)) for it in items)
    need = two * size * LINE / 72 + lines * note * LINE / 72
    h = min(y1 - y0 - 1.42, max(0.8 + need, 1.9))
    ly = y0 + 0.92 + (y1 - y0 - 1.42 - h) * 0.4                    # 글이 짧으면 줄과 상자를 함께 가운데 쪽으로 내린다
    cy, inner = ly + 0.5, max(0.24, (h - need - 0.1) / 2)
    p.path([(MX + 0.1, ly), (W - MX - 0.05, ly)], thick=4)
    for i, it in enumerate(items):
        x, strong = MX + (w + gap) * i, pick == i + 1
        p.text(x, ly - 0.78, w, 0.38, it['때'], 18, d.text if strong else d.dark, bold=True, align='center', anchor='middle', least=13, what='때')
        r = 0.24 if strong else 0.15
        p.shape('원', xs[i] - r, ly - r, 2 * r, 2 * r, fill=d.main if strong else WHITE, line=WHITE if strong else d.main, thick=3)
        if strong:
            p.shape('원', xs[i] - 0.34, ly - 0.34, 0.68, 0.68, line=d.light, thick=1.75)
        p.shape('면', x, cy, w, h, fill=d.main if strong else d.pale, round_=0.18)
        ink = d.on(d.main) if strong else d.dark
        used = p.text(x + 0.18, cy + inner, w - 0.36, 0.8, it['이름'], size, ink, bold=True, align='center', least=size, what='이름', even=True)
        if it.get('설명'):
            p.text(x + 0.2, cy + inner + 0.1 + used, w - 0.4, h - inner - used - 0.1, it['설명'], note, ink if strong else INK, align='center', least=note, what='설명', even=True)


def draw_lanes(p, c):
    d, who, jobs = p.d, c['맡는 이'], c['일']
    y0, y1 = p.room(c)
    gap, lab, n = 0.16, 2.75 if len(jobs) <= 5 else 2.6, len(jobs)
    h = (y1 - y0 - gap * (len(who) - 1)) / len(who)
    mids = [y0 + (h + gap) * i + h / 2 for i in range(len(who))]
    for i, w in enumerate(who):
        panel(p, MX, y0 + (h + gap) * i, CW, h, i % 2 == 1)
        p.ring(MX + 0.72, mids[i], min(0.46, h * 0.36), w['아이콘'])
        both = bool(w.get('설명'))
        p.text(MX + 1.35, mids[i] - (0.38 if both else 0.2), lab - 1.35, 0.4, w['이름'], 18, d.dark, bold=True, least=12, what='이름')
        if both:
            p.text(MX + 1.35, mids[i] + 0.0, lab - 1.3, 0.62, w['설명'], 13, d.muted, least=11, what='설명')
    x0, step = MX + lab + 0.1, (CW - lab - 0.25) / n
    bw, bh = step - 0.34, min(h - 0.2, 1.05 if n <= 4 else 1.25)
    size = p.same([j['말'] for j in jobs], bw - 0.24, bh - 0.2, 15 if n <= 5 else 14, True, 12)
    spots = [(x0 + step * i, mids[min(max(1, j['누가']), len(who)) - 1]) for i, j in enumerate(jobs)]
    for i in range(n - 1):
        (x1, a), (x2, b) = spots[i], spots[i + 1]
        if a == b:
            p.path([(x1 + bw + 0.04, a), (x2 - 0.04, b)])
        else:                                                   # 다른 줄로 넘어갈 때는 꺾어 내려간다
            tx, end, k = x2 + bw / 2, b - bh / 2 - 0.05 if b > a else b + bh / 2 + 0.05, 0.16
            s = 1 if b > a else -1
            bend = [(tx - k + k * math.sin(t), a + s * (k - k * math.cos(t))) for t in (math.pi / 2 * j / 6 for j in range(7))]
            p.path([(x1 + bw + 0.04, a)] + bend + [(tx, end)])
    for i, (j, (x, y)) in enumerate(zip(jobs, spots)):
        strong = c.get('강조') == i + 1
        p.shape('면', x, y - bh / 2, bw, bh, fill=d.main if strong else WHITE, line=None if strong else d.grey, thick=0.75, round_=0.13)
        p.dot(x + 0.02, y - bh / 2 + 0.02, 0.17, str(i + 1))
        p.text(x + 0.12, y - bh / 2 + 0.08, bw - 0.24, bh - 0.16, j['말'], size, d.on(d.main) if strong else d.dark, bold=True, align='center', anchor='middle', least=size, what='말', even=True)


def draw_scenes(p, c):
    d = p.d
    y0, y1 = p.room(c)
    pick, gap = c.get('권하는 쪽') != '없음', 0.3
    w, h = (CW - gap) / 2, y1 - y0
    for k, part in enumerate((c['왼쪽'], c['오른쪽'])):
        x, strong = MX + k * (w + gap), k == 1 or not pick
        panel(p, x, y0, w, h, strong)
        p.text(x + 0.35, y0 + 0.24, w - 0.7, 0.42, part['이름'], 20, d.text if strong else d.dark, bold=True, least=16, what='이름')
        flow = part['흐름']
        n = len(flow)
        cw = (w - 0.4) / n
        r, cy = min(0.62, cw * 0.3), y0 + 0.72 + (h - 0.72 - 1.05) * 0.4
        size = p.same([f['이름'] for f in flow], cw - 0.1, 0.72, 16, True, 13)
        for i, f in enumerate(flow):
            cx = x + 0.2 + cw * (i + 0.5)
            if i:
                p.path([(cx - cw + r + 0.12, cy), (cx - r - 0.12, cy)], faint=not strong)
            p.ring(cx, cy, r, f['아이콘'], strong=strong and i == n - 1, dull=not strong)
            p.text(cx - cw / 2 + 0.05, cy + r + 0.12, cw - 0.1, 0.72, f['이름'], size, d.dark, bold=True, align='center', least=size, what='이름', even=True)
        box(p, x + 0.35, y1 - 0.98, w - 0.7, 0.72, part['결과'], size=17, strong=strong and pick, white=True)


def draw_board(p, c):
    from slides import plot
    d, cards, g = p.d, c['숫자들'], c['그래프']
    y0, y1 = p.room(c)
    n, gap, w = len(cards), 0.18, 3.55
    h = (y1 - y0 - gap * (n - 1)) / n
    big = p.same([x['값'] for x in cards], w - 0.6, 0.8, 42 if n < 3 else 31 if h > 1.3 else 26, True, 20)
    for i, x in enumerate(cards):
        y = y0 + (h + gap) * i
        panel(p, MX, y, w, h, True)
        tall = 0.32 + big * LINE / 72 + (0.34 if x.get('비교') else 0)
        t = y + (h - tall) / 2
        p.text(MX + 0.32, t, w - 0.6, 0.32, x['뜻'], 15, d.muted, bold=True, least=12, what='뜻')
        p.text(MX + 0.32, t + 0.3, w - 0.6, 0.85, x['값'], big, d.text, bold=True, least=big, what='값')
        if x.get('비교'):
            p.text(MX + 0.32, t + 0.32 + big * LINE / 72, w - 0.6, 0.34, x['비교'], 15, d.dark, least=12, what='비교')
    x = MX + w + 0.25
    pw = W - MX - x
    p.shape('면', x, y0, pw, y1 - y0, fill=WHITE, line=d.grey, thick=1, round_=0.2)
    p.text(x + 0.35, y0 + 0.2, pw - 0.7, 0.4, g['이름'], 18, d.dark, bold=True, least=14, what='그래프 이름')
    if g.get('비교 값들'):                                       # 무엇이 무엇인지
        at = x + 0.37
        for name, color in ((g.get('비교 이름') or '전', shade(d.main, 0.82, 0.35)), (g.get('값 이름') or '이번', d.main)):
            p.shape('원', at, y0 + 0.73, 0.15, 0.15, fill=color)
            p.text(at + 0.22, y0 + 0.65, 1.6, 0.3, name, 13, d.muted, least=11, what='이름', anchor='middle')
            at += 0.5 + p.wide(name, 13)
    top = y0 + (0.95 if g.get('비교 값들') else 0.65)
    plot(p, g, x + 0.2, top, pw - 0.4, y1 - top - 0.75)
    p.text(x + 0.35, y1 - 0.68, pw - 0.7, 0.5, c['읽는 법'], 16, d.dark, bold=True, anchor='middle', least=13, what='읽는 법')


def draw_paper(p, c):
    d, doc = p.d, c['문서']
    y0, y1 = p.room(c)
    w, h, ear = 6.55, y1 - y0, 0.42
    pts = [(MX, y0), (MX + w - ear, y0), (MX + w, y0 + ear), (MX + w, y1), (MX, y1)]
    p.path(pts, close=True, fill=WHITE, color=d.main, thick=2.25)
    p.path([(MX + w - ear, y0), (MX + w - ear, y0 + ear), (MX + w, y0 + ear)], close=True, fill=d.pale, color=d.main, thick=1.5)
    p.text(MX + 0.4, y0 + 0.25, w - 1.1, 0.42, doc['제목'], 19, d.dark, bold=True, least=15, what='문서 제목')
    rows, top = doc['줄'], y0 + 0.85
    rh = min(0.86, (y1 - top - 0.25) / len(rows))
    names = max(p.wide(r['이름'], 15, True) for r in rows) + 0.3
    size = p.same([r['값'] for r in rows], w - 0.95 - names, rh - 0.1, 16, least=13)
    for i, r in enumerate(rows):
        y, strong = top + rh * i, doc.get('강조') == i + 1
        if strong:
            p.shape('면', MX + 0.25, y + 0.04, w - 0.5, rh - 0.08, fill=d.main, round_=0.1)
        elif i and doc.get('강조') != i:
            p.rule(MX + 0.4, y, MX + w - 0.4, y, d.grey, 0.75)
        ink = d.on(d.main) if strong else INK
        p.text(MX + 0.45, y, names, rh, r['이름'], 15, d.on(d.main) if strong else d.text, bold=True, anchor='middle', least=12, what='이름')
        p.text(MX + 0.45 + names, y, w - 0.95 - names, rh, r['값'], size, ink, bold=strong, anchor='middle', least=size - 1, what='값')
    x = MX + w + 0.35
    panel(p, x, y0, W - MX - x, h, True)
    notes(p, x + 0.1, y0 + 0.15, W - MX - x - 0.2, h - 0.3, c['짚을 것'])


def draw_words(p, c):
    d, groups = p.d, c['묶음']
    y0, y1 = p.room(c)
    n, gap = len(groups), 0.25
    w = (CW - gap * (n - 1)) / n
    most = max(len(g['말들']) for g in groups)
    h = min(1.35, (y1 - y0 - 0.6) / most - 0.12)
    big = 18 if most <= 3 else 16
    size = min(p.same([x['뜻'] for x in g['말들']], w - 0.5, h - 0.42, big - 1, least=12) for g in groups)
    for i, g in enumerate(groups):
        x = MX + (w + gap) * i
        p.shape('면', x, y0, w, 0.48, fill=d.dark, round_=0.1)
        p.text(x, y0, w, 0.48, g['이름'], 17, d.on(d.dark), bold=True, align='center', anchor='middle', least=14, what='이름')
        for j, t in enumerate(g['말들']):
            y = y0 + 0.6 + (h + 0.12) * j
            panel(p, x, y, w, h, i % 2 == 0)
            tall = 0.38 + len(wrap(t['뜻'], size, w - 0.56)) * size * LINE / 72
            at = y + (h - tall) / 2
            p.text(x + 0.25, at, w - 0.5, 0.36, t['말'], big, d.text, bold=True, least=13, what='말')
            p.text(x + 0.25, at + 0.38, w - 0.5, h - 0.45, t['뜻'], size, INK, least=size, what='뜻')


def draw_agenda(p, c):
    d, items = p.d, c['차례']
    y0, y1 = p.room(c)
    rh = min(0.95, (y1 - y0) / len(items))
    for i, it in enumerate(items):
        y = y0 + rh * i
        p.text(MX + 0.1, y, 0.9, rh, f'{i + 1:02d}', 24, d.text, bold=True, anchor='middle', what='번호')
        p.text(MX + 1.15, y, 5.6 if it.get('설명') else CW - 1.3, rh, it['말'], 20, d.dark, bold=True, anchor='middle', least=16, what='말')
        if it.get('설명'):
            p.text(MX + 6.9, y, CW - 7.0, rh, it['설명'], 16, d.muted, anchor='middle', least=13, what='설명')
        p.rule(MX, y + rh, W - MX, y + rh, d.grey, 0.75)


def draw_divide(p, c):
    d = p.d
    p.text(MX, 2.55, 2.6, 1.7, c['번호'], 88, shade(d.main, 0.62, 0.8), bold=True, anchor='middle', least=60, what='번호')
    used = p.text(MX + 2.85, 2.75, 8.6, 1.3, c['제목'], 36, d.dark, bold=True, least=26, what='제목', even=True)
    p.text(MX + 2.85, 2.95 + used, 8.6, 0.8, c['한 줄'], 19, d.muted, what='한 줄')


W, H, MX = 13.333, 7.5, 0.75
CW = W - 2 * MX
SCENES = {'고리': draw_loop, '갈래': draw_branch, '문제와 해결': draw_solve, '시간 흐름': draw_time, '역할 나누기': draw_lanes, '두 장면': draw_scenes,
          '한눈에': draw_board, '실물': draw_paper, '용어': draw_words, '목차': draw_agenda, '나눔': draw_divide}
