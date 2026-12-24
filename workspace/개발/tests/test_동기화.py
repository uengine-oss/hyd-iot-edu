"""두 브랜치 동기화(workspace/동기화.py) — 명령줄 그대로 commit · push · pull 을 돌려 결과(브랜치 · 원격 · 작업 트리)를 본다.

규칙(정답의 출처 — 동기화.py 머리말):
  · main 에는 준 경로만, 작업 트리 모습 그대로, 실행 권한은 색인의 값대로 커밋한다(Windows core.filemode=false 에서 새 실행 파일도 100755).
  · 키 검사: 커밋은 그 커밋이 넣은 판을, push 는 origin 에 없는 커밋 하나하나를 본다 — 키를 넣고 지운 두 커밋도 push 하지 않는다.
  · push 는 작업 자료(workspace)만 올린다. main 은 학생 PC가 받는 판이라 `push main` 이라고 할 때만 올린다. 올리는 사이 다른 세션이 먼저 올려
    원격 끝이 움직였으면 한 번 더 올리고, 그 밖의 실패는 그대로 실패로 끝난다.
  · GitHub 한도(100 MiB)를 넘는 파일이 든 커밋은 만들지 않는다. 커밋 메시지는 준 그대로다.
  · pull: 로컬 끝이 원격의 조상일 때만 앞으로. 원격이 고치거나 지운 파일은 로컬이 로컬 끝 판 그대로일 때만 바꾸거나 지우고,
    로컬에서 고친 파일과 겹치면 아무것도 쓰지 않고 멈춘다. 원격이 안 바꾼 파일은 로컬에서 고치거나 지웠어도 그대로 둔다.
  · commit: 원격이 로컬 끝보다 앞서 있으면 커밋하지 않고 pull 을 먼저 하라고 멈춘다.
  · 이 PC 전용 색인(.git/hyd-workspace.index)은 바뀐 파일만 다시 해시할 뿐 결과는 색인이 없을 때와 같다 — 지운 파일은 빠지고,
    크기 · 시각이 같게 고친 판도 들어가고, 빼는 자리지만 브랜치에 있는 파일은 pull 이 지금 파일로 견준다.
실제 git 으로 임시 원격(bare) 하나와 PC 두 대(clone)를 만든다. 이 저장소는 건드리지 않는다. 도구는 그 PC의 workspace/ 에 복사한 것을 그대로 부른다.
"""
import os
import shutil
import subprocess
import sys
import time

import pytest

from conftest import git, ROOT
# commit 이 부르는 것까지 모두 복사한다 — 규칙 문서 검사(가리킴검사)가 빠져 있던 동안 이 묶음은 첫 준비에서 통째로 멈춰 있었다
TOOLS = {n: ROOT / n for n in ('workspace/동기화.py', 'workspace/secret_scan.py', 'workspace/강의제작/제작도구/검사/가리킴검사.py', 'scripts/hyd_env.py')}
ENV = {k: v for k, v in os.environ.items() if k not in ('HYD_ELEVENLABS_KEY_FILE', 'HYD_VSCODE_TOKEN_FILE')} | {'PYTHONUTF8': '1'}
RELAY = 'hyd' + 'relay' + '9Zq4' * 4         # 꼴 없는 키(이 파일이 걸리지 않게 조각으로)




def sync(repo, *args, script='workspace/동기화.py'):
    return subprocess.run([sys.executable, str(repo / script), *args], cwd=repo, capture_output=True, text=True, encoding='utf-8',
                          errors='replace', env=ENV)


def identity(repo):
    git(repo, 'config', 'user.email', 't@example.invalid'); git(repo, 'config', 'user.name', 'test')
    git(repo, 'config', 'core.filemode', 'false')                  # Windows 와 같게


@pytest.fixture(scope='session')
def _template(tmp_path_factory):
    """원격 + 첫 PC(A)의 처음 모양을 묶음에 한 번만 만든다(명령줄 commit · push 가 들어가 몇 초씩 걸린다). 테스트마다 복사해 쓴다."""
    root = tmp_path_factory.mktemp('sync-template')
    _build_origin(root)
    return root


@pytest.fixture
def origin(_template, tmp_path):
    """원격 + 첫 PC(A): main(.gitignore · .gitattributes · scripts/hyd_env.py · 파일 둘) · workspace(파일 둘) 를 올려 둔 모양의 사본."""
    shutil.copytree(_template, tmp_path, dirs_exist_ok=True)
    remote, a = tmp_path / 'origin.git', tmp_path / 'A'
    git(a, 'remote', 'set-url', 'origin', str(remote))                # 사본의 원격 = 사본의 bare 저장소
    return remote, a


def _build_origin(tmp_path):
    remote, a = tmp_path / 'origin.git', tmp_path / 'A'
    git(tmp_path, 'init', '-q', '--bare', '-b', 'main', str(remote))   # 실제 원격처럼 HEAD = main(clone이 main을 체크아웃한다)
    git(tmp_path, 'init', '-q', '-b', 'main', str(a))
    identity(a)
    git(a, 'remote', 'add', 'origin', str(remote))
    shutil.copyfile(ROOT / '.gitignore', a / '.gitignore')
    shutil.copyfile(ROOT / '.gitattributes', a / '.gitattributes')                 # 줄끝 규칙도 실제와 같게
    for rel, src in TOOLS.items():
        (a / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, a / rel)
    (a / 'kept.txt').write_text('처음\n', encoding='utf-8')
    (a / 'gone.txt').write_text('지울 것\n', encoding='utf-8')
    (a / 'README.md').write_text('# 학생용\n', encoding='utf-8')        # 실제처럼 main이 README.md를 추적한다(아래 workspace 첫 끝에도 같은 경로가 있다 — 옛 판)
    git(a, 'add', '.gitignore', '.gitattributes', 'scripts/hyd_env.py', 'kept.txt', 'gone.txt', 'README.md'); git(a, 'commit', '-q', '-m', 'first')
    readme = git(a, 'hash-object', '-w', '--stdin', inp='# workspace\n')
    tree = git(a, 'mktree', inp=f'100644 blob {readme}\tREADME.md\n')
    git(a, 'update-ref', 'refs/heads/workspace', git(a, 'commit-tree', tree, '-m', 'workspace 처음'))
    git(a, 'push', '-q', 'origin', 'main', 'workspace')
    (a / 'workspace' / 'doc.txt').write_text('하나\n', encoding='utf-8')
    (a / 'workspace' / 'note.txt').write_text('둘\n', encoding='utf-8')
    assert sync(a, 'commit', 'A 첫 작업 자료').returncode == 0
    assert sync(a, 'push').returncode == 0
    return remote, a


def second_pc(tmp_path, remote):
    """새 PC(B): main 을 clone 하고 동기화.py 머리말의 「받기」대로 동기화.py 를 꺼내 pull."""
    b = tmp_path / 'B'
    git(tmp_path, 'clone', '-q', str(remote), str(b))
    identity(b)
    git(b, 'fetch', '-q', 'origin', '+refs/heads/workspace:refs/remotes/origin/workspace')
    (b / '동기화.py').write_bytes(subprocess.run(['git', 'show', 'origin/workspace:workspace/동기화.py'], cwd=b, capture_output=True, check=True).stdout)
    out = sync(b, 'pull', script='동기화.py')
    (b / '동기화.py').unlink()
    assert out.returncode == 0, out.stderr
    return b


def branch_put(repo, path, text, msg, push=True):
    """동기화.py가 올리지 않는 자리의 파일을 git으로 직접 workspace 브랜치에 넣어 올린다(빼는 목록이 다른 PC · 옛 판이 올린 브랜치와 같은 모양)."""
    env = os.environ | {'GIT_INDEX_FILE': str(repo / '.git' / 'test-index')}
    run = lambda *a, inp=None: subprocess.run(['git', *a], cwd=repo, env=env, check=True, capture_output=True, text=True,
                                              encoding='utf-8', input=inp).stdout.strip()
    tip = run('rev-parse', 'refs/heads/workspace')
    run('read-tree', tip)
    run('update-index', '--add', '--cacheinfo', f"100644,{run('hash-object', '-w', '--stdin', inp=text)},{path}")
    run('update-ref', 'refs/heads/workspace', run('commit-tree', run('write-tree'), '-p', tip, '-m', msg), tip)
    if push:
        run('push', '-q', 'origin', 'workspace')


def modes(repo, ref='HEAD'):
    return {line.split('\t')[1]: line.split()[0] for line in git(repo, 'ls-tree', '-r', ref).splitlines()}


def remote_tip(repo, branch):
    return git(repo, 'ls-remote', 'origin', f'refs/heads/{branch}').split()[0]


# ---------------------------------------------------------------- commit
def test_main에는_준_경로만_작업_트리_모습으로_커밋하고_새_실행_파일은_실행_권한을_지킨다(origin):
    _, a = origin
    (a / '시작.command').write_text('#!/bin/bash\necho hi\n', encoding='utf-8')
    git(a, 'add', '시작.command'); git(a, 'update-index', '--chmod=+x', '--', '시작.command')
    (a / 'kept.txt').write_text('고침\n', encoding='utf-8')
    (a / 'gone.txt').unlink()
    (a / 'other.txt').write_text('다른 작업\n', encoding='utf-8'); git(a, 'add', 'other.txt')     # 섞이면 안 되는 남의 변경
    out = sync(a, 'commit', '실행 파일', '시작.command', 'kept.txt', 'gone.txt')
    assert out.returncode == 0, out.stderr
    assert {k: v for k, v in modes(a).items() if not k.startswith('scripts/')} == {'.gitattributes': '100644', '.gitignore': '100644', 'README.md': '100644', 'kept.txt': '100644', '시작.command': '100755'}
    assert git(a, 'show', 'HEAD:kept.txt') == '고침'
    assert git(a, 'status', '--porcelain').splitlines() == ['A  other.txt']


def test_만을_주면_workspace에서도_준_경로만_바꾸고_다른_작업은_브랜치_끝_그대로_둔다(origin):
    _, a = origin
    before = git(a, 'show', 'refs/heads/workspace:workspace/note.txt')
    (a / 'workspace' / 'doc.txt').write_text('고침\n', encoding='utf-8')
    (a / 'workspace' / 'note.txt').write_text('다른 작업의 미완성\n', encoding='utf-8')
    (a / 'workspace' / 'new').mkdir()
    (a / 'workspace' / 'new' / 'a.txt').write_text('새 파일\n', encoding='utf-8')
    (a / 'workspace' / 'wip.txt').write_text('다른 작업의 새 파일\n', encoding='utf-8')
    out = sync(a, 'commit', '한정 커밋', '--만', 'workspace/doc.txt', 'workspace/new/')
    assert out.returncode == 0, out.stderr
    names = git(a, 'ls-tree', '-r', '--name-only', 'refs/heads/workspace').splitlines()
    assert git(a, 'show', 'refs/heads/workspace:workspace/doc.txt') == '고침'
    assert git(a, 'show', 'refs/heads/workspace:workspace/new/a.txt') == '새 파일'
    assert git(a, 'show', 'refs/heads/workspace:workspace/note.txt') == before
    assert 'workspace/wip.txt' not in names and 'workspace/동기화.py' in names
    assert '내용 다름 1' in sync(a, 'status').stdout                      # note.txt 내용이 다른 것을 상태가 알린다


def test_옛_끝에_든_main_경로는_만_commit도_전체_commit도_workspace_트리에서_뺀다(origin):
    _, a = origin
    for i, how in enumerate((('--만', 'workspace/doc.txt'), ())):
        branch_put(a, 'README.md', '# workspace\n', '옛 판이 만든 README')
        branch_put(a, 'kept.txt', 'workspace 판\n', '잘못 든 main 경로')
        (a / 'workspace' / 'doc.txt').write_text(f'고침 {i}\n', encoding='utf-8')
        out = sync(a, 'commit', '고침', *how)
        assert out.returncode == 0, out.stderr
        names = git(a, 'ls-tree', '-r', '--name-only', 'refs/heads/workspace').splitlines()
        assert ('README.md' in names, 'kept.txt' in names, git(a, 'show', 'refs/heads/workspace:workspace/doc.txt')) == (False, False, f'고침 {i}')
    assert ((a / 'README.md').read_text(encoding='utf-8'), (a / 'kept.txt').read_text(encoding='utf-8')) == ('# 학생용\n', '처음\n')


def test_만으로_준_경로가_로컬에서_지워졌으면_브랜치에서도_뺀다(origin):
    _, a = origin
    (a / 'workspace' / 'doc.txt').unlink()
    out = sync(a, 'commit', '지움', '--만', 'workspace/doc.txt')
    assert out.returncode == 0, out.stderr
    assert 'workspace/doc.txt' not in git(a, 'ls-tree', '-r', '--name-only', 'refs/heads/workspace').splitlines()


def test_다시_만드는_장_그림_장_조각_폴더와_캐시는_전체_커밋에도_올리지_않는다(origin):
    _, a = origin
    for rel in ('슬라이드/덱/s-01.png', 'tools/video/조각_저장/합성/x.mp4', '__pycache__/x.pyc', 'keep.txt'):
        (a / 'workspace' / rel).parent.mkdir(parents=True, exist_ok=True)
        (a / 'workspace' / rel).write_text('x', encoding='utf-8')
    assert sync(a, 'commit', '전체').returncode == 0
    names = git(a, 'ls-tree', '-r', '--name-only', 'refs/heads/workspace').splitlines()
    assert 'workspace/keep.txt' in names and not [n for n in names if '슬라이드' in n or '조각_저장' in n or '__pycache__' in n]


def test_이_PC_전용_색인을_지워도_있어도_전체_commit은_브랜치_끝과_같은_트리를_만든다(origin):
    _, a = origin
    cache = a / '.git' / 'hyd-workspace.index'
    cache.unlink()                                                      # 처음 받은 PC · 색인을 잃은 PC
    assert '바뀐 것이 없다' in sync(a, 'commit', '색인 없이').stdout
    assert cache.is_file() and '바뀐 것이 없다' in sync(a, 'commit', '색인으로').stdout


def test_크기도_시각도_같게_곧바로_고친_판도_커밋에_들어간다(origin):
    _, a = origin
    git(a, 'config', 'core.checkStat', 'minimal'); git(a, 'config', 'core.trustctime', 'false')   # stat 으로는 못 가르는 가장 거친 설정
    doc, stamp = a / 'workspace' / 'doc.txt', time.time_ns() + 3600 * 10 ** 9   # 색인보다 늦은 시각 = git 이 stat 을 믿지 않고 내용을 다시 보는 자리
    doc.write_text('가나\n', encoding='utf-8'); os.utime(doc, ns=(stamp, stamp))
    assert sync(a, 'status').returncode == 0                            # 이 판이 이 PC 전용 색인에 들어간다
    doc.write_text('다라\n', encoding='utf-8'); os.utime(doc, ns=(stamp, stamp))
    assert sync(a, 'commit', '같은 크기').returncode == 0
    assert git(a, 'show', 'refs/heads/workspace:workspace/doc.txt') == '다라'


def test_이_PC_전용_색인에_있던_파일을_로컬에서_지우면_전체_commit에서_빠진다(origin):
    _, a = origin
    assert sync(a, 'status').returncode == 0                            # note.txt 가 색인에 있다
    (a / 'workspace' / 'note.txt').unlink()
    assert sync(a, 'commit', '지움').returncode == 0
    assert 'workspace/note.txt' not in git(a, 'ls-tree', '-r', '--name-only', 'refs/heads/workspace').splitlines()


def test_만의_경로가_어디에도_없으면_커밋하지_않고_경로를_알린다(origin):
    _, a = origin
    tip = git(a, 'rev-parse', 'refs/heads/workspace')
    out = sync(a, 'commit', '오타', '--만', 'workspace/없는파일.txt')
    assert out.returncode != 0 and 'workspace/없는파일.txt' in out.stderr
    assert git(a, 'rev-parse', 'refs/heads/workspace') == tip
    assert sync(a, 'commit', '빈 목록', '--만').returncode != 0


def test_준_경로에도_작업_자료에도_바뀐_것이_없으면_커밋하지_않는다(origin):
    _, a = origin
    heads = git(a, 'rev-parse', 'main', 'workspace')
    out = sync(a, 'commit', '아무것도', 'kept.txt')
    assert git(a, 'rev-parse', 'main', 'workspace') == heads and out.stdout.count('바뀐 것이 없다') == 2


def test_커밋_메시지는_준_그대로이고_공동_저자_줄을_붙이지_않는다(origin):
    _, a = origin
    (a / 'workspace' / 'doc.txt').write_text('셋\n', encoding='utf-8')
    (a / 'kept.txt').write_text('넷\n', encoding='utf-8')
    assert sync(a, 'commit', '메시지 그대로', 'kept.txt').returncode == 0
    assert git(a, 'log', '-1', '--format=%B', 'refs/heads/workspace') == git(a, 'log', '-1', '--format=%B', 'main') == '메시지 그대로'


def test_원격이_앞서_있으면_커밋하지_않고_pull을_먼저_하게_한_뒤_양쪽_변경이_함께_올라간다(origin, tmp_path):
    remote, a = origin
    b = second_pc(tmp_path, remote)
    (a / 'workspace' / 'doc.txt').write_text('A가 고침\n', encoding='utf-8')
    assert sync(a, 'commit', 'A 고침').returncode == 0 and sync(a, 'push').returncode == 0
    before = git(b, 'rev-parse', 'workspace')
    (b / 'workspace' / 'note.txt').write_text('B가 고침\n', encoding='utf-8')
    out = sync(b, 'commit', 'B 고침', '--만', 'workspace/note.txt')
    assert out.returncode == 1 and 'pull' in out.stderr and git(b, 'rev-parse', 'workspace') == before
    assert sync(b, 'pull').returncode == 0
    assert sync(b, 'commit', 'B 고침', '--만', 'workspace/note.txt').returncode == 0 and sync(b, 'push').returncode == 0
    tip = remote_tip(b, 'workspace')
    assert git(b, 'show', f'{tip}:workspace/doc.txt') == 'A가 고침' and git(b, 'show', f'{tip}:workspace/note.txt') == 'B가 고침'


def test_키가_든_파일은_main에도_workspace에도_붙이지_않는다(origin):
    _, a = origin
    heads = git(a, 'rev-parse', 'main', 'workspace')
    (a / 'settings.yaml').write_text(f'LLM_API_KEY: {RELAY}\n', encoding='utf-8')
    main_out = sync(a, 'commit', '키 든 main', 'settings.yaml')
    (a / 'workspace' / 'keys.md').write_text(f'LLM_API_KEY={RELAY}\n', encoding='utf-8')
    ws_out = sync(a, 'commit', '키 든 workspace')
    assert (main_out.returncode, ws_out.returncode) == (1, 1)
    assert git(a, 'rev-parse', 'main', 'workspace') == heads
    assert 'settings.yaml:1' in main_out.stdout and 'workspace/keys.md:1' in ws_out.stdout and RELAY not in main_out.stdout + ws_out.stdout


def test_100MiB_넘는_파일이_든_커밋은_만들지_않고_이름과_크기를_알린다(origin):
    _, a = origin
    tip = git(a, 'rev-parse', 'workspace')
    with open(a / 'workspace' / 'big.mp4', 'wb') as f:
        f.truncate(100 * 1024 ** 2 + 1)
    out = sync(a, 'commit', '큰 영상')
    assert out.returncode == 1 and 'workspace/big.mp4 100.0 MiB' in out.stderr and git(a, 'rev-parse', 'workspace') == tip


# ---------------------------------------------------------------- push
def test_키를_넣고_지운_main_커밋이_있으면_push하지_않는다(origin):
    _, a = origin
    before = remote_tip(a, 'main')
    (a / 'settings.yaml').write_text(f'LLM_API_KEY: {RELAY}\n', encoding='utf-8')
    git(a, 'add', 'settings.yaml'); git(a, 'commit', '-q', '-m', '도구 밖에서 만든 커밋')
    (a / 'settings.yaml').write_text('LLM_API_KEY:\n', encoding='utf-8')
    git(a, 'add', 'settings.yaml'); git(a, 'commit', '-q', '-m', '키를 지움')
    assert git(a, 'show', 'main:settings.yaml') == 'LLM_API_KEY:'           # 끝 트리는 깨끗하다
    out = sync(a, 'push', 'main')
    assert out.returncode == 1 and 'settings.yaml:1' in out.stdout and remote_tip(a, 'main') == before


def test_키를_넣고_지운_workspace_커밋이_있으면_push하지_않는다(origin):
    _, a = origin
    before = remote_tip(a, 'workspace')
    branch_put(a, 'workspace/keys.md', f'LLM_API_KEY={RELAY}\n', '도구 밖에서 만든 커밋', push=False)
    branch_put(a, 'workspace/keys.md', 'LLM_API_KEY=\n', '키를 지움', push=False)
    out = sync(a, 'push')
    assert out.returncode == 1 and 'workspace/keys.md:1' in out.stdout and remote_tip(a, 'workspace') == before


def test_push는_작업_자료만_올리고_학생이_받는_main은_push_main이라고_할_때만_올린다(origin):
    _, a = origin
    before = remote_tip(a, 'main')
    (a / 'workspace' / 'doc.txt').write_text('올림\n', encoding='utf-8')
    (a / 'kept.txt').write_text('올림\n', encoding='utf-8')
    assert sync(a, 'commit', '포털 고침', 'kept.txt').returncode == 0
    out = sync(a, 'push')
    assert out.returncode == 0, out.stderr
    assert remote_tip(a, 'workspace') == git(a, 'rev-parse', 'workspace') and remote_tip(a, 'main') == before != git(a, 'rev-parse', 'main')
    assert '포털 고침' in out.stdout and 'push main' in out.stdout             # 남은 main 커밋과 올리는 법을 말한다
    out = sync(a, 'push', 'main')
    assert out.returncode == 0 and remote_tip(a, 'main') == git(a, 'rev-parse', 'main') and '포털 고침' not in out.stdout


def remote_hook(remote, body):
    """원격이 새 끝을 받아들이기 바로 앞에 돌리는 update 훅."""
    hook = remote / 'hooks' / 'update'
    hook.parent.mkdir(exist_ok=True)
    hook.write_text('#!/bin/sh\n' + body, encoding='utf-8', newline='\n')
    hook.chmod(0o755)


def test_올리는_사이_다른_세션이_먼저_올려_원격_끝이_움직였으면_이어서_한_번_더_올린다(origin):
    remote, a = origin
    (a / 'workspace' / 'doc.txt').write_text('앞 세션\n', encoding='utf-8')
    assert sync(a, 'commit', '앞 세션').returncode == 0
    first = git(a, 'rev-parse', 'workspace')
    git(a, 'push', '-q', 'origin', f'{first}:refs/heads/앞세션')                   # 원격이 앞 세션의 커밋을 이미 받아 둔 모양
    (a / 'workspace' / 'note.txt').write_text('뒤 세션\n', encoding='utf-8')
    assert sync(a, 'commit', '뒤 세션').returncode == 0
    remote_hook(remote, f'[ -e moved ] || {{ touch moved; git update-ref refs/heads/workspace {first}; }}\n')    # 처음 한 번, 받는 도중에 끝이 움직인다
    out = sync(a, 'push')
    assert out.returncode == 0, out.stderr
    assert (remote / 'moved').exists() and '한 번 더' in out.stdout and remote_tip(a, 'workspace') == git(a, 'rev-parse', 'workspace')


def test_원격이_거절하면_다시_올리지_않고_까닭과_함께_실패로_끝난다(origin):
    remote, a = origin
    before = remote_tip(a, 'workspace')
    (a / 'workspace' / 'doc.txt').write_text('거절될 것\n', encoding='utf-8')
    assert sync(a, 'commit', '거절될 것').returncode == 0
    remote_hook(remote, 'echo x >> tried; echo 받지않음 >&2; exit 1\n')
    out = sync(a, 'push')
    assert out.returncode == 1 and '받지않음' in out.stderr and remote_tip(a, 'workspace') == before
    assert (remote / 'tried').read_text().split() == ['x']                          # 한 번만 물었다


# ---------------------------------------------------------------- pull
def test_새_PC는_원격의_작업_자료를_제자리에_받는다(origin, tmp_path):
    remote, a = origin
    b = second_pc(tmp_path, remote)
    assert (b / 'workspace' / 'doc.txt').read_text(encoding='utf-8') == '하나\n' and git(b, 'rev-parse', 'workspace') == remote_tip(b, 'workspace')


def test_원격이_고치고_지우고_더한_파일을_따라간다(origin, tmp_path):
    remote, a = origin
    b = second_pc(tmp_path, remote)
    (a / 'workspace' / 'doc.txt').write_text('A가 고침\n', encoding='utf-8')
    (a / 'workspace' / 'note.txt').unlink()
    (a / 'workspace' / 'new.txt').write_text('새 파일\n', encoding='utf-8')
    assert sync(a, 'commit', 'A 고침').returncode == 0 and sync(a, 'push').returncode == 0
    out = sync(b, 'pull')
    assert out.returncode == 0, out.stderr
    ws = b / 'workspace'
    assert ((ws / 'doc.txt').read_text(encoding='utf-8'), (ws / 'note.txt').exists(), (ws / 'new.txt').read_text(encoding='utf-8')) == ('A가 고침\n', False, '새 파일\n')
    assert git(b, 'rev-parse', 'workspace') == remote_tip(b, 'workspace')


def test_이_PC와_원격이_같은_줄을_고쳤으면_아무것도_쓰지_않고_멈추고_안내대로_원격_판을_두면_받아진다(origin, tmp_path):
    remote, a = origin
    b = second_pc(tmp_path, remote)
    before = git(b, 'rev-parse', 'workspace')
    (b / 'workspace' / 'doc.txt').write_text('B가 고침\n', encoding='utf-8')
    (a / 'workspace' / 'doc.txt').write_text('A가 고침\n', encoding='utf-8')
    (a / 'workspace' / 'new.txt').write_text('새 파일\n', encoding='utf-8')
    assert sync(a, 'commit', 'A 고침').returncode == 0 and sync(a, 'push').returncode == 0
    out = sync(b, 'pull')
    assert out.returncode == 1 and 'workspace/doc.txt' in out.stderr
    assert (b / 'workspace' / 'doc.txt').read_text(encoding='utf-8') == 'B가 고침\n' and not (b / 'workspace' / 'new.txt').exists()
    assert git(b, 'rev-parse', 'workspace') == before
    assert 'git show origin/workspace:<경로>' in out.stderr            # 안내: 이 PC 판을 옆에 두고 그 파일을 원격 판으로 바꾼 뒤 다시 받는다
    (b / 'workspace' / 'doc.txt').write_bytes(subprocess.run(['git', 'show', 'origin/workspace:workspace/doc.txt'], cwd=b, capture_output=True, check=True).stdout)
    assert sync(b, 'pull').returncode == 0
    assert ((b / 'workspace' / 'doc.txt').read_text(encoding='utf-8'), (b / 'workspace' / 'new.txt').read_text(encoding='utf-8')) == ('A가 고침\n', '새 파일\n')
    assert git(b, 'rev-parse', 'workspace') == remote_tip(b, 'workspace')


def test_이_PC와_원격이_한_파일의_다른_줄을_고쳤으면_세_판으로_합치고_이_PC의_고침은_미커밋으로_남는다(origin, tmp_path):
    remote, a = origin
    (a / 'workspace' / 'rules.md').write_text('첫 줄\n둘째 줄\n셋째 줄\n', encoding='utf-8')
    assert sync(a, 'commit', '세 줄 문서').returncode == 0 and sync(a, 'push').returncode == 0
    b = second_pc(tmp_path, remote)
    (b / 'workspace' / 'rules.md').write_text('첫 줄 B가 고침\n둘째 줄\n셋째 줄\n', encoding='utf-8')
    (a / 'workspace' / 'rules.md').write_text('첫 줄\n둘째 줄 A가 고침\n셋째 줄\n', encoding='utf-8')   # 바로 이웃한 줄 — git merge-file은 충돌로 본다
    assert sync(a, 'commit', 'A 고침').returncode == 0 and sync(a, 'push').returncode == 0
    out = sync(b, 'pull')
    assert out.returncode == 0, out.stderr
    assert 'workspace/rules.md' in out.stdout
    assert (b / 'workspace' / 'rules.md').read_text(encoding='utf-8') == '첫 줄 B가 고침\n둘째 줄 A가 고침\n셋째 줄\n'
    assert git(b, 'rev-parse', 'workspace') == remote_tip(b, 'workspace')
    assert sync(b, 'commit', 'B 고침').returncode == 0 and sync(b, 'push').returncode == 0      # 남은 B의 고침이 다음 커밋으로 올라간다
    assert git(b, 'show', 'origin/workspace:workspace/rules.md') == '첫 줄 B가 고침\n둘째 줄 A가 고침\n셋째 줄'


def test_원격이_안_바꾼_파일은_이_PC에서_고치는_중이어도_그대로_두고_원격_변경을_받는다(origin, tmp_path):
    remote, a = origin
    b = second_pc(tmp_path, remote)
    (b / 'workspace' / 'note.txt').write_text('B의 미커밋\n', encoding='utf-8')
    (a / 'workspace' / 'doc.txt').write_text('A가 고침\n', encoding='utf-8')
    assert sync(a, 'commit', 'A 고침').returncode == 0 and sync(a, 'push').returncode == 0
    out = sync(b, 'pull')
    assert out.returncode == 0, out.stderr
    assert (b / 'workspace' / 'doc.txt').read_text(encoding='utf-8') == 'A가 고침\n'
    assert (b / 'workspace' / 'note.txt').read_text(encoding='utf-8') == 'B의 미커밋\n'
    assert git(b, 'rev-parse', 'workspace') == remote_tip(b, 'workspace')


def test_이_PC에만_있는_파일과_같은_이름을_원격이_다른_내용으로_올리면_멈춘다(origin, tmp_path):
    remote, a = origin
    b = second_pc(tmp_path, remote)
    before = git(b, 'rev-parse', 'workspace')
    (b / 'workspace' / 'video.mp4').write_text('이 PC의 옛 판\n', encoding='utf-8')
    (a / 'workspace' / 'video.mp4').write_text('원격의 새 판\n', encoding='utf-8')
    assert sync(a, 'commit', 'A 영상').returncode == 0 and sync(a, 'push').returncode == 0
    out = sync(b, 'pull')
    assert out.returncode == 1 and 'workspace/video.mp4' in out.stderr
    assert (b / 'workspace' / 'video.mp4').read_text(encoding='utf-8') == '이 PC의 옛 판\n' and git(b, 'rev-parse', 'workspace') == before
    (b / 'workspace' / 'video.mp4').unlink()                           # 안내대로 치우면 받아진다
    assert sync(b, 'pull').returncode == 0 and (b / 'workspace' / 'video.mp4').read_text(encoding='utf-8') == '원격의 새 판\n'


def test_빼는_자리지만_브랜치에_있는_파일은_pull이_지금_파일로_견주어_원격_판을_받는다(origin, tmp_path):
    remote, a = origin
    branch_put(a, 'workspace/슬라이드/s-01.png', '하나', '빼는 자리 첫 판')
    b = second_pc(tmp_path, remote)
    png = b / 'workspace' / '슬라이드' / 's-01.png'
    assert png.read_text(encoding='utf-8') == '하나'
    branch_put(a, 'workspace/슬라이드/s-01.png', '둘', '빼는 자리 고친 판')
    out = sync(b, 'pull')
    assert out.returncode == 0, out.stderr                             # 「이 PC에서 지웠다」로 잘못 멈추지 않는다
    assert png.read_text(encoding='utf-8') == '둘'


def test_원격_workspace에_main_경로가_들어_있어도_pull은_멈추지_않고_main_파일을_쓰지_않는다(origin, tmp_path):
    remote, a = origin
    branch_put(a, 'README.md', '# workspace\n', '옛 판이 만든 README')
    branch_put(a, 'kept.txt', 'workspace 판\n', '잘못 든 main 경로')
    b = second_pc(tmp_path, remote)                                    # 새 PC의 첫 pull
    branch_put(a, 'README.md', '# workspace 고친 판\n', 'README 고침')
    (a / 'workspace' / 'doc.txt').write_text('A가 고침\n', encoding='utf-8')
    assert sync(a, 'commit', 'A 고침', '--만', 'workspace/doc.txt').returncode == 0 and sync(a, 'push').returncode == 0
    out = sync(b, 'pull')                                              # 끝이 README를 지우고 doc.txt를 고친 받기
    assert out.returncode == 0, out.stderr
    assert ((b / 'README.md').read_text(encoding='utf-8'), (b / 'kept.txt').read_text(encoding='utf-8')) == ('# 학생용\n', '처음\n')
    assert (b / 'workspace' / 'doc.txt').read_text(encoding='utf-8') == 'A가 고침\n' and git(b, 'status', '--porcelain') == ''


def test_이_PC에서_지운_파일은_되살리지_않는다(origin, tmp_path):
    remote, a = origin
    b = second_pc(tmp_path, remote)
    (b / 'workspace' / 'note.txt').unlink()                            # 이 PC에서 지움(아직 commit 전)
    (a / 'workspace' / 'doc.txt').write_text('A가 고침\n', encoding='utf-8')
    assert sync(a, 'commit', 'A 고침').returncode == 0 and sync(a, 'push').returncode == 0
    assert sync(b, 'pull').returncode == 0
    assert not (b / 'workspace' / 'note.txt').exists() and (b / 'workspace' / 'doc.txt').read_text(encoding='utf-8') == 'A가 고침\n'


def test_올리지_않은_로컬_커밋이_있으면_로컬_끝을_원격으로_옮기고_그_커밋의_파일은_디스크에_남겨_다음_커밋에_올린다(origin, tmp_path):
    remote, a = origin
    b = second_pc(tmp_path, remote)
    (b / 'workspace' / 'b.txt').write_text('B의 일\n', encoding='utf-8')
    assert sync(b, 'commit', 'B 커밋(올리지 않음)').returncode == 0
    (a / 'workspace' / 'doc.txt').write_text('A가 고침\n', encoding='utf-8')
    assert sync(a, 'commit', 'A 고침').returncode == 0 and sync(a, 'push').returncode == 0
    out = sync(b, 'pull')
    assert out.returncode == 0, out.stderr
    assert 'B 커밋(올리지 않음)' in out.stdout and 'workspace/b.txt' in out.stdout      # 브랜치에서 빠진 커밋과 그 파일을 알린다
    assert ((b / 'workspace' / 'b.txt').read_text(encoding='utf-8'), (b / 'workspace' / 'doc.txt').read_text(encoding='utf-8')) == ('B의 일\n', 'A가 고침\n')
    assert git(b, 'rev-parse', 'workspace') == remote_tip(b, 'workspace')
    assert sync(b, 'commit', 'B 커밋 다시').returncode == 0 and sync(b, 'push').returncode == 0
    assert (git(b, 'show', 'origin/workspace:workspace/b.txt'), git(b, 'show', 'origin/workspace:workspace/doc.txt')) == ('B의 일', 'A가 고침')


# ---------------------------------------------------------------- 정리(작업 폴더 · 연습 폴더 · 랩 DB)
LAB_IMAGE = 'neo4j:5.26-community'     # 랩 DB 이미지(실습시작/lab_db.py) — /data · /logs 를 VOLUME 으로 두어 컨테이너마다 익명 볼륨 둘이 생긴다


def _tool():
    """연습 폴더 자리(PRACTICE)는 도구 한 곳이 갖는다 — 시험도 그 값을 읽는다(이 PC D:/HYD-Practice)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location('sync_tool', ROOT / 'workspace' / '동기화.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def docker(*args, check=True):
    return subprocess.run(['docker', *args], capture_output=True, text=True, encoding='utf-8', errors='replace', check=check).stdout.strip()


def lab_box(token):
    """랩 DB처럼(이름 hyd-student-<id>, 라벨 hyd.practice.id=<id>) 만들기만 한 컨테이너(켜지 않음 — 익명 볼륨은 만들 때 생긴다) → 그 익명 볼륨들."""
    docker('create', '--name', f'hyd-student-{token}', '--label', f'hyd.practice.id={token}', LAB_IMAGE)
    return docker('inspect', '--format', '{{range .Mounts}}{{.Name}} {{end}}', f'hyd-student-{token}').split()


def task_dir(repo, name, state):
    t = repo / '작업' / name
    t.mkdir(parents=True)
    (t / '스펙.md').write_text(f'# 시험\n\n- 시작: 2026-01-01 · 상태: {state}\n', encoding='utf-8')
    return t


def test_정리는_끝난_작업의_연습_폴더와_그_랩_DB를_볼륨째_지우고_다른_작업_것과_가리키는_것은_남긴다(origin):
    _, a = origin
    practice, uid = _tool().PRACTICE, os.urandom(4).hex()
    done, keep, bare, pointed, stray = (f'2026-01-01_정리시험{k}-{uid}' for k in ('끝', '진행', '연습없음', '가리킴', '주인없음'))
    made = [practice / n for n in (done, keep, pointed, stray)]
    tokens = [f'{uid}a{i}' for i in range(3)]
    try:
        for n, state in ((done, '끝'), (keep, '진행'), (bare, '끝'), (pointed, '끝')):
            task_dir(a, n, state)
        for folder, token, state_file in zip(made[:3], tokens, ('.lab_connection.json', '랩_연결.json', '.lab_connection.json')):
            (folder / 'lab').mkdir(parents=True)
            (folder / 'lab' / state_file).write_text(f'{{"id": "{token}", "container": "hyd-student-{token}"}}', encoding='utf-8')
        made[3].mkdir(parents=True)
        volumes = [lab_box(t) for t in tokens]
        assert all(len(v) == 2 for v in volumes)
        (a / 'workspace' / 'note.txt').write_text(f'근거: D:/HYD-Practice/{pointed}/lab\n', encoding='utf-8')   # 밖의 문서가 그 연습 폴더를 가리킨다

        out = sync(a, '정리', '--실행')
        assert out.returncode == 0, out.stderr
        assert not (a / '작업' / done).exists() and not made[0].exists()
        assert docker('ps', '-a', '-q', '--filter', f'name=^hyd-student-{tokens[0]}$') == ''
        assert docker('volume', 'ls', '-q', *(x for v in volumes[0] for x in ('--filter', f'name={v}'))) == ''   # -v: 익명 볼륨도 지웠다
        assert f'지움 {done} · 연습 폴더 {made[0].as_posix()} · 랩 DB 컨테이너 1개(익명 볼륨째): hyd-student-{tokens[0]}' in out.stdout
        assert f'지움 {bare} · 연습 폴더 없음' in out.stdout and not (a / '작업' / bare).exists()
        assert (a / '작업' / keep).is_dir() and made[1].is_dir() and (a / '작업' / pointed).is_dir() and made[2].is_dir()
        assert f'못 지움 {pointed}' in out.stdout and 'workspace/note.txt' in out.stdout
        for token, vols in zip(tokens[1:], volumes[1:]):                 # 다른 작업 · 가리키는 작업의 랩 DB와 볼륨은 그대로
            assert docker('ps', '-a', '-q', '--filter', f'name=^hyd-student-{token}$') != ''
            assert sorted(docker('volume', 'ls', '-q', *(x for v in vols for x in ('--filter', f'name={v}'))).split()) == sorted(vols)
        assert made[3].is_dir() and stray in out.stdout                   # 작업 폴더가 없는 연습 폴더는 알리기만 한다
    finally:
        for token in tokens:
            docker('rm', '-f', '-v', f'hyd-student-{token}', check=False)
        for folder in made:
            shutil.rmtree(folder, ignore_errors=True)
