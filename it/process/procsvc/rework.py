"""Rework planning from a pinned definition and durable producer evidence.

Control/data/boundary dependencies are conservative: all possible affected branches
are included. This plan does not authorize execution or undo external effects.
"""
from copy import deepcopy
import ast
import hashlib
import json

from . import engine

#: 다시 수행을 막는 사유 하나 = 코드 + 학생이 읽는 문장(무엇이 · 왜 · 다음에 무엇을). 막힘을 만드는 곳(이 파일 · dependency_schedule ·
#: rework_effects)은 모두 blocker() 로 만든다 — 표에 없는 코드는 그 자리에서 KeyError 로 실패한다(화면이 뜻 없는 문장으로 메우지 않는다).
#: 화면(instanceRework.js)은 text 를 그대로 보인다.
BLOCKER_TEXT = {
    'instance_not_running': '처리 건이 이미 끝났습니다. 끝난 처리 건은 다시 수행하지 않습니다.',
    'initial_inputs_unavailable': '처리 건을 시작할 때의 값이 남아 있지 않아 다시 수행할 수 없습니다. 새 처리 건으로 다시 시작하세요.',
    'ambiguous_workitem_order': '같은 단계의 기록이 둘 이상이라 어느 것부터 다시 할지 정할 수 없습니다. 시스템 관리자에게 이 처리 건을 보여 주세요.',
    'start_workitem_superseded': '이 단계는 이미 다시 수행했습니다. 목록에서 그 단계의 가장 최근 차수를 고르세요.',
    'start_workitem_not_reached': '이 단계는 아직 시작되지 않았습니다. 이미 시작된 단계를 고르세요.',
    'ambiguous_previous_producer': '이 값을 만든 앞 단계가 둘 이상이라 어느 결과를 쓸지 정할 수 없습니다. 더 앞 단계부터 다시 수행하세요.',
    'variable_provenance_requires_review': '어느 단계가 만든 값인지 기록이 맞지 않는 값이 있습니다. 그 값을 만든 단계부터 다시 수행하세요.',
    'approval_requires_review': '이미 받은 승인이 남아 있어 그대로 다시 수행할 수 없습니다. 처리하지 못한 승인이면 먼저 폐기하세요.',
    'service_effects_require_review': '시스템이 이미 설비나 업무 시스템에 낸 조치가 있습니다. 「이전 조치의 영향」에서 먼저 되돌리거나 확인하세요.',
    'incident_rework_effect_contract_pending': '이미 나간 조치를 확인하는 기능이 연결되지 않아 다시 수행할 수 없습니다. 시스템 관리자에게 알리세요.',
    'condition_replay_requires_arrival': '갈림길을 다시 정할 앞 단계가 지나간 기록이 없습니다. 그 갈림길 앞 단계부터 다시 수행하세요.',
    'ambiguous_dependency_producer': '필요한 값을 만드는 단계가 둘 이상이라 하나로 정할 수 없습니다. 그 값을 만드는 단계부터 다시 수행하세요.',
    'dependency_reference_requires_review': '다른 단계가 쓰는 결과가 바뀌었거나 없어졌습니다. 더 앞 단계부터 다시 수행하세요.',
    'dependency_control_arrival_unavailable': '앞 단계가 시작된 기록이 없어 다시 열 수 없습니다. 더 앞 단계부터 다시 수행하세요.',
    'rework_root_dependency_requires_review': '고른 단계가 받을 값을 다른 단계가 새로 만들어야 합니다. 그 값을 만드는 단계부터 다시 수행하세요.',
    'dependency_cycle_requires_review': '서로의 결과를 기다리는 단계들이 있어 다시 수행할 차례를 정할 수 없습니다. 시스템 관리자에게 흐름 그림을 보여 주세요.',
    'incident_not_active_for_rework': '경보가 이미 풀렸거나 사건이 끝나 다시 판단할 것이 없습니다. 새 경보가 나면 새 처리 건이 열립니다.',
    'incident_command_in_flight': '설비의 답을 기다리는 중입니다. 답이 온 뒤 [영향 보기]를 다시 누르세요.',
    'effects_require_compensation_or_review': '이미 나간 조치(설비 명령 · 정비 요청 · 발주)가 남아 있습니다. 「이전 조치의 영향」에서 되돌릴 수 있는 것은 되돌리고 '
                                              '나머지는 확인한 뒤 [영향 보기]를 다시 누르세요.',
    'untracked_decision_consent': '승인 기록과 맞지 않는 판단이 있습니다. 시스템 관리자에게 이 처리 건을 보여 주세요.',
    'current_decision_original_missing': '지금 판단의 기록을 찾을 수 없어 다시 수행할 수 없습니다. 시스템 관리자에게 알리세요.',
    'rework_requires_new_decision': '경보로 열린 처리 건은 새 판단부터 다시 합니다. 판단을 내는 AI 에이전트 단계나 그 앞 단계를 고르세요.',
    'approval_decision_original_missing': '승인한 판단의 기록을 찾을 수 없어 다시 수행할 수 없습니다. 시스템 관리자에게 알리세요.',
    'approval_effects_require_review': '승인한 조치가 이미 나갔거나, 고른 단계보다 앞에서 한 승인이 있습니다. 「이전 조치의 영향」에서 정리하거나 '
                                       '승인보다 앞 단계를 고르세요.',
}


def blocker(code, **detail):
    """막힘 하나 {code, text, …detail}. 문장이 없는 코드는 KeyError(코드 이름) — 만든 곳에서 바로 드러난다."""
    return dict(code=code, text=BLOCKER_TEXT[code], **detail)


def blocked_message(blockers) -> str:
    """막힘 목록 → 거절 사유 한 문장(학생 앞으로 가는 400)."""
    return '다시 수행할 수 없습니다: ' + ' / '.join(dict.fromkeys(b['text'] for b in blockers))


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                    separators=(',', ':'), default=str).encode()).hexdigest()


def server_consent(activity, key) -> bool:
    """일반 사람 승인 단계(approval_part)의 서버 승인 경로가 그 단계에서 넣는 값(승인자 · 역할 · 고른 안)인가. 그 값은 승인 작업 행의 폼 결과에는
    없고 처리 건 값에만 있으며, 출처는 그 승인 작업 행이다(instances.approve). 전에는 「누가 만들었는지 모르는 값」으로 보아, 사람 승인이 있는
    흐름은 승인한 뒤로 어느 단계에서도 다시 수행할 수 없었다. 승인 단계를 다시 수행하면 그 값은 지워지고(출처 단계가 다시 수행 범위에 든다),
    그 뒤 단계만 다시 수행하면 끝난 최신 승인의 값으로 남는다."""
    from . import approval_part
    return (activity or {}).get('tool') == approval_part.TOOL and key in approval_part.SERVER_VALUES


def ancestors(defn, node):
    found, queue = set(), [s['source'] for s in defn.sequences if s['target'] == node]
    while queue:
        current = queue.pop()
        if current in found:
            continue
        found.add(current)
        queue.extend(s['source'] for s in defn.sequences if s['target'] == current)
    return found


def plan(defn, inst, workitems, workitem_id, approvals=()):
    """Calculate dependencies without changing any input or guessing missing inputs."""
    if inst.get('proc_def_id') != defn.id or inst.get('proc_def_version') != defn.raw.get('version'):
        raise ValueError('이 처리 건이 쓰는 흐름 판본이 아니라 다시 수행할 수 없습니다')
    rows = {w['id']: w for w in workitems}
    if len(rows) != len(workitems):
        raise ValueError('같은 번호의 단계 기록이 둘 있어 다시 수행할 수 없습니다. 시스템 관리자에게 알리세요')
    for row in workitems:
        if (row.get('proc_inst_id') != inst['proc_inst_id'] or row.get('tenant_id') != inst.get('tenant_id')
                or row.get('proc_def_id') != defn.id or row.get('version') != inst['proc_def_version']):
            raise ValueError('다른 처리 건이나 다른 흐름 판본의 단계 기록이 섞여 있어 다시 수행할 수 없습니다. 시스템 관리자에게 알리세요')
        defn.node_kind(row['activity_id'])
    root = rows.get(workitem_id)
    if not root or root['activity_id'] not in defn.activities:
        raise ValueError('이 처리 건의 단계를 골라 다시 수행하세요')
    reasons = {}
    def add(node, reason):
        bucket = reasons.setdefault(node, [])
        if reason not in bucket:
            bucket.append(reason)
    add(root['activity_id'], {'kind': 'requested', 'workitem': workitem_id})
    changed = True
    while changed:
        before = set(reasons)
        outputs = {key for aid in reasons for key in defn.activities.get(aid, {}).get('outputData', [])}
        for node in list(reasons):
            for sequence in defn.outgoing(node):
                add(sequence['target'], {'kind': 'flow', 'source': node, 'sequence': sequence['id']})
            for event in defn.attached_events(node):
                add(event['id'], {'kind': 'boundary', 'source': node})
        for aid, activity in defn.activities.items():
            for key in sorted(outputs.intersection(activity.get('inputData') or [])):
                add(aid, {'kind': 'input', 'variable': key})
        # Conditions consume variables even when the target task has no inputData.
        for sequence in defn.sequences:
            if sequence.get('condition'):
                names = {n.id for n in ast.walk(engine.compile_condition(sequence['condition'])) if isinstance(n, ast.Name)}
                for key in sorted(names & outputs):
                    add(sequence['source'], {'kind': 'condition', 'variable': key, 'sequence': sequence['id']})
                    # A gateway has no review work item of its own. Re-run the
                    # actual preceding work rather than inventing a new token.
                    if sequence['source'] in defn.gateways:
                        from . import dependency_schedule
                        for prior in dependency_schedule.control_predecessors(defn, sequence['source']):
                            add(prior, {'kind':'condition_recheck', 'gateway':sequence['source'],
                                        'variable':key, 'sequence':sequence['id']})
                    elif sequence['source'] in defn.events:
                        attached=defn.attached_activity(sequence['source'])
                        if attached:
                            add(attached['id'], {'kind':'condition_recheck', 'event':sequence['source'],
                                                'variable':key, 'sequence':sequence['id']})
        affected_ids = {w['id'] for w in workitems if w['activity_id'] in reasons}
        for row in workitems:
            for ref in sorted(set(row.get('reference_ids') or []) & affected_ids):
                add(row['activity_id'], {'kind': 'reference', 'workitem': ref})
        changed = before != set(reasons)

    blockers = []
    def block(code, **detail):
        item = blocker(code, **detail)
        if item not in blockers:
            blockers.append(item)
    if inst.get('status') != 'RUNNING' or inst.get('is_deleted'):
        block('instance_not_running')
    seed = inst.get('initial_variables')
    if not isinstance(seed, dict):
        block('initial_inputs_unavailable')
        seed = {}
    # rework_count also counts same-request CMMS retries; it cannot order generations.
    latest = engine._by_activity(workitems)
    for aid, last in latest.items():
        if sum(w['activity_id'] == aid and engine.workitem_order(w) == engine.workitem_order(last) for w in workitems) > 1:
            block('ambiguous_workitem_order', activity=aid)
    if latest.get(root['activity_id'], {}).get('id') != workitem_id:
        block('start_workitem_superseded', workitem=workitem_id)
    if root['status'] not in {'DONE', 'PENDING', 'IN_PROGRESS', 'SUBMITTED'}:
        block('start_workitem_not_reached', workitem=workitem_id)

    invalid_keys = {key for aid in reasons for key in defn.activities.get(aid, {}).get('outputData', [])}
    current = engine.variables(inst)
    sources = inst.get('variable_sources') or {}
    values = deepcopy(seed)
    restored, retained, invalidated = [], [], []
    prior_nodes = ancestors(defn, root['activity_id'])
    for key, value in current.items():
        source = sources.get(key) or {}
        producer = rows.get(source.get('id')) if source.get('kind') == 'workitem' else None
        affected = key in invalid_keys or (producer is not None and producer['activity_id'] in reasons)
        if affected:
            invalidated.append(key)
            # The root may overwrite its own input variable. Restore the last
            # valid causal predecessor, not blindly the original instance seed.
            producers = [w for aid, w in latest.items() if aid in prior_nodes and aid not in reasons
                         and w['status'] == 'DONE' and key in defn.activities.get(aid, {}).get('outputData', [])
                         and key in (w.get('output') or {})]
            last_producers = [w for w in producers if not any(w['activity_id'] in ancestors(defn, other['activity_id'])
                                                             for other in producers if other['id'] != w['id'])]
            if len(last_producers) == 1:
                previous = last_producers[0]
                values[key] = deepcopy(previous['output'][key])
                retained.append({'variable': key, 'workitem': previous['id']})
                continue
            if len(last_producers) > 1:
                block('ambiguous_previous_producer', variable=key, workitems=[w['id'] for w in last_producers])
                values.pop(key, None)
                continue
            if key in seed:
                restored.append(key)
            else:
                values.pop(key, None)
            continue
        if source.get('kind') == 'input' and key in seed and seed[key] == value:
            continue
        if (producer is not None and producer['status'] == 'DONE'
                and latest[producer['activity_id']]['id'] == producer['id']
                and source.get('activity') == producer['activity_id']
                and source.get('version') == producer.get('version')
                and ((key in defn.activities.get(producer['activity_id'], {}).get('outputData', [])
                      and key in (producer.get('output') or {}) and producer['output'][key] == value)
                     # 끝난 최신 승인 단계가 넣은 승인 값(다른 단계는 이 값을 낼 수 없다 — definition_registry.PROTECTED_OUTPUTS)
                     or server_consent(defn.activities.get(producer['activity_id']), key))):
            values[key] = deepcopy(value)
            retained.append({'variable': key, 'workitem': producer['id']})
        else:
            values.pop(key, None)
            block('variable_provenance_requires_review', variable=key, source=deepcopy(source))
    # Every approval remains evidence, even if it belongs to another branch.
    approval_view = []
    for row in approvals:
        if row.get('proc_inst_id') != inst['proc_inst_id'] or row.get('tenant_id') != inst.get('tenant_id'):
            raise ValueError('다른 처리 건의 승인 기록이 섞여 있어 다시 수행할 수 없습니다. 시스템 관리자에게 알리세요')
        approval_view.append({k: deepcopy(row.get(k)) for k in ('todo_id', 'decision_id', 'status', 'attempts', 'error')})
        if row.get('status') != 'DISCARDED':
            block('approval_requires_review', workitem=row['todo_id'])
    started_services = [w['id'] for w in workitems
                        if defn.activities.get(w['activity_id'], {}).get('type') in engine.SERVICE_TYPES
                        and (w['status'] not in {'TODO', 'CANCELLED'} or w.get('output') or w.get('log'))]
    for wid in started_services:
        block('service_effects_require_review', workitem=wid)
    if current.get('incident') or seed.get('incident'):
        block('incident_rework_effect_contract_pending')
    # The dependency plan can be wider than one control-flow restart. Do not
    # silently leave disconnected, already-consumed branches as dormant TODOs.
    control, queue = set(), [root['activity_id']]
    while queue:
        node = queue.pop()
        if node in control:
            continue
        control.add(node)
        queue.extend(s['target'] for s in defn.outgoing(node))
        queue.extend(e['id'] for e in defn.attached_events(node))
    outside = sorted(set(reasons) - control)
    from . import dependency_schedule
    schedule, schedule_blockers = dependency_schedule.propose(
        defn, inst, workitems, set(reasons), control, root['activity_id'])
    for item in schedule_blockers:
        block(**item)
    roles = sorted({defn.role_endpoint(a.get('role')) for a in defn.activities.values()
                    if engine.is_human(a) and defn.role_endpoint(a.get('role'))})
    candidate_sources = {key: {'kind': 'input'} for key in values}
    for entry in retained:
        producer = rows[entry['workitem']]
        candidate_sources[entry['variable']] = {'kind': 'workitem', 'id': producer['id'],
            'activity': producer['activity_id'], 'version': producer['version']}
    affected_work = [w for w in workitems if w['activity_id'] in reasons]
    return {
        'instance': inst['proc_inst_id'], 'definition_id': defn.id, 'version': inst['proc_def_version'],
        'start_workitem': workitem_id, 'affected_nodes': sorted(reasons), 'reasons': reasons,
        'affected_workitems': [{'id': w['id'], 'activity': w['activity_id'], 'status': w['status'],
                                'consumer': w.get('consumer')} for w in affected_work],
        'cancel_workitems': [w['id'] for w in affected_work if w['status'] not in engine.TERMINAL_STATUSES],
        'invalidated_variables': sorted(invalidated), 'restored_input_variables': sorted(restored),
        'retained_outputs': retained, 'candidate_variables': values, 'candidate_sources': candidate_sources,
        'approvals': approval_view, 'started_services': started_services, 'blockers': blockers,
        'dependency_schedule': schedule,
        'snapshot_token': fingerprint({'definition': defn.raw, 'instance': inst,
                                      'workitems': sorted(workitems, key=lambda w: w['id']),
                                      'approvals': sorted(approvals, key=lambda a: a['todo_id'])}),
        'execution_available': not blockers and bool(roles), 'request_roles': roles,
        'scope': '미리 보기는 아무것도 바꾸지 않습니다. 다시 수행을 요청하면 그때의 상태와 담당 역할을 다시 확인합니다. 이미 나간 조치를 저절로 되돌리지는 않습니다.',
    }


def new_generation(defn, inst, workitems, proposal, request_id, now=None, time_scale=1.0):
    """Pure state transition; caller commits rows and immutable receipt atomically."""
    if proposal['blockers']:
        raise ValueError(blocked_message(proposal['blockers']))
    latest = engine._by_activity(workitems)
    root = next(w for w in workitems if w['id'] == proposal['start_workitem'])
    inst['rework_generation'] = int(inst.get('rework_generation') or 0) + 1
    inst['rework_request_id'] = request_id
    inst['variables_data'] = []
    inst['variable_sources'] = {}
    for key, value in proposal['candidate_variables'].items():
        engine.set_variables(defn, inst, {key: deepcopy(value)}, source=proposal['candidate_sources'][key])
    adv = engine.Advance()
    affected = set(proposal['affected_nodes'])
    flow_state = inst.setdefault('flow_state', {})
    arrivals = flow_state.get('end_arrivals', [])
    # Separate paths can share one end event. Retire the arrival's producing
    # path, not every arrival at an affected endpoint.
    retired = [a for a in arrivals if a['source'] in affected]
    if retired:
        flow_state.setdefault('superseded_end_arrivals', []).append(
            {'request_id': request_id, 'arrivals': deepcopy(retired)})
        flow_state['end_arrivals'] = [a for a in arrivals if a not in retired]
    for row in workitems:
        if row['activity_id'] in affected and row['status'] not in engine.TERMINAL_STATUSES:
            row.update(status='CANCELLED', consumer=None, end_date=engine.now_iso(now),
                       log=(row.get('log') or '') + f'rework superseded: {request_id}; ')
            adv.updated.append(row)
    for aid in defn.activities:
        if aid not in affected:
            continue
        row = engine.new_workitem(defn, inst, defn.activities[aid], now)
        old = latest.get(aid)
        row.update(rework_request_id=request_id, supersedes_id=old['id'] if old else None,
                   rework_count=int((old or {}).get('rework_count') or 0) + 1)
        adv.created.append(row)
    from . import dependency_schedule
    dependency_schedule.install(inst, proposal.get('dependency_schedule'), adv.created, request_id)
    current = next(w for w in adv.created if w['activity_id'] == root['activity_id'])
    schedule = dependency_schedule.entry(inst, current)
    if schedule is not None:
        schedule['flow_arrived'] = True
    if not dependency_schedule.ready(inst, current, workitems + adv.created):
        inst['current_activity_ids'] = [aid for aid in inst.get('current_activity_ids', []) if aid not in affected]
        return adv
    timers = engine.reach(defn, inst, current, workitems + adv.created, now, time_scale)
    for row in timers:
        row.update(rework_request_id=request_id, supersedes_id=(latest.get(row['activity_id']) or {}).get('id'))
    adv.created.extend(timers)
    adv.reached = [current] + timers
    inst['current_activity_ids'] = [aid for aid in inst.get('current_activity_ids', []) if aid not in affected] + [root['activity_id']]
    return adv
