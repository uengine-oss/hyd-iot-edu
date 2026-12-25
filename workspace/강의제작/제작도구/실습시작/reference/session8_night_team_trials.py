"""8회차 실습 1 ~ 3편 배관의 시험 — 가짜 LLM과 가짜 그래프로 한 건씩 맡기기 → 묶기 → 하나에게 한꺼번에 · 사건마다 하나씩 → 순서 → 보고서와 되묻기를 끝까지 돌린다. 돈 · Docker를 쓰지 않는다.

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
from importlib import util
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import build_session8_night as B  # noqa: E402

KEY = 'sk-fake-session8-night'
WORK = {1: ['쿨러 핀 세척'], 2: ['라인 환기 점검'], 3: ['쿨러 팬 벨트 교체'], 4: ['주 펌프(A) 축 씰 교체'], 5: ['쿨러 팬 점검', '표에 없는 일']}
ASSET = {1: 'HYD-02', 2: 'HYD-09', 3: 'HYD-16', 4: 'HYD-18', 5: 'HYD-03'}
DECIDE = lambda head: {'정할 것': head, '왜 지금': '팬 진동이 오르는 중이다', '고를 수 있는 것': [{'고르면': '3호기를 오늘 넣는다', '그러면': '환기 점검이 밀린다'}, {'고르면': '그대로 둔다', '그러면': '3호기가 멈출 수 있다'}]}
ANSWER = lambda n: {'원인': f'사건 {n}의 원인', '근거': '값', '지금 할 조치': '없음', '정비': WORK[n], '확인하지 못한 것': '없음'}
STUB = '''"""시험용 가짜 그래프 — data/model/graph.json을 메모리에서 읽어 도구가 쓰는 쿼리에만 답한다."""
import json
from pathlib import Path
G = json.loads((Path(__file__).resolve().parents[2] / 'data/model/graph.json').read_text(encoding='utf-8'))
N = {n['props']['id']: n['props'] for n in G['nodes']}
class GraphError(Exception): pass
class LabDbOff(Exception): pass
TO = lambda kind, a: {r['b'] for r in G['rels'] if r['type'] == kind and r['a'] == a}
def run(query, params=None, read_only=False):
    if 'HAS_COMPONENT' in query and 'CAUSES' in query:
        parts = TO('HAS_COMPONENT', params['asset'])
        can = sorted({r['a'] for r in G['rels'] if r['type'] == 'CAUSES' and TO('OCCURS_IN', r['b']) & parts})
        return {'columns': [], 'rows': [[i, N[i]['name']] for i in can if params.get('id', i) == i]}
    if 's.limit' in query:
        s = N.get(params['id'], {})
        return {'columns': [], 'rows': [[s.get('limit'), s.get('limit_direction')]] if s else []}
    if 'EVIDENCED_BY' in query:
        got = [N[r['b']] for r in G['rels'] if r['type'] == 'EVIDENCED_BY' and r['a'] == params['id']]
        return {'columns': [], 'rows': [[N[params['id']]['name'], e['name'], e['tag'], e['windowSeconds'], e['expect'], e['threshold'], e['rule']] for e in sorted(got, key=lambda e: e['id'])]}
    if 'MITIGATED_BY' in query:
        water = 'HX' if params['asset'] in ('HYD-04', 'HYD-08', 'HYD-13', 'HYD-17', 'HYD-23') else 'COOL'
        return {'columns': [], 'rows': sorted([N[r['b']]['id'], N[r['b']]['name'], N[r['b']]['actionType']] for r in G['rels'] if r['type'] == 'MITIGATED_BY' and f'SOP-{water}-' in r['b'])}
    return {'columns': ['x'], 'rows': [['가짜']]}
'''
bad, state = [], {'fail': None, 'busy': 0, 'most': 0, 'seen': [], 'again': [], 'lead': '', 'refused': '', 'fix': '', 'silent': False, 'more': False, 'cut': '', 'keep': False, 'decide': None, 'pairs': False, 'work': None, 'named': None, 'linked': [3, 5], 'torn': 0}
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
        last = body['messages'][-1]
        kind = ('다시' if '종합 에이전트가 물었습니다' in str([m['content'] for m in body['messages'] if m['role'] == 'user'][-1]) else '한건' if user.startswith('경보 한 건') else '묶음' if user.startswith('같은 사건일') else
                '종합' if user.startswith('밤사이 사건마다') else '검토' if user.startswith('회의에 낼 보고서의 한 줄입니다') else '조사')
        with lock:
            state['busy'] += 1
            state['most'] = max(state['most'], state['busy'])
            state['seen'].append((numbers, turn, user, body['messages'][-1]))
        time.sleep(0.6)
        with lock:
            state['busy'] -= 1
        if kind != '조사':
            return self.reply(*self.other(kind, user, turn, body['messages']))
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
            value = ANSWER(numbers[0]) | ({'정비': state['work']} if state['work'] else {}) if len(numbers) == 1 else {str(n): ANSWER(n) for n in numbers if n != state['fail']}
            message, why = {'role': 'assistant', 'content': json.dumps(value, ensure_ascii=False)}, 'stop'
        self.reply(message, why)

    def other(self, kind, user, turn, messages):
        call = lambda i, name, args: {'id': f'd{i}', 'type': 'function', 'function': {'name': name, 'arguments': json.dumps(args, ensure_ascii=False)}}
        say = lambda v: ({'role': 'assistant', 'content': v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)}, 'stop')
        ask = lambda *calls: ({'role': 'assistant', 'content': None, 'tool_calls': list(calls)}, 'tool_calls')
        if kind == '다시':
            state['again'].append(messages)
            return say('3호기 냉각 효율은 04:10에 79 %였고 05:55에는 74 %까지 내려왔습니다. 월요일까지 두면 안 됩니다.')
        if kind == '한건':
            asset, when, pattern = (re.search(rf'- {k}: (\S+)', user)[1] for k in ('asset', 'time', 'pattern'))
            if turn == 0 and pattern in ('COOLER_DEGRADATION', 'FAN_VIBRATION'):
                return ask(call(1, 'judge_actions', {'asset': asset, 'alarm_time': when}))
            return say({'원인': f'{asset} {pattern}', '근거': '값', '추천 조치': '팬 최대 운전', '정비': '없음'})
        if kind == '묶음':
            groups = [int(n) for n in re.findall(r'(?m)^묶음 (\d+):', user)]
            if turn == 0:
                return ask(call(1, 'read_values', {'asset': re.search(r'HYD-\d\d', user)[0], 'tag': 'TS4', 'start': '2026-12-04T00:40:00+09:00', 'end': '2026-12-04T01:50:00+09:00'}))
            if state['pairs']:          # 짝마다 한 줄씩 목록으로 적고, 묶지 않을 때 저 혼자인 번호를 적는 답
                return say({'함께 묶을 것': [groups], '까닭': ['묶음 1과 2: 함께 묶음 — 캐비닛 온도가 01:19부터 올랐다', '묶음 3 · 4: 함께 묶음 — 같은 때 올랐다']} if 'HYD-09' in user else {'함께 묶을 것': [1], '까닭': ['묶음 1과 2는 달라진 값이 서로 다르다']})
            return say({'함께 묶을 것': [groups] if 'HYD-09' in user else '없음', '까닭': '캐비닛 온도가 함께 뛰었다' if 'HYD-09' in user else '달라진 값이 서로 다르다'})
        if kind == '검토':
            if turn == 0:
                return ask(call(1, 'read_values', {'asset': 'HYD-03', 'tag': 'CE', 'start': '2026-12-04T04:00:00+09:00', 'end': '2026-12-04T06:00:00+09:00'}))
            if '「함께 읽고 알게 된 것 1」 줄' in user and state['silent']:
                return ({'role': 'assistant', 'content': '판정: 다르다\n\n짚은 것: 글로 적은 답이다'}, 'stop') if state['silent'] == '글' else say({'짚은 것': '판정 칸을 빠뜨렸다'})
            wrong = re.search(r'「미룸 5-1」 줄[^\n]*\n.*미뤄도 된다', user) or ('조사한 답에 없는 숫자다 — 9.99' in user) or (state['more'] and '「함께 읽고 알게 된 것 1」 줄' in user and ('바로잡은' not in user or state['more'] == '끝까지'))
            return say({'판정': '다르다' if wrong else '맞다', '짚은 것': '냉각 효율이 떨어지는 중이다' if wrong else '없음', '본 자료': 'HYD-03 CE 74.44 %'})
        keys = re.findall(r'답에 쓸 번호 (\d+-\d+)', user)
        final = lambda bad: say({'정할 것': state['decide'] or [DECIDE('3호기를 오늘 볼까요?')], '미룬 정비': {state['named'](k, user) if state['named'] else k: {'판단': '미뤄도 된다' if bad or k != '5-1' else '미루면 안 된다', '까닭': f'{k}의 까닭'} for k in keys},
                                 '함께 읽고 알게 된 것': [{'사건': state['linked'], '알게 된 것': '16호기 HYD-16도 팬 진동부터 시작했고 HYD-03이 뒤를 따른다. HYD-09·10·11·12는 아니다'}], '확인하지 못한 것': ['18호기 펌프 케이스 온도']})
        if '확인하다 짚인 곳' in user:
            state['fix'] = user
            if state['cut'] and f'「{state["cut"]}」 줄만 고쳐 주세요' in user:
                return {'role': 'assistant', 'content': '{"미룸'}, 'length'
            if state['keep']:
                return say({re.search(r'「([^」]+)」 줄만 고쳐 주세요', user)[1]: {}} if state['keep'] == '빈 줄' else {})
            if '「함께 읽고 알게 된 것 1」 줄만 고쳐 주세요' in user:
                return say({'함께 읽고 알게 된 것 1': {'사건': [3, 5], '알게 된 것': '바로잡은 이야기'}})
            return say({'미룸 5-1': {'판단': '미루면 안 된다', '까닭': '냉각 효율이 74.44 %까지 떨어졌다'}, '오늘 3-1': '코드가 옮긴 줄을 바꾸려 한다', '함께 읽고 알게 된 것 1': '짚지 않은 줄을 바꾸려 한다', '정할 것 1': DECIDE('3호기를 오늘 넣고 무엇을 뺄까요?')})
        if turn == 0:
            state['lead'] = user
            return ask(call(1, 'ask_investigator', {'incident': 5, 'question': '3호기를 월요일까지 두어도 되나?'}))
        if turn == 1:
            return ask(call(2, 'ask_investigator', {'incident': 5, 'question': '한 번 더 묻는다'}))
        state['refused'] = messages[-1]['content']
        if state['torn']:                                                # 이름 뒤의 따옴표를 빠뜨린 JSON — 2026-12-25 녹화에서 실제로 받은 꼴
            state['torn'] -= 1
            message, why = final(True)
            return message | {'content': message['content'].replace('"정할 것": ', '"정할 것: ', 1)}, why
        return final(True)

    def reply(self, message, why):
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
    page = lambda name: (night / name).read_text(encoding='utf-8')
    code, said = run('investigate')
    check(code != 0 and '사건 목록이 아직 없습니다' in said, '사건 목록이 없으면 무엇을 먼저 할지 알리고 멈춘다')
    code, said = run('detect')
    check(code == 0 and '경보 12건' in said, 'detect — ' + said.strip().splitlines()[-1])
    code, said = run('chart', '16', '9', '--tags', 'VS1', 'CE', 'TS1')
    drawn = (lab / 'output/chart.html').read_text(encoding='utf-8')
    check(code == 0 and drawn.count('<polyline') == 6 and drawn.count('stroke-dasharray="3 4"') == 3 * 3 + 3 and all(x in drawn for x in ('멈추는 값 65', '경보 기준 1.2', '경보 기준 70')), 'chart — 두 설비 센서 셋씩, 경보마다 세로선, 경보 기준과 멈추는 값에 가로선')
    code, said = run('chart', '9', '13', '--tags', 'CE', 'TS4')
    drawn = (lab / 'output/chart.html').read_text(encoding='utf-8')
    check(code == 0 and drawn.count('<polyline') == 3 and '이 설비에는 이 센서가 없습니다' in drawn, 'chart — 견주는 설비 하나에만 없는 센서는 없다고 적고 나머지를 그린다')
    code, said = run('chart', '4', '--tags', 'VS1')
    check(code != 0 and '값 기록에 VS1가 없습니다' in said, 'chart — 없는 센서는 있는 센서를 알려 준다')
    code, said = run('each', '1', '3', '7')
    judged = json.loads((lab / 'output/trace/2026-12-03--alarm-3.json').read_text(encoding='utf-8'))['steps'][0]['tool_runs'][0]
    judged = judged['result'] if isinstance(judged['result'], dict) else json.loads(judged['result'])
    check(code == 0 and '판단_기능이_낸_것' in judged and len(judged['판단_기능이_낸_것']['후보마다_판정']) == 3 and '추천안 3장을 받았습니다' in page('each.html') and 'data-now="1"' in page('each.html'), f'each — 추천안이 한 화면에 모이고, 새 설비 9호기도 판단 기능이 돈다(1순위 {judged.get("판단_기능이_낸_것", {}).get("1순위_조치")})')
    code, said = run('group')
    made = json.loads((night / 'incidents.json').read_text(encoding='utf-8'))
    want = json.loads((B.REFERENCE / 'incidents_2026-12-03.json').read_text(encoding='utf-8'))
    check(code == 0 and [i['alarms'] for i in made] == [i['alarms'] for i in want], f'group — 경보 12건이 사건 {len(made)}개, 네 대는 묶고 16 · 18호기는 떼었다')
    check('답안지의 사건 5개 가운데 똑같이 묶은 것 5개' in said and all(x in page('groups.html') for x in ('경보 12건이 사건 5개가 됐습니다', '모두 똑같이 묶였습니다', '한 사건으로 묶음', '따로 둠', '도구로 찾아본 것')), 'group — 답안지와 맞대고, 에이전트가 묶고 뗀 까닭까지 한 화면에 보인다')
    check('href="groups.html"' in page('each.html'), '앞 단계의 화면에서 새 화면으로 건너간다')
    p = lab / 'app/features/incident_expected.csv'
    keep = p.read_text(encoding='utf-8')
    p.write_text(keep.replace(',8,', ',7 8 9 10,').replace(',7 9 10,', ',99,'), encoding='utf-8')
    code, said = run('group')
    check(code == 0 and '답안지에는 경보 7 · 8 · 9 · 10이 한 사건인데, 지금 묶음은 7 · 9 · 10 / 8입니다' in said and '답안지와 다르게 묶인 곳' in page('groups.html'), 'group — 답안지와 다르게 묶이면 어느 경보인지 알린다')
    p.write_text(keep, encoding='utf-8')
    run('group')
    p = lab / 'app/features/group.py'
    keep = p.read_text(encoding='utf-8')
    p.write_text(keep + '\n\nwhole = make_groups\n\n\ndef make_groups(alarms, settings):\n    got = whole(alarms, settings)\n    return got | {"maybe": [{"groups": [a, b], "why": m["why"]} for m in got["maybe"] for a, b in zip(m["groups"], m["groups"][1:])]}\n', encoding='utf-8')
    code, said = run('group')
    check(code == 0 and '표시한 것은 2곳' in said and [i['alarms'] for i in json.loads((night / 'incidents.json').read_text(encoding='utf-8'))] == [i['alarms'] for i in want], 'group — 두 대씩 짝지어 표시해도 이어지는 네 대를 한 번에 같이 읽어 본다')
    p.write_text(keep, encoding='utf-8')
    for text, word in (("def make_groups(a, s):\n    return {'groups': [{'alarms': [1, 2]}], 'maybe': []}\n", '빠진 경보'), ("def make_groups(a, s):\n    return 1 / 0\n", 'group.py:2'), ("def other():\n    pass\n", 'make_groups(alarms, settings)가 아직 없습니다')):
        p.write_text(text, encoding='utf-8')
        code, said = run('group')
        check(code != 0 and word in said, f'group — 학생 코드가 틀리면 알린다: {said.strip().splitlines()[-1][:90]}')
    p.write_text(keep, encoding='utf-8')
    code, said = run('investigate')
    got = json.loads((night / 'answers.json').read_text(encoding='utf-8'))
    check(code == 0 and [a['incident'] for a in got['answers']] == [1, 2, 3, 4, 5] and all(a['status'] == '답함' for a in got['answers']), 'investigate — 사건 다섯에 모두 답')
    alone_s = sum(a['seconds'] for a in got['answers'])
    check(got['wall_seconds'] < alone_s * .6, f'동시에 돈다 — 벽시계 {got["wall_seconds"]}초, 하나씩 더하면 {alone_s:.1f}초(한때 {state["most"]}개가 함께 물었다)')
    by = {a['incident']: a for a in got['answers']}
    check(by[4]['work'] == [{'정비': '주 펌프(A) 축 씰 교체', '설비 정지 시간': '4', '정비 시간': '4', '부품': 'P-PMP-SEAL'}], '정비 시간은 표준 작업 표에서 코드가 옮긴다')
    check(by[2]['work'] == [{'정비': '라인 환기 점검', '설비 정지 시간': '0', '정비 시간': '2', '부품': ''}], '라인에 한 번 하는 정비는 대수를 곱하지 않는다')
    sys.path.insert(0, str(lab))
    check(by[5]['work'][1] == {'정비': '표에 없는 일', '표에 없음': True}, '표에 없는 정비 이름은 그렇다고 남긴다')
    ones = [s for s in state['seen'] if len(s[0]) == 1 and s[1] == 0]
    text = next(s[2] for s in ones if s[0] == [2])
    check('HYD-09 · HYD-10 · HYD-11 · HYD-12' in text and '2026-12-04T00:41' in text and 'HYD-16' not in text and '{{' not in text, '맡기는 글 — 그 사건의 설비와 시간만 들어간다')
    trace = json.loads((lab / 'output/trace/2026-12-03--incident-4.json').read_text(encoding='utf-8'))
    ran = trace['steps'][0]['tool_runs']
    leak = ran[0]['result'] if isinstance(ran[0]['result'], dict) else json.loads(ran[0]['result'])
    check(all(r['status'] == 'ok' for r in ran) and leak['result'] == '확인하지 못했다' and any('재지 않는 값' in e.get('why', '') for e in leak['evidence']), '18호기 누설 — 케이스 온도는 재지 않아 확인하지 못했다로 온다')
    spec = util.spec_from_file_location('tools', lab / 'app/features/investigator/tools.py')
    tools = util.module_from_spec(spec)
    spec.loader.exec_module(tools)
    said = tools.compare_evidence('HYD-13', '2026-12-04T01:41:35+09:00', 'cause:fan-drive-fault').get('error', '')
    check('부품이 달려 있지 않습니다' in said and '냉각수 유량 부족(cause:hx-coolant-flow-low)' in said and '팬' not in said.split('이 설비에서 생길 수 있는 원인')[1], f'물로 식히는 설비에 팬 원인을 대지 못한다 — {said[:80]}')
    said = tools.compare_evidence('HYD-16', '2026-12-04T03:58:00+09:00', 'cause:fan-drive-fault').get('error', '')
    check('경보가 울린 시각이 아닙니다' in said, '설비가 멈춘 뒤의 값으로 원인을 찾지 못한다')
    left = tools.read_margin('HYD-18', 'PS1')
    check(left['stops_at'] == 130 and left['reaches_at'].startswith('2026-12-09T08'), f'2편에서 만드는 계산 도구 — 18호기 압력 {left["now"]}, 멈추는 값에 {left["reaches_at"]}')
    given = B.build(root / '받는판', reference=False, values=False)
    check('def read_margin' not in (Path(given) / 'app/features/investigator/tools.py').read_text(encoding='utf-8'), '계산 도구는 학생이 받는 폴더에 없다')
    code, said = run('alone')
    al = json.loads((night / 'alone.json').read_text(encoding='utf-8'))
    check(code == 0 and all(a['status'] == '답함' for a in al['answers']) and len(al['answers']) == 5 and page('answers.html').count('class="two"') == 10 and '답을 다 받기까지' in page('answers.html'), f'alone — 하나에게 한꺼번에 다섯({al["wall_seconds"]}초), 두 방법의 답이 사건마다 나란히 보인다')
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
    five = json.loads((night / 'answers.json').read_text(encoding='utf-8'))
    code, said = run('order')
    check(code != 0 and '표에 없는 일' in said, 'order — 표준 작업 표에 없는 정비가 있으면 순서를 정하지 않고 알린다')
    five['answers'][4]['work'] = five['answers'][4]['work'][:1]
    moved = json.loads(json.dumps(five))
    moved['answers'][3]['경보'] = moved['answers'][2]['경보']
    (night / 'answers.json').write_text(json.dumps(moved, ensure_ascii=False), encoding='utf-8')
    code, said = run('order')
    check(code != 0 and '사건 4의 답은 지금과 다르게 묶였을 때' in said, 'order — 다시 묶어 사건이 달라졌으면 옛 답을 다른 설비에 붙이지 않고 멈춘다')
    (night / 'answers.json').write_text(json.dumps(five, ensure_ascii=False), encoding='utf-8')
    code, said = run('order')
    plan = json.loads((night / 'order.json').read_text(encoding='utf-8'))
    check(code == 0 and plan['할 일을 모두 더하면'] == 8 and plan['오늘 쓸 수 있는 시간'] == 5 and plan['이미 잡힘'][0]['정비'] == '쿨러 핀 세척' and '새로 할 정비는 8시간인데, 오늘 쓸 수 있는 시간은 5시간입니다' in page('order.html'), f'order — 할 일 8시간, 쓸 수 있는 5시간. 오늘 {[w["정비"] for w in plan["오늘"]]} · 미룸 {[w["정비"] for w in plan["미룸"]]}')
    code, said = run('report')
    made = json.loads((night / 'report.json').read_text(encoding='utf-8'))
    check(code == 0 and len(made['물은 것']) == 1 and '74 %' in made['물은 것'][0]['answer'], 'report — 되묻고 받은 답이 보고서에 남는다')
    check('1번까지만 묻습니다' in state['refused'], 'report — 한 사건에 두 번째 물음은 막는다')
    before = [m['role'] for m in state['again'][0]]
    check(before[0] == 'system' and before.count('tool') >= 1 and before[-1] == 'user' and before[-2] == 'assistant', f'되묻기 — 처음 조사한 대화가 그대로 함께 간다({len(before)}개의 글)')
    check([w['정비'] for w in made['오늘']] == [w['정비'] for w in plan['오늘']] and all(w['까닭'].endswith('의 까닭') for w in made['미룸']) and page('report.html').count('class="way"') == 2 and 'data-now="5"' in page('report.html'), 'report — 고를 수 있는 것이 나란히 보이고, 순서와 시간은 코드가 옮기고 까닭은 에이전트가 쓴다')
    check({w['key']: w['판단'] for w in made['미룸']} == {w['key']: '미뤄도 된다' for w in plan['미룸']}, 'report — 미룬 정비마다 정해진 말로 판단을 받는다')
    late = next(w for w in made['미룸'] if w['key'] == '5-1')
    check(late['까닭'] == '3호기 쿨러 팬 점검의 까닭' and list(late).index('까닭') == list(late).index('판단') + 1, f'report — 정비 앞에 붙은 번호를 부르는 이름으로 바꾸고, 판단 바로 아래에 까닭을 둔다 — {late["까닭"]}')
    first = (night / 'report.json').read_text(encoding='utf-8')
    state['torn'] = 1
    code, said = run('report')
    made = json.loads((night / 'report.json').read_text(encoding='utf-8'))
    check(code == 0 and '한 번 더 맡깁니다' in said and len(made['미룸']) == len(plan['미룸']) and len(made['물은 것']) == 1, 'report — 답의 JSON이 깨져 읽지 못하면 한 번 더 맡긴다')
    state['torn'] = 2
    code, said = run('report')
    check(code != 0 and '두 번 다 읽지 못해' in said and 'Traceback' not in said, 'report — 두 번 다 깨졌으면 멈추고 알린다')
    state['torn'] = 0
    (night / 'report.json').write_text(first, encoding='utf-8')
    state['more'], state['cut'] = True, '미룸 5-1'
    code, said = run('review')
    made, log = (json.loads((night / n).read_text(encoding='utf-8')) for n in ('report.json', 'review.json'))
    check(code == 0 and '고쳐 씁니다 — 2줄을 하나씩, 동시에 맡깁니다.' in said and '미룸 5-1 3호기 쿨러 팬 점검: 종합 에이전트가 고쳐 쓰지 못했다 — LLM의 답이 한 번의 답 길이 한도' in said and made['함께 읽고 알게 된 것'][0]['알게 된 것'] == '바로잡은 이야기'
          and next(w for w in made['미룸'] if w['key'] == '5-1')['판단'] == '미뤄도 된다' and len(made['검토']) == 1 and '짚였지만 고쳐지지 않은 것 — 미룸 5-1 3호기 쿨러 팬 점검: 냉각 효율이' in made['검토'][0] and '고쳐지지 않은 것' in page('report.html'),
          'review — 짚인 줄마다 나눠 고쳐 쓰고, 한 줄이 답 길이 한도에 닿아도 멈추지 않는다. 고치지 못한 줄은 보고서에 그렇다고 남는다')
    (night / 'report.json').write_text(first, encoding='utf-8')
    state['more'], state['cut'] = '끝까지', ''
    code, said = run('review')
    made, log = (json.loads((night / n).read_text(encoding='utf-8')) for n in ('report.json', 'review.json'))
    check(code == 0 and len(log) == 2 and made['함께 읽고 알게 된 것'][0]['알게 된 것'] == '바로잡은 이야기' and len(made['검토']) == 1 and made['검토'][0].startswith('짚였지만 고쳐지지 않은 것 — 함께 읽고 알게 된 것 1') and '짚였지만 고쳐지지 않은 것' in page('report.html'),
          'review — 고쳐 써도 다시 짚인 「함께 읽고 알게 된 것」은 빼지 않고 두고, 짚인 것을 보고서 맨 아래에 남긴다(사람이 읽고 정한다)')
    (night / 'report.json').write_text(first, encoding='utf-8')
    state['more'], state['cut'], state['keep'] = False, '', True
    code, said = run('review')
    made, log = (json.loads((night / n).read_text(encoding='utf-8')) for n in ('report.json', 'review.json'))
    check(code == 0 and len(log) == 1 and '그대로 두었다' in said and '두 번째 확인' not in said and '그대로 두었다' in made['검토'][0], 'review — 종합 에이전트가 짚은 것이 틀렸다고 보면 그대로 두고, 둘의 말이 다르다고 보고서에 남긴다')
    (night / 'report.json').write_text(first, encoding='utf-8')
    state['keep'] = '빈 줄'
    code, said = run('review')
    made, was = json.loads((night / 'report.json').read_text(encoding='utf-8')), json.loads(first)
    check(code == 0 and '그대로 두었다' in said and '지웠다' not in said and all(len(made[k]) == len(was[k]) for k in ('정할 것', '미룸', '함께 읽고 알게 된 것')), 'review — {"정할 것 1": {}}처럼 빈 것으로 답하면 고칠 것이 없다는 뜻이다. 그 줄을 지우지 않는다')
    (night / 'report.json').write_text(first, encoding='utf-8')
    state['keep'] = False
    code, said = run('review')
    made, log = (json.loads((night / n).read_text(encoding='utf-8')) for n in ('report.json', 'review.json'))
    check(code == 0 and len(log) == 2 and [x['줄'] for x in log[0]['검토자']] == ['미룸 5-1'] and log[1]['검토자'] == [] and log[0]['검사 코드'] == [] == log[1]['검사 코드'], 'review — 줄마다 켠 검토자가 하나를 짚고, 고쳐 쓴 뒤 두 번째 확인은 이상 없음')
    seen = [u for _, _, u, _ in state['seen'] if u.startswith('회의에 낼 보고서의 한 줄입니다')]
    check(seen and all('정비 순서표 — 시간과 순서는 코드가' in u and '오늘 할 정비(쓸 수 있는 5시간 가운데' in u for u in seen), 'review — 검토자도 순서표를 함께 받아, 정비 시간이 어디서 나왔는지 되묻지 않는다')
    check('사건 번호는 묶은 차례이지 설비 번호가 아니니' in state['lead'] and '유온은 기름의 온도입니다' in state['lead'], 'report — 종합 에이전트에게 사건 번호와 설비 번호가 다르다는 것, 센서가 재는 것을 알린다')
    check(seen and all('정비팀에 미리 잡혀 있던 오늘 일: ' in u for u in seen), 'review — 종합 에이전트가 받은 「이미 잡힌 정비」를 검토자도 받는다')
    check(all('순서표와 다르다는 것만으로는 틀린 것이 아닙니다' in u for u in seen if '「미룸 ' in u.split('사건과 경보')[0] or '「정할 것 ' in u.split('사건과 경보')[0]), 'review — 「미루면 안 된다」는 판단과 순서를 바꾸는 안은 순서표와 달라도 틀린 것이 아니라고 맡기는 글이 알린다')
    check(f'첫 번째 확인 — 보고서에서 확인할 줄 {len(made["미룸"]) + 2}개를' in said and '두 번째 확인 — 보고서에서 확인할 줄 2개를 검토자 에이전트 2개에게' in said and '미룸 5-1 3호기 쿨러 팬 점검: 냉각 효율이' in said, 'review — 정할 것 · 미룸 · 함께 읽고 알게 된 것의 줄마다 하나씩, 두 번째는 고친 줄과 따라 바뀐 정할 것만 보고, 짚은 줄이 어느 설비의 무슨 정비인지 보인다')
    check('조치가 안 되는 것으로 드러나도 지우지 않습니다' in state['fix'] and '읽는 사람이 아는 말로 바꿔 씁니다' in state['fix'], 'review — 고쳐 쓰는 글에 사람이 정할 칸은 지우지 말고 읽는 사람에 맞춰 쓰라고 적는다')
    check('앞에서 되물어서 받은 답' in state['fix'] and '74 %까지 내려왔습니다' in state['fix'] and '앞에서 되물어서 받은 답' not in state['lead'] and '회의는 오늘 08:00에 시작하고' in state['lead'], 'review — 고쳐 쓰는 종합 에이전트도 되물어 받은 답을 읽는다(없으면 되물어 알아낸 것을 근거 없다며 지운다)')
    check([w['정비'] for w in made['오늘']] == [w['정비'] for w in plan['오늘']] and made['함께 읽고 알게 된 것'][0]['알게 된 것'] == '16호기도 팬 진동부터 시작했고 3호기가 뒤를 따른다. 9·10·11·12호기는 아니다' and made['정할 것'] == [DECIDE('3호기를 오늘 넣고 무엇을 뺄까요?')], 'review — 짚지 않은 줄과 코드가 옮긴 줄은 그대로, 정할 것만 함께 바뀐다')
    check(next(w for w in made['미룸'] if w['key'] == '5-1')['판단'] == '미루면 안 된다' and '앞서 쓴 보고서' in state['fix'] and '미룸 5-1: 냉각 효율이' in state['fix'] and '"왜 지금": ' in state['fix'] and 'data-now="6"' in page('report.html') and 'report.html#checked' in page('groups.html'), 'review — 종합 에이전트가 짚인 줄을 받아 고친다')
    broken = json.loads(json.dumps(made))
    broken['오늘'][0]['정비 시간'] = 3.0
    broken['함께 읽고 알게 된 것'][0]['알게 된 것'] = '16호기 팬 진동은 9.99였다'
    next(w for w in broken['미룸'] if w['key'] == '5-1')['판단'] = '미뤄도 된다'
    (night / 'report.json').write_text(json.dumps(broken, ensure_ascii=False), encoding='utf-8')
    code, said = run('review', '--no-fix')
    log = json.loads((night / 'review.json').read_text(encoding='utf-8'))
    check(code == 0 and len(log) == 1 and {x['줄'] for x in log[0]['검사 코드']} == {f'오늘 {broken["오늘"][0]["key"]}'} and {x['줄'] for x in log[0]['검토자']} == {'미룸 5-1', '함께 읽고 알게 된 것 1'} and '순서표 ' in log[0]['검사 코드'][0]['무엇이'], f'review --no-fix — 일부러 틀린 세 줄을 나눠 잡는다. 없는 숫자는 코드가 찾아 검토자에게 넘긴다 — {log[0]["검사 코드"]}')
    check(json.loads((night / 'report.json').read_text(encoding='utf-8')) == broken, 'review --no-fix — 보고서는 그대로 둔다')
    code, said = run('show')
    check(code == 0 and '화면: output/nights/2026-12-03/report.html' in said, 'show — 가장 뒤 단계의 화면을 다시 연다')
    state['silent'] = True
    code, said = run('review', '--no-fix')
    check('확인을 끝내지 못한 줄 1개' in said and '확인을 끝내지 못했다 — 「판정」 칸에' in said, 'review — 판정이 없는 답은 이상 없음으로 넘기지 않고, 왜 끝내지 못했는지 알린다')
    state['silent'] = '글'
    code, said = run('review', '--no-fix')
    check('확인을 끝내지 못한 줄' not in said and '글로 적은 답이다' in said, 'review — JSON 대신 「판정: 다르다 …」처럼 글로 적은 답도 읽는다')
    p = lab / 'app/features/reviewer/tools.py'
    check(not p.exists() and 'read_margin' in (lab / 'app/features/investigator/tools.py').read_text(encoding='utf-8'), '검토자는 조사 에이전트의 도구 파일을 함께 쓴다')
    p.write_text('def look_again(asset: str) -> dict:\n    \"\"\"설비 하나를 다시 본다.\"\"\"\n    return {}\n', encoding='utf-8')
    code, said = run('review', '--no-fix')
    check(code != 0 and '검토자 에이전트를 켜지 못했습니다 — app/features/reviewer/tools.py:' in said and 'look_again' in said, 'review — 검토자의 도구 파일이 잘못되면 줄마다 끝내지 못했다고 하지 않고 어디가 틀렸는지 알리고 멈춘다')
    p.unlink()
    code, said = run('each', '12')
    traces = [json.loads(x.read_text(encoding='utf-8')) for x in (lab / 'output/trace').glob('*--alarm-12.json')]
    check(len(traces) == 1 and '쿨러 경보가 없어 판단하지 않습니다' in json.dumps(traces[0], ensure_ascii=False), 'judge_actions — 팬 진동 경보에는 쿨러 판단을 내지 않는다')
    p = lab / 'app/features/investigator/brief.md'
    keep = p.read_text(encoding='utf-8')
    p.write_text(keep + '{{원인}}', encoding='utf-8')
    code, said = run('investigate')
    check(code != 0 and '{{원인}}' in said and '채울 수 없는 자리' in said, '채울 수 없는 자리가 있으면 켜기 전에 멈춘다')
    p.write_text(keep.replace('{{경보}}', '아래 경보'), encoding='utf-8')
    code, said = run('investigate')
    check(code != 0 and '{{경보}}' in said and '자리가 없습니다' in said, '사건마다 달라지는 것이 들어갈 자리가 빠지면 켜기 전에 멈춘다')
    p.write_text(keep, encoding='utf-8')
    spec = util.spec_from_file_location('checking', lab / 'app/features/check_report.py')
    m = util.module_from_spec(spec)
    spec.loader.exec_module(m)
    empty = {'오늘': [], '미룸': [{'key': '1-1', '사건': 1, '설비': 'HYD-22', '정비': '어큐뮬레이터 질소 보충', '정비 시간': 1.0}], '물은 것': []}
    facts = {'경보': [{'asset': 'HYD-22'}], '사건': [], '순서': {'오늘': [], '미룸': empty['미룸'], '이미 잡힘': []}, '답': [], '이미 등록된 요청': [{'설비': 'HYD-22', '정비': '어큐뮬레이터 질소 보충', '상태': '대기', '번호': 'MR-2611-021'}], '줄': {'정할 것 1': '5호기를 세울지'}, '검토자가 본 자료': []}
    found = [x['무엇이'] for x in m.check(empty, facts)]
    check(any('MR-2611-021' in x for x in found) and any('5호기' in x and '울리지 않은' in x for x in found), f'검사 코드 — 이미 등록된 요청과 그 밤에 없던 설비를 짚는다 — {found}')
    leaked = [x.name for x in (lab / 'output').rglob('*') if x.is_file() and KEY in x.read_text(encoding='utf-8', errors='ignore')]
    check(not leaked, '키가 결과에 남지 않는다')
    (lab / '.env').unlink()
    print('실패', *bad, sep='\n  ') if bad else print('모두 통과')
    return bool(bad)


if __name__ == '__main__':
    sys.exit(main())
