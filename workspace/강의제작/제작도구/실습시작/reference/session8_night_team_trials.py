"""8회차 실습 2편 배관의 시험 — 가짜 LLM과 가짜 그래프로 「하나에게 한꺼번에」와 「사건마다 하나씩 동시에」를 끝까지 돌린다. 돈 · Docker를 쓰지 않는다.

    python reference/session8_night_team_trials.py <빈 폴더>      # 1분 안쪽. 종료 0 = 모두 통과
가짜 LLM은 받은 글에서 사건 번호를 읽어, 그 사건의 도구를 한 번 부른 뒤 정해 둔 답을 낸다(FAIL이면 그 사건만 연결을 끊는다). 실제 모델이 무엇을 답하는지는 이 시험이 재지 않는다.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import build_session8_night as B  # noqa: E402

KEY = 'sk-fake-session8-night'
WORK = {1: ['쿨러 핀 세척'], 2: ['라인 환기 점검'], 3: ['쿨러 팬 벨트 교체'], 4: ['주 펌프(A) 축 씰 교체'], 5: ['쿨러 팬 점검', '표에 없는 일']}
ASSET = {1: 'HYD-02', 2: 'HYD-09', 3: 'HYD-16', 4: 'HYD-18', 5: 'HYD-03'}
ANSWER = lambda n: {'원인': f'사건 {n}의 원인', '근거': '값', '지금 할 조치': '없음', '정비': WORK[n], '확인하지 못한 것': '없음'}
STUB = '''"""시험용 가짜 그래프 — data/model/graph.json을 메모리에서 읽어 도구가 쓰는 쿼리 하나에만 답한다."""
import json
from pathlib import Path
G = json.loads((Path(__file__).resolve().parents[2] / 'data/model/graph.json').read_text(encoding='utf-8'))
N = {n['props']['id']: n['props'] for n in G['nodes']}
class GraphError(Exception): pass
class LabDbOff(Exception): pass
def run(query, params=None, read_only=False):
    if 'EVIDENCED_BY' in query:
        got = [N[r['b']] for r in G['rels'] if r['type'] == 'EVIDENCED_BY' and r['a'] == params['id']]
        return {'columns': [], 'rows': [[N[params['id']]['name'], e['name'], e['tag'], e['windowSeconds'], e['expect'], e['threshold'], e['rule']] for e in sorted(got, key=lambda e: e['id'])]}
    return {'columns': ['x'], 'rows': [['가짜']]}
'''
bad, state = [], {'fail': None, 'busy': 0, 'most': 0, 'seen': []}
lock = threading.Lock()


def check(ok, text):
    print(('통과 ' if ok else '실패 ') + text)
    if not ok:
        bad.append(text)


class Relay(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        user = next(m['content'] for m in body['messages'] if m['role'] == 'user')
        turn = sum(m['role'] == 'assistant' for m in body['messages'])
        numbers = [int(n) for n in re.findall(r'사건 (\d+)을 조사해', user)]
        with lock:
            state['busy'] += 1
            state['most'] = max(state['most'], state['busy'])
            state['seen'].append((numbers, turn, user, body['messages'][-1]))
        time.sleep(0.6)
        with lock:
            state['busy'] -= 1
        if numbers == [state['fail']]:
            self.close_connection = True
            return
        if turn == 0:
            call = lambda i, name, args: {'id': f'c{i}', 'type': 'function', 'function': {'name': name, 'arguments': json.dumps(args, ensure_ascii=False)}}
            calls = [call(i, 'compare_evidence', {'asset': ASSET[n], 'alarm_time': '2026-12-04T02:21:35+09:00', 'cause_id': 'cause:pump-internal-leak'}) for i, n in enumerate(numbers)]
            calls += [call(90, 'read_values', {'asset': ASSET[numbers[0]], 'tag': 'TS1', 'start': '2026-12-04T01:00:00+09:00', 'end': '2026-12-04T02:00:00+09:00'}), call(91, 'read_settings_log', {'asset': 'HYD-02'}),
                      call(92, 'read_deadlines', {'asset': 'HYD-16', 'alarm_time': '2026-12-04T02:21:35+09:00'})]
            message, why = {'role': 'assistant', 'content': None, 'tool_calls': calls}, 'tool_calls'
        else:
            value = ANSWER(numbers[0]) if len(numbers) == 1 else {str(n): ANSWER(n) for n in numbers if n != state['fail']}
            message, why = {'role': 'assistant', 'content': json.dumps(value, ensure_ascii=False)}, 'stop'
        data = json.dumps({'id': 'f', 'model': 'fake', 'choices': [{'index': 0, 'finish_reason': why, 'message': message}], 'usage': {'prompt_tokens': 1000, 'completion_tokens': 100}}, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def main():
    root = Path(sys.argv[1])
    lab = root / B.NAME
    if not lab.exists():
        B.build(lab, reference=True)
    (lab / 'app/utils/graph.py').write_text(STUB, encoding='utf-8')
    server = ThreadingHTTPServer(('127.0.0.1', 0), Relay)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    (lab / '.env').write_text(f'OPENAI_BASE_URL=http://127.0.0.1:{server.server_port}/v1\nLLM_API_KEY={KEY}\nLLM_MODEL=coding\n', encoding='utf-8')
    env = {k: v for k, v in os.environ.items() if k not in ('PYTHONUTF8', 'LAB_NIGHT')}

    def run(*args):
        r = subprocess.run([sys.executable, 'run.py', *args, '--no-open'] if args[0] != 'detect' else [sys.executable, 'run.py', 'detect'], cwd=lab, capture_output=True, env=env)
        return r.returncode, (r.stdout + r.stderr).decode('utf-8')

    night = lab / 'output/nights/2026-12-03'
    code, said = run('investigate')
    check(code != 0 and '사건 목록이 아직 없습니다' in said, '사건 목록이 없으면 무엇을 먼저 할지 알리고 멈춘다')
    code, said = run('detect')
    check(code == 0 and '경보 12건' in said, 'detect — ' + said.strip().splitlines()[-1])
    shutil.copy(B.REFERENCE / 'incidents_2026-12-03.json', night / 'incidents.json')
    code, said = run('investigate')
    got = json.loads((night / 'answers.json').read_text(encoding='utf-8'))
    check(code == 0 and [a['incident'] for a in got['answers']] == [1, 2, 3, 4, 5] and all(a['status'] == '답함' for a in got['answers']), 'investigate — 사건 다섯에 모두 답')
    check(state['most'] >= 4, f'동시에 돈다(한때 {state["most"]}개가 함께 물었다 · 벽시계 {got["wall_seconds"]}초 · 따로 더하면 {sum(a["seconds"] for a in got["answers"]):.1f}초)')
    by = {a['incident']: a for a in got['answers']}
    check(by[4]['work'] == [{'정비': '주 펌프(A) 축 씰 교체', '설비 정지 시간': '4', '정비 시간': '4', '부품': 'P-PMP-SEAL'}], '정비 시간은 표준 작업 표에서 코드가 옮긴다')
    check(by[5]['work'][1] == {'정비': '표에 없는 일', '표에 없음': True}, '표에 없는 정비 이름은 그렇다고 남긴다')
    ones = [s for s in state['seen'] if len(s[0]) == 1 and s[1] == 0]
    text = next(s[2] for s in ones if s[0] == [2])
    check('HYD-09 · HYD-10 · HYD-11 · HYD-12' in text and '2026-12-04T00:41' in text and 'HYD-16' not in text and '{{' not in text, '맡기는 글 — 그 사건의 설비와 시간만 들어간다')
    trace = json.loads((lab / 'output/trace/2026-12-03--incident-4.json').read_text(encoding='utf-8'))
    ran = trace['steps'][0]['tool_runs']
    leak = ran[0]['result'] if isinstance(ran[0]['result'], dict) else json.loads(ran[0]['result'])
    check(all(r['status'] == 'ok' for r in ran) and leak['result'] == '확인하지 못했다' and any('재지 않는 값' in e.get('why', '') for e in leak['evidence']), '18호기 누설 — 케이스 온도는 재지 않아 확인하지 못했다로 온다')
    code, said = run('alone')
    al = json.loads((night / 'alone.json').read_text(encoding='utf-8'))
    check(code == 0 and all(a['status'] == '답함' for a in al['answers']) and len(al['answers']) == 5, f'alone — 하나에게 한꺼번에 다섯({al["wall_seconds"]}초)')
    state['fail'] = 3
    code, said = run('investigate')
    got = json.loads((night / 'answers.json').read_text(encoding='utf-8'))
    lost = next(a for a in got['answers'] if a['incident'] == 3)
    check(code != 0 and len(got['answers']) == 5 and lost['status'] == '끝내지 못함' and lost.get('why'), f'하나가 끝내지 못해도 목록에서 빠지지 않는다 — {lost.get("why", "")[:60]}')
    code, said = run('alone')
    al = json.loads((night / 'alone.json').read_text(encoding='utf-8'))
    check(next(a for a in al['answers'] if a['incident'] == 3)['status'] == '끝내지 못함', 'alone — 답에서 빠진 사건을 빠졌다고 남긴다')
    state['fail'] = None
    code, said = run('investigate', '3')
    got = json.loads((night / 'answers.json').read_text(encoding='utf-8'))
    check(code == 0 and [a['incident'] for a in got['answers']] == [1, 2, 3, 4, 5] and got['answers'][2]['status'] == '답함', '사건 하나만 다시 맡기면 그 답만 바뀐다')
    p = lab / 'app/features/investigator/brief.md'
    keep = p.read_text(encoding='utf-8')
    p.write_text(keep + '{{원인}}', encoding='utf-8')
    code, said = run('investigate')
    check(code != 0 and '{{원인}}' in said and '채울 수 없는 자리' in said, '채울 수 없는 자리가 있으면 켜기 전에 멈춘다')
    p.write_text(keep, encoding='utf-8')
    leaked = [x.name for x in (lab / 'output').rglob('*') if x.is_file() and KEY in x.read_text(encoding='utf-8', errors='ignore')]
    check(not leaked, '키가 결과에 남지 않는다')
    (lab / '.env').unlink()
    print('실패', *bad, sep='\n  ') if bad else print('모두 통과')
    return bool(bad)


if __name__ == '__main__':
    sys.exit(main())
