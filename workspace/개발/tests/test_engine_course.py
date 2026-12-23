"""기본 제공 흐름 셋(냉각 긴급 대응 · 정기 정비 · 예비품 구매)과 기준 흐름의 모든 갈래를 실제 엔진 코드로 끝까지 돌린다(DB · 설비 · AI 는 memory_world 대역)."""
import re

import pytest

from memory_world import World, buy, fan, iso, wash
from datetime import timedelta


@pytest.fixture
def world(monkeypatch):
    return World(monkeypatch)


def said(case):
    r = case.report
    return r["outcome"], r["level"], r["summary"]


def one_story(case, state, *, status="COMPLETED"):
    """끝난 처리 건의 네 자리(처리 건 · 사건 · 결과 보고 · 알림)가 같은 말을 하는가."""
    inc, r = case.incident, case.report
    assert case.inst["status"] == status
    assert inc.state == state, (inc.state, inc.reason, inc.history[-3:])
    assert r["incident_state"] == state
    ends = [n for n in case.notes if n["title"].startswith("[")]
    assert ends and all(n["title"] == f"[{r['outcome']}] {r['title']}" and n["description"] == r["summary"] for n in ends if "승인 지연" not in n["title"])
    assert not [n for n in case.notes if "끝났습니다" in n["title"] or "처리 완료" in n["title"]], "결과 보고가 있으면 끝 알림을 또 보내지 않는다"
    assert (r["level"] == "ok") == (state in ("CLOSED", "AWAITING_CLEAR"))
    text = r["title"] + r["summary"] + "".join(n["title"] + n["description"] for n in case.notes)
    assert not re.search(r"user:|role:|skill:|sup:|D-[0-9a-f]{8}|AL-[0-9a-f]{8}|\(없음\)", text), text


# ---------------------------------------------------------------- 냉각 긴급 대응
def cooling(world):
    world.deploy_course("c3_cooling")
    return world.alert()


def test_냉각_명령_뒤_회복하면_정비_요청을_남기고_정상으로_끝난다(world):
    c = cooling(world)
    c.judge([fan(), wash()])
    c.approve("운전원 승인", "skill:fan-max", "role:operator", "급합니다")
    assert c.incident.state == "AWAITING_ACK"
    world.ack()
    assert c.incident.state == "RE_OBSERVING" and c.incident.history[-1]["reobservation"]["tag"] == "TS1"
    assert c.row("냉각 명령")["output"] == {"command": {"cmdId": world.commands[-1]["cmdId"], "result": "DONE"}}
    world.values["HYD-01"]["TS1"] = 50.0
    world.clear(c.alert)
    world.settle()
    one_story(c, "CLOSED")
    assert said(c) == ("정상", "ok", "유온이 정상으로 돌아오고 경보가 풀렸습니다. 설비 명령은 고장 난 곳을 고치지 않으므로, 정비 요청 WO-0001(오일 쿨러 점검)도 등록했습니다")
    assert c.report["incident_note"] == c.incident.to_dict()["closeNote"] == "효과 확인에서 회복을 확인하고 끝냈습니다"
    assert c.incident.work_order["id"] == "WO-0001"
    assert [h["state"] for h in c.incident.history][-5:] == ["ACKED", "RE_OBSERVING", "RESOLVED", "WORK_ORDER_CREATED", "CLOSED"]


def test_냉각_명령_뒤_회복하지_않으면_미달로_책임자에게_넘긴다(world):
    c = cooling(world)
    c.judge([fan()])
    c.approve("운전원 승인", "skill:fan-max", "role:operator")
    world.ack()
    world.settle()
    one_story(c, "ESCALATED")
    assert c.incident.reason == "MITIGATION_FAILED" and said(c)[:2] == ("미달", "fail")
    assert c.report["summary"] == "설비 시간 15분을 지켜봤지만 설비가 정상으로 돌아오지 않았습니다" and not world.http.orders


@pytest.mark.parametrize("answer, outcome, words", [
    ("거절", "실행하지 않음", "설비가 명령을 거절했습니다(보호 정지 중)"), ("답 없음", "실행 확인 안 됨", "설비가 30초 안에 답하지 않아 명령이 실행됐는지 알 수 없습니다")])
def test_설비가_명령을_받지_않으면_기준_미달이_아니라_그_까닭을_말한다(world, answer, outcome, words):
    c = cooling(world)
    c.judge([fan()])
    c.approve("운전원 승인", "skill:fan-max", "role:operator")
    if answer == "거절":
        world.ack("REJECTED", "TRIPPED", "보호 정지 중")
    else:
        world.advance(31)
    world.settle()
    one_story(c, "ESCALATED")
    assert c.report["level"] == "fail" and words in c.report["summary"] and c.values["recovered"] is False
    got = c.row("냉각 명령")["output"]["command"]
    assert got["result"] == {"거절": "REJECTED", "답 없음": "NO_ANSWER"}[answer] and words in got["text"]
    assert c.report["outcome"] == "미달"          # 이 흐름은 효과 확인 뒤 스스로 미달 보고로 갔다 — 글은 실제 까닭이다


def test_정비만_하는_안은_승인한_정비_시간까지_기다렸다_정비하고_효과를_잰다(world):
    c = cooling(world)
    start = world.time + timedelta(hours=9)
    c.judge([wash({"id": "MW-NEXT", "starts_at": iso(start), "name": "이번 예정된 정비 시간"})])
    world.heals["HYD-01"] = {"TS1": 49.0}
    c.approve("운전원 승인", "skill:fin-wash", "role:operator")
    fix = c.row("정비 수행")
    assert fix["status"] == "SUBMITTED" and abs(fix["draft"]["wait"]["virtual_s"] - 9 * 3600) < 5 and not world.http.restored, "아직 정비하지 않았다"
    assert c.incident.state == "WORK_ORDER_CREATED", "등록은 정비를 한 것이 아니다 — 사건을 닫지 않는다"
    world.advance(fix["draft"]["wait"]["real_s"] + 1)
    assert world.http.restored and c.incident.state == "RE_OBSERVING"
    world.clear(c.alert)
    world.settle()
    one_story(c, "CLOSED")
    assert said(c)[:2] == ("정상", "ok") and "정비 요청 WO-0001" in c.report["summary"]
    assert world.http.orders["WO-0001"]["status"] == "완료" and c.incident.closing["kind"] == "recovered"
    note = next(n for n in c.notes if n["title"] == "HYD-01 정비 완료")
    assert "「쿨러 핀 세척」으로 쿨러 핀 오염도가 정상으로 돌아왔습니다" in note["description"]


def test_정비_뒤에도_회복하지_않으면_미달이다(world):
    c = cooling(world)
    c.judge([wash()])
    c.approve("운전원 승인", "skill:fin-wash", "role:operator")
    world.settle()
    one_story(c, "ESCALATED")
    assert said(c)[:2] == ("미달", "fail") and c.incident.reason == "MITIGATION_FAILED"


def test_실행할_것이_없는_안을_승인하면_실행하지_않았다고_말한다(world):
    c = cooling(world)
    c.judge([dict(fan(), id="skill:none", actions=[], kind="other")])
    c.approve("운전원 승인", "skill:none", "role:operator")
    world.settle()
    one_story(c, "ESCALATED")
    assert said(c)[:2] == ("실행하지 않음", "fail") and "실행한 것이 없습니다" in c.report["summary"] and not world.commands and not world.http.ledger


def test_반려하면_아무것도_내지_않고_반려로_끝난다(world):
    c = cooling(world)
    did = c.judge([fan()])
    c.reject("운전원 승인", "role:operator", "야간에 정비한다")
    world.settle()
    one_story(c, "REJECTED_BY_OPERATOR")
    assert said(c) == ("반려", "rejected", "반려 사유: 야간에 정비한다. 설비 명령을 내지 않았습니다")
    from procsvc import main
    d = main.book[did]
    assert d["state"] == "REJECTED" and d["rejected"]["role"] == "role:operator" and not world.commands


def test_승인이_늦으면_누구의_승인을_기다리는지_알리고_그_뒤에도_승인할_수_있다(world):
    c = cooling(world)
    c.judge([fan()])
    world.advance(601)
    note = c.notes[-1]
    assert (note["title"], note["description"]) == ("[승인 지연] HYD-01 긴급 대응", "운전원 승인을 10분째 기다리고 있습니다. 처리 건에서 승인하거나 반려하세요")
    assert c.incident.state == "AWAITING_APPROVAL"
    c.approve("운전원 승인", "skill:fan-max", "role:operator")
    assert c.incident.state == "AWAITING_ACK"


def test_승인_전에_경보가_풀리면_조치_전_해소로_끝난다(world):
    c = cooling(world)
    c.judge([fan()])
    world.clear(c.alert)
    world.settle()
    assert c.inst["status"] == "COMPLETED" and c.incident.state == "RESOLVED_WITHOUT_ACTION" and c.report["outcome"] == "조치 전 해소"
    assert c.report["summary"] == "승인하기 전에 경보가 풀렸습니다. 아무 조치도 하지 않고 처리 건을 끝냈습니다"


# ---------------------------------------------------------------- 정기 정비
POLICY = {"version": 1, "scope": "bundle", "stock_effect": "reserve", "interval_h": 2000, "tolerance_pct": 10, "model_assets": ["HYD-01", "HYD-02", "HYD-03"],
          "anchor": {"quote": "주기 2,000 h"}, "model_anchor": {"quote": "세 대"},
          "packages": [{"interval_h": 2000, "sop": "SOP-PM-21", "name": "2,000 h 정기 점검", "parts": [{"part_no": "P-PMP-SEAL", "qty": 1, "name": "씰 키트"}]}]}


def pm_option(world, assets=("HYD-02", "HYD-03")):
    window = {"id": "MW-NEXT", "starts_at": world.windows["MW-NEXT"], "name": "이번 예정된 정비 시간"}
    return {"id": "skill:pm-now", "sopId": "SOP-PM-21", "name": "두 대 함께 정비", "feasible": True, "approver": {"id": "role:maint-mgr", "name": "설비보전팀장", "level": 3},
            "actions": [{"kind": "transaction", "code": "WO_CREATE", "target": "sys:cmms", "value": "SOP-PM-21"}], "kind": "work_order", "window": window,
            "maintenancePlan": {"code": "WO_CREATE", "window": window, "policy": POLICY, "assets": [{"asset": a} for a in assets]}}


def test_정기_정비_공지에는_승인한_계획의_설비_전부와_시작_시각이_있고_등록한_값으로_끝을_본다(world):
    from hydcommon.timeutil import korea_text
    world.deploy_course("c3_pm")
    c = world.alert("PM_DUE", "HYD-02", {"night_window_id": "MW-NEXT", "requested_at": iso(world.time)})
    c.judge([pm_option(world)])
    c.approve("설비보전팀장 승인", "skill:pm-now", "role:maint-mgr")
    world.settle()
    one_story(c, "CLOSED")
    when = korea_text(world.windows["MW-NEXT"])
    mail = world.mails[-1]
    assert mail["subject"] == "[정비 안내] HYD-02 · HYD-03 정기 정비"
    assert mail["body"] == f"HYD-02 · HYD-03을 {when}부터 세우고 정비하도록 요청했습니다. 정비 요청 WO-0001-1 · WO-0001-2. 승인: 설비보전팀장(담당자)"
    assert c.report["title"] == "HYD-02 · HYD-03 정기 정비 결과"
    assert said(c) == ("정비 요청 등록", "ok", f"HYD-02 · HYD-03을 {when}부터 세우고 정비하도록 요청했습니다. 정비 요청(WO-0001-1 · WO-0001-2)을 등록하고 생산팀에 메일로 "
                                               "알렸습니다. 실제 정비는 이 처리 건에 들어 있지 않습니다"), "요청만 했는데 정비한 것처럼 말하지 않는다"
    assert c.incident.closing["kind"] == "settled" and "정기 점검 도래 표시 꺼짐" in c.report["incident_note"], "오지 않을 경보 해제를 기다리지 않는다"


def test_정기_정비를_반려하면_도래_표시가_그대로라고_말한다(world):
    world.deploy_course("c3_pm")
    c = world.alert("PM_DUE", "HYD-02", {"night_window_id": "MW-NEXT"})
    c.judge([pm_option(world)])
    world.advance(601)
    assert c.notes[-1]["description"].startswith("설비보전팀장 승인을 10분째")
    c.reject("설비보전팀장 승인", "role:maint-mgr", "생산이 급하다")
    world.settle()
    one_story(c, "REJECTED_BY_OPERATOR")
    assert "반려 사유: 생산이 급하다" in c.report["summary"] and not world.mails


# ---------------------------------------------------------------- 예비품 구매
def spare(world, supplier="sup:b-oem", amount=400):
    world.deploy_course("c3_spare")
    c = world.alert("SPARE_BELOW_MIN", "HYD-03", {"part_no": "P-PMP-SEAL", "need_qty": 20})
    c.judge([buy(supplier, amount)])
    return c


def test_예비품이_모두_들어오면_입고_완료로_끝난다(world):
    c = spare(world)
    c.approve("구매 담당 승인", "skill:buy-oem", "role:purchasing")
    mail = world.mails[-1]
    assert mail["body"] == "P-PMP-SEAL 20개를 발주합니다. 금액 400만 원, 공급사 B-OEM (순정), 발주 번호 PR-0001. 승인: 구매 담당(담당자)"
    world.settle()
    one_story(c, "CLOSED")
    assert said(c) == ("입고 완료", "ok", "펌프 축 씰 키트 20개가 모두 검수를 통과해 입고됐습니다. 가용 재고 24개, 재주문점 10개")
    assert c.incident.closing["kind"] == "settled" and "가용 재고 24개" in c.report["incident_note"]
    assert "role:purchasing-mgr" not in str(c.notes)


@pytest.mark.parametrize("floor, words", [(10, "가용 재고 20개가 재주문점 10개보다 많아 지금 다시 발주할 것은 없습니다"), (30, "가용 재고 20개가 재주문점 30개보다 적어 다시 발주해야 합니다")])
def test_일부만_들어오면_미달이고_지금_다시_발주할_일이_있는지_말한다(world, floor, words):
    world.http.stock["P-PMP-SEAL"]["reorder_point"] = floor
    c = spare(world, "sup:c-cheap", 160)
    c.approve("구매 담당 승인", "skill:buy-cheap", "role:purchasing")
    world.settle()
    one_story(c, "ESCALATED")
    assert said(c)[:2] == ("미달", "fail")
    assert "20개를 발주했지만 16개만 입고됐습니다. 4개는 검수에서 불합격해 반품했습니다" in c.report["summary"] and c.report["summary"].endswith(words)
    stock = next(x for x in c.report["values"] if x["name"] == "가용 재고")
    assert (stock["value"], stock["note"]) == (20, "현재고 20개 − 예약 0개")


def test_납기를_넘기면_지연으로_끝나고_발주는_열려_있다고_말한다(world):
    c = spare(world)
    c.approve("구매 담당 승인", "skill:buy-oem", "role:purchasing")
    world.http.purchases["PR-0001"]["delay_d"] = 30
    for _ in range(40):
        world.advance(5)
        if c.inst["status"] != "RUNNING":
            break
    one_story(c, "ESCALATED")
    assert said(c)[:2] == ("지연", "fail") and "에 발주한 펌프 축 씰 키트 20개가 6일이 지나도록 입고되지 않았습니다. 이 발주(PR-0001)는 그대로 열려 있고" in c.report["summary"], c.report["summary"]


def test_구매를_반려하면_발주하지_않는다(world):
    c = spare(world)
    c.reject("구매 담당 승인", "role:purchasing", "예산이 없다")
    world.settle()
    one_story(c, "REJECTED_BY_OPERATOR")
    assert "반려 사유: 예산이 없다" in c.report["summary"] and not world.http.ledger


# ---------------------------------------------------------------- 기준 흐름
def reference(world):
    c = world.alert("PUMP_LEAKAGE")
    for name, output in (("원인 진단", {"cause": "cause:x", "failure_mode": "fm:x", "guide_card": {}}), ("조치 후보 조회", {"candidates": ["skill:fan-max"]}),
                         ("규정 검토", {"compliance": {"ok": True}})):
        wi = c.row(name)
        world.repo.update_workitem({"id": wi["id"], "status": "SUBMITTED", "output": output, "consumer": None, "draft_status": "COMPLETED"})
        world.tick()
    return c


def test_기준_흐름은_결과_보고가_없어도_회복한_사건을_회복으로_닫는다(world):
    world.values["HYD-01"].update(PS1=170.0)
    c = reference(world)
    c.judge([fan()], "조치 후보 정리")
    c.approve("조치 선택 · 승인", "skill:fan-max", "role:operator")
    world.ack()
    world.clear(c.alert)
    world.settle()
    assert c.inst["status"] == "COMPLETED" and c.incident.state == "CLOSED" and c.incident.closing["kind"] == "recovered"
    assert [n["title"] for n in c.notes][-1].endswith("처리 건이 끝났습니다")


def test_기준_흐름의_승인_시한이_지나면_책임자가_확인하고_끝난다(world):
    c = reference(world)
    c.judge([fan()], "조치 후보 정리")
    world.advance(601)
    wi = c.row("책임자 확인")
    assert wi["status"] == "IN_PROGRESS"
    world.rt.submit_human(wi["id"], {"note": "현장에서 확인했습니다"}, "user:me")
    world.settle()
    assert c.inst["status"] == "COMPLETED" and c.incident.state == "ESCALATED" and c.incident.reason.startswith("PROCESS_ENDED")
    assert "조치를 끝내지 못하고 처리 건이 끝났습니다" in c.incident.to_dict()["closeNote"]
    from procsvc import main
    assert main.book[c.values["decision_id"]]["state"] == "CLOSED_UNAPPROVED"


def test_기준_흐름의_정비만_있는_안은_정비_뒤_미달이면_보고한_다음_책임자에게_간다(world):
    world.values["HYD-01"]["PS1"] = 150.0
    c = reference(world)
    c.judge([dict(wash(), name="핀 세척")], "조치 후보 정리")
    c.approve("조치 선택 · 승인", "skill:fin-wash", "role:operator")
    world.settle()
    assert c.status("결과 보고: 정비 뒤 미달") == "DONE" and c.status("책임자 확인") == "IN_PROGRESS" and c.report["outcome"] == "미달"
    assert "정비를 마쳤지만(정비 요청 WO-0001)" in c.report["summary"]
