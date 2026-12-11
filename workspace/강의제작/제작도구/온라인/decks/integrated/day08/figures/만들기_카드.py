"""통합반 8회차 이론 덱의 그림(SVG)을 만든다. 글자는 넣지 않는다(라벨은 덱 MD의 요소로 얹는다).

사용:
  python 만들기_카드.py                    → 이 폴더에 지금 원고가 쓰는 「카드_NN_*.svg」를 쓴다(NN은 장 번호)
  python 만들기_카드.py --라벨             → 그림마다 덱 MD에 붙일 라벨 요소 줄(`라벨 | 설명 | x,y,폭`)을 찍는다
  python 만들기_카드.py --덱맞춤 <덱.md>   → 그 덱에서 이 그림을 쓰는 장의 `- 요소:` 목록을 이 파일의 라벨 줄로 바꿔 쓴다
                                           (라벨 글은 이 파일이 정본이다. 글을 고칠 때는 여기서 고친 뒤 덱맞춤을 돌린다)

그림체는 1~6회차 이론 덱과 같다: 흰 바탕, 선 끝은 둥글게, 덱 색만, 그라디언트 · 그림자 · <text> 없음.
강조(파란 칸 · 파란 테두리 · 파란 글)는 그 장의 풀 자리 용어와 판단을 가르는 자리에만 건다.
그림은 모두 1200 × 510이고, 라벨 좌표는 x ÷ 12, y ÷ 5.1(%)로 덱 MD에 옮긴다.
6회차 생성기(day06/figures/만들기_카드.py)의 기본 조각(선 · 아이콘 · 카드 · 판 · 라벨 계산 · 덱맞춤)을 옮겨 왔다
— 확정된 회차의 그림이 이 파일 때문에 바뀌지 않게 import하지 않는다.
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

# 라벨 글자의 줄 높이(그림 px). 덱 `라벨: 큰`은 제목 16pt · 설명 13pt이고 줄 간격은 1.22다.
LH_T, LH_D = 27, 22


class St:
    def __init__(self, line, fill, accent, soft):
        self.line, self.fill, self.accent, self.soft = line, fill, accent, soft


ON = St(NAVY, WHITE, SKY, PALE)


# ───────────────────────── 기본 도형(2회차 생성기와 같은 그림체) ─────────────────────────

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


def dash_rect(x, y, w, h, color=NAVY, sw=SW, on=12, off=9, r=0):
    """점선 사각형. r을 주면 나란한 실선 상자(rect의 rx)와 같은 둥근 모서리로, 둘레를 따라 점선 토막을 놓는다."""
    if not r:
        return (dash_line(x, y, x + w, y, color, sw, on, off) + dash_line(x + w, y, x + w, y + h, color, sw, on, off)
                + dash_line(x + w, y + h, x, y + h, color, sw, on, off) + dash_line(x, y + h, x, y, color, sw, on, off))
    r = min(r, w / 2, h / 2)
    arc = math.pi * r / 2
    # 둘레 조각: (길이, 위치 함수) — 위 변에서 시계 방향
    def seg(x1, y1, x2, y2):
        return (math.hypot(x2 - x1, y2 - y1), lambda s, L: (x1 + (x2 - x1) * s / L, y1 + (y2 - y1) * s / L))

    def quarter(cx, cy, a0):
        return (arc, lambda s, L: (cx + r * math.cos(a0 + s / r), cy + r * math.sin(a0 + s / r)))

    parts = [seg(x + r, y, x + w - r, y), quarter(x + w - r, y + r, -math.pi / 2), seg(x + w, y + r, x + w, y + h - r), quarter(x + w - r, y + h - r, 0),
             seg(x + w - r, y + h, x + r, y + h), quarter(x + r, y + h - r, math.pi / 2), seg(x, y + h - r, x, y + r), quarter(x + r, y + r, math.pi)]
    parts = [p for p in parts if p[0] > 0]
    total = sum(L for L, _ in parts)

    def at(t):
        for L, fn in parts:
            if t <= L:
                return fn(t, L)
            t -= L
        L, fn = parts[-1]
        return fn(L, L)

    o, t = [], 0.0
    while t < total - 1:
        e = min(t + on, total)
        n = max(2, int((e - t) / 2) + 1)
        pts = [at(t + (e - t) * i / (n - 1)) for i in range(n)]
        o.append(path("M " + " L ".join(f"{px:.1f},{py:.1f}" for px, py in pts), stroke=color, sw=sw))
        t = e + off
    return o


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


def check_badge(cx, cy, r=20, fill=SKY):
    """받아들여진 것: 하늘색 원과 체크. ✕와 같은 무게로 둘 때는 fill을 흰색으로 준다."""
    return [circle(cx, cy, r, fill=fill, stroke=NAVY, sw=3.5 if fill == SKY else 4),
            path(f"M {cx - r * 0.45},{cy + 1} L {cx - r * 0.1},{cy + r * 0.38} L {cx + r * 0.5},{cy - r * 0.38}", stroke=NAVY, sw=5)]


def cross_badge(cx, cy, r=20):
    """걸린 것: 흰 원과 ✕."""
    d = r * 0.42
    return [circle(cx, cy, r, fill=WHITE, stroke=NAVY, sw=4),
            line(cx - d, cy - d, cx + d, cy + d, stroke=NAVY, sw=5), line(cx + d, cy - d, cx - d, cy + d, stroke=NAVY, sw=5)]


# ───────────────────────── 아이콘(원점 기준, 높이 약 100) ─────────────────────────

def gauge(st: St, r=36, ang=-40, band=False):
    """계기: 원 + 눈금 + 바늘. band면 기준 띠(하늘색 호)를 그려 바늘이 그 안에 든 모습."""
    o = [circle(0, 0, r, fill=st.fill if band else st.accent, stroke=st.line)]
    if band:
        a0, a1 = math.radians(-115), math.radians(-65)
        rr = r - 9
        o.append(path(f"M {rr * math.cos(a0):.1f},{rr * math.sin(a0):.1f} A {rr} {rr} 0 0 1 {rr * math.cos(a1):.1f},{rr * math.sin(a1):.1f}",
                      stroke=SKY, sw=10))
    for a in (-150, -90, -30):
        ra = math.radians(a)
        o.append(line((r - 6) * math.cos(ra), (r - 6) * math.sin(ra), (r - 2) * math.cos(ra), (r - 2) * math.sin(ra), stroke=st.line, sw=2.5))
    ra = math.radians(ang)
    o += [line(0, 2, (r - 9) * math.cos(ra), 2 + (r - 9) * math.sin(ra), stroke=st.line, sw=4), circle(0, 2, 4, fill=st.line, stroke=st.line, sw=1)]
    return o


def fan_icon(st: St, r=38):
    o = [circle(0, 0, r, fill=st.fill, stroke=st.line)]
    for i in range(4):
        o.append(ellipse(0, -r * 0.52, r * 0.21, r * 0.4, fill=st.accent, stroke=st.line, sw=3, transform=f"rotate({20 + i * 90} 0 0)"))
    o.append(circle(0, 0, r * 0.17, fill=st.line, stroke=st.line, sw=2))
    return o


def radiator(x, y, w, h, st: St, fins=12, r=8):
    o = [rect(x, y, w, h, r, fill=st.fill, stroke=st.line)]
    step = (w - 20) / (fins - 1)
    for i in range(fins):
        fx = x + 10 + i * step
        o.append(line(fx, y + 10, fx, y + h - 10, stroke=GREY, sw=2))
    return o


def cooler_icon(st: St):
    """오일 쿨러: 핀이 든 방열 몸체와 양옆의 기름 통, 들고 나는 관."""
    o = radiator(-36, -34, 72, 68, st, fins=7, r=6)
    for sx in (-1, 1):
        o.append(rect(sx * 44 - 8, -40, 16, 80, 6, fill=st.accent, stroke=st.line))
    o += [line(-52, -24, -64, -24, stroke=st.line, sw=6), line(52, 24, 64, 24, stroke=st.line, sw=6)]
    return o


def dust_icon(st: St):
    """쿨러 핀 오염: 방열 핀 위에 낀 먼지 덩이."""
    o = radiator(-40, -34, 80, 68, st, fins=8, r=6)
    for x, y, r in ((-18, -10, 9), (6, 8, 11), (22, -16, 7), (-8, 18, 7), (-28, 12, 5)):
        o.append(circle(x, y, r, fill=GREY, stroke=st.line, sw=2.5))
    return o


def wash_icon(st: St):
    """쿨러 핀 세척: 방열 핀과 그 위로 떨어지는 물방울."""
    o = radiator(-40, -6, 80, 46, st, fins=8, r=6)
    for x in (-24, 0, 24):
        o.append(path(f"M {x},-46 C {x - 9},-34 {x - 9},-22 {x},-22 C {x + 9},-22 {x + 9},-34 {x},-46 Z", fill=st.accent, stroke=st.line, sw=3))
    return o


def equip_icon(st: St):
    """설비(유압 파워팩): 탱크 위에 모터와 펌프."""
    return [rect(-46, 4, 92, 42, 6, fill=st.soft, stroke=st.line),
            path("M -40,20 q 10,-6 20,0 t 20,0 t 20,0 t 20,0", stroke=st.line, sw=2),
            rect(-40, -38, 46, 32, 9, fill=st.fill, stroke=st.line),
            line(-28, -31, -28, -13, stroke=st.line, sw=2), line(-17, -31, -17, -13, stroke=st.line, sw=2),
            line(-6, -31, -6, -13, stroke=st.line, sw=2), line(6, -22, 14, -22, stroke=st.line, sw=5),
            circle(28, -22, 15, fill=st.accent, stroke=st.line), line(28, -7, 28, 30, stroke=st.line, sw=4),
            line(-30, -6, -30, 4, stroke=st.line), line(-4, -6, -4, 4, stroke=st.line)]


def equip2_icon(st: St):
    """다른 기종의 설비: 낮은 탱크 옆에 세운 모터와 펌프(부품 자리가 다르다)."""
    return [rect(-48, -6, 60, 50, 6, fill=st.soft, stroke=st.line),
            path("M -42,14 q 8,-6 16,0 t 16,0 t 16,0", stroke=st.line, sw=2),
            rect(20, -40, 28, 50, 9, fill=st.fill, stroke=st.line),
            line(26, -28, 42, -28, stroke=st.line, sw=2), line(26, -18, 42, -18, stroke=st.line, sw=2), line(26, -8, 42, -8, stroke=st.line, sw=2),
            circle(34, 28, 15, fill=st.accent, stroke=st.line),
            line(12, 28, 19, 28, stroke=st.line, sw=4),
            rect(-34, -22, 30, 16, 5, fill=st.fill, stroke=st.line, sw=3)]


def person_icon(st: St, role=""):
    """사람: 머리와 어깨. role = worker(안전모) · owner(체크 표시를 든 담당자)."""
    o = [path("M -32,42 Q -32,4 0,4 Q 32,4 32,42 Z", fill=st.accent, stroke=st.line),
         circle(0, -22, 18, fill=st.fill, stroke=st.line)]
    if role == "worker":
        o += [path("M -20,-27 A 20 20 0 0 1 20,-27 Z", fill=st.line, stroke=st.line, sw=2), line(-26, -27, 26, -27, stroke=st.line, sw=5)]
    if role == "owner":
        o += [circle(30, 30, 16, fill=WHITE, stroke=st.line, sw=3.5), path("M 22,31 L 28,37 L 38,24", stroke=st.line, sw=4.5)]
    return o


def sop_icon(st: St):
    """SOP 한 편: 머리 띠와 번호 붙은 줄이 있는 문서."""
    o = [rect(-40, -52, 80, 104, 8, fill=st.fill, stroke=st.line), rect(-40, -52, 80, 22, 8, fill=st.accent, stroke=st.line)]
    for y in (-14, 8, 30):
        o += [circle(-24, y, 4.5, fill=st.line, stroke=st.line, sw=1), line(-12, y, 26, y, stroke=st.line, sw=3)]
    return o


def lock_icon(st: St):
    """잠금: 자물쇠와 그 옆에 건 표지(꼬리표)."""
    return [path("M -30,-8 L -30,-24 A 18 18 0 0 1 6,-24 L 6,-8", stroke=st.line, sw=6),
            rect(-42, -8, 60, 50, 9, fill=st.accent, stroke=st.line),
            circle(-12, 12, 6, fill=st.line, stroke=st.line, sw=1), line(-12, 14, -12, 27, stroke=st.line, sw=5),
            line(18, 0, 30, -6, stroke=st.line, sw=3),
            path("M 30,-14 L 48,-14 L 48,22 L 39,30 L 30,22 Z", fill=st.fill, stroke=st.line, sw=3),
            line(35, 2, 43, 2, stroke=st.line, sw=2.5), line(35, 11, 43, 11, stroke=st.line, sw=2.5)]


def calendar_icon(st: St):
    """달력: 머리 띠, 고리 둘, 날짜 칸과 표시한 하루."""
    o = [rect(-40, -34, 80, 76, 9, fill=st.fill, stroke=st.line), rect(-40, -34, 80, 24, 9, fill=st.accent, stroke=st.line),
         line(-20, -44, -20, -28, stroke=st.line, sw=5), line(20, -44, 20, -28, stroke=st.line, sw=5)]
    for i, x in enumerate((-22, 0, 22)):
        for j, y in enumerate((4, 24)):
            hit = (i, j) == (1, 1)
            o.append(rect(x - 7, y - 7, 14, 14, 3, fill=st.line if hit else GREY, stroke="none", sw=0))
    return o


def tools_icon(st: St):
    """공구: 스패너와 드라이버."""
    return [line(34, 34, -6, -6, stroke=st.line, sw=5), rect(-34, -40, 16, 36, 6, fill=st.fill, stroke=st.line, sw=3, transform="rotate(-45 -16 -16)"),
            line(-30, 34, 12, -8, stroke=st.line, sw=12), line(-30, 34, 12, -8, stroke=st.accent, sw=5),
            circle(22, -20, 18, fill=st.accent, stroke=st.line), poly([(22, -22), (34, -46), (48, -32)], fill=WHITE),
            line(24, -22, 36, -34, stroke=WHITE, sw=10)]


def stop_icon(st: St):
    """정지: 둥근 버튼 안의 네모."""
    return [circle(0, 0, 40, fill=st.fill, stroke=st.line), rect(-17, -17, 34, 34, 6, fill=st.accent, stroke=st.line)]


def plug_icon(st: St):
    """에너지 차단: 콘센트에서 뽑아 떨어뜨린 플러그."""
    return [rect(26, -24, 22, 48, 6, fill=st.fill, stroke=st.line), line(34, -9, 40, -9, stroke=st.line, sw=4), line(34, 9, 40, 9, stroke=st.line, sw=4),
            rect(-30, -17, 30, 34, 8, fill=st.accent, stroke=st.line), line(0, -8, 12, -8, stroke=st.line, sw=5), line(0, 8, 12, 8, stroke=st.line, sw=5),
            path("M -30,0 Q -44,0 -44,14 Q -44,30 -56,30", stroke=st.line, sw=5)]


def hand_icon(st: St):
    """손: 편 손바닥."""
    o = [path("M -24,6 L -40,-10 Q -45,-18 -38,-22 Q -32,-24 -26,-17 L -18,-8 Z", fill=st.fill, stroke=st.line, sw=3)]
    for x, h in ((-24, 36), (-11, 44), (2, 42), (15, 34)):
        o.append(rect(x, -h, 11, h + 12, 5.5, fill=st.fill, stroke=st.line, sw=3))
    o.append(rect(-24, -4, 50, 46, 14, fill=st.fill, stroke=st.line, sw=3))
    o.append(rect(-21, -8, 44, 18, 6, fill=st.fill, stroke="none", sw=0))
    return o


def work_icon(st: St):
    """작업: 스패너 자루를 쥔 손(네 손가락과 엄지)."""
    o = [line(0, -22, 0, 46, stroke=st.line, sw=13), line(0, -22, 0, 46, stroke=st.accent, sw=6),
         circle(0, -32, 17, fill=st.accent, stroke=st.line), poly([(-9, -34), (-9, -54), (9, -54), (9, -34)], fill=WHITE),
         line(-9, -50, -9, -36, stroke=st.line, sw=3.5), line(9, -50, 9, -36, stroke=st.line, sw=3.5), line(-9, -36, 9, -36, stroke=st.line, sw=3.5),
         rect(-26, -8, 46, 42, 11, fill=st.fill, stroke=st.line, sw=3.5)]
    o += [line(-26, y, 6, y, stroke=st.line, sw=2.5) for y in (3, 13, 23)]
    o.append(rect(10, -14, 18, 30, 9, fill=st.fill, stroke=st.line, sw=3.5))
    return o


def server_icon(st: St):
    """위에서 명령을 내리는 서버: 세 단 장비와 표시등."""
    o = []
    for y in (-40, -12, 16):
        o += [rect(-38, y, 76, 24, 6, fill=st.fill, stroke=st.line), circle(-24, y + 12, 4, fill=st.accent, stroke=st.line, sw=2),
              line(-8, y + 12, 24, y + 12, stroke=st.line, sw=3)]
    return o


def monitor_icon(st: St):
    """관제 화면: 모니터와 그 안의 설비 표시."""
    return [rect(-42, -36, 84, 58, 7, fill=st.fill, stroke=st.line), rect(-32, -27, 64, 40, 3, fill=st.accent, stroke="none", sw=0),
            path("M -24,6 L -10,-8 L 2,0 L 22,-16", stroke=st.line, sw=3),
            line(0, 22, 0, 36, stroke=st.line, sw=5), line(-22, 38, 22, 38, stroke=st.line, sw=5)]


def panel_icon(st: St):
    """설비 옆 조작 패널: 함 안의 표시등, 누름 버튼, 선택 스위치."""
    return [rect(-32, -42, 64, 84, 7, fill=st.fill, stroke=st.line),
            circle(-12, -22, 7, fill=st.accent, stroke=st.line, sw=3), circle(12, -22, 7, fill=st.fill, stroke=st.line, sw=3),
            rect(-20, -4, 40, 12, 4, fill=GREY, stroke="none", sw=0),
            circle(0, 24, 11, fill=st.fill, stroke=st.line, sw=3), line(0, 24, 7, 15, stroke=st.line, sw=4)]


def stack_icon(st: St):
    """조치 후보: 겹쳐 놓은 카드 둘."""
    o = [rect(-30, -42, 76, 56, 9, fill=st.soft, stroke=st.line), rect(-46, -18, 76, 56, 9, fill=st.fill, stroke=st.line)]
    o += [line(-34, -2, 14, -2, stroke=st.line, sw=4), line(-34, 12, 18, 12, stroke=GREY, sw=3), line(-34, 24, 6, 24, stroke=GREY, sw=3)]
    return o


def sieve_icon(st: St):
    """체: 테두리와 그물 바닥, 아래로 걸러져 떨어진 알갱이."""
    o = [path("M -56,-26 Q -50,26 0,28 Q 50,26 56,-26 Z", fill=st.soft, stroke=st.line)]
    for x in (-32, -16, 0, 16, 32):
        o.append(line(x, -18, x * 0.86, 22 - abs(x) * 0.12, stroke=GREY, sw=2))
    for y in (-8, 8):
        hw = 50 - (y + 26) * 0.35
        o.append(line(-hw, y, hw, y, stroke=GREY, sw=2))
    o += [ellipse(0, -26, 56, 12, fill=st.fill, stroke=st.line), line(56, -26, 74, -34, stroke=st.line, sw=6)]
    o += [circle(-14, 42, 5, fill=GREY, stroke=st.line, sw=2.5), circle(8, 50, 5, fill=GREY, stroke=st.line, sw=2.5)]
    return o


def scale_icon(st: St):
    """저울: 기둥과 가로대, 양쪽 접시."""
    o = [line(0, -40, 0, 42, stroke=st.line, sw=5), rect(-26, 42, 52, 9, 4, fill=st.soft, stroke=st.line),
         line(-50, -34, 50, -46, stroke=st.line, sw=5), circle(0, -40, 6, fill=st.fill, stroke=st.line, sw=3)]
    for x, y in ((-50, -34), (50, -46)):
        o += [line(x, y, x - 20, y + 40, stroke=st.line, sw=2.5), line(x, y, x + 20, y + 40, stroke=st.line, sw=2.5),
              path(f"M {x - 24},{y + 40} Q {x},{y + 62} {x + 24},{y + 40} Z", fill=st.accent, stroke=st.line, sw=3)]
    return o


def warn_icon(st: St):
    """위험 표시: 세모 안의 느낌표."""
    return [path("M 0,-34 L 36,28 L -36,28 Z", fill=st.fill, stroke=st.line, sw=5), line(0, -12, 0, 8, stroke=st.line, sw=6),
            circle(0, 19, 3.5, fill=st.line, stroke=st.line, sw=1)]


ICONS = {  # 종류: (그리는 함수, 배율)
    "cooler": (cooler_icon, 0.8), "dust": (dust_icon, 0.82), "wash": (wash_icon, 0.86), "fan": (fan_icon, 1.0),
    "equip": (equip_icon, 0.8), "equip2": (equip2_icon, 0.8),
    "person": (person_icon, 0.9), "worker": (lambda st: person_icon(st, "worker"), 0.9), "owner": (lambda st: person_icon(st, "owner"), 0.9),
    "sop": (sop_icon, 0.78), "lock": (lock_icon, 0.9), "calendar": (calendar_icon, 0.86), "tools": (tools_icon, 0.86),
    "stop": (stop_icon, 0.9), "plug": (plug_icon, 0.9), "gauge0": (lambda st: gauge(st, ang=-150), 1.0), "hand": (hand_icon, 0.9), "work": (work_icon, 0.9),
    "server": (server_icon, 0.84), "monitor": (monitor_icon, 0.84), "panel": (panel_icon, 0.84),
    "stack": (stack_icon, 0.9), "sieve": (sieve_icon, 0.86), "scale": (scale_icon, 0.86), "warn": (warn_icon, 0.9),
}


def card_icon(kind, cx, cy, k=1.0):
    """원판 안 큰 아이콘. (cx, cy)는 아이콘 가운데, k는 배율(1.0 = 높이 약 100)."""
    fn, s = ICONS[kind]
    return g(cx, cy, s * k, fn(ON))


# ───────────────────────── 카드와 라벨 ─────────────────────────

class Fig:
    """그림 한 장: SVG 조각과, 그 위에 덱 MD로 얹을 라벨 자리. 라벨을 모아 두었다가 fin(위, 아래)에서
    본문 덩어리를 그림 세로 가운데로 옮겨 좌표를 낸다."""

    def __init__(self, name):
        self.name, self.o, self.labels, self.raw, self.dy = name, [], [], [], 0

    def add(self, parts):
        self.o += parts

    def lab(self, title, desc, x, y, w, strong=False):
        """라벨 하나. title이 비면 설명 줄만(작은 글씨) 쓴다. strong이면 제목을 강조색으로."""
        self.raw.append((title, desc, x, y, w, strong))

    def fin(self, top, bot):
        assert bot - top <= FH, (self.name, top, bot)
        self.dy = round((FH - top - bot) / 2)
        for title, desc, x, y, w, strong in self.raw:
            t = f"**{title}**" if (strong and title) else title
            pos = f"{x / 12:.2f},{(y + self.dy) / 5.1:.2f},{w / 12:.2f}"
            self.labels.append(" | ".join([t, desc, pos]).replace(" |  | ", " | | ").strip())
        return self

    def svg(self):
        return svg([f'<g transform="translate(0 {self.dy})">', *self.o, "</g>"])


def box(x, y, w, h, hot=False, r=22):
    return [rect(x, y, w, h, r, fill=PALE if hot else WHITE, stroke=BLUE if hot else NAVY, sw=5 if hot else 3)]


def disc(cx, cy, r, kind, ring=False, edge=False):
    """아이콘 원판. ring이면 원판을 비운 테두리 원(클래스 카드), edge면 파란 테두리를 두른 원판(강조)."""
    if ring:
        return [circle(cx, cy, r, fill=WHITE, stroke=NAVY, sw=3)]
    return [circle(cx, cy, r, fill=PALE, stroke=BLUE if edge else "none", sw=5 if edge else 0)] + card_icon(kind, cx, cy, r / 62)


def nlines(desc):
    return len(desc.split(" / ")) if desc else 0


def vcard(f: Fig, cx, top, w, h, kind, cls, name, r=40):
    """세로 인스턴스 카드(높이 고정): 큰 아이콘 원판 아래 클래스(작은 파란 글)와 이름(굵은 글) 한 덩어리. 돌려주는 값: 카드 가운데 y."""
    hh = 2 * r + 12 + (28 if cls else 0) + 32
    y = top + (h - hh) / 2
    f.add(box(cx - w / 2, top, w, h) + disc(cx, y + r, r, kind))
    y += 2 * r + 12 - 5
    if cls:
        f.lab("", f"**{cls}**", cx, y, w - 24)
        y += 28
    f.lab(name, "", cx, y, w - 20)
    return top + h / 2


def hcard(f: Fig, cx, cy, w, h, kind, name, desc="", *, ring=False, hot=False, strong=False):
    """가로 카드: 왼쪽 큰 아이콘 원판, 오른쪽에 이름(굵게)과 한 줄. ring이면 원판을 비운 클래스 카드, hot이면 파란 테두리."""
    x0, x1 = cx - w / 2, cx + w / 2
    r = h / 2 - 14
    dx = x0 + 14 + r
    f.add([rect(x0, cy - h / 2, w, h, 20, fill=WHITE, stroke=BLUE if hot else NAVY, sw=5 if hot else 3)] + disc(dx, cy, r, kind, ring))
    tx0 = dx + r + 8
    f.lab(name, desc, (tx0 + x1) / 2, cy - (LH_T + nlines(desc) * LH_D) / 2 - 6, x1 - tx0 - 6, strong=strong)


def tcard(f: Fig, cx, cy, w, h, title, desc="", *, hot=False, strong=False):
    """글만 든 카드: 이름(굵게)과 한 줄."""
    f.add(box(cx - w / 2, cy - h / 2, w, h, hot, r=20))
    f.lab(title, desc, cx, cy - (LH_T + nlines(desc) * LH_D) / 2 - 6, w - 16, strong=strong)


def chip(f, x, y, w, text, h=46):
    """이름 칸 하나(회색)."""
    f.add([rect(x, y, w, h, 10, fill=GREY, stroke="none", sw=0)])
    f.lab(text, "", x + w / 2, y + h / 2 - 19, w - 10)


def band_rect(y0, y1, color, x0=0, x1=1200, r=24):
    return [rect(x0, y0, x1 - x0, y1 - y0, r, fill=color, stroke="none", sw=0)]


def rel(f, x1, x2, y, name, color=NAVY, lift=46):
    """가로 관계 화살표. 이름은 화살표 위 가운데에 붙인다."""
    f.add(arrow([(x1, y), (x2, y)], color))
    if name:
        f.lab(name, "", (x1 + x2) / 2, y - lift, abs(x2 - x1) + 16)


def foot(f, text, y, cx=600, w=1100):
    """그림 맨 아래 굵은 결론 한 줄. 돌려주는 값: 아래 y."""
    f.lab(text, "", cx, y, w)
    return y + 5 + LH_T


def panel(f, cx, top, w, h, term, desc, strong=True):
    """칸 하나: 머리에 용어와 뜻 한 줄, 그 아래 가는 줄. 돌려주는 값: 가는 줄의 y."""
    f.add(box(cx - w / 2, top, w, h))
    f.lab(term, desc, cx, top + 12, w - 30, strong=strong)
    y = top + 12 + 5 + LH_T + LH_D + 12
    f.add([line(cx - w / 2 + 24, y, cx + w / 2 - 24, y, stroke=GREY, sw=2.5)])
    return y



# ───────────────────────── 4회차에 더한 아이콘 ─────────────────────────

def manual_icon(st: St):
    """매뉴얼 한 편: 접힌 귀퉁이와 글 줄이 있는 문서."""
    o = [path("M -38,-52 L 22,-52 L 40,-34 L 40,52 L -38,52 Z", fill=st.fill, stroke=st.line),
         path("M 22,-52 L 22,-34 L 40,-34", fill=st.accent, stroke=st.line)]
    o += [line(-24, y, 26, y, stroke=st.line, sw=3) for y in (-22, -4, 14, 32)]
    return o


def sheet_icon(st: St):
    """표(설비 대장 · 부품 목록): 머리 띠와 칸 줄이 있는 종이."""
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


def report_icon(st: St):
    """회사 문서(전략 목표 · 성과 지표를 정한 문서): 머리 줄과 막대 셋이 든 문서."""
    o = [rect(-40, -52, 80, 104, 8, fill=st.fill, stroke=st.line), line(-24, -32, 24, -32, stroke=st.line, sw=3)]
    for x, h in ((-24, 20), (-5, 34), (14, 48)):
        o.append(rect(x, 36 - h, 13, h, 2, fill=st.accent, stroke=st.line, sw=2.5))
    o.append(line(-28, 38, 30, 38, stroke=st.line, sw=3))
    return o


def log_icon(st: St):
    """정비 기록: 날짜 칸과 메모 줄이 섞인 기록지."""
    o = [rect(-40, -52, 80, 104, 8, fill=st.fill, stroke=st.line)]
    for y in (-34, -6, 22):
        o += [rect(-28, y, 18, 14, 3, fill=st.accent, stroke=st.line, sw=2.5), line(-2, y + 7, 28, y + 7, stroke=st.line, sw=3)]
    return o


def ai_icon(st: St):
    """AI: 안테나가 달린 둥근 머리와 두 눈(3회차의 에이전트 아이콘과 같은 꼴)."""
    return [line(0, -44, 0, -30, stroke=st.line, sw=4), circle(0, -46, 5, fill=st.accent, stroke=st.line, sw=3),
            rect(-36, -30, 72, 58, 16, fill=st.fill, stroke=st.line), circle(-14, -4, 6, fill=st.line, stroke=st.line, sw=1),
            circle(14, -4, 6, fill=st.line, stroke=st.line, sw=1), line(-10, 14, 10, 14, stroke=st.line, sw=3.5),
            line(-44, -8, -44, 8, stroke=st.line, sw=5), line(44, -8, 44, 8, stroke=st.line, sw=5),
            path("M -22,40 L 22,40", stroke=st.line, sw=5)]


ICONS.update({"manual": (manual_icon, 0.8), "sheet": (sheet_icon, 0.8), "graph": (graph_icon, 0.86), "tsdb": (tsdb_icon, 0.8),
              "report": (report_icon, 0.8), "log": (log_icon, 0.8), "ai": (ai_icon, 0.9)})


def vnode(f: Fig, cx, top, w, h, kind, cls, name, *, hot=False, dashed=False, r=36):
    """세로 노드 카드(vcard와 같은 꼴). dashed면 아직 지식 그래프에 없는 것 — 점선 테두리와 빈 원판. 돌려주는 값: 카드 가운데 y."""
    hh = 2 * r + 12 + (28 if cls else 0) + 32
    y = top + (h - hh) / 2
    if dashed:
        f.add(dash_rect(cx - w / 2, top, w, h, BLUE if hot else NAVY, 4.5 if hot else 3, 12, 9, r=22)
              + [circle(cx, y + r, r, fill=WHITE, stroke=GREY, sw=3)])
    else:
        f.add(box(cx - w / 2, top, w, h, hot) + disc(cx, y + r, r, kind))
    y += 2 * r + 12 - 5
    if cls:
        f.lab("", f"**{cls}**", cx, y, w - 24)
        y += 28
    f.lab(name, "", cx, y, w - 20)
    return top + h / 2


def varrow(f, x, y1, y2, color=NAVY, dashed=False):
    """세로 화살표(위에서 아래면 y1 < y2)."""
    if dashed:
        f.add(dash_arrow([(x, y1), (x, y2)], color))
    else:
        f.add(arrow([(x, y1), (x, y2)], color))


def dash_arrow(pts, color=NAVY, sw=4.5, size=16, on=10, off=8):
    """점선 화살표: 마지막 토막 끝에 화살촉."""
    o = []
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        o += dash_line(x1, y1, x2, y2, color, sw, on, off)
    (xa, ya), (xb, yb) = pts[-2], pts[-1]
    o.append(head(xb, yb, math.atan2(yb - ya, xb - xa), color, size))
    return o


# ───────────────────────── 5회차 그림 ─────────────────────────

# ───────────────────────── 5회차에 더한 아이콘 ─────────────────────────

def bell_icon(st: St):
    """경보: 종과 추."""
    return [path("M -34,26 L -34,-4 Q -34,-40 0,-40 Q 34,-40 34,-4 L 34,26 L 44,38 L -44,38 Z", fill=st.fill, stroke=st.line),
            circle(0, -46, 6, fill=st.accent, stroke=st.line, sw=3), path("M -12,40 Q 0,56 12,40", fill=st.accent, stroke=st.line),
            line(-20, 10, 20, 10, stroke=st.accent, sw=6)]


def gear_icon(st: St):
    """실행하는 부분: 톱니바퀴."""
    o = []
    for k in range(8):
        a = k * math.pi / 4
        x, y = 40 * math.cos(a), 40 * math.sin(a)
        o.append(rect(x - 10, y - 10, 20, 20, 4, fill=st.line, stroke=st.line, sw=2, transform=f"rotate({k * 45} {x:.1f} {y:.1f})"))
    o += [circle(0, 0, 34, fill=st.fill, stroke=st.line), circle(0, 0, 13, fill=st.accent, stroke=st.line)]
    return o


def memo_icon(st: St):
    """늘 함께 일러 주는 말(지시): 클립이 달린 쪽지."""
    o = [rect(-38, -46, 76, 96, 8, fill=st.fill, stroke=st.line), rect(-16, -56, 32, 18, 5, fill=st.accent, stroke=st.line, sw=3)]
    o += [line(-24, y, 24, y, stroke=st.line, sw=3) for y in (-16, 2, 20, 38)]
    return o


def clock_icon(st: St):
    """한도: 시계."""
    return [circle(0, 0, 42, fill=st.fill, stroke=st.line), path("M 0,-24 L 0,0 L 18,12", stroke=st.line, sw=5),
            circle(0, 0, 5, fill=st.accent, stroke=st.line, sw=2)]


def table_icon(st: St):
    """결정표: 머리 줄과 칸."""
    o = [rect(-44, -40, 88, 80, 8, fill=st.fill, stroke=st.line), rect(-44, -40, 88, 22, 8, fill=st.accent, stroke=st.line)]
    o += [line(-44, y, 44, y, stroke=st.line, sw=2.5) for y in (2, 22)]
    o += [line(x, -18, x, 40, stroke=st.line, sw=2.5) for x in (-14, 16)]
    return o


ICONS.update({"bell": (bell_icon, 0.86), "gear": (gear_icon, 0.86), "memo": (memo_icon, 0.82), "clock": (clock_icon, 0.9),
              "table": (table_icon, 0.86)})


def q_badge(cx, cy, r=20):
    """값이 비어 가리지 못한 것: 흰 원과 물음표(글자 없이 선으로)."""
    return [circle(cx, cy, r, fill=WHITE, stroke=NAVY, sw=4),
            path(f"M {cx - r * 0.32},{cy - r * 0.28} Q {cx - r * 0.32},{cy - r * 0.62} {cx},{cy - r * 0.62} "
                 f"Q {cx + r * 0.36},{cy - r * 0.62} {cx + r * 0.36},{cy - r * 0.3} Q {cx + r * 0.36},{cy - r * 0.05} {cx},{cy + r * 0.08} "
                 f"L {cx},{cy + r * 0.24}", stroke=NAVY, sw=4.5),
            circle(cx, cy + r * 0.5, 2.8, fill=NAVY, stroke=NAVY, sw=1)]


def doc_box(x0, y0, x1, y1, ear=18):
    """글 조각 한 장: 오른쪽 위 귀퉁이가 접힌 종이(글 줄은 라벨로 얹는다)."""
    return [path(f"M {x0},{y0} L {x1 - ear},{y0} L {x1},{y0 + ear} L {x1},{y1} L {x0},{y1} Z", fill=WHITE, stroke=NAVY, sw=3),
            path(f"M {x1 - ear},{y0} L {x1 - ear},{y0 + ear} L {x1},{y0 + ear}", fill=PALE, stroke=NAVY, sw=3)]


BOLD_TTF = Path("C:/Windows/Fonts/malgunbd.ttf")   # 덱 빌더의 글꼴(맑은 고딕) 굵은 판 — 라벨 제목은 굵게 쓴다
PX_PER_PT = 1200 / ((13.333 - 2 * 0.6) * 72)       # 1200 px 그림이 본문 폭(빌더 CW = 12.133 in)에 맞춰 놓일 때 1 pt의 그림 px


def title_w(text, pt=16):
    """라벨 제목 한 줄의 실제 폭(그림 px). 글 시작 자리를 여러 줄에서 맞출 때 쓴다(덱 빌더는 가운데 맞춤뿐이다)."""
    from PIL import ImageFont
    if not BOLD_TTF.exists():
        raise SystemExit(f"{BOLD_TTF}: 덱 글꼴이 없어 라벨 폭을 잴 수 없다")
    return ImageFont.truetype(str(BOLD_TTF), 100).getlength(text) / 100 * pt * PX_PER_PT


def est_w(text, pt=16):
    """라벨 글 한 줄의 폭 어림(그림 px). 한글 한 자 ≈ 글자 크기, 영문 · 숫자는 그 반, 빈칸 · 가운뎃점은 1/3."""
    k = pt / 16
    w = 0
    for ch in text:
        if "\uac00" <= ch <= "\ud7a3":
            w += 24
        elif ch in " ·":
            w += 8
        else:
            w += 13
    return w * k



# ───────────────────────── 6회차에 더한 조각 ─────────────────────────

def folder_icon(st: St):
    """스킬 폴더: 탭이 달린 폴더."""
    return [path("M -46,-30 L -46,-40 Q -46,-46 -40,-46 L -12,-46 L 0,-34 L 40,-34 Q 46,-34 46,-28 L 46,38 Q 46,44 40,44 L -40,44 Q -46,44 -46,38 Z",
                 fill=st.fill, stroke=st.line),
            path("M -46,-22 L 46,-22", stroke=st.line), rect(-24, -8, 48, 36, 4, fill=st.accent, stroke=st.line, sw=3)]


ICONS.update({"folder": (folder_icon, 0.86)})


def folder_shape(x0, y0, x1, y1, hot=False, tab=170):
    """폴더 모양 테두리(탭은 왼쪽 위)."""
    c, sw = (BLUE, 5) if hot else (NAVY, 3)
    d = (f"M {x0},{y0 + 30} L {x0},{y0 + 10} Q {x0},{y0} {x0 + 10},{y0} L {x0 + tab - 24},{y0} L {x0 + tab},{y0 + 30} "
         f"L {x1 - 14},{y0 + 30} Q {x1},{y0 + 30} {x1},{y0 + 44} L {x1},{y1 - 14} Q {x1},{y1} {x1 - 14},{y1} L {x0 + 14},{y1} Q {x0},{y1} {x0},{y1 - 14} Z")
    return [path(d, stroke=c, sw=sw, fill=WHITE)]


def doc_hot(x0, y0, x1, y1, ear=18, hot=True):
    """글 한 장(귀퉁이 접힌 종이). hot이면 파란 테두리."""
    c, sw = (BLUE, 4.5) if hot else (NAVY, 3)
    return [path(f"M {x0},{y0} L {x1 - ear},{y0} L {x1},{y0 + ear} L {x1},{y1} L {x0},{y1} Z", fill=PALE if hot else WHITE, stroke=c, sw=sw),
            path(f"M {x1 - ear},{y0} L {x1 - ear},{y0 + ear} L {x1},{y0 + ear}", fill=WHITE, stroke=c, sw=sw)]


def row(f, x0, x1, y, h, title, desc="", *, hot=False, dashed=False, fill=LIGHT, badge=None, strong=False):
    """칸 안의 한 줄(옅은 바탕). badge: 'x' · 'ok'면 오른쪽 끝에 표시를 두고 글은 그만큼 비켜 둔다."""
    if dashed:
        f.add(dash_rect(x0, y, x1 - x0, h, BLUE if hot else NAVY, 4 if hot else 3, 12, 9, r=12))
    else:
        f.add([rect(x0, y, x1 - x0, h, 12, fill=PALE if hot else fill, stroke=BLUE if hot else "none", sw=4 if hot else 0)])
    pad = 0
    if badge:
        bx, by = x1 - 30, y + h / 2
        f.add(cross_badge(bx, by, 16) if badge == "x" else check_badge(bx, by, 16))
        pad = 52
    n = nlines(desc)
    hh = (LH_T if title else 0) + n * LH_D
    f.lab(title, desc, (x0 + x1 - pad) / 2, y + h / 2 - hh / 2 - (6 if title else 4), x1 - x0 - 24 - pad, strong=strong)


def xcard(f, cx, cy, w, h, title, desc="", mark="x", hot=False):
    """글 카드 + 오른쪽 위 표시(✕ 또는 ✓)."""
    f.add(box(cx - w / 2, cy - h / 2, w, h, hot, r=20))
    bx, by = cx + w / 2 - 34, cy - h / 2 + 34
    f.add(cross_badge(bx, by, 18) if mark == "x" else check_badge(bx, by, 18))
    f.lab(title, desc, cx - 24, cy - (LH_T + nlines(desc) * LH_D) / 2 - 6, w - 110)


def plug(kind, x, y, s=15, hot=False):
    """연결 모양 하나: square · tri · round(시스템마다 다른 모양), usbc(통일한 모양)."""
    fill, c = (PALE, BLUE) if (hot or kind == "usbc") else (PALE, NAVY)
    if kind == "square":
        return [rect(x - s, y - s, 2 * s, 2 * s, 3, fill=fill, stroke=c, sw=4)]
    if kind == "tri":
        return [el("polygon", points=f"{x},{y - s - 3} {x + s + 3},{y + s} {x - s - 3},{y + s}", fill=fill, stroke=c, stroke_width=4)]
    if kind == "round":
        return [circle(x, y, s + 1, fill=fill, stroke=c, sw=4)]
    return [rect(x - s - 8, y - s * 0.62, 2 * s + 16, s * 1.24, s * 0.62, fill=fill, stroke=c, sw=4)]


def phone(x, y):
    """기기 하나(충전 선 비유): 높이 60, 안에 화면."""
    return [rect(x - 22, y, 44, 60, 9, fill=WHITE, stroke=NAVY, sw=3), rect(x - 15, y + 8, 30, 34, 4, fill=PALE, stroke="none", sw=0),
            line(x - 7, y + 51, x + 7, y + 51, stroke=NAVY, sw=3)]


# ───────────────────────── 채운 판 · 창 · 말풍선(1~3회차의 꼴) ─────────────────────────

def wdisc(cx, cy, r, kind, fill=WHITE):
    """채운 판 위에 얹는 아이콘 원판(흰 원). 판이 옅은 색이라 원판은 희게 둔다."""
    return [circle(cx, cy, r, fill=fill, stroke="none", sw=0)] + card_icon(kind, cx, cy, r / 62)


def plate(x0, y0, x1, y1, fill=LIGHT, r=24):
    """테두리 없이 채운 판 · 띠. 요소는 이 위에 얹는다(테두리 상자로 묶지 않는다)."""
    return [rect(x0, y0, x1 - x0, y1 - y0, r, fill=fill, stroke="none", sw=0)]


def pill(f, x0, x1, y, h, title, desc="", *, hot=False, strong=False):
    """채운 판 위의 흰 줄 하나. hot이면 파란 테두리."""
    f.add([rect(x0, y, x1 - x0, h, 12, fill=WHITE, stroke=BLUE if hot else "none", sw=4 if hot else 0)])
    hh = (LH_T if title else 0) + nlines(desc) * LH_D
    f.lab(title, desc, (x0 + x1) / 2, y + h / 2 - hh / 2 - (6 if title else 4), x1 - x0 - 24, strong=strong)


def head_row(f, x0, x1, cy, kind, title, desc="", r=26):
    """판의 머리: 왼쪽 흰 원판 아이콘과 그 옆 이름(굵게) · 한 줄."""
    f.add(wdisc(x0 + 18 + r, cy, r, kind))
    tx0 = x0 + 18 + 2 * r + 12
    f.lab(title, desc, (tx0 + x1 - 10) / 2, cy - (LH_T + nlines(desc) * LH_D) / 2 - 6, x1 - 10 - tx0)


def window(f, x0, y0, x1, y1, title, desc=""):
    """코드 창 하나: 머리 띠(점 셋)에 이름, 그 아래가 코드 자리. 돌려주는 값: 머리 띠 아래 y."""
    bar = 54 + nlines(desc) * LH_D
    f.add([rect(x0, y0, x1 - x0, y1 - y0, 16, fill=WHITE, stroke=NAVY, sw=3),
           rect(x0 + 3, y0 + 3, x1 - x0 - 6, bar - 3, 13, fill=LIGHT, stroke="none", sw=0)]
          + [circle(x0 + 28 + i * 20, y0 + 27, 6, fill=c, stroke="none", sw=0) for i, c in enumerate((SKY, GREY, GREY))])
    m = 84 if x1 - x0 > 400 else 12   # 좁은 창은 이름이 한 줄에 들게 점 셋 오른쪽을 다 쓴다
    f.lab(title, desc, (x0 + 84 + x1 - m) / 2, y0 + (bar - LH_T - nlines(desc) * LH_D) / 2 - 5, x1 - m - x0 - 84)
    return y0 + bar


def bubble(x0, y0, x1, y1, side, fill=WHITE, stroke=NAVY, sw=3, r=20):
    """말풍선: side(left · right) 쪽 가운데에 꼬리 — 말한 쪽을 가리킨다."""
    cy = (y0 + y1) / 2
    rt = f"L {x1},{cy - 8} L {x1 + 22},{cy + 16} L {x1},{cy + 10} " if side == "right" else ""
    lt = f"L {x0},{cy + 10} L {x0 - 22},{cy + 16} L {x0},{cy - 8} " if side == "left" else ""
    d = (f"M {x0 + r},{y0} L {x1 - r},{y0} Q {x1},{y0} {x1},{y0 + r} {rt}L {x1},{y1 - r} Q {x1},{y1} {x1 - r},{y1} "
         f"L {x0 + r},{y1} Q {x0},{y1} {x0},{y1 - r} {lt}L {x0},{y0 + r} Q {x0},{y0} {x0 + r},{y0} Z")
    return [path(d, stroke=stroke, sw=sw, fill=fill)]


def slip(x, y, n, hot=False):
    """셈 결과 쪽지 한 장: 안의 짧은 금 n개가 센 수다(글자 없이 수가 같은지 다른지를 보인다)."""
    c = BLUE if hot else NAVY
    return [rect(x, y, 40, 64, 6, fill=WHITE, stroke=c, sw=3)] + [line(x + 9 + j * 7.5, y + 20, x + 9 + j * 7.5, y + 44, stroke=c, sw=3.5) for j in range(n)]


def paper(f, x0, y0, x1, y1, title, hot=False):
    """문서 한 장: 머리 띠(옅은 바탕)에 파일 이름."""
    f.add([rect(x0, y0, x1 - x0, y1 - y0, 18, fill=WHITE, stroke=BLUE if hot else NAVY, sw=4 if hot else 3),
           rect(x0 + 3, y0 + 3, x1 - x0 - 6, 48, 15, fill=LIGHT, stroke="none", sw=0)])
    f.lab(title, "", (x0 + x1) / 2, y0 + 12, x1 - x0 - 40)


def bars(x0, x1, y, n, gap=18, w_last=0.6):
    """글 줄을 나타내는 옅은 막대 n개."""
    o = []
    for i in range(n):
        w = (x1 - x0) * (w_last if i == n - 1 else 1)
        o.append(rect(x0, y + i * gap, w, 8, 4, fill=GREY, stroke="none", sw=0))
    return o


# ───────────────────────── 8회차에 더한 조각 ─────────────────────────

def stamp_icon(st: St):
    """도장: 둥근 손잡이와 넓은 바닥, 그 아래 찍힌 줄."""
    return [path("M -10,-18 L -15,10 L 15,10 L 10,-18 Z", fill=st.fill, stroke=st.line),
            circle(0, -30, 16, fill=st.fill, stroke=st.line),
            rect(-36, 10, 72, 20, 6, fill=st.accent, stroke=st.line), line(-40, 44, 40, 44, stroke=st.line, sw=5)]


def pencil_icon(st: St):
    """고쳐 쓰기: 비스듬한 연필과 그 아래 쓴 줄."""
    return [line(-22, 22, 26, -26, stroke=st.line, sw=16), line(-22, 22, 26, -26, stroke=st.accent, sw=8),
            poly([(-38, 38), (-30, 14), (-14, 30)], fill=st.line), line(-6, 42, 40, 42, stroke=st.line, sw=5)]


ICONS.update({"stamp": (stamp_icon, 0.9), "pencil": (pencil_icon, 0.86)})


def awin(x, y, w=132, h=92, hot=False):
    """승인 창 하나: 머리 띠, 글 한 줄, 단추 둘(승인 · 거절)."""
    c, sw = (BLUE, 4.5) if hot else (NAVY, 3)
    bw = (w - 36) / 2
    return [rect(x, y, w, h, 10, fill=WHITE, stroke=c, sw=sw), rect(x + 3, y + 3, w - 6, 20, 7, fill=PALE if hot else LIGHT, stroke="none", sw=0),
            rect(x + 14, y + 36, w - 28, 8, 4, fill=GREY, stroke="none", sw=0),
            rect(x + 14, y + h - 30, bw, 18, 6, fill=SKY, stroke="none", sw=0), rect(x + 22 + bw, y + h - 30, bw, 18, 6, fill=GREY, stroke="none", sw=0)]


def curve(p0, c, p1, color=NAVY, sw=5, size=16, n=24):
    """굽은 화살표(2차 곡선을 꺾은선으로)."""
    pts = [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * c[0] + t * t * p1[0], (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * c[1] + t * t * p1[1])
           for t in (i / n for i in range(n + 1))]
    return arrow(pts, color, sw, size)


def tag(f, cx, y, w, text, hot=False, h=46):
    """판 아래쪽 꼬리표 하나(흰 알약). hot이면 파란 테두리와 파란 굵은 글."""
    f.add([rect(cx - w / 2, y, w, h, h / 2, fill=WHITE, stroke=BLUE if hot else "none", sw=4 if hot else 0)])
    if hot:
        f.lab(f"**{text}**", "", cx, y + h / 2 - LH_T / 2 - 6, w - 30)
    else:
        f.lab("", text, cx, y + h / 2 - LH_D / 2 - 4, w - 30)


# ───────────────────────── 1단원(5~19장) ─────────────────────────

def n05():
    """5장: 에이전트가 넘긴 목록 한 장(남은 정비마다 정비 요청이 걸렸는지) → 줄마다 아침 담당이 할 일. 직접 걸어야 하는 두 줄만 파랑."""
    f = Fig("카드_05_넘긴목록.svg")
    f.add(disc(96, 200, 58, "ai"))
    f.lab("에이전트", "남은 정비를 / 추려 넘긴다", 96, 268, 180)
    X0, X1 = 236, 690
    paper(f, X0, 0, X1, 392, "남은 정비 · 정비 요청")
    f.add(arrow([(164, 200), (X0 - 10, 200)], NAVY, 4.5, 14))
    f.add(disc(790, 28, 26, "owner"))
    f.lab("아침 담당이 할 일", "", 975, 14, 240)
    rows = [("쿨러 핀 세척", "아직 요청 없음", "직접 건다", True), ("필터 교체", "이미 걸림", "다시 걸지 않는다", False),
            ("팬 소음 점검 — 소음이 다시 나면", "아직 요청 없음 · 조건이 붙음", "조건을 확인한 뒤", True)]
    for i, (t, d, act, hot) in enumerate(rows):
        y = 70 + i * 106
        row(f, X0 + 18, X1 - 18, y, 92, t, d)
        tcard(f, 965, y + 46, 410, 76, act, hot=hot)
        f.add(arrow([(X1 + 8, y + 46), (760 - 10, y + 46)], BLUE if hot else NAVY, 4.5, 14))
    return f.fin(0, foot(f, "에이전트가 **요청까지 걸게 하면** 안 되나?", 392 + 26))


def n07():
    """7장: 에이전트 → 초안 → (HITL — 사람이 승인하는 자리, 옅은 파랑 띠) 사람 → 승인된 초안 → 시스템. 사람 자리만 파랑.
    아래 띠는 앞 회차의 셋째 원리(위험한 셋 · 보내기는 내 손으로)를 이번에 어떻게 잇는지 — 되돌릴 수 없는 일은 여전히 사람이 정한다."""
    f = Fig("카드_07_승인자리.svg")
    CY, R = 150, 70
    f.add(plate(430, 0, 770, 318, PALE, r=28))
    f.lab("**HITL**", "사람이 승인하는 자리", 600, 10, 300)
    f.add(disc(150, CY, R, "ai") + wdisc(600, CY, R, "owner") + [circle(600, CY, R, stroke=BLUE, sw=5)] + disc(1050, CY, R, "gear"))
    f.add(doc_box(300, CY - 52, 380, CY + 52) + bars(314, 366, CY - 28, 2, 16, 1) + [rect(314, CY + 10, 52, 8, 4, fill=SKY, stroke="none", sw=0)]
          + bars(314, 366, CY + 26, 1, 16, 0.6))
    f.add(doc_box(820, CY - 52, 900, CY + 52) + bars(834, 886, CY - 28, 4, 16) + check_badge(900, CY + 52, 18))
    for a, b, c in ((230, 290, NAVY), (390, 520, NAVY), (680, 810, BLUE), (926, 970, BLUE)):
        f.add(arrow([(a, CY), (b, CY)], c, 4.5, 14))
    y = CY + R + 16
    f.lab("에이전트가 초안을 쓴다", "정비 요청 초안 / 그리고 그 근거", 150, y, 280)
    f.lab("사람이 승인한다", "근거를 보고 / 걸지 말지 정한다", 600, y, 260, strong=True)
    f.lab("승인된 그대로 건다", "시스템이 / 정비 요청 등록", 1050, y, 280)
    S0 = 340
    f.add(plate(20, S0, 1180, S0 + 162, LIGHT, r=24))
    f.lab("되돌릴 수 없는 일은 **여전히 사람이 정한다**", "", 600, S0 + 10, 760)
    pill(f, 50, 540, S0 + 56, 94, "앞에서 — 위험한 셋", "셋을 한 에이전트에 다 주지 않고 / 보내기는 내 손으로 했다")
    f.add(arrow([(552, S0 + 103), (628, S0 + 103)], BLUE, 4.5, 14))
    pill(f, 640, 1150, S0 + 56, 94, "이번 — 정비 요청 등록", "승인 자리에서 사람이 정하고 / 시스템이 승인된 그대로 건다", hot=True)
    return f.fin(0, S0 + 162)


def n09():
    """9장: 왼쪽 판 — 승인 창이 쏟아지고 사람은 그냥 누른다(승인 피로). 오른쪽 판 — 창 하나에만 힘을 쓴다(파랑)."""
    f = Fig("카드_09_승인피로.svg")
    f.add(plate(20, 0, 580, 440, LIGHT) + [rect(620, 0, 560, 440, 24, fill=PALE, stroke=BLUE, sw=4)])
    f.lab("쓰기마다 묻는다", "", 300, 18, 420)
    for i in range(6):
        f.add(awin(56 + i * 36, 66 + i * 12))
    f.add(arrow([(380, 142), (420, 142)], NAVY, 4.5, 14) + wdisc(484, 142, 52, "person"))
    f.lab("", "승인 창이 쉴 새 없이 뜬다 / 실제로 사람들은 **93 %**를 그냥 수락했다 / 무엇을 승인하는지 더는 안 본다", 300, 246, 500)
    tag(f, 300, 350, 230, "승인 피로", hot=True, h=54)
    f.lab("되돌릴 수 없는 곳에만", "", 900, 18, 480, strong=True)
    f.add(awin(748, 82, 160, 112, hot=True) + arrow([(920, 142), (984, 142)], BLUE, 4.5, 14) + wdisc(1050, 142, 52, "owner"))
    f.lab("", "위험을 매겨 높은 것만 묻는다 / 내 공간의 되돌릴 수 있는 쓰기는 묻지 않는다 / 되돌릴 수 없는 일 앞에서만 멈춘다", 900, 246, 500)
    tag(f, 900, 354, 280, "위험을 매겨 고른다")
    return f.fin(0, 440)


def n11():
    """11장: 초안 한 장을 받은 사람 → 네 갈래(승인 · 반려 · 다른 안 고르기 · 고쳐서 승인). 결정마다 함께 남는 것은 14장 표가 한 번만 보인다."""
    f = Fig("카드_11_넷.svg")
    CY = 212
    f.add(disc(84, CY, 54, "memo") + disc(282, CY, 62, "owner", edge=True) + arrow([(146, CY), (210, CY)], NAVY, 4.5, 14))
    f.lab("정비 요청 초안", "", 84, CY + 62, 168)
    f.lab("사람", "", 282, CY + 70, 140)
    X0, X1 = 450, 1180
    rows = [("ok", "승인", "그대로 건다"), ("x", "반려", "사유를 적고 걸지 않는다"),
            ("stack", "다른 안 고르기", "1순위가 아닌 안을 고른다"), ("pencil", "고쳐서 승인", "빈 칸을 채우거나 고쳐서 건다")]
    f.add([line(356, CY, 408, CY, stroke=NAVY, sw=4.5), line(408, 47, 408, 377, stroke=NAVY, sw=4.5)])
    for i, (k, t, d) in enumerate(rows):
        cy = 47 + i * 110
        f.add(plate(X0, cy - 47, X1, cy + 47, LIGHT, r=20) + arrow([(408, cy), (X0 - 8, cy)], NAVY, 4.5, 14))
        if k == "ok":
            f.add(check_badge(X0 + 54, cy, 26))
        elif k == "x":
            f.add(cross_badge(X0 + 54, cy, 26))
        else:
            f.add(wdisc(X0 + 54, cy, 30, k))
        f.lab(t, d, (X0 + 100 + X1) / 2, cy - (LH_T + LH_D) / 2 - 6, X1 - X0 - 140)
    return f.fin(0, 424)


def n13():
    """13장: 시간선 — 멈춘 자리(저장) ~ 사람의 답까지가 기다리는 구간(옅은 파랑), 그 사이 기한(종), 사람이 답하면 시스템이 실행.
    시간선 위의 넷(손 · 종 · 사람 · 톱니)마다 아래 칸 하나가 그때 하는 일이다."""
    f = Fig("카드_13_기다린다.svg")
    AY, IY = 156, 56
    cards = [(20, 290, "hand", NAVY, "멈춘 자리를 저장한다", "몇 시간 뒤에 답해도 / 그 자리에서 이어 간다"),
             (305, 620, "bell", WHITE, "기다리고, 늦으면 알린다", "기한이 지나도 / 취소하지 않고 알린다"),
             (635, 870, "owner", BLUE, "사람이 답한다", "승인 · 반려 · / 다른 안 · 고쳐서 승인"),
             (885, 1180, "gear", NAVY, "승인된 것만 실행한다", "시스템이 / 승인된 그대로 건다")]
    xs = [(x0 + x1) / 2 for x0, x1, *_ in cards]
    f.add([rect(xs[0], AY - 22, xs[2] - xs[0], 44, 22, fill=PALE, stroke="none", sw=0)] + arrow([(30, AY), (1180, AY)], GREY, 4, 14))
    ck = (xs[0] + xs[1]) / 2
    f.add([circle(ck, AY, 15, fill=WHITE, stroke=NAVY, sw=3), path(f"M {ck},{AY - 8} L {ck},{AY} L {ck + 6},{AY + 4}", stroke=NAVY, sw=3)])
    for (x0, x1, k, c, t, d), x in zip(cards, xs):
        f.add(disc(x, IY, 52, k) + [circle(x, AY, 11, fill=c, stroke=BLUE if c == BLUE else NAVY, sw=3)])
        f.add(plate(x0, 214, x1, 352, LIGHT, r=20) + [line(x, AY + 16, x, 214 - 6, stroke=NAVY, sw=3)])
        f.lab(t, d, x, 214 + (138 - LH_T - 2 * LH_D) / 2 - 6, x1 - x0 - 26)
    return f.fin(0, 352)


def n15():
    """15장: 쌓이는 기록 가운데 한 줄을 세 칸(누가 · 언제 무엇을 · 왜)으로 펼치고, 칸마다 아래에 그것을 남기는 까닭."""
    f = Fig("카드_15_기록.svg")
    X0, X1, Y0, Y1 = 30, 1150, 24, 214
    for k in (2, 1):
        f.add([rect(X0 + k * 14, Y0 - k * 11, X1 - X0, Y1 - Y0, 18, fill=WHITE, stroke=GREY, sw=3)])
    f.add(box(X0, Y0, X1 - X0, Y1 - Y0, r=18))
    cw = (X1 - X0) / 3
    cells = [("owner", "누가 · 어떤 역할로", "정한 사람의 이름 / 그 사람의 역할", "책임을 묻는다"),
             ("clock", "언제 · 무엇을", "어느 초안을 / 승인 · 반려 · 고쳤나", "나중에 되짚는다"),
             ("memo", "왜", "반려 사유 · / 고른 까닭", "다음에 고칠 곳을 안다")]
    cy = (Y0 + Y1) / 2
    for i, (k, t, d, why) in enumerate(cells):
        cx = X0 + cw * (i + 0.5)
        if i:
            f.add([line(X0 + cw * i, Y0 + 20, X0 + cw * i, Y1 - 20, stroke=GREY, sw=3)])
        f.add(disc(cx - 122, cy, 42, k))
        f.lab(t, d, cx + 50, cy - (LH_T + 2 * LH_D) / 2 - 6, 226)
        f.add(arrow([(cx, Y1 + 10), (cx, 282 - 8)], NAVY, 4.5, 14) + plate(cx - 150, 282, cx + 150, 348, LIGHT, r=20))
        f.lab(why, "", cx, 315 - LH_T / 2 - 6, 270)
    return f.fin(0, 348)


def n17():
    """17장: 두 띠 — 위는 AI의 추천을 사람이 그대로 승인(도장), 아래는 틀린 추천(✕)에 이유(파란 쪽지)를 붙였는데도 승인."""
    f = Fig("카드_17_자동화편향.svg")
    lanes = [(0, "추천을 그대로 받아들인다", "이 버릇이 여러 연구에서 거듭 나타났다 / 74편을 모은 검토(2012)", "추천"),
             (228, "이유를 붙여도 막지 못한다", "AI가 이유를 써 붙이자 / 틀린 추천도 더 받아들였다 / 연구(2021)", "틀린 추천 + 이유")]
    for j, (y0, t, d, rec) in enumerate(lanes):
        f.add(plate(20, y0, 1180, y0 + 204, LIGHT))
        cy = y0 + 84
        f.add(wdisc(96, cy, 46, "ai") + doc_box(210, cy - 44, 278, cy + 44) + bars(222, 266, cy - 22, 4, 15)
              + wdisc(430, cy, 46, "person") + wdisc(600, cy, 46, "stamp"))
        if j:
            f.add([rect(254, cy - 4, 70, 46, 6, fill=PALE, stroke=BLUE, sw=4)] + bars(264, 314, cy + 10, 2, 14, 0.7) + cross_badge(210, cy - 44, 16))
        f.add(arrow([(150, cy), (200, cy)], NAVY, 4.5, 14) + arrow([(334 if j else 288, cy), (376, cy)], NAVY, 4.5, 14)
              + arrow([(484, cy), (546, cy)], NAVY, 4.5, 14))
        ly = cy + 60
        f.lab("", "AI", 96, ly, 80)
        f.lab("", rec, 262, ly, 190)
        f.lab("", "사람", 430, ly, 100)
        f.lab("", "승인", 600, ly, 100)
        f.add([rect(700, y0 + 30, 456, 144, 16, fill=WHITE, stroke="none", sw=0)])
        f.lab(t, d, 928, y0 + 102 - (LH_T + nlines(d) * LH_D) / 2 - 6, 430)
    return f.fin(0, 432)


FIGS_U1 = [n05, n07, n09, n11, n13, n15, n17]


# ───────────────────────── 2단원(25~39장) ─────────────────────────

def n25():
    """25장: 초안 더미 → 사람이 건마다 점검 기록 원문과 대 본다(오가는 화살표) → 지치면 도장(파랑)."""
    f = Fig("카드_25_대조에지친다.svg")
    CY, R = 150, 72
    for k in range(5):
        f.add(doc_box(56 + k * 24, CY - 82 + k * 12, 152 + k * 24, CY + 34 + k * 12))
    f.add(bars(168, 232, CY - 4, 4, 17))
    f.add(arrow([(264, CY), (432, CY)], NAVY, 4.5, 14) + disc(516, CY, R, "owner"))
    f.add(doc_box(748, CY - 76, 840, CY + 44) + doc_box(768, CY - 56, 860, CY + 64) + bars(782, 846, CY - 30, 2, 17, 1)
          + [rect(782, CY + 4, 64, 8, 4, fill=SKY, stroke="none", sw=0)] + bars(782, 846, CY + 21, 2, 17))
    f.lab("", "점검 기록 원문", 804, CY - 76 - 36, 200)
    f.add(arrow([(600, CY - 16), (736, CY - 16)], NAVY, 4.5, 14) + arrow([(736, CY + 16), (600, CY + 16)], NAVY, 4.5, 14))
    f.add(arrow([(874, CY), (984, CY)], BLUE, 4.5, 14) + disc(1070, CY, R, "stamp", edge=True))
    y = CY + R + 26
    f.lab("초안이 여럿 온다", "하루 열 건의 / 정비 요청 초안", 150, y, 270)
    f.lab("건마다 원문을 대 본다", "근거 줄 · 담당 · / 기한 · 조건", 640, y, 330)
    f.lab("지치면 도장 찍기", "정할 일보다 / 대조에 힘을 다 쓴다", 1050, y, 280, strong=True)
    return f.fin(CY - 76 - 36, y + LH_T + 2 * LH_D + 6)


def acard(f, cx, top, w, h, kind, name, desc, hot=False):
    """세로 카드: 큰 아이콘 원판 아래 이름(굵게)과 한두 줄."""
    f.add(box(cx - w / 2, top, w, h, hot) + (wdisc(cx, top + 62, 46, kind) if hot else disc(cx, top + 62, 46, kind)))
    f.lab(name, desc, cx, top + 118, w - 24, strong=hot)


def n28():
    """28장: 「멀티 에이전트」 테두리(파란 테두리 판)는 작성자와 검토자 두 에이전트에만 두른다. 초안은 판 밖의 검사 스크립트(코드)를 거쳐
    검토자에게 가고, 검토자가 짚은 자리는 판 안에서 작성자에게 돌아간다(파란 화살표). 사람은 판 밖 오른쪽에서 받는다."""
    f = Fig("카드_28_멀티에이전트.svg")
    P0, P1, T, B = 30, 900, 70, 314
    CY, R = 152, 56
    WX, RX = 170, 780
    f.lab("**멀티 에이전트**", "여러 에이전트가 한 일을 나눠 맡는 짜임", (P0 + P1) / 2, 0, 600)
    f.add([rect(P0, T, P1 - P0, B - T, 28, fill=PALE, stroke=BLUE, sw=4)])
    f.add(wdisc(WX, CY, R, "ai") + wdisc(RX, CY, R, "ai") + [circle(RX, CY, R, stroke=BLUE, sw=5)])
    f.lab("작성자 에이전트", "정비 요청 초안을 만든다", WX, CY + R + 10, 250)
    f.lab("검토자 에이전트", "뜻을 원문과 대 본다 / 원문을 읽는 도구만", RX, CY + R + 10, 210, strong=True)
    LY = CY - 16                                     # 짚은 자리: 판 안에서 검토자 → 작성자
    f.add(arrow([(RX - R - 8, LY), (WX + R + 10, LY)], BLUE, 5, 16))
    f.lab("짚은 자리", "", (WX + RX) / 2, LY - 48, 150)
    FY, SY = CY + 22, 392                            # 초안: 작성자 → (판 밖) 검사 스크립트 → 검토자
    f.add(arrow([(WX + R + 4, FY), (310, FY), (310, SY), (350 - 8, SY)], NAVY, 5, 16))
    hcard(f, 485, SY, 270, 96, "gear", "검사 스크립트", "딱 떨어지는 대조")
    f.add(arrow([(622, SY), (645, SY), (645, FY), (RX - R - 8, FY)], NAVY, 5, 16))
    f.add(arrow([(RX + R + 8, CY), (1085 - 62 - 10, CY)], NAVY, 5, 16) + disc(1085, CY, 62, "owner"))
    f.lab("사람", "짚인 자리와 원문 줄을 / 보고 승인", 1085, CY + 62 + 10, 220)
    return f.fin(0, SY + 48)


def n30():
    """30장: 옅은 파랑 판 안에서 작성자(왼쪽)와 검토자(오른쪽)가 고리로 돈다 — 위는 고친 초안, 아래(파랑)는 짚은 자리. 28장과 같은 좌우다.
    멈춤은 검토자 쪽에서 나와 → 멈춘다(손) → 사람(파랑)."""
    f = Fig("카드_30_짚고고친다.svg")
    CY = 150
    WX, RX = 180, 530
    f.add(plate(20, 0, 690, 400, PALE, r=32) + wdisc(WX, CY, 60, "ai") + wdisc(RX, CY, 60, "ai"))
    f.add(curve((WX + 48, CY - 50), (355, CY - 122), (RX - 48, CY - 50), NAVY) + curve((RX - 48, CY + 50), (355, CY + 122), (WX + 48, CY + 50), BLUE))
    f.lab("", "고친 초안", 355, CY - 66, 100)
    f.lab("", "**짚은 자리**", 355, CY + 40, 100)
    f.lab("작성자가 고친다", "짚인 자리만", WX, 266, 300)
    f.lab("검토자가 짚는다", "어느 초안의 어느 칸 · / 원문의 어느 줄", RX, 266, 300)
    f.add(arrow([(RX + 68, CY), (756, CY)], NAVY, 4.5, 14) + disc(820, CY, 54, "hand") + arrow([(884, CY), (996, CY)], BLUE, 4.5, 14)
          + disc(1070, CY, 62, "owner", edge=True))
    f.lab("멈춘다", "짚을 것이 없거나 / 정한 횟수에 닿으면", 815, CY + 72, 230)
    f.lab("사람에게 올린다", "짚은 자리 · 고친 곳 · / 원문 줄과 함께", 1068, CY + 72, 236, strong=True)
    return f.fin(0, 400)


def n37():
    """37장: 왼쪽 판 — 한 번 맞고 그 뒤는 물음표. 오른쪽 판(파랑) — 같은 과제를 여덟 번씩, 다 맞은 줄(✓)과 중간에 틀린 줄(✕)."""
    f = Fig("카드_37_매번맞힘.svg")
    f.add(plate(20, 0, 440, 400, LIGHT) + [rect(480, 0, 700, 400, 24, fill=PALE, stroke=BLUE, sw=4)])
    f.lab("한 번 맞힘", "", 230, 20, 380)
    f.add(check_badge(104, 128, 30))
    for x in (196, 276, 356):
        f.add(q_badge(x, 128, 24))
    f.lab("", "한 번 돌려 맞았다 / 다음에도 맞을지 모른다", 230, 204, 380)
    tag(f, 230, 314, 220, "운일 수 있다")
    f.lab("매번 맞힘", "", 830, 20, 400, strong=True)
    for y, bad, end in ((96, (), check_badge), (152, (2, 6), cross_badge)):
        for i in range(8):
            x = 546 + i * 56
            f.add(cross_badge(x, y, 19) if i in bad else check_badge(x, y, 19, fill=WHITE))
        f.add(arrow([(972, y), (1036, y)], NAVY, 4, 13) + end(1082, y, 23))
    f.lab("", "같은 과제를 여러 번 돌린다 / 이름난 모델도 여덟 번을 다 맞힌 비율이 / **25 % 아래**였다", 830, 204, 640)
    tag(f, 830, 310, 240, "현장은 이쪽", hot=True, h=54)
    return f.fin(0, 400)


def n39():
    """39장: 지나온 길 세 칸 — 코드로 될 것(톱니) → 멀티 에이전트(28장의 테두리 그대로: 작성자 ⇄ 검토자 두 에이전트만, 파랑) → 여러 번 채점(✓ 격자)."""
    f = Fig("카드_39_지나온길.svg")
    H = 330
    f.add(box(20, 0, 280, H) + box(350, 0, 500, H, True) + box(900, 0, 280, H))
    f.add(disc(160, 68, 46, "gear"))
    f.lab("코드로 될 것", "검사 스크립트 / 늘 같은 답", 160, 130, 250)
    for x, nm in ((510, "작성자"), (690, "검토자")):
        f.add(wdisc(x, 62, 42, "ai"))
        f.lab("", nm, x, 110, 120)
    f.add(arrow([(560, 50), (640, 50)], NAVY, 4, 12) + arrow([(640, 76), (560, 76)], BLUE, 4, 12))
    f.lab("멀티 에이전트", "작성자와 검토자, 두 에이전트", 600, 152, 440, strong=True)
    for i in range(9):
        x, y = 1040 + (i % 3 - 1) * 40, 28 + (i // 3) * 40
        f.add(cross_badge(x, y, 14) if i == 4 else check_badge(x, y, 14, fill=WHITE))
    f.lab("여러 번 채점", "과제 · 답안지 · 매번 / 붙이기 전과 뒤", 1040, 130, 250)
    for cx, t in ((160, "먼저 코드"), (600, "뜻은 검토자"), (1040, "나아졌나")):
        f.add([rect(cx - 100, 262, 200, 42, 21, fill=WHITE if cx == 600 else LIGHT, stroke="none", sw=0)])
        f.lab("", t, cx, 283 - LH_D / 2 - 4, 180)
    f.add(arrow([(306, H / 2), (344, H / 2)], NAVY, 4, 13) + arrow([(856, H / 2), (894, H / 2)], NAVY, 4, 13))
    return f.fin(0, H)


FIGS_U2 = [n25, n28, n30, n37, n39]


# ───────────────────────── 3단원(45~51장) ─────────────────────────

def n46():
    """46장: 오른쪽으로 오르는 계단 다섯 단. 단 위의 사람과 에이전트는 크기로 몫을 보인다(사람은 작아지고 에이전트는 커진다). 승인 단만 파랑."""
    f = Fig("카드_46_맡기는단.svg")
    steps = [("직접", "사람이 직접 하고 / 에이전트는 돕는다"), ("함께", "둘이 자주 / 주고받는다"), ("조언", "에이전트가 이끌고 / 사람은 물을 때 조언"),
             ("승인", "에이전트가 하고 / 사람은 중요한 것만"), ("지켜보기만", "사람이 끼어들 / 수단이 없다")]
    W, BASE = 220, 420
    for i, (t, d) in enumerate(steps):
        x0, top, hot = 26 + i * 232, 290 - i * 50, i == 3
        f.add([rect(x0, top, W, BASE - top, 16, fill=PALE if hot else LIGHT, stroke=BLUE if hot else "none", sw=4 if hot else 0)])
        f.lab(t, d, x0 + W / 2, top + 14, W - 14, strong=hot)
        sp, sa = 0.85 * (1.0, 0.9, 0.76, 0.62, 0.46)[i], 0.85 * (0.46, 0.62, 0.76, 0.9, 1.0)[i]
        f.add(g(x0 + 66, top - 8 - 42 * sp, sp, person_icon(ON)) + g(x0 + 154, top - 8 - 40 * sa, sa, ai_icon(ON)))
    f.add(arrow([(26, BASE + 24), (1174, BASE + 24)], GREY, 4, 14))
    f.lab("", "오른쪽으로 갈수록 에이전트에게 더 맡긴다", 600, BASE + 36, 500)
    return f.fin(0, BASE + 36 + LH_D + 6)


def n48():
    """48장: 같은 입력이 두 띠로 갈린다 — 위(실제 일): 사람 → 결과 → 현장. 아래(그림자, 파란 점선 띠): 에이전트 → 결과 → 기록에서 멈춤.
    두 결과 사이의 점선 화살표가 견주기다."""
    f = Fig("카드_48_그림자.svg")
    X0, LO = 250, 240          # LO: 아래 띠(그림자)의 위 끝 — 두 띠 사이 틈에 「견준다」를 둔다
    f.add(disc(96, 210, 56, "log"))
    f.lab("같은 입력", "", 96, 273, 160)
    f.add(arrow([(158, 195), (204, 195), (204, 90), (X0 - 8, 90)], NAVY, 4.5, 14) + arrow([(158, 225), (204, 225), (204, LO + 90), (X0 - 8, LO + 90)], BLUE, 4.5, 14))
    f.add(plate(X0, 0, 1180, 180, LIGHT) + plate(X0, LO, 1180, LO + 180, PALE) + dash_rect(X0, LO, 1180 - X0, 180, BLUE, 4, 12, 9, r=24))
    f.lab("실제 일", "사람이 하던 대로 정한다 / 결과가 현장에 닿는다", 440, 90 - (LH_T + 2 * LH_D) / 2 - 6, 330)
    f.lab("그림자", "같은 입력으로 에이전트도 돌린다 / 결과는 기록만 하고 견준다 / 틀려도 현장에 닿지 않는다", 440, LO + 90 - (LH_T + 3 * LH_D) / 2 - 6, 340, strong=True)
    for cy, who, end, c in ((90, "owner", "equip", NAVY), (LO + 90, "ai", "log", BLUE)):
        f.add(wdisc(690, cy, 50, who) + doc_box(800, cy - 44, 868, cy + 44) + bars(812, 856, cy - 22, 4, 15) + wdisc(1070, cy, 50, end))
        f.add(arrow([(748, cy), (792, cy)], c, 4.5, 14) + arrow([(878, cy), (1012, cy)], c, 4.5, 14))
    f.add(dash_line(834, 150, 834, LO + 30, BLUE, 4, 9, 7) + [head(834, 138, -math.pi / 2, BLUE, 14), head(834, LO + 42, math.pi / 2, BLUE, 14)])
    f.lab("", "**견준다**", 772, 197, 90)
    y = foot(f, "앞 실습의 채점도 닮은 꼴 — 실제 일에서는 답안지 대신 **사람이 실제로 한 결정**과 견준다", LO + 196)
    return f.fin(0, y)


FIGS_U3 = [n46, n48]

FIGS = FIGS_U1 + FIGS_U2 + FIGS_U3

def fit_deck(md: Path, labels: dict[str, list[str]]) -> int:
    """덱 MD에서 `- 그림: <폴더>/<이 생성기가 만든 그림>`인 장의 `- 요소:` 목록을 이 생성기의 라벨 줄로 바꿔 쓴다.
    그 장에 `- 요소:` 줄이 없으면 오류로 멈춘다. 돌려주는 값: 바꾼 장 수."""
    lines = md.read_text(encoding="utf-8").split("\n")
    starts = [k for k, s in enumerate(lines) if s.startswith("## SLIDE")] + [len(lines)]
    out, n = lines[:starts[0]], 0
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
    md.write_bytes("\n".join(out).encode("utf-8"))
    return n


def main():
    show = "--라벨" in sys.argv
    labels = {}
    for fn in FIGS:
        f = fn()
        text = f.svg()
        assert "<text" not in text
        assert len(f.labels) <= 17, (f.name, len(f.labels))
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
