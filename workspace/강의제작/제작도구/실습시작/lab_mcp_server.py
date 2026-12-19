"""MCP 서버 틀 — 서버 파일 하나의 함수들을 MCP 서버의 도구로 내놓는다(미리 만들어 둔 코드, 고치지 않는다). 파이썬 3.13 이상 표준 라이브러리만 쓴다.

서버 파일(예: app/features/inspection_server.py)이 이렇게 쓴다:
    from app.utils.mcp_server import read_only, serve

    @read_only                                  # (붙이면) 이 도구에 읽기 전용 표시(readOnlyHint)를 단다 — 서버에 연결하는 쪽에 알리는 안내다.
    def find_something(asset: str) -> dict:     #  실제로 무엇을 읽고 무엇을 못 하게 막는지는 함수의 코드가 정한다
        \"\"\"도구 설명 — 모델이 읽고 고르는 글.

        Args:
            asset: 넣을 값의 뜻.
        \"\"\"
        ...

    if __name__ == '__main__':
        serve(name='inspection-records', title='점검 기록 서버')

- 도구 = 서버 파일에서 정의한 공개 함수(이름이 _로 시작하지 않고, 다른 파일에서 가져온 것이 아닌 함수). 함수 이름 · 설명 글(docstring) · 인자의 꼴과 뜻을 읽는 규칙은
  에이전트 도구(app/features/tools.py)와 같다 — app/utils/lab_agent.py 맨 위 설명 「app/features/tools.py」.
- 이 틀이 MCP 명세(modelcontextprotocol.io, 판 2025-06-18)대로 주고받는다: 표준 입출력에 한 줄에 JSON-RPC 메시지 하나(stdio). initialize에 서버 이름과
  할 수 있는 일(도구)을 답하고, tools/list에 도구마다 name · description · inputSchema(넣을 값의 꼴)와 표시(annotations)를, tools/call에 그 함수를 불러
  돌려준 값을 글(content)과 구조화된 값(structuredContent)으로 답한다. 넣은 값이 꼴에 맞지 않거나 함수가 예외를 내면 서버를 멈추지 않고 그 까닭을
  오류 결과(isError)로 돌려준다 — 연결하는 쪽(에이전트)이 그것을 읽고 지어내지 않게.
- 이 서버는 연결하는 쪽이 띄운다(에이전트 설정의 command · args — app/utils/mcp_client.py). 사람이 직접 띄울 일은 없고, 도구를 직접 불러 보려면
  python run.py call <서버 파일> <도구> 이름=값 을 쓴다. 표준 출력은 주고받기에만 쓰므로 함수 안의 print는 표준 오류로 옮겨 적는다.
"""
from datetime import date, datetime, time as dtime
from pathlib import Path
import inspect
import json
import sys

PROTOCOLS = ('2025-11-25', '2025-06-18', '2025-03-26')      # 아는 판 — 연결하는 쪽이 이 가운데 하나를 말하면 그 판으로, 아니면 맨 앞 판으로 답한다


def read_only(fn):
    """도구에 읽기 전용 표시(readOnlyHint: true)를 단다. 표시일 뿐이다 — 무엇을 못 하게 막는지는 함수의 코드가 정한다."""
    fn._mcp_read_only = True
    return fn


def _iso(o):
    if isinstance(o, (datetime, date, dtime)):
        return o.isoformat()
    raise TypeError(f'{type(o).__name__} 값은 글로 바꿀 수 없습니다')


def _tools(module, label):
    """서버 파일의 공개 함수 → ({이름: 함수}, [MCP 도구 설명]). 읽을 수 없는 함수가 있으면 그 줄과 까닭을 표준 오류에 적고 멈춘다."""
    from app.utils import lab_agent as A
    A.FILES['tools'] = label                     # 도구 설명을 읽다 막히면 서버 파일 이름으로 알린다
    functions, problems, out = {}, [], []
    for attr, value in vars(module).items():
        if not attr.startswith('_') and inspect.isfunction(value) and value.__module__ == module.__name__ and value.__name__ == attr:
            functions[attr] = value
    for fn in sorted(functions.values(), key=lambda f: f.__code__.co_firstlineno):
        try:
            spec = A.describe(fn)['function']
        except A.ToolFileError as exc:
            problems.append(str(exc))
            continue
        tool = {'name': spec['name'], 'description': spec['description'], 'inputSchema': spec['parameters']}
        if getattr(fn, '_mcp_read_only', False):
            tool['annotations'] = {'readOnlyHint': True}
        out.append(tool)
    if problems:
        sys.stderr.write('서버 파일에서 도구 설명으로 바꾸지 못한 함수가 있어 멈춥니다:\n' + '\n'.join(f'  {p}' for p in problems) + '\n')
        raise SystemExit(1)
    return functions, out


def _result(value):
    """함수가 돌려준 값 → tools/call 결과. dict는 구조화된 값으로도 함께 준다. {"error": …}를 가진 dict는 도구 실행 오류(isError: true — MCP 명세의
    「도구 실행 오류는 결과 안에 isError로」)로 보낸다 — 도구 함수는 실패를 {"error": 까닭}으로 돌려준다(app/features/tools.py와 같은 꼴)."""
    if isinstance(value, str):
        return {'content': [{'type': 'text', 'text': value}], 'isError': False}
    text = json.dumps(value, ensure_ascii=False, default=_iso)
    out = {'content': [{'type': 'text', 'text': text}], 'isError': isinstance(value, dict) and 'error' in value}
    if isinstance(value, dict):
        out['structuredContent'] = json.loads(text)
    return out


def _error(text):
    return {'content': [{'type': 'text', 'text': text}], 'isError': True}


def serve(name, title=None, version='1.0'):
    """서버 파일의 함수들을 도구로 내놓고, 표준 입력이 닫힐 때까지 주고받는다."""
    root = Path(sys.modules['__main__'].__file__).resolve()
    lab = Path(__file__).resolve().parents[2]
    if str(lab) not in sys.path:
        sys.path.insert(0, str(lab))
    from app.utils import lab_agent as A
    A.configure(lab)
    module = sys.modules['__main__']
    functions, tools = _tools(module, root.relative_to(lab).as_posix() if root.is_relative_to(lab) else root.name)
    by_name = {t['name']: t for t in tools}
    wire = sys.stdout.buffer
    sys.stdout = sys.stderr                     # 도구 함수 안의 print가 주고받는 줄을 깨뜨리지 않게
    stdin = sys.stdin.buffer

    def send(message):
        wire.write((json.dumps(message, ensure_ascii=False, default=_iso) + '\n').encode('utf-8'))
        wire.flush()

    for raw in stdin:
        if not raw.strip():
            continue
        try:
            message = json.loads(raw.decode('utf-8'))
        except ValueError:
            send({'jsonrpc': '2.0', 'id': None, 'error': {'code': -32700, 'message': 'Parse error'}})
            continue
        method, ident, params = message.get('method'), message.get('id'), message.get('params') or {}
        if ident is None:                       # 알림(notifications/initialized 등) — 답하지 않는다
            continue
        if method == 'initialize':
            asked = params.get('protocolVersion')
            send({'jsonrpc': '2.0', 'id': ident, 'result': {
                'protocolVersion': asked if asked in PROTOCOLS else PROTOCOLS[0],
                'capabilities': {'tools': {'listChanged': False}},
                'serverInfo': {'name': name, 'version': version} | ({'title': title} if title else {})}})
        elif method == 'ping':
            send({'jsonrpc': '2.0', 'id': ident, 'result': {}})
        elif method == 'tools/list':
            send({'jsonrpc': '2.0', 'id': ident, 'result': {'tools': tools}})
        elif method == 'tools/call':
            tool, args = params.get('name'), params.get('arguments') or {}
            if tool not in by_name:
                send({'jsonrpc': '2.0', 'id': ident, 'error': {'code': -32602, 'message': f'Unknown tool: {tool}'}})
                continue
            problem = A.argument_problem(args, by_name[tool]['inputSchema'])
            if problem:
                send({'jsonrpc': '2.0', 'id': ident, 'result': _error(f'넣은 값 오류 — {problem}. 이 도구가 받는 값: '
                                                                      + json.dumps(by_name[tool]['inputSchema']['properties'], ensure_ascii=False))})
                continue
            try:
                value = functions[tool](**args)
                send({'jsonrpc': '2.0', 'id': ident, 'result': _result(value)})
            except Exception as exc:
                send({'jsonrpc': '2.0', 'id': ident, 'result': _error(f'도구가 실행 중 멈췄습니다 — {type(exc).__name__}: {exc}')})
        else:
            send({'jsonrpc': '2.0', 'id': ident, 'error': {'code': -32601, 'message': f'Method not found: {method}'}})
