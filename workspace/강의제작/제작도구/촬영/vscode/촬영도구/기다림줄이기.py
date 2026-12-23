"""기다림줄이기 — 말이 끝난 뒤 Codex 답이나 명령이 끝나기만 기다리는 긴 자리를 찾아, 그 가운데를 덜어 낸 take를 만들고 takes.txt에 바꿔 쓴다. 다시 찍지 않는다.
언제: 음성을 사고 묶은 take를 takes.txt에 쓴 뒤 · 합성 앞에. 무엇을 자르고 무엇을 남기는지는 「영상」 「기다림」 — 말로 채운 기다림과 답이 화면에 차오르는 모습은 남긴다.
사용(Git Bash, 이 폴더에서): FFMPEG=<ffmpeg> PYTHONUTF8=1 <py> 기다림줄이기.py <편 폴더> [--셈만] [--만 <구간,…>]
  --만은 그 구간의 take만 다시 재고 나머지 줄은 그대로 둔다(몇 큐만 고친 뒤 — 편 하나를 다 재면 3 ~ 10분이 든다).
하는 일: takes.txt의 take마다 맞추기를 해 보고(음성 · 말시각이 있어야 한다), 말 · 조작 없이 기다리기만 하는 자리가 앞 남김 + 뒤 남김 + 덜 만큼(MIN)보다 길면 그 가운데를 덜어 낸다.
  앞 남김 = 말이 끝난 뒤(말이 없으면 보냄 · 엔터 뒤) START, 뒤 남김 = Codex 답은 답이 다 써지기까지 ANSWER(마지막 답은 5초 안에 써진다 — 4회차 실측), 터미널 명령은 RUN.
  결과 화면 구간의 첫머리(F5 뒤 맨 위로 올라가는 동안)가 HEAD보다 길면 그 굴림만 빨리 돌린다(「빠르게」) — 앞 결과의 아래쪽을 보던 만큼 올라가느라 말보다 6초까지 걸렸다(4회차 ie-10d).
  편 폴더 나눔.json에 「<take>-줄임」을 {"원래": <take>, "기다림": [[녹화 ms, 녹화 ms], …]}로 적고(그 이름에 이미 적힌 나눔 · 걷기 · 빠르게 · 건너뛰기는 둔다) 나눠걸기.py로 만든 뒤 takes.txt의 그 줄을 새 이름으로 바꾼다.
  나눔.json에 「<take>-줄임」이 손으로 적혀 있으면 덜 기다림이 없어도 만든다. 이미 있는 <take>-줄임 폴더는 지우고 다시 만든다(이 도구가 만든 이름만)."""
import json, shutil, subprocess, sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
from common import ROOT, WORK
from 맞춤 import 맞추기, 맞춤오류
HERE = Path(__file__).resolve().parent
START, ANSWER, RUN, MIN, HEAD = 4000, 7000, 4000, 4000, 1600


def 자리(take, q):
    """(덜 자리 [[a, b]] 녹화 ms, 빨리 돌릴 첫머리 [[a, b, 배]]) — 맞춘 take의 닻(out · rec)에서 기다림 끝 닻을 찾고, 그 앞 기다림에서 말이 끝난 때를 녹화 때로 되돌린다(기다리는 동안은 멈춤이 없어 둘이 나란하다)."""
    o = WORK / f'{take}-맞춤@줄임셈'; shutil.rmtree(o, ignore_errors=True); 맞추기(take, o.name, [q])
    t = json.loads((o / 'timing.json').read_text(encoding='utf-8')); src = json.loads((WORK / take / 'timing.json').read_text(encoding='utf-8')); shutil.rmtree(o)
    머리 = [x for x in src['anchors'] if x['rec'] < next((y['rec'] for y in src['anchors'] if y['kind'] == 'cue_start'), 0)]; 첫 = []
    if len(머리) > 1 and all(x['kind'] == 'settled' for x in 머리) and 머리[-1]['rec'] - 1300 > HEAD * 1.25: 첫 = [[1000, round(머리[-1]['rec'] - 300), round((머리[-1]['rec'] - 1300) / HEAD, 2)]]
    A = t['retimed']['anchors']; 말 = [(a['time'], a['time'] + (a.get('duration') or 0)) for a in t['actions'] if a.get('duration')]; out = []
    for n, a in enumerate(A):
        앞 = [x for x in A[:n] if x['kind'] not in ('settled', 'cue_start', 'op_end', 'speech_end')]
        if a['kind'] not in ('answer_done', 'settled') or not 앞 or 앞[-1]['kind'] not in ('submit', 'commit', 'wait_start'): continue
        if a['kind'] == 'settled' and A[n - 1]['kind'] == 'answer_done': continue
        s = 앞[-1]; 말끝 = max([s['out']] + [min(e, a['out']) for b, e in 말 if b < a['out']]); 처음 = 말끝 + START; 끝 = a['out'] - (ANSWER if a['kind'] == 'answer_done' and any(x['kind'] == 'submit' and x['rec'] >= s['rec'] - 5000 for x in A[:n]) else RUN)
        if 끝 - 처음 < MIN: continue
        ra, rb = a['rec'] - (a['out'] - 처음), a['rec'] - (a['out'] - 끝)
        ra = max(ra, s['rec'] + START, max([m['end'] for m in src['motions'] if m['start'] < rb] + [0]) + 50, max([x['rec'] for x in src['anchors'] if x['rec'] < rb - 1] + [0]) + 50)
        if rb - ra >= MIN: out.append([round(ra), round(rb)])
    return out, 첫


def main(argv):
    셈만 = '--셈만' in argv; 만 = None
    if '--만' in argv: k = argv.index('--만'); 만 = argv[k + 1].split(','); argv = argv[:k] + argv[k + 2:]
    ep = Path([a for a in argv if a != '--셈만'][0]); q = str(ROOT / json.loads((ep / '편.json').read_text(encoding='utf-8'))['큐']); f = ep / '나눔.json'
    J = json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}; L = (ep / 'takes.txt').read_text(encoding='utf-8').split('\n'); 합 = 0; 만들 = []
    for i, l in enumerate(L):
        t = l.strip()
        if not t or t[0] in '#=?': continue
        if t.endswith('-줄임'): t = t[:-3]
        if 만 and t.split('_', 1)[1].split('-', 1)[1] not in 만: continue
        new = t + '-줄임'; job = {k: v for k, v in J.get(new, {'원래': t}).items() if k != '기다림'}
        try: w, 첫 = 자리(t, q)
        except 맞춤오류 as e:
            if set(job) == {'원래', '나눔'} and not 셈만:      # 나눔만으로는 녹화 때가 바뀌지 않는다 — 나눔을 건 take에서 기다림을 잰다
                f.write_bytes((json.dumps({**J, new: job}, ensure_ascii=False, indent=1) + '\n').encode('utf-8')); shutil.rmtree(WORK / new, ignore_errors=True)
                subprocess.run([sys.executable, str(HERE / '나눠걸기.py'), str(ep), new], cwd=HERE, check=True, stdout=subprocess.DEVNULL); w, 첫 = 자리(new, q)
            else: print('✗', t, str(e)[:300]); L[i] = t; continue
        손 = [x for x in job.pop('빠르게', []) if x[0] != 1000]
        if 첫 or 손: job['빠르게'] = 첫 + 손
        if not w and len(job) == 1: J.pop(new, None); L[i] = t; continue
        if w: job['기다림'] = w; d = sum(b - a for a, b in w); 합 += d; print(f'{t}: 덜 {d / 1000:.0f}초', w)
        J[new] = job; L[i] = new; 만들.append(new)
    if 만 and (없 := [x for x in 만 if not any(l.strip().removesuffix('-줄임').endswith('-' + x) for l in L)]): raise SystemExit(f'{ep.name}/takes.txt에 없는 구간: {없}')
    print(f'{ep.name}: 덜 기다림 {합 / 60000:.1f}분 · 새 take {len(만들)}')
    if 셈만: return
    f.write_bytes((json.dumps(J, ensure_ascii=False, indent=1) + '\n').encode('utf-8')); (ep / 'takes.txt').write_bytes('\n'.join(L).encode('utf-8'))
    for n in 만들: shutil.rmtree(WORK / n, ignore_errors=True)
    if 만들: subprocess.run([sys.executable, str(HERE / '나눠걸기.py'), str(ep), *만들], cwd=HERE, check=True, stdout=subprocess.DEVNULL)


if __name__ == '__main__':
    main(sys.argv[1:])
