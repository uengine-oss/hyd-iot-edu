"""글로 읽는 문서(.hwpx · .docx)를 만든다. 글감은 blocks.json, 차례는 forms/의 틀이 정한다.
한 번 채운 내용으로 한글과 워드가 같은 차례 · 같은 모양으로 나온다."""
import io
import re

from common import HOME, INK, Design, check_cells, check_value, form_of, load, order_errors, shade, width, wrap

PAGE_W, PAGE_H = 210, 297                     # A4(mm)
ASK = '확인 필요'                             # 자료에 없어 사람이 채울 자리에 적는 말


# ───────────── 검사 ─────────────
def ending(sentence):
    """문장을 맺는 말의 갈래. '늘었습니다' → 합니다, '늘었다' → 한다, '증가' → 짧게"""
    word = re.sub(r'[^가-힣]+$', '', re.sub(r'\([^)]*\)', '', sentence).strip())
    return '합니다' if word.endswith(('니다', '세요')) else '한다' if word.endswith('다') and not word.endswith('마다') else '짧게'


def tone_errors(tone, parts):
    """한 문서 안에서 말투가 섞인 곳."""
    out, allowed = [], {'짧게': ('짧게',), '한다': ('한다', '짧게'), '합니다': ('합니다', '짧게')}.get(tone)
    if not allowed:
        return out
    for part in parts:
        if ending(str(part.get('제목'))) == '합니다':
            out.append(f'절 「{part.get("제목")}」 — 절 제목은 ~습니다로 맺지 않습니다.')
        for i, block in enumerate(part.get('내용') or [], 1):
            for kind, v in block.items() if isinstance(block, dict) else ():
                for text in v if kind in ('목록', '차례') and isinstance(v, list) else [v] if kind in ('문단', '강조') else []:
                    for s in re.split(r'(?<=[가-힣)])[.!?](?:\s+|$)', str(text)):
                        if s.strip() and ending(s) not in allowed:
                            out.append(f'절 「{part.get("제목")}」 {i}번째 {kind} — 말투는 「{tone}」인데 다르게 맺었습니다: 「…{s.strip()[-18:]}」')
    return out


def settled(content, form):
    """늘 같은 값(틀의 「기본값」)을 채운 내용. 내용에 적은 값이 있으면 그것이 앞선다."""
    usual = {k: r['기본값'] for k, r in form.get('맨 위 칸', {}).items() if r.get('기본값')}
    given = content.get('알림') or {}
    return {**content, '알림': usual | {k: v for k, v in given.items() if v not in ('', None)}} if usual and isinstance(given, dict) else content


def check(content):
    book, form = load(HOME / 'blocks.json'), form_of(content.get('틀'))
    content = settled(content, form)
    names = load(HOME / 'icons/names.json')
    icons = names | {v: v for v in names.values()}
    out, parts = [], content.get('절') or []
    for name in content:
        if name not in ('틀', '알림', '절') and name not in book['맨 위']:
            out.append(f'맨 위 「{name}」 — 이런 칸은 없습니다. 있는 칸: 틀 · {" · ".join(book["맨 위"])} · 알림 · 절')
    check_cells('맨 위', book['맨 위'], {k: v for k, v in content.items() if k in book['맨 위']}, {}, out)
    check_cells('알림', form.get('맨 위 칸', {}), content.get('알림') or {}, {}, out)
    names = [p.get('제목') for p in parts]
    out += order_errors('절', form['절'], names)
    low, high = form.get('절 수', [len(parts), len(parts)])
    if not low <= len(parts) <= high:
        out.append(f'절이 {len(parts)}개입니다. 이 틀은 {low}개에서 {high}개까지입니다.')
    out += tone_errors(content.get('말투'), parts)
    for part in parts:
        check_value('절', '제목', {'글자': 60}, part.get('제목'), {}, out)
        where, blocks = f'절 「{part.get("제목")}」', part.get('내용') or []
        if not blocks:
            out.append(f'{where} — 내용이 비어 있습니다.')
        for i, block in enumerate(blocks, 1):
            here = f'{where} {i}번째'
            if not isinstance(block, dict) or len(block) != 1 or next(iter(block)) not in book['내용']:
                out.append(f'{here} — 글감 하나에 이름 하나만 씁니다. 있는 글감: {" · ".join(book["내용"])}')
                continue
            kind, value = next(iter(block.items()))
            rule = book['내용'][kind]['칸']
            if {'글자', '목록', '개수'} & set(rule):
                check_value(here, kind, rule, value, {}, out)
            else:
                check_cells(f'{here} {kind}', rule, value, icons, out)
                for many in ('단계', '때'):
                    if isinstance(value, dict) and isinstance(value.get('강조'), int) and many in rule and value['강조'] > len(value.get(many) or []):
                        out.append(f'{here} {kind} 「강조」 — {len(value.get(many) or [])}번까지 있습니다.')
                if kind == '표' and isinstance(value, dict) and any(not isinstance(r, list) or len(r) != len(value.get('머리') or []) for r in value.get('줄') or []):
                    out.append(f'{here} 표 — 줄마다 칸 수가 머리와 같아야 합니다.')
                if kind == '그래프' and isinstance(value, dict):
                    n = len(value.get('이름들') or [])
                    if len(value.get('값들') or []) != n or value.get('비교 값들') and len(value['비교 값들']) != n:
                        out.append(f'{here} 그래프 — 이름과 값의 개수가 다릅니다.')
                    if isinstance(value.get('강조'), int) and not 1 <= value['강조'] <= n:
                        out.append(f'{here} 그래프 「강조」 — 1에서 {n}까지입니다. 지금: {value["강조"]}')
        need = form.get('절 규칙', {}).get(part.get('제목'), {})
        got = [b[need['꼭']] for b in blocks if isinstance(b, dict) and need.get('꼭') in b] if need else []
        if need and not got:
            out.append(f'{where} — 「{need["꼭"]}」가 꼭 하나 들어가야 합니다.')
        if need.get('머리') and got and got[0].get('머리') != need['머리']:
            out.append(f'{where} — 표의 머리는 {" · ".join(need["머리"])} 입니다.')
    return out


# ───────────── 그래프 그림 ─────────────
def face(px, bold=False):
    from PIL import ImageFont
    for f in (['C:/Windows/Fonts/malgunbd.ttf'] if bold else ['C:/Windows/Fonts/malgun.ttf']) + ['/System/Library/Fonts/AppleSDGothicNeo.ttc']:
        try:
            return ImageFont.truetype(f, px)
        except OSError:
            pass
    return ImageFont.load_default(px)


def chart(d, c):
    """막대 · 꺾은선을 그림으로. 한글과 워드에 같은 그림이 들어간다. 비교 값들이 있으면 나란히 그린다."""
    from PIL import Image, ImageDraw
    k, w, h = 3, 640, 236
    im = Image.new('RGB', (w * k, h * k), 'white')
    g = ImageDraw.Draw(im)
    vals, other, unit, pick = c['값들'], c.get('비교 값들'), c.get('단위') or '', c.get('강조')
    small, bold = face(13 * k), face(13 * k, True)
    soft = (196, 203, 212)                                      # 비교하는 쪽. 색은 봐야 할 쪽에만 쓴다
    left, right, top, base = 2 * k, (w - 2) * k, (46 if other else 24) * k, (h - 28) * k
    every = vals + (other or [])
    low, high, bar = min(every), max(every), c['종류'] == '막대'
    floor = min(0, low) if bar else low - ((high - low) or 1) * 0.45
    y = lambda v: base - (v - floor) / ((high - floor) or 1) * (base - top)
    zero = y(0) if floor < 0 or bar else base
    step = (right - left) / len(vals)
    x = [left + step * (i + 0.5) for i in range(len(vals))]
    if other:                                                   # 무엇이 무엇인지
        at = left
        for name, color in ((c.get('비교 이름') or '전', soft), (c.get('값 이름') or '이번', d.main)):
            g.rectangle([at, 5 * k, at + 10 * k, 15 * k], fill=color)
            g.text((at + 16 * k, 10 * k), name, font=small, fill=d.muted, anchor='lm')
            at += 16 * k + g.textlength(name, font=small) + 20 * k
    label = lambda px, v, color, under=False: g.text((px, y(v) + (9 if under else -8) * k), f'{v:,}{unit}', font=bold if color != d.muted else small, fill=color, stroke_width=3 * k, stroke_fill='white', anchor='mt' if under else 'ms')
    if bar:
        half = min(step * (0.17 if other else 0.24), 34 * k)
        def rod(cx, v, color):
            g.rectangle([cx - half, min(y(v), zero), cx + half, max(y(v), zero)], fill=color)
        for i, v in enumerate(vals):
            if other:
                rod(x[i] - half - k, other[i], soft)
                rod(x[i] + half + k, v, d.main)
                label(x[i] - half - 2 * k, other[i], d.muted)
                label(x[i] + half + 2 * k, v, d.dark)
            else:
                rod(x[i], v, d.main if not pick or pick == i + 1 else soft)
                label(x[i], v, d.dark)
    else:
        for series, color, thick in ((other, soft, 2), (vals, d.main, 2.5)):
            if series:
                g.line(list(zip(x, map(y, series))), fill=color, width=round(thick * k), joint='curve')
                for i, v in enumerate(series):
                    g.ellipse([x[i] - 4 * k, y(v) - 4 * k, x[i] + 4 * k, y(v) + 4 * k], fill='white', outline=color, width=2 * k)
        for i, v in enumerate(vals):
            label(x[i], v, d.dark, bool(other) and v < other[i])
            if other:
                label(x[i], other[i], d.muted, other[i] <= v)
    if c.get('평균선'):
        mean = sum(vals) / len(vals)
        for s in range(int(left), int(right), 8 * k):
            g.line([(s, y(mean)), (min(s + 4 * k, right), y(mean))], fill=d.muted, width=k)
        word = f'평균 {mean:,.0f}{unit}' if mean >= 100 else f'평균 {mean:,.1f}{unit}'
        wide = g.textlength(word, font=small)
        g.rectangle([right - wide - 6 * k, y(mean) - 9 * k, right, y(mean) + 9 * k], fill='white')
        g.text((right, y(mean)), word, font=small, fill=d.muted, anchor='rm')
    g.line([(left, zero), (right, zero)], fill=(120, 130, 145), width=k)
    for i, name in enumerate(c['이름들']):
        g.text((x[i], base + 9 * k), str(name), font=small, fill=d.muted, anchor='mt')
    raw = io.BytesIO()
    im.save(raw, 'PNG')
    return raw.getvalue(), w / h


NUMBER = re.compile(r'^[+\-−±]?\d[\d,.]*\s*[^\d\s]{0,4}(\s*\(.*\))?$|^[-–—]$')


def icon_file(name):
    return load(HOME / 'icons/names.json').get(name, name)


def diagram(d, c, kind):
    """「흐름 그림」(차례가 있는 일)과 「일정 그림」(언제 무슨 일)을 그림으로. 발표 자료의 순서 · 시간 흐름과 같은 모양이다."""
    from PIL import Image, ImageDraw
    items, pick, k, w = c['단계' if kind == '흐름 그림' else '때'], c.get('강조'), 3, 640
    n = len(items)
    step = w / n
    big, small, time = face(14 * k, True), face(12.5 * k), face(13 * k, True)
    pen = ImageDraw.Draw(Image.new('RGB', (1, 1)))

    def lines(text, font):
        out = ['']
        for word in str(text or '').split():
            now = f'{out[-1]} {word}'.strip()
            if out[-1] and pen.textlength(now, font=font) > (step - 18) * k:
                out.append(word)
            else:
                out[-1] = now
        return [x for x in out if x]
    names, notes = [lines(x['이름'], big) for x in items], [lines(x.get('설명'), small) for x in items]
    flow = kind == '흐름 그림'
    mid, below = (34, 80) if flow else (40, 62)
    h = below + max(map(len, names)) * 20 + max([len(x) for x in notes] + [0]) * 18 + 8
    im = Image.new('RGB', (w * k, h * k), 'white')
    g = ImageDraw.Draw(im)
    spot = [step * (i + 0.5) for i in range(n)]

    def arrow(x1, x2, y):
        a, b = shade(d.main, 0.86, 0.7), d.main
        for x in range(int(x1 * k), int((x2 - 6) * k)):
            t = min(1, (x - x1 * k) / max(1, (x2 - x1) * k) * 1.3)
            g.line([(x, (y - 1.25) * k), (x, (y + 1.25) * k)], fill=tuple(round(p + (q - p) * t) for p, q in zip(a, b)))
        g.polygon([((x2 - 9) * k, (y - 5) * k), (x2 * k, y * k), ((x2 - 9) * k, (y + 5) * k)], fill=b)

    def disc(x, y, r, fill, line=None, thick=0):
        g.ellipse([(x - r) * k, (y - r) * k, (x + r) * k, (y + r) * k], fill=fill, outline=line, width=round(thick * k))
    if flow:
        for a, b in zip(spot, spot[1:]):
            arrow(a + 38, b - 38, mid)
    else:
        arrow(6, w - 4, mid)
    for i, (x, it) in enumerate(zip(spot, items)):
        hot = pick == i + 1
        if flow:
            disc(x, mid, 32, 'white', d.light, 1)
            disc(x, mid, 27, d.main if hot else 'white', d.main, 2)
            mask = Image.open(HOME / 'icons' / f'{icon_file(it["아이콘"])}.png').convert('L').resize((30 * k, 30 * k), Image.LANCZOS)
            im.paste(Image.new('RGB', mask.size, d.on(d.main) if hot else d.text), (round((x - 15) * k), round((mid - 15) * k)), mask)
        else:
            g.text((x * k, 12 * k), str(it['때']), font=time, fill=d.text if hot else d.dark, anchor='mm')
            disc(x, mid, 8 if hot else 6, d.main if hot else 'white', d.main, 2.25)
        y = below
        for text, font, color, gap in [(t, big, d.text if hot else d.dark, 20) for t in names[i]] + [(t, small, INK, 18) for t in notes[i]]:
            g.text((x * k, (y + gap / 2) * k), text, font=font, fill=color, anchor='mm')
            y += gap
    raw = io.BytesIO()
    im.save(raw, 'PNG')
    return raw.getvalue(), w / h


def number_columns(rows):
    """숫자만 든 칸 — 오른쪽에 맞춰 자릿수가 눈에 보이게 한다."""
    return {i for i in range(1, len(rows[0])) if all(NUMBER.match(str(r[i]).strip()) for r in rows)}


def shares(head, rows):
    """글 길이에 맞춘 표의 칸 폭(합이 1)."""
    need = [min(max([width(head[i], 10.5, True)] + [width(str(r[i]), 10.5) for r in rows]), 3.4) + 0.3 for i in range(len(head))]
    need = [max(n, 0.75) for n in need]
    return [n / sum(need) for n in need]


# ───────────── 내용 → 종이. 한글과 워드가 같은 차례로 부른다 ─────────────
def write(content, form, paper):
    kind = content.get('갈래') or form['이름']
    given = content.get('알림') or {}
    info = [(k, given.get(k) or '') for k, r in form.get('맨 위 칸', {}).items() if given.get(k) or not r.get('없어도 됨')]
    paper.frame(content['제목'], next((v for k, v in info if k in ('소속', '과목') and '확인 필요' not in v), ''))
    if content.get('표지'):
        paper.cover(kind, content['제목'], content.get('덧붙임'), info)
    else:
        paper.title(kind, content['제목'], content.get('덧붙임'), info)
    if content.get('요약'):
        paper.lead(content['요약'])
    if content.get('핵심 숫자'):
        paper.figures(content['핵심 숫자'])
    tables = pictures = 0
    for i, part in enumerate(content['절'], 1):
        paper.heading(i, part['제목'])
        for block in part['내용']:
            kind, v = next(iter(block.items()))
            if kind in ('문단', '강조'):
                paper.para(v, kind == '강조')
            elif kind == '소제목':
                paper.sub(v)
            elif kind in ('목록', '차례'):
                paper.items(v, kind == '차례')
            elif kind == '결정 요청':
                extra = any(x.get('미결정 시 영향') for x in v)
                head = ['요청', '기한'] + (['미결정 시 영향'] if extra else [])
                paper.table('결정 요청', head, [[x['요청'], x['기한']] + ([x.get('미결정 시 영향') or ''] if extra else []) for x in v], False, None)
            elif kind == '표':
                tables += 1
                paper.table(f'표 {tables}. {v["이름"]}', v['머리'], v['줄'], v.get('합계 줄'), v.get('출처'))
            else:
                pictures += 1
                paper.picture(f'그림 {pictures}. {v["이름"]}', *(chart(paper.d, v) if kind == '그래프' else diagram(paper.d, v, kind)), v.get('출처'))
    if content.get('참고한 자료'):
        paper.sources(content['참고한 자료'])


def hexa(c):
    return '%02X%02X%02X' % tuple(c)


HAIR, SOLID, THICK = 0.4, 0.75, 1.25                        # 가는 선 · 보통 선 · 굵은 선(pt)
RULE = (205, 211, 219)                                       # 가는 선의 색


class Paper:
    """한글과 워드가 함께 쓰는 짜임. 글자 크기와 간격은 design.json의 「글로 읽는 문서」가 정한다.
    종이마다 다른 것은 아래에서 부르는 put · new · grid · cell · more · edge 뿐이다."""
    snug = False                                             # 조금 넘칠 때 줄과 간격을 살짝 좁힌다(build가 정한다)

    def __init__(self):
        self.d, look = Design(), load(HOME / 'design.json')['글로 읽는 문서']
        self.size, self.line, self.room, self.tight = look['글자 크기'], look['줄 간격(%)'], look['간격(pt)'], look['자간(%)']
        if self.snug:
            self.line = {k: v - 10 for k, v in self.line.items()}
            self.room = {k: v * 0.75 for k, v in self.room.items()}
        edge = look['여백(mm)']
        self.side, self.top, self.bottom = edge['왼쪽 · 오른쪽'], edge['위'], edge['아래']
        self.body = PAGE_W - 2 * self.side                   # 글이 들어갈 폭(mm)
        self.fresh = False                                   # 다음 절을 새 쪽에서 시작하나(표지 다음)

    def gap(self, points):
        """표 다음의 빈자리. 표는 스스로 아래 간격을 갖지 못한다."""
        self.put(self.new(), '', 1, after=max(points * (0.75 if self.snug else 1) - 1, 0), line=100)

    def headline(self, text, size):
        """제목의 줄과 크기. 조금 넘치면 글자를 줄여 한 줄로, 많이 넘치면 길이가 비슷한 두 줄로 나눈다. 끝 낱말만 다음 줄로 떨어지지 않게."""
        room = self.body / 25.4 * 0.98
        for s in (size, size - 1, size - 2):
            if width(text, s, True) <= room:
                return text, s
        words = text.split(' ')
        cuts = [(' '.join(words[:i]), ' '.join(words[i:])) for i in range(1, len(words))]
        fit = [c for c in cuts if max(width(x, size, True) for x in c) <= room]
        if not fit:
            return text, size
        return '\n'.join(min(fit, key=lambda c: abs(width(c[0], size, True) - width(c[1], size, True)) - (0.8 if c[0][-1] in ',:' else 0))), size

    def title(self, kind, text, sub, info):
        d, s = self.d, self.size
        text, big = self.headline(text, s['제목'])
        self.put(self.new(), kind, s['본문'], d.text, True, after=3, line=130)
        self.put(self.new(), text, big, d.dark, True, after=4 if sub else 8, line=self.line['제목'], tight=2)
        if sub:
            self.put(self.new(), sub, s['본문'] + 0.5, d.muted, after=9, line=140)
        self.facts(info)

    def facts(self, info):
        """작성자 · 날짜처럼 문서를 알아보는 정보. 짧으면 한 줄로, 길면 줄마다."""
        if not info:                                         # 적을 정보가 없으면 줄 하나만 긋는다
            t = self.grid(1, 1, [1], (0, 0, 0, 0))
            self.cell(t, 0, 0, '', size=1, line=100)
            self.edge(t, 0, 0, top=(self.d.dark, THICK))
            return self.gap(12)
        s, short = self.size['작은 글자'] + 0.5, sum(len(k) + len(v) for k, v in info) <= 46
        t = self.grid(1 if short else len(info), 1 if short else 2, [1] if short else [0.15, 0.85], (5, 0, 5, 4) if short else (4, 0, 4, 4))
        last = 0 if short else len(info) - 1
        for i, (k, v) in enumerate(info):
            if short:
                p = self.cell(t, 0, 0, k + '  ', size=s, color=self.d.muted) if not i else self.put(p, k + '  ', s, self.d.muted, after=0, line=130)
                self.put(p, v + ('          ' if i < len(info) - 1 else ''), s, self.d.dark, after=0, line=130)
            else:
                self.cell(t, i, 0, k, size=s, color=self.d.muted)
                self.cell(t, i, 1, v, size=s, color=self.d.dark)
        for c in range(1 if short else 2):
            self.edge(t, 0, c, top=(self.d.dark, THICK))
            self.edge(t, last, c, bottom=(RULE, HAIR))
        self.gap(16)

    def cover(self, kind, text, sub, info):
        d = self.d
        text, big = self.headline(text, 30)
        self.put(self.new(), kind, 13, d.text, True, before=170, after=8, line=130)
        self.put(self.new(), text, big, d.dark, True, after=10, line=135, tight=2)
        self.put(self.new(), sub or '', 13, d.muted, after=210, line=140)
        self.facts(info)
        self.fresh = True

    def start(self, p):
        """표지 다음에 처음 놓는 글을 새 쪽에서 시작하게 한다."""
        if self.fresh:
            self.fresh = False
            self.break_before(p)
        return p

    def lead(self, text):
        self.start(self.put(self.new(), text, self.size['요약'], self.d.dark, after=10 if self.snug else 14, line=self.line['요약']))

    def figures(self, cards):
        """핵심 숫자 — 바탕색 없이 가는 선과 글자 크기로만 나눈다."""
        n, s = len(cards), self.size
        t = self.grid(1, n, [1 / n] * n, (6, 9, 6, 4) if self.snug else (8, 9, 8, 4))
        for i, c in enumerate(cards):
            self.cell(t, 0, i, c['이름'], size=s['작은 글자'], color=self.d.muted, after=2)
            self.more(t, 0, i, c['값'], 20, self.d.dark, True, after=2, line=120, tight=2)
            self.more(t, 0, i, c.get('비교') or '', s['작은 글자'], self.d.muted, after=0, line=130)
            self.edge(t, 0, i, top=(RULE, HAIR), bottom=(RULE, HAIR), **({'left': (RULE, HAIR)} if i else {}))
        self.gap(8)

    def sub(self, text):
        self.put(self.new(), text, self.size['소제목'], self.d.dark, True, before=10, after=3, line=140, together=True)

    def para(self, text, strong=False):
        self.start(self.put(self.new(), text, bold=strong, color=self.d.dark if strong else INK, after=self.room['문단 아래']))

    def table(self, name, head, rows, total, source):
        """바탕색 없이 가로줄만. 숫자는 오른쪽에 맞춰 자릿수가 보이게 한다."""
        d, s, right = self.d, self.size['표'], number_columns(rows)
        self.put(self.new(), name, s, d.dark, True, before=self.room['표와 그림 위'], after=4, line=140, together=True)
        t = self.grid(len(rows) + 1, len(head), shares(head, rows), (3, 5, 3, 5) if self.snug else (4, 5, 4, 5))
        for r, row in enumerate([head] + rows):
            last, strong = r == len(rows), not r or total and r == len(rows)
            for i, x in enumerate(row):
                self.cell(t, r, i, str(x), size=s, color=d.muted if not r else d.dark if strong or not i else INK, bold=bool(strong),
                          align='right' if i in right else None, line=self.line['표'], together=len(rows) <= 10 and (not last or bool(source)))
                self.edge(t, r, i, **({'top': (d.dark, THICK)} if not r else {'top': (d.dark, SOLID)} if total and last else {}),
                          bottom=(d.dark, SOLID) if not r or last else (RULE, HAIR))
        self.finish_table(t, len(rows), source)
        self.note(source)

    def note(self, source):
        if source:
            self.put(self.new(), f'자료: {source}', self.size['작은 글자'], self.d.muted, before=4, after=self.room['표와 그림 아래'], line=130)
        else:
            self.gap(self.room['표와 그림 아래'])

    def picture(self, name, png, ratio, source):
        self.put(self.new(), name, self.size['표'], self.d.dark, True, before=self.room['표와 그림 위'], after=5, line=140, together=True)
        self.image(png, ratio)
        self.note(source)

    def sources(self, items):
        self.put(self.new(), '참고 자료', self.size['표'], self.d.dark, True, before=self.room['절 제목 위'], after=4, line=140, together=True)
        for x in items:
            self.put(self.new(), x, self.size['작은 글자'], self.d.muted, after=2, line=140)


class Ruler(Paper):
    """그리지 않고 높이만 잰다. 한글과 워드가 쓰는 짜임을 그대로 지나가며 쪽 수를 어림한다."""
    def __init__(self):
        super().__init__()
        self.page = (PAGE_H - self.top - self.bottom) / 25.4 * 72
        self.y, self.below, self.table_now = 0, 0, None

    def settle(self):
        """앞에 놓은 표의 높이를 더한다."""
        if self.table_now:
            cells, pad = self.table_now
            self.y += sum(max(c['높이'] for c in row) + pad[0] + pad[2] for row in cells)
            self.table_now, self.below = None, 0

    def put(self, p, text, size=None, color=None, bold=False, before=0, after=0, line=None, **_):
        size = size or self.size['본문']
        lines = sum(len(wrap(x, size, p['폭'], bold)) for x in (text or ' ').split('\n'))
        high = lines * size * (line or self.line['본문']) / 100
        if '높이' in p:
            p['높이'] += (high if not p.get('이음') else 0) + before + after
            p['이음'] = True
        else:
            self.settle()
            high += max(0, before - self.below) + after
            self.y, self.below, self.high = self.y + high, after, high
        return p

    def new(self, style=None):
        return {'폭': self.body / 25.4}

    def grid(self, rows, cols, widths, pad):
        self.settle()
        cells = [[{'높이': 0, '폭': self.body / 25.4 * w - (pad[1] + pad[3]) / 72} for w in widths] for _ in range(rows)]
        self.table_now = cells, pad
        return cells

    def cell(self, t, r, c, text, **how):
        return self.put(t[r][c], text, **({'line': 130} | how))

    def more(self, t, r, c, text, *a, **how):
        t[r][c]['이음'] = False
        return self.put(t[r][c], text, *a, **how)

    def break_before(self, p):
        self.y += -(self.y - self.high) % self.page

    def heading(self, i, text):
        self.start(self.put(self.new(), f'{i}. {text}', self.size['절 제목'], bold=True, before=self.room['절 제목 위'], after=self.room['절 제목 아래'], line=135))

    def items(self, items, numbered):
        for i, x in enumerate(items, 1):
            self.put({'폭': (self.body - 5.5) / 25.4}, x, after=self.room['문단 아래'] if i == len(items) else self.room['목록 사이'])

    def image(self, png, ratio):
        self.settle()
        self.y, self.below = self.y + self.body / ratio / 25.4 * 72, 0

    def edge(self, *a, **_):
        pass

    frame = finish_table = edge

    def pages(self):
        self.settle()
        return self.y / self.page


class Word(Paper):
    """워드(.docx)"""
    def __init__(self):
        super().__init__()
        from docx import Document
        from docx.oxml.ns import qn
        from docx.shared import Mm, Pt
        self.doc = Document()
        s = self.doc.sections[0]
        s.page_width, s.page_height, s.left_margin, s.right_margin = Mm(PAGE_W), Mm(PAGE_H), Mm(self.side), Mm(self.side)
        s.top_margin, s.bottom_margin, s.header_distance, s.footer_distance = Mm(self.top), Mm(self.bottom), Mm(12), Mm(11)
        base = self.doc.styles['Normal']
        base.font.name, base.font.size = self.d.font, Pt(self.size['본문'])
        self.east(base.element.get_or_add_rPr())
        props = base.element.get_or_add_pPr()                # 한글과 숫자 사이를 저절로 벌리지 않는다
        for i, name in enumerate(('w:autoSpaceDE', 'w:autoSpaceDN')):
            props.insert(i, props.makeelement(qn(name), {qn('w:val'): '0'}))
        h = self.doc.styles['Heading 1']
        h.font.name = self.d.font
        self.east(h.element.get_or_add_rPr())

    def east(self, props):
        from docx.oxml.ns import qn
        fonts = props.find(qn('w:rFonts'))
        if fonts is None:
            fonts = props.makeelement(qn('w:rFonts'), {})
            props.insert(0, fonts)
        for k in list(fonts.attrib):
            if 'Theme' in k:
                del fonts.attrib[k]
        for k in ('w:ascii', 'w:hAnsi', 'w:eastAsia'):
            fonts.set(qn(k), self.d.font)

    def put(self, p, text, size=None, color=INK, bold=False, before=0, after=0, line=None, align=None, together=False, tight=0):
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.oxml.ns import qn
        from docx.shared import Pt, RGBColor
        size = size or self.size['본문']
        r = p.add_run(text)
        r.font.size, r.font.bold, r.font.name = Pt(size), bold, self.d.font
        r.font.color.rgb = RGBColor(*color)
        props = r._r.get_or_add_rPr()
        self.east(props)
        narrow = props.makeelement(qn('w:spacing'), {qn('w:val'): str(round(size * (self.tight - tight) / 100 * 20))})
        spot = next((i for i, e in enumerate(props) if e.tag in (qn('w:sz'), qn('w:szCs'))), len(props))
        props.insert(spot, narrow)
        f = p.paragraph_format
        f.space_before, f.space_after, f.line_spacing, f.keep_with_next = Pt(before), Pt(after), Pt(size * (line or self.line['본문']) / 100), together
        f.widow_control = True
        if align:
            p.alignment = {'center': WD_ALIGN_PARAGRAPH.CENTER, 'right': WD_ALIGN_PARAGRAPH.RIGHT}[align]
        return p

    def new(self, style=None):
        return self.doc.add_paragraph(style=style)

    def break_before(self, p):
        p.paragraph_format.page_break_before = True

    def edge(self, t, r, c, **sides):
        """칸의 테두리 — edge(표, 줄, 칸, top=(색, 굵기))"""
        from docx.oxml.ns import qn
        props = t.cell(r, c)._tc.get_or_add_tcPr()
        box = props.find(qn('w:tcBorders'))
        if box is None:
            box = props.makeelement(qn('w:tcBorders'), {})
            spot = next((i for i, e in enumerate(props) if e.tag in (qn('w:shd'), qn('w:noWrap'), qn('w:tcMar'), qn('w:vAlign'))), len(props))
            props.insert(spot, box)
        had = {e.tag.split('}')[1]: e for e in box}
        for side, (color, thick) in sides.items():
            had[side] = box.makeelement(qn(f'w:{side}'), {qn('w:val'): 'single', qn('w:sz'): str(max(2, round(thick * 8))), qn('w:space'): '0', qn('w:color'): hexa(color)})
        for e in list(box):
            box.remove(e)
        for side in ('top', 'left', 'bottom', 'right'):
            if side in had:
                box.append(had[side])

    def grid(self, rows, cols, widths, pad):
        """줄 없는 표. pad는 칸 안 여백(위 · 왼쪽 · 아래 · 오른쪽, pt)"""
        from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
        from docx.oxml.ns import qn
        from docx.shared import Mm
        t = self.doc.add_table(rows, cols)
        t.autofit = False
        props = t._tbl.tblPr
        props.append(props.makeelement(qn('w:tblInd'), {qn('w:w'): str(round(pad[1] * 20)), qn('w:type'): 'dxa'}))    # 워드는 칸 안 여백만큼 표를 왼쪽으로 내민다
        props.append(props.makeelement(qn('w:tblLayout'), {qn('w:type'): 'fixed'}))
        margins = props.makeelement(qn('w:tblCellMar'), {})
        for side, w in zip(('top', 'left', 'bottom', 'right'), pad):
            margins.append(margins.makeelement(qn(f'w:{side}'), {qn('w:w'): str(round(w * 20)), qn('w:type'): 'dxa'}))
        props.append(margins)
        order = ['tblStyle', 'tblW', 'jc', 'tblInd', 'tblBorders', 'tblLayout', 'tblCellMar', 'tblLook']
        seen = {}
        for e in list(props):                                  # 워드가 정한 차례대로 다시 놓는다. 겹친 것은 나중 것만
            seen[e.tag.split('}')[1]] = e
            props.remove(e)
        for name in order + [k for k in seen if k not in order]:
            if name in seen:
                props.append(seen[name])
        for i, w in enumerate(widths):
            t.columns[i].width = Mm(self.body * w)
            for r in range(rows):
                t.cell(r, i).width = Mm(self.body * w)
                t.cell(r, i).vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        return t

    def cell(self, t, r, c, text, **how):
        return self.put(t.cell(r, c).paragraphs[0], text, **({'line': 130} | how))

    def more(self, t, r, c, text, *a, **how):
        return self.put(t.cell(r, c).add_paragraph(), text, *a, **how)

    def finish_table(self, t, n, source):
        from docx.oxml.ns import qn
        for r, row in enumerate(t.rows):
            props = row._tr.get_or_add_trPr()
            props.append(props.makeelement(qn('w:cantSplit'), {}))
            if not r:
                props.append(props.makeelement(qn('w:tblHeader'), {}))       # 쪽이 넘어가면 머리를 다시 보인다

    def field(self, p, code):
        """쪽 번호처럼 워드가 채우는 자리."""
        from docx.oxml.ns import qn
        for kind in ('begin', None, 'end'):
            r = self.put(p, '', self.size['작은 글자'], self.d.muted, line=130, align='center').runs[-1]._r
            if kind:
                r.append(r.makeelement(qn('w:fldChar'), {qn('w:fldCharType'): kind}))
            else:
                e = r.makeelement(qn('w:instrText'), {})
                e.text = code
                r.append(e)

    def frame(self, title, owner):
        s, small = self.doc.sections[0], self.size['작은 글자']
        s.different_first_page_header_footer = True              # 첫 쪽에는 제목이 있으니 머리말을 비운다
        self.put(s.header.paragraphs[0], title + (f'   |   {owner}' if owner else ''), small, self.d.muted, line=130, align='right')
        for p in (s.footer.paragraphs[0], s.first_page_footer.paragraphs[0]):
            self.field(p, 'PAGE')
            self.put(p, ' / ', small, self.d.muted, line=130, align='center')
            self.field(p, 'NUMPAGES')

    def cover(self, *a):
        super().cover(*a)
        self.doc.sections[0].first_page_footer.paragraphs[0].clear()

    def heading(self, i, text):
        self.start(self.put(self.new('Heading 1'), f'{i}. {text}', self.size['절 제목'], self.d.dark, True,
                            before=self.room['절 제목 위'], after=self.room['절 제목 아래'], line=135, together=True))

    def items(self, items, numbered):
        from docx.shared import Mm
        for i, x in enumerate(items, 1):
            p = self.put(self.new(), (f'{i}.' if numbered else '•') + '\t' + x, after=self.room['문단 아래'] if i == len(items) else self.room['목록 사이'])
            p.paragraph_format.left_indent, p.paragraph_format.first_line_indent = Mm(5.5), Mm(-5.5)
            p.paragraph_format.tab_stops.add_tab_stop(Mm(5.5))

    def image(self, png, ratio):
        from docx.shared import Mm, Pt
        p = self.new()
        p.paragraph_format.space_after, p.paragraph_format.keep_with_next = Pt(0), True
        p.add_run().add_picture(io.BytesIO(png), width=Mm(self.body))

    def save(self, target, title):
        self.doc.core_properties.title, self.doc.core_properties.author = title, ''
        self.doc.save(target)


class Hangul(Paper):
    """한글(.hwpx)"""
    MM, PT = 283.465, 100                                                         # 한글이 쓰는 길이 단위
    LINES = (0.1, 0.12, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.6, 0.7, 1, 1.5, 2, 3)      # 한글이 받는 선 굵기(mm)

    def __init__(self):
        super().__init__()
        from hwpx import HwpxDocument
        self.doc = HwpxDocument.new()
        self.last, self.below = None, 0                      # 방금 만든 문단과, 그 앞 문단이 아래에 둔 간격
        mm = lambda v: round(v * self.MM)
        self.doc.page.set_margins(left=mm(self.side), right=mm(self.side), top=mm(12), bottom=mm(11), header=mm(self.top - 12), footer=mm(self.bottom - 11))

    def put(self, p, text, size=None, color=INK, bold=False, before=0, after=0, line=None, align=None, together=False, tight=0, hang=0):
        if p is self.last:                                   # 워드는 위아래 간격 가운데 큰 쪽만 쓰고 한글은 둘을 더한다. 워드에 맞춘다
            before, self.below, self.last = max(0, before - self.below), after, None
        r = p.add_run(text or ' ', bold=bold, color='#' + hexa(color), font=self.d.font, size=size or self.size['본문'])
        r.letter_spacing = self.tight - tight
        p.spacing_before_pt, p.spacing_after_pt, p.line_spacing = before, after, line or self.line['본문']
        p.alignment = (align or 'left').upper()
        if together:
            p.keep_with_next = True
        if hang:                                             # 한글의 내어쓰기는 첫 줄을 그대로 두고 다음 줄을 민다
            p.indent_left_mm, p.first_line_indent_mm = 0, -hang
        return p

    def new(self):
        self.last = self.doc.add_paragraph('', include_run=False)
        return self.last

    def break_before(self, p):
        p.page_break_before = True

    def edge(self, t, r, c, **sides):
        for side, (color, thick) in sides.items():
            t.set_borders(f'{chr(65 + c)}{r + 1}', sides=(side,), color='#' + hexa(color), border_width_mm=min(self.LINES, key=lambda v: abs(v - thick * 0.3528)))

    def grid(self, rows, cols, widths, pad):
        t = self.doc.add_table(rows, cols, width=round(self.body * self.MM))
        self.below = 0
        t.set_column_widths(widths)
        top, left, bottom, right = (round(v * self.PT) for v in pad)
        t.set_in_margins(left=left, right=right, top=top, bottom=bottom)
        t.set_borders(line_type='NONE')
        return t

    def cell(self, t, r, c, text, **how):
        cell = t.cell(r, c)
        cell.vertical_alignment = 'CENTER'
        p = cell.paragraphs[0]
        p.clear_content()
        return self.put(p, text, **({'line': 130} | how))

    def more(self, t, r, c, text, *a, **how):
        return self.put(t.cell(r, c).add_paragraph(''), text, *a, **how)

    def finish_table(self, t, n, source):
        t.set_header_rows(1)
        if source:
            self.doc.paragraphs[-1].keep_with_next = True
        if n > 10:
            t.treat_as_char, t.page_split = False, 'CELL'       # 긴 표는 쪽을 넘어가며 이어진다

    def frame(self, title, owner):
        look = {'color': '#' + hexa(self.d.muted), 'size': self.size['작은 글자'], 'font': self.d.font}
        self.doc.page.set_header(content=[{'align': 'RIGHT', 'children': [{'type': 'run', 'text': title + (f'   |   {owner}' if owner else '')} | look]}])
        self.doc.page.set_visibility(hide_first_header=True)
        foot = self.doc.page.set_footer(content=[{'align': 'CENTER', 'children': [{'type': 'page_number', 'page_number': 'page/total'}]}])
        shape = str(self.doc.styles.ensure_run(**look))
        for e in foot.element.iter():
            if str(e.tag).endswith('}run'):
                e.set('charPrIDRef', shape)

    def cover(self, *a):
        super().cover(*a)
        self.doc.page.set_visibility(hide_first_footer=True)

    def heading(self, i, text):
        p = self.last = self.doc.add_heading('', level=1)    # 번호는 한글의 개요 번호가 붙인다
        p.clear_content()
        self.start(self.put(p, text, self.size['절 제목'], self.d.dark, True, before=self.room['절 제목 위'], after=self.room['절 제목 아래'], line=135, together=True))
        p.indent_left_mm = p.first_line_indent_mm = 0

    def items(self, items, numbered):
        for i, x in enumerate(items, 1):
            mark = f'{i}. ' if numbered else '•  '
            self.put(self.new(), mark + x, after=self.room['문단 아래'] if i == len(items) else self.room['목록 사이'], hang=round(width(mark, self.size['본문']) * 25.4, 1))

    def image(self, png, ratio):
        self.doc.add_picture(png, 'png', width_mm=self.body, height_mm=self.body / ratio)
        self.doc.paragraphs[-1].keep_with_next, self.below = True, 0

    def save(self, target, title):
        for head in self.doc.oxml.headers:
            for e in head.element.iter():
                tag = str(e.tag).rsplit('}', 1)[-1]
                if tag == 'charPr':
                    e.set('useFontSpace', '1')              # 띄어쓰기 폭을 글꼴에 맞춘다. 안 하면 한글이 넓게 벌린다
                elif tag == 'breakSetting':
                    e.set('breakNonLatinWord', 'BREAK_WORD') # 낱말 가운데서 줄을 바꾸지 않는다. 이름과 거꾸로다 — 한글 2022에서 KEEP_WORD로 두면 글자마다 줄이 바뀐다
                    e.set('widowOrphan', '1')                # 문단의 한 줄만 쪽 끝에 남기지 않는다
            head.mark_dirty()
        self.doc.reset_caret()                               # 열면 첫 쪽부터 보이게
        self.doc.save(target)


def asks(content):
    """사람이 채울 자리 — 「확인 필요」라고 적은 곳을 모은다."""
    found = []

    def walk(x, where):
        if isinstance(x, dict):
            for k, v in x.items():
                walk(v, f'{where} {x["제목"]}' if k == '내용' and '제목' in x else where if k in ('내용', '절', '줄') else f'{where} {k}')
        elif isinstance(x, list):
            for v in x:
                if isinstance(v, list) and any(ASK in str(s) for s in v):
                    found.append(f'{where.strip()} — {" / ".join(map(str, v))}')
                else:
                    walk(v, where)
        elif ASK in str(x):
            found.append(f'{where.strip()} — {str(x)[:60]}')
    walk(content, '')
    return found


def measure(content, form):
    ruler = Ruler()
    write(content, form, ruler)
    return ruler.pages()


def build(content, target):
    errors = check(content)
    if errors or not target:
        return errors, ''
    form = form_of(content['틀'])
    content = settled(content, form)
    Paper.snug = False
    loose = measure(content, form)
    if loose > 1 and loose % 1 < 0.2:                       # 마지막 쪽에 조금만 남으면, 살짝 좁혀 한 쪽이 줄 때만 좁힌다
        Paper.snug = True
        Paper.snug = measure(content, form) < int(loose) - 0.01
    paper = Hangul() if str(target).lower().endswith('.hwpx') else Word()
    write(content, form, paper)
    paper.save(target, content['제목'])
    left = asks(content)
    return [], f'절 {len(content["절"])}개' + (f'\n사람이 채울 곳 {len(left)}개\n- ' + '\n- '.join(left) if left else '')
