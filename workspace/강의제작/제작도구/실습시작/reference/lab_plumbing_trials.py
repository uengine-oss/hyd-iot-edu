"""공용 배관의 7회차부터 쓰는 넷 — 대화(chat) · 로그인 서버(auth) · 도구 결과 기록과 키 없는 재생 · 스킬 프로그램에 앞 도구 결과 넘기기(input_from) — 을
가짜 중계 · 가짜 로그인 MCP 서버 · 가짜 로그인 배관으로 끝까지 돌려 본다. 돈 · 랩 DB · 학생 역 AI를 쓰지 않는다.

5 · 6회차가 그대로인지는 이 시험이 아니라 그 회차의 배관 시험(session5_completed_trials · session6_*_trials)이 본다. 여기서는 그 둘이 기대는 것 하나만 더 본다 —
input_from을 켜지 않은 랩의 run_skill_script 도구 설명이 고치기 전 판(workspace 브랜치의 lab_skills.py)과 글자까지 같은지(같아야 6회차 답 기록의 열쇠가 그대로다).

쓰는 법(저장소 루트에서): PYTHONUTF8=1 .venv314/Scripts/python.exe workspace/강의제작/제작도구/실습시작/reference/lab_plumbing_trials.py --out <새 폴더>
  --out 아래에 시험 랩 둘(keyed · keyless)과 결과.json을 쓴다. 저장소 밖 연습 폴더를 준다(CLAUDE.md 1절).
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import argparse
import json
import os
import shutil
import subprocess
import sys
import threading

HERE = Path(__file__).resolve().parent
S = HERE.parent
REPO = S.parents[3]
TOKENS = {'first': 'tok-old', 'fresh': 'tok-new'}      # 가짜 로그인 배관이 주는 토큰 — 처음 것은 서버가 401로 물리쳐 새로 받기를 시험한다
ROWS = [{'item': '볼트', 'qty': 3}, {'item': '너트', 'qty': 4}]
SAY_1, SAY_2 = '시트의 수량 합계를 내 줘', '고마워, 방금 합계를 한 번 더 말해 줘'

OAUTH = '''"""가짜 로그인 배관(시험용) — token(서비스, refresh)은 lab_mcp가 부르는 꼴대로, login은 확장 명령으로 낸다."""
import json
from pathlib import Path
STATE = Path(__file__).resolve().parents[2] / 'oauth_state.json'
def token(service, refresh=False):
    if not STATE.is_file():
        return None
    s = json.loads(STATE.read_text(encoding='utf-8'))
    if service not in s:
        return None
    if refresh:
        s[service] = s['fresh']
        s['refreshed'] = s.get('refreshed', 0) + 1
        STATE.write_text(json.dumps(s), encoding='utf-8')
    return s[service]
def login(args):
    service = args.targets[0]
    s = json.loads(STATE.read_text(encoding='utf-8')) if STATE.is_file() else {'fresh': 'tok-new'}
    s[service] = s['fresh']
    STATE.write_text(json.dumps(s), encoding='utf-8')
    print(service + '에 로그인했습니다(시험용).')
    return 0
COMMANDS = {'login': ('로그인한다(시험용)', login, 'args')}
'''
TOTAL = '''import json, sys
rows = json.load(sys.stdin)["rows"]
print(sum(r["qty"] for r in rows))
'''
SKILL = '''---
name: sum-sheet
description: 시트의 수량을 더할 때 쓴다.
---
read_sheet 결과를 scripts/total.py에 input_from으로 넘겨 합계를 낸다.
'''
TOOLS = '''def echo(text: str) -> str:
    """받은 글을 그대로 돌려준다.

    Args:
        text: 돌려줄 글.
    """
    return text
'''


class Relay(BaseHTTPRequestHandler):
    """가짜 중계 — 대화의 마지막 사람 말에 따라 정해 둔 차례로 도구를 부르고, 도구 결과를 읽어 답한다."""
    def log_message(self, *a):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        self.server.calls.append(body)
        msgs = body['messages']
        last_user = max(i for i, m in enumerate(msgs) if m['role'] == 'user')
        said, after = msgs[last_user]['content'], msgs[last_user + 1:]
        tools_done = [m for m in after if m['role'] == 'tool']
        if said == SAY_1:
            plan = [('read_sheet', {}), ('run_skill_script', {'name': 'sum-sheet', 'script': 'scripts/total.py', 'input_from': 'read_sheet'})]
            if len(tools_done) < len(plan):
                name, args = plan[len(tools_done)]
                msg = {'role': 'assistant', 'content': None, 'tool_calls': [{'id': f'call_{len(tools_done) + 1}', 'type': 'function',
                                                                            'function': {'name': name, 'arguments': json.dumps(args, ensure_ascii=False)}}]}
                return self.send(msg, 'tool_calls')
            out = json.loads(tools_done[-1]['content'])
            return self.send({'role': 'assistant', 'content': f'합계는 {out["stdout"]}개입니다.'}, 'stop')
        before = [m['content'] for m in msgs[:last_user] if m['role'] == 'assistant' and m.get('content')]
        return self.send({'role': 'assistant', 'content': f'다시 말씀드리면 — {before[-1] if before else "(앞 답 없음)"}'}, 'stop')

    def send(self, message, finish):
        data = json.dumps({'id': 'fake', 'model': 'fake-backend', 'choices': [{'index': 0, 'finish_reason': finish, 'message': message}],
                           'usage': {'prompt_tokens': 10, 'completion_tokens': 5, 'total_tokens': 15}}, ensure_ascii=False).encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class Mcp(BaseHTTPRequestHandler):
    """가짜 로그인 MCP 서버(Streamable HTTP, JSON 답) — Bearer tok-new만 받고, 도구 read_sheet 하나."""
    def log_message(self, *a):
        pass

    def do_POST(self):
        msg = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        auth = self.headers.get('Authorization')
        self.server.seen.append((msg.get('method'), auth))
        if auth != 'Bearer ' + TOKENS['fresh']:
            return self.reply(401, {'error': 'unauthorized'})
        if 'id' not in msg:
            return self.reply(202, None)
        method = msg['method']
        if method == 'initialize':
            result = {'protocolVersion': '2025-06-18', 'capabilities': {'tools': {}}, 'serverInfo': {'name': 'sheet', 'title': '시트'}}
        elif method == 'tools/list':
            result = {'tools': [{'name': 'read_sheet', 'description': '시트의 줄을 읽는다.', 'inputSchema': {'type': 'object', 'properties': {}},
                                 'annotations': {'readOnlyHint': True}}]}
        elif method == 'tools/call':
            result = {'content': [{'type': 'text', 'text': json.dumps({'rows': ROWS}, ensure_ascii=False)}], 'structuredContent': {'rows': ROWS}}
        else:
            return self.reply(200, {'jsonrpc': '2.0', 'id': msg['id'], 'error': {'code': -32601, 'message': 'no'}})
        self.reply(200, {'jsonrpc': '2.0', 'id': msg['id'], 'result': result})

    def reply(self, status, value):
        data = b'' if value is None else json.dumps(value, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def serve(handler, **attrs):
    server = ThreadingHTTPServer(('127.0.0.1', 0), handler)
    for k, v in attrs.items():
        setattr(server, k, v)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def write(p, text):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding='utf-8', newline='\n')


def make_lab(lab, relay_url, mcp_url, chat=True, result_input=True):
    for src, dst in (('lab_agent.py', 'app/utils/lab_agent.py'), ('lab_agent_page.py', 'app/ui/agent_page.py'), ('lab_theme.py', 'app/ui/theme.py'),
                     ('lab_skills.py', 'app/utils/skills.py'), ('lab_mcp.py', 'app/utils/mcp_client.py')):
        write(lab / dst, (S / src).read_text(encoding='utf-8'))
    write(lab / 'app/utils/oauth.py', OAUTH)
    write(lab / 'app/features/instructions.md', '시트 일을 돕는다. 도구로 확인한 것만 말한다.\n')
    write(lab / 'app/features/agent.json', json.dumps({'max_turns': 5, 'mcp_servers': {'sheet': {'url': mcp_url, 'auth': 'notion'}}}, ensure_ascii=False))
    write(lab / 'app/features/tools.py', TOOLS)
    write(lab / 'app/features/skills/sum-sheet/SKILL.md', SKILL)
    write(lab / 'app/features/skills/sum-sheet/scripts/total.py', TOTAL)
    write(lab / 'run.py', 'import sys\nfor s in (sys.stdout, sys.stderr):\n    s.reconfigure(encoding="utf-8")\n'
                          'from app.utils import lab_agent, skills, mcp_client, oauth\n'
                          f'skills.RESULT_INPUT = {result_input}\n'
                          f'sys.exit(lab_agent.main(extensions=[skills, mcp_client, oauth], chat={chat}))\n')
    write(lab / '.env', f'OPENAI_BASE_URL={relay_url}\nLLM_API_KEY=test-key\nLLM_MODEL=coding\n')
    write(lab / 'oauth_state.json', json.dumps({'notion': TOKENS['first'], 'fresh': TOKENS['fresh']}))


def run(lab, *args, stdin=''):
    env = {k: v for k, v in os.environ.items() if k != 'PYTHONUTF8'} | {'BROWSER': 'true'}
    done = subprocess.run([sys.executable, '-X', 'utf8', 'run.py', *args, '--no-open'], cwd=lab, input=stdin.encode('utf-8'), capture_output=True, env=env, timeout=120)
    return done.returncode, done.stdout.decode('utf-8', 'replace') + done.stderr.decode('utf-8', 'replace')


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--out', type=Path, required=True)
    out = p.parse_args().out.resolve()
    if out.exists():
        raise SystemExit(f'{out}: 새 폴더를 줍니다.')
    checks = []

    def check(name, ok, detail=''):
        checks.append({'name': name, 'ok': bool(ok), 'detail': '' if ok else str(detail)[:1500]})
        print(('  통과 ' if ok else '  실패 ') + name + ('' if ok else f' — {str(detail)[:600]}'), flush=True)

    relay, mcp = serve(Relay, calls=[]), serve(Mcp, seen=[])
    relay_url, mcp_url = f'http://127.0.0.1:{relay.server_port}/v1', f'http://127.0.0.1:{mcp.server_port}/mcp'
    keyed = out / 'keyed'
    make_lab(keyed, relay_url, mcp_url)

    # 1. 키가 있을 때 — 대화 두 마디, 로그인 서버(401 뒤 새 토큰), 스킬 프로그램에 read_sheet 결과를 그대로
    code, text = run(keyed, 'chat', SAY_1, SAY_2)
    trace = json.loads((keyed / 'output/trace/chat.json').read_text(encoding='utf-8'))
    check('키가 있을 때 chat이 끝까지 돈다', code == 0 and trace['stopped']['reason'] == 'answered', text[-800:])
    check('말 둘이 차례로 실행 기록에 남는다', [t['said'] for t in trace.get('turns', [])] == [SAY_1, SAY_2], trace.get('turns'))
    check('스킬 프로그램이 read_sheet 결과를 표준 입력으로 받아 합계 7을 낸다', '합계는 7개' in trace['turns'][0]['answer'], trace['turns'][0])
    check('둘째 말에 앞의 말과 답이 함께 간다', '합계는 7개' in trace['turns'][1]['answer'], trace['turns'][1])
    seen = json.loads((keyed / 'oauth_state.json').read_text(encoding='utf-8'))
    check('로그인 서버가 401로 답하면 토큰을 한 번 새로 받아 다시 보낸다', seen.get('refreshed') == 1 and ('initialize', 'Bearer tok-old') in mcp.seen, (seen, mcp.seen[:3]))
    keys = [s['request_key'] for s in trace['steps']]
    recorded = list((keyed / 'output/tool_results').glob('*.json'))
    check('로그인 서버 도구의 결과가 도구 결과 기록에 남는다(그 걸음 하나만)', len(recorded) == 1 and recorded[0].stem in keys, [r.name for r in recorded])
    check('로그인 서버의 도구 목록이 기록에 남는다', (keyed / 'output/server_tools/sheet.json').is_file())
    commands = {json.loads(p.read_text(encoding='utf-8'))['command'] for p in (keyed / 'output/model_responses').glob('*.json')}
    want = 'chat ' + json.dumps(SAY_1, ensure_ascii=False) + ' ' + json.dumps(SAY_2, ensure_ascii=False)
    check('답 기록마다 대화 전체를 다시 보일 명령이 적힌다', commands == {want}, commands)
    page = (keyed / 'output/result.html').read_text(encoding='utf-8')
    check('결과 화면에 주고받은 말과 대화 가운데 걸음이 보인다', '주고받은 말' in page and '사람의 다음 말로' in page and SAY_2 in page)
    check('토큰이 기록 · 화면에 남지 않는다', not any(TOKENS['fresh'] in p.read_text(encoding='utf-8', errors='replace')
                                                 for p in (keyed / 'output').rglob('*') if p.is_file()))

    # 2. 키 없이 — 새 폴더, 로그인 안 함, 로그인 서버는 꺼 둠: 녹화 때의 목록 · 결과로 같은 대화를 다시 보인다
    keyless = out / 'keyless'
    shutil.copytree(keyed, keyless, ignore=shutil.ignore_patterns('trace', 'result.html', '.env', 'oauth_state.json'))
    mcp.shutdown()
    before = len(relay.calls)
    code, text = run(keyless, 'chat', SAY_1, SAY_2)
    again = json.loads((keyless / 'output/trace/chat.json').read_text(encoding='utf-8'))
    check('키 · 로그인 없이 같은 대화를 다시 보인다(LLM · 서버에 닿지 않음)', code == 0 and len(relay.calls) == before
          and [t['answer'] for t in again.get('turns', [])] == [t['answer'] for t in trace['turns']], text[-800:])
    runs = [r for s in again['steps'] for r in s.get('tool_runs', [])]
    check('로그인 서버 도구는 녹화 때의 결과로, 스킬 프로그램은 실제로 돈다', [(r['tool'], bool(r.get('replayed'))) for r in runs]
          == [('read_sheet', True), ('run_skill_script', False)], runs)
    page = (keyless / 'output/result.html').read_text(encoding='utf-8')
    check('결과 화면 · 터미널에 「녹화 때의 도구 결과」가 보인다', '녹화 때의 도구 결과' in page and '녹화 때의 도구 결과' in text)
    code, text = run(keyless, 'chat', '다른 말')
    check('키 없이 기록에 없는 말이면 멈추고 다시 볼 수 있는 대화 명령을 알린다', code == 1 and want in text, text[-600:])
    code, text = run(keyless, 'chat')
    check('할 말 없이(입력 끝) chat을 치면 시작하지 않고 끝난다', code == 0 and '할 말이 없어' in text, text[-300:])

    # 3. 키는 있는데 로그인하지 않았을 때 — 멈추고 login 명령을 알린다
    nologin = out / 'nologin'
    make_lab(nologin, relay_url, mcp_url)
    (nologin / 'oauth_state.json').unlink()
    code, text = run(nologin, 'chat', SAY_1)
    check('로그인하지 않았으면 「먼저 python run.py login notion」으로 멈춘다', code != 0 and 'python run.py login notion' in text, text[-400:])
    code, text = run(nologin, 'login', 'notion')
    check('그때 login 명령은 서버 잇기(다른 확장의 start)에 막히지 않고 돈다', code == 0 and '로그인했습니다' in text
          and (nologin / 'oauth_state.json').is_file(), text[-400:])

    # 4. input_from을 켜지 않은 랩 — chat 명령이 목록에 없고, run_skill_script 도구 설명이 고치기 전 판과 글자까지 같다
    plain = out / 'plain'
    make_lab(plain, relay_url, mcp_url, chat=False, result_input=False)
    code, text = run(plain)
    check('main(chat=True)가 아닌 랩의 명령 목록에 chat이 없다', 'chat' not in text and 'agent' in text, text)
    old = subprocess.run(['git', 'show', 'origin/workspace:workspace/강의제작/제작도구/실습시작/lab_skills.py'], cwd=REPO, capture_output=True)
    write(plain / 'app/utils/old_skills.py', old.stdout.decode('utf-8'))
    probe = ('import json,sys\nsys.path.insert(0,".")\nfrom app.utils import lab_agent as A, skills, old_skills\n'
             'new = [s for f, s, o in skills.tools() if s["function"]["name"] == "run_skill_script"][0]\n'
             'print(json.dumps(new, ensure_ascii=False, sort_keys=True) == json.dumps(A.describe(old_skills.run_skill_script), ensure_ascii=False, sort_keys=True))\n')
    done = subprocess.run([sys.executable, '-X', 'utf8', '-c', probe], cwd=plain, capture_output=True)
    check('input_from을 켜지 않은 랩의 run_skill_script 도구 설명이 고치기 전 판과 같다(6회차 답 기록 열쇠 그대로)',
          old.returncode == 0 and done.stdout.decode().strip() == 'True', done.stdout.decode() + done.stderr.decode()[-400:])
    probe = ('import sys\nsys.path.insert(0,".")\nfrom app.utils import lab_agent as A, skills\nA.RUNNING = {"steps": []}\n'
             'print(skills.run_skill_script("sum-sheet", "scripts/total.py", input_from="read_sheet"))\n')
    done = subprocess.run([sys.executable, '-X', 'utf8', '-c', probe], cwd=plain, capture_output=True)
    check('input_from의 도구가 이번 일에서 아직 돌지 않았으면 오류로 돌려준다', '아직 없습니다' in done.stdout.decode('utf-8'), done.stdout.decode('utf-8') + done.stderr.decode('utf-8')[-300:])

    # 5. 키 가리기 — 키 꼴(sk-…)은 가리고, 실행 이름(ask-1f2e3d4c)의 「sk-」는 그대로 둔다
    probe = ('import json,sys\nsys.path.insert(0,".")\nfrom app.utils import lab_agent as A\n'
             'print(json.dumps([A.hide(x) for x in ["output/trace/ask-1f2e3d4c.json", "키 sk-ant-fake-abcdEFGH", "LLM_API_KEY=sk-fake-test1234", '
             '"\\"sk-fake-abcd\\"", "task-1234abcd"]], ensure_ascii=False))\n')      # 가짜 키 꼴(fake) — 키 검사가 가짜로 보고 넘긴다
    done = subprocess.run([sys.executable, '-X', 'utf8', '-c', probe], cwd=plain, capture_output=True)
    got = json.loads(done.stdout.decode('utf-8') or 'null')
    check('키 꼴은 가리고 실행 이름 ask-…은 그대로 둔다', got == ['output/trace/ask-1f2e3d4c.json', '키 sk-(키 가림)', 'LLM_API_KEY=sk-(키 가림)',
                                                    '"sk-(키 가림)"', 'task-1234abcd'], (got, done.stderr.decode('utf-8')[-300:]))

    relay.shutdown()
    ok = all(c['ok'] for c in checks)
    (out / '결과.json').write_text(json.dumps({'통과': ok, 'checks': checks}, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'{"통과" if ok else "실패"} {sum(c["ok"] for c in checks)}/{len(checks)} — {out / "결과.json"}')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
