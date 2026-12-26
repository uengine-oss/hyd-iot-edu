"""학생이 기본 흐름과 조금 다르게 그린 흐름을 실제 엔진 코드로 끝까지 돌린다(DB · 설비 · AI 는 memory_world 대역) — 말없이 멈추지 않는가, 끝났을 때 처리 건 ·
사건 · 결과 보고 · 알림이 같은 사실을 말하는가."""
import re
from datetime import timedelta

import pytest

from memory_world import COURSE, ME, ROLES, Case, World, buy, fan, iso, wash
from procsvc import approval_part, decisions, engine, instances, machine, main, mcp_check
from student_drawing import L, MSG, OK, line, make, report

CO, SP = COURSE["c3_cooling"][2]["tasks"], COURSE["c3_spare"][2]["tasks"]
AGENT, APPROVE, COMMAND, OBSERVE, ORDER = CO["T_agent"], CO["T_approve"], CO["T_cmd"], CO["T_reobs"], CO["T_wo"]
FIX = {"part": "svc:maintenance"}


@pytest.fixture
def world(monkeypatch):
    return World(monkeypatch)


def cool(world, steps, options, choose=None, **kwargs):
    """쿨러 경보 → 판단 → 운전원 승인 → steps 한 줄 흐름에서 승인까지 한 처리 건."""
    world.deploy(*line("Process_1", "내 쿨러 흐름", "COOLER_DEGRADATION", AGENT, APPROVE, steps, **kwargs))
    c = world.alert()
    c.judge(options)
    c.approve("승인", choose or options[0]["id"], "role:operator", "승인합니다")
    return c


def closed(c, kind):
    assert c.inst["status"] == "COMPLETED", [(w["activity_name"], w["status"], w.get("log")) for w in c.view["workitems"]]
    assert (c.incident.state, (c.incident.closing or {}).get("kind")) == ("CLOSED", kind), (c.incident.state, c.incident.reason, c.incident.closing)


# ---------------------------------------------------------------- 두 사람 이상이 차례로 승인
def two_approvals(world, over=300):
    """예비품 구매: 구매 담당이 승인하고 금액이 over 만 원을 넘으면 구매팀장이 한 번 더 승인한다."""
    n = [("startEvent", "S1", "재고 보충 요청", 0, 0, MSG), ("task", "A1", "발주안 제안", 0, 1), ("userTask", "A2", "구매 담당 승인", 1, 2), ("exclusiveGateway", "G1", "승인?", 1, 3),
         ("exclusiveGateway", "G2", "큰 금액?", 1, 4), ("userTask", "A3", "구매팀장 승인", 1, 5), ("exclusiveGateway", "G3", "팀장도 승인?", 1, 6),
         ("serviceTask", "A4", "발주 등록", 2, 7), ("serviceTask", "A5", "입고 확인", 2, 8), ("serviceTask", "A6", "결과 보고", 2, 9), ("endEvent", "E1", "처리 완료", 2, 10),
         ("serviceTask", "A7", "결과 보고: 반려", 0, 7), ("endEvent", "E2", "반려 종결", 0, 8)]
    f = [("F1", "S1", "A1"), ("F2", "A1", "A2"), ("F3", "A2", "G1"), ("F4", "G1", "G2", "승인"), ("F5", "G1", "A7", "반려"), ("F6", "G2", "A3", "초과"), ("F7", "G2", "A4", "이하"),
         ("F8", "A3", "G3"), ("F9", "G3", "A4", "승인"), ("F10", "G3", "A7", "반려"), ("F11", "A4", "A5"), ("F12", "A5", "A6"), ("F13", "A6", "E1"), ("F14", "A7", "E2")]
    m = {"name": "두 번 승인하는 구매", "start": {"kind": "alert", "patterns": ["SPARE_BELOW_MIN"]}, "lanes": {}, "timers": {},
         "flows": {"F4": OK, "F6": {"op": ">", "value": over, "var": "approved_amount"}, "F9": OK, "F5": {"default": True}, "F7": {"default": True}, "F10": {"default": True}},
         "tasks": {"A1": SP["T_agent"], "A2": SP["T_approve"], "A3": dict(SP["T_approve"], role="구매팀장"), "A4": SP["T_po"], "A5": SP["T_gr"],
                   "A6": report("입고 완료", "{goods_receipt.ref} 입고", "예비품 구매 결과"), "A7": report("반려", "반려 사유: {approval_reason}", "예비품 구매 결과")}}
    world.deploy(make("Process_buy", "예비품 구매", L, n, f, (), {"G1": "F5", "G2": "F7", "G3": "F10"}), m, "Process_buy")
    c = world.alert("SPARE_BELOW_MIN", "HYD-03", {"part_no": "P-PMP-SEAL", "need_qty": 20})
    c.did = c.judge([buy(), buy("sup:c-cheap", 160)])
    return c


def test_두_사람이_차례로_승인하면_승인마다_역할과_사유가_남고_마지막_승인_뒤에만_발주한다(world):
    c = two_approvals(world)
    assert c.view["approval_turn"]["after"]["kind"] == "approval" and c.view["approval_turn"]["previous"] == []
    c.approve("구매 담당 승인", "skill:buy-oem", "role:purchasing", "납기가 빠르다")
    d = main.book[c.did]
    assert c.status("구매팀장 승인") == "IN_PROGRESS" and not world.http.ledger, "둘째 승인 전에는 아무것도 내지 않는다"
    assert c.incident.state == "AWAITING_APPROVAL" and d["state"] == "PENDING_APPROVAL", "사건과 판단은 마지막 승인에서 옮긴다"
    assert [decisions.approver_roles(d, o) for o in d["options"]] == [["role:purchasing-mgr"], []], "앞사람이 고른 안만, 구매팀장이 승인한다"
    turn = c.view["approval_turn"]
    assert (turn["nth"], turn["only_option"]) == (2, "skill:buy-oem")
    assert {k: turn["previous"][0][k] for k in ("step", "by_name", "role_name", "reason", "option")} == {
        "step": "구매 담당 승인", "by_name": "담당자", "role_name": "구매 담당", "reason": "납기가 빠르다", "option": "skill:buy-oem"}
    assert turn["after"]["steps"][0] == "발주 등록"
    c.approve("구매팀장 승인", "skill:buy-oem", "role:purchasing-mgr", "예산 확인했다")
    world.settle()
    closed(c, "settled")
    rows = [(a["todo_id"], a["payload"]["role_name"], a["payload"]["reason"], a["choice"]) for a in c.view["approvals"]]
    assert rows == [(c.row("구매 담당 승인")["id"], "구매 담당", "납기가 빠르다", "as_proposed"), (c.row("구매팀장 승인")["id"], "구매팀장", "예산 확인했다", None)]
    assert [(a["role"], a["step"]) for a in main.book[c.did]["approvals"]] == [("role:purchasing", "구매 담당 승인"), ("role:purchasing-mgr", "구매팀장 승인")]
    assert len(world.http.ledger) == 2 and c.report["outcome"] == "입고 완료" and main.book[c.did]["state"] == "EXECUTED"


def test_둘째_승인자가_반려하면_반려로_끝나고_발주하지_않는다(world):
    c = two_approvals(world)
    c.approve("구매 담당 승인", "skill:buy-oem", "role:purchasing")
    c.reject("구매팀장 승인", "role:purchasing-mgr", "다음 달에 사자")
    world.settle()
    assert c.inst["status"] == "COMPLETED" and c.incident.state == "REJECTED_BY_OPERATOR" and not world.http.ledger
    assert c.report["outcome"] == "반려" and "다음 달에 사자" in c.report["summary"]
    d = main.book[c.did]
    assert d["state"] == "REJECTED" and d["rejected"]["role"] == "role:purchasing-mgr" and len(d["approvals"]) == 1
    assert "approved_by" not in c.values and "chosen_skill" not in c.values, "앞사람의 승인이 지금 사실로 남지 않는다"


def test_둘째_승인자는_앞사람이_고른_안만_그_역할로_승인한다(world):
    c = two_approvals(world)
    c.approve("구매 담당 승인", "skill:buy-oem", "role:purchasing")
    with pytest.raises(ValueError, match="앞에서 승인한 안은 「씰 키트 구매」입니다"):
        c.approve("구매팀장 승인", "skill:buy-cheap", "role:purchasing-mgr")
    with pytest.raises(PermissionError, match="이 승인은 구매팀장 이상의 역할이 합니다"):
        c.approve("구매팀장 승인", "skill:buy-oem", "role:purchasing")
    assert c.status("구매팀장 승인") == "IN_PROGRESS"


def test_금액이_작아_둘째_승인을_거치지_않으면_첫_승인으로_승인이_끝난다(world):
    c = two_approvals(world)
    c.approve("구매 담당 승인", "skill:buy-cheap", "role:purchasing")
    assert c.status("구매팀장 승인") != "IN_PROGRESS" and len(world.http.ledger) >= 1
    assert c.incident.state == "APPROVED_EXECUTING" and main.book[c.did]["state"] in ("APPROVED", "EXECUTED", "PARTIAL")


def test_정비_요청을_등록한_다음_또_승인받아_명령을_내는_흐름도_끝까지_간다(world):
    """승인 → 정비 요청 등록 → 팀장 승인 → 냉각 명령 → 효과 확인: 둘째 승인 때 사건은 이미 「정비 요청 등록」이다."""
    n = [("startEvent", "S", "경보", 0, 0, MSG), ("task", "A1", "판단", 0, 1), ("userTask", "A2", "운전원 승인", 1, 2), ("exclusiveGateway", "G1", "승인?", 1, 3), ("serviceTask", "W", "정비 요청 등록", 2, 4),
         ("userTask", "A3", "팀장 승인", 1, 5), ("exclusiveGateway", "G2", "팀장도?", 1, 6), ("serviceTask", "C", "냉각 명령", 2, 7), ("serviceTask", "O", "효과 확인", 2, 8), ("endEvent", "E", "끝", 2, 9),
         ("serviceTask", "X", "반려 보고", 1, 8), ("endEvent", "E2", "반려", 1, 9)]
    f = [("F1", "S", "A1"), ("F2", "A1", "A2"), ("F3", "A2", "G1"), ("F4", "G1", "W", "승인"), ("F5", "G1", "X", "반려"), ("F6", "W", "A3"), ("F7", "A3", "G2"), ("F8", "G2", "C", "승인"), ("F9", "G2", "X", "반려"),
         ("F10", "C", "O"), ("F11", "O", "E"), ("F12", "X", "E2")]
    m = {"name": "요청 먼저", "start": {"kind": "alert", "patterns": ["COOLER_DEGRADATION"]}, "lanes": {}, "timers": {},
         "flows": {"F4": OK, "F8": OK, "F5": {"default": True}, "F9": {"default": True}},
         "tasks": {"A1": AGENT, "A2": APPROVE, "A3": dict(APPROVE, role="설비보전팀장"), "W": ORDER, "C": COMMAND, "O": OBSERVE, "X": report("반려", "{approval_reason}")}}
    world.deploy(make("Process_2", "요청 먼저", L, n, f, (), {"G1": "F5", "G2": "F9"}), m, "Process_2")
    c = world.alert()
    c.judge([fan()])
    c.approve("운전원 승인", "skill:fan-max", "role:operator")
    assert c.incident.state == "WORK_ORDER_CREATED" and c.status("팀장 승인") == "IN_PROGRESS"
    c.approve("팀장 승인", "skill:fan-max", "role:maint-mgr")
    world.ack()
    world.values["HYD-01"]["TS1"] = 50.0
    world.clear(c.alert)
    world.settle()
    closed(c, "recovered")


@pytest.mark.parametrize("first_rejects", [False, True], ids=["구매팀장이 반려", "구매 담당이 반려"])
def test_반려하면_담당_승인으로_되돌아가는_흐름은_같은_판단에서_처음처럼_다시_고른다(world, first_rejects):
    """구매 담당 승인 → 구매팀장 승인, 반려는 어느 쪽이든 구매 담당에게 되돌아간다."""
    n = [("startEvent", "S1", "재고 보충 요청", 0, 0, MSG), ("task", "A1", "발주안 제안", 0, 1), ("userTask", "A2", "구매 담당 승인", 1, 2), ("exclusiveGateway", "G1", "승인?", 1, 3),
         ("userTask", "A3", "구매팀장 승인", 1, 5), ("exclusiveGateway", "G3", "팀장도 승인?", 1, 6), ("serviceTask", "A4", "발주 등록", 2, 7), ("serviceTask", "A6", "결과 보고", 2, 9),
         ("endEvent", "E1", "처리 완료", 2, 10)]
    f = [("F1", "S1", "A1"), ("F2", "A1", "A2"), ("F3", "A2", "G1"), ("F4", "G1", "A3", "승인"), ("F5", "G1", "A2", "반려"), ("F8", "A3", "G3"), ("F9", "G3", "A4", "승인"), ("F10", "G3", "A2", "반려"),
         ("F11", "A4", "A6"), ("F13", "A6", "E1")]
    m = {"name": "되돌리는 구매", "start": {"kind": "alert", "patterns": ["SPARE_BELOW_MIN"]}, "lanes": {}, "timers": {},
         "flows": {"F4": OK, "F9": OK, "F5": {"default": True}, "F10": {"default": True}},
         "tasks": {"A1": SP["T_agent"], "A2": SP["T_approve"], "A3": dict(SP["T_approve"], role="구매팀장"), "A4": SP["T_po"], "A6": report("정상", "끝", "결과")}}
    world.deploy(make("Process_b", "예비품 구매", L, n, f, (), {"G1": "F5", "G3": "F10"}), m, "Process_b")
    c = world.alert("SPARE_BELOW_MIN", "HYD-03", {"part_no": "P-PMP-SEAL", "need_qty": 20})
    did = c.judge([buy(), buy("sup:c-cheap", 160)])
    if first_rejects:
        c.reject("구매 담당 승인", "role:purchasing", "다시 보자")
    else:
        c.approve("구매 담당 승인", "skill:buy-oem", "role:purchasing")
        c.reject("구매팀장 승인", "role:purchasing-mgr", "더 싼 데로")
    d = main.book[did]
    assert c.status("구매 담당 승인") == "IN_PROGRESS" and d["state"] == "PENDING_APPROVAL" and not d["approvals"] and "rejected" not in d
    assert any(h["state"] == "REJECTED" and h["reason"] for h in d["history"]), "반려는 이력에 남는다"
    turn = c.view["approval_turn"]
    assert (turn["nth"], turn["only_option"], turn["previous"]) == (1, None, []), "반려된 승인은 앞 승인이 아니다"
    c.approve("구매 담당 승인", "skill:buy-cheap", "role:purchasing")
    assert not world.http.ledger and c.view["approval_turn"]["only_option"] == "skill:buy-cheap"
    c.approve("구매팀장 승인", "skill:buy-cheap", "role:purchasing-mgr")
    world.settle()
    assert c.inst["status"] == "COMPLETED" and [t["option"] for t in world.http.ledger] == ["skill:buy-cheap"]
    assert len(d["past_approvals"]) == (0 if first_rejects else 1) and [a["option"] for a in d["approvals"]] == ["skill:buy-cheap"] * 2


# ---------------------------------------------------------------- 사건을 닫는 표
def test_효과를_재지_않는_흐름의_정상_보고는_그대로_두고_확인하지_않았다고_남긴다(world):
    c = cool(world, [("냉각 명령", COMMAND)], [fan()])
    world.ack()
    world.settle()
    closed(c, "effect_unchecked")
    assert (c.report["outcome"], c.report["level"]) == ("정상", "ok")
    assert c.report["incident_note"] == "설비 명령은 실행됐지만 효과는 확인하지 않고 끝났습니다"


@pytest.mark.parametrize("answer, outcome", [("거절", "실행하지 않음"), ("답 없음", "실행 확인 안 됨")])
def test_명령이_실행되지_않았으면_흐름이_정상이라고_적었어도_정상으로_보고하지_않는다(world, answer, outcome):
    c = cool(world, [("냉각 명령", COMMAND)], [fan()])
    world.ack("REJECTED", "TRIPPED", "보호 정지 중") if answer == "거절" else world.advance(31)
    world.settle()
    assert c.inst["status"] == "COMPLETED" and c.incident.state == "ESCALATED"
    r = c.report
    assert (r["outcome"], r["level"], r["template_outcome"]) == (outcome, "fail", "정상") and "조치를 마쳤습니다" not in r["summary"]
    assert ("거절했습니다(보호 정지 중)" if answer == "거절" else "답하지 않아") in r["summary"] and r["cause"]["text"] == r["summary"]
    assert any(n["title"].startswith(f"[{outcome}]") for n in c.notes) and not any("정상" in n["title"] for n in c.notes)


def test_결과_보고_없이_끝난_흐름도_회복한_사건을_책임자_확인으로_닫지_않는다(world):
    c = cool(world, [("냉각 명령", COMMAND), ("효과 확인", OBSERVE)], [fan()], end=None)
    world.ack()
    world.values["HYD-01"]["TS1"] = 50.0
    world.clear(c.alert)
    world.settle()
    closed(c, "recovered")
    end = c.notes[-1]
    assert end["title"] == "내 쿨러 흐름 HYD-01 처리 건이 끝났습니다" and "결과: 끝" not in end["description"]


def test_결과_보고_없이_명령만_내고_끝난_사건이_효과_확인_중으로_남지_않는다(world):
    c = cool(world, [("냉각 명령", COMMAND)], [fan()], end=None)
    world.ack()
    world.settle()
    closed(c, "effect_unchecked")


def test_명령_다음에_바로_정비_요청을_등록해도_멈추지_않는다(world):
    c = cool(world, [("냉각 명령", COMMAND), ("정비 요청 등록", ORDER)], [fan()])
    world.ack()
    world.settle()
    closed(c, "effect_unchecked")
    assert c.incident.work_order["id"] == "WO-0001" and list(world.http.orders.values())[0]["window_label"].startswith("일정 미정")


def order_when_missed(world, boss=False):
    """승인 → 냉각 명령 → 효과 확인 → (회복) 정상 보고 / (미달) (팀장 승인 →) 정비 요청 등록 → 미달 보고 — 식히지 못했으니 정비를 부른다."""
    n = [("startEvent", "S", "경보", 0, 0, MSG), ("task", "A1", "판단", 0, 1), ("userTask", "A2", "승인", 1, 2), ("exclusiveGateway", "G", "승인?", 1, 3), ("serviceTask", "C", "냉각 명령", 2, 4),
         ("serviceTask", "O", "효과 확인", 2, 5), ("exclusiveGateway", "H", "회복?", 2, 6), ("serviceTask", "R", "결과 보고", 2, 9), ("endEvent", "E", "끝", 2, 10),
         ("serviceTask", "W", "정비 요청 등록", 1, 9), ("serviceTask", "Y", "미달 보고", 1, 10), ("endEvent", "E3", "미달", 1, 11), ("serviceTask", "X", "반려 보고", 0, 5), ("endEvent", "E2", "반려", 0, 6)]
    f = [("F1", "S", "A1"), ("F2", "A1", "A2"), ("F3", "A2", "G"), ("F4", "G", "C", "승인"), ("FX", "G", "X", "반려"), ("F5", "C", "O"), ("F6", "O", "H"), ("F7", "H", "R", "회복"),
         ("F9", "R", "E"), ("F10", "W", "Y"), ("F11", "Y", "E3"), ("FY", "X", "E2")]
    flows = {"F4": OK, "FX": {"default": True}, "F7": {"op": "==", "value": True, "var": "recovered"}, "F8": {"default": True}}
    tasks = {"A1": AGENT, "A2": APPROVE, "C": COMMAND, "O": OBSERVE, "W": ORDER, "R": report("정상", "회복했습니다"), "Y": report("미달", "정비 요청 {work_order.ref}"), "X": report("반려", "{approval_reason}")}
    default = {"G": "FX", "H": "F8"}
    if boss:
        n += [("userTask", "A3", "팀장 승인", 1, 7), ("exclusiveGateway", "G2", "팀장도?", 1, 8)]
        f += [("F8", "H", "A3", "미달"), ("FA", "A3", "G2"), ("FB", "G2", "W", "승인"), ("FC", "G2", "X", "반려")]
        flows.update(FB=OK, FC={"default": True})
        tasks["A3"], default["G2"] = dict(APPROVE, role="설비보전팀장"), "FC"
    else:
        f += [("F8", "H", "W", "미달")]
    world.deploy(make("Process_m", "흐름", L, n, f, (), default), {"name": "미달이면 정비 요청", "start": {"kind": "alert", "patterns": ["COOLER_DEGRADATION"]}, "lanes": {}, "timers": {},
                                                                   "flows": flows, "tasks": tasks}, "Process_m")
    c = world.alert()
    c.judge([fan()])
    c.approve("승인", "skill:fan-max", "role:operator")
    return c


@pytest.mark.parametrize("answer, reason", [("DONE", "MITIGATION_FAILED"), ("REJECTED", "PLC REJECTED"), (None, "ACK_TIMEOUT")], ids=["식히지 못함", "설비가 거절", "답 없음"])
def test_식히지_못했으면_정비를_부르는_흐름이_끝까지_가고_사건은_미달로_남는다(world, answer, reason):
    """지키려는 것은 「사람이 승인했는가」다 — 승인한 조치가 듣지 않았거나 실행되지 않은 것은 정비 요청을 막을 까닭이 아니다."""
    c = order_when_missed(world)
    if answer:
        world.ack(answer, "MODE_MISMATCH", "운전 모드 확인 필요")
    world.settle()
    assert c.inst["status"] == "COMPLETED", c.view["attention"]
    assert c.incident.state == "ESCALATED" and c.incident.reason.startswith(reason) and c.incident.work_order["id"] in world.http.orders
    assert c.report["outcome"] == "미달" and c.report["refs"]["work_order"] == c.incident.work_order["id"]


@pytest.mark.parametrize("approve", [True, False], ids=["팀장이 승인", "팀장이 반려"])
def test_식히지_못한_뒤_팀장이_승인해야_정비를_부르는_흐름(world, approve):
    c = order_when_missed(world, boss=True)
    world.ack()
    world.settle()
    assert c.incident.reason == "MITIGATION_FAILED" and c.status("팀장 승인") == "IN_PROGRESS" and not world.http.orders
    if approve:
        c.approve("팀장 승인", "skill:fan-max", "role:maint-mgr")
    else:
        c.reject("팀장 승인", "role:maint-mgr", "내가 직접 보겠다")
    world.settle()
    assert c.inst["status"] == "COMPLETED" and len(world.http.orders) == (1 if approve else 0) and c.incident.state == "ESCALATED"


@pytest.mark.parametrize("answer_after", [1, 8])
def test_명령과_정비_요청을_나란히_그려도_설비의_답을_기다리는_동안_정비_요청이_나간다(world, answer_after):
    n = [("startEvent", "S", "경보", 0, 0, MSG), ("task", "A1", "판단", 0, 1), ("userTask", "A2", "승인", 1, 2), ("exclusiveGateway", "G", "승인?", 1, 3), ("parallelGateway", "P", "함께", 2, 4),
         ("serviceTask", "C", "냉각 명령", 2, 5), ("serviceTask", "W", "정비 요청 등록", 1, 5), ("parallelGateway", "J", "모음", 2, 6), ("serviceTask", "R", "결과 보고", 2, 7), ("endEvent", "E", "끝", 2, 8),
         ("serviceTask", "X", "반려 보고", 0, 5), ("endEvent", "E2", "반려", 0, 6)]
    f = [("F1", "S", "A1"), ("F2", "A1", "A2"), ("F3", "A2", "G"), ("F4", "G", "P", "승인"), ("FX", "G", "X", "반려"), ("F5", "P", "C"), ("F6", "P", "W"), ("F7", "C", "J"), ("F8", "W", "J"),
         ("F9", "J", "R"), ("F10", "R", "E"), ("FY", "X", "E2")]
    m = {"name": "나란히", "start": {"kind": "alert", "patterns": ["COOLER_DEGRADATION"]}, "lanes": {}, "timers": {}, "flows": {"F4": OK, "FX": {"default": True}},
         "tasks": {"A1": AGENT, "A2": APPROVE, "C": COMMAND, "W": ORDER, "R": report("정상", "마쳤습니다"), "X": report("반려", "{approval_reason}")}}
    world.deploy(make("Process_p", "흐름", L, n, f, (), {"G": "FX"}), m, "Process_p")
    c = world.alert()
    c.judge([fan()])
    c.approve("승인", "skill:fan-max", "role:operator")
    for _ in range(answer_after):
        world.advance(1)
    assert len(world.http.orders) == 1 and c.incident.state == "AWAITING_ACK", "영수증을 적어도 설비의 답을 기다리는 상태를 덮지 않는다"
    world.ack()
    world.settle()
    closed(c, "effect_unchecked")


def test_정비_요청만_등록하고_정상이라고_보고하면_경보가_풀리기를_기다린다(world):
    c = cool(world, [("정비 요청 등록", ORDER)], [wash()])
    assert c.inst["status"] == "COMPLETED" and c.incident.state == "AWAITING_CLEAR"
    world.clear(c.alert)
    assert (c.incident.state, c.incident.closing["kind"]) == ("CLOSED", "cleared")


def test_정비_요청_등록이라고_보고하면_등록까지만_했다고_말하고_닫는다(world):
    c = cool(world, [("정비 요청 등록", ORDER)], [wash()], end=("결과 보고", report("정비 요청 등록", "정비 요청 {work_order.ref} 등록")))
    closed(c, "result_unchecked")
    assert c.report["incident_note"] == "승인한 일은 냈고 결과는 확인하지 않고 끝났습니다. 경보는 아직 켜져 있습니다"


# ---------------------------------------------------------------- 효과 확인
def test_정비_수행_다음에_둔_효과_확인이_회복을_잰다(world):
    world.heals["HYD-01"] = {"TS1": 48.0}
    c = cool(world, [("정비 수행", FIX), ("효과 확인", OBSERVE)], [wash()])
    assert c.incident.state == "RE_OBSERVING", c.stuck("효과 확인") if c.view["attention"] else c.incident.state
    world.clear(c.alert)
    world.settle()
    closed(c, "recovered")
    assert c.values["recovered"] is True and c.report["outcome"] == "정상" and c.report["values"][0]["value"] == 48.0


def test_결과에_싣는_값은_효과_확인이_판정에_쓴_그_값이다(world, monkeypatch):
    """2026-12-24 9회차 그림: 진행 상황은 「51.2 ℃로 판정」인데 결과 칸은 50.7 ℃였다 — 보고가 몇 초 뒤의 설비를 다시 읽었다."""
    world.heals["HYD-01"] = {"TS1": 48.0}
    c = cool(world, [("정비 수행", FIX), ("효과 확인", OBSERVE)], [wash()])
    verdict = world.rt.hooks.reobservation_verdict

    def judged(*args):
        done = verdict(*args)
        world.values["HYD-01"]["TS1"] = 44.0            # 판정한 뒤에도 설비는 계속 식는다
        return done
    monkeypatch.setattr(world.rt.hooks, "reobservation_verdict", judged)
    world.clear(c.alert)
    world.settle()
    row = c.report["values"][0]
    assert (row["value"], row["limit"], row["ok"]) == (48.0, "55 ℃ 아래", True) and world.values["HYD-01"]["TS1"] == 44.0


@pytest.mark.parametrize("healed, outcome", [(True, "정상"), (False, "미달")], ids=["정비가 들음", "정비가 듣지 않음"])
def test_설비가_명령을_거절해도_그_뒤에_한_정비의_효과는_잰다(world, healed, outcome):
    """2026-12-23 찾음: 「부하를 낮추고 핀을 세척한다」를 승인했는데 설비가 부하 명령을 거절하면, 세척으로 고친 뒤의 효과 확인도 재지 않고 「회복 아님」을 냈다."""
    both = wash(actions=[{"kind": "command", "code": "LOAD_SET", "name": "펌프 부하", "param": "pct", "value": 70, "min": 0, "max": 100},
                         {"kind": "transaction", "code": "WO_CREATE", "target": "sys:cmms", "value": "SOP-COOL-14"}])
    c = cool(world, [("부하 명령", COMMAND), ("정비 요청 등록", ORDER), ("정비 수행", FIX), ("효과 확인", OBSERVE)], [both])
    if healed:
        world.heals["HYD-01"] = {"TS1": 48.0}
    world.ack("REJECTED", "MODE_MISMATCH", "운전 모드 확인 필요")
    while c.status("효과 확인") == "TODO":
        world.advance(1)
    assert c.incident.state == "RE_OBSERVING", (c.incident.state, c.view["attention"])
    if healed:
        world.clear(c.alert)
    world.settle()
    if healed:
        closed(c, "recovered")
    assert c.values["recovered"] is healed and c.report["outcome"] == outcome, c.report
    assert "승인한 설비 명령은 설비가 거절해 실행되지 않았습니다(운전 모드 확인 필요)" in c.report["summary"], "승인한 명령이 나가지 않은 것은 회복했어도 말한다"


def test_정비가_듣지_않았는데_흐름이_정상이라고_적어도_미달로_보고한다(world):
    c = cool(world, [("정비 수행", FIX), ("효과 확인", OBSERVE)], [wash()])
    world.settle()
    assert c.incident.state == "ESCALATED" and (c.report["outcome"], c.report["template_outcome"]) == ("미달", "정상")
    assert "기준 안으로 돌아오지 않았" in c.report["summary"]


def test_보호_정지로_식은_값은_회복이_아니다(world):
    c = cool(world, [("냉각 명령", COMMAND), ("효과 확인", OBSERVE)], [fan()])
    world.ack()
    trip = world.alert("PUMP_LEAKAGE", "HYD-01", {"trip": "OVERTEMP"})
    trip.alert["name"] = "과열 인터록 트립"
    trip.incident.card["alert"]["name"] = "과열 인터록 트립"
    world.values["HYD-01"]["TS1"] = 40.0
    world.clear(c.alert)
    world.settle()
    assert c.values["recovered"] is False and c.incident.reason == "TRIPPED_AFTER_ACTION: 과열 인터록 트립"
    assert c.report["outcome"] == "미달" and "보호 정지(과열 인터록 트립)" in c.report["summary"]


def test_설비_값을_읽지_못하면_미달로_치지_않고_다시_읽는다(world):
    c = cool(world, [("냉각 명령", COMMAND), ("효과 확인", OBSERVE)], [fan()])
    world.ack()
    world.clear(c.alert)
    world.unreadable.add("TS1")
    world.advance(46)
    row = c.row("효과 확인")
    assert row["status"] == "SUBMITTED" and row["retry"] >= 1 and c.incident.state == "RE_OBSERVING"
    world.unreadable.clear()
    world.values["HYD-01"]["TS1"] = 50.0
    world.settle()
    closed(c, "recovered")


def test_설비_값을_끝내_읽지_못하면_까닭을_말하며_멈추고_그_단계만_다시_할_수_있다(world):
    c = cool(world, [("냉각 명령", COMMAND), ("효과 확인", OBSERVE)], [fan()])
    world.ack()
    world.clear(c.alert)
    world.unreadable.add("TS1")
    world.settle()
    step = c.stuck("효과 확인")
    assert "유온(TS1) 값을 읽지 못해" in step["reason"] and "[이 단계 다시 하기]" in step["reason"] and step["actions"] == ["step_retry", "close"]
    world.unreadable.clear()
    world.values["HYD-01"]["TS1"] = 50.0
    world.rt.retry_effect_step(c.row("효과 확인")["id"], ME, "role:operator")
    world.settle()
    closed(c, "recovered")


def test_회복_기준이_없는_경보에서_명령을_내려_하면_까닭을_말하며_멈춘다(world):
    """등록 검사가 막지만, 막기 전에 등록한 흐름은 실행에서 만난다."""
    inc = machine.Incident.from_card("INC-x", {"alert": {"asset": "HYD-03", "alertId": "A", "pattern": "SPARE_BELOW_MIN"}},
                                     {"pattern": "SPARE_BELOW_MIN", "criterion": None, "route": "response"})
    machine.on_card(inc)
    with pytest.raises(ValueError, match="회복 기준이 정해져 있지 않습니다"):
        machine.on_approve(inc, ME, fan(), [{"code": "FAN_SET", "pct": 100}], world.time, machine.Effects())


# ---------------------------------------------------------------- 미달이면 다시 판단
def again_flow(world, back="A1", name="다시 판단"):
    """승인 → 냉각 명령 → 효과 확인 → (미달) back 단계로 되돌아감 / (회복) 정상 보고."""
    n = [("startEvent", "S", "경보", 0, 0, MSG), ("task", "A1", "판단", 0, 1), ("userTask", "A2", "승인", 1, 2), ("exclusiveGateway", "G", "승인?", 1, 3), ("serviceTask", "C", "냉각 명령", 2, 4),
         ("serviceTask", "O", "효과 확인", 2, 5), ("exclusiveGateway", "H", "회복?", 2, 6), ("serviceTask", "R", "결과 보고", 2, 7), ("endEvent", "E", "끝", 2, 8), ("serviceTask", "X", "반려 보고", 1, 5), ("endEvent", "E2", "반려", 1, 6)]
    f = [("F1", "S", "A1"), ("F2", "A1", "A2"), ("F3", "A2", "G"), ("F4", "G", "C", "승인"), ("FX", "G", "X", "반려"), ("F5", "C", "O"), ("F6", "O", "H"), ("F7", "H", "R", "회복"), ("F8", "H", back, "미달"), ("F9", "R", "E"), ("FY", "X", "E2")]
    m = {"name": name, "start": {"kind": "alert", "patterns": ["COOLER_DEGRADATION"]}, "lanes": {}, "timers": {},
         "flows": {"F4": OK, "FX": {"default": True}, "F7": {"op": "==", "value": True, "var": "recovered"}, "F8": {"default": True}},
         "tasks": {"A1": AGENT, "A2": APPROVE, "C": COMMAND, "O": OBSERVE, "R": report("정상", "회복했습니다"), "X": report("반려", "반려 사유: {approval_reason}")}}
    world.deploy(make("Process_3", name, L, n, f, (), {"G": "FX", "H": "F8"}), m, "Process_3")
    c = world.alert()
    c.judge([fan(), dict(fan(), id="skill:fan-80", name="팬 80 %", sopId="SOP-COOL-02")])
    return c


@pytest.mark.parametrize("back", ["A1", "A2"])
def test_효과가_없으면_다시_판단이나_승인으로_돌아가_새_명령을_낸다(world, back):
    c = again_flow(world, back)
    c.approve("승인", "skill:fan-max", "role:operator")
    first = world.commands[-1]["cmdId"]
    world.ack()
    world.settle()
    assert c.inst["status"] == "RUNNING" and c.incident.state == "AWAITING_APPROVAL" and c.incident.cmd_id is None
    assert c.incident.superseded[-1]["cmdId"] == first and c.incident.superseded[-1]["reason_before"] == "MITIGATION_FAILED", "앞 명령은 이력으로 남는다"
    assert "approved_by" not in c.values
    if back == "A1":
        c.judge([dict(fan(), id="skill:fan-80", name="팬 80 %")])
    else:
        assert main.book[c.values["decision_id"]]["state"] == "PENDING_APPROVAL", "같은 판단의 다른 안을 새로 고를 수 있다"
    c.approve("승인", "skill:fan-80", "role:operator", "다른 안으로")
    assert len(world.commands) == 2 and world.commands[-1]["cmdId"] != first
    world.ack()
    world.values["HYD-01"]["TS1"] = 50.0
    world.clear(c.alert)
    world.settle()
    closed(c, "recovered")
    assert c.report["outcome"] == "정상" and len(c.view["approvals"]) == 2


def test_다시_판단하는_동안_경보가_풀리면_조치_전_해소가_아니라_앞_조치_뒤_해소다(world):
    c = again_flow(world)
    c.approve("승인", "skill:fan-max", "role:operator")
    world.ack()
    world.settle()
    world.clear(c.alert)
    world.settle()
    closed(c, "late")
    assert c.report["outcome"] == "앞 조치 뒤 해소" and "아무 조치도 하지 않고" not in c.report["summary"]


def test_다시_돌아온_승인을_반려해도_앞_명령을_근거로_막히지_않는다(world):
    c = again_flow(world)
    c.approve("승인", "skill:fan-max", "role:operator")
    world.ack()
    world.settle()
    c.judge([fan()])
    c.reject("승인", "role:operator", "정비로 해결하자")
    world.settle()
    assert c.inst["status"] == "COMPLETED" and c.incident.state == "REJECTED_BY_OPERATOR" and c.report["outcome"] == "반려"


# ---------------------------------------------------------------- 같은 경보가 또 울림
def test_앞_건이_열려_있을_때_온_같은_경보는_그_건에_적고_끝난_뒤에_온_것은_새_건이다(world):
    c = cool(world, [("냉각 명령", COMMAND), ("효과 확인", OBSERVE)], [fan()])
    again = [world.alert() for _ in range(3)]
    assert {a.pid for a in again} == {c.pid} and len(world.repo.instances) == 1 and len(main.incidents) == 1
    assert c.view["repeats"]["count"] == 3 and len(c.view["repeats"]["times"]) == 3 and c.incident.to_dict()["repeats"]["count"] == 3
    other = world.alert("PUMP_LEAKAGE")
    assert other.pid != c.pid, "다른 종류의 경보는 묶지 않는다"
    assert world.alert(asset="HYD-02").pid != c.pid, "다른 설비의 경보는 묶지 않는다"
    world.ack()
    world.values["HYD-01"]["TS1"] = 50.0
    world.clear(c.alert)
    assert not c.incident.cleared, "나중에 또 울린 경보가 아직 켜져 있다"
    world.clear(again[-1].alert)
    assert c.incident.cleared
    world.settle()
    closed(c, "recovered")
    assert world.alert().pid != c.pid


def test_감지_프로그램이_백_번_보내도_처리_건은_하나이고_기록을_덮지_않는다(world):
    world.deploy_course("c3_cooling")
    c = world.alert()
    for _ in range(100):
        world.alert()
    assert len(world.repo.instances) == 1 and c.view["repeats"]["count"] == 100 and len(c.view["repeats"]["times"]) == 20
    assert len([e for e in world.repo.events if e["job_id"] == "ALERT_REPEATED"]) == 28


# ---------------------------------------------------------------- 재고 · 정기 정비 · 오일
def test_입고_확인을_빼도_오지_않을_경보_해제를_기다리지_않고_재고_값으로_끝을_본다(world):
    world.deploy(*line("Process_4", "재고", "SPARE_BELOW_MIN", SP["T_agent"], SP["T_approve"], [("발주", SP["T_po"])]))
    c = world.alert("SPARE_BELOW_MIN", "HYD-03", {"part_no": "P-PMP-SEAL", "need_qty": 20})
    c.judge([buy()])
    c.approve("승인", "skill:buy-oem", "role:purchasing")
    world.settle()
    closed(c, "settled")
    assert "가용 재고 24개, 재주문점 10개" in c.report["incident_note"]


def test_발주하지_않은_채_정상이라고_보고하면_재고가_그대로라고_말한다(world):
    world.deploy(*line("Process_4", "재고", "SPARE_BELOW_MIN", SP["T_agent"], SP["T_approve"], []))
    c = world.alert("SPARE_BELOW_MIN", "HYD-03", {"part_no": "P-PMP-SEAL", "need_qty": 20})
    c.judge([buy()])
    c.approve("승인", "skill:buy-oem", "role:purchasing")
    world.settle()
    assert c.incident.state == "ESCALATED" and c.incident.reason.startswith("BUSINESS_OPEN") and c.report["outcome"] == "미달"
    assert "가용 재고 4개, 재주문점 10개" in c.report["summary"] and "설비 상태" not in c.report["summary"]


def test_오일_분석은_다시_분석해_확인하라고_말하며_끝난다(world):
    world.deploy(*line("Process_5", "오일", "OIL_ANALYSIS", AGENT, APPROVE, [("정비 요청 등록", ORDER)]))
    c = world.alert("OIL_ANALYSIS", "HYD-01", {"item": "tan"})
    c.judge([dict(wash(), name="작동유 교환")])
    c.approve("승인", "skill:fin-wash", "role:operator")
    world.settle()
    closed(c, "recheck")
    assert c.report["incident_note"] == "승인한 일은 마쳤습니다. 나아졌는지는 다시 분석해 확인하세요"


# ---------------------------------------------------------------- 정비 시간
def test_정비_시기가_정해지지_않은_안은_정비한_것처럼_넘기지_않고_사람에게_넘긴다(world):
    c = cool(world, [("정비 수행", FIX)], [wash({"undecided": True, "label": "일정 미정 — 정비 담당자가 정함"})])
    step = c.stuck("정비 수행")
    assert "정비 일정이 정해지지 않아 정비를 수행하지 않았습니다" in step["reason"] and not world.http.restored and step["actions"] == ["close"]


def test_정비가_없는_안으로_정비_수행에_오면_정비하지_않는다(world):
    c = cool(world, [("정비 수행", FIX)], [fan()])
    assert "정비가 없어 정비를 수행하지 않았습니다" in c.stuck("정비 수행")["reason"] and not world.http.restored


def test_점검만_하는_조치는_설비_상태가_그대로라고_말한다(world):
    c = cool(world, [("정비 수행", FIX)], [dict(wash(), sopId="SOP-FAN-11", name="쿨러 팬 점검")])
    note = next(n for n in c.notes if n["title"] == "HYD-01 정비 완료")
    assert "설비 상태는 그대로입니다" in note["description"]


# ---------------------------------------------------------------- 업무 시스템이 끊김
def test_업무_시스템이_1분_끊겨도_쉬어_가며_다시_해_이어진다(world):
    world.deploy(*line("Process_1", "내 쿨러 흐름", "COOLER_DEGRADATION", AGENT, APPROVE, [("정비 요청 등록", ORDER)]))
    c = world.alert()
    c.judge([wash()])
    world.http.down.add("enterprise-sim")
    c.approve("승인", "skill:fin-wash", "role:operator")
    start = world.time
    for _ in range(60):
        world.advance(1)
    row = c.row("정비 요청 등록")
    assert row["status"] == "SUBMITTED" and 4 <= row["retry"] <= 7, (row["status"], row["retry"])
    last = [e for e in world.repo.events if e.get("todo_id") == row["id"] and e["event_type"] == "error"][-1]["data"]
    assert "업무 시스템" in last["friendly"] and "닿지 못했습니다" in last["friendly"] and "다시 합니다" in last["friendly"] and last["next_at"]
    assert "URLError" not in last["friendly"] and "Connection refused" not in last["friendly"]
    world.http.down.clear()
    world.settle()
    assert c.status("정비 요청 등록") == "DONE" and (world.time - start) < timedelta(minutes=3) and len(world.http.ledger) == 1


def test_끝내_닿지_못하면_멈추고_같은_내용을_다시_보내면_이어진다(world):
    world.deploy(*line("Process_4", "재고", "SPARE_BELOW_MIN", SP["T_agent"], SP["T_approve"], [("발주", SP["T_po"]), ("입고 확인", SP["T_gr"])]))
    c = world.alert("SPARE_BELOW_MIN", "HYD-03", {"part_no": "P-PMP-SEAL", "need_qty": 20})
    c.judge([buy()])
    c.approve("승인", "skill:buy-oem", "role:purchasing")
    world.http.down.add("enterprise-sim")
    world.settle()
    step = c.stuck("입고 확인")
    assert step["actions"] == ["effect_retry", "close"] and step["retry_role"] == "role:purchasing"
    assert "연결이 돌아온 뒤 [같은 내용 다시 전달]을 누르세요" in step["reason"] and "다시 수행" not in step["reason"]
    assert c.view["workitems"] and world.repo.get_workitem(step["workitem"])["due_date"] is None
    world.http.down.clear()
    world.rt.retry_effect_step(step["workitem"], ME, "role:purchasing")
    world.settle()
    closed(c, "settled")
    assert [t["skill"] for t in world.http.ledger] == ["skill:procure-part", "skill:receive-goods"]


def test_꺼진_도구_서버는_거절이_아니라_닿지_않음이라_쉬어_가며_다시_한다():
    """승인 뒤 메일 · MCP 호출에서 서버가 꺼졌거나 다시 켜지는 중(연결 거부) — 실제 mcp_check 의 답을 엔진이 읽는다."""
    import socket
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    out = mcp_check.call_effect({"url": f"http://127.0.0.1:{port}/mcp", "transport": "streamable_http"}, "send_mail", {"to": "a"}, idempotency_key="k")
    assert (out["status"], out["error_kind"], out["sent"]) == ("failed", "down", False)
    assert instances.failure_kind(instances.ServiceExecutionError(out)) == "unreachable"


def test_옛_판이_저장해_둔_꼴이_다른_정비_요청도_다시_보내면_이어진다(world):
    world.http.down.add("enterprise-sim")
    c = cool(world, [("정비 요청 등록", ORDER)], [wash()])
    world.settle()
    step = c.stuck("정비 요청 등록")
    c.incident.work_order_request["item"].update(work_order_only=True, value="핀 세척")      # 2026-12-22 판이 저장한 꼴: 칸이 더 있고 할 일 글이 다르다
    world.http.down.clear()
    world.rt.retry_effect_step(step["workitem"], ME, step["retry_role"])
    world.settle()
    assert c.status("정비 요청 등록") == "DONE" and len(world.http.orders) == 1
    assert "work_order_only" not in c.incident.work_order_request["item"]


def test_업무_시스템이_거절하면_되풀이하지_않고_그_까닭으로_멈춘다(world):
    world.http.refuse["schedule-maintenance"] = "HYD-01의 정비 일정에 없는 정비 시간입니다"
    c = cool(world, [("정비 요청 등록", ORDER)], [wash()])
    row, step = c.row("정비 요청 등록"), c.stuck("정비 요청 등록")
    assert row["retry"] == 1 and "정비 일정에 없는 정비 시간입니다" in step["reason"]


def test_설비_시뮬레이터가_끊겨도_정비_수행이_이어지고_정비_요청은_한_번만_완료된다(world):
    world.deploy(*line("Process_1", "내 쿨러 흐름", "COOLER_DEGRADATION", AGENT, APPROVE, [("정비 요청 등록", ORDER), ("정비 수행", FIX)]))
    c = world.alert()
    c.judge([wash()])
    world.http.down.add("plant-sim")
    c.approve("승인", "skill:fin-wash", "role:operator")
    world.advance(10)
    world.http.down.clear()
    world.settle()
    assert c.status("정비 수행") == "DONE" and [t["skill"] for t in world.http.ledger].count("skill:complete-maintenance") == 1


# ---------------------------------------------------------------- 승인 전에 말하고, 말한 대로 멈춘다
def test_설비_명령이_없는_안을_승인하면_멈춘다고_승인_전에_말하고_실제로_바로_멈춘다(world):
    world.deploy(*line("Process_1", "내 쿨러 흐름", "COOLER_DEGRADATION", AGENT, APPROVE, [("냉각 명령", COMMAND)]))
    c = world.alert()
    c.judge([wash(), fan()])
    skips = world.rt.card_skips(main.book[c.values["decision_id"]])
    assert "이 안에는 설비 명령이 없어, 승인하면 「냉각 명령」 단계에서 멈춥니다" in skips["skill:fin-wash"]["text"] and not skips["skill:fan-max"]["text"]
    c.approve("승인", "skill:fin-wash", "role:operator")
    step = c.stuck("냉각 명령")
    assert c.row("냉각 명령")["retry"] == 1 and "「쿨러 핀 세척」에는 설비 명령이 없습니다" in step["reason"] and step["actions"] == ["close"]
    world.rt.close_agent_task(step["workitem"], ME, "명령이 없는 안")
    world.settle()
    assert c.inst["status"] != "RUNNING" and c.incident.state == "ESCALATED" and c.incident.reason.startswith("PROCESS_ENDED")


# ---------------------------------------------------------------- 알림
def test_받을_사람이_없는_역할과_값이_없는_조건은_알렸다고_세지_않고_보고에_적는다(world):
    world.repo.members = [m for m in world.repo.members if m["role_id"] != "role:prod-mgr"]
    drawing = line("Process_1", "내 쿨러 흐름", "COOLER_DEGRADATION", AGENT, APPROVE, [("냉각 명령", COMMAND)],
                   end=("결과 보고", report("정상", "마쳤습니다", notify=[{"role": "role:prod-mgr", "when": "True"}, {"role": "role:operator", "when": "risk_score > 300"}])))
    got = world.check(*drawing)
    assert not got["ok"], "값을 내는 단계가 없는 조건은 등록 검사가 막는다"
    drawing[1]["tasks"]["M1"]["config"]["notify"].pop()
    world.deploy(*drawing)
    c = world.alert()
    c.judge([fan()])
    c.approve("승인", "skill:fan-max", "role:operator")
    world.ack()
    world.settle()
    assert c.report["notes"] == ["알림을 받을 사람이 없습니다: 생산관리자"] and "알림을 받을 사람이 없습니다: 생산관리자" in c.report["summary"]
    assert c.report["notification_count"] == 1


def test_보고가_알린_역할의_이름을_남긴다(world):
    """2026-12-24 9회차 실습 그림: 「생산관리자에게 알림」을 그리고 역할을 골랐는데 화면은 「담당자에게 알렸습니다」라고만 했다 — 누구를 골랐는지가 기록에 없었다."""
    world.deploy(*line("Process_1", "내 쿨러 흐름", "COOLER_DEGRADATION", AGENT, APPROVE, [("냉각 명령", COMMAND)],
                       end=("결과 보고", report("정상", "마쳤습니다", notify=[{"role": "role:prod-mgr", "when": "True"}, {"role": "role:maint-mgr", "when": "approval == '반려'"}]))))
    c = world.alert()
    c.judge([fan()])
    c.approve("승인", "skill:fan-max", "role:operator")
    world.ack()
    world.settle()
    assert c.report["notified"] == ["생산관리자"] and c.report["notes"] == [], c.report      # 조건이 맞지 않은 역할은 알렸다고 하지 않는다


# ---------------------------------------------------------------- 일반 사람 승인(에이전트가 낸 안) 두 번
def test_내_에이전트가_낸_안을_두_사람이_차례로_승인한다(world):
    ask = lambda role: {"part": "human:approve", "role": role, "config": {"options": "proposal.options", "key": "slot"}}
    n = [("startEvent", "S", "경보", 0, 0, MSG), ("task", "A1", "제안", 0, 1), ("userTask", "A2", "운전원 승인", 1, 2), ("exclusiveGateway", "G1", "승인?", 1, 3), ("userTask", "A3", "팀장 승인", 1, 4), ("exclusiveGateway", "G2", "팀장도?", 1, 5),
         ("serviceTask", "R", "결과 보고", 2, 6), ("endEvent", "E", "끝", 2, 7), ("serviceTask", "X", "반려 보고", 1, 6), ("endEvent", "E2", "반려", 1, 7)]
    f = [("F1", "S", "A1"), ("F2", "A1", "A2"), ("F3", "A2", "G1"), ("F4", "G1", "A3", "승인"), ("F5", "G1", "X", "반려"), ("F6", "A3", "G2"), ("F7", "G2", "R", "승인"), ("F8", "G2", "X", "반려"), ("F9", "R", "E"), ("FY", "X", "E2")]
    m = {"name": "내 제안", "start": {"kind": "alert", "patterns": ["COOLER_DEGRADATION"]}, "lanes": {}, "timers": {}, "flows": {"F4": OK, "F7": OK, "F5": {"default": True}, "F8": {"default": True}},
         "tasks": {"A1": {"part": "agent", "agent": "agent:cooling", "instruction": "안을 낸다", "outputs": [{"key": "proposal", "type": "object", "text": "안"}]},
                   "A2": ask("운전원"), "A3": ask("설비보전팀장"), "R": report("알림", "{approved_role_name} 승인"), "X": report("반려", "반려 사유: {approval_reason}")}}
    world.deploy(make("Process_6", "내 제안", L, n, f, (), {"G1": "F5", "G2": "F8"}), m, "Process_6")
    c = world.alert()
    wi = c.row("제안")
    options = [{"slot": "1번", "name": "라인 A"}, {"slot": "2번", "name": "라인 B"}]
    world.repo.update_workitem({"id": wi["id"], "status": "SUBMITTED", "output": {"proposal": {"options": options}}, "consumer": None, "draft_status": "COMPLETED"})
    world.tick()
    world.rt.approve(c.row("운전원 승인")["id"], approval_part.APPROVE, "2번", ME, "role:operator", "빠르다")
    world.tick()
    turn = c.view["approval_turn"]
    assert (turn["nth"], turn["only_option"], turn["previous"][0]["option_name"], turn["previous"][0]["role_name"]) == (2, "2번", "라인 B", "운전원")
    with pytest.raises(ValueError, match="앞에서 승인한 안은 「라인 B」입니다"):
        world.rt.approve(c.row("팀장 승인")["id"], approval_part.APPROVE, "1번", ME, "role:maint-mgr", "")
    world.rt.approve(c.row("팀장 승인")["id"], approval_part.APPROVE, "2번", ME, "role:maint-mgr", "")
    world.settle()
    assert c.inst["status"] == "COMPLETED" and c.report["summary"].startswith("설비보전팀장 승인") and c.incident.state == "CLOSED"


# ---------------------------------------------------------------- 승인을 처리하다 끊긴 때 · 다시 수행
def fail_delivery_once(world, text="업무 DB 연결이 끊겼습니다"):
    real, state = world.rt.hooks.deliver_approval, {"left": 1}

    def deliver(row):
        if state["left"]:
            state["left"] -= 1
            raise ValueError(text)
        return real(row)
    world.rt.hooks.deliver_approval = deliver


def propose(world, c, *slots):
    """내 에이전트가 「제안」 단계에서 안 목록을 낸다."""
    wi = c.row("제안")
    assert wi["status"] == "IN_PROGRESS", wi["status"]
    world.repo.update_workitem({"id": wi["id"], "status": "SUBMITTED", "consumer": None, "draft_status": "COMPLETED",
                                "output": {"proposal": {"options": [{"slot": s, "name": f"라인 {s}"} for s in slots]}}})
    world.tick()


def say(world, c, step, decision, option=None, role="role:operator", reason="까닭"):
    world.rt.approve(c.row(step)["id"], decision, option, ME, role, reason)
    world.tick()


OPEN_CHOICE = lambda role: {"part": "human:approve", "role": role, "config": {"options": "proposal.options", "key": "slot"}}
PROPOSE = {"part": "agent", "agent": "agent:cooling", "instruction": "안을 낸다", "outputs": [{"key": "proposal", "type": "object", "text": "안"}]}


def proposals(world, kind, back):
    """제안(AI) → 운전원 승인 → 팀장 승인 → 보고. 팀장이 반려하면 back(제안 · 운전원 승인)으로 되돌아간다."""
    alert = kind == "경보로 시작"
    n = [("startEvent", "S", "시작", 0, 0, *([MSG] if alert else [])), ("task", "A1", "제안", 0, 1), ("userTask", "A2", "운전원 승인", 1, 2), ("userTask", "A3", "팀장 승인", 1, 4),
         ("exclusiveGateway", "G2", "팀장도?", 1, 5), ("serviceTask", "R", "결과 보고", 2, 6), ("endEvent", "E", "끝", 2, 7)]
    f = [("F1", "S", "A1"), ("F2", "A1", "A2"), ("F4", "A2", "A3"), ("F6", "A3", "G2"), ("F7", "G2", "R", "승인"), ("F8", "G2", back, "반려"), ("F9", "R", "E")]
    start = {"kind": "alert", "patterns": ["COOLER_DEGRADATION"]} if alert else {"kind": "human", "fields": []}
    m = {"name": "다시 제안", "start": start, "lanes": {}, "timers": {}, "flows": {"F7": OK, "F8": {"default": True}},
         "tasks": {"A1": PROPOSE, "A2": OPEN_CHOICE("운전원"), "A3": OPEN_CHOICE("설비보전팀장"), "R": report("알림", "{approved_role_name} 승인", "결과")}}
    world.deploy(make("Process_a", "내 제안", L, n, f, (), {"G2": "F8"}), m, "Process_a")
    if alert:
        return world.alert()
    inst = world.rt.start_definition("Process_a", "1", "req-1", {})
    world.tick()
    return Case(world, inst["proc_inst_id"], None, None)


@pytest.mark.parametrize("back", ["A1", "A2"], ids=["다시 제안", "운전원 승인으로"])
@pytest.mark.parametrize("kind", ["경보로 시작", "사람이 시작"])
def test_팀장이_반려해_되돌아오면_운전원이_어느_안이든_새로_고르고_팀장은_그_안을_승인한다(world, kind, back):
    c = proposals(world, kind, back)
    propose(world, c, "1", "2")
    say(world, c, "운전원 승인", approval_part.APPROVE, "1")
    assert c.view["approval_turn"]["only_option"] == "1"
    say(world, c, "팀장 승인", approval_part.REJECT, role="role:maint-mgr")
    if back == "A1":
        propose(world, c, "3", "2")
    turn, new = c.view["approval_turn"], "3" if back == "A1" else "2"
    assert (turn["nth"], turn["only_option"], turn["previous"]) == (1, None, []), "지난 바퀴의 승인은 앞 승인이 아니다"
    assert (turn["sent_back"]["step"], turn["sent_back"]["role"], turn["sent_back"]["reason"]) == ("팀장 승인", "role:maint-mgr", "까닭"), "되돌아온 사람은 누가 왜 돌려보냈는지 안다"
    say(world, c, "운전원 승인", approval_part.APPROVE, new)
    turn = c.view["approval_turn"]
    assert (turn["nth"], turn["only_option"], turn["sent_back"]) == (2, new, None)
    with pytest.raises(ValueError, match="앞에서 승인한 안은"):
        say(world, c, "팀장 승인", approval_part.APPROVE, "2" if new == "3" else "1", "role:maint-mgr")
    say(world, c, "팀장 승인", approval_part.APPROVE, new, "role:maint-mgr")
    world.settle()
    assert c.inst["status"] == "COMPLETED" and c.values["approved_option"]["slot"] == new


def order_and_ask_again(world):
    """승인 → 냉각 명령 → 정비 요청 → 효과 확인 → (미달) 다시 승인. 정비 요청을 이미 낸 판단의 승인으로 돌아온다."""
    n = [("startEvent", "S", "경보", 0, 0, MSG), ("task", "A1", "판단", 0, 1), ("userTask", "A2", "승인", 1, 2), ("exclusiveGateway", "G", "승인?", 1, 3), ("userTask", "A3", "팀장 승인", 1, 4),
         ("exclusiveGateway", "G2", "팀장도?", 1, 5), ("serviceTask", "C", "냉각 명령", 2, 6), ("serviceTask", "W", "정비 요청", 2, 7), ("serviceTask", "O", "효과 확인", 2, 8), ("exclusiveGateway", "H", "회복?", 2, 9),
         ("serviceTask", "R", "결과 보고", 2, 10), ("endEvent", "E", "끝", 2, 11), ("serviceTask", "X", "반려 보고", 0, 6), ("endEvent", "EX", "반려 끝", 0, 7)]
    f = [("F1", "S", "A1"), ("F2", "A1", "A2"), ("F3", "A2", "G"), ("F4", "G", "A3", "승인"), ("F5", "G", "X", "반려"), ("F6", "A3", "G2"), ("F7", "G2", "C", "승인"), ("F8", "G2", "X", "반려"), ("F9", "C", "W"),
         ("F10", "W", "O"), ("F11", "O", "H"), ("F12", "H", "R", "회복"), ("F13", "H", "A2", "미달"), ("F14", "R", "E"), ("F15", "X", "EX")]
    m = {"name": "다시 승인", "start": {"kind": "alert", "patterns": ["COOLER_DEGRADATION"]}, "lanes": {}, "timers": {},
         "flows": {"F4": OK, "F7": OK, "F5": {"default": True}, "F8": {"default": True}, "F12": {"op": "==", "value": True, "var": "recovered"}, "F13": {"default": True}},
         "tasks": {"A1": AGENT, "A2": APPROVE, "A3": dict(APPROVE, role="설비보전팀장"), "C": COMMAND, "W": ORDER, "O": OBSERVE, "R": report("정상", "회복했습니다"), "X": report("반려", "반려 사유: {approval_reason}")}}
    world.deploy(make("Process_3", "다시 승인", L, n, f, (), {"G": "F5", "G2": "F8", "H": "F13"}), m, "Process_3")
    c = world.alert()
    c.did = c.judge([fan(), dict(fan(), id="skill:fan-80", name="팬 80 %", sopId="SOP-COOL-02")])
    return c


def test_정비_요청을_낸_뒤_되돌아온_승인에서_다른_안을_골라도_둘째_정비_요청이_나간다(world):
    """2026-12-23 찾음: 업무 시스템은 한 판단의 같은 거래를 한 번만 받는다. 되돌아온 승인이 같은 판단 번호를 써서, 다른 안을 승인하면 둘째 정비 요청이 「멱등 충돌」로
    거절돼 멈췄고(대역이 이 규칙을 흉내 내지 않아 시험도 몰랐다), 낸 거래가 있는 판단은 두 번째 사람의 승인을 기다리는 상태로 돌아가지도 못했다."""
    c = order_and_ask_again(world)
    for step, role in (("승인", "role:operator"), ("팀장 승인", "role:maint-mgr")):
        c.approve(step, "skill:fan-max", role)
    world.ack()
    world.settle()
    again = c.values["decision_id"]
    assert again != c.did and main.book[again]["state"] == "PENDING_APPROVAL" and not main.book[again]["executions"], "거래를 낸 판단은 새 번호로 다시 묻는다"
    assert main.book[c.did]["chosen"] == "skill:fan-max" and len(main.book[c.did]["approvals"]) == 2 and len(main.book[c.did]["executions"]) == 1, "앞 판단은 승인 · 거래와 함께 그대로 남는다"
    turn = c.view["approval_turn"]
    assert (turn["nth"], turn["only_option"], turn["previous"], turn["sent_back"]) == (1, None, [], None)
    c.approve("승인", "skill:fan-80", "role:operator", "다른 안으로")
    assert c.view["approval_turn"]["only_option"] == "skill:fan-80"
    c.approve("팀장 승인", "skill:fan-80", "role:maint-mgr")
    world.ack()
    world.values["HYD-01"]["TS1"] = 50.0
    world.clear(c.alert)
    world.settle()
    closed(c, "recovered")
    assert [(t["decision"], t["option"]) for t in world.http.ledger] == [(c.did, "skill:fan-max"), (again, "skill:fan-80")]
    assert len(c.view["approvals"]) == 4 and c.report["outcome"] == "정상"


def test_되돌아온_승인을_다시_열다_끊겨_또_불려도_판단은_하나만_더_생긴다(world):
    c = order_and_ask_again(world)
    for step, role in (("승인", "role:operator"), ("팀장 승인", "role:maint-mgr")):
        c.approve(step, "skill:fan-max", role)
    world.ack()
    world.settle()
    before = set(main.book)
    assert world.rt.hooks.ask_again(c.did) == c.values["decision_id"] and set(main.book) == before


@pytest.mark.parametrize("back", ["A1", "A2"], ids=["다시 제안", "승인으로"])
def test_승인이_하나인_흐름도_써_보고_되돌아오면_새로_고른다(world, back):
    """제안 → 승인 → 써 본 결과(사람) → 다시."""
    n = [("startEvent", "S", "시작", 0, 0), ("task", "A1", "제안", 0, 1), ("userTask", "A2", "담당 승인", 1, 2), ("userTask", "A3", "써 본 결과", 1, 4),
         ("exclusiveGateway", "G2", "됐나?", 1, 5), ("serviceTask", "R", "결과 보고", 2, 6), ("endEvent", "E", "끝", 2, 7)]
    f = [("F1", "S", "A1"), ("F2", "A1", "A2"), ("F4", "A2", "A3"), ("F6", "A3", "G2"), ("F7", "G2", "R", "됐음"), ("F8", "G2", back, "다시"), ("F9", "R", "E")]
    m = {"name": "다시 제안", "start": {"kind": "human", "fields": []}, "lanes": {}, "timers": {}, "flows": {"F7": {"op": "==", "value": "됐음", "var": "worked"}, "F8": {"default": True}},
         "tasks": {"A1": PROPOSE, "A2": OPEN_CHOICE("운전원"), "R": report("알림", "{approved_role_name} 승인", "결과"),
                   "A3": {"part": "human", "role": "운전원", "fields": [{"key": "worked", "text": "됐나", "type": "select", "items": ["됐음", "다시"]}]}}}
    world.deploy(make("Process_h", "내 제안", L, n, f, (), {"G2": "F8"}), m, "Process_h")
    inst = world.rt.start_definition("Process_h", "1", "req-1", {})
    world.tick()
    c = Case(world, inst["proc_inst_id"], None, None)
    propose(world, c, "1", "2")
    say(world, c, "담당 승인", approval_part.APPROVE, "1")
    world.rt.submit_human(c.row("써 본 결과")["id"], {"worked": "다시"}, ME)
    world.tick()
    if back == "A1":
        propose(world, c, "3", "2")
    assert c.view["approval_turn"]["previous"] == []
    say(world, c, "담당 승인", approval_part.APPROVE, "2")
    assert c.values["approved_option"]["slot"] == "2"


def test_둘째_승인을_처리하지_못하면_그_승인자의_역할로_다시_처리한다(world):
    c = two_approvals(world)
    c.approve("구매 담당 승인", "skill:buy-oem", "role:purchasing")
    fail_delivery_once(world)
    c.approve("구매팀장 승인", "skill:buy-oem", "role:purchasing-mgr")
    step = next(s for s in c.view["attention"]["steps"] if s["kind"] == "approval_failed")
    assert step["actions"] == ["approval_retry", "approval_discard"] and step["reason"] == "업무 DB 연결이 끊겼습니다"
    wid = c.row("구매팀장 승인")["id"]
    with pytest.raises(PermissionError, match="구매팀장 이상의 역할"):
        world.rt.retry_approval(wid, ME, "role:purchasing")
    world.rt.retry_approval(wid, ME, "role:purchasing-mgr")
    world.settle()
    closed(c, "settled")


def test_두_번_승인한_처리_건을_판단부터_다시_수행하면_두_승인을_모두_물리고_새_판단을_받는다(world):
    from uuid import uuid4
    c = two_approvals(world)
    c.approve("구매 담당 승인", "skill:buy-oem", "role:purchasing")
    start = c.row("발주안 제안")
    fail_delivery_once(world)
    c.approve("구매팀장 승인", "skill:buy-oem", "role:purchasing-mgr")
    plan = world.rt.preview_rework(c.pid, start["id"])
    assert plan["execution_available"], plan["blockers"]
    world.rt.request_rework(c.pid, start["id"], str(uuid4()), plan["snapshot_token"], ME, "role:purchasing-mgr", "수량을 다시 본다")
    world.tick()
    assert {a["status"] for a in c.view["approvals"]} == {"DISCARDED"} and c.incident.state == "AWAITING_APPROVAL" and "approved_by" not in c.values
    c.judge([buy()])
    c.approve("구매 담당 승인", "skill:buy-oem", "role:purchasing")
    c.approve("구매팀장 승인", "skill:buy-oem", "role:purchasing-mgr")
    world.settle()
    closed(c, "settled")


def test_명령을_보내던_도중에_끊기면_다시_보내지_않고_모른다고_말한다(world, monkeypatch):
    def broken(*args):
        raise RuntimeError("fingerprint")
    world.deploy(*line("Process_1", "내 쿨러 흐름", "COOLER_DEGRADATION", AGENT, APPROVE, [("냉각 명령", COMMAND)]))
    c = world.alert()
    c.judge([fan()])
    monkeypatch.setattr(main.schemas, "approval_ledger_record", broken)
    c.approve("승인", "skill:fan-max", "role:operator")
    world.settle()
    assert c.inst["status"] == "COMPLETED" and not world.commands and c.incident.reason == "CMD_SEND_FAILED"
    assert c.report["outcome"] == "실행 확인 안 됨" and "설비에 닿았는지 알 수 없습니다" in c.report["summary"]


# ---------------------------------------------------------------- 병렬 · 반복 · 중간 보고
def test_효과_확인_앞에_둔_중간_보고는_사건을_닫지_않는다(world):
    c = cool(world, [("냉각 명령", COMMAND), ("명령 보고", report("정상", "명령을 냈습니다")), ("효과 확인", OBSERVE)], [fan()])
    world.ack()
    world.values["HYD-01"]["TS1"] = 50.0
    world.clear(c.alert)
    world.settle()
    closed(c, "recovered")


def test_기다렸다가_한_번_더_재는_흐름은_둘째_확인이_판정한다(world):
    wait = {"part": "svc:wait", "config": {"duration": "PT1H", "label": "한 시간 뒤"}}
    c = cool(world, [("냉각 명령", COMMAND), ("효과 확인", OBSERVE), ("한 시간 대기", wait), ("다시 확인", OBSERVE)], [fan()])
    world.ack()
    world.clear(c.alert)
    world.advance(46)
    assert c.incident.reason == "MITIGATION_FAILED"
    world.values["HYD-01"]["TS1"] = 50.0
    world.settle()
    closed(c, "recovered")
    assert c.report["outcome"] == "정상" and c.values["recovered"] is True


def test_사람이_닫은_처리_건의_승인_대기_판단은_승인이_끝나기_전에_끝났다고_적는다(world):
    c = two_approvals(world)
    c.approve("구매 담당 승인", "skill:buy-oem", "role:purchasing")
    world.repo.instances[c.pid].update(status="COMPLETED", end_event=engine.HUMAN_CLOSE_END_EVENT, end_date=iso(world.time))
    world.tick()
    assert main.book[c.did]["state"] == "CLOSED_UNAPPROVED" and c.incident.state == "ESCALATED"
    with pytest.raises(ValueError, match="승인이 끝나기 전에 처리 건이 끝났습니다"):
        decisions.approve(main.book[c.did], "skill:buy-oem", ME, "role:purchasing-mgr")


def test_맡을_에이전트가_지워진_판본은_배포할_때_막는다(world):
    xml, mapping, def_id = line("Process_1", "내 쿨러 흐름", "COOLER_DEGRADATION", AGENT, APPROVE, [("냉각 명령", COMMAND)])
    got = world.check(xml, mapping, def_id)
    world.rt.register_definition(got["definition"])
    world.repo.users = [u for u in world.repo.users if u["id"] != "agent:cooling"]
    with pytest.raises(ValueError, match="「판단」 단계를 맡을 AI 에이전트가 지워져 배포하지 않았습니다"):
        world.rt.deploy_definition(def_id, "1", ME, "시험")


def test_판정을_사건에_적은_뒤_단계_저장이_끊겨도_다시_판정해_이어진다(world):
    c = cool(world, [("냉각 명령", COMMAND), ("효과 확인", OBSERVE)], [fan()])
    real, state = world.rt.submit, {"left": 1}

    def submit(item, output, *args, **kwargs):
        if "recovered" in (output or {}) and state["left"]:
            state["left"] -= 1
            raise RuntimeError("connection lost")
        return real(item, output, *args, **kwargs)
    world.rt.submit = submit
    world.ack()
    world.values["HYD-01"]["TS1"] = 50.0
    world.clear(c.alert)
    world.settle()
    closed(c, "recovered")
    assert state["left"] == 0 and c.row("효과 확인")["retry"] == 1


def test_명령과_근본_조치_판단을_나란히_그려도_효과를_다_잰_다음에_둘째_승인을_받는다(world):
    """승인 → + → (냉각 명령 → 효과 확인 → 끝) · (근본 조치 판단 → 팀장 승인 → 정비 요청 등록 → 결과 보고 → 끝)."""
    n = [("startEvent", "S", "경보", 0, 0, MSG), ("task", "A1", "판단", 0, 1), ("userTask", "A2", "승인", 1, 2), ("exclusiveGateway", "G", "승인?", 1, 3), ("parallelGateway", "P", "함께", 2, 4),
         ("serviceTask", "C", "냉각 명령", 2, 5), ("serviceTask", "O", "효과 확인", 2, 6), ("task", "A4", "근본 조치 판단", 0, 5), ("userTask", "A5", "팀장 승인", 1, 6), ("exclusiveGateway", "H", "팀장?", 1, 7), ("serviceTask", "W", "정비 요청 등록", 2, 8),
         ("endEvent", "E3", "확인 끝", 2, 7), ("serviceTask", "R", "결과 보고", 2, 10), ("endEvent", "E", "끝", 2, 11), ("serviceTask", "X", "반려 보고", 1, 8), ("endEvent", "E2", "반려", 1, 9)]
    f = [("F1", "S", "A1"), ("F2", "A1", "A2"), ("F3", "A2", "G"), ("F4", "G", "P", "승인"), ("FX", "G", "X", "반려"), ("F5", "P", "C"), ("F6", "C", "O"), ("F7", "O", "E3"), ("F8", "P", "A4"), ("F9", "A4", "A5"), ("F10", "A5", "H"),
         ("F11", "H", "W", "승인"), ("F12", "H", "X", "반려"), ("F13", "W", "R"), ("F15", "R", "E"), ("FY", "X", "E2")]
    m = {"name": "함께", "start": {"kind": "alert", "patterns": ["COOLER_DEGRADATION"]}, "lanes": {}, "timers": {}, "flows": {"F4": OK, "F11": OK, "FX": {"default": True}, "F12": {"default": True}},
         "tasks": {"A1": AGENT, "A2": APPROVE, "C": COMMAND, "O": OBSERVE, "A4": AGENT, "A5": dict(APPROVE, role="설비보전팀장"), "W": ORDER,
                   "R": report("정비 요청 등록", "정비 요청 {work_order.ref} 등록"), "X": report("반려", "{approval_reason}")}}
    world.deploy(make("Process_7", "함께", L, n, f, (), {"G": "FX", "H": "F12"}), m, "Process_7")
    c = world.alert()
    c.judge([fan()])
    c.approve("승인", "skill:fan-max", "role:operator")
    assert c.incident.state == "AWAITING_ACK" and c.status("근본 조치 판단") == "IN_PROGRESS"
    world.ack()
    assert c.incident.state == "RE_OBSERVING", "재는 동안에는 앞 명령을 이력으로 옮기지 않는다"
    world.values["HYD-01"]["TS1"] = 50.0
    world.advance(46)
    world.settle()
    assert c.status("효과 확인") == "DONE" and c.incident.state == "AWAITING_APPROVAL" and c.incident.superseded[-1]["cmdId"]
    c.judge([wash()])
    c.approve("팀장 승인", "skill:fin-wash", "role:maint-mgr")
    world.settle()
    closed(c, "result_unchecked")


def test_화면에_보이는_단계_메모와_기록에_내부_번호가_없다(world):
    c = two_approvals(world)
    c.approve("구매 담당 승인", "skill:buy-oem", "role:purchasing")
    c.approve("구매팀장 승인", "skill:buy-oem", "role:purchasing-mgr")
    world.settle()
    said = [w.get("log") or "" for w in c.view["workitems"]] + [str(e["data"].get("friendly") or "") + e["data"].get("name", "") for e in c.view["events"]]
    assert not [x for x in said if re.search(r"user:|role:|skill:|sup:", x)], [x for x in said if re.search(r"user:|role:|skill:|sup:", x)]
