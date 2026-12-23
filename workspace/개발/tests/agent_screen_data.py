"""에이전트 · 스킬 · 도구 연결 · 질문하기 화면의 응답 예시(꼴은 agents_api · agent_authoring_api · mcp_api · mcp_registry · ask 의 것). 쓰기는 메모리에 반영한다."""
import json
import re
from urllib.parse import unquote

T = '2026-12-23T12:40:00+00:00'
SERVERS = [('neo4j', '지식 그래프', 2), ('hyd-dmn', '판단 서비스', 17), ('enterprise', '업무 자료 (생산 · 구매 · 정비)', 14), ('enterprise-maint', '정비 업무 자료', 4), ('enterprise-scm', '구매 업무 자료', 3)]
SKILL = '---\nname: cooling-emergency-response\ndescription: 쿨러 성능 저하 경보의 원인을 진단하고 냉각 조치를 비교한다\n---\n\n# 냉각 긴급 대응\n\n## 절차\n\n1. 어떤 경보가 들어왔는지 읽는다.\n2. `diagnose`로 가장 유력한 원인을 찾는다.\n3. 필요하면 생산 오더에서 납기를 확인한다.\n4. `evaluate_cards`로 조치 후보를 비교한다.\n5. `submit_decision`으로 추천안을 낸다.\n\n## 하지 않는 일\n\n- 승인 전에 설비 명령을 내지 않는다.\n- 읽지 못한 값을 0으로 적지 않는다.\n'
def agent(i, n, goal, tools, skills, origin='seed', steps=()): return {'id': i, 'name': n, 'kind': 'agent', 'origin': origin, 'editable': origin == 'user', 'role': 'AI 에이전트', 'goal': goal, 'persona': '근거를 먼저 말하고 짧게 쓴다', 'model': None, 'tools': tools, 'skills': skills, 'work_rules': '', 'steps': list(steps)}
class Extra:
    def __init__(self, servers=None):
        st = {'definition_id': 'c3_cooling', 'definition_name': '냉각 긴급 대응', 'activity_id': 'T_agent', 'name': '원인 진단 · 냉각 조치 제안', 'version': '1', 'assigned': False}
        self.agents = [agent('agent:cooling', '냉각 긴급 대응 에이전트', '쿨러 성능 저하 경보의 원인을 진단하고, 냉각 조치 후보를 규정과 성과로 비교해 추천안을 냅니다.', ['neo4j', 'hyd-dmn', 'enterprise'], ['cooling-emergency-response'], steps=[st]), agent('agent:handover', '교대 인수인계 에이전트', '작업 메모 · 설비 · 열린 정비 요청을 대조해 다음 근무자가 확인할 일을 씁니다.', ['neo4j', 'enterprise'], ['shift-handover-review']),
                       agent('agent:u-1', '내 점검 에이전트', '점검 기록을 읽고 다음 점검을 정합니다.', ['my-old-server'], [], 'user')]
        self.skills = [{'skill_name': 'cooling-emergency-response', 'title': '냉각 긴급 대응', 'description': '쿨러 성능 저하 경보의 원인을 진단하고 냉각 조치를 비교한다', 'origin': 'seed', 'content': SKILL, 'updated_at': T}, {'skill_name': 'shift-handover-review', 'title': '교대 인수인계 검토', 'description': '작업 메모를 설비 상태와 맞춰 보고 인계할 일을 가린다', 'origin': 'seed', 'content': SKILL, 'updated_at': T}, {'skill_name': 'my-check', 'title': '내 점검 요령', 'description': '점검 기록에서 빠진 것을 찾는다', 'origin': 'user', 'content': SKILL.replace('cooling-emergency-response', 'my-check'), 'updated_at': T}]
        self.down = set(); self.ask, self.history = None, []; self.servers = [s[0] for s in SERVERS] + list(servers or [])
    def _skills(self, a): return [{'skill_name': s, 'title': next((k['title'] for k in self.skills if k['skill_name'] == s), s), 'found': True} for s in a['skills']]
    def _server(self, n):
        name = dict((s[0], s[1]) for s in SERVERS).get(n, '내 설비 자료'); mine = n not in [s[0] for s in SERVERS]
        return {'name': n, 'description': name, 'transport': 'streamable_http', 'url': f'http://{n}:8000/mcp', 'headers': {'Authorization': '********'} if mine else {}, 'origin': 'user' if mine else 'seed', 'editable': mine, 'selectable': True, 'reason': '', 'config_error': '', 'check': {'status': 'ok', 'checked_at': T},
                'agents': [{'id': a['id'], 'name': a['name']} for a in self.agents if n in a['tools']], 'tasks': [{'definition': 'c3_cooling', 'definition_name': '냉각 긴급 대응', 'activity_name': '원인 진단 · 냉각 조치 제안'}] if n == 'hyd-dmn' else [], 'flow_steps': [], 'read_confirmed': []}
    def __call__(self, path, m, body, q):
        p = path.split('/svc/process', 1)[-1]
        if p == '/api/agents' and m == 'GET': return 200, [dict(a, skills=self._skills(a)) for a in self.agents] + [{'id': 'sys:scada', 'name': 'SCADA', 'kind': 'system', 'origin': 'seed', 'editable': False, 'role': '', 'goal': '승인한 명령을 설비에 보낸다', 'tools': [], 'skills': [], 'steps': []}]
        if p == '/api/agents' and m == 'POST': a = agent(f'agent:u-{len(self.agents)}', body['name'], body['goal'], body['tools'], body['skills'], 'user'); self.agents.append(a); return 200, dict(a, username=a['name'])
        x = re.fullmatch(r'/api/agents/([^/]+)', p)
        if x:
            a = next((a for a in self.agents if a['id'] == unquote(x[1])), None)
            if not a: return 404, {'detail': '없습니다'}
            if m == 'PUT': a.update(name=body['name'], goal=body['goal'], tools=body['tools'], skills=body['skills'], persona=body['persona']); return 200, dict(a, username=a['name'])
            return 200, dict(a, skills=self._skills(a), tools=[{'name': n, 'registered': n in self.servers, 'description': ''} for n in a['tools']], work_rules_detail=None, run={'steps': [], 'instructions': '', 'servers_registered': []})
        if p == '/api/skills' and m == 'GET': return 200, [dict(s, agents=[{'id': a['id'], 'name': a['name']} for a in self.agents if s['skill_name'] in a['skills']]) for s in self.skills]
        x = re.fullmatch(r'/api/skills/([^/]+)', p)
        if x and m == 'GET': s = next(s for s in self.skills if s['skill_name'] == x[1]); return 200, dict(s, agents=[{'id': a['id'], 'name': a['name']} for a in self.agents if s['skill_name'] in a['skills']], steps=[{'definition_id': 'c3_cooling', 'definition_name': '냉각 긴급 대응', 'name': '원인 진단 · 냉각 조치 제안', 'version': '1'}] if s['origin'] == 'seed' else [])
        if p == '/api/agent-authoring/options': return 200, {'servers': [{'name': n, 'description': dict((s[0], s[1]) for s in SERVERS).get(n, '내 설비 자료'), 'selectable': True, 'reason': ''} for n in self.servers], 'skills': [{k: s[k] for k in ('skill_name', 'title', 'origin')} for s in self.skills], 'models': [], 'work_rules': [{'key': 'safe', 'label': '안전 우선 규칙', 'content': '## 안전 우선\n\n- 승인 전에는 조회와 계산만 한다.'}]}
        if p == '/api/agent-assignments' and m == 'GET': return 200, {'steps': [{'definition_id': 'Process_1', 'definition_name': '쿨러 경보 처리', 'activity_id': 'Activity_0ai', 'name': '원인 진단 · 조치 제안', 'version': '1', 'default_agents': ['agent:cooling'], 'default_names': ['냉각 긴급 대응 에이전트'], 'assigned': None}, {'definition_id': 'c3_cooling', 'definition_name': '냉각 긴급 대응', 'activity_id': 'T_agent', 'name': '원인 진단 · 냉각 조치 제안', 'version': '1', 'default_agents': ['agent:cooling'], 'default_names': ['냉각 긴급 대응 에이전트'], 'assigned': None}],
            'roles': [{'id': 'role:operator', 'name': '운전원', 'origin': 'seed', 'members': ['user:me']}, {'id': 'role:u-lead', 'name': '조장', 'origin': 'user', 'members': ['user:me']}], 'people': [], 'orphans': [], 'agents': [{'id': a['id'], 'name': a['name'], 'origin': a['origin']} for a in self.agents]}
        if p == '/api/agent-assignments' and m == 'PUT': return 409, {'detail': '「내 점검 에이전트」는 저장된 답이 없어 수업에서는 이 단계를 맡을 수 없습니다. 냉각 긴급 대응 에이전트를 고르세요.'}
        if p == '/api/mcp/servers' and m == 'GET': return 200, {'servers': [self._server(n) for n in self.servers], 'list_timeout_s': 8}
        if p == '/api/mcp/servers' and m == 'POST': self.servers.append(body['name']); return 200, {'check': {'status': 'ok', 'tools': [], 'elapsed_ms': 40}, 'gate': {'read_tools': []}, 'warnings': []}
        x = re.fullmatch(r'/api/mcp/servers/([^/]+)/tools', p)
        if x:
            if x[1] in self.down: return 200, {'status': 'failed', 'error': '주소에서 응답이 없습니다. 서버를 켰는지 확인하세요', 'error_kind': 'down', 'tools': [], 'checked_at': T}
            f = {'type': 'object', 'required': ['asset'], 'properties': {'asset': {'type': 'string', 'description': '설비 코드 (HYD-01 · HYD-02 · HYD-03)'}, 'section': {'type': 'string', 'enum': ['nodes', 'relationships']}, 'limit': {'type': 'integer', 'default': 50}, 'filter': {'type': 'object'}}}
            tool = lambda n, ok=True: {'name': n, 'description': '서버가 준 설명', 'input_schema': f, 'callable': ok, 'confirmable': False, 'refuse_reason': '' if ok else '서버가 이 도구를 쓰기 도구로 표시했습니다. 포털의 써 보기에서는 쓰기 도구를 부르지 않습니다'}
            return 200, {'status': 'ok', 'tools': [tool('diagnose'), tool('submit_decision', False)] if x[1] == 'hyd-dmn' else [tool('maintenance_history')], 'elapsed_ms': 35, 'checked_at': T, 'server_info': {'name': x[1]}}
        if p.endswith('/call'): return 200, {'result': {'is_error': False, 'truncated': False, 'size_chars': 812, 'text': json.dumps({'records': [{'date': '2026-11-02', 'task': '쿨러 핀 세척', 'result': '정상', 'work_order': 'WO-1102-A1'}, {'date': '2026-08-14', 'task': '팬 모터 점검', 'result': '이상 없음', 'work_order': 'WO-0814-C3'}], 'asset': 'HYD-01'}, ensure_ascii=False)}, 'elapsed_ms': 48, 'arguments': body['arguments']}
        if p == '/api/mcp/secrets': return 200, {'secrets': [], 'rule': ''}
        if p == '/api/ask/status': return 200, {'ready': True, 'reason': '', 'default': 'sys:agent', 'agents': [{'id': 'sys:agent', 'name': '인공지능 에이전트', 'default': True, 'mine': False, 'goal': '경보의 원인을 진단한다', 'role': '', 'servers': ['neo4j', 'enterprise', 'hyd-dmn'], 'skills': [], 'left_out': []}], 'worker': {'ai_mode': 'live', 'replay_questions': []}}
        if p == '/api/ask': 
            if m == 'POST': return 200, self.ask
            return 200, self.history
        if p.startswith('/api/ask/'): return (503, {'detail': '흐름 엔진에 연결할 수 없습니다'}) if 'ask' in self.down else (200, self.ask)
        return None
CAUSES = [{'원인': '쿨러 핀 오염', '사전확률': 0.55, '증거': '최근 30초 냉각 효율 평균 저하', '기준': '0.6 미만'}, {'원인': '주변 온도 상승', '사전확률': 0.25, '증거': '외기 온도 상승', '기준': '35℃ 초과'}, {'원인': '팬 구동 불량', '사전확률': 0.2, '증거': '팬 진동 평균 상승', '기준': '0.7 초과'}]
def answered(state='done', **k):
    call = lambda n, t: {'id': n, 'tool': t, 'raw_tool': 'mcp__' + t.replace('/', '__'), 'data': True, 'running': False, 'ok': True, 'started': T}
    v = {'id': 'ask_agent.q1', 'question': '1호기에 쿨러 성능 저하 경보가 뜨면 원인 후보마다 뭘 확인해야 하나요? 지금 1호기에서는 그 값이 얼마인가요?', 'state': state, 'message': '', 'agent': {'id': 'sys:agent', 'name': '인공지능 에이전트'}, 'asked_by': '담당자', 'started': T, 'workitem': 'w1', 'tool_calls': [call('a', 'neo4j/read_neo4j_cypher'), call('b', 'hyd-dmn/timeseries_query')], 'link': '#/instances/ask_agent.q1/task/w1',
         'result': {'kind': 'answered', 'verified': 2, 'queried': 4, 'note': None, 'answer_check': {'status': 'missing', 'note': '조회 결과에서 찾지 못한 수치·ID가 있습니다. 에이전트가 계산하거나 단위를 바꾼 값인지, 잘못 옮긴 값인지 확인하세요', 'missing': ['3']},
            'answer': '원인 후보는 **세 가지**이고, 지금 1호기에서 기준을 벗어난 것은 **쿨러 핀 오염** 하나입니다.\n\n| 원인 후보 | 확인할 값 | 지금 값 | 기준 |\n|---|---|---|---|\n| 쿨러 핀 오염 | 냉각 효율 30초 평균 | 0.48 | 0.6 미만이면 의심 |\n| 주변 온도 상승 | 외기 온도 | 22.1℃ | 35℃ 초과면 의심 |\n| 팬 구동 불량 | 팬 진동 평균 | 0.52 mm/s | 0.7 초과면 의심 |\n\n냉각 효율이 기준보다 낮으니 쿨러 핀부터 확인하세요.',
            'evidence': [{'tool': 'mcp__neo4j__read_neo4j_cypher', 'verified': True, 'call': 'a', 'query': "MATCH (p:AnomalyPattern {code:'COOLER_DEGRADATION'})<-[:INDICATED_BY]-(c:Cause)-[:HAS_EVIDENCE]->(e:Evidence)\nRETURN c.name AS 원인, c.prior AS 사전확률, e.name AS 증거, e.threshold AS 기준", 'result': '원인 후보는 쿨러 핀 오염, 주변 온도 상승, 팬 구동 불량 셋이고 저마다 확인할 증거와 기준이 하나씩 있다', 'actual_result': json.dumps(CAUSES, ensure_ascii=False), 'result_check': {'status': 'ok', 'note': '수치·ID를 조회 결과와 대조했습니다', 'missing': []}},
                         {'tool': 'mcp__hyd-dmn__timeseries_query', 'verified': True, 'call': 'b', 'query': "SELECT tag, avg(value) FROM public.tag_1s WHERE asset='HYD-01' AND ts > now() - interval '30 seconds' GROUP BY tag", 'result': '냉각 효율 평균 0.48, 외기 온도 22.1, 팬 진동 0.52', 'actual_result': json.dumps([{'tag': 'CE', 'avg': 0.4813}, {'tag': 'TA', 'avg': 22.08}, {'tag': 'VS1', 'avg': 0.5204}]), 'result_check': {'status': 'ok', 'note': '수치·ID를 조회 결과와 대조했습니다', 'missing': []}},
                         {'tool': 'mcp__enterprise__maintenance_history', 'verified': False, 'call': None, 'query': {'asset': 'HYD-01'}, 'result': '최근 쿨러 핀 세척은 11월 2일', 'actual_result': None, 'result_check': None}]}}
    return dict(v, **k)
