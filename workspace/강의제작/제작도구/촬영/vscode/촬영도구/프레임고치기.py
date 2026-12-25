"""합치기 앞에, 화면이 잠깐 잘못 그려진 프레임을 멀쩡한 장으로 바꾼다. 그림 파일은 손대지 않고 묶은 take의 timing.json이 가리키는 장만 바꾼다.
언제: 묶은 take를 takes.txt에 쓰고 기다림줄이기.py까지 돌린 뒤 · 합성 앞에. 구간을 다시 묶으면 timing.json이 새로 쓰이니 그때마다 다시 한다.
사용(이 폴더에서): PYTHONUTF8=1 <py> 프레임고치기.py <편> … [--셈만]        (편 = ../합성/의 폴더 이름, --셈만은 바꿀 장만 찍는다)
하는 일
 - 결과 화면 구간(`- 페이지: 1`, Neo4j Browser는 뺀다)에서, 굴리는 동안 아직 그려지지 않아 비는 띠를 스스로 찾아 바로 앞 장으로 바꾼다 — 카드 바깥까지 하얀 띠이거나,
   카드 자리가 바탕색으로 빈 줄이 앞뒤에 멈춘 화면보다 20줄(270줄 가운데) 넘게 많은 장. 4회차 여덟 편에서 이렇게 잡힌 장은 눈으로 보면 0.1초쯤 하얗게 번쩍하던 자리다.
 - 눈으로 찾은 장은 편 폴더의 프레임고침.json에 적어 두면 함께 바꾼다. 장 번호는 찍은 take의 frames/ 파일 번호다.
     {"앞장": {"<찍은 take>": [번호, …]},                    바로 앞 장으로 — 잠깐 뜬 오류 칸처럼 한두 장만 다른 것
      "뒷장": {"<찍은 take>": {"<번호>": <새 번호>}},          같은 화면이 다 그려진 뒤의 장으로 — 멈춘 화면에 빈 네모가 남은 것
      "대신": {"<찍은 take>": "<고친 그림을 둔 take>"}}        그 구간 전체를 고친 그림으로 — 녹화 때 실패한 실행이 터미널에 남은 것
바꾼 장은 timing.json의 「프레임고침」에 [번호, 원래, 새것]으로 남는다."""
import json, os, re, sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.stdout.reconfigure(encoding='utf-8')
from common import WORK
EPS = Path(__file__).resolve().parent.parent / '합성'


def 잰(p):
    """(카드 바깥까지 하얀 줄 수, 카드 자리가 바탕색으로 빈 줄 수) — 270줄로 줄인 그림에서."""
    im = Image.open(p); im.draft('RGB', (480, 270)); a = np.asarray(im.convert('RGB').resize((480, 270)), int)
    g = a.mean(axis=2) >= 252.5; 하얀 = (g[:, 15:75].mean(axis=1) > .9) | (g[:, 405:465].mean(axis=1) > .9)
    안 = a[:, 90:390]; 빈 = (np.abs(안 - np.array([241, 244, 249])).sum(axis=2) < 9) | (안.min(axis=2) >= 253)
    return int(하얀.sum()), int((빈.mean(axis=1) > .97).sum())


def 고치기(d, 결과화면, 표, base):
    """timing.json의 frames를 고치고 [번호, 원래, 새것] 목록을 돌려준다. base는 그 take 폴더다."""
    fr = sorted(d['frames'], key=lambda x: x['sourceTimestamp']); 자리 = [Path(os.path.normpath(base / x['file'])) for x in fr]; 고침, 앞 = [], None
    머묾 = [(fr[i + 1]['sourceTimestamp'] - x['sourceTimestamp'] if i + 1 < len(fr) else 9) >= .2 for i, x in enumerate(fr)]
    본 = {q: 잰(q) for q in dict.fromkeys(자리)} if 결과화면 else {}
    for i, x in enumerate(fr):
        q = 자리[i]; src, n = q.parts[-3], int(re.sub(r'\D', '', q.stem) or -1); 새 = None
        if src in 표.get('대신', {}): 새 = x['file'].replace(f'{src}/', f"{표['대신'][src]}/")
        elif str(n) in 표.get('뒷장', {}).get(src, {}): 새 = re.sub(r'\d{6}(?=\.jpg$)', f"{표['뒷장'][src][str(n)]:06}", x['file'])
        if 새:
            if 새 == x['file']: raise SystemExit(f'{src} {n}장: 바꿀 자리를 찾지 못했다 — {x["file"]}')
            고침.append([n, x['file'], 새]); x['file'] = 앞 = 새; continue
        나쁨 = n in 표.get('앞장', {}).get(src, ())
        if 결과화면:
            하얀, 빈 = 본[q]; 나쁨 |= 하얀 > 12
            if not 머묾[i]:
                둘 = [next((본[자리[j]][1] for j in 줄 if 머묾[j]), 270) for 줄 in (range(i - 1, -1, -1), range(i + 1, len(fr)))]
                나쁨 |= 빈 > max(둘) + 20
        if 나쁨 and 앞: 고침.append([n, x['file'], 앞]); x['file'] = 앞
        elif not 나쁨: 앞 = x['file']
    return 고침


def main(argv):
    편, 셈만 = [a for a in argv if a[0] != '-'], '--셈만' in argv
    if not 편: raise SystemExit(__doc__)
    for ep in 편:
        글 = (EPS / ep / '단계표.md').read_text(encoding='utf-8'); f = EPS / ep / '프레임고침.json'; 표 = json.loads(f.read_text(encoding='utf-8')) if f.is_file() else {}; 모두 = 0
        결과 = {m[1] for m in re.finditer(r'(?ms)^### 구간 (\S+)\n(.*?)(?=^### |^## |\Z)', 글) if '- 페이지: 1' in m[2] and 'Browser' not in m[2]}
        for t in [l.strip() for l in (EPS / ep / 'takes.txt').read_text(encoding='utf-8').splitlines() if l.strip() and l[0] not in '#=?']:
            구간 = re.search(r'-([a-z]{2}-\d\d[a-z]?)(?:-[가-힣]+)*$', t)[1]; j = WORK / t / 'timing.json'; d = json.loads(j.read_text(encoding='utf-8')); 고침 = 고치기(d, 구간 in 결과, 표, WORK / t)
            if not 고침: continue
            모두 += len(고침); print(t, '바꾼 장', [n for n, *_ in 고침], flush=True)
            if not 셈만: d['프레임고침'] = d.get('프레임고침', []) + 고침; j.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding='utf-8', newline='\n')
        print('==', ep, 모두, '장' + (' (셈만)' if 셈만 else ''))


if __name__ == '__main__': main(sys.argv[1:])
