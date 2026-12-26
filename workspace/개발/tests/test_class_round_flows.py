"""수업 한 바퀴 도구(class_round.py)의 흐름 부분이 새 화면에서 실제로 도는가. 도구는 진짜 HTTP 로 포털을 부르므로 메모리 포털(memory_flows)을 이 PC 포트에 띄운다.
처리 건이 도는 부분(엔진 · 설비 · AI)은 여기 없다 — 그 판정(cooler_run)은 처리 건 기록을 지어 주고 맞는 것은 통과 · 틀린 것은 실패하는지만 본다."""
import sys

import pytest
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from playwright.sync_api import sync_playwright
import memory_flows
from agent_screen_data import Extra
from conftest import ROOT, WWW, Served
from flow_screen import World, opened

sys.path.insert(0, str(ROOT / 'workspace' / '개발' / 'scripts'))
import class_round as cr  # noqa: E402
MINE = 'agent:u-mine'


def portal(patch):
    made = memory_flows.portal(patch); process, repo = made.app, made.repo; repo.users.append({'id': MINE, 'username': '교대 인수인계 my', 'is_agent': True, 'agent_type': 'agent', 'goal': '인계안을 쓴다', 'tools': 'neo4j'})
    @process.get('/api/agents')
    def agents(): return [{'id': u['id'], 'name': u['username'], 'goal': u.get('goal', ''), 'tools': [], 'skills': [], 'steps': [], 'origin': 'seed'} for u in repo.users if u['is_agent']]
    @process.get('/api/instances')
    def instances(limit: int = 100, page: bool = False, status: str = ''): return []
    app = FastAPI()
    @app.api_route('/svc/{rest:path}', methods=['GET', 'POST', 'PUT', 'DELETE'])
    async def other(rest: str, request: Request): return JSONResponse([] if any(x in rest for x in ('patterns', 'notices', 'incidents')) else {})
    app.mount('/', StaticFiles(directory=WWW, html=True))
    async def front(scope, receive, send):      # nginx 처럼 /svc/process 를 떼고 넘긴다(수업 경계의 문지기가 /api/ 로 시작하는 길만 본다)
        if scope['type'] == 'http' and scope['path'].startswith('/svc/process/'): scope = dict(scope, path=scope['path'][12:], raw_path=scope['raw_path'][12:]); return await process(scope, receive, send)
        return await app(scope, receive, send)
    return Served(front, lifespan='off'), repo


@pytest.fixture
def R(tmp_path, monkeypatch):
    monkeypatch.setattr(cr, 'host_ports', lambda: {}); monkeypatch.setattr(cr, 'resolve_rows', lambda r, code: r.tags.setdefault(code, code))
    served, repo = portal(monkeypatch)
    with sync_playwright() as p:
        b = p.chromium.launch(); page = b.new_context(viewport={'width': 1440, 'height': 900}, locale='ko-KR').new_page(); page.set_default_timeout(12_000)
        r = cr.Round(page, tmp_path, {}); r.portal = served.url; r.process, r.plant, r.detector, r.agent, r.enterprise, r.worker = (f'{served.url}/svc/{s}' for s in ('process', 'plant-sim', 'detector', 'agent', 'enterprise-sim', 'agent-worker'))
        r.ai_mode, r.lab, r.repo = 'replay', '-', repo; r.open(); page.wait_for_function('() => window.hydMenu && window.hydInbox && hydInbox.me()')
        yield r
        b.close()
    served.close()


def failed(r, *known): return [(v.name, v.note[:600]) for v in r.verdicts if not v.ok and not any(k in v.name for k in known)]


def test_13_기본_제공_흐름_열어_보기와_그리다_만_그림이_새_화면에서_끝까지_돈다(R):
    cr.lab_13_flow_mapping(R); assert not failed(R), failed(R); names = ' '.join(v.name for v in R.verdicts)
    assert len(R.verdicts) >= 14 and '지운다' in names and '서버 400' in names and 'MyHandover' not in R.repo.drafts


def test_14b_쿨러_그림을_넣어_배포하고_고쳐서_판본_2를_배포하고_경보에서_내린다(R, monkeypatch):
    seen = []
    def run(r, version, revised):      # 처리 건은 메모리 서버에 없다 — 배포한 판본만 확인하고 끝난 것으로 둔다
        now = cr.routes(r)['COOLER_DEGRADATION']; seen.append((now['definition'], str(now['version']), revised))
        return {'instance': {'variables_data': [{'key': 'recovered', 'value': True}, {'key': 'work_order', 'value': {'ref': 'WO-1'}}]}}, 'p1'
    monkeypatch.setattr(cr, 'cooler_run', run); monkeypatch.setattr(cr, 'restore_and_close', lambda r, pid: {}); monkeypatch.setattr(cr, 'view_of', lambda r, pid: {'instance': {'proc_def_version': '1'}})
    cr.lab_14b_my_cooler_flow(R); assert not failed(R), failed(R)
    assert seen == [('Process_1', '1', False), ('Process_1', '2', True)] and cr.routes(R)['COOLER_DEGRADATION']['definition'] == 'c3_cooling'
    n = len(R.verdicts); seen.clear()      # 같은 PC에서 한 번 더 돌려도 된다(흐름과 판본이 남아 있다)
    cr.lab_14b_my_cooler_flow(R); assert not failed(R, '앞서 끝난 처리 건'), failed(R); assert len(R.verdicts) > n and seen[0][1] == '3' and cr.routes(R)['COOLER_DEGRADATION']['definition'] == 'c3_cooling'


def test_14b_중간에_멈추면_실패로_적고_쿨러_경보를_원래_흐름에_돌려놓는다(R, monkeypatch):
    monkeypatch.setattr(cr, 'cooler_run', lambda *a, **k: (None, None)); monkeypatch.setattr(cr, 'restore_and_close', lambda r, pid: {})
    cr.lab_14b_my_cooler_flow(R); assert [v.name for v in R.verdicts if not v.ok] == ['실습이 화면에서 끝까지 갔다(멈춰서 도구가 내 흐름을 경보에서 내렸다)'] and cr.routes(R)['COOLER_DEGRADATION']['definition'] == 'c3_cooling'


def handover(r, monkeypatch):
    """17의 흐름 부분만: 문서 · 스킬 · 에이전트 만들기와 처리 건은 대역이다."""
    monkeypatch.setattr(cr, 'ingest_manual', lambda *a: True); monkeypatch.setattr(cr, 'current_batch', lambda *a: None); monkeypatch.setattr(cr, 'agent_form', lambda *a, **k: ''); monkeypatch.setattr(cr, 'new_instance', lambda *a: None)
    real, skills = r.get, []
    def get(url, timeout=30):
        if url.endswith('/api/kg/manuals'): return []
        if url.endswith('/api/skills'): skills.append(1); return [] if len(skills) == 1 else [{'skill_name': 'my-shift-handover-review'}]
        return real(url, timeout)
    monkeypatch.setattr(r, 'get', get)
    from playwright.sync_api import Locator
    for name in ('click', 'fill', 'check', 'select_option'):      # 에이전트 화면에서 하는 일은 건너뛴다(흐름 화면의 것은 그대로 누른다)
        was = getattr(Locator, name); monkeypatch.setattr(Locator, name, lambda self, *a, _w=was, **k: None if any(x in str(self) for x in ('data-ag-', 'data-new-', 'data-f="', 'data-f-skill')) else _w(self, *a, **k))
    cr.lab_17_shift_handover(r)


def test_17_제공_교대_그림을_가져와_내_에이전트를_고르고_등록하고_시작한다(R, monkeypatch):
    monkeypatch.setattr(cr, 'agents', lambda r: [{'id': MINE, 'name': '교대 인수인계 my_shift_handover'}])
    handover(R, monkeypatch); assert not failed(R, '한 처리 건 시작'), failed(R)
    sent = R.repo.started; assert sent['definition_id'] == 'ShiftHandover' and sent['variables']['asset'] == cr.HANDOVER_ASSET and sent['variables']['shift_label'] == '다음 교대' and sent['variables']['as_of'][-6] in '+-'
    saved = R.repo.drafts['ShiftHandover']['mapping']['tasks']; assert [saved[k]['agent'] for k in ('task_draft', 'task_draft_r2', 'task_draft_r3')] == [MINE] * 3


NAMES = ['원인 진단 · 조치 제안', '운전원 승인', '승인 지연 알림', '냉각 명령', '효과 확인', '정비 요청 등록', '결과 보고', '결과 보고: 반려']
def view(status='RUNNING', outcome=None, version='2', **st):
    rows = [{'id': n, 'activity_id': n, 'activity_name': n, 'status': st[n.replace(' · ', '_').replace(' ', '_').replace(':', '')], 'output': {'cliagents_session_id': 'replay:x'}} for n in NAMES if n.replace(' · ', '_').replace(' ', '_').replace(':', '') in st]
    return {'instance': {'status': status, 'proc_def_id': 'Process_1', 'proc_def_version': version, 'variables_data': [{'key': 'result_report', 'value': {'outcome': outcome}}]}, 'workitems': rows, 'events': []}
WAIT = dict(원인_진단_조치_제안='DONE', 운전원_승인='IN_PROGRESS', 승인_지연_알림='DONE'); END = dict(WAIT, 운전원_승인='DONE', 냉각_명령='DONE', 효과_확인='DONE', 정비_요청_등록='DONE', 결과_보고='DONE')


@pytest.mark.parametrize('waiting, ended, bad', [
    (view(**WAIT), view('COMPLETED', '정상', **END), None),
    (view(**dict(WAIT, 냉각_명령='DONE')), view('COMPLETED', '정상', **END), '승인하기 전에는 설비 명령이'),
    (view(version='1', **WAIT), view('COMPLETED', '정상', **END), '그 판본으로 열렸다'),
    (view(**WAIT), view('COMPLETED', '미달', **END), '처리 건이 정상으로 끝난다'),
    (view(**WAIT), view('COMPLETED', '정상', **{k: v for k, v in END.items() if k != '효과_확인'}), '처리 건이 정상으로 끝난다'),
], ids=['맞음', '승인 전 명령', '다른 판본', '미달', '효과 확인 빠짐'])
def test_14b_처리_건_판정은_맞는_기록만_통과시킨다(tmp_path, monkeypatch, waiting, ended, bad):
    monkeypatch.setattr(cr, 'host_ports', lambda: {}); state = {'v': waiting}
    class Page: on = staticmethod(lambda *a: None); screenshot = staticmethod(lambda **k: None)
    r = cr.Round(Page(), tmp_path, {}); r.ai_mode = 'replay'; r.shot = lambda name: None
    def decide(*a, **k): state['v'] = ended; return True, ''
    for name, fn in {'ensure_idle': lambda r: True, 'degrade': lambda r: ('p1', ''), 'view_of': lambda r, pid: state['v'], 'card_decide': decide}.items(): monkeypatch.setattr(cr, name, fn)
    cr.cooler_run(r, '2', True); wrong = [v.name for v in r.verdicts if not v.ok]; assert (wrong == []) if bad is None else (len(wrong) == 1 and bad in wrong[0]), wrong


def test_에이전트_폼은_고른_도구_서버만_저장하고_취소하면_쓰던_것을_버린다(tmp_path, monkeypatch):
    """폼이 바뀐 두 곳: 서버 목록은 「고른 것만 쓰기」를 골라야 나오고, 쓰던 폼의 [취소]는 버릴지 묻는다."""
    monkeypatch.setattr(cr, 'host_ports', lambda: {}); W = World(monkeypatch); W.extra = Extra(); W.fail[('POST', '/api/agents')] = (409, '이름이 「점검」인 에이전트가 이미 있습니다. 다른 이름을 적으세요')
    with sync_playwright() as p:
        b = p.chromium.launch(); page = opened(b, W, 1440, tab='agents'); page.set_default_timeout(8000); r = cr.Round(page, tmp_path, {}); page.locator('[data-new-agent]').click()
        assert cr.agent_form(r, name='점검', goal='본다', tools=['neo4j', 'hyd-dmn']) == '이름이 「점검」인 에이전트가 이미 있습니다. 다른 이름을 적으세요'; cr.form_cancel(r); assert page.locator('[data-ag-form], [data-resume]').count() == 0
        W.fail.clear(); page.locator('[data-new-agent]').click(); assert cr.agent_form(r, name='점검', goal='본다', tools=['neo4j', 'hyd-dmn']) == ''; assert W.log[-1][2]['tools'] == ['neo4j', 'hyd-dmn']; b.close()
