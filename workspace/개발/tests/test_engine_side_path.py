"""점선 시계(끊지 않는 경계 타이머)의 길은 알리기만 한다 — 처리 건이 어디서 끝났고 무슨 결과이며 사건이 어떻게 됐는지는 본 흐름이 정한다. 실제 엔진 코드로 돌린다(DB · 설비 · AI 는 memory_world 대역).
2026-12-27 가이드대로 해 본 9-7: PC 가 바빠 지연 알림이 승인 · 냉각 명령 · 결과 보고보다 늦게 끝나자, 다 끝난 건이 「승인 지연 — 처리 건에서 승인하거나 반려하세요」로 남았다. 그래서 같은 이야기를
알림이 끝나는 때만 바꿔 여러 번 돌리고, 사람이 읽는 자리가 모두 같은지 본다."""
from datetime import datetime, timezone

import pytest

from memory_world import COURSE, ME, Case, World, buy, fan, iso, wash
from procsvc import effect_parts, engine
from student_drawing import COOL1, COOL2, OK, L, MSG, S6, S9, make, report
from test_engine_course import pm_option

CO = COURSE["c3_cooling"][2]["tasks"]
JUDGE, APPROVE, COMMAND, OBSERVE, ORDER = CO["T_agent"], CO["T_approve"], CO["T_cmd"], CO["T_reobs"], CO["T_wo"]
LATE = "승인 지연 알림"


def story(c):
    """사람이 읽는 자리마다 무엇이라고 하는가: 처리 건의 끝 · 결과 칸 · 사건 · 안 읽은 알림 · 진행 상황의 보고 줄."""
    inst, final = c.inst, effect_parts.final_report(c.values) or {}
    said = lambda r: {k: r.get(k) for k in ("outcome", "level", "title", "summary", "values", "refs", "price", "incident_closed", "incident_state", "incident_note", "cause", "notes", "notice", "notified")}
    rows = [w for w in c.w.repo.list_workitems(proc_inst_id=c.pid, limit=None) if (w.get("output") or {}).get("result_report")]
    inc = c.incident if c.values.get("incident") else None
    return {"상태": inst["status"], "끝": engine.end_label(c.w.rt.definition_for(inst), inst), "결과": said(final),
            "사건": inc and (inc.state, inc.reason, (inc.closing or {}).get("kind")), "안 읽은 알림": sorted(n["title"] for n in c.notes if not n.get("is_read")),
            "보고 줄": {w["activity_name"]: said(w["output"]["result_report"]) for w in rows}}


def play(monkeypatch, begin, steps, name=LATE, wait=601):
    """begin(world) 로 사람을 기다리는 데까지 간 뒤 시계를 울리고, steps 를 차례로 한다. 알림이 끝나는 때를 「사람이 처리하기 전(보통)」부터 「맨 마지막」까지 하나씩 옮겨 가며 다시 돌린다.
    돌려줌 = 때마다의 (처리 건, 이야기)."""
    out, start = [], datetime.now(timezone.utc)
    for when in range(len(steps) + 1):
        world = World(monkeypatch, start=start)
        c = begin(world)
        world.waiting_turn.add(name)
        world.advance(wait)
        assert c.status(name) == "SUBMITTED", "시계는 울렸고 알림은 아직 제 차례를 기다린다"
        for n, step in enumerate(steps):
            if n == when:
                world.waiting_turn.clear()
                world.tick()
            assert (c.status(name) == "DONE") == (n >= when)
            step(world, c)
        world.waiting_turn.clear()
        world.settle()
        assert c.status(name) == "DONE"
        out.append((c, story(c)))
    return out


def same(told, end, outcome):
    """알림이 언제 끝났든 같은 이야기이고, 그 이야기가 맞는 이야기인가."""
    first = told[0][1]
    assert (first["상태"], first["끝"], first["결과"]["outcome"]) == ("COMPLETED", end, outcome), first
    for n, (_, other) in enumerate(told[1:], 1):
        assert other == first, f"알림이 {n}번째 일보다 늦게 끝나자 이야기가 달라졌다"
    return first


# ---------------------------------------------------------------- 수업에서 그리고 돌리는 그림들
def drawn(xml, mapping, option):
    def begin(world):
        world.deploy(xml, dict(mapping, name="내 쿨러 경보"), "Process_1")
        c = world.alert()
        c.judge([option])
        return c
    return begin


def course(key, options, *alert):
    def begin(world):
        world.deploy_course(key)
        c = world.alert(*[a(world) if callable(a) else a for a in alert])
        c.judge([o(world) if callable(o) else o for o in options])
        return c
    return begin


def approved(name, option, role):
    return lambda world, c: c.approve(name, option, role)


def cooled(ts1, clear=True):
    def step(world, c):
        world.values["HYD-01"]["TS1"] = ts1
        if clear:
            world.clear(c.alert)
        world.settle()
    return step


OPERATOR, ACK = approved("운전원 승인", "skill:fan-max", "role:operator"), lambda world, c: world.ack()
FLOWS = {
    "9회차 첫 그림": (drawn(COOL1, S6, fan()), [OPERATOR, ACK], "처리 완료", "정상"),
    "9회차 첫 그림에서 반려": (drawn(COOL1, S6, fan()), [lambda world, c: c.reject("운전원 승인", "role:operator", "야간에 한다")], "반려 종결", "반려"),
    "9회차 고친 그림, 식었다": (drawn(COOL2, S9, fan()), [OPERATOR, ACK, cooled(50.0)], "처리 완료", "정상"),
    "9회차 고친 그림, 식지 않았다": (drawn(COOL2, S9, fan()), [OPERATOR, ACK, cooled(63.0, clear=False)], "회복 안 됨", "미달"),
    "냉각 긴급 대응": (course("c3_cooling", [fan(), wash()]), [OPERATOR, ACK, cooled(50.0)], "처리 완료", "정상"),
    "정기 정비": (course("c3_pm", [pm_option], "PM_DUE", "HYD-02", lambda w: {"night_window_id": "MW-NEXT", "requested_at": iso(w.time)}),
              [approved("설비보전팀장 승인", "skill:pm-now", "role:maint-mgr")], "처리 완료", "정비 요청 등록"),
    "예비품 구매": (course("c3_spare", [buy(amount=140)], "SPARE_BELOW_MIN", "HYD-03", {"part_no": "P-PMP-SEAL", "need_qty": 7}),
               [approved("구매 담당 승인", "skill:buy-oem", "role:purchasing"), lambda world, c: world.settle()], "처리 완료", "입고 완료"),
}


@pytest.mark.parametrize("flow", FLOWS)
def test_지연_알림이_언제_끝나든_처리_건의_끝과_결과와_사건은_같다(monkeypatch, flow):
    begin, steps, end, outcome = FLOWS[flow]
    first = same(play(monkeypatch, begin, steps), end, outcome)
    late = first["보고 줄"][LATE]
    assert (late["outcome"], late["level"], late["notice"], late["values"]) == ("승인 지연", "info", True, []) and "기다리고 있습니다" in late["summary"], late
    assert not any("승인 지연" in title or "끝났습니다" in title for title in first["안 읽은 알림"]), "끝난 승인을 하라는 말도, 결과를 이미 알린 건이 끝났다는 말도 안 읽음으로 남지 않는다"


# ---------------------------------------------------------------- 학생이 그릴 수 있는 다른 모양
def person(*items, key="said"):
    return {"part": "human", "role": "운전원", "fields": [{"key": key, "text": "고르기", "type": "select", "items": list(items)}]}


def cooler(tail, late=report("승인 지연", "운전원 승인을 10분째 기다리고 있습니다", "운전원 승인"), more=([], [], {}), end="처리 완료", option=None, beside=None, clocks=(), checker=None, again=False):
    """경보 → 진단 → 운전원 승인(점선 시계 10분 → 알림 → 알림 보냄) → 승인? → tail … → end / 반려 보고 → 반려. more = 더 그린 상자 · 화살표 · 단계 설정.
    beside = (이름, 단계 설정): 승인 뒤를 + 로 갈라 나란히 도는 단계 하나(→ 그 이름 끝). again = 그 단계에서 「다시」를 고르면 되돌아간다(보고 설정을 주면 그 보고를 내고). clocks = 더 붙인 시계 (id, 붙은 단계, 시간, 점선인가). checker = 알림 뒤에 확인하는 사람 단계의 이름(H)."""
    n = [("startEvent", "S", "경보", 0, 0, MSG), ("task", "A1", "원인 진단", 0, 1), ("userTask", "A2", "운전원 승인", 1, 2), ("exclusiveGateway", "G", "승인?", 1, 3), ("serviceTask", "N", LATE, 2, 2),
         ("endEvent", "E3", "알림 보냄", 2, 3), ("serviceTask", "X", "반려 보고", 0, 5), ("endEvent", "E2", "반려 종결", 0, 6),
         *[("serviceTask", f"M{i}", nm, 2, 4 + i) for i, (nm, _) in enumerate(tail)], *([("endEvent", "E", end, 2, 4 + len(tail))] if end else []), *more[0]]
    first = "P" if beside else "G"
    chain = [first] + [f"M{i}" for i in range(len(tail))] + (["E"] if end else [])
    f = [("F1", "S", "A1"), ("F2", "A1", "A2"), ("F3", "A2", "G"), ("FX", "G", "X", "반려"), ("FY", "X", "E2"), ("FT", "T", "N"), *([("FN", "N", "H"), ("FH", "H", "E3")] if checker else [("FN", "N", "E3")]), *[(f"C{i}", a, b) for i, (a, b) in enumerate(zip(chain, chain[1:]))], *more[1]]
    if checker:
        n += [("userTask", "H", checker, 1, 8)]
    if beside:
        n += [("parallelGateway", "P", "", 1, 4), ("userTask" if beside[1]["part"] == "human" else "serviceTask", "K", beside[0], 1, 6), ("endEvent", "E5", beside[0] + " 끝", 1, 8)]
        f += [("P0", "G", "P", "승인"), ("P1", "P", "K"), *([("P2", "K", "GK"), *([("P3", "GK", "KB", "다시"), ("P5", "KB", "K")] if isinstance(again, dict) else [("P3", "GK", "K", "다시")]), ("P4", "GK", "E5")] if again else [("P2", "K", "E5")])]
    if again:
        n += [("exclusiveGateway", "GK", "됐나?", 1, 7), *([("serviceTask", "KB", "되돌림 보고", 2, 9)] if isinstance(again, dict) else [])]
    m = {"name": "내 쿨러 경보", "start": {"kind": "alert", "patterns": ["COOLER_DEGRADATION"]}, "lanes": {}, "timers": {"T": "PT10M", **{c[0]: c[2] for c in clocks}}, "flows": {("P0" if beside else "C0"): OK, "FX": {"default": True}, **({"P3": {"op": "==", "value": "다시", "var": "said"}, "P4": {"default": True}} if again else {})},
         "tasks": {"A1": JUDGE, "A2": APPROVE, "N": late, "X": report("반려", "{approval_reason}"), **{f"M{i}": x for i, (_, x) in enumerate(tail)}, **({"K": beside[1]} if beside else {}), **({"H": person("봤음")} if checker else {}), **({"KB": again} if isinstance(again, dict) else {}), **more[2]}}
    xml = make("Process_1", "내 쿨러 경보", L, n, f, (("T", "A2", "10분"), *[(c[0], c[1], "시계") for c in clocks]), {"G": "FX", **({"GK": "P4"} if again else {})})
    for i, _, _, dashed in clocks:
        if not dashed:
            xml = xml.replace(f'<bpmn:boundaryEvent id="{i}" name="시계" cancelActivity="false"', f'<bpmn:boundaryEvent id="{i}" name="시계"')
    return drawn(xml, m, option or fan())


def test_결과_보고가_없는_그림도_본_흐름의_끝_이름으로_끝난다(monkeypatch):
    first = same(play(monkeypatch, cooler([("냉각 명령", COMMAND)], end="운전원에게 넘김"), [OPERATOR, ACK]), "운전원에게 넘김", None)
    assert first["안 읽은 알림"] == ["내 쿨러 경보 HYD-01 처리 건이 끝났습니다"]


def test_본_흐름의_마지막_보고가_알림이면_그것이_결과다(monkeypatch):
    """지연 알림이 아직 안 끝난 것을 「일이 이어진다」로 보면, 본 흐름의 마지막 보고까지 도중에 나간 알림이 되어 결과 칸이 비었다."""
    same(play(monkeypatch, cooler([("냉각 명령", COMMAND), ("담당자에게 알림", report("알림", "팬을 돌렸습니다"))]), [OPERATOR, ACK]), "처리 완료", "알림")


def test_점선_시계의_보고는_결과를_지연으로_골라도_승인을_계속_기다린다(monkeypatch):
    """전에는 점선인데도 10분에 사건이 닫혀 기다리던 승인이 취소됐다 — 흐름 화면은 「계속 기다리면서 알리기만 하려면 점선으로 바꾸세요」라고 안내한다."""
    begin = cooler([("냉각 명령", COMMAND), ("결과 보고", report("정상", "팬을 돌렸습니다"))], late=report("지연", "운전원 승인을 10분째 기다리고 있습니다", "운전원 승인"))
    told = play(monkeypatch, begin, [OPERATOR, ACK])
    late = same(told, "처리 완료", "정상")["보고 줄"][LATE]
    assert (late["outcome"], late["level"], late["notice"]) == ("지연", "info", True)
    world = World(monkeypatch)
    c = begin(world)
    world.advance(601)
    assert (c.status(LATE), c.status("운전원 승인"), c.incident.state, c.inst["status"]) == ("DONE", "IN_PROGRESS", "AWAITING_APPROVAL", "RUNNING")


@pytest.mark.parametrize("last", ["생산팀에 알림", "결과 보고"])
def test_나란히_가는_길의_알림이_결과_보고보다_늦어도_결과는_결과_보고다(monkeypatch, last):
    """점선 시계가 아니어도 같다: 승인 뒤 + 로 갈라 한쪽은 팬을 돌리고 보고하고 한쪽은 생산팀에 알리는 그림에서, 알림이 나중이면 결과가 「알림」이 됐다."""
    world = World(monkeypatch)
    c = cooler([("냉각 명령", COMMAND), ("결과 보고", report("정상", "팬을 돌렸습니다"))], beside=("생산팀에 알림", report("알림", "팬 소리가 커집니다")))(world)
    world.waiting_turn.add(last)
    OPERATOR(world, c)
    world.ack()
    world.waiting_turn.clear()
    world.settle()
    assert (c.inst["status"], story(c)["결과"]["outcome"], story(c)["보고 줄"]["생산팀에 알림"]["notice"]) == ("COMPLETED", "정상", True)


@pytest.mark.parametrize("person_first", [True, False], ids=["사람이 먼저", "사람이 나중"])
def test_결과를_보고한_뒤에_이어서_알려도_결과는_결과_보고다(monkeypatch, person_first):
    """냉각 명령 → 「정상」 보고 → 생산팀 알림. 결과가 「알림」이 되거나, 옆에서 하던 사람 일이 언제 끝났는지에 따라 갈렸다."""
    world = World(monkeypatch)
    c = cooler([("냉각 명령", COMMAND), ("결과 보고", report("정상", "팬을 돌렸습니다")), ("생산팀에 알림", report("알림", "팬 소리가 커집니다"))], beside=("현장 확인", person("봤음")))(world)
    OPERATOR(world, c)
    look = lambda: (world.rt.submit_human(c.row("현장 확인")["id"], {"said": "봤음"}, ME), world.tick())
    for step in ([look, world.ack] if person_first else [world.ack, look]):
        step()
    world.settle()
    assert (c.inst["status"], story(c)["결과"]["outcome"]) == ("COMPLETED", "정상")


def permit(world, last=None, got=None, start=None):
    """사람이 시작하는 작업 허가: 요청 적기 → got → 안전 담당 검토 → (모자람) 「반려」 보고 → 다시 적기 / (허가) last → 허가함. 한 번 돌려보내고 두 번째에 허가한다.
    got = 요청을 적을 때마다 내는 보고, last = 허가한 뒤의 보고(둘 다 없으면 그리지 않는다). start = 「작성」 · 「검토」: 어느 쪽부터 할지 고르고 시작하는 그림."""
    n = [("startEvent", "S", "시작", 1, 0), *([("exclusiveGateway", "G0", "어디부터?", 1, 1)] if start else []), ("userTask", "W", "작업 요청 적기", 1, 2), ("userTask", "V", "안전 담당 검토", 1, 4), ("exclusiveGateway", "G", "허가?", 1, 5), ("serviceTask", "B", "돌려보냄", 2, 4),
         ("endEvent", "E", "허가함", 2, 7), *([("serviceTask", "R", "허가 알림", 2, 6)] if last else []), *([("serviceTask", "P", "접수 보고", 2, 3)] if got else [])]
    f = [*([("F0", "S", "G0"), ("F1", "G0", "W", "작성"), ("F8", "G0", "V", "검토")] if start else [("F0", "S", "W")]), *([("F2", "W", "P"), ("F9", "P", "V")] if got else [("F2", "W", "V")]), ("F3", "V", "G"), ("F5", "G", "B", "아니요"), ("F6", "B", "W"),
         *([("F4", "G", "R", "허가"), ("F7", "R", "E")] if last else [("F4", "G", "E", "허가")])]
    m = {"name": "작업 허가", "start": {"kind": "human", "fields": [{"key": "where", "text": "어디부터", "type": "select", "items": ["작성", "검토"]}] if start else []}, "lanes": {}, "timers": {},
         "flows": {**({"F8": {"op": "==", "value": "검토", "var": "where"}, "F1": {"default": True}} if start else {}), "F4": {"op": "==", "value": "허가", "var": "ok"}, "F5": {"default": True}},
         "tasks": {"W": person("용접", key="work"), "V": person("허가", "모자람", key="ok"), "B": report("반려", "내용이 모자라 돌려보냅니다", "작업 허가"), **({"R": last} if last else {}), **({"P": got} if got else {})}}
    world.deploy(make("Process_p", "작업 허가", L, n, f, (), {"G": "F5", **({"G0": "F1"} if start else {})}), m, "Process_p")
    c = Case(world, world.rt.start_definition("Process_p", "1", "req-1", {"where": start} if start else {})["proc_inst_id"], None, None)
    world.tick()
    wrote, asked = ("작업 요청 적기", "work", "용접"), lambda x: ("안전 담당 검토", "ok", x)
    for step, key, value in ([] if start == "검토" else [wrote]) + [asked("모자람"), wrote, asked("허가")]:
        world.rt.submit_human(c.row(step)["id"], {key: value}, ME)
        world.settle()
    assert len(c.rows("돌려보냄")) == 1 and (c.inst["status"], story(c)["끝"]) == ("COMPLETED", "허가함")
    return story(c)["결과"]


ALLOWED = report("알림", "작업을 허가했습니다", "작업 허가")


@pytest.mark.parametrize("start", [None, "작성", "검토"])
def test_되돌아온_그림에서_앞_바퀴에_낸_반려는_허가로_끝난_건의_결과가_아니다(monkeypatch, start):
    """어느 쪽부터 할지 고르는 그림(고리에 들어가는 곳이 둘)에서도 같다."""
    told = permit(World(monkeypatch), ALLOWED, start=start)
    assert (told["outcome"], told["summary"]) == ("알림", "작업을 허가했습니다")


@pytest.mark.parametrize("start", [None, "작성", "검토"])
def test_허가한_뒤_보고_없이_끝나는_그림에도_앞_바퀴의_반려가_남지_않는다(monkeypatch, start):
    assert permit(World(monkeypatch), start=start)["outcome"] is None


@pytest.mark.parametrize("last", [None, ALLOWED], ids=["보고 없이 끝", "알리고 끝"])
def test_되돌아온_바퀴에서_새로_낸_결과는_지우지_않는다(monkeypatch, last):
    """둘째 바퀴에 낸 보고 뒤의 단계는 앞 바퀴에 이미 끝난 단계지만, 거기로 가는 것은 앞으로 가는 것이다."""
    told = permit(World(monkeypatch), last, got=report("정상", "요청을 접수했습니다", "작업 허가"))
    assert (told["outcome"], told["summary"]) == ("정상", "요청을 접수했습니다")


@pytest.mark.parametrize("back", [None, report("미달", "아직 뜨겁습니다")], ids=["그냥 되돌아감", "미달을 보고하고 되돌아감"])
def test_나란한_길에서_되돌아가도_다른_길이_낸_결과는_그대로다(monkeypatch, back):
    """되돌아가는 길에서 낸 「미달」이 앞서 난 「정상」을 덮었어도, 되돌아오면 그 바퀴의 것만 없던 일이 된다."""
    world = World(monkeypatch)
    c = cooler([("냉각 명령", COMMAND), ("결과 보고", report("정상", "팬을 돌렸습니다"))], beside=("현장 확인", person("봤음", "다시")), again=back or True)(world)
    OPERATOR(world, c)
    world.ack()
    assert c.report["outcome"] == "정상"
    for said in ("다시", "봤음"):
        world.rt.submit_human(c.row("현장 확인")["id"], {"said": said}, ME)
        world.settle()
    assert len(c.rows("현장 확인")) == 2 and (c.inst["status"], story(c)["결과"]["outcome"]) == ("COMPLETED", "정상")


# ---------------------------------------------------------------- 점선 시계의 길이 알리기만 하는 것이 아닌 그림 · 시계가 여럿인 그림
def test_점선_알림과_실선_시한이_함께_있으면_시한이_낸_결과로_끝난다(monkeypatch):
    """10분에 알리고 30분에 끊는 그림. 끊긴 승인의 「지연」 보고가 사건을 닫은 뒤 알림이 남아 있어도 「조치 전 …」으로 다시 닫지 않는다."""
    begin = cooler([("냉각 명령", COMMAND)], clocks=[("U", "A2", "PT30M", False)],
                   more=([("serviceTask", "Z", "기한 지남 보고", 2, 1), ("endEvent", "E6", "지연 종결", 2, 0)], [("U1", "U", "Z"), ("U2", "Z", "E6")], {"Z": report("지연", "승인이 없어 끝냅니다")}))
    first = same(play(monkeypatch, begin, [lambda world, c: world.advance(1200)]), "지연 종결", "지연")
    assert first["사건"][0] == "ESCALATED"


def test_곁가지에_사람_단계가_남은_채_반려한_건은_그_사람이_마치면_반려로_끝난다(monkeypatch):
    """늦으면 생산관리자에게 알리고 확인까지 받는 그림. 전에는 확인을 기다리던 단계를 취소하며 「조치 전 반려」로 끝났다."""
    world = World(monkeypatch)
    c = cooler([("냉각 명령", COMMAND)], checker="생산관리자 확인")(world)
    world.advance(601)
    c.reject("운전원 승인", "role:operator", "야간에 한다")
    world.settle()
    assert (c.inst["status"], c.report["outcome"], c.status("생산관리자 확인")) == ("RUNNING", "반려", "IN_PROGRESS")
    world.rt.submit_human(c.row("생산관리자 확인")["id"], {"said": "봤음"}, ME)
    world.settle()
    assert (story(c)["끝"], story(c)["결과"]["outcome"], story(c)["사건"][0]) == ("반려 종결", "반려", "REJECTED_BY_OPERATOR")


def stand_in(world, option=None, last=report("정상", "팬을 돌렸습니다")):
    """10분 안에 운전원 승인이 없으면 설비보전팀장이 대신 승인하는 그림 — 시계는 실선이어야 하는데 점선으로 그렸다. last = 운전원 쪽의 마지막 보고."""
    n = [("startEvent", "S", "경보", 0, 0, MSG), ("task", "A1", "원인 진단", 0, 1), ("userTask", "A2", "운전원 승인", 1, 2), ("exclusiveGateway", "G", "승인?", 1, 3), ("serviceTask", "C", "냉각 명령", 2, 4), ("serviceTask", "R", "결과 보고", 2, 5),
         ("endEvent", "E", "처리 완료", 2, 6), ("serviceTask", "X", "반려 보고", 0, 5), ("endEvent", "E2", "반려 종결", 0, 6), ("userTask", "B2", "팀장 대신 승인", 1, 7), ("exclusiveGateway", "G2", "팀장은?", 1, 8), ("serviceTask", "C2", "팀장이 승인한 명령", 2, 9),
         ("serviceTask", "R2", "팀장 결과 보고", 2, 10), ("endEvent", "E3", "팀장이 처리함", 2, 11), ("serviceTask", "X2", "팀장 반려 보고", 0, 9), ("endEvent", "E4", "팀장 반려", 0, 10)]
    f = [("F1", "S", "A1"), ("F2", "A1", "A2"), ("F3", "A2", "G"), ("F4", "G", "C", "승인"), ("F5", "G", "X", "반려"), ("F6", "C", "R"), ("F7", "R", "E"), ("F8", "X", "E2"), ("F9", "T", "B2"), ("FA", "B2", "G2"), ("FB", "G2", "C2", "승인"),
         ("FC", "G2", "X2", "반려"), ("FD", "C2", "R2"), ("FE", "R2", "E3"), ("FG", "X2", "E4")]
    boss = dict(APPROVE, role="설비보전팀장")
    m = {"name": "대신 승인", "start": {"kind": "alert", "patterns": ["COOLER_DEGRADATION"]}, "lanes": {}, "timers": {"T": "PT10M"}, "flows": {"F4": OK, "F5": {"default": True}, "FB": OK, "FC": {"default": True}},
         "tasks": {"A1": JUDGE, "A2": APPROVE, "C": COMMAND, "R": last, "X": report("반려", "{approval_reason}"), "B2": boss, "C2": COMMAND, "R2": report("정상", "팬을 돌렸습니다"), "X2": report("반려", "{approval_reason}")}}
    xml = make("Process_t", "대신 승인", L, n, f, (("T", "A2", "10분"),), {"G": "F5", "G2": "FC"})
    said = [(x["where"]["id"], x["reason"]) for x in world.check(xml, m, "Process_t")["notices"] if "점선" in x["reason"]]
    world.deploy(xml, m, "Process_t")
    c = world.alert()
    c.judge([option or fan()])
    world.advance(601)
    return c, said


def test_점선_시계의_길에서_승인하고_실행하면_그_길의_보고는_알림이_아니라_결과다(monkeypatch):
    """그 길도 그 일을 하는 길이다 — 알리기만 하는 길로 치면, 팀장이 승인해 팬까지 돈 건의 사건이 열린 채 남고 팀장이 반려한 건은 아무도 끝낼 수 없이 갇혔다."""
    world = World(monkeypatch)
    c, said = stand_in(world)
    assert said == [("B2", "점선 시계가 울려도 「운전원 승인」은 계속 열려 있습니다. 한쪽이 승인해 실행한 뒤에도 다른 쪽이 남아, 거기서 반려하면 결과가 「반려」가 됩니다. 늦으면 이 사람이 대신하게 하려면 그림에서 시계를 실선으로 바꾸세요")]
    c.reject("팀장 대신 승인", "role:maint-mgr", "야간에 한다")
    world.settle()
    assert (c.inst["status"], c.report["outcome"], c.incident.state) == ("COMPLETED", "조치 전 반려", "REJECTED_BY_OPERATOR")
    world = World(monkeypatch)
    c, _ = stand_in(world)
    c.approve("팀장 대신 승인", "skill:fan-max", "role:maint-mgr")
    world.ack()
    world.settle()
    assert (c.report["outcome"], c.report.get("notice"), c.incident.state, c.incident.closing["kind"]) == ("정상", None, "CLOSED", "effect_unchecked")
    # 운전원이 승인한 명령이 설비에 가 있는 사이 팀장이 반려했다: 명령은 실행됐다 — 결과가 「반려」로 남지 않는다
    world = World(monkeypatch)
    c, _ = stand_in(world, last=report("알림", "팬을 돌렸습니다"))
    OPERATOR(world, c)
    c.reject("팀장 대신 승인", "role:maint-mgr", "안 한다")
    world.ack()
    world.settle()
    assert (c.inst["status"], story(c)["끝"], story(c)["결과"]["outcome"]) == ("COMPLETED", "처리 완료", "알림")


# ---------------------------------------------------------------- 사람이 멈춘 단계를 닫은 건
def closed(name, why="설비 명령이 없는 안이라 닫음"):
    return lambda world, c: world.rt.close_agent_task(c.row(name)["id"], ME, why)


def test_멈춘_단계를_닫은_건도_알림이_언제_끝나든_닫은_까닭이_결과이고_사건은_책임자에게_간다(monkeypatch):
    """전에는 닫은 뒤에 알림이 끝나면 결과가 「승인 지연」이 됐고, 명령이 나가지 않은 사건이 「끝까지 갔다」며 종결됐다."""
    begin = drawn(COOL1, S6, wash())
    told = play(monkeypatch, begin, [approved("운전원 승인", "skill:fin-wash", "role:operator"), closed("냉각 명령")])
    assert [s.pop("안 읽은 알림") for _, s in told] == [[], [], ["내 쿨러 경보 HYD-01 처리 건이 끝났습니다"]], "닫은 자리에서 바로 끝나지 않고 나중에 끝난 건만 끝났다고 알린다"
    first = same(told, "사람이 닫음", "명령을 보내지 않고 닫음")
    assert first["사건"][0] == "ESCALATED" and first["결과"]["summary"] == "「냉각 명령」 단계가 멈춰 담당자가 닫았습니다. 승인한 조치는 실행되지 않았습니다"
    assert {x["name"]: x["value"] for x in first["결과"]["values"]}["닫은 사유"] == "설비 명령이 없는 안이라 닫음"
    ends = [e["data"] for e in told[-1][0].w.repo.events if e.get("job_id") == "CLOSED_BRANCH_END"]
    assert [e["name"] for e in ends] == ["사람이 닫은 단계 뒤로 갈 길이 없어 처리 건을 닫음"] and "합류" not in ends[0]["friendly"], ends


def test_도중의_알림만_나간_건을_닫으면_결과는_알림이_아니라_닫은_까닭이다(monkeypatch):
    world = World(monkeypatch)
    c = cooler([("냉각 명령", COMMAND), ("생산팀에 알림", report("알림", "팬 소리가 커집니다")), ("효과 확인", OBSERVE)])(world)
    OPERATOR(world, c)
    world.ack()
    world.unreadable.add("TS1")
    world.settle()
    assert effect_parts.final_report(c.values)["outcome"] == "알림" and c.stuck("효과 확인")
    closed("효과 확인", "값을 읽을 수 없음")(world, c)
    assert (story(c)["끝"], story(c)["결과"]["outcome"]) == ("사람이 닫음", "사람이 닫음") and "「효과 확인」 단계가 멈춰" in story(c)["결과"]["summary"]


@pytest.fixture
def broken(monkeypatch):
    """지연 알림을 남기지 못하는 PC(업무 DB 가 그 줄만 받지 않는다) — 알림 단계가 세 번 만에 멈춘다."""
    def build():
        world = World(monkeypatch)
        insert = world.repo.insert_notification

        def refuse(note):
            if note["title"].startswith("[승인 지연]"):
                raise RuntimeError("알림 줄을 쓰지 못했습니다")
            return insert(note)
        world.repo.insert_notification = refuse
        return world
    return build


def test_알림_단계만_멈춰_닫은_건은_본_흐름이_닿은_끝과_결과로_끝난다(broken):
    """전에는 「사람이 닫음 (흐름이 닿은 끝: 처리 완료)」이었다 — 닿은 끝이 곁가지의 끝일 수 있어 가르지 못했다."""
    told = []
    for first in ("알림을 먼저 닫음", "본 흐름이 먼저 끝남"):
        world = broken()
        c = drawn(COOL1, S6, fan())(world)
        world.advance(601)
        world.settle()
        assert "close" in c.stuck(LATE)["actions"]
        steps = [closed(LATE, "알림이 안 감"), lambda w, x: (OPERATOR(w, x), w.ack(), w.settle())]
        for step in steps if first == "알림을 먼저 닫음" else reversed(steps):
            step(world, c)
        world.tick()
        told.append(story(c))
    assert told[0] == told[1] and (told[0]["끝"], told[0]["결과"]["outcome"], told[0]["사건"][0]) == ("처리 완료", "정상", "CLOSED"), told
    left = [w for w in c.w.repo.list_workitems(proc_inst_id=c.pid, limit=None) if w["activity_name"] == "결과 보고: 반려"]
    assert [w["status"] for w in left] == ["CANCELLED"] and "처리 건이 끝남 — 처리 완료" in left[0]["log"]


def test_본_단계와_알림_단계를_모두_닫은_건은_어느_것을_먼저_닫았든_본_단계를_닫은_까닭이_결과다(broken):
    told = []
    for order in (["냉각 명령", LATE], [LATE, "냉각 명령"]):
        world = broken()
        c = drawn(COOL1, S6, wash())(world)
        world.advance(601)
        world.settle()
        approved("운전원 승인", "skill:fin-wash", "role:operator")(world, c)
        for name in order:
            closed(name, f"{name} 닫음")(world, c)
            world.tick()
        told.append(story(c))
    assert told[0] == told[1] and told[0]["결과"]["outcome"] == "명령을 보내지 않고 닫음" and told[0]["사건"][0] == "ESCALATED", told
    assert {x["name"]: x["value"] for x in told[0]["결과"]["values"]}["닫은 사유"] == "냉각 명령 닫음"


def test_멈춘_명령을_먼저_닫았든_나중에_닫았든_닫은_까닭이_결과이고_사건은_책임자에게_간다(monkeypatch):
    """승인 뒤 + 로 갈라 한쪽은 냉각 명령(설비 명령이 없는 안이라 멈춘다), 한쪽은 현장 확인이다. 먼저 닫고 현장 확인을 마치면 「모든 단계를 마쳤습니다」로 끝나고 사건이 종결됐다."""
    told = []
    for order in (["닫기", "확인"], ["확인", "닫기"]):
        world = World(monkeypatch)
        c = cooler([("냉각 명령", COMMAND)], option=wash(), beside=("현장 확인", person("봤음")))(world)
        approved("운전원 승인", "skill:fin-wash", "role:operator")(world, c)
        for what in order:
            closed("냉각 명령")(world, c) if what == "닫기" else world.rt.submit_human(c.row("현장 확인")["id"], {"said": "봤음"}, ME)
            world.settle()
        told.append(story(c))
        told[-1].pop("안 읽은 알림")
    assert told[0] == told[1] and (told[0]["끝"], told[0]["결과"]["outcome"], told[0]["사건"][0]) == ("사람이 닫음 (흐름이 닿은 끝: 현장 확인 끝)", "명령을 보내지 않고 닫음", "ESCALATED"), told


def test_본_흐름은_끝나고_곁가지의_확인만_남은_건은_새_경보를_받지_않는다(monkeypatch):
    """미달로 끝난 건이 생산관리자의 확인을 기다리는 동안 같은 경보가 또 울렸다: 그 건에 「또 울림」으로 적으면 새 경보를 아무도 다루지 않는다."""
    world = World(monkeypatch)
    c = cooler([("냉각 명령", COMMAND), ("미달 보고", report("미달", "식지 않았습니다"))], checker="생산관리자 확인")(world)
    world.advance(601)
    assert world.alert().receipt.get("repeat"), "승인을 기다리는 동안 또 울린 경보는 이 건의 것이다"
    OPERATOR(world, c)
    world.ack()
    world.settle()
    assert (c.inst["status"], c.report["outcome"], c.status("생산관리자 확인")) == ("RUNNING", "미달", "IN_PROGRESS")
    again = world.alert()
    assert again.pid != c.pid and again.inst["status"] == "RUNNING" and not again.receipt.get("repeat")


def test_나란한_길을_닫은_건의_끝도_알림이_언제_끝나든_같다(monkeypatch):
    """한쪽은 정비 요청을 내고 끝까지 갔고 한쪽 냉각 명령은 멈춰 닫았다: 알림이 늦으면 닫은 것이 끝에서 빠졌다."""
    begin = cooler([("냉각 명령", COMMAND)], option=wash(), beside=("정비 요청", ORDER))
    told = play(monkeypatch, begin, [approved("운전원 승인", "skill:fin-wash", "role:operator"), closed("냉각 명령")])
    for _, t in told:
        t.pop("안 읽은 알림")
    assert same(told, "사람이 닫음 (흐름이 닿은 끝: 정비 요청 끝)", "명령을 보내지 않고 닫음")["사건"][0] == "ESCALATED"


@pytest.mark.parametrize("to", ["알림", "바로 끝"])
def test_닫은_단계에_붙은_시계는_함께_끝나_닫은_단계가_늦는다고_알리지_않는다(monkeypatch, to):
    """전에는 할 일이 없는데 30분 시계가 울릴 때까지 진행 중이다가, 이미 닫은 명령이 늦는다는 알림이 나갔다."""
    late = {"알림": ([("serviceTask", "Z", "명령 지연 알림", 2, 8), ("endEvent", "E6", "명령 알림 보냄", 2, 9)], [("U1", "U", "Z"), ("U2", "Z", "E6")], {"Z": report("알림", "명령이 늦습니다")}),
            "바로 끝": ([("endEvent", "E6", "늦었음", 2, 9)], [("U1", "U", "E6")], {})}[to]
    world = World(monkeypatch)
    c = cooler([("냉각 명령", COMMAND)], option=wash(), clocks=[("U", "M0", "PT30M", True)], more=late)(world)
    world.waiting_turn.add(LATE)
    world.advance(601)
    approved("운전원 승인", "skill:fin-wash", "role:operator")(world, c)
    closed("냉각 명령")(world, c)
    world.waiting_turn.clear()
    world.settle()
    assert (story(c)["상태"], story(c)["끝"], story(c)["결과"]["outcome"]) == ("COMPLETED", "사람이 닫음", "명령을 보내지 않고 닫음")
    world.advance(3600)
    assert not [n for n in c.notes if "명령이 늦습니다" in n["description"]]


def test_곁가지의_실선_시계가_마지막에_울려_끝난_건에도_닫은_까닭이_남는다(monkeypatch):
    """본 단계를 닫은 뒤 곁가지의 확인을 기다리다, 확인하는 단계의 실선 시계가 울려 곧바로 끝으로 간다 — 단계가 아니라 시계가 처리 건을 끝낸다."""
    world = World(monkeypatch)
    c = cooler([("냉각 명령", COMMAND)], option=wash(), checker="생산관리자 확인", clocks=[("Q", "H", "PT1H", False)], more=([("endEvent", "E8", "확인 없이 끝남", 1, 9)], [("Q1", "Q", "E8")], {}))(world)
    world.advance(601)
    approved("운전원 승인", "skill:fin-wash", "role:operator")(world, c)
    closed("냉각 명령")(world, c)
    assert (c.inst["status"], c.status("생산관리자 확인")) == ("RUNNING", "IN_PROGRESS")
    world.advance(3601)
    assert (story(c)["상태"], story(c)["끝"], story(c)["결과"]["outcome"], c.status("생산관리자 확인")) == ("COMPLETED", "사람이 닫음", "명령을 보내지 않고 닫음", "CANCELLED")


def test_등록_검사_전의_옛_그림에서_알림만_멈춰_닫아도_닫은_까닭이_남는다(broken):
    """알림과 명령이 + 에서 만나는 그림은 이제 등록되지 않지만, 전에 등록된 판본은 돈다. 알림을 닫으면 그 합류는 열리지 않는다 — 사람이 닫은 탓이다."""
    world = broken()
    n = [("startEvent", "S", "경보", 0, 0, MSG), ("task", "A1", "원인 진단", 0, 1), ("userTask", "A2", "운전원 승인", 1, 2), ("exclusiveGateway", "G", "승인?", 1, 3), ("serviceTask", "C", "냉각 명령", 2, 4), ("serviceTask", "N", LATE, 2, 2),
         ("parallelGateway", "J", "모임", 2, 5), ("serviceTask", "R", "결과 보고", 2, 6), ("endEvent", "E", "처리 완료", 2, 7), ("serviceTask", "X", "반려 보고", 0, 5), ("endEvent", "E2", "반려 종결", 0, 6)]
    f = [("F1", "S", "A1"), ("F2", "A1", "A2"), ("F3", "A2", "G"), ("F4", "G", "C", "승인"), ("F5", "G", "X", "반려"), ("F6", "C", "J"), ("F7", "T", "N"), ("F8", "N", "J"), ("F9", "J", "R"), ("FA", "R", "E"), ("FB", "X", "E2")]
    m = {"name": "옛 그림", "start": {"kind": "alert", "patterns": ["COOLER_DEGRADATION"]}, "lanes": {}, "timers": {"T": "PT10M"}, "flows": {"F4": OK, "F5": {"default": True}},
         "tasks": {"A1": JUDGE, "A2": APPROVE, "C": COMMAND, "N": report("승인 지연", "늦습니다", "운전원 승인"), "R": report("정상", "팬을 돌렸습니다"), "X": report("반려", "{approval_reason}")}}
    got = world.check(make("Process_o", "옛 그림", L, n, f, (("T", "A2", "10분"),), {"G": "F5"}), m, "Process_o")
    assert not got["ok"], "이제는 막는 그림이다"
    world.repo.upsert_proc_def(got["definition"])
    world.repo.record_deployment("Process_o", "1", "hyd", action="deploy", actor=ME, reason="옛 판본")
    c = world.alert()
    c.judge([fan()])
    world.advance(601)
    world.settle()
    OPERATOR(world, c)
    world.ack()
    world.settle()
    closed(LATE, "알림이 안 감")(world, c)
    world.tick()
    assert (story(c)["상태"], story(c)["끝"], story(c)["결과"]["outcome"]) == ("COMPLETED", "사람이 닫음", "사람이 닫음"), story(c)
    assert {x["name"]: x["value"] for x in story(c)["결과"]["values"]}["닫은 사유"] == "알림이 안 감"


@pytest.mark.parametrize("notice", ["차례를 기다린다", "멈췄다"])
def test_승인_전에_경보가_풀리면_알림이_아직_안_갔어도_기다리지_않고_닫는다(monkeypatch, broken, notice):
    """결과 보고가 나가는 중이면 흐름이 스스로 끝내게 두는데, 곁가지의 알림은 처리 건을 끝내지 않는다 — 그 알림이 멈추면 경보가 풀린 건이 승인을 기다리는 채로 남았다."""
    world = broken() if notice == "멈췄다" else World(monkeypatch)
    c = drawn(COOL1, S6, fan())(world)
    if notice != "멈췄다":
        world.waiting_turn.add(LATE)
    world.advance(601)
    world.settle()
    assert c.status(LATE) == ("PENDING" if notice == "멈췄다" else "SUBMITTED")
    world.clear(c.alert)
    world.tick()
    assert (c.inst["status"], c.report["outcome"], c.incident.state, c.status("운전원 승인"), c.status(LATE)) == ("COMPLETED", "조치 전 해소", "RESOLVED_WITHOUT_ACTION", "CANCELLED", "CANCELLED")


def test_반려한_건은_알림이_멈춰_있어도_조치_전에_끝난_건으로_바뀌지_않는다(broken):
    """반려 보고가 사건을 닫았고 본 흐름은 제 끝에 갔다 — 남은 알림 때문에 진행 중일 뿐인데 「조치 전 반려」로 다시 닫으면 반려한 까닭이 결과에서 사라진다."""
    world = broken()
    c = drawn(COOL1, S6, fan())(world)
    world.advance(601)
    world.settle()
    c.reject("운전원 승인", "role:operator", "야간에 한다")
    world.settle()
    assert (c.inst["status"], c.report["outcome"], c.status(LATE)) == ("RUNNING", "반려", "PENDING") and c.stuck(LATE)
    closed(LATE, "알림이 안 감")(world, c)
    world.tick()
    assert (story(c)["끝"], story(c)["결과"]["outcome"], story(c)["사건"][0]) == ("반려 종결", "반려", "REJECTED_BY_OPERATOR")


def test_실행만_취소한_AI_단계를_시계가_끊은_건은_사람이_닫은_건이_아니다(monkeypatch):
    """AI 진단이 20분 안에 안 끝나면 사람이 직접 처리하는 그림에서 [실행 취소]를 누르고 두었다: 닫은 사람이 없는데 「사람이 닫음」으로 끝나고 사건의 까닭까지 그렇게 적혔다."""
    n = [("startEvent", "S", "경보", 0, 0, MSG), ("task", "A1", "원인 진단", 0, 1), ("userTask", "A2", "운전원 승인", 1, 2), ("exclusiveGateway", "G", "승인?", 1, 3), ("serviceTask", "C", "냉각 명령", 2, 4), ("endEvent", "E", "처리 완료", 2, 5),
         ("serviceTask", "X", "반려 보고", 0, 5), ("endEvent", "E2", "반려 종결", 0, 6), ("userTask", "H", "직접 처리", 1, 1), ("serviceTask", "R", "결과 보고", 2, 1), ("endEvent", "E9", "직접 처리함", 2, 2)]
    f = [("F1", "S", "A1"), ("F2", "A1", "A2"), ("F3", "A2", "G"), ("F4", "G", "C", "승인"), ("F5", "G", "X", "반려"), ("F6", "C", "E"), ("F7", "X", "E2"), ("U1", "U", "H"), ("U2", "H", "R"), ("U3", "R", "E9")]
    m = {"name": "늦으면 직접", "start": {"kind": "alert", "patterns": ["COOLER_DEGRADATION"]}, "lanes": {}, "timers": {"U": "PT20M"}, "flows": {"F4": OK, "F5": {"default": True}},
         "tasks": {"A1": JUDGE, "A2": APPROVE, "C": COMMAND, "X": report("반려", "{approval_reason}"), "H": person("했음"), "R": report("정상", "사람이 직접 처리했습니다")}}
    world = World(monkeypatch)
    xml = make("Process_c", "늦으면 직접", L, n, f, (("U", "A1", "시계"),), {"G": "F5"}).replace('<bpmn:boundaryEvent id="U" name="시계" cancelActivity="false"', '<bpmn:boundaryEvent id="U" name="시계"')
    world.deploy(xml, m, "Process_c")
    c = world.alert()
    world.repo.update_workitem({"id": c.row("원인 진단")["id"], "draft_status": "STARTED", "consumer": "worker-1"})
    world.rt.cancel_agent_task(c.row("원인 진단")["id"], ME, "잘못 눌렀음")
    world.advance(1201)
    assert (c.status("원인 진단"), c.row("원인 진단")["draft_status"], c.status("직접 처리")) == ("CANCELLED", "CANCELLED", "IN_PROGRESS")
    world.rt.submit_human(c.row("직접 처리")["id"], {"said": "했음"}, ME)
    world.settle()
    assert (story(c)["끝"], story(c)["결과"]["outcome"]) == ("직접 처리함", "정상") and not [e for e in world.repo.events if e.get("job_id") == "CLOSED_BRANCH_END"]


# ---------------------------------------------------------------- 늦었다는 알림은 그 일이 끝나면 할 일이 아니다
def test_늦게_나간_알림도_그_시계가_붙은_단계의_것이고_처리했으면_읽음이다(monkeypatch):
    """승인이 둘인 구매: 구매 담당의 지연 알림이 늦어져 구매팀장이 승인할 차례에 나가면, 전에는 팀장 승인이 늦었다는 알림이 됐다."""
    from student_drawing import FLOW14, S14
    world = World(monkeypatch)
    world.deploy(FLOW14, dict(S14, name="두 번 승인"), "Process_spare14")
    c = world.alert("SPARE_BELOW_MIN", "HYD-03", {"part_no": "P-PMP-SEAL", "need_qty": 20})
    c.judge([buy(amount=400)])
    world.waiting_turn.add("담당 승인 지연 알림")
    world.advance(601)
    c.approve("구매 담당 승인", "skill:buy-oem", "role:purchasing")
    assert c.status("구매팀장 승인") == "IN_PROGRESS"
    world.waiting_turn.clear()
    world.settle()
    late = [n for n in c.notes if n["title"].startswith("[승인 지연]")]
    assert [n["url"].rsplit("/", 1)[1] for n in late] == [c.row("구매 담당 승인")["id"]] and late[0]["is_read"], late


def test_승인과_상관없는_소식은_승인해도_읽음이_되지_않는다(monkeypatch):
    """승인이 늦어지면 생산팀에 부하를 낮추라고 알리는 그림: 승인이 끝나도 생산팀이 읽어야 할 소식이다. 「승인 지연」으로 고른 것만 그 승인의 알림이다."""
    world = World(monkeypatch)
    c = cooler([("냉각 명령", COMMAND), ("결과 보고", report("정상", "팬을 돌렸습니다"))], late=report("알림", "유온이 오르고 있으니 2라인 부하를 낮춰 주세요", "생산팀 알림"))(world)
    world.advance(601)
    OPERATOR(world, c)
    world.ack()
    world.settle()
    assert [(n["type"], bool(n.get("is_read"))) for n in c.notes if "2라인" in n["description"]] == [("process_notice", False)]


@pytest.mark.parametrize("outcome", ["알림", "승인 지연"])
def test_시스템_단계에_붙은_점선_시계의_알림은_할_일이_아니라_소식으로_남는다(monkeypatch, outcome):
    """입고 확인을 기다리는 동안 「납기가 늦어지고 있습니다」라고 알리는 그림: 사람이 처리할 단계가 아니라, 처리했으니 읽음이라고 할 것이 없다. 결과를 「승인 지연」으로 골랐어도 그렇다."""
    from student_drawing import FLOW14, S14
    world = World(monkeypatch)
    world.deploy(FLOW14, dict(S14, name="두 번 승인", tasks=dict(S14["tasks"], T_late3=report(outcome, "납기가 늦어지고 있습니다", "입고"))), "Process_spare14")
    c = world.alert("SPARE_BELOW_MIN", "HYD-03", {"part_no": "P-PMP-SEAL", "need_qty": 7})
    c.judge([buy(amount=140)])
    c.approve("구매 담당 승인", "skill:buy-oem", "role:purchasing")
    order = c.values["purchase_order"]["ref"]
    world.http._execute({"skill": "skill:delay-delivery", "asset": "HYD-03", "params": {"ref": order, "days": 5}})
    world.rt.supplier_notice(c.pid)
    world.advance(73)                    # 업무 시간 6일(하루 12초)
    late = [n for n in c.notes if "납기가 늦어지고" in n["description"]]
    assert c.status("입고 확인") == "SUBMITTED" and [(n["type"], bool(n.get("is_read"))) for n in late] == [("process_notice", False)], late
    assert c.row("납기 지연 보고")["output"]["result_report"]["refs"] == {"purchase_order": order}, "시계가 울리기 전에 낸 발주 번호는 알림에 함께 남는다"


@pytest.mark.parametrize("when", ["보통", "늦게"])
def test_칸을_채우는_사람_단계의_지연_알림도_그_단계로_가고_채우면_읽음이_된다(monkeypatch, when):
    """11회차 교대 그림의 「받는 사람 확인」: 승인 단계가 아니라서, 확인한 뒤에도 「30분째 기다리고 있습니다」가 안 읽음으로 남았다."""
    n = [("startEvent", "S", "시작", 1, 0), ("userTask", "A", "받는 사람 확인", 1, 1), ("endEvent", "E", "이어받음", 1, 2), ("serviceTask", "N", "넘기는 사람에게 알림", 2, 2), ("endEvent", "E3", "알림 보냄", 2, 3)]
    m = {"name": "내 교대", "start": {"kind": "human", "fields": []}, "lanes": {}, "timers": {"T": "PT30M"}, "flows": {},
         "tasks": {"A": {"part": "human", "role": "운전원", "fields": [{"key": "seen", "text": "확인했나", "type": "select", "items": ["확인", "되물음"]}]}, "N": report("승인 지연", "받는 사람 확인을 30분째 기다리고 있습니다", "받는 사람 확인")}}
    world = World(monkeypatch)
    world.deploy(make("Process_s", "내 교대", L, n, [("F1", "S", "A"), ("F2", "A", "E"), ("F3", "T", "N"), ("F4", "N", "E3")], (("T", "A", "30분"),)), m, "Process_s")
    c = Case(world, world.rt.start_definition("Process_s", "1", "req-1", {})["proc_inst_id"], None, None)
    world.waiting_turn.add("넘기는 사람에게 알림")
    world.advance(1801)
    if when == "보통":
        world.waiting_turn.clear()
        world.tick()
        assert [n["type"] for n in c.notes if not n.get("is_read") and "30분째" in n["description"]] == ["task_late"]
    world.rt.submit_human(c.row("받는 사람 확인")["id"], {"seen": "확인"}, ME)
    world.waiting_turn.clear()
    world.settle()
    late = [n for n in c.notes if "30분째" in n["description"]]
    assert (story(c)["상태"], story(c)["끝"]) == ("COMPLETED", "이어받음") and [bool(n.get("is_read")) for n in late] == [True] and late[0]["url"].endswith("/task/" + c.row("받는 사람 확인")["id"])
