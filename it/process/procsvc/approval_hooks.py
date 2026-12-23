"""커밋된 승인 원문을 사건 · 판단 장부에 잇는다. 승인은 흐름의 승인 단계마다 하나라, 한 판단에 두 사람이 차례로 승인할 수 있다(decisions.approvals)."""
from copy import deepcopy

from hydcommon.timeutil import now_iso
from . import decisions, machine
from . import definition as incident_def


def approval_refusal(state: str, reason: str | None = None) -> str:
    """승인 대기가 아닌 사건의 승인 거절 사유(사람이 읽는 문장 + 할 일). 전에는 영어 내부 사유('incident is …; approval requires review')였다."""
    if state == 'RESOLVED_WITHOUT_ACTION':
        return ('승인하기 전에 경보가 풀려 할 조치가 없습니다. 처리 건은 「조치 전 해소」로 끝납니다. 아직 열려 있으면 화면을 새로 고치세요')
    label = incident_def.state_label(state)
    # 에스컬레이션 사유는 코드(ACK_TIMEOUT …)라 사람 문장으로 바꾼다(definition.escalation_cause) — 거절 사유는 사람이 적은 글 그대로
    cause = incident_def.escalation_cause(reason) if state == 'ESCALATED' else None
    tail = f'. {cause[0]}' if cause else f'. 반려 사유: {reason}' if reason and state == 'REJECTED_BY_OPERATOR' else ''
    if state in incident_def.TERMINAL:
        return f'이 사건은 이미 끝나 승인할 수 없습니다(지금 사건: {label}{tail})'
    return f'이 사건은 지금 승인을 받는 상태가 아닙니다(지금 사건: {label}). 진행 중인 조치가 끝난 뒤 화면을 새로 고치세요'


def require_reviewed_commands(option, commands):
    """An approved forecast may authorize only the exact actions it displayed."""
    expected = []
    for action in option.get('actions') or []:
        if action.get('kind') == 'command':
            item = {'code': action['code']}
            if action.get('param'):
                item[action['param']] = action.get('value')
            expected.append(item)
    if expected != commands:
        raise ValueError('승인하려는 조치 값이 화면에서 본 조치 후보의 값과 다릅니다. 바꾼 값으로 다시 미리 본 뒤 승인하세요')


_NO_DECISION = '판단 기록({})을 찾을 수 없습니다. 처리 건 화면을 새로 고친 뒤 다시 하세요'


@machine._transition
def record_execution(d, result):
    """Record the latest outcome per approved atomic action, idempotently."""
    entry = {'skill':result.get('skill'), 'code':result.get('code'),
             'status':'DONE' if result.get('ok') else 'FAILED', 'ref':result.get('ref'),
             'system':result.get('system'), 'detail':result.get('detail') or result.get('error'), 't':now_iso()}
    rows = d.setdefault('executions', [])
    prior = next((x for x in rows if (x.get('skill'), x.get('code')) == (entry['skill'], entry['code'])), None)
    if prior is not None and prior.get('status') == 'DONE' and entry['status'] == 'DONE':
        if prior.get('ref') != entry['ref']:
            raise ValueError(f"업무 시스템이 같은 조치를 두 번 처리했습니다(번호 {prior.get('ref')} · {entry['ref']}). 업무 시스템의 거래 기록을 확인하세요")
    elif prior is not None:
        prior.update(entry)
    else:
        rows.append(entry)
    if d.get('state') == 'PENDING_APPROVAL':
        return                                 # 다음 승인을 기다리는 판단의 상태는 승인이 정한다
    opt = next((o for o in d.get('options', []) if o['id']==d.get('chosen')), {})
    expected = {a.get('code') for a in opt.get('actions', []) if a.get('kind')!='command'}
    done = {x.get('code') for x in rows if x['status']=='DONE'}
    d['state'] = 'PARTIAL' if any(x['status']=='FAILED' for x in rows) else ('EXECUTED' if expected <= done else 'APPROVED')


def delivered_ids(decision) -> list:
    """이 판단에 적힌 승인들의 승인 단계 행 id(차례대로)."""
    return [a.get('todo') for a in decision.get('approvals') or []]


class DecisionDelivery:
    def __init__(self, ctx):
        self.ctx = ctx

    def effects(self, row):
        """Read the owning Incident, local outcomes, and complete enterprise ledger.

        An empty recent-transactions page cannot prove absence of older effects.
        A failed/absent source must propagate, never become an empty list.
        """
        payload = row['payload']
        inc = self.ctx.incidents.get(payload.get('incident'))
        decision = self.ctx.book.get(row['decision_id'])
        if inc is None or inc.asset != payload.get('asset') or decision is None:
            raise ValueError('사건 · 판단 원문을 확인할 수 없습니다')
        if ((decision.get('origin') or {}).get('incident') != inc.id
                or decision.get('asset') != inc.asset):
            raise ValueError('이 판단은 이 사건의 판단이 아닙니다')
        if self.ctx.approval_receipts is None:
            raise ValueError('업무 시스템 기록을 읽는 기능이 연결되지 않았습니다')
        receipts = self.ctx.approval_receipts(row['decision_id'])
        if not isinstance(receipts, list) or any(not isinstance(r, dict) or r.get('decision') != row['decision_id'] for r in receipts):
            raise ValueError('업무 시스템 기록의 응답을 읽을 수 없습니다')
        return {'incident': {'id': inc.id, 'state': inc.state, 'cmdId': inc.cmd_id,
                             'workOrder': inc.work_order, 'workOrderRequest': inc.work_order_request, 'cleared': inc.cleared},
                'decision': row['decision_id'], 'local_executions': deepcopy(decision.get('executions', [])),
                'enterprise_receipts': receipts, 'delivery_results': deepcopy(row.get('results', [])),
                'checked_at': now_iso(), 'scope': 'complete decision ledger and owning Incident; no effect was reversed'}

    def prepare(self, decision_id, option_id, by, role, reason, step=None):
        """승인 사본을 만든다(판단 장부는 바꾸지 않는다). step 은 decisions.approve 와 같다."""
        d = self.ctx.book.get(decision_id)
        if d is None:
            raise ValueError(_NO_DECISION.format(decision_id))
        snapshot = deepcopy(d)
        plan = decisions.approve(snapshot, option_id, by, role, reason, step=step)
        return plan | {'_snapshot':snapshot}

    def check_rejection(self, decision_id, role, step=None):
        """조치 후보를 반려할 수 있는 역할인가(decisions.may_reject). 고치지 않는다."""
        d = self.ctx.book.get(decision_id)
        if d is None:
            raise ValueError(_NO_DECISION.format(decision_id))
        if d['state'] in ('REJECTED', 'CLOSED_UNAPPROVED') or (d['state'] != 'PENDING_APPROVAL' and not d.get('approvals')):
            raise ValueError(f"이 판단은 {decisions.STATE_WORDS.get(d['state'], d['state'])}. 반려할 수 없습니다. 화면을 새로 고쳐 지금 상태를 보세요")
        if not decisions.may_reject(d, role, step):
            who = (step or {}).get('role_name') if d.get('approvals') else None
            raise PermissionError(f'이 반려는 {who} 이상의 역할이 합니다' if who else '이 판단의 조치를 승인할 수 있는 역할만 반려할 수 있습니다')

    def await_next(self, decision_id, step):
        """흐름이 다음 승인 단계를 열었다 — 누구 차례인지 판단에 적는다(decisions.await_next)."""
        d = self.ctx.book.get(decision_id)
        if d is not None and d.get('approvals'):
            decisions.await_next(d, step)
            self.ctx.persist()

    def ask_again(self, decision_id):
        """흐름이 새 판단 없이 같은 판단의 승인으로 돌아왔다(decisions.ask_again). 돌려줌 = 이제 승인받을 판단의 번호(거래를 이미 낸 판단이면 새 번호 —
        decisions.reissue)."""
        d = self.ctx.book.get(decision_id)
        if d is None:
            return decision_id
        with machine.STATE_LOCK:
            again = decisions.reissue(d, self.ctx.book)
            if again is not None:
                self.ctx.book[again['id']] = again
            changed = again is not None or decisions.ask_again(d)
        if changed:
            self.ctx.persist()
        return again['id'] if again is not None else decision_id

    def finalize(self, decision_id):
        """다음 승인을 거치지 않는 길로 갔다 — 앞 승인으로 승인이 끝난 것으로 적는다(decisions.finalize)."""
        d = self.ctx.book.get(decision_id)
        if d is not None and decisions.finalize(d):
            self.ctx.persist()

    def reject(self, decision_id, by, reason, role=None, step=None):
        """커밋된 반려를 판단 원문에 남긴다(REJECTED · 누가 · 어느 역할로 · 어느 단계에서 · 사유). 이미 반려로 남은 판단이면 그대로 둔다(재실행에 안전)."""
        d = self.ctx.book.get(decision_id)
        if d is None:
            raise ValueError(_NO_DECISION.format(decision_id))
        if d['state'] == 'REJECTED':
            return
        decisions.reject(d, by, reason, role=role, step=step)
        self.ctx.persist()                         # 저장이 사건 · 판단 그래프 반영을 깨운다

    def close_unapproved(self, decision_id, reason):
        """처리 건이 승인 없이 끝났으면 승인 대기 판단을 끝낸다(CLOSED_UNAPPROVED). 이미 끝난 판단(승인 · 거절 · 실행)은 그대로 — 재실행에 안전."""
        d = self.ctx.book.get(decision_id)
        if d is None:
            raise ValueError(_NO_DECISION.format(decision_id))
        if d['state'] != 'PENDING_APPROVAL':
            return
        decisions.close_unapproved(d, reason)
        self.ctx.persist()

    def preview(self, decision_id, option_id, parameters, scope):
        if self.ctx.reviews is None:
            raise ValueError('미리 보기를 저장하는 기능이 연결되지 않았습니다')
        return self.ctx.reviews().create(decision_id,option_id,parameters,scope)

    def prepare_review(self, decision_id, option_id, by, role, reason, review_id, scope, step=None):
        if self.ctx.reviews is None:
            raise ValueError('미리 보기를 저장하는 기능이 연결되지 않았습니다')
        snapshot = self.ctx.reviews().snapshot(review_id,decision_id,option_id,scope)
        plan = decisions.approve(snapshot,option_id,by,role,reason,step=step)
        return plan | {'_snapshot':snapshot}

    def validate(self, payload):
        snapshot = payload['plan']['_snapshot']
        inc_id = (snapshot.get('origin') or {}).get('incident')
        if inc_id != payload.get('incident') or snapshot.get('asset') != payload.get('asset'):
            raise ValueError('승인한 판단이 이 사건 · 설비의 판단이 아닙니다. 처리 건 화면을 새로 고친 뒤 다시 승인하세요')
        inc = self.ctx.incidents.get(inc_id)
        if inc is None or inc.asset != payload['asset']:
            raise ValueError(f'승인한 사건({inc_id})의 기록을 찾을 수 없습니다. 시스템 관리자에게 알리세요')
        # 첫 승인은 승인 대기인 사건만. 뒤의 승인은 앞 승인과 이 승인 사이에 흐름이 한 일(정비 요청 등록 …)이 있는 상태도 받는다
        if inc.state != 'AWAITING_APPROVAL' and not (len(snapshot.get('approvals') or []) > 1 and machine.approvable(inc)):
            raise ValueError(approval_refusal(inc.state, inc.reason))
        option = next(o for o in snapshot['options'] if o['id'] == payload['option'])
        if payload.get('commands'):
            machine._validate_actions(option, payload['commands'])
        require_reviewed_commands(option, payload.get('commands') or [])
        # 현재 조건 검사 연결(ctx.check_approval = main._check_current_approval)이 검사 · 감사 · 허용 판정(current_approval.require)을 한 번에 한다
        # 그 안을 승인할 자격은 안을 고른 첫 승인자의 역할로 본다(뒤의 승인 단계는 흐름이 맡긴 역할이라 안의 승인 역할과 다를 수 있다)
        args = (snapshot, payload['option'], snapshot['approvedRole']) + ((payload['consented_at'],) if payload.get('consented_at') else ())
        payload['current_check'] = self.ctx.check_approval(*args)

    def deliver(self, row):
        """커밋된 승인을 판단 장부에 남긴다(승인 원문 그대로 · 이 승인의 주인). 효과는 내지 않는다 — 정비 요청 · 발주 같은 업무 거래와 설비 명령은
        모두 흐름의 단계가 낸다(흐름에 그 동작을 내는 단계가 없으면 그 동작은 나가지 않고, 승인 화면과 결과 보고가 그 사실을 말한다 —
        instances.skipped_actions). 전에는 흐름에 발주 단계가 없으면 여기서 발주를 냈다(새7) — 흐름이 「실행하지 않음」으로 보고하는 동안
        발주는 이미 나가 있었다. 돌려줌 = 낸 거래(늘 빈 목록)."""
        payload = row['payload']
        self.validate(payload)
        snapshot = deepcopy(payload['plan']['_snapshot'])
        with machine.STATE_LOCK:   # A143: clear()+update() must not be captured half-way by a concurrent snapshot
            d = self.ctx.book.setdefault(row['decision_id'], {})
            # 장부에 이미 적힌 승인은 이 승인 원문의 앞 승인들과 같아야 한다 — 다르면 다른 승인이 먼저 전달된 것이다(같은 자리를 두 번 승인하지 않는다)
            known, mine = delivered_ids(d), delivered_ids(snapshot)
            if known not in (mine, mine[:-1]):
                raise ValueError('이 판단은 그 사이 다른 승인으로 처리됐습니다. 화면을 새로 고쳐 지금 상태를 보세요')
            # 앞 승인과 이 승인 사이에 낸 거래의 결과는 지킨다(승인 원문은 승인한 때의 사본이라 그 뒤의 결과를 모른다)
            executions = deepcopy(d.get('executions', []))
            d.clear()
            d.update(snapshot, process_approval_id=row['todo_id'], executions=executions)
            self.ctx.persist()
        return []
