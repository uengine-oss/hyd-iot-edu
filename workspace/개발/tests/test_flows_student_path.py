"""학생이 흐름 화면에서 누르는 길 그대로(가져오기 → 단계 설정 → 등록 → 배포 → 고친 그림 → 경보에서 내리기 → 지우기) — 수업 단계.

업무 DB 자리만 메모리다(memory_flows). 실제 DB 로는 test_flows_api · test_bpmn_store · test_flow_deploy 가 본다.
"""
import copy

import pytest

from procsvc import course_policy as CP
from memory_flows import ME, portal
from student_drawing import BUY, COOL1, COOL2, SHIFT
from test_bpmn_import_drawings import BUYING, COOL, COOL_AGAIN, changed


@pytest.fixture
def p(monkeypatch):
    return portal(monkeypatch)


def put(p, did, mapping):
    status, view = p.api('GET', f'/api/flows/{did}')
    merged = {k: {**view['mapping'][k], **v} if isinstance(v, dict) and k != 'start' else v for k, v in mapping.items()}
    status, view = p.api('PUT', f'/api/flows/{did}/mapping', {'mapping': {**view['mapping'], **merged}})
    assert status == 200, view
    return view


def bring(p, xml=COOL1, mapping=COOL, **more):
    status, view = p.api('POST', '/api/flows/import', {'xml': xml, 'file_name': 'cooler.bpmn', **more})
    assert status == 200, view
    return put(p, view['definition_id'], mapping)


def register(p, did):
    status, out = p.api('POST', f'/api/flows/{did}/register', {'by': ME})
    assert status == 201, out
    return out['version']


def deploy(p, did, version):
    status, out = p.api('POST', f'/api/process/definitions/{did}/deploy', {'version': version, 'by': ME, 'reason': '수업'})
    assert status == 200, out


def takers(p):
    return {r['pattern_name']: (r['name'], r['mine']) for r in p.api('GET', '/api/flows/deployments')[1]['routes']}


def test_학생_그림을_넣고_등록하고_배포하고_고친_그림을_다시_배포하고_내리고_지운다(p):
    status, first = p.api('POST', '/api/flows/import', {'xml': COOL1, 'file_name': 'cooler.bpmn'})
    assert status == 200 and first['bpmn'] == COOL1 and first['name'] == '쿨러 경보 처리' and first['register'] == {'allowed': True, 'reason': None}
    assert first['state'] == {'latest_version': None, 'same_as_latest': False, 'deployed_version': None, 'same_as_deployed': False, 'alerts': None}
    assert first['check']['branches']['Gateway_1a'] == {'default': 'Flow_7', 'complete': False}
    view = put(p, 'Process_1', COOL)
    assert view['check']['ok'] and view['saved_at'] > first['saved_at'] and 'bpmn' not in view
    assert register(p, 'Process_1') == '1'
    assert p.api('GET', '/api/flows/Process_1')[1]['state']['same_as_latest'] is True
    assert takers(p)['쿨러 성능 저하'] == ('냉각 긴급 대응', False)                          # 등록만으로는 경보를 받지 않는다
    deploy(p, 'Process_1', '1')
    assert takers(p)['쿨러 성능 저하'] == ('쿨러 경보 처리', True)
    status, listed = p.api('GET', '/api/flows')
    states = {f['definition']: f['state'] for f in listed['deployed']}
    assert states == {'Process_1': 'all', 'c3_cooling': 'none', 'c3_pm': 'all', 'c3_spare': 'all'}   # 내 흐름이 받는 경보의 기본 흐름은 운영 중이 아니다
    replaced = next(f for f in listed['deployed'] if f['definition'] == 'c3_cooling')
    assert replaced['taken'] == [{'pattern': 'COOLER_DEGRADATION', 'name': '쿨러 성능 저하', 'by': {'definition': 'Process_1', 'name': '쿨러 경보 처리', 'version': '1', 'mine': True}}]

    # 설정만 고쳐도 · 그림을 고쳐도 「마지막 등록 판본과 다르다」가 나온다 → 화면이 다시 등록 · 배포를 권한다
    assert put(p, 'Process_1', changed(COOL, timers={'Event_4b': 'PT5M'}))['state'] | {'alerts': None} == {
        'latest_version': '1', 'same_as_latest': False, 'deployed_version': '1', 'same_as_deployed': False, 'alerts': None}
    put(p, 'Process_1', COOL)
    status, again = p.api('POST', '/api/flows/import', {'xml': COOL2, 'file_name': 'cooler2.bpmn'})
    assert status == 200 and again['reimport']['kept'] and set(again['reimport']['new']) == {'Activity_6ob', 'Activity_7wo', 'Activity_8bd'}
    assert again['mapping']['tasks']['Activity_1ok'] == COOL['tasks']['Activity_1ok']            # 앞서 고른 단계 설정이 남는다
    assert put(p, 'Process_1', COOL_AGAIN)['check']['ok'] and register(p, 'Process_1') == '2'
    state = p.api('GET', '/api/flows/Process_1')[1]['state']
    assert (state['latest_version'], state['same_as_latest'], state['deployed_version'], state['same_as_deployed']) == ('2', True, '1', False)
    deploy(p, 'Process_1', '2')
    assert p.api('GET', '/api/flows/Process_1')[1]['state']['same_as_deployed'] is True

    status, refused = p.api('DELETE', f'/api/flows/Process_1?by={ME}')
    assert status == 409 and refused['detail']['withdraw'] is True and '먼저 [경보에서 내리기]로 내린 뒤 지우세요' in refused['detail']['reason']
    status, out = p.api('POST', '/api/flows/Process_1/withdraw', {'by': ME, 'reason': '실습 끝'})
    assert status == 200 and out['message'] == '「쿨러 경보 처리」를 경보에서 내렸습니다. 쿨러 성능 저하 경보는 이제 「냉각 긴급 대응」이 받습니다.'
    assert takers(p)['쿨러 성능 저하'] == ('냉각 긴급 대응', False)
    assert p.api('DELETE', f'/api/flows/Process_1?by={ME}')[0] == 200


def test_내_흐름_하나만_내리면_다른_내_흐름은_경보를_그대로_받는다(p):
    bring(p); deploy(p, 'Process_1', register(p, 'Process_1'))
    bring(p, BUY, BUYING); deploy(p, 'Process_buy', register(p, 'Process_buy'))
    assert p.api('POST', '/api/flows/Process_1/withdraw', {'by': ME, 'reason': ''})[1]['detail']['reason'].startswith('경보에서 내리는 까닭을 적으세요')
    assert p.api('POST', '/api/flows/Process_1/withdraw', {'by': ME, 'reason': '끝'})[0] == 200
    now = takers(p)
    assert now['예비품 재고 기준 이탈'] == ('내 예비품 구매', True) and now['쿨러 성능 저하'] == ('냉각 긴급 대응', False)
    status, out = p.api('POST', '/api/flows/Process_1/withdraw', {'by': ME, 'reason': '끝'})
    assert status == 409 and out['detail']['reason'] == '이 흐름은 배포하지 않아 경보를 받고 있지 않습니다'


@pytest.mark.parametrize('did', ['c3_cooling', 'anomaly_response', 'manual_golden_check'])
def test_기본_제공_흐름은_읽기만_한다(p, did):
    status, out = p.api('POST', '/api/flows/import', {'xml': COOL1, 'file_name': 'a.bpmn', 'definition_id': did})
    assert status == 409 and '기본 제공 흐름이 쓰는 이름입니다. 「흐름 구분 이름」에 다른 이름을 적으세요' in out['detail']['reason']
    for method, path, body in (('PUT', f'/api/flows/{did}/mapping', {'mapping': {}}), ('POST', f'/api/flows/{did}/register', {'by': ME}),
                               ('POST', f'/api/flows/{did}/withdraw', {'by': ME, 'reason': '끝'}), ('POST', f'/api/process/definitions/{did}/deploy', {'version': '1', 'by': ME, 'reason': '수업'})):
        status, out = p.api(method, path, body)
        assert status == 403 and '기본 제공 흐름은 읽기만 하므로' in out['detail'], (path, out)
    if did == 'c3_cooling':
        view = p.api('GET', f'/api/flows/{did}')[1]
        assert view['class_flow'] and view['register']['allowed'] is False and view['check']['ok'] and view['bpmn']


def test_정의_JSON_직접_등록과_비용을_막는_선은_그대로다(p):
    status, out = p.api('POST', '/api/process/definitions', {'definition': {'processDefinitionId': 'my_json'}})
    assert status == 403 and 'PBL 기간에 엽니다' in out['detail']
    assert p.api('POST', '/api/mcp/servers', {'name': 'x'})[0] == 403 and p.api('POST', '/api/config/import', {})[0] == 403
    with pytest.raises(CP.AccessDenied, match='제공 문서'):
        CP.Policy(CP.Phase('course')).document('0' * 64)


def test_앞_그림을_고쳐_새_흐름을_만들면_저장하기_전에_묻는다(p):
    """전에는 흐름 구분 이름이 그대로라 앞 흐름의 단계 설정이 말없이 덮였다."""
    bring(p)
    other = BUY.replace('Process_buy', 'Process_1')
    before = copy.deepcopy(p.repo.drafts['Process_1'])
    status, out = p.api('POST', '/api/flows/import', {'xml': other, 'file_name': 'buy.bpmn'})
    assert status == 409 and out['detail']['reason'] == '「쿨러 경보 처리」와 흐름 구분 이름이 같은데 단계가 거의 다릅니다. 새 흐름인가요, 고친 그림인가요?'
    assert out['detail']['confirm'] == {'definition_id': 'Process_1', 'name': '쿨러 경보 처리', 'kept': 0, 'dropped': 6, 'new': 7, 'suggest': 'Process_1_2'}
    assert p.repo.drafts['Process_1'] == before                                             # 묻는 동안 앞 흐름은 그대로다
    status, view = p.api('POST', '/api/flows/import', {'xml': other, 'file_name': 'buy.bpmn', 'definition_id': 'Process_1_2'})
    assert status == 200 and view['mapping']['tasks'] == {} and p.repo.drafts['Process_1'] == before
    status, view = p.api('POST', '/api/flows/import', {'xml': other, 'file_name': 'buy.bpmn', 'same_flow': True})
    assert status == 200 and view['reimport']['dropped'] and p.repo.drafts['Process_1']['bpmn'] == other


def test_같은_파일을_고쳐_이름까지_바꾼_그림은_단계가_많이_같아도_덮기_전에_묻는다(p):
    """2026-12-24 10회차: 정기 정비 파일을 고쳐 만든 예비품 구매 그림은 여섯 단계 가운데 넷이 같아, 묻지 않고 「내 정기 정비」를 덮었다."""
    bring(p)
    other, before = COOL1.replace('쿨러 경보 처리', '내 예비품 구매'), copy.deepcopy(p.repo.drafts['Process_1'])
    assert other != COOL1
    status, out = p.api('POST', '/api/flows/import', {'xml': other, 'file_name': 'buy.bpmn'})
    assert status == 409 and out['detail']['reason'] == '「쿨러 경보 처리」와 흐름 구분 이름이 같은데 그림에 적은 이름은 「내 예비품 구매」입니다. 새 흐름인가요, 고친 그림인가요?'
    assert (out['detail']['confirm']['drawn'], out['detail']['confirm']['dropped']) == ('내 예비품 구매', 0) and p.repo.drafts['Process_1'] == before
    assert p.api('POST', '/api/flows/import', {'xml': other, 'file_name': 'buy.bpmn', 'definition_id': 'my_spare'})[0] == 200 and p.repo.drafts['Process_1'] == before      # 구분 이름을 적으면 새 흐름이다
    assert p.api('POST', '/api/flows/import', {'xml': COOL1, 'file_name': 'a.bpmn'})[0] == 200                                                                                   # 이름이 같은 고친 그림은 묻지 않는다
    assert p.api('POST', '/api/flows/import', {'xml': other, 'file_name': 'buy.bpmn', 'definition_id': 'Process_1'})[0] == 200                                                   # [고친 그림 가져오기]는 어느 흐름인지 이미 골랐다


def test_이름이_같은_내_흐름이_둘이면_알리고_막지는_않는다(p):
    bring(p)
    view = bring(p, COOL1, COOL, definition_id='my_second')
    assert view['check']['ok'] and any('내 다른 흐름의 이름도 「쿨러 경보 처리」입니다' in n['reason'] for n in view['check']['notices'])
    view = put(p, 'my_second', {**COOL, 'name': '냉각 긴급 대응 '})                               # 끝의 빈칸 하나로 기본 제공 흐름의 이름을 쓰던 것
    assert [q['field'] for q in view['check']['problems']] == ['name'] and '기본 제공 흐름의 이름입니다' in view['check']['problems'][0]['reason']


def test_덜_정한_설정도_저장되고_검사로만_말한다(p):
    """화면이 고칠 때마다 저절로 저장한다 — 쓰다 만 상태가 늘 온다."""
    status, _ = p.api('POST', '/api/flows/import', {'xml': COOL1, 'file_name': 'a.bpmn'})
    half = {'start': {'kind': 'human', 'fields': [{'key': '', 'text': '', 'type': 'select'}]}, 'tasks': {'Activity_0ai': {'part': 'task:decide'}, 'Activity_1ok': {'part': 'human', 'fields': [{'key': 'a', 'type': 'select'}]}},
            'flows': {'Flow_4': {'var': 'approval', 'op': '=='}}, 'lanes': {}, 'timers': {}, 'name': ''}
    status, view = p.api('PUT', '/api/flows/Process_1/mapping', {'mapping': half})
    assert status == 200 and view['mapping'] == half and p.api('GET', '/api/flows/Process_1')[1]['mapping'] == half
    assert {q['where']['at'] for q in view['check']['problems']} >= {'Event_0s1', 'Activity_0ai', 'Activity_1ok'} and view['check']['ok'] is False
    status, out = p.api('POST', '/api/flows/Process_1/register', {'by': ME})
    assert status == 400 and out['detail']['reason'].startswith('고칠 곳이 ') and out['detail']['problems']


def test_제공_교대_그림은_제공한_단계_설정으로_시작하고_마음대로_고친다(p):
    status, view = p.api('POST', '/api/flows/import', {'xml': CP.HANDOVER['xml'], 'file_name': 'shift.bpmn'})
    assert status == 200 and view['definition_id'] == 'ShiftHandover' and view['mapping'] == CP.HANDOVER['mapping'] and view['check']['ok']
    mapping = copy.deepcopy(view['mapping'])
    mapping['timers'], mapping['start']['fields'] = {}, mapping['start']['fields'] + [{'key': 'inspector', 'text': '점검자', 'type': 'text'}]
    assert p.api('PUT', '/api/flows/ShiftHandover/mapping', {'mapping': mapping})[1]['check']['ok']
    renamed = CP.HANDOVER['xml'].replace('id="ShiftHandover"', 'id="my_shift"').replace('processRef="ShiftHandover"', 'processRef="my_shift"').replace('bpmnElement="ShiftHandover"', 'bpmnElement="my_shift"')
    status, view = p.api('POST', '/api/flows/import', {'xml': renamed, 'file_name': 'shift.bpmn', 'definition_id': 'my_shift'})
    assert status == 200 and view['mapping']['tasks'] == CP.HANDOVER['mapping']['tasks'] and view['check']['ok']
    status, view = p.api('POST', '/api/flows/import', {'xml': SHIFT, 'file_name': 'mine.bpmn'})
    assert status == 200 and view['mapping']['tasks'] == {}                                   # 내가 그린 그림은 대신 골라 주지 않는다


def test_수업_경계_표는_막힌_기본_제공_흐름만_말한다(p):
    status, view = p.api('GET', '/api/course-access')
    assert set(view['closed']['start']) >= {'alert_triage', 'anomaly_response', 'ask_agent', 'manual_golden_check'} and not set(view['closed']['start']) & {'c3_cooling', 'shift_handover', 'Process_1', 'ShiftHandover'}
    assert 'c3_cooling' in view['closed']['assign'] and 'shift_handover' not in view['closed']['assign']
    assert not {'importable_flow', 'handover_editable', 'assignable_definitions', 'startable_definitions'} & set(view) and set(view['reasons']) == {'assign', 'start', 'document'}
    assert p.api('POST', '/api/instances/start', {'definition_id': 'alert_triage'})[0] == 403


def test_흐름_목록이_단계_종류와_경보를_지금_받는_흐름을_함께_준다(p):
    bring(p); deploy(p, 'Process_1', register(p, 'Process_1'))
    cat = p.api('GET', '/api/flows/catalog')[1]
    now = {x['pattern']: x for x in cat['patterns_info']}
    assert now['COOLER_DEGRADATION']['now'] == {'definition': 'Process_1', 'name': '쿨러 경보 처리', 'version': '1', 'mine': True} and now['COOLER_DEGRADATION']['command'] is True
    assert now['SPARE_BELOW_MIN']['now']['definition'] == 'c3_spare' and now['SPARE_BELOW_MIN']['command'] is False and now['OIL_ANALYSIS']['now'] is None
