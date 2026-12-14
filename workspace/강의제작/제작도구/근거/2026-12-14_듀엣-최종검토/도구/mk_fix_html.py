"""2회차 — 「정말 걸려서 고쳐야 하는 곳만」 보여 주는 HTML을 만든다(대본에는 넣지 않는다 — 제안).
사용(저장소 맨 위에서): python3 <이 파일> <출력.html>
- 앞 글: 지금 작업 폴더의 대본(윤문 전 판으로 되돌린 글).
- 뒤 글: 아래 PROPOSALS의 바꿈을 그 글에 적용한 것. 대본 파일은 건드리지 않는다.
- 색 표시와 「고칠 곳」 표 읽기는 mk_ba_html.py의 것을 그대로 쓴다.
"""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import mk_ba_html as B

E = B.E
ROW = re.compile(r'^\|\s*([a-z]{1,2}\d{4})\s*\|(.*?)\|(.*)\|\s*$')
# (큐, 파일, 편 이름, 'speech'|'op', [(앞, 뒤, 모두 바꿈?)], 무엇이 걸리나)
PROPOSALS = [
    ('wd0404', '06_2_실습_스키마짓기.md', '06-2', 'speech', [('request는 부탁,', 'request는 보낼 글,', False)],
     '이름이 섞입니다(틀린 사실은 아님). 지침 강사말.md가 이미 흠으로 적어 둔 것입니다: 「2회차 실습에서는 「부탁」 한 낱말이 Codex에 보내는 글과 LLM에 보내는 글을 함께 가리켰다.」 같은 편 wd0302는 LLM 쪽을 「LLM한테 보낼 글」이라 부릅니다.'),
    ('wd0807', '06_2_실습_스키마짓기.md', '06-2', 'speech', [('꼭 부탁한 대로만', '꼭 시킨 대로만', False)],
     '위와 같은 이름 섞임입니다(틀린 사실은 아님). 바로 다음 큐(wd0808)는 같은 일을 「시키지 않은 곳도 바뀔 수 있어요」라고 말합니다.'),
    ('g1608', '04덧_실습_포털쿼리보기.md', '04덧', 'speech', [('아래쪽 RETURN 줄에는', '아래쪽 RETURN부터는', False)],
     '화면과 말이 조금 어긋납니다. 화면에서 RETURN은 한 줄이 아니라 네 줄에 걸쳐 있고, 말이 짚는 「고장 유형 이름」은 RETURN 다음 줄에 있습니다. 조작 칸의 짚는 구절 「RETURN 줄에는」도 함께 바꿉니다.'),
    ('wb0803', '06_1_실습_바이브코딩모범패턴.md', '06-1', 'speech',
     [('스물여덟 줄이나 비어 있어요.', '스물여덟 줄이나 비어 있어요. 한계는 인터록이 걸리는 값이에요.', False)],
     '풀이가 늦습니다(틀린 말은 아님). 센서 표의 「한계」가 이 편에서 풀이 없이 처음 나옵니다. 풀이(「한계는 인터록이 걸리는 값」)는 다음 편 06-2 wd0203에 가서야 나옵니다. 2회차 이론과 실습 04 · 05에는 이 말이 없습니다.'),
    ('wd0403', '06_2_실습_스키마짓기.md', '06-2', 'op', [('210', '218', True)],
     '다섯 가운데 하나뿐인, 실제로 틀린 곳입니다. 말은 「218번째 줄」이고 지금 코드에서도 218줄인데, 조작 칸(화면에서 하는 일)만 옛 줄 번호 210입니다. 말이 아니라 조작 칸을 고칩니다. 녹화 때 Codex 답의 줄 번호를 보고 한 번 더 맞춥니다.'),
]


def cue_row(fname, cid):
    for line in (B.D / '실습대본/02회차' / fname).read_text(encoding='utf-8').split('\n'):
        m = ROW.match(line)
        if m and m[1] == cid:
            return m[2].strip(), m[3].strip()
    sys.exit(f'{cid}: 대본에 없다')


def main(out):
    cards = []
    for cid, fname, ep, kind, subs, why in PROPOSALS:
        speech, op = cue_row(fname, cid)
        old = speech if kind == 'speech' else op
        new = old
        for a, b, every in subs:
            assert (new.count(a) >= 1) if every else (new.count(a) == 1), (cid, a, new.count(a))
            new = new.replace(a, b)
        left, right = B.marked(old, new)
        what = '강사 말' if kind == 'speech' else '조작 칸(말이 아님)'
        cards.append(f'''<article class="cue" id="{cid}">
<header><span class="cid">{cid}</span><span class="sec">{ep} · {what}</span></header>
<p class="why"><span class="label">걸리는 것</span>{E(why)}</p>
<div class="ba">
<div class="col before"><h4>지금 대본</h4><p>{left}</p></div>
<div class="col after"><h4>이렇게만 고침</h4><p>{right}</p></div>
</div>
</article>''')
    fixes = B.fix_rows()
    fix_cards = []
    for where, what, how in fixes:
        kind = ('src', '원본 고침') if '원본 고침' in what else ('name', '이름 맞춤') if ('이름 맞춤' in what or '이름만 다름' in what) else ('rec', '찍은 편') if '찍은 편' in where else ('', '')
        pill = f'<span class="pill {kind[0]}">{kind[1]}</span>' if kind[0] else ''
        fix_cards.append(f'''<article class="fix {kind[0]}">
<h3>{pill}{B.md_inline(where)}</h3>
<dl><dt>무엇이 왜 걸리나</dt><dd>{B.md_inline(what)}</dd><dt>어떻게 고치면 좋겠나</dt><dd>{B.md_inline(how)}</dd></dl>
</article>''')
    style = re.search(r'<style>.*?</style>', B.TEMPLATE, re.S)[0].replace('</style>', EXTRA_CSS + '</style>')
    page = re.sub(r'\[\[(.+?)\]\]', r'<mark>\1</mark>', PAGE)
    page = page.replace('@@STYLE@@', style).replace('@@CARDS@@', '\n'.join(cards)) \
        .replace('@@N@@', str(len(cards))).replace('@@FIXN@@', str(len(fixes))).replace('@@FIXES@@', '\n'.join(fix_cards))
    Path(out).write_text(page, encoding='utf-8')
    print(f'고칠 큐 {len(cards)}개, 고칠 곳 {len(fixes)}줄 → {out}')


EXTRA_CSS = '''
.chain{margin:0;padding:0;list-style:none;display:flex;flex-direction:column;gap:10px;counter-reset:st;max-width:820px}
.chain li{counter-increment:st;background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:12px 16px 12px 52px;position:relative}
.chain li::before{content:counter(st);position:absolute;left:14px;top:12px;width:26px;height:26px;border-radius:50%;background:var(--accent);color:var(--surface);font-family:var(--mono);font-size:14px;display:flex;align-items:center;justify-content:center}
.chain li.bad{border-left:5px solid var(--crit)}
.chain b{font-family:var(--display)}
.answer{background:var(--surface);border:2px solid var(--accent);border-radius:10px;padding:16px 20px;max-width:820px;display:flex;flex-direction:column;gap:8px}
.answer h3{font-size:18px}
'''

PAGE = '''<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>2회차 변경 전 · 변경 후</title>
<meta name="claude:search" content="강의 2회차 실습 대본 검토 결과입니다. 윤문은 물리고 대본을 원래 글로 되돌린 뒤, 정말 걸려서 고쳐야 하는 다섯 곳만 변경 전과 변경 후로 나란히 놓고 바뀐 낱말에 색을 입혔습니다. 07 실습 랩의 쓴다 관계가 이론과 어긋나게 된 원인과 랩과 대본 가운데 어디를 고쳐야 하는지, 찍은 편에서 찾은 곳, 원본을 고쳐야 하는 곳의 목록이 함께 있습니다.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@500&family=IBM+Plex+Sans+KR:wght@500;600;700&family=Noto+Sans+KR:wght@400;500;700&display=swap">
@@STYLE@@
</head>
<body>
<main>
<header>
<h1>2회차 — 되돌린 뒤, 정말 고칠 곳만</h1>
<p class="lede">윤문은 물렸습니다. 실습 네 편(06-1 · 06-2 · 06-2덧 · 04덧) 대본은 윤문 전 글로 되돌려 저장소에 올렸습니다. 아래는 다시 세어 본 결과와, 물으신 07의 원인입니다. 2026-12-14.</p>
<div class="facts">
<div><b>102 / 112</b><span>윤문이 말을 바꿨던 큐 (전부 되돌림)</span></div>
<div><b>@@N@@곳</b><span>그 가운데 정말 걸리는 것을 바로잡은 곳</span></div>
<div><b>0곳</b><span>내용이 틀린 사실을 바로잡은 곳</span></div>
<div><b>랩</b><span>07에서 고쳐야 하는 쪽 (대본은 랩을 따라감)</span></div>
</div>
<p class="key">색 읽는 법: <del>빨간 낱말</del>이 빠지는 말, <ins>초록 낱말</ins>이 들어가는 말입니다. 서로 <mark>어긋나는 말</mark>은 노랗게 칠했습니다. 색이 없는 말은 그대로입니다.</p>
</header>

<nav aria-label="차례">
<a href="#count">몇 개였나</a>
<a href="#real-fixes">고칠 곳 <span>@@N@@</span></a>
<a href="#cause-07">07 원인</a>
<a href="#where-07">어디를 고치나</a>
<a href="#recorded">찍은 편</a>
<a href="#fix-list">원본 목록 <span>@@FIXN@@</span></a>
</nav>

<section id="count">
<h2>잘못된 것을 바로잡은 것은 몇 개였나</h2>
<p class="note">윤문은 큐 112개 가운데 102개의 말을 바꿨습니다. 원래 글과 하나씩 다시 맞춰 보니, 원래 글에 정말 걸리는 데가 있어서 바로잡은 것은 <strong>강사 말 4큐와 조작 칸 1곳</strong>뿐이었습니다. 그것도 이름이 섞이거나 화면과 말이 조금 어긋나는 작은 것들이고, 내용이 틀린 사실을 바로잡은 곳은 하나도 없었습니다.</p>
<ul class="plain">
<li><strong>실제로 틀린 것 1곳:</strong> 06-2 wd0403의 조작 칸 줄 번호(210, 말과 코드는 218). 강사 말이 아니라 조작 칸입니다.</li>
<li><strong>이름이 섞인 것 2큐:</strong> 06-2 wd0404 · wd0807. LLM에 보내는 글을 「부탁」이라 부른 곳입니다.</li>
<li><strong>화면과 말이 조금 어긋난 것 1큐:</strong> 04덧 g1608의 「RETURN 줄에는」.</li>
<li><strong>풀이가 늦은 것 1큐:</strong> 06-1 wb0803의 「한계」.</li>
</ul>
<p class="note">나머지 98큐는 틀린 데 없는 문장을 나누고, 말끝을 바꾸고, 덧말을 붙인 것이었습니다. 이미 여러 번 다듬은 글에 할 일이 아니었습니다. 그래서 전부 되돌렸습니다.</p>
<p class="note">이번 검토에서 찾은 진짜 틀린 것 두 가지(07 랩의 쓴다 N 대 1, 찍은 이론 03의 두 행과 3행)는 윤문이 손댄 글 밖에 있습니다. 말로는 고칠 수 없고 원본을 고쳐야 합니다.</p>
</section>

<section id="real-fixes">
<h2>정말 고칠 곳 @@N@@ — 제안 (대본에는 아직 넣지 않음)</h2>
<p class="note">원래 문장은 그대로 두고 걸리는 낱말만 바꾼 안입니다. OK하시면 이것만 대본에 넣겠습니다.</p>
@@CARDS@@
</section>

<section id="cause-07">
<h2>07 — 어떻게 된 일인가 (원인)</h2>
<p class="note">물으신 것: 「랩 자체가 잘못된 거야, 아니면 말이 다를 뿐이야」. 쓴다(USES_PART) 관계는 <strong>랩이 잘못됐습니다.</strong> 대본은 그 랩 화면을 읽은 것이라 랩을 따라 틀렸습니다. 차례로 보면 이렇습니다.</p>
<ol class="chain">
<li><b>이미 찍은 이론 01이 가르친 것.</b> 「이 쿨러 팬은 [[팬 베어링도 쓰고 팬 축 씰도 써요]] … 어느 쪽에 서도 반대쪽이 여러 개라서, 쓴다는 [[N 대 M]]입니다.」 카디널리티는 「많아야 몇 개인지」라고도 가르쳤습니다.</li>
<li><b>랩의 원자료에는 그 사실이 없습니다.</b> 구성 요소 표에 교체부품 칸이 하나뿐이라, 35줄 모두 구성 요소 하나에 부품이 [[많아야 하나]]입니다. 예비 부품 표에 「팬 축 씰」도 없습니다. 자료 자체는 깨진 것이 아닙니다.</li>
<li class="bad"><b>랩의 기준 파일이 LLM에게 자료에서 세라고 시킵니다.</b> 기준 줄: 「관계는 … [[양쪽 끝에서 세어]] 몇 대 몇인지 적는다.」 자료에 보이는 대로 세면 쓴다는 [[N:1]]이 됩니다. 이론은 「지금 보이는 개수가 아니라 많아야 몇 개」인데, 기준이 그 말을 하지 않습니다. <strong>여기가 뿌리입니다.</strong> (초안을 실제로 다시 받아 본 것은 아닙니다. LLM 호출이라 하지 않았고, 기준 줄 · 자료 · 아래 정답 스키마로 미루어 본 것입니다.)</li>
<li class="bad"><b>07이 모두에게 미리 넣어 주는 스키마가 그 초안을 그대로 굳혔습니다.</b> 랩 코드의 정답 스키마(「06-2 강사의 마지막 초안」): <code>USES_PART,Component,Part,[[N:1]],구성 요소는 갈아 끼울 [[부품 하나를 쓴다]]</code>. 초안의 N:1이 정답 자리에 앉았습니다.</li>
<li><b>07 대본은 그 랩 화면을 읽은 말입니다.</b> wn0307: 「스키마에서는 구성 요소 하나가 [[부품 한 가지를 쓰는데]], 하나로 합쳐진 주 펌프에는 부품이 두 가지 이어졌거든요.」 화면이 그렇게 나오니 말도 그렇게 됐습니다.</li>
</ol>
<p class="note">이 랩의 앞 판은 이론과 같았습니다. 앞 판 정답은 쓴다가 N:M이었고, Codex에 보내는 부탁에도 「개수는 지금 보이는 게 아니라 앞으로 이어질 수 있는 걸로 할게 … 구성 요소랑 부품 사이는 N:M으로 해 줘」가 있었습니다. 앞 판의 시험 코드에도 「참조 답은 이론대로 N:M이다. 지금 자료에서 센 N:1로 적어도 받는다」고 적혀 있습니다. 랩을 지금의 기능 판으로 다시 짜면서(12월 9일) 「앞으로 이어질 수 있는 개수」라는 말이 빠지고 N:1이 정답 자리에 들어갔습니다.</p>
</section>

<section id="where-07">
<h2>랩과 대본 가운데 어디를 고치나</h2>
<div class="answer">
<h3>랩을 고칩니다. 대본은 그 뒤에 랩 화면을 따라 맞춥니다. 찍은 이론은 그대로 둡니다.</h3>
<ol class="plain">
<li><strong>랩 기준 줄</strong>(<code>reference/session2_feature_answers.py</code>의 CRITERIA): 「양쪽 끝에서 세어」에 「지금 자료에 보이는 개수가 아니라 이어질 수 있는 개수로」를 넣습니다. 뿌리를 고치는 곳입니다.</li>
<li><strong>07이 미리 넣는 스키마</strong>(같은 파일 SCHEMA의 relations.csv): <code>USES_PART</code>를 <code>N:M</code>으로, 까닭 글도 「구성 요소는 부품을 여럿 쓸 수 있고 한 부품을 여러 구성 요소가 쓴다」 쪽으로 바꿉니다.</li>
<li><strong>랩 묶음 다시 만들기.</strong> 이미 만들어 둔 2회차 랩 묶음(통합반 · 실전반 산출물의 <code>graph-lab/data/model/relations.csv</code>)에도 N:1이 들어 있어, 원본을 고친 뒤 다시 만들어야 합니다.</li>
<li><strong>PC에서 다시 돌려 화면 확인.</strong> 07의 「넣기 전 검증」에서 부품 쪽 위반은 사라지고 구성 요소 쪽 위반(wn0306)만 남을 것으로 보입니다. 돌려 보지는 못했습니다.</li>
<li><strong>07 대본</strong> wn0307(부품 쪽 위반을 읽는 말)과 wn0105를 새 화면에 맞춥니다. 이건 랩이 고쳐진 뒤 새 화면을 보고 고칠 안을 페이지로 먼저 보여 드리겠습니다.</li>
</ol>
<p>1~4는 랩 코드라 PC에서 고치고 시험하셔야 합니다. 06-2의 초안을 다시 받는 것은 LLM 호출이라 저는 하지 않았습니다.</p>
</div>
<article class="verdict name">
<h3><span class="pill name">틀린 것 아님 · 이름만 맞춤</span>센서 관계 이름 HAS_SENSOR</h3>
<div class="pair">
<div class="q"><h4>찍은 이론 01 · 실습 04</h4><p>「구성 요소에서 센서 쪽으로, [[감시된다]]라는 이름으로 잇자고 정한 것이에요.」 「감시된다를 영어로 [[MONITORED_BY]]라고 적었습니다.」</p></div>
<div class="q"><h4>07 랩의 스키마</h4><p><code>[[HAS_SENSOR]],Component,Sensor,1:N,센서는 구성 요소에 붙는다</code></p></div>
</div>
<p>방향과 개수는 같고 이름만 다릅니다. 랩 쪽 이름을 MONITORED_BY로 맞춥니다. 찍은 편, 1회차부터 쓰는 포털 그래프, 5회차 랩이 모두 그 이름이라 다시 찍을 것이 없습니다. HAS_SENSOR는 2회차 기능 랩의 정답 파일, 2회차 그래프 랩 안내 글, 4회차 자료 코드, 07 · 07덧 대본에 쓰여 있어 함께 바꿔야 합니다.</p>
</article>
</section>

<section id="recorded">
<h2>이미 찍은 편에서 찾은 곳</h2>
<article class="verdict src">
<h3><span class="pill src">숫자가 어긋남</span>이론 03, 50장과 60장 — 2호기의 구성 요소가 몇 개인가</h3>
<div class="pair">
<div class="q"><h4>50장 (표에서 찾기)</h4><p>「첫 번째 조인을 하면 구성 요소 테이블에서 [[두 행]]이 맞아요. [[오일 쿨러 행에도 쿨러 팬 행에도]] 2호기의 설비 코드가 적혀 있으니까요.」</p></div>
<div class="q"><h4>60장 (그래프에서 찾기)</h4><p>「그래서 [[3행]]입니다. … [[주 펌프, 쿨러 팬, 오일 쿨러]]입니다.」</p></div>
</div>
<p>같은 2호기인데 한쪽은 둘, 한쪽은 셋입니다. 둘이 함께 맞을 수 없어 한쪽을 고쳐야 합니다. 어느 쪽을 고칠지는 정해 주세요.</p>
</article>
<article class="verdict name">
<h3><span class="pill name">둘 다 맞음 · 잇는 말 없음</span>실습 05 k0303과 이론 03 57장</h3>
<div class="pair">
<div class="q"><h4>실습 05 k0303 (식별자 <code>asset:hyd-01</code>)</h4><p>「[[쌍점 앞]]의 영어 낱말은 설비라는 뜻입니다. 이 노드의 [[클래스]]를 영어로 적어 둔 거예요.」</p></div>
<div class="q"><h4>이론 03 57장 (Cypher)</h4><p>「[[쌍점 뒤]]에는 [[레이블]]을 적습니다.」</p></div>
</div>
</article>
<article class="verdict name">
<h3><span class="pill name">부딪혀 들릴 수 있음</span>「가상」 — 1회차 실습 06 v0631과 2회차 실습 05 k0601</h3>
<div class="pair">
<div class="q"><h4>1회차</h4><p>「여기 설비 세 대는 컴퓨터 안에서 도는 [[가상 설비]]예요.」</p></div>
<div class="q"><h4>2회차</h4><p>「맨 위 [[가상 값에 아니요]]라고 적힌 건, 이 센서가 [[설비에 실제로 달려 있다]]는 뜻이에요.」</p></div>
</div>
</article>
<article class="verdict name">
<h3><span class="pill rec">영상에서 확인</span>실습 05 k0103 — 화면 글과 말</h3>
<div class="pair">
<div class="q"><h4>조작 칸이 적은 화면 문장</h4><p>「AI가 판단할 때 읽는 [[온톨로지]]입니다.」</p></div>
<div class="q"><h4>강사 말</h4><p>「1회차에는 이것을 [[지식 그래프]]라고 불렀어요.」</p></div>
</div>
</article>
</section>

<section id="fix-list">
<h2>원본을 봐야 하는 곳 — 말로 고칠 수 없는 것</h2>
<p class="note">덱 화면, Codex에 보내는 부탁 글, 랩 코드처럼 강사 말로 고칠 수 없는 것입니다. 저장소 <code>기록.md</code>의 「고칠 곳」 표와 같습니다. 빨간 줄은 원본이 틀려 고쳐야 하는 것, 청록 줄은 이름 맞춤, 노란 줄은 찍은 편입니다.</p>
@@FIXES@@
</section>

<footer>물린 윤문 판의 전후는 저장소 <code>윤문준비/02회차/전후/2회차_변경전후.html</code>에 남아 있습니다. 이 문서는 <code>도구/mk_fix_html.py</code>가 만듭니다.</footer>
</main>
</body>
</html>
'''

if __name__ == '__main__':
    main(sys.argv[1])
