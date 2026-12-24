"""편의 take를 하나씩 모두 맞춰 보고(산 음성 또는 글자 수 어림) 걸리는 곳을 한 번에 늘어놓는다 — 굽지 않는다.
언제: 음성을 산 뒤나 한 문장을 바꿔 끼운 뒤, `기다림줄이기.py` · `합성.py` 앞에. 합성은 처음 걸린 take에서 멈춰, 걸린 곳이 여럿이면 한 번에 하나씩만 보인다.
사용: <py> 모두맞추기.py <편 폴더 이름> [--음성] [구간 …]      예: 모두맞추기.py 통합_06_04 --음성 sv-04b sv-10a   (--음성이 없으면 음성을 사기 전 어림으로 맞춘다)
찍는 것: ✗ 맞추기가 멈춘 take와 까닭 · 늦음(화면이 그 구절보다 1.5초 넘게 늦게 선 자리) · 앞머리(첫 말 앞 5초 넘는 틈) · 빈틈(기다림이 아닌데 말이 2.6초 넘게 빈 자리) · 편 길이 어림.
  늦음이 말이 끝난 뒤의 「터미널 맨 아래로」처럼 짚는 말이 없는 조작이면 고칠 것이 아니다 — 그 자리의 화면을 보고 가린다."""
import json, shutil, sys
from pathlib import Path
V = Path(__file__).resolve().parents[1]; ROOT = V.parents[4]; sys.dont_write_bytecode = True
from 맞춤 import 맞추기, 맞춤오류, WORK
from 닻셈 import 셈오류
sys.stdout.reconfigure(encoding='utf-8')
e = sys.argv[1]; d = V / '합성' / e
if not (d / 'takes.txt').is_file(): sys.exit(f'{d}: takes.txt가 없다 — 편 폴더 이름을 준다(합성/ 아래)')
q = ROOT / json.loads((d / '편.json').read_text(encoding='utf-8'))['큐']
rest = [a for a in sys.argv[2:] if a != '--음성']; bad = 0; total = 0
for t in (d / 'takes.txt').read_text(encoding='utf-8').split('\n'):
    t = t.strip()
    if not t or t[0] in '#=?' or rest and not any(t.endswith('-' + r) or f'-{r}-' in t for r in rest): continue
    o = f'시험맞_{t}'; shutil.rmtree(WORK / o, ignore_errors=True)
    try: rec = 맞추기(t, o, [q], 어림='--음성' not in sys.argv)
    except (맞춤오류, 셈오류, SystemExit) as x: bad += 1; print('✗', t, '|', str(x)[:420]); shutil.rmtree(WORK / o, ignore_errors=True); continue
    j = json.loads((WORK / o / 'timing.json').read_text(encoding='utf-8')); m = json.loads((WORK / o / '맞춤.json').read_text(encoding='utf-8'))['닻']; A = j['actions']; end = j['result'].get('cut') or j['duration']; total += end
    for r in m:
        if r['kind'] in ('first_op', 'phrase', 'commit') and r.get('target') is not None and r['out'] < end and r['out'] - r['target'] > 1500: print(f"  늦음 {(r['out'] - r['target']) / 1000:.1f}초 {t} {r['cue']} {r['kind']} rec {r['rec']:.0f} | {r['why'][:70]}")
    if A and A[0]['time'] > 5000: print(f"  앞머리 {A[0]['time'] / 1000:.1f}초 {t}")
    for i, a in enumerate(A):
        s = a['time'] + a['duration']; n = A[i + 1]['time'] if i + 1 < len(A) else end
        if n - s > 2600 and not any(x['kind'] in ('wait_start', 'answer_done') and s - 50 <= (x.get('out') or -1) <= n + 50 for x in m): print(f"  빈틈 {(n - s) / 1000:.1f}초 {t} {a['id']} 뒤")
    shutil.rmtree(WORK / o, ignore_errors=True)
print(e, '걸림', bad, '· 길이', f'{total / 60000:.1f}분')
sys.exit(1 if bad else 0)
