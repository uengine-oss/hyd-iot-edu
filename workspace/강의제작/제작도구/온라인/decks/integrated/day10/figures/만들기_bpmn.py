"""통합반 10회차 이론 덱의 BPMN 그림(SVG)을 만든다. 글자는 넣지 않는다(라벨은 덱 MD의 요소로 얹는다).

사용:
  python 만들기_bpmn.py                    → 이 폴더에 「bpmn10_NN_*.svg」를 쓴다(NN은 장 번호)
  python 만들기_bpmn.py --라벨             → 그림마다 덱 MD에 붙일 라벨 요소 줄을 찍는다
  python 만들기_bpmn.py --덱맞춤 <덱.md>   → 그 덱에서 이 그림을 쓰는 장의 `- 요소:` 목록을 이 파일의 라벨 줄로 바꿔 쓴다
                                           (라벨 글은 이 파일이 정본이다)

BPMN 조각은 9회차와 같은 공용 모듈 `tools/deck/bpmn_기본.py`에서 가져온다(9회차에서 배운 기호 그대로).
흐름의 칸 이름은 main `it/process/procsvc/course_flows.json`의 `c3_cooling` · `c3_pm` · `c3_spare`(2026-12-15 확인)를 따른다.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "tools" / "deck"))
import 삽화_기본 as B  # noqa: E402
from bpmn_기본 import (NAVY, SKY, BLUE, PALE, GREY, LIGHT, WHITE, svg, dash_line,  # noqa: E402,F401
                      start_event, end_event, task, gateway, timer, token, flow, pool, L)
import bpmn_기본  # noqa: E402


def f06():
    """세 흐름을 위아래로 겹친다: 앞 절반(시작 → 제안 → 승인 · 점선 시계 → 마름모 → 반려 끝)은 같고, 승인한 뒤만 다르다.
    뒤 절반의 서비스 작업 표시(톱니)는 이 장에서 빼고 칸 이름만 보인다 — 이 장은 같은 곳과 다른 곳을 가르는 장이다."""
    b = [B.rect(128, 50, 494, 455, r=16, fill=PALE, stroke=PALE, sw=1)]
    rows = (118, 283, 448)
    tails = {0: [(640, 125), (785, 110)], 1: [(640, 205)], 2: [(640, 95), (755, 150), (925, 120)]}
    for r, y in enumerate(rows):
        b += [start_event(165, y), flow([(195, y), (205, y)]), task(205, y - 30, 130, 60),
              flow([(335, y), (355, y)]), task(355, y - 38, 190, 76, kind="user"), timer(529, y + 38, dashed=True),
              flow([(545, y), (564, y)]), gateway(590, y, d=26),
              flow([(590, y + 26), (590, y + 40)]), end_event(590, y + 54, r=14)]
        x_prev = 616
        for (x, w) in tails[r]:
            b.append(flow([(x_prev, y), (x, y)]))
            b.append(task(x, y - 28, w, 56))
            if r == 2 and x == 755:
                b.append(timer(x + 26, y + 28, dashed=False, hot=True))
            x_prev = x + w
        b += [flow([(x_prev, y), (x_prev + 30, y)]), end_event(x_prev + 52, y, r=22)]
    labels = [
        L("**앞 절반 — 세 흐름이 같다**", "", 375, 10, 460),
        L("승인한 뒤 — 일마다 다르다", "", 900, 10, 420),
        L("냉각 긴급 대응", "", 62, 95, 112),
        L("정기 정비", "", 62, 271, 112),
        L("예비품 구매", "", 62, 436, 112),
        L("", "원인 진단 · 조치 제안", 270, 100, 118),
        L("", "운전원 승인", 462, 100, 150),
        L("", "정비 계획 제안", 270, 274, 126),
        L("", "설비보전팀장 승인", 462, 265, 150),
        L("", "발주안 제안", 270, 439, 118),
        L("", "구매 담당 승인", 462, 430, 150),
        L("", "냉각 명령", 702, 109, 110),
        L("", "재관측", 840, 109, 100),
        L("", "정비 요청 등록 · 공지", 742, 274, 190),
        L("", "발주", 687, 439, 80),
        L("", "입고 대기", 843, 439, 100),
        L("", "검수 · 재고", 985, 439, 110),
    ]
    return b, labels


def f13():
    """우리 그림에는 우리가 하는 일만: 공급사는 우리 풀 밖(다른 회사), 기다리는 자리는 우리 작업 하나로."""
    y = 165
    b = [pool(30, 40, 1140, 250, [], head=120),
         flow([(150, y), (170, y)]), task(170, y - 35, 165, 70, kind="user"),
         flow([(335, y), (345, y)]), task(345, y - 35, 230, 70, kind="service"),
         flow([(575, y), (598, y)]), task(598, y - 35, 240, 70, kind="service", hot=True),
         flow([(838, y), (860, y)]), task(860, y - 35, 150, 70, kind="service"),
         flow([(1010, y), (1068, y)]), end_event(1100, y, hot=True),
         B.rect(380, 380, 400, 100, r=14, fill=WHITE, stroke=WHITE, sw=1)]
    b.append(dash_line(380, 380, 780, 380, GREY, 3) + dash_line(780, 380, 780, 480, GREY, 3)
             + dash_line(780, 480, 380, 480, GREY, 3) + dash_line(380, 480, 380, 380, GREY, 3))
    b.append(dash_line(452, 200, 452, 372, GREY, 3) + B.head(452, 378, 1.5708, GREY, 13))
    b.append(dash_line(710, 380, 710, 208, GREY, 3) + B.head(710, 202, -1.5708, GREY, 13))
    labels = [
        L("우리 흐름", "", 85, 152, 100),
        L("", "구매 담당 승인", 266, 156, 130),
        L("", "발주 등록 · 공급사 메일", 478, 156, 200),
        L("**입고 대기 · 검수 · 재고 반영**", "", 722, 150, 220),
        L("", "결과 보고", 943, 156, 110),
        L("", "처리 완료", 1100, 205, 110),
        L("공급사 — 다른 회사", "우리 그림 밖 · 우리가 일을 시킬 수 없다", 580, 400, 380),
        L("", "발주서", 505, 318, 80),
        L("", "물건", 755, 318, 70),
    ]
    return b, labels


def f14():
    """같은 물음, 다른 답: 승인은 점선(끊지 않음), 입고 대기는 실선(끊음 → 지연 종결)."""
    b = [B.line(600, 30, 600, 480, stroke=GREY, sw=2),
         task(60, 140, 320, 110, kind="user"), token(220, 215), timer(320, 250, dashed=True, hot=True),
         flow([(320, 274), (320, 370), (400, 370)], hot=True), task(400, 330, 170, 80, kind="service"),
         task(650, 140, 340, 110, kind="service", faded=True), timer(930, 250, dashed=False, hot=True),
         flow([(930, 274), (930, 370), (950, 370)], hot=True), task(950, 330, 175, 80, kind="service"),
         token(1037, 324), flow([(1125, 370), (1136, 370)]), end_event(1160, 370, hot=True, r=24)]
    labels = [
        L("**승인 · 점선**", "기다리는 동안: 설비가 나빠진다 → 시계를 단다 / 끊어도 되나: 안 된다 → 점선", 300, 30, 560),
        L("", "구매 담당 승인", 230, 160, 200),
        L("", "승인 지연 알림", 485, 368, 150),
        L("**입고 대기 · 실선**", "기다리는 동안: 부품 없이 정비 못 한다 → 시계를 단다 / 끊어도 되나: 끊고 사람이 다음을 정한다 → 실선", 900, 30, 580),
        L("", "입고 대기 · 검수 · 재고 반영", 830, 165, 260),
        L("", "결과 보고: 지연", 1047, 361, 140),
        L("", "지연 종결", 1160, 410, 100),
    ]
    return b, labels


FIGS = {
    "bpmn10_06_세흐름겹치기": f06,
    "bpmn10_13_공급사는밖": f13,
    "bpmn10_14_점선과실선": f14,
}


def write_all():
    for name, fn in FIGS.items():
        body, _ = fn()
        (HERE / f"{name}.svg").write_text(svg(body), encoding="utf-8", newline="\n")
        print("썼다", f"{name}.svg")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--라벨":
        for name, fn in FIGS.items():
            print(f"## {name}")
            print("\n".join(f"  {i}. {lb.line()}" for i, lb in enumerate(fn()[1], 1)))
    elif len(sys.argv) > 2 and sys.argv[1] == "--덱맞춤":
        bpmn_기본.fit_deck(Path(sys.argv[2]), FIGS, "bpmn10_")
    else:
        write_all()
