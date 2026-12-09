"""통합반 5회차 이론 덱의 그림(SVG)을 만든다. 글자는 넣지 않는다(라벨은 덱 MD의 요소로 얹는다, 덱 D-8).

사용:
  python 만들기_카드.py                    → 이 폴더에 지금 원고가 쓰는 「카드_NN_*.svg」를 쓴다(NN은 장 번호)
  python 만들기_카드.py --라벨             → 그림마다 덱 MD에 붙일 라벨 요소 줄(`라벨 | 설명 | x,y,폭`)을 찍는다
  python 만들기_카드.py --덱맞춤 <덱.md>   → 그 덱에서 이 그림을 쓰는 장의 `- 요소:` 목록을 이 파일의 라벨 줄로 바꿔 쓴다
                                           (라벨 글은 이 파일이 정본이다. 글을 고칠 때는 여기서 고친 뒤 덱맞춤을 돌린다)

그림체는 3 · 4회차 이론 덱과 같다: 흰 바탕, 선 끝은 둥글게, 덱 색만, 그라디언트 · 그림자 · <text> 없음,
큰 아이콘 원판과 굵은 이름을 한 덩어리로 담은 카드, 그림 아래 굵은 결론 한 줄. 강조(파란 칸 · 파란 테두리 · 파란 글)는 그 장의
풀 자리 용어와 판단을 가르는 값에만 건다. 그림은 모두 1200 × 510이고, 라벨 좌표는 x ÷ 12, y ÷ 5.1(%)로 덱 MD에 옮긴다.
4회차 생성기(day04/figures/만들기_카드.py)는 다른 세션이 고치는 파일이라 import하지 않고 기본 조각(선 · 아이콘 · 카드 · 라벨 계산 · 덱맞춤)을 옮겨 왔다.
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


# ───────────────────────── 1단원(5~20장) ─────────────────────────

def n05():
    """5장: 아홉 기능 계층 — Layer 5 · 7 · 8 · 9만 이름, 7 · 8은 파란 테두리, 나머지는 흐리게. 맨 아래 회차의 물음."""
    f = Fig("카드_05_지식위의에이전트.svg")
    top, pitch, hgt = 0, 44, 38
    kinds = {9: "owner", 8: "ai", 7: "graph", 5: "tsdb"}
    names = {9: "Layer 9 · 프로세스 · 승인 · 앱", 8: "Layer 8 · AI 에이전트", 7: "Layer 7 · 온톨로지 · 원인분석", 5: "Layer 5 · 시계열 저장소"}
    side = {8: "그 지식을 읽고 일한다", 7: "지금까지 지은 지식"}
    for i, n in enumerate(range(9, 0, -1)):
        y = top + i * pitch
        cy = y + hgt / 2
        if n in (7, 8):
            f.add([rect(10, y, 1180, hgt, 10, fill=PALE, stroke=BLUE, sw=4)])
        elif n in names:
            f.add([rect(10, y, 1180, hgt, 10, fill=WHITE, stroke=NAVY, sw=2.5)])
        else:
            f.add([rect(10, y, 1180, hgt, 10, fill=LIGHT, stroke="none", sw=0)])
        if n in names:
            f.add(card_icon(kinds[n], 50, cy, 0.3))
            real = title_w(names[n])
            w = real * 1.2 + 40               # 빌더의 줄 수 어림(실제 폭보다 넓게 잡는다)에도 한 줄로 들어가는 폭
            f.lab(names[n], "", 116 + real / 2, cy - LH_T / 2 - 4, w, strong=n in (7, 8))   # 가운데 맞춤이라 실제 폭의 반만큼 옮겨 네 줄의 글이 x = 116에서 시작한다
        else:
            f.add([circle(50, cy, 7, fill=GREY, stroke="none", sw=0)])
        if n in side:
            f.lab("", side[n], 1000, cy - LH_D / 2 - 3, 330)
    bot = top + 8 * pitch + hgt
    return f.fin(top, foot(f, "쌓아 둔 지식 그래프를 AI가 스스로 읽으며 일하게 하려면 어떻게 하나", bot + 26))


def n06():
    """6장: 왼쪽 경보 → 가운데 담당자와 사람이 정하는 것 셋 → 오른쪽 두 저장소."""
    f = Fig("카드_06_물어야답한다.svg")
    PX, PY = 560, 130
    hcard(f, 150, PY, 260, 100, "bell", "밤에 뜬 경보", "쿨러 성능 저하")
    hcard(f, PX, PY, 300, 100, "owner", "담당자", "")
    tcard(f, PX, 315, 300, 170, "사람이 정하는 것", "무엇을 물을지 / 답을 보고 다음에 무엇을 물을지 / 지금 값을 어디서 읽어 견줄지")
    f.add([line(PX, PY + 50 + 4, PX, 230 - 4, stroke=NAVY, sw=3)])
    hcard(f, 1010, 60, 320, 110, "graph", "지식 그래프", "원인 후보 · 확인할 값 / 조치 방법")
    hcard(f, 1010, 210, 320, 100, "tsdb", "시계열 저장소", "지금 냉각 효율")
    f.add(arrow([(280 + 8, PY), (PX - 150 - 8, PY)]))
    f.add(arrow([(PX + 150 + 8, PY - 20), (790, PY - 20), (790, 60), (850 - 8, 60)]))
    f.add(arrow([(PX + 150 + 8, PY + 20), (790, PY + 20), (790, 210), (850 - 8, 210)]))
    return f.fin(10, foot(f, "경보가 날 때마다, 밤에도, 여럿이 겹쳐도 사람이 묻고 견준다", 315 + 85 + 30))


def n07():
    """7장: 왼쪽 AI 채팅(물음 → 그럴듯한 답), 그 아래 LLM과 두 글(학습한 글 · 프롬프트). 오른쪽 닿지 않는 두 저장소."""
    f = Fig("카드_07_머리만있는LLM.svg")
    f.add([rect(30, 0, 640, 236, 20, fill=WHITE, stroke=NAVY, sw=3)])
    f.add([rect(232, 16, 420, 80, 18, fill=PALE, stroke=NAVY, sw=2.5)])
    f.lab("", "유압 설비 오일 쿨러에 성능 저하 경보가 / 떴는데, 원인이 뭐고 뭘 하면 돼?", 442, 31, 400)
    f.add([circle(86, 170, 32, fill=PALE, stroke="none", sw=0)] + card_icon("ai", 86, 170, 0.42))
    f.add([rect(132, 122, 520, 96, 18, fill=WHITE, stroke=NAVY, sw=2.5)])
    f.lab("", "보통은 핀 오염 · 팬 고장 · 냉각수 부족을 / 의심해 볼 수 있습니다. 하나씩 점검해 보세요", 392, 139, 500)
    LY = 320
    tcard(f, 135, LY, 220, 84, "학습한 글", "미리 학습한 많은 글")
    tcard(f, 565, LY, 230, 84, "**프롬프트**(Prompt)", "지금 건넨 글", hot=True)
    f.add([circle(350, LY, 44, fill=PALE, stroke=BLUE, sw=5)] + card_icon("ai", 350, LY, 0.6))
    f.add(arrow([(245 + 8, LY), (306 - 8, LY)], sw=4, size=13))
    f.add(arrow([(455 - 8, LY), (394 + 8, LY)], sw=4, size=13))
    f.lab("**LLM**(Large Language Model)", "대규모 언어 모델", 350, LY + 54, 360)
    for cy, kind, nm, ds in ((50, "graph", "지식 그래프", "이 공장에만 있는 지식"), (200, "tsdb", "시계열 저장소", "지금 냉각 효율")):
        x0, w, h = 860, 320, 100
        f.add(dash_rect(x0, cy - h / 2, w, h, NAVY, 3, 12, 9, r=20))
        r = h / 2 - 14
        f.add([circle(x0 + 14 + r, cy, r, fill=LIGHT, stroke="none", sw=0)] + card_icon(kind, x0 + 14 + r, cy, r / 62))
        tx0 = x0 + 14 + 2 * r + 8
        f.lab(nm, ds, (tx0 + x0 + w) / 2, cy - (LH_T + LH_D) / 2 - 6, x0 + w - tx0 - 6)
    f.add(dash_line(670 + 8, 125, 860 - 8, 125, NAVY, 4))
    f.add(cross_badge(765, 125, 22))
    f.lab("", "이 공장에 닿는 / 도구가 없다", 765, 158, 180)
    return f.fin(0, foot(f, "머리만 있고, 이 공장의 그래프와 값을 스스로 골라 가져올 팔다리가 없다", LY + 54 + LH_T + LH_D + 26))


def agent_map(f: Fig, named: bool):
    """8장(이름 없이)과 20장(정식 이름으로)의 큰 그림. 머리와 가운데 칸 사이에 되풀이 고리, 가운데 칸에서 도구 묶음으로 화살표 하나.
    돌려주는 값: 큰 칸 아래 y."""
    BX0, BX1, BY0, BY1 = 240, 905, 0, 426
    f.add([rect(BX0, BY0, BX1 - BX0, BY1 - BY0, 26, fill=WHITE, stroke=NAVY, sw=3.5)])
    f.lab("AI 에이전트", "", 350, 14, 200)
    HX, HY, MY = 440, 110, 320
    hcard(f, HX, HY, 290, 100, "ai", "**LLM**" if named else "머리", "머리" if named else "무엇을 읽을지 고른다", hot=named)
    if named:
        tcard(f, HX, MY, 290, 92, "실행하는 부분", "루프를 돌리고 / 도구를 실행한다")
    else:   # 이름 없는 칸: 설명 두 줄만 칸 세로 가운데에
        f.add(box(HX - 145, MY - 46, 290, 92, False, r=20))
        f.lab("", "머리가 적은 요청을 받아 / 팔다리를 움직인다", HX, MY - LH_D - 6, 274)
    # 되풀이 고리: 머리 아래와 가운데 칸 위 사이 왼쪽에 둥근 고리(왼쪽은 내려가고 오른쪽은 올라간다), 이름은 고리 오른쪽
    LC, R = HX - 70, 26
    y0, y1 = HY + 50 + 12, MY - 46 - 12
    col = BLUE if named else NAVY
    f.add([path(f"M {LC - R},{y0 + R} L {LC - R},{y1 - R} A {R} {R} 0 0 0 {LC + R},{y1 - R} L {LC + R},{y0 + R} A {R} {R} 0 0 0 {LC - R},{y0 + R}",
                stroke=col, sw=4.5),
           head(LC - R, y1 - R + 2, math.pi / 2, col, 14), head(LC + R, y0 + R - 2, -math.pi / 2, col, 14)])
    lt, ld = ("**에이전트 루프**", "멈출 때는 **종료 조건**") if named else ("되풀이", "해 보고, 결과를 보고, / 다음을 정한다")
    f.lab(lt, ld, HX + 90, (y0 + y1) / 2 - (LH_T + nlines(ld) * LH_D) / 2 - 6, 250)
    tcard(f, 755, 80, 220, 96, "**지시**" if named else "일러 주는 말", "늘 함께 일러 주는 말" if named else "일을 맡길 때 늘 함께", hot=named)
    f.add(arrow([(755 - 110 - 6, HY - 8), (HX + 145 + 6, HY - 8)], sw=4, size=13))
    # 도구 묶음: 연한 바탕 하나에 도구 셋, 가운데 칸에서 묶음으로 화살표 하나
    GX0, GX1, GY0, GY1 = 664, 886, 164, 412
    f.add([rect(GX0, GY0, GX1 - GX0, GY1 - GY0, 18, fill=LIGHT, stroke="none", sw=0)])
    f.lab("도구" if named else "팔다리", "**도구 호출**로 부른다" if named else "", (GX0 + GX1) / 2, GY0 + 8, GX1 - GX0 - 16)
    chips = ["그래프 조회", "냉각 효율 읽기", "기준과 견주기"]
    ys = [266, 322, 378]
    for nm, y in zip(chips, ys):
        f.add(box(GX0 + 10, y - 25, GX1 - GX0 - 20, 50, False, r=14))
        f.lab(nm, "", (GX0 + GX1) / 2, y - LH_T / 2 - 5, GX1 - GX0 - 26)
    f.add(arrow([(HX + 145 + 6, MY), (GX0 - 8, MY)], sw=4, size=13))
    SX, SW_ = 1060, 256
    hcard(f, SX, 200, SW_, 96, "graph", "지식 그래프", "")
    hcard(f, SX, 340, SW_, 96, "tsdb", "시계열 저장소", "지금 값")
    f.add(arrow([(GX1 + 6, ys[0]), (910, ys[0]), (910, 200), (SX - SW_ / 2 - 8, 200)], sw=4, size=13))
    f.add(arrow([(GX1 + 6, ys[1]), (910, ys[1]), (910, 340), (SX - SW_ / 2 - 8, 340)], sw=4, size=13))
    hcard(f, 116, HY, 220, 96, "bell", "경보", "한 건")
    f.add(arrow([(226 + 6, HY), (HX - 145 - 8, HY)], sw=4, size=13))
    if named:
        hcard(f, 116, MY, 220, 104, "log", "판단 기록", "**실행 기록**")
    else:
        hcard(f, 116, MY, 220, 104, "report", "추천안", "사람이 / 보고 승인")
    f.add(arrow([(HX - 145 - 8, MY), (226 + 6, MY)], sw=4, size=13))
    return BY1


def n08():
    f = Fig("카드_08_팔다리를단AI.svg")
    bot = agent_map(f, named=False)
    return f.fin(0, foot(f, "머리가 무엇을 읽을지 고르고, 팔다리가 이 공장의 그래프와 값에 닿는다", bot + 22))


def n09():
    """9장: 모델 ⇄ 실행하는 부분 ⇄ 도구. 위 화살표는 요청, 아래 화살표는 결과."""
    f = Fig("카드_09_도구호출.svg")
    f.lab("**도구 호출**(Tool Use · Function Calling)", "", 600, 0, 760)
    top, H, W = 110, 220, 210
    xs = (120, 600, 1080)
    vnode(f, xs[0], top, W, H, "ai", "", "모델")
    vnode(f, xs[1], top, W, H, "gear", "", "실행하는 부분")
    vnode(f, xs[2], top, W, H, "tsdb", "도구", "냉각 효율 읽기")
    ya, yb = top + 55, top + H - 55
    f.add(arrow([(xs[0] + W / 2 + 8, ya), (xs[1] - W / 2 - 8, ya)]))
    f.add(arrow([(xs[1] + W / 2 + 8, ya), (xs[2] - W / 2 - 8, ya)]))
    f.add(arrow([(xs[2] - W / 2 - 8, yb), (xs[1] + W / 2 + 8, yb)]))
    f.add(arrow([(xs[1] - W / 2 - 8, yb), (xs[0] + W / 2 + 8, yb)]))
    gx0, gx1 = (xs[0] + xs[1]) / 2, (xs[1] + xs[2]) / 2
    f.lab("① 요청을 적는다", "냉각 효율 읽기 / 설비 · 최근 30초", gx0, ya - 14 - LH_T - 2 * LH_D - 6, 250)
    f.lab("② 도구를 돌린다", "", gx1, ya - 14 - LH_T - 6, 250)
    f.lab("③ 결과를 돌려준다", "값 · 잰 시각", gx1, yb + 16, 250)
    f.lab("④ 결과를 읽고", "말을 이어 간다", gx0, yb + 16, 250)
    return f.fin(0, foot(f, "모델은 요청을 적을 뿐, 스스로 아무것도 실행하지 않는다", top + H + 30))


def n11():
    """11장: 위쪽 고장 온톨로지 스키마의 클래스(일반 개념어)와 모델이 따라간 길(파란 선), 왼쪽 아래 쿼리 두 줄(짐작한 이름 ✕ · 스키마의 이름 ✓)."""
    f = Fig("카드_11_온톨로지의이름으로.svg")
    Y1, Y2, W, H = 100, 260, 200, 76
    nodes = {"센서": (120, Y1), "증상": (430, Y1), "고장 유형": (740, Y1), "조치 방법": (1070, Y1), "원인": (740, Y2)}
    for nm, (x, y) in nodes.items():
        f.add(box(x - W / 2, y - H / 2, W, H, False, r=18))
        f.lab(nm, "", x, y - LH_T / 2 - 5, W - 16)

    def edge(a, b, name):
        (xa, ya), (xb, yb) = nodes[a], nodes[b]
        if ya == yb:
            sx = 1 if xb > xa else -1
            f.add(arrow([(xa + sx * (W / 2 + 8), ya), (xb - sx * (W / 2 + 8), yb)], BLUE, 5, 16))
            f.lab(name, "", (xa + xb) / 2, ya - H / 2 - 14 - LH_T, 150)
        else:
            f.add(arrow([(xa, ya - H / 2 - 8), (xb, yb + H / 2 + 8)], BLUE, 5, 16))
            f.lab(name, "", xa - 80, (ya + yb) / 2 - LH_T / 2 - 4, 130)
    edge("증상", "센서", "관측된다")
    edge("증상", "고장 유형", "가리킨다")
    edge("고장 유형", "조치 방법", "완화된다")
    edge("원인", "고장 유형", "일으킨다")
    ex, ey = 1050, Y2
    f.add([rect(ex - 130, ey - 40, 260, 80, 14, fill=PALE, stroke="none", sw=0), line(740 + W / 2 + 6, ey, ex - 130 - 6, ey, stroke=NAVY, sw=3)])
    f.lab("증거", "확인할 값과 기준", ex, ey - (LH_T + LH_D) / 2 - 6, 240)
    qy1, qy2 = 220, 310
    f.add(cross_badge(44, qy1 + 16, 18))
    f.lab("`(:쿨러고장)`", "", 200, qy1, 280)
    f.lab("", "짐작한 이름 · 그래프에 없다", 200, qy1 + 34, 300)
    f.add(check_badge(44, qy2 + 16, 18))
    f.lab("`(:증상)-[:가리킨다]->(:고장유형)`", "", 330, qy2, 540)
    f.lab("", "스키마에 정해 둔 이름으로 적은 쿼리", 330, qy2 + 34, 540)
    return f.fin(Y1 - H / 2 - 14 - LH_T - 6, foot(f, "넣을 때도 읽을 때도, 사람도 AI도 같은 이름을 쓴다", qy2 + 34 + LH_D + 30))


def n12():
    """12장: 시작 칸 → 세 갈래(✓ 흔적이 있다 · ✕ 흔적이 없다 · ? 확인하지 못했다). 첫 갈래 곁에 그래프에 없는 글 하나(점검 메모)."""
    f = Fig("카드_12_갈래.svg")
    SX, SY = 130, 215
    tcard(f, SX, SY, 220, 110, "후보마다", "확인할 값을 읽는다")
    ys, CX, CW, CH = (70, 215, 360), 565, 380, 96
    marks = [check_badge, cross_badge, q_badge]
    texts = [("흔적이 있다", "남긴다"), ("흔적이 없다", "내려놓는다"), ("확인하지 못했다", "무엇부터 확인하라고 넘길지 / 그래프를 더 읽어 정한다")]
    for y, mk, (nm, ds) in zip(ys, marks, texts):
        h = CH + (LH_D if " / " in ds else 0)
        f.add(box(CX - CW / 2, y - h / 2, CW, h, False, r=18) + mk(CX - CW / 2 + 38, y, 20))
        f.lab(nm, ds, CX + 26, y - (LH_T + nlines(ds) * LH_D) / 2 - 6, CW - 96)
        f.add(arrow([(SX + 110 + 6, SY), (310, SY), (310, y), (CX - CW / 2 - 8, y)], sw=4, size=13))
    f.add(doc_box(800, 32, 1180, 108))
    f.lab("밤 근무자의 점검 메모", "「팬에서 평소와 다른 소리」", 988, 42, 340)
    f.add(arrow([(CX + CW / 2 + 8, 70), (800 - 8, 70)], sw=4, size=13))
    f.lab("", "메모를 읽고 나서야 / 팬 쪽을 먼저 볼지 정해진다", 990, 126, 380)
    bot = ys[-1] + (CH + LH_D) / 2
    return f.fin(14, foot(f, "견준 결과는 셋: 흔적이 있다 · 흔적이 없다 · 판단에 쓸 값이 없어 확인하지 못했다", bot + 26))


def n13():
    """13장: 위 다섯 걸음 띠, 조회한다 · 진단한다 아래 괄호, 그 아래 루프(받은 일 → 도구를 부른다 → 결과를 본다 → 다음 할 일을 정한다 → 다시)."""
    f = Fig("카드_13_에이전트루프.svg")
    steps = ["받는다", "조회한다", "진단한다", "추천한다", "남긴다"]
    xs = [140, 370, 600, 830, 1060]
    for nm, x in zip(steps, xs):
        f.add([rect(x - 95, 0, 190, 50, 12, fill=LIGHT, stroke="none", sw=0)])
        f.lab(nm, "", x, 25 - LH_T / 2 - 5, 180)
    for a, b in zip(xs, xs[1:]):
        f.add(arrow([(a + 95 + 6, 25), (b - 95 - 6, 25)], GREY, 3.5, 11))
    f.add([path(f"M {xs[1] - 95},{60} L {xs[1] - 95},{72} L {xs[2] + 95},{72} L {xs[2] + 95},{60}", stroke=NAVY, sw=3)])
    f.lab("", "이 걸음들 안에서 루프가 여러 번 돈다", (xs[1] + xs[2]) / 2, 84, 440)
    A, B, C, D = (130, 205), (440, 205), (900, 205), (670, 385)
    tcard(f, *A, 220, 92, "받은 일을 읽는다", "무엇부터 할지 잡는다")
    tcard(f, *B, 270, 112, "도구를 부른다", "모델이 적고 / 실행하는 부분이 돌린다")
    tcard(f, *C, 250, 92, "결과를 본다", "모델이 읽는다")
    tcard(f, *D, 310, 92, "다음 할 일을 정한다", "모델이 정한다 · 마칠 때까지 다시")
    f.add(arrow([(A[0] + 110 + 6, A[1]), (B[0] - 135 - 6, B[1])], sw=4.5, size=14))
    f.add(arrow([(B[0] + 135 + 6, B[1]), (C[0] - 125 - 6, C[1])], BLUE, 5, 16))
    f.add(arrow([(C[0] - 30, C[1] + 46 + 6), (D[0] + 120, D[1] - 46 - 6)], BLUE, 5, 16))
    f.add(arrow([(D[0] - 120, D[1] - 46 - 6), (B[0] + 30, B[1] + 56 + 6)], BLUE, 5, 16))
    f.lab("**에이전트 루프**(Agent Loop)", "", 670, 268, 300)
    return f.fin(0, D[1] + 46)


def n14():
    """14장: 도구가 돌려준 말 → 위 갈래(같은 도구를 다시 부르며 돈다) · 아래 갈래(지어낸 말 → 원인을 좁힌다 → 추천안)."""
    f = Fig("카드_14_끝이없으면.svg")
    SX, SY = 175, 200
    tcard(f, SX, SY, 330, 110, "「이 구간에 잰 값이 없다」", "팬 진동 도구가 돌려준 말")
    f.add(box(440, 34, 440, 80, False, r=18))
    f.lab("같은 도구를 다시 부르며 계속 돈다", "", 660, 74 - LH_T / 2 - 5, 410)
    f.add([path("M 880,96 C 980,96 980,40 900,40", stroke=NAVY, sw=4), head(900, 40, math.pi, NAVY, 13)])
    f.add(arrow([(SX, SY - 55 - 6), (SX, 74), (440 - 8, 74)], sw=4, size=13))
    LY = 340
    f.add(dash_rect(380, LY - 50, 270, 100, BLUE, 4.5, 12, 9, r=18))
    f.lab("「팬은 정상으로 보인다」", "빈자리를 짐작으로 채운다", 515, LY - (LH_T + LH_D) / 2 - 6, 260)
    tcard(f, 810, LY, 230, 100, "원인을 좁힌다", "지어낸 말을 딛고")
    tcard(f, 1075, LY, 210, 100, "추천안까지", "끝까지 간다")
    f.add(arrow([(SX, SY + 55 + 6), (SX, LY), (380 - 8, LY)], sw=4, size=13))
    f.add(arrow([(650 + 8, LY), (695 - 8, LY)], BLUE, 5, 15))
    f.add(arrow([(925 + 8, LY), (970 - 8, LY)], BLUE, 5, 15))
    return f.fin(34, foot(f, "루프 안에서는 지어낸 값 하나가 다음 판단의 입력이 되어 끝까지 번질 수 있다", LY + 50 + 28))


def n15():
    """15장: 왼쪽 루프 고리, 고리에서 나가는 문 셋(결과를 다 채움 · 더 나아갈 수 없음 · 한도)."""
    f = Fig("카드_15_종료조건.svg")
    cx, cy, r = 200, 245, 120
    a0, a1 = -1.1, -2.0
    f.add([path(f"M {cx + r * math.cos(a0):.1f},{cy + r * math.sin(a0):.1f} A {r} {r} 0 1 1 {cx + r * math.cos(a1):.1f},{cy + r * math.sin(a1):.1f}",
                stroke=NAVY, sw=5)])
    f.add([head(cx + r * math.cos(a1), cy + r * math.sin(a1), a1 + math.pi / 2 + 0.3, NAVY, 16)])
    f.lab("에이전트 루프", "", cx, cy - LH_T / 2 - 5, 200)
    f.lab("**종료 조건**(Exit Condition)", "", 830, 0, 620)
    exits = [(110, "report", "정해 둔 결과를 다 채웠을 때", "후보마다 셋 가운데 하나가 나오고 추천안을 썼다"),
             (245, "warn", "더 나아갈 수 없을 때", "꼭 필요한 도구가 끝내 실패하면 확인하지 못한 것을 적고 멈춘다"),
             (380, "clock", "한도에 닿았을 때", "부른 횟수나 시간이 정해 둔 한도에 닿았다")]
    for y, k, nm, ds in exits:
        hcard(f, 830, y, 700, 108, k, nm, ds)
        ang = math.atan2(y - cy, 480 - cx)
        sx, sy = cx + (r + 12) * math.cos(ang), cy + (r + 12) * math.sin(ang)
        f.add(arrow([(sx, sy), (480 - 8, y)], BLUE, 5, 16))
    return f.fin(0, 380 + 54)


def n16():
    """16장: 왼쪽 되짚기 칸 둘(지식 그래프 · DMN 엔진), 가운데 정해진 코드의 일 셋, 오른쪽 에이전트의 일 셋. 가르는 점선은 옮길 수 있다."""
    f = Fig("카드_16_가름.svg")
    R1, R2, R3, RH = 120, 210, 300, 66
    tcard(f, 130, R1, 230, 84, "지식 그래프", "증거: 확인할 값과 기준")
    tcard(f, 130, R3, 230, 100, "DMN 엔진", "같은 입력이면 / 늘 같은 답")
    CX0, CX1, AX0, AX1 = 280, 700, 740, 1185
    f.lab("정해진 코드", "같은 답 · 갈래를 미리 다 적을 수 있다", (CX0 + CX1) / 2, 0, CX1 - CX0)
    f.lab("에이전트", "글을 읽고 그때그때 정한다", (AX0 + AX1) / 2, 0, AX1 - AX0)
    code = ["값을 모아 기준과 견주기", "값이 없으면 「확인하지 못했다」", "결정표로 지금 해도 되나 판정"]
    agent = ["점검 메모 같은 글 읽기", "다음에 볼 후보 고르기", "담당자에게 넘길 글 쓰기"]
    for y, c, a in zip((R1, R2, R3), code, agent):
        f.add(box(CX0, y - RH / 2, CX1 - CX0, RH, False, r=14) + box(AX0, y - RH / 2, AX1 - AX0, RH, False, r=14))
        f.lab(c, "", (CX0 + CX1) / 2, y - LH_T / 2 - 5, CX1 - CX0 - 20)
        f.lab(a, "", (AX0 + AX1) / 2, y - LH_T / 2 - 5, AX1 - AX0 - 20)
    f.add(dash_line(720, 70, 720, R3 + RH / 2 + 10, BLUE, 4.5))
    yb = R3 + RH / 2 + 34
    f.add(arrow([(706, yb), (656, yb)], BLUE, 4, 12) + arrow([(734, yb), (784, yb)], BLUE, 4, 12))
    f.lab("", "어디까지 코드로 옮길지는 만드는 사람이 정한다", 720, yb + 18, 460)
    f.add(arrow([(245 + 8, R1), (CX0 - 8, R1)], sw=4, size=13))
    f.add(arrow([(245 + 8, R3), (CX0 - 8, R3)], sw=4, size=13))
    return f.fin(0, foot(f, "에이전트는 정해진 코드를 도구로 불러 그 결과를 받아 쓴다", yb + 18 + LH_D + 26))


def n17():
    """17장: 왼쪽 판단 기록(근거는 모델이 쓴 설명), 오른쪽 실행 기록의 줄 넷. 근거 줄에서 실행 기록으로 화살표. 아래 리니지와의 가름."""
    f = Fig("카드_17_실행기록.svg")
    f.add([rect(20, 0, 420, 340, 22, fill=WHITE, stroke=NAVY, sw=3)])
    f.lab("판단 기록", "", 230, 14, 380)
    rows = [("진단", "원인 후보 하나"), ("추천", "조치 하나"), ("근거", "「냉각 효율이 낮은 것을 보고 …」")]
    for i, (nm, ds) in enumerate(rows):
        y = 64 + i * 80
        hot = nm == "근거"
        f.add([rect(44, y, 372, 66, 12, fill=PALE if hot else LIGHT, stroke=BLUE if hot else "none", sw=3 if hot else 0)])
        f.lab(nm, ds, 230, y + 33 - (LH_T + LH_D) / 2 - 6, 350)
    f.lab("", "어느 도구에서 · 언제 받았나", 230, 298, 380)
    X0, X1 = 540, 1180
    f.add([rect(X0, 0, X1 - X0, 340, 22, fill=WHITE, stroke=BLUE, sw=5)])
    f.lab("**실행 기록**(Trace)", "", (X0 + X1) / 2, 14, 600)
    trace = ["그래프 조회 · 쿼리 → 원인 후보 셋 · 02:14:05", "냉각 효율 읽기 · 설비 · 최근 30초 → 값 · 잰 시각 · 02:14:07",
             "기준과 견주기 · 잰 값 · 기준 → 흔적이 있다 · 02:14:08", "멈춤 · 정해 둔 결과를 다 채웠다 · 02:14:12"]
    for i, s in enumerate(trace):
        y = 64 + i * 66
        f.add([rect(X0 + 22, y, X1 - X0 - 44, 52, 10, fill=LIGHT, stroke="none", sw=0)])
        f.lab("", s, (X0 + X1) / 2, y + 26 - LH_D / 2 - 4, X1 - X0 - 70)
    f.add(arrow([(416 + 8, 64 + 2 * 80 + 33), (X0 - 8, 64 + 2 * 80 + 33)], BLUE, 5, 16))
    f.lab("", "데이터 리니지: 값 하나가 층을 지나 판단 결과가 되기까지의 흐름 / 실행 기록: 에이전트가 한 번 일하는 동안 밟은 걸음",
          600, 362, 1120)
    return f.fin(0, 362 + 2 * LH_D + 8)


def n19():
    """19장: 왼쪽 지시(세 몫), 가운데 입력(경보 한 건), 둘을 묶는 괄호 = 프롬프트 → 모델. 지시 아래 규칙 파일 칸."""
    f = Fig("카드_19_지시.svg")
    X0, X1 = 20, 480
    f.add([rect(X0, 0, X1 - X0, 340, 22, fill=WHITE, stroke=BLUE, sw=5)])
    f.lab("**지시**(Instructions)", "늘 같은 몫", (X0 + X1) / 2, 12, 420)
    parts = [("무엇을 하려는지", "원인 후보를 좁혀 아침 담당에게 넘긴다"), ("어떻게 할지", "확인하는 차례 · 하지 말 것"), ("무엇을 내면 끝인지", "정해 둔 결과")]
    for i, (nm, ds) in enumerate(parts):
        y = 84 + i * 84
        f.add([rect(X0 + 22, y, X1 - X0 - 44, 70, 12, fill=LIGHT, stroke="none", sw=0)])
        f.lab(nm, ds, (X0 + X1) / 2, y + 35 - (LH_T + LH_D) / 2 - 6, X1 - X0 - 64)
    f.add([rect(X0 + 30, 362, X1 - X0 - 60, 52, 12, fill=GREY, stroke="none", sw=0)])
    f.lab("", "규칙 파일: 늘 지킬 규칙만 파일로 둔 예", (X0 + X1) / 2, 388 - LH_D / 2 - 4, X1 - X0 - 80)
    hcard(f, 690, 170, 280, 112, "bell", "입력", "경보 한 건 / 그때그때 바뀐다")
    f.add([line(500, 170, 530, 170, stroke=NAVY, sw=5), line(515, 155, 515, 185, stroke=NAVY, sw=5)])
    f.add([path("M 846,8 L 868,8 L 868,332 L 846,332", stroke=NAVY, sw=4)])
    f.lab("프롬프트", "지시 + 입력", 935, 96, 150)
    f.add(arrow([(868 + 4, 170), (990 - 8, 170)], sw=5, size=16))
    hcard(f, 1085, 170, 190, 104, "ai", "모델", "")
    return f.fin(0, foot(f, "지시에 차례를 적어도, 다음 걸음은 모델이 읽고 고른다", 414 + 24))


def n20():
    f = Fig("카드_20_지나온길.svg")
    bot = agent_map(f, named=True)
    return f.fin(0, foot(f, "같은 머리라도, 붙인 도구가 곧 해낼 수 있는 일의 범위다", bot + 22))


FIGS_U1 = [n05, n06, n07, n08, n09, n11, n12, n13, n14, n15, n16, n17, n19, n20]

# ───────────────────────── 2단원(26~34장) ─────────────────────────

def num_strip(x, y, w=80, h=22):
    """숫자 목록(임베딩) 한 줄: 회색 띠 안에 높이가 다른 짧은 막대."""
    o = [rect(x, y, w, h, 6, fill=GREY, stroke="none", sw=0)]
    hs = [0.55, 0.85, 0.35, 0.7, 0.5, 0.9, 0.4]
    step = (w - 12) / len(hs)
    for i, k in enumerate(hs):
        bx = x + 6 + i * step + step / 2
        o.append(line(bx, y + h - 4, bx, y + h - 4 - (h - 8) * k, stroke=NAVY, sw=3))
    return o


def n26():
    """26장: 왼쪽 「원인 후보까지 좁혔다」, 오른쪽 물음 일곱 줄 → 답이 있는 곳. 마지막 줄은 아직 비어 있다(물음표)."""
    f = Fig("카드_26_물음마다읽을곳.svg")
    rows = [("원인 후보마다 무엇을 확인하나", "graph", "지식 그래프"),
            ("냉각 효율은 지금 얼마인가", "tsdb", "시계열 저장소"),
            ("조치는 어떤 차례로 하나", "sop", "지식 그래프의 조치 방법"),
            ("지금 해도 되나", "table", "DMN 엔진의 판정"),
            ("납기까지 얼마나 남았나", "server", "제조 실행 시스템(MES)"),
            ("어느 조치로 하나", "owner", "사람이 승인한다"),
            ("새 매뉴얼이 아직 그래프에 없다면", None, "")]
    P, H = 62, 52
    QX0, QX1, SX0, SX1 = 300, 700, 770, 1180
    for i, (q, k, s) in enumerate(rows):
        y = i * P
        cy = y + H / 2
        last = k is None
        if last:
            f.add(dash_rect(QX0, y, QX1 - QX0, H, BLUE, 4, 12, 9, r=12) + dash_rect(SX0, y, SX1 - SX0, H, BLUE, 4, 12, 9, r=12)
                  + q_badge(SX0 + 40, cy, 17))
        else:
            f.add([rect(QX0, y, QX1 - QX0, H, 12, fill=LIGHT, stroke="none", sw=0)] + box(SX0, y, SX1 - SX0, H, False, r=12)
                  + card_icon(k, SX0 + 40, cy, 0.3))
            f.lab(s, "", (SX0 + 72 + SX1) / 2, cy - LH_T / 2 - 4, SX1 - SX0 - 96)
        f.lab(q, "", (QX0 + QX1) / 2, cy - LH_T / 2 - 4, QX1 - QX0 - 28)
        f.add(arrow([(QX1 + 8, cy), (SX0 - 8, cy)], BLUE if last else NAVY, 4, 12))
    yb = 6 * P + H
    mid = yb / 2
    tcard(f, 125, mid, 240, 130, "원인 후보까지 좁혔다", "그래서 무엇을 하나")
    f.add([path(f"M 288,{H / 2} L 272,{H / 2} L 272,{yb - H / 2} L 288,{yb - H / 2}", stroke=NAVY, sw=3)])
    f.add(arrow([(245 + 4, mid), (272 - 4, mid)], sw=4, size=11))
    return f.fin(0, foot(f, "어디서 읽을지 알아도, 읽어 온 것을 잘못 쓰면 판단이 틀린다", yb + 26))


def n27():
    """27장: 위 시간 줄(잰 때 — 값 모으기가 끊김 — 받은 때), 아래 돌려준 값(값 · 출처 시각 · 품질) → 정해진 코드가 거른다 → 확인하지 못했다."""
    f = Fig("카드_27_언제잰값.svg")
    TY, XA, XB = 70, 210, 990
    f.add([line(90, TY, XA, TY, stroke=NAVY, sw=4)])
    f.add(dash_line(XA, TY, XB, TY, NAVY, 4, 12, 10))
    f.add(arrow([(XB, TY), (1120, TY)], NAVY, 4, 13))
    f.add([circle(XA, TY, 13, fill=WHITE, stroke=NAVY, sw=4), circle(XB, TY, 13, fill=PALE, stroke=BLUE, sw=4)])
    f.lab("", "그사이 저장소로 오는 길이 끊겼다", (XA + XB) / 2, TY - 44, 420)
    f.lab("02:04:07 잰 때", "출처 시각", XA, TY + 24, 280)
    f.lab("02:14:07 받은 때", "실행 기록에 남는 시각", XB, TY + 24, 320)
    VX0, VX1, VY0 = 20, 440, 200
    f.add([rect(VX0, VY0, VX1 - VX0, 196, 22, fill=WHITE, stroke=NAVY, sw=3)])
    f.lab("도구가 돌려준 값", "", (VX0 + VX1) / 2, VY0 + 12, VX1 - VX0 - 30)
    rows = ["**값**   냉각 효율", "**출처 시각**   02:04:07 · 10분 전", "**품질**   좋음 · 끊기기 전 마지막 값"]
    for i, s in enumerate(rows):
        y = VY0 + 58 + i * 46
        f.add([rect(VX0 + 20, y, VX1 - VX0 - 40, 38, 10, fill=LIGHT, stroke="none", sw=0)])
        f.lab("", s, (VX0 + VX1) / 2, y + 19 - LH_D / 2 - 4, VX1 - VX0 - 60)
    cy = VY0 + 98
    tcard(f, 680, cy, 300, 150, "정해진 코드가 거른다", "미리 정해 둔 기준 / 얼마나 지난 값까지 / 어떤 품질까지")
    f.add(arrow([(VX1 + 8, cy), (530 - 8, cy)], sw=4.5, size=14))
    RX0, RX1 = 900, 1180
    f.add(box(RX0, cy - 56, RX1 - RX0, 112, True, r=18) + q_badge(RX0 + 40, cy, 20))
    f.lab("확인하지 못했다", "판단에 쓸 값이 없다", (RX0 + 76 + RX1) / 2, cy - (LH_T + LH_D) / 2 - 6, RX1 - RX0 - 96)
    f.add(arrow([(830 + 8, cy), (RX0 - 8, cy)], BLUE, 5, 15))
    return f.fin(TY - 44, foot(f, "실행 기록의 시각은 받은 때라, 값을 잰 때와 다를 수 있다", VY0 + 196 + 26))


def n28():
    """28장: 왼쪽 값 도구가 나눠 돌려준 칸 → 모델이 글로 옮겨 쓴다 → 추천안 글에서 기준이 잰 값처럼 섞였다."""
    f = Fig("카드_28_섞이면.svg")
    X0, X1 = 20, 450
    f.add([rect(X0, 0, X1 - X0, 300, 22, fill=WHITE, stroke=NAVY, sw=3)])
    f.lab("값 도구가 돌려준 결과", "", (X0 + X1) / 2, 12, X1 - X0 - 30)
    rows = [("기준", "냉각 효율이 70 % 아래면 핀 오염의 흔적"), ("잰 값", "46.2 % · 02:13:52에 잰 값"), ("결과", "흔적이 있다")]
    for i, (nm, ds) in enumerate(rows):
        y = 60 + i * 78
        hot = nm == "기준"
        f.add([rect(X0 + 20, y, X1 - X0 - 40, 64, 12, fill=PALE if hot else LIGHT, stroke=BLUE if hot else "none", sw=3 if hot else 0)])
        f.lab(nm, ds, (X0 + X1) / 2, y + 32 - (LH_T + LH_D) / 2 - 6, X1 - X0 - 60)
    MX, MY = 590, 205
    f.add([circle(MX, MY, 48, fill=PALE, stroke="none", sw=0)] + card_icon("ai", MX, MY, 0.62))
    f.lab("모델이 글로 옮겨 쓴다", "", MX, MY + 58, 240)
    f.add(arrow([(X1 + 8, MY), (MX - 48 - 8, MY)], sw=4.5, size=14))
    DX0, DX1, DY0, DY1 = 730, 1180, 60, 300
    f.add(doc_box(DX0, DY0, DX1, DY1))
    f.lab("추천안의 글", "「냉각 효율이 70 %로 낮아 / 핀 오염이 의심된다」", (DX0 + DX1) / 2, DY0 + 70, DX1 - DX0 - 60)
    f.add(cross_badge(DX1 - 40, DY1 - 40, 22))
    f.add(arrow([(MX + 48 + 8, MY), (DX0 - 8, MY)], sw=4.5, size=14))
    f.add(dash_arrow([(X1 - 20 + 8, 92), (DX0 - 8, 92)], BLUE, 4.5, 15))
    f.lab("", "기준을 잰 값처럼 옮겨 적었다", (X1 + DX0) / 2, 92 - 44, DX0 - X1 - 20)
    return f.fin(48, foot(f, "도구가 돌려준 결과와 어긋나게 쓰는 것도 환각이다", DY1 + 28))


def n29():
    """29장: 왼쪽 도구가 돌려준 칸 → (정해진 코드가 그대로 옮긴다) → 오른쪽 추천안의 근거 칸. 모델의 글은 설명 칸으로만."""
    f = Fig("카드_29_칸그대로.svg")
    rows = ["**기준**   냉각 효율이 70 % 아래면 핀 오염의 흔적", "**잰 값**   46.2 % · 02:13:52에 잰 값", "**견준 결과**   흔적이 있다"]
    X0, X1 = 4, 484
    f.add([rect(X0, 0, X1 - X0, 250, 22, fill=WHITE, stroke=NAVY, sw=3)])
    f.lab("도구가 돌려준 결과", "", (X0 + X1) / 2, 12, X1 - X0 - 30)
    for i, s in enumerate(rows):
        y = 60 + i * 60
        f.add([rect(X0 + 20, y, X1 - X0 - 40, 48, 10, fill=LIGHT, stroke="none", sw=0)])
        f.lab("", s, (X0 + X1) / 2, y + 24 - LH_D / 2 - 4, X1 - X0 - 56)
    RX0, RX1 = 676, 1196
    f.add([rect(RX0, 0, RX1 - RX0, 430, 22, fill=WHITE, stroke=NAVY, sw=3)])
    f.lab("추천안", "", (RX0 + RX1) / 2, 12, RX1 - RX0 - 30)
    f.add([rect(RX0 + 18, 52, RX1 - RX0 - 36, 214, 16, fill=PALE, stroke=BLUE, sw=4)])
    f.lab("근거", "", (RX0 + RX1) / 2, 60, RX1 - RX0 - 60, strong=True)
    for i, s in enumerate(rows):
        y = 100 + i * 54
        f.add([rect(RX0 + 36, y, RX1 - RX0 - 72, 44, 10, fill=WHITE, stroke="none", sw=0)])
        f.lab("", s, (RX0 + RX1) / 2, y + 22 - LH_D / 2 - 4, RX1 - RX0 - 90)
    f.add(box(RX0 + 18, 286, RX1 - RX0 - 36, 126, False, r=16))
    f.lab("설명", "「냉각 효율이 기준보다 낮아 / 핀 오염의 흔적이 있습니다」", (RX0 + RX1) / 2, 286 + 63 - (LH_T + 2 * LH_D) / 2 - 6, RX1 - RX0 - 70)
    f.add(arrow([(X1 + 8, 125), (RX0 + 18 - 8, 125)], BLUE, 5, 16))
    f.lab("그대로 옮긴다", "정해진 코드", (X1 + RX0) / 2, 125 - 66, RX0 - X1 - 24)
    MX, MY = 575, 349
    f.add([circle(MX, MY, 44, fill=PALE, stroke="none", sw=0)] + card_icon("ai", MX, MY, 0.58))
    f.lab("모델", "", MX - 115, MY - LH_T / 2 - 4, 100)
    f.add(arrow([(MX + 44 + 8, MY), (RX0 + 18 - 8, MY)], sw=4.5, size=14))
    return f.fin(0, foot(f, "설명이 근거와 어긋나도, 승인할 사람은 근거를 보고 알아챈다", 430 + 26))


def n30():
    """30장: 위(미리) 새 매뉴얼 → 청크로 나눠 쌓고 청크마다 숫자 목록(임베딩), 아래(물을 때) 질문 → 숫자 목록 → 가까운 청크 → 프롬프트 → LLM → 답."""
    f = Fig("카드_30_RAG.svg")
    TY, BY = 112, 372
    f.lab("", "**미리**", 40, TY - LH_D / 2 - 4, 80)
    f.lab("", "**물을 때**", 40, BY - LH_D / 2 - 4, 80)
    FY0, FY1 = BY - 62, BY + 52 + LH_T + 12   # RAG 틀: 물을 때 줄 전체(질문부터 답까지)를 두른다
    f.add([rect(95, FY0, 1095, FY1 - FY0, 22, fill="none", stroke=BLUE, sw=4)])
    hcard(f, 210, TY, 250, 108, "manual", "새 매뉴얼", "그래프에 / 아직 없다")
    CXS = (420, 525, 630)
    for x in CXS:
        f.add(doc_box(x, TY - 58, x + 86, TY + 26, ear=14) + num_strip(x + 3, TY + 40))
    f.lab("", "청크로 나눠 쌓아 둔다", 568, TY - 58 - 40, 320)
    f.add(arrow([(335 + 8, TY - 16), (420 - 8, TY - 16)], sw=4, size=13))
    f.lab("**임베딩**(Embedding)", "글을 뜻에 따라 숫자 목록으로 바꾼 것 / LLM과 다른 모델(임베딩 모델)이 바꾼다", 965, TY - 50, 420)
    f.add(dash_arrow([(800, TY + 51), (716 + 8, TY + 51)], BLUE, 4, 13))
    hcard(f, 220, BY, 230, 100, "memo", "질문", "그때그때")
    f.add(num_strip(355, BY - 11))
    f.add(arrow([(335 + 6, BY), (355 - 6, BY)], sw=3.5, size=11))
    f.add(dash_arrow([(395, BY - 11 - 8), (395, TY + 62 + 8)], NAVY, 4, 13))
    f.lab("", "뜻이 가까운지 / 견준다", 300, (TY + BY) / 2 - LH_D - 4, 150)
    NX = (500, 595)
    for x in NX:
        f.add(doc_box(x, BY - 42, x + 80, BY + 42, ear=14))
    f.lab("", "가까운 청크 몇 개", 588, BY + 52, 220)
    f.add(arrow([(435 + 6, BY), (500 - 8, BY)], sw=4, size=13))
    PX0, PX1 = 730, 900
    f.add(box(PX0, BY - 50, PX1 - PX0, 100, False, r=16))
    f.lab("프롬프트", "질문 + / 찾아 온 청크", (PX0 + PX1) / 2, BY - (LH_T + 2 * LH_D) / 2 - 6, PX1 - PX0 - 16)
    f.add(arrow([(675 + 8, BY), (PX0 - 8, BY)], sw=4, size=13))
    LX = 995
    f.add([circle(LX, BY, 44, fill=PALE, stroke="none", sw=0)] + card_icon("ai", LX, BY, 0.58))
    f.lab("LLM", "", LX, BY + 52, 100)
    f.add(arrow([(PX1 + 8, BY), (LX - 44 - 8, BY)], sw=4, size=13))
    tcard(f, 1135, BY, 90, 76, "답", "")
    f.add(arrow([(LX + 44 + 8, BY), (1090 - 8, BY)], sw=4, size=13))
    f.lab("**RAG**(Retrieval-Augmented Generation)", "찾아 온 글로 보태어 답을 만든다", 830, FY0 - 20 - LH_T - LH_D - 6, 640)
    return f.fin(TY - 58 - 40, FY1 + 4)


def n31():
    """31장: 질문 → 가장 가깝게 온 청크(다른 SOP — ✕) · 오지 않은 맞는 대목(점선). 오른쪽: 청크와 출처를 함께 → 근거로 싣고 → 사람이 원문을 본다."""
    f = Fig("카드_31_가까운글.svg")
    QY = 150
    tcard(f, 135, QY, 250, 120, "질문", "팬 최대 운전을 하면 / 생산은 어떻게 되나")
    AX0, AX1 = 320, 760
    f.add(doc_box(AX0, 20, AX1, 140))
    f.lab("가장 가깝게 온 청크", "「팬 최대 운전과 부하 80 %」 SOP / 생산 속도가 줄어든다", (AX0 + AX1) / 2, 80 - (LH_T + 2 * LH_D) / 2 - 6, AX1 - AX0 - 90)
    f.add(cross_badge(AX1 - 36, 104, 20))
    f.add(dash_rect(AX0, 170, AX1 - AX0, 120, NAVY, 3, 12, 9, r=14))
    f.lab("맞는 대목", "「팬 최대 운전」 SOP / 생산은 그대로 유지된다", (AX0 + AX1) / 2, 230 - (LH_T + 2 * LH_D) / 2 - 6, AX1 - AX0 - 90)
    f.add(arrow([(260 + 6, 100), (AX0 - 8, 80)], sw=4, size=13))
    f.add(dash_arrow([(260 + 6, 200), (AX0 - 8, 230)], GREY, 4, 13))
    RX = 1000
    tcard(f, RX, 80, 330, 110, "청크와 출처를 함께", "어느 문서 · 어느 판본 · 어느 절")
    tcard(f, RX, 225, 330, 84, "추천안의 근거로 싣는다", "")
    hcard(f, RX, 370, 330, 104, "owner", "사람이 원문을 본다", "승인할 때")
    f.add(arrow([(AX1 + 8, 80), (RX - 165 - 8, 80)], BLUE, 5, 15))
    f.add(arrow([(RX, 135 + 6), (RX, 183 - 8)], sw=4, size=13))
    f.add(arrow([(RX, 267 + 6), (RX, 318 - 8)], sw=4, size=13))
    return f.fin(20, foot(f, "그래프에 넣지 않은 문서라, 사람의 검토도 아직 지나지 않았다", 422 + 24))


def n32():
    """32장: 왼쪽 곤란(붙인 도구 셋 · 설비 명령 도구는 없음 → 메시지 도구로 현장 담당자에게 바로 — 승인을 건너뜀), 오른쪽 모델 밖에 두는 겹 셋."""
    f = Fig("카드_32_권한밖.svg")
    hcard(f, 160, 154, 290, 130, "ai", "에이전트", "「팬을 바로 / 최대로 올리자」")
    CX0, CX1 = 360, 600
    tools = [(10, "그래프 조회", False), (70, "냉각 효율 읽기", False), (130, "메시지 보내기", True)]
    for y, nm, hot in tools:
        f.add(box(CX0, y, CX1 - CX0, 48, hot, r=12))
        f.lab(nm, "", (CX0 + CX1) / 2, y + 24 - LH_T / 2 - 4, CX1 - CX0 - 20)
    f.add(dash_rect(CX0, 190, CX1 - CX0, 70, NAVY, 3, 12, 9, r=12))
    f.lab("설비 명령 도구", "붙이지 않았다", (CX0 + CX1) / 2, 225 - (LH_T + LH_D) / 2 - 6, CX1 - CX0 - 20)
    f.add(arrow([(305 + 6, 154), (CX0 - 8, 154)], BLUE, 5, 15))
    WY = 392
    hcard(f, 440, WY, 330, 100, "worker", "현장 담당자", "「팬을 최대로 / 올려 주세요」")
    f.add(arrow([(CX1 + 6, 154), (635, 154), (635, WY), (605 + 8, WY)], BLUE, 5, 15))
    f.add(cross_badge(635, 300, 20))
    f.lab("", "승인을 건너뛰었다", 500, 300 - LH_D / 2 - 4, 210)
    f.add(dash_line(670, 0, 670, 442, GREY, 3, 10, 8))
    LX = 935
    layers = [(70, "tools", "도구는 꼭 필요한 것만", "그 일에 필요한 만큼만 붙인다"),
              (210, "lock", "해도 되는지는 모델 밖에서", "실행하는 부분이나 / 도구가 닿는 시스템이 검사한다"),
              (360, "report", "넘기는 길을 지시에 적는다", "승인받지 않은 일은 / 추천안에 담아 사람에게")]
    for y, k, nm, ds in layers:
        hcard(f, LX, y, 470, 124, k, nm, ds)
    return f.fin(0, foot(f, "막히면 다른 길을 찾을 수 있으니, 해도 되는지는 모델 밖에서 정한다", 442 + 20))


def n33():
    """33장: 에이전트 → 정해 둔 칸(여섯 칸, 마지막 「확인하지 못한 것」 강조) → 사람이 근거를 보고 승인 → 다음 일."""
    f = Fig("카드_33_결과칸.svg")
    hcard(f, 130, 200, 240, 104, "ai", "에이전트", "")
    FX0, FX1 = 300, 800
    f.add([rect(FX0, 0, FX1 - FX0, 404, 22, fill=WHITE, stroke=NAVY, sw=3)])
    f.lab("추천안", "", (FX0 + FX1) / 2, 12, FX1 - FX0 - 30)
    cells = ["원인", "근거 · 읽은 값과 잰 시각", "추천 조치", "다른 선택지와 고른 이유", "사람이 정할 것", "확인하지 못한 것"]
    for i, nm in enumerate(cells):
        y = 54 + i * 57
        hot = nm == "확인하지 못한 것"
        f.add([rect(FX0 + 22, y, FX1 - FX0 - 44, 46, 10, fill=PALE if hot else LIGHT, stroke=BLUE if hot else "none", sw=3 if hot else 0)])
        f.lab(nm, "", (FX0 + FX1) / 2, y + 23 - LH_T / 2 - 4, FX1 - FX0 - 70)
    f.add(arrow([(250 + 6, 200), (FX0 - 8, 200)], sw=4.5, size=14))
    RX = 1010
    hcard(f, RX, 130, 320, 110, "owner", "사람", "근거를 보고 승인한다")
    tcard(f, RX, 300, 320, 96, "다음 일", "정비 요청 같은")
    f.add(arrow([(FX1 + 8, 130), (RX - 160 - 8, 130)], sw=4.5, size=14))
    f.add(arrow([(RX, 185 + 6), (RX, 252 - 8)], sw=4, size=13))
    return f.fin(0, foot(f, "형식이 반듯해도 내용이 맞는지는 사람이 근거를 보고 판단한다", 404 + 26))


def n34():
    """34장: 걸음 여섯(위에서 아래) · 걸음마다 실행 기록에 남는 것. 왼쪽 괄호 둘(스스로 읽는다 · 바르게 쓰고 넘긴다)."""
    f = Fig("카드_34_지나온길.svg")
    SX0, SX1, TX0, TX1 = 250, 760, 810, 1180
    f.lab("에이전트의 걸음", "", (SX0 + SX1) / 2, 0, SX1 - SX0)
    f.lab("실행 기록에 남는 것", "", (TX0 + TX1) / 2, 0, TX1 - TX0)
    rows = [("온톨로지의 이름으로 그래프를 읽는다", "보낸 쿼리 · 받은 원인 후보"),
            ("지금 값을 읽고 잰 시각과 품질을 본다", "받은 값 · 출처 시각 · 받은 시각"),
            ("기준 · 잰 값 · 견준 결과를 근거에 옮긴다", "값 도구가 돌려준 결과"),
            ("새 매뉴얼에서 찾아 온 청크는 출처와 함께", "찾아 온 청크 · 출처"),
            ("승인받지 않은 일은 추천안에 담는다", "모델 밖에서 막힌 요청"),
            ("정해 둔 형식에 담아 사람에게 넘긴다", "멈춘 까닭")]
    P, H, Y0 = 64, 50, 40
    for i, (s, t) in enumerate(rows):
        y = Y0 + i * P
        cy = y + H / 2
        f.add(box(SX0, y, SX1 - SX0, H, False, r=12) + [rect(TX0, y, TX1 - TX0, H, 12, fill=LIGHT, stroke="none", sw=0)])
        f.lab(s, "", (SX0 + SX1) / 2, cy - LH_T / 2 - 4, SX1 - SX0 - 24)
        f.lab("", t, (TX0 + TX1) / 2, cy - LH_D / 2 - 4, TX1 - TX0 - 24)
        f.add(arrow([(SX1 + 6, cy), (TX0 - 6, cy)], GREY, 3.5, 11))
    yb = Y0 + 5 * P + H
    f.add(arrow([(228, Y0 + 8), (228, yb - 8)], NAVY, 4, 13))
    for a, b, nm in ((0, 0, "스스로 / 읽는다"), (1, 5, "바르게 쓰고 / 넘긴다")):   # 라벨 제목은 ` / `로 줄을 바꾸지 못해 설명 줄 두 줄로 쓴다
        y0, y1 = Y0 + a * P + 6, Y0 + b * P + H - 6
        f.add([path(f"M 200,{y0} L 188,{y0} L 188,{y1} L 200,{y1}", stroke=BLUE, sw=4)])
        f.lab("", nm, 95, (y0 + y1) / 2 - LH_D - 4, 170)
    return f.fin(0, foot(f, "걸음마다 실행 기록이 남아, 승인할 사람이 근거를 따라갈 수 있다", yb + 26))


FIGS_U2 = [n26, n27, n28, n29, n30, n31, n32, n33, n34]

#@FIGS

FIGS = FIGS_U1 + FIGS_U2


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
