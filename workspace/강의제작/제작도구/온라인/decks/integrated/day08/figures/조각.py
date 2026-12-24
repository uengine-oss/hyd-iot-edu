"""8회차 그림이 함께 쓰는 조각. 색 · 글 얹기는 새꼴.py 의 것만 쓴다(공용 파일은 고치지 않는다)."""
import math, sys
from pathlib import Path
R = next(p for p in Path(__file__).resolve().parents if (p / '.claude/skills/hyd-course-deck').is_dir())
sys.path.insert(0, str(R / 'workspace/강의제작/제작도구/온라인/tools/deck'))
from 새꼴 import *   # noqa: E402,F401,F403
import 새꼴  # noqa: E402
설명눈금 = {14: 13, 15: 13.5, 16: 14, 17: 15, 18: 16}
def 모음(pt):
    """한 장에 글자 크기가 여러 가지면 어지럽다(사용자 2026-12-24 「글자크기 막 뒤죽박죽에 좀 뭔가 어지러운데」). 4회차 교재가 쓰는 다섯 단계 가운데 가장 가까운 것으로 모은다. 큰 숫자(26pt 넘음)는 그대로."""
    return pt if pt > 26 else min((14, 13, 16, 19, 24), key=lambda v: abs(v - pt))


class Fig(새꼴.Fig):
    """그림 조각을 여러 겹 목록으로 넘겨도 펴서 담는다.
    글자는 4 · 5회차 교재와 같은 눈금으로 앉힌다(사용자 2026-12-24 「1~5회차 교재 스타이릉ㄹ 따라라」). 그림을 처음 그릴 때 이름과 설명을 한 단계씩 크게 잡아
    (설명이 앞 회차 14pt, 여기 16pt) 8회차만 묵직해 보였다. 아래 s05 …에 적힌 크기는 그때 값이고, 여기서 한 번에 옮긴다."""
    def lab(self, title, desc, x, y, w, t=16, d=13, **k):
        return super().lab(title, desc, x, y, w, t=모음(t if t < 15 else t * .9), d=모음(설명눈금.get(d, d)), **k)

    def add(self, *xs):
        for x in xs:
            if isinstance(x, (list, tuple)): self.add(*x)
            else: self.body.append(x)
        return self


def 채움(d, c): return path(d, fill=c, stroke='none', sw=0)
def 점(x, y, r, c): return circle(x, y, r, fill=c, stroke='none', sw=0)
def 판(x, y, w, h, c=PALE, r=26): return rect(x, y, w, h, r, fill=c, stroke='none', sw=0)
# 화살표 · 동그라미는 5회차 덱(본보기 「화면 꼴」)의 스타일이다: 옅게 시작해 짙어지는 화살표, 아이콘은 파란 테두리 동그라미, 글자는 겹고리.
def 화살(ps, col=NAVY, sw=4, size=None):
    색, 옅음 = {NAVY: (NAVY, '#C9D3E0'), MUTED: (MUTED, '#D5DBE3'), GREY: ('#A3B0C0', '#E9EDF2')}.get(col, (col, '#C9E3F8'))
    return 흐름선(list(ps), sw=max(sw, 3.4) + .5, color=색, 옅음=옅음, size=size or max(14, sw * 3.5))


def 굽은(시작, 끝, 각=0, 휨=50, 나감=0, col=NAVY, sw=4.5, size=15): return 휜화살(시작, 끝, 각, sw=sw, size=size, 휨=휨, 나감=나감, color=col, 옅음='#C9E3F8' if col == BLUE else '#C9D3E0')
def 동(k, cx, cy, r=44, fill=LIGHT, col=NAVY, 비=1.08, sw=1.7):
    """아이콘이 드는 동그라미. 큰 것(r 32부터)은 파란 테두리에 가는 고리, 파란 바탕은 그 장에서 가장 중요한 하나. 작은 것 · 흐린 것은 고리 없이 둔다."""
    if r < 32 or col == MUTED or fill in (NAVY, SKY): return [점(cx, cy, r, fill), 아이콘(k, cx, cy, r * 비, col, sw)]
    r -= 4
    if fill == BLUE: return [circle(cx, cy, r + 8, stroke='#8DB9E2', sw=2.2), 점(cx, cy, r, BLUE), 아이콘(k, cx, cy, r * 1.16, WHITE, sw)]
    return [*테두리원(cx, cy, r), 아이콘(k, cx, cy, r * 1.16, BLUE, sw)]
def 사람원(cx, cy, r=44): return [*테두리원(cx, cy, r), 사람(cx, cy - r * .1, r * .0176)]
def 로봇원(cx, cy, r=44): return [*테두리원(cx, cy, r), 로봇(cx, cy + r * .14, r * .0187)]
def 종(cx, cy, r=24, 켬=False): return 동('bell-ringing', cx, cy, r, BLUE if 켬 else NAVY, WHITE, 1.12, 2)
def 표시(cx, cy, r=14, 맞=True, fill=None): return [점(cx, cy, r, fill or (BLUE if 맞 else NAVY)), 아이콘('check' if 맞 else 'x', cx, cy, r * 1.35, WHITE, 2.8)]


def 글종이(x, y, w, h, n=3, edge=GREY, 줄색=GREY, fill=WHITE, 귀=PALE, 위=None, ear=16, gap=13):
    """글이 몇 줄 적힌 종이."""
    위 = 위 if 위 is not None else (h - (n - 1) * gap) / 2
    return [*종이(x, y, w, h, ear, edge=edge, fill=fill, 귀=귀, sw=2.6), *글줄(x + w * .16, y + 위, w * .66, n, gap, color=줄색)]


def 풍선(x, y, w, h, 끝, 쪽='아래', fill=WHITE, edge=NAVY, r=18, sw=2.5):
    """말풍선. 끝 = 꼬리 끝 자리, 쪽 = 꼬리가 나는 변(아래 · 위 · 왼 · 오른)."""
    tx, ty = 끝
    if 쪽 in ('아래', '위'):
        bx = min(max(tx, x + r + 16), x + w - r - 16)
        if 쪽 == '아래':
            d = (f'M {x + r},{y} L {x + w - r},{y} A {r} {r} 0 0 1 {x + w},{y + r} L {x + w},{y + h - r} A {r} {r} 0 0 1 {x + w - r},{y + h} L {bx + 12},{y + h} L {tx},{ty} L {bx - 12},{y + h} '
                 f'L {x + r},{y + h} A {r} {r} 0 0 1 {x},{y + h - r} L {x},{y + r} A {r} {r} 0 0 1 {x + r},{y} Z')
        else:
            d = (f'M {x + r},{y} L {bx - 12},{y} L {tx},{ty} L {bx + 12},{y} L {x + w - r},{y} A {r} {r} 0 0 1 {x + w},{y + r} L {x + w},{y + h - r} A {r} {r} 0 0 1 {x + w - r},{y + h} '
                 f'L {x + r},{y + h} A {r} {r} 0 0 1 {x},{y + h - r} L {x},{y + r} A {r} {r} 0 0 1 {x + r},{y} Z')
    else:
        by = min(max(ty, y + r + 14), y + h - r - 14)
        if 쪽 == '왼':
            d = (f'M {x + r},{y} L {x + w - r},{y} A {r} {r} 0 0 1 {x + w},{y + r} L {x + w},{y + h - r} A {r} {r} 0 0 1 {x + w - r},{y + h} L {x + r},{y + h} A {r} {r} 0 0 1 {x},{y + h - r} '
                 f'L {x},{by + 11} L {tx},{ty} L {x},{by - 11} L {x},{y + r} A {r} {r} 0 0 1 {x + r},{y} Z')
        else:
            d = (f'M {x + r},{y} L {x + w - r},{y} A {r} {r} 0 0 1 {x + w},{y + r} L {x + w},{by - 11} L {tx},{ty} L {x + w},{by + 11} L {x + w},{y + h - r} A {r} {r} 0 0 1 {x + w - r},{y + h} '
                 f'L {x + r},{y + h} A {r} {r} 0 0 1 {x},{y + h - r} L {x},{y + r} A {r} {r} 0 0 1 {x + r},{y} Z')
    return path(d, fill=fill, stroke=edge, sw=sw if edge != 'none' else 0)


def 운전원(cx, cy, s=1.0, 모자=BLUE):
    """안전모를 쓴 사람. (cx, cy)는 사람()과 같은 자리."""
    a = lambda v: v * s                                                         # noqa: E731
    return [*사람(cx, cy, s), 채움(f'M {cx - a(20)},{cy - a(17)} A {a(20)} {a(20)} 0 0 1 {cx + a(20)},{cy - a(17)} Z', 모자),
            rect(cx - a(26), cy - a(19), a(52), a(6), a(3), fill=모자, stroke='none', sw=0), rect(cx - a(4), cy - a(40), a(8), a(8), a(3), fill=모자, stroke='none', sw=0)]


def 알약(x, y, w, h, fill=BLUE, stroke='none', sw=0): return rect(x, y, w, h, h / 2, fill=fill, stroke=stroke, sw=sw)


def 아파트(x, y, w, h, 칸=4, 층=7, 켬=()):
    """불 꺼진 아파트. (x, y)는 왼쪽 위."""
    o = [rect(x, y, w, h, 10, fill=WHITE, stroke=NAVY, sw=3.5)]
    cw, ch = w / (칸 * 1.55 + .55), h / (층 * 1.6 + .9)
    for i in range(칸):
        for j in range(층):
            o.append(rect(x + cw * .55 + i * cw * 1.55, y + ch * .7 + j * ch * 1.6, cw, ch, 3, fill=SKY if (i, j) in 켬 else MUTED, stroke='none', sw=0))
    return o


def 체크표(x, y, 표, d=62, r=22):
    """맞음 · 틀림 표. 표 = 줄마다 True/False."""
    return [z for j, 줄 in enumerate(표) for i, v in enumerate(줄) for z in 표시(x + i * d, y + j * d, r, v, None if v else MUTED)]
