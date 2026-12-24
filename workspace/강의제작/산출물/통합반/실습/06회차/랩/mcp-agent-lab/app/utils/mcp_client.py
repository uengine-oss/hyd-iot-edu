"""MCP 서버에 연결하기 — 에이전트가 MCP 서버에 연결해, 서버가 내놓는 도구를 자기 도구처럼 쓰게 하는 코드(미리 만들어 둔 것, 고치지 않는다).
run.py가 lab_agent.main(extensions=[skills, mcp_client])로 넘긴다. 파이썬 3.13 이상 표준 라이브러리만 쓴다.

MCP(Model Context Protocol)는 에이전트가 회사 시스템의 도구를 한 가지 방식으로 쓰게 하는 공개 표준이다. 서버는 자기 도구의 목록(이름 · 설명 · 넣을 값)을
내놓고, 에이전트는 서버에 이어 그 목록을 받아 모델에게 넘기며, 모델이 고른 도구를 서버에 불러 달라고 보낸다(명세 modelcontextprotocol.io, 판 2025-06-18).

연결하는 설정 — 에이전트 설정 파일(app/features/agent.json — 에이전트를 여럿 둔 랩(run.py의 agents)이면 고른 에이전트 폴더의 agent.json)의 "mcp_servers"에 서버마다 한 줄:
    "mcp_servers": {
        "<서버 이름>": {"command": "python", "args": ["app/features/<서버 파일>.py"]},       에이전트가 직접 띄워 연결하는 서버(stdio)
        "<서버 이름>": {"url": "http://127.0.0.1:8765/mcp", "enabled_tools": ["<도구>"]}    따로 켜져 있어 주소로 찾아가는 서버(HTTP)
    }
    command · args     에이전트가 띄울 명령과 그 뒤의 값(랩 폴더에서 띄운다). command가 python이면 지금 도는 파이썬으로 띄운다(UTF-8 모드).
    url                따로 켜져 있는 서버의 주소(Streamable HTTP).
    enabled_tools      (있으면) 이 서버의 도구 가운데 에이전트 도구 목록에 넣을 것만 — 허용 목록. 이 목록 밖의 도구는 목록에 들어오지 않아 모델이 부를 수 없다.
    disabled_tools     (있으면) 이 서버의 도구 가운데 목록에서 뺄 것.
                       두 목록에 서버가 내놓지 않는 이름(오타 같은)이 있으면 그 설정 파일:줄을 대며 멈춘다 — 조용히 빠지면 왜 도구가 없는지 모른다.
    auth               (url 서버만, 있으면) 로그인해 쓰는 서버의 서비스 이름 — 요청마다 그 계정의 토큰을 「Authorization: Bearer …」로 싣는다.
                       토큰은 로그인 코드(app/utils/oauth.py의 token(서비스, refresh))에서 받고, 아직 로그인하지 않았으면 「먼저 python run.py login <서비스>」로 멈춘다.
                       서버가 401로 답하면 토큰을 한 번 새로 받아 다시 보낸다.
    서버 이름은 영문 · 숫자 · 하이픈 · 밑줄로 짓는다. 도구 목록 · 실행 기록 · 결과 화면에는 도구마다 어느 서버에서 왔는지가 함께 남는다.

로그인해 쓰는 서버(auth)의 도구는 그 계정의 자료를 읽어, 다른 PC에서는 같은 결과가 나오지 않는다. 그래서 키가 있을 때 그 서버의 도구 목록(output/server_tools/<서버>.json)과
도구 결과(output/tool_results/ — app/utils/lab_agent.py 머리 설명)를 기록해 두고, 키 없이 에이전트를 다시 보일 때는 그 서버에 닿지 않고 두 기록을 쓴다(로그인하지 않아도 된다).
도구 목록만 보는 tools는 LLM을 부르지 않으니 키가 없어도 그 서버에 실제로 이어 목록을 받는다(로그인은 키와 상관없다).
로그인해 쓰는 서버가 돌려준 값에서는 로그인한 계정을 가리키는 것 — 주인 · 마지막으로 고친 사람 같은 칸(ACCOUNT_KEYS)의 값, 주소에 붙은 사용자 번호(ACCOUNT_PARAMS) —
을 「(로그인한 계정)」으로 가린다. 그 칸에서 본 계정 값이 결과의 다른 자리에 또 나오면 거기서도 가린다. 모델에게 넘기는 값 · 기록하는 값 · call이 화면에 찍는 값이
모두 이 하나를 지나 같으므로, 기록으로 다시 보여도 요청 열쇠가 어긋나지 않고, 녹화한 사람의 계정이 기록 · 완성본에 남지 않는다. 자료 속 주소(메일 받는 사람 ·
표 · 메모의 글)는 계정을 가리키는 칸이 아니라 그대로 둔다.

돌릴 때(tools · agent · ask …): 설정에 적힌 서버에 차례로 연결해 도구 목록을 받는다. 닿지 못한 서버(띄우지 못함 · 주소에 닿지 못함 · 약속대로 답하지 않음)는
그 까닭을 터미널 · 실행 기록 · 결과 화면에 남기고, 그 서버의 도구 없이 돈다 — 모델에게도 그 서버에 닿지 못해 그 도구가 이번에 없다고 알린다(지어내지 않게).
    --without-server <서버 이름>      설정은 그대로 두고, 이번 실행에서만 그 서버를 띄우거나 연결하지 않는다(거듭 쓸 수 있다)

명령(에이전트를 서버에 연결하기 전에 사람이 직접 해 본다):
    python run.py server-tools <서버>             그 서버가 내놓는 도구 목록을 그대로 띄운다(이름 · 설명 · 넣을 값 · 서버가 붙인 표시). output/server_tools/에도 쓴다
    python run.py call <서버> <도구> [이름=값 …]   그 서버의 도구 하나를 넣은 값으로 직접 불러 돌려준 것을 띄운다(모델은 부르지 않는다)
    <서버>는 설정에 적힌 서버 이름, 서버 파일(…py — stdio로 띄운다), 또는 주소(http://…) 가운데 하나다. 값은 JSON으로 읽히면 그 값(숫자 · true …), 아니면 글이다.
    목록을 받는 칸(그 도구의 넣을 값 꼴이 array)에 값 하나를 주면 그 하나만 든 목록으로 넘긴다(page_ids=<id> → ["<id>"]).
    이름=@<파일>      그 값을 랩 폴더 기준 파일에서 읽는다(JSON으로 읽히면 그 값, 아니면 글) — 목록 · 객체 값은 Windows 터미널이 따옴표를 바꿔 명령줄에 그대로 치기 어렵다.
                      @로 시작하는 글 자체를 넘기려면 JSON 글로 쓴다(이름='"@…"').
    @<파일>           (이름 없이) 넣을 값 전체를 그 파일의 JSON 객체({"이름": 값, …})에서 읽는다. _로 시작하는 이름은 사람이 읽는 메모라 넘기지 않는다.
                      이름=값과 함께 쓰면 이름=값이 그 칸을 덮는다.
"""
from pathlib import Path
import json
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

from app.utils import lab_agent as A

PROTOCOL = '2025-06-18'
SUPPORTED = ('2025-11-25', '2025-06-18', '2025-03-26')
CLIENT = {'name': 'lab-agent', 'title': '실습 에이전트', 'version': '6.0'}
START_TIMEOUT_S = 20         # 서버를 띄워 첫 답(initialize)을 기다리는 시간
CALL_TIMEOUT_S = 60          # 도구 한 번을 기다리는 시간
KEYS = ('command', 'args', 'url', 'enabled_tools', 'disabled_tools', 'auth')
NAME_RE = re.compile(r'[A-Za-z0-9_-]{1,64}')
SETTINGS_KEYS = ('mcp_servers',)
OUT = 'output/server_tools'

ACCOUNT = '(로그인한 계정)'
ACCOUNT_KEYS = frozenset({'owner', 'owners', 'owner_name', 'ownerName', 'owner_email', 'ownerEmail', 'last_modifying_user', 'last_modifying_user_name',
                          'last_modifying_user_email', 'lastModifyingUser', 'lastModifyingUserName', 'sharingUser', 'creator', 'created_by', 'createdBy'})
ACCOUNT_PARAMS = ('ouid', 'authuser')          # 구글 주소에 붙는 로그인 사용자 번호 · 계정 차례
ACCOUNT_PARAM = re.compile(r'([?&](?:' + '|'.join(ACCOUNT_PARAMS) + r')=)(?!\(로그인한 계정\))[^&#\s"\']+')
_ACCOUNT_SEEN = set()        # 이번 실행에서 계정 칸에서 본 값 — 다른 자리에 또 나오면 거기서도 가린다
_SERVERS = {}                # 이번 실행에서 연결한 서버 {이름: Server}
_STATE = []                  # 설정에 적힌 서버마다 (이름, 상태 글, 이었나)


class McpError(Exception):
    pass


class Server:
    """MCP 서버 하나와의 연결 — stdio(띄운 프로세스의 표준 입출력에 한 줄에 JSON 하나) 또는 Streamable HTTP(주소에 POST)."""

    def __init__(self, name, spec):
        self.name, self.spec, self.next_id = name, spec, 0
        self.proc, self.lines, self.err = None, None, []
        self.session, self.version, self.info, self.tools = None, None, {}, []
        self.token, self.recorded = None, False      # 로그인 토큰(auth 서버) · 녹화 때의 도구 목록으로만 세운 서버인가(recorded_server)

    # ── 연결하기 ──
    def connect(self):
        if 'url' in self.spec:
            self.url = self.spec['url']
        else:
            command = self.spec['command']
            exe = [sys.executable, '-X', 'utf8'] if command in ('python', 'python3', 'py') else [shutil.which(command) or command]
            try:
                self.proc = subprocess.Popen(exe + [str(x) for x in self.spec.get('args', [])], cwd=A.ROOT, stdin=subprocess.PIPE,
                                             stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            except OSError as exc:
                raise McpError(f'서버를 띄우지 못했습니다({" ".join([command] + self.spec.get("args", []))}): {exc}')
            self.lines = queue.Queue()
            threading.Thread(target=self._read_out, daemon=True).start()
            threading.Thread(target=self._read_err, daemon=True).start()
        result = self.request('initialize', {'protocolVersion': PROTOCOL, 'capabilities': {}, 'clientInfo': CLIENT}, START_TIMEOUT_S)
        self.version = result.get('protocolVersion')
        if self.version not in SUPPORTED:
            raise McpError(f'서버가 이 연결 코드가 모르는 판({self.version})으로 답했습니다 — 아는 판: {", ".join(SUPPORTED)}')
        self.info = result.get('serverInfo') or {}
        self.notify('notifications/initialized')
        tools, cursor = [], None
        while True:
            page = self.request('tools/list', {'cursor': cursor} if cursor else {}, START_TIMEOUT_S)
            tools += page.get('tools') or []
            cursor = page.get('nextCursor')
            if not cursor:
                break
        self.tools = tools
        return self

    def _read_out(self):
        for raw in self.proc.stdout:
            self.lines.put(raw)
        self.lines.put(None)

    def _read_err(self):
        for raw in self.proc.stderr:
            self.err.append(raw.decode('utf-8', 'replace').rstrip())
            del self.err[:-40]

    def why_dead(self):
        tail = ' / '.join(x for x in self.err[-6:] if x.strip())
        return (f'서버 프로세스가 끝났습니다(끝 코드 {self.proc.poll()})' if self.proc and self.proc.poll() is not None else '서버가 답하지 않았습니다') \
            + (f' — 서버가 남긴 글: {tail}' if tail else '')

    # ── 주고받기(JSON-RPC 2.0) ──
    def request(self, method, params, timeout):
        self.next_id += 1
        message = {'jsonrpc': '2.0', 'id': self.next_id, 'method': method, 'params': params}
        reply = self._http(message, timeout) if self.proc is None else self._stdio(message, timeout)
        if 'error' in reply:
            e = reply['error']
            raise McpError(f'서버가 {method}에 오류로 답했습니다({e.get("code")}): {e.get("message")}')
        return reply.get('result') or {}

    def notify(self, method, params=None):
        message = {'jsonrpc': '2.0', 'method': method} | ({'params': params} if params else {})
        if self.proc is None:
            self._http(message, START_TIMEOUT_S, expect_reply=False)
        else:
            self._write(message)

    def _write(self, message):
        try:
            self.proc.stdin.write((json.dumps(message, ensure_ascii=False) + '\n').encode('utf-8'))
            self.proc.stdin.flush()
        except OSError:
            raise McpError(self.why_dead())

    def _stdio(self, message, timeout):
        self._write(message)
        end = time.monotonic() + timeout
        while True:
            left = end - time.monotonic()
            if left <= 0:
                raise McpError(f'{timeout}초 안에 답이 오지 않았습니다 — {self.why_dead()}')
            try:
                raw = self.lines.get(timeout=left)
            except queue.Empty:
                continue
            if raw is None:
                raise McpError(self.why_dead())
            try:
                reply = json.loads(raw.decode('utf-8'))
            except ValueError:
                raise McpError(f'서버가 약속(한 줄에 JSON 하나)과 다른 글을 표준 출력에 썼습니다: 「{raw.decode("utf-8", "replace").strip()[:200]}」 '
                               '— 서버 코드의 print는 표준 오류(stderr)로 보냅니다')
            if reply.get('id') == message['id']:
                return reply
            if 'method' in reply and 'id' in reply:          # 서버가 먼저 보낸 요청 — ping에는 빈 결과로 곧바로 답하고(MCP 명세), 나머지는 받지 않는다고 답한다
                if reply['method'] == 'ping':
                    self._write({'jsonrpc': '2.0', 'id': reply['id'], 'result': {}})
                else:
                    self._write({'jsonrpc': '2.0', 'id': reply['id'], 'error': {'code': -32601, 'message': 'client does not support this request'}})

    def _http(self, message, timeout, expect_reply=True):
        service = self.spec.get('auth')
        for attempt in (1, 2):                       # 로그인 서버가 401로 답하면 토큰을 한 번 새로 받아 다시 보낸다
            headers = {'Content-Type': 'application/json', 'Accept': 'application/json, text/event-stream'}
            if self.version:
                headers['MCP-Protocol-Version'] = self.version
            if self.session:
                headers['Mcp-Session-Id'] = self.session
            if service:
                if self.token is None or attempt == 2:
                    self.token = login_token(service, refresh=attempt == 2)
                headers['Authorization'] = 'Bearer ' + self.token
            request = urllib.request.Request(self.url, data=json.dumps(message, ensure_ascii=False).encode('utf-8'), headers=headers, method='POST')
            try:
                with A.open_url(request, timeout=timeout) as response:      # 이 PC의 서버는 프록시를 거치지 않는다(lab_agent.open_url)
                    self.session = response.headers.get('Mcp-Session-Id') or self.session
                    kind = (response.headers.get('Content-Type') or '').split(';')[0].strip()
                    body = response.read()
                    status = response.status
                break
            except urllib.error.HTTPError as exc:
                if exc.code == 401 and service and attempt == 1:
                    continue
                if exc.code == 401 and service:
                    raise McpError(f'{service_title(service)} 로그인을 서버가 받지 않았습니다(401) — python run.py login {service} 명령으로 다시 로그인한 뒤 같은 명령을 다시 실행합니다')
                said = exc.read()[:300].decode('utf-8', 'replace')
                if exc.code == 403 and service and 'scope' in said.lower():      # 로그인 범위에 이 서버가 드는 범위가 없다(구글 — insufficient scopes)
                    from app.utils import oauth
                    where = (getattr(oauth, 'SERVICES', {}).get(service) or {}).get('scopes_file')
                    raise McpError(f'{service_title(service)} 로그인 범위에 이 서버의 범위가 없습니다(서버가 403으로 받지 않음) — '
                                   + (f'{where}에 그 범위가 적혀 있는지 보고(적혀 있으면 동의 화면에서 그 줄을 고르지 않은 것입니다) ' if where else '')
                                   + f'python run.py login {service} 명령으로 다시 로그인합니다')
                raise McpError(f'서버가 {exc.code}로 답했습니다: {said[:200]}')
            except (urllib.error.URLError, OSError) as exc:
                reason = getattr(exc, 'reason', exc)
                if isinstance(reason, ConnectionRefusedError):
                    raise McpError(f'{self.url}에서 기다리는 서버가 없습니다 — 그 서버를 띄운 터미널이 켜져 있는지 봅니다')
                if isinstance(reason, TimeoutError):
                    raise McpError(f'{self.url}의 답이 {timeout}초 안에 오지 않았습니다 — 그 서버를 띄운 터미널에 오류가 없는지 봅니다')
                raise McpError(f'{self.url}에 닿지 못했습니다({type(reason).__name__}) — 주소와 그 서버가 켜져 있는지 봅니다')
        if not expect_reply:
            return None
        if status == 202 or not body:
            raise McpError(f'서버가 {message["method"]}에 답을 보내지 않았습니다(응답 {status})')
        if kind == 'text/event-stream':
            for event in body.decode('utf-8').split('\n\n'):
                data = '\n'.join(x[5:].lstrip() for x in event.split('\n') if x.startswith('data:'))
                if data:
                    reply = json.loads(data)
                    if reply.get('id') == message['id']:
                        return reply
            raise McpError(f'서버의 이벤트 흐름에 {message["method"]}의 답이 없습니다')
        try:
            return json.loads(body)
        except ValueError:
            raise McpError(f'서버가 JSON이 아닌 답을 보냈습니다: 「{body[:200].decode("utf-8", "replace")}」')

    def call(self, tool, arguments):
        if self.recorded:                            # 녹화 때의 도구 목록으로만 세운 서버 — 그 도구의 결과는 lab_agent가 도구 결과 기록에서 꺼낸다
            raise McpError(f'{self.name} 서버는 녹화 때의 기록으로만 다시 보이는 중이라 부르지 않습니다')
        result = self.request('tools/call', {'name': tool, 'arguments': arguments}, CALL_TIMEOUT_S)
        value = plain(result)
        return account_hidden(value) if self.spec.get('auth') else value

    def close(self):
        if self.proc is not None:
            try:
                self.proc.stdin.close()
                self.proc.wait(timeout=5)
            except (OSError, subprocess.TimeoutExpired):
                self.proc.kill()
                self.proc.wait()
            self.proc = None


def login_token(service, refresh=False):
    """로그인한 계정의 토큰 — 로그인 코드 app/utils/oauth.py의 token(서비스, refresh)에서 받는다(refresh=True는 401 뒤 새로 받기). 아직 로그인하지 않았으면 멈춘다.
    토큰은 요청 머리에만 싣고 화면 · 터미널 · 기록에 쓰지 않는다."""
    try:
        from app.utils import oauth
    except ModuleNotFoundError as exc:
        if exc.name != 'app.utils.oauth':
            raise
        raise A.Stop(f'로그인해 쓰는 서버(auth: {service})는 로그인 코드 app/utils/oauth.py가 있어야 연결합니다 — 받은 ZIP의 파일을 지우지 않습니다.')
    value = oauth.token(service, refresh=refresh)
    if not value:
        title = service_title(service)
        raise A.Stop(f'{title}에 아직 로그인하지 않았습니다 — 먼저 python run.py login {service} 명령으로 로그인한 뒤 같은 명령을 다시 실행합니다.')
    return value


def service_conf(service):
    """로그인 코드가 아는 그 서비스의 표(app/utils/oauth.py SERVICES) — 로그인을 쓰지 않는 서버(service가 없음)나 로그인 코드가 없는 랩이면 빈 표."""
    if not service:
        return {}
    try:
        from app.utils import oauth
    except ImportError:
        return {}
    return getattr(oauth, 'SERVICES', {}).get(service) or {}


def service_title(service):
    """로그인 코드가 아는 서비스의 이름(노션 · 구글) — 모르면 서비스 이름 그대로."""
    return service_conf(service).get('title') or service


def recorded_server(name, spec):
    """키 없이 다시 보일 때의 로그인 서버 — 그 서버에 닿지 않고 녹화 때의 도구 목록(output/server_tools/<서버>.json)으로 세운다. 기록이 없으면 None."""
    p = A.ROOT / OUT / f'{A.safe(name)}.json'
    if not p.is_file():
        return None
    try:
        data = json.loads(p.read_text(encoding='utf-8'))
        tools = data['tools']
        assert isinstance(tools, list)
    except (ValueError, KeyError, TypeError, AssertionError):
        raise A.Stop(f'{OUT}/{p.name}을 알아볼 수 없습니다 — 파일이 깨졌으면 지우고 키를 넣어 다시 돌립니다.')
    server = Server(name, spec)
    server.info, server.version, server.tools, server.recorded = data.get('server') or {}, data.get('protocolVersion'), tools, True
    return server


def keep_server_tools(server):
    """그 서버가 내놓은 도구 목록을 output/server_tools/<서버>.json에 쓴다(server-tools 명령과 같은 꼴) — 로그인 서버는 키 없이 다시 보일 때 이것을 쓴다."""
    out = A.ROOT / OUT / (A.safe(server.name) + '.json')
    A.write_json(out, {'server': server.info, 'protocolVersion': server.version, 'tools': server.tools})
    return out


def account_hidden(value):
    """로그인해 쓰는 서버가 돌려준 값 → 로그인한 계정을 가리키는 것을 가린 값(머리 설명). 계정 칸의 값을 먼저 모두 모은 뒤, 그 칸은 통째로 · 다른 자리는 그 값만 가린다."""
    def collect(v, inside=False):
        if isinstance(v, dict):
            for k, x in v.items():
                collect(x, inside or k in ACCOUNT_KEYS)
        elif isinstance(v, list):
            for x in v:
                collect(x, inside)
        elif inside and isinstance(v, str) and len(v.strip()) >= 3:
            _ACCOUNT_SEEN.add(v.strip())

    def text(s):
        s = ACCOUNT_PARAM.sub(lambda m: m.group(1) + ACCOUNT, s)       # 주소의 사용자 번호 · 계정을 먼저 — 그다음 본 값을 가리면 가린 말을 다시 가리지 않는다
        for seen in sorted(_ACCOUNT_SEEN, key=len, reverse=True):
            s = s.replace(seen, ACCOUNT)
        return s

    def walk(v):
        if isinstance(v, dict):
            return {k: (ACCOUNT if k in ACCOUNT_KEYS and v[k] not in (None, '', [], {}) else walk(x)) for k, x in v.items()}
        if isinstance(v, list):
            return [walk(x) for x in v]
        return text(v) if isinstance(v, str) else v

    collect(value)
    return walk(value)


def plain(result):
    """tools/call의 결과 → 모델에게 넘길 값. 구조화된 값(structuredContent)이 있으면 그것, 없으면 글(JSON 글이면 푼 값). 서버가 오류로 표시한 결과(isError)는
    {"error": 글} 꼴로 — 모델이 실패를 결과로 읽는다."""
    texts = [c.get('text', '') for c in result.get('content') or [] if c.get('type') == 'text']
    if result.get('isError'):
        if isinstance(result.get('structuredContent'), dict) and 'error' in result['structuredContent']:
            return result['structuredContent']          # 서버가 까닭과 함께 준 값(있는 설비 같은)은 그대로
        try:
            value = json.loads('\n'.join(texts))
            if isinstance(value, dict) and 'error' in value:
                return value
        except ValueError:
            pass
        return {'error': '\n'.join(texts) or '서버가 오류로 표시한 결과(글 없음)'}
    if isinstance(result.get('structuredContent'), (dict, list)):
        return result['structuredContent']
    text = '\n'.join(texts)
    try:
        value = json.loads(text)
        return value if isinstance(value, (dict, list)) else text
    except ValueError:
        return text if texts else result


def label(name, server):
    title = (server.info or {}).get('title') if server else None
    return f'{title}({name})' if title else f'{name} 서버'


def schema(tool):
    """서버의 넣을 값 꼴(inputSchema) → 모델에게 보내는 도구 설명의 parameters. 에이전트 실행 코드의 넣을 값 검사가 읽는 properties · required를 갖춘다."""
    s = dict(tool.get('inputSchema') or {})
    s.setdefault('type', 'object')
    s['properties'] = s.get('properties') or {}
    s['required'] = s.get('required') or []
    return s


def configured(settings=None):
    """에이전트 설정의 mcp_servers — {이름: 설정}. 꼴이 틀리면 그 자리를 대며 멈춘다."""
    servers = (settings if settings is not None else A.read_settings()).get('mcp_servers') or {}
    where = A.FILES['settings']
    if not isinstance(servers, dict):
        raise A.Stop(f'{where}의 mcp_servers는 {{"서버 이름": {{…}}}} 꼴이어야 합니다.')
    for name, spec in servers.items():
        if not NAME_RE.fullmatch(name):
            raise A.Stop(f'{where} mcp_servers의 서버 이름 「{name}」 — 영문 · 숫자 · 하이픈 · 밑줄로 짓습니다.')
        if not isinstance(spec, dict) or ('command' in spec) == ('url' in spec):
            raise A.Stop(f'{where} mcp_servers.{name} — command(에이전트가 띄우는 서버)나 url(주소로 찾아가는 서버) 가운데 하나만 적습니다.')
        unknown = [k for k in spec if k not in KEYS and not k.startswith('_')]
        if unknown:
            raise A.Stop(f'{where} mcp_servers.{name}의 {", ".join(unknown)} — 읽지 않는 이름입니다(읽는 이름: {" · ".join(KEYS)}).')
        if 'auth' in spec and not ('url' in spec and isinstance(spec['auth'], str) and spec['auth'].strip()):
            raise A.Stop(f'{where} mcp_servers.{name}.auth — 주소로 연결하는 서버(url)에만, 로그인할 서비스 이름 글 하나로 적습니다(예: "auth": "notion").')
        for key in ('args', 'enabled_tools', 'disabled_tools'):
            if key in spec and not (isinstance(spec[key], list) and all(isinstance(x, str) for x in spec[key])):
                raise A.Stop(f'{where} mcp_servers.{name}.{key}는 글의 목록(["…", "…"])이어야 합니다.')
    return servers


# ───────────── 확장 자리(lab_agent 머리 설명 「확장」) ─────────────
def add_arguments(parser):
    parser.add_argument('--without-server', action='append', default=[], metavar='서버', help='설정에 적힌 그 서버를 이번 실행에서 띄우거나 연결하지 않는다')


def start(args, agent):
    _SERVERS.clear()
    _STATE.clear()
    servers = configured()
    off = list(getattr(args, 'without_server', []) or [])
    unknown = [x for x in off if x not in servers]
    if unknown:
        raise A.Stop(f'--without-server {", ".join(unknown)}: 이 에이전트 설정({A.FILES["settings"]})에 없는 서버입니다. 있는 서버: {", ".join(servers) or "없음"}.')
    keyless = (any(spec.get('auth') for spec in servers.values()) and not A.settings_env()['LLM_API_KEY']
               and getattr(args, 'command', None) != 'tools')      # 도구 목록만 보는 tools는 LLM을 부르지 않는다 — 키가 없어도 서버에 실제로 연결한다(머리 설명)
    try:
        for name, spec in servers.items():
            if name in off:
                _STATE.append((name, f'{name} 서버 — 이번 실행에서 띄우지 않음(--without-server). 이 서버의 도구는 이번 목록에 없다.', False))
                continue
            if spec.get('auth') and keyless:         # 키 없이 다시 보일 때의 로그인 서버 — 닿지 않고 녹화 때의 도구 목록으로(머리 설명)
                server = recorded_server(name, spec)
                if server is None:
                    _STATE.append((name, f'{name} 서버 — 키 없이 다시 보이는데 녹화 때 이 서버의 도구 목록 기록({OUT}/{name}.json)이 없다. 이 서버의 도구는 이번 목록에 없다.', False))
                    continue
                check_lists(name, server)
                _SERVERS[name] = server
                _STATE.append((name, f'{label(name, server)} — 녹화 때의 도구 목록으로 다시 보임, 도구 {len(kept_tools(name, server))}개(이 서버에는 닿지 않고, 도구 결과도 녹화 때의 것)', True))
                continue
            server = Server(name, spec)
            try:
                server.connect()
            except McpError as exc:
                server.close()
                _STATE.append((name, f'{name} 서버에 닿지 못함 — {exc}. 이 서버의 도구는 이번 목록에 없다.', False))
                continue
            _SERVERS[name] = server
            check_lists(name, server)
            if spec.get('auth'):
                keep_server_tools(server)
            kept, offered = len(kept_tools(name, server)), len(server.tools)
            _STATE.append((name, f'{label(name, server)} — 연결됨, 도구 {kept}개' + (f'(서버가 내놓은 {offered}개 가운데 허용 목록의 것만)' if kept != offered else ''), True))
    except A.Stop:                                   # 로그인하지 않은 서버에서 멈출 때 — 앞서 띄운 서버를 끄고 멈춘다
        finish()
        raise
    for _, text, ok in _STATE:                       # 연결한 서버는 여기서, 닿지 못한 서버는 이 코드가 notes()로 알린다
        if ok:
            A.say(text)


def check_lists(name, server):
    """허용 목록 · 뺄 목록에 서버가 내놓지 않는 이름이 있으면 그 설정 파일:줄을 대며 멈춘다(머리 설명)."""
    offered = [t['name'] for t in server.tools]
    where = A.FILES['settings']
    for key in ('enabled_tools', 'disabled_tools'):
        unknown = [n for n in server.spec.get(key, []) if n not in offered]
        if unknown:
            lines = (A.ROOT / where).read_text(encoding='utf-8-sig').split('\n') if (A.ROOT / where).is_file() else []
            at = next((i for i, x in enumerate(lines, 1) if f'"{unknown[0]}"' in x), None)
            raise A.Stop(f'{where}{f":{at}" if at else ""} — mcp_servers.{name}.{key}의 {", ".join(f"「{n}」" for n in unknown)}{A.josa(unknown[-1], "은는")} '
                         f'{label(name, server)}가 내놓지 않는 도구입니다(이름이 틀렸을 수 있습니다). 이 서버의 도구: {", ".join(offered) or "없음"} — '
                         f'python run.py server-tools {name}로 이름을 봅니다.')


def kept_tools(name, server):
    """서버의 도구 가운데 에이전트 목록에 넣을 것 — 허용 목록(enabled_tools)이 있으면 그 안의 것만, 뺄 목록(disabled_tools)은 뺀다."""
    spec = server.spec
    keep = [t for t in server.tools if 'enabled_tools' not in spec or t['name'] in spec['enabled_tools']]
    return [t for t in keep if t['name'] not in spec.get('disabled_tools', [])]


def tools():
    out = []
    for name, server in _SERVERS.items():
        for t in kept_tools(name, server):
            def call(_server=server, _tool=t['name'], **arguments):
                try:
                    return _server.call(_tool, arguments)
                except McpError as exc:
                    raise RuntimeError(str(exc))
            spec = {'type': 'function', 'function': {'name': t['name'], 'description': t.get('description') or '', 'parameters': schema(t)}}
            out.append((call, spec, label(name, server)))
    return out


def recorded_tools():
    """로그인해 쓰는 서버(auth)의 도구 — 키가 있으면 결과를 기록해 두고, 키 없이 다시 보일 때는 그 기록을 쓴다(머리 설명)."""
    return {t['name'] for name, server in _SERVERS.items() if server.spec.get('auth') for t in kept_tools(name, server)}


def instructions():
    gone = [text for _, text, ok in _STATE if not ok]
    if not gone:
        return ''
    return '## 이번 실행에서 쓸 수 없는 서버\n' + '\n'.join(f'- {x}' for x in gone)


def notes():
    """실행 기록 · 결과 화면에 남길 알림 — 띄우지 않았거나 닿지 못한 서버(연결한 서버는 start가 터미널에 이미 알렸다)."""
    return [text for _, text, ok in _STATE if not ok]


def finish():
    for server in _SERVERS.values():
        server.close()
    _SERVERS.clear()


# ───────────── 명령: server-tools · call ─────────────
def target(text):
    """<서버> 글 → Server(아직 연결하기 전). 설정의 서버 이름 · 서버 파일(.py) · 주소."""
    if text.startswith(('http://', 'https://')):
        return Server(text, {'url': text})
    if text.endswith('.py'):
        if not (A.ROOT / text).is_file():
            raise A.Stop(f'{text}: 서버 파일이 없습니다(랩 폴더 기준 자리로 씁니다).')
        return Server(Path(text).stem, {'command': 'python', 'args': [text]})
    servers = configured()
    if text not in servers:
        raise A.Stop(f'「{text}」: 설정({A.FILES["settings"]})에 없는 서버입니다. 설정의 서버 이름, 서버 파일(…py), 주소(http://…) 가운데 하나를 줍니다.')
    return Server(text, servers[text])


def command_server_tools(args):
    if len(args.targets) != 1:
        raise A.Stop('server-tools에는 서버 하나를 줍니다(예: python run.py server-tools http://127.0.0.1:8765/mcp).')
    server = target(args.targets[0])
    if service_conf(server.spec.get('auth')).get('open_tools'):      # 로그인 없이도 목록을 내주는 서버 — 목록을 보고 범위와 도구를 고른 다음 로그인할 수 있게
        server.spec = {k: v for k, v in server.spec.items() if k != 'auth'}
    try:
        server.connect()
    except McpError as exc:
        raise A.Stop(f'{args.targets[0]}에 연결하지 못했습니다 — {exc}')
    finally:
        server.close()
    info = server.info or {}
    A.say(f'{info.get("title") or info.get("name") or server.name} — 이 서버가 내놓는 도구 {len(server.tools)}개(서버가 적어 보낸 그대로):')
    for t in server.tools:
        hints = t.get('annotations') or {}
        A.say(f'\n■ {t["name"]}' + (f' — {t["title"]}' if t.get('title') else ''))
        A.say('  설명: ' + ' '.join((t.get('description') or '(없음)').split()))
        props, need = schema(t)['properties'], schema(t)['required']
        for arg, s in props.items():
            kind = s.get('type', '?')
            kind = (' · '.join(k for k in kind if k != 'null') + (', 비워도 됨' if 'null' in kind else '')) if isinstance(kind, list) else kind
            A.say(f'  넣을 값 {arg}({kind}{", 꼭" if arg in need else ""}): {s.get("description", "")}')
        A.say('  서버가 붙인 표시: ' + (', '.join(f'{k}={json.dumps(v, ensure_ascii=False)}' for k, v in hints.items()) or '없음'))
    if len(server.tools) > 20:      # 긴 목록(노션 65개 · 1,400줄)은 맨 위 줄이 터미널에서 밀려 사라진다 — VS Code 터미널은 1,000줄만 남긴다
        A.say(f'\n도구 {len(server.tools)}개를 다 띄웠습니다.')
    A.say(f'\n같은 목록: {A.rel(keep_server_tools(server))}')
    return 0


def value_of(text):
    """call의 값 — @<파일>이면 그 파일(랩 폴더 기준)의 글을, 아니면 받은 글을 JSON으로 읽어 보고 안 읽히면 글 그대로(머리 설명)."""
    if text.startswith('@'):
        p = (A.ROOT / text[1:]).resolve()
        if not p.is_relative_to(A.ROOT.resolve()):
            raise A.Stop(f'{text}: 값 파일은 랩 폴더 안의 파일이어야 합니다.')
        if not p.is_file():
            raise A.Stop(f'{text}: 값 파일 {text[1:]}이 없습니다(랩 폴더 기준 자리로 씁니다 — 예: 이름=@data/값.json).')
        text = p.read_text(encoding='utf-8-sig').strip()
    try:
        return json.loads(text)
    except ValueError:
        return text


def command_call(args):
    if len(args.targets) < 2:
        names = list(configured())
        raise A.Stop('call에는 서버와 도구 이름, 넣을 값을 줍니다(예: python run.py call <서버> <도구> 이름=값'
                     + (f' — 이 에이전트 설정의 서버: {", ".join(names)}' if names else '') + ').')
    server_text, tool, *pairs = args.targets
    arguments = {}
    for pair in [x for x in pairs if x.startswith('@') and '=' not in x]:      # 넣을 값 전체를 파일에서 — 이름=값이 그 뒤에 덮는다(머리 설명)
        whole = value_of(pair)
        if not isinstance(whole, dict):
            raise A.Stop(f'{pair}: 넣을 값 전체를 읽는 파일은 JSON 객체({{"이름": 값, …}})여야 합니다.')
        arguments |= {k: v for k, v in whole.items() if not str(k).startswith('_')}
    for pair in [x for x in pairs if not (x.startswith('@') and '=' not in x)]:
        if '=' not in pair:
            raise A.Stop(f'「{pair}」: 넣을 값은 이름=값(또는 값 전체를 파일에서 읽는 @파일) 꼴로 씁니다.')
        key, value = pair.split('=', 1)
        arguments[key] = value_of(value)
    server = target(server_text)
    try:
        server.connect()
        names = [t['name'] for t in server.tools]
        if tool not in names:
            raise A.Stop(f'{tool}: 이 서버에 없는 도구입니다. 있는 도구: {", ".join(names) or "없음"}.')
        props = (next(t for t in server.tools if t['name'] == tool).get('inputSchema') or {}).get('properties') or {}
        for key in [k for k, v in arguments.items() if (props.get(k) or {}).get('type') == 'array' and not isinstance(v, list)]:
            arguments[key] = [arguments[key]]        # 목록을 받는 칸에 값 하나 — 그 하나만 든 목록으로(머리 설명)
        A.say(f'{label(server.name, server)}의 {tool}{A.josa(tool, "을를")} 부릅니다 — 넣은 값 {json.dumps(arguments, ensure_ascii=False)}')
        try:
            result = server.call(tool, arguments)
        except McpError as exc:
            raise A.Stop(f'부르지 못했습니다 — {exc}')
    except McpError as exc:
        raise A.Stop(f'{server_text}에 연결하지 못했습니다 — {exc}')
    finally:
        server.close()
    A.say('돌려준 것:')
    A.say(result if isinstance(result, str) else readable(result))
    return 0


def readable(result):
    """call이 터미널에 띄울 글 — JSON 꼴 그대로 두되, 값이 두셋뿐인 작은 객체(줄 번호와 글 같은)는 한 줄에, 여러 줄인 글(기록 원문 같은)은 \\n 대신 실제로
    줄을 바꿔 보인다(에이전트가 받는 값은 그대로다)."""
    text = json.dumps(result, ensure_ascii=False, indent=2)
    text = re.sub(r'\{\n\s+("[^"\n]+": [^\[{\n]+?)(?:,\n\s+("[^"\n]+": [^\[{\n]+?))?(?:,\n\s+("[^"\n]+": [^\[{\n]+?))?\n\s+\}',
                  lambda m: '{' + ', '.join(g for g in m.groups() if g) + '}', text)
    out = []
    for line in text.split('\n'):
        pad = ' ' * (len(line) - len(line.lstrip()) + 4)
        out.append(re.sub(r'(?<!\\)\\n', '\n' + pad, line))
    return '\n'.join(out)


COMMANDS = {'server-tools': ('그 서버가 내놓는 도구 목록을 그대로 띄운다', command_server_tools, 'args'),
            'call': ('그 서버의 도구 하나를 넣은 값으로 직접 부른다', command_call, 'args')}
