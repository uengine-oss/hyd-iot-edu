"""통합반 2회차 이론 덱의 카드 그림(SVG)을 만든다. 글자는 넣지 않는다(라벨은 덱 MD의 요소로 얹는다, 덱 D-8).

사용:
  python 만들기_카드.py            → 이 폴더에 지금 원고가 쓰는 「카드_*.svg」를 쓴다(옛 생성기 만들기_삽화*.py와 그 그림은 건드리지 않는다)
  python 만들기_카드.py --옛판     → 지금 원고가 쓰지 않는 옛 판 「카드_*.svg」(FIGS)도 함께 다시 쓴다
  python 만들기_카드.py --라벨     → 그림마다 덱 MD에 붙일 라벨 요소 줄(`라벨 | 설명 | x,y,폭`)을 찍는다
  python 만들기_카드.py --덱맞춤 <덱.md>  → 그 덱에서 이 그림을 쓰는 장의 `- 요소:` 목록을 이 파일의 라벨 줄로 바꿔 쓴다
                                          (라벨 글은 이 파일이 정본이다. 글을 고칠 때는 여기서 고친 뒤 덱맞춤을 돌린다)

그림체는 1회차 온톨로지 단원(만들기_삽화.py의 49~63장 카드 꼴)과 같다: 선 끝은 둥글게, 덱 색만, 그라디언트 · 그림자 · <text> 없음.
카드 하나가 노드 하나이고, 큰 아이콘 원판 아래(가로 카드는 오른쪽)에 클래스(작은 파란 글)와 이름(굵은 글)을 한 덩어리로 얹는다.
클래스 카드는 원판을 비운 테두리 원과 클래스 이름 하나만 담아, 인스턴스 카드와 한눈에 갈린다.
그림은 모두 1200 × 510이고, 라벨 좌표는 x ÷ 12, y ÷ 5.1(%)로 덱 MD에 옮긴다. 이 파일이 라벨 자리를 함께 계산하므로,
그림을 고치면 `--라벨`로 찍은 줄을 덱 MD의 그 장 요소와 다시 맞춘다. 1회차 생성기는 다른 세션이 고치는 파일이라 import하지 않고 조각을 옮겨 왔다.
"""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path

NAVY, SKY, BLUE, PALE, GREY, LIGHT, WHITE = "#13294B", "#5CB8F2", "#1A6FC4", "#E7F3FD", "#D3D9E1", "#F3F6F9", "#FFFFFF"
FW, FH = 1200, 510
SW = 3.5
HERE = Path(__file__).resolve().parent

# 라벨 글자의 줄 높이(그림 px). 덱 `라벨: 큰`은 제목 16pt · 설명 13pt, `보통`은 13.5pt · 11pt이고 줄 간격은 1.22다.
LH_T, LH_D = 27, 22


class St:
    def __init__(self, line, fill, accent, soft):
        self.line, self.fill, self.accent, self.soft = line, fill, accent, soft


ON = St(NAVY, WHITE, SKY, PALE)
NORM = St(NAVY, WHITE, PALE, LIGHT)
OFF = St(GREY, WHITE, LIGHT, WHITE)


# ───────────────────────── 기본 도형(1회차 생성기와 같은 그림체) ─────────────────────────

def el(tag, **kw):
    kw.setdefault("stroke-linecap", "round")
    kw.setdefault("stroke-linejoin", "round")
    a = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in kw.items() if v is not None)
    return f"<{tag} {a}/>"


def rect(x, y, w, h, r=0, fill="none", stroke=NAVY, sw=SW, **kw):
    return el("rect", x=x, y=y, width=w, height=h, rx=r, ry=r, fill=fill, stroke=stroke, stroke_width=sw, **kw)


def line(x1, y1, x2, y2, stroke=NAVY, sw=SW, **kw):
    return el("line", x1=x1, y1=y1, x2=x2, y2=y2, stroke=stroke, stroke_width=sw, fill="none", **kw)


def path(d, stroke=NAVY, sw=SW, fill="none", **kw):
    return el("path", d=d, stroke=stroke, stroke_width=sw, fill=fill, **kw)


def circle(cx, cy, r, fill="none", stroke=NAVY, sw=SW, **kw):
    return el("circle", cx=cx, cy=cy, r=r, fill=fill, stroke=stroke, stroke_width=sw, **kw)


def ellipse(cx, cy, rx, ry, fill="none", stroke=NAVY, sw=SW, **kw):
    return el("ellipse", cx=cx, cy=cy, rx=rx, ry=ry, fill=fill, stroke=stroke, stroke_width=sw, **kw)


def poly(pts, fill=NAVY, stroke="none", sw=0):
    return el("polygon", points=" ".join(f"{x:.1f},{y:.1f}" for x, y in pts), fill=fill, stroke=stroke, stroke_width=sw)


def head(x, y, ang, color, size=13):
    """(x, y)가 끝점인 화살촉. ang은 진행 방향(라디안)."""
    a1, a2 = ang + math.radians(152), ang - math.radians(152)
    return poly([(x, y), (x + size * math.cos(a1), y + size * math.sin(a1)), (x + size * math.cos(a2), y + size * math.sin(a2))], fill=color)


def arrow(pts, color=NAVY, sw=5, size=17):
    """꺾은선 화살표. 마지막 점에 화살촉."""
    (x1, y1), (x2, y2) = pts[-2], pts[-1]
    ang = math.atan2(y2 - y1, x2 - x1)
    end = (x2 - size * 0.7 * math.cos(ang), y2 - size * 0.7 * math.sin(ang))
    d = "M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in [*pts[:-1], end])
    return [path(d, stroke=color, sw=sw), head(x2, y2, ang, color, size)]


def dash_line(x1, y1, x2, y2, color=NAVY, sw=SW, on=10, off=8):
    """점선을 짧은 선분으로 그린다. 그림을 PNG로 바꾸는 PyMuPDF가 stroke-dasharray를 그리지 않는다."""
    n = math.hypot(x2 - x1, y2 - y1)
    ux, uy = (x2 - x1) / n, (y2 - y1) / n
    o, t = [], 0.0
    while t < n - 1:
        e = min(t + on, n)
        o.append(line(round(x1 + ux * t, 1), round(y1 + uy * t, 1), round(x1 + ux * e, 1), round(y1 + uy * e, 1), stroke=color, sw=sw))
        t = e + off
    return o


def dash_arrow(pts, color=NAVY, sw=4.5, size=16, on=10, off=8):
    """꺾은 점선 화살표. 마지막 점에 화살촉."""
    o = []
    (x1, y1), (x2, y2) = pts[-2], pts[-1]
    ang = math.atan2(y2 - y1, x2 - x1)
    end = (x2 - size * 0.8 * math.cos(ang), y2 - size * 0.8 * math.sin(ang))
    seg = [*pts[:-1], end]
    for a, b in zip(seg, seg[1:]):
        o += dash_line(a[0], a[1], b[0], b[1], color, sw, on, off)
    return o + [head(x2, y2, ang, color, size)]


def dash_rect(x, y, w, h, color=NAVY, sw=SW, on=12, off=9):
    return (dash_line(x, y, x + w, y, color, sw, on, off) + dash_line(x + w, y, x + w, y + h, color, sw, on, off)
            + dash_line(x + w, y + h, x, y + h, color, sw, on, off) + dash_line(x, y + h, x, y, color, sw, on, off))


def g(cx, cy, k, parts, boost=None):
    """원점 기준으로 그린 조각을 (cx, cy)에 k배로 놓는다. 선 굵기는 너무 가늘어지지 않게 되돌린다."""
    b = boost if boost is not None else min(1 / k, 1.9) * 0.85
    body = "\n".join(parts)
    body = re.sub(r'stroke-width="([\d.]+)"', lambda m: f'stroke-width="{float(m.group(1)) * b:.2f}"', body)
    return [f'<g transform="translate({cx} {cy}) scale({k})">', body, "</g>"]


def svg(body: list[str], w: int = FW, h: int = FH) -> str:
    assert not any("<text" in b for b in body)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">\n'
            + "\n".join(body) + "\n</svg>\n")


# ───────────────────────── 아이콘(원점 기준, 높이 약 100) ─────────────────────────

def gauge(cx, cy, st: St, r=16, hot=False, ang=-50):
    """센서: 원 + 눈금 + 바늘."""
    o = [circle(cx, cy, r, fill=st.accent if hot else st.fill, stroke=st.line)]
    for a in (-150, -90, -30):
        ra = math.radians(a)
        o.append(line(cx + (r - 6) * math.cos(ra), cy + (r - 6) * math.sin(ra), cx + (r - 3) * math.cos(ra), cy + (r - 3) * math.sin(ra), stroke=st.line, sw=2))
    ra = math.radians(ang)
    o.append(line(cx, cy + 2, cx + (r - 6) * math.cos(ra), cy + 2 + (r - 6) * math.sin(ra), stroke=st.line, sw=3))
    return o


def fan(cx, cy, r, st: St, blades=4, rot=20, hot=False):
    o = [circle(cx, cy, r, fill=st.fill, stroke=st.line)]
    for i in range(blades):
        a = rot + i * 360 / blades
        o.append(ellipse(cx, cy - r * 0.52, r * 0.21, r * 0.4, fill=st.accent if hot else st.soft, stroke=st.line, sw=3, transform=f"rotate({a} {cx} {cy})"))
    o.append(circle(cx, cy, r * 0.17, fill=st.line, stroke=st.line, sw=2))
    return o


def radiator(x, y, w, h, st: St, fins=12, r=8):
    o = [rect(x, y, w, h, r, fill=st.fill, stroke=st.line)]
    step = (w - 20) / (fins - 1)
    for i in range(fins):
        fx = x + 10 + i * step
        o.append(line(fx, y + 10, fx, y + h - 10, stroke=GREY if st is not OFF else LIGHT, sw=2))
    return o


def equip_mini(cx, cy, st: St):
    """설비(유압 파워팩): 탱크 위에 모터와 펌프."""
    return [rect(cx - 46, cy + 4, 92, 42, 6, fill=st.soft, stroke=st.line),
            path(f"M {cx - 40},{cy + 20} q 10,-6 20,0 t 20,0 t 20,0 t 20,0", stroke=st.line, sw=2),
            rect(cx - 40, cy - 38, 46, 32, 9, fill=st.fill, stroke=st.line),
            line(cx - 28, cy - 31, cx - 28, cy - 13, stroke=st.line, sw=2), line(cx - 17, cy - 31, cx - 17, cy - 13, stroke=st.line, sw=2),
            line(cx - 6, cy - 31, cx - 6, cy - 13, stroke=st.line, sw=2), line(cx + 6, cy - 22, cx + 14, cy - 22, stroke=st.line, sw=5),
            circle(cx + 28, cy - 22, 15, fill=st.accent, stroke=st.line), line(cx + 28, cy - 7, cx + 28, cy + 30, stroke=st.line, sw=4),
            line(cx - 30, cy - 6, cx - 30, cy + 4, stroke=st.line), line(cx - 4, cy - 6, cx - 4, cy + 4, stroke=st.line)]


def cooler_icon(st: St):
    """구성 요소 · 오일 쿨러: 핀이 든 방열 몸체와 양옆의 기름 통, 들고 나는 관."""
    o = radiator(-36, -34, 72, 68, st, fins=7, r=6)
    for sx in (-1, 1):
        o.append(rect(sx * 44 - 8, -40, 16, 80, 6, fill=st.accent, stroke=st.line))
    o += [line(-52, -24, -64, -24, stroke=st.line, sw=6), line(52, 24, 64, 24, stroke=st.line, sw=6)]
    return o


def core_icon(st: St):
    """부품 · 쿨러 코어: 관과 핀만 남은 덩어리와, 품번을 다는 꼬리표."""
    o = [rect(-44, -22, 74, 60, 6, fill=st.fill, stroke=st.line)]
    for i in range(9):
        x = -36 + i * 7.3
        o.append(line(x, -16, x, 32, stroke=GREY, sw=2))
    for y in (-4, 18):
        o.append(line(-44, y, 30, y, stroke=st.line, sw=4))
    o.append(path("M 20,-50 L 46,-50 L 46,-28 L 33,-17 L 20,-28 Z", fill=st.accent, stroke=st.line, sw=3))
    o.append(circle(33, -40, 4, fill=WHITE, stroke=st.line, sw=2.5))
    return o


def pump_icon(st: St):
    """구성 요소 · 주 펌프: 달팽이 몸체, 위로 나가는 토출구, 받침."""
    o = [rect(8, -46, 26, 30, 4, fill=st.accent, stroke=st.line),
         circle(0, 4, 34, fill=st.fill, stroke=st.line),
         rect(-44, 38, 88, 10, 4, fill=st.soft, stroke=st.line)]
    for a in (0, 90, 180, 270):
        ra = math.radians(a)
        o.append(path(f"M {10 * math.cos(ra):.1f},{4 + 10 * math.sin(ra):.1f} Q {22 * math.cos(ra + 0.5):.1f},{4 + 22 * math.sin(ra + 0.5):.1f} "
                      f"{24 * math.cos(ra + 1.1):.1f},{4 + 24 * math.sin(ra + 1.1):.1f}", stroke=st.line, sw=3))
    o.append(circle(0, 4, 7, fill=st.line, stroke=st.line, sw=2))
    return o


def bearing_icon(st: St):
    """부품 · 베어링: 바깥 고리와 안 고리 사이의 구슬."""
    o = [circle(0, 0, 42, fill=st.fill, stroke=st.line), circle(0, 0, 17, fill=st.soft, stroke=st.line)]
    for i in range(8):
        a = math.radians(i * 45)
        o.append(circle(29.5 * math.cos(a), 29.5 * math.sin(a), 7, fill=st.accent, stroke=st.line, sw=2.5))
    o.append(circle(0, 0, 7, fill=WHITE, stroke=st.line, sw=2.5))
    return o


def gasket_icon(st: St):
    """부품 · 가스켓: 가운데가 빈 판과 볼트 구멍."""
    o = [rect(-46, -34, 92, 68, 14, fill=st.accent, stroke=st.line), rect(-26, -16, 52, 32, 8, fill=WHITE, stroke=st.line)]
    for x, y in ((-36, -24), (36, -24), (-36, 24), (36, 24)):
        o.append(circle(x, y, 4.5, fill=WHITE, stroke=st.line, sw=2.5))
    return o


def loc_icon(st: St):
    """설치 위치: 바닥 위의 자리 표시 핀."""
    return [ellipse(0, 40, 30, 8, fill=st.soft, stroke=st.line, sw=3),
            path("M 0,38 C -6,22 -28,4 -28,-14 A 28 28 0 1 1 28,-14 C 28,4 6,22 0,38 Z", fill=st.accent, stroke=st.line),
            circle(0, -14, 10, fill=WHITE, stroke=st.line, sw=3)]


def supplier_icon(st: St):
    """공급사: 지붕 아래 창고와 셔터 문."""
    o = [rect(-38, -8, 76, 52, 3, fill=st.fill, stroke=st.line),
         path("M -48,-6 L 0,-40 L 48,-6", stroke=st.line, sw=5),
         rect(-16, 12, 32, 32, 2, fill=st.soft, stroke=st.line, sw=3)]
    o += [line(-16, 12 + d, 16, 12 + d, stroke=st.line, sw=2) for d in (8, 16, 24)]
    o.append(rect(-32, 2, 10, 8, 1, fill=st.accent, stroke=st.line, sw=2))
    return o


def note_doc(st: St):
    """기록 한 장(100 × 128)."""
    o = [rect(-50, -64, 100, 128, 8, fill=st.fill, stroke=st.line)]
    for dy in (-40, -18, 4, 26):
        o.append(line(-32, dy, 32, dy, stroke=st.line, sw=2.5))
    return o


def motor_icon(st: St):
    """구성 요소 · 구동 모터: 냉각 핀이 든 몸체, 끝 덮개, 축, 받침."""
    o = [rect(-44, -28, 64, 56, 8, fill=st.fill, stroke=st.line)]
    o += [line(x, -20, x, 20, stroke=GREY, sw=2.5) for x in (-34, -24, -14, -4, 6)]
    o += [rect(20, -20, 12, 40, 4, fill=st.accent, stroke=st.line), line(32, 0, 52, 0, stroke=st.line, sw=7),
          rect(-38, 28, 52, 9, 3, fill=st.soft, stroke=st.line, sw=3)]
    return o


def seal_icon(st: St):
    """부품 · 축 씰: 고무 고리 두 겹."""
    return [circle(0, 0, 40, fill=st.accent, stroke=st.line), circle(0, 0, 30, fill="none", stroke=st.line, sw=2.5),
            circle(0, 0, 20, fill=WHITE, stroke=st.line)]


def sheet_icon(st: St):
    """정의 표: 머리 띠와 칸 줄이 있는 종이."""
    o = [rect(-42, -50, 84, 100, 8, fill=st.fill, stroke=st.line), rect(-42, -50, 84, 22, 8, fill=st.accent, stroke=st.line)]
    o += [line(-42, y, 42, y, stroke=st.line, sw=2) for y in (-6, 16, 34)]
    o.append(line(-12, -28, -12, 50, stroke=st.line, sw=2))
    return o


def graph_icon(st: St):
    """지식 그래프: 원 다섯과 잇는 선."""
    pts = [(-30, -22), (32, -30), (4, 6), (-34, 30), (36, 28)]
    o = [line(pts[a][0], pts[a][1], pts[b][0], pts[b][1], stroke=st.line) for a, b in ((0, 2), (1, 2), (2, 3), (2, 4), (0, 1))]
    for i, (dx, dy) in enumerate(pts):
        o.append(circle(dx, dy, 13 if i == 2 else 10, fill=st.accent if i == 2 else st.fill, stroke=st.line))
    return o


def tsdb_icon(st: St):
    """시계열 저장소: 원통과 시계."""
    return [path("M -42,-34 L -42,34 A 42 14 0 0 0 42,34 L 42,-34", fill=st.fill, stroke=st.line),
            ellipse(0, -34, 42, 14, fill=st.accent, stroke=st.line),
            path("M -42,-10 A 42 14 0 0 0 42,-10", stroke=st.line), path("M -42,12 A 42 14 0 0 0 42,12", stroke=st.line),
            circle(36, 34, 17, fill=st.fill, stroke=st.line), path("M 36,24 L 36,34 L 44,38", stroke=st.line, sw=3)]


def question_icon(st: St):
    """역량 질문: 말풍선 안의 물음표."""
    return [path("M -46,-36 Q -46,-46 -36,-46 L 36,-46 Q 46,-46 46,-36 L 46,20 Q 46,30 36,30 L -6,30 L -22,46 L -20,30 L -36,30 "
                 "Q -46,30 -46,20 Z", fill=st.fill, stroke=st.line),
            path("M -12,-20 Q -12,-34 0,-34 Q 13,-34 13,-22 Q 13,-12 0,-8 L 0,2", stroke=BLUE, sw=6),
            circle(0, 15, 4.5, fill=BLUE, stroke=BLUE, sw=1)]


def card_icon(kind, cx, cy, k=1.0, grey=False):
    """카드 안 큰 아이콘. (cx, cy)는 아이콘 가운데, k는 배율(1.0 = 높이 약 100)."""
    st = OFF if grey else ON
    if kind == "none":
        return []
    if kind == "equip":
        return g(cx, cy - 2 * k, 0.8 * k, equip_mini(0, 0, st))
    if kind == "cooler":
        return g(cx, cy, 0.8 * k, cooler_icon(st))
    if kind == "core":
        return g(cx, cy + 4 * k, 0.82 * k, core_icon(st))
    if kind == "sensor":
        return g(cx, cy, k, gauge(0, 0, st, r=34, hot=not grey, ang=-40), boost=1.0)
    if kind == "fan":
        return g(cx, cy, k, fan(0, 0, 36, st, rot=20), boost=1.0)
    if kind == "pump":
        return g(cx, cy, 0.86 * k, pump_icon(st))
    if kind == "bearing":
        return g(cx, cy, 0.86 * k, bearing_icon(st))
    if kind == "gasket":
        return g(cx, cy, 0.86 * k, gasket_icon(st))
    if kind == "motor":
        return g(cx, cy, 0.86 * k, motor_icon(st))
    if kind == "seal":
        return g(cx, cy, 0.86 * k, seal_icon(st))
    if kind == "sheet":
        return g(cx, cy, 0.8 * k, sheet_icon(st))
    if kind == "graph":
        return g(cx, cy, 0.86 * k, graph_icon(st))
    if kind == "tsdb":
        return g(cx, cy, 0.8 * k, tsdb_icon(st))
    if kind == "question":
        return g(cx, cy, 0.86 * k, question_icon(st))
    if kind == "loc":
        return g(cx, cy, 0.9 * k, loc_icon(st))
    if kind == "supplier":
        return g(cx, cy, 0.9 * k, supplier_icon(st))
    if kind == "doc":
        return g(cx, cy, 0.56 * k, note_doc(NORM), boost=1.6)
    raise ValueError(kind)


# ───────────────────────── 카드와 라벨 ─────────────────────────

class Fig:
    """그림 한 장: SVG 조각과, 그 위에 덱 MD로 얹을 라벨 자리."""

    def __init__(self, name, dy=0):
        """dy: 그림 전체를 아래로 옮겨 세로 가운데에 둘 때의 거리(라벨 좌표도 같이 옮긴다)."""
        self.name, self.o, self.labels, self.dy = name, [], [], dy

    def add(self, parts):
        self.o += parts

    def lab(self, title, desc, x, y, w, strong=False):
        """라벨 하나. title이 비면 설명 줄만(작은 글씨) 쓴다. strong이면 제목을 강조색으로."""
        t = f"**{title}**" if (strong and title) else title
        pos = f"{x / 12:.2f},{(y + self.dy) / 5.1:.2f},{w / 12:.2f}"
        self.labels.append(" | ".join([t, desc, pos]).replace(" |  | ", " | | ").strip())

    def svg(self):
        if self.dy:
            return svg([f'<g transform="translate(0 {self.dy})">', *self.o, "</g>"])
        return svg(self.o)


def box(x, y, w, h, hot=False, grey=False, r=22):
    if grey:
        return [rect(x, y, w, h, r, fill=LIGHT, stroke=GREY, sw=3)]
    return [rect(x, y, w, h, r, fill=PALE if hot else WHITE, stroke=BLUE if hot else NAVY, sw=5 if hot else 3)]


def disc(cx, cy, r, kind, hot=False, ring=False, grey=False):
    if ring:
        return [circle(cx, cy, r, fill=WHITE, stroke=NAVY, sw=3)]
    o = [circle(cx, cy, r, fill=WHITE if hot else (LIGHT if grey else PALE), stroke="none", sw=0)]
    return o + card_icon(kind, cx, cy, r / 62, grey)


def vcard(f: Fig, cx, top, w, r, kind, cls, name, *, hot=False, grey=False, dashed=False, desc="", band=None):
    """세로 카드: 위에 큰 아이콘 원판, 그 아래 클래스(작은 파란 글)와 이름(굵은 글) 한 덩어리.
    cls가 비면 이름만 얹는다(두 띠 그림의 아래 띠처럼 위에 클래스가 따로 있을 때). desc는 이름 아래 작은 줄.
    band = (줄 수, 설명)이면 카드 아래쪽에 띠를 두고 그 설명을 얹는다. 돌려주는 값: (카드 아래 y, 원판 가운데 y)."""
    dcy = top + 18 + r
    y = dcy + r + 14
    if cls:
        f.lab("", f"**{cls}**", cx, y, w - 24)
        y += 28
    nd = len(desc.split(" / ")) if desc else 0
    f.lab(name, desc, cx, y - (6 if band else 0), w - 20)
    bot = y + 5 + LH_T + nd * LH_D + 14
    if band:
        nb, text = band
        B = bot
        bot = B + 12 + 5 + nb * LH_D + 12
        f.lab("", text, cx, B + 12, w - 24)
    x0 = cx - w / 2
    if dashed:
        f.add([rect(x0, top, w, bot - top, 22, fill=WHITE, stroke="none", sw=0)] + dash_rect(x0, top, w, bot - top, BLUE, 4))
    elif band:
        f.add(banded(x0, top, w, bot, B, PALE if hot else LIGHT, BLUE if hot else NAVY, 5 if hot else 3))
    else:
        f.add(box(x0, top, w, bot - top, hot, grey))
    f.add(disc(cx, dcy, r, kind, hot and not band and not dashed, grey=grey))
    return bot, dcy


def hcard(f: Fig, cx, cy, w, h, kind, cls="", name="", *, hot=False, grey=False, ring=False, dashed=False, desc="", strong=False, small=False):
    """가로 카드: 왼쪽 큰 아이콘 원판, 오른쪽에 클래스와 이름 한 덩어리. ring이면 원판을 비운 클래스 카드(이름만, strong이면 파랗게).
    small이면 클래스와 이름을 작은 글씨 두 줄 라벨 하나로 얹는다(카드가 많은 그림)."""
    x0, x1 = cx - w / 2, cx + w / 2
    r = h / 2 - 14
    dx = x0 + 14 + r
    if dashed:
        f.add([rect(x0, cy - h / 2, w, h, 20, fill=WHITE, stroke="none", sw=0)] + dash_rect(x0, cy - h / 2, w, h, BLUE, 4))
    else:
        f.add(box(x0, cy - h / 2, w, h, hot, grey, r=20))
    f.add(disc(dx, cy, r, kind, hot, ring, grey))
    tx0 = dx + r + 8
    tx, tw = (tx0 + x1) / 2, x1 - tx0 - 6
    nd = len(desc.split(" / ")) if desc else 0
    if small:
        f.lab("", f"**{cls}** / {name}", tx, cy - 27, tw)
    elif cls:
        hgt = 28 + LH_T + nd * LH_D
        y = cy - hgt / 2 - 3
        f.lab("", f"**{cls}**", tx, y, tw)
        f.lab(name, desc, tx, y + 28, tw)
    else:
        hgt = LH_T + nd * LH_D
        f.lab(name, desc, tx, cy - hgt / 2 - 6, tw, strong=strong)
    return x0, x1


def banded(x, top, w, bot, B, band, edge, sw, r=22, fill=WHITE):
    """아래 띠(B~bot)가 있는 상자."""
    return [rect(x, top, w, bot - top, r, fill=fill, stroke="none", sw=0),
            path(f"M {x},{B} L {x + w},{B} L {x + w},{bot - r} A {r} {r} 0 0 1 {x + w - r},{bot} L {x + r},{bot} A {r} {r} 0 0 1 {x},{bot - r} Z",
                 fill=band, stroke="none", sw=0),
            rect(x, top, w, bot - top, r, fill="none", stroke=edge, sw=sw)]


def cells(f: Fig, x, y, w, rows, item_w=118, rh=50, gap=10, hot=(), empty=False):
    """속성 칸: 줄마다 왼쪽 항목 칸(회색, hot이면 하늘색)과 오른쪽 값 칸(흰색, empty면 점선 빈 칸). 돌려주는 값: 끝 y."""
    for i, (item, val) in enumerate(rows):
        ry = y + i * (rh + gap)
        h = i in hot
        f.add([rect(x, ry, item_w, rh, 10, fill=SKY if h else GREY, stroke="none", sw=0)])
        if empty:
            f.add(dash_rect(x + item_w + 10, ry, w - item_w - 10, rh, GREY, 3, 8, 6))
        else:
            f.add([rect(x + item_w + 10, ry, w - item_w - 10, rh, 10, fill=WHITE, stroke=BLUE if h else NAVY, sw=3 if h else 2)])
        f.lab(item, "", x + item_w / 2, ry + rh / 2 - 19, item_w - 6)
        if val:
            f.lab(val, "", x + item_w + 10 + (w - item_w - 10) / 2, ry + rh / 2 - 19, w - item_w - 16)
    return y + len(rows) * (rh + gap) - gap


def harrow(f, x1, x2, y, color=NAVY, label=None, small=True, above=True, dashed=False):
    """가로 화살표와 그 위(또는 아래)의 관계 이름."""
    f.add((dash_arrow if dashed else arrow)([(x1, y), (x2, y)], color))
    if label:
        mid, w = (x1 + x2) / 2, max(abs(x2 - x1) - 12, 130)
        if small:
            f.lab("", label, mid, y - 38 if above else y + 9, w)
        else:
            f.lab(label, "", mid, y - 46 if above else y + 9, w)


def band_rect(y0, y1, color, x0=3, x1=1197, r=24):
    return [rect(x0, y0, x1 - x0, y1 - y0, r, fill=color, stroke="none", sw=0)]


def tri_head(x, y, ang, color=NAVY, size=24):
    """속이 빈 삼각 화살촉(「한 종류다」: 하위 클래스에서 상위 클래스로). (x, y)가 끝점."""
    a1, a2 = ang + math.radians(150), ang - math.radians(150)
    return [poly([(x, y), (x + size * math.cos(a1), y + size * math.sin(a1)), (x + size * math.cos(a2), y + size * math.sin(a2))],
                 fill=WHITE, stroke=color, sw=4)]


def flow(x1, y1, x2, y2, color=SKY, t=12, hw=13, hl=20):
    """속이 찬 넓은 화살표(상속: 상위 클래스가 정한 속성을 하위 클래스가 물려받는 쪽). 관계 화살표(가는 남색 선)와 다른 꼴로 둔다."""
    n = math.hypot(x2 - x1, y2 - y1)
    ux, uy = (x2 - x1) / n, (y2 - y1) / n
    px, py = -uy, ux
    bx, by = x2 - ux * hl, y2 - uy * hl
    return [poly([(x1 + px * t / 2, y1 + py * t / 2), (bx + px * t / 2, by + py * t / 2), (bx + px * hw, by + py * hw), (x2, y2),
                  (bx - px * hw, by - py * hw), (bx - px * t / 2, by - py * t / 2), (x1 - px * t / 2, y1 - py * t / 2)], fill=color)]


# ───────────────────────── 1단원(4~20장) ─────────────────────────

def f05():
    """5장: 위 띠는 클래스(관계 그림에서 원마다 붙인 종류), 아래 띠는 인스턴스(원 하나하나). 같은 가로 자리를 점선으로 잇는다.
    맨 아래 띠는 어디까지를 인스턴스 하나로 셀지 정하는 기준(14장이 받는다)."""
    f = Fig("카드_관계그림_두띠.svg")
    xs, ky = (390, 700, 1010), 72
    f.add(band_rect(4, 146, PALE) + band_rect(160, 408, LIGHT) + band_rect(422, 506, WHITE))
    f.add([rect(3, 422, 1194, 84, 24, fill=WHITE, stroke=BLUE, sw=3)])
    f.lab("클래스", "Class / 같은 성질의 대상을 / 묶은 갈래", 120, ky - 54, 210)
    f.lab("인스턴스", "Instance / 클래스에 속하는 / 실제 개별 대상", 120, 284 - 54, 210)
    top, r = 186, 50
    for x in xs:
        f.add(dash_line(x, ky + 46, x, top - 8, GREY, 3.5, 8, 6))
    for x, kind, cls in zip(xs, ("none",) * 3, ("설비", "부품", "센서")):
        hcard(f, x, ky, 200, 80, kind, name=cls, ring=True, strong=True)
    dcy = top + 18 + r
    for (a, b), rel in zip(((0, 1), (1, 2)), ("가진다", "감시된다")):
        harrow(f, xs[a] + 110, xs[b] - 110, ky, label=rel)
        harrow(f, xs[a] + 105, xs[b] - 105, dcy, label=rel)
    for x, kind, nm in zip(xs, ("equip", "cooler", "sensor"), ("1호기", "오일 쿨러", "유온 센서")):
        vcard(f, x, top, 190, r, kind, "", nm)
    f.lab("무엇을 인스턴스 하나로 셀지는 그래프가 답할 질문이 정한다", "", 600, 464 - 19, 1100)
    return f


def f06():
    """6장: 설비 한 대(1호기)에 딸린 대상을 네 클래스의 인스턴스로. 구성 요소와 부품 카드만 파랗게 하고, 아래 띠에 그 뜻을 둔다.
    쓴다 화살표는 유온 센서 카드 위로 돌아 쿨러 코어에 닿는다. 맨 아래 띠가 앞에서 「부품」이라 부른 것과의 이음새이고,
    1회차에서 배운 원리(다루려는 일이 넓어지면 종류를 더한다)로 받는다."""
    f = Fig("카드_설비한대_네클래스.svg")
    top, r = 96, 54
    spec = [(90, 160, "equip", "설비", "1호기", None), (417, 240, "cooler", "구성 요소", "오일 쿨러", (2, "설비를 이루는 / 기계 하나하나")),
            (743, 160, "sensor", "센서", "유온 센서", None), (1070, 240, "core", "부품", "쿨러 코어", (2, "구성 요소 안에서 / 닳으면 갈아 끼우는 것"))]
    bots = []
    for cx, w, kind, cls, nm, band in spec:
        b, dcy = vcard(f, cx, top, w, r, kind, cls, nm, hot=band is not None, band=band)
        bots.append(b)
    edge = lambda i, s: spec[i][0] + s * (spec[i][1] / 2 + 10)
    harrow(f, edge(0, 1), edge(1, -1), dcy, label="가진다", small=False)
    harrow(f, edge(1, 1), edge(2, -1), dcy, label="감시된다", small=False)
    ry = 46
    x1, x3 = spec[1][0], spec[3][0]
    f.add(arrow([(x1, top - 8), (x1, ry), (x3, ry), (x3, top - 8)], NAVY))
    f.lab("쓴다", "", (spec[2][0] + x3) / 2 + 20, ry - 46, 90)
    yb = max(bots) + 18
    f.add([rect(3, yb, 1194, FH - 3 - yb, 22, fill=LIGHT, stroke="none", sw=0)])
    f.lab("다루려는 일이 넓어지면 종류를 더한다",
          "앞에서 부품이라 부른 오일 쿨러 · 쿨러 팬 · 주 펌프는 **구성 요소**(관계 그림에서 붙인 Component), / "
          "그 안에서 닳으면 갈아 끼우는 쿨러 코어 · 팬 베어링은 **부품**으로 나눠, 갈아 끼울 것과 그 품번을 따로 묻는다",
          600, (yb + FH - 3) / 2 - 41, 1150)
    return f


COLS = (200, 600, 1000)


def f07():
    """7장: 같은 기종 설비 세 대가 저마다 「오일 쿨러」를 가진다. 이름만 적힌 정비 기록은 셋 가운데 어느 것인지 가리키지 못한다(회색 점선 갈래)."""
    f = Fig("카드_같은이름_세쿨러.svg")
    for x, nm in zip(COLS, ("1호기", "2호기", "3호기")):
        hcard(f, x, 52, 240, 92, "equip", "설비", nm)
        f.add(arrow([(x, 102), (x, 146)], NAVY))
        f.lab("가진다", "", x + 66, 103, 120)
        vcard(f, x, 152, 240, 46, "cooler", "구성 요소", "오일 쿨러")
    bus, rt = 390, 412
    f.add(dash_line(600, rt - 6, 600, bus, GREY, 3.5, 8, 6) + dash_line(200, bus, 1000, bus, GREY, 3.5, 8, 6))
    for x in COLS:
        f.add(dash_arrow([(x, bus), (x, 352)], GREY, 3.5, 13, 8, 6))
    hcard(f, 600, 459, 400, 90, "doc", name="정비 기록", desc="오일 쿨러 세척")
    f.lab("어느 오일 쿨러의 기록인가", "", 1000, 440, 300)
    return f


def f08():
    """8장: 7장과 같은 자리에 식별자를 더한다. 설비와 오일 쿨러마다 식별자가 달라, 식별자를 적은 기록은 하나(2호기의 오일 쿨러)만 가리킨다.
    같은 대상을 달리 부르는 다른 이름은 이름 쪽에 적는다."""
    f = Fig("카드_식별자_세쿨러.svg")
    for i, (x, nm) in enumerate(zip(COLS, ("1호기", "2호기", "3호기"))):
        hcard(f, x, 56, 250, 104, "equip", "설비", nm, desc=f"식별자 EQ-0{i + 1}")
        f.add(arrow([(x, 112), (x, 148)], NAVY))
        f.lab("가진다", "", x + 66, 112, 120)
        vcard(f, x, 152, 270, 42, "cooler", "구성 요소", "오일 쿨러", hot=i == 1,
              desc=f"식별자 **EQ-0{i + 1}-COOLER** / 다른 이름 쿨러 · 열교환기")
    f.add(arrow([(600, 420), (600, 396)], BLUE, sw=6, size=17))
    hcard(f, 600, 464, 400, 84, "doc", name="정비 기록", desc="**EQ-02-COOLER** 세척", hot=True)
    f.lab("다른 이름", "같은 대상을 달리 부르는 이름 / 이름 쪽에 두고 식별자로 쓰지 않는다", 1000, 428, 330)
    return f


def f09():
    """9장: 왼쪽 센서 클래스는 항목(속성)만 정하고 값 칸은 비어 있다. 오른쪽 인스턴스(유온 센서)는 같은 항목에 값을 채운다.
    값은 노드 안 칸에 적힌다(노드가 되지 않는다)."""
    f = Fig("카드_속성값_센서.svg")
    L, R, w, top = 40, 700, 460, 14
    rows_top, rh, gap = 236, 56, 12
    bot = rows_top + 3 * (rh + gap) - gap + 22
    f.add([rect(L, top, w, bot - top, 22, fill=WHITE, stroke=NAVY, sw=3), rect(R, top, w, bot - top, 22, fill=WHITE, stroke=BLUE, sw=5)])
    f.add([circle(L + w / 2, top + 18 + 52, 52, fill=WHITE, stroke=NAVY, sw=3)])
    f.lab("센서", "", L + w / 2, top + 18 + 104 + 18, w - 40, strong=True)
    f.add(disc(R + w / 2, top + 18 + 52, 52, "sensor"))
    f.lab("", "**센서**", R + w / 2, top + 18 + 104 + 12, w - 40)
    f.lab("유온 센서", "", R + w / 2, top + 18 + 104 + 40, w - 40)
    rows = [("식별자", "EQ-02-TEMP"), ("단위", "℃"), ("측정 범위", "0~120 ℃")]
    cells(f, L + 22, rows_top, w - 44, [(a, "") for a, _ in rows], item_w=140, rh=rh, gap=gap, empty=True)
    cells(f, R + 22, rows_top, w - 44, rows, item_w=140, rh=rh, gap=gap, hot=(0, 1, 2))
    mid = (rows_top + bot - 22) / 2
    f.add(arrow([(L + w + 18, mid), (R - 18, mid)], BLUE, sw=6, size=19))
    f.lab("인스턴스마다", "속성값을 채운다", (L + w + R) / 2, mid - 76, 200)
    f.lab("", "클래스는 항목만 정한다", L + w / 2, bot + 12, w)
    f.lab("", "값은 노드 안 칸에 적힌다", R + w / 2, bot + 12, w)
    return f


def side_card(f: Fig, x0, top, w, kind, cls, name, rows, *, grey=False, hot_rows=(), item_w=136):
    """10 · 11장의 인스턴스 카드: 위에 아이콘 원판과 클래스 · 이름, 아래에 속성 칸. 돌려주는 값: (카드 아래 y, 칸 줄의 가운데 y 목록)."""
    r, rh, gap = 44, 50, 10
    dcy = top + 18 + r
    rows_top = dcy + r + 82
    bot = rows_top + len(rows) * (rh + gap) - gap + 16
    f.add([rect(x0, top, w, bot - top, 22, fill=LIGHT if grey else WHITE, stroke=GREY if grey else NAVY, sw=3)])
    f.add(disc(x0 + w / 2, dcy, r, kind, grey=grey))
    f.lab("", f"**{cls}**", x0 + w / 2, dcy + r + 12, w - 40)
    f.lab(name, "", x0 + w / 2, dcy + r + 40, w - 40)
    cells(f, x0 + 20, rows_top, w - 40, rows, item_w=item_w, rh=rh, gap=gap, hot=hot_rows)
    return bot, [rows_top + i * (rh + gap) + rh / 2 for i in range(len(rows))]


QUESTION = "이 오일 쿨러를 재는 센서의 단위"


def f10():
    """10장: 오일 쿨러의 칸에 센서 이름을 글자로 적었다. 물음(이 쿨러를 재는 센서의 단위)은 쿨러까지 와서 그 글자에서 멈추고,
    실제 센서 노드(회색)의 단위 칸으로 건너갈 길이 없다."""
    f = Fig("카드_글자센서_막힘.svg")
    f.add([rect(3, 4, 560, 64, 18, fill=WHITE, stroke=NAVY, sw=3)])
    f.lab("물음", QUESTION, 283, 6, 520)
    cx0, cw, top = 40, 480, 90
    bot, ys = side_card(f, cx0, top, cw, "cooler", "구성 요소", "오일 쿨러",
                        [("식별자", "EQ-02-COOLER"), ("센서", "유온 센서")], hot_rows=(1,))
    f.add(arrow([(150, 72), (150, top - 6)], BLUE, sw=6, size=17))
    sx0, sw_ = 790, 400
    side_card(f, sx0, top, sw_, "sensor", "센서", "유온 센서", [("식별자", "EQ-02-TEMP"), ("단위", "℃")], grey=True)
    y = ys[1]
    f.add(dash_line(cx0 + cw + 10, y, 652, y, GREY, 4, 9, 7) + dash_line(728, y, sx0 - 12, y, GREY, 4, 9, 7))
    f.add([circle(690, y, 30, fill=WHITE, stroke=NAVY, sw=4), line(677, y - 13, 703, y + 13, stroke=NAVY, sw=6), line(703, y - 13, 677, y + 13, stroke=NAVY, sw=6)])
    f.lab("건너갈 길이 없다", "칸에 적힌 것은 / 글자일 뿐이다", 690, y - 30 - 12 - 76, 230)
    sbot = top + 18 + 44 + 44 + 82 + 2 * 60 - 10 + 16
    ab = sbot + 20
    f.add([rect(840, ab + 2, 300, FH - 6 - ab, 18, fill=LIGHT, stroke="none", sw=0)] + dash_rect(840, ab + 2, 300, FH - 6 - ab, GREY, 4))
    f.lab("찾은 답", "찾지 못한다", 990, ab + 2 + (FH - 6 - ab) / 2 - 31, 280)
    return f


def f11():
    """11장: 같은 오일 쿨러에서 센서 칸을 지우고 감시된다 화살표로 유온 센서 노드에 잇는다. 물음이 화살표를 건너 단위 칸(℃)에 닿는다.
    왼쪽 칸은 데이터 속성, 화살표는 객체 간 관계."""
    f = Fig("카드_데이터속성_객체간관계.svg")
    f.add([rect(3, 4, 560, 64, 18, fill=WHITE, stroke=NAVY, sw=3)])
    f.lab("물음", QUESTION, 283, 6, 520)
    cx0, cw, top = 40, 480, 90
    bot, ys = side_card(f, cx0, top, cw, "cooler", "구성 요소", "오일 쿨러", [("식별자", "EQ-02-COOLER")], hot_rows=(0,))
    f.add(arrow([(150, 72), (150, top - 6)], BLUE, sw=6, size=17))
    sx0, sw_ = 790, 400
    sbot, sys_ = side_card(f, sx0, top, sw_, "sensor", "센서", "유온 센서", [("식별자", "EQ-02-TEMP"), ("단위", "℃")], hot_rows=(1,))
    ay = top + 18 + 44
    harrow(f, cx0 + cw + 12, sx0 - 12, ay, BLUE, label="감시된다", small=False)
    f.lab("객체 간 관계", "Object Property / 다른 인스턴스를 가리킨다", 655, ay + 24, 250)
    f.lab("데이터 속성", "Data Property · 값을 담는다", cx0 + cw / 2, bot + 10, cw)
    ab = sbot + 20
    f.add(arrow([(990, sbot + 2), (990, ab)], BLUE, sw=6, size=15))
    f.add([rect(840, ab + 2, 300, FH - 6 - ab, 18, fill=PALE, stroke=BLUE, sw=4)])
    f.lab("찾은 답", "℃", 990, ab + 2 + (FH - 6 - ab) / 2 - 31, 280)
    return f


def f12():
    """12장: 위 띠는 클래스 사이에 한 번 정한 관계 유형(구성 요소 → 감시된다 → 센서), 아래 띠는 세 설비의 오일 쿨러와 유온 센서가
    저마다 같은 유형의 관계로 이어진 모습. 맨 아래 줄은 1회차에서 푼 까닭(이름이 갈리면 컴퓨터가 놓친다)을 한 마디로만 받는다."""
    f = Fig("카드_관계유형_세설비.svg")
    xa, xb, ky = 520, 940, 62
    f.add(band_rect(4, 120, PALE) + band_rect(132, 432, LIGHT))
    f.lab("관계 유형", "클래스 사이에 / 이름과 방향을 한 번 정한다", 145, ky - 46, 250)
    f.lab("인스턴스 사이의 관계", "모두 같은 유형을 따른다", 145, 282 - 35, 250)
    for x in (xa, xb):
        f.add(dash_line(x, ky + 40, x, 140, GREY, 3.5, 8, 6))
    hcard(f, xa, ky, 230, 76, "none", name="구성 요소", ring=True, strong=True)
    hcard(f, xb, ky, 230, 76, "none", name="센서", ring=True, strong=True)
    harrow(f, xa + 125, xb - 125, ky, label="감시된다")
    for i, cy in enumerate((182, 282, 382)):
        hcard(f, xa, cy, 270, 84, "cooler", name="오일 쿨러", desc=f"EQ-0{i + 1}-COOLER")
        hcard(f, xb, cy, 270, 84, "sensor", name="유온 센서", desc=f"EQ-0{i + 1}-TEMP")
        harrow(f, xa + 145, xb - 145, cy, label="감시된다")
    f.add([rect(3, 446, 1194, 60, 22, fill=PALE, stroke="none", sw=0)])
    f.lab("한 번 정해 두면 적는 사람마다 이름이 갈리지 않아, 세 설비의 연결을 한 번에 모아 묻는다", "", 600, 476 - 19, 1150)
    return f


def f13():
    """13장: 표기 셋을 줄 하나씩. 줄마다 왼쪽에 표기와 그 관계, 오른쪽에 인스턴스 카드와 화살표. 화살표를 세면 표기와 같다:
    1:1은 한 쌍, 1:N은 주 펌프 하나에 센서 둘, N:M은 공급사 하나가 부품 둘에, 부품 하나에 공급사 둘.
    1:1 줄에는 많아야 하나를 넘는 연결(2호기를 같은 자리에 또 잇기) 하나를 ✕로 보인다(10장의 ✕ 꼴). 맨 아래 줄은 많아야 · 적어도."""
    f = Fig("카드_카디널리티_세표기.svg")
    rows = [(4, 150), (158, 306), (314, 462)]
    for y0, y1 in rows:
        f.add([rect(3, y0, 1194, y1 - y0, 20, fill=LIGHT, stroke="none", sw=0)])
    heads = [("1:1", "설비 → 놓인다 → 설치 위치 / 양쪽 모두 많아야 하나"),
             ("1:N", "구성 요소 → 감시된다 → 센서 / 구성 요소 하나에 센서 여럿, / 센서 하나에 구성 요소 하나"),
             ("N:M", "공급사 → 공급한다 → 부품 / 양쪽 모두 여럿")]
    for (y0, y1), (t, d) in zip(rows, heads):
        nd = len(d.split(" / "))
        cy = (y0 + y1) / 2
        f.lab(t, d, 175, cy - (LH_T + nd * LH_D) / 2 - 6, 330, strong=True)
    LX, RX, W, H = 520, 960, 260, 64
    a0, a1 = LX + W / 2 + 10, RX - W / 2 - 10

    def node(x, y, kind, cls, nm, **kw):
        hcard(f, x, y, W, H, kind, cls, nm, small=True, **kw)
    # 1:1과 많아야를 넘는 연결 하나
    node(LX, 42, "equip", "설비", "1호기"); node(RX, 42, "loc", "설치 위치", "1번 자리")
    f.add(arrow([(a0, 42), (a1, 42)]))
    node(LX, 112, "equip", "설비", "2호기", grey=True)
    xs, ys_, xe, ye = a0, 108, a1, 58
    xm, ym = (xs + xe) / 2, (ys_ + ye) / 2
    f.add(dash_arrow([(xs, ys_), (xe, ye)], GREY, 4, 14, 9, 7))
    f.add([circle(xm, ym, 19, fill=WHITE, stroke=NAVY, sw=4), line(xm - 8, ym - 8, xm + 8, ym + 8, stroke=NAVY, sw=5),
           line(xm + 8, ym - 8, xm - 8, ym + 8, stroke=NAVY, sw=5)])
    f.lab("", "많아야 하나를 넘는다", xm + 20, ym + 24, 200)
    # 1:N
    node(LX, 232, "pump", "구성 요소", "주 펌프")
    node(RX, 197, "sensor", "센서", "토출 압력 센서"); node(RX, 267, "sensor", "센서", "유량 센서")
    f.add(arrow([(a0, 224), (a1, 201)]) + arrow([(a0, 240), (a1, 263)]))
    # N:M
    node(LX, 353, "supplier", "공급사", "공급사 1"); node(LX, 423, "supplier", "공급사", "공급사 2")
    node(RX, 353, "core", "부품", "쿨러 코어"); node(RX, 423, "bearing", "부품", "팬 베어링")
    f.add(arrow([(a0, 349), (a1, 349)]) + arrow([(a0, 361), (a1, 413)]) + arrow([(a0, 427), (a1, 427)]))
    f.lab("1:1 · 1:N · N:M은 많아야를 적고, 적어도 몇 개(하나 이상)는 표기 옆에 함께 적는다", "", 600, 488 - 19, 1150)
    return f


XE, XC, XP = 150, 560, 1000


def class_band(f: Fig, notes=True, bot=116, ky=42):
    """14 · 20장 위 띠: 클래스 셋(설비 · 구성 요소 · 부품)과 관계 유형 둘. notes면 관계 이름 아래에 카디널리티를 적는다."""
    f.add(band_rect(4, bot, PALE))
    for x, nm in ((XE, "설비"), (XC, "구성 요소"), (XP, "부품")):
        hcard(f, x, ky, 210, 64, "none", name=nm, ring=True, strong=True)
    f.add(arrow([(XE + 115, ky), (XC - 115, ky)]) + arrow([(XC + 115, ky), (XP - 115, ky)]))
    f.lab("가진다", "**1:N**" if notes else "", (XE + XC) / 2, ky + 10, 160)
    f.lab("쓴다", "**N:M**" if notes else "", (XC + XP) / 2, ky + 10, 160)


def f14():
    """14장: 오일 쿨러는 설비마다 하나씩(정비 이력을 묻는다), 쿨러 코어는 품번마다 하나(주문할 부품을 묻는다).
    화살표를 세면 위 띠의 표기와 같다: 가진다 1:N — 오일 쿨러마다 설비는 하나, 3호기는 오일 쿨러와 쿨러 팬(회색 갈래) 둘을 가진다.
    쓴다 N:M — 품번 하나(쿨러 코어 CC-2040)를 오일 쿨러 셋이 쓰고, 3호기의 오일 쿨러는 쿨러 가스켓(회색)도 쓴다."""
    f = Fig("카드_하나로세기.svg")
    class_band(f)
    R, h = (154, 224, 294), 62
    for y, nm in zip(R, ("1호기", "2호기", "3호기")):
        hcard(f, XE, y, 200, h, "equip", name=nm)
        hcard(f, XC, y, 220, h, "cooler", name="오일 쿨러")
        f.add(arrow([(XE + 110, y), (XC - 120, y)]))
    fy = 364
    hcard(f, XC, fy, 220, h, "fan", name="쿨러 팬", grey=True)
    f.add(arrow([(200, R[2] + h / 2 + 2), (200, fy), (XC - 120, fy)], GREY))
    cy, ch, kw = 206, 104, 250
    hcard(f, XP, cy, kw, ch, "core", "부품", "쿨러 코어", desc="품번 CC-2040", hot=True)
    gy = 330
    hcard(f, XP, gy, kw, 66, "gasket", name="쿨러 가스켓", grey=True)
    ex = XP - kw / 2 - 10
    for i, y in enumerate(R):
        sy = y - 6 if i == 2 else y
        f.add(arrow([(XC + 120, sy), (ex, cy + (y - cy) * 0.3)]))
    f.add(arrow([(XC + 120, R[2] + 8), (ex, gy)], GREY))
    f.add([rect(230, 410, 560, 96, 20, fill=WHITE, stroke=NAVY, sw=3), rect(810, 410, 387, 96, 20, fill=PALE, stroke=BLUE, sw=4)])
    f.lab("설비마다 하나씩 센다", "2호기 오일 쿨러의 정비 이력을 묻는다", 510, 458 - 30, 540)
    f.lab("품번마다 하나로 센다", "CC-2040 하나를 오일 쿨러 셋이 쓴다 / 쿨러마다 든 실물은 따로 세지 않는다", 1003, 458 - 41, 370)
    return f


def prop_class(f: Fig, cx, top, w, name, common, own, hot=False, h_head=84, r=28):
    """16 · 17장의 클래스 카드: 테두리 원(클래스) + 이름, 그 아래 속성 목록 칸. common은 강조(파랑)로 적는 공통 속성 줄.
    own은 「 / 」로 줄을 나눌 수 있다. 돌려주는 값: 카드 아래 y."""
    lines = (common.split(" / ") if common else []) + (own.split(" / ") if own else [])
    bh = 12 + 5 + len(lines) * LH_D + 10
    bot = top + h_head + bh + 12
    x0 = cx - w / 2
    f.add(box(x0, top, w, bot - top, hot))
    f.add([circle(x0 + 16 + r, top + h_head / 2 + 2, r, fill=WHITE, stroke=NAVY, sw=3)])
    tx0 = x0 + 16 + 2 * r + 10
    f.lab(name, "", (tx0 + x0 + w) / 2, top + h_head / 2 + 2 - 19, x0 + w - tx0 - 10, strong=True)
    f.add([rect(x0 + 14, top + h_head, w - 28, bh, 12, fill=PALE if hot else LIGHT, stroke="none", sw=0)])
    desc = " / ".join(([f"**{c}**" for c in common.split(" / ")] if common else []) + (own.split(" / ") if own else []))
    f.lab("", desc, cx, top + h_head + 12 - 5, w - 40)
    return bot


def f16():
    """16장: 펌프 · 쿨러 · 팬에만 있는 속성을 둘 곳. 왼쪽은 구성 요소 하나에 다 두어 오일 쿨러에도 빈 칸이 생기는 모습,
    오른쪽은 클래스 셋으로 나눠 공통 속성(파랑)을 세 번 적고 「모든 구성 요소」를 세 번 따로 묻는 모습."""
    f = Fig("카드_자기속성_세클래스.svg")
    f.add([rect(3, 4, 352, 502, 22, fill=LIGHT, stroke="none", sw=0), rect(370, 4, 827, 502, 22, fill=LIGHT, stroke="none", sw=0)])
    f.lab("한 클래스에 모두 두면", "", 179, 22, 330)
    f.lab("클래스를 따로 나누면", "", 783, 22, 600)
    top = 92
    b = prop_class(f, 179, top, 316, "구성 요소", "", "식별자 · 이름 · 다른 이름 / 토출 유량 · 냉각 용량 · 회전수")
    for cx, nm, own in ((520, "펌프", "토출 유량"), (783, "쿨러", "냉각 용량"), (1046, "팬", "회전수")):
        bb = prop_class(f, cx, top, 250, nm, "식별자 · 이름 / 다른 이름", own)
    yb = max(b, bb) + 34
    f.add([rect(26, yb, 306, 130, 16, fill=WHITE, stroke=GREY, sw=3), rect(396, yb, 775, 130, 16, fill=WHITE, stroke=GREY, sw=3)])
    f.lab("오일 쿨러에도", "토출 유량 · 회전수 칸이 / 빈 채로 붙는다", 179, yb + 65 - 41, 280)
    f.lab("같은 속성을 클래스마다 거듭 적는다", "모든 구성 요소를 찾으려면 / 세 클래스를 따로 묻는다", 783, yb + 65 - 41, 740)
    for cx in (520, 783, 1046):
        f.add(arrow([(cx, yb - 26), (cx, yb - 4)], GREY, sw=4, size=12))
    f.add(arrow([(179, yb - 26), (179, yb - 4)], GREY, sw=4, size=12))
    return f


def f17():
    """17장: 공통 속성은 상위 클래스(구성 요소)에 한 번, 하위 클래스(펌프 · 쿨러 · 팬)는 자기 속성만. 상속은 속이 빈 삼각 화살촉으로
    하위에서 상위로 긋는다. 맨 아래 2호기의 오일 쿨러는 쿨러의 인스턴스이고, 그래서 구성 요소의 인스턴스이기도 하다."""
    f = Fig("카드_상속_계층.svg")
    sb = prop_class(f, 600, 6, 400, "구성 요소", "식별자 · 이름 · 다른 이름", "", hot=True, h_head=78)
    f.lab("상위 클래스", "Superclass", 210, (6 + sb) / 2 - 30, 260)
    bus, stop = sb + 56, sb + 80
    f.add(tri_head(600, sb + 4, -math.pi / 2, NAVY, 24) + [line(600, sb + 26, 600, bus, stroke=NAVY, sw=4)])
    f.add([line(200, bus, 1000, bus, stroke=NAVY, sw=4)])
    for x in (200, 600, 1000):
        f.add([line(x, bus, x, stop, stroke=NAVY, sw=4)])
    f.lab("상속(Inheritance)", "", 1010, bus - 48, 260)
    f.lab("하위 클래스", "Subclass", 210, bus - 66, 260)
    for cx, nm, own in ((200, "펌프", "토출 유량"), (600, "쿨러", "냉각 용량"), (1000, "팬", "회전수")):
        b2 = prop_class(f, cx, stop, 300, nm, "", own, h_head=78)
    it = b2 + 44
    f.add(dash_arrow([(600, it - 4), (600, b2 + 8)], BLUE, 4.5, 16, 9, 7))
    f.lab("속한다", "", 662, b2 + 4, 90)
    hcard(f, 600, it + (FH - 4 - it) / 2, 300, FH - 4 - it, "cooler", "쿨러", "오일 쿨러", hot=True)
    f.lab("쿨러이면서 구성 요소", "하위 클래스의 인스턴스는 / 상위 클래스의 인스턴스이기도 하다", 975, it, 400)
    f.lab("클래스 계층", "Class Hierarchy / 클래스가 클래스 아래로 / 이어진 모양", 200, b2 + 22, 300)
    return f


def f18():
    """18장: 위 띠(클래스)에 설비 → 가진다 → 구성 요소(관계 유형)와 쿨러 ▷ 구성 요소(상속), 아래 띠(인스턴스)에 2호기 → 가진다 → 오일 쿨러.
    오일 쿨러에서 쿨러로 점선 「속한다」 하나를 올린다. ① 한 종류다 = 상속, ② 속한다 = 인스턴스, ③ 일부다 = 관계(가진다)."""
    f = Fig("카드_세연결_가르기.svg")
    XE, XC, XK, ky, iy = 170, 600, 1030, 92, 410
    f.add(band_rect(4, 182, PALE) + band_rect(196, 506, LIGHT))
    f.lab("", "**클래스**", 60, 12, 100)
    f.lab("", "**인스턴스**", 64, 204, 110)
    for x, nm in ((XE, "설비"), (XC, "구성 요소"), (XK, "쿨러")):
        hcard(f, x, ky, 230, 80, "none", name=nm, ring=True, strong=True)
    harrow(f, XE + 125, XC - 125, ky, label="가진다")
    f.add([line(XK - 125, ky, XC + 150, ky, stroke=NAVY, sw=4)] + tri_head(XC + 127, ky, math.pi, NAVY, 24))
    f.lab("① 한 종류다", "상속", (XC + XK) / 2 + 12, ky - 72, 200)
    for x, kind, nm in ((XE, "equip", "2호기"), (XK, "cooler", "오일 쿨러")):
        hcard(f, x, iy, 250, 92, kind, name=nm, hot=x == XK)
    f.add(dash_arrow([(XK, iy - 52), (XK, ky + 48)], BLUE, 4.5, 16, 9, 7))
    f.lab("② 속한다", "인스턴스", XK + 66, 232, 130)
    harrow(f, XE + 135, XK - 135, iy, BLUE, label=None)
    f.lab("③ 가진다", "일부다 · 관계", (XE + XK) / 2, iy - 70, 220)
    return f


def f19():
    """19장: 물음 「2호기 오일 쿨러에 갈아 끼울 부품의 품번」을 관계로 따라간다. ① 2호기가 가진 구성 요소 가운데 오일 쿨러로,
    ② 오일 쿨러가 쓰는 부품 쿨러 코어로, ③ 그 부품의 품번 칸을 읽어 답에 닿는다. 가지 않은 갈래(쿨러 팬 · 주 펌프)는 회색."""
    f = Fig("카드_품번_따라가기.svg", dy=12)
    f.add([rect(3, 4, 640, 66, 18, fill=WHITE, stroke=NAVY, sw=3), rect(840, 4, 357, 66, 18, fill=PALE, stroke=BLUE, sw=4)])
    f.lab("물음", "2호기 오일 쿨러에 갈아 끼울 부품의 품번", 323, 7, 600)
    f.lab("찾은 답", "품번 **CC-2040**", 1018, 7, 330)
    ry = 196
    hcard(f, 130, ry, 230, 96, "equip", "설비", "2호기", hot=True)
    f.add(arrow([(130, 74), (130, ry - 54)], BLUE, sw=6, size=17))
    hcard(f, 500, ry, 250, 96, "cooler", "구성 요소", "오일 쿨러", hot=True)
    harrow(f, 250, 370, ry, BLUE, label="① 가진다", small=False)
    hcard(f, 500, 330, 250, 80, "fan", "구성 요소", "쿨러 팬", grey=True)
    hcard(f, 500, 440, 250, 80, "pump", "구성 요소", "주 펌프", grey=True)
    f.add(arrow([(200, ry + 52), (200, 330), (370, 330)], GREY) + arrow([(200, 330), (200, 440), (370, 440)], GREY))
    kx0, kw, ktop, kB, kbot = 850, 330, 132, 244, 330
    f.add(banded(kx0, ktop, kw, kbot, kB, PALE, BLUE, 5))
    r = 40
    f.add(disc(kx0 + 16 + r, (ktop + kB) / 2, r, "core"))
    tx0 = kx0 + 16 + 2 * r + 8
    tx, tw = (tx0 + kx0 + kw) / 2, kx0 + kw - tx0 - 6
    f.lab("", "**부품**", tx, (ktop + kB) / 2 - 33, tw)
    f.lab("쿨러 코어", "", tx, (ktop + kB) / 2 - 5, tw)
    cells(f, kx0 + 16, kB + 14, kw - 32, [("③ 품번", "CC-2040")], item_w=124, rh=58, hot=(0,))
    harrow(f, 630, kx0 - 12, ry, BLUE, label="② 쓴다", small=False)
    f.add(arrow([(1150, ktop - 6), (1150, 76)], BLUE, sw=6, size=17))
    return f


def f20():
    """20장: 14장과 같은 띠(클래스 셋 · 관계 유형 둘, 바꾸지 않는다) 아래에 1~3호기와 저마다의 오일 쿨러, 그리고 새로 더한 4호기와
    그 오일 쿨러(식별자를 적은 파란 점선 카드)를 둔다. 새 오일 쿨러는 있던 품번 노드(쿨러 코어 CC-2040)에 잇는다.
    「있으면」의 몫이 먼저 보이게 카디널리티 표기와 회색 갈래는 14장에만 두고 여기서는 그리지 않는다."""
    f = Fig("카드_설비늘기.svg")
    class_band(f, notes=False, bot=100)
    R = (146, 214, 282, 352)
    for i, (y, nm) in enumerate(zip(R, ("1호기", "2호기", "3호기", "4호기"))):
        new = i == 3
        hh = 66 if new else 60
        hcard(f, XE, y, 200, hh, "equip", name=nm, dashed=new, desc="EQ-04" if new else "")
        hcard(f, XC, y, 220, hh, "cooler", name="오일 쿨러", dashed=new, desc="EQ-04-COOLER" if new else "")
        f.add(arrow([(XE + 110, y), (XC - 120, y)], BLUE if new else NAVY))
    cy, kw = 249, 250
    hcard(f, XP, cy, kw, 104, "core", "부품", "쿨러 코어", desc="품번 CC-2040", hot=True)
    ex = XP - kw / 2 - 10
    for i, y in enumerate(R):
        new = i == 3
        f.add((dash_arrow if new else arrow)([(XC + 120, y), (ex, cy + (y - cy) * 0.3)], BLUE if new else NAVY))
    f.add([rect(3, 410, 640, 96, 20, fill=WHITE, stroke=BLUE, sw=4)])
    f.lab("4호기 오일 쿨러에 갈아 끼울 부품의 품번", "가진다 → 쓴다 → 품번, 같은 길로 CC-2040", 323, 458 - 30, 620)
    f.add([rect(660, 410, 537, 96, 20, fill=PALE, stroke="none", sw=0)])
    f.lab("더한 것은 식별자를 붙인 인스턴스 둘", "클래스 · 관계 유형 · 카디널리티는 바꾸지 않는다", 928, 458 - 30, 520)
    return f


# ───────────────────────── 2단원(21~34장) ─────────────────────────

def check_badge(cx, cy, r=20):
    """받아들여진 것: 하늘색 원과 체크."""
    return [circle(cx, cy, r, fill=SKY, stroke=NAVY, sw=3.5),
            path(f"M {cx - r * 0.45},{cy + 1} L {cx - r * 0.1},{cy + r * 0.38} L {cx + r * 0.5},{cy - r * 0.38}", stroke=NAVY, sw=5)]


def cross_badge(cx, cy, r=20):
    """걸린 것: 흰 원과 ✕(10 · 13장과 같은 꼴)."""
    d = r * 0.42
    return [circle(cx, cy, r, fill=WHITE, stroke=NAVY, sw=4),
            line(cx - d, cy - d, cx + d, cy + d, stroke=NAVY, sw=5), line(cx + d, cy - d, cx - d, cy + d, stroke=NAVY, sw=5)]


def f22():
    """22장: 세 시스템이 클래스 · 관계 이름은 같게(오일 쿨러 → 쓴다 → 쿨러 코어) 적었지만, 같은 대상을 가리키는 값(품번 표기) ·
    값의 꼴(교체 주기) · 빠진 값(품번 빈칸) · 관계 방향이 갈린다. 맨 아래 물음은 오일 쿨러 셋 가운데 하나만 찾는다."""
    f = Fig("카드_의미불일치_세시스템.svg")
    spec = [("설비 대장", "품번 CC-2040 / 교체 주기 12", "견줄 기준으로 둔 기록", False),
            ("부품 목록", "품번 **cc2040** / 교체 주기 **1년**", "**같은 대상을 가리키는 값**과 / **값의 꼴**이 다르다", False),
            ("정비 기록", "품번 **(빈칸)** / 교체 주기 12", "**관계 방향**이 반대이고 / 품번이 **빠졌다**", True)]
    for i, (cx, (sysname, core, cap, rev)) in enumerate(zip((200, 600, 1000), spec)):
        f.add([rect(cx - 188, 4, 376, 404, 22, fill=LIGHT, stroke="none", sw=0)])
        hcard(f, cx, 44, 260, 64, "doc", name=sysname)
        hcard(f, cx, 140, 280, 80, "cooler", name="오일 쿨러", desc=f"EQ-0{i + 1}-COOLER")
        y0, y1 = 182, 236
        f.add(arrow([(cx, y1), (cx, y0 + 4)] if rev else [(cx, y0), (cx, y1 - 4)], BLUE if rev else NAVY))
        f.lab("쓴다", "", cx + 58, (y0 + y1) / 2 - 19, 90)
        hcard(f, cx, 290, 280, 104, "core", name="쿨러 코어", desc=core)
        f.lab("", cap, cx, 352, 350)
    f.add([rect(3, 420, 1194, 86, 22, fill=WHITE, stroke=BLUE, sw=3)])
    f.lab("물음 「CC-2040을 쓰는 구성 요소는」", "오일 쿨러 셋 가운데 품번과 방향이 맞게 적힌 하나만 나온다", 600, 463 - 30, 1100)
    return f


def f23():
    """23장: 위 띠는 온톨로지 스키마(클래스 · 속성 · 관계 · 제약 네 칸, 인스턴스 없음), 아래 띠는 그 정의대로 세 시스템이 적은
    인스턴스 데이터 — 22장의 세 시스템이 같은 스키마를 보고 적어 쿨러 코어가 같아졌다(품번 CC-2040 · 교체 주기 12 · 같은 방향의 쓴다).
    오른쪽 칸은 22장의 물음에 오일 쿨러 셋이 다 나온다는 답. 맨 아래 줄은 스키마와 인스턴스 데이터의 실제 차이."""
    f = Fig("카드_스키마_인스턴스데이터.svg")
    f.add(band_rect(4, 124, PALE) + band_rect(134, 442, LIGHT))
    f.lab("온톨로지 스키마", "Schema / 공통 정의", 130, 64 - 36, 230)
    f.lab("인스턴스 데이터", "Instance Data / 지식 그래프를 / 이루는 기록", 130, 286 - 47, 230)
    gx0, gx1 = 262, 1188
    cw = (gx1 - gx0) / 2
    for c, t in enumerate(("**클래스**   구성 요소 · 부품 / **관계**   쓴다, 방향과 개수까지",
                           "**속성**   품번 · 교체 주기, 값의 꼴과 꼭 적을지 / **제약**   적어 넣는 지식이 지켜야 할 조건")):
        x = gx0 + c * cw
        f.add([rect(x + 4, 14, cw - 8, 100, 14, fill=WHITE, stroke=NAVY, sw=2.5)])
        f.lab("", t, x + cw / 2, 64 - 24, cw - 30)
    f.add(dash_arrow([(500, 116), (500, 146)], GREY, 4, 12, 7, 5))
    rows = ((188, "설비 대장", "EQ-01-COOLER"), (286, "부품 목록", "EQ-02-COOLER"), (384, "정비 기록", "EQ-03-COOLER"))
    for cy, sysname, code in rows:
        f.lab("", sysname, 318, cy - 13, 104)
        hcard(f, 500, cy, 256, 74, "cooler", name="오일 쿨러", desc=code)
        harrow(f, 632, 704, cy, NAVY, label="쓴다" if sysname == "설비 대장" else None)
        hcard(f, 840, cy, 260, 88, "core", name="쿨러 코어", desc="품번 CC-2040 / 교체 주기 12")
    f.add([rect(982, 160, 206, 260, 20, fill=WHITE, stroke=BLUE, sw=4)])
    f.lab("물음", "CC-2040을 쓰는 / 구성 요소는 / → 오일 쿨러 셋이 / 다 나온다", 1085, 190, 190)
    f.add(check_badge(1085, 366, 24))
    f.lab("온톨로지 스키마에는 인스턴스가 없고, 인스턴스 데이터는 그 정의대로 적은 실제 대상 · 속성값 · 연결이다", "",
          600, 474 - 19, 1150)
    return f


def class_def_card(f: Fig, x0, top, w, h, name, meaning):
    """24장 클래스 정의 카드: 빈 테두리 원 + 클래스 이름, 아래 띠에 의미 한 문장."""
    B = top + h - 64
    f.add(banded(x0, top, w, top + h, B, PALE, NAVY, 3))
    f.add([circle(x0 + 16 + 36, (top + B) / 2, 36, fill=WHITE, stroke=NAVY, sw=3)])
    tx0 = x0 + 16 + 72 + 10
    f.lab(name, "", (tx0 + x0 + w) / 2, (top + B) / 2 - 19, x0 + w - tx0 - 10, strong=True)
    f.lab("", f"**의미**   {meaning}", x0 + w / 2, B + 32 - 13, w - 30)


def f24():
    """24장: 클래스 정의 카드 둘(이름 + 의미 한 문장). 새 대상 둘(구동 모터 · 펌프 축 씰)이 의미 문장에 맞는 클래스로 들어간다."""
    f = Fig("카드_클래스정의_의미.svg")
    f.lab("", "**새 대상**", 190, 8, 160)
    cards = [(125, "motor", "구동 모터", "구성 요소", "설비를 이루는 기계 하나하나"),
             (375, "seal", "펌프 축 씰", "부품", "구성 요소 안에서 닳으면 갈아 끼우는 것")]
    for cy, kind, nm, cls, meaning in cards:
        hcard(f, 190, cy, 300, 100, kind, name=nm)
        class_def_card(f, 635, cy - 80, 530, 160, cls, meaning)
        f.add(arrow([(352, cy), (621, cy)], BLUE, sw=6, size=19))
    f.lab("", "의미 문장에 맞춰 / 클래스를 고른다", 487, 250 - 24, 230)
    return f


def f25():
    """25장: 교체 주기를 자료형 수(개월)로 정의하면 12는 6과 견줄 수 있고, 글자로 적은 「1년」은 견줄 수 없다."""
    f = Fig("카드_자료형_수와글자.svg", dy=22)
    f.add([rect(20, 16, 520, 116, 18, fill=PALE, stroke=BLUE, sw=4), rect(600, 16, 580, 116, 18, fill=WHITE, stroke=NAVY, sw=3)])
    f.lab("교체 주기의 정의", "자료형 **수** · 단위 개월", 280, 74 - 30, 480)
    f.lab("물음", "교체 주기가 6개월보다 긴 부품", 890, 74 - 30, 540)
    for cy, val, ok, res in ((250, "교체 주기 12  (수)", True, "12 > 6, 견줄 수 있다"),
                             (410, "교체 주기 「1년」  (글자)", False, "글자라 6과 견줄 수 없다")):
        hcard(f, 280, cy, 420, 96, "core", name="쿨러 코어", desc=val)
        f.add(arrow([(500, cy), (640, cy)], NAVY if ok else GREY, sw=5))
        f.add(check_badge(680, cy, 24) if ok else cross_badge(680, cy, 24))
        f.lab(res, "", 920, cy - 19, 420)
    return f


def f26():
    """26장: 센서 클래스의 속성 셋(식별자 · 단위는 필수, 측정 범위는 선택). 단위가 빈 인스턴스는 넣기 전에 걸리고,
    측정 범위가 빈 인스턴스는 들어간다."""
    f = Fig("카드_필수선택_센서.svg")
    x0, w, top = 30, 480, 14
    bot = 470
    f.add([rect(x0, top, w, bot - top, 22, fill=WHITE, stroke=NAVY, sw=3)])
    f.add([circle(x0 + w / 2, top + 18 + 46, 46, fill=WHITE, stroke=NAVY, sw=3)])
    f.lab("센서", "", x0 + w / 2, top + 18 + 92 + 14, w - 40, strong=True)
    cells(f, x0 + 24, 210, w - 48, [("식별자", "필수"), ("단위", "필수"), ("측정 범위", "선택")], item_w=170, rh=60, gap=16, hot=(0, 1))
    for cy, desc, ok, res in ((130, "식별자 EQ-03-TEMP / 단위 **(빈칸)**", False, "걸린다"),
                              (360, "식별자 EQ-02-TEMP / 측정 범위 (빈칸)", True, "들어간다")):
        f.add(dash_arrow([(x0 + w + 10, cy), (596, cy)], GREY, 3.5, 13, 8, 6))
        hcard(f, 800, cy, 400, 104, "sensor", name="유온 센서", desc=desc)
        f.add(check_badge(1060, cy - 8, 24) if ok else cross_badge(1060, cy - 8, 24))
        f.lab(res, "", 1110, cy + 26, 170)
    return f


def f27():
    """27장: 위는 클래스마다 식별자로 쓸 속성 · 값을 적는 규칙 · 필수. 아래는 부품 기록 둘 — 정한 규칙대로 적은 CC-2040은 들어가고,
    규칙과 다른 cc2040은 넣기 전에 걸린다."""
    f = Fig("카드_식별자_스키마에적기.svg", dy=20)
    for cx, nm, desc in ((205, "설비", "식별자 **설비 코드** · 필수 / EQ-01처럼 적는다"),
                         (600, "구성 요소", "식별자 **구성 요소 코드** · 필수 / EQ-01-COOLER처럼 적는다"),
                         (995, "부품", "식별자 **품번** · 필수 / CC-2040처럼 적는다")):
        f.add([rect(cx - 190, 14, 380, 150, 18, fill=PALE, stroke=NAVY, sw=3)])
        f.lab(nm, desc, cx, 89 - 41, 360, strong=True)
    for cy, sysname, val, ok in ((290, "설비 대장", "품번 CC-2040", True), (420, "부품 목록", "품번 cc2040", False)):
        hcard(f, 250, cy, 380, 92, "doc", name=sysname, desc=val)
        f.add(arrow([(450, cy), (530, cy)], NAVY if ok else GREY, sw=5))
        f.add(check_badge(568, cy, 24) if ok else cross_badge(568, cy, 24))
    f.add(arrow([(602, 290), (780, 290)], BLUE, sw=6, size=19))
    hcard(f, 930, 290, 280, 112, "core", "부품", "쿨러 코어", desc="품번 CC-2040", hot=True)
    f.lab("정한 규칙과 달라 넣기 전에 걸린다", "", 830, 420 - 19, 460)
    return f


def f28():
    """28장: 설비 대장 · 시계열 저장소 · 생산 실적이 저마다의 칸에 같은 설비 코드 EQ-02를 적어, 따로 적은 기록이 설비 하나에 모인다.
    셋 모두 설비 단위로 적는 기록이다(구성 요소의 일은 구성 요소 식별자로 적는다 — 8장)."""
    f = Fig("카드_공통식별자_세시스템.svg")
    rows = ((95, "doc", "설비 대장", "**EQ-02** · 2호기 · 유압 파워팩"),
            (255, "tsdb", "시계열 저장소", "**EQ-02** · 유온 · 시각마다 값"),
            (415, "doc", "생산 실적", "**EQ-02** · 가동 시간"))
    for cy, kind, nm, desc in rows:
        hcard(f, 310, cy, 460, 112, kind, name=nm, desc=desc)
        f.add(arrow([(552, cy), (830, 255 + (cy - 255) * 0.25)], NAVY, sw=5))
    hcard(f, 1000, 255, 300, 120, "equip", "설비", "2호기", desc="EQ-02", hot=True)
    f.lab("", "설비 코드를 함께 쓴다", 1000, 330, 260)
    return f


def mini(f: Fig, cx, cy, kind, cls, nm, grey=False):
    hcard(f, cx, cy, 250, 66, kind, cls, nm, small=True, grey=grey)


def f29():
    """29장: 위는 관계 가진다의 정의(시작 클래스 설비 · 종료 클래스 구성 요소 · 1:N, 구성 요소마다 설비 적어도 하나).
    아래는 연결 셋 — 지킨 연결(✓), 오일 쿨러에서 2호기로 거꾸로 그은 연결(✕, 22장의 방향 갈림), 가진 설비가 없어 적어도를 못 채운 구성 요소(✕).
    많아야를 넘는 연결은 13장이 보였으므로 여기서는 그리지 않는다."""
    f = Fig("카드_관계정의_유효한연결.svg")
    f.add([rect(120, 10, 960, 176, 20, fill=PALE, stroke=BLUE, sw=4)])
    f.lab("가진다의 정의", "", 600, 22, 400, strong=True)
    for cx, item, val in ((300, "시작 클래스", "**설비**"), (600, "종료 클래스", "**구성 요소**"),
                          (900, "카디널리티", "**1:N** · 구성 요소마다 / 설비 적어도 하나")):
        f.add([rect(cx - 140, 66, 280, 108, 14, fill=WHITE, stroke=NAVY, sw=2)])
        f.lab(item, val, cx, 120 - 30 if "적어도" not in val else 120 - 41, 260)
    cols = (200, 600, 1000)
    for cx in cols:
        f.add([rect(cx - 190, 206, 380, 300, 22, fill=LIGHT, stroke="none", sw=0)])
    ty, by = 262, 386
    # 지킨 연결
    mini(f, 200, ty, "equip", "설비", "2호기"); mini(f, 200, by, "cooler", "구성 요소", "오일 쿨러")
    f.add(arrow([(200, ty + 36), (200, by - 37)]))
    f.lab("", "가진다", 250, (ty + by) / 2 - 13, 90)
    f.add(check_badge(330, (ty + by) / 2, 20))
    f.lab("유효한 연결", "", 200, 440, 340)
    # 거꾸로 그은 연결(22장 정비 기록의 방향 갈림을 막는 자리)
    mini(f, 600, ty, "equip", "설비", "2호기"); mini(f, 600, by, "cooler", "구성 요소", "오일 쿨러")
    f.add(arrow([(600, by - 36), (600, ty + 37)], GREY))
    f.lab("", "가진다", 650, (ty + by) / 2 - 13, 90)
    f.add(cross_badge(730, (ty + by) / 2, 20))
    f.lab("시작 · 종료 클래스가 거꾸로다", "", 600, 440, 360)
    # 적어도를 못 채움
    f.add(dash_rect(1000 - 125, ty - 33, 250, 66, GREY, 3, 9, 7))
    mini(f, 1000, by, "cooler", "구성 요소", "오일 쿨러")
    f.add(cross_badge(1000, (ty + by) / 2, 20))
    f.lab("가진 설비가 없다", "", 1000, 440, 340)
    return f


def f30():
    """30장: 역량 질문에서 시작해 필요한 것만 스키마에 정의하고, 정의대로 인스턴스 데이터를 적고, 다시 그 질문으로 확인하는 고리."""
    f = Fig("카드_역량질문_고리.svg")
    hcard(f, 250, 255, 440, 150, "question", name="역량 질문", desc="2호기 오일 쿨러에 갈아 끼울 / 부품의 품번은 무엇인가", hot=True)
    hcard(f, 960, 105, 300, 110, "sheet", name="스키마 정의")
    hcard(f, 960, 405, 300, 110, "graph", name="인스턴스 데이터")
    f.add(arrow([(475, 210), (800, 120)], NAVY, sw=5))
    f.add(arrow([(960, 166), (960, 344)], NAVY, sw=5))
    f.add(arrow([(800, 390), (475, 300)], BLUE, sw=5))
    f.lab("", "필요한 것만 정의한다", 600, 108, 240)
    f.lab("", "정의대로 적는다", 1090, 243, 200)
    f.lab("", "그 질문으로 확인한다", 600, 384, 240)
    return f


def f31():
    """31장: 19장의 질문을 낱말 칩으로 나누고, 칩마다 그 낱말을 무엇으로 옮기는지(클래스 · 관계 · 속성) 아래에 단다.
    「2호기 오일 쿨러」의 이어짐은 관계 가진다로 옮긴다."""
    f = Fig("카드_질문낱말_가르기.svg")
    f.lab("", "**역량 질문**", 600, 4, 300)
    chips = [(140, 150, "2호기", "클래스", "설비", "c"), (360, 210, "오일 쿨러에", "클래스", "구성 요소", "c"),
             (600, 200, "갈아 끼울", "관계", "쓴다", "r"), (830, 170, "부품의", "클래스", "부품", "c"),
             (1050, 170, "품번은", "속성", "품번", "p")]
    cy, ty = 76, 238
    for x, w, word, kind, val, k in chips:
        f.add([rect(x - w / 2, cy - 32, w, 64, 32, fill=WHITE, stroke=NAVY, sw=3)])
        f.lab(word, "", x, cy - 19, w - 16)
        f.add(arrow([(x, cy + 38), (x, ty - 48)], NAVY, sw=4, size=14))
        fill, edge = {"c": (PALE, NAVY), "r": (WHITE, BLUE), "p": (LIGHT, GREY)}[k]
        tw = max(w, 170)
        f.add([rect(x - tw / 2, ty - 42, tw, 84, 16, fill=fill, stroke=edge, sw=3 if k != "r" else 4)])
        f.lab(kind, f"**{val}**", x, ty - 30, tw - 16)
    gx, gy = 250, 384
    f.add(dash_line(140, ty + 46, 140, gy, GREY, 3, 8, 6) + dash_line(360, ty + 46, 360, gy, GREY, 3, 8, 6)
          + dash_line(140, gy, 360, gy, GREY, 3, 8, 6))
    f.add(arrow([(gx, gy), (gx, gy + 24)], GREY, sw=3, size=11))
    f.add([rect(gx - 105, gy + 30, 210, 84, 16, fill=WHITE, stroke=BLUE, sw=4)])
    f.lab("관계", "**가진다**", gx, gy + 42, 194)
    f.lab("", "2호기의 오일 쿨러라는 이어짐", gx + 250, gy + 50, 270)
    f.lab("", "클래스 셋 · 관계 둘 · 속성 하나를 정의하면 이 질문에 답한다", 905, 440, 500)
    return f


def f34():
    """34장: 역량 질문의 갈래대로 클래스를 네 영역에 나눠 맡는다. 영역마다 물음의 갈래와 1단원 꼴의 클래스 카드(빈 원판)를 두고,
    판단 · 성과는 회색으로 이름만 보인다. 진단 영역의 고장 유형 카드에서 설비 영역의 구성 요소 카드로 「일어난다」 하나가 영역을 건너
    같은 스키마의 관계로 잇는다. 맨 아래는 21장 물음의 「어떻게」에 답하는 한 줄."""
    f = Fig("카드_영역_넷.svg")
    boxes = [((10, 6, 520, 222), "설비 영역", "무엇이 어디에 달렸나", False, [("설비", "구성 요소"), ("센서", "부품")]),
             ((670, 6, 520, 222), "진단 영역", "왜 그렇게 됐나", False, [("고장 유형", "증상"), ("원인",)]),
             ((10, 240, 520, 160), "판단 영역", "무엇을 할 것인가", True, [("조치", "판단 규칙")]),
             ((670, 240, 520, 160), "성과 영역", "얼마나 나아졌나", True, [("전략 목표", "성과 지표")])]
    pos = {}
    for (x, y, w, h), nm, q, grey, grid in boxes:
        f.add([rect(x, y, w, h, 22, fill=LIGHT if grey else PALE, stroke=GREY if grey else NAVY, sw=3)])
        f.lab(nm, q, x + w / 2, y + 10, w - 40, strong=not grey)
        for r, row in enumerate(grid):
            for c, cls in enumerate(row):
                cx, cy = x + 135 + c * 250, y + 108 + r * 70
                hcard(f, cx, cy, 230, 60, "none", name=cls, ring=True, grey=grey)
                pos[cls] = (cx, cy)
    (gx, gy), (kx, ky) = pos["고장 유형"], pos["구성 요소"]
    f.add(arrow([(gx - 119, gy), (kx + 119, ky)], BLUE, sw=6, size=19))
    f.lab("일어난다", "", (gx + kx) / 2, gy - 46, 140, strong=True)
    f.add([rect(3, 422, 1194, 84, 22, fill=WHITE, stroke=BLUE, sw=3)])
    f.lab("역량 질문의 갈래로 나눠 맡아도, 같은 스키마 하나로 이어 같은 뜻으로 읽힌다", "", 600, 464 - 19, 1150)
    return f


# ───────────────────────── 3단원(35~51장) ─────────────────────────

def table(f: Fig, x, y, cols, header, rows, rh=50, hh=46, hot=(), title=False):
    """표 하나: 머리 줄(회색)과 값 줄(흰색, hot이면 하늘색). 칸 글은 라벨로 얹는다. 돌려주는 값: 칸마다의 (x0, x1) 목록과 끝 y."""
    w = sum(cols)
    xs, cx = [], x
    for c in cols:
        xs.append((cx, cx + c))
        cx += c
    f.add([rect(x, y, w, hh, 10, fill=GREY, stroke="none", sw=0)])
    for (a, b), h in zip(xs, header):
        f.lab("", h, (a + b) / 2, y + hh / 2 - 15, b - a - 8)
    ry = y + hh + 6
    for i, row in enumerate(rows):
        hr = i in hot
        f.add([rect(x, ry, w, rh, 10, fill=PALE if hr else WHITE, stroke=BLUE if hr else NAVY, sw=3 if hr else 2)])
        for k, ((a, b), v) in enumerate(zip(xs, row)):
            if k:
                f.add([line(a, ry + 8, a, ry + rh - 8, stroke=GREY, sw=2)])
            if title:
                f.lab(v, "", (a + b) / 2, ry + rh / 2 - 19, b - a - 8)
            else:
                f.lab("", v, (a + b) / 2, ry + rh / 2 - 15, b - a - 8)
        ry += rh + 6
    return xs, ry - 6


def code_box(f: Fig, cx, cy, w, h, text, hot=False):
    """글자로 적은 쿼리 조각을 담는 상자(연회색, hot이면 파란 테두리)."""
    f.add([rect(cx - w / 2, cy - h / 2, w, h, 14, fill=LIGHT, stroke=BLUE if hot else NAVY, sw=4 if hot else 2.5)])
    f.lab(text, "", cx, cy - 19, w - 20)


def ask_answer(f: Fig, answer=True):
    """38 · 39장 위 줄: 왼쪽 물음, 오른쪽 찾은 답(19장과 같은 꼴)."""
    f.add([rect(3, 4, 640, 66, 18, fill=WHITE, stroke=NAVY, sw=3)])
    f.lab("물음", "2호기 오일 쿨러에 갈아 끼울 부품의 품번", 323, 7, 600)
    if answer:
        f.add([rect(840, 4, 357, 66, 18, fill=PALE, stroke=BLUE, sw=4)])
        f.lab("찾은 답", "품번 **CC-2040**", 1018, 7, 330)


def f36():
    """36장: 그래프 DB 안의 모양. 노드 둘(설비 2호기 · 구성 요소 오일 쿨러)을 관계 가진다로 잇고, 노드마다 속성을 키와 값의 짝으로 붙인다.
    위 줄의 이름표(노드 · 관계 · 노드)가 세 조각을 가리킨다."""
    f = Fig("카드_저장구조_노드관계속성.svg", dy=36)
    for x, t in ((290, "노드"), (600, "관계"), (910, "노드")):
        f.lab(t, "", x, 0, 160, strong=True)
    spec = ((60, "equip", "설비", "2호기", [("설비 코드", "EQ-02"), ("이름", "2호기")], 150),
            (680, "cooler", "구성 요소", "오일 쿨러", [("구성 요소 코드", "EQ-02-COOLER"), ("이름", "오일 쿨러")], 196))
    top, B, w = 46, 160, 460
    for x0, kind, cls, nm, rows, iw in spec:
        bot = B + 18 + 2 * 54 + 10 + 18
        f.add(banded(x0, top, w, bot, B, LIGHT, NAVY, 3))
        r = 40
        f.add(disc(x0 + 18 + r, (top + B) / 2, r, kind))
        tx0 = x0 + 18 + 2 * r + 12
        tx, tw = (tx0 + x0 + w) / 2, x0 + w - tx0 - 8
        f.lab("", f"**{cls}**", tx, (top + B) / 2 - 33, tw)
        f.lab(nm, "", tx, (top + B) / 2 - 5, tw)
        cells(f, x0 + 18, B + 18, w - 36, rows, item_w=iw, rh=54)
    harrow(f, 530, 670, (top + B) / 2, BLUE, label="가진다", small=False)
    f.lab("속성", "회색 칸이 키(속성명), 흰 칸이 값(속성값)", 600, 330, 460, strong=True)
    return f


def f37():
    """37장: 관계형 DB는 클래스마다 테이블을 두고(위 줄 셋, 구성 요소 테이블만 파랑) 인스턴스 하나를 행 하나로, 속성을 열로 담는다.
    오일 쿨러 행은 하늘색, 이름 열은 파란 테두리."""
    f = Fig("카드_관계형_테이블.svg", dy=30)
    for cx, nm, hot in ((250, "설비 테이블", False), (600, "구성 요소 테이블", True), (950, "부품 테이블", False)):
        f.add([rect(cx - 150, 4, 300, 58, 16, fill=PALE if hot else WHITE, stroke=BLUE if hot else NAVY, sw=4 if hot else 2.5)])
        f.lab(nm, "", cx, 14, 280)
    f.add(arrow([(600, 66), (600, 104)], BLUE, sw=5, size=15))
    x0, cols = 150, (270, 230, 230)
    xs, yb = table(f, x0, 112, cols, ("구성 요소 코드", "이름", "설비 코드"),
                   [("EQ-02-COOLER", "오일 쿨러", "EQ-02"), ("EQ-02-FAN", "쿨러 팬", "EQ-02"), ("EQ-02-PUMP", "주 펌프", "EQ-02")],
                   rh=64, hh=50, hot=(0,), title=True)
    a, b = xs[1]
    f.add([rect(a + 4, 106, b - a - 8, yb - 106 + 8, 14, fill="none", stroke=BLUE, sw=4)])
    rx = x0 + sum(cols) + 30
    f.add(arrow([(rx + 64, 112 + 50 + 6 + 32), (rx + 4, 112 + 50 + 6 + 32)], BLUE, sw=5, size=15))
    f.lab("행", "인스턴스 하나", rx + 150, 112 + 50 + 6 + 32 - 30, 170, strong=True)
    f.lab("열", "속성 하나", (a + b) / 2, yb + 22, 200, strong=True)
    return f


def f38():
    """38장: 19장의 물음을 테이블 넷(설비 · 구성 요소 · 잇는 표 · 부품)에서 푼다. 표 이름 아래 작은 줄이 열 이름이고, 이웃한 두 테이블에서
    같은 값을 적은 열이 마주 본다. 마주 본 칸을 조인으로 잇는다. 쓴다는 다대다라 잇는 표(구성 요소 코드 · 품번)를 하나 더 건너고,
    그 표에는 다른 오일 쿨러가 같은 품번을 쓰는 줄도 있다. 질문의 길에 든 행은 하늘색."""
    f = Fig("카드_조인_네테이블.svg", dy=90)
    f.add([rect(3, 4, 640, 66, 18, fill=WHITE, stroke=NAVY, sw=3)])
    f.lab("물음", "2호기 오일 쿨러에 갈아 끼울 부품의 품번", 323, 7, 600)
    gap = 72
    specs = [("설비 테이블", "이름 · 설비 코드", (124, 124), [("2호기", "EQ-02")]),
             ("구성 요소 테이블", "설비 코드 · 구성 요소 코드", (124, 172), [("EQ-02", "EQ-02-COOLER")]),
             ("잇는 표", "구성 요소 코드 · 품번", (172, 124), [("EQ-02-COOLER", "CC-2040"), ("EQ-03-COOLER", "CC-2040")]),
             ("부품 테이블", "품번", (124,), [("CC-2040",)])]
    ty, rh = 186, 64
    x, edges = 4, []
    for i, (nm, cols_, ws, rows) in enumerate(specs):
        w = sum(ws)
        f.lab(nm, cols_, x + w / 2, ty - 66, max(w, 248) + 20, strong=(i == 2))
        for r, row in enumerate(rows):
            ry = ty + r * (rh + 8)
            hot = r == 0
            f.add([rect(x, ry, w, rh, 10, fill=PALE if hot else WHITE, stroke=BLUE if hot else NAVY, sw=3 if hot else 2)])
            cx0 = x
            for k, (v, cw) in enumerate(zip(row, ws)):
                if k:
                    f.add([line(cx0, ry + 8, cx0, ry + rh - 8, stroke=GREY, sw=2)])
                f.lab("", v, cx0 + cw / 2, ry + rh / 2 - 15, cw - 8)
                cx0 += cw
        edges.append((x, x + w))
        x += w + gap
    row_y = ty + rh / 2
    for i in range(3):
        a, b = edges[i][1], edges[i + 1][0]
        f.add([line(a + 6, row_y, b - 6, row_y, stroke=BLUE, sw=5), circle(a + 6, row_y, 5, fill=BLUE, stroke="none", sw=0),
               circle(b - 6, row_y, 5, fill=BLUE, stroke="none", sw=0)])
        f.lab("조인", "", (a + b) / 2, row_y + 14, gap - 4, strong=True)
    return f


def f39():
    """39장: 같은 물음을 그래프 DB에서 푼다. 2호기 → 가진다 → 오일 쿨러 → 쓴다 → 쿨러 코어로 저장된 관계를 따라간다.
    아래의 회색 오일 쿨러 둘(1 · 3호기)도 같은 쿨러 코어를 쓴다는 연결이 관계 하나씩으로 저장돼 있다(잇는 표가 없다)."""
    f = Fig("카드_관계따라가기_그래프.svg")
    ask_answer(f)
    ry = 196
    hcard(f, 150, ry, 270, 104, "equip", "설비", "2호기", desc="EQ-02", hot=True)
    hcard(f, 570, ry, 300, 104, "cooler", "구성 요소", "오일 쿨러", desc="EQ-02-COOLER", hot=True)
    hcard(f, 1018, ry, 300, 104, "core", "부품", "쿨러 코어", desc="품번 CC-2040", hot=True)
    harrow(f, 290, 414, ry, BLUE, label="가진다", small=False)
    harrow(f, 726, 862, ry, BLUE, label="쓴다", small=False)
    f.add(arrow([(1150, ry - 56), (1150, 76)], BLUE, sw=6, size=17))
    for y, code in ((340, "EQ-01-COOLER"), (440, "EQ-03-COOLER")):
        hcard(f, 570, y, 300, 80, "cooler", "구성 요소", "오일 쿨러", desc=code, grey=True, small=True)
        f.add(arrow([(726, y), (1018, ry + 58)], GREY, sw=4))
    f.lab("", "다른 오일 쿨러가 같은 부품을 쓰는 것도 / 관계 하나씩으로 저장돼 있다", 210, 362, 380)
    return f


def f40():
    """40장: 왼쪽은 온톨로지 스키마의 네 줄 — 위 둘(클래스 이름 · 관계 유형 이름)은 그래프 DB의 노드 · 관계에 이름으로 붙고(파랑),
    아래 둘(의미 · 자료형 · 필수, 시작 · 종료 클래스 · 카디널리티)은 노드 · 관계에 붙지 않고 스키마에 적혀 있으며 그 일부는 DB에 조건으로 건다(41장).
    오른쪽 이름은 쌍점 없이 영문만(쌍점은 44 · 45장에서 처음). 오른쪽 그래프 DB는 레이블이 붙은 노드 셋과
    관계 유형 둘(한글 이름을 곁에)."""
    f = Fig("카드_스키마와DB_가름.svg")
    f.add([rect(3, 4, 560, 502, 22, fill=LIGHT, stroke="none", sw=0), rect(640, 4, 557, 502, 22, fill=LIGHT, stroke="none", sw=0)])
    f.lab("온톨로지 스키마", "", 283, 16, 400, strong=True)
    f.lab("그래프 DB", "쿼리에 쓰는 영문 이름", 918, 6, 400, strong=True)
    rows = ((70, "클래스 이름", "설비 · 구성 요소 · 부품", False), (166, "관계 유형 이름", "가진다 · 쓴다", False),
            (282, "의미 · 자료형 · 필수", "", True), (378, "시작 · 종료 클래스 · 카디널리티", "", True))
    for y, nm, val, grey in rows:
        f.add([rect(26, y, 514, 80, 16, fill=WHITE if grey else PALE, stroke=GREY if grey else BLUE, sw=3 if grey else 4)])
        if val:
            f.lab(nm, val, 283, y + 40 - 30, 480)
        else:
            f.lab(nm, "", 283, y + 40 - 19, 480)
    f.lab("", "노드 · 관계에는 붙지 않는다 · 일부는 DB에 조건으로 건다", 283, 466, 520)
    f.add(arrow([(548, 158), (630, 158)], BLUE, sw=6, size=17))
    nodes = ((112, "Asset", "설비"), (264, "Component", "구성 요소"), (416, "Part", "부품"))
    for y, lb, ko in nodes:
        f.add([rect(680, y - 38, 290, 76, 38, fill=WHITE, stroke=NAVY, sw=3.5)])
        f.lab(lb, ko, 825, y - 30, 270)
    for (y1, _, _), (y2, _, _), lb, ko in ((nodes[0], nodes[1], "HAS_COMPONENT", "가진다"), (nodes[1], nodes[2], "USES_PART", "쓴다")):
        f.add(arrow([(825, y1 + 40), (825, y2 - 42)], BLUE, sw=5, size=15))
        f.lab(lb, ko, 1060, (y1 + y2) / 2 - 30, 260)
    return f


def f41():
    """옛 판(덱이 쓰지 않는다): 넣을 데이터가 관문 둘을 지난다. 넣기 전 검증에서 DB에 걸지 않은 규칙이 걸리고(거꾸로 그은 가진다 ✕),
    저장할 때 그래프 DB가 DB 제약 조건으로 막는다(유일 제약 — 품번이 같은 부품 둘째 ✕). 지금 덱의 그림은 u3_41이다."""
    f = Fig("카드_제약조건_두관문.svg")
    cy = 96
    hcard(f, 140, cy, 250, 100, "doc", name="넣을 데이터")
    hcard(f, 480, cy, 330, 116, "sheet", name="검증", desc="넣기 전 / DB에 걸지 않은 규칙", hot=True)
    hcard(f, 870, cy, 330, 116, "graph", name="그래프 DB", desc="저장할 때 / DB에 건 조건", hot=True)
    f.add(arrow([(268, cy), (308, cy)], NAVY, sw=5, size=15) + arrow([(648, cy), (698, cy)], NAVY, sw=5, size=15)
          + arrow([(1038, cy), (1100, cy)], NAVY, sw=5, size=15))
    f.add(check_badge(1140, cy, 26))
    f.lab("", "저장", 1140, cy + 34, 90)
    for cx, bx, bw, title, desc in ((480, 480, 340, "", "오일 쿨러에서 2호기로 / 거꾸로 그은 가진다"),
                                    (870, 900, 470, "**유일 제약**(Uniqueness Constraint)", "품번 CC-2040인 부품이 / 하나 더 들어온다")):
        f.add(arrow([(cx, cy + 62), (cx, 214)], GREY, sw=4, size=14))
        f.add([rect(bx - bw / 2, 222, bw, 126, 18, fill=WHITE, stroke=NAVY, sw=2.5)])
        f.add(cross_badge(bx - bw / 2 + 40, 285, 20))
        if title:
            f.lab(title, desc, bx + 35, 285 - 52, bw - 90)
        else:
            f.lab("", desc, bx + 22, 285 - 26, 270)
    f.add([rect(3, 400, 1194, 106, 22, fill=PALE, stroke="none", sw=0)])
    f.lab("", "DB에 걸지 않은 규칙은 넣기 전 검증에서 걸린다 / 검증도 DB 제약 조건도 없으면, 규칙을 어긴 데이터도 그대로 저장된다", 600, 420, 1100)
    return f


def f42():
    """42장: 말로 물은 「2호기 쿨러 부품」이 세 갈래로 읽힌다 — 쿨러에 딸린 구성 요소(쿨러 팬), 오일 쿨러가 쓰는 부품의 이름(쿨러 코어),
    그 부품의 품번(CC-2040)."""
    f = Fig("카드_말질문_세갈래.svg")
    hcard(f, 250, 255, 450, 140, "question", name="2호기 쿨러 부품 알려 줘", hot=True)
    spec = ((80, "fan", "쿨러 팬", "쿨러에 딸린 / 구성 요소로 읽으면"),
            (255, "core", "쿨러 코어", "오일 쿨러가 쓰는 / 부품의 이름으로 읽으면"),
            (430, "core", "CC-2040", "그 부품의 / 품번으로 읽으면"))
    for y, kind, nm, desc in spec:
        hcard(f, 900, y, 520, 140, kind, name=nm, desc=desc)
        f.add(arrow([(482, 255 + (y - 255) * 0.25), (632, y)], NAVY, sw=5))
    return f


def f44():
    """44장: 위는 관계 그림 한 줄(설비 → 가진다 → 구성 요소, 클래스 카드), 아래는 같은 모양의 글자 한 줄. 카드는 괄호로,
    화살표는 화살표 모양 그대로 옮긴다. 점선이 위아래 짝을 잇는다."""
    f = Fig("카드_패턴_한줄.svg", dy=20)
    y1 = 110
    hcard(f, 210, y1, 300, 110, "none", name="설비", ring=True, strong=True)
    hcard(f, 990, y1, 300, 110, "none", name="구성 요소", ring=True, strong=True)
    harrow(f, 372, 828, y1, NAVY, label="가진다", small=False)
    y2 = 330
    f.add([rect(30, y2 - 46, 1140, 92, 18, fill=LIGHT, stroke=NAVY, sw=2.5)])
    for x, t in ((210, "(:Asset)"), (600, "-[:HAS_COMPONENT]->"), (990, "(:Component)")):
        f.lab(t, "", x, y2 - 19, 360)
    for x, t in ((210, "노드"), (600, "관계"), (990, "노드")):
        f.add(dash_line(x, y1 + 64 if x != 600 else y1 + 16, x, y2 - 52, BLUE, 3.5, 9, 7))
        f.lab("", t, x + 50, (y1 + 64 + y2 - 52) / 2 - 13, 80)
    return f


def f46():
    """46장: Neo4j Browser 화면 — 위 칸에 쿼리를 넣고, 아래 결과 칸에서 그래프 보기 · 표 보기로 결과를 본다.
    데이터는 화면이 아니라 점선으로 이어진 그래프 DB에 있다."""
    f = Fig("카드_브라우저_화면.svg")
    x0, x1 = 3, 790
    f.add([rect(x0, 4, x1 - x0, 502, 20, fill=WHITE, stroke=NAVY, sw=3), rect(x0, 4, x1 - x0, 46, 20, fill=LIGHT, stroke="none", sw=0),
           line(x0, 50, x1, 50, stroke=NAVY, sw=2)])
    f.add([circle(x0 + 30 + i * 26, 27, 7, fill=GREY, stroke="none", sw=0) for i in range(3)])
    f.add([rect(x0 + 22, 70, x1 - x0 - 44, 64, 12, fill=PALE, stroke=BLUE, sw=4)])
    f.lab("", "쿼리를 넣는 칸", (x0 + x1) / 2, 70 + 32 - 15, 500)
    fy0 = 156
    f.add([rect(x0 + 22, fy0, x1 - x0 - 44, 330, 12, fill=WHITE, stroke=NAVY, sw=2.5)])
    tabs = ((fy0 + 54, "그래프"), (fy0 + 140, "표"))
    for y, t in tabs:
        f.add([rect(x0 + 40, y - 34, 120, 68, 12, fill=PALE if t == "그래프" else LIGHT, stroke=BLUE if t == "그래프" else GREY, sw=3)])
        f.lab(t, "", x0 + 100, y - 19, 110)
    gx, gy = 520, fy0 + 170
    pts = [(gx, gy - 90), (gx - 170, gy + 70), (gx, gy + 100), (gx + 170, gy + 70)]
    for (px, py) in pts[1:]:
        f.add(arrow([(gx, gy - 90 + 30), (px + (gx - px) * 0.18, py - 26)], NAVY, sw=4, size=13))
    for i, (px, py) in enumerate(pts):
        f.add([circle(px, py, 30 if i == 0 else 26, fill=PALE if i == 0 else WHITE, stroke=NAVY, sw=3)])
    hcard(f, 1030, 255, 300, 130, "graph", name="그래프 DB", desc="데이터는 / 여기에 있다", hot=True)
    f.add(dash_line(x1 + 8, 255, 872, 255, BLUE, 4, 10, 8))
    f.lab("", "연결", 834, 255 - 40, 70)
    return f


def run_tag(f: Fig, cx, cy, n):
    f.add([rect(cx - 80, cy - 30, 160, 60, 30, fill=WHITE, stroke=NAVY, sw=2.5)])
    f.lab(f"{n}번째 실행", "", cx, cy - 19, 150)


def f49():
    """49장: 같은 CREATE를 두 번 돌리면 품번이 같은 부품 노드가 둘 생긴다(50장 MERGE와 같은 패턴으로 견준다). 맨 아래는 품번에 유일 제약이 걸려 있으면
    두 번째 실행이 거절된다는 한 줄(41장과 같은 ✕)."""
    f = Fig("카드_CREATE_두번.svg")
    for y, n in ((80, 1), (230, 2)):
        run_tag(f, 90, y, n)
        code_box(f, 470, y, 560, 76, "CREATE (:Part {partNo: 'CC-2040'})")
        f.add(arrow([(758, y), (836, y)], NAVY, sw=5, size=15))
        hcard(f, 1010, y, 330, 104, "core", "부품", "품번 CC-2040", hot=(n == 2))
    f.lab("", "품번이 같은 부품 노드가 둘", 1010, 292, 330)
    f.add([rect(3, 360, 1194, 146, 22, fill=WHITE, stroke=GREY, sw=3)])
    f.add(cross_badge(90, 433, 24))
    f.lab("품번에 유일 제약이 걸려 있으면", "2번째 실행은 DB가 거절하고, 부품 노드는 하나로 남는다", 640, 433 - 30, 1000)
    return f


def f50():
    """50장: 같은 MERGE를 두 번 돌린다. 1번째는 품번 CC-2040인 부품이 없으니 만들고, 2번째는 있으니 찾기만 해 노드는 하나다.
    맨 아래는 찾는 기준에 식별자(품번)를 적는다는 한 줄."""
    f = Fig("카드_MERGE_두번.svg")
    code_box(f, 470, 44, 560, 76, "MERGE (:Part {partNo: 'CC-2040'})")
    lanes = ((170, 1, "없으니 만든다", "품번 CC-2040인 부품이 없다"), (300, 2, "있으니 찾는다", "품번 CC-2040인 부품이 있다"))
    for y, n, t, d in lanes:
        run_tag(f, 90, y, n)
        f.add(arrow([(174, y), (226, y)], NAVY, sw=5, size=15))
        f.add([rect(236, y - 46, 470, 92, 18, fill=PALE if n == 1 else WHITE, stroke=BLUE if n == 1 else NAVY, sw=3)])
        f.lab(t, d, 471, y - 30, 440)
    f.add(arrow([(714, 170), (838, 222)], BLUE, sw=5, size=15))
    f.add(dash_arrow([(714, 300), (838, 250)], NAVY, sw=4.5, size=15))
    hcard(f, 1010, 236, 330, 120, "core", "부품", "품번 CC-2040", hot=True)
    f.lab("", "노드는 하나", 1010, 304, 300)
    f.add([rect(3, 392, 1194, 114, 22, fill=PALE, stroke="none", sw=0)])
    f.lab("MERGE의 패턴에는 식별자를 적는다", "바뀔 수 있는 이름까지 적으면, 이름이 다를 때 같은 부품을 못 찾고 하나 더 만든다", 600, 449 - 30, 1100)
    return f


# ───────────────────────── 새 꼴의 공용 조각 ─────────────────────────
# 지금 원고의 그림(아래 1 · 2 · 3단원 새 꼴)이 함께 쓰는 조각. g06B1 · g45B2 · g3_* 는 이름을 받아 그리는 함수이고,
# 아래 단원 함수(u06a · u2_22 · u3_45a 등)가 최종 이름 「카드_*.svg」를 넘겨 부른다(기본 이름으로는 부르지 않는다).

VR = 60
CW16 = 16 * 1126 / 2048 / 72 * (FW / 12.133)   # 고정폭 16pt 한 글자의 그림 폭(px). Consolas 한 글자는 0.55em, 그림 1200px = 12.133인치


class Fig2(Fig):
    """라벨을 모아 두었다가 fin(위, 아래)에서 본문 덩어리를 그림 세로 가운데로 옮겨 좌표를 낸다."""

    def __init__(self, name):
        super().__init__(name)
        self.raw = []

    def lab(self, title, desc, x, y, w, strong=False, mono=False):
        self.raw.append((f"`{title}`" if mono else title, desc, x, y, w, strong))

    def fin(self, top, bot):
        self.dy = round((FH - top - bot) / 2)
        for a in self.raw:
            Fig.lab(self, *a)
        return self


def V(f, cx, top, kind, cls, name, w=230, **kw):
    """기본 세로 카드. 돌려주는 값: (카드 아래 y, 원판 가운데 y)."""
    return vcard(f, cx, top, w, VR, kind, cls, name, **kw)


def rel(f, x1, x2, y, name, color=NAVY, below="", strong_below=False, lift=46):
    """가로 관계 화살표. 이름은 화살표 위 가운데에, below는 화살표 아래 가운데에 붙인다."""
    f.add(arrow([(x1, y), (x2, y)], color))
    mid, w = (x1 + x2) / 2, abs(x2 - x1) + 16
    f.lab(name, "", mid, y - lift, w)
    if below:
        f.lab(below, "", mid, y + lift - 22, w, strong=strong_below)


def g06B1(name="새꼴2_06B1_구성요소와부품.svg", dashed=False):
    """6장 B안 첫 장: 앞에서 「부품」이라 부른 것이 두 클래스로 나뉜다. 칸 하나가 클래스 하나(둘 다 같은 꼴 · 같은 파랑),
    칸 안의 원판은 그 클래스에 드는 대상의 예, 칸 아래 띠는 그 클래스의 뜻."""
    f = Fig2(name)
    f.lab("부품을 둘로 나누면", "", 600, 0, 400)
    if dashed:
        f.add(dash_line(600, 40, 600, 58, GREY, 3.5, 8, 6) + dash_line(305, 58, 895, 58, GREY, 3.5, 8, 6))
    else:
        f.add([path("M 600,40 L 600,58 M 305,58 L 895,58")])
    top, B, bot = 90, 332, 398
    panels = ((20, "구성 요소", "Component", "설비를 이루는 기계 하나하나",
               ((125, "cooler", "오일 쿨러"), (305, "fan", "쿨러 팬"), (485, "pump", "주 펌프"))),
              (610, "부품", "Part", "구성 요소 안에서 닳으면 갈아 끼우는 것",
               ((805, "core", "쿨러 코어"), (985, "bearing", "팬 베어링"))))
    for x0, name, eng, meaning, items in panels:
        cx = x0 + 285
        f.add(dash_arrow([(cx, 58), (cx, top - 6)], GREY, 3.5, 13, 8, 6) if dashed else arrow([(cx, 58), (cx, top - 6)], NAVY, sw=SW, size=13))
        f.add(banded(x0, top, 570, bot, B, PALE, BLUE, 4))
        f.lab(name, eng, cx, top + 10, 300, strong=True)
        for x, kind, nm in items:
            f.add(disc(x, top + 136, 50, kind))
            f.lab(nm, "", x, top + 194, 170)
        f.lab(meaning, "", cx, B + 13, 530)
    return f.fin(0, bot)


def rows13(f, hx, hw, LX, RX, W, H, ys, cross_x=None, small=False):
    """13장 표기 세 줄: 왼쪽에 표기와 클래스 사이의 관계, 오른쪽에 같은 꼴의 가로 카드와 화살표(화살표 수 = 표기).
    ys = (1:1 줄, 1:N 위, 1:N 아래, N:M 위, N:M 아래). cross_x를 주면 1:1 줄 오른쪽에 많아야 하나를 넘는 연결 하나를 둔다."""
    a0, a1 = LX + W / 2 + 8, RX - W / 2 - 8

    def node(x, y, kind, nm, **kw):
        if small:
            hs(f, x, y, W, H, kind, nm)
        else:
            hcard(f, x, y, W, H, kind, name=nm, **kw)

    def notation(t, d, cy):
        f.lab(t, d, hx, cy - (LH_T + LH_D) / 2 - 6, hw, strong=True)
    y1, n1, n2, m1, m2 = ys
    xr = (cross_x - W / 2 - 30) if cross_x else 1180
    for y in ((y1 + H / 2 + n1 - H / 2) / 2, (n2 + H / 2 + m1 - H / 2) / 2):
        f.add([line(20, y, xr if y < n1 else 1180, y, stroke=GREY, sw=2)])
    notation("1:1", "설비 → 놓인다 → 설치 위치(같은 시점)", y1)
    node(LX, y1, "equip", "1호기"); node(RX, y1, "loc", "1번 자리")
    f.add(arrow([(a0, y1), (a1, y1)]))
    if cross_x:
        node(cross_x, y1, "equip", "2호기", grey=True)
        b0, b1 = cross_x - W / 2 - 8, RX + W / 2 + 8
        f.add(arrow([(b0, y1), (b1, y1)], GREY))
        f.add(cross_badge((b0 + b1) / 2, y1, 17))
        f.lab("많아야 하나를 넘는다", "", cross_x, y1 + H / 2 + 6, W + 20)
    nm_ = (n1 + n2) / 2
    notation("1:N", "구성 요소 → 감시된다 → 센서", nm_)
    node(LX, nm_, "pump", "주 펌프"); node(RX, n1, "sensor", "압력 센서"); node(RX, n2, "sensor", "유량 센서")
    f.add(arrow([(a0, nm_ - 8), (a1, n1 + 4)]) + arrow([(a0, nm_ + 8), (a1, n2 - 4)]))
    notation("N:M", "공급사 → 공급한다 → 부품", (m1 + m2) / 2)
    node(LX, m1, "supplier", "공급사 1"); node(LX, m2, "supplier", "공급사 2")
    node(RX, m1, "core", "쿨러 코어"); node(RX, m2, "bearing", "팬 베어링")
    f.add(arrow([(a0, m1 - 4), (a1, m1 - 4)]) + arrow([(a0, m1 + 8), (a1, m2 - 12)]) + arrow([(a0, m2 + 4), (a1, m2 + 4)]))


ROWS22 = (("설비 대장", "", "CC-2040", None, False, True, ()),
          ("부품 목록", "", "cc2040", None, False, False, (1,)),
          ("정비 기록", "", "CC2040", None, False, False, (1,)))
ROWS23 = tuple((n, "", "CC-2040", None, False, True, ()) for n in ("설비 대장", "부품 목록", "정비 기록"))


P1 = "(:Asset {code: 'EQ-02'})-[:HAS_COMPONENT]->(c:Component)"
P2 = "(c:Component)<-[:HAS_COMPONENT]-(:Asset {code: 'EQ-02'})"


def code_line(f, text, cx, cy, hi="", hi_at=None, dy=0):
    """고정폭 코드 한 줄(라벨 하나). hi 글자는 파랗게. 돌려주는 값: 조각 글자의 (왼, 오른) x를 내는 함수."""
    x0 = cx - len(text) * CW16 / 2
    shown = text.replace(hi, f"**{hi}**") if hi else text
    if hi_at:
        i, n = hi_at
        shown = text[:i] + "**" + text[i:i + n] + "**" + text[i + n:]
    f.lab(shown, "", cx, cy - 19 + dy, len(text) * CW16 * 1.14 + 40, mono=True)

    def span(s, skip=0, n=None):
        i = text.index(s) + skip
        return x0 + i * CW16, x0 + (i + (n or len(s) - skip)) * CW16
    return span


def underline(f, sp, cy, dy=0):
    f.add([line(sp[0] + 2, cy + 25 + dy, sp[1] - 2, cy + 25 + dy, stroke=BLUE, sw=4)])


def callouts(f, toks, cy, cards, top, h, w, up=False, dy=0):
    """코드 글자 조각마다 밑줄을 긋고 파란 점선 화살표(낱말 → 그 풀이, 50 · 55장의 풀이 화살표와 같은 꼴)로 풀이 카드(같은 폭 · 같은 꼴: 굵은 읽는 법 한 줄 + 그 예 한 줄)에 잇는다.
    up이면 카드가 코드 줄 위에 있다. 조각과 카드 가운데가 거의 같은 자리면 꺾지 않고 곧게 잇는다."""
    lev = (top + h + 26) if up else (top - 26)
    for sp, (cx, name, desc) in zip(toks, cards):
        tx = (sp[0] + sp[1]) / 2
        underline(f, sp, cy, dy)
        ya, yb = (cy - 44, top + h + 8) if up else (cy + 44, top - 8)
        if abs(tx - cx) < 15:
            f.add(dash_arrow([(tx, ya), (tx, yb)], BLUE, 4, 13, 8, 6))
        else:
            f.add(dash_arrow([(tx, ya), (tx, lev), (cx, lev), (cx, yb)], BLUE, 4, 13, 8, 6))
        f.add(box(cx - w / 2, top, w, h))
        f.lab(name, desc, cx, top + (h - LH_T - LH_D) / 2 - 9, w - 10)


NOTE45 = (("쌍점 뒤는 레이블", "이 노드는 설비"), ("중괄호 안은 속성", "설비 코드가 EQ-02"),
          ("대괄호 안은 관계 유형", "가진다라는 관계"), ("괄호 맨 앞은 변수", "c.name처럼 다시 부른다"))


P3 = "(c:Component)-[:HAS_COMPONENT]->(:Asset {code: 'EQ-02'})"


def g45B2(name="새꼴2_45B2_거꾸로적기.svg"):
    """56장: 같은 패턴을 설비부터 적은 줄과 구성 요소부터 적은 줄. 두 줄 모두 화살표 머리만 파란 글자이고, 머리가 가리키는 (c:Component)에
    파란 밑줄을 긋는다. 그 아래 흐린 상자(회색 테두리)는 머리를 반대로 적은 줄이고, 줄 끝 ✕와 아래 한 줄이 그 결과다(0행, 오류는 나지 않는다)."""
    f = Fig2(name)
    for cy, cap, text, hi in ((38, "설비부터", P1, "->"), (140, "구성 요소부터", P2, "<-")):
        f.add([rect(283, cy - 38, 834, 76, 18, fill=LIGHT, stroke=NAVY, sw=2.5)])
        sp = code_line(f, text, 700, cy, hi, dy=-10)
        underline(f, sp("(c:Component)"), cy, -10)
        f.lab(cap, "", 150, cy - 19, 200)
    f.lab("두 패턴 모두 화살표 머리가 구성 요소를 향한다", "", 700, 192, 800)
    cy = 286
    f.add([rect(283, cy - 38, 834, 76, 18, fill=WHITE, stroke=GREY, sw=3)] + cross_badge(1162, cy, 18))
    code_line(f, P3, 700, cy, "->")
    f.lab("머리를 반대로 적으면", "", 138, cy - 19, 240)
    f.lab("결과 0행 — 틀렸다고 알려 주지 않는다", "", 700, cy + 38 + 12, 800)
    return f.fin(0, cy + 38 + 12 + 5 + LH_T)


def hs(f, cx, cy, w, h, kind, name, hot=False, desc="", r=None):
    """낮은 가로 카드(카드가 많은 장): 왼쪽 원판(반지름 = 높이 ÷ 2 - 7, r을 주면 그 값), 오른쪽에 이름 한 줄(desc가 있으면 그 아래 작은 줄)."""
    x0, r = cx - w / 2, r or h / 2 - 7
    f.add(box(x0, cy - h / 2, w, h, hot, r=18) + disc(x0 + 10 + r, cy, r, kind, hot))
    tx0 = x0 + 10 + 2 * r + 8
    f.lab(name, desc, (tx0 + cx + w / 2) / 2, cy - 19 - (LH_D / 2 + 3.5 if desc else 0), cx + w / 2 - tx0 - 6)


def g3_06B1(name="새꼴3_06B1_구성요소와부품.svg"):
    """6장 첫 장: 2차 그림에서 갈라 내리는 줄만 회색 점선으로 바꿨다(관계 화살표와 다른 꼴)."""
    return g06B1(name, dashed=True)


def g3_06B2(name="새꼴3_06B2_네인스턴스.svg"):
    """6장 둘째 장: 같은 꼴의 가로 카드 넷(왼쪽 큰 원판, 오른쪽에 클래스와 이름). 윗줄은 설비 → 가진다 → 구성 요소 → 쓴다 → 부품,
    유온 센서는 오일 쿨러 바로 아래에서 감시된다로 세로로 이어진다(1회차 설비 고장 온톨로지 장의 감시된다 꼴)."""
    f = Fig2(name)
    W, H, xs, cy, sy = 290, 112, (190, 600, 1010), 56, 300
    for x, kind, cls, nm in zip(xs, ("equip", "cooler", "core"), ("설비", "구성 요소", "부품"), ("1호기", "오일 쿨러", "쿨러 코어")):
        hcard(f, x, cy, W, H, kind, cls, nm)
    rel(f, xs[0] + W / 2 + 8, xs[1] - W / 2 - 8, cy, "가진다")
    rel(f, xs[1] + W / 2 + 8, xs[2] - W / 2 - 8, cy, "쓴다")
    hcard(f, xs[1], sy, W, H, "sensor", "센서", "유온 센서")
    y0, y1 = cy + H / 2 + 8, sy - H / 2 - 8
    f.add(arrow([(xs[1], y0), (xs[1], y1)]))
    f.lab("감시된다", "", xs[1] + 72, (y0 + y1) / 2 - 19, 110)
    return f.fin(0, sy + H / 2)


def g3_13B1(name="새꼴3_13B1_세표기.svg"):
    """카디널리티 표기 세 줄: 이미 본 관계 셋으로 든다(놓인다 1:1 · 가진다 1:N · 쓴다 N:M). 왼쪽에 표기와 클래스 사이의 관계,
    오른쪽에 같은 꼴의 낮은 가로 카드와 화살표(화살표 수 = 표기). 1:N은 2호기 하나에서 구성 요소 셋으로, N:M은 같은 기종의 쿨러 팬 둘이
    저마다 팬 베어링 · 팬 축 씰 둘을 써서 양쪽 모두 여럿인 것이 보인다."""
    f = Fig2(name)
    hx, hw, LX, RX, W, H = 190, 340, 560, 1000, 250, 56
    y1, n, m = 28, (116, 188, 260), (348, 420)
    a0, a1 = LX + W / 2 + 8, RX - W / 2 - 8

    def notation(t, d, cy):
        f.lab(t, d, hx, cy - (LH_T + LH_D) / 2 - 6, hw, strong=True)
    for y in ((y1 + H / 2 + n[0] - H / 2) / 2, (n[2] + H / 2 + m[0] - H / 2) / 2):
        f.add([line(20, y, 1180, y, stroke=GREY, sw=2)])
    notation("1:1", "설비 → 놓인다 → 설치 위치", y1)
    hs(f, LX, y1, W, H, "equip", "1호기"); hs(f, RX, y1, W, H, "loc", "1번 자리")
    f.add(arrow([(a0, y1), (a1, y1)]))
    notation("1:N", "설비 → 가진다 → 구성 요소", n[1])
    hs(f, LX, n[1], W, H, "equip", "2호기")
    for i, (y, kind, nm) in enumerate(zip(n, ("cooler", "fan", "pump"), ("오일 쿨러", "쿨러 팬", "주 펌프"))):
        hs(f, RX, y, W, H, kind, nm)
        f.add(arrow([(a0, n[1] + (i - 1) * 12), (a1, y + (1 - i) * 4)]))
    mm = (m[0] + m[1]) / 2
    notation("N:M", "구성 요소 → 쓴다 → 부품", mm)
    hs(f, LX, m[0], W, H, "fan", "1호기 쿨러 팬"); hs(f, LX, m[1], W, H, "fan", "2호기 쿨러 팬")
    hs(f, RX, m[0], W, H, "bearing", "팬 베어링"); hs(f, RX, m[1], W, H, "seal", "팬 축 씰")
    f.add(arrow([(a0, m[0] - 8), (a1, m[0] - 8)]) + arrow([(a0, m[0] + 8), (a1, m[1] - 10)])
          + arrow([(a0, m[1] - 8), (a1, m[0] + 10)]) + arrow([(a0, m[1] + 8), (a1, m[1] + 8)]))
    return f.fin(0, m[1] + H / 2)


def g3_13B2(name="새꼴3_13B2_넘는연결.svg"):
    """카디널리티로 찾는 두 가지를 줄 하나에 하나씩 둔다. 윗줄은 넘치게 이은 곳(1번 자리에 1호기 · 2호기 두 대 — 두 화살표는 같은 색이고 ✕는 1번 자리 위에:
    그림은 어느 쪽이 잘못 이어졌는지 정하지 않는다 — 대본 「그림만 보고 1호기와 2호기 중 어느 쪽을 잘못 연결했는지까지 알 수는 없어요」, 2026-12-15 고침),
    아랫줄은 빠뜨린 곳(3호기는 놓인 자리가 없다 — 빈 점선 칸). 줄 아래 한 줄이 그 줄이 어긴 것이고, 맨 아래 굵은 한 줄이 가름이다."""
    f = Fig2(name)
    xs, W, H, ya, yb = (190, 600, 1010), 260, 84, 62, 232
    hcard(f, xs[0], ya, W, H, "equip", "설비", "1호기")
    hcard(f, xs[1], ya, W, H, "loc", "설치 위치", "1번 자리")
    hcard(f, xs[2], ya, W, H, "equip", "설비", "2호기")
    rel(f, xs[0] + W / 2 + 8, xs[1] - W / 2 - 8, ya, "놓인다 **1:1**", lift=62)
    rel(f, xs[2] - W / 2 - 8, xs[1] + W / 2 + 8, ya, "놓인다", lift=62)
    f.add(cross_badge(xs[1] + W / 2 - 4, ya - H / 2 + 4, 20))  # 1번 자리 카드의 오른쪽 위 모서리(넘친 곳)
    f.lab("", "1번 자리에 두 대가 놓였다 — **많아야 하나**를 넘었다", 600, ya + H / 2 + 8, 800)
    f.add([line(20, (ya + yb) / 2 + 12, 1180, (ya + yb) / 2 + 12, stroke=GREY, sw=2)])
    hcard(f, xs[0], yb, W, H, "equip", "설비", "3호기")
    f.add(dash_rect(xs[1] - W / 2, yb - H / 2, W, H, GREY, 3, 10, 8))
    f.lab("", "3호기는 놓인 자리가 없다 — **적어도 하나**를 못 채웠다", 600, yb + H / 2 + 8, 800)
    return f.fin(0, foot(f, "넘치게 이은 곳은 「많아야」가, 빠뜨린 곳은 「적어도」가 찾아 준다", yb + H / 2 + 8 + 5 + LH_D + 18))


def g3_14B1(name="새꼴3_14B1_하나로세기.svg"):
    """17장(무엇을 노드 하나로 둘지는 질문이 정한다): 같은 꼴의 가로 카드 넷. 왼쪽에 설비마다 하나씩인 오일 쿨러 셋(줄 왼쪽에 설비 이름을
    글로만), 오른쪽에 품번마다 하나인 쿨러 코어 하나. 쓴다 화살표 셋이 저마다 쿨러 코어로 모인다(화살표 수를 세는 꼴). 두 묶음 바로 아래에
    그 묶음을 그렇게 둔 물음(작은 줄)과 세는 단위(굵은 줄)를 같은 높이로 둔다. 칸이나 띠로 감싸지 않는다."""
    f = Fig2(name)
    W, H, LX, RX, ys = 300, 80, 380, 900, (40, 136, 232)
    for i, y in enumerate(ys):
        f.lab(f"{i + 1}호기", "", LX - W / 2 - 66, y - 19, 110)
        hcard(f, LX, y, W, H, "cooler", name="오일 쿨러")
        f.add(arrow([(LX + W / 2 + 8, y), (RX - W / 2 - 8, ys[1] + (i - 1) * 18)]))
    hcard(f, RX, ys[1], W, H, "core", name="쿨러 코어 CC-2040")
    f.lab("쓴다", "", (LX + RX) / 2, ys[1] - 46, 80)
    cy = ys[2] + H / 2 + 26
    for x, q, t in ((LX, "2호기 오일 쿨러를 언제 세척했나?", "오일 쿨러 한 대마다 노드 하나"), (RX, "어떤 쿨러 코어를 주문해야 하나?", "품번마다 노드 하나")):
        f.lab("", q, x, cy, 400)
        f.lab(t, "", x, cy + 26, 400)
    f.lab("", "실물 한 개가 아니라 주문할 제품을 나타낸다", RX, cy + 60, 400)
    return f.fin(0, cy + 60 + 5 + LH_D)


def g3_14B2(name="새꼴3_14B2_카디널리티.svg"):
    """18장(노드를 두는 법에 따라 달라지는 카디널리티): 회색 세로줄로 가른 같은 폭의 두 칸이고, 머리는 26장과 같은 꼴이다(열 위에 클래스,
    화살표 열 위에 관계 이름과 카디널리티). 왼쪽 가진다 1:N은 2호기 하나에서 오일 쿨러 · 쿨러 팬 · 주 펌프로 화살표 셋이 나간다(한쪽만 여럿).
    오른쪽 쓴다 N:M은 구성 요소 넷과 부품 셋을 같은 간격으로 둔다. 1 · 2호기의 오일 쿨러 둘이 쿨러 코어 하나에 모이고
    (부품 하나에 구성 요소 여럿), 1 · 2호기의 쿨러 팬 둘이 저마다 팬 베어링 · 팬 축 씰 둘을 쓴다. 쿨러 팬 하나에서 화살표 둘이 나가고
    팬 베어링 하나에 화살표 둘이 닿아, 양쪽 모두 여럿인 것이 엇갈린 화살표로 보인다(같은 기종이라 설비마다 쓰는 부품이 같다).
    오일 쿨러가 모두 쿨러 코어 하나만 쓰게 두어, 25 · 26장의 물음(갈아 끼울 부품의 품번 = CC-2040)과 어긋나지 않는다."""
    f = Fig2(name)
    W, H = 200, 60
    C1, C2, C3, C4 = 112, 458, 742, 1088
    R = (78, 166, 254, 342)
    my, cy = (R[0] + R[3]) / 2, (R[0] + R[1]) / 2
    Lr = (my - 112, my, my + 112)
    for x, nm in ((C1, "설비"), (C2, "구성 요소"), (C3, "구성 요소"), (C4, "부품")):
        f.lab("", f"**{nm}**", x, 4, 200)
    f.lab("가진다 **1:N**", "", (C1 + C2) / 2, 0, 150)
    f.lab("쓴다 **N:M**", "", (C3 + C4) / 2, 0, 170)
    end = R[3] + H / 2
    f.add([line(600, 40, 600, end, stroke=GREY, sw=3)])
    a0, a1, b0, b1 = C1 + W / 2 + 8, C2 - W / 2 - 8, C3 + W / 2 + 8, C4 - W / 2 - 8
    hs(f, C1, my, W, H, "equip", "2호기")
    for i, (y, kind, nm) in enumerate(zip(Lr, ("cooler", "fan", "pump"), ("오일 쿨러", "쿨러 팬", "주 펌프"))):
        hs(f, C2, y, W, H, kind, nm)
        f.add(arrow([(a0, my + (i - 1) * 16), (a1, y)]))
    for y, kind, nm, owner in zip(R, ("cooler", "cooler", "fan", "fan"), ("오일 쿨러",) * 2 + ("쿨러 팬",) * 2, ("1호기", "2호기") * 2):
        hs(f, C3, y, W, H, kind, nm, desc=owner)
    hs(f, C4, cy, W, H, "core", "쿨러 코어", desc="CC-2040")
    hs(f, C4, R[2], W, H, "bearing", "팬 베어링")
    hs(f, C4, R[3], W, H, "seal", "팬 축 씰")
    f.add(arrow([(b0, R[0]), (b1, cy - 9)]) + arrow([(b0, R[1]), (b1, cy + 9)]))
    f.add(arrow([(b0, R[2] - 9), (b1, R[2] - 9)]) + arrow([(b0, R[2] + 9), (b1, R[3] - 9)])
          + arrow([(b0, R[3] - 9), (b1, R[2] + 9)]) + arrow([(b0, R[3] + 9), (b1, R[3] + 9)]))
    return f.fin(0, end)


GRID_WIDE = (80, 172, 290, 385, 465, 505, 655, 780, 65)
GRID_TIGHT = (66, 160, 280, 372, 430, 466, 596, 692, 50)     # 왼쪽에 스키마 카드를 둘 때(29장)


def rec_grid3(f, gx, y0, rows, foot, geo=GRID_WIDE, mark_head="품번으로 찾으면"):
    """28 · 29장의 기록 격자(3차): 시스템 하나가 긴 칸 하나. 칸 안은 왼쪽부터 시스템 이름 · 오일 쿨러(원판과 굵은 식별자) · 쓴다 화살표 ·
    쿨러 코어(원판과 품번 · 교체 주기 값), 칸 밖 오른쪽이 맨 아래 굵은 줄의 물음에 그 오일 쿨러가 나오는지(✓ ✕)이고 그 위 머리글(mark_head)이
    그 표시가 무엇을 본 결과인지 말한다(28 · 29장은 찾기 결과, 32~36장의 「정의와 맞춰 보면」과 다른 표시).
    rows = (이름, 덧말, 품번, 주기, 거꾸로, 나옴, 다른 값 번호들) — 다른 값만 파란 글자로 쓴다. geo = 칸 안 자리들(이름 · 원판 · 식별자 ·
    화살표 두 끝 · 원판 · 값 · 칸 폭 · 표시까지 거리). 돌려주는 값: (줄 가운데 y들, 아래 y)."""
    cs, ci, cid, a0, a1, ck, cv = tuple(gx + v for v in geo[:7])
    wd, mk = geo[7], geo[8]
    f.lab("", "오일 쿨러(구성 요소) → 쓴다 → 쿨러 코어(부품)", (ci + ck) / 2, y0 + 12, 430)
    f.lab("", "품번" if rows[0][3] is None else "품번 · 교체 주기", cv, y0 + 12, 180)
    f.lab("", mark_head, gx + wd + mk, y0 + 12, 170)
    top, ys = y0 + 54, []
    for i, (name, sub, pno, cyc, rev, ok, hot) in enumerate(rows):
        cy = top + 38 + i * 92
        ys.append(cy)
        f.add([rect(gx, cy - 38, wd, 76, 20, fill=WHITE, stroke=NAVY, sw=3)])
        f.lab(name, sub, cs, cy - (LH_T + (LH_D if sub else 0)) / 2 - 6, 140)
        f.add(disc(ci, cy, 26, "cooler") + disc(ck, cy, 26, "core"))
        f.lab(f"EQ-0{i + 1}-COOLER", "", cid, cy - 19, 180)
        f.add(arrow([(a1, cy), (a0, cy)] if rev else [(a0, cy), (a1, cy)], BLUE if rev else NAVY))
        vals = " · ".join(f"**{v}**" if k in hot else v for k, v in ((1, pno), (2, cyc)) if v is not None)
        f.lab(vals, "", cv, cy - 19, 210)
        f.add((check_badge if ok else cross_badge)(gx + wd + mk, cy, 22))
    bot = ys[-1] + 38
    f.lab(foot, "", gx + (wd + mk + 22) / 2, bot + 14, 900)
    return ys, bot + 14 + 5 + LH_T


def g3_22A(name="새꼴3_22A_의미불일치_격자.svg"):
    """28장: 기록 격자. 세 시스템이 서로 다른 오일 쿨러 셋(식별자)을 같은 이름으로 적었지만, 기준 줄(설비 대장)과 다른 값은 모두 파란 글씨이고
    (부품 목록의 cc2040과 1년, 정비 기록의 빈 품번) 정비 기록은 화살표가 파랗게 거꾸로 간다. 줄 끝 ✓ ✕는 품번으로 찾았을 때 그 오일 쿨러가 나오는지다."""
    f = Fig2(name)
    _, bot = rec_grid3(f, 166, 0, ROWS22, "세 대 모두 같은 쿨러 코어를 쓰는데, 품번 CC-2040으로 찾으면 한 대만 나온다")
    return f.fin(0, bot)


def g3_23B1(name="새꼴3_23B1_스키마대로적은기록.svg"):
    """29장: 왼쪽 파란 세로 카드 하나가 온톨로지 스키마이고 카드 아래 띠의 작은 네 줄이 그 스키마가 정한 것(28장에서 어긋났던 넷: 품번 표기 · 빈 품번 · 교체 주기 · 쓴다의 방향)이다.
    화살촉 없는 가는 남색 갈래(fan_out)가 오른쪽 격자의 세 줄을 그 정의에 묶는다. 세 줄은 28장과 같은 꼴이되 값과 방향이 같아졌고,
    줄 끝 표시 위 머리글이 28장과 같으며 모두 ✓다(맨 아래 굵은 줄: 세 대 다 나온다)."""
    f = Fig2(name)
    gx, geo = 392, GRID_TIGHT
    f.lab("인스턴스 데이터", "Instance Data", gx + geo[7] / 2, 0, 300, strong=True)
    ys, bot = rec_grid3(f, gx, 62, ROWS23, "품번 CC-2040으로 찾으면 세 대 다 나온다", geo)
    cbot, _ = vcard(f, 177, ys[1] - 164, 338, VR, "sheet", "", "온톨로지 스키마", hot=True, desc="Ontology Schema",
                    band=(3.6, "품번: 대문자 · 가운데에 빼기 표시 / 품번은 꼭 적는다 / 쓴다: 구성 요소 → 부품"))
    fan_out(f, 346, gx, list(ys), ys[1])
    return f.fin(0, max(bot, cbot))


def g3_45B1(name="새꼴3_45B1_패턴표기.svg"):
    """45장 첫 장: 코드 한 줄 위에 같은 꼴 · 같은 폭의 풀이 카드 셋(레이블 · 속성 · 변수)을 코드 상자 폭 안에 둔다. 레이블과 변수는
    점선이 곧게 내려가고, 속성은 :Asset과 붙어 있어 카드 둘이 나란히 설 자리가 없으므로 한 번만 꺾는다. 변수 c는 파란 글자와 넓힌 밑줄."""
    f = Fig2(name)
    h, cy = 96, 192
    f.add([rect(170, cy - 38, 860, 76, 18, fill=LIGHT, stroke=NAVY, sw=2.5)])
    sp = code_line(f, P1, 600, cy, hi_at=(P1.index("(c:") + 1, 1), dy=-10)
    c0, c1 = sp("(c:", 1, 1)
    toks = (sp(":Asset"), sp("{code: 'EQ-02'}"), ((c0 + c1) / 2 - 17, (c0 + c1) / 2 + 17))
    callouts(f, toks, cy, tuple((x, *NOTE45[i]) for x, i in ((310, 0), (560, 1), (810, 3))), 0, h, 230, up=True, dy=-10)
    return f.fin(0, cy + 38)


def g3_45B2(name="새꼴3_45B2_거꾸로적기.svg"):
    """45장 둘째 장: 2차 그림 그대로."""
    return g45B2(name)


# ───────────────────────── 1단원 새 꼴(4~20장을 다시 짠 최종 그림 「카드_*.svg」) ─────────────────────────
# 3차 견본의 꼴을 단원 전체에 쓴다. 카드의 문법:
#   · 인스턴스 카드 = 아이콘 원판 + 클래스(작은 파랑) + 이름(굵게). 값은 이름 아래 굵은 줄이나 「속성 | 값」 줄로.
#   · 클래스 카드 = 빈 테두리 원 + 클래스 이름(파랑). 속성은 그 아래 속성 이름 칸으로.
#   · 파란 점선 = 대응(인스턴스 → 클래스 「속한다」, 이름 → 인스턴스), 속이 빈 삼각 화살촉 = 「한 종류다」(하위 → 상위),
#     속이 찬 넓은 하늘색 화살표 = 상속(상위 → 하위로 속성을 물려받는다), 회색 = 이어지지 못한 연결.
#   · 물음과 그 결과는 그림 맨 아래 굵은 한 줄로 둔다.

def vc(f, cx, top, w, kind, cls, name, lines=(), hot=False, r=VR):
    """세로 인스턴스 카드. lines = 이름 아래 굵은 값 줄 (글, 파랑인가). 돌려주는 값: (카드 아래 y, 원판 가운데 y)."""
    dcy = top + 18 + r
    y = dcy + r + 14
    if cls:
        f.lab("", f"**{cls}**", cx, y, w - 24)
        y += 28
    f.lab(name, "", cx, y, w - 20)
    y += 32
    for t, blue in lines:
        f.lab(t, "", cx, y, w - 12, strong=blue)
        y += 30
    bot = y + 14
    f.add(box(cx - w / 2, top, w, bot - top, hot) + disc(cx, dcy, r, kind, hot))
    return bot, dcy


def hc(f, cx, cy, w, h, kind, cls, name, extra="", blue=True):
    """가로 인스턴스 카드(왼쪽 큰 원판, 오른쪽에 클래스 · 이름 · 굵은 파란 값 줄)."""
    x0, r = cx - w / 2, min(h / 2 - 12, 42)
    f.add(box(x0, cy - h / 2, w, h, r=20) + disc(x0 + 14 + r, cy, r, kind))
    tx0 = x0 + 14 + 2 * r + 8
    tx, tw = (tx0 + cx + w / 2) / 2, cx + w / 2 - tx0 - 6
    y = cy - (28 + LH_T + (30 if extra else 0)) / 2 - (6 if extra else 3)
    f.lab("", f"**{cls}**", tx, y, tw)
    f.lab(name, "", tx, y + 28, tw)
    if extra:
        f.lab(extra, "", tx, y + 58, tw, strong=blue)


def chip(f, x, y, w, text, blue=False, h=46):
    """속성 이름 칸 하나."""
    f.add([rect(x, y, w, h, 10, fill=SKY if blue else GREY, stroke="none", sw=0)])
    f.lab(text, "", x + w / 2, y + h / 2 - 19, w - 10)


def prow(f, x, y, w, item, val="", *, hot=False, empty=False, mark=False, edge=False, item_w=124, h=46):
    """「속성 | 값」 한 줄. empty면 값 칸이 빈 점선 칸, mark면 값이 채워졌다는 표시(✓)만 둔다."""
    f.add([rect(x, y, item_w, h, 10, fill=GREY, stroke="none", sw=0)])
    vx, vw = x + item_w + 8, w - item_w - 8
    if empty:
        f.add(dash_rect(vx, y, vw, h, GREY, 3, 8, 6))
    else:
        f.add([rect(vx, y, vw, h, 10, fill=WHITE, stroke=BLUE if hot or edge else NAVY, sw=3 if hot or edge else 2)])
    f.lab(item, "", x + item_w / 2, y + h / 2 - 19, item_w - 6)
    if val:
        f.lab(val, "", vx + vw / 2, y + h / 2 - 19, vw - 6, strong=hot)
    if mark:
        f.add(check_badge(vx + vw / 2, y + h / 2, 13))


def icard(f, cx, top, w, kind, cls, name, rows, r=46, rows_n=0, center=False):
    """속성 줄이 있는 인스턴스 카드. rows = prow에 넘길 dict들. 돌려주는 값: (아래 y, 원판 가운데 y, 줄 가운데 y들).
    원판 · 클래스 · 이름 덩어리는 칸보다 9 위에 둔다(이름 줄과 첫 칸 사이를 클래스 카드의 이름과 첫 칸 사이만큼 벌린다).
    center면 rows_n으로 키운 카드에서 덩어리 전체를 빈 칸 수의 절반만큼 내려 카드 세로 가운데에 둔다."""
    sh = (max(len(rows), rows_n) - len(rows)) * 28 if center else 0
    dcy = top + 11 + r + sh
    y = dcy + r + 8
    f.lab("", f"**{cls}**", cx, y, w - 24)
    f.lab(name, "", cx, y + 28, w - 20)
    y += 28 + 32 + 10 + 9
    bot = y - sh + max(len(rows), rows_n) * 56 + 6
    f.add(box(cx - w / 2, top, w, bot - top) + disc(cx, dcy, r, kind))
    ys = []
    for row in rows:
        prow(f, cx - w / 2 + 16, y, w - 32, **row)
        ys.append(y + 23)
        y += 56
    return bot, dcy, ys


def ccard(f, cx, top, w, name, chips, hot=False):
    """클래스 카드: 빈 테두리 원과 클래스 이름 한 줄, 그 아래 속성 이름 칸들 (글, 파랑인가). 돌려주는 값: 아래 y."""
    h, x0 = 68 + len(chips) * 56 + 4, cx - w / 2
    f.add(box(x0, top, w, h, hot, r=20) + [circle(x0 + 38, top + 34, 20, fill=WHITE, stroke=NAVY, sw=3)])
    f.lab(name, "", cx + 24, top + 34 - 19, w - 110, strong=True)
    for i, (t, blue) in enumerate(chips):
        chip(f, x0 + 14, top + 68 + i * 56, w - 28, t, blue)
    return top + h


def foot(f, text, y, cx=600, w=1100):
    """그림 맨 아래 굵은 결론 한 줄. 돌려주는 값: 아래 y."""
    f.lab(text, "", cx, y, w)
    return y + 5 + LH_T


def u05():
    """5장: 위 띠는 클래스 셋과 관계 유형 둘(관계 그림에서 원마다 붙인 종류), 아래는 그 클래스에 속하는 인스턴스 카드 셋.
    같은 가로 자리를 파란 점선(속한다)으로 잇는다. 확정 덱은 맨 아래 결론 줄을 두지 않으므로 라벨은 내지 않고, 그 줄 높이만 그림에 남긴다
    (무엇을 하나로 셀지는 17장이 세운다). 라벨을 다시 넣으면 --덱맞춤이 5장에 화면에 없는 요소를 끼워 넣는다."""
    f = Fig2("카드_클래스와인스턴스.svg")
    xs, ky, W = (420, 720, 1020), 64, 180
    f.add(band_rect(0, 128, PALE))
    f.lab("클래스", "Class / 같은 성질의 대상을 / 묶은 갈래(종류)", 160, ky - 60, 300)
    for x, nm in zip(xs, ("설비", "부품", "센서")):
        hcard(f, x, ky, W, 64, "none", name=nm, ring=True, strong=True)
    top = 168
    for x, kind, nm in zip(xs, ("equip", "cooler", "sensor"), ("1호기", "오일 쿨러", "유온 센서")):
        bot, dcy = vc(f, x, top, W, kind, "", nm)
        f.add(dash_arrow([(x, top - 8), (x, ky + 40)], BLUE, 4, 13, 8, 6))
    f.lab("인스턴스", "Instance", 160, dcy - 30, 220, strong=True)
    for (a, b), nm in zip(((0, 1), (1, 2)), ("가진다", "감시된다")):
        rel(f, xs[a] + W / 2 + 8, xs[b] - W / 2 - 8, ky, nm)
        rel(f, xs[a] + W / 2 + 8, xs[b] - W / 2 - 8, dcy, nm)
    return f.fin(0, bot)


def u06a():
    return g3_06B1("카드_구성요소와부품.svg")


def u06b():
    return g3_06B2("카드_설비한대_네인스턴스.svg")


def three_coolers(f, ids=False, r=52):
    """7 · 8장: 같은 기종 설비 세 대의 오일 쿨러(이름이 같은 인스턴스 셋). ids면 이름 아래에 식별자를 파란 굵은 줄로."""
    xs = (220, 600, 980)
    for i, x in enumerate(xs):
        f.lab(f"{i + 1}호기", "", x, 0, 120)
        bot, _ = vc(f, x, 46, 230, "cooler", "구성 요소", "오일 쿨러", ((f"EQ-0{i + 1}-COOLER", True),) if ids else (), r=r)
    return xs, bot


def u07():
    """7장: 이름이 같은 오일 쿨러 셋과, 이름만 적은 정비 기록. 기록에서 세 카드로 가는 줄은 회색 점선(어느 것인지 가리키지 못한다)."""
    f = Fig2("카드_같은이름_기록.svg")
    xs, bot = three_coolers(f)
    ry, by = bot + 106, bot + 30
    hcard(f, 600, ry, 330, 92, "doc", "정비 기록", "오일 쿨러 세척")
    f.add(dash_line(600, ry - 52, 600, by, GREY, 3.5, 8, 6) + dash_line(xs[0], by, xs[2], by, GREY, 3.5, 8, 6))
    for x in xs:
        f.add(dash_arrow([(x, by), (x, bot + 6)], GREY, 3.5, 13, 8, 6))
    return f.fin(0, foot(f, "세 대 가운데 어느 오일 쿨러의 기록인지 알 수 없다", ry + 46 + 22))


def u08a(name="카드_식별자_기록.svg", tail=""):
    """8장 첫 장: 같은 세 카드에 식별자를 붙이면, 식별자를 적은 기록이 그 인스턴스 하나만 가리킨다(남색 화살표 하나)."""
    f = Fig2(name)
    xs, bot = three_coolers(f, ids=True)
    ry = bot + 108
    hcard(f, 600, ry, 380, 92, "doc", "정비 기록", "EQ-02-COOLER 세척")
    f.add(arrow([(600, ry - 58), (600, bot + 8)]))
    end = ry + 46
    if tail:
        end = foot(f, tail, end + 12)
    return f.fin(0, end)


def u08b():
    """8장 둘째 장: 오일 쿨러 인스턴스 카드 하나. 이름과 다른 이름(열교환기) 두 줄이 「이름 쪽」 한 묶음(왼쪽 묶음 줄)에 들고,
    식별자 줄은 그 아래에 따로 있다. 다른 이름 줄만 파랗다(이 장에서 푸는 용어)."""
    f = Fig2("카드_다른이름.svg")
    cx, w, r = 620, 520, 46
    dcy, y = 16 + r, 16 + 2 * r + 12
    rows = (("이름", "오일 쿨러", False), ("다른 이름", "열교환기", True))
    y0 = y + 28 + 12
    yid = y0 + len(rows) * 56 + 14
    bot = yid + 56 + 6
    f.add(box(cx - w / 2, 0, w, bot) + disc(cx, dcy, r, "cooler"))
    f.lab("", "**구성 요소**", cx, y, w - 24)
    for i, (item, val, hot) in enumerate(rows):
        prow(f, cx - w / 2 + 16, y0 + i * 56, w - 32, item, val, hot=hot, item_w=140)
    y1 = y0 + len(rows) * 56 - 10
    bx = cx - w / 2 - 22
    f.add([path(f"M {bx + 12},{y0} L {bx},{y0} L {bx},{y1} L {bx + 12},{y1}", sw=3)])
    f.lab("찾을 때 쓰는 이름", "", bx - 70, (y0 + y1) / 2 - LH_T - 8, 120)
    prow(f, cx - w / 2 + 16, yid, w - 32, "식별자", "EQ-02-COOLER", item_w=140)
    return f.fin(0, foot(f, "이름은 찾을 때 쓰고, 식별자는 한 대를 구별할 때 쓴다", bot + 16, cx=cx))


def u09():
    """9장: 왼쪽 클래스 카드는 속성 이름만 정하고, 오른쪽 인스턴스 카드가 그 속성에 값을 채운다(파란 값 칸 = 속성값)."""
    f = Fig2("카드_속성값_채우기.svg")
    bot, dcy, ys = icard(f, 920, 0, 400, "sensor", "센서", "유온 센서",
                         ({"item": "측정 단위", "val": "℃", "hot": True}, {"item": "측정 범위", "val": "0~120 ℃", "hot": True}))
    cb = ccard(f, 280, ys[0] - 23 - 68, 360, "센서", (("측정 단위", False), ("측정 범위", False)))
    my = (ys[0] + ys[1]) / 2
    rel(f, 280 + 180 + 10, 920 - 200 - 10, my, "속성값을 적는다")
    f.lab("클래스는 속성만 정한다", "", 280, bot + 12, 360)
    f.lab("속성값은 인스턴스마다 적는다", "", 920, bot + 12, 400)
    return f.fin(0, bot + 12 + 5 + LH_T)


Q10 = "이 오일 쿨러를 감시하는 센서의 측정 단위를 물으면 "


def u10():
    """10장: 오일 쿨러 카드에 식별자 칸과, 센서 이름을 글자로 적은 칸. 그 칸에서 유온 센서 카드의 단위 칸으로 가는 길은 회색 화살표가
    ✕에 걸리고, 걸린 까닭 둘이 ✕ 위아래에 붙는다."""
    f = Fig2("카드_글자센서_끊김.svg")
    bot, _, ya = icard(f, 230, 0, 380, "cooler", "구성 요소", "오일 쿨러", ({"item": "식별자", "val": "EQ-02-COOLER"}, {"item": "센서", "val": "유온 센서"}))
    icard(f, 970, 0, 380, "sensor", "센서", "유온 센서", ({"item": "측정 범위", "val": "0~120 ℃"}, {"item": "측정 단위", "val": "℃"}))
    y = ya[1]
    f.add(arrow([(430, y), (770, y)], GREY) + cross_badge(600, y, 22))
    f.lab("건너갈 길이 없다", "", 600, y - 64, 330)
    f.lab("이름만 적혀 있다", "", 600, y + 27, 330)
    return f.fin(0, foot(f, Q10 + "찾지 못한다", y + 96))


def u11():
    """11장: 앞 장과 같은 두 카드에서 센서 칸만 빠지고 감시된다 화살표가 생겼다. 화살표가 객체 간 관계, 파란 테두리 칸들이 데이터 속성이고
    (가는 남색 지시선), 화살표를 건너 단위 칸(파란 값)에서 답을 읽는다."""
    f = Fig2("카드_속성과관계.svg")
    bot, dcy, ya = icard(f, 230, 0, 380, "cooler", "구성 요소", "오일 쿨러", ({"item": "식별자", "val": "EQ-02-COOLER", "edge": True},), rows_n=2, center=True)
    _, _, yb = icard(f, 970, 0, 380, "sensor", "센서", "유온 센서", ({"item": "측정 범위", "val": "0~120 ℃", "edge": True}, {"item": "측정 단위", "val": "℃", "hot": True}))
    rel(f, 430, 770, dcy, "감시된다")
    f.lab("객체 간 관계", "Object Property", 600, dcy + 18, 300, strong=True)
    y = ya[0]
    f.lab("데이터 속성", "Data Property", 600, y - (LH_T + LH_D) / 2 - 6, 200, strong=True)
    f.add([line(426, y, 520, y, sw=2), line(680, y, 774, y, sw=2)])
    return f.fin(0, foot(f, Q10 + "℃가 나온다", yb[1] + 96))


def u12():
    """12장: 위 띠는 클래스 둘과 그 사이에 한 번 정한 관계 유형(파란 화살표와 이름, 그 아래 용어), 아래 세 줄은 세 설비의 인스턴스가
    같은 이름 · 같은 방향으로 이어진 관계."""
    f = Fig2("카드_관계유형_세줄.svg")
    LX, RX, W, ky = 540, 1000, 280, 60
    f.add(band_rect(0, 152, PALE))
    f.lab("클래스", "Class", 190, ky - 30, 220)
    for x, nm in ((LX, "구성 요소"), (RX, "센서")):
        hcard(f, x, ky, W, 64, "none", name=nm, ring=True, strong=True)
    a0, a1 = LX + W / 2 + 8, RX - W / 2 - 8
    f.add(arrow([(a0, ky), (a1, ky)], BLUE))
    f.lab("감시된다", "", (a0 + a1) / 2, ky - 46, a1 - a0 + 16, strong=True)
    f.lab("관계 유형", "Relationship Type", (a0 + a1) / 2, ky + 12, a1 - a0 + 16, strong=True)
    ys = (216, 308, 400)
    for i, y in enumerate(ys):
        hs(f, LX, y, W, 64, "cooler", "오일 쿨러", desc=f"{i + 1}호기")
        hs(f, RX, y, W, 64, "sensor", "유온 센서", desc=f"{i + 1}호기")
        rel(f, a0, a1, y, "감시된다")
    f.lab("인스턴스", "Instance", 190, ys[1] - 30, 220)
    return f.fin(0, foot(f, "세 오일 쿨러 모두 「감시된다」를 따라가면 각각의 유온 센서에 닿는다", ys[2] + 32 + 14))


def u13a():
    return g3_13B1("카드_카디널리티_표기셋.svg")


def u13b():
    return g3_13B2("카드_카디널리티_넘는연결.svg")


def u14a():
    return g3_14B1("카드_세는단위.svg")


def u14b():
    return g3_14B2("카드_세는단위_카디널리티.svg")


def part_blank(f, cx, top, w):
    """16장: 자기 속성 셋을 구성 요소 하나에 둔 오일 쿨러 인스턴스. 냉각 용량만 채워지고 두 칸은 빈 점선 칸. 돌려주는 값: 아래 y."""
    bot, _, _ = icard(f, cx, top, w, "cooler", "구성 요소", "오일 쿨러",
                      ({"item": "냉각 용량", "mark": True}, {"item": "토출 유량", "empty": True}, {"item": "회전수", "empty": True}))
    return bot


def part_repeat(f, xs, top, w):
    """16장: 펌프 · 쿨러 · 팬을 따로 나눈 클래스 카드 셋. 셋이 거듭 적은 공통 속성 칸만 파랗다. 돌려주는 값: 아래 y."""
    for x, nm, own in zip(xs, ("펌프", "쿨러", "팬"), ("토출 유량", "냉각 용량", "회전수")):
        bot = ccard(f, x, top, w, nm, (("식별자 · 이름", True), (own, False)))
    return bot


def u16a():
    """16장 첫 장: 왼쪽 클래스 카드 하나에 자기 속성 셋을 모두 두면, 오른쪽 오일 쿨러 인스턴스에 쓰지 않는 빈 칸 둘이 붙는다."""
    f = Fig2("카드_자기속성_빈칸.svg")
    bot = part_blank(f, 900, 0, 400)
    ccard(f, 290, bot - 6 - 3 * 56 - 68, 360, "구성 요소", (("냉각 용량", False), ("토출 유량", False), ("회전수", False)))
    rel(f, 290 + 190, 900 - 210, bot - 6 - 56 * 1.5 - 5, "오일 쿨러를 적으면")
    return f.fin(0, foot(f, "오일 쿨러에는 토출 유량과 회전수를 적지 않는다", bot + 14))


def u16b():
    """16장 둘째 장: 클래스를 따로 나눈 카드 셋. 파란 칸(공통 속성)이 세 번 되풀이된다."""
    f = Fig2("카드_자기속성_거듭적기.svg")
    bot = part_repeat(f, (220, 600, 980), 0, 300)
    return f.fin(0, foot(f, "공통 속성을 클래스마다 거듭 정한다", bot + 14))


def u17a():
    """22장(클래스 계층과 상속): 위 가운데에 상위 클래스 카드(공통 속성, 파란 칸), 아래에 하위 클래스 카드 셋(자기 속성). 세 하위 카드에서
    올라온 줄기를 하나로 모아 속이 빈 삼각 화살촉으로 잇고, 그 선은 줄기 왼쪽의 「한 종류다」로 읽는다(하위 → 상위). 줄기 오른쪽의 넓은
    하늘색 화살표는 거꾸로 위에서 아래로 내려가는 상속이다(상위 클래스의 속성을 하위 클래스가 물려받는다). 왼쪽에 줄마다 그 줄의 이름
    (상위 클래스 · 하위 클래스)과 영문 · 함께 쓰는 이름(부모 클래스 · 자식 클래스), 맨 아래에 이 구조 전체의 이름(클래스 계층)."""
    f = Fig2("카드_상속_나무.svg")
    cx, w = 720, 270
    xs = (cx - 300, cx, cx + 300)
    b1 = ccard(f, cx, 0, w, "구성 요소", (("식별자 · 이름", True),), hot=True)
    t2 = b1 + 136
    bus = t2 - 30
    for x, nm, own in zip(xs, ("펌프", "쿨러", "팬"), ("토출 유량", "냉각 용량", "회전수")):
        b2 = ccard(f, x, t2, w, nm, ((own, False),))
        f.add([line(x, t2 - 6, x, bus, sw=4)])
    f.add([line(xs[0], bus, xs[2], bus, sw=4), line(cx, bus, cx, b1 + 26, sw=4)] + tri_head(cx, b1 + 6, -math.pi / 2, NAVY, 22))
    gm = (b1 + 26 + bus) / 2
    f.lab("한 종류다", "", cx - 82, gm - 19, 130)
    f.add(flow(cx + 46, b1 + 16, cx + 46, bus - 14))
    f.lab("상속", "Inheritance", cx + 156, gm - 30, 170, strong=True)
    f.lab("상위 클래스", "Superclass", 150, b1 / 2 - 30, 260, strong=True)
    f.lab("하위 클래스", "Subclass", 150, (t2 + b2) / 2 - 30, 260, strong=True)
    f.lab("클래스 계층", "Class Hierarchy · 클래스를 「한 종류다」로 이은 구조", cx, b2 + 14, 600, strong=True)
    return f.fin(0, b2 + 14 + 5 + LH_T + LH_D)


def u17b():
    """23장: 오일 쿨러 인스턴스는 쿨러에 속하고, 쿨러는 구성 요소의 한 종류다(속이 빈 삼각 화살촉). 그 아래 넓은 하늘색 화살표가 거꾸로 가는 상속이다. 인스턴스의 두 칸이 두 클래스의 칸과 같은 색이다
    (파랑 = 구성 요소에게 물려받은 공통 속성, 회색 = 쿨러의 자기 속성)."""
    f = Fig2("카드_상속_인스턴스.svg")
    x0, x1, x2, w = 170, 580, 1030, 280
    dcy, y = 57, 57 + 46 + 8
    f.lab("", "**쿨러**", x0, y, w - 24)
    f.lab("오일 쿨러", "", x0, y + 28, w - 20)
    y += 9
    bot = y + 126 + 46 + 14
    f.add(box(x0 - w / 2, 0, w, bot) + disc(x0, dcy, 46, "cooler"))
    chip(f, x0 - w / 2 + 14, y + 70, w - 28, "식별자 · 이름", True)
    chip(f, x0 - w / 2 + 14, y + 126, w - 28, "냉각 용량")

    my = bot / 2
    ccard(f, x1, my - 64, w, "쿨러", (("냉각 용량", False),))
    ccard(f, x2, my - 64, w, "구성 요소", (("식별자 · 이름", True),))
    a0, a1 = x0 + w / 2 + 8, x1 - w / 2 - 8
    f.add(dash_arrow([(a0, my), (a1, my)], BLUE, 4, 13, 8, 6))
    f.lab("속한다", "", (a0 + a1) / 2, my - 46, 130)
    b0, b1 = x1 + w / 2 + 8, x2 - w / 2 - 8
    f.add([line(b0, my, b1 - 22, my, sw=4)] + tri_head(b1, my, 0, NAVY, 22))
    f.lab("한 종류다", "", (b0 + b1) / 2, my - 46, 130)
    f.add(flow(b1 - 8, my + 30, b0 + 8, my + 30))
    f.lab("상속", "", (b0 + b1) / 2, my + 52, 130)
    return f.fin(0, foot(f, "오일 쿨러는 쿨러의 인스턴스이면서 구성 요소의 인스턴스다", bot + 14))


def u18():
    """18장: 위 띠는 클래스(설비 → 가진다 → 구성 요소, 쿨러 ▷ 구성 요소), 아래는 인스턴스(2호기 → 가진다 → 오일 쿨러).
    세 연결에 ① ② ③과 메시지의 낱말을 붙이고, 그 연결이 무엇과 무엇을 잇는지는 작은 글로 둔다."""
    f = Fig2("카드_세연결.svg")
    xs, W, H, ky, iy = (250, 640, 1030), 230, 72, 86, 298
    f.add(band_rect(0, 140, PALE))
    f.lab("", "**클래스**", 78, ky - 13, 110)
    f.lab("", "**인스턴스**", 78, iy - 13, 110)
    for x, nm in zip(xs, ("설비", "구성 요소", "쿨러")):
        hcard(f, x, ky, W, 64, "none", name=nm, ring=True, strong=True)
    b0, b1 = xs[2] - W / 2 - 8, xs[1] + W / 2 + 8
    f.add([line(b0, ky, b1 + 22, ky, sw=4)] + tri_head(b1, ky, math.pi, NAVY, 22))
    f.lab("① 한 종류다", "클래스와 클래스", (b0 + b1) / 2 + 6, ky - 78, 166)
    hcard(f, xs[0], iy, W, H, "equip", name="2호기")
    hcard(f, xs[2], iy, W, H, "cooler", name="오일 쿨러")
    a0, a1 = xs[0] + W / 2 + 8, xs[2] - W / 2 - 8
    f.add(arrow([(a0, iy), (a1, iy)]))
    f.lab("③ 가진다", "오일 쿨러는 2호기의 **일부다** · 두 인스턴스", (a0 + a1) / 2, iy - 68, 420)
    f.add(dash_arrow([(xs[2], iy - H / 2 - 8), (xs[2], ky + 40)], BLUE, 4, 13, 8, 6))
    f.lab("② 속한다", "인스턴스와 클래스", xs[2] + 82, (iy - H / 2 + ky + 32) / 2 - 30, 130)
    return f.fin(0, iy + H / 2)


def u19():
    """19장: 같은 가로 카드 다섯. 파란 화살표가 물음을 따라간 길(① 가진다 → ② 쓴다), 쿨러 코어 카드의 파란 줄이 읽은 속성값(③ 품번).
    2호기가 가진 다른 구성 요소 둘은 같은 꼴의 카드로 아래에 두고 남색 화살표로 잇는다."""
    f = Fig2("카드_품번_길.svg")
    xs, W, H, ys = (160, 600, 1040), 310, 116, (58, 198, 338)
    hc(f, xs[0], ys[0], W, H, "equip", "설비", "2호기")
    hc(f, xs[1], ys[0], W, H, "cooler", "구성 요소", "오일 쿨러")
    hc(f, xs[2], ys[0], W, H, "core", "부품", "쿨러 코어", "③ 품번 CC-2040")
    hc(f, xs[1], ys[1], W, H, "fan", "구성 요소", "쿨러 팬")
    hc(f, xs[1], ys[2], W, H, "pump", "구성 요소", "주 펌프")
    rel(f, xs[0] + W / 2 + 8, xs[1] - W / 2 - 8, ys[0], "① 가진다", BLUE)
    rel(f, xs[1] + W / 2 + 8, xs[2] - W / 2 - 8, ys[0], "② 쓴다", BLUE)
    for y in ys[1:]:
        f.add(arrow([(xs[0], ys[0] + H / 2 + 6), (xs[0], y), (xs[1] - W / 2 - 8, y)]))
    return f.fin(0, foot(f, "2호기 오일 쿨러에 갈아 끼울 부품의 품번을 물으면 CC-2040이 나온다", ys[2] + H / 2 + 14))


def u20():
    """20장: 14장 둘째 장과 같은 격자에 4호기 줄을 더했다. 더한 카드 둘만 파랗고 그 안에 식별자를 함께 적는다. 새 오일 쿨러도
    있던 쿨러 코어로 이어진다. 열 머리(클래스와 관계 유형)는 그대로다."""
    f = Fig2("카드_설비한대더.svg")
    XE_, XC_, XP_, W, H = 175, 600, 1025, 300, 64
    for x, nm in ((XE_, "설비"), (XC_, "구성 요소"), (XP_, "부품")):
        f.lab("", f"**{nm}**", x, 4, 200)
    f.lab("가진다", "", (XE_ + XC_) / 2, 0, 120)
    f.lab("쓴다", "", (XC_ + XP_) / 2, 0, 120)
    R = (78, 166, 254, 352)
    a0, a1, b0, b1 = XE_ + W / 2 + 8, XC_ - W / 2 - 8, XC_ + W / 2 + 8, XP_ - W / 2 - 8
    cy = (R[1] + R[2]) / 2
    for i, y in enumerate(R):
        new = i == 3
        hh = H + 20 if new else H
        hs(f, XE_, y, W, hh, "equip", f"{i + 1}호기", hot=new, desc="**EQ-04**" if new else "", r=H / 2 - 7)
        hs(f, XC_, y, W, hh, "cooler", "오일 쿨러", hot=new, desc="**EQ-04-COOLER**" if new else "", r=H / 2 - 7)
        f.add(arrow([(a0, y), (a1, y)]) + arrow([(b0, y), (b1, cy + (i - 1.5) * 16)]))
    hs(f, XP_, cy, W, H, "core", "쿨러 코어 CC-2040")
    return f.fin(0, foot(f, "4호기 오일 쿨러에 갈아 끼울 부품의 품번을 물어도 같은 길로 CC-2040이 나온다", R[3] + H / 2 + 10 + 16))


# ───────────────────────── 2단원 새 꼴(21~34장을 다시 짠 최종 그림 「카드_*.svg」) ─────────────────────────
# 1단원의 카드 문법을 그대로 잇는다. 이 단원에서 더한 꼴:
#   · 정의 카드 = 머리(클래스면 빈 테두리 원과 파란 이름) + 「칸 | 정한 것」 줄. 스키마에 적는 것은 늘 이 꼴.
#   · 기록 줄 = 아이콘 원판 · 이름 · 적은 값, 줄 끝에 ✓ ✕(정의를 지켰는가). 정의 카드에서 기록 줄로 파란 점선이 간다.

def dcard(f, cx, top, w, name, rows, ring=True, item_w=124):
    """정의 카드. rows = prow에 넘길 dict들. 돌려주는 값: (아래 y, 줄 가운데 y들)."""
    h, x0 = 68 + len(rows) * 56 + 4, cx - w / 2
    f.add(box(x0, top, w, h, r=20))
    if ring:
        f.add([circle(x0 + 38, top + 34, 20, fill=WHITE, stroke=NAVY, sw=3)])
        f.lab(name, "", cx + 24, top + 15, w - 110, strong=True)
    else:
        f.lab(name, "", cx, top + 15, w - 30)
    ys = []
    for i, row in enumerate(rows):
        prow(f, x0 + 14, top + 68 + i * 56, w - 28, item_w=item_w, **row)
        ys.append(top + 68 + i * 56 + 23)
    return top + h, ys


def rrow(f, x0, cy, w, kind, name, val, ok, nw=120, h=68):
    """기록 한 줄: 아이콘 원판 · 이름 · 적은 값(정의와 다른 값은 **파랑**), 줄 끝에 ✓ ✕."""
    f.add(box(x0, cy - h / 2, w, h, r=18) + disc(x0 + 12 + 24, cy, 24, kind))
    f.lab(name, "", x0 + 68 + nw / 2, cy - 19, nw)
    f.lab(val, "", x0 + 68 + nw + (w - 76 - nw) / 2, cy - 19, w - 76 - nw)
    f.add((check_badge if ok else cross_badge)(x0 + w + 40, cy, 22))


def fan_out(f, x0, x1, ys, my):
    """정의 카드(오른쪽 끝 x0, 가운데 y my)와 그 정의에 맞춰 보는 기록 줄들(왼쪽 끝 x1)을 묶는 갈래. 화살촉 없는 가는 남색 선이다
    (13 · 38장의 가리키는 선과 같은 꼴). 관계(남색 화살표)도 속한다(파란 점선 화살표)도 아니라서 그 둘과 다른 꼴로 둔다."""
    bx = (x0 + x1) / 2
    f.add([line(x0 + 6, my, bx, my, sw=2), line(bx, min(ys + [my]), bx, max(ys + [my]), sw=2)])
    f.add([line(bx, y, x1 - 6, y, sw=2) for y in ys])


def u2_22():
    return g3_22A("카드_의미불일치_격자.svg")


def u2_23():
    return g3_23B1("카드_스키마대로_적은기록.svg")


def u2_24():
    """31장: 왼쪽 새 대상 둘이 오른쪽 클래스 정의 카드 둘(이름 + 의미 한 문장)에 속한다(5 · 23 · 24장과 같은 파란 점선 화살표:
    인스턴스 → 클래스). 의미 칸이 파랗다(이 장의 답)."""
    f = Fig2("카드_클래스정의_의미문장.svg")
    ys = (64, 232)
    for y, kind, nm, cls, mean in ((ys[0], "motor", "구동 모터", "구성 요소", "설비를 이루는 기계 하나하나"),
                                   (ys[1], "seal", "펌프 축 씰", "부품", "구성 요소 안에서 닳으면 갈아 끼우는 것")):
        hcard(f, 200, y, 320, 100, kind, "새 대상", nm)
        dcard(f, 870, y - 64, 580, cls, ({"item": "의미", "val": mean, "hot": True},), item_w=84)
        f.add(dash_arrow([(368, y), (572, y)], BLUE, 4, 13, 8, 6))
    return f.fin(0, foot(f, "클래스마다 적은 의미와 견주어 보고 클래스를 고른다", ys[1] + 64 + 14))


def u2_22b():
    """의미 불일치: 앞 장의 세 기록을 그래프로 모은 모습. 세 오일 쿨러의 쓴다가 저마다 다른 부품 노드에 닿는다 — 품번의 글자가 달라
    같은 쿨러 코어가 서로 다른 부품 셋으로 읽힌다(15장의 「품번마다 노드 하나」와 같은 구도이고, 그때는 쿨러 코어가 하나였다)."""
    f = Fig2("카드_의미불일치_다른부품.svg")
    W, H, LX, RX, ys = 300, 84, 400, 880, (44, 144, 244)
    for y, sysn, cid, pno in zip(ys, ("설비 대장", "부품 목록", "정비 기록"), ("EQ-01-COOLER", "EQ-02-COOLER", "EQ-03-COOLER"), ("CC-2040", "**cc2040**", "**CC2040**")):
        f.lab("", sysn, LX - W / 2 - 80, y - 13, 130)
        hcard(f, LX, y, W, H, "cooler", name="오일 쿨러", desc=cid)
        hcard(f, RX, y, W, H, "core", name="쿨러 코어", desc="품번 " + pno)
        f.add(arrow([(LX + W / 2 + 8, y), (RX - W / 2 - 8, y)]))
    f.lab("쓴다", "", (LX + RX) / 2, ys[0] - 46, 120)
    return f.fin(0, foot(f, "실제로는 같은 쿨러 코어인데, 품번의 글자가 달라 서로 다른 부품 셋으로 읽힌다", ys[2] + H / 2 + 18))


def mark_head(f, x, y, text="정의와 맞춰 보면"):
    """줄 끝 ✓ ✕ 위의 머리글. 32~36장의 표시는 정의와 맞춰 본 결과이고, 28 · 29장의 「품번으로 찾으면」(찾기 결과)과 다른 표시다."""
    f.lab("", text, x, y, 170)


def u2_25():
    """32장: 왼쪽 정의 카드가 교체 주기의 자료형을 수로(단위는 개월) 정한다. 오른쪽 기록 둘 가운데 수로 적은 쪽만 ✓, 글자로 적은 쪽(파란 값)은 ✕.
    줄 끝 표시 위 머리글 「정의와 맞춰 보면」과 맨 아래 한 줄이 그 표시가 정의에 맞는지를 본 결과임을 말한다."""
    f = Fig2("카드_자료형_견주기.svg")
    ys = [78, 166]
    dcard(f, 225, 122 - 64, 430, "부품", ({"item": "교체 주기", "val": "자료형 **수** · 단위 개월"},))
    mark_head(f, 528 + 540 + 40, 4)
    rrow(f, 528, ys[0], 540, "core", "쿨러 코어", "교체 주기 12", True)
    rrow(f, 528, ys[1], 540, "core", "쿨러 코어", "교체 주기 **1년**", False)
    fan_out(f, 440, 528, ys, 122)
    return f.fin(0, foot(f, "자료형이 수라서, 글자가 섞인 1년은 정의에 어긋난다", ys[1] + 34 + 16))


def u2_26():
    """33장: 왼쪽 정의 카드가 단위는 필수, 측정 범위는 선택으로 정한다. 오른쪽 기록 둘은 열 머리(단위 · 측정 범위) 아래 같은 열에 값을 적어
    어느 칸이 비었는지 한 줄로 견준다. 필수 속성이 빈 기록은 ✕, 선택 속성이 빈 기록은 ✓이고, 표시 위 머리글이 「정의와 맞춰 보면」이다."""
    f = Fig2("카드_필수선택_빈칸.svg")
    ys, x0, w = [84, 172], 448, 620
    c1, c2 = x0 + 290, x0 + 480
    dcard(f, 193, 128 - 92, 340, "센서", ({"item": "측정 단위", "val": "필수", "hot": True}, {"item": "측정 범위", "val": "선택", "hot": True}))
    f.lab("측정 단위", "", c1, 0, 150)
    f.lab("측정 범위", "", c2, 0, 200)
    mark_head(f, x0 + w + 40, 4)
    for y, v1, v2, ok in ((ys[0], "**(비어 있음)**", "0~120", False), (ys[1], "℃", "(비어 있음)", True)):
        f.add(box(x0, y - 34, w, 68, r=18) + disc(x0 + 36, y, 24, "sensor"))
        f.lab("유온 센서", "", x0 + 128, y - 19, 120)
        f.lab(v1, "", c1, y - 19, 150)
        f.lab(v2, "", c2, y - 19, 200)
        f.add((check_badge if ok else cross_badge)(x0 + w + 40, y, 22))
    fan_out(f, 363, x0, ys, 128)
    return f.fin(0, foot(f, "필수 속성이 빈 기록은 걸리고, 선택 속성만 빈 기록은 들어간다", 220 + 22))


def u2_27(name="카드_식별자_정의.svg"):
    """34장: 32 · 33장과 같은 구도(왼쪽 정의 카드 하나, 오른쪽 기록 둘). 부품 정의 카드의 세 칸이 식별자로 쓰는 속성 · 적는 규칙 · 필수 여부이고,
    적는 규칙의 본보기는 화면의 실제 품번과 다른 값(AB-1234)이라 인스턴스가 아니라 꼴의 예임이 보인다. 규칙과 다르게 적은 품번(파란 값)만 ✕."""
    f = Fig2(name)
    ys, x0, w, iw = [88, 176], 10, 580, 124
    rows = (("식별자", "**품번**", "", 46), ("적는 규칙", "AB-1234처럼", "(영문 대문자 · 가운데에 빼기 표시)", 70), ("필수 여부", "필수", "", 46))
    h = 68 + sum(r[3] + 10 for r in rows) + 4
    f.add(box(x0, 0, w, h, r=20) + [circle(x0 + 38, 34, 20, fill=WHITE, stroke=NAVY, sw=3)])
    f.lab("부품", "", x0 + w / 2 + 24, 15, w - 110, strong=True)
    y, vx, vw = 68, x0 + 14 + iw + 8, w - 28 - iw - 8
    for item, val, sub, rh in rows:
        f.add([rect(x0 + 14, y, iw, rh, 10, fill=GREY, stroke="none", sw=0), rect(vx, y, vw, rh, 10, fill=WHITE, stroke=NAVY, sw=2)])
        f.lab(item, "", x0 + 14 + iw / 2, y + rh / 2 - 19, iw - 6)
        f.lab(val, sub, vx + vw / 2, y + rh / 2 - ((LH_T + LH_D) / 2 + 9 if sub else 19), vw - 6)
        y += rh + 10
    mark_head(f, 655 + 420 + 40, ys[0] - 34 - 40)
    rrow(f, 655, ys[0], 420, "doc", "설비 대장", "품번 CC-2040", True)
    rrow(f, 655, ys[1], 420, "doc", "부품 목록", "품번 **cc2040**", False)
    fan_out(f, x0 + w, 655, ys, h / 2)
    return f.fin(0, foot(f, "정한 규칙과 맞춰 보면 다르게 적은 품번이 걸린다", h + 14))


def u2_28():
    """35장: 세 시스템의 기록(같은 설비 코드가 파랗다)이 화살촉 없는 가는 남색 선으로 설비 인스턴스 하나에 묶인다 — 관계가 아니라
    같은 대상을 가리키는 것이라 관계 화살표(남색 실선 화살표)를 쓰지 않는다. 그 아래 흐린 한 줄은 어긋난 예다: 시계열 저장소가 자기가 매긴
    번호로 적었다면 그 기록에서 2호기로 가는 선이 끊겨(회색 점선과 ✕) 같은 설비인지 알 수 없다."""
    f = Fig2("카드_공통식별자_모으기.svg")
    x0, w, h, ys, cx, bx = 76, 540, 68, (40, 122, 204), 996, 746
    vc(f, cx, ys[1] - 128, 240, "equip", "설비", "2호기", (("EQ-02", True),))
    for y, kind, name, what in zip(ys, ("doc", "tsdb", "doc"), ("설비 대장", "시계열 저장소", "생산 실적"),
                                   ("이름과 설치 위치", "시각마다 잰 유온", "가동 시간")):
        f.add(box(x0, y - h / 2, w, h, r=18) + disc(x0 + 40, y, 26, kind))
        f.lab(name, "", x0 + 150, y - 19, 160)
        f.lab("EQ-02", "", x0 + 290, y - 19, 110, strong=True)
        f.lab("", what, x0 + 435, y - 13, 180)
        f.add([line(x0 + w + 6, y, bx, y, sw=2)])
    f.add([line(bx, ys[0], bx, ys[2], sw=2), line(bx, ys[1], cx - 120 - 6, ys[1], sw=2)])
    yb, w2 = 332, 370
    f.lab("", "자기 번호로 적었다면", x0 + 106, yb - 34 - 40, 210)
    f.add(box(x0, yb - h / 2, w2, h, grey=True, r=18) + disc(x0 + 40, yb, 26, "tsdb", grey=True))
    f.lab("시계열 저장소", "", x0 + 150, yb - 19, 160)
    f.lab("TS-0007", "", x0 + 290, yb - 19, 120, strong=True)
    f.add(dash_line(x0 + w2 + 8, yb, bx, yb, GREY, 3.5, 8, 6) + dash_line(bx, yb, bx, 290, GREY, 3.5, 8, 6) + cross_badge(bx, 268, 18))
    f.lab("같은 설비인지 알 수 없다", "", bx + 40 + 130, yb - 19, 270)
    return f.fin(ys[1] - 128, foot(f, "설비 코드를 함께 쓰면 따로 적은 기록이 2호기 하나에 모인다", yb + h / 2 + 14))


def u2_29():
    """36장: 위 정의 상자(두 줄)가 가진다의 시작 클래스 · 종료 클래스 · 카디널리티를 정한다(세 값이 같은 파랑). 아래 연결 셋 가운데 조건을 지킨 것만 ✓,
    거꾸로 그은 연결(28장 정비 기록의 거꾸로 화살표와 같은 파란 실선)과 가진 설비가 없는 구성 요소(빈 점선 칸)는 ✕이고 줄 끝에 어긴 항목의 이름(시작 · 종료 클래스, 카디널리티).
    표시 위 머리글이 「정의와 맞춰 보면」이다."""
    f = Fig2("카드_관계정의_연결셋.svg")
    f.add(box(10, 0, 1180, 130, r=20))
    f.lab("가진다의 정의", "", 98, 65 - 19, 170)
    prow(f, 190, 14, 488, "시작 클래스", "**설비**", item_w=150)
    prow(f, 688, 14, 488, "종료 클래스", "**구성 요소**", item_w=150)
    prow(f, 190, 70, 986, "카디널리티", "**1:N · 구성 요소마다 설비 적어도 하나**", item_w=150)
    A, B, W, H, ys = 250, 584, 230, 60, (226, 312, 398)
    a0, a1 = A + W / 2 + 8, B - W / 2 - 8
    mark_head(f, B + W / 2 + 45, ys[0] - H / 2 - 44)
    # 2호기 카드는 위 두 줄에 걸친 하나다(같은 설비에 그은 연결 둘). 삽화 한 장의 라벨이 17개까지라 이름을 한 번만 쓴다.
    ym = (ys[0] + ys[1]) / 2
    f.add(box(A - W / 2, ys[0] - H / 2, W, ys[1] - ys[0] + H, r=18) + disc(A - W / 2 + 14 + 30, ym, 30, "equip"))
    f.lab("2호기", "", A + 36, ym - 19, W - 100)
    for i, y in enumerate(ys):
        hs(f, B, y, W, H, "cooler", "오일 쿨러")
        if i < 2:
            f.add(arrow([(a0, y), (a1, y)]) if i == 0 else arrow([(a1, y), (a0, y)], BLUE))
            f.lab("가진다", "", (a0 + a1) / 2, y - 46, 86)
        else:
            f.add(dash_rect(A - W / 2, y - H / 2, W, H, GREY, 3, 8, 6))
        f.add((check_badge if i == 0 else cross_badge)(B + W / 2 + 45, y, 22))
    lx = B + W / 2 + 45 + 22 + 26      # 판정 글 왼끝: 표시 오른끝에서 26
    for y, t, d, strong in ((ys[0] - 19, "유효한 연결", "", True), (ys[1] - 19, "시작 · 종료 클래스가 거꾸로다", "", False),
                            (ys[2] - (LH_T + LH_D) / 2 - 9, "카디널리티를 어겼다", "이 오일 쿨러를 가진 설비가 없다", False)):
        wd = max(tw(t, 16), tw(d, 13, False) if d else 0)
        f.lab(t, d, lx + wd / 2, y, wd + 30, strong=strong)
    return f.fin(0, ys[2] + H / 2)


def u2_30():
    """30장: 세로 카드 셋 한 줄. 역량 질문(파랑)에서 필요한 것만 정의하고, 정의대로 적고, 아래로 돌아오는 화살표가 그 질문으로 확인한다."""
    f = Fig2("카드_역량질문_세걸음.svg")
    xs, w = (130, 600, 1070), 220
    for x, kind, nm in zip(xs, ("question", "sheet", "graph"), ("역량 질문", "온톨로지 스키마", "인스턴스 데이터")):
        bot, dcy = vc(f, x, 0, w, kind, "", nm, hot=x == xs[0])
    rel(f, xs[0] + w / 2 + 8, xs[1] - w / 2 - 8, dcy, "필요한 것만 정의한다")
    rel(f, xs[1] + w / 2 + 8, xs[2] - w / 2 - 8, dcy, "정의대로 적는다")
    ry = bot + 44
    f.add(arrow([(xs[2], bot + 8), (xs[2], ry), (xs[0], ry), (xs[0], bot + 8)]))
    f.lab("그 질문으로 확인한다", "", 600, ry + 6, 300)
    return f.fin(0, foot(f, "역량 질문 「2호기 오일 쿨러에 갈아 끼울 부품의 품번은 무엇인가」", ry + 6 + 5 + LH_T + 16))


def u2_31():
    """38장: 위 줄은 역량 질문의 낱말 다섯, 그 아래는 낱말마다 정해진 자리(클래스 · 관계 · 속성과 그 이름). 낱말에서 자리로는 화살촉 없는 가는 남색 선
    (이 낱말이 이 자리가 된다 — 가리키는 선)으로 내린다. 클래스 셋은 둘째 줄에, 관계 둘은 셋째 줄에서 저마다 잇는 두 클래스와 가는 선으로 묶인다:
    가진다는 설비 · 구성 요소와(질문의 낱말에는 없는 관계), 쓴다는 구성 요소 · 부품과(낱말 「갈아 끼울」에서도 선이 내려온다).
    셋째 줄 오른쪽 속성 이름도 낱말에 없는 것(2호기의 구성 요소 가운데 오일 쿨러를 고를 값)이라 가진다와 같은 꼴로 둔다."""
    f = Fig2("카드_질문낱말_정의로.svg")
    xs, w, gy = (130, 365, 600, 835, 1070), 190, 300
    words = (("2호기", "클래스", "설비"), ("오일 쿨러에", "클래스", "구성 요소"), ("갈아 끼울", "관계", "쓴다"), ("부품의", "클래스", "부품"), ("품번은", "속성", "품번"))
    for i, (x, (word, kind, name)) in enumerate(zip(xs, words)):
        f.add(box(x - w / 2, 0, w, 60, r=30))
        f.lab(word, "", x, 30 - 19, w - 20)
        cy = gy if i == 2 else 160
        f.add([line(x, 66, x, cy - 48, sw=2)])
        f.add(box(x - w / 2, cy - 42, w, 84, r=18))
        f.lab(kind, f"**{name}**", x, cy - (LH_T + LH_D) / 2 - 6, w - 20)
    g1 = (xs[0] + xs[1]) / 2
    f.add([line(xs[0], 208, xs[0], 232, sw=2), line(xs[1] - 30, 208, xs[1] - 30, 232, sw=2), line(xs[0], 232, xs[1] - 30, 232, sw=2),
           line(g1, 232, g1, gy - 48, sw=2)])
    f.add([line(xs[1] + 30, 208, xs[1] + 30, 232, sw=2), line(xs[3], 208, xs[3], 232, sw=2), line(xs[1] + 30, 232, xs[3], 232, sw=2)])
    f.add(box(g1 - w / 2, gy - 42, w, 84, r=18))
    f.lab("관계", "**가진다**", g1, gy - (LH_T + LH_D) / 2 - 6, w - 20)
    f.lab("", "질문에 숨은 관계: 2호기의 오일 쿨러", g1, gy + 42 + 6, 350)
    g2 = (xs[3] + xs[4]) / 2  # 질문에 숨은 속성 — 2호기의 구성 요소 가운데 오일 쿨러를 고를 이름(가진다와 같은 꼴, 낱말에서 내려오는 선이 없다)
    f.add(box(g2 - w / 2, gy - 42, w, 84, r=18))
    f.lab("속성", "**이름**", g2, gy - (LH_T + LH_D) / 2 - 6, w - 20)
    f.lab("", "질문에 숨은 속성: 오일 쿨러를 고를 이름", g2, gy + 42 + 6, 350)
    return f.fin(0, foot(f, "클래스 세 가지 · 관계 두 가지 · 속성 두 가지를 정의하면 이 질문에 답한다", gy + 42 + 6 + 5 + LH_D + 14))


AREAS = (("설비 영역", "무엇이 어디에 달렸나", ("설비", "구성 요소", "센서", "부품")), ("진단 영역", "왜 그렇게 됐나", ("고장 유형", "증상", "원인")),
         ("판단 영역", "무엇을 할 것인가", ("조치", "판단 규칙")), ("성과 영역", "얼마나 나아졌나", ("전략 목표", "성과 지표")))


def u2_34():
    """42장: 영역 넷(2 × 2). 설비 · 진단 영역은 클래스를 흰 칸(빈 테두리 원 + 이름)으로 보이고, 판단 · 성과 영역은 칸 없이 클래스 이름만 작은 글
    한 줄로 둔다. 진단 영역의 고장 유형에서 설비 영역의 구성 요소로 가는 일어난다 하나가 영역을 건너고, 그 두 칸만 파랗다. 이름 없는 선은 긋지 않는다
    (영역을 잇는 관계도 이름과 방향을 스키마에 적는다는 것이 이 장의 요점이다)."""
    f = Fig2("카드_영역_네칸.svg")
    pos = ((20, 0, 200), (660, 0, 200), (20, 224, 122), (660, 224, 122))
    for k, ((x0, top, h), (name, q, classes)) in enumerate(zip(pos, AREAS)):
        f.add(box(x0, top, 520, h))
        f.lab(name, q, x0 + 260, top + 6, 420, strong=True)
        if k >= 2:
            f.lab("", " · ".join(classes), x0 + 260, top + 76, 420)
            continue
        for i, c in enumerate(classes):
            x, y, hot = x0 + 20 + (i % 2) * 250, top + 80 + (i // 2) * 52, c in ("구성 요소", "고장 유형")
            f.add([rect(x, y, 230, 44, 10, fill=SKY, stroke="none", sw=0) if hot else rect(x, y, 230, 44, 10, fill=WHITE, stroke=NAVY, sw=2),
                   circle(x + 26, y + 22, 12, fill=WHITE, stroke=NAVY, sw=2.5)])
            f.lab(c, "", x + 129, y + 22 - 19, 160)
    y = 80 + 22
    f.add(arrow([(676, y), (524, y)]))
    f.lab("일어난다", "", 600, y - 46, 110)
    return f.fin(0, foot(f, "역량 질문의 갈래로 나눠 맡아도, 같은 스키마 하나로 이어 같은 뜻으로 읽힌다", 346 + 14))


def u2_39v():
    """넣기 전 검증(풀 자리): 위 줄은 넣을 기록 → 넣기 전 검증(스키마와 맞춰 본다, 파랑) → 그래프 DB. 맞는 기록은 그래프 DB로 가고,
    걸린 기록은 어긴 조건과 함께 넣은 쪽으로 돌아간다. 걸린 예는 앞 장들에서 본 것 하나(소문자로 붙여 적은 품번)와 스키마가 정한 그 조건이다."""
    f = Fig2("카드_넣기전_검증.svg")
    cy, H, A, B, C = 52, 104, 160, 600, 1070
    hcard(f, A, cy, 310, H, "doc", name="넣을 기록", desc="여러 시스템에서 온다")
    xb0, xb1 = hcard(f, B, cy, 330, H, "sheet", name="넣기 전 검증", hot=True, desc="스키마와 맞춰 본다")
    f.add(check_badge(xb0 + 14 + 38 + 26, cy + 24, 15))
    hcard(f, C, cy, 250, H, "graph", name="그래프 DB")
    f.add(arrow([(A + 155 + 8, cy), (xb0 - 8, cy)]))
    rel(f, xb1 + 8, C - 125 - 8, cy, "맞는 기록")
    f.lab("", "품번 CC-2040", (xb1 + C - 125) / 2, cy + 12, 170)
    y, x0, w, rh = 250, 300, 640, 60
    f.add(arrow([(B, cy + H / 2 + 8), (B, y - rh / 2 - 8)]))
    f.lab("", "어긴 제약", x0 + w - 205, y - rh / 2 - 40, 120)
    f.add(box(x0, y - rh / 2, w, rh, r=16) + [rect(x0 + w - 400, y - 21, 390, 42, 10, fill=GREY, stroke="none", sw=0)])
    f.lab("품번 **cc2040**", "", x0 + 120, y - 19, 220)
    f.lab("품번: 대문자 · 가운데에 빼기 표시", "", x0 + w - 205, y - 19, 386)
    f.add(cross_badge(x0 + w + 38, y, 18))
    f.add(arrow([(x0 - 8, y), (A, y), (A, cy + H / 2 + 8)]))
    f.lab("걸린 기록", "어긴 제약과 함께 돌아간다", A - 12, y + 12, 270)
    return f.fin(0, y + 12 + 5 + LH_T + LH_D)


def u2_40():
    """41장: 37장의 고리(역량 질문 → 온톨로지 스키마 → 인스턴스 데이터 → 그 질문으로 확인)를 두 바퀴 돈다. 맨 위 세 이름과 아이콘이 37장의 세 자리이고,
    줄 하나가 한 바퀴다. 첫 바퀴의 확인에서 내려온 화살표가 둘째 바퀴의 새 질문으로 이어지고, 둘째 바퀴도 같은 차례로 돌아 그 질문으로 돌아온다.
    어느 한 단계만 강조하지 않는다(모든 칸이 같은 꼴)."""
    f = Fig2("카드_역량질문_두바퀴.svg")
    cols = ((195, 370, "question", "역량 질문", 95), (615, 330, "sheet", "온톨로지 스키마", 161), (1020, 340, "graph", "인스턴스 데이터", 161))
    for cx, w, kind, nm, tw_ in cols:
        f.add(disc(cx + 20 - tw_ / 2 - 38, 26, 24, kind))
        f.lab(nm, "", cx + 20, 26 - 19, tw_ + 40)
    H, rows = 108, ((122, "첫 번째 바퀴", ("갈아 끼울 부품의 품번은", "처음 세운 질문"), ("스키마를 적는다", "클래스 · 속성 · 관계를 표 한 장에"), ("인스턴스를 넣는다", "2호기 · 오일 쿨러 · 쿨러 코어")),
                   (322, "두 번째 바퀴", ("설치한 지 오래된 구성 요소는", "스키마에 설치일이 없어 막힌다"), ("스키마를 고친다", "구성 요소에 설치일 · 날짜 · 필수"), ("있던 인스턴스에 값을 채운다", "이미 넣은 오일 쿨러에도 설치일을")))
    for cy, lap, *cells in rows:
        for k, ((cx, w, _, _, _), (t, d)) in enumerate(zip(cols, cells)):
            f.add(box(cx - w / 2, cy - H / 2, w, H, r=18))
            if k == 0:
                f.lab("", f"**{lap}**", cx, cy - 47, w - 20)
                f.lab(t, d, cx, cy - 19, w - 10)
            else:
                f.lab(t, d, cx, cy - (LH_T + LH_D) / 2 - 6, w - 10)
        for (c0, w0, *_), (c1, w1, *_) in zip(cols, cols[1:]):
            f.add(arrow([(c0 + w0 / 2 + 8, cy), (c1 - w1 / 2 - 8, cy)]))
    (y1, *_), (y2, *_) = rows
    qx, ix, r1, r2 = cols[0][0], cols[2][0], y1 + H / 2 + 28, y2 + H / 2 + 28
    f.add(arrow([(ix, y1 + H / 2 + 8), (ix, r1), (qx, r1), (qx, y2 - H / 2 - 8)]))
    f.lab("넣어서 물어보니 답 CC-2040이 나온다", "", 608, (r1 + y2 - H / 2) / 2 - 19, 520)
    f.add(arrow([(ix, y2 + H / 2 + 8), (ix, r2), (qx, r2), (qx, y2 + H / 2 + 8)]))
    f.lab("채운 뒤 다시 물어 답이 나오는지 확인한다", "", 608, r2 + 8, 520)
    return f.fin(0, foot(f, "새 질문이 생길 때마다 같은 고리를 한 바퀴 더 돌며 스키마가 자란다", r2 + 8 + 5 + LH_T + 10))


# ───────────────────────── 3단원 새 꼴(35~51장을 다시 짠 최종 그림 「카드_*.svg」) ─────────────────────────
# 1 · 2단원의 카드 문법을 잇는다. 이 단원에서 더한 꼴:
#   · 코드 = 고정폭 16pt 글자를 연회색 상자에 줄마다 라벨 하나로(왼쪽 맞춤). 절의 첫 낱말만 파란 글자.
#     여러 줄 쿼리는 줄 사이를 넓혀 오른쪽에 줄마다 풀이 한 덩어리를 파란 점선으로 잇고, 결과는 맨 아래 굵은 한 줄.
#   · 표(관계형 DB) = 칸마다 흰 상자. 질문이 지나는 칸은 연하늘, 맞춰 잇는 자리는 파란 선.

def cw(ch):
    """고정폭 라벨에서 한 글자의 그림 폭. 한글 같은 비ASCII 글자는 덱 글꼴(전각)로 그려진다."""
    return CW16 if ord(ch) < 128 else CW16 / (1126 / 2048)


def code_block(f, x0, top, lines, pitch=56, pad=28, width=None):
    """코드 여러 줄을 왼쪽 맞춤으로. lines의 **…**는 파란 글자. 돌려주는 값: (줄 가운데 y들, 상자 오른쪽 x, 상자 아래 y)."""
    raws = [ln.replace("**", "") for ln in lines]
    w = width or max(sum(cw(c) for c in r) for r in raws) + 2 * pad
    h = (len(lines) - 1) * pitch + 76
    f.add([rect(x0, top, w, h, 18, fill=LIGHT, stroke=NAVY, sw=2.5)])
    ys = []
    for i, (ln, raw) in enumerate(zip(lines, raws)):
        body = raw.lstrip(" ")
        lead = (len(raw) - len(body)) * CW16
        tw = sum(cw(c) for c in body)
        cy = top + 38 + i * pitch
        f.lab(ln.lstrip(" "), "", x0 + pad + lead + tw / 2, cy - 19, tw * 1.14 + 40, mono=True)
        ys.append(cy)
    return ys, x0 + w, top + h


NOTE_GAP, NOTE_H, NOTE_P = 76, 72, 84


def note(f, bx, y0, y1, cy, title, desc, w):
    """코드 상자(오른쪽 끝 bx)의 y0~y1 줄에서 풀이 카드(왼쪽 변 bx + NOTE_GAP, 가운데 y cy, 폭 w)로 가는 파란 점선. 화살표 끝이 카드 왼쪽 변에 닿는다.
    풀이 카드는 장마다 같은 폭 · 같은 높이이고, 카드끼리 겹치지 않게 줄 높이에서 반 줄 비킨 카드는 점선을 한 번 꺾는다."""
    my, cx0 = (y0 + y1) / 2, bx + NOTE_GAP
    if y1 > y0:
        f.add(dash_line(bx + 14, y0 - 14, bx + 14, y1 + 14, BLUE, 4, 8, 6))
    pts = [(bx + 14, my), (cx0 - 6, my)] if abs(cy - my) < 1 else [(bx + 14, my), (bx + 40, my), (bx + 40, cy), (cx0 - 6, cy)]
    f.add(dash_arrow(pts, BLUE, 4, 13, 8, 6))
    f.add(box(cx0, cy - NOTE_H / 2, w, NOTE_H, r=18))
    f.lab(title, desc, cx0 + w / 2, cy - (LH_T + LH_D) / 2 - 9, w - 20)


def u3_36():
    """44장: 13장과 같은 두 노드. 화살표가 관계이고, 속성은 노드 안에 있다 — 노드 카드 안 아래쪽에 「속성」과 그 칸 한 줄을 두고,
    회색 칸 위에 「키(속성 이름)」, 흰 칸 위에 「값(속성값)」을 작은 글로 단다(두 글은 빈칸으로 벌린 라벨 하나다)."""
    f = Fig2("카드_저장구조_키와값.svg")
    w, top, r, iw = 440, 48, 46, 180
    for x, kind, cls, nm, item, val in ((240, "equip", "설비", "2호기", "설비 코드", "EQ-02"), (960, "cooler", "구성 요소", "오일 쿨러", "구성 요소 코드", "EQ-02-COOLER")):
        f.lab("노드", "", x, 0, 120, strong=True)
        dcy = top + 16 + r
        y = dcy + r + 12
        y0 = y + 28 + 32 + 10
        bot = y0 + 80 + 46 + 16
        f.add(box(x - w / 2, top, w, bot - top) + disc(x, dcy, r, kind))
        f.lab("", f"**{cls}**", x, y, w - 24)
        f.lab(nm, "", x, y + 28, w - 20)
        f.add([line(x - w / 2 + 16, y0 + 4, x + w / 2 - 16, y0 + 4, stroke=GREY, sw=2)])
        f.lab("속성", "", x, y0 + 8, 90, strong=True)
        rx, rw = x - w / 2 + 16, w - 32
        text, cx, wpx = compose((("키(속성 이름)", rx + iw / 2), ("값(속성값)", rx + iw + 8 + (rw - iw - 8) / 2)), 13, False)
        f.lab("", text, cx, y0 + 42, wpx + 80)
        prow(f, rx, y0 + 80, rw, item, val, item_w=iw)
    rel(f, 470, 730, dcy, "가진다")
    f.lab("관계", "", 600, dcy + 8, 120, strong=True)
    return f.fin(0, bot)


PX_PT = FW / 12.133 / 72     # 1pt의 그림 폭(px). 그림 1200px = 12.133인치
_FONT = {}


def tw(text, pt, bold=True):
    """맑은 고딕(bold면 굵은 글씨)으로 쓴 글의 그림 폭(px). `**`는 빼고 잰다. 표의 행을 라벨 하나로 쓸 때 칸 글 사이를 얼마나 벌릴지
    계산하는 데 쓴다(compose). 글꼴 파일이 없으면 멈춘다 — 어림값으로 대신하면 글이 열에서 어긋난 채 나간다."""
    if bold not in _FONT:
        import os
        from PIL import ImageFont
        p = Path(os.environ.get("MALGUN_DIR", "C:/Windows/Fonts")) / ("malgunbd.ttf" if bold else "malgun.ttf")
        if not p.exists():
            raise SystemExit(f"{p}: 맑은 고딕 글꼴 파일이 없다. 글꼴이 있는 폴더를 환경 변수 MALGUN_DIR로 준다")
        _FONT[bold] = ImageFont.truetype(str(p), 1000)
    return _FONT[bold].getlength(text.replace("**", "")) / 1000 * pt * PX_PT


def spacer(px, pt, bold):
    """폭이 px에 가장 가까운 빈칸 글자열과 그 폭. 전각 빈칸(U+3000, 1em)과 보통 빈칸을 섞어 1 ~ 2px 안으로 맞춘다."""
    em, sp = pt * PX_PT, tw(" ", pt, bold)
    best = None
    for a in range(int(px / em) + 2):
        for b in range(12):
            if a + b:
                got = a * em + b * sp
                cand = (round(abs(got - px), 1), a + b, a, b, got)
                best = cand if best is None or cand < best else best
    return "\u3000" * best[2] + " " * best[3], best[4]


def compose(cells, pt, bold=True):
    """cells = (글, 가운데 x)들을 왼쪽부터 한 줄 글로 잇는다(빈 글은 건너뛴다). 글 사이는 빈칸 글자로 벌려 저마다 제 가운데 x에 오게 한다.
    돌려주는 값: (글, 라벨 가운데 x, 글 폭). 삽화 한 장의 라벨이 17개까지라, 표의 행 하나를 라벨 하나로 쓸 때 쓴다."""
    cells = [(t, c) for t, c in cells if t]
    text, mids, pos = "", [], 0.0
    for i, (t, c) in enumerate(cells):
        w = tw(t, pt, bold)
        if i:
            pt_, pc = cells[i - 1]
            want = (c - pc) - tw(pt_, pt, bold) / 2 - w / 2
            if want < 0.5 * pt * PX_PT:
                raise ValueError(f"칸 글 「{pt_}」와 「{t}」 사이가 너무 좁다({want:.0f}px)")
            gap, got = spacer(want, pt, bold)
            text += gap
            pos += got
        text += t
        mids.append(pos + w / 2)
        pos += w
    shift = sum(c - m for (_, c), m in zip(cells, mids)) / len(cells)
    return text, shift + pos / 2, pos


def col_widths(head, rows, pad=16):
    """표의 열 폭: 그 열에서 가장 긴 글(머리는 13pt 보통, 본문은 16pt 굵게) + 양쪽 pad."""
    return [max([tw(r[j], 16) for r in rows] + ([tw(head[j], 13, False)] if head else [])) + 2 * pad for j in range(len(rows[0]))]


def rtable(f, x0, y0, head, rows, *, widths=None, pad=16, rh=50, hh=40, hot=(), cellwise=False, head_one=False):
    """가로줄만 그은 표(머리 줄은 회색 띠). 세로 칸막이를 긋지 않는다 — 행 하나를 라벨 하나로 쓰고(compose), 그 글자 자리를 세로선이 지나가면
    빌더의 겹침 검사에 걸리기 때문이다. cellwise면 칸마다 라벨을 따로 쓴다(라벨 수에 여유가 있는 장). head가 None이면 머리 줄이 없다.
    hot = 연하늘로 칠할 줄 번호들(줄 전체를 칠한다). 돌려주는 값: (열 가운데 x들, 열 왼쪽 x들, 줄 가운데 y들, 아래 y, 오른쪽 x)."""
    widths = list(widths or col_widths(head, rows, pad))
    xs = [x0 + sum(widths[:j]) for j in range(len(widths))]
    cs = [x + w / 2 for x, w in zip(xs, widths)]
    W, top = sum(widths), y0 + (hh if head else 0)
    H = top - y0 + rh * len(rows)
    f.add([rect(x0, y0, W, H, 0, fill=WHITE, stroke="none", sw=0)])
    if head:
        f.add([rect(x0, y0, W, hh, 0, fill=GREY, stroke="none", sw=0)])
    ys = [top + i * rh + rh / 2 for i in range(len(rows))]
    f.add([rect(x0, top + i * rh, W, rh, 0, fill=PALE, stroke="none", sw=0) for i in hot])
    f.add([line(x0, top + i * rh, x0 + W, top + i * rh, sw=2) for i in range(0 if head else 1, len(rows))])
    f.add([rect(x0, y0, W, H, 0, fill="none", stroke=NAVY, sw=2)])

    def put(texts, y, pt, bold, one=False):
        if cellwise and not one:
            for t, c, w in zip(texts, cs, widths):
                if t:
                    f.lab(t if bold else "", "" if bold else t, c, y, w - 6)
        else:
            text, cx, wpx = compose(tuple(zip(texts, cs)), pt, bold)
            f.lab(text if bold else "", "" if bold else text, cx, y, wpx + 80)
    if head:
        put(head, y0 + hh / 2 - 13, 13, False, one=head_one)  # head_one: 칸마다 라벨인 표에서 머리 줄만 라벨 하나로(라벨 수를 아낀다)
    for row, cy in zip(rows, ys):
        put(row, cy - 19, 16, True)
    return cs, xs, ys, y0 + H, x0 + W


def grid(f, x0, y0, widths, rows, rh=52, hot=(), head=None):
    """표 한 장: 칸마다 상자와 글. hot = 연하늘로 칠할 줄 번호들. head면 맨 위에 작은 머리 줄(회색 칸). 돌려주는 값: (열 왼쪽 x들, 줄 가운데 y들, 아래 y)."""
    xs = [x0 + sum(widths[:i]) for i in range(len(widths))]
    y = y0
    if head:
        for x, w, t in zip(xs, widths, head):
            f.add([rect(x, y, w, 40, 0, fill=GREY, stroke=NAVY, sw=2)])
            f.lab("", t, x + w / 2, y + 20 - 13, w - 8)
        y += 40
    ys = []
    for i, row in enumerate(rows):
        for x, w, t in zip(xs, widths, row):
            f.add([rect(x, y, w, rh, 0, fill=PALE if i in hot else WHITE, stroke=NAVY, sw=2)])
            f.lab(t, "", x + w / 2, y + rh / 2 - 19, w - 6)
        ys.append(y + rh / 2)
        y += rh
    return xs, ys, y


def u3_37():
    """45장: 클래스마다 테이블 하나(위 이름 셋), 아래는 구성 요소 테이블. 연하늘 줄이 행(인스턴스 하나), 파란 테두리가 열(속성 하나).
    이름표(테이블 이름 · 행 · 열)에서 가는 선은 가리키는 선(화살촉 없는 가는 남색 선)이다. 설비 코드 열에서 설비 테이블 이름표로 간 가는 선과
    작은 글이, 이 열의 값이 그 행이 아니라 달려 있는 설비를 가리킨다는 것을 말한다(다음 장 조인의 씨앗)."""
    f = Fig2("카드_테이블_행과열.svg")
    for x, nm in ((223, "설비 테이블"), (553, "구성 요소 테이블"), (883, "부품 테이블")):
        f.add(box(x - 125, 0, 250, 56, hot=x == 553, r=18))
        f.lab(nm, "", x, 28 - 19, 230, strong=x == 553)
    widths, y0 = (280, 200, 240), 130
    cs, xs, ys, bot, right = rtable(f, 193, y0, ("설비 코드", "이름", "구성 요소 코드"),
                                    (("EQ-02", "오일 쿨러", "EQ-02-COOLER"), ("EQ-02", "쿨러 팬", "EQ-02-FAN"), ("EQ-02", "주 펌프", "EQ-02-PUMP")),
                                    widths=widths, hot=(0,), cellwise=True, head_one=True)  # 행이 셋이 되어 칸마다 라벨이면 17개를 넘어 머리 줄만 라벨 하나로
    f.add([line(553, 60, 553, y0 - 8, sw=2), line(300, 60, 300, y0 - 4, sw=2)])
    f.lab("", "이 열은 구성 요소가 / 달려 있는 설비를 가리킨다", 300 - 16 - 106, 62, 250)
    f.add([rect(xs[1] - 4, y0 + 40 - 4, widths[1] + 8, bot - y0 - 40 + 8, 8, fill="none", stroke=BLUE, sw=5)])  # 열 테두리는 값 칸에만(머리 줄 라벨 하나가 테두리에 걸리지 않게)
    f.add([line(right + 6, ys[0], right + 72, ys[0], sw=2)])
    f.lab("행", "인스턴스 하나", right + 140, ys[0] - (LH_T + LH_D) / 2 - 6, 140, strong=True)
    f.add([line(cs[1], bot + 10, cs[1], bot + 50, sw=2)])
    f.lab("열", "속성 하나", cs[1], bot + 54, 140, strong=True)
    return f.fin(0, bot + 54 + 5 + LH_T + LH_D)


Q38 = "2호기 오일 쿨러에 갈아 끼울 부품의 품번을 물으면 "


def u3_38():
    """46장: 테이블 셋(설비 · 구성 요소 · 연결 테이블)을 왼쪽부터. 테이블마다 맨 윗줄이 열 이름 줄이다(45장 표와 같은 모양).
    질문이 지나는 줄은 연하늘이고, 이웃한 두 테이블에서 같은 값을 적은 칸을 파란 선으로 맞춰 잇는다 — 파란 선 하나가 조인 한 번이라 선마다
    「조인 ①」 「조인 ②」를 단다. 물은 품번은 연결 테이블에 이미 적혀 있어 조인 둘이면 답이 나온다(부품 테이블까지 건너갈 까닭이 없다).
    답 CC-2040(연결 테이블 첫 줄)은 48장과 같이 파란 글자. 연결 테이블이 왜 따로 있는지는 다음 장(47장)이 맡는다.
    옛 판(테이블 넷 · 조인 셋, 카드_조인_세번.svg)은 셋째 조인이 답에 필요 없어 셈이 틀렸다. 그 파일은 실전반 · 오프라인 덱이 아직 가리켜 지우지 않는다."""
    f = Fig2("카드_조인_두번.svg")
    # 구성 요소 테이블의 둘째 줄(EQ-02 · EQ-02-FAN)은 45장의 쿨러 팬 행이다: 설비 코드가 같은 행이 여럿이고 그 가운데 오일 쿨러 행을 고른다.
    tabs = (("설비 테이블", ("이름", "설비 코드"), (("2호기", "EQ-02"),)),
            ("구성 요소 테이블", ("설비 코드", "이름", "구성 요소 코드"),
             (("EQ-02", "오일 쿨러", "EQ-02-COOLER"), ("EQ-02", "쿨러 팬", "EQ-02-FAN"), ("EQ-02", "주 펌프", "EQ-02-PUMP"))),
            ("연결 테이블", ("구성 요소 코드", "품번"), (("EQ-02-COOLER", "**CC-2040**"), ("EQ-03-COOLER", "CC-2040"))))
    ws = [col_widths(h, r) for _, h, r in tabs]
    gap, gy, x, ends, low = (1192 - sum(map(sum, ws))) / 2, 72, 4, [], 0
    for k, ((title, head, rows), w) in enumerate(zip(tabs, ws)):
        # 연결 테이블은 이 장에서 처음 나오는 이름이라 이름 아래 작은 줄로 무엇을 담는지 먼저 알린다(뜻과 까닭은 47장)
        f.lab(title, "어느 구성 요소가 어느 부품을 쓰는지" if k == 2 else "", x + sum(w) / 2, 0 if k == 2 else 28, sum(w) + 40)
        _, _, ys, b, right = rtable(f, x, gy, head, rows, widths=w, hot=(0,))
        low = max(low, b)
        ends.append((x, right))
        x = right + gap
    y, bot = ys[0], low  # 가장 긴 표(구성 요소 테이블 — 2호기의 구성 요소 셋, 2026-12-15 주 펌프 행을 더함)의 바닥
    for k, ((_, a), (b, _)) in enumerate(zip(ends, ends[1:])):
        f.add([line(a, y, b, y, stroke=BLUE, sw=5), circle(a, y, 6, fill=BLUE, stroke=BLUE, sw=1), circle(b, y, 6, fill=BLUE, stroke=BLUE, sw=1)])
        f.lab("조인 " + "①②"[k], "", (a + b) / 2, y - 48, b - a - 8, strong=True)
    return f.fin(0, foot(f, Q38 + "조인을 두 번 거쳐 연결 테이블에서 CC-2040이 나온다", bot + 18))


def u3_38b():
    """47장: 왼쪽은 구성 요소 테이블에 품번 열을 붙인 모습 — 오일 쿨러 행은 품번 하나가 들어가지만, 부품 두 가지를 쓰는 쿨러 팬 행은 품번 자리 하나에
    두 값이 들어가지 못해 막힌다(파란 테두리 칸과 ✕, 회색 화살표 = 이어지지 못한 것). 오른쪽은 연결 테이블: 짝 하나가 한 행이라 쿨러 팬의 두 짝이
    두 행(연하늘)이 된다. 품번 값은 교재의 예가 CC-2040뿐이라 쿨러 팬이 쓰는 부품의 품번 자리는 「팬 베어링의 품번」처럼 글로 적는다."""
    f = Fig2("카드_연결테이블_행으로.svg")
    gy = 44
    head, rows = ("구성 요소 코드", "이름", "품번"), (("EQ-02-COOLER", "오일 쿨러", "CC-2040"), ("EQ-02-FAN", "쿨러 팬", ""))
    wl = col_widths(head, rows)
    wl[2] = max(wl[2], 150)
    cs, xs, ys, bot, right = rtable(f, 6, gy, head, rows, widths=wl)
    f.lab("구성 요소 테이블에 품번 열을 붙이면", "", 6 + sum(wl) / 2, 0, sum(wl) + 40)
    f.add([rect(xs[2] + 8, ys[1] - 18, wl[2] - 16, 36, 8, fill=WHITE, stroke=BLUE, sw=3.5)] + cross_badge(cs[2], ys[1], 12))
    cy = bot + 44 + 23
    for cx, t, tx in ((cs[2] - 126, "팬 베어링의 품번", cs[2] - 14), (cs[2] + 110, "팬 축 씰의 품번", cs[2] + 14)):
        f.add(box(cx - 110, cy - 23, 220, 46, r=12))
        f.lab(t, "", cx, cy - 19, 214)
        f.add(arrow([(cx + (30 if cx < tx else -30), cy - 23 - 6), (tx, bot + 8)], GREY, sw=4, size=14))
    f.lab("한 자리에 값 하나", "", right + 22 + 90, ys[1] - 19, 220)
    head2 = ("구성 요소 코드", "품번")
    rows2 = (("EQ-02-COOLER", "CC-2040"), ("EQ-03-COOLER", "CC-2040"), ("EQ-02-FAN", "팬 베어링의 품번"), ("EQ-02-FAN", "팬 축 씰의 품번"))
    wr = col_widths(head2, rows2)
    xr = 1194 - sum(wr)
    _, _, _, bot2, _ = rtable(f, xr, gy, head2, rows2, widths=wr, hot=(2, 3))
    f.lab("연결 테이블", "", xr + sum(wr) / 2, 0, sum(wr) + 40)
    f.add(flow(right + 150, 96, xr - 16, 96))
    f.lab("짝이 늘면 행만 는다", "", xr + sum(wr) / 2, bot2 + 12, sum(wr) + 40)
    return f.fin(0, max(bot2 + 12 + 5 + LH_T, cy + 23))


def ncard(f, cx, cy, w, h, kind, cls, name, idv):
    """가로 노드 카드(라벨 둘): 왼쪽 원판, 오른쪽에 클래스(작은 파란 글) 한 줄과 이름(굵게) · 식별자(작은 줄)."""
    x0, r = cx - w / 2, h / 2 - 14
    f.add(box(x0, cy - h / 2, w, h, r=20) + disc(x0 + 14 + r, cy, r, kind))
    tx0 = x0 + 14 + 2 * r + 8
    tx, tw_ = (tx0 + cx + w / 2) / 2, cx + w / 2 - tx0 - 6
    y = cy - (28 + LH_T + LH_D) / 2 - 9
    f.lab("", f"**{cls}**", tx, y, tw_)
    f.lab(name, idv, tx, y + 28, tw_)


def u3_39():
    """48장: 46장과 같은 물음, 같은 왼쪽 → 오른쪽 구도. 따라간 길(2호기 → 가진다 → 오일 쿨러 → 쓴다 → 쿨러 코어)은 다른 관계와 같은 남색 화살표이고
    ① ② 번호로만 가른다(색 = 뜻이라 같은 관계를 두 색으로 그리지 않는다). 아래 줄은 3호기와 그 오일 쿨러: 잇는 표 없이 관계 하나로 같은 쿨러 코어에 닿는다.
    그림 아래 두 줄은 스키마의 관계 둘이 테이블에서는 열 하나 · 테이블 하나로 흩어지고 그래프 DB에서는 그대로 관계라는 견줌이다."""
    f = Fig2("카드_관계따라가기_두번.svg")
    xs, W, H, ys = (160, 600, 1040), 300, 104, (52, 172)
    ncard(f, xs[0], ys[0], W, H, "equip", "설비", "2호기", "EQ-02")
    ncard(f, xs[1], ys[0], W, H, "cooler", "구성 요소", "오일 쿨러", "EQ-02-COOLER")
    ncard(f, xs[2], ys[0], W, H, "core", "부품", "쿨러 코어", "**CC-2040**")
    ncard(f, xs[0], ys[1], W, H, "equip", "설비", "3호기", "EQ-03")
    ncard(f, xs[1], ys[1], W, H, "cooler", "구성 요소", "오일 쿨러", "EQ-03-COOLER")
    rel(f, xs[0] + W / 2 + 8, xs[1] - W / 2 - 8, ys[0], "① 가진다")
    rel(f, xs[1] + W / 2 + 8, xs[2] - W / 2 - 8, ys[0], "② 쓴다")
    rel(f, xs[0] + W / 2 + 8, xs[1] - W / 2 - 8, ys[1], "가진다")
    f.add(arrow([(xs[1] + W / 2 + 8, ys[1]), (xs[2], ys[1]), (xs[2], ys[0] + H / 2 + 8)]))
    f.lab("쓴다", "", (xs[1] + W / 2 + xs[2]) / 2, ys[1] - 46, 120)
    rows = (("가진다", "테이블: 구성 요소 테이블의 설비 코드 열", "그래프 DB: 가진다 관계"), ("쓴다", "테이블: 연결 테이블", "그래프 DB: 쓴다 관계"))
    w = col_widths(None, rows, 20)
    _, _, _, bot, _ = rtable(f, 600 - sum(w) / 2, ys[1] + H / 2 + 22, None, rows, widths=w, rh=44)
    return f.fin(0, foot(f, Q38 + "관계를 두 번 따라가 CC-2040이 나온다", bot + 14))


def u3_40():
    """49장: 위 띠는 온톨로지 스키마(클래스 이름 셋과 관계 유형 이름 둘), 아래는 그래프 DB에 든 실제 노드 셋(2호기 · 오일 쿨러 · 쿨러 코어)과
    그 사이 관계 둘이다. 노드마다 붙은 이름표가 레이블이고 관계에 붙은 이름이 관계 유형 이름이다. 화살촉 없는 가는 남색 선이 같은 것을 가리키는
    두 이름을 잇는다(클래스 이름 — 레이블, 관계 유형 이름 — 관계 유형). 아래 줄이 스키마와 같은 모양의 정의가 아니라 인스턴스라서,
    그래프 DB가 정의를 안다고 읽히지 않는다. 띠 맨 위 칩은 스키마에 남는 것이라 아래로 내려오는 선이 없다."""
    f = Fig2("카드_레이블_이름붙이기.svg")
    xs, W, H, ya, T, th, yn, NW = (310, 700, 1090), 170, 72, 112, 210, 68, 312, 184
    f.add(band_rect(0, 168, PALE))
    f.lab("온톨로지 스키마", "", 110, ya - 19, 200)
    f.add([rect(430, 18, 560, 40, 20, fill=WHITE, stroke=NAVY, sw=2)])
    f.lab("", "의미 · 자료형 · 카디널리티 · 시작 클래스 · 종료 클래스", 710, 22, 540)
    f.lab("그래프 DB", "노드 · 관계에 붙는 이름", 108, (T + yn + 34) / 2 - (LH_T + LH_D) / 2 - 6, 224)
    for x, ko, en, kind, nm in zip(xs, ("설비", "구성 요소", "부품"), ("Asset", "Component", "Part"), ("equip", "cooler", "core"), ("2호기", "오일 쿨러", "쿨러 코어")):
        f.add(box(x - W / 2, ya - H / 2, W, H, r=18))
        f.lab(ko, "클래스 이름", x, ya - (LH_T + LH_D) / 2 - 6, W - 16)
        f.add([line(x, ya + H / 2 + 8, x, T - 8, sw=2)])
        f.add(box(x - NW / 2, yn - 34, NW, 68, r=18) + disc(x - NW / 2 + 10 + 22, yn, 22, kind))
        f.lab(nm, "", x + 24, yn - 19, NW - 68)
        f.add([rect(x - 76, T, 152, th, 14, fill=PALE, stroke=BLUE, sw=3)])
        f.lab(en, "**레이블**", x, T + th / 2 - (LH_T + LH_D) / 2 - 9, 146)
    for (a, b), ko, en in zip(((0, 1), (1, 2)), ("가진다", "쓴다"), ("HAS_COMPONENT", "USES_PART")):
        mx = (xs[a] + xs[b]) / 2
        f.add(arrow([(xs[a] + W / 2 + 8, ya), (xs[b] - W / 2 - 8, ya)]) + arrow([(xs[a] + NW / 2 + 8, yn), (xs[b] - NW / 2 - 8, yn)]))
        f.lab(ko, "", mx, ya - 46, 180)
        f.lab(en, "**관계 유형 이름**", mx, T + th / 2 - (LH_T + LH_D) / 2 - 9, 224)
        f.add([line(mx, ya + 12, mx, T + th / 2 - (LH_T + LH_D) / 2 - 9 - 4, sw=2)])
    return f.fin(0, foot(f, "클래스의 의미, 그리고 자료형 · 카디널리티 같은 제약은 이름과 달리 그래프 DB로 따라 들어가지 않는다", yn + 34 + 16))


def u3_41():
    """48장: 세로 카드 셋 한 줄(넣을 데이터 → 검증 → 그래프 DB). 검증은 넣는 쪽이 넣기 전에 스키마와 맞춰 보는 일이라 체크 표시가 붙은 문서로 그린다.
    두 관문 아래에 저마다 걸리는 것 하나씩(회색 화살표와 ✕, 머리는 걸리게 한 조건의 이름으로 같은 층 · 같은 강조). 맨 아래 한 줄은 둘 다 없으면 조건을 어긴 데이터도 저장된다는 것."""
    f = Fig2("카드_두관문_걸리는것.svg")
    xs, w = (165, 575, 985), 220
    for x, kind, nm in zip(xs, ("doc", "doc", "graph"), ("넣을 데이터", "검증", "그래프 DB")):
        bot, dcy = vc(f, x, 0, w, kind, "", nm)
    f.add(check_badge(xs[1] + 30, dcy + 26, 17))
    rel(f, xs[0] + w / 2 + 8, xs[1] - w / 2 - 8, dcy, "넣기 전")
    rel(f, xs[1] + w / 2 + 8, xs[2] - w / 2 - 8, dcy, "저장할 때")
    for x, t, d, blue in ((xs[1], "시작 · 종료 클래스", "오일 쿨러에서 2호기로 거꾸로 그은 가진다", True),
                          (xs[2], "유일 제약(Uniqueness Constraint)", "품번이 CC-2040인 부품 노드를 / 하나 더 만들려 한다", True)):
        f.add(arrow([(x, bot + 8), (x, bot + 46)], GREY) + cross_badge(x, bot + 72, 22))
        f.lab(t, d, x, bot + 100, 440 if x == xs[2] else 390, strong=blue)
    return f.fin(0, foot(f, "검증도 DB 제약 조건도 없으면 제약을 어긴 데이터가 그대로 저장된다", bot + 100 + 5 + LH_T + 2 * LH_D + 16, cx=575))


def u3_42():
    """42장: 말로 물은 질문 하나가 읽기에 따라 세 가지 답으로 갈라진다. 답마다 윗줄(작은 글)이 읽는 법, 아랫줄(굵은 글)이 그 답.
    말에서 읽은 뜻으로 가는 선은 38장의 낱말 → 그 정의와 같은 파란 점선 화살표다(관계가 아니라서 남색 실선을 쓰지 않는다)."""
    f = Fig2("카드_말질문_갈래.svg")
    ys, W, H = (44, 152, 260), 440, 88
    hcard(f, 250, ys[1], 420, 104, "question", name="2호기 부품 알려 줘")
    for y, t, d in zip(ys, ("주 펌프 · 쿨러 팬 · 오일 쿨러", "쿨러 코어 · 팬 베어링 · 팬 축 씰", "CC-2040 등 그 부품들의 품번"),
                       ("구성 요소로 읽으면", "갈아 끼우는 부품의 이름으로 읽으면", "갈아 끼우는 부품의 품번으로 읽으면")):
        f.add(box(940 - W / 2, y - H / 2, W, H, r=18))
        f.lab("", d, 940, y - 34, W - 20)
        f.lab(t, "", 940, y - 6, W - 20)
        f.add(dash_arrow([(468, ys[1]), (940 - W / 2 - 8, y)] if y == ys[1] else [(594, ys[1]), (594, y), (940 - W / 2 - 8, y)], BLUE, 4, 13, 8, 6))
    return f.fin(0, foot(f, "같은 말인데 읽기에 따라 답이 세 가지로 달라진다", ys[2] + H / 2 + 16))


Q_MATCH = ("MATCH (:Asset {code: 'EQ-02'})", "      -[:HAS_COMPONENT]->(c:Component)")


def u3_43():
    """43장: 쿼리 세 줄과, 줄마다 오른쪽 풀이 카드에 그 줄이 정하는 것(출발 노드 · 따라갈 관계 · 돌려받을 값)."""
    f = Fig2("카드_쿼리_세줄.svg")
    ys, bx, bot = code_block(f, 140, 0, (*Q_MATCH, "RETURN c.name"))
    for y, cy, t, d in zip(ys, (ys[1] - NOTE_P, ys[1], ys[1] + NOTE_P), ("출발 노드", "따라갈 관계", "돌려받을 값"), ("설비 코드가 EQ-02인 설비", "가진다로 이어진 구성 요소", "구성 요소의 이름")):
        note(f, bx, y, y, cy, t, d, 340)
    return f.fin(ys[1] - NOTE_P - NOTE_H / 2, foot(f, "이 세 줄이 쿼리 하나이고, 어디서 출발해 어떤 관계를 따라가 무엇을 돌려받을지가 하나로 정해져 있다", ys[1] + NOTE_P + NOTE_H / 2 + 16))


def u3_44():
    """54장: 위는 관계 그림 한 줄(원 둘과 가진다), 아래는 같은 모양을 글자로 옮긴 패턴 한 줄. 이 장은 노드를 실제 원으로 그려(원 안에 클래스 이름)
    「괄호 한 쌍 = 원」이 눈으로 맞는다. 원과 화살표가 저마다 제 글자 바로 위에 있고, 같은 것을 가리키는 그림 조각과 글자 조각을
    화살촉 없는 가는 남색 선으로 잇는다."""
    f = Fig2("카드_패턴_그림과글자.svg")
    text, cy, R, yc = "(:Asset)-[:HAS_COMPONENT]->(:Component)", 250, 68, 68
    f.add([rect(600 - 300, cy - 38, 600, 76, 18, fill=LIGHT, stroke=NAVY, sw=2.5)])
    sp = code_line(f, text, 600, cy)
    a, r, b = (sum(sp(t)) / 2 for t in ("(:Asset)", "-[:HAS_COMPONENT]->", "(:Component)"))
    for x, nm in ((a - 10, "설비"), (b + 10, "구성 요소")):
        f.add([circle(x, yc, R, fill=WHITE, stroke=NAVY, sw=3.5)])
        f.lab(nm, "", x, yc - 19, 2 * R + 8, strong=True)
    rel(f, a - 10 + R + 8, b + 10 - R - 8, yc, "가진다")
    for x, y0, t in ((a - 10, yc + R + 6, "노드는 괄호로"), (r, yc + 12, "관계는 화살표로"), (b + 10, yc + R + 6, "노드는 괄호로")):
        f.add([line(x, y0, x, cy - 44, sw=2)])
        f.lab("", t, x + 14 + tw(t, 13, False) / 2, (yc + R + 6 + cy - 44) / 2 - 15, tw(t, 13, False) + 24)
    return f.fin(0, cy + 38)


def u3_45a():
    return g3_45B1("카드_패턴표기_셋.svg")


def u3_45b():
    return g3_45B2("카드_패턴_거꾸로적기.svg")


def u3_47():
    """48장: 쿼리 세 줄. 절의 첫 낱말(MATCH · RETURN)이 파란 글자이고, 오른쪽 풀이 카드에 절마다 하는 일. 카드 위가 절의 뜻, 맨 아래가 결과."""
    f = Fig2("카드_MATCH_RETURN.svg")
    ys, bx, bot = code_block(f, 60, 0, ("**MATCH** (:Asset {code: 'EQ-02'})", Q_MATCH[1], "**RETURN** c.name"))
    w, c0 = 500, (ys[0] + ys[1]) / 2
    top = c0 - NOTE_H / 2 - 24 - (5 + LH_T + LH_D)
    f.lab("절(Clause)", "MATCH처럼 정해진 낱말로 시작해 할 일 하나를 맡는 부분", bx + NOTE_GAP + w / 2, top, w, strong=True)
    note(f, bx, ys[0], ys[1], c0, "MATCH 절", "2호기에서 가진다로 이어진 구성 요소를 모두 찾는다", w)
    note(f, bx, ys[2], ys[2], ys[2], "RETURN 절", "찾은 구성 요소 c의 이름을 돌려받는다", w)
    return f.fin(top, foot(f, "결과 3행  주 펌프 · 쿨러 팬 · 오일 쿨러", max(bot, ys[2] + NOTE_H / 2) + 16))


def u3_48():
    """WHERE: 앞 장의 쿼리 세 줄에 WHERE 한 줄만 더했다(RETURN은 그대로 c.name). WHERE만 파란 글자이고 풀이 카드도 WHERE 절 하나다.
    굵은 한 줄이 결과(3행이 1행으로)이고, 맨 아래 작은 줄은 같은 조건을 중괄호에 적어도 될 때와 WHERE에만 적는 때의 가름이다."""
    f = Fig2("카드_WHERE.svg")
    ys, bx, bot = code_block(f, 90, 0, (*Q_MATCH, "**WHERE** c.name = '오일 쿨러'", "RETURN c.name"))
    note(f, bx, ys[2], ys[2], ys[2], "WHERE 절", "이름이 오일 쿨러라는 조건을 더한다", 440)
    y = foot(f, "결과 1행  오일 쿨러", bot + 16)
    f.lab("", "값이 같은지만 보면 중괄호로도 되고, 크다 · 작다는 WHERE에만 적는다", 600, y + 10, 900)
    return f.fin(0, y + 10 + 5 + LH_D)


def two_runs(f, name, code, runs, one):
    """57 · 58장: 같은 쿼리를 두 번 돌린다. 위에 쿼리 한 줄, 아래에 실행 둘과 그 결과(부품 노드). one이면 두 실행이 노드 하나로 모인다.
    쿼리와 두 실행은 화살촉 없는 가는 남색 선으로 묶고(29 · 33장의 정의 — 기록 묶음과 같은 꼴), 실행에서 노드로 가는 남색 화살표에는
    그 실행이 한 일을 이름으로 붙인다(나가는 쪽이 주어: 첫 번째 실행이 새로 만든다)."""
    ys, LX, RX = (150, 262), 355, 925
    f.add([rect(LX - 235, 0, 470, 76, 18, fill=LIGHT, stroke=NAVY, sw=2.5)])
    code_line(f, code, LX, 38, hi=name)
    bx = LX - 190
    f.add([line(bx, 82, bx, ys[1], sw=2)] + [line(bx, y, LX - 136, y, sw=2) for y in ys])
    for i, (y, (t, d)) in enumerate(zip(ys, runs)):
        f.add(box(LX - 130, y - 32, 260, 64, r=18))
        f.lab(t, "", LX, y - 19, 240)
        ty = (ys[0] + ys[1]) / 2 + (i - 0.5) * 24 if one else y
        f.add(arrow([(LX + 138, y), (RX - 158, ty)]))
        my = (y + ty) / 2
        f.lab(d, "", (LX + 138 + RX - 158) / 2, (my + 16 if one and i == 1 else my - 46 - (12 if one else 0)), 270)
        if not one:
            hc(f, RX, y, 300, 80, "core", "부품", "품번 CC-2040", blue=False)
    if one:
        hc(f, RX, (ys[0] + ys[1]) / 2, 300, 80, "core", "부품", "품번 CC-2040", blue=False)
    return ys[1] + 48


def u3_49():
    """57장: 같은 CREATE를 두 번 돌리면 품번이 같은 부품 노드가 둘. 맨 아래는 품번에 유일 제약이 걸려 있을 때."""
    f = Fig2("카드_CREATE_둘.svg")
    bot = two_runs(f, "CREATE", "CREATE (:Part {partNo: 'CC-2040'})", (("첫 번째 실행", "새로 만든다"), ("두 번째 실행", "또 새로 만든다")), False)
    f.lab("품번에 유일 제약이 걸려 있으면", "두 번째 실행을 그래프 DB가 거절해 부품 노드는 하나만 남지만, 그 쿼리는 오류로 멈춘다", 598, bot + 14, 1000)
    return f.fin(0, bot + 14 + 5 + LH_T + LH_D)


def u3_50():
    """58장: 57장과 같은 구도. 같은 MERGE를 두 번 돌리면 첫 번째는 만들고 두 번째는 찾기만 해 노드는 하나(화살표 이름이 가른다). 맨 아래는
    MERGE의 패턴에 식별자를 적는 까닭."""
    f = Fig2("카드_MERGE_하나.svg")
    bot = two_runs(f, "MERGE", "MERGE (:Part {partNo: 'CC-2040'})", (("첫 번째 실행", "없어서 만든다"), ("두 번째 실행", "있어서 찾는다")), True)
    f.lab("노드를 찾을 때 MERGE의 중괄호에는 식별자만 적는다", "이름까지 적으면 「쿨러 코어」와 「쿨러코어」처럼 띄어쓰기만 달라도 같은 부품을 못 찾고 새로 만들려 한다", 598, bot + 14, 1000)
    return f.fin(0, bot + 14 + 5 + LH_T + LH_D)


def u3_51():
    """52장: 쿼리 다섯 줄. 절의 첫 낱말이 파란 글자이고, 오른쪽 풀이 카드에 절마다 하는 일(MATCH 세 줄은 손으로 따라간 길). 맨 아래가 45 · 46장과 같은 물음과 그 결과."""
    f = Fig2("카드_역량질문_쿼리.svg")
    ys, bx, bot = code_block(f, 70, 0, ("**MATCH** (:Asset {code: 'EQ-02'})", Q_MATCH[1], "      -[:USES_PART]->(p:Part)",
                                        "**WHERE** c.name = '오일 쿨러'", "**RETURN** p.partNo"))
    note(f, bx, ys[0], ys[2], ys[1], "MATCH 절", "2호기에서 가진다, 쓴다를 따라가 부품까지 찾는다", 480)
    note(f, bx, ys[3], ys[3], ys[4] - NOTE_P, "WHERE 절", "구성 요소의 이름이 오일 쿨러라는 조건을 더한다", 480)
    note(f, bx, ys[4], ys[4], ys[4], "RETURN 절", "찾은 부품 p의 품번을 돌려받는다", 480)
    return f.fin(0, foot(f, Q38 + "결과 1행으로 CC-2040이 나온다", bot + 16))


# 지금 원고가 쓰는 그림을 내는 함수(차례는 장 차례)
NEW_FIGS = [u05, u06a, u06b, u07, u08a, u08b, u09, u10, u11, u12, u14a, u13a, u13b, u16a, u16b, u17a, u17b, u18, u19, u20, u2_22, u2_22b, u2_23, u2_39v, u2_24, u2_25, u2_26, u2_27, u2_28, u2_29, u2_30, u2_31, u2_40, u2_34, u3_36, u3_37, u3_38, u3_39, u3_40, u3_41, u3_42, u3_43, u3_44, u3_45a, u3_47, u3_48, u3_45b, u3_49, u3_50, u3_51]

# 옛 판 그림(지금 원고가 쓰지 않는다)을 내던 함수. `--옛판`을 줄 때만 다시 쓴다
FIGS = [f05, f06, f07, f08, f09, f10, f11, f12, f13, f14, f16, f17, f18, f19, f20,
        f22, f23, f24, f25, f26, f27, f28, f29, f30, f31, f34,
        f36, f37, f38, f39, f40, f41, f42, f44, f46, f49, f50]


def fit_deck(md: Path, labels: dict[str, list[str]]) -> int:
    """덱 MD에서 `- 그림: <폴더>/<이 생성기가 만든 그림>`인 장의 `- 요소:` 목록을 이 생성기의 라벨 줄로 바꿔 쓴다.
    그 장에 `- 요소:` 줄이 없으면 오류로 멈춘다. 줄 끝은 그 파일이 쓰던 것(CRLF 또는 LF)을 따른다. 돌려주는 값: 바꾼 장 수."""
    text = md.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in text else "\n"
    if nl == "\r\n" and text.count("\r\n") != text.count("\n"):
        raise SystemExit(f"{md}: 줄 끝이 CRLF와 LF로 섞여 있다. 한 가지로 맞춘 뒤 다시 돌린다")
    lines = text.split(nl)
    out, i, n, cur = [], 0, 0, None
    starts = [k for k, s in enumerate(lines) if s.startswith("## SLIDE")] + [len(lines)]
    out = lines[:starts[0]]
    for a, b in zip(starts, starts[1:]):
        block = lines[a:b]
        pic = next((s.rsplit("/", 1)[-1].strip() for s in block if s.startswith("- 그림: ")), None)
        if pic in labels:
            if "- 요소:" not in block:
                raise SystemExit(f"{md}: {block[0]} 에 `- 요소:` 줄이 없다")
            k = block.index("- 요소:")
            j = k + 1
            while j < len(block) and re.match(r"  (\d+\.|-) ", block[j]):
                j += 1
            block = block[:k + 1] + [f"  {m}. {s}".replace(" |  | ", " | | ").rstrip() for m, s in enumerate(labels[pic], 1)] + block[j:]
            n += 1
        out += block
    md.write_bytes(nl.join(out).encode("utf-8"))
    return n


def main():
    show = "--라벨" in sys.argv
    labels = {}
    for fn in NEW_FIGS + (FIGS if "--옛판" in sys.argv else []):
        f = fn()
        text = f.svg()
        assert "<text" not in text
        (HERE / f.name).write_bytes(text.encode("utf-8"))
        labels[f.name] = f.labels
        if show:
            print(f"### {f.name} ({len(f.labels)}개)")
            for i, s in enumerate(f.labels, 1):
                print(f"  {i}. {s}")
        else:
            print("wrote", f.name)
    if "--덱맞춤" in sys.argv:
        md = Path(sys.argv[sys.argv.index("--덱맞춤") + 1])
        print(f"덱맞춤: {md.name}에서 {fit_deck(md, labels)}장의 라벨을 바꿔 썼다")


if __name__ == "__main__":
    main()
