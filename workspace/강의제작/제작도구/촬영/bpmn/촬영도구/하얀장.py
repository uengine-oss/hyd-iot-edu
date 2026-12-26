# -*- coding: utf-8 -*-
"""녹화한 take에서 온통 하얗게 번쩍인 순간(0.01 ~ 0.06초)을 찾고, 다시 찍지 않고 고친 사본을 만든다. 찍기.sh가 구간마다 찾기를 부른다.
쓰는 법: <py> 하얀장.py <take …>                       찾기 — 언제 · 어느 큐 · 몇 ms인지 찍는다(없으면 아무것도 찍지 않는다)
        <py> 하얀장.py 고침 <take …> [--둠 <큐,…>] [--보기]   사본 만들기 — 이름은 R1f-4 → R1h-4(글자가 없으면 h를 붙인다). 원본은 그대로 두고 프레임은 하드 링크로 잇는다
        <py> 하얀장.py 고침 <take> --비침 <ms,…>              창 사진이 다른 창 사진으로 바뀔 때 앞 사진이 먼저 사라져 뒤 화면이 0.25초쯤 비친 자리도 같은 길로 고친다(때 = 비치기 시작한 장의 ms)
  · 같은 화면이 한 번 깜빡인 것은 하얀 장을 빼서 앞 화면이 이어지게 하고, 새 사진이 흰색에서 떠오른 것은 앞 화면에서 서서히 바뀌게 섞는다.
  · bpmn.io의 새 그림 페이지처럼 진짜 페이지가 처음 열리는 순간은 학생 화면에서도 하얗다 — 그 큐는 --둠으로 남긴다.
2026-12-26에 열 편에서 45곳이 나왔다(사진이 다 풀리기 전에 층.mjs가 흰 칸을 먼저 깔았다). 층.mjs를 고친 뒤로는 나오지 않아야 한다."""
import json, os, re, shutil, sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8'); sys.path.insert(0, str(Path(__file__).resolve().parents[2] / '포털/촬영도구'))
from common import tool
W = Path(tool('bpmn').work); 하얀크기 = 12524      # 온통 흰 1920×1080 장의 JPEG 크기는 늘 이 값이다(그림을 풀지 않고 찾는다)


def 하얀가(k, f): return os.path.getsize(W / k / f['file']) == 하얀크기


def 찾기(k):
    t = json.loads((W / k / 'timing.json').read_text(encoding='utf-8')); F = t['frames']; out = []; i = 0
    while i < len(F):
        if not 하얀가(k, F[i]): i += 1; continue
        j = i
        while j + 1 < len(F) and 하얀가(k, F[j + 1]): j += 1
        끝 = F[j + 1]['time'] if j + 1 < len(F) else t['duration']; 큐 = next((a['id'] for a in reversed(t['actions']) if a.get('time', 0) - 1900 <= F[i]['time']), '-')
        out.append(dict(큐=큐, 때=F[i]['time'], ms=끝 - F[i]['time'], 첫=i, 끝=j)); i = j + 1
    return out, t


def 고침(k, 둠, 보기, 비침=()):
    import numpy as np
    from PIL import Image
    def 열기(f): return np.asarray(Image.open(W / k / f['file']).convert('RGB'), dtype=np.float32)
    def 짙기(f, 끝, 밑=255): b = 밑 - 끝; return float(((밑 - f) * b).sum() / max(1.0, (b * b).sum()))      # 밑바탕(흰색이나 비친 화면) 위에서 얼마나 떠올랐나(0 ~ 1)
    자리, t = 찾기(k); F = t['frames']; 뺄 = set(); 바꿀 = {}; 기록 = []
    for x in 자리:
        if x['큐'] in 둠 or x['첫'] == 0 or x['끝'] + 1 >= len(F): print(k, x['큐'], '그대로 둠'); continue
        t1 = F[x['끝'] + 1]['time']; 뒤 = [m for m in range(x['끝'] + 1, len(F)) if F[m]['time'] <= t1 + 450]; 끝 = 열기(F[뒤[-1]]); a = [짙기(열기(F[m]), 끝) for m in 뒤]; 뺄.update(range(x['첫'], x['끝'] + 1))
        다온 = next((n for n, v in enumerate(a) if v >= .985), len(a)); 떠오름 = a[0] < .2 and all(b >= c - .02 for c, b in zip(a[:다온], a[1:다온 + 1]))      # 떠오른 것은 짙기가 0 가까이에서 줄곧 는다. 아니면 같은 화면(굴러가는 중일 수도 있다)이 깜빡인 것이다
        if 떠오름:
            앞 = 열기(F[x['첫'] - 1]); 바꿀.update({m: np.clip(앞 * (1 - v) + 끝 * v, 0, 255).astype(np.uint8) for m, v in zip(뒤[:다온], a)})
        기록.append(f"{'앞화면에서녹임' if 떠오름 else '깜빡임뺌'}:{x['큐']}"); print(k, x['큐'], f"{x['때'] / 1000:.2f}초", f'앞 화면에서 녹임 {다온}장' if 떠오름 else '깜빡임 뺌')
    for 때 in 비침:      # 앞 사진이 사라지고 뒤 화면이 드러난 첫 장을 밑바탕으로 보고, 앞 화면에서 새 화면으로 바로 섞는다
        i = min(range(1, len(F)), key=lambda n: abs(F[n]['time'] - 때)); 앞, 밑 = 열기(F[i - 1]), 열기(F[i])
        if np.abs(앞 - 밑).mean() < 1.5: raise SystemExit(f'{k} {때:.0f}ms: 그 장에서 화면이 바뀌지 않는다')
        뒤 = [m for m in range(i, len(F)) if F[m]['time'] <= F[i]['time'] + 450]; 끝 = 열기(F[뒤[-1]]); a = [짙기(열기(F[m]), 끝, 밑) for m in 뒤]; 다온 = next((n for n, v in enumerate(a) if v >= .985), len(a))
        if a[0] > .05 or 다온 == len(a) or any(y < x - .03 for x, y in zip(a[:다온], a[1:다온 + 1])): raise SystemExit(f'{k} {때:.0f}ms: 뒤 화면이 비쳤다가 새 화면이 떠오르는 자리가 아니다 — 짙기 {[round(v, 2) for v in a[:12]]}')
        바꿀.update({m: np.clip(앞 * (1 - v) + 끝 * v, 0, 255).astype(np.uint8) for m, v in zip(뒤[:다온], a)}); 큐 = next((x['id'] for x in reversed(t['actions']) if x['time'] <= F[i]['time']), '-'); 기록.append(f'비침녹임:{큐}'); print(k, 큐, f"{F[i]['time'] / 1000:.2f}초 뒤 화면이 비친 {다온}장을 앞 화면에서 녹임")
    if 보기 or not 기록: return
    새 = re.sub(r'-R(\d+)[a-z]?-', r'-R\1h-', k); dst = W / 새
    if 새 == k or dst.exists(): raise SystemExit(f'{새}: 이미 있다')
    (dst / 'frames').mkdir(parents=True); G = []; c = 0
    for m, f in enumerate(F):
        if m in 뺄: continue
        f = dict(f)
        if m in 바꿀: c += 1; f['file'] = f'frames/녹임_{c:03d}.jpg'; Image.fromarray(바꿀[m]).save(dst / f['file'], quality=93)
        elif not (dst / f['file']).exists(): os.link(W / k / f['file'], dst / f['file'])
        G.append(f)
    t['frames'] = G; t['하얀장고침'] = {'원본': k, '고침': 기록}
    for f in (W / k).iterdir():
        if f.name not in ('frames', 'timing.json', 'frames.jsonl', 'partial.json', '이음새.jpg', '이음새.json', '이음새.txt'): (shutil.copytree if f.is_dir() else shutil.copy2)(f, dst / f.name)
    (dst / 'timing.json').write_text(json.dumps(t, ensure_ascii=False), encoding='utf-8'); run = W / f'run-{k}-record.mjs'
    if run.exists(): shutil.copy2(run, W / f'run-{새}-record.mjs')
    남음 = [x for x in 찾기(새)[0] if x['큐'] not in 둠]; print('  →', 새, f'장 {len(F)} → {len(G)}'); assert not 남음, 남음


if __name__ == '__main__':
    A = sys.argv[1:]; 비침 = [float(v) for v in A.pop(A.index('--비침') + 1).split(',')] if '--비침' in A else []; 둠 = set(A.pop(A.index('--둠') + 1).split(',')) if '--둠' in A else set(); takes = [a for a in A if not a.startswith('--') and a != '고침']
    if not takes: raise SystemExit(__doc__)
    for k in takes:
        if '고침' in A: 고침(k, 둠, '--보기' in A, 비침)
        else: [print(f"하얗게 번쩍임 {k} {x['큐']} {x['때'] / 1000:.2f}초 {x['ms']:.0f}ms") for x in 찾기(k)[0]]
