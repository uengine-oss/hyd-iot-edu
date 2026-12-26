"""한 장에 원리 하나만 보이는 현장 교재의 틀. 큰 그림 하나와, 그 그림에 붙은 이름 · 한두 문장이 전부다. 설명 열 · 아래 띠 · 번호를 두지 않는다."""
from 틀 import *   # noqa: F401,F403
from 틀 import Fig, C3
import 원고 as 원고틀

둘 = (294, 906)
셋 = (190, 600, 1010)


def 아래말(f, cx, 이름, 글, y=378, w=560, t=19, d=15.5, tc=None):
    """그림 아래의 이름과 한두 문장."""
    f.lab(이름, '', cx, y, w, t=t, tc=tc)
    if 글:
        f.lab('', 줄(글, w, d), cx, y + 줄높이(t) + 8, w, d=d, dc=INK2)


def 두면(f, h=350, 파=(False, True)):
    for x, p in zip((0, 612), 파):
        f.add(면(x, 0, 588, h, PALE if p else LIGHT, 20))


def 세면(f, h=350, 파=(False, False, True)):
    for cx, p in zip(셋, 파):
        f.add(면(cx - 190, 0, 380, h, PALE if p else LIGHT, 20))


def 말들(f, X, 장, y=374, w=560, **k):
    for cx, (이름, 글) in zip(X, 장['설명']):
        아래말(f, cx, 이름, 글, y, w, **k)


def 것(f, k, x, y, r=46, 이름='', 테=BLUE, 점=False, t=15):
    """동그라미 노드 하나와 그 아래 이름."""
    if 점:
        f.add(circle(x, y, r, fill=WHITE, stroke=MUTED, sw=3.2, stroke_dasharray='9 8'), 물건(k, x, y, r / 58, True) if k else 아이콘('question-mark', x, y, r * .85, MUTED, 2.6))
    else:
        f.add(받침(k, x, y, r, WHITE, 테, r / 57))
    if 이름:
        f.lab('', 이름, x, y + r + 7, 190, d=t)


def 칸글(f, 글, cx, cy, w, h=50, fill=WHITE, 테=None, tc=None, t=16, 굵게=True, r=11, 점선=False):
    f.add(rect(cx - w / 2, cy - h / 2, w, h, r, fill=fill, stroke=테 or 'none', sw=2.8 if 테 else 0, **({'stroke_dasharray': '9 8'} if 점선 else {})))
    f.lab(글 if 굵게 else '', '' if 굵게 else 글, cx, cy, w + 10, t=t, d=t, tc=tc, dc=tc or INK2, mid=True)


def 표(f, x, y, 폭들, 줄들, h=38, pt=14.5, 강조=()):
    """작은 테이블. 강조한 칸은 파랗게 채운다."""
    w = sum(폭들)
    f.add(rect(x, y, w, h * len(줄들), 8, fill=WHITE, stroke='none', sw=0), rect(x, y, w, h, 8, fill=옅파, stroke='none', sw=0))
    for r, 줄_ in enumerate(줄들):
        xx = x
        if 0 < r < len(줄들) - 1:
            f.add(line(x + 6, y + h * (r + 1), x + w - 6, y + h * (r + 1), stroke=GREY, sw=1.8))
        for c, (t, ww) in enumerate(zip(줄_, 폭들)):
            켬 = (r, c) in 강조
            if 켬:
                f.add(rect(xx + 6, y + h * r + 5, ww - 12, h - 10, 8, fill=BLUE, stroke='none', sw=0))
            f.lab(t if 켬 or r == 0 else '', '' if 켬 or r == 0 else t, xx + ww / 2, y + h * (r + .5), ww + 12, t=pt, d=pt, tc=WHITE if 켬 else None, dc=NAVY, mid=True)
            xx += ww


def _문항(f, cx, n, 물음, 보기들, 물음크기, y0, 칸, 틈, 켤=None):
    """퀴즈 한 문항: 이름 · 물음 · 번호 붙은 보기. 켤 번호가 있으면 그 보기만 파랗게 채운다."""
    f.lab(f'Quiz {n}', '', cx, y0, 200, t=17, tc=BLUE)
    글 = 줄(물음, 344, 물음크기).replace(' / ', ' // ')
    if 글.count(' // ') > 2:
        넘침.append(f'Quiz {n}: 물음이 세 줄을 넘어 보기에 닿는다 — {물음}')
    f.lab(글, '', cx, y0 + 줄높이(17) + 6, 350, t=물음크기)
    y = y0 + 줄높이(17) + 6 + 3 * 줄높이(물음크기) + 26          # 물음이 두 줄이어도 보기의 높이는 세 문항이 같다
    for i, 보기 in enumerate(보기들, 1):
        맞 = i == 켤
        f.add(rect(cx - 168, y, 336, 칸, 12, fill=BLUE if 맞 else WHITE, stroke=BLUE if 맞 else GREY, sw=2.8), circle(cx - 138, y + 칸 / 2, 15, fill=WHITE if 맞 else LIGHT if 켤 else PALE, stroke='none', sw=0))
        f.lab(str(i), '', cx - 138, y + 칸 / 2, 40, t=15, tc=BLUE if 맞 or not 켤 else MUTED, mid=True)
        f.lab(보기 if 맞 or not 켤 else '', '' if 맞 or not 켤 else 보기, cx - 112, y + 칸 / 2, 270, t=16, d=16, al='l', tc=WHITE if 맞 else None, dc=MUTED, mid=True)
        y += 칸 + 틈


def 퀴즈장(f, 장):
    """세 문항을 나란히. 문항마다 물음 하나와 보기 셋. 정답은 다음 장에서 켠다."""
    세면(f, 440, (False, False, False))
    for n, (cx, (물음, 보기들)) in enumerate(zip(셋, 장['문제']), 1):
        _문항(f, cx, n, 물음, 보기들, 18.5, 22, 66, 14)
    return f.내림(26)


def 정답장(f, 벌, 장):
    """앞 장의 세 문항에서 맞는 보기만 파랗게 켜고, 그 아래에 이유를 붙인다. 문항은 앞 장(퀴즈)의 글을 그대로 읽는다."""
    문제 = next(s['문제'] for s in 원고틀.읽기(벌).장들 if s.get('그림') == '퀴즈')
    세면(f, 360, (False, False, False))
    for n, (cx, (물음, 보기들), (번, 이름, 글)) in enumerate(zip(셋, 문제, 장['답']), 1):
        _문항(f, cx, n, 물음, 보기들, 15.5, 16, 52, 10, 번)
        아래말(f, cx, 이름, 글, 382, 376)
    return f.내림(6)
