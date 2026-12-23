"""흐름 화면이 부르는 포털 서버를 업무 DB · 컨테이너 없이 띄운다 — 학생이 그림을 넣고 정하고 등록하고 배포하는 길을 몇 초 안에 잰다.

실제 코드: 길(flows_api · flow_deploy)과 수업 경계의 문지기(course_policy), 그림 검사(bpmn_import), 배포 · 되돌리기 · 판본 비교(instances.InstanceRuntime).
대신하는 것: 업무 DB 자리 둘 — Repo(정의 · 배포 · 사용자 · 단계별 담당)와 MemoryStore(가져온 그림 · 등록한 판본). 실제 DB 로는 test_flows_api · test_bpmn_store ·
test_flow_deploy 가 잰다. 처리 건이 도는 것은 여기 없다(엔진은 memory_world, 화면은 case_world)."""
import json
import re
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from conftest import DEFINITIONS, SEED, TENANT
from procsvc import bpmn_import, bpmn_store, course_policy, flow_deploy, flows_api, instances, mcp_dependencies, procdb

ME = 'user:me'


def seed_users():
    """시드(it/supabase/seed.sql)의 사용자 표 — 역할 · 에이전트의 이름을 시험이 따로 적어 두지 않는다. 교대 에이전트는 마이그레이션 000066 이 넣는 것이라 여기서 더한다."""
    none = lambda x: None if x == 'null' else x.strip("'")
    columns, users = ('id', 'email', 'username', 'role', 'is_agent', 'agent_type', 'goal', 'tools', 'tenant_id'), []
    block = SEED.read_text(encoding='utf8').split(f"insert into public.users ({', '.join(columns)}) values", 1)[1].split('on conflict', 1)[0]
    for row in re.findall(r"^\s*\(('(?:role|sys|agent):.*)\)[,\s]*(?:--.*)?$", re.sub(r",\n\s+(?=')", ', ', block), re.M):
        users.append(dict(zip(columns, (none(c.strip()) for c in re.findall(r"'(?:[^']|'')*'|[^,\s][^,]*", row)))))
    for u in users:
        u['is_agent'] = u['is_agent'] == 'true'
    users.append({'id': 'agent:handover', 'username': '교대 인수인계 에이전트', 'role': 'agent', 'is_agent': True, 'agent_type': 'agent', 'goal': '교대 인계안을 씁니다',
                  'tools': 'neo4j,enterprise,hyd-dmn', 'tenant_id': TENANT})
    users.append({'id': ME, 'username': '담당자', 'role': 'manager', 'is_agent': False, 'agent_type': None, 'goal': None, 'tools': None, 'tenant_id': TENANT})
    missing = {'role:operator', 'role:prod-mgr', 'role:purchasing', 'sys:agent', 'agent:cooling', 'agent:pm-plan', 'agent:spare-buy'} - {u['id'] for u in users}
    assert not missing, f'시드에서 읽지 못한 사용자: {missing}'
    return users


class Repo:
    """procdb.PgRepo 자리. versions = {(흐름, 판본): 정의 …}, heads = 흐름마다 지금 운영 판본, deploys = 배포 기록."""

    def __init__(self):
        self.versions, self.used, self.heads, self.deploys, self.drafts, self.users = {}, {}, {}, [], {}, seed_users()
        self.agent_map, self.running, self._now = {}, [], datetime(2026, 12, 23, 12, 52, tzinfo=timezone.utc)      # 화면에는 21:52

    def now(self):
        self._now += timedelta(seconds=20)
        return self._now.isoformat()

    # ---- 사용자 · 단계별 담당 · 처리 건
    def list_users(self, ids=None, tenant_id=TENANT):
        return [dict(u) for u in self.users if ids is None or u['id'] in ids]

    def list_role_members(self, tenant_id=TENANT, role_id=None):
        return [{'role_id': u['id'], 'user_id': ME} for u in self.users if u['id'].startswith('role:') and role_id in (None, u['id'])]

    def remove_agent(self, tenant_id, agent_id):
        self.users.remove(next(u for u in self.users if u['id'] == agent_id))

    def list_agent_map(self, *args, **kwargs):
        return []

    def put_agent_map(self, row):
        self.agent_map[(row['proc_def_id'], row['activity_id'])] = row['agent_id']

    def list_instances(self, status=None, limit=None, tenant_id=TENANT):
        return self.running

    def list_workitems(self, **where):
        return []

    # ---- 정의 · 판본
    def _row(self, did, version):
        v = self.versions[(did, version)]
        return {'id': did, 'prod_version': version, 'name': v['definition'].get('processDefinitionName'), 'definition': v['definition'], 'registered_at': v['at'], 'message': v['message']}

    def get_proc_def(self, did, tenant_id=TENANT, *, version=None):
        if version is not None:
            return self._row(did, version) if (did, version) in self.versions else None
        head = self.heads.get(did)
        return head and {'id': did, 'name': head['name'], 'definition': head['definition'], 'prod_version': head['prod'], 'owner': head['owner'], 'origin': head['origin'], 'bpmn': head.get('bpmn')}

    def list_definitions(self, tenant_id=TENANT):
        number = lambda version: [int(n) for n in re.findall(r'\d+', version)]
        return [self._row(*key) for key in sorted(self.versions, key=lambda k: (k[0], number(k[1])))]

    def registered_versions(self, tenant_id=TENANT):
        return list(self.versions)

    # ---- 배포
    def deployed_version(self, did, tenant_id=TENANT):
        return (self.heads.get(did) or {}).get('prod')

    def list_deployments(self, did, tenant_id=TENANT, limit=50):
        return [dict(d) for d in reversed(self.deploys) if d['proc_def_id'] == did][:limit]

    def record_deployment(self, did, version, tenant_id=TENANT, *, action, actor, reason, class_flow=False):
        row = {'id': len(self.deploys) + 1, 'proc_def_id': did, 'version': version, 'previous_version': self.heads[did]['prod'], 'action': action, 'actor': actor, 'reason': reason, 'created_at': self.now()}
        self.deploys.append(row)
        self.heads[did].update(prod=version, owner=procdb.CLASS_OWNER if class_flow else None)
        return dict(row, class_flow=class_flow)

    def clear_deployment(self, did, tenant_id=TENANT, *, actor, reason):
        if not self.deployed_version(did):
            raise LookupError(f'배포된 판본이 없는 정의입니다: {did}')
        return self.record_deployment(did, None, action='withdraw', actor=actor, reason=reason)

    def withdrawn_flows(self, tenant_id=TENANT):
        last = {d['proc_def_id']: d['action'] for d in self.deploys}
        return [did for did, action in last.items() if action == 'withdraw']

    def deployed_heads(self, tenant_id=TENANT):
        last = {d['proc_def_id']: d for d in self.deploys}
        rows = [(last[did], {'id': did, 'prod_version': h['prod'], 'deployed_at': last[did]['created_at'], 'last_action': last[did]['action'], 'deployed_by': last[did]['actor'],
                             'class_flow': h['owner'] == procdb.CLASS_OWNER}) for did, h in self.heads.items() if h['prod']]
        return [row for d, row in sorted(rows, key=lambda x: -x[0]['id'])]

    def projection_status(self, *args):
        return {'pending': 0}


class MemoryStore(bpmn_store.FlowStore):
    """bpmn_store.FlowStore 자리 — 같은 이름 · 같은 응답 꼴. 판본 번호는 실제처럼 지운 뒤에도 다시 쓰지 않는다."""

    def is_protected(self, did):
        return any(d == did and v['origin'] != 'user' for (d, _), v in self.repo.versions.items())

    def get_draft(self, did):
        return deepcopy(self.repo.drafts.get(did))

    def drafts(self):
        return [deepcopy(d) for _, d in sorted(self.repo.drafts.items())]

    def save_draft(self, did, bpmn, file_name, mapping):
        self.repo.drafts[did] = {'proc_def_id': did, 'bpmn': bpmn, 'file_name': file_name}
        return self.save_mapping(did, mapping)

    def save_mapping(self, did, mapping):
        if did not in self.repo.drafts:
            raise KeyError(bpmn_store.NO_DRAFT)
        self.repo.drafts[did].update(mapping=json.loads(json.dumps(mapping)), updated_at=self.repo.now())
        return self.repo.drafts[did]['updated_at']

    def _mine(self, did=None):
        return [(d, version, row) for (d, version), row in self.repo.versions.items() if row['origin'] == 'user' and did in (None, d)]

    def versions(self, did=None):
        return [{'id': d, 'version': v, 'name': x['definition'].get('processDefinitionName'), 'registered_at': x['at'], 'file_name': x['message']} for d, v, x in self._mine(did)]

    def last_imports(self):
        return {d: {'version': v, 'sha256': (x['definition'].get('bpmnImport') or {}).get('sha256'), 'mapping': deepcopy((x['definition'].get('bpmnImport') or {}).get('mapping'))} for d, v, x in self._mine()}

    def next_version(self, did):
        return bpmn_store.next_version(self.repo.used.get(did, []))

    def register(self, raw, bpmn, file_name, *, origin='user'):
        did = raw['processDefinitionId']
        raw = json.loads(json.dumps(dict(raw, version=self.next_version(did) if origin == 'user' else raw['version'])))
        self.repo.used.setdefault(did, []).append(raw['version'])
        self.repo.versions[(did, raw['version'])] = {'definition': raw, 'bpmn': bpmn, 'at': self.repo.now(), 'message': f'bpmn.io 가져오기: {file_name}', 'origin': origin}
        self.repo.heads.setdefault(did, {'prod': None, 'owner': None, 'origin': origin}).update(name=raw['processDefinitionName'], definition=raw, bpmn=bpmn)
        return raw

    def bpmn_of(self, did, version=None):
        return (self.repo.versions.get((did, version)) or {}).get('bpmn') if version else (self.repo.heads.get(did) or {}).get('bpmn')

    def running(self, did=None, keep=frozenset()):
        return []

    def reset(self, did=None, keep=frozenset()):
        gone = [(d, v) for d, v, _ in self._mine(did) if d not in keep]
        drafts = [d for d in self.repo.drafts if did in (None, d) and d not in keep]
        for d, v in gone:
            del self.repo.versions[(d, v)]
            self.repo.heads.pop(d, None)
        for d in drafts:
            del self.repo.drafts[d]
        return {'versions': len(gone), 'definitions': len({d for d, _ in gone}), 'drafts': len(drafts), 'hidden_instances': 0, 'kept': sorted(keep), 'projection_instances': []}


def _runtime(repo):
    base = json.loads((DEFINITIONS / 'anomaly_response_v22.json').read_text(encoding='utf8'))
    rt = object.__new__(instances.InstanceRuntime)                      # 업무 DB 를 여는 생성자는 지나지 않는다 — 배포 · 비교 · 되돌리기는 실제 메서드다
    rt.repo, rt.tenant_id, rt.defn = repo, TENANT, instances.engine.Definition.from_dict(base)
    rt.base_version, rt.base_problem, rt.reference_ids = base['version'], None, {'anomaly_response', 'alert_triage'}
    rt.definition_for = lambda inst: instances.engine.Definition.from_dict(repo.versions[(inst['proc_def_id'], inst['proc_def_version'])]['definition'])
    rt.hooks = SimpleNamespace(audit=lambda *a, **k: None, case_started=None)
    rt.cleanup_removed_definitions, rt._project = lambda: None, lambda *a: None
    return rt


def portal(patch, phase='course'):
    """메모리 포털 하나 → app(ASGI) · api(방법, 길, 몸) → (상태, 답) · repo · rt · store. patch = pytest 의 monkeypatch(갈아 끼운 자리를 시험이 끝나면 되돌린다).
    기본 제공 흐름은 실제 설치와 같은 길로 처음부터 있다: 정의 JSON 은 그대로, 수업 흐름 셋은 그림 · 단계 설정 → 검사 → 등록 → 배포."""
    patch.setattr(flows_api, 'FlowStore', MemoryStore)
    patch.setattr(mcp_dependencies, 'for_repo', lambda *a, **k: {'items': [], 'attention_count': 0, 'note': ''})
    repo = Repo()
    rt, store = _runtime(repo), MemoryStore(repo, TENANT)
    app = FastAPI()
    course_policy.mount(app, runtime_factory=lambda: rt, phase=course_policy.Phase(phase))
    flow_deploy.mount(app, lambda: rt)                                  # 실제 차례와 같다 — /api/flows/deployments 가 /api/flows/{id} 보다 먼저
    flows_api.register(app, runtime_factory=lambda: rt)
    for path in sorted(DEFINITIONS.glob('*_v*.json')):
        raw = json.loads(path.read_text(encoding='utf8'))
        drawn = DEFINITIONS / f"{raw['processDefinitionId']}.bpmn"
        store.register(raw, bpmn_store.provided_diagram(raw, drawn.read_text(encoding='utf8')) if drawn.is_file() else None, path.name, origin='seed')      # 기동과 같은 길(그림의 id 를 정의의 id 에 맞춘다)
        repo.record_deployment(raw['processDefinitionId'], raw['version'], action='seed', actor='시작 스크립트', reason='처음 설치')
    catalog = bpmn_import.catalog(rt.defn.raw, repo.list_users())
    for did, (file, xml, mapping) in course_policy.COURSE_FLOWS.items():
        out = bpmn_import.check(bpmn_import.parse_bpmn(xml), mapping, {'catalog': catalog, 'definition_id': did, 'version': '1', 'file_name': file, 'xml_sha256': bpmn_import.xml_sha256(xml)})
        assert out['ok'], (did, out['problems'])
        store.save_draft(did, xml, file, mapping)
        rt.deploy_definition(did, store.register(out['definition'], xml, file)['version'], '시작 스크립트', '기본 제공 흐름 설치', class_flow=True)

    # process main.py 가 여는 길 가운데 흐름 화면이 쓰는 것 — 하는 일은 실제 InstanceRuntime 의 메서드이고, 여기는 상태 코드만 붙인다
    def answer(work, *args):
        try:
            return work(*args)
        except LookupError as e:
            raise HTTPException(404, str(e))
        except ValueError as e:
            raise HTTPException(409, str(e))

    @app.get('/api/process/definitions')
    def definitions():
        return [{'id': r['id'], 'name': r['name'], 'version': r['prod_version'], 'registered_at': r['registered_at'], 'deployed': r['prod_version'] == repo.deployed_version(r['id']),
                 'deployed_version': repo.deployed_version(r['id'])} for r in repo.list_definitions()]

    @app.get('/api/process/definitions/{did}')
    def definition(did: str, version: str):
        row = repo.get_proc_def(did, version=version)
        if not row:
            raise HTTPException(404, '그 정의 판본이 없습니다')
        return row['definition']

    @app.get('/api/process/definitions/{did}/versions')
    def versions(did: str):
        return answer(rt.definition_status, did)

    @app.get('/api/process/definitions/{did}/compare')
    def compare(did: str, from_version: str, to_version: str):
        return answer(rt.compare_definitions, did, from_version, to_version)

    @app.post('/api/process/definitions/{did}/deploy')
    def deploy(did: str, body: dict):
        return answer(rt.deploy_definition, did, body['version'], body.get('by'), body.get('reason'))

    @app.post('/api/process/definitions/{did}/rollback')
    def rollback(did: str, body: dict):
        return answer(rt.rollback_definition, did, body.get('by'), body.get('reason'))

    @app.post('/api/instances/start')
    def start(body: dict):
        repo.started = body                                             # 시작 요청만 남긴다 — 처리 건은 돌지 않는다
        return {'proc_inst_id': body['definition_id'] + '.1', 'status': 'RUNNING'}

    @app.get('/api/inbox/users')
    def users():
        return [{'id': ME, 'name': '담당자', 'roles': ['role:operator']}]
    client = TestClient(app)

    def api(method, path, body=None):
        r = client.request(method, path, json=body)
        return r.status_code, r.json() if r.content else None
    return SimpleNamespace(app=app, client=client, api=api, repo=repo, rt=rt, store=store)
