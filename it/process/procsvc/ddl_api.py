"""업무 DB 표 정의 — 올리기(읽기) · 표와 열 고르기 · 적재 · 되돌리기의 HTTP.

POST   /api/kg/ddl/preview          {filename, data(base64)} 새로 읽기 · {plan} 읽어 둔 글을 다르게 풀기(열 · 출처 시스템 · 원천 · 뜻 검토)
GET    /api/kg/ddl/plans/{batch}    읽어 둔 계획 하나
POST   /api/kg/ddl/commit           {batch, by} 그 계획을 지식 지도에 쓴다
GET    /api/kg/ingests              적재한 표 정의
DELETE /api/kg/ingests/{batch}?by=  적재한 표 정의 되돌리기

파일은 바이트로 받아 서버가 글자를 푼다(manual_sources.decode_text — 문서와 같은 함수). 브라우저가 글로 읽어 보내면 윈도우 한글(CP949) 파일의 한글이 말없이
「�」로 바뀌었다. 읽은 글과 계획은 서버가 갖고(DdlPlans) 화면은 계획 번호와 사람이 바꾼 것만 보낸다 — 계획을 통째로 돌려받던 때는 표가 많은 파일이 표와 열을
다 고른 뒤 [적재]에서 크기 한도에 걸렸고, 화면이 고친 계획이 그대로 들어올 수도 있었다.
읽기 · 적재는 request_id 를 실으면 맡긴다(progress.entrust): 끝난 기록의 result 는 읽기 {batch}, 적재 {systems, inputs, …}다.
"""
from __future__ import annotations

import base64
import json
import logging
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from fastapi import HTTPException
from neo4j.exceptions import ServiceUnavailable, SessionExpired

from hydcommon.fabric import DDL_SOURCES, SOURCES

from . import course_policy, ddl, ddl_sync, graph_ingest, ingest, legacy_meaning, manual_sources, progress
from .inbox import actor_or_400

log = logging.getLogger('process.ddl')
KEEP_PLANS = 20          # 읽어 둔 계획의 수 — 넘으면 오래된 것부터 지운다(적재한 것의 이력은 지식 그래프가 갖는다)
NOT_SENT = '표 정의 파일의 내용이 비어 있습니다. CREATE TABLE 문이 든 .sql 파일을 다시 고르세요.'


class DdlPlans:
    """읽은 표 정의의 글과 계획(SQLite — 처리 상태 파일 옆의 ddl_plans.sqlite3). 창을 닫았다 열거나 서비스가 다시 켜져도 이어서 적재한다."""

    def __init__(self, path):
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        with self._db() as db:
            db.execute('create table if not exists ddl_plans(batch text primary key, tenant text not null, filename text not null, '
                       'text text not null, plan text not null, created_at text not null)')

    @contextmanager
    def _db(self):
        db = sqlite3.connect(self.path, timeout=30)
        try:
            with db:
                yield db
        finally:
            db.close()

    def add(self, tenant, text, plan) -> None:
        with self._db() as db:
            db.execute('insert into ddl_plans values (?,?,?,?,?,?)', (plan['batch'], tenant, plan['filename'], text,
                                                                     json.dumps(plan, ensure_ascii=False), datetime.now(timezone.utc).isoformat()))
            db.execute('delete from ddl_plans where tenant=? and batch not in (select batch from ddl_plans where tenant=? order by created_at desc limit ?)',
                       (tenant, tenant, KEEP_PLANS))

    def get(self, tenant, batch) -> tuple[str, dict]:
        """(읽은 글, 계획). 없으면 KeyError."""
        with self._db() as db:
            row = db.execute('select text, plan from ddl_plans where tenant=? and batch=?', (tenant, str(batch))).fetchone()
        if row is None:
            raise KeyError(batch)
        return row[0], json.loads(row[1])


def text_of(raw: bytes) -> tuple[str, list[str]]:
    """올린 바이트 → (표 정의 글, 안내). 읽을 수 없으면 ValueError(까닭과 할 일)."""
    if raw.startswith((b'%PDF-', b'PK\x03\x04', b'\xd0\xcf\x11\xe0')):
        raise ValueError('표 정의 파일이 아닙니다. DB 도구에서 표 정의(CREATE TABLE)를 .sql 파일로 내보내 올리세요.')
    text, _ = manual_sources.decode_text(raw)
    problem = manual_sources.lost_letters(text)
    if problem:
        raise ValueError(problem)
    if not text.strip():
        raise ValueError(NOT_SENT)
    text, rows = ddl.without_rows(text)
    course_policy.within_text_max(text, '표 정의 파일')
    return text, [f'표의 데이터(COPY {rows}묶음)는 읽지 않고 표 정의만 읽었습니다.'] if rows else []


def register(app, *, driver_factory, tenant, audit, connect, plans_factory, reviews):
    """connect() = 업무 DB 연결(원천의 표 목록을 읽는다) · reviews = 옛 DB 뜻 검토(legacy_meaning_api.Bridge)."""
    def refusal(exc):
        if isinstance(exc, HTTPException):
            return exc
        if isinstance(exc, course_policy.AccessDenied):
            return HTTPException(400, f'{exc} 필요한 표의 CREATE TABLE 문만 남겨 올리세요.')
        if isinstance(exc, graph_ingest.Conflict):
            return HTTPException(409, str(exc))
        if isinstance(exc, KeyError):
            return HTTPException(404, '읽어 둔 표 정의가 없습니다(오래되어 지워졌을 수 있습니다). 파일을 다시 올리세요.')
        if isinstance(exc, ValueError):
            return HTTPException(400, str(exc))
        if isinstance(exc, (ServiceUnavailable, SessionExpired)):
            return HTTPException(503, '지식 그래프에 연결하지 못했습니다. 잠시 뒤 다시 시도하고, 계속되면 「시스템 구성」에서 지식 그래프의 상태를 확인하세요.')
        return HTTPException(500, f'서버에서 처리하다 멈췄습니다({type(exc).__name__}). 다시 시도하고, 계속되면 포털을 껐다 켠 뒤 다시 하세요.')

    def graph(fn):
        with driver_factory() as driver, driver.session() as session:
            return fn(session)

    async def run(work, name=''):
        return await progress.entrust(None, name, lambda p: work(), explain=refusal)

    def planned(text, body, *, filename, notes, tell):
        """글 → 계획: 표 · 열 읽기 → 원천 정하기 → 시스템 · 입력 데이터. 아무것도 쓰지 않는다."""
        source = ddl.read(text, tell)
        if not source.tables:
            raise ValueError(f"읽은 표가 없습니다. {source.skipped[0]['table']}: {source.skipped[0]['why']}." if source.skipped else
                             '이 파일에 CREATE TABLE 문이 없습니다. 표 정의가 든 .sql 파일인지 확인하세요.')
        tables, datasource, check = ddl_sync.place(source, body.get('datasource'), connect)
        legacy = legacy_meaning.summary(tables, text)          # A9: columns without a meaning and the dump's sample rows
        review = reviews.review_for(body.get('meaning_review'), text)
        refl = legacy_meaning.apply_comments(tables, review['review']) if review else None
        plan = ingest.plan(tables, filename=filename, batch=ingest.new_batch_id('ddl'), selection=body.get('selection'), systems=body.get('systems'),
                           datasource=datasource, catalog=body.get('catalog') or 'postgres')
        plan.update(legacy=legacy, notes=notes, sourceWarnings=check, skipped=source.skipped, chars=len(text), sha256=legacy_meaning.text_sha256(text),
                    sourceOptions=[{'id': d, 'label': SOURCES[d]['label'], 'schema': SOURCES[d]['schema']} for d in DDL_SOURCES])
        if review:
            plan['meaningReview'] = reviews.applied(plan, review, refl)
        plan['existingSystems'] = graph(lambda session: session.run('MATCH (s:System) RETURN s.id AS id, s.name AS name, s.zone AS zone ORDER BY s.id').data())
        return plan

    @app.post('/api/kg/ddl/preview')
    async def preview(body: dict):
        data = body.get('data')

        def received():
            if not isinstance(data, str) or not data:
                raise ValueError(NOT_SENT)
            try:
                return base64.b64decode(data, validate=True)
            except ValueError as exc:
                raise ValueError('파일이 온전히 오지 않았습니다(base64 형식이 아님). 다시 올리세요.') from exc

        def work(p):
            p.start('read')
            if body.get('plan'):
                text, before = plans_factory().get(tenant, body['plan'])
                filename, notes = before['filename'], before['notes']
            else:
                filename = str(body.get('filename') or 'schema.sql')
                text, notes = text_of(received())
            plan = planned(text, body, filename=filename, notes=notes, tell=lambda done, total: p.count('read', done, total, '개'))
            plans_factory().add(tenant, text, plan)
            p.done('read', f"표 {len(plan['tables']):,}개")
            return {'batch': plan['batch']} if body.get('request_id') else plan
        return await progress.entrust(body.get('request_id'), 'ddl_read', work, steps=[('read', '표와 열 읽기')], explain=refusal,
                                      name=str(body.get('filename') or ''))

    @app.get('/api/kg/ddl/plans/{batch}')
    async def plan_of(batch: str):
        return await run(lambda: plans_factory().get(tenant, batch)[1])

    @app.post('/api/kg/ddl/commit')
    async def commit(body: dict):
        by = actor_or_400(body.get('by'))
        extra = sorted(set(body) - {'batch', 'by', 'request_id'})
        if extra:
            raise HTTPException(400, f"적재는 읽어 둔 계획의 번호(batch)로만 합니다. 계획의 내용({', '.join(extra[:3])})은 받지 않습니다.")

        def work(p):
            p.start('check')
            whole = plans_factory().get(tenant, body.get('batch'))[1]
            plan = {k: whole[k] for k in ('batch', 'filename', 'systems', 'inputs')}
            if not plan['inputs']:
                raise ValueError('고른 열이 없습니다. 표에서 열을 하나 이상 고르세요.')
            ingest.validate_plan(plan)
            reviews.check_commit(plan)             # A9: no meaning/REPRESENTS a person did not approve
            p.done('check')
            p.start('write')
            out = graph(lambda session: graph_ingest.commit(session, plan, tell=lambda done, total: p.count('write', done, total, '개')))
            p.done('write', f"시스템 {out['systems']:,}개 · 입력 데이터 {out['inputs']:,}개")
            out.update(by=by, t=datetime.now(timezone.utc).isoformat(), kind='ddl')
            p.start('compare')
            try:   # A087: a re-ingested binding reports its live state at once, not after the next poll
                out['sourceSync'] = graph(lambda session: ddl_sync.sync(lambda q, **a: session.execute_write(lambda tx: tx.run(q, **a).data()), connect))
                states = out['sourceSync']['states']
                p.done('compare', '모두 원천에 있습니다' if set(states) <= {'OK'} else f"원천에 없는 열 {len(states.get('MISSING', [])):,}개")
            except Exception as exc:  # noqa: BLE001 — 적재는 끝났다. 견주지 못한 것만 말하고, 다음 주기(60초)가 다시 견준다
                log.exception('ddl source sync after commit failed')
                out['sourceSync'] = {'error': f'{type(exc).__name__}: {str(exc)[:200]}'}
                p.done('compare', '업무 DB와 비교하지 못했습니다. 잠시 뒤 저절로 다시 비교합니다')
            audit('-', by, 'DDL_INGESTED', {k: out[k] for k in ('batch', 'filename', 'systems', 'inputs')})
            return out
        return await progress.entrust(body.get('request_id'), 'ddl_commit', work, explain=refusal, subject=body.get('batch'),
                                      steps=[('check', '읽은 표 정의 확인'), ('write', '표를 지식 지도에 쓰기'), ('compare', '원천의 표와 비교')])

    @app.get('/api/kg/ingests')
    async def ingests():
        """Active batch claims by label; shared nodes may be retained or restored on clear."""
        return await run(lambda: graph(lambda session: session.run(graph_ingest.BATCHES_Q).data()))

    @app.delete('/api/kg/ingests/{batch}')
    async def clear(batch: str, by: str = ''):
        """Release one batch's claims and restore the latest remaining revision atomically."""
        by = actor_or_400(by)

        def work():
            try:
                return graph(lambda session: graph_ingest.clear(session, batch))
            except KeyError as exc:
                raise HTTPException(404, '그 표 정의의 적재 기록이 없습니다. 목록을 다시 여세요.') from exc
        out = await run(work)
        audit('-', by, 'INGEST_CLEARED', out)
        return out
