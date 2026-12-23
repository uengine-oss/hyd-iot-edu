"""Instance runtime wiring for the process service — 학생 PC 의 단 하나의 구성(처리 건 엔진 + Supabase PostgreSQL + AI 워커 하나).

main.py calls into this module at two points: startup and every Incident transition. 경보로 처리 건을 여는 길은 main 의 원천
접수 하나다(admit_alert). Everything else (hooks, the engine polling loop, HTTP routes) lives here.

    main.py ──build(ctx) · start_loops──▶ InstanceRuntime(PgRepo, definition, hooks) + polling loop
                                         (SUBMITTED → engine, 마감 지난 타이머 · 대기 행, 워커 임대 정리, 오래 붙잡힌 소비자)
            ──on_incident_update(inc)──▶ service tasks task:command / task:reobserve are turned in from Incident states
"""
from __future__ import annotations

from hydcommon.words import josa, particle
import asyncio
import inspect
import json
import logging
import os
import re
import urllib.request
from copy import deepcopy
from dataclasses import dataclass
from typing import Callable
from functools import partial

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from hydcommon.timeutil import now_iso, parse_iso
from . import course_policy, engine, instances, machine, procdb, reobs_series, work_orders
from .definition_registry import validate_definition
from .approval_hooks import DecisionDelivery, record_execution as _record_execution
from . import approval_part, business_monitor, execution_graph
from .current_approval import ApprovalReviewRequired
from .service_call import ServiceRefused, call as service_call

log = logging.getLogger("process.instance_mode")

#: 정의 파일 폴더 — 수업 경계 정본(course_policy.DEFINITIONS, 이 패키지 옆 definitions/) 하나를 가리킨다(P5-15 — 환경 변수 판이 따로 있었다)
DEFINITIONS_DIR = course_policy.DEFINITIONS
#: 기준 흐름 파일. 이름의 v22 는 이 모양(ProcessGPT 의 에이전트 단계 모양, A116)을 처음 낸 판본이고, 판본 번호는 파일 안의 version 이 정한다.
#: 내용을 바꾸면 version 을 올린다 — 이미 쓰던 DB 에서 기동이 무엇을 하는지는 _bootstrap_definition · _register_reference 가 정한다
#: (workspace/개발/tests/test_definition_upgrade.py 가 그 길을 잰다).
DEFINITION_FILE = "anomaly_response_v22.json"
POLL_INTERVAL_S = 2.0                            # the product polls every 5 s; faster here for the classroom
WORKER_URL = os.getenv("WORKER_URL", "http://agent-worker:8097")       # the cliagents worker's /health · /agents (monitoring, 회의 L434)
LEASE_SWEEP_EVERY = 30                                                 # × POLL_INTERVAL_S ≈ 1 min: 임대가 세 번 끝난 워커 실행 → FAILED (A-10)
# A151 (A148 item 70-A): how long startup waits for an unreachable DB before giving up and letting the restart policy act
STARTUP_DB_WAIT_S = 60.0
# C2 (확정 TODO C) 승인 뒤 실행 부품의 연결 · 수업 설정 (git 이력 39f447ce:문서/시스템/검증_기록/2026-10-09/c2-execution.md)
ENTERPRISE_URL = os.getenv("ENTERPRISE_URL", "http://enterprise-sim:8095")
# 정비 수행 모사: 실습 시뮬레이터 조작(현장 정비 대역)이지 설비 명령 경로(PLC)가 아니다. 컨테이너에서는 가상 설비 API 전용 망(compose sim-net)의 서비스 이름으로 간다 — 브로커가 있는 OT 망에는 붙지 않는다.
# 호스트에서 직접 띄우면 PLANT_SIM_URL=http://127.0.0.1:8000 (compose.yaml 이 컨테이너에는 항상 값을 넣는다).
PLANT_SIM_URL = os.getenv("PLANT_SIM_URL", "http://plant-sim:8000")
# 수업용 대기 압축: 기다리는 부품(시간 대기 · 입고 확인 · 정비 수행)과 그 경계 타이머만 배속 × 이 배율로 줄인다. 값은 compose.yaml 한 곳이
# 정한다(360 — 20배속에서 업무 시간 하루가 12초, 납기 5일이 1분). 여기 기본값은 compose 없이 띄울 때를 위한 같은 값이다.
WAIT_COMPRESSION = float(os.getenv("PROCESS_WAIT_COMPRESSION", "360"))
# 승인 뒤 MCP 호출 부품이 부르는 서버(이름 → tenants.mcp 와 같은 설정). 기본은 수업용 hyd-effects(메일 → Inbucket · CMMS 일정 · 처리 건 기록).
# 여기에 없는 이름은 tenants.mcp 에서 연결 검사를 통과한(설정 해시가 같은) 서버만 쓴다.
EFFECT_MCP_SERVERS = json.loads(os.getenv("EFFECT_MCP_SERVERS") or json.dumps(
    {"hyd-effects": {"type": "url", "url": "http://effects-mcp:8197/mcp", "transport": "streamable_http"}}))
# 하-04 · 하-05: 업무 시뮬레이터의 쓰기 끝점과 승인 뒤 메일 도구(effects-mcp)는 이 값이 맞는 호출만 받는다 — process 만 아는 값이다
# (에이전트 · 워커 · 포털에는 넘기지 않는다). 없으면 process 가 뜨지 않는다(main._startup).
CALLER_HEADER = "X-HYD-Process-Caller"
#: 승인 경로가 「현재 조건이 바뀌어 새 카드 검토(미리 보기 다시)가 필요」로 거절할 때의 409 코드 — 포털 · 점검이 문장 대신 이것으로 판정한다(G4-16)
REVIEW_REQUIRED = "review_required"


def caller_headers() -> dict:
    token = os.environ.get("PROCESS_CALLER_TOKEN", "")
    if not token:
        raise RuntimeError("PROCESS_CALLER_TOKEN이 설정되지 않아 업무 시스템 쓰기 · 승인 뒤 메일 도구를 부를 수 없습니다. 시작.bat을 다시 실행하세요")
    return {CALLER_HEADER: token}


ENTERPRISE_READS = {"part_quotes": ("/scm/quotes", "part"), "purchase_order": ("/erp/purchase_orders/{ref}", None),
                    "spare_stock": ("/erp/spare_stock", "part"), "maintenance_windows": ("/cmms/windows", "asset"),
                    "pm_status": ("/cmms/pm_status", "asset"), "task_standards": ("/cmms/tasks", "asset")}


@dataclass
class ProcessContext:
    """What the runtime needs from main.py — passed explicitly instead of importing main (no circular import)."""
    incidents: dict
    book: dict
    state: dict
    time_scale: float
    persist: Callable[[], None]
    audit: Callable[..., None]                      # (asset, actor, event, detail, incident=None)
    cypher: Callable[..., list]                     # (query, **params) -> rows   (Neo4j write transaction)
    exec_skill: Callable[[dict, dict], dict]        # (decision, item) -> enterprise transaction result
    approve_incident: Callable[..., dict]           # (incident, by, commands, at) -> action.cmd (송신 확인 뒤)
    get_loop: Callable[[], asyncio.AbstractEventLoop | None]
    check_approval: Callable[[dict, str, str], dict]  # must reread current policy/sources; explicit test double in unit tests
    after_incident: Callable | None = None
    reviews: Callable | None = None
    approval_receipts: Callable | None = None
    exec_compensation: Callable | None = None     # (request) → enterprise /api/exec with a compensation skill (A072)
    latest_tag: Callable[[str, str], float | None] | None = None   # C2: (asset, tag) → 최신값 (작업지시 뒤 재관측)
    tag_read_error: type[Exception] | None = None    # latest_tag 가 「읽지 못함」으로 올리는 예외(main.TagReadError) — 행 없음은 None
    window_series: Callable | None = None     # A161-G3: (incident, after, since) → 재관측 창의 값 흐름 (reobs_series.build 모양)
    plant_outside: Callable[[str], dict | None] | None = None   # (asset) → 그 설비의 마지막 바깥 변화 기록(main.outside_record), 받은 적 없으면 None


_runtime: instances.InstanceRuntime | None = None
_ctx: ProcessContext | None = None
_poll_task: asyncio.Task | None = None
_poll_status: dict = {"status": "preparing", "last_success_at": None, "failure_kind": None}
EVENTS_PAGE_MAX = 5000        # A161-G4: one /api/events page at most (the instance view itself reads instances.EVENTS_WINDOW)
PAYLOAD_CHUNK_CHARS = 200_000 # A161-G2: one /api/event-payloads chunk


def current() -> instances.InstanceRuntime | None:
    return _runtime


def runtime_readiness() -> dict:
    """Read the actual loop state without I/O or exposing connection exceptions."""
    status = dict(_poll_status)
    if _poll_task is None:
        status["status"] = "preparing"
    elif _poll_task.done():
        status["status"] = "cancelled" if _poll_task.cancelled() else "stopped"
    return {**status, "ready": status["status"] == "ready"}


# ---------------------------------------------------------------- lifecycle
async def event_stream(repo, since: str | None, is_disconnected, interval: float = 0.5, keepalive_s: float = 15.0,
                       fetch: Callable | None = None, ts_key: str = "timestamp", history: int = 60):
    """처리 기록(events)은 커밋 뒤에 붙인 흐름 위치(stream_cursor)로 읽는다 — 늦게 커밋된 기록이 앞선 시각 뒤에 숨지 않게.
    알림은 fetch · ts_key 를 주어 시각 커서로 읽는다(inbox_api)."""
    if fetch is None:
        fetch, ts_key = repo.list_stream_events, 'stream_cursor'
    async for frame in _event_frames(repo, since, is_disconnected, interval, keepalive_s, fetch, ts_key, history):
        yield frame


def _sse_id(e: dict, ts_key: str) -> str:
    """Carry the selected cursor as SSE id; automatic reconnect resumes inclusively and deduplicates event IDs."""
    ts = str(e.get(ts_key) or "").replace("\n", "")
    return f"id: {ts}\n" if ts else ""


async def _event_frames(repo, since, is_disconnected, interval, keepalive_s, fetch, ts_key, history):
    seen: set[str] = set()
    cursor = since
    if cursor is None:
        for e in await asyncio.to_thread(fetch, None, history):          # a short history so the panel is not empty
            seen.add(e["id"]); cursor = max(cursor or "", str(e.get(ts_key) or ""))
            yield "event: history\n" + _sse_id(e, ts_key) + "data: " + json.dumps(e, ensure_ascii=False, default=str) + "\n\n"
    idle = 0.0
    while not await is_disconnected():
        rows = await asyncio.to_thread(fetch, cursor, 300)
        fresh = [e for e in rows if e["id"] not in seen]
        if fresh:
            for e in fresh:
                ts = str(e.get(ts_key) or "")
                if cursor is None or ts > cursor:
                    cursor, seen = ts, {e["id"]}
                else:
                    seen.add(e["id"])
                yield _sse_id(e, ts_key) + "data: " + json.dumps(e, ensure_ascii=False, default=str) + "\n\n"
            idle = 0.0
        else:
            idle += interval
            if idle >= keepalive_s:
                idle = 0.0
                yield ": keepalive\n\n"
        await asyncio.sleep(interval)


def build(ctx: ProcessContext, repo: procdb.PgRepo | None = None, clock: Callable | None = None) -> instances.InstanceRuntime:
    """Create the runtime (repo + definition + hooks) and make it current. No background tasks — unit-testable.
    repo: 기본은 SUPABASE_DSN 의 PgRepo(시험은 시험 DB 의 PgRepo). clock: () → 지금(UTC) — 엔진의 모든 시각 판정이 이것을 쓴다."""
    global _runtime, _ctx
    _ctx = ctx
    repo = repo or procdb.PgRepo()
    defn = _bootstrap_definition(repo, os.getenv('TENANT_ID','hyd'))
    # B4: 기준 흐름 = 기동 파일(PROCESS_DEFINITION_FILE)의 판본 — 배포된 학생 판본으로 기동해도 "기준 흐름으로 되돌리기"는 이 판본으로 간다.
    # P10: 그 판본 원문을 먼저 등록해 둔다(운영 포인터 · 머리의 마지막 등록 원문은 아래 런타임이 기동 정의로 둔다)
    seed = engine.Definition.load(DEFINITIONS_DIR / DEFINITION_FILE)
    base_problem = _register_reference(repo, seed, defn, os.getenv('TENANT_ID','hyd'))
    engine.configure_wait_compression(WAIT_COMPRESSION)
    _runtime = instances.InstanceRuntime(repo, defn, _hooks(ctx), time_scale=ctx.time_scale,
                                        tenant_id=os.getenv('TENANT_ID','hyd'), consumer=f"process-engine:{procdb.consumer_name()}",
                                        clock=clock)
    triage = _runtime.register_definition(json.loads((DEFINITIONS_DIR/'alert_triage_v1.json').read_text(encoding='utf-8')))
    _runtime.base_version, _runtime.reference_ids, _runtime.base_problem = seed.raw['version'], {seed.id, triage['id']}, base_problem
    from . import ask
    ask.register_definition(_runtime, DEFINITIONS_DIR)     # B5: 에이전트에게 질문하기 (제공 정의 ask_agent — 판본은 파일이 정한다)
    handover_raw = json.loads((DEFINITIONS_DIR/'shift_handover_v1.json').read_text(encoding='utf-8'))
    _runtime.register_definition(handover_raw)
    _attach_diagrams(repo, _runtime.tenant_id, [seed.raw, handover_raw])
    log.info("instance runtime: definition %s@%s (%d activities), repo %s", defn.id, defn.raw.get('version'),
             len(defn.activities), type(repo).__name__)
    return _runtime


def _attach_diagrams(repo, tenant_id: str, definitions: list[dict]) -> None:
    """기본 제공 흐름의 그림: 정의 파일 옆의 `<정의 id>.bpmn`(bpmn.io 에서 배치한 파일)을 그 정의 판본의 그림으로 붙인다 — 화면은 학생이 가져온
    흐름과 같은 길(GET /api/flows/{id}/versions/{v}/bpmn)로 읽어 배치 그대로 그린다. 그림 파일이 없는 흐름(단계가 하나뿐인 흐름)은 화면이 정의에서
    그림을 만든다. 그림이 정의와 어긋나면(요소 · 선 · 이름) 붙이지 않고 까닭을 남긴다 — 그림은 보이는 꼴이라 기동을 막지 않는다."""
    from . import bpmn_store
    store = bpmn_store.FlowStore(repo, tenant_id)
    for raw in definitions:
        path = DEFINITIONS_DIR / f"{raw['processDefinitionId']}.bpmn"
        if not path.is_file():
            continue
        try:
            xml = bpmn_store.provided_diagram(raw, path.read_text(encoding='utf-8'))
        except bpmn_store.DiagramMismatch as e:
            log.warning("흐름 그림 %s 이(가) 정의 %s@%s와 어긋나 붙이지 않았습니다: %s", path.name, raw['processDefinitionId'], raw.get('version'), e)
            continue
        store.attach_diagram(raw['processDefinitionId'], raw['version'], xml)


def _register_reference(repo, seed: engine.Definition, booted: engine.Definition, tenant_id: str) -> str | None:
    """P10 (audit2 2026-10-23): 사람이 배포한 판본으로 기동하면(booted ≠ seed) 기준 파일 판본은 런타임이 등록하지 않는다 — 저장소 갱신으로 파일이
    새 판본이 되면 [기준 흐름으로 되돌리기]가 '등록되지 않은 정의 판본', [기준과 비교]가 '기준 판본 원문이 없습니다'로 막혔다. 기준 판본을
    불변 등록한다(운영 포인터는 그대로 — 등록은 배포가 아니다). 같은 번호에 다른 원문이 이미 있으면 등록하지 않고 사유를 돌려준다
    (flow_deploy 가 되돌리기 · 비교를 그 사유로 거절 — 같은 번호의 다른 원문으로 조용히 되돌리지 않게). 기동은 막지 않는다."""
    if booted.raw.get('version') == seed.raw.get('version'):
        return None                                     # InstanceRuntime 이 기동 정의(= 기준 파일)를 이미 등록했다
    try:
        repo.upsert_proc_def(deepcopy(seed.raw), tenant_id)
    except ValueError as e:
        problem = (f'기준 파일 {DEFINITION_FILE}의 판본 {seed.id}@{seed.raw.get("version")}{particle(seed.raw.get("version"), "을")} 등록하지 못해 기준으로 되돌리거나 비교할 수 '
                   f'없습니다. 같은 판본 번호로 다른 원문이 이미 등록돼 있습니다({e}). 기준 파일의 판본 번호를 올리세요')
        log.error("instance mode: %s", problem)
        return problem
    log.info("instance mode: reference version %s@%s registered (deployed version %s kept)", seed.id, seed.raw.get('version'),
             booted.raw.get('version'))
    return None


def _bootstrap_definition(repo, tenant_id: str) -> engine.Definition:
    """U4 (TODO 4): the file (PROCESS_DEFINITION_FILE) is only the first seed. Once a deployed ("운영") version exists in the DB
    for that definition id — set by the deploy/rollback API or an earlier seed — startup loads *that* version and the file is
    not consulted, so a deployment survives restarts and a changed file no longer silently switches the alert flow."""
    seed = engine.Definition.load(DEFINITIONS_DIR / DEFINITION_FILE)
    deployed = repo.deployed_version(seed.id, tenant_id)
    last = repo.list_deployments(seed.id, tenant_id, limit=1)
    if last and last[0].get('action') in ('seed', 'reset'):
        # B4: nobody deployed this id through the API (only a boot seed or the migration backfill of the old "last registered"
        # pointer) — the file is still the reference, as before U4. A person's deploy/rollback is what survives restarts.
        # 「기준 흐름으로 되돌리기」(reset)는 「기준 판본을 쓴다」는 요청이다 — 그 뒤 기준 파일의 판본이 올라가면 새 기준 판본을 따른다. 전에는 되돌린 적
        # 있는 PC 만 옛 기준 판본에 머물렀다(화면은 「기준 흐름의 다른 판본」 — 한 번 더 되돌려야 새 기준이 됐다).
        return seed
    if deployed and deployed != seed.raw.get('version'):
        row = repo.get_proc_def(seed.id, tenant_id, version=deployed)
        if not row or not row.get('definition'):
            raise LookupError(f'배포 판본 {seed.id}@{deployed}의 정의 원문이 없습니다 (proc_def_version)')
        log.info("instance mode: deployed version %s@%s is used instead of the seed file %s", seed.id, deployed, DEFINITION_FILE)
        return engine.Definition.from_dict(row['definition'])
    return seed


def start_loops(rt: instances.InstanceRuntime, ctx: ProcessContext) -> None:
    """The background polling loop — build() 와 갈라 두어 main.py 가 기동에서 build() 만 다시 해 볼 수 있다. 도는 이벤트 루프 안에서 부른다."""
    global _poll_task
    if _poll_task is not None and not _poll_task.done():
        raise RuntimeError("instance polling already running")
    _poll_status.update(status="preparing", last_success_at=None, failure_kind=None)
    _poll_task = asyncio.create_task(_polling())


async def stop_loops() -> None:
    """끄기(main._shutdown): 엔진 폴링을 취소하고 그 바퀴가 끝날 때까지 기다린다. 폴링이 없으면 아무것도 하지 않는다."""
    global _poll_task
    task, _poll_task = _poll_task, None
    if task is None or task.done():
        return
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass


def _transient_db_errors() -> tuple[type[BaseException], ...]:
    from hydcommon.pg import TRANSIENT      # 일시 장애의 기준은 그 한 곳
    return TRANSIENT


def _refused_db_error() -> type[BaseException]:
    from hydcommon.pg import DbRefused      # 서버가 연결을 받지 않음(다시 해도 같다)의 기준도 그 한 곳 — TRANSIENT 의 한 갈래라 먼저 가른다
    return DbRefused


async def retry_startup(step: Callable[[], object], what: str, state: dict, budget_s: float | None = None,
                        first_delay: float = 2.0):
    """기동 단계 하나를 DB 일시 장애(hydcommon.pg.TRANSIENT)를 견디며 돌린다. 연결 하나는 hydcommon.pg.connect 한 곳이 맺는다 — 한 번 기다림 3초,
    다 합쳐 7초 안에 다시 맺어 보고, 그래도 안 되면 DbUnreachable(OperationalError 의 한 갈래)로 실패한다. 이 함수는 그 위에서 기동 단계 전체를
    2, 4, 8, 16초 … 쉬며 다시 하고, 쉰 시간의 합은 budget_s(기본 PROCESS_STARTUP_DB_WAIT_S = 60초)를 넘지 않는다. 그동안 /healthz 는 준비되지 않음이다
    (기동이 끝나기 전 uvicorn 은 아무것도 내지 않고, 끝난 뒤에도 state['startup_db_error'] 가 지워질 때까지 503). 연결 오류가 아닌 실패와 예산이 끝나도
    닿지 않는 DB 는 그대로 올린다. 서버가 답했지만 연결을 받지 않은 것(DbRefused — 틀린 암호 · 없는 계정 · 없는 DB)은 다시 해도 같으므로 쉬며 다시 하지
    않고 그 참 까닭으로 곧장 올린다(전에는 일시 장애와 같이 60초를 다 쉰 뒤에 실패했다 — pg.connect 가 다시 맺지 않는 것과 같은 기준). A151(2026-10-08): DB 가 멈춘 동안 다시 켠 process 가 첫 연결 실패로 기동 중에 죽고 compose 재시작 정책으로만
    살아났다(RestartCount 0→1)."""
    budget = STARTUP_DB_WAIT_S if budget_s is None else budget_s
    transient = _transient_db_errors()
    waited, delay, attempt = 0.0, first_delay, 0
    while True:
        attempt += 1
        try:
            out = step()
            if inspect.isawaitable(out):
                out = await out
        except transient as exc:
            state['startup_db_error'] = f"{what}: {type(exc).__name__}: {str(exc)[:200]}"
            if isinstance(exc, _refused_db_error()):
                log.error("startup %s: DB refused the connection — not retrying: %s", what, exc.detail)
                raise
            pause = min(delay, budget - waited)
            if pause <= 0:
                log.error("startup %s: DB still unreachable after %d attempts / %.0f s of waiting; giving up", what, attempt, waited)
                raise
            log.warning("startup %s: DB unreachable (attempt %d, %s); retrying in %.0f s", what, attempt, type(exc).__name__, pause)
            await asyncio.sleep(pause)
            waited += pause
            delay *= 2
            continue
        state.pop('startup_db_error', None)
        if attempt > 1:
            log.info("startup %s: DB reachable after %d attempts (%.0f s of waiting)", what, attempt, waited)
        return out


def sweep_worker_leases(rt: instances.InstanceRuntime) -> int:
    """A097 · A-10: 임대가 세 번 끝난 워커 실행을 FAILED 로 — 사람이 [닫기]로 닫을 수 있게(A082). 엔진 폴링의 정리 주기에서 돈다."""
    n = rt.repo.expire_worker_leases()
    if n:
        log.warning("worker lease sweep: %d run(s) marked FAILED after %d expired claims", n, procdb.MAX_CLAIMS)
    return n


def poll_round(rt: instances.InstanceRuntime, tick: int) -> list[str]:
    """폴링 한 바퀴(B-11). 일마다 따로 가둔다 — 처리 건 하나 · 일 하나의 예외가 타이머 발화나 다른 일을 멈추지 않는다(처리 건 단위
    격리는 각 일 안에서 한다). 돌려줌 = 실패한 일의 이름(비면 성공)."""
    steps = [("engine", rt.poll_once), ("timers", rt.fire_timeouts), ("clear wait", lambda: rt.hooks.clear_wait_timeouts(rt._now()))]
    if tick % LEASE_SWEEP_EVERY == 0:
        steps.append(("worker leases", lambda: sweep_worker_leases(rt)))
        # 워커가 끝낸 일(질문에 답한 뒤 이어진 실행 …)과, 이 규칙이 생기기 전에 쌓인 지난 일의 알림도 읽음으로
        steps.append(("task notices", lambda: rt.repo.settle_task_notifications(rt.tenant_id)))
    failed = []
    for name, step in steps:
        try:
            step()
        except Exception:  # noqa: BLE001 — 기록하고 다음 일로(실패는 /healthz 의 runtime.failure_kind 로 보인다)
            log.exception("instance polling: %s failed", name)
            failed.append(name)
    return failed


async def _polling() -> None:
    """The completion polling of ProcessGPT: SUBMITTED rows → engine; boundary timers; worker leases ~1 min."""
    tick = 0
    try:
        while True:
            await asyncio.sleep(POLL_INTERVAL_S)
            tick += 1
            failed = await _in_executor(poll_round, _runtime, tick)
            if failed:
                _poll_status.update(status="failed", failure_kind=", ".join(failed))
            else:
                _poll_status.update(status="ready", last_success_at=now_iso(), failure_kind=None)
    except asyncio.CancelledError:
        _poll_status.update(status="cancelled")
        raise
    except Exception as exc:
        _poll_status.update(status="stopped", failure_kind=type(exc).__name__)
        log.warning("instance polling stopped (%s)", type(exc).__name__)
        raise
    finally:
        if _poll_status["status"] != "cancelled":
            _poll_status.update(status="stopped")


def _in_executor(fn, *args):
    return asyncio.get_running_loop().run_in_executor(None, fn, *args)


def _schedule(fn, *args) -> None:
    """처리 건 갱신을 작업 스레드에 맡긴다(어느 스레드에서든 — main.py 가 기동 때 남긴 루프). 실패는 fn 이 그 처리 건 기록에 남기고
    (instances.on_incident_update 의 _isolated), 그래도 새어 나온 예외는 로그에 남긴다(P1-17 — 버린 future 의 예외가 묻히지 않게)."""
    loop = _ctx.get_loop() if _ctx else None
    if loop is None:
        raise RuntimeError('흐름 엔진이 아직 켜지는 중이라 사건 갱신을 처리 건에 넘기지 못했습니다')

    def done(future):
        if not future.cancelled() and future.exception() is not None:
            log.error('scheduled %s failed', getattr(fn, '__name__', fn), exc_info=future.exception())
    loop.call_soon_threadsafe(lambda: loop.run_in_executor(None, fn, *args).add_done_callback(done))


# ---------------------------------------------------------------- entry points main.py calls
def on_incident_update(inc: machine.Incident) -> None:
    if _runtime is not None:
        _schedule(_runtime.on_incident_update, inc.state, inc.id, inc.cleared)


# ---------------------------------------------------------------- hooks: how the runtime touches the Incident / decision world of main.py
def _hooks(ctx: ProcessContext) -> instances.Hooks:
    from .rework_effects import collect as collect_rework_effects
    delivery = DecisionDelivery(ctx)
    def open_incident(alert: dict, recovery_policy: dict) -> dict:
        from . import definition
        existing = _open_incident_for(ctx, alert.get("alertId"))
        if existing:
            if existing.asset != alert.get('asset') or existing.pattern != alert.get('pattern'):
                raise ValueError('같은 경보 번호로 연 사건이 있는데 설비나 경보 종류가 다릅니다. 새 경보면 새 경보 번호로 보내세요')
            if existing.state in definition.TERMINAL and existing.reason != 'UNSUPPORTED_ALERT_PATTERN':
                # 끝난 사건(처리 건 없이 남아 닫힌 사건 — P1-30 정리 포함)의 경보 id 로 새 처리 건을 열지 않는다. 받는 배포 흐름이 없는 경보의
                # 사건은 처음부터 끝난 상태(현장 검토)라 그 처리 건을 다시 열 때 같은 사건을 쓴다
                raise ValueError(f'경보 {alert.get("alertId")}의 사건은 이미 끝났습니다({definition.state_label(existing.state)}). 같은 경보로 다시 열지 않습니다')
            return {"id": existing.id}
        # 현장 검토(triage)로 연 사건: 이 경보 종류를 받는 배포 흐름이 없다(Incident.supported — 경보 발생 응답 _route_reply 와 같은 까닭)
        triage = recovery_policy is not None and recovery_policy.get('route') == 'triage'
        card = {"alert": alert, "causes": [], "citations": [],
                "summary": (f"경보 {alert.get('pattern')}{particle(str(alert.get('pattern')), '을')} 받는 배포된 흐름이 없어 현장 검토가 필요합니다"
                            if triage else "AI 에이전트의 판단을 기다리는 중입니다")}
        inc = machine.Incident.from_card(machine.new_incident_id(), card,recovery_policy=recovery_policy)
        inc.outside_at_open = ctx.plant_outside(inc.asset) if ctx.plant_outside is not None else None
        machine.on_card(inc)
        ctx.incidents[inc.id] = inc
        ctx.persist()
        ctx.audit(inc.asset, "process", "INCIDENT_OPENED", {"alertId": inc.alert_id, "via": "instance"}, incident=inc.id)
        return {"id": inc.id}

    def update_incident_card(inc_id: str, card: dict) -> None:
        """사건 카드 = 이 처리 건이 등록한 판단의 원인 진단(instances.incident_card — 서버가 만든 카드). 원천 경보는 사건이 연 그대로 둔다."""
        inc = ctx.incidents.get(inc_id)
        if inc is None:
            raise ValueError(f'판단의 원인 진단을 저장할 사건({inc_id}) 기록을 찾지 못했습니다')
        if not inc.supported:
            raise ValueError('받는 흐름이 없어 현장 검토로 간 경보라 원인 진단을 저장하지 않습니다')
        if inc.state != 'AWAITING_APPROVAL':
            from .definition import state_label
            raise ValueError(f'승인을 기다리는 사건이 아니라(지금 사건: {state_label(inc.state)}) 원인 진단을 바꾸지 않습니다')
        inc.card = dict(card, incident=inc.id, alert=inc.card.get('alert'))
        ctx.persist()

    def approve_commands(inc_id: str, commands: list[dict], by: str, at=None) -> dict:
        inc = ctx.incidents.get(inc_id)
        if inc is None:
            raise ValueError(NO_INCIDENT.format(inc_id))
        return ctx.approve_incident(inc, by, commands, at)

    def command_unsent(inc_id: str, cmd_id: str) -> bool:
        return _incident_change(inc_id, lambda inc, fx: machine.on_command_send_failed(inc, cmd_id, "보내던 도중에 끊김", fx))

    def flow_approved(inc_id: str, by: str) -> bool:
        return _incident_change(inc_id, lambda inc, fx: machine.on_flow_approved(inc, by, fx))

    def repeat_alert(inc_id: str, alert: dict) -> bool:
        return _incident_change(inc_id, lambda inc, fx: machine.on_repeat(inc, alert, fx))

    def alert_taken_over(inc_id: str, by: dict) -> bool:
        return _incident_change(inc_id, lambda inc, fx: machine.on_taken_over(inc, by, fx))

    def incident_yielded(inc_id: str) -> bool:
        return _incident_change(inc_id, lambda inc, fx: machine.on_yielded(inc, fx))

    def _incident_change(inc_id: str, change) -> bool:
        """사건 전이 하나(machine.on_*) → 저장 · 감사 · 처리 건 갱신. change(inc, fx) 가 False 면 아무것도 하지 않는다."""
        inc = ctx.incidents.get(inc_id)
        if inc is None:
            raise ValueError(NO_INCIDENT.format(inc_id))
        fx = work_orders._Audit()
        changed = change(inc, fx)
        if changed:
            ctx.persist()
            for event in fx.events:
                ctx.audit(event["asset"], event["actor"], event["event"], event["detail"], incident=inc.id)
            if ctx.after_incident:
                ctx.after_incident(inc)
        return bool(changed)

    def ack_timeout(inc_id: str, cmd_id: str) -> bool:
        return _incident_change(inc_id, lambda inc, fx: machine.on_ack_timeout(inc, cmd_id, fx))

    def reobserve_started(inc_id: str, cmd_id: str | None, repaired: bool = False) -> bool:
        return _incident_change(inc_id, lambda inc, fx: machine.on_reobserve_started(inc, cmd_id, fx, repaired))

    def reobservation_extended(inc_id: str, cmd_id: str | None, reading: dict, extension: int, seconds: float) -> bool:
        return _incident_change(inc_id, lambda inc, fx: machine.on_reobservation_extended(inc, cmd_id, reading, extension, seconds, fx))

    def reobservation_verdict(inc_id: str, cmd_id: str | None, passed: bool, reading: dict, extensions: int) -> bool:
        return _incident_change(inc_id, lambda inc, fx: machine.on_reobservation(inc, cmd_id, passed, reading, extensions, fx))

    def incident_state(inc_id: str) -> str | None:
        inc = ctx.incidents.get(inc_id)
        return inc.state if inc is not None else None

    def open_incidents() -> list[tuple[str, str]]:
        from . import definition
        return [(inc.id, inc.created) for inc in list(ctx.incidents.values()) if inc.state not in definition.TERMINAL]

    def alert_end(inc_id: str) -> dict | None:
        """해제를 보내는 곳이 없는 경보(재고 · 정기 정비 · 오일 분석)의 끝 — 업무 시스템의 지금 값이나 사람이 할 일(business_monitor.alert_end). 네트워크
        읽기라 사건을 옮기는 잠금(machine.STATE_LOCK) 밖에서 먼저 읽는다. 해제를 보내는 원천의 경보면 None."""
        inc = ctx.incidents.get(inc_id)
        if inc is None:
            raise ValueError(NO_INCIDENT.format(inc_id))
        return business_monitor.alert_end((inc.card or {}).get('alert') or {}, enterprise_read)

    def process_ended(inc_id: str, end_label: str, *, reached_end: bool, approved: bool) -> bool:
        end = alert_end(inc_id) if reached_end else None          # 끝까지 못 간 처리 건은 값과 상관없이 책임자 확인이다(machine.closing)
        return _incident_change(inc_id, lambda inc, fx: machine.on_process_ended(inc, end_label, fx, reached_end=reached_end, approved=approved, alert_end=end))

    def reopen_incident(inc_id: str, request_id: str, by: str, role: str, reason: str, effects: dict) -> bool:
        return _incident_change(inc_id, lambda inc, fx: machine.on_rework_reopen(inc, request_id, by, role, reason, effects, fx, outside=plant_outside(inc.asset)))

    def reopen_for_recheck(inc_id: str, request_id: str, by: str, reason: str) -> bool:
        return _incident_change(inc_id, lambda inc, fx: machine.on_recheck_reopen(inc, request_id, by, reason, fx, outside=plant_outside(inc.asset)))

    def incident_snapshot(inc_id: str) -> dict | None:
        inc=ctx.incidents.get(inc_id)
        return {'state':inc.state,'cleared':inc.cleared,'cmdId':inc.cmd_id,'reason':inc.reason,'ackDueAt':inc.ack_due_at,
                'criterion':inc.recovery,'closing':inc.closing,'takenOver':inc.taken_over,
                'repeats':machine.repeats_view(inc.repeat_count,inc.repeats),
                # 지금 판단이 시작된 단계 행 — 흐름이 다시 판단으로 돌아온 적이 없으면 None(instances._round_rows)
                'round':next((s['request_id'] for s in reversed(inc.superseded) if s.get('kind')=='recheck'),None)} if inc is not None else None

    def decision_option(decision_id: str, option_id: str) -> dict | None:
        d = ctx.book.get(decision_id) or {}
        return next((o for o in d.get("options", []) if o["id"] == option_id), None)

    def exec_enterprise(decision_id: str, item: dict) -> dict:
        d = ctx.book.get(decision_id)
        if d is None or not d.get("chosen"):
            return {"ok": False, "unreachable": False, "error": "승인한 조치 후보의 기록을 찾지 못해 업무 시스템에 보내지 않았습니다", "code": item.get("code"),
                    "system": item.get("system")}
        inc = work_orders.prepare(ctx, d, item) if item.get('code') == 'WO_CREATE' else None
        result = ctx.exec_skill(d, item)
        if item.get('code') == 'WO_CREATE' and result.get('ok') is True:
            if not isinstance(result.get('ref'), str) or not result['ref'].strip():
                result = dict(result, ok=False, error='정비 시스템(CMMS)이 정비 요청 번호를 돌려주지 않아 등록됐는지 알 수 없습니다')
        _record_execution(d, result)
        ctx.persist()
        if item.get('code') == 'WO_CREATE' and result.get('ok') is True:
            work_orders.confirm(ctx, inc, item, result)
        return result

    def plant_outside(asset: str) -> dict | None:
        return ctx.plant_outside(asset) if ctx.plant_outside is not None else None

    def disturbed(inc_id: str | None, asset: str, window_outside: dict | None, since: str | None = None) -> dict | None:
        """설비에서 잰 값을 조치의 효과로 볼 수 없는 까닭 — 지금 판단이 시작된 뒤(사건이 없으면 그 단계가 시작된 since 뒤) 보호 정지가 있었거나
        ({'trip': 이름} — 펌프가 서서 식은 값이다), 승인한 길 밖에서 설비가 바뀌었다({'outside': 기록}). 없으면 None. 사건이 열릴 때 설비 상태를 아직 못
        받았으면 window_outside(그 단계가 시작될 때의 기록)와 견준다. 같은 경보로 연 다른 처리 건이 그 뒤에 낸 설비 명령도 이 조치 밖의 변화다
        (machine.other_command)."""
        inc = ctx.incidents.get(inc_id) if inc_id else None
        trip = machine.active_trip(asset, list(ctx.incidents.values()), since=inc.since if inc is not None else since)
        if trip:
            return {'trip': trip}
        change = (machine.outside_change((inc.outside_at_open if inc is not None else None) or window_outside, plant_outside(asset))
                  or (machine.other_command(inc, list(ctx.incidents.values())) if inc is not None else None))
        return {'outside': change} if change else None

    def close_incident_result(inc_id: str, level: str, summary: str, at, *, registered: bool, approved: bool, alert_end: dict | None,
                              measured_later: bool) -> bool:
        from . import definition
        return _incident_change(inc_id, lambda inc, fx: machine.on_result_report(
            inc, level, summary, fx, clear_wait_s=definition.clear_wait_s(inc.asset, ctx.time_scale), now=at,
            registered=registered, approved=approved, alert_end=alert_end, measured_later=measured_later))

    def clear_wait_timeouts(at) -> int:
        """결과 보고(정상) 뒤 원천 경보 해제를 기다리는 사건 가운데 마감이 지난 것을 책임자 확인으로(machine.on_clear_timeout). 돌려줌 = 넘긴 사건 수.
        처리 건은 이미 끝났으므로 작업 행의 마감이 아니라 사건 기록의 마감(clear_due_at)으로 판정한다 — process 가 다시 켜져도 저장한 마감으로 잇는다."""
        due = [inc.id for inc in list(ctx.incidents.values()) if inc.state == 'AWAITING_CLEAR']
        return sum(_incident_change(inc_id, lambda inc, fx: machine.on_clear_timeout(inc, at, fx)) for inc_id in due)

    def recovery_reading(inc_id: str, since: str | None = None, after: str = "action", window_outside: dict | None = None) -> dict | None:
        """사건의 회복 기준 태그 최신값 · 경보 해제 · (since 가 있으면) 재관측 창의 값 흐름. after = 'command' | 'action'(창의 종류 — 설비 명령을 낸 뒤인가).
        trip · outside 가 있으면 창의 값은 조치의 효과가 아니다(disturbed)."""
        inc = ctx.incidents.get(inc_id)
        if inc is None or inc.recovery is None:
            return None
        tag, op, limit = inc.recovery
        if ctx.latest_tag is None:
            raise ValueError('시계열(TimescaleDB) 읽기가 연결되지 않아 회복을 판정할 수 없습니다')
        reason = None
        try:
            value = ctx.latest_tag(inc.asset, tag)
        except (ctx.tag_read_error or ()) as e:     # P5-05: 값 없음(None)과 읽기 실패를 가른다 — 실패 까닭을 판정 기록에 싣는다
            value, reason = None, str(e)
        inside = value is not None and (value < limit if op == "<" else value >= limit)
        reading = {"tag": tag, "op": op, "limit": limit, "value": value, "inside": inside, "cleared": bool(inc.cleared),
                   "criterion": f"{tag} {op} {limit}", **({"reason": reason} if reason else {}),
                   **(disturbed(inc_id, inc.asset, window_outside) or {})}
        if since and ctx.window_series is not None:
            # A161-G3: the re-observation window (since = its start) — the trend goes on the reading (the step's
            # REOBSERVATION event) and on the Incident (reobsSeries)
            try:
                series = ctx.window_series(inc, after, since)
            except Exception as e:  # noqa: BLE001 — the trend is supporting evidence; the verdict never waits for it, but the gap is recorded
                log.warning("re-observation series for %s could not be read", inc_id, exc_info=True)
                series = reobs_series.unavailable(f"효과 확인 구간의 값을 읽지 못했습니다: {type(e).__name__}: {str(e)[:200]}", tag=tag, op=op,
                                                  limit=limit, since=since, until=None, after=after, extensions=inc.reobs_extensions)
            if series:
                reading["series"] = series
                machine.record_reobs_series(inc, series)
                ctx.persist()
        return reading

    def _runtime_server(server: str, call) -> dict:
        """등록 · 검사 도장 확인 → 비밀 자리표시자 채우기 → call(spec, entry) → 비밀 값 가리기. 실패는 status · error 로 답한다.
        서버에 연결하기 전에 멈춘 실패(등록 없음 · 검사 도장 없음 · 비밀 값 없음)는 sent=False 를 싣는다 — 서버에 아무것도 보내지 않았다."""
        from . import mcp_check, mcp_secrets
        try:
            entry = _effect_server(server)
            spec = mcp_check.normalize(entry)
        except (LookupError, ValueError) as e:
            return {"status": "failed", "error": str(e), "error_kind": "config", "sent": False}
        rt = current()
        if rt is None:
            return {"status": "failed", "error": instances.NOT_READY, "error_kind": "config", "sent": False}
        try:            # G2: ${SECRET:KEY} 는 부르기 직전에만 채운다 — 값이 없으면 빈 토큰으로 부르지 않고 사유로 멈춘다
            spec, used = mcp_secrets.runtime_spec(rt.repo, rt.tenant_id, server, entry)
            spec = mcp_check.normalize(spec)
        except mcp_secrets.SecretError as e:
            return {"status": "failed", "error": e.reason, "error_kind": "secret", "sent": False}
        # 서버가 토큰을 되돌려 줘도(오류 본문 · 에코) 영수증 · 감사 · 처리 기록에 값이 남지 않게
        return mcp_secrets.redact(call(spec, entry), used)

    def mcp_call(server: str, tool: str, arguments: dict, key: str) -> dict:
        from . import mcp_check
        return _runtime_server(server, lambda spec, entry: mcp_check.call_effect(spec, tool, arguments, idempotency_key=key, timeout=20.0))

    def mcp_read(server: str, tool: str, arguments: dict) -> dict:
        """G3 읽기 확인: 포털 써 보기와 같은 판정(mcp_check.call — 호출 직전 다시 받은 목록에서 read_only_verdict, 강사 확인 목록 포함).
        쓰기 도구면 tools/call 없이 status=refused 로 돌아온다."""
        from . import mcp_check, mcp_registry
        return _runtime_server(server, lambda spec, entry: mcp_check.call(spec, tool, arguments, 20.0,
                                                                         confirmed=frozenset(mcp_registry.confirmed_of(entry))))

    def _effect_server(name: str) -> dict:
        if name in EFFECT_MCP_SERVERS:
            entry = EFFECT_MCP_SERVERS[name]       # process 설정의 승인 뒤 쓰기 서버 — process 만 아는 값을 실어 부른다(하-04)
            return dict(entry, headers={**(entry.get("headers") or {}), **caller_headers()})
        from . import mcp_registry
        rt = current()
        servers = mcp_registry.store_for(rt.repo).servers(rt.tenant_id) if rt is not None else {}
        entry = servers.get(name)
        if entry is None:
            # 흐름 단계가 가리키는 서버가 지워졌거나 이름이 틀렸다 — 무엇을 하면 풀리는지 말한다(이 문장이 처리 건의 단계 실패 문장으로 그대로 간다)
            from hydcommon.words import josa
            raise LookupError(josa(f"도구 서버 '{name}'", '이') + " 등록되어 있지 않습니다. [도구 연결]에서 같은 이름으로 등록하세요")
        gate = ((entry.get(mcp_registry.META_KEY) or {}).get("gate") or {}) if isinstance(entry, dict) else {}
        if name not in mcp_registry.BASE_SERVERS and gate.get("fingerprint") != mcp_registry.fingerprint(entry):
            from hydcommon.words import josa
            raise LookupError(josa(f"도구 서버 '{name}'", '은') + " 지금 설정으로 연결 검사를 통과하지 않았습니다. [도구 연결]에서 [연결 검사]를 하세요")
        return entry

    return instances.Hooks(new_incident=open_incident, update_incident_card=update_incident_card, approve_commands=approve_commands, command_unsent=command_unsent,
                           flow_approved=flow_approved,
                           repeat_alert=repeat_alert, alert_taken_over=alert_taken_over, incident_yielded=incident_yielded, reobserve_started=reobserve_started, alert_end=alert_end,
                           next_approval=delivery.await_next, ask_again=delivery.ask_again, finalize_decision=delivery.finalize,
                           incident_state=incident_state, incident_snapshot=incident_snapshot,
                           open_incidents=open_incidents, process_ended=process_ended,
                           decision_option=decision_option, get_decision=lambda did: ctx.book.get(did), approve_decision=delivery.prepare,
                           preview_decision=delivery.preview, approve_review=delivery.prepare_review,
                           validate_approval=delivery.validate, deliver_approval=delivery.deliver,
                           check_rejection=delivery.check_rejection, reject_decision=delivery.reject, close_decision=delivery.close_unapproved,
                           pending_decisions=lambda: [(d['id'], ((d.get('origin') or {}).get('process_scope') or {}).get('instance'))
                                                      for d in list(ctx.book.values()) if d.get('state') == 'PENDING_APPROVAL'],
                           approval_effects=delivery.effects, rework_effects=lambda inst: collect_rework_effects(ctx, inst),
                           reopen_incident=reopen_incident, reopen_for_recheck=reopen_for_recheck, exec_compensation=ctx.exec_compensation,
                           exec_enterprise=exec_enterprise, record_cypher=ctx.cypher, query_cypher=ctx.cypher,
                           ensure_actor_schema=lambda: ctx.cypher(execution_graph.ACTOR_CONSTRAINT_Q), audit=ctx.audit,
                           enterprise_read=enterprise_read, mcp_call=mcp_call, mcp_read=mcp_read, plant_restore=plant_restore,
                           recovery_reading=recovery_reading,
                           read_tag=ctx.latest_tag, close_incident_result=close_incident_result, clear_wait_timeouts=clear_wait_timeouts,
                           ack_timeout=ack_timeout,
                           reobservation_extended=reobservation_extended, reobservation_verdict=reobservation_verdict,
                           plant_outside=plant_outside, disturbed=disturbed)


def enterprise_read(name: str, params: dict) -> dict:
    """C2: enterprise-sim 읽기(견적 · 발주 · 재고 · 예정된 정비 시간). 실패는 ServiceRefused — 값 없이 진행하지 않는다."""
    from urllib.parse import quote, urlencode
    path, key = ENTERPRISE_READS[name]
    params = dict(params or {})
    if "{ref}" in path:
        path = path.replace("{ref}", quote(str(params.pop("ref")), safe=""))
    return service_call(ENTERPRISE_URL, "업무 시스템", path + (("?" + urlencode({k: v for k, v in params.items() if v is not None})) if params else ""))


def _earlier_text(earlier: list[dict]) -> str:
    """새로 연 처리 건이 이어받은 앞 처리 건이 어떻게 됐는지(instances._take_over) — 없으면 빈 글."""
    ended, left = ([e['name'] for e in earlier if e['ended'] is done] for done in (True, False))
    names = lambda rows: ' · '.join(f'「{n}」' for n in dict.fromkeys(rows))      # noqa: E731
    return ((f". 승인을 기다리던 앞 처리 건({names(ended)})은 이 처리 건에 넘기고 끝냈습니다" if ended else "")
            + (f". 앞 처리 건({names(left)})은 아직 열려 있습니다. 처리 건 화면에서 마무리하세요" if left else ""))


def _route_reply(rt, policy: dict, admitted: dict) -> dict:
    """경보 발생이 어디로 갔는가 — 바깥 프로그램이 200 만 받고 자기 흐름이 안 열린 것을 모르지 않게(사람 입력 경보의 route_text 와 같은 꼴)."""
    target = admitted.get('definition') or policy['target']
    name = rt.definition_for({'proc_def_id': target['definition'], 'proc_def_version': target['version'], 'tenant_id': rt.tenant_id}).name
    response = policy['route'] == 'response'
    again = admitted.get('repeat')
    text = (f"같은 설비에서 같은 경보로 연 처리 건이 아직 진행 중이라 새로 열지 않고 그 처리 건에 적었습니다(또 울림 {again}번째). "
            "새 처리 건은 그 처리 건이 끝난 뒤에 울린 경보부터 열립니다" if again else
            f"「{name}」 흐름으로 처리 건을 열었습니다{_earlier_text(admitted.get('earlier') or [])}" if response else
            f"이 경보({policy['pattern']})를 받는 배포된 흐름이 없어 현장 검토로 보냈습니다. 현장 검토에서 처리하거나, 이 경보를 받는 흐름을 배포하세요")
    return {'route': policy['route'], 'definition': dict(target, name=name), 'instance': admitted.get('instance'), 'incident': admitted.get('incident'),
            **({'repeat': again} if again else {}), 'text': text}


def _duplicate_alert_text(rt, alert: dict, pid: str | None) -> str:
    """같은 경보(alertId)를 다시 받았을 때의 거절 문장 — 그 경보가 연 처리 건이 지금 진행 중인지 끝났는지를 사실대로 말한다(전에는 끝난 처리 건도
    「이미 열린 처리 건」이라고 했다). 바깥 감지 프로그램은 이 문장에서 「이미 열린 처리 건」 · 「이미 받았습니다」를 찾아 이어 간다."""
    inst = rt.repo.get_instance(pid) if pid else None
    if inst is None:
        return f"이 경보({alert.get('alertId')})는 이미 받았습니다. 그 경보로 연 처리 건 기록은 지금 없습니다. 새로 난 경보면 새 경보 번호(alertId)로 보내세요"
    if inst.get('status') == 'RUNNING':
        return f"이 경보로 이미 열린 처리 건이 있습니다: {pid}"
    return (f"이 경보({alert.get('alertId')})는 이미 받았습니다. 처리 건 {pid}에서 처리했습니다(끝난 곳: {rt._end_label(inst)}). "
            "새로 난 경보면 새 경보 번호(alertId)로 보내세요")


def _cleared_reply(rt, alert: dict, admitted: dict) -> dict:
    """경보 해제를 어느 사건 · 처리 건에 붙였고 사건이 어떻게 됐는가."""
    from . import definition
    inc, state = admitted.get('incident'), admitted.get('state')
    rows = rt.repo.list_instances(None, 1, rt.tenant_id, inc) if inc else []
    label = definition.state_label(state) if state else '알 수 없음'
    return {'alertId': alert.get('alertId'), 'state': 'CLEAR', 'incident': inc, 'incident_state': state,
            'instance': rows[0]['proc_inst_id'] if rows else None,
            'text': f"경보가 풀린 것을 사건 {inc}에 적었습니다(지금 사건: {label})"}


def plant_restore(asset: str, targets: list[str], approved: dict) -> dict:
    """C2 정비 수행 모사: plant-sim POST /api/fault {asset, type: restore, targets, approved}. 응답을 그대로 돌려준다(ok 표시 추가).
    targets = 승인한 조치 방법이 지식에서 줄인다고 한 외란 변수 id(service_parts.maintenance_scope) — 가상 설비는 그것만 되돌린다.
    approved = 이 복구를 낸 승인 뒤 단계 {instance, step, approved_by} — 가상 설비는 승인한 길의 변화로 보고 바깥 변화로 세지 않는다."""
    body = {"asset": asset, "type": "restore", "targets": list(targets), "approved": dict(approved)}
    try:
        return dict(service_call(PLANT_SIM_URL, "설비 시뮬레이터", "/api/fault", body), ok=True)
    except ServiceRefused as e:          # 사유를 남기고 실패로(부품이 이 결과로 단계를 실패시킨다)
        return {"ok": False, "error": str(e), "unreachable": e.unreachable, "detail": e.raw}


NO_INCIDENT = "사건 기록({})을 찾지 못했습니다"


def _open_incident_for(ctx: ProcessContext, alert_id: str | None) -> machine.Incident | None:
    return next((i for i in list(ctx.incidents.values()) if i.owns_alert(alert_id)), None)


# ---------------------------------------------------------------- agent worker monitoring
def _get_json(url: str, timeout: float = 2.0) -> dict:
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.loads(r.read())


def worker_status(url: str = WORKER_URL) -> dict:
    """/health (runs_in_flight · polls · handled · last_poll) and /agents (which CLIs are installed) of the cliagents worker.
    AI 워커는 기본 서비스다 — 닿지 않으면 그 사실과 까닭을 쉬운 말(error)로, 원문은 error_detail 로 돌려준다(이 화면은 상태 보기라 예외로 올리지 않는다)."""
    out = {"url": url, "reachable": False, "agent_orch": "cliagents", "health": None, "agents": [], "error": None, "error_detail": None}
    try:
        out["health"] = _get_json(f"{url}/health")
        out["reachable"] = True
    except Exception as e:  # noqa: BLE001
        out["error"] = "AI 에이전트를 실행하는 서비스에 닿지 않습니다. 시작.bat으로 시스템을 다시 켜거나 점검.bat 결과를 확인하세요"
        out["error_detail"] = f"{type(e).__name__}: {str(e)[:120]}"
        return out
    try:
        out["agents"] = (_get_json(f"{url}/agents") or {}).get("agents") or []
    except Exception as e:  # noqa: BLE001
        out["error"] = "AI 에이전트를 실행하는 서비스는 켜져 있지만 쓸 수 있는 AI 도구 목록을 읽지 못했습니다"
        out["error_detail"] = f"agents: {type(e).__name__}: {str(e)[:120]}"
    return out


# ---------------------------------------------------------------- HTTP routes (런타임이 없으면 503 instances.NOT_READY)
UNREAD = '이미 나간 조치를 확인하지 못했습니다. 잠시 뒤 다시 하세요. '


class StartReq(BaseModel):
    alert: dict | None = None
    definition_id: str | None = None
    version: str | None = None
    event_id: str | None = None
    variables: dict = Field(default_factory=dict)
    name: str | None = None


class DefinitionReq(BaseModel):
    definition: dict


class RollbackReq(BaseModel):
    by: str = Field(min_length=1, max_length=200)
    reason: str = Field(min_length=1, max_length=2000)


class DeployReq(RollbackReq):
    version: str = Field(min_length=1, max_length=200)
    # P9: 시작.bat 이 부르는 수업 흐름 설치(course_bootstrap — 프로세스 안 호출만, course_policy 가 그 밖은 거절)만 True — 포털의 [기준 흐름으로 되돌리기]가 남기는 '수업 흐름' 배포
    class_flow: bool = False


class SubmitReq(BaseModel):
    output: dict | None = None
    by: str | None = None


class ApproveReq(BaseModel):
    decision: str                       # approval_part.APPROVE | approval_part.REJECT
    option: str | None = None           # 고른 안의 구분 값(설정 key, 기본 slot) — 반려에는 없다
    by: str
    role: str
    reason: str = ""


class CloseReq(BaseModel):
    by: str
    reason: str


class SelectReq(BaseModel):
    decision: str
    option: str
    by: str                             # 포털의 "나"(user:*) — 누가 승인했는지 모르는 승인은 받지 않는다(A-04)
    role: str
    reason: str = ""
    fan_pct: float | None = None
    load_pct: float | None = None
    review_id: str | None = None


class RejectCardReq(BaseModel):
    decision: str
    by: str
    role: str
    reason: str = Field(min_length=1, max_length=2000)


class ReviewReq(BaseModel):
    decision: str
    option: str
    parameters: dict = Field(default_factory=dict)


class HumanResponseReq(BaseModel):
    job_id: str
    answer: str
    by: str | None = None      # 비어 있으면 이름을 지어 넣지 않고 400(inbox.NOT_A_PERSON)으로 거절한다 — 다른 사람 행동과 같은 사유


class ReassessmentReq(BaseModel):
    deferral_id: str = Field(min_length=1,max_length=200)
    request_id: str = Field(min_length=1,max_length=200)
    by: str = Field(min_length=1,max_length=200)
    reason: str = Field(min_length=1,max_length=2000)


class ApprovalRetryReq(BaseModel):
    by: str
    role: str


class ApprovalDiscardReq(ApprovalRetryReq):
    reason: str = Field(min_length=1, max_length=2000)
    request_id: str = Field(min_length=1, max_length=200)


class ReworkReq(ApprovalDiscardReq):
    workitem_id: str
    snapshot_token: str = Field(min_length=64, max_length=64)


class EffectReq(ApprovalDiscardReq):
    effects: list[str] | None = None


def _rt() -> instances.InstanceRuntime:
    if _runtime is None:
        raise HTTPException(503, instances.NOT_READY)
    return _runtime


def mount(app: FastAPI, *, admit_alert: Callable) -> None:
    """admit_alert(alert) → 접수 결과(async, main 의 원천 접수) — 강의 도우미가 경보로 처리 건을 열 때도 같은 길로 간다(B-10)."""
    @app.get("/api/process/mode")
    def process_mode_info():
        """처리 엔진이 지금 무엇으로 도는가 — 처리 방식은 하나(처리 건 엔진)라 그 칸은 없다(P1-22). runtime 은 폴링 상태(runtime_readiness):
        켜지는 중 · 실패면 화면이 「실시간 꺼짐」 대신 그 까닭을 보인다."""
        rt = _runtime
        return {"definition": rt.defn.id if rt else None,
                "deployed_version": rt.repo.deployed_version(rt.defn.id, rt.tenant_id) if rt else None,
                "time_scale": rt.time_scale if rt else None, "engine": rt.consumer if rt else None, "runtime": runtime_readiness()}

    @app.get("/api/process/definition")
    def process_definition():
        """The deployed version of the alert definition — what the next RAISE opens (U4)."""
        try:
            return _rt().deployed_definition().raw
        except LookupError as e:
            raise HTTPException(409, str(e))

    from . import flow_deploy
    flow_deploy.mount(app, lambda: _runtime)    # B4: /api/flows/deployments · /api/flows/deploy-reset · /api/flows/deploy-compare

    @app.get('/api/process/definitions/{definition_id}/versions')
    async def definition_versions(definition_id: str):
        """U4: every registered version with the deployed one marked, deployability (validate_definition) and the deployment history."""
        try:
            return await _in_executor(_rt().definition_status, definition_id)
        except LookupError as e:
            raise HTTPException(404, str(e))

    @app.get('/api/process/definitions/{definition_id}/compare')
    async def compare_definition_versions(definition_id: str, from_version: str, to_version: str):
        """U4: added / removed / changed steps, flows, conditions, variables, roles and forms between two versions, as people read it."""
        try:
            return await _in_executor(_rt().compare_definitions, definition_id, from_version, to_version)
        except LookupError as e:
            raise HTTPException(404, str(e))

    @app.post('/api/process/definitions/{definition_id}/deploy')
    async def deploy_definition(definition_id: str, req: DeployReq):
        """U4: make a version the one new alerts open. Refused unless it passes validate_definition; open instances keep theirs."""
        try:
            rt = _rt()
            # 배포 이력의 「누가」는 포털의 「나」(등록된 사람)만. 수업 흐름 설치(class_flow — 서버 안 호출만, course_policy 문지기)는 시작이 하는 일이라
            # flows_api 와 같은 이름(BOOTSTRAP_ACTOR)으로 남긴다
            from .flows_api import BOOTSTRAP_ACTOR
            return await _in_executor(lambda: rt.deploy_definition(definition_id, req.version,
                                                                   BOOTSTRAP_ACTOR if req.class_flow else rt.person(req.by), req.reason,
                                                                   class_flow=req.class_flow))
        except PermissionError as e:
            raise HTTPException(403, str(e))
        except LookupError as e:
            raise HTTPException(404, str(e))
        except ValueError as e:
            raise HTTPException(409, str(e))

    @app.post('/api/process/definitions/{definition_id}/rollback')
    async def rollback_definition(definition_id: str, req: RollbackReq):
        """U4: back to the version deployed before the current one."""
        try:
            rt = _rt()
            return await _in_executor(lambda: rt.rollback_definition(definition_id, rt.person(req.by), req.reason))
        except PermissionError as e:
            raise HTTPException(403, str(e))
        except LookupError as e:
            raise HTTPException(404, str(e))
        except ValueError as e:
            raise HTTPException(409, str(e))

    @app.get('/api/process/definitions')
    async def list_definitions():
        rt = _rt()
        rows = await _in_executor(rt.repo.list_definitions, rt.tenant_id)
        deployed = {}
        for r in rows:
            if r['id'] not in deployed:
                deployed[r['id']] = await _in_executor(rt.repo.deployed_version, r['id'], rt.tenant_id)
        return [{'id':r['id'],'name':r.get('name'),'version':r['prod_version'],'registered_at':r.get('registered_at'),
                 'deployed':r['prod_version']==deployed.get(r['id']),'deployed_version':deployed.get(r['id'])} for r in rows]

    @app.get('/api/process/definitions/{definition_id}')
    async def get_definition(definition_id: str, version: str):
        rt = _rt()
        row = await _in_executor(lambda: rt.repo.get_proc_def(definition_id, rt.tenant_id, version=version))
        if row is None:
            raise HTTPException(404, '그 흐름 판본이 없습니다. 판본 목록을 새로 고치세요')
        return row['definition']

    @app.post('/api/process/definitions', status_code=201)
    async def publish_definition(req: DefinitionReq):
        rt = _rt()
        try:
            defn = validate_definition(req.definition)          # 검사 한 번(P1-34) — 틀린 정의는 400
        except ValueError as e:
            raise HTTPException(400,str(e))
        try:
            return await _in_executor(rt.store_definition, defn)
        except ValueError as e:                                  # 같은 판본 번호에 다른 원문 — 409
            raise HTTPException(409,str(e))

    @app.get("/api/events/stream")
    async def events_stream(request: Request, since: str | None = None):
        """A091: server-sent stream of the product's events table (agent tool calls, task transitions, human answers …).
        처리 기록 패널이 새 기록을 이 흐름으로 받는다(처리 건 화면의 단계 · 값은 따로 다시 읽는다)."""
        # A browser retry keeps the original URL but sends its newer last id.
        since = request.headers.get("last-event-id") or since or None
        return StreamingResponse(event_stream(_rt().repo, since, request.is_disconnected), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    @app.get("/api/instances")
    async def list_instances(status: str | None = None, limit: int = 100, incident: str | None = None, page: bool = False, before: str | None = None,
                             kind: str | None = None, q: str | None = None, since: str | None = None, until: str | None = None, asset: str | None = None):
        """처리 건 목록(새것부터). page=true 면 이어 읽는 꼴 {instances, has_more, before, counts} — 다음 쪽은 before=<그 값>. kind = case(사건 처리 건) ·
        job(질문하기 · 문서 등록이 여는 것), status = RUNNING · ENDED, q = 번호 · 이름 · 설비 · 경보 번호의 일부, since · until = 시작한 때(ISO)."""
        rt = _rt()
        cap = min(max(limit, 1), 500)
        if not page:
            if before or kind or q or since or until or asset:
                raise HTTPException(400, 'before · kind · q · since · until · asset은 page=true와 함께 씁니다')
            rows = await _in_executor(rt.repo.list_instances, status, cap, rt.tenant_id, incident)
            return await _in_executor(_list_rows, rt, rows)
        if kind not in (None, 'case', 'job'):
            raise HTTPException(400, "kind는 case 또는 job입니다")
        try:
            start, end = (parse_iso(x) if x else None for x in (since, until))
        except ValueError:
            raise HTTPException(400, 'since · until은 2026-12-23T00:00:00+09:00 같은 시각이어야 합니다')
        try:
            got = await _in_executor(partial(rt.repo.page_instances, rt.tenant_id, limit=cap, before=before, status=status, kind=kind,
                                             q=(q or '').strip() or None, since=start, until=end, asset=asset))
        except LookupError as e:
            raise HTTPException(404, str(e))
        rows = await _in_executor(_list_rows, rt, got['rows'])
        return {'instances': rows, 'has_more': got['has_more'], 'before': rows[-1]['proc_inst_id'] if got['has_more'] else None, 'counts': got['counts']}

    def _list_rows(rt, rows: list[dict]) -> list[dict]:
        rt.annotate_list(rows)
        # List cards need the outcome badge, never complete proposals/source documents.
        fields = {'result_report': ('level', 'verdict', 'ok', 'status', 'outcome', 'notice'),
                  'test_run': ('ok', 'verdict'), 'goods_receipt': ('ok',)}
        for row in rows:
            values = engine.variables(row)
            summary = []
            for key in ('asset', 'incident', 'recovered', 'received', *fields):
                value = values.get(key)
                if key in fields and isinstance(value, dict):
                    value = {k: v for k in fields[key] if isinstance(v := value.get(k), (str, bool, int, float))}
                if isinstance(value, (str, bool, int, float, dict)):
                    summary.append({'key': key, 'value': value})
            row['variables_data'] = summary
            for detail_field in ('initial_variables', 'variable_sources', 'flow_state'):
                row.pop(detail_field, None)
        return rows

    @app.get("/api/instances/{proc_inst_id}")
    async def get_instance(proc_inst_id: str):
        try:
            view = await _in_executor(_rt().instance_view, proc_inst_id)
        except instances.InstanceRemoved as e:
            raise HTTPException(404, str(e))
        if view is None:
            raise HTTPException(404, '그 처리 건이 없습니다. 처리 건 목록을 새로 고치세요')
        return view

    @app.get("/api/instances/{proc_inst_id}/graph")
    async def get_instance_graph(proc_inst_id: str):
        """The instance as the ontology's Execution layer holds it (ProcessInstance · WorkItem · INSTANCE_OF · EXECUTES · ASSIGNED_TO · ROLE_BOUND)."""
        try:
            view = await _in_executor(_rt().execution_view, proc_inst_id)
        except instances.InstanceRemoved as e:
            raise HTTPException(404, str(e))
        if view is None:
            raise HTTPException(404, '그 처리 건이 없습니다. 처리 건 목록을 새로 고치세요')
        return view

    @app.get('/api/instances/{proc_inst_id}/rework-preview')
    async def preview_rework(proc_inst_id: str, workitem_id: str):
        try:
            return await _in_executor(_rt().preview_rework, proc_inst_id, workitem_id)
        except KeyError as e:
            raise HTTPException(404, str(e))
        except (ValueError, LookupError) as e:
            raise HTTPException(409, str(e))
        except OSError as e:
            raise HTTPException(503, UNREAD + str(e)[:200])

    @app.get('/api/instances/{proc_inst_id}/effects')
    async def instance_effects(proc_inst_id: str):
        """External effects of the case with reversibility, receipts and what still blocks rework (A072)."""
        try:
            return await _in_executor(_rt().effects_view, proc_inst_id)
        except KeyError as e:
            raise HTTPException(404, str(e))
        except (ValueError, LookupError) as e:
            raise HTTPException(409, str(e))
        except OSError as e:
            raise HTTPException(503, UNREAD + str(e)[:200])

    @app.post('/api/instances/{proc_inst_id}/effects/compensate')
    async def compensate_effects(proc_inst_id: str, req: EffectReq):
        try:
            return await _in_executor(_rt().compensate_effects, proc_inst_id, req.request_id, req.by, req.role, req.reason, req.effects)
        except PermissionError as e:
            raise HTTPException(403, str(e))
        except KeyError as e:
            raise HTTPException(404, str(e))
        except (ValueError, LookupError) as e:
            raise HTTPException(409, str(e))
        except OSError as e:
            raise HTTPException(503, UNREAD + str(e)[:200])

    @app.post('/api/instances/{proc_inst_id}/effects/review')
    async def review_effects(proc_inst_id: str, req: EffectReq):
        try:
            return await _in_executor(_rt().review_effects, proc_inst_id, req.request_id, req.by, req.role, req.reason, req.effects)
        except PermissionError as e:
            raise HTTPException(403, str(e))
        except KeyError as e:
            raise HTTPException(404, str(e))
        except (ValueError, LookupError) as e:
            raise HTTPException(409, str(e))
        except OSError as e:
            raise HTTPException(503, UNREAD + str(e)[:200])

    @app.post('/api/instances/{proc_inst_id}/rework')
    async def request_rework(proc_inst_id: str, req: ReworkReq):
        try:
            return await _in_executor(_rt().request_rework, proc_inst_id, req.workitem_id,
                req.request_id, req.snapshot_token, req.by, req.role, req.reason)
        except PermissionError as e:
            raise HTTPException(403, str(e))
        except KeyError as e:
            raise HTTPException(404, str(e))
        except (ValueError, LookupError) as e:
            raise HTTPException(409, str(e))
        except OSError as e:
            raise HTTPException(503, UNREAD + str(e)[:200])

    @app.get("/api/agents/status")
    async def agents_status():
        """Which agent workers are up and what they are doing — the product's '어떤 에이전트들이 지금 동작하고 있다' panel (회의 L434)."""
        return await _in_executor(worker_status)

    @app.post("/api/instances/start")
    async def start_instance(req: StartReq):
        """정의 하나를 직접 시작하거나(definition_id · version · event_id), 바깥 원천의 경보로 처리 건을 연다(alert). 경보는 Kafka 경보와
        같은 원천 접수 → 경보 정책 → 배포 흐름 길 하나로만 간다(B-10) — 어느 흐름이 여는지는 정책이 정하고, 같은 경보는 같은 처리 건이다.
        경보의 해제(state CLEAR)도 같은 접수로 받아 그 경보의 사건에 붙인다. 응답의 route = 그 경보가 어디로 갔는지(배포된 흐름 · 현장 검토)."""
        rt = _rt()
        try:
            if req.alert is not None and req.alert.get('state') == 'CLEAR':
                admitted = await admit_alert(req.alert)
                if admitted.get('duplicate'):
                    raise HTTPException(409, f"경보 {req.alert.get('alertId')}{particle(str(req.alert.get('alertId')), '이')} 풀린 것은 이미 받았습니다")
                return await _in_executor(_cleared_reply, rt, req.alert, admitted)
            if req.alert is not None:
                policy = await _in_executor(rt.alert_policy, req.alert.get('pattern'))
                target = policy['target']
                if req.definition_id and (req.definition_id, req.version or target['version']) != (target['definition'], target['version']):
                    raise HTTPException(409, f"이 경보({req.alert.get('pattern')})는 지금 배포된 흐름({target['definition']} 판본 {target['version']})이 받습니다. "
                                             "다른 흐름으로 받으려면 그 흐름을 배포하세요")
                admitted = await admit_alert(req.alert)
                if admitted.get('duplicate'):
                    raise HTTPException(409, await _in_executor(_duplicate_alert_text, rt, req.alert, admitted.get('instance')))
                inst = await _in_executor(rt.repo.get_instance, admitted['instance'])
                return dict(inst, route=await _in_executor(_route_reply, rt, policy, admitted))
            elif req.definition_id:
                # 판본을 비우면 운영 판본(배포한 판본 — 경보가 여는 판본과 같은 포인터): 바깥 프로그램이 새 판을 등록 · 배포할 때마다 판본 번호를
                # 따라 고치지 않아도 된다. 배포한 판본이 없으면 짐작하지 않고 그 까닭으로 거절한다
                version = req.version or await _in_executor(rt.repo.deployed_version, req.definition_id, rt.tenant_id)
                if not version:
                    raise ValueError(f"흐름 {req.definition_id}에 배포한 판본이 없습니다. 시작할 판본(version)을 적거나 그 흐름을 배포하세요")
                inst = await _in_executor(rt.start_definition, req.definition_id, version, req.event_id, req.variables, None, req.name)
                if inst is None:
                    # 같은 요청 번호가 다시 왔다. 앞의 답을 받지 못해 그대로 다시 보낸 것이면 새로 열지 않고 그때 연 처리 건을 돌려준다(질문 · 문서 추출의 시작과
                    # 같은 길). 같은 번호에 다른 값이면 옛 처리 건을 조용히 주지 않는다 — 부른 쪽은 새 값으로 시작한 줄 안다
                    inst = await _in_executor(rt.repo.find_event_instance, rt.tenant_id, req.definition_id, req.event_id)
                    if inst['initial_variables'] != req.variables or req.version not in (None, inst['proc_def_version']):
                        raise HTTPException(409, f"요청 번호 {req.event_id}로 이미 시작한 처리 건이 있고, 그때 보낸 값이나 판본이 지금과 다릅니다. 새로 시작하려면 요청 번호(event_id)를 바꾸세요")
            else:
                raise ValueError('시작할 흐름(definition_id · event_id)이나 경보(alert)를 보내세요')
        except LookupError as e:
            raise HTTPException(404, str(e))
        except ValueError as e:
            raise HTTPException(400, str(e))
        except (TimeoutError, instances.SourceUnavailable) as e:
            raise HTTPException(503, str(e))
        return inst

    @app.get("/api/todolist")
    async def list_todolist(response: Response, status: str | None = None, user_id: str | None = None, agent_orch: str | None = None,
                            proc_inst_id: str | None = None, limit: int = 200, people: bool = False):
        """people=true 면 사람이 할 단계 · 사람에게 온 질문 · 사람 조치를 기다리며 멈춘 단계(칸 stuck 이 그 종류)와 그 처리 건의 타이머만(procdb.people_workitems).
        작업 행 목록(오래된 것부터). P4 (audit2): proc_inst_id 를 주면 그 처리 건의 행을 자르지 않고 모두 돌려준다(처리 건 화면 계약:
        ?proc_inst_id=<id>&status=IN_PROGRESS). 처리 건 없이 읽으면 limit(최대 500)을 넘는 만큼 **가장 오래된** 행을 뺀다(전에는 가장 새 행이
        빠졌다) — 잘렸으면 머리 X-Todolist-Truncated: 1."""
        rt = _rt()
        if proc_inst_id:
            return await _in_executor(lambda: rt.repo.list_workitems(proc_inst_id, status, user_id, agent_orch, None, rt.tenant_id))
        cap = min(max(limit, 1), 500)
        rows = await _in_executor(lambda: rt.repo.people_workitems(rt.tenant_id, status, cap + 1) if people else
                                  rt.repo.list_workitems(None, status, user_id, agent_orch, cap + 1, rt.tenant_id, newest=True))
        if len(rows) > cap:
            response.headers["X-Todolist-Truncated"] = "1"
            rows = rows[1:]
        return [dict(r, stuck=instances.stuck_kind(r) if r.get("tool") is not None else None) for r in rows] if people else rows

    @app.get("/api/todolist/{wid}")
    async def get_todolist_item(wid: str):
        rt = _rt()
        try:
            return await _in_executor(rt.workitem_view,wid)
        except KeyError:
            raise HTTPException(404, '그 단계가 없습니다. 처리 건 화면을 새로 고치세요')
        except instances.InstanceRemoved as e:
            raise HTTPException(404, str(e))
        except (ValueError,LookupError) as e:
            raise HTTPException(409,str(e))

    @app.post("/api/todolist/{wid}/submit")
    async def submit_todolist_item(wid: str, req: SubmitReq):
        """A person turns a work item in (the product's form submission): output stored, SUBMITTED, engine processes it."""
        try:
            rt = _rt()
            item = await _in_executor(rt.workitem_view,wid)
            if item['tool'] == approval_part.CARD_TOOL:
                raise HTTPException(403,'조치 후보를 승인하는 단계입니다. 처리 건 화면의 [승인]으로 승인하세요')
            if item['tool'] == approval_part.TOOL:
                raise HTTPException(403,'안을 골라 승인하는 단계입니다. 처리 건 화면의 [승인]으로 승인하세요')
            if item.get('agent_mode') or item.get('agent_orch'):
                raise HTTPException(403,'사람이 하는 단계만 제출할 수 있습니다')
            return await _in_executor(rt.submit_human, wid, req.output, req.by)
        except KeyError:
            raise HTTPException(404, '그 단계가 없습니다. 처리 건 화면을 새로 고치세요')
        except PermissionError as e:
            raise HTTPException(403, str(e))
        except ValueError as e:
            raise HTTPException(400, str(e))

    @app.post('/api/todolist/{wid}/close')
    async def close_agent_task(wid: str, req: CloseReq):
        """A082: a person closes a stuck agent task (PENDING / run failed) with a reason; never a human task or a live one."""
        try:
            return await _in_executor(_rt().close_agent_task, wid, req.by, req.reason)
        except KeyError:
            raise HTTPException(404, '그 단계가 없습니다. 처리 건 화면을 새로 고치세요')
        except PermissionError as e:
            raise HTTPException(403, str(e))
        except ValueError as e:
            raise HTTPException(409, str(e))

    @app.post('/api/todolist/{wid}/cancel')
    async def cancel_agent_task(wid: str, req: CloseReq):
        """A097: a person cancels a running agent task; the worker stops on its next check and releases the claim."""
        try:
            return await _in_executor(_rt().cancel_agent_task, wid, req.by, req.reason)
        except KeyError:
            raise HTTPException(404, '그 단계가 없습니다. 처리 건 화면을 새로 고치세요')
        except PermissionError as e:
            raise HTTPException(403, str(e))
        except ValueError as e:
            raise HTTPException(409, str(e))

    @app.post('/api/todolist/{wid}/decision-preview')
    async def preview_card(wid: str, req: ReviewReq):
        try:
            return await _in_executor(_rt().preview_choice,wid,req.decision,req.option,req.parameters)
        except KeyError:
            raise HTTPException(404, '그 승인 단계가 없습니다. 처리 건 화면을 새로 고치세요')
        except ValueError as exc:
            raise HTTPException(409,str(exc))

    @app.post("/api/todolist/{wid}/select")
    async def select_card(wid: str, req: SelectReq):
        """The human task (task:select): one action card = one SOP skill. The role check comes from the ontology (Skill -APPROVED_BY-> Role)."""
        rt = _rt()
        try:
            out = await _in_executor(lambda: rt.select(wid, req.decision, req.option, req.by, req.role, req.reason,
                                    req.fan_pct, req.load_pct, review_id=req.review_id, deliver=False))
            _schedule(rt.deliver_approval, wid)          # 승인은 저장됐다 — 조건 재확인과 뒤의 시스템 단계는 응답을 붙잡지 않고 이어서 한다
            return out
        except KeyError:
            raise HTTPException(404, '그 승인 단계가 없습니다. 처리 건 화면을 새로 고치세요')
        except PermissionError as e:
            _ctx.audit("-", req.by, "DECISION_DENIED", {"decision": req.decision, "option": req.option, "role": req.role, "reason": str(e)})
            raise HTTPException(403, str(e))
        except instances.SourceUnavailable as e:      # P11: ERP 무응답 — 상태는 되돌려졌고 다시 누를 수 있다
            raise HTTPException(503, str(e))
        except ApprovalReviewRequired as e:           # G4-16: 화면 · 점검은 문장이 아니라 이 코드로 「새 카드 검토(미리 보기 다시)」 길을 탄다
            # needs_new_preview: agent 보고 그대로 — 참이면 새 미리 보기로 풀린다(승인 전달 기록의 같은 칸과 같은 뜻, FD approval_delivery)
            raise HTTPException(409, {"code": REVIEW_REQUIRED, "reason": str(e), "needs_new_preview": bool(e.report.get('needs_new_preview'))})
        except ValueError as e:
            raise HTTPException(400, str(e))

    @app.post("/api/todolist/{wid}/reject-card")
    async def reject_card(wid: str, req: RejectCardReq):
        """조치 카드 승인 단계(formHandler:select_card)의 거절: 설비 명령 · 업무 거래 없이 흐름의 반려 가지로 간다. 승인(/select)과 같은 역할 검사."""
        try:
            return await _in_executor(_rt().reject_card, wid, req.decision, req.by, req.role, req.reason)
        except KeyError:
            raise HTTPException(404, '그 승인 단계가 없습니다. 처리 건 화면을 새로 고치세요')
        except PermissionError as e:
            _ctx.audit("-", req.by, "DECISION_DENIED", {"decision": req.decision, "option": None, "role": req.role, "reason": str(e)})
            raise HTTPException(403, str(e))
        except ValueError as e:
            raise HTTPException(400, str(e))

    @app.post("/api/todolist/{wid}/approve")
    async def approve_option(wid: str, req: ApproveReq):
        """캡스톤 G1 일반 사람 승인(formHandler:approve): 에이전트가 낸 안 하나를 승인하거나 반려한다. 승인자 = "나"(역할 구성원 검사)."""
        try:
            return await _in_executor(_rt().approve, wid, req.decision, req.option, req.by, req.role, req.reason)
        except KeyError:
            raise HTTPException(404, '그 승인 단계가 없습니다. 처리 건 화면을 새로 고치세요')
        except PermissionError as e:
            _ctx.audit("-", req.by, "APPROVAL_DENIED", {"workitem": wid, "role": req.role, "reason": str(e)})
            raise HTTPException(403, str(e))
        except ValueError as e:
            raise HTTPException(400, str(e))

    @app.post('/api/todolist/{wid}/approval-retry')
    async def retry_approval(wid: str, req: ApprovalRetryReq):
        try:
            return await _in_executor(_rt().retry_approval, wid, req.by, req.role)
        except KeyError:
            raise HTTPException(404, '그 승인 단계가 없습니다. 처리 건 화면을 새로 고치세요')
        except PermissionError as e:
            raise HTTPException(403, str(e))
        except ValueError as e:
            raise HTTPException(409, str(e))

    @app.post('/api/todolist/{wid}/effect-retry')
    async def retry_effect_step(wid: str, req: ApprovalRetryReq):
        """멈춘 시스템 단계 하나를 다시 한다 — 승인한 내용을 다시 보내거나(effect_retry), 보낼 승인이 없는 단계를 다시 한다(step_retry)."""
        rt=_rt()
        try:
            await _in_executor(rt.retry_effect_step, wid, req.by, req.role)
            return await _in_executor(rt.repo.get_workitem,wid)
        except KeyError:
            raise HTTPException(404, '그 단계가 없습니다. 처리 건 화면을 새로 고치세요')
        except PermissionError as e:
            raise HTTPException(403,str(e))
        except ValueError as e:
            raise HTTPException(409,str(e))

    @app.post('/api/todolist/{wid}/approval-discard-preview')
    async def preview_approval_discard(wid: str, req: ApprovalRetryReq):
        try:
            return await _in_executor(_rt().preview_approval_discard, wid, req.by, req.role)
        except KeyError:
            raise HTTPException(404, '그 승인 단계가 없습니다. 처리 건 화면을 새로 고치세요')
        except PermissionError as exc:
            raise HTTPException(403, str(exc))
        except ValueError as exc:
            raise HTTPException(409, str(exc))
        except Exception as exc:
            raise HTTPException(503, UNREAD + str(exc)[:200])

    @app.post('/api/todolist/{wid}/approval-discard')
    async def discard_approval(wid: str, req: ApprovalDiscardReq):
        try:
            return await _in_executor(_rt().discard_approval, wid, req.by, req.role, req.reason, req.request_id)
        except KeyError:
            raise HTTPException(404, '그 승인 단계가 없습니다. 처리 건 화면을 새로 고치세요')
        except PermissionError as exc:
            raise HTTPException(403, str(exc))
        except ValueError as exc:
            raise HTTPException(409, str(exc))
        except Exception as exc:
            raise HTTPException(503, '승인을 폐기하지 못했습니다. 잠시 뒤 다시 하세요. ' + str(exc)[:200])

    @app.post('/api/todolist/{wid}/reassess')
    async def reassess_task(wid: str, req: ReassessmentReq):
        rt=_rt()
        try:
            return await _in_executor(partial(rt.reassess, wid, **req.model_dump()))
        except PermissionError as exc:
            raise HTTPException(403,str(exc))
        except KeyError:
            raise HTTPException(404, '그 단계가 없습니다. 처리 건 화면을 새로 고치세요')
        except ValueError as exc:
            raise HTTPException(409,str(exc))

    @app.post("/api/todolist/{wid}/human-response")
    async def human_response(wid: str, req: HumanResponseReq):
        """A person answers the agent's question (human_asked → human_response); the worker resumes the task."""
        from .inbox import actor_or_400
        by = actor_or_400(req.by)
        try:
            return await _in_executor(_rt().answer_human, wid, req.job_id, req.answer, by)
        except KeyError:
            raise HTTPException(404, '그 단계가 없습니다. 처리 건 화면을 새로 고치세요')
        except PermissionError as e:
            raise HTTPException(403, str(e))
        except ValueError as e:
            raise HTTPException(409,str(e))

    @app.get("/api/events")
    async def list_events(response: Response, proc_inst_id: str | None = None, todo_id: str | None = None, limit: int = 500,
                          before: str | None = None, page: bool = False):
        """Newest `limit` events, oldest first (unchanged default). A161-G4 paging: `before=<event id>` returns the page just
        older than that event (keyset on timestamp · id). Every answer says whether older rows remain — headers
        X-Events-Has-More (1/0) and X-Events-Before (the cursor for the next older page) — and `page=true` wraps the rows as
        {events, has_more, before} for a client that cannot read headers."""
        rt = _rt()
        if not proc_inst_id and not todo_id:
            raise HTTPException(400,'proc_inst_id 또는 todo_id를 지정하세요')
        try:
            if proc_inst_id and await _in_executor(rt.instance_view,proc_inst_id) is None:
                raise HTTPException(404, '그 처리 건이 없습니다. 처리 건 목록을 새로 고치세요')
        except instances.InstanceRemoved as e:
            raise HTTPException(404,str(e))
        if todo_id:
            try:
                await _in_executor(rt.workitem_view,todo_id)
            except KeyError:
                raise HTTPException(404, '그 단계가 없습니다. 처리 건 화면을 새로 고치세요')
        limit = max(1, min(int(limit), EVENTS_PAGE_MAX))
        try:
            rows = await _in_executor(rt.repo.list_events, proc_inst_id, todo_id, limit + 1, before)
        except LookupError as e:                       # an unknown cursor is an error, not an empty "no older rows" page
            raise HTTPException(404, str(e)) from e
        has_more = len(rows) > limit
        rows = rows[-limit:]
        cursor = rows[0]["id"] if has_more and rows else None
        response.headers["X-Events-Has-More"] = "1" if has_more else "0"
        if cursor:
            response.headers["X-Events-Before"] = str(cursor)
        return {"events": rows, "has_more": has_more, "before": cursor} if page else rows

    @app.get("/api/event-payloads/{payload_id}")
    async def get_event_payload(payload_id: str, offset: int = 0, limit: int = PAYLOAD_CHUNK_CHARS):
        """A161-G2: the full tool result an events row points at (data.full_output.ref), in chunks of `limit` characters."""
        rt = _rt()
        if not re.fullmatch(r"[0-9a-f]{64}", payload_id or ""):
            raise HTTPException(400, "payload id는 sha256 16진수 64자입니다")
        row = await _in_executor(rt.repo.get_event_payload, payload_id)
        if not row:
            raise HTTPException(404, '그 도구 결과 원문이 없습니다')
        # a payload is read only through its case: no case or another tenant's case → not found (fail closed)
        inst = await _in_executor(rt.repo.get_instance, row["proc_inst_id"]) if row.get("proc_inst_id") else None
        if not inst or inst.get("tenant_id") != rt.tenant_id:
            raise HTTPException(404, '그 도구 결과 원문이 없습니다')
        if inst.get("is_deleted"):
            raise HTTPException(404, instances.REMOVED_REASON)
        content = row.get("content") or ""
        offset, limit = max(0, int(offset)), max(1, min(int(limit), PAYLOAD_CHUNK_CHARS))
        end = offset + limit
        return {**{k: row.get(k) for k in ("id", "chars", "content_type", "source", "tool", "tool_use_id", "job_id", "todo_id",
                                         "proc_inst_id", "meta", "created_at")},
                "offset": offset, "content": content[offset:end], "next_offset": end if end < len(content) else None}

    @app.get("/api/users")
    async def list_users():
        rt = _rt()
        return await _in_executor(rt.repo.list_users,None,rt.tenant_id)
