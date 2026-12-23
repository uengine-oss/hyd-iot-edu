"""Read-only incident evidence and admission of rework before external effects.

Original cards and approval payloads remain evidence. The generation itself lives in
the PG rework receipt. Reopening the Incident (SQLite snapshot) happens inside the same
request before the PG commit (rework_runtime.request_rework): if the rest fails, PG rolls
back while the Incident stays reopened. The portal then re-sends the same request id
(instanceRework.js keeps the pending request); reopening is idempotent per request id
(machine.reopen), so the retry commits the generation without reopening twice.
"""
from copy import deepcopy

from . import effect_parts, engine, rework
from . import effect_compensation as effects_mod

#: 승인 경로(instances._commit_select)가 처리 건에 넣는 값 — 그쪽의 approved 와 같은 목록이어야 한다
RUNTIME_CONSENT = {'commands', 'chosen_option', 'approved_by', 'approved_by_name', 'approved_role', 'approved_role_name', *effect_parts.PURCHASE_VALUES}


def no_effects(evidence, approvals):
    """Absence requires the whole incident and every related decision ledger."""
    incident = evidence['incident']
    decisions = evidence['decisions']
    ledgers = evidence['enterprise_receipts']
    return (not any(incident.get(k) for k in ('cmdId', 'actions', 'ack', 'workOrder', 'workOrderRequest'))
            and set(ledgers) == {d['id'] for d in decisions}
            and all(not d.get('executions') and ledgers[d['id']] == [] for d in decisions)
            and all(a.get('results') == [] for a in approvals))


def unissued_commands(defn, inst, work, approvals, evidence):
    """Only the durable-intent Incident command handler can prove no send.

    PENDING is a stopped claim, not an in-flight SUBMITTED service. The handler
    persists cmdId/actions before publishing. Unknown handlers remain blocked.
    Caller holds the owning transition lock while checking and committing.
    """
    if not no_effects(evidence, approvals):
        return set()
    v = engine.variables(inst)
    inc = evidence['incident']
    if inc.get('id') != v.get('incident') or inc.get('asset') != v.get('asset'):
        return set()
    decisions = {d['id']: d for d in evidence['decisions']}
    rows = {w['id']: w for w in work}
    # 한 판단에 두 사람이 차례로 승인했으면 마지막 승인이 명령을 낸 승인이다(처리 건의 승인 값도 그 승인의 것)
    # 흐름이 다시 판단으로 돌아온 처리 건이면 앞 판단의 승인은 이미 이력이라 보지 않는다
    current = [a for a in approvals if a['status'] != 'DISCARDED' and a['decision_id'] == v.get('decision_id')]
    if not current or any(a['status'] != 'DELIVERED' for a in current):
        return set()
    a = current[-1]; p = a['payload']; selection = rows.get(a['todo_id'])
    d = decisions.get(a['decision_id'])
    generation = int(inst.get('rework_generation') or 0)
    if (a['status'] != 'DELIVERED' or not selection or not d
            or a.get('tenant_id') != inst.get('tenant_id') or a.get('proc_inst_id') != inst['proc_inst_id']
            or selection['status'] != 'DONE' or int(selection.get('generation') or 0) != generation
            or d.get('process_approval_id') != a['todo_id'] or d.get('state') != 'APPROVED'
            or d.get('chosen') != p.get('option') or a['decision_id'] != v.get('decision_id')
            or p.get('incident') != inc['id'] or p.get('asset') != inc['asset']
            or not p.get('commands') or p['commands'] != v.get('commands')
            or p.get('by') != v.get('approved_by') or p.get('by_name') != v.get('approved_by_name')
            or p.get('role') != v.get('approved_role')):
        return set()
    option = deepcopy(p['plan']['option']); option['kind'] = 'control'
    if v.get('chosen_option') != option:
        return set()
    return {w['id'] for w in work
            if w['status'] == 'PENDING' and not w.get('consumer') and not w.get('output')
            and not effects_mod.commanded(w.get('log'))
            and w.get('tenant_id') == inst.get('tenant_id') and w.get('proc_inst_id') == inst['proc_inst_id']
            and w.get('version') == inst['proc_def_version'] and int(w.get('generation') or 0) == generation
            and defn.activities.get(w['activity_id'], {}).get('type') in engine.SERVICE_TYPES
            and defn.activities[w['activity_id']].get('tool') == 'incident:command'
            and selection['activity_id'] in rework.ancestors(defn, w['activity_id'])}


def collect(ctx, inst):
    values = engine.variables(inst)
    inc = ctx.incidents.get(values.get('incident'))
    if inc is None or inc.asset != values.get('asset'):
        raise ValueError('이 처리 건의 사건 기록을 찾을 수 없습니다')
    if ctx.approval_receipts is None:
        raise ValueError('업무 시스템 기록을 읽는 기능이 연결되지 않았습니다')
    decisions = sorted((deepcopy(d) for d in list(ctx.book.values())
                        if (d.get('origin') or {}).get('incident') == inc.id), key=lambda d: d['id'])
    ledgers = {}
    for decision in decisions:
        if decision.get('asset') != inc.asset:
            raise ValueError('사건과 판단의 설비가 다릅니다')
        receipts = ctx.approval_receipts(decision['id'])
        if not isinstance(receipts, list) or any(not isinstance(r, dict) or r.get('decision') != decision['id'] for r in receipts):
            raise ValueError('업무 시스템 기록의 응답을 읽을 수 없습니다')
        ledgers[decision['id']] = deepcopy(receipts)
    # Full snapshots include commands, acknowledgements, recovery, guide and
    # source identity. Do not reduce absence of effects to cmdId alone.
    return {'incident': dict(deepcopy(inc.to_dict()), recovery=deepcopy(inc.recovery), supported=inc.supported), 'decisions': decisions,
            'enterprise_receipts': ledgers,
            'scope': 'owning Incident and all its decision ledgers; no external effect reversed'}


def admit(proposal, defn, inst, work, approvals, evidence, receipts=()):
    """Enrich the structural plan; never remove an unrelated blocker.

    Effects (A072): every external effect of the case must be compensated (exact inverse receipt in the enterprise ledger)
    or acknowledged (review receipt). Then the Incident may be reopened for the new generation; the old command stays
    in its history. Nothing here reverses a PLC command."""
    proposal = deepcopy(proposal)
    blockers = proposal['blockers']
    def block(code, **detail): blockers.append(rework.blocker(code, **detail))
    values = engine.variables(inst)
    incident = evidence['incident']
    decisions = {d['id']: d for d in evidence['decisions']}
    if incident.get('id') != values.get('incident') or incident.get('asset') != values.get('asset'):
        raise ValueError('확인한 조치가 이 처리 건의 사건 것이 아닙니다')
    effects = effects_mod.inventory(evidence)
    outcome = effects_mod.resolution(effects, list(receipts))
    settled = not outcome['pending']
    # 다시 판단할 것이 없는 사건 = 이 흐름이 받지 않는 경보의 사건(현장 검토)이거나 이미 해제된 사건. 시계열 회복 기준이 없는 경보(업무 경보 · 사람 입력 ·
    # 내 시스템 경보 — 회복은 원천의 해제)는 살아 있는 사건이다: 전에는 기준이 없다는 것만으로 「이미 해제됐거나 끝났다」고 막았다
    if not incident.get('supported') or incident.get('cleared'):
        block('incident_not_active_for_rework')          # a cleared alert ends its own path; nothing to re-decide
    elif incident.get('state') == 'AWAITING_ACK':
        block('incident_command_in_flight')
    elif incident.get('state') not in effects_mod.REOPENABLE:
        block('incident_not_active_for_rework')
    elif incident.get('state') != 'AWAITING_APPROVAL' and settled:
        proposal['reopen_incident'] = True
    # 효과가 남은 동안은 효과 막힘 하나가 할 일(보상 · 확인)을 말한다 — 사건이 끝났다는 틀린 말을 덧붙이지 않는다
    if not settled:
        block(effects_mod.BLOCKER, effects=list(outcome['pending']))
    proposal['effects_resolution'] = {'effects': effects, **outcome}
    for did, decision in decisions.items():
        if (decision.get('chosen') or decision.get('state') not in {'PENDING_APPROVAL', 'REJECTED'}) and not any(
                a['decision_id'] == did for a in approvals):
            block('untracked_decision_consent', decision=did)
    if values.get('decision_id') and values['decision_id'] not in decisions:
        block('current_decision_original_missing')
    if not any('decision_id' in defn.activities.get(aid, {}).get('outputData', []) for aid in proposal['affected_nodes']):
        block('rework_requires_new_decision')
    affected = {w['id'] for w in proposal['affected_workitems']}
    unissued = unissued_commands(defn, inst, work, approvals, evidence) & affected
    retire = []
    for approval in approvals:
        if approval['decision_id'] not in decisions:
            block('approval_decision_original_missing', workitem=approval['todo_id'])
        if approval['status'] == 'DISCARDED':
            continue
        eligible = (approval['status'] in {'PENDING', 'FAILED'} or (approval['status'] == 'DELIVERED' and bool(unissued))
                    or (approval['status'] == 'DELIVERED' and settled))
        if not eligible or approval['todo_id'] not in affected or (approval.get('results') and not settled):
            block('approval_effects_require_review', workitem=approval['todo_id'])
        else:
            retire.append(approval['todo_id'])
    # Only runtime values proved by the same committed consent may be cleared.
    # Unknown runtime mutations keep their structural provenance blocker.
    owned = {}
    for approval in approvals:
        if approval['todo_id'] not in retire:
            continue
        p = approval['payload']; option = deepcopy(p['plan']['option'])
        from .instances import action_kind      # 지연 읽기 — instances 가 이 모듈을 읽는다. 조치 종류의 정본은 그 함수 하나다
        option['kind'] = action_kind(option)
        owned.update(commands=p['commands'], chosen_option=option, approved_by=p['by'], approved_by_name=p['by_name'], approved_role=p['role'],
                     approved_role_name=p.get('role_name'))
        if p.get('purchase'):
            owned.update({k: p['purchase'][k] for k in effect_parts.PURCHASE_VALUES})
    clear = {k for k in RUNTIME_CONSENT if k in owned and values.get(k) == owned[k]
             and (inst.get('variable_sources') or {}).get(k, {}).get('kind') == 'runtime'}
    # Started services whose external effect the receipts settle (command → PLC ack, work order → ledger) clear with them;
    # an unexplained service log keeps its review blocker.
    affected_services = effects_mod.explained_services(defn, work, affected, effects, outcome) if settled else set()
    blockers[:] = [b for b in blockers
                   if b['code'] != 'incident_rework_effect_contract_pending'
                   and not (b['code'] == 'approval_requires_review' and b.get('workitem') in retire)
                   and not (b['code'] == 'service_effects_require_review' and (b.get('workitem') in unissued or b.get('workitem') in affected_services))
                   and not (b['code'] == 'variable_provenance_requires_review' and b.get('variable') in clear)]
    for key in clear:
        proposal['candidate_variables'].pop(key, None)
        proposal['candidate_sources'].pop(key, None)
    proposal['invalidated_variables'] = sorted(set(proposal['invalidated_variables']) | clear)
    proposal['retire_approvals'] = retire
    proposal['unissued_commands'] = sorted(unissued)
    proposal['unissued_command_evidence'] = [deepcopy(w) for w in work if w['id'] in unissued]
    proposal['started_services'] = [wid for wid in proposal['started_services'] if wid not in unissued]
    proposal['retired_decisions'] = sorted(decisions)
    proposal['effects'] = deepcopy(evidence)
    proposal['snapshot_token'] = rework.fingerprint({'local': proposal['snapshot_token'], 'effects': evidence})
    proposal['execution_available'] = not blockers and bool(proposal['request_roles'])
    proposal['scope'] = ('되돌릴 수 있는 업무 거래는 되돌리고, 되돌릴 수 없는 거래와 설비 명령은 사람이 확인한 뒤에만 새 판단을 시작합니다. '
                         '설비에 반대 명령을 보내지는 않습니다.')
    return proposal
