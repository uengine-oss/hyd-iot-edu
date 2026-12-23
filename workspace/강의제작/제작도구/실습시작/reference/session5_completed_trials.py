"""5회차 학생용 완성본(키 없이 도는 묶음 — 코딩랩 K-4)의 길을 돈 들이지 않고 시험한다 — 수업 모델 대신 이 PC의 가짜 중계가 도구를 실제로 부르는 답을 낸다.

    PYTHONUTF8=1 .venv314/Scripts/python.exe workspace/강의제작/제작도구/실습시작/reference/session5_completed_trials.py --built <생성기 --dest 폴더> --out <작업 아래 새 폴더>

- --built는 build_session5_projects.py … --dest로 지은 폴더(통합반/ · 실전반/ 아래 cause-agent-lab · handover-agent-lab — 실전반 판만 추가 단계 자료가 그 안 extra/에)다.
  랩 · 과정마다 그 과정 판 학생 폴더로 「녹화를 끝낸 학생 폴더」 흉내(source)를 짓는다: 사본에 강사 판 기능 파일을 얹고, .env를 가짜 중계로 채워 학생이 완성본에서 밟는 길
  (생성기 student_path — 걸음 한도를 줄이고, 기준을 60으로 바꿨다 되돌리고, 실전반은 add-unit까지)을 통째로 돌린다.
  가짜 중계는 걸음 1에 그래프 쿼리(ORDER BY 없이 여러 줄이 오는 쿼리 — 같은 쿼리면 랩 DB가 줄 차례를 매번 같게 주는지가 키 없는 완성본의 전제다), 걸음 2에 값 도구,
  판단 기능 도구가 목록에 있으면 걸음 3에 그것을 부르고, 끝에 도구 없이 글로 답한다.
- 그 source로 build_session5_projects.completed(--from과 같은 길)를 불러 완성본 ZIP을 짓는다. 생성기가 새 폴더에 풀어 키 없이 같은 실행을 다시 돌려 견준다(fresh_check).
  여기서는 그 결과에 더해, 완성본에 .env가 없고 답 기록이 실행 기록이 쓴 것뿐이며 수업 모델을 한 번도 부르지 않았는지, 통합반 완성본에는 실전반 몫(extra/ · 규칙 파일의
  extra 줄 · add-unit · new_unit)이 없고 실전반 완성본에는 extra/가 있는지 본다.
- 검사가 잡는지: 완성본 ZIP에서 답 기록 하나를 일부러 뺀 사본으로 fresh_check를 부르면 멈춰야 하고, 다른 과정 판 폴더로 완성본을 지으려 하면 멈춰야 한다.
- 이 시험의 통과는 「완성본의 길(답 기록 싣기 · 가지치기 · 새 폴더에서 키 없이 같은 결과)」까지다. 수업 모델의 실제 답을 실은 완성본은(유료)
  생성기 --completed --from <녹화 · 시험 한 바퀴를 끝낸 폴더> [--key-file …]로 짓는다.
결과: <out>/결과.json(항목마다 통과 · 실패), 띄운 랩 DB 컨테이너는 생성기 remove_lab_db로 지운다.
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import argparse
import json
import re
import shutil
import sys
import threading
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import build_session5_projects as B      # noqa: E402

KEY = 'sk-completedtest-0123456789abcdef'     # 가짜 중계만 받는 시험 키(실제 키가 아니다)
MODEL = 'coding'
QUERY = 'MATCH (f:FailureMode)<-[:CAUSES]-(c:Cause) RETURN f.id AS failure_mode, c.id AS cause, c.name AS name'
CAUSE = {'HYD-08': 'cause:hx-coolant-flow-low'}      # 그 밖의 설비는 cause:cooler-fin-fouling


class Relay(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self):
        super().__init__(('127.0.0.1', 0), Handler)
        self.count, self.problems, self.asked = 0, [], set()      # asked = 받은 요청의 서로 다른 글(같은 요청은 답 기록 하나로 덮인다)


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
        getattr(self.server, 'asked', set()).add(json.dumps([messages, body.get('tools')], ensure_ascii=False, sort_keys=True))
        tools = [t['function']['name'] for t in body.get('tools', [])]
        step = sum(1 for m in messages if m['role'] == 'assistant') + 1
        fields = dict(re.findall(r'^- (\w+): (.+)$', messages[1]['content'], re.M))
        asset, at = fields.get('asset', ''), fields.get('time', '')
        plan = [('run_graph_query', {'query': QUERY}),
                ('compare_evidence', {'asset': asset, 'alarm_time': at, 'cause_id': CAUSE.get(asset, 'cause:cooler-fin-fouling')}),
                ('judge_actions', {'asset': asset, 'alarm_time': at})]
        plan = [p for p in plan if p[0] in tools]
        if step <= len(plan):
            name, args = plan[step - 1]
            message = {'role': 'assistant', 'content': None, 'tool_calls': [{'id': f'call_{step}', 'type': 'function',
                                                                            'function': {'name': name, 'arguments': json.dumps(args, ensure_ascii=False)}}]}
            finish = 'tool_calls'
        else:
            message, finish = {'role': 'assistant', 'content': f'가짜 중계의 결론 — 경보 {fields.get("alarm_id")}, 도구 {len(plan)}번을 본 뒤 답함'}, 'stop'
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
        print(('  통과 ' if ok else '  실패 ') + name + ('' if ok else f' — {str(detail)[:400]}'))
        return ok


def make_source(built, out, key, course, port, c):
    """녹화를 끝낸 학생 폴더 흉내 — 강사 판 기능 파일 · 가짜 중계로 받은 답 기록 · 실행 기록."""
    name = B.LABS[key]['name']
    folder = out / 'source' / course / name
    shutil.copytree(Path(built) / course / name, folder, ignore=shutil.ignore_patterns('__pycache__'))
    for file, text in B.reference_files(key, course).items():
        B.write(folder / 'app/features' / file, text)
    B.write(folder / '.env', f'OPENAI_BASE_URL=http://127.0.0.1:{port}/v1\nLLM_API_KEY={KEY}\nLLM_MODEL={MODEL}\n')
    try:
        code, text = B.run_lab(folder, 'load')
        c(f'{course} {key} source — load', code == 0, text[-500:])
        copies, done = [], []
        for step in B.student_path(key, course, 'compare_evidence'):      # 녹화처럼 실행마다 그때의 실행 기록 · 답 기록을 사본으로 남긴다 — 뒤 실행이 같은 경보의 기록을 덮는다
            done += list(B.walk(folder, [step], f'{course} {key} source').values())
            if step[0] == 'run':
                copies.append(out / 'copies' / course / key / f'{len(copies) + 1:02d}')
                shutil.copytree(folder / 'output', copies[-1] / 'output')
        c(f'{course} {key} source — 학생이 밟는 길 {len(done)}번 실행(가짜 중계)', all(r['answers'] == 'model' for r in done), len(done))
    finally:
        (folder / '.env').unlink(missing_ok=True)
        B.remove_lab_db(folder)
    return folder, copies


def trials(built, out):
    c = Checks()
    relay = Relay()
    threading.Thread(target=relay.serve_forever, daemon=True).start()
    port = relay.server_address[1]
    try:
        for key in B.LABS:
            name = B.LABS[key]['name']
            for course in B.COURSES:
                print(f'{course} {key}')
                source, copies = make_source(built, out, key, course, port, c)
                sent = relay.count
                kept = len(list((source / 'output/model_responses').glob('*.json')))
                c(f'{course} {key} source — 서로 다른 요청의 수만큼 답 기록이 남음', kept == len(relay.asked), (kept, len(relay.asked)))
                relay.asked.clear()
                archive, log = B.completed(Path(built) / course / name, out / 'completed', key, course, source=source, records=copies)
                c(f'{course} {key} 완성본 — 지었고 새 폴더에서 키 없이 같은 결과(fresh_check)', archive.is_file() and all(v['같음'] for v in log['fresh']['실행'].values()),
                  log.get('fresh'))
                c(f'{course} {key} 완성본 — 짓는 동안 수업 모델을 부르지 않음(답 기록에서만)', relay.count == sent and not any(r['asked_model'] for r in log['runs'].values()),
                  (relay.count, sent))
                with zipfile.ZipFile(archive) as z:
                    names = z.namelist()
                answers = [n for n in names if '/output/model_responses/' in n]
                with zipfile.ZipFile(archive) as z:
                    rules = z.read(f'{name}/AGENTS.md').decode('utf-8')
                    run_py = z.read(f'{name}/run.py').decode('utf-8')
                extra_in = [n for n in names if n.startswith(f'{name}/extra/')]
                if course == '통합반':
                    c(f'{course} {key} 완성본 — 실전반 몫(extra/ · 규칙 파일의 extra 줄 · add-unit · new_unit)이 없음',
                      not extra_in and '`extra/`' not in rules and 'add-unit' not in run_py and not any(n.endswith('/new_unit.py') for n in names),
                      (extra_in[:3], '`extra/`' in rules, 'add-unit' in run_py))
                else:
                    c(f'{course} {key} 완성본 — 실전반 판 그대로 extra/와 규칙 파일의 extra 줄이 있음', extra_in and '`extra/`' in rules, (len(extra_in), '`extra/`' in rules))
                used = {s['key'] for r in log['runs'].values() for s in r['fingerprint']['steps']}
                c(f'{course} {key} 완성본 — .env · 랩 DB 연결 파일 · 실행 기록 · 결과 화면이 없고, 답 기록은 실행 기록이 쓴 것뿐({len(used)}개)',
                  not any(Path(n).name in ('.env', '.lab_connection.json', 'result.html') or '/output/trace/' in n for n in names)
                  and sorted(Path(n).stem for n in answers) == sorted(used), (len(answers), len(used)))
                steps = [len(r['fingerprint']['steps']) for r in log['runs'].values()]
                want = [2 + ('--without' not in r['args']) + (key == 'handover') for r in log['runs'].values()]      # 가짜 중계가 부르는 도구 수 + 끝 답
                c(f'{course} {key} 완성본 — 실행마다 도구를 실제로 부른 걸음까지 기록에서 다시 보임(걸음 {steps})',
                  steps == want and all(r['stopped']['reason'] == 'answered' for r in log['runs'].values()), log['runs'].keys())
                if course == '실전반' and key == 'cause':
                    c('실전반 cause 완성본 — 8호기 경보 6까지 돌림', any(n.endswith(' alarm-6') for n in log['runs']), list(log['runs']))
                    with zipfile.ZipFile(archive) as z:
                        alarms = z.read(f'{name}/data/alarms.csv').decode('utf-8')
                    c('실전반 cause 완성본 — 8호기 자료는 아직 더하지 않은 채로 듦(학생이 추가 단계에서 add-unit을 친다)', 'HYD-08' not in alarms, alarms[-200:])
                if key == 'cause':
                    once = [r['fingerprint']['final'] for n, r in log['runs'].items() if n.endswith(' alarm-1')]
                    c(f'{course} cause 완성본 — 기준을 60으로 바꾼 실행이 70의 실행과 따로 실림', len({json.dumps(r['fingerprint'], ensure_ascii=False) for n, r in log['runs'].items() if n.endswith(' alarm-1')}) >= 2, len(once))
                broken = out / 'broken' / course / key / archive.name
                broken.parent.mkdir(parents=True, exist_ok=True)
                with zipfile.ZipFile(archive) as z, zipfile.ZipFile(broken, 'w') as w:
                    dropped = answers[len(answers) // 2]
                    for n in names:
                        if n != dropped:
                            w.writestr(n, z.read(n))
                try:
                    B.fresh_check(broken, out / 'broken' / course / key / 'fresh', name, B.student_path(key, course, 'compare_evidence'), log['runs'])
                    stopped = ''
                except RuntimeError as why:
                    stopped = str(why)
                c(f'{course} {key} 검사가 잡는지 — 답 기록 하나를 뺀 완성본은 새 폴더에서 멈춤', '답 기록에 없어' in stopped, stopped[:300])
                leftover = out / 'broken' / course / key / 'fresh' / name
                if leftover.is_dir():
                    B.remove_lab_db(leftover)
                other = '실전반' if course == '통합반' else '통합반'
                try:
                    B.completed(Path(built) / other / name, out / 'broken' / 'other', key, course, source=source)
                    stopped = ''
                except SystemExit as why:
                    stopped = str(why)
                c(f'{course} {key} 검사가 잡는지 — {other} 판 폴더로 {course} 완성본을 지으려 하면 멈춤', f'{course} 판 랩 폴더에서 짓습니다' in stopped, stopped[:300])
    finally:
        relay.shutdown()
    c('가짜 중계가 받은 요청이 모두 키 · 모델 이름이 맞음', not relay.problems, relay.problems)
    return c.items


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--built', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists():
        raise SystemExit(f'{out}가 이미 있습니다 — 새 폴더를 줍니다.')
    out.mkdir(parents=True)
    items = trials(args.built.resolve(), out)
    failed = sum(not x['ok'] for x in items)
    (out / '결과.json').write_text(json.dumps({'built': str(args.built), 'failed': failed, 'items': items}, ensure_ascii=False, indent=1) + '\n',
                                  encoding='utf-8', newline='\n')
    print(f'\n완성본 시험: {len(items) - failed}/{len(items)} 통과')
    return 0 if failed == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
