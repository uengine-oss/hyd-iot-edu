"""흐름 · 에이전트 · 도구 연결 · 질문하기 화면을 떠 있는 스택 없이 실제 브라우저로 연다: 화면 파일은 it/portal/www 그대로, 흐름 · 정의 · 배포의 답은 memory_flows(실제 서버 코드 + 메모리),
에이전트 · 도구 · 질문의 답은 시험이 준 것(World.extra — agent_screen_data)."""
import json
import mimetypes
from urllib.parse import urlparse

import memory_flows
from conftest import WWW, open_screen

SITE = 'http://127.0.0.1:18'      # 학생처럼 이 PC 주소로 연다 — 다른 이름의 http 주소에서는 브라우저가 요청 번호를 만드는 함수(crypto.randomUUID)를 주지 않는다. 답은 모두 World 가 한다
LISTS = ('todolist', 'instances', 'notices', 'incidents', 'patterns', '/api/agents')


class World:
    """브라우저 한 장이 말하는 서버. log = 화면이 보낸 쓰기 요청 [(방법, 길, 몸)], fail = {(방법, 길 조각): (상태, 까닭)} 이면 그 답으로 거절한다,
    extra(길, 방법, 몸, 물음표 뒤) 가 (상태, 답)을 주면 그것을 쓴다."""

    def __init__(self, patch):
        p = memory_flows.portal(patch)
        self.client, self.repo, self.api = p.client, p.repo, p.api
        self.log, self.fail, self.extra = [], {}, None

    def add(self, did, xml, name='그림.bpmn', mapping=None, register=False, deploy=None):
        """그림 하나를 화면이 보내는 요청 그대로 넣어 둔다(정하기 · 등록 · 배포까지 고를 수 있다)."""
        def sent(method, path, body, want):
            status, out = self.api(method, path, body)
            assert status == want, (path, out)
        sent('POST', '/api/flows/import', {'xml': xml, 'file_name': name, 'definition_id': did}, 200)
        if mapping:
            sent('PUT', f'/api/flows/{did}/mapping', {'mapping': mapping}, 200)
        if register:
            sent('POST', f'/api/flows/{did}/register', {'by': memory_flows.ME}, 201)
        if deploy:
            sent('POST', f'/api/process/definitions/{did}/deploy', {'by': memory_flows.ME, 'version': deploy, 'reason': '처음 배포'}, 200)

    def answer(self, route):
        u = urlparse(route.request.url)
        path, method = u.path, route.request.method
        if not path.startswith('/svc/'):
            f = WWW / (path.lstrip('/') or 'index.html')
            return route.fulfill(body=f.read_bytes(), content_type=mimetypes.guess_type(f.name)[0] or 'text/plain') if f.is_file() else route.fulfill(status=404, body='')
        if path.endswith('/stream'):
            return route.abort()
        api = path.split('/svc/process', 1)[1] if path.startswith('/svc/process') else ''
        body = json.loads(route.request.post_data) if route.request.post_data and method != 'GET' else None
        for (m, part), (status, why) in self.fail.items():
            if m == method and part in path:
                return route.fulfill(status=status, json={'detail': why})
        if method != 'GET':
            self.log.append((method, api or path, body))
        got = self.extra and self.extra(path, method, body, u.query)
        if got:
            return route.fulfill(status=got[0], json=got[1])
        if api:
            r = self.client.request(method, api + (f'?{u.query}' if u.query else ''), json=body)
            if r.status_code != 404 or r.json().get('detail') != 'Not Found':      # 메모리 포털에 없는 길만 아래의 빈 답으로 넘긴다
                return route.fulfill(status=r.status_code, content_type=r.headers.get('content-type', 'application/json'), body=r.content)
        if 'healthz' in path:
            return route.fulfill(json={'ok': True, 'time_scale': 20})
        return route.fulfill(json=[] if any(x in path for x in LISTS) else {})


def opened(browser, world, width=1366, height=768, tab='flows'):
    """그 폭의 새 창에서 화면 하나를 연다. 화면 오류는 page.errors 에 모은다."""
    page = browser.new_page(viewport={'width': width, 'height': height})
    page.errors = []
    page.on('pageerror', lambda e: page.errors.append(str(e)[:300]))
    page.on('console', lambda m: page.errors.append('console ' + m.text[:200]) if m.type == 'error' and 'Failed to load resource' not in m.text and 'ERR_' not in m.text else None)
    page.route('**/*', world.answer)
    page.goto(SITE + '/index.html')
    page.wait_for_function('() => window.hydMenu')
    open_screen(page, tab)
    return page
