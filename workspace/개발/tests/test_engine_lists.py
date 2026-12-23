"""처리 건 목록 이어 읽기 · 사람이 할 일 · 또 울린 경보를 붙일 건 찾기 — 주소의 모양은 실제 라우트로, SQL 은 문법과 자리 수까지 본다.
실제 PostgreSQL 에서 도는지는 이 시험이 재지 않는다(HYD_TEST_DSN 이 있어야 하는 test_procdb 의 몫)."""
import re
from contextlib import contextmanager
from datetime import datetime, timezone

import pytest
import sqlglot
from fastapi import FastAPI
from fastapi.testclient import TestClient

from memory_world import PROCSVC, World, fan
from procsvc import instance_mode, procdb

MIGRATION = PROCSVC.parents[1] / "supabase" / "migrations" / "20261223000101_engine_queue_and_approvals.sql"


class Recorder(procdb.PgRepo):
    """실제 PgRepo 의 SQL 을 받아 적는 연결. 답은 rows 를 차례로 준다."""

    rowcount = 0

    def __init__(self, *rows):
        self._Jsonb, self.sql, self.rows = (lambda v: v), [], list(rows)

    @contextmanager
    def _conn(self):
        yield self

    def execute(self, sql, args=()):
        text = sql.replace("%%", "%")
        assert len(re.findall(r"%s", sql)) == len(args), (len(args), sql)
        sqlglot.parse_one(re.sub(r"%s", "NULL", text), dialect="postgres")
        self.sql.append((text, list(args)))
        self.last = self.rows.pop(0) if self.rows else []
        return self

    def fetchall(self):
        return self.last

    def fetchone(self):
        return self.last[0] if self.last else None


def test_목록_한_쪽의_SQL은_시작한_때와_번호로_이어_읽고_큰_값을_읽지_않는다():
    row = {"proc_inst_id": "p2", "start_date": datetime(2026, 12, 23, tzinfo=timezone.utc), "is_job": False, "variables_data": []}
    repo = Recorder([{"?column?": 1}], [row, dict(row, proc_inst_id="p1", is_job=True)], [{"is_job": False, "status": "RUNNING", "n": 2}, {"is_job": True, "status": "COMPLETED", "n": 9}])
    got = repo.page_instances("hyd", limit=1, before="p3", status="ENDED", kind="case", q="50%_", since=row["start_date"], until=row["start_date"], asset="HYD-01")
    assert [r["proc_inst_id"] for r in got["rows"]] == ["p2"] and got["has_more"] and got["rows"][0]["kind"] == "case"
    assert got["counts"] == {"case": {"RUNNING": 2}, "job": {"COMPLETED": 9}}
    page, args = repo.sql[1]
    assert "order by i.start_date desc, i.proc_inst_id desc" in page and "not public.is_system_job" in page and args[-1] == 2
    assert "%50\\%\\_%" in args and "initial_variables" not in page and "decision" not in repo.LIST_VALUES
    count, _ = repo.sql[2]
    assert "is_system_job(i.proc_def_id) as is_job" in count and "COMPLETED" not in count, "수는 상태 · 종류를 가리지 않고 센다"


def test_이어_읽을_자리가_없어졌으면_빈_쪽이_아니라_까닭을_준다():
    with pytest.raises(LookupError, match="처음부터 다시 읽으세요"):
        Recorder([]).page_instances("hyd", limit=10, before="gone")


def test_새_조회의_SQL_문법():
    repo = Recorder()
    repo.running_incident_cases("hyd")
    repo.open_alert_cases("hyd", "HYD-01", "COOLER_DEGRADATION")
    repo.people_workitems("hyd", "IN_PROGRESS", 200)
    repo.find_event_instance("hyd", "c3_cooling", "AL-1")
    assert len(repo.sql) == 5, "시작 번호로 못 찾았을 때만 묶인 질문을 찾는다"
    repo.stuck_workitems("hyd")
    repo.stuck_workitems("hyd", ["p1", "p2"])
    repo.settle_task_notifications("hyd", "p1")
    assert repo.stuck_workitems("hyd", []) == [] and len(repo.sql) == 8, "읽을 처리 건이 없으면 묻지 않는다"


def test_마이그레이션은_문법이_맞고_판단마다_하나라는_제약을_지운다():
    text = MIGRATION.read_text(encoding="utf8")
    assert len([s for s in sqlglot.parse(re.sub(r"\$\$.*?\$\$", "'x'", text, flags=re.S), dialect="postgres") if s]) == 7
    body = re.search(r"with eligible.*?returning w\.\*;", text, re.S).group(0)
    sqlglot.parse_one(re.sub(r"\bp_\w+", "NULL", body).rstrip(";"), dialect="postgres")
    assert "drop constraint if exists process_approval_outbox_tenant_id_decision_id_key" in text
    assert "order by (p_kind='worker' and public.is_background_job(i.proc_def_id)), i.start_date, i.proc_inst_id" in body, "사람이 기다리는 일 먼저, 그 안에서는 먼저 연 것부터"


@pytest.fixture
def portal(monkeypatch):
    world = World(monkeypatch)
    app = FastAPI()

    async def admit(alert):
        got = world.rt.receive_alert(alert, world.rt.alert_policy(alert["pattern"]))
        return dict(got, duplicate=False)
    instance_mode.mount(app, admit_alert=admit)
    world.client = TestClient(app)
    return world


def test_목록_주소는_쪽마다_이어_읽을_값과_수를_준다(portal, monkeypatch):
    portal.deploy_course("c3_cooling")
    c = portal.alert()
    portal.alert()
    seen = {}

    def page(tenant, **kw):
        seen.update(kw)
        return {"rows": [dict(portal.repo.get_instance(c.pid), kind="case")], "has_more": True, "counts": {"case": {"RUNNING": 1}, "job": {}}}
    monkeypatch.setattr(portal.repo, "page_instances", page, raising=False)
    got = portal.client.get("/api/instances?page=true&limit=1&kind=case&status=RUNNING&q=HYD&since=2026-12-22T00:00:00%2B09:00").json()
    assert got["has_more"] and got["before"] == c.pid and got["counts"]["case"] == {"RUNNING": 1}
    row = got["instances"][0]
    assert row["kind"] == "case" and row["repeats"]["count"] == 1 and "flow_state" not in row and "initial_variables" not in row
    assert seen["q"] == "HYD" and seen["since"].tzinfo and seen["status"] == "RUNNING"
    assert portal.client.get("/api/instances?page=true&kind=x").status_code == 400
    assert portal.client.get("/api/instances?before=abc").status_code == 400, "page 없이 이어 읽기를 청하면 조용히 첫 쪽을 주지 않는다"
    assert isinstance(portal.client.get("/api/instances?limit=5").json(), list)


def test_또_울린_경보를_보낸_쪽에도_어디에_적었는지_말한다(portal):
    portal.deploy_course("c3_cooling")
    alert = {"state": "RAISE", "alertId": "AL-1", "asset": "HYD-01", "pattern": "COOLER_DEGRADATION", "evidence": {}}
    first = portal.client.post("/api/instances/start", json={"alert": alert}).json()
    again = portal.client.post("/api/instances/start", json={"alert": dict(alert, alertId="AL-2")}).json()
    assert again["proc_inst_id"] == first["proc_inst_id"] and again["route"]["repeat"] == 1
    assert again["route"]["text"] == "같은 설비에서 같은 경보로 연 처리 건이 아직 진행 중이라 새로 열지 않고 그 처리 건에 적었습니다(또 울림 1번째). 새 처리 건은 그 처리 건이 끝난 뒤에 울린 경보부터 열립니다"


def test_답을_잃고_같은_번호로_다시_시작하면_그때_연_처리_건을_돌려주고_값이_다르면_까닭을_말한다(portal):
    """2026-12-24 바쁜 PC: 처리 건은 열렸는데 답이 30초를 넘겨 화면이 다시 물었고, 서버는 오류(409)만 주어 학생이 그 처리 건으로 갈 길이 없었다."""
    from student_drawing import L, make, report
    nodes = [("startEvent", "S", "시작", 1, 0), ("serviceTask", "R", "결과 보고", 2, 1), ("endEvent", "E", "끝", 2, 2)]
    portal.deploy(make("Process_note", "내 메모", L, nodes, [("F1", "S", "R"), ("F2", "R", "E")]), {
        "name": "내 메모", "start": {"kind": "human", "fields": [{"key": "note", "text": "메모", "type": "text"}]}, "lanes": {}, "timers": {}, "flows": {},
        "tasks": {"R": report("알림", "{note}", "메모")}}, "Process_note")

    def start(note="팬 소리가 큼", **kw):
        return portal.client.post("/api/instances/start", json={"definition_id": "Process_note", "version": "1", "event_id": "flow-1", "variables": {"note": note}, **kw})
    first, again = start(), start()
    assert (first.status_code, again.status_code) == (200, 200), again.json()
    assert again.json()["proc_inst_id"] == first.json()["proc_inst_id"] and len(portal.repo.instances) == 1
    other = start("기름이 샘")
    assert other.status_code == 409 and "그때 보낸 값이나 판본이 지금과 다릅니다" in other.json()["detail"], "다른 값으로 시작한 줄 알게 옛 처리 건을 조용히 주지 않는다"
    assert start("기름이 샘", event_id="flow-2").json()["proc_inst_id"] != first.json()["proc_inst_id"] and len(portal.repo.instances) == 2


def test_사람이_할_일만_달라고_하면_그_조회를_쓰고_잘렸으면_알린다(portal, monkeypatch):
    monkeypatch.setattr(portal.repo, "people_workitems", lambda tenant, status, limit: [{"id": str(i), "status": status} for i in range(limit)], raising=False)
    got = portal.client.get("/api/todolist?people=true&status=IN_PROGRESS&limit=3")
    assert [r["id"] for r in got.json()] == ["1", "2", "3"] and got.headers["X-Todolist-Truncated"] == "1"


def test_멈춘_시스템_단계는_주소로도_다시_할_수_있다(portal):
    from student_drawing import line
    from memory_world import COURSE
    t = COURSE["c3_cooling"][2]["tasks"]
    portal.deploy(*line("Process_1", "흐름", "COOLER_DEGRADATION", t["T_agent"], t["T_approve"], [("냉각 명령", t["T_cmd"]), ("효과 확인", t["T_reobs"])]))
    c = portal.alert()
    c.judge([fan()])
    c.approve("승인", "skill:fan-max", "role:operator")
    portal.ack()
    portal.clear(c.alert)
    portal.unreadable.add("TS1")
    portal.settle()
    view = portal.client.get(f"/api/instances/{c.pid}").json()
    step = view["attention"]["steps"][0]
    assert step["actions"][0] == "step_retry" and step["retry_role"] is None
    portal.unreadable.clear()
    assert portal.client.post(f"/api/todolist/{step['workitem']}/effect-retry", json={"by": "user:me", "role": "role:operator"}).status_code == 200
    assert portal.client.post(f"/api/todolist/{step['workitem']}/effect-retry", json={"by": "user:me", "role": "role:operator"}).status_code == 409


def test_승인을_누르면_저장하고_바로_답하고_뒤의_단계는_이어서_한다(portal):
    portal.deploy_course("c3_cooling")
    c = portal.alert()
    did = c.judge([fan()])
    wid = c.row("운전원 승인")["id"]
    got = portal.client.post(f"/api/todolist/{wid}/select", json={"decision": did, "option": "skill:fan-max", "by": "user:me", "role": "role:operator"})
    assert got.status_code == 200 and got.json()["approval_status"] == "PENDING" and not portal.commands, "명령을 다 보낼 때까지 응답을 붙잡지 않는다"
    portal.loop.pump()
    assert len(portal.commands) == 1 and c.incident.state == "AWAITING_ACK"


def test_승인_뒤_맡긴_일이_끊겨도_폴링이_이어_한다(portal):
    portal.deploy_course("c3_cooling")
    c = portal.alert()
    did = c.judge([fan()])
    portal.client.post(f"/api/todolist/{c.row('운전원 승인')['id']}/select", json={"decision": did, "option": "skill:fan-max", "by": "user:me", "role": "role:operator"})
    portal.loop.queue.clear()
    portal.tick()
    assert len(portal.commands) == 1
