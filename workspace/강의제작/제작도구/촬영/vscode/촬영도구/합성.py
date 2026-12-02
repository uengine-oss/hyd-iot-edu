"""실습 영상 한 편을 합친다 — 편 폴더(촬영/vscode/합성/<과정>_<NN>_<번호>/)의 재료로 take들을 encode.py에 넘겨 합본 하나를 만든다(영상 길 17, 촬영준비 길 7).
언제: 구간을 다 찍은 뒤 합본을 처음 만들 때, 고친 구간을 끼울 때, 이미 낸 편을 다시 구울 때. 재료가 같으면 소리 · 자막 · 화면 목록이 바이트까지 같다.
사용(Git Bash, 이 폴더에서): FFMPEG=<ffmpeg> PYTHONUTF8=1 <py> 합성.py <편 폴더> <출력 이름> [--부분] [--빼기검사]
  --부분: `?` 줄(아직 찍지 않은 자리)을 빼고 굽는다(길이 재기 · 이음새 보기 · 앞부분 시험). 목록이 말하는 큐가 큐 파일에서 끊김 없이 이어져야 하고,
          목록에 없는 take의 이음새 · 빼기 · 멈춤은 빼서 <work>/<출력>/_입력/에 남긴다.
  --빼기검사: 굽지 않고 빼기 자리의 문제와 합본 길이만 찍는다(encode.py CUTS_CHECK=1 — 앞뒤 그림은 <work>/<출력>/빼기이음/).
편 폴더의 파일(경로는 따로 적지 않으면 저장소 루트 기준):
  편.json     {"큐": 큐 파일, "굽기전": [이 편 폴더의 파이썬 파일 …]} — 굽기전은 그 편 전용 손질(이미 찍은 take를 고쳐 새 take를 같은 바이트로 다시 만듦)로, 차례대로 부른다.
  덧그림.json 있으면 덧그림.py로 이미 찍은 take의 그림 층(펜 그림 · 글상자 · 강조)을 고친 새 take를 만든다(꼴은 덧그림.py 머리말 — takes.txt에는 그 out 이름을 쓴다).
  takes.txt   take 차례(꼴은 common.py read_takes). `=<엮기 json>` 줄은 데스크톱엮기.py로 데스크톱 · 사진 장면을 take로 엮어 그 take를 넣는다.
  TURNS.json · CUTS.json · HOLDS.json   있으면 encode.py의 장 넘김 · 빼기 · 멈춰 늘리기로 준다(꼴은 encode.py 머리말, TURNS의 image는 이 편 폴더 기준).
하는 일: 굽기전 → 덧그림 → 엮기 → take들이 실제로 말한 큐(timing.json, 쓰는 끝 앞)를 큐 파일 차례와 견줌(하나도 빠짐없이 같은 차례여야 굽는다) → encode.py(이 폴더에서).
멈추는 때: 출력 폴더가 이미 있음(합성 출력은 매번 새 이름 — 촬영 README 길 8), 편.json · takes.txt · 큐 파일 · 굽기전 파일 · 엮기 json · take의 timing.json이 없음,
  --부분이 아닌데 `?` 줄이 남음, take 목록이 말하는 큐가 큐 파일 차례와 다름, 이음새가 take 목록의 둘째부터에 없음, 굽기전 · 덧그림 · 엮기 · encode.py가 멈춤."""
import difflib, json, os, subprocess, sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
from common import ROOT, WORK, ffmpeg, read_takes

HERE = Path(__file__).resolve().parent


def fail(msg):
    sys.exit(f'합성 멈춤: {msg}')


def load(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))


def dump(p, obj):
    Path(p).write_bytes(json.dumps(obj, ensure_ascii=False, indent=1).encode('utf-8'))   # 줄 끝을 바꾸지 않게 바이트로


def main(argv):
    flags = {a for a in argv if a.startswith('--')}
    rest = [a for a in argv if not a.startswith('--')]
    if len(rest) != 2 or flags - {'--부분', '--빼기검사'}:
        sys.exit(__doc__)
    ep, out = Path(rest[0]).resolve(), rest[1]
    part, check = '--부분' in flags, '--빼기검사' in flags
    for f in ('편.json', 'takes.txt'):
        if not (ep / f).is_file():
            fail(f'편 폴더에 {f}가 없다: {ep / f}')
    cfg = load(ep / '편.json')
    qf = ROOT / cfg.get('큐', '')
    if not cfg.get('큐') or not qf.is_file():
        fail(f'{ep / "편.json"}: 「큐」(큐 파일, 저장소 루트 기준)가 없거나 그 파일이 없다: {cfg.get("큐")}')
    if (WORK / out).exists():
        fail(f'출력 폴더가 이미 있다: {WORK / out} — 합성 출력은 매번 새 이름으로 짓는다(촬영 README 길 8)')
    env = dict(os.environ, PYTHONUTF8='1', FFMPEG=ffmpeg())
    for f in cfg.get('굽기전', []):                       # 그 편 전용 손질 — 이미 찍은 take에서 새 take를 같은 바이트로 다시 만든다
        if not (ep / f).is_file():
            fail(f'{ep / "편.json"}: 굽기전 파일이 없다: {ep / f}')
        subprocess.run([sys.executable, str(ep / f)], env=env, check=True)
    if (ep / '덧그림.json').is_file():                    # 그림 층 고침 — 굽기전이 만든 take를 고칠 수도 있어 그 뒤에 부른다
        subprocess.run([sys.executable, str(HERE / '덧그림.py'), str(ep / '덧그림.json')], env=env, check=True, cwd=HERE)
    specs, holes = [], []
    for n, kind, v in read_takes(ep / 'takes.txt'):
        if kind == '빈자리':
            holes.append(f'takes.txt:{n} {v}'); continue
        if kind == '엮기':                               # 데스크톱 · 사진 장면 → take
            if not v.is_file():
                fail(f'takes.txt:{n}: 엮기 json이 없다: {v}')
            subprocess.run([sys.executable, str(HERE / '데스크톱엮기.py'), str(v)], env=env, check=True)
            v = load(v)['take']
        specs.append(v)
    if holes and not part:
        fail('아직 찍지 않은 자리가 남아 있다 — 그 줄을 take 이름으로 바꾸거나, 부분 합본이면 --부분으로 돈다:\n  ' + '\n  '.join(holes))
    order = [c['id'] for c in load(qf)['cues']]
    cutrows = load(ep / 'CUTS.json') if (ep / 'CUTS.json').is_file() else []
    said = []
    for spec in specs:
        seg, _, cut = spec.partition(':')
        p = WORK / seg / 'timing.json'
        if not p.exists():
            fail(f'take {seg}에 timing.json이 없다({p}) — encode.py가 읽는 take 폴더여야 한다')
        t = load(p)
        end = float(cut) if cut else ((t.get('result') or {}).get('cut') or t['duration'])
        gone = [(c['from'], c['to']) for c in cutrows if c['segment'] == seg]   # 빼기가 말을 통째로 덮은 큐는 대본에서 덜어 낸 큐다(encode.py와 같은 셈)
        said += [a['id'] for a in sorted(t['actions'], key=lambda a: a['time'])
                 if a['time'] < end and not any(c0 <= a['time'] and c1 >= a['time'] + a['duration'] for c0, c1 in gone)]
    if not said or said[0] not in order:
        fail(f'take 목록이 말하는 큐가 없거나 큐 파일에 없다: {said[:1]}')
    want = order[order.index(said[0]):order.index(said[0]) + len(said)] if part else order
    if said != want:
        d = '\n  '.join(l for l in difflib.unified_diff(want, said, '큐 파일', 'take 목록', lineterm='', n=1) if not l.startswith(('---', '+++')))
        fail(f'take 목록이 말하는 큐가 큐 파일의 차례와 다르다({len(said)} / {len(want)}큐):\n  {d}')
    segs = [s.partition(':')[0] for s in specs]
    files = {k: ep / f'{k}.json' for k in ('TURNS', 'CUTS', 'HOLDS') if (ep / f'{k}.json').is_file()}
    if 'TURNS' in files:
        bad = [q for q in load(files['TURNS']) if q['segment'] not in segs[1:] and not part]
        if bad:
            fail(f'이음새 목록({files["TURNS"]})의 구간이 take 목록의 둘째부터에 없다: {bad}')
    if part:                                             # 목록에 없는 take의 이음새 · 빼기 · 멈춤은 뺀다(encode.py는 쓰이지 않은 줄을 보면 멈춘다)
        (WORK / out / '_입력').mkdir(parents=True)
        for k, p in list(files.items()):
            rows = [r for r in load(p) if r['segment'] in (segs[1:] if k == 'TURNS' else segs)]
            if k == 'TURNS':                             # 그림 자리는 원래 편 폴더 기준이라 절대 경로로 옮겨 적는다
                rows = [dict(r, image=(ep / r['image']).as_posix()) if r.get('image') else r for r in rows]
            files[k] = WORK / out / '_입력' / f'{k}.json'
            dump(files[k], rows)
    print(f"take {len(specs)}개 · 큐 {len(said)}개({said[0]} ~ {said[-1]}, 큐 파일 차례와 같음)"
          + ''.join(f" · {k} {len(load(p))}줄" for k, p in files.items()), flush=True)
    env.update({k: str(p) for k, p in files.items()}, HYD_CUES=str(qf))
    if check:
        env['CUTS_CHECK'] = '1'
    r = subprocess.run([sys.executable, 'encode.py', out] + specs, env=env, cwd=HERE)
    sys.exit(r.returncode)


if __name__ == '__main__':
    main(sys.argv[1:])
