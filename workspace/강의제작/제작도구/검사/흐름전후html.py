"""언제: 사용자가 확정한 실습 흐름 원고(md)를 고친 뒤, 바뀐 단계만 확정판과 맞대 보여 다시 OK를 받을 때(일하는방식의 흐름 HTML 문단 — OK 뒤 하는 일이 바뀌면 다시 보인다). 글은 바꾸지 않고 모양만 만든다.

    <py> workspace/강의제작/제작도구/검사/흐름전후html.py <옛 판> <새 판> <까닭.md> <나갈.html> [--전체]

- <옛 판> · <새 판>은 파일 경로이거나 `<커밋>:<저장소 안 경로>`(git show로 읽는다).
- 두 판을 `## ` 절과 `### ` 단계로 나눠 맞댄다. 절의 첫 `### ` 앞 글(오늘의 목표 · 표)은 그 절의 「첫머리」 단계로, 맨 위 `## ` 앞 글은 「맨 위」로 본다. 단계 제목 앞의 번호(`9.`)는 떼고 맞대므로, 앞에 단계를 끼워 번호만 밀린 단계는 맨 위 「번호만 바뀐 단계」 한 줄에 모으고 카드로 싣지 않는다. 같은 절 안에서 제목이 바뀐 단계는 같은 자리끼리 짝을 짓는다.
- 바뀐 단계는 카드 하나다. 그대로인 덩이(문단 · 상자 · 결과 한 줄 · 표)는 흐리게 그대로 두어 앞뒤 맥락으로 읽게 하고, 바뀐 덩이만 「확정 판」(지운 말에 줄)과 「고친 판」(더한 말에 칠) 두 칸으로 나란히 둔다. 덩이를 나누거나 합쳐 수가 달라졌거나 절반 넘게 새로 쓴 자리는 낱말 전후가 뒤엉켜 「거의 다 지웠다」로 잘못 읽히므로(부탁 하나를 셋으로 나눈 자리가 그랬다), 줄 · 칠 없이 두 칸에 통째로 나란히 둔다. 새로 생긴 단계는 「새 단계」, 빠진 단계는 「뺀 단계」 카드다.
- <까닭.md>: 첫 줄 `# 페이지 제목`, 그 아래 첫 `### ` 앞 문단은 페이지 머리말, `### <카드 이름>` 아래 문단은 그 카드 머리의 「왜 바꾸나」다. 카드 이름은 `<절 짧은 이름> · <번호 뺀 단계 제목>`(첫머리는 `<절 짧은 이름> · 첫머리`, 절 제목만 바뀐 것은 `<절 짧은 이름> · 절 제목`, 맨 위는 `맨 위`)이고, 절 짧은 이름은 `## N.` 뒤 ` — ` 앞까지다. 바뀐 카드에 까닭이 없거나, 까닭 이름이 바뀐 카드 어디에도 맞지 않으면 둘 다 목록을 들고 멈춘다(빠진 까닭으로 사용자가 왜 바뀌었는지 모르게 하지 않으려고).
- 카드마다 「좋음 · 다시」 단추와 메모 칸, 맨 아래 「의견 모아 복사」를 단다(초안html.py와 같은 부품). 모양은 확인꼴.py 바탕 위에 초안html.py의 부품 모양을 그대로 쓰고, 전후 칸 모양만 더한다.
- `--전체`: 바뀐 단계만 모으지 않고, 새 판 전체를 초안html.py가 그리는 흐름 HTML 꼴 그대로(절마다 카드 하나 · 단추는 절마다) 그리고, 바뀐 단계만 그 자리에서 「바뀜 · 새 단계」 꼬리표 · 「왜 바꾸나」 · 확정 판과 고친 판의 전후를 보인다. 그대로인 덩이는 흐리지 않고 그대로 읽힌다. 확정 판에만 있는 절은 그 자리에 「뺀 절」 카드(까닭 이름 `<절 짧은 이름> · 뺀 절`, 옛 글은 접어 둠)로 둔다. 맨 위에는 까닭 파일의 머리말과 바뀐 곳 목록(누르면 그 단계로 간다)을 둔다. 사용자가 확정한 흐름을 고친 뒤, 흐름을 처음부터 이야기로 다시 읽으면서 바뀐 곳을 그 자리에서 보게 할 때 쓴다.
"""
import argparse
import difflib
import html
import re
import sys
from pathlib import Path

from 확인꼴 import 머리  # noqa: E402 — 확인 HTML 도구가 함께 쓰는 글꼴
from 초안html import CSS as 초안CSS, VOTE, SCRIPT, blocks as 그리기, inline  # noqa: E402 — 흐름 HTML과 같은 부품
from 대본전후html import read_src, two_lines  # noqa: E402 — 전 줄에는 지운 말만, 후 줄에는 더한 말만 칠하는 전후

CSS = 초안CSS + '''
.tag{display:inline-block;font-size:13px;font-weight:700;padding:1px 11px;border-radius:999px;margin-left:10px;vertical-align:3px;background:var(--accent-soft);color:var(--accent-ink);border:1px solid var(--accent-line);letter-spacing:0}
.tag.new{background:var(--ok-soft);color:var(--ok-ink);border-color:var(--ok-line)}
.tag.gone{background:var(--bad-soft);color:var(--bad);border-color:var(--bad-line)}
.why{margin:0 0 20px;padding:13px 18px;background:var(--warn-soft);border:1px solid var(--warn-line);border-radius:var(--radius-s);color:var(--ink2)}
.why b{color:var(--ink)}
.ctx{opacity:.5}
.ctx blockquote,.ctx p.result{box-shadow:none}
.pair{display:grid;gap:10px;margin:14px 0 24px}
.pair>div{border-radius:var(--radius-s);padding:12px 18px 10px;border:1px solid var(--line)}
.pair .was{background:#fdf6f6;border-color:var(--bad-line)}
.pair .now{background:#f3fbf7;border-color:var(--ok-line)}
.pair .lab{display:block;font-size:13px;font-weight:700;color:var(--muted);margin-bottom:2px}
.pair .was .lab{color:var(--bad)} .pair .now .lab{color:var(--ok)}
.pair.whole blockquote{background:var(--card);box-shadow:none;margin:8px 0}
.pair.whole p.result{margin:8px 0}
del{background:#fde3e1;color:var(--bad);text-decoration:line-through;text-decoration-thickness:1px;border-radius:3px}
ins{background:#cff3e0;color:var(--ok-ink);text-decoration:none;border-radius:3px}
.newstep blockquote,.newstep p{border-left-color:var(--ok)}
.gonestep{opacity:.6}
.toc{background:var(--card);border:1px solid var(--line);border-radius:var(--radius);padding:20px 30px;margin:0 0 10px}
.toc li{margin:4px 0}
'''

HEAD = re.compile(r'^(\d+)\.\s+')


def short(sec_title):
    """`## 3. VS Code 1 — …` → `VS Code 1`."""
    return HEAD.sub('', sec_title).split(' — ')[0].strip()


def parse(text, where):
    """판 하나를 [(절 짧은 이름, 절 제목, [단계 …])]로. 단계는 dict(이름, 번호, 제목, 줄, 첫줄)."""
    lines = text.splitlines()
    if not lines or not lines[0].startswith('# '):
        sys.exit(f'{where}:1: 첫 줄이 「# 제목」이 아니다')
    out, cur, step = [], None, None
    top = {'이름': '맨 위', '번호': None, '제목': '맨 위', '줄': [], '첫줄': 2}
    out.append(('맨 위', '맨 위', [top]))
    step = top
    for no, line in enumerate(lines[1:], 2):
        if line.startswith('## '):
            title = line[3:].strip()
            cur = (short(title), title, [])
            out.append(cur)
            step = {'이름': '첫머리', '번호': None, '제목': '첫머리', '줄': [], '첫줄': no + 1}
            cur[2].append(step)
        elif line.startswith('### '):
            if cur is None:
                sys.exit(f'{where}:{no}: 「## 」 절 앞에 단계 제목이 있다')
            raw = line[4:].strip()
            m = HEAD.match(raw)
            step = {'이름': HEAD.sub('', raw), '번호': m.group(1) if m else None, '제목': raw, '줄': [], '첫줄': no + 1}
            cur[2].append(step)
        else:
            step['줄'].append(line.rstrip())
    for _, _, steps in out:   # 글이 없는 첫머리는 버린다(단계만 있는 절)
        if steps and steps[0]['이름'] == '첫머리' and not any(x.strip() for x in steps[0]['줄']):
            steps.pop(0)
    return out


def chunks(lines):
    """빈 줄로 덩이를 나눈다. 덩이는 (줄 목록, 첫 줄 번호 차이)."""
    out, cur, start = [], [], 0
    for k, line in enumerate(lines):
        if line.strip():
            if not cur:
                start = k
            cur.append(line)
        elif cur:
            out.append((cur, start))
            cur = []
    if cur:
        out.append((cur, start))
    return out


def kind(chunk, sec_short):
    first = chunk[0]
    if first.startswith('>'):
        return '물어볼 말' if sec_short.startswith('포털') else '부탁 글'
    if first.startswith('|'):
        return '표'
    if first.startswith('→ '):
        return '결과 줄'
    return '설명'


def plain(chunk):
    """전후를 맞댈 글: 상자 표시 · 굵게 · 코드 표시를 뗀다. 상자 안 문단 나눔은 빈 줄로 둔다."""
    if chunk[0].startswith('>'):
        text = '\n'.join(x[1:].strip() for x in chunk)
        text = re.sub(r'\n{2,}', '\n\n', text).strip()
        text = re.sub(r'(?<!\n)\n(?!\n)', ' ', text)
    else:
        text = ' '.join(x.strip() for x in chunk)
    return text.replace('**', '').replace('`', '')


def table_rows(chunk):
    return [' · '.join(c.strip() for c in r.strip().strip('|').split('|')).replace('**', '') for r in chunk
            if not re.fullmatch(r'\|?(\s*:?-{3,}:?\s*\|)+\s*', r.strip())]


def pair_html(old, new, sec_short):
    k = kind(new if new else old, sec_short)
    if k == '표':   # 표는 바뀐 줄만 전후로
        ro, rn = table_rows(old), table_rows(new)
        rows = []
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ro, rn, autojunk=False).get_opcodes():
            if op == 'equal':
                continue
            a, b = ' '.join(ro[i1:i2]), ' '.join(rn[j1:j2])
            pa, pb = two_lines(a, b)
            rows.append(f'<div class="was"><span class="lab">확정 판 — 표 한 줄</span>{pa}</div>'
                        f'<div class="now"><span class="lab">고친 판 — 표 한 줄</span>{pb}</div>')
        return f'<div class="ctx">{그리기(new, "새 판", 0)}</div><div class="pair">{"".join(rows)}</div>'
    a, b = (plain(old) if old else ''), (plain(new) if new else '')
    pa, pb = two_lines(a, b)
    pa, pb = pa.replace('\n\n', '<br><br>'), pb.replace('\n\n', '<br><br>')
    was = f'<div class="was"><span class="lab">확정 판 — {k}</span>{pa if old else "<i>(없던 덩이)</i>"}</div>'
    now = f'<div class="now"><span class="lab">고친 판 — {k}</span>{pb if new else "<i>(뺀 덩이)</i>"}</div>'
    return f'<div class="pair">{was}{now}</div>'


def step_body(o, n, sec_short, faded=True):
    co, cn = chunks(o['줄']), chunks(n['줄'])
    ko, kn = [plain(c) for c, _ in co], [plain(c) for c, _ in cn]
    parts = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ko, kn, autojunk=False).get_opcodes():
        if op == 'equal':
            for c, _ in cn[j1:j2]:
                parts.append(f'<div class="ctx">{그리기(c, "새 판", 0)}</div>' if faded else 그리기(c, '새 판', 0))
            continue
        olds, news = [c for c, _ in co[i1:i2]], [c for c, _ in cn[j1:j2]]
        alike = len(olds) == len(news) and all(
            difflib.SequenceMatcher(None, plain(a), plain(b), autojunk=False).ratio() >= 0.5 for a, b in zip(olds, news))
        if alike:   # 덩이마다 짝이 있고 절반 넘게 같으면 낱말 전후로
            for a, b in zip(olds, news):
                parts.append(pair_html(a, b, sec_short))
        else:       # 나누거나 합쳤거나 다시 쓴 자리는 줄 · 칠 없이 통째로 나란히(낱말 전후가 뒤엉켜 읽히지 않는다)
            def whole(chunks, side):
                kinds = [kind(c, sec_short) for c in chunks]
                lab = ' · '.join(k + (f' {kinds.count(k)}개' if kinds.count(k) > 1 else '') for k in dict.fromkeys(kinds))
                body = ''.join(그리기(c, side, 0) for c in chunks) if chunks else '<p><i>(없음)</i></p>'
                return lab, body
            la, ba = whole(olds, '옛 판')
            lb, bb = whole(news, '새 판')
            parts.append(f'<div class="pair whole"><div class="was"><span class="lab">확정 판 — {la}</span>{ba}</div>'
                         f'<div class="now"><span class="lab">고친 판 — {lb}</span>{bb}</div></div>')
    return '\n'.join(parts)


def align(old_list, new_list, key):
    """두 목록을 key로 맞대 (옛, 새) 짝 목록으로. 같은 자리의 바뀐 것끼리는 차례대로 짝을 짓는다."""
    out = []
    ka, kb = [key(x) for x in old_list], [key(x) for x in new_list]
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ka, kb, autojunk=False).get_opcodes():
        a, b = old_list[i1:i2], new_list[j1:j2]
        for x in range(max(len(a), len(b))):
            out.append((a[x] if x < len(a) else None, b[x] if x < len(b) else None))
    return out


def read_reasons(path):
    lines = Path(path).read_text(encoding='utf-8').splitlines()
    if not lines or not lines[0].startswith('# '):
        sys.exit(f'{path}:1: 첫 줄이 「# 페이지 제목」이 아니다')
    title, lead, reasons, cur = lines[0][2:].strip(), [], {}, None
    for line in lines[1:]:
        if line.startswith('### '):
            cur = line[4:].strip()
            reasons[cur] = []
        elif cur is None:
            lead.append(line)
        else:
            reasons[cur].append(line)
    return title, lead, {k: ' '.join(x.strip() for x in v if x.strip()) for k, v in reasons.items()}


def check_reasons(names, reasons, where):
    missing = [nm for nm in names if nm not in reasons]
    stray = [k for k in reasons if k not in names]
    if missing or stray:
        msg = []
        if missing:
            msg.append('까닭이 없는 카드:\n  ' + '\n  '.join(missing))
        if stray:
            msg.append('바뀐 카드 어디에도 맞지 않는 까닭 이름:\n  ' + '\n  '.join(stray))
        sys.exit(f'{where}: ' + '\n'.join(msg))


def full(old, new, flow_title, title, lead, reasons, a):
    """새 판 전체를 흐름 HTML 꼴로 그리고, 바뀐 단계만 그 자리에서 전후를 보인다(--전체)."""
    names, renumbered, toc, cards, page_lead = [], [], [], [], ''

    def mark(nm):
        names.append(nm)
        toc.append(nm)
        return f'c{len(toc)}', f'<div class="why"><b>왜 바꾸나</b> — {inline(reasons.get(nm, ""))}</div>'

    for so, sn in align(old, new, lambda x: x[0]):
        if sn is None:      # 뺀 절 — 그 자리에 「뺀 절」 카드로 두고, 확정 판의 글은 접어 둔다(펼쳐 볼 수 있게)
            anchor, why = mark(f'{so[0]} · 뺀 절')
            inner = ''.join(('' if st['이름'] in ('맨 위', '첫머리') else f'<h3>{inline(st["제목"])}</h3>') + 그리기(st['줄'], a.old, st['첫줄'])
                            for st in so[2])
            cards.append((so[1], f'<span class="tag gone" id="{anchor}">뺀 절</span>',
                          f'{why}<details><summary>확정 판에 있던 이 절 펼쳐 보기</summary><div class="gonestep">{inner}</div></details>'))
            continue
        sec, parts, head_tags = sn[0], [], ''
        if so is None:
            head_tags = '<span class="tag new">새 절</span>'
        elif so[1] != sn[1]:
            anchor, why = mark(f'{sec} · 절 제목')
            head_tags = f'<span class="tag" id="{anchor}">제목 바뀜</span>'
            pa, pb = two_lines(so[1], sn[1])
            parts.append(f'{why}<div class="pair"><div class="was"><span class="lab">확정 판 — 절 제목</span>{pa}</div>'
                         f'<div class="now"><span class="lab">고친 판 — 절 제목</span>{pb}</div></div>')
        for o, n in align(so[2] if so else [], sn[2], lambda st: st['이름']):
            if n is None:
                anchor, why = mark(f'{sec} · {o["이름"]}')
                parts.append(f'<h3 id="{anchor}">{inline(o["제목"])}<span class="tag gone">뺀 단계</span></h3>{why}'
                             f'<div class="gonestep">{그리기(o["줄"], a.old, o["첫줄"])}</div>')
                continue
            top, lead_step = n['이름'] == '맨 위', n['이름'] == '첫머리'
            nm = sec if top else f'{sec} · {n["이름"]}'
            same = o is not None and o['줄'] == n['줄'] and o['제목'] == n['제목']
            renum = o is not None and not same and o['줄'] == n['줄'] and o['이름'] == n['이름']
            anchor, why, tag = '', '', ''
            if same or renum:
                body = 그리기(n['줄'], a.new, n['첫줄'])
                if renum:
                    renumbered.append(f'{nm} ({o["번호"]} → {n["번호"]})')
            elif o is None:
                anchor, why = mark(nm)
                tag = '<span class="tag new">새 단계</span>'
                body = f'{why}<div class="newstep">{그리기(n["줄"], a.new, n["첫줄"])}</div>'
            else:
                anchor, why = mark(nm)
                tag = '<span class="tag">바뀜</span>'
                body = why
                if o['이름'] != n['이름']:
                    pa, pb = two_lines(o['제목'], n['제목'])
                    body += (f'<div class="pair"><div class="was"><span class="lab">확정 판 — 제목</span>{pa}</div>'
                             f'<div class="now"><span class="lab">고친 판 — 제목</span>{pb}</div></div>')
                body += step_body(o, n, sec, faded=False)
            idattr = f' id="{anchor}"' if anchor else ''
            if top:
                page_lead = (f'<div{idattr}>{tag}{body}</div>' if anchor else body)
            elif lead_step:
                parts.append(f'<div{idattr}>{tag}{body}</div>' if anchor else body)
            else:
                parts.append(f'<h3{idattr}>{inline(n["제목"])}{tag}</h3>\n{body}')
        if sec == '맨 위':
            continue
        cards.append((sn[1], head_tags, '\n'.join(parts)))

    check_reasons(names, reasons, a.reasons)
    links = ''.join(f'<li><a href="#c{i + 1}">{html.escape(nm)}</a></li>' for i, nm in enumerate(toc))
    extra = (f'<p><b>번호만 바뀐 단계</b>(글은 그대로): {html.escape(" · ".join(renumbered))}</p>' if renumbered else '')
    box = (f'<div class="toc"><p><b>{inline(title)}</b></p>{그리기([x for x in lead], a.reasons, 2)}'
           f'<ol>{links}</ol>{extra}</div>')
    body = '\n'.join(f'<section class="card"><h2>{inline(h)}{t}</h2>\n{inner}\n' + VOTE.format(n=i + 1) + '</section>'
                     for i, (h, t, inner) in enumerate(cards))
    page = (f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>{html.escape(flow_title)}</title>'
            f'{머리}<style>{CSS}</style></head><body>\n<h1>{inline(flow_title)}</h1>\n'
            f'<div class="lead">{page_lead}</div>\n{box}\n{body}\n{SCRIPT}\n</body></html>\n')
    with open(a.out, 'w', encoding='utf-8', newline='') as f:
        f.write(page)
    print(f'만듦 {a.out} — 전체 흐름 · 절 {len(cards)} · 바뀐 곳 {len(toc)} · 번호만 {len(renumbered)}')
    for nm in names:
        print('  ', nm)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('old')
    ap.add_argument('new')
    ap.add_argument('reasons')
    ap.add_argument('out')
    ap.add_argument('--전체', action='store_true', help='새 판 전체를 흐름 HTML 꼴로 그리고 바뀐 단계만 그 자리에서 전후를 보인다')
    a = ap.parse_args()
    new_text = read_src(a.new)
    old, new = parse(read_src(a.old), a.old), parse(new_text, a.new)
    title, lead, reasons = read_reasons(a.reasons)
    if a.전체:
        full(old, new, new_text.splitlines()[0][2:].strip(), title, lead, reasons, a)
        return

    cards, renumbered, names = [], [], []
    for so, sn in align(old, new, lambda s: s[0]):
        sec = (sn or so)[0]
        if so and sn and so[1] != sn[1]:   # 절 제목(시간 어림 등)만 바뀌어도 싣는다 — 절은 짧은 이름으로 맞대므로 따로 견준다
            name = f'{sec} · 절 제목'
            names.append(name)
            pa, pb = two_lines(so[1], sn[1])
            cards.append((name, sec, '절 제목', '<span class="tag">제목 바뀜</span>',
                          f'<div class="pair"><div class="was"><span class="lab">확정 판 — 절 제목</span>{pa}</div>'
                          f'<div class="now"><span class="lab">고친 판 — 절 제목</span>{pb}</div></div>'))
        for o, n in align(so[2] if so else [], sn[2] if sn else [], lambda st: st['이름']):
            name = sec if (n or o)['이름'] == '맨 위' else f'{sec} · {(n or o)["이름"]}'
            if o and n and o['줄'] == n['줄'] and o['제목'] == n['제목']:
                continue
            if o and n and o['줄'] == n['줄'] and o['이름'] == n['이름']:
                renumbered.append(f'{name} ({o["번호"]} → {n["번호"]})')
                continue
            names.append(name)
            if n and o:
                tags = ''
                if o['번호'] != n['번호']:
                    tags += f'<span class="tag">번호 {o["번호"]} → {n["번호"]}</span>'
                head = inline(n['제목'])
                body = ''
                if o['이름'] != n['이름']:
                    tags += '<span class="tag">제목 바뀜</span>'
                    pa, pb = two_lines(o['제목'], n['제목'])
                    body += (f'<div class="pair"><div class="was"><span class="lab">확정 판 — 제목</span>{pa}</div>'
                             f'<div class="now"><span class="lab">고친 판 — 제목</span>{pb}</div></div>')
                body += step_body(o, n, sec)
            elif n:
                tags, head = '<span class="tag new">새 단계</span>', inline(n['제목'])
                body = f'<div class="newstep">{그리기(n["줄"], a.new, n["첫줄"])}</div>'
            else:
                tags, head = '<span class="tag gone">뺀 단계</span>', inline(o['제목'])
                body = f'<div class="gonestep">{그리기(o["줄"], a.old, o["첫줄"])}</div>'
            cards.append((name, sec, head, tags, body))

    check_reasons(names, reasons, a.reasons)

    toc = ''.join(f'<li><a href="#c{i + 1}">{html.escape(nm)}</a></li>' for i, (nm, *_rest) in enumerate(cards))
    extra = (f'<p><b>번호만 바뀐 단계</b>(글은 그대로): {html.escape(" · ".join(renumbered))}</p>' if renumbered else '')
    html_cards = []
    for i, (nm, sec, head, tags, body) in enumerate(cards):
        why = f'<div class="why"><b>왜 바꾸나</b> — {inline(reasons[nm])}</div>'
        shown = html.escape(sec) if head in ('맨 위', '첫머리') else f'{html.escape(sec)} · {head}'   # 첫머리는 절 이름만
        html_cards.append(f'<section class="card" id="c{i + 1}"><h2>{shown}{tags}</h2>\n{why}\n{body}\n'
                          + VOTE.format(n=i + 1) + '</section>')
    page = (f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>{html.escape(title)}</title>'
            f'{머리}<style>{CSS}</style></head><body>\n<h1>{inline(title)}</h1>\n'
            f'<div class="lead">{그리기([x for x in lead], a.reasons, 2)}</div>\n'
            f'<div class="toc"><p><b>바뀐 단계 {len(cards)}곳</b></p><ol>{toc}</ol>{extra}</div>\n'
            + '\n'.join(html_cards) + '\n' + SCRIPT + '\n</body></html>\n')
    with open(a.out, 'w', encoding='utf-8', newline='') as f:
        f.write(page)
    print(f'만듦 {a.out} — 바뀐 카드 {len(cards)} · 번호만 {len(renumbered)}')
    for nm in names:
        print('  ', nm)


if __name__ == '__main__':
    main()
