"""시작 · 끄기 스크립트(scripts/start_all.sh · stop_all.sh)가 멈출 때 학생에게 하는 말 — 실제 스크립트를 임시 저장소에서 끝까지 돌려 판정한다.

규칙(정답의 출처): 시작이 멈추면 그 단계에서 실제로 일어난 일의 까닭과 학생이 할 일을 말한다. 다른 까닭의 안내(포트 겹침 · 로그 보기)만 내밀지 않는다.
  · Docker Desktop 이 Windows 컨테이너 모드면 이미지 받기까지 가지 않고 1단계에서 바꾸는 법을 말하며 멈춘다.
  · Docker Desktop 약관에 아직 동의하지 않은 계정이면 동의할 때까지 기다렸다가 이어 간다(동의를 기다리는 시간은 엔진을 기다리는 3분에 넣지 않는다).
  · Docker 가 대답하지 않으면(엔진이 못 떠 Docker Desktop 이 연결만 받아 둠) 시작 · 끄기 · 점검은 정한 시간 안에 [멈춤] 으로 끝나고, 기다리던 docker 를 남기지 않는다.
  · 늦는 Docker(대답 없음)와 꺼진 Docker(연결 안 됨)를 같은 말로 알리지 않는다. 늦으면 끄기는 「꺼졌는지 확인하지 못했습니다」라고 말한다.
  · 끄기는 켜진 컨테이너의 목록을 받지 못했으면 「꺼짐」이라고 말하지 않는다.
  · 업무 DB 를 켜다 이미지 받기(망)에서 멈추면 망을 확인하라고 말한다.
  · 4단계가 빌드 · 받기에서 멈추면 까닭은 위 출력에 있다고 말한다(뜨지도 않은 서비스의 로그를 보라고만 하지 않는다).
  · 지식 지도 내용 검사(kg-seed 되읽기)가 실패해 AI 판단 서비스가 켜지지 않으면, 검사가 짚은 줄과 그 까닭(지식 지도를 직접 고침)과 되돌리는 길을 말한다.
  · 끄기는 이 폴더의 업무 DB 이름 기록이 없어 기본 이름의 업무 DB 를 껐으면 그렇게 말한다.
Docker · Supabase CLI 는 바깥이라 대역을 PATH 앞에 둔다: 스크립트가 묻는 명령에만 답하고(모르는 명령은 실패), 실패는 그 도구가 실제로 내는 꼴의 글로 낸다.
Docker Desktop 이 깔린 PC 에서도 대역이 이긴다 — 시작은 PATH 에 docker 가 있으면 Docker Desktop 자리를 앞에 끼우지 않고(windows_paths.sh), 파이썬 보조도
PATH 차례로 docker 를 찾는다(prepare_ports.docker_exe). 전에는 진짜 docker 가 대역을 가려 이 PC 의 진짜 Docker 에 망을 만들었다(2026-11-24 남은 망
hyd-business-db-hyd-portal-latest).
스크립트 · 파이썬 보조(scripts/*) · git 은 실제 것이다. 이 PC 값은 임시 저장소 안(.env · .hyd-runtime · it/supabase/.env)에만 쓰인다.
"""
import os
import random
import shutil
import subprocess
import time

import pytest

from conftest import ROOT, git

DOCKER = r'''#!/bin/bash
case "$*" in
  version*) if [ -n "${FAKE_HANG:-}" ]; then         # FAKE_HANG: 엔진이 못 떠 연결만 받아 둔 Docker Desktop — 진짜 docker 처럼 껍데기 밑의 Windows 프로그램이 대답 없이 돈다
           "$(cygpath -u "$SYSTEMROOT")/System32/PING.EXE" -n "$FAKE_HANG" 127.0.0.1 >/dev/null
         fi
         # FAKE_ENGINE: 이 파일이 생겨야 엔진이 응답한다. 연결이 안 되면 진짜 docker 는 빈 줄을 내고 오류로 끝난다
         if [ -z "${FAKE_ENGINE:-}" ] || [ -f "$FAKE_ENGINE" ]; then echo "${FAKE_OSTYPE:-linux}"; exit; fi
         echo; echo 'failed to connect to the docker API' >&2; exit 1;;
  "compose version") exit 0;;
  "compose up -d --build --remove-orphans") printf '%s\n' "${FAKE_UP_OUTPUT:-}" >&2; exit "${FAKE_UP_EXIT:-0}";;
  "compose restart ot-broker dmz-broker ot-bridge") exit 0;;
  compose\ logs*kg-seed) printf '%s\n' "${FAKE_SEED_LOG:-}";;
  "compose config --format json") printf '{"name": "hyd-fake", "networks": {"business-db": {"name": "hyd-business-db-%s"}}, "services": {}}\n' "$(sed -n 's/^HYD_SUPABASE_PROJECT=//p' .env)";;
  network\ inspect\ -f*) echo fake-net-id;;
  network\ inspect\ *) exit 0;;
  inspect\ -f*NetworkSettings.Networks*) printf '{"hyd-business-db-%s": {}}\n' "$(sed -n 's/^HYD_SUPABASE_PROJECT=//p' .env)";;      # 업무 DB · 메일함은 이미 그 망에 붙어 있다
  volume\ ls*neo4j-data*) echo hyd-fake_neo4j-data;;
  volume\ inspect\ -f*) echo 2026-11-24T16:20:08Z;;                                   # 업무 DB 데이터 볼륨을 만든 시각
  inspect\ -f*State.Running*) printf 'true\n%s\n' "${FAKE_INBUCKET_RUNNING:-true}";;    # 업무 DB · 메일함 컨테이너가 켜져 있는가
  # 업무 DB 에 묻기(psql) — FAKE_DB: ok(시드까지) · half(처음 준비 도중 끊김 — 표도 없다) · empty(표만 있고 시드 없음) · data(회사 없이 기록만)
  exec\ supabase_db_*to_regclass*) if [ "${FAKE_DB:-ok}" = half ]; then echo 'f|f'; else echo 't|t'; fi;;
  exec\ supabase_db_*"where id = 'hyd'"*) if [ "${FAKE_DB:-ok}" = ok ]; then echo 1; else echo 0; fi;;
  exec\ supabase_db_*"from public.tenants"*) if [ "${FAKE_DB:-ok}" = ok ]; then echo 1; else echo 0; fi;;
  exec\ supabase_db_*"from public.users"*) case "${FAKE_DB:-ok}" in ok) echo 18;; data) echo 3;; *) echo 0;; esac;;
  "compose --profile * stop") exit 0;;
  compose\ ps*) [ "${FAKE_NO_LIST:-}" != compose ] || { echo 'context deadline exceeded' >&2; exit 1; };;      # FAKE_NO_LIST: 그 목록을 주지 못하는 Docker
  ps*) [ "${FAKE_NO_LIST:-}" != ps ] || { echo 'context deadline exceeded' >&2; exit 1; };;
  volume\ ls*) ;;
  *) echo "docker 대역이 모르는 명령: $*" >&2; exit 97;;
esac
'''
NPX = r'''#!/bin/bash
[ -z "${FAKE_CALLS:-}" ] || printf '%s\n' "$*" >> "$FAKE_CALLS"          # 부른 차례를 남긴다(시험이 읽는다)
case "$*" in
  *" start") printf '%s\n' "${FAKE_SUPA_OUTPUT:-}" >&2; exit "${FAKE_SUPA_EXIT:-0}";;
  *" stop"|*" stop --no-backup"|*" migration up --local") exit 0;;
  *) echo "npx 대역이 모르는 명령: $*" >&2; exit 97;;
esac
'''


@pytest.fixture
def pc(tmp_path):
    """학생 PC 하나: 저장소에서 시작 · 끄기가 읽는 파일만 담은 git 저장소 + Docker · npx 대역. run(스크립트, **대역 답) → (종료 코드, 화면 글)."""
    bash = shutil.which('bash')      # PATH 의 bash(Git bash) — 이름만 주면 Windows 는 PATH 보다 System32 를 먼저 찾아 WSL bash 를 부른다
    if bash is None:
        pytest.fail('bash 가 없어 시작 스크립트를 돌릴 수 없습니다')
    repo, bin_dir = tmp_path / 'repo', tmp_path / 'bin'
    shutil.copytree(ROOT / 'scripts', repo / 'scripts', ignore=shutil.ignore_patterns('__pycache__'))
    (repo / 'it' / 'supabase').mkdir(parents=True)
    for name in ('.env.example', '.gitignore', 'compose.yaml', 'it/supabase/config.toml'):
        shutil.copy(ROOT / name, repo / name)
    git(repo, 'init', '-q', '.')
    git(repo, 'add', '-A')
    git(repo, '-c', 'user.name=t', '-c', 'user.email=t@example.invalid', 'commit', '-qm', '시험 저장소')
    bin_dir.mkdir()
    for name, body in (('docker', DOCKER), ('npx', NPX)):
        (bin_dir / name).write_text(body, encoding='utf-8', newline='\n')
        (bin_dir / name).chmod(0o755)
    if os.name == 'nt':      # 파이썬 보조(prepare_ports)는 셸과 같은 PATH 차례로 docker 를 찾는다(shutil.which — PATHEXT) — 같은 대역으로 잇는다
        (bin_dir / 'docker.cmd').write_text(f'@"{bash}" "%~dp0docker" %*\r\n', encoding='oem', newline='')
    keep = {k: v for k, v in os.environ.items() if k not in ('LLM_API_KEY', 'OPENAI_BASE_URL', 'LLM_MODEL', 'AI_MODE', 'COMPOSE_PROFILES')}

    def run(script, env_extra=None, **fake):
        env = dict(keep, PATH=f'{bin_dir}{os.pathsep}{keep["PATH"]}', **{f'FAKE_{k.upper()}': str(v) for k, v in fake.items()})
        if env_extra and 'ProgramFiles' in env_extra:      # Windows 는 새 프로그램의 ProgramFiles 를 ProgramW6432 값으로 다시 채운다
            env_extra = env_extra | {'ProgramW6432': env_extra['ProgramFiles']}
        if env_extra:      # 파이썬은 Windows 환경 변수 이름을 대문자로 준다 — 같은 이름의 다른 꼴이 둘 남지 않게 바꿔 끼운다
            env = {k: v for k, v in env.items() if k.upper() not in {e.upper() for e in env_extra}} | env_extra
        out = subprocess.run([bash, f'scripts/{script}'], cwd=repo, env=env, capture_output=True, text=True, encoding='utf-8', timeout=120)
        return out.returncode, out.stdout + out.stderr
    run.repo, run.bin = repo, bin_dir
    return run


def stopped(text):
    """화면 글에서 「[멈춤] …」 한 줄(스크립트가 멈추며 하는 말)."""
    lines = [line for line in text.splitlines() if line.startswith('[멈춤]')]
    assert len(lines) == 1, text
    return lines[0]


def test_Windows_컨테이너_모드면_이미지를_받기_전에_바꾸는_법을_말하며_멈춘다(pc):
    """전수 대조 07-15: Docker 가 응답하면 그대로 4단계까지 가서 이미지 받기가 「no matching manifest」로 멈췄고, 안내는 약관 동의 · Engine running 뿐이었다."""
    code, text = pc('start_all.sh', ostype='windows')
    said = stopped(text)
    assert code == 1 and 'Windows 컨테이너 모드' in said and 'Switch to Linux containers' in said
    assert '2/8' not in text                                   # 이 PC 값 준비 · 이미지 받기로 넘어가지 않았다


@pytest.mark.skipif(os.name != 'nt', reason='Docker Desktop 을 켜는 길은 Windows(Git Bash) 것')
@pytest.mark.parametrize('answer', ['동의', '닫음', '이미 동의'])
def test_약관에_동의하지_않은_계정이면_동의를_기다렸다가_이어_가고_창을_닫으면_까닭을_말한다(pc, tmp_path, answer):
    """사용자 2026-12-17 「동의를 누르면 알아서 이어서 되나요」: 전에는 동의와 엔진을 합쳐 3분만 기다리고 멈췄고, 창을 숨겨 켜서 약관이 보이지 않았다.
    tasklist 대역이 두 번째로 불릴 때 사람이 창에서 한 일(Accept · 닫기)을 일으킨다."""
    store, engine, style = tmp_path / 'appdata' / 'Docker' / 'settings-store.json', tmp_path / 'engine', tmp_path / 'style'
    store.parent.mkdir(parents=True)
    desktop = tmp_path / 'pf' / 'Docker' / 'Docker' / 'Docker Desktop.exe'
    desktop.parent.mkdir(parents=True)
    desktop.write_text('', encoding='utf-8')
    accepted = '{ "LicenseTermsVersion": 2 }'
    if answer == '이미 동의':
        store.write_text(accepted, encoding='utf-8')
    accept = f"printf '%s' '{accepted}' > '{store.as_posix()}'; touch '{engine.as_posix()}'"
    for name, body in {
        'powershell.exe': f"echo $HYD_STYLE > '{style.as_posix()}'" + (f"; touch '{engine.as_posix()}'" if answer == '이미 동의' else ''),
        'tasklist.exe': f"n='{(tmp_path / 'n').as_posix()}'; if [ ! -f \"$n\" ]; then touch \"$n\"; echo 'Docker Desktop.exe'; exit; fi\n"
                        + (f"{accept}; echo 'Docker Desktop.exe'" if answer == '동의' else 'echo 없음'),
    }.items():
        (pc.bin / name).write_text(f'#!/bin/bash\n{body}\n', encoding='utf-8', newline='\n')
        (pc.bin / name).chmod(0o755)
    code, text = pc('start_all.sh', env_extra={'ProgramFiles': str(tmp_path / 'pf'), 'APPDATA': str(tmp_path / 'appdata')},
                    engine=engine.as_posix(), up_exit=1, up_output='약관 뒤에서 멈춤')
    assert style.read_text().strip() == ('Hidden' if answer == '이미 동의' else 'Normal'), text      # 약관을 볼 사람이 있을 때만 창을 앞에 띄운다
    assert ('「Accept」를 눌러 주세요' in text) is (answer != '이미 동의')
    if answer == '닫음':
        assert code == 1 and '동의하기 전에 Docker Desktop이 닫혔습니다' in stopped(text) and '2/8' not in text
    else:
        assert '4/8' in text and '시스템을 켜지 못했습니다' in stopped(text), text      # 1단계를 지나갔다


def pings(token, stop=False):
    """대역 docker 가 대답 없이 돌린 PING(-n token) 의 수 — stop 이면 남은 것을 끝낸다."""
    found = (f"@(Get-CimInstance Win32_Process -Filter \"Name='PING.EXE'\" | Where-Object {{ $_.CommandLine -match ' -n {token} ' }})")
    command = f'{found} | ForEach-Object {{ Stop-Process -Id $_.ProcessId -Force }}' if stop else f'{found}.Count'
    out = subprocess.run(['powershell.exe', '-NoProfile', '-Command', command], capture_output=True, text=True, timeout=60)
    return None if stop else int(out.stdout.strip())


@pytest.mark.skipif(os.name != 'nt', reason='대답 없는 Docker Desktop 과 그 밑의 Windows 프로그램 끝내기는 Windows(Git Bash) 길')
@pytest.mark.parametrize('script, said', [
    ('start_all.sh', 'Docker가 제때 답하지 않았습니다'),
    ('stop_all.sh', '꺼졌는지 확인하지 못했습니다'),
    ('check_all.sh', 'Docker가 제때 답하지 않았습니다'),
], ids=['시작', '끄기', '점검'])
def test_엔진이_못_떠_Docker가_대답하지_않으면_정한_시간_안에_까닭을_말하며_멈추고_docker를_남기지_않는다(pc, tmp_path, script, said):
    """2026-12-18 빈 Windows 가상 PC(가상화 없음): Docker Desktop 은 엔진이 못 떠도 연결을 받아 둔 채 대답하지 않아 엔진을 묻는 docker 가 끝나지 않았고,
    시작 창은 「1/8 Docker 확인」에서 14분 넘게 아무 말 없이 멈췄다(엔진 3분 기다림도 [멈춤] 안내도 닿지 못함). 한도는 줄여 준다(한 번 묻기 2초 ·
    엔진 기다림 8초) — 실제 값(20초 · 3분)으로 재면 시험이 몇 분이 된다. bash 의 kill 만으로는 껍데기 밑의 Windows 프로그램이 남는다(실측)."""
    token = random.randint(30000, 60000)
    desktop = tmp_path / 'pf' / 'Docker' / 'Docker' / 'Docker Desktop.exe'
    desktop.parent.mkdir(parents=True)
    desktop.write_text('', encoding='utf-8')
    store, style = tmp_path / 'appdata' / 'Docker' / 'settings-store.json', tmp_path / 'style'
    store.parent.mkdir(parents=True)
    store.write_text('{ "LicenseTermsVersion": 2 }', encoding='utf-8')          # 약관은 동의했다 — 엔진만 뜨지 못한다
    (pc.bin / 'powershell.exe').write_text(f"#!/bin/bash\necho $HYD_STYLE > '{style.as_posix()}'\n", encoding='utf-8', newline='\n')
    (pc.bin / 'powershell.exe').chmod(0o755)
    begin = time.monotonic()
    try:
        code, text = pc(script, env_extra={'ProgramFiles': str(tmp_path / 'pf'), 'APPDATA': str(tmp_path / 'appdata'),
                                           'HYD_DOCKER_ANSWER_S': '2', 'HYD_ENGINE_WAIT_S': '8'}, hang=token)
        took = time.monotonic() - begin
        assert code == 1 and said in stopped(text), text
        assert took < 60, f'{took:.0f}초 걸렸다 — 한 번 묻기 2초 · 엔진 기다림 8초면 1분 안에 끝나야 한다\n{text}'
        assert pings(token) == 0, '대답 없던 docker 밑의 Windows 프로그램이 남았다'
        if script == 'start_all.sh':
            assert style.read_text().strip() == 'Hidden' and '최대 3분 기다립니다' in text and '2/8' not in text, text      # 켜고 기다린 뒤 멈췄다
    finally:
        pings(token, stop=True)


def test_업무_DB를_켜다_이미지_받기에서_멈추면_포트가_아니라_망을_확인하라고_말한다(pc):
    """전수 대조 07-17: 3단계 실패 안내가 포트 겹침만 말해, 학교망에서 이미지를 못 받은 학생이 끄기만 되풀이했다."""
    code, text = pc('start_all.sh', supa_exit=1, supa_output='failed to pull docker image: net/http: TLS handshake timeout')
    said = stopped(text)
    assert code == 1 and '업무 DB' in said and '인터넷 연결을 확인' in said and '이어서 받습니다' in said
    assert 'port is already allocated' in said                 # 포트가 겹친 경우의 길도 그대로 말한다(오류 글로 가려 쓰게)
    assert '4/8' not in text


def test_빌드에서_멈추면_까닭이_위_출력에_있다고_말하고_서비스_로그만_가리키지_않는다(pc):
    """전수 대조 07-16: 빌드 · 이미지 받기 실패에도 「docker compose logs <서비스>를 확인하세요」만 안내했다 — 뜨지 않은 서비스에는 로그가 없다."""
    code, text = pc('start_all.sh', up_exit=1, up_output='failed to solve: process "/bin/sh -c pip install -r requirements.txt" did not complete successfully')
    said = stopped(text)
    assert code == 1 and '위 오류' in said and '빌드' in said and '인터넷 연결을 확인' in said
    assert said.index('빌드') < said.index('docker compose logs')        # 로그 보기는 서비스가 뜬 뒤 멈춘 경우의 길로만 뒤에 온다
    assert '지식 지도' not in said                                       # 지식 지도 검사 실패가 아닌데 그 까닭을 대지 않는다
    assert '5/8' not in text


def test_지식_지도_내용_검사가_실패하면_검사가_짚은_줄과_까닭과_되돌리는_길을_말한다(pc):
    """전수 대조 12-3: 학생이 Neo4j Browser 에서 적재 지식의 관계 하나를 지우면 다음 시작에서 kg-seed 가 실패해 AI 판단 서비스(agent · dmn-mcp)가 뜨지
    않는데, 시작 창은 「시스템을 켜지 못했습니다 … docker compose logs」만 말했고 까닭은 kg-seed 로그의 영문 한 줄뿐이었다. kg-seed 의 실제 출력
    꼴(it/neo4j/seed.sh — 「CHECK FAILED: …」 · 「kg-seed FAILED read-back」)로 판정한다."""
    seed_log = 'CHECK FAILED: rule when does not state exactly its TESTS rule:ts1-hard: forecast_ts1 >= 60\nread-back: 25 checks, 1 failed\nkg-seed FAILED read-back'
    code, text = pc('start_all.sh', up_exit=1, up_output='service "kg-seed" didn\'t complete successfully: exit 1', seed_log=seed_log)
    said = stopped(text)
    assert code == 1 and '지식 지도의 내용 검사가 실패' in said and 'AI 판단 서비스' in said
    assert '  CHECK FAILED: rule when does not state exactly its TESTS rule:ts1-hard' in text       # 검사가 짚은 줄을 그대로 보인다
    assert '포털에서 넣은 문서' in said                         # 포털로 넣은 지식은 이 검사에 걸리지 않는다(seed_checks 머리말) — 그것을 까닭으로 대지 않는다
    assert 'Neo4j Browser' in said and '다시 만든 뒤' in said                            # 까닭과 첫째 길(지운 것을 다시 만든다)
    assert "docker volume rm hyd-fake_neo4j-data" in said                               # 둘째 길: 이 PC 의 실제 볼륨 이름으로
    assert '다시 넣어야 합니다' in said                                                   # 그 길이 지우는 것(직접 적재한 지식)을 말한다


@pytest.mark.parametrize('db, inbucket, said, calls', [
    ('half', 'false', '처음 준비(구조 · 기본 데이터)를 마치지 못한 채', ['start', 'stop --no-backup', 'start', 'migration up --local']),
    ('empty', 'true', '처음 준비(구조 · 기본 데이터)를 마치지 못한 채', ['start', 'stop --no-backup', 'start', 'migration up --local']),
    ('ok', 'false', '업무 DB 를 다시 켭니다(쌓인 데이터는 그대로)', ['start', 'stop', 'start', 'migration up --local']),
    ('ok', 'true', None, ['start', 'migration up --local']),
], ids=['처음_준비_도중_끊긴_DB', '끊긴_뒤_끄고_켠_DB', '메일함_꺼짐', '정상'])
def test_업무_DB를_켠_뒤_처음_준비가_끊긴_DB는_비우고_다시_준비하고_빠진_컨테이너는_다시_켠다(pc, tmp_path, db, inbucket, said, calls):
    """2026-11-25 실측(학생 PC 「Supabase 가 남아서 안 된다」): 처음 시작이 업무 DB 준비 도중 끊기면 CLI 는 다음 시작에서 「이미 켜짐」으로 보고
    빠진 메일함 · 시드를 채우지 않아, 다시 눌러도 끄고 켜도 process 가 「tenant hyd 없음」으로 죽었다. 시작은 그 DB 를 알아보고 비운 뒤 처음부터
    준비하고(정상 첫 시작과 같은 CLI 길), 시드가 있는데 메일함만 없거나 꺼졌으면 데이터를 둔 채 업무 DB 를 다시 켠다. 4단계는 일부러 멈춘다(이
    시험은 3단계를 잰다 — 그 뒤 단계가 이 PC 의 진짜 포털을 부르지 않게)."""
    log = tmp_path / 'npx.log'
    code, text = pc('start_all.sh', db=db, inbucket_running=inbucket, calls=log, up_exit=1, up_output='3단계 뒤에서 멈춤')
    assert [line.split(' ', 2)[2] for line in log.read_text(encoding='utf-8').splitlines()] == calls, text
    assert (said in text) if said else ('처음 준비' not in text and '다시 켭니다' not in text), text
    assert '4/8' in text and '시스템을 켜지 못했습니다' in stopped(text)          # 3단계를 지나갔다


def test_업무_DB에_회사_없이_기록이_있으면_지우지_않고_까닭을_말하며_멈춘다(pc, tmp_path):
    log = tmp_path / 'npx.log'
    code, text = pc('start_all.sh', db='data', calls=log)
    assert code == 1 and '업무 DB 의 상태를 확인하지 못했습니다' in stopped(text) and 'public.users 3줄' in text and '지우지 않고 멈춥니다' in text
    assert [line.split(' ', 2)[2] for line in log.read_text(encoding='utf-8').splitlines()] == ['start'] and '4/8' not in text



@pytest.mark.parametrize('script, said, not_said', [
    ('start_all.sh', "Docker Desktop을 열어", '제때 답하지 않았습니다'),
    ('stop_all.sh', 'Docker Desktop에 연결되지 않습니다', '확인하지 못했습니다'),
    ('check_all.sh', 'Docker에 연결되지 않습니다', '제때 답하지 않았습니다'),
], ids=['시작', '끄기', '점검'])
def test_꺼진_Docker는_늦는_Docker와_다른_말로_알린다(pc, tmp_path, script, said, not_said):
    """2026-12-22: 켜져 있는데 바쁜 PC 에서 끄기가 「Docker가 꺼져 있으면 실습 스택도 이미 꺼져 있습니다」로 끝나, 켜진 컨테이너를 둔 채 껐다고 믿게 했다."""
    # Docker Desktop 을 찾는 자리를 모두 빈 폴더로 — LOCALAPPDATA 를 빼면 이 PC 의 진짜 Docker Desktop(사용자 설치)을 찾아 켠다
    empty = {k: str(tmp_path / 'none') for k in ('ProgramFiles', 'APPDATA', 'LOCALAPPDATA')}
    code, text = pc(script, env_extra=empty, engine=(tmp_path / 'no-engine').as_posix())
    assert code == 1 and said in stopped(text) and not_said not in text, text


@pytest.mark.parametrize('no_list', ['compose', 'ps'], ids=['시스템 목록', '업무 DB 목록'])
def test_끄기는_켜진_컨테이너_목록을_받지_못하면_꺼졌다고_말하지_않는다(pc, no_list):
    """목록 명령이 실패하면 grep -c 가 0을 세어 「꺼짐」이라고 말했다."""
    code, text = pc('stop_all.sh', no_list=no_list)
    assert code == 1 and '꺼졌는지 확인하지 못했습니다' in stopped(text) and '꺼짐:' not in text, text


@pytest.mark.parametrize('known, note', [(False, True), (True, False)], ids=['이름 기록 없음', '이름 기록 있음'])
def test_끄기는_업무_DB_이름_기록이_없어_기본_이름으로_껐으면_그렇게_말한다(pc, known, note):
    """전수 대조 07-20: it/supabase/.env 가 없으면 Supabase CLI 는 커밋된 기본 이름(config.toml project_id)의 업무 DB 를 끈다 — 다른 폴더의 업무 DB 일 수
    있는데 「꺼짐」만 말했다."""
    if known:
        (pc.repo / 'it' / 'supabase' / '.env').write_text('SUPABASE_PROJECT_ID=hyd-mine\n', encoding='utf-8', newline='\n')
    code, text = pc('stop_all.sh')
    assert code == 0 and '꺼짐: 이 폴더의 시스템과 업무 DB' in text, text
    assert ('기본 이름(hyd-portal-latest)의 업무 DB를 껐습니다' in text) is note
