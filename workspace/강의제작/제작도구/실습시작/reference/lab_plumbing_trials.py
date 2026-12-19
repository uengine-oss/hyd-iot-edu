"""공용 배관의 7회차부터 쓰는 것들을 가짜 중계 · 가짜 로그인 MCP 서버 · 가짜 로그인 배관으로 끝까지 돌려 본다. 돈 · 랩 DB · 학생 역 AI를 쓰지 않는다.
  1~5  대화(chat) · 로그인 서버(auth) · 도구 결과 기록과 키 없는 재생 · 스킬 프로그램에 앞 도구 결과 넘기기(input_from) · 키 가리기
  6    로그인 서버 결과의 계정 가리기 — 주인 칸 · 주소의 사용자 번호는 모델에게 가는 값 · 기록 · call 화면에서 가려지고, 자료 속 다른 주소는 그대로(lab_mcp.account_hidden)
  7    허용 목록 · 뺄 목록에 서버가 내놓지 않는 이름이 있으면 그 설정 파일:줄로 멈춘다(키가 있을 때 · 키 없이 다시 보일 때)(lab_mcp.check_lists)
  8    call의 이름=@파일 — 목록 · 객체 값을 파일에서 읽는다, 없는 파일 · 랩 폴더 밖은 멈춘다(lab_mcp.value_of)
  9    키가 없어도 tools는 로그인 서버에 실제로 이어 도구 목록을 받는다(lab_mcp.start)
  10   자기 도구 파일 없이 확장의 도구만 쓰는 에이전트의 빈 도구 목록 안내 · 경보 파일이 없는 대화 랩(main(alarms=False))의 명령 목록(lab_agent)
  11   input_from의 도구를 서로 다른 값으로 여러 번 불렀으면 고르지 않고 되묻고, input_match로 가린 부름의 결과를 넘긴다 — 둘을 적으면 적은 차례의 목록으로(lab_skills.run_skill_script)
  12   call의 @<파일>(이름 없이) — 넣을 값 전체를 파일에서, _ 메모 칸은 넘기지 않고 이름=값이 덮는다 · 목록 칸에 값 하나를 주면 그 하나만 든 목록으로 · 서버 없이 call만 치면 이 설정의 서버 이름을 알림(lab_mcp)
  13   걸음 한도에 닿으면 고칠 자리(설정 파일의 max_turns)를 알림 · 답안지가 없는 대화의 결과 화면 제목은 「결론」(lab_agent · lab_agent_page)
  14   로그인 서버가 범위 모자람(403 insufficient scopes)으로 받지 않으면 영어 그대로가 아니라 「로그인 범위에 이 서버의 범위가 없습니다 — 다시 로그인」(lab_mcp)
  16   2~4회차 랩에 따로 드는 lab_llm · lab_cypher를 직접 실행해도(UTF-8 모드 꺼짐 · 파이프) 출력이 UTF-8이라 「—」에서 멈추지 않는다
  15   학교 · 회사망 프록시(HTTP_PROXY, NO_PROXY 없음) — 이 PC 안(127.0.0.1 · localhost)으로 가는 요청(LLM 중계 · MCP 서버 · 랩 DB)은 프록시를 거치지 않고, 바깥 주소는
       프록시를 거친다. 가짜 프록시가 받은 요청으로 잰다(lab_agent · lab_mcp는 명령으로, 2~4회차 랩에 따로 드는 lab_db · lab_cypher · lab_llm은 open_url을 직접)
그다음 6~10의 고침을 하나씩 일부러 되돌린 사본(MUTANTS)으로 같은 차례를 돌려, 노린 칸이 실패하는지(잡히는지) 본다.

5 · 6회차가 그대로인지는 이 시험이 아니라 그 회차의 배관 시험(session5_completed_trials · session6_*_trials)이 본다. 여기서는 그 둘이 기대는 것 하나만 더 본다 —
input_from을 켜지 않은 랩의 run_skill_script 도구 설명이 고치기 전 판(workspace 브랜치의 lab_skills.py)과 글자까지 같은지(같아야 6회차 답 기록의 열쇠가 그대로다).

쓰는 법(저장소 루트에서): PYTHONUTF8=1 .venv314/Scripts/python.exe workspace/강의제작/제작도구/실습시작/reference/lab_plumbing_trials.py --out <새 폴더>
  --out 아래에 시험 랩들과 결과.json을 쓴다. 저장소 밖 연습 폴더를 준다(CLAUDE.md 1절). 종료 코드 0 = 정상 판이 모두 통과하고 결함 사본이 모두 잡힘.
"""
from concurrent.futures import ThreadPoolExecutor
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
BEFORE_INPUT_FROM = 'e68188bd8~1'      # input_from을 더한 커밋(e68188bd8)의 바로 앞 — 「고치기 전 판」의 lab_skills.py(6회차 답 기록이 받은 도구 설명)
PIPES = {'lab_agent.py': 'app/utils/lab_agent.py', 'lab_agent_page.py': 'app/ui/agent_page.py', 'lab_theme.py': 'app/ui/theme.py',
         'lab_skills.py': 'app/utils/skills.py', 'lab_mcp.py': 'app/utils/mcp_client.py'}
EXTRA = ('lab_db.py', 'lab_cypher.py', 'lab_llm.py')     # 2~4회차 랩에 에이전트 배관 없이 따로 드는 연결 파일 — 시험 랩 루트에 두고 open_url만 부른다(15)
TOKENS = {'first': 'tok-old', 'fresh': 'tok-new'}      # 가짜 로그인 배관이 주는 토큰 — 처음 것은 서버가 401로 물리쳐 새로 받기를 시험한다
ROWS = [{'item': '볼트', 'qty': 3}, {'item': '너트', 'qty': 4}]
OWNER, OTHER, USER_NO = 'me.recorder@example.com', 'archive@example.com', '116004242'    # 로그인한 계정 · 자료 속 다른 주소 · 주소에 붙는 사용자 번호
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
    """가짜 로그인 MCP 서버(Streamable HTTP, JSON 답) — Bearer tok-new만 받고, 도구 read_sheet 하나. 결과에는 구글 드라이브처럼 로그인한 계정이 주인 칸 ·
    주소의 사용자 번호로 섞이고, 자료 속 다른 주소(받을 사람)도 있다."""
    def log_message(self, *a):
        pass

    def do_POST(self):
        msg = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        auth = self.headers.get('Authorization')
        self.server.seen.append((msg.get('method'), auth))
        if auth == 'Bearer tok-narrow':           # 로그인은 했지만 이 서버의 범위가 없는 토큰(구글 지메일 — 실측 403)
            return self.reply(403, {'error': {'code': 403, 'message': 'Request had insufficient authentication scopes.', 'status': 'PERMISSION_DENIED'}})
        if auth != 'Bearer ' + TOKENS['fresh']:
            return self.reply(401, {'error': 'unauthorized'})
        if 'id' not in msg:
            return self.reply(202, None)
        method = msg['method']
        if method == 'initialize':
            result = {'protocolVersion': '2025-06-18', 'capabilities': {'tools': {}}, 'serverInfo': {'name': 'sheet', 'title': '시트'}}
        elif method == 'tools/list':
            result = {'tools': [{'name': 'read_sheet', 'description': '시트의 줄을 읽는다.', 'inputSchema': {'type': 'object', 'properties': {'ids': {'type': 'array', 'items': {'type': 'string'}}}},
                                 'annotations': {'readOnlyHint': True}}]}
        elif method == 'tools/call':
            self.server.args.append((msg.get('params') or {}).get('arguments'))
            value = {'rows': ROWS, 'owner': OWNER, 'viewUrl': f'https://docs.example/d/1?usp=drivesdk&ouid={USER_NO}', 'mailUrl': f'https://mail.example/?authuser={OWNER}#all',
                     'memo': f'{OWNER}가 공유함', 'send_to': OTHER}
            result = {'content': [{'type': 'text', 'text': json.dumps(value, ensure_ascii=False)}], 'structuredContent': value}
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


class Proxy(BaseHTTPRequestHandler):
    """가짜 학교 · 회사망 프록시 — 받은 요청의 주소(프록시로 오면 http://… 통째)를 적고, 바깥 MCP 주소면 MCP 서버처럼, 그 밖의 GET이면 「proxied」로 답한다."""
    def log_message(self, *a):
        pass

    def do_GET(self):
        self.server.seen.append(self.path)
        self.reply(200, b'proxied')

    def do_POST(self):
        self.server.seen.append(self.path)
        msg = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        if 'id' not in msg:
            return self.reply(202, b'')
        result = ({'protocolVersion': '2025-06-18', 'capabilities': {'tools': {}}, 'serverInfo': {'name': 'outside'}} if msg['method'] == 'initialize'
                  else {'tools': [{'name': 'outside_tool', 'description': '바깥 서버의 도구', 'inputSchema': {'type': 'object', 'properties': {}}}]})
        self.reply(200, json.dumps({'jsonrpc': '2.0', 'id': msg['id'], 'result': result}).encode('utf-8'), 'application/json')

    def reply(self, status, data, kind='text/plain'):
        self.send_response(status)
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class Local(BaseHTTPRequestHandler):
    """이 PC 안의 서버(랩 DB 자리) — GET에 「local」."""
    def log_message(self, *a):
        pass

    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-Length', '5')
        self.end_headers()
        self.wfile.write(b'local')


def serve(handler, **attrs):
    server = ThreadingHTTPServer(('127.0.0.1', 0), handler)
    for k, v in attrs.items():
        setattr(server, k, v)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def write(p, text):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding='utf-8', newline='\n')


def make_lab(lab, sources, relay_url, mcp_url, chat=True, result_input=True, alarms=None, agents=None, key=True):
    for src, dst in PIPES.items():
        write(lab / dst, sources[src])
    for src in EXTRA:
        write(lab / src, sources[src])
    write(lab / 'app/utils/oauth.py', OAUTH)
    write(lab / 'app/features/instructions.md', '시트 일을 돕는다. 도구로 확인한 것만 말한다.\n')
    write(lab / 'app/features/agent.json', json.dumps({'max_turns': 5, 'mcp_servers': {'sheet': {'url': mcp_url, 'auth': 'notion'}}}, ensure_ascii=False))
    write(lab / 'app/features/tools.py', TOOLS)
    write(lab / 'app/features/skills/sum-sheet/SKILL.md', SKILL)
    write(lab / 'app/features/skills/sum-sheet/scripts/total.py', TOTAL)
    extra = (f', alarms={alarms}' if alarms is not None else '') + (f', agents={agents!r}' if agents else '')
    write(lab / 'run.py', 'import sys\nfor s in (sys.stdout, sys.stderr):\n    s.reconfigure(encoding="utf-8")\n'
                          'from app.utils import lab_agent, skills, mcp_client, oauth\n'
                          f'skills.RESULT_INPUT = {result_input}\n'
                          f'sys.exit(lab_agent.main(extensions=[skills, mcp_client, oauth], chat={chat}{extra}))\n')
    if key:
        write(lab / '.env', f'OPENAI_BASE_URL={relay_url}\nLLM_API_KEY=test-key\nLLM_MODEL=coding\n')
    write(lab / 'oauth_state.json', json.dumps({'notion': TOKENS['first'], 'fresh': TOKENS['fresh']}))


def run(lab, *args, stdin='', proxy=None):
    env = {k: v for k, v in os.environ.items() if k != 'PYTHONUTF8' and k.lower() not in ('http_proxy', 'https_proxy', 'no_proxy')} | {'BROWSER': 'true'}
    if proxy:                                        # 학교 · 회사망처럼 프록시만 있고 NO_PROXY는 없다
        env |= {'HTTP_PROXY': proxy, 'http_proxy': proxy, 'HTTPS_PROXY': proxy, 'https_proxy': proxy}
    done = subprocess.run([sys.executable, '-X', 'utf8', 'run.py', *args, '--no-open'], cwd=lab, input=stdin.encode('utf-8'), capture_output=True, env=env, timeout=120)
    return done.returncode, done.stdout.decode('utf-8', 'replace') + done.stderr.decode('utf-8', 'replace')


def edit_settings(lab, change, agent='app/features'):
    p = lab / agent / 'agent.json'
    value = json.loads(p.read_text(encoding='utf-8'))
    change(value)
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')


def scenario(out, sources, loud=True):
    """정상 판이든 결함 사본이든 같은 차례를 돈다 → 칸 목록."""
    checks = []

    def check(name, ok, detail=''):
        checks.append({'name': name, 'ok': bool(ok), 'detail': '' if ok else str(detail)[:1500]})
        if loud:
            print(('  통과 ' if ok else '  실패 ') + name + ('' if ok else f' — {str(detail)[:600]}'), flush=True)

    relay, mcp = serve(Relay, calls=[]), serve(Mcp, seen=[], args=[])
    relay_url, mcp_url = f'http://127.0.0.1:{relay.server_port}/v1', f'http://127.0.0.1:{mcp.server_port}/mcp'
    mcp2 = serve(Mcp, seen=[], args=[])
    mcp2_url = f'http://127.0.0.1:{mcp2.server_port}/mcp'
    try:
        _scenario(out, sources, check, relay, mcp, mcp2, relay_url, mcp_url, mcp2_url)
    except Exception as exc:                       # 결함 사본이 시험 차례 자체를 무너뜨리면 그것도 실패로 센다
        check('시험 차례가 끝까지 돈다', False, f'{type(exc).__name__}: {exc}')
    finally:
        for server in (relay, mcp, mcp2):
            server.shutdown()
            server.server_close()
    return checks


def _scenario(out, sources, check, relay, mcp, mcp2, relay_url, mcp_url, mcp2_url):
    keyed = out / 'keyed'
    make_lab(keyed, sources, relay_url, mcp_url)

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

    # 6. 계정 가리기 — 모델에게 간 값 · 기록 · 결과 화면에 계정(주인 칸 · 다른 칸에 또 나온 그 값 · 사용자 번호)이 없고, 자료 속 다른 주소는 그대로
    sent = json.dumps([m for body in relay.calls for m in body['messages'] if m['role'] == 'tool'], ensure_ascii=False)
    kept = ' '.join(p.read_text(encoding='utf-8') for p in (keyed / 'output').rglob('*') if p.is_file())
    check('6 로그인 서버 결과의 계정(주인 칸 · 같은 값 · 주소의 사용자 번호)은 모델에게 가는 값과 기록 · 화면에서 가려지고, 자료 속 다른 주소는 그대로',
          OWNER not in sent and USER_NO not in sent and OWNER not in kept and USER_NO not in kept and OTHER in sent and OTHER in kept
          and '(로그인한 계정)' in sent and '(로그인한 계정)가 공유함' in sent and 'authuser=(로그인한 계정)#all' in sent and '계정) 계정)' not in sent, sent[:600])
    code, text = run(keyed, 'call', 'sheet', 'read_sheet')
    check('6 사람이 직접 부르는 call의 화면에도 계정이 가려지고 다른 주소는 그대로', code == 0 and OWNER not in text and USER_NO not in text and OTHER in text, text[-500:])

    # 2. 키 없이 — 새 폴더, 로그인 안 함, 로그인 서버는 꺼 둠: 녹화 때의 목록 · 결과로 같은 대화를 다시 보인다(가린 값으로 기록했으니 열쇠가 맞는다)
    keyless = out / 'keyless'
    shutil.copytree(keyed, keyless, ignore=shutil.ignore_patterns('trace', 'result.html', '.env', 'oauth_state.json'))
    mcp.shutdown()
    before = len(relay.calls)
    code, text = run(keyless, 'chat', SAY_1, SAY_2)
    again = json.loads((keyless / 'output/trace/chat.json').read_text(encoding='utf-8')) if (keyless / 'output/trace/chat.json').is_file() else {'turns': [], 'steps': []}
    check('키 · 로그인 없이 같은 대화를 다시 보인다(LLM · 서버에 닿지 않음)', code == 0 and len(relay.calls) == before
          and [t['answer'] for t in again.get('turns', [])] == [t['answer'] for t in trace['turns']], text[-800:])
    runs = [r for s in again['steps'] for r in s.get('tool_runs', [])]
    check('로그인 서버 도구는 녹화 때의 결과로, 스킬 프로그램은 실제로 돈다', [(r['tool'], bool(r.get('replayed'))) for r in runs]
          == [('read_sheet', True), ('run_skill_script', False)], runs)
    page = (keyless / 'output/result.html').read_text(encoding='utf-8') if (keyless / 'output/result.html').is_file() else ''
    check('결과 화면 · 터미널에 「영상 속 도구 결과」가 보인다', '영상 속 도구 결과' in page and '영상 속 도구 결과' in text)
    code, text = run(keyless, 'chat', '다른 말')
    check('키 없이 기록에 없는 말이면 멈추고 다시 볼 수 있는 대화 명령을 알린다', code == 1 and want in text, text[-600:])
    code, text = run(keyless, 'chat')
    check('할 말 없이(입력 끝) chat을 치면 시작하지 않고 끝난다', code == 0 and '할 말이 없어' in text, text[-300:])

    # 7. 허용 목록 이름 — 서버가 내놓지 않는 이름이면 그 설정 파일:줄로 멈춘다(키 없이 다시 보일 때도)
    edit_settings(keyless, lambda v: v['mcp_servers']['sheet'].update({'enabled_tools': ['read_shet']}))
    code, text = run(keyless, 'chat', SAY_1, SAY_2)
    check('7 키 없이 다시 보일 때 허용 목록에 녹화 때의 목록에 없는 이름 — 설정 파일:줄과 그 이름 · 서버의 도구로 멈춤', code != 0
          and 'app/features/agent.json:' in text and '「read_shet」' in text and 'read_sheet' in text, text[-500:])
    typo = out / 'typo'
    make_lab(typo, sources, relay_url, mcp2_url)
    edit_settings(typo, lambda v: v['mcp_servers']['sheet'].update({'disabled_tools': ['write_sheet']}))
    code, text = run(typo, 'tools')
    check('7 뺄 목록에 서버가 내놓지 않는 이름 — 설정 파일:줄로 멈추고 서버의 도구를 알림', code != 0 and 'disabled_tools' in text and '「write_sheet」' in text
          and 'app/features/agent.json:' in text, text[-500:])
    edit_settings(typo, lambda v: v['mcp_servers']['sheet'].update({'disabled_tools': [], 'enabled_tools': ['read_sheet']}))
    code, text = run(typo, 'tools')
    check('7 이름이 맞으면 그대로 돈다', code == 0 and '"read_sheet"' in text, text[-300:])

    # 8. call의 이름=@파일
    write(typo / 'data/filter.json', '[{"col": "qty", "min": 1}]\n')
    code, text = run(typo, 'call', 'sheet', 'read_sheet', 'rows=@data/filter.json', 'note=그대로')
    check('8 call 이름=@파일 — 그 파일의 JSON을 값으로 넘기고, @가 없는 값은 그대로', code == 0 and mcp2.args and mcp2.args[-1] == {'rows': [{'col': 'qty', 'min': 1}], 'note': '그대로'},
          (code, mcp2.args[-1:] if mcp2.args else None, text[-300:]))
    code, text = run(typo, 'call', 'sheet', 'read_sheet', 'rows=@data/none.json')
    check('8 없는 값 파일 — 그 자리를 대며 멈춤(서버를 부르지 않음)', code != 0 and 'data/none.json' in text and len(mcp2.args) == 1, text[-300:])
    code, text = run(typo, 'call', 'sheet', 'read_sheet', 'rows=@../outside.json')
    check('8 랩 폴더 밖 값 파일 — 멈춤', code != 0 and '랩 폴더 안' in text, text[-300:])
    write(typo / 'data/all.json', json.dumps({'_': '사람이 읽는 메모', 'rows': [1, 2], 'note': '파일'}, ensure_ascii=False))
    n = len(mcp2.args)
    code, text = run(typo, 'call', 'sheet', 'read_sheet', '@data/all.json', 'note=덮음')
    check('12 call @파일 — 넣을 값 전체를 파일에서, 메모 칸(_)은 넘기지 않고 이름=값이 그 칸을 덮음', code == 0 and len(mcp2.args) == n + 1
          and mcp2.args[-1] == {'rows': [1, 2], 'note': '덮음'}, (code, mcp2.args[-1:], text[-300:]))
    n = len(mcp2.args)
    code, text = run(typo, 'call', 'sheet', 'read_sheet', 'ids=433f0e28-5bb4', 'note=하나')
    check('12 call의 목록 칸(넣을 값 꼴 array)에 값 하나 — 그 하나만 든 목록으로 넘기고, 목록이 아닌 칸은 그대로', code == 0 and len(mcp2.args) == n + 1
          and mcp2.args[-1] == {'ids': ['433f0e28-5bb4'], 'note': '하나'}, (code, mcp2.args[-1:], text[-300:]))
    code, text = run(typo, 'call')
    check('12 서버 없이 call만 치면 — 다른 랩의 예시가 아니라 이 설정의 서버 이름(sheet)을 알림', code != 0 and '이 에이전트 설정의 서버: sheet' in text
          and 'inspection_server' not in text, text[-300:])

    # 9. 키가 없어도 tools는 로그인 서버에 실제로 이어 목록을 받는다(녹화 기록이 없어도)
    nokey = out / 'nokey-tools'
    make_lab(nokey, sources, relay_url, mcp2_url, key=False)
    write(nokey / 'oauth_state.json', json.dumps({'notion': TOKENS['fresh'], 'fresh': TOKENS['fresh']}))
    listed = sum(1 for m, _ in mcp2.seen if m == 'tools/list')
    code, text = run(nokey, 'tools')
    check('9 키 없이 tools — 로그인 서버에 실제로 이어 도구 목록(read_sheet)을 받음, 녹화 목록을 찾지 않음', code == 0 and '"read_sheet"' in text
          and sum(1 for m, _ in mcp2.seen if m == 'tools/list') == listed + 1 and '녹화 때' not in text, text[-500:])

    # 14. 로그인은 했지만 이 서버의 범위가 없을 때(403 insufficient scopes)
    narrow = out / 'narrow'
    make_lab(narrow, sources, relay_url, mcp2_url)
    write(narrow / 'oauth_state.json', json.dumps({'notion': 'tok-narrow', 'fresh': 'tok-narrow'}))
    code, text = run(narrow, 'tools')
    check('14 범위가 모자란 로그인(403) — 「로그인 범위에 이 서버의 범위가 없습니다 … 다시 로그인」으로 알림(영어 그대로가 아님)', '로그인 범위에 이 서버의 범위가 없습니다' in text
          and 'python run.py login notion 명령으로 다시 로그인' in text, text[-500:])

    # 3. 키는 있는데 로그인하지 않았을 때 — 멈추고 login 명령을 알린다
    nologin = out / 'nologin'
    make_lab(nologin, sources, relay_url, mcp2_url)
    (nologin / 'oauth_state.json').unlink()
    code, text = run(nologin, 'chat', SAY_1)
    check('로그인하지 않았으면 「먼저 python run.py login notion」으로 멈춘다', code != 0 and 'python run.py login notion' in text, text[-400:])
    code, text = run(nologin, 'login', 'notion')
    check('그때 login 명령은 서버 잇기(다른 확장의 start)에 막히지 않고 돈다', code == 0 and '로그인했습니다' in text
          and (nologin / 'oauth_state.json').is_file(), text[-400:])

    # 4. input_from을 켜지 않은 랩 — chat 명령이 목록에 없고, run_skill_script 도구 설명이 고치기 전 판과 글자까지 같다
    plain = out / 'plain'
    make_lab(plain, sources, relay_url, mcp2_url, chat=False, result_input=False)
    code, text = run(plain)
    check('main(chat=True)가 아닌 랩의 명령 목록에 chat이 없다', 'chat' not in text and 'agent' in text, text)
    old = subprocess.run(['git', 'show', f'{BEFORE_INPUT_FROM}:workspace/강의제작/제작도구/실습시작/lab_skills.py'], cwd=REPO, capture_output=True)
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

    # 11. input_from의 도구를 서로 다른 값으로 여러 번 불렀을 때 — 고르지 않고 되묻고, input_match로 가린다
    probe = ('import json,sys\nsys.path.insert(0,".")\nfrom app.utils import lab_agent as A, skills\nskills.RESULT_INPUT = True\n'
             'run = lambda sid, rows: {"tool": "read_sheet", "status": "ok", "arguments": {"sheet": sid}, "result": {"rows": rows}}\n'
             'A.RUNNING = {"steps": [{"tool_runs": [run("line1", [{"qty": 3}, {"qty": 4}])]}, {"tool_runs": [run("line2", [{"qty": 100}])]}]}\n'
             'a = skills.run_skill_script("sum-sheet", "scripts/total.py", input_from="read_sheet")\n'
             'b = skills.run_skill_script("sum-sheet", "scripts/total.py", input_from="read_sheet", input_match="line1")\n'
             'c = skills.run_skill_script("sum-sheet", "scripts/total.py", input_from="read_sheet", input_match="line9")\n'
             'A.RUNNING = {"steps": [{"tool_runs": [run("line1", [{"qty": 3}]), run("line1", [{"qty": 3}, {"qty": 4}])]}]}\n'
             'd = skills.run_skill_script("sum-sheet", "scripts/total.py", input_from="read_sheet")\n'
             'bad = {"tool": "read_sheet", "status": "ok", "arguments": {"sheet": "Sheet1!line1"}, "result": {"error": "Unable to parse range"}}\n'
             'A.RUNNING = {"steps": [{"tool_runs": [bad, run("line1", [{"qty": 3}, {"qty": 4}])]}]}\n'
             'e = skills.run_skill_script("sum-sheet", "scripts/total.py", input_from="read_sheet")\n'
             'A.RUNNING = {"steps": [{"tool_runs": [run("Sheet1!line1", [{"qty": 100}]), run("line1", [{"qty": 3}, {"qty": 4}])]}]}\n'
             'f = skills.run_skill_script("sum-sheet", "scripts/total.py", input_from="read_sheet", input_match="line1")\n'
             'open("app/features/skills/sum-sheet/scripts/echo.py", "w").write("import sys; print(sys.stdin.read())")\n'
             'skills.start(None, None)\n'
             'A.RUNNING = {"steps": [{"tool_runs": [run("line1", [{"qty": 3}]), run("line2", [{"qty": 100}])]}]}\n'
             'g = skills.run_skill_script("sum-sheet", "scripts/echo.py", input_from="read_sheet", input_match=["line2", "line1"])\n'
             'h = skills.run_skill_script("sum-sheet", "scripts/echo.py", input_from="read_sheet", input_match=["line1", "line9"])\n'
             'print(json.dumps([a, b, c, d, e, f, g, h], ensure_ascii=False))\n')
    done = subprocess.run([sys.executable, '-X', 'utf8', '-c', probe], cwd=keyed, capture_output=True)
    got = json.loads(done.stdout.decode('utf-8') or 'null') or [{}] * 8
    check('11 같은 도구를 서로 다른 값으로 두 번 불렀으면 — 마지막 것을 고르지 않고 input_match를 쓰라고 되물으며 부른 값 둘을 보임', 'input_match' in str(got[0].get('error'))
          and 'line1' in str(got[0].get('error')) and 'line2' in str(got[0].get('error')), (got, done.stderr.decode('utf-8')[-300:]))
    check('11 input_match로 가리면 그 부름의 결과를 넘김(line1 → 7), 그 값으로 부른 적이 없으면 되물음, 같은 값으로 여러 번이면 마지막 것', got[1].get('stdout') == '7'
          and 'line9' in str(got[2].get('error')) and got[3].get('stdout') == '7', got)
    check('11 오류로 답한 부름은 고를 거리에서 빠지고(그 하나만 남으면 묻지 않음), input_match는 넣은 값과 글자까지 같은 부름만 고름(「line1」은 「Sheet1!line1」이 아님)',
          got[4].get('stdout') == '7' and got[5].get('stdout') == '7', got[4:])
    check('11 input_match에 둘을 적으면 적은 차례의 목록으로 함께 넘김, 하나라도 부른 적이 없으면 되물음', json.loads(got[6].get('stdout') or 'null') == [{'rows': [{'qty': 100}]}, {'rows': [{'qty': 3}]}]
          and 'line9' in str(got[7].get('error')), got[6:])

    # 13. 걸음 한도에 닿으면 고칠 자리를 알림 · 답안지 없는 대화의 결과 화면 제목
    page = (keyed / 'output/result.html').read_text(encoding='utf-8')
    check('13 답안지가 없는 대화의 결과 화면 제목은 「결론」(「결론과 답안지」가 아님)', '<h2>결론</h2>' in page and '결론과 답안지' not in page, '')
    limit = out / 'limit'
    make_lab(limit, sources, relay_url, mcp2_url)
    edit_settings(limit, lambda v: v.update({'max_turns': 1}))
    code, text = run(limit, 'chat', SAY_1)
    check('13 걸음 한도에 닿으면 — 대화를 멈추고 고칠 자리(app/features/agent.json의 max_turns)를 알림', 'app/features/agent.json의 max_turns(걸음 한도)를 늘립니다' in text, text[-400:])

    # 15. 프록시 — 이 PC 안은 거치지 않고 바깥은 거친다
    proxy, local = serve(Proxy, seen=[]), serve(Local)
    purl = f'http://127.0.0.1:{proxy.server_port}'
    try:
        calls = len(mcp2.args)
        code, text = run(typo, 'call', 'sheet', 'read_sheet', proxy=purl)
        check('15 프록시가 있어도 이 PC의 MCP 서버(127.0.0.1)는 프록시를 거치지 않고 닿음(lab_mcp → lab_agent.open_url)', code == 0 and len(mcp2.args) == calls + 1
              and not proxy.seen, (code, proxy.seen, text[-300:]))
        before = len(relay.calls)
        code, text = run(typo, 'chat', SAY_1, proxy=purl)
        check('15 프록시가 있어도 이 PC의 LLM 중계(127.0.0.1)는 프록시를 거치지 않고 닿음(lab_agent.open_url)', code == 0 and len(relay.calls) > before
              and not proxy.seen, (code, proxy.seen, text[-300:]))
        code, text = run(typo, 'server-tools', 'http://mcp.example.invalid/mcp', proxy=purl)
        check('15 바깥 주소의 MCP 서버는 프록시를 거침(프록시 설정을 그대로 따름)', code == 0 and 'outside_tool' in text
              and any('mcp.example.invalid' in s for s in proxy.seen), (code, proxy.seen, text[-300:]))
        probe = ('import importlib.util,json,sys\nout = {}\n'
                 'for name in sys.argv[1:]:\n'
                 '    spec = importlib.util.spec_from_file_location(name[:-3], name); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)\n'
                 f'    a = m.open_url("http://127.0.0.1:{local.server_port}/", 10).read().decode()\n'
                 f'    b = m.open_url("http://localhost:{local.server_port}/", 10).read().decode()\n'
                 '    c = m.open_url("http://db.example.invalid/x", 10).read().decode()\n'
                 '    out[name] = [a, b, c]\n'
                 'print(json.dumps(out))\n')
        env = {k: v for k, v in os.environ.items() if k.lower() not in ('http_proxy', 'https_proxy', 'no_proxy')} | {'HTTP_PROXY': purl, 'http_proxy': purl}
        for name in EXTRA:
            seen = len(proxy.seen)
            done = subprocess.run([sys.executable, '-X', 'utf8', '-c', probe, name], cwd=typo, capture_output=True, env=env, timeout=120)
            got = json.loads(done.stdout.decode('utf-8') or 'null') or {}
            new = proxy.seen[seen:]
            check(f'15 {name}의 open_url — 127.0.0.1 · localhost는 프록시를 거치지 않고(이 PC의 서버가 답함), 바깥은 프록시를 거침',
                  got.get(name) == ['local', 'local', 'proxied'] and new == ['http://db.example.invalid/x'], (got, new, done.stderr.decode('utf-8')[-400:]))
    finally:
        for server in (proxy, local):
            server.shutdown()
            server.server_close()

    # 16. 2~4회차 랩에 따로 드는 연결 파일을 직접 실행해도(학생 조건 — UTF-8 모드 꺼짐 · Codex가 파이프로 받음) 출력이 UTF-8이라 「—」에서 멈추지 않는다
    plain_env = {k: v for k, v in os.environ.items() if k not in ('PYTHONUTF8', 'PYTHONIOENCODING')}
    for name, args in (('lab_llm.py', ['--paste', 'abc']), ('lab_cypher.py', [])):
        done = subprocess.run([sys.executable, name, *args], cwd=typo, capture_output=True, env=plain_env, timeout=60)
        try:
            said = done.stdout.decode('utf-8')
        except UnicodeDecodeError:
            said = None
        check(f'16 {name}을 학생 조건(UTF-8 모드 꺼짐 · 파이프)으로 직접 실행 — 인코딩 오류 없이 UTF-8로 「—」까지 씀',
              said is not None and '—' in said and b'UnicodeEncodeError' not in done.stderr, (done.returncode, done.stderr.decode('utf-8', 'replace')[-300:]))

    # 5. 키 가리기 — 키 꼴(sk-…)은 가리고, 실행 이름(ask-1f2e3d4c)의 「sk-」는 그대로 둔다
    probe = ('import json,sys\nsys.path.insert(0,".")\nfrom app.utils import lab_agent as A\n'
             'print(json.dumps([A.hide(x) for x in ["output/trace/ask-1f2e3d4c.json", "키 sk-ant-fake-abcdEFGH", "LLM_API_KEY=sk-fake-test1234", '
             '"\\"sk-fake-abcd\\"", "task-1234abcd"]], ensure_ascii=False))\n')      # 가짜 키 꼴(fake) — 키 검사가 가짜로 보고 넘긴다
    done = subprocess.run([sys.executable, '-X', 'utf8', '-c', probe], cwd=plain, capture_output=True)
    got = json.loads(done.stdout.decode('utf-8') or 'null')
    check('키 꼴은 가리고 실행 이름 ask-…은 그대로 둔다', got == ['output/trace/ask-1f2e3d4c.json', '키 sk-(키 가림)', 'LLM_API_KEY=sk-(키 가림)',
                                                    '"sk-(키 가림)"', 'task-1234abcd'], (got, done.stderr.decode('utf-8')[-300:]))

    # 10. lab_agent — 자기 도구 파일 없는 에이전트의 빈 목록 안내, 경보 파일이 없는 대화 랩의 명령 목록
    helper = out / 'helper'
    make_lab(helper, sources, relay_url, mcp2_url, agents={'helper': 'app/features/helper'})
    shutil.rmtree(helper / 'app/features/skills')        # 스킬이 있으면 스킬 펼치기 도구가 들어와 목록이 비지 않는다
    write(helper / 'app/features/helper/instructions.md', '돕는다.\n')
    write(helper / 'app/features/helper/agent.json', json.dumps({'max_turns': 3, 'mcp_servers': {'sheet': {'url': mcp2_url, 'auth': 'notion', 'enabled_tools': []}}}))
    code, text = run(helper, 'tools', '--agent', 'helper')
    check('10 자기 도구 파일 없이 서버 도구만 쓰는 에이전트의 빈 목록 — tools.py가 아니라 허용 목록(enabled_tools)을 짚음', code != 0 and 'enabled_tools' in text
          and 'tools.py에 도구가 아직' not in text and 'app/features/helper/agent.json' in text, text[-400:])
    code, text = run(helper, 'chat', '안녕', '--agent', 'helper')
    check('10 같은 에이전트로 chat — LLM을 부르지 않고 같은 안내로 멈춤', code != 0 and 'enabled_tools' in text and 'LLM을 부르지 않았습니다' in text, text[-400:])
    write(helper / 'app/features/tools.py', '"""비어 있는 도구 파일"""\n')
    edit_settings(helper, lambda v: v['mcp_servers']['sheet'].update({'enabled_tools': []}))      # 서버 도구도 빼 목록을 비운다
    code, text = run(helper, 'tools')
    check('10 자기 도구 파일을 쓰는 에이전트는 그대로 「tools.py에 도구가 아직 없습니다」', code != 0 and 'app/features/tools.py에 도구가 아직 없습니다' in text, text[-300:])
    talk = out / 'talk-only'
    make_lab(talk, sources, relay_url, mcp2_url, alarms=False)
    code, text = run(talk)
    check('10 main(alarms=False) 랩의 명령 목록 — 경보 명령(agent)이 없고 chat · tools는 있음', 'run.py agent' not in text and 'run.py chat' in text
          and 'run.py tools' in text, text)
    code, text = run(talk, 'agent', '1')
    check('10 그 랩에서 agent를 치면 모르는 명령으로 알림', code != 0 and '모르는 명령입니다: agent' in text, text[-300:])
    code, text = run(talk, 'chat', SAY_1)
    check('10 그 랩에서 chat은 그대로 돈다(--asset · --at 없이)', code == 0 and '합계는 7개' in text, text[-300:])


# 일부러 되돌리는 고침 — (이름, 파일, 바꿀 글, 바꿀 글, 잡혀야 할 칸의 이름 앞부분)
MUTANTS = [
    ('계정 가리기를 빼기', 'lab_mcp.py', "        return account_hidden(value) if self.spec.get('auth') else value", "        return value", '6 '),
    ('허용 목록 이름을 보지 않기', 'lab_mcp.py', "        if unknown:\n            lines = (A.ROOT / where)", "        if False:\n            lines = (A.ROOT / where)", '7 '),
    ('call의 @파일을 읽지 않기', 'lab_mcp.py', "    if text.startswith('@'):\n        p = (A.ROOT / text[1:]).resolve()", "    if False:\n        p = (A.ROOT / text[1:]).resolve()", '8 '),
    ('키가 없으면 tools도 녹화 목록으로', 'lab_mcp.py', "               and getattr(args, 'command', None) != 'tools')", "               )", '9 '),
    ('빈 목록 안내를 늘 tools.py로', 'lab_agent.py', "    if path('tools').is_file() or not OWN_TOOLS_OPTIONAL:\n        return own", "    if True:\n        return own", '10 자기 도구 파일 없이'),
    ('경보 명령을 늘 두기', 'lab_agent.py', "({'agent': '경보를 에이전트에게 맡긴다'} if alarms else {})", "({'agent': '경보를 에이전트에게 맡긴다'})", '10 main(alarms=False)'),
    ('여러 번 부른 결과 가운데 마지막 것을 고르기', 'lab_skills.py', "        if len(calls) > 1:", "        if False:", '11 같은 도구를'),
    ('오류로 답한 부름도 고를 거리에 넣기', 'lab_skills.py', " and not (isinstance(r.get('result'), dict) and 'error' in r['result'])]", "]", '11 오류로 답한'),
    ('input_match를 일부만 같아도 고르기', 'lab_skills.py', "picked = [r for r in runs if str(input_match).strip() in {str(v).strip() for v in leaves(r['arguments'])}]",
     "picked = [r for r in runs if str(input_match) in json.dumps(r['arguments'], ensure_ascii=False)]", '11 오류로 답한'),
    ('목록 칸의 값 하나를 그대로 넘기기', 'lab_mcp.py', "            arguments[key] = [arguments[key]]", "            pass", '12 call의 목록 칸'),
    ('@파일의 메모 칸도 넘기기', 'lab_mcp.py', "        arguments |= {k: v for k, v in whole.items() if not str(k).startswith('_')}", "        arguments |= whole", '12 call @파일'),
    ('걸음 한도 멈춤 글에 고칠 자리 빼기', 'lab_agent.py', "    return f'더 돌게 하려면 {FILES[\"settings\"]}의 max_turns(걸음 한도)를 늘립니다", "    return ''\n    f'더 돌게 하려면 {FILES[\"settings\"]}의 max_turns(걸음 한도)를 늘립니다", '13 걸음 한도'),
    *[(f'{name} — 이 PC 안도 프록시로', name, "        local = host == 'localhost' or host.endswith('.localhost') or ipaddress.ip_address(host).is_loopback",
       '        local = False', target) for name, target in (('lab_agent.py', '15 프록시가 있어도 이 PC의 MCP'), ('lab_db.py', '15 lab_db.py'),
                                                       ('lab_cypher.py', '15 lab_cypher.py'), ('lab_llm.py', '15 lab_llm.py'))],
    *[(f'{name} — 직접 실행할 때 출력을 UTF-8로 바꾸지 않기', name, "_stream.reconfigure(encoding='utf-8')     # 이 파일을 직접", "pass     # 이 파일을 직접", f'16 {name}')
      for name in ('lab_llm.py', 'lab_cypher.py')],
    ('범위 모자람(403)을 영어 그대로', 'lab_mcp.py', "                if exc.code == 403 and service and 'scope' in said.lower():", "                if False:", '14 '),
]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--out', type=Path, required=True)
    out = p.parse_args().out.resolve()
    if out.exists():
        raise SystemExit(f'{out}: 새 폴더를 줍니다.')
    sources = {src: (S / src).read_text(encoding='utf-8') for src in [*PIPES, *EXTRA]}
    print('정상 판:', flush=True)
    checks = scenario(out / '정상', sources)

    def one(item):
        index, (name, file, old, new, target) = item
        if sources[file].count(old) != 1:
            return {'name': name, 'caught': False, 'why': f'{file}에 바꿀 글이 {sources[file].count(old)}번 있음 — 시험을 고침에 맞춰 고친다'}
        broken = dict(sources) | {file: sources[file].replace(old, new)}
        result = scenario(out / '결함' / str(index), broken, loud=False)
        failed = [c['name'] for c in result if not c['ok']]
        return {'name': name, 'caught': any(f.startswith(target) for f in failed), 'expected': target, 'failed': failed}
    with ThreadPoolExecutor(max_workers=3) as pool:
        mutants = list(pool.map(one, enumerate(MUTANTS)))
    for m in mutants:
        print(f'결함 「{m["name"]}」: ' + ('잡힘' if m['caught'] else '안 잡힘') + f' — 노린 칸 「{m.get("expected")}」, 실패한 칸 {len(m.get("failed", []))}개: '
              + (' / '.join(m.get('failed', [])) or m.get('why', '')), flush=True)
    shutil.rmtree(out / '결함', ignore_errors=True)
    ok = all(c['ok'] for c in checks)
    caught = all(m['caught'] for m in mutants)
    (out / '결과.json').write_text(json.dumps({'통과': ok and caught, 'checks': checks, 'mutants': mutants}, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'정상 판 {sum(c["ok"] for c in checks)}/{len(checks)} 통과 · 결함 사본 {sum(m["caught"] for m in mutants)}/{len(mutants)} 잡힘 — {out / "결과.json"}')
    return 0 if ok and caught else 1


if __name__ == '__main__':
    sys.exit(main())
