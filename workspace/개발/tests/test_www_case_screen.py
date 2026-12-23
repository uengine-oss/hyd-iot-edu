"""처리 건 화면을 학생이 여는 길로 연다: 승인하면 무엇이 일어나는지, 두 사람이 차례로 승인할 때, 누른 뒤 · 끊겼을 때, 목록, 멈춘 단계. 예시 자료는 case_world(실제 흐름 정의 + 저장된 AI 판단)이고
화면 파일은 실제 브라우저에 실은 그대로다."""
import copy
import json
import re

import pytest

import case_world as S


@pytest.fixture(scope='module')
def browser():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


class Case:
    def __init__(self, browser, key, width=1366):
        self.w = S.World(key)
        self.p = browser.new_page(viewport={'width': width, 'height': 900})
        self.errors = []; self.p.on('pageerror', lambda e: self.errors.append(str(e)[:200]))
        self.p.add_init_script(S.ES)
        self.p.route('**/*', self.w.answer)
        self.p.goto('http://127.0.0.1:18/index.html')
        self.p.wait_for_function('() => window.hydMenu && window.hydInbox && hydInbox.me()', timeout=20000)

    def open(self):
        S.opened(self.p, self.w)
        return self

    def text(self, sel):
        return re.sub(r'\s+', ' ', self.p.inner_text(sel)).strip()


@pytest.fixture
def case(browser):
    made = []

    def make(key, **more):
        c = Case(browser, key, **more); made.append(c)
        return c
    yield make
    for c in made:
        c.p.close()


# ---------------------------------------------------------------- 승인하면 무엇이 일어나는가
OUT = "([def, step, opt, dec, now]) => hydApprove.outlook(def, step, opt, dec, now)"
COOL, BUY, PM = S.DEC['DEC-COOL'], S.DEC['DEC-BUY'], S.DEC['DEC-PM']


def test_승인_문장은_조치마다_맞는_동사로_이_흐름에_있는_단계만_말한다(case):
    p = case('승인').p
    out = lambda d, step, o, dec, now=None: ' '.join(p.evaluate(OUT, [S.DEF[d], step, o, dec, now])['lines'])
    fan = COOL['options'][0]
    assert out('c3_cooling', 'T_approve', fan, COOL) == '승인하면 쿨러 팬 속도를 100 %로 올립니다. 효과가 확인되면 오일 쿨러 점검 요청도 남깁니다(일정 미정).'
    assert out('Process_1', 'Activity_1ok', fan, COOL) == '승인하면 쿨러 팬 속도를 100 %로 올립니다.'      # 효과 확인도 정비 요청도 없는 흐름
    # 정비 요청을 효과 확인보다 먼저 등록하게 그린 흐름(2026-12-23 진짜 서버): 회복하지 못해도 이미 나가므로 「효과가 확인되면」이 아니다
    early = {**S.DEF['Process_1'], 'activities': [{'id': 'A', 'tool': 'formHandler:select_card'}, {'id': 'C', 'tool': 'incident:command'}, {'id': 'W', 'tool': 'enterprise:WO_CREATE'}, {'id': 'O', 'tool': 'incident:reobserve'}],
             'gateways': [], 'events': [], 'sequences': [{'source': a, 'target': b} for a, b in ('AC', 'CW', 'WO')]}
    assert ' '.join(p.evaluate(OUT, [early, 'A', fan, COOL, None])['lines']) == '승인하면 쿨러 팬 속도를 100 %로 올립니다. 이어서 오일 쿨러 점검 요청도 남깁니다(일정 미정). 그 뒤 효과를 확인합니다.'
    load = next(o for o in COOL['options'] if o['sopId'] == 'SOP-COOL-13')
    assert '펌프 부하를 70 %로 낮춥니다' in out('c3_cooling', 'T_approve', load, COOL, {'load_pct': 90})
    assert '펌프 부하를 70 %로 올립니다' in out('c3_cooling', 'T_approve', load, COOL, {'load_pct': 60})
    assert '펌프 부하를 70 %로 맞춥니다' in out('c3_cooling', 'T_approve', load, COOL)      # 지금 값을 모르면 올린다 · 낮춘다를 지어내지 않는다
    assert re.search(r'^승인하면 HYD-02 정기 정비 요청을 등록합니다\(예정된 정비 시간 11\. 24\. 03:28\)\.$', out('c3_pm', 'T_approve', PM['options'][0], PM))
    # 지금 바로 하는 정비는 「세우고 하는 정비를 요청한다」까지가 이 시스템이 하는 일이다 — 설비를 세운다고 말하지 않는다
    assert '정비 요청을 등록합니다(설비를 세우고 하는 정비, 시기는 지금 바로)' in out('c3_pm', 'T_approve', PM['options'][1], PM)


def test_다음이_다른_사람의_승인이면_그_승인으로_넘어간다고_먼저_말한다(case):
    p = case('승인').p
    first, second = (p.evaluate(OUT, [S.DEF['Process_buy'], a, BUY['options'][0], BUY, None]) for a in ('A2', 'A3'))
    assert first['lines'][0] == '승인하면 구매팀장 승인으로 넘어갑니다.' and first['lines'][1].startswith('그 승인까지 끝나면 펌프 축 씰 키트 7개를 B-OEM (순정)에 발주합니다(385만 원)'), first
    assert first['toast'] == '승인했습니다. 구매팀장 승인으로 넘어갑니다.'
    assert second['lines'][0] == '승인하면 펌프 축 씰 키트 7개를 B-OEM (순정)에 발주합니다(385만 원).' and second['gate'] is None, second


# ---------------------------------------------------------------- 두 사람이 차례로 승인
def test_두번째_승인은_앞사람의_승인을_읽기로_보이고_사유_칸은_비어_있으며_그_안만_고를_수_있다(case):
    c = case('구매2').open(); p = c.p
    prev = c.text('#todoPanel .turn-prev')
    assert '구매 담당' in prev and S.WHY1 in prev, prev
    assert p.input_value('#tdReason') == ''
    p.click('#tdMore')
    p.wait_for_selector('input[name=hopt]')
    assert p.eval_on_selector_all('input[name=hopt]', 'xs => xs.filter(x => !x.disabled).map(x => x.value)') == [BUY['options'][0]['id']]


def test_반려되어_되돌아온_승인은_누가_왜_돌려보냈는지를_보인다(case):
    """2026-12-23 새 눈 검토: 팀장이 반려해 담당 승인으로 되돌아오면, 담당자의 화면은 처음 온 승인과 똑같아 왜 또 물어보는지 알 수 없었다."""
    c = case('구매1'); c.w.view['approval_turn']['sent_back'] = {'step': '구매팀장 승인', 'by_name': '담당자', 'role': 'role:purchasing-mgr', 'role_name': '구매팀장', 'reason': '납기가 너무 깁니다', 'at': c.w.view['instance']['start_date']}
    c.open(); said = c.text('#todoPanel .turn-prev')
    assert '반려되어 다시 돌아왔습니다' in said and '구매팀장' in said and '납기가 너무 깁니다' in said, said


@pytest.mark.parametrize('key, ended', [('승인', False), ('구매끝', True)])
def test_새_처리_건이_경보를_이어받았으면_그_건으로_가는_길을_보인다(case, key, ended):
    c = case(key); c.w.view['taken_over'] = {'instance': 'my_cooling.new', 'incident': 'INC-N', 'name': '우리 공장 냉각 대응'}
    c.open(); said = c.text('#caseNotes')
    if not ended:
        assert '「우리 공장 냉각 대응」 흐름의 새 처리 건이 이어받았습니다. 이 처리 건은 하던 일만 마무리합니다' in said, said
    assert said if not ended else not said, '끝난 건은 결과 카드가 말한다 — 같은 말을 아래에 또 적지 않는다'
    assert c.p.get_attribute('#caseTop footer a.go' if ended else '#caseNotes a.go', 'href') == '#/instances/my_cooling.new'


def test_앞_단계에서_적던_사유와_고른_안은_다음_승인_단계로_넘어가지_않는다(case):
    c = case('구매1').open(); p = c.p
    p.click('#tdMore'); p.locator('input[name=hopt]').nth(1).check(); p.fill('#tdReason', '납기가 급해서 이 안으로 갑니다')
    c.w.view = copy.deepcopy(S.V['구매2']); c.w.view['instance']['proc_inst_id'] = 'Process_buy.one'
    raw = json.dumps(c.w.view, ensure_ascii=False).replace('Process_buy.two', 'Process_buy.one'); c.w.view = json.loads(raw)
    p.evaluate("document.activeElement.blur()")
    p.wait_for_function("() => hydInstances.I.taskView && hydInstances.I.taskView.activity_id === 'A3' && document.querySelector('#todoPanel .turn h3')", timeout=9000)
    p.wait_for_timeout(300)
    assert p.evaluate('hydInstances.I.form.reason') == '' and p.evaluate('hydInstances.I.form.option') == BUY['options'][0]['id']
    assert '납기가 급해서' not in p.evaluate("[...document.querySelectorAll('#todoPanel textarea')].map(t => t.value).join('|')")


def test_승인한_사람은_단계마다_제_기록으로_보인다(case):
    c = case('구매끝').open()
    rows = c.p.evaluate("[...document.querySelectorAll('#instRecord .step')].map(s => s.innerText.replace(/\\s+/g, ' '))")
    first = next(r for r in rows if r.startswith('구매 담당 승인')); second = next(r for r in rows if r.startswith('구매팀장 승인'))
    assert '담당자(구매 담당)가' in first and S.WHY1 in first and '담당자(구매팀장)가' in second and '전결 금액을 확인했습니다' in second, (first, second)
    card = c.text('#caseTop .case-result')
    assert card.count('담당자(구매 담당)') == 1 and card.count('담당자(구매팀장)') == 1 and S.WHY1 in card, card


def test_아직_승인하지_않은_단계에는_앞사람이_아니라_그_단계가_맡긴_역할이_보인다(case):
    c = case('구매2').open()
    row = c.text("#instRecord .step[data-step='Process_buy.two#A3']")
    assert '구매팀장 · 위의 「내가 할 일」에서' in row and '구매 담당' not in row, row


# ---------------------------------------------------------------- 누른 뒤
def test_승인이_끝나_있으면_답을_기다리지_않고_바쁨_줄을_거두고_결과를_알린다(case):
    c = case('승인').open(); p = c.p
    held = []
    p.route('**/select', lambda r: held.append(r))
    p.click('#tdGo'); p.wait_for_selector('[data-turn-busy]')
    done = copy.deepcopy(S.V['명령'])
    c.w.view = json.loads(json.dumps(done, ensure_ascii=False).replace('c3_cooling.cmd', 'c3_cooling.mine'))
    p.wait_for_function("() => !document.querySelector('[data-turn-busy]')", timeout=7000)      # 요청의 답은 아직 오지 않았다
    assert held and '승인했습니다. 지금 조건을 다시 확인한 뒤 설비에 명령을 보냅니다.' in p.inner_text('body')
    held[0].fulfill(status=504, json={'detail': '시간 초과'}); p.wait_for_timeout(2600)
    assert '시간 초과' not in p.inner_text('#view-instances') and '이미 처리된' not in p.inner_text('#view-instances')      # 늦은 실패를 승인의 실패로 말하지 않는다


def test_승인을_저장한_뒤_조건을_다시_확인하는_동안_그렇게_말하고_승인_단추를_다시_내지_않는다(case):
    """서버는 승인을 저장하면 바로 답하고(승인 기록 PENDING) 조건 확인 · 명령은 그 뒤에 한다."""
    p = case('조건확인').open().p; body = p.inner_text('#view-instances')
    assert '지금 조건을 다시 확인하고 있습니다' in body and '조건 확인 중' in body, body[:900]
    assert p.locator('#tdGo').count() == 0 and '0번 시도' not in body


def test_반려하자마자_끝난_건에_결과_카드가_바로_나온다(case):
    c = case('승인').open(); p = c.p

    def reject(route):
        c.w.view = json.loads(json.dumps(S.V['반려'], ensure_ascii=False).replace('c3_cooling.rej', 'c3_cooling.mine'))
        route.fulfill(json={})
    p.route('**/reject-card', reject)
    p.click('#tdRejectOpen'); p.fill('#tdReason', '지금 생산을 줄일 수 없습니다'); p.click('#tdRejectCard')
    p.wait_for_selector('#caseTop .case-result', timeout=6000)
    assert '반려' in c.text('#caseTop .case-result')
    assert '반려했습니다. 제안한 조치는 실행하지 않습니다.' in p.inner_text('body')


# ---------------------------------------------------------------- 끊김
def test_흐름_엔진이_끊기면_읽던_내용을_남기고_돌아오면_알림이_사라진다(case):
    c = case('승인').open(); p = c.p
    c.w.down = True
    p.wait_for_selector('#instBanner [data-retry]', timeout=7000)
    assert '마지막으로 읽은 내용' in c.text('#instBanner') and p.locator('#instList .row').count() == 1 and p.locator('#todoPanel .turn').count() == 1
    c.w.down = False
    p.wait_for_function("() => !document.querySelector('#instBanner').innerText.trim()", timeout=9000)
    assert p.locator('#instList .row').count() == 1


def test_알림을_읽음으로_바꾸지_못하면_그_까닭이_남아_있다(case):
    c = case('정상').open(); p = c.p
    p.route('**/notifications/read', lambda r: r.fulfill(status=500, json={'detail': '업무 DB가 답하지 않습니다'}))
    p.evaluate('hydInbox.openNotices()'); p.wait_for_selector('[data-inbox-readall]')
    p.click('[data-inbox-readall]'); p.wait_for_timeout(1500)
    assert '읽음으로 바꾸지 못했습니다' in c.text('#noticeView')


# ---------------------------------------------------------------- 목록
def test_질문이_많아도_끝난_처리_건이_목록에_남고_수는_서버가_센_것이며_이어서_더_읽는다(case):
    c = case('승인'); S.many(c.p, c.w); c.w.rows = [{**r, 'start_date': S.T(10 + i)} if r['kind'] == 'job' else r for i, r in enumerate(c.w.rows)]      # 질문 80건이 가장 최근
    c.open(); p = c.p
    group = lambda name: c.p.locator('#instList .rows-group', has_text=name).locator('.num').inner_text().strip()
    assert group('처리 완료') == '130' and group('진행 중') == '60'
    assert '처리 완료 127건 더 보기' in c.text('#instList') and '시스템 작업 80건 더 보기' in c.text('#instList')
    p.click('#instList [data-done-more]'); p.wait_for_function("() => document.querySelectorAll('#instList .row[data-done]').length === 50")
    p.click('#instList [data-done-next]'); p.wait_for_function("() => document.querySelectorAll('#instList .row[data-done]').length === 100", timeout=8000)
    p.wait_for_timeout(2500)
    assert p.locator('#instList .row[data-done]').count() == 100      # 2초마다 다시 읽어도 이어 읽은 줄이 남는다


def test_찾는_말을_적으면_맞는_처리_건만_보이고_줄이_서로_겹치지_않는다(case):
    c = case('승인'); S.many(c.p, c.w); c.open(); p = c.p
    p.fill('#instFindText', 'HYD-02'); p.wait_for_function("() => /찾은 처리 건/.test(document.querySelector('#instList').innerText)", timeout=6000)
    names = p.eval_on_selector_all('#instList .row .row-title', 'xs => [...new Set(xs.map(x => x.innerText))]')
    assert names == ['냉각 긴급 대응 HYD-02'], names
    count = int(re.search(r'찾은 처리 건\s*(\d+)', p.inner_text('#instList'))[1]); shown = p.locator('#instList .row').count()
    assert count > shown == 50, (count, shown)      # 한 쪽만 읽었어도 맞는 건은 서버가 센 수를 말한다
    clash = p.evaluate("[...document.querySelectorAll('#instList .row')].filter(r => r.querySelector('.row-meta').getBoundingClientRect().top < r.querySelector('.row-title').getBoundingClientRect().bottom - 1).length")
    assert clash == 0
    p.fill('#instFindText', '없는 설비'); p.wait_for_function("() => /찾은 처리 건이 없습니다/.test(document.querySelector('#instList').innerText)", timeout=6000)


def test_할_일_줄에_시작_시각이_있어_같은_이름의_건을_가릴_수_있고_기한은_알림인지_끝인지_말한다(case):
    c = case('승인').open()
    row = c.text('#instList .row')
    assert re.search(r'지연 알림 \d\d:\d\d', row) and re.search(r'\d\d:\d\d 시작', row), row


# ---------------------------------------------------------------- 설비 명령 · 다시 하기
def test_설비가_받지_않은_명령은_거절이고_관문이_막은_명령은_설비로_가지_않았다고_말한다(case):
    c = case('설비거절').open(); row = c.text("#instRecord .step[data-step$='#T_cmd']")
    assert '거절' in row and '반려' not in row and '설비가 거절했습니다 — 현장 제어 모드에서는' in row, row
    c = case('명령막힘').open(); row = c.text("#instRecord .step[data-step$='#T_cmd']")
    assert '막힘' in row and '명령을 명령 관문이 막았습니다' in row and '보냈고' not in row, row
    card = c.text('#caseTop .case-result')
    assert '실행하지 않음' in card and '흐름에는 「정상」으로 보고하도록 적혀 있지만' in card, card


def test_닿지_못해_쉬는_단계는_언제_다시_하는지_말하고_승인한_내용이_없는_단계는_이_단계_다시_하기로_보낸다(case):
    c = case('다시하는중').open(); row = c.text("#instRecord .step[data-step$='#T_wo']")
    assert '업무 시스템에 닿지 못했습니다.' in row and re.search(r'\d\d:\d\d:\d\d에 다시 합니다\(3번째\)', row) and '멈춤' not in row, row
    c = case('단계다시').open(); p = c.p
    btn = p.locator('[data-effect-retry]'); assert btn.inner_text().strip() == '이 단계 다시 하기'
    btn.click(); p.wait_for_timeout(600)
    api, body = next(x for x in c.w.sent if x[0].endswith('/effect-retry')); body = json.loads(body)
    assert api.split('/')[1].endswith('T_reobs') and body['by'] == 'user:me' and body['role'].startswith('role:'), (api, body)


# ---------------------------------------------------------------- 읽고 판단하기
def test_사람이_입력하는_단계는_읽을_글이_편_채로_입력_칸보다_먼저_있다(case):
    c = case('인계검토').open()
    got = c.p.evaluate("""() => { const read = document.querySelector('#todoPanel .turn-read'), field = document.querySelector('#tdField0'), text = read.querySelector('.rd-text, .rd-lines');
      return { shown: text.getBoundingClientRect().height > 20 && !text.closest('details'), before: read.getBoundingClientRect().bottom <= field.getBoundingClientRect().top, checks: read.querySelectorAll('.rd-checks > li').length }; }""")
    assert got == {'shown': True, 'before': True, 'checks': 4}, got


def test_입력_칸의_이름은_그_흐름의_정의에_적힌_말이다(case):
    """2026-12-23 포털 점검: 칸 열쇠가 note 면 정의에 적은 이름(「확인한 것과 한 일」)을 버리고 늘 「메모」라 적었다. 학생이 흐름에 적은 칸 이름도 그렇게 묻힌다."""
    c = case('메모칸').open()
    labels = [x.split('*')[0].strip() for x in c.p.locator('#todoPanel .field > label').all_inner_texts()]
    assert labels[0] == '확인한 것과 한 일', labels


def test_단계가_끝난_뒤_바뀐_값은_받은_값에서_그렇게_말하고_차수를_회차라_부르지_않는다(case):
    c = case('보완요청'); S.opened(c.p, c.w, 'A1', 'io')
    t = c.text('dialog.sheet[open]')
    assert '이 단계가 끝난 뒤 바뀐 값입니다' in t and '인계자 검토' in t and '회차' not in t, t[:600]


def test_구매안은_음수_점수가_아니라_비교_총비용으로_견준다(case):
    c = case('구매1').open(); c.p.click('#tdMore'); c.p.wait_for_selector('.ap-choices')
    t = c.text('.ap-choices')
    assert '비교 총비용' in t and '420만 원' in t and '-420' not in t and '−420' not in t, t[:400]
    assert '구매 절차' in c.p.evaluate("hydApprove.kindText({ kind: 'purchase' })") and c.p.evaluate("hydApprove.kindText({ kind: 'work_order' })") == '정비 요청'


def test_시기를_정하지_않은_정비의_예측은_조치_뒤가_아니라_정비하기_전이라고_말한다(case):
    c = case('시기미정').open(); p = c.p
    p.click('#tdMore'); p.locator('input[name=hopt]').nth(3).check(); p.wait_for_timeout(400)
    t = c.text('#todoPanel')
    assert '정비하기 전 예측 평형 유온' in t and '조치 뒤 예측' not in t and '정비 요청을 등록합니다(일정 미정 — 정비 담당자가 정함)' in t, t[:500]


# ---------------------------------------------------------------- 모든 상태
#: 화면에 새면 안 되는 안쪽 이름 — 값의 원래 이름 · 상태 코드 · 그리다 만 값
INSIDE = re.compile(r"\b(?:chosen_skill|decision_id|undefined|null|NaN|skill:|cause:|fm:|sup:|role:|user:|sys:|REJECTED|DONE|PENDING|IN_PROGRESS|approval ==)[\w:.-]*|\[object")
SPILL = """() => { const out = [], v = document.querySelector('main .view.active'); if (document.documentElement.scrollWidth > innerWidth) out.push(`가로 넘침 ${document.documentElement.scrollWidth - innerWidth}`);
  v.querySelectorAll('button, .tag, h2, h3, .row-title, td, th, dt, dd, b, summary').forEach(n => { if (n.offsetParent && n.clientWidth && n.scrollWidth > n.clientWidth + 2 && getComputedStyle(n).overflowX === 'visible') out.push('삐짐: ' + n.innerText.slice(0, 24)); }); return out; }"""


@pytest.mark.parametrize('key', list(S.V))
def test_어떤_상태의_처리_건도_좁은_창에서_넘치지_않고_안쪽_이름을_보이지_않는다(case, key):
    c = case(key, width=1024).open()
    said = c.p.inner_text('#view-instances')
    assert (c.p.evaluate(SPILL), sorted(set(INSIDE.findall(said))), c.errors) == ([], [], []), said[:900]
