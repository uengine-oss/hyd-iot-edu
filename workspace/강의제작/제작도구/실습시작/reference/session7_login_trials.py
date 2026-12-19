"""7회차 로그인 도우미(실습시작/lab_oauth.py → 랩 app/utils/oauth.py)의 강사 참조 시험. 학생 ZIP 밖이다.

    (가) 가짜 시험 — 계정 · 돈이 들지 않고 사람 손도 필요 없다(이 PC에서 약 10분 — 파이썬 하나 띄우는 데 2초 가까이 걸린다):
    PYTHONUTF8=1 .venv314/Scripts/python.exe workspace/강의제작/제작도구/실습시작/reference/session7_login_trials.py --out <새 폴더>

    (나) 실제 노션 — 사람이 브라우저에서 「허용」을 눌러야 한다(작업자가 대신 돌리지 않는다):
    PYTHONUTF8=1 .venv314/Scripts/python.exe workspace/강의제작/제작도구/실습시작/reference/session7_login_trials.py --real --out <새 폴더> --home <토큰 둘 폴더> [--query 학습] [--relogin] [--then-logout]

시험용 랩 폴더(<out>/lab)는 공용 배관을 고치지 않고 그대로 베낀다 — app/utils/lab_agent.py(lab_agent.py) · app/utils/mcp_client.py(lab_mcp.py) ·
app/utils/oauth.py(lab_oauth.py). run.py만 이 시험의 것이고 lab_agent.main(extensions=[mcp_client, oauth])로 붙인다. MCP 호출은 lab_mcp의 명령(server-tools ·
call)이 한다 — agent.json mcp_servers.<서버>.auth로 oauth.token(서비스)을 받아 요청마다 Authorization: Bearer로 싣고, 401이면 token(서비스, refresh=True)로
한 번 되살린다. 로그인 · 로그아웃은 서버 설정이 없는 에이전트(--agent bare)로 부른다 — 까닭은 아래 「알린 공용 배관 일」.

(가) 같은 파일 안의 가짜 인증 서버 + 가짜 MCP 서버(토큰이 없으면 401 + WWW-Authenticate) 둘을 127.0.0.1에 띄우고, 브라우저 대신 허가 주소를 바로 따라가는
함수(oauth.OPEN_BROWSER)를 run.py가 넣는다. 학생 조건(cp949 · UTF-8 모드 끔)으로 명령을 차례로 돌린다:
  로그인 전 목록 · 로그인 없이 부르기 → login(찾기 · 등록 · 허가 · 토큰) → server-tools · call(Bearer) → 서버가 토큰을 물림(401) → refresh=True로 한 번 되살림
  (회전) → 끝날 때가 되면 미리 새로 받기(회전 두 번째) → 두 실행이 함께 새로 받기(잠금) → 넉넉하면 새로 받지 않음 → logout(허가 끊기) → 다시 login(등록을
  다시 하지 않음) → 서버가 허가를 끊음(invalid_grant → 둔 토큰 지움 · None) → state · iss가 틀린 응답 · 허용하지 않음 · 제한 시간 · PKCE를 받지 않는 서버 ·
  포트가 막힘 → 미리 받은 클라이언트(.env · 비밀 · 401에 안내 주소가 없는 서버) 로그인 · 부르기 · 되살리기 · 로그아웃.
  모든 출력 · 랩 폴더(output/server_tools 포함) · 토큰 자리에 가짜 서버가 내준 토큰 · 코드 · code_verifier · 비밀이 한 글자도 없는지 본다.
  그다음 일부러 결함을 넣은 사본(MUTANTS)으로 같은 차례를 돌려 노린 시험이 실패하는지(잡히는지) 본다.
  알린 공용 배관 일(known): auth 서버를 둔 에이전트 설정에서 LLM 키가 있으면 `python run.py login <서비스>`가 lab_mcp.start에 막히는지 — 통과 · 실패에 넣지 않고 따로 적는다.
  결과: <out>/결과.json(종료 코드 0 = 정상 판이 모두 통과하고 결함 사본이 모두 잡힘).

(나) 같은 꼴의 랩 폴더(agent.json에 노션 서버 한 줄 {"url": "https://mcp.notion.com/mcp", "auth": "notion"})를 짓고, --home을 토큰 자리로 써서
login notion을 돌린다(브라우저가 뜨고 사람이 허용을 누를 때까지 기다린다. 이미 로그인돼 있으면 건너뛴다 — 다시 하려면 --relogin). 이어 server-tools notion
(이름 · 제목 · 설명 · 넣을 값 · annotations — 랩 output/server_tools/notion.json을 <out>/notion_tools.json · notion_tools.md로) → call notion-search 한 번 →
call notion-create-pages(부모 없이 — 내 개인 페이지) → 그 페이지를 call notion-delete-pages로 휴지통에 → 결과 파일에 토큰 글이 없는지(leak-scan) →
--then-logout이면 logout notion까지 해 허가 끊기를 잰다. 단계마다 명령 · 종료 코드 · 출력을 <out>/real_result.json에 남긴다.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import argparse
import base64
import hashlib
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.parse

HERE = Path(__file__).resolve().parent
START = HERE.parent                                            # 실습시작
OAUTH = START / 'lab_oauth.py'
PIPES = {'app/utils/lab_agent.py': START / 'lab_agent.py', 'app/utils/mcp_client.py': START / 'lab_mcp.py'}
# 학생 PC 조건 — 출력이 파이프이고 파이썬이 cp949로 쓴다(reference/session2_project_trials.py STUDENT와 같은 값)
STUDENT = {'PYTHONUTF8': '0', 'PYTHONIOENCODING': 'cp949', 'PYTHONWARNDEFAULTENCODING': '1', 'PYTHONDONTWRITEBYTECODE': '1'}
DOCS = {'MCP 명세 인증(2026-07-28)': 'https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization',
        '노션 MCP 클라이언트 만들기': 'https://developers.notion.com/guides/mcp/build-mcp-client'}
BARE = ('--agent', 'bare')                                     # 서버 설정이 없는 에이전트 — login · logout을 lab_mcp.start가 막지 않게(머리 설명)

# ───────────── 시험용 랩 run.py ─────────────
RUN_PY = r'''"""로그인 도우미 시험용 랩 — session7_login_trials.py가 짓는다(학생 랩이 아니다). 배관은 공용 파일 그대로다."""
import sys
for _stream in (sys.stdout, sys.stderr):
    _stream.reconfigure(encoding='utf-8')
import json
import os
import threading
import urllib.error
import urllib.request
from pathlib import Path

from app.utils import lab_agent as A, mcp_client, oauth

oauth.HOME = Path(os.environ['TRIAL_HOME'])
if os.environ.get('TRIAL_WAIT_S'):
    oauth.WAIT_S = float(os.environ['TRIAL_WAIT_S'])
if os.environ.get('TRIAL_FAKE'):              # (가) 가짜 서버 둘을 서비스 표에 더한다
    oauth.SERVICES['fake'] = {'title': '가짜 노트', 'url': os.environ['TRIAL_FAKE'] + '/mcp',
                              'ports': tuple(json.loads(os.environ['TRIAL_PORTS']))}
    oauth.SERVICES['fakepre'] = {'title': '가짜 미리 등록', 'url': os.environ['TRIAL_PRE'] + '/mcp',
                                 'client_id_env': 'FAKE_CLIENT_ID', 'client_secret_env': 'FAKE_CLIENT_SECRET', 'scopes': ['notes.read']}

    def follow(url):
        """브라우저 대신 — 허가 주소를 따라가 돌아올 주소(127.0.0.1 루프백)까지 간다. 사람이 「허용」을 누른 것과 같다."""
        if os.environ.get('TRIAL_BROWSER') == 'none':      # 브라우저를 닫아 버린 사람 — 아무 데도 가지 않는다
            return True
        def go():
            try:
                urllib.request.urlopen(url, timeout=10).read()
            except (urllib.error.URLError, OSError):
                pass                                        # 브라우저 화면의 오류 — 도우미가 결과로 알린다
        threading.Thread(target=go, daemon=True).start()
        return True
    oauth.OPEN_BROWSER = follow


def leak_scan(args):
    """(나) 둔 토큰 · 등록의 비밀 글이 준 폴더의 파일에 있는지 — 파일 이름만 알린다(값은 찍지 않는다)."""
    folder = Path(args.targets[1])
    record = oauth._load(args.targets[0], 'token') or {}
    client = oauth._load(args.targets[0], 'client') or {}
    values = [v for v in (record.get('access_token'), record.get('refresh_token'), client.get('client_secret')) if v]
    leaked = [str(p.relative_to(folder)) for p in folder.rglob('*') if p.is_file() and any(v in p.read_text(encoding='utf-8', errors='replace') for v in values)]
    A.say(f'토큰 글 검사: 값 {len(values)}개, 파일 {sum(1 for p in folder.rglob("*") if p.is_file())}개 — ' + ('없음' if not leaked else '있음: ' + ', '.join(leaked)))
    return 1 if leaked or not values else 0


sys.exit(A.main(more={'leak-scan': ('(시험) 둔 토큰 글이 폴더의 파일에 있는지', leak_scan, 'args')},
                extensions=[mcp_client, oauth], agents={'bare': 'app/features/bare'}))
'''


def build_lab(folder, oauth_text, servers):
    if folder.exists():
        shutil.rmtree(folder)
    (folder / 'app/features/bare').mkdir(parents=True)
    (folder / 'app/utils').mkdir(parents=True, exist_ok=True)
    for place, source in PIPES.items():
        (folder / place).write_bytes(source.read_bytes())
    (folder / 'app/utils/oauth.py').write_text(oauth_text, encoding='utf-8', newline='\n')
    (folder / 'run.py').write_text(RUN_PY, encoding='utf-8', newline='\n')
    (folder / 'app/features/agent.json').write_text(json.dumps({'max_turns': 3, 'mcp_servers': servers}, ensure_ascii=False, indent=2),
                                                    encoding='utf-8', newline='\n')
    (folder / 'app/features/bare/agent.json').write_text('{"max_turns": 1}\n', encoding='utf-8', newline='\n')


# ───────────── 가짜 인증 서버 + 가짜 MCP 서버 ─────────────
def b64s256(text):
    return base64.urlsafe_b64encode(hashlib.sha256(text.encode('ascii')).digest()).rstrip(b'=').decode('ascii')


class Fake(ThreadingHTTPServer):
    """한 주소에 인증 서버(메타데이터 · 등록 · 허가 · 토큰 · 끊기)와 MCP 서버(/mcp)를 함께 둔다. 노션처럼 엄하게 군다 — 등록한 돌아올 주소만,
    PKCE S256 · resource 필수, 리프레시 토큰은 쓸 때마다 바뀌고 물러난 것이 다시 오면 그 허가 전체를 끊는다."""
    daemon_threads = True

    def __init__(self, register=True, preset=None, hint=True, scope='notes'):
        super().__init__(('127.0.0.1', 0), FakeHandler)
        self.base = f'http://127.0.0.1:{self.server_address[1]}'
        self.mcp = self.base + '/mcp'
        self.register, self.preset, self.hint, self.scope = register, preset, hint, scope
        self.clients = {preset['id']: {'redirect_uris': None, 'secret': preset['secret']}} if preset else {}
        self.codes, self.grants, self.access = {}, {}, {}
        self.count, self.problems, self.issued = Counter(), [], set()
        self.mode, self.expires_in, self.refresh_delay = set(), 3600, 0.0
        self.lock = threading.Lock()
        threading.Thread(target=self.serve_forever, daemon=True).start()

    def issue(self, grant_id, first):
        at, rt = 'at-' + secrets.token_urlsafe(24), 'rt-' + secrets.token_urlsafe(24)
        grant = self.grants[grant_id]
        if grant.get('current'):
            grant['retired'].add(grant['current'])
        grant['current'] = rt
        self.access[at] = {'grant': grant_id, 'exp': time.time() + self.expires_in}
        self.issued |= {at, rt}
        out = {'access_token': at, 'token_type': 'Bearer', 'expires_in': self.expires_in, 'refresh_token': rt, 'scope': grant['scope']}
        return out | ({'workspace_name': '가짜 워크스페이스', 'workspace_id': 'ws-1', 'user_id': 'user-1'} if first else {})

    def expire_access(self):
        for value in self.access.values():
            value['exp'] = 0

    def revoke_all(self):
        for grant in self.grants.values():
            grant['revoked'] = True

    def live_grants(self):
        return [g for g in self.grants.values() if not g['revoked']]


class FakeHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, code, value=None, headers=None, raw=None):
        body = raw if raw is not None else (json.dumps(value, ensure_ascii=False).encode('utf-8') if value is not None else b'')
        self.send_response(code)
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        if value is not None:
            self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def form(self):
        raw = self.rfile.read(int(self.headers.get('Content-Length') or 0)).decode('ascii')
        pairs = urllib.parse.parse_qs(raw, keep_blank_values=True)
        return {k: v[0] for k, v in pairs.items()}

    def problem(self, text):
        self.server.problems.append(text)

    def do_GET(self):
        s = self.server
        path, _, query = self.path.partition('?')
        if 'Authorization' in self.headers:
            self.problem(f'토큰을 MCP 밖({path})에 보냄')
        if path == '/.well-known/oauth-protected-resource/mcp':
            s.count['prm'] += 1
            return self.send(200, {'resource': s.mcp, 'authorization_servers': [s.base], 'scopes_supported': [s.scope], 'bearer_methods_supported': ['header']})
        if path == '/.well-known/oauth-authorization-server':
            s.count['as_meta'] += 1
            meta = {'issuer': s.base, 'authorization_endpoint': s.base + '/authorize', 'token_endpoint': s.base + '/token',
                    'revocation_endpoint': s.base + '/revoke', 'response_types_supported': ['code'],
                    'grant_types_supported': ['authorization_code', 'refresh_token'],
                    'token_endpoint_auth_methods_supported': ['none', 'client_secret_post'],
                    'authorization_response_iss_parameter_supported': True}
            if 'no_s256' not in s.mode:
                meta['code_challenge_methods_supported'] = ['S256']
            if s.register:
                meta['registration_endpoint'] = s.base + '/register'
            return self.send(200, meta)
        if path == '/authorize':
            return self.authorize({k: v[0] for k, v in urllib.parse.parse_qs(query, keep_blank_values=True).items()})
        return self.send(404, {'error': 'not_found'})

    def authorize(self, q):
        s = self.server
        s.count['authorize'] += 1
        client = s.clients.get(q.get('client_id'))
        redirect = q.get('redirect_uri', '')
        if not client:
            self.problem('모르는 client_id')
            return self.send(400, raw='unknown client'.encode())
        if client['redirect_uris'] is not None and redirect not in client['redirect_uris']:
            self.problem(f'등록하지 않은 돌아올 주소: {redirect}')
            return self.send(400, raw='redirect_uri not registered'.encode())
        if not redirect.startswith('http://127.0.0.1:') or not redirect.endswith('/callback'):
            self.problem(f'루프백이 아닌 돌아올 주소: {redirect}')
            return self.send(400, raw='bad redirect'.encode())

        def back(**params):
            if 'error' not in params or 'deny_no_iss' not in s.mode:          # 구글은 거절 응답에 iss를 붙이지 않는다(2026-12-19 실측)
                params['iss'] = 'http://127.0.0.1:1' if 'bad_iss' in s.mode else s.base
            return self.send(302, headers={'Location': redirect + '?' + urllib.parse.urlencode(params)})
        state = q.get('state')
        if q.get('response_type') != 'code':
            return back(error='unsupported_response_type', state=state)
        if not q.get('code_challenge') or q.get('code_challenge_method') != 'S256':
            self.problem('허가 요청에 PKCE(S256)가 없음')
            return back(error='invalid_request', error_description='code_challenge with S256 is required', state=state)
        if q.get('resource') != s.mcp:
            self.problem(f'허가 요청의 resource가 다름: {q.get("resource")}')
            return back(error='invalid_target', state=state)
        if q.get('scope') != s.scope:
            self.problem(f'허가 요청의 범위가 다름: {q.get("scope")}')
            return back(error='invalid_scope', state=state)
        if 'deny' in s.mode or 'deny_no_iss' in s.mode:
            return back(error='access_denied', error_description='The user denied the request', state=state)
        code = 'code-' + secrets.token_urlsafe(24)
        s.issued.add(code)
        s.codes[code] = {'client_id': q['client_id'], 'redirect_uri': redirect, 'challenge': q['code_challenge'], 'scope': q.get('scope')}
        return back(code=code, state=('다른-' + state) if 'bad_state' in s.mode else state)

    def do_POST(self):
        s = self.server
        path = self.path.partition('?')[0]
        if '?' in self.path and 'token' in self.path.partition('?')[2]:
            self.problem('토큰이 주소(쿼리)에 실림')
        if path == '/mcp':
            return self.mcp()
        if 'Authorization' in self.headers:
            self.problem(f'Bearer 토큰 · 머리글 인증을 MCP 밖({path})에 보냄')
        if path == '/register':
            if not s.register:
                return self.send(404, {'error': 'not_found'})
            s.count['register'] += 1
            asked = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            uris = asked.get('redirect_uris') or []
            if not uris or any(not u.startswith('http://127.0.0.1:') for u in uris) or asked.get('token_endpoint_auth_method') != 'none':
                self.problem(f'등록 요청이 이상함: {asked}')
                return self.send(400, {'error': 'invalid_client_metadata'})
            client_id = 'client-' + secrets.token_hex(8)
            s.clients[client_id] = {'redirect_uris': list(uris), 'secret': None}
            return self.send(201, {'client_id': client_id, 'redirect_uris': uris, 'token_endpoint_auth_method': 'none',
                                   'grant_types': ['authorization_code', 'refresh_token'], 'client_name': asked.get('client_name')})
        if path == '/token':
            return self.token(self.form())
        if path == '/revoke':
            f = self.form()
            s.count['revoke'] += 1
            with s.lock:
                for grant in s.grants.values():
                    if f.get('token') in {grant['current']} | grant['retired']:
                        grant['revoked'] = True
            return self.send(200, {})
        return self.send(404, {'error': 'not_found'})

    def token(self, f):
        s = self.server
        client = s.clients.get(f.get('client_id'))
        if not client:
            return self.send(401, {'error': 'invalid_client'})
        if client['secret'] is not None and f.get('client_secret') != client['secret']:
            self.problem('미리 받은 클라이언트의 비밀이 토큰 요청에 없음')
            return self.send(401, {'error': 'invalid_client'})
        if f.get('client_secret'):
            s.issued.add(f['client_secret'])
        if f.get('resource') != s.mcp:
            self.problem(f'토큰 요청({f.get("grant_type")})의 resource가 다름: {f.get("resource")}')
            return self.send(400, {'error': 'invalid_target'})
        if f.get('grant_type') == 'authorization_code':
            s.count['token_code'] += 1
            if f.get('code_verifier'):
                s.issued.add(f['code_verifier'])
            code = s.codes.pop(f.get('code'), None)
            if not code or code['client_id'] != f['client_id'] or code['redirect_uri'] != f.get('redirect_uri'):
                return self.send(400, {'error': 'invalid_grant', 'error_description': 'bad code'})
            if not f.get('code_verifier') or b64s256(f['code_verifier']) != code['challenge']:
                self.problem('code_verifier가 없거나 PKCE가 맞지 않음')
                return self.send(400, {'error': 'invalid_grant', 'error_description': 'PKCE verification failed'})
            with s.lock:
                grant_id = 'grant-' + secrets.token_hex(4)
                s.grants[grant_id] = {'client_id': f['client_id'], 'scope': code['scope'], 'current': None, 'retired': set(), 'revoked': False}
                out = s.issue(grant_id, first=True)
            return self.send(200, out)
        if f.get('grant_type') == 'refresh_token':
            s.count['token_refresh'] += 1
            rt = f.get('refresh_token')
            with s.lock:
                grant_id = next((k for k, g in s.grants.items() if g['current'] == rt), None)
                if grant_id and not s.grants[grant_id]['revoked']:
                    out = s.issue(grant_id, first=False)
                else:
                    reused = next((g for g in s.grants.values() if rt in g['retired']), None)
                    if reused is not None:
                        if not reused['revoked']:
                            self.problem('물러난 리프레시 토큰을 다시 보냄 — 허가 전체를 끊음')
                        reused['revoked'] = True
                    out = None
            time.sleep(s.refresh_delay)
            return self.send(200, out) if out else self.send(400, {'error': 'invalid_grant', 'error_description': 'refresh token is invalid'})
        return self.send(400, {'error': 'unsupported_grant_type'})

    def mcp(self):
        s = self.server
        body = json.loads(self.rfile.read(int(self.headers.get('Content-Length') or 0)) or b'{}')
        auth = self.headers.get('Authorization') or ''
        token = auth[7:] if auth.startswith('Bearer ') else None
        live = s.access.get(token)
        if not live or live['exp'] < time.time() or s.grants[live['grant']]['revoked']:
            s.count['mcp_401'] += 1
            if s.hint:
                value = f'Bearer realm="OAuth", resource_metadata="{s.base}/.well-known/oauth-protected-resource/mcp", scope="{s.scope}"'
            else:
                value = 'Bearer realm="OAuth"'
            if token:
                value += ', error="invalid_token"'
            return self.send(401, headers={'WWW-Authenticate': value})
        s.count['mcp_ok'] += 1
        method = body.get('method')
        if method == 'initialize':
            return self.send(200, {'jsonrpc': '2.0', 'id': body['id'], 'result': {'protocolVersion': '2025-06-18', 'capabilities': {'tools': {}},
                                   'serverInfo': {'name': 'fake-notes', 'title': '가짜 노트 서버', 'version': '1'}}}, headers={'Mcp-Session-Id': 'sess-1'})
        if method and method.startswith('notifications/'):
            return self.send(202)
        if method == 'tools/list':
            tools = [{'name': 'notes-search', 'description': '노트를 찾는다', 'inputSchema': {'type': 'object', 'properties': {'query': {'type': 'string'}}},
                      'annotations': {'readOnlyHint': True}},
                     {'name': 'notes-create', 'description': '노트를 만든다', 'inputSchema': {'type': 'object', 'properties': {'title': {'type': 'string'}}},
                      'annotations': {'readOnlyHint': False}}]
            return self.send(200, {'jsonrpc': '2.0', 'id': body['id'], 'result': {'tools': tools}})
        if method == 'tools/call':
            q = (body.get('params') or {}).get('arguments', {}).get('query')
            return self.send(200, {'jsonrpc': '2.0', 'id': body['id'], 'result': {'content': [{'type': 'text', 'text': f'「{q}」로 찾은 노트 2개'}]}})
        return self.send(200, {'jsonrpc': '2.0', 'id': body.get('id'), 'error': {'code': -32601, 'message': 'no method'}})


# ───────────── 돌리기 ─────────────
class Checks:
    def __init__(self, loud=True):
        self.items, self.loud = [], loud

    def __call__(self, name, ok, detail=''):
        self.items.append({'name': name, 'ok': bool(ok), 'detail': '' if ok else str(detail)[:600]})
        if self.loud:
            print(('  통과 ' if ok else '  실패 ') + name + ('' if ok else f' — {str(detail)[:300]}'), flush=True)
        return ok


def free_ports(n):
    socks = [socket.socket() for _ in range(n)]
    for sock in socks:
        sock.bind(('127.0.0.1', 0))
    ports = [sock.getsockname()[1] for sock in socks]
    for sock in socks:
        sock.close()
    return ports


class Runner:
    def __init__(self, lab, env):
        self.lab, self.env, self.outputs = lab, env, []

    def start(self, *args, extra=None):
        return subprocess.Popen([sys.executable, 'run.py', *args], cwd=self.lab, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                env=os.environ | STUDENT | self.env | (extra or {}))

    def finish(self, proc, args):
        raw, _ = proc.communicate(timeout=120)
        try:
            text = raw.decode('utf-8')
        except UnicodeDecodeError as exc:
            text = raw.decode('utf-8', 'replace')
            self.outputs.append(text)
            raise AssertionError(f'{args}: 출력이 UTF-8이 아닙니다({exc})')
        self.outputs.append(text)
        for mark in ('UnicodeEncodeError', 'UnicodeDecodeError', 'EncodingWarning', 'Traceback'):
            if mark in text:
                raise AssertionError(f'{args}: 출력에 {mark} — {text[-800:]}')
        return proc.returncode, text

    def __call__(self, *args, extra=None):
        return self.finish(self.start(*args, extra=extra), args)


def scenario(oauth_text, out, loud=True):
    """정상 판이든 결함 사본이든 같은 차례를 돈다 → (Checks, 알린 공용 배관 일)."""
    c, known = Checks(loud), {}
    lab, home = out / 'lab', out / 'home'
    fake = Fake()
    pre = Fake(register=False, preset={'id': 'pre-client-1', 'secret': 'pre-secret-' + secrets.token_hex(8)}, hint=False, scope='notes.read')
    build_lab(lab, oauth_text, {'fake': {'url': fake.mcp, 'auth': 'fake'}, 'fakepre': {'url': pre.mcp, 'auth': 'fakepre'}})
    if home.exists():
        shutil.rmtree(home)
    ports = free_ports(3)
    run = Runner(lab, {'TRIAL_HOME': str(home), 'TRIAL_FAKE': fake.base, 'TRIAL_PRE': pre.base, 'TRIAL_PORTS': json.dumps(ports)})
    token_file, client_file = home / 'fake/token.json', home / 'fake/client.json'
    call = ('call', 'fake', 'notes-search', 'query=공부')
    try:
        code, text = run('login', *BARE)
        c('로그인 전 목록: 서비스와 「로그인 안 됨」', code == 0 and 'fake' in text and '로그인 안 됨' in text, text)
        code, text = run(*call)
        c('로그인 없이 부르면 token()이 None → lab_mcp가 「먼저 python run.py login fake」로 멈춤', code != 0 and 'python run.py login fake' in text
          and fake.count['mcp_ok'] == 0, text)

        # 키가 있는 학생이 auth 서버를 둔 설정 그대로 처음 로그인한다 — 확장 명령 login은 lab_mcp.start를 거치지 않아야 한다
        # (④가 잰 막힘을 ③이 고침, 공유 메모 「③_공용배관_7회차넷.md」 5절). 이 로그인이 곧 첫 로그인이라 등록 · 허가 · 토큰이 한 번씩이어야 한다.
        (lab / '.env').write_text('LLM_API_KEY=trial-key-0000\n', encoding='utf-8')
        code, text = run('login', 'fake')
        (lab / '.env').unlink()
        known['auth 서버를 둔 에이전트 설정 + 키가 있으면 login이 lab_mcp.start에 막힘'] = {
            '막힘': code != 0 and '아직 로그인하지 않았습니다' in text, '종료 코드': code, '출력': text.strip()[-300:]}
        ok = code == 0 and fake.count['register'] == 1 and fake.count['authorize'] == 1 and fake.count['token_code'] == 1 and not fake.problems
        c('login: 찾기 → 등록 한 번 → 허가 → 토큰(PKCE · state · iss · resource를 가짜 서버가 확인)', ok,
          f'code {code}, {dict(fake.count)}, 문제 {fake.problems}, {text[-600:]}')
        c('login 안내: 동의 화면 · 워크스페이스 이름 · 둔 자리(~ 꼴)', '동의 화면' in text and '가짜 워크스페이스' in text, text)
        stored = token_file.is_file() and client_file.is_file()
        plain = [p.name for p in home.rglob('*') if p.is_file() and any(x in p.read_text(encoding='utf-8', errors='replace') for x in fake.issued)]
        protected = stored and all(json.loads(p.read_text(encoding='utf-8')).get('protection') == ('windows-dpapi' if os.name == 'nt' else 'owner-only-file')
                                   for p in (token_file, client_file))
        if os.name != 'nt' and stored:
            protected = protected and all((p.stat().st_mode & 0o077) == 0 for p in (token_file, client_file))
        c('토큰 · 등록이 랩 폴더 밖 홈 자리에, 나만 풀 수 있게(Windows: DPAPI로 감싸 토큰 글이 파일에 없음)',
          stored and protected and not plain and not str(home.resolve()).startswith(str(lab.resolve())), f'둠 {stored}, 감쌈 {protected}, 평문 {plain}')

        probed = fake.count['mcp_401']                      # login의 찾기가 토큰 없이 보낸 한 번(401)까지 — 그 뒤로는 물리지 않아야 한다
        code, text = run('server-tools', 'fake')
        c('lab_mcp server-tools: Bearer를 실어 initialize · tools/list, 표시(readOnlyHint)까지', code == 0 and 'readOnlyHint=true' in text
          and (lab / 'output/server_tools/fake.json').is_file() and fake.count['mcp_401'] == probed, f'{code} {dict(fake.count)} {text[-400:]}')
        code, text = run(*call)
        c('lab_mcp call: Bearer를 실어 tools/call', code == 0 and '찾은 노트 2개' in text and fake.count['token_refresh'] == 0 and fake.count['mcp_401'] == probed,
          f'{code} {dict(fake.count)} {text[-400:]}')

        fake.expire_access()
        refused = fake.count['mcp_401']
        code, text = run(*call)
        c('서버가 토큰을 물리면(401) lab_mcp가 token(refresh=True)로 한 번 되살려 다시 보냄 — 리프레시 1번', code == 0 and '찾은 노트 2개' in text
          and fake.count['token_refresh'] == 1 and fake.count['mcp_401'] == refused + 1 and not fake.problems, f'{code} {dict(fake.count)} {fake.problems} {text[-400:]}')

        fake.expires_in = 2                                  # 수명 2초 토큰 — 도우미는 수명의 절반이 지나면 미리 새로 받는다
        fake.expire_access()
        run(*call)                                           # 물림 → 되살림(리프레시 2번째, 수명 2초 토큰)
        time.sleep(2.2)
        before, refused = fake.count['token_refresh'], fake.count['mcp_401']
        code, text = run(*call)
        c('끝날 때가 되면 서버가 물리기 전에 미리 새로 받고, 회전된 새 리프레시 토큰으로 보냄', code == 0 and fake.count['token_refresh'] == before + 1
          and fake.count['mcp_401'] == refused and fake.count['token_refresh'] == 3 and not fake.problems and fake.live_grants(),
          f'{code} {dict(fake.count)} {fake.problems} {text[-400:]}')

        fake.refresh_delay = 1.0
        time.sleep(2.2)
        before = fake.count['token_refresh']
        a, b = run.start(*call), run.start(*call)
        (ca, ta), (cb, tb) = run.finish(a, 'call A'), run.finish(b, 'call B')
        c('두 실행이 함께 새로 받아도(잠금) 물러난 토큰을 다시 보내지 않음', ca == 0 and cb == 0 and not fake.problems and fake.live_grants()
          and fake.count['token_refresh'] > before, f'{ca} {cb} {fake.problems} {ta[-300:]} {tb[-300:]}')
        fake.refresh_delay, fake.expires_in = 0.0, 3600
        time.sleep(2.2)                                      # 바로 앞 시험의 수명 2초 토큰이 확실히 끝난 뒤 — 다음 호출이 넉넉한 토큰으로 반드시 새로 받게(시간 경합 없이)
        run(*call)
        before = fake.count['token_refresh']
        code, text = run(*call)
        c('끝나는 때가 넉넉하면 새로 받지 않음', code == 0 and fake.count['token_refresh'] == before, f'{dict(fake.count)} {text[-300:]}')

        code, text = run('logout', 'fake', *BARE)
        c('logout: 끊기 요청 → 서버의 허가 끊김 · 토큰 지움 · 등록은 남김', code == 0 and fake.count['revoke'] == 1 and not fake.live_grants()
          and not token_file.exists() and client_file.is_file(), f'{code} {dict(fake.count)} {text}')
        code, text = run(*call)
        c('로그아웃 뒤 부르면 로그인하라고 멈춤', code != 0 and 'python run.py login fake' in text, text)
        code, text = run('logout', 'fake', *BARE)
        c('로그인 없이 logout: 지울 것이 없다고 알림', code == 0 and '로그인돼 있지 않습니다' in text, text)

        code, text = run('login', 'fake', *BARE)
        c('다시 login: 둔 등록을 그대로 씀(등록 1번 그대로)', code == 0 and fake.count['register'] == 1 and token_file.is_file(), f'{code} {dict(fake.count)} {text[-400:]}')

        fake.revoke_all()
        code, text = run(*call)
        c('서버가 허가를 끊으면(invalid_grant) 까닭을 알리고 둔 토큰을 지운 뒤 None → 로그인하라고 멈춤', code != 0 and '로그인이 끝났습니다' in text
          and 'python run.py login fake' in text and not token_file.exists() and client_file.is_file(), f'{code} {text[-400:]}')

        for mode, want, name in (('bad_state', 'state가 다름', 'state가 틀린 응답은 쓰지 않고 멈춤'),
                                 ('bad_iss', '아닌 곳', 'iss가 다른 응답은 쓰지 않고 멈춤'),
                                 ('deny', '동의하지 않았습니다', '동의 화면에서 동의하지 않으면 그렇게 알림'),
                                 ('deny_no_iss', '동의하지 않았습니다', '거절 응답에 보낸 곳(iss)이 없어도(구글) 동의하지 않았다고 알림')):
            fake.mode = {mode}
            before = fake.count['token_code']
            code, text = run('login', 'fake', *BARE)
            c(name, code != 0 and want in text and fake.count['token_code'] == before and not token_file.exists(), f'{code} {dict(fake.count)} {text[-400:]}')
        fake.mode = set()
        code, text = run('login', 'fake', *BARE, extra={'TRIAL_BROWSER': 'none', 'TRIAL_WAIT_S': '2'})
        c('제한 시간 안에 돌아오지 않으면 멈춤', code != 0 and '돌아온 응답이 없습니다' in text and not token_file.exists(), text[-300:])
        fake.mode = {'no_s256'}
        before = fake.count['authorize']
        code, text = run('login', 'fake', *BARE)
        c('PKCE(S256)를 알리지 않는 인증 서버면 브라우저를 띄우기 전에 멈춤', code != 0 and 'PKCE' in text and fake.count['authorize'] == before, text[-300:])
        fake.mode = set()
        held = []
        for port in ports:
            sock = socket.socket()
            sock.bind(('127.0.0.1', port))
            sock.listen(1)
            held.append(sock)
        code, text = run('login', 'fake', *BARE)
        for sock in held:
            sock.close()
        c('돌아올 포트를 다른 프로그램이 쓰면 그렇게 알리고 멈춤', code != 0 and '다른 프로그램이 쓰고 있습니다' in text, text[-300:])

        code, text = run('login', 'fakepre', *BARE)
        c('미리 받은 클라이언트: .env에 값이 없으면 그 이름을 대며 멈춤', code != 0 and '.env의 FAKE_CLIENT_ID' in text, text[-300:])
        (lab / '.env').write_text(f'FAKE_CLIENT_ID={pre.preset["id"]}\nFAKE_CLIENT_SECRET={pre.preset["secret"]}\n', encoding='utf-8')
        code, text = run('login', 'fakepre', *BARE)
        c('미리 받은 클라이언트: 등록 없이 · 비밀을 실어 · 401에 안내 주소가 없으면 .well-known으로 찾아 로그인',
          code == 0 and pre.count['register'] == 0 and pre.count['prm'] >= 1 and pre.count['token_code'] == 1 and not pre.problems,
          f'{code} {dict(pre.count)} {pre.problems} {text[-400:]}')
        code, text = run('call', 'fakepre', 'notes-search', 'query=공부')
        c('미리 받은 클라이언트: lab_mcp call', code == 0 and '찾은 노트 2개' in text, text[-300:])
        pre.expire_access()
        code, text = run('call', 'fakepre', 'notes-search', 'query=공부')
        c('미리 받은 클라이언트: 물린 토큰을 비밀을 실어 되살리기', code == 0 and pre.count['token_refresh'] == 1 and not pre.problems,
          f'{dict(pre.count)} {pre.problems} {text[-300:]}')
        code, text = run('logout', 'fakepre', *BARE)
        c('미리 받은 클라이언트: logout', code == 0 and pre.count['revoke'] == 1 and not (home / 'fakepre/token.json').exists(), text)

        secrets_seen = fake.issued | pre.issued | {pre.preset['secret']}
        places = [('출력', t) for t in run.outputs]
        places += [(str(p.relative_to(out)), p.read_text(encoding='utf-8', errors='replace')) for p in lab.rglob('*') if p.is_file() and p.name != '.env']
        if os.name == 'nt':
            places += [(str(p.relative_to(out)), p.read_text(encoding='utf-8', errors='replace')) for p in home.rglob('*') if p.is_file()]
        leaked = sorted({where for where, text in places if any(x in text for x in secrets_seen)})
        c(f'토큰 · 코드 · code_verifier · 비밀({len(secrets_seen)}개)이 출력 {len(run.outputs)}번 · 랩 폴더(output 포함) · 토큰 자리 어디에도 없음', not leaked, leaked)
        c('가짜 서버가 본 문제 없음(토큰을 MCP 밖에 · 주소에 싣지 않음 등)', not fake.problems and not pre.problems, fake.problems + pre.problems)
    except AssertionError as exc:
        c('명령이 학생 조건에서 글자 문제 · 오류 없이 돎', False, exc)
    finally:
        for server in (fake, pre):
            server.shutdown()
            server.server_close()
    return c, known


# 일부러 넣는 결함 — (이름, 바꿀 글, 바꿀 글, 잡혀야 할 시험의 이름 앞부분)
MUTANTS = [
    ('PKCE 빼기', "'code_challenge': challenge, 'code_challenge_method': 'S256', ", '', 'login: 찾기'),
    ('회전된 리프레시 토큰을 저장하지 않기', "'refresh_token': value.get('refresh_token') or record['refresh_token'],", "'refresh_token': record['refresh_token'],",
     '끝날 때가 되면'),
    ('refresh=True에도 둔 토큰을 그대로 돌려주기', "        if (record['access_token'] != seen or not refresh) and _fresh(record):\n",
     '        if _fresh(record):\n', '서버가 토큰을 물리면'),
    ('토큰을 화면에 찍기', "    where = record['workspace_name']\n", "    print('받은 토큰', value['access_token'])\n    where = record['workspace_name']\n", '토큰 · 코드'),
    ('state를 보지 않기', "    if one.get('state') != state:\n", '    if False:\n', 'state가 틀린 응답'),
    ('iss를 보지 않기', "        if one['iss'] != found['issuer']:\n", '        if False:\n', 'iss가 다른 응답'),
    ('둔 등록을 쓰지 않고 다시 등록하기', "    if stored and stored.get('issuer') == issuer:\n", '    if False:\n', '다시 login'),
    ('토큰 요청에서 resource 빼기', "'code_verifier': verifier, 'resource': found['resource']})", "'code_verifier': verifier})", 'login: 찾기'),
    ('잠금 없이 새로 받기', "    with _Lock(service, conf):\n        record = _load(service, 'token')                 # 잠금을",
     "    if True:\n        record = _load(service, 'token')                 # 잠금을", '두 실행이 함께'),
    ('토큰을 감싸지 않고 평문으로 두기', "if os.name == 'nt'\n                   else {'protection': 'owner-only-file', 'data': value})",
     "if False\n                   else {'protection': 'owner-only-file', 'data': value})", '토큰 · 등록이 랩 폴더 밖'),
    ('invalid_grant 뒤에도 토큰을 남기기', "            _remove(service, 'token')\n            _say(f'{title} 로그인이 끝났습니다(허가가",
     "            _say(f'{title} 로그인이 끝났습니다(허가가", '서버가 허가를 끊으면'),
]


def fake_trials(out):
    out.mkdir(parents=True, exist_ok=True)
    source = OAUTH.read_text(encoding='utf-8')
    started = time.time()
    print('정상 판:', flush=True)
    checks, known = scenario(source, out / '정상')

    def one(index, name, old, new, target):
        if source.count(old) != 1:
            return {'name': name, 'caught': False, 'why': f'바꿀 글이 {source.count(old)}번 있음 — 시험을 lab_oauth.py에 맞춰 고친다'}
        result, _ = scenario(source.replace(old, new), out / '결함' / str(index), loud=False)
        failed = [x['name'] for x in result.items if not x['ok']]
        return {'name': name, 'caught': any(f.startswith(target) for f in failed), 'expected': target, 'failed': failed}
    with ThreadPoolExecutor(max_workers=4) as pool:        # 사본마다 랩 · 토큰 자리 · 가짜 서버 · 포트가 따로라 함께 돌린다
        mutants = list(pool.map(lambda x: one(x[0], *x[1]), enumerate(MUTANTS)))
    for m in mutants:
        print(f'결함 「{m["name"]}」: ' + ('잡힘' if m['caught'] else '안 잡힘') + f' — 노린 시험 「{m.get("expected")}」, 실패한 시험 '
              + str(len(m.get('failed', []))) + '개: ' + (' / '.join(m.get('failed', [])) or m.get('why', '')), flush=True)
    for name, value in known.items():
        print(f'알린 공용 배관 일 — {name}: ' + ('그렇다(막힘)' if value['막힘'] else '아니다') + f' · 종료 코드 {value["종료 코드"]} · {value["출력"]}', flush=True)
    shutil.rmtree(out / '결함', ignore_errors=True)
    report = {'what': '7회차 로그인 도우미 (가) 가짜 시험', 'when': time.strftime('%Y-%m-%d %H:%M:%S'), 'seconds': round(time.time() - started, 1),
              'files': {name: hashlib.sha256(path.read_bytes()).hexdigest()[:16]
                        for name, path in [('lab_oauth.py', OAUTH), ('lab_agent.py', PIPES['app/utils/lab_agent.py']),
                                           ('lab_mcp.py', PIPES['app/utils/mcp_client.py']), ('session7_login_trials.py', Path(__file__))]},
              'student_env': STUDENT, 'docs': DOCS, 'checks': checks.items, 'mutants': mutants, 'known_pipe_issues': known}
    (out / '결과.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    passed = all(x['ok'] for x in checks.items)
    caught = all(m['caught'] for m in mutants)
    print(f'\n정상 판 {sum(x["ok"] for x in checks.items)}/{len(checks.items)} 통과 · 결함 사본 {sum(m["caught"] for m in mutants)}/{len(mutants)} 잡힘 '
          f'— {out / "결과.json"}', flush=True)
    return 0 if passed and caught else 1


def page_ids(text):
    """도구 결과 글에서 노션 페이지 id 후보(32자리 16진 · 하이픈 꼴)."""
    return list(dict.fromkeys(re.findall(r'[0-9a-f]{8}-?[0-9a-f]{4}-?[0-9a-f]{4}-?[0-9a-f]{4}-?[0-9a-f]{12}', text)))


def real_trial(out, home, query, relogin, then_logout):
    out.mkdir(parents=True, exist_ok=True)
    lab = out / 'lab'
    build_lab(lab, OAUTH.read_text(encoding='utf-8'), {'notion': {'url': 'https://mcp.notion.com/mcp', 'auth': 'notion'}})
    env = os.environ | STUDENT | {'TRIAL_HOME': str(home)}
    steps = []

    def run(name, *args, live=False):
        print(f'\n$ python run.py {" ".join(args)}', flush=True)
        if live:                                         # 로그인 — 안내 글을 사람이 그 자리에서 본다
            proc = subprocess.run([sys.executable, 'run.py', *args], cwd=lab, env=env)
            text = '(터미널에 바로 보임)'
        else:
            proc = subprocess.run([sys.executable, 'run.py', *args], cwd=lab, env=env, capture_output=True)
            text = proc.stdout.decode('utf-8', 'replace') + proc.stderr.decode('utf-8', 'replace')
            print(text, flush=True)
        steps.append({'step': name, 'command': 'python run.py ' + ' '.join(args), 'code': proc.returncode, 'output': text[-4000:]})
        (out / 'real_result.json').write_text(json.dumps({'steps': steps}, ensure_ascii=False, indent=2), encoding='utf-8')
        return proc.returncode, text

    if relogin or not (home / 'notion/token.json').is_file():
        print('\n>>> 곧 브라우저에 노션 허가 화면이 뜹니다 — 시험에 쓸 워크스페이스를 고르고 「허용」(Allow access)을 누르면 이 터미널이 이어 갑니다(5분 안에).',
              flush=True)
        if run('로그인', 'login', 'notion', *BARE, live=True)[0] != 0:
            print('로그인이 되지 않아 여기서 멈춥니다 — 위의 안내 글을 봅니다.', flush=True)
            return 1
    else:
        print('이미 로그인돼 있어 login을 건너뜁니다(다시 하려면 --relogin).', flush=True)
    code, _ = run('도구 목록', 'server-tools', 'notion')
    listed = lab / 'output/server_tools/notion.json'
    tools = json.loads(listed.read_text(encoding='utf-8')) if code == 0 and listed.is_file() else {'tools': []}
    (out / 'notion_tools.json').write_text(json.dumps(tools, ensure_ascii=False, indent=2), encoding='utf-8')
    lines = [f'# 노션 MCP 도구 목록 — 서버 판 {tools.get("protocolVersion")}, 도구 {len(tools["tools"])}개', '']
    for t in tools['tools']:
        schema = t.get('inputSchema') or {}
        need = set(schema.get('required') or [])
        lines += [f'## {t["name"]}' + (f' — {t["title"]}' if t.get('title') else ''),
                  f'- 표시(annotations): {json.dumps(t.get("annotations") or {}, ensure_ascii=False)}',
                  '- 넣을 값: ' + (', '.join(f'{k}({v.get("type", "?")}{", 꼭" if k in need else ""})' for k, v in (schema.get('properties') or {}).items()) or '없음'),
                  '- 설명: ' + ' '.join((t.get('description') or '').split()), '']
    (out / 'notion_tools.md').write_text('\n'.join(lines), encoding='utf-8')
    names = {t['name']: (t.get('inputSchema') or {}).get('properties') or {} for t in tools['tools']}
    if 'notion-search' in names:
        run('찾기 한 번', 'call', 'notion', 'notion-search', f'query={query}', *(['page_size=5'] if 'page_size' in names['notion-search'] else []))
    page = None
    if 'notion-create-pages' in names:
        pages = [{'properties': {'title': '연습 — 로그인 시험 페이지(지워도 됩니다)'}, 'content': '로그인 도우미 시험이 만든 페이지입니다. 시험이 곧바로 휴지통으로 보냅니다.'}]
        extra = ['allow_async=false'] if 'allow_async' in names['notion-create-pages'] else []
        code, text = run('시험 페이지 만들기(부모 없이)', 'call', 'notion', 'notion-create-pages', 'pages=' + json.dumps(pages, ensure_ascii=False), *extra)
        found = page_ids(text.partition('돌려준 것:')[2])
        page = found[0] if code == 0 and found else None
        steps[-1]['page_id'] = page
    if page and 'notion-delete-pages' in names:
        extra = ['user_confirmed=true'] if 'user_confirmed' in names['notion-delete-pages'] else []
        run('시험 페이지 휴지통으로', 'call', 'notion', 'notion-delete-pages', 'page_ids=' + json.dumps([page]), *extra)
    elif page:
        steps.append({'step': '시험 페이지 휴지통으로', 'code': None, 'output': f'도구 목록에 notion-delete-pages가 없음 — 노션에서 페이지 {page}를 직접 지웁니다'})
    run('결과에 토큰 글 없음', 'leak-scan', 'notion', str(out), *BARE)
    if then_logout:
        run('로그아웃(허가 끊기)', 'logout', 'notion', *BARE)
    print(f'\n단계 {len(steps)}개 — ' + ' / '.join(f'{s["step"]} {"됨" if s["code"] == 0 else "안 됨"}' for s in steps), flush=True)
    print(f'결과: {out / "real_result.json"} · 도구 목록 {out / "notion_tools.md"}', flush=True)
    return 0 if all(s['code'] == 0 for s in steps) else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--out', required=True, help='결과를 쓸 새 폴더(작업 폴더 또는 연습 폴더 아래)')
    parser.add_argument('--real', action='store_true', help='(나) 진짜 노션 — 사람이 브라우저에서 허용을 누른다')
    parser.add_argument('--home', help='(나) 토큰을 둘 폴더(도우미의 HOME을 바꾼다)')
    parser.add_argument('--query', default='학습', help='(나) notion-search에 보낼 낱말')
    parser.add_argument('--relogin', action='store_true', help='(나) 이미 로그인돼 있어도 다시 로그인한다')
    parser.add_argument('--then-logout', action='store_true', help='(나) 끝에 logout notion까지 한다(허가 끊기를 잰다)')
    args = parser.parse_args()
    out = Path(args.out).resolve()
    if args.real:
        if not args.home:
            parser.error('--real에는 --home <토큰 둘 폴더>를 줍니다')
        return real_trial(out, Path(args.home).resolve(), args.query, args.relogin, args.then_logout)
    return fake_trials(out)


if __name__ == '__main__':
    sys.exit(main())
