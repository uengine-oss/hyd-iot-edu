"""이론 교재의 자주 쓰는 짜임. 핵심이 넓은 자리, 예시는 오른쪽 좁은 칸이나 아래 띠 — 예시를 가려도 설명이 통해야 한다.
짜임을 먼저 고르고 내용을 끼우지 않는다. 그 장이 말하려는 것에 맞는 것이 없으면 꼴.py의 조각(판 · 글 · 표 · 창 · 말 · 노드 · 잇)으로 새로 그린다."""
from 꼴 import *   # noqa: F401,F403

예x, 예w = 800, 400          # 오른쪽 예시 칸


def 머리글(f, 칸들):
    for x, t in 칸들:
        글(f, t, x, 16, 'bm', 400)


def 예칸(f, y, h, t, 꼴=''):
    판(f, 예x, y, 예w, h)
    글(f, t, 예x + 14, y + h / 2, 꼴, 예w - 26)


def 맺음(f, t, y=412, 칸=False):
    """그림 아래의 한 줄. 칸이면 테두리 안에."""
    if 칸:
        판(f, 0, y - 25, 1200, 50, '흰')
    글(f, t, 600, y, 'b', 1170, al='c')


def 줄셋(f, 셋, h=114, y0=44, 번=False, 틈=14):
    """핵심 줄(제목 · 설명)과 같은 줄의 예. 셋 = (아이콘 또는 None, 제목, 설명, 예)."""
    for i, (k, t, d, 예) in enumerate(셋):
        y = y0 + i * (h + 틈)
        판(f, 0, y, 776, h, '파')
        x = 14
        if 번:
            번호(f, i + 1, 52, y + h / 2)
            x = 92
        elif k:
            f.add(circle(66, y + h / 2, 34, fill=WHITE, stroke='none', sw=0), 아이콘(k, 66, y + h / 2, 36, BLUE, 1.7))
            x = 112
        글(f, t, x, y + h / 2 - 19, 'i', 640)
        글(f, d, x, y + h / 2 + 19, '', 650)
        if 예:
            예칸(f, y, h, 예)


def 단셋(f, 셋, y0=0, h=186, 예y=None, 잇개='→', 예머='예시', 예h=112):
    """나란한 걸음 셋(또는 넷)과 그 아래 예 띠. 셋 = (아이콘, 제목, 설명, 예, 켬)."""
    n = len(셋); 틈 = 44; w = (1200 - 틈 * (n - 1)) / n; 예y = 예y or y0 + h + 46
    글(f, 예머, 12, 예y - 22, 'bm', 400)
    for i, (k, t, d, 예, 켬) in enumerate(셋):
        x = i * (w + 틈)
        판(f, x, y0, w, h, '파' if 켬 else '흰')
        f.add(circle(x + w / 2, y0 + 54, 34, fill=WHITE if 켬 else 볼, stroke='none', sw=0), 아이콘(k, x + w / 2, y0 + 54, 36, BLUE, 1.7))
        글(f, t, x + w / 2, y0 + 114, 'ip' if 켬 else 'i', w - 8, al='c')
        글(f, d, x + w / 2, y0 + 152, '', w - 8, al='c')
        판(f, x, 예y, w, 예h)
        글(f, 예, x + w / 2, 예y + 예h / 2, 'b' if 켬 else '', w - 8, al='c')
        if i:
            f.add(화살([(x - 틈 + 7, y0 + h / 2), (x - 7, y0 + h / 2)], BLUE, sw=3.2, size=12))


def 셋잇기(f, 머, 셋, 작게=True):
    """왼쪽 흰 칸 → 가운데 파란 칸, 오른쪽 예. 셋 = (왼, 가운데, 예)."""
    머리글(f, 머)
    for i, (문, 일, 예) in enumerate(셋):
        y = 44 + i * 128
        판(f, 0, y, 360, 114, '흰')
        글(f, 문, 14, y + 57, 'i', 340)
        f.add(화살([(370, y + 57), (406, y + 57)], BLUE, sw=3.2, size=13))
        판(f, 416, y, 382, 114, '파')
        글(f, 일, 430, y + 57, 'ip', 360)
        판(f, 820, y, 380, 114)
        글(f, 예, 832, y + 57, 's' if 작게 else '', 366)


def 이름줄(f, 머, 줄들, h=70, 틈=8, 이름w=290):
    """이름(영어) · 뜻 · 예를 한 줄씩. 줄 = (이름, 영어, 뜻, 예)."""
    머리글(f, ((26, 머[0]), (이름w + 36, 머[1]), (826, 머[2])))
    for i, (t, 영, d, 예) in enumerate(줄들):
        y = 40 + i * (h + 틈)
        판(f, 0, y, 776, h, '파')
        글(f, t, 14, y + h / 2, 'ip', 이름w)
        if 영:
            글(f, 영, 18 + 폭(t, 이) + 12, y + h / 2 + 2, 'm', 이름w)
        글(f, d, 이름w + 24, y + h / 2, 'b', 750 - 이름w)
        판(f, 예x, y, 예w, h)
        글(f, 예, 예x + 14, y + h / 2, '', 372)


def 둘견줌(f, 왼, 오, 예머, 줄들, h=100, 틈=12):
    """두 방식을 나란히 비교한 표와 예. 줄 = (기준, 왼, 오, 예)."""
    for x, w, t, 켬 in ((190, 280, 왼, 0), (486, 290, 오, 1)):
        글(f, t, x + w / 2, 18, 'ip' if 켬 else 'i', w, al='c')
    글(f, 예머, 826, 18, 'bm', 370)
    for i, (물, a, b_, 예) in enumerate(줄들):
        y = 46 + i * (h + 틈)
        글(f, 물, 12, y + h / 2, 'b', 172)
        판(f, 190, y, 280, h)
        글(f, a, 330, y + h / 2, '', 276, al='c')
        판(f, 486, y, 290, h, '파')
        글(f, b_, 631, y + h / 2, '', 286, al='c')
        예칸(f, y, h, 예)


def 변화(f, 전, 후, 오른, 아래둘):
    """왼쪽: 전에는 → 지금은. 오른쪽: 근거 둘. 아래: AI가 하는 일과 사람이 하는 일."""
    for x, 머, (t, d), 켬 in ((0, '전에는', 전, 0), (392, '지금은', 후, 1)):
        판(f, x, 0, 360, 256, '파' if 켬 else '회')
        글(f, 머, x + 14, 34, 'bp' if 켬 else 'bm', 200)
        f.add(circle(x + 180, 104, 40, fill=WHITE, stroke='none', sw=0), 로봇(x + 180, 109, .86))
        글(f, t, x + 180, 178, 'ip' if 켬 else 'i', 350, al='c')
        글(f, d, x + 180, 214, 'm', 354, al='c')
    f.add(화살([(364, 128), (388, 128)], BLUE, sw=3.2, size=12))
    for i, (t, d) in enumerate(오른):
        y = i * 132
        판(f, 776, y, 424, 124, '흰')
        글(f, t, 792, y + 42, 'bm', 400)
        글(f, d, 792, y + 82, 'i', 400)
    판(f, 0, 280, 1200, 134, '흰')
    for x, (k, t, d) in zip((0, 600), 아래둘):
        f.add(circle(x + 66, 347, 34, fill=볼, stroke='none', sw=0), 아이콘(k, x + 66, 347, 36, BLUE, 1.7))
        글(f, t, x + 112, 328, 'ip' if x else 'i', 400)
        글(f, d, x + 112, 366, 'b' if x else '', 470)
    f.add(line(600, 304, 600, 390, stroke=선, sw=1.8))


def 할말셋(f, 셋, 머=('할 일', 'AI에게 할 말')):
    """할 일 셋과 AI에게 그대로 할 말. 셋 = (제목, 설명, 말)."""
    머리글(f, ((26, 머[0]), (596, 머[1])))
    for i, (t, d, 말_) in enumerate(셋):
        y = 44 + i * 128
        판(f, 0, y, 550, 114, '파')
        번호(f, i + 1, 48, y + 57)
        글(f, t, 86, y + 38, 'i', 450)
        글(f, d, 86, y + 76, '', 450)
        말(f, 말_, 574, y, '손님', 626, 114)


def 막대(f, x, y, w, 값, 모두, h=34, 파=True):
    """값/모두를 가로 막대로."""
    f.add(rect(x, y - h / 2, w, h, h / 2, fill='#E4E9EF', stroke='none', sw=0))
    if 값:
        폭_ = w * 값 / 모두
        f.add(rect(x, y - h / 2, 폭_, h, min(h, 폭_) / 2, fill=BLUE if 파 else '#8FA3B8', stroke='none', sw=0))


# ── 물건 그림(예시가 전기차 공장일 때) ─────────────────────────────────────────────
옅은 = '#A9B6C6'


def 차(x, y, s=1.0, 꼴='파'):
    """옆에서 본 차. 파 = 바로 보낼 수 있는 차 · 회 = 주인이 정해진 차 · 점 = 검사 전."""
    c, 몸 = {'파': (NAVY, SKY), '회': (옅은, '#E4E9EF'), '점': (NAVY, WHITE)}[꼴]
    p = lambda a, b: f'{x + a * s:.1f},{y + b * s:.1f}'   # noqa: E731
    return [path(f'M {p(-48, 12)} L {p(-48, -2)} Q {p(-48, -8)} {p(-40, -9)} L {p(-26, -11)} L {p(-12, -26)} Q {p(-9, -29)} {p(-4, -29)} L {p(14, -29)} Q {p(19, -29)} {p(23, -25)} L {p(34, -11)} Q {p(48, -9)} {p(48, 2)} L {p(48, 12)} Z', fill=몸, stroke=c, sw=2.2),
            path(f'M {p(-19, -11)} L {p(-9, -22)} L {p(3, -22)} L {p(3, -11)} Z', fill=WHITE, stroke=c, sw=1.6), path(f'M {p(9, -11)} L {p(9, -22)} L {p(14, -22)} L {p(25, -11)} Z', fill=WHITE, stroke=c, sw=1.6),
            [circle(x + d * s, y + 12 * s, 9 * s, fill=WHITE, stroke=c, sw=2.4) for d in (-27, 27)]]


def 나르미(x, y, s=1.0, 짐=True):
    """배터리를 나르는 로봇. (x, y)는 몸통 가운데."""
    o = [rect(x - 46 * s, y - 12 * s, 92 * s, 26 * s, 8 * s, fill=WHITE, stroke=NAVY, sw=2.2), rect(x + 16 * s, y - 5 * s, 22 * s, 10 * s, 5 * s, fill=BLUE, stroke='none', sw=0),
         [circle(x + d * s, y + 17 * s, 7 * s, fill=WHITE, stroke=NAVY, sw=2.4) for d in (-27, 27)]]
    if 짐:
        o += [rect(x - 34 * s, y - 44 * s, 60 * s, 30 * s, 4 * s, fill=SKY, stroke=NAVY, sw=2.2), rect(x - 24 * s, y - 50 * s, 10 * s, 6 * s, 1, fill=NAVY, stroke='none', sw=0), rect(x + 6 * s, y - 50 * s, 10 * s, 6 * s, 1, fill=NAVY, stroke='none', sw=0), 아이콘('bolt', x - 4 * s, y - 29 * s, 20 * s, NAVY, 1.9)]
    return o
