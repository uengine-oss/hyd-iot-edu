"""문서 등록 화면을 진짜 서버 코드에 붙여(그래프 · 업무 DB · AI 추출만 대역 — knowledge_server) 학생처럼 넣어 본다: 큰 파일은 진행이 보이고, 화면을 닫았다 열어도 이어지고, 못 읽는 파일은 까닭과 할 일이 보인다."""
import pathlib
import pytest
from playwright.sync_api import sync_playwright
import knowledge_server as SV
from conftest import WWW, Served, open_screen
from procsvc import course_policy, manual_graph
FILES = pathlib.Path(__file__).parent / 'data' / 'uploads'


@pytest.fixture(scope='module')
def site(tmp_path_factory):
    with pytest.MonkeyPatch.context() as patch:
        served = Served(SV.build(patch, tmp_path_factory.mktemp('p')), lifespan='off')
        with sync_playwright() as pw: b = pw.chromium.launch(); yield served.url, b; b.close()
        served.close()


@pytest.fixture
def phase(): return 'pbl'      # 내 문서를 올리는 기간. 제공 문서만 받는 때를 보는 시험은 이 값을 'course'로 바꾼다


@pytest.fixture
def page(site, phase):
    url, b = site; SV.fresh(); ctx = b.new_context(viewport={'width': 1366, 'height': 900}); p = ctx.new_page(); errors = []; p.on('pageerror', lambda e: errors.append(str(e)))
    access = course_policy.Policy(course_policy.Phase(phase)).view()

    def answer(route):
        path = route.request.url.split('?')[0]
        if any(x in path for x in ('/api/kg/manuals', '/api/kg/ddl', '/api/kg/ingests', '/api/progress/')): return route.continue_()
        if path.endswith('/api/course-access'): return route.fulfill(json=access)
        if path.endswith('/api/inbox/users'): return route.fulfill(json=[{'id': 'user:me', 'name': '담당자', 'roles': []}])
        if path.endswith('/stream'): return route.abort()
        return route.fulfill(json=[] if path.rsplit('/', 1)[1] in ('skills', 'patterns', 'incidents', 'instances', 'todolist') else {})
    p.route('**/svc/**', answer); p.goto(url + '/index.html'); p.wait_for_function('() => window.hydMenu'); docs(p)
    yield p
    assert errors == [], errors
    ctx.close()


def docs(p, kind='manual'):
    open_screen(p, 'knowledge'); p.wait_for_function('window.hydInbox && hydInbox.me()', timeout=8000)
    if kind == 'ddl': p.click("#docKinds [data-doc-kind='ddl']")


def up(p, name, kind='manual'):
    box = '#manualPick' if kind == 'manual' else '#ddlPick'
    p.click(f"{box} [data-pick-mode='file']"); p.set_input_files(f'#{kind}File', str(FILES / name)); p.click(f'#{kind}Preview')


def pick(p, name, data=None):
    """「내 파일 올리기」에서 파일을 고른다(올리지는 않는다)."""
    p.click("#manualPick [data-pick-mode='file']"); p.set_input_files('#manualFile', str(FILES / name) if data is None else {'name': name, 'mimeType': 'application/octet-stream', 'buffer': data})


SAMPLE = 'HI-01_shift-inspection-supplement.md'


@pytest.mark.parametrize('phase', ['course'])
def test_제공_문서만_받는_때에는_파일을_고른_그_자리에서_형식부터_보고_제공_문서가_아니면_까닭을_말한다(page):
    """2026-12-23 화면 검토 1-13: 「내 파일 올리기」에서 고르고 올린 뒤에야 안 된다는 것을 알았고, 그림 파일에도 형식 대신 「제공 문서가 아닌 문서는 PBL 기간에 등록합니다」가 나왔다."""
    sent = []; page.on('request', lambda r: sent.append(r.url) if r.method == 'POST' and '/manuals/' in r.url else None)
    page.click("#manualPick [data-pick-mode='file']")
    assert page.locator('#manualFileWhy').count() == 0 and page.locator('#manualPreview').is_enabled()      # 고르기 전에는 아무 안내도 하지 않는다
    why = lambda has: (page.wait_for_function('x => document.querySelector("#manualFileWhy")?.textContent.includes(x)', arg=has, timeout=8000), page.inner_text('#manualFileWhy'))[1]      # noqa: E731
    pick(page, '그림.png', b'x'); said = why('읽지 않는 형식')
    assert '「그림.png」는 읽지 않는 형식입니다' in said and '제공 문서' not in said and page.locator('#manualPreview').is_disabled()
    raw = (WWW / 'samples' / SAMPLE).read_bytes()
    for name, data in [('내메모.md', '# 내 메모'.encode()), (SAMPLE, raw.replace('확인'.encode(), '점검'.encode(), 1))]:      # 이름이 같아도 고친 파일이면 제공 문서가 아니다(서버처럼 내용으로 본다)
        pick(page, name, data); said = why('PBL 기간에 등록합니다')
        assert course_policy.Policy.REASONS['document'] in said and '「제공 문서에서 고르기」' in said and page.locator('#manualPreview').is_disabled(), said
        # 까닭은 파일 칸 바로 아래에 있다
        assert page.evaluate("document.querySelector('#manualFileWhy').previousElementSibling.matches('.file-picker')")
    assert sent == []
    pick(page, SAMPLE, raw); page.wait_for_selector('#manualFileWhy', state='detached', timeout=8000)      # 고치지 않은 제공 원문은 이 길로도 올라간다
    page.click('#manualPreview'); page.wait_for_selector('#manualAgentExtract', timeout=15000)


@pytest.mark.parametrize('name, data', [('한글.hwp', None), ('엑셀.xlsx', None), ('그림.png', b'x'), ('빈.md', b'')])
def test_읽지_않는_형식과_빈_파일은_올리기_전에_고른_자리에서_말한다(page, name, data):
    pick(page, name, data); page.wait_for_selector('#manualFileWhy', timeout=8000); said = page.inner_text('#manualFileWhy')
    assert f'「{name}」' in said and ('빈 파일' if name == '빈.md' else 'PDF · Markdown(.md) · 텍스트(.txt)') in said and page.locator('#manualPreview').is_disabled()
    assert '한글 · 워드 · 엑셀 문서는 PDF로 저장해 올리세요' in page.inner_text("#manualPick [data-pick='file']")      # 어떻게 하면 되는지는 그 바로 아래에
    pick(page, '표있음.pdf'); page.wait_for_selector('#manualFileWhy', state='detached', timeout=8000); assert page.locator('#manualPreview').is_enabled()


@pytest.mark.parametrize('name, says', [('둘째쪽깨짐.pdf', '2쪽에서 글자를 읽지 못했습니다'), ('깨진채저장.txt', '깨진 채 저장된 파일입니다')])
def test_못_읽는_파일은_그_자리에서_까닭과_할_일을_말하고_올리기_단계에_머문다(page, name, says):
    up(page, name); page.wait_for_selector("#manualResult .alert[data-variant='destructive']", timeout=15000)
    said = page.inner_text('#manualResult'); assert says in said and f'「{name}」' in said and page.locator('#manualPreview').is_enabled() and page.get_attribute('#manualUpload', 'data-stage') == '1'


def test_올린_직후_읽은_글의_첫_줄들과_표가_있는_쪽이_보인다(page):
    up(page, '표있음.pdf'); page.wait_for_selector('#manualResult .doc-opening', timeout=15000)
    assert '1. 정기 점검' in page.inner_text('.doc-opening') and '글자가 깨져 보이면' in page.inner_text('.doc-opening') and '2쪽' in page.inner_text('#manualResult .result-main') and '표가 있는 쪽(2쪽)' in page.inner_text('.doc-read-note')


def test_적재하는_동안_센_진행이_보이고_화면을_닫았다_열어도_이어_보이다_끝난다(page):
    page.click("#providedDocs [data-provided='HM-8_cooler-fan-manual.md']"); page.click('#manualAgentExtract', timeout=20000); page.wait_for_selector('#manualCommit', timeout=30000)
    SV.STATE['slow'] = 6; page.check('#manualReviewed'); page.click('#manualCommit')
    page.wait_for_function("/\\d+ \\/ 180개/.test(document.querySelector('#manualResult').innerText)", timeout=6000)
    page.reload(); page.wait_for_function('() => window.hydMenu'); open_screen(page, 'knowledge')
    page.wait_for_function("document.querySelector('#manualResult .pbar') && /HM-8_cooler-fan-manual.md.*적재하는 중/.test(document.querySelector('#manualResult').innerText)", timeout=6000)
    page.wait_for_function("document.querySelector('#manualResult .result-main')?.textContent === '지식 지도에 적재했습니다'", timeout=15000)
    assert page.evaluate("localStorage.getItem('hyd:knowledge-jobs')") in (None, '{}')      # 끝난 일은 다시 나오지 않는다
    page.wait_for_selector('#manualHistory .doc-loaded .row'); assert page.inner_text('#manualHistory .row-title') == '유압 파워유닛 쿨러 팬 정비 매뉴얼' and 'HM-8_cooler-fan-manual.md' in page.inner_text('#manualHistory .row-meta')


def test_적재가_도중에_실패하면_고친_검토가_남고_까닭이_보인다(page):
    page.click("#providedDocs [data-provided='HM-8_cooler-fan-manual.md']"); page.click('#manualAgentExtract', timeout=20000); page.wait_for_selector('#manualCommit', timeout=30000)
    page.fill("[data-manual-name='SOP-FAN-11']", '고친 이름'); SV.STATE.update(slow=.5, fail=manual_graph.Conflict(manual_graph.CHANGED_MEANWHILE)); page.check('#manualReviewed'); page.click('#manualCommit')
    page.wait_for_function("document.querySelector('#manualMsg')?.textContent.includes('아무것도 넣지 않았습니다')", timeout=15000)
    assert page.input_value("[data-manual-name='SOP-FAN-11']") == '고친 이름' and page.locator('#manualCommit').is_enabled()


def test_검토_화면은_후보마다_절_이름이_있고_같은_문장을_되풀이하지_않고_영향_지표를_이름으로도_보인다(page):
    page.click("#providedDocs [data-provided='HM-8_cooler-fan-manual.md']"); page.click('#manualAgentExtract', timeout=20000); page.wait_for_selector('#manualCommit', timeout=30000)
    got = page.evaluate("""() => { const t = n => (n?.textContent || '').trim(); return {
      where: [...document.querySelectorAll('[data-pane^="know:"] figcaption')].map(t), rules: [...document.querySelectorAll('[data-pane^="know:rules:"] .panel-head')].map(h => [t(h.querySelector('h2')), t(h.querySelector('p'))]),
      hints: [...document.querySelectorAll('[data-affects]')].map(i => i.placeholder), affects: t(document.querySelector('[data-affects-text="SOP-COOL-11"]')), field: document.querySelector('[data-affects="SOP-COOL-11"]').value }; }""")
    assert len(got['where']) == 17 and all(w.startswith('HM-8.') and len(w) > 8 and '1쪽' not in w for w in got['where']), got['where']
    assert all(title not in sub for title, sub in got['rules']) and any('규칙 · 제외' in sub for _, sub in got['rules']), got['rules']
    assert set(got['hints']) == {''} and 'fan-speed' in got['field'] and '↑' in got['affects'] and 'sv:' not in got['affects'], got
    before = page.inner_text('#manualKindNote'); page.locator('[data-review-kind="know"]').click(); assert '고칠 칸' in before and '고칠 칸' not in page.inner_text('#manualKindNote')


def test_고친_검토를_버리는_단추는_먼저_묻는다(page):
    page.click("#providedDocs [data-provided='HM-8_cooler-fan-manual.md']"); page.click('#manualAgentExtract', timeout=20000); page.wait_for_selector('#manualCommit', timeout=30000)
    page.fill("[data-manual-name='SOP-FAN-11']", '고친 이름'); page.click('#manualAnother')
    ask = page.locator('dialog.confirm-dialog'); ask.locator("button[value='ok']").wait_for(timeout=4000); assert '고친 것은 사라집니다' in ask.inner_text(); page.keyboard.press('Escape')
    assert page.input_value("[data-manual-name='SOP-FAN-11']") == '고친 이름'


def test_읽지_못한_표는_이름과_까닭이_보이고_나머지로_이어_간다(page):
    page.click("#docKinds [data-doc-kind='ddl']"); up(page, 'pg_일부못읽음.sql', 'ddl'); page.wait_for_selector('#ddlResult [data-ddl-skipped]', timeout=15000)
    said = page.inner_text('#ddlResult'); assert '표 2개를 읽었습니다. 2개는 읽지 못했습니다.' in said and 'part_2026 (9번째 줄)' in said and page.locator('#ddlCommit').is_enabled()


def test_다른_DB의_표_정의와_큰_파일은_무엇인지와_할_일을_말한다(page, tmp_path):
    page.click("#docKinds [data-doc-kind='ddl']"); up(page, 'mysql.sql', 'ddl'); page.wait_for_selector("#ddlResult .alert[data-variant='destructive']", timeout=15000)
    assert 'MySQL의 표 정의입니다' in page.inner_text('#ddlResult') and '도구 연결' in page.inner_text('#ddlResult')
    big = tmp_path / 'dump.sql'; big.write_bytes(b'-' * (3 * 1024 * 1024 + 10)); page.set_input_files('#ddlFile', str(big)); page.click('#ddlPreview')
    page.wait_for_function("document.querySelector('#ddlResult').innerText.includes('구조만')", timeout=8000)


@pytest.mark.parametrize('doc, sop, lines', [
    ('HI-01', 'SOP-HI-01', ['SOP-HI-01 설비 상태 조회 확인', '1. 설비 식별자와', '2. 실제 시계열', '3. 관측 시각이 없거나', '4. 작업 메모의']),
    ('PM-02', 'SOP-PM-22', ['SOP-PM-22 4,000 h 정기 점검', '1. 2,000 h 정기 점검의', '2. 어큐뮬레이터', '3. 작동유 샘플을', '4. 잠금을 풀고']),
    ('PR-07', 'SOP-PR7-7', ['PR-7.7 입고 확인', '입고 수량이 발주 수량과 같고', '1. 약속한 납기를 넘기면']),      # 단계가 아닌 줄(입고 완료 기준)은 남는다
    ('HM-8', 'SOP-COOL-11', ['원격 조치는 PLC 운전 모드가', '', 'SOP-COOL-11 팬 최대 운전']),                              # 절의 본문이 언제 쓰는 절차인지를 말하면 원문처럼 제목 앞에
])
def test_조치_방법의_원문_인용은_원문의_차례대로_제목과_단계가_처음부터_나온다(page, doc, sop, lines):
    """2026-12-23 화면 검토 1-25: 추출 결과가 단계 글 일부를 그 절의 본문으로 실은 문서에서, 네 단계 절차의 3번 · 4번만 먼저 나오고 절차 제목이 맨 끝에 왔다."""
    page.click(f"#providedDocs [data-provided^='{doc}']"); page.click('#manualAgentExtract', timeout=20000); page.wait_for_selector('#manualCommit', timeout=30000)
    page.click(f"#manualItems [data-item='proc:{sop}']"); got = page.inner_text(f"[data-pane='proc:{sop}'] .doc-quote blockquote").split('\n')
    assert len(got) == len(lines) and all(g.startswith(x) for g, x in zip(got, lines)), got
