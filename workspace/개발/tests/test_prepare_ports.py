"""시작 2단계(scripts/prepare_ports.py) — 이 폴더 · 이 PC의 프로젝트 이름과 포트를 정하고, git 이 추적하는 파일은 바꾸지 않는다.

규칙(정답의 출처):
  · 시작 뒤 `git status` 에 바뀐 파일이 없다. 이 PC 값은 .hyd-runtime/ · .env · it/supabase/.env(모두 git 밖)에만.
  · 수업 구성은 compose.yaml 한 곳 — .env 의 옛 줄(배속 · 중계 주소 등)은 컨테이너에 닿지 않고, 시작이 그 줄을 주석으로 끄고 알린다.
  · compose 에서 뺀 볼륨은 시작이 compose 를 켠 뒤 이 폴더 프로젝트의 것만 지운다(Docker 는 실제로 돌린다 — 버릴 볼륨 이름).
  · 앞 판 시작이 config.toml 에 써 넣은 업무 DB 이름 · 포트를 이어받아 기존 볼륨(supabase_db_<이름>)에 그대로 붙는다.
  · 같은 폴더(두 번째 · 껐다 켜기 · 컨테이너만 지운 경우)는 이름 · 포트가 그대로, 옮긴 폴더는 실습 기록을 이어 쓰고,
    복사한 폴더 · 다른 폴더가 있는 새 폴더는 원래 폴더의 데이터를 건드리지 않고 따로 시작하며 그 사실을 알린다.
Docker · 운영체제는 바깥이라 대체물을 쓴다: 컨테이너 · 볼륨 라벨(이 PC에서 읽은 실제 모양), 포트 빈자리(probe), 폴더 존재(exists).
git 은 실제 git 으로 임시 저장소를 만든다.
"""
import json
import os
import shutil
import stat
import subprocess
from pathlib import Path

import pytest

import hyd_env
import prepare_ports as pp

from conftest import ROOT as REPO, git
FREE = lambda port: True


def committed_config() -> str:
    return subprocess.run(['git', '-C', str(REPO), 'show', 'HEAD:it/supabase/config.toml'], capture_output=True, check=True).stdout.decode('utf-8')


def dirty_config(project_id='hyd-system-audit-20261026', shift=10000, portal=8088) -> str:
    """앞 판 시작(옛 prepare_ports)이 고쳐 쓴 모양 — project_id 와 업무 DB 포트, [auth] 의 포털 포트만 다르다."""
    text = committed_config()
    text = text.replace('project_id = "hyd-portal-latest"', f'project_id = "{project_id}"')
    for port in (54321, 54322, 54323, 54324, 54325, 54326):
        text = text.replace(f'= {port}\n', f'= {port + shift}\n')
    return text.replace('localhost:8088', f'localhost:{portal}')




def _edited(text: str, old: str, new: str) -> str:
    """받은 설정의 한 칸을 고친 글 — 그 칸이 받은 설정에 없으면(설정이 바뀌어 시험이 아무것도 고치지 않게 되면) 멈춘다.
    전에는 `enable_signup = true` 를 고쳤는데 받은 설정이 모두 false 로 바뀐 뒤로 이 경우가 「앞 판이 고친 칸만」과 같은 글이 됐다."""
    assert old in text, f'받은 설정에 {old!r} 칸이 없다 — 시험이 고칠 칸을 다시 정한다'
    return text.replace(old, new, 1)


def make_checkout(root: Path, *, config=None, env='LLM_API_KEY=\n', commit=True) -> Path:
    """학생이 받은 폴더 한 벌(시작이 읽는 파일만): compose.yaml · .gitignore · config.toml · .env."""
    (root / 'it' / 'supabase').mkdir(parents=True)
    shutil.copyfile(REPO / 'compose.yaml', root / 'compose.yaml')
    shutil.copyfile(REPO / '.gitignore', root / '.gitignore')
    (root / 'it' / 'supabase' / 'config.toml').write_text(committed_config(), encoding='utf-8', newline='\n')
    if commit:
        git(root, 'init', '-q')
        git(root, '-c', 'user.email=t@t', '-c', 'user.name=t', 'add', 'compose.yaml', '.gitignore', 'it/supabase/config.toml')
        git(root, '-c', 'user.email=t@t', '-c', 'user.name=t', 'commit', '-q', '-m', 'base')
    if config is not None:
        (root / 'it' / 'supabase' / 'config.toml').write_text(config, encoding='utf-8', newline='\n')
    (root / '.env').write_text(env, encoding='utf-8')
    return root


def remove_tree(path):
    """git 객체 파일은 읽기 전용이라 Windows 에서 지우기 전에 쓰기 권한을 준다."""
    shutil.rmtree(path, onexc=lambda fn, p, exc: (os.chmod(p, stat.S_IWRITE), fn(p)))


def empty_inventory():
    return {'compose': {}, 'supabase': {}}


def run(root, inventory=None, *, probe=FREE, exists=None, environ=None, container_ports=()):
    return pp.prepare(root, inventory=inventory or empty_inventory(), container_ports=list(container_ports), probe=probe,
                      exists=exists or (lambda p: Path(p).is_dir()), environ=environ or {})


def outputs(root: Path) -> dict:
    return {name: (root / name).read_bytes() for name in ('.env', 'it/supabase/.env', '.hyd-runtime/ports.json', '.hyd-runtime/project.json')}


def record(root):
    return json.loads((root / '.hyd-runtime' / 'project.json').read_text(encoding='utf-8'))


def ports(root):
    return {int(k): v for k, v in json.loads((root / '.hyd-runtime' / 'ports.json').read_text(encoding='utf-8')).items()}


# ---------------------------------------------------------------- it/supabase/.env 는 시작이 만든 것만 고쳐 쓴다
# 앞 판 시작이 쓴 첫 줄(12-11 띄어쓰기 정리 전). 이 PC와 그 전에 시작한 학생 PC에 이 줄로 된 파일이 남아 있다
HEAD_BEFORE_1211 = '# 시작(scripts/prepare_ports.py)이 만드는 이 PC의 업무 DB 이름 · 포트 — Supabase CLI 가 읽는다. 손으로 고치지 않는다(git 에 올라가지 않는다).'


@pytest.mark.parametrize('head', [pp.SUPABASE_ENV_HEAD, HEAD_BEFORE_1211], ids=['지금_판이_쓴_파일', '12-11_전_판이_쓴_파일'])
def test_앞_판_시작이_쓴_업무DB_설정은_설명_글이_달라도_이어_받아_지금_판으로_다시_쓴다(tmp_path, head):
    root = make_checkout(tmp_path / 'hyd')
    (root / 'it' / 'supabase' / '.env').write_text(f'{head}\nSUPABASE_PROJECT_ID=hyd-portal-latest\nSUPABASE_DB_PORT=64322\n', encoding='utf-8')
    run(root)
    assert (root / 'it' / 'supabase' / '.env').read_text(encoding='utf-8').startswith(pp.SUPABASE_ENV_HEAD + '\n')
    supa = hyd_env.read(root / 'it' / 'supabase' / '.env')
    assert supa['SUPABASE_PROJECT_ID'] == 'hyd-portal-latest' and supa['SUPABASE_DB_PORT'] == '64322'   # 앞 값을 이어받는다


def test_시작이_만들지_않은_업무DB_설정은_고쳐_쓰지_않고_멈춘다(tmp_path):
    root = make_checkout(tmp_path / 'hyd')
    mine = 'SUPABASE_PROJECT_ID=my-own\n'
    (root / 'it' / 'supabase' / '.env').write_text(mine, encoding='utf-8')
    with pytest.raises(pp.PrepareError, match='시작이 만든 파일이 아닙니다'):
        run(root)
    assert (root / 'it' / 'supabase' / '.env').read_text(encoding='utf-8') == mine


# ---------------------------------------------------------------- git 이 추적하는 파일을 바꾸지 않는다
@pytest.mark.parametrize('config', [None, dirty_config(), dirty_config('hyd-portal-latest-05e566f4a3', 10000, 18088)],
                         ids=['받은_그대로', '앞_판이_이름_포트를_고침', '앞_판이_포털_포트까지_고침'])
@pytest.mark.parametrize('busy', [(), (8088, 54322, 54324)], ids=['포트_비어_있음', '포털_업무DB_메일함_포트를_남이_씀'])
def test_시작_뒤_git_status에_바뀐_파일이_없다(tmp_path, config, busy):
    root = make_checkout(tmp_path / 'hyd', config=config)
    run(root, probe=lambda p: p not in busy)
    run(root, probe=lambda p: p not in busy)                          # 두 번째 시작도
    assert git(root, 'status', '--porcelain') == ''


def test_앞_판이_고친_config의_업무_DB_이름과_포트를_이어받아_같은_볼륨에_붙는다(tmp_path):
    root = make_checkout(tmp_path / 'hyd', config=dirty_config(), env='COMPOSE_PROJECT_NAME=hyd-system-audit-20261026\n')
    (root / '.hyd-runtime').mkdir()
    (root / '.hyd-runtime' / 'ports.json').write_text(json.dumps({'54322': 64322, '8088': 8088}), encoding='utf-8')
    here = str(root)
    inventory = {'compose': {'hyd-system-audit-20261026': {'roots': {here}, 'volumes': True}},
                 'supabase': {'hyd-system-audit-20261026': {'roots': {here}, 'volumes': True},
                              'hyd-portal-latest': {'roots': set(), 'volumes': True}}}   # 다른 사본이 남긴 옛 볼륨
    run(root, inventory)
    supa = hyd_env.read(root / 'it' / 'supabase' / '.env')
    assert supa['SUPABASE_PROJECT_ID'] == 'hyd-system-audit-20261026'
    assert supa['SUPABASE_DB_PORT'] == '64322' and supa['SUPABASE_API_PORT'] == '64321' and supa['SUPABASE_LOCAL_SMTP_SMTP_PORT'] == '64325'
    assert record(root)['supabase'] == 'hyd-system-audit-20261026' and record(root)['compose'] == 'hyd-system-audit-20261026'
    assert (root / 'it' / 'supabase' / 'config.toml').read_text(encoding='utf-8') == committed_config()


def test_기록도_env_이름_줄도_없으면_이_폴더가_띄운_컨테이너의_이름을_이어받는다(tmp_path):
    """앞 판에서 올라온 PC: .env 에 COMPOSE_PROJECT_NAME 이 없고 config.toml 은 받은 그대로여도, 이 폴더가 띄운 스택에 붙는다
    (다른 사본이 남긴 기본 이름 볼륨 hyd-iot-edu_* · supabase_db_hyd-portal-latest 에 붙지 않는다)."""
    root = make_checkout(tmp_path / 'hyd')
    (root / '.hyd-runtime').mkdir()
    (root / '.hyd-runtime' / 'ports.json').write_text('{"8088": 8088}', encoding='utf-8')
    here = str(root)
    inventory = {'compose': {'hyd-iot-edu': {'roots': set(), 'volumes': True},
                             'hyd-system-audit-20261026': {'roots': {here}, 'volumes': True}},
                 'supabase': {'hyd-portal-latest': {'roots': set(), 'volumes': True},
                              'hyd-system-audit-20261026': {'roots': {here}, 'volumes': True}}}
    run(root, inventory)
    assert (record(root)['compose'], record(root)['supabase']) == ('hyd-system-audit-20261026', 'hyd-system-audit-20261026')


@pytest.mark.parametrize('edit, restored', [
    (lambda t: t, False),                                                        # 받은 그대로 — 할 일 없음
    (lambda t: dirty_config(), True),                                            # 앞 판이 고친 칸만 다름 → 되돌림
    (lambda t: _edited(dirty_config(), 'enable_signup = false', 'enable_signup = true'), False),   # 다른 칸도 고침 → 그대로
    (lambda t: t.replace('[inbucket]', '[local_smtp]'), False),                  # 이 PC에서 섹션 이름을 고침 → 그대로
], ids=['받은_그대로', '앞_판이_고친_칸만', '다른_칸도_고침', '섹션_이름을_고침'])
def test_config는_앞_판이_고친_칸만_다를_때만_받은_그대로_되돌린다(tmp_path, edit, restored):
    root = make_checkout(tmp_path / 'hyd')
    current = edit(committed_config())
    (root / 'it' / 'supabase' / 'config.toml').write_text(current, encoding='utf-8', newline='\n')
    note = pp.restore_config(root, current, committed_config())
    after = (root / 'it' / 'supabase' / 'config.toml').read_text(encoding='utf-8')
    if current == committed_config():
        assert note is None and after == current
    elif restored:
        assert after == committed_config() and '되돌렸습니다' in note
    else:
        assert after == current and '그대로 둡니다' in note


def test_git_없는_ZIP_폴더에서도_시작한다(tmp_path):
    root = make_checkout(tmp_path / 'hyd', config=dirty_config(), commit=False)
    notes = run(root)
    assert hyd_env.read(root / 'it' / 'supabase' / '.env')['SUPABASE_PROJECT_ID'] == 'hyd-system-audit-20261026'
    assert not any('되돌' in n for n in notes)


# ---------------------------------------------------------------- 처음 · 두 번째 · 껐다 켜기 · 컨테이너만 지운 경우
def test_처음_시작은_기본_이름과_기본_포트를_쓴다(tmp_path):
    root = make_checkout(tmp_path / 'hyd')
    notes = run(root)
    assert record(root) == {'root': str(root), 'compose': 'hyd-iot-edu', 'supabase': 'hyd-portal-latest'}
    assert all(k == v for k, v in ports(root).items()) and notes == []
    env = hyd_env.read(root / '.env')
    assert env['COMPOSE_PROJECT_NAME'] == 'hyd-iot-edu' and env['HYD_PORT_8088'] == '8088' and env['HYD_PORTS'] == ''


def test_포트_표에는_PC에_실제로_여는_포트만_든다(tmp_path):
    """compose 가 PC 에 여는 포트(127.0.0.1 묶음)만 고르고 옮긴다 — 바깥 주소를 알리기만 하는 자리(redpanda 의 external 알림 19092, PC 에 열지
    않는다)를 고르면 쓰지 않는 포트의 겹침을 재고 「옮김」을 학생에게 알렸다(2026-11-25 독립 검토)."""
    root = make_checkout(tmp_path / 'hyd')
    run(root)
    assert set(ports(root)) - {d for d, _ in pp.DB_FIELDS.values()} == {1881, 3000, 7474, 7687, 8085, 8088, 9090}
    assert 'HYD_PORT_19092' not in hyd_env.read(root / '.env')


@pytest.mark.parametrize('state', ['running', 'stopped', 'containers_removed'])
def test_두_번째_시작은_같은_이름_같은_포트에_파일도_그대로다(tmp_path, state):
    root = make_checkout(tmp_path / 'hyd')
    run(root, probe=lambda p: p != 8088)                       # 처음: 8088 을 다른 프로그램이 써서 옮김
    first = outputs(root)
    here = str(root)
    roots = set() if state == 'containers_removed' else {here}
    inventory = {'compose': {'hyd-iot-edu': {'roots': roots, 'volumes': True}},
                 'supabase': {'hyd-portal-latest': {'roots': roots, 'volumes': True}}}
    portal = ports(root)[8088]
    running = [{'Config': {'Labels': {'com.docker.compose.project': 'hyd-iot-edu', 'com.docker.compose.project.working_dir': here}},
                'NetworkSettings': {'Ports': {'80/tcp': [{'HostPort': str(portal)}]}}}] if state == 'running' else []
    # 켜져 있으면 우리 컨테이너가 그 포트를 잡고 있어 probe 는 실패하지만 우리 것이라 다시 쓴다
    notes = run(root, inventory, probe=lambda p: p not in (8088, portal) if state == 'running' else p != 8088, container_ports=running)
    assert outputs(root) == first and notes == []


# ---------------------------------------------------------------- 새 폴더 · 옮긴 폴더 · 복사한 폴더
def test_옮긴_폴더는_이름을_이어받아_실습_기록을_이어_쓴다(tmp_path):
    old = make_checkout(tmp_path / 'old')
    run(old)
    new = tmp_path / 'new'
    shutil.copytree(old, new)
    remove_tree(old)
    inventory = {'compose': {'hyd-iot-edu': {'roots': {str(old)}, 'volumes': True}},
                 'supabase': {'hyd-portal-latest': {'roots': {str(old)}, 'volumes': True}}}
    notes = run(new, inventory)
    assert (record(new)['compose'], record(new)['supabase']) == ('hyd-iot-edu', 'hyd-portal-latest')
    assert record(new)['root'] == str(new) and any('옮긴' in n for n in notes)


def test_복사한_폴더는_원래_폴더의_시스템을_건드리지_않고_따로_시작한다(tmp_path):
    original = make_checkout(tmp_path / 'original')
    run(original)
    copy = tmp_path / 'copy'
    shutil.copytree(original, copy)
    inventory = {'compose': {'hyd-iot-edu': {'roots': {str(original)}, 'volumes': True}},
                 'supabase': {'hyd-portal-latest': {'roots': {str(original)}, 'volumes': True}}}
    notes = run(copy, inventory)
    names = (record(copy)['compose'], record(copy)['supabase'])
    assert names[0].startswith('hyd-iot-edu-') and names[1].startswith('hyd-portal-latest-')
    assert len(names[1]) <= 40                                       # Supabase CLI 가 40자로 자른다
    assert any(str(original) in n for n in notes)
    assert record(original)['compose'] == 'hyd-iot-edu'               # 원래 폴더의 기록은 그대로


def test_다른_폴더의_시스템이_있는_새_폴더는_그_폴더를_알려_주고_따로_시작한다(tmp_path):
    other = tmp_path / 'other'
    other.mkdir()
    root = make_checkout(tmp_path / 'hyd')
    inventory = {'compose': {'hyd-iot-edu': {'roots': {str(other)}, 'volumes': True}},
                 'supabase': {'hyd-portal-latest': {'roots': {str(other)}, 'volumes': True}}}
    notes = run(root, inventory)
    assert record(root)['compose'] != 'hyd-iot-edu' and any(str(other) in n and 'git pull' in n for n in notes)


def test_지워진_폴더가_남긴_시스템은_새_폴더가_이어받는다(tmp_path):
    root = make_checkout(tmp_path / 'hyd')
    gone = str(tmp_path / 'deleted')
    inventory = {'compose': {'hyd-iot-edu': {'roots': {gone}, 'volumes': True}},
                 'supabase': {'hyd-portal-latest': {'roots': {gone}, 'volumes': True}}}
    run(root, inventory)
    assert (record(root)['compose'], record(root)['supabase']) == ('hyd-iot-edu', 'hyd-portal-latest')


@pytest.mark.parametrize('saved, adopted', [(False, False), (True, True)])
def test_주인을_모르는_볼륨은_이_폴더가_전에_시작한_적이_있을_때만_이어받는다(tmp_path, saved, adopted):
    root = make_checkout(tmp_path / 'hyd')
    if saved:                                                         # 앞 판 시작이 남긴 포트 표 = 이 폴더가 쓰던 볼륨(컨테이너만 지운 경우)
        (root / '.hyd-runtime').mkdir()
        (root / '.hyd-runtime' / 'ports.json').write_text('{"8088": 8088}', encoding='utf-8')
    inventory = {'compose': {'hyd-iot-edu': {'roots': set(), 'volumes': True}},
                 'supabase': {'hyd-portal-latest': {'roots': set(), 'volumes': True}}}
    notes = run(root, inventory)
    assert (record(root)['supabase'] == 'hyd-portal-latest') is adopted
    assert any('알 수 없는' in n for n in notes) is not adopted


def test_이_폴더의_이름을_다른_살아_있는_폴더가_쓰면_데이터를_지키려고_멈춘다(tmp_path):
    root = make_checkout(tmp_path / 'hyd')
    run(root)
    other = tmp_path / 'other'
    other.mkdir()
    inventory = {'compose': {'hyd-iot-edu': {'roots': {str(other)}, 'volumes': True}}, 'supabase': {}}
    with pytest.raises(pp.PrepareError, match='other'):
        run(root, inventory)


def test_개발자가_고른_compose_이름은_바꾸지_않고_겹치면_멈춘다(tmp_path):
    root = make_checkout(tmp_path / 'hyd')
    other = tmp_path / 'other'
    other.mkdir()
    inventory = {'compose': {'dev': {'roots': {str(other)}, 'volumes': False}}, 'supabase': {}}
    with pytest.raises(pp.PrepareError):
        run(root, inventory, environ={'COMPOSE_PROJECT_NAME': 'dev'})


# ---------------------------------------------------------------- 포트 · 주소
def test_포털_포트가_겹치면_옮기고_업무_DB_로그인_주소도_따라간다(tmp_path):
    root = make_checkout(tmp_path / 'hyd')
    notes = run(root, probe=lambda p: p not in (8088, 54322))
    portal, db = ports(root)[8088], ports(root)[54322]
    assert portal != 8088 and db != 54322
    env, supa = hyd_env.read(root / '.env'), hyd_env.read(root / 'it' / 'supabase' / '.env')
    assert env['HYD_PORT_8088'] == str(portal) and f'8088={portal}' in env['HYD_PORTS'].split()
    record = json.loads((root / '.hyd-runtime' / 'project.json').read_text(encoding='utf-8'))
    assert supa['SUPABASE_DB_PORT'] == str(db) and env['HYD_SUPABASE_PROJECT'] == record['supabase'] == supa['SUPABASE_PROJECT_ID']
    assert 'SUPABASE_DSN' not in env                     # 컨테이너는 업무 DB 를 망 안의 이름으로 부른다 — 바깥 포트가 옮겨도 주소는 같다(compose.yaml)
    assert supa['SUPABASE_AUTH_SITE_URL'] == f'http://localhost:{portal}'
    assert any(f'8088→{portal}' in n for n in notes)


def test_빈_포트가_없으면_무엇을_할지_알리고_멈춘다():
    with pytest.raises(pp.PrepareError, match='빈 포트'):
        pp.allocate({8088}, {}, set(), set(), probe=lambda p: False)


@pytest.mark.parametrize('content', ['{망가짐', '{"8088": "글자"}', '[1, 2]'])
def test_망가진_포트_표는_그_파일을_가리키며_멈춘다(tmp_path, content):
    root = make_checkout(tmp_path / 'hyd')
    (root / '.hyd-runtime').mkdir()
    (root / '.hyd-runtime' / 'ports.json').write_text(content, encoding='utf-8')
    with pytest.raises(pp.PrepareError, match='ports.json'):
        run(root)


@pytest.mark.parametrize('content', ['{망가짐', '[]', '{"root": "x"}', '{"root": "", "compose": "a", "supabase": "b"}'])
def test_망가진_폴더_기록은_그_파일을_가리키며_멈춘다(tmp_path, content):
    root = make_checkout(tmp_path / 'hyd')
    (root / '.hyd-runtime').mkdir()
    (root / '.hyd-runtime' / 'project.json').write_text(content, encoding='utf-8')
    with pytest.raises(pp.PrepareError, match='project.json'):
        run(root)


def test_다른_인코딩으로_저장한_env는_다시_저장하라고_알린다(tmp_path):
    root = make_checkout(tmp_path / 'hyd')
    (root / '.env').write_bytes('# 수업 키\nLLM_API_KEY=\n'.encode('cp949'))
    with pytest.raises(pp.PrepareError, match='UTF-8'):
        run(root)


def test_시작이_만들지_않은_업무_DB_env는_덮어쓰지_않는다(tmp_path):
    root = make_checkout(tmp_path / 'hyd')
    (root / 'it' / 'supabase' / '.env').write_text('SUPABASE_AUTH_EXTERNAL_GITHUB_SECRET=x\n', encoding='utf-8')
    with pytest.raises(pp.PrepareError, match='it/supabase/.env'):
        run(root)
    assert (root / 'it' / 'supabase' / '.env').read_text(encoding='utf-8') == 'SUPABASE_AUTH_EXTERNAL_GITHUB_SECRET=x\n'


def test_실패하면_까닭을_보이고_1로_끝난다(tmp_path, capsys):
    root = make_checkout(tmp_path / 'hyd')
    (root / '.hyd-runtime').mkdir()
    (root / '.hyd-runtime' / 'ports.json').write_text('{망가짐', encoding='utf-8')
    assert pp.main(['prepare_ports.py', 'port', '8088'], root=root) == 1
    assert 'ports.json' in capsys.readouterr().err


def test_포트_조회는_저장된_바깥_포트를_낸다(tmp_path, capsys):
    root = make_checkout(tmp_path / 'hyd')
    run(root, probe=lambda p: p != 8088)
    assert pp.main(['prepare_ports.py', 'port', '8088'], root=root) == 0
    assert int(capsys.readouterr().out) == ports(root)[8088] != 8088


# ---------------------------------------------------------------- compose 가 시작에게 요구하는 값
def test_compose가_시작에게_요구하는_값은_시작이_모두_env에_적는다(tmp_path):
    """compose.yaml 의 ${이름:?…} 는 「시작 파일이 정한다」는 뜻 — 시작 2단계(키 판정 + 포트 준비) 뒤 .env 에 모두 있어야 한다."""
    import re
    root = make_checkout(tmp_path / 'hyd')
    assert hyd_env.main(['hyd_env.py', 'ai-mode'], root=root) == 0
    run(root)
    required = set(re.findall(r'\$\{([A-Z_0-9]+):\?', (REPO / 'compose.yaml').read_text(encoding='utf-8')))
    env = hyd_env.read(root / '.env')
    assert required and not {k for k in required if not env.get(k)}


def test_업무_DB_이름이_없는_env로는_compose가_기본_이름의_망에_붙지_않고_까닭과_함께_멈춘다(tmp_path):
    """업무 DB 망 이름에 기본값이 있으면 그 줄이 없는 .env 로 compose 를 직접 부른 PC 가 같은 기본 이름을 쓰는 다른 폴더의 업무 DB 에 말없이
    붙었다 — 그 값은 시작 파일만 정하고, 없으면 compose 가 어느 값이 없는지 말하며 멈춘다(다른 셋도 같은 규칙)."""
    root = make_checkout(tmp_path / 'hyd', env='LLM_API_KEY=\nAI_MODE=replay\nPROCESS_CALLER_TOKEN=t\nCMD_FINGERPRINT_KEY=k\n')
    out = docker('compose', '--project-directory', str(root), '-f', str(root / 'compose.yaml'), 'config', '--format', 'json', check=False)
    assert out.returncode != 0 and 'HYD_SUPABASE_PROJECT' in out.stderr and '시작 파일이 정합니다' in out.stderr, (out.returncode, out.stderr[-300:])


def test_아직_시작하지_않은_새_판의_env에서도_끄기는_compose_파일을_읽는다(tmp_path):
    """끄기는 시작이 정하는 값을 쓰지 않지만 compose 는 파일 전체를 읽는다 — 새 판을 받고 시작하기 전(.env 에 학생 키 줄만)에도 끄기의
    compose 가 파일을 읽어야 한다. 끄기 스크립트의 compose 함수 줄을 그대로 가져와 실제 docker compose 로 읽는다."""
    bash = shutil.which('bash')
    if bash is None:
        pytest.fail('bash 가 없어 끄기 스크립트의 compose 함수를 돌리지 못했다', pytrace=False)
    root = make_checkout(tmp_path / 'hyd')
    (define,) = [line for line in (REPO / 'scripts' / 'stop_all.sh').read_text(encoding='utf-8').splitlines() if line.startswith('compose() {')]
    out = subprocess.run([bash, '-c', define + '\ncompose config --quiet'], cwd=root, env=SHELL_ENV, capture_output=True, text=True,
                         encoding='utf-8', errors='replace', timeout=120)
    assert out.returncode == 0, out.stderr[-500:]


def test_내부_확인_값은_처음_한_번_만들고_다음_시작은_그대로_둔다(tmp_path):
    root = make_checkout(tmp_path / 'hyd', env='LLM_API_KEY=\nCMD_FINGERPRINT_KEY=teacher-key\n')    # 강사가 정해 둔 값
    run(root)
    first = hyd_env.read(root / '.env')
    run(root)
    second = hyd_env.read(root / '.env')
    assert len(first['PROCESS_CALLER_TOKEN']) >= 32 and first['PROCESS_CALLER_TOKEN'] == second['PROCESS_CALLER_TOKEN']
    assert first['CMD_FINGERPRINT_KEY'] == second['CMD_FINGERPRINT_KEY'] == 'teacher-key'
    other = make_checkout(tmp_path / 'other')
    run(other)
    assert hyd_env.read(other / '.env')['PROCESS_CALLER_TOKEN'] != first['PROCESS_CALLER_TOKEN']   # PC(폴더)마다 다른 값


# ---------------------------------------------------------------- 이 PC의 Docker 라벨 읽기
def test_라벨에서_폴더를_읽고_업무_DB_볼륨을_compose_볼륨으로_세지_않는다():
    containers = [
        {'com.docker.compose.project': 'hyd-system-audit-20261026', 'com.docker.compose.project.working_dir': 'D:\\work\\hyd'},
        {'com.supabase.cli.project': 'hyd-system-audit-20261026', 'com.supabase.cli.workdir': 'D:\\work\\hyd\\it'},
    ]
    volumes = [{'com.supabase.cli.project': 'hyd-portal-latest', 'com.docker.compose.project': 'hyd-portal-latest'},
               {'com.docker.compose.project': 'hyd-iot-edu'}]
    inv = pp.inventory_from_labels(containers, volumes)
    assert inv['supabase']['hyd-system-audit-20261026']['roots'] == {'D:\\work\\hyd'}
    assert inv['supabase']['hyd-portal-latest'] == {'roots': set(), 'volumes': True}
    assert 'hyd-portal-latest' not in inv['compose'] and inv['compose']['hyd-iot-edu']['volumes'] is True


# ---------------------------------------------------------------- 수업 구성은 compose 한 곳(옛 판 .env 줄)
OLD_ENV = ('LLM_API_KEY=\nTIME_SCALE=1\nLLM_RELAY_URL=https://old.example\nPROCESS_MODE=instance\nHYD_PORT_54322=54322\n'
           # 2026-11-24 앞 판이 적던 업무 DB 주소 · 메일함 포트(호스트 포트로 돌아 부르던 길) — 이제 compose 가 망 안의 이름을 정한다
           'SUPABASE_DSN=postgresql://postgres:postgres@host.docker.internal:64322/postgres\n'
           'ENTERPRISE_READ_DSN=postgresql://hyd_enterprise_reader:hyd-enterprise-read-local@host.docker.internal:64322/postgres\nEFFECTS_SMTP_PORT=64325\n'
           'HYD_MCP_OAUTH_CALLBACK_URL=http://localhost:8088/api/mcp/connections/callback\n')
OLD_KEYS = {'TIME_SCALE', 'LLM_RELAY_URL', 'PROCESS_MODE', 'HYD_PORT_54322', 'HYD_MCP_OAUTH_CALLBACK_URL', 'SUPABASE_DSN', 'ENTERPRISE_READ_DSN',
            'EFFECTS_SMTP_PORT'}


# 학생이 시작 파일을 연 셸처럼 — 이 테스트 묶음이 넣은 환경 값(TIME_SCALE 등)은 compose 가 .env 보다 먼저 쓰므로 넘기지 않는다
SHELL_ENV = {k: v for k, v in os.environ.items() if k.upper() in {'PATH', 'PATHEXT', 'SYSTEMROOT', 'WINDIR', 'COMSPEC', 'TEMP', 'TMP', 'USERPROFILE', 'HOME',
                                                                'APPDATA', 'LOCALAPPDATA', 'PROGRAMDATA', 'PROGRAMFILES', 'DOCKER_HOST',
                                                                'DOCKER_CONFIG', 'DOCKER_CONTEXT'}}


def docker(*args, check=True):
    try:
        out = subprocess.run(['docker', *args], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=300, env=SHELL_ENV)
    except OSError as exc:
        pytest.fail(f'docker 명령이 없어 실제 Compose · 볼륨 확인을 못 했다({exc})', pytrace=False)
    if check and out.returncode:
        pytest.fail(f'docker {" ".join(args[:3])} 실패 — Docker Desktop 을 켠다: {out.stderr.strip()[:300]}', pytrace=False)
    return out


def test_env에_옛_수업_값_줄이_있어도_컨테이너는_compose의_값을_받는다(tmp_path):
    import yaml
    root = make_checkout(tmp_path / 'hyd', env=OLD_ENV + 'AI_MODE=replay\nPROCESS_CALLER_TOKEN=t\nCMD_FINGERPRINT_KEY=k\nHYD_SUPABASE_PROJECT=hyd-test\n')
    resolved = json.loads(docker('compose', '--project-directory', str(root), '-f', str(root / 'compose.yaml'), 'config', '--format', 'json').stdout)['services']
    declared = yaml.safe_load((REPO / 'compose.yaml').read_text(encoding='utf-8'))
    scale = declared['x-class']['time-scale']
    timed = ('plant-sim', 'detector', 'process')
    assert {s: resolved[s]['environment']['TIME_SCALE'] for s in timed} == dict.fromkeys(timed, scale)
    assert resolved['process']['environment']['LLM_RELAY_URL'] == declared['services']['process']['environment']['LLM_RELAY_URL'] != 'https://old.example'
    # 업무 DB · 메일함: 옛 줄(호스트 포트 64322 · 64325)이 남아 있어도 망 안의 이름
    db = {s: e[k] for s, svc in resolved.items() for k in ('SUPABASE_DSN', 'ENTERPRISE_READ_DSN', 'ENTERPRISE_DSN') if k in (e := svc.get('environment') or {})}
    assert db and all('@db.supabase.internal:5432/' in v for v in db.values()), db
    assert (resolved['effects-mcp']['environment']['SMTP_HOST'], resolved['effects-mcp']['environment']['SMTP_PORT']) == ('inbucket', '1025')


def test_compose가_읽지_않는_옛_줄은_시작이_주석으로_끄고_한_번_알린다(tmp_path):
    root = make_checkout(tmp_path / 'hyd', env=OLD_ENV)
    notes = run(root)
    text, values = (root / '.env').read_text(encoding='utf-8'), hyd_env.read(root / '.env')
    assert not OLD_KEYS & set(values) and 'LLM_API_KEY' in values
    assert hyd_env.DISABLED + 'TIME_SCALE=1' in text.splitlines()
    assert [n for n in notes if '옛 줄' in n and all(k in n for k in OLD_KEYS)]
    assert not [n for n in run(root) if '옛 줄' in n]                  # 두 번째 시작은 더 알릴 것이 없다


@pytest.mark.parametrize('profiles, kept', [
    ('monitor,tools', True), ('monitor', True), ('*', True),
    ('ot,backbone,detect,knowledge,agent,enterprise,process,cliagents', False),   # 2026-10-29 판 .env.example 의 값 — 지금은 없는 프로필
    ('monitor,ot', False),
])
def test_COMPOSE_PROFILES는_compose에_있는_프로필만_적었을_때_남긴다(tmp_path, profiles, kept):
    root = make_checkout(tmp_path / 'hyd', env=f'LLM_API_KEY=\nCOMPOSE_PROFILES={profiles}\n')
    run(root)
    assert ('COMPOSE_PROFILES' in hyd_env.read(root / '.env')) is kept


def test_업무_DB_포트는_env가_아니라_업무_DB_env에만_적는다(tmp_path):
    root = make_checkout(tmp_path / 'hyd')
    run(root, probe=lambda p: p != 54322)
    env, supa = hyd_env.read(root / '.env'), hyd_env.read(root / 'it' / 'supabase' / '.env')
    db = ports(root)[54322]
    assert not {f'HYD_PORT_{d}' for d, _ in pp.DB_FIELDS.values()} & set(env)
    assert supa['SUPABASE_DB_PORT'] == str(db) and 'SUPABASE_DSN' not in env


# ---------------------------------------------------------------- compose 에서 뺀 볼륨
def test_지울_볼륨은_이_폴더_프로젝트가_만든_표의_이름만_고른다():
    label = lambda project, volume: {'com.docker.compose.project': project, 'com.docker.compose.volume': volume}
    volumes = {'hyd-a_enterprise-data': label('hyd-a', 'enterprise-data'),
               'hyd-b_enterprise-data': label('hyd-b', 'enterprise-data'),      # 다른 폴더의 시스템
               'hyd-a_process-data': label('hyd-a', 'process-data'),            # 지금 판이 쓰는 볼륨(실습 기록)
               'hyd-a_enterprise-data2': {}}                                    # 사람이 만든 볼륨(라벨 없음)
    assert pp.retired_targets('hyd-a', volumes) == ['hyd-a_enterprise-data']


@pytest.fixture
def throwaway_volumes():
    made = []

    def make(project, volume):
        name = f'{project}_{volume}'
        docker('volume', 'create', '--label', f'com.docker.compose.project={project}', '--label', f'com.docker.compose.volume={volume}', name)
        made.append(name)
        return name
    yield make
    for name in made:
        docker('volume', 'rm', '-f', name, check=False)


def listed(name):
    return name in docker('volume', 'ls', '-q').stdout.split()


def project_root(tmp_path, compose):
    (tmp_path / '.hyd-runtime').mkdir()
    (tmp_path / '.hyd-runtime' / 'project.json').write_text(json.dumps({'root': str(tmp_path), 'compose': compose, 'supabase': compose}), encoding='utf-8')
    return tmp_path


def test_시작은_이_폴더_프로젝트의_지운_볼륨을_실제로_지우고_다른_볼륨은_남긴다(tmp_path, throwaway_volumes, capsys):
    mine, other = f'hyd-test-retire-{os.getpid()}', f'hyd-test-retire-other-{os.getpid()}'
    retired, live, foreign = throwaway_volumes(mine, 'enterprise-data'), throwaway_volumes(mine, 'process-data'), throwaway_volumes(other, 'enterprise-data')
    assert pp.main(['prepare_ports.py', 'retire'], root=project_root(tmp_path, mine)) == 0
    assert (listed(retired), listed(live), listed(foreign)) == (False, True, True)
    assert retired in capsys.readouterr().out


def test_지울_볼륨을_컨테이너가_붙들고_있으면_그_이름과_확인_명령을_알리고_1로_끝난다(tmp_path, throwaway_volumes, capsys):
    mine = f'hyd-test-retire-busy-{os.getpid()}'
    retired = throwaway_volumes(mine, 'enterprise-data')
    holder = docker('create', '-v', f'{retired}:/data', 'python:3.12-slim', 'true').stdout.strip()
    try:
        assert pp.main(['prepare_ports.py', 'retire'], root=project_root(tmp_path, mine)) == 1
        err = capsys.readouterr().err
        assert retired in err and f'docker ps -a --filter volume={retired}' in err and listed(retired)
    finally:
        docker('rm', '-f', holder, check=False)


# ---------------------------------------------------------------- 업무 DB 망(시작 3단계 db-net)
BOXES = {'supabase_db_x': True, 'supabase_inbucket_x': True}


@pytest.mark.parametrize('tables, seeded, running, want', [
    ({'public.tenants': 1, 'public.users': 18}, True, BOXES, 'ok'),
    ({'public.tenants': 1, 'public.users': 18}, True, dict(BOXES, supabase_inbucket_x=False), 'restart'),       # 메일함이 없거나 꺼짐 — 데이터는 둔다
    ({'public.tenants': None, 'public.users': None}, False, dict(BOXES, supabase_inbucket_x=False), 'reinit'),  # 처음 준비 도중 끊김: 구조도 없다
    ({'public.tenants': 0, 'public.users': 0}, False, BOXES, 'reinit'),                                         # 그 뒤 끄고 켬: 구조만 있고 시드가 없다
], ids=['정상', '메일함_빠짐', '처음_준비_도중_끊김', '끊긴_뒤_백업에서_켬'])
def test_업무_DB를_켠_뒤_빠진_컨테이너와_처음_준비가_끊긴_DB를_가른다(tables, seeded, running, want):
    """CLI 는 업무 DB 컨테이너가 켜져 있으면 빠진 컨테이너 · 시드를 채우지 않아, 처음 시작이 도중에 끊긴 PC 는 몇 번을 다시 눌러도(끄고 켜도) process 가
    「tenant hyd 없음」으로 켜지지 못했다(2026-11-25 실측)."""
    assert pp.db_state(tables, seeded, running) == want


def test_시드의_회사가_없는데_기록이_있으면_지우지_않고_멈춘다():
    with pytest.raises(pp.PrepareError, match=r'public.users 3줄.*지우지 않고 멈춥니다'):
        pp.db_state({'public.tenants': 0, 'public.users': 3}, False, BOXES)


DB_MADE = '2026-11-24T16:20:08Z'             # docker volume inspect 의 CreatedAt 꼴(UTC, 초까지)


def box(service, *net_ids, created='2026-11-24T16:22:05.123456789Z'):      # docker inspect 의 Created 꼴(UTC, 나노초까지)
    return {'Config': {'Labels': {'com.docker.compose.service': service}}, 'Created': created,
            'NetworkSettings': {'Networks': {f'net{i}': {'NetworkID': n} for i, n in enumerate(net_ids)}}}


def test_업무_DB_망의_지금_판에_붙지_않은_서비스_컨테이너만_다시_만든다():
    """끄기 · Docker 정리로 망이 지워졌다 다시 만들어지면 멈춰 둔 컨테이너는 옛 망을 기억해 「network … not found」로 켜지지 못했다(2026-11-24 실측) —
    그 망을 쓰는 서비스 가운데 지금 판에 붙지 않은 것만 고른다(다른 망만 쓰는 서비스는 고르지 않는다)."""
    containers = [box('process', 'now', 'it'), box('agent', 'gone', 'it'), box('enterprise-sim'), box('neo4j', 'it')]
    assert pp.stale_services(containers, 'now', {'process', 'agent', 'enterprise-sim'}, DB_MADE) == ['agent', 'enterprise-sim']
    assert pp.stale_services(containers, 'now', set(), DB_MADE) == []


def test_업무_DB가_새로_만들어지기_전에_만든_서비스_컨테이너는_다시_만든다():
    """업무 DB 를 비우고 새로 만들면(데이터 볼륨을 지움) 켜져 있던 process 는 켜질 때 옛 DB 에 넣은 기준 흐름 배포를 새 DB 에 다시 넣지 않아, 시작 6단계가
    「배포된 운영 판본이 없습니다: anomaly_response」로 몇 번을 다시 눌러도 멈췄다(2026-11-25 실측) — 지금 업무 DB 의 데이터 볼륨보다 먼저 만든 컨테이너는
    망에 붙어 있어도 고른다. 같은 초 · 뒤에 만든 것은 고르지 않는다(첫 시작은 3단계가 DB 를 만든 뒤 4단계가 서비스를 만든다)."""
    users = {'process', 'agent', 'enterprise-sim'}
    containers = [box('process', 'now', created='2026-11-24T16:13:12.663800825Z'),          # 옛 DB 를 보고 켜졌다
                  box('agent', 'now', created='2026-11-24T16:20:08.999999999Z'),            # 같은 초
                  box('enterprise-sim', 'now'),                                              # 새 DB 뒤
                  box('neo4j', 'it', created='2026-11-24T16:00:00Z')]                        # 업무 DB 를 쓰지 않는다
    assert pp.stale_services(containers, 'now', users, DB_MADE) == ['process']
    assert pp.stale_services(containers, 'now', users, '2026-11-25T01:20:08+09:00') == ['process']      # 리눅스 데몬의 지역 시각 꼴(같은 순간)


# ---------------------------------------------------------------- 학교 · 회사 PC 의 프록시
def test_시작_점검이_이_PC_스택을_부르는_길은_프록시_설정이_있어도_프록시를_거치지_않는다():
    """2026-12-11 전수 점검: 학교 · 회사 PC 는 HTTP(S)_PROXY 환경 변수나 Windows 시스템 프록시를 쓰는데, 파이썬 urllib 은 둘 다 따르고
    127.0.0.1 을 저절로 빼지 않아 시작 · 점검의 포털 확인 · 흐름 배포 · 지식 적재가 프록시로 샜다. 그 길은 prepare_ports.open_local 하나다 —
    닿지 않는 프록시가 적힌 따로 뜬 프로세스(urllib 은 처음 열 때 프록시를 정해 둔다)에서 실제 세 스크립트의 부르는 함수가 이 PC 안 서버에
    닿고, 같은 환경의 그냥 urlopen 은 닿지 못함(잰 것이 실제 프록시 길)을 본다. 시스템 프록시(레지스트리)는 같은 ProxyHandler 가 읽으므로
    open_local 은 프록시 표를 비워(ProxyHandler({})) 둘 다 쓰지 않는다."""
    import sys
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    class Portal(BaseHTTPRequestHandler):
        def _answer(self):
            self.rfile.read(int(self.headers.get('content-length') or 0))
            body = json.dumps({'flows': [], 'ok': True}).encode()
            self.send_response(200)
            self.send_header('content-type', 'application/json')
            self.send_header('content-length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        do_GET = do_POST = _answer

        def log_message(self, *a):
            pass

    server = ThreadingHTTPServer(('127.0.0.1', 0), Portal)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{server.server_address[1]}'
    code = ('import json, urllib.request, check_stack, class_knowledge, c3_flows\n'
            'out = {}\n'
            'def run(name, call):\n'
            '    try:\n        out[name] = call()\n    except Exception as exc:\n        out[name] = type(exc).__name__\n'
            'run("urlopen", lambda: urllib.request.urlopen(URL + "/", timeout=3).status)\n'
            'run("portal_check", lambda: check_stack._portal_answer(URL + "/")[0] is None)\n'
            'run("check_http", lambda: check_stack.http("GET", URL + "/svc/process/healthz", timeout=3)["ok"])\n'
            'run("knowledge", lambda: class_knowledge.http_call(URL + "/svc/process")("GET", "/api/x")["ok"])\n'
            'run("flows", lambda: c3_flows.ensure(URL + "/svc/process"))\n'
            'print(json.dumps(out))\n').replace('URL', repr(url))
    proxy_env = ('HTTPS_PROXY', 'HTTP_PROXY', 'ALL_PROXY', 'NO_PROXY', 'https_proxy', 'http_proxy', 'all_proxy', 'no_proxy')
    env = {k: v for k, v in os.environ.items() if k not in proxy_env}
    env.update(HTTP_PROXY='http://127.0.0.1:9', HTTPS_PROXY='http://127.0.0.1:9', http_proxy='http://127.0.0.1:9',
               PYTHONPATH=os.pathsep.join([str(REPO / 'scripts'), *[p for p in sys.path if p]]))
    try:
        done = subprocess.run([sys.executable, '-c', code], env=env, capture_output=True, text=True, timeout=60, cwd=REPO)
        assert done.returncode == 0, done.stderr[-2000:]
        out = json.loads(done.stdout.strip().splitlines()[-1])
    finally:
        server.shutdown()
    assert out['urlopen'] != 200, out          # 그냥 열면 프록시로 가 닿지 못한다
    assert {k: v for k, v in out.items() if k != 'urlopen'} == {'portal_check': True, 'check_http': True, 'knowledge': True, 'flows': 0}, out


def test_이_PC_안_주소가_아니면_open_local_은_부르지_않고_실패한다():
    with pytest.raises(ValueError, match='이 PC 안 주소만'):
        pp.open_local('http://hyd-relay.example/v1/models', timeout=1)
