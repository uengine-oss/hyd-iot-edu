"""승인한 뒤의 처리 건을 실제 엔진(memory_world)으로 돌린 응답 그대로 화면(www)에 띄운다 — 학생이 「그래서 어떻게 됐지?」를 화면만 보고 옳게 아는가.
엔진이 낸 처리 건 · 판단 · 사건 · 할 일 · 알림을 case_world 의 서버 대역에 넣는다. 서버 응답을 손으로 지어내지 않는다."""
import copy
import json
import re
import uuid
from datetime import datetime, timedelta, timezone

import pytest

import case_world as S
import memory_world as M
from memory_world import COURSE, ME, buy, fan, wash
from procsvc import approval_part, inbox, instances, main
from test_engine_after import JUDGE, APPROVE, COMMAND, OBSERVE, late_then_stuck
from student_drawing import COOL1, L, MSG, OK, S6, line, make, report
from test_engine_scenes import OPEN_CHOICE, PROPOSE, propose, say
from test_www_flow import ends


@pytest.fixture(scope='module')
def browser():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


@pytest.fixture
def world(monkeypatch):
    return M.World(monkeypatch)


def _shown(engine, view):
    """엔진 대역의 기록 시각(차례 번호)을 화면이 읽는 시각으로 — 차례는 그대로 두고 지금에서 뒤로 센다."""
    last = engine.repo._seq + 1
    for e in view['events']:
        e['timestamp'] = M.iso(engine.time - timedelta(milliseconds=200 * (last - e['timestamp'])))
    return view


class Server(S.World):
    """엔진 대역 하나를 브라우저가 말하는 서버로."""
    def __init__(self, engine, case, units=None):
        super().__init__(None)
        self.engine, self.case, self.units = engine, case, units or {}
        self.refresh()

    def refresh(self):
        self.view = json.loads(json.dumps(_shown(self.engine, self.case.view), ensure_ascii=False, default=str))
        repo = self.engine.repo
        self.extra = {f"decisions/{d['id']}": json.loads(json.dumps(d, ensure_ascii=False, default=str)) for d in main.book.values()}
        self.extra['incidents'] = [i.to_dict() | {'card': None} for i in main.incidents.values()]
        self.extra.update({f'incidents/{i.id}': i.to_dict() for i in main.incidents.values()})
        notes = [dict(n, id=str(k), is_read=bool(n.get('is_read')), created_at=M.iso(self.engine.time)) for k, n in enumerate(repo.notes) if n['user_id'] == ME][::-1]
        self.extra['inbox/notifications'] = inbox.with_links(repo, notes)
        self.extra['inbox/notifications/unread-count'] = {'user_id': ME, 'unread': sum(not n['is_read'] for n in notes)}
        self.people = [dict(w, stuck=instances.stuck_kind(w) if w.get('tool') is not None else None) for w in repo.people_workitems('hyd', 'IN_PROGRESS', 200)]
        for v in [self.view]:
            S.DEF[v['instance']['proc_def_id']] = v['definition']
            try:
                self.extra[f"instances/{v['instance']['proc_inst_id']}/effects"] = json.loads(json.dumps(self.engine.rt.effects_view(self.case.pid), ensure_ascii=False, default=str))
            except ValueError:
                pass

    def answer(self, route):
        url = route.request.url
        if '/api/todolist?' in url and 'people=true' in url:
            return route.fulfill(status=200, content_type='application/json', body=json.dumps(self.people, ensure_ascii=False, default=str))
        if 'plant-sim' in url and self.units:
            tag = lambda a: {'TS1': 48.1, 'CE': 84, 'PS1': 181.9, 'FS1': 9, 'VS1': .59, 'LoadSP': 90, 'FanSpeedSP': 60, **self.units.get(a, {})}
            return route.fulfill(status=200, content_type='application/json', body=json.dumps({'time_scale': 20, 'units': {
                a: {'asset': a, 'status': {'state': 'RUN', 'mode': 'REMOTE_AUTO'}, 'tags': tag(a), 'faults': []} for a in ('HYD-01', 'HYD-02', 'HYD-03')}}))
        return super().answer(route)


class Screen:
    def __init__(self, browser, server, width=1366):
        self.s, self.errors = server, []
        self.p = browser.new_page(viewport={'width': width, 'height': 1100})
        self.p.on('pageerror', lambda e: self.errors.append(str(e)[:200]))
        self.p.add_init_script(S.ES)
        self.p.route('**/*', server.answer)
        self.p.goto('http://127.0.0.1:18/index.html')
        self.p.wait_for_function('() => window.hydMenu && window.hydInbox && hydInbox.me()', timeout=20000)

    def open(self):
        S.opened(self.p, self.s)
        return self

    def text(self, sel):
        return re.sub(r'\s+', ' ', self.p.inner_text(sel)).strip()

    def rows(self):
        """진행 상황의 줄 [(이름, 알약, 문장)]."""
        return [(r['t'], r['c'], r['s']) for r in self.p.evaluate("""() => [...document.querySelectorAll('#instRecord .step')].map(li => ({ t: li.querySelector('.step-title').innerText,
            c: [...li.querySelectorAll('.step-head .tag')].map(x => x.innerText).join(' '), s: li.querySelector('.step-sub').innerText.replace(/\\s+/g, ' ') }))""")]


@pytest.fixture
def screen(browser):
    made = []

    def make(engine, case, width=1366, **more):
        x = Screen(browser, Server(engine, case, **more), width)
        made.append(x)
        return x.open()
    yield make
    for x in made:
        assert not x.errors, x.errors
        x.p.close()


def cooled(world, option, *, clear=True, ts1=50.0, outside=None):
    """기본 냉각 흐름에서 승인까지 하고 끝까지 간 처리 건."""
    world.deploy_course('c3_cooling')
    c = world.alert(evidence={'values': {'CE': 46.2, 'TS1': 55.6}})
    did = c.judge([fan(score=3.38, production='keep'), wash(score=2.18, production='stop')])
    main.book[did]['facts'] = {'order_due_h': 5.99, 'order_penalty_per_h': 120}
    world.heals['HYD-01'] = {'TS1': ts1}
    c.approve('운전원 승인', option, 'role:operator')
    if world.commands:
        world.ack()
    if outside:
        world.outside['HYD-01'] = outside
    world.values['HYD-01']['TS1'] = ts1
    if clear:
        world.clear(c.alert)
    world.settle()
    return c


# ---------------------------------------------------------------- 결과 카드
def test_미달로_끝났는데_경보가_켜져_있으면_지금_상태와_실제로_할_수_있는_다음_일을_말한다(world, screen):
    c = cooled(world, 'skill:fan-max', clear=False, ts1=57.4)
    s = screen(world, c, units={'HYD-01': {'TS1': 62.4}})
    s.p.wait_for_selector('[data-result-now]')
    s.p.wait_for_timeout(1200)
    card = s.text('#caseTop .case-result')
    assert '지금 HYD-01의 유온은 62.4 ℃이고, 경보가 이어지고 있습니다' in card and '[쿨러 복구]를 누르고, 경보가 꺼진 뒤' in card, card
    assert '책임자가' not in card and s.p.get_attribute('#caseTop footer a.go', 'href') == '#/scenario'
    world.clear(c.alert)                                    # 쿨러를 복구해 경보가 꺼졌다
    s.s.refresh()
    s.p.wait_for_function("() => !document.querySelector('[data-result-now]')", timeout=9000)


def test_반려해도_설비가_여전히_뜨겁다는_것을_말한다(world, screen):
    world.deploy_course('c3_cooling')
    c = world.alert()
    c.judge([fan()])
    c.reject('운전원 승인', 'role:operator', '현장에서 먼저 확인하겠습니다')
    world.settle()
    s = screen(world, c, units={'HYD-01': {'TS1': 62.0}})
    s.p.wait_for_selector('[data-result-now]')
    card = s.text('#caseTop .case-result')
    assert '반려' in card and '현장에서 먼저 확인하겠습니다' in card and '경보가 이어지고 있습니다' in card, card


def test_꼴찌_안이_정상으로_끝나도_감수한_것과_추천안의_점수가_카드에_있다(world, screen):
    c = cooled(world, 'skill:fin-wash')
    card = screen(world, c).text('#caseTop .case-result')
    assert '점수 2.18점 · 추천안 「팬 최대 운전」 3.38점' in card and '납기 지연 위약금 시간당 120만 원' in card and '가상 설비는 정비하는 동안 서지 않아' in card, card
    assert '경보가 이어지고' not in card


def test_구매가_모자라게_끝나면_현재고와_가용이_왜_다른지와_다시_발주할_일이_없음을_말한다(world, screen):
    world.http.stock['P-PMP-SEAL'].update(on_hand=2, reserved=2, reorder_point=2)
    world.http.quotes[1]['fail_rate'] = .12
    world.deploy_course('c3_spare')
    c = world.alert('SPARE_BELOW_MIN', 'HYD-03', {'part_no': 'P-PMP-SEAL', 'need_qty': 7})
    c.judge([buy('sup:c-cheap', 56)])
    c.approve('구매 담당 승인', 'skill:buy-cheap', 'role:purchasing')
    world.settle()
    s = screen(world, c)
    card = s.text('#caseTop .case-result')
    assert '가용 재고 6개 (현재고 8개 − 예약 2개)' in card and '지금 다시 발주할 것은 없습니다' in card and '다시 발주해야' not in card, card
    name, pill, said = next(r for r in s.rows() if r[0].startswith('입고'))
    assert pill == '일부 입고' and said.endswith('발주한 7개 가운데 6개만 입고됐습니다. 1개는 검수에서 불합격해 반품했습니다.'), said


def test_재주문점_아래로_남으면_어디서_다시_발주하는지_말한다(world, screen):
    world.http.stock['P-PMP-SEAL'].update(on_hand=2, reserved=2, reorder_point=9)
    world.http.quotes[1]['fail_rate'] = .12
    world.deploy_course('c3_spare')
    c = world.alert('SPARE_BELOW_MIN', 'HYD-03', {'part_no': 'P-PMP-SEAL', 'need_qty': 7})
    c.judge([buy('sup:c-cheap', 56)])
    c.approve('구매 담당 승인', 'skill:buy-cheap', 'role:purchasing')
    world.settle()
    s = screen(world, c)
    card = s.text('#caseTop .case-result')
    assert '다시 발주해야 합니다' in card and '결함 시뮬레이션에서 HYD-03의 [예비품 구매 시작]을 누르세요' in card and s.p.get_attribute('#caseTop footer a.go', 'href') == '#/scenario', card


def test_내용을_비운_보고는_정상을_두_번_말하지_않고_어떻게_끝났는지를_말한다(world, screen):
    world.deploy(*line('Process_1', '내 쿨러 흐름', 'COOLER_DEGRADATION', JUDGE, APPROVE, [('냉각 명령', COMMAND)], end=('결과 보고', {'part': 'svc:report', 'config': {'outcome': '정상'}})))
    c = world.alert()
    c.judge([fan()])
    c.approve('승인', 'skill:fan-max', 'role:operator')
    world.ack()
    world.settle()
    s = screen(world, c)
    lead = s.text('#caseTop .case-result .result-main')
    assert lead.startswith('설비 명령은 실행됐지만 효과는 확인하지 않고 끝났습니다') and s.text('#caseTop .case-result').count('정상') == 1, s.text('#caseTop .case-result')


# ---------------------------------------------------------------- 진행 상황의 말이 결과와 같은 까닭을 말하는가
def test_다른_조작이_끼어_효과를_모르면_기준_밖이라고_하지_않는다(world, screen):
    touched = {'boot': 'b', 'seq': 1, 'kind': 'manual', 'what': '현장 패널 수동 조작 — 쿨러 팬 속도 80 %', 'by': 'LOCAL', 'at': M.iso(world.time)}
    world.outside['HYD-01'] = dict(touched, seq=0, kind='boot')
    c = cooled(world, 'skill:fan-max', ts1=52.3, clear=False, outside=touched)
    name, pill, said = next(r for r in screen(world, c).rows() if r[0] == '효과 확인')
    assert pill == '효과 알 수 없음' and '기준' not in said and '승인한 조치가 효과를 냈는지 알 수 없습니다' in said, (pill, said)


@pytest.mark.parametrize('ts1, pill', [(52.3, '경보 안 꺼짐'), (57.4, '기준 밖')], ids=['값은 기준 안', '값도 기준 밖'])
def test_효과_확인의_알약은_무엇이_안_됐는지를_말한다(world, screen, ts1, pill):
    c = cooled(world, 'skill:fan-max', ts1=ts1, clear=False)
    row = next(r for r in screen(world, c).rows() if r[0] == '효과 확인')
    assert row[1] == pill, row


def test_단계_표는_낸_값을_값까지_적고_가지_않은_단계는_접는다(world, screen):
    s = screen(world, cooled(world, 'skill:fan-max', ts1=57.4, clear=False))
    html = s.p.evaluate('() => hydInstances.logPane(hydInstances.I.view)')
    s.p.evaluate("html => { document.body.insertAdjacentHTML('beforeend', '<div id=\"probe\">' + html + '</div>'); }", html)
    seen = s.p.evaluate("""() => { const t = document.querySelector('#probe table.log-table'); return { rows: [...t.tBodies[0].rows].map(r => [r.cells[0].innerText.trim(), r.cells[4].innerText.trim()]),
        fold: [...document.querySelectorAll('#probe details')].find(d => d.querySelector('summary').innerText.startsWith('가지 않은 단계')).textContent } }""")
    names = [r[0] for r in seen['rows']]
    assert dict(seen['rows'])['효과 확인'].startswith('회복: 아니요'), seen['rows']
    assert names[-1].startswith('결과 보고: 미달') and names[0].startswith('원인 진단'), '한 단계만 시간 차례로'
    assert '정비 수행' not in names and '정비 수행' in seen['fold']


# ---------------------------------------------------------------- 멈춘 건
def test_멈춘_건은_내가_할_일과_메뉴_숫자와_알림에_있다(world, screen):
    c = late_then_stuck(world)
    world.tick()
    s = screen(world, c)
    first = s.p.evaluate("""() => { const g = document.querySelector('#instList .rows-group'), r = g.nextElementSibling; return [g.innerText.replace(/\\s+/g, ' '), r.innerText.replace(/\\s+/g, ' ')] }""")
    assert first[0].startswith('내가 할 일') and '멈춤' in first[1] and 'HYD-01 · 냉각 명령 단계' in first[1], first
    assert s.text('#navTodo') == '1'
    s.p.wait_for_function("() => document.querySelector('#noticeView .rows')")
    assert '「냉각 명령」 단계가 멈췄습니다' in s.p.inner_text('#noticeView')
    assert '사람 조치 필요' in s.text('#caseTop') and not s.p.query_selector('#todoPanel section.turn'), '멈춘 단계에 승인 판을 열지 않는다'
    assert '전달 완료' not in s.text('#instRecord') and '폐기 사유' not in s.text('#instRecord'), '설비 명령이 없는 안이라 멈춘 것은 승인을 폐기하거나 다시 판단할 일이 아니다'


def test_멈춘_건을_닫으면_무엇이_왜_멈췄고_왜_닫았는지가_결과와_진행_상황에_있다(world, screen):
    c = late_then_stuck(world)
    world.rt.close_agent_task(c.row('냉각 명령')['id'], ME, '설비 명령이 없는 안이라 닫음')
    world.tick()
    s = screen(world, c)
    card = s.text('#caseTop .case-result')
    assert '명령을 보내지 않고 닫음' in card and '승인한 조치는 실행되지 않았습니다' in card and '설비 명령이 없는 안이라 닫음' in card, card
    assert '승인한 안 「쿨러 핀 세척」에는 설비 명령이 없습니다' in card
    body = s.p.inner_text('#instDetail')
    assert 'StepNeedsPerson' not in body and '[오류]' not in body
    row = next(r for r in s.rows() if r[0] == '냉각 명령')
    assert row[1] == '취소' and '닫은 사유' in row[2] and s.rows()[-1][0] == '처리 건을 닫음', s.rows()
    assert '명령을 보내지 않고 닫음' in s.text('#instList')


def test_알림이_맨_마지막에_끝난_건도_왼쪽_목록과_결과_칸과_흐름_그림이_같은_말을_한다(world, screen):
    """2026-12-27 가이드대로 해 본 9-7: 승인하고 냉각 명령과 결과 보고까지 끝났는데, PC 가 바빠 지연 알림이 맨 마지막에 끝나자 맨 위 결과와 왼쪽 목록에 「승인 지연 · 운전원 승인을 1분째 기다리고 있습니다.
    처리 건에서 승인하거나 반려하세요」가 남았다. 진행 상황 목록에는 「정상」으로 보고했다고 되어 있었다."""
    world.deploy(COOL1, dict(S6, name='내 쿨러 경보'), 'Process_1')
    c = world.alert(evidence={'values': {'CE': 46.2, 'TS1': 55.7}})
    c.judge([fan()])
    world.waiting_turn.add('승인 지연 알림')
    world.advance(601)
    c.approve('운전원 승인', 'skill:fan-max', 'role:operator')
    world.ack()
    world.waiting_turn.clear()
    world.settle()
    s = screen(world, c)
    card, listed, rows = s.text('#caseTop .case-result'), s.text('#instList'), {r[0]: r[2] for r in s.rows()}
    assert '정상' in card and '효과는 확인하지 않고 끝났습니다' in card and '기다리고 있습니다' not in card and '승인 지연' not in card, card
    assert '정상' in listed and '승인 지연' not in listed and '진행 중' not in s.text('.case-head'), listed
    assert '「정상」으로 보고했습니다' in rows['결과 보고'] and '담당자(생산관리자)에게 알렸습니다 — 운전원 승인을 10분째' in rows['승인 지연 알림'], rows
    assert ends(c.view) == {'처리 완료', '알림 보냄'}


# ---------------------------------------------------------------- 사람이 적어 끝낸 건
def test_사람이_적어_끝낸_건은_무엇을_적었는지를_결과로_보인다(browser):
    """교대 인수인계 · 경보 검토: 전에는 「결과 보고가 남지 않은 처리 건입니다」라고 해 무언가 빠진 것처럼 읽혔다."""
    w = S.World('인계검토')
    v = w.view
    for a in v['workitems']:
        if a['activity_id'] == 'A2':
            a.update(status='DONE', end_date=S.T(100), output={'sender_decision': 'approve', 'sender_notes': '필터 교체까지 확인했습니다'})
    v['instance'].update(status='COMPLETED', end_date=S.T(90), end_event='E', end_label='인수 확인 기록 완료', current_activity_ids=[])
    p = browser.new_page(viewport={'width': 1366, 'height': 1000})
    p.add_init_script(S.ES)
    p.route('**/*', w.answer)
    p.goto('http://127.0.0.1:18/index.html')
    p.wait_for_function('() => window.hydMenu && window.hydInbox && hydInbox.me()', timeout=20000)
    S.opened(p, w)
    card = re.sub(r'\s+', ' ', p.inner_text('#caseTop .case-result'))
    assert '인수 확인 기록 완료' in card and '인수자에게 전달' in card and '필터 교체까지 확인했습니다' in card and '남지 않은' not in card, card
    p.close()


def test_되돌려_보낸_교대는_무엇을_되물었고_어떻게_끝났는지가_한_사람에_한_줄로_이어진다(browser):
    """2026-12-24 11회차 그림의 끝 화면: 제목과 칸 이름이 네 번 되풀이되고 「설비 조치·발주·정비 완료가 아닌 인계 확인입니다: 아니요」가 있었으며, 정작 넘긴 글은 보이지 않았다."""
    w = S.World('인계검토')
    v, forms = w.view, w.view['definition']['forms']
    tick = '설비 조치·발주·정비 완료가 아닌 인계 확인입니다'
    form = next(f for f in forms.values() if any(x['key'] == 'sender_decision' for x in f['fields_json']))
    form['fields_json'].append({'key': 'communication_only', 'type': 'boolean', 'text': tick})
    row = next(a for a in v['workitems'] if a['activity_id'] == 'A2')
    first = {**row, 'id': 'A2-first', 'status': 'DONE', 'start_date': S.T(200), 'end_date': S.T(180), 'output': {'sender_decision': 'revise', 'sender_notes': '입고 예정과 실제 재고를 구분해 주세요', 'communication_only': False}}
    row.update(status='DONE', start_date=S.T(120), end_date=S.T(100), output={'sender_decision': 'approve', 'sender_notes': '고친 글을 넘깁니다', 'communication_only': True})
    v['workitems'].append(first)
    v['instance'].update(status='COMPLETED', end_date=S.T(90), end_event='E', end_label='이어받음', current_activity_ids=[])
    p = browser.new_page(viewport={'width': 1366, 'height': 1000})
    p.add_init_script(S.ES)
    p.route('**/*', w.answer)
    p.goto('http://127.0.0.1:18/index.html')
    p.wait_for_function('() => window.hydMenu && window.hydInbox && hydInbox.me()', timeout=20000)
    S.opened(p, w)
    said = p.evaluate("() => [...document.querySelectorAll('#caseTop .case-result > section > .kv > dd')].map(d => d.innerText.split('\\n').map(x => x.trim()).filter(Boolean))")
    assert len(said) == 2 and said[0][0].startswith('보완 요청 · ') and said[0][1:] == ['입고 예정과 실제 재고를 구분해 주세요'], said
    assert said[1][0].startswith('인수자에게 전달 · ') and said[1][1:] == ['고친 글을 넘깁니다', tick], said
    card = p.locator('#caseTop .case-result')
    assert card.locator('.result-main').inner_text() == '이어받음' and '아니요' not in card.inner_text(), card.inner_text()
    summary = v['instance']['variables_data'] and next(x['value'] for x in v['instance']['variables_data'] if x['key'] == 'handover_summary')
    fold = card.locator('details.fold')
    assert fold.count() >= 1 and not fold.first.evaluate('d => d.open')
    fold.first.locator('summary').first.click()
    fold.first.locator('.rd-lines > li').first.wait_for()      # 접기는 바로 열리고 속 글은 다음 장면에 그려진다
    text = re.sub(r'\s+', '', fold.first.inner_text())
    assert re.sub(r'\s+', '', summary)[-24:] in text and '입고예정과실제재고를구분해주세요' not in text, text[:400]
    assert fold.first.locator('.rd-lines > li').count() >= 3, '받는 사람이 하나씩 짚을 수 있게 문장마다 한 줄이다'
    p.close()


def test_결과_보고_없이_끝난_건은_마지막에_무엇이_됐는지를_결론으로_말한다(world, screen):
    """2026-12-24 10회차 정기 정비 그림: 끝 이름은 「정비팀에 넘김」인데 결과 칸은 「처리 완료 · 모든 단계를 마쳤습니다」라 그래서 무엇이 됐는지 알 수 없었다."""
    c = no_report(world, '정비팀에 넘김')
    c.approve('승인', 'skill:fin-wash', 'role:operator', '핀을 씻습니다')
    world.settle()
    lead, whole = ending(world, screen, c, '정비팀에 넘김')
    assert '정비 요청' in lead and '등록했습니다' in lead and '모든 단계를 마쳤습니다' not in whole and '핀을 씻습니다' in whole, whole


def test_결과_보고_없이_반려로_끝난_건은_아무것도_실행하지_않았다고_말한다(world, screen):
    """사람이 직접 시작한 흐름은 반려 뒤에 결과 보고가 없어도 등록된다(경보 흐름은 등록 검사가 막는다)."""
    n = [("startEvent", "S", "시작", 0, 0), ("task", "A1", "제안", 0, 1), ("userTask", "A2", "운전원 승인", 1, 2), ("exclusiveGateway", "G", "승인?", 1, 3),
         ("serviceTask", "R", "결과 보고", 2, 4), ("endEvent", "E", "끝", 2, 5), ("endEvent", "E2", "이번에는 안 함", 1, 5)]
    f = [("F1", "S", "A1"), ("F2", "A1", "A2"), ("F3", "A2", "G"), ("F4", "G", "R", "승인"), ("F5", "R", "E"), ("F6", "G", "E2", "반려")]
    m = {"name": "내 제안", "start": {"kind": "human", "fields": []}, "lanes": {}, "timers": {}, "flows": {"F4": OK, "F6": {"default": True}},
         "tasks": {"A1": PROPOSE, "A2": OPEN_CHOICE("운전원"), "R": report("알림", "승인했습니다", "결과")}}
    world.deploy(make("Process_p", "내 제안", L, n, f, (), {"G": "F6"}), m, "Process_p")
    inst = world.rt.start_definition("Process_p", "1", "req-1", {})
    world.tick()
    c = M.Case(world, inst["proc_inst_id"], None, None)
    propose(world, c, "1", "2")
    say(world, c, "운전원 승인", approval_part.REJECT)
    world.settle()
    lead, whole = ending(world, screen, c, '이번에는 안 함')
    assert lead == '「운전원 승인」에서 반려해 아무것도 실행하지 않고 끝났습니다' and '모든 단계를 마쳤습니다' not in whole, whole


def no_report(world, end):
    """결과 보고 단계가 없는 흐름: 판단 → 승인 → 정비 요청 등록 → end(반려하면 보고하고 끝난다)."""
    n = [("startEvent", "S", "경보", 0, 0, MSG), ("task", "A1", "판단", 0, 1), ("userTask", "A2", "승인", 1, 2), ("exclusiveGateway", "G", "승인?", 1, 3),
         ("serviceTask", "W", "정비 요청 등록", 2, 4), ("endEvent", "E", end, 2, 5), ("serviceTask", "X", "반려 보고", 1, 5), ("endEvent", "E2", "반려 종결", 1, 6)]
    f = [("F1", "S", "A1"), ("F2", "A1", "A2"), ("F3", "A2", "G"), ("F4", "G", "W", "승인"), ("F5", "W", "E"), ("F6", "G", "X", "반려"), ("F7", "X", "E2")]
    m = {"name": "내 정비", "start": {"kind": "alert", "patterns": ["COOLER_DEGRADATION"]}, "lanes": {}, "timers": {}, "flows": {"F4": OK, "F6": {"default": True}},
         "tasks": {"A1": JUDGE, "A2": APPROVE, "W": COURSE["c3_cooling"][2]["tasks"]["T_wo"], "X": report("반려", "반려했습니다. {approval_reason}")}}
    world.deploy(make("Process_w", "내 정비", L, n, f, (), {"G": "F6"}), m, "Process_w")
    c = world.alert()
    c.judge([wash()])
    return c


def ending(world, screen, c, end):
    """(결론 문장, 결과 칸 전체). 목록 · 머리 · 결과 칸이 같은 말로 끝을 부르는지도 본다."""
    s = screen(world, c)
    card = s.p.locator('#caseTop .case-result')
    assert card.locator('.tag').inner_text() == s.p.locator('#instDetail .case-title .tag').inner_text() == end, card.inner_text()
    return card.locator('.result-main').inner_text(), card.inner_text()


# ---------------------------------------------------------------- 되돌리기
def effects_panel(s):
    """[자세한 기록] › 「다시 수행 · 복구」의 「이전 조치의 영향」을 펼친다. 처리 건을 막 열었을 때의 다시 그리기가 접기를 새로 만들 수 있어, 펼친 채로 보일 때까지 누른다."""
    s.p.evaluate("() => { document.querySelector('#caseMore').open = true; document.querySelector('[data-more-tab=recover]').click(); }")
    s.p.wait_for_function("""() => { document.querySelectorAll('#effectsPanel details').forEach(d => { d.open = true; });
        const t = document.querySelector('#effectsPanel table'); return !!t && t.getClientRects().length > 0 && window.__shown === t || (window.__shown = t, false) }""", polling=400)


def test_입고한_발주에는_되돌리기_단추가_없고_왜_안_되는지_말한다(world, screen):
    world.deploy_course('c3_spare')
    c = world.alert('SPARE_BELOW_MIN', 'HYD-03', {'part_no': 'P-PMP-SEAL', 'need_qty': 7})
    c.judge([buy(amount=140)])
    c.approve('구매 담당 승인', 'skill:buy-oem', 'role:purchasing')
    world.settle()
    s = screen(world, c)
    effects_panel(s)
    text = s.text('#effectsPanel')
    assert '물건이 이미 창고에 들어와' in text and '되돌릴 수 있음' not in text and not s.p.query_selector('#efCompensate'), text


def test_사유를_비우고_되돌리기를_누르면_사유를_적으라고만_한다(world, screen):
    world.deploy_course('c3_spare')
    c = world.alert('SPARE_BELOW_MIN', 'HYD-03', {'part_no': 'P-PMP-SEAL', 'need_qty': 7})
    c.judge([buy(amount=140)])
    c.approve('구매 담당 승인', 'skill:buy-oem', 'role:purchasing')
    s = screen(world, c)
    effects_panel(s)
    s.p.click('#efCompensate')
    assert s.text('#effectsPanel .form-foot [role=status]') == '사유를 입력하세요'


# ---------------------------------------------------------------- 목록 · 폭
def test_목록의_줄은_이름이_길어도_어느_설비인지_보인다(browser):
    w = S.World('정상')
    row = lambda i, name, asset: {'proc_inst_id': f'c.{i}', 'proc_inst_name': f'{name} {asset}', 'proc_def_id': 'c3_cooling', 'proc_def_version': S.DEF['c3_cooling']['version'], 'status': 'COMPLETED', 'start_date': S.T(900 + i),
                                  'end_date': S.T(800), 'kind': 'case', 'current_activity_ids': [], 'attention': None, 'end_label': '검토 기록 끝', 'end_event': 'E', 'variables_data': [{'key': 'asset', 'value': asset}]}
    w.rows = [row(1, '쿨러 경보 처리 (다시 판단)', 'HYD-02'), row(2, '받는 흐름이 없는 경보 검토', 'HYD-03')]
    p = browser.new_page(viewport={'width': 1366, 'height': 900})
    p.add_init_script(S.ES)
    p.route('**/*', w.answer)
    p.goto('http://127.0.0.1:18/index.html')
    p.wait_for_function('() => window.hydMenu && window.hydInbox && hydInbox.me()', timeout=20000)
    S.opened(p, w)
    seen = p.evaluate("""() => [...document.querySelectorAll('#instList .row')].map(r => { const m = r.querySelector('.row-meta'), t = r.querySelector('.row-title');
        return [t.innerText, m.innerText.split(' · ')[0], m.scrollWidth <= m.clientWidth + 1 && t.scrollWidth <= t.clientWidth + 1] })""")
    assert ['쿨러 경보 처리 (다시 판단)', 'HYD-02', True] in seen and ['받는 흐름이 없는 경보 검토', 'HYD-03', True] in seen, seen
    p.close()


def test_지켜보는_칸의_기준_밖_글자가_알약_가운데에_선다(browser):
    w = S.World('효과확인')
    hot = {'time_scale': 20, 'units': {'HYD-01': {'asset': 'HYD-01', 'status': {'state': 'RUN', 'mode': 'REMOTE_AUTO'}, 'tags': {'TS1': 57.4, 'CE': 46.2}, 'faults': []}}}
    p = browser.new_page(viewport={'width': 1366, 'height': 1000})
    p.add_init_script(S.ES)
    p.route('**/*', lambda r: r.fulfill(json=hot) if 'plant-sim' in r.request.url and not r.request.url.endswith('/stream') else w.answer(r))
    p.goto('http://127.0.0.1:18/index.html')
    p.wait_for_function('() => window.hydMenu && window.hydInbox && hydInbox.me()', timeout=20000)
    S.opened(p, w)
    p.wait_for_function("() => document.querySelector('.watch-facts dd .tag')?.innerText === '기준 밖'", timeout=9000)
    off = p.evaluate("""() => { const t = document.querySelector('.watch-facts dd .tag'), r = document.createRange(); r.selectNodeContents(t);
        const a = t.getBoundingClientRect(), b = r.getBoundingClientRect(); return Math.abs((a.top + a.bottom) / 2 - (b.top + b.bottom) / 2) }""")
    assert off <= 1, f'글자가 알약 가운데에서 {off}px 벗어났다'
    p.close()


def test_좁은_폭에서도_진행_상황의_문장이_잘리지_않는다(world, screen):
    s = screen(world, cooled(world, 'skill:fan-max'), width=1024)
    cut = s.p.evaluate("() => [...document.querySelectorAll('#instRecord .step-sub')].filter(x => x.scrollHeight > x.clientHeight + 1).map(x => x.innerText)")
    assert cut == [], cut
