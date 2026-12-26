"""현장 교재가 함께 쓰는 바탕 — 그림 조각 · 물건 그림 · 줄 나누기 · 용어 장. 장의 짜임(큰 그림 하나와 그 아래 이름 · 한두 문장, 퀴즈)은 여유.py가 갖는다.
모양은 4회차 교재(day04 만들기_새디자인.py)의 조각, 물건 그림은 2 · 3회차 교재(day02 · day03 만들기_카드.py)의 것을 불러 쓴다.
제목 · 한 줄 · 설명 · 노트는 벌마다의 원고.json이 갖고, 그림 속 짧은 이름표는 그림 함수에 바로 적혀 있다."""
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
넘침 = []          # 글이 자리를 넘친 장 — 점검.py와 짓기.py가 끝에 알린다
옅파 = '#D0E6F9'
코드꼴 = re.compile(r"^(MATCH \(|WHERE [a-z]\.|RETURN [a-z]\.|-\[:|CREATE \(|MERGE \(|\(a:Asset\)|\(c:Component\)|c\.name$|s\.tag$|s\.limit$)")   # 이 첫머리로 시작하는 글만 쿼리로 보고 고정폭 글꼴로 바꾼다(짓기 · 미리보기가 함께 쓴다). 새 벌이 다른 쿼리를 쓰면 여기에 더한다


def 물건(kind, cx, cy, k=1.0, grey=False):
    """2 · 3회차 교재의 물건 그림. 높이 약 80 × k. 설비 equip · 쿨러 cooler · 팬 fan · 모터 motor · 펌프 pump · 베어링 bearing · 센서 sensor · 자리 loc · 씰 seal ·
    사람 person · 작업자 worker · 담당자 owner · SOP sop · 자물쇠 lock · 서버 server · 화면 monitor · 패널 panel · 체 sieve · 저울 scale · 공구 tools · 위험 warn · 세척 wash."""
    if kind in ('motor', 'pump', 'bearing', 'sensor', 'loc', 'seal', 'core', 'graph', 'sheet', 'question', 'tsdb') or grey:
        return C2.card_icon(kind, cx, cy, k, grey)
    return C3.card_icon(kind, cx, cy, k)


def 받침(kind, cx, cy, r=44, fill=PALE, 테=None, k=None, grey=False):
    """옅은 동그라미 위의 물건."""
    return [circle(cx, cy, r, fill=fill, stroke=테 or 'none', sw=4 if 테 else 0)] + 물건(kind, cx, cy, k or r / 58, grey)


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
