# -*- coding: utf-8 -*-
"""합쳐서 소리까지 맞춘 도구 실습 한 편에, 학생이 같은 것을 찾아 누르고 적을 틈을 넣는다(다시 찍지 않고 음성도 다시 사지 않는다).
언제: 화면 조작이 곧 실습인 편. 녹화기는 산 음성을 이어 틀며 찍어서, 누른 뒤 0.1 ~ 0.2초 만에 다음 말이 나온다(2026-12-27, 9 ~ 11회차 열세 편). 말은 느려도 따라 누를 틈이 없다.
  <py> 따라하기쉼.py 초안 <합성 이름> <계획.json>                      문장마다 「하는 일」에 맞춘 틈의 초안을 낸다. 사람이 앞뒤 말을 읽고 고친다 — 한 흐름으로 이어지는 말은 0으로, 오래 적는 자리는 길게
  <py> 따라하기쉼.py 만들기 <합성 이름> <완성 영상.mp4> <계획.json> <낼 영상.mp4> [--부분 <초>-<초>]      틈을 넣은 영상 · 자막 · 시각표(<낼 영상>_시각.json)를 만든다. --부분은 그 사이만 잘라 들어 볼 때
계획.json: [{"큐": id, "문장": 그 큐에서 몇째(0부터), "글": …, "틈": 다음 말까지 비워 둘 초, "까닭": …, "빈": 지금 비어 있는 초}, …]   틈이 빈보다 작으면 그대로 둔다(줄이지 않는다)
하는 일: 말은 두 문장 사이의 가장 조용한 곳에서 쉬고, 화면은 그 문장에서 누른 결과가 다 뜬 뒤 · 다음 이동이 시작하기 앞에서 선다. 두 자리가 조금 달라도 같은 만큼 밀리니 그 뒤의 말과 조작은 그대로 맞는다.
틈이 길면(표시초 넘게) 화면 위쪽 빈자리에 「따라 해 보세요」를 띄운다(오른쪽 아래는 포털의 「다음」 단추를 가린다) — 말도 화면도 멈추면 학생은 영상이 끊긴 줄 안다."""
import bisect, json, os, re, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
sys.stdout.reconfigure(encoding='utf-8'); 여기 = Path(__file__).resolve().parent; sys.path.insert(0, str(여기.parents[1] / '포털/촬영도구'))
from common import ffmpeg, tool
T = tool('bpmn'); W, 음성, 기록 = Path(T.work), Path(T.audio), 여기.parent / '합성기록'; SR = 48000; 표시초 = 6.0
읽 = lambda p: json.loads(Path(p).read_text(encoding='utf-8'))      # noqa: E731
적기 = re.compile(r'적(?:어 (?:주세요|두세요|놓으세요|볼게요|둘게요|보겠|넣)|으세요|습니다|을게요|겠습니다|어 두겠)|입력하|붙여 넣|더합니다|옮겨 적|(?:라고|를|을) (?:바꾸|바꿔)')
찾기 = re.compile(r'찾(?:아보세요|으세요|습니다)|맞춰 보세요|훑어보세요|읽어 보세요|비교해 보세요|따라가 보세요|세어 보세요|골라 보세요|한번 (?:보세요|읽어)')
봄, 물음, 인용 = re.compile(r'보세요|보시면|보이시죠|나왔|나오죠|있죠|있네요|떴|생겼'), re.compile(r'(?:까요|나요|을까|뭐예요|어디예요|했죠|였죠)\?$'), re.compile(r'[‘“]([^’”]+)[’”]')


def 하는일(g, 누름):      # 초안의 어림. 판정은 사람이 앞뒤를 읽고 한다
    s, 왜 = 0, ''
    if 누름: s, 왜 = (3 if 누름 == 1 and re.search('‘다음’|다음은|이제 ', g) else min(12, 5 + 2.5 * (누름 - 1))), '누르기'      # 영상을 보고 · 제 화면에서 찾고 · 누르고 · 다시 영상을 보는 데 5초쯤
    if 적기.search(g):
        글 = sum(map(len, 인용.findall(g))) or (22 if re.search('번호|날짜|시각|근거|수량', g) else 8); w = min(28, 3 + .45 * 글)
        if w > s: s, 왜 = w, '적기'
    if 찾기.search(g) and s < 6.5: s, 왜 = 6.5, '찾기'
    if 물음.search(g) and s < 3: s, 왜 = 3, '생각'
    if s < 1.5 and 봄.search(g): s, 왜 = 1.5, '보기'
    return s, 왜


def 문장들(이름):      # 편 전체의 문장을 영상 시각(초)으로. 녹화 기록의 누르기 · 이동 · 장도 함께
    out = []
    for c in 읽(기록 / f'{이름}.json')['segments']:
        t, o, 끝 = 읽(W / c['segment'] / 'timing.json'), c['start_s'], c['used_ms'] / 1000; 눌 = [k['time'] / 1000 for k in t['clicks'] if k['time'] <= c['used_ms']]; 이동 = sorted((m['start'] / 1000, m['end'] / 1000) for m in t['motions']); 장, 파일 = [f['time'] / 1000 for f in t['frames']], [f['file'] for f in t['frames']]; L = []
        for a in t['actions']:
            al = 읽(음성 / f"{a['id']}.json")['alignment']; 글 = ''.join(al['characters']); S, E = al['character_start_times_seconds'], al['character_end_times_seconds']
            for k, m in enumerate(re.finditer(r'\S.*?[.?!]+[’”\'"]?(?=\s|$)', 글, re.S)): 앞 = len(m[0]) - len(m[0].lstrip()); L.append(dict(큐=a['id'], 문장=k, 글=m[0].strip(), 시작=a['time'] / 1000 + S[m.start() + 앞], 끝=a['time'] / 1000 + E[m.start() + len(m[0].rstrip('.?!’”\'" ')) - 1]))      # 마침표에는 그 뒤의 쉼까지 들어 있다 — 끝은 마지막 글자로 잰다
        for i, x in enumerate(L): 다 = L[i + 1]['시작'] if i + 1 < len(L) else 끝; x.update(다음=다, 누른때=[k for k in 눌 if x['시작'] - .2 <= k < 다 - .1], o=o, 이동=이동, 장=장, 파일=파일, 조각=c['segment'], 눌=눌, 조각끝=끝); out.append(x)
    return out


def 초안(이름, 계획):
    if Path(계획).exists(): raise SystemExit(f'{계획}이 이미 있다 — 고친 것을 덮어쓰지 않는다')
    L = []
    for x in 문장들(이름): 빈 = max(0, x['다음'] - max([x['끝']] + [k + .4 for k in x['누른때']])); s, 왜 = 하는일(x['글'], len(x['누른때'])); L.append(dict(큐=x['큐'], 문장=x['문장'], 글=x['글'], 틈=round(s, 1), 까닭=왜, 빈=round(빈, 1)))
    Path(계획).parent.mkdir(parents=True, exist_ok=True); Path(계획).write_text('[\n' + ',\n'.join(json.dumps(x, ensure_ascii=False) for x in L) + '\n]\n', encoding='utf-8', newline='\n')
    print(f'문장 {len(L)} · 늘어날 길이 {sum(max(0, x["틈"] - x["빈"]) for x in L) / 60:.1f}분')


def 크게바뀐때(x, a, b):      # a ~ b초 사이에 화면이 크게(0.4% 넘게) 바뀐 마지막 때. 누른 결과가 늦게 뜨는 자리(가져오기 · 불러오기)를 가른다
    from PIL import Image, ImageChops
    i, j = max(0, bisect.bisect_right(x['장'], a) - 1), bisect.bisect_right(x['장'], b); 앞, 때 = None, None
    for k in range(i, j):
        with Image.open(W / x['조각'] / x['파일'][k]) as g: g.draft('L', (480, 270)); h = g.convert('L').resize((480, 270))
        if 앞 is not None and sum(ImageChops.difference(앞, h).histogram()[14:]) > 480 * 270 * .004: 때 = x['장'][k]
        앞 = h
    return 때


def 세울때(x):      # 화면이 설 때(조각 안의 초): 누른 결과가 다 뜬 뒤, 이동 가운데가 아닌 때. 말이 끝난 때에서 멀지 않게
    누른 = x['누른때'][-1] if x['누른때'] else None; 늦은 = min(x['조각끝'] - .05, x['다음'] + (1.8 if 누른 is not None else .3)); 다음눌 = next((k for k in x['눌'] if k > max(x['끝'], 누른 or 0) + .05), None)
    if 다음눌 is not None: 늦은 = min(늦은, 다음눌 - .05)
    이른 = x['끝']
    if 누른 is not None: 이른 = max(이른, 누른 + .3, (크게바뀐때(x, 누른 - .05, 늦은) or 0) + .12)
    이른 = min(이른, 늦은); t = 이른
    while t <= 늦은:
        if not any(a < t < b for a, b in x['이동']): return t, False
        t += 1 / 30
    return max((a for a, b in x['이동'] if a < 이른 < b), default=이른) - .01, True      # 내내 움직인다 — 그 이동이 시작하기 앞


def 표시그림(폴더):      # 「따라 해 보세요」 — 글상자와 같은 색의 작은 알약
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 23 * 3); 글 = '따라 해 보세요'; w, h = f.getbbox(글)[2] // 3 + 48, 48; im = Image.new('RGBA', (w * 3, h * 3), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w * 3 - 1, h * 3 - 1), radius=h * 3 // 2, fill=(24, 34, 52, 235)); d.text((w * 3 / 2, h * 3 / 2), 글, font=f, fill=(255, 255, 255, 255), anchor='mm'); im = im.resize((w, h), Image.LANCZOS); p = Path(폴더) / '표시.png'; im.save(p); return p, w, h


def 만들기(이름, 영상, 계획, 낼, 부분=None):
    낼 = Path(낼)
    if 낼.exists(): raise SystemExit(f'{낼}이 이미 있다')
    P = {(x['큐'], x['문장']): x['틈'] for x in 읽(계획)}; L = 문장들(이름); 없 = [k for k in P if k not in {(x['큐'], x['문장']) for x in L}]
    if 없: raise SystemExit(f'계획에만 있는 문장: {없[:5]}')
    소 = np.frombuffer(subprocess.check_output([ffmpeg(), '-v', 'error', '-i', str(영상), '-f', 's16le', '-ac', '1', '-ar', str(SR), '-']), np.int16); 힘 = np.convolve(np.abs(소.astype(np.float32)), np.ones(960, np.float32) / 960, 'same'); 끼움, 움직 = [], []
    for x in L:
        빈 = max(0, x['다음'] - max([x['끝']] + [k + .4 for k in x['누른때']])); 더 = round((P.get((x['큐'], x['문장']), 0) - 빈) * 30) / 30
        if 더 < .3: continue
        a, b = x['o'] + x['끝'] + .02, x['o'] + max(x['다음'], x['끝'] + .12); i, j = int(a * SR), max(int(a * SR) + 1, int(b * SR)); ta = i + int(힘[i:j].argmin()); tv, 흔 = 세울때(x); 끼움.append((ta, x['o'] + tv, 더, x)); 움직 += [x] if 흔 else []
        if 힘[ta] > 500: print(f"  조용한 자리가 없다: {x['큐']} {x['문장']} 「{x['글'][-20:]}」 크기 {힘[ta]:.0f}")
    조, 앞 = [], 0; 녹 = np.linspace(1, 0, 240)
    for ta, _, 더, _ in 끼움: 토 = 소[앞:ta].astype(np.float32).copy(); 토[-240:] *= 녹; 조 += [토, np.zeros(int(round(더 * SR)), np.float32)]; 앞 = ta
    조.append(소[앞:].astype(np.float32)); 새소리 = np.concatenate(조).clip(-32768, 32767).astype(np.int16); 말로 = lambda t: t + sum(d for ta, _, d, _ in 끼움 if ta / SR < t - 1e-6); 화면로 = lambda t: t + sum(d for _, tv, d, _ in 끼움 if tv < t - 1e-6)      # noqa: E731
    with tempfile.TemporaryDirectory(prefix='hyd쉼_') as td:
        (Path(td) / 'a.raw').write_bytes(새소리.tobytes()); 표, w, h = 표시그림(td); 표때 = [(화면로(tv) + .5, 화면로(tv) + d - .3) for _, tv, d, _ in 끼움 if d > 표시초]
        묶 = lambda L: '+'.join('(' + '+'.join(L[i:i + 20]) + ')' for i in range(0, len(L), 20)) or '0'      # ffmpeg 식은 더하기가 백 번 넘게 이어지면 읽지 못한다      # noqa: E731
        민 = 묶([f'gt(T,{tv:.4f})*{d:.5f}' for _, tv, d, _ in 끼움]); 켬 = 묶([f'between(t,{a:.2f},{b:.2f})' for a, b in 표때])
        (Path(td) / 'f.txt').write_text(f"[0:v]setpts='PTS+({민})/TB',fps=30[v];[v][2:v]overlay=x=520:y=9:enable='{켬}'[o]", encoding='utf-8')
        자 = ['-ss', str(부분[0]), '-to', str(부분[1])] if 부분 else []
        subprocess.run([ffmpeg(), '-v', 'error', '-y', '-i', str(영상), '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', str(Path(td) / 'a.raw'), '-i', str(표), '-/filter_complex', str(Path(td) / 'f.txt'), '-map', '[o]', '-map', '1:a', *자, '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast' if 부분 else 'medium', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', str(낼)], check=True)
    초글 = lambda s: f'{int(s // 3600):02}:{int(s % 3600 // 60):02}:{int(s % 60):02},{int(round(s % 1 * 1000)) % 1000:03}'      # noqa: E731
    srt = Path(영상).with_suffix('.srt')
    if srt.is_file() and not 부분: 낼.with_suffix('.srt').write_text(re.sub(r'(\d+):(\d+):(\d+),(\d+)', lambda m: 초글(말로(int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3]) + int(m[4]) / 1000)), srt.read_text(encoding='utf-8')), encoding='utf-8')
    낼.with_name(낼.stem + '_시각.json').write_text(json.dumps([dict(말=round(ta / SR, 3), 화면=round(tv, 3), 더=round(d, 3), 큐=x['큐'], 문장=x['문장']) for ta, tv, d, x in 끼움], ensure_ascii=False), encoding='utf-8')
    print(f'{낼.name}: 틈 {len(끼움)}곳 +{sum(d for _, _, d, _ in 끼움) / 60:.1f}분 → {len(새소리) / SR / 60:.1f}분 · 「따라 해 보세요」 {len(표때)}곳 · 움직이는 가운데 선 자리 {len(움직)} ' + ' '.join(f"{x['큐']}/{x['문장']}" for x in 움직[:12]))
    return 끼움


if __name__ == '__main__':
    a = sys.argv[1:]; 부분 = None
    if '--부분' in a: i = a.index('--부분'); 부분 = tuple(float(v) for v in a[i + 1].split('-')); del a[i:i + 2]
    if a[:1] == ['초안'] and len(a) == 3: 초안(a[1], a[2])
    elif a[:1] == ['만들기'] and len(a) == 5: 만들기(a[1], a[2], a[3], a[4], 부분)
    else: raise SystemExit(__doc__)
