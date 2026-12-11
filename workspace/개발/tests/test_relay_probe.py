"""강의 중계 확인(scripts/relay_probe.py) — process 관문이 실제로 가는 주소(LLM_RELAY_URL)와 머리글로 묻고, 결과를 학생 말로 낸다.

규칙(정답의 출처):
  · 주소는 관문의 규칙 그대로(it/process/procsvc/course_model.py relay_url — https, 또는 이 PC 안 loopback 의 http,
    사용자 정보 · 쿼리 · 조각 없음). 아니면 묻지 않고 실패.
  · 묻는 길: 기본 GET <주소>/v1/models(키가 받아들여지고 수업 모델이 목록에 있는가), --call 이면 POST <주소>/v1/messages(관문이 부르는 길).
    머리글 x-api-key 는 관문과 같다.
  · 4xx 는 바로 판정(학생이 할 일이 다르다) — 종류는 관문의 course_model.classify_relay(응답 번호가 아니라 글), 문장은 course_ledger.REASONS.
    네트워크 · 5xx 는 세 번까지 다시 묻고 「닿지 않음」.
  · 묻는 클라이언트는 관문의 것(course_model.relay_client)이다 — 믿는 인증서 · 프록시 설정이 같아, 실제 AI 호출이 실패하는 망에서는
    확인도 실패한다(2026-11-17 클라우드 VM: urllib 로 재던 확인은 컨테이너 환경의 인증서를 믿어 통과, 실제 AI 호출은 모두 relay_failed).
    인증서 확인 실패는 다시 묻지 않고, 관문과 같은 코드(relay_untrusted — course_model.transport_refusal)와 같은 문장(course_ledger.REASONS).
  · 키 없음은 묻지 않는다. 키는 출력에 나오지 않는다.
강의 중계(LiteLLM)는 바깥이라 conftest 의 FakeRelay(로컬 포트)로 대신한다(유료 중계를 부르지 않는다). 다시 서명하는 망은 시험이 만든
인증 기관으로 서명한 인증서를 내는 HTTPS FakeRelay 로 대신한다.
"""
import json

import pytest

import relay_probe
from conftest import FakeRelay
from procsvc.course_ledger import REASONS
from test_course_model import call, claimed, code_of, gateway, permit

KEY = 'sk-test-key'


@pytest.fixture
def asked():
    """(plan, call, model) → 확인 결과. 이름이 relay 가 아닌 것은 conftest 의 실제 묶음(관문)이 쓰는 session relay 를 가리지 않으려고."""
    fake = FakeRelay()

    def run(plan, *, call=False, model='coding'):
        fake.plan(plan)
        return relay_probe.ask(fake.url, KEY, model, call=call, sleep=lambda s: None, timeout=5)
    run.seen = lambda: [(r['method'], r['path'], r['headers'].get('x-api-key')) for r in fake.requests]
    yield run
    fake.server.shutdown()


MODELS = {'data': [{'id': 'coding'}, {'id': 'other'}]}


@pytest.mark.parametrize('plan, ok, code, words', [
    ([(200, MODELS)], True, 'listed', '연결됨'),
    ([(200, {'data': [{'id': 'other'}]})], False, 'model', '수업 모델(coding)을 쓸 수 없습니다'),
    ([(401, {'error': 'bad key'})], False, 'relay_auth', REASONS['relay_auth'].text),
    ([(403, {'error': 'blocked'})], False, 'relay_auth', REASONS['relay_auth'].text),
    ([(404, {'error': 'no route'})], False, 'relay_address', 'AI 중계 서버의 주소가 맞지 않습니다'),
    ([(400, {'error': 'bad request'})], False, 'relay_rejected', REASONS['relay_rejected'].text + ' (응답 400)'),
    ([(429, {'error': 'budget'})], False, 'relay_budget', REASONS['relay_budget'].text),
    # 2026-11-23 새 강의 중계(LiteLLM v1.106.6)의 실제 답 둘 — 422 를 세 번 다시 묻고 「닿지 않습니다 · 인터넷 연결을 확인」이라 했다(까닭은 키 한도)
    ([(422, {'error': {'message': 'Budget has been exceeded! Current cost: 0.0, Max budget: 0', 'type': 'budget_exceeded'}})],
     False, 'relay_budget', REASONS['relay_budget'].text),
    ([(403, {'error': {'message': 'coding is not available for this API key, or the model name is invalid'}})],
     False, 'relay_model', REASONS['relay_model'].text),
    ([(429, {'error': {'message': 'Rate limit reached for coding'}})], False, 'relay_busy', REASONS['relay_busy'].text),
    ([(502, {}), (502, {}), (200, MODELS)], True, 'listed', '연결됨'),       # 중계가 쉬다 깨어날 때 — 세 번째에 닿는다
    ([(500, {}), (500, {}), (500, {})], False, 'unreachable', '닿지 않습니다'),
])
def test_중계_답에_따라_학생이_할_일을_말한다(asked, plan, ok, code, words):
    out = asked(plan)
    assert (out['ok'], out['code']) == (ok, code) and words in out['message']
    assert KEY not in json.dumps(out, ensure_ascii=False)


def test_관문과_같은_길_같은_머리글로_묻는다(asked):
    asked([(200, MODELS)])
    assert asked.seen() == [('GET', '/v1/models', KEY)]


@pytest.mark.parametrize('body, ok', [
    ({'content': [{'type': 'text', 'text': 'OK'}]}, True),
    ({'content': []}, False),
])
def test_실제로_한_번_묻기는_관문이_부르는_메시지_길로_간다(asked, body, ok):
    out = asked([(200, body)], call=True)
    assert out['ok'] is ok and asked.seen()[-1][:2] == ('POST', '/v1/messages')


def test_관문이_받지_않는_주소는_묻지_않고_실패한다():
    """주소 규칙의 정본 · 표는 관문(course_model.relay_url — test_course_model)에 있다. 점검은 그 규칙을 그대로 쓰는지만 본다."""
    assert relay_probe.url_problem('http://relay.example.com') is not None and relay_probe.url_problem('https://relay.example.com') is None


@pytest.mark.parametrize('environ, code', [
    ({}, 'no-key'),
    ({'LLM_API_KEY': '  '}, 'no-key'),
    ({'LLM_API_KEY': KEY, 'LLM_RELAY_URL': 'http://insecure'}, 'url'),
])
def test_키나_주소가_틀리면_중계를_부르지_않고_1로_끝난다(capsys, environ, code):
    assert relay_probe.main(['relay_probe.py'], environ=environ) == 1
    out = json.loads(capsys.readouterr().out)
    assert out['code'] == code and not out['ok']


# ---------------------------------------------------------------- 관문과 같은 클라이언트: 실제 AI 호출과 같은 결과
def certificates(folder, host='127.0.0.1'):
    """시험용 인증 기관 하나와 그 기관이 127.0.0.1 에 서명한 서버 인증서 — (기관 인증서 파일, 서버 인증서 파일, 서버 키 파일).
    학교 · 회사 보안 장비가 바깥 HTTPS 를 다시 서명할 때 PC가 받는 인증서 자리다."""
    import ipaddress
    from datetime import datetime, timedelta, timezone

    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

    now = datetime.now(timezone.utc)
    def build(subject, issuer, public, signer, *extensions):
        builder = (x509.CertificateBuilder().subject_name(subject).issuer_name(issuer).public_key(public)
                   .serial_number(x509.random_serial_number()).not_valid_before(now - timedelta(minutes=5)).not_valid_after(now + timedelta(days=1))
                   .add_extension(x509.SubjectKeyIdentifier.from_public_key(public), critical=False))
        for extension, critical in extensions:
            builder = builder.add_extension(extension, critical=critical)
        return builder.sign(signer, hashes.SHA256())
    usage = dict(content_commitment=False, data_encipherment=False, key_agreement=False, encipher_only=False, decipher_only=False)
    ca_key, server_key = ec.generate_private_key(ec.SECP256R1()), ec.generate_private_key(ec.SECP256R1())
    ca_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, 'hyd test re-signing CA')])
    ca = build(ca_name, ca_name, ca_key.public_key(), ca_key, (x509.BasicConstraints(ca=True, path_length=0), True),
               (x509.KeyUsage(digital_signature=False, key_encipherment=False, key_cert_sign=True, crl_sign=True, **usage), True))
    server = build(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, host)]), ca_name, server_key.public_key(), ca_key,
                   (x509.BasicConstraints(ca=False, path_length=None), True),
                   (x509.KeyUsage(digital_signature=True, key_encipherment=False, key_cert_sign=False, crl_sign=False, **usage), True),
                   (x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), False),
                   (x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), False),
                   (x509.SubjectAlternativeName([x509.DNSName(host)] if not host.replace('.', '').isdigit()
                                                else [x509.IPAddress(ipaddress.ip_address(host))]), False))
    paths = folder / 'ca.pem', folder / 'server.pem', folder / 'server.key'
    paths[0].write_bytes(ca.public_bytes(serialization.Encoding.PEM))
    paths[1].write_bytes(server.public_bytes(serialization.Encoding.PEM))
    paths[2].write_bytes(server_key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    return tuple(str(p) for p in paths)


@pytest.fixture
def resigned_relay(tmp_path):
    """시험 인증 기관이 서명한 인증서로 HTTPS 를 받는 강의 중계 대역 — (기관 인증서 파일, 대역)."""
    ca, cert, key = certificates(tmp_path)
    fake = FakeRelay(tls=(cert, key))
    yield ca, fake
    fake.server.shutdown()


def probe_in_own_process(url, ca, trusted_by):
    """강의 중계 확인을 실제처럼 따로 뜬 파이썬 프로세스에서 돌린다(컨테이너 안의 `python -`). 환경의 SSL_CERT_FILE 은 프로세스가 처음
    인증서를 읽을 때 정해지므로(이미 돈 시험 프로세스에서 바꾸면 OpenSSL 이 따르지 않는다) 새 프로세스로 잰다."""
    import os
    import subprocess
    import sys
    env = {k: v for k, v in os.environ.items() if k not in ('SSL_CERT_FILE', 'SSL_CERT_DIR')}
    env['PYTHONPATH'] = os.pathsep.join(p for p in sys.path if p)
    trust = ''
    if trusted_by == 'environment':
        env['SSL_CERT_FILE'] = ca
    else:
        trust = f'import certifi; certifi.where = lambda: {ca!r}\n'
    code = (trust + 'import json, relay_probe\n'
            f'print(json.dumps(relay_probe.ask({url!r}, {KEY!r}, "coding", call=True, sleep=lambda s: None, timeout=5)))')
    done = subprocess.run([sys.executable, '-c', code], env=env, capture_output=True, text=True, timeout=120)
    assert done.returncode == 0, done.stderr[-2000:]
    return json.loads(done.stdout.strip().splitlines()[-1])


@pytest.mark.parametrize('trusted_by, works', [
    ('environment', False),     # 컨테이너 환경(SSL_CERT_FILE)만 그 기관을 믿는다 — 이 VM 이 그랬다. 관문은 믿지 않는다
    ('gateway', True),          # 관문이 믿는 인증서 묶음(certifi)에 그 기관이 있다 — 환경은 믿지 않는다
], ids=['환경만_믿음', '관문이_믿음'])
def test_강의_중계_확인은_관문과_같은_인증서를_믿어_실제_AI_호출과_같은_결과를_낸다(course, resigned_relay, monkeypatch, trusted_by, works):
    import certifi
    ca, fake = resigned_relay
    monkeypatch.delenv('SSL_CERT_DIR', raising=False)
    if trusted_by == 'environment':
        monkeypatch.setenv('SSL_CERT_FILE', ca)
    else:
        monkeypatch.delenv('SSL_CERT_FILE', raising=False)
        monkeypatch.setattr(certifi, 'where', lambda: ca)
    client = gateway(course, LLM_RELAY_URL=fake.url)
    real = call(client, permit(client, claimed(course)).json()['token'])              # 실제 AI 호출(관문 → 강의 중계)
    out = probe_in_own_process(fake.url, ca, trusted_by)
    assert (real.status_code == 200) is works and out['ok'] is works
    if not works:                       # 둘 다 「닿지 않음 · 잠시 뒤 다시」가 아니라 그 까닭 · 할 일 — 같은 코드, 같은 문장(사유 표 한 곳)
        said = REASONS['relay_untrusted'].text
        assert (code_of(real), real.headers['x-should-retry']) == ('relay_untrusted', 'false') and real.json()['error']['message'].endswith(said)
        assert out['code'] == 'relay_untrusted' and out['message'].startswith(said)


# ---------------------------------------------------------------- 프록시로만 바깥에 나가는 망(학교 · 회사)
PROXY_ENV = ('HTTPS_PROXY', 'HTTP_PROXY', 'ALL_PROXY', 'NO_PROXY', 'https_proxy', 'http_proxy', 'all_proxy', 'no_proxy')


class ConnectProxy:
    """CONNECT 만 받는 작은 프록시 — 학교 · 회사망의 바깥 출입구 자리. 이름 풀이(hosts)는 프록시만 안다: PC 는 relay.test 를 풀 수 없고,
    프록시를 거쳐야만 닿는다. 받은 터널(호스트:포트)을 남긴다."""

    def __init__(self, hosts):
        import socket
        import socketserver
        import threading
        proxy, self.tunnels = self, []

        def pipe(a, b):
            try:
                while chunk := a.recv(65536):
                    b.sendall(chunk)
            except OSError:
                pass
            finally:
                for end in (a, b):
                    try:
                        end.shutdown(socket.SHUT_RDWR)
                    except OSError:
                        pass

        class Handler(socketserver.BaseRequestHandler):
            def handle(self):
                head = b''
                while b'\r\n\r\n' not in head:
                    chunk = self.request.recv(1)
                    if not chunk:
                        return
                    head += chunk
                method, target = head.decode('latin-1').split()[:2]
                if method != 'CONNECT':
                    self.request.sendall(b'HTTP/1.1 405 Method Not Allowed\r\n\r\n')
                    return
                host, port = target.rsplit(':', 1)
                proxy.tunnels.append(target)
                upstream = socket.create_connection((hosts.get(host, host), int(port)), timeout=10)
                self.request.sendall(b'HTTP/1.1 200 Connection established\r\n\r\n')
                back = threading.Thread(target=pipe, args=(upstream, self.request), daemon=True)
                back.start()
                pipe(self.request, upstream)
                back.join(10)

        self.server = socketserver.ThreadingTCPServer(('127.0.0.1', 0), Handler)
        self.server.daemon_threads = True
        self.url = f'http://127.0.0.1:{self.server.server_address[1]}'
        threading.Thread(target=self.server.serve_forever, daemon=True).start()


def test_프록시로만_바깥에_나가는_PC_에서도_관문은_표준_프록시_설정을_따라_강의_중계에_닿는다(tmp_path, monkeypatch):
    """2026-12-11 전수 점검(남은일 「포털 개편이 남긴 물음」 ①): 관문의 클라이언트가 trust_env=False 로 프록시 설정까지 무시해, 바깥으로
    프록시를 거쳐야만 나가는 학교 · 회사망 PC 에서는 실제 AI 호출이 모두 닿지 않았다. 강의 중계 확인과 관문은 한 클라이언트(relay_client)라
    확인으로 잰다. 인증서는 여전히 관문이 믿는 묶음(certifi)만 — 환경 인증서는 위 시험이 잰다."""
    import certifi
    ca, cert, key = certificates(tmp_path, host='relay.test')
    fake, proxy = FakeRelay(tls=(cert, key)), ConnectProxy({'relay.test': '127.0.0.1'})
    try:
        monkeypatch.setattr(certifi, 'where', lambda: ca)
        for name in PROXY_ENV:
            monkeypatch.delenv(name, raising=False)
        url = f'https://relay.test:{fake.server.server_address[1]}'
        ask = lambda: relay_probe.ask(url, KEY, 'coding', call=True, sleep=lambda s: None, timeout=5)   # noqa: E731
        assert ask()['ok'] is False and not proxy.tunnels and not fake.requests, '프록시 없이는 이 PC 가 relay.test 에 닿을 수 없다'
        monkeypatch.setenv('HTTPS_PROXY', proxy.url)
        out = ask()
        assert out['ok'] is True, out
        assert proxy.tunnels == [f'relay.test:{fake.server.server_address[1]}']
        assert [(r['method'], r['path'], r['headers'].get('x-api-key')) for r in fake.requests] == [('POST', '/v1/messages', KEY)]
    finally:
        fake.server.shutdown()
        proxy.server.shutdown()


def test_이_PC_안_중계는_프록시_설정이_있어도_프록시를_거치지_않는다(asked, monkeypatch):
    """프록시를 따르게 한 뒤에도 loopback 중계(이 PC 안 — 시험 · 개발)는 바로 간다: 닿지 않는 프록시가 적혀 있어도 묻기가 된다."""
    for name in PROXY_ENV:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv('HTTP_PROXY', 'http://127.0.0.1:9')
    monkeypatch.setenv('HTTPS_PROXY', 'http://127.0.0.1:9')
    monkeypatch.setenv('ALL_PROXY', 'http://127.0.0.1:9')
    out = asked([(200, {'data': [{'id': 'coding'}]})])
    assert out['ok'] is True, out


def test_컨테이너에_프록시가_들어와도_내부_호출은_compose_의_NO_PROXY_로_프록시를_거치지_않는다(tmp_path):
    """학교 · 회사망 PC 에서 Docker 가 컨테이너에 HTTP(S)_PROXY 를 넣은 경우(닿지 않는 프록시로 대신): 강의 중계 확인의 process 조회(urllib)와
    서비스 사이 호출(httpx 기본 클라이언트)이 compose 의 우회 목록(x-no-proxy) 없이는 프록시로 가 실패하고, 있으면 바로 간다. urllib 은 프로세스가
    처음 열 때 프록시 값을 정해 두므로(전역 opener) 따로 뜬 프로세스로 잰다 — 컨테이너 안 명령이 그렇게 돈다."""
    import os
    import subprocess
    import sys
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    import yaml
    from conftest import ROOT

    class Process(BaseHTTPRequestHandler):
        def do_GET(self):
            body = json.dumps({'model': 'coding'}).encode()
            self.send_response(200)
            self.send_header('content-type', 'application/json')
            self.send_header('content-length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    server = ThreadingHTTPServer(('127.0.0.1', 0), Process)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{server.server_address[1]}'
    value = yaml.safe_load((ROOT / 'compose.yaml').read_text(encoding='utf8'))['x-no-proxy']
    code = ('import json, httpx, relay_probe\n'
            'out = {}\n'
            'for name, call in (("urllib", lambda: relay_probe.course_model(URL, timeout=3)), '
            '("httpx", lambda: httpx.get(URL + "/api/course-access", timeout=3).json()["model"])):\n'
            '    try:\n        out[name] = call()\n    except Exception as exc:\n        out[name] = type(exc).__name__\n'
            'print(json.dumps(out))\n').replace('URL', repr(url))
    try:
        def run(no_proxy):
            env = {k: v for k, v in os.environ.items() if k not in PROXY_ENV}
            env.update(HTTP_PROXY='http://127.0.0.1:9', HTTPS_PROXY='http://127.0.0.1:9', PYTHONPATH=os.pathsep.join(p for p in sys.path if p))
            if no_proxy:
                env.update(NO_PROXY=value, no_proxy=value)
            done = subprocess.run([sys.executable, '-c', code], env=env, capture_output=True, text=True, timeout=60)
            assert done.returncode == 0, done.stderr[-2000:]
            return json.loads(done.stdout.strip().splitlines()[-1])
        without, with_list = run(False), run(True)
        assert without['urllib'] != 'coding' and without['httpx'] != 'coding', without     # 프록시로 가 닿지 못함 — 잰 것이 실제 프록시 길이다
        assert with_list == {'urllib': 'coding', 'httpx': 'coding'}, with_list
    finally:
        server.shutdown()

