"""현장에서 실습을 맡은 강사가 볼 대본을 두 가지로 낸다. 장면마다 「지금 누를 것 · 그대로 읽을 말 · 이렇게 보이면 맞는 화면」이 짝지어 있다.
- `대본 창.pyw` — 실습하는 화면 위에 뜨고 빔에는 나가지 않는 창(`대본창_틀.pyw`에 내용을 채운다). 부탁 글과 명령은 F6이 복사해 준다
- `… 실습 대본 (탭용).pdf` — 태블릿에서 한 장씩 넘겨 본다. 종이로 뽑아도 된다
같은 폴더에 학생이 받는 현장 교재(단추가 든 판)를 담고, 실습자료를 `연습용/`과 `수업용/`으로 두 벌, 완성본을 `완성본/`에 풀어 준다. 연습한 폴더에는 답이 채워져 수업에서 다시 쓸 수 없다. 이미 있는 폴더는 강사가 쓰던 것이라 건드리지 않는다.

쓰는 법: <py> 실습대본.py <벌> <통합반|실전반> <현장 회> <나갈 폴더> [--키 <학생 키 파일> <예비 키 파일>] [--포털 <강사 PC의 포털 폴더>]      나갈 폴더는 강사 바탕화면의 `<반> 현장 N회 실습`. 저장소 안에 두면 Codex가 이 저장소의 규칙 파일까지 읽는다
        키를 주는 실습이 있으면 `--키`로 그 반 키가 든 파일(`작업/_로컬/`의 `LLM_API_KEY=…`)을 준다. 게시판에 붙일 글을 `키 (빔에 열지 마세요)/`에 두고(창의 F6이 누를 때 읽는다), `수업용/` 폴더에 강사가 쓸 .env를 넣어 둔다. 대본과 PDF에는 키가 들어가지 않는다
        <py> 실습대본.py <수업.json> <나갈 폴더> [--키 <파일> …]      교재 쪽도 웹 가이드도 없이 가이드 한 파일로 실습 하나를 하는 수업. 원고 폴더가 저장소 밖(작업 폴더)에 있어도 된다. 원고는 `준비.txt`와 `실습.txt`(첫 줄 `# <이름표> <가이드 제목>`), 그 수업에만 나오는 영어 이름의 소리는 옆의 `읽는법.json`, 가이드에 없는 화면은 `사진/`이다
        `수업.json`은 {"이름": 대본의 이름, "가이드": 가이드 파일, "담기": {"나갈 폴더 안의 자리": "원본 파일이나 폴더"}}이고 자리는 그 파일이 있는 곳에서 센다. 「가이드」를 한 번 열어 두면 장면을 넘길 때마다 그 장면의 단계나 사진으로 스스로 옮겨 가니, 대본에는 「가이드 탭을 누릅니다」라고만 적는다. 강사가 화면으로 보여 줄 완성본은 `완성본/<이름>`에 담으면 「▶」 `* 완성본열기 | …`가 그 안의 `열기.bat`을 켠다. 다 만들면 단계마다 몇 분에 시작하는지를 찍는다
        그날 글에 주소와 키를 함께 실으면 `게시글.txt`에 {주소} · {키} 자리를 두고, "담기"에 `"키 (빔에 열지 마세요)/학생에게 줄 글.txt": "게시글.txt"`, 준비.txt에 `=@ 키 (빔에 열지 마세요)/학생에게 줄 글.txt | …`라고 적는다. 수업에 낼 판은 `--키`로 `LLM_RELAY_URL=` · `LLM_API_KEY=`가 든 파일들을 주고 짓는다. 주지 않으면 그 글은 담지 않고 F6이 「없습니다」라고 알린다({키}라는 글자가 학생에게 나가지 않게). 키 값은 그 글에만 있고, 다른 데 들어 있으면 멈춘다
        게시판에 붙일 글은 원고 옆 `게시글.txt`({키} 자리에 키가 들어간다)다. `--포털`을 주면 「▶」 켜기 줄이 그 폴더의 `setup/시작.bat`도 켠다. 진짜 포털을 보여 주는 장면은 `* 포털열기 | …`로 열고, 꺼져 있으면 창이 사진으로 하라고 알리니 그 장면의 사진과 말은 사진만으로도 되게 쓴다
원고는 `<벌>/실습대본/<실습 번호>.txt`(그 벌의 실습 장마다 하나)와 `준비.txt`(교실에 가서 볼 것)다. 처음 해 보는 강사가 맨 먼저 따라 할 `연습.txt`가 있으면 그것이 맨 앞에 놓이고 준비는 맨 뒤로 간다. 연습은 `( 이어서 )`로 끝나 첫 실습으로 바로 이어진다. 연습이 없으면 준비가 맨 앞이고, 다 보면 첫 화면으로 나온다(이론이 먼저라 창을 닫아 두었다가 다시 켠다). 줄 머리가 뜻을 정한다.
  `# 번호 이름`  `## 단계 번호와 이름 | 알림`(번호와 이름은 웹 가이드와 같아야 한다. 알림이 「추가 단계」로 시작하면 실전반만)
  `@ 사진 설명`  장면 하나의 시작. 가이드 사진의 설명 앞부분을 적는다(다른 가이드의 사진은 `[2-8] …`, 그 단계의 표와 그림은 `표` · `그림`(둘째 것은 `표 2`), 가이드에 없는 화면은 원고 옆 `사진/`에 두고 `사진/<파일>.png 설명`, 사진이 없으면 `-`). 가이드 설명이 앞 사진에 기대어 혼자서는 뜻이 안 서면 `가이드 설명 => 보일 설명`. 사진이 더 있으면 다음 줄에 `+ 사진 설명`
  `> 할 일`(말하기 전에)  `~ 할 일`(말하는 사이에 — 보내기, 치기, 기다리기. 적힌 차례대로 하고 읽으면 되게 그 자리에 둔다)  `= 복사할 것`(부탁(그 단계의 둘째 글은 `부탁 2`) · 쿼리, 아니면 명령이나 찾을 글 그대로 — 가이드에 있는 글이어야 한다. 가이드에 없는 명령은 `=! …`, 대본에 적어 둘 수 없는 키 글은 창 옆의 파일 `=@ 폴더/파일.txt | 단추 이름`)  `* 할일 | 창에 적을 글 | 탭용에 적을 글` 누르면 창이 해 주는 일(`대본창_틀.pyw`의 `켜기` · `키넣기`)  나머지 줄은 읽을 말, `**굵게**`는 형광펜
  `? 막힌 모습 | 할 일`  `( 끝 )` 여기서 교재로 돌려준다  `( 이어서 )` 교재 한 장에 실습이 둘일 때 앞 실습의 끝 — 빔을 켜 둔 채 다음 실습으로 간다  `( 정리로 )` 추가 단계를 마치고 정리 장으로 돌아간다  `( 쉼 )` 쉬는 시간 — 이 장면에 있는 동안은 대본 창이 몇 분째인지 세지 않는다
기다리는 시간은 할 일에 「2분쯤 걸려요」 · 「1분 10초쯤 기다립니다」처럼 적으면 도구가 세고, 화면에 나오는 글은 「 」로 묶어 세지 않게 한다. 할 일에 적은 `〈때〉`는 그 장면을 마칠 때, 알림에 적은 것은 그 단계를 시작할 때 창 아래의 시계가 몇 분인지로 바뀐다 — 저마다 제 빠르기로 하는 실습에서 강사가 언제 넘어가도 되는지를 이 숫자로 안다. 말을 고치면 숫자도 따라 바뀌니 손으로 적지 않는다. 준비 글에서는 `〈수업〉` · `〈쉬는 시간까지〉` · `〈빠르게 쉬는 시간까지〉`가 모두 몇 분인지로 바뀐다(쉬는 시간은 `( 쉼 )` 장면의 「○분 쉬」에서 읽는다).
읽을 말 안의 `{{ … }}`는 시간이 모자랄 때 건너뛰어도 되는 말이다(할 일과 복사할 것은 `~ {{ … }}`처럼 줄 통째로). 창에서는 흐린 글이고 「빠르게」를 누르면 사라진다. 다 그 안에 든 장면과, 알림에 「건너뛰세요」가 있는 단계 · 추가 단계는 F9가 지나친다. 알림의 「시작했으면 …까지 하세요」와 「N번을 했으면 꼭 하세요」는 바꿔 본 것을 되돌리는 일이 남은 단계라, 하던 중이면 지나치지 않는다. 표시는 윤문까지 끝난 말에 하고, 남는 말만 이어 읽어 본다.
읽을 말에 든 영어 이름은 그 이름이 처음 나오는 자리에 읽는 소리를 작게 달아 준다(`읽는법.json`). 표에 없는 이름이 있으면 멈추니 표에 더한다.
학생은 가이드와 실습자료를 현장 교재 실습 쪽의 단추로 연다(온라인 게시물을 하나씩 찾아가지 않는다). 그래서 실습마다 그 쪽을 띄우고 시작하고, 말에 적은 교재 쪽 번호가 실제와 다르면 멈춘다. 그 쪽의 그림은 내는 판에서 뽑아 `사진/교재_N쪽.png`로 둔다.
말은 학생에게 낸 실습 영상의 확정 대본(`산출물/<반>/실습/NN회차/대본/`)에서 왔다. AI가 쓰는 이름과 개수는 받을 때마다 달라서, 화면에 나온 대로 읽으라고 할 일에 적어 둔다.
사진 · 단계 이름 · 복사할 글은 만들 때 웹 가이드에서 읽어 온다. 먼저 전부 맞춰 보고, 원고와 어긋난 줄이 있으면 한꺼번에 알리고 멈춘다. 찍은 사진은 `작업/검사/실습대본_사진/`에 두고, 가이드가 그대로면 다시 찍지 않는다."""
import base64
import ctypes
import hashlib
import html
import io
import json
import re
import shutil
import sys
import time
import zipfile
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))      # 이 PC의 화면 배율을 바로 읽는다
사진자리 = HERE.parents[3] / '작업/검사/실습대본_사진'
import 강사용  # noqa: E402
import 원고 as 원고틀  # noqa: E402

읽어오기 = '''() => { const 단계 = {top: {사진: [], 복사: []}}; let cur = 'top';
 for (const e of document.querySelectorAll('body *')) {
  if (/^s\\d+$/.test(e.id)) { cur = e.id; 단계[cur] = {사진: [], 복사: []} }
  if (e.tagName === 'FIGURE') { const c = e.querySelector('figcaption'); if (c) c.querySelectorAll('b.n').forEach(b => b.textContent = ' ' + '①②③④⑤⑥⑦⑧⑨'[b.textContent - 1] + ' '); 단계[cur].사진.push(c ? c.textContent.replace(/\\u2060/g, '').replace(/\\s+/g, ' ').trim() : '') }
  if (e.tagName === 'PRE' && e.parentElement.className === 'copy') 단계[cur].복사.push([!!e.closest('details'), e.textContent.replace(/[\\u2060\\u200b]/g, '')]) }
 return 단계 }'''


def 멈춤(*글):
    raise SystemExit('멈춤: ' + ' '.join(map(str, 글)))


흐린말 = re.compile(r'\{\{(.+?)\}\}')


def 벗기(t):
    """(표시를 벗긴 글, 줄이 통째로 건너뛰어도 되는 것인가)"""
    m = re.fullmatch(r'\{\{([^{}]+)\}\}', t)
    return (m[1], True) if m else (t, False)


def 원고읽기(p):
    번호, 이름 = p.read_text(encoding='utf-8').split('\n', 1)[0][2:].split(' ', 1)
    장면들, 단계, 알림, 장 = [], '', '', None
    for n, l in enumerate(p.read_text(encoding='utf-8').split('\n')[1:], 2):
        l = l.rstrip()
        if '{{' in l or '}}' in l:
            if re.search(r'\{\{|\}\}', re.sub(r'\{\{[^{}]+\}\}', '', l)) or any(x.count('**') % 2 for x in re.split(r'\{\{|\}\}', l)) or re.match(r'[#@+?*] ', l) or re.match(r'(?:[>~]|=[!@]?) ', l) and not re.fullmatch(r'\S+ \{\{[^{}]+\}\}', l):
                멈춤(f'{p.name}:{n} 건너뛰어도 되는 말의 표시 {{{{ }}}}가 맞지 않는다(할 일과 복사할 것은 줄 통째로 묶는다) — {l[:50]}')
        if l.startswith('## '):
            단계, _, 알림 = (x.strip() for x in l[3:].partition('|'))
            장 = None
            했으면 = re.match(r'(\d+)번을 했으면 꼭', 알림)
            추가 = 알림.startswith('추가 단계')
            # 묶음: 「빠르게」가 켜져도 하던 것이면 지나치지 않는 단계들(8번에서 바꾼 숫자를 9번이 되돌린다)
            묶음 = '추가' if 추가 else 했으면[1] if 했으면 else 단계.split(' ')[0] if '시작했으면' in 알림 else ''
        elif l.startswith('@ ') or l.startswith(('? ', '* ')) and 장 is None:
            장 = dict(줄=n, 단계=단계, 알림=알림, 추가=추가, 건너뜀=추가 or bool(했으면) or '건너뛰' in 알림, 묶음=묶음, 남음=None, 사진=[l[2:]] if l[0] == '@' and l != '@ -' else [], 할일=[], 복사=[], 말=[], 막힘=[], 끝=False, 이어서=False, 정리로=False, 쉼=False)
            장면들.append(장)
            if l[0] == '?':
                장['막힘'].append([x.strip() for x in l[2:].split('|')])
            if l[0] == '*':
                장['할일'].append(tuple(x.strip() for x in l[2:].split('|')))
        elif not l:
            continue
        elif 장 is None:
            멈춤(f'{p.name}:{n} 장면(`@`)이 시작되기 전의 줄이다 — {l[:40]}')
        elif l.startswith('+ '):
            장['사진'].append(l[2:])
        elif l.startswith('> '):
            장['할일'].append(l[2:])
        elif l.startswith('* '):
            장['할일'].append(tuple(x.strip() for x in l[2:].split('|')))
        elif l.startswith('~ '):
            장['말'].append(('일', l[2:]))
        elif l.startswith(('= ', '=! ', '=@ ')):
            장['복사'].append(l[2:] if l[1] == ' ' else l[1] + l[3:])
        elif l.startswith('? '):
            장['막힘'].append([x.strip() for x in l[2:].split('|')])
        elif l in ('( 끝 )', '( 이어서 )', '( 정리로 )', '( 쉼 )'):
            장[l[2:-2]] = True
        else:
            if l.count('**') % 2:
                멈춤(f'{p.name}:{n} `**`의 짝이 맞지 않는다')
            장['말'].append(l)
    return 번호, 이름, 장면들


class 가이드들:
    """웹 가이드에서 사진 · 단계 이름 · 복사할 글을 읽는다. 사진은 빨간 표시까지 찍힌 그대로 뽑는다."""

    def __init__(s, 브라우저, 반, 곁, 파일들=None):
        s.브, s.반, s.곁, s.쪽, s.여는중, s.곳, s.찍나 = 브라우저, 반, 곁, {}, {}, {}, False
        s.파일들 = 파일들 or {}      # {번호: 가이드 파일} — 웹에 내지 않고 한 파일로 주는 가이드

    def 부르기(s, 번호):
        파일 = s.파일들.get(번호)
        주소, 제목, _, 장들 = (파일.as_uri(), *강사용.가이드읽기(파일.read_text(encoding='utf-8'), 파일.name)) if 파일 else 강사용.가이드(번호, s.반)
        pg = s.브.new_page(viewport={'width': 1400, 'height': 1000}, device_scale_factor=1.6)
        return 주소, 제목, 장들, pg, pg.goto(주소, wait_until='commit', timeout=90000)

    def 미리(s, 번호들):
        """한 쪽이 몇 MB라 차례로 기다리면 오래 걸린다 — 먼저 다 불러 놓는다."""
        s.여는중 = {b: s.부르기(b) for b in 번호들}

    def 열기(s, 번호):
        if 번호 not in s.쪽:
            주소, 제목, 장들, pg, 답 = s.여는중.pop(번호) if 번호 in s.여는중 else s.부르기(번호)
            pg.wait_for_load_state('load', timeout=90000)
            if 번호 in s.파일들:      # 접어 둔 답 표도 강사에게는 사진으로 보인다
                pg.evaluate("document.querySelectorAll('details').forEach(d => d.open = true)")
            pg.wait_for_timeout(500)
            판 = 사진자리 / f'{번호}_{s.반}_{hashlib.sha256(s.파일들[번호].read_bytes() if 번호 in s.파일들 else 답.body()).hexdigest()[:12]}'
            for 옛 in 사진자리.glob(f'{번호}_{s.반}_*'):
                if 옛 != 판:
                    shutil.rmtree(옛)
            s.쪽[번호] = dict(판=판, 주소=주소, 제목=제목, 단계={n: 이름 for _, 줄 in 장들 for n, _, 이름 in 줄}, 것=pg.evaluate(읽어오기), 그림=pg.query_selector_all('figure'), 글=pg.evaluate('document.body.textContent'), 창=pg, 찍음={})
        return s.쪽[번호]

    def 찍기(s, g, 표, 요소):
        """요소를 찍은 그림. 맞춰만 보는 동안에는 찍지 않는다."""
        if s.찍나 and 표 not in g['찍음']:
            p = g['판'] / (표.replace('/', '_') + '.png')
            if not p.is_file():
                요소.scroll_into_view_if_needed()
                그림 = 요소.screenshot()
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(그림)
            g['찍음'][표] = Image.open(io.BytesIO(p.read_bytes())).convert('RGB')
        return g['찍음'].get(표)

    def 사진(s, 번호, 단계번호, 설명, 어디):
        설명, _, 보일설명 = 설명.partition(' => ')
        표, 그림, 원래설명 = s.찾기(번호, 단계번호, 설명, 어디)
        return 표, 그림, 보일설명 or 원래설명

    def 찾기(s, 번호, 단계번호, 설명, 어디):
        m = re.match(r'(사진/\S+\.png) (.+)', 설명)
        if m:
            if not (s.곁 / m[1]).is_file():
                멈춤(f'{어디} {s.곁 / m[1]}이 없다')
            return m[1], Image.open(s.곁 / m[1]).convert('RGB'), m[2]
        m = re.match(r'\[([\d-]+)\] (.+)', 설명)
        if m:
            번호, 단계번호, 설명 = m[1], '', m[2]
        g = s.열기(번호)
        m = re.fullmatch(r'(표|그림)(?: (\d))?', 설명)
        if m:
            것들 = g['창'].query_selector_all(f'#s{단계번호} ' + {'표': 'table', '그림': 'svg.map'}[m[1]])
            if len(것들) < int(m[2] or 1):
                멈춤(f'{어디} 가이드 {번호}의 {단계번호}번에 {설명}이 없다')
            표, e, 설명 = f'{번호}/s{단계번호}{설명}', 것들[int(m[2] or 1) - 1], m[1]
            return 표, s.찍기(g, 표, e), f'가이드 {단계번호}번에 있는 {설명}'
        모두 = [(k, c) for k, v in g['것'].items() for c in v['사진']]
        for 후보 in ([i for i, (k, _) in enumerate(모두) if k == f's{단계번호}'], range(len(모두))):
            맞 = [i for i in 후보 if 모두[i][1] == 설명] or [i for i in 후보 if 모두[i][1].startswith(설명)]
            if len(맞) == 1:
                break
        else:
            멈춤(f'{어디} 가이드 {번호}에서 사진 「{설명}」을 하나로 고르지 못했다({len(맞)}개)')
        i = 맞[0]
        s.곳[f'{번호}/{i}'] = (번호, 모두[i][0])
        return f'{번호}/{i}', s.찍기(g, f'{번호}/{i}', g['그림'][i].query_selector('.shot')), re.split(r'(?<=[.?!]) ', 모두[i][1])[0]


def 복사할것(g, 단계번호, 것, 어디):
    """[(단추에 적을 이름, 복사될 글, 건너뛰어도 되나)] — 가이드의 그 단계에 있는 글만 쓴다."""
    가이드글 = g['것'] if g else {}      # 수업 준비에는 가이드가 없다
    칸들, 답 = 가이드글.get(f's{단계번호}', {'복사': []})['복사'], []
    for x in 것:
        머, x = (x[0], x[1:]) if x[0] in '!@' else ('', x)
        x, 흐림 = 벗기(x)
        x = 머 + x
        if x[0] == '!':
            x = 글 = x[1:]
        elif x[0] == '@':
            파일, x = (t.strip() for t in x[1:].split('|'))
            글 = 파일.split('/')
        elif re.fullmatch(r'부탁(?: \d)?', x):
            접힌 = [t for 접힘, t in 칸들 if 접힘]
            n = int(x[2:] or 1) - 1
            글 = 접힌[n] if n < len(접힌) else None
        elif x == '쿼리':
            글 = next((t for 접힘, t in 칸들 if not 접힘 and t.startswith('MATCH')), None)
        else:
            글 = x if any(t == x for v in 가이드글.values() for _, t in v['복사']) else None
        if 글 is None:
            멈춤(f'{어디} 복사할 것 「{x}」이 가이드에 없다')
        답.append(('Codex에 보낼 글' + x[2:] if x.startswith('부탁') else x, 글, 흐림))
    return 답


def 폴더속(반, 번호):
    """그 실습자료에 든 파일 이름들."""
    p = 묶음(반, '실습자료', 번호) if '-' in 번호 else None
    return {n.rsplit('/', 1)[-1] for n in zipfile.ZipFile(p).namelist()} if p else set()


읽는법 = {'처음만': {}, '자리마다': {}, '그냥 읽음': []}


def 읽는법더하기(더):
    global 소리, 이름꼴
    for k, v in 더.items():
        읽는법[k] = 읽는법[k] | v if isinstance(v, dict) else 읽는법[k] + v
    소리 = 읽는법['처음만'] | 읽는법['자리마다']
    이름꼴 = re.compile(r'(?<![A-Za-z0-9_.\-/])(?:python run\.py(?: (?!run)[A-Za-z0-9\-]+)*|' + '|'.join(re.escape(x) for x in sorted(소리, key=len, reverse=True)) + r')(?![A-Za-z0-9_\-/]|\.[A-Za-z0-9])')


읽는법더하기(json.loads((HERE / '읽는법.json').read_text(encoding='utf-8')))


def 소리달기(실습들):
    """소리 내어 읽을 글에서, 영어 이름이 그 장면에 처음 나오는 자리 뒤에 읽는 소리를 ⟦…⟧로 단다. 자주 나오는 이름(「처음만」)은 실습마다 한 번이다.
    건너뛰어도 되는 말에 달린 소리는 「빠르게」에서 함께 사라진다 — 꼭 할 말에 처음 나오는 자리에도 단다."""
    모르는 = {}
    for x in (x for x in 실습들 if x['장'] is not None):
        들은 = (set(), set())      # 꼭 할 말에서 · 건너뛰어도 되는 말에서
        for 장 in x['장면']:
            여기 = (set(), set())

            def 달기(m, 흐림):
                이름, 본 = m[0], 들은 if m[0] in 읽는법['처음만'] else 여기
                if 이름 in 본[0] or 흐림 and 이름 in 본[1]:
                    return 이름
                본[흐림].add(이름)
                return f'{이름}⟦{" ".join(소리.get(t) or 모르는.setdefault(t, x["번호"]) for t in ([이름] if 이름 in 소리 else 이름.split()))}⟧'

            def 읽을글(t):
                for 남 in re.findall(r'(?<![A-Za-z0-9])[A-Za-z][A-Za-z0-9_.\-]*[A-Za-z0-9]', 이름꼴.sub('', t)):
                    if 남 not in 읽는법['그냥 읽음']:
                        모르는.setdefault(남, x['번호'])
                return ''.join(이름꼴.sub(lambda m: 달기(m, bool(장['건너뜀'] or n % 2)), y) if n % 2 == 0 else '{{' + 이름꼴.sub(lambda m: 달기(m, True), y) + '}}' for n, y in enumerate(흐린말.split(t)))
            장['말'] = [t if isinstance(t, tuple) else 읽을글(t) for t in 장['말']]
    if 모르는:
        멈춤('읽는법.json에 없는 영어 이름 —', ', '.join(f'{a}({b})' for a, b in 모르는.items()))


def 빼도되나(장):
    """이 장면이 통째로 건너뛰어도 되는 것인가 — 읽을 말도 할 일도 복사할 것도 다 {{ … }} 안에 있다."""
    글들 = 장['할일'] + [t[1] if isinstance(t, tuple) else t for t in 장['말']]
    return bool(글들) and not any(장[k] for k in ('막힘', '끝', '이어서', '정리로', '쉼')) and all(isinstance(t, str) and not 흐린말.sub('', t).strip() for t in 글들) and all(흐림 for *_, 흐림 in 장['복사'])


오래 = 20      # 분. 한 장면에서 이보다 오래 기다린다고 세어졌으면 다른 숫자를 기다림으로 읽은 것일 수 있어 알린다


def 기다림(글):
    """할 일 한 줄에 적힌 기다리는 시간(초). 없으면 None. 「 」 안은 화면에 나오는 글이라 세지 않는다(「48시간 50분」이 나올 때까지 기다립니다)."""
    m = re.search(r'(?:(\d+)시간 ?)?(\d+)(?: ~ (\d+)|, (\d+))?(분(?: ?(\d+)초)?|초)쯤?[^.]*(?:걸려요|이면 답이|이면 와요|둘러봅니다|기다립니다|기다렸다가|뒤에 끝나면)', re.sub(r'「[^」]*」', '「」', 글))
    return m and int(m[1] or 0) * 3600 + int(m[3] or m[4] or m[2]) * (1 if m[5] == '초' else 60) + int(m[6] or 0)


def 걸릴초(장면들, 빠르게):
    """장면마다 몇 초 걸리나. 1분에 330자(빈칸 빼고)를 읽고 할 일 하나에 6초로 본다. 「1분쯤 걸려요」 하고 기다리는 동안 하는 말은 겹쳐 세지 않는다."""
    답, 남 = [], 0
    for 장 in 장면들:
        초 = 0
        for t in [] if 장['막힘'] or 장['쉼'] or 빠르게 and (장['건너뜀'] or 장['빼도됨']) else 장['할일'] + 장['말']:
            if isinstance(t, str) and t not in 장['할일']:
                말 = len(re.sub(r'⟦.+?⟧|[*{} ]', '', 흐린말.sub('', t) if 빠르게 else t)) / 330 * 60
                초, 남 = 초 + 말, max(0, 남 - 말)
                continue
            글, 흐림 = 벗기(t if isinstance(t, str) else t[1])
            if 흐림 and 빠르게:
                continue
            쟀 = 기다림(글)
            초 += 6
            if 쟀 is not None:
                남 = 쟀
            if '기다립니다' in 글 or 쟀 is not None and ('둘러보' in 글 or '둘러봅' in 글):
                초, 남 = 초 + 남, 0
        답.append(초)
    return 답


def 모으기(벌, 반, 가):
    """[(번호, 이름, 받는 장, 돌려줄 장, 가이드, 장면들)] — 벌의 실습 장 차례대로."""
    폴더, 답 = HERE / 벌 / '실습대본', []

    def 혼자볼것(파일):
        번호, 이름, 장면들 = 원고읽기(폴더 / 파일)
        답.append(dict(번호=번호, 이름=이름, 장=None, 가=None, 장면=장면들))
    연습 = (폴더 / '연습.txt').is_file()
    혼자볼것('연습.txt' if 연습 else '준비.txt')
    교재 = 원고틀.읽기(벌).장들
    가.미리(dict.fromkeys(b for 장 in 교재 if 장.get('구분') == '실습' for b in re.findall(r'\d+-\d+', 장.get('가이드', ''))))
    for n, 장 in enumerate(교재, 1):
        번호들 = re.findall(r'\d+-\d+', 장.get('가이드', '')) if 장.get('구분') == '실습' else []
        for b in 번호들:
            p = 폴더 / f'{b}.txt'
            if not p.is_file():
                멈춤(f'교재 {n}장의 실습 {b}의 원고가 없다 — {p}')
            번호, 이름, 장면들 = 원고읽기(p)
            g = 가.열기(b)
            if f'{번호} 실습 · {이름}' not in g['제목'] and 이름 not in g['제목']:
                멈춤(f'{p.name} 이름 「{이름}」이 가이드 제목 「{g["제목"]}」과 다르다')
            if 반 != '실전반':
                장면들 = [x for x in 장면들 if not x['추가']]
            끝맺음 = '끝' if b == 번호들[-1] else '이어서'
            if [k for x in 장면들 for k in ('끝', '이어서') if x[k]] != [끝맺음]:
                멈춤(f'{p.name} 교재 {n}장의 실습 {" · ".join(번호들)} 가운데 {b}라서 `( {끝맺음} )`이 꼭 한 번 있어야 한다')
            답.append(dict(번호=번호, 이름=이름, 장=n, 가=g, 장면=장면들, 첫=b == 번호들[0], 끝=b == 번호들[-1]))
    if 연습:
        혼자볼것('준비.txt')
    자료 = set()
    for x in 답:
        받는것 = re.findall(r'\d+-\d+', 교재[x['장'] - 1].get('자료', '')) if x['장'] else []
        자료 = 폴더속(반, x['번호']) or next((폴더속(반, b) for b in 받는것 if x['첫']), None) or 자료      # 자기 자료가 없는 실습은 교재가 받으라는 폴더(2-5는 2-4)나 앞 실습의 폴더를 쓴다
        x['파일들'], x['쪽'] = 자료, x['장']
    return 가이드와맞대기(답, 가)


def 한파일모으기(폴더, 가):
    """준비와 실습 하나 — 교재 쪽도 웹 가이드도 없이, 가이드 한 파일을 따라 그날의 실습 하나를 하는 수업."""
    준비, 번호, 이름, 장면들 = 원고읽기(폴더 / '준비.txt'), *원고읽기(폴더 / '실습.txt')
    가.파일들 = {번호: 가.파일들['']}
    if 이름 != 가.열기(번호)['제목']:
        멈춤(f'실습.txt의 이름 「{이름}」이 가이드 제목 「{가.열기(번호)["제목"]}」과 다르다')
    if [k for x in 장면들 for k in ('끝', '이어서') if x[k]] != ['끝']:
        멈춤('실습.txt에 `( 끝 )`이 꼭 한 번 있어야 한다')
    return 가이드와맞대기([dict(번호=준비[0], 이름=준비[1], 장=None, 쪽=None, 가=None, 장면=준비[2], 파일들=set()),
                   dict(번호=번호, 이름=이름, 장=1, 쪽=None, 가=가.열기(번호), 장면=장면들, 파일들=set(), 첫=True, 끝=True, 안내='이론이 끝나면 여기부터 합니다', 끝말='수업이 끝났습니다.')], 가)


def 가이드와맞대기(답, 가):
    """원고의 단계 · 사진 · 복사할 글을 가이드와 맞대고, 장면마다 걸리는 시간을 센다."""
    어긋남 = []
    for x in 답:
        # 정리 장의 첫 장면에서 추가 단계로 갔다가, 추가 단계를 마치면 그 장면으로 돌아온다
        정리 = next((i for i, y in enumerate(x['장면']) if y['단계'].startswith('정리')), None)
        추가 = next((i for i, y in enumerate(x['장면']) if y['추가']), None)
        for i, 장 in enumerate(x['장면']):
            장['갈곳'] = 정리 if 장['정리로'] else 추가 if i == 정리 else None
        for 장 in x['장면']:
            어디 = f'{x["번호"]}.txt:{장["줄"]}'
            m = re.match(r'(\d+) (.+)', 장['단계'])
            단계번호 = m[1] if m else ''
            if m and x['가']['단계'].get(m[1]) != m[2]:
                어긋남.append(f'{어디} 단계 「{장["단계"]}」이 가이드의 「{x["가"]["단계"].get(m[1])}」과 다르다')
            장['앵커'] = f'#s{단계번호}' if m else ''
            장['찍을것'] = [(x['번호'], 단계번호, 설명, 어디) for 설명 in 장['사진']]
            for 맞추기 in [lambda a=a: 가.사진(*a) for a in 장['찍을것']] + [lambda: 장.update(복사=복사할것(x['가'], 단계번호, 장['복사'], 어디) if 장['복사'] else [])]:
                try:
                    맞추기()
                except SystemExit as e:
                    어긋남.append(str(e))
            할일 = [t if isinstance(t, str) else t[1] for t in 장['할일']]
            for 쪽 in re.findall(r'(\d+)쪽', ' '.join([*할일, *(t if isinstance(t, str) else t[1] for t in 장['말']), *장['사진']])):
                if x['쪽'] and int(쪽) != x['쪽']:
                    어긋남.append(f'{어디} 교재 {쪽}쪽이라는데 이 실습은 교재 {x["장"]}쪽이다')
            for f in re.findall(r'(?<![\w./])[\w]+\.(?:csv|md|py|json|cypher)\b', ' '.join(할일 + [t[1] for t in 장['말'] if isinstance(t, tuple)])):
                if x['가'] and f not in x['가']['글'] and f not in x['파일들']:
                    어긋남.append(f'{어디} 파일 {f}가 가이드에도 실습자료에도 없다')
    if 어긋남:
        멈춤('\n'.join(어긋남))
    for x in 답:      # 장면마다 이 실습을 마칠 때까지 몇 분 남았나 — [다 할 때, 「빠르게」일 때]
        for 장 in x['장면']:
            장['빼도됨'] = 빼도되나(장)
            줄들 = [(글, 초) for t in 장['할일'] + 장['말'] if not isinstance(t, str) or t in 장['할일'] for 글 in [벗기(t if isinstance(t, str) else t[1])[0]] if (초 := 기다림(글))]
            if sum(초 for _, 초 in 줄들) > 오래 * 60:
                장['오래'] = [f'{초 // 60}분 {초 % 60}초로 읽음 — {글}' for 글, 초 in 줄들]
        끝 = next((i for i, 장 in enumerate(x['장면']) if 장['끝'] or 장['이어서']), -1)
        초들 = [[0 if 장['추가'] else 초 for 장, 초 in zip(x['장면'], 걸릴초(x['장면'], 빠))] for 빠 in (False, True)]
        for i, 장 in enumerate(x['장면'][:끝 + 1]):
            장['남음'] = [max(1, round(sum(초[i:끝 + 1]) / 60)) for 초 in 초들]
            장['시작'], 마침 = (round(sum(초들[0][:n]) / 60) for n in (i, i + 1))
            장['알림'] = 장['알림'].replace('〈때〉', str(next(y['시작'] for y in x['장면'] if y['단계'] == 장['단계'])))
            장['할일'] = [t.replace('〈때〉', str(마침)) if isinstance(t, str) else t for t in 장['할일']]
            장['말'] = [(t[0], t[1].replace('〈때〉', str(마침))) if isinstance(t, tuple) else t for t in 장['말']]
    첫실습 = next((x for x in 답 if x['장']), None)
    if 첫실습 and any('〈' in b for x in 답 if not x['장'] for 장 in x['장면'] for _, b in 장['막힘']):      # 준비 글이 끝나는 시각을 알려 준다
        쉼 = 0
        for 장 in 첫실습['장면']:
            if 장['쉼']:
                m = re.search(r'(\d+)분 (?:쉬|쉴)', ' '.join(t for t in 장['말'] if isinstance(t, str))) or 멈춤(f'실습.txt:{장["줄"]} 쉬는 장면의 말에 몇 분 쉬는지가 없다')
                쉼 += int(m[1])
        수업, 빠르게 = 첫실습['장면'][0]['남음']
        for 장 in (장 for x in 답 if not x['장'] for 장 in x['장면']):
            장['막힘'] = [[a, b.replace('〈수업〉', str(수업)).replace('〈쉬는 시간까지〉', str(수업 + 쉼)).replace('〈빠르게 쉬는 시간까지〉', str(빠르게 + 쉼))] for a, b in 장['막힘']]
    가.찍나 = True
    for 장 in (장 for x in 답 for 장 in x['장면']):
        장['사진'] = [가.사진(*a) for a in 장.pop('찍을것')]
    for x in 답:      # 다른 가이드의 사진을 쓰는 장면은 「가이드」 단추가 그 사진이 있는 곳을 연다
        for 장 in x['장면']:
            b, 단계 = 가.곳.get(장['사진'][0][0], (None, None)) if 장['사진'] else (None, None)
            장['주소'] = 가.열기(b)['주소'] + ('' if 단계 == 'top' else '#' + 단계) if b and b != x['번호'] and not 장['앵커'] else ''
    return 답


# ── 대본창 ───────────────────────────────────────────
def 창사진(im, 작게=False):
    """떠 있을 때와 크게 볼 때의 사진, 또는 화면 한쪽에 붙은 대본의 칸에 들어갈 작은 사진(이 PC의 화면 배율에 맞춘다)."""
    im = im.copy()
    배 = ctypes.windll.user32.GetDpiForSystem() / 96
    im.thumbnail((round(396 * 배), round(250 * 배)) if 작게 else (700, 400), Image.LANCZOS)
    b = io.BytesIO()
    im.quantize(96, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(b, 'PNG', optimize=True)
    return base64.b64encode(b.getvalue()).decode()


def 창말(t):
    """가이드에서 복사하라는 말을 F6으로 바꾼다 — 창에서는 키 하나로 복사된다."""
    for a, b in ((r'가이드 \d+번에서 「정답 보기」를 누르고 「복사」를 누릅니다', 'F6을 누르면 부탁할 글이 복사됩니다'), (r'가이드 \d+번의 「정답 보기」 글을 복사해서', 'F6으로 글을 복사해서'), (r'가이드 \d+번의 「정답 보기」 글을 보', 'F6으로 글을 복사해 보'),
                 (r'「정답 보기」 글을 복사해서', 'F6으로 글을 복사해서'), (r'가이드 \d+번의 부탁 글을 보', 'F6으로 글을 복사해 보'), (r'가이드 \d+번의 쿼리를 복사해서', 'F6으로 쿼리를 복사해서')):
        t = re.sub(a, b, t)
    return t


def 탭말(t):
    """탭용에는 창의 단추도 시계도 없다."""
    for a, b in ((r'「가이드」를 누르면 (가이드 (\d+-\d+)의 \d+번)이 열립니다', r'\1을 엽니다(주소 uengine-oss.github.io/hyd-iot-edu/\2)'), ('아래 「가이드」를 누릅니다. ', ''), ('「가이드」를 누릅니다', '가이드를 엽니다'), ('「가이드」를 눌러', '가이드를 열어'), ('「가이드」를 누르고', '가이드를 열고'), (r'창 아래 숫자가 (\d+)분을 넘었으면', r'시작한 지 \1분이 넘었으면'), (r'창 아래 숫자가 (\d+)분이 안 됐을', r'시작한 지 \1분이 안 됐을'),
                 (r'창 아래 숫자가 (\d+ ~ \d+분)이면', r'시작한 지 \1이면'), (r'창 아래 숫자가 (\d+)분이 되면', r'시작한 지 쉬는 시간을 빼고 \1분이 되면'), ('이 장면에 있는 동안은 창 아래의 시계가 멈춥니다. ', ''), (' 창 아래의 ‘○분째’를 누르면 .*?셉니다[.]', ''), ('바로 F9를 누릅니다', '바로 다음 장으로 넘깁니다'), ('F9로 넘어가세요', '다음으로 넘어가세요'),
                 ('「목차」를 눌러 ', '목차에서 '), ('라고 하고 F7을 눌러 빔을 끕니다', '라고 합니다'), ('F7을 다시 누르고 ', ''), ('맨 위의 「▶」 줄을 누릅니다', '교재, VS Code, Docker Desktop을 하나씩 켭니다'), ('포털은 까만 창에서', '포털은 받아 둔 폴더의 setup에서 「시작」을 두 번 누르면 까만 창에서'), ('「대본 창」을 다시 켜고 F9를 누릅니다. 실습 1이 열려요', '목차에서 실습 1을 엽니다'), ('창 아래의 남은 시간을 봅니다', '시계를 봅니다'), ('남은 수업 시간이 그보다 짧으면', '시간이 모자랄 것 같으면'), ('실습하는 동안 「끝까지 .*', '남은 단계를 목차에서 보고, 수업이 끝날 때까지 다 못 할 것 같으면 아래처럼 합니다.'), ('창 아래의 「빠르게」를 누릅니다[.] .*', '흐린 글을 빼고 읽고, 「건너뛰세요」라고 적힌 단계는 넘깁니다. 그래도 이야기가 이어져요.'), ('「빠르게」를 한 번 더 누릅니다[.] .*', '흐린 글도 다시 읽습니다.')):
        t = re.sub(a, b, t)
    return t


def 명령떼기(t):
    """(앞글, 치거나 찾을 글) — 뒤엣것은 글꼴을 달리해 눈에 띄게 한다."""
    m = re.fullmatch(r'(.*(?:칩니다|찾습니다|적습니다): )(.+)', t)
    return (m[1], m[2]) if m else (t, '')


def 받고주기(x, n):
    """n번째 실습을 어디서 받아 어디로 돌려주나."""
    if '안내' in x:
        return x['안내']
    받음 = f'교재 {x["장"]}장에서 받' if x['첫'] else f'실습 {n - 1}에서 이어받'
    return 받음 + (f'아 {x["장"] + 1}장으로 돌려줍니다' if x['끝'] and x['첫'] else f'아 교재 {x["장"] + 1}장으로 돌려줍니다' if x['끝'] else f'고, 실습 {n + 1}로 바로 이어집니다')


def 보일곳(x, 장):
    """열어 둔 가이드가 이 장면에서 보일 자리 [CSS 선택자, 몇째] — 장면의 사진이나 표가 가이드에 있으면 거기, 아니면 그 단계의 처음. 둘 다 없으면 가만히 있는다."""
    표 = 장['사진'][0][0] if 장['사진'] else ''
    if m := re.fullmatch(re.escape(x['번호']) + r'/(\d+)', 표):
        return ['figure', int(m[1])]
    if m := re.fullmatch(re.escape(x['번호']) + r'/(s\d+)(표|그림)(?: (\d))?', 표):
        return [f'#{m[1]} ' + {'표': 'table', '그림': 'svg.map'}[m[2]], int(m[3] or 1) - 1]
    return [장['앵커'], 0] if 장['앵커'] else None


넘기는말 = '이론 강사에게 자리를 넘기고, 빔 선을 옮겨 꽂았으면 돌려줍니다.'


def 대본창(이름, 실습들, 나갈, 포털, 가이드파일=''):
    사진, 줄, 여럿 = {}, [], sum(x['장'] is not None for x in 실습들) > 1
    for x in 실습들:
        for 장 in x['장면']:
            for 표, im, _ in 장['사진']:
                사진.setdefault(표, im)
        n = len(줄)
        줄.append(dict(번호=x['번호'], 장=x['장'], 이름=('' if x['장'] is None or not 여럿 else f'실습 {len(줄)} · ') + (x['이름'] if x['장'] is None else f'{x["번호"]} {x["이름"]}'),
                      안내=('연습을 마친 뒤와 수업 당일에 볼 것' if n else '처음 하는 분은 여기부터' if x['번호'] == '연습' else '교실에 가면 여기부터 순서대로 합니다') if x['장'] is None else 받고주기(x, n),
                      주소=x['가']['주소'] if x['가'] and not 가이드파일 else '', 가이드파일=가이드파일 if x['가'] else '', 끝말=x.get('끝말', 넘기는말), 빔=x['장'] is not None,
                      장면=[dict(제목=장['단계'], 참고=장['알림'], 추가=장['추가'], 할일=[[*명령떼기(창말(벗기(t)[0])), '', 벗기(t)[1]] if isinstance(t, str) else [t[1], '', t[0], False] for t in 장['할일']], 말=[['일', *명령떼기(창말(벗기(t[1])[0])), 벗기(t[1])[1]] if isinstance(t, tuple) else t for t in 장['말']], 막힘=장['막힘'], 건너뜀=장['건너뜀'], 묶음=장['묶음'], 빼도됨=장['빼도됨'], 남음=장['남음'], 끝=장['끝'], 이어서=장['이어서'], 정리로=장['정리로'], 쉼=장['쉼'], 갈곳=장['갈곳'], 앵커=장['앵커'], 보일곳=보일곳(x, 장) if 가이드파일 else None, 주소=장['주소'], 복사=장['복사'], 사진=[(a, 설명) for a, _, 설명 in 장['사진']]) for 장 in x['장면']]))
    틀 = (HERE / '대본창_틀.pyw').read_text(encoding='utf-8')
    빈칸 = re.findall(r'(?m)^자료 = None.*$', 틀)
    if len(빈칸) != 1:
        멈춤('대본창_틀.pyw에서 자료를 채울 줄을 찾지 못했다')
    채움 = "자료 = json.loads(r'''" + json.dumps({'제목': 이름, '판': time.strftime('%m-%d %H:%M'), '포털': 포털, '실습': 줄}, ensure_ascii=True) + "''')\n자료['사진'] = {\n" + ''.join(f"    {a!r}: '{창사진(im)}',\n" for a, im in 사진.items()) + '}'
    채움 += "\n자료['작은사진'] = {\n" + ''.join(f"    {a!r}: '{창사진(im, True)}',\n" for a, im in 사진.items()) + '}'
    나갈.write_bytes(틀.replace(빈칸[0], 채움).encode('utf-8'))


# ── 탭용 ─────────────────────────────────────────────
CSS = '''@page{size:297mm 210mm;margin:0}*{box-sizing:border-box}html,body{margin:0;background:#fff}body{font-family:"Malgun Gothic",sans-serif;color:#1d2733;word-break:keep-all;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.p{width:297mm;height:210mm;overflow:hidden;break-after:page;display:grid;grid-template:14mm 1fr/118mm 1fr;gap:5mm 8mm;padding:0 10mm 8mm}.p:last-child{break-after:auto}
header{grid-column:1/-1;margin:0 -10mm;padding:0 10mm;background:#12284B;color:#fff;display:flex;align-items:center;gap:4mm}header b{font-size:13pt;color:#a9c3e6}header h2,header .t{margin:0;font-size:17pt;font-weight:700}header .n{font-size:12pt;font-weight:700;background:#ffe98a;color:#4d3800;border-radius:2mm;padding:.8mm 3mm}header .c{margin-left:auto;font-size:12pt;color:#c9d6e8;white-space:nowrap}
.l,.r{min-height:0;overflow:hidden}.do{margin:0 0 4mm;padding:3mm 4mm 3mm 9mm;background:#e6eff9;border-radius:2.5mm;font-size:13.5pt;line-height:1.5;font-weight:700;color:#1B5FAA}.do li{margin:.6mm 0;overflow-wrap:anywhere}.do code{font:700 13.5pt Consolas,"Malgun Gothic",monospace;color:#1d2733;background:#fff;border-radius:1mm;padding:.2mm 1.4mm;display:inline-block}.nb{white-space:nowrap}.l img{display:block;border:.3mm solid #cfd8e3;border-radius:1.5mm}.l .cap{margin:1mm 0 3.5mm;font-size:11pt;line-height:1.35;color:#5D6876}
.r{font-size:19pt;line-height:1.62}.r p{margin:0 0 .62em}.r .mid{margin:.2em 0 .7em;padding:.35em .7em;background:#e6eff9;border-radius:2mm;font-size:13.5pt;line-height:1.5;font-weight:700;color:#1B5FAA}.r .mid code{font:700 13.5pt Consolas,"Malgun Gothic",monospace;color:#1d2733;background:#fff;border-radius:1mm;padding:.2mm 1.4mm;display:inline-block}.r mark{background:#ffe98a;color:inherit;font-weight:700;padding:0 .1em}.r small{font-size:.6em;color:#5D6876;font-weight:400;background:#fff;padding:0 .15em}.sk,.do li.sk,.r .mid.sk{color:#7d8896}.r .sk mark{background:none;font-weight:400}.end,.end a{font-size:15pt;color:#1c7c4a;font-weight:700}.go{margin:0 0 4mm;font-size:13.5pt;font-weight:700}.go a{color:#1c7c4a}
.w{grid-column:1/-1;overflow:hidden;font-size:15pt;line-height:1.55}.w.half{grid-column:auto}.w.half dl{grid-template-columns:1fr}.w.half dt{border:0;padding-bottom:0}.w dl{margin:0;display:grid;grid-template-columns:92mm 1fr}.w dt,.w dd{margin:0;padding:3.2mm 3mm;border-bottom:.3mm solid #dce3ea}.w dt{font-weight:700;color:#1B5FAA}
.toc{grid-column:1/-1;overflow:hidden;font-size:11pt;line-height:1.3}.toc>p{margin:0 0 2.5mm;font-size:13pt;color:#445}.cols{display:grid;grid-auto-flow:column;grid-auto-columns:1fr;gap:6mm}.cols h3{margin:0 0 1mm;font-size:14pt}.cols .s{margin:0 0 1mm;color:#5D6876;font-size:11pt}.cols ol{list-style:none;margin:0;padding:0}.cols a{color:#1d2733;text-decoration:none;display:block;padding:.1em 0;border-bottom:.2mm solid #e6ebf1}.cols h3 a{color:#1B5FAA;border:0}.cols .x{color:#8a6a1f}'''
맞추기 = '''() => { const 넘침 = [];
 for (const p of document.querySelectorAll('.p')) {
  const l = p.querySelector('.l'), r = p.querySelector('.r'), w = p.querySelector('.w,.toc');
  if (l) { const im = [...l.querySelectorAll('img')], d = l.querySelector('.do'); const 남음 = l.clientHeight - (d ? d.offsetHeight + 16 : 0) - [...l.querySelectorAll('.go')].reduce((a, x) => a + x.offsetHeight + 16, 0) - [...l.querySelectorAll('.cap')].reduce((a, x) => a + x.offsetHeight + 18, 0);
   const W = l.clientWidth, 높이 = im.reduce((a, x) => a + W * x.naturalHeight / x.naturalWidth, 0), 배 = Math.min(1, 남음 / 높이); im.forEach(x => x.style.width = W * 배 + 'px'); if (배 < .55) 넘침.push([p.id, '사진 자리', 배]) }
  if (r) { let s = 19; while (r.scrollHeight > r.clientHeight && s > 15) { s -= .5; r.style.fontSize = s + 'pt' } if (r.scrollHeight > r.clientHeight) 넘침.push([p.id, '말', r.scrollHeight / r.clientHeight]) }
  if (l && l.scrollHeight > l.clientHeight + 2) 넘침.push([p.id, '왼쪽', l.scrollHeight / l.clientHeight]);
  if (w) { const 표 = w.classList.contains('w'); let s = 표 ? 15 : 11; const 끝 = 표 ? 12.5 : 9; while (w.scrollHeight > w.clientHeight && s > 끝) { s -= .25; w.style.fontSize = s + 'pt' } }
  if (w && w.scrollHeight > w.clientHeight + 2) 넘침.push([p.id, '표', w.scrollHeight / w.clientHeight]) }
 return [넘침, [...document.querySelectorAll('.r')].map(x => [x.parentElement.querySelector('header b').textContent + ' ' + x.parentElement.querySelector('header h2, header .t').textContent, parseFloat(getComputedStyle(x).fontSize) * .75])] }'''


def 탭사진(im):
    b = io.BytesIO()
    im = im.copy()
    im.thumbnail((1000, 800), Image.LANCZOS)      # 구글 드라이브로 태블릿에 옮기려면 7.5MB를 넘지 않아야 한다
    im.save(b, 'JPEG', quality=68)
    return 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()


def 탭용(이름, 실습들, 나갈, 브라우저):
    e, 몸, 담음 = html.escape, [], {}
    붙임 = lambda t: re.sub(r'\d+-\d+', r'<span class="nb">\g<0></span>', e(t))      # 2-5가 줄 끝에서 갈라지지 않게
    소리글 = lambda t: re.sub('⟦(.+?)⟧', r'<small>\1</small>', t)
    굵 = lambda t: 흐린말.sub(r'<span class="sk">\1</span>', 소리글(re.sub(r'\*\*(.+?)\*\*', r'<mark>\1</mark>', 붙임(t))))
    흐 = lambda t: ' sk' if 벗기(t)[1] else ''
    일 = lambda t: 붙임(명령떼기(탭말(t))[0]) + (f'<code>{e(명령떼기(t)[1])}</code>' if 명령떼기(t)[1] else '')
    칸, 여럿 = '', sum(x['장'] is not None for x in 실습들) > 1
    for n, x in enumerate(실습들):
        앞, 줄 = None, ''
        for j, 장 in enumerate(x['장면']):
            if 장['단계'] != 앞:
                줄 += f'<li><a{" class=x" if 장["추가"] else ""} href="#p{n}-{j}">{e(장["단계"])}{" (추가)" if 장["추가"] else ""}</a></li>'
            머리 = (f'<header><b>{e(x["번호"])}</b><{"h2" if 장["단계"] != 앞 else "div class=t"}>{e(장["단계"])}</{"h2" if 장["단계"] != 앞 else "div"}>' + (f'<span class="n">{e(탭말(장["알림"]))}</span>' if 장['알림'] else '') + f'<span class="c">{j + 1} / {len(x["장면"])}</span></header>')
            for 표, im, _ in 장['사진']:
                담음.setdefault(표, 탭사진(im))
            if 장['막힘']:
                옆 = ''.join(f'<img src="{담음[표]}" alt=""><p class="cap">{붙임(설명)}</p>' for 표, _, 설명 in 장['사진'])
                안 = (f'<div class="l">{옆}</div>' if 옆 else '') + f'<div class="w{" half" if 옆 else ""}"><dl>' + ''.join(f'<dt>{e(탭말(a))}</dt><dd>{e(탭말(b))}</dd>' for a, b in 장['막힘']) + '</dl></div>'
            else:
                안 = ('<div class="l">' + (f'<ul class="do">{"".join(f"<li class=\'{흐(t)}\'>{일(벗기(t)[0])}</li>" if isinstance(t, str) else f"<li>{일(t[2])}</li>" for t in 장["할일"])}</ul>' if 장['할일'] else '') + (f'<p class="go"><a href="#p{n}-{장["갈곳"]}">→ {"「" + x["장면"][장["갈곳"]]["단계"] + "」 장으로 돌아가기" if 장["정리로"] else "시간이 남으면 추가 단계부터 하기"}</a></p>' if 장['갈곳'] is not None else '') + ''.join(f'<img src="{담음[표]}" alt=""><p class="cap">{붙임(설명)}</p>' for 표, _, 설명 in 장['사진']) + '</div><div class="r">' + ''.join(f'<p class="mid{흐(t[1])}">{일(벗기(t[1])[0])}</p>' if isinstance(t, tuple) else f'<p>{굵(t)}</p>' for t in 장['말'])
                     + (f'<p class="end">→ {x["끝말"] if "끝말" in x else f"교재 {x["장"] + 1}장으로 돌려줍니다. {넘기는말}"}</p>' if 장['끝'] else f'<p class="end"><a href="#p{n + 1}-0">→ 실습 {n + 1} · {실습들[n + 1]["번호"]}로 바로 이어집니다.</a></p>' if 장['이어서'] else '') + '</div>')
            몸.append(f'<section class="p" id="p{n}-{j}">{머리}{안}</section>')
            앞 = 장['단계']
        if x['장']:
            칸 += f'<div><h3><a href="#p{n}-0">{f"실습 {n} · " if 여럿 else ""}{e(x["번호"])} {e(x["이름"])}</a></h3><p class="s">{받고주기(x, n)}</p><ol>{줄}</ol></div>'
    표지 = (f'<section class="p" id="toc"><header><div class="t">{e(이름)}</div></header><div class="toc"><p>한 장이 장면 하나입니다. 파란 글은 하고, 검은 글은 그대로 읽습니다. 흐린 글은 시간이 모자라면 건너뛰어도 되는 말입니다. 왼쪽을 먼저 하고 오른쪽을 위에서부터 따라가면 됩니다. 아래 이름을 누르면 그 장으로 갑니다. '
           + ' · '.join(f'<a href="#p{n}-0" style="display:inline;color:#1B5FAA;font-weight:700;border:0">{e(x["이름"])}</a>' for n, x in enumerate(실습들) if x['장'] is None) + f'</p><div class="cols">{칸}</div></div></section>')
    pg = 브라우저.new_page()
    pg.set_content(f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>{e(이름)}</title><style>{CSS}</style></head><body>{표지}{"".join(몸)}</body></html>', wait_until='load')
    pg.emulate_media(media='print')
    pg.wait_for_timeout(300)
    넘침, 크기 = pg.evaluate(맞추기)
    if 넘침:
        멈춤('한 장에 다 들어가지 않는 장면이 있다 — 장면을 나눈다', 넘침)
    pg.pdf(path=str(나갈), prefer_css_page_size=True, print_background=True, outline=True, tagged=True)
    for 어디, 크 in 크기:
        if 크 < 17:
            print(f'글자가 작은 장면({크:.1f}pt) — {어디}')
    return len(몸) + 1, min(크 for _, 크 in 크기), max(크 for _, 크 in 크기)


# ── 실습 폴더 ─────────────────────────────────────────
def 묶음(반, 종류, 번호):
    """학생에게 낸 ZIP의 원본 — 드라이브 정리판이 어느 파일을 올렸는지 적은 표에서 찾는다. 낸 것이 없으면 None."""
    표 = json.loads((HERE.parent / '배포/정리판원본.json').read_text(encoding='utf-8'))
    for b in dict.fromkeys((반, '통합반')):
        맞 = [v for 회차 in 표[b].values() if isinstance(회차, dict) for k, v in 회차.items() if k.startswith(f'{종류} · {번호} 실습')]
        if len(맞) > 1:
            멈춤(f'{b} {종류} {번호}의 원본이 정리판원본.json에 {len(맞)}개다')
        if 맞:
            return HERE.parents[1] / '산출물' / 맞[0]


def 차리기(벌, 반, 폴더):
    """연습용 · 수업용 · 완성본을 푼다. [(어디, 새로 풀었나)]"""
    일, 가이드, 자료 = [], [], []
    for 장 in 원고틀.읽기(벌).장들:
        if 장.get('구분') == '실습':
            가이드 += re.findall(r'\d+-\d+', 장['가이드'])
            자료 += re.findall(r'\d+-\d+', 장['자료'])
    일 += [(곳, '실습자료', z) for z in 자료 for 곳 in ('연습용', '수업용')]
    for b, 다음 in zip(가이드, 가이드[1:] + ['']):
        if 묶음(반, '완성본', b):
            일.append(('완성본', '완성본', b))
        elif 묶음(반, '실습자료', b) and (묶음(반, '실습자료', 다음) or not 묶음(반, '완성본', 다음)):      # 다음 실습이 그 폴더를 이어 쓰면 완성본은 뒤 실습의 것 하나다(4-5와 4-6)
            멈춤(f'{반} 완성본 {b}의 원본이 정리판원본.json에 없다')
    답 = []
    for 곳, 종류, 번호 in dict.fromkeys(일):
        원본 = 묶음(반, 종류, 번호) or 멈춤(f'{반} {종류} {번호}의 원본이 정리판원본.json에 없다')
        with zipfile.ZipFile(원본) as z:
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


def 키차리기(폴더, 글틀, 학생, 예비):
    """게시판에 붙일 키 글 둘과, 수업용 폴더의 .env. 글은 원고의 게시글.txt이고 {키} 자리에 키가 들어간다. 키 값은 찍지 않는다."""
    if 글틀.read_text(encoding='utf-8').count('{키}') != 1:
        멈춤(f'{글틀.name}에 {{키}} 자리가 하나가 아니다')
    키 = []
    for p in (학생, 예비):
        값 = re.findall(r'(?m)^LLM_API_KEY=(\S+)', Path(p).read_text(encoding='utf-8'))
        if len(값) != 1:
            멈춤(f'{Path(p).name}에 값이 든 LLM_API_KEY= 줄이 하나가 아니다')
        키 += 값
    둘 = 폴더 / '키 (빔에 열지 마세요)'
    둘.mkdir(exist_ok=True)
    (둘 / '학생에게 줄 글.txt').write_text(글틀.read_text(encoding='utf-8').replace('{키}', 키[0]), encoding='utf-8')
    (둘 / '예비 키 글.txt').write_text(f'LLM 키를 하나 더 올립니다.\n앞의 키가 안 되는 분은 .env의 LLM_API_KEY= 뒤를 지우고, 아래 한 줄로 바꿔서 저장하세요.\n\n{키[1]}\n', encoding='utf-8')
    넣음 = []
    for 견본 in sorted(폴더.glob('수업용/*/.env.example')):
        글, n = re.subn(r'(?m)^LLM_API_KEY=[ \t]*$', lambda m: 'LLM_API_KEY=' + 키[0], 견본.read_text(encoding='utf-8'))
        if n != 1:
            멈춤(f'{견본}에 빈 LLM_API_KEY= 줄이 하나가 아니다')
        (견본.parent / '.env').write_bytes(글.encode('utf-8'))
        넣음.append(견본.parent.name)
    return 넣음


def 내기(이름, 폴더, 부르기, 포털='', 가이드파일=''):
    """대본 창과 탭용을 짓는다. `부르기(브라우저)`가 가이드와 맞대 본 실습들을 돌려준다."""
    폴더.mkdir(parents=True, exist_ok=True)
    창, 탭 = 폴더 / '대본 창.pyw', 폴더 / f'{이름} (탭용).pdf'
    with sync_playwright() as p:
        b = p.chromium.launch(channel='msedge')
        실습들 = 부르기(b)
        소리달기(실습들)
        대본창(이름, 실습들, 창, 포털, 가이드파일)
        장, 작은, 큰 = 탭용(이름, 실습들, 탭, b)
        b.close()
    for x in 실습들:
        print(x['번호'], x['이름'], '| 장면', len(x['장면']), '| 읽을 말', sum(len(re.sub(r'⟦.+?⟧|[{} ]', '', t)) for 장 in x['장면'] for t in 장['말'] if isinstance(t, str)), '자 | 복사할 것', sum(len(장['복사']) for 장 in x['장면']), '| 다 하면 {}분 · 빠르게 {}분'.format(*x['장면'][0]['남음']) if x['장면'][0]['남음'] else '')
    print(f'탭용 {장}장, 말 글자 {작은:.1f} ~ {큰:.1f}pt')
    for f in (창, 탭):
        print(f.name, f'{f.stat().st_size / 1e6:.1f}MB')
    for x, 장 in ((x, 장) for x in 실습들 for 장 in x['장면'] if '오래' in 장):
        print(f'\n★ {x["번호"]} 원고 {장["줄"]}줄의 장면에서 {오래}분 넘게 기다리는 것으로 세었다. 화면에 나오는 글이면 「 」로 묶고, 정말 그만큼이면 그대로 둔다', *장['오래'], sep='\n    ')
    return 실습들


키폴더, 키이름 = '키 (빔에 열지 마세요)', {'{주소}': 'LLM_RELAY_URL', '{키}': 'LLM_API_KEY'}


def 키읽기(파일들):
    """{'{주소}': 값, '{키}': 값} — 준 파일들에서 이름마다 꼭 한 번 나와야 한다. 값은 찍지 않는다."""
    글들, 값 = [Path(p).read_text(encoding='utf-8-sig') for p in 파일들], {}
    for 자리, 이름 in 키이름.items():
        찾음 = [x for 글 in 글들 for x in re.findall(rf'(?m)^{이름}=[ \t]*(\S+)', 글)]
        if len(찾음) > 1:
            멈춤(f'{" · ".join(Path(p).name for p in 파일들)}에 값이 든 {이름}= 줄이 {len(찾음)}개다')
        값 |= {자리: x for x in 찾음}
    return 값


def 키새나(재료들, 키):
    """키 값이 재료(원고 · 가이드 · 완성본 · 학생에게 줄 ZIP 속)에 들어 있으면 멈춘다. 다른 검사가 걸린 줄을 찍으며 키까지 찍지 않게, 짓기 전에 맨 먼저 본다."""
    새는곳 = []
    for p in (p for 재료 in 재료들 for p in ([재료] if 재료.is_file() else 재료.rglob('*')) if p.is_file() and 키폴더 not in p.parts):
        속들 = [(p, p.read_bytes())]
        if p.suffix == '.zip':
            with zipfile.ZipFile(p) as z:
                속들 = [(f'{p} 속 {n}', z.read(n)) for n in z.namelist()]
        새는곳 += [str(어디) for 어디, 속 in 속들 if 키.encode('utf-8') in 속]
    if 새는곳:
        멈춤('키 값이 들어 있다(값은 찍지 않는다) —', *dict.fromkeys(새는곳))


def 한파일(설정파일, 폴더, 키파일들=()):
    곳, 설정 = 설정파일.parent, json.loads(설정파일.read_text(encoding='utf-8'))
    if (곳 / '읽는법.json').is_file():
        읽는법더하기(json.loads((곳 / '읽는법.json').read_text(encoding='utf-8')))
    가이드 = (곳 / 설정['가이드']).resolve(strict=True)
    담기 = {자리: (곳 / 원본).resolve(strict=True) for 자리, 원본 in ({f'가이드_{가이드.name}': 가이드} | 설정['담기']).items()}
    키글 = {}      # {담을 자리: 주소와 키를 끼울 글}
    for 자리, 원본 in 담기.items():
        글 = 원본.read_text(encoding='utf-8') if 원본.suffix == '.txt' else ''
        if any(x in 글 for x in 키이름):
            if Path(자리).parts[0] != 키폴더:
                멈춤(f'{원본.name}에는 {" · ".join(x for x in 키이름 if x in 글)}가 들어간다 — "담기"의 자리를 「{키폴더}/학생에게 줄 글.txt」로 적고, 준비.txt의 `=@`도 그 자리로 적는다')
            키글[자리] = 글
    값 = 키읽기(키파일들)
    if 키파일들 and (모자람 := [f'{자리}의 {x}({키이름[x]}=)' for 자리, 글 in 키글.items() for x in 키이름 if x in 글 and x not in 값]):
        멈춤('준 키 파일에 없는 값이 있다 —', *모자람)
    if '{키}' in 값:
        키새나([곳, *담기.values()], 값['{키}'])
    for 파일 in ('준비.txt', '실습.txt'):
        for n, l in enumerate((곳 / 파일).read_text(encoding='utf-8').split('\n'), 1):
            if l.startswith('=@ ') and l[3:].split('|')[0].strip() not in 담기:
                멈춤(f'{파일}:{n} 복사할 글 「{l[3:].split("|")[0].strip()}」이 수업.json의 "담기"에 없다')
    실습들 = 내기(설정['이름'], 폴더, lambda b: 한파일모으기(곳, 가이드들(b, '현장', 곳, {'': 가이드})), 가이드파일=f'가이드_{가이드.name}')
    앞 = None
    for 장 in 실습들[1]['장면']:
        if 장['남음'] and 장['단계'] != 앞:
            print(f'{장["시작"]:>4}분부터 {장["단계"]}' + (f' — {장["알림"]}' if 장['알림'] else ''))
        앞 = 장['단계']
    for 자리, 원본 in 담기.items():      # 강사가 켜 둔 완성본은 지우지 못한다 — 같은 이름의 파일만 새것으로 바꾼다
        if 자리 in 키글:
            (폴더 / 자리).unlink(missing_ok=True)      # 앞에 지은 판의 키가 남지 않게
            if 키파일들:
                (폴더 / 자리).parent.mkdir(parents=True, exist_ok=True)
                (폴더 / 자리).write_text(re.sub('|'.join(map(re.escape, 키이름)), lambda m: 값[m[0]], 키글[자리]), encoding='utf-8')
                print(자리, '주소와 키를 끼워 담음')
            continue
        (폴더 / 자리).parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(원본, 폴더 / 자리, dirs_exist_ok=True, ignore=shutil.ignore_patterns('__pycache__')) if 원본.is_dir() else shutil.copyfile(원본, 폴더 / 자리)
        print(자리, '담음')
    if 키글 and not 키파일들:
        print('\n★ 수업에 낼 판이 아니다 — 주소와 키가 없어 담지 않은 글:', *키글, '\n  --키 <파일> …로 다시 지으면 담긴다')


def main(argv):
    if len(argv) > 1 and argv[0].endswith('.json') and (len(argv) == 2 or argv[2] == '--키' and len(argv) > 3):
        return 한파일(Path(argv[0]).resolve(), Path(argv[1]).resolve(), argv[3:])
    키, 포털, 남은 = [], '', argv[4:]
    while 남은:
        if 남은[0] == '--키' and len(남은) > 2:
            키, 남은 = 남은[1:3], 남은[3:]
        elif 남은[0] == '--포털' and len(남은) > 1 and (Path(남은[1]) / 'setup/시작.bat').is_file():
            포털, 남은 = 남은[1], 남은[2:]
        else:
            raise SystemExit(__doc__)
    if len(argv) < 4 or argv[1] not in ('통합반', '실전반'):
        raise SystemExit(__doc__)
    벌, 반, 회, 폴더 = argv[0], argv[1], argv[2], Path(argv[3])
    내기(f'{반} 현장 {회}회 실습 대본', 폴더, lambda b: 모으기(벌, 반, 가이드들(b, 반, HERE / 벌 / '실습대본')), 포털)
    교재 = HERE.parents[3] / '작업/_로컬/배포/현장교재' / f'{반} 현장 {회}회 교재.pptx'      # 학생이 받는, 단추가 든 판
    if not 교재.exists():
        멈춤(f'{교재.name}가 없다 — 실습단추.py로 먼저 만든다')
    담을 = 폴더 / f'현장 {회}회 교재.pptx'
    if not 담을.exists() or 담을.read_bytes() != 교재.read_bytes():      # 강사가 파워포인트로 열어 둔 동안에는 덮어쓸 수 없다 — 같은 판이면 그대로 둔다
        shutil.copyfile(교재, 담을)
    print(담을.name, '담음')
    for 곳, 새로 in 차리기(벌, 반, 폴더):
        print(곳, '새로 풀었다' if 새로 else '이미 있어 그대로 두었다')
    if 키:
        print('키 글 둘을 두고 .env를 넣었다 — 수업용', ' · '.join(키차리기(폴더, HERE / 벌 / '실습대본/게시글.txt', *키)))


if __name__ == '__main__':
    main(sys.argv[1:])
