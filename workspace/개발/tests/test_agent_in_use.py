"""흐름이 단계를 맡긴 내 에이전트는 지워지지 않고, 이미 지워졌으면 워커가 까닭을 말하고 멈춘다. 「쓰는 흐름」은 다음 처리 건이 실제로 쓰는 판본으로 본다."""
import json
from types import SimpleNamespace

import pytest

from procsvc import agent_authoring as A, course_policy as CP, flow_deploy, mcp_dependencies
from memory_flows import ME, portal
from student_drawing import SHIFT
from test_bpmn_import_drawings import SHIFTING
from test_flows_student_path import bring, deploy, register

MINE = {'id': 'agent:u-0a1b', 'username': '내 인계 에이전트', 'role': 'agent', 'is_agent': True, 'agent_type': 'agent', 'origin': 'user', 'tools': '', 'tenant_id': 'hyd'}


@pytest.fixture
def p(monkeypatch):
    p = portal(monkeypatch)
    p.repo.users.append(dict(MINE))
    monkeypatch.setattr('procsvc.student_cases.Store.remove', lambda *a, **k: None)
    return p


def handover(p):
    """제공 교대 그림에 내 에이전트를 붙여 등록한다(11회차)."""
    status, view = p.api('POST', '/api/flows/import', {'xml': CP.HANDOVER['xml'], 'file_name': 'shift.bpmn'})
    assert status == 200, view
    mapping = json.loads(json.dumps(view['mapping']))
    for task in mapping['tasks'].values():
        if task.get('agent'):
            task['agent'] = MINE['id']
    assert p.api('PUT', '/api/flows/ShiftHandover/mapping', {'mapping': mapping})[1]['check']['ok']
    return mapping


def test_흐름이_쓰는_내_에이전트는_지우지_않고_어느_흐름의_어느_단계인지_말한다(p):
    mapping = handover(p)
    register(p, 'ShiftHandover')
    with pytest.raises(A.AuthoringError) as refused:
        A.delete_agent(p.rt, MINE['id'], by=ME)
    assert refused.value.status == 409 and '「내 인계 에이전트」를 쓰는 흐름이 있어 지우지 않았습니다: 「교대 인수인계」 판본 1의 「인계안 작성」' in refused.value.message
    assert any(u['id'] == MINE['id'] for u in p.repo.users)
    for task in mapping['tasks'].values():                       # 다른 에이전트로 바꿔 새 판본을 등록하면(직접 시작하는 흐름은 새 판본이 다음 것이다) 지울 수 있다
        if task.get('agent'):
            task['agent'] = 'agent:handover'
    p.api('PUT', '/api/flows/ShiftHandover/mapping', {'mapping': mapping}); register(p, 'ShiftHandover')
    p.repo.running = [{'proc_def_id': 'ShiftHandover', 'proc_def_version': '1'}]
    with pytest.raises(A.AuthoringError, match='진행 중인 처리 건 1건'):                     # 앞 판본으로 진행 중인 처리 건의 남은 단계도 이 에이전트가 맡는다
        A.delete_agent(p.rt, MINE['id'], by=ME)
    p.repo.running = []
    assert A.delete_agent(p.rt, MINE['id'], by=ME)['deleted'] == MINE['id']
    assert A.missing_agents(p.rt, p.repo.get_proc_def('ShiftHandover', version='1')['definition']) and not A.missing_agents(p.rt, p.repo.get_proc_def('ShiftHandover', version='2')['definition'])


def test_배포한_판본이_있으면_새로_등록한_판본이_아니라_그_판본을_본다(p):
    """9회차 실습 5의 보통 상태: 판본 1이 경보를 받고 판본 2는 등록만 했다."""
    bring(p); deploy(p, 'Process_1', register(p, 'Process_1'))
    assert register(p, 'Process_1') == '2'
    assert flow_deploy.next_versions(p.repo, 'hyd')['Process_1']['prod_version'] == '1'
    p.repo.versions[('Process_1', '1')]['definition']['activities'].append({'id': 'X', 'name': '알림 보내기', 'tool': 'mcp:call', 'service': {'server': 'my-mail', 'tool': 'send'}})
    steps = mcp_dependencies.steps_using(p.repo, 'hyd', ['my-mail'])['my-mail']
    assert [(s['version'], s['activity_name'], s['latest']) for s in steps] == [('1', '알림 보내기', True)]
    deploy(p, 'Process_1', '2')
    assert mcp_dependencies.steps_using(p.repo, 'hyd', ['my-mail'])['my-mail'] == []


def test_단계별_담당도_저장된_답이_없는_에이전트면_실행_전에_말한다(p):
    """판단 단계는 그 경보의 답을 낸 에이전트만, 인계안 단계는 내 에이전트도 된다(내가 그린 그림에서도 — 11회차)."""
    policy = CP.Policy(CP.Phase('course'))
    bring(p); deploy(p, 'Process_1', register(p, 'Process_1'))
    decide = next(s for s in A.agent_activities(p.rt) if s['definition_id'] == 'Process_1')['activity_id']
    with pytest.raises(A.AuthoringError, match='경보의 판단은 「.+」에게 맡기세요') as refused:
        A.set_assignment(p.rt, 'Process_1', decide, MINE['id'], by=ME, course=policy)
    assert refused.value.status == 409 and not p.repo.agent_map
    bring(p, SHIFT, SHIFTING); register(p, 'Process_shift')
    assert A.set_assignment(p.rt, 'Process_shift', 'A1', MINE['id'], by=ME, course=policy)['agent_id'] == MINE['id']


@pytest.mark.parametrize('user_id, gone', [('agent:u-dead', True), ('agent:cooling', False), ('sys:agent', False), (None, False)])
def test_맡은_에이전트가_지워진_단계는_프로필_없이_돌지_않고_멈춘다(user_id, gone):
    from worker import context
    from worker.course_access import Stop
    known = [{'id': 'agent:cooling', 'is_agent': True, 'agent_type': 'agent'}, {'id': 'sys:agent', 'is_agent': True, 'agent_type': 'agent'}]
    repo = SimpleNamespace(list_users=lambda ids, tenant: [u for u in known if u['id'] in ids], get_tenant=lambda t: {}, get_form=lambda *a: None)
    row = {'id': 'w1', 'tenant_id': 'hyd', 'tool': '', 'user_id': user_id}
    if gone:
        with pytest.raises(Stop, match='이 단계를 맡은 AI 에이전트가 지워졌습니다') as stop:
            context.prepare(repo, row, 'hyd')
        assert stop.value.raw == user_id and user_id not in str(stop.value)
    else:
        assert context.prepare(repo, row, 'hyd').form_id == 'freeform'
