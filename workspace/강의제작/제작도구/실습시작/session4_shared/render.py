"""결과 화면(output/result.html)과 터미널 글 — 명령이 돌려준 블록을 그대로 그린다. 미리 만들어 둔 코드 — 고치지 않는다.
모양(글꼴 · 색 · 표 · 꼬리표)은 app/ui/theme.py(모든 랩이 함께 쓰는 한 벌)다.

블록 종류: lead(한 줄 요약) · heading(소제목) · problems(넣을 수 없는 줄) · notes(알아 둘 것) · table(표) · card(카드 하나 — 칸과 근거 문장을 나란히) · fold(접어 둔 글 — 원문 · 조각 글)
표의 칸은 글 그대로이거나 {'verdict': 판정 글}(판정마다 색 꼬리표) · {'same': 참 거짓, 'text': 글}(기대와 같은지) · {'quiet': 글}(흐리게)이다.
"""
import html
import unicodedata

from app.ui.theme import CSS, HEAD, TONE

VERDICT_TAG = {'채택': 'ok', '수정': 'warn', '제외': 'bad', '보류': 'info', '원문에 있음': 'ok', '원문에 없음': 'bad', '품번': 'ok', '이름': 'ok', '새로': 'warn', '남김': 'bad'}
COLORS = ['#4f46e5', '#be123c', '#0f766e', '#b45309', '#7c3aed', '#0284c7']


def esc(text):
    return html.escape(str(text))


def page(title, sub, blocks):
    body = ''.join(draw(b) for b in blocks)
    return (f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>{esc(title)}</title>{HEAD}<style>{CSS}</style></head>'
            f'<body><main><h1>{esc(title)}</h1><p class="sub">{esc(sub)}</p>{body}</main></body></html>')


def text_of(cell):
    """표 칸의 글 — 꾸밈 없이."""
    if isinstance(cell, dict):
        return str(cell.get('verdict', cell.get('text', cell.get('quiet', ''))))
    return str(cell)


def td(cell):
    if not isinstance(cell, dict):
        return f'<td>{esc(cell)}</td>'
    if 'verdict' in cell:
        word = str(cell['verdict'])
        tag = next((t for v, t in VERDICT_TAG.items() if word.startswith(v)), '')
        return f'<td><span class="tag {tag}">{esc(word)}</span></td>' if tag else f'<td>{esc(word)}</td>'
    if 'same' in cell:
        return f'<td><span class="{"match" if cell["same"] else "miss"}">{esc(cell["text"])}</span></td>'
    return f'<td style="color:var(--muted)">{esc(cell["quiet"])}</td>'


def draw(b):
    kind = b['kind']
    if kind == 'lead':
        fg, bg = TONE[b.get('tone', 'info')]
        sub = f'<p>{esc(b["sub"])}</p>' if b.get('sub') else ''
        return f'<div class="lead" style="color:{fg};background:{bg}">{esc(b["text"])}{sub}</div>'
    if kind == 'heading':
        return f'<h2>{esc(b["text"])}</h2>'
    if kind == 'problems':
        items = ''.join(f'<li><b>{esc(at)}</b> — {esc(what)}</li>' for at, what in b['items'])
        return f'<div class="card stop"><h3>{esc(b["title"])}</h3><ul>{items}</ul></div>'
    if kind == 'notes':
        items = ''.join(f'<li><b>{esc(at)}</b> — {esc(what)}</li>' for at, what in b['items'])
        return f'<details class="card info"><summary><b>알아 둘 것</b> — 그대로 돌렸지만 알아 둘 곳 {len(b["items"])}곳</summary><ul>{items}</ul></details>'
    if kind == 'table':
        head = ''.join(f'<th>{esc(c)}</th>' for c in b['columns'])
        rows = ''.join('<tr>' + ''.join(td(v) for v in row) + '</tr>' for row in b['rows'])
        title = f'<h3>{esc(b["title"])}</h3>' if b.get('title') else ''
        note = f'<p class="note">{esc(b["note"])}</p>' if b.get('note') else ''
        return f'<div class="card">{title}{b.get("meta_html", "")}<table><tr>{head}</tr>{rows}</table>{note}</div>'
    if kind == 'card':
        rows = ''.join(f'<tr><td class="slot">{esc(slot)}</td><td>{esc(text)}</td><td class="src">{esc(src)}</td></tr>' for slot, text, src in b['rows'])
        meta = f'<p class="meta">{esc(b["meta"])}</p>' if b.get('meta') else ''
        return (f'<div class="card"><h3>{esc(b["title"])}</h3>{meta}<table><tr><th>칸</th><th>내용</th><th>근거 문장</th></tr>{rows}</table></div>')
    if kind == 'fold':
        return f'<details class="card"><summary><b>{esc(b["title"])}</b></summary><pre style="white-space:pre-wrap;font:inherit">{esc(b["text"])}</pre></details>'
    if kind == 'bars':
        parts = b['parts']
        top = max([sum(max(0, v) for v in item['values']) for item in b['items']] + [1])
        legend = ''.join(f'<span><i style="background:{COLORS[i % len(COLORS)]}"></i>{esc(p)}</span>' for i, p in enumerate(parts))
        out = []
        for item in b['items']:
            segs = ''.join(f'<div class="seg" title="{esc(p)} {won(v)}" style="width:{100 * max(0, v) / top:.2f}%;background:{COLORS[i % len(COLORS)]}"></div>'
                           for i, (p, v) in enumerate(zip(parts, item['values'])))
            flags = ''.join(f'<span class="flag">{esc(f)}</span>' for f in item.get('flags', []))
            out.append(f'<div class="bar"><span class="name">{esc(item["name"])}</span>{flags}<span class="sum">{won(sum(item["values"]))}</span>'
                       f'<div class="track">{segs}</div></div>')
        note = f'<p class="note">{esc(b["note"])}</p>' if b.get('note') else ''
        return f'<div class="card"><h3>{esc(b["title"])}</h3><div class="legend">{legend}</div>{"".join(out)}{note}</div>'
    raise ValueError(f'모르는 블록 종류: {kind}')


def won(value):
    return f'{round(value):,}원'


def width(text):
    return sum(2 if unicodedata.east_asian_width(ch) in 'WF' else 1 for ch in str(text))


def pad(text, n):
    return str(text) + ' ' * max(0, n - width(text))


def lines(blocks):
    """터미널에 찍을 글 — 결과 화면과 같은 내용을 줄여서."""
    out = []
    for b in blocks:
        kind = b['kind']
        if kind == 'lead':
            out += [f'■ {b["text"]}'] + ([f'  {b["sub"]}'] if b.get('sub') else [])
        elif kind == 'heading':
            out += ['', f'[{b["text"]}]']
        elif kind == 'problems':
            out += [f'! {b["title"]}'] + [f'  - {at} — {what}' for at, what in b['items']]
        elif kind == 'notes':
            out += ['· 알아 둘 것 — 그대로 돌렸지만 알아 둘 곳'] + [f'  - {at} — {what}' for at, what in b['items']]
        elif kind == 'table':
            if b.get('title'):
                out.append(f'- {b["title"]}')
            shown = [[text_of(v) for v in row] for row in b['rows']]
            widths = [min(28, max([width(c)] + [width(r[i]) for r in shown])) for i, c in enumerate(b['columns'])]
            for row in [b['columns']] + shown:   # 긴 칸은 줄이되 끝에 「…」를 달아, 잘린 글을 다 쓴 글로 읽지 않게 한다(전문은 결과 화면)
                out.append('  ' + ' | '.join(pad(v if len(v) <= 40 else v[:39] + '…', w) for v, w in zip(row, widths)))
            if b.get('note'):
                out.append(f'  ({b["note"]})')
        elif kind == 'card':
            out.append(f'- {b["title"]}' + (f' ({b["meta"]})' if b.get('meta') else ''))
            out += [f'    {slot}: {text}' for slot, text, _ in b['rows']]
        elif kind == 'fold':
            out.append(f'- {b["title"]} (결과 화면에서 펼쳐 봅니다)')
        elif kind == 'bars':
            out.append(f'- {b["title"]}')
            for item in b['items']:
                tail = '' if not item.get('flags') else ' [' + ', '.join(item['flags']) + ']'
                out.append(f'    {item["name"]}: {won(sum(item["values"]))}' + tail)
    return out
