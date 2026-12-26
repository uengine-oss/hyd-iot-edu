"""새 흐름 화면(flows.js · definitionDeploy.js · flow.js): 그림이 차례표이고 옆 판이 한 단계만 묻는다. 고친 것은 저절로 저장되고 남는다.
진짜 화면 파일을 진짜 브라우저로 열고, 흐름의 답은 진짜 서버 코드(flows_api · flow_deploy · bpmn_import · instances 의 배포)가 준다. DB 자리만 메모리다(memory_flows)."""
import copy, json, re
import pytest
from playwright.sync_api import sync_playwright, expect
from conftest import open_screen
from flow_screen import World, opened
import student_drawing as d


@pytest.fixture(scope='module')
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(); yield b; b.close()


@pytest.fixture
def W(monkeypatch): return World(monkeypatch)


@pytest.fixture
def view(browser, W):
    pages = []
    def go(w=1366, tab='flows'): pages.append(opened(browser, W, w, tab=tab)); return pages[-1]
    yield go
    for p in pages: p.context.close()


def pick(p, did):
    p.locator(f"#flowList [data-open='{did}']").click(); p.wait_for_function(f"document.querySelector('#flowList [aria-current]')?.dataset.open === '{did}' && document.querySelector('#flowPlan .row')")
def step(p, sid): p.locator(f"#flowPlan [data-step='{sid}']").click(); p.wait_for_selector('#flowStep[open]')
def close(p): p.locator('#flowStep header [data-step-close]').click(); expect(p.locator('#flowStep')).not_to_be_visible()
def saved(p): p.wait_for_function("(() => { const n = document.querySelector('#flowHead [data-flow-saved]'); return n && /^저장됨 \\d\\d:\\d\\d$/.test(n.textContent); })()", timeout=9000)
def mapping(W, did='Process_1'): return W.api('GET', f'/api/flows/{did}')[1]['mapping']
def part(m, n): m = copy.deepcopy(m); m['tasks'] = dict(list(m['tasks'].items())[:n]); return m
def primary(p): return p.locator('#flowHead .pane-acts > button.btn:not([data-variant])')


def test_그림을_넣고_하나씩_정하고_등록하고_배포하고_고친_뒤_다시_배포한다(W, view):
    p = view(); p.locator('#flowImportOpen').click()
    p.set_input_files('#flowFile', {'name': '쿨러.bpmn', 'mimeType': 'application/xml', 'buffer': d.COOL1.encode()}); p.locator('#flowImport').click()
    p.wait_for_selector('#flowPlan .row')
    assert p.locator('#flowPlan .row').count() == 9 and '0 / 9' in p.locator('#flowPlan h3').inner_text()
    assert p.locator('#flowHead h2').inner_text().startswith('쿨러 경보 처리')      # 이름은 그림에 적은 이름
    expect(primary(p)).to_have_text('다음: 언제 시작할지 정하기')
    primary(p).click(); box = p.locator('#flowStep')
    box.get_by_label('쿨러 성능 저하').check(); box.get_by_role('button', name='다음: 원인 진단 · 조치 제안').click()
    box.get_by_role('radio', name='AI').click(); box.locator("[data-f='part.task:decide']").click(); box.locator("[data-f='agent']").select_option('agent:cooling')
    box.get_by_role('button', name='다음: 운전원 승인').click(); box.locator("[data-f='part.task:select-or-reject']").click(); box.locator("[data-f='role']").select_option('운전원')
    box.get_by_role('button', name=re.compile('^다음')).click(); box.locator("[data-f='timer.n']").fill('10')
    box.get_by_role('button', name='다음: 승인?').click(); box.locator("[data-f='fork.var']").select_option('approval')
    box.locator("[data-road='Flow_4'] select").select_option('"승인"')
    assert box.locator("[data-road='Flow_7'] select").input_value() == 'else'      # 그림에서 빗금 그은 길은 켜진 채로 나온다
    for sid, outcome in (('Activity_2cm', None), ('Activity_3rp', '정상'), ('Activity_4rj', '반려'), ('Activity_5nt', '승인 지연')):
        box.get_by_role('button', name=re.compile('^다음')).click(); p.wait_for_function(f"document.querySelector('#flowStepBody [data-f]')")
        box.locator(f"[data-f='part.{'task:command' if outcome is None else 'svc:report'}']").click()
        if outcome: box.locator("[data-f='cfg.outcome']").select_option(outcome)
    box.locator("[data-cfg-add='notify']").click(); box.locator("[data-f='cfg.notify.0.role']").select_option(label='생산관리자')
    close(p); saved(p)
    got = mapping(W); want = copy.deepcopy(d.S6); want['name'] = got['name']; assert got == want
    expect(primary(p)).to_have_text('판본 1 등록'); primary(p).click()
    expect(primary(p)).to_have_text('판본 1 배포', timeout=9000); primary(p).click()
    said = p.locator('#deployEffects'); expect(said).to_contain_text('지금 「냉각 긴급 대응」이 받는 쿨러 성능 저하 경보를 이 흐름이 받습니다.')
    p.locator('#flowDeployDo').click(); expect(p.locator('#flowDeploy .field-error')).to_have_text('사유를 적으세요.')      # 사유 없이는 보내지 않는다
    assert not [x for x in W.log if x[1].endswith('/deploy')]
    p.fill('#deployReason', '승인이 늦으면 알리려고'); p.locator('#flowDeployDo').click()
    expect(p.locator('#flowNote')).to_contain_text('판본 1을 배포했습니다'); expect(primary(p)).to_have_text(re.compile('결함 시뮬레이션에서 경보 내기'))
    assert p.locator("#flowList [data-open='c3_cooling'] .tag").inner_text() == '내 흐름이 대신 받는 중' and p.locator("#flowList [data-open='Process_1'] .tag").inner_text() == '운영 중'
    # 배포한 뒤 고치면 그 자리에 다음 할 일이 나온다
    step(p, 'Event_4b'); p.fill("[data-f='timer.n']", '1'); close(p); saved(p)
    expect(primary(p)).to_have_text('판본 2 등록'); expect(p.locator('#flowHead')).to_contain_text('고친 것은 아직 등록하지 않았습니다'); primary(p).click()
    expect(primary(p)).to_have_text('판본 2 배포', timeout=9000); primary(p).click()
    expect(p.locator('#deployEffects')).to_contain_text('지금 판본 1이 받는 쿨러 성능 저하 경보를 판본 2가 받습니다.'); assert p.input_value('#deployReason') == ''      # 앞 배포의 사유가 따라오지 않는다
    p.fill('#deployReason', '1분으로 줄임'); p.locator('#flowDeployDo').click(); expect(p.locator('#flowHead')).to_contain_text('운영 판본 2')
    assert W.repo.deployed_version('Process_1') == '2' and [x['reason'] for x in W.repo.deploys if x['proc_def_id'] == 'Process_1'] == ['승인이 늦으면 알리려고', '1분으로 줄임']
    assert not p.errors, p.errors


@pytest.mark.parametrize('xml, m, rows, takes', [(d.COOL2, d.S9, 13, '지금 「냉각 긴급 대응」이 받는 쿨러 성능 저하 경보'), (d.FLOW14, d.S14, 22, '지금 「예비품 구매」가 받는 예비품 재고 기준 이탈 경보')], ids=['단계 아홉', '단계 열넷'])
def test_긴_그림도_다_정하면_등록하고_배포한다(W, view, xml, m, rows, takes):
    W.add('Process_long', xml, mapping=m); p = view(); pick(p, 'Process_long'); assert p.locator('#flowPlan .row').count() == rows and f'{rows} / {rows}' in p.locator('#flowPlan h3').inner_text(), p.locator('#flowPlan').inner_text()
    primary(p).click(); expect(primary(p)).to_have_text('판본 1 배포', timeout=9000); primary(p).click(); expect(p.locator('#deployEffects')).to_contain_text(takes); p.fill('#deployReason', '바꿔 봄'); p.locator('#flowDeployDo').click(); expect(p.locator('#flowHead')).to_contain_text('운영 판본 1'); assert not p.errors, p.errors


def test_다른_줄을_눌러도_새로_고쳐도_다른_화면에_다녀와도_고친_것이_남는다(W, view):
    W.add('Process_1', d.COOL1, mapping=d.S6); p = view(); pick(p, 'Process_1'); step(p, 'Event_4b'); p.fill("[data-f='timer.n']", '7'); close(p)
    pick(p, 'c3_cooling'); pick(p, 'Process_1'); expect(p.locator("#flowPlan [data-step='Event_4b']")).to_contain_text('7분이 지나면')
    # 저장이 되지 않는 동안 새로 고쳐도 남는다
    W.fail[('PUT', '/mapping')] = (503, '흐름 엔진이 켜지는 중입니다'); step(p, 'Event_4b'); p.fill("[data-f='timer.n']", '3'); close(p)
    expect(p.locator('#flowSaveError')).to_contain_text('고친 것은 이 창에 남아 있습니다'); expect(p.locator('#flowHead [data-flow-saved]')).to_have_text('저장하지 못했습니다'); assert primary(p).is_disabled()
    p.reload(); W.fail.clear(); p.wait_for_function('() => window.hydMenu'); open_screen(p, 'flows'); pick(p, 'Process_1')
    expect(p.locator("#flowPlan [data-step='Event_4b']")).to_contain_text('3분이 지나면'); saved(p); assert mapping(W)['timers'] == {'Event_4b': 'PT3M'}
    open_screen(p, 'agents'); open_screen(p, 'flows'); expect(p.locator("#flowPlan [data-step='Event_4b']")).to_contain_text('3분이 지나면')


def test_저장하지_못하면_저절로_다시_보낸다(W, view):
    W.add('Process_1', d.COOL1, mapping=d.S6); p = view(); pick(p, 'Process_1'); W.fail[('PUT', '/mapping')] = (503, '잠깐 끊겼습니다'); step(p, 'Event_4b'); p.fill("[data-f='timer.n']", '4'); close(p)
    expect(p.locator('#flowSaveError')).to_contain_text('잠깐 끊겼습니다'); W.fail.clear(); saved(p); assert mapping(W)['timers']['Event_4b'] == 'PT4M' and p.locator('#flowSaveError').inner_text() == ''


def test_칸_하나를_덜_채워도_다른_단계는_저장되고_까닭은_그_줄과_그_칸에_붙는다(W, view):
    m = part(d.S6, 3); W.add('Process_1', d.COOL1, mapping=m); p = view(); pick(p, 'Process_1'); step(p, 'Activity_3rp'); p.locator("[data-f='part.svc:report']").click()
    p.wait_for_selector("[data-f='cfg.outcome']"); p.wait_for_timeout(500); assert p.locator("#flowStep .field-error:visible").count() == 0      # 막 고른 단계의 빈 칸을 바로 붉게 하지 않는다
    close(p); row = p.locator("#flowPlan [data-step='Activity_3rp']"); expect(row).to_have_attribute('data-state', 'todo'); expect(row).to_contain_text('처리 결과')
    step(p, 'Activity_3rp'); expect(p.locator("[data-err='cfg.outcome']")).to_be_visible()      # 나갔다 온 단계는 그 칸 아래에서 말한다
    close(p); step(p, 'Activity_4rj'); p.locator("[data-f='part.svc:report']").click(); p.locator("[data-f='cfg.outcome']").select_option('반려'); close(p); saved(p)
    assert mapping(W)['tasks']['Activity_4rj'] == {'part': 'svc:report', 'config': {'outcome': '반려'}} and mapping(W)['tasks']['Activity_3rp'] == {'part': 'svc:report'}


def test_쓰는_동안_저장이_돌아와도_글자와_커서가_그대로다(W, view):
    W.add('Process_1', d.COOL1, mapping=d.S6); p = view(); pick(p, 'Process_1'); step(p, 'Activity_3rp'); area = p.locator("[data-f='cfg.summary']"); area.click()
    for ch in '유온이 내려가 정상입니다': p.keyboard.type(ch); p.wait_for_timeout(120)
    p.wait_for_timeout(1200); p.keyboard.type('.'); assert area.input_value() == '유온이 내려가 정상입니다.' and p.evaluate("document.activeElement.dataset.f") == 'cfg.summary'
    close(p); saved(p); assert mapping(W)['tasks']['Activity_3rp']['config']['summary'] == '유온이 내려가 정상입니다.'


def test_종류나_시작_조건을_바꿨다_돌아오면_앞서_정한_것이_되살아난다(W, view):
    W.add('Process_1', d.COOL1, mapping=d.S6); p = view(); pick(p, 'Process_1'); step(p, 'Activity_5nt'); p.locator('[data-kinds-open]').click(); p.locator("[data-f='part.task:reobserve']").click()
    p.locator('[data-kinds-open]').click(); p.locator("[data-f='part.svc:report']").click(); assert p.locator("[data-f='cfg.outcome']").input_value() == '승인 지연'; close(p)
    step(p, 'Event_0s1'); p.locator("[data-f='start.kind.human']").check(); p.locator("[data-f='start.kind.alert']").check(); assert p.locator("[data-f='pattern.COOLER_DEGRADATION']").is_checked(); close(p); saved(p)
    assert mapping(W) == d.S6


def test_내가_만든_고르기_칸으로_갈리고_고른_값은_글_그대로_저장된다(W, view):
    W.add('Process_check', d.ASK); p = view(); pick(p, 'Process_check'); step(p, 'T_1'); p.locator("[data-f='part.human']").click(); p.locator("[data-f='role']").select_option('운전원'); p.locator("[data-list-add='fields']").click()
    p.locator("[data-f='fields.0.text']").click(); p.keyboard.type('다시 써야 하나요?'); p.locator("[data-f='fields.0.type']").select_option('select'); p.locator("[data-f='fields.0.items']").fill('예, 아니요'); p.keyboard.press('Tab'); close(p); saved(p)
    key = mapping(W, 'Process_check')['tasks']['T_1']['fields'][0]; assert key['items'] == ['예', '아니요'] and re.fullmatch('[a-z_0-9]+', key['key'])      # 값 이름은 비워 두면 저절로 붙는다
    step(p, 'G_1'); p.locator("[data-f='fork.var']").select_option(key['key']); road = p.locator("[data-road='F4'] select")
    assert '「예」일 때' in road.inner_text(); road.select_option('"예"'); close(p); saved(p); assert mapping(W, 'Process_check')['flows'] == {'F4': {'var': key['key'], 'op': '==', 'value': '예'}, 'F6': {'default': True}}


def test_숫자로_갈리는_길은_숫자와_비교로_정한다(W, view):
    m = {'name': '', 'start': {'kind': 'alert', 'patterns': ['SPARE_BELOW_MIN']}, 'lanes': {}, 'timers': {}, 'tasks': {'T_ai': {'part': 'task:decide', 'agent': 'agent:spare-buy'}, 'T_ok1': {'part': 'task:select-or-reject', 'role': '구매 담당'}}, 'flows': {'F8': {'default': True}}}
    W.add('Process_14', d.FLOW14, mapping=m); p = view(); pick(p, 'Process_14'); step(p, 'G_2'); p.locator("[data-f='fork.var']").select_option('approved_amount')
    road = p.locator("[data-road='F7']"); road.locator('input').fill('300'); road.locator('select').select_option('>'); close(p); saved(p)
    assert mapping(W, 'Process_14')['flows']['F7'] == {'var': 'approved_amount', 'op': '>', 'value': 300}; expect(p.locator("#flowPlan [data-step='G_2']")).to_contain_text('300만 원보다 클 때 → 구매팀장 승인')


def test_앞_단계가_내지_않는_값이_필요한_종류는_까닭과_함께_고를_수_없다(W, view):
    m = part(d.S6, 1); m['tasks'].update({k: {'part': 'svc:report', 'config': {'outcome': '알림'}} for k in ('Activity_1ok', 'Activity_2cm', 'Activity_3rp', 'Activity_4rj', 'Activity_5nt')}); W.add('Process_1', d.COOL1, mapping=m)
    p = view(); pick(p, 'Process_1'); step(p, 'Activity_2cm'); p.locator('[data-kinds-open]').click(); c = p.locator(".flow-opt:has([data-f='part.task:command'])"); assert c.locator('input').is_disabled(); expect(c).to_contain_text('단계가 있어야 합니다')


def test_그림에서_고칠_곳은_줄이_아니라_위에_모이고_다음_할_일은_고친_그림이다(W, view):
    m = {'name': '', 'start': {'kind': 'human', 'fields': []}, 'lanes': {}, 'timers': {}, 'flows': {}, 'tasks': {t: {'part': 'svc:report', 'config': {'outcome': '알림'}} for t in ('T_1', 'T_2', 'T_3')}}
    W.add('Process_bad', d.BAD, mapping=m); p = view(); pick(p, 'Process_bad'); expect(p.locator('#flowFix')).to_contain_text('그림에서 고칠 곳 2건'); expect(primary(p)).to_have_text('고친 그림 가져오기'); primary(p).click()
    p.set_input_files('#flowFile', {'name': '고침.bpmn', 'mimeType': 'application/xml', 'buffer': d.BAD.replace('sourceRef="T_1" targetRef="T_3"', 'sourceRef="T_2" targetRef="T_3"').encode()}); p.locator('#flowImport').click()
    expect(p.locator('#flowNote')).to_contain_text('고친 그림을 가져왔습니다'); expect(p.locator('#flowNote')).to_contain_text('단계 3개는 앞서 정한 그대로입니다'); assert p.locator('#flowFix').inner_text() == ''; expect(primary(p)).to_have_text('판본 1 등록')


def test_이름이_같은_다른_그림이면_덮기_전에_묻는다(W, view):
    W.add('Process_1', d.COOL1, mapping=d.S6); p = view(); p.locator('#flowImportOpen').click(); other = d.FLOW14.replace('Process_spare14', 'Process_1')
    p.set_input_files('#flowFile', {'name': 'spare.bpmn', 'mimeType': 'application/xml', 'buffer': other.encode()}); p.locator('#flowImport').click(); p.wait_for_selector('#flowAsNew'); assert mapping(W) == d.S6
    p.locator("#flowList [data-open='c3_pm']").click(); p.locator('#flowImportOpen').click(); assert p.evaluate("document.querySelector('#flowFile').files[0].name") == 'spare.bpmn'      # 다른 줄을 보고 와도 고른 파일이 남는다
    p.locator('#flowImport').click(); p.locator('#flowAsNew').click(); p.wait_for_selector('#flowPlan .row'); assert p.locator('#flowPlan .row').count() == 22 and mapping(W) == d.S6 and len(W.api('GET', '/api/flows')[1]['drafts']) == 5
    # 이름만 다른 그림: 어느 이름이 부딪혔는지 말하고, 사라진 단계가 없으면 「0개의 설정이 없어집니다」라고 하지 않는다
    renamed, asked = re.sub(r'(<bpmn:participant [^>]*name=")[^"]*', r'\1내 둘째 경보', d.COOL1), "() => document.querySelector('#flowAsNew').closest('.alert').parentElement.innerText"
    p.locator('#flowImportOpen').click(); p.set_input_files('#flowFile', {'name': 'second.bpmn', 'mimeType': 'application/xml', 'buffer': renamed.encode()}); p.locator('#flowImport').click(); p.wait_for_selector('#flowAsNew')
    said = p.evaluate(asked); assert '「내 둘째 경보」' in said and '설정이 없어집니다' not in said, said


def test_그림은_늘_학생이_그린_배치_그대로이고_지우고_다시_만들면_새_그림이다(W, view):
    W.add('Process_1', d.COOL1, mapping=d.S6, register=True); p = view(); pick(p, 'Process_1'); p.wait_for_selector('#flowPicture .djs-shape'); at = "() => { const F = document.querySelector('#flowPicture')._flow; const e = F.D.viewer.get('elementRegistry').get('Activity_1ok'); return e && [e.x, e.y]; }"
    want = [int(float(x)) for x in re.search(r'Activity_1ok_di".*?x="([\d.]+)" y="([\d.]+)"', d.COOL1).groups()]; p.wait_for_function("document.querySelector('#flowPicture')._flow?.D"); assert p.evaluate(at) == want
    open_screen(p, 'agents'); open_screen(p, 'flows'); p.wait_for_function("document.querySelector('#flowPicture')._flow?.D"); assert p.evaluate(at) == want
    p.locator('#flowMore-trigger').click(); p.locator('[data-flow-delete]').click(); p.locator('.confirm-dialog button[value=ok]').click(); p.wait_for_function("!document.querySelector(\"#flowList [data-open='Process_1']\")")
    p.locator('#flowImportOpen').click(); p.set_input_files('#flowFile', {'name': 'x.bpmn', 'mimeType': 'application/xml', 'buffer': d.COOL2.encode()}); p.locator('#flowImport').click(); p.wait_for_selector('#flowPlan .row'); p.wait_for_function("document.querySelector('#flowPicture')._flow?.D?.viewer.get('elementRegistry').get('Activity_6ob')", timeout=9000)


def test_경보에서_내리고_지울_수_있고_배포된_흐름을_지우려_하면_그_길을_보인다(W, view):
    W.add('Process_1', d.COOL1, mapping=d.S6, register=True, deploy='1'); p = view(); pick(p, 'Process_1'); p.locator('#flowMore-trigger').click(); p.locator('[data-flow-delete]').click(); p.locator('.confirm-dialog button[value=ok]').click()
    expect(p.locator('#flowNote')).to_contain_text('지우지 못했습니다'); p.locator('#flowNote [data-flow-withdraw]').click(); p.wait_for_function("!document.querySelector('#flowDeployDo').disabled"); p.fill('#deployReason', '실습 끝'); p.locator('#flowDeployDo').click()
    expect(p.locator('#flowNote')).to_contain_text('이제 「냉각 긴급 대응」이 받습니다'); assert p.locator("#flowList [data-open='c3_cooling'] .tag").inner_text() == '운영 중' and W.repo.deployed_version('Process_1') is None
    assert p.locator("#flowList [data-open='Process_1'] .tag").inner_text() == '경보에서 내림'      # 배포했다가 내린 것이다 — 「배포 전」이 아니다
    # 목록만이 아니라 머리와 판본 · 배포 접기도 같은 사실을 말한다(2026-12-23 화면 검토 1-12: 「판본 1은 아직 배포하지 않았습니다」)
    head = p.locator('#flowHead'); expect(head).to_contain_text(re.compile(r'판본 1을 \d\d?\. \d\d?\. \d\d:\d\d에 경보에서 내렸습니다')); expect(head).not_to_contain_text('아직 배포하지 않았습니다')
    expect(p.locator('#deploySummary')).to_have_text('판본 1개 · 경보에서 내림')
    assert p.locator('#deployVersions .flow-ver-acts button').all_text_contents() == ['기본 제공 흐름과 비교', '배포']      # 되돌아갈 앞 판본이 없으니 「되돌리기」가 아니라 다시 배포한다
    # 내린 뒤 고쳐서 새 판본을 등록하면 그 판본만 「아직 배포하지 않았습니다」다. 다시 배포하면 내렸다는 말은 사라진다
    step(p, 'Event_4b'); p.fill("[data-f='timer.n']", '3'); close(p); saved(p); expect(head).to_contain_text('고친 것은 아직 등록하지 않았습니다'); primary(p).click()
    expect(primary(p)).to_have_text('판본 2 배포', timeout=9000); expect(head).to_contain_text('경보에서 내렸습니다'); expect(head).to_contain_text('판본 2는 아직 배포하지 않았습니다')
    primary(p).click(); p.wait_for_function("!document.querySelector('#flowDeployDo').disabled"); p.fill('#deployReason', '다시'); p.locator('#flowDeployDo').click()
    expect(head).to_contain_text('운영 판본 2'); expect(head).not_to_contain_text('내렸습니다'); expect(p.locator('#deploySummary')).to_have_text('판본 2개 · 운영 2'); assert not p.errors, p.errors


def test_고르지_않은_에이전트를_고른_것처럼_보이지_않는다(W, view):
    """1-22: 「누가 맡나요?」에 「인공지능 에이전트」가 골라져 있는데 그 아래 빨간 글씨는 「어느 AI 에이전트가 맡을지 고르세요」였다."""
    m = copy.deepcopy(d.S6); m['tasks']['Activity_0ai'] = {'part': 'task:decide'}
    W.add('Process_1', d.COOL1, mapping=m); p = view(); pick(p, 'Process_1'); step(p, 'Activity_0ai')
    who = p.locator("#flowStep [data-f='agent']"); assert who.input_value() == '' and who.locator('option:checked').inner_text() == '고르세요'
    expect(p.locator("#flowPlan [data-step='Activity_0ai'] .tag")).to_have_text('고를 것')
    who.select_option('agent:cooling')
    expect(p.locator('#flowStepBody')).to_contain_text('추천안과 뽑히지 않은 안을 올린다')      # 에이전트의 목표 글(업무 DB)은 AI 가 읽는 글이라 그대로 두고, 화면에서만 「지는 대안」을 쉬운 말로 읽는다
    close(p); saved(p); assert mapping(W)['tasks']['Activity_0ai']['agent'] == 'agent:cooling'


def test_늦었다는_보고는_비워_두면_실제로_갈_글을_칸_밑에서_말한다(W, view):
    m = copy.deepcopy(d.S6); m['timers'] = {'Event_4b': 'PT2M'}
    W.add('Process_1', d.COOL1, mapping=m); p = view(); pick(p, 'Process_1')
    expect(p.locator("#flowPlan [data-step='Event_4b'] .flow-row-note")).to_have_text('그림의 시계에는 「10분」이라고 적혀 있지만, 여기서 정한 2분이 지나면 울립니다')
    step(p, 'Activity_5nt'); f = lambda k: p.locator('#flowStepBody .field', has=p.locator(f"[data-f='cfg.{k}']"))
    expect(f('title')).to_contain_text('비워 두면 「HYD-01 운전원 승인」으로 보냅니다.'); expect(f('summary')).to_contain_text('비워 두면 「운전원 승인을 2분째 기다리고 있습니다. 처리 건에서 승인하거나 반려하세요」로 보냅니다.')
    # 다른 보고는 그 글이 아니다
    p.get_by_role('button', name='이전', exact=True).click(); expect(p.locator('#flowStepTitle')).to_have_text('결과 보고: 반려'); expect(f('title')).to_contain_text('비워 두면 설비 이름으로 제목을 만듭니다.'); assert not p.errors, p.errors


def test_갈림에서_고르는_값에_내부_ID가_없고_이미_고른_것은_남는다(W, view):
    m = copy.deepcopy(d.S6); W.add('Process_1', d.COOL1, mapping=m); p = view(); pick(p, 'Process_1'); step(p, 'Gateway_1a')
    names = lambda: [x.split(' — ')[0] for x in p.locator("#flowStep [data-f='fork.var'] option").all_inner_texts()]
    assert {'승인 결과', '승인한 사람'} <= set(names()) and not [x for x in names() if ' ID' in x or '원래 이름' in x], names()
    m['flows'] = {'Flow_4': {'var': 'approved_by', 'op': '==', 'value': 'user:me'}, 'Flow_7': {'default': True}}
    W.api('PUT', '/api/flows/Process_1/mapping', {'mapping': m}); p = view(); pick(p, 'Process_1'); step(p, 'Gateway_1a')
    assert p.locator("#flowStep [data-f='fork.var']").input_value() == 'approved_by' and '승인한 사람 ID' in names()


def test_기본_제공_흐름의_이름은_가장_최근_판본의_이름이다(W, view):
    """2026-12-23 옛 자료 위에 새 판을 얹은 포털: 판본은 1.1인데 이름은 1.0의 것(「미지원 경보 현장 검토」)이었다 — 목록이 가장 오래된 판본의 이름을 썼다."""
    did, version = next(k for k in W.repo.versions if k[0] == 'alert_triage'); new = W.repo.versions[(did, version)]['definition']['processDefinitionName']
    old = json.loads(json.dumps(W.repo.versions[(did, version)], default=str)); old['definition'].update(version='0.9', processDefinitionName='옛 이름'); W.repo.versions[(did, '0.9')] = old
    p = view(); assert p.locator("#flowList [data-open='alert_triage'] .row-title").inner_text() == new


def test_키보드만으로_단계를_정한다(W, view):
    W.add('Process_1', d.COOL1, mapping=dict(part(d.S6, 1), flows={'Flow_7': {'default': True}})); p = view(); pick(p, 'Process_1'); primary(p).focus(); p.keyboard.press('Enter'); p.wait_for_selector('#flowStep[open]')
    assert p.evaluate("document.activeElement.id") == 'flowStepTitle'; p.keyboard.press('Tab')
    for _ in range(6):
        if p.evaluate("document.activeElement.name") == 'flowPart': break
        p.keyboard.press('Tab')
    p.keyboard.press('Space'); p.wait_for_selector("[data-f='role']"); assert p.evaluate("document.activeElement.dataset.f") == 'part.task:select-or-reject'
    p.keyboard.press('Escape'); expect(p.locator('#flowStep')).not_to_be_visible(); saved(p); assert mapping(W)['tasks']['Activity_1ok'] == {'part': 'task:select-or-reject'}
    assert p.evaluate("document.activeElement.dataset.step") == 'Activity_1ok'      # 닫으면 초점이 그 줄로 돌아온다


def test_기본_제공_흐름은_읽기만_하고_아무것도_보내지_않는다(W, view):
    p = view(); pick(p, 'c3_cooling'); assert p.locator('#flowPlan .tag').count() == 0 and p.locator('#flowSteps').is_hidden(); step(p, 'T_approve'); assert p.locator('#flowStepBody :is(input, select, textarea)').count() == 0
    expect(p.locator('#flowStepBody')).to_contain_text('운전원'); n = p.locator('#flowPlan .row').count()
    for _ in range(n): 
        b = p.locator('#flowStepFoot [data-step-go]').last
        if '다음' not in b.inner_text(): break
        b.click()
    close(p); assert not W.log and not p.errors, (W.log, p.errors)


def test_시작_창은_설비를_고르고_지금_시각이_채워지며_닫아도_적던_것이_남는다(W, view):
    p = view(); p.locator("#flowList [data-open='shift_handover']").click(); primary(p).click(); box = p.locator('#flowsStart'); box.locator("[data-sv='asset']").select_option('HYD-01'); assert re.match(r'\d{4}-\d\d-\d\dT\d\d:\d\d$', box.locator("[data-sv='as_of']").input_value())
    box.locator("[data-sv='work_notes']").fill('팬 소리가 큼'); box.locator('[data-go]').click(); expect(box.locator("[data-err='sv.shift_label']")).to_have_text('적으세요.'); assert not hasattr(W.repo, 'started')
    box.locator('[data-start-close]').click(); primary(p).click(); expect(box.locator("[data-sv='work_notes']")).to_have_value('팬 소리가 큼'); box.locator("[data-sv='shift_label']").fill('야간 → 주간'); box.locator('[data-go]').click(); expect(p.locator('#flowNote a.go')).to_have_text('처리 건에서 보기')
    v = W.repo.started['variables']; assert v['asset'] == 'HYD-01' and re.search(r'T\d\d:\d\d:00[+-]\d\d:\d\d$', v['as_of'])


def test_시작의_답이_늦으면_못_했다고_하지_않고_다시_누르면_같은_요청으로_값을_고치면_새_요청으로_보낸다(W, view):
    """2026-12-24 11회차 실습 그림: 처리 건은 열렸는데 창은 「처리 건을 시작하지 못했습니다」라고 하며 그대로 있었다."""
    p = view(); p.locator("#flowList [data-open='shift_handover']").click(); primary(p).click(); box = p.locator('#flowsStart'); box.locator("[data-sv='asset']").select_option('HYD-01')
    box.locator("[data-sv='work_notes']").fill('팬 소리가 큼'); box.locator("[data-sv='shift_label']").fill('야간 → 주간')
    # 요청은 서버에 닿고 답만 늦는다(시간 한도에 걸린 것과 같은 오류) — 두 번 그런 뒤 세 번째에 답이 온다
    p.evaluate("""() => { const real = window.fetch; let late = 2; window.fetch = async (u, o) => { const r = await real(u, o); if (String(u).includes('/instances/start') && late-- > 0) throw new DOMException('late', 'AbortError'); return r; }; }""")
    said = box.locator('[data-start-msg]'); go = box.locator('[data-go]')
    go.click(); expect(said).to_contain_text('답이 늦어 시작됐는지 아직 모릅니다'); expect(said).not_to_contain_text('시작하지 못했습니다'); first = W.repo.started['event_id']
    go.click(); p.wait_for_timeout(300); assert W.repo.started['event_id'] == first, '그대로 다시 누르면 같은 요청이라 두 건이 열리지 않는다'
    box.locator("[data-sv='work_notes']").fill('팬 소리가 큼. 기름도 뜨거움'); go.click(); expect(p.locator('#flowNote a.go')).to_have_text('처리 건에서 보기')
    assert W.repo.started['event_id'] != first and W.repo.started['variables']['work_notes'].endswith('뜨거움'), '고쳐 적은 값이 앞 요청에 묻히지 않는다'


def test_메일_내용에_정비_요청의_값을_단추로_넣고_틀린_이름은_등록하기_전에_짚는다(W, view):
    """값 이름을 외워 적다 틀리면 등록은 되고, 정비 요청을 등록한 뒤에 멈췄다(2026-12-24 10회차 실습)."""
    W.add('Process_1', d.COOL2, mapping=d.S9); p = view(); pick(p, 'Process_1'); step(p, 'Activity_7wo'); box = p.locator('#flowStep'); body = box.locator("[data-f='cfg.mail.body']")
    box.locator('.flow-mail > summary').click(); box.locator("[data-f='cfg.mail.to']").fill('production@hyd.local'); box.locator("[data-f='cfg.mail.subject']").fill('정비 안내'); body.fill('안내드립니다. ')
    box.get_by_role('button', name='언제 세우고 정비하는지').click(); expect(body).to_have_value('안내드립니다. {work_order.said.plan}')
    p.wait_for_function("document.querySelector('#flowHead [data-flow-saved]')"); saved(p)
    assert mapping(W)['tasks']['Activity_7wo']['config']['mail']['body'] == '안내드립니다. {work_order.said.plan}' and '여기서 쓸 수 없는 이름입니다' not in box.inner_text()
    body.fill('{work_order.sad.plan}'); body.blur(); expect(box).to_contain_text('{work_order.sad.plan}은 여기서 쓸 수 없는 이름입니다', timeout=9000)


# ---------------------------------------------------------------- 단계 창은 서버의 답을 놓치지 않고, 학생이 고른 것 · 편 것 · 누른 것을 잃지 않는다(2026-12-26 10회차 녹화 준비에서 찾음)
BUY1 = d.make('Process_buy', '내 예비품 구매', d.L, [n for n in d.BUY_N if n[1] not in ('G2', 'A3', 'G3')], [f for f in d.BUY_F if not {f[1], f[2]} & {'G2', 'A3', 'G3'}] + [('F4', 'G1', 'A4', '승인')], (), {'G1': 'F5'})
BUYING = {'name': '내 예비품 구매', 'start': {'kind': 'alert', 'patterns': ['SPARE_BELOW_MIN']}, 'lanes': {}, 'timers': {}, 'tasks': {'A1': {'part': 'task:decide', 'agent': 'agent:spare-buy'}, 'A2': {'part': 'task:select-or-reject', 'role': '구매 담당'}},
          'flows': {'F4': {'var': 'approval', 'op': '==', 'value': '승인'}, 'F5': {'default': True}}}
# 바쁜 PC: 그 방법(PUT = 저장, GET = 읽기)의 답을 붙들고 있다가 시험이 answerNow() 를 부를 때 준다
HOLD = "held => { const real = window.fetch; let go; const wait = new Promise(r => { go = r; }); window.answerNow = () => { window.fetch = real; go(); }; window.fetch = async (u, o) => { const r = await real(u, o); if (((o && o.method) || 'GET') === held) await wait; return r; }; }"
# 창에 보이는 것 전부: 글 · 칸의 지금 값 · 잠긴 칸. 까닭(data-err)은 나갔다 온 단계에만 붙으므로 뺀다
SEEN = """() => { const out = []; (function walk(n) { for (const c of n.childNodes) { if (c.nodeType === 3) { if (c.textContent.trim()) out.push(c.textContent.trim()); continue; } if (c.nodeType !== 1 || c.matches('[data-err], [data-step-alert], svg')) continue;
  if (c.matches('input, select, textarea')) out.push([c.dataset.f, ['radio', 'checkbox'].includes(c.type) ? c.checked : c.value, c.placeholder || '', c.disabled].join('|')); if (!c.matches('textarea')) walk(c); } })(document.querySelector('#flowStepBody')); return out; }"""


def kind(p, key):
    card = p.locator(f"#flowStep [data-f='part.{key}']")
    if not card.is_visible(): p.locator('#flowStep .flow-more > summary').click()
    card.click()
def following(p): return p.locator('#flowStepFoot [data-step-go]').last
def hold_down(p, el): b = el.bounding_box(); p.mouse.move(b['x'] + b['width'] / 2, b['y'] + b['height'] / 2); p.mouse.down()


def test_받는_값이_같은_두_단계를_이어_정해도_고른_종류에_넣을_값이_나온다(W, view):
    """「반려 보고」를 정하고 [다음]으로 와 ERP 발주를 고르면 메일의 「넣을 값」에 「승인한 수량」이 없었다 — 새 답을 앞 단계를 그린 답과 견주어 달라진 것이 없다고 보았다."""
    W.add('Process_buy', BUY1, mapping=BUYING); p = view(); pick(p, 'Process_buy'); step(p, 'A7'); kind(p, 'svc:report'); p.locator("[data-f='cfg.outcome']").select_option('반려'); saved(p)
    step_name = p.locator('#flowStepTitle')
    while step_name.inner_text() != '발주 등록': following(p).click()
    kind(p, 'svc:erp-po'); saved(p); p.locator('.flow-mail > summary').click(); chip = p.locator('.flow-mail [data-insert]'); expect(chip.first).to_be_visible(); chips = chip.all_text_contents()
    assert chips[:5] == ['승인한 부품 번호', '승인한 수량', '승인한 금액', '승인한 공급사', '발주 번호'], chips


def test_답이_늦게_와도_편_접기와_커서가_그대로이고_넣을_값이_나온다(W, view):
    """종류를 고른 답이 오기 전에 메일을 펴고 내용 칸을 누르면 넣을 값이 끝내 나오지 않았고, 펴 두기만 하면 답이 올 때 저절로 닫혔다."""
    W.add('Process_buy', BUY1, mapping=BUYING); p = view(); pick(p, 'Process_buy'); step(p, 'A4'); p.evaluate(HOLD, 'PUT'); kind(p, 'svc:erp-po'); mail = p.locator('.flow-mail'); mail.locator('summary').click()
    body = p.locator("[data-f='cfg.mail.body']"); body.click(); p.evaluate('answerNow()'); saved(p); assert mail.evaluate('m => m.open') and p.evaluate('document.activeElement.dataset.f') == 'cfg.mail.body'
    mail.get_by_role('button', name='승인한 수량').click(); expect(body).to_have_value('{approved_qty}')
    said = mail.locator('summary > .muted'); expect(said).to_have_text('받는 사람을 적으세요'); p.locator("[data-f='cfg.mail.to']").fill('supplier@hyd.local'); expect(said).to_have_text('supplier@hyd.local')      # 메일을 적는데 접은 줄은 「보내지 않음」이었다
    close(p); saved(p); assert mapping(W, 'Process_buy')['tasks']['A4']['config'] == {'mail': {'body': '{approved_qty}', 'to': 'supplier@hyd.local'}}
    # 답에 달라진 것(맡은 에이전트)이 있어 창을 다시 그려도 편 접기는 그대로다
    p = view(); pick(p, 'Process_buy'); step(p, 'A1'); order = p.locator('#flowStep details', has_text='지시문 고치기'); order.locator('summary').click(); p.locator("[data-f='agent']").select_option('agent:cooling'); saved(p); assert order.evaluate('o => o.open')
    p.locator("[data-f='instruction']").fill('싼 곳부터 봅니다'); expect(order.locator('summary > .muted')).to_have_text('고침')


def test_앞_단계의_답이_넘어온_뒤에_와도_달라진_것이_없으면_창을_그대로_둔다(W, view):
    """[다음]으로 넘어와 역할 목록을 펼쳤는데 앞 단계의 답이 오면 창을 다시 그려 목록이 닫혔다 — 지금 판이 아니라 앞 단계를 그린 답과 견주어 달라졌다고 보았다."""
    W.add('Process_buy', BUY1, mapping=BUYING); p = view(); pick(p, 'Process_buy'); step(p, 'A1'); p.evaluate(HOLD, 'PUT'); p.locator("[data-f='agent']").select_option('agent:cooling'); following(p).click(); expect(p.locator('#flowStepTitle')).to_have_text('구매 담당 승인')
    role = p.locator("[data-f='role']").element_handle(); role.focus(); p.evaluate('answerNow()'); saved(p); assert role.evaluate('r => r.isConnected && r === document.activeElement')


def test_단위를_먼저_골라도_그_단위로_저장된다(W, view):
    """수가 없는 동안 고른 단위를 아무도 들고 있지 않아 답이 오면 「분」으로 돌아갔다 — 「일」을 고르고 1을 적은 것이 1분으로 저장됐다."""
    W.add('Process_1', d.COOL1, mapping=dict(d.S6, timers={})); p = view(); pick(p, 'Process_1'); step(p, 'Event_4b'); unit = p.locator("[data-f='timer.u']"); unit.select_option('d'); saved(p); expect(unit).to_have_value('d')
    close(p); step(p, 'Event_4b'); expect(unit).to_have_value('d'); p.fill("[data-f='timer.n']", '1'); close(p); saved(p); assert mapping(W)['timers'] == {'Event_4b': 'P1D'}
    step(p, 'Activity_4rj'); p.locator('[data-kinds-open]').click(); p.evaluate(HOLD, 'PUT'); kind(p, 'svc:wait'); unit = p.locator("[data-f='cfg.duration.u']"); unit.select_option('h'); p.evaluate('answerNow()'); saved(p); expect(unit).to_have_value('h')
    p.fill("[data-f='cfg.duration.n']", '2'); close(p); saved(p); assert mapping(W)['tasks']['Activity_4rj'] == {'part': 'svc:wait', 'config': {'duration': 'PT2H'}}


def test_흐름_이름의_까닭은_고치면_사라지고_다시_틀리면_다시_붙는다(W, view):
    W.add('Process_1', d.COOL1, mapping=d.S6); p = view(); base = p.locator("#flowList [data-open='c3_cooling'] .row-title").inner_text(); pick(p, 'Process_1'); p.locator("#flowHead [data-step='@name']").click(); name, why = p.locator("[data-f='name']"), p.locator('#flowStepBody .field-error')
    for _ in range(2):
        name.fill(base); expect(why).to_contain_text('기본 제공 흐름의 이름입니다', timeout=9000); name.fill('내 쿨러 경보'); expect(why).to_be_hidden(timeout=9000)


def test_칸에_적고_바로_누른_단추가_먹는다(W, view):
    """글을 적고 바로 누르면, 누르고 있는 사이에 온 답이 창을 다시 그리거나 까닭 줄을 지워 단추가 바뀌고 밀려나 그 누름이 먹지 않았다."""
    m = copy.deepcopy(BUYING); m['tasks']['A7'] = {'part': 'svc:report', 'config': {'outcome': '반려'}}; W.add('Process_buy', BUY1, mapping=m); p = view(); pick(p, 'Process_buy'); title = p.locator('#flowStepTitle')
    step(p, 'A7'); p.locator("[data-f='cfg.title']").click(); p.keyboard.type('반려됨'); hold_down(p, following(p)); saved(p); p.mouse.up(); expect(title).not_to_have_text('결과 보고: 반려'); close(p)      # 누르고 있는 사이에 답이 온다
    m['tasks']['A2'] = {'part': 'human', 'role': '구매 담당'}; W.api('PUT', '/api/flows/Process_buy/mapping', {'mapping': m}); p = view(); pick(p, 'Process_buy'); title = p.locator('#flowStepTitle'); step(p, 'A2'); add = p.locator("[data-list-add='fields']"); add.click()
    p.locator("[data-f='fields.0.text']").click(); p.keyboard.type('점검 결과'); hold_down(p, add); saved(p); p.mouse.up(); expect(p.locator('#flowStep .flow-item')).to_have_count(2); assert p.locator("[data-f='fields.0.key']").input_value() == 'answer_1'
    p.locator("[data-f='fields.1.text']").click(); p.keyboard.type('사진'); hold_down(p, following(p)); saved(p); p.mouse.up(); expect(title).to_have_text('승인?'); close(p); saved(p)
    assert [f['text'] for f in mapping(W, 'Process_buy')['tasks']['A2']['fields']] == ['점검 결과', '사진']
    # 답에 달라진 것이 있어 창을 다시 그릴 때도 누르고 있던 아래 단추는 그대로다
    p = view(); pick(p, 'Process_buy'); step(p, 'A1'); p.evaluate(HOLD, 'PUT'); p.locator("[data-f='agent']").select_option('agent:cooling'); hold_down(p, following(p)); p.evaluate('answerNow()'); saved(p); p.mouse.up(); expect(p.locator('#flowStepTitle')).to_have_text('구매 담당 승인')


@pytest.mark.parametrize('sid, who', [('A4', 'service'), ('A2', 'human'), ('A1', 'agent')])
def test_종류를_고른_창은_닫았다_새로_연_창과_같다(W, view, sid, who):
    """서버의 답에서 읽는 것이 하나 늘 때마다 창이 그것을 놓칠 수 있다 — 종류마다 답이 온 창을 새로 연 창과 통째로 견준다(「주고받는 값」에 발주 기록이 purchase order 로 남아 있던 것도 이것이 잡는다)."""
    W.add('Process_buy', BUY1, mapping=BUYING); parts = [x['key'] for x in W.api('GET', '/api/flows/catalog')[1]['parts'] if x['kind'] == who]; p = view(); pick(p, 'Process_buy'); step(p, sid); seen = []
    for key in parts:
        again = p.locator('#flowStep [data-kinds-open]')
        if again.count(): again.click()
        card = p.locator(f"#flowStep [data-f='part.{key}']")
        if not card.count() or card.is_disabled() or card.is_checked(): continue
        kind(p, key); saved(p); after = p.evaluate(SEEN); close(p); step(p, sid); assert after == p.evaluate(SEEN), key; seen.append(key)
    assert len(seen) >= 2, seen


def test_등록했다_배포했다는_말은_새_화면과_함께_나온다(W, view):
    """[배포]를 누른 뒤 읽는 2 ~ 3초 동안 「배포했습니다」와 「판본 2는 아직 배포하지 않았습니다」 · [판본 2 배포]가 함께 보여 한 번 더 누를 수 있었다(2026-12-26 10회차 녹화 준비)."""
    W.add('Process_1', d.COOL1, mapping=d.S6); p = view(); pick(p, 'Process_1'); note, head = p.locator('#flowNote'), p.locator('#flowHead')
    # 화면이 바뀔 때마다 알림과 머리를 함께 읽어 엇갈린 순간을 적는다
    p.evaluate("""() => { window.odd = []; new MutationObserver(() => { const t = q => document.querySelector(q).textContent, note = t('#flowNote'), head = t('#flowHead');
      if ((/등록했습니다/.test(note) && /판본 1 등록|아직 등록하지/.test(head)) || (/배포했습니다/.test(note) && /판본 1 배포|아직 배포하지/.test(head))) odd.push([note.slice(0, 40), head]); }).observe(document.querySelector('#flowsView'), { childList: true, subtree: true, characterData: true }); }""")
    p.evaluate(HOLD, 'GET'); primary(p).click(); expect(head).to_contain_text('등록 중'); p.wait_for_timeout(300); assert note.inner_text() == ''; p.evaluate('answerNow()'); expect(note).to_contain_text('판본 1을 등록했습니다'); expect(primary(p)).to_have_text('판본 1 배포')
    primary(p).click(); go = p.locator('#flowDeployDo'); expect(go).to_be_enabled(); p.fill('#deployReason', '처음 배포'); p.evaluate(HOLD, 'GET'); go.click(); expect(go).to_contain_text('배포 중'); p.wait_for_timeout(300)
    assert p.locator('#flowDeploy[open]').count() == 1 and '배포했습니다' not in note.inner_text()      # 새 화면을 읽는 동안에는 창이 「배포 중」인 채다
    p.evaluate('answerNow()'); expect(note).to_contain_text('판본 1을 배포했습니다'); expect(p.locator('#flowDeploy[open]')).to_have_count(0); expect(head).to_contain_text('운영 판본 1'); assert p.evaluate('odd') == [] and not p.errors, (p.evaluate('odd'), p.errors)

SPILLS = """() => { const r = n => n.getBoundingClientRect(), said = n => [...n.querySelectorAll('tspan')].map(t => t.textContent.trim()).join('/'), all = [...document.querySelectorAll('#view-flows .flow-canvas .djs-shape')];
  const boxes = all.filter(g => !g.classList.contains('is-lane') && g.querySelector(':scope > .djs-visual > rect') && g.querySelector('text')).map(g => ({ t: said(g), box: r(g.querySelector('.djs-visual > rect')), b: r(g.querySelector('text')) }));
  const labels = all.filter(g => /_label$/.test(g.dataset.elementId) && g.querySelector('text')).map(g => ({ t: said(g), b: r(g.querySelector('text')) })), hit = (a, b) => a.left + 1 < b.right && b.left + 1 < a.right && a.top + 1 < b.bottom && b.top + 1 < a.bottom;
  const out = boxes.filter(x => x.b.top < x.box.top || x.b.bottom > x.box.bottom || x.b.left < x.box.left || x.b.right > x.box.right).map(x => '넘침 ' + x.t);
  labels.forEach((x, i) => { labels.slice(i + 1).forEach(y => { const near = { left: x.b.left - 5, right: x.b.right + 5, top: x.b.top, bottom: x.b.bottom }; if (hit(near, y.b)) out.push(`포갬 ${x.t} × ${y.t}`); }); boxes.forEach(y => { if (hit(x.b, y.box)) out.push(`포갬 ${x.t} × 상자 ${y.t}`); }); all.filter(g => g.classList.contains('is-lane') && g.querySelector('text')).forEach(g => { if (hit(x.b, r(g.querySelector('text')))) out.push(`포갬 ${x.t} × 차선 ${said(g)}`); }); });
  // 이름표 위로 선이 지나가지 않는다: 선의 토막(waypoints)을 화면 좌표로 옮겨 견준다
  const V = document.querySelector('#flowPicture')._flow.D.viewer, m = V.get('canvas')._viewport.getScreenCTM(), px = p => [m.a * p.x + m.e, m.d * p.y + m.f];
  V.get('elementRegistry').filter(el => el.waypoints).forEach(el => el.waypoints.slice(1).forEach((p, i) => { const [ax, ay] = px(el.waypoints[i]), [bx, by] = px(p), line = { left: Math.min(ax, bx) - 1, right: Math.max(ax, bx) + 1, top: Math.min(ay, by) - 1, bottom: Math.max(ay, by) + 1 };
    labels.forEach(x => { if (hit(x.b, line)) out.push(`선이 지나감 ${x.t} × ${el.id}`); }); }));
  return { out, names: boxes.map(x => x.t), sizes: boxes.map(x => x.b.height / x.t.split('/').length) }; }"""


def test_그림의_이름은_상자를_넘지_않고_이름표끼리_포개지지_않는다(W, view):
    """2026-12-24 10 · 11회차 그림: 「정비 요청 등록 · 생산팀 알림」이 네 줄로 상자 밖에 나갔고, 시계의 「30분」과 갈림의 「이어받나?」가 한 덩어리로 읽혔으며, 시작의 긴 이름이 차선 이름을 덮었고,
    시계의 「반나절」 위로 시계에서 나온 선이 지나갔다 — 줄여 보이는 만큼 글자만 키워 그린 탓이다."""
    n = [('startEvent', 'S', '정비할 때가 됐다는 알림', 0, 0), ('task', 'A', '정비 계획 제안', 0, 1), ('userTask', 'B', '설비보전팀장 승인', 1, 2), ('exclusiveGateway', 'G', '승인했나?', 1, 3), ('serviceTask', 'W', '정비 요청 등록 · 생산팀 알림', 2, 4),
         ('serviceTask', 'N', '생산관리자에게 지연 알림', 2, 3), ('serviceTask', 'R', '반려 보고', 1, 5), ('endEvent', 'E', '정비팀에 넘김', 2, 6), ('endEvent', 'E2', '반려 종결', 1, 6), ('endEvent', 'E3', '알림 보냄', 2, 2)]
    f = [('F1', 'S', 'A'), ('F2', 'A', 'B'), ('F3', 'B', 'G'), ('F4', 'G', 'W', '승인'), ('F5', 'W', 'E'), ('F6', 'G', 'R', '반려'), ('F7', 'R', 'E2'), ('F8', 'T', 'N'), ('F9', 'N', 'E3')]
    xml = d.make('Process_1', '내 정기 정비', d.L, n, f, [('T', 'B', '반나절')], {'G': 'F6'})
    # bpmn.io 가 적어 두는 이름표 자리(11px 글자에 꼭 맞는 폭): 시계의 이름은 시계 오른쪽, 갈림의 이름은 갈림 아래 — 글자를 키우면 서로 닿는다
    gx, gy, tx, ty = (float(re.search(rf'bpmnElement="{i}"><dc:Bounds x="([\d.]+)" y="([\d.]+)"', xml).group(k)) for i in 'GT' for k in (1, 2))
    sx, sy = (float(re.search(rf'bpmnElement="S"><dc:Bounds x="([\d.]+)" y="([\d.]+)"', xml).group(k)) for k in (1, 2))
    for i, x, y, w in (('T', tx + 40, ty + 22, 34), ('G', gx + 2, gy + 57, 46), ('S', sx + 18 - 63, sy + 43, 126)):
        xml = re.sub(rf'(<bpmndi:BPMNShape id="{i}_di"[^>]*><dc:Bounds [^>]*/>)', rf'\1<bpmndi:BPMNLabel><dc:Bounds x="{x}" y="{y}" width="{w}" height="14" /></bpmndi:BPMNLabel>', xml)
    W.add('Process_1', xml)
    for w in (1280, 1440, 1920):
        p = view(w); pick(p, 'Process_1'); p.wait_for_selector('#view-flows .flow-canvas .djs-label'); got = p.evaluate(SPILLS)
        assert got['out'] == [] and max(got['sizes']) / min(got['sizes']) < 1.35, (w, got)
        assert not [x for x in got['names'] if '생산관리자에/' in x or '설비보전팀/' in x], got['names']      # 꺾어야 하면 조사 앞에서


def test_묶음_틀과_펼친_하위_프로세스_안의_이름표는_밀려나지_않는다(W, view):
    """안에 다른 것을 담은 틀은 상자가 아니다 — 겹친 상자로 보면 그 안의 이름표를 밀어내거나 두 줄로 접고, 하위 프로세스의 이름을 가운데로 내려 안의 그림을 덮는다."""
    n = [('startEvent', 'S', '경보', 0, 0), ('task', 'A', '진단 · 조치 제안', 0, 1), ('userTask', 'B', '운전원 승인', 1, 2), ('exclusiveGateway', 'G', '승인?', 1, 3), ('serviceTask', 'C', '냉각 명령', 1, 4), ('endEvent', 'E', '끝남', 1, 5), ('endEvent', 'E2', '반려 종결', 2, 5)]
    xml = d.make('Process_1', '내 쿨러 경보', d.L, n, [('F1', 'S', 'A'), ('F2', 'A', 'B'), ('F3', 'B', 'G'), ('F4', 'G', 'C', '승인'), ('F5', 'C', 'E'), ('F6', 'G', 'E2', '반려')], default={'G': 'F6'})
    box = lambda i, x, y, w, h, more='': f'<bpmndi:BPMNShape id="{i}_di" bpmnElement="{i}"{more}><dc:Bounds x="{x}" y="{y}" width="{w}" height="{h}" /></bpmndi:BPMNShape>'
    xml = xml.replace('</bpmn:process>', '<bpmn:subProcess id="Sub" name="정비 준비"><bpmn:startEvent id="SubS" name="준비 시작" /></bpmn:subProcess><bpmn:group id="Grp" /></bpmn:process>', 1)
    xml = xml.replace('</bpmndi:BPMNPlane>', box('Sub', 240, 415, 260, 130, ' isExpanded="true"') + box('SubS', 340, 455, 36, 36) + box('Grp', 780, 90, 330, 130) + '</bpmndi:BPMNPlane>', 1)
    W.add('Process_1', xml); p = view(1440); pick(p, 'Process_1'); p.wait_for_selector('#view-flows .flow-canvas .djs-label')
    got = p.evaluate("""() => { const reg = document.querySelector('#flowPicture')._flow.D.viewer.get('elementRegistry'), r = n => n.getBoundingClientRect(), out = {};
        for (const i of ['SubS', 'G', 'E', 'E2']) { const own = r(reg.getGraphics(i).querySelector('.djs-visual > *')), t = r(reg.getGraphics(i + '_label').querySelector('text')); out[i] = [Math.round(t.x + t.width / 2 - own.x - own.width / 2), Math.round(t.y - own.bottom), reg.getGraphics(i + '_label').querySelectorAll('tspan').length]; }
        const sub = r(reg.getGraphics('Sub').querySelector('.djs-visual > rect')), name = r(reg.getGraphics('Sub').querySelector('text')); out.Sub = Math.round(100 * (name.y - sub.y) / sub.height); return out; }""")
    assert all(abs(got[i][0]) <= 4 and -3 <= got[i][1] <= 14 and got[i][2] == 1 for i in ('SubS', 'E', 'E2')) and got['Sub'] < 20, str(got)


def test_좁은_창에서도_넘치지_않고_고른_글이_보인다(W, view):
    W.add('Process_1', d.COOL1, mapping=d.S6); p = view(1024); pick(p, 'Process_1'); assert p.evaluate('document.documentElement.scrollWidth <= innerWidth'); step(p, 'Gateway_1a')
    cut = p.evaluate("""() => [...document.querySelectorAll('#flowStep select')].filter(s => { const c = document.createElement('canvas').getContext('2d'); c.font = getComputedStyle(s).font; return c.measureText(s.selectedOptions[0].text).width > s.clientWidth - 36; }).map(s => s.selectedOptions[0].text)""")
    assert not cut, cut


def test_담당자를_읽지_못했으면_배포를_보내지_않고_창_안에서_까닭을_말한다(W, view):
    W.add('Process_1', d.COOL1, mapping=d.S6, register=True); p = view(); pick(p, 'Process_1'); p.evaluate('window.hydInbox.me = () => null'); n = len(W.log); primary(p).click(); p.wait_for_function("!document.querySelector('#flowDeployDo').disabled"); p.fill('#deployReason', '처음'); p.locator('#flowDeployDo').click()
    expect(p.locator('#deployError')).to_contain_text('담당자 정보를 읽지 못했습니다'); assert p.input_value('#deployReason') == '처음' and len(W.log) == n


def test_다른_화면에서_만든_에이전트가_열어_둔_흐름의_고르기에_나온다(W, view):
    W.add('Process_1', d.COOL1, mapping=d.S6); p = view(); pick(p, 'Process_1'); open_screen(p, 'agents'); W.repo.users.append({'id': 'agent:u-new', 'username': '새 에이전트', 'is_agent': True, 'agent_type': 'agent', 'goal': '본다', 'tools': ''}); open_screen(p, 'flows'); step(p, 'Activity_0ai'); expect(p.locator("[data-f='agent'] option[value='agent:u-new']")).to_have_count(1)


def test_질문하기가_여는_흐름은_시작_단추_대신_그_화면으로_가는_길을_둔다(W, view):
    p = view(); p.locator("#flowList [data-open='ask_agent']").click(); go = p.locator('#flowHead').get_by_text('질문하기에서 시작'); expect(go).to_be_visible(); assert primary(p).count() == 0; go.click(); p.wait_for_function("state.tab === 'ask'"); assert not W.log


def test_더_알릴_사람의_조건은_식을_적지_않고_고른다(W, view):
    W.add('Process_1', d.COOL1, mapping=d.S6); p = view(); pick(p, 'Process_1'); step(p, 'Activity_3rp'); f = lambda k: p.locator(f"#flowStep [data-f='cfg.notify.0.{k}']")
    p.locator("[data-cfg-add='notify']").click(); f('role').select_option('role:plant-mgr'); f('mode').select_option('when'); f('var').select_option('approved_amount'); f('val').fill('300'); f('op').select_option('>'); expect(p.locator('.flow-notice-val')).to_contain_text('만 원'); close(p); saved(p)
    notify = lambda: mapping(W)['tasks']['Activity_3rp']['config']['notify']; assert notify() == [{'role': 'role:plant-mgr', 'when': 'approved_amount > 300'}]; expect(primary(p)).to_have_text('판본 1 등록')
    step(p, 'Activity_3rp'); assert f('val').input_value() == '300' and f('op').input_value() == '>'; f('var').select_option('approval'); f('pick').select_option('"반려"'); close(p); saved(p); assert notify()[0]['when'] == "approval == '반려'"


def test_기본_제공_흐름의_알리는_조건도_식이_아니라_말로_보인다(W, view):
    p = view()
    for did in ('c3_cooling', 'c3_pm', 'c3_spare'):
        pick(p, did)
        for sid in p.locator('#flowPlan .row').evaluate_all('ns => ns.map(n => n.dataset.step)'):
            step(p, sid); said = p.locator('#flowStepBody').evaluate('n => [...n.children].filter(x => !x.matches("details")).map(x => x.innerText).join("\\n")'); assert not re.search(r'[a-z_]+ (==|>|<|>=|<=) ', said), (did, sid, said); close(p)


@pytest.mark.parametrize('w', [1366, 1024])
def test_긴_기본_제공_그림은_이름표가_서로와_끝_원에_겹치지_않고_AI_단계에_사람_그림이_없다(W, view, w):
    """2026-12-23 화면 검토 3절 · 1-25: 교대 인수인계 그림을 0.5 배로 줄이고 글자만 키워 「후속 확인 필요 · 인수 미확정」이 끝 원 위에, 「보완 요청」과 「인수자 결정」이 서로 겹쳤고,
    AI 에이전트 칸의 「인계안 작성」 상자에 사람 그림이 붙어 있었다."""
    p = view(w); p.locator("#flowList [data-open='shift_handover']").click(); p.wait_for_function("document.querySelector('#flowPicture')._flow?.D")
    p.wait_for_timeout(300)
    hit = p.evaluate("""() => { const D = document.querySelector('#flowPicture')._flow.D, reg = D.viewer.get('elementRegistry'), box = [];
        reg.forEach(el => { const g = reg.getGraphics(el); if (el.type === 'label') { const t = g.querySelector('text'); if (t && t.textContent.trim()) box.push([t.textContent.trim(), t.getBoundingClientRect()]); }
          else if (el.type === 'bpmn:EndEvent') box.push(['끝 원 ' + el.id, g.querySelector('circle').getBoundingClientRect()]); });
        const out = []; for (let i = 0; i < box.length; i++) for (let j = i + 1; j < box.length; j++) { const [a, r] = box[i], [b, s] = box[j];
          if (Math.min(r.right, s.right) - Math.max(r.left, s.left) > 2 && Math.min(r.bottom, s.bottom) - Math.max(r.top, s.top) > 2) out.push(a + ' × ' + b); } return { n: box.length, out }; }""")
    assert hit['n'] > 20 and hit['out'] == [], hit
    kinds = p.evaluate("() => { const reg = document.querySelector('#flowPicture')._flow.D.viewer.get('elementRegistry'); return ['task_x3a_draft', 'task_draft', 'task_x3a_sender', 'task_sender'].map(i => reg.get(i)?.type).filter(Boolean); }")
    assert kinds == ['bpmn:Task', 'bpmn:UserTask'], kinds
    assert p.locator('#flowPicture .bpmn').bounding_box()['height'] <= 460 and not p.errors, p.errors


def test_bpmn_io_가_적어_둔_좁은_이름표_자리에서도_글자가_한_글자씩_꺾이지_않고_상자를_덮지_않는다(W, view):
    """bpmn.io 가 저장한 파일의 이름표 자리는 제 글자 크기(11px)에 딱 맞는 폭이다. 흐름 화면은 글자를 키워 그려 「10분」이 「1 / 0 / 분」으로 세로로 섰다(2026-12-23, 4절의 cooler_first 그림을 고치며 찾음)."""
    label = lambda x, y, w: f'<bpmndi:BPMNLabel><dc:Bounds x="{x}" y="{y}" width="{w}" height="14" /></bpmndi:BPMNLabel>'
    xml = d.COOL1.replace('bpmnElement="Event_4b"><dc:Bounds x="590" y="342" width="36" height="36" />', 'bpmnElement="Event_4b"><dc:Bounds x="590" y="342" width="36" height="36" />' + label(630, 366, 24))
    xml = xml.replace('bpmnElement="Gateway_1a"><dc:Bounds x="695" y="295" width="50" height="50" />', 'bpmnElement="Gateway_1a"><dc:Bounds x="695" y="295" width="50" height="50" />' + label(706, 272, 29))
    assert xml.count('BPMNLabel>') == 4
    W.add('Process_1', xml, mapping=d.S6); p = view(); pick(p, 'Process_1'); p.wait_for_function("document.querySelector('#flowPicture')._flow?.D")
    got = p.evaluate("""() => { const reg = document.querySelector('#flowPicture')._flow.D.viewer.get('elementRegistry');
        return ['Event_4b', 'Gateway_1a'].map(i => { const l = reg.get(i + '_label'), t = reg.getGraphics(l).querySelector('text'), b = t.getBoundingClientRect(), s = reg.getGraphics(reg.get(i)).querySelector('.djs-visual').firstElementChild.getBoundingClientRect();
          return [t.querySelectorAll('tspan').length, Math.min(b.right, s.right) - Math.max(b.left, s.left) > 1 && Math.min(b.bottom, s.bottom) - Math.max(b.top, s.top) > 1]; }); }""")
    assert got == [[1, False], [1, False]], got


def test_좁은_창에서도_흐름_목록의_판본이_잘리지_않는다(W, view):
    """폭 1024에서 긴 알약(「질문하기 화면이 씀」) 옆의 「기본 제공 · 판본 1.2」가 「기본 제공…」으로 잘려 판본이 보이지 않았다(2026-12-23)."""
    p = view(1024); p.locator('#flowList .row-meta').first.wait_for()
    cut = p.evaluate("[...document.querySelectorAll('#flowList .row-meta')].filter(n => n.scrollWidth > n.clientWidth + 1).map(n => n.textContent)")
    assert not cut, cut
