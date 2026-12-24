"""정비 요청 서버 — 정비팀이 운영하는 MCP 서버. 정비 요청을 읽고 등록하는 도구와, 사건 기록을 남기는 도구를 제공한다. 파이썬 3.13 이상 표준 라이브러리만 쓴다.

회사에서는 정비팀 컴퓨터에 늘 켜져 있는 서버다. 이 실습에서는 내 PC에 대신 띄운다:
    python ../maintenance-system/request_server.py        (랩 폴더에서 — 띄운 터미널은 켜 둔다, 끝내려면 Ctrl+C)
그러면 이 PC의 주소 http://127.0.0.1:8765/mcp 에서 기다린다. 이 서버는 따로 켜져 있어 에이전트가 주소로 찾아오는 서버(Streamable HTTP)다.

- 정비 요청은 이 폴더의 requests.csv에, 사건 기록은 incident_records.csv에 있다(진짜 정비 시스템에는 닿지 않는다).
- 정비 요청의 칸은 정비팀의 양식과 같다(설비 · 할 일 · 언제까지 · 근거 · 정비 시간 · 설비 정지 시간 · 부품). 언제까지가 비었으면 받지 않는다. 언제 누가 갈지는 등록된 뒤 정비팀이 정한다.
  등록한 요청을 거두는 도구는 없다 — 정비팀이 그 요청을 보고 사람과 부품을 잡기 때문에, 거두려면 정비팀에 따로 말해야 한다.
- 사건 기록은 같은 사건을 다시 적으면 앞의 것을 고쳐 쓴다. 틀리게 적었으면 다시 적으면 된다.
- 이 정비 시스템은 2026-12-10(목) 아침에 있다 — 등록한 요청의 요청한 날과 요청 번호(MR-2612-…)는 그날로 적는다.
- MCP 명세(modelcontextprotocol.io, 판 2025-06-18)의 Streamable HTTP대로 한 주소(/mcp)에 POST로 JSON-RPC 메시지 하나를 받아 JSON으로 답한다.
  알림은 202로 받기만 하고, GET(서버가 먼저 보내는 흐름)은 열지 않는다(405). 이 PC 안(127.0.0.1)에서만 받는다.
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import csv
import io
import json
import os
import re
import sys
import threading
import urllib.request
from datetime import date

for _stream in (sys.stdout, sys.stderr):
    _stream.reconfigure(encoding='utf-8')

HOST, PORT, PATH = '127.0.0.1', 8765, '/mcp'
HERE = Path(__file__).resolve().parent
TABLE, RECORDS = HERE / 'requests.csv', HERE / 'incident_records.csv'
TODAY = date(2026, 12, 10)
COLUMNS = ['request_id', 'asset', 'task', 'requested_at', 'requested_by', 'status', 'due', 'source', 'hours', 'stop_hours', 'parts']
RECORD_COLUMNS = ['night', 'asset', 'first_alarm', 'alarms', 'cause', 'evidence', 'written_at']
ASSETS = tuple(f'HYD-{n:02d}' for n in (1, 2, 3, 4, 8, *range(9, 24)))
PROTOCOLS = ('2025-11-25', '2025-06-18', '2025-03-26')
INFO = {'name': 'maintenance-requests', 'title': '정비 요청 서버', 'version': '3.0', 'folder': str(HERE)}      # folder = 이 서버가 여는 표가 있는 자리
LOCK = threading.Lock()
ASSET = {'type': 'string', 'description': '설비 — 설비 코드(예: HYD-16). 한 번에 여러 대를 보는 일이면 · 로 잇는다(예: HYD-09 · HYD-10)'}

TOOLS = [
    {'name': 'list_requests',
     'description': '설비에 걸린 정비 요청을 돌려준다. 요청마다 요청 번호 · 할 일 · 요청한 날 · 요청한 사람 · 상태(대기 · 진행 중 · 완료) · 언제까지 · 정비 시간 · 부품이 있다.',
     'inputSchema': {'type': 'object', 'properties': {'asset': ASSET, 'status': {'type': ['string', 'null'], 'description': '이 상태의 요청만 볼 때(대기 · 진행 중 · 완료). 비우면 모두'}},
                     'required': ['asset'], 'additionalProperties': False},
     'annotations': {'title': '정비 요청 읽기', 'readOnlyHint': True}},
    {'name': 'create_request',
     'description': '정비 요청 하나를 정비팀의 양식대로 새로 등록한다. 등록한 요청은 정비팀의 대기 목록에 올라가 정비팀이 사람과 부품을 잡는다 — 거두려면 정비팀에 따로 말해야 한다. 돌려주는 것은 새 요청 번호와 등록한 내용이다.',
     'inputSchema': {'type': 'object', 'properties': {
         'asset': ASSET,
         'task': {'type': 'string', 'description': '할 일 — 정비 표준 작업 표에 있는 이름 그대로'},
         'due': {'type': 'string', 'description': '언제까지 — 2026-12-10 꼴의 날짜. 아직 정해지지 않았으면 빈 글'},
         'source': {'type': 'string', 'description': '근거 — 그 일이 나온 사건의 첫 경보(예: 16호기 02:19 경보)'},
         'hours': {'type': ['number', 'null'], 'description': '정비 시간 — 시간 단위'},
         'stop_hours': {'type': ['number', 'null'], 'description': '설비 정지 시간 — 그 정비를 하느라 설비를 세우는 시간(시간 단위). 세우지 않으면 0'},
         'parts': {'type': ['string', 'null'], 'description': '부품 — 쓸 부품의 번호. 없으면 비운다'},
         'requested_by': {'type': ['string', 'null'], 'description': '요청한 사람 — 이 요청을 거는 사람의 이름'}},
         'required': ['asset', 'task', 'due', 'source'], 'additionalProperties': False},
     'annotations': {'title': '정비 요청 등록', 'readOnlyHint': False, 'destructiveHint': False}},
    {'name': 'write_incident_record',
     'description': '밤사이 사건 하나의 기록을 남긴다. 설비와 첫 경보 시각이 같은 기록이 이미 있으면 새로 쓴 것으로 고친다 — 틀리게 적었으면 다시 적으면 된다.',
     'inputSchema': {'type': 'object', 'properties': {
         'night': {'type': 'string', 'description': '밤 — 그 밤이 시작된 날짜(예: 2026-12-09)'},
         'asset': ASSET,
         'first_alarm': {'type': 'string', 'description': '첫 경보 시각(예: 03:57)'},
         'alarms': {'type': 'string', 'description': '울린 경보의 이름들'},
         'cause': {'type': 'string', 'description': '찾은 원인 한 문장'},
         'evidence': {'type': 'string', 'description': '근거로 본 값과 때'}},
         'required': ['night', 'asset', 'first_alarm', 'cause'], 'additionalProperties': False},
     'annotations': {'title': '사건 기록 남기기', 'readOnlyHint': False, 'destructiveHint': False, 'idempotentHint': True}},
]


def rows(path, columns):
    if not path.is_file():
        return []
    with open(path, encoding='utf-8', newline='') as f:
        return [{c: r.get(c) or '' for c in columns} for r in csv.DictReader(f)]


def save(path, columns, table):
    out = io.StringIO()
    w = csv.DictWriter(out, columns, lineterminator='\n')
    w.writeheader()
    w.writerows(table)
    path.write_text(out.getvalue(), encoding='utf-8', newline='')


def units(asset):
    """「HYD-09 · HYD-10」 → ['HYD-09', 'HYD-10']. 없는 설비면 알린다."""
    got = [x for x in re.split(r'\s*[·,]\s*', str(asset or '').strip()) if x]
    lost = [x for x in got if x not in ASSETS]
    if not got or lost:
        raise ValueError(f'없는 설비입니다(asset={asset}). 있는 설비: {" · ".join(ASSETS)}')
    return got


def list_requests(asset, status=None):
    want = set(units(asset))
    found = [r for r in rows(TABLE, COLUMNS) if want & set(r['asset'].split(' · ')) and (not status or r['status'] == status)]
    return {'asset': asset, 'requests': found, 'count': len(found)}


def create_request(asset, task, due, source, hours=None, stop_hours=None, parts=None, requested_by=None):
    asset = ' · '.join(units(asset))
    empty = [say for say, value in (('할 일(task)', task), ('언제까지(due)', due), ('근거(source)', source)) if not str(value or '').strip()]
    if empty:
        raise ValueError(f'{" · ".join(empty)} 칸이 비어 있어 받지 않았습니다. 정비팀은 언제까지 해야 하는지를 보고 사람을 잡습니다.')
    try:
        day = date.fromisoformat(str(due).strip())
    except ValueError:
        raise ValueError(f'언제까지(due) 「{due}」을 읽지 못했습니다 — 2026-12-10 꼴로 적습니다.') from None
    if day < TODAY:
        raise ValueError(f'언제까지(due) {day.isoformat()}은 지난 날입니다 — 오늘은 {TODAY.isoformat()}입니다.')
    with LOCK:
        table = rows(TABLE, COLUMNS)
        prefix = f'MR-{TODAY:%y%m}-'
        number = 1 + max([int(r['request_id'][len(prefix):]) for r in table if r['request_id'].startswith(prefix)] or [0])
        text = lambda v: '' if v is None else f'{v:g}' if isinstance(v, (int, float)) else str(v)
        row = {'request_id': f'{prefix}{number:03d}', 'asset': asset, 'task': task.strip(), 'requested_at': TODAY.isoformat(), 'requested_by': (requested_by or '').strip(), 'status': '대기',
               'due': day.isoformat(), 'source': source.strip(), 'hours': text(hours), 'stop_hours': text(stop_hours), 'parts': parts or ''}
        save(TABLE, COLUMNS, table + [row])
    return {'created': row}


def write_incident_record(night, asset, first_alarm, cause, alarms='', evidence=''):
    row = {'night': night, 'asset': ' · '.join(units(asset)), 'first_alarm': first_alarm, 'alarms': alarms, 'cause': cause, 'evidence': evidence, 'written_at': TODAY.isoformat()}
    same = lambda r: all(r[k] == row[k] for k in ('night', 'asset', 'first_alarm'))
    with LOCK:
        table = rows(RECORDS, RECORD_COLUMNS)
        again = any(map(same, table))
        save(RECORDS, RECORD_COLUMNS, [r for r in table if not same(r)] + [row])
    return {'written': row, 'note': '앞서 적은 기록을 고쳤다' if again else '새로 적었다'}


FUNCTIONS = {f.__name__: f for f in (list_requests, create_request, write_incident_record)}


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


class Server(ThreadingHTTPServer):
    allow_reuse_address = os.name != 'nt'      # Windows에서는 이 값이 참이면 같은 자리에 서버 둘이 말없이 함께 켜져, 요청이 어느 쪽으로 가는지 알 수 없다


def already_on():
    """이 자리에 벌써 켜져 있는 MCP 서버가 자기를 뭐라고 알리나 — MCP 서버가 아니면 None."""
    ask = {'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {'protocolVersion': PROTOCOLS[0], 'capabilities': {}, 'clientInfo': {'name': 'request-server', 'version': INFO['version']}}}
    request = urllib.request.Request(f'http://{HOST}:{PORT}{PATH}', json.dumps(ask).encode('utf-8'), {'Content-Type': 'application/json', 'Accept': 'application/json, text/event-stream'})
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=3) as answer:
            return json.loads(answer.read())['result']['serverInfo']
    except (OSError, ValueError, KeyError, TypeError):
        return None


def main():
    try:
        server = Server((HOST, PORT), Handler)
    except OSError as exc:
        other = already_on()
        if other and other.get('folder') == INFO['folder']:
            print('정비 요청 서버가 벌써 켜져 있습니다 — 그것을 그대로 씁니다. 이 터미널은 닫아도 됩니다.')
            return 0
        print(f'정비 요청 서버를 띄우지 못했습니다 — {HOST}:{PORT}에 ' + ('다른 실습 폴더의 정비 요청 서버가 켜져 있습니다. 그 서버를 띄운 터미널에서 Ctrl+C로 끄고 이 명령을 다시 실행합니다.' if other else f'이미 다른 프로그램이 있습니다({exc}). 그 프로그램을 끄고 이 명령을 다시 실행합니다.'))
        return 1
    print(f'정비 요청 서버(정비팀)가 http://{HOST}:{PORT}{PATH} 에서 기다립니다. 이 터미널은 켜 둡니다 — 끝내려면 Ctrl+C.', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('정비 요청 서버를 끕니다.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
