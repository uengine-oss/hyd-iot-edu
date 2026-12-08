"""결과 화면(output/result.html)과 터미널 글 — 명령이 돌려준 것을 그대로 그린다. 미리 만들어 둔 코드 — 고치지 않는다."""
import html
import re

from app.ui.theme import CSS, HEAD, TONE      # 모든 랩이 함께 쓰는 화면 모양(글꼴 · 색 · 표 · 꼬리표)


def esc(text):
    return html.escape(str(text))


def page(title, sub, blocks):
    body = ''.join(draw(b) for b in blocks)
    return (f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>{esc(title)}</title>{HEAD}<style>{CSS}</style></head>'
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
        # 「볼 것」(스키마의 속성)과 맞는 답 첫 줄(학생이 원자료에서 적은 값)은 차례가 서로 정해져 있지 않아 줄끼리 짝짓지 않고 따로 늘어놓는다 —
        # 자리 차례로 짝지어 그리던 판은 「TS1 — Sensor.sensorName」처럼 틀린 짝을 보였다(2회차 v116 시험). 짝은 학생이 둘을 견줘 찾는다.
        rows = [('이 길에서 볼 것', ' · '.join(b['show']), '')]
        rows += [(f'맞는 답 — {value} (모두 {total}줄 가운데 첫 줄)', ' · '.join(first), '') for value, first, total in b['expected']]
        if not b['expected']:
            rows.append(('맞는 답', '아직 적지 않았어요', ' class="none"'))
        out += '<table class="pairs">' + ''.join(f'<tr><th>{esc(k)}</th><td{cls}>{esc(v)}</td></tr>' for k, v, cls in rows) + '</table>'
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
    # 식별자는 자르지 않고 상자 너비 안에서 여러 줄로 접는다 — 24자에서 자르면 두 칸을 짝지은 식별자가 「equipmentCode + compone…」로 잘려
    # 이 화면에서 가장 따져 볼 줄을 그림에서 읽지 못했고(2회차 06-2 윤문), 상자를 식별자 길이만큼 넓히면 수업 모델이 식별자를 긴 문장으로 적은
    # 초안에서 그림이 3천 px 넘게 넓어져 화면에 맞춰 줄면서 모든 글자가 읽지 못할 만큼 작아졌다(v116 실전반 기록으로 다시 그려 봄).
    # 상자 너비는 이름 · 식별자 · 속성 줄에 맞추되 230~360 안에 둔다 — 「equipmentCode + componentName」 같은 짝은 한 줄에 들고, 문장으로 적은 식별자만 접힌다.
    w = min(360, max([230] + [text_width(t, size) + 28 for c in schema.classes
                              for t, size in [(c.name, 18), (f'식별자: {c.identifier}', 13)] + [(prop_text(p), 14) for p in c.props]]))
    gx, gy, line, id_line = 150, 40, 21, 16
    id_lines = {c.name: wrap(f'식별자: {c.identifier}', 13, w - 28) for c in schema.classes}
    height_of = {n: 58 + id_line * (len(id_lines[n]) - 1) + line * len(by_name[n].props) for n in names}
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
        extra = id_line * (len(id_lines[c.name]) - 1)
        for i, part in enumerate(id_lines[c.name]):
            out.append(f'<text x="{x + w / 2}" y="{y + 45 + i * id_line}" text-anchor="middle" font-size="13" fill="#444">{esc(part)}</text>')
        for i, p in enumerate(c.props):
            out.append(f'<text x="{x + 14}" y="{y + 68 + extra + i * line}" font-size="14" fill="#1b1f24">{esc(prop_text(p))}</text>')
    out.append('</svg>')
    return ''.join(out)


def prop_text(p):
    return f'{p.name} · {p.kind}{" · 필수" if p.required else ""}'


def wrap(text, size, width):
    """글을 width(px) 안에 드는 줄들로 접는다 — 빈칸에서 먼저 끊고, 한 낱말이 넘치면 글자 사이에서 끊는다. 글자는 하나도 버리지 않는다."""
    lines, cur = [], ''
    for token in re.split(r'(\s+)', str(text)):
        if text_width(cur + token, size) <= width:
            cur += token
            continue
        if cur.strip():
            lines.append(cur.rstrip())
        cur = token.lstrip()
        while text_width(cur, size) > width:
            cut = max(1, next(i for i in range(len(cur), 0, -1) if text_width(cur[:i], size) <= width or i == 1))
            lines.append(cur[:cut])
            cur = cur[cut:]
    if cur.strip() or not lines:
        lines.append(cur.rstrip())
    return lines


def text_width(text, size):
    """글자 폭 어림(px) — 한글 · 넓은 글자는 글자 크기만큼, 그 밖은 0.62배. 상자를 넉넉히 잡는 데만 쓴다."""
    return int(sum(size if ord(ch) > 0x2E7F else size * 0.62 for ch in str(text)))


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
                    out.append(f'    맞는 답 — {value} (모두 {total}줄 가운데 첫 줄): ' + ' | '.join(first))
    return out

