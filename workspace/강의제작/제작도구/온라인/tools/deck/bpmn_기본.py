"""BPMN 그림 조각(9회차 덱의 `figures/조각.py`와 10회차 덱의 `figures/만들기_bpmn.py`가 가져다 쓴다). 직접 실행하지 않는다.

그림체는 `삽화_기본.py`와 같다: 흰 바탕, 선 끝 둥글게, 덱 색만, 그라디언트 · 그림자 · <text> 없음. 글자는 넣지 않는다(라벨은 덱 MD의 요소로 얹는다).
BPMN 기호는 표준 모양을 따른다 — 시작 이벤트는 얇은 원(봉투 = 메시지 시작), 끝 이벤트는 굵은 원, 작업은 둥근 네모(사람 표시 = 사용자 작업,
톱니 = 서비스 작업), 배타 게이트웨이는 X를 넣은 마름모, 경계 타이머는 작업 테두리에 붙은 겹원(점선 = 끊지 않음, 실선 = 끊음), 토큰은 하늘색 원.
그림은 1200 × 510이고, 라벨 좌표는 x ÷ 12, y ÷ 5.1(%)로 덱 MD에 옮긴다(L.line). 이 파일을 고치면 이 조각을 쓰는 모든 회차의 그림을 다시 만들어
바뀐 그림이 그 덱에서 그대로 맞는지 빌더 검사로 본다.
"""
from __future__ import annotations

import math
import re
from pathlib import Path

import 삽화_기본 as B

NAVY, SKY, BLUE, PALE, GREY, LIGHT, WHITE = B.NAVY, B.SKY, B.BLUE, B.PALE, B.GREY, B.LIGHT, B.WHITE
FW, FH = 1200, 510
SW = 3.5


def svg(body: list[str]) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {FW} {FH}" width="{FW}" height="{FH}">\n'
            + "\n".join(body) + "\n</svg>\n")


# ───────────────────────── 점선(PyMuPDF가 dasharray를 그리지 않아 선분으로) ─────────────────────────

def dash_line(x1, y1, x2, y2, color=NAVY, sw=SW, on=10, off=8):
    L = math.hypot(x2 - x1, y2 - y1)
    if L == 0:
        return ""
    ux, uy = (x2 - x1) / L, (y2 - y1) / L
    out, t = [], 0.0
    while t < L:
        e = min(t + on, L)
        out.append(B.line(x1 + ux * t, y1 + uy * t, x1 + ux * e, y1 + uy * e, stroke=color, sw=sw))
        t = e + off
    return "".join(out)


def dash_circle(cx, cy, r, color=NAVY, sw=SW, n=16):
    """점선 원 — 호를 n개로 나눠 반씩 그린다."""
    out = []
    for k in range(n):
        a0 = 2 * math.pi * k / n
        a1 = a0 + math.pi / n
        x0, y0 = cx + r * math.cos(a0), cy + r * math.sin(a0)
        x1, y1 = cx + r * math.cos(a1), cy + r * math.sin(a1)
        out.append(B.path(f"M {x0:.1f},{y0:.1f} A {r},{r} 0 0 1 {x1:.1f},{y1:.1f}", stroke=color, sw=sw))
    return "".join(out)


# ───────────────────────── BPMN 기호 ─────────────────────────

R_EV = 30          # 이벤트 원 반지름


def start_event(cx, cy, msg=True, hot=False):
    col = BLUE if hot else NAVY
    s = B.circle(cx, cy, R_EV, fill=WHITE, stroke=col, sw=3)
    if msg:                                       # 봉투 = 메시지 시작
        w, h = 30, 21
        x, y = cx - w / 2, cy - h / 2
        s += B.rect(x, y, w, h, r=2, fill=PALE if hot else WHITE, stroke=col, sw=2.6)
        s += B.path(f"M {x:.1f},{y:.1f} L {cx:.1f},{cy + 2:.1f} L {x + w:.1f},{y:.1f}", stroke=col, sw=2.6)
    return s


def end_event(cx, cy, hot=False, faded=False, r=R_EV):
    col = GREY if faded else (BLUE if hot else NAVY)
    return B.circle(cx, cy, r, fill=PALE if hot else WHITE, stroke=col, sw=9 if r >= 24 else 7)


def task(x, y, w, h, kind="", hot=False, faded=False):
    """둥근 네모. kind: '' 표시 없음 · 'user' 사람 표시 · 'service' 톱니 표시."""
    col = GREY if faded else NAVY
    fill = PALE if hot else WHITE
    s = B.rect(x, y, w, h, r=16, fill=fill, stroke=col, sw=SW)
    ix, iy = x + 20, y + 20
    if kind == "user":
        s += B.circle(ix, iy - 3, 6, fill=fill, stroke=col, sw=2.4)
        s += B.path(f"M {ix - 10:.1f},{iy + 13:.1f} Q {ix:.1f},{iy - 1:.1f} {ix + 10:.1f},{iy + 13:.1f}", stroke=col, sw=2.4)
    elif kind == "service":
        for k in range(8):
            a = math.pi * k / 4
            s += B.line(ix + 7 * math.cos(a), iy + 7 * math.sin(a), ix + 12 * math.cos(a), iy + 12 * math.sin(a),
                        stroke=col, sw=3)
        s += B.circle(ix, iy, 7, fill=fill, stroke=col, sw=2.4)
        s += B.circle(ix, iy, 2.5, fill=col, stroke=col, sw=1)
    return s


def gateway(cx, cy, hot=False, faded=False, d=38):
    col = GREY if faded else (BLUE if hot else NAVY)
    s = B.poly([(cx, cy - d), (cx + d, cy), (cx, cy + d), (cx - d, cy)], fill=PALE if hot else WHITE,
               stroke=col, sw=SW)
    k = d * 0.36
    s += B.line(cx - k, cy - k, cx + k, cy + k, stroke=col, sw=4.2)
    s += B.line(cx - k, cy + k, cx + k, cy - k, stroke=col, sw=4.2)
    return s


def timer(cx, cy, dashed=True, hot=False):
    """경계 타이머: 겹원 + 시계. 점선 = 끊지 않음(non-interrupting), 실선 = 끊음."""
    col = BLUE if hot else NAVY
    s = B.circle(cx, cy, 24, fill=WHITE, stroke=WHITE, sw=1)
    if dashed:
        s += dash_circle(cx, cy, 24, col, 2.6, 14) + dash_circle(cx, cy, 19, col, 2.2, 12)
    else:
        s += B.circle(cx, cy, 24, fill="none", stroke=col, sw=2.6) + B.circle(cx, cy, 19, fill="none", stroke=col, sw=2.2)
    s += B.circle(cx, cy, 12, fill=WHITE, stroke=col, sw=2.2)
    s += B.line(cx, cy, cx, cy - 8, stroke=col, sw=2.2) + B.line(cx, cy, cx + 6, cy + 2, stroke=col, sw=2.2)
    return s


def token(cx, cy, ghost=False):
    if ghost:
        return B.circle(cx, cy, 11, fill=WHITE, stroke=SKY, sw=2.6)
    return B.circle(cx, cy, 12, fill=SKY, stroke=NAVY, sw=2.6)


def flow(pts, hot=False, faded=False):
    col = GREY if faded else (BLUE if hot else NAVY)
    return B.arrow(pts, color=col, sw=3.6, size=15)


def default_mark(x, y, ang_deg=0):
    """기본 흐름 표시: 흐름 시작 가까이 긋는 빗금."""
    a = math.radians(ang_deg)
    nx, ny = -math.sin(a), math.cos(a)
    cx, cy = x, y
    return B.line(cx - 10 * nx - 6 * math.cos(a), cy - 10 * ny - 6 * math.sin(a),
                  cx + 10 * nx + 6 * math.cos(a), cy + 10 * ny + 6 * math.sin(a), stroke=NAVY, sw=3.2)


def pool(x, y, w, h, lanes: list[float], head=110):
    """풀과 레인. lanes는 레인 경계의 y(위에서 아래로, 맨 위 · 맨 아래 제외)."""
    s = B.rect(x, y, w, h, r=6, fill="none", stroke=NAVY, sw=3)
    s += B.line(x + head, y, x + head, y + h, stroke=NAVY, sw=2.4)
    for ly in lanes:
        s += B.line(x, ly, x + w, ly, stroke=NAVY, sw=2.4)
    return s


# ───────────────────────── 라벨 ─────────────────────────

class L:
    """라벨 하나: 이름 | 설명 | x,y,폭(그림 px). 강조는 이름을 **로 감싼다."""

    def __init__(self, title, desc, cx, top, w):
        self.title, self.desc, self.cx, self.top, self.w = title, desc, cx, top, w

    def line(self):
        return f"{self.title} | {self.desc} | {self.cx / 12:.2f},{self.top / 5.1:.2f},{self.w / 12:.2f}"




def fit_deck(deck: Path, figs: dict, prefix: str):
    """덱 MD에서 `- 그림: figures/<prefix…>.svg`를 쓰는 장마다 `- 요소:` 목록을 figs[이름]()이 내는 라벨 줄로 바꿔 쓴다."""
    text = deck.read_text(encoding="utf-8")
    out, n = [], 0
    lines = text.split("\n")
    i = 0
    while i < len(lines):
        ln = lines[i]
        out.append(ln)
        m = re.match(r"- 그림: figures/(" + re.escape(prefix) + r"[^ ]+)\.svg", ln)
        if m and m.group(1) in figs:
            name = m.group(1)
            j = i + 1
            while j < len(lines) and not lines[j].startswith("- 요소:"):
                out.append(lines[j]); j += 1
            if j >= len(lines):
                raise SystemExit(f"{deck}: 그림 {name}을 쓰는 장에 `- 요소:` 줄이 없다")
            out.append(lines[j])
            k = j + 1
            while k < len(lines) and re.match(r"\s+\d+\. ", lines[k]):
                k += 1
            _, labels = figs[name]()
            out += [f"  {q}. {lb.line()}" for q, lb in enumerate(labels, 1)]
            n += 1
            i = k
            continue
        i += 1
    deck.write_text("\n".join(out), encoding="utf-8", newline="\n")
    print(f"덱맞춤: {n}장의 요소를 바꿨다 — {deck.name}")
