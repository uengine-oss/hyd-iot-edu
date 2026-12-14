"""2회차 변경 전 · 변경 후 HTML을 만든다 — 바뀐 큐마다 까닭 · 앞 · 뒤를 한 장에.
사용(저장소 맨 위에서): python3 <이 파일> <출력.html>
- 앞 판: 커밋 BASE의 대본(git show), 뒤 판: 지금 작업 폴더의 대본.
- 까닭: 윤문준비/02회차/전후/까닭.json (큐 id → 한두 문장).
- 「고칠 곳」 표: 기록.md에서 「| 2 ·」 · 「| 3회차」로 시작하는 줄을 읽는다.
- 바뀐 문장만 색으로 표시한다(문장 단위 견줌).
"""
import difflib, html, json, re, subprocess, sys
from pathlib import Path

BASE = '8a449d29'
D = Path('workspace/강의제작/제작도구/근거/2026-12-14_듀엣-최종검토')
EPS = [('ep-06-1', '06-1', '바이브 코딩 모범 패턴', '06_1_실습_바이브코딩모범패턴.md', '20.2분 → 21.1분'),
       ('ep-06-2', '06-2', '스키마 짓기', '06_2_실습_스키마짓기.md', '26.3분 → 27.4분'),
       ('ep-06-2x', '06-2덧', '새 설비 넓히기', '06_2덧_실습_새설비넓히기.md', '7.7분 → 8.6분'),
       ('ep-04x', '04덧', '포털 쿼리 보기', '04덧_실습_포털쿼리보기.md', '4.9분 → 5.0분')]
ROW = re.compile(r'^\|\s*([a-z]{1,2}\d{4})\s*\|(.*?)\|')
END = '# 촬영 본문 끝'
E = html.escape


def cues(text):
    out, sec = [], ''
    for line in text.partition(END)[0].split('\n'):
        if line.startswith('## '):
            sec = line[3:].strip()
        m = ROW.match(line)
        if m:
            out.append((m[1], m[2].strip(), sec))
    return out


def sents(s):
    return [x for x in re.split(r'(?<=[.?!])\s+', s.strip()) if x]


def _words(a, b):
    """바뀐 문장 묶음 안에서 낱말끼리 견준다. 돌려주는 것: (앞 HTML, 뒤 HTML)."""
    aw, bw = a.split(), b.split()
    sm = difflib.SequenceMatcher(None, aw, bw, autojunk=False)
    if sm.ratio() < 0.3:  # 거의 새로 쓴 문장은 통째로 칠한다
        return f'<del>{E(a)}</del>', f'<ins>{E(b)}</ins>'
    ops = [list(o) for o in sm.get_opcodes()]
    # 바뀐 낱말 사이에 낀 같은 낱말 하나는 함께 칠한다(색 조각이 흩어지지 않게)
    for k in range(1, len(ops) - 1):
        if ops[k][0] == 'equal' and ops[k][2] - ops[k][1] == 1 and ops[k-1][0] != 'equal' and ops[k+1][0] != 'equal':
            ops[k][0] = 'replace'
    left, right = [], []
    for tag, i1, i2, j1, j2 in ops:
        x, y = E(' '.join(aw[i1:i2])), E(' '.join(bw[j1:j2]))
        if tag == 'equal':
            left.append(x); right.append(y)
        else:
            if x: left.append(f'<del>{x}</del>')
            if y: right.append(f'<ins>{y}</ins>')
    # 이웃한 표시는 하나로 잇는다
    fix = lambda s: s.replace('</del> <del>', ' ').replace('</ins> <ins>', ' ')
    return fix(' '.join(left)), fix(' '.join(right))


def marked(old, new):
    """문장끼리 먼저 맞추고, 바뀐 문장 묶음 안에서는 낱말까지 견준다."""
    a, b = sents(old), sents(new)
    left, right = [], []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == 'equal':
            left.append(E(' '.join(a[i1:i2]))); right.append(E(' '.join(b[j1:j2])))
        elif tag == 'delete':
            left.append(f'<del>{E(" ".join(a[i1:i2]))}</del>')
        elif tag == 'insert':
            right.append(f'<ins>{E(" ".join(b[j1:j2]))}</ins>')
        else:
            l, r = _words(' '.join(a[i1:i2]), ' '.join(b[j1:j2]))
            left.append(l); right.append(r)
    l, r = ' '.join(left), ' '.join(right)
    # 색을 걷어 내면 앞 판 · 뒤 판의 말과 글자 하나 다르지 않아야 한다
    plain = lambda s: html.unescape(re.sub(r'</?(del|ins)>', '', s))
    assert plain(l).split() == old.split() and plain(r).split() == new.split(), (old, new)
    return l, r


def md_inline(s):
    s = E(s)
    s = re.sub(r'`([^`]+)`', r'<code>\1</code>', s)
    s = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', s)
    return s


def fix_rows():
    rows = []
    for line in (D / '기록.md').read_text(encoding='utf-8').split('\n'):
        if line.startswith('| 2 ·') or line.startswith('| 3회차'):
            body = line.strip().strip('|')
            first, _, rest = body.partition(' | ')
            mid, _, last = rest.rpartition(' | ')
            rows.append((first.strip(), mid.strip(), last.strip()))
    return rows


def episode_html(eid, short, title, fname, length, why):
    old = cues(subprocess.run(['git', 'show', f'{BASE}:{D}/실습대본/02회차/{fname}'], capture_output=True, text=True, check=True).stdout)
    new = cues((D / '실습대본/02회차' / fname).read_text(encoding='utf-8'))
    assert [c[0] for c in old] == [c[0] for c in new], fname
    cards, same = [], []
    for (cid, o, _), (_, n, sec) in zip(old, new):
        if o == n:
            same.append(cid)
            continue
        if cid not in why:
            sys.exit(f'{cid}: 까닭.json에 없다')
        left, right = marked(o, n)
        cards.append(f'''<article class="cue" id="{cid}">
<header><span class="cid">{cid}</span><span class="sec">{E(sec)}</span></header>
<p class="why"><span class="label">왜</span>{E(why[cid])}</p>
<div class="ba">
<div class="col before"><h4>변경 전</h4><p>{left}</p></div>
<div class="col after"><h4>변경 후</h4><p>{right}</p></div>
</div>
</article>''')
    same_txt = ('말이 그대로인 큐: ' + ' · '.join(same)) if same else '모든 큐의 말이 바뀌었습니다.'
    head = f'''<section class="episode" id="{eid}">
<h2><span class="epno">{short}</span>{E(title)}</h2>
<p class="epmeta">큐 {len(new)}개 가운데 {len(cards)}개의 말이 바뀜 · 말 길이 {length}</p>
<p class="same">{E(same_txt)}</p>
'''
    return head + '\n'.join(cards) + '\n</section>', len(new), len(cards)


def main(out):
    why = json.loads((D / '윤문준비/02회차/전후/까닭.json').read_text(encoding='utf-8'))
    parts, total, changed, nav, summ = [], 0, 0, [], []
    for eid, short, title, fname, length in EPS:
        h, n, c = episode_html(eid, short, title, fname, length, why)
        parts.append(h); total += n; changed += c
        nav.append(f'<a href="#{eid}">{short} <span>{c}</span></a>')
        summ.append(f'<tr><td><a href="#{eid}">{short}</a> {E(title)}</td><td>{c} / {n}</td><td>{length}</td></tr>')
    fixes = fix_rows()
    fix_cards = []
    for where, what, how in fixes:
        kind = ('src', '원본 고침') if '원본 고침' in what else ('name', '이름 맞춤') if ('이름 맞춤' in what or '이름만 다름' in what) else ('rec', '찍은 편') if '찍은 편' in where else ('', '')
        pill = f'<span class="pill {kind[0]}">{kind[1]}</span>' if kind[0] else ''
        fix_cards.append(f'''<article class="fix {kind[0]}">
<h3>{pill}{md_inline(where)}</h3>
<dl><dt>무엇이 왜 걸리나</dt><dd>{md_inline(what)}</dd><dt>어떻게 고치면 좋겠나</dt><dd>{md_inline(how)}</dd></dl>
</article>''')
    tpl = re.sub(r'\[\[(.+?)\]\]', r'<mark>\1</mark>', TEMPLATE)
    page = tpl.replace('@@NAV@@', '\n'.join(nav)).replace('@@EPISODES@@', '\n'.join(parts)) \
        .replace('@@SUMM@@', '\n'.join(summ)).replace('@@TOTAL@@', str(total)).replace('@@CHANGED@@', str(changed)) \
        .replace('@@FIXN@@', str(len(fixes))).replace('@@FIXES@@', '\n'.join(fix_cards))
    Path(out).write_text(page, encoding='utf-8')
    print(f'큐 {total}개 가운데 {changed}개, 고칠 곳 {len(fixes)}줄 → {out}')


TEMPLATE = '''<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>2회차 변경 전 · 변경 후</title>
<meta name="claude:search" content="강의 2회차 실습 대본 네 편을 윤문한 결과를 큐마다 변경 전과 변경 후로 나란히 보여 주는 읽기용 문서입니다. 바뀐 문장에 색을 입혔고 큐마다 왜 고쳤는지 적었습니다. 07 실습의 랩 스키마가 틀린 것인지 이름만 다른 것인지 가른 판정과, 말로 고칠 수 없어 원본을 고쳐야 하는 곳의 목록이 함께 있습니다. 대본 전후 비교, 윤문 diff, 검토 보고서.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@500&family=IBM+Plex+Sans+KR:wght@500;600;700&family=Noto+Sans+KR:wght@400;500;700&display=swap">
<style>
/* 짜임: 한 단 문서. 위에 요약과 07 판정, 그 아래 편마다 큐 카드(왜 → 앞 | 뒤 두 단, 좁으면 한 단). */
:root{
  --bg:#f4f6f5; --surface:#ffffff; --ink:#1b2326; --muted:#5a676c; --line:#d6dcda; --accent:#0d6b6b;
  --del-bg:#fde6e1; --del-ink:#7d2518; --del-line:#e59a8c; --add-bg:#dcf2e3; --add-ink:#12532c; --add-line:#7fc79a;
  --mark-bg:#fff1c2; --mark-ink:#4d3a00; --mark-line:#e2b93b;
  --crit:#a3271b; --warn:#8a5600; --quote:#eef2f1;
  --display:"IBM Plex Sans KR","Noto Sans KR","Apple SD Gothic Neo","Malgun Gothic",sans-serif;
  --body:"Noto Sans KR","Apple SD Gothic Neo","Malgun Gothic",sans-serif;
  --mono:"IBM Plex Mono",ui-monospace,Menlo,Consolas,monospace;
}
@media (prefers-color-scheme: dark){
  :root:not([data-theme="light"]){
    color-scheme:dark;
    --bg:#13181a; --surface:#1b2225; --ink:#e5eae9; --muted:#9ba8ac; --line:#2f3a3d; --accent:#62c7bf;
    --del-bg:#4a2420; --del-ink:#f4b9ae; --del-line:#a9493b; --add-bg:#1c3f2a; --add-ink:#a9e2bc; --add-line:#3f9160;
    --mark-bg:#4a3d10; --mark-ink:#f6e2a0; --mark-line:#b3912a;
    --crit:#f08a7c; --warn:#e3b25a; --quote:#232c2f;
  }
}
:root[data-theme="dark"]{
  color-scheme:dark;
  --bg:#13181a; --surface:#1b2225; --ink:#e5eae9; --muted:#9ba8ac; --line:#2f3a3d; --accent:#62c7bf;
  --del-bg:#4a2420; --del-ink:#f4b9ae; --del-line:#a9493b; --add-bg:#1c3f2a; --add-ink:#a9e2bc; --add-line:#3f9160;
  --mark-bg:#4a3d10; --mark-ink:#f6e2a0; --mark-line:#b3912a;
  --crit:#f08a7c; --warn:#e3b25a; --quote:#232c2f;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
@media (prefers-reduced-motion: reduce){html{scroll-behavior:auto}}
body{margin:0;background:var(--bg);color:var(--ink);font-family:var(--body);font-size:16px;line-height:1.75;word-break:keep-all;overflow-wrap:anywhere}
main{max-width:1080px;margin:0 auto;padding:32px 20px 96px;display:flex;flex-direction:column;gap:40px}
h1,h2,h3,h4{font-family:var(--display);text-wrap:balance;margin:0;line-height:1.35}
h1{font-size:30px;font-weight:700}
h2{font-size:23px;font-weight:700;display:flex;align-items:baseline;gap:12px;flex-wrap:wrap}
h3{font-size:17px;font-weight:600}
p{margin:0}
a{color:var(--accent)}
a:focus-visible{outline:2px solid var(--accent);outline-offset:2px;border-radius:4px}
code{font-family:var(--mono);font-size:.88em;background:var(--quote);padding:1px 5px;border-radius:4px;overflow-wrap:anywhere}
.lede{color:var(--muted);max-width:68ch;margin-top:8px}
.facts{display:flex;flex-wrap:wrap;gap:8px 28px;margin-top:18px;padding:14px 18px;background:var(--surface);border:1px solid var(--line);border-radius:10px}
.facts div{display:flex;flex-direction:column}
.facts b{font-family:var(--display);font-size:20px;font-variant-numeric:tabular-nums}
.facts span{font-size:13px;color:var(--muted)}
nav{position:sticky;top:0;z-index:5;background:var(--bg);border-bottom:1px solid var(--line);margin:0 -20px;padding:10px 20px;display:flex;gap:6px 18px;flex-wrap:nowrap;overflow-x:auto;font-size:14px}
nav a{text-decoration:none;font-weight:500;white-space:nowrap}
nav a span{color:var(--muted);font-variant-numeric:tabular-nums;font-size:12px}
section{display:flex;flex-direction:column;gap:16px;scroll-margin-top:64px}
.note{max-width:72ch}
.legend{font-size:14px;color:var(--muted)}
del,ins,mark{text-decoration:none;border-radius:3px;padding:1px 3px;box-decoration-break:clone;-webkit-box-decoration-break:clone}
del{background:var(--del-bg);color:var(--del-ink);border-bottom:2px solid var(--del-line)}
ins{background:var(--add-bg);color:var(--add-ink);border-bottom:2px solid var(--add-line);font-weight:500}
mark{background:var(--mark-bg);color:var(--mark-ink);border-bottom:2px solid var(--mark-line)}
.summ{overflow-x:auto;margin-top:16px}
table{border-collapse:collapse;font-size:14.5px;min-width:320px}
th,td{text-align:left;padding:6px 18px 6px 0;border-bottom:1px solid var(--line);font-variant-numeric:tabular-nums;white-space:nowrap}
th{font-family:var(--display);font-size:12px;color:var(--muted);font-weight:600}
.key{margin-top:16px;font-size:15px;max-width:72ch}
.epno{font-family:var(--mono);font-size:15px;color:var(--surface);background:var(--accent);padding:2px 10px;border-radius:6px}
.epmeta{color:var(--muted);font-size:14px}
.same{color:var(--muted);font-size:13px;font-family:var(--mono)}
.cue{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:16px 18px;display:flex;flex-direction:column;gap:12px;scroll-margin-top:64px}
.cue header{display:flex;gap:12px;align-items:baseline;flex-wrap:wrap}
.cid{font-family:var(--mono);font-weight:500;color:var(--accent)}
.sec{font-size:13px;color:var(--muted)}
.why{font-size:15px;max-width:78ch}
.label{font-family:var(--display);font-weight:600;font-size:12px;border:1px solid var(--line);border-radius:4px;padding:1px 7px;margin-right:8px;color:var(--muted)}
.ba{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.col{min-width:0;border-top:2px solid var(--line);padding-top:8px}
.col.after{border-top-color:var(--accent)}
.col h4{font-size:12px;font-weight:600;color:var(--muted);margin-bottom:4px;letter-spacing:.02em}
.col p{font-size:15.5px}
@media (max-width:720px){.ba{grid-template-columns:1fr}h1{font-size:25px}h2{font-size:20px}}
.verdict{background:var(--surface);border:1px solid var(--line);border-left:5px solid var(--line);border-radius:10px;padding:18px 20px;display:flex;flex-direction:column;gap:12px}
.verdict.src{border-left-color:var(--crit)}
.verdict.name{border-left-color:var(--accent)}
.verdict p,.verdict li{max-width:76ch}
.verdict ul{margin:0;padding-left:20px;display:flex;flex-direction:column;gap:4px}
.pill{display:inline-block;font-family:var(--display);font-size:12px;font-weight:600;border-radius:999px;padding:1px 10px;margin-right:8px;border:1px solid currentColor;vertical-align:2px;white-space:nowrap}
.pill.src{color:var(--crit)} .pill.name{color:var(--accent)} .pill.rec{color:var(--warn)}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:14px}
@media (max-width:720px){.pair{grid-template-columns:1fr}}
.q{background:var(--quote);border-radius:8px;padding:12px 14px;min-width:0}
.q h4{font-size:12px;color:var(--muted);font-weight:600;margin-bottom:6px}
.q p{font-size:15px}
.q p+p{margin-top:6px}
.fix{background:var(--surface);border:1px solid var(--line);border-left:4px solid var(--line);border-radius:10px;padding:14px 18px;display:flex;flex-direction:column;gap:8px}
.fix.src{border-left-color:var(--crit)} .fix.name{border-left-color:var(--accent)} .fix.rec{border-left-color:var(--warn)}
.fix h3{font-size:15.5px}
dl{margin:0;display:grid;grid-template-columns:max-content 1fr;gap:4px 14px;font-size:15px}
dt{color:var(--muted);font-size:13px;padding-top:2px}
dd{margin:0;min-width:0}
@media (max-width:720px){dl{grid-template-columns:1fr}}
ol.plain,ul.plain{margin:0;padding-left:20px;display:flex;flex-direction:column;gap:6px;max-width:78ch}
blockquote{margin:0;padding:10px 16px;border-left:3px solid var(--accent);background:var(--quote);border-radius:0 8px 8px 0;max-width:76ch}
footer{color:var(--muted);font-size:13px}
</style>
</head>
<body>
<main>
<header>
<h1>2회차 변경 전 · 변경 후</h1>
<p class="lede">아직 찍지 않은 2회차 실습 네 편(06-1 · 06-2 · 06-2덧 · 04덧)의 강사 말을 고친 결과입니다. 바뀐 큐는 하나도 빼지 않고 실었고, 큐마다 왜 고쳤는지를 적었습니다. 2026-12-14, 저장소 workspace 브랜치 기준.</p>
<div class="facts">
<div><b>@@CHANGED@@ / @@TOTAL@@</b><span>말이 바뀐 큐 / 네 편의 큐</span></div>
<div><b>59.1분 → 62.1분</b><span>네 편 말 길이</span></div>
<div><b>@@FIXN@@곳</b><span>말로는 못 고쳐 원본을 봐야 하는 곳</span></div>
<div><b>07 · 07덧</b><span>랩 원본을 고친 뒤 윤문(보내지 않음)</span></div>
</div>
<p class="key">색 읽는 법: 왼쪽 「변경 전」에서 <del>빨간 낱말</del>이 빠지거나 바뀐 말이고, 오른쪽 「변경 후」에서 <ins>초록 낱말</ins>이 새로 들어가거나 바뀐 말입니다. 색이 없는 말은 그대로입니다. 판정과 찍은 편에서는 서로 <mark>어긋나는 말</mark>을 노랗게 칠했습니다.</p>
<div class="summ"><table>
<thead><tr><th>편</th><th>말이 바뀐 큐</th><th>말 길이</th></tr></thead>
<tbody>
@@SUMM@@
</tbody></table></div>
</header>

<nav aria-label="차례">
<a href="#verdict-07">07 판정</a>
@@NAV@@
<a href="#my-edits">제가 손본 곳</a>
<a href="#recorded">찍은 편</a>
<a href="#fix-list">고칠 곳 <span>@@FIXN@@</span></a>
<a href="#rule">판정 규칙</a>
</nav>

<section id="verdict-07">
<h2>07에서 정해야 한다던 것</h2>
<p class="note">물으신 것은 「어느 강의에서, 랩 자체가 틀린 건지 말만 다른 건지」였습니다. 어긋난 곳은 07 실습(넣는 기능)과 07덧이고, 맞춰 본 상대는 이미 찍은 2회차 이론 01 · 03과 실습 04 · 05입니다. 자료와 코드를 읽어서 셋으로 갈랐습니다. 돌려 보거나 고친 것은 없습니다.</p>

<article class="verdict src">
<h3><span class="pill src">랩이 틀림 · 원본 고침</span>쓴다(USES_PART)가 몇 대 몇인가</h3>
<div class="pair">
<div class="q"><h4>찍은 이론 01에서 학생이 들은 말 (22:17~23:16)</h4>
<p>「1호기 쿨러 팬 쪽에 서면, 이 쿨러 팬은 [[팬 베어링도 쓰고 팬 축 씰도 써요]].」</p>
<p>「구성 요소 하나에 [[부품이 여러 개]]죠.」</p>
<p>「어느 쪽에 서도 반대쪽이 여러 개라서, 쓴다는 [[N 대 M]]입니다.」</p>
<p>「쿨러 코어 한 가지만 쓰는 오일 쿨러도 같은 쓴다로 잇습니다.」</p></div>
<div class="q"><h4>07 실습에서 듣고 보게 될 것</h4>
<p>랩이 모두에게 미리 넣어 주는 스키마: <code>USES_PART,Component,Part,[[N:1]],구성 요소는 갈아 끼울 [[부품 하나를 쓴다]]</code></p>
<p>강사 말 wn0307: 「스키마에서는 구성 요소 하나가 [[부품 한 가지를 쓰는데]], 하나로 합쳐진 주 펌프에는 부품이 두 가지 이어졌거든요.」</p>
<p>강사 말 wn0105: 이 스키마가 「스키마 초안에서 따져 본 그대로죠」</p></div>
</div>
<ul>
<li>같은 설비의 같은 관계입니다. 이론은 「구성 요소 하나가 부품을 여러 개 쓴다」고 사실까지 들어 가르쳤고, 랩의 정답 스키마는 「부품 하나를 쓴다」고 합니다. 둘이 함께 맞을 수 없습니다. 학생은 「이론에서는 여러 개 쓴다고 했는데?」 하게 됩니다.</li>
<li>랩 자료가 깨진 것은 아닙니다. 랩의 구성 요소 표는 한 줄에 교체부품이 하나씩만 적혀 있어서(35줄 모두), 지금 자료에서 세면 N 대 1이 나옵니다. 틀린 것은 그렇게 센 개수를 스키마의 약속으로 적은 것입니다. 이론은 카디널리티를 「많아야 몇 개인지」라고 가르쳤습니다.</li>
<li>이 랩의 앞 판은 이론과 같았습니다. 앞 판 정답은 <code>USES_PART, 쓴다, 구성 요소, 부품, N:M</code>이었고, 시험 코드 주석에 「참조 답은 이론대로 N:M이다」가 남아 있습니다. 랩을 기능 판으로 다시 짜면서 빠졌습니다.</li>
<li>그래서 말로 잇지 않습니다. 12:03에 제가 「말로 잇기」를 권한 것은 거둡니다.</li>
</ul>
<p><strong>고칠 것(PC에서, 시험까지):</strong> 스키마의 USES_PART를 N:M으로 고치고 까닭 글도 바꿉니다. 그러면 07의 「넣기 전 검증」에서 부품 쪽 위반(wn0307 장면)은 사라지고 구성 요소 쪽 위반(wn0306)만 남을 것으로 보입니다. 다시 돌려 화면 · 단계표 · wn0307 말을 그 결과에 맞춥니다. 06-2에서 LLM 초안이 이 관계를 N 대 1로 내는 것도 같은 뿌리라, 기준 줄 「양쪽 끝에서 세어」를 함께 봅니다. 07 · 07덧 윤문은 그 뒤에 합니다.</p>
</article>

<article class="verdict name">
<h3><span class="pill name">둘 다 맞음 · 이름 맞춤</span>HAS_SENSOR와 감시된다(MONITORED_BY)</h3>
<div class="pair">
<div class="q"><h4>찍은 편</h4>
<p>이론 01: 「구성 요소에서 센서 쪽으로, [[감시된다]]라는 이름으로 잇자고 정한 것이에요.」</p>
<p>실습 04(학생이 직접 침): 「감시된다를 영어로 [[MONITORED_BY]]라고 적었습니다.」</p></div>
<div class="q"><h4>07 랩과 대본</h4>
<p>스키마: <code>[[HAS_SENSOR]],Component,Sensor,1:N,센서는 구성 요소에 붙는다</code></p>
<p>wn0105: 「구성 요소에 센서가 붙어 있다는 [[HAS_SENSOR]]처럼 …」</p></div>
</div>
<ul>
<li>방향(구성 요소 → 센서)도 개수(1 대 N)도 같습니다. 이름만 다릅니다.</li>
<li>MONITORED_BY로 맞춥니다. 찍은 이론 01, 실습 04, 실습 05와 5회차 랩 코드가 모두 이 이름이라 다시 찍을 것이 없습니다. 이론 01은 「한 사람은 감시된다로, 다른 사람은 측정된다로 이으면 찾을 때 통째로 빠진다」고 가르쳤으니, 이름 둘을 남기면 과정이 스스로 가르친 것과 어긋납니다.</li>
<li>바꿀 자리는 랩 정답 파일의 스키마 · 매핑 · 쿼리, 4회차가 다시 쓰는 그래프 파일 한 줄, 07 단계표, 07 · 07덧 대본의 말과 조작 칸입니다. 랩 파일은 PC에서 고치고 시험하셔야 합니다.</li>
</ul>
</article>

<article class="verdict name">
<h3><span class="pill name">이름만 다름</span>클래스 이름(Asset · Part와 Equipment · SparePart), 계통 속성(group과 system)</h3>
<ul>
<li>Equipment · SparePart · MOUNTED_ON · system은 06-2 · 06-2덧을 시험할 때 LLM이 그때 내놓은 이름입니다. LLM 초안은 받을 때마다 이름이 달라지고, 녹화 때 다시 받습니다. 07의 Asset · Part는 찍은 이론 03과 같습니다.</li>
<li>07 wn0103이 이미 사실대로 말합니다: 「스키마 초안은 받을 때마다 조금씩 다르게 나왔죠. 그래서 이번에는 다 같이 같은 스키마로 하려고 제가 미리 넣어 뒀어요.」 틀린 데가 없습니다.</li>
<li>07의 고정 스키마는 찍은 이론의 이름을 지키고, 06-2 · 06-2덧의 말은 녹화 초안을 받은 뒤 그 이름으로 읽습니다. group은 07덧에만 있어서 윤문 때 「06-2덧에서 본 계통 속성」으로 이어 부릅니다.</li>
</ul>
</article>
<p class="note legend">확인하지 못한 것: 기준 줄을 고쳤을 때 LLM이 실제로 N:M을 내는지(돈 드는 호출이라 하지 않음), 스키마를 고친 뒤 07 검증 화면이 실제로 어떻게 바뀌는지(돌려 보지 않음).</p>
</section>

<section id="how-to-read">
<h2>전후 읽는 법</h2>
<p class="note">아래부터 편마다 바뀐 큐가 듣는 차례로 이어집니다. 왼쪽이 고치기 전, 오른쪽이 고친 뒤의 말 전체이고, <del>빠지거나 바뀐 낱말</del>과 <ins>새로 들어가거나 바뀐 낱말</ins>에만 색을 입혔습니다. 거의 새로 쓴 문장은 문장째 칠했습니다. 「왜」는 이 큐를 고친 까닭입니다. 조작 칸(화면에서 하는 일)은 바꾸지 않았고, 말이 바뀌어 맞지 않게 된 짚는 구절만 새 말에 맞췄습니다.</p>
</section>

@@EPISODES@@

<section id="my-edits">
<h2>돌아온 글을 제가 다시 손본 곳</h2>
<p class="note">윤문에서 돌아온 글을 그대로 넣지 않았습니다. 화면 묶음 · 앞 편 대본 · 랩 코드와 맞춰 처음부터 끝까지 읽고 아래 곳은 제가 고쳤습니다.</p>
<ul class="plain">
<li><a href="#wb0702">wb0702</a> 첫 문장: 돌아온 글이 말 차례를 꼬아서 원래 말을 지켰습니다.</li>
<li><a href="#wb0707">wb0707</a> 끝 문장 「말은 달라도 내용이 비슷하면 돼요」는 제가 썼습니다.</li>
<li><a href="#wb0801">wb0801</a>: 다시 들어온 「칸」을 뺐고, 「포털에서 본 세 대에 4호기가 하나 더 있네요」를 넣었습니다(앞 편들은 설비가 세 대라고 했습니다).</li>
<li><a href="#wb0803">wb0803</a>: 「한계는 인터록이 걸리는 값이에요」 — 사실은 랩 자료의 메모 글에서 확인했습니다.</li>
<li><a href="#wd0103">wd0103</a>: 끊긴 문장 「…기준. 이 셋을」을 「…기준까지, 이 셋을」로 이었습니다.</li>
<li><a href="#wd0201">wd0201</a>: 돌아온 글이 더한 까닭은 근거 없는 새 주장이라 뺐습니다.</li>
<li><a href="#wd0302">wd0302</a> · <a href="#wd0304">wd0304</a>: 「칸 이름」을 원래 말 「맨 윗줄에 적힌 이름」 · 「맨 윗줄 이름」으로 되돌렸습니다. 강사 말은 어느 편에서도 표의 열을 「칸」이라 부르지 않습니다.</li>
<li><a href="#wd0605">wd0605</a>: 「둘은 비워 둬도 되는 선택 속성인 거죠」는 제가 썼습니다(이론 02에서 배운 이름).</li>
<li><a href="#xd0207">xd0207</a>: 「새로 적을 속성이 없다는 뜻이에요」를 「맨 윗줄이 같다」 바로 뒤로 옮겼습니다.</li>
<li>조작 칸의 짚는 구절: 06-1 한 곳, 06-2 열일곱 곳과 줄 번호 210 → 218, 06-2덧 다섯 곳, 04덧 두 곳을 새 말에 맞췄습니다.</li>
</ul>
<p class="note legend">06-1 8~9장, 06-2 6~8장, 06-2덧의 답 읽는 큐는 Codex나 LLM이 녹화 때 새로 내놓는 답을 읽는 말입니다. 지금 말은 시험 답에 맞춘 것이라 녹화 답을 받은 뒤 다시 봐야 합니다.</p>
</section>

<section id="recorded">
<h2>이미 찍은 편에서 찾은 곳</h2>
<p class="note">찍은 2회차 다섯 편(이론 01 · 02 · 03, 실습 04 · 05)도 듣는 차례로 다시 들었습니다. 파일은 한 글자도 고치지 않았습니다. 다시 찍을지는 정해 주셔야 합니다.</p>
<article class="verdict src">
<h3><span class="pill src">숫자가 어긋남</span>이론 03, 50장과 60장 — 2호기의 구성 요소가 몇 개인가</h3>
<div class="pair">
<div class="q"><h4>50장 (표에서 찾기)</h4><p>「첫 번째 조인을 하면 구성 요소 테이블에서 [[두 행]]이 맞아요. [[오일 쿨러 행에도 쿨러 팬 행에도]] 2호기의 설비 코드가 적혀 있으니까요.」</p></div>
<div class="q"><h4>60장 (그래프에서 찾기)</h4><p>「그래서 [[3행]]입니다. MATCH 절이 2호기의 구성 요소를 모두 찾았고, 찾은 구성 요소마다 이름이 한 행씩 나왔으니까요. [[주 펌프, 쿨러 팬, 오일 쿨러]]입니다.」</p></div>
</div>
<p>같은 2호기인데 한쪽은 둘, 한쪽은 셋입니다. 넷 가운데 이것만 서로 함께 맞을 수 없어서, 판정 규칙으로 보면 한쪽을 고쳐야 합니다(제가 보기엔 50장의 말 한 문장과 그 장의 표 그림). 어느 쪽을 고칠지는 정해 주세요.</p>
</article>
<article class="verdict name">
<h3><span class="pill name">둘 다 맞음 · 잇는 말 없음</span>실습 05 k0303과 이론 03 57장 — 쌍점 앞과 뒤</h3>
<div class="pair">
<div class="q"><h4>실습 05 k0303 (식별자 <code>asset:hyd-01</code>)</h4><p>「[[쌍점 앞]]의 영어 낱말은 설비라는 뜻입니다. 이 노드의 [[클래스]]를 영어로 적어 둔 거예요.」</p></div>
<div class="q"><h4>이론 03 57장 (Cypher <code>(:Asset)</code>)</h4><p>「[[쌍점 뒤]]에는 [[레이블]]을 적습니다. Asset이 있으니 이 노드는 설비죠.」</p></div>
</div>
<p>하나는 식별자 글자, 하나는 쿼리라 둘 다 사실입니다. 다만 학생은 며칠 사이에 「앞이 클래스」와 「뒤가 레이블」을 잇는 말 없이 듣습니다.</p>
</article>
<article class="verdict name">
<h3><span class="pill name">부딪혀 들릴 수 있음</span>실습 05 k0601과 1회차 실습 — 「가상」</h3>
<div class="pair">
<div class="q"><h4>1회차 실습 06 v0631</h4><p>「여기 설비 세 대는 컴퓨터 안에서 도는 [[가상 설비]]예요.」</p></div>
<div class="q"><h4>2회차 실습 05 k0601</h4><p>「맨 위 [[가상 값에 아니요]]라고 적힌 건, 이 센서가 [[설비에 실제로 달려 있다]]는 뜻이에요.」</p></div>
</div>
<p>가상 설비에 「실제로 달린」 센서라는 말이 됩니다. 화면의 「가상 값」은 계산으로 만든 값이냐는 뜻이라 틀린 말은 아닙니다.</p>
</article>
<article class="verdict name">
<h3><span class="pill rec">영상에서 확인</span>실습 05 k0103 — 화면 글과 말</h3>
<div class="pair">
<div class="q"><h4>대본의 조작 칸이 적은 화면 문장</h4><p>「AI가 판단할 때 읽는 [[온톨로지]]입니다.」</p></div>
<div class="q"><h4>강사 말</h4><p>「1회차에는 이것을 [[지식 그래프]]라고 불렀어요.」</p></div>
</div>
<p>대본의 메모 표와 포털 코드는 화면 글을 「…지식 그래프입니다」로 적고 있어 조작 칸만 옛 글일 가능성이 큽니다. 찍힌 화면이 어느 쪽인지는 영상에서 한 번 보셔야 합니다.</p>
</article>
</section>

<section id="fix-list">
<h2>고칠 곳 — 말로 고칠 수 없는 것</h2>
<p class="note">덱 화면, Codex에 보내는 부탁 글, 랩 코드, 사실처럼 강사 말로 고칠 수 없는 것입니다. 저장소 <code>기록.md</code>의 「고칠 곳」 표와 같은 내용입니다. 빨간 줄은 원본이 틀려서 고쳐야 하는 것, 청록 줄은 이름을 맞출 것, 노란 줄은 찍은 편입니다.</p>
@@FIXES@@
</section>

<section id="rule">
<h2>판정 규칙</h2>
<blockquote>「그러니까 애초에 잘못된거면 수정해야하고 잘못된거를 말로커버하면안되고 / 그냥 정답인데 서로 정답인데 말이 그냥 다르면 맞추면되는거고 비용걱정하지말고 나중에 뒤탈없는쪽으로 해야해」 (2026-12-14 12:07)</blockquote>
<ol class="plain">
<li>한쪽이 애초에 틀렸으면 틀린 쪽을 고칩니다. 강사 말로 덮지 않습니다.</li>
<li>둘 다 맞는데 이름만 다르면 한쪽으로 맞춥니다. 어느 쪽으로 맞추는지와 그쪽이 왜 뒤에 탈이 없는지를 적습니다.</li>
<li>다시 찍기 · 다시 시험 같은 비용은 판정에 넣지 않습니다.</li>
</ol>
<p class="note">이 규칙은 <code>기록.md</code>에 적어 두었고, 3~8회차와 이어받는 세션도 같은 규칙으로 가릅니다.</p>
</section>

<footer>앞 판은 커밋 8a449d29의 대본, 뒤 판은 지금 대본입니다. 이 문서는 저장소의 <code>도구/mk_ba_html.py</code>가 만듭니다.</footer>
</main>
</body>
</html>
'''

if __name__ == '__main__':
    main(sys.argv[1])
