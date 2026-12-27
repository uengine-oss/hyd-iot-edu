# -*- coding: utf-8 -*-
"""합쳐서 소리까지 맞춘 도구 실습 한 편에, 학생이 같은 것을 찾아 누르고 적을 틈과 그 틈에 할 짧은 말을 넣는다(다시 찍지 않는다. 새로 하는 말만 산다).
언제: 화면 조작이 곧 실습인 편. 녹화기는 산 음성을 이어 틀며 찍어서, 누른 뒤 1초쯤이면 다음 말이 나온다(2026-12-27, 9 ~ 11회차 열세 편). 말은 느려도 따라 누를 틈이 없다.
  <py> 따라하기쉼.py 보기 <합성 이름> [mm:ss [mm:ss]]                  문장을 영상 시각 · 누른 수(*) · 지금 비어 있는 초와 함께 짧게 찍는다. 이것을 읽으며 계획을 적는다
  <py> 따라하기쉼.py 셈 <합성 이름> <계획.txt>                          늘어날 길이를 어림한다(새 말은 글자 수로)
  <py> 따라하기쉼.py 말큐 <합성 이름> <계획.txt> <낼 큐.json>             새로 할 말을 앞뒤 글과 함께 voice.py가 읽는 큐 파일로 낸다. 이어서 voice.py <큐.json> --도구 bpmn --큐 <찍어 준 id들>
  <py> 따라하기쉼.py 대본 <합성 이름> <계획.txt> <대본.md>              새 말을 대본의 그 큐 줄 밑에 음성 이름으로 적는다(다시 부르면 계획대로 맞춘다)
  <py> 따라하기쉼.py 자리 <합성 이름> <계획.txt> <낼 그림 폴더>            화면이 설 자리를 모아 그림으로 낸다. 만들기 앞에서 꼭 본다 — 글을 다 적기 전이나 창이 바뀌는 가운데 서지 않나
  <py> 따라하기쉼.py 만들기 <합성 이름> <완성 영상.mp4> <계획.txt> <낼 영상.mp4> [--부분 <초>-<초>]      영상 · 자막 · 시각표(<낼 영상>_시각.json)를 만든다. --부분은 그 사이만 잘라 들어 볼 때
  <py> 따라하기쉼.py 재기 <합성 이름> <완성 영상.mp4> <낸 영상.mp4>        다 만든 뒤 원래 영상과 맞대어 잰다 — 문장마다 말소리가 옮겨 간 때에 그대로 있나, 화면이 같은 화면인가, 선 동안 정말 멎어 있나, 새 말의 크기가 앞말과 같은가. 「걸림 0」이어야 한다
계획.txt 한 줄에 한 자리(적지 않은 문장은 그대로 둔다. #은 메모):
  <큐>/<몇째 문장(0부터)> <기다릴 초> [<|>|@<초>] [표시 글]             <는 그 문장의 마지막 누르기 앞(적은 글이 아직 보일 때), >는 되도록 늦게(다음 누르기 바로 앞, 글을 다 적은 뒤), @는 조각 안의 그 초에서 화면이 선다. 표시 글이 있으면 「따라 해 보세요」 대신 그 글을 띄운다
  <큐>/<몇째 문장> <앞쉼> [<|>|@<초>] | 할 말 | <뒤쉼> [표시 글] [| 할 말 | <뒤쉼>]            화면을 세워 두고 말한다. 「[x,y,w,h]」를 말 앞에 붙이면 그 말을 하고 뒤쉼이 끝날 때까지(말이 더 있으면 다음 말 앞까지) 그 상자(1920×1080)를 두른다. 여럿이면 [ … ][ … ]
멈춘 화면이 길이보다 중요하다(새 검토자 셋이 같이 짚었다) — 빨간 상자가 지금 할 일이 아닌 것에 떠 있거나, 글이 덜 적혔거나, 벌써 제출 · 저장해서 베낄 글이 사라진 때에 서면 학생은 엉뚱한 것을 누르거나 따라 적지 못한다. `자리` 그림에서 이것부터 보고 `<` · `@`로 옮긴다.
어디에 넣나: 한 동작이 끝나는 자리다. 이어지는 설명 사이에는 넣지 않는다. 물음 뒤에는 생각할 만큼, 적는 자리에는 그 글을 적을 만큼. 말은 학생이 제 화면과 맞춰 볼 것, 더 해 볼 것처럼 없으면 아쉬운 것만 — 까닭과 사용자 말은 지침 「영상」 「기다림」.
하는 일: 말은 두 문장 사이의 가장 조용한 곳에서 쉬고, 화면은 그 문장에서 누른 결과가 다 뜬 뒤 · 다음 이동이 시작하기 앞에서 선다. 두 자리가 조금 달라도 같은 만큼 밀리니 그 뒤의 말과 조작은 그대로 맞는다.
손으로 할 일이 7초를 넘으면 화면 맨 윗줄에서 글자가 없는 자리를 찾아 「따라 해 보세요」를 띄운다(오른쪽 아래는 포털의 「다음」 단추를 가린다) — 말도 화면도 멈추면 학생은 영상이 끊긴 줄 안다."""
import bisect, json, os, re, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
sys.stdout.reconfigure(encoding='utf-8'); 여기 = Path(__file__).resolve().parent; sys.path.insert(0, str(여기.parents[1] / '포털/촬영도구'))
from common import ffmpeg, tool
T = tool('bpmn'); W, 음성, 기록 = Path(T.work), Path(T.audio), 여기.parent / '합성기록'; SR = 48000; 표시초 = 6.0
읽 = lambda p: json.loads(Path(p).read_text(encoding='utf-8'))      # noqa: E731
빨강, 선, 여백, 모서리 = (229, 57, 53), 5, 6, 4      # 강조 상자 — 합성기 encode.py HL과 같다


def 문장들(이름):      # 편 전체의 문장을 영상 시각(초)으로. 녹화 기록의 누르기 · 이동 · 장도 함께
    out = []
    for c in 읽(기록 / f'{이름}.json')['segments']:
        t, o, 끝 = 읽(W / c['segment'] / 'timing.json'), c['start_s'], c['used_ms'] / 1000; 눌 = [k['time'] / 1000 for k in t['clicks'] if k['time'] <= c['used_ms']]; 이동 = sorted((m['start'] / 1000, m['end'] / 1000) for m in t['motions']); 장, 파일 = [f['time'] / 1000 for f in t['frames']], [f['file'] for f in t['frames']]; L = []
        for a in t['actions']:
            al = 읽(음성 / f"{a['id']}.json")['alignment']; 글 = ''.join(al['characters']); S, E = al['character_start_times_seconds'], al['character_end_times_seconds']
            for k, m in enumerate(re.finditer(r'\S.*?[.?!]+[’”\'"]?(?=\s|$)', 글, re.S)): 앞 = len(m[0]) - len(m[0].lstrip()); L.append(dict(큐때=(a['time'] / 1000,), 큐=a['id'], 문장=k, 글=m[0].strip(), 시작=a['time'] / 1000 + S[m.start() + 앞], 끝=a['time'] / 1000 + E[m.start() + len(m[0].rstrip('.?!’”\'" ')) - 1]))      # 마침표에는 그 뒤의 쉼까지 들어 있다 — 끝은 마지막 글자로 잰다
        for i, x in enumerate(L): 다 = L[i + 1]['시작'] if i + 1 < len(L) else 끝; x.update(다음=다, 누른때=[k for k in 눌 if x['시작'] - .2 <= k < 다 - .1], o=o, 이동=이동, 장=장, 파일=파일, 조각=c['segment'], 눌=눌, 조각끝=끝); out.append(x)
    return out


def 계획읽기(계획, L):      # 계획.txt → {(큐, 문장): dict(앞, 말=[(상자들, 글, 뒤)], 때, 표시)}. 꼴은 머리말
    있 = {(x['큐'], x['문장']) for x in L}; P = {}
    for n, 줄 in enumerate(Path(계획).read_text(encoding='utf-8').splitlines(), 1):
        줄 = 줄.strip()
        if not 줄 or 줄[0] == '#': continue
        m = re.fullmatch(r'(\S+)/(\d+)\s+([\d.]+)\s*(<|>|@[\d.]+)?\s*(.*)', 줄)
        if not m: raise SystemExit(f'{계획} {n}행: 읽지 못한다 — {줄}')
        k = (m[1], int(m[2])); 칸 = [q.strip() for q in m[5].split('|')] if '|' in m[5] else None
        if k not in 있: raise SystemExit(f'{계획} {n}행: 이 편에 없는 문장 {k}')
        if k in P: raise SystemExit(f'{계획} {n}행: 같은 문장이 두 번 나온다 {k}')
        말, 표 = [], None if 칸 else m[5].strip() or None
        if 칸:
            if 칸[0] or len(칸) % 2 == 0: raise SystemExit(f'{계획} {n}행: 「앞쉼 | 말 | 뒤쉼」 꼴이 아니다')
            for 글, 뒤 in zip(칸[1::2], 칸[2::2]):
                b = re.fullmatch(r'([\d.]+)\s*(.*)', 뒤)
                if not b: raise SystemExit(f'{계획} {n}행: 뒤쉼이 초로 시작하지 않는다 — {뒤}')
                표 = b[2] or 표; 상 = [tuple(map(int, q.split(','))) for q in re.findall(r'\[([\d, ]+)\]', 글)]; 말.append((상, re.sub(r'^(?:\s*\[[\d, ]+\])+\s*', '', 글), float(b[1])))
        P[k] = dict(앞=float(m[3]), 말=말, 때=m[4], 표시=표)
    return P


말이름 = lambda k, i: f'{k[0]}t{k[1]}{"" if not i else chr(97 + i)}'      # 새로 사는 말의 음성 이름      # noqa: E731
뜨나 = lambda q, 더: 더 > 2.5 if q['표시'] else q['앞'] >= 7 and 더 >= 4      # 말 없는 쉼에 「따라 해 보세요」를 띄우나 — 손으로 할 일이 7초를 넘으면 늘 띄운다(있다 없다 하면 없는 쪽은 영상이 멈춘 줄 안다). 글을 따로 적은 자리는 짧아도 띄운다      # noqa: E731
빈초 = lambda x: max(0, x['다음'] - max([x['끝']] + [k + .4 for k in x['누른때']]))      # noqa: E731
큐파일 = lambda 이름: next(iter(여기.parent.glob(re.sub(r'_R\d+$', '', 이름) + '_*_큐.json')))      # noqa: E731


def 보기(이름, 부터=0, 까지=9e9):
    앞 = None
    for x in 문장들(이름):
        t = x['o'] + x['시작']
        if 부터 <= t < 까지: print(f"{'■' + x['큐'] if x['큐'] != 앞 else ' '} {int(t // 60)}:{int(t % 60):02} /{x['문장']} {'*' * len(x['누른때'])} {빈초(x):.1f} {x['글']}"); 앞 = x['큐']


def 셈(이름, 계획):
    L = 문장들(이름); P = 계획읽기(계획, L); 쉼 = 말 = 0; 길 = L[-1]['o'] + L[-1]['조각끝']
    for x in L:
        q = P.get((x['큐'], x['문장']))
        if q: 소 = sum(len(g) / 6.1 for _, g, _ in q['말']); 말 += 소; 쉼 += max(0, q['앞'] + sum(d for _, _, d in q['말']) - 빈초(x))
    print(f'{이름}: {길 / 60:.1f}분 + 쉼 {쉼 / 60:.1f} + 말 {말 / 60:.1f} → {(길 + 쉼 + 말) / 60:.1f}분 · 자리 {len(P)} · 새 말 {sum(len(q["말"]) for q in P.values())}개 {sum(len(g) for q in P.values() for _, g, _ in q["말"])}자'); return 길, 쉼, 말


def 말큐(이름, 계획, 낼):
    c = 읽(큐파일(이름)); L = 문장들(이름); P = 계획읽기(계획, L); 큐, 새, 앞글, 앞큐 = [], [], [], None
    def 닫기():
        if 앞글: 큐.append(dict(id=f'{앞큐}_{len(큐)}', segment=1, text=' '.join(앞글))); 앞글.clear()
    for x in L:
        if x['큐'] != 앞큐: 닫기(); 앞큐 = x['큐']
        앞글.append(x['글']); q = P.get((x['큐'], x['문장']))
        for i, (_, 글, _) in enumerate(q['말'] if q else []): 닫기(); 새.append(말이름((x['큐'], x['문장']), i)); 큐.append(dict(id=새[-1], segment=1, text=글))
    닫기(); Path(낼).write_text(json.dumps(dict(voice_id=c['voice_id'], model_id=c['model_id'], read_as=c.get('read_as') or {}, 편=이름, note='따라하기쉼.py 말큐가 계획.txt에서 낸다 — 앞뒤 글은 억양을 잇는 데만 쓰고 --큐로 준 것만 산다', cues=큐), ensure_ascii=False, indent=1), encoding='utf-8', newline='\n')
    print(','.join(새))



def 대본(이름, 계획, 파일):
    f = Path(파일); s = f.read_bytes().decode('utf-8'); 줄 = '\r\n' if '\r\n' in s else '\n'; L = 문장들(이름); 끝 = {x['큐']: x['문장'] for x in L}; 넣 = {}
    for (큐, 문), q in sorted(계획읽기(계획, L).items()):
        for i, (_, 글, _) in enumerate(q['말']): 넣.setdefault(큐, []).append(f"| {말이름((큐, 문), i)} | {글.replace('Chat GPT', 'ChatGPT')} | 화면을 세워 두고 하는 말" + ('' if 문 == 끝[큐] else f' — 윗줄의 {문 + 1}번째 문장 뒤') + ' |')
    나, 수 = [], 0
    for l in s.split(줄):
        if re.match(r'\| *[a-z]{2}\d{4}t\d+[a-z]? *\|', l): continue      # 앞에 넣은 줄은 걷고 다시 넣는다
        나.append(l); m = re.match(r'\| *([a-z]{2}\d{4}) *\|', l)
        if m and m[1] in 넣: 새 = 넣.pop(m[1]); 나 += 새; 수 += len(새)
    if 넣: raise SystemExit(f'{f.name}: 대본에 없는 큐 {sorted(넣)}')
    f.write_bytes(줄.join(나).encode('utf-8')); print(f'{f.name}: 새 말 {수}줄')

낱 = {}
def 낱장(x, t):      # 그때의 녹화 낱장(480×270 흑백). 화살표와 강조는 합칠 때 얹으니 여기에는 없다
    from PIL import Image
    k = max(0, bisect.bisect_right(x['장'], t) - 1); 열 = (x['조각'], k)
    if 열 not in 낱:
        if len(낱) > 400: 낱.clear()
        with Image.open(W / x['조각'] / x['파일'][k]) as g: g.draft('L', (480, 270)); 낱[열] = np.asarray(g.convert('L').resize((480, 270)), np.int16)
    return 낱[열]


차 = lambda x, a, b: int((np.abs(낱장(x, a) - 낱장(x, b)) > 14).sum())      # 두 때 사이에 바뀐 화소      # noqa: E731


def 세울때(x, 때=None):      # 화면이 설 때(조각 안의 초): 누른 결과가 다 뜨고 화면이 멎은 때. 스크롤 · 글 적기 · 화살표가 움직이는 가운데는 피한다. 돌려주는 둘째 값 = 끝내 멎지 않았나
    누른 = x['누른때'][-1] if x['누른때'] else None; 끝 = x['끝']; 뒤 = max(끝, 누른 or 0) + .05
    if 때 == '<':
        if 누른 is None: raise SystemExit(f"{x['큐']}/{x['문장']}: 「<」인데 이 문장에서 누른 것이 없다")
        return 누른 - .06, False
    if 때 and 때[0] == '@': return float(때[1:]), False
    다음눌, 다음이동 = next((k for k in x['눌'] if k > 뒤), None), next((a for a, b in x['이동'] if a > 뒤), None); 이른 = max(끝, 누른 + .2 if 누른 else 0)
    늦은 = max(이른, min([x['조각끝'] - .05, x['다음'] + (2.5 if 때 or 누른 else 1)] + ([다음눌 - .05] if 다음눌 else []))); 때들 = [이른 + i / 10 for i in range(int((늦은 - 이른) * 10 + 1e-6) + 1)]
    멎 = [차(x, a, b) <= 25 for a, b in zip(때들, 때들[1:])]; 묶음, i = [], 0      # 0.1초 사이에 거의 안 바뀐 동안들. 누른 뒤 불러오는 가운데 잠깐 멎은 때보다, 결과가 떠서 다음 조작까지 멎어 있는 동안이 길다
    while i < len(멎):
        j = i
        while j < len(멎) and 멎[j]: j += 1
        if j > i: 묶음.append((때들[i], 때들[j]))
        i = max(j, i + 1)
    안움직 = lambda t: not any(a < t < b for a, b in x['이동'])      # noqa: E731
    if not 묶음: t = next((t for t in 때들 if 안움직(t)), 이른); return t, len(때들) > 3
    a, b = max(묶음, key=lambda g: (g[1] - g[0]) + (.15 if g[0] > 이른 + .05 else 0)); 한 = min(b, 다음이동 - .05) if 다음이동 and a + .1 < 다음이동 < b else b; 고를 = [a + i / 20 for i in range(int((한 - a) * 20 + 1e-6) + 1)]; 고를 = 고를[::-1] if 때 else 고를[2:] + 고를[:2]
    return next((t for t in 고를 if 안움직(t)), a), b - a < .2


def 표시그림(폴더, 글):      # 「따라 해 보세요」 — 글상자와 같은 색의 작은 알약
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 23 * 3); w, h = f.getbbox(글)[2] // 3 + 48, 48; im = Image.new('RGBA', (w * 3, h * 3), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w * 3 - 1, h * 3 - 1), radius=h * 3 // 2, fill=(24, 34, 52, 235)); d.text((w * 3 / 2, h * 3 / 2), 글, font=f, fill=(255, 255, 255, 255), anchor='mm'); im = im.resize((w, h), Image.LANCZOS); p = Path(폴더) / f'표시_{abs(hash(글))}.png'; im.save(p); return p, w


def 빈자리(영상, t, w, h=48):      # 그때 화면의 맨 윗줄에서 글자가 없는 자리(표시의 왼쪽). 띠 · 화면 이름 · 옆 판 제목 · 확대 그림을 가리지 않게 줄마다 옆으로 바뀌는 정도를 잰다
    r = subprocess.check_output([ffmpeg(), '-v', 'error', '-ss', f'{t:.3f}', '-i', str(영상), '-frames:v', '1', '-vf', f'crop=1920:{h + 18}:0:0,format=gray', '-f', 'rawvideo', '-']); g = np.frombuffer(r[:1920 * (h + 18)], np.uint8).reshape(-1, 1920).astype(np.float32); 잰 = {x: float(g[4:h + 14, x - 10:x + w + 10].std(1).mean()) for x in (500, 760, 1000, 1230, 1440, 300)}
    return next((x for x, v in 잰.items() if v < 2), min(잰, key=잰.get))


def 상자그림(폴더, 상자들, n):      # 말하는 동안 두를 상자 — 합성기의 box와 같은 색 · 굵기
    from PIL import Image, ImageDraw
    im = Image.new('RGBA', (1920 * 2, 1080 * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for x, y, w, h in 상자들: d.rounded_rectangle([2 * v for v in (x - 여백 - 선, y - 여백 - 선, x + w + 여백 + 선, y + h + 여백 + 선)], radius=(모서리 + 선) * 2, outline=(*빨강, 255), width=선 * 2)
    p = Path(폴더) / f'상자_{n}.png'; im.resize((1920, 1080), Image.LANCZOS).save(p); return p


def 끼울곳(L, P):      # 자리마다 (문장, 계획, 화면이 설 때, 내내 움직이나). 비어 있는 틈이 이미 넉넉한 자리는 뺀다
    for x in L:
        q = P.get((x['큐'], x['문장']))
        if q and (q['말'] or q['앞'] - 빈초(x) >= .3): yield (x, q, *세울때(x, q['때']))


def 자리(이름, 영상, 계획, 폴더, 줄=3, 칸=3):      # 화면이 설 자리를 모아 본다
    from PIL import Image, ImageDraw, ImageFont
    L = 문장들(이름); 곳 = list(끼울곳(L, 계획읽기(계획, L))); 폴더 = Path(폴더); 폴더.mkdir(parents=True, exist_ok=True); f = ImageFont.truetype('C:/Windows/Fonts/malgun.ttf', 19); W_, H_ = 660, 371
    for n in range(0, len(곳), 줄 * 칸):
        판 = Image.new('RGB', (칸 * (W_ + 8), 줄 * (H_ + 62)), 'white'); d = ImageDraw.Draw(판)
        for i, (x, q, tv, 흔) in enumerate(곳[n:n + 줄 * 칸]):
            r = subprocess.check_output([ffmpeg(), '-v', 'error', '-ss', f"{x['o'] + tv:.3f}", '-i', str(영상), '-frames:v', '1', '-vf', f'scale={W_}:{H_}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']); X, Y = (i % 칸) * (W_ + 8), (i // 칸) * (H_ + 62); 판.paste(Image.frombytes('RGB', (W_, H_), r[:W_ * H_ * 3]), (X, Y + 54))
            d.text((X + 4, Y + 2), f"{x['큐']}/{x['문장']} {q['앞']:g}초{q['때'] or ''} {'(움직임)' if 흔 else ''} {'말: ' + q['말'][0][1][:26] if q['말'] else ''}", font=f, fill='#c00' if 흔 else '#000'); d.text((X + 4, Y + 26), x['글'][-46:], font=f, fill='#444')
        판.save(폴더 / f'{이름}_{n // (줄 * 칸) + 1:02}.png')
    print(f'{이름}: 자리 {len(곳)} · 그림 {-(-len(곳) // (줄 * 칸))}장 · 내내 움직이는 자리 {[x["큐"] + "/" + str(x["문장"]) for x, _, _, h in 곳 if h]}')


def 누르기(v, 한=27200, n=240):      # 크기를 맞춘 새 말의 봉우리를 −1.6 dB 아래로 누른다(완성 영상의 소리 맞추기와 같은 높이). 5ms 칸마다 앞뒤 칸까지 본 봉우리로 줄일 만큼을 정하고 칸 사이는 고르게 잇는다
    if np.abs(v).max() <= 한: return v
    m = -(-len(v) // n); 봉 = np.abs(np.pad(v, (0, m * n - len(v)))).reshape(m, n).max(1); 옆 = np.maximum(봉, np.maximum(np.r_[봉[1:], 0], np.r_[0, 봉[:-1]])); return v * np.interp(np.arange(len(v)), np.arange(m) * n + n / 2, np.minimum(1, 한 / np.maximum(옆, 1))).astype(np.float32)


def 만들기(이름, 영상, 계획, 낼, 부분=None):
    낼 = Path(낼); 풀 = lambda f: np.frombuffer(subprocess.check_output([ffmpeg(), '-v', 'error', '-i', str(f), '-f', 's16le', '-ac', '1', '-ar', str(SR), '-']), np.int16).astype(np.float32)      # noqa: E731
    if 낼.exists(): raise SystemExit(f'{낼}이 이미 있다')
    L = 문장들(이름); P = 계획읽기(계획, L); 소 = 풀(영상); 힘 = np.convolve(np.abs(소), np.ones(960, np.float32) / 960, 'same'); 세기 = lambda v: float(np.sqrt(np.mean(np.square(v[np.abs(v) > 200])))) if (np.abs(v) > 200).any() else 0; 끼움, 움직, 조, 앞, 말들 = [], [], [], 0, []; 녹 = np.linspace(1, 0, 240)      # noqa: E731
    for x, q, tv, 흔 in 끼울곳(L, P):
        a, b = x['o'] + x['끝'] + .02, x['o'] + max(x['다음'], x['끝'] + .12); i, j = int(a * SR), max(int(a * SR) + 1, int(b * SR))
        if q['말'] and b - a > q['말'][-1][2]: c = b - q['말'][-1][2]; i, j = max(i, int((c - .12) * SR)), min(j, int((c + .12) * SR))      # 원래 틈이 뒤쉼보다 길면 남는 만큼은 말 앞에서 쉰다 — 말 뒤가 정한 것보다 길게 비지 않게
        ta = i + int(힘[i:j].argmin()); 움직 += [x] if 흔 else []; 토 = 소[앞:ta].copy(); 토[-240:] *= 녹; 조.append(토); 앞 = ta
        if 힘[ta] > 500: print(f"  조용한 자리가 없다: {x['큐']} {x['문장']} 「{x['글'][-20:]}」 크기 {힘[ta]:.0f}")
        if not q['말']: 더 = round((q['앞'] - 빈초(x)) * 30) / 30; 조.append(np.zeros(int(round(더 * SR)), np.float32))
        else:      # 앞쉼 · 말 · 뒤쉼 …. 말의 크기는 그 큐가 이 영상에서 난 크기에 맞춘다
            m = 풀(음성 / f"{x['큐']}.mp3"); al = 읽(음성 / f"{x['큐']}.json")['alignment']; s0, s1 = x['시작'], x['끝']; 원 = 세기(소[int((x['o'] + s0) * SR):int((x['o'] + s1) * SR)]); t0 = next(t for t in [x['시작'] - y for y in x['큐때']]); 배 = 원 / max(1, 세기(m[int(t0 * SR):int((t0 + s1 - s0) * SR)]))
            쌓 = [np.zeros(int(max(.2, q['앞'] - (ta / SR - x['o'] - x['끝'])) * SR), np.float32)]; 때표 = []
            for n, (상, 글, 뒤) in enumerate(q['말']):
                이 = 말이름((x['큐'], x['문장']), n); 기 = 읽(음성 / f'{이}.json')
                if 기['text'] != 글: raise SystemExit(f'{이}: 산 음성의 글이 계획과 다르다 — {기["text"][:30]}')
                v = 누르기(풀(음성 / f'{이}.mp3') * 배); 때표.append((sum(map(len, 쌓)) / SR, len(v) / SR, 상, 글)); 끝쉼 = n + 1 == len(q['말']); 쌓 += [v, np.zeros(int(max(.3, 뒤 - (max(0, x['o'] + x['다음'] - ta / SR) if 끝쉼 else 0)) * SR), np.float32)]
            덩 = np.concatenate(쌓); 더 = -(-len(덩) * 30 // SR) / 30; 조.append(np.concatenate([덩, np.zeros(int(round(더 * SR)) - len(덩), np.float32)])); 말들.append((len(끼움), 때표, 배))
        끼움.append((ta, x['o'] + tv, 더, x, q))
    조.append(소[앞:]); 새소리 = np.concatenate(조).clip(-32768, 32767).astype(np.int16); 말로 = lambda t: t + sum(g[2] for g in 끼움 if g[0] / SR < t - 1e-6); 화면로 = lambda t: t + sum(g[2] for g in 끼움 if g[1] < t - 1e-6)      # noqa: E731
    with tempfile.TemporaryDirectory(prefix='hyd쉼_') as td:
        (Path(td) / 'a.raw').write_bytes(새소리.tobytes()); 층, 자막말 = [], {}      # 층 = (그림, [(부터, 까지)], x, y)
        묶 = lambda L: '+'.join('(' + '+'.join(L[i:i + 20]) + ')' for i in range(0, len(L), 20)) or '0'      # ffmpeg 식은 더하기가 백 번 넘게 이어지면 읽지 못한다      # noqa: E731
        표, 그림 = {}, {}
        for n, (ta, tv, d, x, q) in enumerate(끼움):
            A, V = 말로(ta / SR), 화면로(tv); 표때 = (V + .5, V + d - .3) if (q['표시'] if q['말'] else 뜨나(q, d)) else None
            for 때표, _ in [(t, b) for k, t, b in 말들 if k == n]:
                for k, (s0, 길, 상, 글) in enumerate(때표):
                    if 상: 층.append((상자그림(td, 상, f'{n}_{k}'), [(max(V + .1, A + s0), A + 때표[k + 1][0] - .1 if k + 1 < len(때표) else V + d - .15)], 0, 0))
                    자막말.setdefault((x['큐'], x['문장']), []).append((A + s0, A + s0 + 길, 글))
                if not 표때 and V + d - .3 - (A + 때표[-1][0] + 때표[-1][1] + .4) > 표시초: 표때 = (A + 때표[-1][0] + 때표[-1][1] + .4, V + d - .3)
            if 표때: 글 = q['표시'] or '따라 해 보세요'; 그림[글] = 그림.get(글) or 표시그림(td, 글); 표.setdefault((글, 빈자리(영상, tv, 그림[글][1])), []).append(표때)
        층 += [(그림[글][0], 때, X, 9) for (글, X), 때 in 표.items()]; 민 = 묶([f'gt(T,{tv:.4f})*{d:.5f}' for _, tv, d, _, _ in 끼움])
        식 = [f"[0:v]setpts='PTS+({민})/TB',fps=30[v0]"] + [f"[v{i}][{i + 2}:v]overlay=x={X}:y={Y}:enable='{묶([f'between(t,{a:.2f},{b:.2f})' for a, b in 때])}'[v{i + 1}]" for i, (_, 때, X, Y) in enumerate(층)]
        (Path(td) / 'f.txt').write_text(';'.join(식), encoding='utf-8'); 자 = ['-ss', str(부분[0]), '-to', str(부분[1])] if 부분 else []
        subprocess.run([ffmpeg(), '-v', 'error', '-y', '-i', str(영상), '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', str(Path(td) / 'a.raw'), *[v for g in 층 for v in ('-i', str(g[0]))], '-/filter_complex', str(Path(td) / 'f.txt'), '-map', f'[v{len(층)}]', '-map', '1:a', *자, '-c:v', 'libx264', '-crf', '16', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', str(낼)], check=True)
    초글 = lambda s: f'{int(s // 3600):02}:{int(s % 3600 // 60):02}:{int(s % 60):02},{int(round(s % 1 * 1000)) % 1000:03}'      # noqa: E731
    if not 부분:      # 자막은 큐마다 하나이되, 말이 끼거나 4초 넘게 쉰 자리에서 나눈다
        행, 무 = [], []; 닫 = lambda: 무 and 행.append((말로(무[0]['o'] + 무[0]['시작']), 말로(무[-1]['o'] + 무[-1]['끝']), ' '.join(y['글'] for y in 무))); 긴 = {(g[3]['큐'], g[3]['문장']) for g in 끼움 if g[2] > 4 or g[4]['말']}      # noqa: E731
        for i, x in enumerate(L):
            무.append(x); k = (x['큐'], x['문장'])
            if k in 긴 or i + 1 == len(L) or L[i + 1]['큐'] != x['큐']: 닫(); 무 = []; 행 += 자막말.get(k, [])
        낼.with_suffix('.srt').write_text('\n\n'.join(f'{i}\n{초글(a)} --> {초글(b)}\n{g}' for i, (a, b, g) in enumerate(행, 1)) + '\n', encoding='utf-8')
    낼.with_name(낼.stem + '_시각.json').write_text(json.dumps([dict(말=round(ta / SR, 3), 화면=round(tv, 3), 더=round(d, 3), 큐=x['큐'], 문장=x['문장'], 끼운말=[g for _, g, _ in q['말']]) for ta, tv, d, x, q in 끼움], ensure_ascii=False), encoding='utf-8')
    print(f'{낼.name}: 자리 {len(끼움)}곳 +{sum(g[2] for g in 끼움) / 60:.1f}분(새 말 {sum(len(t) for _, t, _ in 말들)}개 {sum(t[1] for _, 때, _ in 말들 for t in 때):.0f}초) → {len(새소리) / SR / 60:.1f}분 · 표시 {sum(map(len, 표.values()))}곳(왼쪽 자리 {sorted({x for _, x in 표})}) · 새 말 크기 배 {[round(b, 2) for _, _, b in 말들]} · 움직이는 가운데 선 자리 {len(움직)} ' + ' '.join(f"{x['큐']}/{x['문장']}" for x in 움직[:12]))
    return 끼움



def 재기(이름, 원래, 낸):
    낸 = Path(낸); 끼 = 읽(낸.with_name(낸.stem + '_시각.json')); [g.update(더=round(g['더'] * 30) / 30) for g in 끼]; w, h, sr, 폭 = 480, 270, 16000, 640; 걸, 어긋 = [], []      # 더한 길이는 늘 장(1/30초)의 배수다      # noqa: E702
    말로 = lambda t: t + sum(g['더'] for g in 끼 if g['말'] < t - 1e-6); 화면로 = lambda t: t + sum(g['더'] for g in 끼 if g['화면'] < t - 1e-6)      # noqa: E731
    def 장(f, t): r = subprocess.check_output([ffmpeg(), '-v', 'error', '-ss', f'{max(0, t):.3f}', '-i', str(f), '-frames:v', '1', '-vf', f'scale={w}:{h},format=gray', '-f', 'rawvideo', '-']); return np.frombuffer(r[:w * h], np.uint8).astype(int)
    소 = lambda f: np.frombuffer(subprocess.check_output([ffmpeg(), '-v', 'error', '-i', str(f), '-f', 's16le', '-ac', '1', '-ar', str(sr), '-']), np.int16).astype(np.float32); A, B = 소(원래), 소(낸); L = 문장들(이름)      # noqa: E731
    다름 = len(B) / sr - len(A) / sr - sum(g['더'] for g in 끼); 걸 += [f'길이가 셈과 {다름:+.2f}초 다르다'] if abs(다름) > .1 else []
    for x in L:      # 말소리: 문장마다 앞뒤 40ms 안에서 가장 닮은 때를 찾는다
        s, e = x['o'] + x['시작'], x['o'] + x['끝']; a = A[int(s * sr):int(e * sr)]; t = int(말로(s) * sr); b = B[t - 폭:t + len(a) + 폭]
        if len(b) < len(a) + 2 * 폭: continue
        n = 1 << (len(b) + len(a)).bit_length(); c = np.fft.irfft(np.fft.rfft(b, n) * np.conj(np.fft.rfft(a, n)), n)[:2 * 폭 + 1]; k = int(c.argmax()); d = (k - 폭) / sr * 1000; 닮 = float(c[k] / (np.linalg.norm(a) * np.linalg.norm(b[k:k + len(a)]) + 1)); 어긋.append(d)
        if 닮 < .95 or abs(d) > 25: 걸.append(f"말 {x['큐']}/{x['문장']} 닮음 {닮:.2f} 어긋남 {d:+.0f}ms")
    for x in L[::max(1, len(L) // 30)]:      # 화면: 서른 곳
        t = x['o'] + (x['시작'] + x['끝']) / 2; q = float((np.abs(장(원래, t) - 장(낸, 화면로(t))) > 24).mean() * 100)
        if q > .4: 걸.append(f"화면 {x['큐']}/{x['문장']} 다름 {q:.2f}%")
    크기 = lambda v: 20 * np.log10(np.sqrt(np.mean(v[np.abs(v) > 150] ** 2)) + 1) if (np.abs(v) > 150).any() else 0      # noqa: E731
    for g in 끼:      # 선 동안
        V = 화면로(g['화면']); q = float((np.abs(장(낸, V + .25) - 장(낸, V + g['더'] - .25)) > 24).mean() * 100)
        if q > (1.5 if g['끼운말'] else .6): 걸.append(f"선 자리 {g['큐']}/{g['문장']} 바뀜 {q:.2f}%")
        if g['끼운말']:
            t = 말로(g['말']); k = 크기(B[int((t + .2) * sr):int((t + g['더'] - .2) * sr)]) - 크기(A[int((g['말'] - 3) * sr):int(g['말'] * sr)])
            if abs(k) > 3: 걸.append(f"새 말 {g['큐']}/{g['문장']} 크기 {k:+.1f}dB")
    print(f"{이름}: {len(A) / sr / 60:.1f}분 → {len(B) / sr / 60:.1f}분 · 말소리 {len(어긋)}문장 어긋남 {min(어긋):+.1f} ~ {max(어긋):+.1f}ms · 걸림 {len(걸)}", *걸[:20], sep='\n   ')


if __name__ == '__main__':
    a = sys.argv[1:]; 부분 = None; 분초 = lambda s: sum(float(v) * 60 ** i for i, v in enumerate(reversed(s.split(':'))))      # noqa: E731
    if '--부분' in a: i = a.index('--부분'); 부분 = tuple(float(v) for v in a[i + 1].split('-')); del a[i:i + 2]
    if a[:1] == ['보기'] and 2 <= len(a) <= 4: 보기(a[1], *map(분초, a[2:]))
    elif a[:1] == ['셈'] and len(a) == 3: 셈(a[1], a[2])
    elif a[:1] == ['말큐'] and len(a) == 4: 말큐(a[1], a[2], a[3])
    elif a[:1] == ['대본'] and len(a) == 4: 대본(a[1], a[2], a[3])
    elif a[:1] == ['자리'] and len(a) == 5: 자리(a[1], a[2], a[3], a[4])
    elif a[:1] == ['만들기'] and len(a) == 5: 만들기(a[1], a[2], a[3], a[4], 부분)
    elif a[:1] == ['재기'] and len(a) == 4: 재기(a[1], a[2], a[3])
    else: raise SystemExit(__doc__)
