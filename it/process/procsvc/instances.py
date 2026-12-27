"""Instance runtime: the process instance owns the case; the agent and the people are tasks inside it.

The runtime is the completion service of ProcessGPT in miniature (uengine-oss process-gpt-completion polling_service):

    alerts RAISE ─▶ instance RUNNING, every activity TODO, task:diagnose IN_PROGRESS (+ Incident for the PLC path)
    agent worker ─▶ fetch_pending_task (IN_PROGRESS · agent_mode COMPLETE) … save_task_result ─▶ SUBMITTED
    person       ─▶ POST /submit (form output) ─▶ SUBMITTED            (task:select additionally checks the ontology role)
    service      ─▶ reached ⇒ SUBMITTED ─▶ the runtime executes it (incident command · re-observation · CMMS work order)
    engine       ─▶ poll_once(): claim SUBMITTED rows ─▶ engine.process_submitted ─▶ DONE (+ next IN_PROGRESS) or PENDING
    timers       ─▶ fire_timeouts(): event work items past due_date ─▶ fire_event ─▶ attached task CANCELLED ─▶ escalate
    end event    ─▶ instance COMPLETED; ProcessInstance · WorkItem projected into the ontology (Execution layer)

All IO goes through small callables (hooks) and the PostgreSQL repo (procdb.PgRepo). 시각은 모두 self.clock() 하나에서 온다
(시험은 고정 시계를 준다) — 작업 행의 마감(due_date)이 시한의 유일한 원천이고 폴링이 판정한다.
"""
from __future__ import annotations

from hydcommon.words import particle
import json
import logging
import re
import threading
from uuid import uuid4
from contextlib import contextmanager
from functools import wraps
from dataclasses import dataclass, field
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from typing import Callable

from hydcommon.timeutil import parse_iso
from hydcommon.process_contracts import pinned_form, validate_output
from . import decisions, dependency_schedule, engine, inbox, procdb
from . import definition as incident_def
from . import machine as incident_machine
from .definition_registry import validate_definition, PROTECTED_OUTPUTS
from .execution_graph import (INSTANCE_Q, EXECUTION_Q, DELETE_INSTANCE_Q, definition_projection,
                              ORPHAN_VERSIONS_Q, DELETE_ORPHAN_VERSION_Q, scoped)
from .projection_receipt import digest as projection_digest,require as require_projection_receipt
from .approval_delivery import ApprovalDelivery
from .rework_runtime import ReworkRuntime
from .effect_compensation import EffectRuntime, command_mark
from .current_approval import ApprovalReviewRequired
from .service_call import ServiceRefused
from .step_errors import CLOSE_STEP, CommandNotSent, ServiceExecutionError, ServiceLoopLimit, StepNeedsPerson
from .service_parts import ServicePartsRuntime
from . import effect_parts, approval_part, rework

log = logging.getLogger("process.instances")
#: 처리 건 런타임이 아직 없을 때(기동 중 · 기동 실패) 화면에 가는 한 문장 — 런타임을 받아 쓰는 HTTP 경로가 모두 이 글로 503 을 낸다
NOT_READY = "흐름 엔진이 아직 켜지는 중입니다. 1분 뒤 다시 하세요. 계속되면 시작.bat을 다시 실행하세요."

MAX_RETRIES = 3                            # 까닭을 모르는 실패는 세 번까지만 다시 한다 — 그 뒤에는 멈춰 사람을 기다린다(성공으로 치지 않는다)
#: 시스템 단계가 바깥에 닿지 못했을 때 다시 하기까지 쉬는 시간(초). 업무 시스템이 다시 켜지는 데 1분쯤 걸리므로, 2초마다 세 번(약 4초)으로 포기하지 않고
#: 쉬는 시간을 늘려 가며 모두 다 쓰면(약 4분) 멈춘다. 거절(다시 보내도 같은 답)은 다시 하지 않는다.
RETRY_WAITS_S = (2, 4, 8, 15, 30, 60, 60, 60)
ENGINE_CONSUMER = "process-engine"
# 커밋 뒤 효과의 학생용 이름(B-4 실패 기록) — 함수 이름 → 무엇을 남기려던 것인가
_EFFECT_NAMES = {'settle_task_notifications': '끝난 일의 알림 정리', '_audit': '감사 기록', 'audit': '감사 기록', 'reject': '판단 원문의 반려 기록', 'record': '판단 기록',
                 'notify_participants': '참여자 알림', '_notify_task': '담당자 알림', '_notify_end': '끝 알림', '_project': '지식 그래프 반영',
                 '_settle_incident': '사건 닫기', '_next_approval': '다음 승인자 기록',
                 'deliver_approval': '승인 처리', '_run_service': '시스템 단계 실행', '_reopen_for_recheck': '다시 판단하도록 사건 열기',
                 '_close_service_progress': '도구 호출 기록 마무리', '_advance_delivered': '승인 뒤 다음 단계 진행'}
EVENTS_WINDOW = 1500                       # A161-U1: events the instance view carries (newest); older pages via /api/events?before=
#: 시작 값 하나의 크기 상한(P1-16 — 크기 제한이 없어 큰 JSON 하나가 처리 건 행 · 2초 폴링 읽기를 무겁게 했다)
MAX_START_VALUES_CHARS = 256_000
NOT_THIS_DECISION = '이 처리 건의 지금 판단이 아닙니다. 화면을 새로 고친 뒤 지금 판단으로 승인하세요'
#: 사건이 있는데 처리 건이 열리지 못한 채(처리 건 0) 이만큼 지나면 그 사건을 책임자 확인으로 닫는다(P1-30 — 원천 재접수는 몇 초 안에 이어 간다)
ORPHAN_INCIDENT_S = 600
#: 지운 흐름 정리(그래프의 고아 판본)가 실패했을 때 다시 해 보는 간격(초 — H-2: 전에는 2초마다 그래프에 물었다)
DEFINITION_CLEANUP_RETRY_S = 60


def workitem_transition(fn):
    @wraps(fn)
    def locked(self, item, *args, **kwargs):
        row=item if isinstance(item,dict) else self.repo.get_workitem(item)
        if not row or row.get('tenant_id')!=self.tenant_id:raise KeyError('no such work item')
        with self._transition(row['proc_inst_id']):
            return fn(self,item,*args,**kwargs)
    return locked


class InstanceRemoved(LookupError):
    """처리 건이 "기준으로 되돌리기"로 정리됐다(is_deleted). 그 처리 건이 쓰던 학생 흐름 정의가 지워졌으므로 단건 조회도
    목록과 같게 '없음'이다 — 정의를 찾다가 LookupError → 500 이 되던 것(A160 보고서 캡처에서 발견)을 사유 있는 404 로."""


REMOVED_REASON = "[기준으로 되돌리기]로 지운 처리 건입니다. 이 처리 건이 쓰던 흐름도 함께 지워져 열 수 없습니다"


class SourceUnavailable(ValueError):
    """승인 · 판정에 필요한 원천(업무 시스템 등)이 응답하지 않는다. ValueError 라 다른 경로도 사유를 보이고, 승인 라우트는 503 으로 바꾼다."""


def _unwired(name: str):
    """연결하지 않은 훅 — 부르면 어느 훅인지 말하며 실패한다(G5b-05: 전에는 무해한 기본값이 운영 조립의 빠진 연결을 조용히 성공으로 덮었다)."""
    def call(*args, **kwargs):
        raise RuntimeError(f"처리 건 런타임의 '{name}' 연결이 없습니다 — instance_mode._hooks가 채워야 합니다")
    call.__name__ = name
    return call


def _hook(name: str):
    return field(default_factory=lambda: _unwired(name))


@dataclass
class Hooks:
    """IO the runtime needs from the process service — instance_mode._hooks 가 모두 채운다. 채우지 않은 훅은 부르면 실패한다(_unwired).
    None 이 기본인 훅은 「연결이 없으면 그 기능이 사유와 함께 멈춘다」를 부르는 쪽이 직접 판정한다."""
    new_incident: Callable[..., dict] = _hook('new_incident')                     # (alert, recovery_policy) → {id}
    update_incident_card: Callable[[str, dict], None] = _hook('update_incident_card')   # (사건, incident_card(등록한 판단)) — 사건 카드 = 서버 진단
    approve_commands: Callable[..., dict] = _hook('approve_commands')             # (사건, 명령, 승인자, 시각) → 송신 확인된 cmd
    command_unsent: Callable[[str, str], bool] = _hook('command_unsent')          # (사건, cmdId) → machine.on_command_send_failed (보내던 도중에 끊김)
    flow_approved: Callable[[str, str], bool] = _hook('flow_approved')            # (사건, 승인자) → machine.on_flow_approved (설비 명령 없는 승인)
    repeat_alert: Callable[[str, dict], bool] = _hook('repeat_alert')             # (사건, 경보) → machine.on_repeat (앞 건이 열려 있을 때 또 울림)
    alert_taken_over: Callable[[str, dict], bool] = _hook('alert_taken_over')     # (사건, 이어받은 처리 건) → machine.on_taken_over
    incident_yielded: Callable[[str], bool] = _hook('incident_yielded')          # (사건) → machine.on_yielded (승인 대기인 채 넘긴 사건을 끝냄)
    ack_timeout: Callable[[str, str], bool] | None = None                      # (사건, cmdId) → ACK 마감 지남 (machine.on_ack_timeout)
    reobserve_started: Callable[..., bool] = _hook('reobserve_started')          # (사건, cmdId|None) → machine.on_reobserve_started
    reobservation_extended: Callable[..., bool] | None = None                  # (사건, cmdId, 읽은 값, 연장 횟수, 초) — 창 연장 기록
    reobservation_verdict: Callable[..., bool] | None = None                   # (사건, cmdId, 회복?, 읽은 값, 연장 횟수) — 판정을 사건에
    incident_state: Callable[[str], str | None] = _hook('incident_state')        # current Incident state (idempotent command issue)
    incident_snapshot: Callable[[str], dict | None] = _hook('incident_snapshot')  # state/cleared restored from the Incident store
    open_incidents: Callable[[], list] = _hook('open_incidents')                 # [(사건 id, 만든 시각)] — 끝나지 않은 사건(P1-01 정리)
    # (사건, 처리 건이 끝난 곳, reached_end 업무 끝에 닿았는가, approved 승인했는가) → machine.on_process_ended (사건을 닫는 표)
    process_ended: Callable[..., bool] = _hook('process_ended')
    decision_option: Callable[[str, str], dict | None] = _hook('decision_option')   # process 'book' lookup
    get_decision: Callable[[str], dict | None] = _hook('get_decision')
    approve_decision: Callable[..., dict] = _hook('approve_decision')
    preview_decision: Callable | None = None
    approve_review: Callable | None = None
    validate_approval: Callable[[dict], None] = _hook('validate_approval')
    # 조치 카드 거절: check_rejection(판단, 역할)은 거절 권한을 본다(고치지 않음, 아니면 PermissionError · ValueError),
    # reject_decision(판단, 누가, 사유)은 커밋 뒤 판단 원문을 REJECTED 로 남긴다
    # 둘 다 step(그 승인 단계 — 앞 승인이 있으면 단계가 맡긴 역할로 본다)을 함께 받고, reject_decision 은 role 도 받는다
    check_rejection: Callable[..., None] = _hook('check_rejection')
    reject_decision: Callable[..., None] = _hook('reject_decision')
    next_approval: Callable[[str, dict], None] = _hook('next_approval')          # (판단, 승인 단계) — 흐름이 다음 승인 단계를 열었다(decisions.await_next)
    ask_again: Callable[[str], str] = _hook('ask_again')                         # (판단) → 이제 승인받을 판단 — 새 판단 없이 승인으로 돌아왔다(decisions.ask_again · reissue)
    finalize_decision: Callable[[str], None] = _hook('finalize_decision')        # (판단) — 다음 승인을 거치지 않고 실행으로 갔다(decisions.finalize)
    close_decision: Callable[[str, str], None] = _hook('close_decision')
    pending_decisions: Callable[[], list] = _hook('pending_decisions')     # () → [(판단 id, 그 판단을 낸 처리 건 id)] — 승인 대기 판단만   # (판단, 처리 건이 끝난 곳) — 승인 없이 끝난 처리 건의 판단을 끝낸다
    deliver_approval: Callable[[dict], list[dict]] = _hook('deliver_approval')     # 승인 원문을 판단 장부에(효과 없음 — 거래 · 명령은 흐름 단계가 낸다)
    approval_effects: Callable | None = None  # authoritative read only; absent means unknown
    rework_effects: Callable | None = None
    reopen_incident: Callable | None = None     # (inc_id, request_id, by, role, reason, effects) → machine.on_rework_reopen (A072)
    reopen_for_recheck: Callable | None = None  # (inc_id, request_id, by, reason) → machine.on_recheck_reopen (흐름이 다시 판단으로 돌아감)
    exec_compensation: Callable | None = None   # (request dict) → enterprise compensation transaction (A072)
    exec_enterprise: Callable[[str, dict], dict] = _hook('exec_enterprise')
    record_cypher: Callable[..., list] = _hook('record_cypher')
    ensure_actor_schema: Callable[[], None] | None = None
    query_cypher: Callable[..., list] = _hook('query_cypher')          # read the projected Execution layer back (monitoring)
    audit: Callable[..., None] = _hook('audit')                       # (asset, actor, event, detail, incident=None)
    # C2 승인 뒤 실행 부품 (service_parts.py). 없으면 그 부품은 사유와 함께 실패한다.
    enterprise_read: Callable[[str, dict], dict] | None = None        # (읽기 이름, 인자) → enterprise-sim 응답 {system, facts, records}
    mcp_call: Callable[[str, str, dict, str], dict] = _hook('mcp_call')
    # G3: 읽기 확인(svc:mcp-call effect: false) — 부르기 직전 도구 목록을 다시 받아 읽기 판정(mcp_check.call)을 통과한 도구만 부른다
    mcp_read: Callable[[str, str, dict], dict] = _hook('mcp_read')
    plant_restore: Callable[[str, list, dict], dict] = _hook('plant_restore')   # (설비, 되돌릴 지식 id, 승인 뒤 단계) → 가상 설비 정비 복구
    recovery_reading: Callable[[str], dict | None] | None = None     # 사건의 회복 기준 태그 최신값 · 경보 해제 · 보호 정지 · 바깥 변화 (재관측)
    alert_end: Callable[[str], dict | None] = _hook('alert_end')     # (사건) → 해제를 보내는 곳이 없는 경보의 끝(business_monitor.alert_end), 있으면 None
    plant_outside: Callable[[str], dict | None] | None = None        # (설비) → 마지막 바깥 변화 기록(효과 확인 · 시운전 창의 시작 기준)
    disturbed: Callable[..., dict | None] | None = None              # (사건|None, 설비, 창 시작 기록, 창 시작 때) → {trip} 보호 정지 · {outside} 바깥 변화(없으면 None)
    read_tag: Callable[[str, str], float | None] | None = None        # (설비, 태그) → 최신값 (시운전 확인)
    # (사건, 등급 ok|fail|rejected, 요약, 시각, registered · approved · alert_end · measured_later) → machine.on_result_report (사건을 닫는 표)
    close_incident_result: Callable[..., bool] | None = None
    clear_wait_timeouts: Callable[[datetime], int] = _hook('clear_wait_timeouts')  # (시각) → 해제 기다림 마감이 지난 사건을 책임자 확인으로 (machine.on_clear_timeout)
    case_started: Callable[[dict], None] | None = None                # C3: 처리 건이 막 열렸을 때(수업 버튼 연결 — 설비 주입 id 로)


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def recheck_reason(wi: dict, back_to: dict) -> str:
    """흐름이 다시 판단으로 돌아간 까닭 한 문장(사건 이력 · 처리 기록)."""
    after, to = (w.get('activity_name') or w['activity_id'] for w in (wi, back_to))
    return f"「{after}」 다음에 「{to}」{particle(to, '으로')} 갔습니다. 앞 조치는 기록에 남고, 새 판단을 새로 승인받습니다"


def action_kind(option: dict) -> str:
    """카드 하나의 조치 종류(카드의 actions) — 카드 승인 단계의 결과 chosen_skill_kind(기준 정의의 계약 · 폼 select)와 화면 칩 chosen_option.kind 가
    이 값이고, 흐름이 승인 뒤 길을 이 값으로 가른다. 설비 명령이 있으면 control, 없고 작업지시(WO_CREATE · WO_RESCHEDULE)가 있으면 work_order,
    발주(PR_CREATE)만이면 purchase, 그 밖(효과 없는 카드 · 모르는 코드)은 other — 짐작해 다른 종류로 보내지 않는다."""
    actions = option.get("actions") or []
    codes = {a.get("code") for a in actions}
    if any(a.get("kind") == "command" for a in actions):
        return "control"
    if codes & {"WO_CREATE", "WO_RESCHEDULE"}:
        return "work_order"
    if "PR_CREATE" in codes:
        return "purchase"
    return "other"


#: 승인한 카드의 동작을 내는 흐름 단계(tool) — 승인 전달은 업무 거래도 설비 명령도 내지 않는다(approval_hooks.DecisionDelivery.deliver).
#: 설비 명령은 「설비에 명령」, 정비 요청 · 정비 일정 변경은 「정비 요청 등록」, 발주는 「ERP 발주」 단계만 낸다. 이 표에 없는 동작은 어느 단계도 내지 않는다.
ACTION_STEPS = {"WO_CREATE": "enterprise:WO_CREATE", "WO_RESCHEDULE": "enterprise:WO_CREATE", "PR_CREATE": effect_parts.PR_TOOL}
COMMAND_STEP = "incident:command"
ACTION_WORDS = {"WO_CREATE": "정비 요청", "WO_RESCHEDULE": "정비 일정 변경", "PR_CREATE": "발주"}


def skipped_actions(defn: engine.Definition, approval_id: str, option: dict) -> list[dict]:
    """이 흐름이 승인 단계(approval_id) 뒤에 이 카드로 갈 수 있는 길에서 내지 않는 카드의 동작 [{code, words}]. 갈 수 있는 길은 승인 결과(승인 ·
    고른 카드 · 그 조치 종류)로 분기를 판정하고, 아직 모르는 값(효과 확인의 회복 등)으로 갈리는 분기는 두 길 모두 본다(engine.reachable_activities).
    승인 화면(InstanceRuntime.card_skips)과 결과 보고(service_parts._run_report)가 이 한 판정을 쓴다."""
    known = {"approval": approval_part.APPROVE, "chosen_skill": option.get("id"), "chosen_skill_kind": action_kind(option)}
    tools = {defn.activities[a].get("tool") for a in engine.reachable_activities(defn, approval_id, known)}
    out = []
    for a in option.get("actions") or []:
        step = COMMAND_STEP if a.get("kind") == "command" else ACTION_STEPS.get(a.get("code"))
        if step in tools:
            continue
        words = "설비 명령" if a.get("kind") == "command" else ACTION_WORDS.get(a.get("code")) or f"「{a.get('name') or a.get('code')}」"
        out.append({"code": a.get("code"), "words": words})
    return out


def skipped_sentence(flow: str, skipped: list[dict], *, done: bool) -> str | None:
    """승인 화면(done=False) · 결과 보고(done=True)에 싣는 한 문장. 내지 않는 동작이 없으면 None."""
    words = " · ".join(dict.fromkeys(s["words"] for s in skipped))
    if not words:
        return None
    if done:
        return f"「{flow}」 흐름에는 {words} 단계가 없어 {words}{particle(words, '을')} 내지 않았습니다"
    return f"「{flow}」 흐름에는 {words} 단계가 없습니다. 승인해도 {words}{particle(words, '은')} 나가지 않습니다"


#: 고른 안에 그 동작이 있어야 하는 흐름 단계(tool → 동작을 부르는 말) — 없는 안을 승인하면 그 단계에서 멈춘다. 정비 요청 등록은 안에 정비 요청이 없어도
#: 뒤따르는 점검을 등록하므로 여기에 없다(work_orders.request_for_option)
NEEDS_ACTION = {COMMAND_STEP: ("설비 명령", lambda a: a.get("kind") == "command"),
                effect_parts.PR_TOOL: ("발주", lambda a: a.get("code") == "PR_CREATE")}


def stopping_step(defn: engine.Definition, approval_id: str, option: dict) -> str | None:
    """이 안을 승인하면 흐름이 멈추는 단계를 승인 전에 말하는 한 문장(없으면 None): 승인 뒤 갈 수 있는 길에, 이 안에 없는 동작을 내는 단계가 있다."""
    known = {"approval": approval_part.APPROVE, "chosen_skill": option.get("id"), "chosen_skill_kind": action_kind(option)}
    for aid in engine.reachable_activities(defn, approval_id, known):
        activity = defn.activities[aid]
        words, has = NEEDS_ACTION.get(activity.get("tool"), (None, None))
        if words and not any(has(a) for a in option.get("actions") or []):
            return f"이 안에는 {words}{particle(words, '이')} 없어, 승인하면 「{activity.get('name') or aid}」 단계에서 멈춥니다"
    return None


class InstanceRuntime(ApprovalDelivery, ReworkRuntime, EffectRuntime, ServicePartsRuntime):
    def __init__(self, repo, defn: engine.Definition, hooks: Hooks, time_scale: float = 20.0, tenant_id: str = "hyd",
                 consumer: str = ENGINE_CONSUMER, clock: Callable[[], datetime] | None = None):
        self.repo, self.defn, self.hooks, self.time_scale, self.tenant_id, self.consumer = repo, defn, hooks, time_scale, tenant_id, consumer
        self.clock = clock or _utc_now
        self._definition_cleanup = {'due': True, 'retry_at': None, 'error': None, 'at': None}   # H-2 · P1-14: 기동 때 한 번 + 지운 뒤 + 실패 재시도
        self._local=threading.local()
        self._told_stuck: set[tuple] = set()       # 이미 알린 멈춘 단계(announce_stuck) — 지금 멈춘 것만 든다
        self._actor_schema_lock = threading.Lock()
        self._actor_schema_ready = False
        # B4: 기준 흐름 = 경보 진입 정의 id와 기준 판본(기동 파일 판본). instance_mode.build()가 파일 기준으로 다시 정한다(배포된 학생 판본으로
        # 기동해도 기준은 파일). reference_ids의 흐름은 "기준 흐름으로 되돌리기"가 내리지 않는다.
        self.base_version, self.reference_ids = defn.raw['version'], {defn.id}
        self.base_problem = None    # P10: 기준 판본을 등록하지 못한 사유(instance_mode._register_reference) — 있으면 되돌리기 · 비교 거절
        self.repo.upsert_proc_def(defn.raw, tenant_id)
        # U4: `defn` is the runtime's bootstrap definition. It becomes the deployed ("운영") version of its id unless that version
        # already is — a restarted engine or a peer runtime built from the deployed version writes nothing. instance_mode.build()
        # reads the deployed pointer first, so the file on disk only seeds an empty database (TODO 4: "기동 시 파일은 최초 시드로만").
        if self.repo.deployed_version(defn.id, tenant_id) != defn.raw['version']:
            self.repo.record_deployment(defn.id, defn.raw['version'], tenant_id, action='seed', actor='process-engine',
                                        reason='기동 정의를 운영 판본으로 등록')

    def _now(self, now: datetime | None = None) -> datetime:
        """엔진이 시각을 읽는 단 하나의 자리 — 호출자가 시각을 주면 그것, 아니면 주입한 시계."""
        return now or self.clock()

    def _effect_failed(self, pid: str, fn, error: Exception) -> None:
        """B-4: 커밋 뒤 효과(감사 · 판단 원문 거절 기록 · 알림 …)가 실패하면 로그로만 삼키지 않고 그 처리 건 기록에 남긴다(화면에 보인다)."""
        name = getattr(fn, '__name__', None) or getattr(getattr(fn, 'func', None), '__name__', None) or type(fn).__name__
        log.exception('post-commit effect %s failed for %s', name, pid)
        try:
            self.repo.record_events([{'job_id': 'POST_COMMIT_EFFECT_FAILED', 'todo_id': None, 'proc_inst_id': pid, 'crew_type': 'result',
                                      'event_type': 'error',
                                      'data': {'name': '처리 뒤 기록 실패', 'effect': name, 'raw_error': f'{type(error).__name__}: {str(error)[:300]}',
                                               'friendly': f'처리는 저장됐지만 뒤따르는 기록({_EFFECT_NAMES.get(name, name)})을 남기지 못했습니다. '
                                                           '화면을 새로 고쳐도 이 기록이 늘어나면 시스템 관리자에게 알리세요'}}])
        except Exception:  # noqa: BLE001 — 기록 저장소마저 실패하면 로그가 마지막 증거다
            log.exception('post-commit effect failure could not be recorded for %s', pid)

    @contextmanager
    def _transition(self, pid):
        active=getattr(self._local,'transition',None)
        if active is not None:
            if active['pid']!=pid:raise RuntimeError('cross-instance nested transition')
            yield
            return
        state={'pid':pid,'effects':[]}
        try:
            with self.repo.instance_transaction(self.tenant_id,pid):
                self._local.transition=state
                yield
        finally:
            self._local.transition=None
        # Reached service rows are durable SUBMITTED work before external IO.
        # A crash here is recovered by polling, not by replaying an in-memory queue.
        state['effects'].append((self.repo.settle_task_notifications, (self.tenant_id, pid), {}))      # 이 전이로 끝난 일의 알림은 읽음으로
        from collections import deque
        queue = getattr(self._local, 'effect_queue', None)
        if queue is not None:
            queue.extend(state['effects'])
            return
        queue = deque(state['effects'])
        self._local.effect_queue = queue
        service_steps = 0
        try:
            while queue:
                fn, args, kwargs = queue.popleft()
                try:
                    if fn == self._run_service:
                        service_steps += 1
                        if service_steps > 100:
                            self._fail(args[1], ServiceLoopLimit('시스템 단계가 사람 대기 없이 100회 이어졌습니다. 반복 종료 조건을 확인하세요'), args[2])
                            continue
                    fn(*args, **kwargs)
                except Exception as error:  # noqa: BLE001 — 다음 효과는 계속 돌고, 실패는 처리 건 기록에 남는다
                    self._effect_failed(pid, fn, error)
        finally:
            self._local.effect_queue = None

    def _after_commit(self,fn,*args,**kwargs):
        active=getattr(self._local,'transition',None)
        if active is None:return fn(*args,**kwargs)
        active['effects'].append((fn,args,kwargs))
        audits=getattr(self._local,'service_audits',None)
        if audits is not None and fn is self.hooks.audit:   # 시스템 task 시도가 실패해도 감사 기록은 남긴다 (_keep_failed_attempt_record)
            audits.append((args,kwargs))

    def _past_deadline(self,wi,defn,now) -> bool:
        """이 단계에 붙은, 단계를 끝내는 타이머가 이미 지났는가(그 타이머의 발화가 흐름을 옮긴다)."""
        clock=self._now(now)
        # C2: 멈추지 않는(알림) 타이머는 마감이 아니다 — 알림 뒤에도 담당자는 승인할 수 있다
        event_ids={e['id'] for e in defn.attached_events(wi['activity_id']) if e.get('cancelActivity') is not False}
        return any(w['activity_id'] in event_ids and w['status']=='IN_PROGRESS'
                   and w.get('due_date') and parse_iso(w['due_date'])<=clock
                   for w in self.repo.list_workitems(proc_inst_id=wi['proc_inst_id'],limit=None))

    def _check_deadline(self,wi,inst,defn,now):
        if inst.get('status')!='RUNNING':raise ValueError('처리 건이 이미 끝나 이 단계를 처리하지 않습니다')
        if self._past_deadline(wi,defn,now):
            raise ValueError(f"「{wi.get('activity_name') or wi['activity_id']}」의 기한이 지나 흐름이 다음 길로 갔습니다. 이제 받지 않습니다")

    def definition_for(self, inst: dict) -> engine.Definition:
        if inst and inst.get('tenant_id') != self.tenant_id:
            raise KeyError('no such instance')
        if not inst or not inst.get("proc_def_version"):
            raise LookupError("처리 건에 흐름 판본이 적혀 있지 않습니다")
        row = self.repo.get_proc_def(inst["proc_def_id"], inst["tenant_id"], version=inst["proc_def_version"])
        if not row or not row.get("definition"):
            raise LookupError(f"처리 건이 쓰는 흐름 판본을 찾을 수 없습니다: {inst['proc_def_id']} 판본 {inst['proc_def_version']}")
        return engine.Definition.from_dict(row["definition"])

    def register_definition(self, raw: dict) -> dict:
        """검사(validate_definition — 실패는 ValueError) 뒤 저장(store_definition — 같은 판본에 다른 원문이면 DefinitionConflict)."""
        return self.store_definition(validate_definition(raw))

    def store_definition(self, defn: engine.Definition) -> dict:
        """검사를 통과한 정의(validate_definition 의 결과) 하나를 불변 판본으로 저장한다 — 검사를 두 번 하지 않는다(P1-34)."""
        self.repo.upsert_proc_def(defn.raw, self.tenant_id)
        self.definitions_changed()
        return self.repo.get_proc_def(defn.id, self.tenant_id, version=defn.raw['version'])

    def preview_rework(self, proc_inst_id: str, workitem_id: str):
        """다시 수행 미리보기: 처리 건 잠금 없이 한 시점의 읽기 전용 스냅숏으로 읽는다(P1-04 — 바깥 영수증 조회를 기다리는 동안 같은 처리 건의
        엔진 · 워커 저장을 막지 않는다). 확정(request_rework)은 잠금 안에서 이 미리보기의 표식(snapshot_token)을 다시 대조한다."""
        with self.repo.read_snapshot():
            inst = self.repo.get_instance(proc_inst_id)
            if not inst or inst.get('tenant_id') != self.tenant_id:
                raise KeyError('no such instance')
            return self._rework_proposal(inst, workitem_id)

    def definition_for_workitem(self, wi):
        if not wi or wi.get('tenant_id') != self.tenant_id:
            raise KeyError('no such work item')
        inst = self.repo.get_instance(wi['proc_inst_id'])
        if inst and inst.get('is_deleted'):
            raise InstanceRemoved(REMOVED_REASON)
        defn = self.definition_for(inst)
        if wi.get('proc_def_id') != inst['proc_def_id'] or wi.get('version') != inst['proc_def_version']:
            raise ValueError('이 단계와 처리 건의 흐름 판본이 다릅니다')
        if wi['activity_id'] not in defn.activities and wi['activity_id'] not in defn.events:
            raise ValueError('이 처리 건의 흐름에 없는 단계입니다')
        return defn

    def workitem_view(self, wid):
        wi = self.repo.get_workitem(wid)
        defn = self.definition_for_workitem(wi)
        activity = defn.activities.get(wi['activity_id']) or {}
        tool = activity.get('tool') or ''
        form = pinned_form(defn.raw, tool)          # 폼은 정의 판본 안에 있다(등록 검사가 요구) — 옛 판의 「살아 있는 폼 표」 갈래는 지웠다(P1-22)
        inst = self.repo.get_instance(wi['proc_inst_id'])
        values = engine.variables(inst)
        inputs = {key:deepcopy(values.get(key)) for key in activity.get('inputData', [])}
        return wi | {'tool':tool, 'form':form, 'inputs':inputs, 'events':self.repo.list_events(todo_id=wid)}

    def start_definition(self, def_id, version, event_id, values=None, alert=None, name=None, now=None, _alert_policy=None,
                         role_endpoints=None, _initial_agent_results=None, _coalesce_key=None):
        now = self._now(now)
        if not isinstance(event_id,str) or not event_id.strip():
            raise ValueError('같은 요청이 두 번 시작되지 않게 하는 요청 번호(event_id)가 필요합니다')
        if not isinstance(version,str) or not version.strip():
            raise ValueError('시작할 흐름의 판본을 지정하세요')
        defn = self.definition_for({'proc_def_id':def_id,'proc_def_version':version,'tenant_id':self.tenant_id})
        from . import handover
        is_handover = def_id == handover.DEFINITION_ID or any(f.get('contract') == handover.DRAFT for f in defn.raw.get('forms', {}).values())
        if defn.start_events()[0].get('eventDefinition') == 'message' and alert is None:
            raise ValueError('경보로 시작하는 흐름입니다. 사람이 직접 시작할 수 없습니다')
        from . import alert_policy
        policy=_alert_policy
        if alert is not None:
            policy=policy or alert_policy.for_definition(defn.raw,alert.get('pattern'))
            if policy['route']=='triage':
                if (def_id,version)!=(policy['target']['definition'],policy['target']['version']):
                    raise ValueError('이 흐름은 이 경보를 받지 않습니다. 현장 검토로 처리하세요')
                alert_policy.require_triage(defn)
        unknown_roles = sorted(set(role_endpoints or {}) - set(defn.roles))
        if unknown_roles:
            raise ValueError('이 흐름에 없는 역할입니다: ' + ', '.join(unknown_roles))
        values = dict(values or {})
        try:
            size = len(json.dumps(values, ensure_ascii=False))
        except (TypeError, ValueError) as e:
            raise ValueError(f'시작 값을 읽을 수 없습니다: {e}') from e
        if size > MAX_START_VALUES_CHARS:
            raise ValueError(f'시작 값이 너무 큽니다({size:,}자, 한도 {MAX_START_VALUES_CHARS:,}자). 큰 문서는 문서 등록에 넣으세요')
        protected=(PROTECTED_OUTPUTS | {'decision_id','_runtime_coalescing'}).intersection(values)
        if is_handover:
            handover.validate_start(values)
        start_form = defn.raw.get('startForm') if alert is None else None
        if start_form:
            # 사람 입력 시작 흐름을 바깥 프로그램이 직접 열 때도 화면과 같은 시작 폼으로 본다 — 전에는 칸 이름이 틀리거나 빠져도 빈 값으로 돌았다
            keys = [f['key'] for f in start_form.get('fields_json') or []]
            extra = sorted(set(values) - set(keys))
            if extra:
                raise ValueError(f"이 흐름의 시작 칸에 없는 값입니다: {', '.join(extra)}. 시작 칸: {', '.join(keys) or '없음'}")
            try:
                validate_output(start_form, values)
            except ValueError as e:
                raise ValueError(f"시작 값이 이 흐름의 시작 칸과 맞지 않습니다. {e}") from None
        if protected:
            raise ValueError('사건 번호와 승인 결과는 시작할 때 넣을 수 없습니다: ' + ', '.join(sorted(protected)))
        # One short definition lock also serializes aliases with reused request
        # IDs across different questions. No lock spans model/tool execution.
        key = json.dumps([self.tenant_id,def_id,'coalesced' if _coalesce_key else event_id])
        with self.repo.event_transaction(key):
            previous = self.repo.find_event_instance(self.tenant_id,def_id,event_id)
            if previous:
                if _coalesce_key and engine.variables(previous).get('_runtime_coalescing',{}).get('key') != _coalesce_key:
                    raise ValueError('이 요청 ID는 다른 질문·에이전트 조건에 이미 사용됐습니다')
                return None
            if _coalesce_key:
                # P1-02: 같은 질문 다시 보내기는 진행 중인 처리 건의 행을 잠그고 그 자리에서 요청 id 하나만 더한다 — 전에는 잠금 없이 읽은 옛 행
                # 전체를 다시 써서, 그 사이 엔진이 저장한 답 · 끝 상태를 지울 수 있었다
                active = self.repo.find_active_coalesced_instance(self.tenant_id,def_id,_coalesce_key)
                merged = self.repo.add_coalesced_event(active['proc_inst_id'], _coalesce_key, event_id, limit=100) if active else None
                if merged is not None:
                    return merged
                values['_runtime_coalescing'] = {'key':_coalesce_key,'events':[event_id]}
            if alert is not None:
                if not alert.get('asset') or not alert.get('alertId'):
                    raise ValueError('경보에 설비(asset)와 경보 번호(alertId)가 있어야 합니다')
                inc = self.hooks.new_incident(alert, recovery_policy=policy)
                values.update(asset=alert['asset'],alert=alert,alert_id=alert['alertId'],
                              pattern=alert.get('pattern'),incident=inc['id'])
            inst = engine.new_instance(defn, values, name=name, now=now, tenant_id=self.tenant_id)
            inst['start_event_id'] = event_id
            for b in inst['role_bindings']:          # B5: a start-time performer for a role (validated by the caller)
                if b['name'] in (role_endpoints or {}):
                    b['endpoint'] = role_endpoints[b['name']]
            adv = engine.start(defn, inst, now=now, time_scale=self.time_scale)
            self.repo.insert_instance(inst)
            inbox.apply_advance(self, inst, adv)
            # Server-owned, prevalidated source-cache results enter the normal
            # SUBMITTED lifecycle in this same transaction. A worker must never
            # observe an eligible row between cache creation and completion.
            initial = _initial_agent_results or {}
            matched = set()
            for wi in adv.created:
                if wi['activity_id'] not in initial:
                    continue
                if wi['status'] != 'IN_PROGRESS' or wi.get('agent_mode') != 'COMPLETE':
                    raise ValueError('초기 캐시 결과는 시작된 자동 완료 작업에만 연결할 수 있습니다')
                payload = deepcopy(initial[wi['activity_id']])
                form = pinned_form(defn.raw, wi.get('tool'))
                if form is not None:
                    validate_output(form, payload)
                wi.update(output=payload, status='SUBMITTED', draft_status='COMPLETED', consumer=None)
                matched.add(wi['activity_id'])
            if matched != set(initial):
                raise ValueError('캐시 결과를 연결할 시작 작업이 없습니다')
            self.repo.insert_workitems(adv.created)
            self.repo.update_instance(inst)
        self.hooks.audit(values.get('asset','-'),'process','INSTANCE_STARTED',
                         {'instance':inst['proc_inst_id'],'event_id':event_id,'definition':def_id,'version':version},
                         incident=values.get('incident'))
        self._project(inst)
        if self.hooks.case_started is not None:
            try:
                self.hooks.case_started(inst)
            except Exception as e:  # noqa: BLE001 — 연결 기록 실패가 이미 열린 처리 건을 되돌리지 않는다. 대신 처리 건 기록과 감사 기록에 남긴다
                log.exception("case_started hook failed for %s", inst['proc_inst_id'])
                self.hooks.audit(values.get('asset','-'),'process','CASE_LINK_FAILED',
                                 {'instance':inst['proc_inst_id'],'error':str(e)[:300]},incident=values.get('incident'))
                # 처리 기록 화면의 시작 단계에 보인다. 이 기록마저 못 쓰면(저장소 장애) 예외가 호출자에게 간다 — 경보 재전송은 같은 처리 건을 찾는다
                self.repo.record_events([{'job_id':'CASE_LINK_FAILED','todo_id':None,'proc_inst_id':inst['proc_inst_id'],'crew_type':'result',
                                          'event_type':'error','data':{'name':'결함 시뮬레이션 조작 연결 실패',
                                                                       'friendly':f'결함 시뮬레이션에서 누른 조작을 이 처리 건에 붙이지 못했습니다. {str(e)[:300]}'}}])
        return inst

    # ---------------------------------------------------------------- U4: deployed version · deploy · rollback · compare
    def deployed_definition(self, def_id: str | None = None) -> engine.Definition:
        """The version an alert RAISE opens: proc_def.prod_version of the alert definition (never the file, never `self.defn`)."""
        def_id = def_id or self.defn.id
        version = self.repo.deployed_version(def_id, self.tenant_id)
        if not version:
            raise LookupError(f'배포된 운영 판본이 없습니다: {def_id}')
        return self.definition_for({'proc_def_id':def_id,'tenant_id':self.tenant_id,'proc_def_version':version})

    def definition_status(self, def_id: str) -> dict:
        """Versions of one definition with the deployed one marked, whether each could be deployed (validate_definition), and the history."""
        rows = [r for r in self.repo.list_definitions(self.tenant_id) if r['id'] == def_id]
        if not rows:
            raise LookupError(f'등록된 정의가 없습니다: {def_id}')
        deployed = self.repo.deployed_version(def_id, self.tenant_id)
        versions = []
        for r in rows:
            problem = None
            try:
                validate_definition(deepcopy(r['definition']))
            except ValueError as e:
                problem = str(e)
            versions.append({'version': r['prod_version'], 'name': r.get('name'), 'registered_at': r.get('registered_at'),
                             'message': r.get('message'), 'deployed': r['prod_version'] == deployed, 'deployable': problem is None,
                             'problem': problem})
        history = self.repo.list_deployments(def_id, self.tenant_id)
        previous = history[0].get('previous_version') if history else None
        from .flow_deploy import alert_patterns, compare_base
        latest = rows[-1]['definition']
        head = self.repo.get_proc_def(def_id, self.tenant_id) or {}
        return {'id': def_id, 'name': rows[-1].get('name'), 'deployed_version': deployed,
                'class_flow': bool(deployed) and head.get('owner') == procdb.CLASS_OWNER,
                'alert_entry': def_id == self.defn.id or bool(alert_patterns(latest)), 'alert_patterns': alert_patterns(latest),
                'reference': def_id in self.reference_ids, 'reference_version': self.base_version if def_id == self.defn.id else None,
                'rollback_version': previous if previous and previous != deployed else None, 'versions': versions, 'history': history,
                'compare_base': compare_base(self, def_id)}

    def deploy_definition(self, def_id: str, version: str, by: str, reason: str, action: str = 'deploy', class_flow: bool = False) -> dict:
        """Make `version` the one new alerts open. Only a version that passes validate_definition; open instances keep theirs.
        class_flow=True: 수업 흐름 설치(course_bootstrap — 시작.bat)의 '수업 흐름' 배포(P9) — 포털의 [기준 흐름으로 되돌리기]가 남긴다(flow_deploy.deploy_reset)."""
        if class_flow and (action != 'deploy' or def_id in self.reference_ids):
            raise ValueError('수업 흐름 표시는 기준 흐름이 아닌 흐름의 배포에만 붙입니다'
                             + (f'. {def_id}{particle(def_id, "은")} 기준 흐름입니다' if def_id in self.reference_ids else ''))
        if not isinstance(by, str) or not by.strip():
            raise ValueError('배포한 사람을 적으세요')
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError('배포 사유를 적으세요')
        if not isinstance(version, str) or not version.strip():
            raise ValueError('배포할 판본을 지정하세요')
        row = self.repo.get_proc_def(def_id, self.tenant_id, version=version)
        if not row or not row.get('definition'):
            raise LookupError(f'{self._flow_name(def_id)}에 판본 {version}{particle(version, "이")} 등록돼 있지 않습니다')
        # 등록한 뒤 에이전트를 지우고 앞 판본으로 되돌려 배포하면 그 단계를 맡을 에이전트가 없다 — 경보가 난 뒤가 아니라 배포할 때 말한다
        from .agent_authoring import missing_agents
        gone = missing_agents(self, row['definition'])
        if gone:
            raise ValueError(f"{' · '.join(f'「{n}」' for n in gone)} 단계를 맡을 AI 에이전트가 지워져 배포하지 않았습니다. 단계 설정에서 AI 에이전트를 다시 골라 새 판본을 등록하세요")
        try:
            validate_definition(deepcopy(row['definition']))
        except ValueError as e:
            raise ValueError(f'검사를 통과하지 못한 판본은 배포할 수 없습니다: {e}') from e
        current = self.repo.deployed_version(def_id, self.tenant_id)
        if current == version:
            raise ValueError(f"{self._flow_name(def_id)}의 판본 {version}{particle(version, '은')} 이미 운영 판본입니다")
        if not class_flow and any(h['id'] == def_id and h.get('class_flow') for h in self.repo.deployed_heads(self.tenant_id)):
            # 표시 없이 바꾸면 수업 흐름이 학생 흐름이 되어 [기준 흐름으로 되돌리기]가 내린다(2026-10-25 학생 행위 점검)
            raise ValueError(f'{self._flow_name(def_id)}{particle(self._flow_name(def_id), "은")} 기본 제공 흐름이라 판본을 바꿀 수 없습니다. 고친 흐름은 「흐름 구분 이름」을 다르게 적어 가져와 배포하세요')
        record = self.repo.record_deployment(def_id, version, self.tenant_id, action=action, actor=by.strip(), reason=reason.strip(),
                                             class_flow=bool(class_flow))
        self.hooks.audit('-', by.strip(), {'deploy': 'DEFINITION_DEPLOYED', 'rollback': 'DEFINITION_ROLLED_BACK',
                                           'reset': 'DEFINITION_RESET'}.get(action, 'DEFINITION_DEPLOYED'),
                         {'definition': def_id, 'version': version, 'previous_version': current, 'reason': reason.strip(),
                          'class_flow': bool(class_flow)})
        from .flow_deploy import alert_name, alert_patterns
        patterns = alert_patterns(row['definition'])
        if def_id == self.defn.id:
            applies = '다음 경보부터'
        elif patterns:
            defn = engine.Definition.from_dict(row['definition'])
            applies = '다음 경보부터(' + ', '.join(alert_name(p, defn) for p in patterns) + ')'
        else:
            applies = '다음 직접 시작부터(경보 시작 조건 없음)'
        return {'definition': def_id, 'version': version, 'previous_version': current, 'action': action, 'deployment': record,
                'patterns': patterns, 'applies_to': applies, 'class_flow': bool(class_flow)}

    def rollback_definition(self, def_id: str, by: str, reason: str) -> dict:
        """Back to the version that was deployed before the current one (the newest deployment record's previous_version)."""
        status = self.definition_status(def_id)
        target = status['rollback_version']
        if not target:
            raise ValueError('되돌릴 이전 배포 판본이 없습니다')
        return self.deploy_definition(def_id, target, by, reason, action='rollback')

    def _flow_name(self, def_id: str) -> str:
        """거절 문장의 흐름 이름(가장 최근 등록 판본의 processDefinitionName, W3-17 — 전에는 「def_id@판본」 내부 id). 등록된 판본이 없으면 그것을 말하며 실패."""
        row = self.repo.get_proc_def(def_id, self.tenant_id)
        if not row:
            raise LookupError(f'등록된 흐름이 아닙니다: {def_id}. 흐름 목록에서 고르세요')
        return f"「{row.get('name') or def_id}」"

    def compare_definitions(self, def_id: str, from_version: str, to_version: str) -> dict:
        from .definition_diff import compare
        rows = [self.repo.get_proc_def(def_id, self.tenant_id, version=v) for v in (from_version, to_version)]
        missing = [v for v, r in zip((from_version, to_version), rows) if not r or not r.get('definition')]
        if missing:
            raise LookupError(f'{self._flow_name(def_id)}에 판본 {", ".join(missing)}{particle(", ".join(missing), "이")} 등록돼 있지 않습니다')
        return compare(rows[0]['definition'], rows[1]['definition'], {u['id']: u.get('username') or u['id'] for u in self.repo.list_users(None, self.tenant_id)})

    def alert_policy(self, pattern):
        """B4: the pattern's deployed flow (a student flow deployed for it, else the reference flow's deployed version)."""
        from . import alert_policy, flow_deploy
        return alert_policy.for_definition(flow_deploy.route_definition(self, pattern).raw,pattern)

    def receive_alert(self, alert: dict, policy: dict) -> dict:
        """경보로 처리 건을 여는 단 하나의 길(B-10): 원천 접수(main._admit_alert · Kafka)가 접수 때 고른 정책 그대로 연다.
        같은 경보 id 는 같은 처리 건이다(저장소에서 찾아 다시 열지 않는다)."""
        from . import alert_policy
        from .source_inbox import digest
        raw=self.definition_for({'tenant_id':self.tenant_id,'proc_def_id':policy['definition'],
                                 'proc_def_version':policy['version']}).raw
        if digest(alert_policy.for_definition(raw,alert.get('pattern')))!=digest(policy):
            raise ValueError('경보를 받은 뒤 흐름의 경보 설정이 바뀌어 처리하지 않았습니다. 같은 경보를 다시 보내세요')
        target=policy['target']
        def stored():
            return self.repo.find_event_instance(self.tenant_id,target['definition'],alert['alertId'])
        inst=stored()
        if inst is None:
            again=self._repeat_into_open_case(alert,target)
            if again is not None:return again
            self.start_definition(target['definition'],target['version'],alert['alertId'],alert=alert,_alert_policy=policy)
            inst=stored()
        if inst is None:raise RuntimeError('경보로 연 처리 건이 저장됐는지 확인하지 못했습니다')
        values=engine.variables(inst)
        if inst.get('proc_def_version')!=target['version'] or values.get('alert')!=alert:
            raise ValueError('같은 경보 번호로 이미 연 처리 건이 있는데 경보의 내용이나 흐름 판본이 다릅니다. 새 경보면 새 경보 번호로 보내세요')
        inc_id=values.get('incident')
        if not inc_id or self.hooks.incident_snapshot(inc_id) is None:
            raise RuntimeError('처리 건에 연결된 사건 기록을 찾지 못했습니다')
        earlier=self._take_over(inst)
        return {'instance':inst['proc_inst_id'],'incident':inc_id,'definition':target,**({'earlier':earlier} if earlier else {})}

    #: 사건이 이 상태면 그 처리 건은 곧 끝난다 — 그때 온 경보를 여기에 적으면 아무도 다루지 않는다(새 처리 건을 연다)
    ENDING = ("RESOLVED_WITHOUT_ACTION", "REJECTED_BY_OPERATOR", "CLOSED")

    def takes_repeats(self, inst: dict, target: dict) -> bool:
        """이 처리 건이 지금 그 경보를 받는 흐름 · 판본(target — 경보 정책)으로 연 것이고, 다른 처리 건에 넘기지 않았는가."""
        return ((inst['proc_def_id'], inst['proc_def_version']) == (target['definition'], target['version'])
                and not (inst.get('flow_state') or {}).get('taken_over'))

    def _repeat_into_open_case(self, alert: dict, target: dict) -> dict | None:
        """같은 설비에서 같은 종류의 경보로 연 처리 건이 아직 진행 중이면 새 처리 건을 열지 않고 그 건에 「또 울림」과 때를 적는다. 감지 프로그램이 잘못돼
        1분에 백 번을 보내도 처리 건은 하나이고, 진짜 다른 경보의 판단이 그 뒤에서 기다리지 않는다. 다른 종류의 경보는 묶지 않는다(원인이 다르다).
        지금 그 경보를 받는 흐름 · 판본으로 연 건에만 적는다(takes_repeats): 받는 흐름이 없어 현장 검토로 간 건이나 멈춘 옛 판본의 건에 적으면, 안내대로
        흐름을 새로 배포해도 그 흐름이 영영 돌지 않는다. 그런 앞 건은 새 처리 건이 이어받는다(_take_over).
        앞 건이 끝난 뒤 온 경보는 새 건이다. 본 흐름이 끝나고 곁가지(점선 시계의 알림 · 확인)만 남은 건도 그 일은 끝난 것이라 새 건이다 — 거기에 적으면 아무도 다루지 않는다.
        적었으면 접수 결과, 적을 건이 없으면 None."""
        for row in self.repo.open_alert_cases(self.tenant_id, alert.get('asset'), alert.get('pattern')):
            with self._transition(row['proc_inst_id']):
                inst = self.repo.get_instance(row['proc_inst_id'])
                inc_id = engine.variables(inst).get('incident') if inst else None
                snap = self.hooks.incident_snapshot(inc_id) if inc_id else None
                if not snap or inst['status'] != 'RUNNING' or inst.get('is_deleted') or snap['state'] in self.ENDING \
                        or not self.takes_repeats(inst, target):
                    continue
                defn, rows = self.definition_for(inst), self.repo.list_workitems(proc_inst_id=inst['proc_inst_id'], limit=None)
                if self._only_side_left(defn, inst, rows) or (snap['state'] == 'ESCALATED' and self._before_action_route(defn, 'ESCALATED') == 'close'
                                                              and self._ended_before_action(inst, rows, snap)):
                    continue
                new = self.hooks.repeat_alert(inc_id, alert)
                repeats = self.hooks.incident_snapshot(inc_id)['repeats']
                inst.setdefault('flow_state', {})['repeats'] = repeats
                self.repo.update_instance(inst)
                count = repeats['count']
                if new and (count <= 20 or count % 10 == 0):       # 수백 번 울려도 처리 기록을 덮지 않게 — 횟수와 마지막 때는 repeats 가 늘 말한다
                    self.repo.record_events([{'job_id': 'ALERT_REPEATED', 'todo_id': None, 'proc_inst_id': inst['proc_inst_id'], 'crew_type': 'result',
                        'event_type': 'task_working', 'data': {'name': '같은 경보가 또 울림', 'alertId': alert['alertId'], 't': alert.get('t'), 'count': count,
                        'friendly': f'같은 경보가 또 울려 이 처리 건에 적었습니다({count}번째)'}}])
                return {'instance': inst['proc_inst_id'], 'incident': inc_id, 'repeat': count,
                        'definition': {'definition': inst['proc_def_id'], 'version': inst['proc_def_version']}}
        return None

    def _take_over(self, inst: dict) -> list[dict]:
        """방금 연 처리 건이, 같은 설비 · 같은 경보로 먼저 연(다른 흐름 · 옛 판본의) 처리 건의 경보를 이어받는다. 한 경보에 새 조치를 내는 처리 건은 하나다 —
        둘이 저마다 승인받으면 같은 설비에 명령이 두 번 가고 정비 요청 · 발주가 겹친다. 그래서 앞 건은
          * 승인을 기다리는 중이면(다시 판단으로 돌아온 때도) 그 까닭으로 끝난다(_yield_case). 아직 아무것도 하지 않아 잃는 것이 없다.
          * 이미 승인한 조치를 하는 중이거나 그 뒤에 멈췄으면 그대로 둔다 — 낸 조치의 뒷일(효과 확인 · 입고 · 정비 완료 · 보고)은 그 건이 마친다.
          * 현장 검토 건은 사람이 검토만 하는 건이라 그대로 둔다.
        앞 건의 처리 기록에 어느 처리 건이 이어받았는지 남긴다. 같은 경보를 다시 처리해도 결과가 같다. 돌려줌 = 이어받은 앞 건 [{instance, name, ended}]."""
        v = engine.variables(inst)
        pids = [r['proc_inst_id'] for r in self.repo.open_alert_cases(self.tenant_id, v.get('asset'), v.get('pattern'))]
        if inst['proc_inst_id'] not in pids:
            return []
        by = {'instance': inst['proc_inst_id'], 'incident': v['incident'], 'name': self.definition_for(inst).name}
        out = []
        for pid in pids[:pids.index(inst['proc_inst_id'])]:
            handed = self._isolated(pid, 'alert taken over', self._hand_over, pid, by)
            if handed:
                out.append(dict(handed, ended=bool(self._isolated(pid, 'yield case', self._yield_case, pid))))
        return out

    def _hand_over(self, pid: str, by: dict) -> dict | None:
        with self._transition(pid):
            inst = self.repo.get_instance(pid)
            inc_id = engine.variables(inst).get('incident') if inst else None
            if not inc_id or inst['status'] != 'RUNNING' or inst.get('is_deleted') or self.hooks.incident_snapshot(inc_id) is None:
                return None
            name = self.definition_for(inst).name
            if self.hooks.alert_taken_over(inc_id, by) or not (inst.get('flow_state') or {}).get('taken_over'):
                inst.setdefault('flow_state', {})['taken_over'] = by
                self.repo.update_instance(inst)
                self.repo.record_events([{'job_id': 'ALERT_TAKEN_OVER', 'todo_id': None, 'proc_inst_id': pid, 'crew_type': 'result', 'event_type': 'task_working',
                    'data': {'name': '같은 경보를 새 처리 건이 이어받음', 'by': by,
                             'friendly': f"같은 경보가 다시 울렸고, 지금 이 경보를 받는 「{by['name']}」 흐름이 새 처리 건으로 이어받았습니다. 이 처리 건은 이미 한 일만 마무리합니다"}}])
            return {'instance': pid, 'name': name}

    def _yield_case(self, pid: str) -> bool:
        """경보를 새 처리 건에 넘긴 처리 건이 승인을 기다리고 있으면 사건을 그 까닭으로 닫는다(machine.on_yielded) — 처리 건은 조치 전에 끝난 사건의 길로
        끝난다(_abort_before_action). 이미 접수한 승인이 나가는 중이거나 나란히 가는 길의 조치가 아직 도는 중이면 그대로 두고, 다음 바퀴가 다시 본다
        (reconcile_terminal_incidents). 끝냈으면 True."""
        with self._transition(pid):
            inst = self.repo.get_instance(pid)
            if not inst or inst['status'] != 'RUNNING' or not (inst.get('flow_state') or {}).get('taken_over'):
                return False
            inc_id = engine.variables(inst)['incident']
            snap = self.hooks.incident_snapshot(inc_id)
            rows = self.repo.list_workitems(proc_inst_id=pid, limit=None)
            failed = {a['todo_id'] for a in self.repo.list_approvals(pid, self.tenant_id) if a['status'] == 'FAILED'}
            going = any(w['status'] == 'SUBMITTED' and w['id'] not in failed and self._tool_of(w) in (*self.APPROVAL_TOOLS, *self.CONTROL_TOOLS) for w in rows)
            if (not snap or snap['state'] != 'AWAITING_APPROVAL' or going or self._before_action_route(self.definition_for(inst), 'CLOSED') != 'close'
                    or not self._ended_before_action(inst, rows, snap) or not self._escalation_not_open(rows)):
                return False
            return self.hooks.incident_yielded(inc_id)

    # ---------------------------------------------------------------- turning work in
    @workitem_transition
    def submit_human(self, workitem_id, output, by):
        wi = self.repo.get_workitem(workitem_id)
        inst = self.repo.get_instance(wi['proc_inst_id'])
        inbox.require_task_actor(self.repo, self.tenant_id, inst, wi, by)
        return self.submit(workitem_id, output, by)

    @workitem_transition
    def answer_human(self, workitem_id, job_id, answer, by):
        wi = self.repo.get_workitem(workitem_id)
        inst = self.repo.get_instance(wi['proc_inst_id'])
        inbox.require_task_actor(self.repo, self.tenant_id, inst, wi, by, question=True)
        return self.human_response(workitem_id, job_id, answer, by)

    @workitem_transition
    def submit(self, workitem_id: str, output: dict | None, by: str | None = None, now: datetime | None = None) -> dict:
        """A person / a service turns a work item in: SUBMITTED, then the engine processes it right away (the polling loop
        would otherwise pick it up within its interval). Returns {instance, workitem, reached, ended, pending}."""
        now = self._now(now)
        wi = self.repo.get_workitem(workitem_id)
        if not wi:
            raise KeyError(workitem_id)
        inst = self.repo.get_instance(wi["proc_inst_id"])
        defn = self.definition_for_workitem(wi)
        self._check_deadline(wi,inst,defn,now)
        form = pinned_form(defn.raw, (defn.activities.get(wi['activity_id']) or {}).get('tool'))
        if form is not None:
            validate_output(form, output)
            check_result(form, inst, output)
            from .handover import validate_trace
            validate_trace(self.repo, wi, form, output)
        engine.submit(defn, inst, wi, output, now=now)
        wi["consumer"] = self.consumer
        if by:
            wi["log"] = (wi.get("log") or "") + f"submitted by {by}; "
        self.repo.update_workitem(wi)
        return self.process_workitem(wi, now=now)

    @workitem_transition
    def process_workitem(self, wi: dict, now: datetime | None = None) -> dict:
        """The engine's turn for one SUBMITTED row (the product's handle_workitem): judge, DONE/PENDING, reach the next."""
        now = self._now(now)
        fresh=self.repo.get_workitem(wi['id'])
        inst = self.repo.get_instance(wi["proc_inst_id"])
        if (not fresh or fresh['status']!='SUBMITTED' or fresh.get('consumer')!=wi.get('consumer')
                or inst.get('status')!='RUNNING'):
            return {'instance':inst,'workitem':fresh,'reached':[],'ended':None,'pending':False,'skipped':True}
        wi=fresh
        approval = self.repo.get_approval(wi['id'], self.tenant_id)
        if approval is not None and approval['status'] != 'DELIVERED':
            wi['consumer'] = 'approval:waiting'
            self.repo.update_workitem(wi)
            return {'instance':inst, 'workitem':wi, 'reached':[], 'ended':None,
                    'pending':True, 'approval_status':approval['status']}
        defn = self.definition_for_workitem(wi)
        form = pinned_form(defn.raw, (defn.activities.get(wi['activity_id']) or {}).get('tool'))
        citation_changes = []
        if form is not None:
            try:
                from .handover import reconcile_trace, tidy, validate_trace
                validate_output(form, wi.get('output'))
                wi['output'] = tidy(form, wi.get('output'))
                check_result(form, inst, wi.get('output'))
                wi['output'], citation_changes = reconcile_trace(self.repo, wi, form, wi.get('output'))
                validate_trace(self.repo, wi, form, wi.get('output'))
            except ValueError as rejected:
                if not result_contracts().get(form.get('contract'), (None, False))[1]:
                    raise
                # A077: a cited-extraction defect goes back to the agent as feedback (same CLI session) instead of
                # re-judging the identical output three times. Bounded like the product's validator loop.
                return self._return_for_correction(wi, inst, str(rejected), form=form)
        decision = None
        if engine.variables(inst).get('incident') and 'decision_id' in (wi.get('output') or {}):
            # 판단 결과는 세대와 상관없이 그 작업 · 세대가 낸 판단이어야 한다(P1-20 — 전에는 0세대면 대조하지 않아, 다른 사건의 판단 id 도
            # 승인 단계에 가서야 막혔다)
            from .decision_scope import validate_output as validate_decision_output
            decision = self.hooks.get_decision(wi['output']['decision_id'])
            validate_decision_output(inst, wi, decision)
            # 처리 건의 원인은 이 판단의 원인이어야 한다(decision_cause_gaps). 이 단계가 낼 수 있는 칸이면 에이전트가 고쳐 낸다(교정 루프 — 같은 판단
            # 그대로). 앞 단계 · 이전 세대가 정한 칸이면 이 단계는 고칠 수 없다 — 그 값을 정한 단계부터 다시 해야 해 사람에게 넘긴다(재시도 없음)
            mine, earlier = decision_cause_gaps(engine.variables(inst), wi['output'], decision,
                                                (defn.activities.get(wi['activity_id']) or {}).get('outputData') or [])
            if mine:
                return self._return_for_correction(wi, inst, cause_correction(decision, mine), form=form)
            if earlier:
                raise cause_changed(defn, inst, decision, earlier)
        rows = self.repo.list_workitems(proc_inst_id=wi["proc_inst_id"], limit=None)
        rows = [r if r["id"] != wi["id"] else wi for r in rows]
        adv = engine.process_submitted(defn, inst, wi, rows, now=now, time_scale=self.time_scale)
        recheck = self._recheck_round(inst, rows + [w for w in adv.created if w not in rows], defn) if adv.reached else None
        if recheck is not None:
            engine.clear_variables(inst, self.ROUND_VALUES)
        if not adv.pending and decision is not None:
            # 사건 카드(원인 진단)는 이 단계가 등록한 판단 기록의 서버 진단이다 — AI 가 결과 칸에 옮겨 적은 guide_card 가 아니다(incident_card).
            # DONE · 다음 단계를 커밋하기 전에 저장한다. 그 뒤 커밋이 실패하면 다시 처리할 때 같은 판단에서 같은 카드를 쓴다(명령은 나가지 않았다).
            self.hooks.update_incident_card(engine.variables(inst)["incident"], incident_card(decision))
        if not adv.pending:
            self._incident_approved(defn, inst, wi)
        if adv.ended == engine.HUMAN_CLOSE_END_EVENT:
            self._report_closed(defn, inst, rows, now)
        inbox.apply_advance(self, inst, adv)      # U5: 사람 단계 → 업무분장으로 담당자 해석(저장 전) · 알림(커밋 뒤)
        for row in adv.updated:
            self.repo.update_workitem(row)
        self.repo.insert_workitems(adv.created)
        self.repo.update_instance(inst)
        if adv.ended in (engine.HUMAN_CLOSE_END_EVENT, engine.JOIN_UNREACHABLE_END_EVENT):
            # #15: 본 흐름이 더 나아갈 길이 없다 — 왜 끝났는지 처리 기록에 남긴다(까닭대로 — P1-07)
            why, name = (('사람이 닫은 단계 뒤로는', '사람이 닫은 단계 뒤로 갈 길이 없어 처리 건을 닫음') if adv.ended == engine.HUMAN_CLOSE_END_EVENT
                         else ('기한이 지났거나 취소된 단계가 합류 지점으로 들어가', '합류할 수 없어 처리 건을 닫음'))
            self.repo.record_events([{'job_id':'CLOSED_BRANCH_END','todo_id':wi['id'],'proc_inst_id':wi['proc_inst_id'],'crew_type':'result',
                'event_type':'task_completed','data':{'name':name,'join':adv.waiting_joins,
                'friendly':f'{why} 흐름이 더 나아갈 수 없습니다. 처리 건을 「{engine.TECHNICAL_ENDS[adv.ended]}」{particle(engine.TECHNICAL_ENDS[adv.ended], "으로")} 끝냈습니다. '
                           '같은 일을 다시 하려면 새 처리 건으로 시작하세요'}}])
        if citation_changes:
            self.repo.record_events([{'job_id':'citation-reconcile:'+uuid4().hex,'todo_id':wi['id'],
                'proc_inst_id':wi['proc_inst_id'],'crew_type':'result','event_type':'task_working',
                'data':{'type':'notice','name':'인계 근거 쿼리 원천 대조 · 교정','changes':citation_changes}}])
        out = {"instance": inst, "workitem": wi, "reached": adv.reached, "ended": adv.ended, "pending": adv.pending}
        if adv.pending:
            self._after_commit(self.hooks.audit,engine.variables(inst).get("asset", "-"), "process", "TASK_PENDING",
                             {"instance": inst["proc_inst_id"], "task": wi["activity_id"], "log": wi.get("log")}, incident=engine.variables(inst).get("incident"))
            return out
        self._after_commit(self.hooks.audit,engine.variables(inst).get("asset", "-"), wi.get("user_id") or "process", "TASK_COMPLETED",
                         {"instance": inst["proc_inst_id"], "task": wi["activity_id"], "next": [w["activity_id"] for w in adv.reached], "ended": adv.ended},
                         incident=engine.variables(inst).get("incident"))
        self._after_commit(self._project,inst)
        if adv.ended:
            self._after_commit(self._settle_incident, inst["proc_inst_id"])
        if recheck is not None:
            self._after_commit(self._reopen_for_recheck, inst["proc_inst_id"], recheck["id"], wi.get("user_id") or "process", recheck_reason(wi, recheck))
        self._follow_reached(defn, inst, adv, now)
        return out

    def _follow_reached(self, defn, inst: dict, adv, now) -> None:
        """흐름이 닿은 단계의 뒷일(커밋 뒤): 판단의 다음 승인 단계면 누구 차례인지 판단에 적고, 시스템 단계면 바로 실행한다(기다리면 2초 폴링이 잡는다)."""
        decision_id = engine.variables(inst).get("decision_id")
        for row in adv.reached:
            if decision_id and self._tool_of(row) == self.APPROVAL_TOOL:
                self._after_commit(self._next_approval, inst["proc_inst_id"], decision_id, self._step_of(defn, inst, defn.activities[row["activity_id"]], row["id"]))
            if row["status"] == "SUBMITTED" and row.get("agent_orch") == engine.PROCESS_ORCH:
                self._after_commit(self._run_service,inst,row,now)

    def _next_approval(self, proc_inst_id: str, decision_id: str, step: dict) -> None:
        """흐름이 조치 후보 승인 단계를 열었다. 이번 판단에서 앞사람이 이미 승인했으면 다음 승인자의 차례이고, 그 승인이 흐름이 되돌아오기 전의 것이거나(새
        판단 없이 승인으로만 돌아옴) 판단이 반려됐으면(구매팀장 반려 → 구매 담당 승인으로 되돌아감) 처음처럼 다시 고르게 한다."""
        inst = self.repo.get_instance(proc_inst_id)
        d = self.hooks.get_decision(decision_id) or {}
        inc_id = engine.variables(inst).get("incident")
        now_rows = {w["id"] for w in self._round_rows(inst, self.repo.list_workitems(proc_inst_id=proc_inst_id, limit=None),
                                                       self.hooks.incident_snapshot(inc_id) if inc_id else None)}
        earlier = [a.get("todo") for a in d.get("approvals") or []]
        if d.get("state") == "REJECTED" or (earlier and not now_rows & set(earlier)):
            asking = self.hooks.ask_again(decision_id)
            if asking != decision_id:                       # 거래를 낸 판단은 새 번호로 다시 묻는다 — 처리 건의 판단 번호도 그것으로(누가 낸 판단인지는 그대로)
                with self._transition(proc_inst_id):
                    inst = self.repo.get_instance(proc_inst_id)
                    if engine.variables(inst).get("decision_id") == decision_id:
                        engine.set_variables(self.definition_for(inst), inst, {"decision_id": asking}, source=(inst.get("variable_sources") or {}).get("decision_id"))
                        self.repo.update_instance(inst)
        elif earlier:
            self.hooks.next_approval(decision_id, step)

    # ---------------------------------------------------------------- 승인 단계 · 다시 판단
    APPROVAL_TOOL = approval_part.CARD_TOOL
    #: 사람이 승인하는 단계의 tool 둘 — 조치 후보 승인(판단의 안을 고름)과 일반 사람 승인(에이전트가 낸 안을 고름)
    APPROVAL_TOOLS = (approval_part.CARD_TOOL, approval_part.TOOL)

    @classmethod
    def _approval_steps(cls, defn) -> set[str]:
        return {a["id"] for a in defn.activities.values() if a.get("tool") in cls.APPROVAL_TOOLS}

    @classmethod
    def _acting_steps(cls, defn) -> set[str]:
        """바깥(설비 · 업무 시스템 · 내 시스템)에 무언가를 내는 단계 — 읽기만 하는 확인은 아니다."""
        return {a["id"] for a in defn.activities.values() if a.get("tool") in cls.CONTROL_TOOLS and a.get("tool") != "incident:reobserve"
                and not effect_parts.is_read_check(a)}

    def _next_approval_step(self, defn, from_activity: str, known: dict) -> dict | None:
        """이 승인 뒤, 무언가를 실행하기 전에 닿을 수 있는 다음 승인 단계의 활동(없으면 None). 조건에 쓴 값을 모두 알면 엔진과 같은 판정으로 길을 고르고,
        아직 모르는 값의 갈림이면 두 길을 다 본다."""
        approvals = self._approval_steps(defn)
        ahead = engine.reachable_activities(defn, from_activity, known, stop=approvals | self._acting_steps(defn))
        return next((defn.activities[a] for a in ahead if a in approvals), None)

    def _step_of(self, defn, inst: dict, activity: dict, todo_id: str | None = None) -> dict:
        """승인 단계 하나가 누구 몫인가 {todo, activity, name, role, role_name}. 흐름이 역할이 아니라 사람에게 맡겼으면 role 은 비운다."""
        binding = engine.instance_binding(defn, inst, activity.get("role")) or {}
        endpoint = binding.get("endpoint") or ""
        role = endpoint if endpoint.startswith(inbox.ROLE) else None
        return {"todo": todo_id, "activity": activity["id"], "name": activity.get("name") or activity["id"], "role": role,
                "role_name": self._role_name(role) if role else None}

    def _role_name(self, role: str | None) -> str | None:
        return next((r.get("username") or r["id"] for r in inbox.role_users(self.repo, self.tenant_id) if r["id"] == role), role)

    def _incident_approved(self, defn, inst: dict, wi: dict) -> None:
        """마지막 승인이 끝났고 승인한 안에 이 흐름이 낼 설비 명령이 없으면 사건을 「승인 — 흐름이 실행 중」으로 옮긴다(machine.on_flow_approved). 두 승인
        단계(조치 후보 승인 · 일반 사람 승인)가 모두 이 한 곳(process_workitem)을 지난다. 승인했는가는 서버가 넣는 승인자 값(approved_by — 반려는 지운다)으로
        본다.
          * 실행하기 전에 다음 승인이 남았으면(_next_approval_step) 옮기지 않는다 — 다음 사람이 반려할 수 있고, 아직 아무것도 하지 않았다. 갈림을 미리 알 수
            없어 남겨 두었는데 그 승인을 거치지 않으면 첫 실행 단계가 옮긴다(_begin_execution). 전에는 첫 승인에서 옮겨, 구매팀장이 반려하면 결과 보고가
            「반려는 승인 대기 중인 사건만 닫습니다」로 세 번 실패해 멈췄다.
          * 설비 명령이 있고 이 승인 뒤 갈 수 있는 길에 설비 명령 단계가 있으면 그 단계가 사건을 CMD_ISSUED 로 옮기므로(machine.on_approve) 두지 않는다. 그
            사이 경보가 풀리면 설비에 명령을 내지 않고 「조치 전 해소」로 닫기 위해서다.
        DONE · 다음 단계를 커밋하기 전에 적는다(update_incident_card 와 같은 차례) — 커밋이 실패해 같은 승인 행을 다시 처리해도 이미 옮긴 사건은 그대로다."""
        if (defn.activities.get(wi["activity_id"]) or {}).get("tool") not in self.APPROVAL_TOOLS:
            return
        v = engine.variables(inst)
        if not v.get("incident") or not v.get("approved_by") or self._next_approval_step(defn, wi["activity_id"], v) is not None:
            return
        if v.get("commands") and COMMAND_STEP in {defn.activities[a].get("tool")
                                                  for a in engine.reachable_activities(defn, wi["activity_id"], v)}:
            return
        self.hooks.flow_approved(v["incident"], v["approved_by"])

    def _begin_execution(self, v: dict, *, command: bool = False) -> None:
        """승인 뒤 첫 실행 단계 — 다음 승인을 거치지 않는 길로 왔으면 여기서 승인이 끝난 것으로 적는다(사건 · 판단). 이미 옮겼으면 아무것도 바꾸지 않는다.
        설비 명령 단계는 사건을 스스로 옮긴다(machine.on_approve)."""
        if v.get("incident") and v.get("approved_by") and not command:
            self.hooks.flow_approved(v["incident"], v["approved_by"])
        if v.get("decision_id"):
            self.hooks.finalize_decision(v["decision_id"])

    #: 흐름이 다시 판단으로 돌아가면 지금 사실이 아닌 값 — 앞 승인과 앞 결과(기록 · 승인 원문 · 사건 이력에는 그대로 남는다)
    ROUND_VALUES = ("commands", "chosen_option", "chosen_skill", "chosen_skill_kind", *approval_part.SERVER_VALUES, *effect_parts.PURCHASE_VALUES,
                    "incident_outcome", "incident_reason", "result_report")

    @staticmethod
    def _round_rows(inst: dict, rows: list[dict], snap: dict | None) -> list[dict]:
        """지금 판단이 시작된 뒤의 단계 행 — 다시 수행한 차수가 같고, 흐름이 다시 판단으로 돌아온 행(사건의 round)부터."""
        generation = int(inst.get("rework_generation") or 0)
        mine = [w for w in rows if int(w.get("generation") or 0) == generation]
        start = next((w for w in mine if w["id"] == (snap or {}).get("round")), None)
        return mine if start is None else [w for w in mine if engine.workitem_order(w) >= engine.workitem_order(start)]

    def _recheck_round(self, inst: dict, rows: list[dict], defn=None) -> dict | None:
        """흐름이 다음 판단으로 간 자리의 행 — 사건을 다시 승인 대기로 열어야 새 판단 접수 · 승인 · 반려가 된다(machine.on_recheck_reopen). 없으면 None.
          * 판단을 새로 내는 단계에 닿았다: 효과 확인 미달 → 다시 판단, 회복한 뒤 근본 조치를 따로 판단하는 흐름의 둘째 판단.
          * 끝난 단계로 되돌아갔고 그 뒤의 모든 길이 끝나기 전에 사람 승인을 지난다: 되돌아간 자리가 진단처럼 판단보다 앞인 흐름, 사람이 다시 분석한 뒤
            승인으로 가는 흐름. (되돌아간 확인 단계가 「정상」이면 바로 끝나는 흐름은 아니다.)
        사건이 이미 승인을 기다리거나 명령이 설비에 가 있으면 None. 나란히 가는 길의 시스템 단계(명령 · 효과 확인 …)가 아직 돌고 있어도 None 이다 — 그
        단계가 재고 있는 조치를 이력으로 옮기지 않고, 끝난 뒤 폴링이 연다(_reconcile_recheck)."""
        inc_id = engine.variables(inst).get("incident")
        snap = self.hooks.incident_snapshot(inc_id) if inc_id else None
        if not snap or snap["state"] in incident_machine.NOT_RECHECKABLE:
            return None
        defn = defn or self.definition_for(inst)
        approvals = self._approval_steps(defn)
        if not approvals:
            return None
        mine = self._round_rows(inst, rows, snap)
        done = {w["activity_id"] for w in mine if w["status"] == "DONE"}
        ends = {e for e, ev in defn.events.items() if ev.get("type") == "endEvent"}

        def asks_a_person(start):
            seen, todo, met = set(), [start], False
            while todo:
                n = todo.pop()
                if n in approvals:
                    met = True
                    continue
                if n in ends:
                    return False
                if n not in seen:
                    seen.add(n)
                    todo.extend(s["target"] for s in defn.outgoing(n))
            return met
        live = [w for w in mine if w["status"] in ("TODO", "IN_PROGRESS", "SUBMITTED", "PENDING") and w["activity_id"] in defn.activities]
        if any(w["status"] == "SUBMITTED" and self._tool_of(w) in self.CONTROL_TOOLS for w in live):
            return None
        return next((w for w in live if (w["status"] != "TODO" and "decision_id" in (defn.activities[w["activity_id"]].get("outputData") or []))
                     or (w["activity_id"] in done and asks_a_person(w["activity_id"]))), None)

    def _reopen_for_recheck(self, proc_inst_id: str, row_id: str, by: str, reason: str) -> bool:
        inst = self.repo.get_instance(proc_inst_id)
        inc_id = engine.variables(inst).get("incident") if inst else None
        if not inc_id:
            return False
        if self.hooks.reopen_for_recheck is None:
            raise ValueError("다시 판단하도록 사건을 여는 기능이 연결되지 않았습니다")
        changed = self.hooks.reopen_for_recheck(inc_id, row_id, by, reason)
        if changed:
            self.repo.record_events([{"job_id": "INCIDENT_REOPENED_RECHECK", "todo_id": row_id, "proc_inst_id": proc_inst_id,
                                      "crew_type": "result", "event_type": "task_working",
                                      "data": {"name": "다시 판단으로 돌아감", "incident": inc_id, "by": by, "reason": reason, "friendly": reason}}])
        return changed

    def poll_once(self, now: datetime | None = None) -> int:
        """Completion polling: claim SUBMITTED rows nobody holds and process them; a failure counts a retry, the third one
        blocks as PENDING with its error for recovery. An explicit current-condition
        refusal stops immediately for new judgment and consent. B-11: 처리 건 · 행 하나의 예외는 그 처리 건의 기록으로 남고,
        이 바퀴의 다른 처리 건과 다른 일(대기 행 · 끝난 사건 정리 · 그래프 반영)은 계속 돈다."""
        now = self._now(now)
        # P1-05: 엔진이 집은 행은 같은 바퀴 안에서 처리하거나(_fail 이 표식을 지움) 놓는다. 바퀴 처음에도 이 엔진 이름이 붙은 제출 행이 남아
        # 있으면 지난 바퀴 · 지난 기동(같은 이름 — 컨테이너 pid 1)이 처리 도중 끊긴 것이라 다시 집을 수 있게 놓는다(전에는 30분 정리만 풀었다).
        self.repo.release_engine_claims(self.consumer, self.tenant_id)
        delivered = self.reconcile_approvals(now)
        claimed = self.repo.claim_submitted(self.consumer, tenant_id=self.tenant_id)
        for wi in claimed:
            try:
                if wi.get("agent_orch") == engine.PROCESS_ORCH and not wi.get("output"):
                    inst = self.repo.get_instance(wi["proc_inst_id"])
                    self._run_service(inst, wi, now)
                else:
                    self.process_workitem(wi, now=now)
            except Exception as e:  # every failure releases or blocks the claim
                self._isolated(wi['proc_inst_id'], 'engine', self._fail, wi, e, now)
        serviced = self.reconcile_services(now)
        aborted = self.reconcile_terminal_incidents(now)
        settled = self.reconcile_open_incidents(now)
        self.reconcile_open_decisions()
        self.announce_stuck()
        self.reconcile_projections(now=now)
        return delivered+len(claimed)+serviced+aborted+settled

    def announce_stuck(self) -> int:
        """사람 조치를 기다리며 멈춘 단계를 참여자에게 한 번 알린다 — 전에는 멈춰도 알림이 없어, 다른 화면에 있으면 몰랐다. 엔진이 멈춘 것(시스템 단계)과 워커가
        멈춘 것(AI 실행 실패 · 판단 보류)을 같은 자리에서 본다. 사람이 스스로 취소한 실행은 알리지 않는다. 다시 켠 뒤 또 알리지 않게 알린 사실을 그 단계의 기록에
        남긴다(마지막 실패 기록보다 뒤에 있으면 이미 알렸다). 돌려줌 = 알린 단계 수."""
        rows = {(w['id'], w.get('rework_count') or 0): w for w in self.repo.stuck_workitems(self.tenant_id) if stuck_kind(w) not in (None, 'cancelled')}
        fresh = [w for key, w in rows.items() if key not in self._told_stuck]
        self._told_stuck = set(rows)
        told = 0
        for w in fresh:
            told += bool(self._isolated(w['proc_inst_id'], 'stuck notice', self._tell_stuck, w))
        return told

    def _tell_stuck(self, w: dict) -> bool:
        events = self.repo.list_events(todo_id=w['id'], limit=None)
        last = next((e for e in reversed(events) if e.get('job_id') == 'STEP_STUCK_TOLD' or e.get('event_type') in ('error', 'task_deferred')), None)
        if last is not None and last.get('job_id') == 'STEP_STUCK_TOLD':
            return False
        inst = self.repo.get_instance(w['proc_inst_id'])
        inbox.notify_stuck(self.repo, self.tenant_id, inst, w, stuck_because(events))
        self.repo.record_events([{'job_id': 'STEP_STUCK_TOLD', 'todo_id': w['id'], 'proc_inst_id': w['proc_inst_id'], 'crew_type': 'result',
                                  'event_type': 'task_working', 'data': {'name': '단계가 멈춘 것을 담당자에게 알림'}}])
        return True

    def _isolated(self, pid: str, what: str, fn, *args):
        """B-11: 처리 건 하나의 일 하나를 돌린다. 예외는 위로 올리지 않고 로그와 그 처리 건의 기록(event error)에 남긴다 — 한 처리 건이
        폴링 한 바퀴(다른 처리 건 · 타이머)를 멈추지 않게. 돌려줌 = fn 의 결과(실패면 None)."""
        try:
            return fn(*args)
        except Exception as error:  # noqa: BLE001
            raw = f'{type(error).__name__}: {str(error)[:300]}'
            try:
                # P1-28: 같은 실패가 그 처리 건의 마지막 기록이면(그 뒤 아무 진행도 없었으면) 다시 쌓지 않는다. 고쳐져 진행한 뒤 다시 실패하면
                # 새로 남긴다. 전에는 메모리 집합이 끝없이 늘고, 한 번 기록한 실패는 process 를 다시 켤 때까지 다시 기록하지 않았다.
                last = self.repo.list_events(proc_inst_id=pid, limit=1)
                if last and last[-1].get('job_id') == 'ENGINE_STEP_FAILED' and (last[-1].get('data') or {}).get('step') == what \
                        and (last[-1].get('data') or {}).get('raw_error') == raw:
                    log.warning('instance %s: %s failed again (same error, already recorded): %s', pid, what, raw)
                    return None
                log.exception('instance %s: %s failed', pid, what)
                self.repo.record_events([{'job_id': 'ENGINE_STEP_FAILED', 'todo_id': None, 'proc_inst_id': pid, 'crew_type': 'result',
                                          'event_type': 'error',
                                          'data': {'name': '엔진 처리 실패', 'step': what, 'raw_error': raw,
                                                   'friendly': '이 처리 건을 진행하다 오류가 나 이번 차례를 건너뛰었습니다. 2초 뒤 다시 합니다. '
                                                               '같은 기록이 계속 쌓이면 시스템 관리자에게 알리세요'}}])
            except Exception:  # noqa: BLE001 — 기록 저장소마저 실패: 로그가 마지막 증거
                log.exception('instance %s: %s failed and the failure could not be recorded', pid, what)
            return None

    CORRECTION_ROUNDS = 3   # product process_validator: bounded correction rounds, then stop with the best-known state

    def _return_for_correction(self, wi: dict, inst: dict, reason: str, *, form=None) -> dict:
        """A077 (meeting L253~302): the extraction proposal failed the citation/structure contract. Hand the exact reason
        back to the agent as feedback and let it correct the *same* proposal in the same CLI session; after
        CORRECTION_ROUNDS rejections the task blocks as PENDING for a person, with every reason kept."""
        feedback = wi.get('feedback') if isinstance(wi.get('feedback'), dict) else {}
        history = list(feedback.get('history') or []) + [reason]
        attempt = len(history)
        from .result_correction import guidance
        label, check, instruction = guidance(form)
        wi['log'] = (wi.get('log') or '') + f'[Rejected {attempt}/{self.CORRECTION_ROUNDS}] {reason[:300]}; '
        wi['feedback'] = {'kind': 'validation', 'attempt': attempt, 'history': history,
                          'text': f'{label}{particle(label, "이")} {check}에서 거부되었습니다({attempt}/{self.CORRECTION_ROUNDS}): {reason}\n{instruction}'}
        wi['draft'] = deepcopy(wi.get('output'))          # the previous proposal (and its cliagents_session_id) stays readable
        wi['output'] = None
        if attempt >= self.CORRECTION_ROUNDS:
            wi.update(status='PENDING', consumer=None, end_date=None)
            event = {'name': f'{label} 형식이 맞지 않아 멈춤', 'recovery': 'human_review', 'attempt': attempt, 'reasons': history}
        else:
            wi.update(status='IN_PROGRESS', draft_status='FB_REQUESTED', consumer=None, end_date=None)
            event = {'name': f'{label}{particle(label, "을")} 다시 쓰게 함', 'recovery': 'agent_correction', 'attempt': attempt, 'reasons': history}
        self.repo.update_workitem(wi)
        self.repo.record_events([{'job_id': 'TASK_REJECTED', 'todo_id': wi['id'], 'proc_inst_id': wi['proc_inst_id'], 'crew_type': 'agent',
                                  'event_type': 'error', 'data': event}])
        self._after_commit(self._project, inst)
        return {'instance': inst, 'workitem': wi, 'reached': [], 'ended': None, 'pending': True, 'correction': event}

    @workitem_transition
    def _fail(self, wi: dict, err: Exception, now: datetime | None) -> None:
        """단계 하나가 실패했다. 시스템 단계가 바깥에 닿지 못한 것이면 쉬는 시간을 늘려 가며 다시 하고(RETRY_WAITS_S — 다음 때는 이 행의 due_date),
        거절 · 사람이 볼 일이면 바로 멈춘다. 멈출 때 회복 길(recovery)을 함께 적는다 — 까닭 문장 · 화면의 행동(attention) · 다시 하기 요청이 모두 이 기록을
        따른다. 안내는 실제로 되는 행동만 말한다."""
        fresh = self.repo.get_workitem(wi["id"]) or wi
        if fresh['status']!='SUBMITTED' or fresh.get('consumer')!=wi.get('consumer'):
            return
        now = self._now(now)
        inst = self.repo.get_instance(fresh["proc_inst_id"])
        service = fresh.get('agent_orch') == engine.PROCESS_ORCH and fresh.get('tool') is not None
        retry = int(fresh.get("retry") or 0) + 1
        review_required = isinstance(err, ApprovalReviewRequired)
        effect_review = self._unconfirmed_effect(fresh)
        kind = failure_kind(err)
        limit = len(RETRY_WAITS_S) + 1 if service and kind == 'unreachable' else 1 if service and kind == 'refused' else MAX_RETRIES
        stopped = review_required or effect_review or isinstance(err, (ServiceLoopLimit, StepNeedsPerson)) or retry >= limit
        raw = f"{type(err).__name__}: {str(err)[:300]}" + (f" ({err.raw})" if getattr(err, 'raw', None) else '')
        log.warning("%s %s failed (%d/%d): %s", fresh["proc_inst_id"], fresh["activity_id"], retry, limit, raw)
        fresh.update(retry=retry, consumer=None, log=(fresh.get("log") or "") + f"[Error] {raw}; ")
        next_at = None
        if stopped:
            fresh.update(status="PENDING", end_date=None, **({'due_date': None} if service else {}))
        elif service:
            wait = RETRY_WAITS_S[min(retry, len(RETRY_WAITS_S)) - 1]
            next_at = engine.now_iso(now + timedelta(seconds=wait))
            # 담당 표식을 둔 채 마감을 적으면 폴링(waiting_services)이 그때 다시 집는다 — 표식을 지우면 2초마다 바로 집힌다
            fresh.update(consumer=f'{self.consumer}:service:retry', due_date=next_at)
        self.repo.update_workitem(fresh)
        if effect_review:
            recovery = "verify_external_effect"
        elif review_required:
            recovery = "new_judgment_and_consent"
        elif isinstance(err, (StepNeedsPerson, ServiceLoopLimit)):
            recovery = "person"
        elif stopped and service and inst is not None:
            recovery = resend_path(self._activity_of(fresh), engine.variables(inst))
        else:
            recovery = "bounded_retry"
        friendly = failure_sentence(fresh, err, retry, stopped=stopped, actions=stuck_actions(fresh, recovery) if stopped else [],
                                    review_required=review_required, effect_review=effect_review,
                                    wait_s=RETRY_WAITS_S[min(retry, len(RETRY_WAITS_S)) - 1] if next_at else None, unreachable=kind == 'unreachable')
        self.repo.record_events([{"job_id": "TASK_REVIEW_REQUIRED" if review_required else "TASK_ERROR", "todo_id": fresh["id"], "proc_inst_id": fresh["proc_inst_id"], "crew_type": "agent",
                                  "event_type": "error", "data": {"name": "승인 뒤 조건이 바뀜" if review_required else "단계 실패" if stopped else "잠시 뒤 다시 함",
                                                                  "raw_error": raw, "retry": retry, "next_at": next_at, "stopped": stopped,
                                                                  "friendly": friendly, "reason": failure_reason(err), "recovery": recovery,
                                                                  "external_effect_review": effect_review,
                                                                  "assessment": deepcopy(err.report) if review_required else None,
                                                                  "service_result": err.result if isinstance(err, ServiceExecutionError) else None}}])
        if inst:
            self._after_commit(self._project,inst)

    # ---------------------------------------------------------------- the human task: pick one action card (form select_card)
    def _review_scope(self, wi, inst):
        values = engine.variables(inst)
        return {'kind':'instance','tenant':self.tenant_id,'instance':wi['proc_inst_id'],'workitem':wi['id'],
                'asset':values.get('asset'),'incident':values.get('incident')}

    def _require_new_generation_decision(self, inst, decision_id):
        if not int(inst.get('rework_generation') or 0):
            return
        values = engine.variables(inst)
        source = (inst.get('variable_sources') or {}).get('decision_id') or {}
        producer = self.repo.get_workitem(source.get('id')) if source.get('id') else None
        if (not decision_id or values.get('decision_id') != decision_id or not producer
                or producer['status'] != 'DONE' or producer.get('generation') != inst['rework_generation']):
            raise ValueError('다시 수행한 차수의 판단이 아직 끝나지 않았습니다. 새 판단이 나온 뒤 승인하세요')
        from .decision_scope import validate_output as validate_decision_output
        decision = self.hooks.get_decision(decision_id) if self.hooks.get_decision else None
        validate_decision_output(inst, producer, decision)

    def preview_choice(self, workitem_id, decision_id, option_id, parameters, now=None):
        """[새 예측 검토]: 처리 건 잠금 없이 확인하고 agent 의 새 예측을 기다린다(P1-04 — 최대 20초 동안 같은 처리 건의 워커 저장 · 임대 갱신을
        막지 않게). 검토본은 승인을 주지 않는다 — 승인(select)이 잠금 안에서 카드 · 세대 · 판단을 다시 대조한다."""
        wi = self.repo.get_workitem(workitem_id)
        if not wi or wi.get('tenant_id') != self.tenant_id:
            raise KeyError(workitem_id)
        if self._tool_of(wi) != self.APPROVAL_TOOL or wi['status'] != 'IN_PROGRESS':
            raise ValueError('승인을 기다리는 단계에서만 새 예측을 볼 수 있습니다')
        inst = self.repo.get_instance(wi['proc_inst_id'])
        defn = self.definition_for(inst)
        self._check_deadline(wi,inst,defn,now)
        self._require_new_generation_decision(inst, decision_id)
        if engine.variables(inst).get('decision_id') != decision_id:
            raise ValueError(NOT_THIS_DECISION)
        if self.hooks.preview_decision is None:
            raise ValueError('새 예측을 보는 기능이 연결되지 않았습니다')
        review = self.hooks.preview_decision(decision_id,option_id,parameters,self._review_scope(wi,inst))
        self._check_deadline(wi,inst,defn,now)
        return review

    def _open_card(self, workitem_id: str) -> dict:
        """승인할 수 있는 카드 선택 작업 행 — 진행 중이 아니면 왜 아닌지 학생이 읽을 사유로 멈춘다."""
        wi = self.repo.get_workitem(workitem_id)
        if not wi or self._tool_of(wi) != self.APPROVAL_TOOL:
            raise KeyError(workitem_id)
        if wi["status"] != "IN_PROGRESS":
            raise ValueError(self._closed_step(wi))
        return wi

    def card_skips(self, decision: dict) -> dict | None:
        """판단 하나의 카드마다, 그 판단을 낸 처리 건의 흐름이 승인 뒤 내지 않는 동작과 그 문장 {카드 id: {skipped, text}} — 승인 화면이 서버 사실로
        보인다(GET /api/decisions/{id}). 승인 단계는 판단을 낸 단계 뒤의 카드 승인 단계다. 처리 건에 묶이지 않은 판단 · 정리된 처리 건 · 카드 승인
        단계가 없는 흐름은 None."""
        scope = (decision.get('origin') or {}).get('process_scope') or {}
        inst = self.repo.get_instance(scope['instance']) if scope.get('instance') else None
        if not inst or inst.get('tenant_id') != self.tenant_id or inst.get('is_deleted'):
            return None
        defn = self.definition_for(inst)
        producer = self.repo.get_workitem(scope['workitem']) if scope.get('workitem') else None
        if not producer or producer['activity_id'] not in defn.activities:
            return None
        approval = next((a for a in defn.downstream_activities(producer['activity_id'])
                         if defn.activities[a].get('tool') == self.APPROVAL_TOOL), None)
        if approval is None:
            return None
        out = {}
        for option in decision.get('options') or []:
            skipped = skipped_actions(defn, approval, option)
            said = [s for s in (skipped_sentence(defn.name, skipped, done=False), stopping_step(defn, approval, option)) if s]
            out[option['id']] = {'skipped': skipped, 'text': '. '.join(said) or None}
        return out

    def approved_skips(self, inst: dict, defn: engine.Definition) -> list[dict]:
        """승인한 카드(처리 건 값 chosen_option)의 동작 가운데 이 흐름이 내지 않는 것 — 결과 보고가 싣는다. 승인한 카드 승인 단계(이번 세대에서 끝난
        행)가 없으면 빈 목록(승인 없이 끝난 보고)."""
        option = engine.variables(inst).get('chosen_option')
        if not isinstance(option, dict) or not option.get('id'):
            return []
        generation = int(inst.get('rework_generation') or 0)
        # 한 판단에 두 사람이 차례로 승인했으면 첫 승인부터 본다 — 그 뒤의 길 전부가 이 안의 동작을 낼 수 있던 자리다
        approval = next((w['activity_id'] for w in sorted(self.repo.list_workitems(proc_inst_id=inst['proc_inst_id'], limit=None), key=engine.workitem_order)
                         if self._tool_of(w) == self.APPROVAL_TOOL and w['status'] in ('SUBMITTED', 'DONE')
                         and int(w.get('generation') or 0) == generation and w['activity_id'] in defn.activities), None)
        return skipped_actions(defn, approval, option) if approval else []

    def approval_turn(self, inst: dict, defn: engine.Definition, items: list[dict], approvals: list[dict], events: list[dict]) -> dict | None:
        """지금 열린 승인 단계가 몇 번째 승인인가, 앞사람은 무엇을 승인했나, 승인하면 다음이 무엇인가 — 화면이 「구매 담당이 승인한 안입니다」 · 「승인하면
        구매팀장 승인으로 넘어갑니다」를 서버 사실로 말한다. 승인 단계가 열려 있지 않으면 None."""
        turn = next((w for w in items if self._tool_of(w) in self.APPROVAL_TOOLS and w['status'] == 'IN_PROGRESS' and w['activity_id'] in defn.activities), None)
        if turn is None:
            return None
        v = engine.variables(inst)
        snap = self.hooks.incident_snapshot(v['incident']) if v.get('incident') else None
        activity = defn.activities[turn['activity_id']]
        previous = self._earlier_approvals(inst, activity, items, approvals, events, snap)
        # 앞사람이 고른 안을 아는 때만 그 안의 값으로 길을 고른다 — 아직 고르지 않았으면 갈 수 있는 길을 모두 본다
        known = {"approval": approval_part.APPROVE, **{k: v[k] for k in ("chosen_skill", "chosen_skill_kind", *effect_parts.PURCHASE_VALUES) if previous and v.get(k) is not None}}
        following = self._next_approval_step(defn, activity['id'], known)
        ahead = [defn.activities[a] for a in engine.reachable_activities(defn, activity['id'], known)]
        steps = [a.get('name') or a['id'] for a in ahead if a['id'] in self._acting_steps(defn)]
        after = ({"kind": "approval", "step": following.get('name') or following['id'],
                  "role_name": self._step_of(defn, inst, following)["role_name"]} if following is not None
                 else {"kind": "steps", "steps": list(dict.fromkeys(steps)),
                       "measures": any(a.get('tool') in ("incident:reobserve", effect_parts.TEST_RUN_TOOL) for a in ahead)})
        # 바로 앞의 승인 답이 반려였다(반려하면 앞 단계로 되돌아가게 그린 흐름) — 되돌아온 사람이 누가 왜 돌려보냈는지 알고 다시 고른다
        last = next((e for e in reversed(events) if e.get('job_id') in ('APPROVAL_ACCEPTED', 'APPROVAL_REJECTED')), None)
        said = (last.get('data') or {}) if last and last['job_id'] == 'APPROVAL_REJECTED' and last.get('todo_id') != turn['id'] else None
        sent_back = said and {"step": next((w.get('activity_name') for w in items if w['id'] == last['todo_id']), None), "by_name": said.get('by_name'),
                              "role": said.get('role'), "role_name": said.get('role_name'), "reason": said.get('reason') or None, "at": last.get('timestamp')}
        return {"todo_id": turn['id'], "nth": len(previous) + 1, "only_option": previous[-1]["option"] if previous else None,
                "previous": previous, "sent_back": sent_back, "after": after}

    def _earlier_approvals(self, inst, activity, items, approvals, events, snap) -> list[dict]:
        """이 승인 단계가 이어받는 앞 승인들(먼저 한 것부터) — 지금 고르는 그 안 목록에서 앞사람이 고른 것만이다.
          * 조치 후보 승인: 판단 기록에 지금 적혀 있는 승인(decisions.approvals). 반려 · 되돌아옴으로 물린 승인은 판단이 이미 이력으로 옮겼다(ask_again).
          * 일반 사람 승인: 같은 안 목록에서 고른 승인. 지난 바퀴의 것은 앞 승인이 아니다 — 그 목록을 낸 단계가 다시 안을 냈거나, 그 뒤에 누가 반려했거나, 같은
            승인 단계를 다시 지난다. 전에는 이것을 가르지 않아, 다시 제안받은 새 안을 「앞에서 승인한 안은 …」이라며 승인할 수 없었다."""
        out = []
        if activity.get('tool') == self.APPROVAL_TOOL:
            decision_id = engine.variables(inst).get('decision_id')
            standing = {x.get('todo') for x in ((self.hooks.get_decision(decision_id) if decision_id else None) or {}).get('approvals') or []}
            names = {w['id']: w.get('activity_name') for w in items}
            for a in approvals:
                if a['todo_id'] not in standing or a['status'] == 'DISCARDED' or a['decision_id'] != decision_id:
                    continue
                p, option = a['payload'], a['payload']['plan']['option']
                out.append({"todo_id": a['todo_id'], "step": names.get(a['todo_id']), "by": p['by'], "by_name": p['by_name'], "role": p['role'],
                            "role_name": p.get('role_name'), "reason": p.get('reason') or None, "at": p.get('consented_at') or a.get('created_at'),
                            "option": option.get('id'), "option_name": option.get('name')})
            return out
        rows = {w['id']: w for w in self._round_rows(inst, items, snap)}
        source, key = approval_part.config_of(activity).get('options'), approval_part.option_key(approval_part.config_of(activity))
        if not source:
            return out
        made_by = (inst.get('variable_sources') or {}).get(source.split('.', 1)[0]) or {}
        producer = next((w for w in items if made_by.get('kind') == 'workitem' and w['id'] == made_by.get('id')), None)      # 지금 목록을 낸 단계 행
        for e in events:
            w, data = rows.get(e.get('todo_id')), e.get('data') or {}
            if w is None or w['status'] != 'DONE' or data.get('options_from') != source or (producer and engine.workitem_order(w) < engine.workitem_order(producer)):
                continue
            if e.get('job_id') == 'APPROVAL_REJECTED':
                out = []
            elif e.get('job_id') == 'APPROVAL_ACCEPTED':
                if any(rows[x['todo_id']]['activity_id'] == w['activity_id'] for x in out):
                    out = []
                option = data.get('option') or {}
                out.append({"todo_id": w['id'], "step": w.get('activity_name'), "by": data.get('by'), "by_name": data.get('by_name'), "role": data.get('role'),
                            "role_name": data.get('role_name'), "reason": data.get('reason') or None, "at": e.get('timestamp'),
                            "option": option.get(key), "option_name": option.get('name') or option.get('title') or option.get(key)})
        return [] if any(rows[x['todo_id']]['activity_id'] == activity['id'] for x in out) else out

    def _closed_step(self, wi: dict) -> str:
        """이미 닫힌 승인 단계를 다시 누른 까닭 한 문장(P1-26 — 시한 · 조치 전 종료로 닫혔는데 「이미 처리된 승인」으로 보여 다른 사람이 처리한
        것처럼 읽혔다)."""
        name = wi.get('activity_name') or wi['activity_id']
        inst = self.repo.get_instance(wi["proc_inst_id"]) or {}
        if inst.get("end_event") == engine.BEFORE_ACTION_END_EVENT:
            outcome = (effect_parts.final_report(engine.variables(inst)) or {}).get("outcome") or "조치 전 종료"
            return f"이 처리 건은 승인하기 전에 「{outcome}」{particle(outcome, '으로')} 끝났습니다"
        if wi["status"] == "CANCELLED" and inst:
            defn = self.definition_for(inst)
            timers = {e['id'] for e in defn.attached_events(wi['activity_id']) if e.get('cancelActivity') is not False}
            if any(w['activity_id'] in timers and w['status'] in ('SUBMITTED', 'DONE')
                   for w in self.repo.list_workitems(proc_inst_id=wi['proc_inst_id'], limit=None)):
                return f"「{name}」의 기한이 지나 흐름이 다음 길로 갔습니다. 이제 승인할 수 없습니다"
        if inst.get("status") and inst.get("status") != "RUNNING":
            return f"처리 건이 이미 끝났습니다(끝난 곳: {self._end_label(inst)})"
        return f"「{name}」{particle(name, '은')} 이미 처리됐습니다. 화면을 새로 고쳐 결과를 보세요"

    def select(self, workitem_id: str, decision_id: str, option_id: str, by: str, role: str, reason: str = "",
               fan_pct: float | None = None, load_pct: float | None = None, now: datetime | None = None,
               review_id: str | None = None, deliver: bool = True) -> dict:
        """Permission and feasibility are judged by the decision (ontology roles: Skill -APPROVED_BY-> Role), then the form
        output {chosen_skill, chosen_skill_kind} is submitted and gw:control decides the path.
        A-05: 바깥 응답을 기다리는 일(승인 현재 조건 검사 — agent, 견적 읽기 — 업무 시스템)은 처리 건 잠금 밖에서 먼저 하고, 잠금 안에서는
        그때 본 처리 건이 그대로인지(카드 작업이 아직 진행 중 · 같은 재작업 세대 · 같은 판단)만 대조해 커밋한다 — 바깥 응답을 기다리는 동안
        같은 처리 건의 워커 결과 저장 · 임대 갱신 · 화면 요청이 줄 서지 않게.
        deliver=False: 승인을 저장하고 바로 돌아온다 — 부르는 쪽(화면의 요청)이 이어서 deliver_approval 을 따로 맡긴다. 그 일(조건을 다시 확인하고 뒤의 시스템
        단계를 차례로 실행)까지 기다리면 승인 단추가 20초 넘게 돌았다. 맡긴 일이 끊겨도 폴링이 대기 중인 승인을 집는다(reconcile_approvals)."""
        now = self._now(now)
        prepared = self._prepare_select(workitem_id, decision_id, option_id, by, role, reason, fan_pct, load_pct, now, review_id)
        return self._commit_select(workitem_id, prepared, now, deliver)

    def _prepare_select(self, workitem_id, decision_id, option_id, by, role, reason, fan_pct, load_pct, now, review_id) -> dict:
        """잠금 없이: 승인자 · 판단 · 카드 확인, 승인 사본, 발주 금액, 승인 현재 조건 검사. 쓰지 않는다."""
        wi = self._open_card(workitem_id)
        inst = self.repo.get_instance(wi["proc_inst_id"])
        defn_now = self.definition_for(inst)
        self._check_deadline(wi,inst,defn_now,now)
        values = engine.variables(inst)
        self._require_new_generation_decision(inst, decision_id)
        if values.get("decision_id") not in (None, decision_id):
            raise ValueError(NOT_THIS_DECISION)
        opt = deepcopy(self.hooks.decision_option(decision_id, option_id))
        if opt is None:
            raise ValueError("고른 조치 후보가 이 판단에 없습니다. 화면을 새로 고쳐 다시 고르세요")
        step = self._step_of(defn_now, inst, defn_now.activities[wi['activity_id']], wi['id'])
        person = self._card_actor(by, role)                              # A-04: 사람 사용자 + 그 역할의 구성원(일반 승인과 같은 규칙)
        by_name = inbox.person_name(self.repo, self.tenant_id, by)       # 메일 · 보고 틀이 쓰는 승인자 이름(없으면 승인 전에 실패)
        # Validation must be pure: this hook returns an approved COPY, never mutates the external book.
        if review_id:
            if self.hooks.approve_review is None:
                raise ValueError('미리 본 값으로 승인하는 기능이 연결되지 않았습니다')
            plan = self.hooks.approve_review(decision_id,option_id,by,role,reason,review_id,self._review_scope(wi,inst),step=step)
        else:
            plan = self.hooks.approve_decision(decision_id, option_id, by, role, reason, step=step)
        opt = plan.get('option') or opt
        commands = _commands_of(opt, fan_pct, load_pct)
        flow_tools = {a.get('tool') for a in defn_now.activities.values()}
        # 승인 전달은 업무 거래를 내지 않는다 — 정비 요청 · 발주 · 설비 명령은 모두 흐름 단계가 낸다. 흐름에 그 동작을 내는 단계가 없는 카드의 동작은
        # 나가지 않고, 승인 화면(card_skips)과 결과 보고(service_parts._run_report)가 그 사실을 말한다(skipped_actions — 새7)
        purchase = None
        if effect_parts.PR_TOOL in flow_tools:
            # C2 (TODO C 실행 3): 승인 경로가 승인한 카드의 발주 금액을 확정해 처리 건 값으로 낸다 — '발주서 확정' 에이전트 task 가 필요 없다
            purchase = effect_parts.purchase_quote(opt, values, self._purchase_quotes(values))
        # 이 승인 뒤에 다음 승인이 남았으면 판단은 승인 대기로 두고 그 사람을 기다린다(마지막 승인에서 승인이 끝난다)
        kind = action_kind(opt)
        known = {**values, 'approval':approval_part.APPROVE, 'chosen_skill':opt.get('id'), 'chosen_skill_kind':kind, 'commands':commands,
                 'approved_by':by, 'approved_role':role, **({k: purchase[k] for k in effect_parts.PURCHASE_VALUES} if purchase else {})}
        following = self._next_approval_step(defn_now, wi['activity_id'], known)
        if following is not None and plan.get('_snapshot'):
            decisions.await_next(plan['_snapshot'], self._step_of(defn_now, inst, following))
        payload = {'plan':plan, 'decision':decision_id, 'option':option_id, 'by':by, 'by_name':by_name, 'role':role,
                   'role_name':self._role_name(role), 'step':step,
                   'reason':reason, 'commands':commands, 'asset':values.get('asset'), 'incident':values.get('incident'),
                   'purchase':purchase,
                   # 2026-10-26 수업 한 바퀴(final5): 승인 검사는 통과했는데 바로 뒤 전달이 같은 예측 나이 검사를 지금 시각으로 다시 해 30분을 넘겨
                   # 냉각 명령이 멈췄다 — 예측 나이는 사람이 동의한 시각으로 잰다(입력 · 인터록 · 규칙은 전달 때 다시 본다)
                   'consented_at':engine.now_iso(now)}
        self.hooks.validate_approval(payload)
        return {'generation': int(inst.get('rework_generation') or 0), 'decision': decision_id, 'opt': opt, 'plan': plan, 'kind': kind,
                'commands': commands, 'payload': payload, 'purchase': purchase, 'person': person, 'by_name': by_name,
                'by': by, 'role': role, 'reason': reason}

    @workitem_transition
    def _commit_select(self, workitem_id: str, p: dict, now, deliver: bool = True) -> dict:
        """잠금 안에서: 준비 때 본 처리 건이 그대로인지 대조하고, 승인 값 · 승인 전달 행 · 카드 제출을 한 번에 쓴다."""
        wi = self._open_card(workitem_id)                 # 그 사이 다른 사람이 승인 · 거절했으면 「이미 처리된 승인」
        inst = self.repo.get_instance(wi["proc_inst_id"])
        if int(inst.get('rework_generation') or 0) != p['generation'] or engine.variables(inst).get('decision_id') not in (None, p['decision']):
            raise ValueError('승인을 확인하는 사이 판단이 바뀌었습니다. 화면을 새로 고친 뒤 새 판단을 보고 승인하세요')
        defn = self.definition_for(inst)
        self._check_deadline(wi,inst,defn,now)
        opt, plan, commands, payload, purchase = p['opt'], p['plan'], p['commands'], p['payload'], p['purchase']
        person, by_name, by, role, reason, decision_id = p['person'], p['by_name'], p['by'], p['role'], p['reason'], p['decision']
        kind = p['kind']
        approved = {"commands": commands, "chosen_option": dict(deepcopy(opt), kind=kind), "approved_by": by,
                    "approved_by_name": by_name, "approved_role": role, "approved_role_name": payload['role_name']}
        if purchase:
            approved.update({k: purchase[k] for k in effect_parts.PURCHASE_VALUES})
        engine.set_variables(defn, inst, approved)
        if role and role not in (inst.get("participants") or []):      # a higher role may take the operator's task: they took part too
            inst.setdefault("participants", []).append(role)
        if person and person not in inst.setdefault("participants", []):                # U5: 승인한 사람도 참여자 — 종결 알림을 받는다
            inst["participants"].append(person)
        self.repo.update_instance(inst)
        approval = {'todo_id':wi['id'], 'proc_inst_id':wi['proc_inst_id'], 'tenant_id':self.tenant_id,
                    'decision_id':decision_id, 'payload':payload, 'status':'PENDING', 'attempts':0,
                    'results':[], 'error':None, 'history':[{'status':'PENDING', 't':engine.now_iso(now), 'by':by, 'role':role}]}
        self.repo.insert_approval(approval)
        output = {'chosen_skill':opt.get('id'), 'chosen_skill_kind':kind}
        if self._card_step_rejects(defn, wi):          # 거절 값을 내는 승인 단계: 승인도 같은 값으로 낸다(분기 조건 approval == '승인')
            output.update(approval=approval_part.APPROVE, approval_reason=(reason or '').strip())
        form = pinned_form(defn.raw, self._tool_of(wi))
        if form is not None:
            validate_output(form, output)
        engine.submit(defn, inst, wi, output, now=now)
        wi['consumer'] = 'approval:waiting'
        wi['log'] = (wi.get('log') or '') + f'승인 받음({by_name}); '
        self.repo.update_workitem(wi)
        # This deadline measures the person's response, not external delivery time.
        attached = {e['id'] for e in defn.attached_events(wi['activity_id'])}
        for timer in self.repo.list_workitems(proc_inst_id=wi['proc_inst_id'], limit=None):
            if timer['activity_id'] in attached and timer['status']=='IN_PROGRESS':
                timer.update(status='CANCELLED', end_date=engine.now_iso(now), log='승인을 받아 기한을 더 재지 않음')
                self.repo.update_workitem(timer)
        inst['current_activity_ids'] = [a for a in inst.get('current_activity_ids', []) if a not in attached]
        self.repo.update_instance(inst)
        self.repo.record_events([{'job_id':'APPROVAL_ACCEPTED', 'todo_id':wi['id'], 'proc_inst_id':wi['proc_inst_id'],
            'crew_type':'human', 'event_type':'task_working', 'data':{'name':'승인 접수', 'decision':decision_id, 'by':by, 'by_name':by_name, 'role':role,
                                                                      'role_name':payload['role_name'], 'reason':reason or None, 'option_id':opt.get('id'),
                                                                      'option_name':opt.get('name')}}])
        if deliver:
            self._after_commit(self.deliver_approval, wi['id'], now)
        return {'instance':inst, 'workitem':wi, 'accepted':True, 'approval_status':'PENDING',
                'plan':{k:v for k,v in plan.items() if k!='_snapshot'}, 'enterprise_results':[], 'purchase':purchase}

    # ---------------------------------------------------------------- 조치 카드 승인의 거절 (실라버스 92 · 101 · 102 · 104행)
    @staticmethod
    def _card_step_rejects(defn, wi) -> bool:
        """이 승인 단계가 거절 값(approval)을 내는가 — 기준 흐름 2.4 부터와 그 부품으로 가져온 흐름의 조치 카드 승인은 모두 낸다. 그 전에 등록한
        판본(기준 흐름 2.3 까지 · 거절 값 없는 승인 부품으로 가져온 흐름)은 내지 않고, 그 판본으로 열린 처리 건은 그 판본대로 끝난다."""
        return approval_part.OUTPUTS[0] in ((defn.activities.get(wi['activity_id']) or {}).get('outputData') or [])

    @workitem_transition
    def reject_card(self, workitem_id: str, decision_id: str, by: str, role: str, reason: str, now: datetime | None = None) -> dict:
        """담당자가 조치 카드를 승인하지 않고 거절한다. 설비 · 업무 효과는 하나도 내지 않는다: 승인 값(approved_* · commands · chosen_option)을
        비우고 폼 결과 {approval: '반려', approval_reason} 만 제출해 흐름이 반려 가지(결과 보고: 반려 → 사건 '운전원 거부')로 간다.
        거절할 수 있는 사람 = 그 판단의 안을 하나라도 승인할 수 있는 역할(판단의 역할 등급)의 구성원. 판단 원문은 커밋 뒤 REJECTED 로 남긴다."""
        now = self._now(now)
        wi = self.repo.get_workitem(workitem_id)
        if not wi or self._tool_of(wi) != self.APPROVAL_TOOL:
            raise KeyError(workitem_id)
        if wi['status'] != 'IN_PROGRESS':
            raise ValueError(self._closed_step(wi))
        inst = self.repo.get_instance(wi['proc_inst_id'])
        defn = self.definition_for(inst)
        self._check_deadline(wi, inst, defn, now)
        if not self._card_step_rejects(defn, wi):
            raise ValueError("이 처리 건은 반려하는 길이 없던 때의 흐름 판본으로 열려 반려할 수 없습니다. 새로 열리는 처리 건부터 반려할 수 있습니다")
        reason = (reason or '').strip()
        if not reason:
            raise ValueError('반려 사유를 적으세요. 결과 보고와 진행 상황에 남습니다')
        values = engine.variables(inst)
        self._require_new_generation_decision(inst, decision_id)
        if values.get('decision_id') != decision_id:
            raise ValueError(NOT_THIS_DECISION)
        person = self._card_actor(by, role)
        by_name = inbox.person_name(self.repo, self.tenant_id, by)
        step = self._step_of(defn, inst, defn.activities[wi['activity_id']], wi['id'])
        role_name = self._role_name(role)
        self.hooks.check_rejection(decision_id, role, step=step)
        engine.clear_variables(inst, ('commands', 'chosen_option', 'chosen_skill', 'chosen_skill_kind', *approval_part.SERVER_VALUES,
                                      *effect_parts.PURCHASE_VALUES))          # 앞사람의 승인이나 앞 판단의 승인이 남아 실행되지 않게 지운다
        participants = inst.setdefault('participants', [])
        for who in (role, person):
            if who and who not in participants:
                participants.append(who)
        self.repo.update_instance(inst)
        self.repo.record_events([{'job_id': 'APPROVAL_REJECTED', 'todo_id': wi['id'], 'proc_inst_id': wi['proc_inst_id'], 'crew_type': 'human',
                                  'event_type': 'task_working',
                                  'data': {'name': '반려 접수', 'decision': decision_id, 'by': by_name, 'by_name': by_name, 'user_id': person, 'role': role,
                                           'role_name': role_name, 'reason': reason}}])
        self._after_commit(self.hooks.audit, values.get('asset', '-'), by, 'APPROVAL_REJECTED',
                           {'instance': inst['proc_inst_id'], 'task': wi['activity_id'], 'decision': decision_id, 'role': role, 'reason': reason},
                           incident=values.get('incident'))
        self._after_commit(self.hooks.reject_decision, decision_id, by, reason, role=role, step=step)
        out = self.submit(wi['id'], {'approval': approval_part.REJECT, 'approval_reason': reason}, by=by, now=now)
        return dict(out, approval=approval_part.REJECT, rejected=True)

    # ---------------------------------------------------------------- 캡스톤 G1: 일반 사람 승인 (formHandler:approve, 안 고르기)
    @workitem_transition
    def approve(self, workitem_id: str, decision: str, option, by: str, role: str, reason: str = "",
                now: datetime | None = None) -> dict:
        """에이전트가 낸 안 중 하나를 승인하거나 반려한다(approval_part). 승인자는 포털의 "나"(user:*)이고 이 단계 담당 역할의 구성원이어야
        한다(inbox.check_actor, 아니면 PermissionError → 403). 승인하면 서버가 approved_by · approved_role · approved_option(고른 안 사본)을
        넣고, 반려하면 그 값을 비운다. 그 뒤 폼 결과 {approval, approval_reason} 를 제출해 흐름이 분기로 간다."""
        now = self._now(now)
        wi = self.repo.get_workitem(workitem_id)
        if not wi or self._tool_of(wi) != approval_part.TOOL:
            raise KeyError(workitem_id)
        if wi["status"] != "IN_PROGRESS":
            raise ValueError(self._closed_step(wi))
        if decision not in (approval_part.APPROVE, approval_part.REJECT):
            raise ValueError(f"승인 결정은 '{approval_part.APPROVE}' 또는 '{approval_part.REJECT}'입니다 (받은 값: {decision!r})")
        inst = self.repo.get_instance(wi["proc_inst_id"])
        defn = self.definition_for(inst)
        self._check_deadline(wi, inst, defn, now)
        activity = defn.activities[wi["activity_id"]]
        person = self._approval_actor(defn, inst, activity, by, role)
        reason = (reason or "").strip()
        cfg, key = approval_part.config_of(activity), approval_part.option_key(approval_part.config_of(activity))
        by_name, role_name = inbox.person_name(self.repo, self.tenant_id, by), self._role_name(role)
        if decision == approval_part.APPROVE:
            chosen = approval_part.choose(engine.variables(inst), cfg, option)
            items = self.repo.list_workitems(proc_inst_id=wi["proc_inst_id"], limit=None)
            snap = self.hooks.incident_snapshot(engine.variables(inst)["incident"]) if engine.variables(inst).get("incident") else None
            earlier = self._earlier_approvals(inst, activity, items, [], self.repo.list_events(proc_inst_id=wi["proc_inst_id"], limit=EVENTS_WINDOW), snap)
            if earlier and str(earlier[-1]["option"]) != str(chosen.get(key)):
                raise ValueError(f"앞에서 승인한 안은 「{earlier[-1]['option_name']}」입니다. 이 단계에서는 그 안을 승인하거나 반려합니다")
            # 승인 값의 출처 = 이 승인 단계(다시 수행이 「이 단계가 만든 값」으로 다룬다 — rework.server_consent). 승인 단계를 다시 하면 지워지고,
            # 그 뒤 단계만 다시 하면 그대로 남는다
            engine.set_variables(defn, inst, {"approved_by": by, "approved_by_name": by_name, "approved_role": role, "approved_role_name": role_name,
                                              "approved_option": chosen},
                                 source={'kind': 'workitem', 'id': wi['id'], 'activity': wi['activity_id'], 'version': wi.get('version')})
        else:
            if not reason:
                raise ValueError("반려 사유를 적으세요. 결과 보고와 진행 상황에 남습니다")
            chosen = None
            engine.clear_variables(inst, approval_part.SERVER_VALUES)      # 앞사람의 승인이나 앞 판단의 승인이 남아 실행되지 않게 지운다
        participants = inst.setdefault("participants", [])
        for who in (role, person):
            if who and who not in participants:
                participants.append(who)
        self.repo.update_instance(inst)
        job = "APPROVAL_ACCEPTED" if decision == approval_part.APPROVE else "APPROVAL_REJECTED"
        self.repo.record_events([{"job_id": job, "todo_id": wi["id"], "proc_inst_id": wi["proc_inst_id"], "crew_type": "human",
                                  "event_type": "task_working",
                                  "data": {"name": "승인 접수" if chosen is not None else "반려 접수", "by": by, "by_name": by_name, "role": role,
                                           "role_name": role_name, "option": chosen, "options_from": cfg.get("options"), "reason": reason}}])
        values = engine.variables(inst)
        self._after_commit(self.hooks.audit, values.get("asset", "-"), by, job,
                           {"instance": inst["proc_inst_id"], "task": wi["activity_id"], "role": role,
                            "option": (chosen or {}).get(key), "reason": reason},
                           incident=values.get("incident"))
        out = self.submit(wi["id"], {"approval": decision, "approval_reason": reason}, by=by, now=now)
        return dict(out, approval=decision, approved_option=chosen)

    def person(self, by) -> str:
        """등록된 사람 사용자(포털의 「나」) — 역할을 묻지 않는 쓰기(닫기 · 실행 취소 · 다시 평가 · 배포 · 되돌리기)의 요청자(P1-15). 확인 한 곳은
        inbox.require_person(아니면 PermissionError → 403). 처리 기록 · 배포 이력에 이 id 가 남는다."""
        return inbox.require_person(self.repo, self.tenant_id, by)['id']

    def _card_actor(self, by: str, role: str) -> str:
        """조치 카드 승인 · 거절 · 작업지시 재시도의 요청자: 사람 사용자이고 고른 역할의 구성원(inbox.check_actor — 사람 확인 한 곳). 역할 등급은
        판단의 승인 역할이 따로 본다."""
        return inbox.check_actor(self.repo, self.tenant_id, by, role)

    def _approval_actor(self, defn, inst: dict, activity: dict, by: str, role: str) -> str:
        """일반 승인의 승인자: 포털의 "나"(사람 사용자)이고, 이 단계 담당(처리 건의 역할 바인딩)과 맞아야 한다. 판단 엔진 카드처럼 역할 등급
        (Skill -APPROVED_BY-> Role)이 없으므로 담당 역할 그 자체만 받는다. 아니면 PermissionError(사유)."""
        person = inbox.check_actor(self.repo, self.tenant_id, by, role)        # 사람 사용자 + 그 역할의 구성원(사람 확인 한 곳)
        endpoint = (engine.instance_binding(defn, inst, activity.get("role")) or {}).get("endpoint") or ""
        if endpoint.startswith(inbox.ROLE):
            if role != endpoint:
                names = {r["id"]: r.get("username") or r["id"] for r in inbox.role_users(self.repo, self.tenant_id)}
                raise PermissionError(f"이 승인은 {names.get(endpoint, endpoint)} 역할이 합니다(고른 역할: {names.get(role, role) or '없음'})")
        elif endpoint.startswith(inbox.PERSON):
            if by != endpoint:
                raise PermissionError("이 승인은 다른 사람에게 배정된 일입니다")
        else:
            raise PermissionError(f"「{activity.get('name') or activity['id']}」 단계를 맡은 역할이 사람 역할이 아닙니다. 흐름에서 담당 역할을 다시 정하세요")
        return person

    def _purchase_quotes(self, values: dict) -> list[dict]:
        part, _ = effect_parts.purchase_inputs(values)
        if not part:
            return []
        if self.hooks.enterprise_read is None:
            raise ValueError('구매 · 재고 관리의 견적을 읽는 기능이 연결되지 않아 발주 금액을 정할 수 없습니다')
        try:
            read = self.hooks.enterprise_read('part_quotes', {'part': part})
        except (ServiceRefused, OSError) as e:
            if isinstance(e, ServiceRefused) and not e.unreachable:
                raise
            # P11 (audit2): 닿지 않음 · 시간 초과 — 사유 없는 500 대신 원천 연결 사유(라우트가 503 으로)
            raise SourceUnavailable(f'구매 · 재고 관리에서 견적을 읽지 못해 발주 금액을 정할 수 없습니다. 잠시 뒤 다시 승인하세요({str(e)[:160]})') from e
        return list((read or {}).get('records') or [])

    # ---------------------------------------------------------------- a person closes an agent task that cannot continue (A082)
    HUMAN_CLOSE_END_EVENT = engine.HUMAN_CLOSE_END_EVENT

    @workitem_transition
    def cancel_agent_task(self, workitem_id: str, by: str, reason: str, now: datetime | None = None) -> dict:
        """A097 (process-gpt-vue3 FormWorkItem: a person cancels a running agent task → draft_status CANCELLED): the worker
        sees the mark on its next check (runner._cancelled), stops the CLI, releases its claim and records task_cancelled.
        The row then waits for the person — close it (A082) or let a rework/re-judgment start a new generation."""
        wi = self.repo.get_workitem(workitem_id)
        if not wi:
            raise KeyError(workitem_id)
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError('실행을 취소하는 까닭을 적으세요. 진행 상황에 남습니다')
        person = self.person(by)
        if not wi.get('agent_mode') or not wi.get('agent_orch'):
            raise PermissionError('AI 에이전트 단계만 실행을 취소할 수 있습니다')
        if not (wi['status'] == 'IN_PROGRESS' and wi.get('draft_status') == 'STARTED' and wi.get('consumer')):
            raise ValueError('이 단계는 지금 실행 중이 아니라 취소할 것이 없습니다')
        now = self._now(now)
        wi.update(draft_status='CANCELLED', log=(wi.get('log') or '') + f'[Cancel requested by {person}] {reason.strip()[:300]}; ')
        self.repo.update_workitem(wi)
        self.repo.record_events([{'job_id': 'TASK_CANCEL_REQUESTED', 'todo_id': wi['id'], 'proc_inst_id': wi['proc_inst_id'], 'crew_type': 'human',
                                  'event_type': 'task_cancelled', 'timestamp': engine.now_iso(now),
                                  'data': {'name': '실행 취소 요청', 'goal': f'{person}: {reason.strip()[:300]}', 'by': person,
                                           'consumer': wi.get('consumer')}}])
        return dict(workitem=wi['id'], status=wi['status'], draft_status='CANCELLED', consumer=wi.get('consumer'))

    @staticmethod
    def stuck(wi: dict) -> str | None:
        """멈춘 단계의 종류(H-10 — 실패 · 거절 · 보류로 끝난 일이 「진행 중」으로 끝없이 남지 않게, 사람이 할 일을 고르는 기준 하나):
        'deferred'(AI 가 판단을 보류 — 다시 평가 · 닫기), 'failed'(AI 실행 실패 · 수업 밖 거절 · 임대 세 번 끝 — 다시 수행 · 닫기),
        'cancelled'(사람이 실행 취소 — 다시 수행 · 닫기), 'pending'(재시도 · 교정 한도를 넘었거나 다음 단계 조건이 안 맞음 — 다시 수행 · 닫기).
        진행 중 · 기다리는 중이면 None. 처리 건은 RUNNING 그대로다 — 자동으로 닫지 않는다(실패를 감추지 않는다)."""
        if wi.get('status') == 'PENDING':
            return 'deferred' if isinstance(wi.get('draft'), dict) and wi['draft'].get('_deferral') else 'pending'
        if wi.get('status') == 'IN_PROGRESS' and wi.get('draft_status') == 'FAILED':
            return 'failed'
        if wi.get('status') == 'IN_PROGRESS' and wi.get('draft_status') == 'CANCELLED':
            return 'cancelled'
        return None

    @staticmethod
    def asking(wi: dict) -> bool:
        """AI 단계가 사람에게 되묻고 답을 기다리는가(워커가 점유를 놓고 기다린다 — runner._pause). 멈춘 단계(stuck)가 아니다 — 사람이 답하면
        이어진다(human_response). 다만 답하지 않으려는 사람은 사유와 함께 닫을 수 있다(close_agent_task)."""
        return wi.get('status') == 'IN_PROGRESS' and wi.get('draft_status') == 'HUMAN_ASKED'

    @workitem_transition
    def close_agent_task(self, workitem_id: str, by: str, reason: str, now: datetime | None = None) -> dict:
        """A082 · H-10: 멈춘 에이전트 · 시스템 단계(stuck — 실행 실패 · 실행 취소 · 보류 · 한도 넘은 재시도)와, 사람에게 되묻고 답을 기다리는 AI
        단계(asking)를 사람이 사유와 함께 닫는다(제품의 task cancel). 되물음은 답하기(→ 워커가 이어서 AI 를 부름) 말고는 끝낼 길이 없어, 답하지
        않으려는 사람이 그 질문 · 처리 건을 영영 닫지 못했고 그 에이전트를 지우면 열린 되물음이 기본 담당에게 넘어가 남았다(2026-11-24). 닫은
        단계는 취소(CANCELLED)라 워커가 집지 않고 답 넣기도 받지 않는다. 사람 단계와 살아 있는 단계(실행 중 · 처리 대기)는 닫지 않는다. 다른 열린 일이 없으면 처리 건은 기술 끝 'closed-by-human'(사람이 닫음)으로
        끝난다 — 업무 끝 이벤트를 지어내지 않는다. 사건이 열려 있어도 닫을 수 있다: 처리 건이 끝나면 사건도 책임자 확인으로 닫힌다
        (_settle_incident — 전에는 사건이 진행 중이면 거절해, 수업 밖 AI 단계처럼 다시 해도 같은 결과인 실패가 영영 남았다)."""
        wi = self.repo.get_workitem(workitem_id)
        if not wi:
            raise KeyError(workitem_id)
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError('닫는 까닭을 적으세요. 진행 상황과 사건 이력에 남습니다')
        person = self.person(by)
        defn = self.definition_for_workitem(wi)
        service = (defn.activities.get(wi['activity_id']) or {}).get('type') == 'serviceTask'
        if not service and (not wi.get('agent_mode') or not wi.get('agent_orch')):
            raise PermissionError('멈춘 AI 에이전트 · 시스템 단계만 닫을 수 있습니다. 사람 단계는 제출해 끝내세요')
        kind = self.stuck(wi) or ('asking' if not service and self.asking(wi) else None)
        if kind is None or (service and kind != 'pending'):
            raise ValueError('아직 진행 중인 단계라 닫을 수 없습니다. ' + ('시스템 단계는 멈춘 뒤에만 닫습니다' if service else '멈췄거나 사람의 답을 기다리는 단계만 닫습니다'))
        inst = self.repo.get_instance(wi['proc_inst_id'])
        if not inst or inst.get('status') != 'RUNNING':
            raise ValueError('처리 건이 이미 끝나 닫을 단계가 없습니다')
        if kind == 'asking':
            # 되물음은 답할 수 있는 사람이 닫는다 — 답하기(human_response)와 같은 한 곳(inbox.question_people)
            inbox.require_task_actor(self.repo, self.tenant_id, inst, wi, person, question=True)
        now = self._now(now)
        previous = dict(status=wi['status'], draft_status=wi.get('draft_status'), retry=wi.get('retry'), kind=kind)
        wi.update(status='CANCELLED', draft_status='CANCELLED', consumer=None, end_date=engine.now_iso(now),
                  log=(wi.get('log') or '') + f'{engine.CLOSED_MARK}{person}] {reason.strip()[:300]}; ')
        self.repo.update_workitem(wi)
        # event_type is the product's enum (no 'task_closed'); the person's close is a task_cancelled with job_id TASK_CLOSED
        self.repo.record_events([{'job_id': 'TASK_CLOSED', 'todo_id': wi['id'], 'proc_inst_id': wi['proc_inst_id'], 'crew_type': 'human',
                                  'event_type': 'task_cancelled',
                                  'data': {'name': '시스템 단계 닫음' if service else '답하지 않고 닫음' if kind == 'asking' else 'AI 단계 닫음',
                                           'by': person, 'reason': reason.strip()[:1000],
                                           'previous': previous}}])
        rows = self.repo.list_workitems(proc_inst_id=wi['proc_inst_id'], limit=None)
        clocks = {e['id'] for e in defn.attached_events(wi['activity_id'])}
        for r in rows:                       # 이 단계에 붙은 시계도 함께 끝난다(끝낸 단계의 시계처럼) — 남겨 두면 할 일이 없는데 시계가 울릴 때까지 진행 중이고, 닫은 단계가 늦는다고 알린다
            if r['activity_id'] in clocks and r['status'] not in engine.TERMINAL_STATUSES:
                r.update(status='CANCELLED', end_date=engine.now_iso(now), log=(r.get('log') or '') + '취소: 붙은 단계를 담당자가 닫음; ')
                self.repo.update_workitem(r)
        # 엔진과 같은 기준(engine._advance 의 live): 닿은 단계만 열린 일이다. 엔진은 단계마다 TODO 행을 미리 만들어 두므로(아직 닿지 않은
        # 단계) TODO 를 열린 일로 세면 단계가 여럿인 흐름은 닫아도 끝나지 않는다. 흐름은 이미 닿았고 예정 시각만 기다리는 TODO 행
        # (dependency_schedule.waiting)은 열린 일이다.
        others = [r for r in rows if r['id'] != wi['id']]
        live = [r for r in others if r['status'] in engine.LIVE_STATUSES and r['activity_id'] not in defn.events]
        ended = not live and not dependency_schedule.waiting(inst, others)
        if ended:
            # 본 흐름은 끝까지 갔는데 곁가지(점선 시계의 알림 길)만 멈춰 닫은 것이면, 처리 건은 본 흐름이 닿은 끝에서 그 결과로 끝난다
            end = (engine.where_ended(defn, inst, rows) if wi['activity_id'] in engine.side_path(defn) else None) or engine.HUMAN_CLOSE_END_EVENT
            closed = end == engine.HUMAN_CLOSE_END_EVENT
            if closed:
                self._report_closed(defn, inst, rows, now, wi)
            for r in engine.finish(defn, inst, others, end, now, reason='담당자가 처리 건을 닫음' if closed else None):   # 누가 닫았는지는 닫은 행의 [Closed by] · 감사 기록
                self.repo.update_workitem(r)
            self.repo.update_instance(inst)
            self._after_commit(self._settle_incident, inst['proc_inst_id'])
        self._after_commit(self.hooks.audit, engine.variables(inst).get('asset', '-'), person, 'SYSTEM_TASK_CLOSED' if service else 'AGENT_TASK_CLOSED',
                           {'workitem': wi['id'], 'instance': wi['proc_inst_id'], 'reason': reason.strip()[:300], 'instance_ended': ended})
        self._after_commit(self._project, inst)
        return {'workitem': wi['id'], 'status': wi['status'], 'instance': wi['proc_inst_id'],
                'instance_status': inst['status'], 'instance_ended': ended, 'end_event': inst.get('end_event')}

    def _report_closed(self, defn, inst: dict, rows: list[dict], now, wi: dict | None = None) -> None:
        """사람이 본 흐름의 단계를 닫아 처리 건이 끝났다 — 일이 어떻게 됐는지를 말한 보고가 앞서 없었으면, 무엇을 왜 닫았는지가 결과다. 닫은 그 자리에서 끝나기도 하고
        (close_agent_task — wi 가 방금 닫은 단계), 곁가지의 알림이나 나란히 가던 길이 뒤따라 끝나면서 끝나기도 한다(process_workitem · _fire_timeout)."""
        closed = engine.closed_by_person(defn, rows, engine.side_path(defn)) or ([wi] if wi else [])
        if not closed or effect_parts.settled(engine.variables(inst)):
            return
        wi = closed[-1]
        said = next(e['data'] for e in reversed(self.repo.list_events(todo_id=wi['id'], limit=None)) if e.get('job_id') == 'TASK_CLOSED')      # 닫을 때 그 기록(engine.CLOSED_MARK)과 함께 남긴다
        engine.set_variables(defn, inst, {'result_report': self._closed_report(inst, wi, rows, (said.get('previous') or {}).get('kind'), said['by'], said['reason'], now)},
                             source={'kind': 'runtime', 'by': 'process', 'reason': '사람이 멈춘 단계를 닫아 처리 건이 끝남'})

    #: 승인한 일을 바깥에 낸 단계 — 하나라도 끝났으면 「아무것도 실행하지 않았다」고 하지 않는다
    ACTING_TOOLS = ('enterprise:WO_CREATE', effect_parts.MCP_TOOL, effect_parts.PR_TOOL, effect_parts.RESTORE_TOOL, effect_parts.GR_TOOL)

    def _closed_report(self, inst: dict, wi: dict, rows: list[dict], kind: str, person: str, reason: str, now) -> dict:
        """사람이 멈춘 단계를 닫아 처리 건이 끝났다 — 이 처리 건의 결과. 무엇이 왜 멈췄는지 · 누가 무슨 사유로 닫았는지 · 승인한 조치가 나갔는지를 말한다. 전에는
        결과를 남기지 않아, 도중에 나간 「승인 지연」 알림이 결과 자리에 남고 적은 사유는 어디에도 보이지 않았다."""
        v, name = engine.variables(inst), wi.get('activity_name') or wi['activity_id']
        snap = (self.hooks.incident_snapshot(v['incident']) if v.get('incident') else None) or {}
        unsent = self._tool_of(wi) == 'incident:command' and not snap.get('cmdId')
        acted = bool(snap.get('cmdId')) or any(w['status'] == 'DONE' and self._tool_of(w) in self.ACTING_TOOLS and not effect_parts.is_read_check(self._activity_of(w))
                                               for w in rows)
        summary = [f"「{name}」에서 묻는 것에 답하지 않고 담당자가 닫았습니다" if kind == 'asking' else f"「{name}」 단계가 멈춰 담당자가 닫았습니다"]
        if self._unconfirmed_effect(wi):
            summary.append('앞서 보낸 요청이 바깥 시스템에서 처리됐는지는 확인되지 않았습니다')
        elif v.get('approved_by') and not acted:
            summary.append('승인한 조치는 실행되지 않았습니다')
        why = stuck_because(self.repo.list_events(todo_id=wi['id'], limit=None)) if kind != 'asking' else None
        return {'outcome': '명령을 보내지 않고 닫음' if unsent else engine.TECHNICAL_ENDS[engine.HUMAN_CLOSE_END_EVENT], 'level': 'info', 'verdict': 'info',
                'title': f"{v.get('asset') or inst.get('proc_inst_name') or '처리 건'} 처리 결과", 'summary': '. '.join(summary),
                'by': person, 'at': engine.now_iso(now), 'values': [*([{'name': '멈춘 까닭', 'value': why}] if why else []), {'name': '닫은 사유', 'value': reason[:1000]}],
                'facts': {k: v.get(k) for k in ('asset', 'pattern', 'decision_id') if v.get(k) is not None}, 'refs': {},
                'incident_closed': False, 'end_event': engine.HUMAN_CLOSE_END_EVENT}

    def reassess(self, workitem_id: str, *, deferral_id: str, request_id: str, by: str, reason: str) -> dict:
        """AI 가 보류한 판단을 사람이 새 근거로 다시 평가하게 한다(task_deferral.reassess) — 요청자는 포털의 "나"(P1-15)."""
        wi = self.repo.get_workitem(workitem_id)
        if not wi or wi.get('tenant_id') != self.tenant_id:
            raise KeyError(workitem_id)
        person = self.person(by)
        from . import task_deferral
        return task_deferral.reassess(self.repo, self.tenant_id, workitem_id, deferral_id=deferral_id, request_id=request_id,
                                      by=person, reason=reason)

    # ---------------------------------------------------------------- HITL: the agent asked a person (human_asked → human_response)
    @workitem_transition
    def human_response(self, workitem_id: str, job_id: str, answer: str, by: str) -> dict:
        """A person answers the worker's question: the answer is an event the worker reads, and the row goes back to the
        worker's queue as FB_REQUESTED (fetch_pending_task picks it up and resumes the session)."""
        wi = self.repo.get_workitem(workitem_id)
        if not wi:
            raise KeyError(workitem_id)
        self.definition_for_workitem(wi)
        if wi.get('status') != 'IN_PROGRESS' or wi.get('draft_status') != 'HUMAN_ASKED':
            raise ValueError('이 작업은 사람의 답변을 기다리는 상태가 아닙니다')
        pending=(wi.get('draft') or {}).get('_human_request') if isinstance(wi.get('draft'),dict) else None
        if isinstance(pending,dict) and pending.get('job_id')!=job_id:
            raise ValueError('현재 대기 중인 질문과 일치하지 않습니다')
        events = self.repo.list_events(todo_id=wi['id'])
        if not any(e.get('job_id') == job_id and e.get('event_type') == 'human_asked' for e in events):
            raise ValueError('이 작업의 질문을 찾을 수 없습니다')
        if any(e.get('job_id') == job_id and e.get('event_type') == 'human_response' for e in events):
            raise ValueError('이미 답변한 질문입니다')
        if not answer.strip():
            raise ValueError('답변을 입력하세요')
        self.repo.record_events([{"job_id": job_id, "todo_id": wi["id"], "proc_inst_id": wi["proc_inst_id"], "crew_type": "human",
                                  "event_type": "human_response", "status": "APPROVED", "data": {"answer": answer, "by": by}}])
        wi["feedback"] = {"human_answer": answer, "by": by, "job_id": job_id}
        wi["draft_status"], wi["consumer"] = "FB_REQUESTED", None
        self.repo.update_workitem(wi)
        return wi

    # ---------------------------------------------------------------- timers
    def fire_timeouts(self, now: datetime | None = None) -> list[dict]:
        """Boundary timer work items past their due_date fire: the attached human task is cancelled and the flow escalates."""
        now = self._now(now)
        fired = []
        for wi in self.repo.due_timers(self.tenant_id,now):
            # A failed transition remains due; it must not starve other instances' timers or be reported as having fired.
            if self._isolated(wi['proc_inst_id'], 'timer', self._fire_timeout, wi, now):
                fired.append(self.repo.get_workitem(wi['id']))
        return fired

    @workitem_transition
    def _fire_timeout(self,wi,now):
        wi=self.repo.get_workitem(wi['id'])
        inst=self.repo.get_instance(wi['proc_inst_id'])
        if (wi['status']!='IN_PROGRESS' or inst['status']!='RUNNING'
                or not wi.get('due_date') or parse_iso(wi['due_date'])>now):return False
        defn=self.definition_for_workitem(wi)
        if (defn.events.get(wi['activity_id']) or {}).get('eventDefinition')!='timer':return False
        rows=self.repo.list_workitems(proc_inst_id=wi['proc_inst_id'],limit=None)
        # C2: 발화한 타이머 행은 목록의 사본이 아니라 이 행 자신이어야 한다 — 사본이 IN_PROGRESS 로 남으면 타이머가 바로 끝 이벤트로
        # 가는 흐름(납기 초과 → 지연 통보)이 '아직 진행 중인 행'을 보고 끝나지 않았다(process_workitem 과 같은 교체)
        rows=[r if r['id']!=wi['id'] else wi for r in rows]
        adv=engine.fire_event(defn,inst,wi,rows,now=now,time_scale=self.time_scale)
        recheck=self._recheck_round(inst,rows+[w for w in adv.created if w not in rows],defn) if adv.reached else None
        if recheck is not None:engine.clear_variables(inst,self.ROUND_VALUES)      # 납기 초과 → 다른 공급사로 다시 판단처럼 시한이 새 판단으로 간다
        if adv.ended==engine.HUMAN_CLOSE_END_EVENT:self._report_closed(defn,inst,rows,now)
        inbox.apply_advance(self,inst,adv)
        for row in adv.updated:self.repo.update_workitem(row)
        self.repo.insert_workitems(adv.created)
        self.repo.update_instance(inst)
        # A-08: 모든 경계 타이머(승인 지연 알림 · 카드 선택 시한 · 납기 초과 …)의 감사 이름 — 어느 타이머인지는 event 가 말한다
        self._after_commit(self.hooks.audit,engine.variables(inst).get('asset','-'),'process','TIMER_FIRED',
                           {'instance':inst['proc_inst_id'],'event':wi['activity_id'],'event_name':wi.get('activity_name'),
                            'cancels_task':(defn.events.get(wi['activity_id']) or {}).get('cancelActivity') is not False,
                            'next':[w['activity_id'] for w in adv.reached]},
                           incident=engine.variables(inst).get('incident'))
        self._after_commit(self._project,inst)
        if recheck is not None:
            self._after_commit(self._reopen_for_recheck, inst['proc_inst_id'], recheck['id'], 'process', recheck_reason(wi, recheck))
        self._follow_reached(defn, inst, adv, now)       # 타이머 가지가 시스템 단계(승인 지연 알림 · 지연 결과 보고)에 닿으면 바로 실행한다
        return True

    def reconcile_services(self,now=None):
        """Scan the service queue by key, including rows held before a restart.

        Includes a crash after claim but before the service transaction commits.
        Only idempotent Incident/CMMS handlers are included. The owning instance
        lock and fresh row recheck prevent a live competing handler from replaying
        a completed task. Still-waiting early pages must not hide later work.
        """
        now=self._now(now)
        changed=0;after=None
        while True:
            # B-2: 마감(due_date)이 남은 대기 행은 다시 집지 않는다 — 집을 때마다 담당 표식을 새로 써 그래프 반영 대기열이 쌓였다
            rows=self.repo.waiting_services(self.tenant_id,now,after_id=after)
            if not rows:break
            for wi in rows:
                self._isolated(wi['proc_inst_id'], 'service', lambda w=wi: self._run_service(self.repo.get_instance(w['proc_inst_id']),w,now))
                fresh=self.repo.get_workitem(wi['id'])
                changed+=int(fresh is not None and fresh['status']!=wi['status'])
            after=rows[-1]['id']
        return changed

    # ---------------------------------------------------------------- service tasks the process executes itself
    @staticmethod
    def _tool_of(wi: dict) -> str:
        """The execution contract, independent of a designer's activity ID. A-09: 행의 tool 은 그 처리 건의 고정 판본 활동에서
        만들 때 옮겨 적은 값이다(engine.new_workitem) — 같은 값을 정의 원문에서 다시 읽지 않는다."""
        return str(wi.get("tool") or "")

    def _run_service(self, inst: dict, wi: dict, now: datetime | None) -> None:
        # A reached SYSTEM row must first have a committed executor claim. Never
        # authorize observational writes with ownership still inside a parent tx.
        if getattr(self._local, 'transition', None) is not None:
            self._after_commit(self._run_service, inst, deepcopy(wi), now)
            return
        with self.repo.instance_transaction(self.tenant_id, wi['proc_inst_id']):
            claimed = self.repo.get_workitem(wi['id'])
            current = self.repo.get_instance(wi['proc_inst_id'])
            if (not claimed or not current or current.get('tenant_id') != self.tenant_id
                    or current.get('status') != 'RUNNING' or current.get('is_deleted')
                    or claimed.get('tenant_id') != self.tenant_id
                    or claimed.get('status') != 'SUBMITTED' or claimed.get('agent_orch') != 'hyd-process'
                    or claimed.get('consumer') != wi.get('consumer')):
                return
            import uuid
            claimed['consumer'] = f'{self.consumer}:service:{uuid.uuid4()}'
            self.repo.update_workitem(claimed)
            wi = deepcopy(claimed)
        self._recover_service_progress(wi)
        # 블랙박스 없음: 실패한 시도의 도구 호출 사건 · 감사 기록은 전이와 함께 버려지므로, 이 호출이 전이를 여는 경우에만 따로 모았다가 되돌린 뒤 남긴다
        owns_transition = getattr(self._local, 'transition', None) is None
        self._local.service_trace = [] if owns_transition else None
        self._local.service_audits = [] if owns_transition else None
        previous_progress = getattr(self._local, 'service_progress_context', None)
        import uuid
        progress = {'attempt_id': str(uuid.uuid4()), 'consumer': wi.get('consumer'), 'workitem': deepcopy(wi), 'observed': False, 'owns_transition': owns_transition}
        self._local.service_progress_context = progress
        try:
            with self._transition(wi['proc_inst_id']):
                fresh=self.repo.get_workitem(wi['id'])
                inst=self.repo.get_instance(wi['proc_inst_id'])
                if (not fresh or fresh['status']!='SUBMITTED' or inst['status']!='RUNNING'
                        or fresh.get('consumer')!=wi.get('consumer')):return
                if self._past_deadline(fresh, self.definition_for(inst), now):
                    return                     # 기한이 지났다 — 바깥에 거래를 내지 않고 타이머가 흐름을 옮기게 둔다(전에는 입고를 기록한 뒤에야 거절됐다)
                if self._unconfirmed_effect(fresh):
                    raise ServiceExecutionError({'error': '앞서 보낸 요청이 바깥 시스템에서 처리됐는지 알 수 없습니다'})
                tool = self._tool_of(fresh)
                handler = {"incident:command": self._run_command, "incident:reobserve": self._run_reobserve,
                           "enterprise:WO_CREATE": self._run_work_order, **self._service_handlers()}.get(tool)
                if handler is None:
                    raise ValueError(f"unsupported service tool: {tool!r} ({fresh['activity_id']})")
                # 가상 설비 전용 단계(정비 수행 · 시운전 확인 · 효과 확인)는 가상 설비의 처리 건에서만 — 흐름 가져오기도 같은 표로 막지만, 정의 JSON 으로
                # 바로 등록한 흐름(가져오기 검사를 지나지 않는다)은 여기서 처음 만난다(engine.PLANT_ONLY_TOOLS). 다시 해도 같으므로 재시도하지 않는다
                refusal = engine.plant_only_refusal(tool, inst)
                if refusal:
                    raise StepNeedsPerson(refusal, "이 단계를 [단계 닫기]로 닫으세요. " + engine.PLANT_ONLY_INSTEAD
                                          + ". 흐름을 고쳐 다시 등록하고 배포하면 새 처리 건부터 적용됩니다")
                handler(inst,fresh,now)
                self._after_commit(self._close_service_progress, progress, 'committed')
        except Exception as e:  # noqa: BLE001
            log.exception("service task %s failed", wi["activity_id"])
            self._keep_failed_attempt_record()
            try:
                if owns_transition:
                    self._close_service_progress(progress, 'rolled_back')
                else:
                    self._after_commit(self._close_service_progress, progress, 'committed')
            except Exception:
                log.exception('SYSTEM attempt rollback observation could not be saved')
            self._fail(wi, e, now)
        finally:
            self._local.service_trace = self._local.service_audits = None
            self._local.service_progress_context = previous_progress

    def _run_command(self, inst: dict, wi: dict, now) -> None:
        """승인한 명령을 사건으로 낸다(machine.on_approve → 승인 원장 · 명령 송신 확인). ACK 가 오면(원천 접수 → on_incident_update) 끝난다.
        ACK 마감은 사건의 ack_due_at 을 이 행의 due_date 로 저장한다 — 폴링은 마감 전에는 이 행을 다시 집지 않고(B-2), 마감이 지나도 그 명령의
        ACK 가 없으면 사건을 ACK 시간 초과로 넘긴다(A-02: 메모리 타이머 없음, 시각은 주입한 시계).
        명령이 어떻게 됐는지(실행됨 · 거절 · 관문이 막음 · 답 없음 · 보내지 못함)는 이 단계의 결과(output.command)로 남는다."""
        now = self._now(now)
        v = engine.variables(inst)
        inc_id, commands = v.get("incident"), v.get("commands") or []
        if not inc_id or not v.get("approved_by"):
            raise StepNeedsPerson("설비 명령은 경보로 열린 처리 건에서 사람이 승인한 뒤에만 냅니다", CLOSE_STEP)
        if not commands:
            option = v.get("chosen_option") or {}
            raise StepNeedsPerson(f"승인한 안 「{option.get('name') or option.get('id') or '이름 없음'}」에는 설비 명령이 없습니다",
                                  "이 단계를 [단계 닫기]로 닫으세요. 흐름에서 조치의 종류로 길을 갈라, 설비 명령이 있는 안만 이 단계로 보내세요")
        snap = self.hooks.incident_snapshot(inc_id)
        if snap is None:
            raise ValueError("사건 기록을 읽지 못해 설비 명령을 내지 않았습니다")
        state = snap["state"]
        if state in incident_machine.COMMANDABLE:
            if snap["cmdId"]:
                raise StepNeedsPerson("이 판단에서 승인한 설비 명령은 이미 보냈습니다. 새 승인 없이 또 보내지 않습니다", CLOSE_STEP)
            if not snap["criterion"]:
                raise StepNeedsPerson(f"{incident_machine.NO_CRITERION}. 그래서 설비 명령을 내지 않습니다", CLOSE_STEP)
            self._begin_execution(v, command=True)
            cmd = self.hooks.approve_commands(inc_id, commands, v["approved_by"], now)
            if not cmd.get("cmdId"):
                raise ServiceExecutionError({"error": "설비 명령을 냈지만 명령 번호를 받지 못했습니다", "result": cmd})
            due = (self.hooks.incident_snapshot(inc_id) or {}).get("ackDueAt")
            wi.update(due_date=due, log=(wi.get("log") or "") + f"{command_mark(cmd['cmdId'])}issued; waiting ACK until {due}; ")
            self.repo.update_workitem(wi)
            return
        if state == "CMD_ISSUED":
            # 명령 송신은 이 처리 건의 잠금 안에서 끝까지 한다 — 여기서 이 상태를 만나면 앞 시도가 보내던 도중에 끊긴 것이다. 닿았는지 모르니 다시 보내지 않는다
            self.hooks.command_unsent(inc_id, snap["cmdId"])
            state = (self.hooks.incident_snapshot(inc_id) or snap)["state"]
        if state == "AWAITING_ACK":
            due = snap.get("ackDueAt")
            if due and wi.get("due_date") != due:          # 송신 뒤 행 저장 전에 끊겼던 경우: 사건의 마감을 행에 옮긴다
                wi["due_date"] = due
                self.repo.update_workitem(wi)
            if not due or parse_iso(due) > now or self.hooks.ack_timeout is None:
                return
            self.hooks.ack_timeout(inc_id, snap["cmdId"])
            state = (self.hooks.incident_snapshot(inc_id) or snap)["state"]
        mark = command_mark(snap["cmdId"]) if snap["cmdId"] else None
        if mark and any(mark in (w.get("log") or "") for w in self.repo.list_workitems(proc_inst_id=wi["proc_inst_id"], limit=None) if w["id"] != wi["id"]):
            raise StepNeedsPerson("이 판단에서 승인한 설비 명령은 이미 보냈습니다. 새 승인 없이 또 보내지 않습니다", CLOSE_STEP)     # 명령 단계가 둘인 흐름
        self.on_incident_update(state, inc_id, False, now)

    def _run_reobserve(self, inst: dict, wi: dict, now) -> None:
        """효과 확인: 승인한 뒤 무엇을 했든(설비 명령 · 정비 요청 · 정비 수행 · 내 시스템 호출 · 기다림) 잴 수 있으면 같은 규칙으로 잰다
        (service_parts._reobserve — 창의 마감을 행에 저장하고 폴링이 판정, 재시작해도 이어짐). 명령이 실행되지 않았으면 재지 않고 그 까닭으로 회복 아님.
        잴 수 없으면 까닭을 말하며 멈춘다 — 전에는 모르는 상태를 만나면 아무 말 없이 돌아가 「지켜보는 중」으로 끝없이 남았다(승인 → 정비 수행 →
        효과 확인으로 그린 흐름)."""
        v = engine.variables(inst)
        inc_id = v.get('incident')
        if not inc_id:
            raise StepNeedsPerson('경보로 열린 처리 건이 아니라 무엇을 회복으로 볼지 기준이 없습니다',
                                  '이 단계를 [단계 닫기]로 닫으세요. 흐름에는 기준을 직접 적는 「시운전 확인」을 쓰세요')
        snap = self.hooks.incident_snapshot(inc_id)
        if snap is None:
            raise ValueError('사건 기록을 읽지 못해 효과를 확인하지 못했습니다')
        if snap['state'] in ('CMD_ISSUED', 'AWAITING_ACK'):
            return                                                   # 나란히 가는 길의 명령이 답을 기다린다 — 답이 온 뒤에 잰다
        if snap['state'] == 'AWAITING_APPROVAL':
            if not v.get('approved_by'):
                raise StepNeedsPerson('아직 승인한 조치가 없어 확인할 효과가 없습니다', CLOSE_STEP + ' 흐름에서 효과 확인을 승인 뒤에 두세요')
            self._begin_execution(v)
            snap = self.hooks.incident_snapshot(inc_id)
        # 설비가 명령을 거절했거나 답하지 않은 뒤에 승인한 정비를 했으면(부하 낮추기 거절 → 핀 세척 → 효과 확인) 그 정비의 효과를 잰다 — 전에는 재지 않고
        # 「회복 아님」으로 내, 고친 설비를 미달로 보고했다
        repaired = snap['state'] == 'ESCALATED' and self._repaired_after_command(inst, snap)
        if snap['state'] == 'ESCALATED' and not incident_machine.measurable(snap['state'], snap.get('reason'), repaired):
            self._incident_values(inst, snap)
            self.submit(wi['id'], {'recovered': False}, by='process', now=now)
            return
        if not incident_machine.measurable(snap['state'], snap.get('reason'), repaired):
            raise StepNeedsPerson(f"지금 사건은 「{incident_def.state_label(snap['state'])}」라 효과를 잴 수 없습니다", CLOSE_STEP)
        if not snap['criterion']:
            raise StepNeedsPerson(f'{incident_machine.NO_CRITERION}. 그래서 효과를 잴 수 없습니다', CLOSE_STEP)
        self._reobserve(inst, wi, now, inc_id, cmd_id=snap['cmdId'], repaired=repaired)

    def _repaired_after_command(self, inst: dict, snap: dict) -> bool:
        """이번 판단에서 마지막 설비 명령보다 뒤에 한 정비 수행이 끝났는가. 한 번에 이어 달린 단계는 시작 시각이 같을 수 있어, 그때는 그림의 앞뒤로 가른다."""
        rows = self._round_rows(inst, self.repo.list_workitems(proc_inst_id=inst['proc_inst_id'], limit=None), snap)
        fixed, commanded = (max((w for w in rows if self._tool_of(w) == tool and w['status'] == 'DONE'), key=engine.workitem_order, default=None)
                            for tool in (effect_parts.RESTORE_TOOL, 'incident:command'))
        if fixed is None or commanded is None:
            return fixed is not None
        a, b = engine.workitem_order(fixed), engine.workitem_order(commanded)
        return a > b or (a == b and commanded['activity_id'] in rework.ancestors(self.definition_for(inst), fixed['activity_id']))

    def _incident_values(self, inst: dict, snap: dict) -> None:
        """사건이 책임자 확인이 된 까닭을 처리 건 값에 싣는다 — 효과 확인 단계가 있든 없든 결과 보고가 그 까닭을 말하고 「정상」으로 적지 않는다."""
        fresh = self.repo.get_instance(inst["proc_inst_id"])      # 앞의 단계 제출이 처리 건을 바꿨을 수 있다
        engine.set_variables(self.definition_for(fresh), fresh, {"incident_outcome": snap["state"], "incident_reason": snap.get("reason")},
                             source={"kind": "runtime", "by": "process", "reason": f"incident {snap['state']}: {snap.get('reason')}"})
        self.repo.update_instance(fresh)

    def _run_work_order(self, inst: dict, wi: dict, now) -> None:
        from .work_orders import request_for_option, no_maintenance_time
        v = engine.variables(inst)
        if not v.get("approved_by"):
            raise StepNeedsPerson("정비 요청은 사람이 승인한 뒤에만 등록합니다", CLOSE_STEP)
        self._begin_execution(v)
        opt = v.get("chosen_option") or {}
        item = request_for_option(opt)
        # C2 (TODO C 실행 3): 승인된 정비 시점이 작업지시에 실린다 — 처리 건 값(기본 maintenance_window: 예정된 정비 시간 id 'MW-…' · {id, label, starts_at} ·
        # 글 라벨)을 CMMS 요청의 window 로. 어디에도 없으면 request_for_option 이 정한 대로다(뒤따르는 점검은 「일정 미정」).
        # window_var 는 점으로 안쪽 칸을 가리킬 수 있다(예: alert.evidence.night_window_id — PM_DUE 경보가 실어 온 다음 야간 정비 시간)
        window_var = ((self.definition_for(inst).activities.get(wi['activity_id']) or {}).get('service') or {}).get('window_var') or 'maintenance_window'
        try:
            window = effect_parts.lookup(v, window_var)
        except KeyError:
            window = None
        # C3: 승인한 카드가 정비 시점을 실어 왔으면(agentsvc.cards.option_window — 이번 · 그다음 예정된 정비 시간 · 즉시 · 일정 미정) 그것이 우선이다.
        # 담당자가 추천이 아닌 '미루기' 카드를 골라도 작업지시가 경보의 이번 야간 창으로 가지 않는다.
        card_window = opt.get('window') if isinstance(opt.get('window'), dict) else None
        if card_window:
            window = {k: card_window[k] for k in ('id', 'label', 'starts_at', 'undecided') if card_window.get(k)} or None
        if window not in (None, ''):
            item['window'] = deepcopy(window)
        elif item.get('source') == 'approved-action' and item.get('code') == 'WO_CREATE' and not item.get('window'):
            # 카드가 스스로 내는 작업지시인데 카드에도 흐름에도 정비 시점이 없다 — 사람이 승인하지 않은 시점을 시스템이 정하지 않는다. 판단 엔진은 이런
            # 카드를 실행 후보에서 뺀다(agentsvc.cards execution:maintenance-window) — 그래도 온 카드는 등록하지 않고 까닭으로 멈춘다.
            raise StepNeedsPerson(no_maintenance_time(opt), CLOSE_STEP)
        res = self.hooks.exec_enterprise(v.get("decision_id") or inst["proc_inst_id"], item)
        self._after_commit(self.hooks.audit,v.get("asset", "-"), "process", "SKILL_EXECUTED" if res.get("ok") else "SKILL_FAILED",
                         {"instance": inst["proc_inst_id"], "code": item['code'], "ref": res.get("ref"), "detail": res.get("detail") or res.get("error")},
                         incident=v.get("incident"))
        if res.get("ok") is not True or not isinstance(res.get('ref'), str) or not res['ref'].strip():
            raise ServiceExecutionError(res)
        # 메일 · 결과 보고가 읽는 말: 어느 설비들을 · 언제부터 · 어느 번호로 — 승인한 정비 계획과 업무 시스템의 영수증에서 읽는다
        res = dict(res, said=effect_parts.work_order_said(res, v.get("asset")))
        # C2: 정비 요청 뒤 생산팀 공지(선택) — 승인 뒤 MCP 메일(수업 메일함), 같은 작업의 재시도는 한 통
        mail = ((self.definition_for(inst).activities.get(wi['activity_id']) or {}).get('service') or {}).get('mail')
        notice = self._send_notice(inst, wi, dict(v, work_order=res), mail, now) if mail else None
        self.submit(wi["id"], {"work_order": dict(res, notice=notice) if notice else res}, by="process", now=now)

    @workitem_transition
    def retry_effect_step(self, workitem_id: str, by: str, role: str, now=None):
        """멈춘 시스템 단계 하나를 다시 한다(새 재시도 한 바퀴). 새 판단 · 새 승인이 아니다 — 승인 값은 그대로다. 멈출 때 엔진이 회복 길을 이것으로 적은
        단계만 받는다 — 화면(attention)이 이 행동을 내보이는 조건과 같다. 두 갈래다(resend_path):
          * RESEND — 승인한 내용을 바깥에 보내는 단계(정비 요청 · 발주 · 입고 확인 · 정비 수행 · 설비 명령 · 승인 뒤 MCP 호출). 업무 시스템은 같은 판단의 같은
            거래를 한 번만 받으므로 다시 보내도 두 번 되지 않는다. 요청자는 그 승인을 할 수 있는 역할이어야 한다.
          * STEP_RETRY — 보낼 승인이 없는 단계(효과 확인 · 시운전 · 읽기 확인 · 기다림 · 결과 보고). 등록된 사람이면 된다.
        앞선 쓰기가 됐는지 모르는 멈춤은 받지 않는다 — 외부 결과 확인이 먼저다(_unconfirmed_effect)."""
        wi=self.repo.get_workitem(workitem_id)
        if wi is None:
            raise KeyError(workitem_id)
        self.definition_for_workitem(wi)
        inst=self.repo.get_instance(wi['proc_inst_id'])
        name=wi.get('activity_name') or wi['activity_id']
        values=engine.variables(inst)
        recorded=last_recovery(self.repo.list_events(todo_id=wi['id'], limit=None)).get(wi['id'])
        path=resend_path(self._activity_of(wi), values)
        if wi['status']!='PENDING' or inst['status']!='RUNNING' or recorded!=path:
            raise ValueError(f"「{name}」{particle(name, '은')} 다시 할 수 있는 상태가 아닙니다. 화면을 새로 고쳐 지금 상태를 보세요")
        if self._unconfirmed_effect(wi):
            raise ValueError(f"「{name}」{particle(name, '이')} 앞서 보낸 요청이 바깥 시스템에서 처리됐는지 알 수 없어 다시 보내지 않습니다. 바깥 시스템에서 확인한 뒤 "
                             '[단계 닫기]로 닫으세요')
        self._card_actor(by, role)          # P1-15: 사람 사용자 + 그 역할의 구성원(승인과 같은 규칙) — 그 승인을 할 수 있는 역할인지는 아래에서 본다
        if path==RESEND:
            approval=delivered_approval(self.repo.list_approvals(inst['proc_inst_id'],self.tenant_id), values.get('decision_id')) if values.get('decision_id') else None
            if approval is not None:                           # 조치 후보 승인: 그 승인을 할 수 있는 역할인지 승인 원문으로 다시 본다
                snapshot=approval['payload']['plan'].get('_snapshot')
                if not snapshot:
                    raise ValueError('승인한 때의 판단 기록이 없어 같은 내용을 다시 보낼 수 없습니다')
                decisions.require_same_authority(snapshot, by, role, approval['payload'].get('step'))
            elif role!=values.get('approved_role'):            # 일반 사람 승인: 승인했던 역할로만
                raise PermissionError('이 처리 건을 승인한 역할만 승인한 내용을 다시 보낼 수 있습니다')
        wi.update(status='SUBMITTED',consumer=None,retry=0,due_date=None,rework_count=int(wi.get('rework_count') or 0)+1)
        wi['log']=(wi.get('log') or '')+f'다시 하기를 요청함({inbox.person_name(self.repo, self.tenant_id, by)}); '
        self.repo.update_workitem(wi)
        self.repo.record_events([{'job_id':'EFFECT_STEP_RETRY','todo_id':wi['id'],'proc_inst_id':inst['proc_inst_id'],
            'crew_type':'human','event_type':'task_working','data':{'name':f'「{name}」 다시 하기','by':by,'role':role,
            'rework_count':wi['rework_count']}}])
        self._after_commit(self._run_service,inst,wi,now)
        return wi

    # ---------------------------------------------------------------- incident → service-task completion
    def on_incident_update(self, inc_state: str, inc_id: str, cleared: bool, now: datetime | None = None) -> None:
        """Called after every Incident transition. Maps the PLC path onto the two waiting service tasks."""
        inst = self._instance_of_incident(inc_id)
        if not inst or inst["status"] != "RUNNING":
            return
        # P1-17: 사건 전이 뒤의 갱신도 폴링과 같은 실패 기록 규칙(처리 건 기록에 남김) — 전에는 던져 놓은 future 의 예외가 로그로만 남았다
        self._isolated(inst['proc_inst_id'], 'incident update', self._incident_update, inst['proc_inst_id'], inc_state, inc_id, cleared, now)

    def _incident_update(self, pid, inc_state, inc_id, cleared, now):
        with self._transition(pid):
            inst=self.repo.get_instance(pid)
            if inst['status']!='RUNNING':return
            snapshot=self.hooks.incident_snapshot(inc_id)
            if snapshot is not None:
                inc_state,cleared=snapshot['state'],bool(snapshot.get('cleared'))
            self._apply_incident_update(inst,inc_state,inc_id,cleared,now)

    def _apply_incident_update(self, inst, inc_state, inc_id, cleared, now):
        """사건이 바뀐 뒤: 답을 기다리던 설비 명령 단계를 끝내고(어떻게 됐는지를 결과로), 조치 전에 끝난 사건이면 처리 건을 닫는다. 명령이 실행되지 않은 까닭은
        효과 확인 단계가 있든 없든 처리 건 값에 싣는다 — 전에는 효과 확인이 열려 있을 때만 실어, 그 단계가 없는 흐름은 설비가 거절해도 「정상 — 팬을 최대로
        돌렸습니다」라고 보고했다. 효과 확인 단계는 그 단계가 스스로 사건을 본다(_run_reobserve)."""
        snap = self.hooks.incident_snapshot(inc_id) or {"state": inc_state, "cleared": cleared}
        cmd = self._open_tool(inst, "incident:command")
        if cmd and inc_state not in ("GUIDE_RECEIVED", "AWAITING_APPROVAL", "CMD_ISSUED", "AWAITING_ACK") and snap.get("cmdId"):
            result = incident_def.command_result(snap.get("reason")) if inc_state == "ESCALATED" else "DONE"
            outcome = {"cmdId": snap["cmdId"], "result": result or "DONE"}
            if result and result != "DONE":
                self._incident_values(inst, snap)
                outcome["text"] = incident_def.escalation_cause(snap.get("reason"))[0]
            self.submit(cmd["id"], {"command": outcome}, by="process", now=now)
            inst = self.repo.get_instance(inst["proc_inst_id"])
        if inc_state in incident_def.TERMINAL and inst["status"] == "RUNNING":
            rows = self.repo.list_workitems(proc_inst_id=inst["proc_inst_id"], limit=None)
            if self._ended_before_action(inst, rows, snap) and self._escalation_not_open(rows):
                self._abort_before_action(inst, rows, inc_state, cleared, now)

    def _ended_before_action(self, inst: dict, rows: list[dict], snap: dict | None) -> bool:
        """지금 판단에서 아무것도 실행하기 전에 사건이 끝났는가 — 흐름이 다시 판단으로 돌아온 처리 건이면 앞 판단이 한 일은 세지 않는다."""
        return self._command_never_issued(self._round_rows(inst, rows, snap), snap, generation=inst.get("rework_generation"))

    # 단계 판정은 tool 하나로(P1-19 (4) — 기준 흐름의 단계 id · 그림 id 와 상관없이 같은 부품은 같은 tool 이다).
    # C2: 승인 뒤 바깥 효과를 내는 부품(MCP 쓰기 · 발주 · 정비 모사 · 입고)이 시작됐으면 '조치 전 종료'가 아니다
    CONTROL_TOOLS = ("incident:command", "incident:reobserve", "enterprise:WO_CREATE", *effect_parts.EFFECTS)
    ESCALATE_TOOL = "formHandler:escalate"

    @staticmethod
    def _command_never_issued(rows, snap=None, generation=0) -> bool:
        """No approved action of the generation the Incident now serves reached the plant before the Incident ended.
        The Incident's record comes first: a current cmdId is an action whatever generation its row belongs to. Without one,
        only this generation's control-path rows count — a rework that reopened the Incident (A072) retired the earlier
        generation's command to `superseded` after a person reviewed its effect, and the Incident's own verdict ('cleared
        before any action') is about the new generation (A156 item 55: generation 0's DONE task:command and the superseded
        entry kept generation 1 RUNNING on an ended Incident). Either no control-path work item of this generation started,
        or (A083) the only one that did is task:command left PENDING because delivery was refused (ApprovalReviewRequired:
        recovery is a new judgment, impossible once the alert cleared). Without the Incident's record (snap None) a started
        row alone is taken as an action."""
        if snap is not None and snap.get("cmdId"):
            return False
        current = int(generation or 0)
        started = [w for w in rows if w.get("tool") in InstanceRuntime.CONTROL_TOOLS
                   and w["status"] not in ("TODO", "CANCELLED") and int(w.get("generation") or 0) == current]
        if not started:
            return True
        return snap is not None and all(w.get("tool") == "incident:command" and w["status"] == "PENDING" for w in started)

    @staticmethod
    def _only_side_left(defn, inst: dict, rows: list[dict]) -> bool:
        """본 흐름은 제 끝까지 갔고(반려 보고가 사건을 닫았다 · 사람이 단계를 닫았다) 곁가지의 알림만 남은 처리 건인가 — 조치 전에 끝난 사건으로 다시 닫지 않는다. 알림까지
        끝나면 엔진이 본 흐름의 끝에서 닫는다."""
        side = engine.side_path(defn)
        return (not any(w["status"] in engine.LIVE_STATUSES and w["activity_id"] in defn.activities and w["activity_id"] not in side for w in rows)
                and not dependency_schedule.waiting(inst, rows))

    @staticmethod
    def _escalation_not_open(rows) -> bool:
        return not any(w.get("tool") == InstanceRuntime.ESCALATE_TOOL and w["status"] not in ("TODO", "CANCELLED") for w in rows)

    def _abort_before_action(self, inst, rows, inc_state, cleared, now):
        """A074: the case ended (alert cleared / rejected / escalated) while agent or selection work was still open — until now
        such instances stayed RUNNING forever (A072: adbf8350, 8b917b16, 99130019). Cancel the open work and hand the outcome
        to the escalation review so the instance ends through ev:escalated with the recorded reason. 돌려줌 = 바꿨는가."""
        defn = self.definition_for(inst)
        route = self._before_action_route(defn, inc_state)
        if route is None or self._only_side_left(defn, inst, rows):
            return False
        if route == "close":
            return self._end_before_action(defn, inst, rows, inc_state, cleared, now)
        target = next(a["id"] for a in defn.activities.values() if a.get("tool") == self.ESCALATE_TOOL)
        reason = f"incident {inc_state} before any action (cleared={bool(cleared)})"      # 화면이 이 꼴을 읽어 사람 말로 바꾼다(ui.js logText)
        adv = engine.abort_to(defn, inst, rows, target, reason, now, self.time_scale)
        engine.set_variables(defn, inst, {"recovered": bool(cleared), "incident_outcome": inc_state},
                             source={"kind": "runtime", "by": "process", "reason": reason})
        inbox.apply_advance(self, inst, adv)
        for row in adv.updated:
            self.repo.update_workitem(row)
        self.repo.insert_workitems(adv.created)
        self.repo.update_instance(inst)
        self.repo.record_events([{"job_id": "INCIDENT_ENDED_BEFORE_ACTION", "todo_id": adv.reached[0]["id"], "proc_inst_id": inst["proc_inst_id"],
                                  "crew_type": "result", "event_type": "task_working",
                                  "data": {"name": "조치 전에 사건이 끝나 책임자 확인으로 넘김", "incident_state": inc_state, "cleared": bool(cleared),
                                           "cancelled": [w["activity_id"] for w in adv.updated]}}])
        v = engine.variables(inst)
        self._after_commit(self.hooks.audit, v.get("asset", "-"), "process", "INCIDENT_ENDED_BEFORE_ACTION",
                           {"instance": inst["proc_inst_id"], "state": inc_state, "cleared": bool(cleared), "cancelled": [w["activity_id"] for w in adv.updated]},
                           incident=v.get("incident"))
        self._after_commit(self._project, inst)
        return True

    # 조치 전에 끝난 사건을 닫는 기술 끝(engine.TECHNICAL_ENDS — 이름은 결과 보고의 outcome).
    BEFORE_ACTION_END_EVENT = engine.BEFORE_ACTION_END_EVENT
    BEFORE_ACTION_OUTCOME = {"RESOLVED_WITHOUT_ACTION": "조치 전 해소", "REJECTED_BY_OPERATOR": "조치 전 반려",
                             "ESCALATED": "조치 전 책임자 확인", "CLOSED": "조치 전 종결"}   # 화면 말(UIUX_PLAN — 「에스컬레이션」 대신 「책임자 확인」)

    #: 승인을 기다리던 사건이 스스로 까닭을 갖고 닫힌 끝(Incident.closing 의 kind) → 처리 건이 끝난 곳의 이름
    CLOSED_WHILE_WAITING = {"late": "앞 조치 뒤 해소", "taken_over": "새 처리 건에 넘김"}

    def _end_before_action(self, defn, inst, rows, inc_state, cleared, now):
        """P3 (audit2 2026-10-23): 승인 단계가 있는데 에스컬레이션 단계가 없는 흐름에서 사건이 조치 전에 끝나면(예: 승인 전에 경보 CLEAR →
        RESOLVED_WITHOUT_ACTION) 전에는 아무것도 하지 않아 처리 건이 RUNNING · 승인 task IN_PROGRESS 로 갇혔다(승인은 거절되고 거절하면 '반려'로
        잘못 남았다). 흐름 안에는 이 결과로 가는 길이 없으므로(끝 이벤트는 정상 · 미달 · 반려 · 알림뿐) 흐름의 끝을 지어내지 않고, 열린 작업을
        사유와 함께 취소한 뒤 기술 끝(BEFORE_ACTION_END_EVENT)으로 닫는다. 결과 보고 값에는 실제 사유('조치 전 해소' 등)를 싣는다 — 사건은 이미
        끝났으므로 다시 닫지 않는다. 사람 검토 대기열(alert_triage — 승인 단계 없음)은 건드리지 않는다. 흐름의 결과 보고가 이미 돌고 있으면
        (예: 반려 보고가 사건을 닫는 중) 흐름이 스스로 끝내게 둔다. 곁가지의 알림은 처리 건을 끝내지 않으므로 기다리지 않는다."""
        reports = {aid for aid, a in defn.activities.items() if a.get("tool") == effect_parts.REPORT_TOOL} - engine.side_path(defn)
        if any(w["activity_id"] in reports and w["status"] in engine.LIVE_STATUSES for w in rows):
            return False
        snap = self.hooks.incident_snapshot(engine.variables(inst).get("incident")) or {}
        inc_reason = snap.get("reason")
        # 사건이 스스로 까닭을 갖고 닫혔다: 앞 조치가 듣지 않아 새 승인을 기다리는 동안 풀렸거나(late — 「조치 전」이 아니다), 새 처리 건이 이어받았다(taken_over)
        closing = snap.get("closing") if (snap.get("closing") or {}).get("kind") in self.CLOSED_WHILE_WAITING else None
        outcome = self.CLOSED_WHILE_WAITING[closing["kind"]] if closing else self.BEFORE_ACTION_OUTCOME.get(inc_state, "조치 전 종료")
        known = incident_def.escalation_cause(inc_reason) if inc_state == "ESCALATED" else None
        if closing:
            cause = incident_def.close_note(inc_state, inc_reason, closing)
        elif inc_state == "RESOLVED_WITHOUT_ACTION":
            cause = "승인하기 전에 경보가 풀렸습니다"
        elif known:                               # 사유 코드를 학생 문장에 그대로 싣지 않는다 — 사유의 사람 문장(definition.escalation_cause)
            cause = known[0].rstrip(".")
        else:
            cause = f"승인하기 전에 사건이 끝났습니다(사건: {incident_def.state_label(inc_state)})"
        stamp = engine.now_iso(now)
        cancelled = []
        for row in rows:                          # 열린 단계(사람 · 에이전트 · 시스템)는 사유와 함께 취소 — 닿지 않은 TODO · 타이머는 finish 가
            if row["status"] in engine.TERMINAL_STATUSES or row["status"] == "TODO" or row["activity_id"] in defn.events:
                continue
            cancelled.append(row.get("activity_name") or row["activity_id"])
            row.update(status="CANCELLED", end_date=stamp, consumer=None,
                       log=(row.get("log") or "") + f"cancelled: {outcome} — 사건 {incident_def.state_label(inc_state)}, 조치 전 종료; ")
            self.repo.update_workitem(row)
        summary = f"{cause}. " + ("새 조치 없이" if closing else "아무 조치도 하지 않고") + " 처리 건을 끝냈습니다"
        v = engine.variables(inst)
        title = f"{v.get('asset') or inst.get('proc_inst_name') or '처리 건'} 처리 결과"
        report = {"outcome": outcome, "level": "info", "verdict": "info", "title": title, "summary": summary, "by": "sys:process", "at": stamp,
                  "values": [], "facts": {k: v.get(k) for k in ("asset", "pattern", "decision_id") if v.get(k) is not None},
                  "refs": {}, "incident_closed": False, "incident_state": inc_state, "incident_reason": inc_reason,
                  "incident_note": incident_def.close_note(inc_state, inc_reason, closing), "cancelled_steps": cancelled,
                  "end_event": self.BEFORE_ACTION_END_EVENT}
        engine.set_variables(defn, inst, {"recovered": bool(cleared), "incident_outcome": inc_state, "incident_reason": inc_reason,
                                          "result_report": report},
                             source={"kind": "runtime", "by": "process", "reason": f"incident {inc_state} before any action"})
        for row in engine.finish(defn, inst, rows, self.BEFORE_ACTION_END_EVENT, now, reason=f"{outcome} — 사건 {incident_def.state_label(inc_state)}, 조치 전 종료"):
            self.repo.update_workitem(row)
        self.repo.update_instance(inst)
        self.repo.record_events([{"job_id": "INCIDENT_ENDED_BEFORE_ACTION", "todo_id": None, "proc_inst_id": inst["proc_inst_id"],
                                  "crew_type": "result", "event_type": "task_completed",
                                  "data": {"name": f"{outcome}{particle(outcome, '으로')} 처리 건을 끝냄", "incident_state": inc_state,
                                           "cleared": bool(cleared), "reason": inc_reason, "cancelled": cancelled, "report": report}}])
        self._after_commit(inbox.notify_participants, self.repo, self.tenant_id, dict(inst), f"[{outcome}] {title}", summary)
        self._after_commit(self.hooks.audit, v.get("asset", "-"), "process", "INCIDENT_ENDED_BEFORE_ACTION",
                           {"instance": inst["proc_inst_id"], "state": inc_state, "cleared": bool(cleared), "cancelled": cancelled,
                            "end_event": self.BEFORE_ACTION_END_EVENT}, incident=v.get("incident"))
        self._after_commit(self._close_open_decision, dict(inst), outcome)
        self._after_commit(self._project, inst)
        return True

    def reconcile_open_incidents(self, now=None) -> int:
        """끝나지 않은 사건 중 그 사건을 맡은 처리 건이 이미 끝난 것(P1-01: 카드 선택 시한 → 상급자 호출 끝 · H-10: 사람이 멈춘 AI 단계를 닫음 ·
        승인 폐기)과 처리 건이 열리지 못한 지 ORPHAN_INCIDENT_S 가 지난 것(P1-30)을 사건을 닫는 표(machine.closing)로 닫는다. 처리 건이 끝나는 자리마다
        커밋 뒤에 바로 하고(_settle_incident), 이 정리는 그것이 끊겼을 때(다시 켜짐 · 저장소 실패 · 업무 시스템을 못 읽음)를 같은 규칙으로 다시 한다.
        진행 중인 처리 건의 사건은 한 번에 읽어 걸러 낸다 — 사건마다 처리 건을 따로 찾지 않는다. 돌려줌 = 닫은 사건 수."""
        now = self._now(now)
        changed = 0
        open_ones = self.hooks.open_incidents()
        running = {r['incident'] for r in self.repo.running_incident_cases(self.tenant_id)} if open_ones else set()
        for inc_id, created in open_ones:
            if inc_id in running:
                continue
            rows = self.repo.list_instances(status=None, limit=1, tenant_id=self.tenant_id, incident_id=inc_id)
            if rows:
                if rows[0]['status'] != 'RUNNING':
                    changed += bool(self._isolated(rows[0]['proc_inst_id'], 'incident settle', self._settle_incident, rows[0]['proc_inst_id'], now))
            elif created and (now - parse_iso(created)).total_seconds() > ORPHAN_INCIDENT_S:
                log.warning('incident %s has no process instance after %ss — escalated', inc_id, ORPHAN_INCIDENT_S)
                changed += bool(self.hooks.process_ended(inc_id, '처리 건이 열리지 못함', reached_end=False, approved=False))
        return changed

    def reconcile_open_decisions(self) -> int:
        """처리 건은 끝났는데 승인 대기로 남은 판단을 끝낸다. 처리 건이 끝나는 자리마다 커밋 뒤에 바로 하고(_close_open_decision), 이 정리는
        그것이 끊겼을 때(그 사이 process 다시 켜짐 · 저장소 실패)를 같은 규칙으로 다시 한다(독립 검증 2026-11-02). 돌려줌 = 끝낸 판단 수."""
        changed = 0
        for did, pid in self.hooks.pending_decisions():
            inst = self.repo.get_instance(pid) if pid else None
            if inst and inst.get('status') != 'RUNNING' and engine.variables(inst).get('decision_id') == did:
                self._isolated(pid, 'decision settle', lambda did=did, inst=inst: self.hooks.close_decision(did, self._end_label(inst)))
                changed += 1
        return changed

    def _settle_incident(self, proc_inst_id: str, now=None) -> bool:
        """처리 건이 끝났는데 결과 보고가 사건을 닫지 않았으면 사건을 닫는 표(machine.closing)로 닫는다. 업무 끝 이벤트에 닿아 끝났는지, 사람이 닫음 ·
        시한 · 폐기로 끝까지 가지 못했는지와, 사람이 승인했는지를 함께 준다."""
        inst = self.repo.get_instance(proc_inst_id)
        if inst and inst.get('status') != 'RUNNING':
            self._close_open_decision(inst, self._end_label(inst))
        values = engine.variables(inst) if inst else {}
        inc_id = values.get('incident')
        if not inc_id or inst.get('status') == 'RUNNING':
            return False
        snap = self.hooks.incident_snapshot(inc_id)
        if snap is None or snap['state'] in incident_def.TERMINAL:
            return False
        if snap['state'] == 'AWAITING_ACK' and snap.get('ackDueAt') and parse_iso(snap['ackDueAt']) <= self._now(now) and self.hooks.ack_timeout is not None:
            return bool(self.hooks.ack_timeout(inc_id, snap['cmdId']))      # 답을 기다리던 명령 단계가 처리 건과 함께 끝났다 — 시한은 여기서 본다
        ends = {e for e, ev in self.definition_for(inst).events.items() if ev.get('type') == 'endEvent'}
        return bool(self.hooks.process_ended(inc_id, self._end_label(inst), reached_end=inst.get('status') == 'COMPLETED' and inst.get('end_event') in ends,
                                             approved=bool(values.get('approved_by'))))

    def _close_open_decision(self, inst: dict, why: str) -> None:
        """끝난 처리 건의 판단(decision_id)이 아직 승인 대기면 끝낸다 — 판단 원문의 상태가 처리 건과 어긋나지 않게(재시작 확인 2026-11-01:
        조치 전 해소로 닫힌 HYD-02 처리 건의 판단이 「승인 대기」로 남았다)."""
        did = engine.variables(inst).get('decision_id')
        if did:
            self.hooks.close_decision(did, why)

    def _end_label(self, inst: dict, defn: engine.Definition | None = None) -> str:
        """처리 건이 끝난 곳의 사람 이름(engine.end_label). 처리 건 취소(CANCELLED — 승인 폐기 · 중복 정리)도 끝으로 친다."""
        label = engine.end_label(defn or self.definition_for(inst), inst)
        return label or {'CANCELLED': '취소'}.get(inst.get('status'), inst.get('status') or '끝')

    def reconcile_terminal_incidents(self, now=None) -> int:
        """Housekeeping: RUNNING instances whose Incident already ended before any action (missed callback, restart, or rows
        created before A074) are routed to the escalation review or closed. Idempotent; one instance per transition lock.
        A-03: 흐름에 이 결과를 처리할 길(에스컬레이션 · 승인 단계)이 없으면(사람 검토 대기열 alert_triage) 고르지 않는다 — 매 폴링 잠금만 잡고
        아무것도 하지 않던 일을 없앤다. 실제로 바꾼 처리 건만 센다. B-11: 처리 건 하나의 실패는 그 처리 건 기록으로 남고 다음 처리 건은 계속.
        진행 중인 것을 모두 본다(번호와 사건만 가볍게 읽고, 사건이 끝났거나 다시 판단으로 돌아간 것만 처리 건을 읽는다) — 전에는 최근 200건만 봐, 그보다
        오래 열려 있던 처리 건은 차례가 오지 않았다."""
        now = self._now(now)
        changed = 0
        for case in self.repo.running_incident_cases(self.tenant_id):
            snap = self.hooks.incident_snapshot(case['incident'])
            if snap and snap.get('takenOver') and snap['state'] == 'AWAITING_APPROVAL':
                changed += bool(self._isolated(case['proc_inst_id'], "yield case", self._yield_case, case['proc_inst_id']))
                continue
            if not snap or snap['state'] in incident_machine.NOT_RECHECKABLE - incident_def.TERMINAL:
                continue
            if snap['state'] == 'ESCALATED' and str(snap.get('reason')).startswith('UNSUPPORTED_ALERT_PATTERN'):
                continue                                  # 현장 검토로 간 경보 — 사건은 처음부터 끝난 상태이고 사람이 검토를 마치면 처리 건이 끝난다
            inst = self.repo.get_instance(case['proc_inst_id'])
            if not inst or inst['status'] != 'RUNNING':
                continue
            if self._isolated(inst["proc_inst_id"], "recheck reopen", self._reconcile_recheck, inst):
                changed += 1
            elif snap['state'] in incident_def.TERMINAL:
                changed += bool(self._isolated(inst["proc_inst_id"], "ended incident", self._reconcile_ended, inst, snap, now))
        return changed

    def _reconcile_recheck(self, inst: dict) -> bool:
        """흐름이 다시 판단으로 돌아갔는데 사건을 다시 여는 일(커밋 뒤 — process_workitem)이 끊겨 빠졌으면 여기서 다시 한다. 돌아간 행이 없으면 잠금을
        잡지 않는다(읽기 한 번)."""
        if self._recheck_round(inst, self.repo.list_workitems(proc_inst_id=inst["proc_inst_id"], limit=None)) is None:
            return False
        with self._transition(inst["proc_inst_id"]):
            fresh = self.repo.get_instance(inst["proc_inst_id"])
            if not fresh or fresh["status"] != "RUNNING":
                return False
            recheck = self._recheck_round(fresh, self.repo.list_workitems(proc_inst_id=fresh["proc_inst_id"], limit=None))
            if recheck is None:
                return False
            engine.clear_variables(fresh, self.ROUND_VALUES)          # 흐름이 돌아간 때 이미 지웠으면 바뀌는 것이 없다
            self.repo.update_instance(fresh)
            self._after_commit(self._reopen_for_recheck, fresh["proc_inst_id"], recheck["id"], "process",
                               f"흐름이 「{recheck.get('activity_name') or recheck['activity_id']}」{particle(recheck.get('activity_name') or recheck['activity_id'], '으로')} "
                               "돌아가 새 판단을 새로 승인받습니다")
            return True

    def _reconcile_ended(self, inst: dict, snap: dict, now) -> bool:
        if self._before_action_route(self.definition_for(inst), snap.get("state")) is None:
            return False
        with self._transition(inst["proc_inst_id"]):
            fresh = self.repo.get_instance(inst["proc_inst_id"])
            if not fresh or fresh["status"] != "RUNNING":
                return False
            rows = self.repo.list_workitems(proc_inst_id=fresh["proc_inst_id"], limit=None)
            if self._ended_before_action(fresh, rows, snap) and self._escalation_not_open(rows):
                return self._abort_before_action(fresh, rows, snap["state"], bool(snap.get("cleared")), now)
            return False

    def _before_action_route(self, defn, inc_state: str | None = None) -> str | None:
        """조치 전에 끝난 사건을 이 흐름이 어떻게 닫는가 — 결말은 사건의 결과가 정한다(P1-09: 전에는 흐름 모양이 정해, 기준 흐름은 저절로 나은
        사건도 「상급자 호출」을 거쳐 「에스컬레이션 종료」로 끝났다). 사람 확인이 필요한 결과(ESCALATED — 책임자 확인)만 흐름의 상급자 호출
        단계로 보내고('escalate'), 그 밖(조치 전 해소 · 반려 · 종결)과 상급자 호출 단계가 없는 흐름은 결과 이름의 기술 끝으로 닫는다('close').
        승인 단계도 상급자 호출 단계도 없는 흐름(사람 검토 대기열 alert_triage)은 None(고를 길 없음). 승인 단계는 판단 카드 승인과 일반 사람 승인
        (안 고르기 — 학생 흐름) 둘 다다: 전에는 카드 승인만 세어, 일반 승인 흐름은 승인 전에 경보가 풀려도 처리 건이 RUNNING · 승인 단계가 열린 채
        남았고 그 뒤 승인하면 끝난 사건에 승인 뒤 실행이 나갔다(2026-11-22 S-A 학생 현장 시험)."""
        escalate = any(a.get("tool") == self.ESCALATE_TOOL for a in defn.activities.values())
        if escalate and inc_state in (None, "ESCALATED"):
            return "escalate"
        if escalate or any(a.get("tool") in (self.APPROVAL_TOOL, approval_part.TOOL) for a in defn.activities.values()):
            return "close"
        return None

    def _open_tool(self, inst: dict, tool: str) -> dict | None:
        return next((w for w in self.repo.list_workitems(proc_inst_id=inst["proc_inst_id"], limit=None)
                     if self._tool_of(w) == tool and w["status"] == "SUBMITTED"), None)

    def _instance_of_incident(self, inc_id: str) -> dict | None:
        # Runtime routing must filter in storage, not scan a 100-row UI page.
        rows = self.repo.list_instances(status="RUNNING", limit=1,
                                       tenant_id=self.tenant_id, incident_id=inc_id)
        return rows[0] if rows else None

    instance_of_incident = _instance_of_incident

    # ---------------------------------------------------------------- views
    def instance_view(self, proc_inst_id: str) -> dict | None:
        """처리 건 · 단계 · 기록 · 승인을 한 시점의 스냅숏으로 읽는다. 전이는 처리 건과 단계를 한 트랜잭션으로 쓰는데, 따로 읽으면 그 사이 커밋이
        끼어 「승인 단계는 열렸는데 처리 건 값(판단 id · 원인)은 아직 없다」는 섞인 화면이 나왔다(한바퀴3 02 둘째 실행)."""
        with self.repo.read_snapshot():
            return self._instance_view(proc_inst_id)

    def _instance_view(self, proc_inst_id: str) -> dict | None:
        inst = self.repo.get_instance(proc_inst_id)
        if not inst or inst.get('tenant_id') != self.tenant_id:
            return None
        if inst.get('is_deleted'):
            raise InstanceRemoved(REMOVED_REASON)
        items = self.repo.list_workitems(proc_inst_id=proc_inst_id, limit=None)
        defn = self.definition_for(inst)
        # A161-U1: newest EVENTS_WINDOW rows (a worker run writes ~40 rows per step). A161-G4: one row more is read to tell the
        # screen whether older rows exist; `events_page.before` is the cursor for GET /api/events?before=… (the next older page).
        events = self.repo.list_events(proc_inst_id=proc_inst_id, limit=EVENTS_WINDOW + 1)
        more = len(events) > EVENTS_WINDOW
        events = events[-EVENTS_WINDOW:]
        approvals = self.repo.list_approvals(proc_inst_id, self.tenant_id)
        # reached_at: 흐름이 그 단계에 닿은 시각(engine.reach 가 flow_state.activity_arrivals 에 남긴다), 닿은 적이 없으면 None. 취소된 행의 상태만으로는
        # 「가지 않은 길」(예정 행이 닿기 전에 취소)과 「하다가 취소됨」(닿은 뒤 취소)을 가를 수 없다 — 예정 행도 start_date 가 있다
        arrivals = (inst.get('flow_state') or {}).get('activity_arrivals') or {}
        items = [dict(w, reached_at=engine.reached_at(defn, w, arrivals)) for w in items]
        return {"repeats": (inst.get('flow_state') or {}).get('repeats'), "taken_over": (inst.get('flow_state') or {}).get('taken_over'),
                "approval_turn": self.approval_turn(inst, defn, items, approvals, events) if inst.get('status') == 'RUNNING' else None,
                "instance": dict(inst, end_label=self._end_label(inst) if inst.get('end_event') or inst.get('status') == 'CANCELLED' else None),
                "definition": defn.raw, "workitems": items, "events": events,
                # 가상 설비(실습장)의 처리 건인가(engine.plant_case 한 곳) — 화면은 실습장 처리 건에만 실습장의 칸 이름 · 단위 사전을 먼저 쓰고,
                # 학생 현장 처리 건에는 그 흐름이 붙인 칸 이름을 먼저 쓴다(2026-11-25 감사: 학생 흐름의 load(kN)가 「펌프 부하 %」로 보였다)
                "plant_case": engine.plant_case(inst),
                # 같은 시각에 끝난 단계(한 전이 사슬)의 앞뒤 — 화면은 (시각, flow_order[단계]) 로 줄을 세운다(W1-01)
                "flow_order": engine.flow_order(defn),
                "events_page": {"limit": EVENTS_WINDOW, "has_more": more, "before": events[0]["id"] if more and events else None},
                # choice: 이 승인자가 AI 의 추천안을 어떻게 했나 — 화면은 이 말만 옮긴다(판단 기록은 승인이 처리되면 다시 계산한 판으로 바뀐다)
                "approvals": [dict(a, choice=decisions.choice(a['payload']['plan']['_snapshot'], a['payload']['plan']['option'])) for a in approvals],
                "reworks": self.repo.list_reworks(self.tenant_id, proc_inst_id),
                # 효과 영수증 — 화면(instanceEffects)이 효과 목록을 다시 읽을지 이 상태로 정한다
                "effects": self.repo.list_effect_receipts(self.tenant_id, proc_inst_id),
                "attention": attention(inst, items, approvals, events)}

    def annotate_list(self, rows: list[dict]) -> None:
        """처리 건 목록 행마다 끝난 곳의 이름(end_label)과 멈춘 단계 요약(attention — 멈춘 단계 이름들)을 붙인다. 멈춘 단계는 한 질의로 읽는다."""
        stuck = {}
        for w in self.repo.stuck_workitems(self.tenant_id, [r['proc_inst_id'] for r in rows if r.get('status') == 'RUNNING']):
            if w.get('tool') is not None and stuck_kind(w):
                stuck.setdefault(w['proc_inst_id'], []).append(w.get('activity_name') or w['activity_id'])
        definitions = {}
        for row in rows:
            if row.get('end_event') or row.get('status') == 'CANCELLED':
                key = (row['proc_def_id'], row['proc_def_version'])
                if key not in definitions:
                    definitions[key] = self.definition_for(row)
                row['end_label'] = self._end_label(row, definitions[key])
            else:
                row['end_label'] = None
            names = stuck.get(row['proc_inst_id'])
            row['attention'] = {'state': 'stuck', 'label': '멈춤 — 사람 조치 필요', 'steps': names} if names else None
            row['repeats'] = (row.get('flow_state') or {}).get('repeats')
            row['taken_over'] = (row.get('flow_state') or {}).get('taken_over')

    def execution_view(self, proc_inst_id: str) -> dict | None:
        """The Execution layer as the graph holds it (회의 L434~435: the instance monitoring screen). Read back from Neo4j, not
        from Supabase, so students see that the graph is a projection of the relational source and can repeat the Cypher."""
        inst = self.repo.get_instance(proc_inst_id)
        if not inst or inst.get('tenant_id') != self.tenant_id:
            return None
        if inst.get('is_deleted'):
            raise InstanceRemoved(REMOVED_REASON)
        rows = self.hooks.query_cypher(EXECUTION_Q, id=proc_inst_id)
        return {"cypher": EXECUTION_Q.strip(), "params": {"id": proc_inst_id}, "graph": format_execution(rows),
                "projection": self.repo.projection_status(self.tenant_id, proc_inst_id)}

    # ---------------------------------------------------------------- ontology Execution layer (ProcessGPT SCHEMA.md §4.4 / §5.4)
    def reconcile_projections(self, limit=20, now=None):
        for pid in self.repo.pending_projections(self.tenant_id, limit):
            self._project({"proc_inst_id": pid})
        state = self._definition_cleanup
        if state['due'] and (state['retry_at'] is None or self._now(now) >= state['retry_at']):
            self.cleanup_removed_definitions(limit, now=now)

    def definitions_changed(self) -> None:
        """정의 판본이 생기거나 지워졌다 — 다음 폴링에서 그래프의 고아 판본 정리를 한 번 한다(H-2: 정리가 필요한 때는 기동 · 판본 삭제 뒤 ·
        지난 정리가 실패했을 때뿐이다. 전에는 2초 폴링마다 모든 정의 원문을 읽고 그래프에 물었다)."""
        self._definition_cleanup.update(due=True, retry_at=None)

    def graph_cleanup_status(self) -> dict:
        """지운 흐름의 그래프 정리 상태 — /healthz 같은 상태 화면이 싣는다(실패가 로그 한 줄로만 남지 않게)."""
        return dict(self._definition_cleanup)

    def cleanup_removed_definitions(self, limit=20, now=None) -> bool:
        """그래프에 남은 고아 판본(정의가 지워진 ProcessVersion)을 지운다 — 지운 흐름의 처리 건 반영도 지움 대기열에 넣는다. 등록된 판본과
        살아 있는 처리 건은 지우지 않는다. 실패하면 사유를 graph_cleanup_status 에 남기고 DEFINITION_CLEANUP_RETRY_S 뒤 다시 한다. 돌려줌 = 끝났는가."""
        state = self._definition_cleanup
        try:
            registered = [scoped('proc-version', self.tenant_id, did, version)
                          for did, version in self.repo.registered_versions(self.tenant_id)]
            # 한 번에 limit 개씩, id 차례로 끝까지 — 받은 줄이 limit 보다 적으면 끝(FA1 검증 P1-14: 한 번만 골라 limit 를 넘는 고아 판본이 다음
            # 계기까지 남았다). 살아 있는 처리 건이 쓰는 판본은 지우지 않고 남으므로 id 다음부터 읽는다(같은 줄을 다시 읽지 않게)
            after = ''
            while True:
                candidates = self.hooks.query_cypher(ORPHAN_VERSIONS_Q, tenant=self.tenant_id,
                                                    registered_versions=registered, after=after, limit=limit)
                self._remove_orphan_versions(candidates)
                if len(candidates) < limit:
                    break
                after = candidates[-1]['id']
        except Exception as exc:  # noqa: BLE001 — 상태에 사유를 남기고 정해진 간격 뒤 다시 한다(조용히 넘기지 않는다)
            from datetime import timedelta
            state.update(due=True, error=f'{type(exc).__name__}: {str(exc)[:300]}', at=engine.now_iso(self._now(now)),
                         retry_at=self._now(now) + timedelta(seconds=DEFINITION_CLEANUP_RETRY_S))
            log.warning('removed definition graph cleanup failed (retry in %ss): %s', DEFINITION_CLEANUP_RETRY_S, state['error'])
            return False
        state.update(due=False, error=None, retry_at=None, at=engine.now_iso(self._now(now)))
        return True

    def _remove_orphan_versions(self, candidates: list[dict]) -> None:
        """고아 판본 한 묶음: 지운 흐름의 처리 건 반영을 지움 대기열에 넣고 보낸 뒤, 처리 건이 남지 않은 판본을 그래프에서 지운다."""
        for row in candidates:
            did, version = row.get('definition_id'), row.get('version')
            if not did or not version or row.get('id') != scoped('proc-version', self.tenant_id, did, version):
                continue
            if self.repo.get_proc_def(did, self.tenant_id, version=version):
                continue
            for pid in row.get('instances') or []:
                inst = self.repo.get_instance(pid)
                if inst and (inst.get('tenant_id') != self.tenant_id or not inst.get('is_deleted')):
                    continue
                self.repo.enqueue_projection_cleanup(self.tenant_id, pid)
                self._project({'proc_inst_id': pid})
            # Recheck the source immediately before the graph's own no-case guard.
            if not self.repo.get_proc_def(did, self.tenant_id, version=version):
                self.hooks.record_cypher(DELETE_ORPHAN_VERSION_Q, id=row['id'], tenant=self.tenant_id,
                                         definition_id=did, version=version)

    def _project(self, inst: dict) -> None:
        """Caller supplies identity only; durable source changes drive delivery."""
        snapshot = None
        try:
            with self.repo.projection_snapshot(self.tenant_id, inst['proc_inst_id']) as snapshot:
                if snapshot is None:
                    return
                self._write_projection(inst['proc_inst_id'], snapshot)
                self.repo.finish_projection(snapshot)
        except Exception as e:
            if snapshot is not None:
                try:
                    self.repo.finish_projection(snapshot, f'{type(e).__name__}: {str(e)[:1000]}')
                except Exception:
                    log.exception('projection failure receipt unavailable; queue remains pending')
            log.warning("execution projection pending for %s: %s: %s", inst['proc_inst_id'], type(e).__name__, e)

    def _write_projection(self, pid, snapshot):
        # Existing classroom graphs need the new uniqueness rule as well as
        # fresh graph seeds. Failure leaves the durable projection pending.
        if not self._actor_schema_ready and self.hooks.ensure_actor_schema is not None:
            with self._actor_schema_lock:
                if not self._actor_schema_ready:
                    self.hooks.ensure_actor_schema()
                    self._actor_schema_ready = True
        inst = snapshot['instance']
        if not inst or inst.get('is_deleted'):
            # Source deletion is the authority. A hidden instance alone must not
            # remove a registered version that other cases may still use.
            deleted_definition = bool(inst and inst.get('is_deleted') and not self.repo.get_proc_def(
                inst['proc_def_id'], self.tenant_id, version=inst['proc_def_version']))
            self._confirmed_projection(DELETE_INSTANCE_Q,dict(id=pid,tenant=self.tenant_id,revision=snapshot['revision'],
                                                               delete_definition=deleted_definition))
            return
        if inst['tenant_id'] != self.tenant_id:
            raise ValueError('projection tenant mismatch')
        defn = self.definition_for(inst)
        process_node = defn.raw.get('ontologyRef')
        items = snapshot['items']
        v = engine.variables(inst)
        projection, node_id = definition_projection(defn, inst["tenant_id"])
        actor_ids = {b.get('endpoint') for b in inst.get('role_bindings') or [] if b.get('endpoint')}
        from .agents_store import csv_list
        actor_ids.update(actor for w in items for actor in csv_list(w.get('user_id')))
        users = self.repo.list_users(sorted(actor_ids), self.tenant_id) if actor_ids else []
        actors = [dict(graph_id=scoped('execution-actor', self.tenant_id, user['id']),
                       source_id=user['id'], username=user.get('username') or user['id'],
                       kind='Agent' if user.get('is_agent') else 'User')
                  for user in users if not str(user.get('id', '')).startswith('role:')
                  and (not user.get('is_agent') or (user.get('agent_type') or 'agent') != 'system')]
        params=dict(**projection, actors=actors, revision=snapshot["revision"], id=inst["proc_inst_id"], name=inst.get("proc_inst_name"), status=inst["status"],
                                 start=inst.get("start_date"), end=inst.get("end_date"), end_event=inst.get("end_event"),
                                 current=inst.get("current_activity_ids") or [], version=inst.get("proc_def_version"),
                                 asset=v.get("asset"), incident=v.get("incident"), process=process_node,
                                 tenant=inst.get("tenant_id") or self.tenant_id,
                                 generation=inst.get('rework_generation') or 0,
                                 bindings=[{"role": b.get("name"), "endpoint": b.get("endpoint")} for b in inst.get("role_bindings") or []],
                                 items=[{"id": w["id"], "activity": w["activity_id"], "target": node_id(w["activity_id"]), "name": w.get("activity_name"), "status": w["status"],
                                         "tool": w.get("tool"), "agent_mode": w.get("agent_mode"), "orch": w.get("agent_orch"),
                                         "draft_status": w.get("draft_status"), "retry": w.get("retry") or 0, "rework": w.get("rework_count") or 0,
                                         "generation": w.get('generation') or 0, "request_id": w.get('rework_request_id'), "supersedes": w.get('supersedes_id'),
                                         "duration": w.get("duration"), "performers": list(dict.fromkeys(csv_list(w.get("user_id")))), "start": w.get("start_date"),
                                         "end": w.get("end_date"), "due": w.get("due_date")} for w in items])
        self._confirmed_projection(INSTANCE_Q,params)

    def _confirmed_projection(self,query,params):
        params['payload_hash']=projection_digest({k:v for k,v in params.items() if k!='revision'})
        rows=self.hooks.record_cypher(query,**params)
        require_projection_receipt(rows,params['id'],params['revision'],params['payload_hash'])




#: 승인한 내용을 바깥에 보내는 단계 — 멈추면 「승인한 내용 그대로 다시 보내기」로 이어 간다. 업무 시스템은 같은 판단의 같은 거래를 한 번만 받고
#: (ent.exec_skill), 정비 복구 · 설비 명령은 이미 했으면 다시 하지 않으며, MCP 쓰기는 됐는지 모르면 다시 보내지 않는다(_unconfirmed_effect)
RESEND_TOOLS = (COMMAND_STEP, "enterprise:WO_CREATE", effect_parts.PR_TOOL, effect_parts.GR_TOOL, effect_parts.RESTORE_TOOL, effect_parts.MCP_TOOL)
#: 마지막 실패의 회복 길(_fail 이 사건 기록 data.recovery 에 적는다) 가운데 사람이 그 단계 하나를 다시 할 수 있는 둘
RESEND, STEP_RETRY = 'approved_resend', 'step_retry'


def resend_path(activity: dict, values: dict) -> str:
    """시스템 단계가 멈췄을 때 그 단계 하나를 다시 하는 길 — 판정은 여기 한 곳이다. 엔진이 멈출 때(_fail) 이것으로 회복 길을 적고, 까닭 문장 · 화면의
    행동(attention) · 다시 하기 요청(retry_effect_step)이 그 기록을 따른다. 승인한 내용을 바깥에 보내는 단계면 RESEND, 보낼 승인이 없는 단계(효과 확인 ·
    읽기 확인 · 기다림 …, 승인 앞의 읽기 확인 포함)면 STEP_RETRY. 전에는 정비 요청과 MCP 호출만 다시 보낼 수 있어, 발주 · 입고 확인 · 정비 수행이 멈추면
    안내가 권하는 [다시 수행]도 막혀 남는 것이 [닫기]뿐이었다."""
    if activity.get('tool') in RESEND_TOOLS and not effect_parts.is_read_check(activity) and values.get('approved_by'):
        return RESEND
    return STEP_RETRY


def failure_kind(err: Exception) -> str:
    """바깥에 닿지 못했나(unreachable — 잠시 뒤 다시 하면 풀릴 수 있다), 바깥이 거절했나(refused — 다시 보내도 같은 답), 까닭을 모르나(unknown)."""
    seen = err
    while seen is not None:                       # 사람 말로 바꿔 올린 예외도 뿌리는 연결 오류일 수 있다
        if isinstance(seen, ServiceRefused):
            return 'unreachable' if seen.unreachable else 'refused'
        if isinstance(seen, (OSError, SourceUnavailable)) or isinstance(seen, _connection_errors()):
            return 'unreachable'
        seen = seen.__cause__
    if isinstance(err, ServiceExecutionError):
        if err.result.get('unreachable') is True or err.result.get('error_kind') in ('down', 'unreachable', 'timeout'):
            return 'unreachable'
        if err.result.get('unreachable') is False or err.result.get('status') == 'refused' or err.result.get('error_kind') in MCP_REFUSED:
            return 'refused'
    return 'unknown'


#: MCP 호출이 서버에 닿기 전 · 닿은 뒤 「이 요청은 안 된다」로 끝난 갈래(mcp_check 의 error_kind) — 설정 · 입력을 고치기 전에는 다시 해도 같다
MCP_REFUSED = ('config', 'secret', 'auth', 'input', 'input_schema', 'no_tool', 'not_read_only')


def _connection_errors() -> tuple:
    from hydcommon.pg import TRANSIENT             # 업무 DB · 시계열 DB 의 일시 장애 기준은 그 한 곳
    from neo4j.exceptions import ServiceUnavailable, SessionExpired
    return (*TRANSIENT, ServiceUnavailable, SessionExpired)


def last_recovery(events) -> dict:
    """작업마다 마지막 실패 기록(error · task_deferred)의 회복 길 {작업 id: 회복 길(없으면 None)}. events 는 오래된 것부터."""
    return {e['todo_id']: e['data'].get('recovery') for e in events
            if e.get('todo_id') and e.get('event_type') in ('error', 'task_deferred') and isinstance(e.get('data'), dict)}


def delivered_approval(approvals, decision_id: str) -> dict | None:
    """이 판단의 마지막 승인 기록(승인 원문 — 같은 내용 다시 보내기가 이것으로 누가 다시 보낼 수 있는지 본다). 없으면 None."""
    return next((a for a in reversed(approvals) if a['status'] == 'DELIVERED' and a['decision_id'] == decision_id), None)


def resend_role(values: dict, approvals) -> str | None:
    """「승인한 내용 그대로 다시 보내기」를 요청할 역할 = 그 승인을 한 역할(화면은 이 값을 읽기 전용으로 보이고 그대로 보낸다)."""
    approval = delivered_approval(approvals, values['decision_id']) if values.get('decision_id') else None
    return approval['payload'].get('role') if approval else values.get('approved_role')


STUCK_ACTIONS = {'deferred': ['reassess', 'close'], 'failed': ['rework', 'close'], 'cancelled': ['rework', 'close'], 'pending': ['rework', 'close']}
STUCK_LABELS = {'deferred': 'AI가 판단을 보류함', 'failed': 'AI 실행이 실패함', 'cancelled': 'AI 실행을 취소함', 'pending': '단계가 멈춤'}
#: 멈춘 까닭 문장이 권하는 행동 — 화면의 단추 이름 그대로. 여기에 없는 행동은 문장이 말하지 않는다
ACTION_WORDS_KO = {'effect_retry': '[같은 내용 다시 전달]을 누르세요', 'step_retry': '[이 단계 다시 하기]를 누르세요',
                   'rework': '[다시 수행]으로 새 판단을 받으세요', 'reassess': '[다시 평가]를 누르세요'}


def stuck_actions(wi: dict, recovery: str | None) -> list[str]:
    """멈춘 단계에서 실제로 되는 행동만. 시스템 단계 하나만 [다시 수행]하는 것은 늘 막히므로(경보로 열린 처리 건은 새 판단부터 다시 한다) 넣지 않는다 —
    승인 뒤 조건이 바뀌어 멈춘 때만 판단 단계부터 다시 수행한다."""
    if not wi.get('agent_orch'):                       # 사람 단계(조건이 안 맞아 멈춤)는 닫지 않는다 — 다시 수행만
        return ['rework']
    if wi.get('agent_orch') != engine.PROCESS_ORCH:
        return list(STUCK_ACTIONS[InstanceRuntime.stuck(wi) or 'pending'])
    return {RESEND: ['effect_retry', 'close'], STEP_RETRY: ['step_retry', 'close'], 'new_judgment_and_consent': ['rework', 'close']}.get(recovery, ['close'])


def attention(inst: dict, items: list[dict], approvals: list[dict] = (), events: list[dict] = ()) -> dict | None:
    """H-10: 진행 중인 처리 건이 사람의 조치를 기다리며 멈췄는가 — 멈춘 단계마다 종류 · 까닭(마지막 오류 기록의 학생 문장) · 할 수 있는 일
    (rework 다시 수행 · reassess 다시 평가 · close 닫기 · effect_retry 승인한 내용 그대로 다시 보내기 · step_retry 이 단계 다시 하기 · approval_retry ·
    approval_discard). 멈춘 것이 없으면 None. 실패 · 거절 · 보류는 처리 건을 자동으로 닫지 않는다 — 화면이 「진행 중」 대신 이 상태를 보이고 사람이
    고른다(시한 없음)."""
    if inst.get('status') != 'RUNNING':
        return None
    friendly = {}
    for e in events:
        if e.get('todo_id') and e.get('event_type') in ('error', 'task_deferred') and isinstance(e.get('data'), dict):
            friendly[e['todo_id']] = e['data'].get('friendly') or e['data'].get('message') or friendly.get(e['todo_id'])
    recovery = last_recovery(events)
    heir = (inst.get('flow_state') or {}).get('taken_over')       # 같은 경보를 이어받은 새 처리 건 — 여기서 다시 하면 같은 조치가 겹칠 수 있다
    steps = []
    for w in items:
        kind = InstanceRuntime.stuck(w)
        if kind is None or w.get('tool') is None:          # 이벤트(타이머) 행은 단계가 아니다
            continue
        actions = stuck_actions(w, recovery.get(w['id']))
        step = {'workitem': w['id'], 'activity': w['activity_id'], 'name': w.get('activity_name') or w['activity_id'], 'kind': kind,
                'label': STUCK_LABELS[kind], 'reason': friendly.get(w['id']) or _log_tail(w), 'actions': actions}
        if heir and actions[0] == 'effect_retry':
            step['reason'] = (f"{(step['reason'] or '').rstrip()} 같은 경보는 「{heir['name']}」 흐름의 새 처리 건이 이어받았습니다. 다시 보내면 같은 조치가 두 번 나갈 수 "
                              "있으니, 그 처리 건을 먼저 보고 필요 없으면 [단계 닫기]로 닫으세요").strip()
        if actions[0] in ('effect_retry', 'step_retry'):
            step['retry_role'] = resend_role(engine.variables(inst), approvals) if actions[0] == 'effect_retry' else None
        steps.append(step)
    for a in approvals:
        if a.get('status') == 'FAILED':
            reviewed = (a.get('history') or [{}])[-1].get('kind') == 'review_required'      # 조건이 바뀐 승인은 다시 처리할 수 없다 — 새 판단부터
            steps.append({'workitem': a['todo_id'], 'activity': None, 'name': '승인', 'kind': 'approval_failed', 'label': '승인을 처리하지 못함',
                          'reason': a.get('error'), 'actions': ['rework', 'approval_discard'] if reviewed else ['approval_retry', 'approval_discard']})
    if not steps:
        return None
    return {'state': 'stuck', 'label': '멈춤 — 사람 조치 필요', 'steps': steps}


def _log_tail(w: dict) -> str | None:
    log_text = (w.get('log') or '').strip()
    return log_text[-300:] or None


def result_contracts() -> dict:
    """결과 계약(폼의 contract) → (그 계약의 검사 함수, 거절되면 에이전트 교정 루프로 되돌리는가). 계약 검사를 나눠 주는 곳은 이 표 하나다
    (P2-23 — 전에는 문서 추출 모듈의 검사 함수가 다른 계약의 검사를 대신 불러 모았다). 교정 루프 계약은 에이전트가 같은 세션에서 고쳐 낼 수
    있는 결과(A077), 나머지(교대 인계 · 인수 확인 — 사람 제출)는 거절이 그대로 제출 실패다."""
    from . import ask, handover, legacy_meaning, manual_extraction, manual_golden
    return {CANDIDATES_CONTRACT: (validate_candidates, True),
            manual_extraction.CONTRACT: (manual_extraction.validate_result, True), manual_golden.CONTRACT: (manual_golden.validate_result, True),
            legacy_meaning.CONTRACT: (legacy_meaning.validate_result, True), ask.CONTRACT: (ask.validate_result, True),
            handover.DRAFT: (handover.validate_result, True), handover.SENDER: (handover.validate_result, False),
            handover.RECEIVER: (handover.validate_result, False)}


#: 조치 후보 조회(dec:action-candidates)의 결과 계약 — 정의 파일 forms.candidates.contract 와 같은 값
CANDIDATES_CONTRACT = 'action-candidates-v1'
NO_CANDIDATES = ('조치 후보가 빈 목록입니다 — 결정표가 고른 조치 방법이 없으면 이 단계는 완료가 아니라 보류(그 고장 유형에 쓸 조치 방법 '
                 '지식이 없다는 까닭)로 끝나야 합니다')


def validate_candidates(form, inst, output) -> None:
    """조치 후보 = 결정표가 고른 조치 방법(스킬) id 목록. 빈 목록은 완료가 아니다 — 전에는 빈 목록이 그대로 완료로 지나, 다음 단계(규정 검토)의
    AI 가 「검토할 후보가 입력되지 않았다 · 담당자가 후보 평가를 완료해 제공하라」처럼 학생이 할 수 없는 일을 까닭으로 보류했다(2026-11-23 실측
    A8, HYD-02 펌프 누설 — 진짜 까닭은 그 고장 유형의 조치 방법 지식이 없음). 교정 루프로 돌려보내 판단 엔진의 까닭으로 보류하게 한다."""
    candidates = (output or {}).get('candidates')
    if not isinstance(candidates, list):
        raise ValueError('조치 후보(candidates)는 조치 방법(스킬) id의 목록이어야 합니다')
    if not candidates:
        raise ValueError(NO_CANDIDATES)
    bad = [c for c in candidates if not isinstance(c, str) or not c.strip()]
    if bad:
        raise ValueError(f'조치 후보의 각 항목은 조치 방법(스킬) id 글이어야 합니다 — 맞지 않는 항목 {bad[:3]!r}')
    twice = sorted({c for c in candidates if candidates.count(c) > 1})
    if twice:
        raise ValueError(f'같은 조치 후보를 두 번 적었습니다: {", ".join(twice)} — 한 번씩만 적으세요')


#: 처리 건 값 → (판단 기록 origin 의 칸, 사람 말)
DECISION_CAUSE ={"cause": ("cause", "원인"), "failure_mode": ("failureMode", "고장 유형")}


def decision_cause_gaps(values: dict, output: dict, decision: dict, writable) -> tuple[list[tuple], list[tuple]]:
    """처리 건이 말하는 원인 · 고장 유형은 이 단계가 등록한 판단의 원인(판단 엔진이 진단 지식으로 받은 값 — origin.cause · failureMode)이다.
    그 값이 판단과 다른 칸 [(처리 건 값 이름, 사람 말, 지금 값, 판단의 값)]을 둘로 나눠 돌려준다:
      * 이 단계가 낼 수 있는 칸(writable — 단계의 outputData): 결과에 적은 값이, 결과에 없으면 앞서 남은 처리 건 값이 다르다 — 에이전트가 판단의
        값을 결과에 적어 고쳐 낼 수 있다(교정 루프).
      * 이 단계가 낼 수 없는 칸: 앞 단계 · 이전 세대가 정한 값이 다르다 — 판단 엔진은 판단을 등록할 때 지금 값으로 다시 진단한 1순위 원인을 쓰므로
        (dmn-mcp submit_decision) 앞 단계가 진단한 뒤 설비 값이 바뀌었거나 이 단계만 다시 수행하면 원인이 달라진다. 이 단계는 고칠 수 없다.
    전에는 AI 가 결과 칸에 옮겨 적은 원인이 판단과 달라도 그대로 처리 건 값 · 지표(kpi 의 판정 원인) · 화면의 원인이 됐고(2026-11-22 탐사 N1),
    고친 뒤에도 두 경우 모두 같은 거절이 교정 루프 밖에서 세 번 재시도된 뒤 「판단을 등록할 때 쓴 원인을 결과에 그대로 적으세요」로 멈췄다 — 결과에
    원인 칸이 없는 단계(조치 후보 정리)는 따를 수 없는 말이었다. 견줄 것이 없는 때는 원인을 정하지 않은 판단(구매 부품 경로)과, 결과에 그 칸이 없고
    처리 건에도 값이 없을 때뿐이다. 결과에 적은 칸은 비운 값(null · 빈 글)도 처리 건 값이 되므로(engine.process_submitted) 판단과 견준다 — 전에는
    비운 값을 견줄 것이 없다고 건너뛰어, 결과에 cause: null 을 적으면 대조 없이 처리 건의 원인이 지워졌다."""
    origin = decision.get("origin") or {}
    mine, earlier = [], []
    for key, (field, label) in DECISION_CAUSE.items():
        want = origin.get(field)
        if not want:
            continue
        written = key in output and key in writable                 # 이 단계가 처리 건 값으로 내는 칸(outputData)에 적은 값
        have = output[key] if written else values.get(key)
        if (written or have) and have != want:
            (mine if key in writable else earlier).append((key, label, have, want))
    return mine, earlier


def _cause_text(value) -> str:
    return "(비움)" if value is None or (isinstance(value, str) and not value.strip()) else str(value)


def cause_correction(decision: dict, gaps: list[tuple]) -> str:
    """교정 루프로 에이전트에게 돌려보내는 까닭 — 무엇이 다르고 무엇을 적어 다시 낼지(같은 판단 id 그대로)."""
    wrong = "; ".join(f"{label} {_cause_text(have)} — 판단은 {want}" for _, label, have, want in gaps)
    write = ", ".join(f"{key} = {want}" for key, _, _, want in gaps)
    return (f"결과의 원인이 이 단계가 등록한 판단 {decision.get('id')}의 원인과 다릅니다({wrong}) — 판단을 다시 등록하지 말고, 결과에 그 판단의 "
            f"값({write})을 그대로 적어 같은 decision_id로 다시 제출하세요")


def cause_changed(defn: engine.Definition, inst: dict, decision: dict, gaps: list[tuple]) -> StepNeedsPerson:
    """이 단계가 고칠 수 없는 원인 차이 — 그 값을 정한 단계(variable_sources)부터 다시 하라는 사람 몫의 멈춤."""
    sources = inst.get("variable_sources") or {}
    makers = []
    for key, *_ in gaps:
        src = sources.get(key) or {}
        activity = (defn.activities.get(src.get("activity")) or {}) if src.get("kind") == "workitem" else {}
        makers.append(f"「{activity.get('name') or src.get('activity')}」" if activity or src.get("activity") else None)
    wrong = "; ".join(f"{label}: 앞 단계는 {have}, 이 판단은 {want}" for _, label, have, want in gaps)
    reason = (f"이 단계의 판단이 찾은 원인이 앞 단계가 정한 원인과 다릅니다({wrong}). 판단을 낼 때 지금 설비 값으로 원인을 다시 진단하므로, 그 사이 "
              "설비 값이 바뀌면 원인이 달라집니다")
    named = list(dict.fromkeys(m for m in makers if m))
    if named and all(makers):
        step = " · ".join(named)
        then = (f"{step} 단계부터 [다시 수행]해 지금 값으로 원인을 다시 정하세요. 이 단계만 다시 수행하면 같은 까닭으로 멈춥니다. "
                "더 진행할 수 없으면 [단계 닫기]로 닫으세요")
    else:
        then = "이 처리 건에는 원인을 다시 정할 단계가 없습니다. [단계 닫기]로 닫고 새 처리 건으로 다시 시작하세요"
    return StepNeedsPerson(reason, then)


def incident_card(decision: dict) -> dict:
    """사건 카드 = 이 처리 건이 등록한 판단 기록이 정한 원인. 센서 진단으로 원인을 정한 판단이면 판단 엔진이 등록할 때 다시 한 진단(origin.diagnosis
    — 원인 순위 · 근거 판정 · 인용, dmn-mcp _submitted_diagnosis)을 싣고 topCause 가 그 1순위 원인이다(그래프 투영의 진단 원인 — case_projection).
    다른 길(정기 정비로 막는 원인 · 부품이 고치는 원인 · 구매 부품)로 정한 판단에는 센서로 진단한 원인이 없어 topCause 를 비우고 그 길과 원인만
    적는다. 전에는 AI 가 결과 칸에 옮겨 적은 가이드 카드(guide_card)가 사건 카드가 됐다 — 서버가 대조하지 않은 글이었다(2026-11-22 탐사 N1)."""
    origin = decision.get("origin") or {}
    dx = origin.get("diagnosis")
    card = {"source": "decision", "decision": decision.get("id"), "cause_route": origin.get("cause_route"),
            "cause": origin.get("cause"), "failure_mode": origin.get("failureMode")}
    if not isinstance(dx, dict):
        return dict(card, topCause=None, failureMode=None, causes=[], citations=[], evidence_status=None,
                    summary="센서 값으로 진단한 원인이 없는 판단입니다")
    return dict(card, topCause=dx["top_cause"], failureMode=dx["failure_mode"], causes=dx["causes"], citations=dx.get("citations") or [],
                evidence_status=dx.get("evidence_status"), summary=dx.get("summary"))


def check_result(form: dict, inst: dict, output) -> None:
    """폼의 결과 계약 검사(있으면). 실패는 그 계약의 ValueError."""
    check = result_contracts().get((form or {}).get('contract'))
    if check is not None:
        check[0](form, inst, output)


_HANGUL = re.compile('[가-힣]')


def failure_reason(err: Exception) -> str:
    """단계가 실패한 까닭 한 마디(무엇이 왜 안 됐는가 — 할 일은 뺀다). 화면이 읽을 말이 없는 내부 오류는 그렇게 말한다."""
    detail = (err.result.get('error') or err.result.get('detail')) if isinstance(err, ServiceExecutionError) else None
    text = str(detail or err).strip().rstrip('.')
    return text[:240] if _HANGUL.search(text) else '처리하다 내부 오류가 났습니다'


def stuck_because(events: list[dict]) -> str | None:
    """멈춘 단계의 까닭 한 마디 — 그 단계의 마지막 실패 · 보류 기록(엔진은 reason, 워커는 학생 문장 friendly)에서 읽는다. 기록이 없으면 None."""
    last = next((e['data'] for e in reversed(events) if e.get('event_type') in ('error', 'task_deferred') and isinstance(e.get('data'), dict)), {})
    text = last.get('reason') or last.get('friendly') or last.get('message')
    return str(text).strip().rstrip('.') if text else None


def stuck_kind(wi: dict) -> str | None:
    """사람 조치를 기다리는 단계의 종류 — 멈춘 단계(InstanceRuntime.stuck)거나, 승인을 처리하지 못했다(저장소가 표시해 준다 — procdb.STUCK)."""
    return InstanceRuntime.stuck(wi) or ('approval_failed' if wi.get('approval_failed') else None)


def failure_sentence(wi: dict, err: Exception, retry: int, *, stopped: bool, actions: list[str] = (), review_required: bool = False,
                     effect_review: bool = False, wait_s: float | None = None, unreachable: bool = False) -> str:
    """A-06: 엔진이 단계 실패를 기록할 때 함께 남기는 학생용 문장(무엇이 · 왜 · 다음에 무엇을). 화면은 이 문장을 그대로 보인다 —
    영문 내부 예외(raw_error)는 펼쳐 보기 칸에만 남는다. 다음에 할 일은 실제로 되는 행동(stuck_actions)에서 만든다 — 눌러도 되지 않는 단추를 권하지 않는다."""
    name = wi.get('activity_name') or wi.get('activity_id') or '시스템'
    reason = failure_reason(err)
    if isinstance(err, CommandNotSent):       # 다시 보내지 않는다 — 다음 처리는 그 결과를 적는 것뿐이다
        return f"「{name}」: {reason}"
    head = f"「{name}」 단계가 멈췄습니다. "
    if isinstance(err, StepNeedsPerson):      # 다시 해도 같은 까닭 — 재시도 횟수가 아니라 사람이 할 일을 말한다
        return f"{head}{reason}. {err.then}"
    if review_required:
        return f"{head}승인한 뒤 조건이 바뀌어 그대로 실행하지 않았습니다({reason}). 판단 단계부터 [다시 수행]해 새 판단으로 승인하세요"
    if effect_review:
        return f"{head}앞서 보낸 요청이 바깥 시스템에서 처리됐는지 알 수 없어 다시 보내지 않았습니다. 바깥 시스템에서 확인한 뒤 [단계 닫기]로 닫으세요"
    if isinstance(err, ServiceLoopLimit):
        return f"{head}시스템 단계가 사람을 거치지 않고 계속 되풀이됩니다. [단계 닫기]로 닫고, 흐름에서 되풀이를 끝내는 조건을 확인하세요"
    if stopped:
        first = next((ACTION_WORDS_KO[a] for a in actions if a in ACTION_WORDS_KO), None)
        fix = "연결이 돌아온 뒤 " if unreachable else "까닭을 해결한 뒤 "
        todo = (f"{fix}{first}" + (". 더 진행할 수 없으면 [단계 닫기]로 닫으세요" if 'close' in actions else "")) if first else CLOSE_STEP.rstrip('.')
        return f"{head}{reason}. {todo}"
    when = f"{wait_s:g}초 뒤" if wait_s else "잠시 뒤"
    return f"「{name}」 단계를 아직 하지 못했습니다. {reason}. {when} 다시 합니다({retry}번째)"


def format_execution(rows: list[dict]) -> dict | None:
    """Flatten the EXECUTION_Q row into {instance, process, bindings, workitems[]} — None when the graph has no projection yet."""
    if not rows or not rows[0].get("instance"):
        return None
    r = rows[0]
    items = [it for it in (r.get("items") or []) if it and it.get("workitem")]
    grouped = {}
    for it in items:
        wid = it['workitem']['id']
        entry = grouped.setdefault(wid, {**it['workitem'], 'executes': it.get('task'),
            'executes_name': it.get('task_name'), 'executes_type': it.get('task_type'), '_performers': []})
        if it.get('performer') and it['performer'] not in entry['_performers']:
            entry['_performers'].append(it['performer'])
    workitems = []
    for entry in grouped.values():
        performers = entry.pop('_performers')
        entry['assigned_to'] = ','.join(performers) if performers else None
        entry['assigned_kind'] = 'multi' if len(performers) > 1 else 'single' if performers else None
        workitems.append(entry)
    result = {"instance": r["instance"], "process": {"id": r.get("process"), "name": r.get("process_name"), "version": r.get("version")},
            "asset": r.get("asset"), "incident": r.get("incident"),
            "bindings": [b for b in (r.get("bindings") or []) if b], "workitems": workitems}
    result["warnings"] = r.get("warnings") or []
    result["definition"] = {"id": r.get("definition_id"), "version": r.get("version"), "graph_id": r.get("version_node")}
    return result


def _commands_of(opt: dict, fan_pct: float | None, load_pct: float | None) -> list[dict]:
    """The chosen SOP skill's PLC commands as action.cmd items (the approving person may adjust fan/load within the card's range)."""
    out = []
    for a in opt.get("actions") or []:
        if a.get("kind") != "command":
            continue
        item = {"code": a["code"]}
        if a.get("param"):
            v = a.get("value")
            if a["param"] == "fan_pct" and fan_pct is not None:
                v = fan_pct
            if a["param"] == "load_pct" and load_pct is not None:
                v = load_pct
            item[a["param"]] = v
        out.append(item)
    return out
