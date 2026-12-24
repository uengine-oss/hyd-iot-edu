"""11회차 이론(5~14장): 교대할 때 넘긴 말을 확인하고 이어받는다. 흰 바탕에 옅은 면과 넉넉한 여백을 두고, 진한 색은 한 장에 한 군데만 써서 그 장의 결론을 짚는다. 그림 조각은 9회차 교재의 것을 쓴다."""
from 조각 import *   # noqa: F401,F403


def 설비(cx, cy, s=1.0, col=NAVY):
    """다리 있는 받침 위의 펌프와 모터, 계기 하나. (cx, cy)는 가운데."""
    a = lambda v: v * s                                                         # noqa: E731
    R = lambda x, y, w, h, r, c, 선=0: rect(cx + a(x), cy + a(y), a(w), a(h), a(r), fill=WHITE if 선 else c, stroke=c if 선 else 'none', sw=4 if 선 else 0)      # noqa: E731
    return [R(-104, 34, 208, 13, 5, col), R(-90, 47, 16, 18, 3, col), R(74, 47, 16, 18, 3, col),
            R(-92, -26, 96, 60, 14, col, 1), *[R(-74 + i * 20, -12, 7, 32, 3.5, GREY) for i in range(4)], R(4, -4, 22, 16, 3, col),
            circle(cx + a(58), cy + a(4), a(32), fill=WHITE, stroke=col, sw=4), circle(cx + a(58), cy + a(4), a(11), fill=BLUE, stroke='none', sw=0), R(50, -46, 16, 20, 3, col),
            circle(cx - a(44), cy - a(50), a(19), fill=WHITE, stroke=col, sw=3.5), line(cx - a(44), cy - a(50), cx - a(35), cy - a(59), stroke=BLUE, sw=3.5), R(-47, -32, 6, 8, 1, col)]


def 밸브(cx, by, s=1.0, 점선=False, col=BLUE):
    """안전밸브 하나. (cx, by)는 아래 접시의 가운데. 점선이면 떼어 낸 빈자리다."""
    a = lambda v: v * s; k = dict(stroke_dasharray='7 6') if 점선 else {}                       # noqa: E731
    d = f'M {cx - a(17)},{by - a(9)} L {cx - a(17)},{by - a(34)} L {cx - a(11)},{by - a(42)} L {cx - a(11)},{by - a(74)} L {cx + a(11)},{by - a(74)} L {cx + a(11)},{by - a(42)} L {cx + a(17)},{by - a(34)} L {cx + a(17)},{by - a(9)} L {cx - a(17)},{by - a(9)}'
    o = [path(d, fill=WHITE if 점선 else SKY, stroke=col if 점선 else NAVY, sw=3.4, **k), rect(cx - a(25), by - a(9), a(50), a(9), 3, fill=WHITE if 점선 else NAVY, stroke=col if 점선 else 'none', sw=3 if 점선 else 0, **k)]
    return o + ([] if 점선 else [rect(cx - a(15), by - a(84), a(30), a(10), 3, fill=NAVY, stroke='none', sw=0), rect(cx + a(17), by - a(30), a(16), a(15), 3, fill=SKY, stroke=NAVY, sw=3.4), line(cx - a(5), by - a(66), cx + a(5), by - a(60), stroke=NAVY, sw=2.6), line(cx - a(5), by - a(56), cx + a(5), by - a(50), stroke=NAVY, sw=2.6)])


def 관(x, y, w, h): return rect(x, y, w, h, min(w, h) / 2.6, fill=WHITE, stroke=NAVY, sw=4)


def 불길(cx, by, s=1.0):
    a = lambda v: v * s                                                         # noqa: E731
    겉 = f'M {cx - a(46)},{by} C {cx - a(74)},{by - a(48)} {cx - a(34)},{by - a(70)} {cx - a(36)},{by - a(112)} C {cx - a(12)},{by - a(98)} {cx - a(6)},{by - a(128)} {cx + a(4)},{by - a(164)} C {cx + a(30)},{by - a(128)} {cx + a(24)},{by - a(102)} {cx + a(40)},{by - a(94)} C {cx + a(74)},{by - a(54)} {cx + a(62)},{by - a(20)} {cx + a(44)},{by} Z'
    속 = f'M {cx - a(22)},{by} C {cx - a(38)},{by - a(28)} {cx - a(12)},{by - a(42)} {cx},{by - a(84)} C {cx + a(16)},{by - a(50)} {cx + a(38)},{by - a(30)} {cx + a(22)},{by} Z'
    return [채움(겉, SKY), 채움(속, WHITE)]


def 큰바다시설(cx, by, s=1.0, col='#8FA6C6'):
    """바다 위에 다리로 선 석유 시설. (cx, by)는 물에 닿는 자리의 가운데."""
    a = lambda v: v * s                                                         # noqa: E731
    o = [line(cx + a(x0), by, cx + a(x1), by - a(92), stroke=col, sw=a(9)) for x0, x1 in ((-78, -62), (-26, -22), (26, 22), (78, 62))]
    o += [line(cx + a(x0), by - a(14), cx + a(x1), by - a(80), stroke=col, sw=a(3.6)) for x0, x1 in ((-76, -23), (-25, -64), (24, -22), (-24, 22), (25, 64), (76, 23))]
    o += [rect(cx - a(92), by - a(112), a(184), a(22), a(4), fill=col, stroke='none', sw=0), rect(cx - a(84), by - a(150), a(64), a(38), a(4), fill=col, stroke='none', sw=0), rect(cx + a(44), by - a(138), a(42), a(26), a(4), fill=col, stroke='none', sw=0)]
    o += [rect(cx - a(76) + i * a(18), by - a(140), a(10), a(10), a(2), fill=NAVY, stroke='none', sw=0) for i in range(3)]
    return o + [path(f'M {cx - a(4)},{by - a(112)} L {cx + a(12)},{by - a(216)} L {cx + a(28)},{by - a(112)}', stroke=col, sw=a(5)), line(cx + a(1), by - a(146), cx + a(23), by - a(146), stroke=col, sw=a(3.6)), line(cx + a(6), by - a(180), cx + a(18), by - a(180), stroke=col, sw=a(3.6))]


def 물결(x, y, w, h, col=NIGHT2, r=26):
    n = 5; k = w / n
    d = f'M {x},{y} ' + ' '.join(f'q {k / 4},{-9} {k / 2},0 q {k / 4},9 {k / 2},0' for _ in range(n)) + f' L {x + w},{y + h - r} A {r} {r} 0 0 1 {x + w - r},{y + h} L {x + r},{y + h} A {r} {r} 0 0 1 {x},{y + h - r} Z'
    return 채움(d, col)


def 문그림(cx, by, s=1.0):
    a = lambda v: v * s                                                         # noqa: E731
    return [rect(cx - a(48), by - a(150), a(96), a(150), a(6), fill=NAVY, stroke='none', sw=0), rect(cx - a(39), by - a(141), a(78), a(141), a(3), fill=SKY, stroke='none', sw=0), rect(cx - a(28), by - a(128), a(56), a(46), a(3), fill='#8CCBF6', stroke='none', sw=0), rect(cx - a(28), by - a(70), a(56), a(52), a(3), fill='#8CCBF6', stroke='none', sw=0), 점(cx + a(29), by - a(76), a(5), NAVY), rect(cx - a(70), by, a(140), a(9), a(4), fill=GREY, stroke='none', sw=0)]


def 상자그림(cx, by, s=1.0):
    a = lambda v: v * s                                                         # noqa: E731
    return [rect(cx - a(34), by - a(52), a(68), a(52), a(5), fill='#C9E3F8', stroke=NAVY, sw=3.6), rect(cx - a(8), by - a(52), a(16), a(20), 0, fill=BLUE, stroke='none', sw=0), line(cx - a(34), by - a(52), cx + a(34), by - a(52), stroke=NAVY, sw=3.6)]


def 휴대폰(cx, cy, s=1.0):
    a = lambda v: v * s                                                         # noqa: E731
    return [rect(cx - a(44), cy - a(78), a(88), a(156), a(15), fill=NAVY, stroke='none', sw=0), rect(cx - a(37), cy - a(66), a(74), a(130), a(7), fill=WHITE, stroke='none', sw=0), rect(cx - a(12), cy - a(74), a(24), a(4), a(2), fill=GREY, stroke='none', sw=0)]


def 트럭(cx, by, s=1.0):
    a = lambda v: v * s                                                         # noqa: E731
    return [rect(cx - a(44), by - a(42), a(52), a(34), a(4), fill=BLUE, stroke='none', sw=0), 채움(f'M {cx + a(11)},{by - a(34)} L {cx + a(29)},{by - a(34)} L {cx + a(42)},{by - a(20)} L {cx + a(42)},{by - a(8)} L {cx + a(11)},{by - a(8)} Z', NAVY), 채움(f'M {cx + a(17)},{by - a(29)} L {cx + a(27)},{by - a(29)} L {cx + a(34)},{by - a(20)} L {cx + a(17)},{by - a(20)} Z', WHITE)] + [z for x in (-26, 26) for z in (점(cx + a(x), by - a(6), a(8.5), NAVY), 점(cx + a(x), by - a(6), a(3.6), WHITE))]


def s05():
    """왼쪽 낮 근무자는 알고 있었고, 말해 주지 않아 가운데 줄이 끊겼다. 오른쪽 저녁 근무자는 몰라서 비어 있는 2호기로 물건을 만들기 시작했는데, 정비팀이 세우러 왔다."""
    f = Fig('05_아무도말해주지않았다.svg')
    f.add(점(150, 176, 92, FLAT), 운전원(150, 170, 1.6, NAVY)).lab('낮 근무자', '', 150, 32, 260, t=17, tc=MUTED).lab('알고 있었다', '알림을 보고 퇴근했다', 150, 296, 300, t=27, d=17)
    f.add([line(x, 176, x + 14, 176, stroke=GREY, sw=5) for x in (270, 294, 392, 416)], circle(351, 176, 29, fill=WHITE, stroke=NAVY, sw=3.5), 아이콘('x', 351, 176, 38, NAVY, 2.8)).lab('말해 주지 // 않았다', '', 351, 226, 150, t=16.5)
    f.add(면(458, 0, 742, 480)).lab('저녁 근무자', '', 494, 32, 240, t=17, al='l', tc=MUTED).lab('몰랐다', '비어 있는 2호기로 만들기 시작했다', 494, 62, 460, t=34, d=17, al='l', tc=BLUE, dc=NAVY)
    f.add(운전원(566, 316, 1.4), 설비(794, 326, 1.2), 사람(1078, 316, 1.4), 아이콘('tool', 1002, 352, 46, NAVY, 1.8)).lab('2호기', '', 794, 420, 180, t=17).lab('정비팀', '', 1078, 420, 180, t=17)
    f.add(풍선(958, 176, 216, 62, (1082, 256), '아래', fill=WHITE, edge='none', r=22)).lab('“세우러 왔는데요”', '', 1066, 207, 214, t=16.5, mid=True)
    return f


def s06():
    """왼쪽은 정비하려고 꺼 둔 펌프다. 관 위의 안전밸브를 떼어 내서 점선 자리가 비었고, 떼어 낸 밸브는 바닥에 놓여 있다. 밤 근무자는 펌프를 꺼 둔 것만 알고 빈자리는 모른다. 오른쪽은 그날 밤의 석유 시설이다."""
    f = Fig('06_한마디가빠졌다.svg')
    f.add(면(0, 0, 772, 511)).lab('밤 근무자', '', 30, 14, 200, t=17, al='l', tc=MUTED)
    f.add(풍선(30, 66, 290, 84, (124, 186), '아래', fill=WHITE, edge='none', r=24)).lab('“정비 때문에 // 꺼 둔 펌프예요”', '', 175, 108, 284, t=18, mid=True)
    f.add(운전원(124, 316, 2.1), rect(30, 452, 712, 10, 5, fill='#C3D3E6', stroke='none', sw=0))
    f.add(관(505, 196, 30, 96), rect(489, 190, 62, 11, 3, fill=NAVY, stroke='none', sw=0), 설비(430, 352, 1.55), 밸브(520, 188, 1.12, 점선=True))
    f.add(밸브(690, 452, 1.0), 곡선점선((566, 150), (646, 156), (692, 240), (690, 352), col=BLUE, sw=4, 켬=9, 끔=8))
    f.lab('안전밸브를 떼어 냈다', '이 말이 빠졌다', 752, 14, 400, t=26, d=19, al='r', tc=BLUE, dc=NAVY)
    f.add(rect(800, 0, 400, 511, 26, fill=NAVY, stroke='none', sw=0), 별([(840, 60, 3), (930, 34, 2.4), (1010, 78, 2.6), (1168, 120, 2.4), (858, 150, 2.4)]), 달(1138, 62, 25))
    f.add([점(x, y, r, NIGHT2) for x, y, r in ((1010, 120, 30), (1052, 92, 24), (974, 154, 24))], 불길(1000, 262, .92), 불길(1052, 268, .56), 큰바다시설(990, 372, 1.05), 불길(950, 262, .5), 물결(800, 366, 400, 145))
    f.lab('폭발', '167명이 숨졌다', 1000, 398, 380, t=28, d=19, tc=WHITE, dc='#DCEBFA')
    f.lab('', '1988년, 북해의 석유 시설 파이퍼 알파 · 컬런 조사 보고서(1990)', 30, 472, 700, d=14, al='l')
    return f


def s07():
    """왼쪽이 메모를 남기는 첫 번째 일이고, 오른쪽 옅은 파란 면이 그다음에 해야 하는 두 가지다. 받는 사람이 이제 하려는 일을 물으면 빠진 말이 나온다."""
    f = Fig('07_교대할때하는세가지.svg')
    f.add(점(150, 118, 62, FLAT), 아이콘('clipboard-list', 150, 118, 74, NAVY, 1.7)).lab('1', '', 150, 226, 60, t=18, tc=MUTED).lab('미리 정리한다', '메모는 여기까지다', 150, 262, 300, t=24, d=17)
    f.add(아이콘('plus', 330, 118, 38, GREY, 3))
    f.add(면(386, 0, 814, 412), 운전원(486, 126, 1.35, NAVY), 운전원(1100, 126, 1.35))
    f.add(풍선(600, 52, 386, 80, (1052, 110), '오른', fill=BLUE, edge='none', r=24)).lab('“급하면 켜도 돼요?”', '', 793, 92, 380, t=24, tc=WHITE, mid=True)
    f.add(풍선(600, 152, 386, 68, (536, 160), '왼', fill=WHITE, edge='none', r=22)).lab('“아, 안전밸브를 떼어 놨어요”', '', 793, 186, 380, t=18, mid=True)
    f.lab('이렇게 물었다면', '', 793, 8, 300, t=15.5, tc=MUTED).lab('넘기는 사람', '', 486, 192, 150, t=16).lab('받는 사람', '', 1100, 192, 150, t=16, tc=BLUE)
    for c, n, a, b in ((590, '2', '만나서 주고받는다', '이제 하려는 일을 물어본다'), (996, '3', '맞는지 확인한다', '이제부터 맡을 사람이 직접')): f.lab(n, '', c, 254, 60, t=18, tc=MUTED).lab(a, b, c, 290, 390, t=24, d=17, tc=BLUE, dc=NAVY)
    f.lab('교대할 때 말이 안 전해져서 난 사고는, 대부분 미리 계획해 둔 정비와 얽혀 있었다', '영국 안전 기관(HSE)', 600, 440, 1100, t=17, d=14.5)
    return f


def s08():
    """왼쪽 사람이 앞 사람이 남긴 메모를 받아 들고 있다. 세 줄 모두 들은 말이고, 오른쪽에서 맞는지 다른지 알 수 없는지 하나를 고른다. 답은 실습에서 찾는다."""
    f = Fig('08_메모세줄.svg')
    f.add(운전원(92, 330, 1.75), 풍선(26, 118, 132, 96, (92, 252), '아래', fill=PALE, edge='none', r=24)).lab('?', '', 92, 166, 110, t=34, tc=BLUE, mid=True)
    f.add(메모판(206, 20, 590, 470, '#9FB0C4')).lab('앞 사람이 남긴 메모', '', 501, 48, 420, t=17, tc=MUTED)
    f.add(면(824, 0, 376, 500))
    for x, t in ((884, '맞다'), (1000, '다르다'), (1126, '알 수 없다')): f.lab(t, '', x, 46, 140, t=17, tc=BLUE)
    for i, t in enumerate(('2호기 정비 날 잡혔다고', 'A공급사에 시킨 씰 키트 // 일곱 개 다 들어왔다고', '2호기 앞에 쌓아 둔 상자는 // 치워 놨다고')):
        y = 158 + i * 124
        f.lab(t, '', 236, y, 420, t=20, al='l', mid=True).add(rect(662, y - 30, 108, 60, 30, fill=BLUE, stroke='none', sw=0)).lab('들음', '', 716, y, 104, t=21, tc=WHITE, mid=True)
        f.add([circle(x, y, 25, fill=WHITE, stroke=BLUE, sw=3.5) for x in (884, 1000, 1126)])
        if i: f.add(line(236, y - 62, 768, y - 62, stroke='#E3E8EF', sw=2.5))
    return f


def s09():
    """부탁받은 택배 하나를 찾아본 세 장면이다. 문 앞에 상자가 있으면 맞다, 휴대폰으로 조회하니 트럭이 오는 중이면 다르다. 오른쪽 옅은 면은 문 앞이 비었고 송장 번호도 몰라 조회하지 못한 경우다."""
    f = Fig('09_결과는세가지로.svg'); 바닥 = 318
    f.add(사람(40, 46, .82), 풍선(86, 6, 398, 62, (68, 44), '왼', fill=FLAT, edge='none', r=22)).lab('“내 택배 왔다는데, 좀 봐 줄래?”', '', 285, 37, 392, t=17, mid=True)
    f.add(문그림(118, 바닥, 1.22), 상자그림(224, 바닥 + 4, 1.12)).lab('맞다', '문 앞에 상자가 있다', 162, 356, 320, t=27, d=17, dc=NAVY)
    f.add(휴대폰(478, 바닥 - 90, 1.24), line(446, 바닥 - 132, 510, 바닥 - 132, stroke='#C9E3F8', sw=5), line(446, 바닥 - 132, 474, 바닥 - 132, stroke=BLUE, sw=5), 점(446, 바닥 - 132, 6, BLUE), circle(510, 바닥 - 132, 6, fill=WHITE, stroke=GREY, sw=3), 트럭(479, 바닥 - 58, .82)).lab('다르다', '조회하니 오는 중이다', 478, 356, 300, t=27, d=17, dc=NAVY)
    바 = 282; f.add(면(656, 0, 544, 500), 문그림(796, 바, 1.42), rect(872, 바 - 66, 84, 62, 6, fill=WHITE, stroke=BLUE, sw=3.6, stroke_dasharray='9 8'))
    f.add(휴대폰(1072, 바 - 108, 1.42), rect(1031, 바 - 164, 82, 30, 8, fill=WHITE, stroke=BLUE, sw=3)).lab('송장 번호', '', 1072, 바 - 126, 110, t=12.5).lab('?', '', 1072, 바 - 92, 80, t=33, tc=BLUE)
    f.lab('확인하지 못했다', '문 앞에 없고 송장 번호도 모른다', 928, 326, 520, t=33, d=17, tc=BLUE, dc=NAVY).lab('어디까지 찾아봤는지도 같이 적는다', '', 928, 432, 500, t=16.5)
    f.lab('못 찾았다고 “안 왔어”라고 답하면, 틀린 말이 될 수 있다', '', 320, 456, 640, t=16, tc=MUTED)
    return f


def s10():
    """왼쪽 내가 오른쪽 받는 사람에게 물어볼 말을 점선 말풍선에 적어 본다. 받는 사람은 읽어 보고 바로 일을 시작한다고 했다. 아래는 설비보전팀장에게는 어떻게 물었는지 보여 주는 보기다."""
    f = Fig('10_무엇을더물어볼까.svg')
    f.add(운전원(46, 48, .92, NAVY), 풍선(98, 8, 396, 64, (78, 44), '왼', fill=FLAT, edge='none', r=22)).lab('“바쁜 날에는 들은 대로 적어요”', '', 296, 39, 390, t=16.5, mid=True).lab('넘기는 사람', '', 566, 39, 140, t=15, tc=MUTED, mid=True)
    f.add(면(716, 0, 484, 500), 풍선(752, 34, 412, 78, (958, 142), '아래', fill=WHITE, edge='none', r=24)).lab('“읽어 보고 바로 일을 시작하죠”', '', 958, 73, 404, t=18, mid=True)
    f.add(운전원(958, 262, 2.2)).lab('받는 사람', '', 958, 384, 260, t=20, tc=BLUE)
    f.add(사람(76, 300, 1.75)).lab('나', '', 76, 384, 100, t=18)
    f.add(곧은(672, 258, 832, 258, BLUE, 6.5, 22), rect(152, 152, 512, 212, 30, fill=WHITE, stroke=BLUE, sw=4, stroke_dasharray='13 11'), 강조원(226, 258, 34), 아이콘('pencil', 226, 258, 42, WHITE, 1.9))
    f.lab('바로 시작하지 // 못할 때는?', '물어볼 말을 한두 줄 적는다', 282, 258, 376, t=27, d=17, al='l', tc=BLUE, dc=NAVY, mid=True)
    f.lab('팀장에게는 이렇게 물었다', '“마땅한 날이 없으면요?”   “바빠서 못 보고 계시면요?”', 384, 430, 640, t=15.5, d=16.5, tc=MUTED, dc=NAVY)
    return f


def s11():
    """왼쪽은 받는 사람이 넘겨받은 글에서 이상한 데를 찾아 넘기는 사람에게 다시 확인해 달라고 하는 장면이다. 오른쪽은 다 읽고 이어받아 2호기 앞에 선 장면이고, 정비는 정비팀이 벌써 챙기고 있다."""
    f = Fig('11_되물어서정한것.svg')
    f.lab('다시 확인해 주세요', '모자라거나 이상하면', 272, 24, 520, t=29, d=17.5, tc=BLUE, dc=NAVY)
    f.add(운전원(108, 282, 1.75, NAVY), 운전원(446, 282, 1.75)).lab('넘기는 사람', '', 108, 372, 180, t=17).lab('받는 사람', '', 446, 372, 180, t=17)
    f.add(종이(240, 196, 86, 104, 19, NAVY, sw=3.5), 글줄(254, 224, 58, 2, 15, .8), 점(284, 268, 19, BLUE)).lab('?', '', 284, 267, 50, t=20, tc=WHITE, mid=True)
    f.add(곧은(372, 328, 184, 328, BLUE, 6, 20))
    f.lab('설비는 이어서 봐야 하니, 안 받겠다고는 못 한다', '', 272, 438, 540, t=16.5, tc=MUTED)
    f.add(면(596, 0, 604, 500)).lab('이어받으면 끝난다', '다 읽고 다 알았으면', 898, 24, 580, t=29, d=17.5, dc=NAVY)
    f.add(운전원(682, 282, 1.6), 설비(886, 304, 1.12), 사람(1116, 282, 1.6), 아이콘('tool', 1040, 322, 46, NAVY, 1.9)).lab('받는 사람', '', 682, 372, 170, t=17, tc=BLUE).lab('2호기', '', 886, 372, 160, t=17).lab('정비팀', '', 1116, 372, 160, t=17)
    f.lab('정비는 정비팀이 벌써 챙기고 있다', '', 898, 448, 580, t=16.5)
    return f


def s12():
    """왼쪽 옅은 면에서 에이전트가 메모와 기록을 비교해 인계안을 쓴다. 인계안은 가운데 화살표를 타고 오른쪽 두 사람에게 간다. 두 사람은 그 글을 보며 묻고 답하고, 다 알면 이어받는다."""
    f = Fig('12_누가무엇을맡을까.svg')
    f.add(면(0, 0, 516, 486)).lab('찾아본다', '메모를 기록과 비교해서 쓴다', 258, 34, 500, t=30, d=17, tc=BLUE, dc=NAVY).lab('묻고 답한다', '다 알면 이어받는다', 920, 34, 540, t=30, d=17, dc=NAVY)
    f.add(종이(62, 174, 66, 78, 15, NAVY, sw=3), 글줄(72, 200, 46, 4, 11, .6), 통(95, 348, 72, 74)).lab('메모', '', 95, 260, 120, t=16).lab('기록', '', 95, 394, 120, t=16)
    f.add(휜화살((144, 214), (240, 262), 26, color=NAVY, 옅음='#C9D3E0', 휨=36, sw=4.5, size=14), 휜화살((144, 346), (240, 304), -26, color=NAVY, 옅음='#C9D3E0', 휨=36, sw=4.5, size=14))
    f.add(강조원(344, 282, 68), 로봇(344, 293, 1.32)).lab('에이전트', '기록에 남은 것만 본다', 344, 384, 320, t=19, d=16, dc=NAVY)
    f.add(곧은(446, 282, 650, 282, NAVY, 6, 20), 종이(560, 196, 62, 68, 15, NAVY, sw=3), 글줄(570, 220, 42, 3, 11, .6)).lab('인계안', '', 591, 300, 130, t=17)
    f.add(테두리원(758, 282, 64), 운전원(758, 277, 1.2, NAVY), 테두리원(1090, 282, 64), 운전원(1090, 277, 1.2), 곧은(846, 266, 1002, 266, BLUE, 6, 19), 곧은(1002, 302, 846, 302, BLUE, 6, 19))
    f.lab('넘기는 사람', '적어 두지 않은 일을 안다', 758, 384, 290, t=19, d=16, dc=NAVY).lab('받는 사람', '이제부터 맡는다', 1090, 384, 220, t=19, d=16, tc=BLUE, dc=NAVY)
    return f


def s13():
    """위는 이번에 그릴 그림의 모양이고, 네모마다 그 일을 하는 쪽이 서 있다. 넘기는 사람이나 받는 사람이 다시 확인해 달라고 하면 파란 화살표를 타고 인계안 작성으로 되돌아가고, 다시 쓰는 것은 한 번만 한다. 아래는 다시 하면 달라지는지에 따라 갈리는 두 가지다."""
    f = Fig('13_되돌아가는화살표.svg'); y = 152
    f.add(로봇(194, 60, .78), 운전원(450, 50, .92, NAVY), 운전원(848, 50, .92))
    f.add(시작원(28, y, 25, False), 화살([(56, y), (88, y)], NAVY, 5, 15))
    상자(f, 94, y - 40, 200, 80, '인계안 작성', '', NAVY, 19); f.add(화살([(298, y), (344, y)], NAVY, 5, 15))
    상자(f, 350, y - 40, 200, 80, '넘기는 사람 // 검토', 'user', NAVY, 17); f.add(화살([(554, y), (590, y)], NAVY, 5, 14), 마름모(630, y, 36, NAVY), 화살([(669, y), (742, y)], NAVY, 5, 15)).lab('넘긴다', '', 706, y - 54, 100, t=16)
    상자(f, 748, y - 40, 200, 80, '받는 사람 // 확인', 'user', NAVY, 17); f.add(화살([(952, y), (988, y)], NAVY, 5, 14), 마름모(1028, y, 36, NAVY), 화살([(1067, y), (1136, y)], NAVY, 5, 15), 끝원(1168, y, 27, NAVY)).lab('이어받는다', '', 1112, y - 64, 130, t=16)
    f.add(화살([(630, y - 39), (630, 52), (676, 52)], NAVY, 4.5, 14), 끝원(698, 52, 18, NAVY)).lab('반려', '', 722, 52, 70, t=16, al='l', mid=True)
    f.add(line(1028, y + 39, 1028, 282, stroke=BLUE, sw=7), line(630, y + 39, 630, 282, stroke=BLUE, sw=7), 화살([(1028, 282), (194, 282), (194, y + 48)], BLUE, 7, 23))
    f.add(rect(310, 249, 210, 66, 33, fill=BLUE, stroke='none', sw=0)).lab('한 번만', '', 415, 282, 206, t=25, tc=WHITE, mid=True).lab('“다시 확인해 주세요”', '', 830, 236, 340, t=17.5, tc=BLUE)
    f.add(면(0, 356, 1200, 134)).lab('다시 하면 // 달라지나?', '', 34, 423, 200, t=21, al='l', mid=True)
    f.add(로봇(320, 432, .95), 아이콘('search', 372, 446, 40, NAVY, 2.2)).lab('다시 쓴다', '덜 찾아봤으면 달라진다', 418, 423, 280, t=22, d=16.5, al='l', dc=NAVY, mid=True)
    f.add(운전원(772, 420, 1.0), 아이콘('phone', 826, 432, 38, NAVY, 2)).lab('손대기 전에 물어본다', '기록에 없으면 안 달라진다', 868, 423, 326, t=22, d=16.5, al='l', tc=BLUE, dc=NAVY, mid=True)
    return f


def s14():
    """왼쪽은 내 손으로 먼저 쓴 답안지, 오른쪽은 에이전트가 쓴 인계안이다. 한 줄씩 맞춰 보면 같은 줄은 넘어가고, 다른 줄 하나가 파란 동그라미로 드러난다."""
    f = Fig('14_내손으로먼저.svg'); 줄 = (168, 256, 344)
    f.add(면(640, 0, 560, 416), 면(228, 344 - 32, 744, 64, '#D3E8F9', 32), 사람(108, 236, 1.6), 로봇(1092, 252, 1.55)).lab('내가 먼저', '', 108, 330, 180, t=18, tc=BLUE).lab('그다음에 맡긴다', '', 1088, 330, 222, t=18)
    for x, c, 이름 in ((256, BLUE, '내 답안지'), (676, NAVY, '에이전트의 인계안')):
        f.add(종이(x, 78, 268, 326, 32, c, sw=3.5)).lab(이름, '', x + 134, 18, 340, t=24, tc=BLUE if c == BLUE else None)
        for i, y in enumerate(줄):
            다름 = i == 2 and c == NAVY; X = x + 58
            모양 = [circle(X, y, 15, fill=WHITE, stroke=c, sw=4)] if i == 0 else [rect(X - 15, y - 15, 30, 30, 5, fill=WHITE, stroke=c, sw=4)] if i == 1 else [circle(X, y, 15, fill=WHITE, stroke=c, sw=4)] if 다름 else [path(f'M {X},{y - 17} L {X + 18},{y + 14} L {X - 18},{y + 14} Z', stroke=c, sw=4, fill=WHITE)]
            f.add(모양, rect(x + 94, y - 5, (134, 108, 122)[i], 10, 5, fill=GREY, stroke='none', sw=0))
    for y in 줄[:2]: f.add(점(600, y, 23, FLAT), 아이콘('check', 600, y, 30, NAVY, 2.6))
    f.add(점(600, 344, 40, BLUE), 아이콘('x', 600, 344, 50, WHITE, 3)).lab('맞춰 보면, 틀린 줄이 보인다', '', 600, 440, 700, t=26, tc=BLUE)
    return f
