"""Approval delivery belongs to the instance, and never advances on failure.

The owning instance transaction serializes concurrent dispatchers. A process
crash rolls back the delivery marker, so external operations must be idempotent
under the saved decision/skill key. PLC commands are reached only afterwards.
"""
from copy import deepcopy
import logging
import re

from . import decisions, engine, inbox, rework_effects

log = logging.getLogger(__name__)
#: 전달 바깥(트랜잭션 · 저장소)에서 같은 승인이 연달아 이만큼 실패하면 FAILED 로 멈춘다 — 2초마다 끝없이 다시 보내지 않고 화면에 실패를 보인다
DELIVERY_STOP_AFTER = 3
ALREADY_OUT = '이 처리 건에서 이미 나간 조치가 있습니다. 「이전 조치의 영향」에서 먼저 되돌리거나 확인하세요'


def _why(error) -> str:
    """승인을 처리하지 못한 까닭 — 사람이 읽는 글만. 예외의 이름과 원문은 기록 칸(raw_error)에만 남긴다."""
    text = str(error).strip()[:500]
    return text if re.search('[가-힣]', text) else '승인을 처리하다 내부 오류가 났습니다'


def _raw(error) -> str:
    return f'{type(error).__name__}: {str(error)[:500]}'


class ApprovalDelivery:
    def _discard_owner(self, wid, by, role):
        """승인 폐기(미리보기 · 실행)와 다시 수행의 승인 물리기를 요청한 사람 확인. 요청자는 등록된 사람 사용자이고 내세운 역할의 구성원이어야
        한다(inbox.check_actor — 아니면 PermissionError). 그 역할이 그 승인을 할 수 있는 역할인지는 decisions.require_same_authority 가 본다."""
        wi = self.repo.get_workitem(wid)
        if not wi or wi.get('tenant_id') != self.tenant_id:
            raise KeyError('no such approval work item')
        row = self.repo.get_approval(wid, self.tenant_id)
        if not row:
            raise KeyError('no such approval')
        inbox.check_actor(self.repo, self.tenant_id, by, role)
        snapshot = row['payload']['plan'].get('_snapshot')
        if not snapshot:
            raise PermissionError('승인한 때의 판단 기록이 없어 누가 이 승인을 거둘 수 있는지 확인할 수 없습니다')
        decisions.require_same_authority(snapshot, by, role, row['payload'].get('step'))
        return wi, row

    def _same_consent(self, row) -> list[dict]:
        """이 승인과 같은 판단에 차례로 한 승인들(지금 것 포함, 먼저 한 것부터). 폐기는 함께 한다 — 뒤의 승인만 거두고 앞의 승인을 남기면 실행하지 않은
        승인이 살아 있는 것처럼 남는다."""
        return [a for a in self.repo.list_approvals(row['proc_inst_id'], self.tenant_id)
                if a['decision_id'] == row['decision_id'] and a['status'] != 'DISCARDED']

    def _discard_evidence(self, wi, row):
        inst = self.repo.get_instance(wi['proc_inst_id'])
        eligible = (row['status'] == 'FAILED' and wi['status'] == 'SUBMITTED') or (row['status'] == 'DELIVERED' and wi['status'] == 'DONE')
        if (not eligible
                or inst['status'] != 'RUNNING' or inst.get('is_deleted')):
            raise ValueError('진행 중인 처리 건에서, 처리하지 못했거나 아직 실행하지 않은 승인만 폐기할 수 있습니다')
        together = {a['todo_id'] for a in self._same_consent(row)}
        if any(a['todo_id'] not in together and a['status'] != 'DISCARDED'
               for a in self.repo.list_approvals(wi['proc_inst_id'], self.tenant_id)):
            raise ValueError('이 처리 건에 앞 판단의 다른 승인이 있습니다. 「이전 조치의 영향」을 먼저 확인하세요')
        defn = self.definition_for(inst)
        work = self.repo.list_workitems(proc_inst_id=wi['proc_inst_id'], limit=None)
        if self.hooks.rework_effects is None:
            raise ValueError('이미 나간 조치를 확인하는 기능이 연결되지 않았습니다')
        approvals = self.repo.list_approvals(wi['proc_inst_id'], self.tenant_id)
        case = self.hooks.rework_effects(deepcopy(inst))
        if not rework_effects.no_effects(case, approvals):
            raise ValueError(ALREADY_OUT)
        unissued = rework_effects.unissued_commands(defn, inst, work, approvals, case)
        if row['status'] == 'DELIVERED' and not unissued:
            raise ValueError('이 승인으로 보내려다 보류한 설비 명령을 찾을 수 없어 폐기할 수 없습니다')
        for item in work:
            if item['id'] in unissued:
                continue
            activity = defn.activities.get(item['activity_id']) or {}
            if activity.get('type') in engine.SERVICE_TYPES and item['status'] not in {'TODO', 'CANCELLED'}:
                raise ValueError(ALREADY_OUT)
            if (item['id'] != wi['id'] and item['activity_id'] not in defn.events
                    and item['status'] in engine.LIVE_STATUSES):
                raise ValueError('다른 단계가 아직 진행 중이라 처리 건을 끝낼 수 없습니다')
        if self.hooks.approval_effects is None:
            raise ValueError('이미 나간 조치를 확인하는 기능이 연결되지 않았습니다')
        effects = self.hooks.approval_effects(deepcopy(row))
        effects['case'] = case
        effects['unissued_commands'] = sorted(unissued)
        incident = effects['incident']
        if incident['state'] not in {'RESOLVED_WITHOUT_ACTION', 'REJECTED_BY_OPERATOR', 'ESCALATED'}:
            raise ValueError('사건이 아직 열려 있습니다. 승인을 폐기하는 대신 판단 단계부터 다시 수행하세요')
        if (incident.get('cmdId') or incident.get('workOrder') or incident.get('workOrderRequest')
                or effects['enterprise_receipts'] or effects['local_executions'] or effects['delivery_results']):
            raise ValueError(ALREADY_OUT)
        return inst, work, effects

    def preview_approval_discard(self, wid, by, role):
        wi, _ = self._discard_owner(wid, by, role)
        with self._transition(wi['proc_inst_id']):
            wi, row = self._discard_owner(wid, by, role)
            inst, work, effects = self._discard_evidence(wi, row)
            return {'can_discard': True, 'approval': wid, 'instance': inst['proc_inst_id'],
                    **effects, 'cancel_workitems': [w['id'] for w in work if w['status'] not in engine.TERMINAL_STATUSES],
                    'outcome': f"승인 기록은 남기고 이 처리 건을 「{engine.TECHNICAL_ENDS[engine.APPROVAL_DISCARD_END_EVENT]}」으로 끝냅니다. "
                               '이미 끝난 사건과 업무 시스템 기록은 바꾸지 않습니다'}

    def discard_approval(self, wid, by, role, reason, request_id, now=None):
        if not isinstance(reason, str) or not reason.strip() or not isinstance(request_id, str) or not request_id.strip():
            raise ValueError('폐기하는 까닭을 적으세요')
        now = self._now(now)
        wi, _ = self._discard_owner(wid, by, role)
        with self._transition(wi['proc_inst_id']):
            wi, row = self._discard_owner(wid, by, role)
            if row['status'] == 'DISCARDED':
                prior = row['history'][-1]
                if all(prior.get(k) == v for k, v in dict(request_id=request_id, by=by, role=role, reason=reason).items()):
                    return row
                raise ValueError('이 승인은 이미 폐기됐습니다. 화면을 새로 고쳐 지금 상태를 보세요')
            inst, work, effects = self._discard_evidence(wi, row)
            record = {'status': 'DISCARDED', 'previous_status': row['status'], 't': engine.now_iso(now), 'request_id': request_id,
                      'by': by, 'role': role, 'reason': reason, 'effects': effects}
            for each in self._same_consent(row):
                target = row if each['todo_id'] == row['todo_id'] else each
                target['history'].append(dict(record, previous_status=target['status']))
                target['status'] = 'DISCARDED'
                self.repo.update_approval(target)
            # 전달 못 한 승인 행 · 보내지 않은 명령 행(PENDING)까지 남은 일을 모두 취소하고, 처리 건은 엔진의 끝 함수 하나로 닫는다
            for item in work:
                if item['status'] not in engine.TERMINAL_STATUSES:
                    item.update(status='CANCELLED', consumer=None, end_date=engine.now_iso(now),
                                log=(item.get('log') or '') + f'approval discarded: {request_id}; ')
                    self.repo.update_workitem(item)
            engine.finish(self.definition_for(inst), inst, work, engine.APPROVAL_DISCARD_END_EVENT, now, reason='담당자가 승인을 폐기함')
            self.repo.update_instance(inst)
            self.repo.record_events([{'job_id': 'APPROVAL_DISCARDED', 'todo_id': wid, 'proc_inst_id': wi['proc_inst_id'],
                'crew_type': 'human', 'event_type': 'task_working', 'data': {'name': '승인 폐기 · 처리 건 끝냄', **record}}])
            self._after_commit(self._project, inst)
        return self.repo.get_approval(wid, self.tenant_id)

    def reconcile_approvals(self, now=None):
        """대기 중 승인을 전달한다. 전달 바깥(트랜잭션 · 저장소)이 실패하면 그 처리 건 트랜잭션은 되돌아가 승인은 대기로 남는다 — 같은 승인이
        DELIVERY_STOP_AFTER 번 연달아 그러면 따로 FAILED 로 기록해 멈춘다(실패 사유를 승인 기록 · 처리 건 기록에 남기고, 사람이 [다시 전달]한다)."""
        count, after = 0, None
        failures = self.__dict__.setdefault('_delivery_failures', {})
        while True:
            rows = self.repo.pending_approvals(self.tenant_id, after_id=after)
            if not rows:
                return count
            for row in rows:
                wid = row['todo_id']
                try:
                    self.deliver_approval(wid, now=now)
                    failures.pop(wid, None)
                    count += 1
                except Exception as error:  # noqa: BLE001 — 다른 승인 · 단계는 계속 돈다. 실패는 로그와(멈출 때) 승인 기록에 남긴다
                    log.exception('approval reconciliation failed for %s', wid)
                    failures[wid] = failures.get(wid, 0) + 1
                    if failures[wid] >= DELIVERY_STOP_AFTER:
                        self._stop_delivery(wid, error, failures.pop(wid), now)
            after = rows[-1]['todo_id']

    def _stop_delivery(self, wid, error, attempts, now=None):
        """전달 바깥 실패가 이어진 승인을 FAILED(kind transient)로 — 새 트랜잭션에서. 이것도 실패하면 로그에 남고 다음 폴링이 다시 센다."""
        now = self._now(now)
        text = _why(error)
        try:
            wi = self.repo.get_workitem(wid)
            with self._transition(wi['proc_inst_id']):
                row = self.repo.get_approval(wid, self.tenant_id)
                if not row or row['status'] != 'PENDING':
                    return
                row.update(status='FAILED', error=f'승인을 {attempts}번 처리하지 못해 멈췄습니다. {text}')
                row['history'].append({'status': 'FAILED', 't': engine.now_iso(now), 'error': row['error'], 'kind': 'transient', 'raw_error': _raw(error)})
                self.repo.update_approval(row)
                self.repo.record_events([{'job_id': 'APPROVAL_DELIVERY', 'todo_id': wid, 'proc_inst_id': wi['proc_inst_id'], 'crew_type': 'human',
                                          'event_type': 'error', 'data': {'name': '승인 처리 실패', 'approval': wid, 'error': row['error'], 'friendly': row['error'],
                                                                          'raw_error': _raw(error), 'attempt': row['attempts']}}])
        except Exception:  # noqa: BLE001 — 저장소가 계속 실패하는 중이다. 로그에 남기고 다음 폴링이 다시 센다
            log.exception('could not record the stopped delivery of %s', wid)

    def deliver_approval(self, wid, now=None):
        """승인 하나를 전달한다(현재 조건 검사 → 판단 장부에 승인 원문 → DELIVERED). 전달은 효과를 내지 않는다 — 업무 거래 · 설비 명령은 흐름의 단계가
        낸다(approval_hooks.DecisionDelivery.deliver). #17: 전달은 그것만으로 커밋한다 — 뒤따르는 흐름 진행(_advance_delivered)이
        실패해도 전달을 되돌려 같은 승인을 2초마다 다시 보내지 않는다. 진행 실패는 엔진의 보통 실패 길(_fail: 기록 · 재시도 · 멈춤)로 간다."""
        now = self._now(now)
        wi = self.repo.get_workitem(wid)
        if not wi or wi.get('tenant_id') != self.tenant_id:
            raise KeyError('no such approval work item')
        with self._transition(wi['proc_inst_id']):
            row = self.repo.get_approval(wid, self.tenant_id)
            wi = self.repo.get_workitem(wid)
            inst = self.repo.get_instance(wi['proc_inst_id'])
            if not row or row['status'] != 'PENDING':
                return
            if inst['status'] != 'RUNNING' or inst.get('is_deleted') or wi['status'] != 'SUBMITTED':
                return
            row['attempts'] += 1
            try:
                # The hook applies only the committed snapshot. It sends no PLC command and no business transaction.
                results = self.hooks.deliver_approval(deepcopy(row))
            except Exception as error:
                from .current_approval import ApprovalReviewRequired
                kind = 'review_required' if isinstance(error, ApprovalReviewRequired) else 'transient'
                row.update(status='FAILED', error=_why(error))
                entry = {'status':'FAILED', 't':engine.now_iso(now), 'error':row['error'], 'kind':kind, 'raw_error':_raw(error)}
                if kind == 'review_required':   # agent 가 「새 미리 보기로 다시 검토하면 풀린다」고 판정했는가(문장 글자가 아니라 칸 — G4-16)
                    entry['needs_new_preview'] = bool(error.report.get('needs_new_preview'))
                row['history'].append(entry)
                self.repo.update_approval(row)
                self.repo.record_events([{'job_id':'APPROVAL_DELIVERY', 'todo_id':wid,
                    'proc_inst_id':wi['proc_inst_id'], 'crew_type':'human', 'event_type':'error',
                    'data':{'name':'승인 처리 실패', 'approval':wid, 'error':row['error'], 'friendly':row['error'], 'raw_error':_raw(error), 'attempt':row['attempts']}}])
                return
            row.update(status='DELIVERED', error=None, results=results)
            row['history'].append({'status':'DELIVERED', 't':engine.now_iso(now)})
            self.repo.update_approval(row)
            self.repo.record_events([{'job_id':'APPROVAL_DELIVERY', 'todo_id':wid,
                'proc_inst_id':wi['proc_inst_id'], 'crew_type':'human', 'event_type':'task_working',
                'data':{'name':'승인 처리 완료', 'approval':wid, 'results':results, 'attempt':row['attempts']}}])
            # 승인 대기 표식을 풀어 엔진이 집을 수 있는 보통 SUBMITTED 행으로 — 커밋 뒤 바로 진행하고, 그 사이 끊겨도 폴링이 집는다
            wi['consumer'] = None
            self.repo.update_workitem(wi)
            self._after_commit(self._advance_delivered, wid, now)
            v = engine.variables(inst)
            self._after_commit(self.hooks.audit, v.get('asset', '-'), row['payload']['by'],
                'DECISION_APPROVED', {'decision':row['decision_id'], 'option':row['payload']['option'],
                 'role':row['payload']['role'], 'approval':wid, 'via':'durable instance approval'},
                incident=v.get('incident'))

    def _advance_delivered(self, wid, now=None):
        """전달된 승인 행을 흐름으로 진행한다. 실패하면 승인 전달은 그대로 두고 그 행만 엔진 실패로 기록한다(재시도 → 3번이면 멈춤)."""
        wi = self.repo.get_workitem(wid)
        if not wi or wi['status'] != 'SUBMITTED' or wi.get('consumer') is not None:
            return                                        # 폴링이 먼저 집었거나 이미 진행됐다
        try:
            self.process_workitem(wi, now=now)
        except Exception as error:  # noqa: BLE001 — 엔진의 보통 실패 길
            self._fail(wi, error, now)

    def retry_approval(self, wid, by, role, now=None):
        """전달에 실패한 승인을 사람이 다시 전달한다. 요청자는 등록된 사람 사용자이고 내세운 역할의 구성원이어야 한다(inbox.check_actor —
        아니면 PermissionError). 승인 기록의 「누가 다시 전달했나」에 그 사람 id 와 역할이 남는다."""
        now = self._now(now)
        wi = self.repo.get_workitem(wid)
        if not wi or wi.get('tenant_id') != self.tenant_id:
            raise KeyError('no such approval work item')
        inbox.check_actor(self.repo, self.tenant_id, by, role)
        with self._transition(wi['proc_inst_id']):
            row = self.repo.get_approval(wid, self.tenant_id)
            inst = self.repo.get_instance(wi['proc_inst_id'])
            wi = self.repo.get_workitem(wid)
            if not row or row['status'] != 'FAILED':
                raise ValueError('처리하지 못한 승인만 다시 처리할 수 있습니다')
            if (row.get('history') or [{}])[-1].get('kind') == 'review_required':
                raise ValueError('승인한 뒤 조건이 바뀌어 같은 승인을 다시 쓸 수 없습니다. 판단 단계부터 다시 수행해 새 판단으로 승인하세요')
            if inst['status'] != 'RUNNING' or inst.get('is_deleted') or wi['status'] != 'SUBMITTED':
                raise ValueError('이 처리 건은 이미 끝났거나 다음으로 넘어가 승인을 다시 처리할 수 없습니다')
            snapshot = row['payload']['plan'].get('_snapshot')
            if snapshot:
                decisions.require_same_authority(snapshot, by, role, row['payload'].get('step'))
            row.update(status='PENDING', error=None)
            row['history'].append({'status':'PENDING', 't':engine.now_iso(now), 'by':by, 'role':role, 'reason':'manual retry'})
            self.repo.update_approval(row)
            self._after_commit(self.deliver_approval, wid, now)
        return self.repo.get_approval(wid, self.tenant_id)
