"""가이드에 쓸 깨끗한 화면을 실습 영상에서 뽑는다. 게시 영상에는 강조 선 · 노란 띠가 그려져 있어, 강조가 없는 순간의 프레임을 찾는다.
새 가이드(수업가이드.py)의 차례: 말 → 시각(늘어놓은 그림을 보고 고르기) → 눈금(상자 좌표 읽기).

<py> 장면뽑기.py 말 <자막.srt> [<찾을 말> …]                  그 말이 나오는 초를 찍는다. 찾을 말을 주지 않으면 20초마다 한 줄로 훑는다

<py> 장면뽑기.py 찾기 <영상.mp4> <옛 사진 폴더> <나갈 폴더>    옛 사진마다 영상에서 같은 화면을 찾아 강조가 가장 적은 프레임을 <사진 이름>.webp로 뽑는다. 초 · 차이 · 남은 빨강을 찍는다
                                                              (차이가 8을 넘거나 빨강이 남으면 그 장면은 눈으로 보고 `시각`으로 다시 뽑는다. 잘라 낸 사진은 찾지 못한다. 41분 영상 · 사진 125장에 8분 걸린다)
<py> 장면뽑기.py 시각 <영상.mp4> <나갈 폴더> <초> … | <이름>=<초> …   그 초의 프레임을 뽑고(이름을 주지 않으면 초가 이름), 늘어놓은 그림 <나갈 폴더>_늘어놓음_<첫 이름>.jpg를 만든다
<py> 장면뽑기.py 눈금 <나갈.png> <배율> <사진>:x1,y1,x2,y2 …   그 구역을 원본 화소 눈금과 함께 늘어놓는다 — 상자와 자르는 자리의 좌표를 읽는다
<py> 장면뽑기.py 가림 <사진> <나갈 사진> x1,y1,x2,y2 …         이메일 · 주소 같은 강사 정보를 둘레 색에 맞춘 막대로 덮은 사진을 따로 만든다(본보기 장면/2-5/1072가림.webp)
<py> 장면뽑기.py 훑기 <영상.mp4> <나갈.jpg> <시작초> <끝초> <간격초>   그 구간을 바둑판 한 장으로 본다(칸마다 초를 적는다)
<py> 장면뽑기.py 낱장 <원고.py> [<이름> …]                       웹 VS Code 실습 — 본 촬영의 원본 낱장에는 강조 선이 없다. 원고의 SHOTS = {'이름': '04-sv-01@3174'}(편-구간@녹화 ms)대로 작업/촬영/vscode/t<회차>_<편>-<구간>(또는 r<회차>_…)에서
                                                              그때 떠 있던 화면을 장면/<N-M>/<이름>.webp로 뽑는다. 원고의 COVER = {'이름': [(x1, y1, x2, y2)]}에 든 것은 그 자리를 둘레 색으로 지운 <이름>가림.webp만 남긴다
<py> 장면뽑기.py 글자리 <원고.py> <이름> <글> …                   그 낱장에서 그 글이 든 자리를 녹화의 글 지도에서 찾아 찍는다 — 상자 좌표를 눈으로 재지 않는다
ffmpeg는 WinGet 설치 자리에서 찾는다."""
import glob, importlib.util, json, os, re, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

BIN = next(iter(glob.glob(os.path.expandvars(r'%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg_*\ffmpeg-*\bin\ffmpeg.exe'))), None) or 'ffmpeg'
W, H, FPS, CHUNK = 256, 144, 2, 400   # 찾기는 작은 그림으로 견주고, 한 번에 CHUNK장씩만 읽는다 — 41분 영상을 통째로 올리면 메모리가 모자라 멈췄다
def frames(video, *pre, vf=f'fps={FPS},scale={W}:{H}', size=(W, H)):
    raw = subprocess.run([BIN, '-v', 'error', *pre, '-i', str(video), '-vf', vf, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, size[1], size[0], 3)
def grab(video, sec, out):
    tmp = out.with_suffix('.tmp.png'); subprocess.run([BIN, '-v', 'error', '-y', '-threads', '2', '-ss', f'{sec:.3f}', '-i', str(video), '-frames:v', '1', str(tmp)], check=True)
    Image.open(tmp).convert('RGB').save(out, quality=88, method=4); tmp.unlink()
def red(a, t): return (a[..., 0] - a[..., 1] > t) & (a[..., 0] - a[..., 2] > t)

def find(video, old, out):
    ref = []
    for f in sorted(p for p in old.iterdir() if p.suffix.lower() in ('.jpg', '.png', '.webp')):
        r = np.asarray(Image.open(f).convert('RGB').resize((W, H), Image.BILINEAR)).astype(np.int16); ref.append([f, r, ~red(r, 40), (1e9,)])   # 옛 사진의 빨간 네모 자리는 견주지 않는다
    p = subprocess.Popen([BIN, '-v', 'error', '-i', str(video), '-vf', f'fps={FPS},scale={W}:{H}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE); n = 0
    while raw := p.stdout.read(W * H * 3 * CHUNK):
        a = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3).astype(np.int16); left = red(a, 70).sum((1, 2))
        for x in ref:
            s = (np.abs(a - x[1]).mean(-1) * x[2]).sum((1, 2)) / x[2].sum(); i = int(np.argmin(s + left * .05)); x[3] = min(x[3], (float(s[i] + left[i] * .05), n + i, float(s[i]), int(left[i])))
        n += len(a)
    if p.wait(): raise SystemExit(f'ffmpeg가 {video.name}을 끝까지 읽지 못했다')
    out.mkdir(parents=True, exist_ok=True)
    for f, _, _, (_, i, s, left) in ref:
        grab(video, i / FPS, out / f'{f.stem}.webp'); print(f'{f.stem}  {i / FPS:.2f}초  차이 {s:.1f}  빨강 {left}' + ('  ← 눈으로 볼 것' if s > 8 else ''))

def sheet(video, out, a, b, step):
    n = int((b - a) / step) + 1; w, h = 480, 270; cols = 4; s = Image.new('RGB', (cols * w, -(-n // cols) * h), 'white')
    x = frames(video, '-ss', str(a), '-t', str(b - a + step), vf=f'fps=1/{step},scale={w}:{h}', size=(w, h))
    for k, f in enumerate(x[:n]):
        im = Image.fromarray(f); d = ImageDraw.Draw(im); d.rectangle((0, 0, 92, 18), fill='black'); d.text((5, 3), f'{a + k * step:.1f}s', fill='yellow'); s.paste(im, (k % cols * w, k // cols * h))
    s.save(out, quality=85); print(out, s.size, len(x), '칸')

def said(srt, words):
    sec = lambda t: sum(float(x) * m for x, m in zip(t.replace(',', '.').split(':'), (3600, 60, 1))); cues = []
    for b in re.split(r'\n\s*\n', srt.read_text(encoding='utf-8-sig')):
        if m := re.search(r'(\d+:\d+:\d+[,.]\d+) --> (\d+:\d+:\d+[,.]\d+)\n(.*)', b, re.S): cues.append((sec(m[1]), sec(m[2]), ' '.join(m[3].split())))
    if not words:
        line, at = [], 0
        for s, _, t in cues + [(1e9, 0, '')]:
            if s - at >= 20 and line: print(f'{at:.0f}', ' '.join(line)); line, at = [], s
            line.append(t)
        return
    text, pos = '', []
    for s, e, t in cues: pos.append((len(text), len(t), s, e)); text += t + ' '
    for w in words:
        hits = [next(p for p in reversed(pos) if p[0] <= m.start()) + (m.start(),) for m in re.finditer(re.escape(w), text)]
        print(w, '→', ' · '.join(f'{s + (e - s) * (h - a) / max(n, 1):.1f}' for a, n, s, e, h in hits[:4]) or '없음')

def ruler(out, k, items):
    ims = []
    for it in items:
        f, box = it.rsplit(':', 1); x1, y1, x2, y2 = map(int, box.split(',')); im = Image.open(f).convert('RGB').crop((x1, y1, x2, y2)); im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
        c = Image.new('RGB', (im.width + 46, im.height + 34), 'white'); c.paste(im, (46, 34)); d = ImageDraw.Draw(c); d.text((2, 2), Path(f).stem, fill='red')
        for x in range((x1 // 50 + 1) * 50, x2, 50):
            X = 46 + (x - x1) * k; d.line((X, 24, X, 34), fill='red'); d.text((X - 9, 12), str(x), fill='black')
            if x % 100 == 0: d.line((X, 34, X, c.height), fill='#5a2a2a')
        for y in range((y1 // 20 + 1) * 20, y2, 20):
            Y = 34 + (y - y1) * k; d.line((38, Y, 46, Y), fill='red'); d.text((8, Y - 6), str(y), fill='black')
            if y % 100 == 0: d.line((46, Y, c.width, Y), fill='#5a2a2a')
        ims.append(c)
    s = Image.new('RGB', (max(i.width for i in ims), sum(i.height + 8 for i in ims)), '#888'); y = 0
    for i in ims: s.paste(i, (0, y)); y += i.height + 8
    s.save(out); print(out, s.size)

def hide(src, out, boxes):
    im = Image.open(src).convert('RGB'); d = ImageDraw.Draw(im)
    for b in boxes:
        x1, y1, x2, y2 = map(int, b.split(','))
        if not (0 <= x1 < x2 <= im.width and 0 <= y1 < y2 <= im.height): raise SystemExit(f'{b}: 사진 {im.size} 밖이다')
        ring = np.asarray(im.crop((max(0, x1 - 6), max(0, y1 - 6), min(im.width, x2 + 6), min(im.height, y2 + 6)))).reshape(-1, 3); dark = np.median(ring, 0).mean() < 128
        d.rounded_rectangle((x1, y1, x2 - 1, y2 - 1), 4, fill='#4a4d5c' if dark else '#c9ced6')
    im.save(out, quality=88, method=4); print(out, len(boxes), '곳')

def script(f):      # 원고의 SHOTS · COVER를 읽는다
    here = Path(__file__).resolve().parent; sys.path[:0] = [str(here), str(here.parent / '실습시작')]; sys.dont_write_bytecode = True
    sp = importlib.util.spec_from_file_location('원고', f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m, re.match(r'\d+-\d+', Path(f).stem)[0], here

def take(no, at):
    where, ms = at.split('@'); e, seg = where.split('-', 1); 둘 = [Path(__file__).resolve().parents[4] / f"작업/촬영/vscode/{앞}{no.split('-')[0]}_{e}-{seg}" for 앞 in 'tr']; d = next((x for x in 둘 if x.is_dir()), None)      # 본 촬영의 이름 머리는 회차마다 t나 r이다
    if d is None: raise SystemExit(f'녹화 원본이 없다: {둘[0]} · {둘[1].name}')
    return d, json.loads((d / 'timing.json').read_text(encoding='utf-8')), float(ms)

def stills(f, names):
    m, no, here = script(f); out = here / '장면' / no; out.mkdir(parents=True, exist_ok=True); cover = getattr(m, 'COVER', {})
    for n in names or m.SHOTS:
        d, t, ms = take(no, m.SHOTS[n]); p = [x for x in t['frames'] if x['time'] <= ms][-1]; im = Image.open((d / p['file']).resolve()).convert('RGB'); dr = ImageDraw.Draw(im)
        for x1, y1, x2, y2 in cover.get(n, []): dr.rectangle((x1, y1, x2, y2), fill=im.getpixel((x2 + 4, (y1 + y2) // 2)))
        g = out / f"{n}{'가림' if n in cover else ''}.webp"; im.save(g, quality=90, method=5); print(g.name, im.size, Path(p['file']).name)

def spots(f, name, words):
    m, no, _ = script(f); d, t, ms = take(no, m.SHOTS[name]); L = [x for x in t['textmap'] if x['rec'] <= ms + 1] or t['textmap'][:1]; items = json.loads((d / L[-1]['file']).read_text(encoding='utf-8'))['items']; print('글 지도', L[-1]['rec'], '· 낱장', ms)
    for w in words:
        for i in items:
            if w in i['text']: x, y, a, b = i['box']; print(f"「{w}」 ({x:.0f}, {y:.0f}, {x + a:.0f}, {y + b:.0f}) {i.get('where')} | {i['text'][:90]}")

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    c = sys.argv[1:]
    if c[:1] == ['찾기'] and len(c) == 4: find(Path(c[1]), Path(c[2]), Path(c[3]))
    elif c[:1] == ['시각'] and len(c) > 3:
        Path(c[2]).mkdir(parents=True, exist_ok=True)
        got = [(x.rsplit('=', 1) if '=' in x else (x, x)) for x in c[3:]]; w, h, cols = 640, 360, 4; s = Image.new('RGB', (cols * w, -(-len(got) // cols) * h), 'white')
        for i, (n, t) in enumerate(got):
            f = Path(c[2]) / f'{n}.webp'
            if not f.is_file(): grab(Path(c[1]), float(t), f)
            im = Image.open(f).resize((w, h), Image.LANCZOS); d = ImageDraw.Draw(im); d.rectangle((0, 0, 92, 22), fill='#ffe14d'); d.text((6, 4), n, fill='black'); s.paste(im, (i % cols * w, i // cols * h))
        o = Path(f'{Path(c[2])}_늘어놓음_{got[0][0]}.jpg'); s.save(o, quality=85); print(o, s.size)
    elif c[:1] == ['말'] and len(c) > 1: said(Path(c[1]), c[2:])
    elif c[:1] == ['눈금'] and len(c) > 3: ruler(c[1], float(c[2]), c[3:])
    elif c[:1] == ['가림'] and len(c) > 3 and Path(c[1]).resolve() != Path(c[2]).resolve(): hide(c[1], c[2], c[3:])
    elif c[:1] == ['훑기'] and len(c) == 6: sheet(Path(c[1]), Path(c[2]), *map(float, c[3:]))
    elif c[:1] == ['낱장'] and len(c) > 1: stills(c[1], c[2:])
    elif c[:1] == ['글자리'] and len(c) > 3: spots(c[1], c[2], c[3:])
    else: raise SystemExit(__doc__)
