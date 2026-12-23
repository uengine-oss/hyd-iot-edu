"""같은 설비 · 같은 경보로 연 처리 건이 열려 있는데 그 경보가 또 왔고, 지금 그 경보를 받는 흐름이 바뀌어 있을 때(새로 배포한 흐름 · 새 판본) — 새 흐름이 열리고,
앞 처리 건은 새 조치를 더 내지 않으며, 두 건의 결과가 섞이지 않는가. 실제 엔진 코드 + memory_world 대역."""
import pytest

from memory_world import COURSE, ME, World, fan, wash
from procsvc import instance_mode, main
from student_drawing import L, MSG, OK, line, make, report

CO = COURSE["c3_cooling"][2]["tasks"]
AGENT, APPROVE, COMMAND, OBSERVE, ORDER = CO["T_agent"], CO["T_approve"], CO["T_cmd"], CO["T_reobs"], CO["T_wo"]
STEPS = [("냉각 명령", COMMAND), ("효과 확인", OBSERVE)]


@pytest.fixture
def world(monkeypatch):
    return World(monkeypatch)


def flow(world, version, steps=STEPS, name="내 쿨러 흐름"):
    xml, mapping, did = line("Process_1", name, "COOLER_DEGRADATION", AGENT, APPROVE, steps)
    world.deploy(xml, mapping, did, version=version)


def reply(world, case):
    return instance_mode._route_reply(world.rt, world.rt.alert_policy(case.alert["pattern"]), case.receipt)


def running(world):
    return {i["proc_inst_id"] for i in world.repo.instances.values() if i["status"] == "RUNNING"}


def test_현장_검토로_간_경보는_안내대로_흐름을_배포하면_다음_경보부터_그_흐름이_연다(world):
    first = world.alert("PRESS_LOW", "CMP-01")
    assert reply(world, first)["route"] == "triage" and world.alert("PRESS_LOW", "CMP-01").pid == first.pid, "받는 흐름이 없는 동안은 현장 검토 건 하나에 적는다"
    xml, mapping, did = line("Process_1", "내 누설 흐름", "PRESS_LOW", AGENT, APPROVE, [])
    mapping["start"] = {"kind": "alert", "patterns": [], "declared": [{"pattern": "PRESS_LOW", "name": "압력 낮음"}]}
    world.deploy(xml, mapping, did)
    again = world.alert("PRESS_LOW", "CMP-01")
    said = reply(world, again)
    assert again.inst["proc_def_id"] == "Process_1" == said["definition"]["definition"] and said["route"] == "response"
    assert "「내 누설 흐름」 흐름으로 처리 건을 열었습니다" in said["text"] and "아직 열려 있습니다" in said["text"]
    assert first.inst["status"] == "RUNNING" and first.view["taken_over"]["instance"] == again.pid, "사람이 검토하던 건은 사람이 끝낸다"
    assert world.alert("PRESS_LOW", "CMP-01").pid == again.pid, "그 뒤의 경보는 새 흐름의 건에 적는다"


def test_멈춘_옛_판본의_건이_새_판본의_경보를_가져가지_않는다(world):
    flow(world, "1")
    old = world.alert()
    old.judge([wash(), fan()])
    old.approve("승인", "skill:fin-wash", "role:operator")          # 설비 명령이 없는 안 → 냉각 명령에서 멈춤
    old.stuck("냉각 명령")
    flow(world, "2", [("정비 요청 등록", ORDER)])
    new = world.alert()
    assert new.pid != old.pid and new.inst["proc_def_version"] == "2" and old.inst["status"] == "RUNNING", "멈춘 단계는 사람이 닫는다"
    wi = old.row("냉각 명령")
    world.rt.close_agent_task(wi["id"], ME, "새 처리 건에서 한다")
    world.tick()
    assert running(world) == {new.pid} and old.incident.state == "ESCALATED"


def test_현장_검토로_간_오일_분석이_남아_있어도_흐름을_배포한_뒤_다시_입력하면_그_흐름이_열린다(world):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from procsvc import human_alert

    async def admit(alert):
        return world.rt.receive_alert(alert, world.rt.alert_policy(alert["pattern"]))
    app = FastAPI()
    human_alert.register(app, runtime_factory=lambda: world.rt, admit=admit, audit=lambda *a, **k: None, open_alerts=lambda: [])
    client = TestClient(app)
    body = {"pattern": "OIL_ANALYSIS", "asset": "HYD-01", "item": "water", "out_of_spec": True, "value": 650, "by": ME, "memo": "정기 분석"}
    first = client.post("/api/human-alerts", json=body).json()
    refused = client.post("/api/human-alerts", json=body)
    assert first["route"] == "triage" and refused.status_code == 409 and refused.json()["instance"] == first["instance"]
    world.deploy(*line("Process_5", "내 오일 흐름", "OIL_ANALYSIS", AGENT, APPROVE, [("정비 요청 등록", ORDER)]))
    again = client.post("/api/human-alerts", json=body).json()
    assert again["definition"]["definition"] == "Process_5" and again["instance"] not in (None, first["instance"])
    assert client.post("/api/human-alerts", json=body).json()["instance"] == again["instance"], "그 뒤에는 새 흐름의 건이 진행 중이라고 답한다"


@pytest.mark.parametrize("judged", [False, True], ids=["AI가 판단하는 중", "승인을 기다리는 중"])
def test_아직_아무것도_하지_않은_앞_건은_새_처리_건에_넘기고_끝난다(world, judged):
    flow(world, "1")
    old = world.alert()
    if judged:
        did = old.judge([fan()])
        wi = old.row("승인")
    flow(world, "2", name="고친 쿨러 흐름")
    new = world.alert()
    assert running(world) == {new.pid} and "앞 처리 건(「내 쿨러 흐름」)은 이 처리 건에 넘기고 끝냈습니다" in reply(world, new)["text"]
    assert (old.incident.state, old.incident.closing["kind"]) == ("CLOSED", "taken_over") and old.incident.to_dict()["takenOver"]["instance"] == new.pid
    assert old.report["outcome"] == "새 처리 건에 넘김" and "「고친 쿨러 흐름」 흐름이 새 처리 건으로 이어받았습니다" in old.report["summary"]
    assert old.view["instance"]["end_label"] == "새 처리 건에 넘김"
    if judged:
        assert any("새 처리 건에 넘김" in n["title"] for n in old.notes), "승인을 맡은 사람에게 알린다"
        assert main.book[did]["state"] == "CLOSED_UNAPPROVED"
        with pytest.raises(ValueError, match="「새 처리 건에 넘김」으로 끝났습니다"):
            world.rt.select(wi["id"], did, "skill:fan-max", ME, "role:operator")
    new.judge([fan()])
    new.approve("승인", "skill:fan-max", "role:operator")
    world.ack()
    world.values["HYD-01"]["TS1"] = 50.0
    world.clear(new.alert)
    world.settle()
    assert new.incident.closing["kind"] == "recovered" and len(world.commands) == 1, "한 경보에 명령은 한 번"


def test_실행하던_앞_건은_뒷일을_마치지만_다시_승인을_받지_않고_넘긴다(world):
    """승인 → 냉각 명령 → 효과 확인 → (미달) 다시 판단으로 되돌아가는 옛 판본."""
    n = [("startEvent", "S", "경보", 0, 0, MSG), ("task", "A1", "판단", 0, 1), ("userTask", "A2", "승인", 1, 2), ("exclusiveGateway", "G", "승인?", 1, 3), ("serviceTask", "C", "냉각 명령", 2, 4),
         ("serviceTask", "O", "효과 확인", 2, 5), ("exclusiveGateway", "H", "회복?", 2, 6), ("serviceTask", "R", "결과 보고", 2, 7), ("endEvent", "E", "끝", 2, 8), ("serviceTask", "X", "반려 보고", 0, 5), ("endEvent", "E2", "반려", 0, 6)]
    f = [("F1", "S", "A1"), ("F2", "A1", "A2"), ("F3", "A2", "G"), ("F4", "G", "C", "승인"), ("FX", "G", "X", "반려"), ("F5", "C", "O"), ("F6", "O", "H"), ("F7", "H", "R", "회복"), ("F8", "H", "A1", "미달"), ("F9", "R", "E"), ("FY", "X", "E2")]
    m = {"name": "다시 판단", "start": {"kind": "alert", "patterns": ["COOLER_DEGRADATION"]}, "lanes": {}, "timers": {},
         "flows": {"F4": OK, "FX": {"default": True}, "F7": {"op": "==", "value": True, "var": "recovered"}, "F8": {"default": True}},
         "tasks": {"A1": AGENT, "A2": APPROVE, "C": COMMAND, "O": OBSERVE, "R": report("정상", "회복"), "X": report("반려", "{approval_reason}")}}
    world.deploy(make("Process_1", "다시 판단", L, n, f, (), {"G": "FX", "H": "F8"}), m, "Process_1")
    old = world.alert()
    old.judge([fan()])
    old.approve("승인", "skill:fan-max", "role:operator")
    world.ack()
    assert old.incident.state == "RE_OBSERVING"
    flow(world, "2")
    new = world.alert()
    assert running(world) == {old.pid, new.pid} and old.incident.state == "RE_OBSERVING", "재던 것은 끝까지 잰다"
    world.settle()
    assert running(world) == {new.pid} and old.incident.closing["kind"] == "taken_over" and len(world.commands) == 1
    assert old.incident.superseded[-1]["reason_before"] == "MITIGATION_FAILED" and "아무 조치도 하지 않고" not in old.report["summary"]


@pytest.mark.parametrize("answer", ["DONE", "REJECTED"])
def test_앞_건이_효과를_재는_동안_새_건이_낸_명령의_결과를_앞_조치의_효과로_적지_않는다(world, answer):
    flow(world, "1")
    old = world.alert()
    old.judge([fan()])
    old.approve("승인", "skill:fan-max", "role:operator")
    world.ack()
    flow(world, "2")
    new = world.alert()
    new.judge([fan()])
    new.approve("승인", "skill:fan-max", "role:operator")            # 식히는 일을 앞 건 때문에 미루지 않는다
    world.ack(answer, "MODE_MISMATCH", "운전 모드 확인 필요")
    world.values["HYD-01"]["TS1"] = 50.0
    world.clear(old.alert)
    world.clear(new.alert)
    world.settle()
    if answer == "DONE":
        assert old.incident.reason.startswith("OUTSIDE_CHANGE") and "다른 처리 건의 설비 명령" in old.report["summary"]
        assert new.incident.closing["kind"] == "recovered"
    else:
        assert old.incident.closing["kind"] == "recovered", "설비가 거절한 명령은 설비를 바꾸지 않았다"
    assert not running(world)


def test_넘긴_건에_남은_정비_요청을_다시_보내려_하면_겹칠_수_있다고_먼저_말한다(world):
    flow(world, "1", [("정비 요청 등록", ORDER)])
    world.http.down.add("enterprise-sim")
    old = world.alert()
    old.judge([wash()])
    old.approve("승인", "skill:fin-wash", "role:operator")
    world.settle()
    assert "두 번 나갈 수" not in old.stuck("정비 요청 등록")["reason"]
    flow(world, "2", [("정비 요청 등록", ORDER)])
    world.alert()
    step = old.stuck("정비 요청 등록")
    assert "두 번 나갈 수 있으니" in step["reason"] and step["actions"] == ["effect_retry", "close"]


def test_넘긴_뒤_앞_판본으로_되돌려_배포해도_넘긴_건에_다시_적지_않는다(world):
    flow(world, "1")
    old = world.alert()
    old.judge([wash()])
    old.approve("승인", "skill:fin-wash", "role:operator")
    flow(world, "2")
    new = world.alert()
    world.rt.deploy_definition("Process_1", "1", ME, "되돌림")
    third = world.alert()
    assert len({old.pid, new.pid, third.pid}) == 3 and new.incident.closing["kind"] == "taken_over"
    assert world.alert().pid == third.pid


def test_같은_경보를_다시_처리해도_나중에_이어받은_건을_끝내지_않는다(world):
    flow(world, "1")
    old = world.alert()
    old.judge([wash()])
    old.approve("승인", "skill:fin-wash", "role:operator")
    flow(world, "2")
    new = world.alert()
    world.rt.receive_alert(new.alert, world.rt.alert_policy("COOLER_DEGRADATION"))
    assert len([e for e in world.repo.events if e["job_id"] == "ALERT_TAKEN_OVER"]) == 1 and new.inst["status"] == "RUNNING" and not new.view["taken_over"]


def test_승인이_나가는_중에_이어받으면_그_승인은_끝까지_간다(world):
    flow(world, "1")
    old = world.alert()
    old.judge([fan()])
    wi = old.row("승인")
    world.rt.select(wi["id"], old.values["decision_id"], "skill:fan-max", ME, "role:operator", deliver=False)
    flow(world, "2")
    new = world.alert()
    assert old.incident.state == "AWAITING_ACK" and old.incident.closing is None and running(world) == {old.pid, new.pid}


def test_이백_번_넘게_울린_뒤_앞선_경보의_해제는_끝없이_기다리지_않고_마지막_경보의_해제만_경보를_끈다(world):
    world.deploy_course("c3_cooling")
    c = world.alert()
    many = [world.alert() for _ in range(205)]
    assert not c.incident.owns_alert(many[0].alert["alertId"])
    world.clear(many[0].alert)
    assert not c.incident.cleared and c.inst["status"] == "RUNNING"
    world.clear(many[-1].alert)
    assert c.incident.cleared and c.incident.state == "RESOLVED_WITHOUT_ACTION"
    world.clear(many[1].alert)                                       # 끝난 뒤에 늦게 와도 다시 처리할 것이 없다
    from procsvc.source_delivery import SourcePending
    with pytest.raises(SourcePending):
        world.clear(dict(c.alert, alertId="AL-none", asset="HYD-02"))
