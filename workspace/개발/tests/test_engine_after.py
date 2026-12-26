"""승인한 뒤의 처리 건을 실제 엔진 코드로 돌린다(DB · 설비 · AI 는 memory_world 대역) — 결과가 실제로 일어난 일만 말하는가, 멈춘 일과 끝난 일이 사람의 할 일 ·
알림에 맞게 드러나는가, 되돌릴 수 있다는 것이 정말 되돌아가는가."""
import uuid
from datetime import timedelta

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from memory_world import COURSE, ME, World, buy, fan, iso, wash
from plantsim.plant import Plant
from procsvc import effect_parts, engine, instance_mode
from student_drawing import OK, L, MSG, line, make, report

CO, SP = COURSE["c3_cooling"][2]["tasks"], COURSE["c3_spare"][2]["tasks"]
JUDGE, APPROVE, COMMAND, OBSERVE = CO["T_agent"], CO["T_approve"], CO["T_cmd"], CO["T_reobs"]


@pytest.fixture
def world(monkeypatch):
    return World(monkeypatch)


def test_내용을_비운_결과_보고의_알림은_제목을_되풀이하지_않고_어느_처리_건인지_말한다(world):
    """학생이 제목 · 내용을 비워 둔 결과 보고의 알림이 「[정상] HYD-01 처리 결과 · HYD-01 처리 결과」였다."""
    world.deploy(*line("Process_1", "쿨러 경보 처리", "COOLER_DEGRADATION", JUDGE, APPROVE, [("냉각 명령", COMMAND)], end=("결과 보고", {"part": "svc:report", "config": {"outcome": "정상"}})))
    c = world.alert()
    c.judge([fan()])
    c.approve("승인", "skill:fan-max", "role:operator")
    world.ack()
    world.clear(c.alert)
    world.settle()
    note = next(n for n in c.notes if "HYD-01 처리 결과" in n["title"])
    assert note["description"].startswith("쿨러 경보 처리 HYD-01"), note


# ---------------------------------------------------------------- 운전 모드만 바꾼 것은 설비를 바꾼 것이 아니다
def test_현장_제어라_막힌_승인을_모드만_되돌리고_승인하면_식은_만큼_정상으로_끝난다(world):
    """2026-12-23 화면 검토 1-2: 경보 뒤 「현장 제어」로 바꿨다가 안내대로 「원격 자동」으로 되돌리고 승인했더니, 유온이 기준 안으로 내려왔는데 「다른 조작으로 설비가
    바뀌었습니다」며 미달로 끝났다. 바깥 변화 기록은 실제 가상 설비가 낸 것을 쓴다."""
    plant = Plant(time_scale=20)
    seen = lambda: world.outside.update({"HYD-01": plant.status("HYD-01")["outside"]})
    seen()
    world.deploy_course("c3_cooling")
    c = world.alert()
    c.judge([fan()])
    assert plant.set_mode("HYD-01", "LOCAL", requester="LOCAL") and plant.set_mode("HYD-01", "REMOTE_AUTO", requester="LOCAL")
    seen()
    c.approve("운전원 승인", "skill:fan-max", "role:operator")
    world.ack()
    world.values["HYD-01"]["TS1"] = 52.3
    world.clear(c.alert)
    world.settle()
    assert (c.report["outcome"], c.incident.state) == ("정상", "CLOSED"), (c.report, c.incident.reason)


@pytest.mark.parametrize("touch, words", [
    (lambda p: p.command("HYD-01", {"cmdId": "L-1", "writes": [{"res": "FanSpeedSP", "v": 100}]}, source="LOCAL"), "현장 패널 수동 조작 — 쿨러 팬 속도 100 %"),
    (lambda p: p.reset(button="설비 초기화", by="담당자"), "[설비 초기화] — 설비 3기를 정상 운전점으로"),
    (lambda p: p.inject("HYD-01", "restore", component="cooler"), "결함을 정상으로 되돌림")], ids=["현장 패널로 팬", "설비 초기화", "쿨러 복구"])
def test_값을_움직이는_조작은_그대로_센다(world, touch, words):
    """늦춘 규칙이 지키던 것까지 풀지 않는다 — 사람이 따로 식힌 설비를 승인한 조치의 효과라고 하지 않는다."""
    plant = Plant(time_scale=20)
    world.outside["HYD-01"] = plant.status("HYD-01")["outside"]
    world.deploy_course("c3_cooling")
    c = world.alert()
    c.judge([fan()])
    c.approve("운전원 승인", "skill:fan-max", "role:operator")
    world.ack()
    touch(plant)
    world.outside["HYD-01"] = plant.status("HYD-01")["outside"]
    world.values["HYD-01"]["TS1"] = 50.0
    world.clear(c.alert)
    world.settle()
    assert c.report["outcome"] == "미달" and words in c.report["summary"] and "LOCAL" not in c.report["summary"]


def test_값은_식었는데_경보가_꺼지지_않으면_값이_안_돌아왔다고_하지_않는다(world):
    world.deploy_course("c3_cooling")
    c = world.alert()
    c.judge([fan()])
    c.approve("운전원 승인", "skill:fan-max", "role:operator")
    world.ack()
    world.values["HYD-01"]["TS1"] = 52.3
    world.settle()
    assert c.report["outcome"] == "미달"
    assert c.report["incident_note"] == c.incident.to_dict()["closeNote"] == "효과 확인에서 값은 기준 안으로 돌아왔지만 경보가 꺼지지 않았습니다"


# ---------------------------------------------------------------- 멈춘 건을 닫으면
def late_then_stuck(world):
    """승인이 늦어 지연 알림이 나간 뒤, 설비 명령이 없는 안을 승인해 냉각 명령 단계가 멈춘 처리 건(검토자의 cooler_first.bpmn 과 같은 꼴)."""
    n = [("startEvent", "S", "경보", 0, 0, MSG), ("task", "A1", "원인 진단 · 조치 제안", 0, 1), ("userTask", "A2", "운전원 승인", 1, 2), ("exclusiveGateway", "G", "승인?", 1, 3),
         ("serviceTask", "C", "냉각 명령", 2, 4), ("serviceTask", "R", "결과 보고", 2, 6), ("endEvent", "E", "끝", 2, 7), ("serviceTask", "X", "반려 보고", 0, 5), ("endEvent", "E2", "반려", 0, 6),
         ("serviceTask", "N", "승인 지연 알림", 2, 2), ("endEvent", "E3", "알림 보냄", 2, 3)]
    f = [("F1", "S", "A1"), ("F2", "A1", "A2"), ("F3", "A2", "G"), ("F4", "G", "C", "승인"), ("F5", "G", "X", "반려"), ("F6", "C", "R"), ("F7", "R", "E"), ("F8", "X", "E2"), ("F9", "T", "N"), ("FA", "N", "E3")]
    m = {"name": "쿨러 경보 처리", "start": {"kind": "alert", "patterns": ["COOLER_DEGRADATION"]}, "lanes": {}, "timers": {"T": "PT2M"}, "flows": {"F4": OK, "F5": {"default": True}},
         "tasks": {"A1": JUDGE, "A2": APPROVE, "C": COMMAND, "R": report("정상", "팬을 돌렸습니다"), "X": report("반려", "{approval_reason}"),
                   "N": report("승인 지연", "", "HYD-01 처리 결과")}}
    world.deploy(make("Process_1", "쿨러 경보 처리", L, n, f, (("T", "A2", "2분"),), {"G": "F5"}), m, "Process_1")
    c = world.alert()
    c.judge([wash()])
    world.advance(121)
    assert c.report["outcome"] == "승인 지연" and c.report["notice"] is True and c.status("운전원 승인") == "IN_PROGRESS"
    c.approve("운전원 승인", "skill:fin-wash", "role:operator")
    assert c.stuck("냉각 명령")["actions"] == ["close"]
    return c


def test_멈춘_건을_닫으면_결과가_지연_알림이_아니라_무엇을_왜_닫았는지다(world):
    c = late_then_stuck(world)
    world.rt.close_agent_task(c.row("냉각 명령")["id"], ME, "설비 명령이 없는 안이라 닫음")
    world.tick()
    r = c.report
    assert c.inst["status"] == "COMPLETED" and not world.commands
    assert (r["outcome"], r["level"]) == ("명령을 보내지 않고 닫음", "info")
    assert r["summary"] == "「냉각 명령」 단계가 멈춰 담당자가 닫았습니다. 승인한 조치는 실행되지 않았습니다"
    assert {x["name"]: x["value"] for x in r["values"]} == {"멈춘 까닭": "승인한 안 「쿨러 핀 세척」에는 설비 명령이 없습니다", "닫은 사유": "설비 명령이 없는 안이라 닫음"}
    assert "StepNeedsPerson" not in str(r) and c.incident.state == "ESCALATED"


def test_결과가_이미_난_건의_남은_곁가지를_닫아도_결과는_그대로다(world):
    """정상 보고까지 끝낸 흐름에서 나란히 가던 단계가 멈춰 닫아도 「정상」을 덮지 않는다."""
    c = late_then_stuck(world)
    row = c.row("냉각 명령")
    inst = c.inst
    engine.set_variables(world.rt.definition_for(inst), inst, {"result_report": {"outcome": "정상", "level": "ok", "summary": "다 됐습니다"}})
    world.repo.update_instance(inst)
    world.rt.close_agent_task(row["id"], ME, "닫음")
    assert c.report["outcome"] == "정상"


def test_지연_알림_뒤에_결과_보고_없이_끝난_흐름의_결과는_승인_지연이_아니다(world):
    c = late_then_stuck(world)
    assert effect_parts.final_report(c.values) is None, "도중에 나간 알림은 이 처리 건의 결과가 아니다"


def test_마지막_단계가_알림이면_그_알림이_결과다(world):
    """이어지는 단계가 없으면 도중에 나간 알림이 아니다."""
    world.deploy(*line("Process_1", "흐름", "COOLER_DEGRADATION", JUDGE, APPROVE, [("냉각 명령", COMMAND)], end=("담당자에게 알림", report("알림", "팬을 돌렸습니다"))))
    c = world.alert()
    c.judge([fan()])
    c.approve("승인", "skill:fan-max", "role:operator")
    world.ack()
    world.settle()
    assert c.inst["status"] == "COMPLETED" and "notice" not in c.report and effect_parts.final_report(c.values)["outcome"] == "알림"


# ---------------------------------------------------------------- 멈춘 건은 할 일 · 알림에 있다
def unread(world, kind=None):
    return [n for n in world.repo.notes if not n.get("is_read") and kind in (None, n["type"])]


def test_멈춘_단계는_한_번_알리고_할_일_목록에_있으며_닫으면_둘_다_사라진다(world):
    app = FastAPI()
    instance_mode.mount(app, admit_alert=None)
    client = TestClient(app)
    c = late_then_stuck(world)
    mine = lambda: [(r["activity_name"], r["stuck"]) for r in client.get("/api/todolist?status=IN_PROGRESS&people=true").json() if r["stuck"]]
    for _ in range(3):
        world.tick()
    told = unread(world, "step_stuck")
    assert [(n["title"], n["user_id"]) for n in told] == [("「냉각 명령」 단계가 멈췄습니다", ME)], "폴링마다 또 알리지 않는다"
    assert told[0]["description"] == "쿨러 경보 처리 HYD-01 · 승인한 안 「쿨러 핀 세척」에는 설비 명령이 없습니다" and told[0]["url"] == f"/instances/{c.pid}/task/{c.row('냉각 명령')['id']}"
    assert mine() == [("냉각 명령", "pending")]
    world.rt._told_stuck = set()                       # process 를 다시 켰다
    world.tick()
    assert len(unread(world, "step_stuck")) == 1
    world.rt.close_agent_task(c.row("냉각 명령")["id"], ME, "닫음")
    world.tick()
    assert not mine() and not unread(world, "step_stuck")


def test_다시_했는데_또_멈추면_다시_알린다(world):
    world.deploy(*line("Process_1", "흐름", "COOLER_DEGRADATION", JUDGE, APPROVE, [("냉각 명령", COMMAND), ("효과 확인", OBSERVE)]))
    c = world.alert()
    c.judge([fan()])
    c.approve("승인", "skill:fan-max", "role:operator")
    world.ack()
    world.unreadable.add("TS1")
    world.settle()
    assert len(unread(world, "step_stuck")) == 1
    world.rt.retry_effect_step(c.row("효과 확인")["id"], ME, "role:operator")
    assert not unread(world, "step_stuck"), "다시 하는 중이면 멈춤 알림은 지난 일이다"
    world.settle()
    assert len(unread(world, "step_stuck")) == 1


def test_AI_실행이_실패한_것도_알리고_사람이_취소한_것은_알리지_않는다(world):
    world.deploy_course("c3_cooling")
    for status, count in (("CANCELLED", 0), ("FAILED", 1)):
        c = world.alert(asset="HYD-02" if count else "HYD-01")
        row = next(w for w in world.repo.items.values() if w["proc_inst_id"] == c.pid and w["status"] == "IN_PROGRESS")
        world.repo.update_workitem({"id": row["id"], "draft_status": status})
        world.repo.record_events([{"job_id": "J", "todo_id": row["id"], "proc_inst_id": c.pid, "event_type": "error", "data": {"friendly": "AI가 답하지 않았습니다."}}])
        world.tick()
        assert len(unread(world, "step_stuck")) == count
    assert unread(world, "step_stuck")[0]["description"] == "냉각 긴급 대응 HYD-02 · AI가 답하지 않았습니다"


def test_승인한_일의_알림은_읽음이_되고_남은_승인의_알림은_남는다(world):
    """전에는 승인한 건도 「승인을 기다립니다 · 안 읽음」으로 남아 한 시간에 31건이 56건이 됐다."""
    world.deploy_course("c3_cooling")
    a, b = world.alert(), world.alert(asset="HYD-02")
    for c in (a, b):
        c.judge([fan()])
    assert len(unread(world, "task_assigned")) == 2 and unread(world)[0]["description"] == "냉각 긴급 대응 HYD-01 · 승인을 요청했습니다"
    a.approve("운전원 승인", "skill:fan-max", "role:operator")
    assert [n["url"].split("/")[2] for n in unread(world, "task_assigned")] == [b.pid]


def test_승인이_늦다는_알림은_그_승인으로_가고_승인하면_읽음이_된다(world):
    """2026-12-23 진짜 서버: 처리 건이 끝난 뒤에도 「운전원 승인을 1분째 기다리고 있습니다. 승인하거나 반려하세요」가 안 읽음으로 남았다."""
    world.deploy_course("c3_cooling")
    c = world.alert()
    c.judge([fan()])
    world.advance(601)
    late = unread(world, "task_late")
    assert len(late) == 1 and late[0]["title"].startswith("[승인 지연]") and late[0]["url"].endswith("/task/" + c.row("운전원 승인")["id"]), late
    c.approve("운전원 승인", "skill:fan-max", "role:operator")
    assert not unread(world, "task_late")


# ---------------------------------------------------------------- 되돌릴 수 있다는 말
def effects(world, c):
    got = world.rt.effects_view(c.pid)
    return {(e.get("skill") or e["kind"]).split(":")[-1]: e for e in got["effects"]}, got


def test_입고한_발주와_끝난_정비는_처음부터_되돌릴_수_없다고_말한다(world):
    world.deploy_course("c3_spare")
    c = world.alert("SPARE_BELOW_MIN", "HYD-03", {"part_no": "P-PMP-SEAL", "need_qty": 7})
    c.judge([buy(amount=140)])
    c.approve("구매 담당 승인", "skill:buy-oem", "role:purchasing")
    assert effects(world, c)[0]["procure-part"]["reversible"], "입고 전의 발주는 취소할 수 있다"
    world.settle()
    order = effects(world, c)[0]["procure-part"]
    assert not order["reversible"] and order["inverse"] is None and order["irreversible_reason"].startswith("물건이 이미 창고에 들어와")
    world.deploy_course("c3_cooling")
    w = world.alert()
    w.judge([wash()])
    w.approve("운전원 승인", "skill:fin-wash", "role:operator")
    world.settle()
    assert effects(world, w)[0]["schedule-maintenance"]["irreversible_reason"].startswith("정비는 현장에서 이미")


def test_납기_지연_통보를_받은_발주는_아직_취소할_수_있고_실제로_취소된다(world):
    world.deploy_course("c3_spare")
    c = world.alert("SPARE_BELOW_MIN", "HYD-03", {"part_no": "P-PMP-SEAL", "need_qty": 7})
    c.judge([buy(amount=140)])
    c.approve("구매 담당 승인", "skill:buy-oem", "role:purchasing")
    world.http.ledger.append({"id": "TX-9", "decision": c.values["decision_id"], "skill": "skill:delay-delivery", "ref": "PR-0001", "before": {"id": "PR-0001"},
                              "after": {"id": "PR-0001", "status": "발주함 · 입고 대기"}, "compensates": None, "inverse": None, "irreversible_reason": "공급사가 알린 납기 변경"})
    assert effects(world, c)[0]["procure-part"]["reversible"]
    got = world.rt.compensate_effects(c.pid, str(uuid.uuid4()), ME, "role:purchasing", "다른 곳에서 산다")
    assert got["status"] == "DELIVERED" and world.http.purchases["PR-0001"]["status"] == "취소"


def test_업무_시스템이_되돌리기를_거절하면_그_까닭을_말한다(world):
    world.deploy_course("c3_spare")
    c = world.alert("SPARE_BELOW_MIN", "HYD-03", {"part_no": "P-PMP-SEAL", "need_qty": 7})
    c.judge([buy(amount=140)])
    c.approve("구매 담당 승인", "skill:buy-oem", "role:purchasing")
    world.http.purchases["PR-0001"]["status"] = "공급사가 닫음"
    got = world.rt.compensate_effects(c.pid, str(uuid.uuid4()), ME, "role:purchasing", "취소")
    order = effects(world, c)[0]["procure-part"]
    assert got["status"] == "FAILED" and order["compensation_refused"] and order["refused_reason"] == "PR-0001는 지금 상태(공급사가 닫음)에서 취소할 수 없습니다", "주소와 응답 번호는 까닭이 아니다"


def test_다시_판단으로_돌아간_건도_앞에서_설비에_보낸_명령을_나간_조치로_센다(world):
    """전에는 팬을 돌린 처리 건이 「설비나 업무 시스템에 낸 조치가 없습니다」라고 했다(사건이 앞 판단의 명령을 이력으로 옮긴다)."""
    n = [("startEvent", "S", "경보", 0, 0, MSG), ("task", "A1", "판단", 0, 1), ("userTask", "A2", "승인", 1, 2), ("exclusiveGateway", "G", "승인?", 1, 3), ("serviceTask", "C", "냉각 명령", 2, 4),
         ("serviceTask", "O", "효과 확인", 2, 5), ("exclusiveGateway", "H", "회복?", 2, 6), ("endEvent", "E", "끝", 2, 7), ("serviceTask", "X", "반려 보고", 0, 5), ("endEvent", "E2", "반려", 0, 6)]
    f = [("F1", "S", "A1"), ("F2", "A1", "A2"), ("F3", "A2", "G"), ("F4", "G", "C", "승인"), ("FX", "G", "X", "반려"), ("F5", "C", "O"), ("F6", "O", "H"), ("F7", "H", "E", "회복"), ("F8", "H", "A1", "미달"), ("FY", "X", "E2")]
    m = {"name": "다시 판단", "start": {"kind": "alert", "patterns": ["COOLER_DEGRADATION"]}, "lanes": {}, "timers": {},
         "flows": {"F4": OK, "FX": {"default": True}, "F7": {"op": "==", "value": True, "var": "recovered"}, "F8": {"default": True}},
         "tasks": {"A1": JUDGE, "A2": APPROVE, "C": COMMAND, "O": OBSERVE, "X": report("반려", "{approval_reason}")}}
    world.deploy(make("Process_r", "다시", L, n, f, (), {"G": "FX", "H": "F8"}), m, "Process_r")
    c = world.alert()
    c.judge([fan()])
    c.approve("승인", "skill:fan-max", "role:operator")
    world.ack()
    world.settle()
    assert c.incident.state == "AWAITING_APPROVAL" and c.incident.cmd_id is None
    found, view = effects(world, c)
    assert found["plc"]["cmdId"] == world.commands[0]["cmdId"] and found["plc"]["superseded"]
    assert view["resolution"]["pending"] == [], "흐름이 이미 이어서 다시 판단했다 — 정리하라고 하지 않는다"


# ---------------------------------------------------------------- 공급사 납기 지연
def test_납기_지연을_알리면_처음_예정까지_기다리지_않고_입고_예정을_바로_고친다(world):
    world.deploy_course("c3_spare")
    c = world.alert("SPARE_BELOW_MIN", "HYD-03", {"part_no": "P-PMP-SEAL", "need_qty": 7})
    c.judge([buy(amount=140)])
    c.approve("구매 담당 승인", "skill:buy-oem", "role:purchasing")
    first = c.row("입고 대기 · 검수 · 재고 반영")
    world.advance(5)
    world.http.purchases["PR-0001"]["delay_d"] = 5
    world.rt.supplier_notice(c.pid)
    row = c.row("입고 대기 · 검수 · 재고 반영")
    plan = row["draft"]["wait"]
    day = 86400 / (20 * plan["compression"])
    moved = effect_parts.parse_time(row["due_date"]) - effect_parts.parse_time(first["due_date"])
    assert row["status"] == "SUBMITTED" and abs(moved - timedelta(seconds=5 * day)) < timedelta(seconds=.1), "처음 예정에서 지연만큼 뒤로 — 누른 때부터가 아니다"
    assert (plan["delay_d"], plan["virtual_s"], plan["due_at"]) == (5, 8 * 86400, row["due_date"])
    assert [n["title"] for n in c.notes if n["title"] == "공급사 납기 지연"] == ["공급사 납기 지연"]
    world.rt.supplier_notice(c.pid)
    assert len([n for n in c.notes if n["title"] == "공급사 납기 지연"]) == 1, "같은 통보로 또 미루지 않는다"


def test_통보를_읽다가_업무_시스템에_닿지_못해도_입고를_기다리는_일은_이어진다(world):
    world.deploy_course("c3_spare")
    c = world.alert("SPARE_BELOW_MIN", "HYD-03", {"part_no": "P-PMP-SEAL", "need_qty": 7})
    c.judge([buy(amount=140)])
    c.approve("구매 담당 승인", "skill:buy-oem", "role:purchasing")
    world.http.down.add("enterprise-sim")
    world.rt.supplier_notice(c.pid)
    world.http.down.clear()
    world.settle()
    assert c.report["outcome"] == "입고 완료"


# ---------------------------------------------------------------- 고른 안이 치른 것
def test_꼴찌_안이_좋게_끝나도_치른_값을_함께_싣는다(world):
    world.deploy_course("c3_cooling")
    c = world.alert()
    did = c.judge([fan(score=3.38), wash(score=2.18, production="stop")])
    from procsvc import main
    main.book[did]["facts"] = {"order_due_h": 5.99, "order_penalty_per_h": 120}
    world.heals["HYD-01"] = {"TS1": 50.0}
    c.approve("운전원 승인", "skill:fin-wash", "role:operator")
    world.clear(c.alert)
    world.settle()
    price = {x["name"]: x["value"] for x in c.report["price"]}
    assert c.report["outcome"] == "정상"
    assert price["납기"] == "판단할 때 5시간 59분 남음 · 늦으면 납기 지연 위약금 시간당 120만 원"
    assert price["추천안과 견주면"] == "점수 2.18점 · 추천안 「팬 최대 운전」 3.38점" and "가상 설비는 정비하는 동안 서지 않아" in price["생산"]


def test_다른_안을_골라_값까지_바꿔_승인해도_AI가_처음_낸_추천안과_견준다(world):
    """값을 바꿔 승인하면 판단 기록에는 바꾼 안 하나만 남는다 — 견줄 추천안을 찾지 못해 결과 보고의 「추천안과 견주면」이 말없이 빠졌다."""
    world.deploy_course("c3_cooling")
    c = world.alert()
    slow = fan(score=2.18)
    slow["actions"][0].update(param="fan_pct", min=30)
    c.judge([wash(score=3.38), slow])
    world.ranked_now = "skill:fin-wash"
    world.values["HYD-01"]["TS1"] = 50.0
    c.approve("운전원 승인", "skill:fan-max", "role:operator", values={"fan_pct": 70})
    world.ack()
    world.clear(c.alert)
    world.settle()
    assert c.values["chosen_option"]["name"] == "팬 최대 운전(팬 속도 70 %로 바꿈)" and world.commands[-1]["actions"] == [{"code": "FAN_SET", "fan_pct": 70.0}]
    assert {x["name"]: x["value"] for x in c.report["price"]} == {"추천안과 견주면": "점수 2.18점 · 추천안 「쿨러 핀 세척」 3.38점"}


@pytest.mark.parametrize("sop, task", [("SOP-COOL-14", "쿨러 핀 세척 (SOP-COOL-14)"), ("SOP-COOL-13", "부하 70 %와 야간 핀 세척 (SOP-COOL-13)")], ids=["다른 절차", "자기 절차"])
@pytest.mark.parametrize("load", [None, 75], ids=["그대로", "부하를 바꿈"])
def test_정비_요청의_할_일은_승인한_안이_거는_그_작업의_이름이다(world, load, sop, task):
    """「부하 70 %와 야간 핀 세척」이 거는 정비는 「쿨러 핀 세척」이다. 부하를 바꿔 승인하면 판단 기록에 그 안 하나만 남아, 정비팀이 받는 할 일이 「부하 70 %와 야간 핀 세척(부하 75 %로 바꿈)」이 됐다."""
    world.deploy_course("c3_cooling")
    c = world.alert()
    night = wash({"id": "MW-NEXT", "label": "다음 야간 정비"}, id="skill:load-night", sopId="SOP-COOL-13", name="부하 70 %와 야간 핀 세척")
    night["actions"] = [{"kind": "command", "code": "LOAD_SET", "name": "부하", "param": "load_pct", "value": 70, "min": 60, "max": 100}, dict(night["actions"][0], value=sop)]
    c.judge([night, wash()])
    world.values["HYD-01"]["TS1"] = 50.0
    c.approve("운전원 승인", "skill:load-night", "role:operator", values=load and {"load_pct": load})
    world.ack()
    world.clear(c.alert)
    world.settle()
    assert [(t["after"]["task"], t["after"]["sop"]) for t in world.http.ledger if t["skill"] == "skill:schedule-maintenance"] == [(task, sop)]


def test_추천안을_그대로_승인해_생산을_멈추지_않았으면_치른_값을_지어내지_않는다(world):
    world.deploy_course("c3_cooling")
    c = world.alert()
    c.judge([fan(score=3.38, production="keep"), wash(score=2.18, production="stop")])
    c.approve("운전원 승인", "skill:fan-max", "role:operator")
    world.ack()
    world.values["HYD-01"]["TS1"] = 50.0
    world.clear(c.alert)
    world.settle()
    assert c.report["outcome"] == "정상" and "price" not in c.report
