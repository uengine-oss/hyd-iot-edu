"""Durable new-generation requests, serialized with claims/submissions/timers."""
from copy import deepcopy
import uuid

from . import engine, rework


class ReworkRuntime:
    def _rework_proposal(self, inst, workitem_id):
        from . import rework_effects
        defn = self.definition_for(inst)
        work = self.repo.list_workitems(proc_inst_id=inst['proc_inst_id'], limit=None)
        approvals = self.repo.list_approvals(inst['proc_inst_id'], self.tenant_id)
        proposal = rework.plan(defn, inst, work, workitem_id, approvals)
        # A generation cancels future TODO services too. Its administrative log
        # is not execution evidence. Exempt only an exact cancellation proven by
        # the immutable receipt and original TODO status, never arbitrary logs.
        never_started = set()
        by_id = {w['id']: w for w in work}
        for receipt in self.repo.list_reworks(self.tenant_id, inst['proc_inst_id']):
            result = receipt['result']
            for prior in result['plan']['affected_workitems']:
                row = by_id.get(prior['id'])
                if (prior['status'] == 'TODO' and prior['id'] in result['cancelled'] and row
                        and row['status'] == 'CANCELLED' and not row.get('output')
                        and row.get('log') == f"rework superseded: {receipt['request_id']}; "):
                    never_started.add(prior['id'])
        # 「승인 뒤 MCP 호출」이 쓰기 요청을 서버에 한 번도 보내지 못하고 멈춘 단계(등록 없는 서버 · 꺼진 서버 · 없는 도구 · 맞지 않는 입력)는
        # 바깥에 낸 일이 없다 — 「이미 실행된 시스템 단계」로 막지 않는다(원인을 고친 뒤 그 단계부터 다시 수행할 수 있어야 한다).
        # 보낸 적이 있는 단계는 그대로 막힌다(썼는지 사람이 확인해야 한다).
        from . import effect_parts
        never_started |= {w['id'] for w in work if w['status'] == 'PENDING' and not w.get('output')
                          and self._tool_of(w) == effect_parts.MCP_TOOL and self._nothing_sent(w)}
        proposal['started_services'] = [wid for wid in proposal['started_services'] if wid not in never_started]
        proposal['blockers'] = [b for b in proposal['blockers']
            if not (b['code'] == 'service_effects_require_review' and b.get('workitem') in never_started)]
        proposal['execution_available'] = not proposal['blockers'] and bool(proposal['request_roles'])
        if engine.variables(inst).get('incident') and self.hooks.rework_effects is not None:
            evidence = self.hooks.rework_effects(deepcopy(inst))
            # Previously reviewed, unissued commands may have administrative
            # cancellation logs. Admit only exact rows from immutable receipts,
            # and only while the entire case still has no external effects.
            if rework_effects.no_effects(evidence, approvals):
                for receipt in self.repo.list_reworks(self.tenant_id, inst['proc_inst_id']):
                    result = receipt['result']
                    for prior in result['plan'].get('unissued_command_evidence', []):
                        row = by_id.get(prior['id'])
                        if (row and prior['id'] in result['cancelled'] and prior['status'] == 'PENDING'
                                and row['status'] == 'CANCELLED' and not row.get('output')
                                and row.get('log') == (prior.get('log') or '') + f"rework superseded: {receipt['request_id']}; "):
                            never_started.add(prior['id'])
                proposal['started_services'] = [wid for wid in proposal['started_services'] if wid not in never_started]
                proposal['blockers'] = [b for b in proposal['blockers']
                    if not (b['code'] == 'service_effects_require_review' and b.get('workitem') in never_started)]
            receipts = self.repo.list_effect_receipts(self.tenant_id, inst['proc_inst_id'])
            proposal = rework_effects.admit(proposal, defn, inst, work, approvals, evidence, receipts)
        return proposal

    def request_rework(self, proc_inst_id, workitem_id, request_id, snapshot_token, by, role, reason, now=None):
        try:
            request_id = str(uuid.UUID(request_id))
        except (ValueError, TypeError, AttributeError):
            raise ValueError('다시 수행 요청 번호가 올바르지 않습니다. 화면을 새로 고친 뒤 다시 하세요')
        if not all(isinstance(v, str) and v.strip() for v in (snapshot_token, by, role, reason)):
            raise ValueError('담당 역할과 다시 수행하는 까닭을 적으세요')
        request = dict(workitem_id=workitem_id, snapshot_token=snapshot_token, by=by, role=role, reason=reason)
        with self._transition(proc_inst_id):
            inst = self.repo.get_instance(proc_inst_id)
            defn = self.definition_for(inst)
            human_roles = {defn.role_endpoint(a.get('role')) for a in defn.activities.values() if engine.is_human(a)}
            if role not in human_roles:
                raise PermissionError('이 흐름의 사람 단계를 맡은 역할만 다시 수행을 요청할 수 있습니다')
            from . import inbox
            inbox.check_actor(self.repo, self.tenant_id, by, role)     # 등록된 사람 사용자이고 그 역할의 구성원(영수증의 「누가」)
            prior = self.repo.get_rework(self.tenant_id, proc_inst_id, request_id)
            if prior:
                if prior['request'] != request:
                    raise ValueError('이미 보낸 다시 수행 요청과 내용이 다릅니다. 화면을 새로 고친 뒤 다시 요청하세요')
                return deepcopy(prior['result'])
            work = self.repo.list_workitems(proc_inst_id=proc_inst_id, limit=None)
            proposal = self._rework_proposal(inst, workitem_id)
            if proposal['snapshot_token'] != snapshot_token:
                raise ValueError('미리 본 뒤 처리 건이 바뀌었습니다. [영향 보기]를 다시 누르세요')
            if not proposal['execution_available']:
                raise ValueError(rework.blocked_message(proposal['blockers']))
            for wid in proposal.get('retire_approvals', []):
                _, approval = self._discard_owner(wid, by, role)
                previous_status = approval['status']
                approval['status'] = 'DISCARDED'
                approval['history'].append({'status': 'DISCARDED', 't': engine.now_iso(now),
                    'previous_status': previous_status,
                    'request_id': request_id, 'by': by, 'role': role, 'reason': reason,
                    'via': 'rework', 'effects': deepcopy(proposal['effects'])})
                self.repo.update_approval(approval)
            if proposal.get('reopen_incident'):
                if self.hooks.reopen_incident is None:
                    raise ValueError('사건을 다시 여는 기능이 연결되지 않아 다시 수행할 수 없습니다')
                self.hooks.reopen_incident(engine.variables(inst)['incident'], request_id, by, role, reason,
                                           deepcopy(proposal.get('effects_resolution') or {}))
            adv = rework.new_generation(defn, inst, work, proposal, request_id, now, self.time_scale)
            inbox.apply_advance(self, inst, adv)
            for row in adv.updated:
                self.repo.update_workitem(row)
            self.repo.insert_workitems(adv.created)
            self.repo.update_instance(inst)
            result = {'request_id': request_id, 'instance': proc_inst_id, 'generation': inst['rework_generation'],
                      'start_workitem': next(w['id'] for w in adv.created if w.get('supersedes_id') == workitem_id), 'created': deepcopy(adv.created),
                      'cancelled': [w['id'] for w in adv.updated], 'plan': proposal,
                      'by': by, 'role': role, 'reason': reason, 'at': engine.now_iso(now)}
            self.repo.insert_rework({'tenant_id': self.tenant_id, 'proc_inst_id': proc_inst_id, 'request_id': request_id,
                                    'generation': inst['rework_generation'], 'request': request, 'result': result})
            self.repo.record_events([{'job_id': 'PROCESS_REWORK', 'todo_id': result['start_workitem'],
                'proc_inst_id': proc_inst_id, 'crew_type': 'human', 'event_type': 'task_working',
                'data': {'name': '다시 수행 시작', 'request_id': request_id, 'generation': inst['rework_generation'],
                         'by': by, 'role': role, 'reason': reason, 'previous': workitem_id}}])
            self._after_commit(self._project, inst)
            for row in adv.reached:
                if row['status'] == 'SUBMITTED' and row.get('agent_orch') == engine.PROCESS_ORCH:
                    self._after_commit(self._run_service, inst, row, now)
        # 첫 응답도 저장된 영수증 그대로 — 같은 요청 id 로 다시 보낸 응답(prior['result'])과 같다
        return self.repo.get_rework(self.tenant_id, proc_inst_id, request_id)['result']
