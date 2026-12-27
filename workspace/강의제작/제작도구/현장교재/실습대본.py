"""현장에서 실습을 맡은 강사가 볼 대본을 두 가지로 낸다. 장면마다 「지금 누를 것 · 그대로 읽을 말 · 이렇게 보이면 맞는 화면」이 짝지어 있다.
- `대본 창.pyw` — 실습하는 화면 위에 뜨고 빔에는 나가지 않는 창(`대본창_틀.pyw`에 내용을 채운다). 부탁 글과 명령은 F6이 복사해 준다
- `… 실습 대본 (탭용).pdf` — 태블릿에서 한 장씩 넘겨 본다. 종이로 뽑아도 된다
같은 폴더에 학생이 받는 실습자료를 `연습용/`과 `수업용/`으로 두 벌, 완성본을 `완성본/`에 풀어 준다. 연습한 폴더에는 답이 채워져 수업에서 다시 쓸 수 없다. 이미 있는 폴더는 강사가 쓰던 것이라 건드리지 않는다.

쓰는 법: <py> 실습대본.py <벌> <통합반|실전반> <현장 회> <나갈 폴더>      나갈 폴더는 강사 바탕화면의 `<반> 현장 N회 실습`. 저장소 안에 두면 Codex가 이 저장소의 규칙 파일까지 읽는다
원고는 `<벌>/실습대본/<실습 번호>.txt`(그 벌의 실습 장마다 하나)와 `준비.txt`다. 줄 머리가 뜻을 정한다.
  `# 번호 이름`  `## 단계 번호와 이름 | 알림`(번호와 이름은 웹 가이드와 같아야 한다. 알림이 「추가 단계」로 시작하면 실전반만)
  `@ 사진 설명`  장면 하나의 시작. 가이드 사진의 설명 앞부분을 적는다(다른 가이드의 사진은 `[2-8] …`, 그 단계의 표와 그림은 `표` · `그림`, 사진이 없으면 `-`). 사진이 더 있으면 다음 줄에 `+ 사진 설명`
  `> 할 일`  `= 복사할 것`(부탁 · 쿼리, 아니면 명령이나 찾을 글 그대로 — 가이드에 있는 글이어야 한다. 가이드에 없는 명령은 `=! …`)  나머지 줄은 읽을 말, `**굵게**`는 형광펜
  `? 막힌 모습 | 할 일`  `( 끝 )` 여기서 교재로 돌려준다  `( 정리로 )` 추가 단계를 마치고 정리 장으로 돌아간다
말은 학생에게 낸 실습 영상의 확정 대본(`산출물/<반>/실습/NN회차/대본/`)에서 왔다. AI가 쓰는 이름과 개수는 받을 때마다 달라서, 화면에 나온 대로 읽으라고 할 일에 적어 둔다.
사진 · 단계 이름 · 복사할 글은 만들 때 웹 가이드에서 읽어 오고, 원고와 어긋나면 멈춘다."""
import base64
import html
import io
import json
import re
import sys
import zipfile
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import 강사용  # noqa: E402
import 원고 as 원고틀  # noqa: E402

읽어오기 = '''() => { const 단계 = {top: {사진: [], 복사: []}}; let cur = 'top';
 for (const e of document.querySelectorAll('body *')) {
  if (/^s\\d+$/.test(e.id)) { cur = e.id; 단계[cur] = {사진: [], 복사: []} }
  if (e.tagName === 'FIGURE') { const c = e.querySelector('figcaption'); 단계[cur].사진.push(c ? c.innerText.replace(/\\u2060/g, '').replace(/\\s+/g, ' ').trim() : '') }
  if (e.tagName === 'PRE' && e.parentElement.className === 'copy') 단계[cur].복사.push([!!e.closest('details'), e.textContent.replace(/[\\u2060\\u200b]/g, '')]) }
 return 단계 }'''


def 멈춤(*글):
    raise SystemExit('멈춤: ' + ' '.join(map(str, 글)))


def 원고읽기(p):
    번호, 이름 = p.read_text(encoding='utf-8').split('\n', 1)[0][2:].split(' ', 1)
    장면들, 단계, 알림, 장 = [], '', '', None
    for n, l in enumerate(p.read_text(encoding='utf-8').split('\n')[1:], 2):
        l = l.rstrip()
        if l.startswith('## '):
            단계, _, 알림 = (x.strip() for x in l[3:].partition('|'))
            장 = None
        elif l.startswith('@ ') or l.startswith('? ') and 장 is None:
            장 = dict(줄=n, 단계=단계, 알림=알림, 추가=알림.startswith('추가 단계'), 사진=[l[2:]] if l[0] == '@' and l != '@ -' else [], 할일=[], 복사=[], 말=[], 막힘=[], 끝=False, 정리로=False)
            장면들.append(장)
            if l[0] == '?':
                장['막힘'].append([x.strip() for x in l[2:].split('|')])
        elif not l:
            continue
        elif 장 is None:
            멈춤(f'{p.name}:{n} 장면(`@`)이 시작되기 전의 줄이다 — {l[:40]}')
        elif l.startswith('+ '):
            장['사진'].append(l[2:])
        elif l.startswith('> '):
            장['할일'].append(l[2:])
        elif l.startswith('= ') or l.startswith('=! '):
            장['복사'].append(l[2:] if l[1] == ' ' else '!' + l[3:])
        elif l.startswith('? '):
            장['막힘'].append([x.strip() for x in l[2:].split('|')])
        elif l in ('( 끝 )', '( 정리로 )'):
            장[l[2:-2]] = True
        else:
            if l.count('**') % 2:
                멈춤(f'{p.name}:{n} `**`의 짝이 맞지 않는다')
            장['말'].append(l)
    return 번호, 이름, 장면들


class 가이드들:
    """웹 가이드에서 사진 · 단계 이름 · 복사할 글을 읽는다. 사진은 빨간 표시까지 찍힌 그대로 뽑는다."""

    def __init__(s, 브라우저, 반):
        s.브, s.반, s.쪽, s.여는중 = 브라우저, 반, {}, {}

    def 부르기(s, 번호):
        주소, 제목, _, 장들 = 강사용.가이드(번호, s.반)
        pg = s.브.new_page(viewport={'width': 1400, 'height': 1000}, device_scale_factor=1.6)
        pg.goto(주소, wait_until='commit', timeout=90000)
        return 주소, 제목, 장들, pg

    def 미리(s, 번호들):
        """한 쪽이 몇 MB라 차례로 기다리면 오래 걸린다 — 먼저 다 불러 놓는다."""
        s.여는중 = {b: s.부르기(b) for b in 번호들}

    def 열기(s, 번호):
        if 번호 not in s.쪽:
            주소, 제목, 장들, pg = s.여는중.pop(번호) if 번호 in s.여는중 else s.부르기(번호)
            pg.wait_for_load_state('load', timeout=90000)
            pg.wait_for_timeout(500)
            s.쪽[번호] = dict(주소=주소, 제목=제목, 단계={n: 이름 for _, 줄 in 장들 for n, _, 이름 in 줄}, 것=pg.evaluate(읽어오기), 그림=pg.query_selector_all('figure'), 글=pg.evaluate('document.body.textContent'), 창=pg, 찍음={})
        return s.쪽[번호]

    def 사진(s, 번호, 단계번호, 설명, 어디):
        m = re.match(r'\[([\d-]+)\] (.+)', 설명)
        if m:
            번호, 단계번호, 설명 = m[1], '', m[2]
        g = s.열기(번호)
        if 설명 in ('표', '그림'):
            표, e = f'{번호}/s{단계번호}{설명}', g['창'].query_selector(f'#s{단계번호} ' + {'표': 'table', '그림': 'svg.map'}[설명])
            if not e:
                멈춤(f'{어디} 가이드 {번호}의 {단계번호}번에 {설명}이 없다')
            if 표 not in g['찍음']:
                e.scroll_into_view_if_needed()
                g['찍음'][표] = Image.open(io.BytesIO(e.screenshot())).convert('RGB')
            return 표, g['찍음'][표], f'가이드 {단계번호}번에 있는 {설명}'
        모두 = [(k, c) for k, v in g['것'].items() for c in v['사진']]
        for 후보 in ([i for i, (k, _) in enumerate(모두) if k == f's{단계번호}'], range(len(모두))):
            맞 = [i for i in 후보 if 모두[i][1] == 설명] or [i for i in 후보 if 모두[i][1].startswith(설명)]
            if len(맞) == 1:
                break
        else:
            멈춤(f'{어디} 가이드 {번호}에서 사진 「{설명}」을 하나로 고르지 못했다({len(맞)}개)')
        i = 맞[0]
        if i not in g['찍음']:
            e = g['그림'][i].query_selector('.shot')
            e.scroll_into_view_if_needed()
            g['찍음'][i] = Image.open(io.BytesIO(e.screenshot())).convert('RGB')
        return f'{번호}/{i}', g['찍음'][i], re.split(r'(?<=[.?!]) ', 모두[i][1])[0]


def 복사할것(g, 단계번호, 것, 어디):
    """[(단추에 적을 이름, 복사될 글)] — 가이드의 그 단계에 있는 글만 쓴다."""
    칸들, 답 = g['것'].get(f's{단계번호}', {'복사': []})['복사'], []
    for x in 것:
        if x[0] == '!':
            x = 글 = x[1:]
        elif x == '부탁':
            글 = next((t for 접힘, t in 칸들 if 접힘), None)
        elif x == '쿼리':
            글 = next((t for 접힘, t in 칸들 if not 접힘 and t.startswith('MATCH')), None)
        else:
            글 = x if any(t == x for v in g['것'].values() for _, t in v['복사']) else None
        if 글 is None:
            멈춤(f'{어디} 복사할 것 「{x}」이 가이드에 없다')
        답.append(({'부탁': 'Codex에 보낼 글', '쿼리': '쿼리'}.get(x, x), 글))
    return 답


def 모으기(벌, 반, 가):
    """[(번호, 이름, 받는 장, 돌려줄 장, 가이드, 장면들)] — 벌의 실습 장 차례대로."""
    폴더, 답 = HERE / 벌 / '실습대본', []
    번호, 이름, 장면들 = 원고읽기(폴더 / '준비.txt')
    답.append(dict(번호=번호, 이름=이름, 장=None, 가=None, 장면=장면들))
    교재 = 원고틀.읽기(벌).장들
    가.미리(dict.fromkeys(b for 장 in 교재 if 장.get('구분') == '실습' for b in re.findall(r'\d+-\d+', 장.get('가이드', ''))))
    for n, 장 in enumerate(교재, 1):
        for b in re.findall(r'\d+-\d+', 장.get('가이드', '')) if 장.get('구분') == '실습' else []:
            p = 폴더 / f'{b}.txt'
            if not p.is_file():
                멈춤(f'교재 {n}장의 실습 {b}의 원고가 없다 — {p}')
            번호, 이름, 장면들 = 원고읽기(p)
            g = 가.열기(b)
            if f'{번호} 실습 · {이름}' not in g['제목'] and 이름 not in g['제목']:
                멈춤(f'{p.name} 이름 「{이름}」이 가이드 제목 「{g["제목"]}」과 다르다')
            if 반 != '실전반':
                장면들 = [x for x in 장면들 if not x['추가']]
            답.append(dict(번호=번호, 이름=이름, 장=n, 가=g, 장면=장면들))
    for x in 답:
        # 정리 장의 첫 장면에서 추가 단계로 갔다가, 추가 단계를 마치면 그 장면으로 돌아온다
        정리 = next((i for i, y in enumerate(x['장면']) if y['단계'] == next((z['단계'] for z in x['장면'] if z['끝']), None)), None)
        추가 = next((i for i, y in enumerate(x['장면']) if y['추가']), None)
        for i, 장 in enumerate(x['장면']):
            장['갈곳'] = 정리 if 장['정리로'] else 추가 if i == 정리 else None
        for 장 in x['장면']:
            어디 = f'{x["번호"]}.txt:{장["줄"]}'
            m = re.match(r'(\d+) (.+)', 장['단계'])
            단계번호 = m[1] if m else ''
            if m and x['가']['단계'].get(m[1]) != m[2]:
                멈춤(f'{어디} 단계 「{장["단계"]}」이 가이드의 「{x["가"]["단계"].get(m[1])}」과 다르다')
            장['앵커'] = f'#s{단계번호}' if m else ''
            장['사진'] = [가.사진(x['번호'], 단계번호, 설명, 어디) for 설명 in 장['사진']]
            장['복사'] = 복사할것(x['가'], 단계번호, 장['복사'], 어디) if 장['복사'] else []
            for f in re.findall(r'(?<![\w./])[\w]+\.(?:csv|md|py|json|cypher)\b', ' '.join(장['할일'])):
                if x['가'] and f not in x['가']['글']:
                    멈춤(f'{어디} 파일 {f}가 가이드에 없다')
    return 답


# ── 대본창 ───────────────────────────────────────────
def 창사진(im):
    im = im.copy()
    im.thumbnail((700, 400), Image.LANCZOS)
    b = io.BytesIO()
    im.quantize(96, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(b, 'PNG', optimize=True)
    return base64.b64encode(b.getvalue()).decode()


def 창말(t):
    """가이드에서 복사하라는 말을 F6으로 바꾼다 — 창에서는 키 하나로 복사된다."""
    for a, b in ((r'가이드 \d+번에서 「정답 보기」를 누르고 「복사」를 누릅니다', 'F6을 누르면 부탁할 글이 복사됩니다'), (r'가이드 \d+번의 「정답 보기」 글을 복사해서', 'F6으로 글을 복사해서'), (r'가이드 \d+번의 「정답 보기」 글을 보', 'F6으로 글을 복사해 보'),
                 (r'「정답 보기」 글을 복사해서', 'F6으로 글을 복사해서'), (r'가이드 \d+번의 부탁 글을 보', 'F6으로 글을 복사해 보'), (r'가이드 \d+번의 쿼리를 복사해서', 'F6으로 쿼리를 복사해서')):
        t = re.sub(a, b, t)
    return t


def 명령떼기(t):
    """(앞글, 치거나 찾을 글) — 뒤엣것은 글꼴을 달리해 눈에 띄게 한다."""
    m = re.fullmatch(r'(.*(?:칩니다|찾습니다): )(.+)', t)
    return (m[1], m[2]) if m else (t, '')


def 대본창(이름, 실습들, 나갈):
    사진, 줄 = {}, []
    for x in 실습들:
        for 장 in x['장면']:
            for 표, im, _ in 장['사진']:
                사진.setdefault(표, im)
        줄.append(dict(번호=x['번호'], 이름=('' if x['장'] is None else f'실습 {len(줄)} · ') + (x['이름'] if x['장'] is None else f'{x["번호"]} {x["이름"]}'),
                      안내='연습할 때부터 수업 당일까지 볼 것' if x['장'] is None else f'교재 {x["장"]}장에서 받아 {x["장"] + 1}장으로 돌려줍니다',
                      주소=x['가']['주소'] if x['가'] else '', 빔=x['장'] is not None,
                      장면=[dict(제목=장['단계'], 참고=장['알림'], 추가=장['추가'], 할일=[명령떼기(창말(t)) for t in 장['할일']], 말=장['말'], 막힘=장['막힘'], 끝=장['끝'], 정리로=장['정리로'], 갈곳=장['갈곳'], 앵커=장['앵커'], 복사=장['복사'], 사진=[(a, 설명) for a, _, 설명 in 장['사진']]) for 장 in x['장면']]))
    틀 = (HERE / '대본창_틀.pyw').read_text(encoding='utf-8')
    빈칸 = re.findall(r'(?m)^자료 = None.*$', 틀)
    if len(빈칸) != 1:
        멈춤('대본창_틀.pyw에서 자료를 채울 줄을 찾지 못했다')
    채움 = "자료 = json.loads(r'''" + json.dumps({'제목': 이름, '실습': 줄}, ensure_ascii=True) + "''')\n자료['사진'] = {\n" + ''.join(f"    {a!r}: '{창사진(im)}',\n" for a, im in 사진.items()) + '}'
    나갈.write_bytes(틀.replace(빈칸[0], 채움).encode('utf-8'))


# ── 탭용 ─────────────────────────────────────────────
CSS = '''@page{size:297mm 210mm;margin:0}*{box-sizing:border-box}html,body{margin:0;background:#fff}body{font-family:"Malgun Gothic",sans-serif;color:#1d2733;word-break:keep-all;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.p{width:297mm;height:210mm;overflow:hidden;break-after:page;display:grid;grid-template:14mm 1fr/148mm 1fr;gap:5mm 8mm;padding:0 10mm 8mm}.p:last-child{break-after:auto}
header{grid-column:1/-1;margin:0 -10mm;padding:0 10mm;background:#12284B;color:#fff;display:flex;align-items:center;gap:4mm}header b{font-size:13pt;color:#a9c3e6}header h2,header .t{margin:0;font-size:17pt;font-weight:700}header .n{font-size:12pt;font-weight:700;background:#ffe98a;color:#4d3800;border-radius:2mm;padding:.8mm 3mm}header .c{margin-left:auto;font-size:12pt;color:#c9d6e8;white-space:nowrap}
.l,.r{min-height:0;overflow:hidden}.do{margin:0 0 4mm;padding:3mm 4mm 3mm 9mm;background:#e6eff9;border-radius:2.5mm;font-size:13.5pt;line-height:1.5;font-weight:700;color:#1B5FAA}.do li{margin:.6mm 0;overflow-wrap:anywhere}.do code{font:700 13.5pt Consolas,"Malgun Gothic",monospace;color:#1d2733;background:#fff;border-radius:1mm;padding:.2mm 1.4mm;display:inline-block}.nb{white-space:nowrap}.l img{display:block;border:.3mm solid #cfd8e3;border-radius:1.5mm}.l .cap{margin:1mm 0 3.5mm;font-size:11pt;line-height:1.35;color:#5D6876}
.r{font-size:19pt;line-height:1.62}.r p{margin:0 0 .62em}.r mark{background:#ffe98a;color:inherit;font-weight:700;padding:0 .1em}.end{font-size:.8em;color:#1c7c4a;font-weight:700}.go{margin:0 0 4mm;font-size:13.5pt;font-weight:700}.go a{color:#1c7c4a}
.w{grid-column:1/-1;overflow:hidden;font-size:15pt;line-height:1.55}.w dl{margin:0;display:grid;grid-template-columns:92mm 1fr}.w dt,.w dd{margin:0;padding:3.2mm 3mm;border-bottom:.3mm solid #dce3ea}.w dt{font-weight:700;color:#1B5FAA}
.toc{grid-column:1/-1;overflow:hidden;font-size:11pt;line-height:1.3}.toc>p{margin:0 0 4mm;font-size:13pt;color:#445}.cols{display:grid;grid-template-columns:repeat(3,1fr);gap:7mm}.cols h3{margin:0 0 1mm;font-size:14pt}.cols .s{margin:0 0 2mm;color:#5D6876;font-size:11.5pt}.cols ol{list-style:none;margin:0;padding:0}.cols a{color:#1d2733;text-decoration:none;display:block;padding:.62mm 0;border-bottom:.2mm solid #e6ebf1}.cols h3 a{color:#1B5FAA;border:0}.cols .x{color:#8a6a1f}'''
맞추기 = '''() => { const 넘침 = [];
 for (const p of document.querySelectorAll('.p')) {
  const l = p.querySelector('.l'), r = p.querySelector('.r'), w = p.querySelector('.w,.toc');
  if (l) { const im = [...l.querySelectorAll('img')], d = l.querySelector('.do'); const 남음 = l.clientHeight - (d ? d.offsetHeight + 16 : 0) - [...l.querySelectorAll('.go')].reduce((a, x) => a + x.offsetHeight + 16, 0) - [...l.querySelectorAll('.cap')].reduce((a, x) => a + x.offsetHeight + 18, 0);
   const W = l.clientWidth, 높이 = im.reduce((a, x) => a + W * x.naturalHeight / x.naturalWidth, 0), 배 = Math.min(1, 남음 / 높이); im.forEach(x => x.style.width = W * 배 + 'px'); if (배 < .55) 넘침.push([p.id, '사진 자리', 배]) }
  if (r) { let s = 19; while (r.scrollHeight > r.clientHeight && s > 15) { s -= .5; r.style.fontSize = s + 'pt' } if (r.scrollHeight > r.clientHeight) 넘침.push([p.id, '말', r.scrollHeight / r.clientHeight]) }
  if (l && l.scrollHeight > l.clientHeight + 2) 넘침.push([p.id, '왼쪽', l.scrollHeight / l.clientHeight]);
  if (w && w.className === 'w') { let s = 15; while (w.scrollHeight > w.clientHeight && s > 12.5) { s -= .25; w.style.fontSize = s + 'pt' } }
  if (w && w.scrollHeight > w.clientHeight + 2) 넘침.push([p.id, '표', w.scrollHeight / w.clientHeight]) }
 return [넘침, [...document.querySelectorAll('.r')].map(x => parseFloat(getComputedStyle(x).fontSize) * .75)] }'''


def 탭사진(im):
    b = io.BytesIO()
    im = im.copy()
    im.thumbnail((1376, 1100), Image.LANCZOS)
    im.save(b, 'JPEG', quality=80)
    return 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()


def 탭용(이름, 실습들, 나갈, 브라우저):
    e, 몸, 담음 = html.escape, [], {}
    붙임 = lambda t: re.sub(r'\d+-\d+', r'<span class="nb">\g<0></span>', e(t))      # 2-5가 줄 끝에서 갈라지지 않게
    굵 = lambda t: re.sub(r'\*\*(.+?)\*\*', r'<mark>\1</mark>', 붙임(t))
    일 = lambda t: 붙임(명령떼기(t)[0]) + (f'<code>{e(명령떼기(t)[1])}</code>' if 명령떼기(t)[1] else '')
    칸 = ''
    for n, x in enumerate(실습들):
        앞, 줄 = None, ''
        for j, 장 in enumerate(x['장면']):
            if 장['단계'] != 앞:
                줄 += f'<li><a{" class=x" if 장["추가"] else ""} href="#p{n}-{j}">{e(장["단계"])}{" (추가)" if 장["추가"] else ""}</a></li>'
            머리 = (f'<header><b>{e(x["번호"])}</b><{"h2" if 장["단계"] != 앞 else "div class=t"}>{e(장["단계"])}</{"h2" if 장["단계"] != 앞 else "div"}>' + (f'<span class="n">{e(장["알림"])}</span>' if 장['알림'] else '') + f'<span class="c">{j + 1} / {len(x["장면"])}</span></header>')
            if 장['막힘']:
                안 = '<div class="w"><dl>' + ''.join(f'<dt>{e(a)}</dt><dd>{e(b)}</dd>' for a, b in 장['막힘']) + '</dl></div>'
            else:
                for 표, im, _ in 장['사진']:
                    담음.setdefault(표, 탭사진(im))
                안 = ('<div class="l"><ul class="do">' + ''.join(f'<li>{일(t)}</li>' for t in 장['할일']) + '</ul>' + (f'<p class="go"><a href="#p{n}-{장["갈곳"]}">→ {"정리하고 돌려주기 장으로 돌아가기" if 장["정리로"] else "시간이 남으면 추가 단계부터 하기"}</a></p>' if 장['갈곳'] is not None else '') + ''.join(f'<img src="{담음[표]}" alt=""><p class="cap">{붙임(설명)}</p>' for 표, _, 설명 in 장['사진']) + '</div><div class="r">' + ''.join(f'<p>{굵(t)}</p>' for t in 장['말'])
                     + (f'<p class="end">→ 교재 {x["장"] + 1}장으로 돌려줍니다.</p>' if 장['끝'] else '') + '</div>')
            몸.append(f'<section class="p" id="p{n}-{j}">{머리}{안}</section>')
            앞 = 장['단계']
        if x['장']:
            칸 += f'<div><h3><a href="#p{n}-0">실습 {n} · {e(x["번호"])} {e(x["이름"])}</a></h3><p class="s">교재 {x["장"]}장에서 받아 {x["장"] + 1}장으로</p><ol>{줄}</ol></div>'
    표지 = (f'<section class="p" id="toc"><header><div class="t">{e(이름)}</div></header><div class="toc"><p>한 장이 장면 하나입니다. 왼쪽을 하면서 오른쪽을 그대로 읽으면 됩니다. 아래 이름을 누르면 그 장으로 갑니다. '
           f'<a href="#p0-0" style="display:inline;color:#1B5FAA;font-weight:700;border:0">수업 전에 해 둘 것부터 보기</a></p><div class="cols">{칸}</div></div></section>')
    pg = 브라우저.new_page()
    pg.set_content(f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>{e(이름)}</title><style>{CSS}</style></head><body>{표지}{"".join(몸)}</body></html>', wait_until='load')
    pg.emulate_media(media='print')
    pg.wait_for_timeout(300)
    넘침, 크기 = pg.evaluate(맞추기)
    if 넘침:
        멈춤('한 장에 다 들어가지 않는 장면이 있다 — 장면을 나눈다', 넘침)
    pg.pdf(path=str(나갈), prefer_css_page_size=True, print_background=True, outline=True, tagged=True)
    return len(몸) + 1, min(크기), max(크기)


# ── 실습 폴더 ─────────────────────────────────────────
def 묶음(반, 종류, 번호):
    """학생에게 낸 ZIP의 원본 — 드라이브 정리판이 어느 파일을 올렸는지 적은 표에서 찾는다."""
    표 = json.loads((HERE.parent / '배포/정리판원본.json').read_text(encoding='utf-8'))
    for b in dict.fromkeys((반, '통합반')):
        맞 = [v for 회차 in 표[b].values() if isinstance(회차, dict) for k, v in 회차.items() if k.startswith(f'{종류} · {번호} 실습')]
        if len(맞) == 1:
            return HERE.parents[1] / '산출물' / 맞[0]
    멈춤(f'{반} {종류} {번호}의 원본을 정리판원본.json에서 하나로 찾지 못했다')


def 차리기(벌, 반, 폴더):
    """연습용 · 수업용 · 완성본을 푼다. [(어디, 새로 풀었나)]"""
    일 = []
    for 장 in 원고틀.읽기(벌).장들:
        if 장.get('구분') == '실습':
            일 += [(곳, '실습자료', z) for z in re.findall(r'\d+-\d+', 장['자료']) for 곳 in ('연습용', '수업용')] + [('완성본', '완성본', b) for b in re.findall(r'\d+-\d+', 장['가이드'])]
    답 = []
    for 곳, 종류, 번호 in dict.fromkeys(일):
        with zipfile.ZipFile(묶음(반, 종류, 번호)) as z:
            이름 = {x.split('/')[0] for x in z.namelist()}
            if len(이름) != 1:
                멈춤(f'{종류} {번호} ZIP의 맨 위가 폴더 하나가 아니다')
            자리 = 폴더 / 곳 / 이름.pop()
            if not 자리.exists():
                z.extractall(폴더 / 곳)
                답.append((f'{곳}/{자리.name}', True))
            else:
                답.append((f'{곳}/{자리.name}', False))
    return 답


def main(argv):
    if len(argv) != 4 or argv[1] not in ('통합반', '실전반'):
        raise SystemExit(__doc__)
    벌, 반, 회, 폴더 = argv[0], argv[1], argv[2], Path(argv[3])
    이름 = f'{반} 현장 {회}회 실습 대본'
    폴더.mkdir(parents=True, exist_ok=True)
    창, 탭 = 폴더 / '대본 창.pyw', 폴더 / f'{이름} (탭용).pdf'
    with sync_playwright() as p:
        b = p.chromium.launch(channel='msedge')
        실습들 = 모으기(벌, 반, 가이드들(b, 반))
        대본창(이름, 실습들, 창)
        장, 작은, 큰 = 탭용(이름, 실습들, 탭, b)
        b.close()
    for x in 실습들:
        print(x['번호'], x['이름'], '| 장면', len(x['장면']), '| 읽을 말', sum(len(t.replace(' ', '')) for 장 in x['장면'] for t in 장['말']), '자 | 복사할 것', sum(len(장['복사']) for 장 in x['장면']))
    print(f'탭용 {장}장, 말 글자 {작은:.1f} ~ {큰:.1f}pt')
    for f in (창, 탭):
        print(f.name, f'{f.stat().st_size / 1e6:.1f}MB')
    for 곳, 새로 in 차리기(벌, 반, 폴더):
        print(곳, '새로 풀었다' if 새로 else '이미 있어 그대로 두었다')


if __name__ == '__main__':
    main(sys.argv[1:])
