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
    """세 흐름을 위아래로 나란히 놓는다: 앞 절반(시작 → 제안 → 승인 · 점선 시계 → 마름모 → 반려 끝)은 칸과 화살표가 같고,
    승인한 뒤만 다르다. 칸 수와 이름은 등록된 흐름 그대로이고(예비품 구매의 승인 뒤는 작업 두 개, 실선 시계는 두 번째 작업에),
    줄인 것은 냉각의 승인 뒤 갈림(조치 종류? · 유온 정상?)과 정비 요청, 예비품 구매의 검수 갈림, 승인 지연 알림 작업(점선 시계에서
    바로 끝으로), 끝 앞의 결과 보고(세 흐름 모두 있다 — 노트 몫)다. 시작 이름은 흐름 이름 라벨의 둘째 줄에 둔다(삽화 라벨은 17개까지)."""
    b = [B.rect(120, 52, 512, 452, r=16, fill=PALE, stroke=PALE, sw=1)]
    rows = (100, 250, 400)
    tails = {0: [(644, 130), (794, 120)], 1: [(644, 220)], 2: [(644, 190), (854, 230)]}
    for r, y in enumerate(rows):
        b += [start_event(172, y), flow([(194, y), (215, y)]), task(215, y - 40, 130, 80),
              flow([(345, y), (365, y)]), task(365, y - 40, 190, 80, kind="user"),
              timer(530, y + 40, dashed=True), flow([(530, y + 64), (530, y + 70)]), end_event(530, y + 80, r=10),
              flow([(555, y), (576, y)]), gateway(600, y, d=24),
              flow([(600, y + 24), (600, y + 70)]), end_event(600, y + 80, r=10)]
        x_prev = 624
        for i, (x, w) in enumerate(tails[r]):
            b.append(flow([(x_prev, y), (x, y)]))
            b.append(task(x, y - 40, w, 80, kind="service"))
            if r == 2 and i == 1:
                b.append(timer(x + 30, y + 40, dashed=False, hot=True))
            x_prev = x + w
        b += [flow([(x_prev, y), (x_prev + 16, y)]), end_event(x_prev + 34, y, r=18)]
    def svc(x, w, y, text):            # 서비스 작업 라벨: 톱니(왼쪽 위) 오른쪽에 둔다
        return L("", text, x + 34 + (w - 40) / 2, y - 20, w - 44)
    labels = [
        L("**앞 절반 — 세 흐름이 같다**", "", 376, 10, 460),
        L("승인한 뒤 — 일마다 다르다", "", 915, 10, 420),
        L("냉각 긴급 대응", "쿨러 성능 / 저하 경보", 62, 62, 116),
        L("정기 정비", "정기 점검 / 요청", 62, 216, 116),
        L("예비품 구매", "재고 보충 / 요청", 62, 366, 116),
        L("", "원인 진단 · / 조치 제안", 280, 80, 118),
        L("", "운전원 승인", 478, 80, 150),
        L("", "정비 계획 / 제안", 280, 230, 118),
        L("", "설비보전팀장 승인", 478, 230, 150),
        L("", "발주안 제안", 280, 390, 118),
        L("", "구매 담당 승인", 478, 380, 150),
        svc(644, 130, 100, "냉각 명령"),
        svc(794, 120, 100, "재관측"),
        svc(644, 220, 250, "정비 요청 등록 · / 공지 메일"),
        svc(644, 190, 400, "발주 등록 · / 공급사 메일"),
        svc(854, 230, 400, "입고 대기 · 검수 · / 재고 반영"),
    ]
    return b, labels


def f13():
    """우리 그림에는 우리가 하는 일만: 공급사는 우리 풀 밖(다른 회사), 기다리는 자리는 우리 작업 하나로."""
    y = 165
    b = [pool(30, 40, 1140, 250, [], head=120),
         flow([(150, y), (168, y)]), task(168, y - 35, 175, 70, kind="user"),
         flow([(343, y), (358, y)]), task(358, y - 35, 235, 70, kind="service"),
         flow([(593, y), (610, y)]), task(610, y - 35, 320, 70, kind="service", hot=True),
         flow([(930, y), (948, y)]), task(948, y - 35, 130, 70, kind="service"),
         flow([(1078, y), (1098, y)]), end_event(1120, y),
         B.rect(380, 380, 400, 100, r=14, fill=WHITE, stroke=WHITE, sw=1)]
    b.append(dash_line(380, 380, 780, 380, GREY, 3) + dash_line(780, 380, 780, 480, GREY, 3)
             + dash_line(780, 480, 380, 480, GREY, 3) + dash_line(380, 480, 380, 380, GREY, 3))
    b.append(dash_line(465, 200, 465, 372, GREY, 3) + B.head(465, 378, 1.5708, GREY, 13))
    b.append(dash_line(735, 380, 735, 208, GREY, 3) + B.head(735, 202, -1.5708, GREY, 13))
    labels = [
        L("우리 흐름", "", 85, 152, 100),
        L("", "구매 담당 승인", 270, 156, 132),
        L("", "발주 등록 · 공급사 메일", 490, 156, 191),
        L("**입고 대기 · 검수 · 재고 반영**", "", 784, 150, 276),
        L("", "결과 보고", 1027, 156, 86),
        L("", "처리 완료", 1120, 205, 110),
        L("공급사 — 다른 회사", "우리 그림 밖 · 우리가 일을 시킬 수 없다", 580, 400, 380),
        L("", "발주서", 517, 318, 80),
        L("", "물건", 780, 318, 70),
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
        L("**승인 · 점선**", "기다리는 동안: 재고가 모자란 채로 남는다 → 시계를 단다 / 끊어도 되나: 안 된다 → 점선", 300, 30, 560),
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
