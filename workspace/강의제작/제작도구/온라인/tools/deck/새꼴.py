"""새 교재 모양(2026-12-22~)의 그림 조각 · 글 얹기 · 빌드. 통합 4회차에서 만들었고(사용자 OK 2026-12-22) 뒤에 새로 짓는 회차가 가져다 쓴다. 직접 실행하지 않는다.

모양: 장마다 큰 그림 하나가 말한다. 테두리 상자와 맨 아래 굵은 줄을 쓰지 않고, 넓은 바탕 면 · 흰 종이 · 노드로 자리를 가른다.
글: 그림(SVG)에는 글자를 넣지 않고 Fig.lab 으로 얹는다(PPTX에서 고칠 수 있다). 글마다 크기 · 정렬을 따로 준다.
빌드: 공용 빌더(deck2pptx)를 고치지 않고 불러 쓰며, 삽화 장을 그리는 함수만 이 파일의 것으로 바꿔 끼운다.
"""
from __future__ import annotations
import importlib.util
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / '.claude/skills/hyd-course-deck').is_dir())
sys.path.insert(0, str(ROOT / 'workspace/강의제작/제작도구/온라인/tools/deck'))
from 삽화_기본 import (NAVY, SKY, BLUE, PALE, GREY, LIGHT, WHITE, line, path, circle, ellipse, poly, head, arrow, 점선_펴기)  # noqa: E402,F401
from 삽화_기본 import rect as _rect  # noqa: E402

MUTED = '#556175'
W, H = 1200, 511                 # 본문 영역(12.133 × 5.17인치)과 같은 비 — 그림이 본문을 꽉 채운다
IN = 12.133 / W                  # 그림 한 칸 = 0.0101인치
ICONS = ROOT / '.claude/skills/hyd-course-deck/assets/icons/tabler-outline'


def rect(x, y, w, h, r=0, fill='none', stroke=NAVY, sw=3.5, **kw):
    """둥근 네모. 빌더의 SVG 변환이 <rect rx>의 모서리를 뾰족하게 그려서, 점선이 아니면 원호로 그린다."""
    r = min(r, w / 2, h / 2)
    if not r or kw.get('stroke_dasharray'):
        return _rect(x, y, w, h, r, fill=fill, stroke=stroke, sw=sw, **kw)
    kw.pop('stroke_dasharray', None)
    return path(f'M {x + r},{y} L {x + w - r},{y} A {r} {r} 0 0 1 {x + w},{y + r} L {x + w},{y + h - r} A {r} {r} 0 0 1 {x + w - r},{y + h} '
                f'L {x + r},{y + h} A {r} {r} 0 0 1 {x},{y + h - r} L {x},{y + r} A {r} {r} 0 0 1 {x + r},{y} Z', fill=fill, stroke=stroke, sw=sw, **kw)


def 줄높이(pt):
    return pt * 1.318 / 72 / IN


def 면(x, y, w, h, fill=PALE, r=26):
    return rect(x, y, w, h, r, fill=fill, stroke='none', sw=0)


def 아이콘(name, cx, cy, size, color=NAVY, sw=1.7):
    s = (ICONS / f'{name}.svg').read_text(encoding='utf-8')
    inner = re.sub(r'(?s)^.*?<svg[^>]*>|</svg>.*$', '', s).strip()
    inner = re.sub(r'<path[^>]*d="M0 0h24v24H0z"[^>]*/>', '', inner)
    k = size / 24
    inner = inner.replace('<path', f'<path fill="none" stroke="{color}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"')
    return f'<g transform="translate({cx - size / 2:.2f},{cy - size / 2:.2f}) scale({k:.4f})">{inner}</g>'


def 종이(x, y, w, h, ear=18, edge=GREY, fill=WHITE, sw=2.5, 귀=PALE):
    """오른쪽 위가 접힌 종이."""
    return [path(f'M {x},{y} L {x + w - ear},{y} L {x + w},{y + ear} L {x + w},{y + h} L {x},{y + h} Z', stroke=edge, sw=sw, fill=fill),
            path(f'M {x + w - ear},{y} L {x + w - ear},{y + ear} L {x + w},{y + ear}', stroke=edge, sw=sw, fill=귀)]


def 글줄(x, y, w, n, gap=13, 끝=0.62, color=GREY, h=5):
    """글이 적힌 자리를 나타내는 회색 줄."""
    return [rect(x, y + i * gap, w * (끝 if i == n - 1 and n > 1 else 1), h, h / 2, fill=color, stroke='none', sw=0) for i in range(n)]


def 로봇(cx, cy, s=1.0):
    """LLM. (cx, cy)는 머리 가운데."""
    a = lambda v: v * s                                                      # noqa: E731
    return [line(cx, cy - a(24), cx, cy - a(34), sw=3), circle(cx, cy - a(38), a(4), fill=SKY, sw=2.5),
            rect(cx - a(30), cy - a(24), a(60), a(46), a(14), fill=SKY, sw=3),
            rect(cx - a(21), cy - a(14), a(42), a(26), a(10), fill=WHITE, stroke='none', sw=0),
            circle(cx - a(9), cy - a(2), a(3.6), fill=NAVY, sw=1), circle(cx + a(9), cy - a(2), a(3.6), fill=NAVY, sw=1),
            line(cx - a(36), cy - a(6), cx - a(36), cy + a(6), sw=4), line(cx + a(36), cy - a(6), cx + a(36), cy + a(6), sw=4)]


def 사람(cx, cy, s=1.0):
    a = lambda v: v * s                                                      # noqa: E731
    return [path(f'M {cx - a(32)},{cy + a(40)} Q {cx - a(32)},{cy + a(8)} {cx},{cy + a(8)} Q {cx + a(32)},{cy + a(8)} {cx + a(32)},{cy + a(40)} Z', sw=3, fill=SKY),
            circle(cx, cy - a(14), a(18), fill=WHITE, sw=3)]


def 통(cx, cy, w=96, h=100, 층=3):
    """저장소(원통)."""
    ry = w * 0.17
    t, b = cy - h / 2 + ry, cy + h / 2 - ry
    o = [path(f'M {cx - w / 2},{t} L {cx - w / 2},{b} A {w / 2} {ry} 0 0 0 {cx + w / 2},{b} L {cx + w / 2},{t}', fill=WHITE, sw=3)]
    for i in range(1, 층):
        y = t + (b - t) * i / 층
        o.append(path(f'M {cx - w / 2},{y} A {w / 2} {ry} 0 0 0 {cx + w / 2},{y}', sw=2.5))
    return o + [ellipse(cx, t, w / 2, ry, fill=SKY, sw=3)]


def 노드(cx, cy, r, 꼴='있음'):
    """있음 = 이미 있는 노드(하늘색) · 새 = 새로 만들 노드(파란 점선) · 흐림 = 이 장에서 말하지 않는 노드 · 강조 = 파랑 채움."""
    return {'있음': circle(cx, cy, r, fill=SKY, stroke='none', sw=0), '옅음': circle(cx, cy, r, fill=WHITE, stroke=SKY, sw=3),
            '새': circle(cx, cy, r, fill=WHITE, stroke=BLUE, sw=3, stroke_dasharray='9 8'),
            '흐림': circle(cx, cy, r, fill=GREY, stroke='none', sw=0), '강조': circle(cx, cy, r, fill=BLUE, stroke='none', sw=0)}[꼴]


def 변(a, b, ra, rb, color=GREY, sw=3, 촉=False, **kw):
    """두 노드 가운데를 잇는 선(노드 둘레에서 끊는다)."""
    d = math.dist(a, b)
    ux, uy = (b[0] - a[0]) / d, (b[1] - a[1]) / d
    p, q = (a[0] + ux * ra, a[1] + uy * ra), (b[0] - ux * rb, b[1] - uy * rb)
    return arrow([p, q], color, sw=sw, size=13) if 촉 else line(*p, *q, stroke=color, sw=sw, **kw)


# ── 동그라미와 화살표의 스타일(사용자 2026-12-22 「1 또는 2로 이정도 ㅇㅇ」 — 납작한 동그라미 하나에 글자만 두면 단조롭다) ─────────
def 겹고리(cx, cy, r, 강조=False):
    """글자가 드는 동그라미: 흰 바탕에 하늘색 테와 옅은 고리. 강조 = 파란 동그라미에 고리 둘(화살표가 모이는 곳 하나에만).
    글은 f.lab 으로 얹는다(r 35에 「원인 2」면 t=13.5, tc=BLUE). 글자 둘레에 여유가 없으면 동그라미를 키운다.
    고를 수 있는 모양의 하나일 뿐이다 — 파란 바탕에 흰 글자 · 흰 아이콘도 좋다. 하늘색 바탕에 검은 글자만 어색했다(사용자 2026-12-23 「이런걸로 고정해서 제한을 두면안됨」)."""
    if 강조:
        return [circle(cx, cy, r + 25, fill='#D2E6F7', stroke='none', sw=0), circle(cx, cy, r + 13, fill='#B5D3EF', stroke='none', sw=0), circle(cx, cy, r + 5, fill=WHITE, stroke='none', sw=0), circle(cx, cy, r, fill=BLUE, stroke='none', sw=0)]
    return [circle(cx, cy, r + 7, fill='#C0E2FA', stroke='none', sw=0), circle(cx, cy, r + 2, fill=SKY, stroke='none', sw=0), circle(cx, cy, r - 2, fill=WHITE, stroke='none', sw=0)]


def 테두리원(cx, cy, r, 고리=True):
    """흰 바탕에 파란 선, 바깥에 가는 고리 하나. 그림이나 아이콘을 얹기 좋다(파랗게 채운 동그라미에 흰 아이콘을 얹어도 된다)."""
    return ([circle(cx, cy, r + 8, stroke='#8DB9E2', sw=2.2)] if 고리 else []) + [circle(cx, cy, r, fill=WHITE, stroke=BLUE, sw=3.5)]


def _섞기(a, b, u):
    return '#' + ''.join(f'{round(int(a[i:i + 2], 16) * (1 - u) + int(b[i:i + 2], 16) * u):02X}' for i in (1, 3, 5))


def 흐름선(점, sw=5, color=BLUE, 옅음='#C9E3F8', size=16):
    """옅게 시작해 끝으로 갈수록 짙어지는 화살표. 점 = 지나는 점들(많을수록 매끄럽다), 마지막 점이 화살촉 끝."""
    (x1, y1), (x2, y2) = 점[-2], 점[-1]
    a = math.atan2(y2 - y1, x2 - x1)
    점 = [*점[:-1], (x2 - size * .7 * math.cos(a), y2 - size * .7 * math.sin(a))]
    길이 = [0]
    for p, q in zip(점, 점[1:]):
        길이.append(길이[-1] + math.dist(p, q))
    칸 = max(16, int(길이[-1] / 5))
    잘게, i = [], 0
    for k in range(칸 + 1):
        s = 길이[-1] * k / 칸
        while i < len(점) - 2 and 길이[i + 1] < s:
            i += 1
        u = (s - 길이[i]) / ((길이[i + 1] - 길이[i]) or 1)
        잘게.append((점[i][0] + (점[i + 1][0] - 점[i][0]) * u, 점[i][1] + (점[i + 1][1] - 점[i][1]) * u))
    o = [circle(*잘게[0], sw / 2, fill=옅음, stroke='none', sw=0)]
    for k in range(칸):      # 토막 끝을 조금 겹쳐 이은 자리가 보이지 않게 한다
        (p, q), (u, v) = 잘게[k], 잘게[k + 1]
        d = math.dist((p, q), (u, v)) or 1
        o.append(line(p, q, u + (u - p) / d * 1.2, v + (v - q) / d * 1.2, stroke=_섞기(옅음, color, min(1, k / 칸 * 1.35)), sw=sw, stroke_linecap='butt'))
    return o + [head(x2, y2, a, color, size)]


def 휜화살(시작, 끝, 각, sw=5, size=16, 휨=100, 나감=0, **k):
    """시작에서 나감(도) 방향으로 나가 끝에 각(도) 방향으로 들어가는 부드러운 화살표."""
    a, b = math.radians(나감), math.radians(각)
    p1, p2 = (시작[0] + 휨 * math.cos(a), 시작[1] + 휨 * math.sin(a)), (끝[0] - 휨 * math.cos(b), 끝[1] - 휨 * math.sin(b))
    return 흐름선([tuple((1 - u) ** 3 * w0 + 3 * (1 - u) ** 2 * u * w1 + 3 * (1 - u) * u * u * w2 + u ** 3 * w3 for w0, w1, w2, w3 in zip(시작, p1, p2, 끝)) for u in [n / 40 for n in range(41)]], sw=sw, size=size, **k)


def 꺾은길(*점, r=28):
    """모서리를 둥글린 꺾은 길의 점들 — 흐름선에 넣는다."""
    o = [점[0]]
    for a, b, c in zip(점, 점[1:], 점[2:]):
        q = min(r, math.dist(a, b) / 2, math.dist(b, c) / 2)
        u, v = [(b[i] + (a[i] - b[i]) * q / math.dist(a, b)) for i in (0, 1)], [(b[i] + (c[i] - b[i]) * q / math.dist(b, c)) for i in (0, 1)]
        o += [tuple((1 - t) ** 2 * u[i] + 2 * (1 - t) * t * b[i] + t * t * v[i] for i in (0, 1)) for t in [n / 8 for n in range(9)]]
    return [*o, 점[-1]]


class Fig:
    def __init__(self, name):
        self.name, self.body, self.items, self.styles = name, [], [], []

    def add(self, *xs):
        for x in xs:
            self.body.extend(x if isinstance(x, list) else [x])
        return self

    def lab(self, title, desc, x, y, w, t=16, d=13, al='c', tc=None, dc=None, mid=False):
        """글 하나. x 는 al 이 c면 가운데 · l이면 왼쪽 끝 · r이면 오른쪽 끝, y 는 위(mid면 세로 가운데). w 는 폭."""
        if al == 'l' and x == 0:
            x = -10          # 글상자 안쪽 여백만큼 당겨 글의 왼쪽 끝을 장 제목과 맞춘다
        n = desc.count(' / ') + 1 if desc else 0
        m = title.count(' // ') + 1 if title else 0
        if mid:
            y = y - (m * 줄높이(t) + n * 줄높이(d)) / 2 - 5
        cx = x + w / 2 if al == 'l' else x - w / 2 if al == 'r' else x
        self.items.append(f'{title} | {desc} | {max(0, cx) / W * 100:.2f},{max(0, y) / H * 100:.2f},{w / W * 100:.2f}'.replace(' |  | ', ' | | '))
        self.styles.append([t, d, al, tc, dc])
        return self

    def write(self, folder):
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">\n' + '\n'.join(self.body) + '\n</svg>\n')
        Path(folder, self.name).write_bytes(점선_펴기(svg).encode('utf-8'))


# ── 빌드 ────────────────────────────────────────────────────────────────
def 빌더():
    spec = importlib.util.spec_from_file_location('deck2pptx', ROOT / '.claude/skills/hyd-course-deck/scripts/deck2pptx.py')
    b = importlib.util.module_from_spec(spec)
    sys.modules['deck2pptx'] = b
    spec.loader.exec_module(b)
    return b


def 짓기(md, out, 모양: dict, 쪽: dict | None = None, 뒤=None):
    """모양 = {그림 파일 이름: [[이름 pt, 설명 pt, 정렬, 이름 색, 설명 색], …]}. 삽화 장만 이 모양으로 그리고 나머지는 공용 빌더 그대로.
    뒤(prs) = 저장하기 바로 앞에 부르는 손질(표지 부제 색처럼). (빌더 모듈, 걸린 글 목록)을 돌려준다."""
    b = 빌더()
    al = {'c': b.PP_ALIGN.CENTER, 'l': b.PP_ALIGN.LEFT, 'r': b.PP_ALIGN.RIGHT}
    색 = lambda s, 기본: b.RGBColor.from_string(s[1:]) if s else 기본                      # noqa: E731

    걸림: list[str] = []      # 삽화 글자의 겹침 · 붙음. 파일은 쓰고(그림을 봐야 고친다) 끝에 돌려준다

    def 단계눈금(sl, s):
        m = re.match(r'(\d)단계 ', s.title)
        if not m:
            return
        cw, ch, gap = 0.2, 0.09, 0.06
        x0 = b.MX + b.CW - (7 * cw + 6 * gap)
        if b.MX + b.text_w(b.plain(s.title), b.TITLE_PT) * 0.97 > x0 - 0.2:
            b.FIT.errs.append(f'SLIDE {s.no:02d} 단계 눈금이 제목과 겹침')
        for i in range(7):
            sh = b.add_box(sl, x0 + i * (cw + gap), 0.65, cw, ch, b.SKY_D if i + 1 == int(m[1]) else b.LINE, radius=0.5)
            sh.name = f'단계 눈금 {i + 1}'

    def 자리(x, y, w, it, t, d, a):
        out = []
        for x0, y0, x1, y1 in b.label_rows(x, y, w, it, t, d):
            dx = {'c': 0, 'l': x + 0.1 - x0, 'r': x + w - 0.1 - x1}[a]
            out.append((x0 + dx, y0, x1 + dx, y1))
        return out

    def render_illust(sl, s, page, base):
        top, end = b.frame(sl, s, (쪽 or {}).get(s.no, page))
        단계눈금(sl, s)
        f = b.picture_file(base, s.fields['그림'])
        pic = sl.shapes.add_picture(b.pic_src(f), b.Inches(b.MX), b.Inches(top))
        pw = b.CW
        ph = pw * H / W
        pic.width, pic.height = b.Inches(pw), b.Inches(ph)
        px, py = b.MX, top
        이름 = Path(s.fields['그림']).name
        pic.name = '삽화:' + 이름
        ink = b.drawing_edges(f, pw, ph)
        꼴 = 모양[이름]
        assert len(꼴) == len(s.items), (이름, len(꼴), len(s.items))
        placed = []
        for it, (t, d, a, tc, dc) in zip(s.items, 꼴):
            nx, ny, nw = map(float, it.tag.split(','))
            w = pw * nw / 100
            x, y = px + pw * nx / 100 - w / 2, py + ph * ny / 100
            small = not it.plain_title
            title = it.shown_title
            it2 = b.Item(it.title.replace(' // ', '\v'), it.desc, it.tag)
            text = '\n'.join(it.lines) if small else title + ('\n' + '\n'.join(it.lines) if it.lines else '')
            n1 = 0 if small else b.line_count(title, t, w - 0.2)
            n2 = b.line_count('\n'.join(it.lines), d, w - 0.2) if it.lines else 0
            h = (n1 * t + n2 * d) * b.LINE_SPACING / 72 + 0.14
            label = text.replace('\n', ' ').replace('\v', ' ')
            b.add_text(sl, x, y, w, h, text, d, 색(dc, b.NAVY if small else b.MUTED), align=al[a], first_size=None if small else t,
                       first_color=색(tc, b.SKY_D if it.strong else b.NAVY), name=f'라벨 「{label}」', slide_no=s.no, space_after=1, shrink_tail=False)
            it2 = b.Item(it.plain_title.replace(' // ', '\n') if not small else '', it.desc, it.tag)
            rows = 자리(x - px, y - py, w, it2, t, d, a)
            if max(r[2] for r in rows) > pw + 0.02 or min(r[0] for r in rows) < -0.02 or rows[-1][3] > ph + 0.05:
                걸림.append(f'SLIDE {s.no:02d} 라벨 「{label}」이 그림 밖으로 나감')
            hit = b.label_on_drawing(ink, rows)
            if hit:
                걸림.append(f'SLIDE {s.no:02d} 라벨 「{label}」의 {hit}번째 줄이 그림과 겹치거나 붙음')
            g = b.LABEL_GAP
            for name, other in placed:
                if any(p[0] < q[2] + g and q[0] < p[2] + g and p[1] < q[3] + g and q[1] < p[3] + g for p in rows for q in other):
                    걸림.append(f'SLIDE {s.no:02d} 라벨 「{label}」이 라벨 「{name}」과 겹치거나 붙음')
            placed.append((label, rows))

    b.render_illust = render_illust
    if 뒤:
        저장 = b.save_stable
        b.save_stable = lambda prs, o: (뒤(prs), 저장(prs, o))[1]
    slides = b.build(Path(md), Path(out))
    errs = b.audit(Path(out), slides)
    if errs:
        raise b.DeckError('\n'.join(errs))
    return b, 걸림
