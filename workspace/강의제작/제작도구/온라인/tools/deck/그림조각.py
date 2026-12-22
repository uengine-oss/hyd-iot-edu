"""교재 그림에 디테일을 더하는 물건 조각 — 새꼴.py 위에 얹어 모든 회차가 가져다 쓴다: from 그림조각 import *

왜 있나: 동그라미나 네모에 「원인 1」 같은 글자만 넣은 그림을 사용자가 단조롭다고 했다(2026-12-22 「원안에 글자 딸랑이런게 아니라」 · 「이런 단조로움을 좀 더 가공해봐」).
그 자리에 그 장이 말하는 물건을 그려 넣는다. 그림체는 앞 회차 교재 그대로다 — 덱의 색을 납작하게 칠하고 남색 · 파란 선으로 그린다. 그림자와 명암을 넣은 판은
「아니야 기존스타일을 유지하면서 디테일만 더해봐」를 들었다. 언제 · 어떻게 쓰는지는 「덱과실라버스」 「화면을 다 지은 뒤」가 갖는다.

- 그리기: 새꼴.py 처럼 f = Fig('새_12_이름.svg'); f.add(쿨러(…)); f.lab(…). f.add 는 겹친 목록도 받는다. 글자는 그림에 넣지 않고 f.lab 으로 얹는다.
- 새 물건이 필요하면 여기에 함수로 더하고 아래 견본 목록에 한 줄 적는다. 회차마다 따로 그리면 같은 물건이 회차마다 다르게 생긴다.
- 고치면서 보기: PYTHONUTF8=1 <py> 그림조각.py 보기 <그림 파일.py> 12 5 → 그 파일 옆 렌더/그림만_NN.png(5초쯤, 글자 자리는 어림 — 마지막에는 PPTX로 지어 본다)
- 견본 페이지: PYTHONUTF8=1 <py> 그림조각.py 견본 → workspace/강의제작/지침/본보기_교재그림/견본.html
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from 새꼴 import *   # noqa: E402,F401,F403
import 새꼴 as _새꼴  # noqa: E402

옅은글 = '#DCEBFA'      # 파란 면 위의 설명 글


class Fig(_새꼴.Fig):
    """조각을 겹친 목록으로 넣어도 되게 한 것."""
    def add(self, *xs):
        for x in xs:
            if isinstance(x, (list, tuple)):
                self.add(*x)
            elif x:
                self.body.append(x)
        return self


def 표시(cx, cy, r=14, 꼴='check', fill=BLUE):
    return [circle(cx, cy, r, fill=fill, stroke='none', sw=0), 아이콘(꼴, cx, cy, r * 1.35, WHITE, 2.6)]


def 판(x, y, w, h, fill=WHITE, r=12):
    return rect(x, y, w, h, r, fill=fill, stroke='none', sw=0)


def 번호(n, x, y, r=15, fill=BLUE):
    return [circle(x, y, r, fill=fill, stroke='none', sw=0), 아이콘(f'number-{n}', x, y, r * 1.25, WHITE, 2.6)]


def 길화살(d, 끝, 각, color=BLUE, sw=4.5, size=16):
    """휜 화살표. d는 촉 앞에서 끝나는 길, 각은 들어가는 방향(도)."""
    return [path(d, stroke=color, sw=sw), _새꼴.head(*끝, math.radians(각), color, size)]


def 창(x, y, w, h, 띠=30, fill=WHITE, 띠색=LIGHT, 선=GREY, 점=GREY, r=14):
    """프로그램 창: 제목 줄과 점 셋."""
    return [rect(x, y, w, h, r, fill=fill, stroke=선, sw=2.5), path(f'M {x + 1},{y + 띠} L {x + 1},{y + r} A {r} {r} 0 0 1 {x + r},{y + 1} L {x + w - r},{y + 1} A {r} {r} 0 0 1 {x + w - 1},{y + r} L {x + w - 1},{y + 띠} Z', fill=띠색, stroke='none', sw=0),
            [circle(x + 18 + i * 14, y + 띠 / 2, 4, fill=점, stroke='none', sw=0) for i in range(3)]]


def 말풍선(x, y, w, h, 선=NAVY, fill=WHITE, r=16):
    """왼쪽으로 꼬리가 난 말풍선(4회차 교재의 말풍선과 같은 선)."""
    t = y + h / 2
    return path(f'M {x + r},{y} L {x + w - r},{y} A {r} {r} 0 0 1 {x + w},{y + r} L {x + w},{y + h - r} A {r} {r} 0 0 1 {x + w - r},{y + h} L {x + r},{y + h} A {r} {r} 0 0 1 {x},{y + h - r} L {x},{t + 9} L {x - 15},{t} L {x},{t - 9} L {x},{y + r} A {r} {r} 0 0 1 {x + r},{y} Z', stroke=선, sw=3, fill=fill)


# ── 물건(1회차 설비 그림과 같은 그림체) ─────────────────────────────────
def 쿨러(x, y, w, h, 먼지=False, 선=NAVY, 관=True, sw=3):
    """오일 쿨러: 얇은 핀과 그 사이를 도는 관. 먼지면 아래쪽에 먼지가 끼어 있다."""
    n = max(6, round(w / 7))
    o = [rect(x, y, w, h, min(6, h * .12), fill=WHITE, stroke=선, sw=sw)]
    o += [line(x + 6 + i * (w - 12) / (n - 1), y + 5, x + 6 + i * (w - 12) / (n - 1), y + h - 5, stroke=GREY, sw=1.8) for i in range(n)]
    if 관:
        a, b = x + w * .2, x + w * .8
        k = h / 5
        o.append(path(f'M {x},{y + k} L {b},{y + k} A {k / 2} {k / 2} 0 0 1 {b},{y + 2 * k} L {a},{y + 2 * k} A {k / 2} {k / 2} 0 0 0 {a},{y + 3 * k} L {b},{y + 3 * k} A {k / 2} {k / 2} 0 0 1 {b},{y + 4 * k} L {x},{y + 4 * k}', stroke=BLUE if 선 == NAVY else 선, sw=sw * .9))
    if 먼지:
        회 = '#8D99AB' if 선 == NAVY else 선
        for a, b, r in ((.1, .9, .075), (.23, .84, .095), (.38, .9, .1), (.53, .85, .095), (.68, .91, .09), (.82, .85, .09), (.93, .92, .06), (.15, .72, .06), (.31, .69, .07), (.47, .71, .06), (.62, .7, .07), (.77, .7, .06), (.9, .74, .05)):
            o.append(circle(x + w * a, y + h * b, w * r, fill=GREY if 선 == NAVY else LIGHT, stroke=회, sw=1.8))
        o += [circle(x + w * a, y + h * b, w * r, fill=회, stroke='none', sw=0) for a, b, r in ((.2, .52, .028), (.42, .5, .034), (.58, .55, .024), (.72, .46, .03), (.34, .36, .022), (.85, .55, .026), (.52, .3, .02))]
    return o


def 팬(cx, cy, r, 선=NAVY, 날=SKY, sw=3, rot=20):
    o = [circle(cx, cy, r, fill=WHITE, stroke=선, sw=sw)]
    o += [_새꼴.ellipse(cx, cy - r * .5, r * .22, r * .38, fill=날, stroke=선, sw=sw * .75, transform=f'rotate({rot + i * 90} {cx} {cy})') for i in range(4)]
    return o + [circle(cx, cy, r * .16, fill=선, stroke='none', sw=0)]


def 벨트팬(cx, cy, k=1.0, 선=NAVY, sw=2.6):
    """팬 구동 불량: 모터와 팬을 잇는 벨트가 늘어져 미끄러진다."""
    a = lambda v: v * k      # noqa: E731
    return [rect(cx + a(10), cy + a(2), a(26), a(20), a(4), fill=GREY if 선 != NAVY else PALE, stroke=선, sw=sw), [line(cx + a(17 + i * 6), cy + a(7), cx + a(17 + i * 6), cy + a(17), stroke=선, sw=1.8) for i in range(3)],
            팬(cx - a(15), cy, a(21), 선, SKY if 선 == NAVY else LIGHT, sw), path(f'M {cx - a(15)},{cy - a(6)} L {cx + a(23)},{cy - a(10)}', stroke=선, sw=sw), path(f'M {cx - a(15)},{cy + a(6)} C {cx - a(2)},{cy + a(24)} {cx + a(14)},{cy + a(18)} {cx + a(23)},{cy - a(1)}', stroke=선, sw=sw),
            circle(cx + a(23), cy - a(5.5), a(5.5), fill=WHITE, stroke=선, sw=sw)]


def 더위(cx, cy, k=1.0, 선=NAVY, sw=2.8):
    """주변 온도 상승: 온도계와 더운 공기."""
    a = lambda v: v * k      # noqa: E731
    물 = SKY if 선 == NAVY else LIGHT
    x = cx - a(13)
    return [rect(x - a(6.5), cy - a(26), a(13), a(42), a(6.5), fill=WHITE, stroke=선, sw=sw), circle(x, cy + a(17), a(10.5), fill=물, stroke=선, sw=sw), line(x, cy + a(12), x, cy - a(15), stroke=물, sw=a(6)),
            [line(x + a(10), cy + a(v), x + a(15), cy + a(v), stroke=선, sw=2) for v in (-18, -9, 0)],
            [path(f'M {cx + a(v)},{cy + a(14)} C {cx + a(v - 7)},{cy + a(5)} {cx + a(v + 7)},{cy - a(5)} {cx + a(v)},{cy - a(14)}', stroke=물 if 선 == NAVY else 선, sw=sw * 1.2) for v in (13, 24)]]


def 원인그림(n, cx, cy, k=1.0, 흐림=False):
    선 = '#A9B4C2' if 흐림 else NAVY
    return {1: 쿨러(cx - 26 * k, cy - 20 * k, 52 * k, 40 * k, True, 선, False, 2.6), 2: 더위(cx + 1, cy + 2 * k, k, 선), 3: 벨트팬(cx - 5 * k, cy, k, 선)}[n]


def 작은그래프(cx, cy, k=1.0):
    P = ((-20, 4, 11), (18, -20, 8), (24, 4, 8), (16, 27, 8))
    q = [(cx + a * k, cy + b * k, r * k) for a, b, r in P]
    return [[line(q[0][0], q[0][1], a, b, stroke=BLUE, sw=2.8) for a, b, _ in q[1:]], [circle(a, b, r, fill=BLUE if not i else SKY, stroke='none', sw=0) for i, (a, b, r) in enumerate(q)]]


def 계기(cx, cy, r):
    return [circle(cx, cy, r, fill=WHITE, stroke=NAVY, sw=3), [line(cx + r * .62 * math.cos(math.radians(a)), cy + r * .62 * math.sin(math.radians(a)), cx + r * .78 * math.cos(math.radians(a)), cy + r * .78 * math.sin(math.radians(a)), sw=2.2) for a in (-160, -125, -90, -55, -20)],
            line(cx, cy + r * .12, cx - r * .38, cy - r * .36, stroke=BLUE, sw=3.4), circle(cx, cy + r * .12, r * .13, fill=NAVY, stroke='none', sw=0)]


def 돋보기기록(cx, cy, k=1.0):
    a = lambda v: v * k      # noqa: E731
    return [종이(cx - a(24), cy - a(29), a(42), a(54), a(11), edge=NAVY, sw=2.8), 글줄(cx - a(16), cy - a(12), a(26), 3, a(10), color=SKY, h=4), circle(cx + a(12), cy + a(12), a(13), fill=WHITE, stroke=NAVY, sw=3.4), line(cx + a(22), cy + a(22), cx + a(31), cy + a(31), sw=5.5)]


def 솔(cx, cy, k=1.0):
    """핀을 닦는 솔."""
    a = lambda v: v * k      # noqa: E731
    return [쿨러(cx - a(30), cy - a(20), a(40), a(42), False, NAVY, False, 2.6), line(cx + a(33), cy - a(28), cx + a(20), cy - a(6), stroke=NAVY, sw=6), poly([(cx + a(8), cy - a(8)), (cx + a(28), cy + a(4)), (cx + a(22), cy + a(13)), (cx + a(2), cy + a(1))], fill=BLUE),
            [line(cx + a(3 + i * 4.6), cy + a(3.5 + i * 2.8), cx + a(-1 + i * 4.6), cy + a(12 + i * 2.8), stroke=NAVY, sw=2) for i in range(5)]]


def 시계(cx, cy, r, 시, 분):
    a, b = math.radians((시 % 12 + 분 / 60) * 30 - 90), math.radians(분 * 6 - 90)
    return [circle(cx, cy, r, fill=WHITE, stroke=NAVY, sw=3), line(cx, cy, cx + r * .42 * math.cos(a), cy + r * .42 * math.sin(a), sw=3), line(cx, cy, cx + r * .62 * math.cos(b), cy + r * .62 * math.sin(b), stroke=BLUE, sw=2.6)]


def 부하(x, y, 전, 후, h=118):
    """펌프 부하 막대: 전에서 후로 내려간 만큼을 옅게 남긴다."""
    return [rect(x, y, 32, h, 7, fill=WHITE, stroke=NAVY, sw=3), rect(x + 4, y + 4 + (h - 8) * (1 - 전), 24, (h - 8) * 전, 4, fill=PALE, stroke='none', sw=0), rect(x + 4, y + 4 + (h - 8) * (1 - 후), 24, (h - 8) * 후, 4, fill=SKY, stroke='none', sw=0), arrow([(x + 48, y + 4 + (h - 8) * (1 - 전)), (x + 48, y + 8 + (h - 8) * (1 - 후))], NAVY, sw=4, size=13)]

def 책더미(cx, 가운데, k=1.0):
    """LLM이 학습한 많은 글."""
    return [[rect(cx + (x - 508) * k, 가운데 + (y - 192) * k, w * k, 15 * k, 4 * k, fill=c, stroke=NAVY, sw=2.6), line(cx + (x - 494) * k, 가운데 + (y - 191) * k, cx + (x - 494) * k, 가운데 + (y - 178) * k, sw=2.2)] for x, y, w, c in ((464, 200, 88, SKY), (470, 185, 78, WHITE), (460, 170, 86, PALE))]


def 코드창(x, y, w, h, 강조=()):
    """우리가 짠 코드: 남색 창에 색 줄. 강조 = 밝게 칠할 줄 번호(0부터, 25 간격)."""
    색 = {'k': SKY, 'w': WHITE, 'm': '#7F99BA'}
    줄들 = ((0, 'k52 w70'), (1, 'm34 w88'), (1, 'k40 w46 m30'), (2, 'w104'), (2, 'k30 w60'), None, (0, 'k52 w48 m36'), (1, 'w92'), (1, 'k44 w70'), (2, 'm76 w32'), None, (0, 'k36 w84'), (1, 'w62 m44'))
    o = [rect(x, y, w, h, 16, fill=NAVY, stroke='none', sw=0), [circle(x + 20 + i * 15, y + 18, 4.5, fill='#5E7FA8', stroke='none', sw=0) for i in range(3)], line(x + 3, y + 36, x + w - 3, y + 36, stroke='#34507A', sw=2)]
    수 = int((h - 60) // 25)
    o += [판(x + 10, y + 50 + i * 25, w - 20, 28, '#254673', 6) for i in 강조]
    for i in range(min(수, len(줄들))):
        yy = y + 64 + i * 25
        o.append(circle(x + 22, yy, 2.4, fill='#5E7FA8', stroke='none', sw=0))
        xx = x + 42 + (줄들[i][0] * 18 if 줄들[i] else 0)
        for t in (줄들[i][1].split() if 줄들[i] else ()):
            폭 = min(int(t[1:]), x + w - 14 - xx)
            if 폭 > 8:
                o.append(rect(xx, yy - 4, 폭, 8, 4, fill=색[t[0]], stroke='none', sw=0))
            xx += int(t[1:]) + 8
    return o


def 값그래프(점, 밑, 기준=None, 끝점=True):
    """잰 값이 시간에 따라 가는 줄. 아래는 옅게 칠하고, 기준은 남색 점선."""
    return [poly([*점, (점[-1][0], 밑), (점[0][0], 밑)], fill=PALE), line(점[0][0], 기준, 점[-1][0], 기준, stroke=NAVY, sw=2.5, stroke_dasharray='7 6') if 기준 else '',
            path('M ' + ' L '.join(f'{x:.1f},{y}' for x, y in 점), stroke=BLUE, sw=4.2), circle(*점[-1], 6, fill=WHITE, stroke=BLUE, sw=4) if 끝점 else '']


# ── 견본 · 미리 보기 ────────────────────────────────────────────────────
견본목록 = [      # (묶음, 부르는 꼴, 무엇에 쓰나, 그리는 함수(200 × 130 칸))
    ('설비', '쿨러(x, y, w, h)', '오일 쿨러', lambda: 쿨러(50, 25, 100, 80)), ('설비', '쿨러(…, 먼지=True)', '핀에 먼지가 낀 쿨러', lambda: 쿨러(50, 25, 100, 80, True)), ('설비', '팬(cx, cy, r)', '쿨러 팬', lambda: 팬(100, 65, 44)),
    ('설비', '벨트팬(cx, cy, k)', '팬 구동 불량(벨트가 늘어짐)', lambda: 벨트팬(92, 62, 1.9)), ('설비', '더위(cx, cy, k)', '주변 온도 상승', lambda: 더위(100, 66, 1.9)), ('설비', '솔(cx, cy, k)', '핀 세척', lambda: 솔(98, 68, 1.7)),
    ('설비', '계기(cx, cy, r)', '값을 잰다', lambda: 계기(100, 65, 42)), ('설비', '부하(x, y, 전, 후)', '얼마나 낮추나', lambda: 부하(70, 8, .94, .6, 112)),
    ('자료와 화면', '창(x, y, w, h)', '글이나 화면을 보여 줄 때', lambda: [창(24, 14, 152, 104), 글줄(42, 62, 116, 3, 15)]), ('자료와 화면', '코드창(x, y, w, h, 강조)', '우리가 짠 코드', lambda: 코드창(30, 4, 140, 122, (1,))), ('자료와 화면', '값그래프(점, 밑, 기준)', '잰 값과 기준', lambda: 값그래프([(24, 30), (54, 26), (82, 34), (104, 60), (128, 88), (152, 92), (176, 90)], 116, 62)),
    ('자료와 화면', '돋보기기록(cx, cy, k)', '결과를 본다', lambda: 돋보기기록(98, 64, 1.7)), ('자료와 화면', '작은그래프(cx, cy, k)', '지식 그래프', lambda: 작은그래프(98, 62, 1.8)), ('자료와 화면', '통(cx, cy, w, h)', '저장소', lambda: 통(100, 65, 84, 92)), ('자료와 화면', '책더미(cx, 가운데, k)', '학습한 많은 글', lambda: 책더미(100, 65, 1.3)), ('자료와 화면', '시계(cx, cy, r, 시, 분)', '언제', lambda: 시계(100, 65, 44, 3, 10)),
    ('사람과 표시', '로봇(cx, cy, s)', 'LLM', lambda: 로봇(100, 74, 1.5)), ('사람과 표시', '사람(cx, cy, s)', '정하거나 승인하는 사람', lambda: 사람(100, 58, 1.3)), ('사람과 표시', '말풍선(x, y, w, h)', 'LLM이나 사람의 말', lambda: [말풍선(40, 32, 140, 66), 글줄(62, 56, 96, 2, 16)]),
    ('사람과 표시', "표시(cx, cy, r, 'check' · 'x')", '맞음 · 아님', lambda: [표시(68, 65, 26), 표시(134, 65, 26, 'x', MUTED)]), ('사람과 표시', '번호(n, x, y, r)', '차례', lambda: [번호(1, 60, 65, 24), 번호(2, 140, 65, 24, NAVY)]), ('사람과 표시', '길화살(d, 끝, 각)', '휘어 돌아가는 화살표', lambda: 길화살('M 170,30 L 170,72 A 24 24 0 0 1 146,96 L 52,96', (38, 96), 180, sw=5, size=17)),
]


def _줄(xs):
    o = []
    for x in xs if isinstance(xs, (list, tuple)) else [xs]:
        o += _줄(x) if isinstance(x, (list, tuple)) else [x] if x else []
    return o


def 견본():
    """단조로운 그림과 디테일을 더한 그림의 짝(지침/본보기_교재그림/의 앞_NN · 뒤_NN.webp) + 조각마다의 생김새와 부르는 꼴."""
    import base64
    import html
    자리 = HERE.parents[3] / '지침/본보기_교재그림'
    짝 = sorted(int(p.stem[2:]) for p in 자리.glob('뒤_*.webp'))
    담 = lambda p: 'data:image/webp;base64,' + base64.b64encode((자리 / p).read_bytes()).decode()      # noqa: E731 — 파일 하나로 열리게
    o = ['<h2>같은 장, 같은 그림체인데 물건을 그려 넣었다</h2>']
    for n in 짝:
        앞 = (자리 / f'앞_{n:02d}.webp').is_file()
        o.append('<div class="pair">' + (f'<figure><img src="{담(f"앞_{n:02d}.webp")}" alt="처음 판"><figcaption>처음 판</figcaption></figure>' if 앞 else '') + f'<figure class="{"" if 앞 else "one"}"><img src="{담(f"뒤_{n:02d}.webp")}" alt="디테일을 더한 판"><figcaption>디테일을 더한 판</figcaption></figure></div>')
    for 묶음 in dict.fromkeys(x[0] for x in 견본목록):
        o.append(f'<h2>{묶음}</h2><div class="grid">' + ''.join(f'<div><svg viewBox="0 0 200 130">{"".join(_줄(g()))}</svg><b>{html.escape(뜻)}</b><code>{html.escape(꼴)}</code></div>' for m, 꼴, 뜻, g in 견본목록 if m == 묶음) + '</div>')
    css = 'body{margin:0;background:#fff;color:#13294B;font:17px/1.7 "Malgun Gothic","맑은 고딕",sans-serif;word-break:keep-all}main{max-width:1240px;margin:0 auto;padding:28px 20px 80px}h1{font-size:27px;margin:0 0 6px}h2{font-size:21px;margin:52px 0 14px}.pair{display:grid;grid-template-columns:1fr 1.6fr;gap:18px;align-items:end;margin:0 0 34px}figure{margin:0}.one{grid-column:1/3}img{width:100%;border:1px solid #dde3ea;border-radius:10px;display:block}figcaption{color:#556175;font-size:15px;margin-top:6px}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(205px,1fr));gap:16px}.grid div{border:1px solid #dde3ea;border-radius:12px;padding:12px 14px}.grid svg{width:100%;display:block}.grid b{display:block;margin-top:6px}code{font:14px/1.5 Consolas,"Malgun Gothic",monospace;color:#1A6FC4}@media(max-width:700px){.pair{grid-template-columns:1fr}.one{grid-column:auto}}'
    out = 자리 / '견본.html'
    out.write_bytes(f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>교재 그림 본보기</title><style>{css}</style></head><body><main><h1>교재 그림 본보기</h1><p>동그라미나 네모에 글자만 넣지 않고, 그 장이 말하는 물건을 그려 넣습니다. 색과 선은 앞 회차 교재와 같고 그림자와 명암은 쓰지 않습니다.</p>{"".join(o)}</main></body></html>'.encode('utf-8'))
    print(out, round(out.stat().st_size / 1024), 'KB · 조각', len(견본목록), '· 짝', len(짝))


def 보기(파일, 장들):
    """PPTX로 짓기 전에 그림만 빨리 본다. 파일은 FIGS = {장 번호: 함수}를 갖는다."""
    import html
    import importlib.util
    from playwright.sync_api import sync_playwright
    파일 = Path(파일).resolve()
    spec = importlib.util.spec_from_file_location(파일.stem, 파일)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    나갈 = 파일.parent / '렌더'
    나갈.mkdir(exist_ok=True)
    글 = lambda z: html.escape(z.strip()).replace(' // ', '<br>').replace(' / ', '<br>').replace('**', '')      # noqa: E731
    with sync_playwright() as p:
        b = p.chromium.launch()
        g = b.new_page(viewport={'width': W + 48, 'height': H + 40}, device_scale_factor=1.6)
        for n in 장들 or sorted(m.FIGS):
            f, o = m.FIGS[n](), []
            for it, (t, d, al, tc, dc) in zip(f.items, f.styles):
                a, c, xy = it.split('|')
                x, y, w = (float(v) for v in xy.split(','))
                w, x, y = w * W / 100, x * W / 100, y * H / 100
                o.append(f'<div style="position:absolute;left:{x - w / 2 + 24}px;top:{y + 25}px;width:{w - 20}px;padding:0 10px;text-align:{dict(c="center", l="left", r="right")[al]};line-height:1.318"><div style="font-weight:700;font-size:{t * 1.36}px;color:{tc or NAVY}">{글(a)}</div>'
                         f'<div style="font-size:{d * 1.36}px;color:{dc or (MUTED if a.strip() else NAVY)}">{글(c)}</div></div>')
            g.set_content(f'<body style="margin:0;background:#fff;font-family:Malgun Gothic;word-break:keep-all"><svg xmlns="http://www.w3.org/2000/svg" viewBox="-24 -20 {W + 48} {H + 40}" width="{W + 48}" height="{H + 40}" style="display:block">{"".join(_줄(f.body))}</svg>{"".join(o)}</body>')
            g.screenshot(path=str(나갈 / f'그림만_{n:02d}.png'))
            print(나갈 / f'그림만_{n:02d}.png')
        b.close()


if __name__ == '__main__':
    if sys.argv[1:2] == ['견본']:
        견본()
    elif sys.argv[1:2] == ['보기'] and len(sys.argv) > 2:
        보기(sys.argv[2], [int(x) for x in sys.argv[3:]])
    else:
        sys.exit(__doc__)
