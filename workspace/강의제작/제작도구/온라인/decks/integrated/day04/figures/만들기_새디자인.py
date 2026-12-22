"""통합반 4회차 이론의 새 모양 그림. 장마다 함수 하나(s05 …)이고, 돌려주는 것은 새꼴.Fig 하나다.

화면 자리(위 · 아래 · 왼쪽 · 오른쪽)는 확정 대본이 가리키는 자리와 같다. 값과 이름은 대본 · 매뉴얼 HM-8 · 4회차 랩의 것이다.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / 'tools/deck'))
from 새꼴 import *   # noqa: E402,F401,F403
from 새꼴 import Fig  # noqa: E402


def 표시(cx, cy, r=14, 꼴='check', fill=BLUE):
    return [circle(cx, cy, r, fill=fill, stroke='none', sw=0), 아이콘(꼴, cx, cy, r * 1.35, WHITE, 2.6)]


옅은색 = {NAVY: '#C9D3E0', BLUE: '#C9E3F8', SKY: '#DDF0FD', MUTED: '#DCE1E8', GREY: '#EDF0F4'}


def 화살(점, color=NAVY, sw=4, size=13):
    """옅게 시작해 짙어지는 화살표(5회차 교재와 같은 꼴). 아주 짧은 것은 굵기를 그대로 둔다."""
    if sum(math.dist(a, b) for a, b in zip(점, 점[1:])) >= 36:
        sw, size = max(sw, 4.8), max(size, 15)
    return '\n'.join(흐름선(점, sw=sw, color=color, 옅음=옅은색[color], size=size))


def 점노드(cx, cy, r, 꼴='있음'):
    """글자가 없는 작은 노드: 있음 = 흰 바탕에 하늘색 테 · 강조 = 파랑에 옅은 고리 · 흐림 = 회색."""
    if 꼴 == '흐림':
        return [노드(cx, cy, r, '흐림')]
    if 꼴 == '강조':
        return [circle(cx, cy, r + 6, fill='#CFE4F8', stroke='none', sw=0), circle(cx, cy, r, fill=BLUE, stroke='none', sw=0)]
    return [circle(cx, cy, r, fill=WHITE, stroke=SKY, sw=4.5)]


def 뜻원(cx, cy, r, 꼴, color=BLUE, 채움=False):
    """아이콘 하나가 드는 동그라미. 흰 바탕과 채운 것을 한 장에 섞어 쓴다(사용자 2026-12-23 「꼭 속이 하얀색일 필욘ㄴ없어 … 골고루」)."""
    return [circle(cx, cy, r + 8, stroke={BLUE: '#8DB9E2', MUTED: '#BCC5D0', NAVY: '#9FADC0'}[color], sw=2.2), circle(cx, cy, r, fill=color if 채움 else WHITE, stroke=color, sw=3.5), 아이콘(꼴, cx, cy, r * 1.3, WHITE if 채움 else color, 2.2)]


def 파란고리(cx, cy, r):
    """겹고리의 채운 꼴 — 파랑에 흰 글자."""
    return [circle(cx, cy, r + 7, fill='#C0E2FA', stroke='none', sw=0), circle(cx, cy, r + 1, fill=BLUE, stroke='none', sw=0)]


def s05():
    """위: 10시에 넣어 둔 50도는 10분 뒤에도 그대로인데 실제 유온은 54도다. 아래: 유온 태그만 적어 두면 시계열 저장소에서 지금 값을 읽는다."""
    f = Fig('새_05_그때읽는다.svg')
    x0, x1, y50, y54 = 300, 940, 180, 60
    f.lab('넣어 두면', '10분이 지나도 / 10시 값 그대로다', 0, 122, 220, t=20, al='l', mid=True)
    f.add(line(x0 - 16, 236, x1 + 16, 236, stroke=GREY, sw=2))
    f.add(path(f'M {x0},{y50} C {x0 + 210},{y50 - 6} {x1 - 250},{y54 + 16} {x1},{y54} L {x1},{y50} Z', stroke='none', sw=0, fill=PALE))
    f.add(line(x0, y50, x1, y50, stroke=MUTED, sw=3.5, stroke_dasharray='11 10'))
    f.add(path(f'M {x0},{y50} C {x0 + 210},{y50 - 6} {x1 - 250},{y54 + 16} {x1},{y54}', stroke=BLUE, sw=5))
    f.add([line(x, 231, x, 241, stroke=GREY, sw=2) for x in (x0, x1)])
    f.add([circle(x0, y50, 10, fill=NAVY, stroke=WHITE, sw=3), circle(x1, y50, 10, fill=MUTED, stroke=WHITE, sw=3), circle(x1, y54, 11, fill=BLUE, stroke=WHITE, sw=3)])
    f.lab('50 ℃', '2호기 유온', x0, 90, 170, t=22)
    f.lab('', '10시', x0, 246, 120).lab('', '10시 10분', x1, 246, 140)
    f.lab('54 ℃', '실제 유온', 966, y54 + 2, 234, t=32, al='l', tc=BLUE, mid=True)
    f.lab('50 ℃', '지식 그래프에 적힌 값', 966, y50 + 8, 234, t=32, al='l', tc=MUTED, mid=True)
    # 아래
    y = 384
    f.add(면(0, 296, 1200, 215))
    f.lab('그때 읽으면', '어디서 읽을지만 / 적어 둔다', 36, 403, 230, t=20, al='l', tc=BLUE, mid=True)
    f.add(면(286, 316, 296, 168, WHITE, 20), 변((350, y), (512, y), 47, 53, SKY, 4), 겹고리(350, y, 40), 파란고리(512, y, 46))
    f.lab('', '지식 그래프', 434, 460, 200, d=14, dc=BLUE, mid=True)
    f.lab('2호기', '', 350, y, 84, t=14, tc=BLUE, mid=True).lab('유온 // 태그', '', 512, y, 90, t=14, tc=WHITE, mid=True)
    f.add(화살([(596, y), (716, y)], BLUE, sw=4, size=14), 통(788, y - 8, 104, 104), 화살([(860, y), (944, y)], BLUE, sw=4, size=14))
    f.lab('시계열 저장소', '유온의 **원천**', 788, 434, 200, t=15)
    f.lab('54 ℃', '지금 유온', 966, y + 4, 224, t=32, al='l', tc=BLUE, mid=True)
    return f


def 단계그림(k, c, y):
    """일곱 단계의 그림(7 · 17 · 29장이 같이 쓴다). (c, y)는 가운데, 폭은 100쯤."""
    if k == 1:       # 고르기: 두 매뉴얼 가운데 하나에 표시
        return [*종이(c - 46, y - 48, 54, 72, 14), *글줄(c - 37, y - 26, 34, 3, 12), *종이(c - 12, y - 28, 54, 72, 14, edge=BLUE, sw=3),
                *글줄(c - 3, y - 4, 34, 3, 12, color=SKY), *표시(c + 40, y + 40)]
    if k == 2:       # 청킹: 글을 셋으로
        return [x for d in (-36, 0, 36) for x in (rect(c - 40, y + d - 13, 80, 26, 5, fill=WHITE, stroke=BLUE, sw=2.5), *글줄(c - 30, y + d - 6, 60, 2, 9, color=SKY, h=4))]
    if k == 3:       # 추출: LLM이 뽑은 줄
        return [*로봇(c, y - 8, 1.0), rect(c - 40, y + 28, 80, 20, 6, fill=BLUE, stroke='none', sw=0)]
    if k == 4:       # 개체 연결: 뽑은 줄과 이미 있는 노드
        n = (c + 26, y)
        return [변(n, (c + 40, y - 40), 18, 9, SKY), 변(n, (c + 42, y + 38), 18, 9, SKY), *점노드(*n, 18), 노드(c + 42, y - 40, 9), 노드(c + 44, y + 38, 9),
                rect(c - 50, y - 11, 40, 22, 6, fill=BLUE, stroke='none', sw=0), line(c - 8, y, c + 4, y, stroke=BLUE, sw=3, stroke_dasharray='4 5')]
    if k == 5:       # 검토: 사람이 본다
        return [*사람(c, y - 2, 1.15), *표시(c + 36, y + 36)]
    if k == 6:       # 적재: 그래프에 들어간 노드
        o = []
        for dx, dy in ((-40, -30), (40, -32), (-34, 36), (42, 30)):
            o += [변((c, y), (c + dx, y + dy), 18, 10, SKY), 노드(c + dx, y + dy, 11)]
        return [*o, *점노드(c, y, 18, '강조')]
    return [path(f'M {c - 44},{y - 40} h 88 a 14 14 0 0 1 14 14 v 42 a 14 14 0 0 1 -14 14 h -52 l -18 20 v -20 h -18 a 14 14 0 0 1 -14 -14 v -42 a 14 14 0 0 1 14 -14 Z', sw=3, fill=WHITE),
            아이콘('question-mark', c, y - 5, 44, BLUE, 2.4)]


def s07():
    """왼쪽 넓은 면이 이번 단원의 네 단계, 오른쪽이 두 번째 단원의 세 단계. 아래 파란 길은 고쳐진 부분만 처음부터 다시 도는 갱신."""
    f = Fig('새_07_일곱단계.svg')
    f.add(면(0, 24, 676, 336), 면(700, 24, 500, 336, LIGHT))
    f.lab('이번 단원', '', 22, 38, 200, t=14, al='l', tc=BLUE).lab('두 번째 단원', '', 722, 38, 200, t=14, al='l', tc=MUTED)
    cs = [85, 254, 423, 592, 783, 950, 1117]
    y = 156
    for a, b in zip(cs, cs[1:]):
        f.add(화살([(a + 58, y), (b - (66 if b == cs[-1] else 58), y)], NAVY))
    for k, c in enumerate(cs, 1):
        f.add(단계그림(k, c, y))
    for c, (k, (t, d)) in zip(cs, enumerate((('원천 고르기', '넣을 매뉴얼을 / 고른다'), ('청킹', '글을 / 나눈다'), ('추출', 'LLM이 / 조치를 뽑는다'), ('개체 연결', '이을 자리를 / 정한다'),
                                             ('검토', '꼭 볼 줄을 / 사람이 본다'), ('적재', '지식 그래프에 / 넣는다'), ('역량 질문', '답이 나오는지 / 확인한다')), 1)):
        f.lab(f'{k} {t}', d, c, 230, 166, t=16)
    f.add(흐름선(꺾은길((1117, 374), (1117, 428), (85, 428), (85, 372), r=24), sw=5.5, size=18))
    f.lab('', '**갱신**: 매뉴얼이 고쳐지면, 고쳐진 부분만 이 단계를 다시 거친다', 600, 446, 900, d=16)
    return f


# 9장: 글 속의 이름 열 개 — (글 전체 폭 700 안의 왼쪽 끝, 줄, 폭, 한꺼번에 보냈을 때 찾았나, 나눠 보냈을 때 찾았나)
이름들 = [(22, 0, 46, 1, 1), (96, 2, 56, 0, 1), (196, 1, 50, 1, 1), (262, 3, 60, 0, 1), (372, 0, 54, 0, 1),
         (444, 2, 48, 1, 1), (540, 1, 56, 0, 0), (606, 3, 46, 1, 1), (640, 0, 40, 0, 1), (30, 3, 52, 1, 1)]


def s09():
    """LLM 하나가 한 번에 읽는 폭(부채꼴)이 컨텍스트다. 위는 길게 보내 이름을 많이 놓치고, 아래는 짧게 나눠 보내 거의 두 배를 찾는다(연구도 길게 나눈 글과 짧게 나눈 글을 견줬다)."""
    f = Fig('새_09_나눠보내기.svg')
    X, 폭 = 230, 700

    def 글(x, y, a, b, k):
        """글 전체의 a~b(0~700) 구간을 x에서 시작하는 종이에 그린다. k = 3(위) · 4(아래)는 찾았나 칸."""
        w = 폭 / 4 - 15 if b - a < 폭 else 폭
        s = w / (b - a)
        f.add(rect(x, y, w, 92, 8, fill=WHITE, stroke=GREY, sw=2.5))
        자리 = [(q[0], q[1], q[2], q[k]) for q in 이름들 if a <= q[0] < b]
        for r in range(4):
            yy = y + 16 + r * 20
            막 = sorted((x + (p - a) * s, w0) for p, rr, w0, _ in 자리 if rr == r)
            cur, end = x + 14, x + w - 14
            for px, w0 in [*막, (end + 8, 0)]:
                if px - 8 - cur > 6:
                    f.add(rect(cur, yy - 2.5, px - 8 - cur, 5, 2.5, fill=GREY, stroke='none', sw=0))
                cur = px + w0 + 8
        for p, r, w0, ok in 자리:
            px, yy = x + (p - a) * s, y + 16 + r * 20
            f.add(rect(px, yy - 7, w0, 14, 7, fill=BLUE if ok else WHITE, stroke=BLUE if ok else MUTED, sw=2, stroke_dasharray=None if ok else '4 4'))

    f.lab('길게 // 보내면', '', 0, 156, 200, t=20, al='l', mid=True)
    f.add(poly([(558, 74), (602, 74), (X + 폭, 108), (X, 108)], fill=PALE), 로봇(580, 50, 0.85))
    글(X, 110, 0, 700, 3)
    f.add(path('M 942,112 h 10 v 88 h -10', stroke=NAVY, sw=3))
    f.lab('컨텍스트(Context)', 'LLM이 한 번에 읽는 글 / 길어질수록 놓치는 게 많다', 962, 156, 238, t=16, al='l', mid=True)
    f.add(rect(X, 220, 40, 14, 7, fill=BLUE, stroke=BLUE, sw=2), rect(X + 160, 220, 40, 14, 7, fill=WHITE, stroke=MUTED, sw=2, stroke_dasharray='4 4'))
    f.lab('', '찾은 이름', X + 46, 227, 98, al='l', mid=True).lab('', '놓친 이름', X + 206, 227, 98, al='l', mid=True)
    f.lab('짧게 나눠서 // 보내면', '', 0, 398, 200, t=20, al='l', tc=BLUE, mid=True)
    w = 폭 / 4 - 15
    for i in range(4):
        x = X + i * (w + 20)
        f.add(poly([(x + w / 2 - 20, 317), (x + w / 2 + 20, 317), (x + w, 350), (x, 350)], fill=PALE), 로봇(x + w / 2, 293, 0.85))
        글(x, 352, i * 175, (i + 1) * 175, 4)
    f.lab('청크(Chunk)', '나눠 놓은 글 한 조각', X + w / 2, 450, 190, t=14)
    f.lab('', '청크마다 뽑아 온 것을 나중에 한데 모은다', X + 440, 456, 460)
    f.lab('거의 두 배', '짧게 나눴을 때 찾아낸 / 사람 · 장소 이름의 수', 962, 398, 238, t=26, al='l', tc=BLUE, mid=True)
    return f


def s16():
    """왼쪽은 새로 만들 조치 · 고장 노드, 오른쪽 면은 이미 있는 오일 쿨러 세 개와 1~3호기. 가운데 점선이 이을 자리다. 맨 아래는 이름만으로 못 정하는 씰 키트."""
    f = Fig('새_16_개체연결.svg')
    f.add(면(690, 0, 510, 352))
    f.lab('새로 만들 노드', '', 0, 12, 240, t=14, al='l', tc=MUTED).lab('이미 있는 노드', '', 714, 12, 260, t=14, al='l', tc=BLUE)
    A, B = (92, 190), (356, 190)
    cool, eq = [(820, 104), (820, 200), (820, 296)], [(1080, 104), (1080, 200), (1080, 296)]
    f.add(변(A, B, 80, 88, BLUE, 4, stroke_dasharray='10 9'))
    for c, e in zip(cool, eq):
        f.add(변(c, e, 43, 43, SKY, 4), 변(B, c, 88, 51, BLUE, 4, stroke_dasharray='10 9'), 파란고리(*c, 36), 겹고리(*e, 36))
        f.lab('오일 // 쿨러', '', *c, 90, t=14, tc=WHITE, mid=True)
    for i, e in enumerate(eq, 1):
        f.lab(f'{i}호기', '', *e, 90, t=14, tc=BLUE, mid=True)
    f.add(노드(*A, 72, '새'), 노드(*B, 80, '새'))
    f.lab('쿨러 핀 // 세척', '조치', *A, 130, t=15, mid=True).lab('쿨러 냉각 // 성능 상실', '고장', *B, 150, t=15, mid=True)
    f.lab('', '오일 쿨러를 하나 더 만들어 이으면, / 2호기에서 찾아갈 때 나오지 않는다', 224, 292, 440, d=14)
    f.lab('', '**이을 자리**를 적어 둔다', 560, 66, 230, d=14)
    f.lab('', '식별자로 찾고, / 없으면 이름으로 찾는다', 556, 276, 240)
    y = 446
    f.add(면(0, 384, 1200, 127, LIGHT))
    f.lab('이름만으로 못 정할 때', '정기 점검표에 ‘씰 키트’라고만 적혀 있다', 36, y, 400, t=16, al='l', mid=True)
    f.add(변((470, y), (570, y - 26), 16, 16, MUTED, 3, stroke_dasharray='6 7'), 변((470, y), (570, y + 26), 16, 16, MUTED, 3, stroke_dasharray='6 7'),
          노드(470, y, 14, '새'), 점노드(572, y - 27, 12), 점노드(572, y + 27, 12))
    f.lab('', '보통 씰 키트', 592, y - 27, 170, al='l', mid=True).lab('', '고온형 씰 키트', 592, y + 27, 170, al='l', mid=True)
    f.add(화살([(780, y), (862, y)], NAVY, sw=3, size=12), 사람(922, y - 8, 1.0))
    f.lab('사람이 정한다', '검토할 때 보고 고른다', 974, y, 226, t=16, al='l', mid=True)
    return f


def s23():
    """왼쪽: 뽑아 온 242줄을 막대 하나씩으로. 파랑 53 = 꼭 봐야 하는 줄, 남색 5 = 무작위로 뽑은 줄, 회색 = 안 본 줄(58 + 184). 오른쪽: 몇 줄을 봤나와, 얼마나 틀렸는지에 따라 하는 일."""
    f = Fig('새_23_몇줄뽑아보기.svg')
    cols, rows, px, py = 22, 11, 31, 31
    뽑음 = {(6, 7), (10, 2), (13, 9), (17, 5), (20, 1)}
    n = {'꼭': 0, '무': 0, '안': 0}
    for i in range(cols):
        for j in range(rows):
            k = '꼭' if i * rows + j < 53 else '무' if (i, j) in 뽑음 else '안'
            n[k] += 1
            f.add(rect(i * px, 34 + j * py, 23, 13, 4, fill={'꼭': BLUE, '무': NAVY, '안': GREY}[k], stroke='none', sw=0))
    assert n == {'꼭': 53, '무': 5, '안': 184}, n
    for x, c, t in ((0, BLUE, '꼭 봐야 하는 줄'), (212, NAVY, '무작위로 뽑은 줄'), (440, GREY, '안 본 줄')):
        f.add(rect(x, 412, 23, 13, 4, fill=c, stroke='none', sw=0))
        f.lab('', t, x + 30, 418, 180, d=14, al='l', mid=True)
    f.lab('', '팬 최대 운전을 근본 조치라고 잘못 적은 줄은 코드가 못 찾는다', 0, 462, 720, d=15, al='l')
    f.lab('58줄', '매뉴얼 두 편에서 뽑은 242줄 가운데 / 사람이 본 줄은 네 줄에 한 줄쯤이다', 772, 22, 428, t=44, d=14, al='l')
    f.add(line(782, 214, 1200, 214, stroke=GREY, sw=2))
    f.lab('', '무작위로 뽑은 줄이', 772, 232, 420, d=14, al='l', dc=MUTED)
    f.add(뜻원(802, 314, 21, 'check', 채움=True), 뜻원(802, 404, 21, 'refresh', NAVY))
    f.lab('', '미리 정한 것보다 적게 틀렸으면', 838, 298, 360, d=14, al='l', dc=MUTED, mid=True).lab('나머지도 넣는다', '', 838, 329, 360, t=17, al='l', mid=True)
    f.lab('', '미리 정한 것보다 많이 틀렸으면', 838, 388, 360, d=14, al='l', dc=MUTED, mid=True).lab('지시를 고쳐 전부 다시 뽑는다', '', 838, 419, 362, t=17, al='l', mid=True)
    return f


def s27():
    """왼쪽은 새로 나온 3판, 가운데는 지식 그래프에 넣어 둔 2판. 절마다 비교하니 8.6절만 다르다. 2판 8.6절에서 온 완료 확인 기준 셋이 오른쪽에 파랗게 이어진다."""
    f = Fig('새_27_고쳐진절.svg')
    a, b = 0, 292
    for x in (a, b):
        f.add(종이(x + 2, 8, 236, 499, 26))
        for yy, n in ((98, 2), (134, 3), (178, 1), (408, 3), (456, 2)):
            f.add(글줄(x + 24, yy, 190, n, 13))
        f.add(rect(x + 3.2, 196, 233.6, 190, 0, fill=PALE, stroke='none', sw=0))
    f.add(line(246, 291, 286, 291, stroke=BLUE, sw=3), circle(266, 291, 19, fill=WHITE, stroke=BLUE, sw=3), 아이콘('equal-not', 266, 291, 25, BLUE, 2.2))
    ys, gy = (72, 154, 236), (336, 418)
    for y in ys:
        f.add(path(f'M 532,291 C 640,291 610,{y} 704,{y}', stroke=BLUE, sw=4))
        f.add(변((728, y), (850, y), 20, 20, SKY, 4), 점노드(728, y, 17, '강조'), 점노드(850, y, 17))
    for y in gy:
        f.add(변((728, y), (850, y), 20, 20, GREY, 4), 점노드(728, y, 18, '흐림'), 점노드(850, y, 18, '흐림'))
    f.lab('3판', '새로 나온 매뉴얼', a + 16, 18, 190, t=17, al='l', tc=BLUE).lab('2판', '이미 넣어 둔 매뉴얼', b + 16, 18, 220, t=17, al='l')
    f.lab('8.6절', '15분 동안 / 유온 55 ℃ 아래 / 경보 꺼짐 / **냉각 효율이 안 떨어짐**', a + 14, 214, 222, t=16, d=14, al='l', dc=NAVY)
    f.lab('8.6절', '15분 동안 / 유온 55 ℃ 아래 / 경보 꺼짐', b + 14, 214, 216, t=16, d=14, al='l', dc=NAVY)
    f.lab('', '완료 확인 기준', 728, 14, 170).lab('', '조치', 850, 14, 90)
    for y, t in zip(ys, ('팬 최대 운전', '팬 최대 운전과 부하 80 %', '부하 70 %와 야간 핀 세척')):
        f.lab(t, '', 878, y, 320, t=15, al='l', mid=True)
    for y, t in zip(gy, ('쿨러 핀 세척', '캐비닛 환기 보강')):
        f.lab('', t, 878, y, 320, d=15, al='l', dc=MUTED, mid=True)
    f.lab('', '출처가 **쿨러 매뉴얼 2판 8.6절**인 지식만 찾는다', 900, 464, 560, d=16)
    return f


def 말풍선(x, y, w, h, 꼬리, stroke=NAVY, sw=3, r=18, fill=WHITE):
    """꼬리 = (밑변 x, 끝 x, 끝 y) — 아래로 내린 꼬리. None 이면 꼬리가 없다."""
    if not 꼬리:
        return [rect(x, y, w, h, r, fill=fill, stroke=stroke, sw=sw)]
    b, tx, ty = 꼬리
    return [path(f'M {x + r},{y} H {x + w - r} A {r} {r} 0 0 1 {x + w},{y + r} V {y + h - r} A {r} {r} 0 0 1 {x + w - r},{y + h} H {b + 14} L {tx},{ty} L {b - 14},{y + h} '
                 f'H {x + r} A {r} {r} 0 0 1 {x},{y + h - r} V {y + r} A {r} {r} 0 0 1 {x + r},{y} Z', stroke=stroke, sw=sw, fill=fill)]


def 알약(x, y, w, h, fill=BLUE, stroke='none', sw=0, r=None, **kw):
    return rect(x, y, w, h, h / 2 if r is None else r, fill=fill, stroke=stroke, sw=sw, **kw)


def s06():
    """왼쪽: 설비 대장의 열마다 설비 노드의 속성을 짝지으면 코드가 넣는다. 오른쪽: 정기 점검표의 문장은 LLM이 읽고 뜻을 알아야 안전 조건이 된다."""
    f = Fig('새_06_표와글.svg')
    f.add(line(600, 20, 600, 492, stroke=GREY, sw=2))
    f.lab('설비 대장', '**정형 데이터**(Structured Data)', 0, 14, 520, t=19, d=14, al='l')
    f.add(rect(0, 94, 540, 44, 8, fill=PALE, stroke='none', sw=0), [line(0, y, 540, y, stroke=GREY, sw=2) for y in (186, 234)])
    for x, r in ((118, ('설비 코드', 'HYD-01', 'HYD-02')), (422, ('설치일', '2019-04-22', '2019-04-22'))):
        f.lab(r[0], '', x, 116, 200, t=14, mid=True).lab('', r[1], x, 162, 200, d=14, mid=True).lab('', r[2], x, 210, 200, d=14, mid=True)
        f.add(화살([(x, 246), (x, 308)], BLUE, sw=4, size=14))
    f.add(line(196, 340, 344, 340, stroke=SKY, sw=4), 알약(34, 316, 168, 48), 알약(338, 316, 168, 48), 겹고리(270, 340, 33))
    f.lab('설비 코드', '', 118, 340, 150, t=15, tc=WHITE, mid=True).lab('설치일', '', 422, 340, 150, t=15, tc=WHITE, mid=True).lab('설비', '', 270, 340, 66, t=14, tc=BLUE, mid=True)
    f.lab('열마다 속성을 짝지으면 코드가 넣는다', '이렇게 짝을 짓는 일이 **매핑**(Mapping)', 270, 404, 540, t=17, d=14)
    f.lab('정기 점검표', '**비정형 데이터**(Unstructured Data)', 650, 14, 520, t=19, d=14, al='l')
    f.add(종이(661, 94, 538, 146, 22), 글줄(690, 114, 450, 1), rect(684, 130, 492, 66, 6, fill=PALE, stroke='none', sw=0), 글줄(690, 212, 310, 1))
    f.lab('', '“압력계 PS1이 0 bar인지 확인한 뒤에만 / 배관을 연다.”', 930, 163, 470, d=15, mid=True)
    f.add(화살([(780, 250), (780, 284)], BLUE, sw=4, size=14), 로봇(780, 342, 0.95), 화살([(832, 340), (914, 340)], BLUE, sw=4, size=14), 알약(926, 316, 180, 48))
    f.lab('안전 조건', '', 1016, 340, 160, t=15, tc=WHITE, mid=True)
    f.lab('읽고 뜻을 알아야 옮길 수 있다', '문장 어디에도 ‘안전 조건’이라는 말은 없다', 930, 404, 540, t=17, d=14)
    return f


def 핀(x, y, w, h, 휨=False):
    """오일 쿨러의 얇은 핀(세로 줄). 휨이면 가운데가 밀려 휘었다."""
    o = [line(x, y, x + w, y, sw=4), line(x, y + h, x + w, y + h, sw=4)]
    for i in range(10):
        px = x + 10 + i * (w - 20) / 9
        b = (34 - i * 3.4) if 휨 else 0
        o.append(path(f'M {px},{y} C {px},{y + h * .3} {px + b},{y + h * .3} {px + b},{y + h / 2} C {px + b},{y + h * .7} {px},{y + h * .7} {px},{y + h}', stroke=NAVY, sw=3))
    return o


def s08():
    """왼쪽 두 매뉴얼: 1판(옛날) 앞에 2판(지금, 사용 중). 오른쪽 위는 1판의 말대로 고압수를 쏘면 핀이 휘는 그림, 아래 면은 2판의 말."""
    f = Fig('새_08_판본.svg')
    f.add(면(430, 262, 770, 249))
    f.add(종이(6, 10, 210, 270, 24, fill=LIGHT, 귀=WHITE), 글줄(30, 104, 160, 3, 15))
    f.add(종이(110, 150, 240, 340, 28, edge=BLUE, sw=3.5), 글줄(138, 256, 184, 5, 17, color=SKY), 알약(138, 420, 124, 40))
    f.lab('1판', '옛날 매뉴얼', 20, 26, 170, t=18, al='l', tc=MUTED).lab('2판', '지금 쓰는 매뉴얼', 128, 172, 200, t=20, al='l', tc=BLUE)
    f.lab('사용 중', '', 200, 440, 120, t=14, tc=WHITE, mid=True).lab('', '문서 목록에 적힌 상태', 128, 402, 200, al='l', dc=MUTED, mid=True)
    f.add(화살([(228, 110), (438, 110)], MUTED, sw=3.5, size=13), 화살([(362, 386), (456, 386)], BLUE, sw=4, size=14))
    f.lab('“압축공기나 // 고압수로 … 세척한다.”', '1판에 적힌 말', 456, 110, 330, t=18, d=14, al='l', mid=True, tc=MUTED)
    f.lab('“고압수는 // 쓰지 않는다.”', '2판에 적힌 말', 474, 386, 330, t=20, d=14, al='l', mid=True, tc=BLUE)
    f.add([화살([(826, y), (926, y)], SKY, sw=9, size=24) for y in (78, 110, 142)], 핀(950, 40, 220, 140, True))
    f.lab('', '센 물줄기에 핀이 휠 수 있다', 1060, 192, 274, d=14)
    f.add([line(846 + d, y, 868 + d, y, stroke=SKY, sw=3.5) for y in (358, 386, 414) for d in (0, 34, 68)], 핀(950, 316, 220, 140))
    f.lab('', '압축공기로 씻는다', 1060, 466, 230, d=14)
    return f


def s10():
    """왼쪽: 조치마다 자르면 승인하는 사람이 다른 청크로 떨어진다. 오른쪽 면: 절째로 두면 LLM이 한 청크에서 다 읽는다."""
    f = Fig('새_10_같이읽을말.svg')
    f.add(면(610, 0, 590, 511))
    f.lab('조치마다 나누면', '', 0, 14, 300, t=19, al='l').lab('절마다 나누면', '', 627, 14, 300, t=19, al='l', tc=BLUE)
    글 = (('8.7절 근본 조치', '승인은 설비보전팀장이 한다'), ('쿨러 핀 세척', '설비를 정지하고 / 압축공기로 핀을 씻는다'), ('캐비닛 환기 보강', ''))
    f.add(poly([(436, 238), (436, 272), (342, 308), (342, 200)], fill=PALE))
    for (t, d), (y, h), 옅 in zip(글, ((76, 82), (200, 108), (350, 58)), (True, False, True)):
        f.add(종이(1.5, y, 338, h, 18, edge=GREY, fill=LIGHT, 귀=WHITE) if y == 76 else rect(1.5, y, 338, h, 0, fill=LIGHT if 옅 else WHITE, stroke=GREY if 옅 else NAVY, sw=2.5 if 옅 else 3))
        f.lab(t, d, 14, y + h / 2, 318, t=15, d=14, al='l', tc=MUTED if 옅 else None, mid=True)
    for y in (179, 329):
        f.add(line(36, y, 340, y, stroke=MUTED, sw=2.5, stroke_dasharray='8 8'), 아이콘('scissors', 14, y, 26, MUTED, 1.8))
    f.add(로봇(476, 250, 1.0))
    f.lab('승인하는 사람?', '이 청크만 봐서는 / 알 수 없다', 476, 298, 210, t=16, d=14)
    f.lab('', '승인하는 사람이 다른 청크로 넘어갔다', 0, 440, 470, d=14, al='l')
    f.add(poly([(1068, 226), (1068, 262), (970, 408), (970, 76)], fill=WHITE), 종이(636, 76, 334, 332, 26, edge=BLUE, sw=3.5))
    for (t, d), y in zip(글, (118, 254, 370)):
        f.lab(t, d, 650, y, 310, t=15, d=14, al='l', mid=True)
    f.add([line(660, y, 946, y, stroke=GREY, sw=2) for y in (176, 332)])
    f.add(로봇(1106, 242, 1.0))
    f.lab('설비보전팀장', '승인하는 사람', 1106, 312, 186, t=17, d=14, tc=BLUE)
    f.lab('', '절 제목이 나올 때마다 나누라고 코드에 적어 둔다', 627, 440, 540, d=14, al='l')
    return f


def s11():
    """맨 위: 8.7절만 보내면 모른다. 가운데: 목차를 같이 보내 어느 절이 더 필요한지 묻는다. 맨 아래 면: 코드가 8.4절을 꺼내 붙인다."""
    f = Fig('새_11_다른절.svg')
    f.add(면(0, 338, 1200, 173))

    def 쪽지(y, h, t, d, edge=GREY, 색=None):
        f.add(종이(262, y, 286, h, 16, edge=edge, sw=3) if y != 424 else rect(262, y, 286, h, 0, fill=WHITE, stroke=edge, sw=3))
        f.lab(t, d, 276, y + h / 2, 262, t=15, d=14, al='l', tc=색, mid=True)

    f.lab('8.7절만 // 보내면', '', 0, 62, 230, t=19, al='l', mid=True)
    쪽지(26, 72, '8.7절', '쿨러 핀 세척')
    f.add(화살([(562, 62), (606, 62)], NAVY, sw=3.5, size=12), 로봇(660, 66, 0.95), 화살([(712, 62), (756, 62)], NAVY, sw=3.5, size=12))
    f.lab('어떤 고장인지, 어디서 생기는지 모른다', '8.7절에는 적혀 있지 않다', 768, 62, 432, t=16, d=14, al='l', tc=MUTED, mid=True)
    f.lab('먼저 // 물어본다', '', 0, 222, 230, t=19, al='l', mid=True)
    쪽지(140, 48, '8.7절', '')
    f.add(종이(262, 198, 286, 116, 20, sw=3), rect(270, 242, 270, 36, 5, fill=PALE, stroke='none', sw=0), 글줄(284, 288, 220, 2, 12))
    f.lab('', '8.4절 쿨러 냉각 성능 상실', 276, 260, 262, d=13, al='l', dc=BLUE, mid=True)
    f.lab('', '매뉴얼 목차', 276, 222, 200, d=13, al='l', dc=MUTED, mid=True)
    f.add(화살([(562, 222), (606, 222)], NAVY, sw=3.5, size=12), 로봇(660, 226, 0.95), 화살([(712, 222), (756, 222)], NAVY, sw=3.5, size=12))
    f.lab('“8.4절을 더 봐야 한다”', '목차에 있는 제목을 보고 LLM이 고른다', 768, 222, 432, t=17, d=14, al='l', mid=True)
    f.lab('붙여 둔다', '', 30, 424, 200, t=19, al='l', tc=BLUE, mid=True)
    쪽지(360, 64, '8.7절', '쿨러 핀 세척', BLUE)
    쪽지(424, 64, '8.4절', '쿨러 냉각 성능 상실', BLUE, BLUE)
    f.add(circle(548, 424, 25, fill=BLUE, stroke=WHITE, sw=3), 아이콘('settings', 548, 424, 32, WHITE, 1.9), 화살([(586, 424), (756, 424)], BLUE, sw=4, size=13))
    f.lab('', '코드', 671, 400, 80, d=14, dc=BLUE, mid=True)
    f.lab('LLM에게 보낼 글이 준비됐다', '8.4절을 꺼내 붙이는 일은 코드가 한다', 768, 424, 420, t=18, d=14, al='l', tc=BLUE, mid=True)
    return f


def s12():
    """왼쪽: 지난번 SOP 표에서 정해 둔 항목, 맨 위가 적용 대상. 오른쪽 위: 이름만 주면 설비인지 고장인지 모른다. 오른쪽 아래 면: 뜻까지 적어 주면 고장 이름을 적는다."""
    f = Fig('새_12_뜻까지.svg')
    f.add(종이(2, 4, 266, 503, 26), rect(20, 66, 230, 46, 8, fill=PALE, stroke='none', sw=0))
    f.lab('뽑을 항목', '', 16, 18, 200, t=15, al='l', tc=MUTED)
    f.lab('적용 대상', '', 30, 89, 210, t=16, al='l', tc=BLUE, mid=True)
    for i, t in enumerate(('없애는 원인', '작업 전제 조건', '안전 조건', '금지 사항', '수행 단계', '담당 역할')):
        f.lab('', t, 30, 146 + i * 58, 210, d=15, al='l', mid=True)
        if i:
            f.add(line(38, 117 + i * 58, 232, 117 + i * 58, stroke=GREY, sw=1.5))
    f.lab('이름만 알려 주면', '', 332, 14, 320, t=19, al='l')
    f.add(알약(342, 98, 170, 56, WHITE, GREY, 3, 10), 화살([(526, 126), (580, 126)], NAVY, sw=3.5, size=12), 로봇(640, 130, 1.0))
    f.lab('적용 대상', '', 427, 126, 160, t=16, mid=True)
    f.add([ellipse(826, y, 118, 38, fill=LIGHT, stroke='none', sw=0) for y in (74, 172)], [circle(x, y, r, fill=LIGHT, stroke='none', sw=0) for x, y, r in ((694, 104, 7), (706, 92, 5), (694, 150, 7), (706, 160, 5))])
    f.lab('설비를 적으라고?', '', 826, 74, 210, t=15, tc=MUTED, mid=True).lab('고장을 적으라고?', '', 826, 172, 210, t=15, tc=MUTED, mid=True)
    f.add(면(318, 238, 882, 273))
    f.lab('뜻까지 적어 주면', '', 340, 256, 320, t=19, al='l', tc=BLUE)
    f.add(rect(350, 330, 430, 60, 10, fill=WHITE, stroke=BLUE, sw=3), path('M 360,330 H 512 V 390 H 360 A 10 10 0 0 1 350,380 V 340 A 10 10 0 0 1 360,330 Z', stroke='none', sw=0, fill=BLUE))
    f.lab('적용 대상', '', 431, 360, 150, t=16, tc=WHITE, mid=True).lab('이 조치가 다루는 고장', '', 646, 360, 260, t=15, mid=True)
    f.add(화살([(794, 360), (842, 360)], BLUE, sw=4, size=13), 로봇(900, 364, 1.0), 화살([(952, 360), (1000, 360)], BLUE, sw=4, size=13))
    f.lab('고장 이름을 // 적는다', '', 1010, 360, 184, t=16, al='l', mid=True)
    f.lab('', '이렇게 적어 준 글이 **지시**(Instructions)이고, 청크를 보낼 때마다 똑같이 붙인다', 340, 436, 840, d=15, al='l')
    return f


def s13():
    """왼쪽: 문장으로 온 답 — 코드는 가려내지 못한다. 오른쪽 면: 항목 · 답 · 근거 문장의 칸, 맨 아래 줄은 매뉴얼에 없음."""
    f = Fig('새_13_칸에맞춰.svg')
    f.lab('문장으로 받으면', '코드는 어디까지가 안전 조건인지 / 가려내지 못한다', 0, 14, 400, t=19, d=14, al='l')
    f.add(말풍선(1.5, 134, 372, 206, (68, 56, 376)), 로봇(56, 424, 1.0))
    f.lab('', '쿨러 핀을 세척할 때는 먼저 / 설비를 멈추고 현장 제어로 / 바꾼 다음 잠금을 거세요. / 고압수는 쓰면 안 됩니다.', 188, 237, 360, d=15, mid=True)
    f.add(면(420, 0, 780, 511))
    f.lab('정해 둔 칸에 받으면', '', 438, 14, 360, t=19, al='l', tc=BLUE)
    f.add(rect(448, 72, 724, 414, 14, fill=WHITE, stroke='none', sw=0))
    x1, x2, x3 = 462, 622, 826
    f.lab('', '답', x2, 80, 190, al='l', dc=MUTED).lab('', '근거 문장', x3, 80, 340, al='l', dc=MUTED)
    rows = (('조치 이름', '쿨러 핀 세척', '“쿨러 핀 세척”', 56), ('안전 조건', '설비를 멈추고 / 현장 제어로 바꿔 / 잠금을 건다', '“설비를 정지하고 / 현장 패널에서 LOCAL로 전환한 뒤 / 잠금(LOTO)을 건다.”', 102),
            ('금지 사항', '고압수를 / 쓰지 않는다', '“고압수는 쓰지 않는다.”', 76), ('작업 전제 조건', '매뉴얼에 없음', '', 76))
    y = 114
    for i, (a, b, c, h) in enumerate(rows):
        f.add(line(464, y, 1156, y, stroke=GREY, sw=2))
        f.lab(a, '', x1, y + h / 2, 152, t=14, al='l', mid=True)
        if i == 3:
            f.add(rect(x2 + 2, y + 16, 178, 44, 8, fill=LIGHT, stroke=MUTED, sw=2, stroke_dasharray='7 6'))
            f.lab(b, '', x2 + 91, y + 38, 176, t=14, mid=True)
            f.add(line(x3 + 12, y + 38, x3 + 34, y + 38, stroke=GREY, sw=3), line(464, y + h, 1156, y + h, stroke=GREY, sw=2))
            f.lab('', '보내 준 글에서 답을 못 찾으면 ‘매뉴얼에 없음’이라고 적게 한다', x1, 455, 690, d=14, al='l', dc=MUTED, mid=True)
        else:
            f.lab('', b, x2, y + h / 2, 196, d=14, al='l', mid=True).lab('', c, x3, y + h / 2, 344, d=13, al='l', dc=BLUE, mid=True)
        y += h
    return f


def s14():
    """맨 위: 적용 대상 칸의 답안지와 LLM의 답이 다르다. 파란 테두리 안: 답이 적힌 글을 보냈나, 무엇을 적을지 분명히 썼나. 맨 아래: 지시에 더한 한 줄."""
    f = Fig('새_14_이유찾기.svg')
    f.add(알약(0, 26, 160, 50, LIGHT, r=10))
    f.lab('적용 대상', '', 80, 51, 150, t=16, mid=True)
    f.add(종이(198, 4, 360, 94, 20, sw=3), poly([(686, 40), (670, 51), (686, 62)], fill=LIGHT), 면(684, 4, 400, 94, LIGHT, 18))
    f.lab('쿨러 냉각 성능 상실', '답안지에 적힌 고장 이름', 216, 51, 330, t=20, d=14, al='l', mid=True)
    f.add(뜻원(614, 51, 24, 'equal-not'))
    f.lab('쿨러 핀 오염', 'LLM이 적은 답은 고장이 난 원인', 700, 51, 400, t=20, d=14, al='l', mid=True)
    f.lab('', '이 칸만 고쳐 놓으면 다음 매뉴얼에서도 또 원인을 적을 수 있다', 600, 114, 800, d=14, dc=MUTED)
    f.add(rect(2, 166, 1196, 212, 26, fill=WHITE, stroke=BLUE, sw=3.5), line(600, 192, 600, 352, stroke=GREY, sw=2))
    for x, k, t, i, c, d in ((30, 1, '답이 적힌 글을 보냈나?', 'check', BLUE, '8.4절도 보냈으니 문제가 없다'), (630, 2, '무엇을 적을지 분명히 써 줬나?', 'x', NAVY, '원인을 적지 말라는 말이 없었다')):
        f.add(겹고리(x + 28, 232, 24), 표시(x + 28, 310, 19, i, c))
        f.lab(str(k), '', x + 28, 232, 40, t=17, tc=BLUE, mid=True)
        f.lab(t, '', x + 68, 232, 470, t=19, al='l', mid=True).lab('', d, x + 68, 310, 460, d=16, al='l', mid=True)
    f.add(면(0, 404, 1200, 107), 아이콘('plus', 52, 457, 34, BLUE, 2.6))
    f.lab('적용 대상에는 고장 이름만 적고, 원인은 ‘없애는 원인’ 칸에 적는다', '지시에 한 줄을 더하고 다시 뽑아서, 맞았던 칸도 여전히 맞는지 본다', 86, 457, 1090, t=18, d=14, al='l', mid=True)
    return f


def s15():
    """왼쪽: 말만 다르면 둔다. 가운데 면: 안전에 관한 줄이 빠졌거나 같은 잘못이 되풀이되면 지시를 고친다. 오른쪽: 어쩌다 한 칸은 검토할 때 그 칸만."""
    f = Fig('새_15_꼭고칠것.svg')
    f.add(면(392, 0, 416, 511))
    for x, t, d, c in ((180, '말만 다르다', '뜻은 같다', None), (600, '꼭 고쳐야 한다', '안전 조건 · 금지 사항이 빠졌거나 / 같은 잘못이 여러 번 나온다', BLUE), (1020, '어쩌다 한 칸', '비었거나, 안 적어도 될 말을 / 조금 더 적었다', None)):
        f.lab(t, d, x, 22, 380, t=20, d=14, tc=c)
    # 왼쪽
    f.add(rect(70, 160, 220, 56, 10, fill=WHITE, stroke=GREY, sw=3), rect(70, 268, 220, 56, 10, fill=WHITE, stroke=GREY, sw=3), 아이콘('equal', 180, 242, 34, MUTED, 2.4))
    f.lab('재가동 뒤', '', 180, 188, 200, t=16, mid=True).lab('재가동 후', '', 180, 296, 200, t=16, mid=True)
    f.lab('', '답안지', 294, 188, 90, al='l', dc=MUTED, mid=True).lab('', 'LLM', 294, 296, 90, al='l', dc=MUTED, mid=True)
    # 가운데
    for i in range(4):
        y = 156 + i * 48
        if i == 1:
            f.add(rect(470, y, 260, 36, 8, fill=WHITE, stroke=BLUE, sw=3, stroke_dasharray='9 7'))
            f.lab('안전 조건이 없다', '', 600, y + 18, 240, t=14, tc=BLUE, mid=True)
        else:
            f.add(rect(470, y, 260, 36, 8, fill=WHITE, stroke='none', sw=0), 글줄(488, y + 16, 200 - i * 24, 1))
    # 오른쪽
    for r in range(4):
        for c in range(3):
            빔 = (r, c) == (2, 1)
            f.add(rect(900 + c * 82, 156 + r * 48, 72, 36, 7, fill=WHITE if 빔 else LIGHT, stroke=MUTED if 빔 else 'none', sw=2.5 if 빔 else 0, stroke_dasharray='6 6' if 빔 else None))
    for x, t, d, c in ((180, '그대로 둔다', '', MUTED), (600, '지시를 고친다', '한 줄만 빠져도 왜 빠졌는지 찾는다', BLUE), (1020, '그 칸만 바로잡는다', '나중에 사람이 검토할 때', None)):
        f.add(화살([(x, 356), (x, 392)], BLUE if c == BLUE else GREY if c else NAVY, sw=4, size=14))
        f.lab(t, d, x, 404, 380, t=22, d=14, tc=c)
    return f


def s17():
    """왼쪽부터 네 단계의 그림과 한 일, 오른쪽 면에 그 결과로 쌓인 지식 후보. 아래 한 줄은 다음 단원에서 할 일."""
    f = Fig('새_17_정리.svg')
    cs = (98, 302, 506, 710)
    for k, (c, t, d) in enumerate(zip(cs, ('원천 고르기', '청킹', '추출', '개체 연결'), ('질문에 답이 있고 / 지금 쓰는 판본만', '절마다 나누고 / 필요한 절을 붙인다', '뜻까지 적은 지시로 / 정해 둔 칸에 받는다', '이미 있는 노드를 / 찾아 둔다')), 1):
        f.add(단계그림(k, c, 142))
        f.lab(f'{k} {t}', d, c, 236, 204, t=17, d=14)
        f.add(화살([(c + 72, 142), (c + (132 if k < 4 else 122), 142)], NAVY if k < 4 else BLUE, sw=3.5, size=12))
    f.add(면(850, 0, 350, 400))
    for i, (x, y) in enumerate(((912, 70), (934, 92), (920, 114), (942, 136), (926, 158))):
        f.add(rect(x, y, 200, 34, 8, fill=WHITE, stroke=BLUE, sw=3), 글줄(x + 16, y + 15, 150 - 22 * (i % 3), 1, color=SKY))
    f.lab('지식 후보', '뽑아 놓고 / 아직 검토하지 않은 것', 1025, 240, 320, t=26, d=15, tc=BLUE)
    f.lab('', '다음 단원: **검토** → **적재** → **역량 질문**, 그리고 매뉴얼이 고쳐지면 **갱신**', 600, 446, 1100, d=16)
    return f


# ── 이론 2편 ─────────────────────────────────────────────────────────────
def s19():
    """위: LLM이 뽑아 온 안전 조건과 정기 점검표의 말을 아래위로 맞대니 가운데 말이 빠져 있다. 아래: 잠금만 걸고 열면 배관 안에 압력이 남아 있다."""
    f = Fig('새_19_환각.svg')
    x1, x2, x3 = 104, 456, 846
    f.add(로봇(44, 84, 0.95), rect(x2, 54, 330, 60, 12, fill=WHITE, stroke=MUTED, sw=3, stroke_dasharray='9 8'))
    f.lab('', 'LLM이 뽑아 온 안전 조건', x1, 14, 400, d=14, al='l', dc=MUTED)
    f.lab('잠금이 걸린 상태에서', '', x1, 84, 330, t=20, al='l', mid=True).lab('배관을 연다', '', x3, 84, 300, t=20, al='l', mid=True)
    f.add(종이(16, 172, 56, 74, 16, edge=NAVY, sw=3), 글줄(26, 196, 36, 3, 13), 알약(x2, 176, 330, 72, BLUE, r=14), 화살([(x2 + 165, 170), (x2 + 165, 124)], BLUE, sw=4, size=14))
    f.lab('', '정기 점검표의 내용', x1, 142, 300, d=14, al='l', dc=MUTED)
    f.lab('잠금을 건 뒤에도', '', x1, 212, 330, t=20, al='l', mid=True).lab('남은 압력을 다 뺐는지 // 확인하기 전에는', '', x2 + 165, 212, 320, t=17, tc=WHITE, mid=True)
    f.lab('배관을 열지 않는다', '', x3, 212, 330, t=20, al='l', mid=True)
    f.lab('', '이 말이 빠졌다', x2 + 180, 147, 200, d=14, al='l', dc=BLUE, mid=True)
    # 배관
    f.add(면(0, 296, 1200, 215, LIGHT))
    f.add(rect(300, 408, 600, 74, 6, fill=PALE, sw=3.5), rect(586, 396, 28, 98, 5, fill=WHITE, sw=3.5))
    for x in (340, 408, 476, 544, 656, 724, 792, 860):
        f.add(화살([(x, 442), (x, 416)], BLUE, sw=4, size=12), 화살([(x, 448), (x, 474)], BLUE, sw=4, size=12))
    f.add(line(760, 408, 760, 386, sw=5), circle(760, 354, 34, fill=WHITE, sw=3.5), line(760, 358, 778, 336, stroke=BLUE, sw=5), [line(760 + 26 * math.cos(math.radians(a)), 354 + 26 * math.sin(math.radians(a)), 760 + 21 * math.cos(math.radians(a)), 354 + 21 * math.sin(math.radians(a)), sw=2.5) for a in (-160, -120, -90, -60, -20)])
    f.add(path('M 394,346 v -10 a 18 18 0 0 1 36 0 v 10', sw=5), rect(382, 346, 60, 46, 8, fill=SKY, sw=3.5), circle(412, 366, 6, fill=NAVY, sw=1))
    f.lab('잠금은 걸려 있다', '', 458, 358, 220, t=16, al='l', mid=True).lab('압력은 남아 있다', '', 812, 358, 230, t=16, al='l', tc=BLUE, mid=True)
    return f


def s20():
    """세 줄: ① 근거 문장이 매뉴얼에 있나 ② 숫자와 단위가 같나 ③ ‘않는다’가 한쪽에만 있나. 가운데 칸이 매뉴얼, 오른쪽 칸이 LLM이 뽑아 온 줄."""
    f = Fig('새_20_전부비교.svg')
    m, o = 620, 1010
    f.add(면(850, 0, 350, 426))
    f.lab('', '코드가 확인하는 세 가지', 0, 24, 380, d=15, al='l', dc=MUTED, mid=True).lab('매뉴얼', '', m, 24, 200, t=15, mid=True).lab('LLM이 뽑아 온 줄', '', 1025, 24, 260, t=15, mid=True)
    ys = (110, 236, 362)
    for i, (y, t) in enumerate(zip(ys, ('근거 문장이 // 매뉴얼에 정말 있나', '숫자와 단위가 같나', '‘않는다’가 한쪽에만 있나')), 1):
        f.add(circle(24, y, 22, fill=BLUE, stroke='none', sw=0), 뜻원(850, y, 23, 'search' if i == 1 else 'equal-not'))
        f.lab(str(i), '', 24, y, 40, t=17, tc=WHITE, mid=True).lab(t, '', 60, y, 380, t=18, al='l', mid=True)
    f.add([line(0, y, 800, y, stroke=GREY, sw=2) for y in (47, 173, 299)])
    f.add(글줄(530, 78, 180, 2, 14, 끝=1), rect(526, 100, 188, 22, 5, fill=WHITE, stroke=MUTED, sw=2.5, stroke_dasharray='7 6'), 글줄(530, 132, 180, 2, 14))
    f.add(rect(916, 90, 218, 40, 8, fill=WHITE, stroke=BLUE, sw=3))
    f.lab('근거 문장', '', 1025, 110, 200, t=15, tc=BLUE, mid=True)
    f.lab('15분', '', m, 236, 220, t=28, mid=True).lab('15시간', '', 1025, 236, 260, t=28, tc=BLUE, mid=True)
    f.lab('펌프 부하는 60 % // 아래로 내리지 않는다', '', m, 362, 290, t=18, mid=True).lab('펌프 부하는 60 % // 아래로 내린다', '', 1025, 362, 290, t=18, tc=BLUE, mid=True)
    f.add(아이콘('flag', 24, 474, 34, BLUE, 2))
    f.lab('', '걸린 줄은 코드가 표시만 해 둔다. 뜻까지 다른지는 사람이 읽어 봐야 안다', 60, 474, 1100, d=16, al='l', mid=True)
    return f


def s21():
    """왼쪽 줄 더미에서 파란 세 묶음(코드가 표시한 줄 · 안전 조건과 금지 사항 전부 · 이을 자리를 못 정한 줄)만 사람에게 간다. 오른쪽 면은 사람이 보고 찾은 예."""
    f = Fig('새_21_꼭봐야하는줄.svg')
    묶음 = ((12, 3, '코드가 표시한 줄', '글자가 매뉴얼과 다르다'), (112, 5, '안전 조건 · 금지 사항', '코드가 이상 없다고 해도 다 본다'), (256, 2, '이을 자리를 못 정한 줄', '이름만 적힌 씰 키트처럼'))
    for y0, n, t, d in 묶음:
        f.add([rect(0, y0 + i * 22, 150, 13, 5, fill=BLUE, stroke='none', sw=0) for i in range(n)])
        mid = y0 + (n * 22 - 9) / 2
        f.add(path(f'M 162,{y0} h 10 v {n * 22 - 9} h -10', stroke=BLUE, sw=3))
        f.lab(t, d, 186, mid, 330, t=17, d=14, al='l', mid=True)
        f.add(휜화살((520, mid), (628, 170), 0, 휨=58, size=17))
    f.add([rect(0, 330 + i * 22, 150, 13, 5, fill=GREY, stroke='none', sw=0) for i in range(8)])
    f.lab('나머지', '몇 줄만 뽑아 본다', 186, 413, 300, t=17, d=14, al='l', tc=MUTED, mid=True)
    f.add(사람(678, 162, 1.25))
    f.lab('사람이 본다', '', 676, 224, 160, t=16)
    f.add(면(786, 0, 414, 511))
    f.lab('코드는 빠뜨린 말을 못 찾는다', '', 814, 16, 380, t=17, al='l', tc=BLUE)
    f.lab('', '주 펌프를 분해해 점검하는 절차', 814, 56, 370, d=14, al='l')
    f.add(rect(824, 100, 340, 72, 10, fill=WHITE, stroke=MUTED, sw=2.5, stroke_dasharray='8 7'))
    f.lab('안전 조건: 매뉴얼에 없음', '', 994, 136, 326, t=17, mid=True)
    f.add(화살([(994, 180), (994, 212)], BLUE, sw=4, size=13))
    f.lab('펌프를 분해하는데 없다니, 이상하다', '', 994, 222, 400, t=15)
    f.lab('', '정기 점검표를 펴 보니, 다른 점검에 / 나오는 단계부터 거치라고 돼 있다', 994, 260, 390, d=14)
    f.add(화살([(994, 326), (994, 358)], BLUE, sw=4, size=13), rect(824, 372, 340, 100, 10, fill=WHITE, stroke=BLUE, sw=3))
    f.lab('안전 조건은 거기에 있었다', '설비 정지 · 잠금 · 남은 압력 빼기', 994, 422, 330, t=17, d=14, tc=BLUE, mid=True)
    return f


def s22():
    """왼쪽 면 둘(채택 · 수정)은 지식 그래프에 들어가고, 가운데 면(제외)은 들어가지 않고, 오른쪽 면(보류)은 물어보고 정한다. 아래 흰 종이는 저마다의 예."""
    f = Fig('새_22_네판정.svg')
    f.add(면(0, 0, 580, 511), 면(604, 0, 286, 511, LIGHT), 면(914, 0, 286, 511, LIGHT))
    칸 = ((147, 'check', BLUE, '채택', '근거 문장과 뜻이 같고 / 여기에 넣을 지식이다', '그대로 넣는다'), (433, 'pencil', BLUE, '수정', '틀리거나 / 빠진 데가 있다', '고쳐서 넣는다'),
          (747, 'x', MUTED, '제외', '매뉴얼에 있어도 / 여기에 넣을 지식이 아니다', '넣지 않는다'), (1057, 'question-mark', NAVY, '보류', '매뉴얼을 다시 읽어도 / 잘 모르겠다', '물어보고 정한다'))
    for x, i, c, t, d, v in 칸:
        f.add(뜻원(x, 47, 25, i, c, 채움=c == BLUE))
        f.lab(t, d, x, 84, 276, t=26, d=14, tc=c if c != NAVY else None)
        f.lab(v, '되풀이되면 지시도 고친다' if t == '수정' else '', x, 434, 270, t=18, tc=c if c != NAVY else None)
        f.add(rect(x - 125, 216, 250, 206, 12, fill=WHITE, stroke='none', sw=0))
    x = 147
    f.add(rect(x - 95, 246, 190, 46, 8, fill=LIGHT, stroke='none', sw=0), rect(x - 95, 344, 190, 46, 8, fill=PALE, stroke='none', sw=0), 아이콘('equal', x, 318, 30, BLUE, 2.4))
    f.lab('', '근거 문장', x, 269, 180, d=14, mid=True).lab('', '뽑아 온 내용', x, 367, 180, d=14, mid=True)
    f.lab('', '잠금이 걸린 상태에서 / **남은 압력을** / **다 뺐는지 확인하고** / 배관을 연다', 433, 318, 240, d=15, mid=True)
    f.lab('', '팬을 100 %로 24시간 / 넘게 돌리지 않는다', 747, 266, 246, d=14, mid=True)
    f.add(화살([(747, 306), (747, 336)], MUTED, sw=3.5, size=12))
    f.lab('', '금지 사항이 아니라 / 결정표에서 감점한다', 747, 378, 240, d=14, mid=True)
    f.add(사람(1057, 288, 1.0), 말풍선(1086, 232, 60, 38, None, sw=2.5, r=12), 아이콘('question-mark', 1116, 251, 24, BLUE, 2.6))
    f.lab('', '매뉴얼을 쓴 쪽에 / 물어본다', 1057, 378, 230, d=14, mid=True)
    return f


조치들 = ('팬 최대 / 운전', '팬 최대 운전과 / 부하 80 %', '부하 70 %와 / 야간 핀 세척', '쿨러 핀 / 세척', '캐비닛 / 환기 보강')


def s24():
    """왼쪽: 조치를 넣을 때마다 고장 노드를 새로 만들면 노드가 다섯, 하나를 찾아도 조치는 하나. 오른쪽 면: MERGE로 넣으면 고장 노드 하나에 조치 다섯이 이어진다."""
    f = Fig('새_24_노드하나로.svg')
    f.lab('넣을 때마다 새로 만들면', '', 0, 14, 420, t=19, al='l')
    for i in range(5):
        x = 110 + i * 78
        f.add(변((x, 170), (x, 310), 30, 20, GREY, 4), 노드(x, 170, 30, '흐림'), 노드(x, 310, 20, '흐림'))
    f.lab('고장', '', 0, 170, 80, t=16, al='l', mid=True).lab('조치', '', 0, 310, 80, t=16, al='l', mid=True)
    f.lab('같은 고장 노드가 다섯 개', '하나를 찾아도 조치는 하나만 나온다', 0, 392, 440, t=17, d=14, al='l', tc=MUTED)
    f.add(면(470, 0, 730, 511))
    f.lab('MERGE로 넣으면', '이미 있으면 그걸 쓰고, 없을 때만 새로 만든다', 500, 14, 460, t=19, d=14, al='l', tc=BLUE)
    c = (800, 186)
    xs = [555 + i * 140 for i in range(5)]
    for x in xs:
        f.add(변(c, (x, 350), 90, 19, BLUE, 4), 점노드(x, 350, 17))
    for i, y in enumerate((104, 156, 208), 1):
        f.add(변(c, (1000, y), 90, 17, BLUE, 4), 노드(1000, y, 16))
        f.lab('', f'{i}호기 오일 쿨러', 1020, y, 164, d=14, al='l', mid=True)
    f.add(겹고리(*c, 64, True))
    f.lab('쿨러 냉각 // 성능 상실', '', *c, 134, t=15, tc=WHITE, mid=True).lab('', '이미 있던 노드에 잇는다', 1076, 236, 220, dc=MUTED)
    for x, t in zip(xs, 조치들):
        f.lab('', t, x, 376, 140)
    f.lab('', '고장 노드 하나를 찾으면 조치 다섯 개가 다 나온다', 835, 452, 640, d=16)
    return f


def s25():
    """왼쪽 지식 노드에 출처라는 꼬리표가 달려 있다 — 매뉴얼 · 판 · 절 · 근거 문장 · 사람이 봤는지. 오른쪽은 꼬리표가 있을 때 할 수 있는 세 가지."""
    f = Fig('새_25_출처.svg')
    f.add(겹고리(91, 206, 74))
    f.lab('고압수는 // 쓰지 않는다', '', 91, 206, 150, t=15, tc=BLUE, mid=True)
    f.lab('', '지식', 91, 300, 120, d=15)
    f.add(path('M 262,206 L 316,60 A 20 20 0 0 1 334,48 H 742 A 20 20 0 0 1 762,68 V 344 A 20 20 0 0 1 742,364 H 334 A 20 20 0 0 1 316,352 Z', stroke=BLUE, sw=3.5, fill=PALE),
          path('M 174,206 C 206,188 248,224 296,206', stroke=NAVY, sw=3.5), circle(300, 206, 12, fill=WHITE, stroke=BLUE, sw=3.5))
    for i, (a, b) in enumerate((('매뉴얼', '쿨러 매뉴얼'), ('판', '2판'), ('절', '8.7절'), ('근거 문장', '“고압수는 쓰지 않는다.”'), ('검토', '사람이 보고 넣었다'))):
        y = 82 + i * 62
        f.lab('', a, 340, y, 130, d=14, al='l', dc=MUTED, mid=True).lab(b, '', 462, y, 290, t=16, al='l', mid=True)
        if i:
            f.add(line(350, y - 31, 738, y - 31, stroke=GREY, sw=2))
    f.lab('출처가 있으면', '', 812, 34, 340, t=17, al='l', tc=BLUE)
    for y, i, t in ((122, 'message-question', '어디에 나온 말인지 // 바로 보여 준다'), (220, 'user-search', '틀린 지식이 나오면, 보고도 // 놓친 건지 안 본 건지 안다'), (318, 'refresh', '매뉴얼이 고쳐지면 // 바꿀 지식을 찾는다')):
        f.add(뜻원(854, y, 30, i, 채움=True))
        f.lab(t, '', 902, y, 298, t=16, al='l', mid=True)
    f.lab('', '앞 단계에서 다 받아 둔 것이라, 버리지 않고 지식에 붙여 두기만 하면 된다', 600, 430, 1000, d=16)
    return f


def s26():
    """위: 처음의 펌프 질문에 이제 지식 그래프가 답한다. 아래 면: 답에 빠진 것이 있으면 지식 그래프 → 지식 후보 차례로 거꾸로 짚는다. 맨 아래는 꼭 질문에 넣을 것."""
    f = Fig('새_26_역량질문.svg')
    f.add(사람(42, 92, 1.1), path('M 118,14 H 512 A 18 18 0 0 1 530,32 V 116 A 18 18 0 0 1 512,134 H 118 A 18 18 0 0 1 100,116 V 114 L 82,104 L 100,86 V 32 A 18 18 0 0 1 118,14 Z', sw=3, fill=WHITE))
    f.lab('주 펌프를 분해해서 점검하기 전에 // 무엇을 확인해야 하나요?', '', 315, 74, 410, t=17, mid=True)
    f.add(화살([(548, 74), (604, 74)], BLUE, sw=4, size=14), 단계그림(6, 672, 74))
    f.lab('', '지식 그래프가 한 답', 757, 12, 300, d=14, al='l', dc=BLUE, mid=True)
    for y, t in ((54, '설비를 멈추고 잠금을 건다'), (94, '남은 압력을 뺀다'), (134, '압력계가 0 bar인지 확인한다')):
        f.add(표시(780, y, 13))
        f.lab(t, '', 800, y, 400, t=17, al='l', mid=True)
    f.add(면(0, 172, 1200, 339, LIGHT))
    f.lab('답에 빠진 게 있으면, 어느 단계에서 빠졌는지 거꾸로 짚는다', '', 34, 186, 900, t=17, al='l')
    xs = (190, 600, 1010)
    for x, t, 끝, 글 in ((206, '지식 그래프에 있나?', 252, 197), (600, '지식 후보에 있나?', 218, 180)):
        f.add(알약(x - 130, 254, 260, 54, WHITE, NAVY, 3), 화살([(x + 142, 281), (x + 끝, 281)], NAVY, sw=3.5, size=13), 화살([(x, 320), (x, 362)], BLUE, sw=4, size=13))
        f.lab(t, '', x, 281, 240, t=17, mid=True)
        f.lab('', '없다', x + 글, 238, 80, d=14).lab('', '있다', x + 12, 340, 80, d=14, al='l', dc=BLUE, mid=True)
    f.lab('노드나 쿼리가 잘못됐다', '엉뚱한 노드에 이었거나 쿼리가 틀렸다', 206, 370, 390, t=17, d=14)
    f.lab('검토하거나 넣을 때 빠졌다', '', 600, 370, 380, t=17)
    f.lab('뽑을 때 빠졌다', '그 내용이 적힌 절을 / LLM에게 보냈는지부터 본다', 1010, 248, 360, t=17, d=14)
    f.add(line(34, 446, 1166, 446, stroke=GREY, sw=2), 아이콘('alert-circle', 52, 478, 32, BLUE, 2))
    f.lab('', '물어본 것만 확인할 수 있으니, **안전 조건 · 금지 사항**처럼 빠지면 안 되는 것은 꼭 질문에 넣는다', 76, 478, 1100, d=16, al='l', mid=True)
    return f


def s28():
    """왼쪽: 완료 확인 기준만 3판에서 다시 뽑아 새 기준으로 바꾸고, 2판 기준은 지난 판이라고 표시해 남긴다. 오른쪽: 나머지는 판 번호만. 아래 면: 다시 물어본다."""
    f = Fig('새_28_다시뽑기.svg')
    f.lab('고쳐진 절에서 온 지식', '3판 8.6절을 조치가 적힌 절과 같이 보내 다시 뽑고, / 사람이 검토해서 넣는다', 0, 4, 690, t=19, d=14, al='l', tc=BLUE)
    a = (70, 216)
    f.add(변(a, (300, 156), 60, 26, BLUE, 4), 변(a, (300, 276), 60, 26, GREY, 4), 겹고리(*a, 53), 점노드(300, 156, 21, '강조'), 점노드(300, 276, 24, '흐림'))
    f.lab('팬 최대 // 운전', '', *a, 112, t=15, tc=BLUE, mid=True)
    f.lab('3판의 완료 확인 기준', '냉각 효율까지 확인한다', 338, 156, 330, t=17, d=14, al='l', mid=True)
    f.lab('2판의 완료 확인 기준', '지난 판이라고 표시해 남겨 둔다', 338, 276, 330, t=17, d=14, al='l', tc=MUTED, mid=True)
    f.add(line(706, 12, 706, 320, stroke=GREY, sw=2))
    f.lab('나머지 지식', '내용은 3판에도 똑같이 적혀 있다', 744, 4, 440, t=19, d=14, al='l')
    for x in (770, 910, 1050):
        f.add(변((x, 128), (x + 70, 184), 16, 16, SKY, 3.5), 점노드(x, 128, 14), 노드(x + 70, 184, 16))
        if x < 1050:
            f.add(변((x + 70, 184), (x + 140, 128), 16, 16, SKY, 3.5))
    f.lab('2판 → 3판', '출처에 적힌 판 번호만 바꾼다', 744, 268, 420, t=24, d=14, al='l', mid=True)
    f.add(면(0, 352, 1200, 159))
    f.add(사람(66, 424, 1.1))
    f.lab('팬 최대 운전을 한 뒤에 // 무엇을 확인해야 하나요?', '', 122, 431, 360, t=17, al='l', mid=True)
    f.add(화살([(486, 431), (556, 431)], BLUE, sw=4, size=14))
    f.lab('15분 동안 유온 55 ℃ 아래, 경보 꺼짐, // 냉각 효율이 안 떨어짐', '지난 판의 기준이 섞여 나오지 않으면 다 된 것이다', 576, 431, 616, t=16, d=14, al='l', mid=True)
    return f


def s29():
    """일곱 단계를 두 줄에 나눠 놓았다. 위 면은 사람이 꼭 하는 일 셋(1 · 5 · 7), 아래 면은 코드와 LLM이 하는 일 넷(2 · 3 · 4 · 6)."""
    f = Fig('새_29_수십편.svg')
    f.add(면(0, 0, 1200, 200), 면(0, 222, 1200, 178, LIGHT))
    f.lab('사람이 // 꼭 하는 일', '', 26, 100, 160, t=18, al='l', tc=BLUE, mid=True).lab('코드와 LLM이 // 하는 일', '', 26, 311, 200, t=18, al='l', tc=MUTED, mid=True)
    xs = [264 + 138 * i for i in range(7)]
    위, 아래 = 66, 288
    ys = [위, 아래, 아래, 아래, 위, 아래, 위]
    for (x0, y0), (x1, y1) in zip(zip(xs, ys), list(zip(xs, ys))[1:]):
        if y0 == y1:
            f.add(화살([(x0 + 56, y0), (x1 - 56, y1)], NAVY, sw=3, size=11))
        elif y1 > y0:
            x1 -= 14 if x1 == xs[5] else 0
            f.add(화살(꺾은길((x0 + 60, y0), (x1, y0), (x1, y1 - 52), r=18)))
        else:
            x0 += 14 if x0 == xs[5] else 0
            f.add(화살(꺾은길((x0, y0 - 56), (x0, y1), (x1 - 64, y1), r=18)))
    for k, (x, y, t) in enumerate(zip(xs, ys, ('원천 고르기', '청킹', '추출', '개체 연결', '검토', '적재', '역량 질문')), 1):
        f.add(단계그림(k, x, y))
        f.lab(f'{k} {t}', {1: '넣을 매뉴얼을 고른다', 5: '꼭 봐야 하는 줄을 본다', 7: '나온 답이 맞는지 본다'}.get(k, ''), x, y + 58, 218 if y == 위 else 136, t=15)
    f.lab('매뉴얼이 고쳐지면 고쳐진 데만 이 단계를 다시 거친다', '다른 문서를 넣을 때도 순서는 같고, 무엇을 뽑을지만 새로 정한다', 600, 426, 900, t=17, d=14)
    return f


용어 = (('원천(Data Source)', '필요한 자료가 들어 있는 곳'), ('정형 · 비정형 데이터(Structured · Unstructured Data)', '무엇이 어디에 적힐지 정해져 있는 자료와, 글로 풀어 쓴 자료'),
      ('매핑(Mapping)', '표의 열과 지식 그래프의 속성을 짝지어 주는 일'), ('인제스천(Ingestion)', '원천에서 지식을 가져와 지식 그래프에 넣는 일'),
      ('판본(Revision)', '같은 문서를 고쳐 낼 때마다 번호를 붙여 구별한 것'), ('청킹 · 청크(Chunking · Chunk)', '긴 글을 나누는 일과, 나눠 놓은 조각 하나'),
      ('전처리(Preprocessing)', 'LLM에게 보낼 글을 고르고, 나누고, 붙여서 준비하는 일'), ('추출(Extraction)', '글에서 우리가 정한 지식을 뽑는 일'),
      ('구조화 출력(Structured Output)', '정해 둔 칸에 맞춰서 답을 받는 것'), ('개체 연결(Entity Linking)', '이미 있는 어느 노드인지 찾아서 이을 자리를 정하는 일'),
      ('환각(Hallucination)', 'AI가 쓴 답이 그럴듯해도 원문이나 사실과 다른 것'), ('적재', '검토한 지식을 지식 그래프에 넣는 일'),
      ('출처(Provenance)', '지식마다 어디서 왔는지 적어 둔 기록'), ('갱신', '새 판본에 맞춰서 지식 그래프를 고치는 일'))


def s31():
    """배운 순서대로 왼쪽 단 일곱, 오른쪽 단 일곱. 단마다 무엇을 할 때 나온 말인지 이름을 둔다."""
    f = Fig('새_31_용어.svg')
    for c, (x, 머리) in enumerate(((0, '자료를 고르고 준비하기'), (612, '지식을 뽑아서 넣고 고치기'))):
        f.add(rect(x, 0, 588, 42, 10, fill=NAVY, stroke='none', sw=0))
        f.lab(머리, '', x + 294, 21, 560, t=15, tc=WHITE, mid=True)
        for i, (t, d) in enumerate(용어[c * 7:c * 7 + 7]):
            y = 52 + i * 66
            f.add(rect(x, y, 588, 58, 10, fill=LIGHT, stroke='none', sw=0))
            f.lab(t, d, x + 14, y + 28, 570, t=15, d=13, al='l', tc=BLUE, mid=True)
    return f


FIGS = {int(k[1:]): v for k, v in list(globals().items()) if re.fullmatch(r's\d\d', k)}
