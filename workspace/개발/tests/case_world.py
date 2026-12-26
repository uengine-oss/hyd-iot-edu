"""처리 건 화면을 떠 있는 스택 없이 연다. 처리 건(V) · 판단(DEC) · 사건(INC)은 실제 흐름 정의(DEF — 기본 제공 셋과 학생이 그린 셋을 실제 검사로 만든다)와 저장소의 AI 녹화
(it/agent-worker/replay)에 든 판단 · 진단 · 인계안을 그대로 써서 서버가 주는 응답 꼴로 짠 것이다. 장면마다 처리 건 하나이고, 시각은 지금을 기준으로 뒤로 센다."""
import copy
import json
import mimetypes
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, unquote, urlparse

import student_drawing as drawing
from conftest import DEFINITIONS, WWW, recording
from memory_flows import seed_users
from procsvc import bpmn_import, course_policy
from 목록대역 import page as list_page


# ------------------------------------------------------------------ 흐름 정의
def _definitions():
    """기본 제공 흐름 셋 + 학생이 그린 셋: 두 사람이 승인하는 구매 · 효과 확인이 없는 쿨러 첫 그림 · 다시 써 오라고 되돌아가는 교대."""
    catalog = bpmn_import.catalog(json.loads((DEFINITIONS / 'anomaly_response_v22.json').read_text(encoding='utf8')), seed_users())

    def build(did, xml, mapping):
        out = bpmn_import.check(bpmn_import.parse_bpmn(xml), mapping, {'catalog': catalog, 'definition_id': did, 'version': '1', 'file_name': did + '.bpmn', 'xml_sha256': bpmn_import.xml_sha256(xml), 'name': mapping['name']})
        assert out['ok'], (did, [p['reason'] for p in out['problems']])
        return json.loads(json.dumps(out['definition'], ensure_ascii=False))
    given = course_policy.COURSE_FLOWS
    cooling, spare = given['c3_cooling'][2]['tasks'], given['c3_spare'][2]['tasks']
    approved, other, eq = {'op': '==', 'value': '승인', 'var': 'approval'}, {'default': True}, lambda var, value: {'op': '==', 'value': value, 'var': var}
    report = lambda outcome, summary, title: {'part': 'svc:report', 'config': {'outcome': outcome, 'summary': summary, 'title': title}}
    mine = {
        'Process_buy': (drawing.BUY, {
            'name': '내 예비품 구매', 'start': {'kind': 'alert', 'patterns': ['SPARE_BELOW_MIN']}, 'lanes': {}, 'timers': {},
            'flows': {'F4': approved, 'F6': {'op': '>', 'value': 300, 'var': 'approved_amount'}, 'F9': approved, 'F5': other, 'F7': other, 'F10': other},
            'tasks': {'A1': spare['T_agent'], 'A2': spare['T_approve'], 'A3': dict(spare['T_approve'], role='구매팀장'), 'A4': spare['T_po'], 'A5': spare['T_gr'],
                      'A6': report('입고 완료', '{goods_receipt.detail}', '예비품 구매 결과'), 'A7': report('반려', '반려했습니다 — {approval_reason}', '예비품 구매 결과')}}),
        'Process_1': (drawing.COOL1, {
            'name': '쿨러 경보 처리', 'start': {'kind': 'alert', 'patterns': ['COOLER_DEGRADATION']}, 'lanes': {}, 'timers': {'Event_4b': 'PT10M'}, 'flows': {'Flow_4': approved, 'Flow_7': other},
            'tasks': {'Activity_0ai': cooling['T_agent'], 'Activity_1ok': cooling['T_approve'], 'Activity_2cm': cooling['T_cmd'], 'Activity_3rp': report('정상', '팬을 최대로 돌렸습니다', '{asset} 쿨러 경보 결과'),
                      'Activity_4rj': cooling['R_rejected'], 'Activity_5nt': cooling['T_notice']}}),
        'Process_shift': (drawing.SHIFT, {
            'name': '내 교대 인수인계', 'start': course_policy.HANDOVER['mapping']['start'], 'lanes': {}, 'timers': {},
            'flows': {'F4': eq('sender_decision', 'approve'), 'F5': eq('sender_decision', 'revise'), 'F6': other, 'F8': eq('receiver_decision', 'confirm'), 'F9': eq('receiver_decision', 'revise')},
            'tasks': {'A1': {'part': 'handover:task:draft', 'agent': 'agent:handover'}, 'A2': {'part': 'handover:task:sender'}, 'A3': {'part': 'handover:task:receiver'}}})}
    return {**{did: build(did, xml, mapping) for did, (_, xml, mapping) in given.items()}, **{did: build(did, xml, mapping) for did, (xml, mapping) in mine.items()}}


DEF = _definitions()
NOW = datetime.now(timezone.utc)
def T(sec): return (NOW - timedelta(seconds=sec)).isoformat().replace('+00:00', 'Z')      # sec 초 전
ROLES = {'role:operator': {'name': '운전원', 'rank': 1}, 'role:maint-mgr': {'name': '설비보전팀장', 'rank': 2}, 'role:purchasing': {'name': '구매 담당', 'rank': 1}, 'role:purchasing-mgr': {'name': '구매팀장', 'rank': 2}}
RID = {v['name']: k for k, v in ROLES.items()}
RUN = {'c3_cooling': recording('c3_cooling/T_agent', 'COOLER_DEGRADATION'), 'c3_spare': recording('c3_spare/T_agent', 'SPARE_BELOW_MIN'), 'c3_pm': recording('c3_pm/T_agent', 'PM_DUE'), 'handover': recording('handover/draft-1')}
RUN = {k: r['runs'][0] for k, r in RUN.items()}
def tool_out(run, part): return next(json.loads(e['text'])['document'] for e in run['events'] if e.get('kind') == 'tool_end' and part in (e.get('tool') or ''))
VAR = {'평형 유온': 'sv:ts1', '토출 압력': 'sv:ps1', '유량': 'sv:fs1'}
def decision(key, did, route):
    doc = copy.deepcopy(tool_out(RUN[key], 'submit')); res = json.loads(RUN[key]['result_file'])
    for o in doc['options']:
        o['approver'] = {'id': RID.get(o['approver'], 'role:operator'), 'name': o['approver']}
        o['approvable_roles'] = [r for r, x in ROLES.items() if (r in ('role:purchasing', 'role:purchasing-mgr')) == (key == 'c3_spare') and x['rank'] >= ROLES[o['approver']['id']]['rank']]
        o['forecast'] = [{'name': k, 'variable': next((v for n, v in VAR.items() if k.startswith(n)), k), 'value': float(str(x).split()[0]), 'unit': ' '.join(str(x).split()[1:]), 'method': '예측 모델'} for k, x in (o.get('forecast') or {}).items()]
        for a in o.get('actions') or []:
            a.setdefault('kind', 'command' if a['code'] in ('FAN_SET', 'LOAD_SET', 'PUMP_SELECT') else 'transaction'); a['param'] = {'FAN_SET': 'fan_pct', 'LOAD_SET': 'load_pct'}.get(a['code']); a['target'] = 'sys:cmms' if a['code'].startswith('WO') else 'sys:erp' if a['code'].startswith('PR') else 'actr:' + a['code'].lower()
            if a['param']: a.update(min=60 if a['param'] == 'load_pct' else 30, max=100)
        o['flow_skips'], o['flow_skip_text'] = [], None
        if o.get('sopId') == 'SOP-COOL-11':
            o['steps'] = [{'order': 1, 'text': '팬 속도를 100 %로 올린다', 'manual': {'ref': 'HM-8.5', 'title': '즉시 완화', 'excerpt': '유온이 기준을 넘으면 팬을 최대로 돌린다'}}, {'order': 2, 'text': '15분 재관측으로 유온이 55 ℃ 아래인지 본다', 'manual': {'ref': 'HM-8.5', 'title': '즉시 완화', 'excerpt': '15분 재관측으로 확인한다'}}]
            o['selectedBy'] = [{'rule': 'rule:hm-8-5-cooler-mitigations', 'annotation': 'x', 'sources': ['HM-8.5']}]
            o['tradeoffEvaluation'] = [{'name': '인터록 여유', 'good': True, 'nodes': ['skill:sop-cool-11', 'sv:ts1', 'msr:safety-margin'], 'weight': 1}, {'name': '전력 사용량', 'good': False, 'nodes': ['skill:sop-cool-11', 'msr:energy-use'], 'weight': .6}]
    facts = {k: v for k, v in doc['facts'].items()}
    if key == 'c3_spare':
        for o in doc['options']:
            c = o.get('economicComparison') or {}
            o['facts'] = {'po_amount': c.get('purchase_amount'), 'supplier_avl': c.get('avl'), 'lead_slack_days': c.get('lead_slack_days'), 'supplier_fail_rate': c.get('fail_rate')}
        for k in ('po_amount', 'supplier_avl', 'lead_slack_days', 'supplier_fail_rate'): facts.pop(k, None)
        facts.update(need_qty=7, need_by_days=6, spare_gap=-1)
    dx = None
    if route == 'diagnosis':
        d0 = tool_out(RUN[key], 'diagnose'); dx = {k: d0[k] for k in ('top_cause', 'failure_mode', 'causes')}; dx.update(summary='', citations=[])
    prov = [{'variable': 'plc_mode', 'value': 'REMOTE_AUTO', 'source': 'sys:scada', 'how': '설비 상태 1초 값'}, {'variable': 'order_due_h', 'value': 5.98, 'source': 'sys:mes', 'how': '생산 오더의 납기까지 남은 시간'}, {'variable': 'fan100_hours', 'value': 0, 'source': 'sys:cmms', 'how': '팬 100 % 누적 운전시간'}, {'variable': 'hot_lot_qty', 'value': 800, 'source': 'sys:mes', 'how': '고온 구간에서 만든 로트 수량'}] if key == 'c3_cooling' else [{'variable': k, 'value': v, 'source': 'sys:erp', 'how': '재고 기록'} for k, v in facts.items() if isinstance(v, (int, float))][:5]
    return {**{k: doc.get(k) for k in ('asset', 'scenario', 'recommended', 'explanation', 'options')}, 'id': did, 'state': 'PENDING_APPROVAL', 'facts': facts, 'roles': ROLES, 'provenance': prov, 'evaluation_mode': 'execution', 'execution_checked': True,
            'rankRule': {'rule': 'rule:rank-value', 'annotation': doc.get('rankRule') or '총비용이 낮은 순', 'sources': ['HM-8.5']}, 'history': [{'state': 'PENDING_APPROVAL', 't': T(300)}],
            'origin': {'cause_route': route, 'cause': res.get('cause') or None, 'failureMode': res.get('failure_mode') or None, 'diagnosis': dx, 'part': doc.get('part'), 'cause_basis': 'AnomalyPattern.code -> symptom -> FailureMode'}}
def view(did, name, rows, *, status='RUNNING', t0=300, t1=None, values=None, events=(), approvals=(), attention=None, end=None, end_label=None, asset='HYD-01', plant=True, sources=None, reworks=(), gen=0, effects=()):
    d = DEF[did]; acts = {a['id']: a for a in d['activities']}; evs = {e['id']: e for e in d['events']}; ep = {r['name']: r.get('endpoint') for r in d['roles']}; items = []
    pid = did + '.' + name
    for r in rows:
        aid, st, a, b, more = (*r, *([None, None, {}][len(r) - 2:] if len(r) < 5 else ()))
        x = acts.get(aid) or evs[aid]; u = x.get('agent') or ep.get(x.get('role')) or 'sys:process'; ag = str(u).startswith('agent:') and not (more or {}).get('human'); hum = str(u).startswith('role:')
        w = {'id': f'{pid}#{aid}' + (f'-{(more or {}).get("generation")}' if (more or {}).get('generation') else ''), 'proc_inst_id': pid, 'activity_id': aid, 'activity_name': x.get('name'), 'tool': x.get('tool'), 'status': st, 'user_id': u, 'agent_orch': 'cliagents' if ag else None if hum else 'system', 'agent_mode': 'COMPLETE' if ag else None,
             'draft_status': None, 'start_date': None if a is None else T(a), 'end_date': None if b is None else T(b), 'reached_at': None if a is None else T(a), 'generation': 0, 'output': {}, 'log': '', 'due_date': None, 'consumer': 'agent-worker' if ag else None}
        w.update(more or {}); w.pop('human', None); items.append(w)
    order = {}; q = [next(e['id'] for e in d['events'] if e['type'] == 'startEvent')]
    while q:
        n = q.pop(0)
        if n in order: continue
        order[n] = len(order); q += [s['target'] for s in d['sequences'] if s['source'] == n] + [e['id'] for e in d['events'] if e.get('attachedTo') == n]
    cur = [w['activity_id'] for w in items if w['status'] in ('IN_PROGRESS', 'SUBMITTED', 'PENDING')]
    vals = {'asset': asset, **(values or {})}; named = {x['name']: x.get('description') or x['name'] for x in d.get('data') or [] if isinstance(x, dict) and x.get('name')}
    inst = {'proc_inst_id': pid, 'proc_inst_name': f"{d['processDefinitionName']} {asset}", 'proc_def_id': did, 'proc_def_version': d['version'], 'status': status, 'start_date': T(t0), 'end_date': None if t1 is None else T(t1), 'current_activity_ids': cur, 'attention': attention, 'end_event': end, 'end_label': end_label,
            'variables_data': [{'key': k, 'name': named.get(k, k), 'value': v} for k, v in vals.items()], 'variable_sources': {k: ({'kind': 'workitem', 'id': f'{pid}#{s}', 'activity': s} if s else {'kind': 'input'}) for k, s in (sources or {}).items()}, 'initial_variables': {'asset': asset}, 'rework_generation': gen, 'flow_state': {'end_arrivals': [{'event': end}] if end else []}}
    ev = [{'id': f'{pid}-e{i}', 'proc_inst_id': pid, 'todo_id': None if e[1] is None else f'{pid}#{e[1]}', 'event_type': e[2], 'job_id': e[3], 'crew_type': e[4], 'timestamp': T(e[0]), 'data': e[5]} for i, e in enumerate(events)]
    ap = [{'todo_id': f"{pid}#{a['step']}", 'proc_inst_id': pid, 'decision_id': vals.get('decision_id'), 'status': a.get('status', 'DELIVERED'), 'attempts': 1, 'error': a.get('error'), 'results': [], 'created_at': T(a['t']), 'history': [{'status': 'PENDING', 't': T(a['t']), 'by': 'user:me', 'role': a['role']}, *([{'status': a.get('status', 'DELIVERED'), 't': T(a['t'] - 1)}])],
           'payload': {'by': 'user:me', 'by_name': '담당자', 'role': a['role'], 'reason': a.get('reason', ''), 'option': a['option']['id'], 'plan': {'option': a['option'], '_snapshot': {'roles': ROLES}}, 'current_check': {'allowed': True, 'reasons': [], 'facts': {'plc_mode': 'REMOTE_AUTO', 'plc_state': 'RUN', 'fan100_hours': 0}, 'unknown': [], 'checked_at': T(a['t'])}}} for a in approvals]
    return {'instance': inst, 'definition': d, 'workitems': items, 'events': ev, 'approvals': ap, 'reworks': list(reworks), 'effects': list(effects), 'attention': attention, 'plant_case': plant, 'flow_order': order, 'events_page': {'limit': 1500, 'has_more': False, 'before': None}}
# ------------------------------------------------------------------ AI 단계의 기록(실제 도구 이름 · 물음 · 답)
def agent_events(key, step, a, b, upto=None):
    run = RUN[key]; evs = [e for e in run['events'] if e.get('kind') in ('tool_start', 'tool_end', 'assistant_text') and (e.get('tool') or e.get('text'))]; evs = evs[:upto] if upto else evs; out = [(a, step, 'task_started', 'run-1', 'result', {'goal': '', 'name': 'agent', 'task_description': '[Instruction]\n원인을 진단하고 조치 후보를 비교해 추천안 하나와 나머지 안의 까닭을 낸다\n', 'skills': [{'skill_name': 'cooling-emergency-response', 'title': '냉각 긴급 대응', 'description': '쿨러 성능 저하 경보 — 원인 진단 · 냉각 조치 제안', 'source': 'agent', 'path': 'x', 'sha256': 'ab', 'chars': 1200, 'updated_at': T(90000)}]})]
    n = len(evs) or 1
    for i, e in enumerate(evs):
        t = a - (a - b) * (i + 1) / (n + 1)
        if e['kind'] == 'assistant_text': out.append((t, step, 'task_working', 'run-1', 'cliagents:claude-code', {'type': 'text', 'content': e['text']}))
        elif e['kind'] == 'tool_start': out.append((t, step, 'tool_usage_started', 'run-1', 'cliagents:claude-code', {'tool': e['tool'], 'input': e.get('tool_input'), 'tool_use_id': e['tool_use_id']}))
        else: out.append((t, step, 'tool_usage_finished', 'run-1', 'cliagents:claude-code', {'tool': e['tool'], 'output': e['text'], 'tool_use_id': e['tool_use_id']}))
    if not upto: out.append((b, step, 'task_completed', 'run-1', 'cliagents:claude-code', {'text': '조치 비교를 마치고 추천안을 등록했습니다.', 'output_keys': ['cause', 'failure_mode', 'decision', 'decision_id'], 'result_source': 'file'}))
    return out
ALERT = {'t': T(300), 'name': '쿨러 성능 저하', 'asset': 'HYD-01', 'state': 'RAISE', 'alertId': 'ALT-hyd01-0007-cc92', 'pattern': 'COOLER_DEGRADATION', 'severity': 'HIGH', 'source': 'detector', 'observedBy': {'id': 'sys:cep', 'name': '센서 경보 감지기'},
         'evidence': {'ce': 46.2, 'ts1': 55.7, 'load': 90.0, 'vs1': .596, 'values': {'CE': 46.2, 'TS1': 55.7}, 'definition': {'rule': 'TS1 > 55 and CE < 70 and slope(TS1) > 0', 'clearRule': 'TS1 < 52 and slope(TS1) <= 0', 'severity': 'HIGH'}}}
SPARE = {'t': T(300), 'asset': 'HYD-03', 'state': 'RAISE', 'alertId': 'ERP-SPARE_BELOW_MIN-P-PMP-SEAL', 'pattern': 'SPARE_BELOW_MIN', 'source': 'erp', 'evidence': {'trigger': '결함 시뮬레이션의 [예비품 구매 시작]', 'requested_user': 'user:me', 'requested_by': '담당자', 'requested_at': T(300), 'part_no': 'P-PMP-SEAL', 'on_hand': 3, 'reserved': 3, 'available': 0, 'reorder_point': 2, 'need_qty': 7}}
PM = {'t': T(300), 'asset': 'HYD-02', 'state': 'RAISE', 'alertId': 'CMMS-PM_DUE-HYD-02', 'pattern': 'PM_DUE', 'source': 'cmms', 'observedBy': {'id': 'sys:cmms-monitor', 'name': '정비 계수기 감시'}, 'evidence': {'hours_since_pm': 1950, 'pm_interval_h': 2000, 'pm_due_in_h': 50, 'night_window_id': 'MW-1'}}
DEC = {'DEC-COOL': decision('c3_cooling', 'DEC-COOL', 'diagnosis'), 'DEC-BUY': decision('c3_spare', 'DEC-BUY', 'purchase-part'), 'DEC-PM': decision('c3_pm', 'DEC-PM', 'prevention')}
opt = lambda d, i: DEC[d]['options'][i]
_none = copy.deepcopy(DEC['DEC-COOL']); _none.update(id='DEC-NONE', recommended=None)
for _o in _none['options']: _o.update(feasible=False, rank=None, score=None, violations=[{'rule': 'forecast:model-unavailable', 'effect': 'EXCLUDE', 'annotation': '현재 조치 예측을 확인할 수 없습니다: 설비 상태가 15초 전 값이라 지금 예측에 쓸 수 없습니다(15초 이내만)'}])
DEC['DEC-NONE'] = _none
AGENT_OUT = {'cause': 'cause:cooler-fin-fouling', 'failure_mode': 'fm:cooler-cooling-loss', 'decision': {'recommended': 'skill:sop-cool-11', 'explanation': DEC['DEC-COOL']['explanation'], 'order': [{'id': o['id'], 'rank': o['rank'], 'name': o['name'], 'score': o['score']} for o in DEC['DEC-COOL']['options']]}, 'decision_id': 'DEC-COOL'}
CV = {'alert': ALERT, 'pattern': 'COOLER_DEGRADATION', 'incident': 'INC-1', 'cause': 'cause:cooler-fin-fouling', 'failure_mode': 'fm:cooler-cooling-loss', 'decision_id': 'DEC-COOL', 'decision': AGENT_OUT['decision']}
CS = {'asset': None, 'alert': None, 'pattern': None, 'incident': None, 'cause': 'T_agent', 'failure_mode': 'T_agent', 'decision': 'T_agent', 'decision_id': 'T_agent'}
A1 = ('T_agent', 'DONE', 295, 262, {'output': AGENT_OUT}); NO = lambda *ids: [(i, 'CANCELLED', None, None, {}) for i in ids]
E_AGENT = agent_events('c3_cooling', 'T_agent', 295, 262)
def acc(t, step, role, d='DEC-COOL'): return (t, step, 'task_working', 'APPROVAL_ACCEPTED', 'human', {'name': '승인 접수', 'decision': d, 'by': 'user:me', 'role': role})
CMD = [{'code': 'FAN_SET', 'fan_pct': 100}]
OKV = {'commands': CMD, 'chosen_option': dict(opt('DEC-COOL', 0), kind='control'), 'chosen_skill': 'skill:sop-cool-11', 'chosen_skill_kind': 'control', 'approved_by': 'user:me', 'approved_by_name': '담당자', 'approved_role': 'role:operator', 'approval': '승인'}
AP = [{'step': 'T_approve', 't': 230, 'role': 'role:operator', 'option': opt('DEC-COOL', 0)}]
def reobs(t, plan, name='효과 확인 시작 (설비 명령 뒤)', job='REOBSERVE_STARTED', step='T_reobs'): return (t, step, 'task_working', job, 'result', {'name': name, 'plan': plan})
WO = {'code': 'WO_CREATE', 'ok': True, 'ref': 'WO-1222-B4B79C9E7D9F', 'skill': 'skill:schedule-maintenance', 'detail': 'HYD-01 쿨러 점검(팬 최대 운전 뒤) — 일정 미정', 'after': {'id': 'WO-1222-B4B79C9E7D9F', 'asset': 'HYD-01', 'task': '쿨러 점검(팬 최대 운전 뒤)', 'status': '접수됨', 'window': '일정 미정'}}
REP = {'outcome': '정상', 'level': 'ok', 'verdict': 'ok', 'title': 'HYD-01 긴급 대응 결과', 'summary': '유온 정상 · 경보 해제, 정비 요청 WO-1222-B4B79C9E7D9F', 'by': 'sys:process', 'values': [{'name': '유온 (TS1)', 'value': 50.7, 'unit': '℃', 'limit': '55 ℃ 아래', 'ok': True}, {'name': '경보 해제', 'value': True, 'ok': True}], 'facts': {'asset': 'HYD-01', 'pattern': 'COOLER_DEGRADATION', 'approved_by': 'user:me', 'approved_role': 'role:operator', 'recovered': True, 'decision_id': 'DEC-COOL'}, 'refs': {'work_order': 'WO-1222-B4B79C9E7D9F'}, 'incident_closed': True, 'notification_count': 1}
BAD = {**REP, 'outcome': '미달', 'level': 'fail', 'verdict': 'fail', 'summary': '효과 확인(15분) 기준 미달 — 담당자 승인', 'values': [{'name': '유온 (TS1)', 'value': 57.9, 'unit': '℃', 'limit': '55 ℃ 아래', 'ok': False}, {'name': '경보 해제', 'value': False, 'ok': False}], 'refs': {}}
def rep(o, title, s, lv, refs=None): return {'outcome': o, 'level': lv, 'verdict': lv, 'title': title, 'summary': s, 'by': 'sys:process', 'values': [], 'facts': {}, 'refs': refs or {}, 'incident_closed': True, 'notification_count': 1}
V, INC = {}, {}
def add(k, v): V[k] = v; return v
DUE = {'due_date': T(-420)}
add('승인', view('c3_cooling', 'mine', [A1, ('T_approve', 'IN_PROGRESS', 262, None, {}), ('B_overdue', 'IN_PROGRESS', 262, None, DUE)], values=CV, sources=CS, events=E_AGENT))
add('판단중', view('c3_cooling', 'ai', [('T_agent', 'IN_PROGRESS', 40, None, {'draft_status': 'STARTED'})], t0=44, values={k: CV[k] for k in ('alert', 'pattern', 'incident')}, sources=CS, events=agent_events('c3_cooling', 'T_agent', 40, 1, 9), asset='HYD-01'))
add('명령', view('c3_cooling', 'cmd', [A1, ('T_approve', 'DONE', 262, 5, {}), ('T_cmd', 'SUBMITTED', 5, None, {'log': 'action.cmd CMD-1222-0001-ab42 issued; waiting ACK; '})], values={**CV, **OKV, 'incident': 'INC-CMD'}, sources=CS, approvals=[{**AP[0], 't': 6}], events=E_AGENT + [acc(6, 'T_approve', 'role:operator')]))
INC['INC-CMD'] = {'id': 'INC-CMD', 'state': 'AWAITING_ACK', 'asset': 'HYD-01', 'cmdId': 'CMD-1222-0001-ab42', 'actions': CMD, 'approvedBy': 'user:me', 'cleared': False, 'history': [{'state': 'CMD_ISSUED', 't': T(5)}, {'state': 'AWAITING_ACK', 't': T(5)}], 'recoveryPolicy': {'criterion': ['TS1', '<', 55]}}
HIST = [{'state': 'CMD_ISSUED', 't': T(229)}, {'state': 'AWAITING_ACK', 't': T(229)}, {'state': 'ACKED', 't': T(228), 'note': 'DONE'}]
ACK = {'result': 'DONE', 'interlock': 'PASS', 't': T(228)}
RO = {'state': 'RE_OBSERVING', 't': T(20), 'reobservation': {'sim_s': 900, 'tag': 'TS1', 'op': '<', 'limit': 55}}
add('효과확인', view('c3_cooling', 'watch', [A1, ('T_approve', 'DONE', 262, 24, {}), ('T_cmd', 'DONE', 24, 20, {'log': 'system submitted; '}), ('T_reobs', 'SUBMITTED', 20, None, {'due_date': T(-25)})], values={**CV, **OKV, 'incident': 'INC-RO'}, sources=CS, approvals=[{**AP[0], 't': 25}], events=E_AGENT + [acc(25, 'T_approve', 'role:operator'), reobs(20, {'due_at': T(-25), 'window_s': 45, 'extensions': 0})]))
INC['INC-RO'] = {'id': 'INC-RO', 'state': 'RE_OBSERVING', 'asset': 'HYD-01', 'cmdId': 'CMD-1222-0001-ab42', 'ack': ACK, 'cleared': False, 'approvedBy': 'user:me', 'history': [*HIST, RO], 'recoveryPolicy': {'criterion': ['TS1', '<', 55]}}
SERIES = lambda vs, ok: {'tag': 'TS1', 'op': '<', 'limit': 55, 'first': vs[0], 'last': vs[-1], 'min': min(vs), 'max': max(vs), 'inside_share': sum(v < 55 for v in vs) / len(vs), 'inside_last': ok, 'samples': len(vs) * 3, 'step_s': 1, 'from': T(220), 'to': T(160), 'points': [{'t': T(220 - i * 60 / (len(vs) - 1)), 'v': v} for i, v in enumerate(vs)]}
def closed(ok): return {'id': 'INC', 'state': 'CLOSED' if ok else 'ESCALATED', 'asset': 'HYD-01', 'cmdId': 'CMD-1222-0001-ab42', 'ack': ACK, 'cleared': ok, 'approvedBy': 'user:me', 'recoveryPolicy': {'criterion': ['TS1', '<', 55]}, 'reobsSeries': SERIES([57.4, 57, 56, 54.6, 53.1, 51.8, 50.9] if ok else [57.4, 57.9, 58.2, 58.3, 58, 57.9], ok), 'history': [*HIST, {**RO, 't': T(220)}, {'state': 'RESOLVED' if ok else 'ESCALATED', 't': T(160), 'note': 'cleared=%s ts1=%s (criterion TS1 < 55)' % (ok, 50.9 if ok else 57.9), 'reobservation': {'tag': 'TS1', 'op': '<', 'limit': 55, 'value': 50.9 if ok else 57.9, 'cleared': ok, 'recovered': ok, 'sim_s': 900}}]}
INC['INC-1'] = closed(True); INC['INC-BAD'] = closed(False)
OK_ROWS = [A1, ('T_approve', 'DONE', 262, 230, {'output': {'approval': '승인', 'chosen_skill': 'skill:sop-cool-11', 'chosen_skill_kind': 'control'}}), ('T_cmd', 'DONE', 230, 220, {'log': 'system submitted; '}), ('T_reobs', 'DONE', 220, 160, {'output': {'recovered': True}, 'due_date': T(160)}), ('T_wo', 'DONE', 160, 159, {'output': {'work_order': WO}, 'log': 'submitted by sys:process; '}), ('R_ok', 'DONE', 159, 159, {'output': {'result_report': REP}, 'log': 'submitted by sys:process; '})]
E_OK = E_AGENT + [acc(230, 'T_approve', 'role:operator'), reobs(220, {'due_at': T(160), 'window_s': 45, 'extensions': 0})]
add('정상', view('c3_cooling', 'ok', OK_ROWS + NO('T_notice', 'R_rejected', 'R_kind', 'R_fail', 'T_wo_only', 'T_fix', 'T_reobs_wo', 'R_wo_only'), status='COMPLETED', t1=159, values={**CV, **OKV, 'recovered': True, 'work_order': WO, 'result_report': REP}, sources={**CS, 'recovered': 'T_reobs', 'work_order': 'T_wo', 'chosen_skill': 'T_approve', 'chosen_skill_kind': 'T_approve'}, approvals=AP, events=E_OK, end='E_ok', end_label='처리 완료'))
add('미달', view('c3_cooling', 'bad', [*OK_ROWS[:3], ('T_reobs', 'DONE', 220, 160, {'output': {'recovered': False}}), ('R_fail', 'DONE', 159, 159, {'output': {'result_report': BAD}})], status='COMPLETED', t1=159, values={**CV, **OKV, 'recovered': False, 'result_report': BAD, 'incident': 'INC-BAD'}, sources=CS, approvals=AP, events=E_OK, end='E_fail', end_label='처리 완료'))
RJ = rep('반려', 'HYD-01 냉각 조치 결과', '담당자가 반려했습니다. 설비 명령은 내지 않았습니다 — 사유: 지금 생산을 줄일 수 없어 다음 교대에서 다시 봅니다', 'rejected')
add('반려', view('c3_cooling', 'rej', [A1, ('T_approve', 'DONE', 262, 200, {'output': {'approval': '반려', 'approval_reason': '지금 생산을 줄일 수 없어 다음 교대에서 다시 봅니다'}}), ('R_rejected', 'DONE', 200, 200, {'output': {'result_report': RJ}})], status='COMPLETED', t1=200, values={**CV, 'approval': '반려', 'approval_reason': '지금 생산을 줄일 수 없어 다음 교대에서 다시 봅니다', 'result_report': RJ}, sources=CS, events=E_AGENT + [(200, 'T_approve', 'task_working', 'APPROVAL_REJECTED', 'human', {'name': '반려 접수', 'decision': 'DEC-COOL', 'by': '담당자', 'user_id': 'user:me', 'role': 'role:operator', 'reason': '지금 생산을 줄일 수 없어 다음 교대에서 다시 봅니다', 'effects': '설비 명령 · 업무 거래 없음'})], end='E_rej', end_label='반려 종결'))
add('취소', view('c3_cooling', 'cx', [A1, ('T_approve', 'CANCELLED', 262, 210, {'log': 'cancelled: 조치 전 해소 — 사건 조치 전 자연 회복(경보 해제), 조치 전 종료; '}), ('T_cmd', 'CANCELLED', None, None, {})], status='COMPLETED', t1=210, values=CV, sources=CS, events=E_AGENT, end='E_clear', end_label='조치 전 해소'))
add('제외', view('c3_cooling', 'none', [('T_agent', 'DONE', 295, 262, {'output': {**AGENT_OUT, 'decision_id': 'DEC-NONE', 'decision': {'recommended': None}}}), ('T_approve', 'IN_PROGRESS', 262, None, {})], values={**CV, 'decision_id': 'DEC-NONE'}, sources=CS, events=E_AGENT))
WHY = 'AI 중계가 응답하지 않아 원인 진단을 끝내지 못했습니다 — 중계 연결을 확인한 뒤 다시 수행하세요'
st = lambda w, a, n, kind, label, why, acts, **m: {'state': 'stuck', 'label': '멈춤 — 사람 조치 필요', 'steps': [{'workitem': w, 'activity': a, 'name': n, 'kind': kind, 'label': label, 'reason': why, 'actions': acts, **m}]}
add('멈춤', view('c3_cooling', 'stuck', [('T_agent', 'IN_PROGRESS', 295, None, {'draft_status': 'FAILED', 'log': WHY})], values={k: CV[k] for k in ('alert', 'pattern', 'incident')}, sources=CS, events=agent_events('c3_cooling', 'T_agent', 295, 262, 9) + [(262, 'T_agent', 'error', 'run-1', 'result', {'message': WHY, 'friendly': WHY})], attention=st('c3_cooling.stuck#T_agent', 'T_agent', '원인 진단 · 냉각 조치 제안', 'failed', 'AI 실행이 실패함', WHY, ['rework', 'close'])))
DF = {'id': 'def-1', 'at': T(250), 'assessment': {'status': 'UNKNOWN', 'reason': '센서 값이 95초 전 것이라 원인을 진단할 수 없습니다'}}
add('보류', view('c3_cooling', 'defer', [('T_agent', 'PENDING', 295, None, {'draft': {'_deferral': DF}, 'log': '[DEFERRED] 센서 값이 95초 전 것이라 원인을 진단할 수 없습니다'})], values={k: CV[k] for k in ('alert', 'pattern', 'incident')}, sources=CS, events=agent_events('c3_cooling', 'T_agent', 295, 262, 9) + [(250, 'T_agent', 'task_deferred', 'run-1', 'result', {'message': DF['assessment']['reason'], 'receipt': DF})], attention=st('c3_cooling.defer#T_agent', 'T_agent', '원인 진단 · 냉각 조치 제안', 'deferred', 'AI가 판단을 보류함', DF['assessment']['reason'], ['reassess', 'close'])))
FA = '냉각 명령을 전달하지 못했습니다 — 설비 운전 모드가 현장 제어라 명령을 보낼 수 없습니다'
add('전달실패', view('c3_cooling', 'fail', [A1, ('T_approve', 'SUBMITTED', 262, None, {'log': 'approval accepted by user:me; delivery pending; '})], values={**CV, **OKV, 'incident': 'INC-CMD'}, sources=CS, approvals=[{**AP[0], 'status': 'FAILED', 'error': FA}], events=E_AGENT + [acc(230, 'T_approve', 'role:operator')], attention=st('c3_cooling.fail#T_approve', None, '승인 전달', 'approval_failed', '승인 전달이 실패함', FA, ['approval_retry', 'approval_discard'])))
WF = '업무 시스템이 응답하지 않아 정비 요청을 등록하지 못했습니다(3번 시도)'
add('거래실패', view('c3_cooling', 'wofail', [*OK_ROWS[:4], ('T_wo', 'PENDING', 160, None, {'log': WF})], values={**CV, **OKV, 'recovered': True}, sources=CS, approvals=AP, events=E_OK + [(150, 'T_wo', 'error', None, 'result', {'friendly': WF, 'message': WF, 'recovery': 'resend_same_approval'})], attention=st('c3_cooling.wofail#T_wo', 'T_wo', '정비 요청 등록', 'pending', '단계가 멈춤', WF, ['effect_retry', 'rework', 'close'], retry_role='role:operator')))
Q = {'text': 'HYD-01의 팬 인버터를 어제 교체했다는 메모가 있습니다. 교체 뒤 시운전까지 마쳤나요?', 'options': ['마쳤습니다', '아직입니다', '모릅니다']}
add('질문', view('c3_cooling', 'ask', [('T_agent', 'IN_PROGRESS', 60, None, {'draft_status': 'HUMAN_ASKED'})], t0=70, values={k: CV[k] for k in ('alert', 'pattern', 'incident')}, sources=CS, events=agent_events('c3_cooling', 'T_agent', 60, 20, 9) + [(18, 'T_agent', 'human_asked', 'ask-1', 'cliagents:claude-code', Q)]))
rejack = copy.deepcopy(INC['INC-CMD']); rejack.update(id='INC-REJ', state='ESCALATED', ack={'result': 'REJECTED', 'reason': 'MODE_MISMATCH', 'reason_text': '현장 제어 모드에서는 원격 명령을 받지 않습니다', 'interlock': 'PASS', 't': T(228)}, history=[*HIST[:2], {'state': 'ESCALATED', 't': T(228), 'note': 'PLC가 명령을 거절함 — 현장 제어 모드에서는 원격 명령을 받지 않습니다'}]); INC['INC-REJ'] = rejack
RF = {**BAD, 'summary': '설비가 명령을 거절했습니다 — 현장 제어 모드에서는 원격 명령을 받지 않습니다', 'values': []}
add('설비거절', view('c3_cooling', 'nack', [*OK_ROWS[:2], ('T_cmd', 'DONE', 230, 228, {}), ('T_reobs', 'DONE', 228, 228, {'output': {'recovered': False}}), ('R_fail', 'DONE', 228, 228, {'output': {'result_report': RF}})], status='COMPLETED', t1=228, values={**CV, **OKV, 'recovered': False, 'result_report': RF, 'incident': 'INC-REJ'}, sources=CS, approvals=AP, events=E_AGENT + [acc(230, 'T_approve', 'role:operator')], end='E_fail', end_label='처리 완료'))
W1 = [('Activity_0ai', 'DONE', 295, 262, {'output': AGENT_OUT}), ('Activity_1ok', 'IN_PROGRESS', 262, None, {}), ('Event_4b', 'IN_PROGRESS', 262, None, DUE)]; S1 = {**{k: None for k in ('asset', 'alert', 'pattern', 'incident')}, 'cause': 'Activity_0ai', 'failure_mode': 'Activity_0ai', 'decision': 'Activity_0ai', 'decision_id': 'Activity_0ai'}
add('학생승인', view('Process_1', 'mine', W1, values=CV, sources=S1, events=agent_events('c3_cooling', 'Activity_0ai', 295, 262)))
# ------------------------------------------------------------------ 구매(두 사람 승인) · 정비 · 교대
BV = {'alert': SPARE, 'pattern': 'SPARE_BELOW_MIN', 'incident': 'INC-B', 'decision_id': 'DEC-BUY', 'decision': {'recommended': 'skill:sop-pur-11', 'order': []}}; BS = {'asset': None, 'alert': None, 'pattern': None, 'incident': None, 'decision': 'A1', 'decision_id': 'A1'}
BO = {'recommended': 'skill:sop-pur-11', 'explanation': DEC['DEC-BUY']['explanation'], 'order': [{'id': o['id'], 'rank': o['rank'], 'name': o['name']} for o in DEC['DEC-BUY']['options']]}
B1 = ('A1', 'DONE', 295, 262, {'output': {'decision': BO, 'decision_id': 'DEC-BUY'}}); EB = agent_events('c3_spare', 'A1', 295, 262)
BAP = lambda *x: [{'step': s, 't': t, 'role': r, 'option': opt('DEC-BUY', 0), 'reason': why} for s, t, r, why in x]
BAV = {'approved_amount': 385, 'approved_qty': 7, 'approved_supplier': 'sup:b', 'approved_supplier_name': 'B-OEM (순정)', 'approved_part_no': 'P-PMP-SEAL', 'approved_unit_price': 55, 'approval': '승인', 'approved_by': 'user:me', 'approved_by_name': '담당자', 'approved_role': 'role:purchasing', 'chosen_option': dict(opt('DEC-BUY', 0), kind='purchase'), 'chosen_skill': 'skill:sop-pur-11', 'chosen_skill_kind': 'purchase'}
WHY1 = '납기 안에 들어오고 불량률이 가장 낮습니다'
add('구매1', view('Process_buy', 'one', [B1, ('A2', 'IN_PROGRESS', 262, None, {})], values=BV, sources=BS, events=EB, asset='HYD-03'))
add('구매2', view('Process_buy', 'two', [B1, ('A2', 'DONE', 262, 200, {'output': {'approval': '승인'}}), ('A3', 'IN_PROGRESS', 200, None, {})], values={**BV, **BAV}, sources=BS, events=EB + [acc(200, 'A2', 'role:purchasing', 'DEC-BUY')], approvals=BAP(('A2', 200, 'role:purchasing', WHY1)), asset='HYD-03'))
PO = {'code': 'PR_CREATE', 'ok': True, 'ref': 'PR-1222-01', 'detail': '발주', 'after': {'lead_d': 5}, 'notice': {'called_at': T(120), 'idempotent': True, 'arguments': {'to': 'supplier@hyd.local, receiving@hyd.local', 'subject': '[발주] P-PMP-SEAL 7개', 'body': '공급사 B-OEM (순정), 금액 385만원, 발주 번호 PR-1222-01'}}}
RW = lambda t, due: (t, 'A5', 'task_working', 'RECEIPT_WAIT', 'result', {'name': '입고 대기', 'purchase_order': 'PR-1222-01', 'plan': {'label': '입고 예정', 'lead_d': 5, 'due_at': due, 'virtual_s': 432000, 'real_s': 60}})
add('입고대기', view('Process_buy', 'wait', [B1, ('A2', 'DONE', 262, 200, {}), ('A3', 'DONE', 200, 121, {}), ('A4', 'DONE', 121, 120, {'output': {'purchase_order': PO}}), ('A5', 'SUBMITTED', 120, None, {})], values={**BV, **BAV, 'approved_role': 'role:purchasing-mgr', 'purchase_order': PO}, sources=BS, events=EB + [acc(200, 'A2', 'role:purchasing', 'DEC-BUY'), acc(121, 'A3', 'role:purchasing-mgr', 'DEC-BUY'), RW(120, T(-60))], approvals=BAP(('A2', 200, 'role:purchasing', WHY1), ('A3', 121, 'role:purchasing-mgr', '전결 금액을 확인했습니다')), asset='HYD-03'))
GR = {'ref': 'GR-1222-01', 'detail': '펌프 축 씰 키트 7개 입고 · 검사 합격', 'after': {'rejected_qty': 0}}
BR = {**rep('입고 완료', '예비품 구매 결과', '펌프 축 씰 키트 7개 입고 · 검사 합격', 'ok', {'purchase_order': 'PR-1222-01', 'goods_receipt': 'GR-1222-01'})}
add('구매끝', view('Process_buy', 'done', [B1, ('A2', 'DONE', 262, 200, {}), ('A3', 'DONE', 200, 121, {}), ('A4', 'DONE', 121, 120, {'output': {'purchase_order': PO}}), ('A5', 'DONE', 120, 60, {'output': {'goods_receipt': GR, 'received': True}}), ('A6', 'DONE', 60, 60, {'output': {'result_report': BR}})], status='COMPLETED', t1=60, values={**BV, **BAV, 'approved_role': 'role:purchasing-mgr', 'purchase_order': PO, 'goods_receipt': GR, 'received': True, 'result_report': BR}, sources=BS, events=EB + [acc(200, 'A2', 'role:purchasing', 'DEC-BUY'), acc(121, 'A3', 'role:purchasing-mgr', 'DEC-BUY'), RW(120, T(60))], approvals=BAP(('A2', 200, 'role:purchasing', WHY1), ('A3', 121, 'role:purchasing-mgr', '전결 금액을 확인했습니다')), asset='HYD-03', end='E1', end_label='처리 완료'))
MV = {'alert': PM, 'pattern': 'PM_DUE', 'incident': 'INC-P', 'cause': 'cause:pump-shaft-seal-wear', 'failure_mode': 'fm:pump-volumetric-efficiency-loss', 'decision_id': 'DEC-PM', 'decision': {'recommended': 'skill:sop-pm-11'}}; MO = {'cause': MV['cause'], 'failure_mode': MV['failure_mode'], 'decision': {'recommended': 'skill:sop-pm-11', 'explanation': DEC['DEC-PM']['explanation'], 'order': [{'id': o['id'], 'rank': o['rank'], 'name': o['name'], 'score': o['score']} for o in DEC['DEC-PM']['options']]}, 'decision_id': 'DEC-PM'}
M1 = ('T_agent', 'DONE', 295, 262, {'output': MO}); EM = agent_events('c3_pm', 'T_agent', 295, 262)
add('정비승인', view('c3_pm', 'mine', [M1, ('T_approve', 'IN_PROGRESS', 262, None, {}), ('B_overdue', 'IN_PROGRESS', 262, None, DUE)], values=MV, sources=CS, events=EM, asset='HYD-02'))
PL = opt('DEC-PM', 0).get('maintenancePlan') or {}
WP = {'code': 'WO_CREATE', 'ok': True, 'ref': 'WO-1222-PM01', 'detail': 'Source-scoped maintenance orders registered', 'after': {'plan': {**PL, 'code': 'WO_CREATE'}, 'orders': [{'id': 'WO-1222-PM01', 'ref': 'WO-1222-PM01', 'asset': 'HYD-02', 'status': '접수됨', 'window_starts_at': (PL.get('window') or {}).get('starts_at')}]}, 'notice': {'called_at': T(199), 'idempotent': True, 'arguments': {'to': 'production@hyd.local', 'subject': '[정비 공지] HYD-02 정비 요청 WO-1222-PM01', 'body': 'HYD-02 정기 정비 안내. 12. 23. 03:28부터 설비를 세웁니다. 설비보전팀장 승인'}}}
MR = rep('정비 요청 등록', 'HYD-02 정기 정비 결과', '정비 요청 WO-1222-PM01 등록 · 생산팀 공지 — Source-scoped maintenance orders registered', 'ok', {'work_order': 'WO-1222-PM01'})
add('정비끝', view('c3_pm', 'done', [M1, ('T_approve', 'DONE', 262, 200, {}), ('T_wo', 'DONE', 200, 199, {'output': {'work_order': WP}}), ('R_ok', 'DONE', 199, 199, {'output': {'result_report': MR}})], status='COMPLETED', t1=199, values={**MV, 'work_order': WP, 'result_report': MR, 'chosen_option': dict(opt('DEC-PM', 0), kind='work_order'), 'approved_by': 'user:me', 'approved_by_name': '담당자', 'approved_role': 'role:maint-mgr'}, sources=CS, approvals=[{'step': 'T_approve', 't': 200, 'role': 'role:maint-mgr', 'option': opt('DEC-PM', 0)}], events=EM + [acc(200, 'T_approve', 'role:maint-mgr', 'DEC-PM')], asset='HYD-02', end='E_ok', end_label='처리 완료'))
HO = json.loads(RUN['handover']['result_file']); HI = {'asset': 'HYD-01', 'shift_label': '주간', 'as_of': '2026-12-22T18:00:00+09:00', 'work_notes': '쿨러 팬을 최대로 돌려 두었음. 필터 교체했다고 들음.'}
HE = [(290, 'A1', 'task_working', 'n1', 'cliagents:claude-code', {'type': 'notice', 'kind': 'reads_differ', 'content': '조회한 값 가운데 정비 요청 수가 지금 값과 다릅니다(업무 DB 조회(ent.work_orders)) 2건 → 1건'})]
add('인계검토', view('Process_shift', 'one', [('A1', 'DONE', 295, 200, {'output': HO}), ('A2', 'IN_PROGRESS', 200, None, {})], values={**HI, **HO}, sources={k: None for k in HI} | {k: 'A1' for k in HO} | {'sender_notes': 'A2', 'sender_decision': 'A2'}, events=HE))
add('보완요청', view('Process_shift', 'two', [('A1', 'DONE', 295, 200, {'output': HO}), ('A2', 'DONE', 200, 150, {'output': {'sender_decision': 'revise', 'sender_notes': '필터 교체는 확인이 안 됐으니 다시 써 와 주세요'}}), ('A1', 'IN_PROGRESS', 150, None, {'generation': 1, 'draft_status': 'STARTED'})], values={**HI, **HO, 'sender_decision': 'revise', 'sender_notes': '필터 교체는 확인이 안 됐으니 다시 써 와 주세요'}, sources={k: None for k in HI} | {k: 'A1' for k in HO} | {'sender_notes': 'A2', 'sender_decision': 'A2'}, events=HE))
# ------------------------------------------------------------------ 승인 차례 · 또 울림 · 명령의 결과 · 다시 하기(instances 의 처리 건 응답)
for _d in ('DEC-COOL', 'DEC-NONE'):
    for _o in DEC[_d]['options']: _o['component'] = '오일 쿨러'
for _o in DEC['DEC-BUY']['options']: _o['kind'] = 'purchase'
def turn(key, step, previous=(), after=None):
    v = V[key]; by = {a['todo_id']: a for a in v['approvals']}; names = {w['id']: w['activity_name'] for w in v['workitems']}; pid = v['instance']['proc_inst_id']
    prev = [{'todo_id': t, 'step': names[t], 'by': 'user:me', 'by_name': '담당자', 'role': a['payload']['role'], 'role_name': ROLES[a['payload']['role']]['name'], 'reason': a['payload']['reason'] or None, 'at': a['created_at'], 'option': a['payload']['option'], 'option_name': a['payload']['plan']['option']['name']} for t, a in ((f'{pid}#{s}', by[f'{pid}#{s}']) for s in previous)]
    v['approval_turn'] = {'todo_id': f'{pid}#{step}', 'nth': len(prev) + 1, 'only_option': prev[-1]['option'] if prev else None, 'previous': prev, 'after': after}
for _v in V.values(): _v['approval_turn'], _v['repeats'] = None, None
turn('승인', 'T_approve', after={'kind': 'steps', 'steps': ['냉각 명령', '정비 요청 등록'], 'measures': True})
turn('구매1', 'A2', after={'kind': 'approval', 'step': '구매팀장 승인', 'role_name': '구매팀장'})
turn('구매2', 'A3', ('A2',), {'kind': 'steps', 'steps': ['발주 등록 · 공급사 메일', '입고 대기 · 검수 · 재고 반영'], 'measures': False})
def variant(key, name, new, fix):
    v = copy.deepcopy(V[key]); old = v['instance']['proc_inst_id']; v = json.loads(json.dumps(v, ensure_ascii=False).replace(old, old.rsplit('.', 1)[0] + '.' + name)); fix(v); V[new] = v; return v
def _w(v, aid): return next(w for w in v['workitems'] if w['activity_id'] == aid)
def _val(v, **kw):
    for k, x in kw.items():
        r = next((r for r in v['instance']['variables_data'] if r['key'] == k), None)
        if r: r['value'] = x
        else: v['instance']['variables_data'].append({'key': k, 'name': k, 'value': x})
# 또 울린 경보
def _again(v): v['repeats'] = v['instance']['repeats'] = {'count': 3, 'last_at': T(40), 'times': [T(180), T(100), T(40)]}
variant('승인', 'again', '또울림', _again)
# 냉각 명령의 결과가 단계의 출력에 온다
for _k in ('정상', '미달', '효과확인', '거래실패'): _w(V[_k], 'T_cmd')['output'] = {'command': {'cmdId': 'CMD-1222-0001-ab42', 'result': 'DONE'}}
_w(V['설비거절'], 'T_cmd')['output'] = {'command': {'cmdId': 'CMD-1222-0001-ab42', 'result': 'REJECTED', 'text': '현장 제어 모드에서는 원격 명령을 받지 않습니다'}}
BLK = '승인 기록이 제때 도착하지 않아 명령을 설비로 보내지 않았습니다'
def _blocked(v):
    _w(v, 'T_cmd')['output'] = {'command': {'cmdId': 'CMD-1222-0001-ab42', 'result': 'BLOCKED', 'text': BLK}}
    r = {**RF, 'outcome': '실행하지 않음', 'summary': '설비 명령이 실행되지 않았습니다', 'template_outcome': '정상', 'cause': {'text': BLK + '.'}, 'incident_note': '설비 명령이 실행되지 않아 책임자 확인으로 넘겼습니다', 'notes': []}
    _val(v, result_report=r); next(w for w in v['workitems'] if w['activity_id'] == 'R_fail')['output'] = {'result_report': r}
variant('설비거절', 'blocked', '명령막힘', _blocked)
# 알릴 사람이 없던 결과 보고 · 효과를 재지 않은 흐름
def _noted(v):
    r = {**REP, 'summary': '팬 최대 운전을 실행했습니다. 알림을 받을 사람이 없습니다: 조장', 'notes': ['알림을 받을 사람이 없습니다: 조장'], 'incident_note': '설비 명령은 실행됐지만 효과는 확인하지 않고 끝났습니다', 'values': [], 'refs': {}, 'notification_count': 0}
    _val(v, result_report=r); _w(v, 'R_ok')['output'] = {'result_report': r}
variant('정상', 'noted', '보고덧붙음', _noted)
# 닿지 못해 쉬었다가 다시 하는 중 · 승인한 내용이 없는 단계가 멈춤
def _retrying(v):
    w = _w(v, 'T_wo'); w.update(status='SUBMITTED', retry=3, due_date=T(-22), log='[Error] ServiceRefused: x; '); v['attention'] = v['instance']['attention'] = None
    v['events'][-1]['data'] = {'name': '잠시 뒤 다시 함', 'friendly': '업무 시스템에 닿지 못했습니다. 30초 뒤 다시 합니다(3번째)', 'raw_error': 'ServiceRefused: x', 'retry': 3, 'next_at': T(-22), 'recovery': 'bounded_retry'}
variant('거래실패', 'retrying', '다시하는중', _retrying)
SR = "'효과 확인' 단계가 세 번 실패해 멈췄습니다 — 설비 값을 읽지 못했습니다. 설비 연결을 확인한 뒤 [이 단계 다시 하기]를 누르세요"
def _step_retry(v):
    w = _w(v, 'T_reobs'); w.update(status='PENDING', log='[Error] ValueError: x; ', due_date=None)
    v['attention'] = v['instance']['attention'] = {'state': 'stuck', 'label': '멈춤 — 사람 조치 필요', 'steps': [{'workitem': w['id'], 'activity': 'T_reobs', 'name': '효과 확인', 'kind': 'pending', 'label': '단계가 멈춤', 'reason': SR, 'actions': ['step_retry', 'rework', 'close'], 'retry_role': None}]}
variant('효과확인', 'steperr', '단계다시', _step_retry)
# 승인은 저장됐고 서버가 지금 조건을 다시 확인하는 중(select 는 저장하면 바로 답한다)
def _checking(v):
    _w(v, 'T_approve').update(status='SUBMITTED', end_date=None); v['workitems'] = [w for w in v['workitems'] if w['activity_id'] != 'T_cmd']
    v['instance']['current_activity_ids'] = ['T_approve']; v['approvals'][0].update(status='PENDING', attempts=0, results=[])
variant('명령', 'checking', '조건확인', _checking)
# 시기를 아무도 정하지 않은 정비(window.undecided)를 고른 승인
_u = copy.deepcopy(DEC['DEC-COOL']); _u['id'] = 'DEC-UND'
for _o in _u['options']:
    if _o['sopId'] == 'SOP-COOL-14':
        _o['window'] = {'undecided': True, 'label': '일정 미정 — 정비 담당자가 정함', 'name': '정지 여부 미확인 · 시기 미정'}; _o['kind'] = 'work_order'
        for _f in _o['forecast']: _f['name'] = '평형 유온(정비하기 전)' if '유온' in _f['name'] else _f['name']
DEC['DEC-UND'] = _u
def _und(v): _val(v, decision_id='DEC-UND'); _w(v, 'T_agent')['output']['decision_id'] = 'DEC-UND'
variant('승인', 'undecided', '시기미정', _und)
# 칸 열쇠가 note 인 폼(받는 흐름이 없는 경보 검토 · 학생이 적은 칸) — 칸 이름은 정의의 글이다
def _memo(v):
    tool = str(_w(v, 'A2')['tool']).split(':')[-1]; v['definition'] = copy.deepcopy(v['definition'])
    v['definition']['forms'][tool] = {'fields_json': [{'key': 'note', 'text': '확인한 것과 한 일', 'type': 'textarea', 'required': True}]}
variant('인계검토', 'memo', '메모칸', _memo)


# ------------------------------------------------------------------ 화면이 말하는 서버
PATTERNS = [{'id': 'p1', 'code': 'COOLER_DEGRADATION', 'name': '쿨러 성능 저하', 'failureModes': ['쿨러 냉각 성능 상실']}, {'id': 'p2', 'code': 'PM_DUE', 'name': '정기 정비 도래'}, {'id': 'p3', 'code': 'SPARE_BELOW_MIN', 'name': '예비품 재고 기준 이탈'}]
AGENTS = [{'id': i, 'name': n, 'kind': 'agent', 'goal': g, 'tools': t, 'skills': ['cooling-emergency-response']} for i, n, g, t in (('agent:cooling', '냉각 긴급 대응 에이전트', '쿨러 성능 저하 경보의 원인을 진단하고, 냉각 조치 후보를 비교해 추천안을 냅니다.', ['neo4j', 'hyd-dmn', 'enterprise']), ('agent:pm-plan', '정기 정비 계획 에이전트', '언제 정비할지 제안합니다.', ['neo4j', 'hyd-dmn']), ('agent:spare-buy', '예비품 구매 에이전트', '발주안을 냅니다.', ['hyd-dmn']), ('agent:handover', '교대 인수인계 에이전트', '인계안을 씁니다.', ['enterprise']))]
NOTES = [{'id': 'n1', 'type': 'task_assigned', 'title': '운전원 승인', 'description': '냉각 긴급 대응 HYD-01 · 승인 · 입력을 기다립니다', 'is_read': False, 'created_at': T(260), 'link': '#/instances/c3_cooling.mine/task/c3_cooling.mine%23T_approve'},
         {'id': 'n2', 'type': 'process_notice', 'title': 'HYD-01 냉각 조치 승인 지연', 'description': '승인 지연: 승인 대기 중 — 경보 ALT-hyd01-0007-cc92. 승인하거나 반려할 때까지 기다립니다', 'is_read': False, 'created_at': T(200), 'link': '#/instances/c3_cooling.mine'},
         {'id': 'n3', 'type': 'instance_completed', 'title': '냉각 긴급 대응 HYD-01 처리 완료', 'description': '처리 건이 끝났습니다', 'is_read': True, 'created_at': T(159), 'link': '#/instances/c3_cooling.ok'},
         {'id': 'n4', 'type': 'process_notice', 'title': 'HYD-01 긴급 대응 결과', 'description': '미달: 효과 확인(15분) 기준 미달 — 담당자 승인', 'is_read': True, 'created_at': T(159), 'link': '#/instances/c3_cooling.bad'},
         {'id': 'n5', 'type': 'workitem_bpm', 'title': '냉각 긴급 대응 HYD-01 — AI가 묻습니다', 'description': 'x', 'is_read': True, 'created_at': T(18), 'link': '#/instances/c3_cooling.ask'}]
class World:
    """브라우저 한 장이 말하는 서버: view = 고른 처리 건(V 의 장면), others = 목록에 함께 있을 장면, rows = 목록에만 있는 줄, extra = {길: 답}, down = 흐름 엔진이 답하지 않음, sent = 화면이 보낸 요청."""
    def __init__(s, key):
        s.key = key; s.view = copy.deepcopy(V[key]) if key in V else None; s.down = False; s.sent = []; s.extra = {}; s.others = []; s.rows = []
        # 시각은 이 파일을 읽은 때(NOW)를 기준으로 센다. 시험 묶음이 길면 앞날로 둔 기한이 그 시험 차례에는 지나 있으므로, 남은 기한은 화면을 여는 지금부터 다시 센다(17분짜리 묶음에서 「2분 늦음」이 나왔다)
        for w in (s.view or {}).get('workitems') or []:
            if w.get('due_date') and w['due_date'] > T(0): w['due_date'] = (datetime.fromisoformat(w['due_date']) + (datetime.now(timezone.utc) - NOW)).isoformat().replace('+00:00', 'Z')
    def views(s): return [s.view] + [V[k] for k in s.others if V[k]['instance']['proc_inst_id'] != s.view['instance']['proc_inst_id']] if s.view else []
    def todo(s): return [w for v in s.views() for w in v['workitems'] if w['status'] == 'IN_PROGRESS' and v['instance']['status'] == 'RUNNING']
    def answer(s, route):
        u = urlparse(route.request.url); path, q, m = u.path, parse_qs(u.query), route.request.method
        if not path.startswith('/svc/'):
            f = WWW / (path.lstrip('/') or 'index.html')
            return route.fulfill(body=f.read_bytes(), content_type=mimetypes.guess_type(f.name)[0] or 'text/plain') if f.is_file() else route.fulfill(status=404, body='')
        api = unquote(path.split('/api/', 1)[1]) if '/api/' in path else ''; J = lambda b, st=200: route.fulfill(status=st, content_type='application/json', body=json.dumps(b, ensure_ascii=False))
        if path.endswith('/stream'): return route.fulfill(status=200, content_type='text/event-stream', body='retry: 600000\n\n') if api.startswith('events') else route.abort()
        if 'plant-sim' in path: return J({'t': T(0), 'units': {a: {'asset': a, 'status': {'state': 'RUN', 'mode': 'REMOTE_AUTO'}, 'tags': {'TS1': 53.4 if a == 'HYD-01' else 48.1, 'CE': 46.2, 'PS1': 181.9, 'FS1': 9, 'VS1': .59, 'LOAD': 90, 'LoadSP': 90, 'FanSpeedSP': 60, 'FAN_SP': 60}, 'mode': 'REMOTE_AUTO', 'state': 'RUN', 'faults': []} for a in ('HYD-01', 'HYD-02', 'HYD-03')}, 'time_scale': 20, 'ok': True})
        if 'ontology/patterns' in api: return J(PATTERNS)
        if '/svc/process/' not in path: return J({} if 'graph' in api or not api else [])
        if s.down: return J({'detail': '흐름 엔진이 켜지는 중입니다'}, 503)
        if m == 'POST':
            s.sent.append((api, route.request.post_data)); return J(s.extra.get(api, {}))
        if api in s.extra: return J(s.extra[api])
        vs = s.views()
        if api == 'process/mode': return J({'mode': 'bpmn'})
        if api == 'instances': return J(list_page([{**v['instance'], 'kind': 'case'} for v in vs] + s.rows, q))
        if api.startswith('instances/'):
            pid = api.split('/')[1]; v = next((v for v in vs if v['instance']['proc_inst_id'] == pid), None); tail = api.split('/')[2:]
            return J(v) if v and not tail else J({'detail': '없음'}, 404)
        if api.startswith('process/definitions/'): return J(DEF[api.split('/')[2]])
        if api == 'todolist': pid = (q.get('proc_inst_id') or [None])[0]; return J([w for w in s.todo() if not pid or w['proc_inst_id'] == pid])
        if api.startswith('todolist/'):
            wid = api.split('/')[1]; v, w = next(((v, w) for v in vs for w in v['workitems'] if w['id'] == wid), (None, None))
            if not w: return J({'detail': '없음'}, 404)
            a = next((x for x in v['definition']['activities'] if x['id'] == w['activity_id']), {}); vals = {r['key']: r['value'] for r in v['instance']['variables_data']}; form = (v['definition'].get('forms') or {}).get(str(w.get('tool') or '').split(':')[-1])
            return J({**w, 'inputs': {k: vals.get(k) for k in a.get('inputData') or []}, 'events': [e for e in v['events'] if e['todo_id'] == wid], 'form': form, 'description': a.get('description') if a.get('description') != a.get('name') else ''})
        if api.startswith('decisions/'): return J(DEC[api.split('/')[1]])
        if api.startswith('incidents/'): return J(INC.get(api.split('/')[1]) or {'id': api.split('/')[1], 'state': 'APPROVED_EXECUTING', 'history': [], 'cleared': False})
        if api == 'inbox/users': return J([{'id': 'user:me', 'name': '담당자', 'roles': ['role:operator', 'role:maint-mgr', 'role:purchasing', 'role:purchasing-mgr', 'role:shift-out', 'role:shift-in']}])
        if api == 'inbox/notifications': return J(NOTES)
        if api.endswith('unread-count'): return J({'unread': 2})
        if api == 'agents': return J(AGENTS)
        if api == 'skills': return J([{'skill_name': 'cooling-emergency-response', 'title': '냉각 긴급 대응'}, {'skill_name': 'hyd-course-skills:cooling-emergency-response', 'title': '냉각 긴급 대응'}])
        if api == 'course-access': return J({'phase': 'course', 'rows': [], 'reasons': {}, 'model': {}})
        if api.startswith('flows/') and api.endswith('/bpmn'): return J({'detail': '그림 없음'}, 404)
        return J([] if api in ('incidents', 'flows', 'graph-projections', 'source-events') else {})
def opened(p, w, step=None, tab=None):
    """그 처리 건을 연다. step 을 주면 그 단계의 옆 판(tab 보기)까지."""
    pid = w.view['instance']['proc_inst_id']; p.evaluate("id => location.hash = '#/instances/' + id", pid)
    p.wait_for_function("id => window.hydInstances && hydInstances.I.view && hydInstances.I.view.instance.proc_inst_id === id && document.querySelectorAll('#instRecord .step').length > 0", arg=pid, timeout=20000); p.wait_for_timeout(700)
    if step: p.evaluate("([k, t]) => hydInstances.I.record.openSheet(k, t)", [step if step == 'start' or step.startswith('act:') else f'{pid}#{step}', tab or '']); p.wait_for_selector('dialog.sheet[open]', timeout=6000); p.wait_for_timeout(500)
# 처리 건이 많은 PC: 끝난 사건 130건 · 진행 중 60건 · 질문 80건
def many(p, w):
    row = lambda i, k, st: {'proc_inst_id': f'{k}{st[0]}.{i:03}', 'proc_inst_name': ('냉각 긴급 대응 HYD-0' + str(i % 3 + 1)) if k == 'case' else '질문 확인', 'proc_def_id': 'c3_cooling' if k == 'case' else 'ask_agent', 'proc_def_version': DEF['c3_cooling']['version'], 'status': st, 'start_date': T(4000 + i * 700), 'end_date': None, 'kind': k, 'current_activity_ids': ['T_agent'] if st == 'RUNNING' else [], 'variables_data': [{'key': 'result_report', 'value': {'outcome': '정상', 'level': 'ok', 'verdict': 'ok'}}] if st != 'RUNNING' else [], 'attention': None, 'end_label': '처리 완료', 'end_event': 'E'}
    w.rows = [row(i, 'case', 'COMPLETED') for i in range(130)] + [row(i, 'case', 'RUNNING') for i in range(60)] + [row(i, 'job', 'COMPLETED') for i in range(80)]
# 실시간 연결의 대역: 열린 채로 둔다(응답이 끝나는 대역은 「끊겼습니다」를 띄운다). window.__es 로 끊김 · 새 기록을 일으킨다
ES = "window.__es = []; window.EventSource = class { constructor(u) { this.url = u; this.readyState = 0; this.l = {}; __es.push(this); setTimeout(() => { if (this.readyState === 2) return; this.readyState = 1; this.onopen && this.onopen(); }, 30); } addEventListener(k, f) { this.l[k] = f; } close() { this.readyState = 2; } }; EventSource.CLOSED = 2; EventSource.OPEN = 1; EventSource.CONNECTING = 0;"
