"""External effects of a retired generation: exact compensation or a person's acknowledgement, never pretence (A072).

The product (process-gpt-completion `compensation.py`) inverts only what its work history proves reversible — an INSERT
becomes a DELETE of exactly those values — and refuses the whole undo when any effect cannot be reversed, handing the
rework to the agent instead of leaving a half-undone world. HYD has three kinds of effect and the same rule:

  enterprise transaction  reversible when the business system's contract for that skill names an exact inverse (CMMS work
                          order → cancel, ERP purchase request → cancel — the business DB ent.skill_contracts, carried on
                          each ledger row as inverse · irreversible_reason) and the record has not moved on since (goods
                          received, maintenance completed — moved_on). The inverse is keyed by the original reference; a
                          refused inverse is acknowledged by a person instead.
  irreversible enterprise the contract has no inverse (goods receipt, completed maintenance, counter reset …): nothing is
                          undone; a person acknowledges.
  PLC command             never reversed by an automatic counter-command. A person acknowledges the plant state and the
                          Incident is reopened for a new decision (the command history stays).

Rework may start only when every effect is either compensated (receipt from the business system) or acknowledged
(review receipt by a role at least as high as the approval). Receipts are durable rows, replayed by request id.
"""
from copy import deepcopy
import hashlib
import json
import uuid

from . import engine, machine

PLC_REASON = "설비에 보낸 명령은 되돌릴 수 없습니다. 지금 설비 상태를 확인하세요"
#: 다시 열 수 있는 사건 상태 — 사건 모델(machine) 한 곳이 갖는다(끝난 사건 definition.TERMINAL 은 다시 열지 않는다)
REOPENABLE = machine.REOPENABLE
BLOCKER = "effects_require_compensation_or_review"
#: 설비 명령 단계의 작업 행 log 에 그 행이 낸 명령을 적는 표시. 적는 곳(instances 의 설비 명령 단계)과 읽는 곳(explained_services · rework_effects)이
#: 이 둘만 쓴다 — 전에는 세 곳이 같은 글을 따로 적어, 적는 문장을 바꾸면 읽는 쪽이 조용히 다른 답을 냈다(전수검사 12-5)
COMMAND_MARK = "action.cmd "


def command_mark(cmd_id: str) -> str:
    """작업 행 log 에 적는 「이 행이 명령 cmd_id 를 냈다」 표시."""
    return f"{COMMAND_MARK}{cmd_id} "


def commanded(log) -> bool:
    """이 작업 행이 설비 명령을 하나라도 냈는가(log 의 표시)."""
    return COMMAND_MARK in (log or "")


class CompensationRefused(ValueError):
    """업무 시스템이 역거래를 받지 않았다(4xx — 원 기록이 이미 다음 상태로 넘어감 등). 잠깐의 연결 실패와 달리 다시 보내도 같은 답이므로,
    그 효과는 보상 대신 사람 확인으로 정리한다(review_effects). 보상 실행 연결(main._exec_compensation)이 이 예외로 알린다."""


def _fp(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str).encode()).hexdigest()


def moved_on(tx: dict, later: list[dict]) -> str | None:
    """이 거래가 만든 기록이 그 뒤 다른 거래로 다음 상태에 넘어가 취소할 수 없으면 그 까닭, 아니면 None. 정비 요청 → 정비 완료는 같은 기록의 상태가 바뀌고, 발주 →
    입고는 그 발주에서 새 기록이 생긴다(before.id). 상태가 그대로인 거래(납기 지연 통보)는 넘어간 것이 아니다. 바로 시행하는 정기 정비는 등록할 때 부품을 이미 내보내
    업무 시스템이 취소를 받지 않는다(ent.exec_compensation — stock_effect issue). 전에는 계약만 보고 「되돌릴 수 있음」이라 해, 물건이 이미 들어온 발주를
    취소하라고 권하고 업무 시스템이 거절했다."""
    made = tx.get("after") or {}
    if (made.get("plan") or {}).get("stock_effect") == "issue":
        return "정비에 쓸 부품이 이미 출고돼 취소할 수 없습니다"
    ref = tx.get("ref")
    for x in later:
        same_record = x.get("ref") == ref
        if ref and ((x.get("after") or {}).get("status") != made.get("status") if same_record else (x.get("before") or {}).get("id") == ref):
            return x.get("irreversible_reason") or "그 뒤의 거래로 다음 상태에 넘어가 취소할 수 없습니다"
    return None


def inventory(evidence: dict) -> list[dict]:
    """Every external effect the case left, with its reversibility. Pure: no IO, no state change."""
    effects: list[dict] = []
    incident = evidence.get("incident") or {}
    # 앞 판단의 설비 명령(흐름이 다시 판단으로 돌아갔거나 다시 수행함) — 사건은 새 판단을 기다리지만 설비에는 이미 나갔다. 전에는 지금 명령만 봐, 팬을 돌린
    # 처리 건이 「낸 조치가 없습니다」라고 했다. 정리를 다시 묻지 않는다(resolution)
    for old in incident.get("superseded") or []:
        if old.get("cmdId"):
            effects.append({"id": f"plc:{old['cmdId']}", "kind": "plc", "incident": incident.get("id"), "cmdId": old["cmdId"],
                            "actions": deepcopy(old.get("actions") or []), "ack": deepcopy(old.get("ack")), "reversible": False, "compensated_by": None,
                            "irreversible_reason": PLC_REASON, "superseded": True,
                            "fingerprint": _fp(["plc", incident.get("id"), old["cmdId"], old.get("actions"), old.get("ack")])})
    for did, ledger in sorted((evidence.get("enterprise_receipts") or {}).items()):
        forward = [tx for tx in ledger if not tx.get("compensates")]
        inverse = [tx for tx in ledger if tx.get("compensates")]
        for n, tx in enumerate(forward):
            skill = tx.get("skill")
            # 되돌리기 계약은 업무 시스템이 거래마다 싣는다(enterprise-sim /api/transactions ← 업무 DB ent.skill_contracts 한 곳) —
            # process 는 계약을 따로 들고 있지 않다. 칸이 없으면 계약이 어긋난 응답이라 실패한다(되돌릴 수 있다고 짐작하지 않는다)
            if "inverse" not in tx or "irreversible_reason" not in tx:
                raise ValueError(f"업무 시스템 거래 {tx.get('id')}({skill}) 응답에 되돌릴 수 있는 거래인지(inverse · irreversible_reason)가 없습니다. "
                                 "시작.bat으로 시스템을 다시 켜세요")
            undo = next((c for c in inverse if c.get("compensates") == tx.get("id")
                         or (c.get("skill") == tx["inverse"] and c.get("ref") == tx.get("ref"))), None)
            gone = moved_on(tx, forward[n + 1:]) if tx["inverse"] is not None and undo is None else None
            can = tx["inverse"] is not None and gone is None
            effects.append({"id": f"tx:{tx.get('id')}", "kind": "enterprise", "decision": did, "tx": tx.get("id"),
                            "skill": skill, "system": tx.get("system"), "ref": tx.get("ref"), "detail": tx.get("detail"),
                            "reversible": can, "inverse": tx["inverse"] if can else None,
                            "irreversible_reason": None if can else gone or tx["irreversible_reason"],
                            "compensated_by": undo.get("id") if undo else None,
                            "fingerprint": _fp(["tx", did, tx.get("id"), skill, tx.get("ref")])})
    ledger_refs = {e.get("ref") for e in effects}
    # Local execution records that the enterprise ledger does not confirm (failed, missing reference, ledger lagging)
    # are unclear external state: a person must look before any rework.
    for decision in evidence.get("decisions") or []:
        for n, x in enumerate(decision.get("executions") or []):
            if x.get("status") == "DONE" and x.get("ref") and x["ref"] in ledger_refs:
                continue
            effects.append({"id": f"local:{decision['id']}:{x.get('code') or n}", "kind": "local", "decision": decision["id"],
                            "code": x.get("code"), "ref": x.get("ref"), "status": x.get("status"), "system": x.get("system"), "reversible": False,
                            "irreversible_reason": "업무 시스템 기록에서 찾지 못한 조치입니다. 사람이 확인하세요",
                            "compensated_by": None, "fingerprint": _fp(["local", decision["id"], n, x.get("code"), x.get("ref"), x.get("status")])})
    if incident.get("cmdId") or incident.get("actions") or incident.get("ack"):
        cmd = incident.get("cmdId") or "unidentified"
        effects.append({"id": f"plc:{cmd}", "kind": "plc", "incident": incident.get("id"), "cmdId": incident.get("cmdId"),
                        "actions": deepcopy(incident.get("actions") or []), "ack": deepcopy(incident.get("ack")),
                        "reversible": False, "compensated_by": None,
                        "irreversible_reason": PLC_REASON if incident.get("cmdId") else "명령 번호가 없는 조치 기록입니다. 사람이 확인하세요",
                        "fingerprint": _fp(["plc", incident.get("id"), incident.get("cmdId"), incident.get("actions"), incident.get("ack")])})
    wo = incident.get("workOrder") or {}
    wo_ref = wo.get("ref") or wo.get("id")
    if wo_ref and wo_ref not in ledger_refs:
        effects.append({"id": f"cmms:{wo_ref}", "kind": "cmms", "incident": incident.get("id"), "ref": wo_ref, "reversible": False,
                        "irreversible_reason": "사건에 적힌 정비 요청을 업무 시스템 기록에서 찾지 못했습니다. 사람이 확인하세요", "compensated_by": None,
                        "fingerprint": _fp(["cmms", incident.get("id"), wo_ref])})
    request = incident.get("workOrderRequest")
    if request and not wo_ref:
        effects.append({"id": f"cmms-request:{incident.get('id')}", "kind": "cmms-request", "incident": incident.get("id"), "request": deepcopy(request),
                        "reversible": False, "irreversible_reason": "정비 요청이 업무 시스템에 접수됐는지 알 수 없습니다. 사람이 확인하세요",
                        "compensated_by": None, "fingerprint": _fp(["cmms-request", incident.get("id"), request])})
    return effects


def explained_services(defn, work, affected: set, effects: list[dict], outcome: dict) -> set:
    """Started services whose external effect is one the receipts settle; anything else stays a review blocker."""
    settled = set(outcome.get("compensated", [])) | set(outcome.get("acknowledged", []))
    cmd_ids = {e["cmdId"] for e in effects if e["kind"] == "plc" and e["id"] in settled and e.get("cmdId")}
    refs = {e.get("ref") for e in effects if e["id"] in settled and e.get("ref")}
    out = set()
    for w in work:
        if w["id"] not in affected:
            continue
        tool = (defn.activities.get(w["activity_id"]) or {}).get("tool") or ""
        log = w.get("log") or ""
        output = w.get("output") or {}
        # 명령 단계: 그 행이 낸 명령이 정리된(보상 · 사람 확인) 명령이어야 한다. 효과 확인 단계: 읽기만 한다(출력은 회복 여부뿐).
        # 전에는 두 갈래에 「log 에 external … 이 없음」 조건이 더 있었는데, 그 글을 log 에 적는 곳이 없어 늘 참인 죽은 검사였다(전수검사 12-5)
        if tool == "incident:command" and any(command_mark(cid) in log for cid in cmd_ids):
            out.add(w["id"])
        elif tool == "incident:reobserve" and set(output) <= {"recovered"}:
            out.add(w["id"])
        elif tool.startswith("enterprise:"):
            # 업무 거래 단계(정비 요청 · 발주 · 입고 확인 …): 그 행이 결과로 남긴 영수증 번호가 모두 정리된(보상 · 사람 확인) 거래의 것이어야 한다.
            # 아직 거래를 내지 않은 행(입고 예정을 기다리는 입고 확인 — 결과 없음)은 정리할 것이 없다 — 단, 사건의 업무 원장 효과가 하나도 남지
            # 않았을 때만이다(원장에 그 행의 거래가 있었다면 그것도 정리된 것이다). 전에는 정비 요청 영수증(work_order)만 보아, 발주가 나간 처리 건은
            # 발주를 취소해도 발주 · 입고 확인 단계가 「이미 실행된 시스템 단계」로 남아 다시 수행이 막혔다
            mine = {v.get("ref") for v in output.values() if isinstance(v, dict) and v.get("ref")}
            if mine <= refs and (mine or not outcome.get("pending")):
                out.add(w["id"])
    return out


def refused_compensations(receipts: list[dict]) -> set[str]:
    """업무 시스템이 역거래를 거절한(CompensationRefused) 효과 id — 보상으로는 끝낼 수 없어 사람 확인으로 정리한다."""
    return {r["effect"] for x in receipts if x.get("kind") == "compensation" for r in x.get("results") or [] if r.get("refused")}


def resolution(effects: list[dict], receipts: list[dict]) -> dict:
    """Which effects are compensated, acknowledged, or still pending, judged only from durable receipts and the ledger."""
    acknowledged = {}
    for r in receipts:
        if r.get("kind") == "review" and r.get("status") == "RECORDED":
            for e in r.get("effects") or []:
                acknowledged[e["fingerprint"]] = r["request_id"]
    out = {"compensated": [], "acknowledged": [], "pending": []}
    for e in effects:
        if e.get("compensated_by"):
            out["compensated"].append(e["id"])
        elif e["fingerprint"] in acknowledged:
            out["acknowledged"].append(e["id"])
        elif not e.get("superseded"):               # 앞 판단의 명령은 흐름이 이미 이어서 다시 판단했다 — 정리하라고 하지 않는다
            out["pending"].append(e["id"])
    return out


def resolved(effects: list[dict], receipts: list[dict]) -> bool:
    return not resolution(effects, receipts)["pending"]


def _review_level(evidence: dict, approvals: list[dict], role: str) -> tuple[int, int]:
    """(level of the requested role, level the review needs). Levels come from the decisions' own role tables."""
    roles = {}
    for d in evidence.get("decisions") or []:
        roles.update(d.get("roles") or {})
    level = int((roles.get(role) or {}).get("level") or 0)
    need = 0
    for a in approvals:
        if a.get("status") == "DISCARDED":
            continue
        need = max(need, int((roles.get((a.get("payload") or {}).get("role")) or {}).get("level") or 0))
    return level, need


def _mark_refused(effects: list[dict], receipts: list[dict]) -> list[dict]:
    """업무 시스템이 역거래를 거절한 되돌릴 수 있는 효과는 사람 확인 대상으로 보인다(보상 단추 대신 확인 칸) — 거절한 까닭과 함께."""
    refused = refused_compensations(receipts)
    why = {r["effect"]: r.get("error") for x in receipts for r in x.get("results") or [] if r.get("refused")}
    for e in effects:
        if e["id"] in refused and e.get("reversible"):
            e["compensation_refused"], e["refused_reason"] = True, why.get(e["id"])
    return effects


class EffectRuntime:
    """Compensation and review receipts on the instance; mixed into InstanceRuntime."""

    def _effect_case(self, inst):
        if not engine.variables(inst).get("incident") or self.hooks.rework_effects is None:
            raise ValueError("경보로 열린 처리 건이 아니라 확인할 조치가 없습니다")
        evidence = self.hooks.rework_effects(deepcopy(inst))
        approvals = self.repo.list_approvals(inst["proc_inst_id"], self.tenant_id)
        receipts = self.repo.list_effect_receipts(self.tenant_id, inst["proc_inst_id"])
        return evidence, approvals, receipts

    def effects_view(self, proc_inst_id: str) -> dict:
        """조회 — 처리 건 전이 잠금을 잡지 않는다(엔진 · 워커 저장과 다투지 않고, 업무 시스템 원장 HTTP 를 잠금 안에서 기다리지 않는다).
        한 시점의 읽기 전용 스냅숏(다시 수행 미리보기와 같은 repo.read_snapshot)으로 읽는다. 보상 · 확인(쓰기)은 잠금 안에서 다시 읽어 판정한다."""
        with self.repo.read_snapshot():
            inst = self.repo.get_instance(proc_inst_id)
            if not inst or inst.get("tenant_id") != self.tenant_id:
                raise KeyError("no such instance")
            evidence, approvals, receipts = self._effect_case(inst)
            defn = self.definition_for(inst)
        effects = _mark_refused(inventory(evidence), receipts)
        roles = sorted({defn.role_endpoint(a.get("role")) for a in defn.activities.values()
                        if engine.is_human(a) and defn.role_endpoint(a.get("role"))})
        incident = evidence["incident"]
        return {"instance": proc_inst_id, "incident": {k: incident.get(k) for k in ("id", "state", "cmdId", "cleared", "workOrder")},
                "effects": effects, "resolution": resolution(effects, receipts), "receipts": receipts,
                "reopen_required": incident.get("state") != "AWAITING_APPROVAL", "review_roles": roles,
                "scope": "여기서 보는 것만으로는 아무것도 바뀌지 않습니다. 되돌릴 수 있는 거래는 되돌리고, 나머지는 사람이 확인해 정리합니다."}

    def _authorize_review(self, defn, evidence, approvals, by, role, reason):
        """효과 보상 · 확인을 요청할 수 있는 사람인가. 영수증 · 감사 기록에 「설비 상태를 확인한 사람」으로 남고, 그 영수증이 다시 수행의 문을
        연다 — 그래서 승인과 같은 규칙(inbox.check_actor: 사용자 표의 사람이고 내세운 역할의 구성원)으로 확인한다. 전에는 빈 값과 역할 등급만
        봐서 아무 이름 글이나 받았다(새9)."""
        from . import inbox
        human = {defn.role_endpoint(a.get("role")) for a in defn.activities.values() if engine.is_human(a)}
        if not all(isinstance(v, str) and v.strip() for v in (by, role, reason)):
            raise ValueError("담당 역할과 까닭을 적으세요")
        inbox.check_actor(self.repo, self.tenant_id, by, role)
        if role not in human:
            raise PermissionError("이 흐름의 사람 단계를 맡은 역할만 할 수 있습니다")
        level, need = _review_level(evidence, approvals, role)
        if need and level < need:
            raise PermissionError("앞서 승인한 역할과 같거나 더 높은 역할이 확인해야 합니다")

    def compensate_effects(self, proc_inst_id, request_id, by, role, reason, effect_ids=None, now=None):
        """Run the business systems' exact inverses for the reversible effects; durable receipt first, delivery after."""
        request_id = str(uuid.UUID(request_id))
        with self._transition(proc_inst_id):
            inst = self.repo.get_instance(proc_inst_id)
            if not inst or inst.get("tenant_id") != self.tenant_id:
                raise KeyError("no such instance")
            prior = self.repo.get_effect_receipt(self.tenant_id, proc_inst_id, request_id)
            request = {"kind": "compensation", "by": by, "role": role, "reason": reason, "effects": sorted(effect_ids or [])}
            if prior:
                # 영수증 넣기와 결과는 한 트랜잭션이라 저장된 영수증은 늘 끝난 것(DELIVERED · FAILED)이다 — 같은 요청은 그 영수증을 그대로.
                # 실패한 보상을 이어 하려면 새 요청 ID 로 다시 요청한다(이미 보상된 효과는 원장 영수증으로 해결돼 빠진다)
                if prior["request"] != request:
                    raise ValueError("이미 보낸 되돌리기 요청과 내용이 다릅니다. 화면을 새로 고친 뒤 다시 요청하세요")
                return deepcopy(prior)
            evidence, approvals, receipts = self._effect_case(inst)
            self._authorize_review(self.definition_for(inst), evidence, approvals, by, role, reason)
            effects = inventory(evidence)
            pending = set(resolution(effects, receipts)["pending"])
            refused = refused_compensations(receipts)
            chosen = [e for e in effects if e["id"] in pending and e["reversible"] and e["id"] not in refused
                      and (not effect_ids or e["id"] in effect_ids)]
            missing = set(effect_ids or []) - {e["id"] for e in chosen}
            if missing:
                raise ValueError(f"고른 조치 {len(missing)}건은 되돌릴 수 없습니다. 이미 정리했거나, 되돌릴 수 없는 조치거나, 업무 시스템이 되돌리기를 거절한 "
                                 "것입니다. 화면을 새로 고친 뒤 확인으로 정리하세요")
            if not chosen:
                raise ValueError("되돌릴 조치가 없습니다")
            if self.hooks.exec_compensation is None:
                raise ValueError("업무 거래를 되돌리는 기능이 연결되지 않았습니다")
            receipt = {"tenant_id": self.tenant_id, "proc_inst_id": proc_inst_id, "request_id": request_id, "kind": "compensation",
                       "status": "PENDING", "request": request, "effects": deepcopy(chosen), "results": [], "error": None,
                       "history": [{"status": "PENDING", "t": engine.now_iso(now), "by": by, "role": role}]}
            self.repo.insert_effect_receipt(receipt)
            results, failed = [], None
            for e in receipt["effects"]:
                try:
                    tx = self.hooks.exec_compensation({"decision": e["decision"], "skill": e["inverse"], "asset": engine.variables(inst).get("asset"),
                                                       "by": by, "params": {"ref": e["ref"]}, "compensates": e["tx"]})
                    if not isinstance(tx, dict) or not tx.get("id") or tx.get("ref") != e["ref"]:
                        raise ValueError(f"업무 시스템이 되돌린 기록이 원래 거래({e['ref']})의 것이 아닙니다")
                    results.append({"effect": e["id"], "ok": True, "tx": tx.get("id"), "ref": tx.get("ref"), "skill": e["inverse"], "detail": tx.get("detail")})
                except Exception as error:  # noqa: BLE001 — 영수증 · 사건 기록에 그대로 남긴다(삼키지 않음)
                    failed = str(error)[:300]
                    results.append({"effect": e["id"], "ok": False, "skill": e["inverse"], "error": failed,
                                    "raw_error": f"{type(error).__name__}: {str(error)[:300]}", "refused": isinstance(error, CompensationRefused)})
                    break
            receipt.update(results=results, status="FAILED" if failed else "DELIVERED", error=failed)
            receipt["history"].append({"status": receipt["status"], "t": engine.now_iso(now), "error": failed})
            self.repo.update_effect_receipt(receipt)
            self.repo.record_events([{"job_id": "EFFECT_COMPENSATION", "todo_id": None, "proc_inst_id": proc_inst_id, "crew_type": "human",
                                      "event_type": "error" if failed else "task_working",
                                      "data": {"name": "이전 조치 되돌리기 " + ("실패" if failed else "완료"), "request_id": request_id, "by": by, "role": role,
                                               "reason": reason, "results": deepcopy(results)}}])
            v = engine.variables(inst)
            self._after_commit(self.hooks.audit, v.get("asset", "-"), by, "EFFECT_COMPENSATED" if not failed else "EFFECT_COMPENSATION_FAILED",
                               {"instance": proc_inst_id, "request_id": request_id, "results": deepcopy(results)}, incident=v.get("incident"))
            return self.repo.get_effect_receipt(self.tenant_id, proc_inst_id, request_id)

    def review_effects(self, proc_inst_id, request_id, by, role, reason, effect_ids, now=None):
        """A person acknowledges irreversible effects (plant state, shipped lots…). Reversible ones must be compensated instead."""
        request_id = str(uuid.UUID(request_id))
        if not isinstance(effect_ids, list) or not effect_ids:
            raise ValueError("확인한 조치를 고르세요")
        with self._transition(proc_inst_id):
            inst = self.repo.get_instance(proc_inst_id)
            if not inst or inst.get("tenant_id") != self.tenant_id:
                raise KeyError("no such instance")
            request = {"kind": "review", "by": by, "role": role, "reason": reason, "effects": sorted(effect_ids)}
            prior = self.repo.get_effect_receipt(self.tenant_id, proc_inst_id, request_id)
            if prior:
                if prior["request"] != request:
                    raise ValueError("이미 보낸 확인 요청과 내용이 다릅니다. 화면을 새로 고친 뒤 다시 요청하세요")
                return deepcopy(prior)
            evidence, approvals, receipts = self._effect_case(inst)
            self._authorize_review(self.definition_for(inst), evidence, approvals, by, role, reason)
            effects = {e["id"]: e for e in inventory(evidence)}
            pending = set(resolution(list(effects.values()), receipts)["pending"])
            unknown = [i for i in effect_ids if i not in effects]
            if unknown:
                raise ValueError(f"고른 조치 {len(unknown)}건이 지금 목록에 없습니다. 화면을 새로 고치세요")
            refused = refused_compensations(receipts)
            reversible = [i for i in effect_ids if effects[i]["reversible"] and not effects[i].get("compensated_by") and i not in refused]
            if reversible:
                raise ValueError(f"고른 조치 가운데 {len(reversible)}건은 되돌릴 수 있습니다. 확인이 아니라 되돌리기로 정리하세요")
            if any(i not in pending for i in effect_ids):
                raise ValueError("이미 정리한 조치가 들어 있습니다. 화면을 새로 고치세요")
            if evidence["incident"].get("state") == "AWAITING_ACK":
                raise ValueError("설비의 답을 기다리는 명령은 답이 온 뒤에 확인할 수 있습니다")
            receipt = {"tenant_id": self.tenant_id, "proc_inst_id": proc_inst_id, "request_id": request_id, "kind": "review", "status": "RECORDED",
                       "request": request, "effects": [deepcopy(effects[i]) for i in effect_ids], "results": [],
                       "error": None, "history": [{"status": "RECORDED", "t": engine.now_iso(now), "by": by, "role": role,
                                                   "incident": {k: evidence["incident"].get(k) for k in ("id", "state", "cmdId", "ack", "cleared")}}]}
            self.repo.insert_effect_receipt(receipt)
            self.repo.record_events([{"job_id": "EFFECT_REVIEW", "todo_id": None, "proc_inst_id": proc_inst_id, "crew_type": "human",
                                      "event_type": "task_working", "data": {"name": "이전 조치 확인", "request_id": request_id, "by": by,
                                                                             "role": role, "reason": reason, "effects": effect_ids}}])
            v = engine.variables(inst)
            self._after_commit(self.hooks.audit, v.get("asset", "-"), by, "EFFECT_ACKNOWLEDGED",
                               {"instance": proc_inst_id, "request_id": request_id, "effects": effect_ids, "reason": reason}, incident=v.get("incident"))
            return self.repo.get_effect_receipt(self.tenant_id, proc_inst_id, request_id)   # the stored row: first response == replay
