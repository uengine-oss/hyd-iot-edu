# -*- coding: utf-8 -*-
"""찍은 take에 글상자를 하나 얹은 사본을 만든다(다시 찍지 않는다). 학생 화면에서는 말만으로 막힐 수 있는 자리를 녹화한 뒤에 알았을 때 쓴다 — 말 · 조작 · 강조는 그대로다.
쓰는 법: <py> 글상자얹기.py <take> <새 take> <때>-<때> <x>,<y> "<제목>" "<줄>" ["<줄>" …] [--바로] [--바탕 <때>]      때는 그 take의 ms, x · y는 프레임 px(1920×1080). 모양은 층.mjs의 글상자 그대로다
  · --바로: 서서히 나타나지 않고 바로 뜬다(줄이 하나씩 느는 글상자의 둘째 · 셋째 줄)
  · --바탕 <때>: 그 자리를 그때의 화면으로 되돌린 뒤 얹는다 — 찍힌 글상자의 글을 바꾸거나 새 모양으로 다시 그릴 때(그때 = 글상자가 뜨기 바로 앞)
  · --지움 <x>,<y>,<폭>,<높이>: --바탕과 함께. 찍힌 글상자를 다른 자리로 옮길 때 옛 자리도 그때의 화면으로 되돌린다(그림자까지 넉넉히)
  · 그동안의 프레임마다 글상자를 얹고, 처음 0.2초는 서서히 나타나게 장을 더한다. 화면이 서 있는 동안에도 켜지는 때와 꺼지는 때에 장이 들어간다.
  · 하얀장.py나 시간고침.py로 만든 사본에도 쓴다. 원본은 그대로 두고 나머지 프레임은 하드 링크로 잇는다."""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image
sys.stdout.reconfigure(encoding='utf-8'); 여기 = Path(__file__).resolve().parent; sys.path.insert(0, str(여기.parents[1] / '포털/촬영도구'))
from common import tool
A = sys.argv[1:]; 바로 = '--바로' in A and not A.remove('--바로'); 바탕때 = float(A.pop(A.index('--바탕') + 1)) if '--바탕' in A else None
if 바탕때 is not None: A.remove('--바탕')
지움 = [int(v) for v in A.pop(A.index('--지움') + 1).split(',')] if '--지움' in A else None
if 지움: A.remove('--지움')
if 지움 and 바탕때 is None: raise SystemExit('--지움은 --바탕과 함께 준다')
if len(A) < 6: raise SystemExit(__doc__)
k, 새, 때, 자리, 제목, *줄 = A; W = Path(tool('bpmn').work); a, z = map(float, 때.split('-')); x, y = map(int, 자리.split(',')); dst = W / 새
if dst.exists(): raise SystemExit(f'{새}: 이미 있다')
배율 = json.loads((W / k / 'pointer-start.json').read_text(encoding='utf-8')).get('scale', 1.25)
with tempfile.TemporaryDirectory(prefix='hyd글상자_') as d:
    (Path(d) / 'j.json').write_text(json.dumps(dict(배율=배율, 제목=제목, 줄=줄, 옵션=dict(x=x, y=y)), ensure_ascii=False), encoding='utf-8'); subprocess.run(['node', str(여기 / '글상자그림.mjs'), str(Path(d) / 'j.json'), d], check=True)
    흰, 검 = (np.asarray(Image.open(Path(d) / f'{n}.png').convert('RGB'), dtype=np.float32) for n in 'wb')
비침 = np.clip(1 - (흰 - 검).mean(axis=2) / 255, 0, 1); ys, xs = np.where(비침 > .004); Y0, Y1, X0, X1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1      # 그림자까지
α, 색 = 비침[Y0:Y1, X0:X1, None], 검[Y0:Y1, X0:X1]      # 검은 바탕의 값 = 색 × 비침
t = json.loads((W / k / 'timing.json').read_text(encoding='utf-8')); F = sorted(t['frames'], key=lambda f: f['time']); (dst / 'frames').mkdir(parents=True); G = []; n = 0; 앞 = None
if a < 0 or z > t['duration'] or z - a < 1000: raise SystemExit('때가 take 밖이거나 1초가 안 된다')


온바탕 = None if 바탕때 is None else np.asarray(Image.open(W / k / [f for f in F if f['time'] <= 바탕때][-1]['file']).convert('RGB'), dtype=np.float32); 바탕 = None if 온바탕 is None else 온바탕[Y0:Y1, X0:X1]


def 얹기(f, 언제, 짙기):
    global n
    im = np.asarray(Image.open(W / k / f['file']).convert('RGB'), dtype=np.float32).copy()
    if 지움: gx, gy, gw, gh = 지움; im[gy:gy + gh, gx:gx + gw] = 온바탕[gy:gy + gh, gx:gx + gw]
    p = im[Y0:Y1, X0:X1] if 바탕 is None else 바탕; im[Y0:Y1, X0:X1] = p * (1 - α * 짙기) + 색 * 짙기; n += 1; 이름 = f'frames/글상자_{새}_{n:03d}.jpg'      # 겹쳐 얹을 때 앞 그림을 덮지 않게 사본 이름을 넣는다
    if (dst / 이름).exists(): raise SystemExit(f'{이름}: 앞서 얹은 장과 이름이 겹친다')      # 이어진 원본의 장까지 바뀐다
    Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)).save(dst / 이름, quality=93); return {**f, 'file': 이름, 'time': 언제, 'sourceTimestamp': f['sourceTimestamp'] + (언제 - f['time']) / 1000}


def 그대로(f, 언제=None):
    if not (dst / f['file']).exists(): os.link(W / k / f['file'], dst / f['file'])
    elif not os.path.samefile(W / k / f['file'], dst / f['file']): raise SystemExit(f"{f['file']}: 새로 그린 장과 이름이 겹쳤다")
    return dict(f) if 언제 is None else {**f, 'time': 언제, 'sourceTimestamp': f['sourceTimestamp'] + (언제 - f['time']) / 1000}


마디 = [a] if 바로 else [a + 33 * i for i in range(7)]; 더한 = len(마디) + 1; 뒤 = []; 짙 = lambda 언제: 1.0 if 바로 else min(1.0, max(0.12, (언제 - a) / 200))
for f in F:
    if f['time'] < a: G.append(그대로(f)); 앞 = f
    elif f['time'] < z:
        while 마디 and 마디[0] <= f['time']: 언제 = 마디.pop(0); G.append(얹기(앞, 언제, 짙(언제)))
        G.append(얹기(f, f['time'], 짙(f['time']))); 앞 = f
    else: 뒤.append(f)
while 마디: 언제 = 마디.pop(0); G.append(얹기(앞, 언제, 짙(언제)))
G.append(그대로(앞, z)); G += [그대로(f) for f in 뒤]      # 꺼지는 때에 원래 화면으로 돌아온다
G.sort(key=lambda f: f['time']); assert len(G) == len(F) + 더한 and G[0]['time'] >= 0, (len(F), len(G)); t['frames'] = G; t['글상자얹기'] = dict(원본=k, 때=때, 자리=자리, 제목=제목, 줄=줄)
for f in (W / k).iterdir():
    if f.name not in ('frames', 'timing.json', 'frames.jsonl', 'partial.json', '이음새.jpg', '이음새.json', '이음새.txt'): (shutil.copytree if f.is_dir() else shutil.copy2)(f, dst / f.name)
(dst / 'timing.json').write_text(json.dumps(t, ensure_ascii=False), encoding='utf-8'); run = W / f'run-{k}-record.mjs'
if run.exists(): shutil.copy2(run, W / f'run-{새}-record.mjs')
print(f'{새}: 글상자 {X1 - X0}×{Y1 - Y0}px · 얹은 장 {n} · 장 {len(F)} → {len(G)}')
