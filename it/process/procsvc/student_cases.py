"""K1/G6: durable grouping of student configuration on an independent laptop.

No owner or authentication semantics. Reuse the existing bundle and its secret
redaction; selection closes over referenced student assets before export.
"""
from __future__ import annotations

from copy import deepcopy
import unicodedata

KINDS = {'flows': '흐름', 'agents': '에이전트', 'skills': '스킬', 'mcp_servers': '도구 서버'}
KEYS = {'flows': 'definition_id', 'agents': 'id', 'skills': 'skill_name', 'mcp_servers': 'name'}


class Store:
    """학생 사례 꼬리표(hyd_student_case_tags) — 처리 건 저장소(procdb.PgRepo)와 같은 DB."""
    def __init__(self, repo, tenant):
        self.repo, self.tenant = repo, tenant

    def rows(self):
        with self.repo._conn() as c:
            return [dict(r) for r in c.execute('select kind, asset_id, label from hyd_student_case_tags where tenant_id=%s order by kind, asset_id', (self.tenant,)).fetchall()]

    def set(self, kind, asset_id, label):
        with self.repo._conn() as c:
            if label:
                c.execute('insert into hyd_student_case_tags(tenant_id,kind,asset_id,label) values (%s,%s,%s,%s) on conflict(tenant_id,kind,asset_id) do update set label=excluded.label', (self.tenant, kind, asset_id, label))
            else:
                c.execute('delete from hyd_student_case_tags where tenant_id=%s and kind=%s and asset_id=%s', (self.tenant, kind, asset_id))

    def remove(self, kind, asset_id=None):
        """자산을 지우는 곳(에이전트 · 스킬 · 도구 서버 · 흐름 삭제)이 부른다 — 읽기 경로는 꼬리표를 지우지 않는다."""
        with self.repo._conn() as c:
            c.execute('delete from hyd_student_case_tags where tenant_id=%s and kind=%s and (%s::text is null or asset_id=%s)', (self.tenant, kind, asset_id, asset_id))

    def replace(self, rows):
        # One transaction: a failed import must not leave half the labels behind.
        with self.repo._conn() as c, c.transaction():
            c.execute('delete from hyd_student_case_tags where tenant_id=%s', (self.tenant,))
            for r in rows:
                c.execute('insert into hyd_student_case_tags(tenant_id,kind,asset_id,label) values (%s,%s,%s,%s)', (self.tenant, r['kind'], r['asset_id'], r['label']))


def assets(content):
    return {(kind, row[KEYS[kind]]): row for kind in KINDS for row in content.get(kind, [])}


def clean_label(value, *, allow_empty=False):
    from .config_bundle import BundleError
    if not isinstance(value, str): raise BundleError(422, '사례 이름은 글자로 적으세요')
    label = unicodedata.normalize('NFC', value.strip())
    if (not label and not allow_empty) or len(label) > 60 or any(unicodedata.category(c).startswith('C') for c in value):
        raise BundleError(422, '사례 이름은 제어 문자 없이 1~60자로 적으세요')
    return label


def validate_tags(rows, content):
    from .config_bundle import BundleError
    if not isinstance(rows, list): raise BundleError(422, '사례 이름표를 읽을 수 없습니다')
    known, seen, out = assets(content), set(), []
    for row in rows:
        if not isinstance(row, dict): raise BundleError(422, '사례 이름표를 읽을 수 없습니다')
        key = (row.get('kind'), row.get('asset_id'))
        if not all(isinstance(v, str) for v in key) or key not in known or key in seen:
            raise BundleError(422, '사례 이름표가 가리키는 구성이 파일에 없거나 두 번 있습니다')
        seen.add(key)
        out.append(dict(kind=key[0], asset_id=key[1], label=clean_label(row.get('label'))))
    return sorted(out, key=lambda r: (r['kind'], r['asset_id']))


def live_tags(rt, content):
    """지금 묶음에 있는 자산의 꼬리표. 읽기만 한다 — 묶음에 없는 자산의 꼬리표(읽을 수 없는 도구 서버 등)는 내보내지 않을 뿐 지우지 않는다.
    꼬리표를 지우는 것은 그 자산을 지우는 곳(Store.remove)이다."""
    known = assets(content)
    return [r for r in Store(rt.repo, rt.tenant_id).rows() if (r['kind'], r['asset_id']) in known]


def catalog(bundle):
    """내 사례 목록의 자산 줄. builtin = 기본 제공(시작할 때 설치되는 흐름 — 출발본에 지금 판본이 함께 담긴다, 배포 줄의 class_flow 표시).
    출발본은 그 밖의 기본 제공 것(에이전트 · 스킬 · 도구 서버)을 담지 않으므로 그 종류는 늘 내가 만든 것이다."""
    tags = {(r['kind'],r['asset_id']):r['label'] for r in bundle.get('case_tags', [])}
    builtin = {d.get('definition_id') for d in ((bundle['content'].get('deployments') or {}).get('flows') or []) if d.get('class_flow')}
    rows = []
    for (kind, aid), row in assets(bundle['content']).items():
        if kind == 'flows':
            mapping = (row.get('draft') or {}).get('mapping') or next((v.get('mapping') for v in reversed(row.get('versions', [])) if v.get('mapping')), {})
            name = mapping.get('name') or '이름 없는 흐름'
        else: name = row.get('description') if kind in ('skills','mcp_servers') else row.get('name')
        rows.append({'kind':kind,'asset_id':aid,'kind_name':KINDS[kind], 'name':name or ('이름 없는 '+KINDS[kind]), 'label':tags.get((kind,aid),''),
                     'builtin': kind == 'flows' and aid in builtin})
    return {'assets':rows, 'labels':sorted(set(tags.values()))}


def declared_refs(task, *, mapping=False):
    """Only schema fields may create edges. Prose, ids and tool arguments cannot."""
    from .agents_store import csv_list
    refs = set()
    if isinstance(task.get('agent'), str): refs.add(('agents',task['agent']))
    for name in csv_list(task.get('skills')): refs.add(('skills',name))
    for name in csv_list(task.get('tools')):
        server = name.split('__')[1] if name.startswith('mcp__') and len(name.split('__')) >= 3 else name
        refs.add(('mcp_servers',server))
    config = task.get('config' if mapping else 'service')
    if isinstance(config,dict) and isinstance(config.get('server'),str):
        refs.add(('mcp_servers',config['server']))
    if isinstance(config,dict) and isinstance(config.get('mail'),dict) and isinstance(config['mail'].get('server'),str):
        refs.add(('mcp_servers',config['mail']['server']))
    return refs


def select_bundle(rt, bundle, label):
    from .config_bundle import BundleError
    label = clean_label(label)
    out = deepcopy(bundle)
    content, known = out['content'], assets(out['content'])
    chosen = {(r['kind'],r['asset_id']) for r in out.get('case_tags',[]) if r['label'] == label}
    if not chosen: raise BundleError(404, '이 사례에 묶인 구성이 없습니다')
    direct = set(chosen)
    # Follow declared references only. Descriptions and instructions are not
    # dependency edges even if their complete text happens to equal an asset id.
    while True:
        before = set(chosen)
        for key in list(chosen):
            row = known[key]
            refs = set()
            if key[0] == 'flows':
                refs.update(('agents',m['agent_id']) for m in content['assignments'] if m['definition_id'] == key[1])
                for source in [row.get('draft') or {}, *row.get('versions',[])]:
                    for task in (source.get('mapping') or {}).get('tasks',{}).values():
                        if isinstance(task,dict): refs.update(declared_refs(task,mapping=True))
                for version in row.get('versions',[]):
                    raw = (rt.repo.get_proc_def(key[1],rt.tenant_id,version=version['version']) or {}).get('definition') or {}
                    for task in raw.get('activities',[]): refs.update(declared_refs(task))
            elif key[0] == 'agents':
                refs.update(declared_refs(row))
            chosen.update(refs & known.keys())
            if key[0] == 'agents' and not row.get('tools'):
                chosen.update(k for k in known if k[0] == 'mcp_servers')
        if chosen == before: break
    for kind in KINDS: content[kind] = [r for r in content[kind] if (kind,r[KEYS[kind]]) in chosen]
    flow_ids = {aid for k,aid in chosen if k == 'flows'}
    content['assignments'] = [r for r in content['assignments'] if r['definition_id'] in flow_ids]
    content['deployments']['flows'] = [r for r in content['deployments']['flows'] if r['definition_id'] in flow_ids]
    content['deployments']['reference'] = None
    roles = set()
    for flow in content['flows']:
        for version in flow['versions']:
            raw = (rt.repo.get_proc_def(flow['definition_id'], rt.tenant_id, version=version['version']) or {}).get('definition') or {}
            roles.update(r.get('endpoint') for r in raw.get('roles',[]))
    content['roles'] = [r for r in content['roles'] if r['id'] in roles]      # 고른 흐름이 담당으로 쓰는 학생 역할만
    out['case_tags'] = [r for r in out.get('case_tags',[]) if (r['kind'],r['asset_id']) in chosen]
    out['case_selection'] = {'label':label, 'direct_count':len(direct), 'dependency_count':len(chosen-direct),
                             'dependencies':[{'kind_name':KINDS[k], 'name':next(a['name'] for a in catalog(bundle)['assets'] if a['kind']==k and a['asset_id']==aid)} for k,aid in sorted(chosen-direct)]}
    # 요약은 전체 내보내기(config_bundle.export_bundle)와 같은 셈: 내가 만든 것과 함께 담긴 기본 제공 흐름을 갈라 센다
    provided = {d['definition_id'] for d in content['deployments']['flows'] if d.get('class_flow')}
    mine = [f for f in content['flows'] if f['definition_id'] not in provided]
    out['summary'] = {k:len(content[k]) for k in ('mcp_servers','skills','agents','roles','assignments')}
    out['summary'].update(flows=len(mine), flow_versions=sum(len(f['versions']) for f in mine),
                          deployments=sum(1 for d in content['deployments']['flows'] if not d.get('class_flow')),
                          provided_flows=len(provided & {f['definition_id'] for f in content['flows']}),
                          secrets_needed=sum(len(s['secrets']) for s in content['mcp_servers']))
    return out


def register(app, runtime, base_loader, run):
    from . import config_bundle as B

    @app.get('/api/config/cases')
    async def get_cases():
        return await run(lambda: catalog(B.export_bundle(runtime(), base_loader)))

    @app.put('/api/config/cases/tag')
    async def put_tag(body: dict):
        def save():
            rt = runtime()
            kind, aid = body.get('kind'), body.get('asset_id')
            if not isinstance(kind,str) or not isinstance(aid,str): raise B.BundleError(422, '사례 이름을 붙일 구성을 고르세요')
            label = clean_label(body.get('label'), allow_empty=True)
            if not B._LOCK.acquire(blocking=False): raise B.BundleError(409, '다른 구성 작업이 진행 중입니다. 끝난 뒤 다시 저장하세요')
            try:
                bundle = B.export_bundle(rt, base_loader)
                if (kind,aid) not in assets(bundle['content']): raise B.BundleError(404, '학생이 만든 구성을 찾지 못했습니다. 목록을 다시 읽으세요')
                Store(rt.repo, rt.tenant_id).set(kind,aid,label)
                return {'ok':True, 'label':label}
            finally: B._LOCK.release()
        return await run(save)
