"""결과 화면(output/result.html)과 터미널 글 — 명령이 돌려준 것을 그대로 그린다. 미리 만들어 둔 코드 — 고치지 않는다."""
import html
import unicodedata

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
.pairs{table-layout:fixed} .pairs th{font-size:15px} .pairs td{font-size:16px;width:50%} .pairs td.none{background:#fafbfc}
.chain{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin:8px 0}
.chain .cls{background:#eef4ff;border:2px solid #2f5ea8;border-radius:8px;padding:4px 10px;font-weight:700}
.chain .cls small{display:block;font-weight:400;font-size:13px;color:#333}
.chain .rel{color:#3b4a5a;font-size:14px;white-space:nowrap}
.want{font-size:15px;color:#333;margin:2px 0 8px}
.ex{display:grid;grid-template-columns:minmax(0,3fr) auto minmax(0,2fr);gap:10px;align-items:center;margin:8px 0 14px}
.ex > div{overflow-x:auto} .ex b{font-size:15px} .ex .arrow{font-size:22px;color:#555} .ex table{margin:2px 0}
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
        head = ''.join(f'<th>{esc(h)}</th>' for h in b['header'])
        rows = ''.join('<tr>' + ''.join(f'<td>{esc(c)}</td>' for c in row) + '</tr>' for row in b['rows'])
        return f'<h2>{esc(b["title"])}</h2><table><tr>{head}</tr>{rows}</table>' + (f'<p class="note">{esc(b["note"])}</p>' if b.get('note') else '')
    if kind == 'text':
        return f'<p>{esc(b["text"])}</p>'
    if kind == 'schema':
        notes = ''.join(f'<p class="note">{esc(n)}</p>' for n in b.get('notes', []))
        return f'<h2>{esc(b["title"])}</h2>' + schema_svg(b['schema'], b['graph']) + notes
    if kind == 'examples':
        out = f'<h2>{esc(b["title"])}</h2>'
        for e in b['items']:
            raw = row_table(e['raw'])
            inst = row_table([('식별자', e['id'])] + e['props'])
            out += (f'<div class="ex"><div><b>원자료 {esc(e["source"])}</b>{raw}</div><div class="arrow">→</div>'
                    f'<div><b>{esc(e["cls"])} 인스턴스 하나</b>{inst}</div></div>')
        return out
    if kind == 'question':
        out = f'<h2>질문 {esc(b["number"])}' + (f' — {esc(b["text"])}' if b['text'] else '') + '</h2>'
        if b['chain']:
            parts = []
            for step, cls, marks in b['chain']:
                if step:
                    name, forward = step
                    parts.append(f'<span class="rel">{"—" if forward else "←"} {esc(name)} {"→" if forward else "—"}</span>')
                parts.append(f'<span class="cls">{esc(cls)}' + ''.join(f'<small>{esc(m)}</small>' for m in marks) + '</span>')
            out += '<div class="chain">' + ''.join(parts) + '</div>'
            out += f'<p class="want">볼 것: {esc(b["path"].split("볼 것: ")[-1])}</p>'
        if b['problems']:
            out += '<div class="card stop"><b class="k">이 질문은 묻지 못했어요</b><ul>' + ''.join(f'<li>{esc(p)}</li>' for p in b['problems']) + '</ul></div>'
        for pair in b['pairs']:
            n_exp, n_res = pair['counts']
            left = f'기대 답 — {n_exp}줄' if pair['written'] else '기대 답을 아직 적지 않았어요'
            rows = ''.join('<tr>' + ''.join(f'<td class="none"></td>' if not x else f'<td>{esc(x)}</td>' for x in row) + '</tr>' for row in pair['rows'])
            out += (f'<p><b>물을 값 {esc(pair["value"])}</b></p><table class="pairs"><tr><th>{esc(left)}</th>'
                    f'<th>내 스키마로 꺼낸 답 — {n_res}줄 ({esc(pair["columns"])})</th></tr>{rows}</table>')
        return out
    return ''


def row_table(pairs):
    """(칸, 값) 짝들을 머리 줄 하나 · 값 줄 하나의 표로."""
    head = ''.join(f'<th>{esc(k)}</th>' for k, _ in pairs)
    body = ''.join(f'<td>{esc(v)}</td>' for _, v in pairs)
    return f'<table><tr>{head}</tr><tr>{body}</tr></table>'


def schema_svg(schema, graph):
    """클래스는 상자, 관계는 화살표. 첫 클래스에서 관계를 따라 몇 걸음인지로 칸을 나눠 왼쪽에서 오른쪽으로 놓는다."""
    names = [c.name for c in schema.classes]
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
    w, h, gx, gy = 210, 92 if graph else 70, 250, 56
    pos = {n: (30 + lv * (w + gx), 30 + i * (h + gy)) for lv, col in columns.items() for i, n in enumerate(col)}
    width = 60 + (max(columns) + 1) * (w + gx) - gx
    height = 60 + max(len(c) for c in columns.values()) * (h + gy) - gy
    out = [f'<svg viewBox="0 0 {width} {height}" width="{width}" height="{height}" style="max-width:100%;background:#fff;border:1px solid #d0d7de;border-radius:10px">',
           '<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#3b4a5a"/></marker></defs>']
    for r in schema.relations:
        (x1, y1), (x2, y2) = pos[r.start.name], pos[r.end.name]
        ax, ay, bx, by = x1 + w / 2, y1 + h / 2, x2 + w / 2, y2 + h / 2
        if abs(bx - ax) >= abs(by - ay):
            ax, bx = (x1 + w, x2) if bx > ax else (x1, x2 + w)
        else:
            ay, by = (y1 + h, y2) if by > ay else (y1, y2 + h)
        card = ':'.join(r.cardinality) if r.cardinality else ''
        label = [(r.name, 14, 700)]
        if graph:
            label += [(' · '.join(x for x in (card, f'연결 {len(graph.links[r.name])}개') if x), 13, 400),
                      (f'← {r.table.name} {graph.link_rows[r.name]}줄', 12, 400)]
        elif card:
            label.append((card, 13, 400))
        mx, my = (ax + bx) / 2, (ay + by) / 2 - 8 * (len(label) - 1)
        out.append(f'<line x1="{ax}" y1="{ay}" x2="{bx}" y2="{by}" stroke="#3b4a5a" stroke-width="2" marker-end="url(#arr)"/>')
        for i, (text, size, weight) in enumerate(label):
            out.append(f'<text x="{mx}" y="{my + i * 17}" text-anchor="middle" font-size="{size}" font-weight="{weight}" fill="#1b1f24" '
                       f'style="paint-order:stroke;stroke:#fff;stroke-width:5px">{esc(text)}</text>')
    for c in schema.classes:
        x, y = pos[c.name]
        lines = [(f'{c.name} · {len(graph.instances[c.name])}개' if graph else c.name, 18, 700, '#1b1f24')]
        if graph:
            lines.append((f'← {c.table.name} {graph.rows[c.name]}줄', 13, 400, '#444'))
        lines.append((f'식별자: {" · ".join(c.id_columns)}', 13, 400, '#444'))
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="#eef4ff" stroke="#2f5ea8" stroke-width="2"/>')
        for i, (text, size, weight, color) in enumerate(lines):
            out.append(f'<text x="{x + w / 2}" y="{y + 28 + i * 23}" text-anchor="middle" font-size="{size}" font-weight="{weight}" fill="{color}">{esc(text)}</text>')
    out.append('</svg>')
    return ''.join(out)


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
            s, g = b['schema'], b['graph']
            out.append(f'[{b["title"]}]')
            out += [f'    {c.name}' + (f' {len(g.instances[c.name])}개 ← {c.table.name} {g.rows[c.name]}줄' if g else '') + f' (식별자: {" · ".join(c.id_columns)})' for c in s.classes]
            out += [f'    {r.start.name} -{r.name}→ {r.end.name}' + (f' ({":".join(r.cardinality)})' if r.cardinality else '')
                    + (f' {len(g.links[r.name])}개 ← {r.table.name} {g.link_rows[r.name]}줄' if g else '') for r in s.relations]
            out += [f'    · {n}' for n in b.get('notes', [])]
        elif kind == 'examples':
            out.append(f'[{b["title"]}]')
            for e in b['items']:
                out.append(f'    {e["source"]} → {e["cls"]} {e["id"]}: ' + ', '.join(f'{n}={v}' for n, v in e['props']))
        elif kind == 'question':
            out.append(f'[질문 {b["number"]}]' + (f' {b["text"]}' if b['text'] else ''))
            if b['path']:
                out.append('    ' + b['path'])
            out += [f'    묻지 못했어요: {p}' for p in b['problems']]
            for pair in b['pairs']:
                n_exp, n_res = pair['counts']
                left = f'기대 답 {n_exp}줄' if pair['written'] else '기대 답을 아직 적지 않았어요'
                out.append(f'    물을 값 {pair["value"]} — {left} · 꺼낸 답 {n_res}줄 ({pair["columns"]})')
                size = max([width(x) for x, _ in pair['rows']] + [4])
                out += [f'        {x}{" " * (size - width(x))}  │  {y}' for x, y in pair['rows']]
    return out


def width(text):
    """터미널에 찍힐 너비 — 한글 같은 넓은 글자는 두 칸."""
    return sum(2 if unicodedata.east_asian_width(ch) in 'WF' else 1 for ch in str(text))
