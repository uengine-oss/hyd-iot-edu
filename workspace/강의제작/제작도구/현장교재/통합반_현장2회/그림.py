"""온라인 2회차를 담은 통합반 현장 교재의 그림. 한 장에 원리 하나 — 큰 그림 하나와 그 아래 이름 · 한두 문장(틀은 여유.py). 값과 이름은 2회차 확정 교재와 2-8 랩의 것이다."""
from 여유 import *   # noqa: F401,F403
from 여유 import Fig, 표 as 표그림, 용어장


def 클래스인스턴스(장):
    """왼쪽 네모: 설비라는 클래스. 오른쪽 동그라미 셋: 거기에 속하는 실제 한 대씩."""
    f = Fig('u2_클래스인스턴스.svg')
    f.add(면(0, 0, 1200, 350, LIGHT, 20), rect(170, 110, 280, 130, 18, fill=WHITE, stroke=BLUE, sw=4))
    f.lab('설비', '', 310, 175, 260, t=28, mid=True)
    for y, n in ((70, 1), (175, 2), (280, 3)):
        f.add(화살([(796, y), (464, 175 + (y - 175) * .36)], BLUE))
        것(f, 'equip', 850, y, 42)
        f.lab(f'{n}호기', f'HYD-0{n}', 906, y, 160, t=17, d=15, al='l', dc=INK2, mid=True)
    f.lab('', '**속한다**', 630, 122, 120, d=15.5, dc=BLUE)
    말들(f, (310, 890), 장, w=500)
    return f.내림(14)


def 속성관계(장):
    """왼쪽: 1호기에 붙은 값. 오른쪽: 1호기에서 쿨러 팬으로 가는 화살표."""
    f = Fig('u2_속성관계.svg')
    두면(f)
    것(f, 'equip', 150, 160, 62, '1호기', t=16)
    for y, a, b in ((112, '설치일', '2019-04-22'), (208, '설비 코드', 'HYD-01')):
        f.add(line(214, 160 + (y - 160) * .4, 290, y, stroke=SKY, sw=3.4), rect(290, y - 30, 270, 60, 12, fill=WHITE, stroke=SKY, sw=2.8))
        f.lab('', f'{a}  **{b}**', 425, y, 270, d=16, dc=NAVY, mid=True)
    것(f, 'equip', 742, 160, 62, '1호기', t=16)
    것(f, 'fan', 1070, 160, 62, '쿨러 팬', t=16)
    f.add(화살([(816, 160), (996, 160)], BLUE, sw=5, size=17))
    f.lab('가진다', '', 906, 112, 140, t=18, tc=BLUE)
    말들(f, 둘, 장)
    return f.내림(14)


def 식별자(장):
    """위: 이름이 같은 구동 모터 넷에 저마다 다른 설비 코드. 아래: 설비 코드와 이름을 이으면 하나만 남는다."""
    f = Fig('u2_식별자.svg')
    f.add(면(0, 0, 1200, 236, LIGHT, 20))
    for i, x in enumerate((174, 458, 742, 1026)):
        골 = i == 2
        f.add(알약(x - 62, 20, 124, 36, BLUE if 골 else WHITE, BLUE, 2.6))
        f.lab(f'HYD-0{i + 1}', '', x, 38, 140, t=16, tc=WHITE if 골 else BLUE, mid=True)
        f.add(circle(x, 124, 54, fill=WHITE, stroke=BLUE if 골 else GREY, sw=5 if 골 else 2.6), 물건('motor', x, 124, .95))
        f.lab('', '구동 모터', x, 188, 150, d=16)
    칸글(f, 'HYD-03', 330, 298, 210, 60, PALE, BLUE, BLUE, 19)
    칸글(f, '구동 모터', 610, 298, 210, 60, PALE, BLUE, None, 19)
    f.add(아이콘('plus', 470, 298, 30, NAVY, 3), 화살([(732, 298), (806, 298)], BLUE, sw=5, size=16), 물건('motor', 880, 298, .82))
    f.lab('하나만 남는다', '', 938, 298, 220, t=18, al='l', tc=BLUE, mid=True)
    말들(f, 둘, 장, 372)
    return f.내림(10)


def 노드하나(장):
    """왼쪽: 언제 세척했는지 물으면 한 대마다 노드 하나. 오른쪽: 무엇을 주문할지 물으면 같은 품번은 노드 하나."""
    f = Fig('u2_노드하나.svg')
    두면(f)
    for x0, q in ((0, '언제 세척했나?'), (612, '무엇을 주문하나?')):
        f.add(말풍선(x0 + 154, 24, 280, 60, (x0 + 280, x0 + 294, 102), sw=3, r=15))
        f.lab(q, '', x0 + 294, 54, 270, t=18, mid=True)
    for i, x in enumerate((120, 294, 468)):
        것(f, 'cooler', x, 200, 54, f'{i + 1}호기 오일 쿨러')
    f.add([물건('bearing', x, y, .62) for x, y in ((700, 160), (700, 250), (780, 205))], 화살([(840, 205), (930, 205)], BLUE, sw=5, size=16))
    것(f, 'bearing', 1020, 200, 58, '품번 P-FAN-BRG')
    말들(f, 둘, 장)
    return f.내림(14)


def 카디널리티(장):
    """세 면: 설비와 설치 위치는 하나씩, 설비와 구성 요소는 한쪽만 여럿, 팬과 부품은 양쪽 다 여럿."""
    f = Fig('u2_카디널리티.svg')
    세면(f, 356, (False, True, False))
    for cx, 수 in zip(셋, ('1 : 1', '1 : N', 'N : M')):
        f.lab(수, '', cx, 18, 200, t=26, tc=BLUE)
    y, C = 212, 셋
    f.add(화살([(C[0] - 44, y), (C[0] + 44, y)], NAVY))
    것(f, 'equip', C[0] - 96, y, 46, '설비')
    것(f, 'loc', C[0] + 96, y, 46, '설치 위치')
    for yy, k, t in ((126, 'cooler', '오일 쿨러'), (212, 'fan', '쿨러 팬'), (298, 'motor', '구동 모터')):
        f.add(화살([(C[1] - 78, y + (yy - y) * .22), (C[1] - 4, yy)], NAVY), 받침(k, C[1] + 34, yy, 34, WHITE, BLUE, .6))
        f.lab('', t, C[1] + 74, yy, 100, d=14.5, al='l', mid=True)
    것(f, 'equip', C[1] - 128, y, 46, '설비')
    L, R, Y = C[2] - 92, C[2] + 92, (150, 262)
    f.add([화살([(L + 42, a + (b - a) * .06), (R - 44, b - (b - a) * .14)], NAVY, sw=3.4, size=12) for a in Y for b in Y])
    f.add([받침('fan', L, v, 38, WHITE, BLUE, .68) for v in Y], 받침('bearing', R, Y[0], 38, WHITE, BLUE, .64), 받침('seal', R, Y[1], 38, WHITE, BLUE, .64))
    f.lab('', '쿨러 팬', L, 312, 120, d=15).lab('', '부품(품번별)', R, 312, 160, d=15)
    말들(f, 셋, 장, 380, 380)
    return f.내림(14)


def 어긋난관계(장):
    """왼쪽: 모터 하나에 설비 넷 — 많아야 한 대를 넘었다. 오른쪽: 이어진 설비가 없는 모터 — 적어도 한 대가 비었다."""
    f = Fig('u2_어긋난관계.svg')
    두면(f, 파=(False, False))
    f.lab('많아야 한 대', '', 294, 20, 300, t=22, tc=BLUE).lab('적어도 한 대', '', 906, 20, 300, t=22, tc=BLUE)
    m = (294, 204)
    for x, y in ((92, 138), (92, 270), (496, 138), (496, 270)):
        s = 1 if x < m[0] else -1
        f.add(line(x + 50 * s, y + (m[1] - y) * .2, m[0] - 58 * s, m[1] + (y - m[1]) * .26, stroke=MUTED, sw=3.4), 물건('equip', x, y, .84))
    것(f, 'motor', *m, 54, '구동 모터 하나')
    f.add(틀림(m[0] + 44, m[1] - 44, 18), line(852, 204, 974, 204, stroke=MUTED, sw=3.4, stroke_dasharray='10 9'))
    것(f, None, 786, 204, 54, '이어진 설비가 없다', 점=True)
    것(f, 'motor', 1040, 204, 54, '구동 모터 하나')
    말들(f, 둘, 장)
    return f.내림(14)


def 계층(장):
    """위: 구성 요소 클래스와 공통 속성. 아래 셋: 물려받은 공통 속성(점선)과 자기 속성(파랑)."""
    f = Fig('u2_계층.svg')
    f.add(면(330, 0, 540, 112, PALE, 20))
    f.lab('구성 요소', '', 350, 56, 200, t=22, al='l', mid=True)
    칸글(f, '식별자 · 이름', 720, 56, 230, 52, WHITE, BLUE, BLUE, 17)
    for cx, t, v in zip(셋, ('펌프', '쿨러', '팬'), ('토출 유량', '냉각 용량', '회전수')):
        f.add(면(cx - 180, 186, 360, 156, LIGHT, 20), 화살([(cx, 180), (600 + (cx - 600) * .5, 120)], BLUE))
        f.lab(t, '', cx, 196, 200, t=20)
        칸글(f, '식별자 · 이름', cx - 86, 292, 164, 50, WHITE, MUTED, MUTED, 15, 점선=True)
        칸글(f, v, cx + 88, 292, 156, 50, BLUE, None, WHITE, 16)
    f.lab('', '**한 종류다**', 690, 136, 150, d=15.5, al='l', dc=BLUE)
    말들(f, 둘, 장, 366)
    return f.내림(12)


def 스키마(장):
    """왼쪽: 저마다 적은 품번 셋은 서로 다르게 읽힌다. 오른쪽: 스키마 하나를 보고 적으면 셋이 같다."""
    f = Fig('u2_스키마.svg')
    두면(f)
    f.lab('저마다 적으면', '', 294, 22, 300, t=19).lab('기준을 보고 적으면', '', 906, 22, 300, t=19, tc=BLUE)
    칸글(f, '품번은 대문자로, 사이에 ‘-’', 906, 104, 330, 54, BLUE, None, WHITE, 16)
    for x0, 값, 색 in ((0, ('P-FAN-BRG', 'p-fan-brg', 'PFANBRG'), MUTED), (612, ('P-FAN-BRG',) * 3, BLUE)):
        파 = x0 > 0
        for i, v in enumerate(값):
            x = x0 + 108 + i * 186
            if 파:
                f.add(화살([(906 + (x - 906) * .55, 138), (x, 182)], BLUE, sw=3.4, size=12))
            y = 238 if 파 else 200
            f.add(종이(x - 78, y - 48, 156, 96, 18, edge=색, sw=3))
            f.lab(v, '', x, y + 4, 166, t=15, tc=NAVY, mid=True)
            if i:
                f.add(뜻원(x - 93, y, 15, 'equal' if 파 else 'equal-not', 색))
    말들(f, 둘, 장)
    return f.내림(14)


def 네가지(장):
    """네 칸: 스키마에 정하는 것 넷과 저마다의 예."""
    f = Fig('u2_네가지.svg')
    for i, ((t, d, 예), k) in enumerate(zip(장['넷'], ('category', 'tag', 'id', 'arrows-right-left'))):
        x = i * 306
        c = x + 141
        f.add(면(x, 0, 282, 430, LIGHT, 20), 뜻원(c, 74, 42, k, BLUE, 채움=True))
        f.lab(t, '', c, 134, 240, t=21).lab('', 줄(d, 250, 16), c, 178, 262, d=16, dc=INK2)
        f.add(rect(x + 18, 280, 246, 128, 14, fill=WHITE, stroke='none', sw=0))
        f.lab('', 줄(예, 236, 15), c, 344, 246, d=15, dc=NAVY, mid=True)
    return f.내림(30)


def 검증(장):
    """왼쪽 기록이 가운데 검증을 거친다. 맞는 기록은 오른쪽 그래프 DB로, 걸린 기록은 어긴 제약과 함께 돌아간다."""
    f = Fig('u2_검증.svg')
    f.add(면(0, 0, 1200, 368, LIGHT, 20), 종이(84, 78, 190, 130, 24, edge=NAVY, sw=3.2), 글줄(108, 122, 140, 4, 20))
    f.add(circle(600, 144, 78, fill=WHITE, stroke=BLUE, sw=5), 아이콘('checklist', 600, 144, 84, BLUE, 1.7), 통(1030, 144, 132, 126))
    f.lab('넣을 기록', '', 179, 28, 220, t=19).lab('검증', '', 600, 24, 220, t=19, tc=BLUE).lab('그래프 DB', '', 1030, 28, 220, t=19)
    f.add(화살([(292, 144), (506, 144)], NAVY, sw=5, size=16), 화살([(694, 144), (944, 144)], BLUE, sw=5, size=16))
    f.lab('', '**P-FAN-BRG**', 819, 106, 200, d=16, dc=BLUE)
    f.add(흐름선(꺾은길((600, 236), (600, 306), (179, 306), (179, 226), r=20), sw=5, color=MUTED, 옅음=GREY, size=16))
    f.lab('', '**p-fan-brg**  대문자로 적는다는 제약을 어겼다', 390, 318, 470, d=15.5, dc=INK2)
    말들(f, 둘, 장, 390)
    return f.내림(8)


def 역량질문(장):
    """질문 → 스키마 → 데이터 → 다시 같은 질문으로 도는 고리."""
    f = Fig('u2_역량질문.svg')
    f.add(면(0, 0, 1200, 350, LIGHT, 20))
    for x, k, 강 in zip(셋, ('question', 'sheet', 'graph'), (True, False, False)):
        f.add(circle(x, 128, 84, fill=WHITE, stroke=BLUE if 강 else GREY, sw=5 if 강 else 3), 물건(k, x, 128, 1.5))
    f.add(화살([(296, 128), (494, 128)], NAVY, sw=5, size=16), 화살([(706, 128), (904, 128)], NAVY, sw=5, size=16))
    f.add(흐름선(꺾은길((1010, 226), (1010, 288), (190, 288), (190, 228), r=22), sw=6, size=18))
    f.lab('같은 질문을 다시 한다', '', 600, 298, 340, t=17, tc=BLUE)
    말들(f, 셋, 장, 372, 380)
    return f.내림(14)


def 질문낱말(장):
    """질문 한 줄을 낱말로 나누면 클래스와 관계가 나온다. 점선은 말에 숨은 관계."""
    f = Fig('u2_질문낱말.svg')
    f.add(면(0, 0, 1200, 108, PALE, 20))
    X, W_ = (190, 470, 770, 1040), (230, 230, 280, 170)
    for x, w, t in zip(X, W_, ('팬 베어링은', '어느 설비의', '어느 구성 요소가', '쓰나?')):
        칸글(f, t, x, 54, w, 64, WHITE, None, None, 20)
    for x, t, d, c in zip(X, ('부품', '설비', '구성 요소', '쓴다'), ('클래스', '클래스', '클래스', '관계'), (BLUE, BLUE, BLUE, NAVY)):
        f.add(화살([(x, 118), (x, 172)], c, sw=5, size=16), rect(x - 90, 184, 180, 62, 12 if c == BLUE else 31, fill=c, stroke='none', sw=0))
        f.lab(t, '', x, 215, 190, t=20, tc=WHITE, mid=True).lab('', d, x, 252, 150, d=15.5, dc=MUTED)
    f.lab('', '이름은 부품의 **속성**', X[0], 282, 230, d=15.5, dc=INK2)
    f.add(흐름선(꺾은길((470, 290), (470, 322), (770, 322), (770, 290), r=14), sw=4, size=15))
    칸글(f, '가진다', 620, 322, 150, 52, WHITE, BLUE, BLUE, 19, r=26, 점선=True)
    말들(f, (300, 900), 장, 384)
    return f.내림(12)


def 그래프DB(장):
    """그래프 하나: 노드 셋, 관계 둘, 노드에 붙은 키와 값."""
    f = Fig('u2_그래프DB.svg')
    f.add(면(0, 0, 1200, 350, PALE, 20))
    for x, k, t, a in zip(셋, ('equip', 'fan', 'bearing'), ('1호기', '쿨러 팬', '팬 베어링'), ('설비 코드: HYD-01', '이름: 쿨러 팬', '품번: P-FAN-BRG')):
        것(f, k, x, 122, 66)
        f.lab(t, '', x, 200, 200, t=18)
        칸글(f, a, x, 280, 250, 50, WHITE, SKY, None, 15.5, 굵게=False)
        f.add(line(x, 238, x, 254, stroke=SKY, sw=3.4))
    for a, b, t in ((190, 600, '가진다'), (600, 1010, '쓴다')):
        f.add(화살([(a + 82, 122), (b - 82, 122)], BLUE, sw=5, size=17))
        f.lab(t, '', (a + b) / 2, 74, 140, t=17, tc=BLUE)
    y = 392
    f.add(circle(142, y, 11, fill=WHITE, stroke=BLUE, sw=3.4), 화살([(528, y), (562, y)], BLUE, sw=4, size=12), rect(942, y - 9, 34, 18, 5, fill=WHITE, stroke=SKY, sw=3))
    말들(f, 셋, 장, 374, 380)
    return f.내림(14)


def 관계형비교(장):
    """왼쪽: 두 테이블에서 설비 코드가 같은 행을 찾아 잇는다. 오른쪽: 저장해 둔 관계를 따라간다."""
    f = Fig('u2_관계형비교.svg')
    두면(f)
    f.lab('관계형 DB', '', 294, 18, 260, t=19).lab('그래프 DB', '', 906, 18, 260, t=19, tc=BLUE)
    f.lab('', '설비 테이블', 128, 84, 200, d=15).lab('', '구성 요소 테이블', 432, 84, 220, d=15)
    표그림(f, 24, 118, (112, 96), (('설비 코드', '이름'), ('HYD-01', '1호기'), ('HYD-02', '2호기')), 48, 15, {(1, 0)})
    표그림(f, 312, 118, (124, 116), (('설비 코드', '이름'), ('HYD-01', '쿨러 팬'), ('HYD-02', '쿨러 팬')), 48, 15, {(1, 0)})
    f.add(line(234, 190, 310, 190, stroke=BLUE, sw=4), circle(272, 190, 20, fill=WHITE, stroke=BLUE, sw=3.4), 아이콘('equal', 272, 190, 26, BLUE, 3))
    것(f, 'equip', 752, 178, 60, '1호기', t=16)
    것(f, 'fan', 1060, 178, 60, '쿨러 팬', t=16)
    f.add(화살([(824, 178), (988, 178)], BLUE, sw=5, size=17))
    f.lab('가진다', '', 906, 130, 140, t=17, tc=BLUE)
    말들(f, 둘, 장)
    return f.내림(14)


def 패턴(장):
    """위 그림의 조각마다 바로 아래에 그 조각을 글자로 적은 것."""
    f = Fig('u2_패턴.svg')
    X = (230, 600, 970)
    f.add(면(0, 0, 1200, 206, LIGHT, 20), 면(0, 222, 1200, 134, PALE, 20))
    것(f, 'equip', X[0], 86, 58, '설비', t=16)
    것(f, 'fan', X[2], 86, 58, '구성 요소', t=16)
    f.add(화살([(306, 86), (894, 86)], NAVY, sw=5, size=17))
    f.lab('가진다', '', 600, 38, 160, t=18)
    for x, t, w in zip(X, ('(a:Asset)', '-[:HAS_COMPONENT]->', '(c:Component)'), (200, 380, 280)):
        f.lab(t, '', x, 290, w, t=21, tc=BLUE, mid=True)
    말들(f, X, 장, 380, 350)
    return f.내림(10)


def 세절(장):
    """쿼리 세 줄. 줄마다 오른쪽에 그 줄이 정하는 것. 맨 아래는 돌아온 결과."""
    f = Fig('u2_세절.svg')
    for i, (q, t, d) in enumerate(장['줄들']):
        y = i * 98
        f.add(면(0, y, 700, 86, LIGHT, 16))
        f.lab(q, '', 20, y + 43, 676, t=16.5, al='l', mid=True)
        f.add(line(712, y + 43, 744, y + 43, stroke=SKY, sw=4))
        f.lab(t, d, 756, y + 43, 440, t=20, d=15.5, al='l', tc=BLUE, dc=INK2, mid=True)
    f.add(화살([(350, 292), (350, 324)], BLUE, sw=5, size=16))
    f.lab('돌아온 결과', '세 행이 나왔다', 20, 402, 190, t=17, d=15, al='l', dc=INK2, mid=True)
    표그림(f, 240, 332, (220,), (('a.code',), ('HYD-01',), ('HYD-02',), ('HYD-03',)), 36, 16)
    f.add(rect(240, 332, 220, 144, 8, stroke=BLUE, sw=2.6))
    return f.내림(14)


def 화살표쪽(장):
    """왼쪽: 화살표를 스키마대로 적으면 답이 나온다. 오른쪽: 거꾸로 적으면 오류 없이 0행."""
    f = Fig('u2_화살표쪽.svg')
    두면(f, 파=(True, False))
    for x0, q, 뒤 in ((0, '(a:Asset)-[:HAS_COMPONENT]->(c:Component)', False), (612, '(a:Asset)<-[:HAS_COMPONENT]-(c:Component)', True)):
        것(f, 'equip', x0 + 130, 96, 52)
        것(f, 'fan', x0 + 458, 96, 52)
        점 = [(x0 + 194, 96), (x0 + 394, 96)]
        f.add(화살(점[::-1] if 뒤 else 점, MUTED if 뒤 else BLUE, sw=5, size=17), rect(x0 + 24, 176, 540, 56, 12, fill=WHITE, stroke='none', sw=0))
        f.lab(q, '', x0 + 294, 205, 540, t=15, mid=True)
        f.add((틀림 if 뒤 else 맞음)(x0 + (244 if 뒤 else 222), 288, 19))
        f.lab('0행' if 뒤 else '나온다', '', x0 + (272 if 뒤 else 250), 288, 200, t=21, al='l', tc=NAVY if 뒤 else BLUE, mid=True)
    말들(f, 둘, 장)
    return f.내림(14)


def 만들기둘(장):
    """왼쪽: CREATE를 두 번 실행하면 같은 부품이 노드 둘. 오른쪽: MERGE를 두 번 실행해도 노드 하나."""
    f = Fig('u2_만들기둘.svg')
    두면(f, 356)
    for x0, 말, 진 in ((0, 'CREATE', False), (612, 'MERGE', True)):
        c = x0 + 294
        f.add(rect(x0 + 60, 28, 468, 56, 12, fill=WHITE, stroke='none', sw=0))
        f.lab(f"{말} (p:Part {{partNo: 'P-FAN-BRG'}})", '', c, 57, 470, t=16, mid=True)
        f.lab('', '두 번 실행하면', c, 100, 200, d=15, dc=MUTED)
        f.add(화살([(c, 134), (c, 168)], BLUE if 진 else MUTED))
    y = 236
    f.add(받침('bearing', 204, y, 52, WHITE, MUTED, .92), 받침('bearing', 384, y, 52, WHITE, MUTED, .92), 받침('bearing', 906, y, 52, WHITE, BLUE, .92))
    f.lab('노드 둘', '', 294, 306, 200, t=17).lab('노드 하나', '', 906, 306, 200, t=17, tc=BLUE)
    말들(f, 둘, 장, 380)
    return f.내림(14)


def 유일제약(장):
    """왼쪽에서 같은 품번의 부품을 또 만들려 한다. 자물쇠가 막아 그래프 DB에는 하나만 남는다."""
    f = Fig('u2_유일제약.svg')
    f.add(면(0, 0, 1200, 350, LIGHT, 20), 면(700, 24, 476, 302, PALE, 18))
    것(f, 'bearing', 190, 150, 64, '품번 P-FAN-BRG', 점=False, 테=MUTED, t=16)
    f.lab('또 만들려고 하면', '', 190, 30, 260, t=18).lab('그래프 DB', '', 938, 40, 240, t=18, tc=BLUE)
    f.add(화살([(276, 150), (470, 150)], MUTED, sw=5, size=17), circle(560, 150, 70, fill=WHITE, stroke=BLUE, sw=5), 물건('lock', 560, 150, 1.0))
    f.lab('막는다', '', 560, 230, 160, t=18, tc=BLUE)
    것(f, 'bearing', 938, 160, 64, '품번 P-FAN-BRG', t=16)
    f.lab('', '이미 있는 노드', 938, 268, 200, d=15, dc=MUTED)
    말들(f, 둘, 장)
    return f.내림(14)


def 용어(장):
    """배운 차례대로 두 단."""
    return 용어장(Fig('u2_용어.svg'), 장['머리들'], 장['단들'])


def 퀴즈(장):
    """세 문항을 나란히 — 물음 하나에 보기 셋."""
    return 퀴즈장(Fig('u2_퀴즈.svg'), 장)


def 정답(장):
    """같은 세 문항에서 맞는 보기만 켜고 그 아래에 이유."""
    return 정답장(Fig('u2_정답.svg'), '통합반_현장2회', 장)
