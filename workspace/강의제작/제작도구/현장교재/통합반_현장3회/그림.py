"""온라인 3회차를 담은 통합반 현장 교재의 그림. 한 장에 원리 하나 — 큰 그림 하나와 그 아래 이름 · 한두 문장(틀은 여유.py). 값과 이름은 3회차 확정 교재와 3-7 랩의 것이다."""
from 여유 import *   # noqa: F401,F403
from 여유 import Fig, C3, 용어장

답색 = {'허용': BLUE, '제외': NAVY, '감점': MUTED}


def 규칙줄(f, x, y, w, 글, 답, 점선=False, h=54, t=16):
    f.add(rect(x, y, w, h, 11, fill=WHITE, stroke=MUTED if 점선 else NAVY, sw=2.8, **({'stroke_dasharray': '9 8'} if 점선 else {})), 알약(x + w - 86, y + 9, 76, h - 18, 답색[답], r=10))
    f.lab('', 글, x + 10, y + h / 2, w - 90, d=t, al='l', dc=NAVY, mid=True).lab(답, '', x + w - 48, y + h / 2, 90, t=t, tc=WHITE, mid=True)


def 세물음(장):
    """조치 후보가 세 물음을 차례로 지난다. 물음마다 답을 찾는 도구."""
    f = Fig('u3_세물음.svg')
    세면(f, 356, (False, False, False))
    for cx, k, 도구 in zip(셋, ('sop', 'sieve', 'scale'), ('SOP', '결정표', '예상 득실')):
        f.add(circle(cx, 128, 92, fill=WHITE, stroke='none', sw=0), 물건(k, cx, 128, 1.45), 알약(cx - 84, 268, 168, 48, BLUE, r=24))
        f.lab(도구, '', cx, 292, 180, t=18, tc=WHITE, mid=True)
    f.add([화살([(a + 150, 128), (a + 262, 128)], NAVY, sw=5, size=17) for a in 셋[:2]])
    말들(f, 셋, 장, 380, 380)
    return f.내림(12)


def SOP(장):
    """SOP 한 편이 답하는 네 물음."""
    f = Fig('u3_SOP.svg')
    f.add(종이(40, 6, 300, 424, 34, sw=3.6), line(70, 82, 310, 82, stroke=SKY, sw=6))
    f.lab('SOP', '', 60, 24, 180, t=24, al='l')
    f.add([글줄(76, 116 + i * 80, 220, 3, 17) for i in range(4)])
    for i, (때, 물, k) in enumerate(zip(('맨 앞', '시작 전', '하는 동안', '끝낼 때'), 장['넷'], ('users', 'lock', 'list-numbers', 'flag-check'))):
        y = 6 + i * 108
        f.add(화살([(352, y + 50), (404, y + 50)], NAVY), 면(416, y, 784, 100, PALE if i % 2 == 0 else LIGHT, 18), 뜻원(478, y + 50, 32, k, BLUE, 채움=True))
        f.lab(때, '', 530, y + 50, 160, t=19, al='l', tc=BLUE, mid=True).lab(물, '', 700, y + 50, 490, t=19, al='l', mid=True)
    return f.내림(34)


def 시작전(장):
    """세 칸을 모두 갖춰야 시작한다."""
    f = Fig('u3_시작전.svg')
    세면(f, 350, (False, True, False))
    for cx, k, 보 in zip(셋, ('calendar', 'lock', 'tools'), ('설비를 세워도 되는 때', '세우고 잠근 뒤', '공구 · 부품 · 보호구')):
        f.add(circle(cx, 132, 88, fill=WHITE, stroke='none', sw=0), 물건(k, cx, 132, 1.4))
        칸글(f, 보, cx, 292, 300, 54, WHITE, BLUE, None, 17)
    for x in (395, 805):
        f.add(circle(x, 132, 22, fill=NAVY, stroke=WHITE, sw=4), 아이콘('plus', x, 132, 28, WHITE, 3.2))
    말들(f, 셋, 장, 374, 380)
    return f.내림(14)


def 동안과끝(장):
    """왼쪽에서 오른쪽으로: 차례대로 하고, 하면 안 되는 일을 지키고, 다시 잰 값으로 끝낸다."""
    f = Fig('u3_동안과끝.svg')
    f.add(면(0, 0, 770, 350, LIGHT, 20), 면(794, 0, 406, 350, PALE, 20))
    f.lab('하는 동안', '', 24, 16, 200, t=18, al='l').lab('끝낼 때', '', 818, 16, 200, t=18, al='l', tc=BLUE)
    for i, t in enumerate(('설비를 세우고 잠근다', '압축공기로 핀을 씻는다', '다시 켜고 냉각 효율을 잰다')):
        y = 104 + i * 84
        f.add(rect(30, y - 33, 396, 66, 13, fill=WHITE, stroke='none', sw=0), circle(66, y, 20, fill=BLUE, stroke='none', sw=0))
        f.lab(str(i + 1), '', 66, y, 60, t=17, tc=WHITE, mid=True).lab('', t, 92, y, 330, d=17, al='l', dc=NAVY, mid=True)
    f.add(circle(604, 150, 62, fill=WHITE, stroke=NAVY, sw=4), 아이콘('ban', 604, 150, 84, NAVY, 1.6))
    f.lab('고압수를 쓰지 않는다', '', 604, 236, 300, t=17)
    f.add(물건('sensor', 997, 146, 1.9))
    f.lab('냉각 효율 80 % 이상', '', 997, 236, 340, t=18, tc=BLUE)
    말들(f, (228, 604, 997), 장, 374, 340)
    return f.내림(14)


def 셋조치(장):
    """시간의 축 위에서: 고장 전에는 예방, 고장 뒤에는 완화와 근본."""
    f = Fig('u3_셋조치.svg')
    f.add(면(0, 0, 470, 350, LIGHT, 20), 면(614, 0, 586, 350, PALE, 20))
    f.add(line(30, 74, 1150, 74, stroke=GREY, sw=7), 화살([(1130, 74), (1176, 74)], MUTED, sw=6, size=20))
    f.lab('고장 나기 전', '', 235, 18, 240, t=18).lab('고장 난 뒤', '', 907, 18, 240, t=18, tc=BLUE)
    f.add(circle(542, 74, 46, fill=WHITE, stroke=NAVY, sw=4.5), 물건('warn', 542, 70, .8))
    f.lab('고장', '', 542, 126, 130, t=18)
    for x, k, t in ((235, 'calendar', '예방 조치'), (760, 'fan', '완화 조치'), (1054, 'cooler', '근본 조치')):
        f.add(받침(k, x, 200, 66, WHITE, BLUE, 1.12))
        f.lab(t, '', x, 280, 220, t=21, tc=BLUE)
    말들(f, (235, 760, 1054), 장, 374, 270)
    return f.내림(14)


def 두종류(장):
    """왼쪽: 시스템이 명령을 보내 설비를 움직인다. 오른쪽: 사람이 설비 옆에서 손으로 한다."""
    f = Fig('u3_두종류.svg')
    두면(f, 파=(True, False))
    for x0, a, b, 말, 이름 in ((0, 'server', 'fan', '명령', ('시스템', '쿨러 팬')), (612, 'worker', 'cooler', '작업', ('작업자', '오일 쿨러'))):
        for x, k, t in ((x0 + 132, a, 이름[0]), (x0 + 456, b, 이름[1])):
            f.add(받침(k, x, 152, 74, WHITE, BLUE if x0 == 0 else NAVY, 1.2))
            f.lab(t, '', x, 238, 180, t=18)
        f.add(화살([(x0 + 222, 152), (x0 + 366, 152)], BLUE if x0 == 0 else NAVY, sw=6, size=20))
        f.lab(말, '', x0 + 294, 100, 120, t=18, tc=BLUE if x0 == 0 else None)
    f.lab('', '예: 팬 최대 운전', 294, 292, 300, d=16, dc=INK2).lab('', '예: 쿨러 핀 세척', 906, 292, 300, d=16, dc=INK2)
    말들(f, 둘, 장)
    return f.내림(14)


def 운전모드(장):
    """세 모드마다 누가 조작하는지와, 설비가 시스템의 명령을 받는지."""
    f = Fig('u3_운전모드.svg')
    세면(f, 350, (True, False, False))
    for cx, (a, b), t, 됨 in zip(셋, ((None, 'server'), ('person', 'monitor'), ('person', 'panel')), ('원격 자동', '원격 수동', '현장 제어'), (1, 0, 0)):
        f.lab(t, '', cx, 18, 260, t=22, tc=BLUE if 됨 else None)
        f.add(rect(cx - 138, 74, 276, 130, 65, fill=WHITE, stroke='none', sw=0))
        f.add(물건(b, cx, 139, 1.0) if not a else [물건(a, cx - 56, 140, .98), 물건(b, cx + 56, 139, .94)])
        f.add(rect(cx - 150, 232, 300, 84, 14, fill=WHITE, stroke=BLUE if 됨 else GREY, sw=3), (맞음 if 됨 else 틀림)(cx - 108, 274, 18))
        f.lab('시스템 명령', '받는다' if 됨 else '받지 않는다', cx - 78, 274, 220, t=17, d=15.5, al='l', tc=None, dc=BLUE if 됨 else INK2, mid=True)
    말들(f, 셋, 장, 374, 380)
    return f.내림(14)


def 글조건(장):
    """같은 문장을 두 사람이 읽고 서로 다른 답을 낸다."""
    f = Fig('u3_글조건.svg')
    f.add(종이(330, 0, 540, 96, 22, edge=NAVY, sw=3.4))
    f.lab('팬을 오래 돌렸으면 피한다', '', 600, 50, 480, t=22, mid=True)
    for cx, 말 in ((250, '“이 정도면 해도 돼요”'), (950, '“그만해야 해요”')):
        f.add(면(cx - 250, 144, 500, 216, LIGHT, 20), 화살([(600 + (cx - 600) * .5, 104), (cx, 138)], NAVY, sw=4.4, size=15), 물건('person', cx - 160, 258, 1.45), 말풍선(cx - 84, 190, 306, 92, None, sw=3, r=18))
        f.lab(말, '', cx + 69, 236, 306, t=18, mid=True)
    f.add(뜻원(600, 252, 32, 'equal-not', NAVY))
    아래말(f, 600, *장['설명'][0], 384, 1000)
    return f.내림(8)


def 비교할값(장):
    """흐린 문장의 세 자리를 값으로 채운다. 맨 아래는 다시 쓴 문장."""
    f = Fig('u3_비교할값.svg')
    세면(f, 226, (False, False, False))
    for cx, 물, 전, 뒤 in zip(셋, ('어느 값을', '무엇과 비교해', '무슨 답을'), ('?', '오래', '피한다'), ('연속 운전 시간', '24시간 초과', '감점')):
        f.lab(물, '', cx, 16, 300, t=18)
        칸글(f, 전, cx, 88, 160, 46, WHITE, MUTED, MUTED, 17, 점선=True)
        f.add(화살([(cx, 116), (cx, 142)], BLUE))
        칸글(f, 뒤, cx, 180, 290, 58, BLUE, None, WHITE, 20)
    f.add(화살([(600, 240), (600, 276)], BLUE, sw=5, size=16), rect(180, 288, 840, 76, 16, fill=PALE, stroke=BLUE, sw=3))
    f.lab('연속 운전 시간이 24시간을 넘었으면 감점한다', '', 600, 326, 820, t=22, mid=True)
    말들(f, 둘, 장, 386)
    return f.내림(8)


def 결정표(장):
    """위: 규칙 세 줄짜리 결정표, 첫 줄만 진하다. 아래: 그 한 줄을 말로 읽은 것."""
    f = Fig('u3_결정표.svg')
    X, 폭들 = (0, 440, 820), (428, 368, 380)
    for x, w, t in zip(X, 폭들, ('운전 모드', '조치의 종류', '답')):
        f.add(rect(x, 0, w, 46, 10, fill=옅파 if t == '답' else GREY, stroke='none', sw=0))
        f.lab(t, '', x + w / 2, 23, w, t=16.5, mid=True)
    for i, 줄_ in enumerate(장['규칙']):
        y, 진 = 58 + i * 72, i == 0
        f.add([rect(x, y, w, 60, 10, fill=PALE if 진 else LIGHT, stroke=BLUE if 진 else 'none', sw=3 if 진 else 0) for x, w in zip(X, 폭들)])
        for x, w, t in zip(X, 폭들, 줄_):
            답 = t == 줄_[2]
            f.lab(t, '', x + w / 2, y + 30, w, t=18, tc=(BLUE if t == '허용' else NAVY) if 답 else None, mid=True) if 답 or 진 else f.lab('', t, x + w / 2, y + 30, w, d=17, dc=INK2, mid=True)
    f.lab('', 장['읽는법'], 1200, 276, 700, d=14.5, al='r', dc=MUTED)
    f.add(화살([(600, 312), (600, 344)], BLUE))
    말, y = 장['한줄'], 412
    for x, w, t, 색 in ((20, 366, 말[0], None), (490, 330, 말[1], None), (904, 276, 말[2], WHITE)):
        f.add(rect(x, y - 36, w, 72, 16, fill=BLUE if 색 else WHITE, stroke=BLUE, sw=3))
        f.lab(t, '', x + w / 2, y, w, t=18, tc=색, mid=True)
    f.lab('그리고', '', 438, y, 80, t=16, tc=BLUE, mid=True).lab('이면', '', 862, y, 80, t=16, tc=BLUE, mid=True)
    f.lab('', 장['끝말'], 600, 466, 900, d=15.5, dc=INK2)
    return f


def 세답(장):
    """왼쪽 면: 지금 해도 되나 — 제외는 빠지고 허용은 남는다. 오른쪽 면: 허용된 조치에 한 번 더 물어, 불리한 점이 있으면 감점을 붙인다."""
    f = Fig('u3_세답.svg')
    f.add(면(0, 0, 790, 350, LIGHT, 20), 면(850, 0, 350, 350, PALE, 20), 화살([(796, 160), (844, 160)], BLUE, sw=6, size=19))
    f.lab('지금 해도 되나?', '', 395, 16, 400, t=20).lab('불리한 점은 없나?', '', 1025, 16, 320, t=20, tc=BLUE)
    for cx, 답, k, 뒤 in zip((205, 590, 1025), ('제외', '허용', '감점'), ('x', 'check', 'minus'), ('후보에서 뺀다', '후보로 남긴다', '남기되 불리하게 본다')):
        f.add(뜻원(cx, 132, 50, k, 답색[답], 채움=True))
        f.lab(답, '', cx, 198, 240, t=26, tc=답색[답])
        칸글(f, 뒤, cx, 296, 290, 54, WHITE, GREY if 답 == '제외' else BLUE, MUTED if 답 == '제외' else None, 17, 점선=답 == '제외')
    말들(f, (205, 590, 1025), 장, 374, 370)
    return f.내림(14)


def 경계(장):
    """수직선 둘. 위는 24를 뺀 초과(빈 점), 아래는 24를 넣은 이상(채운 점)."""
    f = Fig('u3_경계.svg')
    for y0, 초과, 이름, 답, p in ((0, True, '24시간 초과', '딱 24시간은 감점이 아니다', True), (184, False, '24시간 이상', '딱 24시간도 감점이다', False)):
        y = y0 + 84
        f.add(면(0, y0, 1200, 168, PALE if p else LIGHT, 20), line(330, y, 800, y, stroke=GREY, sw=8), line(560, y, 800, y, stroke=BLUE, sw=11), circle(560, y, 18, fill=WHITE if 초과 else BLUE, stroke=BLUE, sw=6))
        f.lab(이름, '', 30, y, 280, t=23, al='l', mid=True).lab('24', '', 560, y + 24, 80, t=20).lab('감점', '', 680, y - 54, 120, t=18, tc=BLUE)
        f.lab(답, '', 836, y, 360, t=19, al='l', mid=True)
    말들(f, 둘, 장, 376)
    return f.내림(14)


def 세잘못(장):
    """세 칸: 맞는 규칙이 없다 · 같은 답이 둘 · 다른 답이 둘."""
    f = Fig('u3_세잘못.svg')
    세면(f, 350, (False, False, False))
    for cx, t in zip(셋, ('누락', '중복', '상충')):
        f.lab(t, '', cx, 20, 200, t=25, tc=BLUE)
    f.add(rect(셋[0] - 164, 128, 328, 132, 13, fill=WHITE, stroke=MUTED, sw=3, stroke_dasharray='10 9'), 아이콘('question-mark', 셋[0], 194, 62, MUTED, 2.3))
    for cx, 답 in ((셋[1], '제외'), (셋[2], '허용')):
        규칙줄(f, cx - 170, 124, 340, '현장 제어 · 원격 조치', '제외', h=60)
        규칙줄(f, cx - 170, 206, 340, '현장 제어 · 원격 조치', 답, h=60)
    f.lab('', '맞는 규칙이 없다', 셋[0], 288, 300, d=16.5, dc=INK2).lab('', '같은 답이 두 번 나온다', 셋[1], 288, 300, d=16.5, dc=INK2).lab('', '답이 둘로 갈린다', 셋[2], 288, 300, d=16.5, dc=INK2)
    말들(f, 셋, 장, 374, 380)
    return f.내림(14)


def HitPolicy(장):
    """왼쪽: 맞은 규칙 둘 가운데 앞선 답 하나만. 오른쪽: 맞은 규칙의 답을 모두."""
    f = Fig('u3_HitPolicy.svg')
    두면(f, 파=(True, True))
    f.lab('Priority', '', 294, 18, 260, t=25, tc=BLUE).lab('Collect', '', 906, 18, 260, t=25, tc=BLUE)
    규칙줄(f, 24, 96, 330, '원격 자동', '허용', h=66)
    규칙줄(f, 24, 188, 330, '예상 유온 65 ℃ 이상', '제외', h=66)
    규칙줄(f, 636, 96, 330, '연속 운전 24시간 초과', '감점', h=66, t=15)
    규칙줄(f, 636, 188, 330, '다른 불리한 점', '감점', h=66, t=15)
    f.add(화살([(368, 175), (420, 175)], NAVY, sw=5, size=17), 화살([(980, 175), (1032, 175)], NAVY, sw=5, size=17))
    칸글(f, '제외', 498, 175, 128, 74, NAVY, None, WHITE, 22, r=14)
    for y in (135, 215):
        칸글(f, '감점', 1108, y, 128, 62, MUTED, None, WHITE, 20, r=14)
    f.lab('', '우선순위가 / 높은 답 하나', 498, 226, 180, d=16, dc=INK2).lab('', '맞은 답 모두', 1108, 258, 180, d=16, dc=INK2)
    말들(f, 둘, 장)
    return f.내림(14)


def 이유(장):
    """답에서 거꾸로: 답 → 맞은 규칙 → 근거 문장."""
    f = Fig('u3_이유.svg')
    세면(f, 350, (True, False, False))
    for cx, t in zip(셋, ('답', '맞은 규칙', '근거 문장')):
        f.lab(t, '', cx, 24, 260, t=20, tc=BLUE if t == '답' else None)
    칸글(f, '감점', 190, 188, 190, 96, MUTED, None, WHITE, 28, r=18)
    f.add(rect(440, 98, 320, 180, 16, fill=WHITE, stroke=NAVY, sw=3), 종이(842, 98, 336, 180, 24, edge=NAVY, sw=3))
    f.lab('', '팬 최대 운전이고 / 연속 운전 시간이 / 24시간을 넘었으면 / → **감점**', 600, 188, 316, d=17, dc=NAVY, mid=True)
    f.lab('', '“이미 24시간을 넘겼다면 / 팬 최대 운전 조치는 / 팬 수명 손실로 … / 감점해서 비교한다.”', 1010, 194, 326, d=16.5, dc=NAVY, mid=True)
    f.add(화살([(306, 188), (430, 188)], BLUE, sw=5.5, size=18), 화살([(770, 188), (834, 188)], BLUE, sw=5.5, size=18))
    말들(f, 셋, 장, 374, 380)
    return f.내림(14)


def BSC(장):
    """가운데 조치 하나를 네 관점에서 본다."""
    f = Fig('u3_BSC.svg')
    for (x, y, k), (t, 물, 예) in zip(((0, 0, 'coins'), (740, 0, 'users-group'), (0, 236, 'building-factory-2'), (740, 236, 'plant-2')), 장['넷']):
        f.add(화살([(600 + (-76 if x == 0 else 76), 222 + (-40 if y == 0 else 40)), (472 if x == 0 else 728, y + 104)], SKY, sw=5, size=16))
        f.add(면(x, y, 460, 208, PALE, 20), circle(x + 70, y + 104, 46, fill=WHITE, stroke='none', sw=0), 아이콘(k, x + 70, y + 104, 58, BLUE, 1.6))
        f.lab(t, '', x + 134, y + 28, 310, t=22, al='l').lab('', 물, x + 134, y + 76, 310, d=16.5, al='l', dc=INK2).lab('', 예, x + 134, y + 134, 316, d=16, al='l', dc=BLUE)
    f.add(circle(600, 222, 92, fill='#D8EAFA', stroke='none', sw=0), circle(600, 222, 74, fill=WHITE, stroke=BLUE, sw=4.5))
    f.lab('조치 하나', '', 600, 222, 150, t=20, mid=True)
    return f.내림(26)


def KPI(장):
    """왼쪽: 말로 적은 목표. 오른쪽: 그 목표에 얼마나 가까운지 잰 값 — 막대에서 실제값과 목표값의 사이가 차이다."""
    f = Fig('u3_KPI.svg')
    f.add(면(0, 0, 440, 350, LIGHT, 20), 면(560, 0, 640, 350, PALE, 20), 화살([(456, 175), (544, 175)], BLUE, sw=6, size=20))
    f.lab('잰다', '', 500, 124, 100, t=18, tc=BLUE)
    f.add(뜻원(220, 108, 50, 'target-arrow', BLUE, 채움=True))
    f.lab('설비를 멈추지 않고 // 돌린다', '', 220, 186, 400, t=22)
    f.lab('설비 가동률', '', 590, 28, 300, t=22, al='l')
    x0, x1, y = 600, 1160, 178
    px = lambda v: x0 + (x1 - x0) * (v - 80) / 20      # noqa: E731
    f.add(rect(x0, y - 24, x1 - x0, 48, 24, fill=WHITE, stroke='none', sw=0), rect(x0, y - 24, px(92) - x0, 48, 24, fill=BLUE, stroke='none', sw=0), line(px(95), y - 46, px(95), y + 46, stroke=NAVY, sw=5))
    f.lab('', '80 %', x0 + 6, y + 40, 80, d=15, dc=MUTED).lab('', '100 %', x1 - 6, y + 40, 80, d=15, dc=MUTED)
    f.lab('실제값 92 %', '', px(92) - 84, y + 40, 220, t=18, tc=BLUE).lab('목표값 95 %', '', px(95) + 6, y - 86, 220, t=18)
    f.lab('', '차이 **-3 %p**', px(95) + 26, y + 84, 260, d=18, dc=NAVY)
    아래말(f, 220, *장['설명'][0], 374, 420)
    아래말(f, 880, *장['설명'][1], 374, 540)
    return f.내림(14)


def 득실(장):
    """왼쪽: 못 만든 개수에 한 개당 손실액을 곱해 원으로 바꾸고 감점을 더한다. 오른쪽: 원으로 바꿀 근거가 없는 남은 온도는 따로 본다."""
    f = Fig('u3_득실.svg')
    f.add(면(0, 0, 780, 350, PALE, 20), 면(804, 0, 396, 350, LIGHT, 20))
    f.lab('같은 단위로 더한다', '', 24, 18, 340, t=19, al='l', tc=BLUE).lab('따로 본다', '', 828, 18, 240, t=19, al='l')
    칸글(f, '못 만든 개수', 134, 130, 212, 76, WHITE, BLUE, None, 18)
    칸글(f, '한 개당 손실액', 398, 130, 220, 76, WHITE, BLUE, None, 18)
    칸글(f, '감점(원)', 648, 130, 168, 76, WHITE, MUTED, None, 18)
    f.add(아이콘('x', 264, 130, 30, NAVY, 3.2), 아이콘('plus', 536, 130, 30, NAVY, 3.2), 화살([(390, 190), (390, 230)], BLUE, sw=5.5, size=18))
    칸글(f, '잃는 돈(원)', 390, 280, 340, 76, BLUE, None, WHITE, 22, r=16)
    f.add(물건('sensor', 1002, 146, 1.7))
    f.lab('인터록까지 // 남은 온도(℃)', '', 1002, 226, 330, t=19)
    아래말(f, 390, *장['설명'][0], 374, 560)
    아래말(f, 1002, *장['설명'][1], 374, 380)
    return f.내림(14)


def 가정값(장):
    """가로는 사람이 정한 값, 세로는 잃는 돈. 두 조치의 선이 만나는 곳에서 순위가 바뀐다."""
    f = Fig('u3_가정값.svg')
    x0, x1, y0, y1 = 130, 1090, 356, 26
    px, py = (lambda u: x0 + (x1 - x0) * u), (lambda v: y0 - (y0 - y1) * v)
    a, b = (lambda u: .25 + .5 * u), (lambda u: 1.0 * u)
    m = .5
    f.add(rect(x0, y1 - 14, px(m) - x0, y0 - y1 + 14, 0, fill=LIGHT, stroke='none', sw=0), rect(px(m), y1 - 14, x1 - px(m), y0 - y1 + 14, 0, fill=PALE, stroke='none', sw=0))
    f.add(화살([(x0, y0), (x1 + 34, y0)], NAVY, sw=4.5, size=16), 화살([(x0, y0), (x0, y1 - 26)], NAVY, sw=4.5, size=16))
    f.add(line(px(0), py(a(0)), px(1), py(a(1)), stroke=BLUE, sw=7), line(px(0), py(0), px(1), py(b(1)), stroke=NAVY, sw=7), line(px(m), py(b(m)), px(m), y0, stroke=MUTED, sw=3.4, stroke_dasharray='9 8'), circle(px(m), py(b(m)), 14, fill=WHITE, stroke=NAVY, sw=5))
    f.lab('잃는 돈', '', 60, 20, 120, t=17).lab('조치 가', '', px(.86), py(a(.86)) + 16, 140, t=19, tc=BLUE).lab('조치 나', '', px(.80), py(b(.80)) - 62, 140, t=19)
    f.lab('순위가 바뀐다', '', px(m) - 20, py(b(m)) - 62, 220, t=19)
    f.lab('낮게 잡으면 조치 나가 덜 잃는다', '', px(m / 2), 366, 440, t=16).lab('높게 잡으면 조치 가가 덜 잃는다', '', px(.75), 366, 440, t=16, tc=BLUE)
    f.lab('', 줄(장['끝말'], 1100, 16), 600, 420, 1100, d=16, dc=INK2)
    return f.내림(34)


def 용어(장):
    """배운 차례대로 두 단."""
    return 용어장(Fig('u3_용어.svg'), 장['머리들'], 장['단들'])


def 퀴즈(장):
    """세 문항을 나란히 — 물음 하나에 보기 셋."""
    return 퀴즈장(Fig('u3_퀴즈.svg'), 장)


def 정답(장):
    """같은 세 문항에서 맞는 보기만 켜고 그 아래에 이유."""
    return 정답장(Fig('u3_정답.svg'), '통합반_현장3회', 장)
