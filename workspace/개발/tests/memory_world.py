"""처리 건 엔진을 DB · 설비 · AI 없이 끝까지 돌리는 시험 대역.

엔진 코드는 실제 것이다: procsvc.main 의 문맥(사건 전이 · 승인 확인 · 명령 송신 · 업무 거래), instance_mode._hooks, InstanceRuntime, 흐름 가져오기 검사
(bpmn_import.check), 정의 검사 · 배포. 대신하는 것은 넷이다:
  * 업무 DB        → MemoryRepo: PgRepo 의 메서드를 파이썬 목록으로(처리 건 거래가 실패하면 되돌린다)
  * HTTP 서비스    → Http: urllib.request.urlopen 을 받아 업무 시스템 · 설비 시뮬레이터 · 판단 서비스(승인 현재 조건 · 바꾼 값으로 다시 보기)로 답한다. 닿지 않음 · 거절을 낼 수 있다
  * 설비 · 시계열  → World.values(태그 값) · 경보 해제 · 명령 응답을 시험이 정한다
  * AI 에이전트    → World.judge: 판단 단계를 맡아 시험이 준 조치 후보로 판단을 내고 결과를 저장한다
  시계는 엔진의 주입 시계 하나다(World.clock) — 기다리지 않고 앞으로 옮긴다."""
from __future__ import annotations

import io
import json
import os
import urllib.error
import urllib.request
import uuid
from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path

os.environ.setdefault("SUPABASE_DSN", "postgresql://none@127.0.0.1:1/none")
os.environ.setdefault("PG_DSN", "postgresql://none@127.0.0.1:1/none")
os.environ.setdefault("PROCESS_CALLER_TOKEN", "test-caller")
os.environ.setdefault("CMD_FINGERPRINT_KEY", "test-fingerprint-key-0123456789abcdef")

import procsvc                                                                       # noqa: E402
from conftest import PORTS                                                            # noqa: E402
from procsvc import bpmn_import, current_approval, decision_reviews, decisions, engine, instance_mode, main, mcp_check    # noqa: E402

PROCSVC = Path(procsvc.__path__[0])
COURSE = json.loads((PROCSVC / "course_flows.json").read_text(encoding="utf8"))
BASE = json.loads((PROCSVC.parent / "definitions" / "anomaly_response_v22.json").read_text(encoding="utf8"))
UTC = timezone.utc
ME = "user:me"

ROLES = {"role:operator": ("운전원", 1), "role:purchasing": ("구매 담당", 2), "role:maint-mgr": ("설비보전팀장", 3), "role:purchasing-mgr": ("구매팀장", 3),
         "role:prod-mgr": ("생산관리자", 3)}
AGENTS = {"agent:cooling": "냉각 긴급 대응 에이전트", "agent:pm-plan": "정기 정비 에이전트", "agent:spare-buy": "예비품 구매 에이전트", "sys:agent": "인공지능 에이전트"}


def iso(t: datetime) -> str:
    return t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def at(text: str) -> datetime:
    t = datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=UTC)


# ---------------------------------------------------------------- 업무 DB
class MemoryRepo:
    """PgRepo 대역 — 실제 SQL 과 같은 조건으로 고르고, 처리 건 거래(instance_transaction)가 실패하면 그 안의 쓰기를 되돌린다."""

    def __init__(self):
        self.instances, self.items, self.events, self.approvals = {}, {}, [], {}
        self.definitions, self.heads, self.deployments = [], {}, []
        self.notes, self.receipts, self.reworks, self.maps = [], {}, {}, {}
        self.users = [{"id": r, "username": n, "is_agent": False, "role": "manager"} for r, (n, _) in ROLES.items()]
        self.users += [{"id": a, "username": n, "is_agent": True, "agent_type": "agent"} for a, n in AGENTS.items()]
        self.users += [{"id": ME, "username": "담당자", "is_agent": False, "role": "manager"}]
        self.members = [{"role_id": r, "user_id": ME} for r in ROLES]
        self._depth, self._seq = 0, 0

    #: 거래 하나가 되돌리는 표
    TABLES = ("instances", "items", "events", "approvals", "receipts", "reworks", "notes")

    @contextmanager
    def instance_transaction(self, tenant_id, pid):
        if self._depth:
            raise RuntimeError("nested storage transaction")
        saved = {t: deepcopy(getattr(self, t)) for t in self.TABLES}
        self._depth = 1
        try:
            yield
        except BaseException:
            for t, rows in saved.items():
                setattr(self, t, rows)
            raise
        finally:
            self._depth = 0

    @contextmanager
    def event_transaction(self, key):
        yield

    @contextmanager
    def read_snapshot(self):
        yield

    def _stamp(self):
        self._seq += 1
        return self._seq

    # ---- 정의 · 배포
    def upsert_proc_def(self, definition, tenant_id="hyd"):
        did, version = definition["processDefinitionId"], str(definition["version"])
        same = next((d for d in self.definitions if d["id"] == did and d["prod_version"] == version), None)
        if same is None:
            self.definitions.append({"id": did, "name": definition.get("processDefinitionName"), "prod_version": version, "definition": deepcopy(definition),
                                     "tenant_id": tenant_id, "registered_at": self._stamp()})
        elif same["definition"] != definition:
            raise ValueError("같은 판본에 다른 원문")

    def get_proc_def(self, def_id, tenant_id="hyd", *, version=None):
        rows = [d for d in self.definitions if d["id"] == def_id and (version is None or d["prod_version"] == str(version))]
        return deepcopy(rows[-1]) if rows else None

    def list_definitions(self, tenant_id="hyd"):
        return deepcopy(self.definitions)

    def registered_versions(self, tenant_id="hyd"):
        return [(d["id"], d["prod_version"]) for d in self.definitions]

    def deployed_version(self, def_id, tenant_id="hyd"):
        return (self.heads.get(def_id) or {}).get("prod_version")

    def record_deployment(self, def_id, version, tenant_id, *, action, actor, reason, class_flow=False):
        row = {"definition_id": def_id, "version": version, "previous_version": self.deployed_version(def_id), "action": action, "actor": actor, "reason": reason,
               "created_at": self._stamp()}
        self.deployments.append(row)
        self.heads[def_id] = {"id": def_id, "prod_version": version, "class_flow": class_flow, "deployed_at": row["created_at"], "last_action": action, "deployed_by": actor}
        return row

    def list_deployments(self, def_id, tenant_id="hyd", limit=50):
        return [d for d in reversed(self.deployments) if d["definition_id"] == def_id]

    def deployed_heads(self, tenant_id="hyd"):
        return sorted(deepcopy(list(self.heads.values())), key=lambda h: -h["deployed_at"])

    # ---- 사람
    def list_users(self, ids=None, tenant_id="hyd"):
        return deepcopy([u for u in self.users if ids is None or u["id"] in ids])

    def list_role_members(self, tenant_id, role_id=None):
        return deepcopy([m for m in self.members if role_id is None or m["role_id"] == role_id])

    def get_agent_map(self, tenant_id, def_id, activity_id):
        return self.maps.get((def_id, activity_id))

    def list_agent_map(self, *args, **kwargs):
        return []

    # ---- 처리 건
    def insert_instance(self, inst):
        self.instances[inst["proc_inst_id"]] = json.loads(json.dumps(dict(inst, is_deleted=False, _n=self._stamp()), ensure_ascii=False, default=str))

    def update_instance(self, inst):
        self.instances[inst["proc_inst_id"]].update(json.loads(json.dumps(inst, ensure_ascii=False, default=str)))

    def get_instance(self, pid):
        return deepcopy(self.instances.get(pid))

    @staticmethod
    def _value(inst, key):
        return next((v.get("value") for v in inst.get("variables_data") or [] if v.get("key") == key), None)

    def list_instances(self, status=None, limit=100, tenant_id=None, incident_id=None, asset=None):
        rows = [i for i in self.instances.values() if not i["is_deleted"] and (status is None or i["status"] == status)
                and (incident_id is None or self._value(i, "incident") == incident_id) and (asset is None or self._value(i, "asset") == asset)]
        return deepcopy(sorted(rows, key=lambda i: -i["_n"])[:limit])

    def running_incident_cases(self, tenant_id):
        return [{"proc_inst_id": i["proc_inst_id"], "incident": self._value(i, "incident")} for i in self.instances.values()
                if i["status"] == "RUNNING" and not i["is_deleted"] and self._value(i, "incident")]

    def open_alert_cases(self, tenant_id, asset, pattern):
        return [{"proc_inst_id": i["proc_inst_id"]} for i in self.instances.values() if i["status"] == "RUNNING" and not i["is_deleted"]
                and (self._value(i, "alert") or {}).get("asset") == asset and (self._value(i, "alert") or {}).get("pattern") == pattern]

    def find_event_instance(self, tenant_id, def_id, event_id):
        return deepcopy(next((i for i in self.instances.values() if i["proc_def_id"] == def_id and i.get("start_event_id") == event_id), None))

    def find_active_coalesced_instance(self, *args):
        return None

    # ---- 단계 행
    def insert_workitems(self, items):
        for w in items:
            self.items.setdefault(w["id"], json.loads(json.dumps(dict(w, _n=self._stamp()), ensure_ascii=False, default=str)))

    def update_workitem(self, item):
        self.items[item["id"]].update(json.loads(json.dumps(item, ensure_ascii=False, default=str)))

    def get_workitem(self, wid):
        return deepcopy(self.items.get(wid))

    def list_workitems(self, proc_inst_id=None, status=None, user_id=None, agent_orch=None, limit=200, tenant_id=None, newest=False):
        rows = [w for w in self.items.values() if (proc_inst_id is None or w["proc_inst_id"] == proc_inst_id) and (status is None or w["status"] == status)
                and (user_id is None or w.get("user_id") == user_id) and (agent_orch is None or w.get("agent_orch") == agent_orch)]
        return deepcopy(sorted(rows, key=lambda w: (w.get("start_date") or "", w["_n"]))[:limit])

    def _stuck(self, w):
        failed = w["status"] == "SUBMITTED" and (self.approvals.get(w["id"]) or {}).get("status") == "FAILED"
        return dict(w, approval_failed=failed) if w["status"] == "PENDING" or failed or (w["status"] == "IN_PROGRESS" and w.get("draft_status") in ("FAILED", "CANCELLED")) else None

    def stuck_workitems(self, tenant_id, pids=None):
        rows = [self._stuck(w) for w in self.items.values() if w.get("tool") is not None and (self._running(w) if pids is None else w["proc_inst_id"] in pids)]
        return deepcopy([w for w in rows if w])

    def people_workitems(self, tenant_id, status, limit):
        rows = [self._stuck(w) or w for w in self.items.values() if self._running(w)]
        return deepcopy([w for w in rows if (w.get("tool") is not None and "approval_failed" in w)
                         or (w["status"] == status and (w.get("draft_status") == "HUMAN_ASKED" or w.get("tool") is None
                                                        or not (w.get("agent_orch") or w.get("agent_mode") or str(w.get("user_id") or "").startswith("sys:"))))][-limit:])

    def settle_task_notifications(self, tenant_id, pid=None):
        done = 0
        for n in self.notes:
            wi = self.items.get(n["url"].rsplit("/", 1)[-1]) if n["type"] in ("task_assigned", "task_late", "step_stuck", "workitem_bpm") else None
            if n.get("is_read") or wi is None or pid not in (None, wi["proc_inst_id"]):
                continue
            if not (self._running(wi) and (wi["status"] == "IN_PROGRESS" if n["type"] in ("task_assigned", "task_late") else self._stuck(wi) if n["type"] == "step_stuck"
                                           else wi.get("draft_status") == "HUMAN_ASKED")):
                n["is_read"], done = True, done + 1
        return done

    def _running(self, w):
        inst = self.instances[w["proc_inst_id"]]
        return inst["status"] == "RUNNING" and not inst["is_deleted"]

    def release_engine_claims(self, consumer, tenant_id):
        rows = [w for w in self.items.values() if w["status"] == "SUBMITTED" and w.get("consumer") == consumer]
        for w in rows:
            w["consumer"] = None
        return len(rows)

    def claim_submitted(self, consumer, limit=10, tenant_id=None):
        rows = [w for w in self.items.values() if w["status"] == "SUBMITTED" and w.get("consumer") is None and self._running(w)][:limit]
        for w in rows:
            w["consumer"] = consumer
        return deepcopy(rows)

    def waiting_services(self, tenant_id, now, after_id=None, limit=100):
        from procsvc.procdb import SERVICE_QUEUE_TOOLS
        rows = [w for w in self.items.values() if self._running(w) and w["status"] == "SUBMITTED" and w.get("agent_orch") == "hyd-process" and w.get("consumer")
                and not w.get("output") and w.get("tool") in SERVICE_QUEUE_TOOLS and (not w.get("due_date") or at(w["due_date"]) <= now)
                and (after_id is None or w["id"] > after_id)]
        return deepcopy(sorted(rows, key=lambda w: w["id"])[:limit])

    def due_timers(self, tenant_id, now, limit=100):
        rows = [w for w in self.items.values() if self._running(w) and w["status"] == "IN_PROGRESS" and w.get("agent_orch") == "hyd-process"
                and w.get("user_id") == "sys:process" and w.get("due_date") and at(w["due_date"]) <= now]
        return deepcopy(sorted(rows, key=lambda w: (w["due_date"], w["id"]))[:limit])

    def expire_worker_leases(self, *args):
        return 0

    # ---- 기록 · 알림
    def record_events(self, rows):
        for r in rows:
            self.events.append(json.loads(json.dumps({"id": str(uuid.uuid4()), **r, "timestamp": self._stamp()}, ensure_ascii=False, default=str)))

    def record_service_progress(self, tenant_id, pid, todo_id, consumer, rows):
        self.record_events(rows)

    def list_events(self, proc_inst_id=None, todo_id=None, limit=500, before=None):
        rows = [e for e in self.events if (proc_inst_id is None or e.get("proc_inst_id") == proc_inst_id) and (todo_id is None or e.get("todo_id") == todo_id)]
        return deepcopy(rows if limit is None else rows[-limit:])

    def insert_notification(self, note):
        self.notes.append(deepcopy(note))
        return note

    def insert_assignment(self, row):
        return row

    # ---- 승인 기록(승인 단계마다 하나)
    def insert_approval(self, row):
        if row["todo_id"] in self.approvals or self.one_per_decision and any(a["decision_id"] == row["decision_id"] for a in self.approvals.values()):
            raise ValueError("decision already has an approval intent or ownership mismatch")
        self.approvals[row["todo_id"]] = json.loads(json.dumps(dict(row, created_at=iso(datetime.now(UTC)), _n=self._stamp()), ensure_ascii=False, default=str))

    @property
    def one_per_decision(self):
        """판단마다 하나라는 제약(process_approval_outbox 의 unique (tenant_id, decision_id))이 아직 있는가 — 마이그레이션 폴더가 말한다."""
        files = sorted((PROCSVC.parents[1] / "supabase" / "migrations").glob("*.sql"))
        return not any("drop constraint if exists process_approval_outbox_tenant_id_decision_id_key" in f.read_text(encoding="utf8") for f in files[-6:])

    def get_approval(self, todo_id, tenant_id):
        return deepcopy(self.approvals.get(todo_id))

    def update_approval(self, row):
        self.approvals[row["todo_id"]].update(json.loads(json.dumps(row, ensure_ascii=False, default=str)))

    def list_approvals(self, pid, tenant_id):
        return deepcopy(sorted((a for a in self.approvals.values() if a["proc_inst_id"] == pid), key=lambda a: a["_n"]))

    def pending_approvals(self, tenant_id, after_id=None, limit=100):
        rows = [a for a in self.approvals.values() if a["status"] == "PENDING" and self.instances[a["proc_inst_id"]]["status"] == "RUNNING"
                and self.items[a["todo_id"]]["status"] == "SUBMITTED" and (after_id is None or a["todo_id"] > after_id)]
        return deepcopy(sorted(rows, key=lambda a: a["todo_id"])[:limit])

    # ---- 다시 수행 · 이전 조치
    def insert_effect_receipt(self, row):
        self.receipts[row["request_id"]] = deepcopy(row)

    def update_effect_receipt(self, row):
        self.receipts[row["request_id"]].update(deepcopy(row))

    def get_effect_receipt(self, tenant_id, pid, request_id):
        return deepcopy(self.receipts.get(request_id))

    def list_effect_receipts(self, tenant_id, pid):
        return deepcopy([r for r in self.receipts.values() if r["proc_inst_id"] == pid])

    def insert_rework(self, row):
        self.reworks[row["request_id"]] = deepcopy(row)

    def get_rework(self, *args):
        return deepcopy(self.reworks.get(args[-1]))

    def list_reworks(self, tenant_id, pid):
        return deepcopy([r for r in self.reworks.values() if r["proc_inst_id"] == pid])

    # ---- 그래프 반영은 하지 않는다
    @contextmanager
    def projection_snapshot(self, tenant_id, pid):
        yield None

    def pending_projections(self, tenant_id, limit=20):
        return []

    def projection_status(self, *args):
        return None

    def enqueue_projection_cleanup(self, *args):
        pass

    def enqueue_incident_projections(self, *args):
        pass


# ---------------------------------------------------------------- HTTP 서비스
class Http:
    """업무 시스템 · 설비 시뮬레이터 · 판단 서비스. down = 닿지 않는 서비스 이름들, refuse = {거래: 거절 까닭}."""

    def __init__(self, world):
        self.world, self.down, self.refuse, self.calls = world, set(), {}, []
        self.stock = {"P-PMP-SEAL": {"part_no": "P-PMP-SEAL", "name": "펌프 축 씰 키트", "on_hand": 4, "reserved": 0, "on_order": 0, "reorder_point": 10}}
        self.quotes = [{"supplier": "sup:b-oem", "name": "B-OEM (순정)", "price": 20, "lead_d": 3, "avl": True, "fail_rate": 0.0},
                       {"supplier": "sup:c-cheap", "name": "C상사", "price": 8, "lead_d": 5, "avl": True, "fail_rate": 0.2}]
        self.pm = {a: {"asset": a, "pm_alert": a != "HYD-01"} for a in ("HYD-01", "HYD-02", "HYD-03")}
        self.orders, self.purchases, self.ledger, self.restored = {}, {}, [], []
        self.standards = [{"sop": "SOP-COOL-14", "part_no": None, "part_qty": 0}]

    def __call__(self, request, timeout=None, **kwargs):
        url = request if isinstance(request, str) else request.full_url
        data = None if isinstance(request, str) or request.data is None else json.loads(request.data)
        host, _, path = url.split("//", 1)[1].partition("/")
        name, _, port = host.partition(":")
        service = next((s for s, p in PORTS.items() if str(p) == port), name)      # 이 시험 묶음의 주소(conftest PORTS — 127.0.0.1 의 포트마다 서비스 하나) → 서비스 이름
        self.calls.append((service, "/" + path, data))
        if service in self.down:
            raise urllib.error.URLError(ConnectionRefusedError(111, "Connection refused"))
        answer = {"enterprise-sim": self._enterprise, "plant-sim": self._plant, "agent": self._agent}[service](path, data)
        return io.BytesIO(json.dumps(answer, ensure_ascii=False).encode()) if not isinstance(answer, Exception) else self._raise(answer)

    @staticmethod
    def _raise(error):
        raise error

    @staticmethod
    def _refused(text, status=400):
        return urllib.error.HTTPError("http://x", status, "refused", {}, io.BytesIO(json.dumps({"detail": text}, ensure_ascii=False).encode()))

    def _agent(self, path, body):
        if path.endswith("choice-preview"):
            return self._reviewed(**body)
        if self.world.refuse_approval:
            return {"allowed": False, "decision": body["decision"]["id"], "option": body["option"], "reasons": [self.world.refuse_approval]}
        return {"allowed": True, "decision": body["decision"]["id"], "option": body["option"]}

    def _reviewed(self, decision, option, parameters):
        """[예측 다시 보기]의 답(agentsvc.approval.preview 의 꼴): 고른 안 하나를 바꾼 값으로 다시 계산한 판단. 그 값으로 다시 매긴 순위의 1등은 시험이 정한다(World.ranked_now)."""
        from agentsvc.approval import _parameterized
        card = next(o for o in decision["options"] if o["id"] == option)
        now, values = _parameterized(card, parameters)
        now["reviewed_choice"] = {"parameters": values, "reference_name": card["name"], "reference_actions": card["actions"]}
        return dict(decision, options=[now], recommended=self.world.ranked_now or decision["recommended"])

    def _plant(self, path, body):
        self.restored.append(body)
        self.world.on_restore(body)
        return {"targets": [t for t in body["targets"] if t != "sv:not-modeled"], "not_modeled": [t for t in body["targets"] if t == "sv:not-modeled"]}

    def _stock(self, part):
        s = self.stock[part]
        available = s["on_hand"] - s["reserved"] + s["on_order"]
        return dict(s, available=available, below_reorder_point=available < s["reorder_point"])

    def _enterprise(self, path, body):
        from urllib.parse import parse_qs, urlsplit
        parts = urlsplit("/" + path)
        q = {k: v[0] for k, v in parse_qs(parts.query).items()}
        if parts.path == "/api/exec":
            return self._execute(body)
        if parts.path == "/api/transactions":
            return [t for t in self.ledger if t["decision"] == q.get("decision")]
        if parts.path == "/scm/quotes":
            return {"system": "SCM", "facts": {}, "records": deepcopy(self.quotes)}
        if parts.path == "/erp/spare_stock":
            return {"system": "ERP", "facts": self._stock(q["part"]), "records": [self._stock(q["part"])]}
        if parts.path == "/cmms/pm_status":
            return {"system": "CMMS", "facts": self.pm[q["asset"]], "records": list(self.pm.values())}
        if parts.path == "/cmms/tasks":
            return {"system": "CMMS", "facts": {}, "records": self.standards}
        if parts.path.startswith("/erp/purchase_orders/"):
            return {"system": "ERP", "facts": self.purchases[parts.path.rsplit("/", 1)[1]], "records": []}
        return self._refused(f"없는 주소입니다: {parts.path}", 404)

    #: 되돌리기 계약(업무 DB ent.skill_contracts): 거래 → (되돌리는 거래, 되돌릴 수 없는 까닭)
    CONTRACTS = {"schedule-maintenance": ("skill:cancel-work-order", None), "schedule-maintenance-scoped": ("skill:cancel-maintenance-scoped", None),
                 "procure-part": ("skill:cancel-purchase-request", None), "complete-maintenance": (None, "정비는 현장에서 이미 했으므로 되돌릴 수 없습니다"),
                 "receive-goods": (None, "물건이 이미 창고에 들어와 되돌릴 수 없습니다. 반품은 따로 처리합니다"), "delay-delivery": (None, "공급사가 알린 납기 변경이라 되돌리지 않습니다")}

    def _compensate(self, body, ref):
        row = self.purchases.get(ref) or self.orders[ref]
        if row["status"] not in ("발주함 · 입고 대기", "접수됨"):
            return self._refused(f"{ref}는 지금 상태({row['status']})에서 취소할 수 없습니다")
        row["status"] = "취소"
        self.ledger.append({"id": f"TX-{len(self.ledger) + 1}", "decision": body["decision"], "skill": body["skill"], "ref": ref, "detail": f"{ref} 취소", "asset": body["asset"],
                            "compensates": body["compensates"], "inverse": None, "irreversible_reason": None})
        return {k: self.ledger[-1][k] for k in ("id", "ref", "detail")}

    def _execute(self, body):
        """ent.exec_skill 과 같은 규칙: 같은 판단의 같은 거래는 처음 결과를 돌려주고, 안이나 내용이 다르면 거절한다(멱등 충돌)."""
        skill, p, asset = body["skill"].split(":")[1], body["params"], body["asset"]
        if body.get("compensates"):
            return self._compensate(body, p["ref"])
        if skill in self.refuse:
            return self._refused(self.refuse[skill])
        prior = next((t for t in self.ledger if body.get("decision") and t["decision"] == body["decision"] and t["skill"] == body["skill"]), None)
        said = {k: body.get(k) for k in ("option", "asset", "params")}
        if prior and prior["said"] != said:
            return self._refused("같은 판단의 같은 거래가 다른 입력으로 이미 실행됐습니다(멱등 충돌)")
        if prior:
            return deepcopy({k: prior[k] for k in ("ref", "detail", "after")})
        n, before = len(self.ledger) + 1, None
        if skill == "schedule-maintenance":
            ref = f"WO-{n:04d}"
            label = p.get("window") or p.get("window_id")
            after = {"id": ref, "asset": asset, "task": p["task"], "window_label": label, "window_starts_at": self.world.windows.get(p.get("window_id")), "sop": p.get("sop")}
            after["status"] = "접수됨"
            self.orders[ref] = dict(after)
            detail = f"{asset} {p['task']} · {label}"
        elif skill == "schedule-maintenance-scoped":
            rows = [{"id": f"WO-{n:04d}-{i}", "ref": f"WO-{n:04d}-{i}", "asset": a["asset"], "window_label": "예정된 정비 시간",
                     "window_starts_at": p["plan"]["window"].get("starts_at")} for i, a in enumerate(p["plan"]["assets"], 1)]
            for a in p["plan"]["assets"]:
                self.pm[a["asset"]]["pm_alert"] = False
            ref, after, detail = rows[0]["ref"], {"plan": p["plan"], "orders": rows}, " · ".join(a["asset"] for a in p["plan"]["assets"]) + " 정기 정비"
        elif skill == "complete-maintenance":
            ref = p["ref"]
            self.orders[ref]["status"] = "완료"
            detail, after = f"{asset} 정비 요청 {ref} 완료 · {self.orders[ref]['task']}", dict(self.orders[ref])
        elif skill == "procure-part":
            ref, quote = f"PR-{n:04d}", next(x for x in self.quotes if x["supplier"] == p["supplier"])
            after = {"id": ref, "part_no": p["part_no"], "part": self.stock[p["part_no"]]["name"], "qty": p["qty"], "lead_d": quote["lead_d"], "delay_d": 0, "supplier": p["supplier"], "status": "발주함 · 입고 대기"}
            self.purchases[ref] = after
            self.stock[p["part_no"]]["on_order"] += p["qty"]
            detail = f"{p['qty']}개 발주 · {quote['name']}"
        elif skill == "receive-goods":
            order, quote = self.purchases[p["ref"]], next(x for x in self.quotes if x["supplier"] == self.purchases[p["ref"]]["supplier"])
            before = deepcopy(order)
            ref, bad = f"GR-{n:04d}", round(order["qty"] * quote["fail_rate"])
            s = self.stock[order["part_no"]]
            s["on_order"], s["on_hand"] = s["on_order"] - order["qty"], s["on_hand"] + order["qty"] - bad
            after = {"id": ref, "part_no": order["part_no"], "qty": order["qty"] - bad, "ordered_qty": order["qty"], "rejected_qty": bad}
            detail = f"{order['qty'] - bad}개 입고"
            order["status"] = "부분 입고" if bad else "입고 완료"
        elif skill == "delay-delivery":
            order = self.purchases[p["ref"]]
            before = deepcopy(order)
            order["delay_d"] += p["days"]
            ref, detail, after = p["ref"], f"발주 {p['ref']} 납기 {p['days']}일 지연 통보", deepcopy(order)
        else:
            return self._refused(f"없는 거래입니다: {skill}")
        inverse, fixed = self.CONTRACTS[skill]
        self.ledger.append({"id": f"TX-{n}", "decision": body.get("decision"), "skill": body["skill"], "ref": ref, "detail": detail, "before": before, "after": deepcopy(after),
                            "asset": asset, "system": body.get("system"), "option": body.get("option"), "said": deepcopy(said), "compensates": None,
                            "inverse": inverse, "irreversible_reason": fixed})
        return {"ref": ref, "detail": detail, "after": deepcopy(after)}


# ---------------------------------------------------------------- 이벤트 루프 대역
class Loop:
    """main.loop 대역 — 작업 스레드에 맡긴 처리 건 갱신(instance_mode._schedule)을 지금 하던 일이 끝난 뒤 이 스레드에서 차례로 돌린다."""

    def __init__(self):
        self.queue = []

    def is_closed(self):
        return False

    def call_soon_threadsafe(self, fn):
        self.queue.append(fn)

    def run_in_executor(self, _, fn, *args):
        error = None
        try:
            fn(*args)
        except Exception as e:  # noqa: BLE001
            error = e

        class Done:
            def add_done_callback(self, cb):
                cb(self)

            def cancelled(self):
                return False

            def exception(self):
                return error
        return Done()

    def pump(self):
        while self.queue:
            self.queue.pop(0)()


class Reviews(dict):
    """미리 본 판단의 저장소(store.put_review · get_review) 대역."""

    def put_review(self, review):
        self[review["id"]] = deepcopy(review)

    def get_review(self, review_id):
        return deepcopy(self[review_id])


# ---------------------------------------------------------------- 학생 PC 한 대
class World:
    def __init__(self, monkeypatch, time_scale=20.0, start=None):
        """start = 시계가 시작하는 때(기본은 지금). 같은 이야기를 여러 번 돌려 글까지 견줄 때 같은 때에서 시작한다 — 예정 시각이 든 글이 분이 바뀌는 순간에 달라지지 않게."""
        self.repo, self.loop, self.http = MemoryRepo(), Loop(), Http(self)
        self.time = start or datetime.now(UTC)
        self.values = {a: {"TS1": 63.0} for a in ("HYD-01", "HYD-02", "HYD-03")}
        self.commands, self.mails, self.refuse_approval, self.unreadable = [], [], None, set()
        self.windows = {"MW-NEXT": iso(self.time + timedelta(hours=9))}
        self.outside, self.heals, self.reviews, self.ranked_now = {}, {}, Reviews(), None
        self.affects = {"SOP-COOL-14": [{"id": "sv:fin-fouling", "name": "쿨러 핀 오염도", "kind": "disturbance", "sign": -1}], "SOP-FAN-11": []}
        for name in ("incidents", "book"):
            getattr(main, name).clear()
        del main.audit_log[:]
        put = monkeypatch.setattr
        put(main, "store", None)
        put(main, "_review_service", lambda: decision_reviews.DecisionReviews(self.reviews, main.book, main.incidents, current_approval.preview))
        put(main, "loop", self.loop)
        put(main, "TIME_SCALE", time_scale)
        put(main, "_send_and_wait", self._send)
        put(main, "_send_logged", lambda *a, **k: None)
        put(main, "_q", self._cypher)
        put(main, "latest_tag", self._latest)
        put(main, "tag_series", lambda asset, tag, since, until=None: [(iso(self.time), self.values[asset][tag])])
        put(main, "outside_record", lambda asset: deepcopy(self.outside.get(asset)))
        put(urllib.request, "urlopen", self.http)
        put(instance_mode, "_attach_diagrams", lambda *a: None)
        put(mcp_check, "call_effect", self._mail)
        self.rt = instance_mode.build(main.instance_context(), repo=self.repo, clock=lambda: self.time)
        #: PC 가 바빠 아직 제 차례가 오지 않은 시스템 단계의 이름 — 비울 때까지 실행하지 않는다(시계가 울린 뒤의 알림보다 승인 · 명령 · 결과 보고가 먼저 끝나는 차례를 만든다)
        self.waiting_turn, run = set(), self.rt._run_service
        self.rt._run_service = lambda inst, wi, now: None if wi["activity_name"] in self.waiting_turn else run(inst, wi, now)

    # ---- 대역이 답하는 것
    def _send(self, topic, key, value):
        if value.get("cmdId"):
            self.commands.append(value)

    def _cypher(self, query, **params):
        if "AFFECTS" in query and params.get("sop"):
            return [{"name": {"SOP-COOL-14": "쿨러 핀 세척", "SOP-FAN-11": "쿨러 팬 점검"}.get(params["sop"], params["sop"]), "affects": self.affects.get(params["sop"], [])}]
        return []

    def _latest(self, asset, tag):
        if tag in self.unreadable:
            raise main.TagReadError("시계열 DB에 닿지 못했습니다")
        return self.values[asset].get(tag)

    def _mail(self, spec, tool, arguments, **kwargs):
        if "effects-mcp" in self.http.down:
            # 닫힌 포트에 실제로 부른 mcp_check.call_effect 의 답 그대로
            return {"status": "failed", "error": "effects-mcp:8096에서 답하는 서버가 없습니다. 서버가 켜져 있는지, 주소와 포트가 맞는지 확인하세요", "error_kind": "down", "sent": False}
        self.mails.append(arguments)
        return {"status": "ok", "sent": True, "idempotent": True, "result": {"text": "보냄"}}

    def on_restore(self, body):
        """정비가 고친 뒤의 설비: 시험이 heals 에 적은 값으로 간다(적지 않았으면 그대로)."""
        if body["targets"]:
            self.values[body["asset"]].update(self.heals.get(body["asset"], {}))

    # ---- 흐름
    def catalog(self):
        return bpmn_import.catalog(BASE, self.repo.list_users(None, "hyd"))

    def check(self, xml, mapping, def_id, version="1"):
        return bpmn_import.check(bpmn_import.parse_bpmn(xml), mapping, {
            "catalog": self.catalog(), "definition_id": def_id, "version": version, "file_name": "a.bpmn", "xml_sha256": bpmn_import.xml_sha256(xml), "name": None,
            "taken_names": {}, "other_names": set(), "ai": None})

    def deploy(self, xml, mapping, def_id, version="1", class_flow=False):
        """흐름 가져오기 검사 → 등록 → 배포. 검사가 막으면 그 까닭으로 실패한다."""
        got = self.check(xml, mapping, def_id, version)
        assert got["ok"], [p["reason"] for p in got["problems"]]
        self.rt.register_definition(got["definition"])
        self.rt.deploy_definition(def_id, version, ME, "시험", class_flow=class_flow)
        return self.rt.definition_for({"tenant_id": "hyd", "proc_def_id": def_id, "proc_def_version": version})

    def deploy_course(self, key):
        _, xml, mapping = COURSE[key]
        return self.deploy(xml, mapping, key, class_flow=True)

    # ---- 바깥에서 오는 일
    def alert(self, pattern="COOLER_DEGRADATION", asset="HYD-01", evidence=None, alert_id=None):
        alert = {"state": "RAISE", "alertId": alert_id or f"AL-{uuid.uuid4().hex[:8]}", "asset": asset, "pattern": pattern, "t": iso(self.time),
                 "evidence": evidence or {}}
        if pattern in ("SPARE_BELOW_MIN", "PM_DUE"):
            from procsvc import business_monitor
            alert["source"] = business_monitor.PATTERNS[pattern]["source"]
        if pattern == "OIL_ANALYSIS":
            from procsvc import human_alert
            alert["source"] = human_alert.HUMAN_SOURCE
        got = self.rt.receive_alert(alert, self.rt.alert_policy(pattern))
        self.tick()
        return Case(self, got["instance"], alert, got)

    def clear(self, alert):
        main._apply_source_event({"kind": "CLEAR", "payload": {"state": "CLEAR", "alertId": alert["alertId"], "asset": alert["asset"], "pattern": alert["pattern"],
                                                              "t": iso(self.time)}})
        self.tick()

    def ack(self, result="DONE", reason=None, text=None):
        cmd = self.commands[-1]
        main._apply_source_event({"kind": "ACK", "payload": {"cmdId": cmd["cmdId"], "asset": cmd["asset"], "result": result, "reason": reason, "reason_text": text,
                                                            "t": iso(self.time)}})
        self.tick()

    def tick(self):
        """흐름 엔진의 폴링 한 바퀴(instance_mode.poll_round)와, 그 사이 맡긴 처리 건 갱신."""
        self.loop.pump()
        assert instance_mode.poll_round(self.rt, 1) == []
        self.loop.pump()

    def advance(self, seconds):
        self.time += timedelta(seconds=seconds)
        self.tick()

    def settle(self, limit=60):
        """기다리는 마감(대기 · 효과 확인 창 · 다시 하기)을 차례로 지나며 더 바뀔 것이 없을 때까지 돌린다."""
        for _ in range(limit):
            self.tick()
            due = [at(w["due_date"]) for w in self.repo.items.values() if self.repo._running(w) and w["status"] == "SUBMITTED" and w.get("due_date")]
            if not due:
                return
            self.time = max(self.time, min(due)) + timedelta(milliseconds=20)
        raise AssertionError("끝없이 기다린다: " + str([(w["activity_name"], w["due_date"]) for w in self.repo.items.values() if w["status"] == "SUBMITTED"]))


class Case:
    """처리 건 하나 — 시험이 단계 이름으로 부른다."""

    def __init__(self, world, pid, alert, receipt):
        self.w, self.pid, self.alert, self.receipt = world, pid, alert, receipt

    @property
    def inst(self):
        return self.w.repo.get_instance(self.pid)

    @property
    def values(self):
        return engine.variables(self.inst)

    @property
    def incident(self):
        return main.incidents[self.values["incident"]]

    @property
    def view(self):
        return self.w.rt.instance_view(self.pid)

    @property
    def report(self):
        return self.values.get("result_report")

    def rows(self, name):
        return [w for w in self.w.repo.list_workitems(proc_inst_id=self.pid, limit=None) if w["activity_name"] == name]

    def row(self, name):
        rows = self.rows(name)
        assert rows, f"「{name}」 단계가 없다: {[w['activity_name'] for w in self.w.repo.list_workitems(proc_inst_id=self.pid, limit=None)]}"
        return rows[-1]

    def status(self, name):
        rows = self.rows(name)
        return rows[-1]["status"] if rows else None

    def stuck(self, name):
        """멈춘 단계의 까닭 문장과 할 수 있는 일(화면이 읽는 attention)."""
        got = self.view["attention"]
        assert got, f"멈춘 단계가 없다: {[(w['activity_name'], w['status'], w.get('log')) for w in self.w.repo.list_workitems(proc_inst_id=self.pid, limit=None)]}"
        return next(s for s in got["steps"] if s["name"] == name)

    def judge(self, options, name=None, recommended=None):
        """AI 에이전트가 판단 단계를 맡아 조치 후보를 낸다. 돌려줌 = 판단 id."""
        rows = [w for w in self.w.repo.list_workitems(proc_inst_id=self.pid, limit=None) if w.get("agent_orch") == "cliagents" and w["status"] == "IN_PROGRESS"]
        wi = next(w for w in rows if name is None or w["activity_name"] == name)
        did = f"D-{uuid.uuid4().hex[:8]}"
        v = self.values
        main.book[did] = decisions.new({
            "id": did, "asset": v["asset"], "options": [dict(deepcopy(o), evaluation_mode="execution", execution_checked=True) for o in options],
            "recommended": recommended or options[0]["id"], "evaluation_mode": "execution", "execution_checked": True,
            "roles": {r: {"name": n, "level": lv} for r, (n, lv) in ROLES.items()},
            "origin": {"incident": v["incident"], "pattern": v["alert"]["pattern"],
                       "process_scope": {"tenant": "hyd", "instance": self.pid, "workitem": wi["id"], "generation": wi.get("generation") or 0, "version": wi["version"]}}})
        output = {"decision_id": did, "decision": {"recommended": options[0]["id"], "explanation": "", "order": []}}
        self.w.repo.update_workitem({"id": wi["id"], "status": "SUBMITTED", "output": output, "consumer": None, "draft_status": "COMPLETED"})
        self.w.tick()
        return did

    def approve(self, name, option, role, reason="", values=None, **kwargs):
        """values = 승인 판에서 정한 조치 값({설정 이름: 값}). 그 값으로 [예측 다시 보기]를 한 판단으로 승인한다."""
        wi = self.row(name)
        if values is not None:
            kwargs["review_id"] = self.w.rt.preview_choice(wi["id"], self.values["decision_id"], option, values)["id"]
        out = self.w.rt.select(wi["id"], self.values["decision_id"], option, ME, role, reason, **kwargs)
        self.w.tick()
        return out

    def reject(self, name, role, reason="다른 방법을 찾자"):
        wi = self.row(name)
        out = self.w.rt.reject_card(wi["id"], self.values["decision_id"], ME, role, reason)
        self.w.tick()
        return out

    @property
    def notes(self):
        return [n for n in self.w.repo.notes if self.pid in n["url"]]


# ---------------------------------------------------------------- 조치 후보
def fan(role="role:operator", **extra):
    return {"id": "skill:fan-max", "sopId": "SOP-COOL-01", "name": "팬 최대 운전", "component": "오일 쿨러", "feasible": True, "approver": {"id": role, "name": ROLES[role][0], "level": ROLES[role][1]},
            "actions": [{"kind": "command", "code": "FAN_SET", "name": "팬 속도", "param": "pct", "value": 100, "min": 0, "max": 100}], "kind": "control", **extra}


def wash(window=None, **extra):
    return {"id": "skill:fin-wash", "sopId": "SOP-COOL-14", "name": "쿨러 핀 세척", "feasible": True, "approver": {"id": "role:operator", "name": "운전원", "level": 1},
            "actions": [{"kind": "transaction", "code": "WO_CREATE", "target": "sys:cmms", "value": "SOP-COOL-14"}], "kind": "work_order",
            "window": window or {"immediate": True, "label": "즉시"}, **extra}


def buy(supplier="sup:b-oem", amount=400, **extra):
    return {"id": f"skill:buy-{supplier.split('-')[-1]}", "sopId": "SOP-PUR-07", "name": "씰 키트 구매", "feasible": True, "approver": {"id": "role:purchasing", "name": "구매 담당", "level": 2},
            "actions": [{"kind": "transaction", "code": "PR_CREATE", "target": "sys:erp", "value": supplier}], "kind": "purchase", "facts": {"po_amount": amount}, **extra}
