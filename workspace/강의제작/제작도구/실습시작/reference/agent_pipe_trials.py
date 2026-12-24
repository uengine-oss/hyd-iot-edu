"""에이전트 배관(lab_agent.py) 시험 — 실제 중계 대신 이 PC의 가짜 중계(OpenAI 호환 /chat/completions 흉내)로 돌린다. 돈이 들지 않는다.

    PYTHONUTF8=1 .venv314/Scripts/python.exe workspace/강의제작/제작도구/실습시작/reference/agent_pipe_trials.py --out <새 폴더> [--pipe <lab_agent.py>]

- 시험 랩(창고 재고를 묻는 작은 랩 — 쿨러 자료와 상관없는 자료로 배관이 일반인지도 본다)을 --out 아래에 만들고, 학생 조건
  (UTF-8 모드 꺼짐 · cp949 파이프 — session2_project_trials.STUDENT)으로 `python run.py …`를 실제로 돌려 출력 · 실행 기록 · 결과 화면을 본다.
- 가짜 중계는 정해 둔 tool_calls를 돌려주고, 받은 요청이 OpenAI 꼴(assistant tool_calls 뒤에 그 id마다 tool 메시지)인지 엄격하게 본다.
  오류 꼴(401 · 모델 거절 · 예산 · 429 · 503 · 연결 끊김 · 알아볼 수 없는 답 · id 없는 도구 요청 · 키가 든 오류 글)도 흉내 낸다.
- --pipe에 일부러 망가뜨린 사본을 주면 시험이 실패해야 한다(시험이 실제로 잡는지 보는 길 — 이 파일의 --mutants가 사본 열하나를 만들어 돌린다).
- 이 시험의 통과는 「배관이 OpenAI 꼴 도구 호출을 맞게 다룬다」까지다. 실제 강의 중계(LiteLLM)와 수업 모델이 도구 호출을 받는지는 재지 않는다.
결과: <out>/결과.json(항목마다 통과 · 실패와 까닭), 시험 랩과 출력은 <out>/ 아래.
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import argparse
import contextlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time

HERE = Path(__file__).resolve().parent
PIPE = HERE.parent / 'lab_agent.py'
PAGE = HERE.parent / 'lab_agent_page.py'          # 결과 화면 — 랩에서는 app/ui/agent_page.py
THEME = HERE.parent / 'lab_theme.py'             # 화면 모양 — 랩에서는 app/ui/theme.py
sys.path.insert(0, str(HERE.parent))
from lab_frame import UTF8_OUT                      # noqa: E402 — 학생 run.py 머리와 같은 줄

KEY = 'sk-pipetest-0123456789abcdef'                # 가짜 중계만 받는 시험 키(실제 키가 아니다)
MODEL = 'test-model'
STUDENT = {'PYTHONUTF8': '0', 'PYTHONIOENCODING': 'cp949', 'PYTHONWARNDEFAULTENCODING': '1', 'PYTHONDONTWRITEBYTECODE': '1'}
INSTRUCTIONS = '<!-- 에이전트가 매번 받는 지시를 적는 곳 -->\n창고 담당을 돕는다. 도구로 재고를 확인하고 짧게 답한다.\n'

TOOLS = '''"""창고 일을 돕는 도구들 — 배관 시험용."""
from json import dumps            # 가져온 함수는 도구가 아니다
from typing import Literal

STOCK = {'bolt': 12, 'nut': 0}


def _helper():
    """밑줄로 시작하는 함수는 도구가 아니다."""
    return 1


def lookup_stock(item: str, warehouse: Literal['east', 'west'] = 'east') -> dict:
    """창고에서 물건 하나의 재고 수를 찾아 돌려준다.

    물건 이름은 영어 소문자로 넣는다.

    Args:
        item: 찾을 물건 이름.
        warehouse: 어느 창고에서 찾을지.
            넣지 않으면 동쪽 창고.

    Returns:
        재고 수와 창고.
    """
    if item not in STOCK:
        return {'item': item, 'found': False, 'known': sorted(STOCK)}
    return {'item': item, 'count': STOCK[item], 'warehouse': warehouse, 'note': '<b>x</b>'}


def add_numbers(values: list[float], label: str | None = None) -> float:
    """숫자 목록을 더한다.

    Args:
        values: 더할 숫자들.
        label: 붙일 이름(없어도 된다).
    """
    return sum(values)


def explode(reason: str = 'boom') -> str:
    """일부러 멈추는 도구(시험용).

    Args:
        reason: 멈출 때 적을 까닭.
    """
    raise RuntimeError('도구 안에서 일부러 낸 오류: ' + reason)
'''

ALARMS = 'alarm_id,asset,time,kind\nA1,W-1,2026-01-01T01:00:00,재고 문의\nA2,W-1,2026-01-01T02:00:00,합계 문의\nA3,W-2,2026-01-01T03:00:00,두 가지 문의\n'
EXPECTED = '# 답안지 — 경보마다 한 줄\nalarm_id,답,근거\nA1,볼트 재고 12개,창고 기록 lookup_stock\n'

# 깨뜨린 도구 파일 — (이름, 파일 글, 출력에 꼭 있어야 하는 「파일:줄 — 함수」 글들)
BROKEN = {
    'no_docstring': ('def find(x: str) -> str:\n    return x\n', ['tools.py:1 — find', 'docstring']),
    'arg_not_documented': ('def find(x: str, n: int = 1) -> str:\n    """찾는다.\n\n    Args:\n        x: 찾을 것.\n    """\n    return x\n',
                           ['tools.py:2 — find', '인자 n의 뜻이 없습니다']),
    'no_type_hint': ('def find(x) -> str:\n    """찾는다.\n\n    Args:\n        x: 찾을 것.\n    """\n    return x\n', ['tools.py:1 — find', '타입 힌트가 없습니다']),
    'unsupported_type': ('def find(x: tuple) -> str:\n    """찾는다.\n\n    Args:\n        x: 찾을 것.\n    """\n    return x\n', ['tools.py:1 — find', '바꿀 수 없습니다']),
    'korean_name': ('def 찾기(x: str) -> str:\n    """찾는다.\n\n    Args:\n        x: 찾을 것.\n    """\n    return x\n', ['tools.py:1 — 찾기', '영문']),
    'extra_arg_doc': ('def find(x: str) -> str:\n    """찾는다.\n\n    Args:\n        x: 찾을 것.\n        y: 없는 인자.\n    """\n    return x\n',
                      ['tools.py:2 — find', 'y는 함수에 없는 인자']),
    'syntax_error': ('def find(x: str) -> str\n    return x\n', ['tools.py:1 — 파이썬 문법']),
    'two_problems': ('def a(x) -> str:\n    """하나.\n\n    Args:\n        x: 값.\n    """\n\n\ndef b(y: str):\n    return y\n',
                     ['tools.py:1 — a', 'tools.py:9 — b']),
    'bad_args_line': ('def find(x: str) -> str:\n    """찾는다.\n\n    Args:\n        x 찾을 것\n    """\n    return x\n', ['tools.py:5 — find', '읽지 못했습니다']),
}


# ───────────── 가짜 중계 ─────────────
def tool_reply(step, calls, text=None):
    out = []
    for i, (name, args) in enumerate(calls):
        out.append({'id': f'c{step}_{i}', 'type': 'function', 'function': {'name': name, 'arguments': args if isinstance(args, str) else json.dumps(args, ensure_ascii=False)}})
    return {'role': 'assistant', 'content': text, 'tool_calls': out}


SCRIPT = {   # 경보 → 걸음마다 모델이 할 답(마지막은 도구 없는 글)
    'A1': [lambda: tool_reply(1, [('lookup_stock', {'item': 'bolt'})]),
           lambda: tool_reply(2, [('delete_everything', {}), ('lookup_stock', {'item': 5})]),
           lambda: tool_reply(3, [('explode', {'reason': '시험'})]),
           lambda: tool_reply(4, [('lookup_stock', '{oops')], text='넣은 값을 다시 적어 봅니다.'),
           lambda: {'role': 'assistant', 'content': '결론: 볼트 재고는 12개입니다.\n근거: lookup_stock 결과'}],
    'A3': [lambda: tool_reply(1, [('lookup_stock', {'item': 'nut', 'warehouse': 'west'}), ('add_numbers', {'values': [1.5, 2], 'label': None})]),
           lambda: {'role': 'assistant', 'content': '{"원인": "너트 재고 없음", "근거": ""}'}],
}


class Relay(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self):
        super().__init__(('127.0.0.1', 0), Handler)
        self.mode, self.log, self.problems, self.count = 'normal', [], [], 0


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, status, value):
        data = json.dumps(value, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        server = self.server
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        server.count += 1
        server.log.append({'path': self.path, 'auth_ok': self.headers.get('Authorization') == 'Bearer ' + KEY, 'body': body})
        mode = server.mode
        if mode == 'drop' or (mode == 'drop_once' and server.count == 1):
            self.close_connection = True                       # 답 없이 연결을 끊는다
            return
        errors = {'401': (401, {'error': {'message': 'Authentication Error, Invalid proxy server token passed.', 'type': 'auth_error'}}),
                  'model': (401, {'error': {'message': f"key not allowed to access model. This key can only access models=['coding']. Tried to access {MODEL}",
                                            'type': 'key_model_access_denied', 'code': '401'}}),
                  'invalid_model': (400, {'error': {'message': f'Invalid model name passed in model={MODEL}', 'type': 'invalid_request_error'}}),
                  'budget': (400, {'error': {'message': 'Budget has been exceeded! Current cost: 5.1, Max budget: 5.0', 'type': 'budget_exceeded'}}),
                  '429': (429, {'error': {'message': 'Rate limit reached', 'type': 'rate_limit'}}),
                  '503': (503, {'error': {'message': 'Service Unavailable', 'type': 'api_error'}}),
                  'leak400': (400, {'error': {'message': f'Bad request. Received API Key = {KEY}', 'type': 'invalid_request_error'}})}
        if mode in errors:
            return self.send(*errors[mode])
        if mode == 'garbage':
            data = b'<html>not json</html>'
            self.send_response(200)
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            return self.wfile.write(data)
        if mode == 'slow':
            time.sleep(3)
        problem = check_request(body, self.headers)
        if problem:
            server.problems.append(problem)
            return self.send(400, {'error': {'message': 'fake relay: ' + problem, 'type': 'invalid_request_error'}})
        messages = body['messages']
        step = sum(1 for m in messages if m['role'] == 'assistant') + 1
        if mode == 'fail_at_2' and step == 2:
            return self.send(503, {'error': {'message': 'Service Unavailable', 'type': 'api_error'}})
        alarm = re.search(r'- alarm_id: (\S+)', messages[1]['content']).group(1)
        if mode == 'noid':
            message = {'role': 'assistant', 'content': None, 'tool_calls': [{'type': 'function', 'function': {'name': 'lookup_stock', 'arguments': '{}'}}]}
        elif alarm == 'A2':                                    # 늘 도구를 더 요청한다 → 최대 반복에서 멈춰야 한다
            message = tool_reply(step, [('add_numbers', {'values': [1, step]})])
        elif alarm in SCRIPT:
            script = SCRIPT[alarm]
            message = script[min(step, len(script)) - 1]()
        else:                                                  # --asset/--at로 고른 때
            message = {'role': 'assistant', 'content': f'{alarm} 그때는 기록이 없습니다.'}
        finish = 'tool_calls' if message.get('tool_calls') else 'stop'
        if mode == 'length':                                   # 답 길이 한도에서 잘림 — 반쯤 적힌 도구 요청과 함께 온다
            finish = 'length'
            message = {'role': 'assistant', 'content': '원인 후보를 차례로 보면 먼저',
                       'tool_calls': [{'id': 'call-cut', 'type': 'function', 'function': {'name': 'lookup_stock', 'arguments': '{"item": "nu'}}]}
        self.send(200, {'id': f'fake-{server.count}', 'model': 'fake-backend-model', 'object': 'chat.completion',
                        'choices': [{'index': 0, 'finish_reason': finish, 'message': message}],
                        'usage': {'prompt_tokens': 100 * step, 'completion_tokens': 10, 'total_tokens': 100 * step + 10,
                                  'completion_tokens_details': {'reasoning_tokens': 4}}})


def check_request(body, headers):
    """실제 OpenAI 호환 서버가 거절할 꼴을 여기서도 거절한다."""
    if headers.get('Authorization') != 'Bearer ' + KEY:
        return 'Authorization 머리가 다름'
    if body.get('model') != MODEL:
        return 'model이 다름'
    if not isinstance(body.get('max_completion_tokens'), int):
        return 'max_completion_tokens 없음'
    messages = body.get('messages') or []
    if len(messages) < 2 or messages[0]['role'] != 'system' or messages[1]['role'] != 'user':
        return '첫 두 메시지가 system · user가 아님'
    for tool in body.get('tools', []):
        f = tool.get('function') or {}
        if tool.get('type') != 'function' or not re.fullmatch(r'[A-Za-z0-9_-]{1,64}', f.get('name', '')) or (f.get('parameters') or {}).get('type') != 'object':
            return f'도구 설명 꼴이 틀림: {tool}'
    if 'tools' in body and not body['tools']:
        return '빈 tools 목록'
    i = 2
    while i < len(messages):
        m = messages[i]
        if m['role'] == 'assistant':
            ids = [c['id'] for c in m.get('tool_calls') or []]
            answered = [x.get('tool_call_id') for x in messages[i + 1:i + 1 + len(ids)]]
            if ids and (answered != ids or any(x['role'] != 'tool' for x in messages[i + 1:i + 1 + len(ids)])):
                return f'assistant의 tool_calls {ids} 뒤에 그 id의 tool 메시지가 차례로 오지 않음({answered})'
            if any(not isinstance(x.get('content'), str) or not x['content'] for x in messages[i + 1:i + 1 + len(ids)]):
                return 'tool 메시지 content가 빈 글이거나 글이 아님'
            i += 1 + len(ids)
        else:
            return f'{i}번째 메시지 role {m["role"]}가 자리에 맞지 않음'
    return None


# ───────────── 시험 랩 ─────────────
def make_lab(folder, port, tools=TOOLS, turns=5, extra=None, env=None):
    if folder.exists():
        shutil.rmtree(folder)
    files = {'run.py': '"""시험 랩 실행 파일."""\nimport sys\n' + UTF8_OUT + 'from app.utils import lab_agent\n\nsys.exit(lab_agent.main())\n',
             'app/utils/lab_agent.py': PIPE.read_text(encoding='utf-8'),
             'app/ui/agent_page.py': PAGE.read_text(encoding='utf-8'), 'app/ui/theme.py': THEME.read_text(encoding='utf-8'),
             'app/features/tools.py': tools, 'app/features/instructions.md': INSTRUCTIONS,
             'app/features/agent.json': json.dumps({'_': '최대 반복 수', 'max_turns': turns}, ensure_ascii=False),
             'app/features/expected.csv': EXPECTED, 'data/alarms.csv': ALARMS,
             '.env': env if env is not None else f'OPENAI_BASE_URL=http://127.0.0.1:{port}/v1\nLLM_API_KEY={KEY}\nLLM_MODEL={MODEL}\n'}
    for name, text in (files | (extra or {})).items():
        p = folder / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding='utf-8', newline='\n')
    return folder


def run(folder, *args):
    """학생 조건으로 `python run.py …` 한 번 — (종료 코드, 출력). 출력이 UTF-8이 아니거나 글자표 오류가 있으면 그것을 출력에 적는다."""
    result = subprocess.run([sys.executable, 'run.py', *args, '--no-open'], cwd=folder, capture_output=True, env=os.environ | STUDENT, timeout=120)
    raw = result.stdout + result.stderr
    try:
        text = raw.decode('utf-8')
    except UnicodeDecodeError as exc:
        text = f'[UTF-8 아님: {exc}] ' + raw.decode('utf-8', 'replace')
    (folder / '_runs.log').open('a', encoding='utf-8', newline='\n').write(f'$ python run.py {" ".join(args)}  → {result.returncode}\n{text}\n')
    return result.returncode, text


class Checks:
    def __init__(self):
        self.items = []

    def __call__(self, name, ok, detail=''):
        self.items.append({'name': name, 'ok': bool(ok), 'detail': '' if ok else str(detail)[:600]})
        print(('  통과 ' if ok else '  실패 ') + name + ('' if ok else f' — {str(detail)[:300]}'))
        return ok


def trace_of(folder, name):
    p = folder / 'output/trace' / f'{name}.json'
    return json.loads(p.read_text(encoding='utf-8')) if p.is_file() else None


def statuses(trace):
    return [[r['status'] for r in s.get('tool_runs', [])] for s in trace['steps']]


def no_key(folder, text):
    """출력과 폴더의 output/ · _runs.log 어디에도 시험 키가 없어야 한다."""
    found = [p.name for p in (folder / 'output').rglob('*') if p.is_file() and KEY in p.read_text(encoding='utf-8', errors='replace')] if (folder / 'output').is_dir() else []
    return KEY not in text and not found, found


def trials(out, relay):
    port = relay.server_address[1]
    c = Checks()
    good = lambda r, t: not re.search(r'UnicodeEncodeError|UnicodeDecodeError|EncodingWarning|Traceback|\[UTF-8 아님', t)

    print('1. 도구 목록 만들기')
    lab = make_lab(out / 'lab-main', port)
    code, text = run(lab, 'tools')
    specs = json.loads((lab / 'output/tools.json').read_text(encoding='utf-8')) if (lab / 'output/tools.json').is_file() else []
    names = [s['function']['name'] for s in specs]
    c('tools 명령이 0으로 끝나고 글자가 깨지지 않음', code == 0 and good(code, text), text)
    c('공개 함수 셋만 도구(밑줄 함수 · 가져온 함수 제외), 파일 차례', names == ['lookup_stock', 'add_numbers', 'explode'], names)
    want = {'type': 'function', 'function': {'name': 'lookup_stock', 'description': '창고에서 물건 하나의 재고 수를 찾아 돌려준다.\n\n물건 이름은 영어 소문자로 넣는다.',
            'parameters': {'type': 'object', 'properties': {
                'item': {'type': 'string', 'description': '찾을 물건 이름.'},
                'warehouse': {'type': 'string', 'enum': ['east', 'west'], 'description': '어느 창고에서 찾을지. 넣지 않으면 동쪽 창고.', 'default': 'east'}},
                'required': ['item'], 'additionalProperties': False}}}
    c('lookup_stock 설명 = docstring에서 Args: 앞의 글 전체(둘째 문단까지, Returns: 칸은 빠짐), 인자 = 타입 힌트 · Args 칸 · 기본값 · Literal', specs[:1] == [want], specs[:1])
    c('add_numbers: list[float] → array of number, 「str | None」 → type [string, null]', bool(specs[1:2]) and specs[1]['function']['parameters']['properties'] == {
        'values': {'type': 'array', 'items': {'type': 'number'}, 'description': '더할 숫자들.'},
        'label': {'type': ['string', 'null'], 'description': '붙일 이름(없어도 된다).', 'default': None}}, specs[1:2])
    c('터미널에 도구 목록 JSON이 그대로 찍힘', '"name": "lookup_stock"' in text, text[:200])
    code, text = run(lab, 'tools', '--without', 'explode')
    c('tools --without은 그 도구를 뺀 목록', code == 0 and '"explode"' not in text and '"add_numbers"' in text, text[:300])
    code, text = run(lab)
    c('명령 없이 python run.py만 치면 쓸 수 있는 명령을 한국어로 보임', code == 0 and 'python run.py tools' in text and 'python run.py agent' in text and 'usage' not in text, text)
    code, text = run(lab, 'tool')
    c('모르는 명령이면 그렇다고 알리고 쓸 수 있는 명령을 보임', code == 2 and '모르는 명령입니다: tool' in text and 'invalid choice' not in text, text)

    print('2. 읽을 수 없는 도구 함수는 파일:줄로 멈춤(일부러 깨뜨린 도구 파일)')
    for name, (source, needles) in BROKEN.items():
        bad = make_lab(out / f'lab-broken-{name}', port, tools=source)
        code, text = run(bad, 'tools')
        c(f'깨뜨린 도구 {name}: 멈추고 {needles} 를 알림', code == 1 and all(n in text for n in needles) and good(code, text), text)
    relay.log[:] = []
    code, text = run(bad, 'agent', 'A1')
    c('깨뜨린 도구로 agent를 돌려도 모델을 부르기 전에 멈춤', code == 1 and '바꾸지 못한 함수' in text and not relay.log, (code, len(relay.log), text))
    empty = make_lab(out / 'lab-no-tools', port, tools='"""에이전트가 쓸 도구 — 아직 비었다."""\n')
    code, text = run(empty, 'tools')
    c('도구가 하나도 없으면 tools가 알아듣는 말로 멈춤', code == 1 and '도구가 아직 없습니다' in text and good(code, text), text)
    relay.log[:] = []
    code, text = run(empty, 'agent', 'A1')
    c('도구가 하나도 없으면 agent가 모델을 부르지 않고 멈춤', code == 1 and '도구가 아직 없어' in text and not relay.log, (code, len(relay.log), text))

    print('3. 에이전트 루프 — 목록에 있는 도구 실행 · 목록 밖 도구 막기 · 넣은 값 오류 · 도구 예외 · 끝')
    relay.mode, relay.log[:] = 'normal', []
    code, text = run(lab, 'agent', 'A1')
    t = trace_of(lab, 'alarm-A1')
    c('agent A1이 0으로 끝나고 글자가 깨지지 않음', code == 0 and good(code, text), text)
    c('가짜 중계가 받은 요청이 모두 OpenAI 꼴(tool_calls 뒤에 그 id의 tool 메시지)', not relay.problems, relay.problems)
    c('걸음마다 상태: ok → blocked+bad_arguments → error → bad_arguments → 답', t and statuses(t) == [['ok'], ['blocked', 'bad_arguments'], ['error'], ['bad_arguments'], []],
      t and statuses(t))
    c('멈춘 까닭 answered · 마지막 답 그대로', t and t['stopped']['reason'] == 'answered' and t['final_answer'] == '결론: 볼트 재고는 12개입니다.\n근거: lookup_stock 결과', t and t['stopped'])
    c('합계: 모델 5번 · 도구 5번 · 토큰 입력 1500 · 출력 50 · 그 가운데 생각 20', t and (t['totals']['model_calls'], t['totals']['tool_runs'], t['totals']['input_tokens'],
                                                              t['totals']['output_tokens'], t['totals']['reasoning_tokens']) == (5, 5, 1500, 50, 20)
      and '출력 50(그 가운데 생각 20)' in text, t and t['totals'])
    bodies = [x['body'] for x in relay.log]
    tool_msgs = lambda b: [m['content'] for m in b['messages'] if m['role'] == 'tool']
    c('둘째 요청에 첫 도구 결과(재고 12)가 tool 메시지로 감', len(bodies) > 1 and '"count": 12' in tool_msgs(bodies[1])[-1], bodies[1:2] and tool_msgs(bodies[1]))
    c('셋째 요청: 목록 밖 도구는 [실행하지 않음], 꼴 틀린 값은 [넣은 값 오류]로 돌려줌', len(bodies) > 2 and tool_msgs(bodies[2])[-2].startswith('[실행하지 않음]')
      and tool_msgs(bodies[2])[-1].startswith('[넣은 값 오류]') and 'item은 string 꼴' in tool_msgs(bodies[2])[-1], bodies[2:3] and tool_msgs(bodies[2])[-2:])
    probe = ('import json, sys; sys.path.insert(0, "."); from app.utils import lab_agent as A\n'
             'spec = {"add": {"function": {"parameters": {"type": "object", "required": ["values"], "properties": {"values": {"type": "array", "items": {"type": "number"}}, "note": {"type": "string"}}}}}}\n'
             'for a in ({"values": "[1, 2]", "note": "[3]"}, {"values": "1, 2"}, {"values": "{}"}, {"values": "[\\"x\\"]"}):\n'
             '    r, _ = A.run_tool({"function": {"name": "add", "arguments": json.dumps(a)}}, {"add": lambda values, note="": [sum(values), note]}, spec)\n'
             '    print(json.dumps([r["status"], r["arguments"]["values"], r["result"] if r["status"] == "ok" else ""]))')
    shown = subprocess.run([sys.executable, '-X', 'utf8', '-c', probe], cwd=lab, capture_output=True, timeout=60).stdout.decode('utf-8').split()
    c('목록을 받는 칸에 목록을 글로 감싸 넣으면 풀어서 부르고(글 칸은 그대로), 풀어도 꼴이 틀리면 지금처럼 [넣은 값 오류]', ''.join(shown) ==
      '["ok",[1,2],[3,"[3]"]]["bad_arguments","1,2",""]["bad_arguments","{}",""]["bad_arguments",["x"],""]', shown)
    broken = probe.split('for a in')[0] + ('r, _ = A.run_tool({"function": {"name": "add", "arguments": json.dumps({"values": "[[1, 2}, 3]"})}}, {"add": lambda values: 0}, spec)\nprint(r["status"], r["result"])')
    said = subprocess.run([sys.executable, '-X', 'utf8', '-c', broken], cwd=lab, capture_output=True, timeout=60).stdout.decode('utf-8')
    c('글로 감싼 목록의 JSON이 깨졌으면 몇 번째 글자에서 깨졌는지와 그 앞뒤를 돌려줌(LLM이 그 자리를 고쳐 다시 부르게)', said.startswith('bad_arguments') and '6번째 글자에서 깨졌습니다' in said and '[[1, 2⟦여기⟧}, 3]' in said, said)
    raise_line = TOOLS.split('\n').index(next(x for x in TOOLS.split('\n') if 'raise RuntimeError' in x)) + 1
    c(f'넷째 요청: 도구 예외를 [도구 오류]와 자리(tools.py:{raise_line})로 돌려줌', len(bodies) > 3 and tool_msgs(bodies[3])[-1].startswith('[도구 오류]')
      and f'app/features/tools.py:{raise_line}' in tool_msgs(bodies[3])[-1], bodies[3:4] and tool_msgs(bodies[3])[-1])
    c('다섯째 요청: JSON 아닌 넣은 값을 [넣은 값 오류]로 돌려줌, 모델이 함께 쓴 글도 assistant 메시지에 남음', len(bodies) > 4 and 'JSON 꼴이 아닙니다' in tool_msgs(bodies[4])[-1]
      and any(m['role'] == 'assistant' and m.get('content') == '넣은 값을 다시 적어 봅니다.' for m in bodies[4]['messages']), bodies[4:5] and tool_msgs(bodies[4])[-1])
    c('실행 기록: 첫 걸음에 보낸 것 = system · user 그대로, 둘째 걸음 = 새로 더한 assistant + tool 하나',
      t and [m['role'] for m in t['steps'][0]['sent']['new_messages']] == ['system', 'user'] and t['steps'][0]['sent']['new_messages'][0]['content'] == INSTRUCTIONS.split('-->\n')[1].strip()
      and [m['role'] for m in t['steps'][1]['sent']['new_messages']] == ['assistant', 'tool'], t and [s['sent'] for s in t['steps'][:2]])
    c('실행 기록: 받은 것(요청한 도구 · 넣은 값) · 걸린 초 · 토큰이 걸음마다', t and all('received' in s and 'tokens' in s and 'model_seconds' in s for s in t['steps'])
      and t['steps'][1]['received']['tool_calls'][0]['tool'] == 'delete_everything', t and t['steps'][1].get('received'))
    c('실행 기록 request에 도구 목록 전체 · 모델 이름, 키 없음', t and len(t['request']['tools']) == 3 and t['request']['model'] == MODEL, t and t['request'].get('model'))
    lines = text.splitlines()
    after = lambda head: next((lines[i + 1].strip() for i, x in enumerate(lines[:-1]) if x.strip() == head), '')
    c('터미널: 도구 한 번이 두 줄(도구 — 넣은 값, 그 아래 → 돌려받은 것), 넣은 값이 없으면 줄표 없이', after('걸음 1 · lookup_stock — bolt').startswith('→ item=bolt · count=12')
      and after('걸음 2 · delete_everything').startswith('→ [실행하지 않음]') and after('걸음 3 · explode — 시험').startswith('→ [도구 오류]'), text)
    c('터미널: 끝 줄과 횟수 · 시간 · 토큰 줄을 나눔, 결과 화면과 실행 기록 자리를 한 줄씩', '  끝 — LLM이 도구 요청 없이 답해 끝났습니다(걸음 5).' in lines
      and any(x.strip().startswith('LLM 5번 · 도구 5번 · ') for x in lines) and any(x.startswith('결과 화면: output/result.html') for x in lines)
      and '실행 기록: output/trace/' in lines, text)
    page = (lab / 'output/result.html').read_text(encoding='utf-8') if (lab / 'output/result.html').is_file() else ''
    c('결과 화면 실행 기록: 둘째 걸음부터는 바로 위 걸음의 도구 요청 · 결과를 다시 늘어놓지 않음, tool_call_id 줄 없음',
      '더해 다시 보냈습니다' in page and 'tool_call_id' not in page and '지시(system)' in page and '경보를 맡기는 글(user)' in page, '')
    c('결과 화면: 짧은 목록은 한 줄로(값 하나에 한 줄씩 늘어지지 않음), 걸음 줄 열 머리에 돌린 시각 없음, 마우스 안내 없음',
      '{&quot;item&quot;: &quot;bolt&quot;, &quot;count&quot;: 12' in page and '마우스' not in page and '<th>경보 A1</th>' in page, '')
    c('결과 화면: 결론 옆에 답안지(expected.csv) · 종료 조건 · 실행 기록 접기', '볼트 재고 12개' in page and '종료 조건 — 도구 요청 없이 답함' in page and '<details' in page, page[:300])
    c('결과 화면: 도구 결과의 HTML 글자를 그대로 내보내지 않음(<b>x</b> → 이스케이프)', '<b>x</b>' not in page and '&lt;b&gt;x&lt;/b&gt;' in page, '')

    print('4. 최대 반복에서 멈춤')
    relay.log[:] = []
    code, text = run(lab, 'agent', 'A2')
    t = trace_of(lab, 'alarm-A2')
    c('늘 도구를 요청하는 모델은 max_turns 5번 부르고 멈춤', t and t['stopped']['reason'] == 'max_turns' and t['totals']['model_calls'] == 5 and len(relay.log) == 5
      and t['final_answer'] is None, t and (t['stopped'], t['totals'], len(relay.log)))
    c('멈춘 까닭이 터미널과 결과 화면에', '걸음 한도 5에 닿아 멈췄습니다' in text and '종료 조건 — 걸음 한도에 닿음' in (lab / 'output/result.html').read_text(encoding='utf-8'), text)
    c('답안지에 없는 경보는 그렇다고 알림', '이 경보의 답이 아직 없습니다' in (lab / 'output/result.html').read_text(encoding='utf-8'), '')

    print('5. 도구 하나 뺀 실행 · 나란히 보기')
    relay.log[:] = []
    code, text = run(lab, 'agent', 'A1', '--without', 'lookup_stock')
    t = trace_of(lab, 'alarm-A1--without-lookup_stock')
    sent_tools = [[x['function']['name'] for x in b['body'].get('tools', [])] for b in relay.log]
    c('뺀 도구는 모델에게 보내지 않음', sent_tools and all('lookup_stock' not in x and 'explode' in x for x in sent_tools), sent_tools)
    c('모델이 뺀 도구를 요청하면 실행하지 않음(blocked)', t and t['steps'][0]['tool_runs'][0]['status'] == 'blocked' and t['request']['tools_removed'] == ['lookup_stock'], t and statuses(t))
    page = (lab / 'output/result.html').read_text(encoding='utf-8')
    c('결과 화면에 도구를 다 붙인 실행과 뺀 실행이 나란히', 'A1 — 도구 다 붙임' in page and 'A1 — lookup_stock 뺌' in page, '')
    code, text = run(lab, 'agent', 'A1', '--without', 'nothing')
    c('없는 도구 이름을 빼라고 하면 멈춤', code == 1 and '도구 목록에 없는 이름' in text, text)

    print('6. 설비와 시각을 주어 기록에 없는 때를 돌리기')
    relay.log[:] = []
    code, text = run(lab, 'agent', '--asset', 'W-9', '--at', '2026-02-03T04:05:00')
    user = relay.log[0]['body']['messages'][1]['content'] if relay.log else ''
    c('사용자 메시지에 그 설비 · 시각이 경보 꼴로 감', code == 0 and '- asset: W-9' in user and '- time: 2026-02-03T04:05:00' in user and user.startswith('경보 한 건입니다.'), user)
    c('실행 기록 at-… 와 「기록에 없는 때」 표시', trace_of(lab, 'at-W-9-2026-02-03T04-05-00') is not None and '답안지에 이 경보의 답이 없습니다' in (lab / 'output/result.html').read_text(encoding='utf-8'), text)
    code, text = run(lab, 'agent', '--asset', 'W-9')
    c('--asset만 주면 멈춤', code == 1 and '함께 씁니다' in text, text)
    code, text = run(lab, 'agent', '--asset', 'W-9', '--at', '어제')
    c('읽을 수 없는 시각이면 멈춤', code == 1 and '시각을 읽지 못했습니다' in text, text)
    relay.log[:] = []
    code, text = run(lab, 'agent', '--asset', 'W-9', '--at', '2026-02-03T04:05:00+09:00')
    c('경보 파일의 시각에 시간대가 없는데 시간대를 붙인 시각이면(또는 그 반대) 모델을 부르기 전에 꼴이 다르다고 멈춤 — 도구가 두 꼴을 견주다 멈추지 않게',
      code == 1 and '꼴이 다릅니다' in text and not relay.log, (code, text))

    page = (lab / 'output/result.html').read_text(encoding='utf-8') if (lab / 'output/result.html').is_file() else ''
    print('6-1. 맨 위 띠 · 조사')
    run(lab, 'agent', 'A1')
    page = (lab / 'output/result.html').read_text(encoding='utf-8')
    c('도구 오류가 난 실행은 끝까지 답했어도 맨 위 띠가 초록이 아님(「도구 오류나 결과 형식 알림이 있어요」)', '도구 오류나 결과 형식 알림이 있어요' in page and '답을 내고 끝냈어요' not in page, '')
    spec = importlib.util.spec_from_file_location('lab_agent_josa', lab / 'app/utils/lab_agent.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    said = [w + mod.josa(w, '이가') for w in ('원인', '근거', '확인하지 못한 것', '경보 10', '경보 2', 'tools.py', 'agent.json', 'delete_everything')]
    c('조사가 받침을 따름(원인이 · 근거가 · 것이 · 10이 · 2가 · py가 · json이 · everything이)', said == ['원인이', '근거가', '확인하지 못한 것이', '경보 10이', '경보 2가', 'tools.py가', 'agent.json이', 'delete_everything이'], said)
    c(*prose_check(lab / 'app/ui/agent_page.py'))
    from datetime import datetime as _dt, timezone as _tz
    _spec = {'type': 'function', 'function': {'name': 'when', 'parameters': {'type': 'object', 'properties': {}, 'required': []}}}
    _call = {'function': {'name': 'when', 'arguments': '{}'}}
    rec_ok, msg_ok = mod.run_tool(_call, {'when': lambda: {'measured_at': _dt(2026, 11, 3, 2, 14, tzinfo=_tz.utc)}}, {'when': _spec})
    rec_bad, msg_bad = mod.run_tool(_call, {'when': lambda: {'seen': {1, 2}}}, {'when': _spec})
    rec_long, msg_long = mod.run_tool(_call, {'when': lambda: '가' * (mod.MAX_RESULT + 1)}, {'when': _spec})
    c('도구가 너무 긴 글을 돌려주면 보내지 않고 [도구 오류]로 알리고, 한도까지는 그대로 보냄', rec_long['status'] == 'error' and len(msg_long) < 300 and f'{mod.MAX_RESULT + 1:,}자라' in msg_long
      and mod.run_tool(_call, {'when': lambda: '가' * mod.MAX_RESULT}, {'when': _spec})[0]['status'] == 'ok', (rec_long['status'], msg_long[:300]))
    fenced, partial = '```json\n{"원인": "핀 오염"}\n```', '먼저 답합니다.\n```json\n{"원인": "핀 오염"}\n```'
    c('결과의 형식: 답 전체를 감싼 ```json 울타리 하나는 벗겨 넘기고, 울타리가 답 일부만 감싸면 그대로 둠',
      mod.unfence(fenced) == '{"원인": "핀 오염"}' and mod.unfence(partial) == partial and mod.unfence('{"a": 1}') == '{"a": 1}',
      (mod.unfence(fenced), mod.unfence(partial)))
    c('결과 읽기: 답 전체가 JSON · 상자 하나 · 설명 뒤에 붙은 객체는 읽고, 상자가 여럿이거나 JSON이 없으면 읽지 않음',
      mod.object_in(fenced) == ({'원인': '핀 오염'}, '') and mod.object_in(partial) == ({'원인': '핀 오염'}, 'box') and mod.object_in('**결론**: 따로 둔다.\n\n{"묶음": [], "까닭": "{다름}"}') == ({'묶음': [], '까닭': '{다름}'}, 'tail')
      and mod.object_in(partial + '\n' + partial) == (None, '') and mod.object_in('{여기}는 값이 아니다') == (None, '') and mod.object_in(None) == (None, ''), [mod.object_in(x) for x in (fenced, partial, '글\n{"가": 1}', partial + '\n' + partial)])
    c('도구가 돌려준 날짜 · 시각은 ISO 글로 바꿔 보내고(실행 기록에도 글로), 바꿀 수 없는 값(set)은 [도구 오류]로 알림',
      rec_ok['status'] == 'ok' and rec_ok['result'] == {'measured_at': '2026-11-03T02:14:00+00:00'} and '2026-11-03T02:14:00+00:00' in msg_ok
      and rec_bad['status'] == 'error' and msg_bad.startswith('[도구 오류] when 도구가 돌려준 값을 글로 바꾸지 못했습니다'), (rec_ok, msg_ok, rec_bad, msg_bad))

    print('7. 모두 돌리기')
    relay.log[:] = []
    code, text = run(lab, 'agent', 'all')
    page = (lab / 'output/result.html').read_text(encoding='utf-8')
    c('all: 세 경보 실행 기록과 결과 화면 세 칸', code == 0 and all(trace_of(lab, f'alarm-{a}') for a in ('A1', 'A2', 'A3')) and all(f'경보 {a}' in page for a in ('A1', 'A2', 'A3')), text)
    t = trace_of(lab, 'alarm-A3')
    c('한 걸음에 도구 둘을 함께 요청해도 둘 다 실행', t and statuses(t)[0] == ['ok', 'ok'], t and statuses(t))
    code, text = run(lab, 'agent', 'Z9')
    c('없는 경보 번호는 있는 번호와 함께 알리고 멈춤', code == 1 and 'A1, A2, A3' in text, text)

    print('8. 설정 · 경보 파일을 일부러 깨뜨림')
    for label, settings, needle in (('max_turns 비어 있음', {'max_turns': None}, '비어 있습니다'), ('읽지 않는 설정', {'max_turns': 3, 'model': 'x'}, '읽지 않는 설정'),
                                    ('max_turns 0', {'max_turns': 0}, '1부터')):
        (lab / 'app/features/agent.json').write_text(json.dumps(settings), encoding='utf-8')
        code, text = run(lab, 'agent', 'A1')
        c(f'agent.json {label} → 멈춤', code == 1 and needle in text, text)
    (lab / 'app/features/agent.json').write_text('{"max_turns": 5,}', encoding='utf-8')
    code, text = run(lab, 'agent', 'A1')
    c('agent.json JSON 꼴 틀림 → 파일:줄', code == 1 and 'app/features/agent.json:1' in text, text)
    (lab / 'app/features/agent.json').write_text('{"max_turns": 5}', encoding='utf-8')
    (lab / 'data/alarms.csv').write_text(ALARMS + 'A1,W-3,2026-01-01T09:00:00,또\n', encoding='utf-8')
    code, text = run(lab, 'agent', 'A1')
    c('경보 번호가 두 번 → 두 줄을 짚고 멈춤', code == 1 and 'data/alarms.csv:2 · 5' in text, text)
    (lab / 'data/alarms.csv').write_text(ALARMS, encoding='utf-8')
    (lab / 'app/features/instructions.md').write_text('<!-- 아직 비었음 -->\n', encoding='utf-8')
    code, text = run(lab, 'agent', 'A1')
    c('지시가 주석뿐이면 멈춤', code == 1 and '지시가 아직 없습니다' in text, text)
    (lab / 'app/features/instructions.md').write_text(INSTRUCTIONS, encoding='utf-8')

    print('9. 결과의 형식(result.py · result_fields.json)')
    extra = {'app/features/result_fields.json': json.dumps({'_': '메모', '원인': '원인 한 줄', '근거': '도구 결과 그대로', '확인하지 못한 것': '못 본 것'}, ensure_ascii=False),
             'app/features/result.py': 'import json\n\n\ndef make_result(answer, tool_runs):\n    out = json.loads(answer)\n'
                                       "    out['근거'] = [r['result'] for r in tool_runs if r['tool'] == 'lookup_stock' and r['status'] == 'ok']\n    return out\n"}
    rlab = make_lab(out / 'lab-result', port, extra=extra)
    relay.log[:] = []
    code, text = run(rlab, 'agent', 'A3')
    t = trace_of(rlab, 'alarm-A3')
    sent = [(m.get('content') or '') for b in relay.log[:1] for m in (b['body'] or {}).get('messages', []) if m.get('role') == 'system']
    c('결과의 형식이 있으면 그 이름 · 한 줄 설명 · 메모를 지시 뒤에 붙여 모델에 보냄(모델은 파일을 읽지 못한다)',
      len(sent) == 1 and sent[0].find('## 결과의 형식') > 0 and '## 결과의 형식 (app/features/result_fields.json)' in sent[0]
      and '- "원인": 원인 한 줄' in sent[0] and '- "확인하지 못한 것": 못 본 것' in sent[0] and '「원인」' not in sent[0] and '\n메모\n' in sent[0] and '- 메모' not in sent[0]
      and 'JSON 앞뒤에 다른 글은 적지 않는다.' in sent[0], sent[:1])
    res = (t or {}).get('result') or {}
    c('make_result가 도구 결과를 근거에 그대로 옮김', res.get('values', {}).get('근거') == [{'item': 'nut', 'count': 0, 'warehouse': 'west', 'note': '<b>x</b>'}], res)
    c('정해 둔 형식에서 빠진 것을 알림(터미널 · 기록)', res.get('problems') == ['「확인하지 못한 것」이 없습니다.'] and '[결과 형식] 「확인하지 못한 것」이 없습니다.' in text, (res, text))
    rpage = (rlab / 'output/result.html').read_text(encoding='utf-8') if (rlab / 'output/result.html').is_file() else ''
    c('결과 화면: 결과의 형식이 있으면 이름마다 결과와 답안지 한 표, LLM의 답 그대로는 접음(결론 표를 따로 두지 않음), 빠진 것 알림은 줄바꿈되는 글',
      '<th>담은 것</th>' in rpage and '<summary>LLM의 마지막 답 그대로</summary>' in rpage and '에이전트의 결론' not in rpage
      and '<p class="problem">「확인하지 못한 것」이 없습니다.</p>' in rpage and '결과 형식 알림이 있어요' in rpage, '')
    wlab = make_lab(out / 'lab-result-wrapped', port, extra=extra | {'app/features/result.py': "def make_result(answer, tool_runs):\n"
                    "    return {'values': {'원인': '가', '근거': '나', '확인하지 못한 것': '다'}, 'fields': ['원인', '근거', '확인하지 못한 것']}\n"})
    code, text = run(wlab, 'agent', 'A3')
    got = ((trace_of(wlab, 'alarm-A3') or {}).get('result') or {}).get('problems') or []
    c('이름을 다른 이름 아래에 한 겹 더 싸서 돌려주면(학생 역 Codex가 실제로 그랬다, 2026-12-23) 고칠 곳 하나만 알림', len(got) == 1 and '「values」 아래에 한 겹 더' in got[0]
      and 'app/features/result.py의 make_result' in got[0] and good(code, text), (got, text))
    elab = make_lab(out / 'lab-result-empty', port, extra={
        'app/features/result_fields.json': json.dumps({'원인': '원인 한 줄', '근거': '도구 결과의 목록', '이어지는 것': '이어지는 일의 목록 — 없으면 빈 목록'}, ensure_ascii=False),
        'app/features/result.py': "def make_result(answer, tool_runs):\n    return {'원인': '가', '근거': [], '이어지는 것': []}\n"})
    code, text = run(elab, 'agent', 'A3')
    got = ((trace_of(elab, 'alarm-A3') or {}).get('result') or {}).get('problems') or []
    c('빈 목록 — 설명에 「없으면 빈 목록」이라 적은 칸은 알리지 않고, 그렇게 적지 않은 칸은 비어 있다고 알림', got == ['「근거」가 비어 있습니다.'] and good(code, text), (got, text))

    print('10. 중계 오류 가르기')
    cases = [('401', '키(LLM_API_KEY)가 받은 키와 다르거나', 1), ('model', 'LLM 이름(LLM_MODEL)을 이 키로는 쓸 수 없습니다', 1),
             ('invalid_model', 'LLM 이름(LLM_MODEL)을 이 키로는 쓸 수 없습니다', 1), ('budget', '사용 한도(예산)를 다 썼습니다', 1),
             ('429', '요청이 많아', 1), ('503', '콜드스타트', 1), ('garbage', '알아볼 수 없는 답', 1), ('noid', '번호(id)나 도구 이름이 없습니다', 1),
             ('drop', '두 번 보냈지만 중계에 닿지 못했습니다', 2)]
    for mode, needle, sends in cases:
        relay.mode, relay.log[:], relay.count = mode, [], 0
        code, text = run(lab, 'agent', 'A3')
        c(f'중계 {mode} → 「{needle}」 · 보낸 수 {sends}', code == 1 and needle in text and len(relay.log) == sends and good(code, text), (code, len(relay.log), text))
    relay.mode, relay.log[:], relay.count = 'drop_once', [], 0
    code, text = run(lab, 'agent', 'A3')
    c('연결이 한 번 끊기면 한 번 더 보내 이어 감', code == 0 and '한 번 더 보냅니다' in text and len(relay.log) == 3, (code, len(relay.log), text))
    relay.mode, relay.log[:], relay.count = 'fail_at_2', [], 0
    code, text = run(lab, 'agent', 'A3')
    t = trace_of(lab, 'alarm-A3')
    c('둘째 걸음에서 중계 오류 → 멈추고 거기까지의 실행 기록과 결과 화면을 남김', code == 1 and t and t['stopped']['reason'] == 'relay_error' and len(t['steps']) == 2
      and 'received' not in t['steps'][1] and 'LLM에 보내지 못해 멈춤' in (lab / 'output/result.html').read_text(encoding='utf-8'), t and t['stopped'])
    relay.mode, relay.log[:], relay.count = 'length', [], 0
    code, text = run(lab, 'agent', 'A3')
    t = trace_of(lab, 'alarm-A3')
    page = (lab / 'output/result.html').read_text(encoding='utf-8')
    c('답이 길이 한도에서 잘림(finish_reason length) → 반쯤 적힌 도구 요청을 돌리지 않고 멈춰 종료 코드 1 · 터미널 · 기록 · 결과 화면에 알림',
      code == 1 and '답 길이 한도' in text and len(relay.log) == 1 and t and t['stopped']['reason'] == 'truncated' and t['totals']['tool_runs'] == 0
      and t['final_answer'] is None and '걸음 1 ·' not in text and '답이 길이 한도에서 잘려 멈춤' in page and '길이 한도에서 잘린 답 — 쓰지 않고 멈춤' in page
      and good(code, text), (code, t and t['stopped'], text))
    relay.mode, relay.log[:], relay.count = 'leak400', [], 0
    code, text = run(lab, 'agent', 'A3')
    ok, found = no_key(lab, text)
    c('중계 오류 글에 키가 들어 있어도 터미널 · 기록 · 화면에는 가려짐', code == 1 and ok and '(키 가림)' in text, (text, found))
    relay.mode = 'normal'

    print('11. 키 없음 · .env 꼴')
    for label, env, needle, want in (('키 빈 값', f'OPENAI_BASE_URL=http://127.0.0.1:{port}/v1\nLLM_API_KEY=\nLLM_MODEL={MODEL}\n', '키가 없어', 2),
                                     ('.env 없음', None, '키가 없어', 2),
                                     ('키 두 줄', f'OPENAI_BASE_URL=http://127.0.0.1:{port}/v1\nLLM_API_KEY={KEY}\nLLM_API_KEY=\nLLM_MODEL={MODEL}\n', '2 · 3줄에 LLM_API_KEY', 1),
                                     ('모델 이름 빈 값', f'OPENAI_BASE_URL=http://127.0.0.1:{port}/v1\nLLM_API_KEY={KEY}\nLLM_MODEL=\n', 'LLM_MODEL 값이 비어', 1)):
        elab = make_lab(out / 'lab-env', port)
        if env is None:
            (elab / '.env').unlink()
        else:
            (elab / '.env').write_text(env, encoding='utf-8')
        relay.log[:] = []
        code, text = run(elab, 'agent', 'A1')
        c(f'{label} → 보내지 않고 멈춤(종료 코드 {want})', code == want and needle in text and not relay.log, (code, text, len(relay.log)))

    print('12. 시간 초과 · 긴 기다림(이 프로세스 안에서 TIMEOUT_S를 1초, WAIT_SAY_S를 0.4초로 줄여 부름)')
    spec = importlib.util.spec_from_file_location('lab_agent_under_test', lab / 'app/utils/lab_agent.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.configure(lab)
    module.TIMEOUT_S, module.WAIT_SAY_S = 1, 0.4
    relay.mode, relay.log[:], said = 'slow', [], io.StringIO()
    try:
        with contextlib.redirect_stdout(said):
            module.call_model({'OPENAI_BASE_URL': f'http://127.0.0.1:{port}/v1', 'LLM_API_KEY': KEY, 'LLM_MODEL': MODEL},
                              [{'role': 'system', 'content': 's'}, {'role': 'user', 'content': '- alarm_id: A3'}], [])
        c('답이 늦으면 시간 초과로 멈추고 다시 보내지 않음', False, '멈추지 않았다')
    except module.Stop as stop:
        c('답이 늦으면 시간 초과로 멈추고 다시 보내지 않음', '1초 안에 오지 않았습니다' in stop.message and len(relay.log) == 1, (stop.message, len(relay.log)))
    time.sleep(1)
    c('기다리는 동안 한 줄씩 알리고, 멈춘 뒤에는 더 알리지 않음', said.getvalue().count('아직 답을 기다리고 있습니다') == 2, said.getvalue())
    relay.mode = 'normal'

    print('13. 답 기록 · 키 없이 다시 보이기(완성본의 길 — 코딩랩 K-4)')
    relay.mode, relay.log[:] = 'normal', []
    klab = make_lab(out / 'lab-kept', port)
    code, text = run(klab, 'agent', 'A1')
    first, sent = trace_of(klab, 'alarm-A1'), len(relay.log)
    kept = lambda folder: sorted(p.name for p in (folder / 'output/model_responses').glob('*.json')) if (folder / 'output/model_responses').is_dir() else []
    c('키가 있으면 걸음마다 받은 답을 output/model_responses/에 하나씩 기록(보낸 수와 같음), 기록에 키 없음',
      code == 0 and sent == 5 and len(kept(klab)) == 5 and no_key(klab, '')[0], (code, sent, kept(klab)))
    run(klab, 'agent', 'A3')
    nlab = out / 'lab-kept-moved'                    # 다른 자리로 옮긴 폴더(완성본을 학생 PC에 푼 것과 같음) — 키 · 실행 기록 · 결과 화면 없이 답 기록만
    if nlab.exists():
        shutil.rmtree(nlab)
    shutil.copytree(klab, nlab)
    (nlab / '.env').unlink()
    shutil.rmtree(nlab / 'output/trace')
    (nlab / 'output/result.html').unlink()
    before = kept(nlab)
    relay.log[:] = []
    code, text = run(nlab, 'agent', 'A1')
    again = trace_of(nlab, 'alarm-A1')
    same = lambda a, b: bool(a and b) and [s.get('received') for s in a['steps']] == [s.get('received') for s in b['steps']] \
        and statuses(a) == statuses(b) and a['final_answer'] == b['final_answer'] and a['stopped'] == b['stopped'] and a['totals'] == b['totals']
    c('키 없이 다른 자리에서 돌려도 기록에서 같은 답을 꺼내 같은 실행(걸음 · 도구 상태 · 마지막 답 · 합계), 중계에 하나도 보내지 않음, 터미널이 그렇다고 알림',
      code == 0 and not relay.log and same(first, again) and '답 기록' in text and good(code, text), (code, len(relay.log), text[-500:]))
    page = (nlab / 'output/result.html').read_text(encoding='utf-8') if (nlab / 'output/result.html').is_file() else ''
    c('키 없이 돌린 뒤 답 기록 수 그대로 · 실행 기록 answers=kept · 결과 화면이 키 없이 다시 보인 실행이라고 알림',
      kept(nlab) == before and again and again['request']['answers'] == 'kept' and '키 없이 다시 보인 실행' in page, (kept(nlab), before))
    (nlab / 'app/features/instructions.md').write_text(INSTRUCTIONS + '재고가 0이면 그렇다고 먼저 적는다.\n', encoding='utf-8')
    relay.log[:] = []
    code, text = run(nlab, 'agent', 'A1')
    t = trace_of(nlab, 'alarm-A1')
    page = (nlab / 'output/result.html').read_text(encoding='utf-8') if (nlab / 'output/result.html').is_file() else ''
    c('기록에 없는 요청으로 멈출 때 답이 기록된 명령(python run.py agent A1 · agent A3)을 알림', 'python run.py agent A1' in text and 'python run.py agent A3' in text, text[-500:])
    c('지시가 바뀌면 첫 걸음 요청이 기록에 없어 그 걸음에서 멈춤(종료 코드 1) — 짐작해 잇지 않고 보내지도 않음, 기록 · 결과 화면에 까닭',
      code == 1 and not relay.log and t and t['stopped']['reason'] == 'no_record' and len(t['steps']) == 1 and 'received' not in t['steps'][0]
      and '답 기록' in text and '답 기록에 없는 요청이라 멈춤' in page and kept(nlab) == before, (code, len(relay.log), t and t['stopped'], text[-300:]))
    (nlab / 'app/features/instructions.md').write_text(INSTRUCTIONS, encoding='utf-8')
    (nlab / 'app/features/tools.py').write_text(TOOLS.replace("STOCK = {'bolt': 12,", "STOCK = {'bolt': 13,"), encoding='utf-8')
    code, text = run(nlab, 'agent', 'A1')
    t = trace_of(nlab, 'alarm-A1')
    c('도구가 돌려준 결과가 기록 때와 다르면 그 결과를 실은 다음 걸음에서 멈춤(걸음 2)', code == 1 and t and t['stopped']['reason'] == 'no_record'
      and len(t['steps']) == 2 and statuses(t)[0] == ['ok'] and not relay.log, (code, t and t['stopped'], t and statuses(t)))
    (nlab / 'app/features/tools.py').write_text(TOOLS, encoding='utf-8')
    hint = '키가 없으면 따로 받는 완성본 ZIP으로 결과를 봅니다.'
    hlab = make_lab(out / 'lab-no-key-hint', port, env='', extra={'run.py': '"""시험 랩 실행 파일."""\nimport sys\n' + UTF8_OUT + 'from app.utils import lab_agent\n\n'
                                                                       f'sys.exit(lab_agent.main(no_key={hint!r}))\n'})
    code, text = run(hlab, 'agent', 'A1')
    c('키도 답 기록도 없으면 키 넣는 법과 그 랩의 안내 한 줄(main(no_key=))을 알리고 멈춤(종료 코드 2)', code == 2 and '키가 없어' in text and hint in text, (code, text))

    print('14. 키가 남지 않음 · 학생 파일을 덮어쓰지 않음')
    for folder in sorted(out.glob('lab-*')):
        ok, found = no_key(folder, '')
        c(f'{folder.name}: output/ 아래에 키 없음', ok, found)
    c('실행 뒤에도 app/features/tools.py는 그대로', (lab / 'app/features/tools.py').read_text(encoding='utf-8') == TOOLS, '')
    return c.items


PROSE_SAMPLE = ('## 후보별 결과\n| 후보 | 결과 | 평균 |\n|---|---|---|\n| 쿨러 핀 오염 | **흔적이 있다** | 65.6 |\n| 팬 구동 불량 | 흔적이 없다 |\n'
                '1. 쿨러 핀부터 확인\n2. 팬 진동을 다시 잰다\n- 미확인 없음\n근거 `evd:cooler-fouling-ce-low`는 흔적이 있다.')


def prose_check(page_file):
    """결과 화면이 모델의 마크다운 표 · 번호 목록을 표 · 번호 목록으로 그리는지(막대 · 가름 줄이 글로 남지 않는지) — (설명, 통과, 근거)."""
    root = str(Path(page_file).resolve().parents[2])      # 랩 폴더 — 결과 화면은 app.ui.theme을 불러온다
    sys.path.insert(0, root)
    try:
        spec = importlib.util.spec_from_file_location('agent_page_prose', page_file)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        sys.path.remove(root)
    vals = mod.value_html([{'tool': 'compare_evidence', 'result': {'average': 65.6, 'status': '흔적이 있다'}}, {'tool': 'compare_evidence', 'result': None}])
    if not (vals.startswith('<ol class="vals">') and vals.count('<li>') == 2 and '<b>average</b> 65.6' in vals and '{' not in vals and '&quot;' not in vals):
        return '결과 화면: 형식 칸의 목록 값은 항목마다 한 줄(「이름 값」)로 — JSON 괄호 · 따옴표가 남지 않음', False, vals[:400]
    got = mod.prose(PROSE_SAMPLE)
    ok = ('<table class="md"><thead><tr><th>후보</th><th>결과</th><th>평균</th></tr></thead>' in got
          and '<td>팬 구동 불량</td><td>흔적이 없다</td><td></td>' in got and '<b>흔적이 있다</b>' in got
          and '<ol><li>쿨러 핀부터 확인</li><li>팬 진동을 다시 잰다</li></ol>' in got and '<ul><li>미확인 없음</li></ul>' in got
          and '<code class="ic">evd:cooler-fouling-ce-low</code>' in got
          and '|' not in got and '---' not in got and '`' not in got)
    return ('결과 화면: 결론의 마크다운 표는 표로(칸이 모자란 줄은 빈 칸), 「1. 」 줄은 번호 목록, 「- 」 줄은 목록, 백틱 이름은 글자 모양만 — 막대 · 가름 줄 · 백틱이 글로 남지 않음',
            ok, got[:700])


MUTANTS = {   # 이름 → (바꿀 글, 바꿔 넣을 글) — 시험이 실제로 잡는지 보려고 일부러 망가뜨린 배관
    'no_block': ("    if name not in functions:\n        record['status'] = 'blocked'", "    if False:\n        record['status'] = 'blocked'"),
    'one_more_turn': ("range(first, first + setup['max_turns'])", "range(first, first + setup['max_turns'] + 1)"),
    'no_arg_check': ('    problem = broken or argument_problem(args, parameters)\n', '    problem = broken\n'),
    'no_broken_at': (" + (_broken_json(value) if kind in ('array', 'object') else '')\n", '\n'),
    'no_unwrap': ('        args = record[\'arguments\'] = unwrapped(args, parameters)\n', '        pass\n'),
    'no_truncate_stop': ("        if step['received']['finish_reason'] == 'length':", "        if False:"),
    'no_hide': ("    if _KEY:\n        text = text.replace(_KEY, '(키 가림)')\n    text = re.sub(r'(?<![A-Za-z0-9])sk-[A-Za-z0-9_\\-.]{4,}', 'sk-(키 가림)', text)   # 낱말 첫머리의 sk-만 — 실행 이름 ask-1f2e…의 「sk-」는 키가 아니다\n", ''),
    'no_keep': ('    keep_answer(key, conf, answer, seconds)\n', ''),
    'no_tz_check': ("        if aware is not None and aware != (at.tzinfo is not None):", "        if False:"),
    'no_iso': ("    if isinstance(o, (datetime, date, dtime)):\n        return o.isoformat()\n", ''),
    'no_unfence': ("    return m.group(1) if m and '```' not in m.group(1) else text\n", '    return text\n'),
    'no_format_sent': ("    form = load_format()\n    if form:\n        text += ", "    form = None\n    if form:\n        text += "),
    'no_wrap_check': ('    if wrap is not None:', '    if False:'),
    'kept_any': ("    p = ROOT / RESPONSES / f'{key}.json'\n    if not p.is_file():", "    p = (kept_answers() or [ROOT / RESPONSES / f'{key}.json'])[0]\n    if not p.is_file():"),
}


def main():
    global PIPE
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--pipe', type=Path, default=PIPE)
    parser.add_argument('--mutants', action='store_true', help='망가뜨린 배관 열하나로도 돌려, 시험이 각각을 잡는지 본다')
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    relay = Relay()
    threading.Thread(target=relay.serve_forever, daemon=True).start()
    report = {'pipe': str(args.pipe), 'python': sys.version.split()[0], 'started': time.strftime('%Y-%m-%dT%H:%M:%S')}
    try:
        PIPE = args.pipe.resolve()
        print(f'배관 {PIPE.name} — 가짜 중계 127.0.0.1:{relay.server_address[1]}')
        items = trials(out / 'pipe', relay)
        report['items'] = items
        report['failed'] = sum(not x['ok'] for x in items)
        if args.mutants:
            source = PIPE.read_text(encoding='utf-8')
            report['mutants'] = {}
            for name, (old, new) in MUTANTS.items():
                if source.count(old) != 1:
                    report['mutants'][name] = {'error': '바꿀 글을 한 곳에서 찾지 못함'}
                    continue
                copy = out / 'mutants' / name / 'lab_agent.py'
                copy.parent.mkdir(parents=True, exist_ok=True)
                copy.write_text(source.replace(old, new), encoding='utf-8', newline='\n')
                PIPE = copy
                relay.mode, relay.problems[:] = 'normal', []
                print(f'\n망가뜨린 배관 {name}')
                got = trials(out / 'mutants' / name / 'run', relay)
                report['mutants'][name] = {'failed': sum(not x['ok'] for x in got), 'caught_by': [x['name'] for x in got if not x['ok']][:8]}
    finally:
        relay.shutdown()
    (out / '결과.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(f'\n배관 시험: {len(report["items"]) - report["failed"]}/{len(report["items"])} 통과')
    for name, m in report.get('mutants', {}).items():
        print(f'망가뜨린 배관 {name}: ' + (m['error'] if 'error' in m else f'실패 {m["failed"]}개로 잡힘' if m['failed'] else '잡지 못함'))
    caught = all(m.get('failed') for m in report.get('mutants', {}).values())
    return 0 if report['failed'] == 0 and caught else 1


if __name__ == '__main__':
    sys.exit(main())
