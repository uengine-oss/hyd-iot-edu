"""온톨로지 파트 복습에서 디자인을 새로 지은 그림. 장마다 결론 하나를 가장 크게 보이고, 화면을 나누는 방법과 진하기를 장마다 다르게 한다. 함수 이름은 교재.py가 부르는 그림 이름과 같다."""
import sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
from 새그림 import *   # noqa: E402,F401,F403
from 새그림 import Fig, 옅은글, 번호, 판, 빈칸, 표시, 둥근, 곧은, 사물, 흐린글, 흐린선, 흐린, 화, 알약, 원글, 그림판  # noqa: E402,F401


def _클래스(f, cx, cy, w, h, 글, 색=WHITE, tc=NAVY, t=20, 테=SKY):
    """클래스는 네모, 실제 대상(인스턴스)은 동그라미 — 13장에서 가르친 읽는 법을 모든 장이 지킨다."""
    f.add(rect(cx - w / 2, cy - h / 2, w, h, 18, fill=색, stroke=테 or 'none', sw=5 if 테 else 0))
    f.lab(글, '', cx, cy, w + 10, t=t, tc=tc, mid=True)


def _모터(x, y, s=1.0):
    """구동 모터 한 대: 몸통과 식힘 날개, 앞으로 나온 축, 받침."""
    return [rect(x - 26 * s, y + 18 * s, 40 * s, 9 * s, 2, fill=NAVY, stroke='none', sw=0), rect(x + 20 * s, y - 5 * s, 20 * s, 10 * s, 2, fill=NAVY, stroke='none', sw=0), rect(x - 20 * s, y - 30 * s, 24 * s, 12 * s, 3, fill=WHITE, stroke=NAVY, sw=3 * s),
            rect(x - 38 * s, y - 20 * s, 60 * s, 40 * s, 9 * s, fill=SKY, stroke=NAVY, sw=3.4 * s), [line(x + d * s, y - 11 * s, x + d * s, y + 11 * s, stroke=NAVY, sw=3 * s) for d in (-22, -10, 2)]]



def _온도계(cx, 위, 아래, 값, 평소):
    """세로 온도계. 값 = 기름이 찬 높이(y), 평소 = (위 y, 아래 y) 띠."""
    r = 30
    return [rect(cx + 44, 평소[0], 16, 평소[1] - 평소[0], 8, fill=SKY, stroke='none', sw=0),
            rect(cx - 19, 위, 38, 아래 - 위 + 20, 19, fill=WHITE, sw=4), circle(cx, 아래 + 22, r, fill=BLUE, sw=4),
            rect(cx - 8, 값, 16, 아래 - 값 + 16, 8, fill=BLUE, stroke='none', sw=0)]


def 데정지():
    """왼쪽에서 오른쪽으로 갈수록 진해지는 세 면. 흰 면에는 뜻 모를 숫자 하나, 하늘색 면에는 평소 띠보다 높이 올라간 온도계, 파란 면에는 먼지 낀 핀에서 세척한 핀으로 가는 화살표. 맨 아래 큰 글은 저마다 답할 수 있는 것."""
    f = Fig('새4_데정지.svg')
    f.add(rect(1.5, 1.5, 317, 508, 26, fill=WHITE, stroke=GREY, sw=3), 면(338, 0, 372, 511), 면(728, 0, 472, 511, BLUE))
    f.lab('데이터', '', 160, 24, 280, t=24).lab('정보', '', 524, 24, 320, t=24).lab('지식', '', 964, 24, 420, t=24, tc=WHITE)
    f.lab('55.71', '', 160, 244, 300, t=52, mid=True)
    f.add(_온도계(434, 104, 334, 142, (236, 306)))
    f.lab('55.71 ℃', '평소보다 높다', 506, 168, 204, t=30, d=18, al='l', tc=BLUE, dc=NAVY, mid=True).lab('', '평소', 506, 271, 100, d=16, al='l', mid=True).lab('', '쿨러로 드는 기름', 506, 98, 204, d=16, al='l', mid=True)
    for x, 종, 말 in ((846, 'dust', '핀이 막혔다'), (1082, 'wash', '핀을 세척한다')):
        f.add(circle(x, 216, 84, fill=WHITE, stroke='none', sw=0), 사물.card_icon(종, x, 212, 1.3))
        f.lab('', 말, x, 314, 226, d=18, dc=WHITE)
    f.add(arrow([(940, 216), (986, 216)], WHITE, sw=7, size=20))
    f.lab('무슨 값인지 모른다', '', 160, 440, 310, t=20, tc=MUTED, mid=True).lab('지금 어떤지 안다', '', 524, 440, 360, t=23, tc=BLUE, mid=True).lab('왜 그런지, 무엇을 할지 안다', '', 964, 440, 460, t=23, tc=WHITE, mid=True)
    return f


def 합쳐짐():
    """위아래 두 줄이 같은 짜임이다. 줄마다 구동 모터 네 대. 위는 이름이 모두 같아 노드 하나로 뭉치고 「1개」, 아래는 이름 앞에 설비 코드가 짝지어져 노드 넷으로 남고 「4개」."""
    f = Fig('새4_합쳐짐.svg')
    for 줄, (y, 색, 이름, 수, 덧) in enumerate(((0, LIGHT, '이름만으로 // 구별하면', '1개', '넷이 하나로 합쳐진다'), (264, PALE, '설비 코드까지 // 붙이면', '4개', '넷이 그대로 남는다'))):
        c = y + 123
        f.add(면(0, y, 1200, 247, 색))
        f.lab(이름, '', 34, c, 236, t=20, al='l', tc=BLUE if 줄 else None, mid=True)
        for k in range(4):
            x = 322 + k * 126
            f.add(_모터(x, c - (66 if 줄 else 36), 1.0 if 줄 else 1.2), 판(x - 58, c + (50 if 줄 else 36), 116, 42, WHITE, 10))
            if 줄:
                f.add(판(x - 58, c - 24, 116, 54, BLUE, 10))
                f.lab(f'HYD-0{k + 1}', '', x, c + 3, 128, t=17, tc=WHITE, mid=True)
            f.lab('구동 모터', '', x, c + (71 if 줄 else 57), 128, t=14.5 if 줄 else 16, mid=True)
        f.add(곧은(776, c, 830, c, sw=7, size=20, color=BLUE if 줄 else NAVY))
        if 줄:
            f.add([겹고리(866 + (k % 2) * 62, c - 31 + (k // 2) * 62, 20) for k in range(4)])
        else:
            f.add(circle(897, c, 46, fill=NAVY, stroke='none', sw=0))
        f.lab(수, 덧, 1070, c, 250, t=46, d=16, tc=BLUE if 줄 else NAVY, mid=True)
    return f


def 따로적은기록():
    """맨 위에 CC-2040을 넣은 큰 검색 칸. 아래 세 줄은 기록이다. 품번 → 쿨러 코어 노드 → 오일 쿨러. 글자가 똑같은 첫 줄만 파랗게 켜지고 나머지 둘은 흐리다. 오른쪽에 크게 「1대만 나온다」."""
    f = Fig('새4_따로적은기록.svg')
    f.add(rect(2, 2, 868, 84, 42, fill=WHITE, stroke=BLUE, sw=5), 아이콘('search', 52, 44, 44, BLUE, 2.3))
    f.lab('CC-2040', '', 92, 44, 300, t=30, al='l', tc=BLUE, mid=True)
    for k, (품, 곳) in enumerate((('CC-2040', '설비 대장'), ('cc2040', '부품 목록'), ('CC2040', '정비 기록'))):
        y, 켬 = 114 + k * 136, k == 0
        c = y + 60
        f.add(면(0, y, 872, 120, BLUE if 켬 else LIGHT, 20))
        f.lab(품, 곳, 36, c, 270, t=28, d=16, al='l', tc=WHITE if 켬 else 흐린글, dc=옅은글 if 켬 else 흐린글, mid=True)
        f.add(line(270, c, 318, c, stroke=WHITE if 켬 else '#B4BDCA', sw=5), circle(366, c, 44, fill=WHITE, stroke=SKY if 켬 else GREY, sw=5), arrow([(534, c), (422, c)], WHITE if 켬 else '#B4BDCA', sw=5, size=16))
        f.lab('쓴다', '', 478, c - 26, 90, t=16, tc=WHITE if 켬 else 흐린글, mid=True).lab('쿨러 // 코어', '', 366, c, 90, t=15, tc=BLUE if 켬 else 흐린글, mid=True)
        if 켬:
            f.add(판(540, c - 46, 128, 92, WHITE, 16), 사물.card_icon('cooler', 604, c, .84))
        else:
            f.add(흐린('cooler', 604, c, .84))
        f.lab(f'{k + 1}호기 // 오일 쿨러', '', 690, c, 176, t=18, al='l', tc=WHITE if 켬 else 흐린글, mid=True)
    f.lab('', '이 부품을 쓰는 쿨러', 1042, 176, 290, d=17).lab('3대 가운데', '', 1042, 222, 290, t=24).lab('1대만', '', 1042, 260, 300, t=54, tc=BLUE).lab('나온다', '', 1042, 364, 290, t=24)
    return f


def SOP구역():
    """왼쪽에 네 구역으로 나뉜 SOP 한 장. 둘째 구역만 파랗고, 거기서 빛처럼 넓어지며 오른쪽 큰 면으로 이어진다. 큰 면에는 시작하기 전의 네 걸음이 그림으로 차례대로 있다. 넷째 구역은 아래 계기로 이어진다."""
    f = Fig('새4_SOP구역.svg')
    W1, 띠 = 420, ((30, 104), (134, 126), (260, 104), (364, 118))
    f.add(poly([(W1, 134), (500, 0), (500, 366), (W1, 260)], fill='#D3E8FA'), 면(486, 0, 714, 366))
    f.add(종이(2, 2, W1 - 4, 507, 34, edge=NAVY, sw=4))
    f.add(rect(3, 134, W1 - 4, 126, 0, fill=BLUE, stroke='none', sw=0), line(4, 364, W1 - 4, 364, stroke=GREY, sw=2.5))
    for k, ((y, h), 물음, 항목) in enumerate(zip(띠, ('어디에 쓰고 누가 하나', '무엇을 갖춰야 시작하나', '어떤 차례로 하나', '무엇을 보고 끝내나'), ('적용 대상 · 담당 역할', '전제 조건 · 안전 조건 · 준비사항', '수행 단계 · 금지 사항', '완료 확인 기준'))):
        켬 = k == 1
        번호(44, y + h / 2, k + 1, f, 20, fill=WHITE if 켬 else BLUE, t=17)
        if 켬:
            f.styles[-1][3] = BLUE
        f.lab(물음, 항목, 80, y + h / 2, 336, t=20, d=15, al='l', tc=WHITE if 켬 else None, dc=옅은글 if 켬 else None, mid=True)
    f.lab('세우기만 하면 될까?', '', 843, 14, 600, t=26, tc=BLUE)
    for k, (그림, 말) in enumerate((('power', '전원을 내리고 // 밸브를 닫는다'), ('lock', '자물쇠와 // 꼬리표를 단다'), ('gauge', '남은 압력을 // 뺀다'), ('hand', '안 켜지는지, // 압력도 확인한다'))):
        x = 584 + k * 173
        f.add(circle(x, 194, 60, fill=WHITE, stroke='none', sw=0))
        f.add(아이콘('power', x, 194, 74, BLUE, 2.1) if 그림 == 'power' else 사물.card_icon('lock', x + 2, 192, .9) if 그림 == 'lock' else 사물.g(x, 194, 1.08, 사물.gauge(사물.ON, ang=-150)) if 그림 == 'gauge' else 아이콘('checklist', x, 194, 72, BLUE, 2.0))
        if k < 3:
            f.add(arrow([(x + 72, 194), (x + 100, 194)], BLUE, sw=5, size=16))
        f.lab(말, '', x, 264, 190, t=16.5)
    f.add(path('M 526,126 L 526,114 L 816,114 L 816,126', stroke=BLUE, sw=5)).lab('잠금', '', 671, 88, 120, t=19, tc=BLUE, mid=True)
    f.add(line(W1, 436, 512, 436, stroke=BLUE, sw=4), circle(W1, 436, 8, fill=BLUE, stroke=WHITE, sw=3), 사물.g(566, 438, 1.2, 사물.gauge(사물.ON, band=True, ang=-82)))
    f.lab('깨끗해 보여도, 다시 잰 값으로 끝낸다', '', 632, 438, 560, t=22, al='l', mid=True)
    return f


def 먼저빼기():
    """왼쪽 남색 면에서 후보 넷 가운데 하나가 ✕로 걸려 멈춘다. 남은 셋만 오른쪽 밝은 면으로 넘어가 굵은 막대 길이로 비교된다. 가장 긴 파란 막대가 추천이고, 거기서 사람에게 이어진다."""
    f = Fig('새4_먼저빼기.svg')
    f.add(면(0, 0, 516, 511, NAVY), 면(536, 0, 664, 511))
    f.lab('지금 해도 되나?', '결정표로 판정한다', 36, 20, 440, t=26, d=16, al='l', tc=WHITE, dc=옅은글).lab('무엇이 나은가?', '예상 득실을 비교한다. 길수록 낫다', 572, 20, 440, t=26, d=16, al='l', tc=BLUE)
    ys, 막대 = (160, 256, 352, 448), {0: (250, SKY), 2: (400, BLUE), 3: (200, SKY)}
    for k, y in enumerate(ys):
        if k == 1:
            f.add(rect(36, y - 34, 150, 68, 12, fill='none', stroke='#7F8DA6', sw=3, stroke_dasharray='9 7'), circle(226, y, 24, fill=WHITE, stroke='none', sw=0), 아이콘('x', 226, y, 32, NAVY, 3.2))
            f.lab('버틴다', '', 111, y, 150, t=20, tc=옅은글, mid=True)
            f.lab('뺀다', '설비가 저절로 서는 // 온도까지 간다'.replace(' // ', ' / '), 266, y, 246, t=20, d=16, al='l', tc=WHITE, dc=옅은글, mid=True)
            continue
        길이, 색 = 막대[k]
        f.add(판(36, y - 34, 150, 68, WHITE, 12), 글줄(58, y - 12, 106, 2, 18), circle(226, y, 24, fill=SKY, stroke='none', sw=0), 아이콘('check', 226, y, 32, WHITE, 3.2))
        f.add(arrow([(266, y), (560, y)], SKY, sw=6, size=20), rect(576, y - 27, 길이, 54, 14, fill=색, stroke='none', sw=0))
    f.lab('추천', '', 776, ys[2], 200, t=22, tc=WHITE, mid=True)
    f.add(rect(784, ys[3] - 27, 96, 54, 14, fill='none', stroke=MUTED, sw=2.5, stroke_dasharray='8 6'))
    f.lab('', '감점', 832, ys[3], 90, d=16, dc=MUTED, mid=True)
    f.add(arrow([(986, ys[2]), (1026, ys[2])], BLUE, sw=6, size=18), 사물.card_icon('owner', 1100, ys[2] - 12, 1.35))
    f.lab('사람이 승인한다', '', 1090, 416, 206, t=18)
    return f


def 빠진말():
    """위는 매뉴얼의 한 문장, 아래는 LLM이 뽑은 답. 세 토막이 위아래로 맞춰져 있어서 가운데가 뻥 비었다는 것이 먼저 보인다. 빈 자리 바로 밑에 압력이 찬 배관이 크게 있고, 렌치를 든 손이 이음매를 풀려고 한다."""
    f = Fig('새4_빠진말.svg')
    b, c = 488, 910
    for y, 색 in ((0, LIGHT), (128, PALE)):
        f.add(면(0, y, 1200, 112, 색, 22))
    f.add(아이콘('book-2', 52, 56, 52, NAVY, 1.8), 로봇(52, 190, .82))
    f.lab('매뉴얼', '정기 점검표', 92, 56, 150, t=17, d=14, al='l', mid=True).lab('안전 // 조건 칸', '', 92, 184, 120, t=16, al='l', tc=BLUE, mid=True)
    f.add(판(b, 16, c - b, 80, BLUE, 14), rect(b, 144, c - b, 80, 14, fill=WHITE, stroke=BLUE, sw=3.5, stroke_dasharray='11 9'))
    m = (b + c) / 2
    f.lab('잠금과', '', b - 14, 56, 240, t=20, al='r', mid=True).lab('잔압 해제를 확인하기 전에는', '', m, 56, c - b, t=21, tc=WHITE, mid=True).lab('배관을 열지 않는다', '', c + 14, 56, 276, t=20, al='l', mid=True)
    f.lab('잠금이 걸린 상태에서', '', b - 14, 184, 300, t=20, al='r', mid=True).lab('이 말이 빠졌다', '', m, 184, 300, t=24, tc=BLUE, mid=True).lab('배관을 연다', '', c + 14, 184, 276, t=20, al='l', mid=True)
    f.add(arrow([(m, 238), (m, 284)], BLUE, sw=8, size=24))
    f.add(사물.배관압력(m, 402, 720), 사물.압력계(m + 226, 340, 42))
    f.add(사물.card_icon('tools', m, 334, .84))
    f.lab('압력이 남은 // 배관을 연다', '', 24, 440, 290, t=26, al='l', mid=True)
    return f


def 메모뜻():
    """맨 위에 정비 메모 한 줄이 크게 있다. 그 화살표 둘 바로 밑에, 사람 줄에는 「원인은」 「그래서」가 채워지고 컴퓨터 줄에는 물음표만 남는다."""
    f = Fig('새_메모뜻.svg')
    f.add(면(0, 172, 1200, 158), 면(0, 350, 1200, 158, LIGHT))
    f.add(종이(206, 4, 990, 128, 30, edge=NAVY, sw=4))
    for x, 말, w in ((342, '유온 상승', 260), (690, '쿨러 핀 오염', 280), (1048, '세척', 160)):
        f.lab(말, '', x, 68, w, t=28, mid=True)
    for x in (498, 896):
        f.add(화(x - 42, 68, x + 42, 68, NAVY, 7, 22), line(x, 100, x, 214, stroke=SKY, sw=3, stroke_dasharray='7 7'), line(x, 292, x, 384, stroke=GREY, sw=3, stroke_dasharray='7 7'))
    f.add(그림판('worker', 84, 251, 54), 그림판('monitor', 84, 429, 54))
    f.lab('사람', '짐작한다', 152, 251, 140, t=22, d=16, al='l', mid=True).lab('컴퓨터', '적힌 것만 안다', 152, 429, 176, t=22, d=16, al='l', mid=True)
    알약(f, 498, 251, 180, 76, '원인은', t=27)
    알약(f, 896, 251, 180, 76, '그래서', t=27)
    알약(f, 498, 429, 120, 82, '?', 흐린선, 흐린글, 34, 점선=True, r=20)
    알약(f, 896, 429, 120, 82, '?', 흐린선, 흐린글, 34, 점선=True, r=20)
    return f


def 이름붙이기():
    """큰 동그라미 넷이 한 줄로 이어진다. 동그라미 위에는 종류, 화살표 위에는 관계 이름. 원인과 조치 둘만 파랗고, 맨 아래 남색 칸의 물음에 그 둘이 답으로 이어진다."""
    f = Fig('새_이름붙이기.svg')
    X, y = (104, 418, 732, 1046), 172
    for x, 종, 말, 켬 in zip(X, ('증상', '고장 유형', '원인', '조치'), ('유온 // 상승', '쿨러 냉각 // 성능 상실', '쿨러 핀 // 오염', '쿨러 핀 // 세척'), (0, 0, 1, 1)):
        원글(f, x, y, 84, 말, BLUE if 켬 else WHITE, WHITE if 켬 else NAVY, 20, 테=None if 켬 else SKY)
        f.lab(종, '', x, 24, 220, t=21, tc=BLUE if 켬 else NAVY)
    for a, b, 말 in ((X[0] + 94, X[1] - 96, '가리킨다'), (X[2] - 94, X[1] + 96, '일으킨다'), (X[3] - 94, X[2] + 96, '없앤다')):
        f.add(화(a, y, b, y, NAVY, 6, 20))
        f.lab(말, '', (a + b) / 2, y - 48, 150, t=18, tc=BLUE)
    f.add(면(0, 356, 1200, 155, NAVY), 아이콘('search', 62, 433, 56, SKY, 2.2))
    f.lab('유온이 오른 // 원인과 조치는?', '', 108, 433, 330, t=24, al='l', tc=WHITE, mid=True)
    for x in (X[2], X[3]):
        f.add(line(x, y + 92, x, 386, stroke=BLUE, sw=5))
    알약(f, X[2], 433, 250, 80, '쿨러 핀 오염', SKY, NAVY, 24, r=18)
    알약(f, X[3], 433, 230, 80, '쿨러 핀 세척', SKY, NAVY, 24, r=18)
    return f


def 이름이다르면():
    """두 담당자가 적은 말이 크게 마주 선다. 「원인」과 「까닭」 사이에 다르다는 표시. 아래 남색 칸에서 컴퓨터가 「원인」을 찾자 왼쪽 것만 나오고 오른쪽 것은 점선으로 빠진다."""
    f = Fig('새_이름이다르면.svg')
    f.add(면(0, 0, 590, 296), 면(610, 0, 590, 296, LIGHT))
    for x, 말, 큰, 관 in ((0, '쿨러 핀 오염', '원인', '일으킨다'), (610, '팬 구동 불량', '까닭', '유발한다')):
        f.add(그림판('worker', x + 76, 64, 44))
        f.lab(말, '', x + 134, 64, 360, t=22, al='l', mid=True).lab(큰, 관, x + 295, 200, 420, t=56, d=19, tc=BLUE if not x else NAVY, mid=True)
    f.add(circle(600, 186, 46, fill=WHITE, stroke=NAVY, sw=4), 아이콘('equal-not', 600, 186, 56, NAVY, 2.4))
    f.add(판(504, 238, 192, 42, WHITE, 21)).lab('글자가 다르다', '', 600, 259, 180, t=15, mid=True)
    f.add(면(0, 320, 1200, 191, NAVY), 아이콘('search', 62, 415, 56, SKY, 2.2))
    f.lab('컴퓨터에 // 「원인」을 찾으라고 하면', '', 108, 415, 380, t=22, al='l', tc=WHITE, mid=True)
    f.add(판(520, 366, 296, 98, SKY, 18), 표시(566, 415, 22), rect(852, 366, 312, 98, 18, fill='none', stroke='#7F8DA6', sw=3, stroke_dasharray='9 7'), 아이콘('x', 896, 415, 34, 옅은글, 3))
    f.lab('쿨러 핀 오염', '', 600, 415, 210, t=22, al='l', tc=NAVY, mid=True).lab('팬 구동 불량', '빠진다', 926, 415, 230, t=21, d=16, al='l', tc=옅은글, dc=옅은글, mid=True)
    return f


def 네가지약속():
    """왼쪽에 「원인」을 적는 빈 양식 한 장. 머리칸 · 밖으로 나가는 화살표 · 적을 항목의 이름 · 별표에 번호가 붙어 있고 칸은 비어 있다. 오른쪽에 번호대로 종류 · 관계 · 속성 · 제약."""
    f = Fig('새_네가지약속.svg')
    f.add(종이(2, 4, 420, 503, 34, edge=NAVY, sw=4), rect(4, 40, 416, 92, 0, fill=BLUE, stroke='none', sw=0))
    f.lab('원인', '', 34, 86, 200, t=30, al='l', tc=WHITE, mid=True).lab('이름', '', 34, 176, 110, t=21, al='l', mid=True).lab('증거', '', 34, 330, 110, t=21, al='l', mid=True)
    f.add([rect(36, y, 348, h, 12, fill=LIGHT, stroke=흐린선, sw=3, stroke_dasharray='10 8') for y, h in ((206, 72), (360, 100))], 아이콘('asterisk', 122, 326, 32, BLUE, 3.4), 화(430, 242, 548, 242, BLUE, 7, 22))
    f.lab('일으킨다', '', 488, 192, 130, t=17, tc=BLUE)
    _클래스(f, 628, 242, 148, 96, '고장 유형', t=19)
    for x, y, n in ((380, 86, 1), (488, 280, 2), (134, 176, 3), (166, 330, 4)):
        f.add(circle(x, y, 21, fill=WHITE if n == 1 else NAVY, stroke=WHITE, sw=3))
        f.lab(str(n), '', x, y, 60, t=16, tc=NAVY if n == 1 else WHITE, mid=True)
    for k, (말, 뜻) in enumerate((('종류', '무엇인지'), ('관계', '어떻게 이어지는지'), ('속성', '무엇을 적는지'), ('제약', '꼭 지킬 것'))):
        y = 64 + k * 128
        f.add(circle(790, y, 26, fill=NAVY, stroke='none', sw=0), 아이콘(f'number-{k + 1}', 790, y, 34, WHITE, 2.6))
        f.lab(말, 뜻, 836, y, 350, t=30, d=18, al='l', tc=BLUE, mid=True)
        if k < 3:
            f.add(line(764, y + 64, 1196, y + 64, stroke=GREY, sw=2.5))
    return f


def 약속과기록():
    """위는 점선으로만 그린 빈 양식, 아래는 같은 자리에 실제 대상이 채워진 파란 그래프. 네 자리가 위아래로 딱 맞는다."""
    f = Fig('새_약속과기록.svg')
    f.add(rect(2, 2, 1196, 206, 26, fill=WHITE, stroke=MUTED, sw=3, stroke_dasharray='12 9'), 면(0, 232, 1200, 279, BLUE))
    f.lab('온톨로지', '빈 양식', 34, 105, 220, t=27, d=18, al='l', mid=True).lab('지식 그래프', '채워 넣은 서류', 34, 371, 240, t=27, d=18, al='l', tc=WHITE, dc=옅은글, mid=True)
    X = (356, 602, 848, 1094)
    for x, 종, 말 in zip(X, ('증상', '고장 유형', '원인', '조치'), ('유온 // 상승', '쿨러 냉각 // 성능 상실', '쿨러 핀 // 오염', '쿨러 핀 // 세척')):
        알약(f, x, 118, 150, 66, 종, MUTED, NAVY, 21, 점선=True, r=16)
        f.add(line(x, 156, x, 298, stroke=SKY, sw=3, stroke_dasharray='7 7'))
        원글(f, x, 371, 72, 말, WHITE, NAVY, 17)
    for a, b, 말 in ((0, 1, '가리킨다'), (2, 1, '일으킨다'), (3, 2, '없앤다')):
        s = 1 if b > a else -1
        f.add(화(X[a] + s * 80, 118, X[b] - s * 80, 118, MUTED, 5, 17), 화(X[a] + s * 78, 371, X[b] - s * 78, 371, WHITE, 6, 20))
        f.lab(말, '', (X[a] + X[b]) / 2, 50, 130, t=17, tc=BLUE).lab(말, '', (X[a] + X[b]) / 2, 326, 130, t=16, tc=WHITE, mid=True)
    return f


def 클래스와인스턴스():
    """위 남색 줄에는 갈래 이름 셋(설비 · 구성 요소 · 부품)이 크게, 아래 흰 바탕에는 그 갈래에 드는 실제 물건 셋이 그림으로 크게 있다. 점선 화살표가 아래에서 위로 올라간다."""
    f = Fig('새_클래스와인스턴스.svg')
    f.add(면(0, 0, 1200, 156, NAVY))
    f.lab('클래스', '갈래', 34, 78, 200, t=26, d=18, al='l', tc=WHITE, dc=옅은글, mid=True).lab('인스턴스', '실제 대상', 34, 356, 200, t=26, d=18, al='l', tc=BLUE, mid=True)
    X = (380, 710, 1040)
    for k, (x, 종, 말) in enumerate(zip(X, ('설비', '구성 요소', '부품'), ('1호기', '오일 쿨러', '쿨러 코어'))):
        알약(f, x, 78, 176, 70, 종, WHITE, NAVY, 23, r=16)
        f.add([line(x, y, x, y + 10, stroke=BLUE, sw=4) for y in range(196, 246, 18)], poly([(x - 13, 194), (x + 13, 194), (x, 172)], fill=BLUE))
        f.add(circle(x, 354, 98, fill=PALE, stroke='none', sw=0), 사물.핀(x - 52, 312, 104, 84) if k == 2 else 사물.card_icon(('equip', 'cooler')[k], x, 354, 1.5))
        f.lab(말, '', x, 462, 220, t=22)
    for a, b, 말 in ((X[0], X[1], '가진다'), (X[1], X[2], '쓴다')):
        f.add(화(a + 96, 78, b - 98, 78, SKY, 6, 20), 화(a + 108, 354, b - 108, 354, BLUE, 7, 22))
        f.lab(말, '', (a + b) / 2, 22, 120, t=18, tc=WHITE)
    return f


def _펌프(cx, cy, r=34):
    """펌프: 동그란 몸통과 위로 나가는 관(3회차 그림체)."""
    return [rect(cx - r * 1.5, cy + r * .5, r * 1.0, r * .5, 4, fill=WHITE, sw=3.5), rect(cx + r * .1, cy - r * 1.45, r * .5, r * .9, 4, fill=WHITE, sw=3.5), circle(cx, cy, r, fill=SKY, sw=4),
            poly([(cx - r * .32, cy + r * .36), (cx - r * .32, cy - r * .36), (cx + r * .46, cy)], fill=WHITE, stroke=NAVY, sw=3)]


def 상속():
    """왼쪽 위에 파란 「구성 요소」, 그 아래로 펌프 · 쿨러 · 팬이 매달려 있다. 공통 항목은 위에 한 번만, 제 것은 아래에. 오른쪽은 헷갈리는 세 말이 큰 글로 줄지어 있다."""
    f = Fig('새_상속.svg')
    f.add(면(120, 0, 470, 124, BLUE, 24))
    f.lab('구성 요소', '식별자 · 이름', 355, 60, 440, t=30, d=20, tc=WHITE, dc=옅은글, mid=True)
    for x, 말, 제 in ((110, '펌프', '토출 유량'), (355, '쿨러', '냉각 용량'), (600, '팬', '회전수')):
        f.add(화(x, 214, 355 + (x - 355) * .62, 134, SKY, 6, 20), 판(x - 104, 222, 208, 192, PALE, 22), _펌프(x, 294, 30) if 말 == '펌프' else 사물.card_icon({'쿨러': 'cooler', '팬': 'fan'}[말], x, 288, .95))
        f.lab(말, '', x, 374, 200, t=26, mid=True).lab('', '+ ' + 제, x, 424, 220, d=20, dc=BLUE)
    f.lab('한 종류다', '', 440, 172, 130, t=17, tc=BLUE, mid=True)
    f.add(line(748, 0, 748, 511, stroke=GREY, sw=2.5), [line(790, y, 1196, y, stroke=GREY, sw=2.5) for y in (170, 341)])
    for y, 앞, 말 in ((85, '쿨러는 구성 요소의', '한 종류다'), (255, '1호기는 설비에', '속한다'), (426, '이 오일 쿨러는 1호기의', '일부다')):
        f.lab('', 앞, 790, y - 26, 400, d=19, al='l', mid=True).lab(말, '', 790, y + 22, 400, t=30, al='l', tc=BLUE, mid=True)
    return f


def 스키마():
    """왼쪽은 남색 기준서 한 장. 네 줄 가운데 「적는 규칙」만 하늘색으로 켜져 있다. 오른쪽은 그 규칙대로 적은 기록 석 장이 모두 CC-2040이라 노드 하나로 모인다."""
    f = Fig('새_스키마.svg')
    f.add(면(0, 0, 610, 511, NAVY))
    f.lab('온톨로지 스키마', '', 34, 22, 420, t=26, al='l', tc=WHITE)
    for k, (이, 말) in enumerate((('클래스', '부품은 닳으면 갈아 끼우는 것'), ('속성', '품번은 글자로, 꼭 적는다'), ('적는 규칙', '대문자, 숫자 앞에 빼기 표시'), ('관계', '구성 요소가 부품을 쓴다'))):
        y, 켬 = 136 + k * 99, k == 2
        f.add(판(20, y - 42, 570, 84, SKY if 켬 else '#22395C', 16))
        f.lab(이, '', 44, y, 160, t=20, al='l', tc=NAVY if 켬 else SKY, mid=True).lab('', 말, 196, y, 390, d=19, al='l', dc=NAVY if 켬 else WHITE, mid=True)
    for k, 곳 in enumerate(('설비 대장', '부품 목록', '정비 기록')):
        y = 78 + k * 178
        f.add(종이(650, y - 62, 206, 124, 24, edge=BLUE, sw=4))
        f.lab('CC-2040', 곳, 753, y, 200, t=24, d=16, tc=BLUE, mid=True)
        f.add(곧은(870, y, 962 if k == 1 else 976, y + (1 - k) * 128, sw=7, size=20))
    f.add(겹고리(1072, 256, 84, True))
    f.lab('쿨러 // 코어', '', 1072, 256, 150, t=25, tc=WHITE, mid=True).lab('노드 하나', '', 1072, 398, 240, t=26, tc=BLUE).lab('공통 식별자', '', 1072, 104, 240, t=21, tc=NAVY, mid=True)
    return f


def 검증():
    """기록 넷이 왼쪽에서 와서 남색 문을 지난다. 맨 위 하나만 파란 칸으로 통과하고, 나머지 셋은 까닭이 적힌 채 돌아선다."""
    f = Fig('새_검증.svg')
    f.add(면(566, 0, 128, 511, NAVY, 20), 아이콘('shield-check', 630, 214, 78, WHITE, 1.7))
    f.lab('검증', '', 630, 284, 130, t=24, tc=WHITE)
    for k, 까 in enumerate(('지식 그래프에 넣는다', '적는 규칙이 다르다', '개수가 넘친다', '꼭 적을 것이 빠졌다')):
        y, 켬 = 57 + k * 132, k == 0
        f.add(면(0, y - 57, 470, 114, PALE if 켬 else LIGHT, 18), 화(482, y, 552, y, BLUE if 켬 else 흐린선, 6, 18))
        f.add(면(716, y - 57, 484, 114, BLUE, 18) if 켬 else rect(718, y - 55, 480, 110, 18, fill=WHITE, stroke=GREY, sw=3))
        f.add(circle(768, y, 25, fill=WHITE if 켬 else NAVY, stroke='none', sw=0), 아이콘('check' if 켬 else 'x', 768, y, 34, BLUE if 켬 else WHITE, 3.2))
        f.lab(까, '', 808, y, 384, t=23, al='l', tc=WHITE if 켬 else None, mid=True)
    f.lab('CC-2040', '', 34, 57, 300, t=30, al='l', tc=BLUE, mid=True).lab('cc2040', '', 34, 189, 300, t=30, al='l', mid=True)
    f.add([line(62, 285 + k * 24, 150, 321, stroke=흐린선, sw=3) for k in range(4)], [circle(58, 285 + k * 24, 9, fill=NAVY, stroke='none', sw=0) for k in range(4)], circle(158, 321, 20, fill=SKY, sw=3))
    f.lab('모터 1대, 설비 4대', '', 192, 321, 278, t=19, al='l', mid=True).lab('유온 센서', '', 34, 453, 200, t=24, al='l', mid=True)
    f.add(rect(212, 423, 224, 60, 12, fill=WHITE, stroke=MUTED, sw=3, stroke_dasharray='9 7'))
    f.lab('', '측정 단위가 없다', 324, 453, 222, d=18, mid=True)
    return f


def 역량질문():
    """질문 한 문장이 맨 위에 크게 있고, 낱말마다 선이 내려와 아래 그림의 한 자리가 된다. 낱말에 없던 「가진다」만 점선이다."""
    f = Fig('새_역량질문.svg')
    f.add(면(0, 0, 1200, 108, NAVY))
    X = (102, 330, 600, 842, 1072)
    for x, 말, w in zip(X, ('2호기', '오일 쿨러에', '갈아 끼울', '부품의', '품번은?'), (170, 270, 230, 180, 200)):
        f.lab(말, '', x, 54, w, t=30, tc=WHITE, mid=True)
        f.add(line(x - w / 2 + 22, 88, x + w / 2 - 22, 88, stroke=SKY, sw=6))
    y = 330
    N = (124, 470, 822)
    for a, b, c in ((X[0], N[0], y - 72), (X[1], N[1], y - 72), (X[2], 646, y - 62), (X[3], N[2], y - 72), (X[4], 1090, y - 52)):
        f.add(path(f'M {a},116 C {a},{(116 + c) / 2} {b},{(116 + c) / 2} {b},{c}', stroke=SKY, sw=4))
    for x, 말 in zip(N, ('설비', '구성 // 요소', '부품')):
        _클래스(f, x, y, 168, 128, 말, BLUE, WHITE, 26, None)
    f.add([line(214 + k * 30, y, 230 + k * 30, y, stroke=NAVY, sw=6) for k in range(5)], head(382, y, 0, NAVY, 22), 화(560, y, 732, y, BLUE, 8, 26), line(910, y, 990, y, stroke=BLUE, sw=5))
    f.add(path(f'M 990,{y} L 1024,{y - 44} L 1190,{y - 44} L 1190,{y + 44} L 1024,{y + 44} Z', fill=PALE, stroke=BLUE, sw=4), circle(1018, y, 7, fill=BLUE, stroke='none', sw=0))
    f.lab('품번', '', 1108, y, 140, t=26, tc=BLUE, mid=True).lab('쓴다', '', 646, y - 56, 120, t=22, tc=BLUE).lab('가진다', '', 297, y - 56, 130, t=22)
    f.lab('클래스', '', N[0], 432, 180, t=20, tc=MUTED).lab('낱말에 없어도 필요하다', '', 297, 474, 340, t=18, tc=NAVY).lab('클래스', '', N[1], 432, 180, t=20, tc=MUTED).lab('관계', '', 646, 432, 120, t=20, tc=MUTED).lab('클래스', '', N[2], 432, 180, t=20, tc=MUTED).lab('속성', '', 1098, 432, 160, t=20, tc=MUTED)
    f.add(line(297, y + 16, 297, 468, stroke=NAVY, sw=2.5))
    return f


def 표와그래프():
    """왼쪽은 표 셋에서 한 행씩. 같은 코드가 적힌 칸끼리 위아래로 이어져 품번에 닿는다. 오른쪽 파란 면은 이어 둔 동그라미 셋을 곧장 따라가 같은 품번에 닿는다."""
    f = Fig('새_표와그래프.svg')
    f.add(면(0, 0, 590, 511, LIGHT), 면(610, 0, 590, 511, BLUE))
    f.lab('관계형 DB', '어느 표, 어느 열인지 알아야 한다', 295, 22, 570, t=28, d=22, dc=NAVY).lab('그래프 DB', '관계의 이름과 방향만 알면 된다', 905, 22, 570, t=28, d=22, tc=WHITE, dc=WHITE)
    C = (218, 356, 494)
    f.add(line(C[1], 190, C[1], 310, stroke=BLUE, sw=9), line(C[2], 310, C[2], 430, stroke=BLUE, sw=9))
    for y, 표, 칸들 in ((190, '설비', {0: '2호기', 1: 'HYD-02'}), (310, '구성 // 요소', {0: '오일 쿨러', 1: 'HYD-02', 2: '구성 요소 // 코드'}), (430, '짝', {2: '구성 요소 // 코드', 1: 'CC-2040'})):
        f.add(rect(20, y - 40, 548, 80, 14, fill=WHITE, stroke=흐린선, sw=3), rect(20, y - 40, 122, 80, 14, fill=NAVY, stroke='none', sw=0))
        f.lab(표, '', 81, y, 126, t=18, tc=WHITE, mid=True)
        for k, 말 in 칸들.items():
            답, 코 = 말 == 'CC-2040', 말 in ('HYD-02', '구성 요소 // 코드')
            if 답 or 코:
                f.add(판(C[k] - 65, y - 32, 130, 64, BLUE if 답 else SKY, 10))
            f.lab(말, '', C[k], y, 142, t=15 if '코드' in 말 else 17, tc=WHITE if 답 else NAVY, mid=True)
    for k, 말 in enumerate(('2호기', '오일 // 쿨러', '쿨러 // 코어')):
        x = 706 + k * 199
        f.add(circle(x, 310, 78 if k == 2 else 68, fill=WHITE, stroke='none', sw=0))
        f.lab(말, 'CC-2040' if k == 2 else '', x, 310, 150, t=21, d=18, dc=BLUE, mid=True)
        if k:
            f.add(화(x - 128, 310, x - (84 if k == 2 else 74), 310, WHITE, 8, 24))
            f.lab(('가진다', '쓴다')[k - 1], '', x - 100, 214, 130, t=21, tc=WHITE, mid=True)
    return f


def 길쿼리():
    """위에는 관계 그림, 아래 남색 편집기에는 쿼리 세 줄. 동그라미마다 점선이 내려와 쿼리의 괄호를 가리킨다. 줄 오른쪽에 그 줄이 하는 일이 하늘색으로 적혀 있다."""
    f = Fig('새_길쿼리.svg')
    f.add(면(0, 172, 1200, 339, NAVY))
    X = (262, 736, 1078)
    for x, 말 in zip(X, ('2호기', '오일 // 쿨러', '쿨러 // 코어')):
        원글(f, x, 66, 62, 말, BLUE, WHITE, 20)
        f.add(line(x, 136, x, 214, stroke=SKY, sw=3.5, stroke_dasharray='7 6'))
    for a, b, 말 in ((X[0], X[1], '가진다'), (X[1], X[2], '쓴다')):
        f.add(화(a + 72, 66, b - 74, 66, BLUE, 7, 22))
        f.lab(말, '', (a + b) / 2, 14, 130, t=20, tc=BLUE)
    f.lab("MATCH (:Asset {code: 'HYD-02'})-[:HAS_COMPONENT]->(c:Component)-[:USES_PART]->(p:Part)", '', 26, 244, 1170, t=17, al='l', tc=WHITE, mid=True)
    f.lab('이 길에 맞는 것을 모두 찾는다', '', 26, 292, 600, t=19, al='l', tc=SKY, mid=True)
    f.lab("WHERE c.name = '오일 쿨러'", '', 26, 378, 480, t=21, al='l', tc=WHITE, mid=True).lab('오일 쿨러만 남긴다', '', 520, 378, 420, t=19, al='l', tc=SKY, mid=True)
    f.lab('RETURN p.partNo', '', 26, 456, 480, t=21, al='l', tc=WHITE, mid=True).lab('품번을 돌려받는다', '', 520, 456, 420, t=19, al='l', tc=SKY, mid=True)
    f.add(line(26, 330, 1174, 330, stroke='#3A4F70', sw=2.5), line(26, 416, 900, 416, stroke='#3A4F70', sw=2.5), 판(944, 366, 226, 116, WHITE, 18))
    f.lab('CC-2040', '', 1057, 424, 220, t=28, tc=BLUE, mid=True)
    return f


def SOP와결정표():
    """맨 위에 조건 한 문장. 아래는 시간의 흐름이다. 왼쪽 「고를 때」에는 결정표, 오른쪽 「하기 직전」에는 SOP. 그사이에 운전 모드가 바뀔 수 있어서 두 번 본다."""
    f = Fig('새_SOP와결정표.svg')
    f.lab('“원격 조치는 운전 모드가 원격 자동일 때만 한다.”', '', 600, 36, 1180, t=27, mid=True)
    f.add(면(0, 92, 540, 419), 면(660, 92, 540, 419, BLUE))
    f.lab('고를 때', '결정표', 270, 116, 400, t=28, d=20, tc=BLUE).lab('하기 직전', 'SOP', 930, 116, 400, t=28, d=20, tc=WHITE, dc=옅은글)
    for y, 말, ok in ((270, '원격 자동', 1), (362, '원격 수동', 0), (454, '현장 제어', 0)):
        f.add(판(32, y - 38, 476, 76, WHITE, 14), 표시(462, y, 22, bool(ok)))
        f.lab(말, '', 58, y, 240, t=22, al='l', mid=True).lab('할 수 있다' if ok else '할 수 없다', '', 262, y, 180, t=20, al='l', tc=BLUE if ok else MUTED, mid=True)
    f.add(종이(706, 232, 448, 252, 34, edge=WHITE, sw=0), circle(764, 316, 26, fill='none', stroke=BLUE, sw=5), 아이콘('check', 764, 316, 40, BLUE, 3.4), 글줄(738, 396, 380, 3, 28, h=8))
    f.lab('운전 모드가 // 원격 자동인가?', '', 810, 316, 330, t=23, al='l', mid=True)
    f.add(circle(600, 300, 50, fill=NAVY, stroke=WHITE, sw=8), 아이콘('refresh', 600, 300, 54, WHITE, 2.2))
    f.lab('그사이 // 바뀔 수 // 있다', '', 600, 364, 130, t=17)
    return f


def 규칙겹침():
    """왼쪽 「찾아서 고친다」 — 규칙이 빈 자리, 똑같은 규칙 둘, 서로 맞서는 규칙 둘. 오른쪽 파란 면 「함께 맞으면」 — 제외를 앞세우기와 모두 모으기."""
    f = Fig('새_규칙겹침.svg')
    f.lab('찾아서 고친다', '', 6, 30, 560, t=25, al='l', mid=True)
    f.add([line(0, y, 610, y, stroke=GREY, sw=2.5) for y in (64, 214, 364)])
    for y, 말, 뜻 in ((139, '누락', '맞는 규칙이 없다'), (289, '중복', '같은 규칙이 둘'), (438, '상충', '답이 서로 다르다')):
        f.lab(말, 뜻, 330, y, 290, t=30, d=19, al='l', mid=True)
    f.add(rect(42, 98, 216, 82, 16, fill=WHITE, stroke=흐린선, sw=4, stroke_dasharray='11 9'), 판(6, 254, 138, 70, NAVY, 14), 판(158, 254, 138, 70, NAVY, 14))
    f.lab('?', '', 150, 139, 100, t=30, tc=흐린글, mid=True).lab('제외', '', 75, 289, 130, t=21, tc=WHITE, mid=True).lab('제외', '', 227, 289, 130, t=21, tc=WHITE, mid=True)
    f.add(판(6, 403, 128, 70, NAVY, 14), 판(170, 403, 128, 70, BLUE, 14), 아이콘('bolt', 152, 438, 44, SKY, 2.8))
    f.lab('제외', '', 70, 438, 130, t=21, tc=WHITE, mid=True).lab('허용', '', 234, 438, 130, t=21, tc=WHITE, mid=True)
    f.add(면(650, 0, 550, 511, BLUE), line(684, 64, 1166, 64, stroke='#5E9BD8', sw=2.5), line(684, 280, 1166, 280, stroke='#5E9BD8', sw=2.5))
    f.lab('함께 맞으면', '', 690, 32, 460, t=25, al='l', tc=WHITE, mid=True)
    f.lab('Priority', '제외가 앞선다', 690, 172, 230, t=28, d=19, al='l', tc=WHITE, dc=옅은글, mid=True).lab('Collect', '모두 모은다', 690, 396, 230, t=28, d=19, al='l', tc=WHITE, dc=옅은글, mid=True)
    f.add(판(944, 92, 210, 76, WHITE, 14), rect(966, 184, 166, 62, 14, fill='none', stroke=옅은글, sw=3, stroke_dasharray='9 7'))
    f.lab('제외', '', 1049, 130, 180, t=25, tc=NAVY, mid=True).lab('허용', '', 1049, 215, 150, t=19, tc=옅은글, mid=True)
    f.add(path('M 940,350 L 940,462 Q 940,478 956,478 L 1142,478 Q 1158,478 1158,462 L 1158,350', stroke=WHITE, sw=6), 판(962, 402, 88, 58, SKY, 10), 판(1054, 402, 88, 58, SKY, 10), 판(1008, 334, 88, 58, SKY, 10))
    for x, y in ((1006, 431), (1098, 431), (1052, 363)):
        f.lab('감점', '', x, y, 100, t=17, tc=NAVY, mid=True)
    return f


def 지표():
    """왼쪽은 네 층짜리 건물처럼 쌓인 네 관점, 화살표가 아래에서 위로 간다. 오른쪽 위는 큰 숫자 95 %와 그 셈법, 오른쪽 아래는 먼저 떨어지는 선과 나중에 떨어지는 선."""
    f = Fig('새_지표.svg')
    for k, (말, 뜻, 색) in enumerate((('재무', '돈', NAVY), ('고객', '약속', BLUE), ('내부 프로세스', '일', SKY), ('학습과 성장', '사람과 지식', PALE))):
        y, 진 = k * 130, k < 2
        f.add(판(0, y, 490, 121, 색, 18))
        f.lab(말, '', 30, y + 60, 260, t=25, al='l', tc=WHITE if 진 else NAVY, mid=True).lab('', 뜻, 466, y + 60, 190, d=20, al='r', dc=WHITE if 진 else NAVY, mid=True)
    f.lab('설비 가동률', '실제 생산 시간 ÷ 계획 가동 시간', 548, 76, 450, t=36, d=20, al='l', tc=BLUE, dc=NAVY, mid=True).lab('목표 // 95 %', '', 1192, 76, 180, t=24, al='r', mid=True)
    f.add(line(560, 172, 1196, 172, stroke=GREY, sw=2.5))
    f.add(path('M 760,250 L 850,250 C 890,250 890,316 930,316 L 1190,316', stroke=BLUE, sw=9), path('M 760,398 L 1010,398 C 1050,398 1050,464 1090,464 L 1190,464', stroke=NAVY, sw=9))
    f.add(line(890, 214, 890, 496, stroke=SKY, sw=3, stroke_dasharray='8 7'), line(1050, 366, 1050, 496, stroke=흐린선, sw=3, stroke_dasharray='8 7'))
    f.lab('선행 지표', '가동률', 560, 272, 200, t=23, d=18, al='l', tc=BLUE, mid=True).lab('후행 지표', '납기 준수율', 560, 424, 200, t=23, d=18, al='l', mid=True)
    f.lab('먼저 떨어진다', '', 948, 250, 250, t=19, al='l', tc=BLUE).lab('나중에', '', 1064, 388, 130, t=19, al='l')
    return f


def 잣대와가정():
    """왼쪽은 단위가 다른 것을 재는 두 잣대. 오른쪽 큰 그래프에서 두 선이 엇갈리는 한 점에 「순위가 바뀐다」가 붙어 있다."""
    f = Fig('새_잣대와가정.svg')
    for y, 아, 말, 뜻 in ((90, 'coin', '돈으로', '못 만든 개수 × 손해'), (258, 'ruler-2', '점수로', '0점 ~ 100점')):
        f.add(circle(58, y, 54, fill=PALE, stroke='none', sw=0), 아이콘(아, 58, y, 62, BLUE, 1.9))
        f.lab(말, 뜻, 136, y, 260, t=28, d=18, al='l', mid=True)
    f.add(면(0, 366, 384, 145, NAVY))
    f.lab('얼마로 볼지는 // 사람이 정한다', '', 192, 438, 370, t=23, tc=WHITE, mid=True)
    f.add(면(424, 0, 776, 511))
    f.add(line(490, 396, 1160, 396, stroke=NAVY, sw=5), line(490, 396, 490, 60, stroke=NAVY, sw=5), line(490, 236, 1156, 236, stroke=BLUE, sw=11), line(490, 112, 1156, 360, stroke=NAVY, sw=11), line(823, 250, 823, 396, stroke=흐린선, sw=3, stroke_dasharray='9 7'))
    f.add(circle(823, 236, 24, fill=WHITE, stroke=SKY, sw=9))
    알약(f, 823, 160, 246, 62, '순위가 바뀐다', SKY, NAVY, 22, r=18)
    f.lab('', '위로 갈수록 낫다', 474, 14, 240, d=17, al='l')
    f.lab('세우고 고친다', '', 520, 66, 220, t=18, al='l').lab('돌리면서 버틴다', '', 1160, 184, 220, t=18, al='r', tc=BLUE)
    f.lab('설비가 한 시간 설 때 잃는 돈', '', 823, 440, 460, t=20).lab('', '적게 본다', 500, 406, 130, d=17, al='l').lab('', '크게 본다', 1160, 406, 130, d=17, al='r')
    return f


def 원천셋():
    """왼쪽에 자료 셋, 오른쪽에 큰 지식 그래프. 표와 글은 코드와 LLM을 거쳐 그래프로 들어가고, 계속 바뀌는 값은 점선으로만 이어져 그때 읽는다."""
    f = Fig('새_원천셋.svg')
    for k, (말, 뜻, 옮) in enumerate((('계속 바뀌는 값', '유온, 재고', '그때 읽는다'), ('표', '설비 대장', '코드가 옮긴다'), ('글', '정비 매뉴얼', 'LLM이 뽑는다'))):
        y = 85 + k * 170
        f.add(circle(80, y, 72, fill=PALE if k else LIGHT, stroke='none', sw=0), 아이콘('activity-heartbeat', 80, y, 86, MUTED, 1.7) if not k else 사물.card_icon(('sheet', 'manual')[k - 1], 80, y, 1.0))
        f.lab(말, 뜻, 170, y, 262, t=23, d=18, al='l', mid=True)
        if k:
            f.add(화(422, y, 494, y, BLUE, 7, 22), 판(508, y - 50, 268, 100, BLUE if k == 1 else NAVY, 50))
            f.lab(옮, '', 642, y, 270, t=23, tc=WHITE, mid=True)
        else:
            f.add(line(426, y, 500, y, stroke=흐린선, sw=5, stroke_dasharray='10 9'), rect(510, y - 48, 264, 96, 48, fill=WHITE, stroke=흐린선, sw=4, stroke_dasharray='11 9'))
            f.lab(옮, '', 642, y, 260, t=23, tc=MUTED, mid=True)
    f.add(path('M 784,85 L 842,85 L 922,166', stroke=흐린선, sw=5, stroke_dasharray='10 9'), 화(792, 255, 866, 255, BLUE, 9, 26), 휜화살((786, 425), (904, 344), -42, sw=9, size=24, 휨=60, color=NAVY))
    f.add(circle(1034, 255, 156, fill=BLUE, stroke='none', sw=0), circle(1034, 218, 82, fill=WHITE, stroke='none', sw=0), 사물.card_icon('graph', 1034, 218, 1.25))
    f.lab('', '어디서 읽을지만 적는다', 790, 40, 330, d=18, al='l', mid=True)
    f.lab('지식 그래프', '', 1034, 316, 270, t=26, tc=WHITE)
    return f


def 일곱단계():
    """길 하나가 위아래 두 줄을 오르내린다. 위 파란 줄은 사람이 하는 셋, 아래 옅은 줄은 코드와 LLM이 하는 넷. 동그라미마다 그림과 번호, 아래에 이름."""
    f = Fig('새_일곱단계.svg')
    f.add(면(0, 0, 1200, 236, BLUE), 면(0, 256, 1200, 255, LIGHT))
    f.lab('사람', '', 30, 150, 150, t=27, al='l', tc=WHITE, mid=True).lab('코드와 // LLM', '', 30, 384, 160, t=25, al='l', mid=True)
    P = [(216 + k * 149, 150 if k in (0, 4, 6) else 344) for k in range(7)]
    for (a, b), (c, d) in zip(P, P[1:]):
        f.add(path(f'M {a},{b} C {(a + c) / 2},{b} {(a + c) / 2},{d} {c},{d}', stroke=SKY, sw=9))
    for k, ((x, y), 말, 아) in enumerate(zip(P, ('원천 고르기', '청킹', '추출', '개체 연결', '검토', '적재', '역량 질문'), ('file-search', 'cut', 'forms', 'link', 'eye-check', 'database-import', 'message-question'))):
        위 = y < 200
        f.add(circle(x, y, 56, fill=WHITE, stroke='none' if 위 else BLUE, sw=0 if 위 else 5), 아이콘(아, x, y, 60, BLUE, 1.9), circle(x + 44, y - 44, 18, fill=NAVY, stroke=WHITE, sw=3))
        f.lab(str(k + 1), '', x + 44, y - 44, 60, t=14, tc=WHITE, mid=True)
        f.lab(말, '', x, 28 if 위 else y + 66, 170, t=20, tc=WHITE if 위 else None)
    return f


def 개체연결():
    """위 파란 길은 이미 있던 2호기와 오일 쿨러에 새로 넣는 고장과 조치(점선 테)가 이어진다. 아래는 오일 쿨러를 하나 더 만들어서, 새 길이 2호기와 따로 떠 있다."""
    f = Fig('새_개체연결.svg')
    f.add(면(0, 0, 1200, 262, BLUE), 면(0, 280, 1200, 231, LIGHT))
    f.lab('있는 것에 // 잇는다', '', 34, 158, 190, t=23, al='l', tc=WHITE, mid=True).lab('또 만들면', '오일 쿨러가 둘', 34, 396, 200, t=23, d=18, al='l', mid=True)
    f.lab('이미 있다', '', 380, 36, 220, t=20, tc=SKY, mid=True).lab('새로 넣는다', '', 964, 36, 240, t=20, tc=SKY, mid=True)
    X, 조 = (296, 464, 676, 868, 1060), {0: '2호기', 1: '오일 // 쿨러', 2: '오일 // 쿨러', 3: '쿨러 냉각 // 성능 상실', 4: '쿨러 핀 // 세척'}
    f.add(line(X[0], 158, X[4], 158, stroke=SKY, sw=10), line(X[0], 396, X[1], 396, stroke=NAVY, sw=8), line(X[2], 396, X[4], 396, stroke=BLUE, sw=8))
    for y, 위 in ((158, 1), (396, 0)):
        for k, x in enumerate(X):
            if 위 and k == 2:
                continue
            새 = k > 1
            f.add(circle(x, y, 74 if 위 else 70, fill=(BLUE if 위 else WHITE) if 새 else WHITE, stroke=(WHITE if 위 else BLUE) if 새 else NAVY, sw=5, **({'stroke_dasharray': '13 9'} if 새 else {})))
            f.lab(조[k], '', x, y, 156, t=17 if k == 3 else 19, tc=(WHITE if 위 else BLUE) if 새 else NAVY, mid=True)
    f.add(circle(570, 396, 28, fill=NAVY, stroke='none', sw=0), 아이콘('x', 570, 396, 34, WHITE, 3.2))
    return f


def 볼줄():
    """왼쪽 점 242개가 뽑아 온 줄이고 파란 점 58개가 사람이 읽을 줄이다. 그 위에 큰 숫자 58. 오른쪽은 파란 점이 되는 네 가지."""
    f = Fig('새_볼줄.svg')
    f.lab('58줄', '', 0, 62, 260, t=58, al='l', tc=BLUE, mid=True).lab('', '242줄 가운데 / 사람이 읽은 줄', 268, 62, 300, d=21, al='l', dc=NAVY, mid=True)
    뽑 = {97, 134, 171, 203, 228}
    for n in range(242):
        c, 줄 = n % 22, n // 22
        켬 = n < 53 or n in 뽑
        f.add(circle(14 + c * 28.4, 160 + 줄 * 33, 10, fill=(SKY if n in 뽑 else BLUE) if 켬 else '#DDE3EA', stroke='none', sw=0))
    f.add([line(690, y, 1196, y, stroke=GREY, sw=2.5) for y in (128, 256, 384)])
    for k, (아, 말) in enumerate((('flag', '코드가 표시한 줄'), ('shield-check', '안전 조건과 금지 사항'), ('link-off', '이을 자리를 못 정한 줄'), ('dice-3', '나머지에서 뽑은 다섯 줄'))):
        y = 64 + k * 128
        f.add(circle(736, y, 42, fill=SKY if k == 3 else BLUE, stroke='none', sw=0), 아이콘(아, 736, y, 48, WHITE, 2.1))
        f.lab(말, '', 802, y, 396, t=24, al='l', mid=True)
    return f


def 거꾸로짚기():
    """맨 위 물음에 답 하나가 비어 있다. 아래에서 뒤에서부터 한 칸씩 되짚는다: 그래프에 있나, 후보에 있나, 매뉴얼에만 있나. 있는 곳에서 화살표가 내려가 빠진 단계를 가리킨다."""
    f = Fig('새_거꾸로짚기.svg')
    f.add(면(0, 0, 1200, 104, NAVY))
    f.lab('배관을 열기 전에 무엇을 확인하나?', '', 34, 52, 620, t=25, al='l', tc=WHITE, mid=True)
    알약(f, 800, 52, 170, 62, '잠금', SKY, NAVY, 23, r=16)
    f.add(rect(914, 21, 256, 62, 16, fill='none', stroke=SKY, sw=4, stroke_dasharray='11 8'))
    f.lab('잔압 해제', '', 1042, 52, 250, t=23, tc=SKY, mid=True)
    for k, (아, 말, 답, 뜻) in enumerate((('graph', '지식 그래프에 있다', '쿼리나 연결', '여기가 잘못됐다'), ('stack', '지식 후보에 있다', '검토나 적재', '여기서 빠졌다'), ('manual', '매뉴얼에만 있다', '추출', '뽑을 때 빠졌다'))):
        x = 190 + k * 410
        f.add(circle(x, 210, 76, fill=PALE, stroke='none', sw=0), 사물.card_icon(아, x, 210, 1.05))
        f.lab(말, '', x, 296, 330, t=23)
        f.add(화(x, 346, x, 388, BLUE, 8, 24), 판(x - 160, 402, 320, 109, BLUE, 22))
        f.lab(답, 뜻, x, 456, 320, t=26, d=18, tc=WHITE, dc=옅은글, mid=True)
        if k < 2:
            f.add(화(x + 112, 210, x + 296, 210, 흐린선, 7, 22))
            f.lab('없으면', '', x + 205, 162, 130, t=19, tc=MUTED)
    return f


def 출처꼬리표():
    """왼쪽 지식 노드에 큰 파란 꼬리표가 매달려 있다. 오른쪽에서는 새 판의 8.6절만 바뀌었고, 지식 일곱 개 가운데 그 꼬리표가 붙은 하나만 파랗게 켜진다."""
    f = Fig('새_출처꼬리표.svg')
    f.add(circle(96, 92, 80, fill=PALE, stroke=BLUE, sw=5), path('M 150,152 C 168,190 150,206 128,232', stroke=NAVY, sw=5))
    f.lab('지식 // 한 줄', '', 96, 92, 150, t=22, mid=True)
    f.add(path('M 128,222 L 40,286 L 40,490 Q 40,511 61,511 L 409,511 Q 430,511 430,490 L 430,286 L 342,222 Z', fill=BLUE, stroke='none', sw=0), circle(128, 252, 12, fill=WHITE, stroke='none', sw=0))
    f.lab('쿨러 매뉴얼 // 2판 8.6절', '사람이 확인함', 235, 382, 380, t=30, d=20, tc=WHITE, dc=옅은글, mid=True)
    for x, 판이, 색 in ((560, '2판', 흐린선), (900, '3판', BLUE)):
        f.add(종이(x, 4, 236, 268, 34, edge=색, sw=4), 글줄(x + 28, 74, 180, 3, 20, h=7), rect(x + 2, 138, 232, 80, 0, fill=PALE if x < 600 else SKY, stroke='none', sw=0), 글줄(x + 28, 234, 180, 2, 18, h=7))
        f.lab(판이, '', x + 28, 18, 120, t=23, al='l', tc=BLUE if x > 600 else MUTED).lab('8.6절', '완료 확인 기준', x + 118, 177, 220, t=23, d=17, tc=NAVY, dc=NAVY, mid=True)
    f.add(circle(848, 177, 34, fill=WHITE, stroke=NAVY, sw=4), 아이콘('equal-not', 848, 177, 42, NAVY, 2.6))
    for k in range(7):
        x = 584 + k * 92
        f.add(circle(x, 368, 36 if k == 3 else 30, fill=BLUE if k == 3 else '#DDE3EA', stroke=SKY if k == 3 else 'none', sw=8 if k == 3 else 0))
    f.lab('이것만 다시 뽑는다', '', 860, 430, 400, t=30, tc=BLUE)
    return f


def 묻는차례():
    """물음 여섯이 고리 하나에 놓여 있다. 위 줄은 오른쪽으로, 아래 줄은 왼쪽으로 돌아 처음 자리로 온다. 고리 한가운데에 처음 물음이 크게 있다."""
    f = Fig('새_묻는차례.svg')
    f.add(rect(150, 62, 900, 388, 194, fill='none', stroke=SKY, sw=14))
    f.add(head(620, 62, 0, SKY, 34), head(580, 450, math.pi, SKY, 34))
    자리 = ((370, 62), (830, 62), (1050, 256), (830, 450), (370, 450), (150, 256))
    말 = ('무엇에 // 답하게 할까?', '무엇을 // 노드로 둘까?', '무엇으로 // 구별할까?', '누가 봐도 // 같은 답인가?', '넣어도 되는 // 기록인가?', '처음 질문을 // 다시 해 본다')
    for k, ((x, y), m) in enumerate(zip(자리, 말)):
        f.add(circle(x, y, 40, fill=NAVY if k else BLUE, stroke=WHITE, sw=8), 아이콘(f'number-{k + 1}', x, y, 50, WHITE, 2.4))
    for (x, y), m, dy in ((자리[0], 말[0], 108), (자리[1], 말[1], 108), (자리[3], 말[3], 332), (자리[4], 말[4], 332)):
        f.lab(m, '', x, dy, 240, t=20)
    f.lab(말[2], '', 996, 256, 170, t=20, al='r', mid=True).lab(말[5], '', 204, 256, 190, t=20, al='l', mid=True)
    f.lab('“이 장비를 // 써도 되나?”', '', 600, 256, 330, t=32, tc=BLUE, mid=True)
    return f


FIGS = {k: v for k, v in globals().items() if callable(v) and getattr(v, '__module__', '') == __name__ and k[0] != '_'}
