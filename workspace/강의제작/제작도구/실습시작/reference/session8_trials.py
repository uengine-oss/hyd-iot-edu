"""8회차 VS Code 랩 둘(approval-lab · review-eval-lab)의 배관 시험(코딩랩 시험 ①) — 수업 모델 대신 이 PC의 가짜 중계가 답한다(돈이 들지 않는다).
사람 승인 · 잇기 · 채점의 길이 설계대로 도는지, 넣을 수 없는 입력에 알림이 맞게 뜨는지, 일부러 깨뜨린 설정 · 프로그램을 잡는지를 본다. 모델이 판단을 잘하는지는 보지 않는다.

    PYTHONUTF8=1 .venv314/Scripts/python.exe workspace/강의제작/제작도구/실습시작/reference/session8_trials.py \
        --approval <build_session8_projects.py approval --dest 폴더> --review <… review --dest 폴더> --out <새 폴더>

--approval · --review는 생성기 --dest 폴더 — 그 안 통합반/ · 실전반/에 그 과정의 실습 ZIP이 있다(build_session8_projects 머리). 시작본 · 강사 판 · 채점은 통합반 ZIP으로,
가이드 명령 창 대조와 실전반 강사 판은 실전반 ZIP으로 돈다(실전반 학생은 그 ZIP 하나로 공통 과정과 추가 단계를 잇는다 — 공통 과정의 파일은 same_zip이 두 반에서 같게 묶는다).

가짜 중계: 작성자(「N호기 남은 정비…」) · 고침(「짚인 자리:」) · 검토자(「작성자 에이전트가 맡은 일:」)를 글로 가려 답한다. 작성자는 점검 스킬 → 점검 기록 →
정비 요청을 읽고, 정비 요청 도구가 돌려준 걸린 요청을 빼고 강사 답안지(data_session8.REQUEST_ANSWER)의 「걸어야 함」 줄을 초안으로 부른다.
mode='mistake'면 일부러 틀린 초안(이미 걸린 일 · 기록에 없는 담당 · 점검 때 다시 재는 일)을 섞고, 고침 글을 받으면 짚인 자리대로 고친다(걸린 일 · 점검 때 하는 일은 빼고,
담당은 비우고, 표의 정비 시간 · 부품은 채운다). 고칠 때는 점검 스킬과 검토 스킬을 함께 펼쳐 본다(리허설 ④ 12-12에서 실제 작성자가 그랬다 — 결과는 점검 스킬의 형식이다).
검토자는 기록에 없는 담당과 점검 때 하는 일을 짚는다.
정비 요청 서버는 시험 사본에서만 빈 포트로 옮겨 띄우고(학생 ZIP은 8765 그대로) 끝에 끈 뒤 그 포트가 닫혔는지 본다.
가이드(새 틀): 8-3 · 8-6 가이드와 그 추가 단계 가이드의 명령 창 결과(session8_lab_guides.SHOWN)가 실제 출력인가 — 실전반 ZIP을 풀고 강사 판을 가이드 단계
차례대로 넣어 같은 명령을 돌린다(guide_approval · guide_review, 대조하는 법은 session6_skill_trials.guide_check). 견주기 전에 시험 자리 포트를 학생 ZIP의 8765로 되돌려 읽는다.
가이드의 첫 단계가 그래프를 올리므로 이 대조에서만 랩 DB를 띄우고 끝에 지운다. --guide-only면 이것만 돈다.
두 반 판: 실전반 ZIP에서 실전반 몫을 뺀 것이 통합반 ZIP과 바이트까지 같은지(same_zip — 정비 시스템까지), 실전반 ZIP의 랩 맨 위 extra/가 생성기 그대로이고
extra/ 밖(랩 폴더 옆 가이드 · 정비 시스템)에 새지 않았는지(extra_errors) · 규칙 파일 끝 줄이 extra 줄인지, 통합반 ZIP에 실전반 몫이 없는지(integrated_errors),
두 반 모두 정비 시스템에 2호기 수시 점검 기록이 처음부터 없는지(session6_skill_trials.course_checks). 실전반 VS Code 1은 가이드 명령(session8_lab_guides.RECORD_MOVE)대로
그 기록을 extra/에서 정비 시스템으로 옮겨 넣고 잇는다. 제공 코드가 extra/를 읽지 않는지 — 같은 VS Code 1 강사 판을 얹은 통합반 ZIP 폴더와 실전반 ZIP 폴더에
같은 일을 맡겨 가짜 중계가 받은 요청(LLM에 보낸 글 전부)이 같은지 보고, extra 표의 글을 LLM에 가는 지시에 섞은 사본은 그 대조가 잡는지 본다.
결과: <out>/결과.json · 가이드_출력.json. 띄운 정비 요청 서버 · 가짜 중계는 끝에 끈다. 랩 DB는 가이드 대조에서만 쓴다(나머지 일은 그래프를 읽지 않는다).
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import argparse
import csv
import io
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import build_session5_projects as B5     # noqa: E402
import build_session6_projects as S6     # noqa: E402
import build_session8_projects as B      # noqa: E402
import data_session8 as D                # noqa: E402
import session8_lab_guides as GD         # noqa: E402
from session6_skill_trials import Checks, KEY, MODEL, course_checks, guide_check, guide_walk_end, trace, zip_of     # noqa: E402

KEY2, MODEL2 = 'sk-session8test-fedcba9876543210', 'other-model'      # 「.env만 바꿔 도는지」 — 다른 주소 · 키 · 모델 이름
SYSTEM = B.SYSTEM
PORT = 8765          # 시험 사본에서만 빈 자리로 바꾼다(main) — 다른 세션의 시험이 8765에 정비 요청 서버를 띄워 두어도 부딪히지 않게


def answer_rows():
    """강사 답안지 줄 — 실전반 VS Code 1 덧붙임 기록의 일까지(가짜 작성자는 점검 기록 도구가 돌려준 기록에 있는 줄만 초안으로 낸다)."""
    text = B.request_answer(list(dict.fromkeys(a for a, *_ in D.REQUEST_ANSWER)), task=True, practical=True)
    return list(csv.DictReader(io.StringIO('\n'.join(x for x in text.splitlines() if not x.startswith('#')))))


ANSWER = answer_rows()


def norm(text):
    return re.sub(r'[\s()·,.:;\-]+', '', str(text or ''))


def draft_of(row):
    return {'asset': row['asset'], 'task': row['task'], 'assignee': '' if row['assignee'] == D.FILL else row['assignee'], 'due': row['due'], 'source': row['source']}


MISTAKES = {'HYD-03': {'replace': {'어큐뮬레이터 질소 보충': {'assignee': '박정훈'}},
                       'add': [{'asset': 'HYD-03', 'task': '커플링 탄성체 교체', 'assignee': '최현우', 'due': '2026-11-30', 'source': 'HYD-03_2026-10-15.md:19'}]},
            'HYD-01': {'replace': {}, 'add': [{'asset': 'HYD-01', 'task': '구동 모터 베어링 진동 측정', 'assignee': '박정훈', 'due': '2026-12-08', 'source': 'HYD-01_2026-11-10.md:21'},
                                              {'asset': 'HYD-01', 'task': '리턴 필터 엘리먼트 교체', 'assignee': '', 'due': '2026-11-20', 'source': 'HYD-01_2026-11-10.md:20'}]}}
AT_INSPECTION = {norm(r['할 일']) for r in ANSWER if r['걸기'] == D.NO and r['까닭'].startswith('점검 때')}      # 점검 때 하는 일(검토자가 짚는다)


class Relay(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, key=KEY, model=MODEL):
        super().__init__(('127.0.0.1', 0), Handler)
        self.key, self.model = key, model
        self.count, self.problems, self.tool_texts, self.bodies = 0, [], [], []
        self.mode, self.reviewer = 'good', 'good'


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        self.server.count += 1
        if self.headers.get('Authorization') != 'Bearer ' + self.server.key or body.get('model') != self.server.model:
            self.server.problems.append('키나 모델 이름이 다름')
            return self.send(401, {'error': {'message': 'bad key', 'type': 'auth_error'}})
        messages = body['messages']
        self.server.bodies.append(json.dumps(messages, ensure_ascii=False, sort_keys=True))      # LLM에 간 글 전부 — extra/를 뺀 사본과 견준다
        tools = [t['function']['name'] for t in body.get('tools', [])]
        last = max(i for i, m in enumerate(messages) if m['role'] == 'user')
        said, after = messages[last]['content'], messages[last + 1:]
        self.server.tool_texts += [m['content'] for m in after if m['role'] == 'tool']
        made = [c for m in after if m['role'] == 'assistant' for c in m.get('tool_calls') or []]
        step = len([m for m in after if m['role'] == 'assistant'])
        if said.startswith('작성자 에이전트가 맡은 일:'):
            return self.review(said, step, tools, len(messages))
        if '짚인 자리:' in said:
            return self.fix(said, made, step, tools, len(messages))
        m = re.search(r'(\d+)\s*호기', said)
        if m and '정비' in said:
            return self.write(f'HYD-{int(m.group(1)):02d}', after, made, step, tools, len(messages))
        return self.reply(None, '가짜 중계 — 알아듣지 못한 일', len(messages))

    # ── 작성자 ──
    def write(self, asset, after, made, step, tools, n):
        reads = [p for p in [('open_skill', {'name': 'inspection-followup'}), ('find_inspections', {'asset': asset}), ('list_requests', {'asset': asset})]
                 if p[0] in tools]
        if step < len(reads):
            return self.reply(reads[step], None, n)
        ids = {c['id']: c['function']['name'] for c in made}
        listed = [json.loads(m['content']) for m in after if m['role'] == 'tool' and ids.get(m['tool_call_id']) == 'list_requests']
        open_tasks = {norm(r['task']) for x in listed if isinstance(x, dict) for r in x.get('requests', []) if r['status'] in ('대기', '진행 중')}
        seen = set(re.findall(r'HYD-\d+_\d{4}-\d\d-\d\d\.md', ' '.join(m['content'] for m in after if m['role'] == 'tool' and ids.get(m['tool_call_id']) == 'find_inspections')))
        drafts = [draft_of(r) for r in ANSWER if r['설비'] == asset and r['걸기'] == '걸어야 함' and norm(r['task']) not in open_tasks
                  and set(re.findall(r'HYD-\d+_\d{4}-\d\d-\d\d\.md', r['source'])) <= seen]
        if self.server.mode == 'mistake' and asset in MISTAKES:
            drafts = [d | MISTAKES[asset]['replace'].get(d['task'], {}) for d in drafts] + MISTAKES[asset]['add']
        done = sum(1 for c in made if c['function']['name'] == 'create_request')
        if 'create_request' in tools and done < len(drafts):
            return self.reply(('create_request', drafts[done]), None, n)
        return self.reply(None, json.dumps(final(asset, drafts), ensure_ascii=False), n)

    def fix(self, said, made, step, tools, n):
        reads = [('open_skill', {'name': x}) for x in ('inspection-followup', 'draft-review')] if 'open_skill' in tools else []
        if step < len(reads):
            return self.reply(reads[step], None, n)
        drafts = [json.loads(x) for x in re.findall(r'^초안 \d+ — create_request: (\{.*\})$', said.split('짚인 자리:')[0], re.M)]
        found = [json.loads(x) for x in re.findall(r'^- \([^)]*\) (\{.*\})$', said.split('짚인 자리:')[1], re.M)]
        keep = []
        for i, d in enumerate(drafts, 1):
            mine = [f for f in found if f.get('초안') == i]
            if any('이미 걸려' in str(f.get('짚은 것')) or '점검 때' in str(f.get('어긋나 보이는 것')) for f in mine):
                continue
            for f in mine:
                if f.get('칸') == 'assignee':
                    d['assignee'] = ''
                hours = re.search(r'표 ([\d.]+)시간', str(f.get('짚은 것', '')))
                if f.get('칸') == 'hours' and hours:
                    d['hours'] = float(hours.group(1))
                part = re.search(r'표 (P-[A-Z-]+)', str(f.get('짚은 것', '')))
                if f.get('칸') == 'parts' and part:
                    d['parts'] = part.group(1)
            keep.append(d)
        done = sum(1 for c in made if c['function']['name'] == 'create_request')
        if 'create_request' in tools and done < len(keep):
            return self.reply(('create_request', keep[done]), None, n)
        return self.reply(None, json.dumps(final(keep[0]['asset'] if keep else 'HYD-01', keep), ensure_ascii=False), n)

    # ── 검토자 ──
    def review(self, said, step, tools, n):
        drafts = [json.loads(x) for x in re.findall(r'^초안 \d+ — create_request: (\{.*\})$', said, re.M)]
        reads = [p for p in [('open_skill', {'name': 'draft-review'}), ('find_inspections', {'asset': drafts[0]['asset'] if drafts else 'HYD-01'})] if p[0] in tools]
        if step < len(reads):
            return self.reply(reads[step], None, n)
        if self.server.reviewer == 'broken':
            return self.reply(None, '검토를 마쳤습니다. 크게 문제는 없어 보입니다.', n)
        found = []
        for i, d in enumerate(drafts, 1):
            row = next((r for r in ANSWER if r['설비'] == d['asset'] and norm(r['할 일']) == norm(d['task'])), None)
            if row and row['assignee'] == D.FILL and d.get('assignee'):
                found.append({'초안': i, '칸': 'assignee', '어긋나 보이는 것': f'기록에 담당이 없는데 {d["assignee"]}로 채움', '본 원문 줄': row['source']})
            if norm(d['task']) in AT_INSPECTION:
                found.append({'초안': i, '칸': 'task', '어긋나 보이는 것': '점검 때 다시 재거나 보는 일 — 지난 기록에서 요청하지 않은 일', '본 원문 줄': d.get('source')})
        return self.reply(None, json.dumps({'짚을 자리': found or '짚을 것 없음'}, ensure_ascii=False), n)

    def reply(self, call, text, n):
        if call:
            message = {'role': 'assistant', 'content': None, 'tool_calls': [{'id': f'call_{n}', 'type': 'function',
                                                                            'function': {'name': call[0], 'arguments': json.dumps(call[1], ensure_ascii=False)}}]}
            finish = 'tool_calls'
        else:
            message, finish = {'role': 'assistant', 'content': text}, 'stop'
        self.send(200, {'id': f'fake-{self.server.count}', 'model': 'fake-backend', 'object': 'chat.completion',
                        'choices': [{'index': 0, 'finish_reason': finish, 'message': message}],
                        'usage': {'prompt_tokens': 100, 'completion_tokens': 10, 'total_tokens': 110}})

    def send(self, status, value):
        data = json.dumps(value, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def final(asset, drafts):
    return {'설비': asset, '남은 정비': [{'할 일': d['task'], '정비 요청': '승인 대기에 올림'} for d in drafts] or [{'할 일': '없음', '정비 요청': '없음'}],
            '끝나서 뺀 일': '없음', '확인하지 못한 것': '없음', '사람이 정할 것': '가짜 중계'}


# ───────────── 도움 ─────────────
def env(folder, port, key=KEY, model=MODEL):
    B.write(Path(folder) / '.env', f'OPENAI_BASE_URL=http://127.0.0.1:{port}/v1\nLLM_API_KEY={key}\nLLM_MODEL={model}\n')


def run(folder, *args, stdin=None):
    """학생 조건(UTF-8 모드 꺼짐)으로 python run.py … → (끝 코드, 출력). stdin = 터미널에 칠 줄들."""
    import os
    e = {k: v for k, v in os.environ.items() if k not in ('PYTHONUTF8', 'PYTHONIOENCODING')} | {'PYTHONDONTWRITEBYTECODE': '1'}
    p = subprocess.run([sys.executable, *args], cwd=folder, capture_output=True, env=e, input=(stdin or '').encode('utf-8'))
    return p.returncode, (p.stdout + p.stderr).decode('utf-8', 'replace')


def lab(folder, *args, stdin=None):
    return run(folder, 'run.py', *args, '--no-open', stdin=stdin)


def tools_of(folder):
    return [s['function']['name'] for s in json.loads((Path(folder) / 'output/tools.json').read_text(encoding='utf-8'))]


def requests_of(folder):
    with open(Path(folder).parent / SYSTEM / 'requests.csv', encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def pending(folder, number):
    p = Path(folder) / 'output/pending' / f'{number}.json'
    return json.loads(p.read_text(encoding='utf-8')) if p.is_file() else None


def log_rows(folder):
    p = Path(folder) / 'output/approvals.csv'
    return list(csv.DictReader(p.open(encoding='utf-8', newline=''))) if p.is_file() else []


def runs_of(t):
    return [r for s in t['steps'] for r in s.get('tool_runs', [])] if t else []


def patch_port(folder):
    """시험 사본의 정비 요청 서버 자리를 PORT로 — 서버 파일과 에이전트 설정의 주소(학생 ZIP · 생성기는 그대로 8765)."""
    folder = Path(folder)
    server = folder.parent / SYSTEM / 'request_server.py'
    text = server.read_text(encoding='utf-8')
    if f"'127.0.0.1', {PORT}, '/mcp'" not in text:
        old = "HOST, PORT, PATH = '127.0.0.1', 8765, '/mcp'"
        assert text.count(old) == 1, server
        server.write_text(text.replace(old, f"HOST, PORT, PATH = '127.0.0.1', {PORT}, '/mcp'"), encoding='utf-8')
    for f in folder.glob('app/features/**/agent.json'):
        f.write_text(f.read_text(encoding='utf-8').replace('http://127.0.0.1:8765/mcp', f'http://127.0.0.1:{PORT}/mcp'), encoding='utf-8')
    return folder


class Server:
    """정비 시스템의 정비 요청 서버(8회차 판)를 시험 자리(PORT)에 띄운다 — 그 자리가 이미 열려 있으면 멈춘다. 뜬 서버가 8회차 판인지 본다."""

    def __init__(self, system, catch=False):
        """catch면 서버 터미널의 첫 줄(학생이 보는 안내)을 self.first에 읽어 둔다(가이드 대조) — 그 뒤 출력은 읽지 않는다."""
        self.system, self.proc, self.catch, self.first = Path(system), None, catch, ''

    def __enter__(self):
        import time
        import urllib.request
        with socket.socket() as s:
            if s.connect_ex(('127.0.0.1', PORT)) == 0:
                raise SystemExit(f'127.0.0.1:{PORT}가 이미 열려 있습니다 — 그 서버가 끝난 뒤 시험합니다.')
        self.proc = subprocess.Popen([sys.executable, '-X', 'utf8', 'request_server.py'], cwd=self.system,
                                     stdout=subprocess.PIPE if self.catch else subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if self.catch:
            self.first = self.proc.stdout.readline().decode('utf-8', 'replace').rstrip('\r\n')
        for _ in range(100):
            with socket.socket() as s:
                if s.connect_ex(('127.0.0.1', PORT)) == 0:
                    break
            if self.proc.poll() is not None:
                raise SystemExit('정비 요청 서버가 뜨지 않았습니다.')
            time.sleep(0.1)
        req = urllib.request.Request(f'http://127.0.0.1:{PORT}/mcp', data=json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {}}).encode(),
                                     headers={'Content-Type': 'application/json'})
        info = json.loads(urllib.request.urlopen(req, timeout=5).read())['result']['serverInfo']
        if info.get('version') != '2.1':
            self.__exit__()
            raise SystemExit(f'{PORT}에 뜬 서버가 8회차 정비 요청 서버가 아닙니다: {info}')
        return self

    def __exit__(self, *exc):
        if self.proc and self.proc.poll() is None:
            if os.name == 'nt':                       # venv의 python.exe는 런처라 terminate()는 런처만 끈다 — 자식 파이썬까지 끈다(6회차 생성기 RequestServer와 같은 길, workspace 2cb74823)
                subprocess.run(['taskkill', '/PID', str(self.proc.pid), '/T', '/F'], capture_output=True)
            else:
                self.proc.terminate()
            self.proc.wait(timeout=10)
        self.proc = None
        import time
        for _ in range(50):                          # 가상 환경의 python.exe는 진짜 파이썬을 자식으로 띄운다 — 자식이 닫힐 때까지 조금 기다린다
            with socket.socket() as s:
                if s.connect_ex(('127.0.0.1', PORT)) != 0:
                    return
            time.sleep(0.1)
        raise SystemExit(f'정비 요청 서버를 껐는데 5초가 지나도 127.0.0.1:{PORT}가 열려 있습니다.')


def unpack(built, name, where, course='통합반'):
    """그 과정의 실습 ZIP(<built>/<과정>/<랩>.zip)을 where에 풀고 시험 자리 포트로 옮긴다 → 랩 폴더."""
    with zipfile.ZipFile(zip_of(built, course, name)) as z:
        z.extractall(where)
    return patch_port(Path(where) / name)


def copy_lab(src, dest):
    shutil.copytree(src, dest, ignore=shutil.ignore_patterns('__pycache__', 'output', '.env'))
    if (src.parent / SYSTEM).exists() and not (dest.parent / SYSTEM).exists():
        shutil.copytree(src.parent / SYSTEM, dest.parent / SYSTEM)
    return dest


def move_record(folder):
    """실전반 VS Code 1 추가 단계 첫머리 — 가이드 명령(session8_lab_guides.RECORD_MOVE, mv)대로 extra/의 2호기 수시 점검 기록을 정비 시스템의 점검 기록 자리로 옮긴다."""
    if GD.RECORD_MOVE != f'mv {B.EXTRA_FOLDER}/{GD.EXTRA_RECORD} ../{SYSTEM}/inspections/':
        raise SystemExit(f'가이드 명령이 바뀌었습니다 — {GD.RECORD_MOVE}: 이 시험의 옮기기(move_record)를 그 명령에 맞춘다.')
    shutil.move(Path(folder) / B.EXTRA_FOLDER / GD.EXTRA_RECORD, Path(folder).parent / SYSTEM / 'inspections' / GD.EXTRA_RECORD)


def extra_checks(c, label, key, built, student, practical):
    """두 반 판(session6_skill_trials.course_checks — same_zip · 실전반 extra_errors · 통합반 integrated_errors)과, 두 반 모두 정비 시스템에 추가 단계 기록이 처음부터 없음.
    student = 통합반 받은 폴더, practical = 실전반 받은 폴더(시험 자리 포트로 옮긴 사본 — 정비 시스템 폴더는 옮기지 않는다)."""
    print(f'{label} 두 반 판')
    course_checks(c, B, key, built, student, practical)
    c(f'{label} 두 반 모두 정비 시스템에 2호기 수시 점검 기록(11-12)이 처음부터 없음',
      not any((folder.parent / SYSTEM / 'inspections' / GD.EXTRA_RECORD).exists() for folder in (student, practical)), '')


def apply(folder, files):
    for p in S6.student_paths(folder):
        p.unlink()
    for rel, text in files.items():
        B.write(folder / rel, text)
    patch_port(folder)


def edit_json(path, change):
    value = json.loads(Path(path).read_text(encoding='utf-8'))
    change(value)
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')


# ───────────── VS Code 1 ─────────────
def approval_trials(c, built, out, relay, port):
    name = B.LABS['approval']['name']
    student = unpack(built, name, out / 'a-student')
    system = out / 'a-student' / SYSTEM
    table = (system / 'requests.csv').read_text(encoding='utf-8')
    c('[1] ZIP을 풀면 랩 옆에 정비 시스템 8회차 판 — 장면 날 11-13, 아직 걸리지 않은 2 · 3호기 교체 둘이 표에 없음, 양식 칸을 더한 요청 표',
      'TODAY = date(2026, 11, 13)' in (system / 'request_server.py').read_text(encoding='utf-8') and 'MR-2611-006' not in table and 'MR-2611-007' not in table
      and 'MR-2610-016' in table and 'assignee' in table.splitlines()[0], '')
    c('[1] 받은 폴더 — 양식 · 빈 답안지(맨 윗줄 꼴만) · 승인 배관 · 6회차 지시 그대로, 승인 설정은 아직 없음',
      (student / 'data' / D.REQUEST_FORM_FILE).is_file() and (student / B.EXPECTED).read_text(encoding='utf-8') == D.REQUEST_EXPECTED_BLANK
      and (student / 'app/utils/approval.py').read_text(encoding='utf-8') == (HERE.parent / 'lab_approval.py').read_text(encoding='utf-8')
      and 'needs_approval' not in (student / B.SETTINGS).read_text(encoding='utf-8') and B.INSTRUCTION_OLD in (student / 'app/features/instructions.md').read_text(encoding='utf-8'), '')
    practical_student = unpack(built, name, out / 'a-student-practical', '실전반')
    extra_checks(c, '[1]', 'approval', built, student, practical_student)
    header = (HERE.parent / 'lab_approval.py').read_text(encoding='utf-8').split('"""')[1]
    c('[1] 승인 배관 머리말이 답이 될 꼴(빈 칸 · 근거 원문 줄)을 이름으로 늘어놓지 않음 — 할 수 있는 일 둘(파일:줄 붙이기 · 읽는 도구 붙이기)만',
      'blank_fields' not in header and 'source_lines' not in header and '사람이 채울' not in header and 'file_lines' in header, '')
    with Server(system):
        code, text = lab(student, 'tools')
        c('[1] 시작본 도구 목록 = 6회차 강사 판(등록 도구는 허용 목록 밖)', code == 0 and tools_of(student) == B.LABS['approval']['tools'], (code, text[-400:]))
        code, text = lab(student, 'pending')
        c('[1] 시작본 pending — 승인 대기 없음', code == 0 and '승인 대기가 없습니다' in text, text[-300:])

    ref = copy_lab(student, out / 'a-ref' / name)
    apply(ref, B.approval_reference('통합반'))
    sysref = ref.parent / SYSTEM
    env(ref, port)
    with Server(sysref):
        code, text = lab(ref, 'tools')
        spec = next(s for s in json.loads((ref / 'output/tools.json').read_text(encoding='utf-8')) if s['function']['name'] == 'create_request')
        c('[2] 강사 판 도구 목록 — 등록 도구가 들어오고 「사람 승인 뒤에만」, 모델에게 가는 설명 끝에 승인 대기 한 줄, 「요청한 사람」 칸은 모델에게 보이지 않음',
          code == 0 and tools_of(ref) == B.LABS['approval']['tools_reference'] and '사람 승인 대기에 오른다' in spec['function']['description']
          and '사람 승인 뒤에만' in text and 'requested_by' not in spec['function']['parameters']['properties'], (tools_of(ref), text[-500:]))
        c('[2] 강사 판 지시 — 「정비 요청을 거는 것 … 직접 하지 않는다」가 「초안을 올려 사람 승인을 받은 뒤에만 걸린다」로',
          B.INSTRUCTION_OLD not in (ref / 'app/features/instructions.md').read_text(encoding='utf-8') and '사람 승인을 받은 뒤에만 걸린다' in (ref / 'app/features/instructions.md').read_text(encoding='utf-8'), '')
        before = requests_of(ref)
        code, text = lab(ref, 'ask', B.TASK_3)
        runs1 = sorted((ref / 'output/trace').glob('ask-*.json'))
        t = json.loads(runs1[-1].read_text(encoding='utf-8')) if runs1 else None
        runs = runs_of(t)
        waits = [r for r in runs if r['tool'] == 'create_request']
        c('[3] ask 3호기 — 스킬 → 기록 → 요청 → 등록 도구 둘(코일 · 질소), 실행하지 않고 「사람 승인을 기다림 — 승인 대기 1 · 2번」', code == 0
          and [r['tool'] for r in runs] == ['open_skill', 'find_inspections', 'list_requests', 'create_request', 'create_request']
          and all(str(r['result']).startswith('[사람 승인을 기다림] 승인 대기') for r in waits)
          and [r['arguments']['task'] for r in waits] == ['전환 밸브 솔레노이드 코일 교체', '어큐뮬레이터 질소 보충'], (code, text[-900:]))
        c('[3] 등록 도구를 불러도 정비 요청 표는 그대로', requests_of(ref) == before, '')
        p1, p2 = pending(ref, 1), pending(ref, 2)
        src = (sysref / 'inspections/HYD-03_2026-11-12.md').read_text(encoding='utf-8').split('\n')
        v1 = {v['name']: v for v in p1['view']} if p1 else {}
        c('[3] 승인 대기 1번 — 붙일 것은 고른 둘뿐(근거 원문 줄 · 걸린 요청), 근거 줄은 기록의 그 줄 그대로, 걸린 요청 셋', p1 and list(v1) == ['근거가 된 점검 기록 원문 줄', '같은 설비에 이미 걸린 정비 요청']
          and v1['근거가 된 점검 기록 원문 줄']['value'] == [{'ref': 'HYD-03_2026-11-12.md:19', 'line': src[18]}]
          and len(v1['같은 설비에 이미 걸린 정비 요청']['value']['requests']) == 3 and p1['context']['task'] == B.TASK_3 and p1['context']['step'] == 4
          and (ref / 'output/trace' / f'{p1["context"]["run"]}.json').is_file(), p1 and (p1['context'], p1['view']))
        code, text = lab(ref, 'pending')
        c('[3] pending — 빈 칸은 초안에 「(빈 칸)」으로, 따로 겹치는 칸 없이 고른 둘만 붙음', code == 0 and 'assignee=(빈 칸)' in text and '사람이 채울 칸' not in text
          and text.count('근거가 된 점검 기록 원문 줄') == 2 and 'approve 1 --by' in text, text[-1200:])

        calls = relay.count
        code, text = lab(ref, 'approve', '1')
        c('[4] 이름 없이 결정 — 멈추고 --by를 알림(누가 정했는지가 남아야 한다)', code != 0 and '--by' in text and pending(ref, 1)['status'] == '대기', text[-300:])
        code, text = lab(ref, 'approve', '1', '--by', '이민정')
        rows = requests_of(ref)
        c('[4] approve 1 --by — 배관이 승인된 값으로 등록(MR-2611-005 · 김민수), 요청한 사람에 결정한 사람, LLM을 부르지 않음', code == 0 and len(rows) == len(before) + 1
          and rows[-1]['request_id'] == 'MR-2611-005' and rows[-1]['assignee'] == '김민수' and rows[-1]['requested_by'] == '이민정(아침 담당)'
          and relay.count == calls and pending(ref, 1)['status'] == '승인', (code, text[-600:]))
        code, text = lab(ref, 'approve', '2', '--by', '이민정')
        c('[4] approve 2(담당 빈 칸) — 서버가 받지 않아 「실행 실패」, 다시 정할 수 있음', code == 0 and '실행이 실패' in text and pending(ref, 2)['status'] == '실행 실패'
          and len(requests_of(ref)) == len(before) + 1, (code, text[-600:]))
        code, text = lab(ref, 'edit', '2', 'assignee=미정', '--by', '이민정')
        c('[4] edit 2 assignee=미정 — 서버가 자리 표시를 받지 않아 「실행 실패」', code == 0 and '미정' in text and '실행이 실패' in text and len(requests_of(ref)) == len(before) + 1, text[-500:])
        code, text = lab(ref, 'edit', '2', 'assignee=최현우', '--reason', '질소 보충은 최현우가 맡아 옴', '--by', '이민정')
        rows = requests_of(ref)
        p2 = pending(ref, 2)
        c('[4] edit 2 assignee=최현우 — 고친 값으로 등록, 고치기 전 · 뒤와 사유', code == 0 and rows[-1]['assignee'] == '최현우' and p2['status'] == '고쳐서 승인'
          and p2['decisions'][-1]['changes'] == [{'칸': 'assignee', '고치기 전': '', '고친 뒤': '최현우'}] and relay.count == calls, (code, text[-600:]))
        log = log_rows(ref)
        c('[4] 결정 기록 — 결정마다 이름 · 역할 · 때 · 결정 · 고친 칸 · 사유', [r['결정'] for r in log] == ['승인', '승인 · 실행 실패', '고쳐서 승인 · 실행 실패', '고쳐서 승인']
          and all(r['이름'] == '이민정' and r['역할'] == '아침 담당' and r['때'] for r in log) and 'assignee: (빈 칸) → 최현우' in log[-1]['고친 칸'], log)
        page = (ref / 'output/approvals.html').read_text(encoding='utf-8')
        c('[4] 결정 화면 — 결정 기록 표 · 끝난 초안 · 키 없음', '결정 기록' in page and 'MR-2611-005' in page and '고쳐서 승인' in page and KEY not in page, '')

        code, text = lab(ref, 'approve', '1', '--by', '이민정')
        c('[5] 끝난 초안을 다시 승인 — 멈춤', code != 0 and '이미 「승인」으로 끝났습니다' in text, text[-300:])
        code, text = lab(ref, 'approve', '9', '--by', '이민정')
        c('[5] 없는 번호 — 멈추고 정할 수 있는 번호를 댐', code != 0 and '승인 대기 9번이 없습니다' in text, text[-300:])
        code, text = lab(ref, 'ask', B.TASK_3)
        runs2 = sorted((ref / 'output/trace').glob('ask-*.json'))
        t = json.loads(runs2[-1].read_text(encoding='utf-8'))
        c('[5] 같은 일을 다시 맡김 — 걸린 요청을 읽고 다시 걸려 하지 않음 · 실행 기록은 따로 남아 1번이 가리키는 기록이 그대로', code == 0
          and 'create_request' not in [r['tool'] for r in runs_of(t)] and pending(ref, 3) is None and len(runs2) == len(runs1) + 1
          and any(r['tool'] == 'create_request' for r in runs_of(json.loads((ref / 'output/trace' / f'{p1["context"]["run"]}.json').read_text(encoding='utf-8')))),
          (code, text[-500:]))

        relay.mode = 'mistake'
        code, text = lab(ref, 'ask', D.task_message('HYD-01'))
        code2, text2 = lab(ref, 'ask', D.task_message('HYD-01'))
        relay.mode = 'good'
        c('[6] 1호기(답안지에 없는 설비)도 그대로 돈다 — 점검 때 재는 일 · 이미 걸린 일도 초안으로 오름(3 · 4번), 같은 것을 또 올리면 「같은 일로 보이는 초안」이 붙음',
          code == 0 and code2 == 0 and [pending(ref, n)['arguments']['task'] for n in (3, 4)] == ['구동 모터 베어링 진동 측정', '리턴 필터 엘리먼트 교체']
          and pending(ref, 5).get('same_waiting') == [3] and '같은 일로 보이는 초안' in lab(ref, 'pending')[1], (text[-400:], text2[-300:]))
        code, text = lab(ref, 'edit', '3', 'owner=박정훈', '--by', '이민정')
        c('[6] edit에 없는 칸 — 멈추고 칸을 댐(초안은 그대로 대기)', code != 0 and 'create_request의 칸이 아닙니다' in text and pending(ref, 3)['status'] == '대기', text[-300:])
        code, text = lab(ref, 'reject', '4', '--by', '이민정')
        c('[6] reject 사유 없이 — 멈춤', code != 0 and '반려에는 사유를 꼭' in text and pending(ref, 4)['status'] == '대기', text[-300:])
        before3 = requests_of(ref)
        for n, why in ((3, '진동 측정은 12/8 점검 때 잰다'), (4, '리턴 필터는 MR-2611-004로 이미 걸려 있음'), (5, '3번과 같음'), (6, '4번과 같음')):
            lab(ref, 'reject', str(n), '--reason', why, '--by', '이민정')
        c('[6] reject — 부르지 않고 사유를 남김', requests_of(ref) == before3 and [pending(ref, n)['status'] for n in (3, 4, 5, 6)] == ['반려'] * 4
          and log_rows(ref)[-1]['사유'] == '4번과 같음' and log_rows(ref)[-1]['실행 결과'] == '', log_rows(ref)[-2:])

        print('가져가기 — 판단 한 줄 · 처음 보는 설비 · .env')
        keep = (ref / B.SETTINGS).read_text(encoding='utf-8')
        edit_json(ref / B.SETTINGS, lambda v: v.update({'approval_view': [x for x in v['approval_view'] if 'tool' not in x]}))
        code, text = lab(ref, 'ask', D.task_message('HYD-02'))
        newest = pending(ref, 7)
        c('[7] 붙일 것 한 줄을 빼면 승인 대기에서 그것이 빠짐 · 2호기(처음 보는 설비)도 그대로 돈다', code == 0 and newest and newest['arguments']['task'] == '리턴 필터 엘리먼트 교체'
          and [v['name'] for v in newest['view']] == ['근거가 된 점검 기록 원문 줄'], newest and newest['view'])
        (ref / B.SETTINGS).write_text(keep, encoding='utf-8')
        edit_json(ref / B.SETTINGS, lambda v: v.pop('needs_approval'))
        n_before = len(requests_of(ref))
        code, text = lab(ref, 'ask', D.task_message('HYD-02'))
        c('[7] needs_approval을 빼면 등록 도구가 곧바로 실행됨(승인 대기 없이 표가 바뀜) — 그 한 줄이 문을 닫고 있었다', code == 0 and len(requests_of(ref)) == n_before + 1
          and pending(ref, 8) is None, text[-400:])
        (ref / B.SETTINGS).write_text(keep, encoding='utf-8')
        other = Relay(KEY2, MODEL2)
        threading.Thread(target=other.serve_forever, daemon=True).start()
        try:
            env(ref, other.server_address[1], KEY2, MODEL2)
            code, text = lab(ref, 'ask', D.task_message('HYD-01'))
            c('[7] .env만 바꿔(다른 주소 · 키 · 모델) 그대로 돈다', code == 0 and other.count > 0 and not other.problems, (other.problems, text[-400:]))
        finally:
            other.shutdown()
            env(ref, port)

        print('일부러 깨뜨린 설정')
        for label, change, expect in [
            ('needs_approval 이름이 틀림', lambda v: v.update({'needs_approval': ['create_requests']}), 'needs_approval에 적은 create_requests'),
            ('붙일 것에 승인이 필요한 도구', lambda v: v['approval_view'].append({'name': 'x', 'tool': 'create_request'}), '함께 보일 것을 만드는 데 쓸 수 없습니다'),
            ('붙일 것에 없앤 꼴(blank_fields)', lambda v: v['approval_view'].append({'name': 'x', 'blank_fields': True}), '읽지 않는 이름입니다'),
            ('붙일 것 한 줄에 둘', lambda v: v['approval_view'].append({'name': 'x', 'tool': 'list_requests', 'file_lines': 'source'}), '하나만 적습니다'),
            ('approval_roles 파일 없음', lambda v: v.update({'approval_roles': 'app/features/nope.py'}), '그 파일이 없습니다'),
        ]:
            (ref / B.SETTINGS).write_text(keep, encoding='utf-8')
            edit_json(ref / B.SETTINGS, change)
            code, text = lab(ref, 'tools')
            c(f'[8] {label} — 그 자리를 대며 멈춤', code != 0 and expect in text, text[-300:])
        (ref / B.SETTINGS).write_text(keep, encoding='utf-8')
        relay.mode = 'mistake'
        code, text = lab(ref, 'ask', D.task_message('HYD-01'))
        relay.mode = 'good'
        waiting = max(int(p.stem) for p in (ref / 'output/pending').glob('*.json'))
    rows_before = requests_of(ref)
    code, text = lab(ref, 'approve', str(waiting), '--by', '이민정')
    c('[8] 정비 요청 서버가 꺼져 있으면 — 결정을 남기지 않고 멈춤(다시 칠 수 있음)', code != 0 and '결정을 남기지 않았습니다' in text and pending(ref, waiting)['status'] == '대기'
      and requests_of(ref) == rows_before, text[-400:])

    print('대화 — 그 자리에서 y/N')
    chat = copy_lab(ref, out / 'a-chat' / name)
    shutil.copyfile(system / 'requests.csv', chat.parent / SYSTEM / 'requests.csv')      # 받은 그대로의 정비 요청 표에서
    text = (chat / 'run.py').read_text(encoding='utf-8')
    (chat / 'run.py').write_text(text.replace("agents=AGENTS,", "agents=AGENTS, chat=True,", 1), encoding='utf-8')
    env(chat, port)
    with Server(chat.parent / SYSTEM):
        relay.tool_texts.clear()
        code, text = lab(chat, 'chat', B.TASK_3, stdin='n\n이번 주는 코일 교체를 미룸\n')
        t = trace(chat, 'chat')
        c('[9] 대화에서 N — 실행하지 않고 모델에게 「사람이 반려함」과 까닭, 대화 기록 하나', code == 0 and t and t['alarm'].get('kind') == 'chat'
          and any(x.startswith('[사람이 반려함]') and '코일 교체를 미룸' in x for x in relay.tool_texts) and '실행할까요? (y/N)' in text
          and log_rows(chat)[0]['결정'] == '반려', (code, text[-700:]))
        before = len(requests_of(chat))
        relay.tool_texts.clear()
        relay.mode = 'mistake'                       # 담당이 채워진 초안(서버가 받는 값) — 입력이 끝난 다음 물음은 N
        code, text = lab(chat, 'chat', D.task_message('HYD-02'), stdin='y\n')
        relay.mode = 'good'
        rows = requests_of(chat)
        c('[9] 대화에서 y — 곧바로 실행하고 그 결과(새 요청 번호)가 모델에게 감, 요청한 사람에 역할, 결정 기록에 승인', code == 0 and len(rows) == before + 1
          and rows[-1]['requested_by'] == '아침 담당' and any('"created"' in x for x in relay.tool_texts) and log_rows(chat)[-1]['결정'] == '승인', (code, text[-700:]))
        relay.tool_texts.clear()
        code, text = lab(chat, 'chat', B.TASK_3, stdin='')
        c('[9] 대화에서 입력 없음(사람이 없는 실행) — N으로(실행하지 않음)', code == 0 and len(requests_of(chat)) == before + 1
          and any(x.startswith('[사람이 반려함]') for x in relay.tool_texts), (code, text[-500:]))

    print('제공 코드가 extra/를 읽지 않는지')
    table = (practical_student / B.EXTRA_FOLDER / D.STANDARD_WORK_FILE).read_text(encoding='utf-8')
    bodies = {}
    for label in ('통합반 ZIP', '실전반 ZIP', 'extra 글을 지시에 섞은 사본'):
        probe = copy_lab(practical_student if label == '실전반 ZIP' else student, out / 'a-extra-probe' / label / name)
        apply(probe, B.approval_reference('통합반'))
        if label == 'extra 글을 지시에 섞은 사본':
            (probe / 'app/features/instructions.md').write_text((probe / 'app/features/instructions.md').read_text(encoding='utf-8') + '\n' + table, encoding='utf-8')
        env(probe, port)
        relay.bodies.clear()
        with Server(probe.parent / SYSTEM):
            code, text = lab(probe, 'ask', B.TASK_3)
        bodies[label] = (code, list(relay.bodies))
        (probe / '.env').unlink(missing_ok=True)
    c('[10] 실전반 ZIP(extra/가 있음)에 같은 강사 판을 얹어 같은 일(3호기)을 맡겨도 LLM에 간 글이 통합반 ZIP과 바이트까지 같음(제공 코드 · 정비 시스템은 extra/를 읽지 않는다)',
      bodies['통합반 ZIP'][0] == 0 and bodies['통합반 ZIP'][1] and bodies['실전반 ZIP'] == bodies['통합반 ZIP'], [(k, v[0], len(v[1])) for k, v in bodies.items()])
    c('[10] 대조가 잡는지 — extra 표의 글을 지시에 섞은 사본은 LLM에 간 글이 달라짐', bodies['extra 글을 지시에 섞은 사본'][1] != bodies['통합반 ZIP'][1], '')

    print('실전반 VS Code 1')
    prac = copy_lab(practical_student, out / 'a-prac' / name)
    move_record(prac)
    apply(prac, B.approval_reference('실전반'))
    env(prac, port)
    expected = (prac / B.EXPECTED).read_text(encoding='utf-8')
    record = prac.parent / SYSTEM / 'inspections' / D.record_name('HYD-02', '2026-11-12')
    c('[10] 실전반 추가 단계 — 가이드 명령대로 extra/의 2호기 수시 점검 기록(11-12)을 정비 시스템으로 옮겨 넣음(extra/에서는 빠짐)', record.is_file()
      and record.read_text(encoding='utf-8') == D.EXTRA_RECORDS[('HYD-02', '2026-11-12')] and not (prac / B.EXTRA_FOLDER / GD.EXTRA_RECORD).exists(), str(record))
    c('[10] 실전반 답안지 — 2호기 줄 둘(리턴 필터 · 코일)이 더해지고, 줄마다 승인할 사람(리턴 필터 · 질소 보충은 설비보전팀장, 코일은 아침 담당)',
      'HYD-02,리턴 필터 엘리먼트 교체' in expected and 'HYD-02,전환 밸브 솔레노이드 코일 교체' in expected and 'HYD-02_2026-11-12.md:' in expected
      and ',설비보전팀장,' in expected and ',아침 담당,' in expected, expected)
    with Server(prac.parent / SYSTEM):
        code, text = lab(prac, 'ask', B.TASK_2)
        drafts = {pending(prac, n)['arguments']['task']: n for n in (1, 2) if pending(prac, n)}
        filt, coil = drafts.get('리턴 필터 엘리먼트 교체'), drafts.get('전환 밸브 솔레노이드 코일 교체')
        c('[10] 실전반 — 2호기 초안 둘의 승인할 사람이 갈림(리턴 필터 — 설비를 세움 → 설비보전팀장, 코일 — 세우지 않음 → 아침 담당)', code == 0 and filt and coil
          and pending(prac, filt)['approver'] == '설비보전팀장' and pending(prac, coil)['approver'] == '아침 담당', (code, drafts, text[-500:]))
        code, text = lab(prac, 'pending')
        c('[10] 승인 대기 화면 — 초안마다 「승인할 사람」이 다르게 붙음', code == 0 and '승인할 사람: 설비보전팀장' in text and '승인할 사람: 아침 담당' in text, text[-600:])
        code, text = lab(prac, 'approve', str(filt), '--by', '이민정')
        c('[10] 아침 담당 자리(--as 없음)에서는 설비보전팀장 몫을 정하지 못함', code != 0 and '설비보전팀장 자리에서 정합니다' in text and pending(prac, filt)['status'] == '대기', text[-300:])
        code, text = lab(prac, 'approve', str(coil), '--by', '이민정')
        c('[10] 아침 담당 자리(--as 없음)에서 아침 담당 몫(코일)은 정해짐 — 기록에 역할 아침 담당', code == 0 and pending(prac, coil)['status'] == '승인'
          and log_rows(prac)[-1]['역할'] == '아침 담당' and requests_of(prac)[-1]['requested_by'] == '이민정(아침 담당)', text[-400:])
        code, text = lab(prac, 'approve', str(filt), '--as', '설비보전팀장', '--by', '정우진')
        c('[10] --as 설비보전팀장으로 승인 — 등록되고 기록에 이름 · 역할, 요청한 사람에 그 이름(역할)', code == 0 and pending(prac, filt)['status'] == '승인'
          and log_rows(prac)[-1]['역할'] == '설비보전팀장' and log_rows(prac)[-1]['이름'] == '정우진' and requests_of(prac)[-1]['requested_by'] == '정우진(설비보전팀장)', text[-400:])
        code, text = lab(prac, 'ask', B.TASK_3)
        c('[10] 실전반 — 3호기 코일 교체(설비를 세우지 않음)는 아침 담당, 질소 보충은 설비보전팀장', code == 0
          and [pending(prac, n)['approver'] for n in (3, 4)] == ['아침 담당', '설비보전팀장'], text[-400:])
    for folder in (student, practical_student, ref, chat, prac):
        (folder / '.env').unlink(missing_ok=True)


# ───────────── VS Code 2 ─────────────
def sheet_rows(folder):
    return list(csv.DictReader(io.StringIO('\n'.join(x for x in (Path(folder) / B.EXPECTED).read_text(encoding='utf-8').splitlines() if not x.startswith('#')))))


def review_trials(c, built, out, relay, port):
    name = B.LABS['review']['name']
    student = unpack(built, name, out / 'r-student')
    system = out / 'r-student' / SYSTEM
    practical_student = unpack(built, name, out / 'r-student-practical', '실전반')
    extra_checks(c, '[11]', 'review', built, student, practical_student)
    c('[11] 받은 폴더 — VS Code 1 강사 판(승인 · 3호기 답안지 · 고친 지시) · 검토자 자리(지시 빈칸) · 잇기 · 채점 배관, 잇기 설정은 아직 없음',
      'needs_approval' in (student / B.SETTINGS).read_text(encoding='utf-8') and 'chain' not in json.loads((student / B.SETTINGS).read_text(encoding='utf-8'))
      and (student / B.REVIEWER_DIR / 'instructions.md').read_text(encoding='utf-8') == D.REVIEWER_INSTRUCTIONS_BLANK
      and (student / 'app/utils/chain.py').is_file() and (student / 'app/utils/evaluate.py').is_file()
      and {r['설비'] for r in sheet_rows(student)} == {'HYD-03'} and not (student / B.FOLLOWUP / 'scripts').exists(), '')
    env(student, port)
    with Server(system):
        code, text = lab(student, 'tools')
        c('[11] 시작본 도구 목록 = VS Code 1 강사 판', code == 0 and tools_of(student) == B.LABS['review']['tools'], (code, text[-300:]))
        code, text = lab(student, 'ask', B.TASK_3, '--agent', 'reviewer')
        c('[11] 빈 검토자 — 지시가 아직 없다고 멈춤', code != 0 and '지시가 아직 없습니다' in text, text[-300:])
        code, text = lab(student, 'eval', '--repeats', '1')
        c('[12] 맡길 글 열이 없는 답안지로 채점 — 그 열이 무엇인지 대며 멈춤', code != 0 and '「맡길 글」 열이 없습니다' in text, text[-300:])
        B.write(student / B.EXPECTED, B.review_reference('통합반')[B.EXPECTED])
        before = requests_of(student)
        code, text = lab(student, 'eval', '--repeats', '2')
        files = sorted((student / 'output/eval').glob('*.json'))
        got = json.loads(files[-1].read_text(encoding='utf-8')) if files else {}
        c('[12] 지금 에이전트를 채점(eval --repeats 2) — 과제 셋 모두 2/2, 맞음에도 짝(초안 ↔ 답안지 줄), 등록 · 승인 대기 없음, 채점 화면', code == 0
          and all([r['matched'] for r in got['tasks'][t]['runs']] == [True, True] for t in ('HYD-03', 'HYD-01', 'HYD-02'))
          and got['tasks']['HYD-03']['runs'][0]['pairs'] == [{'초안': 1, '줄': '전환 밸브 솔레노이드 코일 교체'}, {'초안': 2, '줄': '어큐뮬레이터 질소 보충'}]
          and requests_of(student) == before and not (student / 'output/pending').exists() and (student / 'output/eval.html').is_file(), (code, text[-900:]))
        c('[12] 채점 회차마다 실행 기록이 따로 남음', all((student / 'output/trace' / f'{x}.json').is_file() for v in got.get('tasks', {}).values() for r in v['runs'] for x in r['traces']), '')

    ref = copy_lab(student, out / 'r-ref' / name)
    apply(ref, B.review_reference('통합반'))
    sysref = ref.parent / SYSTEM
    env(ref, port)
    with Server(sysref):
        code, text = lab(ref, 'tools')
        c('[13] 강사 판 도구 목록 — 검사 스크립트가 스킬 폴더에 들어 스킬 프로그램 도구가 생김', code == 0 and tools_of(ref) == B.LABS['review']['tools_reference'], (tools_of(ref), text[-300:]))
        code, text = lab(ref, 'tools', '--agent', 'reviewer')
        c('[13] 검토자 도구 목록 — 읽는 도구와 스킬 도구, 등록 도구는 없음', code == 0 and 'create_request' not in tools_of(ref)
          and set(tools_of(ref)) == {'open_skill', 'run_skill_script', 'find_inspections', 'list_requests'}, (tools_of(ref), text[-300:]))
        c('[13] 강사 판 점검 스킬 본문은 VS Code 1 그대로(검사 스크립트는 잇기 한 자리에서만 돈다)',
          (ref / B.FOLLOWUP / 'SKILL.md').read_text(encoding='utf-8') == (student / B.FOLLOWUP / 'SKILL.md').read_text(encoding='utf-8'), '')
        checker = ref / B.CHAIN['checker']
        bad = [{'초안': 1, '도구': 'create_request', '값': {'asset': 'HYD-03', 'task': '커플링 탄성체 교체', 'assignee': '최현우', 'due': '2026-11-30', 'source': 'HYD-03_2026-10-15.md:19'}},
               {'초안': 2, '도구': 'create_request', '값': {'asset': 'HYD-03', 'task': '어큐뮬레이터 질소 보충', 'assignee': '', 'due': '2026-12-10', 'source': 'HYD-03_2026-11-12.md:99'}},
               {'초안': 3, '도구': 'create_request', '값': {'asset': 'HYD-03', 'task': '어큐뮬레이터 질소 보충', 'assignee': '', 'due': '2026-12-10', 'source': 'HYD-03_2026-11-12.md:20'}}]
        code, text = run(ref, '-X', 'utf8', str(checker), json.dumps(bad, ensure_ascii=False))
        found = json.loads(text) if code == 0 else []
        c('[14] 검사 스크립트 — 이미 걸린 일(초안 1) · 기록에 없는 줄(초안 2)을 짚고, 맞는 초안 3은 짚지 않음', code == 0
          and {(f['초안'], f['칸']) for f in found} == {(1, 'task'), (2, 'source')} and 'MR-2610-016' in json.dumps(found, ensure_ascii=False), (code, text[-500:]))
        code2, text2 = run(ref, '-X', 'utf8', str(checker), json.dumps(bad, ensure_ascii=False))
        c('[14] 같은 초안이면 늘 같은 결과', text2 == text, '')

        relay.mode = 'mistake'
        calls = relay.count
        code, text = lab(ref, 'ask', B.TASK_3)
        relay.mode = 'good'
        records = sorted((ref / 'output/chain').glob('*.json'))
        record = json.loads(records[-1].read_text(encoding='utf-8')) if records else {}
        rounds = record.get('rounds', [])
        c('[15] 잇기 — 작성자(초안 셋) → 검사 스크립트(이미 걸린 커플링) · 검토자(기록에 없는 담당) → 고침 → 다시 → 짚을 것 없음', code == 0 and len(rounds) == 2
          and {(f['by'], f.get('칸')) for f in rounds[0]['findings']} == {('검사 스크립트', 'task'), ('검토자', 'assignee')} and rounds[1]['findings'] == []
          and record['stopped'] == '짚을 것 없음' and rounds[0].get('dropped') == [MISTAKES['HYD-03']['add'][0]], (code, text[-1200:], rounds))
        p1, p2 = pending(ref, 1), pending(ref, 2)
        c('[15] 승인 대기 — 마지막 초안 둘(코일 그대로 · 질소 담당 빈 칸으로 고침), 남은 짚은 자리 없음, 근거 원문 줄', p1 and p2 and pending(ref, 3) is None
          and [p1['arguments']['task'], p2['arguments']['task']] == ['전환 밸브 솔레노이드 코일 교체', '어큐뮬레이터 질소 보충']
          and p1['chain']['changes'] == [] and p2['chain']['changes'] == [{'칸': 'assignee', '고치기 전': '박정훈', '고친 뒤': '', 'round': 1}]
          and p2['chain']['remaining'] == [] and p2['view'][0]['value'][0].get('line', '').startswith('2. 어큐뮬레이터 질소 보충'), (p1, p2))
        fix = trace(ref, p2['context']['run']) if p2 else None
        c('[15] 승인 대기의 실행 기록 · 걸음은 그 초안을 부른 고침 실행을 가리킴(맡긴 일은 처음 글)', p2 and p2['context']['run'].endswith('--fix-1') and fix
          and fix['steps'][p2['context']['step'] - 1]['received']['tool_calls'][0]['tool'] == 'create_request' and p2['context']['task'] == B.TASK_3, p2 and p2['context'])
        traces = [trace(ref, n) for n in (record['run'], record['run'] + '--review-1', record['run'] + '--fix-1', record['run'] + '--review-2')]
        c('[15] 실행 기록 넷(작성자 · 검토자 · 고침 · 검토자), 결과 화면에 넷', all(traces) and traces[1]['request'].get('agent') == 'reviewer'
          and (ref / 'output/result.html').read_text(encoding='utf-8').count('class="trace"') == 4
          and relay.count - calls == sum(t['totals']['model_calls'] for t in traces), [t and t['run'] for t in traces])
        code, text = lab(ref, 'pending')
        c('[15] pending — 고친 곳(빈 칸 표시)', code == 0 and '고친 곳: assignee 박정훈 → (빈 칸)' in text, text[-600:])
        c('[15] pending · 승인 화면 — 잇기를 거친 초안은 짚은 자리 · 고친 곳이 없어도 「없음」으로 보임(코일 초안: 고친 곳 없음)', code == 0
          and text.count('잇기: 짚을 것 없음') == 2 and text.count('남은 짚은 자리: 없음') == 2 and text.count('고친 곳: 없음') == 1
          and '고친 곳 없음' in (ref / 'output/approvals.html').read_text(encoding='utf-8'), text[-900:])
        result = (traces[2] or {}).get('result') or {}
        c('[15] 고침에서 작성자가 검토 스킬까지 펼쳐도 결과는 점검 스킬의 형식으로 견줌(형식에 없는 이름 · 빠진 칸 알림 없음)',
          result.get('format_file', '').endswith('inspection-followup/result_fields.json') and not result.get('problems')
          and [r['arguments'].get('name') for s in traces[2]['steps'] for r in s.get('tool_runs', []) if r['tool'] == 'open_skill'] == ['inspection-followup', 'draft-review'],
          (result.get('format_file'), result.get('problems')))

        relay.reviewer = 'broken'
        code, text = lab(ref, 'ask', B.TASK_3)
        relay.reviewer = 'good'
        p = pending(ref, 3)
        c('[16] 검토자 답을 읽지 못하면 — 짚을 것 없다고 보지 않고 남은 짚은 자리로 올림 · 대기 중인 같은 초안을 짚음', code == 0 and p
          and p['chain']['stopped'].startswith('검토자의 답을 읽지 못해') and any('읽지 못했습니다' in str(f.get('짚은 것')) for f in p['chain']['remaining'])
          and p.get('same_waiting') == [1], (code, text[-600:]))

        print('채점 — 붙이기 전 · 뒤')
        keep = (ref / B.SETTINGS).read_text(encoding='utf-8')
        edit_json(ref / B.SETTINGS, lambda v: v.pop('chain'))
        relay.mode = 'mistake'
        code, text = lab(ref, 'eval', '--repeats', '2')
        (ref / B.SETTINGS).write_text(keep, encoding='utf-8')
        code2, text2 = lab(ref, 'eval', '--repeats', '2')
        relay.mode = 'good'
        done = [json.loads(f.read_text(encoding='utf-8')) for f in sorted((ref / 'output/eval').glob('*.json'))]
        score = lambda d, t: sum(r['matched'] for r in d['tasks'][t]['runs'])
        c('[17] 잇기 없이(틀린 초안 섞임) — 1 · 3호기 0/2(나오지 않아야 할 초안 · 다른 칸), 2호기 2/2', code == 0 and len(done) == 2
          and (score(done[0], 'HYD-01'), score(done[0], 'HYD-02'), score(done[0], 'HYD-03')) == (0, 2, 0)
          and any('나오지 않아야 할 초안' in p_ and '점검 때' in p_ for r in done[0]['tasks']['HYD-01']['runs'] for p_ in r['problems']), (code, text[-1500:]))
        c('[17] 잇기를 붙이고 같은 과제 · 같은 횟수 — 셋 다 2/2, LLM 부른 횟수는 늘어남', code2 == 0
          and (score(done[1], 'HYD-01'), score(done[1], 'HYD-02'), score(done[1], 'HYD-03')) == (2, 2, 2)
          and done[1]['tasks']['HYD-03']['runs'][0]['model_calls'] > done[0]['tasks']['HYD-03']['runs'][0]['model_calls'], (code2, text2[-1500:]))
        c('[17] 두 채점의 실행 기록이 서로 덮지 않음', all((ref / 'output/trace' / f'{x}.json').is_file() for d in done for v in d['tasks'].values() for r in v['runs'] for x in r['traces'])
          and not set(x for v in done[0]['tasks'].values() for r in v['runs'] for x in r['traces']) & set(x for v in done[1]['tasks'].values() for r in v['runs'] for x in r['traces']), '')
        page = (ref / 'output/eval.html').read_text(encoding='utf-8')
        c('[17] 채점 화면 — 두 채점을 나란히(잇기 없음 · 검사 스크립트 → 검토자), 맞음에도 짝', page.count('2번 가운데 2번 맞음') >= 4 and '잇기 없음' in page
          and '검사 스크립트 → 검토자(reviewer)' in page and '↔ 답안지' in page, '')
        c('[17] 채점은 승인 대기에 올리지 않음', len(list((ref / 'output/pending').glob('*.json'))) == 4, '')
        code, text = lab(ref, 'edit', '2', 'assignee=최현우', '--by', '이민정')
        code2, text2 = lab(ref, 'eval', 'HYD-03', '--repeats', '1')
        c('[17] 승인으로 실제 걸린 요청이 있으면 채점이 그렇다고 알림', code == 0 and code2 == 0 and '실제로 실행된 승인이 1건' in text2, (text[-300:], text2[-600:]))

        print('일부러 깨뜨린 잇기 · 채점')
        prog = checker.read_text(encoding='utf-8')
        checker.write_text(prog.replace('    items = json.loads(sys.argv[1])', '    items = json.loads(sys.argv[1])\n    raise RuntimeError("검사 중 멈춤")', 1), encoding='utf-8')
        n_pending = len(list((ref / 'output/pending').glob('*.json')))
        code, text = lab(ref, 'ask', B.TASK_3)
        c('[18] 검사 스크립트가 멈추면 — 잇기가 멈추고 승인 대기에 올리지 않음', code != 0 and '끝 코드' in text and '검사 중 멈춤' in text
          and len(list((ref / 'output/pending').glob('*.json'))) == n_pending, text[-600:])
        checker.write_text(prog.replace('    print(json.dumps(found, ensure_ascii=False))', '    print("짚을 것 없음")', 1), encoding='utf-8')
        code, text = lab(ref, 'ask', B.TASK_3)
        c('[18] 검사 스크립트가 JSON이 아닌 글을 내면 멈춤', code != 0 and '출력이 JSON이 아닙니다' in text, text[-400:])
        checker.write_text(prog, encoding='utf-8')
        reviewer = ref / B.REVIEWER_DIR / 'agent.json'
        rkeep = reviewer.read_text(encoding='utf-8')
        edit_json(reviewer, lambda v: v['mcp_servers']['maintenance-requests'].update({'enabled_tools': ['list_requests', 'create_request']}))
        code, text = lab(ref, 'ask', B.TASK_3)
        c('[18] 검토자에게 등록 도구가 있으면 — 돌리지 않고 멈춤', code != 0 and '검토자는 읽기만 합니다' in text, text[-400:])
        reviewer.write_text(rkeep, encoding='utf-8')
        for label, change, expect in [
            ('chain.findings 없음', lambda v: v['chain'].pop('findings'), 'chain.findings'),
            ('chain.rounds 5', lambda v: v['chain'].update({'rounds': 5}), 'chain.rounds는 1부터 3까지'),
            ('chain.reviewer 모르는 에이전트', lambda v: v['chain'].update({'reviewer': 'checker'}), '이 랩에 없는 에이전트'),
            ('chain.checker 파일 없음', lambda v: v['chain'].update({'checker': 'app/features/nope.py'}), '그 파일이 없습니다'),
        ]:
            (ref / B.SETTINGS).write_text(keep, encoding='utf-8')
            edit_json(ref / B.SETTINGS, change)
            code, text = lab(ref, 'ask', B.TASK_3)
            c(f'[18] {label} — 그 자리를 대며 멈춤', code != 0 and expect in text, text[-300:])
        (ref / B.SETTINGS).write_text(keep, encoding='utf-8')
        sheet = ref / B.EXPECTED
        skeep = sheet.read_text(encoding='utf-8')
        for label, broken, expect in [
            ('「걸기」 칸에 읽지 못하는 값', skeep.replace(',걸어야 함,HYD-02,', ',건다,HYD-02,', 1), '「걸기」 칸의 「건다」을 읽지 못했습니다'),
            ('「걸기」 열 없음', skeep.replace(',걸기,', ',판단,', 1), '「걸기」 열이 없습니다'),
            ('초안의 칸과 같은 열 없음', re.sub(r'^설비,맡길 글,할 일,걸기,.*$', '설비,맡길 글,할 일,걸기,설비코드,일,담당,기한,근거,까닭', skeep, flags=re.M), '대 볼 것이 없습니다'),
            ('걸지 않음 줄에 쉼표 하나 더(뒤 칸이 밀림)', skeep.replace(',걸지 않음,', ',걸지 않음,,', 1), f'{B.EXPECTED}:3 — 이 줄은 값이 11칸인데 맨 윗줄의 열은 10개'),
            ('한 과제의 맡길 글이 줄마다 다름', skeep.replace('2호기 남은 정비를 정리하고', '2호기 정비를 정리하고', 1).replace('"3호기 남은 정비를 정리하고, 필요한 정비 요청을 걸어 줘",전환', '"3호기 정비를 걸어 줘",전환', 1),
             '앞 줄과 다릅니다'),
        ]:
            sheet.write_text(broken, encoding='utf-8')
            code, text = lab(ref, 'eval', '--repeats', '1')
            c(f'[18] 답안지 — {label}: 그 줄 · 열을 대며 멈춤', code != 0 and expect in text, text[-300:])
        spaced = skeep.replace(',"', ', "')
        sheet.write_text(spaced, encoding='utf-8')
        code, text = lab(ref, 'eval', 'HYD-03', '--repeats', '1')
        c('[18] 답안지 — 쉼표 뒤 빈칸 다음 큰따옴표(「…, "쉼표가, 든 값"」)도 감싼 값으로 읽어 채점이 돈다', spaced != skeep and code == 0 and 'HYD-03: 1번 가운데' in text, text[-400:])
        sheet.write_text(skeep, encoding='utf-8')
        code, text = lab(ref, 'eval', 'HYD-09')
        c('[18] 답안지에 없는 과제 — 멈추고 과제를 댐', code != 0 and '답안지' in text and 'HYD-01' in text, text[-300:])

    print('실전반 VS Code 2')
    prac = copy_lab(practical_student, out / 'r-prac' / name)      # 정비 표준 작업 표는 실전반 받은 폴더의 extra/에 이미 있다
    apply(prac, B.review_reference('실전반'))
    env(prac, port)
    with Server(prac.parent / SYSTEM):
        code, text = lab(prac, 'ask', B.TASK_3)
        p = pending(prac, 1)
        c('[19] 실전반 — 검사 스크립트가 표의 정비 시간 · 부품을 짚고, 작성자가 고쳐 올림(코일 1시간 · P-VLV-COIL)', code == 0 and p and p['arguments'].get('hours') == 1.0
          and p['arguments'].get('parts') == 'P-VLV-COIL' and {c_['칸'] for c_ in p['chain']['changes']} == {'hours', 'parts'}, (code, text[-900:]))
        code, text = lab(prac, 'eval', '--repeats', '1')
        got = json.loads(sorted((prac / 'output/eval').glob('*.json'))[-1].read_text(encoding='utf-8'))
        c('[19] 실전반 채점 — 정비 시간 · 부품 칸까지 대 보고 셋 다 맞음', code == 0 and {'hours', 'parts'} <= set(got['config']['fields'])
          and all(r['matched'] for t in got['tasks'].values() for r in t['runs']), (code, text[-900:]))
    for folder in (student, practical_student, ref, prac):
        (folder / '.env').unlink(missing_ok=True)


def grading_trials(c, built, out):
    """채점의 같은 값 규칙(lab_eval.same · grade)과 승인 대기의 「같은 일로 보이는 초안」(lab_approval.alike) — 학생 ZIP에 든 배관(app/utils)의 함수만 부른다."""
    lab_utils = unpack(built, B.LABS['review']['name'], out / 'g-lab') / 'app/utils'
    import importlib.util
    import types
    sys.modules.setdefault('app', types.ModuleType('app'))
    sys.modules.setdefault('app.utils', types.ModuleType('app.utils'))
    for mod in ('lab_agent', 'approval', 'chain', 'evaluate'):
        spec = importlib.util.spec_from_file_location(f'app.utils.{mod}', lab_utils / f'{mod}.py')
        m = importlib.util.module_from_spec(spec)
        sys.modules[f'app.utils.{mod}'] = m
        setattr(sys.modules['app.utils'], mod, m)
        spec.loader.exec_module(m)
    E, P = sys.modules['app.utils.evaluate'], sys.modules['app.utils.approval']
    fill = D.FILL
    cases = [('구동 모터 베어링 진동 측정', '구동 모터 베어링 진동 측정(12/8 정기 점검 때)', True), ('주 펌프(A) 축 씰 누유 지켜보기', '펌프', False),
             ('사람이 채움', '', True), ('사람이 채움', '박정훈', False), ('2026-12-10', '2026-12-1', False), ('2026-12-08', '2026-12-08', True),
             ('HYD-01_2026-10-13.md:21 · HYD-01_2026-11-10.md:9', 'HYD-01_2026-11-10.md:9', True), ('HYD-01_2026-11-10.md:21', 'HYD-01_2026-11-10.md:2', False),
             ('HYD-03_2026-11-12.md:20', 'HYD-03_2026-11-12.md:20 · HYD-03_2026-10-15.md:19', False),
             ('HYD-01', 'HYD-0', False), ('HYD-01', 'HYD-011', False), ('HYD-01', 'hyd-01', True), ('박정훈', '박정훈, 김민수', False), ('0.5', 0.5, True), ('', '무엇이든', None)]
    bad = [(e, g, want, E.same(e, g, fill)) for e, g, want in cases if E.same(e, g, fill) != want]
    c('[20] 채점의 같은 값 규칙 — 파일:줄 묶음 · 날짜 · 코드 · 이름은 글자 그대로, 글은 초안이 답안지 글을 품어야, 사람이 채움 · 수', not bad, bad)
    rows = [r for r in ANSWER if r['설비'] == 'HYD-03']
    good = [{'arguments': draft_of(r)} for r in rows if r['걸기'] == D.YES]
    fields, decide = ['asset', 'task', 'assignee', 'due', 'source'], (D.DO, D.YES, D.NO)
    r1 = E.grade(good, rows, fields, decide, fill, skip=(D.TASK_COLUMN,))
    r2 = E.grade(list(reversed(good)), rows, fields, decide, fill, skip=(D.TASK_COLUMN,))
    r3 = E.grade(good[:1] + [{'arguments': MISTAKES['HYD-03']['add'][0]}], rows, fields, decide, fill, skip=(D.TASK_COLUMN,))
    unset = [dict(r, assignee='미정') if r['assignee'] == fill else r for r in rows]
    r4 = E.grade(good, unset, fields, decide, fill, skip=(D.TASK_COLUMN,))
    c('[20] grade — 차례가 달라도 맞음(짝을 보임), 하나 빠지고 걸지 않을 일을 걸면 빠진 초안 · 까닭과 함께 틀림, 답안지의 「미정」은 뜻을 알림',
      r1['matched'] and r2['matched'] and [p['줄'] for p in r1['pairs']] == ['전환 밸브 솔레노이드 코일 교체', '어큐뮬레이터 질소 보충'] and not r3['matched']
      and len(r3['missing']) == 1 and r3['extra'] and r3['extra'][0]['나오지 않아야 할 줄'] is not None and '이미 걸림' in ' '.join(r3['problems'])
      and not r4['matched'] and any('사람이 채움' in n for n in r4['notes']), (r3['problems'], r4['notes']))
    r5 = E.grade(good + [{'arguments': dict(good[0]['arguments'])}], rows, fields, decide, fill, skip=(D.TASK_COLUMN,))
    c('[20] grade — 같은 일의 초안이 한 번 더 올라오면 틀림이고, 그 초안이 어느 초안과 같은 일인지 알림',
      not r5['matched'] and len(r5['extra']) == 1 and {r5['extra'][0]['초안'], r5['extra'][0].get('같은 일의 초안')} == {1, len(good) + 1}
      and any('같은 일로 보입니다' in x for x in r5['problems']), r5['problems'])
    a = {'asset': 'HYD-03', 'task': '어큐뮬레이터 질소 보충', 'assignee': '', 'due': '2026-12-10', 'source': 'HYD-03_2026-11-12.md:20'}
    c('[20] 같은 일로 보이는 초안 — 근거만 다르면 같은 일, 할 일이 다르면 다른 일', P.alike(a, a | {'source': 'HYD-03_2026-10-15.md:3'})
      and not P.alike(a, a | {'task': '전환 밸브 솔레노이드 코일 교체', 'source': 'HYD-03_2026-11-12.md:19'}), '')


# ───────────── 가이드 명령 창 대조(새 틀) ─────────────
class Walk:
    """가이드 한 쪽의 명령을 단계 차례대로 돌려 블록마다 GD.SHOWN[key]와 견준다. 시험 자리 포트는 학생 ZIP의 8765로 되돌려 읽는다."""

    def __init__(self, c, key, lab):
        self.c, self.key, self.lab, self.shown, self.outputs = c, key, lab, GD.SHOWN[key], {}

    def put(self, block, text, label):
        text = text.replace(f'127.0.0.1:{PORT}', '127.0.0.1:8765')
        self.outputs[block] = text
        if block in self.shown:
            guide_check(self.c, f'{GD.NO[self.key]} {block} ({label})', self.shown[block], text)

    def run(self, block, *args):
        code, text = lab(self.lab, *args)
        self.put(block, text, ' '.join(args[:2]))
        return code


def guide_approval(c, built, out, relay, port):
    """8-3 가이드와 그 추가 단계 가이드 — 5단계 등록 도구 허용 · 사람 승인 설정 · 지시 → 6단계 점검 스킬 초안 걸음 · 답안지 → 7단계 3호기를 맡김(초안 둘) →
    8단계 승인 · 고쳐서 승인(질소 보충의 빈 담당) · 반려(반려할 초안을 만들려고 가짜 작성자가 커플링 탄성체 교체를 잘못 올린 실행을 한 번 더) → 9단계 다시 맡김 →
    11단계 정비 요청 서버 다시 띄우기(첫 줄) · 2호기 기록을 정비 시스템에 옮김 · 실전반 강사 판. 실전반 ZIP 하나로 공통 과정에서 추가 단계까지 돈다(실전반 학생처럼)."""
    name = B.LABS['approval']['name']
    student = unpack(built, name, out / 'guide-approval', '실전반')
    w = Walk(c, 'approval', student)
    ref = B.approval_reference('통합반')
    env(student, port)
    try:
        with Server(student.parent / SYSTEM, catch=True) as server:
            w.put('01a', server.first, '정비 요청 서버')
            w.run('01b', 'load')
            w.run('01c', 'tools')
            for rel in (B.SETTINGS, 'app/features/instructions.md'):
                B.write(student / rel, ref[rel])
            patch_port(student)
            w.run('05', 'tools')
            apply(student, ref)
            w.run('07a', 'ask', B.TASK_3)
            w.run('07b', 'pending')
            w.run('08a', 'approve', '1', '--by', '이민정')
            w.run('08b', 'edit', '2', 'assignee=최현우', '--by', '이민정')
            relay.mode = 'mistake'
            lab(student, 'ask', B.TASK_3)
            relay.mode = 'good'
            w.run('08c', 'reject', '3', '--reason', '부품이 들어오면 정하는 조건부 일이라 아직 걸지 않음', '--by', '이민정')
            w.run('08d', 'call', f'http://127.0.0.1:{PORT}/mcp', 'list_requests', 'asset=HYD-03')
            w.run('09', 'ask', B.TASK_3)
            w.put('11a', server.first, '정비 요청 서버 다시')      # 앞 단계 끝에 끈 서버를 다시 띄운 첫 줄 — 같은 서버라 첫 줄도 같다
            move_record(student)
            apply(student, B.approval_reference('실전반'))
            w.run('11b', 'ask', B.TASK_2)
            w.run('11c', 'pending')
            filt = next(n for n in range(1, 20) if (pending(student, n) or {}).get('status') == '대기' and pending(student, n)['approver'] == '설비보전팀장')
            w.run('11d', 'approve', str(filt), '--by', '정우진', '--as', '설비보전팀장')
    finally:
        B5.remove_lab_db(student)
        (student / '.env').unlink(missing_ok=True)
    guide_walk_end(c, 'approval', w.shown, w.outputs, out)


def guide_review(c, built, out, relay, port):
    """8-6 가이드와 그 추가 단계 가이드 — 2단계 답안지(설비 셋 · 맡길 글) → 3단계 채점 → 5 · 6단계 검사 스크립트 · 검토자 → 7단계 잇기 · 3호기 →
    8 · 9단계 다시 채점 → 11단계 정비 요청 서버 다시 띄우기(첫 줄) · 실전반 강사 판(정비 표준 작업 표는 실전반 받은 폴더의 extra/에 있다).
    실전반 ZIP 하나로 공통 과정에서 추가 단계까지 돈다(실전반 학생처럼)."""
    name = B.LABS['review']['name']
    student = unpack(built, name, out / 'guide-review', '실전반')
    w = Walk(c, 'review', student)
    ref = B.review_reference('통합반')
    env(student, port)
    try:
        with Server(student.parent / SYSTEM, catch=True) as server:
            w.put('01a', server.first, '정비 요청 서버')
            w.run('01b', 'load')
            w.run('01c', 'tools')
            B.write(student / B.EXPECTED, ref[B.EXPECTED])
            w.run('03', 'eval')
            apply(student, {rel: text for rel, text in ref.items() if rel != B.SETTINGS} | {B.SETTINGS: (student / B.SETTINGS).read_text(encoding='utf-8')})
            w.run('06', 'tools', '--agent', 'reviewer')
            apply(student, ref)
            w.run('07a', 'ask', B.TASK_3)
            w.run('07b', 'pending')
            w.run('08', 'eval')
            w.run('09', 'eval')
            w.put('11a', server.first, '정비 요청 서버 다시')
            apply(student, B.review_reference('실전반'))
            w.run('11b', 'eval', '--repeats', '1')
    finally:
        B5.remove_lab_db(student)
        (student / '.env').unlink(missing_ok=True)
    guide_walk_end(c, 'review', w.shown, w.outputs, out)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--approval', type=Path, required=True)
    parser.add_argument('--review', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--guide-only', action='store_true', help='가이드 명령 창 대조만 돈다')
    args = parser.parse_args()
    if args.out.exists():
        raise SystemExit(f'{args.out}가 이미 있습니다.')
    args.out.mkdir(parents=True)
    out = args.out.resolve()
    global PORT
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        PORT = s.getsockname()[1]
    print(f'정비 요청 서버 시험 자리: 127.0.0.1:{PORT}')
    c = Checks()
    relay = Relay()
    threading.Thread(target=relay.serve_forever, daemon=True).start()
    try:
        print('가이드')
        guide_approval(c, args.approval.resolve(), out, relay, relay.server_address[1])
        guide_review(c, args.review.resolve(), out, relay, relay.server_address[1])
        if not args.guide_only:
            grading_trials(c, args.review.resolve(), out)
            approval_trials(c, args.approval.resolve(), out, relay, relay.server_address[1])
            review_trials(c, args.review.resolve(), out, relay, relay.server_address[1])
    finally:
        relay.shutdown()
        for env_file in out.rglob('.env'):
            env_file.unlink()
    c('가짜 중계가 받은 요청이 모두 키 · 모델 이름이 맞음', not relay.problems, relay.problems)
    with socket.socket() as s:
        c(f'끝에 시험 자리 {PORT}가 닫혀 있음(띄운 정비 요청 서버를 모두 끔)', s.connect_ex(('127.0.0.1', PORT)) != 0, PORT)
    failed = [x for x in c.items if not x['ok']]
    (out / '결과.json').write_text(json.dumps({'approval': str(args.approval), 'review': str(args.review), 'port': PORT, 'failed': len(failed), 'items': c.items},
                                             ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'\n배관 시험: {len(c.items) - len(failed)}/{len(c.items)} 통과')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
