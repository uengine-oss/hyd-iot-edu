"""로그인 도우미 — 에이전트가 내 계정으로 원격 MCP 서버(노션 등)에 닿도록, 브라우저 로그인(OAuth)으로 받은 토큰을 이 PC의 내 계정 폴더에 두고
필요할 때 건네는 코드(미리 만들어 둔 것, 고치지 않는다). 랩에서는 app/utils/oauth.py. 파이썬 3.13 이상 표준 라이브러리만 쓴다.

붙이는 법 — run.py가 lab_agent.main(extensions=[…, oauth])로 넘기면 명령 둘이 생긴다(lab_agent 머리 설명 「확장」):
    python run.py login                 로그인할 수 있는 서비스와 지금 로그인돼 있는지를 띄운다
    python run.py login <서비스>         브라우저에 그 서비스의 동의 화면을 띄우고, 동의하면 받은 토큰을 이 PC의 내 계정 폴더에 둔다
    python run.py logout <서비스>        그 서비스에 이 로그인의 허가를 끊어 달라고 알리고, 이 PC에 둔 토큰을 지운다
다른 모듈(MCP 서버 잇기 — app/utils/mcp_client.py의 agent.json "auth" 칸)은 token(서비스, refresh=False) -> str | None 하나만 부른다.
    token(<서비스>)                지금 쓸 수 있는 접근 토큰 글(곧 끝나면 먼저 새로 받아 돌려준다)
    token(<서비스>, refresh=True)  서버가 방금 그 토큰을 401로 물렸을 때 한 번 — 둔 리프레시 토큰으로 새로 받는다(잠금을 기다리는 사이 다른 실행이 막
                                   새로 받았으면 그것을 돌려준다)
    None                           로그인한 적이 없거나, 허가가 끝나 되살릴 수 없다(그 까닭은 여기서 한 줄 알리고 둔 토큰을 지운다). 「먼저 python run.py
                                   login <서비스>」로 멈추는 일은 부르는 쪽이 한다
    LoginError                     잠시의 실패(인증 서버에 닿지 못함 · 서버 오류 · 저장 실패 · 둔 파일을 풀 수 없음) — 무엇이 안 됐고 무엇을 하는지 알리며 멈춘다
토큰은 그 서비스의 서버(SERVICES의 url)에 보내는 요청의 Authorization: Bearer 머리글에만 싣는다(주소 · 기록 · 화면에는 싣지 않는다).

서비스 표 SERVICES — 서비스마다 다른 것만 적는다:
    title              화면에 부를 이름
    url                MCP 서버 주소(Streamable HTTP). 토큰은 이 서버에 쓰려고 받는다(허가 · 토큰 요청의 resource 값)
    ports              (등록해 쓰는 서비스) 동의 화면에서 돌아올 127.0.0.1 포트 후보. 등록에 이 주소들을 적고, 로그인 때 그 가운데 빈 포트를 쓴다
                       (등록한 돌아올 주소와 글자까지 같아야 받는 서버가 있다)
    client_file        (미리 받은 클라이언트를 쓰는 서비스) 그 서비스의 콘솔에서 내려받은 클라이언트 JSON 파일(랩 폴더 기준 자리) — installed(또는 web) 아래
                       client_id · client_secret을 읽는다(구글 클라우드 콘솔의 「JSON 다운로드」 꼴). 있으면 등록하지 않는다. 포트는 그때마다 빈 것을 쓴다
    client_id_env      (client_file 대신) 그 클라이언트 ID가 적힌 .env의 이름
    client_secret_env  (있으면) 그 클라이언트 비밀이 적힌 .env의 이름
    scopes             (있으면) 고르는 범위의 목록. 없으면 서버가 401에서 알려 준 범위 → 보호 자원 메타데이터의 범위 → 범위 없이
    scopes_file        (scopes 대신, 사람이 범위를 고르는 서비스) 고른 범위를 적는 JSON 파일(랩 폴더 기준) — {"scopes": ["<범위>", …]}. 로그인할 때 그 목록을
                       청하고, 로그인한 뒤 목록이 바뀌면 token()이 「다시 로그인」으로 멈춘다(바뀐 범위는 다시 로그인해야 든다)
    authorize_params   (있으면) 동의 화면 주소에 더 실을 값
    open_tools         (있으면) True면 그 서비스의 서버가 로그인 없이도 도구 목록을 내준다 — server-tools가 로그인 전에도 목록을 띄운다(lab_mcp)
    button             (있으면) 그 서비스 동의 화면에서 누르는 단추의 실제 글자(구글 「계속」) — 터미널 안내에 그대로 쓴다. 모르면 두지 않고 「동의」로만 말한다

흐름 — MCP 명세 2026-07-28 basic/authorization과 노션 「Build an MCP client for Notion」(developers.notion.com/guides/mcp/build-mcp-client)을 따른다
  1. 찾기: 서버에 토큰 없이 보내 401의 WWW-Authenticate에서 보호 자원 메타데이터 주소와 범위를 읽는다(그 머리글이 없으면 /.well-known/oauth-protected-resource/<경로>
     → /.well-known/oauth-protected-resource). 그 문서의 resource가 url과 같은지 보고, 첫 인증 서버의 메타데이터(oauth-authorization-server →
     openid-configuration)를 받아 issuer가 같은지, PKCE S256을 받는지 본다. 하나라도 어긋나면 브라우저를 띄우기 전에 멈춘다.
  2. 클라이언트: 미리 받은 클라이언트(.env)가 있으면 그것, 없으면 이 PC에 둔 등록(같은 인증 서버의 것), 그것도 없으면 등록 칸(registration_endpoint)에
     한 번 등록하고 둔다. 다시 등록하지 않는다 — 노션은 다시 등록하면 옛 허가가 고아가 된다. (명세가 앞세우는 클라이언트 ID 메타데이터 문서 방식은
     클라이언트가 HTTPS 주소에 문서를 올려 두어야 해, 학생 PC 하나로 도는 이 코드는 쓰지 않는다.)
  3. 허가: PKCE(S256) · state · resource · 범위를 실은 동의 화면 주소를 브라우저로 열고, 127.0.0.1 루프백에서 돌아오는 응답을 WAIT_S초 기다린다.
     돌아온 응답은 iss(인증 서버가 늘 붙인다고 알렸거나 붙였으면 — 코드 없이 거절만 온 응답은 빼고) → state → error → code 차례로 본다. 어긋나면 그 코드는 쓰지 않고 멈춘다.
  4. 토큰: 코드 · code_verifier · resource를 보내 접근 토큰(과 리프레시 토큰)을 받아 둔다.
  5. 새로 받기: token()은 접근 토큰이 끝나기 REFRESH_MARGIN_S초 전부터(수명이 그보다 짧은 토큰은 수명의 절반이 지나면) 리프레시 토큰으로
     새로 받는다. 한 번에 한 실행만 받고(잠금 파일), 새 리프레시 토큰이 오면 접근 토큰과 함께 곧바로 바꿔 저장하고 옛 것은 다시 보내지 않는다(노션은
     바뀌어 물러난 리프레시 토큰이 다시 오면 그 허가 전체를 끊는다). invalid_grant는 허가가 끝났다는 뜻이라 까닭을 알리고 둔 토큰을 지운 뒤 None을
     돌려준다 — 되풀이해 보내지 않는다.
  6. 로그아웃: 인증 서버에 끊기 칸(revocation_endpoint)이 있으면 리프레시 토큰을 보내 허가를 끊게 하고, 이 PC의 토큰을 지운다. 등록은 남긴다
     (다음 로그인이 같은 등록을 쓴다 — 2의 까닭).

두는 자리 — HOME/<서비스>/ (HOME = 사용자 홈의 .hyd-course/login. 랩 폴더 밖이라 랩 폴더를 ZIP으로 나눠도 따라가지 않는다)
    client.json   등록 결과(인증 서버 · 클라이언트 ID · 등록한 돌아올 주소)
    token.json    토큰 · 끝나는 때 · 토큰을 받는 곳 · 워크스페이스 이름
    Windows는 두 파일의 내용을 DPAPI(이 PC의 이 사용자 계정만 풀 수 있는 암호화)로 감싸 둔다. 그 밖의 OS는 폴더 700 · 파일 600(나만 읽고 쓰기)으로
    두고, 다른 사람도 읽을 수 있게 바뀌어 있으면 쓰지 않는다. 토큰 값은 화면 · 실행 기록 · 오류 글 어디에도 찍지 않는다 — 서버가 돌려준 오류도
    error · error_description만 옮기고, 그 안에 토큰 글이 있으면 가린다.

멈추는 때(조용히 넘기지 않는다): 서버 · 인증 서버에 닿지 못함, 안내(메타데이터)가 없거나 어긋남, 안전한 주소(https — 이 PC 안 127.0.0.1만 예외)가 아님,
등록 · 토큰 요청이 거절됨, 동의 화면에서 동의하지 않음, 응답이 이 로그인 요청과 맞지 않음, 제한 시간 안에 응답이 오지 않음, 돌아올 포트를 다른
프로그램이 씀, 저장한 로그인 정보를 풀 수 없음. 모두 무엇이 안 됐고 다음에 무엇을 하는지를 한국어로 알린다.
"""
from base64 import b64decode, b64encode, urlsafe_b64encode
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import hashlib
import json
import os
import re
import secrets
import socketserver
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser

from app.utils import lab_agent as A

HOME = Path.home() / '.hyd-course' / 'login'   # 로그인을 두는 자리(머리 설명 「두는 자리」)
WAIT_S = 300                 # 동의 화면에서 돌아오기를 기다리는 시간
REFRESH_MARGIN_S = 300       # 접근 토큰이 이만큼 남으면 미리 새로 받는다(노션: 끝나기 5~10분 전)
HTTP_TIMEOUT_S = 30          # 인증 서버 · MCP 서버에 보낸 요청 하나를 기다리는 시간
LOCK_WAIT_S = 60             # 다른 실행이 새로 받는 중일 때 기다리는 시간
LOCK_STALE_S = 120           # 이보다 오래된 잠금 파일은 멈춘 실행이 남긴 것으로 본다
CLIENT_NAME = 'HYD Practice Agent'      # 등록 때 보내는 이름 — 노션 동의 화면에 「Notion에 HYD Practice Agent 사용 권한 부여」로 보인다. 노션은 한글을 지우고 보여, 한글 이름이면 「(HYD )」만 남았다(2026-12-24)
USER_AGENT = 'hyd-lab-agent/7.0'
OPEN_BROWSER = webbrowser.open                # 동의 화면 주소를 여는 함수
SERVICE_KEYS = ('title', 'url', 'ports', 'client_file', 'client_id_env', 'client_secret_env', 'scopes', 'scopes_file', 'authorize_params', 'button', 'again', 'open_tools')
AUTH_METHODS = ('none', 'client_secret_post', 'client_secret_basic')

SERVICES = {
    'notion': {'title': '노션', 'url': 'https://mcp.notion.com/mcp', 'ports': (47231, 47232, 47233),
               'authorize_params': {'prompt': 'consent'}},       # 노션 안내의 허가 주소 예시가 prompt=consent를 싣는다
    # 구글은 프로그램 등록 칸이 없어 앱을 만든 쪽이 콘솔에서 만든 클라이언트(앱 신분증)를 싣는다. 시트 주소로 받은 토큰 하나가 시트 · 드라이브 · 독스 · 지메일
    # 서버에 다 통한다(2026-12-11 실측). 범위는 사람이 고른다(scopes_file). 구글은 access_type=offline · prompt=consent가 있어야 리프레시 토큰을 준다
    'google': {'title': '구글', 'url': 'https://sheetsmcp.googleapis.com/mcp/v1', 'client_file': 'app/utils/google_client.json',
               'scopes_file': 'app/features/google_login.json', 'authorize_params': {'access_type': 'offline', 'prompt': 'consent'},
               'open_tools': True,         # 로그인하지 않아도 서버가 도구 목록을 내준다(2026-12-19 실측 — 시트 · 드라이브 · 독스 · 지메일 · 캘린더). 노션은 401이라 로그인한 뒤에 본다
               'button': '계속'},          # 구글 동의 화면의 단추(2026-12-11 실측 — 조사 F 「실측」). 노션 단추 글자는 재지 않아 두지 않는다
}

_SECRETS = set()             # 이번 실행에서 본 토큰 · 코드 · 비밀 — 내보내는 글에서 가린다(_clean)


class LoginError(A.Stop):
    """로그인이 없거나 끝났거나, 로그인 중에 멈췄다 — 무엇이 안 됐고 다음에 무엇을 하는지를 담는다."""
    def __init__(self, message):
        super().__init__(_clean(message), code=1, reason='login')


class _Refused(Exception):
    """토큰 받는 곳이 요청을 거절했다(error는 서버가 준 오류 이름)."""
    def __init__(self, error, detail):
        super().__init__(detail)
        self.error, self.detail = error, detail


# ───────────── 글 · 가리기 ─────────────
def _secret(*values):
    for value in values:
        if isinstance(value, str) and len(value) >= 8:
            _SECRETS.add(value)


def _clean(text):
    text = str(text)
    for value in sorted(_SECRETS, key=len, reverse=True):
        text = text.replace(value, '(가림)')
    return text


def _say(text=''):
    A.say(_clean(text))


def _show(path):
    """화면에 보일 자리 — 홈 폴더는 ~로(사용자 이름을 찍지 않는다)."""
    text, home = str(path), str(Path.home())
    return '~' + text[len(home):].replace('\\', '/') if text.startswith(home) else text


def _when(ts):
    return datetime.fromtimestamp(ts).strftime('%m월 %d일 %H:%M')


def _span(seconds):
    return f'{int(seconds // 60)}분' if seconds >= 60 else f'{int(seconds)}초'


def _again(service):
    """그 서비스에 다시 로그인하는 명령 — 다른 명령이 대신 로그인하는 서비스면 표의 again에 적은 그 명령."""
    return (SERVICES.get(service) or {}).get('again') or f'python run.py login {service}'


# ───────────── 서비스 표 ─────────────
def _service(name):
    if name not in SERVICES:
        raise LoginError(f'「{name}」: 로그인할 수 있는 서비스가 아닙니다. 있는 서비스: {", ".join(SERVICES)}.')
    conf = SERVICES[name]
    unknown = [k for k in conf if k not in SERVICE_KEYS]
    if unknown or not conf.get('title') or not conf.get('url'):
        raise LoginError(f'로그인 서비스 표의 {name} 줄에 '
                         + (f'읽지 않는 이름({", ".join(unknown)})이 있습니다' if unknown else 'title · url이 없습니다')
                         + f' — 읽는 이름: {" · ".join(SERVICE_KEYS)}.')
    if not _preset_kind(conf) and not conf.get('ports'):
        raise LoginError(f'로그인 서비스 표의 {name} 줄에 미리 받은 클라이언트(client_file · client_id_env)도, 등록할 때 쓸 포트(ports)도 없습니다.')
    if conf.get('scopes') and conf.get('scopes_file'):
        raise LoginError(f'로그인 서비스 표의 {name} 줄에 scopes와 scopes_file이 함께 있습니다 — 범위를 읽는 곳은 하나만 둡니다.')
    return conf


def _preset_kind(conf):
    """미리 받은 클라이언트를 쓰는 서비스면 그 자리의 종류('file' · 'env'), 아니면 None."""
    return 'file' if conf.get('client_file') else 'env' if conf.get('client_id_env') else None


def _scopes_of(conf):
    """청할 범위의 목록 — scopes_file이면 그 파일에서(사람이 고른 것), scopes면 표에서. 둘 다 없으면 None(서버가 알려 준 범위를 쓴다)."""
    if conf.get('scopes'):
        return list(conf['scopes'])
    if not conf.get('scopes_file'):
        return None
    where = conf['scopes_file']
    p = A.ROOT / where
    if not p.is_file():
        raise LoginError(f'{conf["title"]} 로그인 설정 {where}이 없습니다 — 받은 ZIP의 파일을 지우지 않았는지 봅니다.')
    try:
        value = json.loads(p.read_text(encoding='utf-8-sig'))
    except ValueError as exc:
        raise LoginError(f'{where}:{getattr(exc, "lineno", "?")} — JSON 꼴이 아닙니다({getattr(exc, "msg", exc)}).')
    scopes = value.get('scopes') if isinstance(value, dict) else None
    if not isinstance(scopes, list) or not all(isinstance(x, str) and x.strip() for x in scopes):
        raise LoginError(f'{where}의 scopes는 범위 주소의 목록(["https://www.googleapis.com/auth/…", …])이어야 합니다.')
    if not scopes:
        raise LoginError(f'{where}의 scopes가 비어 있습니다 — {conf["title"]}에 로그인할 때 청할 범위를 먼저 골라 적습니다.')
    short = [x.strip() for x in scopes if not x.strip().startswith('https://')]
    if short:                                    # drive.file처럼 줄여 적으면 서비스가 받지 않는다 — 브라우저를 띄우기 전에 그 자리를 댄다
        lines = p.read_text(encoding='utf-8-sig').split('\n')
        at = next((i for i, x in enumerate(lines, 1) if f'"{short[0]}"' in x), None)
        raise LoginError(f'{where}{f":{at}" if at else ""} — 범위 「{short[0]}」는 주소 꼴로 적습니다(예: https://www.googleapis.com/auth/{short[0].split("/")[-1]}). '
                         '터미널에 짧게 보이는 이름은 보기 좋게 줄인 것입니다.')
    return [x.strip() for x in scopes]


def _agree(conf, end=False):
    """동의 화면에서 할 일 — 그 서비스 단추의 실제 글자를 알면 「「계속」을 누르면」(end면 「누릅니다」), 모르면 「동의하면」(「동의합니다」)."""
    if conf.get('button'):
        return f'「{conf["button"]}」을 누' + ('릅니다' if end else '르면')
    return '동의합니다' if end else '동의하면'


def _short_scope(scope):
    """범위 주소를 사람이 읽는 짧은 이름으로(…/auth/drive.file → drive.file). 다른 꼴은 그대로."""
    return scope.rsplit('/auth/', 1)[1] if '/auth/' in scope else scope


def _checked(url, what):
    """인증에 쓰는 주소는 https여야 한다. 이 PC 안(127.0.0.1 · localhost)만 http를 받는다(MCP 명세 「Communication Security」)."""
    parts = urllib.parse.urlsplit(url if isinstance(url, str) else '')
    if not parts.fragment and (parts.scheme == 'https' or (parts.scheme == 'http' and parts.hostname in ('127.0.0.1', 'localhost', '::1'))):
        return url
    raise LoginError(f'{what}의 주소({url})가 안전한 주소(https)가 아니라 로그인을 멈춥니다 — 서버 쪽 설정이 바뀌었을 수 있으니 강사에게 알립니다.')


def _dotenv(names):
    """랩 폴더 .env에서 그 이름들의 값. 같은 이름이 두 번 있으면 줄을 짚고 멈춘다."""
    found, lines = {}, {}
    env = A.ROOT / '.env'
    if env.is_file():
        for no, line in enumerate(env.read_text(encoding='utf-8-sig').splitlines(), 1):
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = (x.strip() for x in line.split('=', 1))
                if key in names:
                    lines.setdefault(key, []).append(no)
                    found[key] = value.strip('"\'')
    twice = [f'{" · ".join(map(str, nos))}줄에 {key}' for key, nos in lines.items() if len(nos) > 1]
    if twice:
        raise LoginError('.env ' + ', '.join(twice) + '가 두 번 있습니다 — 하나만 남기고 저장합니다.')
    return found


# ───────────── HTTP ─────────────
def _request(url, data=None, headers=None, form=False):
    """→ (상태, 머리글, 본문 바이트). 닿지 못하면 LoginError. 오류 상태(4xx · 5xx)도 그대로 돌려준다."""
    sent = {'Accept': 'application/json', 'User-Agent': USER_AGENT} | (headers or {})
    body = None
    if data is not None:
        body = urllib.parse.urlencode(data).encode('ascii') if form else json.dumps(data).encode('utf-8')
        sent['Content-Type'] = 'application/x-www-form-urlencoded' if form else 'application/json'
    request = urllib.request.Request(url, data=body, headers=sent, method='POST' if body is not None else 'GET')
    try:
        with A.open_url(request, timeout=HTTP_TIMEOUT_S) as response:      # 이 PC의 주소는 프록시를 거치지 않는다(lab_agent.open_url)
            return response.status, response.headers, response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.headers, exc.read()
    except (urllib.error.URLError, OSError) as exc:
        reason = getattr(exc, 'reason', exc)
        host = urllib.parse.urlsplit(url).netloc
        if isinstance(reason, TimeoutError):
            raise LoginError(f'{host}의 답이 {HTTP_TIMEOUT_S}초 안에 오지 않았습니다 — 잠시 뒤 다시 합니다.')
        raise LoginError(f'{host}에 닿지 못했습니다({type(reason).__name__}) — 인터넷이 이어져 있는지 보고 다시 합니다.')


def _json(body):
    try:
        return json.loads(body.decode('utf-8'))
    except (UnicodeDecodeError, ValueError):
        return None


def _oauth_error(status, value):
    """서버가 돌려준 오류 → (오류 이름, 사람이 읽을 글). error · error_description만 옮긴다."""
    if isinstance(value, dict) and isinstance(value.get('error'), str):
        desc = value.get('error_description')
        return value['error'], value['error'] + (f': {desc}' if isinstance(desc, str) and desc else '')
    return None, f'응답 {status}'


# ───────────── 1. 찾기 ─────────────
def _challenge(headers):
    """WWW-Authenticate 머리글의 값들(resource_metadata · scope …)."""
    raw = ', '.join(headers.get_all('WWW-Authenticate') or []) if headers else ''
    return {k.lower(): (a if a else b) for k, a, b in re.findall(r'([A-Za-z_]+)=(?:"([^"]*)"|([^\s,"]+))', raw)}


def _origin_path(url):
    """주소 → (https://호스트, 끝 /를 뗀 경로) — .well-known 자리를 짓는 데 쓴다."""
    parts = urllib.parse.urlsplit(url)
    return f'{parts.scheme}://{parts.netloc}', parts.path.rstrip('/')


def _discover(conf):
    title, url = conf['title'], _checked(conf['url'], f'{conf["title"]} 서버')
    probe = {'jsonrpc': '2.0', 'id': 1, 'method': 'initialize',
             'params': {'protocolVersion': '2025-06-18', 'capabilities': {}, 'clientInfo': {'name': 'lab-agent-login', 'version': '7.0'}}}
    status, headers, _ = _request(url, probe, {'Accept': 'application/json, text/event-stream'})
    challenge = _challenge(headers) if status == 401 else {}
    base, path = _origin_path(url)
    if challenge.get('resource_metadata'):
        candidates = [challenge['resource_metadata']]
    else:
        candidates = ([f'{base}/.well-known/oauth-protected-resource{path}'] if path else []) + [f'{base}/.well-known/oauth-protected-resource']
    resource_meta = None
    for candidate in candidates:
        got, _, body = _request(_checked(candidate, f'{title} 서버의 로그인 안내'))
        value = _json(body)
        if got == 200 and isinstance(value, dict):
            resource_meta = value
            break
    if resource_meta is None:
        raise LoginError(f'{title} 서버({url})가 로그인 안내(보호 자원 메타데이터)를 내놓지 않습니다 — 로그인으로 잇는 서버 주소가 맞는지 봅니다.')
    if resource_meta.get('resource') != url:
        raise LoginError(f'{title} 서버의 로그인 안내에 적힌 자원({resource_meta.get("resource")})이 설정의 주소({url})와 달라 로그인을 멈춥니다 — '
                         '다른 서버의 안내일 수 있습니다.')
    servers = resource_meta.get('authorization_servers')
    if not isinstance(servers, list) or not servers or not isinstance(servers[0], str):
        raise LoginError(f'{title} 서버의 로그인 안내에 인증 서버가 적혀 있지 않습니다 — 로그인을 멈춥니다.')
    meta = _server_meta(servers[0], title)
    issuer = meta['issuer']      # 뒤의 비교(돌아온 응답의 iss · 둔 등록)는 인증 서버가 스스로 쓰는 이름으로 — 구글은 「…com/」로 알리고 「…com」으로 쓴다
    chosen = _scopes_of(conf)
    if chosen:
        scope = ' '.join(chosen)
    else:
        scope = challenge.get('scope') or ' '.join(x for x in resource_meta.get('scopes_supported') or [] if isinstance(x, str)) or None
    return {'resource': url, 'issuer': issuer, 'meta': meta, 'scope': scope}


def _same_issuer(named, told):
    """인증 서버 이름 둘이 같은가 — 글자까지 같거나, 경로가 없는 주소의 끝 「/」만 다를 때(RFC 3986 6.2.3 — https://a.com 과 https://a.com/ 은
    같은 주소다). 구글 MCP 서버는 인증 서버를 「https://accounts.google.com/」로 알리고 구글 인증 서버는 자기를 「https://accounts.google.com」이라
    쓴다(2026-12-11 실측). 호스트 · 포트 · 그 밖의 경로가 다르면 다른 서버다."""
    if not isinstance(named, str) or not isinstance(told, str):
        return False
    if named == told:
        return True
    a, b = urllib.parse.urlsplit(named), urllib.parse.urlsplit(told)
    return (a.scheme, a.netloc, a.query, a.fragment) == (b.scheme, b.netloc, b.query, b.fragment) and {a.path, b.path} == {'', '/'}


def _server_meta(issuer, title):
    """인증 서버 메타데이터 — RFC 8414 · OpenID Connect Discovery 자리를 명세의 차례로 찾고, issuer가 같은지(_same_issuer) · PKCE S256을 받는지 본다."""
    base, path = _origin_path(_checked(issuer, f'{title} 인증 서버'))
    if path:
        candidates = [f'{base}/.well-known/oauth-authorization-server{path}', f'{base}/.well-known/openid-configuration{path}',
                      f'{base}{path}/.well-known/openid-configuration']
    else:
        candidates = [f'{base}/.well-known/oauth-authorization-server', f'{base}/.well-known/openid-configuration']
    for candidate in candidates:
        status, _, body = _request(candidate)
        meta = _json(body)
        if status != 200 or not isinstance(meta, dict):
            continue
        if not _same_issuer(meta.get('issuer'), issuer):
            raise LoginError(f'{title} 인증 서버 안내에 적힌 이름({meta.get("issuer")})이 서버가 알려 준 인증 서버({issuer})와 같지 않아 '
                             '로그인을 멈춥니다 — 다른 곳의 안내를 따라가지 않으려는 것입니다.')
        for key in ('authorization_endpoint', 'token_endpoint'):
            if not isinstance(meta.get(key), str):
                raise LoginError(f'{title} 인증 서버 안내에 {key}가 없어 로그인할 수 없습니다.')
        if 'S256' not in (meta.get('code_challenge_methods_supported') or []):
            raise LoginError(f'{title} 인증 서버가 PKCE(S256)를 받는다고 알리지 않아 로그인을 멈춥니다 — 돌아오는 코드를 누가 가로채도 막을 장치가 '
                             '없기 때문입니다.')
        for key in ('authorization_endpoint', 'token_endpoint', 'registration_endpoint', 'revocation_endpoint'):
            if meta.get(key):
                _checked(meta[key], f'{title} 인증 서버의 {key}')
        return meta
    raise LoginError(f'{title} 인증 서버({issuer})의 안내(메타데이터)를 찾지 못했습니다 — 잠시 뒤 다시 하고, 그래도 안 되면 강사에게 알립니다.')


# ───────────── 2. 클라이언트 ─────────────
def _preset(conf):
    """미리 받은 클라이언트(클라이언트 파일 또는 .env) — {client_id, client_secret, auth_method}."""
    if _preset_kind(conf) == 'file':
        return _client_file(conf)
    names = [conf['client_id_env']] + ([conf['client_secret_env']] if conf.get('client_secret_env') else [])
    env = _dotenv(names)
    for name in names:
        if not env.get(name):
            raise LoginError(f'{conf["title"]} 로그인에 쓸 값이 .env의 {name}에 없습니다 — 준비 단계에서 받은 값을 .env의 {name}= 뒤에 넣고 저장합니다.')
    secret = env.get(conf.get('client_secret_env') or '')
    _secret(secret)
    return {'client_id': env[conf['client_id_env']], 'client_secret': secret or None,
            'auth_method': 'client_secret_post' if secret else 'none', 'redirect_uris': None}


def _client_file(conf):
    """콘솔에서 내려받은 클라이언트 JSON — {"installed": {"client_id", "client_secret", …}}(웹 앱 꼴은 "web"). 값은 화면 · 기록에 찍지 않는다."""
    where, title = conf['client_file'], conf['title']
    p = A.ROOT / where
    mine = ('내 프로젝트라면 그 서비스의 콘솔에서 데스크톱 앱 클라이언트를 만들어 JSON을 내려받아 이 자리에 둡니다')
    if not p.is_file():
        raise LoginError(f'{title} 앱 신분증 파일 {where}이 없습니다 — 클래스룸에서 받은 ZIP을 다시 풀어 그 파일이 있는지 봅니다({mine}).')
    try:
        value = json.loads(p.read_text(encoding='utf-8-sig'))
    except ValueError as exc:
        raise LoginError(f'{where}:{getattr(exc, "lineno", "?")} — {title} 앱 신분증 파일이 JSON 꼴이 아닙니다({getattr(exc, "msg", exc)}).')
    inner = value.get('installed') or value.get('web') if isinstance(value, dict) else None
    if not isinstance(inner, dict) or not isinstance(inner.get('client_id'), str) or not inner['client_id'].strip():
        raise LoginError(f'{where}에 {title} 앱 신분증 값(installed 아래 client_id)이 없습니다 — {mine}.')
    secret = inner.get('client_secret') if isinstance(inner.get('client_secret'), str) and inner['client_secret'].strip() else None
    _secret(secret)
    return {'client_id': inner['client_id'].strip(), 'client_secret': secret.strip() if secret else None,
            'auth_method': 'client_secret_post' if secret else 'none', 'redirect_uris': None}


def _client(service, conf, found):
    """→ (클라이언트, 이번에 새로 등록했나)."""
    if _preset_kind(conf):
        return _preset(conf), False
    issuer, title = found['issuer'], conf['title']
    stored = _load(service, 'client')
    if stored and stored.get('issuer') == issuer:
        return stored, False
    endpoint = found['meta'].get('registration_endpoint')
    if not endpoint:
        raise LoginError(f'{title} 인증 서버에 프로그램을 등록하는 칸이 없습니다 — 이 서비스는 미리 받은 클라이언트 ID가 있어야 로그인할 수 있습니다.')
    if stored:
        _say(f'  이 PC에 둔 등록은 다른 인증 서버({stored.get("issuer")})의 것이라 {issuer}에 새로 등록합니다.')
    uris = [f'http://127.0.0.1:{port}/callback' for port in conf['ports']]
    asked = {'client_name': CLIENT_NAME, 'redirect_uris': uris, 'grant_types': ['authorization_code', 'refresh_token'],
             'response_types': ['code'], 'token_endpoint_auth_method': 'none', 'application_type': 'native'}
    status, _, body = _request(endpoint, asked)
    value = _json(body)
    if status not in (200, 201) or not isinstance(value, dict) or not isinstance(value.get('client_id'), str):
        raise LoginError(f'{title}에 이 실습 폴더를 등록하지 못했습니다({_oauth_error(status, value)[1]}) — 잠시 뒤 {_again(service)}을 다시 합니다.')
    method = value.get('token_endpoint_auth_method') or 'none'
    if method not in AUTH_METHODS:
        raise LoginError(f'{title}이 등록한 프로그램에 이 로그인 코드가 모르는 인증 방식({method})을 정했습니다 — 로그인을 멈춥니다.')
    _secret(value.get('client_secret'))
    client = {'issuer': issuer, 'client_id': value['client_id'], 'client_secret': value.get('client_secret'), 'auth_method': method,
              'redirect_uris': value.get('redirect_uris') or uris, 'registered_at': datetime.now().isoformat(timespec='seconds')}
    _save(service, 'client', client)
    return client, True


def _client_for(service, conf, record):
    """새로 받기 · 끊기에 쓸 클라이언트 — 토큰을 받을 때와 같은 것이어야 한다."""
    client = _preset(conf) if _preset_kind(conf) else _load(service, 'client')
    if not client or client.get('client_id') != record.get('client_id'):
        raise LoginError(f'{conf["title"]} 로그인에 쓴 프로그램 등록(클라이언트)이 이 PC에서 바뀌었거나 없어졌습니다 — {_again(service)}로 다시 로그인합니다.')
    return client


# ───────────── 3. 동의 화면에서 돌아오는 응답 받기 ─────────────
class _Catch(ThreadingHTTPServer):
    allow_reuse_address = False      # 다른 프로그램이 쓰는 포트를 함께 잡지 않는다
    daemon_threads = True

    def __init__(self, port):
        super().__init__(('127.0.0.1', port), _Answer)
        self.answer, self.got = None, threading.Event()

    def server_bind(self):           # HTTPServer.server_bind는 이름을 거꾸로 찾느라 몇 초씩 걸리기도 한다 — 이름은 필요 없다
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = '127.0.0.1', self.server_address[1]


class _Answer(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        parts = urllib.parse.urlsplit(self.path)
        if parts.path != '/callback':
            return self._page(404, '여기는 로그인 응답을 받는 자리입니다.')
        if not self.server.got.is_set():
            self.server.answer = urllib.parse.parse_qs(parts.query, keep_blank_values=True)
            self.server.got.set()
        self._page(200, '로그인 응답을 받았습니다. 이 창을 닫고 터미널로 돌아가 결과를 봅니다.')

    def _page(self, code, text):
        body = f'<!doctype html><meta charset="utf-8"><title>로그인</title><p style="font:18px sans-serif;margin:3em">{text}</p>'.encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)


def _listen(uris):
    """돌아올 자리를 연다 — 등록한 주소가 있으면 그 가운데 빈 포트, 없으면 아무 빈 포트."""
    ports = []
    for uri in uris or []:
        parts = urllib.parse.urlsplit(uri)
        if parts.scheme != 'http' or parts.hostname != '127.0.0.1' or parts.path != '/callback' or not parts.port:
            raise LoginError(f'등록에 적힌 돌아올 주소({uri})가 이 PC 안(http://127.0.0.1:<포트>/callback)이 아닙니다 — 로그인을 멈춥니다.')
        ports.append(parts.port)
    busy = []
    for port in ports or [0]:
        try:
            return _Catch(port)
        except OSError:
            busy.append(port)
    raise LoginError(f'로그인 응답을 받을 포트({", ".join(map(str, busy))})를 다른 프로그램이 쓰고 있습니다 — 다른 터미널에 띄워 둔 로그인이 있으면 '
                     '끄고 다시 합니다.')


def _pkce():
    verifier = urlsafe_b64encode(secrets.token_bytes(32)).rstrip(b'=').decode('ascii')
    challenge = urlsafe_b64encode(hashlib.sha256(verifier.encode('ascii')).digest()).rstrip(b'=').decode('ascii')
    _secret(verifier)
    return verifier, challenge


def _code_of(answer, found, state, conf, service):
    """돌아온 응답 → 코드. iss → state → error → code 차례로 본다(MCP 명세 「Authorization Response Validation」 · 노션 안내 5단계)."""
    title, again = conf['title'], _again(service)
    one = {}
    for key, values in answer.items():
        if len(values) != 1:
            raise LoginError(f'동의 화면에서 돌아온 응답에 {key} 값이 여러 개라 쓰지 않습니다 — {again}을 다시 합니다.')
        one[key] = values[0]
    refused = 'error' in one and 'code' not in one and one.get('state') == state      # 거절 응답에는 쓸 코드가 없다 — 구글은 여기에 iss를 붙이지 않는다(2026-12-19 실측)
    if 'iss' in one:
        if one['iss'] != found['issuer']:
            raise LoginError(f'돌아온 응답이 {title} 인증 서버({found["issuer"]})가 아닌 곳({one["iss"]})에서 왔다고 적혀 있어 쓰지 않습니다 — '
                             f'브라우저의 다른 로그인 창을 닫고 {again}을 다시 합니다.')
    elif found['meta'].get('authorization_response_iss_parameter_supported') is True and not refused:
        raise LoginError(f'돌아온 응답에 보낸 곳(iss)이 없습니다 — {title} 인증 서버는 늘 붙인다고 알렸으니 이 응답은 쓰지 않습니다. {again}을 다시 합니다.')
    if one.get('state') != state:
        raise LoginError('돌아온 응답이 이 로그인 요청과 맞지 않습니다(state가 다름) — 다른 곳에서 보낸 응답일 수 있어 쓰지 않습니다. '
                         f'브라우저의 다른 로그인 창을 닫고 {again}을 다시 합니다.')
    if 'error' in one:
        if one['error'] == 'access_denied':
            raise LoginError(f'{title} 동의 화면에서 동의하지 않았습니다 — 에이전트가 내 계정으로 닿게 하려면 {again}을 다시 하고 동의 화면에서 {_agree(conf, end=True)}.')
        desc = one.get('error_description')
        raise LoginError(f'{title} 인증 서버가 로그인을 거절했습니다({one["error"]}{": " + desc if desc else ""}) — {again}을 다시 하고, 같은 글이 '
                         '또 나오면 강사에게 이 글을 보입니다.')
    if not one.get('code'):
        raise LoginError(f'돌아온 응답에 코드가 없습니다 — {again}을 다시 합니다.')
    _secret(one['code'])
    return one['code']


# ───────────── 4 · 5. 토큰 ─────────────
def _token_call(endpoint, client, fields):
    """토큰 받는 곳에 보낸다 — 성공하면 토큰 응답, 거절되면 _Refused."""
    fields, headers = dict(fields), {}
    method = client.get('auth_method') or 'none'
    if method == 'client_secret_basic':
        pair = f'{urllib.parse.quote(client["client_id"], safe="")}:{urllib.parse.quote(client["client_secret"] or "", safe="")}'
        headers['Authorization'] = 'Basic ' + b64encode(pair.encode('utf-8')).decode('ascii')
    else:
        fields['client_id'] = client['client_id']
        if method == 'client_secret_post':
            fields['client_secret'] = client['client_secret']
    status, _, body = _request(endpoint, fields, headers, form=True)
    value = _json(body)
    if status == 200 and isinstance(value, dict) and isinstance(value.get('access_token'), str) and value['access_token']:
        _secret(value['access_token'], value.get('refresh_token'))
        if str(value.get('token_type', '')).lower() != 'bearer':
            raise _Refused('unsupported_token_type', f'토큰 종류가 Bearer가 아님({value.get("token_type")})')
        return value
    error, detail = _oauth_error(status, value)
    raise _Refused(error, detail)


def _lifetime(value):
    """토큰 응답의 expires_in(초) — 없으면 None(끝나는 때를 모른다: 서버가 물릴 때 renew로 새로 받는다)."""
    seconds = value.get('expires_in')
    if isinstance(seconds, str) and seconds.isdigit():
        seconds = int(seconds)
    return seconds if isinstance(seconds, (int, float)) and not isinstance(seconds, bool) and seconds > 0 else None


def _lasting(value):
    lifetime = _lifetime(value)
    return {'expires_at': time.time() + lifetime if lifetime else None, 'lifetime': lifetime}


def _fresh(record):
    """아직 새로 받지 않아도 되나 — 남은 시간이 REFRESH_MARGIN_S(수명이 그보다 짧은 토큰은 수명의 절반)보다 길다. 수명이 짧은 토큰을
    부를 때마다 새로 받지 않게 한다."""
    if record.get('expires_at') is None:
        return True
    margin = min(REFRESH_MARGIN_S, (record.get('lifetime') or 2 * REFRESH_MARGIN_S) / 2)
    return record['expires_at'] - time.time() > margin


def token(service, refresh=False):
    """접근 토큰 글 또는 None — 머리 설명 「다른 모듈」."""
    conf = _service(service)
    record = _load(service, 'token')
    if record is None:
        return None
    changed = _scope_change(conf, record)
    if changed:
        raise LoginError(changed)
    seen = record['access_token']
    if not refresh and _fresh(record):
        return seen
    with _Lock(service, conf):
        record = _load(service, 'token')                 # 잠금을 기다리는 사이 다른 실행이 새로 받았을 수 있다
        if record is None:
            return None
        if (record['access_token'] != seen or not refresh) and _fresh(record):
            return record['access_token']
        record = _refresh(service, conf, record)
        return record['access_token'] if record else None


def _refresh(service, conf, record):
    """리프레시 토큰으로 새로 받아 곧바로 저장한 기록 — 허가가 끝나 되살릴 수 없으면 까닭을 알리고 둔 토큰을 지운 뒤 None."""
    title = conf['title']
    if not record.get('refresh_token'):
        _remove(service, 'token')
        _say(f'{title} 로그인이 끝났습니다(새로 받을 수 없는 로그인) — 이 PC에 둔 토큰을 지웠습니다.')
        return None
    client = _client_for(service, conf, record)
    try:
        value = _token_call(record['token_endpoint'], client,
                            {'grant_type': 'refresh_token', 'refresh_token': record['refresh_token'], 'resource': record['resource']})
    except _Refused as refused:
        if refused.error == 'invalid_grant':             # 허가가 끝났다 — 되풀이하지 않는다(노션 「Handling invalid_grant」)
            _remove(service, 'token')
            _say(f'{title} 로그인이 끝났습니다(허가가 끊겼거나 기간이 지났습니다) — 이 PC에 둔 토큰을 지웠습니다.')
            return None
        if refused.error == 'invalid_client':
            _remove(service, 'token')
            if not _preset_kind(conf):
                _remove(service, 'client')
            _say(f'{title}이 이 PC의 프로그램 등록을 더는 받지 않습니다 — 둔 토큰' + ('' if _preset_kind(conf) else '과 등록') + '을 지웠습니다.')
            return None
        raise LoginError(f'{title} 토큰을 새로 받지 못했습니다({refused.detail}) — 둔 로그인은 그대로 두었습니다. 잠시 뒤 다시 합니다.')
    updated = dict(record) | {'access_token': value['access_token'],
                              'refresh_token': value.get('refresh_token') or record['refresh_token'],   # 새 것이 오면 곧바로 바꾼다(옛 것은 물러났다)
                              'scope': value.get('scope') or record.get('scope'), **_lasting(value),
                              'refreshed_at': datetime.now().isoformat(timespec='seconds')}
    _save(service, 'token', updated)
    return updated


def _scope_change(conf, record):
    """사람이 고른 범위(scopes_file)가 로그인할 때 청한 범위와 다르면 그 까닭 글, 같으면 None. 범위는 다시 로그인해야 바뀐다 — 옛 토큰으로 부르면
    새 범위가 드는 도구를 서버가 받지 않아, 무엇이 왜 안 되는지 모르는 채 막힌다."""
    if not conf.get('scopes_file'):
        return None
    want = sorted(_scopes_of(conf))
    if sorted(record.get('asked') or []) == want:
        return None
    return (f'{conf["title"]} 로그인 설정({conf["scopes_file"]})의 범위가 로그인할 때 청한 범위와 다릅니다 — 바꾼 범위는 다시 로그인해야 듭니다. '
            f'{_again(record["service"])}로 다시 로그인합니다.')


class _Lock:
    """한 서비스의 토큰을 한 번에 한 실행만 새로 받게 하는 잠금 파일(노션: 같은 허가를 동시에 새로 받지 않는다)."""
    def __init__(self, service, conf):
        self.path, self.title = HOME / service / 'refresh.lock', conf['title']

    def __enter__(self):
        _folder(self.path.parent)
        end = time.monotonic() + LOCK_WAIT_S
        while True:
            try:
                fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
                os.write(fd, str(os.getpid()).encode('ascii'))
                os.close(fd)
                return self
            except FileExistsError:
                try:
                    if time.time() - self.path.stat().st_mtime > LOCK_STALE_S:
                        self.path.unlink(missing_ok=True)       # 멈춘 실행이 남긴 잠금
                        continue
                except FileNotFoundError:
                    continue
                if time.monotonic() > end:
                    raise LoginError(f'다른 실행이 {self.title} 토큰을 새로 받는 중이라 {LOCK_WAIT_S}초를 기다렸지만 끝나지 않았습니다 — 그 실행이 끝났는지 '
                                     f'보고 다시 합니다(멈춘 실행이 없으면 {_show(self.path)}를 지웁니다).')
                time.sleep(0.1)

    def __exit__(self, *exc):
        self.path.unlink(missing_ok=True)


# ───────────── 두는 자리 ─────────────
def _folder(path):
    path.mkdir(parents=True, exist_ok=True)
    if os.name != 'nt':
        for p in (HOME.parent, HOME, path):
            if p.is_dir():
                os.chmod(p, 0o700)


def _dpapi(data, protect):
    """Windows DPAPI — 이 PC의 이 사용자 계정만 풀 수 있게 감싸거나(protect) 푼다."""
    import ctypes
    from ctypes import wintypes

    class Blob(ctypes.Structure):
        _fields_ = [('cbData', wintypes.DWORD), ('pbData', ctypes.POINTER(ctypes.c_char))]

    def blob(raw):
        buffer = ctypes.create_string_buffer(raw, len(raw))
        return Blob(len(raw), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_char))), buffer

    crypt32, kernel32 = ctypes.WinDLL('crypt32', use_last_error=True), ctypes.WinDLL('kernel32', use_last_error=True)
    fn = crypt32.CryptProtectData if protect else crypt32.CryptUnprotectData
    fn.argtypes = [ctypes.POINTER(Blob), ctypes.c_void_p, ctypes.POINTER(Blob), ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(Blob)]
    fn.restype = wintypes.BOOL
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    source, keep1 = blob(data)
    entropy, keep2 = blob(b'hyd-course-login')
    out = Blob()
    if not fn(ctypes.byref(source), None, ctypes.byref(entropy), None, None, 0x1, ctypes.byref(out)):    # 0x1 = 화면을 띄우지 않는다
        raise OSError(ctypes.get_last_error(), 'DPAPI')
    try:
        return ctypes.string_at(out.pbData, out.cbData)
    finally:
        kernel32.LocalFree(ctypes.cast(out.pbData, ctypes.c_void_p))


def _save(service, kind, value):
    """바꿔 쓰기는 한 번에(옛 파일 → 새 파일을 os.replace로) — 쓰다 멈춰도 반쯤 쓴 파일이 남지 않는다."""
    path = HOME / service / f'{kind}.json'
    try:
        _folder(path.parent)
        raw = json.dumps(value, ensure_ascii=False).encode('utf-8')
        wrapped = ({'protection': 'windows-dpapi', 'data': b64encode(_dpapi(raw, True)).decode('ascii')} if os.name == 'nt'
                   else {'protection': 'owner-only-file', 'data': value})
        temp = path.with_name(f'.{path.name}.{os.getpid()}.tmp')
        fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, 'O_BINARY', 0), 0o600)
        with os.fdopen(fd, 'wb') as f:
            f.write(json.dumps(wrapped, ensure_ascii=False, indent=1).encode('utf-8'))
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp, path)
    except OSError as exc:
        raise LoginError(f'로그인 정보를 {_show(path)}에 저장하지 못했습니다({type(exc).__name__}) — 그 폴더에 쓸 수 있는지 보고 {_again(service)}을 다시 합니다.')


def _load(service, kind):
    path = HOME / service / f'{kind}.json'
    if not path.is_file():
        return None
    fix = f'{_show(path)}를 지우고 {_again(service)}로 이 PC에서 다시 로그인합니다'
    try:
        wrapped = json.loads(path.read_text(encoding='utf-8'))
        protection = wrapped.get('protection')
        if os.name == 'nt' and protection == 'windows-dpapi':
            value = json.loads(_dpapi(b64decode(wrapped['data']), False).decode('utf-8'))
        elif os.name != 'nt' and protection == 'owner-only-file':
            if path.stat().st_mode & 0o077:
                raise LoginError(f'{_show(path)}를 다른 사용자도 읽을 수 있게 바뀌어 있어 이 로그인을 쓰지 않습니다 — {fix}.')
            value = wrapped['data']
        else:
            raise LoginError(f'{_show(path)}는 다른 PC나 다른 사용자 계정에서 만든 로그인 정보라 여기서 쓸 수 없습니다 — {fix}.')
    except (OSError, ValueError, KeyError, AttributeError) as exc:
        raise LoginError(f'{_show(path)}를 읽지 못했습니다({type(exc).__name__}) — {fix}.')
    if not isinstance(value, dict) or (kind == 'token' and not isinstance(value.get('access_token'), str)):
        raise LoginError(f'{_show(path)}의 꼴이 맞지 않습니다 — {fix}.')
    _secret(value.get('access_token'), value.get('refresh_token'), value.get('client_secret'))
    return value


def _remove(service, kind):
    (HOME / service / f'{kind}.json').unlink(missing_ok=True)


# ───────────── 로그인 · 로그아웃 ─────────────
def login(service):
    conf = _service(service)
    title = conf['title']
    try:
        before = _load(service, 'token')
    except LoginError:
        before = True                                    # 풀 수 없는 옛 로그인 — 새 로그인이 덮는다
    _say(f'{title} 로그인을 시작합니다 — 서버 {conf["url"]}' + ('(이미 있던 로그인은 이 로그인으로 바꿉니다)' if before else ''))
    found = _discover(conf)
    client, registered = _client(service, conf, found)
    if registered:
        _say(f'  이 PC에서 처음 연결하는 것이라 {title}에 이 실습 폴더를 한 번 등록했습니다 — 다음 로그인부터는 이 등록을 그대로 씁니다.')
    catch = _listen(client.get('redirect_uris'))
    redirect = f'http://127.0.0.1:{catch.server_address[1]}/callback'
    verifier, challenge = _pkce()
    state = secrets.token_urlsafe(32)
    params = {'response_type': 'code', 'client_id': client['client_id'], 'redirect_uri': redirect, 'state': state,
              'code_challenge': challenge, 'code_challenge_method': 'S256', 'resource': found['resource']}
    if found['scope']:
        params['scope'] = found['scope']
    params |= conf.get('authorize_params') or {}
    endpoint = found['meta']['authorization_endpoint']
    url = endpoint + ('&' if '?' in endpoint else '?') + urllib.parse.urlencode(params)
    threading.Thread(target=catch.serve_forever, daemon=True).start()
    try:
        _say(f'브라우저에 {title} 동의 화면을 띄웁니다 — 내 계정으로 로그인하고, 무엇을 허용하는지 읽은 뒤 {_agree(conf)} 이 터미널로 '
             f'돌아옵니다({_span(WAIT_S)} 안에).')
        _say(f'  브라우저가 뜨지 않으면 이 주소를 브라우저 주소 칸에 붙여 넣습니다:\n  {url}')
        try:
            OPEN_BROWSER(url)
        except webbrowser.Error as exc:
            _say(f'  브라우저를 띄우지 못했습니다({exc}) — 위 주소를 브라우저에 붙여 넣습니다.')
        if not catch.got.wait(WAIT_S):
            raise LoginError(f'{_span(WAIT_S)} 안에 동의 화면에서 돌아온 응답이 없습니다 — 브라우저에서 동의했는지 보고 {_again(service)}을 다시 합니다.')
        answer = catch.answer
    finally:
        catch.shutdown()
        catch.server_close()
    code = _code_of(answer, found, state, conf, service)
    try:
        value = _token_call(found['meta']['token_endpoint'], client,
                            {'grant_type': 'authorization_code', 'code': code, 'redirect_uri': redirect,
                             'code_verifier': verifier, 'resource': found['resource']})
    except _Refused as refused:
        raise LoginError(f'{title} 인증 서버가 토큰을 내주지 않았습니다({refused.detail}) — {_again(service)}을 다시 하고, 같은 글이 또 나오면 '
                         '강사에게 이 글을 보입니다.')
    record = {'service': service, 'resource': found['resource'], 'issuer': found['issuer'],
              'token_endpoint': found['meta']['token_endpoint'], 'revocation_endpoint': found['meta'].get('revocation_endpoint'),
              'client_id': client['client_id'], 'access_token': value['access_token'], 'refresh_token': value.get('refresh_token'),
              'scope': value.get('scope') or found['scope'], **_lasting(value),
              'workspace_name': value.get('workspace_name'),       # 노션은 첫 토큰 응답에만 누가 · 어느 워크스페이스로 이었는지를 싣는다
              'asked': (found['scope'] or '').split(),               # 청한 범위 — 사람이 고른 범위가 바뀌었는지 token()이 본다
              'logged_in_at': datetime.now().isoformat(timespec='seconds')}
    _save(service, 'token', record)
    where = record['workspace_name']
    _say(f'{title}에 로그인했습니다' + (f' — 워크스페이스 「{where}」' if where else '') + '.')
    if _scopes_of(conf):                                     # 사람이 고른 범위 — 서비스가 실제로 허용한 것을 보인다(일부만 허용할 수도 있다)
        granted = (record['scope'] or '').split()
        _say('  허용된 범위: ' + (' · '.join(_short_scope(x) for x in granted) or '(서비스가 알리지 않음)'))
        missing = [x for x in record['asked'] if granted and x not in granted]
        if missing:
            _say('  동의 화면에서 고르지 않은 줄이 있습니다: ' + ' · '.join(_short_scope(x) for x in missing) + f' — 그 줄이 있어야 되는 일을 할 수 없습니다. '
                 f'{_again(service)}을 다시 치고, 동의 화면의 줄을 모두 고른 뒤 {_agree(conf, end=True)}.')
    until = (f'접근 토큰은 {_when(record["expires_at"])}까지이고, ' if record['expires_at'] else '')
    after = '그 뒤에는 에이전트가 알아서 새로 받습니다.' if record['refresh_token'] else f'끝나면 {_again(service)}로 다시 로그인합니다.'
    _say(f'  이 로그인은 {_show(HOME / service)}에 두었습니다(랩 폴더 밖, 이 PC의 내 계정만 열 수 있게). {until}{after}')
    return 0


def logout(service):
    conf = _service(service)
    title = conf['title']
    with _Lock(service, conf):
        try:
            record = _load(service, 'token')
        except LoginError as exc:
            _remove(service, 'token')
            _say(f'이 PC에 둔 {title} 토큰을 지웠습니다. 다만 그 파일을 풀 수 없어 {title}에 허가를 끊어 달라고 알리지 못했습니다({exc.message}) — '
                 f'{title} 설정의 연결 목록에서 직접 끊습니다.')
            return 1
        if record is None:
            _say(f'{title}에는 로그인돼 있지 않습니다 — 이 PC에 지울 토큰이 없습니다.')
            return 0
        problem = None
        endpoint = record.get('revocation_endpoint')
        if not endpoint:
            problem = f'{title} 인증 서버에 로그인을 끊는 칸이 없습니다'
        else:
            kind = 'refresh_token' if record.get('refresh_token') else 'access_token'
            try:
                client = _client_for(service, conf, record)
                fields, headers = {'token': record[kind], 'token_type_hint': kind}, {}
                if client.get('auth_method') == 'client_secret_basic':
                    pair = f'{urllib.parse.quote(client["client_id"], safe="")}:{urllib.parse.quote(client["client_secret"] or "", safe="")}'
                    headers['Authorization'] = 'Basic ' + b64encode(pair.encode('utf-8')).decode('ascii')
                else:
                    fields['client_id'] = client['client_id']
                    if client.get('auth_method') == 'client_secret_post':
                        fields['client_secret'] = client['client_secret']
                status, _, body = _request(endpoint, fields, headers, form=True)
                if status != 200:
                    problem = f'{title}이 허가 끊기 요청에 {_oauth_error(status, _json(body))[1]}로 답했습니다'
            except LoginError as exc:
                problem = exc.message
        _remove(service, 'token')
    if problem:
        _say(f'이 PC에 둔 {title} 토큰을 지웠습니다. 다만 {problem} — {title} 쪽 허가가 남아 있을 수 있으니 {title} 설정의 연결 목록에서 직접 끊습니다.')
        return 1
    _say(f'{title}에서 로그아웃했습니다 — {title}에 이 로그인의 허가를 끊어 달라고 알렸고, 이 PC에 둔 토큰을 지웠습니다. '
         f'다시 쓰려면 {_again(service)}.')
    return 0


def signed_in(service):
    """이 PC에 그 서비스의 토큰이 있는가(풀 수 없는 것도 있는 것으로 본다)."""
    try:
        return _load(service, 'token') is not None
    except LoginError:
        return True


def lacking(service):
    """로그인할 때 청했지만 동의 화면에서 허용하지 않은 범위의 짧은 이름들(구글은 줄마다 고를 수 있다)."""
    record = _load(service, 'token') or {}
    granted = (record.get('scope') or '').split()
    return [_short_scope(x) for x in record.get('asked') or [] if granted and x not in granted]


def forget(service):
    """허가가 서비스 쪽에서 이미 끊긴 로그인의 토큰을 이 PC에서 지운다(서비스에는 알리지 않는다)."""
    _remove(service, 'token')


def lab_services():
    """이 랩에서 사람이 로그인하는 서비스 — 설정의 서버들이 쓰는 것(auth). 설정을 읽을 수 없거나 서버를 아직 적지 않았으면 표 전체. 다른 명령이 대신 로그인하는
    서비스(표에 again이 있는 것 — 연습 자료 넣기)는 빼서, 그 명령이 하는 뒷정리(허가 거두기) 없이 로그인만 남지 않게 한다."""
    mine = [n for n, c in SERVICES.items() if not c.get('again')]
    try:
        from app.utils import mcp_client
        used = {s.get('auth') for s in mcp_client.configured().values()}
    except A.Stop:                                   # 설정이 깨졌어도 로그인은 할 수 있어야 한다 — 까닭은 그 설정을 쓰는 명령이 알린다
        used = set()
    return [n for n in mine if n in used] or mine


def status_lines():
    lines = []
    for name, conf in ((n, SERVICES[n]) for n in lab_services()):
        try:
            record = _load(name, 'token')
        except LoginError as exc:
            lines.append(f'  {name:<8} {conf["title"]} — 둔 로그인을 쓸 수 없음: {exc.message}')
            continue
        if record is None:
            lines.append(f'  {name:<8} {conf["title"]} — 로그인 안 됨(python run.py login {name})')
            continue
        where = f'워크스페이스 「{record["workspace_name"]}」, ' if record.get('workspace_name') else ''
        until = f'접근 토큰 {_when(record["expires_at"])}까지' if record.get('expires_at') else '접근 토큰 끝나는 때를 서버가 알리지 않음'
        scopes = f'범위 {" · ".join(_short_scope(x) for x in (record.get("scope") or "").split())}, ' if conf.get('scopes_file') and record.get('scope') else ''
        lines.append(f'  {name:<8} {conf["title"]} — 로그인됨({where}{scopes}{until}' + (', 끝나면 알아서 새로 받음)' if record.get('refresh_token') else ')'))
        try:
            changed = _scope_change(conf, record)
        except LoginError as exc:
            changed = exc.message
        if changed:
            lines.append(f'           {changed}')
    return lines


# ───────────── 확장 자리(lab_agent 머리 설명 「확장」) ─────────────
def command_login(args):
    if not args.targets:
        _say('로그인할 수 있는 서비스(python run.py login <서비스>):')
        for line in status_lines():
            _say(line)
        return 0
    if len(args.targets) != 1:
        raise LoginError('login에는 서비스 하나를 줍니다(예: python run.py login notion).')
    name = args.targets[0]
    if (SERVICES.get(name) or {}).get('again'):
        raise LoginError(f'「{name}」은 따로 로그인하지 않습니다 — {SERVICES[name]["again"]} 명령이 로그인부터 허가 거두기까지 함께 합니다.')
    if name in SERVICES and name not in lab_services():
        raise LoginError(f'이 랩은 {SERVICES[name]["title"]}에 로그인하지 않습니다 — 이 랩에서 로그인하는 서비스: {", ".join(lab_services())}.')
    return login(name)


def command_logout(args):
    if len(args.targets) != 1:
        raise LoginError(f'logout에는 서비스 하나를 줍니다(예: python run.py logout notion). 있는 서비스: {", ".join(SERVICES)}.')
    return logout(args.targets[0])


COMMANDS = {'login': ('브라우저로 그 서비스에 로그인해, 에이전트가 내 계정으로 그 서버에 닿게 한다', command_login, 'args'),
            'logout': ('그 서비스의 로그인 허가를 끊고 이 PC에 둔 토큰을 지운다', command_logout, 'args')}
