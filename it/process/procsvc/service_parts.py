"""C2 (확정 TODO C) 승인 뒤 실행 부품의 처리기 — InstanceRuntime 에 섞는다(effect_parts 는 순수 계약, 여기는 실행).

모든 처리기는 _run_service 가 그 처리 건의 전이 잠금 안에서 부른다(행은 SUBMITTED, consumer '<engine>:service').
  * 끝나면 self.submit(…, by="process") 로 결과를 내고 흐름이 다음으로 간다.
  * 기다리는 부품(시간 대기 · 입고 확인 · 재관측)은 첫 실행에 끝 시각을 행의 draft · due_date 에 저장하고 SUBMITTED 로 둔다.
    폴링(reconcile_services → procdb.waiting_services)은 끝 시각이 지난 행만 다시 부르고 그때 제출한다. 재시작해도 저장한 시각을 쓴다.
  * 시각은 모두 런타임의 주입 시계(self._now)에서 온다.
  * 실패는 instances._fail 이 다룬다: 바깥에 닿지 못했으면 쉬는 시간을 늘려 가며 다시 하고, 거절 · 사람이 볼 일(StepNeedsPerson)이면 바로 멈춘다.
    승인 뒤 MCP 쓰기가 됐는지 모르면 다시 보내지 않는다.
  * 바깥 효과(MCP 쓰기 · ERP 발주 · 입고 · 정비 모사)는 처리 건에 사람 승인(approved_by)이 있어야 실행한다(등록 검사에 더한 이중 확인).
    업무 쪽 멱등 키(decision + skill)와 지원하는 MCP의 idempotency_key(처리 건:작업)를 쓴다. 미지원·응답 불명은 재실행을 멈춘다.
"""
from __future__ import annotations

from hydcommon.words import particle
import json
import logging
import uuid
from copy import deepcopy

from . import decisions, engine, effect_parts, inbox
from . import definition as incident_def
from .step_errors import CLOSE_STEP, ServiceExecutionError, StepNeedsPerson

log = logging.getLogger("process.service_parts")

REOBSERVE_MAX_EXTENSIONS = incident_def.REOBSERVE_MAX_EXTENSIONS


class ServicePartsRuntime:
    """InstanceRuntime 의 섞음(mixin). self.repo · self.hooks · self.time_scale · self.submit · self._after_commit 을 쓴다."""

    def _service_handlers(self) -> dict:
        return {effect_parts.MCP_TOOL: self._run_mcp_call, effect_parts.PR_TOOL: self._run_purchase_order,
                effect_parts.WAIT_TOOL: self._run_wait, effect_parts.RESTORE_TOOL: self._run_maintenance,
                effect_parts.GR_TOOL: self._run_goods_receipt, effect_parts.TEST_RUN_TOOL: self._run_test_run,
                effect_parts.REPORT_TOOL: self._run_report}

    # ---------------------------------------------------------------- 공통
    def _activity_of(self, wi: dict) -> dict:
        return self.definition_for_workitem(wi).activities.get(wi["activity_id"]) or {}

    @staticmethod
    def _state(wi: dict) -> dict:
        return deepcopy(wi["draft"]) if isinstance(wi.get("draft"), dict) else {}

    def _save_state(self, wi: dict, **changes) -> dict:
        state = self._state(wi)
        state.update(changes)
        wi["draft"] = state
        self.repo.update_workitem(wi)
        return state

    def _event(self, wi: dict, job: str, name: str, data: dict, *, event_type: str = "task_working", crew: str = "result") -> None:
        row = {"job_id": job, "todo_id": wi["id"], "proc_inst_id": wi["proc_inst_id"], "crew_type": crew, "event_type": event_type,
               "id": str(uuid.uuid4()), "data": dict(data, name=name)}
        context = getattr(self._local, "service_progress_context", None)
        if crew == "tool" and context is not None:
            from .service_progress import owner_hash
            row["data"].update(system_observation=True, attempt_id=context["attempt_id"], owner_claim_hash=owner_hash(context["consumer"]))
            self.repo.record_service_progress(self.tenant_id, wi["proc_inst_id"], wi["id"], context["consumer"], [row])
            context["observed"] = True
            if data.get('tool_use_id') not in context.setdefault('tool_use_ids', []):
                context['tool_use_ids'].append(data.get('tool_use_id'))
            return  # Durable observations are not replayed as failed business writes.
        self.repo.record_events([row])
        trace = getattr(self._local, "service_trace", None)
        if crew == "tool" and trace is not None:      # 이 시도가 실패해 전이가 되돌려져도 무엇을 불렀고 무엇이 돌아왔는지 남긴다
            trace.append(deepcopy(row))

    def _recover_service_progress(self, wi):
        """A recovered committed claim cannot promise a crashed call's outcome."""
        rows = self.repo.list_events(todo_id=wi['id'], limit=None)
        finished = {r.get('data', {}).get('tool_use_id') for r in rows if r.get('event_type') == 'tool_usage_finished'}
        from .service_progress import owner_hash
        for start in rows:
            data = start.get('data') or {}
            if (start.get('event_type') != 'tool_usage_started' or not data.get('system_observation')
                    or not data.get('tool_use_id') or data['tool_use_id'] in finished):
                continue
            row = {'id': str(uuid.uuid4()), 'job_id': start['job_id'], 'todo_id': wi['id'],
                   'proc_inst_id': wi['proc_inst_id'], 'crew_type': 'tool', 'event_type': 'tool_usage_finished',
                   'data': {'name': '이전 도구 호출의 응답을 확인하지 못했습니다',
                            'content': '처리가 도중에 끊겨 이전 호출의 응답을 받지 못했습니다. 바깥 시스템에서는 실행됐을 수 있습니다.',
                            'output': '이전 호출의 응답을 받지 못했습니다.', 'is_error': True,
                            'response_unconfirmed': True, 'interrupted': True, 'system_observation': True,
                            'attempt_id': data['attempt_id'], 'tool_use_id': data['tool_use_id'],
                            'owner_claim_hash': owner_hash(wi['consumer']),
                            'original_owner_claim_hash': data.get('owner_claim_hash')}}
            self.repo.record_service_progress(self.tenant_id, wi['proc_inst_id'], wi['id'], wi['consumer'], [row])
            finished.add(data['tool_use_id'])

    def _close_service_progress(self, context, outcome):
        if not context or not context.get("observed"):
            return
        wi = context["workitem"]
        committed = outcome == "committed"
        row = {"id": str(uuid.uuid4()), "job_id": "SYSTEM_ATTEMPT_COMMITTED" if committed else "SYSTEM_ATTEMPT_ROLLED_BACK",
               "todo_id": wi["id"], "proc_inst_id": wi["proc_inst_id"], "crew_type": "result", "event_type": "task_working",
               "data": {"name": "도구 응답을 처리 건에 반영했습니다" if committed else "이번 시도의 처리를 확정하지 못했습니다",
                        "content": "도구가 답한 것과 처리 건에 저장한 것을 따로 기록합니다. 바깥 시스템에서 이미 실행된 것은 되돌리지 않습니다.",
                        "system_observation": True, "attempt_id": context["attempt_id"], "transaction_outcome": outcome,
                        "tool_use_ids": context.get('tool_use_ids', []),
                        "attempt_failed": not committed}}
        self.repo.record_service_progress(self.tenant_id, wi["proc_inst_id"], wi["id"], context["consumer"], [row])

    def _unconfirmed_effect(self, wi):
        """A local rollback does not roll back an external write.
        「승인 뒤 MCP 호출」을 시작했는데 그 시도가 커밋되지 않았고 서버가 같은 호출을 알아볼 열쇠(idempotency)도 없으면, 쓰기가 됐는지 알 수 없다 —
        자동 재시도를 멈추고 사람이 외부 결과를 확인하게 한다. 쓰기 요청을 서버에 보내지 않은 것이 확실한 실패(not_sent — 등록 없는 서버 · 꺼진
        서버 · 없는 도구 · 맞지 않는 입력)는 여기에 들지 않는다: 전에는 지워진 서버를 가리키는 단계가 「앞선 외부 쓰기가 됐는지 확인되지
        않아」로 멈춰, 아무것도 보내지 않았는데 외부 결과를 확인하라고 했다(진짜 까닭 「도구 서버가 등록되어 있지 않습니다」가 가려졌다)."""
        rows = self.repo.list_events(todo_id=wi['id'], limit=None)
        committed = {r.get('data', {}).get('attempt_id') for r in rows
                     if r.get('job_id') == 'SYSTEM_ATTEMPT_COMMITTED'}
        finishes = {r.get('data', {}).get('tool_use_id'): r.get('data', {})
                    for r in rows if r.get('event_type') == 'tool_usage_finished'}
        for row in rows:
            data = row.get('data') or {}
            if (row.get('job_id') == 'MCP_EFFECT_CALL'
                    and row.get('event_type') == 'tool_usage_started'
                    and data.get('attempt_id') not in committed
                    and finishes.get(data.get('tool_use_id'), {}).get('idempotent') is not True
                    and finishes.get(data.get('tool_use_id'), {}).get('not_sent') is not True):
                return True
        return False

    def _nothing_sent(self, wi) -> bool:
        """이 「승인 뒤 MCP 호출」 단계의 모든 시도가 쓰기 요청을 서버에 보내지 않고 끝났는가(시도 기록이 없어도 참 — 부르기 전에 멈췄다).
        한 번이라도 보냈거나 보냈는지 모르면 거짓. 다시 수행(rework_runtime)이 「바깥에 낸 일이 없는 단계」를 가르는 데 쓴다."""
        rows = self.repo.list_events(todo_id=wi['id'], limit=None)
        finishes = {r.get('data', {}).get('tool_use_id'): r.get('data', {})
                    for r in rows if r.get('event_type') == 'tool_usage_finished'}
        return all(finishes.get((r.get('data') or {}).get('tool_use_id'), {}).get('not_sent') is True
                   for r in rows if r.get('job_id') == 'MCP_EFFECT_CALL' and r.get('event_type') == 'tool_usage_started')

    def _keep_failed_attempt_record(self) -> None:
        """실패한 시도의 기록을 전이를 되돌린 뒤 따로 남긴다 — 사건 기록과 감사 기록은 상태가 아니라 일지다
        (ProcessGPT processgpt_agent_sdk database.record_events_bulk 도 상태 변경과 따로 남긴다). 상태 변경은 되돌린 그대로 둔다.
          * 도구 호출 사건(서버.도구 · 입력 · 출력/오류) — attempt_failed 표시
          * 감사 기록(MCP_*_FAILED · SKILL_FAILED …, 성공했다면 커밋 뒤 실행됐을 것) — detail 에 attempt_failed
        왜 실패했는지는 이어서 _fail 의 error 사건이 남긴다. 성공한 시도는 이 길을 타지 않아 두 번 남지 않는다."""
        rows = getattr(self._local, "service_trace", None) or []
        if rows:
            self.repo.record_events([dict(r, data=dict(r["data"], attempt_failed=True)) for r in rows])
        for args, kwargs in getattr(self._local, "service_audits", None) or []:
            asset, actor, event, detail, *rest = args
            try:
                self.hooks.audit(asset, actor, event, dict(detail or {}, attempt_failed=True), *rest, **kwargs)
            except Exception:  # noqa: BLE001 — 커밋 뒤 효과와 같은 규칙: 감사 저장 실패가 task 실패 처리를 막지 않는다(로그에 남김)
                log.exception("audit of a failed attempt could not be written: %s", event)

    def _require_approval(self, inst: dict, wi: dict) -> dict:
        """사람 승인 뒤에만 하는 단계의 첫머리: 승인했는지 보고, 다음 승인을 거치지 않는 길로 왔으면 여기서 승인이 끝난 것으로 적는다(_begin_execution)."""
        v = engine.variables(inst)
        if not v.get("approved_by"):
            raise StepNeedsPerson("이 단계는 사람이 승인한 뒤에만 합니다. 이 처리 건에는 승인 기록이 없습니다", CLOSE_STEP)
        from hydcommon.execution_scope import require_executable
        require_executable(v.get('chosen_option') or {})
        self._begin_execution(v)
        return v

    def _decision_of(self, inst: dict, v: dict) -> str:
        return v.get("decision_id") or inst["proc_inst_id"]

    def _exec(self, inst: dict, v: dict, item: dict, label: str) -> dict:
        res = self.hooks.exec_enterprise(self._decision_of(inst, v), item)
        self._after_commit(self.hooks.audit, v.get("asset", "-"), "process", "SKILL_EXECUTED" if res.get("ok") else "SKILL_FAILED",
                           {"instance": inst["proc_inst_id"], "code": item.get("code"), "ref": res.get("ref"),
                            "detail": res.get("detail") or res.get("error"), "part": label}, incident=v.get("incident"))
        if res.get("ok") is not True or not isinstance(res.get("ref"), str) or not res["ref"].strip():
            raise ServiceExecutionError(res)
        return res

    # ---------------------------------------------------------------- 승인 뒤 MCP 호출
    def _run_mcp_call(self, inst: dict, wi: dict, now) -> None:
        """승인 뒤 MCP 호출. G3: extract 가 있으면 결과 JSON 에서 값을 꺼내 함께 낸다(못 꺼내면 이 task 실패 → 정해진 재시도 뒤 PENDING.
        재시도는 다시 부른다 — 읽기는 해가 없고, 쓰기는 같은 idempotency_key 로 부른다). effect: false(읽기 확인)는 승인 없이,
        읽기 판정을 통과한 도구만 부른다."""
        activity = self._activity_of(wi)
        cfg = activity.get("service") or {}
        read_only = effect_parts.is_read_check(activity)
        v = engine.variables(inst) if read_only else self._require_approval(inst, wi)
        extract = cfg.get("extract") or {}
        receipt, result = self._call_mcp(inst, wi, v, cfg, f"{inst['proc_inst_id']}:{wi['id']}", now, read_only=read_only)
        out = {cfg.get("output") or "mcp_receipt": receipt}
        if extract:
            try:
                values = effect_parts.extract_values(extract, result)
            except ValueError as e:
                raise ValueError(f"도구 {cfg['server']}.{cfg['tool']}의 결과에서 값을 꺼내지 못했습니다. {e}") from e
            self._event(wi, "MCP_RESULT_VALUES", "MCP 결과에서 값을 꺼냄", {
                "values": values, "extract": deepcopy(extract),
                "content": ", ".join(f"{k} = {json.dumps(x, ensure_ascii=False)} (경로 {extract[k]['path']})" for k, x in values.items())})
            out.update(values)
        self.submit(wi["id"], out, by="process", now=now)

    def _send_notice(self, inst: dict, wi: dict, values: dict, mail, now) -> dict | None:
        """작업 끝의 메일 공지. 같은 키의 중복 방지 응답이 확인된 경우만 실패 후 자동 재시도한다."""
        spec = effect_parts.notice_spec(mail)
        if spec is None:
            return None
        state = self._state(wi)
        if "notice" in state:
            return state["notice"]
        receipt, _ = self._call_mcp(inst, wi, values, spec, f"{inst['proc_inst_id']}:{wi['id']}:notice", now)
        self._save_state(wi, notice=receipt)
        return receipt

    def _call_mcp(self, inst: dict, wi: dict, v: dict, cfg: dict, key: str, now, *, read_only: bool = False) -> tuple[dict, dict]:
        """(영수증, 도구 결과 — mcp_check.shape_result 모양). read_only 면 읽기 경로(hooks.mcp_read: 호출 직전 읽기 판정)로 부른다."""
        context = dict(v, proc_inst_id=inst["proc_inst_id"], proc_inst_name=inst.get("proc_inst_name"),
                       task_name=wi.get("activity_name"))                     # 이름은 effect_parts.MCP_CONTEXT_VALUES 와 같다(등록 검사가 읽는다)
        try:
            arguments = effect_parts.render(cfg.get("arguments") or {}, context)
        except KeyError as e:
            raise StepNeedsPerson(f"도구에 보낼 값 {e.args[0]}{particle(e.args[0], '이')} 이 처리 건에 없어 보내지 않았습니다",
                                  CLOSE_STEP + " 흐름에서 보낼 값의 이름을 확인하세요") from e
        server, tool = cfg["server"], cfg["tool"]
        use_id = f"{key}:{int(wi.get('retry') or 0)}"
        context = getattr(self._local, "service_progress_context", None)
        if context is not None:
            use_id = f"{key}:{context['attempt_id']}:{int(wi.get('retry') or 0)}"
        raw_tool = f"mcp__{server}__{tool}"
        # 이벤트 본문: HYD 도구 호출 기록(mcp_calls: tool · input · output)과 제품 화면(tool_name · args · result · is_error) 두 이름을 함께 둔다
        job, label = ("MCP_READ_CALL", "읽기 확인 MCP 호출") if read_only else ("MCP_EFFECT_CALL", "승인 뒤 MCP 호출")
        self._event(wi, job, label, {"tool": raw_tool, "tool_name": tool, "tool_use_id": use_id, "input": arguments,
                                                              "args": arguments, "idempotency_key": key}, event_type="tool_usage_started", crew="tool")
        try:
            res = self.hooks.mcp_read(server, tool, arguments) if read_only else self.hooks.mcp_call(server, tool, arguments, key)
        except Exception:
            self._event(wi, job, label + " 호출 실패", {"tool": raw_tool, "tool_name": tool, "tool_use_id": use_id,
                        "output": "도구가 답하지 않았습니다.", "result": "도구가 답하지 않았습니다.",
                        "is_error": True, "attempt_failed": bool(context and context.get('owns_transition')), "error_kind": "invocation_exception"}, event_type="tool_usage_finished", crew="tool")
            raise
        result = res.get("result") or {}
        failed = res.get("status") != "ok" or result.get("is_error")
        self._event(wi, job, label + " 결과", {"tool": raw_tool, "tool_name": tool, "tool_use_id": use_id, "output": result.get("text") or res.get("error"),
                                                                  "result": result.get("text") or res.get("error"), "idempotent": res.get("idempotent") is True,
                                                                  # 쓰기 요청을 서버에 보내지 않았다(mcp_check.call_effect 의 sent · instance_mode._runtime_server) — _unconfirmed_effect 가 읽는다
                                                                  "not_sent": (not read_only) and res.get("sent") is False,
                                                                  "is_error": bool(failed), "attempt_failed": bool(failed and context and context.get('owns_transition'))}, event_type="tool_usage_finished", crew="tool")
        self._after_commit(self.hooks.audit, v.get("asset", "-"), "process", ("MCP_READ_FAILED" if failed else "MCP_READ_CALLED") if read_only else ("MCP_EFFECT_FAILED" if failed else "MCP_EFFECT_CALLED"),
                           {"instance": inst["proc_inst_id"], "server": server, "tool": tool, "idempotency_key": key,
                            "error": res.get("error")}, incident=v.get("incident"))
        if failed:
            raise ServiceExecutionError({"error": res.get("error") or (result.get("text") or "")[:300] or "MCP 도구가 오류를 돌려줬습니다",
                                         "server": server, "tool": tool, "status": res.get("status"), "error_kind": res.get("error_kind")})
        receipt = {"server": server, "tool": tool, "arguments": res.get("arguments", arguments), "idempotency_key": key,
                   "idempotent": res.get("idempotent"), "result": result.get("text"), "called_at": engine.now_iso(self._now(now))}
        return receipt, result

    # ---------------------------------------------------------------- ERP 발주
    def _run_purchase_order(self, inst: dict, wi: dict, now) -> None:
        v = self._require_approval(inst, wi)
        opt = v.get("chosen_option") or {}
        missing = [label for k, label in (("approved_supplier", "공급사"), ("approved_part_no", "부품"), ("approved_qty", "수량"), ("approved_amount", "금액"))
                   if v.get(k) is None]
        if missing:
            raise StepNeedsPerson(f"승인한 안 「{opt.get('name') or opt.get('id') or '이름 없음'}」에 발주할 {' · '.join(missing)}{particle(missing[-1], '이')} 없습니다",
                                  CLOSE_STEP + " 흐름에서 조치의 종류로 길을 갈라, 발주가 있는 안만 이 단계로 보내세요")
        item = {"skill": opt.get("id"), "sop": opt.get("sopId"), "code": "PR_CREATE", "name": "ERP 발주", "system": "sys:erp",
                "value": v["approved_supplier"], "part_no": v["approved_part_no"], "qty": v["approved_qty"],
                "amount": v["approved_amount"], "source": "approved-purchase"}
        res = self._exec(inst, v, item, "ERP 발주")
        notice = self._send_notice(inst, wi, dict(v, purchase_order=res), (self._activity_of(wi).get("service") or {}).get("mail"), now)
        self.submit(wi["id"], {"purchase_order": dict(res, notice=notice) if notice else res}, by="process", now=now)

    # ---------------------------------------------------------------- 시간 대기
    def _run_wait(self, inst: dict, wi: dict, now) -> None:
        clock = self._now(now)
        state = self._state(wi)
        if "wait" not in state:
            cfg = self._activity_of(wi).get("service") or {}
            try:
                plan = effect_parts.wait_for(cfg, engine.variables(inst), clock, self.time_scale, plant=engine.plant_case(inst))
            except (KeyError, ValueError) as e:
                what = str(cfg.get("until") or cfg.get("duration"))
                raise StepNeedsPerson(f"언제까지 기다릴지를 {what}에서 읽지 못했습니다", CLOSE_STEP + " 흐름에서 기다릴 시각이 담긴 값을 확인하세요") from e
            wi["due_date"] = plan["due_at"]
            wi["log"] = (wi.get("log") or "") + (f"waiting {plan['virtual_s']:.0f} virtual s = {plan['real_s']:.0f} s "
                                                 f"(x{plan['time_scale']:g} x{plan['compression']:g}); ")
            state = self._save_state(wi, wait=plan)
            self._event(wi, "WAIT_STARTED", "시간 대기 시작", {"plan": plan})
        plan = state["wait"]
        if not effect_parts.due(plan, clock):
            return
        self._event(wi, "WAIT_ENDED", "시간 대기 끝", {"plan": plan})
        self.submit(wi["id"], {"waited": dict(plan, ended_at=engine.now_iso(clock))}, by="process", now=now)

    # ---------------------------------------------------------------- 정비 수행 모사
    def _run_maintenance(self, inst: dict, wi: dict, now) -> None:
        """정비 수행 모사. 언제 · 무엇을 · 어느 표준 작업으로 하는지는 승인한 조치 후보 하나가 정한다 — 그 안의 정비 시간까지 기다렸다가(_maintenance_time)
        그 조치 방법(SOP)이 고치는 것만 고친다. 흐름 설정이 대상 부품 · 조치 방법 · 기다릴 시각을 따로 적던 칸(component · sop · until)은 지웠다: 승인과
        무관하게 같은 것을 고치거나, 승인한 때를 기다리지 않고 바로 정비했다."""
        v = self._require_approval(inst, wi)
        cfg = self._activity_of(wi).get("service") or {}
        retired = sorted(k for k in ("component", "sop") if k in cfg)
        if retired:
            raise StepNeedsPerson(f"이 흐름 판본의 정비 수행 설정에 없어진 칸({', '.join(retired)})이 있습니다. 무엇을 고칠지는 승인한 조치 후보가 정합니다",
                                  CLOSE_STEP + " 흐름 설정에서 그 칸을 지우고 다시 등록하고 배포하세요")
        opt, clock = v.get("chosen_option") or {}, self._now(now)
        state = self._state(wi)
        if "wait" not in state:
            plan = self._maintenance_time(inst, opt, clock)
            wi["due_date"] = plan["due_at"]
            state = self._save_state(wi, wait=plan)
            if not plan.get("immediate"):
                self._event(wi, "WAIT_STARTED", "승인한 정비 시간까지 대기", {"plan": plan})
        if not effect_parts.due(state["wait"], clock):
            return
        wo = v.get(cfg.get("work_order_var") or "work_order")
        sop = opt.get("sopId")
        if isinstance(wo, dict) and wo.get("ref") and "completed" not in state:
            if "standard" not in state and self.hooks.enterprise_read is not None:
                # 작업지시 완료는 그 SOP 의 표준 작업(정비 시스템 CMMS 의 부품 · 수량)만큼 부품을 소모한다. 표준 작업이 없는 SOP(수업 문서 밖의 새
                # 절차)는 소모 없이 완료된다 — 완료하기 전에 읽어 두고, 없으면 그 사실을 정비 완료 공지 · 처리 기록 · 결과 값에 남긴다(말없이 넘기지 않는다)
                rows = (self.hooks.enterprise_read("task_standards", {"asset": v.get("asset")}) or {}).get("records") or []
                state = self._save_state(wi, standard={"sop": sop, "found": any(isinstance(r, dict) and r.get("sop") == sop for r in rows)})
            item = {"skill": opt.get("id"), "code": "WO_COMPLETE", "name": "정비 요청 완료", "system": "sys:cmms", "ref": wo["ref"],
                    "sop": sop, "source": "approved-maintenance"}
            state = self._save_state(wi, completed=self._exec(inst, v, item, "정비 수행 모사"))
        if "restored" not in state:
            # 무엇을 고쳤는가: 승인한 조치 방법(SOP)이 지식에서 줄인다고 한 결함 상태(외란 변수)만(maintenance_scope). 이 복구는 승인한 길의
            # 변화라 가상 설비가 바깥 변화로 세지 않는다(approved — 효과 확인이 그 뒤의 값을 이 정비의 효과로 잰다)
            scope = maintenance_scope(self.hooks.query_cypher, sop, opt.get("name"))
            res = self.hooks.plant_restore(v.get("asset"), [t["id"] for t in scope["targets"]],
                                           {"instance": inst["proc_inst_id"], "step": wi["id"], "approved_by": v.get("approved_by")})
            if not isinstance(res, dict) or res.get("ok") is False:
                raise ServiceExecutionError(res if isinstance(res, dict) else {"error": "설비 시뮬레이터가 답하지 않았습니다", "unreachable": True})
            state = self._save_state(wi, restored=res, scope=scope)
        parts_note = ("정비 시스템(CMMS)에 이 작업의 표준 부품 · 수량이 없어 부품 소모를 기록하지 않았습니다. 부품을 썼다면 재고를 확인하세요"
                      if state.get("completed") and (state.get("standard") or {}).get("found") is False else None)
        scope = state["scope"]
        fixed = maintenance_sentence(scope, state["restored"])
        done = (state.get("completed") or {}).get("detail")
        notice = ". ".join(x for x in (f"{done}" if done else f"{v.get('asset')} 정비를 마쳤습니다(등록한 정비 요청 없음)", fixed, parts_note) if x)
        # 고친 대상은 scope.targets 와 notice 가 말한다
        out = {"asset": v.get("asset"), "work_order": (wo or {}).get("ref") if isinstance(wo, dict) else None,
               "completed": state.get("completed"), "restored": state.get("restored"), "notice": notice, "fixed": fixed, "scope": scope,
               **({"parts_note": parts_note} if parts_note else {}),
               "done_at": engine.now_iso(clock)}
        self._event(wi, "MAINTENANCE_DONE", "정비 완료", {"notice": notice})
        self._after_commit(inbox.notify_participants, self.repo, self.tenant_id, dict(inst), f"{v.get('asset')} 정비 완료", notice)
        self.submit(wi["id"], {"maintenance": out}, by="process", now=now)

    def _maintenance_time(self, inst: dict, opt: dict, clock) -> dict:
        """승인한 조치 후보의 정비 시간 → 기다릴 계획. 지금 세우고 하는 안이면 기다리지 않고, 예정된 정비 시간이면 그때까지 기다린다. 때가 정해지지
        않았으면 정비한 것처럼 넘기지 않고 사람에게 맡긴다."""
        name = opt.get("name") or opt.get("id")
        window = opt.get("window") if isinstance(opt.get("window"), dict) else (opt.get("maintenancePlan") or {}).get("window")
        if not isinstance(window, dict):
            raise StepNeedsPerson(f"승인한 안 「{name}」에는 정비가 없어 정비를 수행하지 않았습니다" if name else "승인한 조치 후보가 없어 정비를 수행하지 않았습니다",
                                  CLOSE_STEP + " 흐름에서 조치의 종류로 길을 갈라, 정비가 있는 안만 이 단계로 보내세요")
        if window.get("immediate") is True:
            return {"due_at": engine.now_iso(clock), "real_s": 0, "label": "지금 세우고 시행", "immediate": True}
        if not window.get("starts_at"):
            raise StepNeedsPerson(f"승인한 안 「{name}」의 정비 일정이 정해지지 않아 정비를 수행하지 않았습니다",
                                  "정비 담당자가 일정을 정해야 합니다. " + CLOSE_STEP)
        return effect_parts.wait_for({"until": "window.starts_at", "label": "승인한 정비 시간까지"}, {"window": window}, clock, self.time_scale,
                                     plant=engine.plant_case(inst))

    # ---------------------------------------------------------------- 입고 확인
    def _run_goods_receipt(self, inst: dict, wi: dict, now) -> None:
        v = self._require_approval(inst, wi)
        cfg = self._activity_of(wi).get("service") or {}
        po = v.get(cfg.get("purchase_order_var") or "purchase_order")
        if not isinstance(po, dict) or not po.get("ref"):
            raise StepNeedsPerson("이 처리 건에 발주 기록이 없어 입고를 확인할 수 없습니다", CLOSE_STEP + " 흐름에서 발주 다음에 입고 확인을 두세요")
        clock = self._now(now)
        state = self._state(wi)
        waiting = "wait" in state
        if not waiting:
            after = po.get("after") or {}
            lead_d, delay_d = after.get("lead_d"), after.get("delay_d") or 0
            if lead_d is None and self.hooks.enterprise_read is not None:
                facts = (self.hooks.enterprise_read("purchase_order", {"ref": po["ref"]}) or {}).get("facts") or {}
                lead_d, delay_d = facts.get("lead_d"), facts.get("delay_d") or 0
            if lead_d is None:
                # 입고 예정 시각의 출처는 공급사 리드타임 하나다 — 없으면 0일(바로 입고)로 지어내지 않는다
                raise ServiceExecutionError({"unreachable": False, "error": f"구매 · 재고 관리에 발주 {po['ref']}의 공급사 리드타임이 없어 언제 입고되는지 알 수 없습니다"})
            plan = effect_parts.wait_plan((float(lead_d) + float(delay_d)) * 86400, clock, self.time_scale, plant=engine.plant_case(inst), label="입고 예정까지",
                                          source=f"{po['ref']} 리드타임 {lead_d}일" + (f" + 지연 {delay_d:g}일" if delay_d else ""))
            plan.update(lead_d=lead_d, delay_d=float(delay_d))
            wi["due_date"] = plan["due_at"]
            state = self._save_state(wi, wait=plan)
            self._event(wi, "RECEIPT_WAIT", "입고 대기 시작", {"purchase_order": po["ref"], "plan": plan})
        if waiting and "receipt" not in state and self.hooks.enterprise_read is not None:
            # 공급사가 납기 지연을 알렸으면(ERP skill:delay-delivery — 결함 시뮬레이션의 [공급사 납기 지연]) 늦어진 입고 예정까지 더 기다린다. 처음 예정이
            # 되었을 때와, 통보가 왔을 때(supplier_notice) 본다 — 전에는 처음 예정 때에야 읽어, 단추를 누르고 1분 가까이 처리 건이 그대로였다.
            # 그 사이 이 단계에 붙은 납기 초과 타이머가 울리면 흐름은 지연 결과 보고로 간다(수업 흐름 C 의 B_late)
            facts = (self.hooks.enterprise_read("purchase_order", {"ref": po["ref"]}) or {}).get("facts") or {}
            delay_d = float(facts.get("delay_d") or 0)
            plan = state["wait"]
            if delay_d > float(plan.get("delay_d") or 0):
                extra = effect_parts.wait_plan((delay_d - float(plan.get("delay_d") or 0)) * 86400, max(effect_parts.parse_time(plan["due_at"]), clock),
                                               self.time_scale, plant=engine.plant_case(inst))
                plan = dict(plan, due_at=extra["due_at"], delay_d=delay_d, real_s=round(float(plan.get("real_s") or 0) + extra["real_s"], 1),
                            virtual_s=round(float(plan.get("virtual_s") or 0) + extra["virtual_s"], 1),
                            source=f"{po['ref']} 리드타임 {plan.get('lead_d')}일 + 지연 {delay_d:g}일")
                wi["due_date"] = plan["due_at"]
                state = self._save_state(wi, wait=plan)
                self._event(wi, "RECEIPT_DELAYED", "공급사 납기 지연", {"purchase_order": po["ref"], "plan": plan})
                self._after_commit(inbox.notify_participants, self.repo, self.tenant_id, dict(inst), "공급사 납기 지연",
                                   f"공급사가 발주 {po['ref']}의 납기가 {delay_d:g}일 늦어진다고 알렸습니다. 처음 납기는 발주 뒤 {plan.get('lead_d')}일이었습니다")
        if not effect_parts.due(state["wait"], clock):
            if wi.get("due_date") != state["wait"]["due_at"]:      # 통보를 읽다가 업무 시스템에 닿지 못해 쉬었던 행: 폴링이 볼 때를 입고 예정으로 되돌린다
                wi["due_date"] = state["wait"]["due_at"]
                self.repo.update_workitem(wi)
            return
        if "receipt" not in state:
            item = {"skill": (v.get("chosen_option") or {}).get("id"), "code": "GR_CONFIRM", "name": "입고 · 검수", "system": "sys:erp",
                    "ref": po["ref"], "source": "approved-purchase", "basis": receipt_basis(po, state["wait"])}
            state = self._save_state(wi, receipt=self._exec(inst, v, item, "입고 확인"))
        if "stock_after" not in state and self.hooks.enterprise_read is not None:
            # C3: 입고 뒤 재고(가용 · 재주문점)를 결과 보고에 싣는다 — '재고 보충 필요' 표시가 꺼졌는지의 근거
            part_no = (state["receipt"].get("after") or {}).get("part_no") or (po.get("after") or {}).get("part_no") or v.get("approved_part_no")
            if not part_no:
                raise ValueError(f"발주 {po['ref']}에 부품 번호가 없어 입고 뒤 재고를 확인할 수 없습니다")
            # 읽기 실패는 이 task 의 실패(재시도 · PENDING, 사유 보존)다 — 입고 거래는 이미 저장돼 재시도에서 다시 하지 않는다
            facts = (self.hooks.enterprise_read("spare_stock", {"part": part_no}) or {}).get("facts")
            if not facts:
                raise ValueError(f"구매 · 재고 관리에 {part_no} 재고 기록이 없어 입고 뒤 재고를 확인할 수 없습니다")
            state = self._save_state(wi, stock_after={k: facts.get(k) for k in ("part_no", "name", "on_hand", "reserved", "on_order", "available",
                                                                                 "reorder_point", "below_reorder_point") if k in facts})
        receipt = dict(state["receipt"], stock_after=state.get("stock_after") or None)
        # 입고 완료인가는 업무 시스템의 입고 기록이 말한다(검수에서 걸러 반품한 수량이 없어야 한다 — 발주 수량 전부 · 로트 기록 · 검사 합격).
        # 고른 공급사의 불량률이 여기서 결과로 돌아온다: 반품이 있으면 받은 것만 재고에 들어가고 흐름은 미달 결과 보고로 간다.
        rejected = (receipt.get("after") or {}).get("rejected_qty")
        if isinstance(rejected, bool) or not isinstance(rejected, (int, float)):
            raise ValueError(f"입고 기록 {receipt.get('ref')}에 검수 불합격 수량이 없어 모두 입고됐는지 알 수 없습니다")
        complete = rejected == 0
        receipt["said"] = effect_parts.receipt_said(receipt, v.get("approved_part_no"))
        self._event(wi, "GOODS_RECEIVED", "입고 완료" if complete else "일부만 입고", {"receipt": receipt})
        self._after_commit(inbox.notify_participants, self.repo, self.tenant_id, dict(inst), "입고 완료" if complete else "일부만 입고", receipt["said"])
        self.submit(wi["id"], {"goods_receipt": receipt, "received": complete}, by="process", now=now)

    def supplier_notice(self, proc_inst_id: str, now=None) -> None:
        """공급사가 발주의 납기를 바꿨다고 알렸다 — 이 처리 건의 입고 단계가 발주를 지금 다시 읽어 입고 예정을 고친다(처음 예정까지 기다리지 않는다)."""
        inst = self.repo.get_instance(proc_inst_id)
        for wi in self.repo.list_workitems(proc_inst_id=proc_inst_id, limit=None):
            if wi.get("tool") == effect_parts.GR_TOOL and wi["status"] == "SUBMITTED" and wi.get("consumer"):
                self._run_service(inst, wi, now)

    # ---------------------------------------------------------------- 시운전 확인 (정비 뒤)
    def _run_test_run(self, inst: dict, wi: dict, now) -> None:
        """안정 시간(가상 · 배속만) 뒤 흐름이 적은 기준 태그의 최신값을 읽어 판정한다(기준의 기본값은 없다 — effect_parts.validate). 사건이 열린 뒤
        (사건이 없으면 안정 시간이 시작된 뒤) 설비가 보호 정지했거나 승인한 조치 밖에서 바뀌었으면 그 값은 정비의 효과가 아니라 미달이다. 값을 읽지 못하면
        미달로 치지 않고 다시 읽는다. 값을 읽어 판정만 한다 — 설비 · 업무 시스템은 바꾸지 않는다. 미달이면 passed=False — 흐름의 분기가 '미달' 결과 보고로 간다."""
        v = self._require_approval(inst, wi)
        cfg = self._activity_of(wi).get("service") or {}
        if not cfg.get("criteria"):
            raise StepNeedsPerson("이 흐름 판본의 시운전 확인에 기준이 없습니다", CLOSE_STEP + " 흐름 설정에서 고친 결함이 드러나는 값의 기준(예: 유온 55℃ 미만)을 "
                                  "적고 다시 등록하고 배포하세요")
        clock = self._now(now)
        state = self._state(wi)
        if "settle" not in state:
            secs = engine.iso_duration_seconds(cfg.get("settle") or "PT10M") / max(1.0, self.time_scale)
            outside = self.hooks.plant_outside(v.get("asset")) if self.hooks.plant_outside is not None else None
            plan = {"started_at": engine.now_iso(clock), "due_at": engine.now_iso(clock + _td(secs)), "real_s": round(secs, 1),
                    "virtual": cfg.get("settle") or "PT10M", "outside": outside}
            wi["due_date"] = plan["due_at"]
            state = self._save_state(wi, settle=plan)
            self._event(wi, "TEST_RUN_STARTED", "시운전 시작", {"plan": plan})
        if effect_parts.parse_time(state["settle"]["due_at"]) > clock:
            return
        if "verdict" not in state:
            if self.hooks.read_tag is None:
                raise ValueError("설비 값을 읽는 기능이 연결되지 않아 시운전을 판정할 수 없습니다")
            criteria = {t: list(c) for t, c in cfg["criteria"].items()}
            readings = {tag: self.hooks.read_tag(v.get("asset"), tag) for tag in criteria}
            unread = [effect_parts.tag_name(t) for t, value in readings.items() if value is None]
            if unread:
                raise ServiceExecutionError({"unreachable": True, "error": f"설비의 {' · '.join(unread)} 값이 아직 없어 시운전을 판정하지 못했습니다"})
            passed, rows = effect_parts.test_run_verdict(criteria, readings)
            disturbed = (self.hooks.disturbed(v.get("incident"), v.get("asset"), state["settle"].get("outside"), state["settle"].get("started_at"))
                         if self.hooks.disturbed is not None else None) or {}
            verdict = {"passed": passed and not disturbed, "readings": rows, "at": engine.now_iso(clock), **disturbed}
            if disturbed.get("trip"):
                verdict["reason"] = f"정비한 뒤 설비가 보호 정지({disturbed['trip']})해, 잰 값을 정비의 효과로 볼 수 없습니다"
            elif disturbed:
                from .machine import outside_words
                verdict["reason"] = f"시운전 중에 다른 조작으로 설비가 바뀌어({outside_words(disturbed['outside'])}), 잰 값을 정비의 효과로 볼 수 없습니다"
            state = self._save_state(wi, verdict=verdict)
            self._event(wi, "TEST_RUN", "시운전 판정", state["verdict"])
        verdict = state["verdict"]
        self._after_commit(self.hooks.audit, v.get("asset", "-"), "process", "TEST_RUN",
                           {"instance": inst["proc_inst_id"], "passed": verdict["passed"],
                            "readings": {r["tag"]: r["value"] for r in verdict["readings"]}}, incident=v.get("incident"))
        self.submit(wi["id"], {"test_run": dict(verdict), "passed": verdict["passed"]}, by="process", now=now)

    # ---------------------------------------------------------------- 결과 보고
    def _judged_reading(self, inst: dict) -> dict | None:
        """이 처리 건의 마지막 효과 확인이 판정에 쓴 값(_reobserve 가 남긴 REOBSERVATION 기록의 reading). 효과 확인 단계가 없었으면 None."""
        rows = [w for w in self.repo.list_workitems(proc_inst_id=inst["proc_inst_id"], limit=None)
                if self._tool_of(w) == "incident:reobserve" and w["status"] == "DONE"]
        if not rows:
            return None
        events = self.repo.list_events(todo_id=max(rows, key=engine.workitem_order)["id"], limit=None)
        return next(e["data"]["reading"] for e in reversed(events) if e.get("job_id") == "REOBSERVATION")

    def _run_report(self, inst: dict, wi: dict, now) -> None:
        """흐름의 결과를 담당자(처리 건 참여자)에게 알리고 기록한다. 사람 task 가 아니다 — 보기만 한다. 정상 · 미달 · 반려는 사건을 닫는다(닫는 법은
        machine.closing 표). 결과(정상 · 미달 …)와 글은 흐름이 적은 대로 싣되, 사건이 책임자 확인이면 「정상」이라고 보고하지 않는다: 설비가 명령을 거절했거나,
        효과 확인이 미달이었거나, 업무 시스템의 값이 그대로인데 잘 끝났다고 말하지 않게. 효과를 재지 않은 흐름의 「정상」은 그대로 두고, 재지 않았다는
        사실을 함께 싣는다(incident_note).
        곁가지(engine.side_path — 점선 시계가 울려 가는, 알리기만 하는 길)의 보고는 결과를 무엇으로 골랐든 알림이다: 본 흐름이 아직 그 일을 하고 있으므로 사건을 닫지 않고,
        처리 건의 결과도 되지 않는다. 전에는 「지연」으로 고르면 점선인데도 사건을 닫아, 기다리던 승인이 취소됐다."""
        v = engine.variables(inst)
        activity, defn = self._activity_of(wi), self.definition_for(inst)
        side = engine.side_path(defn)
        aside = activity["id"] in side
        way, made_by = engine.way_to(defn, activity["id"]), {k: (s or {}).get("activity") for k, s in (inst.get("variable_sources") or {}).items()}
        if aside:                    # 시계가 울린 때의 일을 적는 글이다 — PC 가 바빠 늦게 나가도 그 뒤에 난 값(잰 유온 · 정비 요청 번호)은 모른다
            v = {k: x for k, x in v.items() if made_by.get(k) in way | {None}}
        cfg = activity.get("service") or {}
        planned = outcome = cfg["outcome"]
        level = "info" if aside else effect_parts.REPORT_OUTCOMES[outcome]
        context = dict(v, proc_inst_id=inst["proc_inst_id"], proc_inst_name=inst.get("proc_inst_name"), outcome=outcome)
        title = effect_parts.render_report(cfg.get("title") or ("{asset} 처리 결과" if v.get("asset") else "{proc_inst_name}"), context)
        written = summary = effect_parts.render_report(cfg.get("summary") or "", context)
        inc_id = v.get("incident")
        if inc_id and level != "info" and self.hooks.close_incident_result is not None:
            later = {defn.activities[a].get("tool") for a in engine.reachable_activities(defn, activity["id"], v)}
            # 반려는 사건의 사유가 곧 사람이 적은 반려 사유다 — 사유가 든 글을 싣는다. 업무 시스템의 지금 값은 닫기 전에 읽는다(잠금 밖)
            self.hooks.close_incident_result(inc_id, level, (summary or title) if level == "rejected" else f"{outcome} · {title}", self._now(now),
                                             registered=outcome == "정비 요청 등록", approved=bool(v.get("approved_by")),
                                             alert_end=self.hooks.alert_end(inc_id) if level == "ok" else None, measured_later="incident:reobserve" in later)
        snap = (self.hooks.incident_snapshot(inc_id) if inc_id and not aside else None) or {}
        # 현장 검토로 간 경보의 사건은 처음부터 책임자 확인이라 그 처리 건의 결과와 상관없다
        escalated = snap.get("state") == "ESCALATED" and not str(snap.get("reason")).startswith("UNSUPPORTED_ALERT_PATTERN")
        reason = snap.get("reason") if escalated else None
        cause = incident_def.escalation_cause(reason)
        if escalated and level == "ok":
            outcome, level = report_outcome(reason), "fail"
            cause = cause or ("효과 확인에서 값이 기준 안으로 돌아오지 않았고, 그 뒤 다시 확인하지 않았습니다", True)
        if cause and level == "fail":
            summary = cause[0]                    # 흐름의 보고 글(「기준 미달」)이 아니라 실제 까닭
        keep = ("asset", "pattern", "approved_by", "approved_role", "approved_amount", "approved_qty", "approved_supplier", "recovered",
                "passed", "received", "decision_id", "approval", "approval_reason", "approved_option")   # 끝 셋: 캡스톤 G1 사람 승인(안 고르기)
        # C3: 효과 확인을 한 흐름(A)은 그 단계가 판정에 쓴 값을 측정값으로 싣는다(재관측 task 의 출력 계약은 recovered 하나라 기록에서 읽는다). 전에는 여기서 설비를
        # 다시 읽어, 진행 상황은 「51.2 ℃로 판정」인데 결과 칸은 그 몇 초 뒤의 50.7 ℃였다(2026-12-24 9회차 그림). 명령이 실행되지 않았으면 싣지 않는다.
        measured = dict(v)
        if v.get("recovered") is not None and "reobservation" not in v and (cause is None or cause[1]):
            measured["reobservation"] = self._judged_reading(inst)
        # C3: values = 측정값 목록(포털 결과 보고 카드 계약), facts = 처리 건의 승인 · 판정 값(전의 values dict)
        report = {"outcome": outcome, "level": level, "verdict": level, "title": title, "by": "sys:process",
                  "at": engine.now_iso(self._now(now)), "values": effect_parts.report_values(measured),
                  "facts": {k: v.get(k) for k in keep if v.get(k) is not None},
                  "refs": {k: (v.get(k) or {}).get("ref") for k in ("work_order", "purchase_order", "goods_receipt", "mcp_receipt")
                           if isinstance(v.get(k), dict) and (v.get(k) or {}).get("ref")}}
        # 알리기만 한 보고는 이 처리 건의 결과가 아니다(effect_parts.final_report): 곁가지의 알림, 이미 난 결과 뒤의 알림, 일이 이어지는 도중의 알림
        if level == "info" and (aside or self._result_stands(defn, v, made_by.get("result_report"), way) or self._others_live(inst, wi, side)):
            report["notice"] = True
        if level in ("ok", "fail") and v.get("approved_by") and incident_def.command_result(reason) is None:
            judged = decisions.as_proposed(self.hooks.get_decision(v["decision_id"])) if v.get("decision_id") else None
            price = effect_parts.choice_price(v.get("chosen_option"), judged, plant=engine.plant_case(inst))
            if price:
                report["price"] = price
        if outcome != planned:
            report["template_outcome"] = planned
        if summary != written:
            report["template_summary"] = written
        if cause:
            report["cause"] = {"incident_state": "ESCALATED", "reason": reason, "text": cause[0], "reobserved": cause[1]}
            report["facts"]["incident_reason"] = reason
        notes = []
        if level in ("ok", "fail") and v.get("approved_by"):
            # 승인한 안의 동작 가운데 이 흐름에 그 동작을 내는 단계가 없어 나가지 않은 것 — 흐름의 보고 틀이 무엇이라 적든 서버가 사실로 붙인다
            # (승인 전달은 효과를 내지 않는다 — instances.skipped_actions). 승인 화면도 같은 판정으로 승인 전에 말했다.
            from .instances import skipped_sentence
            skipped = self.approved_skips(inst, defn)
            said = skipped_sentence(defn.name, skipped, done=True)
            if said:
                report["not_run"] = {"actions": skipped, "text": said}
                notes.append(said)
            # 설비가 명령을 받지 않았는데 그 뒤의 정비로 회복했으면 결과는 「정상」이지만, 승인한 명령이 나가지 않은 사실은 그대로 말한다
            unrun = incident_def.command_unrun(v.get("incident_reason"))
            if unrun and incident_def.command_result(reason) is None:      # 그 까닭이 지금 결과의 까닭이면 위의 글이 이미 말했다
                notes.append(unrun)
        if inc_id:
            # 보고를 낸 때의 사건 상태(화면이 「해제 기다림」 뒤 어떻게 됐는지를 지금 사건과 견준다)와 왜 그렇게 닫았는지
            report.update(incident_closed=snap.get("state") in incident_def.TERMINAL, incident_state=snap.get("state"),
                          incident_note=incident_def.close_note(snap.get("state"), snap.get("reason"), snap.get("closing")))
        else:
            report["incident_closed"] = False
        recipients, told = list(inst.get("participants") or []), []
        for notice in cfg.get("notify", []):
            unknown = [n for n in engine.condition_names(notice["when"]) if n not in v]
            who = self._role_name(notice["role"])
            if unknown:
                notes.append(f"{who}에게 알리는 조건의 값({', '.join(unknown)})이 이 처리 건에 없어 알리지 않았습니다")
            elif engine.eval_condition(notice["when"], v):
                recipients.append(notice["role"])
                if inbox.members_of(self.repo, self.tenant_id, notice["role"]):
                    told.append(who)
                else:
                    notes.append(f"알림을 받을 사람이 없습니다: {who}")
        if told:
            report["notified"] = list(dict.fromkeys(told))      # 이 보고가 알리기로 정한 역할 가운데 받을 사람이 있던 것 — 화면이 누구에게 알렸는지 그 이름으로 말한다
        report["notes"] = notes
        report["summary"] = ". ".join(x.strip().rstrip(".") for x in (summary, *notes) if x and x.strip())
        # 포털 알림은 DB 쓰기다. 결과 보고에는 바깥 효과가 없어 알림을 보고 결과와 한 트랜잭션으로 저장한다(알림이 실패하면 함께 되돌아가 재시도).
        # 정비 수행 · 입고 확인의 알림은 커밋 뒤다 — 그 단계의 바깥 효과(작업지시 완료 · 입고 거래) 기록이 알림 실패로 되돌아가면 재시도가
        # 같은 거래를 다시 부르기 때문이다.
        late = self._late_step(inst, defn, side, activity["id"], outcome)      # 늦은 그 단계로 가고, 그 단계를 처리하면 읽음이 되는 알림
        report["notification_count"] = inbox.notify_participants(
            self.repo, self.tenant_id, dict(inst, participants=recipients), f"[{outcome}] {title}",
            report["summary"] or inst.get("proc_inst_name") or title,      # 글을 비운 보고: 제목을 되풀이하지 않고 어느 처리 건인지 말한다
            **({"url": inbox.task_url(inst["proc_inst_id"], late["id"]), "kind": inbox.TYPE_LATE} if late else {}))
        self._event(wi, "RESULT_REPORT", "결과 보고", {"report": report}, event_type="task_completed")
        self._after_commit(self.hooks.audit, v.get("asset", "-"), "process", "RESULT_REPORT",
                           {"instance": inst["proc_inst_id"], "outcome": outcome, "level": level, "title": title}, incident=v.get("incident"))
        self.submit(wi["id"], {"result_report": report}, by="process", now=now)

    @staticmethod
    def _result_stands(defn, values: dict, made_by: str | None, way: set[str]) -> bool:
        """앞서 난 결과(정상 · 미달 · 반려 …)가 뒤에 온 알림에도 그대로인가 — 알림은 일이 어떻게 됐는지를 말하지 않으므로 그렇다. way = 알림 단계로 오는 길. 다만 점선 시계로
        갈라져 그 일을 함께 하는 길(「늦으면 팀장이 대신 승인」)과 본 흐름 사이에서는 마지막 보고를 따른다 — 명령이 나간 건에 다른 쪽이 낸 「반려」가 남지 않게."""
        clocks = lambda nodes: {n for n in nodes if engine.non_interrupting(defn, n)}
        return effect_parts.settled(values) and bool(made_by) and clocks(engine.way_to(defn, made_by)) == clocks(way)

    def _late_step(self, inst: dict, defn, side: set[str], report_id: str, outcome: str) -> dict | None:
        """「승인 지연」 보고가 늦다고 알리는 사람 단계. 점선 시계가 울려 온 보고면 그 시계가 붙은 단계다 — 이미 처리했어도 그 단계를 돌려준다: 알림이 늦게 나가 그 사이 승인이
        끝났으면 알림은 곧바로 읽음이 되어, 끝난 일을 하라는 말이 안 읽음으로 남지 않는다. 그 밖에는 지금 사람을 기다리는 승인 단계(먼저 열린 것). 없으면 None. 다른 결과로 고른
        보고(「알림」 · 「지연」)는 그 단계를 처리해도 끝나지 않는 소식일 수 있어 묶지 않는다."""
        if outcome != "승인 지연":
            return None
        rows = self.repo.list_workitems(proc_inst_id=inst["proc_inst_id"], limit=None)
        hosts = {defn.attached_activity(n)["id"] for n in engine.way_to(defn, report_id) if engine.non_interrupting(defn, n)} if report_id in side else set()
        waited = [w for w in rows if w["activity_id"] in hosts and engine.is_human(defn.activities[w["activity_id"]])]
        if waited:
            return max(waited, key=engine.workitem_order)
        waiting = [w for w in rows if w["status"] == "IN_PROGRESS" and self._tool_of(w) in self.APPROVAL_TOOLS]
        return min(waiting, key=engine.workitem_order, default=None)

    def _others_live(self, inst: dict, wi: dict, side: set[str]) -> bool:
        """본 흐름에 이 단계 말고 아직 하고 있는 단계가 있는가 — 있으면 처리 건은 이 보고 뒤에도 이어진다. 곁가지의 알림이 아직 안 끝난 것은 이어지는 것이 아니다."""
        events = self.definition_for(inst).events
        return any(w["id"] != wi["id"] and w["status"] in engine.LIVE_STATUSES and w["activity_id"] not in events and w["activity_id"] not in side
                   for w in self.repo.list_workitems(proc_inst_id=inst["proc_inst_id"], limit=None))

    # ---------------------------------------------------------------- 재관측 (한 벌 — 승인한 일이 무엇이든)
    AFTER_LABEL = {"command": "설비 명령 뒤", "action": "승인한 조치 뒤"}

    def _reobserve(self, inst: dict, wi: dict, now, inc_id: str, *, cmd_id: str | None, repaired: bool = False) -> None:
        """재관측 규칙 하나(A-02): 창(15 시뮬레이션 분 ÷ 배속)의 마감을 이 행의 draft · due_date 에 저장하고 폴링이 판정한다 — process 가 다시
        켜져도 저장한 마감으로 이어 간다(재관측은 읽기라 다시 해도 안전). 마감이 지나면 사건의 회복 기준 태그 최신값과 경보 해제(CLEAR)를 읽어
        기준 안 + 해제면 회복. 값은 기준 안인데 해제가 아직이면 창의 3분의 1씩 최대 3번 늘린다(감지기 해제 지연 60 s, A072).
        cmd_id = 이 창이 재는 설비 명령(명령 없이 승인한 일 — 정비 요청 · 정비 수행 · 내 시스템 호출 — 을 한 흐름이면 None). 판정은 사건에 적는다.
        repaired = 그 명령은 실행되지 않았고 그 뒤에 한 정비의 효과를 잰다.
        보호 정지(reading.trip) · 바깥 변화(reading.outside): 지금 판단이 시작된 뒤 설비가 멈췄거나 승인한 조치 밖에서 바뀌었으면 창의 값은 조치의 효과가
        아니다. 연장하지 않고 회복 아님으로 내고, 사건은 그 까닭으로 책임자 확인이 된다 — 결과 보고가 그 문장을 싣는다.
        값을 읽지 못하면 미달이 아니다 — 쉬었다 다시 읽고, 끝내 못 읽으면 까닭을 말하며 멈춘다."""
        clock = self._now(now)
        state = self._state(wi)
        after = "command" if cmd_id and not repaired else "action"
        if (state.get("reobserve") or {}).get("cmd_id", "") == cmd_id:
            after = state["reobserve"]["kind"]                       # 이미 재는 중이면 시작할 때 정한 것으로
        # 이미 재는 중이면 아무것도 바꾸지 않는다. 판정을 사건에 적은 뒤 이 단계의 저장이 끊겼으면(사건은 회복 · 미달) 다시 재는 중으로 두고 같은 창으로 판정한다
        self.hooks.reobserve_started(inc_id, cmd_id, repaired)
        if "reobserve" not in state or state["reobserve"].get("cmd_id") != cmd_id:
            secs = incident_def.REOBSERVE_SIM_S / max(1.0, self.time_scale)
            outside = self.hooks.plant_outside(engine.variables(inst).get("asset")) if self.hooks.plant_outside is not None else None
            plan = {"kind": after, "cmd_id": cmd_id, "started_at": engine.now_iso(clock), "due_at": engine.now_iso(clock + _td(secs)),
                    "window_s": round(secs, 1), "extensions": 0, "outside": outside}
            wi["due_date"] = plan["due_at"]
            wi["log"] = (wi.get("log") or "") + f"효과 확인 시작({self.AFTER_LABEL[after]}) — {secs:.0f}초 동안 설비 값을 지켜봅니다; "
            state = self._save_state(wi, reobserve=plan)
            self._event(wi, "REOBSERVE_STARTED", f"효과 확인 시작({self.AFTER_LABEL[after]})", {"plan": plan})
        plan = state["reobserve"]
        if effect_parts.parse_time(plan["due_at"]) > clock:
            return
        if self.hooks.recovery_reading is None or self.hooks.reobservation_verdict is None:
            raise ValueError("설비 값을 읽는 기능이 연결되지 않아 효과를 확인할 수 없습니다")
        # A161-G3: with the window start, the reading carries the values seen during the window (reading.series)
        reading = self.hooks.recovery_reading(inc_id, since=plan["started_at"], after=after, window_outside=plan.get("outside")) or {}
        disturbed = bool(reading.get("trip") or reading.get("outside"))
        if not disturbed and reading.get("value") is None:
            raise ServiceExecutionError({"unreachable": True, "detail": reading.get("reason"),
                                         "error": f"설비의 {effect_parts.tag_name(reading.get('tag'))} 값을 읽지 못해 효과를 판정하지 않았습니다"})
        inside = not disturbed and bool(reading.get("inside"))
        recovered = inside and bool(reading.get("cleared"))
        if inside and not recovered and plan["extensions"] < REOBSERVE_MAX_EXTENSIONS:
            secs = incident_def.REOBSERVE_SIM_S / max(1.0, self.time_scale) / 3
            plan = dict(plan, due_at=engine.now_iso(clock + _td(secs)), extensions=plan["extensions"] + 1)
            wi["due_date"] = plan["due_at"]
            self._save_state(wi, reobserve=plan)
            self._event(wi, "REOBSERVATION_EXTENDED", "효과 확인 연장 (값은 기준 안, 경보 해제 대기)", {"reading": reading, "plan": plan})
            if self.hooks.reobservation_extended is not None:
                self.hooks.reobservation_extended(inc_id, cmd_id, reading, plan["extensions"], secs)
            return
        if not self.hooks.reobservation_verdict(inc_id, cmd_id, recovered, reading, plan["extensions"]):
            raise ValueError("효과를 재는 사이 사건이 바뀌어 판정을 적지 못했습니다")      # 다시 하면 지금 사건 상태로 다시 본다(_run_reobserve)
        if disturbed:
            self._incident_values(inst, self.hooks.incident_snapshot(inc_id) or {})      # 결과 보고가 「기준 미달」 대신 실제 까닭을 싣는다
        self._event(wi, "REOBSERVATION", f"효과 확인 판정({self.AFTER_LABEL[after]})", {"recovered": recovered, "reading": reading,
                                                                                       "extensions": plan["extensions"]})
        self.submit(wi["id"], {"recovered": recovered}, by="process", now=now)


def report_outcome(reason: str | None) -> str:
    """흐름은 「정상」이라고 적었지만 사건이 책임자 확인일 때의 처리 결과 — 까닭(Incident.reason)이 정한다."""
    result = incident_def.command_result(reason)
    if result in incident_def.NOT_EXECUTED.values():
        return "실행하지 않음"
    if result:
        return "실행 확인 안 됨"
    code = str(reason or "").partition(":")[0]
    return "확인 필요" if code in (incident_def.CLEAR_UNPROVEN, incident_def.OUTSIDE_CHANGE, incident_def.PROCESS_ENDED) else "미달"


# ---------------------------------------------------------------- 정비 수행이 고치는 것 (지식 지도에서 읽는다)
#: 승인한 조치 방법(Skill = SOP)이 지식에서 움직인다고 한 상태 변수(Skill -AFFECTS{sign}-> StateVariable — 조치의 물리 효과, 판단의 득실 경로도
#: 이 관계에서 시작한다).
SCOPE_SKILL_Q = ("MATCH (k:Skill {sopId: $sop}) RETURN k.name AS name, "
                 "[(k)-[a:AFFECTS]->(sv:StateVariable) | {id: sv.id, name: sv.name, kind: sv.kind, sign: a.sign}] AS affects")


def maintenance_scope(query, sop: str | None, name: str | None = None) -> dict:
    """승인한 조치 방법(SOP)이 지식에서 고친다고 한 것 → 정비 수행이 가상 설비에서 되돌릴 대상. 흐름 정의에 부품을 손으로 적지 않는다.

    고치는 조치인가는 지식의 영향 관계가 말한다: 그 조치 방법이 외란 변수(kind = disturbance — 핀 오염도 · 펌프 내부 누설 · 팬 베어링 마모도처럼
    결함의 크기)를 줄인다(AFFECTS sign -1)고 한 것만 정상으로 되돌린다. 점검 · 측정만 하는 절차(예: HM-8 SOP-FAN-11 쿨러 팬 점검 — 벨트 처짐을
    재고 베어링을 확인할 뿐)는 설비 상태를 바꾸지 않으므로 그런 영향이 없고, 정비 수행은 가상 설비를 바꾸지 않는다. 전에는 고장 유형의 근본 조치 ·
    예방 조치로 이어진 절차면 그 원인이 흔드는 상태를 모두 되돌려 점검 절차를 승인해도 결함이 지워졌고(새11), 원인별 외란이 지식에 없으면 고장
    유형의 구성 요소 전체로 넓혔다 — 지식이 말하지 않은 수리였다. 원인 · 고장 유형 관계(ADDRESSES · REMEDIED_BY)는 어느 카드를 내는가의 지식이고,
    설비에 무엇이 일어나는가는 영향이다. 운전값(팬 속도 · 부하 같은 조작 변수)을 움직이는 영향은 설비 명령의 몫이라 정비가 되돌리지 않는다.
    지식의 이름(sv:*)을 가상 설비의 외란 변수로 잇는 표는 ot/plant-sim plantsim.plant.COMPONENTS 한 곳이다.
    돌려줌 {sop, name, targets[{id, name, via}], why} — targets 가 비면 why 가 그 까닭이다(정비는 가상 설비를 바꾸지 않는다). name = 승인한 안의 이름."""
    out = {"sop": sop, "name": name, "targets": [], "why": None}
    if not sop:
        return dict(out, why="승인한 안에 조치 방법(SOP) 번호가 없어 무엇을 고치는 정비인지 알 수 없습니다")
    rows = query(SCOPE_SKILL_Q, sop=sop)
    if not rows:
        return dict(out, why=f"지식 지도에 조치 방법 {sop}{particle(sop, '이')} 없어 무엇을 고치는 정비인지 알 수 없습니다")
    skill = rows[0]
    out["name"] = name = skill.get("name") or name or sop
    affects = [a for a in skill.get("affects") or [] if isinstance(a, dict) and a.get("id")]
    out["targets"] = [{"id": a["id"], "name": a.get("name"), "via": "affects"} for a in affects
                      if a.get("kind") == "disturbance" and a.get("sign") == -1]
    if not out["targets"]:
        moved = " · ".join(a.get("name") or a["id"] for a in affects)
        out["why"] = (f"지식 지도에 「{name}」{particle(name, '이')} 바꾼다고 적힌 것은 {moved}뿐이고, 고치는 결함은 적혀 있지 않습니다" if moved else
                      f"지식 지도에 「{name}」{particle(name, '이')} 고치는 결함이 적혀 있지 않습니다. 점검이나 측정만 하는 절차일 수 있습니다")
    return out


def maintenance_sentence(scope: dict, restored: dict) -> str:
    """정비 완료 공지의 「무엇을 고쳤는가」 한 문장. 가상 설비의 상태가 바뀌었는지와, 바뀌지 않았으면 그 까닭을 말한다."""
    if not scope.get("targets"):
        return f"{scope['why']}. 설비 상태는 그대로입니다"
    name = scope.get("name") or scope["sop"]
    names = " · ".join(t.get("name") or t["id"] for t in scope["targets"])
    missing = [t for t in scope["targets"] if t["id"] in ((restored or {}).get("not_modeled") or [])]
    if (restored or {}).get("targets"):
        return f"「{name}」{particle(name, '으로')} {names}{particle(names, '이')} 정상으로 돌아왔습니다"
    if missing and len(missing) == len(scope["targets"]):
        return f"가상 설비에는 「{name}」{particle(name, '이')} 고치는 {names}{particle(names, '이')} 없어 설비 상태는 그대로입니다"
    return f"「{name}」{particle(name, '이')} 고치는 {names}{particle(names, '은')} 이미 정상이었습니다. 다른 결함이 있으면 그대로 남아 있습니다"


def receipt_basis(po: dict, plan: dict) -> str:
    """입고 거래에 싣는 시간 근거(업무 DB 입고 기록에 남는다 — ERP 의 입고 예정 시각과 실제 입고 시각이 왜 다른지).
    업무 시스템의 입고 예정(expected_at)은 업무 시각(발주 + 리드타임 일)이고, 처리 엔진은 그 대기를 배속 × 대기 압축으로 줄여 기다린다."""
    after = po.get("after") if isinstance(po.get("after"), dict) else {}
    lead, delay = plan.get("lead_d", after.get("lead_d")), float(plan.get("delay_d") or 0)
    planned = f"리드타임 {lead}일" + (f" + 공급사 지연 {delay:g}일" if delay else "")
    return (f"업무 시간 {planned}을 실제 {float(plan.get('real_s') or 0):g}초로 줄여 기다린 뒤 입고했습니다"
            f"(배속 {float(plan.get('time_scale') or 1):g} × 대기 압축 {float(plan.get('compression') or 1):g})")


def _td(seconds: float):
    from datetime import timedelta
    return timedelta(seconds=seconds)
