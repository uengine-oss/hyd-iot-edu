"""Approved PM scheduling effects, using actual CMMS identities and windows.

정비 시간에 닿을 때의 운전시간(target_hours · hours_at_window)은 「계수기를 읽은 값 + 읽은 때부터 그 정비 시간까지」라(ent.pm_status) 시간이 흘러도
같다 — 승인할 때 계획을 통째로 견준다. 전에는 「지금 값 + 지금부터 남은 시간」이라 36초마다 0.01 h 씩 줄어, 그 칸만 견주지 않는 예외가 있었다.
"""
from copy import deepcopy
import math


def plan(skill, facts, window, rules):
    """`rules`: the compliance rules evaluated for this decision (the bundle crew requirement is one of them)."""
    from .maintenance_policy import crew_required, policy, scope
    if not isinstance(skill.get('source_id'),str) or not skill['source_id'].strip():
        raise ValueError('이 정비 절차가 어느 문서 판본에서 왔는지 확인할 수 없습니다')
    contract=policy(skill.get('maintenance_policy'))
    if any(contract[key].get('source_id')!=skill.get('source_id') for key in ('anchor','model_anchor')):
        raise ValueError('정비 규정을 인용한 문서 판본이 이 정비 절차의 문서 판본과 다릅니다')
    context=facts.get('pm_context') or {}
    scoped=scope(contract,context,context.get('asset'),window,crew_required(rules,skill.get('skillId')))
    actions = skill.get('actions') or []
    changes = [a for a in actions if a.get('code') == 'WO_RESCHEDULE']
    creates = [a for a in actions if a.get('code') == 'WO_CREATE']
    if not changes and not creates:
        raise ValueError('이 정비 절차에 정비 요청 등록이나 일정 변경 동작이 없습니다')
    if len(changes) + len(creates) != 1:
        raise ValueError('이 정비 절차에 정비 요청 동작이 둘 이상이라 어느 것을 낼지 정할 수 없습니다')
    if not isinstance(window, dict) or (not window.get('id') and window.get('immediate') is not True):
        raise ValueError('정비 시스템(CMMS)에서 이 절차를 시행할 정비 시간을 찾지 못했습니다')
    effect = 'WO_RESCHEDULE' if changes else 'WO_CREATE'
    if (effect=='WO_RESCHEDULE') != (contract['stock_effect']=='preserve'):
        raise ValueError('정비 규정의 부품 처리와 동작이 맞지 않습니다 — 일정 변경은 이미 잡아 둔 부품을 그대로 쓰고, 새 정비 요청은 부품을 예약하거나 출고해야 합니다')
    if effect == 'WO_CREATE':
        return dict(code=effect,window=deepcopy(window),source_id=skill.get('source_id'),
                    policy=contract,**scoped)
    if changes[0].get('kind') != 'transaction' or changes[0].get('target') != 'sys:cmms':
        raise ValueError('정비 일정 변경은 정비 시스템(CMMS)의 업무 거래로만 냅니다')
    if not window.get('id') or window.get('basis') != 'hours_at_following_window':
        raise ValueError('미룰 그다음 예정된 정비 시간을 정비 시스템(CMMS)에서 찾지 못했습니다')
    hours = facts.get('hours_at_following_window')
    limit = facts.get('pm_limit_hours')
    if any(type(v) not in (int,float) or not math.isfinite(v) for v in (hours,limit)) or hours > limit:
        raise ValueError('그다음 정비 시간에 닿을 때의 운전시간을 확인할 수 없거나 허용 상한을 넘습니다')
    order = facts.get('existing_pm_order')
    if not isinstance(order,dict) or not isinstance(order.get('id'),str) or not order['id']:
        raise ValueError('일정을 바꿀 기존 정기 정비 요청이 없습니다')
    if order.get('status') != '접수됨' or order.get('completed_at') is not None:
        raise ValueError('기존 정기 정비 요청이 이미 끝났거나 취소돼 일정을 바꿀 수 없습니다')
    if order.get('id') != facts.get('pm_planned_wo'):
        raise ValueError('기존 정비 요청이 이번 정기 정비 차례의 요청이 아닙니다')
    if type(facts.get('pm_cycle')) is not int or facts['pm_cycle'] < 1:
        raise ValueError('이번이 몇 번째 정기 정비 차례인지 확인할 수 없습니다')
    return dict(code=effect,ref=order['id'],expected_order=deepcopy(order),
                window=deepcopy(window),hours_at_window=hours,limit_hours=limit,
                cycle=facts.get('pm_cycle'),source_id=skill.get('source_id'),policy=contract,**scoped)

