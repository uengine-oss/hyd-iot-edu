"""6회차 VS Code 2 랩(mcp-agent-lab)의 배관 시험 — 수업 모델 대신 이 PC의 가짜 중계가 답한다(돈이 들지 않는다). 서버 짓기 · 잇기 · 허용 목록 ·
서버를 끄고 돌리기 · 정비팀 에이전트 잇기 · 정비 요청 서버 · 완성본의 길이 설계대로 도는지 본다. 모델이 판단을 잘하는지는 보지 않는다.

    PYTHONUTF8=1 .venv314/Scripts/python.exe workspace/강의제작/제작도구/실습시작/reference/session6_mcp_trials.py --built <생성기 --dest 폴더> --out <작업 아래 새 폴더>

--built는 생성기 --dest 폴더 — 그 안 통합반/ · 실전반/에 그 과정의 실습 ZIP이 있다. 이 랩은 실전반 몫이 없어 두 ZIP이 바이트까지 같아야 한다(두 반 판 검사).
시작본 · 강사 판은 통합반 ZIP으로, 가이드 명령 창 대조와 실전반 강사 판 · 실전반 완성본은 실전반 ZIP으로 돈다.

- 시작본: 서버 설정이 없어 도구는 5회차 넷 + 스킬 펼치기, 빈 서버 골격은 도구 0개로 뜨는지. 정비 요청 서버를 띄우면 server-tools가 읽기 · 등록 두 도구와
  서버가 붙인 표시를 띄우고 output/server_tools/에 쓰는지.
- 강사 판: 도구 목록에 점검 기록 서버 · 정비 요청 서버의 도구가 「어디서」와 함께 들어오고 등록 도구는 허용 목록 밖이라 없는지, call로 폴더 밖 · 없는 설비를
  부르면 서버가 까닭과 함께 막는지, ask 1호기가 스킬 → 점검 기록 → 정비 요청 차례로 도구를 부르고 그 형식으로 담기는지, 점검 기록 서버를 끄면 그 도구가
  목록에서 빠지고 모델에게 쓸 수 없는 서버로 알려지며 실행 기록에 남는지, 정비팀 에이전트가 설정 한 줄로 같은 서버를 쓰는지, 정비 요청 서버가 꺼져 있으면
  닿지 못한 서버로 알리고 나머지로 도는지.
- 완성본: 강사 판 폴더를 --from으로 생성기 completed를 불러, 정비 시스템까지 담기고 새 폴더에서 키 없이 같은 결과인지(fresh_check).
- 가이드(새 틀): 6-6 가이드 · 추가 단계 가이드의 명령 창 결과(session6_lab_guides.SHOWN['mcp'])가 실제 출력인가 — 실전반 ZIP을 풀고 강사 판을 가이드 단계
  차례대로 넣어 같은 명령을 돌린다(guide_mcp — 대조하는 법은 session6_skill_trials.guide_check). 정비 요청 서버는 첫 줄(터미널에 뜨는 안내)까지 견준다.
  --guide-only면 이것만 돈다.
결과: <out>/결과.json. 띄운 랩 DB 컨테이너와 정비 요청 서버는 끝에 끈다.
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
import session6_lab_guides as GD         # noqa: E402
from session6_skill_trials import Checks, KEY, MODEL, course_checks, env, first_tool, guide_check, guide_walk_end, trace, unzip     # noqa: E402


class Relay(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self):
        super().__init__(('127.0.0.1', 0), Handler)
        self.count, self.problems, self.seen = 0, [], []


def answer(asset, with_requests):
    rows = [r for r in csv.DictReader(io.StringIO(B.inspection_answer_final())) if r['설비'] == asset]
    keys = ('할 일', '담당', '기한', '조건', '원문') + (tuple(B.REQUEST_COLUMNS) if with_requests else ())
    return {'설비': asset, '남은 정비': [{k: r[k] for k in keys} for r in rows], '끝나서 뺀 일': '없음',
            '확인하지 못한 것': '없음' if with_requests else '정비 요청을 읽지 못함', '사람이 정할 것': '없음'}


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
        tools = [t['function']['name'] for t in body.get('tools', [])]
        step = sum(1 for m in messages if m['role'] == 'assistant') + 1
        if user.startswith('경보 한 건'):          # 실전반 — 그래프 도구를 서버로 옮긴 뒤 경보 하나
            fields = dict(re.findall(r'^- (\w+): (.+)$', user, re.M))
            plan = [p for p in [('open_skill', {'name': 'cooler-alarm-response'}),
                                ('run_graph_query', {'query': 'MATCH (f:FailureMode)<-[:CAUSES]-(c:Cause) RETURN f.id, c.id, c.name'}),
                                ('compare_evidence', {'asset': fields['asset'], 'alarm_time': fields['time'], 'cause_id': 'cause:cooler-fin-fouling'}),
                                ('judge_actions', {'asset': fields['asset'], 'alarm_time': fields['time']})] if p[0] in tools]
            final = json.dumps({'원인': '가짜', '추천 조치': '가짜', '다른 선택지와 고른 이유': '가짜', '사람이 정할 것': '가짜', '확인하지 못한 것': '없음'}, ensure_ascii=False)
            return self.answer(step, plan, final)
        if '그래프에서 찾아' in user:              # 실전반 — 정비팀 에이전트가 지식 그래프 서버의 도구로 부품을 찾는다
            plan = [p for p in [('run_graph_query', {'query': "MATCH (c:Component)-[:USES_PART]->(p:Part {id:'P-CPL-ELM'}) RETURN c.id, p.name"})] if p[0] in tools]
            return self.answer(step, plan, '가짜 중계 — 커플링 탄성체(P-CPL-ELM)')
        if user.startswith(GD.TASK_MEETING):       # 모은 표를 받아 회의 자료
            return self.answer(step, [('open_skill', {'name': 'maintenance-meeting'})], json.dumps({'같이 볼 일': '없음'}, ensure_ascii=False))
        if user == GD.TASK_RUBBER:                 # 부품 하나를 콕 집어 묻는 글 — 스킬 없이 답한다
            return self.answer(step, [('find_inspections', {'asset': 'HYD-01'})], '가짜 중계 — 4월 14일에 처음 적혔습니다.')
        named = re.search(r'HYD-\d{2}', user)
        asset = named[0] if named else 'HYD-03' if '3호기' in user else 'HYD-01'
        plan = [p for p in [('open_skill', {'name': 'inspection-followup'}), ('find_inspections', {'asset': asset}),
                            ('list_requests', {'asset': asset})] if p[0] in tools]
        if 'find_inspections' not in tools:
            final = json.dumps({'설비': asset, '남은 정비': [], '끝나서 뺀 일': '없음', '확인하지 못한 것': '점검 기록 서버에 닿지 못해 점검 기록을 확인하지 못함',
                                '사람이 정할 것': '없음'}, ensure_ascii=False)
        else:
            final = json.dumps(answer(asset, 'list_requests' in tools), ensure_ascii=False)
        self.answer(step, plan, final)

    def answer(self, step, plan, final):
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


def tools_of(folder):
    return [s['function']['name'] for s in json.loads((Path(folder) / 'output/tools.json').read_text(encoding='utf-8'))]


def tool_runs(t):
    return [r for s in t['steps'] for r in s.get('tool_runs', [])]


def serve(system):
    """정비 요청 서버를 띄우고 그 터미널 첫 줄(학생이 보는 안내)을 읽는다 → (서버, 첫 줄). 끌 때는 서버.__exit__."""
    server = B.RequestServer(system).__enter__()
    return server, server.proc.stdout.readline().decode('utf-8', 'replace').rstrip('\r\n')


def guide_mcp(c, built, out, port):
    """6-6 가이드와 그 추가 단계 가이드의 명령 창 결과(GD.SHOWN['mcp'])를 실제 출력과 견준다 — 받은 ZIP을 풀고 강사 판을 단계 차례대로 넣는다:
    3단계 서버(강사 판) → 4단계 내 에이전트에 점검 기록 서버 → 5단계 점검 스킬 → 7단계 정비팀 에이전트 설정 → 8단계 정비 요청 서버 · 설정 → 9단계 답안지 ·
    점검 스킬(정비 요청 걸음) → 10단계 방진 고무 → 11~14단계 끝 판(1년 치 점검 스킬 · 정비팀 에이전트 · 회의 자료 스킬) → 실전반 강사 판(그래프 도구를 지식 그래프 서버로)."""
    name = B.LABS['mcp']['name']
    where = out / 'guide-mcp'
    lab = unzip(built, '실전반', name, where)          # 실전반 학생처럼 공통 과정에서 추가 단계까지 한 폴더로(이 랩은 두 반 ZIP이 같다)
    system = where / B.SYSTEM
    shown, outputs = GD.SHOWN['mcp'], {}

    def run(key, *args):
        code, text = B5.run_lab(lab, *args)
        outputs[key] = text
        if key in shown:
            guide_check(c, f'6-6 {key} ({" ".join(args[:2])})', shown[key], text)
        return code

    def line(key, text):
        outputs[key] = text
        if key in shown:
            guide_check(c, f'6-6 {key} (정비 요청 서버)', shown[key], text)

    ref = B.mcp_reference('통합반')
    settings = 'app/features/agent.json'
    server = None
    try:
        env(lab, port)
        run('01a', 'load')
        run('01b', 'tools')
        B.write(lab / B.SERVER_FILE, ref[B.SERVER_FILE])
        run('03a', 'server-tools', B.SERVER_FILE)
        run('03b', 'call', B.SERVER_FILE, 'find_inspections', f'asset={GD.OUTSIDE(name)}')
        B.write(lab / settings, B.settings_with((lab / settings).read_text(encoding='utf-8'), {'inspection-records': B.SERVERS_MINE['inspection-records']}))
        run('04', 'tools')
        for rel, text in ref.items():
            if rel.startswith(f'{B.SKILLS}/inspection-followup/'):
                B.write(lab / rel, text)
        run('05', 'ask', GD.TASK_1, '--no-open')
        run('06', 'ask', GD.TASK_1, '--without-server', 'inspection-records', '--no-open')
        B.write(lab / B.TEAM_DIR / 'agent.json', ref[B.TEAM_DIR + '/agent.json'])
        run('07', 'ask', GD.TASK_TEAM, '--agent', 'maintenance_team', '--no-open')
        server, first = serve(system)
        line('08a', first)
        run('08b', 'server-tools', GD.REQUESTS_URL)
        B.write(lab / settings, ref[settings])
        run('08c', 'tools')
        run('10a', 'call', GD.REQUESTS_URL, 'list_requests', 'asset=HYD-01')
        for rel, text in ref.items():
            B.write(lab / rel, text)
        run('09', 'ask', GD.TASK_1, '--no-open')
        run('n1', 'ask', GD.TASK_RUBBER, '--no-open')
        run('n2', 'call', B.SERVER_FILE, 'find_inspections', 'asset=HYD-01', 'start=2026-06-01', 'end=2026-07-31')
        for rel, text in B.mcp_final('통합반').items():
            B.write(lab / rel, text)
        run('n3', 'ask', GD.TASK_YEAR, '--no-open')
        run('n4', 'fleet', GD.TASK_FLEET, *B.TEAM, '--no-open')
        run('n6', 'fleet', GD.TASK_FLEET, '1', '5', *B.TEAM, '--no-open')      # 스킬에 한 줄 더한 뒤 두 대만 다시(가이드 차례로는 회의 자료 n5 앞)
        run('n5', 'ask', GD.TASK_MEETING, *B.TEAM, '--with-table', '--no-open')
        server.__exit__(None, None, None)
        server, first = serve(system)                 # 추가 단계 첫머리 — 앞 단계 끝에서 끈 서버를 다시 띄운다
        line('11a', first)
        for p in B.student_paths(lab):
            p.unlink()
        for rel, text in B.mcp_final('실전반').items():
            B.write(lab / rel, text)
        run('11b', 'agent', '1', '--no-open')
        run('11c', 'tools')
        run('12', 'ask', GD.TASK_GRAPH, '--agent', 'maintenance_team', '--no-open')
    finally:
        if server:
            server.__exit__(None, None, None)
        B5.remove_lab_db(lab)
        (lab / '.env').unlink(missing_ok=True)
    guide_walk_end(c, 'mcp', shown, outputs, out)


def trials(built, out, guide_only=False):
    c = Checks()
    relay = Relay()
    threading.Thread(target=relay.serve_forever, daemon=True).start()
    port = relay.server_address[1]
    if guide_only:
        try:
            print('가이드')
            guide_mcp(c, built, out, port)
        finally:
            relay.shutdown()
        return c
    print('가이드')
    try:
        guide_mcp(c, built, out, port)
    except BaseException:
        relay.shutdown()
        raise
    name = B.LABS['mcp']['name']
    student = unzip(built, '통합반', name, out / 'student')
    student_practical = unzip(built, '실전반', name, out / 'student-practical')
    c('ZIP을 풀면 랩 폴더 옆에 정비 시스템(점검 기록 · 정비 요청 · 정비 요청 서버)이 선다', (out / 'student' / B.SYSTEM / 'request_server.py').is_file()
      and len(list((out / 'student' / B.SYSTEM / 'inspections').glob('*.md'))) == 72 and not (student / 'data/inspections').exists(), '')
    # 이 랩의 추가 단계는 받을 자료가 없어 실전반 몫이 없다 — VS Code 1(skill)의 extra를 이어받지 않았고(그 랩의 강사 판에서 시작한다), 규칙 파일에도 extra 줄이 없다
    course_checks(c, B, 'mcp', built, student, student_practical)
    c('두 반 실습 ZIP이 바이트까지 같음(실전반 몫이 없는 랩) · 어느 쪽에도 extra/가 없음', (Path(built) / '실전반' / f'{name}.zip').read_bytes() == (Path(built) / '통합반' / f'{name}.zip').read_bytes()
      and not (student / B.EXTRA_FOLDER).exists() and not (student_practical / B.EXTRA_FOLDER).exists(), '')
    ref = out / 'ref' / name
    server = None
    try:
        print('시작본')
        code, text = B5.run_lab(student, 'tools')
        c('시작본 도구 목록 = 5회차 넷 + 스킬 펼치기(서버 설정 없음)', code == 0 and tools_of(student) == B.LABS['skill']['tools'], (code, text[-300:]))
        code, text = B5.run_lab(student, 'server-tools', B.SERVER_FILE)
        c('빈 서버 골격 — 이어지고 도구 0개', code == 0 and '도구 0개' in text, text[-400:])
        server = B.RequestServer(out / 'student' / B.SYSTEM).__enter__()
        code, text = B5.run_lab(student, 'server-tools', 'http://127.0.0.1:8765/mcp')
        listed = student / 'output/server_tools'
        c('정비 요청 서버 server-tools — 읽기 · 등록 두 도구와 서버가 붙인 표시, output/server_tools/에 씀', code == 0 and '■ list_requests' in text
          and '■ create_request' in text and 'readOnlyHint=true' in text and 'readOnlyHint=false' in text and any(listed.glob('*.json')), text[-800:])
        code, text = B5.run_lab(student, 'call', 'http://127.0.0.1:8765/mcp', 'list_requests', 'asset=HYD-09')
        c('정비 요청 서버 — 없는 설비는 까닭과 실제 설비 코드를 돌려줌', code == 0 and '"error"' in text and 'HYD-01' in text, text[-400:])

        print('강사 판')
        shutil.copytree(student, ref, ignore=shutil.ignore_patterns('__pycache__', 'output'))
        shutil.copytree(out / 'student' / B.SYSTEM, ref.parent / B.SYSTEM)
        server.__exit__(None, None, None)
        server = B.RequestServer(ref.parent / B.SYSTEM).__enter__()
        for p in B.student_paths(ref):
            p.unlink()
        for rel, text_ in B.mcp_reference('통합반').items():
            B.write(ref / rel, text_)
        code, text = B5.run_lab(ref, 'tools')
        names = tools_of(ref)
        c('강사 판 도구 목록 — 서버 둘의 도구가 「어디서」와 함께, 등록 도구는 허용 목록 밖이라 없음', code == 0 and names == B.LABS['mcp']['tools']
          and '점검 기록 서버(inspection-records)' in text and '정비 요청 서버(maintenance-requests)' in text and 'create_request' not in names
          and '허용 목록의 것만' in text, (names, text[-900:]))
        code, text = B5.run_lab(ref, 'call', B.SERVER_FILE, 'find_inspections', 'asset=../../mcp-agent-lab/data/notes/followup')
        c('점검 기록 서버 — 폴더 밖을 가리키는 값은 읽지 않고 그렇다고 돌려줌', code == 0 and '폴더 밖은 읽을 수 없습니다' in text, text[-400:])
        code, text = B5.run_lab(ref, 'call', B.SERVER_FILE, 'find_inspections', 'asset=HYD-09')
        c('점검 기록 서버 — 없는 설비는 없다고 · 있는 설비를 대며', code == 0 and '기록이 없습니다' in text and 'HYD-02' in text, text[-400:])
        code, text = B5.run_lab(ref, 'call', B.SERVER_FILE, 'find_inspections', 'asset=HYD-01', 'start=2026-10-01')
        c('점검 기록 서버 — 기간을 넣으면 그 사이 기록만(줄 번호 원문)', code == 0 and '"count": 2' in text and '1: # 정기 점검 기록' in text, text[-300:])
        env(ref, port)
        code, text = B5.run_lab(ref, 'load')
        c('강사 판 load', code == 0, text[-300:])
        relay.seen.clear()
        code, text = B5.run_lab(ref, 'ask', B.TASK_1, '--no-open')
        t = trace(ref, B.run_name(['ask', B.TASK_1]))
        runs = tool_runs(t) if t else []
        c('ask 1호기 — 스킬 → 점검 기록 서버 → 정비 요청 서버 차례로, 도구마다 어디서 왔는지 남음', code == 0 and [r['tool'] for r in runs] == ['open_skill', 'find_inspections', 'list_requests']
          and runs[1].get('origin') == '점검 기록 서버(inspection-records)' and runs[2].get('origin') == '정비 요청 서버(maintenance-requests)'
          and runs[1]['result']['count'] == 12 and not t['result']['problems'], (code, text[-800:]))
        c('ask 1호기 — 서버 도구의 결과가 모델에게 구조화된 값으로 감', isinstance(runs[1]['result'], dict) and runs[1]['result']['records'][-1]['file'] == 'HYD-01_2026-11-10.md', runs[1:2])
        code, text = B5.run_lab(ref, 'ask', B.TASK_1, '--without-server', 'inspection-records', '--no-open')
        t = trace(ref, B.run_name(['ask', B.TASK_1, '--without-server', 'inspection-records']))
        c('점검 기록 서버를 끄면 — 그 도구가 목록에서 빠지고, 모델에게 쓸 수 없는 서버로 알려지며, 실행 기록에 남음', code == 0 and t
          and 'find_inspections' not in [s['function']['name'] for s in t['request']['tools']]
          and '## 이번 실행에서 쓸 수 없는 서버' in relay.seen[-1] and 'inspection-records' in relay.seen[-1]
          and any('inspection-records' in n for n in t.get('notes', [])), (code, text[-800:]))
        page = (ref / 'output/result.html').read_text(encoding='utf-8')
        c('결과 화면 — 쓸 수 없던 서버를 빨간 글로', 'inspection-records 서버 — 이번 실행에서 띄우지 않음' in page, '')
        code, text = B5.run_lab(ref, 'ask', B.TASK_TEAM, '--agent', 'maintenance_team', '--no-open')
        t = trace(ref, B.run_name(['ask', B.TASK_TEAM, '--agent', 'maintenance_team']))
        c('정비팀 에이전트 — 설정 한 줄로 점검 기록 서버를 이어, 스킬 → 점검 기록 도구로 3호기', code == 0 and t
          and [s['function']['name'] for s in t['request']['tools']] == ['open_skill', 'find_inspections']
          and [r['tool'] for r in tool_runs(t)] == ['open_skill', 'find_inspections'] and not t['result']['problems'], (code, text[-800:]))
        server.__exit__(None, None, None)
        server = None
        code, text = B5.run_lab(ref, 'ask', B.TASK_1, '--no-open')
        c('정비 요청 서버가 꺼져 있으면 — 닿지 못한 서버로 알리고 나머지로 돎', code == 0 and 'maintenance-requests 서버에 닿지 못함' in text, text[-600:])
        print('검사가 잡는지')
        settings = ref / 'app/features/agent.json'
        keep = settings.read_text(encoding='utf-8')
        bad = json.loads(keep)
        bad['mcp_servers']['inspection-records']['argz'] = []
        settings.write_text(json.dumps(bad, ensure_ascii=False), encoding='utf-8')
        code, text = B5.run_lab(ref, 'tools')
        c('서버 설정에 모르는 이름이 있으면 그 자리를 대며 멈춤', code != 0 and 'mcp_servers.inspection-records의 argz' in text, text[-300:])
        settings.write_text(keep, encoding='utf-8')
        noisy = ref / B.SERVER_FILE
        keep = noisy.read_text(encoding='utf-8')
        noisy.write_text(keep.replace("    root = RECORDS.resolve()\n", "    print('찾는 중')\n    root = RECORDS.resolve()\n", 1), encoding='utf-8')
        code, text = B5.run_lab(ref, 'call', B.SERVER_FILE, 'find_inspections', 'asset=HYD-01')
        c('서버 도구 안의 print가 주고받는 줄을 깨뜨리지 않음(틀이 표준 오류로 옮김)', code == 0 and '"count": 12' in text, text[-300:])
        noisy.write_text(keep, encoding='utf-8')
        (ref / '.env').unlink(missing_ok=True)
        B5.remove_lab_db(ref)

        print('완성본')
        archive, log = B.completed(Path(built) / '통합반' / name, out / 'done', 'mcp', '통합반', ref)
        c('완성본 — 지었고 새 폴더에서 키 없이 같은 결과(fresh_check, 정비 요청 서버를 띄운 채)', archive.is_file() and all(x['같음'] for x in log['fresh']['실행'].values()), log.get('fresh'))
        c('완성본 — 수업 모델을 부르지 않음(답 기록에서만)', log['model_calls'] == 0, log['model_calls'])
        with zipfile.ZipFile(archive) as z:
            inside = z.namelist()
        c('완성본 — 정비 시스템까지 담기고 .env는 없음', any(n.startswith('maintenance-system/inspections/') for n in inside)
          and any(n == 'mcp-agent-lab/app/features/inspection_server.py' for n in inside) and not any(n.endswith('/.env') for n in inside), inside[:8])
        print('실전반 완성본')
        practical = out / 'practical' / name
        shutil.copytree(student_practical, practical, ignore=shutil.ignore_patterns('__pycache__', 'output'))
        shutil.copytree(out / 'student-practical' / B.SYSTEM, practical.parent / B.SYSTEM)
        for p in B.student_paths(practical):
            p.unlink()
        for rel, text_ in B.mcp_final('실전반').items():
            B.write(practical / rel, text_)
        server = B.RequestServer(practical.parent / B.SYSTEM).__enter__()
        env(practical, port)
        code, text = B5.run_lab(practical, 'load')
        c('실전반 강사 판 load', code == 0, text[-300:])
        for args in B.COMPLETED_RUNS['mcp'] + B.PRACTICAL_RUNS['mcp']:
            code, text = B5.run_lab(practical, *args, '--no-open')
            c(f'실전반 강사 판 {" ".join(args)[:40]}', code == 0, text[-500:])
        t = trace(practical, 'alarm-1')
        runs = tool_runs(t) if t else []
        c('실전반 경보 1 — 그래프 도구가 지식 그래프 서버에서 오고(에이전트 안에는 없음), 나머지는 그대로', t and any(r['tool'] == 'run_graph_query' and r.get('origin') == '지식 그래프 서버(knowledge-graph)' for r in runs)
          and 'run_graph_query' not in B.public_functions_of(practical / 'app/features/tools.py'), (t and [(r['tool'], r.get('origin')) for r in runs]))
        t = trace(practical, B.run_name(['ask', B.TASK_GRAPH, '--agent', 'maintenance_team']))
        runs = tool_runs(t) if t else []
        c('실전반 정비팀 에이전트 — 설정 한 줄로 지식 그래프 서버를 이어 그 도구로 그래프를 읽음(자기 도구는 없음)', t and t['request'].get('agent') == 'maintenance_team'
          and [(r['tool'], r.get('origin')) for r in runs] == [('run_graph_query', '지식 그래프 서버(knowledge-graph)')] and t['alarm'].get('expected') is None,
          (t and [(r['tool'], r.get('origin')) for r in runs], t and t['alarm'].get('expected')))
        server.__exit__(None, None, None)
        server = None
        (practical / '.env').unlink(missing_ok=True)
        B5.remove_lab_db(practical)
        archive, log = B.completed(Path(built) / '실전반' / name, out / 'done', 'mcp', '실전반', practical)
        c('실전반 완성본 — 새 폴더에서 키 없이 같은 결과', archive.is_file() and all(x['같음'] for x in log['fresh']['실행'].values()), log.get('fresh'))
    finally:
        if server:
            server.__exit__(None, None, None)
        relay.shutdown()
        for folder in (student, student_practical, ref, out / 'practical' / name):
            if folder.exists():
                B5.remove_lab_db(folder)
                (folder / '.env').unlink(missing_ok=True)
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
