"""실습 스택이 끝까지 도는지 확인한다 — 시작 5 · 8단계와 점검(setup 의 점검.bat · 점검.command)이 이 파일 하나를 쓴다.

    python scripts/check_stack.py services [--wait 초]   # 시작 5단계: compose 의 모든 서비스가 떴는가 + 포털
    python scripts/check_stack.py ai                     # 시작 8단계: AI 워커가 .env 의 AI_MODE 로 켜졌는가 + 저장 응답(키 없음) / 강의 중계(키 있음)
    python scripts/check_stack.py all                    # 점검: 서비스 → 쿨러 사건 한 바퀴 → 강의 중계(실제로 한 번 묻기)

판정 대상은 손으로 적은 목록이 아니라 compose 가 아는 서비스 전부다(`docker compose config --services`). 계속 도는 서비스는
running + healthy(건강 확인이 없는 선택 도구는 running), 한 번 도는 준비 작업(재시작 정책 no)은 종료 코드 0 이어야 하고, 확인하는 동안
다시 시작한 서비스가 있으면 「재시작 반복」으로 실패다.
쿨러 사건 한 바퀴는 진행 중인 처리 건이 없고(cases_running), 쿨러 경보의 원인 지식이 있고 그 경보를 기본 제공 흐름이 맡을 때만 돈다(학생이 비운 지식 · 학생이 배포한 자기 흐름이면
해당 없음 — cooler_knowledge · cooler_route). 포털 버튼이 부르는 것과 같은 API 로: 설비 초기화 → (키 있는 PC: AI가 판단에 쓰는 기간만큼 설비 기록이 쌓이기를 기다림)
→ 쿨러 열화 → 경보 → 처리 건(기본 제공 흐름 c3_cooling) → AI 판단 · 제안 → 추천안을 그 승인 역할의 사람으로 승인 → 냉각 명령 → 효과 확인 →
정비 요청 → 결과 보고(정상). AI 판단 단계가 멈추면(보류 · 실패) 서버가 판정한 멈춤과 그 까닭(포털 처리 건 맨 위 알림과 같은 것)을 그대로
말한다. 끝에 쿨러를 되돌리고, 점검이 연 처리 건이 열린 채 남으면 거절 · 닫기로 정리한다(데이터는 지우지 않는다).
결과는 통과 · 실패 · 해당 없음(키 없는 PC의 강의 중계처럼 그 PC에서 하지 않는 확인)으로만 쓴다.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hyd_env  # noqa: E402
import prepare_ports  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
H = 'http://127.0.0.1'
BY = '시스템 점검'                       # 점검이 업무 기록에 남기는 행위자(점검.bat — 설치와 무관)
WHO = {'by': BY, 'user_id': None, 'roles': []}
DONE = {'DONE', 'COMPLETED'}
PASS, FAIL, NA = '통과', '실패', '해당 없음'


class CheckError(RuntimeError):
    """학생이 읽는 실패 까닭."""


class ApiError(CheckError):
    """서비스가 오류로 답했다. reason_code = 응답 detail 의 기계용 칸 code(있으면 — 예: 승인의 review_required),
    body = 응답 detail 원래 모양(구조화된 거절이면 dict — 예: 판단 실험의 근거 보류)."""
    def __init__(self, code, detail, reason_code=None, body=None):
        self.code, self.detail, self.reason_code, self.body = code, detail, reason_code, body
        super().__init__(f'응답 {code}: {detail}')


# ---------------------------------------------------------------- 바깥(명령 · HTTP)
def http(method: str, url: str, body=None, timeout: float = 15):
    data = json.dumps(body, ensure_ascii=False).encode('utf-8') if body is not None else None
    request = urllib.request.Request(url, data=data, method=method, headers={'Content-Type': 'application/json; charset=utf-8'})
    try:
        with prepare_ports.open_local(request, timeout=timeout) as response:
            return json.loads(response.read() or b'null')
    except urllib.error.HTTPError as exc:
        text, reason_code = exc.read().decode('utf-8', 'replace'), None
        try:
            text = json.loads(text).get('detail', text)
        except (ValueError, AttributeError):
            pass
        body = text
        if isinstance(text, dict):                      # 구조화된 거절 {"code": …, "reason": 학생 문장}
            reason_code, text = text.get('code'), text.get('reason') or json.dumps(text, ensure_ascii=False)
        raise ApiError(exc.code, str(text)[:300], reason_code, body) from None


def docker_exe() -> str:
    """docker 명령의 경로 — 셸과 같은 PATH 차례(prepare_ports.docker_exe)."""
    try:
        return prepare_ports.docker_exe()
    except prepare_ports.PrepareError as exc:
        raise CheckError(str(exc)) from None


def docker(*args, stdin: bytes | None = None) -> str:
    out = subprocess.run([docker_exe(), *args], input=stdin, capture_output=True, cwd=ROOT)
    if out.returncode != 0:
        raise CheckError(f'docker {" ".join(args[:3])} 실패: {out.stderr.decode("utf-8", "replace").strip()[:300]}')
    return out.stdout.decode('utf-8', 'replace')


# ---------------------------------------------------------------- 서비스
def compose_rows() -> tuple[set[str], list[dict]]:
    expected = set(docker('compose', 'config', '--services').split())
    text = docker('compose', 'ps', '-a', '--format', 'json').strip()
    ps = json.loads(text) if text.startswith('[') else [json.loads(line) for line in text.splitlines() if line.strip()]
    inspected = {}
    if ps:
        for line in docker('inspect', '--format', '{{.Id}}|{{.HostConfig.RestartPolicy.Name}}|{{.RestartCount}}', *[p['ID'] for p in ps]).splitlines():
            cid, policy, count = line.split('|')
            inspected[cid] = (policy, int(count))
    rows = []
    for p in ps:
        policy, count = next((v for cid, v in inspected.items() if cid.startswith(p['ID'])), ('', 0))
        rows.append({'service': p['Service'], 'state': p['State'], 'health': p.get('Health') or '', 'exit_code': int(p.get('ExitCode') or 0),
                     'one_shot': policy == 'no', 'restarts': count})
    return expected, rows


def classify(expected: set[str], rows: list[dict], restarts_before: dict | None = None) -> tuple[list[str], list[str]]:
    """(지금 실패한 것, 아직 기다리는 것) — 모두 비면 다 떴다. restarts_before 는 앞서 「다 떴다」고 본 순간의 재시작 수."""
    by = {r['service']: r for r in rows}
    failed, waiting = [], []
    for name in sorted(expected):
        row = by.get(name)
        if row is None:
            waiting.append(f'{name}: 아직 만들어지지 않음')
            continue
        if row['one_shot']:
            if row['state'] == 'exited' and row['exit_code'] != 0:
                failed.append(f'{name}: 준비 작업이 실패했습니다(종료 코드 {row["exit_code"]})')
            elif row['state'] != 'exited':
                waiting.append(f'{name}: 준비 작업 중')
            continue
        if restarts_before is not None and row['restarts'] > restarts_before.get(name, row['restarts']):
            failed.append(f'{name}: 확인하는 동안 다시 시작했습니다(재시작 반복)')
        elif row['state'] in ('exited', 'dead'):
            failed.append(f'{name}: 멈춤(종료 코드 {row["exit_code"]})')
        elif row['state'] == 'restarting':
            waiting.append(f'{name}: 계속 다시 시작하는 중')
        elif row['state'] != 'running' or row['health'] not in ('healthy', ''):
            waiting.append(f'{name}: {"응답 확인 실패" if row["health"] == "unhealthy" else "켜지는 중"}')
    return failed, waiting


def wait_services(wait: float, *, rows_fn=compose_rows, sleep=time.sleep, clock=time.monotonic, confirm: float = 10) -> list[str]:
    """모두 뜰 때까지 기다린다. 다 떴으면 confirm 초 뒤 한 번 더 보아 그사이 다시 시작한 서비스가 없어야 끝. 실패 목록을 돌려준다."""
    deadline = clock() + wait
    while True:
        expected, rows = rows_fn()
        failed, waiting = classify(expected, rows)
        if not failed and not waiting:
            before = {r['service']: r['restarts'] for r in rows}
            sleep(confirm)
            expected, rows = rows_fn()
            failed, waiting = classify(expected, rows, before)
            if not failed and not waiting:
                return []
        if failed or clock() >= deadline:
            return failed + waiting
        sleep(5)


def port(root: Path, default: int) -> int:
    try:
        return prepare_ports.saved_port(root, default)
    except prepare_ports.PrepareError as exc:
        raise CheckError(str(exc)) from None


def service(root: Path, name: str) -> str:
    """서비스 API 주소 — 포털의 같은 출처 길(prepare_ports.service_url). 서비스 포트는 PC 에 열지 않는다."""
    try:
        return prepare_ports.service_url(root, name)
    except prepare_ports.PrepareError as exc:
        raise CheckError(str(exc)) from None


PORTAL_PATHS = ('/', '/svc/process/healthz')   # 화면 · 포털을 거쳐 서비스로 가는 같은 출처 길(포털 nginx.conf)
DOCKER_LISTENERS = ('com.docker.', 'wslrelay', 'vpnkit', 'docker')     # Docker Desktop 이 PC 에 연 포트를 듣는 제 프로그램(이름 앞부분)


CUT, SLOW = 'cut', 'slow'                               # 포털이 답하지 않은 까닭: 연결이 끊김 · 시간 안에 답이 없음


def _portal_answer(url: str, timeout: float = 5) -> tuple[str | None, str | None]:
    """(문제 — 없으면 None, 답하지 않은 까닭 — CUT · SLOW, 답은 왔으면 None)."""
    try:
        with prepare_ports.open_local(url, timeout=timeout) as response:
            return (None if response.status == 200 else f'{response.status} 로 응답함'), None
    except urllib.error.HTTPError as exc:
        return f'{exc.code} 로 응답함', None
    except (urllib.error.URLError, OSError) as exc:
        if isinstance(exc, TimeoutError) or isinstance(getattr(exc, 'reason', None), TimeoutError):
            return f'{timeout:g}초 안에 답하지 않음', SLOW
        return f'응답하지 않음({exc})', CUT


def portal_inside() -> bool:
    """포털 컨테이너 안에서 화면과 같은 출처 길(process)이 답하는가 — 컨테이너 상태 검사와 같은 wget."""
    script = ' && '.join(f'wget -q -O /dev/null http://127.0.0.1{path}' for path in PORTAL_PATHS)
    try:
        out = subprocess.run([docker_exe(), 'compose', 'exec', '-T', 'portal', 'sh', '-c', script], capture_output=True, cwd=ROOT, timeout=60)
    except subprocess.TimeoutExpired:
        return False                                    # 1분 안에 안에서도 답하지 않았다
    return out.returncode == 0


def port_listeners(port_no: int) -> list[str]:
    """이 PC 에서 그 포트를 듣는 프로그램 「이름(PID n)」 — Docker Desktop 자신은 뺀다. Windows 는 netstat · tasklist, Mac 은 lsof."""
    found = {}
    if sys.platform == 'win32':
        for line in subprocess.run(['netstat', '-ano', '-p', 'TCP'], capture_output=True, text=True, errors='replace').stdout.splitlines() +                 subprocess.run(['netstat', '-ano', '-p', 'TCPv6'], capture_output=True, text=True, errors='replace').stdout.splitlines():
            words = line.split()
            if len(words) == 5 and words[3] == 'LISTENING' and words[1].rsplit(':', 1)[-1] == str(port_no):
                row = subprocess.run(['tasklist', '/FI', f'PID eq {words[4]}', '/FO', 'CSV', '/NH'], capture_output=True, text=True,
                                     errors='replace').stdout.strip()
                found[words[4]] = row.split('","')[0].strip('"') if row.startswith('"') else '?'
    elif sys.platform == 'darwin':
        out = subprocess.run(['lsof', '-nP', f'-iTCP:{port_no}', '-sTCP:LISTEN', '-Fpc'], capture_output=True, text=True, errors='replace').stdout
        pid = None
        for line in out.splitlines():
            if line[:1] == 'p':
                pid = line[1:]
            elif line[:1] == 'c' and pid:
                found[pid] = line[1:]
    return [f'{name}(PID {pid})' for pid, name in sorted(found.items()) if not name.lower().startswith(DOCKER_LISTENERS)]


SLOW_WAIT = 60      # 늦는 포털에 마지막으로 한 번 더 묻는 초 — 컨테이너 안을 두드리는 한도와 같다


def portal_problems(root: Path, wait: float = 30, *, inside=portal_inside, listeners=port_listeners, sleep=time.sleep,
                    clock=time.monotonic, slow_wait: float = SLOW_WAIT) -> list[str]:
    """포털 화면과, 포털을 거쳐 process 에 닿는 같은 출처 길 — 응답하지 않은 주소와 까닭. 막 다시 만든 포털이 PC 쪽 포트를 받기까지 wait 초 동안
    다시 두드린다. PC 에서 연결이 끊기면(2026-11-25 학생 PC: 컨테이너는 모두 정상인데 「Remote end closed connection without response」) 포털
    컨테이너 안에서 같은 길을 두드려, 포털 · process 의 탓인지 이 PC 에서 그 포트로 들어가는 연결(Docker Desktop)의 탓인지 가르고 할 일을 말한다.
    늦는 것은 끊긴 것이 아니다: 5초 안에 답하지 않은 길에는 slow_wait 초를 주고 한 번 더 묻는다. 답하면 정상이고, 그래도 없으면 PC 가 바쁜 것부터 말한다
    (전에는 6초 만에 답하는 포털도 끊긴 것으로 보고 Docker Desktop 을 다시 켜라고 했다 — 따르면 돌고 있던 것이 모두 꺼진다)."""
    port_no = port(root, 8088)
    deadline = clock() + wait
    while True:
        bad = {path: why for path in PORTAL_PATHS if (why := _portal_answer(f'{H}:{port_no}{path}'))[0]}
        if not bad or clock() >= deadline:
            break
        sleep(3)
    for path in [p for p, (_, cause) in bad.items() if cause == SLOW]:
        again = _portal_answer(f'{H}:{port_no}{path}', slow_wait)
        if again[0]:
            bad[path] = again
        else:
            del bad[path]
    problems = [f'포털({H}:{port_no}{path})이 {why}' for path, (why, _) in bad.items()]
    if any(cause == SLOW for _, cause in bad.values()):
        problems.append('이 PC가 바쁘면 늦을 수 있습니다 — 영상 편집 · 압축처럼 무거운 프로그램을 닫고 다시 실행하세요. 그래도 같으면 「docker compose logs portal」의 마지막 줄을 보세요.')
    if any(cause == CUT for _, cause in bad.values()):
        if inside():
            others = listeners(port_no)
            problems.append(f'포털 컨테이너 안에서는 화면과 서비스 길이 답합니다 — 이 PC에서 포트 {port_no}번으로 들어가는 연결만 끊깁니다. '
                            + (f'이 PC에서 그 포트를 다른 프로그램이 듣고 있습니다: {", ".join(others)} — 그 프로그램을 끄고 시작 파일을 다시 실행하세요.'
                               if others else 'Docker Desktop의 포트 연결이 끊긴 것입니다: 작업 표시줄의 Docker 아이콘에서 Restart로 Docker Desktop을 다시 켠 뒤 '
                                              '시작 파일을 다시 실행하세요.'))
        else:
            problems.append('포털 컨테이너 안에서도 답하지 않습니다 — 「docker compose logs portal」(서비스 길이면 「docker compose logs process」)의 마지막 줄이 까닭입니다.')
    return problems


def check_services(root: Path, wait: float, **kw) -> tuple[str, str]:
    problems = wait_services(wait, **kw)
    problems += portal_problems(root)
    if problems:
        return FAIL, ' · '.join(problems) + ' — 「docker compose ps」와 「docker compose logs <서비스>」로 원인을 보고, 고친 뒤 시작 파일을 다시 실행하세요.'
    return PASS, '모든 서비스 · 포털 응답'


# ---------------------------------------------------------------- AI 단계
def relay(call: bool = False) -> dict:
    """process 컨테이너 안에서 scripts/relay_probe.py 를 돌린다 — process 가 받은 중계 주소 · 키 그대로."""
    command = [docker_exe(), 'compose', 'exec', '-T', 'process', 'python', '-', *(['--call'] if call else [])]
    out = subprocess.run(command, input=(ROOT / 'scripts' / 'relay_probe.py').read_bytes(), capture_output=True, cwd=ROOT)
    lines = out.stdout.decode('utf-8', 'replace').strip().splitlines()
    try:
        return json.loads(lines[-1])
    except (IndexError, ValueError):            # 확인 자체가 돌지 못했다(process 가 꺼짐 등) — 실패(종료 코드 1)는 위 JSON 으로 온다
        raise CheckError(f'process 안에서 강의 중계 확인을 돌리지 못했습니다: {out.stderr.decode("utf-8", "replace").strip()[:300]}') from None


def check_ai(root: Path, *, call: bool = False, relay_fn=relay, health_fn=None) -> tuple[str, str]:
    want = hyd_env.read(root / '.env').get('AI_MODE', '')
    try:
        health = (health_fn or (lambda: http('GET', f"{service(root, 'agent-worker')}/health", timeout=5)))()
    except (CheckError, urllib.error.URLError, OSError) as exc:
        return FAIL, f'AI 워커가 응답하지 않습니다({exc}). 「docker compose logs agent-worker」로 확인하세요.'
    got = health.get('ai_mode') or ''
    if got != want:
        return FAIL, f'AI 워커가 「{want or "정해지지 않음"}」 대신 「{got or "응답 없음"}」 방식으로 켜졌습니다. 시작 파일을 다시 실행하세요.'
    if want == 'replay':
        saved = health.get('replay_recordings')         # 워커가 켜질 때 실제로 읽은 녹화 수(깨진 녹화면 워커가 켜지지 않는다)
        if not isinstance(saved, int):
            return FAIL, 'AI 워커가 준비된 AI 응답 수를 알리지 않습니다 — 새 판의 워커가 아닙니다. 시작 파일을 다시 실행하세요.'
        if not saved:
            return FAIL, 'AI 키 없이 쓸 준비된 AI 응답(it/agent-worker/replay/)이 이 판에 없습니다. README 「새 판 받기」대로 새 판을 받으세요. AI 단계가 없는 기능은 그대로 쓸 수 있습니다.'
        return NA, f'AI 키 없음 — AI 단계는 준비된 응답 {saved}개를 재생합니다(강의 중계는 부르지 않습니다).'
    try:
        out = relay_fn(call)
    except CheckError as exc:
        return FAIL, str(exc)
    return (PASS if out.get('ok') else FAIL), out.get('message') or json.dumps(out, ensure_ascii=False)


# ---------------------------------------------------------------- 쿨러 사건 한 바퀴
def rows_of(view: dict) -> dict:
    out = {}
    for w in sorted(view.get('workitems') or [], key=lambda w: (w.get('generation') or 0, str(w.get('start_date') or ''))):
        out[w['activity_id']] = w
    return out


def variables(view: dict) -> dict:
    return {v['key']: v.get('value') for v in (view.get('instance') or {}).get('variables_data') or []}


def agent_outcome(view: dict, ai_mode: str):
    """AI 판단 · 제안 단계가 어디까지 왔나: ('approval', 승인 단계) · 멈췄으면 CheckError · 아직이면 None.
    멈춤은 서버의 판정(처리 건 보기의 attention — 포털 처리 건 맨 위 「사람 조치 필요」 알림과 같은 것)을 그대로 읽고, 그 까닭(AI가 남긴
    보류 까닭 · 실패 기록)을 그대로 말한다. 점검이 까닭을 짐작하지 않는다(전에는 보류면 까닭과 상관없이 「기본 지식이 없는 것 같다」고
    했고 — 실제 AI 는 시작 직후 「관측 공백」으로 보류했다 — 실패는 서버에 없는 상태 값을 보아 7분을 기다린 뒤 「닿지 않았다」고 했다)."""
    approve = rows_of(view).get('T_approve') or {}
    if approve.get('status') == 'IN_PROGRESS':
        return 'approval', approve
    inst = view.get('instance') or {}
    if inst.get('status') != 'RUNNING':                  # 승인에 닿기 전에 끝났다 — 기다려도 오지 않는다
        last = max((w for w in view.get('workitems') or [] if w.get('end_date')), key=lambda w: str(w['end_date']), default=None)
        where = f'끝: 「{inst.get("end_label") or ENDED.get(inst.get("status"), inst.get("status"))}」'
        if last:
            where += f' · 마지막으로 끝난 단계: 「{last.get("activity_name") or last.get("activity_id")}」'
        raise CheckError(f'처리 건이 승인 단계에 닿기 전에 끝났습니다({where}) — 포털 「처리 건」에서 이 건의 결과와 기록을 확인하세요.')
    step = next((s for s in (view.get('attention') or {}).get('steps') or [] if s.get('activity') == 'T_agent'), None)
    if step is None:
        return None
    reason = ' '.join(str(step.get('reason') or '').split())
    said = f'「{reason[:300]}{"…" if len(reason) > 300 else ""}」' if reason else '없음(AI가 까닭을 남기지 않았습니다)'
    if step.get('kind') == 'deferred':
        raise CheckError(f'AI가 판단을 보류했습니다. AI가 남긴 까닭: {said} — 까닭에 적힌 것을 확인하거나 고친 뒤 다시 점검하세요.')
    # 까닭이 기록돼 있으면 그 까닭이 할 일을 말한다(지식 없음 · 값 못 받음 · 준비된 판단과 지금 계산이 다름 …) — 점검이 짐작한 안내를 덧붙이지
    # 않는다(2026-11-22: 지식을 비운 PC에서 「새 판을 받았는지 확인하라」가 붙었다). 실행 방식의 길은 까닭이 기록되지 않았을 때만 준다
    hint = ('까닭에 적힌 대로 고친 뒤 다시 점검하세요' if reason
            else 'README 「새 판 받기」대로 준비된 AI 응답이 든 새 판을 받았는지 확인하세요' if ai_mode == 'replay'
            else '.env의 LLM_API_KEY와 인터넷 연결을 확인하세요(점검 끝의 「강의 중계」 줄에 까닭이 나옵니다)')
    raise CheckError(f'AI 판단 단계가 멈췄습니다({step.get("label") or step.get("kind")}). 기록된 까닭: {said} — {hint}.')


ENDED = {'COMPLETED': '끝남', 'CANCELLED': '취소'}     # 끝 이름(end_label)이 없는 처리 건의 상태를 학생 말로
ASSET, PATTERN = 'HYD-01', 'COOLER_DEGRADATION'     # 점검이 넣는 결함(쿨러 열화)의 설비 · 이상 패턴
RECORD_SPARE = 30                                   # 설비 기록 기다리기: AI가 판단에 쓰는 가장 긴 기간에 더해 기다리는 초


def record_gaps(agent: str) -> list[dict]:
    """AI가 쿨러 열화를 판단할 때 읽는 근거 가운데, 그 근거의 기간(지식의 windowSeconds)만큼 설비 기록이 아직 쌓이지 않은 것.
    판단 실험(에이전트 서비스 POST /api/agent/decide — 처리 건의 AI 판단과 같은 지식 · 같은 근거 계산 · 같은 관측 범위 판정, 읽기만)에
    묻는다. 판단이 잴 수 없다고 답하면(지식 없음 · 시계열 DB 못 읽음 등) 그 응답 그대로 ApiError."""
    try:
        answer = http('POST', f'{agent}/api/agent/decide', {'asset': ASSET, 'pattern': PATTERN}, timeout=60)
    except ApiError as exc:
        if exc.code != 409 or not isinstance(exc.body, dict):  # 409 = 근거가 덜 모여 판단을 보류함(그 근거 목록이 함께 온다)
            raise
        answer = exc.body
    return [e for c in answer.get('causes') or [] for e in c.get('evidence') or [] if e.get('reason') == 'OBSERVATION_GAP']


def wait_for_record(agent: str, say=print, sleep=time.sleep, clock=time.monotonic, every: float = 5, spare: float = RECORD_SPARE) -> None:
    """키 있는 PC: 결함을 넣기 전에 AI가 판단에 쓰는 기간만큼 설비 기록이 쌓이기를 기다린다. 시작 직후에는 그 기간의 앞부분에 기록이
    없어 실제 AI 가 「관측 공백」으로 판단을 보류한다(2026-11-17 실측 — 기록은 수집 중계가 켜진 뒤부터 쌓인다). 기다리는 한도는 비어 있는
    근거의 가장 긴 기간 + spare 초 — 그래도 비면 기록이 중간에 끊기는 것이라 실패다. 미리 잴 수 없으면 그 까닭을 알리고 그대로 간다
    (AI 판단이 같은 까닭을 만나면 쿨러 사건 줄이 그 까닭을 말한다)."""
    try:
        gaps = record_gaps(agent)
    except (ApiError, urllib.error.URLError, OSError) as exc:
        say(f'      AI가 판단에 쓰는 설비 기록을 미리 재지 못했습니다({exc}) — 기다리지 않고 결함을 넣습니다.')
        return
    if not gaps:
        return
    window = max(float(e['coverage']['window_s']) for e in gaps)
    say(f'      AI가 판단에 쓰는 설비 기록(최근 {window:g}초)이 아직 다 쌓이지 않아, 결함을 넣기 전에 최대 {window + spare:g}초 기다립니다.')
    started = clock()
    while gaps and clock() - started < window + spare:
        sleep(every)
        gaps = record_gaps(agent)
    if gaps:
        holes = ' · '.join(f'{e.get("name") or e["id"]}({ASSET} {e["coverage"]["tag"]} 최근 {float(e["coverage"]["window_s"]):g}초 가운데 '
                           f'{float(e["coverage"]["max_gap_s"]):g}초 동안 값 없음)' for e in gaps)
        raise CheckError(f'결함을 넣기 전에 AI가 판단에 쓰는 설비 기록을 {clock() - started:.0f}초 기다렸지만 아직 빈 곳이 있습니다: {holes} — '
                         '설비 값이 기록되는 길이 중간에 끊기는 것 같습니다. 「docker compose ps」로 멈추거나 다시 시작하는 서비스가 없는지 보고 시작 파일을 다시 실행하세요.')


def pick_approval(decision: dict, people: list[dict]) -> tuple[str, str, str]:
    """추천안(option) · 그 승인 역할 · 그 역할을 가진 사람(이 PC의 담당자) — 포털에서 [승인]을 누르는 것과 같다."""
    option = next((o for o in decision.get('options') or [] if o.get('id') == decision.get('recommended')), None)
    if option is None:
        raise CheckError('AI 판단에 추천안이 없습니다 — 포털 「처리 건」에서 판단 · 제안 단계의 기록을 확인하세요.')
    role = (option.get('approver') or {}).get('id')
    person = next((p['id'] for p in people if role in (p.get('roles') or [])), None)
    if not role or not person:
        raise CheckError(f'추천안의 승인 역할({role or "없음"})을 가진 사람이 업무 DB에 없습니다 — 시작 파일을 다시 실행하세요.')
    return option['id'], role, person


def flow_result(view: dict) -> tuple[bool, str]:
    rows = rows_of(view)
    status = lambda a: (rows.get(a) or {}).get('status')
    if all(status(a) in DONE for a in ('T_cmd', 'T_reobs', 'T_wo', 'R_ok')):
        ref = (variables(view).get('work_order') or {}).get('ref') if isinstance(variables(view).get('work_order'), dict) else None
        return True, f'승인 → 냉각 명령 → 효과 확인(정상) → 정비 요청{f" {ref}" if ref else ""} → 결과 보고(정상)'
    if all(status(a) in DONE for a in ('T_wo_only', 'T_fix', 'T_reobs_wo', 'R_wo_only')):   # 작업지시만인 카드(흐름 A 승인 뒤 갈래 — chosen_skill_kind)
        ref = (variables(view).get('work_order') or {}).get('ref') if isinstance(variables(view).get('work_order'), dict) else None
        return True, f'승인 → 정비 요청{f" {ref}" if ref else ""}(설비 명령 없는 조치) → 정비 수행 → 효과 확인(정상) → 결과 보고(정상)'
    if status('R_kind') in DONE:
        return False, '승인한 조치 후보에 설비 명령도 정비 요청도 없어 냉각 흐름이 실행하지 않았습니다(결과 보고: 실행하지 않음) — 다시 판단해 다른 조치 후보를 고르세요.'
    if status('R_fail') in DONE:
        how = '정비 뒤' if status('T_reobs_wo') in DONE else '냉각 명령 뒤'
        return False, f'승인한 조치({how})의 효과 확인에서 유온이 기준까지 내려가지 않았습니다(결과 보고: 미달) — 포털 「처리 건」에서 효과 확인 기록을 확인하세요.'
    steps = ' · '.join(f'{a} {status(a) or "-"}' for a in ('T_approve', 'T_cmd', 'T_reobs', 'T_wo', 'R_ok'))
    return False, f'처리 건이 정상 결과 보고에 닿지 않았습니다({view["instance"]["status"]}: {steps}) — 포털 「처리 건」에서 멈춘 단계를 확인하세요.'


class Timeout(CheckError):
    """기다린 시간 안에 원하는 상태가 오지 않았다 — 그동안 마지막으로 본 오류가 있으면 그 글을 붙인다."""


def wait_for(seconds: float, probe, what: str, sleep=time.sleep, clock=time.monotonic, every: float = 3):
    """probe() 가 None 이 아닌 값을 낼 때까지 기다린다. 서비스가 잠깐 답하지 않는 것(HTTP 오류 · 연결 오류)은 다시 묻고, 시간이 다 되면
    what 에 마지막 오류를 붙여 Timeout 을 낸다. 응답 모양이 다른 것(KeyError · TypeError — 코드 결함)은 잡지 않는다."""
    deadline, last = clock() + seconds, None
    while True:
        try:
            value = probe()
        except (ApiError, urllib.error.URLError, OSError) as exc:
            value, last = None, exc
        if value is not None:
            return value
        if clock() >= deadline:
            raise Timeout(what + (f' — 마지막으로 본 오류: {last}' if last else ''))
        sleep(every)


REVIEW_REQUIRED = 'review_required'             # process 가 「지금 조건으로 새 카드 검토(미리 보기 다시)」를 요구하는 거절 코드


def approve(process: str, task_id: str, body: dict) -> None:
    """포털의 [승인]과 같다: 고르기 → 예측이 낡았다는 거절(코드 review_required)이면 [미리 보기]로 지금 조건을 다시 보고 그 검토로 다시 고른다."""
    try:
        http('POST', f'{process}/api/todolist/{task_id}/select', body, timeout=60)
    except ApiError as exc:
        if exc.reason_code != REVIEW_REQUIRED:
            raise CheckError(f'추천안의 승인을 서버가 받지 않았습니다: {exc.detail}') from None
        review = http('POST', f'{process}/api/todolist/{task_id}/decision-preview',
                      {'decision': body['decision'], 'option': body['option'], 'parameters': {}}, timeout=60)
        http('POST', f'{process}/api/todolist/{task_id}/select', dict(body, review_id=review['id']), timeout=60)


def cooler_phase(state: dict) -> str:
    """감지기 상태의 HYD-01 쿨러 성능 저하 패턴 단계(IDLE · RAISED …) — 설비마다 패턴이 여럿이라 패턴별 칸(patterns)을 본다."""
    return state['patterns'][PATTERN]['phase']


def cooler_knowledge(agent: str) -> tuple[str, str] | None:
    """한 바퀴는 쿨러 경보의 원인 지식(문서에서 적재한 지식)이 있어야 AI 판단까지 간다. 결함을 넣어 처리 건을 열기 전에 서버의 판정(판단이 쓰는
    것과 같은 질의 — agent /api/ontology/patterns 의 judgeable · reason)을 읽는다 → 돌릴 수 있으면 None, 아니면 (결과, 까닭).
    학생이 쿨러 문서를 비웠으면 시스템 결함이 아니라 지금 지식의 상태라 「해당 없음」이고, 바탕 지식(kg-seed)의 감시 패턴이 없으면 실패다."""
    try:
        meta = next((p for p in http('GET', f'{agent}/api/ontology/patterns') if p.get('code') == PATTERN), None)
    except (CheckError, urllib.error.URLError, OSError) as exc:
        return FAIL, f'AI 판단 서비스에서 이상 패턴 목록을 읽지 못했습니다 — {exc}'
    if meta is None:
        return FAIL, f'지식 지도에 이상 패턴 {PATTERN}이 없습니다 — 시작 파일을 다시 실행해 바탕 지식을 넣으세요'
    if not meta.get('judgeable'):
        return NA, f"한 바퀴를 돌리지 않았습니다 — {meta.get('reason')}"
    return None


def cases_running(process: str) -> tuple[str, str] | None:
    """진행 중인 처리 건이 있으면 한 바퀴를 돌리지 않는다 — 점검은 시작과 끝에 설비 세 대의 고장 · 팬 · 부하를 처음 값으로 되돌려, 실습하던 처리 건의
    결과가 달라진다. → 없으면 None, 있으면 (해당 없음, 까닭), 못 읽으면 실패."""
    try:
        # kind=case: 질문하기 · 문서 추출처럼 다른 화면이 여는 시스템 작업은 서버가 뺀다(설비를 건드려도 달라지지 않는다). 무엇이 시스템 작업인지는 업무 DB 한 곳이 안다
        page = http('GET', f'{process}/api/instances?page=true&kind=case&status=RUNNING&limit=3')
        rows, running = page['instances'], int((page['counts'].get('case') or {}).get('RUNNING') or 0)
    except (CheckError, urllib.error.URLError, OSError) as exc:
        return FAIL, f'진행 중인 처리 건을 읽지 못했습니다 — {exc}'
    names = [str(r.get('proc_inst_name') or r.get('proc_inst_id')) for r in rows]
    if not running:
        return None
    return NA, (f"한 바퀴를 돌리지 않았습니다 — 진행 중인 처리 건이 {running}건 있습니다({', '.join(names)}{' 등' if running > len(names) else ''}). 한 바퀴는 설비 세 대를 "
                '처음 상태로 되돌리므로, 실습하던 결과가 달라지지 않게 서비스 응답만 확인했습니다. 처리 건을 끝낸 뒤 다시 점검하세요')


COURSE_FLOW = 'c3_cooling'                          # 점검 한 바퀴가 아는 흐름: 기본 제공 흐름 「냉각 긴급 대응」(단계 이름 T_approve · T_cmd … — flow_result)


def cooler_route(process: str) -> tuple[str, str] | None:
    """쿨러 경보를 지금 어느 흐름이 여는가(경보 경로표 — process GET /api/flows/deployments, 포털 「흐름 배포」 표와 같은 것)를 결함을 넣기 전에
    읽는다 → 기본 제공 흐름이면 None(돌린다), 아니면 (결과, 까닭). 학생이 배포한 자기 흐름이 쿨러 경보를 맡았으면 그 흐름의 단계 · 승인은 학생의
    것이라 점검이 대신 승인하지 않는다 — 시스템 결함이 아니라 「해당 없음」이다(전에는 처리 건을 연 뒤 「시작 파일을 다시 실행하면 수업 흐름을
    배포합니다」로 실패했는데, 시작은 같은 내용의 기본 제공 흐름을 다시 배포하지 않아 점검이 계속 실패했다). 기준 흐름이 맡았으면 기본 제공 흐름이
    배포되지 않은 것이라 시작 6단계가 다시 배포한다."""
    try:
        table = http('GET', f'{process}/api/flows/deployments')
    except (CheckError, urllib.error.URLError, OSError) as exc:
        return FAIL, f'처리 엔진에서 경보 경로표를 읽지 못했습니다 — {exc}'
    row = next((r for r in table.get('routes') or [] if r.get('pattern') == PATTERN), None)
    if row is None:
        return FAIL, f'경보 경로표에 쿨러 경보({PATTERN})를 여는 흐름이 없습니다 — 시작 파일을 다시 실행하세요'
    name = f"{row.get('source')} 「{row.get('name') or row.get('definition')}」"
    if row.get('definition') == COURSE_FLOW and row.get('class_flow'):
        return None
    if not row.get('class_flow') and row.get('source') == '내가 배포한 흐름':
        return NA, (f'한 바퀴를 돌리지 않았습니다 — 쿨러 경보를 여는 흐름이 지금 {name}입니다. 그 흐름의 단계와 승인은 점검이 대신하지 않습니다 — '
                    '포털 「처리 건」에서 그 흐름으로 직접 돌려 확인하세요')
    if not row.get('class_flow'):                     # 기준 흐름 — 기본 제공 흐름이 배포되어 있지 않다(시작 6단계가 다시 배포한다)
        return FAIL, f'쿨러 경보를 여는 흐름이 기본 제공 흐름이 아니라 {name}입니다 — 시작 파일을 다시 실행하면 기본 제공 흐름을 배포합니다'
    return FAIL, f'쿨러 경보를 여는 흐름이 {name}입니다 — 점검 한 바퀴는 기본 제공 흐름 「냉각 긴급 대응」의 단계로만 돕니다'


def cooler_round(root: Path, record) -> None:
    process, plant, detector, agent = (service(root, s) for s in ('process', 'plant-sim', 'detector', 'agent'))
    ai_mode = hyd_env.read(root / '.env').get('AI_MODE', '')
    hyd01 = lambda: http('GET', f'{detector}/api/detector/state')['assets'][ASSET]
    view = lambda pid: http('GET', f'{process}/api/instances/{pid}')
    pid = None
    approval = None
    blocked = cases_running(process) or cooler_knowledge(agent) or cooler_route(process)
    if blocked:
        record('쿨러 사건', *blocked)
        return
    try:
        http('POST', f'{plant}/api/reset', {})
        wait_for(120, lambda: (lambda s: s if cooler_phase(s) != 'RAISED' else None)(hyd01()),
                 'HYD-01 경보가 2분이 지나도 풀리지 않습니다. 포털에서 열린 처리 건을 먼저 끝내세요.')
        if ai_mode == 'live':                            # 재생은 준비된 응답이라 지금 기록을 읽지 않는다
            wait_for_record(agent)
        before = {i['proc_inst_id'] for i in http('GET', f'{process}/api/instances?limit=20')}
        http('POST', f'{process}/api/scenario/A/degrade', WHO)
        raised = wait_for(240, lambda: (lambda s: s if cooler_phase(s) == 'RAISED' else None)(hyd01()),
                          '쿨러 열화를 넣었지만 4분 안에 경보가 나지 않았습니다(감지 서비스 확인).', every=5)
        record('경보', PASS, f'유온 {raised.get("ts1")} ℃ · 냉각 효율 {raised.get("ce")} %')
        found = wait_for(60, lambda: next((i for i in http('GET', f'{process}/api/instances?limit=20') if i['proc_inst_id'] not in before), None),
                         '경보가 났지만 1분 안에 처리 건이 열리지 않았습니다(처리 엔진 확인).')
        pid = found['proc_inst_id']
        if found.get('proc_def_id') != COURSE_FLOW:            # 경로표는 기본 제공 흐름이라고 했는데 다른 흐름으로 열렸다 — 처리 엔진이 표와 다르게 고른 것
            raise CheckError(f'경보 경로표는 쿨러 경보를 기본 제공 흐름이 맡는다고 하는데 처리 건이 {found.get("proc_def_id")} 로 열렸습니다 — '
                             '포털 「흐름 배포」 표와 「처리 건」을 확인하세요.')
        record('처리 건 열림', PASS, f'{pid} (기본 제공 흐름 냉각 긴급 대응)')
        outcome = wait_for(420, lambda: agent_outcome(view(pid), ai_mode),
                           '처리 건이 7분 안에 AI 판단 결과(승인 대기)에 닿지 않았습니다 — 포털 「처리 건」에서 판단 · 제안 단계를 확인하세요.', every=5)
        task = outcome[1]
        decision_id = variables(view(pid)).get('decision_id')
        decision = http('GET', f'{process}/api/decisions/{decision_id}')
        option, role, person = pick_approval(decision, http('GET', f'{process}/api/inbox/users'))
        approval = (task['id'], decision_id, role, person)
        chosen = next((o.get('name') for o in decision.get('options') or [] if o.get('id') == option), None)
        record('AI 판단 · 제안', PASS, f'추천안 「{chosen or option}」 — 승인 대기')
        approve(process, task['id'], {'decision': decision_id, 'option': option, 'by': person, 'role': role, 'reason': f'{BY} — 추천안 승인'})
        approval = None
        try:
            end = wait_for(300, lambda: (lambda v: v if v['instance']['status'] != 'RUNNING' else None)(view(pid)), '승인 뒤 5분 안에 끝나지 않음', every=3)
        except Timeout:
            end = view(pid)                              # 끝나지 않은 처리 건 — 아래 판정이 멈춘 단계를 보인다
        ok, detail = flow_result(end)
        record('승인 뒤 실행', PASS if ok else FAIL, detail)
    except (CheckError, urllib.error.URLError, OSError) as exc:
        record('쿨러 사건', FAIL, str(exc))
    finally:
        cleanup(process, plant, pid, approval, view, record)


def cleanup(process, plant, pid, approval, view, record) -> None:
    """쿨러를 되돌리고, 점검이 연 처리 건이 열린 채면 닫는다(승인 대기 = 거절, 멈춘 단계 = 닫기). 멈춘 단계는 서버의 판정(attention 에서
    할 수 있는 일에 닫기가 있는 단계 — 보류 · 실행 실패 · 실행 취소 · 한도 넘은 재시도)을 그대로 쓴다(전에는 PENDING 만 보아 실패 · 취소한
    AI 단계가 열린 채 남아 「점검 정리 실패」가 한 줄 더 나왔다)."""
    problems = []
    for url, body in ((f'{process}/api/scenario/A/restore', WHO),):
        try:
            http('POST', url, body)
        except (CheckError, urllib.error.URLError, OSError) as exc:
            problems.append(f'쿨러 되돌리기 실패({exc})')
    if pid:
        try:
            current = view(pid)
            if current['instance']['status'] == 'RUNNING':
                rows = rows_of(current)
                if approval and (rows.get('T_approve') or {}).get('status') == 'IN_PROGRESS':
                    task_id, decision_id, role, person = approval
                    http('POST', f'{process}/api/todolist/{task_id}/reject-card',
                         {'decision': decision_id, 'by': person, 'role': role, 'reason': f'{BY}이 연 처리 건 정리'})
                stuck = [s['workitem'] for s in (current.get('attention') or {}).get('steps') or [] if 'close' in (s.get('actions') or [])]
                if stuck:
                    # 닫기는 사람 사용자만 할 수 있다(서버가 점검 이름 같은 글은 거절한다) — 승인 때와 같이 업무 DB 의 사람으로 닫는다
                    closer = approval[3] if approval else next(
                        (p['id'] for p in http('GET', f'{process}/api/inbox/users') if str(p.get('id') or '').startswith('user:')), None)
                    if not closer:
                        raise CheckError('닫을 사람 사용자가 업무 DB에 없습니다')
                    for workitem in stuck:
                        http('POST', f'{process}/api/todolist/{workitem}/close', {'by': closer, 'reason': f'{BY}이 연 처리 건 정리'})
                wait_for(180, lambda: (lambda v: v['instance']['status'] if v['instance']['status'] != 'RUNNING' else None)(view(pid)),
                         f'점검이 연 처리 건 {pid} 이 아직 열려 있습니다 — 포털 「처리 건」에서 닫으세요', every=5)
        except (CheckError, urllib.error.URLError, OSError, KeyError) as exc:
            problems.append(f'처리 건 {pid} 정리 실패({exc})')
    try:
        http('POST', f'{plant}/api/reset', {})
    except (CheckError, urllib.error.URLError, OSError) as exc:
        problems.append(f'설비 초기화 실패({exc})')
    record('점검 정리', FAIL if problems else PASS, ' · '.join(problems) or '쿨러 · 설비를 되돌리고 점검이 연 처리 건을 닫았습니다')


# ---------------------------------------------------------------- 실행
def show(results: list[tuple[str, str, str]]) -> int:
    width = max(len(r[0]) for r in results)
    print('\n== 결과')
    for name, outcome, note in results:
        print(f'{name.ljust(width)}  {outcome:<5}  {note}')
    bad = [r for r in results if r[1] == FAIL]
    print(f'\n실패 {len(bad)}건. 위 실패 줄의 내용을 보고 고친 뒤 다시 점검하세요.' if bad else '\n모두 통과했습니다(「해당 없음」은 이 PC에서 하지 않는 확인입니다).')
    return 1 if bad else 0


def main(argv: list[str], root: Path = ROOT) -> int:
    args = argv[1:]
    try:
        if args[:1] == ['services'] and len(args) in (1, 3) and (len(args) == 1 or (args[1] == '--wait' and args[2].isdigit())):
            outcome, note = check_services(root, float(args[2]) if len(args) == 3 else 180)
            print(f'{outcome}: {note}')
            return 0 if outcome == PASS else 1
        if args == ['ai']:
            outcome, note = check_ai(root)
            print(f'{outcome}: {note}')
            return 1 if outcome == FAIL else 0
        if args == ['all']:
            results: list[tuple[str, str, str]] = []
            record = lambda name, outcome, note: results.append((name, outcome, note))
            print('\n== 시스템 점검 (키 없는 PC 실측 약 2분 · 키 있는 PC는 AI 판단이 실제로 돌고, 시작 직후면 AI가 판단에 쓰는 설비 기록이 '
                  '쌓이기를 먼저 기다려 더 걸린다)\n[1/3] 서비스 응답')
            outcome, note = check_services(root, 60)
            record('서비스 · 포털', outcome, note)
            if outcome == PASS:
                print(f'[2/3] 쿨러 사건 한 바퀴 — 가상 설비 세 대를 처음 상태로 되돌린 뒤 확인합니다(진행 중인 처리 건이 있으면 하지 않습니다)\n      (기다리는 한도: 키 있는 PC의 설비 기록 — AI가 판단에 쓰는 기간 + {RECORD_SPARE}초 · 경보 4분 · '
                      '처리 건 1분 · AI 판단 7분 · 승인 뒤 실행 5분)')
                cooler_round(root, record)
            print('[3/3] 강의 중계')
            record('강의 중계', *check_ai(root, call=True))
            return show(results)
    except (CheckError, hyd_env.EnvFileError) as exc:
        print(f'{FAIL}: {exc}', file=sys.stderr)
        return 1
    print('사용: check_stack.py services [--wait 초] | ai | all', file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
