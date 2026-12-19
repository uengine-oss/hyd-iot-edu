"""6회차 VS Code 1 랩(skill-agent-lab)의 배관 시험 — 수업 모델 대신 이 PC의 가짜 중계가 답한다(돈이 들지 않는다). 모델이 판단을 잘하는지가 아니라,
스킬 자리 · 스킬 펼치기 · 그 스킬의 결과의 형식 · 점검 일 맡기기 · 정비팀 에이전트 · 완성본의 길이 설계대로 도는지를 본다.

    PYTHONUTF8=1 .venv314/Scripts/python.exe workspace/강의제작/제작도구/실습시작/reference/session6_skill_trials.py --built <생성기 --dest 폴더> --out <작업 아래 새 폴더>

--built는 생성기 --dest 폴더 — 그 안 통합반/ · 실전반/에 그 과정의 실습 ZIP이 있다(build_session6_projects 머리). 시작본 · 강사 판은 통합반 ZIP으로, 가이드 명령 창 대조와
실전반 강사 판 · 실전반 완성본은 실전반 ZIP으로 돈다(실전반 학생은 그 ZIP 하나로 공통 과정과 추가 단계를 잇는다 — 공통 과정의 파일은 same_zip이 두 반에서 같게 묶는다).
- 시작본(통합반 학생이 받는 그대로): 도구 목록이 5회차 도구 넷 + 스킬 펼치기, 정비팀 에이전트는 스킬 펼치기 하나, 지시 뒤에 이웃 스킬 둘의 목록이 붙는지.
  경보를 맡기면(가짜 중계는 맞는 스킬이 없으니 펼치지 않는다) 5회차처럼 app/features의 결과의 형식 · 결과 코드로 담기는지.
- 강사 판(reference): 경보 다섯 — 경보 스킬을 펼친 걸음이 실행 기록 앞쪽에 「스킬 자리」 표시와 함께 남고, 결과가 경보 스킬 폴더의 형식 · 결과 코드로 담기는지.
  점검 일 1호기 · 3호기와 정비팀 에이전트 3호기 — 점검 스킬을 펼치고 그 형식으로 담기며, 결과 화면에 펼친 스킬과 그 설비의 답안지 줄이 서는지.
- 검사가 잡는지: SKILL.md의 name이 폴더 이름과 다르면 그 파일을 대며 멈추는지, 스킬 폴더에 파이썬 프로그램이 생기면 그것을 돌리는 도구가 목록에 들어와 실제로 도는지.
- 완성본: 강사 판 폴더를 --from으로 생성기 completed를 불러, 새 폴더에서 키 없이 같은 결과인지(fresh_check).
- 두 반 판: 실전반 ZIP에서 실전반 몫을 뺀 것이 통합반 ZIP과 바이트까지 같은지(project_layout.same_zip), 실전반 ZIP의 랩 맨 위 extra/가 생성기 그대로이고
  extra/ 밖(랩 폴더 옆 가이드까지)에 새지 않았는지(extra_errors) · 규칙 파일 끝 줄이 extra 줄인지, 통합반 ZIP에는 extra/ · extra 줄 · 가이드의 extra 줄 · 추가 단계
  자료의 표식이 없는지(integrated_errors). 제공 코드가 extra/를 읽지 않는지 — 같은 강사 판을 얹은 통합반 ZIP 폴더와 실전반 ZIP 폴더에 같은 점검 일을 맡겨 가짜 중계가
  받은 요청(LLM에 보낸 글 전부)이 같은지 보고, extra 메모의 글을 LLM에 가는 지시에 섞은 사본은 그 대조가 잡는지 본다.
- 가이드(새 틀): 6-3 가이드 · 추가 단계 가이드의 명령 창에 실은 결과(session6_lab_guides.SHOWN['skill'])가 실제 출력인가 — 실전반 ZIP을 풀고 강사 판을
  가이드 단계 차례대로 넣어 같은 명령을 돌린다(guide_skill). 결과 줄은 글자 그대로, 「…」만인 줄은 줄인 자리, 줄 안의 「…」는 그 자리만 아무 글이다
  (Codex가 지은 스킬 · 도구 이름이나 LLM에 따라 다른 값). 블록마다 줄 하나씩 일부러 바꾼 판도 넣어 모두 잡는지 본다. 돌린 출력은 <out>/가이드_출력.json.
  --guide-only면 이것만 돈다.
결과: <out>/결과.json. 띄운 랩 DB 컨테이너는 끝에 지운다.
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import argparse
import csv
import io
import json
import re
import shutil
import sys
import threading
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import build_session6_projects as B      # noqa: E402
import build_session5_projects as B5     # noqa: E402
import data_session6 as D6               # noqa: E402
import session6_lab_guides as GD         # noqa: E402
from project_layout import integrated_errors, same_zip     # noqa: E402

KEY = 'sk-session6test-0123456789abcdef'
MODEL = 'coding'
QUERY = 'MATCH (f:FailureMode)<-[:CAUSES]-(c:Cause) RETURN f.id AS failure_mode, c.id AS cause, c.name AS name'
SKILL_LINE = re.compile(r'^- ([a-z0-9-]+): (.+)$', re.M)


class Relay(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self):
        super().__init__(('127.0.0.1', 0), Handler)
        self.count, self.problems, self.seen, self.bodies = 0, [], [], []


def answer_for(message):
    """점검 일 — 강사 답안지에서 그 설비 줄로 결과의 형식대로 답한다(가짜 중계가 판단을 흉내 내지 않는다 — 배관이 담고 견주는지만 본다)."""
    asset = re.search(r'\(설비 ([A-Z0-9-]+)\)', message).group(1)
    rows = [r for r in csv.DictReader(io.StringIO(B.inspection_answer())) if r['설비'] == asset]
    return {'설비': asset, '남은 정비': [{k: r[k] for k in ('할 일', '담당', '기한', '조건', '원문')} for r in rows], '끝나서 뺀 일': '없음', '확인하지 못한 것': '없음', '사람이 정할 것': '없음'}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        self.server.count += 1
        if self.headers.get('Authorization') != 'Bearer ' + KEY or body.get('model') != MODEL:
            self.server.problems.append('키나 모델 이름이 다름')
            return self.send(401, {'error': {'message': 'bad key', 'type': 'auth_error'}})
        messages = body['messages']
        system, user = messages[0]['content'], messages[1]['content']
        self.server.seen.append(system)
        self.server.bodies.append(json.dumps(messages, ensure_ascii=False, sort_keys=True))      # LLM에 간 글 전부 — extra/를 뺀 사본과 견준다
        tools = [t['function']['name'] for t in body.get('tools', [])]
        listed = dict(SKILL_LINE.findall(system.split('## 쓸 수 있는 스킬', 1)[1])) if '## 쓸 수 있는 스킬' in system else {}
        step = sum(1 for m in messages if m['role'] == 'assistant') + 1
        if user.startswith('점검 기록 두 건'):
            want = 'inspection-followup'
            plan = ([('open_skill', {'name': want})] if want in listed else []) + [
                ('run_skill_script', {'name': want, 'script': 'scripts/overdue.py', 'args': ['2026-11-24', '11/20', '12/8 정기 점검 때', '미정']})]
            got = answer_for(user)
            if 'run_skill_script' in tools:
                for row in got['남은 정비']:
                    row['기한 지남'] = {'11/20': '4일 지남', '12/8 정기 점검 때': '아님'}.get(row['기한'], '')
            final = json.dumps(got, ensure_ascii=False)
            if '정비팀의 에이전트' in system:      # 실제 LLM이 흔히 내는 꼴 — 설명 글 사이에 JSON 상자 하나(배관이 상자를 읽고 상자 밖 글을 알리는지)
                final = f'정리했습니다.\n\n```json\n{final}\n```\n\n참고: 가짜 중계의 덧붙인 글.'
        else:
            fields = dict(re.findall(r'^- (\w+): (.+)$', user, re.M))
            asset, at = fields.get('asset', ''), fields.get('time', '')
            want = 'cooler-alarm-response'
            plan = ([('open_skill', {'name': want})] if want in listed else []) + [
                ('run_graph_query', {'query': QUERY}),
                ('compare_evidence', {'asset': asset, 'alarm_time': at, 'evidence_id': 'evd:cooler-fouling-ce-low'}),
                ('judge_actions', {'asset': asset, 'alarm_time': at})]
            final = json.dumps({'원인': f'가짜 중계 — 경보 {fields.get("alarm_id")}', '추천 조치': '가짜', '다른 선택지와 고른 이유': '가짜',
                                '사람이 정할 것': '가짜', '확인하지 못한 것': '없음'}, ensure_ascii=False)
        plan = [p for p in plan if p[0] in tools]
        if step <= len(plan):
            name, args = plan[step - 1]
            message = {'role': 'assistant', 'content': None, 'tool_calls': [{'id': f'call_{step}', 'type': 'function',
                                                                            'function': {'name': name, 'arguments': json.dumps(args, ensure_ascii=False)}}]}
            finish = 'tool_calls'
        else:
            message, finish = {'role': 'assistant', 'content': final}, 'stop'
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


class Checks:
    def __init__(self):
        self.items = []

    def __call__(self, name, ok, detail=''):
        self.items.append({'name': name, 'ok': bool(ok), 'detail': '' if ok else str(detail)[:800]})
        print(('  통과 ' if ok else '  실패 ') + name + ('' if ok else f' — {str(detail)[:400]}'), flush=True)
        return ok


def trace(folder, name):
    p = Path(folder) / 'output/trace' / f'{name}.json'
    return json.loads(p.read_text(encoding='utf-8')) if p.is_file() else None


def first_tool(t):
    for s in t['steps']:
        for r in s.get('tool_runs', []):
            return r
    return None


def zip_of(built, course, name):
    """생성기 --dest 폴더에서 그 과정의 실습 ZIP(<built>/<과정>/<랩>.zip)."""
    return Path(built) / course / f'{name}.zip'


def unzip(built, course, name, where):
    """그 과정의 실습 ZIP을 where에 푼다 → 랩 폴더."""
    with zipfile.ZipFile(zip_of(built, course, name)) as z:
        z.extractall(where)
    return Path(where) / name


def course_checks(c, G, key, built, integrated, practical):
    """두 반 판 — 두 실습 ZIP의 견줌(same_zip), 실전반 받은 폴더의 extra/ · extra 줄(extra_errors), 통합반 받은 폴더에 실전반 몫이 없음(integrated_errors).
    6회차 두 랩과 8회차 두 랩이 같이 쓴다(G = 그 회차 생성기, extra_errors는 6회차 생성기 한 곳). 실전반 몫이 없는 랩(6회차 mcp)은 두 ZIP이 그대로 같고 두 폴더 모두 extra/가 없다."""
    name = G.LABS[key]['name']
    try:
        same_zip(zip_of(built, '실전반', name), zip_of(built, '통합반', name), name, G.share(key))
        differ = None
    except ValueError as exc:
        differ = exc
    c(f'{name} 두 반 실습 ZIP — 실전반 ZIP에서 실전반 몫을 뺀 것이 통합반 ZIP과 바이트까지 같음(same_zip)', differ is None, differ)
    files = G.extra_files(key)
    found = B.extra_errors(practical, files, G.EXTRA_MARKS[key], G.LABS[key]['siblings'])
    rules = (practical / 'AGENTS.md').read_text(encoding='utf-8').rstrip('\n').split('\n')
    c(f'{name} 실전반 받은 폴더 — extra/가 생성기 그대로이고 extra/ 밖(받은 원자료 · 앱 · 규칙 · 랩 폴더 옆 가이드 · 옆 폴더)에 새지 않았고 제공 코드가 extra/를 '
      '가리키지 않음(extra_errors), 규칙 파일 끝 줄은 ' + ('extra 줄' if files else 'extra 줄이 아님(실전반 몫 없음)'),
      not found and all((practical / rel).is_file() for rel in files) and (rules[-1] == B.EXTRA_RULE) == bool(files), (found, rules[-1]))
    left = integrated_errors(integrated, G.share(key), G.EXTRA_MARKS[key])
    rules = (integrated / 'AGENTS.md').read_text(encoding='utf-8')
    c(f'{name} 통합반 받은 폴더 — extra/ · 규칙 파일의 extra 줄 · 가이드 폴더 표의 extra 줄 · 추가 단계 자료의 표식이 없음(integrated_errors)',
      not left and not (integrated / B.EXTRA_FOLDER).exists() and B.EXTRA_RULE not in rules, left)


def env(folder, port):
    B.write(Path(folder) / '.env', f'OPENAI_BASE_URL=http://127.0.0.1:{port}/v1\nLLM_API_KEY={KEY}\nLLM_MODEL={MODEL}\n')


# ───────────── 가이드 명령 창 대조(6 · 8회차 시험이 같이 쓴다) ─────────────
def line_ok(want, got):
    """가이드 한 줄과 실제 한 줄 — 「…」가 없으면 글자 그대로, 있으면 「…」 자리만 아무 글(Codex가 지은 이름 · LLM에 따라 다른 값)이고 나머지는 그대로."""
    return got == want if '…' not in want else re.fullmatch('.*'.join(map(re.escape, want.split('…'))), got) is not None


def shown_in(shown, text):
    """가이드 명령 창의 결과가 실제 출력에 그 차례로 있는가 → 찾지 못한 가이드 줄(다 찾으면 None). 「…」만인 줄은 줄인 자리(몇 줄이든)."""
    lines, i = text.splitlines(), 0
    for want in shown.split('\n'):
        if want == '…':
            continue
        while i < len(lines) and not line_ok(want, lines[i]):
            i += 1
        if i == len(lines):
            return want
        i += 1
    return None


def altered(shown):
    """일부러 틀린 판들 — 「…」 아닌 줄마다 하나씩: 숫자가 든 줄은 마지막 수에 1을 더하고, 숫자가 없는 줄은 셋째 자리에 글자 하나를 끼운다.
    줄 하나만 틀려도 대조가 잡아야 그 줄을 잰 것이다(같은 줄이 출력 뒤에 또 있어 못 잡으면 그 줄은 재지 못한 것)."""
    lines, out = shown.split('\n'), []
    for k, line in enumerate(lines):
        if line == '…':
            continue
        numbers = list(re.finditer(r'\d+', line))
        bad = (line[:numbers[-1].start()] + str(int(numbers[-1].group()) + 1) + line[numbers[-1].end():]) if numbers else line[:2] + '★' + line[2:]
        out.append('\n'.join(lines[:k] + [bad] + lines[k + 1:]))
    return out


def guide_check(c, label, shown, text):
    """명령 창 한 블록 — 실제 출력에 그 차례로 있고, 줄 하나씩 일부러 바꾼 판은 모두 잡는가."""
    missing = shown_in(shown, text)
    loose = [v for v in altered(shown) if shown_in(v, text) is None]
    return c(f'가이드 {label} 명령 창 — 실제 출력에 그 차례로 있음 · 줄마다 일부러 바꾼 판은 잡음', missing is None and not loose,
             f'찾지 못한 줄 「{missing}」 — 실제 출력 끝: {text[-700:]}' if missing else f'일부러 바꾼 판을 잡지 못함: {loose[:1]}')


def guide_walk_end(c, key, shown, outputs, out):
    """돌린 출력을 남기고, 가이드에 실은 블록(shown)과 돌린 블록이 같은 이름인지 본다 — 가이드에 실었는데 시험이 돌리지 않은 블록이 없어야 한다."""
    path = out / '가이드_출력.json'
    kept = json.loads(path.read_text(encoding='utf-8')) if path.is_file() else {}
    path.write_text(json.dumps(kept | {key: outputs}, ensure_ascii=False, indent=1), encoding='utf-8')
    c(f'가이드 {key} — 명령 창 블록 이름 = 이 시험이 돌린 명령', set(shown) == set(outputs), (sorted(shown), sorted(outputs)))


def guide_skill(c, built, out, port):
    """6-3 가이드와 그 추가 단계 가이드의 명령 창 결과(GD.SHOWN['skill'])를 실제 출력과 견준다 — 실전반 ZIP을 풀고(실전반 학생처럼 공통 과정에서 추가 단계까지
    한 폴더로) 강사 판을 단계 차례대로 넣는다. 3단계 경보 스킬로 옮김(점검 일은 아직) → 6단계 답안지 · 점검 스킬 → 12단계 실전반 강사 판(추가 단계 자료는
    실전반 ZIP의 extra/에 처음부터 있다). 공통 과정의 명령 · 제공 코드는 통합반 ZIP과 같다(same_zip)."""
    name = B.LABS['skill']['name']
    lab = unzip(built, '실전반', name, out / 'guide-skill')
    shown, outputs = GD.SHOWN['skill'], {}

    def run(key, *args):
        code, text = B5.run_lab(lab, *args)
        outputs[key] = text
        if key in shown:
            guide_check(c, f'6-3 {key} ({" ".join(args[:3])})', shown[key], text)
        return code

    def put(files):
        for p in B.student_paths(lab):
            p.unlink()
        for rel, text in files.items():
            B.write(lab / rel, text)

    ref = B.skill_reference('통합반')
    try:
        env(lab, port)
        run('01', 'load')
        run('02', 'inspect', 'HYD-01', '--no-open')      # 나누기 전 — 받은 그대로의 에이전트에게 점검 기록을 맡긴다(가이드 3단계 첫 명령)
        put({rel: text for rel, text in ref.items() if 'inspection-followup' not in rel} | {'app/features/' + D6.INSPECTION_EXPECTED_FILE: D6.INSPECTION_EXPECTED_BLANK})
        run('03', 'agent', 'all', '--no-open')
        put(ref)
        run('06', 'inspect', 'HYD-01', '--no-open')
        run('07', 'inspect', 'HYD-01', '--no-open')
        run('08', 'inspect', 'HYD-03', '--no-open')
        run('09a', 'inspect', 'HYD-02', '--no-open')
        run('09b', 'inspect', 'HYD-02', '--no-open')
        run('09c', 'inspect', 'HYD-01', '--no-open')
        run('09d', 'agent', '1', '--no-open')
        run('10', 'inspect', 'HYD-02', '--agent', 'maintenance_team', '--no-open')
        run('11', 'inspect', 'HYD-01', '--no-open')
        put(B.skill_reference('실전반'))
        run('12', 'inspect', 'HYD-01', '--no-open')
    finally:
        B5.remove_lab_db(lab)
        (lab / '.env').unlink(missing_ok=True)
    guide_walk_end(c, 'skill', shown, outputs, out)


def trials(built, out, guide_only=False):
    c = Checks()
    relay = Relay()
    threading.Thread(target=relay.serve_forever, daemon=True).start()
    port = relay.server_address[1]
    if guide_only:
        try:
            print('가이드')
            guide_skill(c, built, out, port)
        finally:
            relay.shutdown()
        return c
    name = B.LABS['skill']['name']
    student = unzip(built, '통합반', name, out / 'student')
    student_practical = unzip(built, '실전반', name, out / 'student-practical')
    ref = out / 'ref' / name
    try:
        print('가이드')
        guide_skill(c, built, out, port)
        print('시작본')
        code, text = B5.run_lab(student, 'tools')
        names = [s['function']['name'] for s in json.loads((student / 'output/tools.json').read_text(encoding='utf-8'))]
        c('시작본 도구 목록 = 5회차 도구 넷 + 스킬 펼치기', code == 0 and names == B.LABS['skill']['tools'] and '스킬 자리' in text, (code, names, text[-400:]))
        code, text = B5.run_lab(student, 'tools', '--agent', 'maintenance_team')
        names = [s['function']['name'] for s in json.loads((student / 'output/tools.json').read_text(encoding='utf-8'))]
        c('정비팀 에이전트 도구 목록 = 스킬 펼치기 하나', code == 0 and names == ['open_skill'], (code, names))
        code, text = B5.run_lab(student, 'inspect', 'HYD-01', '--no-open')
        c('키 없이 inspect — 부르지 않고 키 넣는 법 · 완성본 ZIP 이름을 알림', code == 2 and 'skill-agent-lab-completed.zip' in text, text[-400:])
        code, text = B5.run_lab(student, 'inspect', 'HYD-04', '--no-open')
        c('기록이 없는 설비 — 있는 설비를 대며 멈춤', code != 0 and 'HYD-01' in text and 'HYD-03' in text, text[-400:])
        env(student, port)
        code, text = B5.run_lab(student, 'load')
        c('시작본 load', code == 0, text[-400:])
        relay.seen.clear()
        code, text = B5.run_lab(student, 'agent', '4', '--no-open')
        t = trace(student, 'alarm-4')
        c('시작본 경보 4 — 지시 뒤에 이웃 스킬 둘의 목록이 붙음', relay.seen and '- pm-schedule-planning:' in relay.seen[0]
          and '- spare-purchase-planning:' in relay.seen[0] and '## 결과의 형식 (app/features/result_fields.json)' in relay.seen[0], relay.seen[:1])
        c('시작본 경보 4 — 맞는 스킬이 없어 펼치지 않고, 5회차처럼 app/features의 형식 · 결과 코드로 담김', code == 0 and t and first_tool(t)['tool'] == 'run_graph_query'
          and not t['result']['problems'] and '근거' in t['result']['values'] and 'format_file' not in t['result'], (code, text[-600:], t and t.get('result')))
        B5.remove_lab_db(student)
        (student / '.env').unlink(missing_ok=True)

        print('두 반 판')
        course_checks(c, B, 'skill', built, student, student_practical)
        c('실전반 받은 폴더에 아침 담당 메모(추가 단계 자료)가 extra/에 있음', (student_practical / B.EXTRA_FOLDER / D6.OVERDUE_MEMO_FILE).is_file(), '')

        print('강사 판')
        shutil.copytree(student, ref, ignore=shutil.ignore_patterns('__pycache__', 'output'))
        for p in B.student_paths(ref):
            p.unlink()
        for rel, text in B.skill_reference('통합반').items():
            B.write(ref / rel, text)
        env(ref, port)
        code, text = B5.run_lab(ref, 'load')
        c('강사 판 load', code == 0, text[-400:])
        relay.seen.clear()
        for alarm in B5.alarm_ids(ref):
            code, text = B5.run_lab(ref, 'agent', alarm, '--no-open')
            t = trace(ref, f'alarm-{alarm}')
            r = first_tool(t) if t else None
            c(f'강사 판 경보 {alarm} — 첫 걸음에 경보 스킬을 펼침(스킬 자리 표시)', code == 0 and r and r['tool'] == 'open_skill' and r.get('origin') == '스킬 자리'
              and '## 확인하는 차례' in r['result'] and '## 결과의 형식 (app/features/skills/cooler-alarm-response/result_fields.json)' in r['result'], (code, text[-500:]))
            c(f'강사 판 경보 {alarm} — 경보 스킬 폴더의 형식 · 결과 코드로 담김(근거는 코드가)', t and not t['result']['problems']
              and t['result'].get('format_file') == 'app/features/skills/cooler-alarm-response/result_fields.json' and t['result']['values'].get('근거', '').startswith('- '),
              t and t.get('result'))
        c('강사 판 — 지시에는 어느 일에서나 같은 몫과 스킬 목록만(경보 일의 형식이 지시에 붙지 않음)', relay.seen and '## 결과의 형식' not in relay.seen[0]
          and '- cooler-alarm-response:' in relay.seen[0] and '- inspection-followup:' in relay.seen[0], relay.seen[:1])
        for asset in ('HYD-01', 'HYD-03'):
            code, text = B5.run_lab(ref, 'inspect', asset, '--no-open')
            t = trace(ref, f'inspect-{asset}')
            r = first_tool(t) if t else None
            want = sum(1 for row in B.INSPECTION_ANSWER if row[0] == asset)
            c(f'강사 판 점검 {asset} — 점검 스킬을 펼치고 그 형식으로 담김, 답안지 줄 {want}개가 함께 남음',
              code == 0 and r and r['tool'] == 'open_skill' and r['arguments'] == {'name': 'inspection-followup'} and not t['result']['problems']
              and t['result'].get('format_file') == 'app/features/skills/inspection-followup/result_fields.json' and len(t['alarm']['expected']['rows']) == want,
              (code, text[-600:], t and t.get('result')))
            page = (ref / 'output/result.html').read_text(encoding='utf-8')
            c(f'강사 판 점검 {asset} — 결과 화면에 펼친 스킬 · 답안지 · 남은 정비 표', '펼친 스킬: inspection-followup' in page and '<h4>답안지</h4>' in page
              and '어큐뮬레이터' in page, page[:300])
        code, text = B5.run_lab(ref, 'inspect', 'HYD-02', '--no-open')
        c('강사 판 점검 HYD-02 — 답안지에 2호기 줄이 없다고 알림(10단계: 맞는지는 기록을 쓴 사람에게)',
          code == 0 and '이 일의 줄이 아직 없습니다 — 설비 HYD-02' in (ref / 'output/result.html').read_text(encoding='utf-8'), text[-400:])
        code, text = B5.run_lab(ref, 'inspect', 'HYD-03', '--agent', 'maintenance_team', '--no-open')
        t = trace(ref, 'inspect-HYD-03--maintenance_team')
        c('정비팀 에이전트 3호기 — 같은 점검 스킬을 펼치고 그 형식으로 담김(설명 글 사이의 JSON 상자를 읽고 상자 밖 글을 알림)', code == 0 and t and t['request'].get('agent') == 'maintenance_team'
          and first_tool(t)['arguments'] == {'name': 'inspection-followup'} and len(t['result']['problems']) == 1 and t['result']['problems'][0].startswith('마지막 답에 JSON 밖의 글이 함께 있어')
          and t['result']['values'].get('설비') == 'HYD-03' and [s['function']['name'] for s in t['request']['tools']] == ['open_skill'], (code, text[-600:], t and t.get('result')))
        c('정비팀 에이전트 — 정비팀 지시로 돎', '정비팀의 에이전트' in json.dumps(t['steps'][0]['sent'], ensure_ascii=False), '')

        print('제공 코드가 extra/를 읽지 않는지')
        memo = (student_practical / B.EXTRA_FOLDER / D6.OVERDUE_MEMO_FILE).read_text(encoding='utf-8')
        bodies = {}
        for label in ('통합반 ZIP', '실전반 ZIP', 'extra 글을 지시에 섞은 사본'):
            lab = ref if label == '통합반 ZIP' else out / 'extra-probe' / label / name
            if label == '실전반 ZIP':      # extra/가 든 실전반 받은 폴더에 같은 강사 판을 얹는다
                shutil.copytree(student_practical, lab, ignore=shutil.ignore_patterns('__pycache__', 'output', '.lab_connection.json'))
                for p in B.student_paths(lab):
                    p.unlink()
                for rel, text in B.skill_reference('통합반').items():
                    B.write(lab / rel, text)
                env(lab, port)
            elif lab != ref:
                shutil.copytree(ref, lab, ignore=shutil.ignore_patterns('__pycache__', 'output', '.lab_connection.json'))
                (lab / 'app/features/instructions.md').write_text((lab / 'app/features/instructions.md').read_text(encoding='utf-8') + '\n' + memo, encoding='utf-8')
            relay.bodies.clear()
            code, text = B5.run_lab(lab, 'inspect', 'HYD-01', '--no-open')
            bodies[label] = (code, list(relay.bodies))
        c('실전반 ZIP(extra/가 있음)에 같은 강사 판을 얹어 같은 점검 일을 맡겨도 LLM에 간 글이 통합반 ZIP과 바이트까지 같음(제공 코드는 extra/를 읽지 않는다)',
          bodies['통합반 ZIP'][0] == 0 and bodies['통합반 ZIP'][1] and bodies['실전반 ZIP'] == bodies['통합반 ZIP'], [(k, v[0], len(v[1])) for k, v in bodies.items()])
        c('대조가 잡는지 — extra 메모의 글을 지시에 섞은 사본은 LLM에 간 글이 달라짐', bodies['extra 글을 지시에 섞은 사본'][1] != bodies['통합반 ZIP'][1], '')

        print('검사가 잡는지')
        bad = ref / 'app/features/skills/inspection-followup/SKILL.md'
        keep = bad.read_text(encoding='utf-8')
        bad.write_text(keep.replace('name: inspection-followup', 'name: inspection-check', 1), encoding='utf-8')
        code, text = B5.run_lab(ref, 'inspect', 'HYD-01', '--no-open')
        c('SKILL.md의 name이 폴더 이름과 다르면 그 파일을 대며 멈춤', code != 0 and 'inspection-followup/SKILL.md' in text and '폴더 이름' in text, text[-400:])
        bad.write_text(keep, encoding='utf-8')
        prog = ref / 'app/features/skills/inspection-followup/scripts/days.py'
        B.write(prog, 'import sys\nfrom datetime import date\nprint((date.fromisoformat(sys.argv[1]) - date.fromisoformat(sys.argv[2])).days)\n')
        code, text = B5.run_lab(ref, 'tools')
        names = [s['function']['name'] for s in json.loads((ref / 'output/tools.json').read_text(encoding='utf-8'))]
        c('스킬 폴더에 프로그램이 생기면 그것을 돌리는 도구가 목록에 들어옴', code == 0 and names[-1] == 'run_skill_script', names)
        probe = ('import sys; sys.path.insert(0, "."); from app.utils import lab_agent, skills; lab_agent.configure("."); skills.start(None, None); '
                 'r = skills.run_skill_script("inspection-followup", "scripts/days.py", ["2026-11-24", "2026-11-20"]); print(r); '
                 'raise SystemExit(0 if r.get("stdout") == "4" and r.get("exit_code") == 0 else 1)')
        import subprocess
        p = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', probe], cwd=ref, capture_output=True, text=True, encoding='utf-8')
        c('스킬 프로그램 도구가 실제로 돌려 출력을 돌려줌', p.returncode == 0, p.stdout + p.stderr)
        shutil.rmtree(prog.parent)
        (ref / '.env').unlink(missing_ok=True)
        B5.remove_lab_db(ref)

        print('완성본')
        archive, log = B.completed(Path(built) / '통합반' / name, out / 'done', 'skill', '통합반', ref)
        c('완성본 — 지었고 새 폴더에서 키 없이 같은 결과(fresh_check)', archive.is_file() and all(x['같음'] for x in log['fresh']['실행'].values()), log.get('fresh'))
        c('완성본 — 수업 모델을 부르지 않음(답 기록에서만)', log['model_calls'] == 0, log['model_calls'])
        with zipfile.ZipFile(archive) as z:
            inside = z.namelist()
        c('완성본 — 스킬 둘 · 점검 답안지 · 정비팀 에이전트가 들어 있고 .env는 없음', all(any(n.endswith(x) for n in inside) for x in (
            'app/features/skills/cooler-alarm-response/SKILL.md', 'app/features/skills/inspection-followup/SKILL.md', 'app/features/inspection_expected.csv',
            'app/features/maintenance_team/agent.json')) and not any(n.endswith('/.env') for n in inside), inside[:10])
        with zipfile.ZipFile(archive) as z:
            agents = z.read(f'{name}/AGENTS.md').decode('utf-8')
        c('통합반 완성본 — 실전반 몫(extra/ · 규칙 파일의 extra 줄)이 없음', not any(n.startswith(f'{name}/{B.EXTRA_FOLDER}/') for n in inside) and B.EXTRA_RULE not in agents,
          [n for n in inside if '/extra/' in n])
        print('실전반 완성본')
        practical = out / 'practical' / name
        shutil.copytree(student_practical, practical, ignore=shutil.ignore_patterns('__pycache__', 'output'))      # 추가 단계 자료는 실전반 받은 폴더의 extra/에 이미 있다
        for p in B.student_paths(practical):
            p.unlink()
        for rel, text in B.skill_reference('실전반').items():
            B.write(practical / rel, text)
        env(practical, port)
        code, text = B5.run_lab(practical, 'load')
        c('실전반 강사 판 load', code == 0, text[-300:])
        for args in B.expand(B.COMPLETED_RUNS['skill'], practical):
            code, text = B5.run_lab(practical, *args, '--no-open')
            c(f'실전반 강사 판 {" ".join(args)}', code == 0, text[-500:])
        t = trace(practical, 'inspect-HYD-01')
        runs = [r for s in t['steps'] for r in s.get('tool_runs', [])] if t else []
        c('실전반 1호기 — 점검 스킬을 펼친 뒤 스킬의 계산 프로그램을 돌린 걸음이 남고, 기한 지남이 4일로 나옴', t and [r['tool'] for r in runs] == ['open_skill', 'run_skill_script']
          and '"지난 날수": 4' in runs[1]['result']['stdout'] and not t['result']['problems'], (t and runs, t and t.get('result')))
        (practical / '.env').unlink(missing_ok=True)
        B5.remove_lab_db(practical)
        archive, log = B.completed(Path(built) / '실전반' / name, out / 'done', 'skill', '실전반', practical)
        c('실전반 완성본 — 새 폴더에서 키 없이 같은 결과', archive.is_file() and all(x['같음'] for x in log['fresh']['실행'].values()), log.get('fresh'))
        with zipfile.ZipFile(archive) as z:
            inside, agents = z.namelist(), z.read(f'{name}/AGENTS.md').decode('utf-8')
        c('실전반 완성본 — 추가 단계 자료(extra/)와 규칙 파일의 extra 줄이 있음', f'{name}/{B.EXTRA_FOLDER}/{D6.OVERDUE_MEMO_FILE}' in inside and B.EXTRA_RULE in agents, inside[:10])
    finally:
        relay.shutdown()
        for folder in (student, student_practical, ref, out / 'practical' / name):
            if folder.exists():
                B5.remove_lab_db(folder)
                (folder / '.env').unlink(missing_ok=True)
        for env_file in (out / 'extra-probe').rglob('.env'):      # 견줌 사본의 시험 키 줄도 남기지 않는다
            env_file.unlink()
    c('가짜 중계가 받은 요청이 모두 키 · 모델 이름이 맞음', not relay.problems, relay.problems)
    return c


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--built', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--guide-only', action='store_true', help='가이드 명령 창 대조만 돈다')
    args = parser.parse_args()
    if args.out.exists():
        raise SystemExit(f'{args.out}가 이미 있습니다.')
    args.out.mkdir(parents=True)
    c = trials(args.built.resolve(), args.out.resolve(), args.guide_only)
    failed = [x for x in c.items if not x['ok']]
    (args.out / '결과.json').write_text(json.dumps({'built': str(args.built), 'failed': len(failed), 'items': c.items}, ensure_ascii=False, indent=1),
                                       encoding='utf-8')
    print(f'\n배관 시험: {len(c.items) - len(failed)}/{len(c.items)} 통과')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
