"""결과 화면(output/result.html)과 터미널 글 — 명령이 돌려준 것을 그대로 그린다. 미리 만들어 둔 코드 — 고치지 않는다."""
import html

TONE = {'ok': ('#0f5132', '#d1e7dd'), 'stop': ('#842029', '#f8d7da'), 'info': ('#084298', '#cfe2ff')}
CSS = '''
body{font-family:"Malgun Gothic","Apple SD Gothic Neo",sans-serif;font-size:17px;line-height:1.55;color:#1b1f24;background:#f6f7f9;margin:0}
main{max-width:1120px;margin:0 auto;padding:24px 28px 60px}
h1{font-size:24px;margin:0 0 4px} .sub{color:#555;margin:0 0 18px}
h2{font-size:20px;margin:28px 0 10px}
.lead{border-radius:10px;padding:14px 18px;font-size:20px;font-weight:700;margin:8px 0 6px}
.lead p{font-size:16px;font-weight:400;margin:6px 0 0}
.card{background:#fff;border:1px solid #d0d7de;border-radius:10px;padding:12px 16px;margin:10px 0}
.card.stop{border-left:6px solid #c0392b} .card.note{border-left:6px solid #8c959f}
.card b.k{display:block;font-size:18px;margin-bottom:4px}
.card ul{margin:6px 0 0;padding-left:20px} .card li{margin:2px 0;font-family:Consolas,"D2Coding",monospace;font-size:15px}
table{border-collapse:collapse;background:#fff;margin:6px 0;font-size:15px;width:100%}
th,td{border:1px solid #d0d7de;padding:5px 9px;text-align:left;vertical-align:top} th{background:#eef1f4}
.note{color:#555;font-size:14.5px;margin:4px 0 0}
.chain{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin:8px 0}
.chain .cls{background:#eef4ff;border:2px solid #2f5ea8;border-radius:8px;padding:4px 10px;font-weight:700}
.chain .cls small{display:block;font-weight:400;font-size:13px;color:#333}
.chain .rel{color:#3b4a5a;font-size:14px;white-space:nowrap}
.pairs td{font-size:16px} .pairs td.none{background:#fafbfc;color:#888}
details{background:#fff;border:1px solid #d0d7de;border-radius:10px;padding:8px 14px;margin:18px 0}
summary{cursor:pointer;font-weight:700;font-size:17px}
svg text{font-family:"Malgun Gothic",sans-serif}
'''


def esc(text):
    return html.escape(str(text))


def page(title, sub, blocks):
    body = ''.join(draw(b) for b in blocks)
    return (f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>{esc(title)}</title><style>{CSS}</style></head>'
            f'<body><main><h1>{esc(title)}</h1><p class="sub">{esc(sub)}</p>{body}</main></body></html>\n')


def items(problem):
    out = [f'<li>{esc(p)}</li>' for p in problem.places[:3]]
    if problem.total > 3:
        out.append(f'<li>… 모두 {problem.total}곳</li>')
    return '<ul>' + ''.join(out) + '</ul>' if out else ''


def table(title, header, rows, note=''):
    head = ''.join(f'<th>{esc(h)}</th>' for h in header)
    body = ''.join('<tr>' + ''.join(f'<td>{esc(c)}</td>' for c in row) + '</tr>' for row in rows)
    return (f'<h2>{esc(title)}</h2>' if title else '') + f'<table><tr>{head}</tr>{body}</table>' + (f'<p class="note">{esc(note)}</p>' if note else '')


def draw(b):
    kind = b['kind']
    if kind == 'lead':
        fg, bg = TONE[b['tone']]
        return f'<div class="lead" style="color:{fg};background:{bg}">{esc(b["text"])}' + (f'<p>{esc(b["detail"])}</p>' if b.get('detail') else '') + '</div>'
    if kind in ('problems', 'notes'):
        cls = 'stop' if kind == 'problems' else 'note'
        title = f'<h2>{esc(b["title"])}</h2>' if b.get('title') else ''
        return title + ''.join(f'<div class="card {cls}"><b class="k">{esc(p.kind)}</b>{esc(p.text)}{items(p)}</div>' for p in b['items'])
    if kind == 'table':
        return table(b['title'], b['header'], b['rows'], b.get('note', ''))
    if kind == 'text':
        return f'<p>{esc(b["text"])}</p>'
    if kind == 'schema':
        return f'<h2>{esc(b["title"])}</h2>' + schema_svg(b['schema'])
    if kind == 'path':
        return path_html(b)
    if kind == 'fold':
        return f'<details><summary>{esc(b["title"])}</summary>' + ''.join(table(t, h, r) for t, h, r in b['tables']) + '</details>'
    return ''


def path_html(b):
    out = f'<h2>질문 {esc(b["number"])}' + (f' — {esc(b["text"])}' if b['text'] else '') + '</h2>'
    if b['chain']:
        parts = []
        for step, cls, marks in b['chain']:
            if step:
                name, forward = step
                parts.append(f'<span class="rel">{"—" if forward else "←"} {esc(name)} {"→" if forward else "—"}</span>')
            parts.append(f'<span class="cls">{esc(cls)}' + ''.join(f'<small>{esc(m)}</small>' for m in marks) + '</span>')
        out += '<div class="chain">' + ''.join(parts) + '</div>'
    if b['problems']:
        out += '<div class="card stop"><b class="k">이 질문은 스키마에서 따라갈 수 없어요</b><ul>' + ''.join(f'<li>{esc(p)}</li>' for p in b['problems']) + '</ul></div>'
    if b['show']:
        for value, first, total in b['expected'] or [(None, [], 0)]:
            size = max(len(first), len(b['show']))
            rows = ''.join('<tr>' + (f'<td>{esc(first[i])}</td>' if i < len(first) else '<td class="none">—</td>')
                           + (f'<td>{esc(b["show"][i])}</td>' if i < len(b['show']) else '<td class="none">—</td>') + '</tr>' for i in range(size))
            left = f'기대 답 — 물을 값 {value}의 첫 줄(모두 {total}줄)' if value is not None else '기대 답을 아직 적지 않았어요'
            out += f'<table class="pairs"><tr><th>{esc(left)}</th><th>이 길에서 볼 것</th></tr>{rows}</table>'
    return out


def schema_svg(schema):
    """클래스는 상자(이름 · 식별자 · 속성), 관계는 화살표(이름 · 카디널리티). 첫 클래스에서 관계를 따라 몇 걸음인지로 칸을 나눠 왼쪽에서 오른쪽으로 놓는다."""
    names = [c.name for c in schema.classes]
    if not names:
        return ''
    level = {names[0]: 0}
    queue = [names[0]]
    while queue:
        here = queue.pop(0)
        for r in schema.relations:
            for a, b in ((r.start.name, r.end.name), (r.end.name, r.start.name)):
                if a == here and b not in level:
                    level[b] = level[here] + 1
                    queue.append(b)
    for n in names:
        if n not in level:
            level[n] = max(level.values()) + 1
    columns = {}
    for n in names:
        columns.setdefault(level[n], []).append(n)
    by_name = {c.name: c for c in schema.classes}
    w, gx, gy, line = 230, 150, 40, 21
    height_of = {n: 58 + line * len(by_name[n].props) for n in names}
    pos = {}
    for lv, col in columns.items():
        y = 30
        for n in col:
            pos[n] = (30 + lv * (w + gx), y)
            y += height_of[n] + gy
    width = 60 + (max(columns) + 1) * (w + gx) - gx
    height = 30 + max(sum(height_of[n] + gy for n in col) for col in columns.values())
    out = [f'<svg viewBox="0 0 {width} {height}" width="{width}" height="{height}" style="max-width:100%;background:#fff;border:1px solid #d0d7de;border-radius:10px">',
           '<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#3b4a5a"/></marker></defs>']
    for r in schema.relations:
        (x1, y1), (x2, y2) = pos[r.start.name], pos[r.end.name]
        h1, h2 = height_of[r.start.name], height_of[r.end.name]
        ax, ay, bx, by = x1 + w / 2, y1 + h1 / 2, x2 + w / 2, y2 + h2 / 2
        if abs(bx - ax) >= abs(by - ay):
            ax, bx = (x1 + w, x2) if bx > ax else (x1, x2 + w)
        else:
            ay, by = (y1 + h1, y2) if by > ay else (y1, y2 + h2)
        mx, my = (ax + bx) / 2, (ay + by) / 2 - 8
        out.append(f'<line x1="{ax}" y1="{ay}" x2="{bx}" y2="{by}" stroke="#3b4a5a" stroke-width="2" marker-end="url(#arr)"/>')
        for i, (text, size, weight) in enumerate([(r.name, 14, 700), (':'.join(r.cardinality), 13, 400)]):
            out.append(f'<text x="{mx}" y="{my + i * 17}" text-anchor="middle" font-size="{size}" font-weight="{weight}" fill="#1b1f24" '
                       f'style="paint-order:stroke;stroke:#fff;stroke-width:5px">{esc(text)}</text>')
    for c in schema.classes:
        x, y = pos[c.name]
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{height_of[c.name]}" rx="10" fill="#eef4ff" stroke="#2f5ea8" stroke-width="2"/>')
        out.append(f'<text x="{x + w / 2}" y="{y + 25}" text-anchor="middle" font-size="18" font-weight="700" fill="#1b1f24">{esc(c.name)}</text>')
        out.append(f'<text x="{x + w / 2}" y="{y + 45}" text-anchor="middle" font-size="13" fill="#444">식별자: {esc(short(c.identifier, 24))}</text>')
        for i, p in enumerate(c.props):
            out.append(f'<text x="{x + 14}" y="{y + 68 + i * line}" font-size="14" fill="#1b1f24">{esc(p.name)} · {esc(p.kind)}{" · 필수" if p.required else ""}</text>')
    out.append('</svg>')
    return ''.join(out)


def short(text, size):
    text = str(text)
    return text if len(text) <= size else text[:size - 1] + '…'


# ───────────── 터미널 ─────────────
def lines(blocks):
    out = []
    for b in blocks:
        kind = b['kind']
        if kind == 'lead':
            out += [b['text']] + ([b['detail']] if b.get('detail') else [])
        elif kind in ('problems', 'notes'):
            if b.get('title'):
                out.append(f'[{b["title"]}]')
            for p in b['items']:
                out += p.lines()
        elif kind == 'table':
            out.append(f'[{b["title"]}] ' + ' │ '.join(b['header']))
            out += ['    ' + ' │ '.join(str(c) for c in row) for row in b['rows']]
        elif kind == 'text':
            out.append(b['text'])
        elif kind == 'schema':
            s = b['schema']
            out.append(f'[{b["title"]}]')
            for c in s.classes:
                props = ', '.join(f'{p.name}({p.kind}{"·필수" if p.required else ""})' for p in c.props)
                out.append(f'    {c.name} — 식별자: {c.identifier} · 속성: {props or "없음"}')
            out += [f'    {r.start.name} -{r.name}→ {r.end.name} ({":".join(r.cardinality)})' for r in s.relations]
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
                    out.append(f'    기대 답(물을 값 {value}, 모두 {total}줄)의 첫 줄: ' + ' | '.join(first))
    return out

