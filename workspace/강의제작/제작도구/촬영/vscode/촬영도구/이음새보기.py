"""이음새마다 앞 take의 쓰는 끝 직전 화면과 뒤 take의 첫 화면을 견준다 — 이음새를 그냥 이을지, 겹쳐 녹일지, 길잡이로 넘길지 고르기 전에(영상 V-5, 촬영준비 길 7).
사용(Git Bash, 이 폴더에서): PYTHONUTF8=1 <py> 이음새보기.py <편 폴더 | take 목록 파일> <그림 폴더>
  편 폴더면 그 안의 takes.txt를 읽는다(꼴은 common.py read_takes — `=<엮기 json>` 줄은 그 json의 take, `?` 줄은 건너뛴다). `<take>:<ms>`는 encode.py처럼 그 ms까지만 쓴 것으로 본다.
찍는 것: 번호, 앞 → 뒤, 창(VS Code | 결과), 다른 화소(>40), 앞 끝 0.2초 · 뒤 첫 0.2초 동안 화면이 바뀌었나(점 수), 다른 자리 상자.
그림: <그림 폴더>/<번호>_<앞>__<뒤>.jpg — 위: 앞 take 끝 · 뒤 take 첫 화면(다른 자리에 빨간 상자), 아래: 다른 자리를 원래 크기로."""
import json, re, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
sys.stdout.reconfigure(encoding='utf-8')
from common import WORK as W, read_takes

if len(sys.argv) != 3:
    sys.exit(__doc__)
src, out = Path(sys.argv[1]), Path(sys.argv[2])
specs = []
for n, kind, v in read_takes(src / 'takes.txt' if src.is_dir() else src):
    if kind == '엮기':
        v = json.loads(v.read_text(encoding='utf-8'))['take']
    if kind != '빈자리':
        specs.append(v)
out.mkdir(parents=True, exist_ok=True)
cut_at = {s.partition(':')[0]: float(s.partition(':')[2]) for s in specs if s.partition(':')[2]}
takes = [s.partition(':')[0] for s in specs]
lab = lambda s: re.sub(r'^r\d{4}[a-z]?-', '', s)   # 그림 이름 · 줄 머리: 녹화 날짜 머리(r1201d-)만 뗀다(wv05-r1 · wv06a-b1은 그대로)

def frames(seg):
    t = json.loads((W / seg / 'timing.json').read_text(encoding='utf-8'))
    end = cut_at.get(seg) or (t.get('result') or {}).get('cut') or t['duration']
    fr = sorted(t['frames'], key=lambda f: f['sourceTimestamp'])
    pre = [f for f in fr if f['sourceTimestamp'] * 1000 - t['start'] <= 0]
    fr = fr[max(0, len(pre) - 1):]
    xs = [(f['file'], max(0.0, f['sourceTimestamp'] * 1000 - t['start'])) for f in fr]
    return [k for k in xs if k[1] < end], end

def at(fs, x):
    return [f for f, y in fs if y <= x][-1] if fs[0][1] <= x else fs[0][0]

def win(seg):
    u = json.loads((W / seg / 'end-state.json').read_text(encoding='utf-8'))['url']
    return '결과' if 'result.html' in u or u.startswith('file:') else 'VS Code'

def g(seg, f):
    return np.asarray(Image.open(W / seg / f).convert('L'), np.int16)

for i, (a, b) in enumerate(zip(takes, takes[1:]), 1):
    fa, ea = frames(a); fb, eb = frames(b)
    A1, A0 = at(fa, ea - 1), at(fa, ea - 200)
    B0, B1 = fb[0][0], at(fb, 200)
    ia, ib = g(a, A1), g(b, B0)
    d = np.abs(ia - ib) > 40
    ys, xs = np.nonzero(d)
    box = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())) if len(ys) else None
    sa = int((np.abs(g(a, A0) - ia) > 40).sum()); sb = int((np.abs(g(b, B1) - ib) > 40).sum())
    print(f"{i:02} {lab(a)} → {lab(b)}  창 {win(a)}→{win(b)}  다른 화소 {len(ys)}  자리 {box}  앞끝0.2초 {sa} · 뒤첫0.2초 {sb}")
    sheet = Image.new('RGB', (1920, 1100), 'white')
    for k, (s, f) in enumerate(((a, A1), (b, B0))):
        sheet.paste(Image.open(W / s / f).convert('RGB').resize((960, 540)), (k * 960, 10 + 0))
    if box:
        dr = ImageDraw.Draw(sheet); k = 960 / ia.shape[1]
        dr.rectangle((960 + box[0] * k, 10 + box[1] * k, 960 + box[2] * k, 10 + box[3] * k), outline='red', width=3)
        x0, y0, x1, y1 = box; cx, cy = (x0 + x1) // 2, (y0 + y1) // 2      # 아래: 다른 자리를 원래 크기로
        x0, y0 = max(0, min(cx - 480, ia.shape[1] - 960)), max(0, min(cy - 270, ia.shape[0] - 540))
        for k, (s, f) in enumerate(((a, A1), (b, B0))):
            sheet.paste(Image.open(W / s / f).convert('RGB').crop((x0, y0, x0 + 960, y0 + 540)), (k * 960, 555))
    sheet.save(out / f"{i:02}_{lab(a)}__{lab(b)}.jpg", quality=85)
