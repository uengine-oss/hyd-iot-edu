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


# ───────────────────────── 1단원(5~14장) ─────────────────────────

def n05():
    """5장: 왼쪽은 옮긴 매뉴얼 한 편의 네 걸음(사람이 한 걸음 셋은 사람 아이콘 · 파란 테두리, AI가 한 걸음은 AI 아이콘),
    오른쪽은 매뉴얼 묶음이 빼곡한 선반 세 단과 「고친 판 나옴」 쪽지. 맨 아래 굵은 한 줄이 회차의 물음."""
    f = Fig("카드_05_한편과수십편.svg")
    LX, LW, H, G = 290, 520, 64, 22
    f.lab("옮긴 매뉴얼 한 편", "쿨러 조치 부분을 SOP와 결정표로", LX, 0, LW)
    steps = [("person", "쓸 절 고르기", "절 제목을 훑어 쓸 곳을 고른다", True),
             ("person", "첫 SOP를 본보기로", "칸마다 무엇을 적을지 정해 보인다", True),
             ("ai", "나머지 옮기기", "같은 칸에 근거 문장과 함께", False),
             ("person", "애매한 줄 견주기", "근거 문장과 견주어 고친다", True)]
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
    """7장: 위에 영역 칸 셋(설비 · 진단과 판단 · 성과 — 이름과 클래스), 아래에 영역마다 주로 채우는 원천 카드와 위로 가는 화살표.
    원천 줄 아래 가는 꺾쇠에 「원천」 이름. 매뉴얼이 든 가운데 원천만 파란 테두리."""
    f = Fig("카드_07_영역과원천.svg")
    xs, W = (200, 600, 1000), 380
    areas = [("설비 영역", "설비 · 구성 요소 · 센서 · 부품"), ("진단 영역 · 판단 영역", "고장 유형 · 원인 · 조치 · 판단 규칙"),
             ("성과 영역", "전략 목표 · 성과 지표")]
    srcs = [("sheet", "설비 대장 · 부품 목록", "설비가 어디에 몇 대 · 무슨 부품"), ("manual", "매뉴얼 · SOP · 정비 기록", "고장 · 원인 · 조치"),
            ("report", "회사 문서", "전략 목표와 성과 지표")]
    AH, SY, SH = 96, 190, 84
    for x, (nm, ds) in zip(xs, areas):
        tcard(f, x, AH / 2, W, AH, nm, ds)
    for i, (x, (k, nm, ds)) in enumerate(zip(xs, srcs)):
        hcard(f, x, SY + SH / 2, W, SH, k, nm, ds, hot=(i == 1))
        f.add(arrow([(x, SY - 8), (x, AH + 8)], BLUE if i == 1 else NAVY))
    by = SY + SH + 18
    f.add([path(f"M 12,{by - 8} L 12,{by} L 1188,{by} L 1188,{by - 8}", sw=3)])
    f.lab("**원천**(Data Source)", "", 600, by + 8, 400)
    return f.fin(0, foot(f, "매뉴얼은 진단 · 판단 영역을 채우는 원천의 하나다", by + 8 + LH_T + 34))


def n08():
    """8장: 왼쪽에 원천 카드 셋, 가운데 파란 띠(인제스천 — 풀 자리), 오른쪽에 지식 그래프. 원천 셋이 띠로 모이고 띠에서 지식 그래프로 간다."""
    f = Fig("카드_08_인제스천.svg")
    SX, SW_, SH = 170, 300, 80
    ys = (60, 170, 280)
    for (k, nm, ds), y in zip([("sheet", "설비 대장", "표"), ("manual", "매뉴얼", "글"), ("report", "회사 문서", "글")], ys):
        hcard(f, SX, y, SW_, SH, k, nm, ds)
    bx0, bx1, by0, by1 = 420, 770, ys[0] - SH / 2, ys[-1] + SH / 2
    f.add([rect(bx0, by0, bx1 - bx0, by1 - by0, 28, fill=PALE, stroke=BLUE, sw=5)])
    f.lab("**인제스천**(Ingestion)", "원천에서 꺼내 와 / 스키마에 맞는 지식으로 바꿔 / 지식 그래프에 넣는 일 전체",
          (bx0 + bx1) / 2, ys[1] - (LH_T + 3 * LH_D) / 2 - 6, bx1 - bx0 - 30)
    for y in ys:
        f.add(arrow([(SX + SW_ / 2 + 8, y), (bx0 - 8, y)]))
    gy = vcard(f, 1010, ys[1] - 75, 260, 150, "graph", "", "지식 그래프")
    f.add(arrow([(bx1 + 8, gy), (1010 - 130 - 8, gy)]))
    return f.fin(by0, foot(f, "원천마다 자료는 달라도, 지식 그래프에 넣는 일은 모두 인제스천이다", by1 + 30))


def n09():
    """9장: 위에 물음 한 줄, 그 아래 머리 칸 둘(시계열 저장소 · 지식 그래프), 시각 두 줄(10시 · 10시 10분)의 값.
    10시에 옮겨 넣은 48 ℃가 10시 10분에도 그대로라 원천의 54 ℃(파랑)와 어긋난다. 줄 끝 ✓ ✕."""
    f = Fig("카드_09_옮긴값이낡는다.svg")
    XA, XB, W, XT = 402, 912, 330, 107
    f.lab("2호기의 유온 값도 지식 그래프에 옮겨 넣으면", "", 600, 0, 900)
    hy = 90
    hcard(f, XA, hy, W, 80, "tsdb", "시계열 저장소", "센서가 잰 값이 쌓이는 원천")
    hcard(f, XB, hy, W, 80, "graph", "지식 그래프", "옮겨 넣은 값")
    rows = [("10시", "48 ℃", "48 ℃", True), ("10시 10분", "54 ℃", "48 ℃", False)]
    RH, ry = 66, (190, 280)
    for (t, a, b, same), y in zip(rows, ry):
        f.lab(t, "", XT, y - 19, 190)
        tcard(f, XA, y, W, RH, a, hot=not same, strong=not same)
        tcard(f, XB, y, W, RH, b)
        f.add(check_badge(1122, y, 22, fill=WHITE) if same else cross_badge(1122, y, 22))
    f.add(arrow([(XA + W / 2 + 8, ry[0]), (XB - W / 2 - 8, ry[0])]))
    f.lab("옮겨 넣는다", "", (XA + XB) / 2, ry[0] - 46, 170)
    return f.fin(0, foot(f, "옮겨 넣은 값은 원천의 값이 바뀌어도 그대로 남는다", ry[-1] + RH / 2 + 30))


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
    f.lab("**정형 데이터**(Structured Data)", "정해 둔 칸에 맞춰 행과 열로 적힌 자료", LX, 0, 540)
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
    f.lab("설비 대장", "칸을 짝지어 그대로 넣었다", LX, by, 520)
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
    cells = [["설비 코드", "설비명", "설치 위치"], ["EQ-01", "1호기", "1라인"], ["EQ-02", "2호기", "1라인"]]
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
    f.lab("**매핑 규칙**", "설비 코드 → 식별자 / 설비명 → 이름 / 설치 위치 → 설치 위치 / 한 행 → 설비 하나",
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
    return f.fin(0, foot(f, "칸 이름이 같아도, 값을 적는 방식은 원천마다 다를 수 있다", yb + H / 2 + 30))


def n14():
    """14장: 왼쪽에 원천 넷(늘 바뀌는 값 · 표 · 글 · 섞인 원천), 가운데에 저마다 들어가는 길, 오른쪽에 긴 지식 그래프 카드.
    늘 바뀌는 값은 점선(넣지 않는다 — 읽을 곳만), 글의 길만 파란 칸(남은 물음)."""
    f = Fig("카드_14_원천마다들어가는길.svg")
    SX, SW_, MX, MW, H = 180, 330, 600, 400, 76
    ys = [40 + H / 2 + i * 96 for i in range(4)]
    srcs = [("tsdb", "시계열 저장소", "늘 바뀌는 값"), ("sheet", "설비 대장 · 부품 목록", "칸이 정해진 표"),
            ("manual", "매뉴얼 · SOP", "글"), ("log", "정비 기록", "칸과 메모가 섞였다")]
    ways = [("넣지 않는다", "판단할 때 원천에서 읽는다", False), ("매핑 규칙대로 넣는다", "칸의 짝과 값 맞추는 법", False),
            ("여러 단계를 거쳐 넣는다", "누군가 읽고 지식을 뽑아야 한다", True), ("칸과 메모를 따로 넣는다", "칸은 매핑 규칙으로, 메모는 글처럼", False)]
    for y, (k, nm, ds), (wn, wd, hot) in zip(ys, srcs, ways):
        hcard(f, SX, y, SW_, H, k, nm, ds)
        f.add(arrow([(SX + SW_ / 2 + 8, y), (MX - MW / 2 - 8, y)]))
        tcard(f, MX, y, MW, H, wn, wd, hot=hot, strong=hot)
    gx, gw = 1060, 220
    gt, gb = ys[0] - H / 2, ys[-1] + H / 2
    vcard(f, gx, gt, gw, gb - gt, "graph", "", "지식 그래프")
    for i, y in enumerate(ys):
        a, b = (MX + MW / 2 + 8, y), (gx - gw / 2 - 8, y)
        f.add(dash_arrow([a, b]) if i == 0 else arrow([a, b], BLUE if i == 2 else NAVY))
    f.lab("", "읽을 곳만", (MX + MW / 2 + gx - gw / 2) / 2, ys[0] - 40, 150)
    return f.fin(0, foot(f, "남은 물음은 글로 된 매뉴얼이 어떤 단계를 거쳐 들어가는가다", gb + 30))


# 지금 원고가 쓰는 그림을 내는 함수(차례는 장 차례)
FIGS = [n05, n06, n07, n08, n09, n10, n11, n12, n13, n14]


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
