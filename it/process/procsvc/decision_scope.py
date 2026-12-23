"""Bind a submitted decision to the exact producing work item and generation.

The consumer is a claim fence, not user authentication. 판단 접수와 결과 대조는 세대와 상관없이 같은 규칙이다(P1-20 — 0세대 판단을
범위 없이 받던 호환 갈래를 지움: 워커 · dmn-mcp 는 늘 실행 머리글로 process_scope 를 싣는다).
"""
from . import engine


def expected(inst, workitem):
    return {'tenant': inst['tenant_id'], 'instance': inst['proc_inst_id'], 'workitem': workitem['id'],
            'generation': int(workitem.get('generation') or 0), 'version': workitem.get('version')}


def validate_submission(inst, defn, workitem, scope):
    if not isinstance(scope, dict):
        raise ValueError('판단에 어느 처리 건의 어느 단계가 낸 것인지(process_scope)가 없어 접수하지 않았습니다')
    if (not workitem or workitem.get('tenant_id') != inst['tenant_id']
            or workitem.get('proc_inst_id') != inst['proc_inst_id']
            or workitem.get('version') != inst['proc_def_version']):
        raise ValueError('판단을 낸 단계가 이 처리 건의 단계가 아니거나 흐름 판본이 다릅니다')
    if type(scope.get('generation')) is not int or any(scope.get(k) != v for k, v in expected(inst, workitem).items()):
        raise ValueError('판단을 낸 단계 · 차수 · 흐름 판본이 지금 처리 건과 다릅니다')
    if inst.get('status') != 'RUNNING' or inst.get('is_deleted'):
        raise ValueError('이미 끝난 처리 건의 판단은 접수하지 않습니다')
    if scope['generation'] != int(inst.get('rework_generation') or 0):
        raise ValueError('다시 수행하기 전 차수의 판단은 접수하지 않습니다')
    if (workitem['status'] != 'IN_PROGRESS' or workitem.get('draft_status') != 'STARTED'
            or not workitem.get('consumer') or scope.get('consumer') != workitem.get('consumer')):
        raise ValueError('이 판단 단계를 지금 맡고 있는 AI 에이전트의 판단이 아니라 접수하지 않았습니다')
    activity = defn.activities.get(workitem['activity_id']) or {}
    if workitem.get('agent_orch') != 'cliagents' or 'decision_id' not in activity.get('outputData', []):
        raise ValueError('판단 번호를 내는 AI 에이전트 단계만 판단을 등록할 수 있습니다')


def validate_output(inst, workitem, decision):
    if not isinstance(decision, dict):
        raise ValueError('이 단계의 결과가 가리키는 판단 기록을 찾을 수 없습니다')
    values = engine.variables(inst)
    origin = decision.get('origin') or {}
    scope = origin.get('process_scope') or {}
    if (origin.get('incident') != values.get('incident') or decision.get('asset') != values.get('asset')
            or any(scope.get(k) != v for k, v in expected(inst, workitem).items())):
        raise ValueError('이 단계가 이번 차수에 새로 낸 판단이 아닙니다')
    if decision.get('state') != 'PENDING_APPROVAL':
        raise ValueError('이미 처리한 판단을 새 판단으로 다시 쓸 수 없습니다')
