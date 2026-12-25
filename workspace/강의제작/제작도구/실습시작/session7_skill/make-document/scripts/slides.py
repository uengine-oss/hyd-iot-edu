"""발표 자료(.pptx)를 그린다. 장의 모양과 칸은 shapes.json, 색과 글자 크기는 design.json이 정한다."""
import io
import math
import re

from common import HOME, INK, LINE, WHITE, Design, beat_errors, check_cells, contrast, form_of, load, shade, width, wrap
from scenes import SCENES

W, H = 13.333, 7.5            # 슬라이드 크기(인치)
MX = 0.75                     # 좌우 여백
CW = W - 2 * MX               # 내용이 들어갈 폭
TOP, BOTTOM = 1.95, 6.75      # 제목 아래 내용이 들어갈 자리


def korean(run, font):
    """한글 글꼴과 「한국어」 표시. 이 표시가 없으면 파워포인트가 낱말 가운데서 줄을 바꾼다."""
    from pptx.oxml.ns import qn
    props = run._r.get_or_add_rPr()
    props.set('lang', 'ko-KR')
    props.append(props.makeelement(qn('a:ea'), {'typeface': font}))


def plain(shape):
    """파워포인트가 도형에 저절로 붙이는 스타일(그림자 등)을 뗀다."""
    from pptx.oxml.ns import qn
    style = shape._element.find(qn('p:style'))
    if style is not None:
        shape._element.remove(style)


TIE = re.compile(r'(?<![가-힣])(못|안|더|잘|꼭|또|이|그|저|한|두|세|네|첫|새|각|몇|수) (?=\S)')      # 뒷말과 떨어지면 어색한 한 글자 낱말 — 「말을 못 / 해」로 줄이 바뀌지 않게 붙임 빈칸으로 묶는다

QUOTE = re.compile('「[^」\n]{1,14}」')                 # 짧은 제목도 가운데서 줄이 바뀌지 않게 묶는다


EVERY = re.compile('매일|매주|매달|날마다|모든 |모두|내내|전부|항상|계속')
EXCEPT = re.compile('나머지|빼고|빼면|제외|[가-힣]만 ')      # 「목요일만 적고 나머지는 모두」처럼 예외를 밝힌 말은 맞는 말이다


def claim_errors(where, page, g):
    """「매일 지난주보다 많았다」처럼 모두를 묶어 말한 글이 그래프의 숫자와 맞는지. 하나라도 거꾸로면 그 값을 보여 준다."""
    now, before, names = g.get('값들') or [], g.get('비교 값들') or [], g.get('이름들') or []
    if not before or not len(now) == len(before) == len(names):
        return []
    up, down = ([f'{n}({a:g} · {g.get("비교 이름") or "비교"} {b:g})' for n, a, b in zip(names, now, before) if test(a, b)] for test in (lambda a, b: a > b, lambda a, b: a <= b))
    if not up or not down:
        return []
    texts = {k: str(page[k]) for k in ('제목', '덧붙임', '읽는 법', '맺음', '말할 것') if page.get(k)}
    said = [f'「{k}」 {s.strip()}' for k, t in texts.items() for s in re.split(r'(?<=[.?!])\s+', t) if EVERY.search(s) and '보다' in s and not EXCEPT.search(s)]
    return [f'{where} {x} — 숫자와 다릅니다. 더 큰 것: {", ".join(up)}. 크지 않은 것: {", ".join(down)}.' for x in said]


def manner(title):
    """장 제목을 지은 꼴 — 물음 · 문장 · 이름."""
    text = str(title).strip().rstrip('.!"”’」')
    return '물음' if text.endswith('?') else '문장' if text.endswith(('다', '요', '죠')) else '이름'


def sample_titles(path):
    """본보기 발표 자료의 장 제목들(첫 장은 뺀다) — 제목 칸이 있으면 그 글, 없으면 그 장에서 가장 큰 글."""
    from pptx import Presentation
    out = []
    for s in list(Presentation(path).slides)[1:]:
        title = s.shapes.title
        if title is None or not title.text_frame.text.strip():
            texts = [(max((r.font.size or 0 for p in x.text_frame.paragraphs for r in p.runs), default=0), -(x.top or 0), x.text_frame.text.strip()) for x in s.shapes if x.has_text_frame and x.text_frame.text.strip()]
            text = max(texts)[2] if texts else ''
        else:
            text = title.text_frame.text.strip()
        out += [text] if text else []
    return out


def sample_errors(pages):
    """본보기의 장 제목이 거의 한 꼴(물음 · 문장 · 이름)이면 새 자료의 제목도 그 꼴이어야 한다 — 글로만 부탁하면 놓친다."""
    how = {'물음': '듣는 사람이 궁금해할 물음으로 바꾸고, 답은 「덧붙임」에 적습니다', '문장': '문장으로 끝맺습니다', '이름': '문장이 아니라 짧은 이름으로 짓고, 하고 싶은 말은 「덧붙임」에 적습니다'}
    folder, out = HOME / 'samples', []
    for f in sorted(folder.glob('*.pptx')) if folder.is_dir() else []:
        titles = sample_titles(f)
        mine = [(i, p.get('제목')) for i, p in enumerate(pages, 1) if p.get('모양') not in ('표지', '목차', '나눔', '정리') and p.get('제목')]
        for kind in how:
            other = [(i, t) for i, t in mine if manner(t) != kind]
            if len(titles) > 1 and sum(manner(t) == kind for t in titles) >= len(titles) * 0.8 and other:
                out.append(f'본보기({f.name})는 장 제목이 {kind} 꼴입니다(「{titles[0]}」). 이 장들의 제목도 {how[kind]}: ' + ', '.join(f'{i}번째 「{t}」' for i, t in other))
    return out


class Page:
    """장 하나. 글을 놓을 때마다 칸에 들어가는지 재고, 안 들어가면 까닭을 모은다."""
    def __init__(self, deck, number, name, back=None):
        from pptx.dml.color import RGBColor
        self.deck, self.no, self.name, self.d = deck, number, name, deck.d
        s = self.d.size
        self.steps = sorted({s['가장 작은 글자'] - 2, s['가장 작은 글자'], s['본문'], s['소제목'], s['소제목'] + 4})
        self.s = deck.prs.slides.add_slide(deck.prs.slide_layouts[6])
        if back:
            self.s.background.fill.solid()
            self.s.background.fill.fore_color.rgb = RGBColor(*back)

    def text(self, x, y, w, h, text, size, color, bold=False, align='left', anchor='top', least=None, what='글', even=False):
        from pptx.dml.color import RGBColor
        from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
        from pptx.util import Inches, Pt
        rich, text = str(text), str(text).replace('**', '')
        size, lines, fits = self.fit(text, w, h, size, bold, least, even)
        if not fits:
            self.deck.errors.append(f'{self.no}번째 장({self.name}) — {what} 「{str(text)[:24]}」이 칸보다 깁니다. 말을 줄이거나 장을 나눕니다.')
        tied = QUOTE.sub(lambda m: m[0].replace(' ', '\u00a0'), TIE.sub(lambda m: m[1] + '\u00a0', rich))
        bound = wrap(tied.replace('**', ''), size, w - 0.06, bold)
        if len(bound) == len(lines) and max(width(x, size, bold) for x in bound) <= w:
            rich, text, lines = tied, tied.replace('**', ''), bound
        if even and len(lines) > 1:             # 줄 수가 그대로인 데까지 폭을 좁혀, 줄마다 길이가 비슷하게 나뉘게 한다. 가장 긴 낱말보다 좁히면 그 낱말이 가운데서 잘린다
            full, word = w, max(width(x, size, bold) for x in re.split('[ \n]', text)) + 0.16
            while w - 0.1 > max(1, word) and len(wrap(text, size, w - 0.16, bold)) == len(lines):
                w -= 0.1
            x += (full - w) / 2 if align == 'center' else 0
        box = self.s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        frame = box.text_frame
        frame.word_wrap = True
        frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
        frame.vertical_anchor = {'top': MSO_ANCHOR.TOP, 'middle': MSO_ANCHOR.MIDDLE, 'bottom': MSO_ANCHOR.BOTTOM}[anchor]
        hot = self.d.text if color in (INK, self.d.dark, self.d.muted) else color      # **이렇게** 적은 말의 색
        for i, para in enumerate(rich.split('\n')):
            p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
            p.alignment = {'left': PP_ALIGN.LEFT, 'center': PP_ALIGN.CENTER, 'right': PP_ALIGN.RIGHT}[align]
            p.line_spacing = 1.1
            for k, part in enumerate(para.split('**')):
                if part:
                    r = p.add_run()
                    r.text = part
                    r.font.size, r.font.bold, r.font.name = Pt(size), bold or k % 2 == 1, self.d.font
                    r.font.color.rgb = RGBColor(*(hot if k % 2 else color))
                    korean(r, self.d.font)
        return len(lines) * size * LINE / 72

    def fit(self, text, w, h, size, bold=False, least=None, even=True):
        """칸에 들어가는 글자 크기를 찾는다. 돌려주는 것: 크기, 나뉜 줄, 들어갔는지."""
        least = min(size, least or max(self.d.size['가장 작은 글자'], size * 0.8))
        size, steps = self.step(size), self.steps
        least = max([s for s in steps if s <= least] or [steps[0]]) if least <= steps[-1] else least
        while True:
            lines = wrap(text, size, w - 0.06, bold)
            inside = len(lines) * size * LINE / 72 <= h + 0.01 and max(width(x, size, bold) for x in lines) <= w
            tail = not even and len(lines) > 1 and width(lines[-1], size, bold) < w * 0.25      # 끝 줄에 한 낱말만 남음(줄 길이를 고르게 나누는 글은 그럴 일이 없다)
            free = size > steps[-1]                 # 장 제목보다 큰 글만 조금씩 줄여 맞춘다
            below = max([s for s in steps if s < size] or [0])
            lonely = tail and (size - 0.5 >= max(least, size - 2) and self._shorter(text, size, w, bold, len(lines)) if free else below >= least and len(wrap(text, below, w - 0.06, bold)) < len(lines))
            if inside and not lonely:
                return size, lines, True
            if (size - 0.5 if free else below) < least:
                return size, lines, inside
            size = max(size - 0.5, steps[-1]) if free else below

    def step(self, size):
        """장 제목보다 작은 글은 정해 둔 몇 가지 크기만 쓴다 — 15 · 16 · 17처럼 비슷한 크기가 한 장에 섞이면 어지러워 보인다."""
        return size if size > self.steps[-1] + 1.5 else min(self.steps, key=lambda s: (abs(s - size), s))

    def same(self, texts, w, h, size, bold=False, least=None):
        """한 장에 나란히 놓이는 글들이 함께 쓸 크기 — 가장 많이 줄여야 하는 글에 맞춘다."""
        return min(self.fit(str(x).replace('**', ''), w, h, size, bold, least)[0] for x in texts)

    def wide(self, text, size, bold=False):
        return width(str(text).replace('**', ''), size, bold)

    def _shorter(self, text, size, w, bold, lines):
        """조금 줄이면 줄 수가 줄어드나 — 그때만 끝 낱말 때문에 글자를 줄인다."""
        return any(len(wrap(text, size - k, w - 0.06, bold)) < lines for k in (0.5, 1, 1.5, 2))

    def shape(self, kind, x, y, w, h, fill=None, line=None, thick=1.5, round_=0.12):
        from pptx.dml.color import RGBColor
        from pptx.enum.shapes import MSO_SHAPE
        from pptx.util import Inches, Pt
        s = self.s.shapes.add_shape({'면': MSO_SHAPE.ROUNDED_RECTANGLE, '네모': MSO_SHAPE.RECTANGLE, '원': MSO_SHAPE.OVAL}[kind],
                                    Inches(x), Inches(y), Inches(w), Inches(h))
        if kind == '면':
            s.adjustments[0] = min(0.5, round_ / min(w, h))
        plain(s)
        if fill:
            s.fill.solid()
            s.fill.fore_color.rgb = RGBColor(*fill)
        else:
            s.fill.background()
        if line:
            s.line.color.rgb, s.line.width = RGBColor(*line), Pt(thick)
        else:
            s.line.fill.background()
        return s

    def path(self, points, thick=3.25, close=False, fill=None, color=None, faint=False):
        """점을 이은 길. 그냥 두면 옅은 색에서 짙은 색으로 가는 화살표, close면 닫힌 도형."""
        from pptx.dml.color import RGBColor
        from pptx.oxml.ns import qn
        from pptx.util import Inches, Pt
        at = [(Inches(x), Inches(y)) for x, y in points]
        make = self.s.shapes.build_freeform(at[0][0], at[0][1], scale=1.0)
        make.add_line_segments(at[1:], close=close)
        s = make.convert_to_shape()
        plain(s)
        if close:
            s.fill.solid()
            s.fill.fore_color.rgb = RGBColor(*fill)
            s.line.color.rgb, s.line.width = RGBColor(*color), Pt(thick)
            return s
        s.fill.background()
        s.line.width = Pt(thick)
        ln = s.line._get_or_add_ln()
        for e in list(ln):
            ln.remove(e)
        ln.set('cap', 'rnd')
        (x1, y1), (x2, y2) = points[0], points[-1]
        ends = [(shade(self.d.muted, 0.86, 0.2), shade(self.d.muted, 0.62, 0.2)) if faint else (shade(self.d.main, 0.85, 0.7), self.d.main)][0]
        grad = ln.makeelement(qn('a:gradFill'), {'rotWithShape': '1'})
        stops = grad.makeelement(qn('a:gsLst'), {})
        for pos, c in ((0, ends[0]), (70000, ends[1]), (100000, ends[1])):
            g = stops.makeelement(qn('a:gs'), {'pos': str(pos)})
            g.append(g.makeelement(qn('a:srgbClr'), {'val': '%02X%02X%02X' % tuple(c)}))
            stops.append(g)
        grad.append(stops)
        grad.append(grad.makeelement(qn('a:lin'), {'ang': str(round(math.degrees(math.atan2(y2 - y1, x2 - x1)) % 360 * 60000)), 'scaled': '0'}))
        ln.append(grad)
        ln.append(ln.makeelement(qn('a:round'), {}))
        ln.append(ln.makeelement(qn('a:tailEnd'), {'type': 'triangle', 'w': 'med', 'len': 'med'}))
        return s

    def dot(self, cx, cy, r, text):
        """번호가 든 작은 동그라미."""
        self.shape('원', cx - r, cy - r, 2 * r, 2 * r, fill=self.d.main)
        self.text(cx - r, cy - r, 2 * r, 2 * r, text, r * 58, self.d.on(self.d.main), bold=True, align='center', anchor='middle', least=7)

    def halo(self, cx, cy, r, name):
        """눈길이 가장 먼저 가야 할 하나 — 채운 동그라미에 옅은 고리 둘."""
        d = self.d
        for k, light in ((1.3, 0.91), (1.14, 0.8)):
            self.shape('원', cx - r * k, cy - r * k, 2 * r * k, 2 * r * k, fill=shade(d.main, light, 0.75))
        self.shape('원', cx - r, cy - r, 2 * r, 2 * r, fill=d.main)
        self.icon(name, cx, cy, r * 1.05, d.on(d.main))

    def room(self, c):
        """내용이 들어갈 위와 아래. 「맺음」이 있으면 맨 아래에 띠를 두고 그만큼 줄인다."""
        if not c.get('맺음'):
            return TOP, BOTTOM
        d = self.d
        self.shape('면', MX, BOTTOM - 0.6, CW, 0.6, fill=d.dark, round_=0.12)
        self.text(MX + 0.3, BOTTOM - 0.6, CW - 0.6, 0.6, str(c['맺음']).replace('**', ''), 18, d.on(d.dark), bold=True, align='center', anchor='middle', least=14, what='맺음')
        return TOP, BOTTOM - 0.78

    def rule(self, x1, y1, x2, y2, color, thick=1):
        from pptx.dml.color import RGBColor
        from pptx.enum.shapes import MSO_CONNECTOR
        from pptx.util import Inches, Pt
        c = self.s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
        plain(c)
        c.line.color.rgb, c.line.width = RGBColor(*color), Pt(thick)

    def icon(self, name, cx, cy, size, color):
        from PIL import Image
        from pptx.util import Inches
        mask = Image.open(HOME / 'icons' / f'{self.deck.icons[name]}.png').convert('L')
        im = Image.new('RGBA', mask.size, tuple(color) + (0,))
        im.putalpha(mask)
        raw = io.BytesIO()
        im.save(raw, 'PNG')
        raw.seek(0)
        self.s.shapes.add_picture(raw, Inches(cx - size / 2), Inches(cy - size / 2), Inches(size), Inches(size))

    def ring(self, cx, cy, r, name=None, text=None, strong=False, dull=False):
        """겹고리 동그라미. 안에 아이콘이나 번호가 든다."""
        d = self.d
        if dull:                                    # 견주기에서 덜 눈에 띄어야 하는 쪽
            self.shape('원', cx - r * 0.9, cy - r * 0.9, 1.8 * r, 1.8 * r, fill=WHITE, line=shade(d.muted, 0.75, 0.15), thick=1.75)
            self.icon(name, cx, cy, r, d.muted)
            return
        self.shape('원', cx - r, cy - r, 2 * r, 2 * r, fill=WHITE, line=d.light, thick=1.25)
        k = r * 0.84
        self.shape('원', cx - k, cy - k, 2 * k, 2 * k, fill=d.main if strong else WHITE, line=d.main, thick=2.25)
        color = d.on(d.main) if strong else d.text
        if name:
            self.icon(name, cx, cy, r * 1.02, color)
        if text:
            self.text(cx - r, cy - r, 2 * r, 2 * r, text, r * 36, color, bold=True, align='center', anchor='middle', least=9)

    def head(self, c):
        d = self.d
        self.text(MX, 0.5 if self.deck.lead else 0.78, CW, 0.62, c['제목'], d.size['장 제목'], d.dark, bold=True, what='제목')
        if c.get('덧붙임'):
            self.text(MX, 1.14, CW, 0.36, c['덧붙임'], d.size['본문'] - 1, d.muted, what='덧붙임')
        self.rule(MX, 1.62, W - MX, 1.62, d.grey)
        foot = f'출처  {c["출처"]}' if c.get('출처') else d.foot
        if foot:
            self.text(MX, 6.98, CW - 1, 0.28, foot, 11, d.muted, least=9, what='출처')
        if d.page:
            self.text(W - MX - 0.8, 6.98, 0.8, 0.28, str(self.no), 11, d.muted, align='right', least=9)


# ───────────── 장 모양마다 그리는 법 ─────────────
def draw_cover(deck, no, c):
    d = deck.d
    p = Page(deck, no, '표지', back=d.dark)
    on = d.on(d.dark)
    soft = shade(d.main, 0.86, 0.6)
    p.shape('네모', MX, 2.02, 0.9, 0.07, fill=d.light)
    used = p.text(MX, 2.35, 7.4, 1.95, c['제목'], d.size['표지 제목'], on, bold=True, least=30, what='제목', even=True)
    p.text(MX, 2.35 + used + 0.28, 7.2, 0.9, c['한 줄'], 19, soft, what='한 줄')
    if c.get('누가'):
        p.text(MX, 6.45, 7.2, 0.4, c['누가'], 15, soft, what='누가')
    cx, cy = 10.55, 3.75
    for r, color in ((2.45, shade(d.main, 0.24, 0.55)), (1.95, shade(d.main, 0.31, 0.6))):
        p.shape('원', cx - r, cy - r, 2 * r, 2 * r, fill=color)
    p.shape('원', cx - 1.42, cy - 1.42, 2.84, 2.84, fill=d.light)
    p.icon(c['아이콘'], cx, cy, 1.75, d.on(d.light) if contrast(d.dark, d.light) < 4 else d.dark)


def draw_one(deck, no, c):
    d = deck.d
    p = Page(deck, no, '한마디', back=d.pale)
    p.text(MX, 0.62, 8, 0.4, c['제목'], 17, d.text, bold=True, what='제목')
    used = len(wrap(c['큰 말'], 38, 7.6, True)) * 38 * LINE / 72
    y = max(1.6, 3.55 - used / 2 - (0.4 if c.get('받침') else 0))
    used = p.text(MX, y, 7.6, 3.0, c['큰 말'], 38, d.dark, bold=True, least=28, what='큰 말', even=True)
    if c.get('받침'):
        p.text(MX, y + used + 0.3, 7.2, 1.2, c['받침'], 18, d.muted, what='받침', even=True)
    if c.get('출처'):
        p.text(MX, 6.98, CW - 1, 0.28, f'출처  {c["출처"]}', 11, d.muted, least=9, what='출처')
    p.ring(10.7, 3.75, 1.6, c['아이콘'])
    if d.page:
        p.text(W - MX - 0.8, 6.98, 0.8, 0.28, str(no), 11, d.muted, align='right', least=9)


def draw_side(deck, no, c):
    d, items = deck.d, c['묶음']
    p = Page(deck, no, '나란히')
    p.head(c)
    y0, y1 = p.room(c)
    n, gap = len(items), 0.32
    w = (CW - gap * (n - 1)) / n
    size = d.size['본문']
    lines = max(len(wrap(it['설명'], size, w - 0.76)) for it in items)
    h = min(y1 - y0, 4.5, 2.5 + lines * size * LINE / 72 + 0.45)         # 글 양에 맞춘 칸 높이
    y = y0 + (y1 - y0 - h) * 0.42
    size = p.same([it['설명'] for it in items], w - 0.7, h - 2.6, size)
    big = p.same([it['이름'] for it in items], w - 0.7, 0.48, d.size['소제목'], True, 16)
    for i, it in enumerate(items):
        x, strong = MX + i * (w + gap), c.get('강조') == i + 1
        p.shape('면', x, y, w, h, fill=d.pale if strong or not c.get('강조') else d.panel, round_=0.22)
        p.ring(x + 0.95, y + 0.98, 0.6, it['아이콘'], strong=strong)
        p.text(x + 0.35, y + 1.83, w - 0.7, 0.48, it['이름'], big, d.text if strong else d.dark, bold=True, least=big, what='이름')
        p.text(x + 0.35, y + 2.42, w - 0.7, h - 2.6, it['설명'], size, INK, least=size, what='설명', even=True)


def draw_versus(deck, no, c):
    d, rows = deck.d, c['줄']
    p = Page(deck, no, '비교')
    p.head(c)
    lab, gap = 1.75, 0.3
    w = (CW - lab - gap) / 2
    y, y1 = p.room(c)
    x1, x2, h = MX + lab, MX + lab + w + gap, y1 - y
    pick = c.get('권하는 쪽') != '없음'          # 권하는 쪽이 있으면 왼쪽을 흐리게, 없으면 둘을 똑같이 그린다
    p.shape('면', x1, y, w, h, fill=d.panel if pick else d.pale, round_=0.22)
    p.shape('면', x2, y, w, h, fill=d.pale, round_=0.22)
    p.text(x1 + 0.35, y + 0.25, w - 0.7, 0.45, c['왼쪽'], d.size['소제목'], d.muted if pick else d.text, bold=True, what='왼쪽')
    p.text(x2 + 0.35, y + 0.25, w - 0.7, 0.45, c['오른쪽'], d.size['소제목'], d.text, bold=True, what='오른쪽')
    y0, rh = y + 0.9, (h - 1.0) / len(rows)
    size = min(p.same([r['왼쪽'] for r in rows], w - 0.7, rh, d.size['본문'] + 1),
               p.same([r['오른쪽'] for r in rows], w - 0.7, rh, d.size['본문'] + 1, pick))
    for i, r in enumerate(rows):
        yy = y0 + i * rh
        p.rule(x1 + 0.35, yy, x1 + w - 0.35, yy, d.grey if pick else d.light)
        p.rule(x2 + 0.35, yy, x2 + w - 0.35, yy, d.light)
        p.text(MX, yy, lab - 0.2, rh, r['무엇'], d.size['본문'], d.dark, bold=True, anchor='middle', what='무엇')
        p.text(x1 + 0.35, yy, w - 0.7, rh, r['왼쪽'], size, INK, anchor='middle', least=size, what='왼쪽')
        p.text(x2 + 0.35, yy, w - 0.7, rh, r['오른쪽'], size, d.dark if pick else INK, bold=pick, anchor='middle', least=size, what='오른쪽')


def draw_steps(deck, no, c):
    d, items = deck.d, c['단계']
    p = Page(deck, no, '순서')
    p.head(c)
    y0, y1 = p.room(c)
    n = len(items)
    w = (CW - 0.5) / n
    size = d.size['본문']
    lines = max(len(wrap(it['설명'], size, w - 0.36)) for it in items)
    h = min(y1 - y0, 3.05 + lines * size * LINE / 72 + 0.4)
    y = y0 + (y1 - y0 - h) * 0.42
    r, cy = 0.78, y + 1.25
    p.shape('면', MX, y, CW, h, fill=d.pale, round_=0.25)
    size = p.same([it['설명'] for it in items], w - 0.3, h - 3.05, size)
    big = p.same([f'0  {it["이름"]}' for it in items], w - 0.2, 0.45, d.size['소제목'], True, 14)
    for i, it in enumerate(items):
        cx = MX + 0.25 + w * (i + 0.5)
        if i:
            p.path([(cx - w + r + 0.12, cy), (cx - r - 0.14, cy)])
        p.ring(cx, cy, r, it['아이콘'], strong=i == n - 1)
        p.text(cx - w / 2 + 0.1, y + 2.35, w - 0.2, 0.45, f'{i + 1}  {it["이름"]}', big, d.dark, bold=True, align='center', least=big, what='이름')
        p.text(cx - w / 2 + 0.15, y + 2.9, w - 0.3, h - 3.05, it['설명'], size, INK, align='center', least=size, what='설명', even=True)


def draw_numbers(deck, no, c):
    d, items = deck.d, c['숫자들']
    p = Page(deck, no, '숫자')
    p.head(c)
    n = len(items)
    if n == 1 and c.get('받침'):
        it, y, h, w = items[0], 2.1, 4.35, 5.1
        p.shape('면', MX, y, w, h, fill=d.pale, round_=0.25)
        p.text(MX + 0.3, y + 0.75, w - 0.6, 1.75, it['값'], d.size['큰 숫자'] + 28, d.text, bold=True, align='center', anchor='middle', least=48, what='값')
        p.text(MX + 0.4, y + 2.75, w - 0.8, 1.0, it['뜻'], d.size['본문'] + 4, d.dark, align='center', what='뜻', even=True)
        p.text(MX + w + 0.65, y, CW - w - 0.85, h, c['받침'], d.size['본문'] + 9, d.dark, anchor='middle', what='받침', even=True)
        return
    y, h = (2.25, 3.15) if c.get('받침') else (2.45, 3.6)
    p.shape('면', MX, y, CW, h, fill=d.pale, round_=0.25)
    w = CW / n
    big = p.same([it['값'] for it in items], w - 0.4, 1.3, d.size['큰 숫자'], True, 34)
    for i, it in enumerate(items):
        x = MX + i * w
        if i:
            p.rule(x, y + 0.6, x, y + h - 0.6, d.light, 1.25)
        p.text(x + 0.2, y + 0.45, w - 0.4, 1.3, it['값'], big, d.text, bold=True, align='center', anchor='middle', least=big, what='값')
        p.text(x + 0.3, y + 1.85, w - 0.6, 0.95, it['뜻'], d.size['본문'] + 2, d.dark, align='center', what='뜻')
    if c.get('받침'):
        p.text(MX, y + h + 0.35, CW, 0.75, c['받침'], d.size['본문'] + 2, INK, align='center', what='받침')


NUMBER = re.compile(r'[-+±]?[\d,.]+ ?(%|[가-힣a-zA-Z]{0,3})')


def cell_line(cell, side, color, thick):
    """표 칸의 위(T) · 아래(B) 선."""
    from pptx.oxml.ns import qn
    props = cell._tc.get_or_add_tcPr()
    ln = props.makeelement(qn(f'a:ln{side}'), {'w': str(round(thick * 12700)), 'cap': 'flat', 'cmpd': 'sng'})
    fill = ln.makeelement(qn('a:solidFill'), {})
    fill.append(fill.makeelement(qn('a:srgbClr'), {'val': '%02X%02X%02X' % tuple(color)}))
    ln.append(fill)
    spot = sum(e.tag in (qn('a:lnL'), qn('a:lnR'), qn('a:lnT')) for e in props)
    props.insert(spot, ln)


def draw_table(deck, no, c):
    from pptx.dml.color import RGBColor
    from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
    from pptx.util import Inches, Pt
    d, head, rows = deck.d, c['머리'], c['줄']
    p = Page(deck, no, '표')
    p.head(c)
    y0, y1 = p.room(c)
    n, big = len(head), d.size['본문'] + (6 if len(rows) <= 3 else 3 if len(rows) <= 5 else 0)
    right = {i for i in range(1, n) if all(NUMBER.fullmatch(str(r[i]).strip()) for r in rows)}
    need = [max(width(str(r[i]), big, True) for r in [head] + rows) for i in range(n)]
    share = [max(1.3, min(x, 5.2)) for x in need]
    ws = [CW * s / sum(share) for s in share]
    top = 0.62
    rh = min({1: 1.5, 2: 1.45, 3: 1.25}.get(len(rows), 1.0), (y1 - y0 - top) / len(rows))
    t = p.s.shapes.add_table(len(rows) + 1, n, Inches(MX), Inches(2.0), Inches(CW), Inches(top + rh * len(rows))).table
    pr = t._tbl.tblPr
    for a in ('firstRow', 'bandRow'):
        pr.set(a, '0')
    for i, x in enumerate(ws):
        t.columns[i].width = Inches(x)
    for j in range(len(rows) + 1):
        t.rows[j].height = Inches(rh if j else top)
        for i in range(n):
            cell, val = t.cell(j, i), str(rows[j - 1][i] if j else head[i])
            size, bold = (big - 2, True) if not j else (big, i == 0)
            size, _, fits = p.fit(val, ws[i] - 0.34, (rh if j else top) - 0.06, size, bold, d.size['가장 작은 글자'])
            if not fits:
                deck.errors.append(f'{no}번째 장(표) — 「{val[:20]}」이 칸보다 깁니다. 말을 줄입니다.')
            cell.fill.background()
            cell_line(cell, 'B', d.dark if j in (0, len(rows)) else d.grey, 1.25 if j in (0, len(rows)) else 0.75)
            if not j:
                cell_line(cell, 'T', d.dark, 2)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = cell.margin_right = Inches(0.16)
            cell.margin_top = cell.margin_bottom = Inches(0.03)
            q = cell.text_frame.paragraphs[0]
            q.alignment = PP_ALIGN.RIGHT if i in right else PP_ALIGN.LEFT
            r = q.add_run()
            cell.text_frame.word_wrap = True
            r.text, r.font.size, r.font.bold, r.font.name = val, Pt(size), bold, d.font
            r.font.color.rgb = RGBColor(*(d.muted if not j else d.dark if i == 0 else INK))
            korean(r, d.font)


def plot(p, c, x, y, w, h):
    """막대 · 꺾은선. 비교 값들이 있으면 옅은 색으로 나란히 둔다. 파워포인트에서 숫자를 고칠 수 있는 진짜 그래프다."""
    from pptx.chart.data import CategoryChartData
    from pptx.dml.color import RGBColor
    from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_MARKER_STYLE
    from pptx.util import Inches, Pt
    d, other, bar, pick = p.d, c.get('비교 값들'), c['종류'] == '막대', c.get('강조')
    data = CategoryChartData()
    data.categories = c['이름들']
    if other:
        data.add_series(c.get('비교 이름') or '전', other)
    data.add_series(c.get('값 이름') or c.get('단위') or '값', c['값들'])
    ch = p.s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED if bar else XL_CHART_TYPE.LINE_MARKERS, Inches(x), Inches(y), Inches(w), Inches(h), data).chart
    ch.has_legend = ch.has_title = False
    ch.font.size, ch.font.name = Pt(14), d.font
    ch.font.color.rgb = RGBColor(*d.muted)
    ch.value_axis.visible = ch.value_axis.has_major_gridlines = False
    every = c['값들'] + (other or [])
    low, high = min(every), max(every)
    if low >= 0:                                    # 막대는 0에서 시작해야 길이가 값과 맞는다. 꺾은선은 달라지는 모습이 보이게 둔다
        ch.value_axis.minimum_scale = 0 if bar else max(0, low - (high - low) * 0.6)
    ch.category_axis.format.line.color.rgb = RGBColor(*d.grey)
    ch.category_axis.has_major_gridlines = False
    area = ch.plots[0]
    unit, whole = str(c.get('단위') or '').replace('"', ''), all(float(v).is_integer() for v in every)
    if bar:
        area.gap_width, area.overlap = (70, -4) if other else (55, 0)
    for k, ser in enumerate(area.series):
        new = k == len(area.series) - 1             # 마지막이 봐야 할 쪽
        color = d.main if new else shade(d.main, 0.82, 0.35)
        lab = ser.data_labels
        lab.show_value = new or len(every) <= 14            # 점이 많으면 비교하는 쪽의 숫자는 뺀다
        lab.font.size, lab.font.bold, lab.font.name = Pt(15 if new else 13), new, d.font
        lab.font.color.rgb = RGBColor(*(d.dark if new else d.muted))
        lab.number_format, lab.number_format_is_linked = ('#,##0' if whole else '#,##0.0##') + (f'"{unit}"' if unit and len(c['값들']) <= 7 else ''), False
        lab.position = XL_LABEL_POSITION.OUTSIDE_END if bar else XL_LABEL_POSITION.ABOVE if new else XL_LABEL_POSITION.BELOW
        if bar:
            ser.format.fill.solid()
            ser.format.fill.fore_color.rgb = RGBColor(*(shade(d.main, 0.8, 0.6) if new and pick and not other else color))
            if new and pick and not other:
                pt = ser.points[pick - 1]
                pt.format.fill.solid()
                pt.format.fill.fore_color.rgb = RGBColor(*d.main)
        else:
            ser.smooth = False
            ser.format.line.color.rgb, ser.format.line.width = RGBColor(*color), Pt(3.25 if new else 2.25)
            ser.marker.style, ser.marker.size = XL_MARKER_STYLE.CIRCLE, 10 if new else 7
            ser.marker.format.fill.solid()
            ser.marker.format.fill.fore_color.rgb = RGBColor(*(WHITE if new else color))
            ser.marker.format.line.color.rgb = RGBColor(*color)
            ser.marker.format.line.width = Pt(2.25)
            if other and len(other) <= 7:           # 두 선이 엇갈리면 위에 있는 값은 위에, 아래에 있는 값은 아래에
                for i, (a, b) in enumerate(zip(c['값들'], other)):
                    tag = ser.points[i].data_label
                    tag.font.size, tag.font.bold, tag.font.name = Pt(15 if new else 13), new, d.font
                    tag.font.color.rgb = RGBColor(*(d.dark if new else d.muted))
                    tag.position = XL_LABEL_POSITION.ABOVE if (a >= b) == new else XL_LABEL_POSITION.BELOW


def legend(p, g, x, y):
    """비교 값이 있는 그래프 위에 어느 색이 무엇인지 — 차지한 높이를 돌려준다."""
    if not g.get('비교 값들'):
        return 0
    for name, color in ((g.get('비교 이름') or '전', shade(p.d.main, 0.82, 0.35)), (g.get('값 이름') or '이번', p.d.main)):
        p.shape('원', x, y + 0.08, 0.15, 0.15, fill=color)
        p.text(x + 0.22, y, 1.6, 0.3, name, 13, p.d.muted, least=11, what='이름', anchor='middle')
        x += 0.5 + p.wide(name, 13)
    return 0.3


def draw_chart(deck, no, c):
    d = deck.d
    p = Page(deck, no, '그래프')
    p.head(c)
    y0, y1 = p.room(c)
    down = legend(p, c, MX + 0.1, y0)
    plot(p, c, MX, y0 + down, 7.9, y1 - y0 - down)
    p.shape('면', 9.0, y0 + 0.2, W - MX - 9.0, y1 - y0 - 0.45, fill=d.pale, round_=0.22)
    p.ring(9.85, y0 + 1.05, 0.5, '돋보기')
    p.text(9.35, y0 + 1.75, W - MX - 9.7, y1 - y0 - 2.15, c['읽는 법'], d.size['소제목'] - 1, d.dark, bold=True, least=14, what='읽는 법', even=True)


def draw_end(deck, no, c):
    d, items = deck.d, c['남는 것']
    p = Page(deck, no, '정리')
    p.head(c)
    n = len(items)
    rh, more = min({1: 2.2, 2: 1.95, 3: 1.6}.get(n, 1.45), (BOTTOM - TOP) / n), {1: 4, 2: 4, 3: 2}.get(n, 0)
    y = TOP + (BOTTOM - TOP - rh * n) / 2
    size = p.same([it['설명'] for it in items if it.get('설명')] or [''], CW - 6.6, rh - 0.18, d.size['본문'])
    for i, it in enumerate(items):
        yy = y + i * rh
        p.shape('면', MX, yy + 0.09, CW, rh - 0.18, fill=d.pale if i % 2 == 0 else d.panel, round_=0.2)
        p.ring(MX + 0.75, yy + rh / 2, min(0.42, rh * 0.33), text=str(i + 1), strong=True)
        if it.get('설명'):
            p.text(MX + 1.5, yy + 0.09, 4.55, rh - 0.18, it['말'], d.size['소제목'], d.dark, bold=True, anchor='middle', least=16, what='말')
            p.text(MX + 6.3, yy + 0.09, CW - 6.6, rh - 0.18, it['설명'], size, INK, anchor='middle', least=size, what='설명')
        else:
            p.text(MX + 1.5, yy + 0.09, CW - 1.9, rh - 0.18, it['말'], d.size['소제목'] + 3 + more, d.dark, bold=True, anchor='middle', least=16, what='말')


def scene(name, draw):
    """scenes.py의 장 — 제목까지 그린 다음 맡긴다."""
    def run(deck, no, c):
        p = Page(deck, no, name, back=deck.d.pale if name == '나눔' else None)
        if name != '나눔':
            p.head(c)
        draw(p, c)
    return run


DRAW = {'표지': draw_cover, '한마디': draw_one, '나란히': draw_side, '비교': draw_versus, '순서': draw_steps,
        '숫자': draw_numbers, '표': draw_table, '그래프': draw_chart, '정리': draw_end} | {k: scene(k, f) for k, f in SCENES.items()}


# ───────────── 검사와 만들기 ─────────────
def check(content):
    book = load(HOME / 'shapes.json')
    icons = load(HOME / 'icons/names.json')
    icons |= {v: v for v in icons.values()}          # 영어 이름으로 적어도 받는다
    out, form, pages = [], form_of(content.get('틀', 'presentation')), content.get('장') or []
    for page in pages:                               # 틀에 정해 둔 늘 같은 값(발표하는 사람 같은 것)은 코드가 표지에 채운다
        if page.get('모양') == '표지':
            page.update({k: r['기본값'] for k, r in form.get('맨 위 칸', {}).items() if r.get('기본값') and page.get(k) in (None, '', '확인 필요')})
    kinds = [p.get('모양') for p in pages]
    low, high = form['장 수']
    if not low <= len(pages) <= high:
        out.append(f'장이 {len(pages)}개입니다. 이 틀은 {low}개에서 {high}개까지입니다.')
    out += beat_errors(form, pages)
    out += [f'「{k}」 모양이 꼭 한 장 들어가야 합니다.' for k in form.get('꼭 들어갈 모양', []) if k not in kinds]
    out += [f'{i}번째 장 — 이 틀에서는 「{k}」 모양을 쓰지 않습니다.' for i, k in enumerate(kinds, 1) if k in form.get('쓰지 않을 모양', [])]
    for i, page in enumerate(pages, 1):
        kind = page.get('모양')
        if kind not in book['모양']:
            out.append(f'{i}번째 장 — 「{kind}」 모양이 없습니다. 있는 모양: {" · ".join(book["모양"])}')
            continue
        where = f'{i}번째 장({kind})'
        shape = book['모양'][kind]
        rules = {k: v for k, v in (book['모든 장'] | shape['칸']).items() if k not in shape.get('쓰지 않는 칸', [])} | {'대목': {'글자': 40, '없어도 됨': True}}
        check_cells(where, rules, page, icons, out)
        if i > 1 and kind == kinds[i - 2]:
            out.append(f'{where} — 바로 앞 장과 모양이 같습니다. 다른 모양으로 바꾸거나 한 장으로 합칩니다.')
        if kind == '표' and isinstance(page.get('줄'), list) and any(not isinstance(r, list) or len(r) != len(page.get('머리') or []) for r in page['줄']):
            out.append(f'{where} — 줄마다 칸 수가 머리와 같아야 합니다.')
        g = page if kind == '그래프' else page.get('그래프') if kind == '한눈에' else None
        if isinstance(g, dict) and any(g.get(k) and len(g[k]) != len(g.get('이름들') or []) for k in ('값들', '비교 값들')):
            out.append(f'{where} — 그래프의 이름과 값의 개수가 다릅니다.')
        if isinstance(g, dict) and len(g.get('이름들') or []) > 7 and any(len(str(x)) > 5 for x in g['이름들']):
            out.append(f'{where} 「이름들」 — 일곱 개가 넘으면 이름을 다섯 글자 안으로 줄입니다(1월, 12/7).')
        if isinstance(g, dict):
            out += claim_errors(where, page, g)
        if kind == '시간 흐름' and not page.get('맺음') and not any(isinstance(x, dict) and x.get('설명') for x in page.get('때') or []):
            out.append(f'{where} — 이름만 있어 장이 비어 보입니다. 설명을 적습니다. 자료에 더 쓸 것이 없으면 다른 장의 내용(그사이에 생긴 문제와 조치 같은 것)과 한 장으로 합칩니다.')
        if kind == '역할 나누기' and any(isinstance(j, dict) and isinstance(j.get('누가'), int) and j['누가'] > len(page.get('맡는 이') or []) for j in page.get('일') or []):
            out.append(f'{where} 「누가」 — 맡는 이의 번호를 적습니다. {len(page.get("맡는 이") or [])}번까지 있습니다.')
        size = len(page.get({'나란히': '묶음', '그래프': '값들', '갈래': '길', '시간 흐름': '때', '역할 나누기': '일'}.get(kind, ''), []) or [])
        if size and isinstance(page.get('강조'), int) and page['강조'] > size:
            out.append(f'{where} 「강조」 — {size}번까지 있습니다.')
    return out + sample_errors(pages), icons


class Deck:
    def __init__(self, content, icons):
        from pptx import Presentation
        from pptx.util import Inches
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = Inches(W), Inches(H)
        self.d, self.icons, self.errors = Design(), icons, []
        self.lead = any(page.get('덧붙임') for page in content['장'])      # 덧붙임이 한 장이라도 있으면 모든 장의 제목을 그 위에, 하나도 없으면 줄에 가깝게 — 한 자료 안에서 제목 높이는 늘 같다
        for i, page in enumerate(content['장'], 1):
            DRAW[page['모양']](self, i, page)
            if page.get('말할 것'):
                self.prs.slides[i - 1].notes_slide.notes_text_frame.text = page['말할 것']
        about = self.prs.core_properties
        about.title, about.author, about.last_modified_by = content['장'][0]['제목'], '', ''


def build(content, target):
    """걸린 곳의 목록을 돌려준다. 비어 있으면 파일을 만든 것이다."""
    errors, icons = check(content)
    if errors:
        return errors, ''
    deck = Deck(content, icons)
    if not deck.errors and target:
        deck.prs.save(target)
    return deck.errors, f'{len(deck.prs.slides)}장'
