"""통합반 7회차 이론 덱의 그림(SVG)을 만든다. 글자는 넣지 않는다(라벨은 덱 MD의 요소로 얹는다).

사용:
  python 만들기_카드.py                    → 이 폴더에 지금 원고가 쓰는 「카드_NN_*.svg」를 쓴다(NN은 장 번호)
  python 만들기_카드.py --라벨             → 그림마다 덱 MD에 붙일 라벨 요소 줄(`라벨 | 설명 | x,y,폭`)을 찍는다
  python 만들기_카드.py --덱맞춤 <덱.md>   → 그 덱에서 이 그림을 쓰는 장의 `- 요소:` 목록을 이 파일의 라벨 줄로 바꿔 쓴다
                                           (라벨 글은 이 파일이 정본이다. 글을 고칠 때는 여기서 고친 뒤 덱맞춤을 돌린다)

그림체는 1~6회차 이론 덱과 같다: 흰 바탕, 선 끝은 둥글게, 덱 색만, 그라디언트 · 그림자 · <text> 없음.
강조(파란 칸 · 파란 테두리 · 파란 글)는 그 장의 풀 자리 용어와 판단을 가르는 것에만 건다. 그림은 모두 1200 × 510이고,
라벨 좌표는 x ÷ 12, y ÷ 5.1(%)로 덱 MD에 옮긴다. 라벨 글이 그 폭에 한 줄로 들지 않을 것 같으면 「폭 좁음」을 찍는다(어림).
6회차 생성기(day06/figures/만들기_카드.py)의 기본 조각(선 · 아이콘 · 카드 · 판 · 말풍선 · 라벨 계산 · 덱맞춤)을 옮겨 왔다 —
확정된 회차의 그림이 이 파일 때문에 바뀌지 않게 import하지 않는다. 원리 장 셋(5 · 17 · 28장)은 `principle` 하나로 그려 같은 꼴이다.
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
    """칸 안의 한 줄(옅은 바탕). badge: 'x' · 'ok' · 'warn' · 'ask'면 오른쪽 끝에 표시를 두고 글은 그만큼 비켜 둔다."""
    if dashed:
        f.add(dash_rect(x0, y, x1 - x0, h, BLUE if hot else NAVY, 4 if hot else 3, 12, 9, r=12))
    else:
        f.add([rect(x0, y, x1 - x0, h, 12, fill=PALE if hot else fill, stroke=BLUE if hot else "none", sw=4 if hot else 0)])
    pad = 0
    if badge:
        bx, by = x1 - 30, y + h / 2
        f.add({"x": cross_badge, "ok": check_badge, "warn": warn_badge, "ask": ask_badge}[badge](bx, by, 16))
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

# ───────────────────────── 7회차에 더한 조각 ─────────────────────────

def mind_icon(st: St):
    """내 머리에 남는 것: 머리와 어깨, 머리 안에 켜진 점."""
    return [path("M -36,46 Q -36,14 0,14 Q 36,14 36,46 Z", fill=st.soft, stroke=st.line),
            circle(0, -16, 30, fill=st.fill, stroke=st.line), circle(0, -16, 12, fill=st.accent, stroke=st.line, sw=3)]


def pass_icon(st: St):
    """출입 카드: 목걸이 구멍, 사진 칸, 글 줄이 있는 카드 — 정해 둔 곳에만 들어가는 권한(12장 다리)."""
    return [rect(-30, -44, 60, 88, 9, fill=st.fill, stroke=st.line), rect(-10, -36, 20, 7, 3, fill=st.line, stroke="none", sw=0),
            rect(-16, -18, 32, 28, 5, fill=st.accent, stroke=st.line, sw=3), line(-16, 22, 16, 22, stroke=st.line, sw=3),
            line(-16, 33, 6, 33, stroke=GREY, sw=3)]


def mail_icon(st: St):
    """메일: 봉투."""
    return [rect(-44, -30, 88, 60, 8, fill=st.fill, stroke=st.line), path("M -40,-27 L 0,6 L 40,-27 Z", fill=st.accent, stroke=st.line, sw=3)]


def send_icon(st: St):
    """보내기: 종이비행기."""
    return [path("M -42,-4 L 44,-40 L 12,44 L -2,10 Z", fill=st.accent, stroke=st.line), line(-2, 10, 44, -40, stroke=st.line, sw=3)]


def doc_icon(st: St):
    """보고서 문서 한 장: 머리 띠와 글 줄."""
    o = [rect(-38, -50, 76, 100, 8, fill=st.fill, stroke=st.line), rect(-38, -50, 76, 20, 8, fill=st.accent, stroke=st.line)]
    o += [line(-24, y, 24 - (14 if y == 32 else 0), y, stroke=st.line, sw=3) for y in (-12, 4, 20, 32)]
    return o


ICONS.update({"mind": (mind_icon, 0.9), "pass": (pass_icon, 0.86), "mail": (mail_icon, 0.86), "send": (send_icon, 0.86),
              "doc": (doc_icon, 0.82)})


def warn_badge(cx, cy, r=18):
    """주의할 것: 흰 세모 안의 느낌표 — ✓(받아들인 것) · ✕(막힌 것)와 뜻이 섞이지 않게, 나쁜 일을 알리는 줄에 쓴다."""
    h = r * 1.7
    return [path(f"M {cx},{cy - h / 2 - 2} L {cx + r},{cy + h / 2 - 2} L {cx - r},{cy + h / 2 - 2} Z", fill=WHITE, stroke=NAVY, sw=4),
            line(cx, cy - h / 2 + 9, cx, cy + h / 2 - 15, stroke=NAVY, sw=4.5), circle(cx, cy + h / 2 - 8, 2.4, fill=NAVY, stroke=NAVY, sw=1)]


def ask_badge(cx, cy, r=18):
    """사람이 승인한 뒤에만: 하늘색 원 안의 사람(머리와 어깨) — ✓(그대로 넣는다) · ✕(뺀다)와 가른다."""
    return [circle(cx, cy, r, fill=PALE, stroke=NAVY, sw=4), circle(cx, cy - r * 0.22, r * 0.28, fill=WHITE, stroke=NAVY, sw=3),
            path(f"M {cx - r * 0.5},{cy + r * 0.62} Q {cx - r * 0.5},{cy + r * 0.12} {cx},{cy + r * 0.12} Q {cx + r * 0.5},{cy + r * 0.12} {cx + r * 0.5},{cy + r * 0.62}",
                 stroke=NAVY, sw=3)]


def tile(x, y, w, h, kind="page", lit=True):
    """작은 파일 하나(page 글 · sheet 표 · mail 봉투). lit이면 닿는 것(파랑), 아니면 닿지 않는 것(회색 빈 칸)."""
    c, k = (BLUE, NAVY) if lit else (GREY, GREY)
    o = [rect(x, y, w, h, 6, fill=PALE if lit else WHITE, stroke=c, sw=3)]
    if kind == "mail":
        o.append(path(f"M {x + 5},{y + 7} L {x + w / 2},{y + h * 0.55} L {x + w - 5},{y + 7}", stroke=k, sw=2.5))
    elif kind == "sheet":
        o += [line(x + 6, y + h * t, x + w - 6, y + h * t, stroke=k, sw=2) for t in (0.34, 0.64)]
        o.append(line(x + w * 0.4, y + 7, x + w * 0.4, y + h - 7, stroke=k, sw=2))
    else:
        o += [line(x + 9, y + h * t, x + w - 9, y + h * t, stroke=k, sw=2.5) for t in (0.3, 0.52, 0.74)]
    return o


def dash_circle(cx, cy, r, color=NAVY, sw=4, n=30):
    """점선 원(짧은 호 n개) — 아직 맡기지 않은 일의 둘레."""
    o = []
    for i in range(n):
        a0 = 2 * math.pi * i / n
        a1 = a0 + 2 * math.pi / n * 0.55
        o.append(path(f"M {cx + r * math.cos(a0):.1f},{cy + r * math.sin(a0):.1f} A {r} {r} 0 0 1 {cx + r * math.cos(a1):.1f},{cy + r * math.sin(a1):.1f}",
                      stroke=color, sw=sw))
    return o


def tag(f, cx, y, w, text, h=38, fill=GREY):
    """꼬리표 하나(알약 모양 칸 안의 작은 글)."""
    f.add([rect(cx - w / 2, y, w, h, h / 2, fill=fill, stroke="none", sw=0)])
    f.lab("", text, cx, y + h / 2 - LH_D / 2 - 4, w - 8)


def paper(f, x0, y0, x1, y1, title, hot=False, strong=False):
    """문서 한 장: 머리 띠(옅은 바탕)에 이름."""
    f.add([rect(x0, y0, x1 - x0, y1 - y0, 18, fill=WHITE, stroke=BLUE if hot else NAVY, sw=4 if hot else 3),
           rect(x0 + 3, y0 + 3, x1 - x0 - 6, 48, 15, fill=LIGHT, stroke="none", sw=0)])
    f.lab(title, "", (x0 + x1) / 2, y0 + 12, x1 - x0 - 40, strong=strong)


def bars(x0, x1, y, n, gap=18, w_last=0.6):
    """글 줄을 나타내는 옅은 막대 n개."""
    return [rect(x0, y + i * gap, (x1 - x0) * (w_last if i == n - 1 else 1), 8, 4, fill=GREY, stroke="none", sw=0) for i in range(n)]


# ───────────────────────── 원리 장(5 · 17 · 28장) — 셋이 같은 꼴 ─────────────────────────

def principle(name, no, L, R, link=True):
    """원리 장: 옅은 파랑 판 왼쪽 위에 「원리 ①」 표, 판 위에 흰 칸 둘(아이콘 원판 · 이름 · 세 줄 · 꼬리표).
    link면 왼쪽(일어나는 일)에서 오른쪽(그래서 정한 것)으로 화살표를 잇고 오른쪽 칸만 강조한다."""
    f = Fig(name)
    f.add(plate(0, 30, 1200, 424, PALE, r=28))
    f.add([rect(40, 2, 170, 56, 28, fill=WHITE, stroke=BLUE, sw=4)])
    f.lab(f"원리 {no}", "", 125, 30 - LH_T / 2 - 5, 150, strong=True)
    for (x0, x1), (kind, t, d, q, hot) in zip(((40, 570), (630, 1160)), (L, R)):
        cx = (x0 + x1) / 2
        f.add([rect(x0, 84, x1 - x0, 316, 22, fill=WHITE, stroke=BLUE if hot else "none", sw=5 if hot else 0)])
        f.add(disc(cx, 152, 50, kind, edge=hot))
        f.lab(t, d, cx, 216, x1 - x0 - 40, strong=hot)
        tag(f, cx, 340, 250, q, fill=SKY if hot else GREY)
    if link:
        f.add(arrow([(578, 242), (622, 242)], BLUE, 5, 15))
    return f.fin(0, 424)


def n05():
    """5장: 원리 ① — 일 두 가지(목적이 내 머리에 남는 일 · 목적이 결과물인 일)를 같은 무게로."""
    return principle("카드_05_원리1.svg", "①",
                     ("mind", "목적이 내 머리에 남는 일", "대신 맡길수록 손해 / 묻고 짚는 돕는 몫만 맡긴다 / 떠올리는 일은 내가", "예: 내 공부", False),
                     ("report", "목적이 결과물인 일", "맡겨도 된다 / 명세로 적어 늘 같게 한다 / 나가기 전에 내가 본다", "예: 매주 쓰는 보고서", False), link=False)


def n17():
    """17장: 원리 ② — 나를 대신해 요청한다 → 되돌릴 수 없는 일만 막는다(사용자 2026-12-11 「다 맡겨도 되는 일 · 내가 누르는 일 … 중대사항만 … 유연하게」)."""
    return principle("카드_17_원리2.svg", "②",
                     ("ai", "나를 대신해 요청한다", "로그인하면 내 권한을 빌려 쓴다 / 할 수 있는 일이 / 내 권한 전부가 될 수 있다", "무엇이 일어나나", False),
                     ("pass", "되돌릴 수 없는 일만 막는다", "읽기 · 정리 · 초안 · 고치기는 맡긴다 / 지우기 · 공유 · 보내기 · 결제만 / 빼거나 내가 누른다", "권한은 어디까지", True))


def n28():
    """28장: 원리 ③ — 읽은 글도 지시가 된다 → 셋을 다 주지 않는다."""
    return principle("카드_28_원리3.svg", "③",
                     ("mail", "읽은 글도 지시가 된다", "남이 보낸 메일 · 공유한 문서도 읽는다 / 글이 어디서 왔는지로 가려내지 못한다 / 앞에서 본 도구 설명 속 숨긴 줄처럼", "왜 위험한가", False),
                     ("hand", "셋을 다 주지 않는다", "내 자료 · 남이 쓴 글 · 보내는 기능 / 셋 가운데 하나를 끊는다 / 보내기 · 공유는 내가", "어떻게 막나", True))


# ───────────────────────── 1단원(6~12장) ─────────────────────────

def n06():
    """6장: 대화 한 장면 — 왼쪽 에이전트, 오른쪽 나. 말풍선 셋이 위에서 아래로(묻는다 → 내가 설명한다 → 빠진 곳을 노트 자리와 함께 짚는다)."""
    f = Fig("카드_06_먼저묻는다.svg")
    AX, PX, CY = 96, 1104, 196
    f.add(disc(AX, CY, 60, "ai") + disc(PX, CY, 60, "person"))
    f.lab("에이전트", "", AX, CY + 66, 170)
    f.lab("나", "", PX, CY + 66, 120)
    f.add(bubble(196, 0, 800, 118, "left"))
    f.lab("에이전트가 묻는다", "「오늘 다시 볼 『스킬』 주제예요. / 노트를 덮고 설명해 보세요」", 498, 59 - (LH_T + 2 * LH_D) / 2 - 5, 560)
    f.add(bubble(400, 146, 1004, 246, "right", fill=LIGHT))
    f.lab("내가 설명한다", "노트를 덮고 내 말로 설명한다", 702, 196 - (LH_T + LH_D) / 2 - 5, 540)
    f.add(bubble(196, 274, 800, 392, "left", fill=PALE, stroke=BLUE, sw=4.5))
    f.add(card_icon("manual", 736, 333, 0.62))
    f.lab("노트와 견줘 짚는다", "「모호한 곳: 언제 펼치는지가 빠졌어요 / — 『스킬』 페이지 둘째 메모」", 450, 333 - (LH_T + 2 * LH_D) / 2 - 5, 480, strong=True)
    return f.fin(0, 392)


def n07():
    """7장: 막대 둘씩 두 판. 두 판 모두 AI를 안 쓴 학생과 견준 값이다(판 머리에 밝힌다 — 48 % · 127 %도 대조군 대비).
    왼쪽은 연습하는 동안(둘 다 높다, 회색), 오른쪽은 AI를 뺀 시험 — AI를 안 쓴 학생의 선에서 답을 주는 쪽만 아래로 내려가고(이 장의 곤란, 파랑),
    묻게 짠 쪽은 선에 붙는다. 막대마다 값 글을 그 막대 바로 위 · 아래에 붙인다."""
    f = Fig("카드_07_빼고본시험.svg")
    f.add(plate(20, 0, 570, 384) + plate(630, 0, 1180, 384))
    f.lab("연습하는 동안", "AI를 안 쓴 학생보다", 295, 12, 400)
    f.lab("AI를 뺀 시험", "AI를 안 쓴 학생보다", 905, 12, 400)
    BY = 300
    f.add([line(50, BY, 540, BY, stroke=NAVY, sw=3)])
    for cx, v, t in ((165, 48, "48 % 높다"), (375, 127, "127 % 높다")):
        h = round(v * 1.2)
        f.add([rect(cx - 55, BY - h, 110, h, 8, fill=GREY, stroke=NAVY, sw=3)])
        f.lab(t, "", cx, BY - h - LH_T - 14, 200)
    RY = 150
    f.add([line(660, RY, 1150, RY, stroke=NAVY, sw=3)])
    f.lab("", "AI를 안 쓴 학생", 1092, RY - LH_D - 20, 164)
    f.add([rect(745 - 55, RY, 110, 100, 8, fill=SKY, stroke=BLUE, sw=4)])
    f.lab("17 % 낮다", "", 745, RY + 100 + 12, 200, strong=True)
    f.add([rect(955 - 55, RY, 110, 10, 4, fill=GREY, stroke=NAVY, sw=3)])
    f.lab("손해가 대부분", "", 955, RY + 24, 200)
    f.lab("사라졌다", "", 955, RY + 24 + LH_T + 14, 200)
    for cx, nm in ((165, "답을 주는 AI로 연습"), (375, "묻게 짠 AI로 연습"), (745, "답을 주는 AI로 연습"), (955, "묻게 짠 AI로 연습")):
        f.lab("", nm, cx, BY + 14, 200)
    return f.fin(0, foot(f, "떠올리는 몫을 대신 맡기면, 아는 것 같아도 내 머리에 남지 않는다", 384 + 20))


def n08():
    """8장: 띠 둘 — 위는 에이전트에게 맡기는 몫, 아래(파랑)는 내가 하는 몫. 띠마다 하는 일 셋을 흰 줄로."""
    f = Fig("카드_08_돕는몫.svg")
    lanes = [(0, "ai", "에이전트에게 맡기는 몫", "묻는 방법은 스킬에", ["오늘 볼 주제를 골라 묻는다", "내 설명을 노트와 견줘 짚는다", "다시 볼 날을 적는다"], False),
             (198, "person", "내가 하는 몫", "머리에 남는 몫", ["노트를 덮는다", "떠올려 내 말로 설명한다", "짚인 곳을 노트에 고친다"], True)]
    for y0, kind, t, q, items, hot in lanes:
        f.add([rect(3, y0, 1194, 176, 26, fill=PALE if hot else LIGHT, stroke=BLUE if hot else "none", sw=5 if hot else 0)])
        f.add(wdisc(66, y0 + 48, 30, kind))
        tw = title_w(t) + 44
        f.lab(t, "", 66 + 30 + 10 + tw / 2, y0 + 48 - LH_T / 2 - 5, tw, strong=hot)
        tag(f, 1040, y0 + 29, 250, q, fill=SKY if hot else GREY)
        for i, s in enumerate(items):
            pill(f, 30 + i * 385, 400 + i * 385, y0 + 94, 62, s)
    return f.fin(0, 376)


def n09():
    """9장: 그림 판 셋 — 같은 말을 되풀이하는 사람 · 시트와 보고서의 셈이 다른 쪽지 · 지난주와 이번 주의 꼴이 다른 보고서 두 장."""
    f = Fig("카드_09_매주보고서.svg")
    cols = [(205, "꼴을 다시 말한다", "맡길 때마다 / 「칸을 이렇게 나눠서」부터"), (600, "합계가 가끔 틀린다", "시트의 숫자와 / 보고서의 합계가 다르다"),
            (995, "주마다 꼴이 다르다", "지난주와 이번 주의 / 칸과 차례가 다르다")]
    for cx, t, d in cols:
        f.add(plate(cx - 185, 0, cx + 185, 372) + plate(cx - 161, 24, cx + 161, 232, WHITE, r=16))
        f.lab(t, d, cx, 252, 340)
    cx = 205
    f.add(card_icon("person", cx - 100, 128, 0.85))
    for y in (44, 104, 164):
        f.add(bubble(cx - 30, y, cx + 136, y + 48, "left", r=14) + bars(cx - 12, cx + 118, y + 14, 2, 14, 0.6))
    cx = 600
    # 시트 → 그 셈 쪽지, 보고서 → 그 셈 쪽지를 화살표로 잇고, 두 쪽지를 가운데 ✕로 이어 「두 합계가 다르다」를 그림으로 보인다
    f.add(card_icon("sheet", cx - 86, 84, 0.72) + card_icon("report", cx + 86, 84, 0.72))
    f.add(arrow([(cx - 86, 118), (cx - 86, 138)], NAVY, 3.5, 10) + arrow([(cx + 86, 118), (cx + 86, 138)], NAVY, 3.5, 10))
    f.add(slip(cx - 106, 142, 3) + slip(cx + 66, 142, 4, hot=True)
          + [line(cx - 62, 174, cx - 22, 174, stroke=NAVY, sw=3), line(cx + 22, 174, cx + 62, 174, stroke=NAVY, sw=3)] + cross_badge(cx, 174, 18))
    cx = 995
    for dx, new in ((-76, False), (76, True)):
        x0 = cx + dx - 58
        f.add([rect(x0, 44, 116, 168, 10, fill=WHITE, stroke=BLUE if new else NAVY, sw=4 if new else 3)])
        blocks = [(12, 14, 42, 64), (62, 14, 42, 64), (12, 88, 92, 28), (12, 126, 92, 28)] if new else [(12, 14, 92, 28), (12, 52, 92, 28), (12, 90, 92, 28), (12, 128, 92, 26)]
        f.add([rect(x0 + a, 44 + b, c, d2, 5, fill=GREY, stroke="none", sw=0) for a, b, c, d2 in blocks])
    return f.fin(0, 372)


def n11():
    """11장: 고쳐 준 말(쪽지 셋 — 9장의 걸림에 실제로 고쳐 준 말) → 명세 한 장(해야 할 일 · 하면 안 되는 일 · 완료 확인 기준)
    → 그대로 만든 스킬 폴더(셈은 스킬에 든 프로그램 — 9장 「합계가 틀린다」의 답)."""
    f = Fig("카드_11_명세한장.svg")
    f.lab("고쳐 준 말", "먼저 한 번 맡겨 보며", 135, 92, 250)
    for y, s in ((166, "「칸 넷으로 나눠 줘」"), (232, "「합계는 시트 숫자로」"), (298, "「없는 성과는 쓰지 마」")):
        f.add([rect(20, y, 230, 50, 14, fill=LIGHT, stroke=NAVY, sw=3)])
        f.lab("", s, 135, y + 25 - LH_D / 2 - 4, 222)
    X0, X1 = 320, 860
    f.add(arrow([(262, 257), (X0 - 12, 257)], NAVY, 4.5, 14))
    paper(f, X0, 0, X1, 446, "명세 한 장", hot=True, strong=True)
    secs = [(66, "해야 할 일", "칸 넷: 이번 주 실적 · 한 일 · / 문제와 조치 · 다음 주 할 일"),
            (190, "하면 안 되는 일", "시트에 없는 숫자, 메모에 없는 성과를 / 지어내지 않는다"),
            (314, "완료 확인 기준", "칸 넷이 다 있고, / 숫자마다 시트의 어느 칸인지 붙었다")]
    for y, t, d in secs:
        f.add([rect(X0 + 22, y, X1 - X0 - 44, 110, 12, fill=LIGHT, stroke="none", sw=0), rect(X0 + 22, y, 10, 110, 4, fill=SKY, stroke="none", sw=0)])
        f.lab(t, d, (X0 + X1) / 2 + 8, y + 55 - (LH_T + 2 * LH_D) / 2 - 6, X1 - X0 - 90)
    f.add(folder_shape(932, 150, 1192, 360, hot=True, tab=96))
    f.lab("스킬", "명세 그대로 만든다 / 합계 · 평균은 / 스킬에 든 프로그램이", 1062, 210, 236)
    f.add(arrow([(X1 + 12, 257), (932 - 12, 257)], BLUE, 5, 15))
    return f.fin(0, 446)


def n12():
    """12장: 지나온 길 — 일 둘(내 공부 · 매주 쓰는 보고서)을 판 둘로, 판마다 맡기는 몫과 내가 하는 몫. 아래 띠가 다음 단원으로 넘기는 다리."""
    f = Fig("카드_12_지나온길.svg")
    cols = [(20, 580, "mind", "내 공부", "묻기 · 노트와 견줘 짚기 · 다시 볼 날 적기", "떠올려 설명하기 · 노트 고치기"),
            (620, 1180, "report", "매주 쓰는 보고서", "명세대로 쓰기 · 셈은 스킬에 든 프로그램", "명세 쓰기 · 나가기 전에 보기")]
    for X0, X1, k, nm, a, m in cols:
        f.add(plate(X0, 0, X1, 300))
        head_row(f, X0, X1, 46, k, nm, r=28)
        pill(f, X0 + 20, X1 - 20, 92, 88, "에이전트에게 맡기는 몫", a)
        pill(f, X0 + 20, X1 - 20, 192, 88, "내가 하는 몫", m)
    BY = 322
    f.add([rect(20, BY, 1160, 66, 18, fill=PALE, stroke=BLUE, sw=3)] + card_icon("pass", 82, BY + 33, 0.42))
    f.lab("", "맡기려면 에이전트가 **내 노션 · 내 시트에 닿아야 한다** — 권한은 다음 단원에서", 630, BY + 33 - LH_D / 2 - 4, 1000)
    return f.fin(0, BY + 66)


# ───────────────────────── 2단원(16~22장) ─────────────────────────

def n16():
    """16장: 화면의 실물 모양 — AI 앱 창(메일을 잇는 줄) → 동의 화면(이 앱이 할 일 줄과 허용 단추) → 내 메일함 위의 앱."""
    f = Fig("카드_16_허용단추.svg")
    window(f, 20, 0, 340, 350, "AI 앱")
    f.add(bars(48, 300, 84, 2, 20, 0.6))
    f.add([rect(40, 148, 280, 76, 14, fill=PALE, stroke=BLUE, sw=4)] + card_icon("mail", 86, 186, 0.46)
          + [rect(232, 170, 62, 32, 16, fill=WHITE, stroke=NAVY, sw=3), circle(278, 186, 10, fill=SKY, stroke=NAVY, sw=3)])
    f.add(bars(128, 208, 176, 2, 16, 0.7) + bars(48, 300, 262, 3, 20, 0.5))
    f.lab("지메일 잇기", "AI 앱이 내 메일을 / 잇자고 한다", 180, 366, 330)
    D0 = 430
    f.add([rect(D0, 0, 340, 350, 18, fill=WHITE, stroke=NAVY, sw=3), rect(D0 + 3, 3, 334, 72, 15, fill=LIGHT, stroke="none", sw=0)])
    f.add(wdisc(D0 + 50, 39, 24, "person") + bars(D0 + 90, D0 + 250, 26, 2, 18, 0.6))
    for i, y in enumerate((112, 158, 204)):
        f.add([circle(D0 + 44, y, 12, fill=PALE, stroke=NAVY, sw=3), path(f"M {D0 + 38},{y} L {D0 + 42},{y + 5} L {D0 + 50},{y - 4}", stroke=NAVY, sw=3),
               rect(D0 + 72, y - 5, 220 - i * 40, 10, 5, fill=GREY, stroke="none", sw=0)])
    f.add([rect(D0 + 34, 266, 124, 54, 27, fill=LIGHT, stroke=GREY, sw=3), rect(D0 + 182, 266, 124, 54, 27, fill=PALE, stroke=BLUE, sw=5),
           path(f"M {D0 + 232},{293} L {D0 + 241},{302} L {D0 + 257},{284}", stroke=BLUE, sw=6)])
    f.lab("허용 단추", "이 앱이 할 일을 읽고 / 내가 누른다", D0 + 170, 366, 330)
    RX = 1010
    f.add([circle(RX, 176, 118, fill=PALE, stroke=BLUE, sw=5)] + card_icon("mail", RX - 14, 160, 1.5)
          + [circle(RX + 64, 232, 44, fill=WHITE, stroke=NAVY, sw=3)] + card_icon("ai", RX + 64, 232, 0.6))
    f.lab("내 계정으로 움직인다", "앱이 내 메일을 / 읽고 · 쓰고 · 보낼 수 있다", RX, 366, 330, strong=True)
    f.add(arrow([(352, 176), (D0 - 12, 176)], NAVY, 4.5, 14) + arrow([(D0 + 352, 176), (RX - 118 - 12, 176)], BLUE, 5, 15))
    return f.fin(0, 366 + 5 + LH_T + 2 * LH_D)


def n18():
    """18장: 로그인으로 이은 에이전트 → 내 노션의 페이지 여섯이 모두 파랗게(닿는다). 오른쪽 세 줄은 다 나쁜 일이라 ✓ · ✕ 대신
    주의 표시를 단다(✓ · ✕는 19 · 22 · 31장에서 받아들인 것 · 막힌 것을 뜻한다). 노션 쪽에는 줄일 칸이 없다는 것까지 — 줄이는 곳은 19장."""
    f = Fig("카드_18_권한전부.svg")
    f.add(disc(110, 176, 64, "ai") + [circle(160, 228, 26, fill=WHITE, stroke=NAVY, sw=3)] + card_icon("person", 160, 228, 0.36))
    f.lab("에이전트", "로그인으로 이었다", 110, 264, 220)
    P0, P1 = 290, 700
    f.add(plate(P0, 0, P1, 384, PALE))
    f.lab("내 노션 권한 전부", "", (P0 + P1) / 2, 14, 380)
    for i in range(6):
        x, y = P0 + 44 + (i % 3) * 116, 64 + (i // 3) * 158
        f.add(doc_hot(x, y, x + 90, y + 110, ear=16) + bars(x + 14, x + 72, y + 36, 3, 18, 0.6))
    f.lab("", "학습노트", P0 + 89, 64 + 110 + 8, 110)
    f.add(arrow([(186, 176), (P0 - 12, 176)], BLUE, 5, 15))
    for y, t, d in ((16, "볼 수 있는 페이지", "다 읽는다 — 학습노트 밖도"), (140, "고칠 수 있는 페이지", "다 고친다 — 학습노트도"),
                    (264, "지우기만 빼 둘 칸", "노션 쪽에는 없다")):
        row(f, 770, 1180, y, 104, t, d, badge="warn" if t.startswith("지우기") else None)      # 읽고 고치는 일은 되돌릴 수 있어 걸리는 것은 지우기 하나(2026-12-11 새 기준)
    return f.fin(0, 384)


def n19():
    """19장: 노션은 에이전트 쪽에서 지우기만 뺀다 — 줄마다 도구 묶음(찾기 · 읽기 / 만들기 · 고치기 / 지우기), 가운데 노션 쪽은 셋 다
    「된다」(로그인한 권한 전부 — 고를 칸이 없다), 오른쪽 파란 판의 에이전트 쪽 허용 목록만 줄마다 다르다(넣는다 ✓ · 넣는다 ✓ · 뺀다 ✕).
    내 노트에 적고 고치는 일은 되돌릴 수 있어 맡기고, 지우기만 뺀다(사용자 2026-12-11 「중대사항만 … 유연하게」 — 앞 판의 「쓰기는
    부를 때마다 승인」은 없앴다)."""
    f = Fig("카드_19_에이전트쪽.svg")
    f.add([rect(704, 0, 490, 372, 26, fill=PALE, stroke=BLUE, sw=5)])
    f.lab("", "노션이 내놓는 도구", 200, 22, 300)
    f.lab("", "노션 쪽", 560, 22, 160)
    f.lab("에이전트 쪽 허용 목록", "", 949, 16, 440, strong=True)
    rows = [("찾기 · 읽기", "페이지를 찾고 읽는다", "넣는다", "ok"), ("만들기 · 고치기", "내 노트에 적고 고친다", "넣는다", "ok"),
            ("지우기", "페이지를 지운다", "뺀다", "x")]
    for i, (t, d, a, b) in enumerate(rows):
        y = 72 + i * 98
        f.add([rect(10, y, 670, 82, 16, fill=LIGHT, stroke="none", sw=0), rect(480, y + 16, 160, 50, 25, fill=WHITE, stroke="none", sw=0)])
        f.lab(t, d, 225, y + 41 - (LH_T + LH_D) / 2 - 6, 400)
        f.lab("된다", "", 560, y + 41 - LH_T / 2 - 5, 140)
        row(f, 728, 1170, y, 82, a, badge=b, fill=WHITE, strong=(b == "ok"))
    return f.fin(0, foot(f, "읽고 적는 일은 맡기고 지우기만 뺀다 — 목록에 없는 도구는 LLM이 불러도 실행되지 않는다", 372 + 22))


def n21():
    """21장: 범위를 처음 푸는 장 — 왼쪽 서비스마다 서버(작은 파일 넷) → 가운데 동의 화면(16장과 같은 꼴, 한 줄을 파란 테두리로 짚어
    「한 줄이 범위 하나」) → 오른쪽 허용한 범위 안의 에이전트. 앞 회차의 「닿는 범위」와 다른 점은 덱의 참고 줄이 맡는다."""
    f = Fig("카드_21_동의화면.svg")
    f.add(plate(20, 0, 330, 340))
    for (x, y, kind) in ((86, 64, "sheet"), (196, 64, "page"), (86, 174, "page"), (196, 174, "mail")):
        f.add(tile(x, y + (8 if kind == "mail" else 0), 64, 56 if kind == "mail" else 72, kind))
    f.lab("서비스마다 서버", "시트 · 드라이브 · 독스 · / 지메일마다 공식 MCP 서버", 175, 356, 310)
    D0, D1 = 420, 780
    f.add([rect(D0, 0, D1 - D0, 340, 18, fill=WHITE, stroke=NAVY, sw=3), rect(D0 + 3, 3, D1 - D0 - 6, 72, 15, fill=LIGHT, stroke="none", sw=0)])
    f.add(wdisc(D0 + 50, 39, 24, "person") + bars(D0 + 90, D0 + 270, 26, 2, 18, 0.6))
    for i, y in enumerate((126, 192, 258)):
        if i == 0:
            f.add([rect(D0 + 18, y - 28, D1 - D0 - 36, 56, 14, fill=PALE, stroke=BLUE, sw=4)])
        f.add([circle(D0 + 48, y, 12, fill=PALE, stroke=NAVY, sw=3), path(f"M {D0 + 42},{y} L {D0 + 46},{y + 5} L {D0 + 54},{y - 4}", stroke=NAVY, sw=3),
               rect(D0 + 76, y - 5, 250 - i * 50, 10, 5, fill=GREY, stroke="none", sw=0)])
    f.lab("동의 화면", "이 앱이 할 일이 한 줄씩 / 그 한 줄이 **범위**(scope) 하나", (D0 + D1) / 2, 356, 400)
    RX = 1015
    f.add(plate(860, 0, 1170, 340) + [rect(900, 60, 230, 220, 110, fill=PALE, stroke="none", sw=0)] + wdisc(RX, 170, 64, "ai"))
    f.lab("허용한 범위 안에서만", "에이전트는 그 안에서 / 움직인다", RX, 356, 310)
    f.add(arrow([(342, 170), (D0 - 12, 170)], NAVY, 4.5, 14) + arrow([(D1 + 12, 170), (860 - 12, 170)], NAVY, 4.5, 14))
    return f.fin(0, 356 + 5 + LH_T + 2 * LH_D)


def n22():
    """22장: 범위마다 한 줄 — 가운데 파일 여덟 칸 가운데 닿는 것만 파랗다(시트 보기는 전부, 「이 앱이 만든 파일만」은 하나).
    오른쪽은 넓이와 그 범위에 함께 묶인 일(구글 범위 안내 원문 그대로: 가장 좁은 범위도 보기 · 고치기 · 만들기 · 지우기가 한 묶음).
    메일 범위의 견줌은 31장이 맡는다(윤문 지적 2026-12-11 — 이 장에서는 쓰이지 않고 빽빽하기만 했다). 아래 두 칸이 범위로 못 줄이는 것과 그 처리다 — 넓게 닿는 읽기는 허용 목록으로
    줄지 않으니 맡길 자료로(LLM에게 건너간다), 묶음 속 필요 없는 일은 허용 목록에서 도구로 뺀다."""
    f = Fig("카드_22_범위의넓이.svg")
    f.lab("", "동의 화면의 범위", 180, 0, 300)
    f.lab("", "닿는 것", 602, 0, 200)
    f.lab("", "넓이 · 함께 묶인 일", 1022, 0, 300)
    rows = [("시트 보기", None, "sheet", 8, "넓다", "내 시트 전부 — 보기만", False),
            ("이 앱이 만든", "파일만", "page", 1, "좁다", "그 파일만 · 구글이 권하는 범위 / 보기 · 고치기 · 만들기 · 지우기", True)]
    RH, RG = 132, 152      # 두 줄이라 띠를 높여 오른쪽 세 줄 글이 띠 안에 넉넉히 든다
    for i, (a, b, kind, n, wd, ds, hot) in enumerate(rows):
        y = 40 + i * RG
        cy = y + RH / 2
        f.add([rect(3, y, 1194, RH, 20, fill=PALE if hot else LIGHT, stroke=BLUE if hot else "none", sw=5 if hot else 0)])
        if b:
            f.lab(a, "", 180, cy - 34, 330, strong=hot)
            f.lab(b, "", 180, cy - 4, 330, strong=hot)
        else:
            f.lab(a, "", 180, cy - LH_T / 2 - 5, 330, strong=hot)
        for j in range(8):
            f.add(tile(376 + j * 58, cy - (20 if kind == "mail" else 28), 46, 40 if kind == "mail" else 56, kind, j < n))
        f.lab(wd, ds, 1022, cy - (LH_T + nlines(ds) * LH_D) / 2 - 5, 340, strong=hot)
    last = 40 + (len(rows) - 1) * RG + RH
    f.lab("", "범위로 못 줄이는 것은", 600, last + 28, 300)
    Y = last + 28 + LH_D + 16
    row(f, 3, 590, Y, 104, "넓게 닿는 읽기", "읽은 글은 LLM에게 건너간다 → 회사 자료는 회사가 허용한 것만")
    row(f, 610, 1197, Y, 104, "묶음 속 지우기", "되돌릴 수 없는 일은 허용 목록에서 도구로 뺀다")
    return f.fin(0, Y + 104)


def n23():
    """23장: 지나온 길 — 위는 「이번 주 보고서 써 줘」로 생기는 장면(시트의 숫자 · 노션의 한 주 메모 → 보고서 에이전트 → 보고서),
    아래 판은 원리 ②의 줄이는 길 둘(서비스 쪽 · 에이전트 쪽)을 노션 · 구글 두 줄로 견준다 — 노션은 서비스 쪽에서 못 줄여 에이전트 쪽으로,
    구글은 서비스 쪽(범위)에서 줄이고 남는 것을 에이전트 쪽으로. 실습 설정 이름(어느 범위 · 어느 페이지)은 두지 않는다."""
    f = Fig("카드_23_보고서한마디.svg")
    hcard(f, 190, 48, 340, 92, "sheet", "시트의 숫자")
    hcard(f, 190, 160, 340, 92, "memo", "노션의 한 주 메모")
    AX, AY = 610, 104
    f.add(disc(AX, AY, 64, "ai"))
    f.lab("보고서 에이전트", "", AX, AY + 70, 240)
    f.add(arrow([(372, 56), (AX - 74, AY - 22)], NAVY, 4.5, 14) + arrow([(372, 152), (AX - 74, AY + 22)], NAVY, 4.5, 14))
    hcard(f, 1000, AY, 360, 104, "doc", "보고서가 생긴다", hot=True, strong=True)
    f.add(arrow([(AX + 76, AY), (820 - 12, AY)], BLUE, 5, 15))
    P = 240
    f.add(plate(0, P, 1200, P + 210))
    f.lab("", "서비스 쪽에서", 500, P + 14, 300)
    f.lab("", "에이전트 쪽에서", 990, P + 14, 300)
    for i, (nm, svc, agt, warn) in enumerate((("노션", "줄일 칸이 없다 — 내 권한 전부", "지우기만 뺀다", True),
                                             ("구글", "구글이 권하는 좁은 범위", "묶음 속 지우기는 뺀다", False))):
        y = P + 52 + i * 78
        f.lab(nm, "", 120, y + 32 - LH_T / 2 - 5, 160)
        row(f, 220, 780, y, 64, svc, badge="warn" if warn else None, fill=WHITE)
        row(f, 800, 1180, y, 64, agt, fill=WHITE)
    return f.fin(0, P + 210)


# ───────────────────────── 3단원(27~32장) ─────────────────────────

def n27():
    """27장: 큰 원판 셋 — 보고서(맡긴 데까지 ✓) → 팀장에게 공유 → 메일로 보내기. 아직 맡기지 않은 뒤의 둘은 점선 둘레, 새로 맡기려는 메일만 파랑.
    팀장은 체크 표시 없는 사람 그림으로 둔다(✓는 이미 맡긴 보고서에만)."""
    f = Fig("카드_27_보내기까지.svg")
    items = [(200, "report", "보고서를 쓴다", "앞에서 / 맡긴 데까지", 0), (600, "person", "팀장에게 공유한다", "문서를 볼 수 / 있게 한다", 1),
             (1000, "mail", "메일로 보낸다", "메일 서버를 / 더 이으면 된다", 2)]
    for cx, k, t, d, m in items:
        f.add([circle(cx, 122, 104, fill=PALE, stroke="none", sw=0)] + card_icon(k, cx, 122, 1.5))
        if m == 0:
            f.add(check_badge(cx + 80, 46, 22))
        else:
            f.add(dash_circle(cx, 122, 114, BLUE if m == 2 else NAVY, 5 if m == 2 else 3.5))
        f.lab(t, d, cx, 254, 300, strong=(m == 2))
    f.add(arrow([(330, 122), (470, 122)], NAVY, 5, 16) + arrow([(730, 122), (870, 122)], BLUE, 5, 16))
    return f.fin(0, 254 + 5 + LH_T + 2 * LH_D)


def n30():
    """30장: 가운데 에이전트 하나로 셋이 모인다 — 왼쪽 위 내 자료, 왼쪽 아래 남이 쓴 글(파란 화살표로 들어온다), 오른쪽 밖으로 보내는 기능(파란 화살표로 나간다)."""
    f = Fig("카드_30_위험한셋.svg")
    CX, CY = 600, 200
    f.add([circle(CX, CY, 84, fill=PALE, stroke=BLUE, sw=5)] + card_icon("ai", CX, CY, 1.15))
    f.lab("한 에이전트", "", CX, CY + 98, 200)
    cards = [(215, 96, "sheet", "내 자료에 닿는다", "내 시트 · 문서 · 메일", "하나"), (215, 304, "mail", "남이 쓴 글을 읽는다", "받은 메일 · 공유받은 문서", "둘"),
             (985, 200, "send", "밖으로 보낼 수 있다", "메일 보내기 · 파일 공유", "셋")]
    for cx, cy, k, t, d, q in cards:
        hcard(f, cx, cy, 400, 124, k, t, d)
        tag(f, cx - 130, cy - 81, 84, q)
    f.add(arrow([(424, 112), (522, 158)], NAVY, 4.5, 14) + arrow([(424, 290), (522, 244)], BLUE, 5, 15)
          + arrow([(CX + 94, CY), (775, CY)], BLUE, 5, 15))
    return f.fin(15, 366)


def n31():
    """31장: 왼쪽은 서비스 쪽 — 범위로 초안만 고른다. 메일을 다 다루는 범위(읽기 · 쓰기 · 보내기 — 고르지 않음 ✕)와 「새 이메일
    초안 작성」 범위(초안 만들기만 — 고른다 ✓, 파란 테두리)를 동의 화면의 한 줄처럼 견주고, 「이 범위에는 보내기가 없다」 → ✓ 고른다.
    오른쪽(파랑)은 에이전트 쪽 허용 목록 두 줄(초안 만들기 ✓ · 보내기 · 답장 · 전달 · 공유 ✕ → 뺀다 ✓). 맨 아래 한 줄이 두 겹이다.
    초안만 되는 범위는 2026-12-11 실측(구글 콘솔 「새 이메일 초안 작성」 — 민감, 그 범위 하나로 받은 토큰으로 초안 만들기가 됨)."""
    f = Fig("카드_31_범위와허용목록.svg")
    f.add(plate(20, 0, 560, 404))
    f.lab("범위로 초안만 고른다", "", 290, 14, 400)
    for y, nm, cells, chosen in ((56, "메일을 다 다루는 범위", ("읽기", "쓰기", "보내기"), False), (164, "새 이메일 초안 작성", ("초안 만들기",), True)):
        f.lab("", nm, 290, y, 420)
        ry = y + 36
        f.add([rect(50, ry, 480, 56, 12, fill=WHITE, stroke=BLUE if chosen else "none", sw=4 if chosen else 0)])
        f.add(check_badge(80, ry + 28, 13) if chosen else cross_badge(80, ry + 28, 13))
        cw = (512 - 106) / len(cells)
        for k, c in enumerate(cells):
            cx = 106 + cw * (k + 0.5)
            f.lab(c, "", cx, ry + 28 - LH_T / 2 - 5, cw - 16, strong=chosen)
            if k:
                f.add([line(106 + cw * k, ry + 12, 106 + cw * k, ry + 44, stroke=GREY, sw=3)])
    f.lab("", "이 범위에는 / 보내기가 없다", 290, 272, 440)
    f.add([rect(190, 336, 200, 54, 27, fill=WHITE, stroke="none", sw=0)] + check_badge(224, 363, 16))
    f.lab("고른다", "", 306, 363 - LH_T / 2 - 5, 130)
    f.add([rect(640, 0, 540, 404, 26, fill=PALE, stroke=BLUE, sw=5)])
    f.lab("허용 목록에서도 뺀다", "", 910, 14, 400, strong=True)
    for y, t, b in ((70, "초안 만들기만 넣는다", "ok"), (160, "보내기 · 답장 · 전달 · 공유는 뺀다", "x")):
        row(f, 664, 1156, y, 70, t, badge=b, fill=WHITE)
    f.lab("", "목록에 없는 도구는 / LLM이 적어 내도 실행되지 않는다", 910, 262, 460)
    f.add([rect(810, 336, 200, 54, 27, fill=WHITE, stroke="none", sw=0)] + check_badge(844, 363, 16))
    f.lab("뺀다", "", 926, 363 - LH_T / 2 - 5, 130, strong=True)
    return f.fin(0, foot(f, "범위로 초안만 고르고, 보내기는 허용 목록에서도 뺀다 — 두 겹으로 막는다", 404 + 22))


def n32():
    """32장: 번호 원 셋을 이은 띠 위에 장면 셋 — 초안과 보고서를 나란히 견준다 · 받는 사람 칸의 낯선 주소(?) · 보내기 단추를 내가 누른다(파랑)."""
    f = Fig("카드_32_나가기전에.svg")
    f.add(plate(0, 30, 1200, 262, PALE, r=28) + [line(200, 30, 1000, 30, stroke=GREY, sw=3)])
    steps = [(200, "초안의 내용을 읽는다", "숫자 · 문장이 / 보고서와 같은가", False), (600, "받는 사람 칸을 본다", "낯선 주소가 / 끼지 않았나", False),
             (1000, "공유와 보내기는 내가", "남에게 내보내는 일은 / 내 손으로", True)]
    for i, (cx, t, d, hot) in enumerate(steps):
        f.add([circle(cx, 30, 24, fill=WHITE, stroke=BLUE if hot else NAVY, sw=4)])
        f.lab(str(i + 1), "", cx, 30 - LH_T / 2 - 5, 44, strong=hot)
        f.add([rect(cx - 160, 72, 320, 170, 18, fill=WHITE, stroke=BLUE if hot else "none", sw=5 if hot else 0)])
        f.lab(t, d, cx, 278, 340, strong=hot)
    for dx in (-72, 72):
        x0 = 200 + dx - 46
        f.add(doc_box(x0, 92, x0 + 92, 222, ear=16) + bars(x0 + 14, x0 + 78, 126, 4, 20, 0.6))
    f.add([line(189, 151, 211, 151, stroke=BLUE, sw=4.5), line(189, 165, 211, 165, stroke=BLUE, sw=4.5)])
    f.add([rect(470, 104, 76, 10, 5, fill=GREY, stroke="none", sw=0), rect(470, 128, 260, 62, 12, fill=WHITE, stroke=NAVY, sw=3),
           rect(484, 143, 100, 32, 16, fill=GREY, stroke="none", sw=0)])
    f.add(dash_rect(598, 143, 100, 32, BLUE, 3.5, 9, 6, r=16) + q_badge(700, 134, 15))
    f.add(card_icon("person", 930, 158, 0.95) + [rect(1010, 128, 120, 60, 30, fill=PALE, stroke=BLUE, sw=5)] + card_icon("send", 1070, 158, 0.4)
          + arrow([(972, 158), (1002, 158)], NAVY, 4, 12))
    return f.fin(0, 278 + 5 + LH_T + 2 * LH_D)


FIGS = [n05, n06, n07, n08, n09, n11, n12, n16, n17, n18, n19, n21, n22, n23, n27, n28, n30, n31, n32]


def warn_fit(f):
    """라벨 글이 그 폭에 한 줄로 들지 않을 것 같으면 알린다(어림 — 빌더의 줄바꿈이 판정이다)."""
    for title, desc, x, y, w, strong in f.raw:
        for s, pt in [(title, 16)] * bool(title) + [(d, 13) for d in (desc.split(" / ") if desc else [])]:
            need = est_w(s.replace("**", ""), pt) * 0.93 + 22
            if need > w:
                print(f"  폭 좁음 {f.name}: 「{s}」 {need:.0f} > {w:.0f}")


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
        warn_fit(f)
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
