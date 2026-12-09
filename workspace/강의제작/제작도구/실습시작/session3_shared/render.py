"""결과 화면(output/result.html)과 터미널 글 — 명령이 돌려준 블록을 그대로 그린다. 미리 만들어 둔 코드 — 고치지 않는다.
모양(글꼴 · 색 · 표 · 꼬리표)은 app/ui/theme.py(모든 랩이 함께 쓰는 한 벌)다.

블록 종류: lead(한 줄 요약 — 아래 글은 sub 한 줄 · 여러 줄, 사실 여럿은 facts[(이름, 값)]) · problems(넣을 수 없는 줄) · notes(알아 둘 것 — 그대로 돌렸지만 알아 둘 곳: 적은 꼴을 뜻으로 읽은 곳 · 겹친 번호)
  · table(표 — note는 한 줄이나 여러 줄) · card(카드 하나 — SOP의 항목과 근거 문장을 나란히, missing은 한 줄도 적지 않은 항목) · bars(원으로 견준 막대 — 후보마다 flags는 원으로 바꾸지 않고 따로 본 성과, warnings는 그 조치의 걱정거리)
표의 칸은 글 그대로이거나 {'verdict': 판정 글}(판정마다 색 꼬리표) · {'same': 참 거짓, 'text': 글}(답안지와 같은지) · {'sop': SOP 번호, 'name': 이름}(번호 아래 이름)
  · {'rules': [(규칙을 읽은 말, 근거 문장 또는 '')], 'reason': 까닭}(규칙마다 한 덩이, 근거 문장은 그 아래)이다.
알림(problems · notes)의 글은 「무엇이 왜 — 어떻게 하면 되는지」 꼴이라, 줄표 앞을 본문으로, 뒤를 그 아래 줄로 나눠 보인다.
"""
import html
import re
import unicodedata

from app.ui.theme import CSS, HEAD, TONE

VERDICT_TAG = {'허용': 'ok', '제외': 'bad', '감점': 'warn', '판정할 수 없음': 'info'}
COLORS = ['#4f46e5', '#be123c', '#0f766e', '#b45309', '#7c3aed', '#0284c7']
# 줄에서 갈리면 읽기 어려운 토막 — SOP-COOL-13 · HYD-01 · HM-8.5 · SOP-COOL-11~13, 운전_모드 · REMOTE_AUTO, 70 % · 58.5 ℃ · 200,000원 · 267 개
KEEP = re.compile(r'[A-Z][A-Z0-9]*(?:-[A-Z0-9.]+)+(?:~\d+)?'
                  r'|[0-9A-Za-z가-힣]+(?:_[0-9A-Za-z가-힣]+)+'
                  r'|\d[\d,]*(?:\.\d+)?\s?(?:%|℃|°C|원|개|h)(?![A-Za-z])')
WIDTH = 100     # 터미널 한 줄 칸 수 — VS Code 아래 터미널은 보통 110칸쯤이다. 넘는 표는 줄마다 칸 이름을 붙여 세로로 쓴다


def esc(text):
    return html.escape(str(text))


def show(text):
    """글 → HTML. 줄에서 갈리면 읽기 어려운 토막(KEEP)은 한 줄로 묶는다."""
    s, out, at = str(text), [], 0
    for m in KEEP.finditer(s):
        out += [esc(s[at:m.start()]), f'<span class="nb">{esc(m[0])}</span>']
        at = m.end()
    return ''.join(out) + esc(s[at:])


def as_lines(text):
    """한 줄 글이나 여러 줄 목록 → 줄 목록(빈 것은 뺀다)."""
    return [str(x) for x in (text if isinstance(text, (list, tuple)) else [text]) if str(x or '').strip()]


def split_note(what):
    """알림 글 → (본문, 그 아래 줄). 「무엇이 왜 — 어떻게 하면 되는지」의 첫 줄표에서 나눈다."""
    head, _, tail = str(what).partition(' — ')
    return head, tail


def page(title, sub, blocks):
    body = ''.join(draw(b) for b in blocks)
    return (f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>{esc(title)}</title>{HEAD}<style>{CSS}</style></head>'
            f'<body><main><h1>{esc(title)}</h1><p class="sub">{esc(sub)}</p>{body}</main></body></html>')


def cell_lines(cell):
    """표 칸의 글 — 꾸밈 없이 줄 목록으로. 규칙 칸은 규칙마다 한 줄, 근거 문장은 그 아래 들여 쓴 줄."""
    if not isinstance(cell, dict):
        return as_lines(cell)
    if 'sop' in cell:
        return [f'{cell["sop"]} {cell.get("name", "")}'.strip()]
    if 'rules' in cell:
        out = []
        for said, src in cell['rules']:
            out += [str(said)] + ([f'  {src}'] if src else [])
        return out + ([f'까닭: {cell["reason"]}'] if cell.get('reason') else [])
    return as_lines(cell.get('verdict', cell.get('text', '')))


def text_of(cell):
    """표 칸의 글 — 한 줄로."""
    return ' / '.join(line.strip() for line in cell_lines(cell))


SHORT = 8      # 이 글자 수 안의 칸 글(「원격 자동」 · 「정비 요청」)은 줄에서 갈리지 않게 한 덩이로 둔다 — 좁은 칸에서 「원격 / 자동」으로 갈리면 읽기 어렵다


def td(cell):
    if not isinstance(cell, dict):
        text = str(cell)
        return f'<td><span class="nb">{esc(text)}</span></td>' if 0 < len(text) <= SHORT else f'<td>{show(text)}</td>'
    if 'verdict' in cell:
        word = str(cell['verdict'])
        tag = next((t for v, t in VERDICT_TAG.items() if word.startswith(v)), '')
        return f'<td><span class="tag {tag}">{esc(word)}</span></td>' if tag else f'<td>{show(word)}</td>'
    if 'same' in cell:
        return f'<td><span class="{"match" if cell["same"] else "miss"}">{esc(cell["text"])}</span></td>'
    if 'sop' in cell:
        name = f' <span class="sub-line">{show(cell["name"])}</span>' if cell.get('name') else ''
        return f'<td><b class="nb">{esc(cell["sop"])}</b>{name}</td>'
    if 'rules' in cell:
        parts = [f'<div class="rule">{show(said)}' + (f'<span class="sub-line">{show(src)}</span>' if src else '') + '</div>' for said, src in cell['rules']]
        if cell.get('reason'):
            parts.append(f'<div class="rule">까닭: {show(cell["reason"])}</div>')
        return f'<td>{"".join(parts)}</td>'
    raise ValueError(f'모르는 칸 꼴: {sorted(cell)}')


def note_html(what):
    head, tail = split_note(what)
    return show(head) + (f'<span class="sub-line">{show(tail)}</span>' if tail else '')


def draw(b):
    kind = b['kind']
    if kind == 'lead':
        fg, bg = TONE[b.get('tone', 'info')]
        if b.get('facts'):
            sub = '<p class="facts">' + ''.join(f'<span class="fact"><span class="k">{esc(k)}</span> {show(v)}</span>' for k, v in b['facts']) + '</p>'
        else:
            lines = as_lines(b.get('sub'))
            sub = f'<p>{"<br>".join(show(x) for x in lines)}</p>' if lines else ''
        return f'<div class="lead" style="color:{fg};background:{bg}">{show(b["text"])}{sub}</div>'
    if kind == 'heading':
        return f'<h2>{esc(b["text"])}</h2>'
    if kind == 'problems':
        items = ''.join(f'<li><span class="where">{esc(at)}</span>{note_html(what)}</li>' for at, what in b['items'])
        return f'<div class="card stop"><h3>{esc(b["title"])}</h3><ul>{items}</ul></div>'
    if kind == 'notes':
        items = ''.join(f'<li><span class="where">{esc(at)}</span>{note_html(what)}</li>' for at, what in b['items'])
        return f'<details class="card info"><summary><b>알아 둘 것</b> — 그대로 돌렸지만 알아 둘 곳 {len(b["items"])}곳</summary><ul>{items}</ul></details>'
    if kind == 'table':
        head = ''.join(f'<th>{esc(c)}</th>' for c in b['columns'])
        rows = ''.join('<tr>' + ''.join(td(v) for v in row) + '</tr>' for row in b['rows'])
        title = f'<h3>{show(b["title"])}</h3>' if b.get('title') else ''
        lines = as_lines(b.get('note'))
        note = f'<p class="note">{"<br>".join(show(x) for x in lines)}</p>' if lines else ''
        return f'<div class="card">{title}{b.get("meta_html", "")}<table><tr>{head}</tr>{rows}</table>{note}</div>'
    if kind == 'card':
        rows = ''.join(f'<tr><td class="slot">{esc(slot)}</td><td>{show(text)}</td><td class="src">{show(src)}</td></tr>' for slot, text, src in b['rows'])
        meta = f'<p class="meta">{show(b["meta"])}</p>' if b.get('meta') else ''
        if b.get('missing'):
            meta += f'<p class="meta"><span class="tag warn">적지 않은 항목: {esc(" · ".join(b["missing"]))}</span></p>'
        return (f'<div class="card"><h3>{show(b["title"])}</h3>{meta}<table><tr><th>항목</th><th>내용</th><th>근거 문장</th></tr>{rows}</table></div>')
    if kind == 'bars':
        parts = b['parts']
        top = max([sum(max(0, v) for v in item['values']) for item in b['items']] + [1])
        legend = ''.join(f'<span><i style="background:{COLORS[i % len(COLORS)]}"></i>{esc(p)}</span>' for i, p in enumerate(parts))
        out = []
        for item in b['items']:
            segs = ''.join(f'<div class="seg" title="{esc(p)} {won(v)}" style="width:{100 * max(0, v) / top:.2f}%;background:{COLORS[i % len(COLORS)]}"></div>'
                           for i, (p, v) in enumerate(zip(parts, item['values'])))
            flags = (''.join(f'<span class="flag">{show(f)}</span>' for f in item.get('flags', []))
                     + ''.join(f'<span class="tag bad">{show(w)}</span>' for w in item.get('warnings', [])))
            out.append(f'<div class="bar"><span class="name">{show(item["name"])}</span>{flags}<span class="sum">{won(sum(item["values"]))}</span>'
                       f'<div class="track">{segs}</div></div>')
        note = f'<p class="note">{show(b["note"])}</p>' if b.get('note') else ''
        return f'<div class="card"><h3>{show(b["title"])}</h3><div class="legend">{legend}</div>{"".join(out)}{note}</div>'
    raise ValueError(f'모르는 블록 종류: {kind}')


def won(value):
    return f'{round(value):,}원'


def width(text):
    return sum(2 if unicodedata.east_asian_width(ch) in 'WF' else 1 for ch in str(text))


def pad(text, n):
    return str(text) + ' ' * max(0, n - width(text))


def table_lines(columns, rows):
    """터미널 표. 칸 글을 자르지 않는다 — 한 줄에 들어가면 칸을 맞춘 표로, 넘으면 줄마다 「▸ 첫 칸」 아래에 「칸 이름: 글」을 세로로 쓴다."""
    flat = [[text_of(v) for v in row] for row in rows]
    widths = [max([width(c)] + [width(r[i]) for r in flat]) for i, c in enumerate(columns)]
    if 2 + sum(widths) + 3 * (len(widths) - 1) <= WIDTH:
        return ['  ' + ' | '.join(pad(v, w) for v, w in zip(row, widths)).rstrip() for row in [columns] + flat]
    out = []
    for row in rows:
        out.append(f'  ▸ {columns[0]}: {text_of(row[0])}')
        for name, cell in zip(columns[1:], row[1:]):
            lines = cell_lines(cell)
            if len(lines) == 1:
                out.append(f'      {name}: {lines[0]}')
            elif lines:
                out += [f'      {name}:'] + [f'        {line}' for line in lines]
    return out


def lines(blocks):
    """터미널에 찍을 글 — 결과 화면과 같은 내용을 같은 차례로. 알림은 자리(파일:줄)와 글을 줄을 나눠 쓴다."""
    out = []
    for b in blocks:
        kind = b['kind']
        if kind == 'lead':
            out.append(f'■ {b["text"]}')
            facts = [f'{k} {v}' for k, v in b.get('facts', [])]
            out += ['  ' + ' · '.join(facts[i:i + 4]) for i in range(0, len(facts), 4)]
            out += [f'  {x}' for x in as_lines(b.get('sub'))]
        elif kind == 'heading':
            out += ['', f'[{b["text"]}]']
        elif kind in ('problems', 'notes'):
            out.append(f'! {b["title"]}' if kind == 'problems' else '· 알아 둘 것 — 그대로 돌렸지만 알아 둘 곳')
            for at, what in b['items']:
                head, tail = split_note(what)
                out += [f'  - {at}', f'      {head}'] + ([f'      {tail}'] if tail else [])
        elif kind == 'table':
            if b.get('title'):
                out.append(f'- {b["title"]}')
            out += table_lines(b['columns'], b['rows'])
            out += [f'  ※ {x}' for x in as_lines(b.get('note'))]
        elif kind == 'card':
            out.append(f'- {b["title"]}' + (f' ({b["meta"]})' if b.get('meta') else ''))
            out += [f'    {slot}: {text}' for slot, text, _ in b['rows']]
            if b.get('missing'):
                out.append(f'    ! 적지 않은 항목: {" · ".join(b["missing"])}')
        elif kind == 'bars':
            out.append(f'- {b["title"]}')
            for item in b['items']:
                out.append(f'    {item["name"]}: {won(sum(item["values"]))}')
                if item.get('flags'):
                    out.append('      ↳ ' + ' · '.join(item['flags']))
                out += [f'      ! {w}' for w in item.get('warnings', [])]
    return out
