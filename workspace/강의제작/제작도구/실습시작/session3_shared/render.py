"""결과 화면(output/result.html)과 터미널 글 — 명령이 돌려준 블록을 그대로 그린다. 미리 만들어 둔 코드 — 고치지 않는다.

블록 종류: lead(한 줄 요약) · problems(넣을 수 없는 줄) · notes(알아 둘 것 — 그대로 돌렸지만 알아 둘 곳: 적은 꼴을 뜻으로 읽은 곳 · 겹친 번호) · table(표) · card(카드 하나 — 칸과 근거 문장을 나란히) · bars(원으로 견준 막대)
"""
import html
import unicodedata

TONE = {'ok': ('#0f5132', '#d1e7dd'), 'stop': ('#842029', '#f8d7da'), 'info': ('#084298', '#cfe2ff'), 'warn': ('#664d03', '#fff3cd')}
CSS = '''
body{font-family:"Malgun Gothic","Apple SD Gothic Neo",sans-serif;font-size:17px;line-height:1.55;color:#1b1f24;background:#f6f7f9;margin:0}
main{max-width:1180px;margin:0 auto;padding:24px 28px 60px}
h1{font-size:24px;margin:0 0 4px} .sub{color:#555;margin:0 0 18px} h2{font-size:20px;margin:28px 0 10px}
.lead{border-radius:10px;padding:14px 18px;font-size:20px;font-weight:700;margin:8px 0 6px} .lead p{font-size:16px;font-weight:400;margin:6px 0 0}
.card{background:#fff;border:1px solid #d0d7de;border-radius:10px;padding:12px 16px;margin:12px 0}
.card.stop{border-left:6px solid #c0392b} .card.info{border-left:6px solid #2f5ea8} .card h3{font-size:19px;margin:0 0 2px} .card .meta{color:#444;font-size:15px;margin:0 0 8px}
.card ul{margin:6px 0 0;padding-left:20px} .card li{margin:3px 0}
table{border-collapse:collapse;background:#fff;margin:6px 0;font-size:15.5px;width:100%}
th,td{border:1px solid #d0d7de;padding:6px 9px;text-align:left;vertical-align:top} th{background:#eef1f4;white-space:nowrap}
td.src{color:#3d4650;font-size:14.5px;background:#fafbfc;width:42%} td.slot{white-space:nowrap;font-weight:700;width:12%}
.note{color:#555;font-size:14.5px;margin:4px 0 0}
.bar{margin:10px 0 14px} .bar .name{font-weight:700} .bar .sum{float:right;font-weight:700}
.track{display:flex;height:22px;border-radius:5px;overflow:hidden;background:#eef1f4;margin:4px 0}
.seg{height:100%} .legend{font-size:14.5px;color:#333} .legend span{display:inline-block;margin-right:14px}
.legend i{display:inline-block;width:12px;height:12px;border-radius:2px;margin-right:4px;vertical-align:-1px}
.flag{display:inline-block;background:#fff3cd;color:#664d03;border-radius:5px;padding:0 7px;font-size:14.5px;margin-left:6px}
'''
COLORS = ['#2f5ea8', '#c0392b', '#7a8c2e', '#8e44ad', '#d68910', '#16a085']


def esc(text):
    return html.escape(str(text))


def page(title, sub, blocks):
    body = ''.join(draw(b) for b in blocks)
    return (f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>{esc(title)}</title><style>{CSS}</style></head>'
            f'<body><main><h1>{esc(title)}</h1><p class="sub">{esc(sub)}</p>{body}</main></body></html>')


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
        rows = ''.join('<tr>' + ''.join(f'<td>{esc(v)}</td>' for v in row) + '</tr>' for row in b['rows'])
        title = f'<h3>{esc(b["title"])}</h3>' if b.get('title') else ''
        note = f'<p class="note">{esc(b["note"])}</p>' if b.get('note') else ''
        return f'<div class="card">{title}{b.get("meta_html", "")}<table><tr>{head}</tr>{rows}</table>{note}</div>'
    if kind == 'card':
        rows = ''.join(f'<tr><td class="slot">{esc(slot)}</td><td>{esc(text)}</td><td class="src">{esc(src)}</td></tr>' for slot, text, src in b['rows'])
        meta = f'<p class="meta">{esc(b["meta"])}</p>' if b.get('meta') else ''
        return (f'<div class="card"><h3>{esc(b["title"])}</h3>{meta}<table><tr><th>칸</th><th>내용</th><th>근거 문장</th></tr>{rows}</table></div>')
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
            widths = [min(28, max([width(c)] + [width(r[i]) for r in b['rows']])) for i, c in enumerate(b['columns'])]
            for row in [b['columns']] + b['rows']:
                out.append('  ' + ' | '.join(pad(str(v)[:40], w) for v, w in zip(row, widths)))
            if b.get('note'):
                out.append(f'  ({b["note"]})')
        elif kind == 'card':
            out.append(f'- {b["title"]}' + (f' ({b["meta"]})' if b.get('meta') else ''))
            out += [f'    {slot}: {text}' for slot, text, _ in b['rows']]
        elif kind == 'bars':
            out.append(f'- {b["title"]}')
            for item in b['items']:
                tail = '' if not item.get('flags') else ' [' + ', '.join(item['flags']) + ']'
                out.append(f'    {item["name"]}: {won(sum(item["values"]))}' + tail)
    return out
