"""통합반 9회차 이론 덱의 BPMN 그림(SVG)을 만든다. 글자는 넣지 않는다(라벨은 덱 MD의 요소로 얹는다).

사용:
  python 만들기_bpmn.py                    → 이 폴더에 「bpmn_NN_*.svg」를 쓴다(NN은 장 번호)
  python 만들기_bpmn.py --라벨             → 그림마다 덱 MD에 붙일 라벨 요소 줄(`라벨 | 설명 | x,y,폭`)을 찍는다
  python 만들기_bpmn.py --덱맞춤 <덱.md>   → 그 덱에서 이 그림을 쓰는 장의 `- 요소:` 목록을 이 파일의 라벨 줄로 바꿔 쓴다
                                           (라벨 글은 이 파일이 정본이다. 글을 고칠 때는 여기서 고친 뒤 덱맞춤을 돌린다)

그림체는 앞 회차 덱과 같다(공용 조각 `tools/deck/삽화_기본.py`): 흰 바탕, 선 끝 둥글게, 덱 색만, 그라디언트 · 그림자 · <text> 없음.
BPMN 기호는 표준 모양을 따른다 — 시작 이벤트는 얇은 원(봉투 = 메시지 시작), 끝 이벤트는 굵은 원, 작업은 둥근 네모,
배타 게이트웨이는 X를 넣은 마름모, 경계 타이머는 작업 테두리에 붙은 겹원(점선 = 끊지 않음, 실선 = 끊음).
강조(하늘색 칸 · 파란 선)는 그 장이 새로 세우는 기호와 판단을 가르는 자리에만 건다. 토큰은 하늘색으로 채운 작은 원이다.
그림은 모두 1200 × 510이고, 라벨 좌표는 x ÷ 12, y ÷ 5.1(%)로 덱 MD에 옮긴다.
"""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "tools" / "deck"))
import 삽화_기본 as B  # noqa: E402
from bpmn_기본 import (FW, FH, NAVY, SKY, BLUE, PALE, GREY, LIGHT, WHITE, svg, dash_line, dash_circle,  # noqa: E402,F401
                      start_event, end_event, task, gateway, timer, token, flow, default_mark, pool, L)
import bpmn_기본  # noqa: E402


# ───────────────────────── 그림 ─────────────────────────

def f25():
    """가장 짧은 한 건: 봉투 시작 → 작업 → 끝."""
    b = [start_event(210, 215, hot=True), flow([(240, 215), (440, 215)]),
         task(440, 165, 320, 100), flow([(760, 215), (958, 215)]), end_event(990, 215)]
    labels = [
        L("**시작 이벤트**", "얇은 원 · 무엇이 여나 / 봉투 = 바깥에서 알려 와 연다", 210, 275, 300),
        L("원인 진단 · 조치 제안", "", 600, 196, 290),
        L("작업", "둥근 네모 · 하는 일", 600, 290, 260),
        L("끝 이벤트", "굵은 원 · 그 길이 끝난다", 990, 275, 260),
        L("", "화살표 = 차례", 340, 160, 170),
    ]
    return b, labels


def f26():
    """토큰: 표시 하나를 시작에 얹고 화살표를 따라 옮긴다."""
    b = [start_event(210, 215), token(210, 150, ghost=True), flow([(240, 215), (440, 215)]),
         task(440, 165, 320, 100, hot=True), token(600, 150), flow([(760, 215), (958, 215)]),
         end_event(990, 215), token(990, 150, ghost=True),
         B.arrow([(232, 140), (560, 140)], color=SKY, sw=3, size=13),
         B.arrow([(642, 140), (966, 140)], color=SKY, sw=3, size=13)]
    labels = [
        L("**토큰**", "지금 할 일을 가리키는 표시", 600, 60, 300),
        L("원인 진단 · 조치 제안", "", 600, 196, 290),
        L("", "시작에 얹고", 210, 275, 200),
        L("", "토큰이 있는 작업 = 지금 할 일", 600, 290, 330),
        L("", "끝에 닿은 토큰은 사라진다", 990, 275, 280),
    ]
    return b, labels


def f27():
    """배타 게이트웨이와 기본 흐름."""
    b = [start_event(80, 255), flow([(110, 255), (160, 255)]),
         task(160, 210, 200, 90), flow([(360, 255), (420, 255)]),
         task(420, 210, 200, 90, kind="user"), flow([(620, 255), (692, 255)]),
         gateway(730, 255, hot=True),
         flow([(730, 217), (730, 115), (860, 115)]), task(860, 70, 200, 90),
         flow([(730, 293), (730, 400), (860, 400)]), default_mark(752, 400), task(860, 355, 200, 90)]
    labels = [
        L("원인 진단 · 조치 제안", "", 260, 228, 180),
        L("운전원 승인", "", 520, 241, 180),
        L("**배타 게이트웨이**", "마름모 · 맞는 한 길로만", 600, 360, 230),
        L("", "조건: 승인", 795, 70, 120),
        L("냉각 명령", "", 960, 101, 180),
        L("", "반려 · 기본 흐름", 800, 420, 160),
        L("결과 보고", "", 960, 386, 180),
    ]
    return b, labels


def f28():
    """판단은 작업 안에서, 갈림은 남긴 값으로."""
    b = [task(110, 60, 470, 390, kind="user", hot=True)]
    for i in range(4):
        b.append(B.rect(160, 125 + i * 75, 370, 54, r=12, fill=WHITE, stroke=NAVY, sw=2.4))
    b += [flow([(580, 255), (742, 255)]), gateway(780, 255),
          flow([(780, 217), (780, 120), (1000, 120)]), flow([(780, 293), (780, 390), (1000, 390)]), default_mark(802, 390)]
    labels = [
        L("**운전원 승인**", "", 345, 72, 260),
        L("승인", "", 345, 134, 300),
        L("다른 안 고르기", "", 345, 209, 300),
        L("고쳐서 승인", "", 345, 284, 300),
        L("반려", "", 345, 359, 300),
        L("", "남긴 값 / 승인 · 반려", 665, 172, 150),
        L("", "승인 길", 890, 70, 150),
        L("", "반려 길", 890, 405, 150),
        L("마름모는", "값만 읽는다", 920, 230, 210),
    ]
    return b, labels


def f29():
    """끝 이벤트: 어느 길로 끝났는지를 이름으로."""
    b = [gateway(150, 255), flow([(150, 217), (150, 125), (300, 125)]), task(300, 80, 220, 90),
         flow([(520, 125), (640, 125)]), B.circle(680, 125, 5, fill=NAVY, stroke=NAVY, sw=1),
         B.circle(705, 125, 5, fill=NAVY, stroke=NAVY, sw=1), B.circle(730, 125, 5, fill=NAVY, stroke=NAVY, sw=1),
         flow([(760, 125), (868, 125)]), end_event(900, 125, hot=True),
         flow([(150, 293), (150, 385), (300, 385)]), default_mark(172, 385), task(300, 340, 220, 90),
         flow([(520, 385), (868, 385)]), end_event(900, 385, hot=True)]
    labels = [
        L("", "승인", 90, 160, 100),
        L("냉각 명령", "", 410, 111, 200),
        L("", "반려", 90, 320, 100),
        L("결과 보고", "", 410, 371, 200),
        L("**처리 완료**", "조치를 끝까지 했다", 1060, 95, 230),
        L("**반려 종결**", "반려로 끝났다", 1060, 355, 230),
    ]
    return b, labels


def f30():
    """풀과 레인: 누가 맡는지를 역할로 나눈 줄."""
    top, bot = 20, 490
    l1, l2 = 175, 330
    b = [pool(30, top, 1140, bot - top, [l1, l2], head=170),
         start_event(270, 97), flow([(300, 97), (360, 97)]), task(360, 52, 260, 90),
         flow([(490, 142), (490, 207)], hot=True), task(400, 207, 220, 90, kind="user"),
         flow([(620, 252), (700, 252), (700, 365)], hot=True), task(600, 365, 220, 90, kind="service"),
         B.circle(490, 175, 9, fill=SKY, stroke=NAVY, sw=2.4), B.circle(700, 330, 9, fill=SKY, stroke=NAVY, sw=2.4)]
    labels = [
        L("AI 에이전트", "", 115, 82, 140),
        L("담당자", "", 115, 237, 140),
        L("시스템", "", 115, 395, 140),
        L("원인 진단 · 조치 제안", "", 490, 83, 240),
        L("운전원 승인", "", 510, 238, 190),
        L("냉각 명령", "", 710, 396, 190),
        L("**레인**", "누가 맡는지를 / 역할로 나눈 줄", 960, 205, 260),
        L("", "레인을 건너는 곳 = 일을 넘기는 자리", 960, 395, 300),
    ]
    return b, labels


def f31():
    """작업의 종류: 표시 없음 · 사람 · 톱니."""
    b = [task(80, 150, 300, 120), task(450, 150, 300, 120, kind="user", hot=True),
         task(820, 150, 300, 120, kind="service", hot=True)]
    labels = [
        L("원인 진단 · 조치 제안", "", 230, 186, 260),
        L("운전원 승인", "", 610, 195, 220),
        L("냉각 명령", "", 980, 195, 220),
        L("표시 없는 작업", "에이전트 기호는 표준에 없다 / 레인과 이름으로 드러낸다", 230, 300, 340),
        L("**사용자 작업**", "사람 표시 · 사람이 한다 / 토큰이 사람의 답을 기다린다", 600, 300, 340),
        L("**서비스 작업**", "톱니 표시 · 시스템이 한다", 970, 300, 330),
    ]
    return b, labels


def f32():
    """점선 경계 타이머: 늦으면 알림 길을 하나 더 연다 — 토큰이 두 개."""
    b = [flow([(150, 200), (380, 200)]), task(380, 140, 280, 120, kind="user"), token(520, 228),
         flow([(660, 200), (862, 200)]), gateway(900, 200, faded=True),
         timer(600, 260, dashed=True, hot=True),
         flow([(600, 284), (600, 395), (700, 395)], hot=True), task(700, 350, 230, 90, kind="service"),
         token(815, 345, ghost=False), flow([(930, 395), (1028, 395)]), end_event(1060, 395)]
    labels = [
        L("운전원 승인", "", 525, 168, 220),
        L("**점선 시계**", "끊지 않음 · 기한: 10분", 430, 320, 230),
        L("승인 지연 알림", "", 815, 381, 210),
        L("알림 보냄", "", 1060, 438, 180),
        L("", "토큰 하나는 승인에서 계속 기다린다 / 이 토큰이 남아 있어 건은 닫히지 않는다", 520, 70, 400),
        L("", "하나는 알림 길로 — 끝에 닿아 사라진다", 990, 300, 300),
    ]
    return b, labels


def f33():
    """점선과 실선: 기다리던 일을 끊어도 되나."""
    b = [B.line(600, 30, 600, 480, stroke=GREY, sw=2),
         task(80, 130, 300, 110, kind="user"), token(230, 205), timer(320, 240, dashed=True, hot=True),
         flow([(320, 264), (320, 360), (420, 360)], hot=True), task(420, 320, 150, 80),
         token(495, 314),
         task(680, 130, 300, 110, faded=True), timer(920, 240, dashed=False, hot=True),
         flow([(920, 264), (920, 360), (1010, 360)], hot=True), task(1010, 320, 160, 80), token(1090, 314)]
    labels = [
        L("**점선 · 끊지 않음**", "알리고, 기다리던 작업도 그대로", 230, 40, 380),
        L("운전원 승인", "", 230, 152, 220),
        L("알림", "", 495, 345, 130),
        L("**실선 · 끊음**", "기다리던 작업을 끊고 / 다른 길로만", 830, 40, 380),
        L("기다리던 작업", "", 830, 152, 230),
        L("시간 초과", "", 1090, 345, 140),
        L("", "승인은 끊으면 / 책임질 판단이 사라진다", 230, 420, 330),
        L("", "예: 정한 날까지 답이 없으면 / 거두고 다른 길로 넘긴다", 830, 420, 330),
    ]
    return b, labels


def f35(path=""):
    """한 장에 모은 그림: 쿨러 경보 한 건(레인 셋). 22장의 문장 — 승인되면 명령하고, 안 되면 보고하고, 늦으면 알린다 — 을 그대로 그린다.
    재관측 뒤의 「회복했나?」 갈림과 정비 요청 등록, 「조치 종류?」 갈림은 줄이고 노트 · 실습에서 읽는다. 반려 길은 기본 흐름(등록된 흐름과 같다).
    path="approve"(47장): 02:00 건이 간 승인 길만 파랗게, 이미 끝난 알림 길과 가지 않은 반려 길은 흐리게."""
    ap = path == "approve"
    top, bot = 10, 500
    l1, l2 = 120, 250
    b = [pool(10, top, 1180, bot - top, [l1, l2], head=120)]
    # AI 에이전트 줄
    b += [start_event(180, 65), flow([(210, 65), (230, 65)]), task(230, 30, 200, 70)]
    # 담당자 줄
    b += [flow([(330, 100), (330, 150)]), task(230, 150, 200, 70, kind="user"),
          flow([(430, 185), (498, 185)]), gateway(530, 185, d=32)]
    # 시스템 줄 — 늦음(알림) 길
    b += [timer(400, 220, dashed=True, hot=not ap), flow([(400, 244), (400, 300)], faded=ap),
          task(300, 300, 180, 70, kind="service", faded=ap), flow([(390, 370), (390, 408)], faded=ap),
          end_event(390, 440, faded=ap)]
    # 반려 길
    b += [flow([(530, 217), (530, 300)], faded=ap), default_mark(530, 240, 90),
          task(510, 300, 160, 70, kind="service", faded=ap),
          flow([(590, 370), (590, 408)], faded=ap), end_event(590, 440, hot=not ap, faded=ap)]
    # 승인 길
    b += [flow([(562, 185), (800, 185), (800, 300)], hot=ap), task(720, 300, 160, 70, kind="service"),
          flow([(880, 335), (910, 335)], hot=ap), task(910, 300, 140, 70, kind="service"),
          flow([(980, 370), (980, 405)], hot=ap), task(910, 405, 140, 65, kind="service"),
          flow([(1050, 437), (1088, 437)], hot=ap), end_event(1120, 437, hot=True)]
    labels = [
        L("AI 에이전트", "", 70, 42, 110),
        L("담당자", "", 70, 174, 110),
        L("시스템", "", 70, 362, 110),
        L("", "원인 진단 · 조치 제안", 330, 56, 190),
        L("", "운전원 승인", 322, 176, 130),
        L("", "점선 시계 10분", 298, 262, 160),
        L("", "승인 지연 알림", 405, 326, 130),
        L("", "알림 보냄", 300, 430, 100),
        L("", "반려", 565, 262, 60),
        L("", "결과 보고", 605, 326, 100),
        L("", "반려 종결", 682, 430, 100),
        L("", "승인", 680, 150, 60),
        L("", "냉각 명령", 815, 326, 100),
        L("", "재관측", 995, 326, 80),
        L("", "결과 보고", 995, 428, 90),
        L("**처리 완료**", "", 1120, 368, 120),
    ]
    return b, labels


def f13():
    """1회차 35장의 서류철 · 정류장 그림(day01 `만들기_삽화.py` case_track)을 그대로 두고, 칠한 정류장만 둘째(판단 남기기 — 에이전트
    자리)로 옮긴다. 1회차 그림이 바뀌지 않게 그 파일을 고치지 않고 조각만 빌려 쓴다."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("d01", HERE.parents[1] / "day01" / "figures" / "만들기_삽화.py")
    d = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(d)
    dx = 52
    xs = tuple(x + dx for x in (240, 435, 630, 825, 1020))
    y = 220
    o = [d.line(150 + dx, y, xs[-1], y, stroke=d.GREY, sw=6)]
    o += [d.rect(40 + dx, y - 44, 76, 88, 8, fill=d.PALE, stroke=d.NAVY),
          d.line(56 + dx, y - 18, 100 + dx, y - 18, stroke=d.NAVY, sw=3),
          d.line(56 + dx, y + 4, 100 + dx, y + 4, stroke=d.NAVY, sw=3)]
    o.append(d.arrow([(122 + dx, y), (186 + dx, y)], d.BLUE, sw=5, size=15))
    for i, x in enumerate(xs):
        hot = i == 1
        o.append(d.circle(x, y, 46, fill=d.SKY if hot else d.WHITE, stroke=d.NAVY, sw=4))
        o += d.dash_line(x, y + 60, x, y + 130, d.GREY, 3, 8, 7)
        o += d.g(x, y + 170, 0.42, d.note_doc(0, 0, d.NORM))
    for a, b2 in zip(xs, xs[1:]):
        o.append(d.arrow([(a + 50, y), (b2 - 52, y)], d.NAVY, sw=4, size=13))
    o += d.g(xs[1], y + 4, 0.62, d.agent_icon(0, 0, d.ON))
    o += d.g(xs[2], y + 6, 0.62, d.person_icon(0, 0, d.NORM))
    return d.svg(o)


FIGS = {
    "bpmn_25_가장짧은한건": f25,
    "bpmn_26_토큰": f26,
    "bpmn_27_게이트웨이": f27,
    "bpmn_28_값으로갈림": f28,
    "bpmn_29_끝이벤트": f29,
    "bpmn_30_레인": f30,
    "bpmn_31_작업종류": f31,
    "bpmn_32_점선타이머": f32,
    "bpmn_33_점선실선": f33,
    "bpmn_35_한장에모은그림": f35,
    "bpmn_47_승인길": lambda: f35("approve"),
}


def write_all():
    (HERE / "사건_단계_에이전트자리.svg").write_text(f13(), encoding="utf-8", newline="\n")
    print("썼다", "사건_단계_에이전트자리.svg")
    for name, fn in FIGS.items():
        body, _ = fn()
        (HERE / f"{name}.svg").write_text(svg(body), encoding="utf-8", newline="\n")
        print("썼다", f"{name}.svg")


def label_lines(name):
    _, labels = FIGS[name]()
    return [f"  {i}. {lb.line()}" for i, lb in enumerate(labels, 1)]


def fit_deck(deck: Path):
    bpmn_기본.fit_deck(deck, FIGS, "bpmn_")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--라벨":
        for name in FIGS:
            print(f"## {name}")
            print("\n".join(label_lines(name)))
    elif len(sys.argv) > 2 and sys.argv[1] == "--덱맞춤":
        fit_deck(Path(sys.argv[2]))
    else:
        write_all()
