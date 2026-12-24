"""온라인 2 + 3회차를 합친 현장 교재의 그림. 함수 이름은 그림 이름이다(장 번호는 원고.json의 차례). 값과 이름은 2-8 · 3-7 랩의 자료, 쿨러 매뉴얼 HM-8, 2 · 3회차 확정 교재의 것이다."""
from 틀 import *   # noqa: F401,F403
from 틀 import Fig, C3, 용어장


def 코드(f, 글, x, y, w, t=14, tc=None, mid=False):
    """쿼리 한 줄 또는 여러 줄(//로 가른다). 짓기.py가 고정폭 글꼴로 바꾼다."""
    f.lab(글, '', x, y, w, t=t, al='l', tc=tc, mid=mid)


# ── 적기 ────────────────────────────────────────────────────────────────
def a03(장):
    """왼쪽 위 면: 클래스와 그 사이의 관계. 가운데: 거기 속하는 실제 하나씩(설비 · 팬 · 베어링 그림)과 속성. 아래: 어디에 적을지 가르는 세 칸. 오른쪽: 네 이름의 뜻."""
    f = Fig('a03_네이름.svg')
    X = (126, 356, 586)
    f.add(면(0, 0, 694, 106, r=18))
    for x, t in zip(X, ('설비', '구성 요소', '부품')):
        f.add(rect(x - 72, 46, 144, 46, 10, fill=WHITE, stroke=BLUE, sw=2.8))
        f.lab(t, '', x, 69, 148, t=16.5, mid=True)
    for a, b, t in ((X[0], X[1], '가진다'), (X[1], X[2], '쓴다')):
        f.add(화살([(a + 80, 69), (b - 80, 69)], NAVY), 화살([(a + 62, 208), (b - 62, 208)], NAVY))
        f.lab('', t, (a + b) / 2, 12, 100, d=14.5).lab('', t, (a + b) / 2, 216, 100, d=14, dc=MUTED)
    f.lab('', '속한다', X[0] + 6, 131, 80, d=13.5, al='l', dc=MUTED, mid=True)
    for x, k, t in zip(X, ('equip', 'fan', 'bearing'), ('1호기', '쿨러 팬', '팬 베어링')):
        f.add(화살([(x, 150), (x, 114)], SKY), 받침(k, x, 206, 50, WHITE, BLUE, .86))
        f.lab(t, '', x, 258, 150, t=16)
    for x, a, b in ((X[0], '설치일', '2019-04-22'), (X[2], '품번', 'P-FAN-BRG')):
        f.add(line(x, 290, x, 300, stroke=SKY, sw=3), rect(x - 92, 300, 184, 34, 10, fill=WHITE, stroke=SKY, sw=2.6))
        f.lab('', f'{a} **{b}**', x, 317, 190, d=14, mid=True)
    f.add(번호(22, 22, 1), 번호(X[0] - 66, 170, 2), 번호(X[0] - 106, 317, 3), 번호((X[0] + X[1]) / 2, 178, 4))
    f.lab('어디에 적을지 헷갈리면', '', 0, 350, 400, t=16, al='l')
    for x, i, t, d in ((0, 'circle-dot', '노드', '따로 가리켜 / 물어볼 대상이다'), (236, 'tag', '속성', '무엇을 설명하는 / 값이다'), (472, 'arrow-right', '관계', '두 대상을 / 잇는 말이다')):
        f.add(rect(x, 388, 222, 122, 14, fill=LIGHT, stroke='none', sw=0), 뜻원(x + 36, 449, 19, i, BLUE, 채움=True))
        f.lab(t, d, x + 62, 449, 160, t=17, d=14, al='l', dc=INK2, mid=True)
    설명(f, 장)
    return f


def a04(장):
    """왼쪽 위 줄: 이름만 적은 점검 기록은 네 대의 구동 모터 가운데 어느 것인지 모른다. 가운데 줄: 설비 코드까지 이어 적으면 3호기의 것 하나만 가리킨다. 아래 두 칸: 무엇을 하나로 셀지."""
    f = Fig('a04_식별자.svg')
    X = (262, 386, 510, 634)
    f.add(면(0, 0, 694, 176, LIGHT, 18), 면(0, 188, 694, 206, PALE, 18))
    f.add(종이(40, 30, 146, 88, 16, sw=2.8), 종이(40, 214, 146, 112, 16, edge=BLUE, sw=3))
    f.lab('구동 모터', '점검', 113, 78, 140, t=15.5, d=14.5, mid=True).lab('HYD-03', '**+ 구동 모터** / 점검', 113, 274, 140, t=15.5, d=14.5, tc=BLUE, dc=NAVY, mid=True)
    for i, x in enumerate(X):
        f.add(물건('motor', x, 58, .78, grey=False))
        f.lab('', '구동 모터', x, 94, 110, d=14.5)
        골 = i == 2
        f.add(circle(x, 268, 40, fill=WHITE, stroke=BLUE if 골 else 'none', sw=4 if 골 else 0), 물건('motor', x, 268, .74))
        f.add(알약(x - 45, 204, 90, 28, BLUE if 골 else WHITE, BLUE, 2.4))
        f.lab(f'HYD-0{i + 1}', '', x, 218, 108, t=13.5, tc=WHITE if 골 else BLUE, mid=True)
        f.lab('', '구동 모터', x, 312, 110, d=14.5)
        f.add(line(x, 126, x, 150, stroke=MUTED, sw=3, stroke_dasharray='7 7'))
    f.add(line(110, 126, 110, 150, stroke=MUTED, sw=3, stroke_dasharray='7 7'), line(110, 150, X[3], 150, stroke=MUTED, sw=3, stroke_dasharray='7 7'),
          circle(186, 150, 16, fill=WHITE, stroke=MUTED, sw=3), 아이콘('question-mark', 186, 150, 22, NAVY, 2.8))
    f.add(화살(꺾은길((110, 336), (110, 368), (X[2], 368), (X[2], 346), r=12), BLUE))
    f.add(번호(22, 24, 1), 번호(22, 212, 2), 번호(30, 288, 3))
    for x0, t, d in ((0, '언제 세척했나?', '한 대가 / 노드 하나다'), (354, '무엇을 주문하나?', '품번 하나가 / 노드 하나다')):
        f.add(rect(x0, 406, 340, 105, 14, fill=LIGHT, stroke='none', sw=0))
        f.lab(t, d, x0 + 160, 459, 172, t=14.5, d=14, al='l', dc=INK2, mid=True)
    f.add([[circle(x, 468, 23, fill=WHITE, stroke=BLUE, sw=3), 물건('cooler', x, 468, .39)] for x in (40, 90, 140)])
    f.add([물건('bearing', x, y, .37) for x, y in ((374, 484), (404, 484), (389, 456))], 화살([(424, 468), (454, 468)], NAVY), circle(484, 468, 25, fill=WHITE, stroke=BLUE, sw=3), 물건('bearing', 484, 468, .43), 번호(20, 424, 4, 14), 번호(374, 424, 4, 14))
    설명(f, 장)
    return f


def a05(장):
    """위 넓은 면: 두 사람이 관계의 양쪽 끝에 서서 반대쪽을 센다(설비 쪽에서는 구성 요소가 여럿, 구성 요소 쪽에서는 설비가 하나 → 1:N). 아래 세 칸: 1:1과 N:M, 많아야를 넘은 것, 적어도가 빈 것. 설명은 그 그림에 붙어 있다."""
    f = Fig('a05_카디널리티.svg')
    f.add(면(0, 0, 1200, 200, PALE, 20))
    e, cs = (262, 100), ((540, 38, 'cooler', '오일 쿨러'), (540, 100, 'fan', '쿨러 팬'), (540, 162, 'motor', '구동 모터'))
    for x, y, k, t in cs:
        f.add(화살([(318, 100 + (y - 100) * .16), (x - 36, y)], NAVY), 받침(k, x, y, 28, WHITE, BLUE, .5))
        f.lab('', t, x + 34, y, 90, d=14.5, al='l', mid=True)
    f.add(받침('equip', *e, 52, WHITE, BLUE, .92))
    f.lab('설비', '', e[0], 156, 90, t=16)
    f.lab('1', '', 330, 24, 40, t=28, tc=BLUE).lab('N', '', 440, 0, 40, t=28, tc=BLUE)
    f.add(물건('person', 102, 118, .78), 말풍선(22, 18, 160, 46, (96, 101, 78), sw=2.8, r=13), 물건('person', 744, 118, .78), 말풍선(694, 18, 100, 46, (740, 743, 78), sw=2.8, r=13))
    f.lab('', '**여럿**이 보인다', 102, 41, 160, d=15, mid=True).lab('', '**하나**다', 744, 41, 100, d=15, mid=True)
    D = 장['설명']
    f.add(line(822, 26, 822, 174, stroke='#C3DCF3', sw=2.4))
    설명하나(f, 1, *D[0], 846, 34, 346)
    f.add(면(0, 214, 476, 256, LIGHT, 18), rect(491.5, 215.5, 345, 253, 18, fill=WHITE, stroke=GREY, sw=2.6), rect(853.5, 215.5, 345, 253, 18, fill=WHITE, stroke=GREY, sw=2.6))
    f.lab('1:1', '', 112, 220, 80, t=21, tc=BLUE).lab('N:M', '', 356, 220, 80, t=21, tc=BLUE)
    f.add(받침('equip', 64, 302, 34, WHITE, BLUE, .6), 받침('loc', 164, 302, 34, WHITE, BLUE, .56), 화살([(104, 302), (124, 302)], NAVY, sw=3, size=11), line(232, 236, 232, 344, stroke=GREY, sw=2.2))
    L, R = (294, 418), (274, 330)
    f.add([line(L[0] + 25, a, L[1] - 25, b, stroke=NAVY, sw=3) for a in R for b in R])
    f.add([받침('fan', L[0], y, 25, WHITE, BLUE, .48) for y in R], 받침('bearing', L[1], R[0], 25, WHITE, BLUE, .44), 받침('seal', L[1], R[1], 25, WHITE, BLUE, .44))
    설명하나(f, 2, *D[1], 14, 352, 456)
    m = (665, 284)
    for x, y in ((552, 254), (552, 316), (778, 254), (778, 316)):
        f.add(line(x + (28 if x < 665 else -28), y, m[0] + (-34 if x < 665 else 34), m[1] + (y - 284) * .3, stroke=MUTED, sw=3), 물건('equip', x, y, .54))
    f.add(circle(*m, 35, fill=WHITE, stroke=BLUE, sw=3.4), 물건('motor', *m, .6), 틀림(m[0] + 30, m[1] - 30, 14))
    설명하나(f, 3, *D[2], 504, 352, 326)
    f.add(circle(950, 284, 35, stroke=MUTED, sw=3, stroke_dasharray='8 7'), 아이콘('question-mark', 950, 284, 32, MUTED, 2.6), line(994, 284, 1060, 284, stroke=MUTED, sw=3, stroke_dasharray='8 7'),
          circle(1104, 284, 35, fill=WHITE, stroke=BLUE, sw=3.4), 물건('motor', 1104, 284, .6))
    설명하나(f, 4, *D[3], 866, 352, 326)
    return f.내림(18)


def a06(장):
    """줄마다 왼쪽은 스키마에 정하는 것(번호 1 ~ 4), 오른쪽 그림은 정해 두지 않았을 때 생기는 일. 맨 아래 면은 넣기 전 검증."""
    f = Fig('a06_스키마.svg')
    f.lab('스키마에 이렇게 정한다', '', 0, 0, 400, t=15, al='l', tc=BLUE).lab('정해 두지 않으면', '', 652, 0, 400, t=15, al='l', tc=MUTED)
    아이 = ('category', 'tag', 'id', 'arrows-right-left')
    for i, ((t, d), 탈) in enumerate(zip(장['설명'], 장['탈'])):
        y, h = 32 + i * 99, 91
        c = y + h / 2
        f.add(rect(0, y, 620, h, 14, fill=PALE, stroke='none', sw=0), rect(641.5, y + 1.5, 557, h - 3, 14, fill=WHITE, stroke=GREY, sw=2.5), 번호(28, c, i + 1), 뜻원(84, c, 23, 아이[i], BLUE))
        f.lab(t, d, 126, c, 490, t=16.5, d=13.5, al='l', dc=INK2, mid=True)
        f.lab('', 줄(탈, 306, 14.5), 888, c, 310, d=14.5, al='l', dc=INK2, mid=True)
        if i == 0:
            f.add(화살([(767, c), (753, c)], MUTED, sw=3, size=10), 화살([(801, c), (815, c)], MUTED, sw=3, size=10), 물건('bearing', 784, c, .38))
            칩(f, '구성 요소?', 703, c, 92, 32, t=12.5, r=8, 테=MUTED)
            칩(f, '부품?', 846, c, 56, 32, t=12.5, r=8, 테=MUTED)
        elif i == 1:
            for x, v in ((694, '12'), (828, '1년')):
                f.add(종이(x - 38, c - 28, 76, 56, 13, sw=2.6))
                f.lab(v, '', x, c + 2, 80, t=18, mid=True)
            f.add(뜻원(761, c, 15, 'equal-not', MUTED))
        elif i == 2:
            for x, v in ((708, 'P-CLR-CORE'), (826, 'p-clr-core')):
                f.add(물건('core', x, c - 14, .44))
                칩(f, v, x, c + 24, 104, 25, t=12, r=8, 테=MUTED, sw=2.2)
            f.add(뜻원(767, c - 14, 14, 'equal-not', MUTED))
        else:
            f.add(받침('cooler', 690, c, 32, LIGHT, None, .52), 받침('equip', 832, c, 32, LIGHT, None, .54), 화살([(730, c + 10), (792, c + 10)], MUTED), 틀림(761, c - 16, 13))
    f.add(면(0, 434, 1200, 77, LIGHT, 16), 뜻원(44, 472, 23, 'checklist', BLUE, 채움=True))
    f.lab('', 장['아랫줄'], 84, 472, 1100, d=15, al='l', dc=NAVY, mid=True)
    return f


def a07(장):
    """위 왼쪽: 질문의 낱말마다 아래 정의로 화살표가 내려간다. 점선 「가진다」는 말에 적혀 있지 않은 관계. 위 오른쪽 면: 질문 → 스키마 → 데이터 → 다시 질문의 고리. 아래 네 칸: 하는 차례."""
    f = Fig('a07_역량질문.svg')
    f.add(물건('person', 42, 66, .84), path('M 118,4 H 744 A 18 18 0 0 1 762,22 V 84 A 18 18 0 0 1 744,102 H 118 A 18 18 0 0 1 100,84 V 72 L 82,60 L 100,48 V 22 A 18 18 0 0 1 118,4 Z', sw=3, fill=WHITE))
    말 = ((196, 150, '팬 베어링은'), (362, 150, '어느 설비의'), (554, 200, '어느 구성 요소가'), (710, 82, '쓰나?'))
    for x, w, t in 말:
        f.add(rect(x - w / 2, 29, w, 48, 10, fill=PALE, stroke='none', sw=0))
        f.lab(t, '', x, 53, w + 14, t=17, mid=True)
    for (x, w, _), (t, d, c) in zip(말, (('부품', '클래스', BLUE), ('설비', '클래스', BLUE), ('구성 요소', '클래스', BLUE), ('쓴다', '관계', NAVY))):
        f.add(화살([(x, 108), (x, 140)], BLUE), rect(x - 60, 147, 120, 42, 10 if c == BLUE else 21, fill=c, stroke='none', sw=0))
        f.lab(t, '', x, 168, 130, t=16.5, tc=WHITE, mid=True).lab('', d, x, 191, 110, d=14, dc=MUTED)
    f.lab('', '이름은 부품의 **속성**', 말[0][0], 224, 200, d=14)
    a, b = 말[1][0], 말[2][0]
    f.add(path(f'M {a},224 V 242 A 10 10 0 0 0 {a + 10},252 H {b - 10} A 10 10 0 0 0 {b},242 V 224', stroke=BLUE, sw=3), rect((a + b) / 2 - 50, 233, 100, 38, 19, fill=WHITE, stroke=BLUE, sw=3, stroke_dasharray='8 7'))
    f.lab('가진다', '', (a + b) / 2, 252, 104, t=16, tc=BLUE, mid=True).lab('', '말에 숨은 관계', b + 92, 238, 150, d=14, dc=MUTED)
    f.add(면(788, 0, 412, 272, PALE, 20))
    y = 92
    for x, k, t in ((858, 'question', '질문'), (994, 'sheet', '스키마'), (1130, 'graph', '데이터')):
        f.add(circle(x, y, 42, fill=WHITE, stroke='none', sw=0), 물건(k, x, y, .8))
        f.lab(t, '', x, 136, 110, t=16)
    f.add(화살([(906, y), (946, y)], NAVY, sw=4, size=12), 화살([(1042, y), (1082, y)], NAVY, sw=4, size=12), 흐름선(꺾은길((1130, 172), (1130, 206), (858, 206), (858, 176), r=16), sw=5, size=15))
    f.lab('', '**같은 질문을 다시 묻는다**', 994, 214, 300, d=15, dc=BLUE)
    f.add(번호(100, 16, 1), 번호(말[0][0] - 74, 124, 2), 번호((a + b) / 2, 220, 3, 14), 번호(810, 22, 4))
    for i, (t, d) in enumerate(장['설명']):
        x = i * 304
        if i:
            f.add(line(x - 9, 296, x - 9, 432, stroke=GREY, sw=2))
        설명하나(f, i + 1, t, d, x, 294, 288)
    return f.내림(34)


# ── 찾기 ────────────────────────────────────────────────────────────────
def 작은표(f, x, y, 폭들, 줄들, h=31, pt=13.5, 강조=()):
    w = sum(폭들)
    f.add(rect(x, y, w, h * len(줄들), 6, fill=WHITE, stroke='none', sw=0), rect(x, y, w, h, 6, fill=옅파, stroke='none', sw=0))
    for r in range(1, len(줄들)):
        f.add(line(x + 4, y + h * (r + 1) - (0 if r < len(줄들) - 1 else 0), x + w - 4, y + h * (r + 1), stroke=GREY, sw=1.8) if r < len(줄들) - 1 else [])
    for r, 줄_ in enumerate(줄들):
        xx = x
        for c, (t, ww) in enumerate(zip(줄_, 폭들)):
            if (r, c) in 강조:
                f.add(rect(xx + 5, y + h * r + 4, ww - 10, h - 8, 7, fill=BLUE, stroke='none', sw=0))
            f.lab(t, '', xx + ww / 2, y + h * (r + .5), ww + 12, t=pt, tc=WHITE, mid=True) if (r, c) in 강조 else f.lab('', f'**{t}**' if r == 0 else t, xx + ww / 2, y + h * (r + .5), ww + 12, d=pt, dc=NAVY, mid=True)
            xx += ww


def a08(장):
    """위 왼쪽 면: 관계형 DB — 설비 코드가 같은 행끼리, 다시 품번이 같은 행끼리 맞춰 잇는다. 위 오른쪽 면: 그래프 DB — 이어 둔 관계를 두 번 따라간다. 가운데 줄: 같은 번호끼리 비교한다. 맨 아래 면: 왜 그래프 DB에 담나."""
    f = Fig('a08_그래프DB.svg')
    f.add(면(0, 0, 592, 236, LIGHT, 20), 면(608, 0, 592, 236, PALE, 20))
    f.lab('관계형 DB', '', 20, 8, 200, t=17, al='l', tc=MUTED).lab('그래프 DB', '', 628, 8, 200, t=17, al='l', tc=BLUE)
    f.lab('', '설비 테이블', 100, 48, 180, d=14).lab('', '구성 요소 테이블', 432, 20, 220, d=14).lab('', '부품 테이블', 262, 178, 130, d=14)
    작은표(f, 20, 76, (90, 70), (('설비 코드', '이름'), ('HYD-01', '1호기'), ('HYD-02', '2호기')), h=29, pt=13, 강조={(1, 0)})
    작은표(f, 290, 48, (90, 84, 110), (('설비 코드', '이름', '품번'), ('HYD-01', '쿨러 팬', 'P-FAN-BRG'), ('HYD-02', '쿨러 팬', 'P-FAN-BRG')), h=29, pt=13, 강조={(1, 0), (1, 2)})
    작은표(f, 334, 166, (110, 104), (('품번', '이름'), ('P-FAN-BRG', '팬 베어링')), h=29, pt=13, 강조={(1, 0)})
    f.add(path('M 180,119 C 220,119 240,92 288,92', stroke=BLUE, sw=3.4), circle(234, 106, 15, fill=WHITE, stroke=BLUE, sw=3), 아이콘('equal', 234, 106, 20, BLUE, 2.8))
    f.add(path('M 556,92 C 586,92 586,209 552,209 L 552,209', stroke=BLUE, sw=3.4), circle(577, 150, 14, fill=WHITE, stroke=BLUE, sw=3), 아이콘('equal', 577, 150, 19, BLUE, 2.8))
    p = (1104, 128)
    for y, t, 코 in ((82, '1호기', 'HYD-01'), (178, '2호기', 'HYD-02')):
        진 = y == 82
        f.add(화살([(742, y), (832, y)], BLUE if 진 else SKY), 화살([(904, y), (1062, p[1] + (-10 if 진 else 12))], BLUE if 진 else SKY), 받침('equip', 700, y, 30, WHITE, BLUE if 진 else SKY, .54), 받침('fan', 868, y, 30, WHITE, BLUE if 진 else SKY, .52))
        f.lab('', f'**{t}** {코}', 700, y + 28, 160, d=13.5).lab('', '쿨러 팬', 868, y + 28, 110, d=13.5)
    f.add(받침('bearing', *p, 38, WHITE, BLUE, .66))
    f.lab('', '**팬 베어링**', p[0], p[1] + 38, 120, d=13.5).lab('', '가진다', 787, 50, 90, d=14).lab('', '쓴다', 992, 62, 80, d=14)
    f.add([번호(x, y, n, 10) for x, y, n in ((10, 119, 1), (10, 90, 2), (234, 78, 3), (551, 150, 4), (667, 60, 1), (621, 122, 2), (740, 60, 3), (956, 72, 4))])          # 위 그림에도 같은 번호를 찍는다
    for i, (t, a, b) in enumerate(장['견줌']):
        y = 268 + i * 42
        f.add(rect(0, y - 18, 472, 37, 10, fill=LIGHT, stroke='none', sw=0), rect(728, y - 18, 472, 37, 10, fill=PALE, stroke='none', sw=0), 번호(496, y, i + 1, 14))
        f.lab('', a, 458, y, 460, d=14.5, al='r', dc=INK2, mid=True).lab(t, '', 516, y, 210, t=15.5, al='l', mid=True).lab('', b, 742, y, 460, d=14.5, al='l', dc=NAVY, mid=True)
    f.add(line(0, 430, 1200, 430, stroke=GREY, sw=2), 번호(20, 470, 5))
    f.lab('', 장['아랫줄'], 44, 470, 1156, d=15, al='l', dc=NAVY, mid=True)
    return f


def a09(장):
    """왼쪽 위: 따라갈 길의 그림(설비 → 구성 요소 → 부품)과 저장된 영어 이름. 가운데: 같은 길을 적은 쿼리. 아래: 돌아온 결과. 오른쪽: 절마다 하는 일과 기호 읽는 법."""
    f = Fig('a09_Cypher.svg')
    X = (92, 347, 602)
    for x, k, t, e in zip(X, ('equip', 'fan', 'bearing'), ('설비', '구성 요소', '부품'), ('Asset', 'Component', 'Part')):
        f.add(받침(k, x, 40, 38, WHITE, BLUE, .68))
        f.lab(t, e, x, 78, 130, t=15.5, d=13.5, dc=MUTED)
    for a, b, t, e in ((X[0], X[1], '가진다', 'HAS_COMPONENT'), (X[1], X[2], '쓴다', 'USES_PART')):
        f.add(화살([(a + 50, 42), (b - 50, 42)], NAVY))
        f.lab('', t, (a + b) / 2, 8, 130, d=14.5).lab('', e, (a + b) / 2, 48, 170, d=13, dc=MUTED)
    f.add(rect(0, 138, 694, 150, 16, fill=LIGHT, stroke='none', sw=0))
    줄_ = 줄높이(15)
    코드(f, "**MATCH** (a:Asset)-[:HAS_COMPONENT]->(c:Component) //       -[:USES_PART]->(p:Part) // **WHERE** p.name = '팬 베어링' // **RETURN** a.code, c.name", 48, 156, 640, t=15)
    for k, i in ((1, 0), (2, 2), (3, 3)):
        f.add(번호(27, 161 + 줄_ * (i + .5), k, 12))
    f.add(번호(668, 164, 4, 14))
    f.lab('돌아온 결과', '', 0, 298, 300, t=15.5, al='l').lab('', '4호기에는 쿨러 팬이 없어 나오지 않는다', 116, 300, 420, d=13.5, al='l', dc=MUTED)
    f.add(rect(0, 334, 694, 40, 8, fill=PALE, stroke='none', sw=0), [line(0, y, 694, y, stroke=GREY, sw=1.8) for y in (416, 458, 500)])
    for x, t, d in ((70, 'a.code', ('HYD-01', 'HYD-02', 'HYD-03')), (360, 'c.name', ('쿨러 팬',) * 3)):
        코드(f, t, x, 354, 180, t=14.5, tc=BLUE, mid=True)
        for i, v in enumerate(d):
            f.lab('', v, x, 395 + 42 * i, 220, d=15, al='l', mid=True)
    f.add([물건('equip', 36, 395 + 42 * i, .34) for i in range(3)], [물건('fan', 336, 395 + 42 * i, .32) for i in range(3)])
    설명(f, 장)
    return f


def a10(장):
    """왼쪽 면: 저장된 관계 하나를 세 가지로 적어 물었을 때 — 화살촉을 거꾸로 적은 셋째만 0행. 오른쪽 두 면: 같은 설비를 두 번 넣었을 때 CREATE는 노드가 둘, MERGE는 하나. 맨 아래 자물쇠: 유일 제약."""
    f = Fig('a10_방향과MERGE.svg')
    f.add(면(0, 0, 584, 292, LIGHT, 20))
    f.lab('찾을 때: 화살표가 가리키는 쪽', '', 44, 12, 300, t=15.5, al='l')
    f.add(받침('equip', 176, 88, 42, WHITE, BLUE, .74), 받침('fan', 412, 88, 42, WHITE, BLUE, .74), 화살([(228, 92), (360, 92)], BLUE))
    f.lab('', '**가진다**', 294, 56, 120, d=15, dc=BLUE).lab('', '설비', 124, 88, 70, d=15, al='r', mid=True).lab('', '구성 요소', 462, 88, 110, d=15, al='l', mid=True)
    for y, q, 됨, r in ((166, '(a:Asset)-[:HAS_COMPONENT]->(c:Component)', True, '나온다'), (212, '(c:Component)<-[:HAS_COMPONENT]-(a:Asset)', True, '나온다'), (258, '(c:Component)-[:HAS_COMPONENT]->(a:Asset)', False, '0행')):
        f.add(rect(14, y - 20, 556, 40, 10, fill=WHITE, stroke=GREY if 됨 else NAVY, sw=2 if 됨 else 3), (맞음 if 됨 else 틀림)(474, y, 12))
        코드(f, q, 20, y, 446, t=13, mid=True)
        f.lab(r, '', 490, y, 80, t=15, al='l', tc=BLUE if 됨 else NAVY, mid=True)
    f.add(면(604, 0, 290, 292, LIGHT, 20), 면(910, 0, 290, 292, PALE, 20))
    f.lab('넣을 때: CREATE 두 번', '', 648, 12, 240, t=15.5, al='l').lab('넣을 때: MERGE 두 번', '', 954, 12, 240, t=15.5, al='l', tc=BLUE)
    코드(f, "CREATE (p:Part // {partNo: 'P-FAN-BRG'})", 616, 50, 270, t=13.5)
    코드(f, "MERGE (p:Part // {partNo: 'P-FAN-BRG'}) // SET p.name = '팬 베어링'", 922, 50, 270, t=13.5)
    f.add(받침('bearing', 684, 188, 46, WHITE, MUTED, .8), 받침('bearing', 814, 188, 46, WHITE, MUTED, .8), 받침('bearing', 1055, 194, 46, WHITE, BLUE, .8))
    f.lab('같은 부품이 노드 둘', '', 749, 246, 270, t=15.5).lab('노드 하나', '', 1055, 248, 200, t=15.5, tc=BLUE)
    f.add(번호(22, 28, 1), 번호(626, 28, 2), 번호(932, 28, 3))
    D = 장['설명']
    설명하나(f, 1, *D[0], 0, 306, 584)
    설명하나(f, 2, *D[1], 604, 306, 292)
    설명하나(f, 3, *D[2], 910, 306, 290)
    f.add(면(0, 443, 1200, 68, LIGHT, 16), 번호(26, 477, 4), 물건('lock', 78, 477, .58))
    f.lab('', f'**{D[3][0]}**: {D[3][1]}', 114, 477, 1076, d=15, al='l', dc=NAVY, mid=True)
    return f


# ── 고르기 ───────────────────────────────────────────────────────────────
def a13(장):
    """왼쪽: 고장 하나에 이어진 조치 후보 넷(완화 셋 · 근본 하나) — 그래프에 이어 두면 나온다. 그다음이 세 물음: SOP를 읽고 → 결정표로 안 되는 것을 빼고(넷이 셋으로) → 예상 득실로 비교해 하나로. 마지막은 담당자. 맨 아래: 이 차례를 지키는 이유."""
    f = Fig('a13_세물음.svg')
    y0 = 118
    f.add(면(0, 0, 466, 244, LIGHT, 20))
    f.add(겹고리(68, y0, 58))
    f.lab('쿨러 냉각 // 성능 상실', '고장', 68, y0, 112, t=13, d=12.5, tc=BLUE, mid=True).lab('', '원인: 핀 오염', 70, y0 + 70, 130, d=13, dc=INK2)
    for i, (k, t, 꼬리) in enumerate((('fan', '팬 최대 운전', '완화'), ('fan', '팬 최대 운전과 부하 80 %', '완화'), ('fan', '부하 70 %와 야간 핀 세척', '완화'), ('cooler', '쿨러 핀 세척', '근본'))):
        y = 34 + i * 56
        근 = 꼬리 == '근본'
        f.add(변((68, y0), (152, y), 65, 8, SKY, 3), rect(146, y - 23, 310, 46, 10, fill=WHITE, stroke=BLUE if 근 else GREY, sw=2.6), 알약(152, y - 13, 46, 26, BLUE if 근 else PALE, r=8))
        f.lab(꼬리, '', 175, y, 60, t=13, tc=WHITE if 근 else BLUE, mid=True).lab(t, '', 196, y, 256, t=14, al='l', mid=True)
    X = (586, 782, 978, 1140)
    for x, k, r in zip(X, ('sop', 'sieve', 'scale', 'owner'), (62, 62, 62, 54)):
        담 = k == 'owner'
        f.add(circle(x, 84, r, fill=WHITE if 담 else PALE, stroke=BLUE if 담 else 'none', sw=4 if 담 else 0), 물건(k, x, 84, .98 if not 담 else .9))
    for a, b, n in ((470, 520, 4), (652, 716, 4), (848, 912, 3), (1044, 1082, 1)):
        f.add(화살([(a, 84), (b, 84)], NAVY), [circle((a + b) / 2 + (i - (n - 1) / 2) * 15, 60, 5.5, fill=BLUE, stroke='none', sw=0) for i in range(n)])
    for k, (x, (t, d), 쓰) in enumerate(zip(X, 장['설명'], 장['쓰는것']), 1):
        if k < 4:
            f.add(번호(x - 60, 34, k))
        f.lab(t, '', x, 156, 190 if k < 4 else 130, t=17)
        if 쓰:
            f.add(알약(x - 54, 194, 108, 30, BLUE, r=15))
            f.lab(쓰, '', x, 209, 126, t=14, tc=WHITE, mid=True)
    f.lab('', 장['후보글'], 14, 258, 420, d=14.5, al='l', dc=INK2)
    for k, (x, w, (t, d)) in enumerate(zip((500, 696, 892, 1078), (180, 186, 178, 122), 장['설명'])):
        f.lab('', 줄(d, w, 14.5), x, 238, w, d=14.5, al='l', dc=INK2)
    f.add(면(0, 420, 1200, 91, LIGHT, 18), 뜻원(50, 465, 25, 'arrows-exchange', NAVY))
    f.lab(장['까닭'][0], 줄(장['까닭'][1], 1080, 15), 92, 465, 1090, t=17, d=15, al='l', dc=INK2, mid=True)
    return f


def a14(장):
    """왼쪽: 쿨러 핀 세척 SOP 한 편을 네 구역으로 나눈 종이. 오른쪽 줄마다 그 구역이 묻는 것 · 적는 것 · 예. 맨 아래: 결정표와 나눠 맡는 것."""
    f = Fig('a14_SOP.svg')
    f.add(종이(2, 2, 226, 426, 26, sw=3.4))
    H = 106.5
    f.lab('쿨러 핀 세척 SOP', '', 16, 12, 190, t=15, al='l')
    아이 = ('owner', 'lock', None, 'sensor')
    f.add(line(18, 46, 212, 46, stroke=SKY, sw=5), 글줄(56, 66, 140, 2, 15))
    f.add([rect(56, 128 + i * 26, 15, 15, 3, sw=2.6) for i in (0, 1, 2)], [line(82, 136 + i * 26, 196 - i * 22, 136 + i * 26, stroke=GREY, sw=5) for i in (0, 1, 2)])
    f.add([circle(63, 236 + i * 26, 5, fill=NAVY, sw=1) for i in (0, 1, 2)], [line(82, 236 + i * 26, 196 - i * 14, 236 + i * 26, stroke=GREY, sw=5) for i in (0, 1, 2)])
    f.add(표시(64, 362, 12), line(86, 362, 194, 362, stroke=GREY, sw=5), line(86, 384, 160, 384, stroke=GREY, sw=5))
    f.add([line(18, y, 212, y, stroke=GREY, sw=2.2) for y in (112, 216, 320)])
    for i, ((t, 적, 예), k) in enumerate(zip(장['구역'], 아이)):
        y = 2 + i * H
        c = y + 47
        f.add(rect(262, y, 938, 95, 14, fill=PALE if i % 2 == 0 else LIGHT, stroke='none', sw=0), 화살([(232, c), (258, c)], NAVY, sw=3, size=11))
        f.add(번호(30, c if i else 74, i + 1), circle(318, c, 38, fill=WHITE, stroke='none', sw=0), 물건(k, 318, c, .68 if k != 'sensor' else .82) if k else 아이콘('wind', 318, c, 46, BLUE, 1.9), line(730, y + 16, 730, y + 79, stroke=GREY, sw=2))
        f.lab(t, 적, 372, c, 350, t=17, d=14.5, al='l', dc=BLUE, mid=True)
        f.lab('', 줄(예, 440, 14.5), 742, c, 452, d=14.5, al='l', dc=INK2, mid=True)
    f.add(면(0, 444, 1200, 62, LIGHT, 16), 뜻원(36, 475, 17, 'arrow-right', BLUE))
    f.lab('', 장['아랫줄'], 66, 475, 1120, d=15, al='l', dc=NAVY, mid=True)
    return f


def a15(장):
    """왼쪽 위: 운전 모드 셋 — 명령이 어디서 오나(서버 · 운전 화면 앞의 사람 · 설비 옆 패널 앞의 사람). 아래 두 줄: 원격 조치는 원격 자동일 때만, 정비 요청은 언제나. 오른쪽: 두 값의 뜻."""
    f = Fig('a15_운전모드.svg')
    X = (236, 414, 602)
    for i, (x, m, t, d) in enumerate(zip(X, ('auto', 'manual', 'local'), ('원격 자동', '원격 수동', '현장 제어'), ('시스템의 명령', '사람 · 운전 화면', '사람 · 설비 옆'))):
        f.add(면(x - 86, 0, 172, 250, PALE if i == 0 else LIGHT, 16), rect(x - 74, 10, 148, 74, 37, fill=WHITE, stroke='none', sw=0))
        if m == 'auto':
            f.add(C3.g(x, 45, .62, C3.server_icon(C3.ON)))
        else:
            f.add(C3.g(x - 32, 47, .58, C3.person_icon(C3.ON)), C3.g(x + 32, 45, .6, (C3.monitor_icon if m == 'manual' else C3.panel_icon)(C3.ON)))
        f.add(화살([(x, 90), (x, 116)], BLUE if i == 0 else NAVY, sw=4, size=13), 물건('equip', x, 150, .76))
        f.lab(t, d, x, 184, 178, t=17, d=13.5, tc=BLUE if i == 0 else None, dc=INK2)
    for y, k, t, 됨 in ((322, 'fan', '원격 // 조치', (1, 0, 0)), (446, 'worker', '정비 // 요청', (1, 1, 1))):
        f.add(rect(1.5, y - 55, 691, 110, 16, fill=WHITE, stroke=GREY, sw=2.6), 물건(k, 44, y, .66))
        f.lab(t, '', 76, y, 76, t=16, al='l', mid=True)
        for x, v in zip(X, 됨):
            f.add((맞음 if v else 틀림)(x, y - 14, 17))
            f.lab('', ('해도 된다' if k == 'fan' else '낼 수 있다') if v else '하지 않는다', x, y + 8, 150, d=14.5, dc=BLUE if v else INK2)
    f.lab('운전 모드', '지금 어디서 / 조작하나', 0, 120, 140, t=16, d=14, al='l', dc=INK2, mid=True)
    f.add(번호(22, 284, 1), 번호(18, 54, 2), 번호(X[1] - 62, 308, 3), 번호(X[1] - 62, 432, 4))
    설명(f, 장)
    return f


def a왜표(장):
    """세 칸이 왼쪽에서 오른쪽으로: 글로만 적은 조건에는 빈 곳이 셋 → AI에게 읽혀도 물을 때마다 답이 다르다 → 빈 곳을 비교할 값으로 채우면 늘 같은 답. 맨 아래 면: 이렇게 적는 표준이 DMN이고 그 표가 결정표."""
    f = Fig('a왜표.svg')
    W3 = 382
    X = (0, 409, 818)
    for k, x in enumerate(X):
        f.add(면(x, 0, W3, 288, PALE if k == 2 else LIGHT, 20), 번호(x + 24, 24, k + 1))
        if k:
            f.add(화살([(x - 25, 144), (x - 3, 144)], NAVY, sw=4, size=13))
        설명하나(f, k + 1, *장['설명'][k], x, 302, W3)
    f.add(종이(46, 16, 318, 60, 15, sw=2.8))
    f.lab('팬을 오래 돌렸으면 피한다', '', 205, 47, 310, t=16, mid=True)
    for i, (t, 답) in enumerate((('어느 값을 보나', '연속 운전 시간'), ('얼마부터가 ‘오래’인가', '24시간 초과'), ('‘피한다’는 무슨 답인가', '감점'))):
        y = 118 + i * 58
        f.add(rect(16, y - 23, 226, 46, 10, fill=WHITE, stroke='none', sw=0), rect(250, y - 23, 116, 46, 10, fill=WHITE, stroke=MUTED, sw=2.6, stroke_dasharray='8 7'), 아이콘('question-mark', 308, y, 26, MUTED, 2.6))
        f.lab('', t, 24, y, 214, d=14.5, al='l', mid=True)
        x = 818
        y = 82 + i * 70
        f.add(rect(x + 12, y - 27, 222, 54, 10, fill=WHITE, stroke='none', sw=0), rect(x + 226, y - 27, 146, 54, 10, fill=BLUE, stroke='none', sw=0))
        f.lab('', t, x + 11, y, 216, d=14, al='l', mid=True).lab(답, '', x + 299, y, 146, t=14.5, tc=WHITE, mid=True)
    x = 409
    f.add(로봇(x + 82, 150, 1.3))
    for y, t, d in ((82, '“해도 된다”', '처음 물었을 때'), (214, '“피해야 한다”', '다시 물었을 때')):
        f.add(rect(x + 164, y - 40, 200, 80, 16, fill=WHITE, stroke=NAVY, sw=2.8))
        f.lab(t, d, x + 264, y, 196, t=17, d=13.5, dc=MUTED, mid=True)
    f.add(뜻원(x + 264, 148, 14, 'equal-not', NAVY))
    f.add(면(0, 436, 1200, 70, LIGHT, 16), 번호(28, 471, 4), 아이콘('table', 74, 471, 36, BLUE, 1.9))
    f.lab('', 장['아랫줄'], 100, 471, 1090, d=15, al='l', dc=NAVY, mid=True)
    return f


def a16(장):
    """위 왼쪽 표: 지금 해도 되나. 위 오른쪽 표: 불리한 점은 없나 — 물음 하나에 표 하나. 칸마다 그 값의 그림(서버 · 사람 · 팬). 오른쪽 표 아래: 딱 24시간일 때의 차이. 아래 네 칸: 표를 읽는 법."""
    f = Fig('a16_결정표.svg')

    def 표(C, y, 물음, 머리, 줄들):
        f.lab(물음, '', C[0] + (40 if C[0] == 0 else 0), y + 15, 420, t=17, al='l', mid=True)
        y += 38
        f.add(rect(C[0], y, C[2] - C[0] - 4, 36, 8, fill=GREY, stroke='none', sw=0), rect(C[2] + 4, y, C[3] - C[2] - 4, 36, 8, fill=옅파, stroke='none', sw=0))
        for i, t in enumerate(머리):
            f.lab('', f'**{t}**' if i == 2 else t, (C[i] + C[i + 1]) / 2, y + 18, C[i + 1] - C[i], d=14.5, mid=True)
        for k, r in enumerate(줄들):
            yy = y + 42 + k * 47
            f.add(rect(C[0], yy, C[2] - C[0] - 4, 41, 8, fill=LIGHT, stroke='none', sw=0), rect(C[2] + 4, yy, C[3] - C[2] - 4, 41, 8, fill=PALE, stroke='none', sw=0), line(C[1], yy + 8, C[1], yy + 33, stroke=GREY, sw=2))
            for i, t in enumerate(r):
                if i == 2:
                    f.lab(t, '', (C[2] + C[3]) / 2 + 2, yy + 20.5, 130, t=16, tc=BLUE if t != '제외' else NAVY, mid=True)
                else:
                    그, t = t if isinstance(t, tuple) else (None, t)
                    if 그:
                        f.add(물건(그, C[i] + 30, yy + 20.5, .38))
                    f.lab('', t, C[i] + 52 if 그 else (C[i] + C[i + 1]) / 2, yy + 20.5, C[i + 1] - C[i] - 56 if 그 else C[i + 1] - C[i], d=14.5, al='l' if 그 else 'c', mid=True)
    표((0, 282, 496, 648), 0, '지금 해도 되나?', ('운전 모드', '조치의 종류', '답'), ((('server', '원격 자동'), ('fan', '원격 조치'), '허용'), (('monitor', '원격 수동, 현장 제어'), ('fan', '원격 조치'), '제외'), ('-', ('worker', '정비 요청'), '허용')))
    f.lab('', '감점이 나와도 후보에는 남는다', 1200, 15, 280, d=13.5, al='r', dc=MUTED, mid=True)
    표((690, 920, 1074, 1200), 0, '불리한 점은 없나?', ('조치', '연속 운전 시간', '답'), ((('fan', '팬 최대 운전 포함'), '24시간 초과', '감점'),))
    f.add(번호(18, 15, 1), 번호(268, 101, 2, 14), 번호(634, 56, 3, 14), 번호(708, 158, 4, 14))
    for x, 초과, t in ((732, True, '초과: 딱 24시간은 빼고'), (976, False, '이상: 딱 24시간도')):
        y = 158
        f.add(line(x + 4, y, x + 214, y, stroke=GREY, sw=4), line(x + 76, y, x + 214, y, stroke=BLUE, sw=6), circle(x + 76, y, 10, fill=WHITE if 초과 else BLUE, stroke=BLUE, sw=4))
        f.lab('', t, x + 109, 172, 220, d=14)
    for i, (t, d) in enumerate(장['설명']):
        x = i * 304
        if i:
            f.add(line(x - 9, 252, x - 9, 400, stroke=GREY, sw=2))
        설명하나(f, i + 1, t, d, x, 250, 288)
    return f.내림(52)


def a빠짐(장):
    """맨 위 띠: 처음 적은 규칙 하나. 아래 세 칸: 값을 넣어 보니 맞는 규칙이 없다(누락) · 같은 답의 규칙이 둘(중복) · 다른 답의 규칙이 둘(상충). 점선은 나중에 더한 규칙. 맨 아래: 답을 낼 수 없을 때."""
    f = Fig('a빠짐.svg')

    def 규칙줄(x, y, w, 글, 답, 점=False):
        f.add(rect(x, y, w, 38, 9, fill=WHITE, stroke=MUTED if 점 else NAVY, sw=2.6, **({'stroke_dasharray': '7 6'} if 점 else {})), 알약(x + w - 60, y + 6, 53, 26, BLUE if 답 == '허용' else NAVY, r=8))
        f.lab('', 글, x + 6, y + 19, w - 66, d=13.5, al='l', mid=True).lab(답, '', x + w - 34.5, y + 19, 64, t=13.5, tc=WHITE, mid=True)
    f.add(면(0, 0, 1200, 60, LIGHT, 16))
    f.lab('처음 적은 규칙 하나', '', 18, 30, 220, t=16, al='l', mid=True)
    규칙줄(246, 11, 372, '원격 수동, 현장 제어 · 원격 조치', '제외')
    f.lab('', '실선은 처음 적은 규칙, 점선은 나중에 더한 규칙', 1186, 30, 420, d=13.5, al='r', dc=MUTED, mid=True)
    W3 = 384
    for k, (x, (t, 넣은), 더) in enumerate(zip((0, 408, 816), 장['경우'], (None, ('현장 제어 · 원격 조치', '제외'), ('원격 조치', '허용')))):
        f.add(면(x, 74, W3, 236, PALE if k == 2 else LIGHT, 20), 번호(x + 24, 100, k + 1))
        f.lab(t, '', x + 46, 100, 100, t=20, al='l', mid=True).lab('', '넣어 본 값', x + W3 - 14, 88, 120, d=13, al='r', dc=MUTED, mid=True)
        f.lab('', f'**{넣은}**', x + W3 - 14, 110, 220, d=14.5, al='r', mid=True)
        f.add(화살([(x + W3 / 2, 130), (x + W3 / 2, 154)], NAVY, sw=4, size=12))
        if 더:
            규칙줄(x + 10, 164, W3 - 20, '원격 수동, 현장 제어 · 원격 조치', '제외')
            규칙줄(x + 10, 212, W3 - 20, *더, 점=True)
            f.lab('', ('답은 같지만 같은 말을 두 번 적었다', '답이 둘로 갈린다')[k - 1], x + W3 / 2, 264, W3, d=14.5, dc=BLUE if k == 2 else INK2)
        else:
            f.add(rect(x + 14, 164, W3 - 28, 86, 9, fill=WHITE, stroke=MUTED, sw=2.6, stroke_dasharray='7 6'), 아이콘('question-mark', x + W3 / 2, 207, 40, MUTED, 2.4))
            f.lab('', '맞는 규칙이 없어 답이 안 나온다', x + W3 / 2, 264, W3, d=14.5, dc=INK2)
        설명하나(f, k + 1, *장['설명'][k], x, 324, W3)
    f.add(면(0, 440, 1200, 66, LIGHT, 16), 번호(28, 473, 4), 물건('person', 76, 473, .62))
    f.lab('', 장['아랫줄'], 106, 473, 1084, d=15, al='l', dc=NAVY, mid=True)
    return f


def a17(장):
    """왼쪽 위 면: Priority — 운전 모드로는 허용, 예상 유온으로는 제외인 규칙 둘이 함께 맞으면 앞선 답 제외 하나. 가운데 면: Collect — 맞은 감점을 모두. 아래 띠: 답에 맞은 규칙과 근거 문장을 붙인다."""
    f = Fig('a17_HitPolicy.svg')

    def 규칙줄(x, y, w, 글, 답, 점=False):
        f.add(rect(x, y, w, 40, 9, fill=WHITE, stroke=MUTED if 점 else NAVY, sw=2.6, **({'stroke_dasharray': '7 6'} if 점 else {})), 알약(x + w - 62, y + 7, 55, 26, {'허용': BLUE, '제외': NAVY}.get(답, MUTED), r=8))
        f.lab('', 글, x + 8, y + 20, w - 66, d=14, al='l', dc=MUTED if 점 else None, mid=True).lab(답, '', x + w - 34.5, y + 20, 64, t=13.5, tc=WHITE, mid=True)
    f.add(면(0, 0, 694, 236, PALE, 20), 번호(24, 26, 1))
    f.lab('Priority', '', 46, 26, 120, t=19, al='l', tc=BLUE, mid=True).lab('', '‘지금 해도 되나’는 앞선 답 하나만 낸다', 156, 27, 400, d=14.5, al='l', dc=INK2, mid=True)
    규칙줄(18, 54, 380, '원격 자동 · 원격 조치', '허용')
    규칙줄(18, 102, 380, '예상 유온 65 ℃ 이상', '제외')
    f.add(화살([(410, 98), (470, 98)], NAVY), 알약(484, 72, 150, 52, NAVY, r=12))
    f.lab('제외', '', 559, 98, 140, t=19, tc=WHITE, mid=True)
    # 예상 유온이 65도를 넘는 그림
    x0, x1, y = 60, 660, 196
    px = lambda t: x0 + (x1 - x0) * (t - 55) / 20      # noqa: E731
    f.add(line(x0, y, x1, y, stroke=GREY, sw=7), line(px(62), y, px(67.4), y, stroke=BLUE, sw=7), line(px(65), y - 22, px(65), y + 14, stroke=NAVY, sw=3.4), circle(px(62), y, 9, fill=WHITE, stroke=BLUE, sw=4), circle(px(67.4), y, 9, fill=BLUE, stroke=WHITE, sw=2.5), 번호(28, y, 2, 14))
    f.lab('', '지금 유온 62 ℃', px(62), y + 6, 150, d=13.5, dc=INK2).lab('**65 ℃ 인터록**', '', px(65) - 6, 160, 150, t=13.5, al='r', mid=True).lab('', '**예상 유온 67.4 ℃**', px(67.4) + 6, y + 6, 170, d=13.5)
    f.add(면(0, 250, 694, 150, PALE, 20), 번호(24, 276, 3))
    f.lab('Collect', '', 46, 276, 120, t=19, al='l', tc=BLUE, mid=True).lab('', '‘불리한 점은 없나’는 맞은 답을 모두 모은다', 146, 277, 420, d=14.5, al='l', dc=INK2, mid=True)
    규칙줄(18, 302, 380, '팬 최대 운전 포함 · 24시간 초과', '감점')
    규칙줄(18, 350, 380, '또 맞은 규칙이 있으면 그것도', '감점', True)
    f.add(화살([(410, 346), (470, 346)], NAVY))
    for y, 점 in ((322, False), (370, True)):
        f.add(rect(484, y - 19, 150, 38, 11, fill=WHITE if 점 else MUTED, stroke=MUTED, sw=2.6, **({'stroke_dasharray': '7 6'} if 점 else {})))
        f.lab('감점', '', 559, y, 140, t=16, tc=MUTED if 점 else WHITE, mid=True)
    f.add(rect(1.5, 415.5, 691, 94, 18, fill=WHITE, stroke=GREY, sw=2.6), 번호(24, 440, 4))
    for i, (t, d) in enumerate((('답', '제외'), ('맞은 규칙', '예상 유온 65 ℃ 이상'), ('근거 문장', '매뉴얼의 한 문장'))):
        x = 46 + i * 214
        f.add(rect(x, 428, 200, 68, 12, fill=LIGHT, stroke='none', sw=0))
        f.lab('', d and f'**{d}**', x + 100, 474, 206, d=14, mid=True).lab('', t, x + 100, 447, 190, d=13.5, dc=MUTED, mid=True)
        if i:
            f.add(아이콘('link', x - 7, 462, 24, BLUE, 2.4))
    설명(f, 장)
    return f


def a18(장):
    """가운데 조치 하나를 네 관점에서 본다. 네 칸마다 묻는 것과 볼 성과. 아래 왼쪽: 비교할 성과를 추리는 기준, 아래 오른쪽: KPI — 아직 하지 않은 조치는 잴 수 없어 미리 계산한다."""
    f = Fig('a18_BSC.svg')
    c = (600, 172)
    자리 = ((0, 0, 'coins'), (740, 0, 'users-group'), (0, 180, 'building-factory-2'), (740, 180, 'plant-2'))
    for k, ((x, y, i), (t, 묻, 성과)) in enumerate(zip(자리, 장['관점']), 1):
        왼 = x == 0
        f.add(화살([(c[0] + (-70 if 왼 else 70), c[1] + (-30 if y == 0 else 30)), (470 if 왼 else 730, y + 82)], SKY))
        f.add(면(x, y, 460, 166, PALE, 18), circle(x + 48, y + 50, 32, fill=WHITE, stroke='none', sw=0), 아이콘(i, x + 48, y + 50, 40, BLUE, 1.7), 번호(x + 20, y + 20, k, 15))
        f.lab(t, 묻, x + 90, y + 50, 326, t=18, d=14.5, al='l', dc=INK2, mid=True)
        xx = x + 14
        for s in 성과:
            w = 폭(s, 14) * 1.04 + 15
            빔 = s.startswith('(')
            골 = s in 장['고른것']
            f.add(rect(xx, y + 110, w, 36, 10, fill=BLUE if 골 else WHITE, stroke=MUTED if 빔 else BLUE, sw=2.6, **({'stroke_dasharray': '7 6'} if 빔 else {})))
            f.lab('' if 빔 else s, s.strip('()') if 빔 else '', xx + w / 2, y + 128, w + 16, t=14, d=14.5, tc=WHITE if 골 else None, dc=MUTED, mid=True)
            xx += w + 6
    f.add(circle(*c, 74, fill='#D8EAFA', stroke='none', sw=0), circle(*c, 60, fill=WHITE, stroke=BLUE, sw=4), 물건('fan', *c, .96))
    f.lab('조치 하나', '', c[0], 252, 200, t=17)
    for x, k, 꼴1, (t, d) in ((0, 5, 'filter', 장['추리기']), (606, 6, 'target-arrow', 장['KPI'])):
        f.add(rect(x + 1.5, 365.5, 590, 144, 18, fill=WHITE, stroke=GREY, sw=2.6), 뜻원(x + 50, 438, 26, 꼴1, BLUE, 채움=True), 번호(x + 20, 384, k, 15))
        f.lab(t, 줄(d, 480, 14.5), x + 94, 438, 490, t=17, d=14.5, al='l', dc=INK2, mid=True)
    return f


def a득실(장):
    """왼쪽 맨 위: 결정표가 이미 뺀 조치. 그 아래 막대 셋: 조치마다 잃는 돈 — 파랑은 못 만든 제품을 원으로 바꾼 것, 회색은 감점. 짧을수록 덜 잃는다. 막대 길이는 3-7 랩의 셈 그대로다. 오른쪽 칸: 따로 보는 안전(인터록까지 남은 온도)."""
    f = Fig('a득실.svg')
    f.add(rect(1.5, 1.5, 691, 49, 14, fill=WHITE, stroke=MUTED, sw=2.6, stroke_dasharray='8 7'), 번호(26, 26, 1), 틀림(66, 26, 13))
    f.lab('팬 최대 운전', '', 80, 26, 150, t=15, al='l', tc=MUTED, mid=True).lab('', '예상 유온이 인터록 온도를 넘어 결정표가 뺐다', 208, 27, 480, d=14.5, al='l', dc=INK2, mid=True)
    f.add(면(0, 66, 498, 444, PALE, 20), 면(512, 66, 182, 444, LIGHT, 20), 번호(24, 92, 2), 번호(536, 92, 4))
    f.lab('잃는 돈', '', 46, 92, 90, t=16.5, al='l', tc=BLUE, mid=True).lab('', '짧을수록 덜 잃는다', 136, 93, 180, d=14, al='l', dc=INK2, mid=True).lab('안전', '', 558, 92, 80, t=16.5, al='l', mid=True)
    f.lab('', '인터록까지 / 남은 온도', 603, 112, 170, d=13.5, dc=INK2)
    K = 460 / 1500300
    for i, (t, 잃, 감, 남) in enumerate((('팬 최대 운전과 부하 80 %', 445089, 200000, 6.5), ('부하 70 %와 야간 핀 세척', 888511, 0, 14.3), ('쿨러 핀 세척', 1500300, 0, 40))):
        y = 128 + i * 122
        f.lab(t, '', 10, y, 400, t=15.5, al='l')
        f.add(rect(20, y + 34, 잃 * K, 40, 6, fill=BLUE, stroke='none', sw=0))
        if 감:
            f.add(rect(20 + 잃 * K + 3, y + 34, 감 * K, 40, 6, fill=MUTED, stroke='none', sw=0), 번호(20 + (잃 + 감) * K + 24, y + 54, 3, 14))
            f.lab('감점', '', 20 + 잃 * K + 3 + 감 * K / 2, y + 54, 70, t=13.5, tc=WHITE, mid=True)
        f.lab('못 만든 제품' if 잃 * K > 110 else '', '', 20 + 잃 * K / 2, y + 54, 130, t=14, tc=WHITE, mid=True)
        yy = y + 54
        f.add(rect(536, yy - 9, 134, 18, 9, fill=WHITE, stroke=GREY, sw=2), rect(536, yy - 9, max(18, 134 * 남 / 40), 18, 9, fill=SKY, stroke='none', sw=0))
        f.lab('', f'**{남} ℃**', 603, yy + 10, 120, d=14.5, dc=NAVY)
    f.lab('', '설비를 세워 식는다', 603, yy + 34, 170, d=13, dc=INK2)
    설명(f, 장)
    return f


def a가정(장):
    """왼쪽 큰 그래프. 가로는 가정값(제품 한 개를 못 만들 때 잃는 돈), 세로는 조치마다 잃는 돈 — 아래가 낫다. 파란 선은 감점만큼 위에서 시작해 천천히, 남색 선은 0에서 시작해 빨리 오른다. 만나는 곳에서 순위가 바뀐다. 두 선은 3-7 랩의 셈(267개 + 감점 20만 원, 533개)이다."""
    f = Fig('a가정.svg')
    x0, x1, y0, y1 = 60, 672, 408, 36
    V, M = 1500, 800000
    px, py = (lambda v: x0 + (x1 - x0) * v / V), (lambda w: y0 - (y0 - y1) * w / M)
    한 = (lambda v: 267 * v + 200000, lambda v: 533 * v)
    v = 200000 / 266
    f.add(rect(x0, y1 - 8, px(v) - x0, y0 - y1 + 8, 0, fill=LIGHT, stroke='none', sw=0), rect(px(v), y1 - 8, x1 - px(v) + 14, y0 - y1 + 8, 0, fill=PALE, stroke='none', sw=0))
    f.add(화살([(x0, y0), (x1 + 20, y0)], NAVY, sw=4, size=14), 화살([(x0, y0), (x0, 14)], NAVY, sw=4, size=14))
    f.add(line(px(0), py(한[0](0)), px(V), py(한[0](V)), stroke=BLUE, sw=6), line(px(0), py(0), px(V), py(한[1](V)), stroke=NAVY, sw=6))
    f.add(line(px(v), py(한[1](v)), px(v), y0, stroke=MUTED, sw=3, stroke_dasharray='8 7'), circle(px(v), py(한[1](v)), 11, fill=WHITE, stroke=NAVY, sw=4.5), 번호(px(v) - 146, py(한[1](v)) - 62, 3))
    f.lab('순위가 바뀐다', '', px(v) - 126, py(한[1](v)) - 62, 150, t=15.5, al='l', mid=True)
    f.add(line(x0 - 14, py(200000), x0 - 14, y0, stroke=BLUE, sw=4), line(x0 - 20, py(200000), x0 - 8, py(200000), stroke=BLUE, sw=4), line(x0 - 20, y0, x0 - 8, y0, stroke=BLUE, sw=4))
    f.lab('', '**감점**', x0 - 38, (py(200000) + y0) / 2, 70, d=13.5, dc=BLUE, mid=True).lab('잃는 돈', '아래가 낫다', x0 + 10, 14, 130, t=15.5, d=13.5, al='l')
    f.lab('부하 70 %와 // 야간 핀 세척', '', px(1290), py(한[1](1290)) - 62, 150, t=14.5, al='r').lab('팬 최대 운전과 // 부하 80 %', '', px(V) + 4, py(한[0](1500)) + 52, 150, t=14.5, al='r', tc=BLUE)
    f.add(번호(x0 + 30, 436, 1))
    f.lab('제품 한 개를 못 만들 때 잃는 돈(가정값)', '', x0 + 50, 436, 420, t=15.5, al='l', mid=True).lab('', '낮게 잡으면 / **부하 70 %와 야간 핀 세척**이 낫다', (x0 + px(v)) / 2, 456, 310, d=14, dc=INK2).lab('', '높게 잡으면 / **팬 최대 운전과 부하 80 %**가 낫다', (px(v) + x1) / 2 + 14, 456, 320, d=14, dc=INK2)
    f.add(번호(px(330), py(한[1](330)) + 34, 2))
    설명(f, 장)
    return f


def a용어(장):
    """왼쪽 단은 적고 찾을 때, 오른쪽 단은 고를 때 나온 말. 배운 차례대로 일곱씩."""
    return 용어장(Fig('a용어.svg'), 장['머리들'], 장['단들'])
