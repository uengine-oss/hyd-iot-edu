"""결과 화면(output/result.html)과 터미널 글 — 명령이 돌려준 블록을 그대로 그린다. 미리 만들어 둔 코드 — 고치지 않는다.
모양(글꼴 · 색 · 표 · 꼬리표)은 app/ui/theme.py(모든 랩이 함께 쓰는 한 벌)다.

블록 종류: lead(한 줄 요약 — sub는 글 하나나 줄마다 하나씩인 목록) · problems(자리와 까닭 목록 — tone이 stop이면 넣을 수 없는 곳,
info면 알아 둘 곳) · table(표 — narrow면 칸 수만큼만 넓게) · fold(접어 둔 글 — 청크 글) · question(질문 하나 — 번호 · 질문 글과 그 아래 블록들을 한 묶음으로).
표의 칸은 글 그대로이거나 {'verdict': 판정 글}(판정마다 색 꼬리표) · {'same': 참 거짓}(지난 것과 같은지 — 다를 때만 눈에 띄게) · {'quiet': 글}(흐리게) ·
{'lines': [글 …]}(한 칸에 여러 줄) · {'delta': 수}(늘거나 준 수) · {'diff': (지난 글, 새 글), 'side': 'old' · 'new'}(바뀐 말만 표시 — 나란히 견줄 때는 'left' · 'right', 두 쪽을 같은 색으로) ·
{'evidence': [(근거 문장, 원문에 있나 참 · 거짓)]}(근거 문장 — 원문에 없는 문장에만 빨간 꼬리표, 있는 문장은 꼬리표 없이)이다.
질문 묶음(question) 안의 표는 긴 글을 읽기 좋게 나눈다: 「 / 」로 여럿을 이은 칸(조치 일곱 개를 한 칸에 적은 답안지)은 하나씩 줄을 나누고 이름을 굵게, 이음 표시 없이 아주 긴 글은 첫 문장만 보이고 접는다.
"""
import difflib
import html
import re
import unicodedata

from app.ui.theme import CSS, HEAD, TONE

VERDICT_TAG = {'채택': 'ok', '수정': 'warn', '제외': 'bad', '보류': 'info', '원문에 있음': 'ok', '원문에 없음': 'bad', '품번': 'ok', '이름': 'ok', '새로': 'warn', '남김': 'info',
               '넣음': 'ok', '바뀜': 'warn', '빠짐': 'bad', '사용 중': 'ok', '폐기': 'bad'}
QUIET = 'color:var(--muted)'
DEL = 'background:var(--bad-soft);color:var(--bad);text-decoration:line-through;border-radius:4px;padding:0 2px'
BOTH = 'background:var(--warn-soft);color:inherit;font-weight:650;border-radius:4px;padding:0 2px'      # 나란히 견줄 때 — 어느 쪽이 맞는지 정하지 않고 다른 말만 칠한다
INS = 'background:var(--ok-soft);color:var(--ok);text-decoration:none;font-weight:650;border-radius:4px;padding:0 2px'
LISTED, FOLDED = 60, 300      # 「 / 」로 여럿을 이은 글이 LISTED자를 넘으면 줄을 나누고, 이음 표시 없는 글이 FOLDED자를 넘으면 접는다
TERMINAL = 118      # 터미널 표 한 줄의 너비(한글 한 글자는 2) — 넘으면 넓은 칸부터 줄이고 줄인 칸 끝에 「…」


def esc(text):
    return html.escape(str(text))


def page(title, sub, blocks):
    body = ''.join(draw(b) for b in blocks)
    return (f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>{esc(title)}</title>{HEAD}<style>{CSS}</style></head>'
            f'<body><main><h1>{esc(title)}</h1><p class="sub">{esc(sub)}</p>{body}</main></body></html>')


def subs(b):
    """lead의 덧붙임 — 줄마다 하나(글 하나면 한 줄)."""
    value = b.get('sub') or []
    return [value] if isinstance(value, str) else [v for v in value if v]


def tokens(text):
    """견줄 낱말 — 띄어쓰기와 괄호 · 쉼표 · 가운뎃점에서 끊는다(「오염(먼지 · 유막…)」과 「오염」의 같은 낱말이 다르게 칠해지지 않게)."""
    return re.findall(r'\s+|[(),·]|[^\s(),·]+', str(text))


def changes(old, new):
    """두 글을 낱말로 견준 [(같음 · 다름, 지난 토막, 새 토막)]."""
    a, b = tokens(old), tokens(new)
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        out.append((op == 'equal', ''.join(a[i1:i2]), ''.join(b[j1:j2])))
    return out


def marked(old, new, side):
    """바뀐 말만 표시한 글(HTML) — 지난 글은 빠진 말에 줄을 긋고, 새 글은 더한 말을 칠한다."""
    out = []
    for same, a, b in changes(old, new):
        text = a if side in ('old', 'left') else b
        if same or not text.strip():
            out.append(esc(text))
        elif side in ('left', 'right'):
            out.append(f'<span style="{BOTH}">{esc(text)}</span>')
        else:
            out.append(f'<del style="{DEL}">{esc(text)}</del>' if side == 'old' else f'<ins style="{INS}">{esc(text)}</ins>')
    return ''.join(out)


def excerpt(old, new, side):
    """터미널에 보일 바뀐 곳 — 첫 바뀐 말 조금 앞부터, 바뀐 말은 [ ]로 묶는다(잘려도 바뀐 곳이 보이게)."""
    parts, first = [], None
    for same, a, b in changes(old, new):
        text = a if side in ('old', 'left') else b
        if not same and text.strip():
            first = len(parts) if first is None else first
            text = f'[{text.strip()}]'
        parts.append(text)
    if first is None:
        return ''.join(parts)
    before = ''.join(parts[:first]).split()
    head = ('… ' if len(before) > 2 else '') + ' '.join(before[-2:])
    return (head + ' ' + ''.join(parts[first:]).strip()).strip()


def text_of(cell):
    """표 칸의 글 — 꾸밈 없이(터미널)."""
    if not isinstance(cell, dict):
        return str(cell)
    if 'verdict' in cell:
        return str(cell['verdict'])
    if 'same' in cell:
        return '같음' if cell['same'] else '다름'
    if 'quiet' in cell:
        return str(cell['quiet'])
    if 'lines' in cell:
        return ' / '.join(map(str, cell['lines']))
    if 'delta' in cell:
        return f'{cell["delta"]:+,}' if cell['delta'] else '—'
    if 'diff' in cell:
        return excerpt(*cell['diff'], cell['side'])
    if 'evidence' in cell:
        return ' / '.join(('[원문에 없음] ' if ok is False else '') + str(text) for text, ok in cell['evidence']) or '—'
    raise ValueError(f'모르는 칸 꼴: {sorted(cell)}')


def short(text):
    """줄을 바꾸면 읽기 어려운 칸 — 짧은 글, 띄어 쓰지 않은 번호 · 이름(SOP-COOL-11:완료_확인_기준:1 · HM-8)."""
    text = str(text)
    return len(text) <= 16 or (len(text) <= 40 and not re.search(r'\s', text))


def listed(text):
    """「 / 」로 여럿을 이어 적은 긴 글 → [(이름, 글)], 나눌 글이 아니면 []. 「이름 — 글」이면 이름을 떼고, 이름이 맨 앞 하나뿐이면(조치 하나의 단계들) 그 아래에 단계를 줄마다 둔다."""
    items = [p.strip() for p in str(text).split(' / ') if p.strip()]
    if len(str(text)) <= LISTED or len(items) < 2:
        return []
    out = []
    for item in items:
        name, _, rest = item.partition(' — ')
        out.append((name, rest) if rest and len(name) <= 40 else ('', item))
    if out[0][0] and not any(name for name, _ in out[1:]):
        out[:1] = [(out[0][0], ''), ('', out[0][1])]
    return out


def long_text(cell):
    return not isinstance(cell, dict) and (bool(listed(cell)) or (len(str(cell)) > FOLDED and '. ' in str(cell)))


def td_long(text):
    """긴 글 칸 — 여럿을 이은 글은 하나씩, 이음 표시가 없으면 첫 문장만 보이고 나머지는 접는다."""
    if listed(text):
        return '<td>' + ''.join('<div style="margin:0 0 6px;min-width:11em">' + (f'<b>{esc(name)}</b>' if name else '') + ('<br>' if name and rest else '') + f'{esc(rest)}</div>'
                                for name, rest in listed(text)) + '</td>'
    first, _, rest = str(text).partition('. ')
    return (f'<td><details style="border:0;padding:0;margin:0;background:none"><summary style="padding:0;font:inherit;color:inherit">{esc(first)}. <span style="{QUIET}">… 이어 보기</span></summary>'
            f'{esc(rest)}</details></td>')


def td(cell, roomy=False):
    if not isinstance(cell, dict):
        text = str(cell)
        if roomy and long_text(text):
            return td_long(text)
        if short(text):
            return f'<td style="white-space:nowrap">{esc(text)}</td>'
        if roomy and len(text) <= 30:      # 긴 칸 옆에서 출처 같은 짧은 글이 한 낱말씩 세로로 접히지 않게
            return f'<td><div style="min-width:9em">{esc(text)}</div></td>'
        return f'<td><div style="min-width:11em">{esc(text)}</div></td>' if len(text) > 30 else f'<td>{esc(text)}</td>'
    if 'verdict' in cell:
        word = str(cell['verdict'])
        tag = next((t for v, t in VERDICT_TAG.items() if word.startswith(v)), '')
        return f'<td><span class="tag {tag}">{esc(word)}</span></td>' if tag else f'<td style="{QUIET};white-space:nowrap">{esc(word)}</td>'
    if 'same' in cell:
        return f'<td style="{QUIET};white-space:nowrap">같음</td>' if cell['same'] else '<td><span class="miss">다름</span></td>'
    if 'quiet' in cell:
        return f'<td style="{QUIET}">{esc(cell["quiet"])}</td>'
    if 'lines' in cell:
        return '<td>' + ''.join(f'<div style="margin:0 0 6px;min-width:11em">{esc(x)}</div>' for x in cell['lines']) + '</td>'
    if 'delta' in cell:
        n = cell['delta']
        return f'<td><span class="{"match" if n > 0 else "miss"}">{n:+,}</span></td>' if n else f'<td style="{QUIET}">—</td>'
    if 'diff' in cell:
        return f'<td><div style="min-width:11em">{marked(*cell["diff"], cell["side"])}</div></td>'
    if 'evidence' in cell:
        if not cell['evidence']:
            return f'<td style="{QUIET}">—</td>'
        return '<td>' + ''.join(f'<div style="margin:0 0 6px;min-width:11em">' + ('<span class="tag bad">원문에 없음</span> ' if ok is False else '')
                                + f'{esc(text)}</div>' for text, ok in cell['evidence']) + '</td>'
    raise ValueError(f'모르는 칸 꼴: {sorted(cell)}')


def draw(b, answers=False):
    kind = b['kind']
    if kind == 'lead':
        fg, bg = TONE[b.get('tone', 'info')]
        return f'<div class="lead" style="color:{fg};background:{bg}">{esc(b["text"])}{"".join(f"<p>{esc(s)}</p>" for s in subs(b))}</div>'
    if kind == 'problems':
        items = ''.join(f'<li><b>{esc(at)}</b> — {esc(what)}</li>' if what else f'<li><b>{esc(at)}</b></li>' for at, what in b['items'])
        return f'<div class="card {"stop" if b.get("tone", "stop") == "stop" else "info"}"><h3>{esc(b["title"])}</h3><ul>{items}</ul></div>'
    if kind == 'table':
        head = ''.join(f'<th>{esc(c)}</th>' for c in b['columns'])
        roomy = answers and any(long_text(v) for row in b['rows'] for v in row)
        rows = ''.join('<tr>' + ''.join(td(v, roomy) for v in row) + '</tr>' for row in b['rows'])
        title = f'<h3>{esc(b["title"])}</h3>' if b.get('title') else ''
        note = f'<p class="note">{esc(b["note"])}</p>' if b.get('note') else ''
        size = ' style="width:auto;min-width:min(100%,520px)"' if b.get('narrow') else ''
        return f'<div class="card">{title}<table{size}><tr>{head}</tr>{rows}</table>{note}</div>'
    if kind == 'fold':
        return f'<details class="card"><summary><b>{esc(b["title"])}</b></summary><pre style="white-space:pre-wrap;font:inherit">{esc(b["text"])}</pre></details>'
    if kind == 'question':
        return (f'<section class="card q"><h3><span class="no">{esc(b["label"])}</span><span>{esc(b["text"])}</span></h3>'
                + ''.join(draw(x, answers=True) for x in b['blocks']) + '</section>')
    raise ValueError(f'모르는 블록 종류: {kind}')


def width(text):
    return sum(2 if unicodedata.east_asian_width(ch) in 'WF' else 1 for ch in str(text))


def cut(text, n):
    """터미널 칸 너비 n에 맞춘 글 — 넘으면 줄이고 끝에 「…」."""
    text = ' '.join(str(text).split())
    if width(text) <= n:
        return text + ' ' * (n - width(text))
    out, used = '', 0
    for ch in text:
        if used + width(ch) > n - 1:
            break
        out, used = out + ch, used + width(ch)
    return out + '…' + ' ' * (n - 1 - used)


def widths(columns, rows):
    """칸마다 너비 — 한 줄이 TERMINAL을 넘으면 글 칸 가운데 가장 넓은 칸부터 한 글자씩 줄인다. 번호 · 이름 · 꼬리표만 든 칸(줄 이름 같은)은
    잘리면 어느 줄인지 못 알아보므로 줄이지 않고, 글 칸도 머리 글자보다는 줄이지 않는다."""
    out = [min(48, max([width(c)] + [width(' '.join(str(r[i]).split())) for r in rows])) for i, c in enumerate(columns)]
    floor = [w if all(short(r[i]) for r in rows) else max(4, width(c)) for i, (c, w) in enumerate(zip(columns, out))]
    while sum(out) + 3 * (len(out) - 1) > TERMINAL:
        wide = max((w - f, i) for i, (w, f) in enumerate(zip(out, floor)))
        if wide[0] <= 0:
            break
        out[wide[1]] -= 1
    return out


def lines(blocks):
    """터미널에 찍을 글 — 결과 화면과 같은 내용을 줄여서."""
    out = []
    folds = [b for b in blocks if b['kind'] == 'fold']
    for b in blocks:
        kind = b['kind']
        if kind == 'lead':
            out += [f'■ {b["text"]}'] + [f'  {s}' for s in subs(b)]
        elif kind == 'problems':
            out += [f'{"!" if b.get("tone", "stop") == "stop" else "·"} {b["title"]}'] + [f'  - {at}' + (f' — {what}' if what else '') for at, what in b['items']]
        elif kind == 'table':
            if b.get('title'):
                out.append(f'- {b["title"]}')
            shown = [[text_of(v) for v in row] for row in b['rows']]
            size = widths(b['columns'], shown)
            for row in [b['columns']] + shown:
                out.append(('  ' + ' | '.join(cut(v, w) for v, w in zip(row, size))).rstrip())
            if b.get('note'):
                out.append(f'  ({b["note"]})')
        elif kind == 'question':
            out += [f'◆ {b["label"]} — {b["text"]}'] + ['  ' + line for line in lines(b['blocks'])]
        elif kind == 'fold' and b is folds[0]:
            if len(folds) == 1:
                out.append(f'- {b["title"]} — 결과 화면에서 펼쳐 봅니다')
            else:
                names = {f['title'].rsplit(' — ', 1)[-1] for f in folds}
                out.append(f'- {names.pop() if len(names) == 1 else "접어 둔 글"} {len(folds)}개는 결과 화면에서 펼쳐 봅니다')
    return out
