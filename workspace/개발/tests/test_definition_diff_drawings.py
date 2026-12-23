"""「기준과 비교」 — 학생이 제공 그림을 bpmn.io 에서 다시 저장해 id 가 모두 바뀌어도, 같은 단계끼리 맞춰 바뀐 것만 보인다."""
import json
import re
from copy import deepcopy

import pytest

from procsvc import bpmn_import as B, course_policy as CP, definition_diff as D
from student_drawing import COOL1
from test_bpmn_import_drawings import COOL, cat                        # noqa: F401 — cat 은 픽스처


def built(cat, xml, mapping, did):
    out = B.check(B.parse_bpmn(xml), mapping, {'catalog': cat, 'definition_id': did, 'version': '1', 'file_name': 'a.bpmn', 'xml_sha256': 'x'})
    assert out['ok'], out['problems']
    return out['definition']


def drawn_again(did):
    """bpmn.io 에서 새로 그린 것처럼 모든 id 를 무작위 꼴로 바꾼 (그림, 단계 설정)."""
    _, xml, mapping = CP.COURSE_FLOWS[did]
    parsed, new = B.parse_bpmn(xml), {}
    for prefix, key in (('Activity', 'tasks'), ('Event', 'starts'), ('Event', 'ends'), ('Event', 'boundaries'), ('Gateway', 'gateways'), ('Flow', 'flows')):
        for n, x in enumerate(parsed[key]):
            new[x['id']] = f'{prefix}_{key[0]}{n}q{len(new):03d}'
    xml = re.sub(r'(?<=")([^"]+)(?=")|(?<=>)([^<>]+)(?=</bpmn:(?:incoming|outgoing|flowNodeRef)>)', lambda m: new.get(m[0], m[0]), xml)
    m = deepcopy(mapping)
    for key in ('tasks', 'flows', 'timers'):
        m[key] = {new[k]: v for k, v in m[key].items()}
    return xml, m


def test_id만_다른_같은_그림은_같다고_말한다(cat):
    """전에는 냉각 긴급 대응 그림을 그대로 다시 그려도 「추가 49 · 삭제 49」였다."""
    for did in CP.COURSE_FLOWS:
        base = built(cat, *CP.COURSE_FLOWS[did][1:], did)
        xml, mapping = drawn_again(did)
        diff = D.compare_import(base, built(cat, xml, dict(mapping, name='내 흐름'), 'mine'))
        assert [c['text'] for c in diff['changes']] == ['흐름 이름 변경'], (did, [c['text'] for c in diff['changes']][:9])


def test_고친_곳만_이름으로_말하고_그림의_id를_보이지_않는다(cat):
    base = built(cat, *CP.COURSE_FLOWS['c3_pm'][1:], 'c3_pm')
    xml, mapping = drawn_again('c3_pm')
    task = next(k for k, v in mapping['tasks'].items() if v['part'] == 'task:select-or-reject')
    mapping['tasks'][task]['role'] = '생산관리자'
    diff = D.compare_import(base, built(cat, xml, dict(mapping, name='내 정기 정비'), 'mine'))
    said = [c['text'] for c in diff['changes']]
    assert any(re.fullmatch('단계 「.+」 변경: 담당 역할', t) for t in said) and not any(re.search('Activity_|Flow_|Gateway_|Event_', t) for t in said), said
    assert diff['counts']['추가'] <= 1 and diff['counts']['삭제'] <= 1, said                       # 담당 역할 하나가 바뀐 것뿐


def test_쿨러_첫_그림은_같은_단계끼리_맞추고_다른_것만_보인다(cat):
    base = built(cat, *CP.COURSE_FLOWS['c3_cooling'][1:], 'c3_cooling')
    parsed = B.parse_bpmn(COOL1)
    mapping, _ = B.merge_mapping(parsed, None, cat)
    for k, v in COOL.items():
        mapping[k] = {**mapping[k], **v} if k != 'start' else v
    diff = D.compare_import(base, built(cat, COOL1, mapping, 'mine'))
    steps = {change: {c['name'] for c in diff['changes'] if c['kind'] == '단계' and c['change'] == change} for change in ('추가', '삭제', '변경')}
    assert steps['삭제'] == {'효과 확인', '정비 요청 등록', '정비 수행', '결과 보고: 정상', '결과 보고: 미달', '결과 보고: 조치 종류 확인 필요'}, steps
    assert steps['추가'] == {'결과 보고'}, steps                      # 기본 흐름에는 「정상」 보고가 둘(명령 뒤 · 정비 뒤)이라 어느 것인지 억지로 짝짓지 않는다


def test_바뀐_값을_JSON이나_원래_이름이_아니라_화면의_말로_보인다(cat):
    """전에는 보고 제목 하나를 고쳐도 단계 설정 전체가 중괄호째 두 번 나오고, 시계는 PT10M · 경보는 COOLER_DEGRADATION 으로 보였다."""
    base = built(cat, *CP.COURSE_FLOWS['c3_cooling'][1:], 'c3_cooling')
    xml, m = drawn_again('c3_cooling')
    m['name'], m['start']['patterns'] = '내 흐름', ['PUMP_LEAKAGE', 'COOLER_DEGRADATION']
    m['timers'] = {k: 'PT1H30M' for k in m['timers']}
    parts = {v['part']: v for v in m['tasks'].values()}
    parts['task:select-or-reject']['role'] = '생산관리자'
    ok = next(v for v in m['tasks'].values() if v['part'] == 'svc:report' and v['config']['outcome'] == '미달')
    ok['config'].update(title='새 제목', outcome='지연', notify=[{'role': 'role:prod-mgr', 'when': "approval == '승인'"}])
    parsed = B.parse_bpmn(xml)
    out = B.check(parsed, m, {'catalog': cat, 'definition_id': 'mine', 'version': '1', 'file_name': 'a.bpmn', 'xml_sha256': 'x'})
    assert out['definition'], out['problems']
    diff = D.compare_import(base, out['definition'], {'agent:cooling': '냉각 긴급 대응 에이전트'})
    rows = [(f['label'], f['before'], f['after']) for c in diff['changes'] for f in c['fields'] if c['change'] == '변경']
    for want in (('받는 경보', '쿨러 성능 저하', '쿨러 성능 저하 · 펌프 내부 누설'), ('울리는 때', '10분 뒤', '1시간 30분 뒤'), ('담당 역할', '운전원', '생산관리자'),
                 ('처리 결과', '미달', '지연'), ('더 알릴 사람', '없음', '생산관리자(승인 결과 = 승인)')):
        assert want in rows, (want, rows)
    text = json.dumps([(c['text'], [(f['label'], f['before'], f['after']) for f in c['fields']]) for c in diff['changes'] if c['change'] == '변경'], ensure_ascii=False)
    assert not re.search(r'\\"|PT\d|COOLER_|role:|agent:|Activity_|Event_|Gateway_|Flow_', text), text
    assert any(c['text'] == '시계 「승인 지연」 변경: 울리는 때' for c in diff['changes'])


@pytest.mark.parametrize('before, after, row', [
    ({'condition': "approval == '승인'"}, {'properties': {'default': True}}, ('갈림 조건', '승인 결과 = 승인', '그 밖의 경우')),
    ({'condition': 'approved_amount > 300'}, {'condition': 'approved_amount >= 500'}, ('갈림 조건', '승인한 금액 > 300', '승인한 금액 ≥ 500')),
    ({'condition': "chosen_skill_kind == 'control'"}, {'condition': 'recovered == True'}, ('갈림 조건', '승인한 조치의 종류 = 설비 명령', '설비가 회복했는가 = 예')),
    ({'condition': 'temp > 60 and temp < 70'}, {}, ('갈림 조건', 'temp > 60 and temp < 70', '조건 없음')),
])
def test_화살표의_조건은_고른_말로_보인다(before, after, row):
    def raw(extra):
        return {'processDefinitionId': 'x', 'gateways': [{'id': 'g', 'name': '승인?'}], 'activities': [{'id': 't', 'name': '명령'}],
                'sequences': [dict({'id': 'f', 'source': 'g', 'target': 't'}, **extra)]}
    [change] = D.compare(raw(before), raw(after))['changes']
    assert change['text'] == '화살표 「승인?」 → 「명령」 변경: 갈림 조건' and [(f['label'], f['before'], f['after']) for f in change['fields']] == [row]


def test_단계_종류를_바꾸면_딸린_칸을_늘어놓지_않고_종류로_말한다():
    a = {'activities': [{'id': 't', 'name': '확인', 'type': 'userTask', 'role': '운전원', 'tool': 'formHandler:u_t', 'inputData': ['asset'], 'outputData': ['ok']}]}
    b = {'activities': [{'id': 't', 'name': '확인', 'type': 'serviceTask', 'role': '시스템', 'tool': 'process:report', 'inputData': [], 'outputData': ['result_report'],
                         'service': {'outcome': '정상'}}]}
    from procsvc import effect_parts
    b['activities'][0]['tool'] = effect_parts.REPORT_TOOL
    [change] = D.compare(a, b)['changes']
    assert [(f['label'], f['before'], f['after']) for f in change['fields']] == [('담당 역할', '운전원', '시스템'), ('단계 종류', '담당자 입력', '결과 보고')]


def test_읽는_말로는_같아_보이는_차이도_숨기지_않는다():
    a = {'alertPolicy': {'patterns': {'PM_DUE': {'requireClear': True}}}}
    [change] = D.compare(a, {'alertPolicy': {'patterns': {'PM_DUE': {'requireClear': False}}}})['changes']
    assert change['fields'][0]['before'] != change['fields'][0]['after']


def test_시간은_우리말로_읽는다():
    from procsvc.flow_words import duration_text
    assert [duration_text(x) for x in ('PT10M', 'P6D', 'PT1H30M', 'PT45S', 'PT', 'P', '10분', None)] == ['10분', '6일', '1시간 30분', '45초', None, None, None, None]
