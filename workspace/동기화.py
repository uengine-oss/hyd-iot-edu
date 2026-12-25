"""main 체크아웃에 겹쳐 둔 workspace 브랜치와 작업 폴더를 다룬다(체크아웃 · 그 색인 · 브랜치는 건드리지 않는다).
언제: 작업 폴더를 열 때 · 올리기 전후(순서 pull → commit → 바로 push) · 세션 시작 훅.
명령: PYTHONUTF8=1 .venv314/Scripts/python.exe workspace/동기화.py <아래 하나>
    시작 "제목"                         작업/<오늘>_<제목>/에 스펙.md · 기록.md 틀(클라우드는 커밋되는 근거/<오늘>_<제목>/에 — CLAUDE.md 7절)
    status [--자세히]                  열린 작업 폴더와, 로컬 작업 자료와 workspace 끝의 차이(개수만 — --자세히면 갈래마다 파일 20개까지)
    commit "메시지" [main 경로 …] [--만 workspace 경로 … | --만 --파일 <목록>]
                                      workspace = 지금 모습 그대로(--만이면 준 경로만), main = 준 경로만. origin이 앞서면 멈춘다.
                                      규칙 문서(지침 · 의뢰 틀 · .claude · CLAUDE.md · AGENTS.md · README · 남은일)가 바뀌면 가리킴검사 오류 0일 때만 붙는다
    push [main]                       작업 자료(workspace)를 올린다 — commit한 뒤 묻지 않고 바로. main은 학생 PC가 받는 판이라 사용자에게 물은 뒤
                                      `push main`으로만 함께 올린다. origin에 없는 커밋마다 키 검사 0일 때만 올리고, 끝에 이번에 올린 크기를 말한다
    pull                              origin/workspace를 받아 제자리에 푼다. 이 PC가 손대지 않은 파일만 원격 판으로 바꾸고, 이 PC 판(미커밋 ·
                                      올리지 않은 커밋)은 디스크에 둔다 — 갈라졌으면 로컬 끝을 origin으로 옮기고 그 커밋 파일은 다음 commit에 들어간다.
                                      둘 다 바꾼 글 파일은 서로 다른 줄만 고쳤으면 세 판으로 합쳐 디스크에 두고(이 PC의 고침은 미커밋으로 남는다),
                                      같은 줄을 고쳤거나 글 파일이 아니면 아무것도 쓰지 않고 멈춘다
    세션 [--훅]                         세션 시작 훅(--훅이면 훅이 stdin으로 준 JSON을 읽는다): 다시 연 세션은 그 세션이 고친 작업 폴더만,
                                      새 세션은 STALE_DAYS일 안에 바뀐 작업 폴더 이름만 보이고 나머지는 개수 한 줄 · origin보다 뒤처졌는지
    자가시험                            기록 고쳐 쓰기 검사를 일부러 깨뜨린 기록으로, 스펙 · 기록 틀이 없는 문서 · 규칙 번호를 가리키지 않는지, 정리가 이름을 댄 폴더만 지우는지 시험한다
    정리 [--실행 <작업 폴더 이름 …>]    스펙.md 「상태: 끝」 작업 폴더의 목록을 보이고, --실행이면 이름을 댄 것만 지운다(다른 세션의 「끝」 폴더는
                                      아직 사용자 답을 기다릴 수 있어 이름 없이 모두 지우지 않는다). 같은 이름의 연습 폴더와 그 안 랩 DB 연결 파일이
                                      가리키는 컨테이너(라벨 hyd.practice.id)도 익명 볼륨째 함께 지운다. 폴더 밖의 문서가 그 작업 폴더나 연습 폴더를
                                      가리키면 지우지 않는다. 상태 줄 꼴이 틀린 폴더가 하나라도 있으면 아무것도 지우지 않고 그 목록으로 실패한다
- 작업 폴더: 작업/<날짜>_<제목>/와 근거/<날짜>_<제목>/(클라우드) 모두. 스펙.md에 `상태: 진행|중단|끝` 줄이 있어야 한다(STATES).
  commit은 열린 작업 폴더의 기록.md에 `## 지금`이 둘 이상이거나, `~~` 취소선 항목이 남았거나, 「지금」 절이 NOW_WARN자를 넘으면 경고한다(기록은 고쳐 쓰고,
  끝낸 경위는 `## 지난 길`로 옮긴다 — 일하는방식 「함께 지킬 것」).
- 연습 폴더: 학생 AI가 저장소 규칙 파일을 읽지 않게 저장소 밖에 두는 학생 경로 시험 자리 PRACTICE(CLAUDE.md 1절). 작업 하나가 만드는 연습 폴더는
  PRACTICE/<작업 폴더 이름>/ 아래에 둔다 — 리허설 준비 · 장난감 시험 · 계정 채팅 시험이 task_of로 그 자리를 잡고, 정리가 작업 폴더와 함께 지운다.
- 받기(새 PC, main을 clone한 폴더에서, Git Bash): `git fetch origin workspace` → `git show origin/workspace:workspace/동기화.py > 동기화.py` →
  `PYTHONUTF8=1 python 동기화.py pull` → `rm 동기화.py`. PowerShell의 `>`는 인코딩을 바꿀 수 있어 쓰지 않는다.
- 빼는 것: .env 전부(.env.example은 넣음) · 캐시 · node_modules · worktrees · 슬라이드/ · 조각_저장/ · .claude/settings.local.json · .inspect.ndjson.
- 두 브랜치는 같은 경로를 갖지 않는다. commit은 main이 추적하는 경로를 workspace 트리에 넣지 않고(옛 끝에 있으면 뺀다), pull · status는 그 경로를
  보지도 쓰지도 않는다 — 같은 경로가 있으면 main 체크아웃에서 브랜치를 잘못 바꾸다 끊기거나 없는 파일만 되살릴 때 main 파일이 workspace 판으로
  남는다(2026-11-07 학생용 README.md가 그렇게 덮였다).
- 이력은 다시 쓰지 않는다(노션 링크가 커밋을 가리킨다) · 강제 push 없음 · 100 MiB 넘는 파일이 든 커밋, 학생 영상(산출물/영상/의 mp4)을 새로 넣는 커밋은
  만들지 않는다(영상은 Release 「영상」 — CLAUDE.md 2절, 도구 기존제작/tools/video/영상올리기.py).
"""
import contextlib, datetime, io, json, os, re, shutil, stat, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _toplevel():
    # 저장소 루트는 git에게 묻는다 — 새 PC에서 이 파일을 루트에 꺼내 돌려도 같은 루트가 나온다
    r = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=HERE, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"{HERE}: git 저장소 안이 아니다 — 저장소 폴더 안에서 돌린다")
    return Path(r.stdout.strip())


ROOT = _toplevel()
BRANCH = "workspace"
SCAN = ROOT / "workspace" / "secret_scan.py"
RULES_CHECK = ROOT / "workspace" / "강의제작" / "제작도구" / "검사" / "가리킴검사.py"   # 커밋에 든 경로를 받아, 규칙 문서가 들었으면 끊긴 가리킴을 잰다(어느 문서를 재는지는 그 도구가 정한다)
VIDEO_DIR = "workspace/강의제작/산출물/영상/"
WORK = ROOT / "작업"
CLOUD_WORK = ROOT / "workspace" / "강의제작" / "제작도구" / "근거"   # 클라우드 작업 폴더의 부모 — VM이 회수돼도 커밋으로 남는다(CLAUDE.md 7절)
PRACTICE = Path("D:/HYD-Practice") if os.name == "nt" else Path.home() / "HYD-Practice"   # 연습 폴더 자리(저장소 밖 — CLAUDE.md 1절)
LAB_STATES = (".lab_connection.json", "랩_연결.json")   # 랩 DB 연결 파일(새 구조 · 옛 구조 랩) — 그 id가 그 폴더 컨테이너의 라벨 값이다
LAB_LABEL = "hyd.practice.id"
REF_SUFFIXES = {".md", ".json", ".py", ".sh", ".txt", ".csv", ".yaml", ".yml", ".mjs", ".js", ".html"}
PATHS = ["workspace", ".claude", ".codex/hooks.json", ".github/workflows/guide-web.yml", "CLAUDE.md", "AGENTS.md"]
SKIP_DIRS = {"__pycache__", ".pytest_cache", "node_modules", "worktrees", "슬라이드", "조각_저장"}   # 둘 다 도구가 다시 만든다
SKIP_FILES = {".claude/settings.local.json"}
GITHUB_FILE_LIMIT, GITHUB_FILE_WARN = 100 * 1024 ** 2, 50 * 1024 ** 2
INDEX_CFG = ("-c", "core.autocrlf=false", "-c", "core.splitIndex=false", "-c", "core.fsmonitor=false")   # 따로 색인은 이 PC 설정과 상관없이 늘 이 값으로
OLD_VERSION = re.compile(r"(?:[_-]v\d+|[_-]\d{8}|[_ -]?사본\d*| \(\d+\))$", re.I)
STATES = ("진행", "중단", "끝")
STALE_DAYS = 3
CLOSE_DAYS = 7   # 이만큼 그대로인 작업 폴더는 세션 시작 때 닫을 후보로 이름을 알린다(지우지 않는다)
NOW_WARN = 5000   # 기록.md 「지금」 절이 이보다 길면 경고만 한다 — 갈래 카드에 지난 경위가 쌓였다는 신호(맞춰야 할 숫자가 아니다)
HOOK_STATE = ROOT / "작업" / "_훅"   # guide_gate.py가 세션마다 고친 작업 폴더를 적는 자리(<세션>__main.json의 「편집」)
SPEC = """# {title}

- 시작: {day} · 상태: 진행
- 상태는 `진행` · `중단` · `끝` 셋 가운데 하나다. 일이 끝나면 「끝」으로 바꾸고 `<py> workspace/동기화.py 정리 --실행 <이 폴더 이름>`으로 지운다(클라우드는 지운 것을 커밋한다).

## 의도
(무엇을 왜 — 누가 무엇을 보고 무엇이 좋아지나)

## 편 카드
- 무엇: (과정 · 회차 · 편, 하는 것 · 빼는 것과 까닭)
- 재료: (다시 쓸 판 — 확정 판 · 산 음성 · 녹화 조각 · 장 토막. 자리는 일하는방식 「길」)
- 끝의 모양: (사용자가 무엇을 보고 OK하면 끝인가)

## 읽을 문서
- workspace/강의제작/지침/일하는방식.md · 교재기준.md와 그 일 문서(일하는방식 「어디에 무엇이 있나」), 본보기.md의 같은 종류 줄
"""
LOG = """# {title} — 기록

덧붙이지 않고 고쳐 쓴다. 새 세션은 「지난 길」 앞까지만 읽는다. 인계는 「지금」의 제 갈래 카드를 다시 쓰는 것이다(덧대는 블록 · 취소선을 남기지 않는다).

## 지금
(갈래 하나에 카드 하나 — 갈래가 하나면 카드도 하나다. 지난 경위는 쓰지 않고 「지난 길」로 옮긴다)
### (갈래 이름) — (맡은 세션)
- 판: (지금 산출물의 커밋 또는 sha와 어디까지 됐는지)
- 다음 한 걸음: {day} 시작 — (바로 할 일 하나와 그 명령)
- 기다리는 것: (사용자 답 · 다른 세션 결과 — 없으면 없음)
- 정한 것: (지금도 유효한 결정과 그 까닭 — 이어받는 세션이 뒤집지 않게)
- 실패한 시도 · 피할 것: (해 봤는데 안 된 길과 까닭 — 없으면 없음)

## 사용자 원문
(이 일에서 사용자가 한 말을 원문 그대로 적는다. 짚은 말은 그 자리를 고치는 재료다. 규칙 문서로 올리는 것은 모든 회차의 기본값이 바뀌는 결정뿐이고, 올릴 때는 덧붙이지 않고 그 문단을 새로 쓴다(일하는방식 「함께 지킬 것」). 다른 세션 · 서브에이전트에 사용자 말을 전할 때는 이 원문을 그대로 붙인다)

## 확정 장부
(사용자가 실물을 보고 확정한 것만: 원문 · 날짜 · 판)

## 남은 일
(끝낸 줄은 지운다)

## 지난 길
(끝낸 단계의 경위와 판단 — 새 세션은 읽지 않는다. 다시 볼 일이 없으면 지운다, git에 남는다)
"""


def git(*a, env=None, inp=None):
    r = subprocess.run(["git", "-c", "core.quotepath=false", *a], cwd=ROOT, env=env, input=inp, capture_output=True)
    if r.returncode:
        sys.exit(f"git {' '.join(a[:3])}: {r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout.decode("utf-8", "replace")


def is_env(name):
    base = name.rsplit("/", 1)[-1]
    return base == ".env" or (base.startswith(".env.") and base != ".env.example")


def main_tracked():
    """main 체크아웃의 색인이 추적하는 경로 — workspace 브랜치는 이 경로를 갖지 않는다(머리말)."""
    return set(filter(None, git("ls-files", "-z").split("\0")))


def local_files(need=True):
    main = main_tracked()
    files = []
    for top in PATHS:
        p = ROOT / top
        if p.is_file():
            cand = [p]
        elif p.is_dir():
            cand = [f for f in p.rglob("*") if f.is_file() and not SKIP_DIRS & set(f.relative_to(ROOT).parts)]
        else:
            continue
        for f in cand:
            rel = f.relative_to(ROOT).as_posix()
            if rel in main or rel in SKIP_FILES or is_env(rel) or rel.endswith((".pyc", ".inspect.ndjson")):
                continue
            files.append(rel)
    if need and not any(f.startswith("workspace/") for f in files):
        sys.exit(f"{ROOT / 'workspace'}: 작업 자료가 없다 — 먼저 `python workspace/동기화.py pull`")
    return sorted(files)


def old_versions(files):
    """산출물 안에서 같은 폴더 · 같은 이름에 판 꼬리만 다른 파일 묶음."""
    groups = {}
    for f in files:
        if not f.startswith("workspace/강의제작/산출물/"):
            continue
        p = Path(f)
        groups.setdefault((p.parent.as_posix(), OLD_VERSION.sub("", p.stem), p.suffix), []).append(f)
    return [g for g in groups.values() if len(g) > 1]


def tip(ref=f"refs/heads/{BRANCH}"):
    return git("rev-parse", "--verify", "-q", ref).strip()


def rev(ref):
    """있으면 커밋 id, 없으면 ''(새 PC의 로컬 workspace 처럼)."""
    r = subprocess.run(["git", "rev-parse", "--verify", "-q", f"{ref}^{{commit}}"], cwd=ROOT, capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def is_ancestor(a, b):
    return subprocess.run(["git", "merge-base", "--is-ancestor", a, b], cwd=ROOT).returncode == 0


def fetch_origin():
    """origin의 workspace 끝 커밋. 이 저장소의 fetch 설정은 main만 받으므로 이름으로 받아 온다."""
    git("fetch", "-q", "origin", f"+refs/heads/{BRANCH}:refs/remotes/origin/{BRANCH}")
    return rev(f"refs/remotes/origin/{BRANCH}")


def check_sizes(old_tree, new_tree):
    """새 트리가 넣는 파일 판 — GitHub 한도를 넘거나 학생 영상 mp4를 넣으면 커밋 전에 이름과 크기로 멈춘다."""
    blobs = {}
    for line in git("diff-tree", "-r", "--no-renames", old_tree, new_tree).splitlines():
        meta, path = line.split("\t", 1)
        if meta.split()[3] != "0" * 40:
            blobs[path] = meta.split()[3]
    if not blobs:
        return
    vids = [p for p in blobs if p.startswith(VIDEO_DIR) and p.lower().endswith(".mp4")]
    if vids:
        sys.exit("학생 영상 mp4는 git에 넣지 않는다(이력 7 GB를 넘어 Release 「영상」에 둔다 — CLAUDE.md 2절). "
                 "`영상올리기.py`로 올리고 이 파일은 커밋에서 뺀다:\n  " + "\n  ".join(vids))
    sizes = dict(zip(blobs, map(int, git("cat-file", "--batch-check=%(objectsize)", inp="\n".join(blobs.values()).encode() + b"\n").split())))
    mib = lambda n: f"{n / 1024 ** 2:.1f} MiB"
    for path, size in sizes.items():
        if GITHUB_FILE_WARN < size <= GITHUB_FILE_LIMIT:
            print(f"경고 — GitHub 가 경고하는 크기(50 MiB 초과): {path} {mib(size)}")
    big = [f"{path} {mib(size)}" for path, size in sizes.items() if size > GITHUB_FILE_LIMIT]
    if big:
        sys.exit("GitHub 는 100 MiB 넘는 파일이 든 push 를 거절한다(이력은 다시 쓰지 않으므로 커밋하지 않았다) — 줄이거나 git 밖으로 옮긴다:\n  "
                 + "\n  ".join(big))


def synced_index(files, d):
    """files를 담은 색인을 임시 폴더 d에 두고 그 환경을 돌려준다(commit · status · pull이 같이 쓴다).
    이 PC 전용 사본(.git/hyd-workspace.index)에서 시작해 stat이 바뀐 파일만 다시 해시한다 — 줄끝은 늘 core.autocrlf=false + .gitattributes,
    .gitattributes가 사본보다 새로우면 처음부터. 사본은 복사해 쓰고 끝나면 갈아 끼우므로 여러 세션이 함께 돌아도 lock이 부딪치지 않고,
    늦게 쓴 쪽이 이겨도 남는 것은 캐시뿐이다(내용 판정은 git의 stat 비교가 지킨다)."""
    keep = ROOT / git("rev-parse", "--git-path", "hyd-workspace.index").strip()
    index, attrs = Path(d) / "index", ROOT / ".gitattributes"
    env = dict(os.environ, GIT_INDEX_FILE=str(index))
    with contextlib.suppress(OSError):                 # 사본이 없으면 빈 색인에서(mtime을 지켜야 git이 같은 초에 고친 파일을 다시 본다)
        if not attrs.exists() or keep.stat().st_mtime > attrs.stat().st_mtime:
            shutil.copy2(keep, index)
    have = subprocess.run(["git", *INDEX_CFG, "ls-files", "-z"], cwd=ROOT, env=env, capture_output=True)
    if have.returncode:                                # 깨진 사본은 버린다
        index.unlink(missing_ok=True)
        old = set()
    else:
        old = set(filter(None, have.stdout.decode("utf-8", "replace").split("\0")))
    gone = sorted(old - set(files))                    # 로컬에서 지웠거나 빼는 자리가 된 파일(옛 판이 넣던 README.md도)
    if gone:
        git(*INDEX_CFG, "update-index", "--force-remove", "-z", "--stdin", env=env, inp="".join(p + "\0" for p in gone).encode("utf-8"))
    if files:
        git(*INDEX_CFG, "update-index", "--add", "-z", "--stdin", env=env, inp="".join(p + "\0" for p in files).encode("utf-8"))
    part = keep.with_name(f"{keep.name}.{os.getpid()}")
    with contextlib.suppress(OSError):                 # 못 갈아 끼우면(다른 세션이 읽는 중인 Windows 등) 다음에 다시 해시할 뿐이다
        shutil.copy2(index, part)
        os.replace(part, keep)
    with contextlib.suppress(OSError):
        part.unlink(missing_ok=True)
    return env


def raw_blobs(paths):
    """{경로: 파일 바이트 그대로의 블롭}(--no-filters, 객체를 쓰지 않음). 없는 파일은 뺀다."""
    have = [p for p in paths if (ROOT / p).is_file()]
    if not have:
        return {}
    return dict(zip(have, git("hash-object", "--no-filters", "--stdin-paths", inp=("\n".join(have) + "\n").encode("utf-8")).split()))


def branch_bytes(now, *branches):
    """now {경로: 블롭} 가운데 어느 브랜치 판과도 다른 것을 파일 바이트 그대로 다시 해시해, 한 판과 같으면 그 판의 블롭으로 바꾼 사본.
    브랜치에 정규화 전 바이트(CRLF 등)로 들어간 파일은 .gitattributes(text=auto eol=lf)로 해시하면 블롭이 달라진다 — 이 PC가 고친 것이 아니므로
    status는 「내용 다름」으로, pull은 「이 PC에서 고침」으로, commit은 줄끝만 바꾼 판으로 다루지 않는다."""
    odd = [n for n, b in now.items() if any(n in br for br in branches) and not any(br.get(n) == b for br in branches)]
    out = dict(now)
    for n, b in raw_blobs(odd).items():
        if any(br.get(n) == b for br in branches):
            out[n] = b
    return out


def keep_branch_bytes(env, branch, names):
    """색인에서 branch_bytes가 브랜치 판으로 본 이름을 그 블롭으로 되돌린다(커밋 트리가 줄끝만 바꾼 판을 담지 않게)."""
    now = {n: b for n, b in index_blobs(env).items() if n in set(names)}
    fix = {n: b for n, b in branch_bytes(now, branch).items() if b != now[n]}
    if fix:
        modes = {}
        for e in filter(None, git("ls-files", "-s", "-z", env=env).split("\0")):   # 경로를 인자로 주면 고칠 파일이 많을 때 Windows 명령 줄 길이(WinError 206)를 넘는다
            meta, n = e.split("\t", 1)
            if n in fix:
                modes[n] = meta.split()[0]
        git(*INDEX_CFG, "update-index", "--index-info", env=env, inp="".join(f"{modes[n]} {b}\t{n}\n" for n, b in fix.items()).encode("utf-8"))
    return env


def index_blobs(env):
    """{경로: 블롭} — synced_index가 만든 색인의 판."""
    out = {}
    for e in filter(None, git("ls-files", "-s", "-z", env=env).split("\0")):
        meta, n = e.split("\t", 1)
        out[n] = meta.split()[1]
    return out


def build_tree(files, t):
    with tempfile.TemporaryDirectory() as d:
        return git("write-tree", env=keep_branch_bytes(synced_index(files, d), tree_blobs(t), files)).strip()


def scan(*args):
    return subprocess.run([sys.executable, str(SCAN), *args], cwd=ROOT).returncode == 0


def tasks():
    """열린 작업 폴더: 작업/<날짜>_<제목>/와 근거/<날짜>_<제목>/(클라우드 작업 폴더). 근거/의 날짜 폴더도 스펙.md가 있어야 하고, 없으면 꼴 틀림이다."""
    pat = "[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]_*"
    return sorted((p for base in (WORK, CLOUD_WORK) if base.is_dir() for p in base.glob(pat) if p.is_dir()), key=lambda p: p.name)


def task_of(path):
    """path(작업/<이름>/… · 근거/<이름>/… · PRACTICE/<이름>/…)가 속한 작업 폴더. 연습 폴더는 작업 폴더 이름 아래에만 만든다(CLAUDE.md 1절) —
    그 꼴이 아니거나 그 이름의 작업 폴더가 없으면 까닭과 함께 끝낸다. 리허설 준비 · 장난감 시험 · 계정 채팅 시험이 자리를 잡을 때 부른다."""
    p = Path(path).resolve()
    for base in (WORK, CLOUD_WORK, PRACTICE):
        base = base.resolve()
        if p != base and p.is_relative_to(base):
            name = p.relative_to(base).parts[0]
            found = [t for t in tasks() if t.name == name]
            if not found:
                sys.exit(f"{p.as_posix()}: 이름이 「{name}」인 작업 폴더가 없다 — `동기화.py 시작 \"제목\"`으로 연 작업 폴더 이름 아래에 둔다(CLAUDE.md 1절)")
            return found[0]
    sys.exit(f"{p.as_posix()}: 작업 폴더(작업/<날짜>_<제목>/) 안도, 연습 폴더 자리({PRACTICE.as_posix()}/<작업 폴더 이름>/) 아래도 아니다(CLAUDE.md 1절)")


def docker(*args):
    exe = shutil.which("docker")
    if not exe:
        sys.exit(f"docker 명령이 없어 연습 폴더의 랩 DB 컨테이너를 지우지 못했다 — Docker를 켠 뒤 다시(docker {' '.join(args[:2])})")
    r = subprocess.run([exe, *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        sys.exit(f"docker {' '.join(args[:2])}: {(r.stderr or r.stdout).strip()} — 아무것도 더 지우지 않았다")
    return r.stdout


def lab_containers(folder):
    """연습 폴더 안 랩 DB 연결 파일(LAB_STATES)의 id와 라벨 hyd.practice.id가 같은 컨테이너 이름. 다른 폴더의 랩 DB는 고르지 않는다."""
    ids = set()
    for f in folder.rglob("*"):
        if f.name in LAB_STATES and f.is_file():
            try:
                ids.add(json.loads(f.read_text(encoding="utf-8"))["id"])
            except (OSError, ValueError, KeyError, TypeError) as e:
                sys.exit(f"{f.as_posix()}: 랩 DB 연결 파일에서 id를 읽지 못했다({e!r}) — 그 폴더의 컨테이너를 가릴 수 없어 아무것도 지우지 않았다")
    return [n for i in sorted(ids) for n in docker("ps", "-a", "--filter", f"label={LAB_LABEL}={i}", "--format", "{{.Names}}").split()]


def remove_tree(p):
    """폴더를 지운다. 읽기 전용 파일(실습 폴더 안 .git 등)은 쓰기를 풀고 다시 지우고, 그래도 안 되면 그 경로로 실패한다."""
    def again(fn, path, _exc):
        os.chmod(path, stat.S_IWRITE)
        fn(path)
    shutil.rmtree(p, onexc=again)


def state(task):
    """스펙.md의 `상태: <진행|중단|끝>` 값. 스펙이 없거나 줄 꼴 · 값이 틀리면 「꼴 틀림 — 까닭」(정리가 이것으로 실패한다)."""
    spec = task / "스펙.md"
    if not spec.is_file():
        return "꼴 틀림 — 스펙.md 없음"
    m = re.search(r"상태:[ \t]*(\S+)", spec.read_text(encoding="utf-8"))
    if not m:
        return f"꼴 틀림 — `상태: {'|'.join(STATES)}` 줄 없음(콜론 빠짐 등)"
    if m.group(1) not in STATES:
        return f"꼴 틀림 — 상태 「{m.group(1)}」는 {'·'.join(STATES)} 밖" + ("(예전 「확정」은 「끝」)" if m.group(1) == "확정" else "")
    return m.group(1)


def age_days(task):
    """작업 폴더가 마지막으로 바뀐 뒤 지난 날 수: 폴더 바로 아래 파일의 가장 늦은 수정 시각(큰 출력 하위 폴더는 훑지 않는다).
    폴더 자체의 시각은 안의 파일을 지울 때도 바뀌므로 파일이 없을 때만 쓴다."""
    t = max((f.stat().st_mtime for f in task.iterdir() if f.is_file()), default=task.stat().st_mtime)
    return (datetime.datetime.now().timestamp() - t) / 86400


def now_line(t):
    """기록.md 「지금」 절의 첫 항목 앞부분 — 오래된 폴더가 무슨 일이었는지 세션 시작 알림에서 바로 보이게 한다."""
    f = t / "기록.md"
    if not f.is_file():
        return "기록.md 없음"
    lines = f.read_text(encoding="utf-8").splitlines()
    i = next((k for k, l in enumerate(lines) if l.strip() == "## 지금"), None)
    first = next((l for l in lines[i + 1:] if l.startswith("- ")), None) if i is not None else None
    return first[2:122] + ("…" if len(first) > 122 else "") if first else "「지금」 절이 비어 있음"


def task_line(t):
    days = age_days(t)
    if days <= STALE_DAYS:
        return f"{t.parent.name}/{t.name} · 상태 {state(t)}"
    return f"{t.parent.name}/{t.name} · 상태 {state(t)} · 오래됨 {days:.0f}일 — 맡은 세션이 닫을지(끝) · 멈출지(중단) 정한다\n    지금: {now_line(t)}"


def now_section(lines):
    """기록.md 줄들에서 「지금」 절의 (첫 줄 번호, 글자 수). 절이 없으면 None."""
    i = next((k for k, l in enumerate(lines) if re.match(r"##\s*지금(?!\S)", l)), None)
    if i is None:
        return None
    end = next((k for k in range(i + 1, len(lines)) if lines[k].startswith("## ")), len(lines))
    return i + 1, sum(len(l) + 1 for l in lines[i + 1:end])


def record_problems(lines):
    """기록.md 줄들의 고쳐 쓰기 위반 [(줄, 까닭)]: `## 지금` 절이 둘 이상 · `~~` 취소선이 남음 · 「지금」이 NOW_WARN자를 넘음."""
    out = []
    now = [i for i, l in enumerate(lines, 1) if re.match(r"##\s*지금(?!\S)", l)]
    if len(now) > 1:
        out.append((now[0], f"`## 지금` 절이 {len(now)}개({','.join(map(str, now))}줄) — 하나로 다시 쓴다"))
    out += [(i, "`~~` 취소선 항목 — 끝낸 줄은 지운다") for i, l in enumerate(lines, 1) if re.search(r"~~[^~]+~~", l)]
    sec = now_section(lines)
    if sec and sec[1] > NOW_WARN:
        out.append((sec[0], f"「지금」 절이 {sec[1]:,}자 — 갈래 카드에는 지금 상태만 두고 끝낸 경위는 `## 지난 길`로 옮긴다"))
    return out


def log_warnings():
    """열린 작업 폴더 기록.md의 고쳐 쓰기 위반 [(파일:줄, 까닭)] — commit이 경고만 한다."""
    out = []
    for t in tasks():
        f = t / "기록.md"
        if f.is_file():
            rel = f.relative_to(ROOT).as_posix()
            out += [(f"{rel}:{i}", why) for i, why in record_problems(f.read_text(encoding="utf-8").splitlines())]
    return out


def start(title):
    name = re.sub(r"[\\/:*?\"<>|\s]+", "-", title.strip()).strip("-")
    if not name:
        sys.exit("제목이 비었다")
    day = datetime.date.today().isoformat()
    cloud = os.environ.get("CLAUDE_CODE_REMOTE") == "true"
    d = (CLOUD_WORK if cloud else WORK) / f"{day}_{name}"
    if d.exists():
        sys.exit(f"이미 있다: {d.relative_to(ROOT).as_posix()}")
    d.mkdir(parents=True)
    (d / "스펙.md").write_text(SPEC.format(title=title.strip(), day=day), encoding="utf-8")
    (d / "기록.md").write_text(LOG.format(title=title.strip(), day=day), encoding="utf-8")
    print(f"만듦 {d.relative_to(ROOT).as_posix()}/스펙.md · 기록.md")
    if cloud:
        print(f"클라우드: 이 폴더(스펙 · 기록 · 판정 · 텍스트 실행 출력)는 조각을 닫을 때마다 커밋 · push한다. 렌더 · 영상 출력 같은 큰 중간 파일은 작업/{d.name}/에 둔다")


def behind_note(local, origin):
    """로컬 끝이 origin보다 뒤면 경고 한 줄. 클라우드 세션이 함께 올리므로 아래 차이가 옛 기준일 수 있다."""
    n = int(git("rev-list", "--count", f"{local}..{origin}").strip())
    return f"⚠ origin이 {n}커밋 앞선다({local[:8]} → {origin[:8]}) — 아래 차이는 옛 기준이다. 먼저 pull" if n else ""


def status(detail=False):
    for t in tasks():
        print(f"작업 {task_line(t)}")
    t = tip()
    note = behind_note(t, fetch_origin())
    if note:
        print(note)
    remote = set(tree_blobs(t))
    files = local_files()
    local = set(files)
    changed = changed_files(t, local & remote, files)
    print(f"workspace {t[:8]} · 로컬 {len(local)}개 · workspace {len(remote)}개 · 로컬에만 {len(local - remote)} · workspace에만 {len(remote - local)} · 내용 다름 {len(changed)}")
    if not detail:
        if local - remote or remote - local or changed:
            print("  파일 목록은 `status --자세히`")
        return
    for f in sorted(local - remote)[:20]: print(f"  로컬에만      {f}")
    for f in sorted(remote - local)[:20]: print(f"  workspace에만 {f}")
    for f in changed[:20]: print(f"  내용 다름     {f}")


def changed_files(t, names, files):
    """names 가운데 브랜치 끝과 내용(블롭)이 다른 로컬 파일. 커밋과 같은 색인(synced_index)으로 견주므로 바뀐 파일만 다시 해시하고,
    그 판은 .git에 쓰인다(다음 commit이 다시 쓰지 않는다)."""
    tree = tree_blobs(t)
    with tempfile.TemporaryDirectory() as d:
        now = index_blobs(keep_branch_bytes(synced_index(files, d), tree, names))
    return [f for f in sorted(names) if now[f] != tree.get(f)]


def split_only(args):
    """commit 인자를 (main 경로, --만 뒤의 workspace 경로 또는 None)으로 나눈다."""
    if "--만" not in args:
        return args, None
    i = args.index("--만")
    paths = args[i + 1:]
    if paths[:1] == ["--파일"]:          # 경로가 많아 명령 줄 길이를 넘을 때: 한 줄에 한 경로인 목록 파일
        if len(paths) != 2:
            sys.exit("--만 --파일 뒤에는 목록 파일 하나만 준다")
        paths = [l.strip() for l in Path(paths[1]).read_text(encoding="utf-8").splitlines() if l.strip()]
    if not paths:
        sys.exit("--만 뒤에 올릴 workspace 경로가 없다")
    return args[:i], [a.replace("\\", "/").rstrip("/") for a in paths]


def build_tree_only(t, paths, files):
    """브랜치 끝의 트리에서 준 경로만 지금 모습으로 바꾼다. 준 경로가 어느 쪽에도 없으면 멈춘다."""
    inside = lambda f, p: f == p or f.startswith(p + "/")
    remote = git("ls-tree", "-r", "--name-only", "-z", t).split("\0")
    add = []
    for p in paths:
        here = [f for f in files if inside(f, p)]
        if not here and not any(inside(f, p) for f in remote):
            sys.exit(f"--만 {p}: 로컬에도 workspace 브랜치에도 없다")
        add += here
    with tempfile.TemporaryDirectory() as d:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(d) / "index"))
        git("read-tree", t, env=env)
        main = sorted(main_tracked() & set(remote))   # 옛 끝에 든 main 경로(옛 판이 만든 README.md)는 뺀다 — 두 브랜치는 같은 경로를 갖지 않는다
        if main:
            git("update-index", "--force-remove", "-z", "--stdin", env=env, inp="".join(p + "\0" for p in main).encode("utf-8"))
        gonelist = Path(d) / "paths"         # 경로가 많으면 명령 줄 길이(Windows 32k)를 넘으므로 목록 파일로 넘긴다
        gonelist.write_text("\n".join(paths) + "\n", encoding="utf-8")
        git("rm", "-r", "-q", "-f", "--cached", "--ignore-unmatch", f"--pathspec-from-file={gonelist}", env=env)
        if add:
            listfile = Path(d) / "list"
            listfile.write_text("\n".join(add) + "\n", encoding="utf-8")
            git("-c", "core.autocrlf=false", "add", "-f", f"--pathspec-from-file={listfile}", env=env)
            keep_branch_bytes(env, tree_blobs(t), add)
        return git("write-tree", env=env).strip()


def check_rules(old, new):
    """커밋에 든 경로를 가리킴검사에 넘긴다. 규칙 문서가 들었으면 그 도구가 끊긴 경로 · 지운 문서 · 없는 걸음을 가리키는 줄을 재고, 하나라도 있으면 붙이지 않는다."""
    names = [n for n in git("diff-tree", "-r", "--name-only", "-z", old, new).split("\0") if n]
    with tempfile.TemporaryDirectory() as d:
        listfile = Path(d) / "names"
        listfile.write_text("\n".join(names) + "\n", encoding="utf-8")
        r = subprocess.run([sys.executable, str(RULES_CHECK), "--커밋", str(listfile)], cwd=ROOT, capture_output=True, encoding="utf-8", errors="replace")
    if r.returncode:
        sys.exit(f"{r.stdout}{r.stderr}\n가리킴검사에 걸렸다 — 커밋하지 않았다(위 목록을 고친 뒤 다시)")


def edited_by(session_id):
    """guide_gate.py가 적은, 이 세션(main 에이전트)이 고친 작업 폴더 경로(저장소 기준). 상태 파일이 없으면 빈 목록."""
    f = HOOK_STATE / f"{session_id}__main.json"
    try:
        return json.loads(f.read_text(encoding="utf-8")).get("편집", []) if session_id and f.is_file() else []
    except (OSError, ValueError) as e:
        print(f"{f.relative_to(ROOT).as_posix()}: 훅 상태를 읽지 못했다({e!r}) — 이 세션 몫을 가리지 못해 새 세션처럼 알린다")
        return []


def session_note(hook=False):
    """세션 시작 때 훅이 부른다: 이 세션이 묻지 않고 알아야 할 것만 낸다. 고치는 것은 없다.
    다시 연 세션은 그 세션이 고친 작업 폴더만, 새 세션은 STALE_DAYS일 안에 바뀐 폴더 이름만 보이고 나머지는 개수 한 줄로 알린다 —
    남의 오래된 폴더를 열어 보느라 준비에 토큰을 쓰지 않게 한다. 전체 목록은 `status`."""
    ev = json.loads(sys.stdin.buffer.read().decode("utf-8") or "{}") if hook else {}
    print("[세션 시작] 교재 일은 workspace/강의제작/지침/일하는방식.md · 교재기준.md와 그 일 문서(일하는방식 「어디에 무엇이 있나」), 시스템 일은 스킬 hyd-system, 남은 일은 workspace/강의제작/남은일.md다.")
    print("명령 · 경로 · 함정이 바뀌었으면 일을 끝내기 전에 그 문서의 「길」 · 함정 자리를 고쳐 쓴다.")
    found = tasks()
    mine = set(edited_by(ev.get("session_id"))) if ev.get("source") == "resume" else set()
    rel = {t: t.relative_to(ROOT).as_posix() for t in found}
    show = [t for t in found if rel[t] in mine] if mine else [t for t in found if age_days(t) <= STALE_DAYS]
    if show:
        head = "이 세션이 고친 작업 폴더(스펙.md와 기록.md의 「지난 길」 앞까지 읽고 잇는다)" if mine else \
            f"최근 {STALE_DAYS}일 안에 바뀐 작업 폴더(사용자 범위와 맞는 것의 스펙.md와 기록.md의 「지난 길」 앞까지 읽는다)"
        print(f"{head}:")
        for t in show:
            print(f"- {t.parent.name}/{t.name} · 상태 {state(t)}")
    rest = [t for t in found if t not in show]
    if rest:
        stale = sum(age_days(t) > STALE_DAYS for t in rest)
        print(f"그 밖의 작업 폴더 {len(rest)}개(그중 {STALE_DAYS}일 넘게 안 바뀐 것 {stale}개) — 사용자 범위가 그 일이거나 정리할 때만 `status`로 본다")
    close = [t for t in found if t not in show and state(t) != "중단" and (state(t) == "끝" or age_days(t) > CLOSE_DAYS)
             and not still_used(t, found)]   # 열린 일이 쓰는 폴더는 오래 그대로여도 후보가 아니다
    if close:
        print(f"닫을 후보 {len(close)}개(끝났거나 {CLOSE_DAYS}일 넘게 그대로): {' · '.join(t.name for t in close)} — 그 일의 결과물을 이미 냈는지 보고, 지울 것과 남길 것을 사용자에게 보인 뒤 닫는다")
    try:
        note = behind_note(tip(), fetch_origin())
    except SystemExit as e:                     # git()이 실패를 sys.exit로 낸다 — 시작을 막지 않고 못 본 것을 그대로 알린다
        print(f"origin과 견주지 못했다: {e}")
        return
    print(note or "이 PC의 workspace는 origin과 같거나 앞선다.")


def commit(msg, args):
    main_paths, only = split_only(args)
    if not is_ancestor(fetch_origin(), tip()):
        sys.exit(f"origin의 {BRANCH}가 이 PC보다 앞서 있다(다른 세션이 올렸다) — 커밋하지 않았다. 먼저 pull 한 뒤 다시")
    files = local_files()
    for g in old_versions(files):
        print("경고 — 이전 판이 함께 있다(최신 하나만 둔다): " + " · ".join(g))
    for where, why in log_warnings():
        print(f"경고 — 기록은 고쳐 쓴다: {where}: {why}")
    t = tip()
    tree = build_tree_only(t, only, files) if only else build_tree(files, t)
    if tree == git("rev-parse", f"{t}^{{tree}}").strip():
        print("workspace: 바뀐 것이 없다 — 커밋하지 않는다")
    else:
        check_sizes(f"{t}^{{tree}}", tree)
        check_rules(f"{t}^{{tree}}", tree)
        c = git("commit-tree", tree, "-p", t, inp=(msg.rstrip("\n") + "\n").encode("utf-8")).strip()
        if not scan(f"{t}..{c}"):
            sys.exit(f"키 검사에 걸렸다 — {c[:8]}를 workspace에 붙이지 않았다(위 목록을 고친 뒤 다시)")
        git("update-ref", f"refs/heads/{BRANCH}", c, t)
        print(f"workspace {t[:8]} → {c[:8]} — 이어서 push로 올린다")
    if main_paths:
        commit_main(msg.rstrip("\n") + "\n", main_paths)


def commit_main(body, paths):
    """main에 준 경로만 커밋한다(같은 체크아웃의 다른 작업이 섞이지 않게). HEAD에서 시작한 따로 색인에 그 경로만 작업 트리 모습으로
    넣고, 실행 권한은 진짜 색인의 값(`git update-index --chmod=+x`)을 따른다 — `git commit -- 경로`는 HEAD에서 새로 만든 색인에
    파일을 더해, core.filemode=false인 Windows에서 새 파일을 늘 100644로 커밋했다(setup/*.command 두 번). 커밋 뒤 진짜 색인의
    그 경로를 새 커밋에 맞춘다."""
    staged = {}
    for entry in filter(None, git("ls-files", "-s", "-z", "--", *paths).split("\0")):
        meta, path = entry.split("\t", 1)
        staged[path] = meta.split()[0]
    head = git("rev-parse", "HEAD").strip()
    with tempfile.TemporaryDirectory() as d:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(d) / "index"))
        git("read-tree", head, env=env)
        git("add", "-A", "--", *paths, env=env)            # 줄끝 · 속성은 `git commit`과 같은 설정(.gitattributes)대로
        for path in [p for p, mode in staged.items() if mode == "100755"]:
            git("update-index", "--chmod=+x", "--", path, env=env)
        tree = git("write-tree", env=env).strip()
    if tree == git("rev-parse", f"{head}^{{tree}}").strip():
        print("main: 준 경로에 바뀐 것이 없다 — 커밋하지 않는다")
        return
    check_sizes(f"{head}^{{tree}}", tree)
    c = git("commit-tree", tree, "-p", head, inp=body.encode("utf-8")).strip()
    if not scan(f"{head}..{c}"):
        sys.exit(f"키 검사에 걸렸다 — {c[:8]}를 main에 붙이지 않았다(위 목록을 고친 뒤 다시)")
    git("update-ref", "HEAD", c, head)
    git("reset", "-q", "--", *paths)
    print(git("show", "--stat", "--format=main %h %s", "HEAD"))


def push(with_main=False):
    """작업 자료(workspace)만 올린다. main은 학생 PC가 받는 판이라 사용자에게 물은 뒤 `push main`으로만 올린다(CLAUDE.md 2절) —
    늘 함께 올리면 작업 자료를 올릴 때 묻지 않은 main 커밋까지 학생에게 나간다."""
    refs = ["main", BRANCH] if with_main else [BRANCH]
    for ref in refs:
        if not scan(ref, "--올릴것"):
            sys.exit(f"{ref}: 올릴 커밋에서 키 검사에 걸렸다 — push하지 않았다. 그 커밋은 이력으로 공개되므로 키를 지우는 커밋을 더해서는 풀리지 않는다 — "
                     f"올리지 않은 커밋을 다시 만들거나(강제 push 없음), 이미 퍼졌으면 그 키를 바꾼다")
    before = fetch_origin()
    added = int(git("rev-list", "--disk-usage", "--objects", f"{before}..{tip()}").strip())       # 이력 전체를 세면 한 번에 1분이 걸린다(12 GB)
    try:
        git("push", "origin", *refs)
    except SystemExit:                          # 여러 세션이 저마다 올린다 — 원격 끝이 그 사이 움직였을 때만 한 번 더, 그 밖의 실패는 그대로 낸다
        if fetch_origin() == before:
            raise
        print("올리는 사이 다른 세션이 먼저 올렸다 — 이어서 한 번 더 올린다")
        git("push", "origin", *refs)
    # 이 저장소의 fetch 설정은 main만 받는다 — 두 브랜치를 이름으로 받아 와야 origin/workspace가 새 값이 된다
    git("fetch", "-q", "origin", "+refs/heads/main:refs/remotes/origin/main", f"+refs/heads/{BRANCH}:refs/remotes/origin/{BRANCH}")
    for ref in ("main", BRANCH):
        print(ref, git("rev-list", "--left-right", "--count", f"{ref}...origin/{ref}").strip())
    left = git("log", "--format=%h %s", "origin/main..main").splitlines()
    if left:
        print("main은 올리지 않았다 — 학생이 받는 판이라 사용자에게 물은 뒤 `push main`으로 올린다:\n" + "\n".join("  " + line[:100] for line in left))
    print(f"작업 자료 {added / 1e6:.1f} MB를 올렸다 — 이력은 다시 줄지 않는다(CLAUDE.md 2절)")


def live_text(task):
    """작업 폴더 맨 위 문서(.md)의 지금 글 — 기록의 「지난 길」 뒤는 끝난 경위라 뺀다."""
    out = []
    for f in task.glob("*.md"):
        with contextlib.suppress(OSError, UnicodeDecodeError):
            out.append(f.read_text(encoding="utf-8").split("\n## 지난 길")[0])
    return "\n".join(out)


def still_used(task, found):
    """아직 끝나지 않은 다른 작업 폴더 가운데 지금 글이 이 폴더를 가리키는 것 — 지우면 그 일이 재료를 잃는다."""
    return [o for o in found if o.name != task.name and state(o) != "끝" and task.name in live_text(o)]


def referrers(task):
    """작업 폴더 밖의 규칙 · 작업 자료 가운데 이 폴더 경로(작업/<이름> · 근거/<이름>)나 그 연습 폴더(HYD-Practice/<이름>)를 적은 파일 — 지우면 그 링크가 끊긴다."""
    keys, out = (f"{task.parent.name}/{task.name}", f"{PRACTICE.name}/{task.name}"), []
    for top in (ROOT / "workspace", ROOT / ".claude", ROOT / "CLAUDE.md", ROOT / "AGENTS.md"):
        files = [top] if top.is_file() else (f for f in top.rglob("*") if f.is_file()) if top.is_dir() else []
        for f in files:
            # 같은 작업의 짝 폴더(작업/<이름> · 근거/<이름>)는 함께 지우므로 밖으로 세지 않는다
            if f.suffix in REF_SUFFIXES and not any(p.name == task.name for p in f.parents) and not SKIP_DIRS & set(f.parts):
                with contextlib.suppress(OSError, UnicodeDecodeError):
                    text = f.read_text(encoding="utf-8")
                    if any(k in text for k in keys):
                        out.append(f.relative_to(ROOT).as_posix())
    return out + [o.relative_to(ROOT).as_posix() for o in still_used(task, tasks())]


def clean(names, run):
    bad = [t for t in tasks() if state(t) not in STATES]
    if bad:
        sys.exit("상태 줄 꼴이 틀린 작업 폴더가 있어 아무것도 지우지 않았다 — 스펙.md에 `상태: 진행|중단|끝`을 바로 쓴 뒤 다시:\n  "
                 + "\n  ".join(f"{t.relative_to(ROOT).as_posix()}: {state(t)}" for t in bad))
    done = [t for t in tasks() if state(t) == "끝"]
    if run and (not names or set(names) - {t.name for t in done}):
        sys.exit("--실행 뒤에 지울 작업 폴더 이름을 댄다(상태가 「끝」인 것만 — 제 것이 아니면 그 세션이 지운다). 아무것도 지우지 않았다. 지금 「끝」인 것:\n  " + "\n  ".join(t.name for t in done))
    for t in tasks():
        if t not in done:
            print(f"남김 {t.name}(상태 {state(t)})")
    for t in (t for t in done if not names or t.name in names):
        refs = referrers(t)
        if refs:
            print(f"못 지움 {t.name} — 폴더 밖에서 가리킨다(정본에 쓸 것은 정본 자리로 옮기고 링크를 지운 뒤 다시): " + " · ".join(refs[:10]))
            continue
        practice = PRACTICE / t.name
        boxes = lab_containers(practice) if practice.is_dir() else []
        what = ("연습 폴더 없음" if not practice.is_dir() else f"연습 폴더 {practice.as_posix()}"
                + (f" · 랩 DB 컨테이너 {len(boxes)}개(익명 볼륨째): {' '.join(boxes)}" if boxes else " · 랩 DB 컨테이너 없음"))
        if run:
            for box in boxes:
                docker("rm", "-f", "-v", box)   # -v: 이미지가 만든 익명 볼륨(neo4j의 /data · /logs)까지 — 없으면 볼륨만 남는다
            if practice.is_dir():
                remove_tree(practice)
            remove_tree(t)
            print(f"지움 {t.name} · {what}")
        else:
            print(f"지울 것 {t.name} · {what} — `정리 --실행 {t.name}`으로 지운다")
    if not done:
        print("「상태: 끝」인 작업 폴더가 없다")
    names = {t.name for t in tasks()}
    stray = sorted(p.name for p in PRACTICE.glob("[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]_*") if p.is_dir() and p.name not in names)
    if stray:
        print(f"작업 폴더가 없는 연습 폴더(지우지 않음 — 만든 사람이 쓰임을 보고 지운다): {PRACTICE.as_posix()}/ " + " · ".join(stray))


def tree_blobs(ref):
    """{경로: 블롭} — main이 추적하는 경로(옛 판이 브랜치 맨 앞에 만들던 README.md 등)는 뺀다. pull은 이 목록만 쓰고 지우므로 main 파일에 손대지 않는다."""
    out, main = {}, main_tracked()
    for e in filter(None, git("ls-tree", "-r", "-z", ref).split("\0")):
        meta, n = e.split("\t", 1)
        if n not in main and meta.split()[1] == "blob":
            out[n] = meta.split()[2]
    return out


def worktree_blobs(paths):
    """{경로: 지금 파일을 git 에 넣으면 될 블롭} — 커밋(build_tree)과 같은 설정(core.autocrlf=false + .gitattributes)으로 계산한다.
    이 PC의 git 설정(Windows 기본 autocrlf=true)을 따르면 줄끝만 다른 같은 파일을 「고친 판」으로 본다. 없는 파일은 뺀다."""
    have = [p for p in paths if (ROOT / p).is_file()]
    if not have:
        return {}
    out = git("-c", "core.autocrlf=false", "hash-object", "--stdin-paths", inp=("\n".join(have) + "\n").encode("utf-8")).split()
    return dict(zip(have, out))


def merge3(n, was, new):
    """둘 다 바꾼 글 파일을 세 판(공통 바탕 · 이 PC 디스크 · 원격)으로 합친다. 서로 다른 줄만 고쳤으면 합친 바이트를,
    같은 줄을 고쳤거나 글 파일이 아니면 None을 돌려준다(그때는 멈춘다). 세션 여럿이 한 지침의 이웃 줄을 고칠 때마다 손으로 합치던 일이다(2026-11-17)."""
    p = ROOT / n
    if not (was and new and p.is_file()):
        return None
    blob = lambda h: subprocess.run(["git", "cat-file", "-p", h], cwd=ROOT, capture_output=True, check=True).stdout
    parts = [p.read_bytes(), blob(was), blob(new)]
    if any(b"\0" in x for x in parts):
        return None
    if b"\r\n" in parts[0] and b"\r\n" not in parts[1]:   # 텍스트 모드로 쓴 도구가 줄 끝만 \r\n으로 바꾼 판 — 줄 끝을 맞춰 견준다(2026-11-18 off08)
        parts[0] = parts[0].replace(b"\r\n", b"\n")
    with tempfile.TemporaryDirectory() as d:
        fs = [Path(d) / k for k in ("이PC", "바탕", "원격")]
        for f, x in zip(fs, parts):
            f.write_bytes(x)
        r = subprocess.run(["git", "merge-file", "-p", *map(str, fs)], capture_output=True)
    if r.returncode == 0:
        return r.stdout
    # git은 이웃한 줄을 각자 고친 것도 충돌로 본다. 지침은 문단 하나가 한 줄이라 그런 고침이 잦으므로,
    # 세 판의 줄 수가 같고 줄마다 한쪽만 고쳤으면 줄 단위로 합친다. 한 줄을 둘이 다르게 고쳤으면 None이다.
    mine, base, theirs = (x.splitlines(keepends=True) for x in parts)
    if not len(mine) == len(base) == len(theirs):
        return None
    out = []
    for m, b, t in zip(mine, base, theirs):
        if m != b and t != b and m != t:
            return None
        out.append(t if m == b else m)
    return b"".join(out)


def pull():
    remote, local = fetch_origin(), rev(f"refs/heads/{BRANCH}")
    if not remote:
        sys.exit(f"origin 에 {BRANCH} 브랜치가 없다")
    if local == remote:
        print(f"workspace {local[:8]} = origin — 받을 것이 없다")
        return
    if local and is_ancestor(remote, local):
        sys.exit(f"로컬 workspace({local[:8]})가 origin 보다 앞서 있다 — 받을 것이 없고, 올리지 않은 커밋은 push 로 올린다")
    fork = local if not local or is_ancestor(local, remote) else git("merge-base", local, remote).strip()
    mine, theirs = (tree_blobs(local) if local else {}), tree_blobs(remote)
    base = tree_blobs(fork) if fork else {}
    names = sorted(set(theirs) | set(mine) | set(base))
    with tempfile.TemporaryDirectory() as d:          # 작업 자료는 커밋과 같은 색인의 판, 그 밖(빼는 자리 · main 파일)은 바로 해시
        known = index_blobs(synced_index(local_files(need=False), d))
    now = branch_bytes({n: known[n] for n in names if n in known} | worktree_blobs([n for n in names if n not in known]), mine, theirs, base)
    write, delete, clash, merged = [], [], [], {}
    for n in names:
        cur, old, new, was = now.get(n), mine.get(n), theirs.get(n), base.get(n)
        if cur == new or new == was:
            continue                                   # 이미 원격 판이거나 원격이 안 바꿈 — 이 PC의 판(미커밋 · 올리지 않은 커밋)은 디스크에 그대로 둔다
        if cur == old == was and (local or cur is None):
            (delete if new is None else write).append(n)   # 이 PC는 손대지 않았고 원격이 바꿈(새 PC는 없는 파일 전부)
        elif new is None:
            clash.append(f"{n} — 원격에서 지웠는데 이 PC(디스크 · 올리지 않은 커밋)에서 바꿨다")
        elif cur is None:
            clash.append(f"{n} — 이 PC에서 지웠는데 원격에서 고쳤다")
        elif (m := merge3(n, was, new)) is not None:
            merged[n] = m                              # 서로 다른 줄만 고침 — 합친 판을 디스크에 두면 이 PC의 고침은 미커밋으로 남는다
        else:
            clash.append(f"{n} — 이 PC 판과 원격 판이 같은 줄을 고쳤다(또는 글 파일이 아니다)")
    if clash:
        sys.exit("겹치는 파일이 있어 아무것도 쓰지 않았다. 이 PC의 판을 작업 폴더에 복사해 두고 그 파일을 원격 판(`git show origin/workspace:<경로>`, 원격이 지웠으면 치움)으로 "
                 "바꾼 뒤 다시 받아 두 판을 합친다:\n  " + "\n  ".join(clash[:50]))
    # Windows tar는 한글 경로를 못 푼다 — cat-file --batch로 파일을 직접 꺼낸다
    cat = subprocess.Popen(["git", "cat-file", "--batch"], cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    for n in write:
        cat.stdin.write(f"{theirs[n]}\n".encode()); cat.stdin.flush()
        size = int(cat.stdout.readline().split()[2])
        data = cat.stdout.read(size); cat.stdout.read(1)
        p = ROOT / n
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    cat.stdin.close(); cat.wait()
    for n in delete:
        (ROOT / n).unlink(missing_ok=True)   # 이 PC에 이미 없으면 지운 것과 같다
    for n, m in merged.items():
        (ROOT / n).write_bytes(m)
    git("update-ref", f"refs/heads/{BRANCH}", remote, *([local] if local else []))
    print(f"workspace {local[:8] or '(없음)'} → origin {remote[:8]} — 쓴 파일 {len(write)} · 지운 파일 {len(delete)} · 합친 파일 {len(merged)}")
    if merged:
        print("둘 다 고쳐 세 판으로 합친 파일(이 PC의 고침은 미커밋으로 남는다 — 합친 곳을 읽어 본다):\n  " + "\n  ".join(merged))
    if fork != local:                                  # 갈라졌던 경우: 올리지 않은 커밋은 브랜치에서 빠지고 그 파일은 디스크에 남아 다음 commit에 들어간다
        print(f"올리지 않은 커밋(브랜치에서 빠짐, `git show <id>`로 볼 수 있음 — 메시지는 다음 commit에 다시 쓴다):\n" + git("log", "--format=  %h %s", f"{fork}..{local}"))
        print("그 커밋이 바꾼 파일(디스크에 그대로, 다음 commit에 들어간다 — --만이면 이 경로를 준다):\n  " + "\n  ".join(git("diff", "--name-only", fork, local).splitlines()))


def selftest():
    """record_problems가 「지금」 둘 · 취소선 · 긴 「지금」을 잡고 바른 기록은 지나보내는지, 스펙 · 기록 틀이 지운 문서 이름이나 규칙 번호를 가리키지 않고
    훅이 요구하는 `## 지난 길`을 갖는지 본다."""
    good = ["# 시험 — 기록", "## 지금", "### 갈래 — 세션", "- 판: x", "## 사용자 원문", "- 「쉽게」", "## 지난 길", "- 옛 경위"]
    bad = ["# 시험 — 기록", "## 지금", "- 판: x", "- " + "가" * NOW_WARN, "- ~~끝낸 줄~~", "## 지금", "## 지난 길"]
    fails = []
    if record_problems(good):
        fails.append(f"바른 기록을 잡았다: {record_problems(good)}")
    got = sorted((i, why.split(" — ")[0]) for i, why in record_problems(bad))
    want = sorted([(2, "`## 지금` 절이 2개(2,6줄)"), (5, "`~~` 취소선 항목"), (2, f"「지금」 절이 {sum(len(l) + 1 for l in bad[2:5]):,}자")])
    if got != want:
        fails.append(f"잡은 것 {got}\n    잡아야 할 것 {want}")
    stale = re.compile(r"공통\.md|대본\.md|영상_(이론|실습)|근거\.md|촬영준비|hyd-task \d|(?<![A-Za-z0-9_-])[CSDVKPBL]-\d+|사용자 기준")
    for name, text in (("SPEC", SPEC), ("LOG", LOG)):
        if stale.search(text):
            fails.append(f"{name} 틀이 지운 문서 · 규칙 번호 · 옛 절 이름을 가리킨다: {stale.search(text)[0]}")
    if "\n## 지난 길\n" not in LOG or "\n## 지금\n" not in LOG:
        fails.append("기록 틀에 `## 지금` · `## 지난 길` 절이 없다(훅 · commit 경고가 이 두 줄을 읽는다)")
    global ROOT, WORK, CLOUD_WORK, PRACTICE
    kept = ROOT, WORK, CLOUD_WORK, PRACTICE
    with tempfile.TemporaryDirectory() as tmp:   # 정리는 이름을 댄 「끝」 폴더와 그 연습 폴더만 지운다
        ROOT = Path(tmp); WORK, CLOUD_WORK, PRACTICE = ROOT / "작업", ROOT / "근거", ROOT / "연습"
        for name, how in (("2026-01-01_내것", "끝"), ("2026-01-02_남의것", "끝"), ("2026-01-03_하는중", "진행")):
            for base in (WORK, PRACTICE):
                (base / name).mkdir(parents=True)
            (WORK / name / "스펙.md").write_text(f"- 상태: {how}\n", encoding="utf-8")
        def left(*names):
            with contextlib.suppress(SystemExit), contextlib.redirect_stdout(io.StringIO()):
                clean(list(names), True)
            return sorted(p.name[11:] for p in WORK.iterdir()), sorted(p.name[11:] for p in PRACTICE.iterdir())
        every = ["남의것", "내것", "하는중"]
        for names, want in (((), every), (("2026-01-03_하는중",), every), (("2026-01-01_내것", "없는이름"), every), (("2026-01-01_내것",), ["남의것", "하는중"])):
            if left(*names) != (want, want):
                fails.append(f"정리 --실행 {names}: 남은 것이 {want}이 아니다")
    ROOT, WORK, CLOUD_WORK, PRACTICE = kept
    print(f"자가시험 4건 · 실패 {len(fails)}" + "".join("\n  " + f for f in fails))
    sys.exit(1 if fails else 0)

if __name__ == "__main__":
    cmd, args = sys.argv[1:2], sys.argv[2:]
    if cmd and cmd[0] in ("status", "commit", "push", "pull") and git("rev-parse", "--abbrev-ref", "HEAD").strip() == BRANCH:
        sys.exit(f"{BRANCH} 브랜치 체크아웃에서는 {cmd[0]}을 쓰지 않는다 — 이 도구는 main 체크아웃에 {BRANCH}를 겹쳐 쓰는 PC 전용이다. 클라우드 세션은 CLAUDE.md 7절의 일반 git으로 한다")
    if cmd == ["시작"] and args: start(" ".join(args))
    elif cmd and cmd[0] == "status" and args in ([], ["--자세히"]): status(args == ["--자세히"])
    elif cmd == ["commit"] and args: commit(args[0], args[1:])
    elif cmd == ["push"] and args in ([], ["main"]): push(args == ["main"])
    elif cmd == ["정리"]: clean([a for a in args if a != "--실행"], "--실행" in args)
    elif cmd == ["자가시험"]: selftest()
    elif cmd == ["pull"]: pull()
    elif cmd == ["세션"] and args in ([], ["--훅"]): session_note(args == ["--훅"])
    else: sys.exit(__doc__)
