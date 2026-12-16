"""통합반 3회차 이론 덱 새 판의 그림(SVG)을 만든다. 글자는 넣지 않는다(라벨은 덱 MD의 요소로 얹는다, 덱 D-8).

사용:
  python 만들기_새판.py                    → 이 폴더에 「새판_NN_*.svg」를 쓴다(다른 판의 「카드_*.svg」와 그 생성기는 건드리지 않는다)
  python 만들기_새판.py --라벨             → 그림마다 덱 MD에 붙일 라벨 요소 줄(`라벨 | 설명 | x,y,폭`)을 찍는다
  python 만들기_새판.py --덱맞춤 <덱.md>   → 그 덱에서 이 그림을 쓰는 장의 `- 요소:` 목록을 이 파일의 라벨 줄로 바꿔 쓴다
                                           (라벨 글은 이 파일이 정본이다. 글을 고칠 때는 여기서 고친 뒤 덱맞춤을 돌린다)

그림체와 조각(선 · 카드 · 아이콘 · 라벨 자리 계산)은 같은 폴더의 `만들기_카드.py`의 것을 그대로 불러 쓴다.
그림은 모두 1200 × 510이고 파일 이름의 NN은 새 판의 장 번호다.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import 만들기_카드 as K  # noqa: E402

from 만들기_카드 import (BLUE, GREY, LIGHT, NAVY, PALE, WHITE, LH_D, LH_T, ON, XS3, MODES, Fig, arrow, box, chip, circle,  # noqa: E402
                      dash_rect, disc, dtable, foot, g, hcard, line, nlines, panel, path, rect, tcard, vcard)

HERE = Path(__file__).resolve().parent


def icard(f, cx, cy, w, h, cls, name, hot=False):
    """글만 든 카드: 작은 파란 머리 글과 굵은 이름."""
    f.add(box(cx - w / 2, cy - h / 2, w, h, hot, r=20))
    y = cy - (26 + LH_T) / 2 - 6
    f.lab("", f"**{cls}**", cx, y, w - 16)
    f.lab(name, "", cx, y + 26, w - 16)


# ───────────────────────── 1단원(5~21장) ─────────────────────────

def n05():
    """5장: 왼쪽은 진단(고장 유형 · 원인), 가운데는 그래프에서 꺼낸 조치 후보 둘, 오른쪽은 아직 비어 있는 「지금 할 조치」 칸(점선)."""
    f = Fig("새판_05_진단과조치결정.svg")
    X1, X2, X3, T, H, G = 195, 585, 1005, 76, 170, 22
    f.lab("진단", "원인을 찾는다", X1, 0, 280, strong=True)
    f.lab("조치 후보", "", X2, 12, 220)
    y1 = vcard(f, X1, T, 270, H, "cooler", "고장 유형", "쿨러 냉각 성능 상실")
    y2 = vcard(f, X1, T + H + G, 270, H, "dust", "원인", "쿨러 핀 오염")
    vcard(f, X2, T, 270, H, "fan", "", "팬 최대 운전")
    vcard(f, X2, T + H + G, 270, H, "wash", "", "쿨러 핀 세척")
    a0, a1, bx = X1 + 135 + 8, X2 - 135 - 8, (X1 + 135 + X2 - 135) / 2
    f.add(arrow([(a0, y1), (a1, y1)]) + arrow([(bx, y1), (bx, y2), (a1, y2)]))
    my, w, h = (y1 + y2) / 2, 270, 150
    f.lab("조치 결정", "지금 무엇을 할지 정한다", X3, my - h / 2 - T, 320, strong=True)
    mx = X2 + 135 + 8 + 30
    f.add([line(X2 + 143, y1, mx, y1, sw=5), line(X2 + 143, y2, mx, y2, sw=5), line(mx, y1, mx, y2, sw=5)] + arrow([(mx, my), (X3 - w / 2 - 10, my)]))
    f.add(dash_rect(X3 - w / 2, my - h / 2, w, h, BLUE, 4.5, 12, 9, r=22))
    f.lab("지금 할 조치", "아직 비어 있다", X3, my - (LH_T + LH_D) / 2 - 6, w - 30)
    return f.fin(0, foot(f, "그래프에서 꺼낸 것은 조치 후보이고, 지금 무엇을 할지는 아직 정해지지 않았다", T + 2 * H + G + 26))


def n06():
    """6장: 왼쪽에 조치 후보 카드 하나(이름 한 줄), 오른쪽에 같은 꼴의 물음 카드 셋."""
    f = Fig("새판_06_세물음.svg")
    ys, QX, QW, QH = (62, 190, 318), 830, 560, 96
    hcard(f, 220, ys[1], 330, 104, "stack", "조치 후보", "이름 한 줄")
    bx = 470
    f.add([line(220 + 165 + 4, ys[1], bx, ys[1], sw=5), line(bx, ys[0], bx, ys[2], sw=5)])
    for y, (q, d) in zip(ys, (("어떻게 하나", "하는 법과 차례"), ("지금 해도 되나", "지금의 설비 상태에서"), ("무엇이 나은가", "해도 되는 조치 가운데"))):
        f.add(arrow([(bx, y), (QX - QW / 2 - 10, y)]))
        tcard(f, QX, y, QW, QH, q, d)
    return f.fin(0, foot(f, "고장 유형과 조치의 관계를 아는 것만으로는 조치를 실행할 수 없다", ys[2] + QH / 2 + 30))


def n07():
    """7장: 맨 위 가운데 조치 이름 한 줄(쪽지)이 두 작업자에게 간다. 가운데 열이 줄 이름이고 그 양쪽에 두 사람이 저마다 정한 것."""
    f = Fig("새판_07_이름한줄_두작업자.svg")
    XA, XB, cy, r = 280, 920, 56, 56
    f.add([path(f"M 480,{cy - 30} L 700,{cy - 30} L 720,{cy - 10} L 720,{cy + 30} L 480,{cy + 30} Z", fill=WHITE, sw=3),
           path(f"M 700,{cy - 30} L 700,{cy - 10} L 720,{cy - 10}", sw=3)])
    f.lab("쿨러 핀 세척", "", 600, cy - 19, 200)
    f.add(disc(XA, cy, r, "worker") + disc(XB, cy, r, "worker"))
    f.add(arrow([(472, cy), (XA + r + 10, cy)]) + arrow([(728, cy), (XB - r - 10, cy)]))
    ys = (186, 276, 366)
    rows = (("시작할 때", "설비를 세우고 잠근 뒤에", "설비를 세우기만 하고"), ("하는 방법", "배운 방향과 도구로", "센 물줄기로 구석구석"),
            ("끝내는 때", "다시 잰 값이 기준에 맞으면", "보기에 깨끗해지면"))
    for y, (nm, a, b) in zip(ys, rows):
        chip(f, 600 - 80, y - 23, 160, nm)
        for x, t in ((XA, a), (XB, b)):
            f.add([rect(x - 165, y - 33, 330, 66, 14, fill=WHITE, stroke=NAVY, sw=2.5)])
            f.lab(t, "", x, y - 19, 310)
    f.add(g(XB + 165 - 6, ys[0] - 33 + 2, 0.46, K.warn_icon(ON), boost=1.6))
    return f.fin(0, ys[2] + 33)


def n08():
    """8장: 왼쪽에 SOP 한 편(문서의 네 부분), 오른쪽에 같은 폭의 구역 띠 넷."""
    f = Fig("새판_08_SOP_생김새.svg")
    DX, DW, BX, BW, T, BH, P = 240, 220, 500, 580, 80, 84, 98   # T: 위 라벨(두 줄)과 문서 윗선 사이를 다른 장의 라벨 틈만큼
    x0 = DX - DW / 2
    f.lab("SOP", "Standard Operating Procedure", DX, 0, 330)
    parts, c0 = K.sop_paper(DW, BH, P)
    f.add(g(x0, T, 1, parts, boost=1.0))
    c = [T + y for y in c0]
    names = (("맨 앞", "어디에 쓰고 누가 하나"), ("시작 전", "무엇을 갖춰야 시작하나"), ("하는 동안", "어떤 차례로 하고 무엇을 하면 안 되나"),
             ("끝낼 때", "무엇을 보고 끝났다고 하나"))
    for y, (nm, q) in zip(c, names):
        f.add([line(x0 + DW + 8, y, BX - 10, y, sw=2.5), circle(x0 + DW + 8, y, 4.5, fill=NAVY, sw=1)])
        tcard(f, BX + BW / 2, y, BW, BH, nm, q)
    return f.fin(0, T + 3 * P + BH)


def n09():
    """9장: 가운데 SOP 한 편에서 같은 꼴의 세 사람 카드로 화살표가 간다."""
    f = Fig("새판_09_SOP_세사람.svg")
    cy, W, H, by = 66, 380, 104, 296
    k = 0.32
    f.add(g(600 - 110 * k, cy - 189 * k, k, K.sop_paper()[0], boost=1.7))
    f.lab("SOP", "", 600, cy + 68, 120)
    hcard(f, 200, cy, W, H, "worker", "작업자", "SOP를 따라 한다")
    hcard(f, 1000, cy, W, H, "owner", "담당자", "SOP에 맞춰 확인한다")
    hcard(f, 600, by, W, H, "person", "처음 맡은 사람", "SOP로 배운다")
    f.add(arrow([(600 - 56, cy), (200 + W / 2 + 8, cy)]) + arrow([(600 + 56, cy), (1000 - W / 2 - 8, cy)])
          + arrow([(600, cy + 112), (600, by - H / 2 - 8)]))
    return f.fin(0, foot(f, "사람이 바뀌어도 같은 일이 같은 기준으로 끝난다", by + H / 2 + 24))


def n10():
    """10장: SOP 맨 앞의 두 칸. 왼쪽 적용 대상 칸에는 기종이 다른 설비 둘, 오른쪽 담당 역할 칸에는 수행 · 승인 두 역할."""
    f = Fig("새판_10_적용대상_담당역할.svg")
    W, H, r = 540, 306, 56
    for cx, term, q in ((310, "적용 대상", "어느 설비의 어떤 상황에 쓰나"), (890, "담당 역할", "누가 하고 누가 승인하나")):
        y = panel(f, cx, 0, W, H, term, q)
    iy = y + 26 + r
    f.add(disc(220, iy, r, "equip") + disc(400, iy, r, "equip2"))
    f.lab("", "기종마다 부품 자리와 차례가 달라 SOP를 따로 적는다", 310, iy + r + 14, W - 40)
    for x, kind, a, b in ((800, "worker", "수행", "정비 작업자"), (980, "owner", "승인", "보전 책임자")):
        f.add(disc(x, iy, r, kind))
        f.lab(a, b, x, iy + r + 8, 170)
    return f.fin(0, foot(f, "승인할 역할이 적혀 있어야, 그 조치를 누가 승인할지 정해진다", H + 30))


def three(name, spec, last=None):
    """11 · 13장: 같은 꼴 · 같은 폭의 칸 셋. 칸 머리에 용어와 물음, 칸 안에 아이콘 하나와 보기 한 줄."""
    f = Fig(name)
    W, H, r = 350, 292, 62
    for cx, (term, q, kind, ex) in zip(XS3, spec):
        y = panel(f, cx, 0, W, H, term, q)
        if kind:
            f.add(disc(cx, y + 24 + r, r, kind))
        else:
            f.add([circle(cx, y + 24 + r, r, fill=PALE, stroke="none", sw=0)] + g(cx, y + 24 + r, 1.24, K.gauge(ON, r=36, ang=-82, band=True), boost=0.85))
        f.lab("", ex, cx, y + 24 + 2 * r + 16, W - 30)
    return f.fin(0, foot(f, last, H + 30) if last else H)


def n11():
    return three("새판_11_시작전_세가지.svg",
                 (("작업 전제 조건", "작업을 시작할 여건이 됐는가", "calendar", "생산 계획상 설비를 세워도 되는 때"),
                  ("안전 조건", "사람이 다치지 않을 상태인가", "lock", "설비를 세우고 잠근 뒤"),
                  ("준비사항", "필요한 것을 갖췄는가", "tools", "공구 · 부품 · 보호구")))


def n12():
    """12장: 같은 꼴의 원판 셋을 한 방향 화살표로 잇는다. 세운 설비(위험 표시) → 자물쇠(파란 테두리) → 손대는 사람."""
    f = Fig("새판_12_잠금.svg")
    xs, r, cy = (200, 600, 1000), 96, 96
    spec = (("세운 설비", "누군가 다시 켤 수 있다", "equip"), ("잠금", "전원을 내리고 밸브를 닫아 / 자물쇠를 채우고 남은 압력을 뺀다", "lock"), ("작업", "켜지지 않는지 / 확인한 뒤 손댄다", "work"))
    for i, (x, (nm, d, kind)) in enumerate(zip(xs, spec)):
        f.add(disc(x, cy, r, kind, edge=nm == "잠금"))
        f.lab(nm, d, x, cy + r + 22, 350, strong=nm == "잠금")
        if i:
            f.add(arrow([(xs[i - 1] + r + 14, cy), (x - r - 14, cy)]))
    f.add(g(xs[0] + 74, cy - 70, 0.5, K.warn_icon(ON), boost=1.5))
    return f.fin(0, foot(f, "자물쇠는 채운 사람만 풀어, 손대는 동안 아무도 다시 켜지 못한다", cy + r + 22 + 5 + LH_T + 2 * LH_D + 40))


def n13():
    return three("새판_13_하는동안_끝낼때.svg",
                 (("수행 단계", "어떤 차례로 하나", "steps", "번호를 붙여 차례대로 적는다"),
                  ("금지 사항", "하면 안 되는 일은 무엇인가", "ban", "센 물줄기로 핀을 닦지 않는다"),
                  ("완료 확인 기준", "무엇을 보고 끝났다고 하나", "", "다시 잰 값이 기준 안으로 돌아왔다")),
                 "보기에 깨끗한지가 아니라, 다시 잰 값으로 끝났는지 판정한다")


def n14():
    """14장: SOP 한 편의 수행 단계 세 줄. 맨 왼쪽의 표시(조건 · 순서)가 줄의 갈래이고, 조건 문장 줄만 파란 테두리다."""
    f = Fig("새판_14_순서와조건.svg")
    tops, h, w, x0 = (56, 152, 248), 80, 660, 400
    f.lab("정비 작업 SOP의 수행 단계", "", x0 + w / 2, 0, 460)
    K.steps13(f, x0, w, tops, h, ("설비가 멈춰 있고 잠겨 있을 때만 덮개를 연다", "덮개를 연 다음에 정해진 방향으로 핀을 닦는다", "덮개를 닫고 잠금을 푼 다음에 설비를 다시 돌려 냉각 효율을 잰다"))
    f.lab("조건", "「~일 때만 한다」", 230, tops[0] + h / 2 - (LH_T + LH_D) / 2 - 6, 260, strong=True)
    f.lab("순서", "「~한 다음에 한다」", 230, (tops[1] + tops[2] + h) / 2 - (LH_T + LH_D) / 2 - 6, 260)
    f.add([path(f"M {x0 - 14},{tops[1] + 6} L {x0 - 26},{tops[1] + 6} L {x0 - 26},{tops[2] + h - 6} L {x0 - 14},{tops[2] + h - 6}", sw=3)])
    return f.fin(0, foot(f, "순서는 적힌 대로 따르면 되고, 조건은 그때의 설비 상태를 봐야 한다", tops[2] + h + 32))


def n15():
    """15장: 가운데 설비 한 대에 두 곳의 조작이 함께 닿는다. 왼쪽은 내려오는 명령(서버), 오른쪽은 설비 옆 패널 앞의 사람. 설비 위에 위험 표시."""
    f = Fig("새판_15_두곳의조작.svg")
    cy, r, LX, RX = 130, 84, 220, 980
    K.source(f, LX, cy, "auto", 1.35)
    K.source(f, RX, cy, "local", 1.35)
    f.add(disc(600, cy, r, "equip", edge=True))
    f.add(arrow([(LX + 140, cy), (600 - r - 14, cy)]) + arrow([(RX - 140, cy), (600 + r + 14, cy)]))
    f.add(g(600, cy - r - 46, 0.62, K.warn_icon(ON), boost=1.4))
    f.lab("내려오는 명령", "승인되면 시스템이 / 설비로 명령을 보낸다", LX, cy + 82, 340)
    f.lab("설비 옆의 직접 조작", "사람이 패널에서 / 손으로 조작한다", RX, cy + 82, 340)
    f.lab("같은 설비", "", 600, cy + r + 14, 200)
    return f.fin(cy - r - 46 - 30, foot(f, "설비 옆 사람이 조작하는 동안에는, 그 사람이 모르는 사이에 설비가 움직이지 않게 명령을 보내지 않는다", cy + 82 + 5 + LH_T + 2 * LH_D + 40))


def n16():
    """16장: 같은 꼴 · 같은 폭의 장면 칸 셋. 칸마다 위쪽에 조작이 오는 곳, 아래쪽에 같은 설비, 둘을 잇는 화살표 하나."""
    f = Fig("새판_16_운전모드.svg")
    W, H = 320, 216
    descs = ("사람이 조작하지 않고 / 명령대로 움직인다","운전 화면에서 / 사람이 조작한다", "설비 옆 패널에서 / 사람이 조작한다")
    for cx, (mode, nm), d in zip(XS3, MODES, descs):
        f.add(box(cx - W / 2, 0, W, H))
        K.source(f, cx, 58, mode)
        f.add(arrow([(cx, 112), (cx, 136)]) + disc(cx, 174, 34, "equip"))
        f.lab(nm, d, cx, H + 8, W)
    y = H + 8 + 5 + LH_T + 2 * LH_D + 36   # 칸 아래 라벨과 굵은 결론 줄 사이를 다른 장의 결론 줄 틈만큼
    y = foot(f, "사람이 직접 조작하는 원격 수동 · 현장 제어에서는, 설비가 내려오는 명령을 받지 않는다", y)
    f.lab("", "모드를 몇 가지로 나누고 무엇이라 부르는지는 설비마다 다르다", 600, y + 8, 800)
    return f.fin(0, y + 8 + 2 * LH_D + 6)


def n17():
    """17장: 두 행의 표. 행마다 조치의 종류(보기와 함께) · 하는 방식 · SOP에 적힌 조건, 굵은 세로줄 오른쪽에 그 조건을 따지는 때.
    위 행(원격 조치)의 오른쪽 칸만 파란 글이다."""
    f = Fig("새판_17_조치의두종류.svg")
    cols = (230, 290, 250, 360)
    x = (1200 - sum(cols)) / 2
    rows = ((("원격 조치", "예: 팬 최대 운전"), ("명령을 내려보낸다", "승인되면 시스템이"), "원격 자동일 때만", ("조치를 고를 때", "설비가 지금 원격 자동이어야 한다")),
            (("정비 요청", "예: 쿨러 핀 세척"), ("사람이 손으로 한다", "요청을 받아 설비 옆에서"), "설비를 세우고 잠근 뒤에만", ("작업을 시작하기 전", "고른 뒤에 설비를 세우고 잠그면 된다")))
    _, cys, bot = dtable(f, x, 0, cols, ("조치의 종류", "하는 방식", "SOP에 적힌 조건", "조건을 따지는 때"), rows, rh=104, hh=58, gap=14)
    # 아래 행의 「설비를 세우고 잠근 뒤에만」은 칸 폭에 한 줄로 들지 않는다. 라벨 폭을 줄여 「설비를 세우고 / 잠근 뒤에만」으로 끊기게 하고,
    # 두 줄 높이로 행 세로 가운데에 둔다(dtable은 이름을 한 줄로 보고 자리를 잡는다).
    k = next(i for i, r in enumerate(f.raw) if r[0] == "설비를 세우고 잠근 뒤에만")
    t, d, cx, _, _, s = f.raw[k]
    f.raw[k] = (t, d, cx, cys[1] - LH_T - 6, 195, s)
    return f.fin(0, bot)


def n18():
    """18장: 옅은 하늘색 띠(클래스 층) 위에 같은 꼴의 클래스 카드 넷, 카드 사이 화살표 위에 관계 이름. 고장 유형 아래에 원인 카드.
    조치 방법 · 작업 단계 카드만 파랗고, 그 아래에 앞에서 부르던 이름을 짝으로 둔다."""
    f = Fig("새판_18_조치방법_작업단계.svg")
    xs, W, CH, cy, cy2 = (105, 435, 765, 1095), K.CW16, K.CH16, 130, 296
    f.add(K.band_rect(0, cy2 + CH / 2 + 20, PALE))
    for x, nm in zip(xs, ("고장 유형", "조치 방법", "작업 단계", "근거 문서")):
        hot = nm in ("조치 방법", "작업 단계")
        hcard(f, x, cy, W, CH, "none", nm, ring=True, hot=hot, strong=hot)
    a = [(xs[i] + W / 2 + 8, xs[i + 1] - W / 2 - 8) for i in range(3)]
    for (x1, x2), nm in zip(a, ("근본 해결된다", "단계를 가진다", "참조한다")):
        f.add(arrow([(x1, cy), (x2, cy)]))
        f.lab(nm, "", (x1 + x2) / 2, cy - 74, 180)
    f.lab("완화된다", "", (a[0][0] + a[0][1]) / 2, cy - 74 - LH_T - 4, 180)
    hcard(f, xs[0], cy2, W, CH, "none", "원인", ring=True)
    f.add(arrow([(xs[0], cy2 - CH / 2 - 8), (xs[0], cy + CH / 2 + 8)]))
    f.lab("일으킨다", "", xs[0] + 78, (cy + cy2) / 2 - 19, 110)
    dy = cy + CH / 2 + 12
    lx = xs[1] - 75
    f.lab("", "지금까지 조치라 부른 클래스 / SOP 한 편이 조치 방법의 인스턴스 하나", xs[1] + 57, dy, 260)   # 「없앤다」 세로선에 붙지 않게 카드 가운데보다 오른쪽
    f.lab("", "SOP의 수행 단계 하나가 / 작업 단계의 인스턴스 하나", xs[2], dy, 280)
    f.add([line(lx, cy + CH / 2 + 4, lx, cy2, sw=5)] + arrow([(lx, cy2), (xs[0] + W / 2 + 8, cy2)]))
    f.lab("없앤다", "", (xs[0] + W / 2 + lx) / 2, cy2 - 46, 120)
    return f.fin(0, foot(f, "클래스와 관계의 이름은 한 예이고, 회사마다 다르게 정할 수 있다", cy2 + CH / 2 + 20 + 26))


def n19():
    """19장: 시간 띠 그림(고장 전의 예방 조치만 파랗다). 조각은 만들기_카드.py의 u17."""
    f = K.u17()
    f.name = "새판_19_예방조치.svg"
    return f


def n20():
    """20장: 고장 유형 하나에서 관계를 따라 조치 방법 둘 → 작업 단계 → 근거 문서 하나까지 가는 길. 위 줄의 화살표만 파랗고 번호가 붙는다.
    관계 이름은 그 화살표 바로 위(아래 줄은 바로 아래)에 붙인다."""
    f = Fig("새판_20_따라가기.svg")
    xs, ws, H, y1, y2 = (124, 468, 804, 1109), (236, 186, 186, 170), 96, 120, 310
    my = (y1 + y2) / 2
    icard(f, xs[0], my, ws[0], H + 12, "고장 유형", "쿨러 냉각 성능 상실")
    icard(f, xs[3], my, ws[3], H + 12, "근거 문서", "정비 매뉴얼")
    for y, nm in ((y1, "팬 최대 운전"), (y2, "쿨러 핀 세척")):
        icard(f, xs[1], y, ws[1], H, "조치 방법", nm)
        icard(f, xs[2], y, ws[2], H, "작업 단계", "단계 1~3")
    L1, R1 = xs[0] + ws[0] / 2, xs[1] - ws[1] / 2
    L2, R2 = xs[1] + ws[1] / 2, xs[2] - ws[2] / 2
    L3, R3 = xs[2] + ws[2] / 2, xs[3] - ws[3] / 2
    bx, ex = L1 + 22, R3 - 18
    for y, col in ((y2, NAVY), (y1, BLUE)):
        f.add([line(L1 + 4, my, bx, my, stroke=col, sw=5), line(bx, my, bx, y, stroke=col, sw=5)] + arrow([(bx, y), (R1 - 8, y)], col))
        f.add(arrow([(L2 + 8, y), (R2 - 8, y)], col))
        f.add([line(L3 + 4, y, ex, y, stroke=col, sw=5), line(ex, y, ex, my, stroke=col, sw=5)] + arrow([(ex, my), (R3 - 8, my)], col))
    ly = y1 - 24 - LH_T - LH_D - 5
    f.lab("①", "완화된다", (bx + 10 + R1) / 2, ly, R1 - bx - 12)
    f.lab("②", "단계를 가진다", (L2 + R2) / 2, ly, R2 - L2 - 4)
    f.lab("③", "참조한다", (L3 + ex - 10) / 2, ly, ex - L3 - 12)
    f.lab("", "근본 / 해결된다", (bx + 10 + R1) / 2, y2 + 22, R1 - bx - 12)
    return f.fin(ly, y2 + 22 + 2 * LH_D + 8)


def n21():
    """21장: 조치 후보 셋 → 체(허용 조건) → 남은 둘 → 저울(선택 근거) → 고른 하나 → 담당자의 한 방향 흐름. 후보 카드의 수가 줄어든다."""
    f = Fig("새판_21_허용조건_선택근거.svg")
    xs, cy = (75, 275, 480, 690, 890, 1100), 150
    top, bot = K.flow4(f, xs, cy)
    ty = top - 22 - 5 - LH_T - LH_D
    f.lab("허용 조건", "지금 해도 되나", xs[1], ty, 300, strong=True)
    f.lab("선택 근거", "무엇이 나은가", xs[3], ty, 260, strong=True)
    f.lab("조치 후보", "", xs[0], bot + 20, 170)
    f.lab("담당자", "", xs[5], bot + 20, 170)
    return f.fin(ty, foot(f, "안 되는 후보를 먼저 빼고, 남은 후보만 견준다", bot + 20 + 5 + LH_T + 44))


# ───────────────────────── 2단원(23~38장) ─────────────────────────

SENT = "팬을 오래 돌렸으면 피한다"


def n23():
    """23장: 왼쪽 SOP 한 장의 조건 문장 한 줄(파란 테두리)에서 가는 선 셋이 오른쪽 같은 폭의 물음 칸 셋에 닿는다. 칸마다 빈 점선 칸."""
    f = Fig("새판_23_글로적은조건.svg")
    PX, PW, PH = 40, 430, 336
    f.add([rect(PX, 0, PW, PH, 12, fill=WHITE, sw=3.5)])
    f.lab("팬 최대 운전 SOP", "", PX + PW / 2, 16, PW - 60)
    f.add([line(PX + 22, 64, PX + PW - 22, 64, stroke=GREY, sw=2.5)])
    for k, y in enumerate((90, 232, 264, 296)):
        f.add([circle(PX + 34, y, 5, fill=GREY, stroke="none", sw=0), line(PX + 54, y, PX + PW - (60, 60, 130, 90)[k], y, stroke=GREY, sw=5)])
    by = 154
    f.add([rect(PX + 22, by - 36, PW - 44, 72, 14, fill=PALE, stroke=BLUE, sw=4.5)])
    f.lab(SENT, "", PX + PW / 2, by - 19, PW - 70)
    CX0, CW_, CH = 640, 520, 80
    ys = (48, 168, 288)
    bus = 560
    f.add([line(PX + PW - 22 + 8, by, bus, by, sw=2.5), line(bus, ys[0], bus, ys[2], sw=2.5), circle(PX + PW - 22 + 8, by, 4.5, fill=NAVY, sw=1)])
    for y, q in zip(ys, ("어느 값을 보나", "얼마부터가 「오래」인가", "「피한다」는 무슨 답인가")):
        f.add([line(bus, y, CX0 - 8, y, sw=2.5)] + box(CX0, y - CH / 2, CW_, CH, r=18) + dash_rect(CX0 + CW_ - 170, y - 22, 150, 44, BLUE, 3, 8, 6, r=10))
        f.lab(q, "", CX0 + (CW_ - 180) / 2, y - 19, CW_ - 200)
    return f.fin(0, foot(f, "빈 칸은 읽는 사람이 저마다 채운다", PH + 30))


def n24():
    """24장: 조건 문장 한 줄을 읽은 AI 에이전트가 물을 때마다 다른 답을 내고, 그 답을 받은 담당자 앞의 「맞춰 볼 기준」 칸은 비어 있다."""
    f = Fig("새판_24_AI에게물으면.svg")
    cy, ys = 150, (80, 220)
    tcard(f, 190, cy, 340, 76, SENT, hot=True)
    f.add(arrow([(190 + 170 + 8, cy), (470 - 62, cy)]) + disc(470, cy, 54, "agent"))
    f.lab("AI", "글에 없는 기준은 / 짐작으로 채운다", 470, cy + 62, 240)
    bx = 560
    f.add([line(470 + 58, cy, bx, cy, sw=5), line(bx, ys[0], bx, ys[1], sw=5)])
    for y, (a, b) in zip(ys, (("해도 된다", "한 번 물었을 때"), ("피해야 한다", "다시 물었을 때"))):
        f.add(arrow([(bx, y), (760 - 130 - 8, y)]))
        tcard(f, 760, y, 260, 84, a, b)
    ex = 930
    f.add([line(760 + 134, ys[0], ex, ys[0], sw=5), line(760 + 134, ys[1], ex, ys[1], sw=5), line(ex, ys[0], ex, ys[1], sw=5)] + arrow([(ex, cy), (1070 - 60, cy)]))
    f.add(disc(1070, cy, 52, "owner"))
    f.lab("담당자", "", 1070, cy + 58, 160)
    f.add(dash_rect(950, 290, 240, 76, BLUE, 4, 10, 8, r=20))
    f.lab("맞춰 볼 기준", "비어 있다", 1070, 328 - (LH_T + LH_D) / 2 - 6, 220)
    return f.fin(0, 366)


def n25():
    """25장: 위의 조건 문장 한 줄이 아래 같은 꼴의 채워진 칸 셋(어느 값을 · 무엇과 견줘 · 무슨 답을)으로 내려온다."""
    f = Fig("새판_25_견줄값으로.svg")
    xs, W, H = (216, 600, 984), 340, 124
    tcard(f, 600, 40, 480, 76, SENT)
    f.add([line(600, 82, 600, 112, sw=5), line(xs[0], 112, xs[2], 112, sw=5)])
    top = 150
    for x, (q, a) in zip(xs, (("어느 값을", "연속 운전 시간"), ("무엇과 견줘", "24시간을 넘으면"), ("무슨 답을", "피한다"))):
        f.add(arrow([(x, 112), (x, top - 8)]))
        if a == "피한다":
            f.add([rect(x - W / 2, top, W, H, 20, fill=WHITE, stroke="none", sw=0)] + dash_rect(x - W / 2, top, W, H, NAVY, 3, 10, 7, r=20))
            y = top + H / 2 - (26 + LH_T) / 2 - 6
            f.lab("", f"**{q}**", x, y, W - 16)
            f.lab(a, "", x, y + 26, W - 16)
            f.lab("", "아직 흐린 말", x, top + H + 8, W)
        else:
            icard(f, x, top + H / 2, W, H, q, a, hot=True)
    return f.fin(0, foot(f, "연속 운전 시간이 24시간을 넘으면 피한다", top + H + 8 + LH_D + 22))


def n26():
    """26장: 결정표 하나의 생김새. 머리 띠에 답을 정할 물음, 그 아래 왼쪽 입력 열 둘과 오른쪽 출력 열 하나, 빈 행 셋."""
    f = Fig("새판_26_DMN_생김새.svg")
    x, w, ow = 230, 740, 250
    f.add([rect(x, 0, w, 66, 14, fill=LIGHT, sw=3)])
    f.lab("답을 정할 물음", "", x + w / 2, 33 - 19, 400)
    iw = w - ow
    f.add([rect(x, 80, iw - 4, 56, 10, fill=GREY, stroke="none", sw=0), rect(x + iw + 4, 80, ow - 4, 56, 10, fill=GREY, stroke="none", sw=0)])
    f.lab("입력", "", x + iw / 2, 108 - 19, 200)
    f.lab("출력", "", x + iw + ow / 2, 108 - 19, 200)
    y = 148
    for i in range(3):
        f.add([rect(x, y, w, 60, 12, fill=WHITE, sw=2.5), line(x + iw / 2, y + 10, x + iw / 2, y + 50, stroke=GREY, sw=2), line(x + iw, y, x + iw, y + 60, sw=3)])
        y += 70
    return f.fin(0, foot(f, "조건을 한 표에 모으면 빠진 경우와 서로 부딪히는 경우가 눈에 보인다", y - 10 + 30))


def n27():
    """27장: 맨 위 조건 한 줄이 같은 폭 · 같은 꼴의 두 칸으로 갈라 내려간다. 왼쪽 SOP 칸은 그 조건이 든 단계 한 줄,
    오른쪽 DMN 칸은 표의 머리와 두 행(원격 자동이면 할 수 있다 · 원격 수동이나 현장 제어면 할 수 없다)."""
    f = Fig("새판_27_SOP와DMN.svg")
    LX, RX, W, T = 295, 905, 550, 124
    tcard(f, 600, 34, 560, 68, "원격 조치는 운전 모드가 원격 자동일 때만", hot=True)
    f.add([line(600, 74, 600, 96, sw=5), line(LX, 96, RX, 96, sw=5)] + arrow([(LX, 96), (LX, T - 8)]) + arrow([(RX, 96), (RX, T - 8)]))
    y = T + 12 + 5 + LH_T + LH_D + 12
    rh, step = 54, 64
    r1, r2, r3 = y + 18, y + 18 + step, y + 18 + 2 * step
    H = r3 + rh + 18 - T
    for cx, nm, d in ((LX, "SOP", "사람이 따라 할 차례 · 조치를 실제로 하기 바로 앞에 본다"), (RX, "DMN", "값으로 판정하는 표 · 조치를 고를 때 따진다")):
        panel(f, cx, T, W, H, nm, d, strong=False)
    x0, w = LX - W / 2 + 30, W - 60
    f.add([rect(x0, r2, w, rh, 12, fill=WHITE, sw=2.5)])
    f.lab("1 운전 모드가 원격 자동인지 확인한다", "", LX, r2 + rh / 2 - 19, w)
    x0 = RX - W / 2 + 30
    cw_ = w - 170
    f.add([rect(x0, r1, cw_ - 4, rh, 10, fill=GREY, stroke="none", sw=0), rect(x0 + cw_ + 4, r1, 166, rh, 10, fill=GREY, stroke="none", sw=0)])
    f.lab("운전 모드", "", x0 + cw_ / 2, r1 + rh / 2 - 19, cw_ - 16)
    f.lab("원격 조치", "", x0 + cw_ + 85, r1 + rh / 2 - 19, 150)
    for ry, mode, ans in ((r2, "원격 자동", "할 수 있다"), (r3, "원격 수동, 현장 제어", "할 수 없다")):
        f.add([rect(x0, ry, w, rh, 12, fill=WHITE, sw=2.5), line(x0 + cw_, ry, x0 + cw_, ry + rh, sw=3)])
        f.lab(mode, "", x0 + cw_ / 2, ry + rh / 2 - 19, cw_ - 16)
        f.lab(ans, "", x0 + cw_ + 85, ry + rh / 2 - 19, 150)
    return f.fin(0, T + H)


def n28():
    """28장: 위에 결정 카드 하나(용어와 영문, 물음 한 줄), 아래에 같은 꼴 · 같은 폭의 입력 데이터 카드 둘과 결정 카드로 올라가는 화살표."""
    f = Fig("새판_28_결정과입력.svg")
    xs, W, H, DH = (540, 860), 264, 92, 132  # 왼쪽 「입력 데이터」 라벨까지 묶은 덩어리가 가운데에 오게 오른쪽으로 둔다(29장과 같은 무게)
    x0, x1 = xs[0] - W / 2, xs[1] + W / 2
    f.add(box(x0, 0, x1 - x0, DH))
    mx = (x0 + x1) / 2
    f.lab("결정", "Decision", mx, 10, 300, strong=True)
    f.lab("이 조치를 지금 해도 되나", "", mx, 78, 500)
    cy = DH + 62 + H / 2
    for x, kind, nm in zip(xs, ("panel", "stack"), ("운전 모드", "조치의 종류")):
        hcard(f, x, cy, W, H, kind, nm)
        f.add(arrow([(x, cy - H / 2 - 8), (x, DH + 8)]))
    f.lab("입력 데이터", "Input Data", 260, cy - 30, 220, strong=True)
    return f.fin(0, cy + H / 2)


T29X, T29C = 320, (320, 240, 220)
T29H = ("운전 모드", "조치의 종류", "지금 해도 되나")
T29R = (("원격 자동", "원격 조치", "할 수 있다"), ("원격 수동, 현장 제어", "원격 조치", "할 수 없다"), (None, "정비 요청", "할 수 있다"))


def n29():
    """29장: 결정표 하나(조건 열 둘 · 출력 열 하나 · 행 셋). 상관없는 칸은 짧은 가로선. 왼쪽에 결정표 용어, 세 행에 하나씩 닿는 빗살 옆에 규칙 용어."""
    f = Fig("새판_29_결정표와규칙.svg")
    T0 = 64
    xs, cys, bot = dtable(f, T29X, T0, T29C, T29H, T29R, rh=74, hh=58, gap=12)
    cx1 = T29X + T29C[0] + T29C[1]
    for a, b, nm in ((T29X, cx1, "조건"), (cx1, T29X + sum(T29C), "출력")):
        f.lab("", nm, (a + b) / 2, 0, 160)
        f.add([path(f"M {a + 10},{T0 - 6} L {a + 10},{T0 - 14} L {b - 10},{T0 - 14} L {b - 10},{T0 - 6}", sw=2.5)])
    f.lab("결정표", "Decision Table", 150, T0 + 29 - 30, 230, strong=True)
    f.lab("규칙", "Rule", 150, cys[1] - 30, 120, strong=True)
    f.add([line(T29X - 34, cys[0], T29X - 34, cys[2], sw=2.5), line(206, cys[1], T29X - 34, cys[1], sw=2.5)] + [line(T29X - 34, y, T29X - 10, y, sw=2.5) for y in cys])
    f.lab("", "짧은 줄(-)은 그 입력 데이터가 어떤 값이든 상관없다는 뜻", T29X + sum(T29C) / 2, bot + 10, 600)
    return f.fin(0, foot(f, "입력이 한 규칙의 조건에 모두 맞으면, 그 규칙의 출력이 답이 된다", bot + 10 + LH_D + 24))


def cell(f, cx, cy, w, h, text, dashed=False):
    """글 한 줄만 든 흰 칸. dashed면 점선 테두리(아직 흐린 말)."""
    if dashed:
        f.add([rect(cx - w / 2, cy - h / 2, w, h, 14, fill=WHITE, stroke="none", sw=0)] + dash_rect(cx - w / 2, cy - h / 2, w, h, NAVY, 3, 10, 7, r=14))
    else:
        f.add([rect(cx - w / 2, cy - h / 2, w, h, 14, fill=WHITE, sw=2.5)])
    f.lab(text, "", cx, cy - 19, w - 16)


def n30():
    """30장: 같은 폭 · 같은 꼴의 두 물음 칸. 왼쪽 「지금 해도 되나」 칸에는 앞의 표에 풀어 쓴 답 둘이 정식 이름이 되는 줄 둘(할 수 있다 → 허용 · 할 수 없다 → 제외),
    오른쪽 「불리한 점은 없나」 칸에는 앞에서 적어 둔 흐린 말 「피한다」(점선)가 감점(파란 칸)이 되는 줄 하나. 두 칸 아래 꺾쇠와 판단 규칙."""
    f = Fig("새판_30_판단규칙의답.svg")
    LX, RX, W, T, H = 295, 905, 550, 0, 300
    y = panel(f, LX, T, W, H, "지금 해도 되나", "입력 데이터: 운전 모드 · 조치의 종류", strong=False)
    panel(f, RX, T, W, H, "불리한 점은 없나", "입력 데이터: 조치 이름 · 연속 운전 시간", strong=False)
    span = T + H - y
    for cy, old, new in ((y + span / 3, "할 수 있다", "허용"), (y + 2 * span / 3, "할 수 없다", "제외")):
        cell(f, LX - 125, cy, 200, 62, old)
        f.add(arrow([(LX - 25 + 8, cy), (LX + 25 - 8, cy)]))
        cell(f, LX + 125, cy, 200, 62, new)
    cy = y + span / 2
    cell(f, RX - 165, cy, 180, 62, "피한다", dashed=True)
    f.lab("", "흐리던 말", RX - 165, cy + 31 + 8, 190)
    f.add(arrow([(RX - 75 + 8, cy), (RX - 5 - 8, cy)]))
    tcard(f, RX + 125, cy, 250, 118, "감점", "해도 되지만 견줄 때 / 불리하게 계산한다", hot=True, strong=True)
    a, b, by = LX - W / 2, RX + W / 2, T + H + 14
    f.add([path(f"M {a + 12},{by} L {a + 12},{by + 12} L {b - 12},{by + 12} L {b - 12},{by}", sw=3)])
    f.lab("판단 규칙", "두 결정의 답을 정하는 결정표의 규칙", 600, by + 22, 600, strong=True)
    return f.fin(0, by + 22 + 5 + LH_T + LH_D)


def n31():
    """31장: 같은 폭의 수직선 둘. 위는 임계치 하나(24에 빈 점, 24보다 큰 쪽을 굵게), 아래는 범위(하한 · 상한에 채운 점, 사이를 굵게). 오른쪽에 비교 연산자 넷."""
    f = Fig("새판_31_조건칸.svg")
    X0, X1, PA, PB, y1, y2 = 250, 940, 430, 820, 96, 316
    for y in (y1, y2):
        f.add(arrow([(X0, y), (X1, y)], GREY, sw=5, size=16))
    f.lab("임계치 하나", "", 100, y1 - 19, 190)
    f.lab("연속 운전 시간 > 24", "감점", (PA + X1) / 2, y1 - 22 - 5 - LH_T - LH_D, 330)
    f.add([line(PA + 14, y1, X1 - 30, y1, sw=11), circle(PA, y1, 13, fill=WHITE, stroke=BLUE, sw=5)])
    f.lab("24", "", PA, y1 + 20, 60)
    f.lab("딱 24시간이면 감점이 아니다", "", PA + 60, y1 + 54, 400, strong=True)
    f.lab("범위", "Range", 100, y2 - 30, 190)
    f.lab("하한 ≤ 값 ≤ 상한", "", (PA + PB) / 2, y2 - 22 - 5 - LH_T, 330)
    f.add([line(PA, y2, PB, y2, sw=11), circle(PA, y2, 13, fill=NAVY, sw=1), circle(PB, y2, 13, fill=NAVY, sw=1)])
    f.lab("하한", "", PA, y2 + 20, 100)
    f.lab("상한", "", PB, y2 + 20, 100)
    my = (y1 + y2) / 2
    f.add(box(960, my - 66, 236, 132, r=18))
    f.lab("비교 연산자", "Comparison Operator", 1078, my - 58, 226)
    f.lab(">   ≥   <   ≤", "", 1078, my + 14, 200)
    f.lab("", "채운 점은 넣고 빈 점은 뺀다", (X0 + X1) / 2, y2 + 68, 400)
    return f.fin(y1 - 22 - 5 - LH_T - LH_D, y2 + 68 + 5 + LH_D)


def n32():
    """32장: 위 묶음(한 행)은 그리고, 아래 묶음(두 행)은 또는. 위 행의 운전 모드 칸에 쉼표로 모아 적은 두 값을 아래에서 두 행으로 풀어 적었다."""
    f = Fig("새판_32_그리고또는.svg")
    w, rh = sum(T29C), 74
    _, c1, b1 = dtable(f, T29X, 0, T29C, None, (("원격 수동, 현장 제어", "원격 조치", "제외"),), rh=rh)
    f.lab("두 조건이 모두 맞아야 제외", "", T29X + w / 2, b1 + 22, 500)
    t2 = b1 + 22 + 5 + LH_T + 40
    _, c2, b2 = dtable(f, T29X, t2, T29C, None, (("원격 수동", "원격 조치", "제외"), ("현장 제어", "원격 조치", "제외")), rh=rh, gap=12)
    f.lab("두 규칙 가운데 하나만 맞아도 제외", "조건 칸 하나에 쉼표로 모아 적어도 뜻이 같다", T29X + w / 2, b2 + 22, 560)
    for top, bot in ((0, b1), (t2, b2)):
        f.add([rect(T29X - 12, top - 12, w + 24, bot - top + 24, 20, fill="none", stroke=GREY, sw=3)])
    f.lab("그리고", "한 규칙 안의 조건", 160, c1[0] - 30, 220)
    f.lab("또는", "규칙을 나눈 조건", 160, (c2[0] + c2[1]) / 2 - 30, 220)
    return f.fin(-12, b2 + 22 + 5 + LH_T + LH_D)


ROW0 = "원격 수동, 현장 제어 · 원격 조치 → 제외"
CASES = (("누락", "맞는 규칙이 없다", "원격 자동 · 원격 조치", ()),
         ("중복", "같은 경우를 같은 답으로 또 적었다", "현장 제어 · 원격 조치", (ROW0, "!현장 제어 · 원격 조치 → 제외")),
         ("상충", "다른 답의 규칙이 함께 맞는다", "현장 제어 · 원격 조치", (ROW0, "!원격 조치 → 허용")))


def n33():
    """33장: 맨 위에 처음 적은 행 하나(실선). 그 아래 세 경우(누락 · 중복 · 상충)를 같은 꼴의 가로 줄 셋으로 둔다. 줄마다 왼쪽에 용어와 뜻,
    가운데에 입력, 오른쪽에 그 입력에 맞은 행. 누락 줄은 맞은 행 자리가 빈 점선 칸이고, 실선은 처음 적은 행 · 점선은 나중에 더한 행이다."""
    f = Fig("새판_33_누락중복상충.svg")
    T, H, P, X0, WW, RX, RW, RH = 106, 114, 124, 8, 1184, 664, 506, 40
    f.add([rect(RX, 0, RW, 44, 12, fill=WHITE, sw=2.5)])
    f.lab("", ROW0, RX + RW / 2, 22 - 16, RW - 16)
    f.lab("", "결정표에 처음 적은 규칙 하나", 470, 22 - 11, 330)
    f.lab("", "입력: 운전 모드와 조치의 종류", 470, T - 42, 330)
    f.lab("", "그 입력에 맞은 규칙", RX + RW / 2, T - 42, 300)
    for i, (nm, d, inp, hits) in enumerate(CASES):
        cy = T + i * P + H / 2
        f.add(box(X0, cy - H / 2, WW, H, r=20) + [line(x, cy - H / 2 + 16, x, cy + H / 2 - 16, stroke=GREY, sw=2.5) for x in (300, 640)])
        f.lab(nm, d, 154, cy - 31, 280, strong=True)
        f.lab("", inp, 470, cy - 16, 330)
        if hits:
            for k, t in enumerate(hits):
                y = cy - RH - 5 + k * (RH + 10)
                if t.startswith("!"):
                    f.add(dash_rect(RX, y, RW, RH, NAVY, 3, 10, 7, r=12))
                else:
                    f.add([rect(RX, y, RW, RH, 12, fill=WHITE, sw=2.5)])
                f.lab("", t.lstrip("!"), RX + RW / 2, y + RH / 2 - 16, RW - 16)
        else:
            f.add([rect(RX, cy - RH / 2, RW, RH, 12, fill=LIGHT, stroke="none", sw=0)])
            f.lab("", "맞은 규칙 없음", RX + RW / 2, cy - 16, 300)
    bot = T + 2 * P + H
    f.lab("", "실선은 처음 적은 규칙, 점선은 나중에 더한 규칙", RX + RW / 2, bot + 8, 500)
    return f.fin(0, bot + 8 + LH_D + 4)


HP3 = (("Unique", "겹치는 규칙을 두지 않는다", "겹치면 결정표를 고친다", "xv"), ("Priority", "답의 우선순위로 하나를 고른다", "순위가 높은 답 하나", "xv"),
       ("Collect", "맞은 답을 모두 낸다", "빠짐없이 모을 때", "mm"))


def mark(cx, cy, r, k):
    """작은 답 표시: x = 제외(흰 원과 ✕), v = 허용(흰 원과 체크), m = 감점(하늘색 원과 빼기 줄)."""
    if k == "x":
        return K.cross_badge(cx, cy, r)
    if k == "v":
        return K.check_badge(cx, cy, r, fill=WHITE)
    return [circle(cx, cy, r, fill=PALE, stroke=NAVY, sw=4), line(cx - r * 0.45, cy, cx + r * 0.45, cy, stroke=NAVY, sw=5)]


def hp34(f, x, my, nm, hits):
    """34장 칸 안 작은 그림: 함께 맞은 두 행(둘 다 실선, 오른쪽 끝에 그 행의 답 표시) → 나오는 것."""
    for k, m in enumerate(hits):
        y = my - 39 + k * 44
        f.add([rect(x - 126, y, 124, 34, 11, fill=WHITE, stroke=NAVY, sw=2.5)]
              + [rect(x - 116 + i * 30, y + 11, 22, 12, 6, fill=GREY, stroke="none", sw=0) for i in range(2)] + mark(x - 24, y + 17, 12, m))
    f.add(arrow([(x + 14, my), (x + 48, my)], sw=4, size=14))
    if nm == "Unique":
        f.add(g(x + 96, my, 0.5, K.tools_icon(ON)))
    elif nm == "Collect":
        f.add(mark(x + 82, my, 17, "m") + mark(x + 124, my, 17, "m"))
    else:
        f.add(mark(x + 92, my, 17, "x"))


def n34():
    """34장: 위에 두 갈래 머리(하나만 낸다 · 모두 모은다),그 아래 같은 꼴 · 같은 폭의 칸 셋(Unique · Priority | Collect).
    칸마다 이름 / 뜻 한 줄 / 겹친 두 행에서 무엇이 나오는지의 작은 그림 / 쓰는 때 굵은 한 줄."""
    f = Fig("새판_34_HitPolicy.svg")
    xs, W, T, H = (200, 600, 1000), 350, 70, 290
    for a, b, t in ((xs[0] - W / 2, xs[1] + W / 2, "하나만 낸다"),(xs[2] - W / 2, xs[2] + W / 2, "모두 모은다")):
        f.lab(t, "", (a + b) / 2, 0, 300)
        f.add([path(f"M {a + 10},{T - 12} L {a + 10},{T - 24} L {b - 10},{T - 24} L {b - 10},{T - 12}", sw=3)])
    for x, (nm, d, when, hits) in zip(xs, HP3):
        f.add(box(x - W / 2, T, W, H))
        f.lab(nm, "", x, T + 14, W - 20, strong=True)
        f.lab("", d, x, T + 54, W - 10)
        hp34(f, x, T + 152, nm, hits)
        f.lab(when, "", x, T + H - 56, W - 10)
    ly = T + H + 30
    for cx, k, nm in ((420, "x", "제외"), (600, "v", "허용"), (780, "m", "감점")):
        f.add(mark(cx - 36, ly, 13, k))
        f.lab("", nm, cx + 14, ly - 11, 70)
    return f.fin(0, ly + 18)


def n35():
    """35장: 같은 폭의 세로 줄 둘. 줄마다 위에서 아래로 물음 → 입력 → Hit Policy(작은 결정표와 이름 · 뜻) → 출력의 네 단을 같은 높이로."""
    f = Fig("새판_35_물음에맞춰.svg")
    W = 520
    spec = ((300, "지금 해도 되나", ("입력 데이터: 운전 모드 · 조치의 종류",), "Priority", "함께 맞으면 제외가 먼저", "허용 · 제외 가운데 하나"),
            (900, "불리한 점은 없나", ("입력 데이터: 조치 이름 · 연속 운전 시간",), "Collect", "맞은 감점을 모두", "감점 목록"))
    T = 0
    for cx, q, ins, hp, d, o in spec:
        tcard(f, cx, T + 32, W, 64, q)
        f.add(arrow([(cx, T + 70), (cx, T + 94)], sw=4, size=14))
        f.add([rect(cx - 220, T + 100, 440, 60, 14, fill=WHITE, sw=2.5)])
        f.lab(ins[0], "", cx, T + 130 - 19, 430)
        f.add(arrow([(cx, T + 166), (cx, T + 190)], sw=4, size=14))
        f.add(box(cx - W / 2, T + 196, W, 104, r=20) + disc(cx - W / 2 + 60, T + 248, 34, "rules"))
        f.lab(hp, d, cx + 46, T + 248 - (LH_T + nlines(d) * LH_D) / 2 - 6, W - 120, strong=True)
        f.add(arrow([(cx, T + 306), (cx, T + 330)], sw=4, size=14))
        f.add([rect(cx - 220, T + 336, 440, 60, 14, fill=WHITE, sw=2.5)])
        f.lab(o, "", cx, T + 366 - 19, 420)
    return f.fin(0, T + 396)


def n36():
    """36장: 맨 위 머리 칸에 지금 입력 한 줄. 그 아래 후보 둘을 행으로 두는 판정표(지금 해도 되나 · 불리한 점은 없나 · 맞은 규칙). 감점 칸만 파란 칸.
    아래 줄에 「허용」의 뜻을 잇는 두 칸(고를 수 있다는 뜻 → 설비를 세우고 잠그는 일은 작업을 시작하기 전에)."""
    f = Fig("새판_36_후보판정.svg")
    f.add([rect(210, 0, 780, 56, 18, fill=WHITE, sw=3)])
    f.lab("지금: 운전 모드 원격 자동 · 연속 운전 시간 30시간", "", 600, 28 - 19, 750)
    RX, cols, H = 372, (170, 190, 430), 84
    rows = ((150, "fan", "팬 최대 운전", "허용", "!감점", ("원격 자동 · 원격 조치 → 허용", "팬 최대 운전 · 연속 운전 24시간 초과 → 감점")),
            (250, "wash", "쿨러 핀 세척", "허용", "감점 없음", ("정비 요청 → 허용",)))
    f.lab("", "지금 해도 되나", RX + cols[0] / 2, 68, 164)
    f.lab("", "불리한 점은 없나", RX + cols[0] + cols[1] / 2, 68, 184)
    f.lab("", "맞은 규칙", RX + cols[0] + cols[1] + cols[2] / 2, 68, 200)
    for cy, kind, nm, a, b, c in rows:
        hcard(f, 180, cy, 290, H, kind, nm, {"fan": "원격 조치", "wash": "정비 요청"}[kind])
        f.add(arrow([(180 + 145 + 8, cy), (RX - 8, cy)]) + [rect(RX, cy - H / 2, sum(cols), H, 16, fill=WHITE, sw=2.5)])
        x = RX
        for k, (cw_, v) in enumerate(zip(cols, (a, b))):
            if k:
                f.add([line(x, cy - H / 2 + 14, x, cy + H / 2 - 14, stroke=GREY, sw=2)])
            if v.startswith("!"):
                f.add([rect(x + 22, cy - 25, cw_ - 44, 50, 12, fill=PALE, stroke=BLUE, sw=4)])
            f.lab(v.lstrip("!"), "", x + cw_ / 2, cy - 19, cw_ - 50)
            x += cw_
        f.add([line(x, cy - H / 2 + 14, x, cy + H / 2 - 14, stroke=GREY, sw=2)])
        f.lab("", " / ".join(c), x + cols[2] / 2, cy - len(c) * LH_D / 2 - 3, cols[2] - 20)
    by, bh = 376, 96
    ax, aw, gap = RX + cols[0] / 2, 320, 64
    f.add(arrow([(ax, 250 + H / 2 + 4), (ax, by - bh / 2 - 8)], BLUE))
    tcard(f, ax, by, aw, bh, "허용은 고를 수 있다는 뜻", hot=True)
    b0, b1 = ax + aw / 2 + gap, RX + sum(cols)
    f.add(arrow([(ax + aw / 2 + 8, by), (b0 - 8, by)]))
    tcard(f, (b0 + b1) / 2, by, b1 - b0, bh, "설비를 세우고 잠그는 일", "작업을 시작하기 전에 SOP대로 한다")
    return f.fin(0, by + bh / 2)


def n37():
    """37장: 왼쪽에서 오른쪽으로 답 → 맞은 규칙 → 근거 문서의 한 문장. 화살표 위에 그 화살표가 답하는 물음. 앞 장 판정에서 팬 최대 운전에 붙은 감점을 따라간다."""
    f = Fig("새판_37_맞은규칙과근거.svg")
    cy, H = 150, 112
    icard(f, 90, cy, 150, H, "답", "감점")
    icard(f, 565, cy, 500, H, "맞은 규칙", "팬 최대 운전 · 연속 운전 24시간 초과 → 감점", hot=True)
    icard(f, 1055, cy, 270, H, "근거 문서", "정비 매뉴얼의 한 문장")
    f.add(arrow([(165 + 8, cy), (315 - 8, cy)]) + arrow([(815 + 8, cy), (920 - 8, cy)]))
    f.lab("", "어느 규칙이 / 맞았나", 240, cy - 70, 130)
    f.lab("", "어디서 / 왔나", 867, cy - 70, 96)
    f.lab("", "팬을 최대로 24시간 넘게 / 이어 돌리면 팬 수명이 줄어든다", 1040, cy + H / 2 + 12, 320)
    return f.fin(cy - 70, foot(f, "담당자는 답과 함께 맞은 규칙과 근거 문장을 보고 승인한다", cy + H / 2 + 12 + 2 * LH_D + 40))


def n38():
    """38장: 왼쪽에서 오른쪽으로 입력 → DMN 엔진(결정표를 읽어 판정한다) → AI 에이전트(받아 쓴다) → 추천안 카드(후보 줄 둘, 줄마다 답 · 맞은 규칙 꼬리표) → 담당자."""
    f = Fig("새판_38_결정표로정의하면.svg")
    cy, r = 110, 54
    xs = (90, 301, 504, 803, 1102)
    f.add([rect(xs[0] - 62, cy - 34, 124, 68, 14, fill=WHITE, sw=3), line(xs[0] - 34, cy - 10, xs[0] + 34, cy - 10, stroke=GREY, sw=6), line(xs[0] - 34, cy + 12, xs[0] + 14, cy + 12, stroke=GREY, sw=6)])
    f.lab("입력", "", xs[0], cy + r + 10, 140)
    f.add(disc(xs[1], cy, r, "rules", edge=True) + disc(xs[2], cy, r, "agent") + disc(xs[4], cy, r, "owner"))
    f.lab("DMN 엔진", "결정표를 읽어 / 규칙대로 판정한다", xs[1], cy + r + 10, 230, strong=True)
    f.lab("AI 에이전트", "판정을 받아 / 추천안에 싣는다", xs[2], cy + r + 10, 230)
    f.lab("담당자", "맞은 규칙 · 근거 문장을 / 보고 승인한다", xs[4], cy + r + 10, 230)
    PX, PW, PH = xs[3] - 150, 300, 176
    f.add(box(PX, cy - PH / 2, PW, PH))
    f.lab("추천안", "", xs[3], cy - PH / 2 + 10, PW - 20)
    for y in (cy + 4, cy + 50):
        f.add([line(PX + 24, y, PX + 110, y, stroke=GREY, sw=7), rect(PX + 130, y - 15, 64, 30, 15, fill=PALE, sw=2.5),
               path(f"M {PX + 208},{y - 13} L {PX + 256},{y - 13} L {PX + 270},{y} L {PX + 256},{y + 13} L {PX + 208},{y + 13} Z", fill=WHITE, sw=2.5)])
    f.lab("", "후보마다 답 · 맞은 규칙 / 근거 문장", xs[3], cy + PH / 2 + 10, PW)
    f.add(arrow([(xs[0] + 70, cy), (xs[1] - r - 12, cy)]) + arrow([(xs[1] + r + 12, cy), (xs[2] - r - 12, cy)])
          + arrow([(xs[2] + r + 12, cy), (PX - 10, cy)]) + arrow([(PX + PW + 10, cy), (xs[4] - r - 12, cy)]))
    return f.fin(cy - PH / 2, foot(f, "AI 에이전트는 추천안까지, 승인은 담당자가 한다", cy + r + 10 + 5 + LH_T + 2 * LH_D + 36))


# ───────────────────────── 3단원(42~54장) ─────────────────────────

def renamed(fn, name):
    """같은 폴더 만들기_카드.py의 그림 함수를 그대로 불러 파일 이름만 새 판의 것으로 바꾼다."""
    def make():
        f = fn()
        f.name = name
        return f
    make.__doc__ = fn.__doc__
    return make


n43 = renamed(K.u36, "새판_43_BSC_네관점.svg")      # 네 관점 층과 관점마다 묻는 것
n45 = renamed(K.u40, "새판_45_KPI_정해두는것.svg")   # KPI 한 장: 정해 두는 칸 넷 · 재서 나오는 칸 둘
n47 = renamed(K.u39, "새판_47_선행후행.svg")        # 시간 축 위에서 먼저 떨어지는 선 · 뒤에 떨어지는 선

WAYS = (("쿨러 핀 세척", "근본 조치 · 설비를 세우고 한다"), ("팬 최대 운전", "완화 조치 · 운전하면서 한다"))


def n42():
    """42장: 두 조치(행)를 두 성과(열)로 본다. 칸마다 그 성과가 어떻게 되는지를 글 한 줄로 적는다(유온: 많이 내려간다 · 더 내려가지 않는다, 생산: 멈춘다 · 이어 간다).
    막대 · 기호를 읽지 않아도 되게 글로만 둔다. 두 조치는 같은 꼴 · 같은 색이다. 행 이름은 사례의 조치 이름이고, 그 갈래(근본 조치 · 완화 조치)와 하는 때는 작은 글이다
    — 근본 조치라고 늘 설비를 세우는 것은 아니다."""
    f = Fig("새판_42_성과하나만.svg")
    ys, RH, c1, c2 = (142, 292), 132, 613, 1000
    chip(f, c1 - 180, 0, 360, "유온", h=52)
    chip(f, c2 - 180, 0, 360, "생산", h=52)
    for cy, (nm, ex), (t, p) in zip(ys, WAYS, (("많이 내려간다", "멈춘다"), ("더 내려가지 않는다", "이어 간다"))):
        f.add(box(10, cy - RH / 2, 1180, RH, r=20) + [line(x, cy - RH / 2 + 16, x, cy + RH / 2 - 16, stroke=GREY, sw=2.5) for x in (416, 810)])
        f.lab(nm, ex, 213, cy - (LH_T + nlines(ex) * LH_D) / 2 - 6, 390)
        cell(f, c1, cy, 300, 62, t)
        cell(f, c2, cy, 300, 62, p)
    return f.fin(0, ys[1] + RH / 2)


def n44():
    """44장: 같은 폭의 열 둘(왼쪽 전략 목표 · 오른쪽 KPI)과 행 둘. KPI 카드에서 목표 카드로 가는 화살표가 「잰다」."""
    f = Fig("새판_44_전략목표와KPI.svg")
    LX, RX, W, H = 300, 900, 460, 104
    f.lab("전략 목표", "Strategic Objective", LX, 0, 380, strong=True)
    f.lab("KPI", "Key Performance Indicator", RX, 0, 380, strong=True)
    for cy, goal, per, kpi in ((136, "설비를 멈추지 않고 돌린다", "내부 프로세스", "설비 가동률(%)"), (272, "제때 납품한다", "고객", "납기 준수율(%)")):
        tcard(f, LX, cy, W, H, goal, per)
        tcard(f, RX, cy, W, H, kpi)
        K.rel(f, RX - W / 2 - 8, LX + W / 2 + 8, cy, "잰다")
    return f.fin(0, foot(f, "KPI는 온톨로지의 성과 영역에 이름만 있던 「성과 지표」와 같다", 272 + H / 2 + 36))


def n46():
    """46장: 네 층의 가로 띠(위 재무 → 아래 학습과 성장, 옅은 하늘색과 흰색을 번갈아)에 층마다 목표 카드 하나를 같은 폭으로 가운데 세로줄에 두고,
    아래에서 위로 곧은 화살표 셋으로 잇는다. 왼쪽 끝에 층 이름."""
    f = Fig("새판_46_전략맵.svg")
    H, P, CX, CW_, CH = 92, 102, 700, 420, 62
    for i, ((kind, nm, _), goal) in enumerate(zip(K.PERSP, K.GOALS)):
        cy = H / 2 + i * P
        f.add(K.band_rect(cy - H / 2, cy + H / 2, PALE if i % 2 == 0 else WHITE) + disc(70, cy, 28, kind))
        f.lab(nm, "", 220, cy - 19, 220)
        tcard(f, CX, cy, CW_, CH, goal)
        if i:
            f.add(arrow([(CX, cy - CH / 2 - 5), (CX, cy - P + CH / 2 + 5)], sw=4.5, size=15))
    return f.fin(0, foot(f, "한 예로, 설비를 세우면 그 영향이 인과관계를 따라 납기와 이익까지 번진다", 3 * P + H + 26))


OUT5 = (("전력비", "원"),), (("품질", "클레임 건수"),), (("설비 복구 시간", "시간"), ("생산 차질", "못 만든 개수"), ("안전", "인터록 온도까지 남은 ℃")), ()


def n48():
    """48장: 43장과 같은 차례의 네 관점 층(왼쪽에 아이콘과 관점 이름). 층마다 오른쪽에 그 관점에 놓이는 성과 카드(이름과 무엇을 어떤 단위로 재나)를 같은 폭으로 둔다.
    다섯 성과가 세 관점에 흩어지고 단위가 저마다 다름을 보인다. 학습과 성장 층은 비어 있다. 맨 아래 굵은 줄은 네 관점에 놓아 보는 까닭이다(단위 문제는 메시지가 말한다)."""
    f = Fig("새판_48_성과와단위.svg")
    H, P, CW_, CH, X0 = 96, 106, 256, 80, 380   # CH: 이름 · 단위 두 줄의 위아래에 틈을 두는 카드 높이(띠는 그만큼 높다)
    for i, ((kind, nm, _), outs) in enumerate(zip(K.PERSP, OUT5)):
        cy = H / 2 + i * P
        f.add(K.band_rect(cy - H / 2, cy + H / 2, PALE if i % 2 == 0 else WHITE) + disc(70, cy, 28, kind))
        f.lab(nm, "", 220, cy - 19, 220)
        f.add([line(350, cy - H / 2 + 14, 350, cy + H / 2 - 14, stroke=GREY, sw=2.5)])
        for k, (o, unit) in enumerate(outs):
            tcard(f, X0 + CW_ / 2 + k * (CW_ + 14), cy, CW_, CH, o, unit)
            t, d, x, y, w, s = f.raw[-1]   # tcard의 두 줄 라벨은 렌더에서 카드 가운데보다 약 4 아래에 놓인다 — 위아래 틈을 같게
            f.raw[-1] = (t, d, x, y - 4, w, s)
        if not outs:
            f.lab("", "다섯 가지 가운데 이 관점에 놓이는 성과는 없다", X0 + CW_ / 2 + 130, cy - 16, 600)
    return f.fin(0, foot(f, "성과를 네 관점에 놓아 보면 셈에 넣을 것을 빠뜨리지 않는다", 3 * P + H + 24))


def n50():
    """50장: 왼쪽에 견줄 것 둘(조치 후보의 예상 득실 · 판단 규칙이 남긴 감점), 가운데에 잣대를 맞추는 두 길(같은 단위로 바꾼다 · 같은 눈금의 점수로 매긴다),
    오른쪽에 길마다 저울 하나(원으로 견준다 · 점수로 견준다). 두 길은 저마다의 잣대로 끝난다. 감점 카드만 파란 테두리다."""
    f = Fig("새판_50_한잣대.svg")
    SX, BX, ZX, cy, r, SW_, BW, BH = 150, 580, 950, 150, 56, 280, 420, 108
    ys = (cy - 74, cy + 74)
    tcard(f, SX, ys[0], SW_, BH, "조치 후보의 예상 득실", "성과마다 단위가 다르다")
    tcard(f, SX, ys[1], SW_, BH, "감점", "판단 규칙이 남긴 것", hot=True, strong=True)
    tcard(f, BX, ys[0], BW, BH, "같은 단위로 바꾼다", "바꿀 수 있는 것을 원으로 바꿔 더한다")
    tcard(f, BX, ys[1], BW, BH, "같은 눈금의 점수로 매긴다", "성과마다 중요도를 주어 더한다")
    b1 = 330
    f.add([line(SX + SW_ / 2 + 4, ys[0], b1, ys[0], sw=5), line(SX + SW_ / 2 + 4, ys[1], b1, ys[1], sw=5), line(b1, ys[0], b1, ys[1], sw=5)])
    for y, nm in zip(ys, ("원으로 견준다", "점수로 견준다")):
        f.add(arrow([(b1, y), (BX - BW / 2 - 8, y)]) + arrow([(BX + BW / 2 + 8, y), (ZX - r - 12, y)]) + disc(ZX, y, r, "scale"))
        f.lab(nm, "", ZX + r + 86, y - 19, 150)
    return f.fin(ys[0] - BH / 2, foot(f, "바꾸는 값과 중요도는 사람이 잡은 값이라, 두 방법의 순위가 다를 수 있다", ys[1] + BH / 2 + 34))


def n51():
    """51장: 맨 위에 가정값(손잡이가 달린 눈금 막대). 그 아래 가로축(낮게 · 높게)과 두 조치의 선이 한 곳에서 엇갈리고, 엇갈리는 곳에 세로 점선.
    세로축 머리에 작은 글(한 잣대로 본 값 · 위가 낫다). 두 선은 같은 굵기 · 같은 색이다. 팬 최대 운전은 설비를 세우지 않아 이 가정값이 바뀌어도 그대로라 가로선이고,
    쿨러 핀 세척만 가정값이 클수록 내려가 그 선을 가로지른다."""
    f = Fig("새판_51_WhatIf.svg")
    AX0, AX1, top, bot = 140, 880, 150, 330
    f.lab("가정값", "설비가 한 시간 서면 생기는 생산 차질을 원으로 친 값", 250, 0, 460)
    f.add([line(500, 30, 860, 30, stroke=GREY, sw=8)] + [line(500 + i * 90, 18, 500 + i * 90, 42, stroke=GREY, sw=3) for i in range(5)]
          + [circle(635, 30, 15, fill=WHITE, sw=4.5)])
    f.add(arrow([(AX0, bot), (AX1 + 20, bot)], GREY, sw=5, size=16) + arrow([(AX0, bot), (AX0, top - 22)], GREY, sw=5, size=16))
    f.lab("", "한 잣대로 본 값 · 위가 낫다", AX0 + 80, top - 22 - 12 - 5 - LH_D, 280)
    x0, x1 = AX0 + 40, AX1 - 40
    mx = (x0 + x1) / 2
    ym = (top + bot - 40) / 2
    f.add([line(x0, top, x1, bot - 40, sw=5.5), line(x0, ym, x1, ym, sw=5.5)] + [circle(x, y, 8, fill=NAVY, sw=1) for x, y in ((x0, top), (x1, bot - 40), (x0, ym), (x1, ym))])
    f.add(K.dash_line(mx, top + 10, mx, bot, GREY, 3.5, 8, 6))
    f.lab("순위가 바뀌는 곳", "", mx, top - 48, 230)
    f.lab("팬 최대 운전", "완화 조치 · 운전하면서 한다", x1 + 150, ym - 30, 260)
    f.lab("쿨러 핀 세척", "근본 조치 · 설비를 세우고 한다", x1 + 150, bot - 40 - 30, 260)
    f.lab("낮게 잡으면", "", x0 + 30, bot + 12, 170)
    f.lab("높게 잡으면", "", x1 - 30, bot + 12, 170)
    return f.fin(0, foot(f, "결론이 어느 가정값에 크게 기대면 그 값부터 확인한다", bot + 12 + 5 + LH_T + 24))


def n52():
    """52장: 같은 꼴의 가로 띠 둘. 위 띠는 가정 → 계산 → 예상(점선 테두리 — 아직 일어나지 않은 것), 아래 띠는 실행 → 재관측 → 실제(실선 테두리).
    예상과 실제 사이에 위아래 견줌 화살표, 띠마다 오른쪽 끝에 확인 한 줄."""
    import math
    f = Fig("새판_52_WhatIf_한계.svg")
    xs, W, H, BH, ys = (150, 420, 690), 190, 80, 136, (68, 286)
    for cy, names, dashed, note in zip(ys, (("가정값", "계산", "예상"), ("실행", "재관측", "실제")), (True, False),
                                       (("실행 전", "가정값이 맞나 / 빠뜨린 것은 없나"), ("실행 뒤", "예상과 실제를 견준다"))):
        if dashed:
            f.add(dash_rect(30, cy - BH / 2, 780, BH, NAVY, 3, 12, 8, r=24))
        else:
            f.add([rect(30, cy - BH / 2, 780, BH, 24, fill="none", sw=3)])
        for i, (x, nm) in enumerate(zip(xs, names)):
            tcard(f, x, cy, W, H, nm)
            if i:
                f.add(arrow([(xs[i - 1] + W / 2 + 8, cy), (x - W / 2 - 8, cy)]))
        f.lab(note[0], note[1], 1000, cy - (LH_T + nlines(note[1]) * LH_D) / 2 - 6, 330)
    a, b = ys[0] + BH / 2 + 10, ys[1] - BH / 2 - 10
    f.add([line(xs[2], a + 12, xs[2], b - 12, sw=5), K.head(xs[2], a, -math.pi / 2, NAVY, 17), K.head(xs[2], b, math.pi / 2, NAVY, 17)])
    return f.fin(0, ys[1] + BH / 2)


def n53():
    """53장: 21장과 같은 자리 · 같은 꼴(flow4)에 이름과 회차의 세 물음을 채운다. 후보 아래에 「어떻게 하나」와 조치 방법 · SOP, 체 위에 허용 조건과 「지금 해도 되나」,
    저울 위에 선택 근거와 「무엇이 나은가」, 고른 하나 아래에 지금 할 조치, 담당자 아래에 승인. 체에서 저울로 건너가는 파란 선 하나가 감점이다."""
    f = Fig("새판_53_거르고견주기.svg")
    xs, cy = (85, 285, 485, 690, 890, 1100), 170
    top, bot = K.flow4(f, xs, cy)
    ty = top - 22 - 5 - LH_T - 2 * LH_D
    f.lab("허용 조건", "지금 해도 되나 / 판단 규칙이 거른다", xs[1], ty, 300)
    f.lab("선택 근거", "무엇이 나은가 / 예상 득실을 견주고 What-if 분석으로 확인한다", xs[3], ty, 420)
    f.lab("조치 후보", "어떻게 하나 / 조치 방법과 SOP", xs[0] + 5, bot + 20, 180)
    f.lab("지금 할 조치", "", xs[4], cy + 34, 170)
    f.lab("담당자", "근거를 보고 승인한다", xs[5], bot + 20, 200)
    by = bot + 46
    f.add([line(xs[1], bot + 8, xs[1], by, stroke=BLUE, sw=5), line(xs[1], by, xs[3], by, stroke=BLUE, sw=5)] + arrow([(xs[3], by), (xs[3], bot + 10)], BLUE))
    f.lab("감점", "불리한 점은 없나 / 견줄 때 함께 계산한다", (xs[1] + xs[3]) / 2, by + 14, 260, strong=True)
    return f.fin(ty, foot(f, "완화 조치를 골랐다면 원인은 그대로라, 근본 조치는 정비 요청으로 따로 남긴다", by + 14 + 5 + LH_T + 2 * LH_D + 24))


def n54():
    """54장: 이 장이 따라가는 길에 드는 영역 셋 — 위 가운데 진단 영역, 아래 판단 영역 · 성과 영역. 진단 영역은 클래스 이름을 작은 글 한 줄로, 아래 두 칸은 이번에 채운 클래스를 파란 칸으로 둔다.
    설비 영역은 이 길(고장 유형 → 조치 방법 → 성과 지표)에 들고 나는 관계가 없어 그리지 않는다.
    관계 다섯: 진단 영역에서 조치 방법으로(완화된다 · 근본 해결된다), 판단 규칙에서 조치 방법으로(적용한다), 조치 방법에서 작업 단계로(단계를 가진다 — 18장과 같은 관계),
    조치 방법에서 성과 지표로(영향을 준다), 성과 지표에서 전략 목표로(잰다)."""
    f = Fig("새판_54_영역을채운온톨로지.svg")
    TH, T2, BH, CW_, CH = 116, 196, 256, 224, 44
    f.add(box(340, 0, 520, TH))
    f.lab("진단 영역", "왜 그렇게 됐나", 600, 6, 420)
    f.lab("", "고장 유형 · 증상 · 원인", 600, 68, 420)
    y1, y2 = T2 + 82, T2 + 196  # 조치 방법과 작업 단계 사이에 「단계를 가진다」 두 줄이 들어갈 틈
    spec = (("판단 영역", "무엇을 할 것인가", 20, (("판단 규칙", 0, y1), ("조치 방법", 1, y1), ("작업 단계", 1, y2))),
            ("성과 영역", "얼마나 나아졌나", 660, (("성과 지표(KPI)", 0, y1), ("전략 목표", 1, y1))))
    pos = {}
    for nm, q, x0, cls in spec:
        f.add(box(x0, T2, 520, BH))
        f.lab(nm, q, x0 + 260, T2 + 6, 420, strong=True)
        for c, k, y in cls:
            x = x0 + 16 + k * 264
            f.add([rect(x, y, CW_, CH, 10, fill=PALE, stroke=BLUE, sw=3), circle(x + 24, y + 22, 11, fill=WHITE, stroke=NAVY, sw=2.5)])
            f.lab(c, "", x + 128, y + 22 - 19, 186)
            pos[c] = (x, y + 22)
    ax = pos["조치 방법"][0] + CW_ / 2
    f.add(arrow([(ax, TH + 6), (ax, T2 - 8)]))
    f.lab("", "완화된다 · 근본 해결된다", ax - 162, TH + 22, 300)
    for a, b, nm in (("판단 규칙", "조치 방법", "적용한다"), ("성과 지표(KPI)", "전략 목표", "잰다")):
        x1, x2, y = pos[a][0] + CW_ + 6, pos[b][0] - 6, pos[a][1]
        f.add(arrow([(x1, y), (x2, y)], sw=4, size=13))
        f.lab("", nm, (x1 + x2) / 2, y + 34, 110)
    sx = pos["조치 방법"][0] + CW_ / 2
    f.add(arrow([(sx, pos["조치 방법"][1] + CH / 2 + 6), (sx, pos["작업 단계"][1] - CH / 2 - 8)], sw=4, size=13))
    f.lab("", "단계를 / 가진다", sx + 52, (pos["조치 방법"][1] + pos["작업 단계"][1]) / 2 - 24, 84)
    y = pos["조치 방법"][1]
    f.add(arrow([(pos["조치 방법"][0] + CW_ + 8, y), (pos["성과 지표(KPI)"][0] - 8, y)]))
    f.lab("", "영향을 / 준다", 600, y - 62, 100)
    return f.fin(0, foot(f, "고장 유형에서 관계를 따라가면 조치 방법 · 판단 규칙 · 성과 지표에 닿는다", T2 + BH + 24))


FIGS = [n05, n06, n07, n08, n09, n10, n11, n12, n13, n14, n15, n16, n17, n18, n19, n20, n21,
        n23, n24, n25, n26, n27, n28, n29, n30, n31, n32, n33, n34, n35, n36, n37, n38,
        n42, n43, n44, n45, n46, n47, n48, n50, n51, n52, n53, n54]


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
            print("wrote", f.name, len(f.labels))
    if "--덱맞춤" in sys.argv:
        md = Path(sys.argv[sys.argv.index("--덱맞춤") + 1])
        print(f"덱맞춤: {md.name}에서 {K.fit_deck(md, labels)}장의 라벨을 바꿔 썼다")


if __name__ == "__main__":
    main()
