"""세 편의 그림1.py · 그림2.py가 함께 쓰는 것. 조각.py · 사물.py를 그대로 내보내고 자주 쓰는 모양 몇을 더한다.
한글 한 자의 폭은 글자 크기 × 1.374칸, 글상자 안쪽 여백은 22칸."""
from 조각 import *   # noqa: F401,F403
from 조각 import Fig, 옅은글, 번호, 판, 빈칸, 표시, 둥근, 곧은  # noqa: F401
import 사물         # noqa: F401

흐린글, 흐린선 = '#8A94A6', '#B4BDCA'


def 흐린(종류, cx, cy, k=1.0):
    """사물 그림을 회색 선으로(빠진 것 · 찾지 못한 것)."""
    fn, s = 사물.ICONS[종류]
    return 사물.g(cx, cy, s * k, fn(사물.St(흐린선, WHITE, '#E3E8EF', WHITE)))


def 화(x1, y1, x2, y2, c=BLUE, sw=6, size=20):
    return arrow([(x1, y1), (x2, y2)], c, sw=sw, size=size)


def 알약(f, cx, cy, w, h, 글, 색=BLUE, tc=WHITE, t=18, 점선=False, r=None):
    """가운데가 (cx, cy)인 알약. 점선이면 속을 비우고 테를 점선으로."""
    r = h / 2 if r is None else r
    f.add(rect(cx - w / 2, cy - h / 2, w, h, r, fill=WHITE if 점선 else 색, stroke=색 if 점선 else 'none', sw=3 if 점선 else 0, **({'stroke_dasharray': '9 7'} if 점선 else {})))
    return f.lab(글, '', cx, cy, w + 20, t=t, tc=tc, mid=True)


def 원글(f, cx, cy, r, 글, 색=BLUE, tc=WHITE, t=18, 테=None, 점선=False):
    f.add(circle(cx, cy, r, fill=색, stroke=테 or 'none', sw=4 if 테 else 0, **({'stroke_dasharray': '10 8'} if 점선 else {})))
    return f.lab(글, '', cx, cy, 2 * r + 30, t=t, tc=tc, mid=True)


def 그림판(종류, cx, cy, r=60, k=None, 색=WHITE):
    """둥근 판 위의 사물 그림."""
    return [circle(cx, cy, r, fill=색, stroke='none', sw=0), *사물.card_icon(종류, cx, cy, k or r / 66)]
