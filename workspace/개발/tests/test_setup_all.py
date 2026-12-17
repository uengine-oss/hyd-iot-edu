"""한번에.bat(scripts/setup_all.ps1) — 여러 PC를 준비하는 사람이 더블클릭 한 번으로 설치 → 재시작 → 시작 → 포털까지 가는가.

규칙(정답의 출처 — 사용자 2026-12-17): PC마다 더블클릭 · 관리자 「예」 · 재시작 뒤 로그인만 한다. 설치가 하나라도 실패하면 시작으로 가지 않고,
Docker 약관 창은 되도록 뜨지 않게 하며, ZIP · USB에서 실행하면 실습 폴더를 이 PC에 받아 거기서 켠다.
스크립트는 실제 것을 끝까지 돌린다. 이 PC에서 정말 일어나면 안 되는 것(관리자 승인 창 · PC 재시작 · 로그인 때 실행 등록 · 시스템 켜기 · 브라우저)만 같은
이름의 PowerShell 함수로 바꾼다(함수가 명령 · 프로그램보다 먼저 불린다). git은 실제 것이고, 받는 주소만 이 PC의 시험 저장소로 돌린다.
"""
import json
import os
import shutil
import subprocess

import pytest

from conftest import ROOT, git

FAKES = r'''
[Console]::OutputEncoding = [Text.Encoding]::UTF8
function Note($text) { [IO.File]::AppendAllText($env:HYD_LOG, "$text`n") }
function Start-Process { param($FilePath, $Verb, $ArgumentList, [switch]$PassThru)
    if ($Verb -ne 'RunAs') { Note "열기 $FilePath"; return }
    Note "설치 $ArgumentList"
    if ($env:HYD_INSTALL -eq '거절') { throw '사용자가 작업을 취소했습니다' }
    $p = New-Object PSObject -Property @{ Handle = 1; ExitCode = [int]$env:HYD_INSTALL }
    $p | Add-Member -MemberType ScriptMethod -Name WaitForExit -Value { } -PassThru }
function New-ItemProperty { param($Path, $Name, $Value, $PropertyType, [switch]$Force) Note "등록 $Path $Value" }
function shutdown.exe { Note "재시작 $args"; $global:LASTEXITCODE = 0 }
function cmd.exe { Note "시작 $args"; $global:LASTEXITCODE = [int]$env:HYD_START }
function Read-Host { }
function Get-Process { }
foreach ($name in 'shutdown.exe', 'cmd.exe', 'Start-Process', 'New-ItemProperty') { if ((Get-Command $name).CommandType -ne 'Function') { throw "$name 이 진짜 명령이다" } }
'''


def powershell(command, **env):
    exe = shutil.which('powershell')
    if not exe:
        pytest.skip('Windows PowerShell 전용')
    return subprocess.run([exe, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', FAKES + command], env={**os.environ, **env},
                          capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=120)


@pytest.fixture
def pc(tmp_path):
    """준비할 PC 하나. run(설치 종료 코드, 시작 종료 코드, resume) → (종료 코드, 화면 글, 일어난 일 차례)."""
    folder = tmp_path / '실습 폴더'                       # 빈칸 · 한글이 든 자리에서도 돈다
    shutil.copytree(ROOT / 'scripts', folder / 'scripts', ignore=shutil.ignore_patterns('__pycache__'))
    git(tmp_path, 'init', '-q', str(folder))
    (folder / '.hyd-runtime').mkdir()
    (folder / '.hyd-runtime' / 'ports.json').write_text('{"8088": 18088}', encoding='utf-8')
    log, appdata = tmp_path / 'log.txt', tmp_path / 'appdata'

    def run(install=0, start=0, resume=False):
        out = powershell(f"& '{folder}\\scripts\\setup_all.ps1' {'-Resume' if resume else ''}; exit $LASTEXITCODE",
                         HYD_LOG=str(log), HYD_INSTALL=str(install), HYD_START=str(start), APPDATA=str(appdata), TEMP=str(tmp_path))
        return out.returncode, out.stdout + out.stderr, log.read_text(encoding='utf-8').splitlines() if log.exists() else []
    run.folder, run.docker = folder, appdata / 'Docker' / 'settings-store.json'
    return run


def kinds(events):
    return [e.split(' ', 1)[0] for e in events]


def test_설치가_끝나면_묻지_않고_시작하고_이_PC의_포털_주소를_연다(pc):
    code, text, events = pc()
    assert code == 0 and kinds(events) == ['설치', '시작', '열기'], text
    assert '-Unattended' in events[0] and '-PracticeFolder' not in events[0]          # git으로 받은 폴더라 여기서 켠다
    assert f'{pc.folder}\\setup\\시작.bat' in events[1]
    assert events[2] == '열기 http://127.0.0.1:18088'                                  # 옮긴 포트를 따른다
    assert json.loads(pc.docker.read_text(encoding='utf-8'))['LicenseTermsVersion'] == 2


def test_재시작이_필요하면_로그인_때_이어갈_것을_등록하고_시작하지_않고_재시작한다(pc):
    code, text, events = pc(install=3010)
    assert code == 0 and kinds(events) == ['설치', '등록', '재시작'], text
    assert 'RunOnce' in events[1] and f'-File "{pc.folder}\\scripts\\setup_all.ps1" -Resume' in events[1]
    command = events[1].split('RunOnce ', 1)[1]
    assert len(command) <= 260                                                          # RunOnce가 받는 길이
    assert '같은 계정' in text


def test_재시작_뒤에는_설치를_다시_하지_않고_시작부터_잇는다(pc):
    code, text, events = pc(resume=True)
    assert code == 0 and kinds(events) == ['시작', '열기'], text


@pytest.mark.parametrize('install, said', [(1, '설치가 끝나지 않아'), ('거절', '관리자 승인을 받지 못해')])
def test_설치가_실패하거나_승인하지_않으면_시작하지_않고_까닭을_말하며_멈춘다(pc, install, said):
    code, text, events = pc(install=install)
    assert code == 1 and kinds(events) == ['설치'] and said in text, text


def test_시작이_실패하면_끝났다고_하지_않고_포털을_열지_않는다(pc):
    code, text, events = pc(start=1)
    assert code == 1 and kinds(events) == ['설치', '시작'] and '모두 끝났습니다' not in text, text


def test_ZIP으로_푼_폴더에서_실행하면_실습_폴더를_C드라이브에_받게_한다(pc):
    shutil.rmtree(pc.folder / '.git', onexc=lambda f, p, _: (os.chmod(p, 0o700), f(p)))
    _, text, events = pc(install=3010)
    target = f"{os.environ['SystemDrive']}\\hyd-iot-edu"
    assert f'-PracticeFolder "{target}"' in events[0], text
    assert f'"{target}\\scripts\\setup_all.ps1" -Resume' in events[1]


STEPS = f". '{ROOT}\\scripts\\setup_all_steps.ps1'; "


@pytest.mark.parametrize('before, changed', [(None, True), ({'AutoStart': False, 'Nested': {'a': [1]}}, True), ({'LicenseTermsVersion': 0}, True),
                                             ({'LicenseTermsVersion': 3, 'AutoStart': False}, False)],
                         ids=['설정 없음', '다른 설정만', '동의 전', '이미 동의'])
def test_약관_기록은_동의하지_않은_계정에만_넣고_다른_설정은_그대로_둔다(tmp_path, before, changed):
    store = tmp_path / 'Docker' / 'settings-store.json'
    if before is not None:
        store.parent.mkdir()
        store.write_text(json.dumps(before), encoding='utf-8')
    out = powershell(STEPS + f"Set-DockerTermsAccepted '{store}'")
    assert out.stdout.strip() == str(changed), out.stderr
    raw = store.read_bytes()
    assert not raw.startswith(b'\xef\xbb\xbf')                                          # JSON에 BOM이 있으면 읽지 못하는 프로그램이 있다
    assert json.loads(raw) == ({**(before or {}), 'LicenseTermsVersion': 2} if changed else before)


def publish(origin, text):
    """GitHub에 새 판이 올라온다."""
    (origin / '새글.txt').write_text(text, encoding='utf-8')
    git(origin, 'add', '-A')
    git(origin, '-c', 'user.name=t', '-c', 'user.email=t@example.invalid', 'commit', '-qm', text)


@pytest.fixture
def github(tmp_path):
    """받는 주소를 이 시험의 저장소로 돌린 환경 변수."""
    origin = tmp_path / 'origin'
    shutil.copytree(ROOT / 'scripts', origin / 'scripts', ignore=shutil.ignore_patterns('__pycache__'))
    git(tmp_path, 'init', '-q', str(origin))
    git(origin, 'add', '-A')
    git(origin, '-c', 'user.name=t', '-c', 'user.email=t@example.invalid', 'commit', '-qm', '시험 저장소')
    return {'GIT_CONFIG_COUNT': '1', 'GIT_CONFIG_KEY_0': f'url.{origin.as_uri()}.insteadOf', 'GIT_CONFIG_VALUE_0': 'https://github.com/uengine-oss/hyd-iot-edu.git'}


def test_실습_폴더를_최신_판만_받고_옆에_둔_키_파일을_옮긴다(tmp_path, github):
    zip_folder, target = tmp_path / 'zip', tmp_path / 'hyd-iot-edu'
    zip_folder.mkdir()
    (zip_folder / '.env').write_text('LLM_API_KEY=시험\n', encoding='utf-8')
    publish(tmp_path / 'origin', '둘째 판')
    out = powershell(STEPS + f"Initialize-PracticeFolder '{zip_folder}' '{target}'", **github)
    assert '새로 받음 · .env 복사함' in out.stdout, out.stdout + out.stderr
    assert (target / '새글.txt').read_text(encoding='utf-8') == '둘째 판'
    assert git(target, 'rev-list', '--count', 'HEAD').strip() == '1'                     # 지난 기록은 받지 않는다


@pytest.mark.parametrize('touched', [False, True], ids=['고친 것 없음', '같은 파일을 고침'])
def test_이미_있는_실습_폴더는_최신_판으로_맞추되_이_PC의_키와_고친_파일은_덮지_않는다(tmp_path, github, touched):
    zip_folder, target = tmp_path / 'zip', tmp_path / 'hyd-iot-edu'
    zip_folder.mkdir()
    (zip_folder / '.env').write_text('LLM_API_KEY=시험\n', encoding='utf-8')
    publish(tmp_path / 'origin', '첫 판')
    command = STEPS + f"try {{ Initialize-PracticeFolder '{zip_folder}' '{target}' }} catch {{ '멈춤 ' + $_.Exception.Message }}"
    powershell(command, **github)
    (target / '.env').write_text('LLM_API_KEY=이 PC 것\n', encoding='utf-8')
    if touched:
        (target / '새글.txt').write_text('학생이 고침', encoding='utf-8')
    publish(tmp_path / 'origin', '새 판')
    out = powershell(command, **github)
    assert ('최신 판으로 맞추지 못했습니다' if touched else '있던 폴더를 최신 판으로 맞춤') in out.stdout, out.stdout + out.stderr
    assert (target / '새글.txt').read_text(encoding='utf-8') == ('학생이 고침' if touched else '새 판')
    assert (target / '.env').read_text(encoding='utf-8') == 'LLM_API_KEY=이 PC 것\n'


@pytest.mark.parametrize('kind, said', [('다른 파일', '다른 파일이 있습니다'), ('다른 저장소', '최신 판으로 맞추지 못했습니다')])
def test_실습_폴더_자리에_다른_것이_있으면_건드리지_않고_까닭을_말한다(tmp_path, github, kind, said):
    target = tmp_path / 'hyd-iot-edu'
    target.mkdir()
    (target / '메모.txt').write_text('남의 파일', encoding='utf-8')
    if kind == '다른 저장소':
        git(target, 'init', '-q', '.')
    out = powershell(STEPS + f"try {{ Initialize-PracticeFolder '{tmp_path}' '{target}' }} catch {{ '멈춤 ' + $_.Exception.Message }}", **github)
    assert '멈춤' in out.stdout and said in out.stdout, out.stdout + out.stderr
    assert (target / '메모.txt').read_text(encoding='utf-8') == '남의 파일'


@pytest.mark.parametrize('kind, bus, inside', [('Fixed', 'NVMe', True), ('Fixed', 'USB', False), ('Removable', 'USB', False)], ids=['내장', '외장 SSD', 'USB 메모리'])
def test_USB와_외장_SSD는_이_PC의_디스크로_치지_않는다(kind, bus, inside):
    fakes = f"function New-Object {{ [pscustomobject]@{{ DriveType = '{kind}'; Name = 'X:\' }} }}; function Get-Partition {{ 1 }}; function Get-Disk {{ [pscustomobject]@{{ BusType = '{bus}' }} }}; "
    assert powershell(STEPS + fakes + "Test-InternalDisk 'X:\어디'").stdout.strip() == str(inside)
