"""색을 덜고 그림이 장면을 말하게 지은 그림(사용자 「너무 색이 과하게 아닌가」). 바탕은 희거나 옅은 면 하나이고, 진한 파랑은 그 장이 짚을 한 군데에만 쓴다. 교재.py가 부르는 그림은 「이름들」에 이름을 넣어야 쓰인다."""
import math
import re
import sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
from 새그림 import *   # noqa: E402,F401,F403
from 새그림 import Fig, 흐린선, 흐린글, 옅은글, 화, 알약, 원글, 판, 사물  # noqa: E402,F401
import 그림1 as 앞   # noqa: E402
import 새꼴   # noqa: E402


def _코어(x, y, k=1.0):
    """쿨러 코어 — 13장과 같은 그림: 위아래 두 줄 사이에 세로 핀."""
    return [line(x - 46 * k, y - 42 * k, x + 46 * k, y - 42 * k, stroke=NAVY, sw=5 * k), line(x - 46 * k, y + 42 * k, x + 46 * k, y + 42 * k, stroke=NAVY, sw=5 * k), [line(x + d * k, y - 40 * k, x + d * k, y + 40 * k, stroke=NAVY, sw=3.6 * k) for d in range(-36, 37, 12)]]


def 선네모(x, y, w, h, r=18, 색=NAVY, 속=WHITE, 굵기=4):
    return rect(x, y, w, h, r, fill=속, stroke=색, sw=굵기)


이름들 = ('조용한둘', '네영역', '카디널리티', 'SOP구역', '데정지', '세방법', '따로적은기록', '지표', '볼줄', '출처꼬리표', '결정표', '합쳐짐', '이름이다르면', 'SOP와결정표', '잣대와가정', '노드속성관계', '검증', '길쿼리', '조치고르기', '규칙겹침', '표와그래프', '빠진말')


def 조용한둘():
    """왼쪽은 설비에서 화살표를 바로 그으면 쿨러 · 팬 · 펌프가 다 나오고, 거꾸로 그으면 빈자리뿐이다. 오른쪽은 문서 두 장에서 같은 부품이 하나로 남거나 둘로 늘어난다. 진한 면은 없다."""
    f = Fig('옅은_조용한둘.svg')
    f.add(line(604, 0, 604, 511, stroke=GREY, sw=2.5), 면(0, 72, 578, 210, PALE), 면(630, 72, 570, 210, PALE))
    f.lab('찾을 때는 방향', '', 289, 12, 560, t=26, tc=BLUE).lab('넣을 때는 MERGE', '', 915, 12, 560, t=26, tc=BLUE)
    for y, ok in ((166, 1), (390, 0)):
        f.add(사물.card_icon('equip', 70, y - 14, 1.2))
        f.lab('설비', '', 70, y + 56, 110, t=17, mid=True).lab('가진다', '', 184, y - 44, 116, t=19, tc=BLUE if ok else 흐린글, mid=True)
        f.add(화(128, y - 10, 236, y - 10, BLUE, 7, 24) if ok else 화(236, y - 10, 128, y - 10, 흐린선, 7, 24))
        for k, x in enumerate((284, 358, 432)):
            if ok:
                f.add(사물.card_icon('cooler', x, y - 12, .66) if k == 0 else 사물.card_icon('fan', x, y - 12, .66) if k == 1 else 앞._펌프(x, y - 6, 21))
            else:
                f.add(circle(x, y - 12, 29, fill=WHITE, stroke=흐린선, sw=3.5, stroke_dasharray='8 7'))
        f.lab('구성 요소', '', 358, y + 56, 180, t=17, mid=True).lab('모두' if ok else '0개', '', 520, y - 8, 118, t=34 if ok else 32, tc=BLUE if ok else 흐린글, mid=True)
        for k in range(2):
            f.add(종이(662 + k * 26, y - 62 + k * 22, 64, 82, 14, edge=NAVY, sw=3), 글줄(672 + k * 26, y - 30 + k * 22, 42, 3, 13))
        f.lab('MERGE' if ok else 'CREATE', '', 832, y - 44, 170, t=19, tc=BLUE if ok else 흐린글, mid=True).add(화(774, y - 10, 888, y - 10, BLUE if ok else 흐린선, 7, 24))
        for x in ((986,) if ok else (944, 1036)):
            f.add(circle(x, y - 10, 41, fill=WHITE, stroke=BLUE if ok else 흐린선, sw=4), _코어(x, y - 10, .5))
        f.lab('쿨러 코어', '', 988, y + 56, 180, t=17, mid=True).lab('1개' if ok else '2개', '', 1134, y - 8, 118, t=34 if ok else 32, tc=BLUE if ok else 흐린글, mid=True)
    return f


def 네영역():
    """영역마다 그 영역을 보여 주는 물건이 하나씩 있고, 굵은 길 하나가 네 영역을 건너간다. 출발하는 진단만 파랗다."""
    f = Fig('옅은_네영역.svg')
    X = (165, 455, 745, 1035)
    for x, 색 in ((X[0], LIGHT), (X[2], LIGHT), (X[3], LIGHT), (X[1], PALE)):
        f.add(rect(x - 163, 0, 326, 511, 70, fill=색, stroke=WHITE, sw=8))
    f.add(line(X[0], 246, X[3], 246, stroke=SKY, sw=14))
    for k, (x, 이, 물, 말) in enumerate(zip(X, ('설비', '진단', '판단', '성과'), ('어디서 났나', '왜 났나', '무엇을 할까', '나아졌나'), ('구성 // 요소', '고장 // 유형', '조치 // 방법', '성과 // 지표'))):
        f.lab(이, 물, x, 34, 280, t=34, d=21, tc=BLUE if k == 1 else NAVY, dc=NAVY if k == 1 else None)
        앞._클래스(f, x, 246, 172, 140, 말, BLUE if k == 1 else WHITE, WHITE if k == 1 else NAVY, 25, BLUE if k == 1 else SKY)
    f.add(사물.card_icon('equip', X[0], 412, 1.45), 사물.card_icon('scale', X[2], 412, 1.45), 아이콘('chart-line', X[3], 412, 120, BLUE, 1.5))
    f.add(화(X[1], 388, X[1], 334, BLUE, 7, 24))
    f.lab('여기서 출발', '', X[1], 418, 240, t=23, tc=BLUE, mid=True)
    return f


def _글(f, 앞글, 제=None, 설=None, tc=None, dc=None, t=None, d=None):
    """이미 얹은 글 하나를 찾아 말 · 색 · 크기만 바꾼다."""
    k = next(i for i, x in enumerate(f.items) if x.startswith(앞글))
    a, b, c = re.fullmatch(r'(.*?) ?\|(.*?)\| ?([-\d.]+,[-\d.]+,[-\d.]+)', f.items[k], re.S).groups()
    f.items[k] = f'{a if 제 is None else 제} | {b.strip() if 설 is None else 설} | {c}'.replace(' |  | ', ' | | ')
    for i, v in ((0, t), (1, d), (3, tc), (4, dc)):
        if v is not None:
            f.styles[k][i] = v
    return f


def _옮(f, 앞글, dx=0, dy=0, 몇째=0):
    """이미 얹은 글 하나를 dx · dy만큼 옮긴다."""
    k = [i for i, x in enumerate(f.items) if x.startswith(앞글)][몇째]
    a, b = f.items[k].rsplit('|', 1)
    x, y, w = (float(z) for z in b.split(','))
    f.items[k] = f'{a}| {x + dx / 12:.2f},{y + dy / 5.11:.2f},{w:.2f}'
    return f


def 카디널리티():
    """「쓴다」는 1호기 팬과 2호기 팬이 같은 부품 둘을 쓴다. 오른쪽 두 그림은 조건에 어긋난 모습이라 가위표를 단다."""
    f = Fig('옅은_카디널리티.svg')
    f.add(line(0, 255, 750, 255, stroke=GREY, sw=2.5), 면(790, 0, 410, 511, LIGHT))
    for y, 큰, 말 in ((122, '1 대 N', '가진다'), (388, 'N 대 M', '쓴다')):
        f.lab(큰, 말, 0, y, 220, t=36, d=20, al='l', tc=BLUE, mid=True)
    f.add([새꼴.변((384, 126), (660, y), 68, 42, BLUE, 4.5, True) for y in (46, 126, 206)], circle(384, 126, 62, fill=PALE, stroke='none', sw=0), 사물.card_icon('equip', 384, 126, .92))
    for y, 종 in ((46, 'cooler'), (126, 'fan'), (206, '')):
        f.add(circle(660, y, 37, fill=WHITE, stroke=SKY, sw=4), 사물.card_icon(종, 660, y, .56) if 종 else 앞._펌프(660, y + 5, 17))
    f.add([새꼴.변((400, a), (606, b), 54, 47, BLUE, 4.5, True) for a in (324, 452) for b in (324, 452)])      # 말이 「화살표의 양쪽 끝」이라 끝에 촉을 단다(2회차 16장)
    for y, 말, 부 in ((324, '1호기 팬', '팬 베어링'), (452, '2호기 팬', '팬 축 씰')):
        f.add(circle(400, y, 48, fill=PALE, stroke='none', sw=0), 사물.card_icon('fan', 400, y, .68), circle(606, y, 42, fill=WHITE, stroke=SKY, sw=4), circle(606, y, 25, fill=SKY, stroke=NAVY, sw=3), circle(606, y, 11 if 부 == '팬 베어링' else 15, fill=WHITE, stroke=NAVY, sw=3))
        if 부 == '팬 베어링':
            f.add([circle(606 + 18 * math.cos(n * math.pi / 4), y + 18 * math.sin(n * math.pi / 4), 3.6, fill=WHITE, stroke=NAVY, sw=1.5) for n in range(8)])
        f.lab(말, '', 344, y, 122, t=16, al='r', mid=True).lab(부, '', 654, y, 130, t=16, al='l', mid=True)
    f.add(line(826, 255, 1164, 255, stroke=GREY, sw=2.5))
    f.add([line(872, 66 + k * 39, 962, 122, stroke=흐린선, sw=3.5) for k in range(4)], [circle(866, 66 + k * 39, 13, fill=SKY, stroke=NAVY, sw=3) for k in range(4)])
    f.add(circle(866, 402, 22, fill='none', stroke=흐린선, sw=4, stroke_dasharray='7 6'), [circle(976, y, 24, fill=WHITE, stroke=NAVY, sw=4) for y in (122, 402)])
    f.add([[circle(916, y, 21, fill=NAVY, stroke=LIGHT, sw=5), 아이콘('x', 916, y, 27, WHITE, 3.2)][k] for y in (208, 402) for k in (0, 1)])
    for y in (24, 336):
        f.lab('설비', '', 866, y, 90, t=16, tc=BLUE, mid=True).lab('모터', '', 976, y, 90, t=16, mid=True)
    f.lab('많아야 // 한 대', '설비가 네 대', 1024, 122, 176, t=23, d=18, al='l', mid=True).lab('적어도 // 한 대', '설비가 없다', 1024, 402, 176, t=23, d=18, al='l', mid=True)
    return f


def 데정지():
    """데이터는 흰 칸, 정보는 회색 칸, 결론인 지식만 파란 칸이고 맨 아래 글도 거기만 파랗다."""
    f = 앞.데정지()
    f.body = [x.replace(f'fill="{PALE}"', f'fill="{LIGHT}"') for x in f.body]
    f.둔칸 = True
    f.items = [x.replace('쿨러로 드는 기름', '쿨러로 / 들어가는 기름').replace('핀이 막혔다', '핀에 먼지가 꼈다') for x in f.items]      # 말과 같은 말로
    k = next(i for i, x in enumerate(f.items) if '들어가는 기름' in x)      # 두 줄이 되면서 아래 숫자에 붙은 만큼 올린다
    a, b = f.items[k].rsplit('|', 1)
    x, y, w = (float(z) for z in b.split(','))
    f.items[k] = f'{a}| {x:.2f},{y - 16 / 5.11:.2f},{w:.2f}'
    _글(f, '55.71 ℃', tc=NAVY); _글(f, '지금 어떤지', tc=NAVY)
    return _글(f, '왜 그런지', tc=BLUE)


def 세방법():
    """세 방법의 끝말이 나란하다. 끝의 하나만 파란 칸이고, 가운데 동그라미는 실제 고장 하나의 이름이라 원인 셋에서 화살표가 그리로 온다."""
    f = Fig('새_세방법.svg'); f.둔칸 = True
    f.add(면(0, 0, 386, 511, LIGHT), 면(407, 0, 386, 511, LIGHT), 면(814, 0, 386, 511, PALE))
    for x, 말, 끝, tc, 끝색 in ((193, '문서를 다 준다', '길면 놓친다', NAVY, MUTED), (600, '골라 준다(RAG)', '원인 2가지', NAVY, NAVY), (1007, '그래프에 묻는다', '원인 3가지', BLUE, BLUE)):
        f.lab(말, '', x, 26, 370, t=23, tc=tc).lab(끝, '', x, 456, 360, t=30, tc=끝색, mid=True)
    for k in range(5):
        f.add(종이(44 + k * 17, 226 - k * 24, 116, 146, 20, edge=NAVY, sw=3), 글줄(60 + k * 17, 262 - k * 24, 80, 2, 15))
    f.add(화(246, 238, 292, 238, NAVY, 5, 18), 로봇(336, 246, .92))
    for k, x in enumerate((482, 600, 718)):
        켬 = k < 2
        f.add(종이(x - 48, 132, 96, 126, 18, edge=BLUE if 켬 else 흐린선, sw=4 if 켬 else 2.5), 사물.card_icon(('dust', 'fan')[k], x, 204, .62) if 켬 else 아이콘('temperature-sun', x, 204, 60, 흐린선, 1.8))
    f.add(화(496, 270, 562, 326, BLUE, 5, 16), 화(600, 270, 600, 310, BLUE, 5, 16), 아이콘('x', 718, 292, 34, 흐린글, 3), 로봇(600, 352, .74))
    cx, cy = 1007, 218
    for (dx, dy), 종 in zip(((-124, -88), (124, -88), (0, 152)), ('dust', 'fan', '')):
        d = math.hypot(dx, dy)
        f.add(circle(cx + dx, cy + dy, 46, fill=WHITE, stroke='none', sw=0), 사물.card_icon(종, cx + dx, cy + dy, .6) if 종 else 아이콘('temperature-sun', cx + dx, cy + dy, 58, NAVY, 1.7), 화(cx + dx * (1 - 50 / d), cy + dy * (1 - 50 / d), cx + dx * 66 / d, cy + dy * 66 / d, NAVY, 4.5, 16))
    f.add(circle(cx, cy, 62, fill=NAVY, stroke='none', sw=0)).lab('쿨러 냉각 // 성능 상실', '', cx, cy, 128, t=14, tc=WHITE, mid=True)
    return f


def 따로적은기록():
    """비교해 볼 품번은 또렷하게, 찾지 못한 쿨러 쪽은 흐리게 둔다."""
    f = 앞.따로적은기록()
    for 품 in ('cc2040', 'CC2040'):
        _글(f, 품, tc=NAVY, dc=MUTED)
    return _옮(f, '나온다', dy=-30)


def 지표():
    """짚는 내부 프로세스만 진하고 나머지 셋은 같은 색이다."""
    f = 앞.지표()
    for 색 in (NAVY, BLUE, PALE):
        k = next(i for i, x in enumerate(f.body) if f'fill="{색}"' in x)
        f.body[k] = f.body[k].replace(f'fill="{색}"', f'fill="{LIGHT}"')
    for i, st in enumerate(f.styles):
        st[3] = NAVY if st[3] == WHITE else st[3]
        st[4] = NAVY if st[4] == WHITE else st[4]
    관점 = (('재무', '돈으로 어떤 결과가 났나'), ('고객', '고객에게 약속을 지켰나'), ('내부 프로세스', '일이 잘 돌아가나'), ('학습과 성장', '사람과 지식이 나아지나'))      # 3회차 45장의 말
    남 = [i for i, x in enumerate(f.items) if not (x.startswith(tuple(이 + ' |' for 이, _ in 관점)) or re.match(r' ?\| ?(돈|약속|일|사람과 지식) ?\|', x))]
    assert len(f.items) - len(남) == 8, len(f.items) - len(남)
    f.items, f.styles = [f.items[i] for i in 남], [f.styles[i] for i in 남]
    for k, (이, 뜻) in enumerate(관점):
        f.lab(이, 뜻, 30, 60 + k * 130, 440, t=25, d=18, al='l', tc=NAVY, mid=True)
    return f


def 볼줄():
    f = 앞.볼줄()
    k = next(i for i, x in enumerate(f.items) if '242줄 가운데' in x)      # 큰 수 바로 곁에 둔다
    a, b = f.items[k].rsplit('|', 1)
    x, y, w = (float(z) for z in b.split(','))
    f.items[k] = f'{a}| {x - 130 / 12:.2f},{y:.2f},{w:.2f}'
    f.add(circle(736, 448, 42, fill=SKY, stroke='none', sw=0), rect(712, 424, 48, 48, 11, fill='none', stroke=WHITE, sw=4.5), [circle(736 + a, 448 + a, 5.2, fill=WHITE, stroke='none', sw=0) for a in (-12, 0, 12)])
    return f


def 출처꼬리표():
    f = 앞.출처꼬리표()
    _글(f, '쿨러 매뉴얼', 설='사람이 읽었는지도 적는다')
    k = next(i for i, x in enumerate(f.items) if x.startswith('이것만 다시'))
    del f.items[k], f.styles[k]
    return f.lab('이것만 다시 뽑는다', '새 판에 새로 생긴 글은 처음처럼 뽑는다', 860, 414, 480, t=28, d=18, tc=BLUE)


def SOP구역():
    """둘째 구역의 번호도 다른 번호처럼 파란 동그라미에 흰 숫자로 둔다."""
    f = 앞.SOP구역()
    f.add(circle(44, 197, 20, fill=BLUE, stroke='none', sw=0))
    k = next(i for i, x in enumerate(f.items) if x.split('|')[0].strip() == '2')
    f.styles[k][3] = WHITE
    return f


def 결정표():
    """3회차 그 장과 같은 그림이다. 흐린 문장 하나에서 화살표 셋이 갈라지고, 물음마다 값 하나가 답을 채운다. 아래 시간 축에서 24시간까지는 옅고, 넘으면 진하다."""
    f = Fig('새_결정표.svg')
    칸 = ((0, 432, '어느 시간?', '연속 운전 시간이'), (450, 432, '얼마부터?', '24시간을 넘으면'), (900, 300, '그러면?', '감점'))
    f.add(선네모(340, 2, 520, 78, 20, NAVY, WHITE, 4)).lab('팬을 오래 돌렸으면 피한다', '', 600, 41, 500, t=30, mid=True)
    f.add(line(600, 82, 600, 108, stroke=NAVY, sw=4.5), line(216, 108, 1050, 108, stroke=NAVY, sw=4.5))
    for x, w, 물, 말 in 칸:
        c, 끝 = x + w / 2, 말 == '감점'
        f.add(화(c, 108, c, 142, NAVY, 4.5, 18), 판(x, 148, w, 132, NAVY if 끝 else PALE, 22))
        f.lab('', 물, c, 158, w, d=19, dc=옅은글 if 끝 else BLUE)
        f.lab(말, '팬 최대 운전에' if 끝 else '', c, 230 if 끝 else 226, w, t=28, d=19, tc=WHITE if 끝 else NAVY, dc=옅은글, mid=True)
    f.add(line(40, 388, 666, 388, stroke=GREY, sw=16), line(666, 388, 1160, 388, stroke=BLUE, sw=16), circle(666, 388, 20, fill=WHITE, stroke=BLUE, sw=7), circle(822, 388, 20, fill=NAVY, stroke=WHITE, sw=5))
    f.lab('24시간', '딱 24시간은 괜찮다', 666, 420, 300, t=24, d=17).lab('30시간', '감점', 822, 420, 160, t=24, d=17).lab('', '0', 40, 420, 60, d=17)
    return f


def 합쳐짐():
    return 앞.합쳐짐()


def 이름이다르면():
    f = 앞.이름이다르면()
    f.둔칸 = [(1100, 60)]      # 두 사람의 칸은 짝이다
    f.하늘 = (PALE, BLUE)      # 곁에 파란 체크가 있어 칸은 옅게 둔다
    return f


def SOP와결정표():
    """같은 조건을 두 번 본다. 고를 때는 회색, 하기 직전은 파랑이다."""
    f = 앞.SOP와결정표()
    f.둔칸 = True
    i = next(i for i, x in enumerate(f.body) if f'fill="{PALE}"' in x)
    f.body[i] = f.body[i].replace(PALE, LIGHT)
    return _글(f, '고를 때', tc=NAVY)


def 잣대와가정():
    f = 앞.잣대와가정()
    f.둔칸 = True
    옛 = 아이콘('coin', 58, 90, 62, BLUE, 1.9)      # 말은 원인데 달러 동전이었다
    assert 옛 in f.body
    f.body[f.body.index(옛)] = 아이콘('coins', 58, 90, 58, BLUE, 1.9)
    return f


def 노드속성관계():
    """세 물음의 답이 그림 그대로 나란히 있다. 더 물어볼 것이 뻗어 나가는 동그라미(노드), 동그라미에 달린 이름표(속성), 두 동그라미를 잇는 화살표(관계)."""
    f = Fig('새_노드속성관계.svg')
    f.add([line(x, 20, x, 490, stroke=GREY, sw=2.5) for x in (400, 800)])
    for x, 물, 답 in ((192, '더 물어볼 게 있나?', '노드'), (600, '설명하는 값인가?', '속성'), (1004, '둘을 잇는 말인가?', '관계')):
        f.lab(물, '', x, 8, 370, t=22).lab(답, '', x, 412, 300, t=40, tc=BLUE)
    원글(f, 58, 226, 56, '오일 // 쿨러', WHITE, NAVY, 19, 테=SKY)
    f.add(화(120, 226, 210, 226, BLUE, 7, 24), line(284, 298, 284, 334, stroke=SKY, sw=5), rect(200, 336, 168, 54, 14, fill=WHITE, stroke=SKY, sw=4, stroke_dasharray='10 8'))
    원글(f, 284, 226, 70, '유온 // 센서', t=22)
    f.lab('감시된다', '', 160, 162, 150, t=18, tc=BLUE).lab('측정 단위는?', '', 284, 363, 172, t=18, mid=True)
    f.add(circle(510, 220, 64, fill=WHITE, stroke=SKY, sw=5), line(570, 244, 598, 256, stroke=BLUE, sw=5), path('M 598,256 L 630,218 L 766,218 L 766,316 L 630,316 Z', fill=BLUE, stroke='none', sw=0), circle(624, 264, 8, fill=WHITE, stroke='none', sw=0))
    f.lab('쿨러 // 코어', '', 510, 220, 130, t=19, mid=True).lab('12개월', '교체 주기', 704, 266, 140, t=20, d=15, tc=WHITE, dc=옅은글, mid=True)
    원글(f, 890, 236, 60, '1호기', WHITE, NAVY, 20, 테=SKY)
    원글(f, 1122, 236, 60, '오일 // 쿨러', WHITE, NAVY, 19, 테=SKY)
    f.add(화(958, 236, 1054, 236, BLUE, 7, 24))
    f.lab('가진다', '', 1006, 176, 130, t=21, tc=BLUE)
    return f


def 검증():
    """들어오는 기록 넷과 그 결과가 한 줄씩 짝이고, 가운데 회색 띠가 모두 지나가는 검증이다."""
    f = 앞.검증()
    f.둔칸 = True
    return f


def 길쿼리():
    """쿼리 세 줄은 같은 크기다."""
    return _글(앞.길쿼리(), 'MATCH', t=19)


def 조치고르기():
    """위는 3회차 19장과 같다: 맨 위 옅은 줄이 시간이고, 고장 유형에서 조치로 화살표가 나간다. 아래는 고를 때 차례로 묻는 세 물음과 그 답이 적힌 곳."""
    f = Fig('새_조치고르기.svg')
    f.add(line(0, 20, 1170, 20, stroke=GREY, sw=5), head(1196, 20, 0, GREY, 22), circle(470, 20, 11, fill=NAVY, stroke='none', sw=0), line(470, 40, 470, 124, stroke=흐린선, sw=3, stroke_dasharray='8 7'))
    f.lab('', '고장 전', 150, 34, 160, d=17).lab('', '고장 뒤', 1000, 34, 160, d=17)
    for x, y, w, 아, 말, 뜻, 색 in ((0, 168, 250, 'calendar-event', '예방 조치', '미리 막는다', SKY), (850, 122, 350, 'bandage', '완화 조치', '증상만 줄인다', SKY), (850, 220, 350, 'tool', '근본 조치', '원인을 없앤다', BLUE)):
        f.add(rect(x + 1.5, y - 41, w - 3, 82, 18, fill=WHITE, stroke='#C9D3DF', sw=3), circle(x + 52, y, 31, fill=색, stroke='none', sw=0), 아이콘(아, x + 52, y, 36, WHITE, 2))
        f.lab(말, 뜻, x + 94, y, w - 96, t=22, d=17, al='l', tc=BLUE, mid=True)
    f.add(판(376, 130, 188, 76, NAVY, 16)).lab('고장 유형', '', 470, 168, 180, t=22, tc=WHITE, mid=True)
    f.add(화(372, 168, 258, 168, NAVY, 4.5, 18), line(566, 168, 616, 168, stroke=NAVY, sw=4.5), line(616, 122, 616, 220, stroke=NAVY, sw=4.5), 화(614, 122, 842, 122, NAVY, 4.5, 18), 화(614, 220, 842, 220, NAVY, 4.5, 18))
    f.lab('예방된다', '', 316, 120, 130, t=17).lab('완화된다', '', 728, 84, 180, t=17).lab('근본 해결된다', '', 728, 182, 210, t=17)
    f.add(면(0, 290, 1200, 221, LIGHT))
    for x, 물, 답 in ((200, '어떻게 하나?', 'SOP'), (600, '지금 해도 되나?', '결정표'), (1000, '무엇이 나은가?', '예상 득실')):
        f.lab(물, '', x, 356, 330, t=26, mid=True)
        알약(f, x, 440, 190, 58, 답, BLUE, WHITE, 21, r=16)
    f.add(화(376, 400, 424, 400, SKY, 5, 20), 화(776, 400, 824, 400, SKY, 5, 20))
    return f


def 규칙겹침():
    """모으는 감점은 말처럼 둘이다(3회차 34장)."""
    f = 앞.규칙겹침()
    f.하늘 = (WHITE, BLUE)
    옛 = 판(1008, 334, 88, 58, SKY, 10); 옛 = 옛 if isinstance(옛, list) else [옛]
    전 = len(f.body); f.body = [x for x in f.body if x not in 옛]; assert len(f.body) < 전
    k = [i for i, x in enumerate(f.items) if x.startswith('감점')][-1]
    del f.items[k], f.styles[k]
    return f


def 표와그래프():
    """셋째 표는 2회차 50장의 연결 테이블이다. 맞춰 잇는 코드 칸은 옅게 두고 답인 품번만 파랗다."""
    f = 앞.표와그래프()
    f.하늘 = ('#D0E6F9', BLUE)
    return _글(f, '짝', 제='연결')


def 빠진말():
    """두 줄의 이름이 같은 꼴이다: 매뉴얼 / 정기 점검표, LLM / 안전 조건 칸."""
    return _글(앞.빠진말(), '안전 // 조건 칸', 제='LLM', 설='안전 조건 칸', t=17, d=14)


FIGS = {k: v for k, v in globals().items() if callable(v) and getattr(v, '__module__', '') == __name__ and k in 이름들}
