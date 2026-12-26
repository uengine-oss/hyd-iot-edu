"""도커 없이 흐름 화면이 정말로 도는 포털을 이 PC 안에 띄운다 — 진짜 포털이 비기 전에, 흐름을 가져와 단계를 정하고 등록 · 배포하는 절을 미리 리허설할 때 쓴다.
화면은 it/portal/www 그대로이고 답은 실제 서버 코드(workspace/개발/tests/memory_flows)가 낸다. 처리 건 · 설비 · 알림은 없다(빈 답) — 고장 내기 · 승인 · 진행 상황 절은 여기서 못 돌고, 홈 화면에는 「NaN」 · 「읽기 실패」가 보인다.
띄우기(저장소 루트, 창 하나를 차지한다): PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1 .venv314/Scripts/python.exe workspace/강의제작/제작도구/촬영/bpmn/촬영도구/메모리포털.py [포트 18188] [만든 에이전트 이름 …]
  에이전트 이름을 주면 앞 편에서 만들어 둔 것으로 치고 그 이름을 고를 수 있게 한다(단계의 「누가 맡나요?」 — 예: 18190 "내 인계안 에이전트").
  포트는 진짜 포털(8088 · 18088)과 다르게 준다. 켤 때마다 처음 상태(가져온 흐름 없음)라, 처음부터 다시 돌리려면 껐다 켠다. 끄기는 Ctrl+C, 뒤에서 띄웠으면 그 번호로 끈다(파이썬이 자식을 하나 더 띄우니 포트가 비었는지 본다)
리허설(촬영도구 폴더): HYD_PORTAL=http://127.0.0.1:18188/ SEAT=<자리> TAKE_SHOTS=1 bash rec.sh rehearse <이름> <편> <구간,…>"""
import json, mimetypes, re, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
R = Path(__file__).resolve().parents[6]; sys.path[:0] = [str(R / 'workspace/개발/tests'), str(R / 'it/process'), str(R / 'common')]
import memory_flows
from urllib.parse import parse_qs
from 목록대역 import page as 목록쪽
class 끼움: setattr = staticmethod(setattr)
P = memory_flows.portal(끼움); 만든 = sys.argv[2:]; WWW = R / 'it/portal/www'; 빈목록 = ('todolist', 'instances', 'notices', 'incidents', 'patterns', '/api/agents'); 잠금 = threading.Lock()
for k, 이름 in enumerate(만든): P.repo.users.append({'id': f'agent:made-{k}', 'username': 이름, 'role': 'agent', 'is_agent': True, 'agent_type': 'agent', 'goal': None, 'tools': 'neo4j,enterprise,hyd-dmn', 'tenant_id': memory_flows.TENANT})


class 답(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def 보냄(s, 상태, 몸=b'', 꼴='application/json'):
        s.send_response(상태); s.send_header('Content-Type', 꼴); s.send_header('Content-Length', str(len(몸))); s.send_header('Cache-Control', 'no-store'); s.end_headers(); s.wfile.write(몸)

    def 처리(s):
        길, _, 물음 = s.path.partition('?'); n = int(s.headers.get('Content-Length') or 0); 몸 = json.loads(s.rfile.read(n)) if n else None
        if not 길.startswith('/svc/'):
            f = (WWW / (길.lstrip('/') or 'index.html')).resolve()
            if f.name == 'index.html': return s.보냄(200, f.read_bytes().replace(b'</head>', f'<script>window.HYD_PORTS_RAW="{바깥포트}";</script></head>'.encode()), 'text/html; charset=utf-8')      # 바깥 도구(Neo4j · Grafana …)의 켜짐 확인도 이 서버가 받는다
            return s.보냄(200, f.read_bytes(), (mimetypes.guess_type(f.name)[0] or 'text/plain') + '; charset=utf-8') if f.is_file() and f.is_relative_to(WWW) else s.보냄(404)
        if 길.endswith('/stream'): return s.보냄(204)
        if 길 == '/svc/process/api/instances': return s.보냄(200, json.dumps(목록쪽([], parse_qs(물음)), ensure_ascii=False).encode())
        if 길 == '/svc/process/api/agents' and s.command == 'GET': return s.보냄(200, json.dumps([{'id': f'agent:made-{k}', 'name': n} for k, n in enumerate(만든)], ensure_ascii=False).encode())
        if 길.startswith('/svc/process'):
            with 잠금: r = P.client.request(s.command, 길.split('/svc/process', 1)[1] + (f'?{물음}' if 물음 else ''), json=몸)
            if r.status_code != 404 or r.json().get('detail') != 'Not Found': return s.보냄(r.status_code, r.content, r.headers.get('content-type', 'application/json'))
        s.보냄(200, json.dumps({'ok': True, 'time_scale': 20} if 'healthz' in 길 else [] if any(x in 길 for x in 빈목록) else {}).encode())
    do_GET = do_POST = do_PUT = do_DELETE = 처리

    def log_message(s, *a): pass


포트 = int(sys.argv[1]) if len(sys.argv) > 1 else 18188; 바깥포트 = ' '.join(f'{n}={포트}' for n in sorted(set(re.findall(r'P\((\d+)\)', (WWW / 'layers.js').read_text(encoding='utf8'))))); print(f'메모리 포털 http://127.0.0.1:{포트}/', flush=True); ThreadingHTTPServer(('127.0.0.1', 포트), 답).serve_forever()
