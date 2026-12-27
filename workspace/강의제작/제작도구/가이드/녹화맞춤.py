# -*- coding: utf-8 -*-
"""한 구간을 다시 찍은 뒤, 그 편 가이드의 사진을 새 녹화의 낱장으로 바꾼다. 사진 이름이 큐 id로 시작하는 편(bpmn.io · 포털로 찍은 편)에 쓴다.
지금 사진마다 같은 큐 안에서 가장 닮은 낱장을 찾는다(강조 선과 화살표는 합칠 때 얹으므로 낱장에는 없다).
  <py> 녹화맞춤.py <촬영 폴더 이름(bpmn)> <N-M> <take …> --그림 <폴더>            견주기만 한다. 많이 다른 것부터 나란히 놓은 그림을 남긴다
  … --바꿈 [--고름 이름=take@초 …]                                          고른 낱장으로 장면/<N-M>/을 바꾼다(고름은 맨 끝에)
다른 화소가 0.6%를 넘으면 눈으로 본다 — 값이나 시각만 바뀐 것인지, 다른 순간인지. 바꾼 뒤에는 상자미리보기.py로 상자가 글자를 비켜 가는지 본다. 창 사진(큐 id로 시작해도 녹화에 없는 것)은 --빼기 이름,이름 으로 건드리지 않는다."""
import json, re, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding='utf-8'); 여기 = Path(__file__).resolve().parent; a = sys.argv[1:]; 고름, 그림, 빼기 = {}, None, set()
if '--고름' in a: i = a.index('--고름'); 고름 = dict(x.split('=') for x in a[i + 1:]); a = a[:i]
if '--그림' in a: i = a.index('--그림'); 그림 = Path(a[i + 1]); del a[i:i + 2]
if '--빼기' in a: i = a.index('--빼기'); 빼기 = set(a[i + 1].split(',')); del a[i:i + 2]
바꿈 = '--바꿈' in a; a = [x for x in a if x != '--바꿈']
if len(a) < 3: sys.exit(__doc__)
W = 여기.parents[3] / '작업/촬영' / a[0]; 장면, takes = 여기 / '장면' / a[1], a[2:]; J = {t: json.loads((W / t / 'timing.json').read_text(encoding='utf-8')) for t in takes}; 큐 = {}
for t, j in J.items():
    A = j['actions']
    for x, 뒤 in zip(A, A[1:] + [None]): 큐[x['id']] = (t, max(0, x['time'] - 300), 뒤['time'] + 300 if 뒤 else j['duration'])


def 작게(p):
    im = Image.open(p); im.draft('L', (960, 540)); return np.asarray(im.convert('L').resize((480, 270), Image.BILINEAR), dtype=np.int16)


다름 = lambda p, q: float((abs(p - q) > 26).mean()) * 100      # noqa: E731
줄, 없음 = [], []
for f in sorted(장면.glob('*.webp')):
    m = re.fullmatch(r'([a-z]{2}\d{4})[a-z]?', f.stem)
    if not m or f.stem in 빼기: continue
    if f.stem in 고름: t, 초 = 고름[f.stem].split('@'); x = [v for v in J[t]['frames'] if v['time'] <= float(초) * 1000][-1]; 줄.append((다름(작게(f), 작게(W / t / x['file'])), f.stem, t, x)); continue
    if m[1] not in 큐: 없음.append(f.stem); continue
    t, 처음, 끝 = 큐[m[1]]; 지금, 앞, 견줌 = 작게(f), -999, []
    for x in J[t]['frames']:                                                # 0.12초마다 한 장
        if 처음 <= x['time'] <= 끝 and x['time'] - 앞 >= 120: 앞 = x['time']; 견줌.append((다름(지금, 작게(W / t / x['file'])), x))
    최소 = min(r for r, _ in 견줌); 같음 = [v for v in 견줌 if v[0] <= 최소 + .02]; r, x = 같음[len(같음) // 2]; 줄.append((r, f.stem, t, x))      # 닮은 것이 이어지면 그 한가운데
줄.sort(key=lambda v: -v[0])
for r, n, t, x in 줄: print(f"{r:6.2f}%  {n:9} {t} {x['time'] / 1000:7.2f}초 {x['file']}")
print(a[1], '사진', len(줄), '| 이 take들에 없는 큐', 없음 or '없음')
if 그림:
    그림.mkdir(parents=True, exist_ok=True); 글 = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 20); w, h = 940, 529
    for k in range(0, len(줄), 3):
        P = Image.new('RGB', (w * 2 + 12, (h + 30) * len(줄[k:k + 3])), 'white'); d = ImageDraw.Draw(P)
        for i, (r, n, t, x) in enumerate(줄[k:k + 3]):
            y = i * (h + 30); d.text((6, y + 3), f'{n}  지금 사진', font=글, fill=(120, 60, 20)); d.text((w + 18, y + 3), f"{n}  새 녹화 {t} {x['time'] / 1000:.1f}초 · 다른 화소 {r:.2f}%", font=글, fill=(20, 60, 140))
            for 자리, p in ((0, 장면 / f'{n}.webp'), (w + 12, W / t / x['file'])): P.paste(Image.open(p).convert('RGB').resize((w, h), Image.LANCZOS), (자리, y + 28))
        P.save(그림 / f'{a[1]}_{k // 3 + 1:02d}.jpg', quality=85)
    print('그림', 그림)
if 바꿈:
    for r, n, t, x in 줄: im = Image.open(W / t / x['file']).convert('RGB'); assert im.size == (1920, 1080), im.size; im.save(장면 / f'{n}.webp', quality=88, method=4)
    print('바꿈', len(줄))
