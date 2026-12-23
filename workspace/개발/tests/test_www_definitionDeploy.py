"""흐름 화면의 「판본 · 배포」와 「경보별 운영 흐름」(it/portal/www/definitionDeploy.js — 패널은 index.html 의 view-flows 안에 있다) — 「기본 제공 흐름과 비교」 단추를 다는 판정, 배포 창이 말하는 달라지는 것.
node 에 실제 화면 파일을 index.html 차례로 싣는다(브라우저 쪽만 대역 — www_node.page_dom). 서버 응답 모양은 서버 코드 그대로:
versions 의 compare_base = flow_deploy.compare_base, 경보별 운영 흐름 = flow_deploy.routes. 배포 창을 열어 사유를 적고 배포하는 길은 test_흐름화면_새판.py 가 실제 브라우저로 잰다."""
import pytest

from www_node import page_dom, run

FILES = ['ui.js', 'layers.js', 'courseAccess.js', 'definitionRegistry.js', 'definitionDeploy.js']


# 배포 패널은 흐름 화면에 들어올 때 읽는다(app.js 의 탭 진입 표 hydTabs) — 여기서는 화면을 옮기지 않으므로 표만 대역으로 둔다
TABS = "globalThis.hydTabs = { shown: [], onShow(fn) { this.shown.push(fn); } };"


def js(script, data=None):
    return run(FILES, script, data, prelude=page_dom() + TABS)


REF = {'definition': 'anomaly_response', 'version': '2.2', 'name': '설비 이상 조치', 'why': '이 흐름의 처음 판본'}
OTHER = {'definition': 'anomaly_response', 'version': '2.2', 'name': '설비 이상 조치', 'pattern': 'PUMP_LEAKAGE', 'why': '이 흐름이 없으면 같은 경보를 받는 흐름'}


@pytest.mark.parametrize('status, version, shown', [
    # 기준 흐름: 기준 판본 자신만 빼고 단다
    ({'id': 'anomaly_response', 'compare_base': REF}, '2.2', False),
    ({'id': 'anomaly_response', 'compare_base': REF}, '2.3', True),
    # 경보로 시작하는 학생 흐름: 서버가 고른 기준(다른 흐름)과 — 판본이 기준 판본 번호와 같아도 다른 흐름이라 단다
    ({'id': 'student_pump', 'compare_base': OTHER}, '1', True),
    ({'id': 'student_pump', 'compare_base': OTHER}, '2.2', True),
    # 강사가 설치한 수업 흐름 · 경보로 시작하지 않는 흐름(교대 · 질문): 서버가 기준 없음(null) — 단지 않는다(눌러 봐야 409, W3-03)
    ({'id': 'c3_pm', 'compare_base': None, 'alert_entry': True, 'class_flow': True}, '1', False),
    ({'id': 'shift_handover', 'compare_base': None, 'alert_entry': False}, '1', False),
    # 화면이 경보 흐름 여부를 따로 셈하지 않는다 — 서버 기준이 있으면 단다
    ({'id': 'student_pump', 'compare_base': OTHER, 'alert_entry': False, 'class_flow': False}, '1', True),
])
def test_기본_제공_흐름과_비교_단추는_서버가_정한_비교_기준이_있을_때만_단다(status, version, shown):
    assert js("out(hydDefinitionDeploy.refComparable(DATA.s, { version: DATA.v }))", {'s': status, 'v': version}) is shown


ROUTES = [{'pattern': 'PUMP_LEAKAGE', 'pattern_name': '펌프 내부 누설', 'definition': 'student_pump', 'name': '펌프 누설 대응', 'version': '1'},
          {'pattern': 'COOLER_DEGRADATION', 'pattern_name': '쿨러 성능 저하', 'definition': 'c3_cooling', 'name': '냉각 긴급 대응', 'version': '1'}]
LAST = '이미 열린 처리 건은 열릴 때의 흐름과 판본으로 끝납니다.'


@pytest.mark.parametrize('mode, version, patterns, said', [
    ('deploy', '2', ['PUMP_LEAKAGE'], ['지금 판본 1이 받는 펌프 내부 누설 경보를 판본 2가 받습니다.', LAST]),                      # 내 흐름의 새 판본
    ('deploy', '2', ['PUMP_LEAKAGE', 'COOLER_DEGRADATION'], ['지금 판본 1이 받는 펌프 내부 누설 경보를 판본 2가 받습니다.',
                                                            '지금 「냉각 긴급 대응」이 받는 쿨러 성능 저하 경보를 이 흐름이 받습니다.', LAST]),   # 다른 흐름의 경보를 가져온다
    ('deploy', '1', ['MY_ALARM'], ['MY_ALARM 경보가 나면 이 흐름으로 처리 건이 열립니다.', LAST]),                                # 아무도 받지 않던 경보 · 이름표에 없는 코드는 그대로
    ('withdraw', None, ['PUMP_LEAKAGE'], ['펌프 내부 누설 경보를 더는 받지 않습니다. 내리면 원래 받던 흐름이 다시 받습니다.', '등록한 판본과 이미 열린 처리 건은 그대로입니다.']),
])
def test_배포_창은_어느_흐름이_받던_경보를_가져오는지_이름으로_말한다(mode, version, patterns, said):
    got = run(['ui.js', 'plainWords.js', 'layers.js', 'courseAccess.js', 'definitionRegistry.js', 'definitionDeploy.js'],
              "globalThis.getJ = async url => (/deployments$/.test(url) ? { routes: DATA.r, flows: [] } : { id: 'student_pump', versions: [], history: [] });"
              "await hydDefinitionDeploy.reload('').catch(() => {}); out(hydDefinitionDeploy.effects(DATA.m, 'student_pump', DATA.v, DATA.p));",
              {'r': ROUTES, 'm': mode, 'v': version, 'p': patterns}, prelude=page_dom() + TABS)
    assert got == said
