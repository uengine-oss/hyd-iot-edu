"""Original → source-backed preview → human review → atomic graph endpoints."""
import asyncio
import base64
import hashlib
import logging
from urllib.parse import quote

from fastapi import HTTPException
from fastapi.responses import Response
from neo4j.exceptions import ServiceUnavailable, SessionExpired

from uuid import uuid4

from . import manual_graph, manual_review, manual_extraction, manual_golden, manual_knowledge, manual_preflight, manual_cache, progress
from .course_policy import AccessDenied
from .manual_sources import MAX_BYTES, size_refusal

log = logging.getLogger('process.manuals')


def register(app, *, archive_factory, driver_factory, tenant, audit, runtime_factory, approved_cache):
    """approved_cache = 강사 서명 추출 묶음(제공 문서는 늘 여기서 — AI 0회). 그 밖의 문서는 수업 경계(app.state.course)가 PBL 단계에서만
    받고 실제 AI 추출로 간다."""
    def refusal(exc):
        """예외 → 학생이 읽을 거절. 뒤에서 도는 일(progress.entrust)과 바로 답하는 요청이 같은 문장을 쓴다."""
        if isinstance(exc, HTTPException):
            return exc
        if isinstance(exc, manual_graph.Conflict):
            return HTTPException(409, str(exc))
        if isinstance(exc, KeyError):
            return HTTPException(404, '그 문서를 찾지 못했습니다. 문서 목록을 다시 여세요.')
        if isinstance(exc, AccessDenied):
            return HTTPException(403, str(exc))
        if isinstance(exc, ValueError):
            return HTTPException(400, str(exc))
        if isinstance(exc, (ServiceUnavailable, SessionExpired)):
            return HTTPException(503, '지식 그래프에 연결하지 못했습니다. 잠시 뒤 다시 시도하고, 계속되면 「시스템 구성」에서 지식 그래프의 상태를 확인하세요.')
        return HTTPException(500, f'서버에서 처리하다 멈췄습니다({type(exc).__name__}). 다시 시도하고, 계속되면 포털을 껐다 켠 뒤 다시 하세요.')

    async def run(fn):
        try:
            return await asyncio.get_running_loop().run_in_executor(None, fn)
        except Exception as exc:  # noqa: BLE001 — 무엇으로 실패했든 학생이 읽을 까닭으로 바꿔 올린다
            told = refusal(exc)
            if told.status_code == 500:
                log.exception('manual request failed')
            raise told from exc

    def graph(fn):
        with driver_factory() as driver, driver.session() as session:
            return fn(session)

    def runtime():
        rt = runtime_factory()
        if rt is None or rt.tenant_id != tenant:
            from .instances import NOT_READY
            raise HTTPException(503, NOT_READY)
        return rt

    def current_catalog(session):
        try:
            return manual_knowledge.catalog(session)
        except Exception as exc:
            # Do not turn a graph outage into an empty catalog or checked success.
            raise HTTPException(503, '지금 지식을 읽지 못해 검사하지 못했습니다. 잠시 뒤 다시 시도하세요.') from exc

    def preflight(session, proposal):
        return manual_preflight.validate(proposal, current_catalog(session))

    @app.post('/api/kg/manuals/sources/{source_id}/extractions')
    async def extract(source_id: str, body: dict):
        def work():
            request_id = body.get('request_id')
            if not isinstance(request_id,str):raise ValueError('추출 요청에 번호가 없습니다. 화면을 새로 고친 뒤 다시 하세요')
            source = archive_factory().get(tenant,source_id)
            if approved_cache.covers(source):
                return approved_cache.start(runtime(), source, request_id, graph(manual_knowledge.catalog))
            app.state.course.document(source['sha256'])
            catalog = graph(manual_knowledge.catalog)          # C1: the ids the document may point at, pinned with the run
            inst = manual_extraction.start(runtime(),source,request_id,catalog=catalog)
            seg = manual_extraction.engine.variables(inst).get('segment') or {}
            return dict(instance=inst['proc_inst_id'],status=inst['status'],source_id=source_id,segments=seg.get('total',1))
        return await run(work)

    @app.get('/api/kg/manuals/sources/{source_id}/extractions/{instance_id}')
    async def extraction_result(source_id: str, instance_id: str):
        def work():
            source = archive_factory().get(tenant,source_id)
            if approved_cache.covers(source):
                approved_cache.authorize(source)
            else:
                app.state.course.document(source['sha256'])
            previous = graph(lambda session: manual_graph.head(session,tenant,source['document_id']))
            value = manual_cache.result(runtime(),archive_factory(),source,instance_id,previous)
            if value.get('preview'):
                # The graph tags a document's nodes with its tenant-scoped key, not the raw document id (F-1: the raw id
                # made this document's own SOPs show up as another document's).
                document = manual_review.document_key(tenant, source['document_id'])
                # A077 (ontology-studio merge_warning): tell the reviewer *before* commit which proposed SOP ids another
                # document or admin knowledge already owns. Read-only; the commit-time Conflict stays as the hard rule.
                value['preview']['conflicts'] = graph(lambda session: manual_graph.sop_conflicts(
                    session, document, [p['id'] for p in value['preview']['procedures']]))
                # C1: knowledge ids that already exist (seed or another document) — drop the item and refer to the existing id
                value['preview']['knowledge_conflicts'] = graph(lambda session: manual_knowledge.conflicts(
                    session, value['preview'].get('knowledge'), document))
                value['preview']['validation'] = graph(lambda session: preflight(session, value['preview']))
            return value
        return await run(work)

    @app.get('/api/kg/manuals/sources/{source_id}/extractions')
    async def extraction_history(source_id: str, limit: int = 50, offset: int = 0):
        def work():
            source = archive_factory().get(tenant,source_id)
            if not 1 <= limit <= 100 or offset < 0:raise ValueError('목록은 한 번에 1개에서 100개까지 읽습니다')
            provided = approved_cache.covers(source)
            if provided:
                approved_cache.authorize(source)
            else:
                app.state.course.document(source['sha256'])
            # 제공 문서의 추출은 캐시 처리 건이다 — 시작 id 의 열쇠에 그때의 지식 목록이 들어 있어, 지금 열쇠로만 찾으면 문서를 적재하거나 비운 뒤 앞 실행이
            # 목록에서 빠졌다(03-22). 같은 원문 내용(manual_cache.result 가 열 때 대조하는 칸: sha256 · 글 읽는 방식 · 파일 형식)의 캐시 처리 건을 모두 고른다
            rows = runtime().repo.list_source_runs(tenant,manual_extraction.DEFINITION_ID,
                        'manual-extraction:'+source['source_id']+':',limit+1,offset,
                        cache_prefix='manual-extraction:cache:' if provided else None,
                        cache_values={'manual_source': {k: source.get(k) for k in ('sha256', 'extractor', 'media_type')}} if provided else None)
            return dict(items=rows[:limit],offset=offset,limit=limit,next_offset=offset+limit if len(rows)>limit else None)
        return await run(work)

    def preview(source):
        app.state.course.document(source['sha256'])
        result = manual_review.registered(source)
        # loaded: 이 문서(document_id)의 지금 적재된 판, 없으면 None. same_source = 그 판이 지금 연 이 원문에서 만들어졌는가(아니면 다른 판의
        # 원문이 적재돼 있다). 화면은 이 칸으로 「이미 적재된 문서」를 말한다 — 없으면 다시 연 적재 문서가 「아직 AI가 읽기 전」으로 보였다
        loaded = graph(lambda session: manual_graph.loaded(session, tenant, source['document_id']))
        result['previous_batch'] = loaded['batch'] if loaded else None
        result['loaded'] = dict(loaded, same_source=loaded['source_id'] == source['source_id']) if loaded else None
        # same_original: 이 문서에는 적재된 판이 없는데, 같은 원본 파일로 만든 판이 다른 문서로 적재돼 있으면 그 문서(document_id · 파일 이름 · 언제 ·
        # 누가 · 절차 수). 이미 적재한 파일을 「새 문서 등록」으로 다시 올린 경우다 — 화면이 그 사실과 [이 문서 개정]으로 가는 길을 올린 직후에 보인다
        result['same_original'] = None if loaded else graph(lambda session: manual_graph.loaded_original(
            session, tenant, source['sha256'], other_than=source['document_id']))
        return result

    @app.post('/api/kg/manuals/preview')
    async def upload(body: dict):
        """문서 올리기: {filename, data(base64), document_id?, request_id?}. 읽기는 쪽수만큼 걸리므로 맡긴다(progress.entrust) — 끝난 기록의 result 는
        {source_id}이고, 화면은 GET …/sources/{source_id}/preview 로 읽은 문서를 연다. request_id 가 없으면 읽은 문서를 바로 준다."""
        filename, data = body.get('filename'), body.get('data')

        def received():
            if not isinstance(data, str):
                raise ValueError('올린 파일의 내용이 오지 않았습니다. 파일을 다시 골라 올리세요.')
            if len(data) > ((MAX_BYTES + 2) // 3) * 4:
                raise ValueError(size_refusal(len(data) * 3 // 4))
            try:
                raw = base64.b64decode(data, validate=True)
            except Exception as exc:
                raise ValueError('파일이 온전히 오지 않았습니다(base64 형식이 아님). 다시 올리세요.') from exc
            if not raw:
                raise ValueError('빈 파일입니다. 내용이 있는 문서를 고르세요.')
            app.state.course.document(hashlib.sha256(raw).hexdigest())     # 저장 전에: 수업 단계는 제공 문서만 받는다
            return raw

        raw = await run(received)
        sha256 = hashlib.sha256(raw).hexdigest()

        def work(p):
            archive, document_id = archive_factory(), body.get('document_id')
            if not document_id and isinstance(filename, str):
                # 새 문서로 올린 파일이 같은 이름 · 같은 바이트로 이미 보관돼 있고 그 문서에 적재된 판이 없으면(올리기만 했거나 되돌린 문서) 그 문서를 다시 쓴다.
                # 전에는 올릴 때마다 새 문서가 생겨, 적재하지 않은 제공 문서의 줄을 누를 때마다 「보관한 원문」에 같은 원문이 한 건씩 늘었다(같은 파일 9건).
                # 다시 쓰면 그 원문의 이전 추출 결과도 이어 보인다. 적재된 판이 있는 문서는 다시 쓰지 않는다 — 개정은 문서를 골라(document_id) 올리는 길이고,
                # 고르지 않고 올리면 지금처럼 새 문서가 되어 응답의 same_original 이 그 문서의 개정으로 가는 길을 알린다.
                held = archive.documents_of(tenant, sha256, filename)
                if held:
                    loaded = graph(lambda session: manual_graph.loaded_documents(session, tenant))
                    document_id = next((d for d in held if manual_review.document_key(tenant, d) not in loaded), None)
            p.start('read')
            source = archive.save(tenant, filename, raw, document_id=document_id, tell=lambda done, total: p.count('read', done, total, '쪽'))
            p.done('read', f"{len(source['pages']):,}쪽" if source['media_type'] == 'application/pdf' else '')
            return {'source_id': source['source_id']} if body.get('request_id') else preview(source)
        return await progress.entrust(body.get('request_id'), 'manual_read', work, steps=[('read', '글자 읽기')], explain=refusal,
                                      name=str(filename or ''), subject=(sha256, filename, body.get('document_id') or None))

    @app.get('/api/kg/manuals/sources/{source_id}')
    async def source(source_id: str):
        return await run(lambda: archive_factory().get(tenant, source_id))

    @app.get('/api/kg/manuals/sources')
    async def sources(limit: int = 50, offset: int = 0):
        return await run(lambda: archive_factory().list(tenant, limit, offset))

    @app.get('/api/kg/manuals/sources/{source_id}/original')
    async def original(source_id: str):
        def work():
            archive = archive_factory()
            stored = archive.get(tenant, source_id)
            return Response(archive.original(tenant, source_id), media_type=stored['media_type'],
                            headers={'Content-Disposition': "attachment; filename*=UTF-8''" + quote(stored['filename'], safe='')})
        return await run(work)

    @app.get('/api/kg/manuals/sources/{source_id}/preview')
    @app.post('/api/kg/manuals/sources/{source_id}/preview')
    async def reopen(source_id: str):
        return await run(lambda: preview(archive_factory().get(tenant, source_id)))

    @app.post('/api/kg/manuals/changes')
    async def changes(body: dict):
        def work():
            plan = manual_review.validate(archive_factory(), tenant, body)
            app.state.course.document(archive_factory().get(tenant, plan['source_id'])['sha256'])
            return graph(lambda session: manual_graph.revision_preview(session, plan))
        return await run(work)

    @app.post('/api/kg/manuals/commit')
    async def commit(body: dict):
        """검토한 내용 적재. 쓰는 양이 많으면 몇 분이 걸리므로 맡긴다(progress.entrust — 끝난 기록의 result 가 적재 기록이다)."""
        def work(p):
            p.start('check')
            # All source/shape checks run before even opening the graph connection.
            plan = manual_review.validate(archive_factory(), tenant, body)
            app.state.course.document(archive_factory().get(tenant, plan['source_id'])['sha256'])
            if body.get('golden_questions'):
                app.state.course.action('documents.golden')
                # 질문의 꼴은 적재 전에 본다 — 적재한 뒤에 질문 꼴로 실패하면 적재는 됐는데 「적재하지 못함」(400)이 가고, 같은 배치로 다시 보내면 판본 충돌이 났다(03-16)
                manual_golden.validate_questions(body['golden_questions'])
            if body.get('method') == manual_extraction.CONTRACT or body.get('extraction') is not None:
                binding = body.get('extraction')
                if not isinstance(binding,dict) or not isinstance(binding.get('instance'),str):
                    raise ValueError('이 검토본이 어느 AI 추출에서 왔는지 알 수 없습니다. 문서를 다시 열어 추출 결과부터 검토하세요.')
                source = archive_factory().get(tenant,plan['source_id'])
                if approved_cache.covers(source):approved_cache.authorize(source)
                current = manual_cache.result(runtime(),archive_factory(),source,binding['instance'],plan['previous_batch'])['preview']
                if current is None or current['extraction'] != binding:
                    raise ValueError('검토한 뒤 이 문서의 AI 추출 결과가 바뀌었습니다. 새 추출 결과를 열어 다시 검토하세요.')
                plan['extraction'] = current['extraction']
                plan['page_reviews'] = current['page_reviews']
            def commit_with_rules(session):
                from . import skill_graph
                manual_knowledge.check_graph(session, plan, manual_graph.skill_id)   # C1: action values · rule inputs, before any write
                fms = sorted({p['failureMode'] for p in plan['procedures'] if p.get('failureMode')})
                plan['candidate_rules'] = {fm: session.execute_read(lambda tx, fm=fm: skill_graph.candidate_rules(tx, fm)) for fm in fms}
                p.done('check')
                p.start('write')
                return manual_graph.commit(session, plan, tell=lambda done, total: p.count('write', done, total, '개'))
            result = graph(commit_with_rules)
            p.done('write', f"절 {result['sections']:,} · 조치 방법 {result['procedures']:,} · 단계 {result['steps']:,}")
            audit('-', plan['by'], 'MANUAL_INGESTED', {key: result[key] for key in
                  ('batch', 'source_id', 'filename', 'sections', 'procedures', 'steps')})
            if body.get('golden_questions'):           # A118: ask right after the commit what this document made answerable
                try:
                    result['golden'] = start_golden(result['batch'], body['golden_questions'], plan['by'], body.get('golden_request_id'))
                except (ValueError, KeyError, HTTPException) as exc:
                    # 적재는 이미 끝났다 — 실패로 답하지 않고, 질문 확인을 시작하지 못한 까닭을 결과에 싣는다(그 문서의 질문 칸에서 다시 묻는다)
                    result['golden_error'] = str(getattr(exc, 'detail', None) or exc)
            return result
        return await progress.entrust(body.get('request_id'), 'manual_commit', work, explain=refusal, name=str(body.get('filename') or ''),
                                      steps=[('check', '원문 인용과 지금 지식 대조'), ('write', '지식 지도에 쓰기')], subject=body.get('batch'))

    def start_golden(batch, questions, by, request_id=None):
        record = graph(lambda session: manual_golden.batch_knowledge(session, tenant, batch))
        req = manual_golden.request(record, questions, by)
        inst = manual_golden.start(runtime(), req, request_id or str(uuid4()))
        audit('-', req['by'] or '-', 'MANUAL_GOLDEN_REQUESTED', dict(batch=batch, instance=inst['proc_inst_id'], questions=len(req['questions'])))
        return dict(batch=batch, instance=inst['proc_inst_id'], questions=len(req['questions']), knowledge_ids=len(req['knowledge']['ids']))

    @app.post('/api/kg/manuals/batches/{batch}/golden-questions')
    async def golden_questions(batch: str, body: dict):
        """A118 (r14 B3): which questions can the ontology answer because of this document? Opens one agent task that
        answers each question from the graph, citing this document's node ids; GET …/golden-report reads the result."""
        return await run(lambda: start_golden(batch, body.get('questions'), body.get('by'), body.get('request_id')))

    @app.get('/api/kg/manuals/batches/{batch}/golden-report')
    async def golden_report(batch: str, optional: bool = False):
        # A161-U1 (A160 결함 12): the portal asks "is there a report yet?" for every batch on screen; a 404 there is a red
        # console error in the browser for a normal state. optional=1 answers 200 with null instead; without it, 404 as before.
        if optional:
            def maybe():
                try:
                    return manual_golden.result(runtime(), batch)
                except KeyError:
                    return None
            return await run(maybe)
        return await run(lambda: manual_golden.result(runtime(), batch))

    @app.post('/api/kg/manuals/batches/{batch}/rollback')
    async def rollback(batch: str, body: dict):
        def work():
            result = graph(lambda session: manual_graph.rollback(session, tenant, batch, body.get('by')))
            audit('-', body['by'], 'MANUAL_ROLLED_BACK', result)
            return result
        return await run(work)

    @app.get('/api/kg/manuals/catalog')
    async def catalog():
        """C1: what a reviewed document may point at (components · symptoms · parts/suppliers · state variables · measures ·
        atomic actions with min/max · roles · decision tables with their inputs · existing failure modes/causes/skills).
        The review screen's pickers read this; the extraction agent gets the same object pinned as ontology_catalog."""
        return await run(lambda: graph(current_catalog))

    @app.get('/api/kg/manuals')
    async def history():
        def work():
            titles = archive_factory().titles(tenant)
            return [dict(row, title=titles.get(row.get('source_id'), '')) for row in graph(lambda session: manual_graph.history(session, tenant))]
        return await run(work)
