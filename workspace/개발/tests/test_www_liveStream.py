"""실시간 표시(it/portal/www/liveStream.js 의 hydStream · hydLive) — 오래 걸리는 일의 과정이 화면에 흘러나온다.

실제 index.html 을 실제 브라우저(Playwright Chromium)로 연다. 브라우저 밖의 것만 이 시험이 준다: process 응답(문서 등록 · 추출 시작 · 추출 상태 ·
작업 행)과 실시간 연결(EventSource — 서버의 /api/events/stream 대역, 시험이 이벤트를 밀어 넣고 끊는다).
응답의 꼴: 추출 상태 = procsvc manual_extraction.result(status · workitem · preview), 작업 행 = instances.workitem_view(작업 행 + events),
이벤트 = agent-worker worker/events.py 의 행(task_started · tool_usage_started/finished · task_completed)."""
from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from conftest import WWW, Served, open_screen

SRC, INST, WID = 'src-1', 'manual_source_extraction.t1', 'wi-1'

# 서버의 실시간 연결 대역: 시험이 __sse.push(이벤트)로 밀고 __sse.drop()으로 끊는다(끊긴 동안 새 연결은 바로 실패한다)
FAKE_ES = r"""
window.__sse = { list: [], up: true };
class FakeES {
  constructor(url) { this.url = url; this.readyState = 0; this.l = {}; __sse.list.push(this);
    setTimeout(() => { if (this.readyState === 2) return; if (__sse.up) { this.readyState = 1; this.onopen && this.onopen(); } else { this.readyState = 2; this.onerror && this.onerror(); } }, 30); }
  addEventListener(t, fn) { (this.l[t] = this.l[t] || []).push(fn); }
  close() { this.readyState = 2; }
}
FakeES.CONNECTING = 0; FakeES.OPEN = 1; FakeES.CLOSED = 2;
window.EventSource = FakeES;
__sse.push = e => { const es = __sse.list.filter(x => x.readyState === 1 && /events\/stream/.test(x.url)).at(-1); if (!es) throw new Error('열린 실시간 연결이 없다'); es.onmessage({ data: JSON.stringify(e) }); };
__sse.drop = () => { __sse.up = false; __sse.list.forEach(es => { if (es.readyState === 1) { es.readyState = 2; es.onerror && es.onerror(); } }); };
"""


class Extraction:
    """서버 쪽 사실: 추출 작업 하나(작업 행 하나)와 그 실행 이벤트. 화면이 읽은 횟수를 센다."""

    def __init__(self):
        self.status, self.events, self.preview, self.reads, self.n = 'IN_PROGRESS', [], None, 0, 0

    def event(self, event_type, data, stored=True):
        """이벤트 하나. stored=False 면 작업 행 다시 읽기에는 아직 없는 것(실시간 연결로만 온다) — 줄이 실시간 연결에서 붙는지를 가른다."""
        self.n += 1
        e = dict(id=f'ev-{self.n}', timestamp=datetime.now(timezone.utc).isoformat(timespec='milliseconds'), stream_cursor=f'{self.n:06d}', event_type=event_type,
                 job_id='run-1', todo_id=WID, proc_inst_id=INST, data=data)
        if stored:
            self.events.append(e)
        return e

    def answer(self, route):
        url, method = route.request.url.split('?')[0], route.request.method
        if url.endswith('/api/kg/manuals/preview'):      # 문서 읽기는 맡긴 일이다 — 바로 끝난 기록(procsvc/progress.entrust)
            return route.fulfill(json=dict(request_id=route.request.post_data_json['request_id'], state='done', steps=[], result=dict(source_id=SRC)))
        if url.endswith(f'/sources/{SRC}/preview'):
            return route.fulfill(json=dict(source_id=SRC, document_id='doc-1', filename='내문서.md', batch='b', previous_batch=None, status='READY', chars=1200, pages=1, warnings=[]))
        if url.endswith(f'/sources/{SRC}/extractions') and method == 'POST':
            return route.fulfill(json=dict(instance=INST, status='RUNNING', source_id=SRC, segments=1))
        if url.endswith(f'/sources/{SRC}/extractions'):
            return route.fulfill(json=dict(items=[], offset=0, limit=50, next_offset=None))
        if url.endswith(f'/sources/{SRC}/extractions/{INST}'):
            self.reads += 1
            return route.fulfill(json=dict(instance=INST, workitem=WID, status=self.status, log=None, preview=self.preview))
        if url.endswith('/api/todolist/' + WID):
            return route.fulfill(json=dict(id=WID, proc_inst_id=INST, activity_id='T', activity_name='문서에서 절차와 지식 추출', status=self.status, draft_status=None,
                                           start_date=datetime.now(timezone.utc).isoformat(), end_date=None, user_id='sys:agent', agent_mode='COMPLETE',
                                           agent_orch='cliagents', consumer='w', log=None, output=None, generation=0, tool='formHandler:manual_proposal', events=list(self.events)))
        if url.endswith('/api/kg/manuals/sources'):
            return route.fulfill(json=dict(total=0, items=[], limit=50, next_offset=None))
        if url.endswith('/api/kg/manuals') or url.endswith('/api/kg/ingests'):
            return route.fulfill(json=[])
        if url.endswith('/api/kg/manuals/catalog'):
            return route.fulfill(json=dict(parts=[], roles=[], skills=[]))
        return route.fulfill(json={})

    def finished(self):
        self.status = 'DONE'
        self.preview = dict(source_id=SRC, document_id='doc-1', filename='내문서.md', batch='b2', previous_batch=None, status='READY', chars=1200, sections=[], procedures=[],
                            warnings=[], page_reviews=None, validation=None, extraction=dict(instance=INST, workitem=WID, generation=0))


def _start(page, served, world):
    """문서 등록 화면을 열어 문서를 등록하고 [AI 추출 시작]을 누른다 — 2단계의 실시간 기록 칸이 뜰 때까지."""
    page.add_init_script(FAKE_ES)
    page.route('**/svc/**', world.answer)
    page.goto(served.url + '/index.html')
    open_screen(page, 'knowledge')
    page.click("#manualPick [data-pick-mode='file']")      # 올리기 단계의 「내 파일 올리기」(처음 보이는 것은 「제공 문서에서 고르기」다)
    page.set_input_files('#manualFile', dict(name='내문서.md', mimeType='text/markdown', buffer='# 절\n1. 단계'.encode()))
    page.locator('#manualPreview').click()
    page.locator('#manualAgentExtract').click()
    page.wait_for_selector('#manualLive .lv-work .lv-seg', timeout=15000)
    page.wait_for_function('hydStream.connected()', timeout=15000)


def _serve():
    app = FastAPI()
    app.mount('/', StaticFiles(directory=WWW, html=True))
    return Served(app)


def test_문서_AI_추출은_이벤트가_오는_대로_줄이_붙고_연결된_동안에는_서버에_되묻지_않으며_끝나면_3단계로_넘어가_기록이_남는다():
    """사용자 2026-11-14 「처리 과정이 블랙박스 X, 예: 인제스천」: 전에는 「AI 추출 중…」 글과 3초마다 끝났는지 묻는 것뿐이었다."""
    from playwright.sync_api import sync_playwright
    served, world = _serve(), Extraction()
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            page = b.new_page()
            _start(page, served, world)
            assert 'AI가 문서를 읽고 있습니다' in page.inner_text('#manualLive [data-lv-now]')
            assert page.inner_text('#manualLive .lv-work-head [data-live-conn]') == '연결됨'
            page.evaluate('e => __sse.push(e)', world.event('task_started', dict(goal='문서에서 절차와 지식 추출', name='claude-code', role='CLI 코딩 에이전트')))
            page.wait_for_timeout(800)                                                         # 단계 시작 이벤트가 부른 다시 읽기가 끝나기를
            reads = world.reads
            page.evaluate('e => __sse.push(e)', world.event('tool_usage_started', dict(tool='Write', tool_use_id='tu-1', input=dict(file_path='output/result.json', content='{}')), stored=False))
            page.wait_for_selector('#manualLive .tr-row.tr-k-tool.running', timeout=3000)      # 도는 도구 호출 한 줄이 실시간 연결에서 바로 붙는다(다시 읽기에는 아직 없는 줄)
            page.wait_for_timeout(6000)                                                        # 끊겼을 때의 묻는 간격(5초)보다 길게
            assert world.reads == reads, '실시간 연결이 살아 있는데 추출 상태를 되묻는다(폴링)'
            assert '초' in page.inner_text('#manualLive [data-lv-now] .lv-time')               # 걸린 시간이 보인다
            assert not page.locator('#manualLive [data-lv-conn]').is_visible()                 # 끊겼다는 말은 없다
            # 끝: 결과를 낸 이벤트가 오면 서버 상태를 읽고 3단계(검토 · 적재)로 넘어간다
            page.evaluate('e => __sse.push(e)', world.event('tool_usage_finished', dict(tool='Write', tool_use_id='tu-1', output='File created successfully at: output/result.json', is_error=False)))
            world.finished()
            page.evaluate('e => __sse.push(e)', world.event('task_completed', dict(output_keys=['proposal'], text='결과 파일 작성 완료: 절 1, 절차 0')))
            page.wait_for_selector('#manualCommit', timeout=8000)
            assert page.inner_text('#manualSteps .phase[data-state="now"]') == '검토'      # 단계 넷(올리기 · AI 추출 · 검토 · 적재) 가운데 셋째
            assert page.locator('#manualProcess .tr-row.tr-k-tool').count() == 1, '추출 과정 기록이 「추출 과정 보기」에 남지 않았다'
            assert not page.locator('#manualProcess .tr-row').first.is_visible()               # 접혀 있다 — 결과가 먼저
            page.locator('#manualProcess > summary').click()
            page.locator('#manualProcess .tr-row.tr-k-tool').wait_for(state='visible', timeout=3000)      # 접기는 펼쳐지는 움직임이 있다 — 다 펼쳐질 때까지
            assert 'AI 추출이 끝났습니다' in page.inner_text('#manualProcess [data-lv-now]')
            b.close()
    finally:
        served.close()


def test_실시간_연결이_끊기면_그_사실을_말하고_5초마다_묻고_화면을_떠나_있는_동안에는_묻지_않다가_돌아오면_이어_받는다():
    """말없이 폴링으로 바꾸지 않는다 · 가려진 화면은 구독을 멈춘다(새지 않게)."""
    from playwright.sync_api import sync_playwright
    served, world = _serve(), Extraction()
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            page = b.new_page()
            _start(page, served, world)
            page.evaluate('__sse.drop()')
            page.wait_for_selector('#manualLive [data-lv-conn]:not([hidden])', timeout=5000)
            assert '실시간 연결이 끊겨 5초마다 확인합니다' in page.inner_text('#manualLive [data-lv-conn]')
            assert page.inner_text('#manualLive .lv-work-head [data-live-conn]') in ('다시 연결 중', '끊김 · 다시 연결을 시도하는 중')
            # 끊긴 동안 서버에서 생긴 줄(화면에 밀려오지 않는다)이 5초 묻기로 보인다
            world.event('task_started', dict(goal='문서에서 절차와 지식 추출', name='claude-code', role='CLI 코딩 에이전트'))
            world.event('tool_usage_started', dict(tool='Write', tool_use_id='tu-1', input=dict(file_path='output/result.json', content='{}')))
            page.wait_for_selector('#manualLive .tr-row.tr-k-tool', timeout=9000)
            # 다른 화면으로 가면 묻기를 멈춘다
            open_screen(page, 'skills')
            page.wait_for_timeout(500)
            reads = world.reads
            page.wait_for_timeout(6500)
            assert world.reads == reads, '문서 등록 화면을 떠났는데도 추출 상태를 계속 묻는다'
            # 돌아오면 바로 한 번 읽어 그사이 것을 이어 받고(끝났으면 3단계로), 묻기를 다시 시작한다
            world.finished()
            open_screen(page, 'knowledge')
            page.wait_for_selector('#manualCommit', timeout=4000)
            b.close()
    finally:
        served.close()


def test_이어지는_일은_다음_사실을_기다려_한_줄씩_채우고_한_번에_결과만_오는_일은_3초_뒤_무엇을_기다리는지_말한다():
    """hydLive.follow(결함 주입 → 경보 → 처리 건 같은 일) · hydLive.waitHtml · hydLive.busy — 서버가 주지 않는 진행률은 그리지 않고 걸린 시간만."""
    from playwright.sync_api import sync_playwright
    served = _serve()
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            page = b.new_page()
            page.add_init_script(FAKE_ES)
            page.route('**/svc/**', lambda route: route.fulfill(json={}))
            page.goto(served.url + '/index.html')
            page.wait_for_function('window.hydLive')
            page.evaluate("""() => {
              const host = document.createElement('div'); host.id = 'followHost'; document.querySelector('main').prepend(host);
              window.fact = {};
              hydLive.follow(host, [
                { key: 'alert', label: '경보를 기다리는 중', check: () => window.fact.alert || null, done: a => `경보가 났습니다 — ${a.name}` },
                { key: 'case', label: '처리 건이 열리기를 기다리는 중', check: a => { if (window.fact.fail) throw new Error('응답 없음'); return window.fact.inst || null; }, done: () => '처리 건이 열렸습니다',
                  link: i => ({ text: '처리 건 보기 →', go: () => { window.went = i.id; } }) },
              ], { every_ms: 200 });
              const w = document.createElement('div'); w.id = 'waitHost'; w.innerHTML = hydLive.waitHtml('연결 검사 중', { hint: '도구 서버의 응답을 기다립니다.' }) + '<button class="btn" id="busyBtn">저장</button>';
              document.querySelector('main').prepend(w);
              window.endBusy = hydLive.busy(document.getElementById('busyBtn'), '저장하는 중');
            }""")
            steps = lambda: page.evaluate("[...document.querySelectorAll('#followHost .lv-step')].map(n => n.className.replace('lv-step ', '') + ':' + n.querySelector('b').textContent)")
            assert steps() == ['run:경보를 기다리는 중', 'wait:처리 건이 열리기를 기다리는 중']
            assert page.locator('#followHost .lv-step.run .lv-time').count() == 1               # 기다리는 줄에 걸린 시간
            page.evaluate("window.fact.alert = { name: '쿨러 성능 저하' }; window.fact.fail = true")
            page.wait_for_function("document.querySelector('#followHost .lv-step.ok')")
            page.wait_for_function("(document.querySelector('#followHost .lv-step.run .lv-note') || {}).textContent === '확인하지 못했습니다(응답 없음) — 다시 확인합니다'")   # 실패를 삼키지 않는다
            page.evaluate("window.fact.fail = false; window.fact.inst = { id: 'inst-9' }")
            page.wait_for_function("document.querySelectorAll('#followHost .lv-step.ok').length === 2")
            assert steps() == ['ok:경보가 났습니다 — 쿨러 성능 저하', 'ok:처리 건이 열렸습니다']
            page.locator('#followHost [data-lv-go]').click()
            assert page.evaluate('window.went') == 'inst-9'
            # 한 번에 결과만 오는 일: 처음에는 「글 · 걸린 시간」, 3초가 지나면 무엇을 기다리는지 한 줄
            assert not page.locator('#waitHost .lv-late').is_visible()
            assert page.inner_text('#busyBtn').startswith('저장하는 중') and page.locator('#busyBtn').is_disabled()
            page.wait_for_selector('#waitHost .lv-late:not([hidden])', timeout=5000)
            assert page.inner_text('#waitHost .lv-late') == '아직 하는 중입니다 — 도구 서버의 응답을 기다립니다.'
            page.evaluate('window.endBusy()')
            assert page.inner_text('#busyBtn') == '저장' and not page.locator('#busyBtn').is_disabled()
            b.close()
    finally:
        served.close()


def test_작업_행을_처음_읽어_오는_동안_지나간_도구_호출도_줄로_붙고_머리_줄의_점은_하나다():
    """흐름 · 에이전트 화면 작업자가 찾은 것(2026-11-16): 재생이 빨리 지나가면 실시간 상자(hydLive.agentWork)에 「아직 기록이 없습니다」가 남은 채 도구 호출이 지나갔다 —
    작업 행을 처음 읽어 오는 동안 온 실시간 줄을 받지 않았기 때문이다. 머리 줄에는 점이 둘(일하는 중 · 연결 상태) 그려졌다.
    실제 화면 부품을 실제 브라우저에서: 작업 행 응답을 붙잡아 둔 채 도구 호출 이벤트를 밀어 넣고, 응답이 오기 전에 그 줄이 보이는지 본다."""
    from playwright.sync_api import sync_playwright
    served = _serve()
    held = []
    world = Extraction()

    def answer(route):
        if route.request.url.split('?')[0].endswith('/api/todolist/' + WID):
            held.append(route)                                         # 첫 읽기를 붙잡아 둔다(느린 서버)
            return None
        return world.answer(route)
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            page = b.new_page(viewport={'width': 1200, 'height': 800})
            page.add_init_script(FAKE_ES)
            page.route('**/svc/**', answer)
            page.goto(served.url + '/index.html')
            page.wait_for_function("() => window.hydLive && window.hydStream && hydStream.connected()", timeout=15000)
            page.evaluate("""([wid, inst]) => { const host = document.createElement('div'); host.id = 'workProbe'; document.querySelector('main .view.active').prepend(host);
              window.__work = hydLive.agentWork(host, {}); __work.set({ items: [{ id: wid, instance: inst, state: 'run' }], running: true, since: new Date().toISOString(), headline: 'AI 에이전트가 일하는 중' }); }""", [WID, INST])
            page.wait_for_function("() => document.querySelector('#workProbe .lv-seg')")
            page.wait_for_timeout(300)
            assert len(held) == 1                                       # 작업 행은 아직 오지 않았다
            page.evaluate("es => es.forEach(e => __sse.push(e))", [world.event('task_started', {'goal': '문서에서 절차와 지식 추출'}, stored=False),
                                                                    world.event('tool_usage_started', {'tool': 'mcp__neo4j-readonly__get_neo4j_schema', 'tool_use_id': 'u1', 'input': {}}, stored=False),
                                                                    world.event('tool_usage_finished', {'tool': 'mcp__neo4j-readonly__get_neo4j_schema', 'tool_use_id': 'u1', 'output': '{}'}, stored=False)])
            page.wait_for_selector('#workProbe [data-lv-body] .tr-row.tr-k-tool', timeout=5000)      # 작업 행이 오기 전에 도구 호출 줄이 보인다
            text = page.inner_text('#workProbe [data-lv-body]')
            assert '아직 기록이 없습니다' not in text, text
            dots = page.evaluate("""() => { const head = document.querySelector('#workProbe .stream-head'); const shown = (el, pseudo) => { const cs = getComputedStyle(el, pseudo); return cs.display !== 'none' && cs.content !== 'none' && parseFloat(cs.width) > 0; };
              return head.querySelectorAll('.dot').length + [...head.querySelectorAll('*')].filter(el => shown(el, '::before') && getComputedStyle(el, '::before').borderRadius === '50%').length; }""")
            assert dots == 1, dots
            held[0].fulfill(json=dict(id=WID, proc_inst_id=INST, activity_id='T', activity_name='문서에서 절차와 지식 추출', status='IN_PROGRESS', draft_status=None, start_date=datetime.now(timezone.utc).isoformat(),
                                      end_date=None, user_id='sys:agent', agent_mode='COMPLETE', agent_orch='cliagents', consumer='w', log=None, output=None, generation=0, tool='x', events=[]))
            page.wait_for_timeout(600)
            assert page.locator('#workProbe [data-lv-body] .tr-row.tr-k-tool').count() == 1          # 늦게 온 작업 행(그 줄이 아직 없는 판)이 이미 붙은 줄을 지우지 않는다
            b.close()
    finally:
        served.close()


def test_기록_줄은_시각이_다_보이고_걸린_시간과_결과가_붙어_읽히지_않으며_상태_그림이_동그라미_위에서_보인다():
    """2026-12-24 5회차 녹화에서 찾음: 「16:32:15」의 끝자리가 초록 동그라미에 가렸고(시각 칸 52px, 글 54px), 「0.3초8건」 · 「0.9초결과를 받았습니다」로 붙어 읽혔다.
    동그라미 안의 체크는 회색이라 초록 위에서 보이지 않았고, 잘 받은 글의 「받음」이 주의 색이었다. 질문하기 · 처리 건 · 문서 추출이 같은 줄(hydTrace.rowHtml)을 쓴다."""
    from playwright.sync_api import sync_playwright
    served = _serve()
    world = Extraction()
    long = '용접 라인 3호기 토치 끝 온도와 와이어 이송 속도를 지난 두 시간 동안 1분 간격으로 읽어 달라는 요청 ' * 3
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            page = b.new_page(viewport={'width': 1280, 'height': 720})
            page.add_init_script(FAKE_ES)
            page.route('**/svc/**', world.answer)
            page.goto(served.url + '/index.html')
            page.wait_for_function("() => window.hydTrace && window.hydStream && hydStream.connected()", timeout=15000)
            page.evaluate("""long => { const host = document.createElement('div'); host.className = 'lv-log'; host.id = 'rowProbe'; host.style.width = '600px'; document.querySelector('main .view.active').prepend(host);
              const at = s => `2026-12-24T07:28:${s}Z`, row = (key, more) => hydTrace.rowHtml(Object.assign({ kind: 'tool', key, t0: at('08'), t1: at('08.300'), title: '토치 온도 조회', text: '3호기', status: 'ok', input: { q: 1 }, output: '[]', result: '8건' }, more), true);
              host.innerHTML = row('a', {}) + row('b', { status: 'fail', result: '도구가 오류를 반환했습니다' }) + row('c', { text: long, result: long }) + row('d', { badge: '받음', text: 'torch_limits.md', result: long }) + row('e', { status: 'warn', badge: '원문 확인 필요' }); }""", long)
            got = page.evaluate("""() => { const text = n => { const r = document.createRange(); r.selectNodeContents(n); return r.getBoundingClientRect(); }, log = document.getElementById('rowProbe');
              return { wide: log.scrollWidth - log.clientWidth, asked: (x => x.scrollWidth <= x.clientWidth)(log.querySelectorAll('.tr-row')[3].querySelector('.tr-txt')), rows: [...log.querySelectorAll('.tr-row')].map(r => { const time = text(r.querySelector('time')), mark = r.querySelector('.tr-mark').getBoundingClientRect(), dur = r.querySelector('.tr-dur'), res = r.querySelector('.tr-res'),
                  dot = r.querySelector('.tr-state'), pic = dot.querySelector('.tr-ic'), tag = r.querySelector('.tag');
                return { digits: r.querySelector('time').textContent.length, covered: time.right > mark.left, apart: text(res).left - text(dur).right, sep: getComputedStyle(res, '::before').content, dur: dur.getBoundingClientRect().right <= log.getBoundingClientRect().right,
                  ink: getComputedStyle(pic).color, ring: getComputedStyle(dot).color, fill: getComputedStyle(dot).backgroundColor, tag: tag && (tag.dataset.tone || '') }; }) }; }""")
            for r in got['rows']:
                assert r['digits'] == 8 and not r['covered'], r                                                # 시각 여덟 글자가 상태 그림에 가리지 않는다
                assert r['apart'] >= 8 and '·' in r['sep'] and r['dur'], r                                     # 걸린 시간 · 결과 — 사이에 가운뎃점
            assert got['wide'] <= 0 and got['asked'], got                                                      # 긴 글도 줄 안에서 줄어든다 — 결과가 먼저 줄고 부른 내용(파일 이름)은 남는다
            assert all(r['ink'] == r['ring'] != r['fill'] for r in got['rows'][:2]), got['rows'][:2]           # 체크 · 가위표가 동그라미 위에서 보인다
            assert [r['tag'] for r in got['rows'][3:]] == ['', 'warn'], got['rows'][3:]                         # 잘 받은 글은 주의 색이 아니다
            b.close()
    finally:
        served.close()


class CachedExtraction(Extraction):
    """저장된 추출 결과를 쓰는 문서(제공 문서 — procsvc manual_approved_cache.start · manual_cache.result 의 꼴). AI 실행 이벤트가 없다.
    추출 시작(POST)과 결과 읽기(GET)의 응답을 시험이 붙들었다가 풀어, 그 사이 화면이 무엇을 보이는지 잰다."""

    def __init__(self):
        super().__init__()
        self.held = {}
        self.origin = dict(bundle='b' * 64, revision='2026-10-27-reviewed-1', instance='manual_source_extraction.old', review_notes=['단계 4의 인용을 한 문장으로 한정'])
        a = lambda start, end: dict(page=1, start=start, end=end, quote='인용', located='exact')
        self.cached_preview = dict(
            source_id=SRC, document_id='doc-1', filename='내문서.md', batch='b2', previous_batch=None, status='READY', chars=1200, warnings=[], page_reviews=None,
            sections=[dict(ref='X-1', title='점검', excerpt='본문 1', anchor=a(10, 40)), dict(ref='X-2', title='판정 기준', excerpt='본문 2', anchor=a(300, 330)),
                      dict(ref='X-3', title='적용 범위', excerpt='본문 3', anchor=a(700, 720))],
            procedures=[dict(id='SOP-X-11', name='벨트 점검', section='X-1', anchor=a(50, 80), steps=[dict(order=1, text='벨트를 본다.', manual='X-1', anchor=a(90, 110))],
                             link=dict(failureMode='fm:x', relation='MITIGATED_BY', kind='work_order', approver='role:operator', affects=[]))],
            knowledge=dict(rules=[dict(id='rule:x1', name='판정 규칙', anchor=a(340, 380))], causes=[dict(id='cause:x1', name='원인 하나', anchor=a(400, 420))], evidence=[], failure_modes=[]),
            coverage=dict(pages=[], chars=1200, cited=600, ratio=0.5),
            validation=dict(checked=True, technical_ready=True, needs_human_review=True, can_commit=False, issues=[]),
            extraction=dict(instance=INST, workitem=WID, generation=0, cache=dict(key='k' * 64, stored=True, validated=True, origin=self.origin)))

    def answer(self, route):
        url, method = route.request.url.split('?')[0], route.request.method
        if url.endswith(f'/sources/{SRC}/extractions') and method == 'POST':
            self.held['start'] = lambda: route.fulfill(json=dict(instance=INST, status='DONE', source_id=SRC, segments=1,
                                                               cache=dict(key='k' * 64, reused=False, validated=False, origin=self.origin)))
            return None
        if url.endswith(f'/sources/{SRC}/extractions/{INST}'):
            self.reads += 1
            self.held['result'] = lambda: route.fulfill(json=dict(instance=INST, workitem=WID, status='DONE', log=None, preview=self.cached_preview,
                                                                cache=dict(key='k' * 64, stored=True, validated=True, origin=self.origin)))
            return None
        if url.endswith('/api/todolist/' + WID):
            return route.fulfill(json=dict(id=WID, proc_inst_id=INST, activity_id='T', activity_name='문서에서 절차와 지식 추출', status='DONE', draft_status=None,
                                           start_date=datetime.now(timezone.utc).isoformat(), end_date=datetime.now(timezone.utc).isoformat(), user_id='sys:agent',
                                           agent_mode='COMPLETE', agent_orch='cliagents', consumer='w', log=None, output=None, generation=0, tool='formHandler:manual_proposal', events=[]))
        return super().answer(route)

    def release(self, page, what):
        page.wait_for_function('() => true')      # 붙든 요청이 도착할 틈
        for _ in range(100):
            if what in self.held:
                break
            page.wait_for_timeout(50)
        self.held.pop(what)()


TRAIL_JS = "() => [...document.querySelectorAll('#manualResult [data-live-trail] .lv-step')].filter(n => n.getClientRects().length).map(n => n.className.replace('lv-step ', '') + ':' + n.querySelector('b').textContent)"


def test_저장된_추출_결과를_쓰는_문서도_누른_순간부터_서버가_하는_일이_단계로_보이고_끝난_뒤_거친_단계와_절마다_뽑힌_것이_남는다():
    """사용자 2026-11-16 「기존 인제스천 어떻게 처리되는지 그 과정을 볼 수 없이 그냥 기다리기만 했음」: 제공 문서는 저장된 추출 결과를 써서 「저장된 추출 결과입니다」 한 줄로
    끝났고 「추출 과정 보기」도 없었다. 그 결과를 만든 AI 실행의 기록은 없으므로 지어내지 않고, 요청이 실제로 오간 차례와 그 결과에서 절마다 뽑힌 것을 보인다."""
    from playwright.sync_api import sync_playwright
    served, world = _serve(), CachedExtraction()
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            page = b.new_page()
            page.add_init_script(FAKE_ES)
            page.route('**/svc/**', world.answer)
            page.goto(served.url + '/index.html')
            open_screen(page, 'knowledge')
            page.click("#manualPick [data-pick-mode='file']")
            page.set_input_files('#manualFile', dict(name='내문서.md', mimeType='text/markdown', buffer='# 절\n1. 단계'.encode()))
            page.locator('#manualPreview').click()
            page.locator('#manualAgentExtract').click()
            # 누른 순간(서버가 답하기 전): 지금 하는 일이 단계 한 줄로 보인다 — 단추의 도는 고리만 있지 않다
            page.wait_for_function(f"() => JSON.stringify(({TRAIL_JS})()) === JSON.stringify(['run:원문 확인 · 추출 작업 열기'])", timeout=1000)
            world.release(page, 'start')
            # 서버가 저장된 결과를 쓴다고 답했다 — 첫 단계가 끝나고 다음 단계(대조)가 하는 중이 된다. 결과 읽기는 아직 붙들려 있다
            page.wait_for_function(f"() => JSON.stringify(({TRAIL_JS})()) === JSON.stringify(['ok:원문 확인 · 추출 작업 열기', 'run:추출 결과를 원문 · 지금 지식과 대조', 'wait:검토 화면 준비'])", timeout=3000)
            # 저장된 결과를 꺼내 쓰는 사정과 작업자끼리 쓰는 검토 판 번호(「2026-10-27-reviewed-1」)는 늘 보이는 줄에 알리지 않는다
            # (CLAUDE.md 5절 · 사용자 2026-11-20 「재생모드라는건 처음에 얘기했고 앞으로 이런말이 평생 나올일이없을텐데」). 지금 AI가 읽는다고 지어 말하지도 않는다
            said = page.inner_text('#manualResult')
            assert not [w for w in ('저장된', '다시 읽지', '미리 추출', 'reviewed', '검토 판', 'AI가 문서를 읽') if w in said], said
            assert page.locator('#manualLive [data-lv-seg-none]').count() == 0 or not page.locator('#manualLive [data-lv-seg-none]').first.is_visible(), '빈 실행 기록 칸이 보인다'
            world.release(page, 'result')
            page.wait_for_selector('#manualCommit', timeout=8000)
            # 끝난 뒤(3단계): 거친 단계 셋이 걸린 시간과 함께 결과 요약 바로 아래에 접히지 않고 남아 있다(검토 목록보다 위)
            assert page.evaluate(TRAIL_JS) == ['ok:원문 확인 · 추출 작업 열기', 'ok:추출 결과를 원문 · 지금 지식과 대조', 'ok:검토 화면 준비']
            assert page.evaluate("() => { const r = s => document.querySelector(s).getBoundingClientRect(); return r('#manualResult .result').bottom <= r('#manualResult [data-live-trail]').top && r('#manualResult [data-live-trail]').bottom <= r('#manualItems').top; }")
            steps = page.locator('#manualResult [data-live-trail] .lv-step')
            assert all(steps.nth(i).locator('.lv-time').inner_text().strip() for i in range(3)), '끝난 단계에 걸린 시간이 없다'
            verify = steps.nth(1).inner_text()
            assert '인용 7곳' in verify and '걸린 곳' not in verify, verify      # 절 3 · 절차 1 · 단계 1 · 규칙 1 · 원인 1
            assert '%' not in verify and '원문 글자' not in verify, verify      # 기준 없는 비율(「원문 글자의 50 %가 인용에 쓰였습니다」)은 말하지 않는다(사용자 2026-11-20)
            # 「추출 과정 보기」(접힘 — 결과가 먼저)를 펴면 절마다 뽑힌 것: 절의 원문 범위 안에 인용이 놓인 조치 방법 · 지식 후보
            assert not page.evaluate("() => document.querySelector('#manualProcess').open")
            page.locator('#manualProcess > summary').click()
            page.locator('#manualProcess [data-cached-yield] .step').first.wait_for(state='visible', timeout=3000)
            rows = page.locator('#manualProcess [data-cached-yield] .step')
            got = [(rows.nth(i).locator('.step-title').inner_text(), rows.nth(i).locator('.step-sub').inner_text()) for i in range(rows.count())]
            assert got == [('X-1 점검', '조치 방법 1개(벨트 점검)'), ('X-2 판정 기준', '원인 1개 · 규칙 1개'), ('X-3 적용 범위', '뽑힌 항목 없음. 절 본문만 보관합니다.')], got
            assert page.inner_text('#manualProcess [data-live-fail]').strip() == '', '검토 화면을 그리다 오류가 났다: ' + page.inner_text('#manualProcess [data-live-fail]')
            assert page.inner_text('#manualProcess [data-cached-note]').strip() == 'AI가 이 문서에서 절마다 뽑은 것입니다.'
            assert page.inner_text('#manualAgentStatus').strip() == '원문과 비교해 검토한 뒤 적재하세요.'
            # 추출 과정 접기 안에도 그 사정(미리 · 저장된 · 이 PC에 없다)과 그 결과를 만들며 남긴 메모(「검토하며 고친 곳」 — origin.review_notes)가 없다(사용자 2026-11-20)
            whole = page.evaluate("() => document.querySelector('#manualResult').textContent")      # 접힌 것 안까지 화면에 실린 글 전부
            assert not [w for w in ('저장된', '다시 읽지', '미리', '이 PC에 없', 'reviewed', '검토 판', '검토하며 고친', '단계 4의 인용') if w in whole], whole
            assert not page.locator('#manualProcess [data-live-host]').is_visible(), '저장된 결과인데 빈 AI 실행 기록 칸이 보인다'
            b.close()
    finally:
        served.close()


def test_이어지는_일을_기다리는_동안_그_단계_아래에_지금_값이_바뀌는_대로_보이고_일어난_뒤에는_끝난_사실로_바뀐다():
    """결함 주입 뒤 유온이 경보 조건을 넘을 때까지(실측 약 36초) 「유온이 오르는 중」 한 줄이 그대로였다 — 무엇이 어디까지 왔는지 보이지 않았다.
    지금 값은 화면이 이미 읽는 사실에서 온다(시간으로 지어내지 않는다 — 값이 그대로면 줄도 그대로다)."""
    from playwright.sync_api import sync_playwright
    served = _serve()
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            page = b.new_page()
            page.route('**/svc/**', lambda route: route.fulfill(json={}))
            page.goto(served.url + '/index.html')
            page.wait_for_function('window.hydLive && typeof hydLive.follow === "function"')
            page.evaluate("""() => { window.__temp = 48.0; const host = document.createElement('div'); host.id = 'fw'; document.querySelector('.view.active').prepend(host);
                hydLive.follow(host, [{ key: 'rise', label: '유온이 오르는 중', check: () => __temp >= 55 ? { t: __temp } : null, now: () => `지금 유온 ${__temp.toFixed(1)} ℃ → 경보 조건 55 ℃`,
                    done: () => '유온이 경보 조건 55 ℃를 넘었습니다', note: f => `유온 ${f.t.toFixed(1)} ℃` }], { every_ms: 100 }); }""")
            note = "() => { const n = document.querySelector('#fw .lv-step .lv-note'); return n ? n.textContent : ''; }"
            page.wait_for_function(f"({note})() === '지금 유온 48.0 ℃ → 경보 조건 55 ℃'", timeout=2000)
            assert page.locator('#fw .lv-step.run').count() == 1
            page.evaluate('() => { window.__temp = 51.5; }')
            page.wait_for_function(f"({note})() === '지금 유온 51.5 ℃ → 경보 조건 55 ℃'", timeout=2000)      # 값이 바뀌면 그 줄이 따라 바뀐다(단계는 아직 하는 중)
            assert page.locator('#fw .lv-step.run').count() == 1
            page.evaluate('() => { window.__temp = 55.2; }')
            page.wait_for_function(f"({note})() === '유온 55.2 ℃' && !!document.querySelector('#fw .lv-step.ok')", timeout=2000)
            assert '유온이 경보 조건 55 ℃를 넘었습니다' in page.inner_text('#fw .lv-step.ok')
            b.close()
    finally:
        served.close()
