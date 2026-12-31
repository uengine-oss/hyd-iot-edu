"""이론 교재의 디자인 틀. 글자 크기 · 색 · 여백 · 표 · 창 · 말을 여기 한 곳에서 정하고, 벌마다의 그림.py는 이것과 새틀.py(자주 쓰는 짜임)만 쓴다.

글자: 큰 수 34 · 이름 18 굵게 · 글 16 · 작은 글 14. 이 넷 밖의 크기는 짓기가 알린다.
색: 글은 남색, 파랑은 한 장에서 꼭 볼 곳 하나. 옅은 회색은 바탕, 옅은 파랑은 볼 곳의 바탕. 선은 가늘게.
말: 사람이 한 말은 남색으로 채운 칸, AI가 한 말은 옅은 회색 칸(볼 곳이면 옅은 파랑).
머리: 제목 바로 아래의 굵은 한 문장이 그 장의 답이고, 맨 아래 왼쪽이 지금 어디쯤인지다(차례.py의 `마디`).
"""
import math
import re
import sys
from 여유 import *   # noqa: F401,F403
from 여유 import Fig as _Fig
from 새꼴 import 사람 as _사람, 로봇, 종이   # noqa: F401
import 틀 as _틀
import 원고 as _원고틀

큰, 이, 본, 작 = 34, 18, 16, 14
선 = '#CBD4DF'
바탕, 볼 = LIGHT, PALE


class _코드꼴:
    def __init__(self, 옛):
        self.옛, self.글 = 옛, set()

    def match(self, 글):
        return 글 in self.글 or self.옛.match(글)


if not hasattr(_틀.코드꼴, '글'):
    _틀.코드꼴 = _코드꼴(_틀.코드꼴)


class Fig(_Fig):
    def write(self, folder):
        for s, (t, d, *_) in zip(self.items, self.styles):
            제, 설 = (x.strip() for x in s.split('|')[:2])
            for g, z in ((제, t), (설, d)):
                if g and z not in (큰, 이, 본, 작):
                    _틀.넘침.append(f'{self.name}: 정하지 않은 글자 크기 {z} — {g}')
        super().write(folder)


def 코폭(t, pt=본):
    return sum((1.0 if ord(c) > 0x2E7F else .55) for c in t) * pt / 72 / IN


def _넘나(f, t, 넓이, 한계):
    if 넓이 > 한계 + 1:
        _틀.넘침.append(f'{f.name}: 글 {넓이:.0f} > 칸 {한계:.0f} — {t}')


def 글(f, t, x, y, 꼴='', w=None, z=None, 색=None, al='l'):
    """글. y는 세로 가운데. 꼴: i 이름(18 굵게) · b 굵게 · p 파랑 · m 흐리게 · s 작게(14) · c 코드 · n 큰 수. 줄은 ' / '로 나눈다."""
    z = z or (큰 if 'n' in 꼴 else 이 if 'i' in 꼴 else 작 if 's' in 꼴 else 본)
    굵 = any(c in 꼴 for c in 'ibn')
    색 = 색 or (BLUE if 'p' in 꼴 else MUTED if 'm' in 꼴 else NAVY)
    줄s = t.split(' / ')
    p = max(코폭(s, z) if 'c' in 꼴 else 폭(s, z) for s in 줄s)
    칸 = w or (1196 - x if al == 'l' else 1200)
    _넘나(f, t, p, 칸)
    if z == 큰:
        p *= 1.2   # 큰 수의 % · 쉼표는 파워포인트에서 더 넓다
    if 'c' in 꼴:
        _틀.코드꼴.글.add(t)
    if not 굵:
        y -= (len(줄s) - 1) * (줄틈 - 1) / 72 / IN / 2          # 벌린 줄 사이만큼 올려 가운데를 지킨다
    f.lab(' // '.join(줄s) if 굵 else '', '' if 굵 else t, x, y, max(칸, p + 26) if al == 'l' and x + max(칸, p + 26) < 1212 else p + 26, t=z, d=z, tc=색, dc=색, al=al, mid=True)


def 판(f, x, y, w, h, 꼴='회'):
    """바탕 판. 회 = 옅은 회색 · 파 = 옅은 파랑(볼 곳) · 흰 = 흰 바탕에 가는 선 · 볼 = 흰 바탕에 파란 선."""
    f.add(rect(x, y, w, h, 14, fill={'회': 바탕, '파': 볼}.get(꼴, WHITE), stroke={'흰': 선, '볼': BLUE}.get(꼴, 'none'), sw={'흰': 1.8, '볼': 2.6}.get(꼴, 0)))


def 말(f, t, x, y, 누='손님', w=None, h=None):
    """한 사람의 말 한 칸. 누: 손님(남색) · AI(회색) · 볼(옅은 파랑). x는 왼쪽, y는 위. (폭, 높이)를 돌려준다."""
    줄s = t.split(' / ')
    w = w or max(폭(s, 본) for s in 줄s) + 44
    h = h or len(줄s) * 줄높이(본) + 26
    _넘나(f, t, max(폭(s, 본) for s in 줄s), w - 34)
    f.add(rect(x, y, w, h, 14, fill={'손님': NAVY, 'AI': 바탕, '볼': 볼}[누], stroke='none', sw=0))
    글(f, t, x + 12, y + h / 2, 'b' if 누 != 'AI' else '', w - 24, 색=WHITE if 누 == '손님' else NAVY)
    return w, h


def 창(f, x, y, w, h, 이름, 아=None, 볼곳=False):
    """파일이나 화면 하나를 연 창. 내용이 시작되는 y를 돌려준다."""
    판(f, x, y, w, h, '볼' if 볼곳 else '흰')
    dx = 22
    if 아:
        f.add(아이콘(아, x + 36, y + 28, 24, BLUE, 1.7))
        dx = 50
    글(f, 이름, x + dx, y + 28, 'b')
    f.add(line(x + 1, y + 54, x + w - 1, y + 54, stroke=선, sw=1.8))
    return y + 54


def 짚(f, x1, y, x2, 이름, 풀='', 파=True):
    """실물의 한 줄에서 오른쪽으로 뽑아 이름과 풀이를 붙인다."""
    c = BLUE if 파 else MUTED
    f.add(line(x1, y, x2 - 6, y, stroke=c, sw=1.8), circle(x2, y, 5.5, fill=c, stroke='none', sw=0))
    f.lab(이름, 풀, x2 + 14, y, max(폭(이름, 이), 폭(풀, 본)) + 26, t=이, d=본, al='l', tc=NAVY, dc=MUTED, mid=True)


def 번호(f, n, x, y, 파=True):
    f.add(circle(x, y, 16, fill=BLUE if 파 else WHITE, stroke=BLUE if 파 else 선, sw=0 if 파 else 2))
    글(f, str(n), x, y, 'bs', 34, 색=WHITE if 파 else MUTED, al='c')


def 얼굴(f, x, y, 누, s=1.0):
    """사람 · AI. (x, y)는 가운데."""
    f.add(circle(x, y, 34 * s, fill=바탕 if 누 != 'AI' else 볼, stroke='none', sw=0))
    f.add(로봇(x, y + 6 * s, .74 * s) if 누 == 'AI' else [아이콘(누, x, y, 38 * s, NAVY, 1.6)])


# ── 머리와 발치 ───────────────────────────────────────────────────────────
# 위아래 여백(인치). 제목이 화면 위에 붙고 아래가 비어 답답하다는 말(2026-12-30)에 머리를 내리고, 줄과 줄 사이를 벌렸다.
제목y, 메시지y, 선y, 그림내림, 줄틈 = .54, 1.18, 1.73, .19, 4


def _머리(b):
    원, 원글 = b.frame, b.add_text

    def add_text(*a, **k):          # 이름과 설명, 글줄과 글줄 사이
        if k.get('space_after') == 1:
            k['space_after'] = 줄틈
        return 원글(*a, **k)
    b.add_text = add_text
    원저장 = b.save_stable

    def save_stable(prs, 길):       # 그림의 흰 바탕이 맨 아래 차례와 쪽 번호를 덮지 않게, 그 글을 맨 위로 올린다
        for sl in prs.slides:
            for sh in [x for x in sl.shapes if x.top > b.Inches(6.95)]:
                sl.shapes._spTree.append(sh._element)
        return 원저장(prs, 길)
    b.save_stable = save_stable

    def frame(sl, s, page):
        out = 원(sl, s, page)
        장 = next((j for j in _원고틀.읽기(sys.argv[1]).장들 if j.get('제목') == s.title), {})
        for sh in sl.shapes:
            if abs(sh.top - b.Inches(.36)) < 9000 and sh.has_text_frame:          # 제목
                sh.top, sh.height = b.Inches(제목y), b.Inches(.6)
            elif abs(sh.top - b.Inches(1.02)) < 9000 and sh.has_text_frame:       # 메시지
                sh.top, sh.height = b.Inches(메시지y), b.Inches(.5)
                for q in sh.text_frame.paragraphs:          # 답 한 문장이 화면의 주인공이라 크고 진하게
                    for r in q.runs:
                        r.font.size, r.font.color.rgb = b.Pt(20), b.RGBColor.from_string('1B6EC2' if r.font.bold else '14284B')
            elif abs(sh.top - b.Inches(1.54)) < 9000:                             # 아래 선
                sh.top = b.Inches(선y)
        if 장.get('마디'):
            이름들, n = 장['마디']
            x = b.MX - .1
            for i, t in enumerate(이름들, 1):
                w = b.text_w(t, 11) + .3
                b.add_text(sl, x, 7.07, w, .3, t, 11, b.SKY_D if i == n else b.MUTED, bold=i == n, name=f'마디 {i}', slide_no=s.no, max_lines=1)
                x += w
        return out[0] + 그림내림, out[1] + 그림내림
    b.frame = frame


_새꼴 = sys.modules['새꼴']
if not getattr(_새꼴.빌더, '머리', False):
    _옛빌더 = _새꼴.빌더

    def _빌더():
        b = _옛빌더()
        _머리(b)
        return b
    _빌더.머리 = True
    _새꼴.빌더 = _빌더


# ── 자주 쓰는 짜임 ─────────────────────────────────────────────────────────
def 표(f, x, y, 폭들, 머리, 줄들, h=60, 켤=(), 굵은=(0,), 코드=(), 높이들=None):
    """줄맞춤 표. 머리는 흐린 작은 글과 아래 선, 켠 줄은 옅은 파랑과 왼쪽 파란 막대. 줄마다의 가운데 y를 돌려준다."""
    w, 높이들 = sum(폭들), 높이들 or [h] * len(줄들)
    판(f, x, y, w, 46 + sum(높이들) + 8, '흰')
    xx = x
    for t, ww in zip(머리, 폭들):
        글(f, t, xx + 22, y + 24, 'sm', ww - 30)
        xx += ww
    f.add(line(x + 1, y + 46, x + w - 1, y + 46, stroke=선, sw=1.8))
    yy, 가 = y + 46, []
    for r, (줄_, hh) in enumerate(zip(줄들, 높이들)):
        cy = yy + hh / 2 + (4 if r == len(줄들) - 1 else 2)
        가.append(cy)
        if r in 켤:
            f.add(rect(x + 8, yy + 5, w - 16, hh - 4, 8, fill=볼, stroke='none', sw=0), rect(x + 8, yy + 13, 4, hh - 20, 2, fill=BLUE, stroke='none', sw=0))
        elif r and r - 1 not in 켤:
            f.add(line(x + 22, yy, x + w - 22, yy, stroke='#E1E7EE', sw=1.4))
        xx = x
        for c, (t, ww) in enumerate(zip(줄_, 폭들)):
            if t:
                글(f, t, xx + 22, cy, ('c' if c in 코드 else '') + ('b' if c in 굵은 else '') + ('p' if r in 켤 and c in 굵은 else ''), ww - 30)
            xx += ww
        yy += hh
    return 가


def 아래(f, X, 말들_, y, w=540):
    """그림 아래의 이름과 한 줄."""
    for x, (t, d) in zip(X, 말들_):
        글(f, t, x, y + 6, 'i', w, al='c')
        글(f, d, x, y + 41, 'm', w, al='c')


def 표시들(f, 줄, x, y, 간=44, r=13):
    """o와 x를 맞음 · 틀림 동그라미로."""
    for i, k in enumerate(줄):
        f.add((맞음 if k == 'o' else 틀림)(x + i * 간, y, r))


def 노드(f, x, y, t, r=44, 꼴='보통'):
    """이름이 든 동그라미. 볼 = 파랑으로 채움 · 점 = 점선."""
    if 꼴 == '점':
        f.add(circle(x, y, r, fill=WHITE, stroke=BLUE, sw=2.4, stroke_dasharray='8 7'))
    else:
        f.add(circle(x, y, r, fill=BLUE if 꼴 == '볼' else WHITE, stroke=BLUE if 꼴 == '볼' else '#8FA3B8', sw=0 if 꼴 == '볼' else 2.2))
    글(f, t, x, y, 'b', r * 2 + 30, 색=WHITE if 꼴 == '볼' else NAVY, al='c')


def 잇(f, a, b_, ra=48, rb=48, 이름='', 파=False, 점=False, 옆=-22, 촉=True):
    """두 점을 잇고 가운데에 이름을 적는다."""
    d = math.dist(a, b_)
    ux, uy = (b_[0] - a[0]) / d, (b_[1] - a[1]) / d
    p, q = (a[0] + ux * ra, a[1] + uy * ra), (b_[0] - ux * rb, b_[1] - uy * rb)
    c = BLUE if 파 else MUTED
    if 점:
        f.add(line(*p, q[0] - ux * 10, q[1] - uy * 10, stroke=c, sw=2.6, stroke_dasharray='9 7'), head(*q, math.atan2(uy, ux), c, 13))
    elif 촉:
        f.add(화살([p, q], c, sw=2.8, size=12))
    else:
        f.add(line(*p, *q, stroke=c, sw=2.4))
    if 이름:
        글(f, 이름, (p[0] + q[0]) / 2, (p[1] + q[1]) / 2 + 옆, 'bp' if 파 else 'b', 160, al='c')
