"""결과 화면(output/result.html)과 터미널 글 — 명령이 돌려준 것을 그대로 그린다. 미리 만들어 둔 코드 — 고치지 않는다.
모양(글꼴 · 색 · 표 · 꼬리표 · 스키마 그림의 색)은 app/ui/theme.py(모든 랩이 함께 쓰는 한 벌)이고, 이 파일은 무엇을 어디에 놓을지만 정한다.

블록 종류: lead(맨 위 한 줄 — detail은 그 아래 글, facts는 [(이름, 값)]) · facts(이번 실행의 곁 사실 [(이름, 값)] — 작게 한 줄로) · problems · notes(Problem 목록)
  · table(표) · text(글 한 줄) · schema(스키마 그림) · path(질문 하나의 답할 길) · fold(접어 둔 표들).
"""
import html
import math
import re

from app.ui.theme import CSS, HEAD, TONE      # 모든 랩이 함께 쓰는 화면 모양(글꼴 · 색 · 표 · 꼬리표)
from app.utils.schema import card_text      # 카디널리티 화면 글(양쪽이 여럿이면 N:M)


def esc(text):
    return html.escape(str(text))


# 줄 끝에서 갈리면 읽기 어려운 토막 — 클래스.속성(Equipment.equipmentCode) · 파일 경로(output/schema/) · 설비 코드(HYD-01)
KEEP = re.compile(r'[A-Za-z_][\w]*(?:\.[A-Za-z_][\w]*)+|[\w.-]+(?:/[\w.-]*)+|[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+')


def show(text):
    """글 → HTML. `…`로 묶은 값(알림이 짚는 칸 값 · 이름)은 코드 모양으로, 줄에서 갈리면 읽기 어려운 토막(KEEP)은 한 줄로 묶는다 —
    다만 40자가 넘는 토막은 칸보다 길 수 있어 묶지 않는다(묶으면 칸 밖으로 넘친다)."""
    parts = re.split(r'`([^`]+)`', str(text))
    return ''.join(f'<code>{esc(x)}</code>' if i % 2 else keep(x) for i, x in enumerate(parts))


def keep(s):
    out, at = [], 0
    for m in KEEP.finditer(s):
        if len(m[0]) <= 40:
            out += [esc(s[at:m.start()]), f'<span class="nb">{esc(m[0])}</span>']
            at = m.end()
    return ''.join(out) + esc(s[at:])


def command(sub):
    """「방금 실행한 명령: python run.py draft」의 명령을 코드 모양으로."""
    return re.sub(r'python run\.py(?: [a-z]+)?', lambda m: f'<code>{m[0]}</code>', esc(sub))


def page(title, sub, blocks):
    """title은 「실습 이름 — 이 화면」 꼴 — 실습 이름은 작은 머리글로, 이 화면의 이름을 제목으로 둔다."""
    lab, _, screen = str(title).partition(' — ')
    head = (f'<p class="eyebrow">{esc(lab)}</p><h1>{esc(screen)}</h1>' if screen else f'<h1>{esc(title)}</h1>')
    body, before = [], None
    for b in blocks:
        if b['kind'] == 'path' and before != 'path':      # 질문 카드들은 한 묶음 — 그 앞에 묶음 제목
            body.append('<h2>질문마다 스키마에서 답할 길</h2>')
        body.append(draw(b))
        before = b['kind']
    body = ''.join(body)
    return (f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>{esc(title)}</title>{HEAD}<style>{CSS}</style></head>'
            f'<body><main>{head}<p class="sub">{command(sub)}</p>{body}</main></body></html>\n')


def place_html(place):
    """예로 보일 자리 하나 — 「파일:줄 — 설명」이면 자리와 설명을 줄을 나눠."""
    where, dash, what = str(place).partition(' — ')
    if re.match(r'^[\w./-]+(:\d+(~\d+)?)?$', where.strip()):
        return f'<li><span class="where">{esc(where)}</span>{show(what)}</li>' if dash else f'<li><span class="where">{esc(place)}</span></li>'
    return f'<li>{show(place)}</li>'


def items(problem):
    out = [place_html(p) for p in problem.places[:3]]
    if problem.total > 3:
        out.append(f'<li class="more">… 모두 {problem.total}곳(터미널에도 같은 목록이 있어요)</li>')
    return '<ul>' + ''.join(out) + '</ul>' if out else ''


def table(title, header, rows, note='', level='h3'):
    head = ''.join(f'<th>{esc(h)}</th>' for h in header)
    body = ''.join('<tr>' + ''.join(f'<td>{show(c)}</td>' for c in row) + '</tr>' for row in rows)
    return ((f'<{level}>{show(title)}</{level}>' if title else '') + f'<table class="fit"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'
            + (f'<p class="note">{show(note)}</p>' if note else ''))


def facts_html(facts, cls='kv'):
    return ''.join(f'<span class="{cls}"><span class="k">{esc(k)}</span> {show(v)}</span>' for k, v in facts)


def draw(b):
    kind = b['kind']
    if kind == 'lead':
        fg, bg = TONE[b['tone']]
        facts = f'<p class="facts">{facts_html(b["facts"], "fact")}</p>' if b.get('facts') else ''
        return (f'<div class="lead" style="color:{fg};background:{bg}">{show(b["text"])}{facts}'
                + ''.join(f'<p>{show(x)}</p>' for x in str(b.get('detail') or '').splitlines() if x.strip()) + '</div>')
    if kind == 'facts':
        return f'<p class="kvs">{facts_html(b["items"])}</p>'
    if kind in ('problems', 'notes'):
        cls = 'stop' if kind == 'problems' else 'note'
        title = f'<h2>{esc(b["title"])}</h2>' if b.get('title') else ''
        return title + ''.join(f'<div class="card {cls}"><h3>{show(p.kind)}</h3><p class="meta">{show(p.text)}</p>{items(p)}</div>' for p in b['items'])
    if kind == 'table':
        return '<div class="card">' + table(b['title'], b['header'], b['rows'], b.get('note', '')) + '</div>'
    if kind == 'text':
        return f'<p class="note">{show(b["text"])}</p>'
    if kind == 'schema':      # 클래스가 하나도 없으면 그리지 않는다 — 그 까닭은 위 알림(「클래스가 없어요」)이 이미 말한다
        return f'<h2>{esc(b["title"])}</h2><figure class="figure">{schema_svg(b["schema"])}</figure>' if b['schema'].classes else ''
    if kind == 'path':
        return path_html(b)
    if kind == 'fold':
        return (f'<details class="card"><summary>{esc(b["title"])}</summary>'
                + ''.join(table(t, h, r) for t, h, r in b['tables']) + '</details>')
    raise ValueError(f'모르는 블록 종류: {kind}')


def path_html(b):
    """질문 하나 — 질문 글, 스키마에서 따라간 길(클래스와 관계), 그 길에서 볼 것과 답안지 첫 줄."""
    out = f'<section class="card q"><h3><span class="no">질문 {esc(b["number"])}</span><span>{show(b["text"])}</span></h3>'
    if b['chain']:
        parts = []
        for step, cls, marks in b['chain']:
            if step:
                name, forward = step
                parts.append(f'<span class="rel">{"" if forward else "← "}{esc(name)}{" →" if forward else ""}</span>')
            parts.append(f'<span class="cls">{esc(cls)}' + ''.join(f'<small>{show(m)}</small>' for m in marks) + '</span>')
        out += '<div class="chain">' + ''.join(parts) + '</div>'
    if b['problems']:
        out += ('<div class="card stop"><h3>이 질문은 스키마에서 따라갈 수 없어요</h3><ul>'
                + ''.join(f'<li>{show(p)}</li>' for p in b['problems']) + '</ul></div>')
    if b['show']:
        # 「볼 것」(스키마의 속성)과 답안지 첫 줄(학생이 원자료에서 적은 값)은 차례가 서로 정해져 있지 않아 줄끼리 짝짓지 않고 따로 늘어놓는다 —
        # 자리 차례로 짝지어 그리던 판은 「TS1 — Sensor.sensorName」처럼 틀린 짝을 보였다(2회차 v116 시험). 짝은 학생이 둘을 견줘 찾는다.
        rows = [('이 길에서 볼 것', '', ' · '.join(b['show']), '')]
        rows += [(f'답안지 · {value}', f'모두 {total}줄 가운데 첫 줄', ' · '.join(first), '') for value, first, total in b['expected']]
        if not b['expected']:
            rows.append(('답안지', '', '아직 적지 않았어요', ' class="none"'))
        out += ('<table class="pairs">' + ''.join(
            f'<tr><th>{show(k)}' + (f'<span class="sub-line">{esc(s)}</span>' if s else '') + f'</th><td{cls}>{show(v)}</td></tr>'
            for k, s, v, cls in rows) + '</table>')
    return out + '</section>'


# ───────────── 스키마 그림 ─────────────
# 클래스는 상자(머리에 이름 · 식별자, 몸에 속성마다 한 줄), 관계는 화살표(시작 → 종료)와 그 위의 이름표(관계 이름 · 카디널리티).
# 놓는 법: 첫 클래스에서 관계를 따라 몇 걸음인지로 위에서 아래로 줄을 나눈다(관계는 같은 줄이나 바로 아래 · 위 줄을 잇는다). 한 줄이 너비 상한(WIDE)을 넘으면
# 넘는 상자를 아래 새 줄로 내리고, 그 관계는 사이 줄의 통로로 지난다. 줄 안 차례는 이웃한 줄의 이어진 상자 쪽으로 모아 선이 덜 엇갈리게 하고, 관계 이름표는
# 두 줄 사이 틈의 선 위에 두되 서로나 다른 선과 겹치면 틈 안의 다른 칸으로 옮기고, 칸이 모자라면 틈을 넓힌다.
# 글은 자르지 않고 상자 너비 안에서 접는다. 그림은 9할까지만 줄고, 그보다 넓으면 그림 칸 안에서 옆으로 밀어 본다(글자가 작아져 읽지 못하는 것보다 낫다).
# 왼쪽에서 오른쪽으로 놓고 이름표를 두 상자 사이 좁은 틈에 끼우던 판은 관계 이름이 화살표 · 상자 · 다른 이름표와 겹치고, 클래스가 넷을 넘으면 그림이
# 화면에 맞춰 줄어 글자가 11px까지 작아졌다(2회차 실전반 초안, 2026-12-09 시험 기록으로 다시 그려 봄).
SIZE = {'name': 17, 'id': 14.5, 'attr': 14.5, 'kind': 14, 'rel': 13.5, 'card': 14}      # 식별자 · 카디널리티는 이 그림에서 볼 것이라 작게 두지 않는다(녹화 크기에서 13px는 흐렸다)
PAD, MIN_W, MAX_W = 16, 190, 340          # 상자 안 여백 · 상자 너비의 아래 · 위
ATTR_LINE, NAME_LINE, ID_LINE = 24, 23, 19
BOX_GAP = 44                              # 같은 줄 상자 사이(관계가 없을 때)
EDGE_ROOM = 18                            # 이름표와 상자 · 화살촉 사이 여백
PILL_PAD, PILL_LINE, PILL_MAX = 11, 18, 260
MARGIN = 6
WIDE = 980                                # 그림 한 줄 너비의 상한 — 학생 노트북(1366×768 · 125 %)의 그림 칸 980px에 줄지 않고 들어간다(녹화 화면은 1,170px)


def char_w(ch):
    """글자 폭(글자 크기의 배) — Pretendard와 맑은 고딕(웹 글꼴을 받지 못한 PC) 가운데 넓은 쪽으로 잰 값."""
    if ord(ch) > 0x2E7F:
        return 1.0
    if ch in 'MW':
        return 0.99
    if ch in 'mw':
        return 0.84
    if ch.isupper():
        return 0.71
    if ch.islower():
        return 0.58
    if ch.isdigit():
        return 0.62
    return {' ': 0.36, '_': 0.47}.get(ch, 0.43)


def text_width(text, size, bold=False):
    return sum(char_w(ch) for ch in str(text)) * size * (1.07 if bold else 1) + 2


BREAK = re.compile(r'(?<=[._+/,·:-])|(?<=[a-z0-9])(?=[A-Z])')


def wrap(text, size, width, bold=False):
    """글을 width(px) 안에 드는 줄들로 접는다 — 빈칸에서 먼저 끊고, 한 낱말이 한 줄보다 길 때만 그 낱말 안(점 · 밑줄 · + 뒤와 낱말 속 대문자 앞)에서,
    그래도 넘치면 글자 사이에서 끊는다(「Sensor.tag」가 「Sensor.」 · 「tag」로 갈리지 않게). 글자는 하나도 버리지 않는다."""
    pieces = []
    for word in re.split(r'(\s+)', str(text)):
        pieces += [word] if text_width(word, size, bold) <= width else [p for p in BREAK.split(word) if p]
    lines, cur = [], ''
    for piece in [p for p in pieces if p]:
        if text_width(cur + piece, size, bold) <= width:
            cur += piece
            continue
        if cur.strip():
            lines.append(cur.rstrip())
        cur = piece.lstrip()
        while text_width(cur, size, bold) > width and len(cur) > 1:
            cut = next(i for i in range(len(cur) - 1, 0, -1) if text_width(cur[:i], size, bold) <= width or i == 1)
            lines.append(cur[:cut])
            cur = cur[cut:]
    if cur.strip() or not lines:
        lines.append(cur.rstrip())
    return lines


class Box:
    """클래스 상자 하나 — 너비 · 높이와 그릴 글 줄들(상자 왼쪽 위 기준 자리)."""

    def __init__(self, c):
        self.cls, self.name = c, c.name
        attrs = [(p.name, p.kind, p.required) for p in c.props]
        need = [text_width(c.name, SIZE['name'], True), text_width(f'식별자 {c.identifier}', SIZE['id'])]
        need += [text_width(n, SIZE['attr']) + 18 + text_width(right(k, r), SIZE['kind']) for n, k, r in attrs]
        self.w = math.ceil(min(MAX_W, max([MIN_W] + [x + 2 * PAD for x in need])))
        inner = self.w - 2 * PAD
        self.texts, y = [], 12
        for line in wrap(c.name, SIZE['name'], inner, True):
            y += NAME_LINE
            self.texts.append(('sg-name', PAD, y - 6, line, 'start'))
        for line in wrap(f'식별자 {c.identifier}', SIZE['id'], inner):
            y += ID_LINE
            self.texts.append(('sg-id', PAD, y - 5, line, 'start'))
        self.head = y + 12
        y = self.head + 6
        for n, k, r in attrs:
            side = right(k, r)
            if text_width(n, SIZE['attr']) + 18 + text_width(side, SIZE['kind']) <= inner:
                y += ATTR_LINE
                self.texts.append(('sg-attr', PAD, y - 7, n, 'start'))
                self.texts.append(('sg-kind', self.w - PAD, y - 7, (k, r), 'end'))
                continue
            for line in wrap(n, SIZE['attr'], inner):          # 속성 이름이 길면 이름을 접고 자료형은 그 아래 줄 오른쪽에
                y += ATTR_LINE - 3
                self.texts.append(('sg-attr', PAD, y - 6, line, 'start'))
            y += ATTR_LINE - 3
            self.texts.append(('sg-kind', self.w - PAD, y - 6, (k, r), 'end'))
        if not attrs:
            y += ATTR_LINE
            self.texts.append(('sg-none', PAD, y - 7, '속성 없음', 'start'))
        self.h = y + 10
        self.x = self.y = 0

    @property
    def cx(self):
        return self.x + self.w / 2


def right(kind, required):
    return f'{kind} · 필수' if required else kind


class Pill:
    """관계 이름표 — 관계 이름(굵게)과 카디널리티. 길면 이름을 접어 여러 줄로."""

    def __init__(self, r):
        self.rel = r
        self.card = card_text(r.cardinality)
        card_w = text_width(self.card, SIZE['card'], True)
        lines = wrap(r.name, SIZE['rel'], PILL_MAX - 2 * PILL_PAD - card_w - 8, True)
        self.lines = lines
        widths = [text_width(x, SIZE['rel'], True) for x in lines]
        widths[-1] += 8 + card_w
        self.w = math.ceil(max(widths) + 2 * PILL_PAD)
        self.h = 8 + PILL_LINE * len(lines)
        self.x = self.y = 0          # 가운데 자리

    def rect(self, pad=0):
        return (self.x - self.w / 2 - pad, self.y - self.h / 2 - pad, self.w + 2 * pad, self.h + 2 * pad)


def levels(schema):
    """클래스마다 줄 번호 — 이어진 묶음마다 그 묶음의 첫 클래스에서 관계를 따라 몇 걸음인지(그래서 관계는 같은 줄이나 바로 아래 · 위 줄을 잇는다).
    이어지지 않은 묶음은 그 아래 줄들에 둔다. → (줄마다 클래스 이름 목록, 이웃)"""
    near = {c.name: [] for c in schema.classes}
    for r in schema.relations:
        near[r.start.name].append(r.end.name)
        near[r.end.name].append(r.start.name)
    level, order, base = {}, [], 0
    alone = [c.name for c in schema.classes if not near[c.name]]
    for c in schema.classes:
        if c.name in level or c.name in alone:
            continue
        level[c.name], queue = base, [c.name]
        while queue:
            here = queue.pop(0)
            order.append(here)
            for there in near[here]:
                if there not in level:
                    level[there] = level[here] + 1
                    queue.append(there)
        base = max(level.values()) + 1
    rows = [[] for _ in range(base)]
    for n in order:
        rows[level[n]].append(n)
    return rows + ([alone] if alone else []), near


def arrange(rows, near):
    """줄 안 차례 — 위 · 아래 줄의 이어진 자리의 평균 쪽으로 몇 번 오가며 맞춰(엇갈림을 줄이는 흔한 방법) 선이 덜 엇갈리게 하고,
    같은 줄끼리 이어진 두 상자는 붙여 둔다(그 사이에 이름표를 놓으려고)."""
    def sort_by(row, ref):
        pos = {n: i for i, n in enumerate(ref)}
        key = {}
        for i, n in enumerate(row):
            ns = [pos[m] for m in near[n] if m in pos]
            key[n] = (sum(ns) / len(ns) if ns else i, i)
        row.sort(key=lambda n: key[n])
    for _ in range(3):
        for k in range(1, len(rows)):
            sort_by(rows[k], rows[k - 1])
        for k in range(len(rows) - 2, -1, -1):
            sort_by(rows[k], rows[k + 1])
    for row in rows:
        for n in list(row):
            for m in [m for m in near[n] if m in row and m != n]:
                if abs(row.index(n) - row.index(m)) > 1:
                    row.remove(m)
                    row.insert(row.index(n) + 1, m)


class Pass:
    """두 줄 넘게 떨어진 상자를 잇는 관계가 사이 줄을 지나는 통로 — 그 줄 상자들 틈에 놓이는 좁은 자리."""

    def __init__(self, key):
        self.name, self.w, self.h, self.x, self.y = key, 12, 0, 0, 0

    @property
    def cx(self):
        return self.x + self.w / 2


class Layout:
    """스키마 그림의 자리 — 상자 · 통로의 자리, 관계마다 선과 이름표."""

    def __init__(self, schema, rows):
        self.box = {c.name: Box(c) for c in schema.classes}
        self.pills = {id(r): Pill(r) for r in schema.relations}
        node = dict(self.box)
        row_of = {n: k for k, row in enumerate(rows) for n in row}
        self.loops = [r for r in schema.relations if r.start is r.end]
        same = [r for r in schema.relations if r.start is not r.end and row_of[r.start.name] == row_of[r.end.name]]
        self.chains = []           # (관계, [위쪽 상자, 통로 …,아래쪽 상자])
        link = {n: [] for n in node}
        for r in schema.relations:
            if r.start is r.end or r in same:
                continue
            up, down = sorted((r.start.name, r.end.name), key=row_of.get)
            chain = [up]
            for k in range(row_of[up] + 1, row_of[down]):
                p = Pass(f'~{id(r)}~{k}')
                node[p.name], link[p.name] = p, []
                rows[k].append(p.name)
                chain.append(p.name)
            chain.append(down)
            for a, b in zip(chain, chain[1:]):
                link[a].append(b)
                link[b].append(a)
            self.chains.append((r, chain))
        for r in same:
            link[r.start.name].append(r.end.name)
            link[r.end.name].append(r.start.name)
        arrange(rows, link)
        self.node, self.rows, self.link = node, rows, link
        self.row_of = {n: k for k, row in enumerate(rows) for n in row}
        self.beside, self.under = {}, []
        for r in same:
            row = rows[self.row_of[r.start.name]]
            i, j = sorted((row.index(r.start.name), row.index(r.end.name)))
            if j == i + 1:
                self.beside.setdefault((row[i], row[j]), []).append(r)
            else:
                self.under.append(r)
        self.loop_room = {}
        for r in self.loops:
            n = r.start.name
            self.loop_room[n] = max(self.loop_room.get(n, 0), 40 + self.pills[id(r)].w + 12)
        self.place_x()
        self.place_y()
        boxes, pills = list(self.box.values()), list(self.pills.values())
        self.left = min([b.x for b in boxes] + [p.rect()[0] for p in pills])
        self.right = max([b.x + b.w + self.loop_room.get(b.name, 0) for b in boxes] + [p.rect()[0] + p.rect()[2] for p in pills])
        self.width = self.right - self.left

    def content(self, k):
        """줄 k에 든 것(상자 · 통로와 그 사이 틈)의 너비 — 놓인 자리와 상관없이."""
        row = self.rows[k]
        return (sum(self.node[n].w for n in row) + sum(self.gap_after(row, i) for i in range(len(row) - 1))
                + self.loop_room.get(row[-1], 0))

    # ── 가로 자리 ──
    def gap_after(self, row, i):
        if i + 1 >= len(row):
            return 0
        a, b = row[i], row[i + 1]
        if isinstance(self.node[a], Pass) or isinstance(self.node[b], Pass):
            g = BOX_GAP / 2
        else:
            g = BOX_GAP
        g += self.loop_room.get(a, 0)
        rs = self.beside.get((a, b), [])
        if rs:
            g = max(g, max(self.pills[id(r)].w for r in rs) + 2 * EDGE_ROOM + 8 + self.loop_room.get(a, 0))
        return g

    def place_row(self, row, ref):
        """줄 하나의 가로 자리 — 기준 줄(ref)의 이어진 자리 가운데 쪽에 두되 겹치지 않게 밀고, 밀려난 만큼 줄 전체를 되돌린다.
        기준 줄에 이웃이 하나도 없는 줄은 False를 돌려준다(나중에 그림 가운데로)."""
        node, shift, count = self.node, 0, 0
        for i, n in enumerate(row):
            ns = [node[m].cx for m in self.link[n] if m in ref]
            want = sum(ns) / len(ns) - node[n].w / 2 if ns else None
            x = node[row[i - 1]].x + node[row[i - 1]].w + self.gap_after(row, i - 1) if i else (want if want is not None else 0)
            if i and want is not None and want > x:
                x = want
            node[n].x = x
            if want is not None:
                shift, count = shift + (x - want), count + 1
        for n in row:
            node[n].x -= shift / count if count else 0
        return bool(count)

    def place_x(self):
        """줄마다 place_row로 두고, 줄이 그림 틀(가장 넓은 줄의 너비) 밖으로 나가면 틀 안으로 들인다 — 줄마다 위 줄 가운데를 따라가다
        그림 전체가 옆으로 퍼지지 않게. 위 줄과 이어지지 않은 줄(따로 노는 묶음)은 틀 가운데에 둔다."""
        rows, node = self.rows, self.node
        frame = max(self.content(k) for k in range(len(rows)))

        def fit(row, center=False):
            left = node[row[0]].x
            right = node[row[-1]].x + node[row[-1]].w + self.loop_room.get(row[-1], 0)
            if right - left > frame:          # 위 줄 가운데를 따라가다 틀보다 넓게 벌어진 줄은 틈만 두고 붙여 틀 가운데에
                x = (frame - self.content(rows.index(row))) / 2
                for i, n in enumerate(row):
                    node[n].x = x
                    x += node[n].w + self.gap_after(row, i)
                return
            d = (frame - right - left) / 2 if center else -left if left < 0 else frame - right if right > frame else 0
            for n in row:
                node[n].x += d

        lonely = []
        for k, row in enumerate(rows):
            if not self.place_row(row, set(rows[k - 1]) if k else set()):
                lonely.append(k)
            fit(row)
        if len(rows) > 1 and self.place_row(rows[0], set(rows[1])):
            lonely.remove(0)
            fit(rows[0])
        for k in lonely:
            fit(rows[k], center=True)
        for row in rows:
            for n in row:
                node[n].x += MARGIN
        self.frame = frame + 2 * MARGIN          # 이름표도 이 안에 둔다

    # ── 세로 자리와 선 · 이름표 ──
    def lane_height(self, k):
        hs = [self.pills[id(r)].h for r, chain in self.chains if self.row_of[chain[0]] == k]
        hs += [self.pills[id(r)].h for r in self.under if self.row_of[r.start.name] == k]
        return max(hs + [26]) + 10

    def place_y(self):
        rows, node = self.rows, self.node
        self.heights = [max([node[n].h for n in row if not isinstance(node[n], Pass)] + [40]) for row in rows]
        self.lanes = [1] * len(rows)
        for _ in range(16):
            self.tops, y = [], MARGIN
            for k, row in enumerate(rows):
                self.tops.append(y)
                for n in row:
                    node[n].y = y
                    if isinstance(node[n], Pass):
                        node[n].h = self.heights[k]
                y += self.heights[k] + self.gap_h(k)
            pending = self.route()
            if not pending:
                break
            for k in pending:
                self.lanes[k] += 1
        self.height = y + MARGIN

    def gap_h(self, k):
        has = k < len(self.rows) - 1 or any(self.row_of[r.start.name] == k for r in self.under)
        return 2 * EDGE_ROOM + self.lanes[k] * self.lane_height(k) if has else 0

    def ports(self):
        """상자마다 아래 · 위 변에 닿는 선의 자리 — 상대 쪽 가로 자리 차례로 변을 고르게 나눈다(하나면 상대 쪽에 가장 가까운 자리). 통로는 가운데."""
        side = {}
        for r, chain in self.chains:
            side.setdefault(('b', chain[0]), []).append((self.node[chain[1]].cx, (id(r), 'b')))
            side.setdefault(('t', chain[-1]), []).append((self.node[chain[-2]].cx, (id(r), 't')))
        for r in self.under:
            a, b = r.start.name, r.end.name
            side.setdefault(('b', a), []).append((self.node[b].cx, (id(r), 'ua')))
            side.setdefault(('b', b), []).append((self.node[a].cx, (id(r), 'ub')))
        px = {}
        for (_, n), items in side.items():
            b = self.node[n]
            lo, hi = b.x, b.x + b.w
            items.sort(key=lambda t: t[0])
            if len(items) == 1:
                px[items[0][1]] = min(max(items[0][0], lo + 22), hi - 22)
            else:
                px.update({key: lo + (hi - lo) * (i + 1) / (len(items) + 1) for i, (_, key) in enumerate(items)})
        return px

    def x_at(self, n, px, key):
        return self.node[n].cx if isinstance(self.node[n], Pass) else px[key]

    def route(self):
        """선을 긋고 이름표를 놓는다 — 줄 사이 틈마다 이름표를 그 선 위에 두되, 다른 이름표 · 아래로 도는 가로선과 겹치면 틈 안의 다른 칸으로,
        다른 관계의 선을 덮으면 덜 덮는 칸으로 옮긴다. 칸이 모자란 틈 번호들을 돌려준다(그 틈을 넓혀 다시 놓는다)."""
        node, px, pending = self.node, self.ports(), set()
        self.paths = []
        for k in range(len(self.rows)):
            gap_top = self.tops[k] + self.heights[k]
            gh = self.gap_h(k)
            if not gh:
                continue
            lane_h = self.lane_height(k)
            centers = [gap_top + EDGE_ROOM + lane_h * (i + 0.5) for i in range(self.lanes[k])]
            order = sorted(range(self.lanes[k]), key=lambda i: abs(i - (self.lanes[k] - 1) / 2))      # 가운데 칸부터
            segs = []              # 이 틈을 지나는 선 [(관계, 위 점, 아래 점)]
            labels = []            # 이 틈에 이름표를 둘 것 [(관계, 갈래, 위 x, 아래 x)]
            for r, chain in self.chains:
                for i, (a, b) in enumerate(zip(chain, chain[1:])):
                    if self.row_of[a] != k:
                        continue
                    x1 = self.x_at(a, px, (id(r), 'b'))
                    x2 = self.x_at(b, px, (id(r), 't'))
                    segs.append((id(r), (x1, gap_top), (x2, gap_top + gh)))
                    if i == 0:
                        labels.append((r, 'cross', x1, x2))
            for r in self.under:
                if self.row_of[r.start.name] == k:
                    labels.append((r, 'under', px[(id(r), 'ua')], px[(id(r), 'ub')]))
            labels.sort(key=lambda t: (t[1] != 'under', (t[2] + t[3]) / 2))      # 아래로 도는 관계부터(가로선이라 자리를 옮길 수 없다)
            placed, rails = [], []
            for r, kind, x1, x2 in labels:
                p, best = self.pills[id(r)], None
                side = p.w / 2 - 18
                for i, off in [(i, off) for off in (0, -side, side, -side / 2, side / 2) for i in order]:
                    y = centers[i]
                    x = (x1 + (x2 - x1) * (y - gap_top) / gh if kind == 'cross' else (x1 + x2) / 2) + off
                    x = min(max(x, p.w / 2), self.frame - p.w / 2)      # 그림 틀 밖으로 나가지 않게(제 선은 여전히 이름표 안을 지난다)
                    p.x, p.y = x, y
                    rect = p.rect(4)
                    clash = any(overlap(rect, q.rect(4)) for q in placed) or any(overlap(rect, rail) for rail in rails)
                    if kind == 'under':
                        rail = (min(x1, x2), y - 2, abs(x2 - x1), 4)
                        clash = clash or any(overlap(rail, q.rect(2)) for q in placed)
                    hits = sum(seg_hits(rect, s1, s2) for key, s1, s2 in segs if key != id(r))
                    if not clash and (best is None or hits < best[0]):
                        best = (hits, x, y)
                        if hits == 0:
                            break
                if best is None:
                    pending.add(k)
                    p.x, p.y = x, centers[order[0]]
                else:
                    p.x, p.y = best[1], best[2]
                    if kind == 'under':
                        rails.append((min(x1, x2), best[2] - 2, abs(x2 - x1), 4))
                placed.append(p)
        if pending:
            return pending
        # 선 — 위쪽 상자 아래 변에서 그 줄 바닥까지 곧게, 틈을 비스듬히 건너, 통로는 그 줄을 곧게 지나, 아래쪽 상자 위 변으로
        for r, chain in self.chains:
            up, down = chain[0], chain[-1]
            x = px[(id(r), 'b')]
            pts = [(x, node[up].y + node[up].h), (x, self.tops[self.row_of[up]] + self.heights[self.row_of[up]])]
            for p in chain[1:-1]:
                pts += [(node[p].cx, node[p].y), (node[p].cx, node[p].y + node[p].h)]
            pts.append((px[(id(r), 't')], node[down].y))
            self.paths.append((poly(pts if r.start.name == up else pts[::-1]), r))
        for r in self.under:
            a, b = r.start.name, r.end.name
            y = self.pills[id(r)].y
            xa, xb = px[(id(r), 'ua')], px[(id(r), 'ub')]
            self.paths.append((poly([(xa, node[a].y + node[a].h), (xa, y), (xb, y), (xb, node[b].y + node[b].h)]), r))
        for (a, b), rs in self.beside.items():
            step = max(self.pills[id(r)].h for r in rs) + 8
            for i, r in enumerate(rs):
                y = node[a].y + 24 + step * i
                xa, xb = node[a].x + node[a].w, node[b].x
                p = self.pills[id(r)]
                p.x, p.y = (xa + xb) / 2, y
                self.paths.append((poly([(xa, y), (xb, y)] if r.start.name == a else [(xb, y), (xa, y)]), r))
        for n, rs in {r.start.name: [q for q in self.loops if q.start is r.start] for r in self.loops}.items():
            b = node[n]
            for i, r in enumerate(rs):
                x, y = b.x + b.w, b.y + 16 + 40 * i
                p = self.pills[id(r)]
                p.x, p.y = x + 40 + p.w / 2, y + 14
                self.paths.append((f'M{x:.1f},{y:.1f} C{x + 34:.1f},{y:.1f} {x + 34:.1f},{y + 28:.1f} {x:.1f},{y + 28:.1f}', r))
        return set()


def layout(schema):
    """자리를 정한다 — 그림이 너비 상한(WIDE)을 넘으면 가장 넓은 줄의 오른쪽 끝 상자를 그 바로 아래 줄(없으면 새 줄)로 내려 다시 놓기를,
    넘지 않거나 더 내릴 상자가 없을 때까지 한다. 별 모양 스키마(한 클래스에 여럿이 붙는)에서 한 줄이 화면보다 넓어져 옆으로 밀어야만 보이던 것을 막는다.
    내려간 상자와 위 줄 사이 관계는 사이 줄의 통로(Pass)로 지난다."""
    rows, near = levels(schema)
    arrange(rows, near)
    origin = list(range(len(rows)))            # 줄마다 처음 줄 번호 — 나눠 내린 줄은 같은 번호
    for _ in range(4 * len(schema.classes)):
        L = Layout(schema, [list(r) for r in rows])
        if L.width <= WIDE:
            return L
        wide = [k for k in range(len(L.rows)) if L.content(k) > WIDE and sum(n in L.box for n in L.rows[k]) > 1]
        if not wide:
            return L          # 줄마다는 들어가는데 놓인 자리가 퍼져 넓어진 것 — 9할까지 줄이고 나머지는 옆으로 밀어 본다
        k = max(wide, key=L.content)
        real = [n for n in L.rows[k] if n in L.box]
        n = real[-1]
        rows[k].remove(n)
        if k + 1 < len(rows) and origin[k + 1] == origin[k]:
            rows[k + 1].append(n)
        else:
            rows.insert(k + 1, [n])
            origin.insert(k + 1, origin[k])
    return L


def schema_svg(schema):
    """클래스는 상자, 관계는 화살표와 이름표(layout이 자리를 정한다)."""
    L = layout(schema)
    boxes = list(L.box.values())
    pills = list(L.pills.values())
    dx = MARGIN - min(L.left, MARGIN)
    width, height = round(L.right + dx + MARGIN), round(L.height)
    out = [f'<svg class="schema" viewBox="0 0 {width} {height}" width="{width}" height="{height}" style="min-width:{round(width * 0.9)}px" '
           f'role="img" aria-label="스키마 초안 — 클래스 {len(boxes)}개 · 관계 {len(pills)}개">',
           '<defs><marker id="sg-arrow" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="9" markerHeight="9" markerUnits="userSpaceOnUse" orient="auto">'
           '<path class="sg-arrow" d="M0,0.5 L10,5 L0,9.5 z"/></marker></defs>',
           f'<g transform="translate({dx:.1f},0)">']
    out += [f'<path class="sg-edge" d="{d}" marker-end="url(#sg-arrow)"><title>{esc(edge_title(r))}</title></path>' for d, r in L.paths]
    out += [box_svg(b) for b in boxes]
    out += [pill_svg(p) for p in pills]
    out.append('</g></svg>')
    return ''.join(out)


def poly(pts):
    clean = [pts[0]] + [p for i, p in enumerate(pts[1:], 1) if abs(p[0] - pts[i - 1][0]) > 0.1 or abs(p[1] - pts[i - 1][1]) > 0.1]
    return 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in clean)


def overlap(a, b):
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def seg_hits(rect, p, q):
    """선분 p–q가 사각형을 지나는가(이름표가 다른 관계의 선을 덮는지)."""
    x, y, w, h = rect
    steps = 24
    return any(x <= p[0] + (q[0] - p[0]) * i / steps <= x + w and y <= p[1] + (q[1] - p[1]) * i / steps <= y + h for i in range(steps + 1))


def edge_title(r):
    return f'{r.start.name} —{r.name}→ {r.end.name} ({card_text(r.cardinality)})' + (f' · {r.why}' if r.why else '')


def box_svg(b):
    c = b.cls
    out = [f'<g transform="translate({b.x:.1f},{b.y:.1f})"><title>{esc(c.name)}' + (f' — {esc(c.meaning)}' if c.meaning else '') + '</title>',
           f'<rect class="sg-box" width="{b.w}" height="{b.h:.0f}" rx="12"/>',
           f'<path class="sg-head" d="M0,12 A12,12 0 0 1 12,0 H{b.w - 12} A12,12 0 0 1 {b.w},12 V{b.head} H0 Z"/>',
           f'<line class="sg-rule" x1="0" y1="{b.head}" x2="{b.w}" y2="{b.head}"/>',
           f'<rect class="sg-frame" width="{b.w}" height="{b.h:.0f}" rx="12"/>']
    for cls, x, y, text, anchor in b.texts:
        size = SIZE['attr'] if cls == 'sg-none' else SIZE[cls.removeprefix('sg-')]
        weight = ' font-weight="750"' if cls == 'sg-name' else ''
        if cls == 'sg-kind':          # 자료형 · 필수 — 필수만 짙게
            kind, required = text
            text = esc(kind) + ('<tspan class="sg-req"> · 필수</tspan>' if required else '')
        else:
            text = esc(text)
        out.append(f'<text class="{cls}" x="{x:.1f}" y="{y:.1f}" font-size="{size}"{weight} text-anchor="{anchor}">{text}</text>')
    return ''.join(out) + '</g>'


def pill_svg(p):
    x, y, w, h = p.rect()
    out = [f'<g><title>{esc(edge_title(p.rel))}</title><rect class="sg-pill" x="{x:.1f}" y="{y:.1f}" width="{w}" height="{h}" rx="{min(13, h / 2):.0f}"/>']
    for i, line in enumerate(p.lines):
        card = (f'<tspan class="sg-card" dx="8" font-size="{SIZE["card"]}" font-weight="650">{esc(p.card)}</tspan>' if i == len(p.lines) - 1 else '')
        out.append(f'<text class="sg-rel" x="{p.x:.1f}" y="{y + 4 + PILL_LINE * (i + 1) - 5:.1f}" font-size="{SIZE["rel"]}" font-weight="700" '
                   f'text-anchor="middle">{esc(line)}{card}</text>')
    return ''.join(out) + '</g>'


# ───────────── 터미널 ─────────────
def lines(blocks):
    out = []
    for b in blocks:
        kind = b['kind']
        if kind == 'lead':
            out += [b['text']] + ([' · '.join(f'{k} {v}' for k, v in b['facts'])] if b.get('facts') else []) + ([b['detail']] if b.get('detail') else [])
        elif kind == 'facts':
            out += [f'{k}: {v}' for k, v in b['items']]
        elif kind in ('problems', 'notes'):
            if b.get('title'):
                out.append(f'[{b["title"]}]')
            for p in b['items']:
                out += p.lines()
        elif kind == 'table':
            out.append(f'[{b["title"]}] ' + ' │ '.join(b['header']))
            out += ['    ' + ' │ '.join(str(c) for c in row) for row in b['rows']]
            if b.get('note'):
                out.append(f'    ({b["note"]})')
        elif kind == 'text':
            out.append(b['text'])
        elif kind == 'schema':
            s = b['schema']
            out.append(f'[{b["title"]}]')
            for c in s.classes:
                props = ', '.join(f'{p.name}({p.kind}{"·필수" if p.required else ""})' for p in c.props)
                out.append(f'    {c.name} — 식별자: {c.identifier} · 속성: {props or "없음"}')
            out += [f'    {r.start.name} -{r.name}→ {r.end.name} ({card_text(r.cardinality)})' for r in s.relations]
        elif kind == 'path':
            out.append(f'[질문 {b["number"]}]' + (f' {b["text"]}' if b['text'] else ''))
            if b['chain']:
                steps = []
                for step, cls, marks in b['chain']:
                    if step:
                        name, forward = step
                        steps.append(f'-{name}→' if forward else f'←{name}-')
                    steps.append(cls + (f'({"; ".join(marks)})' if marks else ''))
                out.append('    길: ' + ' '.join(steps))
            out += [f'    따라갈 수 없어요: {p}' for p in b['problems']]
            if b['show']:
                out.append('    볼 것: ' + ' | '.join(b['show']))
                for value, first, total in b['expected']:
                    out.append(f'    답안지 — {value} (모두 {total}줄 가운데 첫 줄): ' + ' | '.join(first))
    return out
