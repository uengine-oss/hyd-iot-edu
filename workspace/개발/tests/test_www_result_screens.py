"""조건별 손익 · 규칙 판단 · 성과 지표 · 지식 지도 — 학생이 숫자와 결론을 오해 없이 읽는가.

실제 index.html 을 실제 브라우저로 연다. 브라우저 밖의 서비스 응답만 이 시험이 준다(꼴은 test_www_trial.py · test_www_app.py · test_www_system.py 의 대역과 같다)."""
import test_www_system as system
import test_www_trial as trial
from conftest import open_screen

WI = lambda: trial._whatif('skill:a', 'skill:a')
VAR = {'id': 'penalty_per_h', 'label': '납기 지연 위약금', 'unit': '만원/h', 'base': 120, 'kinds': ['money'], 'source': {'kind': '데이터', 'where': '업무 DB ERP · 지연 위약금'}}


def _whatif_page(sent, start=None, tried=None):
    base = WI(); base['variables'] = [VAR]
    after = WI(); after['variables'] = [VAR]
    page, close = trial._page({'/plant-sim/api/state': trial.PLANT, '/api/ontology/patterns': trial.PATTERNS + [{'id': 'pattern:y', 'code': 'FAN_WEAR', 'name': '팬 마모', 'failureModes': []}],
                               '/boundaries': {'id': 'WI-1', 'boundaries': []}, '/WI-1/try': tried or after, '/api/agent/whatif': start or base,
                               '/api/scenario/status': {'scenarios': {}, 'presses': {}, 'fault': {'asset': 'PRESS-07', 'pattern': 'SEAL_WEAR', 'fault': 'x', 'severity': 'moderate', 'buttons': {}}}}, sent)
    open_screen(page, 'whatif')
    page.wait_for_function("document.querySelectorAll('#wiAsset option').length > 0 && document.querySelectorAll('#wiPattern option').length > 1", timeout=8000)
    page.select_option('#wiPattern', 'SEAL_WEAR')
    return page, close


def test_값을_적고_계산하지_않았으면_결과는_앞서_계산한_것이라고_말하고_그_자리에서_계산할_수_있다():
    """칸에 값을 적기만 해도 탭의 개수와 「시험값 1개를 적용한 결과입니다」가 바뀌어, 옛 순위 · 손익을 새 값의 결과로 읽었다. 결과에 적용된 것은 마지막으로 계산에 보낸 값뿐이다."""
    sent = []
    page, close = _whatif_page(sent)
    try:
        page.locator('#wiLoad').click()
        page.wait_for_selector('#whatifView .io-out .panel-head h2', timeout=8000)
        page.locator("#whatifView [data-wi-tab='values']").click()
        notice = page.locator('#whatifView [data-wi-pending]')
        assert notice.is_hidden()
        page.fill("[data-wi-var='penalty_per_h']", '40')
        assert notice.is_visible() and '바꾼 값이 아직 계산되지 않았습니다' in notice.inner_text()
        assert page.evaluate("document.activeElement.dataset.wiVar") == 'penalty_per_h'            # 알림이 떠도 치던 칸을 다시 그리지 않는다
        assert '적용한 결과입니다' not in page.inner_text('#whatifView .io-out') and '1' not in page.inner_text("#whatifView [data-wi-tab='values']")
        page.fill("[data-wi-var='penalty_per_h']", ''); assert notice.is_hidden()                 # 도로 비우면 계산할 것이 없다
        page.fill("[data-wi-var='penalty_per_h']", '40'); notice.locator('button').click()          # 알림의 단추로 바로 계산한다
        page.wait_for_function("document.querySelector('#whatifView .io-out').innerText.includes('시험값 1개를 적용한 결과입니다')", timeout=8000)
        assert notice.is_hidden() and [b for u, b in sent if u.endswith('/try')] == [{'values': {'penalty_per_h': 40}, 'policy': {'weights': {}, 'penalties': {}, 'perspectives': {}}}]
        page.fill("[data-wi-var='penalty_per_h']", '200')                                          # 계산한 값을 또 바꿔도 결과의 말은 계산한 값(1개) 그대로이고 알림이 다시 뜬다
        assert notice.is_visible() and '앞서 계산한 값의 결과' in notice.inner_text()
        # 설비나 이상 패턴을 바꾼 때도 같은 자리에서 말한다
        page.fill("[data-wi-var='penalty_per_h']", '40'); page.select_option('#wiAsset', 'PRESS-08')
        assert '설비나 이상 패턴을 바꿨습니다' in notice.inner_text() and 'PRESS-07' in notice.inner_text()
        # 긴 칸을 내려가며 적는 동안에도 알림이 화면 안에 있다
        page.set_viewport_size({'width': 1366, 'height': 500}); page.evaluate('window.scrollTo(0, 400)'); page.wait_for_timeout(200)
        top = page.evaluate("document.querySelector('[data-wi-pending]').getBoundingClientRect().top")
        assert 0 <= top < 500, top
    finally:
        close()


def test_고장이_없어_계산할_것이_없으면_빨간_오류가_아니라_다음에_할_일을_말한다():
    """[기준 계산]이 「계산하지 못했습니다」 빨간 오류였다. 고장 없는 설비에서는 원인을 정하지 않는 것이 맞는 답이고, 다음에 할 일은 결함 시뮬레이션에서 이상을 일으키는 것이다."""
    held = (409, {'detail': {'reason': '현재 관측 근거로 뒷받침되는 원인이 없어 조치를 보류합니다.', 'causes': [
        {'id': 'cause:x', 'name': '씰 마모', 'failureMode': '체적 효율 저하', 'score': 0.0, 'evidence': [{'id': 'evd:x', 'name': '토출 압력 평균 165 bar 미만', 'tag': 'PS1', 'expect': 'lt', 'threshold': 165, 'passed': False, 'status': 'FAIL', 'value': 182.0}]}]}})
    page, close = _whatif_page([], start=held)
    try:
        page.locator('#wiLoad').click()
        page.wait_for_selector('#whatifView [data-dec-why]', timeout=8000)
        said = page.inner_text('#whatifView .io-out')
        assert page.locator("#whatifView [role='alert']").count() == 0 and '계산하지 못했습니다' not in said
        assert '판단 보류' in said and '「결함 시뮬레이션」에서 이 이상을 일으킨 뒤 [기준 계산]을 다시 누르면' in said
        cells = page.eval_on_selector_all('#whatifView .dec-cause tbody td', 'ns => ns.map(n => n.innerText.trim())')
        assert cells == ['토출 압력 평균', '182 bar', '165 bar 미만', '맞지 않음'], cells            # 조건의 이름과 잰 값을 잇지 않고, 증거마다 한 줄
        page.locator("#whatifView .io-out a.go, #whatifView .io-out [data-go-tab]").first.click()
        page.wait_for_function("state.tab === 'scenario'", timeout=5000)
    finally:
        close()


def test_주별_결과는_몇_주_뒤_얼마인지로_시작하고_끝_칸까지_결과_칸_안에_보인다():
    """「주별」 보기가 판단 · 손익 1순위의 결론을 되풀이하고, 옆으로 늘어난 표의 이익 · 누적 이익 칸이 화면 밖으로 밀려 있었다."""
    row = lambda w, out, cum: {'week': w, 'availability': 99.3, 'output': out, 'revenue_won': 59_580_000, 'cost_won': 810_000, 'profit_won': 58_770_000, 'cum_profit_won': cum, 'failure_p': .1}
    weeks = {'card': 'skill:a', 'cardName': '팬 최대 운전', 'weeks': 2, 'base': [row(1, 35750, 58_770_000), row(2, 35750, 117_540_000)], 'changed': [row(1, 34850, 57_270_000), row(2, 34850, 114_540_000)],
             'change': {'label': '주 운전 시간', 'value': 160, 'base': 120, 'unit': 'h'}, 'paths': [], 'missing': [], 'beyond': [{'rule': 'rule:fan24', 'annotation': 'x', 'text': '매뉴얼 한계를 넘는 가정입니다. 팬 100 %를 2주 내내(320시간) 돌린다고 계산했는데, 문서의 규칙은 연속 24시간까지를 기준으로 봅니다'}], 'coefficients': [{'id': 'fan', 'label': '팬', 'value': 40, 'unit': '%', 'kind': '문서', 'source': '매뉴얼'}]}
    base = WI()
    base['weekly'] = {'variables': [{'id': 'week_hours', 'label': '주 운전 시간', 'unit': 'h', 'base': 120}]}
    page, close = trial._page({'/plant-sim/api/state': trial.PLANT, '/api/ontology/patterns': trial.PATTERNS, '/WI-1/weeks': weeks, '/boundaries': {'id': 'WI-1', 'boundaries': []}, '/api/agent/whatif': base}, [])
    try:
        open_screen(page, 'whatif')
        page.wait_for_function("document.querySelector('#wiLoad') && !document.querySelector('#wiLoad').disabled && document.querySelectorAll('#wiAsset option').length > 0", timeout=8000)
        page.locator('#wiLoad').click(); page.wait_for_selector('#whatifView .io-out .panel-head h2', timeout=8000)
        page.locator("#whatifView [data-wi-tab='weeks']").click(); page.locator('#wiWeeks').click()
        page.wait_for_selector('#whatifView .wi-weeks', timeout=8000)
        for width in (1366, 1024):
            page.set_viewport_size({'width': width, 'height': 800}); page.wait_for_timeout(200)
            assert page.inner_text('#whatifView .io-out .panel-head h2') == '주 운전 시간을 160시간으로 바꾸면 2주 누적 이익이 300만 원 줄어듭니다.'
            fits = page.evaluate("(() => { const t = document.querySelector('.wi-weeks'), b = t.closest('.table-container'); return [Math.round(t.getBoundingClientRect().right), Math.round(b.getBoundingClientRect().right)]; })()")
            assert fits[0] <= fits[1] + 1, (width, fits)
            said = page.inner_text('#whatifView [data-wi-assume]')
            assert said.startswith('매뉴얼 한계를 넘는 가정입니다\n') and '2주 내내(320시간)' in said and '연속 24시간까지' in said, said
    finally:
        close()


def test_납기가_지났으면_손익을_지어내지_않고_결론과_까닭으로_말한다():
    """납기가 지나면 서버는 손익을 계산하지 않고 까닭(notice)을 준다. 화면이 그 까닭을 보이지 않으면 「미확인」만 늘어선 표를 보게 된다."""
    late = WI(); late['notice'] = '생산 오더의 납기가 2시간 지났습니다. 그래서 「납기까지」의 손익은 계산하지 않았습니다. 고장을 다시 내면 납기가 새로 잡힙니다'
    late['top']['money'] = None
    for c in late['cards']: c['money'].update(total_won=None, complete=False, missing=['고장 위험']); c['moneyRank'] = None
    decided = trial._decision('skill:fan'); decided['moneyNotice'] = late['notice']
    page, close = _whatif_page([], start=late)
    try:
        page.locator('#wiLoad').click(); page.wait_for_selector('#whatifView [data-wi-notice]', timeout=8000)
        assert page.inner_text('#whatifView .io-out .panel-head h2') == '판단 1순위는 「팬 최대 운전」입니다. 손익은 계산하지 못했습니다.'
        said = page.inner_text('#whatifView [data-wi-notice]')
        assert said.startswith('생산 오더의 납기가 2시간 지났습니다\n') and said.endswith('납기가 새로 잡힙니다.'), said
        page.route('**/svc/agent/api/agent/decide', lambda r: r.fulfill(status=200, json=decided))
        open_screen(page, 'decision'); page.wait_for_function("!document.querySelector('#decRun').disabled", timeout=8000); page.locator('#decRun').click()
        page.wait_for_selector('#decResult [data-dec-money]', timeout=8000)
        assert '생산 오더의 납기가 2시간 지났습니다' in page.inner_text('#decResult [data-dec-money]')
    finally:
        close()


def test_성과_지표의_기간을_바꾸면_새_값이_올_때까지_앞_숫자를_새_기간의_것처럼_보이지_않는다():
    """[최근 7일]을 누르면 값이 올 때까지(수 초) 24시간의 숫자가 「최근 7일」 아래에 그대로 서 있었다. 늦게 온 앞 기간의 응답이 고른 기간의 값을 덮지도 않는다."""
    waiting = []
    page, close = system._page({'/api/kpi': system._kpi(), '/api/users': []}, [])
    try:
        open_screen(page, 'kpi')
        page.wait_for_selector('#kpiView .kpi-stats', timeout=9000)
        assert page.locator('#kpiView [data-kpi-result][data-old]').count() == 0
        page.route('**/svc/process/api/kpi?**', lambda r: waiting.append(r))
        page.locator("[data-kpi-period='7d']").click()
        page.wait_for_selector('#kpiView [data-kpi-result][data-old]', timeout=5000)
        assert '「최근 7일」의 실적을 계산하는 중' in page.inner_text('#kpiView')
        assert page.evaluate("getComputedStyle(document.querySelector('[data-kpi-result]')).opacity") < '0.6' and page.evaluate("document.querySelector('[data-kpi-result]').inert")
        page.locator("[data-kpi-period='24h']").click()                                              # 기다리다 도로 바꾼다 — 먼저 청한 7일의 응답이 나중에 와도 24시간 화면을 덮지 않는다
        page.wait_for_timeout(300)
        assert len(waiting) == 2, [r.request.url for r in waiting]
        day, week = system._kpi(), system._kpi()
        week['perspectives'][1]['objectives'][0]['measures'][0]['value'] = 1.11; week['window'].update(period='7d', label='최근 7일')
        waiting[1].fulfill(status=200, json=day); page.wait_for_selector('#kpiView [data-kpi-result]:not([data-old])', timeout=5000)
        waiting[0].fulfill(status=200, json=week); page.wait_for_timeout(500)
        assert '8.09' in page.inner_text('#kpiView') and '1.11' not in page.inner_text('#kpiView')
    finally:
        close()


def _graph(tables=3, cols=60):
    nodes = [{'id': 'asset:HYD-01', 'label': 'Asset', 'name': 'HYD-01', 'props': {}}, {'id': 'sys:mes', 'label': 'System', 'name': 'MES', 'props': {}}, {'id': 'msr:m', 'label': 'Measure', 'name': '생산량', 'props': {}}]
    edges = []
    for t in range(tables):
        for c in range(cols):
            nid = f'in:t{t}.c{c}'
            nodes.append({'id': nid, 'label': 'InputData', 'name': f'표{t} 열{c}', 'props': {'datasource': 'plant', 'schema': 'public', 'table': f'tbl_{t}', 'column': f'col_{c}', 'sqlType': 'numeric'}})
            edges.append({'from': nid, 'to': 'sys:mes', 'type': 'SOURCED_FROM'})
    edges.append({'from': 'in:t0.c7', 'to': 'msr:m', 'type': 'MEASURES'})
    return {'nodes': nodes, 'edges': edges}


def test_지식_지도는_표_정의에서_온_열을_표_하나로_묶고_누르면_펼치며_열_이름으로도_찾는다():
    g = _graph()
    page, close = trial._page({'/plant-sim/api/state': trial.PLANT, '/api/ontology/patterns': trial.PATTERNS, '/api/ontology/graph': g, '/api/ontology/namespaces': []}, [])
    try:
        open_screen(page, 'ontology')
        page.wait_for_function('window.hydEnt && hydEnt.kg.cy && hydEnt.kg.cy.nodes().length > 0', timeout=20000)
        shown = lambda: page.evaluate("hydEnt.kg.cy.nodes().map(n => n.id()).filter(id => !/^(title|head):/.test(id)).sort()")
        assert shown() == sorted(['asset:HYD-01', 'sys:mes', 'msr:m', *(f'table:plant.public.tbl_{i}' for i in range(3))]), shown()
        stats = page.inner_text('#ontoStats')
        assert stats.startswith('항목 183 · 연결 181') and '업무 DB 열 180개는 표 3개로 묶음' in stats, stats       # 센 수는 지식 그래프의 것 그대로다
        # 열로 난 선은 표의 선으로 올라오고, 어느 열 때문인지 오른쪽 판이 말한다
        page.fill('#ontoSearch', '표0 열7'); page.wait_for_timeout(300); page.press('#ontoSearch', 'Enter'); page.wait_for_function("hydEnt.kg.open", timeout=8000)
        panel = page.inner_text('#ontoNode')
        assert 'tbl_0' in panel and '생산량' in panel and '표0 열7' in panel
        assert len(shown()) == 6 + 40 and page.locator('#ontoNode [data-go^="in:t0."]').count() >= 60       # 지도에는 앞의 40개까지, 오른쪽 판에는 모두
        page.locator('#ontoNode [data-go="in:t0.c55"]').click(); page.wait_for_timeout(600)
        assert 'in:t0.c55' in shown() and '표0 열55' in page.inner_text('#ontoNode')                        # 펼친 40개에 없던 열도 고르면 지도에 나온다
        page.locator('#ontoNode [data-go="sys:mes"]').first.click(); page.wait_for_timeout(600)
        assert len(shown()) == 6, shown()                                                                  # 다른 것을 고르면 도로 접힌다
    finally:
        close()
