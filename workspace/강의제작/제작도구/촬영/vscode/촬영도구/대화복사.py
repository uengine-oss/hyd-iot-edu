"""대화 복사 — Codex 대화를 그 N번째 답까지 유료 시험 계정의 새 대화로 옮기고, 그 대화가 일할 시험 폴더(그 지점의 랩 파일)를 만든다. 원래 대화와 랩 폴더는 읽기만 한다.
언제: 랩을 고친 뒤 막혔던 자리에서 같은 대화를 갈라, 가이드 글 그대로 · 같은 내용을 낱말 · 순서만 바꿔 쓴 갖춘 부탁 · 「다 해 줘」를 갈래마다 따로 보내 랩이 제대로 도는지 볼 때
  (코딩랩 길 11). 갈래마다 이 도구를 부르고 보내고 결과 표를 남기는 것은 부탁시험.mjs가 한다.
쓰는 법(저장소 루트에서):
  PYTHONUTF8=1 .venv314/Scripts/python.exe workspace/강의제작/제작도구/촬영/vscode/촬영도구/대화복사.py --앞 <리허설 턴> <계정> <시험 이름> [--마른]
  PYTHONUTF8=1 .venv314/Scripts/python.exe …/대화복사.py <대화> <지점> <계정> <시험 이름> --폴더 <랩 폴더> [--덮기 <폴더> …] [--마른]
  --앞        학생 역 리허설의 턴 기록(…/luna_log/turnNN — rehearsal_turn.sh가 남긴다) 바로 앞에서 가른다. 대화는 그 턴 실행 머리의 session id와 workdir이 같은 기록,
              지점은 그 대화에서 그 턴의 부탁 앞까지 끝난 답 수, 랩 파일은 그 턴을 보내기 전 사본 turnNN.before/다. 그 턴이 새 대화의 첫 부탁이면 옮길 대화가 없어 멈춘다
  <대화>      원래 대화 — 기록 파일(rollout-….jsonl) 경로, 또는 대화 id(연습 폴더 자리의 계정 폴더 _codex_*/sessions · archived_sessions에서 찾는다 — 하나여야 한다)
  <지점>      몇째 답까지 이어받는가(1부터). 그 답의 task_complete 줄까지 옮기고 뒤는 버린다. 원래 대화의 끝난 답 수를 넘으면 멈춘다
  <계정>      시험 계정의 CODEX_HOME(계정 폴더는 코딩랩 길 6). 그 계정의 최근 기록이 무료 요금제(plan_type free)면 멈춘다 — 무료 계정은 학생과 같은 녹화 계정이라
              한도를 녹화에 남기고, 녹화 밖에서 부탁을 보내는 일은 유료 계정으로 한다(코딩랩 길 6). 요금제를 기록에서 찾지 못해도 멈춘다
  <시험 이름>  새로 만들 폴더(아직 없어야 한다) — <연습 폴더 자리>/<작업 폴더 이름>/<시험 이름>(CLAUDE.md 1절 — 학생 AI가 저장소 규칙 파일을 읽지 않게). 그 안에 원래 대화의
              폴더 이름으로 시험 폴더(새 대화가 일할 랩 폴더)와 이 도구의 기록 대화복사.json을 두고, 부탁시험.mjs의 턴 기록(luna_log · 갈래.json)도 쌓인다
  --폴더      시험 폴더에 복사할 랩 폴더(읽기만 한다). 랩 DB 연결 파일(.lab_connection.json · 랩_연결.json)은 옮기지 않는다 — 옮기면 시험이 원래 폴더의 랩 DB 컨테이너를 쓴다
  --덮기      그 지점의 랩 파일 사본(녹화 take의 <take>/랩사본 — app/features · output)을 시험 폴더 위에 덮는다(여럿이면 준 차례대로). 지점이 원래 대화의 끝이 아니면
              녹화 폴더는 그 뒤 답이 고친 판이므로, 그 지점의 답을 받은 구간 take의 사본을 준다
  --마른      아무것도 쓰지 않고 할 일과 검사 결과만 보인다
  --연습자리  연습 폴더 자리(기본 동기화.py PRACTICE)를 바꾸고 작업 폴더 자리 검사를 건너뛴다 — 자가시험이 저장소 밖 임시 자리에서 돌 때만 쓴다(부탁시험.mjs --자가시험)
하는 일: 기록 줄을 지점의 task_complete까지 옮기며 대화 id를 새 id(uuid7)로, 원래 폴더 경로를 시험 폴더 경로로 바꾼다. 경로는 글 안에 나오는 꼴(\\ 하나 · \\ 둘 · /, file:///와 그 안에서 마디마다 퍼센트 인코딩한 꼴(한글 폴더
  이름 — Codex 명령 기록의 cwd 「file:///D:/HYD-Practice/2026-12-08_%ED%86%B5…」, 답의 마크다운 링크 「(D:/HYD-Practice/2026-12-15_%ED%86%B5…)」), 마크다운 링크의 /D:/…) 그대로 구분자와 드라이브 글자의 대소문자를 지켜 바꾼다(값과 키 모두). 바꿀 것이 없는 줄은 글자 그대로 둔다(다시 써도 바이트가 같은 꼴이다 — 압축 JSON, 한글 그대로).
  새 기록은 <계정>/sessions/<오늘>/rollout-<지금>-<새 id>.jsonl이고, <시험 이름>/대화복사.json = {id, 계정, 기록, 원래, 원래계정, 지점, 답수, 폴더, 랩, 덮기, 앞, 만든때, 답}.
멈추는 때(파일 · 줄을 댄다): 대화를 못 찾거나 여럿 · 첫 줄이 session_meta가 아님 · 지점이 범위 밖 · 시험 계정이 무료이거나 요금제를 모름 · 시험 이름 폴더가 있거나 자리가 틀림 ·
  시험 폴더 경로에 새로 드는 마디(원래 대화의 폴더에 없는 마디 — 시험 이름 같은)가 r · n · t · b · f · v · u · x · 0으로 시작함(Codex가 경로를 \\ 하나로 적으면 「\\r」 같은 꼴이 글자 이스케이프로 읽혀 파일을 못 찾았다 —
  rehearsal-v84b 시험 turn01, 녹화 폴더 wdp-…에는 없던 막힘) · 바꾼 뒤에도 원래 폴더 경로 · 원래 폴더의 다른 이름 마디 · 원래 id가 한 줄이라도 남음(file:/// 밖의 URL 인코딩처럼
  이 도구가 모르는 꼴) · 랩 폴더 · 덮기 폴더가 없음 · --앞의 턴 기록 · 보내기 전 사본이 없거나 그 턴의 부탁을 그 대화에서 하나로 찾지 못함.
자가시험: 같은 명령에 --자가시험 하나만 주면, 저장소 밖 임시 자리에 흉내 계정(무료 · 유료)과 흉내 기록(경로 꼴 여섯 · 끝난 답 셋) · 흉내 리허설 턴 기록을 만들어
  두 길의 복사와 일부러 깨뜨린 입력을 돌린다(Codex를 부르지 않는다).
"""
import datetime
import json
import re
import shutil
import sys
import tempfile
import uuid
from urllib.parse import quote
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
sys.path.append(str(ROOT / 'workspace'))
sys.path.append(str(ROOT / 'workspace/강의제작/제작도구/실습시작/reference'))
import 동기화 as SYNC   # 연습 폴더 자리 PRACTICE와 자리 검사 task_of의 정본(CLAUDE.md 1절)
from prepare_rehearsal import check_root   # 시험 폴더 위 폴더에 AGENTS.md · CLAUDE.md · .git이 있으면 멈춘다(학생 AI가 함께 읽는다)

LAB_STATES = ('.lab_connection.json', '랩_연결.json')   # 랩 DB 연결 파일 — 동기화.py LAB_STATES와 같은 이름
SKIP_DIRS = ('luna_log', '__pycache__')
ESCAPE_START = 'rntbfvux0'   # \\ 뒤에 오면 글자 이스케이프로 읽히는 글자(위 머리말 「멈추는 때」)
ROLLOUTS = ('_codex_*/sessions/**/rollout-*.jsonl', '_codex_*/archived_sessions/rollout-*.jsonl')


class 멈춤(SystemExit):
    pass


def stop(msg):
    raise 멈춤('[대화복사] ' + msg)


def find_rollout(arg, practice):
    p = Path(arg)
    if p.suffix == '.jsonl':
        if not p.is_file():
            stop(f'대화 기록 파일이 없다: {p}')
        return p.resolve()
    if not re.fullmatch(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', arg):
        stop(f'<대화>는 rollout-….jsonl 경로나 대화 id(uuid)다: {arg}')
    hits = sorted(h for pat in ROLLOUTS for h in practice.glob(pat.replace('rollout-*', 'rollout-*-' + arg)))
    if len(hits) != 1:
        stop(f'대화 id {arg}의 기록이 {practice.as_posix()}/_codex_* 안에 {len(hits)}개 — 하나여야 한다(같은 id가 여럿이면 기록 파일 경로를 준다): ' + ' · '.join(h.as_posix() for h in hits))
    return hits[0].resolve()


def home_of(rollout):
    for a in rollout.parents:
        if a.name in ('sessions', 'archived_sessions'):
            return a.parent
    stop(f'{rollout}: 계정 폴더(…/sessions/ 또는 …/archived_sessions/) 안의 기록이 아니다')


def plan_of(home):
    """계정의 요금제 — 최근 기록에 남은 rate_limits의 plan_type(free · plus …). 기록에서 찾지 못하면 None."""
    for f in sorted(home.glob('sessions/**/rollout-*.jsonl'), key=lambda x: x.name, reverse=True)[:30]:
        got = re.findall(r'"plan_type":"(\w+)"', f.read_text(encoding='utf-8', errors='replace'))
        if got:
            return got[-1]
    return None


def parts_of(p):
    """Windows 경로를 (드라이브 글자, [마디 …])로. 구분자는 \\ · /."""
    m = re.match(r'^(?:file:///|/)?([A-Za-z]):[\\/]+(.*)$', str(p))
    if not m:
        stop(f'드라이브 글자로 시작하는 Windows 경로가 아니다: {p}')
    return m.group(1), [x for x in re.split(r'[\\/]+', m.group(2)) if x]


def same_path(a, b):
    return a[0].lower() == b[0].lower() and [s.lower() for s in a[1]] == [s.lower() for s in b[1]]


def path_pattern(drive, segs):
    # 구분자 하나(\\ · \\\\ · /)를 처음 마디에서 정하고 끝까지 같은 구분자로(역참조). 드라이브 · 마디는 대소문자 무시(Windows 경로)
    sep = r'(?P<s>\\\\|\\|/)'
    # 끝 마디 뒤에 이름이 이어지면(ontology-lab2 · ontology-lab.zip) 다른 경로라 바꾸지 않는다
    return re.compile(r'(?P<d>' + re.escape(drive) + r'):' + sep + r'(?P=s)'.join(re.escape(s) for s in segs) + r'(?![\w\-]|\.\w)', re.IGNORECASE)


def encoded_pattern(drive, segs):
    # 퍼센트 인코딩된 경로 — file:/// 안과 답의 마크다운 링크 (D:/…)에서 마디마다 인코딩된다(한글 마디 — 연습 폴더 자리의 작업 폴더 이름).
    # 구분자는 / 하나, 16진 글자는 대소문자 무시. 앞이 글자 · %이면 다른 경로의 한가운데라 바꾸지 않는다
    return re.compile(r'(?<![\w%])(?P<d>' + re.escape(drive) + r'):/' + '/'.join(re.escape(quote(s, safe='')) for s in segs) + r'(?![\w\-%]|\.\w)', re.IGNORECASE)


def make_replacer(src, dst):
    """[(바꿀 패턴, 바꿀 함수) …] — 그대로 쓴 꼴과 퍼센트 인코딩 꼴(file:/// 안 · 마크다운 링크)."""
    sd, ss = parts_of(src)
    dd, ds = parts_of(dst)

    def drive(m):
        return dd.lower() if m.group('d').islower() else dd.upper()

    def repl(m):
        return drive(m) + ':' + m.group('s') + m.group('s').join(ds)

    def repl_encoded(m):
        return drive(m) + ':/' + '/'.join(quote(s, safe='') for s in ds)
    return [(path_pattern(sd, ss), repl), (encoded_pattern(sd, ss), repl_encoded)]


def walk(v, fn):
    if isinstance(v, str):
        return fn(v)
    if isinstance(v, list):
        return [walk(x, fn) for x in v]
    if isinstance(v, dict):   # 키도 바꾼다 — 고친 파일 목록은 경로를 키로 쓴다(item_completed의 changes)
        return {fn(k): walk(x, fn) for k, x in v.items()}
    return v


def is_done(r):
    return r.get('type') == 'event_msg' and (r.get('payload') or {}).get('type') == 'task_complete'


def ask_text(r):
    """사용자가 보낸 부탁 글(빈칸을 하나로 접은 것). 환경 · 규칙 파일을 넣어 준 글과 부탁이 아닌 줄은 None."""
    p = r.get('payload') or {}
    if r.get('type') != 'response_item' or p.get('type') != 'message' or p.get('role') != 'user':
        return None
    t = ' '.join(' '.join(x.get('text', '') for x in p.get('content') or [] if isinstance(x, dict)).split())
    return None if t.startswith(('<', '# AGENTS.md instructions')) else t


def read_rows(f):
    raw = f.read_text(encoding='utf-8')
    if not raw.endswith('\n'):
        stop(f'{f}: 마지막 줄이 줄바꿈으로 끝나지 않는다 — 대화가 아직 쓰이는 중이면 끝난 뒤에 다시')
    lines = raw.split('\n')[:-1]
    rows = []
    for i, line in enumerate(lines, 1):
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as e:
            stop(f'{f}:{i}: JSON이 아니다 — {e}')
    return lines, rows


def from_turn(arg, practice):
    """리허설 턴 기록(…/luna_log/turnNN) → (원래 기록 파일, 지점, 그 턴을 보내기 전 랩 사본)."""
    p = Path(arg)
    m = re.fullmatch(r'(turn\d+)(?:\..*)?', p.name)
    if not m or p.parent.name != 'luna_log':
        stop(f'--앞은 학생 역 리허설의 턴 기록(…/luna_log/turnNN)이다: {arg}')
    base = str(p.parent / m.group(1))
    log, prompt, before = Path(base + '.log'), Path(base + '.prompt.txt'), Path(base + '.before')
    for f in (log, prompt):
        if not f.is_file():
            stop(f'턴 기록이 없다: {f}')
    if not before.is_dir():
        stop(f'{before}가 없다 — 턴마다 보내기 전 실습 폴더를 남기기(rehearsal_turn.sh) 전에 돈 리허설이다. 그 지점의 랩 파일을 알면 <대화> <지점> --폴더로 준다')
    head, sec = {}, 0
    for line in log.read_text(encoding='utf-8', errors='replace').splitlines():
        if line.rstrip('\r') == '--------':
            sec += 1
            if sec >= 2:
                break
            continue
        if sec == 1 and ': ' in line:
            k, v = line.split(': ', 1)
            head.setdefault(k.strip(), v.strip())
    sid, workdir = head.get('session id'), head.get('workdir')
    if not sid or not workdir:
        stop(f'{log}: 실행 머리에 session id · workdir가 없다')
    wd = parts_of(workdir)
    hits = []
    for h in sorted(h for pat in ROLLOUTS for h in practice.glob(pat.replace('rollout-*', 'rollout-*-' + sid))):
        with h.open(encoding='utf-8') as fh:
            cwd = ((json.loads(fh.readline()).get('payload') or {}).get('cwd'))
        if cwd and same_path(parts_of(cwd), wd):
            hits.append(h)
    if len(hits) != 1:
        stop(f'{log}: 대화 {sid}이고 폴더가 {workdir}인 기록이 {practice.as_posix()}/_codex_* 안에 {len(hits)}개 — 하나여야 한다: ' + ' · '.join(h.as_posix() for h in hits))
    want = ' '.join(prompt.read_text(encoding='utf-8').split())
    done, at = 0, []
    for r in read_rows(hits[0])[1]:
        if is_done(r):
            done += 1
        elif ask_text(r) == want:
            at.append(done)
    if len(at) != 1:
        stop(f'{prompt}: 그 턴의 부탁 글이 {hits[0].as_posix()}에 {len(at)}번 있다 — 하나여야 한다(그때는 <대화> <지점> --폴더로 준다)')
    if at[0] == 0:
        stop(f'{prompt}: 그 턴은 새 대화의 첫 부탁이라 옮길 대화가 없다 — 그 자리의 갈래는 새 대화로 보낸다(rehearsal_turn.sh new)')
    return hits[0].resolve(), at[0], before.resolve()


def plan(args):
    practice = Path(args.get('practice') or SYNC.PRACTICE)
    if args.get('앞'):
        src_file, n, lab = from_turn(args['앞'], practice)
    else:
        src_file, n = find_rollout(args['대화'], practice), args['지점']
        lab = Path(args['폴더']).resolve() if args.get('폴더') else None
    if not lab or not lab.is_dir():
        stop(f'--폴더(시험 폴더에 복사할 랩 폴더)가 없다: {lab}')
    src_home = home_of(src_file)
    lines, rows = read_rows(src_file)
    if not rows or rows[0].get('type') != 'session_meta':
        stop(f'{src_file}:1: 첫 줄이 session_meta가 아니다')
    meta = rows[0]['payload']
    old_id, src_cwd = meta.get('id'), meta.get('cwd')
    if not old_id or meta.get('session_id', old_id) != old_id:
        stop(f'{src_file}:1: session_meta의 id · session_id가 없거나 다르다')
    if not src_cwd:
        stop(f'{src_file}:1: session_meta에 cwd가 없다')
    done = [i for i, r in enumerate(rows) if is_done(r)]
    if not 1 <= n <= len(done):
        stop(f'지점 {n}: 원래 대화의 끝난 답은 {len(done)}개다(1 ~ {len(done)}) — {src_file}')
    cut = done[n - 1]
    dst_home = Path(args['계정']).resolve()
    if not dst_home.is_dir():
        stop(f'시험 계정 폴더가 없다: {dst_home}')
    plan_type = plan_of(dst_home)
    if plan_type in (None, 'free'):
        stop(f'시험 계정 {dst_home.as_posix()}의 요금제가 ' + ('기록에 없다' if plan_type is None else '무료(plan_type free)다') +
             ' — 무료 계정은 학생과 같은 녹화 계정이라 한도를 녹화에 남기고, 녹화 밖에서 부탁을 보내는 일은 유료 계정으로 한다(코딩랩 길 6)')
    root = Path(args['시험 이름']).resolve()
    if not args.get('practice'):
        if not root.is_relative_to(practice.resolve()):
            stop(f'{root}: 시험 이름 폴더는 {practice.as_posix()}/<작업 폴더 이름>/<시험 이름>에 만든다(CLAUDE.md 1절)')
        SYNC.task_of(root)
    if root.exists():
        stop(f'시험 이름 폴더가 이미 있다: {root} — 새 이름을 준다(덮어쓰지 않는다)')
    sd, ssegs = parts_of(src_cwd)
    test = root / ssegs[-1]
    td, tsegs = parts_of(test)
    # 막는 것은 시험이 새로 들이는 마디뿐이다 — 원래 대화의 폴더에도 같은 마디가 있으면(옮겨 오는 랩 폴더 이름 review-eval-lab · report-agent-lab 같은) 그 꼴은
    # 녹화 폴더와 시험 폴더가 똑같이 겪으니, 시험이 녹화에 없던 막힘을 만들지 않는다
    bad = [s for s in tsegs if s[0] in ESCAPE_START and s.lower() not in {x.lower() for x in ssegs}]
    if bad:
        stop(f'시험 폴더 경로의 마디 {bad}가 {"·".join(ESCAPE_START)} 가운데 하나로 시작한다 — Codex가 경로를 \\ 하나로 적으면 「\\{bad[0][0]}」가 글자 이스케이프로 읽혀 파일을 못 찾는다. 다른 이름을 준다')
    if same_path((sd, ssegs), (td, tsegs)):
        stop('시험 폴더가 원래 대화의 폴더와 같다')
    if test.is_relative_to(Path(f'{sd}:/', *ssegs)):
        stop(f'시험 폴더가 원래 대화의 폴더 안이다: {test}')
    k = next((i for i, (a, b) in enumerate(zip(ssegs, tsegs)) if a.lower() != b.lower()), min(len(ssegs), len(tsegs)))
    token = ssegs[k] if k < len(ssegs) else None   # 원래 폴더에만 있는 이름 마디 — 바꾼 뒤 이것이 남으면 이 도구가 모르는 꼴이 남은 것
    covers = [Path(c).resolve() for c in args.get('덮기') or []]
    for c in covers:
        if not c.is_dir():
            stop(f'--덮기 폴더가 없다: {c}')
    new_id = str(uuid.uuid7())
    replacers = make_replacer(src_cwd, str(test))

    def fix(s):
        for pat, repl in replacers:
            s = pat.sub(repl, s)
        return s.replace(old_id, new_id)
    out, changed = [], 0
    for i, (line, r) in enumerate(zip(lines[:cut + 1], rows[:cut + 1]), 1):
        r2 = walk(r, fix)
        if r2 != r:
            changed += 1
            line = json.dumps(r2, ensure_ascii=False, separators=(',', ':'))
        left = [w for w in (old_id, token) if w and w.lower() in line.lower()] + (['원래 폴더 경로'] if any(p.search(line) for p, _ in replacers) else [])
        if left:
            j = line.lower().find((left[0] if left[0] != '원래 폴더 경로' else ssegs[-1]).lower())
            stop(f'{src_file}:{i}: 바꾼 뒤에도 {left}가 남았다 — 이 도구가 모르는 꼴(URL 인코딩 등)이다: …{line[max(0, j - 60):j + 60]}…')
        out.append(line)
    now = datetime.datetime.now()
    dst_file = dst_home / 'sessions' / now.strftime('%Y/%m/%d') / f'rollout-{now.strftime("%Y-%m-%dT%H-%M-%S")}-{new_id}.jsonl'
    asks = [t[:80] for t in (ask_text(r) for r in rows[:cut + 1]) if t]
    answers = [' '.join(str((rows[i].get('payload') or {}).get('last_agent_message') or '').split())[:80] for i in done[:n]]
    return {'src_file': src_file, 'src_home': src_home, 'old_id': old_id, 'new_id': new_id, 'src_cwd': src_cwd, 'turns': len(done), 'n': n, 'kept': cut + 1,
            'lines': len(rows), 'changed': changed, 'out': out, 'dst_home': dst_home, 'plan_type': plan_type, 'dst_file': dst_file, 'root': root, 'test': test,
            'lab': lab, 'covers': covers, 'asks': asks, 'answers': answers}


def copy_lab(src, dst, covers):
    def ignore(d, names):
        return [x for x in names if x in LAB_STATES or x in SKIP_DIRS]
    shutil.copytree(src, dst, ignore=ignore)
    for c in covers:
        shutil.copytree(c, dst, dirs_exist_ok=True, ignore=ignore)
    left = [p for p in dst.rglob('*') if p.name in LAB_STATES]
    if left:
        stop(f'시험 폴더에 랩 DB 연결 파일이 남았다: {left}')


def run(args):
    P = plan(args)
    print(f"원래: {P['src_file'].as_posix()} — 끝난 답 {P['turns']}개 가운데 {P['n']}째까지({P['kept']}/{P['lines']}줄, 바꾼 줄 {P['changed']})")
    for i, (a, b) in enumerate(zip(P['asks'], P['answers']), 1):
        print(f'  {i}. 부탁 「{a}」 → 답 「{b}」')
    print(f"새 대화: {P['new_id']} → {P['dst_file'].as_posix()}(요금제 {P['plan_type']})")
    print(f"시험 폴더: {P['test'].as_posix()} ← {P['lab'].as_posix()}" + ''.join(f' + {c.as_posix()}' for c in P['covers']))
    if not (P['dst_home'] / 'auth.json').is_file():
        print(f"알림: {P['dst_home'].as_posix()}에 로그인(auth.json)이 없다 — 이 대화로 보내기 전에 사용자가 그 폴더로 로그인해야 한다")
    if args.get('마른'):
        print('마른 실행 — 아무것도 쓰지 않았다')
        return P
    check_root(P['test'])
    P['root'].mkdir(parents=True)
    copy_lab(P['lab'], P['test'], P['covers'])
    P['dst_file'].parent.mkdir(parents=True, exist_ok=True)
    with open(P['dst_file'], 'x', encoding='utf-8', newline='') as f:
        f.write('\n'.join(P['out']) + '\n')
    rec = {'id': P['new_id'], '계정': P['dst_home'].as_posix(), '기록': P['dst_file'].as_posix(), '원래': P['src_file'].as_posix(), '원래계정': P['src_home'].as_posix(),
           '지점': P['n'], '답수': P['turns'], '폴더': P['test'].as_posix(), '랩': P['lab'].as_posix(), '덮기': [c.as_posix() for c in P['covers']],
           '앞': Path(args['앞']).as_posix() if args.get('앞') else None, '만든때': datetime.datetime.now().isoformat(timespec='seconds'), '답': P['answers']}
    (P['root'] / '대화복사.json').write_text(json.dumps(rec, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    print(f"기록: {(P['root'] / '대화복사.json').as_posix()}")
    return P


USAGE = '쓰는 법: 대화복사.py --앞 <리허설 턴> <계정> <시험 이름> [--마른] | <대화> <지점> <계정> <시험 이름> --폴더 <랩 폴더> [--덮기 <폴더> …] [--마른]'


def parse(argv):
    pos, a, i = [], {'덮기': []}, 0
    while i < len(argv):
        x = argv[i]
        if x in ('--폴더', '--덮기', '--연습자리', '--앞'):
            if i + 1 >= len(argv):
                stop(f'{x} 뒤에 값이 없다')
            if x == '--덮기':
                a['덮기'].append(argv[i + 1])
            else:
                a[{'--폴더': '폴더', '--연습자리': 'practice', '--앞': '앞'}[x]] = argv[i + 1]
            i += 2
            continue
        if x == '--마른':
            a['마른'] = True
        elif x.startswith('--'):
            stop(f'모르는 선택: {x}')
        else:
            pos.append(x)
        i += 1
    if a.get('앞'):
        if len(pos) != 2 or a.get('폴더') or a['덮기']:
            stop(USAGE + ' — --앞에는 대화 · 지점 · --폴더 · --덮기를 주지 않는다(그 턴 기록이 정한다)')
        a.update({'계정': pos[0], '시험 이름': pos[1]})
        return a
    if len(pos) != 4:
        stop(USAGE)
    if not pos[1].isdigit():
        stop(f'<지점>은 1부터의 수다: {pos[1]}')
    a.update({'대화': pos[0], '지점': int(pos[1]), '계정': pos[2], '시험 이름': pos[3]})
    return a


# ── 자가시험: 흉내 계정 · 흉내 기록 · 흉내 리허설 턴으로 복사와 깨뜨린 입력을 돌린다(Codex를 부르지 않는다) ──
def dump(f, rows):
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text('\n'.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) for r in rows) + '\n', encoding='utf-8', newline='')


def fake_home(home, plan_type):
    """흉내 계정 — 요금제가 남은 기록 하나(plan_of가 읽는다)."""
    dump(home / 'sessions/2026/12/01/rollout-2026-12-01T00-00-00-01a20000-0000-7000-8000-0000000000aa.jsonl',
         [{'type': 'event_msg', 'payload': {'type': 'token_count', 'rate_limits': {'plan_type': plan_type}}}])


def selftest():
    root = Path(tempfile.mkdtemp(prefix='대화복사_자가시험_'))
    fails = []

    def check(ok, what):
        print(('  통과 · ' if ok else '  실패 · ') + what)
        if not ok:
            fails.append(what)
    try:
        prac = root / 'HYD-Practice'
        src_lab = prac / 'wdp-1234abcd' / 'ontology-lab'
        (src_lab / 'app/features').mkdir(parents=True)
        (src_lab / 'app/features/expected.csv').write_text('a,b\n', encoding='utf-8')
        (src_lab / '.lab_connection.json').write_text('{"id":"x"}', encoding='utf-8')
        cover = root / 'take' / '랩사본'
        (cover / 'app/features').mkdir(parents=True)
        (cover / 'app/features/expected.csv').write_text('a,b\n1,2\n', encoding='utf-8')
        old = '01a20000-0000-7000-8000-000000000001'
        w = str(src_lab).replace('/', '\\')
        d = w[0]
        f = w.replace(d + ':', d.lower() + ':', 1)
        s = w.replace('\\', '/')
        ask = lambda t: {'type': 'response_item', 'payload': {'type': 'message', 'role': 'user', 'content': [{'type': 'input_text', 'text': t}]}}
        rows = [{'type': 'session_meta', 'payload': {'id': old, 'session_id': old, 'cwd': f, 'originator': 'codex_vscode'}},
                {'type': 'event_msg', 'payload': {'type': 'task_started'}},
                ask('# AGENTS.md instructions for ' + w), ask('첫 부탁'),
                {'type': 'turn_context', 'payload': {'cwd': w, 'note': 'mkdir:"' + w.replace('\\', '\\\\') + '"', 'link': '[x](/' + s + '/app/x.csv)', 'uri': 'file:///' + s,
                                                  'uri_enc': 'file:///' + s[:3] + quote(s[3:]), 'link_enc': '[x](' + s[:3] + quote(s[3:]) + '/app/x.csv)'}},
                {'type': 'event_msg', 'payload': {'type': 'item_completed', 'thread_id': old, 'changes': {w + '\\app\\x.csv': {'type': 'update'}}}},
                {'type': 'event_msg', 'payload': {'type': 'task_complete', 'last_agent_message': '첫 답'}},
                ask('둘째 부탁'),
                {'type': 'event_msg', 'payload': {'type': 'task_complete', 'last_agent_message': '둘째 답 — ' + w + '\\app'}},
                ask('셋째 부탁'),
                {'type': 'event_msg', 'payload': {'type': 'task_complete', 'last_agent_message': '셋째 답'}}]
        h1, h2, hfree = prac / '_codex_a', prac / '_codex_b', prac / '_codex_free'
        src = h1 / 'sessions/2026/12/08' / f'rollout-2026-12-08T01-00-00-{old}.jsonl'
        dump(src, rows)
        fake_home(h1, 'plus')
        fake_home(h2, 'plus')
        fake_home(hfree, 'free')
        before = src.read_bytes()
        # 길 하나: <대화> <지점> --폴더 --덮기
        P = run({'practice': str(prac), '대화': str(src), '지점': 2, '계정': str(h2), '시험 이름': str(prac / '2026-12-08_시험' / 'case-a'), '폴더': str(src_lab), '덮기': [str(cover)]})
        test = P['test']
        text = P['dst_file'].read_text(encoding='utf-8')
        got = [json.loads(x) for x in text.splitlines()]
        tw = str(test).replace('/', '\\')
        check(test == prac / '2026-12-08_시험' / 'case-a' / 'ontology-lab', '시험 폴더 = <시험 이름>/<원래 폴더 이름>')
        check(len(got) == 9, '지점 2 = 둘째 task_complete까지 9줄')
        check(got[0]['payload']['id'] == P['new_id'] == got[0]['payload']['session_id'], 'session_meta의 id · session_id가 새 id')
        check(got[0]['payload']['cwd'] == tw.replace(tw[0] + ':', tw[0].lower() + ':', 1), '드라이브 소문자 꼴을 지킨 cwd')
        check(got[4]['payload']['cwd'] == tw, '\\ 하나 꼴')
        check(got[4]['payload']['note'] == 'mkdir:"' + tw.replace('\\', '\\\\') + '"', '\\ 둘 꼴')
        check(got[4]['payload']['link'] == '[x](/' + tw.replace('\\', '/') + '/app/x.csv)', '마크다운 /D:/ 꼴')
        check(got[4]['payload']['uri'] == 'file:///' + tw.replace('\\', '/'), 'file:/// 꼴')
        tu = tw.replace('\\', '/')
        check('%' in quote(tu[3:]) and got[4]['payload']['uri_enc'] == 'file:///' + tu[:3] + quote(tu[3:]), 'file:/// 안의 퍼센트 인코딩 꼴(한글 마디)')
        check(got[4]['payload']['link_enc'] == '[x](' + tu[:3] + quote(tu[3:]) + '/app/x.csv)', '마크다운 (D:/…) 안의 퍼센트 인코딩 꼴(한글 마디)')
        check(got[5]['payload']['thread_id'] == P['new_id'], '다른 줄의 id')
        check(list(got[5]['payload']['changes']) == [tw + '\\app\\x.csv'], '키로 쓴 경로(고친 파일 목록)')
        check(got[8]['payload']['last_agent_message'] == '둘째 답 — ' + tw + '\\app', '답 글 속 경로')
        check(old not in text and 'wdp-1234abcd' not in text, '원래 id · 폴더 이름이 남지 않음')
        check(P['asks'] == ['첫 부탁', '둘째 부탁'], '부탁 목록에서 규칙 파일 글은 뺌')
        check(src.read_bytes() == before, '원래 기록은 그대로')
        check((test / 'app/features/expected.csv').read_text(encoding='utf-8') == 'a,b\n1,2\n', '덮기가 시험 폴더 위에 덮임')
        check(not (test / '.lab_connection.json').exists(), '랩 DB 연결 파일은 옮기지 않음')
        check((src_lab / '.lab_connection.json').exists(), '원래 랩 폴더는 그대로')
        check(json.loads((test.parent / '대화복사.json').read_text(encoding='utf-8'))['id'] == P['new_id'], '대화복사.json')
        # 길 둘: --앞 <리허설 턴> — 흉내 리허설(유료 계정 h1의 codex_exec 대화, 턴 셋, 턴마다 보내기 전 사본)에서 셋째 턴 앞으로 같은 계정에 가른다
        reh = prac / '2026-12-08_시험' / 'reh' / 'ontology-lab'
        rid = '01a20000-0000-7000-8000-000000000003'
        rw = str(reh).replace('/', '\\')
        rrows = [{'type': 'session_meta', 'payload': {'id': rid, 'session_id': rid, 'cwd': rw, 'originator': 'codex_exec'}}]
        log = reh.parent / 'luna_log'
        for n, (p, a) in enumerate([('하나 부탁', '하나 답'), ('둘 부탁', '둘 답'), ('셋 부탁', '셋 답')], 1):
            (log / f'turn0{n}.before/app').mkdir(parents=True)
            (log / f'turn0{n}.before/app/step.txt').write_text(str(n - 1), encoding='utf-8')
            (log / f'turn0{n}.prompt.txt').write_text(p + '\n', encoding='utf-8')
            (log / f'turn0{n}.log').write_text(f'WARNING: x\nOpenAI Codex v0\n--------\nworkdir: {rw.replace(rw[0] + ":", rw[0].lower() + ":", 1)}\nmodel: m\nsession id: {rid}\n--------\nuser\n{p}\n', encoding='utf-8')
            rrows += [ask(p), {'type': 'event_msg', 'payload': {'type': 'task_complete', 'last_agent_message': a}}]
        (reh / 'app').mkdir(parents=True)
        (reh / 'app/step.txt').write_text('3', encoding='utf-8')
        dump(h1 / 'sessions/2026/12/08' / f'rollout-2026-12-08T02-00-00-{rid}.jsonl', rrows)
        dump(h2 / 'sessions/2026/12/08' / f'rollout-2026-12-08T02-00-00-{rid}.jsonl', [dict(rrows[0], payload=dict(rrows[0]['payload'], cwd='D:\\다른곳\\ontology-lab'))] + rrows[1:])   # 같은 id · 다른 폴더(복사본) — workdir로 가린다
        Q = run({'practice': str(prac), '앞': str(log / 'turn03'), '계정': str(h1), '시험 이름': str(prac / '2026-12-08_시험' / 'case-b')})
        qrows = [json.loads(x) for x in Q['dst_file'].read_text(encoding='utf-8').splitlines()]
        check(Q['n'] == 2 and len(qrows) == 5 and qrows[-1]['payload']['last_agent_message'] == '둘 답', '--앞 turn03 = 그 대화의 둘째 답까지')
        check((Q['test'] / 'app/step.txt').read_text(encoding='utf-8') == '2', '--앞의 랩 파일 = turn03을 보내기 전 사본')
        check(Q['src_home'] == h1.resolve(), '같은 id의 다른 폴더 기록은 workdir로 가림 · 리허설 계정과 같은 유료 계정에 가를 수 있음')
        check(json.loads((Q['root'] / '대화복사.json').read_text(encoding='utf-8'))['앞'].endswith('luna_log/turn03'), '대화복사.json에 앞 턴')
        # 일부러 깨뜨린 입력: 모두 까닭을 대며 멈춰야 한다
        bads = {
            '무료 계정': ({'계정': str(hfree)}, '무료(plan_type free)'),
            '요금제 모름': ({'계정': str(prac / 'wdp-1234abcd')}, '기록에 없다'),
            '지점 넘침': ({'지점': 4}, '끝난 답은 3개'),
            '이스케이프 마디': ({'시험 이름': str(prac / '2026-12-08_시험' / 'rehearsal-x')}, '글자 이스케이프'),
            '이미 있는 폴더': ({'시험 이름': str(prac / '2026-12-08_시험' / 'case-a')}, '이미 있다'),
            '첫 부탁 턴': ({'앞': str(log / 'turn01')}, '새 대화의 첫 부탁'),
            '사본 없는 턴': ({'앞': str(log / 'turn02')}, '보내기 전 실습 폴더'),
        }
        shutil.rmtree(log / 'turn02.before')
        for name, (over, why) in bads.items():
            a = {'practice': str(prac), '대화': str(src), '지점': 1, '계정': str(h2), '시험 이름': str(prac / '2026-12-08_시험' / ('case-' + str(len(name)))), '폴더': str(src_lab), '마른': True, **over}
            try:
                plan(a)
                check(False, f'깨뜨림 {name}: 멈추지 않음')
            except 멈춤 as e:
                print(f"  {'통과' if why in str(e) else '실패'} · 깨뜨림 {name}: {str(e)[:110]}")
                if why not in str(e):
                    fails.append(name)
        # 원래 폴더에도 있는 마디(옮겨 오는 랩 폴더 이름)가 r로 시작하면 받는다 — 시험이 새로 들이는 마디만 막는다
        src_r = prac / 'wdp-5678abcd' / 'review-lab'
        (src_r / 'app/features').mkdir(parents=True)
        id3 = '01a20000-0000-7000-8000-000000000003'
        src3 = h1 / 'sessions/2026/12/08' / f'rollout-2026-12-08T01-00-02-{id3}.jsonl'
        wr = str(src_r).replace('/', '\\')
        dump(src3, [dict(rows[0], payload=dict(rows[0]['payload'], id=id3, session_id=id3, cwd=wr)), rows[1],
                    {'type': 'turn_context', 'payload': {'cwd': wr}}, rows[6]])
        try:
            plan({'practice': str(prac), '대화': str(src3), '지점': 1, '계정': str(h2), '시험 이름': str(prac / '2026-12-08_시험' / 'case-r'), '폴더': str(src_r), '마른': True})
            check(True, '원래 폴더에도 있는 r로 시작하는 랩 폴더 이름은 받음')
        except 멈춤 as e:
            check(False, f'원래 폴더에도 있는 r로 시작하는 랩 폴더 이름을 막음: {str(e)[:110]}')
        try:
            plan({'practice': str(prac), '대화': str(src3), '지점': 1, '계정': str(h2), '시험 이름': str(prac / '2026-12-08_시험' / 'rx-case'), '폴더': str(src_r), '마른': True})
            check(False, '깨뜨림 새로 드는 r 마디(같은 원래 대화): 멈추지 않음')
        except 멈춤 as e:
            check('글자 이스케이프' in str(e), f'깨뜨림 새로 드는 r 마디(같은 원래 대화): {str(e)[:80]}')
        # 이 도구가 모르는 꼴(URL 인코딩)이 남으면 멈춘다
        enc = dict(rows[4]['payload'])
        enc['uri2'] = 'vscode://file/' + s.replace(':', '%3A')
        id2 = '01a20000-0000-7000-8000-000000000002'
        src2 = h1 / 'sessions/2026/12/08' / f'rollout-2026-12-08T01-00-01-{id2}.jsonl'
        dump(src2, [dict(rows[0], payload=dict(rows[0]['payload'], id=id2, session_id=id2)), rows[1], {'type': 'turn_context', 'payload': enc}, rows[6]])
        try:
            plan({'practice': str(prac), '대화': str(src2), '지점': 1, '계정': str(h2), '시험 이름': str(prac / '2026-12-08_시험' / 'case-enc'), '폴더': str(src_lab), '마른': True})
            check(False, '깨뜨림 모르는 꼴: 멈추지 않음')
        except 멈춤 as e:
            ok = '남았다' in str(e) and ':3:' in str(e)
            print(f"  {'통과' if ok else '실패'} · 깨뜨림 모르는 꼴: {str(e)[:110]}")
            if not ok:
                fails.append('모르는 꼴')
    finally:
        shutil.rmtree(root, ignore_errors=True)
    if fails:
        print(f'대화복사 자가시험 실패 {len(fails)}건: {fails}')
        sys.exit(1)
    print('대화복사 자가시험 통과')


if __name__ == '__main__':
    if sys.argv[1:] == ['--자가시험']:
        selftest()
    else:
        run(parse(sys.argv[1:]))
