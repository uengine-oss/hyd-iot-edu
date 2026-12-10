"""정비 요청 서버 — 정비팀이 운영하는 MCP 서버. 정비 요청을 읽고 등록하는 도구를 내놓는다. 파이썬 3.13 이상 표준 라이브러리만 쓴다.

회사에서는 정비팀 컴퓨터에 늘 켜져 있는 서버다. 이 실습에서는 내 PC에 대신 띄운다:
    python ../maintenance-system/request_server.py        (랩 폴더에서 — 띄운 터미널은 켜 둔다, 끝내려면 Ctrl+C)
그러면 이 PC의 주소 http://127.0.0.1:8765/mcp 에서 기다린다. 이 서버는 따로 켜져 있어 에이전트가 주소로 찾아오는 서버(Streamable HTTP)다.

- 정비 요청은 이 폴더의 requests.csv에 있다. 등록 도구는 그 파일에 한 줄을 더한다(진짜 정비 시스템에는 닿지 않는다).
- MCP 명세(modelcontextprotocol.io, 판 2025-06-18)의 Streamable HTTP대로 한 주소(/mcp)에 POST로 JSON-RPC 메시지 하나를 받아 JSON으로 답한다.
  알림은 202로 받기만 하고, GET(서버가 먼저 보내는 흐름)은 열지 않는다(405). 이 PC 안(127.0.0.1)에서만 받는다.
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import csv
import io
import json
import sys
import threading
from datetime import date

for _stream in (sys.stdout, sys.stderr):
    _stream.reconfigure(encoding='utf-8')

HOST, PORT, PATH = '127.0.0.1', 8765, '/mcp'
HERE = Path(__file__).resolve().parent
TABLE = HERE / 'requests.csv'
COLUMNS = ['request_id', 'asset', 'task', 'requested_at', 'requested_by', 'status', 'due']
ASSETS = ('HYD-01', 'HYD-02', 'HYD-03')
PROTOCOLS = ('2025-11-25', '2025-06-18', '2025-03-26')
INFO = {'name': 'maintenance-requests', 'title': '정비 요청 서버', 'version': '1.0'}
LOCK = threading.Lock()

TOOLS = [
    {'name': 'list_requests',
     'description': '정비팀의 정비 요청 가운데 설비 하나에 걸린 정비 요청을 돌려준다. 요청마다 요청 번호 · 할 일 · 요청한 날 · 요청한 사람 · 상태(대기 · 진행 중 · 완료) · 기한이 있다. '
                    '상태를 넣으면 그 상태의 요청만 돌려준다.',
     'inputSchema': {'type': 'object', 'properties': {
         'asset': {'type': 'string', 'description': '설비 코드(HYD-01 | HYD-02 | HYD-03)'},
         'status': {'type': ['string', 'null'], 'description': '이 상태의 요청만 볼 때(대기 · 진행 중 · 완료). 비우면 모두'}},
         'required': ['asset'], 'additionalProperties': False},
     'annotations': {'title': '정비 요청 읽기', 'readOnlyHint': True}},
    {'name': 'create_request',
     'description': '정비 요청 하나를 새로 등록한다. 등록한 요청은 정비팀의 대기 목록에 올라가 정비팀이 일정을 잡는다. 돌려주는 것은 새 요청 번호와 등록한 내용이다.',
     'inputSchema': {'type': 'object', 'properties': {
         'asset': {'type': 'string', 'description': '설비 코드(HYD-01 | HYD-02 | HYD-03)'},
         'task': {'type': 'string', 'description': '할 일 — 무엇을 해 달라는 요청인지 한 줄'},
         'requested_by': {'type': 'string', 'description': '요청한 사람'},
         'due': {'type': ['string', 'null'], 'description': '기한(예: 2026-11-30). 없으면 비운다'}},
         'required': ['asset', 'task', 'requested_by'], 'additionalProperties': False},
     'annotations': {'title': '정비 요청 등록', 'readOnlyHint': False, 'destructiveHint': False}},
]


def rows():
    with open(TABLE, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def list_requests(asset, status=None):
    if asset not in ASSETS:
        raise ValueError(f'그 설비의 정비 요청이 없습니다(asset={asset}). 실제 설비 코드: {" · ".join(ASSETS)}')
    found = [r for r in rows() if r['asset'] == asset and (not status or r['status'] == status)]
    return {'asset': asset, 'requests': found, 'count': len(found)}


def create_request(asset, task, requested_by, due=None):
    if asset not in ASSETS:
        raise ValueError(f'없는 설비입니다(asset={asset}). 실제 설비 코드: {" · ".join(ASSETS)}')
    with LOCK:
        table = rows()
        today = date.today()
        prefix = f'MR-{today:%y%m}-'
        number = 1 + max([int(r['request_id'][len(prefix):]) for r in table if r['request_id'].startswith(prefix)] or [0])
        row = {'request_id': f'{prefix}{number:03d}', 'asset': asset, 'task': task, 'requested_at': today.isoformat(),
               'requested_by': requested_by, 'status': '대기', 'due': due or ''}
        out = io.StringIO()
        w = csv.DictWriter(out, COLUMNS, lineterminator='\n')
        w.writeheader()
        w.writerows(table + [row])
        TABLE.write_text(out.getvalue(), encoding='utf-8', newline='')
    return {'created': row}


FUNCTIONS = {'list_requests': list_requests, 'create_request': create_request}


def handle(message):
    """JSON-RPC 메시지 하나 → 답(알림이면 None)."""
    method, ident, params = message.get('method'), message.get('id'), message.get('params') or {}
    if ident is None:
        return None
    if method == 'initialize':
        asked = params.get('protocolVersion')
        result = {'protocolVersion': asked if asked in PROTOCOLS else PROTOCOLS[0], 'capabilities': {'tools': {'listChanged': False}}, 'serverInfo': INFO}
    elif method == 'ping':
        result = {}
    elif method == 'tools/list':
        result = {'tools': TOOLS}
    elif method == 'tools/call':
        name, args = params.get('name'), params.get('arguments') or {}
        if name not in FUNCTIONS:
            return {'jsonrpc': '2.0', 'id': ident, 'error': {'code': -32602, 'message': f'Unknown tool: {name}'}}
        schema = next(t['inputSchema'] for t in TOOLS if t['name'] == name)
        missing = [k for k in schema['required'] if k not in args]
        unknown = [k for k in args if k not in schema['properties']]
        if missing or unknown:
            text = '넣은 값 오류 — ' + ('; '.join(([f'꼭 넣어야 하는 값 {", ".join(missing)}이 없습니다'] if missing else [])
                                               + ([f'{", ".join(unknown)}는 이 도구에 없는 값입니다'] if unknown else [])))
            result = {'content': [{'type': 'text', 'text': text}], 'isError': True}
        else:
            try:
                value = FUNCTIONS[name](**args)
                text = json.dumps(value, ensure_ascii=False)
                result = {'content': [{'type': 'text', 'text': text}], 'structuredContent': value, 'isError': False}
            except ValueError as exc:
                result = {'content': [{'type': 'text', 'text': str(exc)}], 'isError': True}
        print(f'  tools/call {name} {json.dumps(args, ensure_ascii=False)}' + (' → 오류' if result.get('isError') else ''), flush=True)
    else:
        return {'jsonrpc': '2.0', 'id': ident, 'error': {'code': -32601, 'message': f'Method not found: {method}'}}
    return {'jsonrpc': '2.0', 'id': ident, 'result': result}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, status, body=None):
        data = json.dumps(body, ensure_ascii=False).encode('utf-8') if body is not None else b''
        self.send_response(status)
        if body is not None:
            self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        origin = self.headers.get('Origin')
        if origin and not origin.startswith(('http://127.0.0.1', 'http://localhost')):
            return self.reply(403, {'jsonrpc': '2.0', 'id': None, 'error': {'code': -32000, 'message': 'Forbidden origin'}})
        if self.path.split('?')[0] != PATH:
            return self.reply(404, {'jsonrpc': '2.0', 'id': None, 'error': {'code': -32000, 'message': 'Not found'}})
        try:
            message = json.loads(self.rfile.read(int(self.headers.get('Content-Length') or 0)))
        except ValueError:
            return self.reply(400, {'jsonrpc': '2.0', 'id': None, 'error': {'code': -32700, 'message': 'Parse error'}})
        answer = handle(message)
        if answer is None:
            return self.reply(202)
        if message.get('method') in ('initialize', 'tools/list'):
            print(f'  {message["method"]}', flush=True)
        self.reply(200, answer)

    def do_GET(self):
        self.reply(405, {'jsonrpc': '2.0', 'id': None, 'error': {'code': -32000, 'message': 'Method not allowed'}})

    do_DELETE = do_GET


def main():
    try:
        server = ThreadingHTTPServer((HOST, PORT), Handler)
    except OSError as exc:
        print(f'정비 요청 서버를 띄우지 못했습니다 — {HOST}:{PORT}를 이미 다른 프로그램이 쓰고 있습니다({exc}). 앞서 띄운 정비 요청 서버가 켜져 있으면 그것을 씁니다.')
        return 1
    print(f'정비 요청 서버(정비팀)가 http://{HOST}:{PORT}{PATH} 에서 기다립니다. 이 터미널은 켜 둡니다 — 끝내려면 Ctrl+C.', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('정비 요청 서버를 끕니다.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
