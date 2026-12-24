"""9회차 그림이 함께 쓰는 조각(밤하늘 · 공장 · 사람 · 코드 창 · 온도계 · BPMN 기호). 색은 새꼴.py 의 것만 쓴다."""
import math, sys
from pathlib import Path
R = next(p for p in Path(__file__).resolve().parents if (p / '.claude/skills/hyd-course-deck').is_dir())
sys.path.insert(0, str(R / 'workspace/강의제작/제작도구/온라인/tools/deck'))
from 새꼴 import *   # noqa: E402,F401,F403
from 새꼴 import Fig  # noqa: E402,F401
import bpmn_기본 as P  # noqa: E402,F401
FLAT = LIGHT
NIGHT2 = '#2A4470'      # 밤 바탕 위의 한 단계 밝은 남색


def 채움(d, c): return path(d, fill=c, stroke='none', sw=0)
def 점(x, y, r, c): return circle(x, y, r, fill=c, stroke='none', sw=0)


def 달(cx, cy, r=26, bg=NAVY): return [점(cx, cy, r, SKY), 점(cx + r * .45, cy - r * .3, r * .86, bg)]
def 별(ps, c=SKY): return [점(x, y, r, c) for x, y, r in ps]


def 밤(x, y, w, h, r=26, 별들=(), 달자리=None):
    o = [rect(x, y, w, h, r, fill=NAVY, stroke='none', sw=0)]
    if 달자리: o += 달(*달자리)
    return o + 별([(x + a * w, y + b * h, c) for a, b, c in 별들])


def 공장(x, y, w, col=NAVY, 창=WHITE):
    """바닥 왼쪽 끝이 (x, y)인 공장. 높이는 폭의 0.62."""
    k = w / 160
    p = lambda a, b: f'{x + a * k:.1f},{y - b * k:.1f}'                         # noqa: E731
    o = [채움(f'M {p(0, 0)} L {p(0, 52)} L {p(38, 74)} L {p(38, 52)} L {p(76, 74)} L {p(76, 52)} L {p(114, 74)} L {p(114, 0)} Z', col),
         채움(f'M {p(122, 0)} L {p(125, 98)} L {p(141, 98)} L {p(144, 0)} Z', col)]
    return o + [rect(x + a * k, y - 34 * k, 18 * k, 15 * k, 3 * k, fill=창, stroke='none', sw=0) for a in (14, 48, 82)]


def 집(x, y, w, col=NAVY, 속=WHITE):
    """바닥 왼쪽 끝이 (x, y)인 집."""
    h = w * .62
    return [채움(f'M {x + w * .08},{y} L {x + w * .08},{y - h} L {x + w * .92},{y - h} L {x + w * .92},{y} Z', 속),
            path(f'M {x + w * .1},{y - h} L {x + w * .1},{y} L {x + w * .9},{y} L {x + w * .9},{y - h}', stroke=col, sw=4),
            채움(f'M {x - w * .02},{y - h + 4} L {x + w / 2},{y - h - w * .36} L {x + w * 1.02},{y - h + 4} Z', col)]


def 운전원(cx, cy, s=1.0, 모자=BLUE):
    """안전모를 쓴 사람. (cx, cy)는 사람()과 같은 자리."""
    a = lambda v: v * s                                                         # noqa: E731
    return [*사람(cx, cy, s), 채움(f'M {cx - a(20)},{cy - a(17)} A {a(20)} {a(20)} 0 0 1 {cx + a(20)},{cy - a(17)} Z', 모자),
            rect(cx - a(26), cy - a(19), a(52), a(6), a(3), fill=모자, stroke='none', sw=0), rect(cx - a(4), cy - a(40), a(8), a(8), a(3), fill=모자, stroke='none', sw=0)]


def 풍선(x, y, w, h, 끝, 쪽='아래', fill=WHITE, edge=NAVY, r=18, sw=2.5):
    """말풍선. 끝 = 꼬리 끝 자리, 쪽 = 꼬리가 나는 변(아래 · 왼 · 오른)."""
    tx, ty = 끝
    if 쪽 == '아래':
        bx = min(max(tx, x + r + 16), x + w - r - 16)
        d = (f'M {x + r},{y} L {x + w - r},{y} A {r} {r} 0 0 1 {x + w},{y + r} L {x + w},{y + h - r} A {r} {r} 0 0 1 {x + w - r},{y + h} L {bx + 12},{y + h} L {tx},{ty} L {bx - 12},{y + h} '
             f'L {x + r},{y + h} A {r} {r} 0 0 1 {x},{y + h - r} L {x},{y + r} A {r} {r} 0 0 1 {x + r},{y} Z')
    else:
        by = min(max(ty, y + r + 14), y + h - r - 14)
        if 쪽 == '왼':
            d = (f'M {x + r},{y} L {x + w - r},{y} A {r} {r} 0 0 1 {x + w},{y + r} L {x + w},{y + h - r} A {r} {r} 0 0 1 {x + w - r},{y + h} L {x + r},{y + h} A {r} {r} 0 0 1 {x},{y + h - r} '
                 f'L {x},{by + 11} L {tx},{ty} L {x},{by - 11} L {x},{y + r} A {r} {r} 0 0 1 {x + r},{y} Z')
        else:
            d = (f'M {x + r},{y} L {x + w - r},{y} A {r} {r} 0 0 1 {x + w},{y + r} L {x + w},{by - 11} L {tx},{ty} L {x + w},{by + 11} L {x + w},{y + h - r} A {r} {r} 0 0 1 {x + w - r},{y + h} '
                 f'L {x + r},{y + h} A {r} {r} 0 0 1 {x},{y + h - r} L {x},{y + r} A {r} {r} 0 0 1 {x + r},{y} Z')
    return path(d, fill=fill, stroke=edge if edge != 'none' else 'none', sw=sw if edge != 'none' else 0)


def 코드창(x, y, w, h, r=16, 머리=30):
    return [rect(x, y, w, h, r, fill=NAVY, stroke='none', sw=0)] + [점(x + 22 + i * 17, y + 머리 / 2 + 2, 5, c) for i, c in enumerate((SKY, GREY, WHITE))]


def 코드줄(x, y, ws, gap=17, h=6, 색=NIGHT2, 강조=()):
    return [rect(x + (18 if i % 3 else 0), y + i * gap, w, h, h / 2, fill=SKY if i in 강조 else 색, stroke='none', sw=0) for i, w in enumerate(ws)]


def 창(x, y, w, h, r=18, 머리=34, edge=NAVY):
    """밝은 코드 창: 흰 바탕에 가는 테, 머리 줄만 옅은 회색."""
    e = 1.5
    return [rect(x, y, w, h, r, fill=WHITE, stroke=edge, sw=3),
            채움(f'M {x + e},{y + 머리} L {x + e},{y + r} A {r - e} {r - e} 0 0 1 {x + r},{y + e} L {x + w - r},{y + e} A {r - e} {r - e} 0 0 1 {x + w - e},{y + r} L {x + w - e},{y + 머리} Z', '#E9EEF4'),
            *[점(x + 22 + i * 16, y + 머리 / 2 + 1, 4.5, c) for i, c in enumerate((BLUE, SKY, '#B4C0CF'))]]


def 온도계(cx, y0, h, 비, col=BLUE, w=26):
    """세로 온도계. y0 = 위끝, h = 구슬까지 높이, 비 = 0~1 찬 높이."""
    b = w * .92; t = y0 + (h - b) * (1 - 비); e = 3.2
    return [rect(cx - w / 2, y0, w, h, w / 2, fill=NAVY, stroke='none', sw=0), 점(cx, y0 + h, b, NAVY), rect(cx - w / 2 + e, y0 + e, w - 2 * e, h - e, w / 2 - e, fill=WHITE, stroke='none', sw=0), 점(cx, y0 + h, b - e, WHITE),
            점(cx, y0 + h, b - 8, col), rect(cx - w * .2, t, w * .4, y0 + h - t, w * .2, fill=col, stroke='none', sw=0)] + [line(cx + w / 2 + 5, y0 + 14 + i * (h - 50) / 3, cx + w / 2 + 14, y0 + 14 + i * (h - 50) / 3, stroke=NAVY, sw=2.5) for i in range(4)]


def 스위치(x, y, w=110, on=True):
    h = w * .5
    return [rect(x, y, w, h, h / 2, fill=BLUE if on else GREY, stroke='none', sw=0), 점(x + (w - h / 2 if on else h / 2), y + h / 2, h / 2 - 6, WHITE)]


def 메모판(x, y, w, h, edge=BLUE):
    return [rect(x, y, w, h, 18, fill=WHITE, stroke=edge, sw=3.5), rect(x + w / 2 - 44, y - 13, 88, 26, 9, fill=edge, stroke='none', sw=0), 점(x + w / 2, y, 5, WHITE)]


# ── BPMN ──
def 큰작업(x, y, w, h, kind='', edge=NAVY, fill=WHITE, 표=30):
    o = [rect(x, y, w, h, 18, fill=fill, stroke=edge, sw=4)]
    if kind: o.append(아이콘({'user': 'user', 'service': 'settings'}[kind], x + 14 + 표 / 2, y + 12 + 표 / 2, 표, edge, 2))
    return o


def 상자(f, x, y, w, h, t, kind='', col=NAVY, pt=18, fill=WHITE, tc=None):
    """작업 네모. 이름은 늘 한가운데, 사람 · 톱니 표시는 늘 왼쪽 위."""
    작 = h < 84; a = 20 if 작 else 26; q = 16 if 작 else 22
    f.add(rect(x, y, w, h, 14 if 작 else 18, fill=fill, stroke=col, sw=4))
    if kind: f.add(아이콘({'user': 'user', 'service': 'settings'}[kind], x + q, y + q, a, col, 2))
    f.lab(t, '', x + w / 2, y + h / 2 + (3 if kind else 0), w + 14, t=pt, mid=True, tc=tc)
    return f


def 시계(cx, cy, r=36, dashed=True, col=BLUE):
    d = dict(stroke_dasharray=f'{r * .22:.1f} {r * .16:.1f}') if dashed else {}
    k = r / 36
    return [점(cx, cy, r + 3 * k, WHITE), circle(cx, cy, r, fill=WHITE, stroke=col, sw=3.2 * k + .6, **d), circle(cx, cy, r * .78, fill=WHITE, stroke=col, sw=3.2 * k + .6, **d),
            line(cx, cy, cx, cy - r * .5, stroke=col, sw=4 * k + .4), line(cx, cy, cx + r * .36, cy + r * .12, stroke=col, sw=4 * k + .4)]


def 토큰(cx, cy, r=17, 흐림=False): return circle(cx, cy, r, fill=WHITE if 흐림 else BLUE, stroke=SKY if 흐림 else WHITE, sw=3.5)


def 시작원(cx, cy, r=40, msg=True, col=NAVY):
    o = [circle(cx, cy, r, fill=WHITE, stroke=col, sw=max(3, r * .075))]
    if msg:
        a, b = r * .56, r * .38
        o += [rect(cx - a, cy - b, 2 * a, 2 * b, r * .08, fill=WHITE, stroke=col, sw=max(2.4, r * .065)), path(f'M {cx - a},{cy - b} L {cx},{cy + b * .25} L {cx + a},{cy - b}', stroke=col, sw=max(2.4, r * .065))]
    return o


def 끝원(cx, cy, r=36, col=NAVY): return circle(cx, cy, r - r * .13, fill=WHITE, stroke=col, sw=r * .27)
def 마름모(cx, cy, d=46, col=NAVY, x표=True, fill=WHITE):
    e = d * .3
    o = [path(f'M {cx},{cy - d} L {cx + d},{cy} L {cx},{cy + d} L {cx - d},{cy} Z', fill=fill, stroke=col, sw=max(3, d * .085))]
    return o + ([line(cx - e, cy - e, cx + e, cy + e, stroke=col, sw=max(3.2, d * .1)), line(cx - e, cy + e, cx + e, cy - e, stroke=col, sw=max(3.2, d * .1))] if x표 else [])


def 빗금(x, y, 세로=False, col=NAVY, k=1.0): return line(x - 13 * k, y + 7 * k, x + 13 * k, y - 7 * k, stroke=col, sw=4) if 세로 else line(x - 7 * k, y + 13 * k, x + 7 * k, y - 13 * k, stroke=col, sw=4)
def 화살(ps, col=NAVY, sw=4, size=None): return arrow(list(ps), col, sw=sw, size=size or sw * 3.4)


def 작은그림(x, y, w=150, h=170, col=BLUE, 접음=26, 꼴='갈래'):
    """BPMN 그림이 그려진 종이. 갈래 = 마름모에서 둘로 갈려 끝이 둘(쿨러 경보), 곧게 = 갈래 없이 한 줄."""
    k = w / 150; m = y + h * .6; X = lambda v: x + v * k; s = 2.6; 촉 = 6.5 * k                                      # noqa: E731
    o = [*종이(x, y, w, h, 접음 * k, edge=col, sw=3), circle(X(19), m, 8 * k, fill=WHITE, stroke=col, sw=s), 화살([(X(28), m), (X(40), m)], col, s, 촉)]
    네모 = lambda a, b=30: rect(X(a), m - 11 * k, b * k, 22 * k, 5 * k, fill=WHITE, stroke=col, sw=s)                  # noqa: E731
    끝 = lambda a, yy: circle(X(a), yy, 7 * k, fill=WHITE, stroke=col, sw=4.4 * k)                                     # noqa: E731
    if 꼴 == '곧게':
        return o + [네모(41), 화살([(X(72), m), (X(84), m)], col, s, 촉), 네모(85), 화살([(X(116), m), (X(126), m)], col, s, 촉), 끝(136, m)]
    d = 22 * k
    return o + [네모(41), 화살([(X(72), m), (X(83), m)], col, s, 촉), path(f'M {X(94)},{m - 10 * k} L {X(104)},{m} L {X(94)},{m + 10 * k} L {X(84)},{m} Z', fill=WHITE, stroke=col, sw=s),
                화살([(X(94), m - 11 * k), (X(94), m - d), (X(122), m - d)], col, s, 촉), 화살([(X(94), m + 11 * k), (X(94), m + d), (X(122), m + d)], col, s, 촉), 끝(131, m - d), 끝(131, m + d)]


def 곧은(x0, y0, x1, y1, col=BLUE, sw=5.5, size=18):
    """옅게 시작해 짙어지는 곧은 화살표(5회차 모양). BPMN 그림의 화살표는 순서라는 뜻이 있어 화살()로 그린다."""
    return 흐름선([(x0, y0), (x1, y1)], sw=sw, size=size, color=col, 옅음='#C9D3E0' if col == NAVY else '#C9E3F8')


def 꺾은(*점, col=BLUE, sw=5, size=17, r=14): return 흐름선(꺾은길(*점, r=r), sw=sw, size=size, color=col, 옅음='#C9D3E0' if col == NAVY else '#C9E3F8')
def 테동(k, cx, cy, r=40, 비=1.14, 고리=True): return [*테두리원(cx, cy, r, 고리), 아이콘(k, cx, cy, r * 비, BLUE, 1.7)]


def 남색테(cx, cy, r): return [circle(cx, cy, r + 8, stroke='#B4C0CF', sw=2.2), circle(cx, cy, r, fill=WHITE, stroke=NAVY, sw=3.5)]     # 말이 「파란 것 하나」를 짚는 장에서 나머지 동그라미


def 강조원(cx, cy, r, col=BLUE):
    """그 장에서 하나만 짚는 채운 동그라미. 바깥에 흰 틈과 옅은 고리를 둔다."""
    return [circle(cx, cy, r + 14, fill='#C4DCF2', stroke='none', sw=0), circle(cx, cy, r + 5, fill=WHITE, stroke='none', sw=0), circle(cx, cy, r, fill=col, stroke='none', sw=0)]


def 동(k, cx, cy, r=44, fill=FLAT, col=NAVY, 비=1.08): return [점(cx, cy, r, fill), 아이콘(k, cx, cy, r * 비, col, 1.7)]


def 곡선점선(p0, p1, p2, p3, col=GREY, sw=5, 켬=11, 끔=11):
    """베지어 곡선을 짧은 선들로 끊어 그린다(빌더는 곡선의 점선을 그리지 못한다)."""
    B = lambda t: tuple((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * d for a, b, c, d in zip(p0, p1, p2, p3))   # noqa: E731
    pts = [B(i / 400) for i in range(401)]; o, s, 시작 = [], 0.0, pts[0]
    for a, b in zip(pts, pts[1:]):
        전 = s % (켬 + 끔) < 켬; s += math.dist(a, b); 뒤 = s % (켬 + 끔) < 켬
        if not 전 and 뒤: 시작 = b
        if 전 and not 뒤: o.append(line(*시작, *b, stroke=col, sw=sw))
    return o


def 끝난점(x, y, r=22, col=NAVY): return [점(x, y, r, col), 아이콘('check', x, y, r * 1.35, WHITE, 3)]


def 말(cx, by, s=1.0, col=BLUE):
    """보드게임 말. (cx, by)는 받침 아래 가운데, 높이는 100 × s."""
    a = lambda v: v * s                                                         # noqa: E731
    return [점(cx, by - a(80), a(20), col), rect(cx - a(17), by - a(60), a(34), a(9), a(4.5), fill=col, stroke='none', sw=0),
            채움(f'M {cx - a(11)},{by - a(54)} L {cx + a(11)},{by - a(54)} Q {cx + a(12)},{by - a(30)} {cx + a(27)},{by - a(14)} L {cx - a(27)},{by - a(14)} Q {cx - a(12)},{by - a(30)} {cx - a(11)},{by - a(54)} Z', col),
            rect(cx - a(33), by - a(15), a(66), a(15), a(6), fill=col, stroke='none', sw=0)]


