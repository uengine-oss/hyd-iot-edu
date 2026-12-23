"""Durable CMMS request and real receipt; no synthetic work-order identities.

정비 요청은 둘이다. ① 승인한 조치 후보에 들어 있던 정비(approved-action) — 할 일은 그 동작이 가리키는 절차(SOP), 때는 승인한 후보의 정비 시점이다.
② 설비 명령만 있는 조치(팬 최대 운전) 뒤에 흐름이 덧붙이는 요청(process-definition-followup) — 급한 불을 끈 뒤 원인을 손봐 달라는 것이라, 할 일은
무엇을 손볼지(고장이 난 구성 요소)이고 때는 아무도 정하지 않았다. 전에는 할 일이 조치 이름(「팬 최대 운전」), 때가 「즉시」로 남아 쿨러를 점검하라는
요청이 「지금 팬을 돌려라」로 읽혔다(2026-12-22 사용자).
"""
from copy import deepcopy

from hydcommon.maintenance_policy import UNSCHEDULED

from . import decisions, machine
from .step_errors import CLOSE_STEP, StepNeedsPerson


def followup_task(option):
    """조치 뒤에 남기는 점검 요청의 할 일: 「오일 쿨러 점검(팬 최대 운전 뒤)」. 구성 요소는 판단이 지식 지도에서 실어 온 것(cards 의 component)이고,
    지식에 없으면 무엇이라고 짐작하지 않고 「고장 원인 점검」이라고 한다. 값을 바꿔 승인한 안(「팬 최대 운전(팬 속도 설정 85 %로 바꿈)」)은 원래 절차 이름으로 부른다 — 바꾼 값은 승인 기록에 있다."""
    done = (option.get('reviewed_choice') or {}).get('reference_name') or option.get('name') or option.get('sopId')
    return f"{option.get('component') or '고장 원인'} 점검({done} 뒤)"


def request_for_option(option):
    from hydcommon.execution_scope import require_executable
    require_executable(option)
    change = [a for a in option.get('actions',[]) if a.get('code') == 'WO_RESCHEDULE']
    if change:
        plan = option.get('maintenancePlan')
        if len(change) != 1 or not isinstance(plan,dict) or plan.get('code') != 'WO_RESCHEDULE':
            raise ValueError('승인한 조치에 일정을 바꿀 기존 정비 요청과 새 정비 시간이 없습니다 — 판단을 다시 받으세요')
        return dict(skill=option['id'],sop=option['sopId'],system='sys:cmms',
                    value=change[0].get('value'),source='approved-action',**deepcopy(plan))
    if option.get('source_id') and not option.get('actions'):
        raise ValueError('이 절차에는 실행할 동작이 없어 정비 요청을 내지 않습니다 — 다른 조치를 고르거나 판단을 다시 받으세요')
    actions = [a for a in option.get('actions', []) if a.get('code') == 'WO_CREATE']
    if len(actions) > 1:
        raise ValueError('한 조치 후보에 정비 요청 동작이 둘 이상이라 어느 것을 낼지 정할 수 없습니다 — 판단을 다시 받으세요')
    if not option.get('id') or not option.get('sopId'):
        raise ValueError('승인한 조치 후보에 조치 방법(SOP)이 없어 정비 요청을 낼 수 없습니다 — 판단을 다시 받으세요')
    action = actions[0] if actions else {}
    if action.get('target') not in (None, 'sys:cmms'):
        raise ValueError(f"정비 요청은 정비 시스템(CMMS)으로만 냅니다 — 조치 후보의 대상이 {action.get('target')} 입니다")
    return {'skill':option['id'], 'sop':option['sopId'], 'code':'WO_CREATE',
            'name':action.get('name') or '정비 요청',
            'system':action.get('target') or 'sys:cmms',
            'value':action.get('value') if actions else followup_task(option),
            'param':action.get('param'),
            'source':'approved-action' if actions else 'process-definition-followup',
            # 승인한 조치에 정비가 없으니 정한 때도 없다. 흐름이 정비 시간을 정해 두었으면(window_var) 등록 단계가 그 값으로 바꾼다
            **({} if actions else {'window': {'undecided': True, 'label': UNSCHEDULED}}),
            **({'schedule_plan':deepcopy(option['maintenancePlan'])} if option.get('maintenancePlan') else {})}


def no_maintenance_time(option) -> str:
    """승인한 카드가 내는 정비인데 언제 하는지가 카드에도 흐름에도 없을 때의 까닭 — 정비 요청 등록(instances._run_work_order)이 이 말로 사람에게 넘긴다."""
    return (f"승인한 조치 후보 「{(option or {}).get('name') or (option or {}).get('id') or '?'}」에 정비를 언제 할지가 정해져 있지 않아 정비 요청을 등록하지 않았습니다. "
            "정비 시스템(CMMS)의 예정된 정비 시간을 확인한 뒤 판단을 다시 받으세요")


def _same_order(saved, request) -> bool:
    """저장해 둔 요청과 같은 정비 요청인가 — 같은 판단의 같은 안에서 내는 같은 거래인가만 본다. 할 일 글 · 때 · 그 밖의 칸은 같은 요청을 적는 꼴이라, 포털을 새
    판으로 올리면 달라질 수 있다(전에는 통째로 견줘, 올리기 전에 멈춘 요청을 다시 보낼 길이 없었다). 업무 시스템은 같은 판단의 같은 거래를 한 번만 받고, 이미
    받은 것과 내용이 다르면 스스로 거절한다(ent.exec_skill)."""
    return all(saved.get(k) == request[k] for k in ('decision', 'option')) and (saved.get('item') or {}).get('code') == request['item'].get('code')


def prepare(ctx, decision, item):
    """업무 시스템을 부르기 전에 보낼 요청을 사건에 저장한다(부르던 중에 끊겨도 무엇을 보내려 했는지 남는다). 내도 되는지는 여기서 본다: 이 판단에서 사람이
    승인했고, 사건이 새 승인을 기다리거나 승인 없이 끝나지 않았다. 아니면 다시 해도 같으므로 바로 사람에게 넘긴다(StepNeedsPerson)."""
    inc_id = (decision.get('origin') or {}).get('incident')
    if not inc_id:
        return None
    inc = ctx.incidents.get(inc_id)
    if inc is None or inc.asset != decision.get('asset'):
        raise ValueError('정비 요청의 사건 · 설비가 승인한 판단과 다릅니다 — 처리 건 화면에서 지금 판단을 확인하세요')
    option = next(o for o in decision['options'] if o['id'] == decision['chosen'])
    request = {'decision':decision['id'], 'option':decision['chosen'],
               'option_name':option.get('name'), 'by':decision.get('approvedBy'),
               'item':deepcopy(item)}
    if not request['by']:
        raise ValueError('정비 요청을 승인한 사람 기록이 없어 낼 수 없습니다 — 사람 승인 뒤에만 정비 요청을 냅니다')
    with machine.STATE_LOCK:   # A143: the saved request and its rollback are one step for a concurrent snapshot
        saved = inc.work_order_request
        if saved is not None and not _same_order(saved, request):
            raise StepNeedsPerson('이 사건에는 다른 조치로 저장해 둔 정비 요청이 있어 새로 내지 않았습니다', '정비 시스템(CMMS)에 그 요청이 등록됐는지 확인한 뒤 ' + CLOSE_STEP)
        if inc.work_order is not None:            # 영수증을 이미 적었다 — 답을 다시 받는 것뿐이라 저장한 요청을 바꾸지 않는다
            return inc
        if not decisions.approved(decision):
            raise StepNeedsPerson('정비 요청은 사람이 승인한 뒤에만 냅니다. 이 판단은 지금 승인된 상태가 아닙니다', CLOSE_STEP + ' 흐름에서 정비 요청을 승인 뒤에 두세요')
        if inc.state in machine.UNAPPROVED_STATES:
            raise StepNeedsPerson(f'정비 요청은 사람이 승인한 뒤에만 냅니다(지금 사건: {_state_name(inc.state)})', CLOSE_STEP)
        if saved != request:
            inc.work_order_request = request
            try:
                ctx.persist()
            except Exception:
                inc.work_order_request = saved
                raise
    return inc


def _state_name(state):
    from . import definition
    return definition.state_label(state)


class _Audit(machine.Effects):
    def __init__(self):
        self.events = []

    def emit_audit(self, event):
        self.events.append(event)


def confirm(ctx, inc, item, result):
    if inc is None:
        return
    before = deepcopy(inc.__dict__)
    fx = _Audit()
    request = inc.work_order_request
    receipt = dict(result, name=item.get('name'), sop=item.get('sop'), requested_value=item.get('value'),
                   source=item.get('source'), decision=request['decision'])
    with machine.STATE_LOCK:   # A143: __dict__.clear()+update() rollback must not be captured half-way by a snapshot
        try:
            inc.approved_by = request['by']
            machine.on_work_order(inc, receipt, fx)
            ctx.persist()
        except Exception:
            inc.__dict__.clear()
            inc.__dict__.update(before)
            raise
    for event in fx.events:
        ctx.audit(inc.asset, event['actor'], event['event'], event['detail'], incident=inc.id)
    if getattr(ctx, 'after_incident', None):
        ctx.after_incident(inc)
