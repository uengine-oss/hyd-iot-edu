"""학생 실습 가이드 틀 — 원고 파일(`N-M_이름.py`)이 이 틀을 불러 한 파일 HTML을 만든다. 본보기 원고는 같은 폴더의 `2-2_지식지도탐색.py`(사진) · `7-1_퀴즈에이전트.py`(명령 · 실행 결과)다.

사용자가 실물을 보고 확정한 모양이다(2026-12-14 「좋아」 — 개편 기록의 파란 판). 모든 단계가 같은 자리 · 같은 순서다:
왼쪽 = 번호와 제목 → 설명(say) → 할 일(do, 색 줄 하나) → 복사 칸(paste) → 정답 보기(answer) → 조심(care) · 참고(tip), 오른쪽(side) = 같은 너비의 그림이나 명령 창.
단계에서 눈에 띄는 것은 할 일 하나다. 색은 저마다 맡은 일이 있다 — 파랑은 머리 · 할 일 · 단추 · 목차, 노란빛 주황은 번호, 빨강은 그림의 누르거나 볼 곳, 옅은 노랑은 조심할 것.
시간 · 진행 단추 · 끝맺는 말 · 스크롤에 따라오는 글은 두지 않는다. 글은 강사가 옆에서 해 주는 말이다.
창을 오가는 가이드는 할 일에 창 이름을 함께 적는다(2026-12-23 특강에서 학생이 지금 어느 창인지 몰라 따라오지 못했다 — 「가이드」 「못 따라온 자리」). 첫 창 이름은 단계 맨 위에 보이고, 한 단계 안에서 창이 바뀌면 바뀐 줄 앞에만 다시 보인다. 복사 칸과 정답 보기는 그것을 쓰는 줄 바로 아래에 선다.
창 이름을 쓰는 가이드는 글 모양이 따로 있다(CSS_MORE — 2026-12-23 4회차 가이드를 본 사용자 「살짝 뭔가 어지럽다 글부분이 폰트랑 좀 더 신경써봐」, 고친 판을 보고 「이대로 확정」). 글꼴을 파일 안에 넣어 어느 PC에서나 같게 보이고, 할 일은 문장마다 갈라 시키는 말(…요.)만 굵게, 곁들이는 말(…다.)은 그 아래 보통 글씨로 선다. 그래서 할 일 줄에는 누를 것을 「…하세요.」로, 기다림 · 결과는 「…합니다.」로 적는다. Codex에게 정해 줄 기준이 여럿이면 설명(say)에 줄글로 잇지 않고 오른쪽 표로 둔다.

쓰는 법: g = Guide('2-2', '지식 지도 탐색', 머리 한두 문장, 준비) → g.group('목차 묶음') → g.step(제목, 설명, 할 일, [오른쪽 …], paste=…, answer=…, care=…, tip=…) → g.main()
- 창 이름: do를 [('VS Code · 아래쪽 터미널', '할 일'), ('브라우저 · 노션', '할 일') …]로 적는다(글 하나로 적으면 창 이름 없이 전과 같은 모양이다). 복사 칸 · 정답 보기를 첫 줄이 아닌 줄에서 쓰면 그 줄에 셋째 값 True를 적는다.
- 첫머리: Guide(…, done=['셀 수 있는 완성 기준' …], goal=shot(…))이면 준비 칸에 「다 하면」과 완성된 화면이 함께 선다.
- 아직 못 찍은 화면: later('무슨 화면 — 어디에 테두리')를 shot 자리에 둔다. 견본에만 보이는 빈 자리이고, 가이드검사가 남은 자리를 센다. 하나라도 남은 가이드는 학생에게 내지 않는다.
- 영상 두 편이 한 쪽을 나눠 쓰면 g.part('7-3 오후')로 본문과 목차에 가르는 줄을 둔다.
- 글 안 표시: **굵게** · `코드` · [누를 이름](할 일 줄에서 단추처럼 보인다) · [글](https://주소)(새 창으로 열린다).
- paste: 글 하나, 또는 여럿이면 (('제목', '글'), …)처럼 이름을 붙인 튜플. answer: 정답 보기에 넣을 글들(코딩 랩의 부탁 글 — 사람 눈에만 접어 둔다). say · tip은 글 하나나 여럿.
- 오른쪽: shot(사진, (x1, y1, x2, y2) 자르기, [(x1, y1, x2, y2) 빨간 테두리 …], '무슨 화면') · term(명령이나 쿼리, 나온 결과, kind — 터미널이 아니면 'Browser') · table((왼쪽, 오른쪽), …) · file(파일 이름, 글).
  모든 단계에 오른쪽이 있다(가이드검사가 빈 오른쪽을 잡는다).
- 코딩 랩 가이드처럼 한 랩의 단계를 이어 쓰는 쪽(실전반 추가 단계)은 Guide(…, start=첫 번호)로 번호를 잇는다. 생성기가 쓰는 길은 html() — 파일로 쓰지 않고 글을 돌려준다.
- 실행: <py> <원고>.py --나갈곳 <폴더>. 자르기나 테두리가 사진 밖이면 그 단계를 대며 멈춘다. 다 만든 뒤 `가이드검사.py <html>`로 본다.
"""
import argparse, base64, html, io, re, sys
from pathlib import Path
from PIL import Image

COLOR = dict(c='#1d55c4', d='#173f94', s='#eaf1fe', l='#cfdffb', n='#ffb938', k='#14213d')   # c 메인 파랑 · d 짙은 파랑 · s 할 일 바탕 · l 옅은 선 · n 번호 바탕 · k 번호 글자
MOTIF = {}
exec((Path(__file__).resolve().parents[1] / 'notion-design/표지만들기.py').read_text(encoding='utf-8').split('def page(')[0].replace("H = Path(__file__).resolve().parent / 'assets/v2'", ''), MOTIF)   # 노션 표지와 같은 그림

CSS = '''
*{box-sizing:border-box}
body{margin:0;background:#f3f6fa;color:#39424f;font:17px/1.7 Pretendard,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;letter-spacing:-.01em;word-break:keep-all;overflow-wrap:anywhere;-webkit-text-size-adjust:100%}
header{background:linear-gradient(100deg,#1a47a6,var(--c));color:#fff}header>div{max-width:1300px;margin:0 auto;padding:34px 32px;display:flex;align-items:center;gap:40px}header .h{flex:1;min-width:0}header em{display:inline-block;font:600 17px/1 Bahnschrift,"DIN Alternate","Segoe UI",sans-serif;background:var(--n);color:var(--k);border-radius:6px;padding:6px 10px 5px}
h1{font-size:32px;line-height:1.3;letter-spacing:-.03em;margin:12px 0 8px}header p{margin:0;font-size:17px;line-height:1.65;color:#ffffffd9;max-width:38em;text-wrap:pretty}header svg{height:124px;width:auto;flex:none}
.page{max-width:1300px;margin:0 auto;padding:32px 32px 96px;display:grid;grid-template-columns:204px minmax(0,1fr);gap:44px}
nav{position:sticky;top:32px;align-self:start;max-height:calc(100vh - 64px);overflow:auto;font-size:15px;line-height:1.45}
nav b{display:block;margin:20px 0 6px;padding-left:10px;font-size:13.5px;color:#8892a0}nav b:first-child{margin-top:6px}
nav a{display:grid;grid-template-columns:20px 1fr;gap:8px;padding:6px 10px;border-radius:7px;color:#5a6474;text-decoration:none}nav a .num{text-align:right;color:#9aa4b2;font-variant-numeric:tabular-nums}nav a:hover{color:var(--c)}nav a.now{background:#fff;color:var(--c);font-weight:700;box-shadow:0 1px 3px #1a2b4a1f}nav a.now .num{color:var(--c)}
.ready{background:#fff;border:1px solid #e1e7ef;border-radius:12px;padding:14px 28px;margin:0 0 16px;box-shadow:0 1px 2px #1a2b4a0a}.ready b{color:var(--c);margin-right:14px}
.step{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.12fr);gap:36px;align-items:start;background:#fff;border:1px solid #e1e7ef;border-radius:12px;padding:28px;margin:0 0 16px;scroll-margin-top:16px;box-shadow:0 1px 2px #1a2b4a0a}
h2{font-size:21px;line-height:1.4;letter-spacing:-.02em;color:#1a212c;margin:0 0 12px;display:flex;gap:10px}h2 .num{flex:none;min-width:25px;height:25px;margin-top:2px;border-radius:7px;background:var(--n);color:var(--k);font-size:14px;font-weight:700;letter-spacing:0;display:grid;place-items:center}
p{margin:0 0 10px;text-wrap:pretty}.nb{white-space:nowrap}b{color:#1a212c}.txt>:last-child{margin-bottom:0}.side{display:grid;grid-template-columns:minmax(0,1fr);gap:12px}.side>*{margin:0}
.do{background:var(--s);border-radius:9px;padding:13px 16px;margin:16px 0 12px;line-height:1.85;color:#1a212c;font-weight:600}.do u{text-decoration:none;background:#fff;border:1px solid var(--l);border-bottom-width:2px;border-radius:6px;padding:1px 8px 0;margin:0 1px;color:var(--c);font-weight:700;white-space:nowrap}
.copy{display:flex;align-items:stretch;border:1px solid #d5dae1;border-radius:9px;overflow:hidden;margin:0 0 12px;background:#fff}.copy pre{flex:1;min-width:0;margin:0;padding:10px 16px;font:inherit;color:#1a212c;white-space:pre-wrap;overflow-wrap:anywhere}
.copy .nm{flex:none;width:92px;padding:10px 0 10px 16px;color:#66707f;font-size:15.5px}.copy .nm+pre{padding-left:0}main a{color:var(--c);font-weight:600;text-underline-offset:3px}.cp{flex:none;width:68px;border:0;background:var(--c);color:#fff;font:600 14.5px/1.4 inherit;font-family:inherit;cursor:pointer}.cp:hover{background:var(--d)}.url pre{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.copies{border:1px solid #d5dae1;border-radius:9px;overflow:hidden;margin:0 0 12px}.copies .copy{border:0;margin:0;align-items:center}.copies .copy+.copy{border-top:1px solid #e6eaee;border-radius:0}.copies .nm{align-self:flex-start}.copies .cp{width:54px;margin-right:10px;padding:5px 0;border-radius:6px;background:var(--s);color:var(--c)}.copies .cp:hover{background:var(--l)}
.tip{font-size:15.5px;line-height:1.65;color:#66707f}.care{font-size:15.5px;line-height:1.65;background:#fff6e3;color:#6d4300;border-radius:9px;padding:10px 16px 10px 42px;position:relative}.care::before{content:'!';position:absolute;left:14px;top:13px;width:19px;height:19px;border-radius:50%;background:#e59a00;color:#fff;font:700 13px/19px "Segoe UI",sans-serif;text-align:center}.care b{color:#6d4300}
code{font:.92em Consolas,"Malgun Gothic",monospace;background:#eef1f4;color:#1a212c;border-radius:5px;padding:2px 6px;letter-spacing:0}
.shot{position:relative;display:block;width:100%;padding:0;border:0;border-radius:9px;overflow:hidden;background:#fff;cursor:zoom-in;aspect-ratio:var(--w)/var(--h)}
.shot::after{content:'';position:absolute;inset:0;border:1px solid #d5dae1;border-radius:9px;pointer-events:none}
.shot img{position:absolute;max-width:none;width:calc(var(--W)/var(--w)*100%);left:calc(var(--x)/var(--w)*-100%);top:calc(var(--y)/var(--h)*-100%)}
.shot i{position:absolute;border:3px solid #e02020;border-radius:8px;left:calc((var(--a) - var(--x))/var(--w)*100%);top:calc((var(--b) - var(--y))/var(--h)*100%);width:calc(var(--c1)/var(--w)*100%);height:calc(var(--d1)/var(--h)*100%)}
.term{border-radius:9px;overflow:hidden;background:#1a202b;color:#c3ccd9}.term .copy{border:0;border-radius:0;margin:0;background:#262e3c}.term .copy pre{font:600 15.5px/1.6 Consolas,"Malgun Gothic",monospace;letter-spacing:0;color:#fff}.term .cp{background:none;border-left:1px solid #3a4456;color:#c3ccd9}.term .cp:hover{background:#333d4f}
.term .out{margin:0;padding:14px 16px;font:15px/1.7 Consolas,"Malgun Gothic",monospace;letter-spacing:0;white-space:pre-wrap;overflow-wrap:anywhere}
table{width:100%;border-collapse:separate;border-spacing:0;border:1px solid #d5dae1;border-radius:9px;overflow:hidden;font-size:16px;line-height:1.6}th,td{text-align:left;vertical-align:top;padding:10px 16px;border-top:1px solid #e6eaee}tr:first-child>*{border-top:0}th{width:33%;background:#f3f7fe;color:#1a212c;font-weight:700}
.file{border:1px solid #d5dae1;border-radius:9px;overflow:hidden;background:#fff}.file b{display:block;padding:8px 16px;background:#f3f7fe;border-bottom:1px solid #e6eaee;font:600 14.5px/1.5 Consolas,"Malgun Gothic",monospace;letter-spacing:0;color:#1a212c}.file pre{margin:0;padding:12px 16px;font:14.5px/1.7 Consolas,"Malgun Gothic",monospace;letter-spacing:0;color:#39424f;white-space:pre-wrap;overflow-wrap:anywhere}
details{border:1px solid #d5dae1;border-radius:9px;margin:0 0 12px}summary{cursor:pointer;padding:10px 16px;color:var(--c);font-weight:600}details>div{padding:0 12px 1px}details .copy pre{font-size:16px;line-height:1.65}
dialog{border:0;padding:0;background:none;max-width:none;max-height:none;width:100vw;height:100vh}dialog[open]{display:grid;place-items:center}dialog::backdrop{background:#0d1219e0}dialog .shot{--x:0!important;--y:0!important;--w:var(--W)!important;--h:var(--H)!important;width:min(97vw,calc(95vh*var(--W)/var(--H)));cursor:zoom-out}
:focus-visible{outline:3px solid #7fb2f5;outline-offset:2px}
@media(max-width:1080px){.page{display:block;padding:20px 20px 64px}nav{display:none}header>div{padding:28px 24px}.step{gap:24px;padding:22px}}
@media(max-width:680px){body{font-size:16.5px}header svg{display:none}h1{font-size:26px}.page{padding:12px 12px 48px}.step{display:block;padding:20px 18px}.side{margin-top:16px}.ready{padding:14px 18px}.ready b{display:block}}
@media print{nav,.cp{display:none!important}.page{display:block}.step{break-inside:avoid}}
'''
# 창 이름 · 완성 기준 · 가르는 줄 · 못 찍은 자리를 쓰는 가이드에만 글꼴과 함께 붙인다 — 쓰지 않는 가이드는 글자 하나 바뀌지 않는다
CSS_MORE = '''
body{font-family:GuideSans,"Malgun Gothic",sans-serif;letter-spacing:-.005em;color:#36404d}
header>div{max-width:1400px}header em{font-family:inherit;font-weight:700;letter-spacing:0}h1{letter-spacing:-.02em}
.page{max-width:1400px;grid-template-columns:200px minmax(0,1fr)}nav{font-size:14.5px}nav b{font-size:13px}
.step,.ready.goal{grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:40px}.step{padding:32px}
.at{display:block;color:var(--c);font-size:14.5px;line-height:1.5;font-weight:700;letter-spacing:0}.txt>.at{margin:0 0 5px}
h2{font-size:22px;letter-spacing:-.015em;margin:0 0 14px}p{margin:0 0 12px}
code{font:500 .95em GuideSans,"Malgun Gothic",sans-serif;background:#eff2f6;border-radius:4px;padding:1px 4px}
.todo{background:#f1f5fd;border-radius:10px;padding:20px 22px;margin:20px 0 16px}.todo .do{background:none;border-radius:0;padding:0;margin:0;line-height:1.65;font-weight:400;color:#1a212c}
ol.do{list-style:none;display:grid;gap:14px}.todo ol.do .at{margin:0 0 4px}ol.do li.go{border-top:1px solid #d7e2f7;padding-top:14px}
.do .a,.do .i{display:block}.do .a{font-weight:600}.do .a+.a{margin-top:6px}.do .i{margin-top:3px;font-size:15.5px;color:#56616f}.do .i+.a{margin-top:10px}.do .n{display:block}
.do u{border:1px solid #c6d2e6;border-radius:5px;padding:0 7px 1px;margin:0 1px;color:#1a212c;font-weight:600}.todo code{background:#e0e8f7}
.todo .copy,.todo .copies,.todo details{margin:14px 0 0}.copy .nm{width:104px}.todo details{background:#fff}.todo .copy+ol.do,.todo .copies+ol.do,.todo details+ol.do{margin-top:16px}
details.answer>div{padding:0}details.answer .copy{display:grid;grid-template-columns:1fr auto;align-items:center;border:0;border-top:1px solid #e1e7f0;border-radius:0;margin:0;padding:12px 16px 16px;background:none}details.answer .copy::before{content:'';color:#56616f;font-size:14.5px;font-weight:600}details.answer .copy:not(:only-child)::before{content:'첫 번째 글'}details.answer .copy:nth-child(2)::before{content:'두 번째 글'}details.answer .copy:nth-child(3)::before{content:'세 번째 글'}details.answer .copy:nth-child(4)::before{content:'네 번째 글'}
details.answer .copy pre{grid-area:2/1/3/3;padding:8px 0 0;font-size:16px;line-height:1.7}details.answer .cp{grid-area:1/2;width:auto;padding:6px 16px;border-radius:6px}
.tip{line-height:1.7;color:#56616f;margin:0 0 8px}.care{line-height:1.7;margin:0 0 14px}
table{font-size:15.5px}th{width:30%;background:#f7f9fc;font-weight:600}td{color:#36404d}
.term .copy pre,.term .out,.file b,.file pre{font-family:Consolas,GuideSans,monospace}.term .copy pre{font-weight:400;font-size:16px}.file b{background:#f7f9fc}.file.prose pre{font:16px/1.75 GuideSans,"Malgun Gothic",sans-serif;letter-spacing:inherit}
.ready.goal{padding:28px 32px}.ready.goal b{margin:0 0 4px}.ready.goal li b{display:inline;margin:0;color:#1a212c}
.ready.goal{display:grid;align-items:start}.ready.goal:not(:has(.pic)){grid-template-columns:minmax(0,1fr)}.ready.goal b{display:block}.ready.goal p{margin:0 0 16px}.ready.goal ul{margin:0;padding:0;list-style:none;display:grid;gap:6px}.ready.goal li{padding-left:26px;position:relative}.ready.goal li::before{content:'';position:absolute;left:2px;top:.42em;width:13px;height:13px;border:2px solid var(--c);border-radius:4px}
h2.part{display:block;margin:36px 0 14px;font-size:23px;color:var(--d)}main>h2.part:first-of-type{margin-top:28px}nav b.part{color:var(--c);font-size:14.5px;margin-top:26px}nav b.part+b{margin-top:8px}
.later{border:2px dashed #b9c4d2;border-radius:9px;padding:26px 20px;background:#f7f9fc;color:#66707f;font-size:15px;text-align:center}
@media(max-width:1080px){.ready.goal{grid-template-columns:minmax(0,1fr);gap:18px;padding:20px 22px}}
'''
JS = r'''
(()=>{const S=[...document.querySelectorAll('.step')],R=[...document.querySelectorAll('nav a')],N=document.querySelector('nav');
const O=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){const i=S.indexOf(e.target);R.forEach((a,j)=>a.classList.toggle('now',i===j));const a=R[i],y=a.offsetTop;if(y<N.scrollTop+40||y+a.offsetHeight>N.scrollTop+N.clientHeight-40)N.scrollTop=y-N.clientHeight/2}}),{rootMargin:'-20% 0px -70% 0px'});S.forEach(s=>O.observe(s));R[0].classList.add('now');
document.querySelectorAll('.cp').forEach(b=>b.onclick=async()=>{const p=b.previousElementSibling;try{await navigator.clipboard.writeText(p.textContent)}catch(e){const r=document.createRange(),s=getSelection();r.selectNodeContents(p);s.removeAllRanges();s.addRange(r);if(!document.execCommand('copy')){b.textContent='Ctrl+C';return}s.removeAllRanges()}b.textContent='복사됨';setTimeout(()=>b.textContent='복사',1500)});
const D=document.querySelector('dialog');document.querySelectorAll('main .shot').forEach(f=>f.onclick=()=>{D.replaceChildren(f.cloneNode(true));D.showModal()});D.onclick=()=>D.close()})();
'''


FONT = Path(__file__).resolve().parent / '글꼴/guide-sans.woff2'


def face():
    """가이드 안에 넣는 글꼴 — 학생 PC에 없는 글꼴 이름만 적으면 맑은 고딕으로 바뀌어, 중간 굵기가 모두 가장 굵게 보인다."""
    return '@font-face{font-family:GuideSans;font-weight:400 700;src:url(data:font/woff2;base64,' + base64.b64encode(FONT.read_bytes()).decode() + ') format("woff2")}'
def acts(t):
    """할 일 한 줄을 문장으로 나눈다 — 시키는 문장(…요.)은 줄마다 굵게, 곁들이는 문장(…다.)은 그 아래 보통 글씨로 잇는다. 한 덩어리로 굵게 두면 누를 것과 참고할 것이 구별되지 않는다."""
    out = []
    for x in re.split(r'(?<=[요다][.!?])\s+', t.strip()):
        k = 'a' if re.search('요[.!?]?$', x) else 'i'
        if k == 'i' and out and out[-1][0] == 'i': out[-1][1] += ' ' + x
        else: out.append([k, x])
    if len(out) == 1 and out[0][0] == 'i': out[0][0] = 'n'      # 시키는 문장이 없는 줄(「창이 저절로 열립니다. 닫지 않습니다」)은 본문 크기로
    return ''.join(f'<span class="{k}">{inl(x)}</span>' for k, x in out)
def tidy(body):
    """줄이 바뀌는 자리를 다듬는다 — 긴 파일 이름은 / · _ 뒤에서 바뀌고, 단추 이름 · 괄호 · 낫표 뒤의 조사(「(HM-8.6)에서」의 「에서」)와 숫자 뒤의 단위(「0 bar」)는 앞말에서 떨어지지 않고, 가운뎃점은 줄 맨 앞에 오지 않는다.
    학생이 복사하는 글(pre · code)에는 보이지 않는 글자를 넣지 않는다 — 찾기에 붙여 넣으면 걸리지 않는다."""
    out, last = [], ''
    for x in re.split(r'(<pre.*?</pre>|<h2.*?</h2>|<code.*?</code>|<[^>]+>)', body, flags=re.S):
        if x.startswith('<code>'): x = '<code>' + re.sub(r'(<[^>]+>)|(?<=[/_])(?=.)', lambda m: m[1] or '<wbr>', x[6:-7]) + '</code>'      # 안에 든 꼬리표(</span>)의 / 뒤에 끼우면 꼬리표가 깨진다
        elif x and x[0] != '<':
            x = re.sub(r'(?<=[)」])(?=[가-힣])', '\u2060', x); x = re.sub(r'(?<=\d) (?=(?:bar|%|h|mm|°C|℃|L/min)(?![A-Za-z]))', '\u00a0', x).replace(' · ', '\u00a0· ')
            if re.match('[가-힣]', x) and re.search('</(?:u|code|b|span)>$', last): x = '\u2060' + x
        if x: out.append(x); last = x
    return re.sub(r'<div class="file"><b>([^<]+\.md)</b>', r'<div class="file prose"><b>\1</b>', ''.join(out))      # 글로 된 파일(.md)은 본문 글꼴로 — 코드 글꼴이면 한글 낱말 사이가 벌어진다
def inl(t):
    t = html.escape(t, quote=False); t = re.sub(r'\[([^\]]+)\]\((https?://[^)\s]+)\)', r'<a href="\2" target="_blank" rel="noopener">\1</a>', t); t = re.sub(r'`([^`]+)`', lambda m: f'<code{" class=nb" if len(m[1]) <= 24 else ""}>{m[1]}</code>', t); t = ''.join(x if x.startswith('<code') else re.sub(r'\[([^\]]+)\]', r'<u>\1</u>', x) for x in re.split(r'(<code.*?</code>)', t))   # 코드 속 대괄호는 단추 이름이 아니다 — 쿼리의 [ ]가 사라지면 복사한 학생이 문법 오류를 만난다
    t = re.sub(r'(?<![A-Za-z0-9_/.=-])([A-Z]{1,5}(?:-[A-Z0-9]+)+)(?![A-Za-z0-9_-])', r'<span class="nb">\1</span>', t)   # HYD-01 같은 이름이 줄 끝 붙임표에서 갈라지지 않게
    return re.sub(r'\*\*([^*]+)\*\*', r'<b>\1</b>', t)
def copy(t, name=''): return f'<div class="copy{" url" if len(t) > 60 and re.fullmatch("https?://[^ ]+", t) else ""}">' + (f'<span class="nm">{html.escape(name)}</span>' if name else '') + f'<pre>{html.escape(t, quote=False)}</pre><button type="button" class="cp">복사</button></div>'
def copies(p):
    """복사할 글이 하나면 파란 단추 하나, 여럿이면 한 상자에 모으고 단추를 옅게 둔다 — 키 큰 파란 단추가 쌓이면 할 일보다 눈에 띈다."""
    p = [p] if isinstance(p, str) and p else list(p); x = ''.join(copy(i[1], i[0]) if isinstance(i, tuple) else copy(i) for i in p)
    return f'<div class="copies">{x}</div>' if len(p) > 1 else x
def term(cmd, out='', kind=''):
    """명령 창 — kind는 그 글을 어디에 넣는지(터미널이 아니면 「Browser」 같은 이름). 화면은 같고, 녹화 도구(단계실행.mjs 가이드읽기)가 data-kind로 Browser 글을 가른다."""
    mark = ' data-kind="' + html.escape(kind) + '"' if kind else ''
    return f'<div class="term"{mark}>{copy(cmd)}' + (f'<pre class="out">{html.escape(out, quote=False)}</pre>' if out else '') + '</div>'
def table(*xs): return '<table>' + ''.join(f'<tr><th>{inl(a)}</th><td>{inl(b)}</td></tr>' for a, b in xs) + '</table>'
def file(name, text):
    """편집기에서 여는 파일의 몇 줄 — 이름과 글(복사 단추는 없다: 학생이 옮겨 칠 글이 아니라 열어서 볼 자리다)."""
    return f'<div class="file"><b>{html.escape(name)}</b><pre>{html.escape(text, quote=False)}</pre></div>'
def later(what):
    """아직 찍지 못한 화면의 자리 — 무슨 화면이고 어디에 테두리를 두는지. 견본에만 보이고, 남아 있으면 가이드검사가 센다(학생에게 내는 길은 생성기가 막는다)."""
    return f'<div class="later">사진 자리 — {html.escape(what)}</div>'
def shot(path, crop, boxes, alt):
    """원본 사진 전체를 담고 crop만 보인다(누르면 전체 화면). boxes = 누르거나 볼 곳(원본 좌표). 가장자리 선을 border로 두면 자르는 자리가 밀려 ::after로 얹는다."""
    im = Image.open(path).convert('RGB'); x1, y1, x2, y2 = crop = crop or (0, 0, im.width, im.height)
    if not (0 <= x1 < x2 <= im.width and 0 <= y1 < y2 <= im.height): raise SystemExit(f'{Path(path).name}: 자르기 {crop}가 사진 {im.size} 밖이다 — 「{alt}」')
    for a, t, c, d in boxes:
        if not (x1 <= a < c <= x2 and y1 <= t < d <= y2): raise SystemExit(f'{Path(path).name}: 테두리 {(a, t, c, d)}가 자르기 {crop} 밖이다 — 「{alt}」')
    b = io.BytesIO(); im.save(b, 'WEBP', quality=80)
    return (f'<button type="button" class="shot" style="--W:{im.width};--H:{im.height};--x:{x1};--y:{y1};--w:{x2-x1};--h:{y2-y1}" aria-label="{html.escape(alt)}. 누르면 크게 보입니다"><img alt="" src="data:image/webp;base64,{base64.b64encode(b.getvalue()).decode()}">'
            + ''.join(f'<i style="--a:{a};--b:{t};--c1:{c-a};--d1:{d-t}"></i>' for a, t, c, d in boxes) + '</button>')


class Guide:
    def __init__(self, no, title, lead, ready, start=1, done=(), goal=''): self.no, self.title, self.lead, self.ready, self.done, self.goal, self.body, self.nav, self.n = no, title, lead, ready, done, goal, [], [], start - 1
    def group(self, name): self.nav.append(f'<b>{inl(name)}</b>')
    def part(self, name): self.nav.append(f'<b class="part">{inl(name)}</b>'); self.body.append(f'<h2 class="part">{inl(name)}</h2>')
    def step(self, title, say, do='', side=(), paste='', answer=(), tip='', care=''):
        """왼쪽은 늘 설명(say) → 할 일(do) → 복사 칸(paste) → 정답 보기(answer) → 조심(care) · 참고(tip) 차례다."""
        self.n += 1; n = self.n; self.nav.append(f'<a href="#s{n}"><span class="num">{n}</span><span>{inl(title)}</span></a>')
        where = '' if isinstance(do, str) else f'<span class="at">{inl(do[0][0])}</span>'      # 지금 어느 창인지가 단계에서 맨 먼저 보인다
        left = ''.join(f'<p>{inl(t)}</p>' for t in ([say] if isinstance(say, str) else say))
        given = copies(paste) + (('<details class="answer"><summary>정답 보기</summary><div>' + ''.join(map(copy, answer)) + '</div></details>') if answer else '')
        if where:      # 복사 칸 · 정답 보기는 그것을 쓰는 줄 바로 아래에 선다(그 줄에 셋째 값 True, 없으면 첫 줄) — 학생은 위에서 아래로 한다
            here = next((i for i, x in enumerate(do) if len(x) > 2 and x[2]), 0) + 1
            rows = [(f'<li class="go"><span class="at">{inl(x[0])}</span>' if i and x[0] != do[i - 1][0] else '<li>') + acts(x[1]) + '</li>' for i, x in enumerate(do)]
            left += '<div class="todo">' + ''.join('<ol class="do">' + ''.join(r) + '</ol>' + (given if k == 0 else '') for k, r in enumerate([rows[:here], rows[here:]] if given else [rows]) if r) + '</div>'
        else: left += (f'<p class="do">{inl(do)}</p>' if do else '') + given
        left += (f'<p class="care">{inl(care)}</p>' if care else '') + ''.join(f'<p class="tip">{inl(x)}</p>' for x in ([tip] if isinstance(tip, str) else tip) if x)
        self.body.append(f'<section class="step" id="s{n}"><div class="txt">{where}<h2><span class="num">{n}</span><span>{inl(title)}</span></h2>{left}</div><div class="side">{"".join(side)}</div></section>')
    def html(self):
        art = MOTIF['art'](int(self.no.split('-')[0]), COLOR['c'], '#ffffff'); body = ''.join(self.body); more = face() + CSS_MORE if self.done or any(x in body for x in ('class="at"', 'class="part"', 'class="later"')) else ''
        if more: body = tidy(body)
        ready = f'<div class="ready"><b>준비</b>{inl(self.ready)}</div>' if not self.done else (f'<div class="ready goal"><div><b>준비</b><p>{inl(self.ready)}</p><b>다 하면</b><ul>' + ''.join(f'<li>{inl(x)}</li>' for x in self.done) + '</ul></div>' + (f'<div class="pic">{self.goal}</div>' if self.goal else '') + '</div>')
        return (f'<!DOCTYPE html>\n<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{self.no} 가이드 · {html.escape(self.title)}</title><style>:root{{{"".join(f"--{k}:{v};" for k, v in COLOR.items())}}}{CSS}{more}</style></head>'
                f'<body><header><div><div class="h"><em>{self.no}</em><h1>{inl(self.title)}</h1><p>{inl(self.lead)}</p></div><svg viewBox="770 150 680 300" aria-hidden="true">{art}</svg></div></header>'
                f'<div class="page"><nav aria-label="목차">{"".join(self.nav)}</nav><main>{ready}{body}</main></div><dialog></dialog><script>{JS}</script></body></html>')
    def write(self, path):
        f = Path(path); f.write_text(self.html(), encoding='utf-8', newline='')
        print(f.name, f.stat().st_size // 1024, 'KB', self.n, '단계')
    def main(self):
        """원고 파일 이름과 같은 이름의 HTML을 `--나갈곳` 폴더에 만든다."""
        a = argparse.ArgumentParser(); a.add_argument('--나갈곳', type=Path, required=True); d = a.parse_args().나갈곳; d.mkdir(parents=True, exist_ok=True)
        self.write(d / (Path(sys.argv[0]).stem + '.html'))
