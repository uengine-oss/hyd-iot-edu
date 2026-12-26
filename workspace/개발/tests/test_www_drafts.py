"""에이전트 · 스킬 · 도구 연결 · 질문하기(agents.js · mcp.js · ask.js): 쓰던 것이 남고, 저장하지 않은 것은 만들어지지 않으며, 까닭은 한 번만 그 자리에서 말한다.
진짜 화면 파일을 진짜 브라우저로 연다. 서버 답은 agent_screen_data(예시 — 쓰기는 메모리에 반영된다)가 준다."""
import json, re
import pytest
from playwright.sync_api import sync_playwright, expect
from conftest import open_screen
from flow_screen import World, opened
from agent_screen_data import Extra, answered, T


@pytest.fixture(scope='module')
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(); yield b; b.close()


@pytest.fixture
def W(monkeypatch): w = World(monkeypatch); w.extra = Extra(); return w


@pytest.fixture
def view(browser, W):
    pages = []
    def go(tab, w=1366): pages.append(opened(browser, W, w, tab=tab)); return pages[-1]
    yield go
    for p in pages: p.context.close()


def agents(view): p = view('agents'); p.wait_for_selector('[data-ag-detail] h2'); return p
def agent(p, i): p.locator(f"[data-pick-agent='{i}']").click()
def sent(W, m, part): return [x for x in W.log if x[0] == m and part in x[1]]


def test_복제는_저장할_때_처음_만들어지고_그만두면_사본이_남지_않는다(W, view):
    p = agents(view); p.locator('[data-clone]').first.click(); form = p.locator('[data-ag-form]'); expect(form.locator("[data-f='name']")).to_have_value('냉각 긴급 대응 에이전트 사본'); assert not W.log
    form.locator("[data-f='goal']").fill('우리 쿨러를 본다'); p.locator('[data-f-cancel]').click(); p.locator('.confirm-dialog button[value=ok]').click(); expect(form).to_have_count(0); assert not W.log and p.locator('[data-resume]').count() == 0
    p.locator('[data-clone]').first.click(); p.locator('[data-ag-form] button[type=submit]').click(); expect(p.locator('[data-ag-detail] h2').first).to_contain_text('냉각 긴급 대응 에이전트 사본')
    [(_, _, body)] = sent(W, 'POST', '/api/agents'); assert body['tools'] == ['neo4j', 'hyd-dmn', 'enterprise'] and body['skills'] == ['cooling-emergency-response'] and 'allTools' not in body


def test_쓰던_에이전트_폼은_다른_줄_다른_화면_새로_고침_뒤에도_이어_쓴다(W, view):
    p = agents(view); p.locator('[data-new-agent]').click(); p.locator("[data-f='name']").fill('야간 점검'); p.locator("[data-f='goal']").fill('밤에 본다')
    expect(p.locator("[data-resume='agent:new']")).to_contain_text('야간 점검')      # 쓰기 시작하면 목록 맨 위에 「저장 안 함」 줄이 생긴다
    agent(p, 'agent:handover'); expect(p.locator('[data-ag-detail] h2').first).to_contain_text('교대 인수인계'); p.locator("[data-resume='agent:new']").click(); expect(p.locator("[data-f='goal']")).to_have_value('밤에 본다')
    open_screen(p, 'mcp'); open_screen(p, 'agents'); expect(p.locator("[data-f='goal']")).to_have_value('밤에 본다'); p.reload(); p.wait_for_function('() => window.hydMenu'); open_screen(p, 'agents'); p.locator("[data-resume='agent:new']").click(); expect(p.locator("[data-f='name']")).to_have_value('야간 점검')
    p.locator('[data-ag-form] button[type=submit]').click(); expect(p.locator("[data-resume]")).to_have_count(0); assert sent(W, 'POST', '/api/agents')[0][2]['name'] == '야간 점검'


def test_쓰던_것의_줄은_이름을_치는_대로_그_이름이다(W, view):
    """11회차 녹화(2026-12-26): 이름을 다 쳐도 왼쪽 「쓰던 것」 줄에는 첫 글자만 남았다 — 목록을 처음 고칠 때 한 번만 그렸다. 한 번에 채워 넣는 시험은 이것을 보지 못한다."""
    p = agents(view); p.locator('[data-new-agent]').click(); p.locator("[data-f='name']").press_sequentially('야간 점검'); line = p.locator("[data-resume='agent:new'] .row-title"); expect(line).to_have_text('야간 점검')
    p.locator("[data-f='name']").fill(''); expect(line).to_have_text('새 에이전트'); assert p.evaluate("document.activeElement.dataset.f") == 'name'
    p.locator("[data-f='goal']").press_sequentially('밤에 본다'); expect(line).to_have_text('새 에이전트')
    p.locator("[data-ag-tab='skills']").click(); p.locator('[data-new-skill]').click(); p.locator("[data-f='skill_name']").press_sequentially('night-check'); expect(p.locator("[data-resume='skill:new'] .row-title")).to_have_text('night-check')
    open_screen(p, 'mcp'); p.wait_for_selector('.mcp-tool'); p.evaluate("hydCourseAccess.access.actions['tool_servers.register'].allowed = true; hydCourseAccess.apply()"); p.locator('#mcpAdd').click()
    p.locator("#mcpForm [data-f='name']").press_sequentially('my-stock'); expect(p.locator("#mcpServers [data-resume='new'] .row-title")).to_have_text('my-stock')


def test_고치던_에이전트는_저장된_내용_위에_알리고_이어_쓰거나_버린다(W, view):
    p = agents(view); agent(p, 'agent:u-1'); p.locator('[data-edit-agent]').click(); p.locator("[data-f='goal']").fill('고치던 목표'); agent(p, 'agent:cooling'); expect(p.locator("[data-pick-agent='agent:u-1'] .tag")).to_have_text('저장 안 함')
    agent(p, 'agent:u-1'); expect(p.locator('.ag-left')).to_contain_text('고치던 것이 저장되지 않았습니다'); expect(p.locator('[data-ag-detail] .pane-title')).to_contain_text('점검 기록을 읽고'); p.locator('.ag-left [data-resume]').click(); expect(p.locator("[data-f='goal']")).to_have_value('고치던 목표')
    agent(p, 'agent:cooling'); agent(p, 'agent:u-1'); p.locator('.ag-left [data-drop]').click(); p.locator('.confirm-dialog button[value=ok]').click(); expect(p.locator('.ag-left')).to_have_count(0); assert not W.log


def test_지워진_도구_서버만_쓰던_에이전트가_말없이_모든_서버를_쓰게_되지_않는다(W, view):
    p = agents(view); agent(p, 'agent:u-1'); p.locator('[data-edit-agent]').click(); servers = p.locator('[data-ag-servers]'); expect(servers).to_contain_text('등록 안 됨'); assert p.locator("[name='agTools'][value='some']").is_checked()
    save = p.locator('[data-ag-form] button[type=submit]'); save.click(); expect(p.locator('[data-ag-form] .alert')).to_contain_text('등록되지 않은 도구 서버가 남아 있습니다'); servers.locator("[value='my-old-server']").uncheck(); save.click()
    expect(p.locator('[data-ag-form] .alert')).to_contain_text('하나 이상 고르거나 「모두 쓰기」'); assert not W.log
    p.locator("[name='agTools'][value='all']").check(); expect(servers).to_be_hidden(); save.click(); expect(p.locator('[data-ag-form]')).to_have_count(0); assert sent(W, 'PUT', '/api/agents/')[0][2]['tools'] == []


def test_저장이_거절돼도_쓰던_것이_그대로이고_작업_규칙_글이_서식대로_다시_그려진다(W, view):
    W.fail[('POST', '/api/agents')] = (409, '이름이 「야간」인 에이전트가 이미 있습니다. 다른 이름을 적으세요'); p = agents(view); p.locator('[data-new-agent]').click(); p.locator("[data-f='name']").fill('야간'); p.locator("[data-f='goal']").fill('본다'); p.locator('[data-ag-form] button[type=submit]').click()
    expect(p.locator('[data-ag-form] .alert')).to_contain_text('이름이 「야간」인 에이전트가 이미 있습니다'); expect(p.locator("[data-f='goal']")).to_have_value('본다'); p.wait_for_function("document.querySelector('[data-ag-form] .doc h2')")


def test_담당을_바꾸지_못하면_까닭이_그_줄에_남는다(W, view):
    p = agents(view); p.locator("[data-ag-tab='assign']").click(); p.locator("select[data-map='Process_1|Activity_0ai']").select_option('agent:u-1'); row = p.locator('.ag-map').first; expect(row).to_contain_text('바꾸지 못함'); expect(row).to_contain_text('저장된 답이 없어')


def test_쓰던_서버_등록_폼은_남고_접속_헤더는_이_창에_적어_두지_않는다(W, view):
    p = view('mcp'); p.wait_for_selector('.mcp-tool'); p.evaluate("hydCourseAccess.access.actions['tool_servers.register'].allowed = true; hydCourseAccess.apply()"); p.locator('#mcpAdd').click(); f = lambda k: p.locator(f"#mcpForm [data-f='{k}']")
    f('name').fill('my-stock'); f('url').fill('http://host.docker.internal:8301/mcp'); f('headers').fill('Authorization=Bearer abc-비밀'); p.locator("[data-name='hyd-dmn']").click(); expect(p.locator("[data-resume='new']")).to_contain_text('my-stock'); p.locator("[data-resume='new']").click(); expect(f('headers')).to_have_value('Authorization=Bearer abc-비밀')
    assert 'abc-비밀' not in p.evaluate('JSON.stringify({...sessionStorage}) + JSON.stringify({...localStorage})'); p.reload(); p.wait_for_function('() => window.hydMenu'); open_screen(p, 'mcp'); p.locator("[data-resume='new']").click()
    expect(f('url')).to_have_value('http://host.docker.internal:8301/mcp'); expect(f('headers')).to_have_value(''); expect(p.locator('#mcpForm')).to_contain_text('적어 둔 헤더가 지워졌습니다')


def test_도구_입력_칸은_무엇을_넣는지_말하고_틀린_묶음은_한국어로_짚는다(W, view):
    p = view('mcp'); p.locator('[data-try]').first.click(); box = p.locator('.mcp-sub'); assert '입력 칸(원래 이름' not in box.inner_text(); expect(box).to_contain_text('볼 부분'); p.locator("[data-key='asset']").fill('HYD-01'); p.locator("[data-key='filter']").fill('{"a": 1,'); p.locator('#mcpCall').click()
    said = p.locator('#mcpResult .alert'); expect(said).to_contain_text('쉼표, 따옴표, 괄호의 짝'); assert not re.search('[A-Za-z]{3,} [a-z]+ ', said.inner_text()) and not W.log


def test_연결이_끊긴_서버의_까닭은_한_번만_말하고_다시_시도할_수_있다(W, view):
    W.extra.down.add('neo4j'); p = view('mcp'); d = p.locator('#mcpDetail'); expect(d).to_contain_text('지금 이 서버에 연결되지 않습니다'); assert d.inner_text().count('주소에서 응답이 없습니다') == 1 and d.locator('.alert').count() == 1 and '고를 수 있음' not in d.inner_text()
    W.extra.down.clear(); p.locator('#mcpAgain').click(); expect(p.locator('.mcp-tool')).to_have_count(1)


def test_다시_열면_방금_만든_에이전트가_쓰는_곳에_나온다(W, view):
    p = view('mcp'); p.wait_for_selector('.mcp-tool'); expect(p.locator('.mcp-uses summary')).to_contain_text('에이전트 2'); open_screen(p, 'agents'); W.extra.agents.append(dict(W.extra.agents[0], id='agent:u-9', name='새것')); open_screen(p, 'mcp'); expect(p.locator('.mcp-uses summary')).to_contain_text('에이전트 3')


HIST = [{'id': 'ask_agent.q1', 'question': '원인은', 'state': 'done', 'verdict': 'answered', 'agent': {'name': '인공지능 에이전트'}, 'started': T}]
def test_근거는_도구_확인_여부_요약_실제_결과_쿼리_차례로_줄이_맞는다(W, view):
    W.extra.ask, W.extra.history = answered(), HIST; p = view('ask'); p.locator('[data-ask-open]').first.click(); p.locator('.ask-evidence > summary').click(); e = p.locator('.ask-evid > li').first; p.wait_for_function("document.querySelector('.ask-ev-head').innerText")      # 접기가 펼쳐지는 동안에는 innerText 가 비어 있다
    assert e.locator('.ask-ev-head').inner_text().split('\n') == ['지식 그래프 조회', '실행 기록에서 확인됨']; e.locator('.ask-ev-result > summary').click(); p.wait_for_function("document.querySelector('.ask-ev-result thead').innerText"); assert e.locator('thead th').all_inner_texts() == ['원인', '사전확률', '증거', '기준'] and e.locator('tbody tr').count() == 3
    y = [n.bounding_box()['y'] for n in (e.locator('.ask-ev-head'), e.locator('.ask-ev-sum'), e.locator('.ask-ev-result'), e.locator('details.raw').last)]; assert y == sorted(y)
    assert p.locator('.ask-ev-head .tag').all_inner_texts() == ['실행 기록에서 확인됨', '실행 기록에서 확인됨', '실행 기록에 없음']


def test_읽기가_한_번_끊긴_것을_질문_실패라_하지_않고_다시_읽히면_사라진다(W, view):
    W.extra.ask, W.extra.history = answered('running', result=None), HIST; p = view('ask'); p.locator('[data-ask-open]').first.click(); p.wait_for_selector('[data-ask-now-text]'); W.extra.down.add('ask'); err = p.locator('[data-ask-err]'); expect(err).to_contain_text('연결이 끊겨 다시 읽는 중입니다', timeout=9000); assert '처리하지 못했' not in err.inner_text()
    W.extra.down.clear(); W.extra.ask = answered(); expect(p.locator('.ask-answer')).to_be_visible(timeout=9000); assert err.inner_text() == ''


def test_적던_질문은_새로_고쳐도_남는다(W, view):
    p = view('ask'); p.locator('#askText').fill('1호기 유온은'); p.reload(); p.wait_for_function('() => window.hydMenu'); open_screen(p, 'ask'); expect(p.locator('#askText')).to_have_value('1호기 유온은')
