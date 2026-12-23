"""문서 등록 화면의 서버를 그래프 · 업무 DB · AI 없이 띄운다: 올리기 · 읽기 · 진행 · 표 정의 계획은 procsvc 의 실제 길 그대로다.
대신하는 것은 셋이다 — 지식 그래프에 쓰기(STATE['slow'] 초에 걸쳐 진행만 세고 끝난다), 업무 DB 의 표 목록(LIVE), AI 추출(강사 서명 묶음의 검토본을 원문에 맞춰 바로 준다).
그래프에 실제로 쓰는 논리는 test_graph_batches(메모리) · test_graph_ingest · test_manual_graph(실제 Neo4j)가 잰다."""
import json
import pathlib
import time
from types import SimpleNamespace as NS

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from conftest import WWW
from procsvc import (course_policy, ddl_sync, graph_ingest, legacy_meaning_api, manual_api, manual_cache, manual_extraction, manual_graph, manual_knowledge, manual_preflight, procdb,
                     progress)
from procsvc.legacy_meaning_store import LegacyMeaningStore
from procsvc.manual_approved_cache import ApprovedExtractions
from procsvc.manual_sources import ManualSources

NAMES = json.loads((WWW / 'names.json').read_text(encoding='utf8'))
SYSTEMS = [{'id': f'sys:{k}', 'name': n, 'zone': 'IT'} for k, n in (('cmms', '정비 관리(CMMS)'), ('erp', '재고 · 구매(ERP)'), ('mes', '생산 관리(MES)'), ('qms', '품질 관리(QMS)'))]
LIVE = [('ent', t) for t in ('assets', 'parts', 'suppliers', 'work_orders', 'orders')] + [('legacy', t) for t in ('T_EQP00', 'T_EQP01', 'T_MNT10')]


def named(prefix, **more): return [{'id': k, 'name': v, **more} for k, v in NAMES.items() if isinstance(v, str) and k.startswith(prefix + ':')]


def catalog(_=None):
    skills = [dict(s, sopId=s['id'].split(':', 1)[1].upper(), kind='work_order') for s in named('skill')][:20]
    return {'components': named('comp', assets=['HYD-01']), 'sensors': named('sen'), 'assets': [{'id': f'asset:hyd-0{i}', 'code': f'HYD-0{i}', 'name': f'HYD-0{i}'} for i in (1, 2, 3)], 'symptoms': named('sym', patterns=[]), 'patterns': named('pattern'),
            'parts': [dict(p, partNo='P-1', suppliers=[]) for p in named('part')], 'suppliers': named('sup'), 'state_variables': named('sv', unit='℃'), 'measures': named('msr'),
            'actions': named('action', kind='setpoint'), 'roles': [{'id': 'role:maint-mgr', 'name': '정비 책임자'}, {'id': 'role:operator', 'name': '운전원'}, {'id': 'role:buyer', 'name': '구매 담당'}], 'systems': SYSTEMS, 'decision_tables': [],
            'failure_modes': named('fm') or [{'id': 'fm:cooler-cooling-loss', 'name': '쿨러 냉각 성능 상실'}], 'causes': named('cause', failureModes=[]), 'skills': skills, 'candidate_failure_modes': [], 'evidence_tags': [], 'rule_tables': {}}


class Session:
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def session(self): return self
    def execute_read(self, fn): return []
    def run(self, q, **a): return NS(data=lambda: SYSTEMS if 'MATCH (s:System) RETURN s.id' in q else [dict(r) for r in STATE['ingests']] if q == graph_ingest.BATCHES_Q else [])


class Biz:      # 업무 DB: 표 목록만
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def cursor(self): return self
    def execute(self, *a): pass
    def fetchall(self): return LIVE


#: 시험이 정하고 보는 것: ingests · uploads = 적재한 것, slow = 적재 하나가 걸리는 시간(초), fail = 적재 도중에 낼 오류
STATE = {}


def fresh():
    STATE.update(ingests=[], uploads=[], slow=0.0, fail=None)


fresh()


def build(patch, folder, phase='pbl'):
    """그 폴더에 올린 문서를 두는 포털 앱. patch = pytest 의 MonkeyPatch(갈아 끼운 자리를 시험이 끝나면 되돌린다)."""
    archive, approved = ManualSources(pathlib.Path(folder) / 'manuals.sqlite3'), ApprovedExtractions()

    def slow(tell, total, every=1):
        for n in range(0, total + 1, every):
            if STATE['fail'] and n >= total // 2: raise STATE['fail']
            tell(n, total); time.sleep(STATE['slow'] / max(1, total // every))

    def ddl_commit(session, plan, tell=lambda d, t: None):
        slow(tell, len({(i['schema'], i['table']) for i in plan['inputs']}))
        STATE['ingests'] = [dict(batch=plan['batch'], label='InputData', nodes=len(plan['inputs']), source=plan['filename']), dict(batch=plan['batch'], label='System', nodes=len(plan['systems']), source=plan['filename'])]
        return {'batch': plan['batch'], 'filename': plan['filename'], 'systems': len(plan['systems']), 'inputs': len(plan['inputs']), 'replayed': False}

    def manual_commit(session, plan, tell=lambda d, t: None):
        slow(tell, 180, 12)
        steps = sum(len(p['steps']) for p in plan['procedures'])
        STATE['uploads'] = [dict(batch=plan['batch'], document_id=plan['document_id'], source_id=plan['source_id'], filename=plan['filename'], current=True, status='ACTIVE', by='담당자', t='2026-12-23T02:00:00+00:00',
                                 sections=len(plan['sections']), procedures=len(plan['procedures']), steps=steps)]
        return dict(batch=plan['batch'], source_id=plan['source_id'], filename=plan['filename'], sections=len(plan['sections']), procedures=len(plan['procedures']), steps=steps, candidate_activation={}, replayed=False)

    def result(rt, arc, source, instance, previous):
        entry = approved.authorize(source)
        bind = lambda v: {k: source['source_id'] if k == 'source_id' else bind(x) for k, x in v.items()} if isinstance(v, dict) else [bind(x) for x in v] if isinstance(v, list) else v
        proposal = manual_extraction.validate_proposal(source, bind({**entry['proposal'], 'warnings': []}))
        return {'instance': instance, 'status': 'DONE', 'segments': [], 'preview': manual_extraction._preview(source, proposal, previous, {'instance': instance, 'cache': {'stored': True, 'validated': True, 'origin': {}}})}

    def cleared(session, batch):
        STATE.update(ingests=[])
        return {'batch': batch, 'deleted': 20, 'restored': 0, 'retained': 1}
    empty = lambda *a, **k: []
    for module, stands in ((graph_ingest, dict(commit=ddl_commit, clear=cleared)),
                           (manual_graph, dict(commit=manual_commit, loaded=lambda *a, **k: None, loaded_original=lambda *a, **k: None, loaded_documents=lambda *a, **k: set(), head=lambda *a: None,
                                               sop_conflicts=empty, history=lambda *a: [dict(u) for u in STATE['uploads']], revision_preview=lambda *a: {'removed': []})),
                           (manual_knowledge, dict(conflicts=empty, catalog=catalog, check_graph=lambda *a: None)), (manual_cache, dict(result=result)),
                           (manual_preflight, dict(validate=lambda proposal, cat: {'checked': True, 'technical_ready': True, 'needs_human_review': True, 'can_commit': False, 'issues': [], 'notices': []})),
                           (procdb, dict(connect=lambda *a, **k: Biz(), SUPABASE_DSN='x')), (ddl_sync, dict(sync=lambda *a, **k: {'states': {'OK': ['x']}}))):
        for name, stand in stands.items():
            patch.setattr(module, name, stand)
    approved.start = lambda rt, source, request_id, cat: {'instance': 'inst-' + source['document_id'], 'status': 'DONE', 'source_id': source['source_id'], 'segments': 1, 'cache': {'reused': True}}
    app = FastAPI(); svc = FastAPI(); svc.state.course = course_policy.Policy(course_policy.Phase(phase))
    runtime = NS(tenant_id='hyd', repo=NS(list_source_runs=lambda *a, **k: []))
    common = dict(driver_factory=Session, tenant='hyd', audit=lambda *a, **k: None)
    progress.register(svc)
    manual_api.register(svc, archive_factory=lambda: archive, runtime_factory=lambda: runtime, approved_cache=approved, **common)
    legacy_meaning_api.register(svc, runtime_factory=lambda: runtime, store_factory=lambda: LegacyMeaningStore(pathlib.Path(folder) / 'legacy.sqlite3'), worker_probe=lambda: {'ok': True}, **common)
    app.mount('/svc/process', svc); app.mount('/', StaticFiles(directory=WWW, html=True))
    return app
