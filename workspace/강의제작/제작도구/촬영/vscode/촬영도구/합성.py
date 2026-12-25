"""실습 영상을 한 명령으로 합친다 — 편 폴더(촬영/vscode/합성/<과정>_<NN>_<번호>/) 하나로 검사 → 맞추기 → 얹기 → 굽기(장 토막) → 자동 검사 → 화면 대조판(영상 길 17, 촬영준비 길 7).
언제: 구간을 다 찍은 뒤 합본을 처음 만들 때, 말 · 그림 · 짚기를 고친 뒤 다시 합칠 때, 이미 낸 편을 다시 구울 때, 그리고 음성을 사기 전에 화면과 대본을 맞춰 볼 때(--어림).
  재료가 같으면 소리 · 자막 · 화면 목록이 바이트까지 같고, 화면이 바뀌지 않은 장은 보관함의 토막을 그대로 쓴다(장토막.py).
사용(Git Bash, 이 폴더에서): FFMPEG=<ffmpeg> PYTHONUTF8=1 <py> 합성.py <편 폴더> <출력 이름> [<편 폴더> <출력 이름> …] [--어림] [--부분] [--빼기검사] [--대조판새로]
  편을 여럿 주면 편마다 따로 프로세스로 함께 돈다. 함께 도는 수는 지금 여유 메모리와 코어로 정하고(EPISODE_GB · EPISODE_CORES — 한 편이 쓰는 실측, 아래), 코어는 편마다
  나눠 준다(자식의 환경변수 HYD_CORES — 그 안의 덧그림 칸 · 그리는 브라우저 · 얹는 프로세스 수가 그 몫으로 정해진다, 얹기.py 나란히).
  --어림: 음성을 사기 전 미리보기(영상 길 13). 말 없이 찍은 take를 음성 대신 글자 수로 어림한 말 길이로 맞추고(맞춤.py 어림 — 맞춘 take 이름은 <take>-어림@<편 꼬리>),
    짚기 · 그림도 그 어림 시각에 얹어, 소리 없는 mp4(큐 글은 어림 시각에 자막 칸으로 — 재생기에서 켠다)와 화면 대조판을 낸다. 판정자는 이 대조판으로 화면 대조를 한다.
    음성이 이미 있는 큐(말이 구워진 take · 엮은 장면)도 소리는 넣지 않는다. 사진으로 엮은 장면은 그 큐의 음성이 하나라도 없으면 글자 수로 어림해 엮는다(<take>-어림 — 데스크톱엮기.py). 음성을 산 뒤에는 같은 명령을 --어림 없이 새 출력 이름으로 돌린다.
  --부분: `?` 줄(아직 찍지 않은 자리)을 빼고 굽는다(길이 재기 · 이음새 보기 · 앞부분 시험). 목록이 말하는 큐가 큐 파일에서 끊김 없이 이어져야 한다.
  --빼기검사: 굽지 않고 빼기 자리의 문제와 합본 길이만 찍는다(encode.py CUTS_CHECK=1 — 앞뒤 그림은 <work>/<출력>/빼기이음/).
  --대조판새로: 화면 대조판을 보관함에서 가져오지 않고 새 씨앗으로 미끼 자리를 새로 뽑는다 — 같은 판을 이미 본 판정자가 아닌 새 판정자에게 줄 때(판정자는 미끼 자리를 몰라야 한다).
편 폴더의 파일(경로는 따로 적지 않으면 저장소 루트 기준):
  편.json     {"큐": 큐 파일, "대본": 실습 대본(장 이름 — 「## N. 이름」), "굽기전": [이 편 폴더의 파이썬 파일 …]} — 굽기전은 그 편 전용 손질(이미 찍은 take를 고쳐 새 take를 같은 바이트로 다시 만듦)로, 차례대로 부른다.
  takes.txt   take 차례(꼴은 common.py read_takes). `=<엮기 json>` 줄은 데스크톱엮기.py로 데스크톱 · 사진 장면을 take로 엮어 그 take를 넣는다. 「# N장」 머리 주석은 장 경계(장토막.py).
  짚기.json   있으면 대본을 쓴 뒤 정한 짚기(꼴은 얹기.py 머리말 「짚기」). 하나도 빠짐없이 어느 take의 큐에 걸려야 한다.
  덧그림.json 있으면 덧그림.py로 이미 찍은 take(말이 구워진 옛 take)의 그림 층을 고친 새 take를 만든다(꼴은 덧그림.py 머리말 — takes.txt에는 그 out 이름을 쓴다).
  TURNS.json · CUTS.json · HOLDS.json   있으면 encode.py의 장 넘김 · 빼기 · 멈춰 늘리기로 준다(꼴은 encode.py 머리말, TURNS의 image는 이 편 폴더 기준). 구간 이름은 takes.txt의 이름이다.
    말 없이 찍은 take의 멈춤 · 빼기는 맞추기가 정하므로 HOLDS · CUTS에 그 take를 적지 않는다.
하는 일:
  1. 굽기전 → 말시각 → 덧그림(칸을 나란히 — 그때의 여유 메모리 ÷ DG_GB · 쓸 코어 ÷ DG_CORES) → 엮기. 말시각: 구절의 말 시각을 읽는 큐 — 말 없이 찍은 take의 큐(맞추기가 조작을 구절에 묶는다, --어림이면 빼고), 짚기의 큐,
     엮기 장면의 닻 큐, 덧그림.json의 말 시각 {cue, phrase} — 를 모아 말시각.py에 한 번 준다(글자 시각과 함께 산 음성은 1초 안에 다시 만들고, 옛 음성은 받아쓰기 기록이
     지금 음성과 같으면 그대로 쓴다 — 그 파일 머리말). 그 가운데 음성이 없는 큐가 있으면 큐를 대며 멈춘다.
  2. 맞추기: 말 없이 찍은 take(timing.json silent: true)마다 맞춤.py 맞추기(take, <take>-맞춤@<편 꼬리> | <take>-어림@<편 꼬리>, [큐 파일], 어림)로 맞춘 take를 새로 만든다(몇 초 — 늘 다시
     만든다). 편 꼬리(편꼬리)는 편 폴더마다 달라, 같은 take를 다른 편 폴더(시험 사본 · 다른 대본)로 합쳐도 앞 편의 맞춘 take · 얹은 take를 덮지 않는다.
  3. take 목록이 실제로 말한 큐(맞춘 take의 timing.json, 쓰는 끝 앞)를 큐 파일 차례와 견줌 · 장 정보(장토막.chapters — 장 머리 · 장 이름) · 그림검사(얹을 그림이 있는 편만 —
     node 그림검사.mjs <접두> --쓰인구간 <접두>=<takes.txt> [--부분] [--단계표 <접두>=<편 폴더>/단계표.md], 어긋남이면 멈춘다. --부분이면 편이 다 있어야 판정되는 죽은 정의 ·
     안 쓰는 구간은 보지 않고, 편 폴더에 단계표.md가 있으면 표로만 찍은 구간의 그림 쓰임을 그 표에서 읽는다).
  4. 얹기: 숨긴 그림이나 짚기가 있는 take마다 얹기.py로 얹은 take(맞춘 take는 <맞춘 take>-얹음, 말이 구워진 take는 <take>-얹음@<편 꼬리>)를 만든다(입력이 같으면 그대로 쓰고,
     얹은 그림 한 장 한 장은 보관함에서 가져온다 — 얹기.py 머리말).
  5. 굽기: encode.py(화면 목록 · 말 · 자막 → 장토막.py로 바뀐 장만 굽고 잇기, --어림이면 ESTIMATE=1).
  6. 자동 검사: 얹기.검사(강조가 다음 말까지 남음 · 말이 끝난 뒤에 섬 · 구절보다 늦게 섬 · 화살표 끝이 화면 밖 · 화살표가 짚는 글을 가림 · 판 끝이 글을 자름 · 판 아래 글을 짚음)를
     <출력>/자동검사.json에 쓰고 찍는다.
  7. 화면 대조판: 검사/화면대조.py 뽑기 <mp4> <자막> <출력>/대조판 --큐 <큐 파일> --미끼 <수> --미끼답 <work>/_미끼답/<출력>.json(판정자가 못 보게 출력 폴더 밖).
     미끼 수는 DECOYS(3), 큐가 적은 부분 합본은 큐 − 1까지(미끼는 다른 큐의 말을 빌린다), 큐가 하나면 대조판을 뽑지 않고 그렇다고 찍는다.
     입력(화면대조.py 글 · mp4 · 자막 · 큐 파일 · 미끼 수 · 씨앗 · ffmpeg 판 — 얹기.py 손질지문)이 보관함 <work>/대조판보관/<지문>/과 같으면 그 판 · 미끼답을 가져온다
     (같은 미끼 자리 — 새 판정자에게 줄 판은 --대조판새로).
  자동 검사에 어긋남이 있으면 대조판까지 다 만든 뒤 종료 코드 1로 끝난다.
멈추는 때: 출력 폴더가 이미 있음(합성 출력은 매번 새 이름 — 촬영 README 길 8), 편.json(큐 · 대본) · takes.txt · 큐 파일 · 대본 · 굽기전 파일 · 엮기 json · take의 timing.json이 없음,
  --부분이 아닌데 `?` 줄이 남음, take 목록이 말하는 큐가 큐 파일 차례와 다름, 이음새가 take 목록의 둘째부터에 없음, 말 없이 찍은 take를 HOLDS · CUTS에 적음,
  말시각이 필요한 큐에 음성이 없음(사기 전이면 --어림), 쓰이지 않은 짚기, 굽기전 · 말시각 · 덧그림 · 엮기 · 맞추기 · 그림검사 · 얹기 · encode.py · 화면대조가 멈춤."""
import difflib, hashlib, json, os, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
from common import AUDIO, ROOT, WORK, ffmpeg, read_takes

HERE = Path(__file__).resolve().parent
K = ROOT / 'workspace' / '강의제작' / '제작도구' / '검사'
EPISODE_GB = 2.5       # 편 하나가 함께 쓰는 메모리(GB) — 실측 최대(2026-12-03, 한 명령 프로세스 나무): 굽기만 0.77(06-2 60분 편), 얹기가 있는 편 1.25(말 없는 take 한 개),
                       # 덧그림이 있는 편 2.19(06-1 — 덧그림이 그리는 동안)에 여유를 더한 값
EPISODE_CORES = 4      # 편 하나가 바쁘게 쓰는 코어 — 장 굽기 x264(veryfast)가 3 ~ 4코어
DG_GB, DG_CORES = 1.8, 3   # 덧그림 칸 하나를 나란히 만들 때 쓰는 메모리 · 코어 — 덧그림.py 머리말(take 1 ~ 1.5 GB + 브라우저 0.3 GB, 12코어 PC에서 4개가 알맞음)
DECOYS = 3             # 화면 대조판의 미끼 수(영상 V-2 — 판정자가 실제로 견주는지). 큐가 적은 부분 합본은 큐 − 1까지


def fail(msg):
    sys.exit(f'합성 멈춤: {msg}')


def load(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))


def dump(p, obj):
    Path(p).write_bytes(json.dumps(obj, ensure_ascii=False, indent=1).encode('utf-8'))   # 줄 끝을 바꾸지 않게 바이트로


def run(cmd, env, cwd=HERE, what=None):
    r = subprocess.run(cmd, env=env, cwd=cwd)
    if r.returncode:
        fail(f'{what or Path(cmd[1]).name}이 멈췄다(종료 {r.returncode}, 위 줄)')


def said_dicts(o):
    """덧그림.json 안의 말 시각 {cue, phrase}(덧그림.py 머리말)를 모두 — 어느 칸에 있든."""
    if isinstance(o, dict):
        if isinstance(o.get('cue'), str) and isinstance(o.get('phrase'), str):
            yield o['cue']
        for v in o.values():
            yield from said_dicts(v)
    elif isinstance(o, list):
        for v in o:
            yield from said_dicts(v)


def marks_needed(ep, rows, qf, est):
    """굽기 전에 말시각이 있어야 하는 큐(머리말 하는 일 1) — [큐 id] 차례대로, 겹침 없이."""
    from 맞춤 import segment_cues, 맞춤오류
    from 데스크톱엮기 import 어림할까
    ids, mute = [], set()                                # mute = 말 없이 찍은 take의 큐 — 어림이면 음성 없이 글자 수로 셈하므로 말시각이 필요 없다
    for n, kind, v in rows:
        if kind == '엮기' and v.is_file():
            q = [a['cue'] for a in load(v).get('anchors', [])]
            if 어림할까(load(v), est):                   # 음성 없이 글자 수로 엮는다 — 말시각이 필요 없다
                mute |= set(q)
            ids += q
        p = WORK / v.partition(':')[0] / 'timing.json' if kind == 'take' else None
        if p and p.is_file():                            # 덧그림 · 굽기전이 만들 take는 아직 없다 — 말 없이 찍은 take는 녹화가 만든 것이라 이미 있다
            t = load(p)
            if t.get('silent'):
                try:
                    q = [c['id'] for c in segment_cues([str(qf)], t['result']['segment'] + '.mjs')]
                except 맞춤오류 as e:
                    fail(f'takes.txt:{n}: take {v} — {e}')
                mute |= set(q)
                ids += q
    if (ep / '짚기.json').is_file():
        for p in load(ep / '짚기.json'):
            if isinstance(p, dict):
                ids += [p.get('cue')] + ([p['to'].get('cue')] if isinstance(p.get('to'), dict) else [])
    if (ep / '덧그림.json').is_file():
        ids += list(said_dicts(load(ep / '덧그림.json')))
    return [c for c in dict.fromkeys(ids) if isinstance(c, str) and not (est and c in mute)]


def 편꼬리(ep):
    """편 폴더마다 다른 꼬리 — 맞춘 take · 얹은 take 이름에 붙인다(머리말 하는 일 2 · 4): 편 폴더 이름과 그 절대 경로 sha256 앞 6자(이름이 같은 다른 폴더를 가른다)."""
    return f"{ep.name}.{hashlib.sha256(str(Path(ep).resolve()).encode('utf-8')).hexdigest()[:6]}"


def align(take, cue_file, est, tag):
    """말 없이 찍은 take → 맞춘 take 이름(맞춤.py). 늘 다시 만든다 — 음성 · 대본이 바뀌었을 수 있고, 몇 초면 끝난다(바뀌지 않았으면 같은 바이트라 얹기가 그대로 쓴다).
    이름은 <take>-맞춤@<편 꼬리>다 — 어림(<take>-어림@…)과 산 음성으로 맞춘 것, 같은 take를 쓰는 다른 편 폴더의 것이 서로를 덮지 않게."""
    from 맞춤 import 맞추기, 맞춤오류
    out = f"{take}-{'어림' if est else '맞춤'}@{tag}"
    if (WORK / out).exists():
        shutil.rmtree(WORK / out)
    try:
        맞추기(take, out, [str(cue_file)], 어림=est)
    except 맞춤오류 as e:
        fail(f'맞추기 {take}: {e}')
    return out


def board(out, mp4, qf, decoys, fresh, env):
    """화면 대조판(머리말 하는 일 7). 입력(화면대조.py 글 · mp4 · 자막 · 큐 파일 · 미끼 수 · 씨앗 · ffmpeg 판)의 지문이 보관함 <work>/대조판보관/<지문 앞 16자>/와 같으면
    그 판과 미끼답을 가져와 쓰고(단위.json · 미끼답에 적힌 영상 · 자막 경로만 이 출력의 것으로 고쳐 쓴다 — 지문이 그 바이트까지 같음을 본다), 아니면 뽑아서 보관한다.
    fresh(--대조판새로)면 새 씨앗으로 미끼 자리를 새로 뽑는다 — 같은 판을 다른 판정자에게 줄 때(판정자가 미끼 자리를 몰라야 한다). 돌려주는 것: 무엇을 했는지 한 줄."""
    import secrets
    import 얹기
    srt, dest, key = WORK / out / '자막.srt', WORK / out / '대조판', WORK / '_미끼답' / f'{out}.json'
    seed = secrets.token_hex(4) if fresh else None
    ffv = subprocess.run([ffmpeg(), '-version'], capture_output=True, text=True, check=True).stdout.splitlines()[0]
    fp = 얹기.손질지문(K / '화면대조.py', files=[('합본 mp4', mp4), srt, qf], extra=[f'미끼 {decoys}', f"씨앗 {seed or '기본(화면대조.py 7)'}", ffv])
    name = f'대조판보관/{fp[:16]}'
    (WORK / '_미끼답').mkdir(exist_ok=True)
    if 얹기.손질그대로(name, '대조판.json', fp):
        rec = load(WORK / name / '대조판.json')
        shutil.copytree(WORK / name / '대조판', dest)
        shutil.copy2(WORK / name / '미끼답.json', key)
        for p, keys in ((dest / '단위.json', {'영상': mp4, '자막': srt}), (key, {'영상': mp4})):
            d = load(p)
            d.update({k: str(v) for k, v in keys.items()})
            p.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding='utf-8')   # 화면대조.py가 쓰는 꼴 그대로
        print(f"화면 대조판 그대로: 입력이 보관한 판과 같다(지문 {fp[:12]}, {WORK / name}) — 그 판을 뽑을 때의 출력:\n{rec['stdout'].rstrip()}", flush=True)
        return f'보관 판 {fp[:12]}'
    r = subprocess.run([sys.executable, str(K / '화면대조.py'), '뽑기', str(mp4), str(srt), str(dest), '--큐', str(qf), '--미끼', str(decoys), '--미끼답', str(key)]
                       + (['--씨앗', seed] if seed else []), env=env, cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
    print(r.stdout + r.stderr, end='', flush=True)
    if r.returncode:
        fail(f'화면대조.py 뽑기가 멈췄다(종료 {r.returncode}, 위 줄)')
    tmp = WORK / f'{name}.만드는중{os.getpid()}'                 # 보관은 다 쓴 뒤 한 번에 바꿔 끼운다 — 중간에 멈추면 보관이 없어 다음에 다시 뽑는다
    shutil.rmtree(tmp, ignore_errors=True)
    shutil.copytree(dest, tmp / '대조판')
    shutil.copy2(key, tmp / '미끼답.json')
    written = {p.relative_to(tmp).as_posix(): 얹기.sha(p.read_bytes()) for p in sorted(tmp.rglob('*')) if p.is_file()}
    dump(tmp / '대조판.json', {'fingerprint': fp, 'written': written, '미끼': decoys, '씨앗': seed, '처음 뽑은 출력': out, 'stdout': r.stdout})
    if (WORK / name).exists():                                   # 지문은 같은데 쓴 파일이 달라진 옛 보관 — 새 판으로 바꾼다
        shutil.rmtree(WORK / name)
    os.replace(tmp, WORK / name)
    return f'새로 뽑음 {fp[:12]}' + (f' · 씨앗 {seed}' if seed else '')


def one(ep, out, part, check, est, fresh=False):
    t0 = time.perf_counter()
    for f in ('편.json', 'takes.txt'):
        if not (ep / f).is_file():
            fail(f'편 폴더에 {f}가 없다: {ep / f}')
    cfg = load(ep / '편.json')
    qf, script = ROOT / cfg.get('큐', ''), ROOT / cfg.get('대본', '')
    if not cfg.get('큐') or not qf.is_file():
        fail(f'{ep / "편.json"}: 「큐」(큐 파일, 저장소 루트 기준)가 없거나 그 파일이 없다: {cfg.get("큐")}')
    if not check and (not cfg.get('대본') or not script.is_file()):
        fail(f'{ep / "편.json"}: 「대본」(실습 대본, 저장소 루트 기준 — 장 이름을 읽는다)이 없거나 그 파일이 없다: {cfg.get("대본")}')
    if (WORK / out).exists():
        fail(f'출력 폴더가 이미 있다: {WORK / out} — 합성 출력은 매번 새 이름으로 짓는다(촬영 README 길 8)')
    env = dict(os.environ, PYTHONUTF8='1', FFMPEG=ffmpeg())
    tag = 편꼬리(ep)
    steps = {}
    mark = lambda k: steps.__setitem__(k, round(time.perf_counter() - t0, 1))
    # 1. 굽기전 · 말시각 · 덧그림 · 엮기
    for f in cfg.get('굽기전', []):                       # 그 편 전용 손질 — 이미 찍은 take에서 새 take를 같은 바이트로 다시 만든다
        if not (ep / f).is_file():
            fail(f'{ep / "편.json"}: 굽기전 파일이 없다: {ep / f}')
        run([sys.executable, str(ep / f)], env, cwd=None, what=f'굽기전 {f}')
    raw = read_takes(ep / 'takes.txt')
    holes = [f'takes.txt:{n} {v}' for n, kind, v in raw if kind == '빈자리']
    if holes and not part:
        fail('아직 찍지 않은 자리가 남아 있다 — 그 줄을 take 이름으로 바꾸거나, 부분 합본이면 --부분으로 돈다:\n  ' + '\n  '.join(holes))
    ids = marks_needed(ep, raw, qf, est)
    if ids:
        nov = [c for c in ids if not (AUDIO / f'{c}.json').is_file()]
        if nov:
            fail(f"말 시각을 읽는 큐 {len(nov)}개에 음성이 없다: {' '.join(nov[:12])}{' …' if len(nov) > 12 else ''} ({AUDIO}) — "
                 + ('말이 구워진 take · 엮은 장면 · 짚기의 큐다. 그 음성을 산 뒤 합친다' if est else '음성을 산 뒤 합친다. 사기 전 화면 대조는 --어림'))
        run([sys.executable, str(HERE / '말시각.py')] + ids, env, what=f'말시각.py(큐 {len(ids)}개)')
    mark('굽기전 · 말시각')
    if (ep / '덧그림.json').is_file():                    # 그림 층 고침 — 굽기전이 만든 take를 고칠 수도 있어 그 뒤에 부른다
        import 얹기                                      # 칸을 나란히 — 그때의 여유 메모리 · 쓸 코어로(여러 편이 함께 돌면 그만큼 여유가 줄어 있다)
        par = 얹기.나란히(DG_GB, DG_CORES, len(load(ep / '덧그림.json')))
        print(f'덧그림 칸 {len(load(ep / "덧그림.json"))}개 — 나란히 {par}', flush=True)
        run([sys.executable, str(HERE / '덧그림.py'), str(ep / '덧그림.json'), '--나란히', str(par)], env, what='덧그림.py')
    rows = []
    for n, kind, v in raw:
        if kind == '빈자리':
            continue
        if kind == '엮기':                               # 데스크톱 · 사진 장면 → take
            if not v.is_file():
                fail(f'takes.txt:{n}: 엮기 json이 없다: {v}')
            run([sys.executable, str(HERE / '데스크톱엮기.py'), str(v)] + (['--어림'] if est else []), env, cwd=None, what=f'데스크톱엮기 {v.name}')
            from 데스크톱엮기 import 엮은이름
            v = 엮은이름(load(v), est)
        rows.append((n, v))
    mark('덧그림 · 엮기')
    # 2. 맞추기
    final = {}                                           # takes.txt의 take 이름 → encode.py에 넘기는 take 이름
    silent = set()
    for n, spec in rows:
        seg = spec.partition(':')[0]
        p = WORK / seg / 'timing.json'
        if not p.exists():
            fail(f'takes.txt:{n}: take {seg}에 timing.json이 없다({p}) — encode.py가 읽는 take 폴더여야 한다')
        if load(p).get('silent'):
            if ':' in spec:
                fail(f'takes.txt:{n}: 말 없이 찍은 take {seg}는 끝 ms로 자르지 않는다 — 맞추기가 구간 끝을 정한다')
            silent.add(seg)
            final[seg] = align(seg, qf, est, tag)
        else:
            final[seg] = seg
    mark('맞추기')
    # 이음새 · 빼기 · 멈춤 — takes.txt 이름을 넘기는 이름으로 옮겨 출력 폴더에 적는다
    segs = [s.partition(':')[0] for _, s in rows]
    (WORK / out / '_입력').mkdir(parents=True)
    files = {}
    for k in ('TURNS', 'CUTS', 'HOLDS'):
        if not (ep / f'{k}.json').is_file():
            continue
        src = load(ep / f'{k}.json')
        bad = [r for r in src if r['segment'] in silent and k != 'TURNS']
        if bad:
            fail(f'{ep / (k + ".json")}: 말 없이 찍은 take의 멈춤 · 빼기는 맞추기가 정한다 — 적지 않는다: {[r["segment"] for r in bad]}')
        keep = [r for r in src if r['segment'] in (segs[1:] if k == 'TURNS' else segs)]
        if k == 'TURNS' and not part and len(keep) != len(src):
            fail(f'이음새 목록({ep / "TURNS.json"})의 구간이 take 목록의 둘째부터에 없다: {[r for r in src if r not in keep]}')
        if not part:
            keep = src
        keep = [dict(r, segment=final.get(r['segment'], r['segment']), **({'image': (ep / r['image']).as_posix()} if r.get('image') else {})) for r in keep]
        files[k] = WORK / out / '_입력' / f'{k}.json'
        dump(files[k], keep)
    # 3. 큐 차례 · 장 · 그림검사
    order = [c['id'] for c in load(qf)['cues']]
    cutrows = load(files['CUTS']) if 'CUTS' in files else []
    specs = [final[s.partition(':')[0]] + (':' + s.partition(':')[2] if ':' in s else '') for _, s in rows]
    said = []
    for spec in specs:
        seg, _, cut = spec.partition(':')
        t = load(WORK / seg / 'timing.json')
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
    import 얹기
    import 장토막
    pins = 얹기.load_pins(ep / '짚기.json') if (ep / '짚기.json').is_file() else []
    todo = [s for s in dict.fromkeys(spec.partition(':')[0] for spec in specs) if 얹기.needs(s, pins)]
    aligned = {final[s] for s in silent}
    over = {s: f'{s}-얹음' if s in aligned else f'{s}-얹음@{tag}' for s in todo}   # 얹은 take 이름 — 맞춘 take에는 이미 편 꼬리가 있다
    info = None
    if not check:
        info = 장토막.chapters(ep / 'takes.txt', [(n, final[s.partition(':')[0]]) for n, s in rows], script)
        info['chap'] = {over.get(k, k): v for k, v in info['chap'].items()}
        info['order'] = [over.get(k, k) for k in info['order']]
        info['편'] = ep.name
    figs = [s for s in todo if any(d.get('hidden') for d in json.loads((WORK / s / 'timing.json').read_text(encoding='utf-8')).get('drawings', []))]
    if figs:                                             # 얹을 그림(펜 그림 · 글상자)이 있는 편만 — 그 그림의 정의를 녹화 전 검사와 같은 잣대로 잰다. 짚기(강조)만 얹는 편은 잴 정의가 없다
                                                         # (06-2덧 · 07처럼 표로만 찍고 그림이 없는 편에 돌리면 그림검사가 모르는 접두로 멈췄다)
        pres = sorted({c['segment'].split('-')[0] for c in load(qf)['cues']})
        if len(pres) != 1 and any((HERE / 'segs' / f'{p}-common.mjs').is_file() for p in pres):      # 두 접두가 섞인 편(실전반 8-7 — 정리는 통합반과 같은 큐)도 잴 정의가 없으면 아래에서 건너뛴다
            fail(f'큐 파일 {qf.name}의 구간 접두가 하나가 아니다: {pres}')
        # 그림검사는 segs/<접두>-common.mjs에 둔 정의를 잰다. 글상자를 단계표에만 적은 편(3회차부터 새 편)은 그 모듈이 없다 — 펜 그림이 없으면 건너뛰고(글상자는 글에 맞춰 저절로 커진다) 화면 대조로 본다
        if not (HERE / 'segs' / f'{pres[0]}-common.mjs').is_file():
            pens = [s for s in figs if any(d.get('hidden') and d.get('pen') is not None for d in load(WORK / s / 'timing.json').get('drawings', []))]
            if pens:
                fail(f'펜 그림이 있는 take {pens}의 정의를 잴 수 없다 — segs/{pres[0]}-common.mjs에 정의를 둔다(그림검사.mjs 머리말)')
            print(f'그림검사 없음: 이 편의 그림은 단계표에 적은 글상자뿐이다({len(figs)}개 take) — 화면 대조로 본다', flush=True)
            figs = []
    if figs:
        r = subprocess.run(['node', str(HERE / '그림검사.mjs'), pres[0], '--쓰인구간', f'{pres[0]}={ep / "takes.txt"}', '--출력', str(WORK / out / '그림검사'), '--이름', out]
                           + (['--부분'] if part else [])   # 부분 합본은 편이 다 있어야 판정되는 죽은 정의 · 안 쓰는 구간을 보지 않는다
                           + (['--단계표', f'{pres[0]}={ep / "단계표.md"}'] if (ep / '단계표.md').is_file() else []),   # 표로만 찍은 구간의 그림 쓰임
                           cwd=HERE, env=env)
        if r.returncode:
            fail(f"그림검사가 {'어긋남을 냈다' if r.returncode == 1 else '돌지 못했다'}(종료 {r.returncode}, 위 줄 · {WORK / out / '그림검사'}) — 정의를 고친 뒤 다시 돈다")
    print(f"take {len(specs)}개(말 없이 찍음 {len(silent)}{' — 글자 수 어림' if est else ''} · 얹을 것 {len(todo)}) · 큐 {len(said)}개({said[0]} ~ {said[-1]}, 큐 파일 차례와 같음)"
          + ''.join(f" · {k} {len(load(p))}줄" for k, p in files.items()) + (f" · 장 {len(info['names'])}" if info else ''), flush=True)
    mark('검사')
    # 4. 얹기
    used = set()
    for s in todo:
        r = 얹기.Overlay(s, over[s], pins).build()
        used |= {p['pin'] for p in r['pins']}
    left = [j for j, _ in pins if j not in used]
    if left:
        fail(f"{ep / '짚기.json'}: 어느 take의 큐에도 걸리지 않은 짚기 {left} — 큐 id를 고치거나 지운다")
    specs = [over[s.partition(':')[0]] + (':' + s.partition(':')[2] if ':' in s else '') if s.partition(':')[0] in todo else s for s in specs]
    if todo:
        for k, p in files.items():
            dump(p, [dict(r, segment=over[r['segment']]) if r['segment'] in todo else r for r in load(p)])
    mark('얹기')
    # 5. 굽기
    env.update({k: str(p) for k, p in files.items()}, HYD_CUES=str(qf))
    if est:
        env['ESTIMATE'] = '1'
    if check:
        env['CUTS_CHECK'] = '1'
        r = subprocess.run([sys.executable, 'encode.py', out] + specs, env=env, cwd=HERE)
        sys.exit(r.returncode)
    dump(WORK / out / '_입력' / '장.json', info)
    env['CHAPTERS'] = str(WORK / out / '_입력' / '장.json')
    run([sys.executable, 'encode.py', out] + specs, env, what='encode.py')
    mark('굽기')
    # 6. 자동 검사
    ver = load(WORK / out / 'verification.json')
    found = 얹기.검사([(s.partition(':')[0], float(s.partition(':')[2]) if ':' in s else ((load(WORK / s / 'timing.json').get('result') or {}).get('cut') or load(WORK / s / 'timing.json')['duration']))
                       for s in specs], ver['cue_timeline'])
    dump(WORK / out / '자동검사.json', found)
    mark('자동 검사')
    # 7. 화면 대조판 — 미끼는 다른 큐의 말을 빌려 오므로 큐 수보다 적어야 한다(화면대조.py는 미끼가 단위를 다 덮으면 멈춘다). 전체 편은 DECOYS,
    #    큐가 적은 부분 합본은 둘 수 있는 만큼(큐 − 1), 큐가 하나뿐이면 미끼 없는 판은 판정에 쓸 수 없으므로(영상 V-2) 뽑지 않고 그렇다고 찍는다
    mp4 = WORK / out / f'{out}_안치윤_1080p.mp4'
    units = len(ver['cue_timeline'])
    decoys = min(DECOYS, units - 1)
    if decoys < 1:
        print(f'화면 대조판을 뽑지 않음: 이 합본의 큐가 {units}개라 미끼(다른 큐의 말을 빌려 옴)를 둘 수 없다 — 판정자의 화면 대조는 큐가 둘 이상인 합본으로 한다', flush=True)
    else:
        if decoys < DECOYS:
            print(f'화면 대조판 미끼 {decoys}개 — 이 합본의 큐가 {units}개라 둘 수 있는 만큼(전체 편은 {DECOYS}개)', flush=True)
        cues = qf
        if part:                                          # 화면대조.py는 받은 큐를 모두 자막에 맞춘다 — 아직 찍지 않은 자리의 큐는 합본에 없으니 이 합본의 큐만 준다
            inside, whole = {r['id'] for r in ver['cue_timeline']}, load(qf)
            cues = WORK / out / '_입력' / '큐.json'
            dump(cues, {**whole, 'cues': [c for c in whole['cues'] if c['id'] in inside]})
        bd = board(out, mp4, cues, decoys, fresh, env)
    mark('대조판')
    dump(WORK / out / '합성.json', {'편': str(ep), '출력': out, '어림': est, '말시각 큐': len(ids), '단계 초(누적)': steps, 'take': specs, '자동검사 어긋남': len(found),
                                     '대조판 미끼': max(decoys, 0), '대조판': bd if decoys >= 1 else '뽑지 않음'})
    print(f"합성 끝: {mp4} · 단계(누적 초) {steps} · 장 다시 구움 {load(WORK / out / '장토막.json')['다시 구운 장']}", flush=True)
    if est:
        print('어림 판: 소리 없음 · 말 시각은 글자 수 어림(큐 글은 자막 칸) — 음성을 산 뒤 같은 명령을 --어림 없이 새 출력 이름으로 다시 합친다', flush=True)
    if found:
        print(f'자동 검사 어긋남 {len(found)} — {WORK / out / "자동검사.json"}', flush=True)
        for f in found:
            print(f"  [{f['검사']}] {f['take']} {f['ms']}ms(합본 {f['합본']}): {f['말']}", flush=True)
        sys.exit(1)


def main(argv):
    flags = {a for a in argv if a.startswith('--')}
    rest = [a for a in argv if not a.startswith('--')]
    if not rest or len(rest) % 2 or flags - {'--어림', '--부분', '--빼기검사', '--대조판새로'}:
        sys.exit(__doc__)
    pairs = [(Path(rest[i]).resolve(), rest[i + 1]) for i in range(0, len(rest), 2)]
    if len({o for _, o in pairs}) != len(pairs) or len({e for e, _ in pairs}) != len(pairs):
        fail(f'같은 편 폴더나 같은 출력 이름이 둘 이상이다: {rest}')
    if len(pairs) == 1:
        one(pairs[0][0], pairs[0][1], '--부분' in flags, '--빼기검사' in flags, '--어림' in flags, '--대조판새로' in flags)
        return
    import 얹기                                          # 여럿이면 편마다 따로 프로세스 — 함께 도는 수는 지금 여유로 정하고, 쓸 코어를 편마다 나눠 준다
    n = 얹기.나란히(EPISODE_GB, EPISODE_CORES, len(pairs))
    share = max(1, int(os.environ.get('HYD_CORES') or os.cpu_count() or 4) // n)
    print(f'편 {len(pairs)}개 — 함께 {n}개(편 하나 {EPISODE_GB} GB · 코어 {EPISODE_CORES}개로 셈) · 편마다 코어 {share}개', flush=True)

    def go(pair):
        cmd = [sys.executable, str(Path(__file__).resolve()), str(pair[0]), pair[1]] + sorted(flags)
        r = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True, encoding='utf-8', env=dict(os.environ, PYTHONUTF8='1', HYD_CORES=str(share)))
        print(''.join(f'[{pair[1]}] {l}\n' for l in (r.stdout + r.stderr).splitlines()), end='', flush=True)
        return pair[1], r.returncode
    with ThreadPoolExecutor(n) as ex:
        res = list(ex.map(go, pairs))
    bad = [(o, c) for o, c in res if c]
    if bad:
        sys.exit(f"합성 멈춤: 끝나지 않은 편 — {', '.join(f'{o}(종료 {c})' for o, c in bad)}(위 [출력] 줄)")


if __name__ == '__main__':
    main(sys.argv[1:])
