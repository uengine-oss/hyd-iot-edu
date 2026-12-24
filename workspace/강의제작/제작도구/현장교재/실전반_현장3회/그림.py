"""온라인 4회차 현장 교재의 그림. 함수 이름은 그림 이름이다(장 번호는 원고.json의 차례). 값과 이름은 4회차 확정 교재, 매뉴얼 HM-8 · 정기 점검표 PM-02, 4-4 ~ 4-7 랩의 것이다."""
from 틀 import *   # noqa: F401,F403
from 틀 import Fig, 용어장
import 만들기_새디자인 as 새디자인   # 4회차 교재의 그림 함수


# ── 4회차 교재의 그림을 그대로 쓰는 장 ─────────────────────────────────────────────
def 실제(이름, 원, 바꿈=(), 번호들=(), 뺄=None, 옮김=()):
    """4회차 교재의 그림 함수가 낸 그림과 글을 그대로 받아, 이 수업에 맞지 않는 이름만 바꾸고 짚을 번호를 붙인다. 바꿈 = [(교재의 글, 새 글)], 번호들 = [(x, y, n)], 옮김 = [(글의 앞머리, 옆으로 밀 칸)]."""
    f = Fig(f'{이름}.svg')
    f.body, f.items, f.styles = [b for b in 원.body if not 뺄 or 뺄 not in b], list(원.items), list(원.styles)
    assert len(f.body) == len(원.body) - bool(뺄), 이름
    for 옛, 새 in 바꿈:
        걸 = [i for i, t in enumerate(f.items) if 옛 in t]
        assert len(걸) == 1, (이름, 옛, len(걸))
        f.items[걸[0]] = f.items[걸[0]].replace(옛, 새)
    for 글, dx in 옮김:          # 번호를 앞에 둘 자리를 내려고 글만 옆으로 민다
        i = [k for k, t in enumerate(f.items) if t.startswith(글)]
        assert len(i) == 1, (이름, 글, len(i))
        앞, 자리 = f.items[i[0]].rsplit(' | ', 1)
        x, y, w = 자리.split(',')
        f.items[i[0]] = f'{앞} | {float(x) + dx / 12:.2f},{y},{w}'
    f.add([번호(x, y, n, 15) for x, y, n in 번호들])
    return f


def b일곱(장):
    """일곱 단계를 한 줄로(4회차 교재 7장). 왼쪽 면이 매뉴얼을 읽혀 뽑는 네 단계, 오른쪽 면이 검토해 넣는 세 단계 — 학습목표의 이름과 같다. 아래로 도는 길은 갱신."""
    return 실제('b일곱', 새디자인.s07(), [('이번 단원', '매뉴얼 읽히기'), ('두 번째 단원', '검토해서 넣기')])


def b청킹2(장):
    """4회차 교재 11장. 8.7절만 보내면 모른다 → 목차를 보여 주고 먼저 물어본다 → 코드가 8.4절을 꺼내 붙인다."""
    return 실제('b청킹2', 새디자인.s11(), (), [(262, 62, 1), (262, 193, 2), (262, 392, 3)])


def b적재(장):
    """4회차 교재 24장. 왼쪽: 넣을 때마다 새로 만들면 같은 고장이 다섯 개. 오른쪽 면: MERGE로 넣으면 고장 노드 하나에 조치 다섯이 모이고, 찾아 둔 오일 쿨러에 이어진다."""
    return 실제('b적재', 새디자인.s24(), [('고장 노드 하나를 찾으면 조치 다섯 개가 다 나온다', '고장 노드 하나를 찾으면 이어진 조치가 다 나온다')], [(16, 34, 1), (482, 24, 2), (1000, 66, 3)], 옮김=[('넣을 때마다 새로 만들면', 40)])


def b출처(장):
    """4회차 교재 25장. 지식 하나에 달린 꼬리표가 출처. 오른쪽은 출처가 있으면 할 수 있는 일 셋."""
    return 실제('b출처', 새디자인.s25(), (), [(300, 48, 1), (796, 52, 2)])


def b역량(장):
    """4회차 교재 26장. 펌프 질문에 이제 답이 나온다. 아래 면: 답에 빠진 것이 있으면 거꾸로 짚는다. 맨 아래: 꼭 질문에 넣을 것."""
    return 실제('b역량', 새디자인.s26(), [('지식 후보에 있나?', '뽑아 온 줄에 있나?')], [(108, 20, 1), (18, 199, 2), (52, 478, 3)], 뺄='translate(36.00,462.00)')


def b정리(장):
    """4회차 교재 29장. 위 면은 사람이 꼭 하는 일 셋, 아래 면은 코드와 LLM이 하는 일 넷."""
    return 실제('b정리', 새디자인.s29())


# ── 뽑기 ────────────────────────────────────────────────────────────────
def b03(장):
    """세 칸. ① 유온 그래프 — 10시에 넣은 50도는 10분 뒤에도 그대로인데 실제는 54도. ② 표 — 열마다 속성을 짝지으면 코드가 넣는다. ③ 글 — LLM이 읽고 뜻을 알아야 안전 조건으로 옮긴다. 칸마다 원천의 이름."""
    f = Fig('b03_원천.svg')
    X = (0, 406, 812)
    for k, (x, (t, 꼬리, 원천, 법, 까)) in enumerate(zip(X, 장['자료']), 1):
        f.add(면(x, 0, 388, 408, PALE if k == 3 else LIGHT, 20), rect(x + 14, 14, 360, 174, 14, fill=WHITE, stroke='none', sw=0), 번호(x + 20, 20, k))
        f.lab(t, '', x + 18, 198, 300, t=19, al='l').lab('', f'**{꼬리}**', x + 26 + 폭(t, 19) * 1.04 + 14, 204, 170, d=14.5, al='l')
        f.add(아이콘('database', x + 38, 252, 24, BLUE, 2))
        f.lab('', f'원천: **{원천}**', x + 50, 252, 300, d=14.5, al='l', dc=INK2, mid=True)
        f.lab(법, 줄(까, 350, 15), x + 18, 275, 356, t=17, d=15, al='l', tc=BLUE, dc=INK2)
    # ① 계속 바뀌는 값
    x0, x1, a, b = 64, 244, 132, 60
    f.add(line(x0 - 14, 148, x1 + 14, 148, stroke=GREY, sw=2), path(f'M {x0},{a} C {x0 + 70},{a - 4} {x1 - 80},{b + 12} {x1},{b}', stroke=BLUE, sw=4.5), line(x0, a, x1, a, stroke=MUTED, sw=3, stroke_dasharray='9 8'),
          circle(x0, a, 8, fill=NAVY, stroke=WHITE, sw=2.5), circle(x1, a, 8, fill=MUTED, stroke=WHITE, sw=2.5), circle(x1, b, 9, fill=BLUE, stroke=WHITE, sw=2.5))
    f.lab('54 ℃', '지금 유온', 258, 60, 100, t=18, d=13.5, al='l', tc=BLUE, mid=True).lab('50 ℃', '적어 둔 값', 258, 122, 100, t=18, d=13.5, al='l', tc=MUTED, mid=True)
    f.lab('', '10시', x0, 151, 60, d=13, dc=MUTED).lab('', '10시 10분', x1 - 16, 151, 90, d=13, dc=MUTED)
    # ② 표: 열마다 속성 하나, 두 속성은 설비 노드에 붙는다
    x = 406
    f.add(rect(x + 34, 32, 320, 30, 6, fill=옅파, stroke='none', sw=0), line(x + 34, 90, x + 354, 90, stroke=GREY, sw=2))
    for cx, h, v in ((x + 100, '설비 코드', 'HYD-01'), (x + 288, '설치일', '2019-04-22')):
        f.lab('', f'**{h}**', cx, 47, 150, d=14, dc=NAVY, mid=True).lab('', v, cx, 76, 150, d=14, mid=True)
        f.add(화살([(cx, 97), (cx, 129)], BLUE, sw=4, size=13), 알약(cx - 56, 138, 112, 36))
        f.lab(h, '', cx, 156, 126, t=14, tc=WHITE, mid=True)
    f.add(line(x + 156, 156, x + 232, 156, stroke=SKY, sw=4), circle(x + 194, 156, 24, fill=WHITE, stroke=SKY, sw=4))
    f.lab('', '**설비**', x + 194, 156, 60, d=13.5, dc=NAVY, mid=True)
    # ③ 글
    x = 812
    f.add(종이(x + 32, 32, 246, 86, 16, sw=2.6), 화살([(x + 282, 74), (x + 302, 74)], NAVY, sw=3, size=11), 로봇(x + 336, 78, .74), 화살([(x + 330, 106), (x + 330, 132)], BLUE, sw=4, size=12), 알약(x + 266, 140, 104, 36))
    f.lab('', '“압력계 PS1이 0 bar인지 / 확인한 뒤에만 배관을 연다.”', x + 155, 77, 236, d=13, mid=True)
    f.lab('안전 조건', '', x + 318, 158, 120, t=14, tc=WHITE, mid=True)
    f.add(물건('person', x + 60, 156, .5), 표시(x + 82, 170, 10))
    f.lab('', '사람이 검토한다', x + 96, 156, 140, d=14, al='l', mid=True)
    f.add(면(0, 418, 1200, 93, LIGHT, 18), 물건('person', 42, 463, .8), 말풍선(82, 437, 574, 54, None, sw=2.8, r=16))
    f.lab('주 펌프를 분해해서 점검하기 전에 무엇을 확인해야 하나요?', '', 369, 464, 560, t=14.5, mid=True)
    f.lab(장['질문'][0], 장['질문'][1], 670, 464, 520, t=16, d=14, al='l', dc=INK2, mid=True)
    return f


def b판본(장):
    """맨 위 띠: 질문에 답이 있는 매뉴얼. 아래는 4회차 교재 8장의 그림 — 왼쪽 두 매뉴얼(1판 · 지금 쓰는 2판)과 저마다 적힌 말, 오른쪽은 그 말대로 씻은 핀."""
    f = Fig('b판본.svg')
    f.add(면(0, 0, 1200, 60, LIGHT, 16), 번호(28, 30, 1))
    f.lab('질문에 답이 있는 매뉴얼을 고른다', '', 48, 30, 380, t=17, al='l', mid=True)
    for x, a, b in ((452, '쿨러를 묻는 질문', '쿨러 매뉴얼'), (806, '펌프 점검을 묻는 질문', '정기 점검표')):
        w = 폭(a, 14.5) + 18
        f.lab('', a, x, 30, w, d=14.5, al='l', dc=INK2, mid=True)
        f.add(화살([(x + w + 4, 30), (x + w + 30, 30)], BLUE, sw=3.4, size=12))
        f.lab(b, '', x + w + 34, 30, 150, t=15, al='l', tc=BLUE, mid=True)
    f.add(면(430, 300, 770, 211, PALE, 22))
    f.add(종이(6, 80, 210, 232, 24, fill=LIGHT, 귀=WHITE), 글줄(30, 162, 160, 3, 15))
    f.add(종이(110, 201, 240, 304, 28, edge=BLUE, sw=3.5), 글줄(138, 296, 184, 5, 17, color=SKY), 알약(138, 448, 124, 40))
    f.lab('1판', '옛날 매뉴얼', 20, 90, 170, t=18, al='l', tc=MUTED).lab('2판', '지금 쓰는 매뉴얼', 128, 218, 200, t=20, al='l', tc=BLUE)
    f.lab('사용 중', '', 200, 468, 120, t=14, tc=WHITE, mid=True).lab('', '문서 목록에 적힌 상태', 128, 428, 200, d=13.5, al='l', dc=MUTED, mid=True)
    f.add(화살([(228, 154), (438, 154)], MUTED, sw=3.5, size=13), 화살([(362, 406), (456, 406)], BLUE, sw=4, size=14))
    f.lab('“압축공기나 // 고압수로 … 세척한다.”', '1판에 적힌 말', 456, 150, 330, t=18, d=14, al='l', mid=True, tc=MUTED)
    f.lab('“고압수는 // 쓰지 않는다.”', '2판에 적힌 말', 474, 406, 330, t=20, d=14, al='l', mid=True, tc=BLUE)
    f.add([화살([(826, y), (926, y)], SKY, sw=9, size=24) for y in (118, 146, 174)], 새디자인.핀(950, 88, 220, 112, True))
    f.lab('', '센 물줄기에 핀이 휠 수 있다', 1060, 208, 274, d=14)
    f.add([line(846 + d, y, 868 + d, y, stroke=SKY, sw=3.5) for y in (376, 400, 424) for d in (0, 34, 68)], 새디자인.핀(950, 336, 220, 120))
    f.lab('', '압축공기로 씻는다', 1060, 466, 230, d=14)
    f.add(번호(284, 468, 2), 번호(456, 266, 3))
    f.lab('둘 다 넣으면 서로 반대되는 말이 함께 들어간다', '', 476, 266, 560, t=16, al='l', mid=True)
    return f


def b청킹1(장):
    """왼쪽 면: 같은 글을 길게 보내면 이름을 많이 놓치고, 짧게 나눠 보내면 거의 두 배를 찾는다. 오른쪽 면: 쿨러 매뉴얼을 절 제목에서 나누면(파란 가위) 승인하는 사람과 조치가 한 청크에 있고, 조치마다 나누면(회색 가위) 갈라진다."""
    f = Fig('b청킹1.svg')
    f.add(면(0, 0, 590, 356, LIGHT, 20), 면(610, 0, 590, 356, PALE, 20), 번호(24, 24, 1), 번호(634, 24, 2))
    X, 온 = 184, 384

    def 글(x, y, a, b, k):          # 글 전체(0 ~ 700)의 a ~ b를 종이 하나에. 회색 줄 사이의 알약이 이름이다
        w = 온 / 4 - 9 if b - a < 700 else 온
        s = w / (b - a)
        f.add(rect(x, y, w, 88, 8, fill=WHITE, stroke=GREY, sw=2.4))
        for r in range(4):
            yy, cur, end = y + 16 + r * 19, x + 10, x + w - 10
            막 = sorted((x + (q[0] - a) * s, q[2] * s * (1 if b - a == 700 else .92), q[k]) for q in 새디자인.이름들 if a <= q[0] < b and q[1] == r)
            for px, w0, ok in [*막, (end + 6, 0, None)]:
                if px - 6 - cur > 5:
                    f.add(rect(cur, yy - 2, px - 6 - cur, 4, 2, fill=GREY, stroke='none', sw=0))
                if ok is not None:
                    f.add(rect(px, yy - 6, w0, 12, 6, fill=BLUE if ok else WHITE, stroke=BLUE if ok else MUTED, sw=1.8, stroke_dasharray=None if ok else '4 4'))
                cur = px + w0 + 6

    f.lab('길게 나눠 // 보내면', '', 14, 84, 130, t=17, al='l', mid=True).lab('짧게 나눠 // 보내면', '', 14, 252, 130, t=17, al='l', tc=BLUE, mid=True)
    f.add(로봇(X - 20, 84, .42))
    글(X, 34, 0, 700, 3)
    f.add(rect(X, 136, 30, 12, 6, fill=BLUE, stroke=BLUE, sw=1.8), rect(X + 146, 136, 30, 12, 6, fill=WHITE, stroke=MUTED, sw=1.8, stroke_dasharray='4 4'))
    f.lab('', '찾은 이름', X + 32, 142, 90, d=13.5, al='l', mid=True).lab('', '놓친 이름', X + 178, 142, 90, d=13.5, al='l', mid=True)
    w = 온 / 4 - 9
    for i in range(4):
        x = X + i * (w + 12)
        f.add(로봇(x + w / 2, 190, .5))
        글(x, 208, i * 175, (i + 1) * 175, 4)
    f.lab('거의 두 배', '', X - 10, 324, 150, t=20, al='l', tc=BLUE, mid=True).lab('', '찾아낸 사람 · 장소 이름의 수', X + 136, 326, 260, d=13.5, al='l', dc=INK2, mid=True)
    # 절 제목에서 나누기
    x = 660
    f.add(종이(x, 14, 280, 330, 22, sw=3))
    f.lab('8.6절 회복 판정', '', x + 8, 22, 250, t=14.5, al='l').lab('8.7절 근본 조치', '승인은 **설비보전팀장**이 한다', x + 8, 96, 266, t=14.5, d=14, al='l', dc=INK2).lab('쿨러 핀 세척', '', x + 8, 184, 250, t=14.5, al='l').lab('캐비닛 환기 보강', '', x + 8, 256, 250, t=14.5, al='l')
    f.add(글줄(x + 22, 56, 200, 1), 글줄(x + 22, 216, 226, 1), 글줄(x + 22, 292, 226, 1))
    f.add(가위(x - 14, x + 292, 84, BLUE), 맞음(x + 306, 84, 13), 가위(x - 14, x + 292, 168, MUTED), 틀림(x + 306, 168, 13), 가위(x - 14, x + 292, 242, MUTED), 틀림(x + 306, 242, 13), 가위(x - 14, x + 292, 318, BLUE), 맞음(x + 306, 318, 13))
    f.lab('조치마다 나누면', '승인하는 사람이 / 다른 청크로 넘어간다', x + 320, 162, 220, t=15.5, d=14, al='l', dc=INK2)
    f.lab('절마다 나누면', '승인하는 사람과 // 조치가 한 청크에 든다'.replace(' // ', ' / '), x + 320, 270, 226, t=15.5, d=14, al='l', tc=BLUE, dc=INK2)
    for k, x in enumerate((0, 610)):
        설명하나(f, k + 1, *장['설명'][k], x, 370, 590)
    f.lab('', 장['출처'], 34, 486, 500, d=12, al='l', dc=MUTED)
    return f


def b05(장):
    """왼쪽에서 오른쪽으로: 뽑을 항목 목록 → 뜻까지 적은 지시와 청크가 LLM에게 → 정해 둔 칸(항목 · 답 · 근거 문장)에 받은 표. 설명은 그 그림 바로 아래."""
    f = Fig('b05_추출.svg')
    f.add(종이(2, 2, 224, 262, 22, sw=3.2), 번호(22, 28, 1))
    f.lab('뽑을 항목', '', 40, 12, 150, t=16, al='l')
    for i, t in enumerate(('적용 대상', '작업 전제 조건', '안전 조건', '수행 단계', '금지 사항', '완료 확인 기준')):
        y = 66 + i * 34
        f.add(뜻원(38, y, 8, 'check', BLUE, 채움=True))
        f.lab('', t, 52, y, 164, d=14.5, al='l', mid=True)
        if i:
            f.add(line(22, y - 17, 206, y - 17, stroke=GREY, sw=1.8))
    f.add(화살([(234, 130), (266, 130)], NAVY))
    f.add(면(274, 0, 326, 264, PALE, 18), 번호(296, 22, 2))
    f.lab('지시', '', 316, 8, 120, t=16, al='l', tc=BLUE)
    for y, a, b in ((50, '적용 대상', '이 조치가 다루는 고장'), (96, '금지 사항', '하지 말라고 한 것')):
        f.add(rect(284, y, 306, 38, 8, fill=WHITE, stroke=BLUE, sw=2.6), path(f'M 292,{y} H 378 V {y + 38} H 292 A 8 8 0 0 1 284,{y + 30} V {y + 8} A 8 8 0 0 1 292,{y} Z', stroke='none', sw=0, fill=BLUE))
        f.lab(a, '', 332, y + 19, 104, t=14, tc=WHITE, mid=True).lab('', b, 380, y + 19, 204, d=14, al='l', dc=NAVY, mid=True)
    f.add(종이(298, 156, 86, 92, 15, sw=2.8), 글줄(310, 206, 60, 3, 13), 아이콘('plus', 406, 200, 24, NAVY, 2.8), 화살([(428, 200), (462, 200)], NAVY), 로봇(522, 204, 1.0))
    f.lab('청크', '', 341, 172, 90, t=14)
    f.add(화살([(606, 130), (634, 130)], NAVY))
    X = (650, 744, 898)
    f.add(면(640, 0, 560, 264, LIGHT, 18), rect(650, 42, 540, 212, 10, fill=WHITE, stroke='none', sw=0), 번호(662, 20, 3), 번호(888, 20, 4, 14))
    f.lab('항목', '', 682, 6, 80, t=15, al='l').lab('답', '', X[1], 6, 80, t=15, al='l').lab('근거 문장', '', X[2], 6, 160, t=15, al='l', tc=BLUE)
    y = 42
    for i, (a, b, c, h) in enumerate((('안전 조건', '설비를 멈추고 / 현장 제어로 바꿔 / 잠금을 건다', '“설비를 정지하고 / 현장 패널에서 LOCAL로 전환한 뒤 / 잠금(LOTO)을 건다.”', 88), ('금지 사항', '고압수를 / 쓰지 않는다', '“고압수는 쓰지 않는다.”', 60), ('작업 전제 // 조건', '매뉴얼에 없음', '', 64))):
        if i:
            f.add(line(660, y, 1180, y, stroke=GREY, sw=2))
        f.lab(a, '', X[0], y + h / 2, 110, t=14, al='l', mid=True)
        if i == 2:
            f.add(rect(X[1] + 4, y + 13, 138, 38, 9, fill=LIGHT, stroke=MUTED, sw=2.6, stroke_dasharray='8 7'))
            f.lab(b, '', X[1] + 73, y + 32, 138, t=14, tc=MUTED, mid=True).lab('', '보낸 글에 답이 없으면 / 이렇게 적게 한다', X[2], y + 32, 290, d=13, al='l', dc=MUTED, mid=True)
        else:
            f.lab('', b, X[1], y + h / 2, 156, d=13.5, al='l', mid=True).lab('', c, X[2], y + h / 2, 290, d=13, al='l', dc=BLUE, mid=True)
        y += h
    D = 장['설명']
    for i, (x, w) in enumerate(((0, 262), (274, 336), (628, 300), (940, 262))):
        설명하나(f, i + 1, *D[i], x, 280, w)
    return f.내림(26)


def b06(장):
    """위 세 칸은 왼쪽에서 오른쪽으로: 답안지와 LLM의 답이 다르다 → 까닭을 두 곳에서 찾는다 → 지시에 한 줄을 더한다. 아래 면: 다르게 나온 것을 셋으로 나눠 다룬다."""
    f = Fig('b06_지시고치기.svg')
    W3 = 380
    for k, x in enumerate((0, 410, 820)):
        f.add(면(x, 0, W3, 152, PALE if k == 2 else LIGHT, 18), 번호(x + 22, 22, k + 1))
        if k:
            f.add(화살([(x - 27, 76), (x - 3, 76)], NAVY, sw=4, size=13))
        설명하나(f, k + 1, *장['설명'][k], x, 164, W3)
    f.lab('적용 대상', '', 44, 8, 200, t=15, al='l')
    f.add(종이(14, 48, 160, 88, 16, sw=2.8), rect(216, 48, 150, 88, 10, fill=WHITE, stroke=MUTED, sw=2.6), 뜻원(195, 92, 14, 'equal-not', NAVY))
    f.lab('쿨러 냉각 // 성능 상실', '답안지', 94, 92, 156, t=14.5, d=13, mid=True).lab('쿨러 핀 // 오염', 'LLM의 답', 291, 92, 146, t=14.5, d=13, mid=True)
    for y, t, 됨 in ((50, '답이 적힌 글을 보냈나?', True), (106, '무엇을 적을지 분명히 썼나?', False)):
        f.add(rect(454, y - 22, 324, 44, 10, fill=WHITE, stroke=GREY if 됨 else BLUE, sw=2.4 if 됨 else 3.2), (맞음 if 됨 else 틀림)(478, y, 13))
        f.lab('', t if 됨 else f'**{t}**', 496, y, 278, d=15, al='l', mid=True)
    f.add(종이(850, 34, 330, 104, 18, edge=BLUE, sw=3), 글줄(868, 62, 200, 2, 14), rect(860, 94, 310, 36, 8, fill=옅파, stroke='none', sw=0), 아이콘('plus', 878, 112, 20, BLUE, 3.4))
    f.lab('적용 대상에는 고장 이름만', '', 888, 112, 280, t=14.5, al='l', mid=True)
    f.add(면(0, 284, 1200, 196, LIGHT, 18))
    설명하나(f, 4, *장['설명'][3], 16, 300, 266)
    w = 296
    for i, (t, d, 법) in enumerate(장['셋']):
        x = 286 + i * (w + 8)
        중 = i == 1
        f.add(rect(x, 296, w, 172, 14, fill=WHITE, stroke=BLUE if 중 else 'none', sw=3.2 if 중 else 0))
        if i == 0:
            for dx, v in ((-58, '재가동 뒤'), (58, '재가동 후')):
                f.add(rect(x + w / 2 + dx - 50, 306, 100, 32, 7, fill=LIGHT, stroke='none', sw=0))
                f.lab('', v, x + w / 2 + dx, 322, 110, d=14, mid=True)
        elif i == 1:
            f.add(rect(x + 44, 306, w - 88, 32, 7, fill=WHITE, stroke=BLUE, sw=2.6, stroke_dasharray='8 7'))
            f.lab('', '**안전 조건이 없다**', x + w / 2, 322, 190, d=14, mid=True)
        else:
            f.add([rect(x + 54 + j * 44, 308, 36, 28, 5, fill=WHITE if j == 2 else GREY, stroke=MUTED if j == 2 else 'none', sw=2.4 if j == 2 else 0, **({'stroke_dasharray': '6 5'} if j == 2 else {})) for j in range(4)])
        f.lab(t, d, x + w / 2, 340, w - 4, t=15.5, d=13.5, dc=INK2)
        f.add(알약(x + 34, 430, w - 68, 30, BLUE if 중 else WHITE, None if 중 else MUTED, 0 if 중 else 2.4))
        f.lab(법, '', x + w / 2, 445, w - 60, t=14.5, tc=WHITE if 중 else NAVY, mid=True)
    return f.내림(14)


# ── 넣기 ────────────────────────────────────────────────────────────────
def b08(장):
    """왼쪽은 매뉴얼에서 뽑아 새로 만들 조치 · 고장, 오른쪽 면은 이미 있는 오일 쿨러와 1 ~ 3호기. 파란 점선이 이을 자리. 아래 왼쪽: 쿨러를 하나 더 만들면 설비와 이어지지 않는다. 맨 아래: 이름만으로 못 정하면 사람이 고른다."""
    f = Fig('b08_개체연결.svg')
    f.add(면(404, 0, 290, 378, PALE, 18))
    f.lab('', '새로 만들 노드', 0, 4, 200, d=14, al='l', dc=MUTED).lab('', '**이미 있는 노드**', 549, 6, 200, d=14)
    A, B_ = (62, 124), (222, 124)
    C, E_ = [(462, 84), (462, 196), (462, 308)], [(632, 84), (632, 196), (632, 308)]
    f.add(변(A, B_, 54, 62, BLUE, 4, stroke_dasharray='9 8'))
    for i, (c, e) in enumerate(zip(C, E_), 1):
        f.add(변(c, e, 40, 40, SKY, 4), 변(B_, c, 62, 46, BLUE, 4, stroke_dasharray='10 9'), 받침('cooler', *c, 38, WHITE, BLUE, .62), 받침('equip', *e, 38, WHITE, SKY, .62))
        f.lab('', '오일 쿨러', c[0], c[1] + 38, 100, d=13.5).lab('', f'{i}호기', e[0], e[1] + 38, 90, d=13.5)
    f.add(노드(*A, 52, '새'), 노드(*B_, 60, '새'))
    f.lab('쿨러 핀 // 세척', '조치', *A, 110, t=14.5, d=13.5, mid=True).lab('쿨러 냉각 // 성능 상실', '고장', *B_, 126, t=14.5, d=13.5, mid=True)
    f.lab('', '**이을 자리**', 336, 62, 110, d=14)
    # 새로 만들면: 고장하고는 이어져도 설비와는 이어지지 않는다
    f.add(rect(1.5, 229.5, 332, 141, 16, fill=WHITE, stroke=GREY, sw=2.6), line(98, 286, 132, 286, stroke=MUTED, sw=3.4), circle(70, 286, 28, fill=WHITE, stroke=MUTED, sw=3), circle(164, 286, 32, fill=WHITE, stroke=MUTED, sw=3, stroke_dasharray='8 7'), 물건('cooler', 164, 286, .5, True), 틀림(226, 286, 13), 받침('equip', 284, 286, 32, LIGHT, None, .52))
    f.lab('', '고장', 70, 286, 60, d=13.5, mid=True).lab('', '새로 만들면 2호기와 끊긴다', 168, 332, 300, d=14)
    # 씰 키트
    y = 450
    f.add(면(0, 390, 694, 121, LIGHT, 16), circle(76, y, 32, fill=WHITE, stroke=MUTED, sw=3, stroke_dasharray='8 7'), 아이콘('question-mark', 76, y, 30, NAVY, 2.6))
    f.lab('‘씰 키트’', '점검표에 적힌 이름', 112, y, 150, t=15, d=13.5, al='l', mid=True)
    for dy, t in ((-27, '보통 씰 키트'), (27, '고온형 씰 키트')):
        f.add(line(294, y, 332, y + dy, stroke=MUTED, sw=3, stroke_dasharray='6 7'), 받침('seal', 358, y + dy, 23, WHITE, BLUE, .4))
        f.lab('', t, 382, y + dy, 150, d=14, al='l', mid=True)
    f.add(화살([(532, y), (566, y)], NAVY, sw=3, size=12), 물건('person', 598, y - 2, .62))
    f.lab('', '사람이 / 고른다', 620, y, 80, d=14, al='l', mid=True)
    f.add(번호(22, 250, 1), 번호(336, 122, 2), 번호(424, 24, 3), 번호(24, 412, 4))
    설명(f, 장)
    return f


def b09(장):
    """네 칸, 칸마다 왼쪽 그림과 오른쪽 설명. ① 뽑은 줄 242개를 코드가 모두 비교한다. ② 통째로 빠뜨린 안전 조건은 사람이 이상하다고 여기고 찾아봐야 나온다. ③ 사람이 꼭 읽는 줄 53개(파랑). ④ 나머지에서 무작위로 뽑은 5개(남색)."""
    f = Fig('b09_검토.svg')
    W2, H2 = 594, 220
    for k, (x, y) in enumerate(((0, 0), (606, 0), (0, 230), (606, 230))):
        f.add(면(x, y, W2, H2, PALE if k in (0, 2) else LIGHT, 18), rect(x + 12, y + 12, 262, H2 - 24, 12, fill=WHITE, stroke='none', sw=0), 번호(x + 18, y + 17, k + 1))
        t, d = 장['설명'][k]
        f.lab(t, 줄(d, 300, 14.5), x + 286, y + H2 / 2, 304, t=17, d=14.5, al='l', dc=INK2, mid=True)
    뽑 = {(6, 7), (10, 2), (13, 9), (17, 5), (20, 1)}

    def 막대(x0, y0, 색, px=10.6, py=13):
        n = [0, 0, 0]
        for i in range(22):
            for j in range(11):
                k = 0 if i * 11 + j < 53 else 1 if (i, j) in 뽑 else 2
                n[k] += 1
                f.add(rect(x0 + i * px, y0 + j * py, 8, 8, 2, fill=색[k], stroke='none', sw=0))
        assert n == [53, 5, 184], n
    f.lab('뽑은 줄 242개', '', 143, 14, 220, t=15)
    막대(28, 46, (SKY, SKY, SKY))
    f.add(circle(196, 138, 40, fill=WHITE, stroke=BLUE, sw=4), 아이콘('search', 196, 138, 46, BLUE, 2.2))
    x = 606 + 143
    f.lab('주 펌프를 분해해 점검하기', '', x + 10, 25, 250, t=13)
    f.add(rect(x - 114, 62, 228, 42, 8, fill=WHITE, stroke=MUTED, sw=2.8, stroke_dasharray='8 7'), 화살([(x, 110), (x, 134)], BLUE, sw=4, size=12), rect(x - 126, 140, 252, 56, 8, fill=PALE, stroke='none', sw=0))
    f.lab('안전 조건: 매뉴얼에 없음', '', x, 83, 236, t=14, tc=MUTED, mid=True).lab('', '**다른 점검에 적혀 있었다** / 정지 · 잠금 · 남은 압력 빼기', x, 168, 236, d=13.5, dc=NAVY, mid=True)
    막대(28, 276, (BLUE, GREY, GREY))
    f.add(circle(206, 356, 52, fill=WHITE, stroke=BLUE, sw=4), 물건('person', 206, 354, .92))
    f.lab('꼭 봐야 하는 줄 53개', '', 143, 244, 240, t=15, tc=BLUE)
    막대(606 + 28, 276, ('#B9DDF8', NAVY, GREY))
    f.lab('무작위로 5개', '', 606 + 143, 244, 220, t=15)
    return f.내림(28)


def b10(장):
    """네 칸: 채택 · 수정은 지식 그래프에 들어가고(파란 면), 제외는 들어가지 않고, 보류는 물어보고 정한다(회색 면). 가운데 흰 종이는 저마다의 예. 맨 아래: 읽은 줄을 고치는 법과, 안 읽은 줄을 넣는 기준."""
    f = Fig('b10_네판정.svg')
    f.add(면(0, 0, 590, 388, PALE, 22), 면(604, 0, 292, 388, LIGHT, 22), 면(908, 0, 292, 388, LIGHT, 22))
    X = (150, 440, 750, 1054)
    꼴 = (('check', BLUE), ('pencil', BLUE), ('x', MUTED), ('question-mark', NAVY))
    for k, (x, (i, c), (t, d, 법)) in enumerate(zip(X, 꼴, 장['판정']), 1):
        f.add(뜻원(x - 52, 44, 24, i, c, 채움=c != NAVY), 번호(x - 124, 24, k), rect(x - 130, 158, 260, 160, 12, fill=WHITE, stroke='none', sw=0))
        f.lab(t, '', x - 18, 44, 100, t=24, al='l', tc=c if c != NAVY else None, mid=True)
        f.lab('', d, x, 80, 284, d=14.5, dc=INK2)
        f.lab(법, '', x, 334, 284, t=16.5, tc=c if c != NAVY else None)
    x = X[0]
    f.add(rect(x - 104, 172, 208, 48, 9, fill=LIGHT, stroke='none', sw=0), rect(x - 104, 256, 208, 48, 9, fill=PALE, stroke='none', sw=0), 아이콘('equal', x, 238, 28, BLUE, 3))
    f.lab('', '“고압수는 쓰지 않는다.”', x, 196, 220, d=14, mid=True).lab('', '고압수를 쓰지 않는다', x, 280, 220, d=14, mid=True)
    f.lab('', '잠금이 걸린 상태에서 / **남은 압력을 다 뺐는지** / **확인하고** / 배관을 연다', X[1], 226, 250, d=14.5, mid=True).lab('', '파란 글: 사람이 채운 말', X[1], 288, 230, d=13, dc=MUTED)
    x = X[2]
    f.add(rect(x - 112, 170, 224, 60, 9, fill=LIGHT, stroke='none', sw=0), 화살([(x, 234), (x, 256)], MUTED, sw=3, size=11))
    f.lab('', '팬을 100 %로 24시간 / 넘게 돌리지 않는다', x, 200, 236, d=14, mid=True).lab('', '금지 사항이 아니라 / 결정표에서 감점한다', x, 285, 256, d=14, mid=True)
    x = X[3]
    f.add(물건('person', x - 56, 222, .8), 말풍선(x - 16, 176, 92, 50, (x + 2, x - 14, 238), sw=2.8, r=12), 아이콘('question-mark', x + 30, 201, 30, BLUE, 2.8))
    f.lab('', '매뉴얼을 쓴 쪽에 묻는다', x, 272, 250, d=14.5)
    f.add(면(0, 402, 1200, 96, LIGHT, 16))
    for y, k, t in ((428, 5, 장['아랫줄'][0]), (472, 6, 장['아랫줄'][1])):
        f.add(번호(30, y, k, 14))
        f.lab('', t, 60, y, 1130, d=15, al='l', dc=NAVY, mid=True)
    return f.내림(6)


# ── 바꾸기 ───────────────────────────────────────────────────────────────
def b14(장):
    """왼쪽에서 오른쪽으로 네 걸음. ① 두 판을 절마다 비교하니 8.6절만 다르다. ② 출처가 8.6절인 지식 — 조치 세 개의 완료 확인 기준 — 이 켜진다. ③ 3판 8.6절을 조치가 적힌 절과 같이 LLM에게 보내 다시 뽑고 사람이 검토한다. ④ 새 기준을 잇고, 지난 기준은 표시해 남긴다. 맨 아래: 다시 물어 확인한다."""
    f = Fig('b14_갱신.svg')
    X = (0, 308, 616, 924)
    for k, x in enumerate(X):
        f.add(면(x, 0, 276, 274, PALE if k % 2 == 0 else LIGHT, 18), 번호(x + 22, 22, k + 1))
        if k:
            f.add(화살([(x - 29, 137), (x - 4, 137)], NAVY, sw=4, size=13))
        설명하나(f, k + 1, *장['설명'][k], x, 284, 276)
    for x, t, 색 in ((22, '2판', NAVY), (150, '3판', BLUE)):
        f.add(종이(x, 40, 106, 224, 16, edge=색, sw=3), 글줄(x + 12, 78, 80, 1, 12), rect(x + 1.5, 90, 103, 152, 0, fill=옅파 if 색 == BLUE else LIGHT, stroke='none', sw=0), 글줄(x + 12, 253, 80, 1, 12))
        f.lab(t, '', x + 34, 42, 60, t=15, tc=색)
        f.lab('8.6절', '15분 동안 / 55 ℃ 아래 / 경보 꺼짐' + (' / **냉각 효율이** / **안 떨어짐**' if 색 == BLUE else ''), x + 53, 90, 112, t=14, d=13, dc=NAVY)
    f.add(circle(139, 166, 15, fill=WHITE, stroke=BLUE, sw=3), 아이콘('equal-not', 139, 166, 20, BLUE, 2.6))
    x = 308
    f.add(rect(x + 8, 78, 88, 58, 8, fill=WHITE, stroke=BLUE, sw=3))
    f.lab('출처', '2판 8.6절', x + 52, 107, 90, t=14, d=13, tc=BLUE, dc=NAVY, mid=True)
    for y in (62, 107, 152):
        f.add(path(f'M {x + 98},107 C {x + 116},107 {x + 104},{y} {x + 122},{y}', stroke=BLUE, sw=3.4), 알약(x + 124, y - 17, 144, 34))
        f.lab('완료 확인 기준', '', x + 196, y, 160, t=14, tc=WHITE, mid=True)
    f.lab('', '조치 세 개의 것', x + 193, 172, 160, d=13.5, dc=BLUE)
    f.add([rect(x + 120, y, 146, 24, 12, fill=GREY, stroke='none', sw=0) for y in (208, 238)])
    f.lab('', '나머지 지식', x + 68, 235, 110, d=13.5, dc=MUTED, mid=True)
    x = 616
    f.add(종이(x + 16, 46, 82, 74, 13, edge=BLUE, sw=2.8), 종이(x + 108, 46, 82, 74, 13, sw=2.8), 화살([(x + 196, 84), (x + 212, 84)], NAVY, sw=3, size=10), 로봇(x + 242, 90, .66))
    f.lab('', '**3판** / **8.6절**', x + 57, 86, 90, d=14, dc=BLUE, mid=True).lab('', '조치가 / 적힌 절', x + 149, 86, 90, d=14, dc=INK2, mid=True)
    f.add(화살([(x + 242, 120), (x + 242, 144)], BLUE, sw=4, size=12), [rect(x + 206, 152 + i * 18, 58, 11, 4, fill=BLUE, stroke='none', sw=0) for i in range(3)], 화살([(x + 196, 176), (x + 150, 176)], NAVY, sw=3, size=12), 물건('person', x + 100, 176, .86), 표시(x + 128, 204, 13))
    f.lab('', '새 줄 셋', x + 235, 206, 90, d=13.5).lab('', '사람이 검토한다', x + 104, 222, 160, d=14)
    x = 924
    h = (x + 52, 140)
    f.add(변(h, (x + 122, 84), 47, 16, BLUE, 4), 변(h, (x + 122, 198), 47, 16, GREY, 4), 겹고리(*h, 41), 점노드(x + 122, 84, 15, '강조'), 점노드(x + 122, 198, 15, '흐림'), 아이콘('history', x + 122, 198, 20, NAVY, 2.4))
    f.lab('팬 최대 // 운전', '', *h, 84, t=13.5, tc=BLUE, mid=True).lab('3판 기준', '답에 나온다', x + 136, 84, 116, t=15, d=13.5, al='l', dc=INK2, mid=True).lab('2판 기준', '표시해 남긴다', x + 136, 198, 116, t=15, d=13.5, al='l', tc=MUTED, mid=True)
    f.add(면(0, 448, 1200, 48, LIGHT, 14), 뜻원(32, 472, 15, 'message-question', BLUE))
    f.lab('', 장['끝말'], 56, 472, 1120, d=15, al='l', dc=NAVY, mid=True)
    return f.내림(8)


def b용어(장):
    """왼쪽 단은 자료를 고르고 준비할 때, 오른쪽 단은 뽑아서 넣고 고칠 때 나온 말. 배운 차례대로 일곱씩(4회차 교재의 용어 장과 같은 말)."""
    return 용어장(Fig('b용어.svg'), 장['머리들'], 장['단들'])
