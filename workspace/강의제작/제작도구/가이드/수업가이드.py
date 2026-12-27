"""실습 가이드의 틀(사용자 2026-12-24 확정 — 「3회차까지 진행하고 4회차부터는 해당세션들에게」). 도구 실습 · VS Code 실습이 다 이 틀로 짓는다.
무엇인지 · 왜 이 모양인지는 지침 「가이드」가 갖고, 여기에는 쓰는 법만 둔다. 본보기 원고: 2-8_그래프DB에넣기.py(VS Code) — 새 원고는 이것을 베껴 시작한다.

원고 하나가 가이드 하나다. 이름은 `<N-M>_<이름>.py`, 사진은 `장면/<N-M>/`.
    from 수업가이드 import *
    def guide(pro=False):
        g = Guide('2-8', '그래프 DB에 넣기', '한 줄 소개', pro=pro)          # 번호와 이름은 클래스룸 제목 그대로 — 쪽 제목 「가이드 · 2-8 실습 · 그래프 DB에 넣기」가 클래스룸 카드 이름이 된다
        g.open('실습이 끝나면', '글', g.full('1681.8', '사진 설명', [상자 …]), …)   # 첫머리 꼭지: 실습이 끝나면 → 왜 하나요 → 어떻게 하나요(flow) → 준비물
        g.part('준비하기', '이 장에서 하는 일')
        g.step('실습 폴더 열기', [설명 …], [(창 이름, 할 일, 덧붙이는 말, 붙일 것 …) …], [결과 …])
        g.close('정리', '글')
        return g
    if __name__ == '__main__': run(guide)
    <py> <원고> --나갈곳 <폴더> [--실전반]      → <폴더>/<원고 이름>.html (실전반이 더 하는 단계까지 이은 판은 <원고 이름>-plus.html)
- 글: `코드` · **굵게** · [단추] · {1}(사진의 번호). 문단은 글 하나, 사진 · 표 · 안내는 아래 함수가 만든 조각을 차례대로 섞는다.
- 사진: g.full(이름, 설명, 상자들) = 전체 화면, g.zoom(이름, (x1, y1, x2, y2), 설명, 상자들) = 글자를 읽어야 하는 곳만 크게, g.pair(사진, 사진) = 작은 창 둘을 나란히.
  이름은 `장면/<N-M>/<이름>.webp`(영상에서 뽑은 것은 그 초), 다른 편의 사진은 '1-4/31-engine'처럼 적는다. 상자 (왼쪽, 위, 오른쪽, 아래[, 번호, 자리])는 원본 화소 좌표이고,
  번호 0은 번호 없는 상자, 자리는 번호를 두는 곳(r 오른쪽 · l 왼쪽 · c 모서리, 'r u' 'r d'는 가까운 두 줄을 위아래로 벌림)이다. 적지 않으면 글자를 덮지 않는 쪽을 고른다. number=False면 상자만 둔다.
- 그림: art(너비, 높이, 그림을 말로 옮긴 글, 조각 …)에 box(상자) · arrow(화살표) · words(글)를 놓는다. 원리가 말로만 서 있어 그림 한 장이면 바로 이해될 자리에 쓰고, 값은 원자료의 실제 값으로 적는다.
- 조각: term(명령) · copy(복사할 글) · ask(부탁 글 — 「정답 보기」로 접힌다) · table((이름, 풀이) …) · note(막혔을 때 안내) · flow((이름, 풀이) …) · plan(차례 …).
- 여러 가이드에서 같은 것(압축 풀기 · 폴더 열기 · 폴더 고르기 · 제한 모드 · 새 터미널, 그리고 압축을 풀면 무엇이 나오고 다른 폴더를 열면 어떻게 보이는지)은 맨 아래 함수를 쓴다.
- 사진 뽑기 · 좌표 읽기 · 자막에서 시각 찾기는 `장면뽑기.py`, 다 지은 뒤 재기는 `가이드검사.py`. 줄인 사진은 이 PC의 임시 폴더에 남겨 다시 지을 때 쓴다(1초쯤).
"""
import argparse
import base64
import hashlib
import html
import os
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / '실습시작')]      # 원고가 부탁 글 · 명령을 랩 생성기(실습시작/session*.py)에서 읽어 온다 — 영상 · 랩과 한 글이다
sys.dont_write_bytecode = True
import 가이드틀 as T  # noqa: E402 — 색 · 글꼴 · 머리 그림 · 글 안 표시 · 복사 칸

SCENES = HERE / '장면'
FIG = re.compile(r'(<svg class="map".*?</svg>)', re.S)      # 휴대폰에서는 그림을 줄이지 않고 옆으로 밀어 본다 — 줄이면 글자가 7px쯤 된다
CACHE = Path(tempfile.gettempdir()) / 'hyd-guide-photos'

CSS = '''
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:#fff;color:#333c48;font:17.5px/1.8 GuideSans,"Malgun Gothic",sans-serif;word-break:keep-all;overflow-wrap:anywhere;-webkit-text-size-adjust:100%}
header{background:linear-gradient(100deg,#1a47a6,var(--c));color:#fff}header>div{max-width:1560px;margin:0 auto;padding:34px 40px;display:flex;align-items:center;gap:40px}header .h{flex:1;min-width:0}
header em{display:inline-block;font:700 17px/1 GuideSans,sans-serif;background:var(--n);color:var(--k);border-radius:6px;padding:6px 10px 5px}h1{font-size:33px;line-height:1.3;letter-spacing:-.02em;margin:12px 0 8px}header p{margin:0;font-size:18px;color:#ffffffe0}header svg{height:120px;width:auto;flex:none}
.page{max-width:1560px;margin:0 auto;padding:0 40px 110px;display:grid;grid-template-columns:216px minmax(0,1fr);gap:52px}
nav{position:sticky;top:0;align-self:start;max-height:100vh;overflow:auto;padding:36px 0;font-size:15px;line-height:1.45}nav b{display:block;margin:22px 0 5px;color:#1a212c;font-size:14.5px}nav b:first-child{margin-top:0}
nav a{display:grid;grid-template-columns:22px 1fr;gap:6px;padding:5px 8px;margin-left:-8px;border-radius:6px;color:#5a6474;text-decoration:none}nav a i{font-style:normal;text-align:right;color:#98a2b0}nav a:hover{color:var(--c)}nav a.now{background:var(--s);color:var(--c);font-weight:700}nav a.now i{color:var(--c)}
p{margin:0 0 14px;text-wrap:pretty}b{color:#1a212c}u{text-decoration:none;font-weight:700;color:#1a212c}.nb{white-space:nowrap}main a{color:var(--c);font-weight:600;text-underline-offset:3px}
code{font:500 .95em GuideSans,"Malgun Gothic",sans-serif;font-variant-ligatures:none;background:#eef1f5;color:#1a212c;border-radius:4px;padding:1px 5px}
.open{padding:38px 0 8px}h2{font-size:27px;line-height:1.4;letter-spacing:-.02em;color:#141b26;margin:0 0 14px}.open section{margin:0 0 46px}.open p,.part p,.say p,.out>.body>p{max-width:47em}
.flow{display:flex;gap:0;margin:22px 0 24px;padding:0;list-style:none}.flow li{flex:1 1 0;min-width:0;position:relative;padding:14px 30px 14px 16px;border:1px solid #cbd6ea;border-right:0;background:#f6f9fe;font-size:15.5px;line-height:1.55;color:#56616f}.flow li:first-child{border-radius:8px 0 0 8px}.flow li:last-child{border-right:1px solid #cbd6ea;border-radius:0 8px 8px 0;padding-right:16px}
.flow b{display:block;font-size:17px;color:var(--d)}.flow li:not(:last-child)::after{content:'';position:absolute;right:-9px;top:50%;width:16px;height:16px;margin-top:-8px;background:#f6f9fe;border:solid #9fb4da;border-width:1.5px 1.5px 0 0;transform:rotate(45deg);z-index:1}
ol.plan{margin:0 0 18px;padding-left:24px}ol.plan li{margin:4px 0}.note{border-left:4px solid #e3b04b;padding:4px 0 4px 18px;margin:18px 0 0;max-width:47em}.note p:last-child{margin:0}.out details{margin:4px 0 18px}.note details{margin:2px 0 14px}
.part{border-top:3px solid #1d3f86;padding:22px 0 0;margin:56px 0 0}.part h2{font-size:26px}.part h2 i{font-style:normal;color:var(--c);margin-right:12px}
.step{padding:34px 0 30px;border-top:1px solid #dfe5ed;scroll-margin-top:0}.part+.step{border-top:0;padding-top:20px}
h3{display:flex;gap:12px;font-size:23px;line-height:1.4;letter-spacing:-.015em;color:#141b26;margin:0 0 20px}h3 i{flex:none;font-style:normal;min-width:30px;height:30px;margin-top:1px;border-radius:7px;background:var(--n);color:var(--k);font-size:16px;font-weight:700;display:grid;place-items:center}
.row{display:grid;grid-template-columns:74px minmax(0,1fr);gap:22px;margin:0 0 26px}.lab{font-weight:700;font-size:15.5px;line-height:1.8;color:#7a8493;padding-top:1px}.body>:last-child{margin-bottom:0}
.do>.lab{color:var(--c);padding-top:21px}.do>.body{background:#edf3fd;border-radius:10px;padding:22px 26px 24px}.out>.lab{color:#1a212c}
.do ol{list-style:none;margin:0;padding:0;counter-reset:n}.do ol>li{counter-increment:n;position:relative;padding-left:44px}.do ol>li+li{margin-top:24px}.do ol>li::before{content:counter(n);position:absolute;left:0;top:2px;width:28px;height:28px;border-radius:50%;background:var(--c);color:#fff;font-weight:700;font-size:15px;display:grid;place-items:center}
.at{display:block;font-size:15px;line-height:1.5;font-weight:700;color:var(--c)}.t{display:block;font-size:18px;font-weight:600;color:#141b26}.s{display:block;color:#4d5866;font-size:16.5px}.do u{text-decoration:none;background:#fff;border:1px solid #c6d2e6;border-radius:5px;padding:0 7px 1px;margin:0 1px;white-space:nowrap}.do code{background:#dce7fa}
.do .copy,.do .term,.do details,.do figure,.do .pair{margin:14px 0 0}.out .body>.term,.out .body>.copy,.note>.term,.note>.copy{margin:4px 0 16px}
.copy{display:flex;align-items:stretch;border:1px solid #d5dae1;border-radius:8px;overflow:hidden;background:#fff}.copy pre{flex:1;min-width:0;margin:0;padding:11px 16px;font:inherit;font-variant-ligatures:none;color:#1a212c;white-space:pre-wrap;overflow-wrap:anywhere}.cp{flex:none;width:72px;border:0;background:var(--c);color:#fff;font:600 15px/1.4 GuideSans,sans-serif;cursor:pointer}.cp:hover{background:var(--d)}
.term{border-radius:8px;overflow:hidden;background:#1d2531;max-width:46em}.term .copy{border:0;border-radius:0;background:none}.term .copy pre{font:16.5px/1.6 Consolas,GuideSans,monospace;font-variant-ligatures:none;color:#fff}.term .cp{background:#323d4f}.term .cp:hover{background:#43516a}
details{background:#fff;border:1px solid #cbd6ea;border-radius:8px;max-width:52em}summary{cursor:pointer;padding:10px 16px;color:var(--c);font-weight:700}details.answer .copy{border:0;border-top:1px solid #dfe6f1;border-radius:0}details.answer .copy pre{font-size:16.5px;line-height:1.75}
figure{margin:20px 0}figcaption{font-size:15.5px;line-height:1.6;color:#5d6876;margin-top:8px}.pair{display:flex;gap:18px;flex-wrap:wrap}.pair figure{margin:0!important;flex:1 1 320px;max-width:560px}.out .body>.pair{margin:20px 0 18px}
.shot{position:relative;display:block;width:100%;padding:0;border:0;border-radius:8px;overflow:hidden;background:#fff;cursor:zoom-in;aspect-ratio:var(--w)/var(--h)}.shot::after{content:'';position:absolute;inset:0;border:1px solid #c3ccd8;border-radius:8px;pointer-events:none}
.im{position:absolute;width:calc(var(--W)/var(--w)*100%);height:calc(var(--H)/var(--h)*100%);left:calc(var(--x)/var(--w)*-100%);top:calc(var(--y)/var(--h)*-100%);background-size:100% 100%}
.shot i{position:absolute;border:3px solid #e02020;border-radius:7px;left:calc((var(--a) - var(--x))/var(--w)*100%);top:calc((var(--b) - var(--y))/var(--h)*100%);width:calc(var(--c1)/var(--w)*100%);height:calc(var(--d1)/var(--h)*100%)}
.shot i b,.n{display:inline-grid;place-items:center;width:25px;height:25px;border-radius:50%;background:#e02020;color:#fff;font:700 14.5px/1 GuideSans,sans-serif;font-style:normal}.shot i b{position:absolute;top:50%;margin-top:-12.5px;box-shadow:0 0 0 2px #fff}.shot i.r b{left:calc(100% + 8px)}.shot i.l b{right:calc(100% + 8px)}.shot i.c b{right:-9px;top:-3px}.shot i.u b{margin-top:-25px}.shot i.d b{margin-top:0}.n{width:23px;height:23px;font-size:13.5px;margin-right:7px;vertical-align:2px}
table{border-collapse:collapse;margin:16px 0;font-size:16.5px;line-height:1.65;max-width:56em;width:100%}th,td{text-align:left;vertical-align:top;padding:10px 14px;border:1px solid #d9e0ea}th{width:30%;background:#f5f8fd;color:#1a212c;font-weight:600}
.fig{overflow-x:auto;margin:18px 0 6px}.map{display:block;width:100%;max-width:880px;height:auto}
dialog{border:0;padding:0;background:none;max-width:none;max-height:none;width:100vw;height:100vh}dialog[open]{display:grid;place-items:center}dialog::backdrop{background:#0d1219e6}dialog .shot{--x:0!important;--y:0!important;--w:var(--W)!important;--h:var(--H)!important;width:min(98vw,calc(96vh*var(--W)/var(--H)));cursor:zoom-out}
:focus-visible{outline:3px solid #7fb2f5;outline-offset:2px}
@media(max-width:1120px){.page{display:block;padding:0 26px 80px}nav{display:none}header>div{padding:28px 26px}}
@media(max-width:700px){body{font-size:16.5px}.fig .map{width:700px;max-width:none}.fig::before{content:'옆으로 밀면 나머지가 보여요 →';display:block;margin:0 0 8px;font-size:14px;color:#5d6876}header svg{display:none}h1{font-size:27px}.page{padding:0 16px 60px}.row{display:block}.lab,.do>.lab{padding:0 0 6px}.do>.body{padding:18px 16px}.do ol>li{padding-left:38px}.flow{display:block}.flow li,.flow li:first-child,.flow li:last-child{border:1px solid #cbd6ea;border-radius:8px;margin-bottom:16px;padding:12px 16px}.flow li:not(:last-child)::after{right:auto;left:50%;top:auto;bottom:-10px;transform:rotate(135deg)}.shot i{border-width:2px;border-radius:4px}.shot i b{width:18px;height:18px;font-size:11px;margin-top:-9px}.shot i.u b{margin-top:-18px}.shot i.r b{left:calc(100% + 4px)}.shot i.l b{right:calc(100% + 4px)}}
@media print{nav,.cp{display:none!important}.page{display:block}.shot,.do>.body{break-inside:avoid}}
'''      # 글꼴이 -->를 화살표 한 글자로 붙여, 쿼리를 보고 치는 학생이 틀린다(font-variant-ligatures:none — font 줄임 속성 뒤에 와야 산다)
JS = r'''
(()=>{const S=[...document.querySelectorAll('[data-nav]')],A=[...document.querySelectorAll('nav a')],N=document.querySelector('nav');
const on=()=>{let k=0;S.forEach((s,i)=>{if(s.getBoundingClientRect().top<innerHeight*.35)k=i});A.forEach((a,i)=>a.classList.toggle('now',i===k));const a=A[k];if(a&&(a.offsetTop<N.scrollTop+30||a.offsetTop+a.offsetHeight>N.scrollTop+N.clientHeight-30))N.scrollTop=a.offsetTop-N.clientHeight/2};addEventListener('scroll',on,{passive:true});on();
document.querySelectorAll('.cp').forEach(b=>b.onclick=async()=>{const p=b.previousElementSibling;try{await navigator.clipboard.writeText(p.textContent)}catch(e){const r=document.createRange(),s=getSelection();r.selectNodeContents(p);s.removeAllRanges();s.addRange(r);if(!document.execCommand('copy')){b.textContent='Ctrl+C';return}s.removeAllRanges()}b.textContent='복사됨';setTimeout(()=>b.textContent='복사',1500)});
const D=document.querySelector('dialog');document.querySelectorAll('main .shot').forEach(f=>f.onclick=()=>{D.replaceChildren(f.cloneNode(true));D.showModal()});D.onclick=()=>D.close()})();
'''


def inl(t):
    """글 안 표시(`코드` · **굵게** · [단추])와 사진 번호 {1}. 「2-5」 같은 번호가 줄 끝에서 갈라지지 않게 한다."""
    s = ''.join(x if x.startswith('<') else re.sub(r'(?<![\w/.-])(\d{1,2}-\d)(?![0-9A-Za-z_-])', r'<span class="nb">\1</span>', x) for x in re.split(r'(<code.*?</code>|<[^>]+>)', T.inl(t)))
    return re.sub(r'\{(\d)\}\s*', r'<b class="n">\1</b>', s)


def paras(xs):
    return ''.join(x if x.lstrip().startswith('<') else f'<p>{inl(x)}</p>' for x in ([xs] if isinstance(xs, str) else xs))


class Guide:
    def __init__(self, no, title, lead, pro=False):
        self.no, self.title, self.lead, self.pro = no, title, lead, pro
        self.body, self.nav, self.images, self.n, self.parts = [], [], {}, 0, 0

    # ── 사진 ──
    def _image(self, name):
        """사진 하나는 파일 안에 한 번만 담는다 — 같은 화면을 전체와 크게 본 것으로 두 번 쓴다."""
        if name not in self.images:
            from PIL import Image
            f = SCENES / (name if '/' in name else f'{self.no}/{name}'); f = f.with_name(f.name + '.webp')
            if not f.is_file():
                raise SystemExit(f'사진이 없다: {f}')
            # 줄인 사진은 원본이 바뀔 때만 다시 만든다(사진 서른 장을 줄이는 데 15초쯤 든다)
            kept = CACHE / (hashlib.sha1(f'{f.resolve()}|{f.stat().st_mtime_ns}|{f.stat().st_size}|80'.encode()).hexdigest()[:20] + '.webp')
            if not kept.is_file():
                CACHE.mkdir(parents=True, exist_ok=True); half = kept.with_name(f'{kept.stem}-{os.getpid()}.part')      # 두 가이드를 같이 지으면 쓰다 만 사진을 읽는다 — 다 쓴 뒤 이름을 바꾼다
                Image.open(f).convert('RGB').save(half, 'WEBP', quality=80, method=4); os.replace(half, kept)
            im = Image.open(kept)
            self.images[name] = (f'im{len(self.images)}', im.width, im.height, base64.b64encode(kept.read_bytes()).decode())
        return self.images[name]

    def shot(self, name, alt, boxes=(), crop=None, number=True):
        k, W, H, _ = self._image(name); x1, y1, x2, y2 = crop or (0, 0, W, H)
        if not (0 <= x1 < x2 <= W and 0 <= y1 < y2 <= H):
            raise SystemExit(f'{name}: 자르기 {crop}가 사진 {(W, H)} 밖이다 — {alt}')
        out = ''
        for i, b in enumerate(boxes, 1):
            a, t, c, d = b[:4]; mark = b[4] if len(b) > 4 else i
            if not (x1 <= a < c <= x2 and y1 <= t < d <= y2):
                raise SystemExit(f'{name}: 상자 {b}가 자른 곳 {(x1, y1, x2, y2)} 밖이다 — {alt}')
            if len(b) > 5 and b[5][:1] not in ('r', 'l', 'c'):
                raise SystemExit(f'{name}: 번호 자리 {b[5]!r}는 r · l · c로 시작해야 한다 — {alt}')
            side = b[5] if len(b) > 5 else 'r' if x2 - c > (x2 - x1) * .05 else 'l' if a - x1 > (x2 - x1) * .05 else 'c'
            out += f'<i class="{side}" style="--a:{a};--b:{t};--c1:{c - a};--d1:{d - t}">' + (f'<b>{mark}</b>' if number and mark else '') + '</i>'
        return (f'<button type="button" class="shot" style="--W:{W};--H:{H};--x:{x1};--y:{y1};--w:{x2 - x1};--h:{y2 - y1}" aria-label="{html.escape(re.sub(r"[{][0-9][}] ?|[*`]", "", alt))}. 누르면 크게 보입니다">'
                f'<span class="im {k}"></span>{out}</button>')

    def full(self, name, cap, boxes=(), number=True):
        """전체 화면 한 장."""
        return f'<figure>{self.shot(name, cap, boxes, None, number)}<figcaption>{inl(cap)}</figcaption></figure>'

    def zoom(self, name, crop, cap, boxes=(), number=True):
        """바로 위 전체 화면에서 글자를 읽어야 하는 곳만 크게 본 것. 흐려지지 않게 원래 크기의 1.25배까지만 키운다."""
        return f'<figure style="max-width:{round((crop[2] - crop[0]) * 1.25)}px">{self.shot(name, cap, boxes, crop, number)}<figcaption>{inl(cap)}</figcaption></figure>'

    def pair(self, *figs):
        return f'<div class="pair">{"".join(figs)}</div>'

    # ── 글 ──
    def open(self, title, *xs):
        """첫머리의 한 꼭지 — 끝 모습, 왜 하는지, 어떻게 하는지, 준비물."""
        if not self.nav:
            self.nav.append('<b>시작하기 전에</b>')
        k = f'o{len(self.body)}'; self.nav.append(f'<a href="#{k}"><i></i><span>{inl(title)}</span></a>')
        self.body.append(f'<section class="opening" id="{k}" data-nav><h2>{inl(title)}</h2>{paras(xs)}</section>')

    def part(self, title, *xs):
        self.parts += 1; self.nav.append(f'<b>{self.parts}장 {inl(title)}</b>')
        self.body.append(f'<div class="part"><h2><i>{self.parts}장</i>{inl(title)}</h2>{paras(xs)}</div>')

    def step(self, title, say, do, out):
        """say = 설명 문단들, do = [(창, 할 일, 덧붙이는 말, 붙일 것 …) …], out = 결과(사진과 문단이 섞인 차례대로)."""
        self.n += 1; n = self.n; self.nav.append(f'<a href="#s{n}"><i>{n}</i><span>{inl(title)}</span></a>')
        rows = ''
        for win, text, sub, *more in do:
            rows += f'<li><span class="at">{inl(win)}</span><span class="t">{inl(text)}</span>' + (f'<span class="s">{inl(sub)}</span>' if sub else '') + ''.join(more) + '</li>'
        self.body.append(f'<section class="step" id="s{n}" data-nav><h3><i>{n}</i><span>{inl(title)}</span></h3>'
                         f'<div class="row say"><div class="lab">설명</div><div class="body">{paras(say)}</div></div>'
                         f'<div class="row do"><div class="lab">할 일</div><div class="body"><ol>{rows}</ol></div></div>'
                         f'<div class="row out"><div class="lab">결과</div><div class="body">{paras(out)}</div></div></section>')

    def close(self, title, *xs):
        k = f'o{len(self.body)}'; self.nav.append(('' if any('마치며' in x for x in self.nav) else '<b>마치며</b>') + f'<a href="#{k}"><i></i><span>{inl(title)}</span></a>')      # 정리 뒤에 추가 단계 장이 이어지면 그 장도 제 정리로 끝난다
        self.body.append(f'<div class="part" id="{k}" data-nav><h2>{inl(title)}</h2>{paras(xs)}</div>')

    def html(self):
        art = T.MOTIF['art'](int(re.match(r'\d+', self.no)[0]), T.COLOR['c'], '#ffffff'); cut = next(i for i, x in enumerate(self.body) if 'class="part"' in x)
        body = '<div class="open">' + ''.join(self.body[:cut]).replace(' class="opening"', '') + '</div>' + ''.join(self.body[cut:])
        pics = ''.join(f'.{k}{{background-image:url(data:image/webp;base64,{d})}}' for k, _, _, d in self.images.values())
        return (f'<!DOCTYPE html>\n<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>가이드 · {self.no} 실습 · {html.escape(self.title)}{' (실전반)' if self.pro else ''}</title>'
                f'<style>:root{{{"".join(f"--{k}:{v};" for k, v in T.COLOR.items())}}}{T.face()}{CSS}{pics}</style></head>'
                f'<body><header><div><div class="h"><em>{self.no}</em><h1>{inl(self.title)}</h1><p>{inl(self.lead)}</p></div><svg viewBox="770 150 680 300" aria-hidden="true">{art}</svg></div></header>'
                f'<div class="page"><nav aria-label="목차">{"".join(self.nav)}</nav><main>{FIG.sub(r'<div class="fig">\1</div>', T.tidy(body))}</main></div><dialog></dialog><script>{JS}</script></body></html>')

    def write(self, path):
        f = Path(path); f.write_text(self.html(), encoding='utf-8', newline=''); said = re.sub(r'<style.*?</style>|<script.*?</script>|<[^>]+>', '', self.html(), flags=re.S)
        lost = sorted(set(re.findall('[가-힣]', html.unescape(said))) - set((HERE / '글꼴/글자.txt').read_text(encoding='utf-8')))
        print(f.name, f.stat().st_size // 1024, 'KB', self.n, '단계', '사진', len(self.images), '장', '· 글꼴에 없는 글자 ' + ' '.join(lost) if lost else '')


ARROW = re.compile(r'((?:&lt;)?-\[[^\]]*\]-(?:&gt;)?|--&gt;|&lt;--|\'[A-Za-z0-9]+(?:-[A-Za-z0-9]+)+\')')      # 쿼리에서 관계를 적는 화살표와, 붙임표가 든 이름


def copy(text):
    """복사할 글. 쿼리의 줄이 바뀌어도 화살표는 한 덩어리로 둔다 — -와 >로 갈라지면 방향을 읽을 수 없다(복사되는 글은 그대로다)."""
    return ARROW.sub(r'<wbr><span class="nb">\1</span><wbr>', T.copy(text))


def term(text):
    wide = ' style="max-width:none"' if max(map(len, text.split('\n'))) > 76 else ''      # 긴 쿼리는 칸을 넓혀 되도록 한 줄에 둔다
    return f'<div class="term"{wide}>{copy(text)}</div>'


def ask(*texts, label='정답 보기'):
    """강사가 영상에서 보낸 부탁 글 — 먼저 제 말로 써 보게 접어 둔다."""
    return f'<details class="answer"><summary>{label}</summary><div>' + ''.join(map(copy, texts)) + '</div></details>'


def table(*rows):
    return '<table>' + ''.join(f'<tr><th>{inl(a)}</th><td>{inl(b)}</td></tr>' for a, b in rows) + '</table>'


def note(*xs):
    """본 줄거리 곁의 안내(막혔을 때, 완성본으로 볼 때)."""
    return f'<div class="note">{paras(xs)}</div>'


def flow(*xs):
    return '<ol class="flow">' + ''.join(f'<li><b>{inl(a)}</b>{inl(b)}</li>' for a, b in xs) + '</ol>'


def plan(*xs):
    return '<ol class="plan">' + ''.join(f'<li>{inl(x)}</li>' for x in xs) + '</ol>'


# ───────────── 이해를 돕는 그림(SVG) ─────────────
def art(w, h, say, *xs):
    return (f'<svg class="map" viewBox="0 0 {w} {h}" role="img" aria-label="{html.escape(say)}" font-family="GuideSans,sans-serif">' + ''.join(xs) + '</svg>')


def words(x, y, text, size=14, bold=False, color='#333c48', at='middle'):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{at}"' + (' font-weight="700"' if bold else '') + f'>{html.escape(text)}</text>'


def box(x, y, w, h, *lines, fill='#edf3fd', edge='#7f9fd6'):
    """상자 하나. 첫 줄은 굵은 이름, 그 아래는 작은 글이다."""
    step, top = 19, y + h / 2 - (len(lines) - 1) * 9.5 + 5
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="{fill}" stroke="{edge}" stroke-width="1.5"/>'
            + ''.join(words(x + w / 2, top + i * step, t, 16.5 if not i else 13.5, not i, '#141b26' if not i else '#56616f') for i, t in enumerate(lines)))


def arrow(x1, y1, x2, y2, up='', down='', color='#56616f', dash=False, head=True):
    """곧은 화살표. up · down은 선 위아래에 놓는 글이다(head=False면 머리 없는 선)."""
    d = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** .5; ux, uy = (x2 - x1) / d, (y2 - y1) / d; mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    tip = f'<path d="M{x2} {y2}L{x2 - 11 * ux - 5.5 * uy:.1f} {y2 - 11 * uy + 5.5 * ux:.1f}L{x2 - 11 * ux + 5.5 * uy:.1f} {y2 - 11 * uy - 5.5 * ux:.1f}z" fill="{color}"/>' if head else ''
    return (f'<path d="M{x1} {y1}L{x2 - (9 * ux if head else 0):.1f} {y2 - (9 * uy if head else 0):.1f}" stroke="{color}" stroke-width="1.8" fill="none"' + (' stroke-dasharray="5 5"' if dash else '') + f'/>{tip}'
            + (words(mx, my - 10, up, 14, True) if up else '') + (words(mx, my + 20, down, 12.5, False, '#5d6876') if down else ''))


def merged(name, units, id_name):
    """이름만 식별자로 쓰면 설비마다 따로 있는 것이 노드 하나로 합쳐진다 — 2-5(오일 쿨러)와 2-8(구동 모터)이 같이 쓴다."""
    h = 58 * len(units); mid = 44 + h / 2
    left = ''.join(box(10, 44 + 58 * i, 96, 46, u) + arrow(106, 67 + 58 * i, 268, mid) for i, u in enumerate(units))
    right = ''.join(box(490, 44 + 58 * i, 96, 46, u) + arrow(586, 67 + 58 * i, 660, 67 + 58 * i) + box(660, 44 + 58 * i, 230, 46, f'{u} {name}') for i, u in enumerate(units))
    return art(900, h + 54, f'이름만 식별자로 쓰면 {name} {len(units)}개가 하나로 합쳐지고, 설비 코드와 이름을 같이 쓰면 따로 남는 그림',
               words(10, 24, '이름만 식별자로 쓰면', 16.5, True, '#c62828', 'start'), left, box(268, mid - 34, 150, 68, name, f'{"두세네"[len(units) - 2]} 대가 하나로 합쳐짐', fill='#fdecec', edge='#e28a8a'),
               f'<path d="M454 12V{h + 40}" stroke="#d5dde8" stroke-width="1.5"/>', words(490, 24, f'{id_name} 이름을 같이 쓰면', 16.5, True, '#1b7f4d', 'start'), right)


# ───────────── 여러 가이드가 같이 쓰는 창 이름과 할 일 ─────────────
PC, CODE, LEFT, EDIT, TERM, CODEX, DOCKER, NEO, PAGE = ('Windows 파일 탐색기', 'VS Code', 'VS Code 왼쪽 탐색기', 'VS Code 가운데 편집기', 'VS Code 아래 터미널', 'VS Code 오른쪽 Codex', 'Docker Desktop', 'Neo4j Browser', '웹브라우저의 결과 화면')
PASTE = '명령을 복사해서 터미널에 붙여 넣고 Enter를 누르세요.'


def unzipped(inner):
    """설명 칸 — 압축을 풀면 무엇이 나오고 무엇을 여는지. 반디집의 「알아서 풀기」는 실습 폴더를 바로 내놓고, Windows의 「압축 풀기」와 반디집의 「폴더명으로 풀기」는 압축 파일 이름의 폴더 안에 내놓는다
    (2026-12-28 클래스룸에 낸 실습자료와 완성본을 반디집 두 방식으로 다 풀어 봄. 6-6과 8회차는 압축 안에 폴더가 여럿이라 늘 뒤쪽이다). 「폴더가 두 겹으로 나와요」라고 적어 둔 동안 반디집을 쓰는 사람은 여기서 멈췄다."""
    return f'압축을 풀면 `{inner}` 폴더가 나와요. 압축 파일 이름으로 된 폴더가 먼저 나오면, 그 안에 `{inner}`이 있습니다. 어느 쪽이든 `{inner}`을 여세요.'


def opened_above(inner):
    """결과 칸 — 실습 폴더보다 한 칸 위를 연 학생이 보는 모습과 할 일."""
    return f'왼쪽에 `{inner}` 하나만 보이면 폴더 열기를 다시 눌러서 그 `{inner}`을 고르세요.'


def unzip(g, inner, photos=('창1', '창2'), inner_box=(226, 211, 332, 243), zip_box=(226, 248, 526, 279), 더=''):
    """맨 아래 작은 글은 같은 실습자료를 다시 받은 학생의 것이다 — 반디집은 「중복 확인」 창에서 「덮어쓰기」를 골라 놓고 묻고, 그대로 확인하면 빈 파일이 학생이 쓴 파일을 덮고 output의 옛 결과는 남는다(2026-12-28 해 봄)."""
    return (PC, '다운로드 폴더에서 받은 실습자료를 마우스 오른쪽 단추로 누르고 [압축 풀기]를 누르세요. 창이 하나 뜨면 [압축 풀기]를 한 번 더 누르세요.', f'`{inner}` 폴더가 나오면 됩니다. 사진처럼 압축 파일 이름으로 된 폴더가 먼저 나오면, 그 안에 있어요.' + 더,
            g.pair(g.full(photos[0], '받은 압축 파일과, 압축을 풀어서 생긴 폴더', [zip_box], number=False), g.full(photos[1], f'그 폴더 안에 있는 {inner}', [inner_box], number=False)),
            '<span class="s" style="margin-top:12px">풀다가 같은 이름의 파일이 이미 있다고 나오면, 전에 풀어 둔 폴더가 그 자리에 있는 거예요. 덮어쓰면 전에 하던 것과 섞이니까, 취소하고 그 폴더의 이름을 바꾼 다음 다시 푸세요.</span>')


def open_folder(g):
    return (CODE, '[파일(File)] 메뉴에서 [폴더 열기(Open Folder)]를 누르세요.', '', g.full('1-4/23-open-folder', 'VS Code를 켜고 파일 메뉴를 연 화면', [(46, 4, 114, 42), (70, 204, 424, 240)], number=False))


def pick_folder(g, inner, more=''):
    """어느 폴더까지 들어가야 하는지 가장 헷갈리는 자리 — 고르는 창에서 무엇이 보이면 멈추는지 보인다. 사진은 2-4 영상이라 폴더 이름이 ontology-lab이다."""
    return ('폴더를 고르는 창', f'방금 압축을 푼 `{inner}` 폴더로 들어가세요. `app`과 `data`가 보이면 [폴더 선택(Select Folder)]을 누르세요.', '압축 파일 이름으로 된 폴더가 보이면 먼저 그 안으로 들어가세요. 다른 곳이 열렸으면 왼쪽 목록에서 다운로드를 누르고 찾아가면 됩니다.' + more,
            g.full('2-4/176', 'ontology-lab 폴더에 들어가서 app과 data가 보이는 화면', [(230, 210, 310, 282), (668, 535, 804, 570)]))


def trust(g, cap):
    """Trust를 눌러도 가운데 창은 「You trust this folder」로 바뀐 채 남아 화면을 막는다(2026-12-28 웹 VS Code 1.143에서 봄, 데스크톱 1.151도 같은 기능). 오른쪽 위에 ✕가 여럿이라(VS Code 창 · 맨 위 안내 줄 · Chat 칸) 닫을 것을 사진에서 짚는다."""
    return (CODE, '맨 위에 제한 모드(Restricted Mode)라고 나오면 [관리(Manage)]를 누르고, 이어서 나온 화면에서 [신뢰(Trust)]를 누르세요.', '누른 뒤에도 창이 떠 있으면 {3} 그 창의 오른쪽 위에 있는 [✕]를 눌러 닫으세요. 닫아야 왼쪽의 파일과 Codex를 누를 수 있어요.',
            g.full('2-4/218', cap, [(508, 42, 568, 74), (664, 582, 772, 622), (1614, 131, 1647, 162, 3, 'r')]))


def new_terminal(g):
    return (CODE, '위쪽 메뉴에서 [터미널(Terminal)], [새 터미널(New Terminal)]을 차례로 누르세요.', '메뉴에 터미널이 안 보이면 맨 위의 [···]를 먼저 누르세요. 화면 아래쪽에 명령을 치는 칸이 열립니다.',
            g.full('1-4/24-terminal', '터미널 메뉴에서 새 터미널을 고르는 화면', [(446, 68, 718, 106, 1, 'l'), (722, 68, 1130, 106)]))


def run(guide):
    """원고의 끝 — 웹쪽만들기.py와 사람이 부르는 길."""
    sys.stdout.reconfigure(encoding='utf-8')
    a = argparse.ArgumentParser(); a.add_argument('--나갈곳', type=Path, required=True); a.add_argument('--실전반', action='store_true'); o = a.parse_args()
    o.나갈곳.mkdir(parents=True, exist_ok=True); guide(True if o.실전반 else False).write(o.나갈곳 / (Path(sys.argv[0]).stem + ('-plus' if o.실전반 else '') + '.html'))
