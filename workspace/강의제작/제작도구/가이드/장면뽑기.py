"""가이드에 쓸 깨끗한 화면을 실습 영상에서 뽑는다. 옛 가이드 사진에는 빨간 네모가, 게시 영상에는 강조 선이 그려져 있어, 강조가 없는 순간의 프레임을 찾는다.

<py> 장면뽑기.py 찾기 <영상.mp4> <옛 사진 폴더> <나갈 폴더>    옛 사진마다 영상에서 같은 화면을 찾아 강조가 가장 적은 프레임을 <사진 이름>.webp로 뽑는다. 초 · 차이 · 남은 빨강을 찍는다
                                                              (차이가 8을 넘거나 빨강이 남으면 그 장면은 눈으로 보고 `시각`으로 다시 뽑는다. 잘라 낸 사진은 찾지 못한다. 41분 영상 · 사진 125장에 8분 걸린다)
<py> 장면뽑기.py 시각 <영상.mp4> <나갈 폴더> <이름>=<초> …     그 초의 프레임을 뽑는다
<py> 장면뽑기.py 훑기 <영상.mp4> <나갈.jpg> <시작초> <끝초> <간격초>   그 구간을 바둑판 한 장으로 본다(칸마다 초를 적는다)
ffmpeg는 WinGet 설치 자리에서 찾는다."""
import glob, os, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

BIN = next(iter(glob.glob(os.path.expandvars(r'%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg_*\ffmpeg-*\bin\ffmpeg.exe'))), None) or 'ffmpeg'
W, H, FPS, CHUNK = 256, 144, 2, 400   # 찾기는 작은 그림으로 견주고, 한 번에 CHUNK장씩만 읽는다 — 41분 영상을 통째로 올리면 메모리가 모자라 멈췄다
def frames(video, *pre, vf=f'fps={FPS},scale={W}:{H}', size=(W, H)):
    raw = subprocess.run([BIN, '-v', 'error', *pre, '-i', str(video), '-vf', vf, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, size[1], size[0], 3)
def grab(video, sec, out):
    tmp = out.with_suffix('.tmp.png'); subprocess.run([BIN, '-v', 'error', '-y', '-ss', f'{sec:.3f}', '-i', str(video), '-frames:v', '1', str(tmp)], check=True)
    Image.open(tmp).convert('RGB').save(out, quality=90, method=6); tmp.unlink()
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

if __name__ == '__main__':
    c = sys.argv[1:]
    if c[:1] == ['찾기'] and len(c) == 4: find(Path(c[1]), Path(c[2]), Path(c[3]))
    elif c[:1] == ['시각'] and len(c) > 3:
        Path(c[2]).mkdir(parents=True, exist_ok=True)
        for x in c[3:]: n, t = x.rsplit('=', 1); grab(Path(c[1]), float(t), Path(c[2]) / f'{n}.webp'); print(n, t)
    elif c[:1] == ['훑기'] and len(c) == 6: sheet(Path(c[1]), Path(c[2]), *map(float, c[3:]))
    else: raise SystemExit(__doc__)
