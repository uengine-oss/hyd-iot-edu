"""8회차 실습 5편 배관의 시험 — 가짜 LLM과 가짜 그래프로 어젯밤을 받아 오는 데서 승인한 것만 등록되는 데까지, 그리고 감지 기준 한 줄을 더해 다시 돌리는 데까지 본다. 돈 · Docker가 들지 않는다.

    python reference/session8_night_morning_trials.py <빈 폴더>      # 1분 남짓. 종료 0 = 모두 통과
가짜 LLM은 정비를 올릴 때 보고서에 없는 정비 하나와 같은 정비 두 번을 일부러 끼워 넣는다. 정비 요청 서버는 비어 있는 다른 자리(포트)에 띄워, 켜져 있을지 모르는 8765의 서버를 건드리지 않는다.
"""
import csv
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE), str(HERE / 'reference')]
import build_session8_night as B  # noqa: E402
from session8_night_team_trials import STUB  # noqa: E402

KEY = 'sk-fake-session8-morning'
WORK = {'HYD-01': ['쿨러 핀 세척'], 'HYD-11': ['주 펌프(A) 체적 효율 측정', '주 펌프(A) 축 씰 교체'], 'HYD-13': ['냉각수 스트레이너 청소'], 'HYD-14': ['쿨러 팬 점검', '쿨러 팬 벨트 교체'], 'HYD-20': ['통신 점검']}
SILENCE = 'NO_DATA,값이 들어오지 않음,,SILENCE > 300,0,SILENCE < 60,직접 정함\n'
bad, state = [], {'asked': [], 'specs': [], 'back': []}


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
        call = lambda n, name, args: {'id': f'c{turn}-{n}', 'type': 'function', 'function': {'name': name, 'arguments': json.dumps(args, ensure_ascii=False)}}
        calls, answer = [], '끝'
        if user.startswith('같은 사건일'):
            answer = {'함께 묶을 것': '없음', '까닭': '달라진 값이 서로 다르다'}
        elif user.startswith('밤사이 사건마다'):
            state['lead'] = user
            keys = re.findall(r'답에 쓸 번호 (\d+-\d+)', user)
            answer = {'정할 것': ['11호기 축 씰을 언제 바꿀지'], '미룬 정비': {k: {'판단': '미뤄도 된다', '까닭': '밤새 더 나빠지지 않았다'} for k in keys}, '함께 읽고 알게 된 것': [], '확인하지 못한 것': []}
        elif user.startswith('회의에 낼 보고서의 한 줄'):
            state['review'] = user
            answer = {'판정': '맞다', '짚은 것': '없음', '본 자료': 'PS1'}
        elif user.startswith('회의에 낼 보고서를 확인까지'):
            if turn == 0:
                state['specs'] = body['tools']
                cards = re.findall(r'(?m)^- 사건 (\d+) · (.+?) · 첫 경보 (\S+) ·', user)
                works = re.findall(r'(?m)^- 설비 (.+?) / 할 일 (.+?) / (.+)$', user)
                state['asked'].append([(a, t) for a, t, _ in works])
                calls = [('write_incident_record', {'night': '2026-12-09', 'asset': a, 'first_alarm': t, 'cause': f'{a}의 원인'}) for _, a, t in cards]
                calls += [('create_request', {'asset': a, 'task': t, 'due': (re.findall(r'\d{4}-\d\d-\d\d', d) or [''])[0]}) for a, t, d in works]
                calls += [calls[-1], ('create_request', {'asset': 'HYD-05', 'task': '펌프 통째로 교체', 'due': '2026-12-10'})]
            else:
                state['back'] = [m['content'] for m in body['messages'] if m['role'] == 'tool']
        else:
            asset = re.search(r'HYD-\d\d', user)[0]
            if turn == 0:
                calls = [('read_values', {'asset': asset, 'tag': 'TS1', 'start': '2026-12-10T00:00:00+09:00', 'end': '2026-12-10T06:00:00+09:00'})]
            answer = {'원인': f'{asset}의 원인', '근거': f'{asset}의 값', '지금 할 조치': '없음', '정비': WORK[asset], '확인하지 못한 것': '없음'}
        message, why = (({'role': 'assistant', 'content': None, 'tool_calls': [call(n, *c) for n, c in enumerate(calls)]}, 'tool_calls') if calls
                        else ({'role': 'assistant', 'content': answer if isinstance(answer, str) else json.dumps(answer, ensure_ascii=False)}, 'stop'))
        data = json.dumps({'id': 'f', 'model': 'fake', 'choices': [{'index': 0, 'finish_reason': why, 'message': message}], 'usage': {'prompt_tokens': 1000, 'completion_tokens': 100}}, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def table(path):
    return list(csv.DictReader(path.open(encoding='utf-8'))) if path.is_file() else []


def main():
    root = Path(sys.argv[1])
    lab, system = root / B.NAME, root / 'maintenance-system'
    if not lab.exists():
        B.build(lab, reference=True)
    (lab / 'app/utils/graph.py').write_text(STUB, encoding='utf-8')
    relay = ThreadingHTTPServer(('127.0.0.1', 0), Relay)
    threading.Thread(target=relay.serve_forever, daemon=True).start()
    (lab / '.env').write_text(f'OPENAI_BASE_URL=http://127.0.0.1:{relay.server_port}/v1\nLLM_API_KEY={KEY}\nLLM_MODEL=coding\n', encoding='utf-8')
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        port = s.getsockname()[1]
    settings = lab / 'app/features/lead/agent.json'
    opened = settings.read_text(encoding='utf-8').replace('8765', str(port))
    server_file = system / 'request_server.py'
    server_file.write_text(server_file.read_text(encoding='utf-8').replace("PORT, PATH = '127.0.0.1', 8765", f"PORT, PATH = '127.0.0.1', {port}"), encoding='utf-8')
    env = {k: v for k, v in os.environ.items() if k not in ('PYTHONUTF8', 'LAB_NIGHT')}

    def run(*args):
        r = subprocess.run([sys.executable, 'run.py', *args, *(['--no-open'] if args[0] in ('morning', 'request') else [])], cwd=lab, capture_output=True, env=env)
        return r.returncode, (r.stdout + r.stderr).decode('utf-8')

    night = lab / 'output/nights/2026-12-09'
    pending = lambda: {(e['arguments']['asset'], e['arguments']['task']): e for e in (json.loads(p.read_text(encoding='utf-8')) for p in sorted((lab / 'output/pending').glob('*.json')))}
    before = table(system / 'requests.csv')
    business = {n: (lab / 'data/business' / n).read_text(encoding='utf-8') for n in ('crew.csv', 'orders.csv')}
    check(not (lab / 'data/nights/2026-12-09').exists() and not any(x in p.read_text(encoding='utf-8', errors='ignore') for x in ('2026-12-09', 'MO-1209') for part in ('app', 'data') for p in (lab / part).rglob('*') if p.is_file() and p.suffix != '.pyc' and 'values' not in p.parts),
          '어젯밤 자료는 정비팀 시간과 생산 오더까지 처음 랩 폴더에 없다')
    settings.write_text(opened, encoding='utf-8')
    away = root / '치워 둔 값'
    (root / 'plant-data').rename(away)
    code, said = run('morning')
    check(code != 0 and '랩 폴더 옆에 있어야 할 plant-data' in said and '2026-12-03' not in said, 'morning — 값이 모이는 곳을 찾지 못하면 지난주 밤을 어젯밤으로 알고 돌지 않고 멈춘다')
    away.rename(root / 'plant-data')
    code, said = run('morning')
    check(code != 0 and '켜져 있지 않습니다' in said and 'request_server.py' in said and not (night / 'alarms.csv').exists(), 'morning — 요청 서버가 꺼져 있으면 시작하기 전에 켜는 법을 알린다')
    turn_on = lambda folder: subprocess.Popen([sys.executable, '-X', 'utf8', 'request_server.py'], cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    other = root / '다른 실습'
    shutil.copytree(system, other)
    server = turn_on(other)
    server.stdout.readline()
    code, said = run('morning')
    check(code != 0 and '다른 실습 폴더의 정비 요청 서버입니다' in said and 'Ctrl+C' in said and not (night / 'alarms.csv').exists(), 'morning — 같은 자리에 다른 실습의 서버가 켜져 있으면 시작하기 전에 알린다')
    second = turn_on(system)
    said = second.communicate(timeout=20)[0].decode('utf-8')
    check(second.returncode == 1 and '다른 실습 폴더의 정비 요청 서버가 켜져 있습니다' in said, f'정비 요청 서버 — 같은 자리에 둘이 말없이 함께 켜지지 않는다 — {said.strip()[:120]}')
    server.kill()
    server.wait()
    server = turn_on(system)
    try:
        server.stdout.readline()
        threading.Thread(target=server.stdout.read, daemon=True).start()      # 아무도 읽지 않으면 파이프가 가득 차 서버가 글을 찍다 멈춘다
        second = turn_on(system)
        said = second.communicate(timeout=20)[0].decode('utf-8')
        check(second.returncode == 0 and '벌써 켜져 있습니다 — 그것을 그대로 씁니다' in said, '정비 요청 서버 — 같은 서버를 두 번 켜면 그대로 쓰라고 알린다')
        begin = time.perf_counter()
        code, said = run('morning')
        print(f'  morning {time.perf_counter() - begin:.0f}초')
        made = pending()
        check(code == 0 and '경보 7건 → 사건 4개' in said and '에이전트가 확인 — 11호기 · 13호기: 따로 둠' in said and '[7/7]' in said, 'morning — 어젯밤을 받아 감지부터 정비 요청까지 차례로 돈다' + ('' if code == 0 else '\n' + said[-1500:]))
        got = {n: (lab / 'data/business' / n).read_text(encoding='utf-8') for n in business}
        check(all(got[n].startswith(business[n]) for n in got) and got['crew.csv'].count('2026-12-09,') == 3 and got['orders.csv'].count('MO-1209-') == 20 and not (lab / 'data/nights/2026-12-09/business').exists(), 'morning — 그날 정비팀 시간 세 줄과 생산 오더 스무 줄이 업무 표 끝에 이어진다')
        check(set(made) == {(a, t) for a in ('HYD-01', 'HYD-11', 'HYD-13', 'HYD-14') for t in WORK[a]}, f'정비 {len(made)}건이 모두 승인 대기에 멈췄다')
        check(table(system / 'requests.csv') == before, '승인하기 전에는 정비 요청 서버에 아무것도 등록되지 않는다')
        check(len(table(system / 'incident_records.csv')) == 4 and '사건 기록 4건은 사람에게 묻지 않고 바로 남겼습니다.' in said, '사건 기록 네 건은 묻지 않고 바로 남고, 그렇게 했다고 화면에 나온다')
        judge = lambda asset: subprocess.run([sys.executable, '-X', 'utf8', '-c', f"import json; from app.features.investigator.tools import judge_actions as j; print(json.dumps(j('{asset}', '2026-12-10T06:00:00+09:00'), ensure_ascii=False))"],
                                             cwd=lab, capture_output=True, env=env | {'LAB_NIGHT': '2026-12-09'}).stdout.decode('utf-8')
        water, air = judge('HYD-13'), judge('HYD-14')
        check('설정표에 없어 판단하지 않았습니다' in water and '예상_유온' not in water and '"예상_유온": 53.1' in air and '끝에 가서 닿는 온도' in air,
              'judge_actions — 물로 식히는 설비에는 팬의 식으로 셈한 예상을 내주지 않고, 팬으로 식히는 설비에는 무엇을 셈한 예상인지 함께 알린다')
        props = {t['function']['name']: t['function']['parameters']['properties'] for t in state['specs']}
        check(set(props) == {'list_requests', 'create_request', 'write_incident_record'} and set(props['create_request']) == {'asset', 'task', 'due'}, '정비를 올릴 때 에이전트에게는 서버의 도구만, 시간 · 부품 · 근거 · 요청한 사람 칸은 보이지 않는다')
        check(sum('이미 올렸습니다' in x for x in state['back']) == 1 and sum('올릴 정비에 「HYD-05' in x for x in state['back']) == 1, '같은 정비 두 번과 보고서에 없는 정비는 받지 않는다')
        seal, fan = made['HYD-11', '주 펌프(A) 축 씰 교체'], made['HYD-14', '쿨러 팬 벨트 교체']
        check(seal['arguments']['due'] == '' and seal['arguments']['hours'] == 4 and seal['arguments']['parts'] == 'P-PMP-SEAL' and fan['arguments']['due'] == '2026-12-10', '미룬 정비는 언제까지가 비어 있고, 시간과 부품은 코드가 채운다')
        view = {v['name']: v.get('value') or v.get('problem') for v in fan['view']}
        raw = [f'{float(r["value"]):g} mm/s ({r["measured_at"][11:16]})' for r in csv.DictReader((lab / 'data/nights/2026-12-09/values/HYD-14.csv').open(encoding='utf-8')) if r['tag'] == 'VS1']
        vs1 = next(r for r in view['센서가 잰 값'] if r['센서'] == '팬 진동 VS1')
        check(any('처짐 15 mm' in r['적힌 글'] for r in view['점검 기록']) and view['이미 등록된 요청']['requests'] == [] and view['생산 일정'][0]['설비'] == 'HYD-14' and all(vs1[k] in raw for k in ('한 시간 앞', '경보 때', '밤의 끝')),
              f'초안 옆에 기록이 그대로 붙는다 — 진동 {vs1["한 시간 앞"]} → {vs1["경보 때"]} → {vs1["밤의 끝"]}')
        page = (lab / 'output/approvals.html').read_text(encoding='utf-8')
        check(all(x in page for x in ('<b>11호기 주 펌프(A) 축 씰 교체</b>', '<dt>부품</dt><dd>P-PMP-SEAL</dd>', '<dt>언제까지</dt><dd class=empty>(빈 칸)</dd>', '처짐 15 mm', 'data-now="7"', 'nights/2026-12-09/report.html', '에이전트의 설명</h4><p>14호기의 원인</p>')), '승인 화면에 초안의 값과 빈 칸이 우리말 이름으로, 그 아래 에이전트의 설명이, 옆에 원래 기록이 보이고 앞 단계의 화면으로 건너간다')
        number = lambda key: str(pending()[key]['number'])
        code, said = run('approve', number(('HYD-01', '쿨러 핀 세척')), '--by', '홍길동')
        now = table(system / 'requests.csv')
        check(code == 0 and len(now) == len(before) + 1 and now[-1]['requested_by'] == '홍길동(아침 담당자)' and now[-1]['asset'] == 'HYD-01' and now[-1]['request_id'] == 'MR-2612-007', f'승인한 것만 등록된다 — {now[-1]["request_id"]} · {now[-1]["requested_by"]}')
        code, said = run('approve', number(('HYD-11', '주 펌프(A) 축 씰 교체')), '--by', '홍길동')
        check('언제까지(due) 칸이 비어' in said and len(table(system / 'requests.csv')) == len(before) + 1, '언제까지가 빈 채로 승인하면 서버가 받지 않고 까닭을 알린다')
        shown = json.loads(opened)
        shown['approval_view'] = [v for v in shown['approval_view'] if v['name'] != '점검 기록'] + [{'name': '다시 붙인 점검 기록', 'tool': 'inspection_lines', 'arguments': {'asset': '{asset}'}}]
        settings.write_text(json.dumps(shown, ensure_ascii=False), encoding='utf-8')
        code, said = run('pending', '--no-open')
        again = pending()['HYD-14', '쿨러 팬 벨트 교체']
        check(code == 0 and [v['name'] for v in again['view']][-1] == '다시 붙인 점검 기록' and any('처짐 15 mm' in r['적힌 글'] for r in again['view'][-1]['value']) and '다시 붙인 점검 기록' in (lab / 'output/approvals.html').read_text(encoding='utf-8') and again['number'] == fan['number'],
              'pending — 올린 뒤에 「승인할 때 붙여 보일 것」을 고치면 기다리는 초안에도 다시 붙는다')
        settings.write_text(opened, encoding='utf-8')
        run('pending', '--no-open')
        code, said = run('edit', number(('HYD-11', '주 펌프(A) 축 씰 교체')), '언제까지=2026-12-11', '--by', '홍길동')
        check(code == 0 and table(system / 'requests.csv')[-1]['due'] == '2026-12-11', '언제까지를 화면에 보이는 이름으로 채워 고쳐서 승인하면 등록된다')
        code, said = run('reject', number(('HYD-14', '쿨러 팬 벨트 교체')), '--reason', '점검해 보고 정한다', '--by', '홍길동')
        log = table(lab / 'output/approvals.csv')
        check(code == 0 and len(table(system / 'requests.csv')) == len(before) + 2 and log[-1]['사유'] == '점검해 보고 정한다' and {r['이름'] for r in log} == {'홍길동'}, '반려한 것은 등록되지 않고, 누가 왜 정했는지가 남는다')

        code, said = run('request', '1')
        check(code == 0 and '새로 올릴 정비 요청이 없습니다' in said and f'output/pending/에서 {number(("HYD-01", "쿨러 핀 세척"))}.json을 지우고' in said, 'request — 이미 정한 것은 다시 올리지 않고, 연습으로 다시 하는 법을 알린다')
        code, said = run('request', '1호기')
        check(code != 0 and '사건 번호로 고릅니다' in said and '1번 1호기' in said, 'request 1호기 — 어느 사건이 어느 설비인지 보인다')
        code, said = run('order', '--no-open')
        check(said.startswith('2026-12-09 밤을 봅니다 — 다른 밤을 보려면 뒤에 --night 2026-12-03'), '밤이 둘이면 어느 밤을 보는지 첫 줄에 알린다')
        rules = lab / 'app/features/detection_rules.csv'
        rules.write_text(rules.read_text(encoding='utf-8') + SILENCE, encoding='utf-8')
        roles = lab / 'app/features/approval_roles.py'
        roles.write_text("def who_approves(tool, arguments):\n    return '설비보전팀장' if (arguments.get('stop_hours') or 0) > 0 else '아침 담당자'\n", encoding='utf-8')
        settings.write_text(opened.replace('"needs_approval"', '"approval_roles": "app/features/approval_roles.py",\n "needs_approval"'), encoding='utf-8')
        fan_pending = lab / 'output/pending' / f'{pending()["HYD-14", "쿨러 팬 점검"]["number"]}.json'
        fan_pending.unlink()                                          # 실전반 단계를 보려고 설비를 세우는 정비 하나를 다시 올리게 한다
        state['asked'].clear()
        begin = time.perf_counter()
        code, said = run('morning')
        print(f'  다시 morning {time.perf_counter() - begin:.0f}초')
        check(code == 0 and '경보 8건 → 사건 5개' in said and '경보가 그대로인 사건 4개는' in said and '사건 1개를 조사 에이전트 1개에게' in said, '기준 한 줄을 더해 다시 돌리면 20호기만 새로 조사한다' + ('' if code == 0 else '\n' + said[-1500:]))
        answers = json.loads((night / 'answers.json').read_text(encoding='utf-8'))['answers']
        check([a['answer']['원인'][:6] for a in answers] == ['HYD-01', 'HYD-11', 'HYD-13', 'HYD-20', 'HYD-14'] and all(a['answer']['원인'][:6] in (lab / a['trace']).read_text(encoding='utf-8') for a in answers), '사건 번호가 밀려도 답과 실행 기록이 제 사건을 따라간다')
        check(state['asked'] == [[('HYD-20', '통신 점검'), ('HYD-14', '쿨러 팬 점검')]] or state['asked'] == [[('HYD-14', '쿨러 팬 점검'), ('HYD-20', '통신 점검')]], f'회의에서 정한 것과 기다리는 것은 다시 올리지 않는다 — 새로 올린 것 {state["asked"]}')
        check((lab / 'data/business/crew.csv').read_text(encoding='utf-8') == got['crew.csv'], '다시 돌려도 업무 표의 줄이 두 번 붙지 않는다')
        silent = pending()['HYD-20', '통신 점검']
        check(silent['arguments']['source'] == '20호기 01:17 경보' and pending()['HYD-13', '냉각수 스트레이너 청소']['arguments']['source'] == '13호기 01:01 경보', '정비 요청의 근거 — 사건 번호가 밀려도 어느 경보인지 그대로다')
        page = json.loads((night / 'report.json').read_text(encoding='utf-8'))
        told = {(w['설비'], w['정비']): w['결정'] for w in page['오늘'] + page['미룸']}
        check(told['HYD-01', '쿨러 핀 세척'] == '승인 · MR-2612-007' and told['HYD-14', '쿨러 팬 벨트 교체'] == '반려 · 점검해 보고 정한다' and told['HYD-20', '통신 점검'] == '' and '회의에서 이미 정한 정비' in state['lead'] and '「지금 할 조치」)도 회의에서 함께 정했으니' in state['lead'], f'다시 돌린 보고서는 회의에서 정한 것을 안다 — {told["HYD-01", "쿨러 핀 세척"]}')
        plan = json.loads((night / 'order.json').read_text(encoding='utf-8'))
        why = {(w['설비'], w['정비']): w['까닭'] for w in plan['미룸']}
        check(why.get(('HYD-11', '주 펌프(A) 축 씰 교체')) == '회의에서 12월 11일(금)까지 하기로 함' and why.get(('HYD-14', '쿨러 팬 벨트 교체')) == '회의에서 반려함' and plan['오늘'][0]['정비'] == '쿨러 핀 세척'
              and plan['오늘 쓴 시간'] == sum(w['정비 시간'] for w in plan['오늘']) == 6.5 and silent['arguments']['due'] == '2026-12-10',
              f'순서도 회의에서 정한 대로 둔다 — 다른 날로 미뤘거나 반려한 정비는 오늘 시간을 쓰지 않아 20호기가 오늘에 든다(오늘 {plan["오늘 쓴 시간"]:g}시간, 20호기 언제까지 「{silent["arguments"]["due"]}」)')
        check(told['HYD-11', '주 펌프(A) 축 씰 교체'].startswith('고쳐서 승인 · 12월 11일(금)까지 · MR-2612-'), f'언제까지를 고쳐서 승인했으면 보고서에 그 날짜가 함께 보인다 — {told["HYD-11", "주 펌프(A) 축 씰 교체"]}')
        card = lambda asset: next(c for c in state['lead'].split('\n\n') if c.startswith('사건 ') and f'({asset}, ' in c)
        check('- 지금 할 조치: 회의에서 이미 정했다' in card('HYD-01') and '회의에서 이미 정했다' not in card('HYD-20') + card('HYD-14') and '- 1호기 쿨러 핀 세척: 승인 · MR-2612-007' in state['review'],
              '정비를 모두 정한 사건은 「지금 할 조치」도 정했다고 넘기고, 검토자도 회의에서 정한 것을 안다(남은 것이 있는 사건은 그대로)')
        check(silent['received_at'].startswith('2026-12-10T'), f'승인 대기에 찍히는 날짜는 이야기 속 오늘이다 — {silent["received_at"]}')
        code, said = run('registered')
        check(code == 0 and 'MR-2612-007  1호기 쿨러 핀 세척' in said, 'registered — 정비팀에 등록된 요청을 우리말로 보인다')
        view = {v['name']: v.get('value') or v.get('problem') for v in silent['view']}
        check(view['센서가 잰 값'][0].get('마지막 값이 들어온 때', '').startswith('2026-12-10 01:1') and any('통신 모듈' in r['적힌 글'] for r in view['점검 기록']), f'값이 끊긴 설비는 마지막 값이 들어온 때를 보인다 — {view["센서가 잰 값"][0].get("마지막 값이 들어온 때")}')
        fan = pending()['HYD-14', '쿨러 팬 점검']
        code, said = run('approve', str(fan['number']), '--by', '홍길동')
        check(code != 0 and '설비보전팀장 자리에서 정합니다' in said, '실전반 — 설비를 세우는 정비는 아침 담당자 자리에서 승인되지 않는다')
        code, said = run('approve', str(fan['number']), '--by', '이서준', '--as', '설비보전팀장')
        check(code == 0 and table(system / 'requests.csv')[-1]['requested_by'] == '이서준(설비보전팀장)', '실전반 — 팀장 자리에서는 승인되고 등록된다')
        check(silent['approver'] == '아침 담당자' and len(table(system / 'incident_records.csv')) == 5, '세우지 않는 정비는 아침 담당자가 정하고, 사건 기록은 고쳐 쓰여 다섯 건이다')
        roles.write_text("def who_approves(tool, arguments):\n    return '설비보전팀장' if (arguments.get('stop_hours') or 0) > 0 else None\n", encoding='utf-8')
        run('pending', '--no-open')
        shown = (lab / 'output/approvals.html').read_text(encoding='utf-8')
        check('<td>0시간</td><td>아침 담당자</td>' in shown and '<td>0시간</td><td></td>' not in shown, '실전반 — 자리 이름을 돌려주지 않은 초안은 승인 화면에 아침 담당자가 정한다고 나온다')
        brief = lab / 'app/features/investigator/brief.md'
        brief.write_text(brief.read_text(encoding='utf-8') + '\n짧게 적어 주세요.\n', encoding='utf-8')
        code, said = run('investigate', '--changed', '--no-open')
        check(code == 0 and '고치기 전에 받은 답 5개는 쓰지 않고 새로 맡깁니다' in said and '사건 5개를 조사 에이전트 5개에게' in said, '맡기는 글을 고친 뒤에는 앞에서 받은 답을 그대로 쓰지 않는다')
        settings.write_text(opened.replace('"create_request", ', ''), encoding='utf-8')
        code, said = run('request')
        check(code != 0 and '아직 막혀 있습니다' in said, 'request — 등록 도구를 열지 않았으면 어디를 여는지 알린다')
        code, said = run('--night', '2026-12-03', 'detect')
        check(code == 0 and '2026-12-03 밤' in said, '--night로 앞의 밤을 다시 볼 수 있다')
        leaked = [x.name for x in [*(lab / 'output').rglob('*'), *system.rglob('*')] if x.is_file() and KEY in x.read_text(encoding='utf-8', errors='ignore')]
        check(not leaked, '키가 결과에 남지 않는다')
    finally:
        server.kill()
        server.wait()
        (lab / '.env').unlink(missing_ok=True)
    print('실패', *bad, sep='\n  ') if bad else print('모두 통과')
    return bool(bad)


if __name__ == '__main__':
    sys.exit(main())
