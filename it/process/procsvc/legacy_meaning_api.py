"""A9 옛 DB 뜻 복원 — HTTP: request candidates (agent task) → read them → a person's review → the DDL preview applies only that.
업무 DB 표 정의의 나머지 길(올리기 · 적재 · 되돌리기 — ddl_api)도 여기서 함께 붙인다: 뜻 검토는 읽어 둔 표 정의(DdlPlans)에 대한 것이다.

POST /api/kg/ddl/meanings {plan, by}          읽어 둔 표 정의 → observation + ontology catalog pinned into one agent task
GET  /api/kg/ddl/meanings/{instance}          task state, observation, validated candidates, earlier reviews
POST /api/kg/ddl/meanings/{instance}/reviews  APPROVE · EDIT · REJECT per candidate → immutable review + audit per decision
The DDL preview takes `meaning_review` (ddl_api) and the commit refuses a REPRESENTS/meaning no review approved (`check_commit`).
"""
from __future__ import annotations

import asyncio
import os
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException

from . import ddl, ddl_api, ddl_sync, legacy_meaning as lm, procdb

ONTOLOGY_Q = ("MATCH (v) WHERE v:StateVariable OR v:Measure "
              "RETURN CASE WHEN v:StateVariable THEN 'StateVariable' ELSE 'Measure' END AS label, v.id AS id, v.name AS name, "
              "v.unit AS unit, coalesce(v.aliases, []) AS aliases ORDER BY id")
# 설비 태그 = 운영 데이터(경보 · 태그 · 처리 건)가 쓰는 설비 코드(Asset.code — schema.json). 그래프의 Asset 에는 tag 속성이 없다: 전에는 a.tag 를 읽어
# 목록이 늘 null 이었고, 옛 DB 의 설비 코드 열(T_EQP01.EQP_CD = HYD-01~03)이 「설비 태그와 하나도 겹치지 않습니다」로 거절됐다(C5)
ASSETS_Q = "MATCH (a:Asset) RETURN a.id AS id, a.code AS tag ORDER BY a.id"


def read_ontology(session) -> dict:
    rows = session.run(ONTOLOGY_Q).data()
    out = {'stateVariables': [], 'measures': [], 'assets': session.run(ASSETS_Q).data()}
    for r in rows:
        out['stateVariables' if r['label'] == 'StateVariable' else 'measures'].append(
            {'id': r['id'], 'name': r['name'], 'unit': r['unit'], 'aliases': list(r['aliases'] or [])})
    if not out['stateVariables'] and not out['measures']:
        raise ValueError('지금 지식에 상태 변수와 성과 지표가 없어 뜻 후보를 요청하지 않았습니다. 시작 파일을 다시 실행해 기본 지식을 넣은 뒤 다시 하세요.')
    return out


class Bridge:
    """What the DDL routes (ddl_api) need from A9 without knowing its storage: the review a preview applies, and the commit check."""

    def __init__(self, store_factory, tenant):
        self.store_factory, self.tenant = store_factory, tenant

    def review_for(self, review_id, text):
        if review_id in (None, ''):
            return None
        try:
            row = self.store_factory().get(self.tenant, str(review_id))
        except KeyError:
            raise ValueError('저장한 뜻 검토가 없습니다. 검토를 다시 저장하세요.') from None
        if row['sha256'] != lm.text_sha256(text):
            raise ValueError('이 뜻 검토는 다른 표 정의 파일의 것입니다. 검토한 파일을 다시 올리세요.')
        return row

    @staticmethod
    def applied(plan, row, refl):
        review = row['review']
        return {'id': row['id'], 'instance': row['instance'], 'by': row['by'], 'createdAt': row['created_at'], **lm.counts(review),
                'applied': lm.apply_links(plan, refl, row['id']), 'commentSql': lm.comment_sql(review),
                'reflected': [{'column': k, 'comment': v['comment'], 'link': v['link']} for k, v in refl.items()]}

    def check_commit(self, plan):
        """A meaning or REPRESENTS reaches the graph only as a review approved it (EDIT = the person's own words)."""
        reviews = {}
        for item in plan['inputs']:
            rid = item.get('meaningReview')
            if rid is None:
                if item.get('represents') is not None:
                    raise ValueError('상태 변수 · 성과 지표와의 연결은 승인한 뜻 검토에서만 들어갑니다. 파일을 다시 올리세요.')
                continue
            if rid not in reviews:
                try:
                    reviews[rid] = self.store_factory().get(self.tenant, rid)['review']
                except KeyError:
                    raise ValueError('저장한 뜻 검토가 없습니다. 검토를 다시 저장하세요.') from None
            want = lm.expected_input(reviews[rid], item)
            where = f"{item['schema']}.{item['table']}.{item['column']}"
            if want == {'represents': None, 'name': None, 'assetColumn': None}:
                raise ValueError(f'뜻 검토에서 승인하지 않은 열입니다: {where}. 파일을 다시 올리세요.')
            if want['name'] is not None and item['name'] != want['name']:
                raise ValueError(f'승인한 뜻과 적재할 이름이 다릅니다: {where}. 파일을 다시 올리세요.')
            if item.get('represents') != want['represents']:
                raise ValueError(f'승인한 연결과 적재할 연결이 다릅니다: {where}. 파일을 다시 올리세요.')
            if want['assetColumn'] is not None and item.get('assetColumn') != want['assetColumn']:
                raise ValueError(f'승인한 설비 식별 열과 다릅니다: {where}. 파일을 다시 올리세요.')


def register(app, *, driver_factory, tenant, audit, runtime_factory, store_factory, worker_probe):
    plans_factory = lambda: ddl_api.DdlPlans(Path(os.getenv('PROCESS_STATE_PATH', '/data/process.sqlite3')).with_name('ddl_plans.sqlite3'))      # noqa: E731
    connect = lambda: procdb.connect(procdb.SUPABASE_DSN)      # noqa: E731
    ddl_api.register(app, driver_factory=driver_factory, tenant=tenant, audit=audit, connect=connect, plans_factory=plans_factory,
                     reviews=Bridge(store_factory, tenant))

    async def run(fn):
        try:
            return await asyncio.get_running_loop().run_in_executor(None, fn)
        except HTTPException:
            raise
        except KeyError as exc:
            raise HTTPException(404, str(exc.args[0]) if exc.args else '찾을 수 없습니다') from exc
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc

    def runtime():
        rt = runtime_factory()
        if rt is None:
            from .instances import NOT_READY
            raise HTTPException(503, NOT_READY)
        if rt.tenant_id != tenant:          # 둘 다 TENANT_ID 에서 온다 — 다르면 기동 구성이 깨진 것
            raise RuntimeError(f'처리 건 런타임의 테넌트 {rt.tenant_id} 와 DB 뜻 복원의 테넌트 {tenant} 가 다릅니다')
        return rt

    @app.post('/api/kg/ddl/meanings')
    async def request_meanings(body: dict):
        def work():
            try:
                text, plan = plans_factory().get(tenant, body.get('plan'))
            except KeyError:
                raise HTTPException(404, '읽어 둔 표 정의가 없습니다(오래되어 지워졌을 수 있습니다). 파일을 다시 올리세요.') from None
            request_id = body.get('request_id') or str(uuid4())
            rt = runtime()
            # 미리보기와 같은 원천 · 스키마로 해석한다(뜻 검토의 열 키 = 스키마.표.열 이 적재 계획과 같아야 검토가 반영된다)
            tables, datasource, _ = ddl_sync.place(ddl.read(text), plan['datasource'], connect)
            try:
                with driver_factory() as drv, drv.session() as session:
                    ontology = read_ontology(session)
            except ValueError as e:
                raise HTTPException(409, str(e)) from e
            except Exception as e:  # noqa: BLE001
                raise HTTPException(502, f'지식 그래프를 읽지 못해 뜻 후보를 요청하지 않았습니다({type(e).__name__}). 잠시 뒤 다시 하세요.') from e
            req = lm.request(filename=plan['filename'], text=text, tables=tables, ontology=ontology, datasource=datasource, catalog=plan['catalog'],
                             by=body.get('by'))
            worker = worker_probe()
            if not worker.get('reachable'):
                raise HTTPException(503, 'AI 에이전트 실행 서비스가 응답하지 않아 뜻 후보를 요청하지 않았습니다. 「시스템 구성」에서 상태를 확인한 뒤 다시 하세요.')
            inst = lm.start(rt, req, request_id)
            audit('-', req['by'] or '-', 'DDL_MEANING_REQUESTED', dict(instance=inst['proc_inst_id'], filename=req['source']['filename'],
                                                                      columns=len(req['columns'])))
            return dict(instance=inst['proc_inst_id'], status=inst['status'], columns=len(req['columns']), notes=req['notes'])
        return await run(work)

    @app.get('/api/kg/ddl/meanings/{instance_id}')
    async def read_meanings(instance_id: str):
        def work():
            out = lm.result(runtime(), instance_id)
            out['reviews'] = [dict(id=r['id'], by=r['by'], createdAt=r['created_at'], **lm.counts(r['review']),
                                   decisions=r['review']['decisions'])
                              for r in store_factory().list(tenant, instance_id)]
            return out
        return await run(work)

    @app.post('/api/kg/ddl/meanings/{instance_id}/reviews')
    async def review_meanings(instance_id: str, body: dict):
        def work():
            req, wi, candidates = lm.candidates_of(runtime(), instance_id)
            review = lm.validate_review(req, candidates, body)
            row = store_factory().add(tenant, instance_id, wi['id'], req['source'], review)
            for d in review['decisions']:
                audit('-', review['by'], 'DDL_MEANING_' + {'APPROVE': 'APPROVED', 'EDIT': 'EDITED', 'REJECT': 'REJECTED'}[d['verdict']],
                      dict(review=row['id'], instance=instance_id, column=d['column'], before=d['before'], after=d['after'], note=d['note']))
            c = lm.counts(review)
            audit('-', review['by'], 'DDL_MEANING_REVIEWED', dict(review=row['id'], instance=instance_id, **c,
                                                                  undecided=len(candidates) - len(review['decisions'])))
            return dict(id=row['id'], by=row['by'], createdAt=row['created_at'], **c, undecided=len(candidates) - len(review['decisions']),
                        decisions=review['decisions'], commentSql=lm.comment_sql(review),
                        reflected=[{'column': k, **v} for k, v in lm.reflection(review).items()])
        return await run(work)
