"""현장 교재가 함께 쓰는 틀. 그림이 장면을 말하고, 그림의 번호(앵커)와 설명의 번호가 짝이다 — 강사는 번호 차례로 짚으며 말한다.
모양은 4회차 교재(day04 만들기_새디자인.py)의 조각, 물건 그림은 2 · 3회차 교재(day02 · day03 만들기_카드.py)의 것을 불러 쓴다.
글자: 이름 17 · 설명 14.5 · 그림 속 14 ~ 16. 제목 · 한 줄 · 설명 · 노트는 벌마다의 원고.json이 갖고, 그림 속 짧은 이름표는 그림 함수에 바로 적혀 있다."""
import importlib.util
import re
import sys
from pathlib import Path
ROOT = next(p for p in Path(__file__).resolve().parents if (p / '.claude/skills/hyd-course-deck').is_dir())
T = ROOT / 'workspace/강의제작/제작도구/온라인'
sys.path[:0] = [str(T / 'tools/deck'), str(T / 'decks/integrated/day04/figures')]
from 새꼴 import *   # noqa: E402,F401,F403
from 새꼴 import Fig as _Fig, 빌더 as _빌더  # noqa: E402
from 만들기_새디자인 import 화살, 점노드, 뜻원, 파란고리, 알약, 표시, 단계그림, 말풍선, 핀   # noqa: E402,F401


class Fig(_Fig):
    def add(self, *xs):          # 조각이 여러 겹 목록이어도 펴서 넣는다
        for x in xs:
            self.add(*x) if isinstance(x, (list, tuple)) else self.body.append(x)
        return self

    def 내림(self, dy):
        """그림과 글을 함께 아래로 dy 칸 옮긴다(아래가 비는 장을 가운데로)."""
        self.body = [f'<g transform="translate(0 {dy})">', *self.body, '</g>']
        for i, s in enumerate(self.items):
            앞, 자리 = s.rsplit(' | ', 1)
            a, b, c = map(float, 자리.split(','))
            self.items[i] = f'{앞} | {a:.2f},{b + dy / H * 100:.2f},{c:.2f}'
        return self

    def lab(self, title, desc, x, y, w, t=16, d=13, **k):          # 칸이 좁아 줄이 뜻하지 않게 꺾이지 않도록, 가장 긴 줄이 들 만큼 넓힌다
        need = max([폭(s, t) * 1.04 for s in title.split(' // ') if s] + [폭(s, d) * 1.02 for s in desc.split(' / ') if s]) + 28
        return super().lab(title, desc, x, y, max(w, need), t=t, d=d, **k)


def _모듈(이름, 길):
    s = importlib.util.spec_from_file_location(이름, 길)
    m = importlib.util.module_from_spec(s)
    sys.modules[이름] = m
    s.loader.exec_module(m)
    return m


C2 = _모듈('카드2', T / 'decks/integrated/day02/figures/만들기_카드.py')
C3 = _모듈('카드3', T / 'decks/integrated/day03/figures/만들기_카드.py')
B = _빌더()
INK2 = '#34425A'
넘침 = []          # 설명 열이 넘친 장 — 짓기.py 가 끝에 알린다
옅파 = '#D0E6F9'
앵커색 = NAVY
코드꼴 = re.compile(r"^(MATCH \(|CREATE \(|MERGE \(|\(a:Asset\)|\(c:Component\)|c\.name$|s\.tag$|s\.limit$)")   # 이 첫머리로 시작하는 글만 쿼리로 보고 고정폭 글꼴로 바꾼다(짓기 · 미리보기가 함께 쓴다). 새 벌이 다른 쿼리를 쓰면 여기에 더한다


def 물건(kind, cx, cy, k=1.0, grey=False):
    """2 · 3회차 교재의 물건 그림. 높이 약 80 × k. 설비 equip · 쿨러 cooler · 팬 fan · 모터 motor · 펌프 pump · 베어링 bearing · 센서 sensor · 자리 loc · 씰 seal ·
    사람 person · 작업자 worker · 담당자 owner · SOP sop · 자물쇠 lock · 서버 server · 화면 monitor · 패널 panel · 체 sieve · 저울 scale · 공구 tools · 위험 warn · 세척 wash."""
    if kind in ('motor', 'pump', 'bearing', 'sensor', 'loc', 'seal', 'core', 'graph', 'sheet', 'question', 'tsdb') or grey:
        return C2.card_icon(kind, cx, cy, k, grey)
    return C3.card_icon(kind, cx, cy, k)


def 받침(kind, cx, cy, r=44, fill=PALE, 테=None, k=None, grey=False):
    """옅은 동그라미 위의 물건."""
    return [circle(cx, cy, r, fill=fill, stroke=테 or 'none', sw=4 if 테 else 0)] + 물건(kind, cx, cy, k or r / 58, grey)


def 번호(x, y, n, r=16, fill=None):
    """앵커. 그림에서는 짚을 자리, 설명에서는 그 설명 앞."""
    return [circle(x, y, r + 3, fill=WHITE, stroke='none', sw=0), circle(x, y, r, fill=fill or 앵커색, stroke='none', sw=0), 아이콘(f'number-{n}', x, y, r * 1.35, WHITE, 2.8)]


# ── 줄 나누기 ─────────────────────────────────────────────────────────────
묶임 = re.compile(r'^(수|것|것은|것이|것을|것도|것만|때|때는|때의|때도|뒤|뒤에|뒤에는|후|전에|중|개|곳|곳에|줄|만큼|있다\.?|없다\.?|않는다\.?|한다\.?|된다\.?|본다\.?|둔다\.?|쓴다\.?|준다\.?|아니다\.?|하나다\.?|하나가|·|/)$')


def 폭(글, pt):
    """글 한 줄의 폭(그림 칸)."""
    return B.text_w(re.sub(r'\*\*', '', 글), pt) / IN


def 줄(글, w, pt):
    """폭 w(칸) 안에 들게 말의 마디에서 줄을 나눈다. 글에 ' / '가 있으면 그 자리는 그대로 지킨다. 돌려주는 값은 ' / '로 이은 글."""
    out = []
    글 = re.sub(r'(\d) (℃|%|시간|분|원|개)', '\\1\u00a0\\2', 글)                      # 수와 단위, 짧은 따온 말은 떨어뜨리지 않는다
    글 = re.sub(r'「[^」]{1,16}」|‘[^’]{1,16}’|\*\*[^*]{1,12}\*\*', lambda m: m[0].replace(' ', '\u00a0') if 폭(m[0], pt) <= w - 30 else m[0], 글)
    for 덩이 in 글.split(' / '):
        말 = 덩이.split(' ')
        n, 한계 = len(말), w - 20
        best = [(0, None)] + [(1e18, None)] * n
        for j in range(1, n + 1):
            for i in range(j - 1, -1, -1):
                조각 = ' '.join(말[i:j])
                p = 폭(조각, pt)
                if p > 한계 and j - i > 1:
                    break
                값 = 1e6 + ((한계 - p) / 한계) ** 2 * 300
                if j < n:
                    끝 = 말[j - 1]
                    값 += -160 if re.search(r'[.?!]$', 끝) else -70 if 끝.endswith(',') else 0
                    값 += 260 if 묶임.match(말[j]) else 0
                    값 += 200 if 끝 in ('한', '두', '세', '네', '이', '그', '안', '못', '더', '또', '다', '꼭', '늘', '·', '몇') else 0
                    값 += 120 if re.search(r'[.?!] ', 조각) and not re.search(r'[.?!]$', 끝) else 0      # 문장 끝이 가운데 있고 다음 문장이 꺾인 줄
                else:
                    값 += 160 if i and p < 한계 * .3 else 0
                if best[i][0] + 값 < best[j][0]:
                    best[j] = (best[i][0] + 값, i)
        j, 줄들 = n, []
        while j:
            i = best[j][1]
            줄들.append(' '.join(말[i:j]))
            j = i
        out += 줄들[::-1]
    return ' / '.join(out).replace('\u00a0', ' ')


줄수 = lambda s: s.count(' / ') + 1 if s else 0      # noqa: E731


# ── 설명 ────────────────────────────────────────────────────────────────
def 설명높이(글, w, pt=14.5, 이름=17):
    return 줄높이(이름) + 줄수(줄(글, w, pt)) * 줄높이(pt)


def 설명하나(f, n, 이름, 글, x, y, w, pt=14.5, t=17):
    """번호 + 이름 + 설명 한 덩어리. (x, y)는 번호 왼쪽 위. 돌려주는 값은 아래 끝 y."""
    if n:
        f.add(번호(x + 16, y + 줄높이(t) / 2 + 1, n))
    dx = 34 if n else 0
    g = 줄(글, w - dx, pt) if 글 else ''
    f.lab(이름, g, x + dx, y - 5, w - dx, t=t, d=pt, al='l', dc=INK2)
    return y + 줄높이(t) + 줄수(g) * 줄높이(pt)


def 설명(f, 장, x=738, w=462, y0=2, y1=511, pt=14.5, 최대틈=32, 선=True):
    """오른쪽 설명 열: 장['설명'] = [(이름, 글)]."""
    if 선:
        f.add(line(x - 22, 4, x - 22, 507, stroke=GREY, sw=2))
    항목 = 장['설명']
    높 = [설명높이(d, w - 34, pt) for _, d in 항목]
    틈 = min(최대틈, (y1 - y0 - sum(높)) / (len(항목) - 1))
    if 틈 < 9:
        넘침.append(f'{장["제목"]}: 설명 틈 {틈:.1f} (9 이상이어야 한다)')
        틈 = max(틈, 0)
    y = y0
    for k, ((t, d), h) in enumerate(zip(항목, 높), 1):
        설명하나(f, k, t, d, x, y, w, pt)
        y += h + 틈


def 칩(f, 글, cx, cy, w, h=34, fill=WHITE, 테=NAVY, tc=None, t=14.5, r=None, sw=2.6, 점선=False):
    f.add(rect(cx - w / 2, cy - h / 2, w, h, h / 2 if r is None else r, fill=fill, stroke=테 or 'none', sw=sw if 테 else 0, **({'stroke_dasharray': '8 7'} if 점선 else {})))
    f.lab(글, '', cx, cy, w + 14, t=t, tc=tc, mid=True)


def 이름표(f, 글, cx, y, w, t=15, tc=None):
    f.lab(글, '', cx, y, w, t=t, tc=tc)


def 가위(x0, x1, y, color=MUTED):
    return [아이콘('scissors', x0 + 12, y, 24, color, 1.9), line(x0 + 30, y, x1, y, stroke=color, sw=2.6, stroke_dasharray='9 8')]


def 틀림(cx, cy, r=15):
    return 표시(cx, cy, r, 'x', MUTED)


def 맞음(cx, cy, r=15):
    return 표시(cx, cy, r, 'check', BLUE)


# ── 용어 정리 ───────────────────────────────────────────────────────────
def 용어장(f, 머리들, 단들):
    """배운 차례대로 두 단. 단마다 무엇을 할 때 나온 말인지 이름을 둔다(4회차 교재의 용어 장과 같은 꼴)."""
    for x, 머리, 항목 in zip((0, 612), 머리들, 단들):
        f.add(rect(x, 0, 588, 42, 10, fill=NAVY, stroke='none', sw=0))
        f.lab(머리, '', x + 294, 21, 560, t=16, tc=WHITE, mid=True)
        h = 459 / len(항목)
        for i, (t, d) in enumerate(항목):
            y = 52 + i * h
            f.add(rect(x, y, 588, h - 8, 10, fill=LIGHT, stroke='none', sw=0))
            f.lab(t, d, x + 14, y + (h - 8) / 2, 570, t=15.5, d=14, al='l', tc=BLUE, dc=INK2, mid=True)
    return f
