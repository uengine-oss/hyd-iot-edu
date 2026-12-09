"""언제: 이론 대본 · 덱을 고치거나 새로 쓴 판을 사용자에게 확정받을 때(hyd-task 3-5) — 장마다 새 장 그림과 낭독, 옛 판과의 전후를 한 HTML에 담는다.

쓰는 법: <py> workspace/강의제작/제작도구/검사/대본전후html.py <설정.json> <출력.html>

설정 JSON(옛대본은 git 판 「refs/…:경로」 · 「커밋:경로」 또는 파일 경로):
{
  "제목": "…",
  "그림밖": true,   # 장 그림을 HTML 안에 넣지 않고 <출력 이름>_그림/ 폴더의 JPEG로 두고 상대 경로로 가리킨다(아래 까닭)
  "머리": "머리말 마크다운 파일 경로(문단 · '- ' 목록 · '## ' · '### ' 제목 · '**굵게**', 그리고 '+++ 제목' 줄부터 '+++' 줄까지를 눌러서 펼치는 칸으로 접는 것만 읽는다)",
  "편": [
    {
      "이름": "2회차 01편 · 클래스와 인스턴스",
      "대본": "workspace/…/01_이론_클래스와인스턴스.md",           # 지금 판(작업 트리)
      "옛대본": "refs/heads/workspace:workspace/…/01_….md",      # git 판(ref:경로) 또는 파일 경로
      "꼴": "새로" | "고침" | "나란히" | "문장",  # 새로: 확인 페이지 — 장 그림과 그 장의 낭독만(공통 C-5 · 대본 길 10, 옛 판 · 접는 칸 없음) / 고침: 낱말 단위 전후(지운 말 · 넣은 말) / 나란히: 왼쪽 옛 판 · 오른쪽 새 판을 두 줄로 두고 바뀐 문장만 칠함(고친 곳이 많아 낱말 전후가 읽히지 않을 때) / 문장: 이미 한 번 본 판 뒤에 손질한 곳만 — 바뀐 문장마다 전 · 후와 바로 앞 · 뒤 문장, 바뀐 장만(화면만 바뀐 장은 옛 · 새 화면, 낭독만 바뀐 장의 화면은 접어 둠)
      "옛이름": "astra 판", "새이름": "최종판",  # 나란히 꼴의 두 줄 머리(없으면 옛 판 · 새 판)
      "새그림": "작업/…/렌더/새판",   # 새 판 장 그림 폴더(s-NN.png)
      "옛그림": "workspace/…/슬라이드/통합반_02일차",  # 옛 판 장 그림 폴더(화면이 바뀐 장만 옛 그림을 함께 보인다)
      "화면바뀐장": [29, 39, 48, 69],  # 또는 "자동"(옛 · 새 그림을 같은 도구 · 같은 해상도로 그렸을 때 그림을 견줘 고른다)
      "옛장": {"64": null, "65": 64},  # 새 장 번호 → 옛 장 번호(없으면 같은 번호, null이면 옛 판에 없는 새 장)
      "옛장밀림": [[65, 73, -1]],      # [시작, 끝, 더할 값] — 새 장 65~73은 옛 장 64~72
      "장": [1, 26],                 # 보일 장 범위(없으면 대본이 덮는 전부)
      "바뀐장만": false,             # 고침 꼴에서 낭독 · 화면이 같은 장은 뺄지
      "옛덱": "…/통합반_01일차.md", "새덱": "…"   # 문장 꼴에서 화면이 바뀐 장마다 화면 글 전 · 후(같으면 「간격 · 자리만」)를 적을 덱 원고 두 판(없으면 그림만)
    }
  ]
}
장 그림은 가로 900점 JPEG로 줄여 HTML 안에 넣는다(파일 하나로 보내려고). 다만 데스크톱 앱의 브라우저는 600KB쯤 넘는 HTML을 열지 못해서
(2회차 실습 HTML은 628KB도 열리지 않았고, 4회차 이론 54장 확인 HTML은 그림을 넣으니 3MB였다), 장이 많은 확인 페이지는 「그림밖」을 켠다 —
그러면 그림은 출력 HTML 옆 <출력 이름>_그림/ 폴더에 쓰고(만들 때마다 그 폴더의 옛 JPEG를 지운다) HTML은 글만 남는다. 보낼 때는 HTML과 그 폴더를 함께 둔다.
읽기만 하고 대본 · 덱을 고치지 않는다.
"""
import base64, difflib, html, io, json, re, subprocess, sys
from pathlib import Path
from urllib.parse import quote

from PIL import Image, ImageChops

E = html.escape


def read_src(src):
    rev = src.split(':', 1)[0] if ':' in src else ''
    if rev.startswith('refs/') or re.fullmatch(r'[0-9a-f]{7,40}(~\d+)?', rev):
        return subprocess.run(['git', 'show', src], capture_output=True, check=True).stdout.decode('utf-8')
    return Path(src).read_bytes().decode('utf-8')


def blocks(text):
    """## [SLIDE NN] 구획 → {장: (제목, [낭독 문단])}. `>` 줄 · 빈 문단은 뺀다. 촬영 본문 끝에서 멈춘다."""
    text = text.split('\n# 촬영 본문 끝')[0]
    out = {}
    for m in re.finditer(r'^## \[SLIDE (\d+)(?:~(\d+))?\]([^\n]*)\n(.*?)(?=^---\s*$|^## \[SLIDE|^# |\Z)', text, re.S | re.M):
        paras = [p.strip() for p in re.split(r'\n\s*\n', m[4]) if p.strip() and not p.strip().startswith('>')]
        n0, n1 = int(m[1]), int(m[2] or m[1])
        out[n0] = (m[3].strip(), paras, n1)
    return out


GRIM = None   # 「그림밖」이면 (그림 폴더, HTML에서 가리킬 상대 이름) — main이 정한다


def img(path, width=900):
    p = Path(path)
    if not p.exists():
        return None
    im = Image.open(p).convert('RGB')
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)))
    if GRIM:
        folder, rel = GRIM
        name = f'{p.parent.name}_{p.stem}.jpg'
        im.save(folder / name, 'JPEG', quality=72)
        return quote(f'{rel}/{name}')
    buf = io.BytesIO()
    im.save(buf, 'JPEG', quality=72)
    return 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode()


def words_diff(a, b):
    sa, sb = re.findall(r'\S+|\s+', a), re.findall(r'\S+|\s+', b)
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, sa, sb, autojunk=False).get_opcodes():
        if op == 'equal':
            out.append(E(''.join(sa[i1:i2])))
        if op in ('delete', 'replace'):
            out.append('<del>' + E(''.join(sa[i1:i2])) + '</del>')
        if op in ('insert', 'replace'):
            out.append('<ins>' + E(''.join(sb[j1:j2])) + '</ins>')
    return ''.join(out)


def split_sents(text):
    return [s for s in re.split(r'(?<=[.?!])\s+|(?<=[.?!]」)\s+', text.strip()) if s]


def two_lines(a, b):
    """한 자리의 전 · 후를 두 줄로: 전 줄에는 지운 말만, 후 줄에는 넣은 말만 칠한다(한 줄에 섞으면 긴 고침이 읽히지 않는다)."""
    sa, sb = re.findall(r'\S+|\s+', a), re.findall(r'\S+|\s+', b)
    pa, pb = [], []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, sa, sb, autojunk=False).get_opcodes():
        x, y = E(''.join(sa[i1:i2])), E(''.join(sb[j1:j2]))
        pa.append(x if op == 'equal' else (f'<del>{x}</del>' if x.strip() else x))
        pb.append(y if op == 'equal' else (f'<ins>{y}</ins>' if y.strip() else y))
    return ''.join(pa), ''.join(pb)


def sentence_changes(old_paras, new_paras):
    """바뀐 자리마다 (앞 문장, 전, 후, 뒤 문장). 앞 · 뒤는 새 판에서 고친 자리 바로 곁의 문장(장 첫머리 · 끝이면 빈 글)."""
    A = [s for p in old_paras for s in split_sents(p)]
    B = [s for p in new_paras for s in split_sents(p)]
    spans = []   # 바뀐 자리 사이에 그대로인 문장이 하나뿐이면 한 덩어리로 묶는다(그 문장이 앞 자리의 뒤 · 다음 자리의 앞으로 두 번 찍히지 않게)
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
        if op == 'equal':
            continue
        if spans and j1 - spans[-1][3] <= 1 and i1 - spans[-1][1] <= 1:
            spans[-1][1], spans[-1][3] = i2, j2
        else:
            spans.append([i1, i2, j1, j2])
    return [(B[j1 - 1] if j1 else '', ' '.join(A[i1:i2]), ' '.join(B[j1:j2]), B[j2] if j2 < len(B) else '') for i1, i2, j1, j2 in spans]


def _norm(s):
    return re.sub(r'[\s‘’“”「」\'"*]', '', s)


def side(paras, other, cls):
    """나란히 꼴의 한 줄: 반대편 문장 가운데 가장 닮은 것과 85%보다 덜 닮은 문장만 cls로 칠한다
    (따옴표 · 띄어쓰기만 다른 문장까지 칠하면 거의 모든 문장이 칠해져 무엇을 바꿨는지 보이지 않는다)."""
    have = [_norm(s) for p in other for s in split_sents(p)]

    def changed(s):
        n = _norm(s)
        return not any(difflib.SequenceMatcher(None, n, h, autojunk=False).ratio() >= 0.85 for h in have)
    return ''.join('<p>' + ' '.join(f'<span class="{cls}">{E(s)}</span>' if changed(s) else E(s) for s in split_sents(p)) + '</p>' for p in paras)


def md(text):
    out, lst = [], []

    def inline(s):
        return re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', E(s))

    def flush():
        if lst:
            out.append('<ul>' + ''.join(f'<li>{inline(x)}</li>' for x in lst) + '</ul>')
            lst.clear()
    for para in re.split(r'\n\s*\n', text.strip()):
        for line in para.split('\n'):
            if line.startswith('- '):
                lst.append(line[2:])
                continue
            flush()
            if line.startswith('+++ '):   # 긴 참고 자료(윤문 지시 · 공통 자료)를 접어 두어 장 그림이 먼저 보이게 한다
                out.append(f'<details><summary>{inline(line[4:])}</summary>')
            elif line.strip() == '+++':
                out.append('</details>')
            elif line.startswith('## '):
                out.append(f'<h2>{inline(line[3:])}</h2>')
            elif line.startswith('### '):
                out.append(f'<h3>{inline(line[4:])}</h3>')
            elif line.strip():
                out.append(f'<p>{inline(line)}</p>')
        flush()
    return '\n'.join(out)


def old_no(n, sec):
    m = sec.get('옛장', {})
    if str(n) in m:
        return m[str(n)]
    for a, b, d in sec.get('옛장밀림', []):
        if a <= n <= b:
            return n + d
    return n


def deck_words(text):
    """덱 원고 → {장: [화면 글 줄]}. 「### 화면 내용」의 줄에서 노트 · 그림 파일 줄과 자리 숫자(「| 28.3,5.9,18」 같은 좌표) · 줄바꿈 자리(「 // 」)를 뺀다 —
    남은 줄이 같으면 그 장은 글은 그대로이고 간격 · 자리만 바뀐 것이다."""
    out = {}
    for m in re.finditer(r'^## SLIDE (\d+)[^\n]*\n(.*?)(?=^## SLIDE |\Z)', text, re.S | re.M):
        body = m[2].split('### 화면 구성')[0]
        lines = []
        for ln in body.splitlines():
            s = ln.strip()
            if not s or s.startswith(('###', '- 노트', '- 그림', '- 라벨', '- 유형')):
                continue
            s = re.sub(r'\s*\|\s*-?\d+(?:\.\d+)?(?:\s*,\s*-?\d+(?:\.\d+)?)+\s*$', '', s)
            s = re.sub(r'\s*//\s*', ' ', s)   # 「 // 」는 칸 안 줄바꿈 자리라 글이 아니라 간격이다
            s = re.sub(r'^-\s*', '', s)   # 원고의 목록 표시는 화면에 없는 글이다
            lines.append(s)
        out[int(m[1])] = lines
    return out


def screens_differ(sec, nums):
    """「화면바뀐장": "자동"」 — 같은 렌더 도구 · 같은 해상도로 그린 옛 · 새 장 그림을 견줘 눈에 띄게 다른 장만 고른다
    (밝기 차 48 넘는 점이 40개 넘으면 다름. 크기가 다르면 다름). 한쪽 그림이 없으면 멈춘다."""
    out = []
    for k in nums:
        ok = old_no(k, sec)
        if ok is None:
            continue
        a, b = Path(sec['옛그림']) / f's-{ok:02d}.png', Path(sec['새그림']) / f's-{k:02d}.png'
        if not (a.exists() and b.exists()):
            sys.exit(f'화면 자동 견주기: 그림 없음 — {a if not a.exists() else b}')
        ia, ib = Image.open(a).convert('L'), Image.open(b).convert('L')
        if ia.size != ib.size or sum(ImageChops.difference(ia, ib).point(lambda v: 255 if v > 48 else 0).histogram()[255:]) > 40:
            out.append(k)
    return out


def section(sec):
    new = blocks(read_src(sec['대본']))
    old = blocks(read_src(sec['옛대본'])) if sec.get('옛대본') else {}
    lo, hi = sec.get('장', [min(new), max(new)])
    if sec.get('화면바뀐장') == '자동':
        sec['화면바뀐장'] = screens_differ(sec, [k for n in sorted(new) if lo <= n <= hi for k in range(n, new[n][2] + 1)])
        print(f'{sec["이름"]}: 화면 바뀐 장 {sec["화면바뀐장"]}')
    mode, changed_screens = sec.get('꼴', '새로'), set(sec.get('화면바뀐장', []))
    deck = (deck_words(read_src(sec['옛덱'])), deck_words(read_src(sec['새덱']))) if sec.get('옛덱') and sec.get('새덱') else None
    parts, n_shown = [f'<section><h2 class="sec">{E(sec["이름"])}</h2>'], 0
    for n in sorted(k for k in new if lo <= k <= hi):
        title, paras, n_end = new[n]
        on = old_no(n, sec)
        ot, op = (old[on][0], old[on][1]) if on is not None and on in old else ('', [])
        same_text = '\n\n'.join(paras) == '\n\n'.join(op)
        # 고침 꼴이라도 장을 통째로 다시 쓴 장(옛 낭독과 닮은 정도가 절반 아래)은 낱말 전후가 뒤엉켜 읽을 수 없으므로 새로 꼴로 보인다
        rewritten = mode == '고침' and op and not same_text and difflib.SequenceMatcher(None, '\n'.join(op), '\n'.join(paras), autojunk=False).ratio() < 0.5
        covered = range(n, n_end + 1)   # 「## [SLIDE 39~40]」처럼 한 구간이 덮는 장 모두 — 뒷장 그림도 확정받을 화면이다
        screen_changed = any(k in changed_screens for k in covered)
        if (mode == '문장' or (mode == '고침' and sec.get('바뀐장만'))) and same_text and not screen_changed:
            continue
        n_shown += 1
        label = f'{n}' if n_end == n else f'{n}~{n_end}'
        tag = ''
        if on is None:
            tag = '<span class="tag new">새 장</span>'
        elif screen_changed:
            tag = '<span class="tag scr">화면 바뀜</span>'
        if mode == '고침' and not same_text and op:
            tag += '<span class="tag txt">' + ('낭독 새로 씀' if rewritten else '낭독 바뀜') + '</span>'
        changes = sentence_changes(op, paras) if mode == '문장' and op and not same_text else []
        if mode == '나란히' and not same_text:
            tag += '<span class="tag txt">낭독 바뀜</span>'
        if changes:
            tag += f'<span class="tag txt">문장 {len(changes)}곳</span>'
        rewritten = rewritten or (mode == '고침' and not op)   # 옛 판에 없는 새 장은 새 낭독만 보인다
        parts.append(f'<article id="s{sec.get("키", "")}{n}"><h3>{label}장 · {E(title)} {tag}</h3>')
        if mode == '문장':
            for prev, a, b, nxt in changes:
                pa, pb = two_lines(a, b)
                parts.append('<div class="chunk">'
                             + (f'<p class="ctx">{E(prev)}</p>' if prev else '<p class="ctx edge">(장 첫머리)</p>')
                             + (f'<p class="was"><span class="lab2">전</span>{pa}</p>' if a else '<p class="was"><span class="lab2">전</span><i>(없던 문장)</i></p>')
                             + (f'<p class="now"><span class="lab2">후</span>{pb}</p>' if b else '<p class="now"><span class="lab2">후</span><i>(뺌)</i></p>')
                             + (f'<p class="ctx">{E(nxt)}</p>' if nxt else '<p class="ctx edge">(장 끝 — 다음 장으로 이어짐)</p>')
                             + '</div>')
            if not op and not same_text:
                parts.append('<div class="say">' + ''.join(f'<p>{E(p)}</p>' for p in paras) + '</div>')
            for k in covered:
                ok = old_no(k, sec)
                nimg = img(Path(sec['새그림']) / f's-{k:02d}.png') if sec.get('새그림') else None
                if k in changed_screens:
                    oimg = img(Path(sec['옛그림']) / f's-{ok:02d}.png') if (ok and sec.get('옛그림')) else None
                    if deck:
                        a, b = deck[0].get(ok, []), deck[1].get(k, [])
                        if a == b:
                            parts.append('<p class="note">화면 글은 그대로이고, 간격 · 자리만 고쳤습니다.</p>')
                        else:
                            rows = []
                            for o2, x1, x2, y1, y2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
                                if o2 != 'equal':
                                    pa, pb = two_lines(' / '.join(a[x1:x2]), ' / '.join(b[y1:y2]))
                                    rows.append(f'<p class="was"><span class="lab2">전</span>{pa or "<i>(없던 글)</i>"}</p><p class="now"><span class="lab2">후</span>{pb or "<i>(뺌)</i>"}</p>')
                            parts.append('<div class="chunk scrtxt"><p class="ctx">화면 글이 바뀐 곳</p>' + ''.join(rows) + '</div>')
                    parts.append(f'<div class="two"><figure><img src="{oimg or ""}"><figcaption>{k}장 · 전 화면</figcaption></figure><figure><img src="{nimg or ""}"><figcaption>{k}장 · 후 화면</figcaption></figure></div>')
                elif nimg:
                    parts.append(f'<details><summary>{k}장 화면 보기(바뀌지 않음)</summary><img src="{nimg}"></details>')
            parts.append('</article>')
            continue
        for k in covered:
            ok = old_no(k, sec)
            nimg = img(Path(sec['새그림']) / f's-{k:02d}.png') if sec.get('새그림') else None
            oimg = img(Path(sec['옛그림']) / f's-{ok:02d}.png') if (k in changed_screens and ok and sec.get('옛그림')) else None
            cap = f'{k}장 · ' if n_end != n else ''
            if oimg and nimg:
                parts.append(f'<div class="two"><figure><img src="{oimg}"><figcaption>{cap}옛 화면</figcaption></figure><figure><img src="{nimg}"><figcaption>{cap}새 화면</figcaption></figure></div>')
            elif nimg:
                parts.append(f'<figure><img src="{nimg}">' + (f'<figcaption>{k}장</figcaption>' if cap else '') + '</figure>')
        if mode == '나란히':
            heads = f'<div class="lab">{E(sec.get("옛이름", "옛 판"))}</div><div class="lab">{E(sec.get("새이름", "새 판"))}</div>'
            if len(op) == len(paras):   # 옛 판 문단을 새 판 문단에 맞춰 둔 경우: 문단끼리 한 줄씩 나란히
                rows = ''.join(f'<div>{side([a], [b], "gone")}</div><div>{side([b], [a], "chg")}</div>' for a, b in zip(op, paras))
            else:
                rows = f'<div>{side(op, paras, "gone")}</div><div>{side(paras, op, "chg")}</div>'
            parts.append(f'<div class="two pair">{heads}{rows}</div>')
        elif mode == '새로' or rewritten:
            parts.append('<div class="say">' + ''.join(f'<p>{E(p)}</p>' for p in paras) + '</div>')
        else:
            if same_text:
                parts.append('<div class="say">' + ''.join(f'<p>{E(p)}</p>' for p in paras) + '</div>')
            else:
                parts.append('<div class="say">' + ''.join(f'<p>{x}</p>' for x in words_diff('\n\n'.join(op), '\n\n'.join(paras)).split('\n\n')) + '</div>')
        parts.append('</article>')
    parts.append('</section>')
    return '\n'.join(parts), n_shown


CSS = """
body{font-family:'Malgun Gothic',sans-serif;max-width:980px;margin:24px auto;padding:0 16px;color:#1d2433;line-height:1.75}
h1{font-size:26px} h2{margin-top:36px} h2.sec{border-bottom:3px solid #1d4f91;padding-bottom:6px}
article{border:1px solid #d9dee8;border-radius:10px;padding:14px 18px;margin:18px 0;background:#fff}
article h3{margin:0 0 10px;font-size:18px}
figure{margin:8px 0} img{max-width:100%;border:1px solid #ccd3df;border-radius:6px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:10px} figcaption{font-size:13px;color:#5b6575;text-align:center}
.say p{margin:8px 0} .old p{color:#5b6575;margin:6px 0}
del{background:#ffe1e1;color:#a11;text-decoration:line-through} ins{background:#dcf5dc;color:#11621a;text-decoration:none}
.tag{font-size:12px;border-radius:10px;padding:2px 8px;margin-left:6px;vertical-align:middle}
.new{background:#1d4f91;color:#fff} .scr{background:#f2b33d;color:#3a2a00} .txt{background:#e5ebf5;color:#1d4f91}
details{margin:8px 0} summary{cursor:pointer;color:#1d4f91} .whole{background:#f6f8fb;padding:10px 14px;border-radius:8px}
nav a{margin-right:14px}
.pair{align-items:start} .pair p{margin:8px 0} .lab{font-size:13px;font-weight:bold;color:#1d4f91;border-bottom:1px solid #d9dee8;margin-bottom:4px}
.chg{background:#fff1b8} .gone{background:#eceff4;color:#5b6575}
.chunk{border-left:4px solid #1d4f91;padding:2px 0 2px 12px;margin:14px 0} .chunk p{margin:4px 0}
.ctx{color:#6b7484;font-size:15px} .edge{font-style:italic;font-size:13px}
.was{background:#fff6f6;border-radius:6px;padding:4px 8px} .now{background:#f4fbf4;border-radius:6px;padding:4px 8px}
.lab2{display:inline-block;font-size:12px;font-weight:bold;color:#fff;background:#8a96a8;border-radius:8px;padding:0 7px;margin-right:8px}
.was .lab2{background:#c0392b} .now .lab2{background:#2e7d32}
.note{font-size:14px;color:#5b6575;margin:6px 0} .scrtxt{border-left-color:#f2b33d}
"""


def main():
    global GRIM
    cfg = json.loads(Path(sys.argv[1]).read_bytes().decode('utf-8'))
    if cfg.get('그림밖'):
        dst = Path(sys.argv[2])
        folder = dst.parent / f'{dst.stem}_그림'
        if folder.exists():
            for f in folder.glob('*.jpg'):
                f.unlink()
        folder.mkdir(parents=True, exist_ok=True)
        GRIM = (folder, folder.name)
    out = [f'<!doctype html><html lang="ko"><meta charset="utf-8"><title>{E(cfg["제목"])}</title><style>{CSS}</style><body><h1>{E(cfg["제목"])}</h1>']
    if cfg.get('머리'):
        out.append(md(Path(cfg['머리']).read_bytes().decode('utf-8')))
    out.append('<nav>' + ''.join(f'<a href="#sec{i}">{E(s["이름"])}</a>' for i, s in enumerate(cfg['편'])) + '</nav>')
    total = 0
    for i, sec in enumerate(cfg['편']):
        sec.setdefault('키', f'{i}-')
        body, k = section(sec)
        out.append(f'<a id="sec{i}"></a>' + body)
        total += k
        print(f'{sec["이름"]}: 장 {k}개')
    out.append('</body></html>')
    Path(sys.argv[2]).write_bytes('\n'.join(out).encode('utf-8'))
    print(f'만듦 {sys.argv[2]} — 장 {total}개, {Path(sys.argv[2]).stat().st_size // 1024} KB')


if __name__ == '__main__':
    main()
