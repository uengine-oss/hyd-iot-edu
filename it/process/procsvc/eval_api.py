"""A4 (U6) — AI 판단 채점 HTTP (process 서비스). 순수 로직은 judgment_eval.py, 화면은 portal/www/evaluation.js,
개발용 CLI 는 workspace/개발/scripts/evaluate_judgment.py.

  GET    /api/eval/golden                 정답표(저장된 항목 — 처음엔 비어 있다) + 저장소 종류 + 판단 경로 안내 + 가중치
  POST   /api/eval/golden/items           {item, by}  항목 새로 적기 (모양 검사 + 인용 id 가 지식 그래프에 있는지)
  PUT    /api/eval/golden/items/{id}      {item, by}  항목 고치기
  DELETE /api/eval/golden/items/{id}?by=  항목 지우기
  GET    /api/eval/knowledge              지금 지식 상태 (그래프 지문 · 노드 · 관계 수 · 마지막 변경)
  GET    /api/eval/worker-candidates      채점할 수 있는 지난 처리 건 (에이전트 task 출력 + 제출된 판단이 있는 것)
  POST   /api/eval/runs                   {path: decide|evaluate, items?, repeats?, by, note?}  정답표 항목을 agent 로 N회 판단해 채점
                                          {path: worker, instances: [{instance, item?}], by, note?}  지난 처리 건의 실제 워커 판단을 채점
                                          request_id(화면이 만든 UUID)를 실으면 도는 동안 GET /api/progress/{request_id} 로 진행을 읽는다:
                                          정답표 읽기 → 지식 상태 읽기 → 항목(또는 처리 건)마다 하나씩 → 채점 기록 저장 (progress.py)
  GET    /api/eval/runs?limit=(1~100) · /api/eval/runs/{id} · /api/eval/compare?before=&after=
채점은 읽기 전용이다 — agent decide · evaluate 는 제출하지 않고, 처리 건 · 설비 명령 · 기준 데이터를 만들거나 바꾸지 않는다.
"""
from __future__ import annotations

import asyncio
import json
import logging
import urllib.error
import urllib.request
from uuid import uuid4

from fastapi import HTTPException
from pydantic import BaseModel, Field

from hydcommon.words import particle

from . import judgment_eval as je
from . import progress as progress_log

log = logging.getLogger('process.eval')
MAX_WORKER_INSTANCES = 50          # 마이그레이션 30 의 repeats 상한과 같다
LIST_LIMIT = (1, 100)              # 목록 요청(limit)의 범위 — 다른 목록 라우트(시험 비교 · 호출 기록)와 같은 꼴


class RunReq(BaseModel):
    path: str = 'decide'
    by: str
    items: list[str] | None = None
    repeats: int = Field(1, ge=1, le=je.MAX_REPEATS)
    instances: list[dict] | None = None
    note: str | None = None
    request_id: str | None = None


class GoldenReq(BaseModel):
    item: dict
    by: str


def _post(url: str, body: dict, timeout: float) -> dict:
    req = urllib.request.Request(url, data=json.dumps(body, ensure_ascii=False).encode(), headers={'Content-Type': 'application/json'}, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        raw = e.read().decode(errors='replace')
        try:                               # 본문 전체를 읽은 뒤 사유 칸을 꺼낸다 — 앞에서 자르고 읽으면 긴 거절 본문이 JSON 으로 읽히지 않아 원문이 사유로 남는다
            detail = json.loads(raw).get('detail')
        except (ValueError, AttributeError):
            detail = raw[:2000]
        e.reason_text = detail.get('reason') if isinstance(detail, dict) else str(detail)
        raise
    except urllib.error.URLError as e:
        raise ConnectionError(f'판단 서비스에 연결하지 못했습니다({e.reason}). 메뉴 아래 「서비스」가 모두 응답하는지 확인한 뒤 다시 채점하세요') from e


def http_decide(agent_url: str, timeout: float = 60.0):
    """규칙 판단: agent POST /api/agent/decide (정답표의 가정 사실을 넣는다). 409(근거 보류) · 404(후보 없음)는 '보류'로 채점되고,
    연결 실패는 ConnectionError(→ 503) — 0점으로 감추지 않는다."""
    def decide(item: dict) -> dict:
        try:
            return je.normalize_decision(_post(agent_url + '/api/agent/decide', {'asset': item['asset'], 'pattern': item['pattern'], 'facts': item.get('facts') or {}}, timeout))
        except urllib.error.HTTPError as e:
            reason = getattr(e, 'reason_text', '')
            if e.code in (404, 409):      # 화면에 보이는 문장 — HTTP 응답 코드는 싣지 않는다(학생이 읽을 말이 아니다, 2026-11-25 화면 탐사)
                return je.withheld(f'판단 보류: {reason}' if e.code == 409 else f'판단할 수 없음: {reason}')
            if e.code == 503:
                raise ConnectionError(f'에이전트가 판단할 수 없는 상태입니다: {reason}') from e
            return je.withheld(f'에이전트 오류 ({e.code}): {reason}', status='ERROR')
    return decide


def http_evaluate(agent_url: str, timeout: float = 120.0):
    """에이전트 읽기 평가: agent POST /api/agent/evaluate — 경보 하나를 전체 파이프라인으로 돌리되 제출하지 않는다.
    경보 id 는 채점 전용(EVAL-…)으로 만들어 실제 경보와 섞이지 않게 한다."""
    def evaluate(item: dict) -> dict:
        alert = {'alertId': 'EVAL-' + uuid4().hex[:10], 'asset': item['asset'], 'pattern': item['pattern'], 'state': 'RAISE', 'source': 'judgment-eval'}
        try:
            return je.normalize_evaluation(_post(agent_url + '/api/agent/evaluate', {'alert': alert}, timeout))
        except urllib.error.HTTPError as e:
            reason = getattr(e, 'reason_text', '')
            if e.code == 503:
                raise ConnectionError(f'에이전트가 판단할 수 없는 상태입니다: {reason}') from e
            return je.withheld(f'에이전트 오류 ({e.code}): {reason}', status='ERROR')
    return evaluate


def register(app, *, driver_factory, store_factory, agent_url: str, book: dict, runtime_factory, audit,
             decide_fn=None, evaluate_fn=None):
    judges = {'decide': decide_fn or http_decide(agent_url), 'evaluate': evaluate_fn or http_evaluate(agent_url)}
    stores: dict = {}

    def store():
        if 'store' not in stores:
            stores['store'] = store_factory()
        return stores['store']

    async def run(fn):
        try:
            return await asyncio.get_running_loop().run_in_executor(None, fn)
        except FileExistsError as exc:
            raise HTTPException(409, '같은 정답표 항목이 이미 저장돼 있습니다. 목록에서 그 항목을 눌러 고치세요') from exc
        except je.NotFound as exc:      # 찾는 것이 없을 때만 404 — 코드의 KeyError 는 서버 오류(500)로 둔다
            raise HTTPException(404, f'찾는 정답표 항목이나 채점 기록 · 처리 건이 없습니다({exc.args[0] if exc.args else exc}). 화면을 다시 읽은 뒤 고르세요') from exc
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
        except ConnectionError as exc:
            raise HTTPException(503, str(exc)) from exc

    def graph_read(fn):
        try:
            with driver_factory() as driver, driver.session() as session:
                return session.execute_read(fn)
        except Exception as exc:  # noqa: BLE001 — 지식 상태 · 이름 확인 없이 진행하면 전후 비교 · 정답표가 거짓이 된다
            raise ConnectionError(f'지식 그래프를 읽지 못했습니다: {str(exc)[:160]}') from exc

    def knowledge() -> dict:
        def read(tx):
            skip = je.NOT_KNOWLEDGE_LABELS
            return ([r.data() for r in tx.run(je.KNOWLEDGE_Q, skip=skip)], [r.data() for r in tx.run(je.KNOWLEDGE_RELS_Q, skip=skip)],
                    [r.data() for r in tx.run(je.KNOWLEDGE_NODES_Q, skip=skip)])
        rows, rels, nodes = graph_read(read)
        return je.knowledge_state(rows, rels, nodes)

    def unknown_ids(ids: list[str]) -> list[str]:
        q = 'UNWIND $ids AS i OPTIONAL MATCH (n {id: i}) WITH i, count(n) AS c WHERE c = 0 RETURN collect(i) AS missing'
        rows = graph_read(lambda tx: [r.data() for r in tx.run(q, ids=ids)])
        return list((rows[0] if rows else {}).get('missing') or [])

    def limit_of(limit) -> int:
        low, high = LIST_LIMIT
        if not isinstance(limit, int) or not low <= limit <= high:
            raise ValueError(f'limit: {low}~{high} 사이여야 합니다')
        return limit

    def by_of(by: str) -> str:
        if not isinstance(by, str) or not by.strip():
            raise ValueError('담당자 정보가 없어 저장하지 않았습니다. 화면을 새로 고친 뒤 다시 하세요')
        return by.strip()[:120]

    def fact_choices() -> dict:
        """정답표의 가정 사실 칸 — 기본 제공 현장의 넷과 지금 지식의 표 · 열에 이은 판단 입력(judgment_eval.fact_choices)."""
        return je.fact_choices(graph_read(lambda tx: [r.data() for r in tx.run(je.BOUND_INPUTS_Q)]))

    # ---------------------------------------------------------------- 정답표
    @app.get('/api/eval/golden')
    async def golden():
        items = await run(lambda: store().golden_list())
        from hydcommon.topics import ASSETS
        return {'items': items, 'storage': store().kind, 'paths': je.PATH_NOTES, 'weights': je.DEFAULT_WEIGHTS, 'max_repeats': je.MAX_REPEATS,
                'assets': list(ASSETS), 'facts': await run(fact_choices),
                'empty_note': None if items else '정답표가 비어 있습니다. 경보 상황마다 기대하는 원인, 1순위로 허용되는 조치, 빠져야 할 조치, 있어야 할 근거를 적어 저장하세요.'}

    def save(req: GoldenReq, create: bool, iid: str | None = None) -> dict:
        by = by_of(req.by)
        item = je.validate_item(req.item)
        if iid is not None and item['id'] != iid:
            raise ValueError(f"주소의 항목 id({iid})와 내용의 id({item['id']})가 다릅니다. 항목의 id는 바꿀 수 없습니다")
        missing = unknown_ids(je.referenced_ids(item))
        if missing:      # 화면은 지금 그래프에 있는 것만 고르게 한다(GET /api/eval/choices) — 여기에 걸리는 것은 그 사이 지식에서 지워진 항목이다
            raise ValueError('지금 지식 그래프에 없는 항목이 있습니다: ' + ', '.join(missing) + '. 지식에서 지워졌거나 이름이 바뀐 항목입니다. 그 줄을 빼고 목록에서 다시 고르세요')
        rec = store().golden_put(item, by, create=create)
        audit('-', by, 'JUDGMENT_GOLDEN_SAVED', {'item': item['id'], 'created': create, 'item_hash': rec['item_hash']})
        return rec

    @app.post('/api/eval/golden/items', status_code=201)
    async def golden_create(req: GoldenReq):
        return await run(lambda: save(req, True))

    @app.put('/api/eval/golden/items/{iid}')
    async def golden_update(iid: str, req: GoldenReq):
        return await run(lambda: save(req, False, iid))

    @app.delete('/api/eval/golden/items/{iid}')
    async def golden_delete(iid: str, by: str = ''):
        def work():
            who = by_of(by)
            store().golden_delete(iid)
            audit('-', who, 'JUDGMENT_GOLDEN_DELETED', {'item': iid})
            return {'deleted': iid}
        return await run(work)

    # ---------------------------------------------------------------- 지식 상태 · 후보
    @app.get('/api/eval/knowledge')
    async def knowledge_now():
        return je.public_knowledge(await run(knowledge))

    @app.get('/api/eval/choices')
    async def golden_choices():
        """정답표 칸마다 고를 수 있는 지식 항목 — 지금 그래프에 있는 것만(저장 때의 unknown_ids 와 같은 재료)."""
        rows = await run(lambda: graph_read(lambda tx: [r.data() for r in tx.run(je.CHOICES_Q, prefixes=je.choice_prefixes(), skip=je.NOT_KNOWLEDGE_LABELS)]))
        return je.golden_choices(rows)

    def runtime():
        rt = runtime_factory()
        if rt is None:
            from .instances import NOT_READY      # 런타임 모듈 — 이 모듈이 먼저 읽혀도 순환 import 가 되지 않게 여기서
            raise ValueError(NOT_READY)
        return rt

    def candidates(limit: int) -> list[dict]:
        rt = runtime()
        items = store().golden_list()
        choices = fact_choices()
        out = []
        for inst in rt.repo.list_instances(limit=max(limit * 4, 20), tenant_id=rt.tenant_id):
            c = je.instance_candidate(inst, book.get, tuple(choices))
            if not c:
                continue
            try:
                c['item'] = je.match_item(items, c, choices)['id']
                c['match_note'] = None
            except ValueError as exc:
                c['item'], c['match_note'] = None, str(exc)
            c.pop('judged_facts')
            out.append(c)
            if len(out) >= limit:
                break
        return out

    @app.get('/api/eval/worker-candidates')
    async def worker_candidates(limit: int = 20):
        return await run(lambda: candidates(limit_of(limit)))

    # ---------------------------------------------------------------- 채점 실행
    SAVE_STEP = ('save', '채점 기록 저장')

    def said(r: dict) -> str:
        """항목 하나의 채점 결과 한 줄(진행 기록에 적는다)."""
        if r['status'] in je.NOT_JUDGED:
            return f"{r['score']}점 · 판단이 나오지 않음 — {r['reason'] or '까닭 기록 없음'}"
        mark = lambda key: '맞음' if r['checks'][key]['ok'] else '틀림'   # noqa: E731
        return f"{r['score']}점 · 원인 {mark('cause')} · 1순위 조치 {mark('top')}"

    def server_run(req: RunReq, golden: list[dict], p) -> list[dict]:
        by_id = {it['id']: it for it in golden}
        wanted = req.items or list(by_id)
        if not wanted:
            raise ValueError('정답표가 비어 있습니다. 채점할 항목을 먼저 적으세요')
        items = []
        for i in wanted:
            if i not in by_id:
                raise je.NotFound(i)
            items.append(by_id[i])
        judge = judges[req.path]
        p.plan([(f'item:{n}', it['title']) for n, it in enumerate(items)] + [SAVE_STEP])
        results = []
        for n, it in enumerate(items):
            p.start(f'item:{n}')
            judged = []
            for k in range(req.repeats):
                judged.append(judge(it))
                if req.repeats > 1:
                    p.note(f'item:{n}', f'{k + 1}/{req.repeats}회 판단함')
            results.append(je.aggregate(it, judged, deterministic=req.path == 'decide'))
            p.done(f'item:{n}', f'항목 {n + 1}/{len(items)} 끝 · {said(results[-1])}')
        return results

    def worker_run(req: RunReq, golden: list[dict], p) -> list[dict]:
        if not req.instances:
            raise ValueError('채점할 처리 건(instances)을 하나 이상 고르세요')
        if len(req.instances) > MAX_WORKER_INSTANCES:
            raise ValueError(f'한 번에 채점할 처리 건은 {MAX_WORKER_INSTANCES}건까지입니다')
        rt = runtime()
        by_id = {it['id']: it for it in golden}
        groups: dict[str, list] = {}
        p.plan([(f'inst:{n}', f'처리 건 {n + 1}') for n in range(len(req.instances))]      # 이름은 그 건을 읽은 뒤 채워진다(안쪽 번호를 보이지 않는다)
               + [SAVE_STEP])
        for n, spec in enumerate(req.instances):
            p.start(f'inst:{n}')
            pid = spec.get('instance') if isinstance(spec, dict) else None
            if not pid:
                raise ValueError(f'instances[{n}].instance가 필요합니다')
            inst = rt.repo.get_instance(pid)
            if not inst:
                raise je.NotFound(pid)
            cand = je.instance_candidate(inst, book.get)
            if not cand:
                raise ValueError(f"처리 건 「{inst.get('proc_inst_name') or pid}」에는 채점할 AI 에이전트의 판단이 없습니다")
            if spec.get('item'):
                if spec['item'] not in by_id:
                    raise je.NotFound(spec['item'])
                item = by_id[spec['item']]
            else:
                item = je.match_item(golden, cand, fact_choices())
            judged = je.worker_judgement(cand, book.get(cand['decision_id']))
            groups.setdefault(item['id'], [item, [], []])
            groups[item['id']][1].append(judged)
            groups[item['id']][2].append({k: cand[k] for k in ('instance', 'name', 'status', 'started', 'decision_id', 'chosen_skill')})
            p.done(f'inst:{n}', f"처리 건 {n + 1}/{len(req.instances)} 끝 · 정답표 「{item['title']}」{particle(item['title'], '과')} 비교할 판단을 읽음"
                   + (f" — {judged['reason']}" if judged.get('reason') else ''), label=cand.get('name') or None)
        results = []
        for item, judged, cands in groups.values():
            r = je.aggregate(item, judged, deterministic=False)
            r['instances'] = cands
            results.append(r)
        return results

    @app.post('/api/eval/runs', status_code=201)
    async def create_run(req: RunReq):
        if req.path not in je.PATHS:
            raise HTTPException(400, f"path는 {' | '.join(je.PATHS)} 중 하나입니다")
        if not req.by.strip():
            raise HTTPException(400, '담당자 정보가 없어 채점하지 않았습니다. 화면을 새로 고친 뒤 다시 하세요')

        def work(p):
            p.start('golden')
            golden = store().golden_list()
            p.done('golden', f'항목 {len(golden)}개')
            p.start('knowledge')
            state = knowledge()
            p.done('knowledge')
            results = worker_run(req, golden, p) if req.path == 'worker' else server_run(req, golden, p)
            p.start('save')
            rec = je.new_run(path=req.path, by=req.by, repeats=req.repeats if req.path != 'worker' else max(r['repeats'] for r in results),
                             knowledge=state, results=results, note=req.note)
            store().put(rec)
            audit('-', rec['by'], 'JUDGMENT_EVALUATED', {'run': rec['id'], 'path': rec['path'], 'score': rec['summary']['score'], 'items': rec['summary']['items']})
            p.done('save', f"평균 {rec['summary']['score']}점 · 항목 {rec['summary']['items']}개")
            return {**rec, 'knowledge': je.public_knowledge(rec['knowledge'])}
        return await run(progress_log.tracked(req.request_id, 'eval_run', work, [('golden', '정답표 읽기'), ('knowledge', '지식 상태 읽기')]))

    @app.get('/api/eval/runs')
    async def list_runs(limit: int = 50):
        return await run(lambda: store().list(limit_of(limit)))

    @app.get('/api/eval/runs/{rid}')
    async def get_run(rid: str):
        rec = await run(lambda: store().get(rid))
        if not rec:
            raise HTTPException(404, '이 채점 실행의 기록이 없습니다. 지워졌을 수 있습니다')
        return {**rec, 'knowledge': je.public_knowledge(rec['knowledge'])}

    @app.get('/api/eval/compare')
    async def compare_runs(before: str, after: str):
        def work():
            a, b = store().get(before), store().get(after)
            if not a or not b:
                raise je.NotFound(before if not a else after)
            return je.compare(a, b)
        return await run(work)
