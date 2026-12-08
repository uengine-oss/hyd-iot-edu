"""웹 VS Code 실습 대본(`| 큐 | 발화 | 조작 |` 표)을 다듬고 재는 일 넷 — 길이 어림 · 윤문 결과 대조 · 발화 옮겨 넣기 · 전후 묶음(영상 길 13 · V-1).
언제: 대본을 쓰거나 줄인 뒤 길이를 잴 때, Fable 윤문 결과를 받았을 때, 사용자에게 확정받을 전후 묶음을 만들 때. 큐 파일은 그다음 `큐만들기.py`로 만든다.
사용(이 폴더에서, PYTHONUTF8=1):
  <py> 대본도구.py 길이 <대본.md> [부탁마다 Codex 기다림 초, 쉼표로]
  <py> 대본도구.py 대조 <바탕.md> <결과.md>
  <py> 대본도구.py 넣기 <결과.md> <대본.md> <큐 id …>
  <py> 대본도구.py 전후 <출력 폴더> <앞 판 git 판> <대본.md …>
- 길이: 영상 ≈ 기다림 밖의 말 + Σ(부탁마다 Codex 기다림과 그 뒤 「기다리는 동안」 말 가운데 긴 쪽) + 조작(말 전체의 7%). Codex 기다림은 합성에서
  자르지 않으므로(영상_실습 V-14) 이 길이가 곧 같은 랩을 오프라인 수업에서 할 때의 시간이다(영상 V-1). 부탁마다 기다림 · 그동안 하는 말 · 말 없이 남는 때를
  함께 찍어, 기다리는 동안 무엇을 더 말할 자리가 있는지 본다(영상_실습 V-14 — 채울 말이 없으면 말 없이 둔다).
  말 길이는 `../시간계수.json`의 글자 계수로 센다(실제 음성보다 1~3% 길게 나왔다). 조작 칸이 「쓰면서」로 시작하는 큐 하나가 부탁 하나다.
  기다림 값은 말 없는 녹화에서 잰 Codex 답 시간(그 take의 measure.py 「Codex 답」 줄)이고, 값의 수가 부탁 수와 다르면 멈춘다.
- 대조: 윤문 결과가 바꾸면 안 되는 것(큐 id와 차례 · 절 제목 줄 · 조작 칸 · 고정 큐의 발화)을 지켰는지 본다. 고정 큐는 조작 칸에 「앞 판 큐 그대로」나
  「찍은 것 다시 씀」이 있는 큐다(음성이나 녹화를 이미 쓴 큐). 어긋나면 큐를 대고 끝 코드 1.
- 넣기: 결과에서 지정한 큐의 발화 칸만 대본으로 옮긴다(조작 칸 · 다른 큐는 그대로). 지정한 큐가 어느 쪽에 없거나 고정 큐면 아무것도 쓰지 않고 멈춘다.
- 전후: 앞 판(`git show <판>:<대본 경로>` — workspace 파일이면 workspace 브랜치의 커밋이나 `refs/heads/workspace`)과 지금 대본을 큐마다 나란히 놓은
  `전후.html`, 바뀐 큐마다 빠지거나 바뀐 문장만 앞뒤로 적은 `문장앞뒤.md`(줄인 판의 검토 · 확인용), 대본마다 발화만 절마다 이어 붙인
  `말만_<대본 파일 이름>.md`를 출력 폴더에 쓴다(사용자 확정받기 — 영상 길 13).
"""
import difflib
import html
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROW = re.compile(r'^(\|\s*([a-z]+\d{4})\s*\|)(.*?)(\|(.*)\|\s*)$')
FIXED = ('앞 판 큐 그대로', '찍은 것 다시 씀')
END = '# 촬영 본문 끝'


def body_of(path, text=None, need_end=True):
    text = Path(path).read_text(encoding='utf-8') if text is None else text
    if need_end and END not in text:
        sys.exit(f'{path}: 「{END}」 줄이 없다')
    return text.split(END)[0]


def rows_of(path, text=None, need_end=True):
    """[(줄 번호, 큐 id, 발화, 조작)]와 절 제목 줄 목록. 대본이 아닌 결과 표(큐 · 새 발화 · 메모)는 need_end=False로 읽는다."""
    rows, heads, seen = [], [], set()
    for n, line in enumerate(body_of(path, text, need_end).splitlines(), 1):
        if line.startswith('#'):
            heads.append(line)
        m = ROW.match(line)
        if m:
            if m[2] in seen:
                sys.exit(f'{path}:{n}: 큐 {m[2]}가 두 번 나온다')
            seen.add(m[2])
            rows.append((n, m[2], m[3].strip(), m[5].strip()))
    if not rows:
        sys.exit(f'{path}: 큐 표 줄이 없다')
    return rows, heads


def length(path, waits_arg=''):
    co = json.loads((HERE.parent / '시간계수.json').read_text(encoding='utf-8'))['speech']

    def secs(t):
        return (len(re.findall(r'[가-힣]', t)) * co[0] + len(re.findall(r'\d', t)) * co[1]
                + len(re.findall(r'[A-Za-z]', t)) * co[2] + len(re.findall(r'[.,?!·]', t)) * co[3])

    rows = [(k, s, o) for _, k, s, o in rows_of(path)[0]]
    waits = [float(x) for x in waits_arg.split(',')] if waits_arg else []
    sends = sum(1 for _, _, o in rows if o.startswith('쓰면서'))
    if waits and len(waits) != sends:
        sys.exit(f'{path}: 부탁(쓰면서 큐)이 {sends}개인데 기다림 값은 {len(waits)}개다')
    waiting = lambda o: '기다리는 동안' in o and not o.startswith('쓰면서')
    total = sum(secs(s) for _, s, _ in rows)
    outside = wait_total = silent = 0.0
    per = []
    i = n = 0
    while i < len(rows):
        k, s, o = rows[i]
        outside += secs(s)
        i += 1
        if not o.startswith('쓰면서'):
            continue      # 부탁 뒤가 아닌 「기다리는 동안」 큐(명령을 기다림)도 그대로 말해진다
        talk = 0.0
        while i < len(rows) and waiting(rows[i][2]):
            talk += secs(rows[i][1])
            i += 1
        w = waits[n] if waits else 0.0
        n += 1
        wait_total += max(w, talk)
        silent += max(w - talk, 0.0)
        per.append(f'{k} 기다림 {w:.0f}초 · 그동안 말 {talk:.0f}초 · 말 없이 남음 {max(w - talk, 0.0):.0f}초')
    ops = total * 0.07
    note = '' if waits else ' (기다림 값 없음 — Codex 기다림을 0으로 셈)'
    print(f'부탁 {sends}개 · 말 전체 {total / 60:.1f}분(기다림 밖 {outside / 60:.1f} · 기다림 안 {(total - outside) / 60:.1f})'
          f' → 영상 ≈ {(outside + wait_total + ops) / 60:.1f}분(그 가운데 말 없는 Codex 기다림 {silent / 60:.1f}분){note}')
    if waits:
        print('\n'.join('  ' + p for p in per))


def check(base_path, out_path):
    base, bheads = rows_of(base_path)
    out, oheads = rows_of(out_path)
    bmap, omap = {k: (s, o) for _, k, s, o in base}, {k: (n, s, o) for n, k, s, o in out}
    bad = []
    border, oorder = [k for _, k, _, _ in base], [k for _, k, _, _ in out]
    if border != oorder:
        bad.append(f'큐 차례가 다르다: 바탕에만 {sorted(set(border) - set(oorder))} · 결과에만 {sorted(set(oorder) - set(border))}')
    if bheads != oheads:
        bad.append('절 제목 줄이 다르다: ' + ' | '.join(h for h in oheads if h not in bheads))
    for k, (bs, bo) in bmap.items():
        if k not in omap:
            continue
        n, os_, oo = omap[k]
        if bo != oo:
            bad.append(f'{out_path}:{n}: {k} 조작 칸이 바뀌었다')
        if any(f in bo for f in FIXED) and bs != os_:
            bad.append(f'{out_path}:{n}: {k} 고정 큐의 발화가 바뀌었다')
    changed = [k for k in border if k in omap and bmap[k][0] != omap[k][1]]
    print(f'큐 {len(border)}개 · 발화가 바뀐 큐 {len(changed)}개')
    for b in bad:
        print('어긋남:', b)
    sys.exit(1 if bad else 0)


def put(res_path, draft_path, ids):
    speech = {k: s for _, k, s, _ in rows_of(res_path, need_end=False)[0]}
    text = Path(draft_path).read_text(encoding='utf-8')
    body, sep, tail = text.partition(END)
    if not sep:
        sys.exit(f'{draft_path}: 「{END}」 줄이 없다')
    out, done = [], []
    for n, line in enumerate(body.split('\n'), 1):
        m = ROW.match(line)
        if m and m[2] in ids:
            if m[2] not in speech:
                sys.exit(f'{res_path}: 큐 {m[2]}가 없다')
            if any(f in m[5] for f in FIXED):
                sys.exit(f'{draft_path}:{n}: 큐 {m[2]}는 고정 큐라 옮기지 않는다')
            line = f'{m[1]} {speech[m[2]]} {m[4]}'
            done.append(m[2])
        out.append(line)
    missing = [i for i in ids if i not in done]
    if missing:
        sys.exit(f'{draft_path}: 큐 {missing}가 없다')
    Path(draft_path).write_text('\n'.join(out) + sep + tail, encoding='utf-8', newline='')
    print('옮김:', ' '.join(done))


def before_after(out_dir, ref, paths):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    blocks, nav, sent = [], [], []
    split = lambda t: [x for x in re.split(r'(?<=[.?!])\s+', t.strip()) if x]
    for p in map(Path, paths):
        repo = Path(subprocess.run(['git', '-C', str(p.resolve().parent), 'rev-parse', '--show-toplevel'],
                                   capture_output=True, text=True, check=True).stdout.strip())
        rel = p.resolve().relative_to(repo.resolve()).as_posix()
        got = subprocess.run(['git', '-C', str(repo), 'show', f'{ref}:{rel}'], capture_output=True)
        if got.returncode:
            sys.exit(f'{ref}:{rel}을 읽지 못했다 — {got.stderr.decode("utf-8", "replace").strip()}')
        before = {k: s for _, k, s, _ in rows_of(f'{ref}:{rel}', got.stdout.decode('utf-8'))[0]}
        items = []      # ('h', 제목) | ('c', 큐, 발화, 표시)
        for line in body_of(p).splitlines():
            if line.startswith('## '):
                items.append(('h', line[3:].strip()))
            m = ROW.match(line)
            if m:
                op = m[5].strip()
                items.append(('c', m[2], m[3].strip(), '✍' if op.startswith('쓰면서') else ('⏳' if '기다리는 동안' in op else '')))
        name = p.stem
        said = [f'# {name} — 말만 이어 읽기', '', '「✍」는 부탁 글을 쓰면서 하는 말, 「⏳」는 Codex나 명령이 도는 동안 하는 말입니다.', '']
        for it in items:
            said += ['', f'## {it[1]}', ''] if it[0] == 'h' else [(it[3] + ' ' if it[3] else '') + it[2], '']
        (out_dir / f'말만_{name}.md').write_text('\n'.join(said), encoding='utf-8', newline='')
        cues = [it for it in items if it[0] == 'c']
        sent += ['', f'# {name}', '']
        for it in cues:
            if it[1] in before and before[it[1]] != it[2]:
                sent.append(f'## {it[1]}')
                a, b = split(before[it[1]]), split(it[2])
                for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b).get_opcodes():
                    if op != 'equal':
                        sent += [f'  - 고치기 전: {x}' for x in a[i1:i2]] + [f'  + 고친 뒤: {x}' for x in b[j1:j2]]
                sent.append('')
        changed = sum(1 for it in cues if it[1] in before and before[it[1]] != it[2])
        added = [it[1] for it in cues if it[1] not in before]
        nav.append(f'<a href="#{html.escape(name)}">{html.escape(name)}</a>')
        blocks.append(f'<h2 id="{html.escape(name)}">{html.escape(name)} <small>큐 {len(cues)}개 · 바뀐 큐 {changed}개 · 새 큐 {", ".join(added) or "없음"}</small></h2>'
                      '<table><tr><th>큐</th><th>앞 판</th><th>지금 판</th></tr>')
        for it in items:
            if it[0] == 'h':
                blocks.append(f'<tr class="sec"><td colspan="3">{html.escape(it[1])}</td></tr>')
                continue
            b = before.get(it[1])
            cls = 'new' if b is None else ('same' if b == it[2] else 'diff')
            blocks.append(f'<tr class="{cls}"><td>{it[1]} {it[3]}</td><td>{html.escape(b) if b is not None else "<i>(새 큐)</i>"}</td><td>{html.escape(it[2])}</td></tr>')
        blocks.append('</table>')
    page = ('<!doctype html><html lang="ko"><meta charset="utf-8"><title>실습 대본 — 앞 판과 지금 판</title><style>'
            'body{font-family:"Malgun Gothic",sans-serif;margin:24px;line-height:1.6;color:#222}'
            'table{border-collapse:collapse;width:100%;margin-bottom:32px} td,th{border:1px solid #ccc;padding:8px;vertical-align:top}'
            'th{background:#f3f3f3} td:first-child{white-space:nowrap;font-family:monospace;width:7em} td:nth-child(2),td:nth-child(3){width:46%}'
            'tr.same td:nth-child(3){color:#888} tr.diff td:nth-child(3){background:#fffbe6} tr.new td:nth-child(3){background:#e8f7ec}'
            'tr.sec td{background:#eef2f8;font-weight:bold} small{font-weight:normal;color:#666;font-size:.7em} nav a{margin-right:16px}'
            f'</style><h1>실습 대본 — 앞 판({html.escape(ref)})과 지금 판</h1>'
            '<p>노란 칸은 말이 바뀐 큐, 초록 칸은 새로 넣은 큐, 회색 글은 그대로인 큐입니다. ✍ = 부탁을 쓰면서 하는 말, ⏳ = 기다리는 동안 하는 말.</p>'
            f'<nav>{"".join(nav)}</nav>{"".join(blocks)}</html>')
    (out_dir / '전후.html').write_text(page, encoding='utf-8', newline='')
    (out_dir / '문장앞뒤.md').write_text(f'# 고치기 전과 고친 뒤 — 바뀐 문장만 ({ref} 판과 견줌)\n\n「고치기 전」은 원래 대본에 있던 문장, 「고친 뒤」는 지금 대본에 들어간 문장입니다. 「고친 뒤」만 있으면 새로 넣은 문장, 「고치기 전」만 있으면 뺀 문장입니다.\n'
                                       + '\n'.join(sent) + '\n', encoding='utf-8', newline='')
    print(f'{out_dir}: 전후.html · 문장앞뒤.md · 말만 {len(paths)}개')


def main(a):
    use = __doc__.split('사용')[1].split('- 길이')[0]
    if len(a) >= 2 and a[0] == '길이' and len(a) <= 3:
        length(a[1], a[2] if len(a) == 3 else '')
    elif len(a) == 3 and a[0] == '대조':
        check(a[1], a[2])
    elif len(a) >= 4 and a[0] == '넣기':
        put(a[1], a[2], a[3:])
    elif len(a) >= 4 and a[0] == '전후':
        before_after(a[1], a[2], a[3:])
    else:
        sys.exit('사용' + use)


if __name__ == '__main__':
    main(sys.argv[1:])
