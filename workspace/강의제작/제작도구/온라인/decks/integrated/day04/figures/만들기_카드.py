"""통합반 4회차 이론 덱의 그림(SVG)을 만든다. 글자는 넣지 않는다(라벨은 덱 MD의 요소로 얹는다, 덱 D-8).

사용:
  python 만들기_카드.py                    → 이 폴더에 지금 원고가 쓰는 「카드_NN_*.svg」를 쓴다(NN은 장 번호)
  python 만들기_카드.py --라벨             → 그림마다 덱 MD에 붙일 라벨 요소 줄(`라벨 | 설명 | x,y,폭`)을 찍는다
  python 만들기_카드.py --덱맞춤 <덱.md>   → 그 덱에서 이 그림을 쓰는 장의 `- 요소:` 목록을 이 파일의 라벨 줄로 바꿔 쓴다
                                           (라벨 글은 이 파일이 정본이다. 글을 고칠 때는 여기서 고친 뒤 덱맞춤을 돌린다)

그림체는 3회차 이론 덱(day03/figures/만들기_카드.py)과 같다: 흰 바탕, 선 끝은 둥글게, 덱 색만, 그라디언트 · 그림자 · <text> 없음,
큰 아이콘 원판과 굵은 이름을 한 덩어리로 담은 카드, 그림 아래 굵은 결론 한 줄. 강조(파란 칸 · 파란 테두리 · 파란 글)는 그 장의
풀 자리 용어와 판단을 가르는 값에만 건다. 그림은 모두 1200 × 510이고, 라벨 좌표는 x ÷ 12, y ÷ 5.1(%)로 덱 MD에 옮긴다.
3회차 생성기는 다른 세션이 고치는 파일이라 import하지 않고 기본 조각(선 · 아이콘 · 카드 · 라벨 계산 · 덱맞춤)을 옮겨 왔다.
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


def white_disc(cx, cy, r, kind):
    """옅은 띠 위에 놓는 흰 원판과 아이콘(띠가 옅은 파랑이면 기본 원판이 묻힌다)."""
    return [circle(cx, cy, r, fill=WHITE, stroke="none", sw=0)] + card_icon(kind, cx, cy, r / 62)


# ───────────────────────── 1단원(5~14장) ─────────────────────────

def n05():
    """5장: 왼쪽은 옮긴 매뉴얼 한 편의 네 걸음(사람이 한 걸음 셋은 사람 아이콘 · 파란 테두리, AI가 한 걸음은 AI 아이콘),
    오른쪽은 매뉴얼 묶음이 빼곡한 선반 세 단과 「고친 판 나옴」 쪽지. 맨 아래 굵은 한 줄이 회차의 물음."""
    f = Fig("카드_05_한편과수십편.svg")
    LX, LW, H, G = 290, 520, 64, 22
    f.lab("옮긴 매뉴얼 한 편", "쿨러 조치 부분을 SOP와 결정표로", LX, 0, LW)
    steps = [("person", "쓸 절 고르기", "절 제목을 훑어 쓸 곳을 고른다", True),
             ("person", "첫 SOP를 본보기로", "어느 문장을 어디에 적을지 정해 보인다", True),
             ("ai", "나머지 옮기기", "같은 기준으로, 근거 문장과 함께", False),
             ("person", "애매한 내용 견주기", "근거 문장과 견주어 고친다", True)]
    ys = [70 + H / 2 + i * (H + G) for i in range(4)]
    for (kind, nm, ds, hot), y in zip(steps, ys):
        hcard(f, LX, y, LW, H, kind, nm, ds, hot=hot)
    for a, b in zip(ys, ys[1:]):
        f.add(arrow([(LX, a + H / 2 + 3), (LX, b - H / 2 - 3)], sw=4, size=12))
    bot = ys[-1] + H / 2
    # 오른쪽: 선반
    x0, x1, top = 650, 1160, 92
    f.lab("공장 선반의 매뉴얼", "설비마다 · 작업마다 수십 편", 805, 0, 330)
    nx, ny, nw, nh = 985, 8, 180, 58
    f.add([rect(nx, ny, nw, nh, 6, fill=WHITE, stroke=BLUE, sw=4), circle(nx + nw / 2, ny, 7, fill=SKY, stroke=NAVY, sw=3)])
    f.lab("고친 판 나옴", "", nx + nw / 2, ny + nh / 2 - 19, nw - 14)
    boards = [top + (bot - top) * k / 3 for k in (1, 2, 3)]
    f.add([line(x0, top, x0, bot, sw=5), line(x1, top, x1, bot, sw=5), line(x0, top, x1, top, sw=5)])
    widths = [26, 30, 22, 34, 28, 24, 32, 26, 30, 22, 28, 34, 24, 30]
    heights = [78, 88, 70, 84, 92, 74, 86, 80, 72, 90, 76, 84, 88, 70]
    for k, by in enumerate(boards):
        f.add([line(x0, by, x1, by, sw=5)])
        x, i = x0 + 14, 0
        shift = k * 5
        while True:
            w, h = widths[(i + shift) % 14], heights[(i + 2 * shift) % 14] * (by - (boards[k - 1] if k else top)) / 104
            if x + w > x1 - 12:
                break
            fill = PALE if (i + k) % 3 == 0 else WHITE
            f.add([rect(x, by - 3 - h, w, h, 3, fill=fill, stroke=NAVY, sw=2.5),
                   rect(x + w * 0.2, by - 3 - h + 10, w * 0.6, 12, 2, fill=GREY, stroke="none", sw=0)])
            x += w + 4
            i += 1
    return f.fin(0, foot(f, "공장의 매뉴얼 수십 편은 어떻게 지식 그래프에 넣나", bot + 28))


def n06():
    """6장: 위 줄은 노드 셋(설비 · 구성 요소 · 고장 유형). 고장 유형과 구성 요소는 매뉴얼에서 넣은 것이고,
    설비는 매뉴얼에 없어 점선 · 빈 원판으로 둔다(파란 점선 — 이 장의 곤란). 아래 줄은 원천 둘(설비 대장 · 매뉴얼)과 위로 가는 화살표."""
    f = Fig("카드_06_매뉴얼에없는설비.svg")
    XA, XB, XC, W, top, H = 180, 600, 1020, 280, 0, 176
    ya = vnode(f, XA, top, W, H, "", "설비", "몇 대 · 어디에?", hot=True, dashed=True)
    vnode(f, XB, top, W, H, "cooler", "구성 요소", "오일 쿨러")
    vnode(f, XC, top, W, H, "warn", "고장 유형", "쿨러 냉각 성능 상실")
    f.add(dash_arrow([(XA + W / 2 + 10, ya), (XB - W / 2 - 10, ya)]))
    f.lab("가진다", "", (XA + XB) / 2, ya - 46, 130)
    f.add(arrow([(XC - W / 2 - 10, ya), (XB + W / 2 + 10, ya)]))
    f.lab("일어난다", "", (XB + XC) / 2, ya - 46, 130)
    sy, SH = top + H + 70, 84
    hcard(f, XA, sy + SH / 2, 320, SH, "sheet", "설비 대장", "어떤 설비가 어디에 몇 대")
    hcard(f, (XB + XC) / 2, sy + SH / 2, 340, SH, "manual", "매뉴얼", "고장 · 원인 · 조치")
    varrow(f, XA, sy - 8, top + H + 8, BLUE, dashed=True)
    for x in (XB, XC):
        f.add(arrow([((XB + XC) / 2 + (x - (XB + XC) / 2) * 0.35, sy - 8), (x, top + H + 8)]))
    return f.fin(top, foot(f, "매뉴얼을 수십 편 넣어도, 공장의 설비가 몇 대이고 어디 있는지는 채워지지 않는다", sy + SH + 30))


def n07():
    """7장: 영역 셋을 세로 띠 셋으로 가른다(설비 · 진단과 판단 · 성과). 띠마다 위에 영역 이름과 그 영역의 클래스, 가운데에 그 영역을 주로 채우는
    원천의 큰 아이콘과 위로 가는 화살표, 아래에 원천 이름. 매뉴얼이 든 가운데 띠만 하늘색(이 회차가 따라갈 원천). 띠 아래 꺾쇠에 「원천」 이름."""
    f = Fig("카드_07_영역과원천.svg")
    xs, W, BH = (200, 600, 1000), 380, 336
    areas = [("설비 영역", "설비 · 구성 요소 · 센서 · 부품"), ("진단 영역 · 판단 영역", "고장 유형 · 원인 · 조치 방법 · 판단 규칙"),
             ("성과 영역", "전략 목표 · 성과 지표")]
    srcs = [("sheet", "설비 대장 · 부품 목록", "설비가 어디에 몇 대 · 무슨 부품"), ("manual", "매뉴얼 · SOP · 정비 기록", "고장 · 원인 · 조치"),
            ("report", "회사 문서", "전략 목표와 성과 지표")]
    for i, (x, (nm, ds), (k, sn, sd)) in enumerate(zip(xs, areas, srcs)):
        hot = i == 1
        f.add(band_rect(0, BH, PALE if hot else LIGHT, x - W / 2, x + W / 2, 26))
        f.lab(nm, ds, x, 14, W - 16)
        f.add(arrow([(x, 148), (x, 92)], BLUE if hot else NAVY))
        f.add(white_disc(x, 208, 50, k))
        f.lab(sn, sd, x, 268, W - 16)
    by = BH + 20
    f.add([path(f"M 12,{by - 8} L 12,{by} L 1188,{by} L 1188,{by - 8}", sw=3)])
    f.lab("**원천**(Data Source)", "", 600, by + 8, 400)
    return f.fin(0, foot(f, "매뉴얼은 진단 · 판단 영역을 채우는 원천의 하나다", by + 8 + LH_T + 30))


def n08():
    """8장: 왼쪽에 원천 셋(큰 아이콘 원판과 그 옆 이름), 가운데에 오른쪽을 가리키는 큰 하늘색 화살 몸통(인제스천 — 풀 자리, 하는 일 세 줄),
    오른쪽에 큰 지식 그래프 원판. 원천 셋이 화살 몸통으로 모이고, 몸통 끝이 지식 그래프에 닿는다."""
    f = Fig("카드_08_인제스천.svg")
    ys = (52, 190, 328)
    for (k, nm, ds), y in zip([("sheet", "설비 대장", "표"), ("manual", "매뉴얼", "글"), ("report", "회사 문서", "글")], ys):
        f.add(disc(84, y, 46, k))
        f.lab(nm, ds, 222, y - (LH_T + LH_D) / 2 - 6, 170)
        f.add(arrow([(318, y), (398, 190 + (y - 190) * 0.62)]))
    ax0, ax1, tip, ay0, ay1 = 410, 760, 850, 40, 340
    f.add([path(f"M {ax0 + 26},{ay0} L {ax1},{ay0} L {tip},190 L {ax1},{ay1} L {ax0 + 26},{ay1} Q {ax0},{ay1} {ax0},{ay1 - 26} L {ax0},{ay0 + 26} Q {ax0},{ay0} {ax0 + 26},{ay0} Z",
                fill=PALE, stroke=BLUE, sw=5)])
    f.lab("**인제스천**(Ingestion)", "원천에서 꺼내 와 / 스키마에 맞는 지식으로 바꿔 / 지식 그래프에 넣는 일 전체",
          (ax0 + ax1) / 2 + 10, 190 - (LH_T + 3 * LH_D) / 2 - 6, 320)
    f.add(disc(1030, 176, 84, "graph"))
    f.add(arrow([(tip + 12, 190), (934, 190)]))
    f.lab("지식 그래프", "", 1030, 272, 240)
    return f.fin(0, foot(f, "원천마다 자료는 달라도, 지식 그래프에 넣는 일은 모두 인제스천이다", 374 + 30))


def n09():
    """9장: 가로 띠 둘(위는 시계열 저장소, 아래는 지식 그래프)과 그 아래 시간축(10시 · 10시 10분). 10시에 원천의 48 ℃를 지식 그래프 띠로
    옮겨 넣었고, 10시 10분에 원천은 54 ℃(파랑 — 판단을 가르는 값)가 됐는데 지식 그래프 띠의 값은 48 ℃ 그대로다. 아래 띠의 값 옆 ✓ ✕."""
    f = Fig("카드_09_옮긴값이낡는다.svg")
    f.lab("2호기의 유온 값도 지식 그래프에 옮겨 넣으면", "", 600, 0, 900)
    X0, X1, T1, T2, PW, PH = 20, 1180, 530, 930, 190, 58
    ya, yb = 106, 264
    for y, k, nm, ds in ((ya, "tsdb", "시계열 저장소", "계측값이 쌓이는 원천"), (yb, "graph", "지식 그래프", "옮겨 넣은 값")):
        f.add(band_rect(y - 50, y + 50, LIGHT, X0, X1, 26) + white_disc(X0 + 52, y, 34, k))
        f.lab(nm, ds, X0 + 210, y - (LH_T + LH_D) / 2 - 6, 220)
    def pill(x, y, t, hot=False):
        f.add([rect(x - PW / 2, y - PH / 2, PW, PH, PH / 2, fill=PALE if hot else WHITE, stroke=BLUE if hot else NAVY, sw=5 if hot else 3)])
        f.lab(t, "", x, y - LH_T / 2 - 6, PW - 30, strong=hot)
    pill(T1, ya, "48 ℃"); pill(T2, ya, "54 ℃", hot=True); pill(T1, yb, "48 ℃"); pill(T2, yb, "48 ℃")
    f.add(arrow([(T1, ya + PH / 2 + 8), (T1, yb - PH / 2 - 8)]))
    f.lab("옮겨 넣는다", "", T1 + 110, (ya + yb) / 2 - LH_T / 2 - 6, 150)
    f.add(dash_line(T1 + PW / 2 + 66, yb, T2 - PW / 2 - 12, yb, GREY, 4, 10, 8))
    f.add(check_badge(T1 + PW / 2 + 34, yb, 20, fill=WHITE) + cross_badge(T2 + PW / 2 + 34, yb, 20))
    ty = 346
    f.add(arrow([(X0 + 330, ty), (X1 - 20, ty)], NAVY, 4, 14))
    for x, t in ((T1, "10시"), (T2, "10시 10분")):
        f.add([circle(x, ty, 8, fill=NAVY, stroke=NAVY, sw=1)])
        f.lab(t, "", x, ty + 12, 190)
    return f.fin(0, foot(f, "옮겨 넣은 값은 원천의 값이 바뀌어도 그대로 남는다", ty + 12 + LH_T + 26))


def n10():
    """10장: 왼쪽 큰 칸이 지식 그래프(넣어 두는 것 세 줄과 파란 칸 「유온을 읽을 곳」), 오른쪽 위가 시계열 저장소,
    그 아래 파란 칸이 판단할 때 읽은 지금 값. 「읽을 곳」에서 지금 값으로 가는 화살표에 「판단할 때 읽는다」."""
    f = Fig("카드_10_판단할때읽는다.svg")
    x0, x1 = 30, 500
    cx = (x0 + x1) / 2
    f.add(box(x0, 0, x1 - x0, 350))
    f.lab("지식 그래프", "원천이 고쳐질 때만 바뀌는 것", cx, 14, x1 - x0 - 30)
    items = ["원인 · 조치 방법 · 판단 규칙", "설비의 설치 위치", "센서가 어느 설비에 붙었나"]
    for i, t in enumerate(items):
        chip(f, x0 + 25, 82 + i * 56, x1 - x0 - 50, t)
    hy = 82 + 3 * 56 + 36
    tcard(f, cx, hy, x1 - x0 - 50, 70, "유온을 읽을 곳", "시계열 저장소의 유온 태그", hot=True)
    tx = 1000
    vcard(f, tx, 10, 280, 150, "tsdb", "", "시계열 저장소")
    tcard(f, tx, hy, 280, 70, "지금 값 54 ℃", "10시 10분에 읽은 값", hot=True)
    f.add(arrow([(tx, 168), (tx, hy - 43)]))
    f.add(arrow([(x1 - 25 + 8, hy), (tx - 140 - 8, hy)], BLUE))
    f.lab("판단할 때 읽는다", "", (x1 + tx - 140) / 2, hy - 46, 260)
    return f.fin(0, foot(f, "유온은 옮겨 넣지 않았으니, 읽는 그 순간의 값으로 판단한다", 350 + 28))


def n11():
    """11장: 왼쪽은 칸이 정해진 표(설비 대장 — 머리 칸 셋과 행 셋), 오른쪽은 글로 적힌 매뉴얼(글 줄). 위에 두 이름(파랑),
    아래에 그 자료를 넣었던 길 한 줄씩."""
    f = Fig("카드_11_정형비정형.svg")
    LX, RX = 300, 900
    f.lab("**정형 데이터**(Structured Data)", "정해 둔 형식에 맞춰 행과 열로 적힌 자료", LX, 0, 540)
    f.lab("**비정형 데이터**(Unstructured Data)", "정해 둔 형식 없이 적힌 자료", RX, 0, 540)
    tx0, tx1, ty0, hh, rh = 120, 480, 72, 40, 40
    f.add([rect(tx0, ty0, tx1 - tx0, hh + 3 * rh, 10, fill=WHITE, stroke=NAVY, sw=3),
           rect(tx0, ty0, tx1 - tx0, hh, 10, fill=GREY, stroke="none", sw=0)])
    cw = (tx1 - tx0) / 3
    for i in (1, 2):
        f.add([line(tx0 + cw * i, ty0, tx0 + cw * i, ty0 + hh + 3 * rh, sw=2)])
    for j in range(1, 4):
        f.add([line(tx0, ty0 + hh + rh * (j - 1), tx1, ty0 + hh + rh * (j - 1), sw=2)])
        for i in range(3):
            f.add([line(tx0 + cw * i + 18, ty0 + hh + rh * (j - 1) + rh / 2, tx0 + cw * (i + 1) - 18, ty0 + hh + rh * (j - 1) + rh / 2,
                        stroke=GREY, sw=5)])
    for i, t in enumerate(["설비 코드", "설비명", "설치 위치"]):
        f.lab("", t, tx0 + cw * (i + 0.5), ty0 + hh / 2 - 15, cw - 8)
    dx0, dx1, dy0, dy1 = 740, 1060, 72, ty0 + hh + 3 * rh
    f.add([path(f"M {dx0},{dy0} L {dx1 - 26},{dy0} L {dx1},{dy0 + 26} L {dx1},{dy1} L {dx0},{dy1} Z", fill=WHITE, stroke=NAVY, sw=3),
           path(f"M {dx1 - 26},{dy0} L {dx1 - 26},{dy0 + 26} L {dx1},{dy0 + 26}", fill=PALE, stroke=NAVY, sw=3)])
    lens = [0.55, 0.9, 0.82, 0.95, 0.6, 0.88, 0.7]
    for k, L in enumerate(lens):
        y = dy0 + 22 + k * 20
        f.add([line(dx0 + 22, y, dx0 + 22 + (dx1 - dx0 - 50) * L, y, stroke=NAVY if k == 0 else GREY, sw=5 if k == 0 else 4)])
    by = dy1 + 30
    f.lab("설비 대장", "열을 속성에 짝지어 그대로 넣었다", LX, by, 520)
    f.lab("매뉴얼", "AI가 문장을 읽어 옮기고, 사람이 따져 봤다", RX, by, 520)
    f.add([line(600, 60, 600, by + LH_T + LH_D, stroke=GREY, sw=2.5)])
    return f.fin(0, foot(f, "넣는 길이 달랐던 것은 자료가 적힌 짜임이 달라서다", by + LH_T + LH_D + 34))


def n12():
    """12장: 왼쪽은 설비 대장 표(머리 칸 셋 · 행 둘), 가운데 파란 칸이 매핑 규칙(열 → 속성 셋과 한 행 → 설비 하나),
    오른쪽은 설비 인스턴스 카드 둘. 표 → 규칙 → 인스턴스로 화살표."""
    f = Fig("카드_12_매핑.svg")
    tx0, tx1, ty0, hh, rh = 20, 440, 50, 44, 50
    f.lab("설비 대장", "", (tx0 + tx1) / 2, 0, 300)
    f.add([rect(tx0, ty0, tx1 - tx0, hh + 2 * rh, 10, fill=WHITE, stroke=NAVY, sw=3),
           rect(tx0, ty0, tx1 - tx0, hh, 10, fill=GREY, stroke="none", sw=0)])
    cw = (tx1 - tx0) / 3
    for i in (1, 2):
        f.add([line(tx0 + cw * i, ty0, tx0 + cw * i, ty0 + hh + 2 * rh, sw=2)])
    f.add([line(tx0, ty0 + hh, tx1, ty0 + hh, sw=2), line(tx0, ty0 + hh + rh, tx1, ty0 + hh + rh, sw=2)])
    cells = [["설비 코드", "설비명", "설치일"], ["EQ-01", "1호기", "2024.3.2"], ["EQ-02", "2호기", "2024.3.2"]]
    for j, row in enumerate(cells):
        for i, t in enumerate(row):
            yc = ty0 + hh / 2 if j == 0 else ty0 + hh + rh * (j - 1) + rh / 2
            if j == 0:
                f.lab("", t, tx0 + cw * (i + 0.5), yc - 15, cw - 8)
            else:
                f.lab(t, "", tx0 + cw * (i + 0.5), yc - 19, cw - 8)
    tb = ty0 + hh + 2 * rh
    rx0, rx1 = 520, 830
    ry0, ry1 = 20, 250
    f.add(box(rx0, ry0, rx1 - rx0, ry1 - ry0, True))
    f.lab("**매핑 규칙**", "설비 코드 → 식별자 / 설비명 → 이름 / 설치일 → 설치일 / 한 행 → 설비 하나",
          (rx0 + rx1) / 2, (ry0 + ry1) / 2 - (LH_T + 4 * LH_D) / 2 - 6, rx1 - rx0 - 30)
    my = (ry0 + ry1) / 2
    f.add(arrow([(tx1 + 8, (ty0 + tb) / 2), (rx0 - 8, (ty0 + tb) / 2)]))
    ix, iw = 1030, 260
    iy = (80, 200)
    for y, nm in zip(iy, ("1호기", "2호기")):
        f.add([rect(ix - iw / 2, y - 46, iw, 92, 20, fill=WHITE, stroke=NAVY, sw=3)] + disc(ix - iw / 2 + 14 + 32, y, 32, "equip"))
        f.lab("", "**설비**", ix + 28, y - 33, iw - 100)
        f.lab(nm, "", ix + 28, y - 5, iw - 100)
        f.add(arrow([(rx1 + 8, my), (ix - iw / 2 - 8, y)]))
    return f.fin(0, foot(f, "짝은 사람이 한 번 정하고, 넣을 때는 그 짝을 모든 행에 되풀이한다", ry1 + 34))


def n13():
    """13장: 위에 물음 한 줄. 왼쪽에 두 공장의 설비 대장(같은 칸 「정격 출력」, 한쪽은 kW · 다른 쪽은 W). 두 표에서 모은 선이 두 갈래로 나뉘어
    위 줄은 적힌 값 그대로 넣은 결과(가장 큰 값 15000 ✕), 아래 줄은 값의 꼴까지 맞춰 넣은 결과(가장 큰 값 37 ✓, 파란 칸)."""
    f = Fig("카드_13_값의꼴.svg")
    f.lab("출력이 가장 큰 설비는", "", 600, 0, 600)
    LX, LW, LH = 204, 310, 100
    ya, yb = 120, 260
    tcard(f, LX, ya, LW, LH, "A 공장 설비 대장", "정격 출력 22 · 30 · 37 / kW로 적는다")
    tcard(f, LX, yb, LW, LH, "B 공장 설비 대장", "정격 출력 15000 / W로 적는다")
    bx, sx = LX + LW / 2 + 22, LX + LW / 2 + 52
    f.add([line(LX + LW / 2 + 4, ya, bx, ya, sw=4), line(LX + LW / 2 + 4, yb, bx, yb, sw=4), line(bx, ya, bx, yb, sw=4),
           line(bx, (ya + yb) / 2, sx, (ya + yb) / 2, sw=4), line(sx, ya, sx, yb, sw=4)])
    HX, HW, RX, RW, H = 589, 280, 929, 300, 100
    rows = [(ya, "짝만 정해 넣으면", "적힌 값 그대로", "22 · 30 · 37 · 15000", "가장 큰 값 15000 / 실제로는 15 kW로 가장 작다", False),
            (yb, "단위까지 맞춰 넣으면", "W로 적힌 값은 kW로 바꾼다", "22 · 30 · 37 · 15", "가장 큰 값 37", True)]
    for y, h1, h2, r1, r2, ok in rows:
        f.add(arrow([(sx, y), (HX - HW / 2 - 8, y)]))
        tcard(f, HX, y, HW, H, h1, h2, hot=ok, strong=ok)
        f.add(arrow([(HX + HW / 2 + 6, y), (RX - RW / 2 - 6, y)]))
        tcard(f, RX, y, RW, H, r1, r2)
        f.add(check_badge(1129, y, 22) if ok else cross_badge(1129, y, 22))
    return f.fin(0, foot(f, "열 이름이 같아도, 값을 적는 방식은 원천마다 다를 수 있다", yb + H / 2 + 30))


def n14():
    """14장: 원천 넷을 가로 띠 넷으로 가른다(늘 바뀌는 값 · 표 · 글 · 섞인 원천). 띠마다 왼쪽에 원천의 아이콘과 이름, 가운데에 그 원천이
    들어가는 길, 띠 끝에서 오른쪽 큰 지식 그래프 원판으로 화살표. 늘 바뀌는 값의 띠는 넣지 않으므로 점선(읽을 곳만), 회차의 물음이 남는
    글의 띠만 하늘색 · 파란 화살표."""
    f = Fig("카드_14_원천마다들어가는길.svg")
    H, X0, X1 = 80, 20, 868
    ys = [H / 2 + i * 94 for i in range(4)]
    srcs = [("tsdb", "시계열 저장소", "늘 바뀌는 값"), ("sheet", "설비 대장 · 부품 목록", "열이 정해진 표"),
            ("manual", "매뉴얼 · SOP", "글"), ("log", "정비 기록", "열과 글 메모가 섞였다")]
    ways = [("넣지 않는다", "판단할 때 원천에서 읽는다", False), ("매핑 규칙대로 넣는다", "열과 속성의 짝 · 값 맞추는 법", False),
            ("여러 단계를 거쳐 넣는다", "문서 인제스천 · 읽고 지식을 뽑는다", True), ("열과 메모를 따로 넣는다", "열은 매핑 규칙으로, 메모는 글처럼", False)]
    gx, gy, gr = 1070, (ys[0] + ys[-1]) / 2 - 16, 84
    for i, (y, (k, nm, ds), (wn, wd, hot)) in enumerate(zip(ys, srcs, ways)):
        f.add(band_rect(y - H / 2, y + H / 2, PALE if hot else LIGHT, X0, X1, 24) + white_disc(X0 + 50, y, 31, k))
        f.lab(nm, ds, 228, y - (LH_T + LH_D) / 2 - 6, 256)
        f.add(arrow([(376, y), (430, y)], BLUE if hot else NAVY, 4, 13))
        f.lab(wn, wd, 644, y - (LH_T + LH_D) / 2 - 6, 400, strong=hot)
        a, b = (X1 + 10, y), (gx - gr - 12, gy + (y - gy) * 0.4)
        f.add(dash_arrow([a, b]) if i == 0 else arrow([a, b], BLUE if hot else NAVY))
    f.add(disc(gx, gy, gr, "graph"))
    f.lab("지식 그래프", "", gx, gy + gr + 10, 220)
    f.lab("", "읽을 곳만", 958, ys[0] - 26, 110)
    return f.fin(0, foot(f, "매뉴얼에도 매핑 규칙처럼 여러 편에 두고 쓸 기준이 있을까", ys[-1] + H / 2 + 30))


# ───────────────────────── 2단원(16~33장) ─────────────────────────

def n16():
    """16장: 왼쪽은 하늘색 판 — 쿨러 매뉴얼 한 편에서 사람이 그 자리에서 해 준 판단 셋(흰 칸). 오른쪽은 종이 한 장 — 두 번째 매뉴얼
    (작동유 관리 지침)에서 다시 막히는 일 넷이 빈 체크 칸과 함께 적혀 있다. 가운데 끊긴 점선 화살표와 ✕ — 이어지지 않는다."""
    f = Fig("카드_16_두번째매뉴얼.svg")
    LX0, LX1, BH = 20, 410, 344
    LX = (LX0 + LX1) / 2
    f.add(band_rect(0, BH, PALE, LX0, LX1, 26) + white_disc(LX0 + 52, 46, 30, "person"))
    f.lab("쿨러 매뉴얼 한 편", "그 자리에서 해 준 판단", LX + 30, 46 - (LH_T + LH_D) / 2 - 6, 300)
    for t, y in zip(["쓸 절을 골라 줬다", "첫 SOP를 본보기로 줬다", "애매하면 근거 문장과 견줬다"], (136, 214, 292)):
        f.add([rect(LX0 + 22, y - 30, LX1 - LX0 - 44, 60, 30, fill=WHITE, stroke="none", sw=0)])
        f.lab(t, "", LX, y - LH_T / 2 - 6, LX1 - LX0 - 64)
    RX0, RX1, ear = 612, 1176, 34
    f.add([path(f"M {RX0},0 L {RX1 - ear},0 L {RX1},{ear} L {RX1},{BH} L {RX0},{BH} Z", fill=WHITE, stroke=NAVY, sw=3.5),
           path(f"M {RX1 - ear},0 L {RX1 - ear},{ear} L {RX1},{ear}", fill=PALE, stroke=NAVY, sw=3.5)])
    RX = (RX0 + RX1) / 2
    f.lab("두 번째 매뉴얼 · 작동유 관리 지침", "다시 막히는 일", RX, 12, 480)
    f.add([line(RX0 + 26, 80, RX1 - 26, 80, stroke=NAVY, sw=3)])
    for t, y in zip(["쓸 절을 또 골라야 한다", "본보기에 없는 문장은 둘 곳을 가리기 어렵다",
                     "같은 고장의 다른 이름을 맞출 기준이 없다", "어느 판의 어느 절에서 옮겼는지 남지 않았다"], (114, 178, 242, 306)):
        f.add([rect(RX0 + 28, y - 12, 24, 24, 5, fill=WHITE, stroke=NAVY, sw=3)])
        f.lab(t, "", RX + 26, y - LH_T / 2 - 6, 480)
        if y < 300:
            f.add([line(RX0 + 26, y + 32, RX1 - 26, y + 32, stroke=GREY, sw=2)])
    mx0, mx1, my = LX1 + 14, RX0 - 14, 200
    f.add(dash_arrow([(mx0, my), (mx1, my)]) + cross_badge((mx0 + mx1) / 2, my, 20))
    f.lab("", "이어지지 않는다", (mx0 + mx1) / 2, my - 62, mx1 - mx0)
    return f.fin(0, foot(f, "수십 편 · 고친 판마다 이 판단을 그 자리에서 다시 해 주어야 한다", BH + 30))


def n17():
    """17장: 세 줄. 위 줄(파란 테두리)은 사람이 한 번 정해 두는 기준 넷(물음꼴), 가운데 줄은 편마다 도구와 AI가 그 기준대로 하는 일,
    아래 줄은 편마다 사람에게 남는 일. 위 줄에서 가운데 줄로 짧은 화살표 — 그 기준대로."""
    f = Fig("카드_17_기준과편마다.svg")
    X0, X1, HX = 20, 1180, 330
    rows = [(0, 140, "person", "한 번 정해 두는 기준", "사람이 정한다", True),
            (180, 270, "ai", "편마다 도구와 AI가", "그 기준대로 한다", False),
            (310, 400, "person", "편마다 사람이", "직접 판단한다", False)]
    for y0, y1, kind, t, d, hot in rows:
        f.add(box(X0, y0, X1 - X0, y1 - y0, hot))
        cy = (y0 + y1) / 2
        f.add(disc(X0 + 24 + 32, cy, 32, kind))
        f.lab(t, d, X0 + 96 + (HX - 96) / 2, cy - (LH_T + LH_D) / 2 - 6, HX - 104)
        f.add([line(X0 + HX, y0 + 18, X0 + HX, y1 - 18, stroke=GREY, sw=2.5)])
    cx0, cx1 = X0 + HX + 22, X1 - 22
    cw = (cx1 - cx0 - 14) / 2
    for i, t in enumerate(["어디서 나누나", "어떤 클래스 · 속성으로 뽑나", "무엇을 같은 대상으로 보나", "어떤 지식을 사람이 보나"]):
        chip(f, cx0 + (i % 2) * (cw + 14), 16 + (i // 2) * 62, cw, t)

    def row_chips(items, y):
        x = cx0
        for t, w in items:
            chip(f, x, y, w, t)
            x += w + 12
    row_chips([("나눈다", 108), ("뽑는다", 108), ("잇는다", 108), ("넣는다", 108), ("어디서 왔는지 남긴다", 276)], 202)
    row_chips([("넣을 문서와 판본 고르기", 278), ("고른 지식 판정하기", 224), ("넣은 뒤 물어 확인하기", 262)], 332)
    f.add(arrow([(X0 + 56, 146), (X0 + 56, 174)], BLUE, sw=4, size=12))
    return f.fin(0, foot(f, "그 자리에서 해 주던 판단이 맨 위 줄의 기준이 된다", 400 + 26))


def n18():
    """18장: 왼쪽은 공유 폴더에 든 작동유 관리 지침 판본 셋(2.2판만 파란 테두리 — 지금 쓰라고 승인한 판), 오른쪽은 2.0판을 넣으면 ✕ ·
    2.2판을 넣는다 ✓. 2.1판에서는 화살표를 긋지 않는다."""
    f = Fig("카드_18_판본.svg")
    fx0, fx1, fy0, fy1 = 20, 450, 0, 372
    f.add([path(f"M {fx0},{fy0 + 34} L {fx0},{fy1 - 16} Q {fx0},{fy1} {fx0 + 16},{fy1} L {fx1 - 16},{fy1} Q {fx1},{fy1} {fx1},{fy1 - 16} "
                f"L {fx1},{fy0 + 50} Q {fx1},{fy0 + 34} {fx1 - 16},{fy0 + 34} L {fx0 + 176},{fy0 + 34} L {fx0 + 152},{fy0} "
                f"L {fx0 + 16},{fy0} Q {fx0},{fy0} {fx0},{fy0 + 16} Z", fill=LIGHT, stroke=NAVY, sw=3)])
    DX, DW, DH = (fx0 + fx1) / 2, 370, 70
    f.lab("공유 폴더", "작동유 관리 지침", DX, fy0 + 44, fx1 - fx0 - 60)
    ys = [150, 232, 314]
    for (t, d, hot), y in zip([("2.0판", "옛 판", False), ("2.1판", "옛 판", False), ("2.2판", "지금 쓰라고 승인한 판", True)], ys):
        hcard(f, DX, y, DW, DH, "manual", t, d, hot=hot)
    RX, RW, RH = 830, 500, 84
    tcard(f, RX, ys[0], RW, RH, "2.0판을 넣으면", "고치기 전의 옛 보충 조건이 들어간다")
    tcard(f, RX, ys[2], RW, RH, "2.2판을 넣는다", "지금 쓰는 보충 조건이 들어간다")
    for y, ok in ((ys[0], False), (ys[2], True)):
        f.add(arrow([(DX + DW / 2 + 8, y), (RX - RW / 2 - 8, y)], BLUE if ok else NAVY))
        f.add(check_badge(RX + RW / 2 + 36, y, 22) if ok else cross_badge(RX + RW / 2 + 36, y, 22))
    return f.fin(0, foot(f, "어느 문서를, 그 문서의 어느 판본을 넣을지는 사람이 고른다", fy1 + 30))


def _doc(x0, y0, x1, y1, lines_at, fill=WHITE, stroke=NAVY, sw=3, ear=22):
    """접힌 귀퉁이가 있는 문서와 그 안의 글 줄(lines_at: (y, 길이 비율, 굵게) 목록)."""
    o = [path(f"M {x0},{y0} L {x1 - ear},{y0} L {x1},{y0 + ear} L {x1},{y1} L {x0},{y1} Z", fill=fill, stroke=stroke, sw=sw),
         path(f"M {x1 - ear},{y0} L {x1 - ear},{y0 + ear} L {x1},{y0 + ear}", fill=PALE, stroke=stroke, sw=sw)]
    for y, L, bold in lines_at:
        o.append(line(x0 + 14, y, x0 + 14 + (x1 - x0 - 34) * L, y, stroke=NAVY if bold else GREY, sw=5 if bold else 4))
    return o


def n19():
    """19장: 위 줄은 지침 한 편을 통째로 AI에게 준 길(답의 뒤쪽 두 줄이 점선 — 빠진 조건, ✕), 아래 줄은 청크로 나눠
    조각마다 따로 준 길(✓). 맨 아래 한 줄은 RAG와 지식 그래프의 인제스천이 청크를 쓰는 데가 다르다는 것."""
    f = Fig("카드_19_청킹.svg")
    RC, RW = 120, 210
    y1c, y2c = 100, 300
    tcard(f, RC, y1c, RW, 70, "통째로 주면")
    tcard(f, RC, y2c, RW, 70, "청크로 나눠 주면", hot=True, strong=True)
    # 위 줄: 긴 문서 하나
    f.add(_doc(270, 30, 370, 170, [(52, 0.6, True), (68, 0.9, False), (84, 0.8, False), (104, 0.6, True), (120, 0.9, False),
                                   (136, 0.7, False), (154, 0.85, False)]))
    f.add(disc(470, y1c, 40, "ai"))
    f.add(arrow([(378, y1c), (424, y1c)], sw=4, size=12) + arrow([(516, y1c), (558, y1c)], sw=4, size=12))
    f.add([rect(566, 34, 240, 132, 14, fill=WHITE, stroke=NAVY, sw=3)])
    for k in range(3):
        f.add([rect(584, 48 + k * 22, 204, 14, 4, fill=GREY, stroke="none", sw=0)])
    for k in range(3, 5):
        f.add(dash_rect(584, 48 + k * 22, 204, 14, GREY, 2.5, 8, 6, r=4))
    f.add(cross_badge(850, y1c, 22))
    f.lab("뒤쪽 절의 조건이 빠져도", "답만 봐서는 모른다", 1030, y1c - (LH_T + LH_D) / 2 - 6, 300)
    # 아래 줄: 청크 셋
    cys = [y2c - 62, y2c, y2c + 62]
    for cy in cys:
        f.add(_doc(270, cy - 26, 370, cy + 26, [(cy - 8, 0.7, True), (cy + 8, 0.9, False)], ear=14))
        f.add(arrow([(378, cy), (428, y2c + (cy - y2c) * 0.3)], sw=4, size=12))
        f.add(arrow([(514, y2c + (cy - y2c) * 0.3), (560, cy)], sw=4, size=12))
        f.add([rect(566, cy - 24, 240, 48, 12, fill=WHITE, stroke=NAVY, sw=3), rect(584, cy - 7, 204, 14, 4, fill=GREY, stroke="none", sw=0)])
    f.add(disc(470, y2c, 40, "ai"))
    f.add(check_badge(850, y2c, 22))
    f.lab("청크마다 따로 뽑는다", "", 1030, y2c - LH_T / 2 - 6, 300)
    return f.fin(0, foot(f, "RAG는 청크를 쌓아 두고 찾아 읽고, 지식 그래프는 청크에서 지식을 뽑아 넣는다", cys[-1] + 26 + 34))


def n20():
    """20장: 나란한 두 판. 왼쪽(옅은 회색 판)은 길이로만 자른 길 — 한 문장이 종이 조각 둘로 갈려(사이 파란 점선이 자른 자리)
    조건 없는 조치가 뽑힌다(✕). 오른쪽(하늘색 판 · 파란 테두리)은 절 단위로 자른 길 — 3절이 머리 띠가 있는 종이 한 장이고,
    그 종이 아래 회색 칸에 문서 · 판본 · 절을 적어 두었다. 조건이 함께 뽑힌다(✓). 19장의 위아래 두 줄 꼴과 다르게 좌우 두 판이다."""
    f = Fig("카드_20_나누는자리.svg")
    BH, LX, RX, PW = 410, 305, 895, 400
    f.add(band_rect(0, BH, LIGHT, 20, 590, 26))
    f.add([rect(610, 0, 570, BH, 26, fill=PALE, stroke=BLUE, sw=4.5)])
    f.lab("길이로만 자르면", "", LX, 16, 400)
    f.lab("절 단위로 자르면", "", RX, 16, 400, strong=True)
    # 왼쪽: 한 문장이 갈린 종이 조각 둘
    x0, x1 = LX - PW / 2, LX + PW / 2
    f.add([rect(x0, 66, PW, 76, 8, fill=WHITE, stroke=NAVY, sw=3), rect(x0, 166, PW, 76, 8, fill=WHITE, stroke=NAVY, sw=3),
           line(x0 + 24, 85, x1 - 24, 85, stroke=GREY, sw=4), line(x0 + 24, 224, x0 + 24 + (PW - 48) * 0.6, 224, stroke=GREY, sw=4)])
    f.add(dash_line(x0 - 34, 154, x1 + 34, 154, BLUE, 3.5, 8, 6))
    f.lab("", "… 펌프를 멈춘 상태에서만", LX, 113 - LH_D / 2 - 4, PW - 60)
    f.lab("", "보충한다 …", LX, 195 - LH_D / 2 - 4, PW - 60)
    # 오른쪽: 절 하나가 종이 한 장, 아래 회색 칸은 그 청크에 적어 둔 자리
    x0, x1 = RX - PW / 2, RX + PW / 2
    f.add([rect(x0, 66, PW, 176, 8, fill=WHITE, stroke=NAVY, sw=3), rect(x0 + 1.5, 67.5, PW - 3, 42, 7, fill=LIGHT, stroke="none", sw=0),
           rect(x0 + 16, 182, PW - 32, 44, 8, fill=GREY, stroke="none", sw=0)])
    f.lab("", "**3절 작동유 보충**", RX, 88 - LH_D / 2 - 4, PW - 40)
    f.lab("", "펌프를 멈춘 상태에서만 보충한다", RX, 146 - LH_D / 2 - 4, PW - 40)
    f.lab("", "작동유 관리 지침 · 2.2판 · 3절", RX, 204 - LH_D / 2 - 4, PW - 50)
    # 뽑힌 지식
    RW, ry0, RH = 300, 298, 96
    for cx, d, ok in ((LX, "조건이 빠졌다", False), (RX, "안전 조건 / 펌프 정지", True)):
        f.add(arrow([(cx, 250), (cx, ry0 - 8)], sw=4, size=12))
        f.add([rect(cx - RW / 2, ry0, RW, RH, 18, fill=WHITE, stroke="none", sw=0)])
        f.lab("작동유 보충", d, cx, ry0 + RH / 2 - (LH_T + nlines(d) * LH_D) / 2 - 6, RW - 20)
        f.add(check_badge(cx + RW / 2 + 40, ry0 + RH / 2, 20) if ok else cross_badge(cx + RW / 2 + 40, ry0 + RH / 2, 20))
    return f.fin(0, foot(f, "청크마다 어느 문서 · 어느 판본 · 어느 절인지 적어 둔다", BH + 26))


def n21():
    """21장: 가로 띠 둘. 위 띠(옅은 회색)는 청크만 준 길 — 청크마다 클래스 이름이 다르게 뽑힌다(고장 / 문제점, ✕). 아래 띠(하늘색 ·
    파란 테두리)는 청크와 스키마를 한 묶음(흰 판)으로 준 길 — 같은 클래스 이름으로 뽑힌다(고장 유형, ✓). 테두리 상자 대신 띠 위에
    얹고, 판정의 한 줄도 띠 안에 둔다. 두 띠의 청크 · AI · 답 · 판정이 세로로 줄이 맞는다."""
    f = Fig("카드_21_추출.svg")
    LH_, AX, OX, OW, OH = 176, 590, 830, 250, 66
    lanes = [(0, "청크만 주면", [("고장", "오일 쿨러 냉각 불량"), ("문제점", "작동유 누설")], "클래스 이름이 / 청크마다 다르다", False),
             (196, "스키마도 주면", [("고장 유형", "오일 쿨러 냉각 불량"), ("고장 유형", "작동유 누설")], "같은 클래스로 / 뽑힌다", True)]
    for top, t, pairs, verdict, ok in lanes:
        cy = top + LH_ / 2
        f.add([rect(20, top, 1160, LH_, 26, fill=PALE, stroke=BLUE, sw=4.5)] if ok else band_rect(top, top + LH_, LIGHT, 20, 1180, 26))
        f.lab(t, "", 130, cy - LH_T / 2 - 6, 200, strong=ok)
        if ok:
            f.add([rect(244, top + 16, 244, LH_ - 32, 18, fill=WHITE, stroke="none", sw=0)])
        for dy in (-38, 38):
            f.add(_doc(262, cy + dy - 24, 352, cy + dy + 24, [(cy + dy - 7, 0.7, True), (cy + dy + 9, 0.9, False)], ear=14))
        if ok:
            f.add(disc(424, cy - 20, 32, "sheet"))
            f.lab("스키마", "", 424, cy + 22, 110)
            f.add(arrow([(498, cy), (AX - 48, cy)], sw=4, size=12))
        else:
            for dy in (-38, 38):
                f.add(arrow([(362, cy + dy), (AX - 48, cy + dy * 0.3)], sw=4, size=12))
        f.add(white_disc(AX, cy, 38, "ai"))
        for (a, b), dy in zip(pairs, (-39, 39)):
            f.add(arrow([(AX + 46, cy + dy * 0.3), (OX - OW / 2 - 8, cy + dy)], sw=4, size=12))
            f.add([rect(OX - OW / 2, cy + dy - OH / 2, OW, OH, 16, fill=WHITE, stroke="none", sw=0)])
            f.lab(a, b, OX, cy + dy - (LH_T + LH_D) / 2 - 6, OW - 16)
        f.add(check_badge(992, cy, 20) if ok else cross_badge(992, cy, 20))
        f.lab("", verdict, 1094, cy - LH_D - 2, 164)
    return f.fin(0, foot(f, "스키마가 무엇을 뽑을지 정하니, 쓸 절을 사람이 미리 고르지 않아도 된다", 196 + LH_ + 26))


def n22():
    """22장: 왼쪽은 문장으로 받은 답(말풍선 — 넣는 도구는 문장을 다시 읽어 조치 이름을 가려내야 한다, ✕), 오른쪽은 정한 칸대로 받은 답
    (파란 테두리 — 클래스 · 이름 · 안전 조건 · 근거 문장 · 청크 다섯 칸, ✓)."""
    f = Fig("카드_22_구조화출력.svg")
    LX = 290
    f.lab("문장으로 받으면", "", LX, 0, 400)
    bx0, bx1, by0, by1 = 50, 530, 50, 214
    f.add([path(f"M {bx0 + 20},{by0} L {bx1 - 20},{by0} Q {bx1},{by0} {bx1},{by0 + 20} L {bx1},{by1 - 20} Q {bx1},{by1} {bx1 - 20},{by1} "
                f"L {bx0 + 90},{by1} L {bx0 + 50},{by1 + 34} L {bx0 + 58},{by1} L {bx0 + 20},{by1} Q {bx0},{by1} {bx0},{by1 - 20} "
                f"L {bx0},{by0 + 20} Q {bx0},{by0} {bx0 + 20},{by0} Z", fill=WHITE, stroke=NAVY, sw=3)])
    f.lab("", "이 절에는 작동유를 보충할 때 펌프를 멈춰야 / 한다는 조건과, 보충 뒤 5분 동안 유면을 / 확인하는 단계가 나옵니다",
          (bx0 + bx1) / 2, (by0 + by1) / 2 - 3 * LH_D / 2 - 2, bx1 - bx0 - 30)
    f.add(cross_badge(110, 300, 20))
    f.lab("", "넣는 도구는 문장을 다시 읽어 / 조치 이름을 가려내야 한다", 330, 300 - LH_D - 2, 400)
    RX0, RX1 = 620, 1180
    f.lab("정해 둔 형식대로 받으면", "", (RX0 + RX1) / 2, 0, 400, strong=True)
    f.add(box(RX0, 44, RX1 - RX0, 304, True))
    keys = [("클래스", "조치 방법"), ("이름", "작동유 보충"), ("안전 조건", "펌프 정지"),
            ("근거 문장", "펌프를 멈춘 상태에서만 보충한다"), ("청크", "2.2판 · 3절")]
    KX0, KX1, VX1, RH = RX0 + 18, RX0 + 218, RX1 - 18, 50
    for i, (k, v) in enumerate(keys):
        y = 62 + i * (RH + 6)
        f.add([rect(KX0, y, KX1 - KX0, RH, 8, fill=GREY, stroke="none", sw=0),
               rect(KX1 + 8, y, VX1 - KX1 - 8, RH, 8, fill=WHITE, stroke=NAVY, sw=2.5)])
        f.lab("", k, (KX0 + KX1) / 2, y + RH / 2 - LH_D / 2 - 4, KX1 - KX0 - 8)
        f.lab("", v, (KX1 + 8 + VX1) / 2, y + RH / 2 - LH_D / 2 - 4, VX1 - KX1 - 20)
    return f.fin(0, foot(f, "넣을지 아직 정하지 않은 이 답을 지식 후보라 부른다", 348 + 30))


def n23():
    """23장: 맨 위 회색 칸 한 줄은 수십 편을 바로 다 돌린 길(어긋난 것을 다 돌린 뒤에야 알아 처음부터 다시 돌린다).
    가운데 줄은 먼저 돌린다 → 답안지로 채점한다(파란 테두리 — 판단을 가르는 걸음) → 맞으면 나머지 편으로 넓힌다.
    채점 칸 아래로 어긋나면 지시와 기준을 고치고, 회색 점선으로 먼저 돌린다에 돌아가 다시 돌린다(되도는 고리).
    19~22장의 「~면 ✕ / ~면 ✓」 두 줄 꼴이 이어지지 않게 고리 한 줄로 그린다."""
    f = Fig("카드_23_작은정답.svg")
    f.add([rect(60, 0, 1080, 54, 16, fill=LIGHT, stroke=GREY, sw=2.5)])
    f.lab("", "수십 편을 바로 다 돌리면, 어긋난 것을 다 돌린 뒤에야 알고 처음부터 다시 돌려야 한다", 600, 27 - LH_D / 2 - 4, 1040)
    ya, W, H = 150, 270, 84
    xs = (170, 560, 950)
    for x, (t, d, hot) in zip(xs, [("먼저 돌린다", "쿨러 조치 부분만", False), ("답안지로 채점한다", "사람이 확인을 마친 그 부분", True),
                                   ("나머지 편으로 넓힌다", "맞게 나온 뒤에", False)]):
        tcard(f, x, ya, W, H, t, d, hot=hot)
    f.add(arrow([(xs[0] + W / 2 + 8, ya), (xs[1] - W / 2 - 8, ya)], sw=4, size=12))
    f.add(arrow([(xs[1] + W / 2 + 8, ya), (xs[2] - W / 2 - 8, ya)], sw=4, size=12))
    f.lab("", "맞으면", (xs[1] + xs[2]) / 2, ya - LH_D - 18, 90)
    yb = 316
    tcard(f, xs[1], yb, W + 40, H, "지시와 기준을 고친다", "어긋난 곳을 보고")
    f.add(arrow([(xs[1], ya + H / 2 + 8), (xs[1], yb - H / 2 - 8)], sw=4, size=12))
    f.lab("", "어긋나면", xs[1] + 70, (ya + yb) / 2 - LH_D / 2 - 4, 110)
    f.add(dash_arrow([(xs[1] - (W + 40) / 2 - 8, yb), (xs[0], yb), (xs[0], ya + H / 2 + 10)], GREY, 3.5, 12))
    f.lab("", "다시 돌린다", (xs[0] + xs[1] - (W + 40) / 2) / 2 + 10, yb - LH_D - 18, 150)
    return f.fin(0, foot(f, "사람이 확인을 마친 쿨러 조치 부분이 답안지가 된다", yb + H / 2 + 32))


def n24():
    """24장: 왼쪽은 지식 그래프에 이미 있는 고장 유형 노드(쿨러 냉각 성능 상실)와 그 원인 · 조치 방법, 오른쪽은 작동유 관리 지침에서
    다른 이름(오일 쿨러 냉각 불량)으로 뽑힌 같은 고장 — 그대로 넣으면 새 노드가 생겨(파란 점선) 같은 고장이 노드 둘이 된다(✕)."""
    f = Fig("카드_24_이름갈림.svg")
    LX, RX, W, top, H = 250, 950, 320, 70, 176
    f.lab("지식 그래프에 이미 있는 것", "쿨러 매뉴얼에서 넣었다", LX, 0, 460)
    f.lab("작동유 관리 지침에서 뽑은 것", "온도 관리 절에 이 이름으로", RX, 0, 460)
    vnode(f, LX, top, W, H, "warn", "고장 유형", "쿨러 냉각 성능 상실")
    vnode(f, RX, top, W, H, "warn", "고장 유형", "오일 쿨러 냉각 불량", hot=True, dashed=True)
    cy = top + H + 64
    for x, t in ((LX - 95, "원인"), (LX + 95, "조치 방법")):
        f.add([line(x, top + H, x, cy - 26, sw=3)])
        tcard(f, x, cy, 160, 52, t)
    f.add(dash_line(RX, top + H, RX, cy - 26, BLUE, 3.5, 8, 6))
    f.add(dash_rect(RX - 80, cy - 26, 160, 52, BLUE, 3.5, 10, 7, r=16))
    f.lab("조치 방법", "", RX, cy - LH_T / 2 - 6, 150)
    mx = (LX + RX) / 2
    f.lab("", "같은 고장인데 / 노드가 둘로 갈라진다", mx, top + H / 2 - 82, 300)
    f.add(cross_badge(mx, top + H / 2 + 6, 24))
    return f.fin(0, foot(f, "글에는 어디에 어떤 이름이 나올지 정해 둔 열이 없다", cy + 26 + 32))


def n25():
    """25장: 왼쪽은 작동유 관리 지침에서 뽑은 이름이 적힌 종이 한 장(오일 쿨러 냉각 불량) → 가운데 AI가 말풍선으로 어느 노드인지
    제안 → 오른쪽 하늘색 판(지식 그래프)의 이미 있는 노드(쿨러 냉각 성능 상실)에 닿고, 그 노드 아래 파란 테두리 칸에 다른 이름으로
    붙는다. 아래 채운 판 둘은 기준을 정하는 사람과, 그래프에 없는 대상일 때(점선 빈 원 — 새 노드)."""
    f = Fig("카드_25_개체연결.svg")
    ry, AX = 110, 500
    f.add(_doc(20, ry - 62, 330, ry + 62, [], sw=3.5, ear=26))
    f.lab("오일 쿨러 냉각 불량", "작동유 관리 지침에서 / 뽑은 이름", 168, ry - (LH_T + 2 * LH_D) / 2 - 6, 270)
    f.add(disc(AX, ry, 44, "ai"))
    bx0, bx1, by0, by1, r = 340, 660, 196, 280, 20
    f.add([path(f"M {bx0 + r},{by0} L {AX - 14},{by0} L {AX},{by0 - 26} L {AX + 14},{by0} L {bx1 - r},{by0} Q {bx1},{by0} {bx1},{by0 + r} "
                f"L {bx1},{by1 - r} Q {bx1},{by1} {bx1 - r},{by1} L {bx0 + r},{by1} Q {bx0},{by1} {bx0},{by1 - r} "
                f"L {bx0},{by0 + r} Q {bx0},{by0} {bx0 + r},{by0} Z", fill=WHITE, stroke=NAVY, sw=3)])
    f.lab("", "이름 · 다른 이름 · 식별자로 / 어느 노드인지 제안한다", AX, (by0 + by1) / 2 - LH_D - 2, bx1 - bx0 - 30)
    PX0, PX1, PY1, NX, NW = 720, 1180, 310, 970, 320
    f.add(band_rect(0, PY1, PALE, PX0, PX1, 26) + white_disc(PX0 + 42, 42, 24, "graph"))
    top, NH, nr = 22, 168, 36
    f.add([rect(NX - NW / 2, top, NW, NH, 22, fill=WHITE, stroke="none", sw=0)] + disc(NX, top + 12 + nr, nr, "warn"))
    f.lab("", "**고장 유형**", NX, top + 12 + 2 * nr + 7, NW - 24)
    f.lab("쿨러 냉각 성능 상실", "", NX, top + 12 + 2 * nr + 35, NW - 20)
    f.add([line(NX, top + NH, NX, top + NH + 24, stroke=BLUE, sw=4)])
    ay0, AH = top + NH + 24, 76
    f.add([rect(NX - NW / 2, ay0, NW, AH, 20, fill=WHITE, stroke=BLUE, sw=5)])
    f.lab("다른 이름", "오일 쿨러 냉각 불량", NX, ay0 + AH / 2 - (LH_T + LH_D) / 2 - 6, NW - 20)
    f.add(arrow([(338, ry), (AX - 52, ry)], BLUE) + arrow([(AX + 52, ry), (NX - NW / 2 - 8, ry)], BLUE))
    B0, B1 = 340, 424
    by = (B0 + B1) / 2
    f.add(band_rect(B0, B1, LIGHT, 20, 600, 24) + white_disc(68, by, 30, "person"))
    f.lab("같은 대상으로 볼 기준", "온톨로지를 맡은 사람이 정한다", (106 + 600) / 2, by - (LH_T + LH_D) / 2 - 6, 470)
    f.add(band_rect(B0, B1, LIGHT, 620, 1180, 24) + [circle(668, by, 28, fill=WHITE, stroke="none", sw=0)] + dash_rect(668 - 28, by - 28, 56, 56, NAVY, 3, 9, 7, r=28))
    f.lab("그래프에 없는 대상이면", "새 식별자를 정한다", (706 + 1180) / 2, by - (LH_T + LH_D) / 2 - 6, 450)
    return f.fin(0, B1)


def n26():
    """26장: 왼쪽 AI(다음 말을 확률로 골라 이어 쓴다) → 가운데 칸이 반듯한 답(구조화 출력이 지켜 주는 것) → 오른쪽 두 갈래:
    원문과 맞는 답(✓)과 그럴듯하지만 원문과 어긋난 답(파란 칸 — 환각, ✕)."""
    f = Fig("카드_26_환각.svg")
    f.add(disc(140, 140, 56, "ai"))
    f.lab("", "다음 말을 확률로 / 골라 이어 쓴다", 140, 212, 240)
    fx0, fx1, fy0, fy1 = 320, 620, 40, 250
    f.add([rect(fx0, fy0, fx1 - fx0, fy1 - fy0, 18, fill=WHITE, stroke=NAVY, sw=3)])
    for k in range(4):
        y = fy0 + 22 + k * 46
        f.add([rect(fx0 + 18, y, 90, 30, 6, fill=GREY, stroke="none", sw=0), rect(fx0 + 118, y, fx1 - fx0 - 136, 30, 6, fill=WHITE, stroke=NAVY, sw=2.5),
               line(fx0 + 132, y + 15, fx1 - 40, y + 15, stroke=GREY, sw=4)])
    f.lab("형식이 맞는 답", "구조화 출력이 지켜 주는 것", (fx0 + fx1) / 2, fy1 + 16, 340)
    f.add(arrow([(204, 140), (fx0 - 10, 140)], sw=4, size=12))
    OX, OW = 900, 400
    ok_y, bad_y = 80, 230
    tcard(f, OX, ok_y, OW, 80, "원문과 맞는 답")
    tcard(f, OX, bad_y, OW, 104, "**환각**(Hallucination)", "그럴듯하지만 원문이나 / 사실과 어긋난 답", hot=True)
    f.add(arrow([(fx1 + 10, 130), (OX - OW / 2 - 8, ok_y)], sw=4, size=12) + arrow([(fx1 + 10, 160), (OX - OW / 2 - 8, bad_y)], sw=4, size=12))
    f.add(check_badge(OX + OW / 2 + 36, ok_y, 22) + cross_badge(OX + OW / 2 + 36, bad_y, 22))
    return f.fin(0, foot(f, "맞는지는 원문과 견주어 봐야 안다", bad_y + 52 + 76))


def n28():
    """28장: 위 줄은 종이에 적힌 근거 문장과 거기서 뽑힌 지식 후보 — 글자로는 맞는다(✓). 가운데 옅은 띠는 유압 설비의 필터 여럿 가운데 둘
    (흡입 스트레이너 · 주유구 필터, 큰 아이콘)이고, 지식 후보에서 흡입 스트레이너로 점선이 내려온다. 아래는 유압 설비를 다뤄 본 사람 —
    보충하는 작동유는 주유구 필터로 거른다는 것을 알아 주유구 필터로 고쳐 잇는다(파란 테두리 · 파란 화살표).
    펌프 이름은 4회차 VS Code 실습 2의 「주 펌프」 잇기와 거꾸로 읽히지 않게 쓰지 않는다."""
    f = Fig("카드_28_검토누가.svg")
    AH = 104
    f.add(_doc(30, 0, 500, AH, [], sw=3.5, ear=26))
    f.lab("근거 문장", "보충하는 작동유는 필터를 거쳐 넣는다 / 작동유 관리 지침 · 2.2판 · 3절", 258, AH / 2 - (LH_T + 2 * LH_D) / 2 - 6, 430)
    f.add(check_badge(548, AH / 2, 20))
    tcard(f, 836, AH / 2, 480, AH, "지식 후보 · 작동유 보충", "필터 · 흡입 스트레이너")
    L0, L1 = 148, 264
    ly = (L0 + L1) / 2
    f.add(band_rect(L0, L1, LIGHT, 20, 1180, 26))
    f.lab("유압 설비의 필터는 여럿", "", 280, ly - LH_T / 2 - 6, 400)
    f.add([rect(556, ly - 40, 326, 80, 40, fill=WHITE, stroke="none", sw=0)] + card_icon("sieve", 604, ly + 2, 30 / 62))
    f.lab("흡입 스트레이너", "펌프가 빨아들이는 입구", 758, ly - (LH_T + LH_D) / 2 - 6, 206)
    f.add([rect(904, ly - 40, 262, 80, 40, fill=WHITE, stroke=BLUE, sw=5)] + card_icon("sieve", 950, ly + 2, 30 / 62))
    f.lab("주유구 필터", "작동유를 붓는 입구", 1072, ly - (LH_T + LH_D) / 2 - 6, 176)
    f.add(dash_arrow([(719, AH + 8), (719, ly - 48)], NAVY, 3.5, 12))
    P0, P1, FX = 318, 404, 1035
    py = (P0 + P1) / 2
    f.add([rect(480, P0, 610, P1 - P0, 43, fill=PALE, stroke=BLUE, sw=5)] + white_disc(FX, py, 32, "person"))
    f.lab("유압 설비를 다뤄 본 사람", "보충하는 작동유는 주유구 필터로 거른다", 740, py - (LH_T + LH_D) / 2 - 6, 440)
    f.add(arrow([(FX, P0 - 8), (FX, ly + 50)], BLUE, sw=4.5, size=14))
    return f.fin(0, foot(f, "근거 문장이 함께 붙어 있어, 매뉴얼을 처음부터 뒤지지 않고 견줄 수 있다", P1 + 28))


def n29():
    """29장: 왼쪽 큰 원판은 매뉴얼 수십 편에서 뽑은 지식 후보. 가운데 하늘색 판이 체다 — 체 아이콘과, 사람이 볼 지식 후보를 거르는 기준 셋
    (흰 칸). 체에 걸린 것은 오른쪽 사람에게 가고, 걸리지 않은 것은 아래로 빠져 채택한 것으로 넣는 단계로 간다."""
    f = Fig("카드_29_볼줄고르기.svg")
    cy = 150
    f.add(disc(106, cy - 22, 58, "stack"))
    f.lab("지식 후보", "", 106, cy + 44, 200)
    f.lab("", "매뉴얼 수십 편에서", 106, cy + 76, 200)
    PX0, PX1, PB = 240, 840, 316
    f.add(band_rect(0, PB, PALE, PX0, PX1, 26) + white_disc(PX0 + 70, cy + 8, 46, "sieve"))
    conds = [("도구가 넣을 수 없다고 알렸다", "근거 문장이 청크에 없다 / 이을 노드가 여럿이거나 없다", 16, 100),
             ("근거 문장과 어긋난 말", "「않는다」 · 숫자 · 단위", 128, 80),
             ("나머지에서 무작위로 몇 개", "기준이 놓친 잘못이 있는지 알려 준다", 220, 80)]
    RX0, RX1 = PX0 + 138, PX1 - 18
    for t, d, top, h in conds:
        f.add([rect(RX0, top, RX1 - RX0, h, 18, fill=WHITE, stroke="none", sw=0)])
        f.lab(t, d, (RX0 + RX1) / 2, top + h / 2 - (LH_T + nlines(d) * LH_D) / 2 - 6, RX1 - RX0 - 20)
    f.add(arrow([(176, cy), (PX0 - 10, cy)]))
    f.add(arrow([(PX1 + 10, cy), (926, cy)]))
    f.add(disc(1040, cy - 22, 58, "person"))
    f.lab("사람이 본다", "고른 지식 후보만", 1040, cy + 44, 220)
    sy0, sy1 = 372, 430
    f.add(arrow([((PX0 + PX1) / 2, PB + 8), ((PX0 + PX1) / 2, sy0 - 8)], GREY, 4, 13))
    f.add([rect(PX0, sy0, PX1 - PX0, sy1 - sy0, 18, fill=LIGHT, stroke="none", sw=0)])
    f.lab("", "무작위로 본 것이 맞으면, 고르지 않은 것은 채택으로 넣는다", (PX0 + PX1) / 2, (sy0 + sy1) / 2 - LH_D / 2 - 4, PX1 - PX0 - 20)
    return f.fin(0, sy1)


def n30():
    """30장: 왼쪽 큰 원판의 사람이 고른 지식 후보를 원문과 견주고, 오른쪽에 판정 넷이 채운 판으로 놓인다(2 × 2). 넣는 것은 채택 · 수정뿐이라
    윗줄 두 판만 하늘색이고, 아랫줄 제외 · 보류는 옅은 회색. 판마다 왼쪽에 흰 원판의 표시(✓ · 연필 · ✕ · 점 셋). 사람에게서 아래로 내려가는
    회색 점선은 틀린 것이 많을 때 추출로 돌려보내는 길."""
    f = Fig("카드_30_판정.svg")
    px, py = 118, 108
    f.add(disc(px, py, 58, "person"))
    f.lab("고른 지식 후보를", "원문과 견준다", px, py + 66, 220)
    W, H, xs, ys = 390, 112, (585, 990), (60, 186)
    cells = [("채택", "맞으면 그대로 넣는다", True), ("수정", "원문의 뜻대로 고쳐 넣는다 / 필터를 주유구 필터로 잇는다", True),
             ("제외", "원문에 없으면 넣지 않는다", False), ("보류", "원문만으로 정할 수 없으면 / 문서를 쓴 쪽에 묻는다", False)]
    for k, (t, d, put) in enumerate(cells):
        x, y = xs[k % 2], ys[k // 2]
        x0 = x - W / 2
        f.add(band_rect(y - H / 2, y + H / 2, PALE if put else LIGHT, x0, x + W / 2, 24))
        mx, my = x0 + 50, y
        f.add([circle(mx, my, 27, fill=WHITE, stroke=NAVY, sw=3.5)])
        if k == 0:
            f.add([path(f"M {mx - 11},{my + 1} L {mx - 3},{my + 9} L {mx + 12},{my - 9}", stroke=NAVY, sw=5)])
        elif k == 1:
            f.add([line(mx - 9, my + 9, mx + 9, my - 9, stroke=NAVY, sw=8), line(mx - 7, my + 7, mx + 9, my - 9, stroke=SKY, sw=3.5),
                   poly([(mx - 15, my + 15), (mx - 13, my + 5), (mx - 5, my + 13)], fill=NAVY)])
        elif k == 2:
            f.add([line(mx - 10, my - 10, mx + 10, my + 10, stroke=NAVY, sw=5), line(mx + 10, my - 10, mx - 10, my + 10, stroke=NAVY, sw=5)])
        else:
            f.add([circle(mx + dx, my, 3.5, fill=NAVY, stroke=NAVY, sw=1) for dx in (-11, 0, 11)])
        f.lab(t, d, x0 + 90 + (W - 100) / 2, y - (LH_T + nlines(d) * LH_D) / 2 - 6, W - 100)
    gy = (ys[0] + ys[1]) / 2
    f.add(arrow([(px + 72, py), (xs[0] - W / 2 - 14, py)]))
    sy, SH, SX, SWd = 312, 78, 788, 560
    tcard(f, SX, sy, SWd, SH, "추출로 돌려보낸다", "틀린 것이 많으면 지시를 고쳐 다시 뽑는다")
    f.add(dash_arrow([(px, py + 136), (px, sy), (SX - SWd / 2 - 8, sy)], GREY, 3.5, 12))
    return f.fin(0, foot(f, "넣는 것은 채택하거나 수정한 지식 후보뿐이다", sy + SH / 2 + 28))


def n31():
    """31장: 왼쪽 세 문서의 청크에서 뽑은 같은 고장 유형(같은 식별자에 이었다) → 가운데 넣기 전 검증 → 오른쪽 두 길:
    넣을 때마다 새로 만들면 노드 셋(✕), MERGE로 넣으면 노드 하나(파란 칸, ✓)."""
    f = Fig("카드_31_적재.svg")
    SX, SW_, SH = 170, 300, 72
    ys = [70, 160, 250]
    for (t, k, nm), y in zip([("작동유 관리 지침", "manual", "오일 쿨러 냉각 불량"), ("쿨러 매뉴얼", "manual", "쿨러 냉각 성능 상실"),
                              ("정비 기록", "log", "쿨러 냉각 성능 상실")], ys):
        hcard(f, SX, y, SW_, SH, k, t, nm)
    CX, CW, CH = 500, 220, 130
    tcard(f, CX, 160, CW, CH, "넣기 전 검증", "채택 · 수정한 것만 / 스키마에 맞는지")
    for y in ys:
        f.add(arrow([(SX + SW_ / 2 + 8, y), (CX - CW / 2 - 8, 160 + (y - 160) * 0.4)], sw=4, size=12))
    WX, WW = 790, 250
    tcard(f, WX, 80, WW, 84, "넣을 때마다", "새로 만들면")
    tcard(f, WX, 240, WW, 84, "MERGE로 넣으면", "있는 노드를 쓴다", hot=True, strong=True)
    for y in (80, 240):
        f.add(arrow([(CX + CW / 2 + 8, 160 + (y - 160) * 0.4), (WX - WW / 2 - 8, y)], sw=4, size=12))
    for k, x in enumerate((975, 1040, 1105)):
        f.add([circle(x, 80, 26, fill=PALE, stroke=NAVY, sw=3)] + card_icon("warn", x, 80, 0.32))
    f.add(arrow([(WX + WW / 2 + 6, 80), (975 - 28 - 4, 80)], sw=3.5, size=10))
    f.lab("", "노드 셋", 1040, 118, 200)
    f.add([circle(1040, 240, 40, fill=PALE, stroke=BLUE, sw=5)] + card_icon("warn", 1040, 240, 0.5))
    f.add(arrow([(WX + WW / 2 + 6, 240), (1040 - 42 - 6, 240)], BLUE, sw=4, size=12))
    f.lab("", "노드 하나", 1040, 292, 200)
    f.add(cross_badge(1165, 80, 16) + check_badge(1140, 240, 18))
    return f.fin(0, foot(f, "개체 연결로 같은 식별자에 이어 두어야 MERGE가 같은 대상을 알아본다", 320 + 30))


def n32():
    """32장: 위 줄은 말풍선의 역량 질문 → 큰 지식 그래프 원판 → 점선 칸 「답이 비었다」와 ✕. 그 아래 원문 종이 한 장에서 추출이 빠뜨린 문장이
    하늘색으로 짚여 있다(원문에서 찾는다). 맨 아래 채운 판 둘은 검토와 역량 질문으로 확인이 저마다 잡는 것(같은 무게)."""
    f = Fig("카드_32_역량질문.svg")
    qy = 62
    f.add([rect(30, qy - 46, 350, 92, 24, fill=WHITE, stroke=NAVY, sw=3.5),
           path(f"M 380,{qy - 12} L 404,{qy} L 380,{qy + 12}", fill=WHITE, stroke=NAVY, sw=3.5), line(380, qy - 9, 380, qy + 9, stroke=WHITE, sw=5)])
    f.lab("역량 질문", "작동유는 어디까지 채우나", 205, qy - (LH_T + LH_D) / 2 - 6, 320)
    GX = 560
    f.add(arrow([(418, qy), (GX - 76, qy)]) + disc(GX, qy, 62, "graph"))
    f.lab("지식 그래프", "", GX, qy + 68, 200)
    EX, EW = 850, 270
    f.add(arrow([(GX + 76, qy), (EX - EW / 2 - 10, qy)]))
    f.add(dash_rect(EX - EW / 2, qy - 36, EW, 72, NAVY, 3.5, 12, 9, r=36) + cross_badge(EX + EW / 2 + 36, qy, 20))
    f.lab("답이 비었다", "", EX, qy - LH_T / 2 - 6, EW - 30)
    D0, D1, DX0, DX1 = 196, 304, 250, 1010
    f.add(arrow([(EX, qy + 46), (EX, D0 - 8)], sw=4, size=13))
    f.lab("", "원문에서 찾는다", EX + 112, 138, 190)
    f.add(_doc(DX0, D0, DX1, D1, [], sw=3.5, ear=26))
    f.add([rect(DX0 + 18, D0 + 16, DX1 - DX0 - 60, D1 - D0 - 32, 12, fill=PALE, stroke="none", sw=0)])
    f.lab("보충은 탱크의 상한선을 넘지 않게 한다", "원문 3절에 있는데 추출이 빠뜨린 문장", (DX0 + DX1) / 2 - 12, (D0 + D1) / 2 - (LH_T + LH_D) / 2 - 6, 620, strong=False)
    C0, C1 = 330, 408
    for x, t, d in ((335, "검토", "뽑힌 지식 후보에서 틀린 것을 잡는다"), (865, "역량 질문으로 확인", "넣은 뒤 빠진 것을 잡는다")):
        f.add(band_rect(C0, C1, LIGHT, x - 250, x + 250, 24))
        f.lab(t, d, x, (C0 + C1) / 2 - (LH_T + LH_D) / 2 - 6, 480)
    return f.fin(0, foot(f, "답이 비면 원문에서 그 문장을 찾고, 어느 단계까지 왔는지 따라간다", C1 + 24))


def n33():
    """33장: 매뉴얼 한 편이 거치는 일곱 단계를 위에서 아래로 놓되, 맡는 쪽에 따라 두 띠로 가른다 — 왼쪽 하늘색 띠는 편마다 사람이 하는 셋,
    가운데 옅은 회색 띠는 편마다 도구와 AI가 하는 넷. 오른쪽은 사람이 한 번 정해 두는 기준 넷과, 그 기준이 쓰이는 단계로 가는 점선."""
    f = Fig("카드_33_단원2지도.svg")
    AX0, AX1, BX0, BX1, CX0, CX1 = 44, 384, 404, 744, 850, 1180
    f.lab("매뉴얼 한 편이 거치는 단계", "", (AX0 + BX1) / 2, 0, 460)
    f.lab("한 번 정해 두는 기준", "사람이 정한다", (CX0 + CX1) / 2, 0, 320)
    BY0, top, H, P = 42, 106, 38, 46
    ys = [top + i * P for i in range(7)]
    BY1 = ys[-1] + H + 14
    f.add(band_rect(BY0, BY1, PALE, AX0, AX1, 22) + band_rect(BY0, BY1, LIGHT, BX0, BX1, 22))
    for x0, x1, kind, t in ((AX0, AX1, "person", "편마다 사람이 한다"), (BX0, BX1, "ai", "편마다 도구와 AI가 한다")):
        f.add([circle(x0 + 40, BY0 + 32, 19, fill=WHITE, stroke="none", sw=0)] + card_icon(kind, x0 + 40, BY0 + 32, 19 / 62))
        f.lab(t, "", (x0 + x1) / 2 + 26, BY0 + 32 - LH_T / 2 - 5, x1 - x0 - 44)
    f.add(arrow([(16, ys[0] + 4), (16, ys[-1] + H - 2)], NAVY, 4, 13))
    stages = [("원천 고르기", True), ("청킹", False), ("추출", False), ("개체 연결", False), ("검토", True), ("적재", False),
              ("역량 질문으로 확인", True)]
    right = {}
    for (t, human), y in zip(stages, ys):
        x0, x1 = (AX0 + 20, AX1 - 20) if human else (BX0 + 20, BX1 - 20)
        f.add([rect(x0, y, x1 - x0, H, 14, fill=WHITE, stroke=BLUE if human else NAVY, sw=4 if human else 3)])
        f.lab(t, "", (x0 + x1) / 2, y + H / 2 - LH_T / 2 - 5, x1 - x0 - 20)
        right[t] = x1
    for i, t in [(1, "나누는 자리"), (2, "클래스 · 속성의 의미"), (3, "같은 대상 기준"), (4, "사람이 볼 조건")]:
        y = ys[i]
        f.add([rect(CX0, y, CX1 - CX0, H, 10, fill=GREY, stroke="none", sw=0)])
        f.lab(t, "", (CX0 + CX1) / 2, y + H / 2 - LH_T / 2 - 5, CX1 - CX0 - 20)
        f.add(dash_arrow([(CX0 - 8, y + H / 2), (right[stages[i][0]] + 10, y + H / 2)], NAVY, 3, 10))
    return f.fin(0, foot(f, "문서가 늘수록 편마다 사람 몫이 쌓이니, 볼 지식 후보를 골라 그 몫을 줄인다", BY1 + 22))


def n41():
    """41장: 왼쪽은 종이 한 장(작동유 관리 지침 2.3판)이고 그 안의 파란 칸이 바뀐 3절(확인 5분 → 10분 — 판단을 가르는 값)이다.
    종이 아래 회색 점선 칸은 청킹 도구에만 남은 기록(문서 쪽에 머물렀다). 종이에서 가운데 지식 그래프 판으로 가는 점선이 ✕로 끊겼다 —
    판 안의 같은 꼴 노드 넷은 어디서 왔는지 이어져 있지 않다. 오른쪽은 남는 두 길. 화면의 ✕는 끊긴 자리 하나뿐이다."""
    f = Fig("카드_41_새판본.svg")
    LX0, LX1, PB = 20, 350, 226
    LX = (LX0 + LX1) / 2
    f.add(_doc(LX0, 0, LX1, PB, [], sw=3.5, ear=28))
    f.lab("작동유 관리 지침", "2.3판이 나왔다", LX - 6, 16, LX1 - LX0 - 70)
    sy0, SH = 104, 100
    f.add([rect(LX0 + 16, sy0, LX1 - LX0 - 32, SH, 16, fill=PALE, stroke=BLUE, sw=5)])
    f.lab("3절이 바뀌었다", "보충한 뒤 유면 확인 5분 → 10분", LX, sy0 + SH / 2 - (LH_T + LH_D) / 2 - 6, LX1 - LX0 - 52)
    GB = 340
    f.add([line(LX, PB, LX, GB - 76, stroke=GREY, sw=3)])
    f.add(dash_rect(LX0, GB - 76, LX1 - LX0, 76, GREY, 3, 10, 7, r=16))
    f.lab("", "청크마다 적은 문서 · 판본 · 절이 / 청킹 도구에만 남으면", LX, GB - 38 - LH_D - 2, LX1 - LX0 - 20)
    GX0, GX1 = 470, 790
    GX = (GX0 + GX1) / 2
    f.add(band_rect(0, GB, LIGHT, GX0, GX1, 26))
    f.lab("지식 그래프", "", GX, 16, 280)
    for x, y in ((GX - 62, 112), (GX + 62, 112), (GX - 62, 198), (GX + 62, 198)):
        f.add(white_disc(x, y, 32, "sop"))
    f.lab("", "어느 노드가 3절에서 / 왔는지 모른다", GX, 284 - LH_D - 2, 290)
    my = sy0 + SH / 2
    f.add(dash_arrow([(LX1 + 10, my), (GX0 - 10, my)]) + cross_badge((LX1 + GX0) / 2 - 4, my, 17))
    RX, RW, RH = 1015, 330, 88
    for y, t, d in ((GB / 2 - 68, "다 지우고 다시 넣는다", "바뀌지 않은 절까지 다시 판정한다"), (GB / 2 + 68, "옛 판의 지식으로 판단한다", "5분만 확인하고 끝낸다")):
        tcard(f, RX, y, RW, RH, t, d)
        f.add(arrow([(GX1 + 10, GB / 2 + (y - GB / 2) * 0.25), (RX - RW / 2 - 8, y)], sw=4, size=12))
    return f.fin(0, foot(f, "표라면 바뀐 행의 설비 코드로 노드를 찾지만, 매뉴얼 문장에는 고칠 노드의 식별자가 없다", GB + 28))


def n42():
    """42장: 왼쪽 지식 하나(조치 방법 · 작동유 보충)에 출처가 이어져 있다(파란 칸 — 어디서 · 어떻게 · 누가 언제). 출처를 따라
    오른쪽 원천의 문서(작동유 관리 지침 2.2판 · 3절)까지 거꾸로 간다(점선)."""
    f = Fig("카드_42_출처.svg")
    NX = 150
    vnode(f, NX, 60, 240, 200, "sop", "조치 방법", "작동유 보충")
    PX0, PX1, PY0 = 285, 830, 20
    rows = [("어디서", "작동유 관리 지침 · 2.2판 · 3절"), ("어떻게", "근거 문장과 함께 뽑아 노드에 이었다"), ("누가 · 언제", "검토해 넣은 사람과 때")]
    RH, G = 58, 14
    PY1 = PY0 + 70 + len(rows) * (RH + G) + 6
    f.add([rect(PX0, PY0, PX1 - PX0, PY1 - PY0, 22, fill=PALE, stroke=BLUE, sw=5)])
    f.lab("**출처**(Provenance)", "", (PX0 + PX1) / 2, PY0 + 16, 400)
    for k, (t, d) in enumerate(rows):
        y = PY0 + 70 + k * (RH + G)
        vw = PX1 - PX0 - 182
        f.add([rect(PX0 + 20, y, 130, RH, 10, fill=GREY, stroke="none", sw=0), rect(PX0 + 162, y, vw, RH, 10, fill=WHITE, stroke=NAVY, sw=2.5)])
        f.lab("", t, PX0 + 85, y + RH / 2 - LH_D / 2 - 4, 124)
        f.lab("", d, PX0 + 162 + vw / 2, y + RH / 2 - LH_D / 2 - 4, vw - 16)
    f.add([line(NX + 120, 160, PX0, 160, sw=3)])
    DX, DW = 1080, 220
    f.add(box(DX - DW / 2, 60, DW, 200) + disc(DX, 112, 36, "manual"))
    f.lab("작동유 관리 지침", "2.2판 · 3절", DX, 160, DW - 20)
    f.add(dash_arrow([(PX1 + 10, 160), (DX - DW / 2 - 10, 160)], NAVY, 3.5, 12))
    f.lab("", "되짚어 간다", (PX1 + DX - DW / 2) / 2, 160 - 46, 130)
    return f.fin(0, foot(f, "출처가 지식에 이어져 있으면, 지식에서 원천의 문서까지 거꾸로 따라갈 수 있다", PY1 + 34))


def n43():
    """43장: 위에 매뉴얼을 넣는 단계 여섯을 한 줄의 선 위 원으로 놓고(원천 고르기 → … → 적재), 단계마다 아래로 내려온 화살표가
    넓은 하늘색 판(출처)에 닿는다. 판 안에는 단계마다 남기는 기록이 흰 칸으로 나란히 들어 있고, 그 아래 이 장의 답 — 출처는
    단계마다 남긴 기록이 지식 하나에 이어져 모인 것."""
    f = Fig("카드_43_단계마다기록.svg")
    stages = [("원천 고르기", "문서 · 판본"), ("청킹", "어느 문서의 / 어느 절인지"), ("추출", "근거 문장과 / 언제 어떤 AI로"),
              ("개체 연결", "어느 노드에 / 어떤 이름으로"), ("검토", "누가 · 언제 / 무슨 판정"), ("적재", "넣은 때")]
    xs = [125 + k * 190 for k in range(6)]
    ty, B0, B1, W = 72, 136, 330, 168
    f.add([line(xs[0], ty, xs[-1], ty, stroke=NAVY, sw=4)])
    f.add([rect(30, B0, 1140, B1 - B0, 26, fill=PALE, stroke=BLUE, sw=5)])
    for x, (t, d) in zip(xs, stages):
        f.add([circle(x, ty, 15, fill=WHITE, stroke=NAVY, sw=4)])
        f.lab(t, "", x, 0, W)
        f.add(arrow([(x, ty + 22), (x, B0 + 14)], sw=3.5, size=11))
        f.add([rect(x - W / 2, B0 + 20, W, 76, 14, fill=WHITE, stroke="none", sw=0)])
        f.lab("", d, x, B0 + 58 - nlines(d) * LH_D / 2 - 4, W - 14)
    f.lab("**출처**", "단계마다 남긴 기록이 지식 하나에 이어져 모인 것", 600, B0 + 116, 800)
    return f.fin(0, foot(f, "한 단계라도 기록을 버리거나 따로 떼어 두면, 지식이 거쳐 온 길이 그 자리에서 끊긴다", B1 + 28))


def n44():
    """44장: 고친 판본이 나오면 하는 여섯 걸음을 채운 타일 여섯으로 두 줄에 놓는다. 두 줄 모두 왼쪽에서 오른쪽으로 읽고, 위 줄 끝에서
    아래 줄 첫 타일로 꺾은 화살표가 넘어간다. 출처로 그 절의 지식을 고르는 타일만 하늘색 · 파란 테두리(이 단원의 답)."""
    f = Fig("카드_44_바뀐절만.svg")
    W, H = 330, 104
    xs = (195, 600, 1005)
    ya, yb = 52, 226
    rows = [(ya, [("새 판본을 따로 둔다", "2.2판을 덮어쓰지 않는다", False), ("절마다 견준다", "3절: 확인 5분 → 10분", False),
                  ("그 절에서 온 지식을 고른다", "출처로 찾는다", True)]),
            (yb, [("그 절만 다시 거친다", "청킹부터 적재까지", False), ("골라 둔 옛 지식을 정리한다", "지울지 · 남길지를 까닭을 따져", False),
                  ("역량 질문으로 확인한다", "몇 분 확인하는지 다시 묻는다", False)])]
    for y, items in rows:
        for x, (t, d, hot) in zip(xs, items):
            f.add([rect(x - W / 2, y - H / 2, W, H, 22, fill=PALE if hot else LIGHT, stroke=BLUE if hot else "none", sw=5 if hot else 0)])
            f.lab(t, d, x, y - (LH_T + LH_D) / 2 - 6, W - 16)
        for a, b in zip(xs, xs[1:]):
            f.add(arrow([(a + W / 2 + 14, y), (b - W / 2 - 14, y)], sw=6, size=20))
    my = (ya + yb) / 2
    f.add(arrow([(xs[2], ya + H / 2 + 8), (xs[2], my), (xs[0], my), (xs[0], yb - H / 2 - 8)], sw=4, size=14))
    return f.fin(0, foot(f, "바뀌지 않은 절은 다시 거치지 않는다", yb + H / 2 + 34))


def n45():
    """45장: 맨 위 회차의 물음. 왼쪽은 두 번째 매뉴얼에서 막혔던 일 넷(16장의 오른쪽 칸), 오른쪽은 그 일이 이제 어떻게 풀리나 넷.
    같은 무게라 강조하지 않는다."""
    f = Fig("카드_45_회차답.svg")
    f.lab("공장의 매뉴얼 수십 편은 어떻게 지식 그래프에 넣나", "", 600, 0, 1000, strong=True)
    LX, LW, RX, RW, H = 250, 440, 855, 610, 62
    f.lab("", "두 번째 매뉴얼에서 막혔던 일", LX, 60, LW)
    f.lab("", "이제는 이렇게 한다", RX, 60, RW)
    pairs = [("쓸 절을 또 골라야 한다", "스키마에 맞는 지식을 뽑게 해 쓸 절을 미리 고르지 않는다"),
             ("본보기에 없는 문장은 둘 곳을 가리기 어렵다", "스키마에 의미를 적어 주고 형식대로 받는다"),
             ("같은 고장의 다른 이름을 맞출 기준이 없다", "같은 대상 기준대로 이미 있는 노드에 잇는다"),
             ("어느 판의 어느 절에서 옮겼는지 남지 않았다", "출처를 남겨 고친 판본은 바뀐 절만 다시 넣는다")]
    for k, (a, b) in enumerate(pairs):
        y = 130 + k * (H + 16)
        f.add([rect(LX - LW / 2, y - H / 2, LW, H, 16, fill=LIGHT, stroke=GREY, sw=2.5)])
        f.lab("", a, LX, y - LH_D / 2 - 4, LW - 20)
        tcard(f, RX, y, RW, H, b)
        f.add(arrow([(LX + LW / 2 + 8, y), (RX - RW / 2 - 8, y)], sw=4, size=12))
    return f.fin(0, foot(f, "편마다 사람에게는 원천 고르기 · 고른 지식 후보의 판정 · 역량 질문으로 확인이 남는다", 130 + 3 * (H + 16) + H / 2 + 34))


# 지금 원고가 쓰는 그림을 내는 함수(차례는 장 차례)
FIGS = [n05, n06, n07, n08, n09, n10, n11, n12, n13, n14, n16, n17, n18, n19, n20, n21, n22, n23, n24, n25, n26, n28, n29, n30, n31,
        n32, n33, n41, n42, n43, n44, n45]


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
