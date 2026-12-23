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
    if 'MITIGATED_BY' in query:
        water = 'HX' if params['asset'] in ('HYD-04', 'HYD-08', 'HYD-13', 'HYD-17', 'HYD-23') else 'COOL'
        return {'columns': [], 'rows': sorted([N[r['b']]['id'], N[r['b']]['name'], N[r['b']]['actionType']] for r in G['rels'] if r['type'] == 'MITIGATED_BY' and f'SOP-{water}-' in r['b'])}
    return {'columns': ['x'], 'rows': [['가짜']]}
'''
bad, state = [], {'fail': None, 'busy': 0, 'most': 0, 'seen': [], 'again': [], 'lead': '', 'refused': '', 'fix': '', 'silent': False}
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
            value = ANSWER(numbers[0]) if len(numbers) == 1 else {str(n): ANSWER(n) for n in numbers if n != state['fail']}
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
            return say({'함께 묶을 것': [groups] if 'HYD-09' in user else '없음', '까닭': '캐비닛 온도가 함께 뛰었다' if 'HYD-09' in user else '달라진 값이 서로 다르다'})
        if kind == '검토':
            if turn == 0:
                return ask(call(1, 'read_values', {'asset': 'HYD-03', 'tag': 'CE', 'start': '2026-12-04T04:00:00+09:00', 'end': '2026-12-04T06:00:00+09:00'}))
            if '「이어지는 것 1」 줄' in user and state['silent']:
                return say({'짚은 것': '판정 칸을 빠뜨렸다'})
            wrong = re.search(r'「미룸 5-1」 줄\n.*미뤄도 된다', user)
            return say({'판정': '다르다' if wrong else '맞다', '짚은 것': '냉각 효율이 떨어지는 중이다' if wrong else '없음', '본 자료': 'HYD-03 CE 74.44 %'})
        keys = re.findall(r'(?m)^- (\d+-\d+) ·', user.split('다음 근무일로 미룬 정비')[1])
        final = lambda bad: say({'정할 것': ['3호기를 오늘 볼지'], '미룬 정비': {k: {'판단': '미뤄도 된다' if bad or k != '5-1' else '미루면 안 된다', '까닭': f'{k}의 까닭'} for k in keys},
                                 '이어지는 것': [{'사건': [3, 5], '알게 된 것': '16호기도 팬 진동부터 시작했다'}], '확인하지 못한 것': ['18호기 펌프 케이스 온도']})
        if '확인하다 짚인 곳' in user:
            state['fix'] = user
            return say({'미룸 5-1': {'판단': '미루면 안 된다', '까닭': '냉각 효율이 74.44 %까지 떨어졌다'}, '오늘 3-1': '코드가 옮긴 줄을 바꾸려 한다', '이어지는 것 1': '짚지 않은 줄을 바꾸려 한다', '정할 것 1': '3호기를 오늘 넣고 무엇을 뺄지'})
        if turn == 0:
            state['lead'] = user
            return ask(call(1, 'ask_investigator', {'incident': 5, 'question': '3호기를 월요일까지 두어도 되나?'}))
        if turn == 1:
            return ask(call(2, 'ask_investigator', {'incident': 5, 'question': '한 번 더 묻는다'}))
        state['refused'] = messages[-1]['content']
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
    code, said = run('investigate')
    check(code != 0 and '사건 목록이 아직 없습니다' in said, '사건 목록이 없으면 무엇을 먼저 할지 알리고 멈춘다')
    code, said = run('detect')
    check(code == 0 and '경보 12건' in said, 'detect — ' + said.strip().splitlines()[-1])
    code, said = run('chart', '16', '9', '--tags', 'VS1', 'CE', 'TS1')
    drawn = (lab / 'output/chart.html').read_text(encoding='utf-8')
    check(code == 0 and drawn.count('<polyline') == 6 and drawn.count('stroke-dasharray') == 3 * 3 + 3, 'chart — 두 설비 센서 셋씩, 경보마다 세로선')
    code, said = run('chart', '9', '13', '--tags', 'CE', 'TS4')
    drawn = (lab / 'output/chart.html').read_text(encoding='utf-8')
    check(code == 0 and drawn.count('<polyline') == 3 and '이 설비에는 이 센서가 없습니다' in drawn, 'chart — 견주는 설비 하나에만 없는 센서는 없다고 적고 나머지를 그린다')
    code, said = run('chart', '4', '--tags', 'VS1')
    check(code != 0 and '값 기록에 VS1가 없습니다' in said, 'chart — 없는 센서는 있는 센서를 알려 준다')
    code, said = run('each', '1', '3', '7')
    judged = json.loads((lab / 'output/trace/2026-12-03--alarm-3.json').read_text(encoding='utf-8'))['steps'][0]['tool_runs'][0]
    judged = judged['result'] if isinstance(judged['result'], dict) else json.loads(judged['result'])
    check(code == 0 and '판단_기능이_낸_것' in judged and len(judged['판단_기능이_낸_것']['후보마다_판정']) == 3, f'each — 새 설비 9호기도 판단 기능이 돈다(1순위 {judged.get("판단_기능이_낸_것", {}).get("1순위_조치")})')
    code, said = run('group')
    made = json.loads((night / 'incidents.json').read_text(encoding='utf-8'))
    want = json.loads((B.REFERENCE / 'incidents_2026-12-03.json').read_text(encoding='utf-8'))
    check(code == 0 and [i['alarms'] for i in made] == [i['alarms'] for i in want], f'group — 경보 12건이 사건 {len(made)}개, 네 대는 묶고 16 · 18호기는 떼었다')
    check('답안지의 사건 5개 가운데 똑같이 묶은 것 5개' in said, 'group — 답안지와 맞댄다')
    p = lab / 'app/features/group.py'
    keep = p.read_text(encoding='utf-8')
    for text, word in (("def make_groups(a, s):\n    return {'groups': [{'alarms': [1, 2]}], 'maybe': []}\n", '빠진 경보'), ("def make_groups(a, s):\n    return 1 / 0\n", 'group.py:2'), ("def other():\n    pass\n", 'make_groups(alarms, settings)가 아직 없습니다')):
        p.write_text(text, encoding='utf-8')
        code, said = run('group')
        check(code != 0 and word in said, f'group — 학생 코드가 틀리면 알린다: {said.strip().splitlines()[-1][:90]}')
    p.write_text(keep, encoding='utf-8')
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
    five = json.loads((night / 'answers.json').read_text(encoding='utf-8'))
    code, said = run('order')
    check(code != 0 and '표에 없는 일' in said, 'order — 표준 작업 표에 없는 정비가 있으면 순서를 정하지 않고 알린다')
    five['answers'][4]['work'] = five['answers'][4]['work'][:1]
    (night / 'answers.json').write_text(json.dumps(five, ensure_ascii=False), encoding='utf-8')
    code, said = run('order')
    plan = json.loads((night / 'order.json').read_text(encoding='utf-8'))
    check(code == 0 and plan['할 일을 모두 더하면'] == 8 and plan['오늘 쓸 수 있는 시간'] == 5 and plan['이미 잡힘'][0]['정비'] == '쿨러 핀 세척', f'order — 할 일 8시간, 쓸 수 있는 5시간. 오늘 {[w["정비"] for w in plan["오늘"]]} · 미룸 {[w["정비"] for w in plan["미룸"]]}')
    code, said = run('report')
    made = json.loads((night / 'report.json').read_text(encoding='utf-8'))
    check(code == 0 and len(made['물은 것']) == 1 and '74 %' in made['물은 것'][0]['answer'], 'report — 되묻고 받은 답이 보고서에 남는다')
    check('1번까지만 묻습니다' in state['refused'], 'report — 한 사건에 두 번째 물음은 막는다')
    before = [m['role'] for m in state['again'][0]]
    check(before[0] == 'system' and before.count('tool') >= 1 and before[-1] == 'user' and before[-2] == 'assistant', f'되묻기 — 처음 조사한 대화가 그대로 함께 간다({len(before)}개의 글)')
    check([w['정비'] for w in made['오늘']] == [w['정비'] for w in plan['오늘']] and all(w['까닭'].endswith('의 까닭') for w in made['미룸']) and (night / 'report.html').is_file(), 'report — 순서와 시간은 코드가 옮기고 까닭은 에이전트가 쓴다')
    check({w['key']: w['판단'] for w in made['미룸']} == {w['key']: '미뤄도 된다' for w in plan['미룸']}, 'report — 미룬 정비마다 정해진 말로 판단을 받는다')
    code, said = run('review')
    made, log = (json.loads((night / n).read_text(encoding='utf-8')) for n in ('report.json', 'review.json'))
    check(code == 0 and len(log) == 2 and [x['줄'] for x in log[0]['검토자']] == ['미룸 5-1'] and log[1]['검토자'] == [] and log[0]['검사 코드'] == [] == log[1]['검사 코드'], 'review — 줄마다 켠 검토자가 하나를 짚고, 고쳐 쓴 뒤 두 바퀴째는 이상 없음')
    check(f'줄 {len(made["미룸"]) + 1}개를 검토자' in said and '2바퀴 — 줄 1개를 검토자 1개에게' in said, 'review — 판단한 줄마다 하나씩, 두 바퀴째는 고친 줄만 본다')
    check([w['정비'] for w in made['오늘']] == [w['정비'] for w in plan['오늘']] and made['이어지는 것'][0]['알게 된 것'].startswith('16호기도') and made['정할 것'] == ['3호기를 오늘 넣고 무엇을 뺄지'], 'review — 짚지 않은 줄과 코드가 옮긴 줄은 그대로, 정할 것만 함께 바뀐다')
    check(next(w for w in made['미룸'] if w['key'] == '5-1')['판단'] == '미루면 안 된다' and '앞서 쓴 보고서' in state['fix'] and '미룸 5-1: 냉각 효율이' in state['fix'], 'review — 종합 에이전트가 짚인 줄을 받아 고친다')
    broken = json.loads(json.dumps(made))
    broken['오늘'][0]['정비 시간'] = 3.0
    broken['이어지는 것'][0]['알게 된 것'] = '16호기 팬 진동은 9.99였다'
    next(w for w in broken['미룸'] if w['key'] == '5-1')['판단'] = '미뤄도 된다'
    (night / 'report.json').write_text(json.dumps(broken, ensure_ascii=False), encoding='utf-8')
    code, said = run('review', '--no-fix')
    log = json.loads((night / 'review.json').read_text(encoding='utf-8'))
    check(code == 0 and len(log) == 1 and {x['줄'] for x in log[0]['검사 코드']} == {f'오늘 {broken["오늘"][0]["key"]}', '이어지는 것 1'} and len(log[0]['검토자']) == 1, f'review --no-fix — 일부러 틀린 세 줄을 코드 둘 · 검토자 하나로 나눠 잡는다')
    check(json.loads((night / 'report.json').read_text(encoding='utf-8')) == broken, 'review --no-fix — 보고서는 그대로 둔다')
    state['silent'] = True
    code, said = run('review', '--no-fix')
    check('확인을 끝내지 못한 줄 1개' in said, 'review — 판정이 없는 답은 이상 없음으로 넘기지 않는다')
    code, said = run('each', '12')
    traces = [json.loads(x.read_text(encoding='utf-8')) for x in (lab / 'output/trace').glob('*--alarm-12.json')]
    check(len(traces) == 1 and '쿨러 경보가 없어 판단하지 않습니다' in json.dumps(traces[0], ensure_ascii=False), 'judge_actions — 팬 진동 경보에는 쿨러 판단을 내지 않는다')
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
