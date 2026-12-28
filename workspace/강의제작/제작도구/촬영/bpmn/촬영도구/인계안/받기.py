# -*- coding: utf-8 -*-
"""11회차 인계안을 2호기 이야기로 새로 받는다 — 확정한 대본의 글을 그대로 넣고 학생이 누르는 차례로 시험용 포털을 돌린다.

쓰는 법(차례는 README.md):  PORTAL=<시험용 포털 폴더> OUT=<결과 폴더> PYTHONUTF8=1 <py> 받기.py <걸음 …>
  글확인   대본에서 뽑은 글과 그림의 짝만 본다(포털 없이)
  상태     10회차를 마친 상태: 2호기 정비 반려 → 승인, 씰 키트 네 건(제때 · 늦음 · 구매팀장 반려 · A정밀)   — 키 없이
  준비     HI-01 적재 → 스킬 → 에이전트 → 교대 그림 등록                                          — 키 없이
  교대     한 건 시작 → 전달 → 보완 요청 → 다시 전달 → 이어받음                                    — 녹화 모드(실제 AI) 또는 새로 받은 답으로 키 없이 다시 보기
  교대연습  같은 차례를 1호기로 — 새 답을 받기 전에는 저장된 답이 1호기 것이라, 2호기를 고르면 포털이 「설비를 HYD-01로 바꿔 다시 시작해 주세요」로 멈춘다 — 키 없이

누르는 함수는 그림돌리기.py 와 class_round.py 것을 그대로 쓴다. 여기 있는 것은 대본의 글과 차례뿐이다.
남기는 것(OUT 아래): 실행/실습그림_학생/<걸음>/(기록.txt · 사진), 받은글/<시각>_<방식>/(첫글 · 고친글 — 읽는 글과 원본)
"""
import importlib.util
import json
import os
import re
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = next(p for p in HERE.parents if (p / "compose.yaml").is_file())
PORTAL, OUT = Path(os.environ.get("PORTAL") or REPO), Path(os.environ.get("OUT") or HERE)
SCRIPTS = REPO / "workspace/강의제작/산출물/통합반/실습"
PORT = "18088"                                                            # 시험용 포털만 — 원래 포털(8088)에는 손대지 않는다


# ---------------------------------------------------------------- 대본의 글
def cue(day: str, cid: str) -> str:
    """그 큐의 발화와 조작 칸."""
    for path in sorted((SCRIPTS / day / "대본").glob("*.md")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith(f"| {cid} |"):
                return line
    sys.exit(f"{day} 대본에 큐 {cid} 가 없다")


def said(day: str, cid: str, text: str) -> str:
    """대본의 그 큐에 있는 글이면 그대로 돌려준다. 없으면 멈춘다(대본이 바뀌었는데 옛 글을 넣지 않게)."""
    if text not in cue(day, cid):
        sys.exit(f"{day} {cid} 에 「{text}」가 없다 — 대본을 보고 이 줄을 고친다")
    return text


def skill_text() -> str:
    """03_1 「포털에 넣는 판」의 글(네 칸 들여 쓴 덩어리)."""
    text = next((SCRIPTS / "11회차/대본").glob("03_1_*.md")).read_text(encoding="utf-8")
    block = text.split("포털에 넣는 판(12 · 13절)", 1)[1].split("\n## ", 1)[0]
    lines = [x[4:] if x.startswith("    ") else x for x in block.strip("\n").splitlines()]
    body = "\n".join(lines).strip() + "\n"
    if not body.startswith("# 교대 인계안 쓰기") or len(re.findall(r"(?m)^\d+\. ", body)) != 9:
        sys.exit("스킬 글을 대본에서 뽑지 못했다(제목 한 줄과 아홉 줄이어야 한다)")
    return body


MEMO = "\n".join(said("11회차", "uc0203", x) for x in ("2호기 정비 날 잡혔다고 들음", "A정밀에 시킨 씰 키트 일곱 개 다 들어왔다고 들음", "2호기 앞에 쌓아 둔 상자는 치워 놨다고 들음"))
SHIFT = said("11회차", "uc0202", "주간에서 야간")
SKILL = said("11회차", "ub1302", "my-shift-handover-review")
SKILL_LINE = said("11회차", "ub1303", "교대 메모를 설비, 정비 요청, 부품 기록과 비교해 인계안을 쓴다.")
AGENT = said("11회차", "ub1402", "내 인계안 에이전트")
GOAL = said("11회차", "ub1402", "교대 메모를 기록과 비교해서, 다음 근무자가 알아야 할 것을 빠뜨리지 않고 적는다.")
DEPLOY_PM = said("10회차", "tb0220", "안 세울 때도 생산관리자에게 알리려고")
REJECT_PM = said("10회차", "tb0402", "오늘 밤에는 정비팀 교육이 있어서 다음에 잡겠습니다")
DEPLOY_2 = said("10회차", "te0509", "300만 원이 넘으면 구매팀장 승인을 받으려고")
REJECT_BOSS = said("10회차", "te0605", "이번 달 예산이 모자라니 싼 쪽으로 해 주세요")
WHY_A = said("10회차", "te0704", "구매팀장이 이번 달 예산에 맞추라고 해서")
TURNS = [                                                                 # (몇 번째, 단계, 적는 것)
    (1, "넘기는 사람 검토", dict(sender_decision="approve", sender_notes=said("11회차", "uc0402", "상자는 저도 말로만 들었고 직접 보지는 못했습니다"))),
    (1, "받는 사람 확인", dict(receiver_decision="revise", receiver_notes=said("11회차", "uc0507", "2호기를 몇 시간 동안 세우는지 찾아봐 주세요."))),
    (2, "넘기는 사람 검토", dict(sender_decision="approve", sender_notes=said("11회차", "uc0601", "다시 찾아본 내용을 확인했습니다"))),
    (2, "받는 사람 확인", dict(receiver_decision="confirm", communication_only=True,
                          receiver_notes=said("11회차", "uc0702", "상자는 제가 2호기 앞에 가서 직접 보겠습니다. 볼 때까지 2호기에는 손대지 않겠습니다."))),
]


# ---------------------------------------------------------------- 도구 싣기
def tools(portal: Path):
    """(class_round, 실습그림돌리기) — 둘 다 portal 폴더의 코드와 주소로."""
    sys.path.insert(0, str(portal / "workspace/개발/scripts"))
    import class_round as c
    spec = importlib.util.spec_from_file_location("walks", HERE / "그림돌리기.py")
    t = importlib.util.module_from_spec(spec); spec.loader.exec_module(t)
    t.HERE, t.COPY = OUT, portal
    t.as_student()                                                        # 학생이 bpmn.io 에서 눌러 그린 파일로
    return c, t


# ---------------------------------------------------------------- 걸음
def spare(r, w, name, *, reset, option=None, reason="", late=False, boss=None):
    """3호기 씰 키트 한 건을 대본 차례로. boss = 구매팀장의 반려 사유."""
    c, t = r.c, r.t
    if reset:
        t.biz_reset(r, w, "HYD-03")
    pid = t.biz_open(r, w, "HYD-03", name)
    task = pid and t.approval_view(r, w, pid, "구매 담당 승인", name)
    if not task:
        raise RuntimeError(f"{name}: 구매 담당 승인까지 가지 못함")
    if option:
        want = next(o for o in c.decision_of(r, c.view_of(r, pid))["options"] if (o.get("economicComparison") or {}).get("supplier") == option)
        done, msg = c.card_choose(r, pid, task, option=want["id"], reason=reason)
    else:
        done, msg = c.card_decide(r, pid, task, approve=True)
    w.say(f"구매 담당 [승인] {option or '추천대로'}: {'됨' if done else '안 됨'}", msg)
    if late:
        btn = r.page.locator("#units .unit[data-asset='HYD-03'] button[data-act='biz-event']").first
        r.tab("scenario")
        if not r.wait(50, lambda: btn.count() and btn.get_attribute("aria-disabled") != "true", every=1):
            raise RuntimeError("[공급사 납기 지연]이 켜지지 않음")
        btn.click(); r.page.wait_for_timeout(2500); w.say("[공급사 납기 지연]", r.page.locator("#scenarioMsg").inner_text())
    if boss:
        got = t.approval_view(r, w, pid, "구매팀장 승인", f"{name}_팀장", timeout=90)
        done, msg = c.card_decide(r, pid, got, approve=False, reason=boss); w.say(f"구매팀장 [반려]: {'됨' if done else '안 됨'}", msg)
    c.wait_end(r, pid, 480)
    view, _ = t.show_end(r, w, pid, name)
    if view["instance"]["status"] == "RUNNING":
        raise RuntimeError(f"{name}: 끝나지 않음")
    return pid


def step_state(r, w):
    """10회차 대본 05 · 07 · 08 그대로."""
    c, t = r.c, r.t
    for asset in ("HYD-02", "HYD-03"):
        t.biz_reset(r, w, asset)
    ready = lambda ok, what: ok or (_ for _ in ()).throw(RuntimeError(what))      # noqa: E731
    _, ok = t.bring(r, w, "정기정비.bpmn"); ready(ok and t.settle(r, w, "정기정비.bpmn") and t.publish(r, w, DEPLOY_PM), "정기 정비를 배포하지 못함")
    for approve, reason in ((False, REJECT_PM), (True, "")):
        name = "정비_승인" if approve else "정비_반려"
        pid = t.biz_open(r, w, "HYD-02", name); task = t.approval_view(r, w, pid, "설비보전팀장 승인", name)
        done, msg = c.card_decide(r, pid, task, approve=approve, reason=reason); w.say(f"[{name}]: {'됨' if done else '안 됨'}", msg)
        c.wait_end(r, pid, 300); t.show_end(r, w, pid, name)
    _, ok = t.bring(r, w, "예비품구매.bpmn"); ready(ok and t.settle(r, w, "예비품구매.bpmn") and t.publish(r, w, "내가 그린 예비품 구매로 받으려고"), "예비품 구매를 배포하지 못함")
    spare(r, w, "제때_온_건", reset=False)
    spare(r, w, "늦은_건", reset=True, late=True)
    _, ok = t.bring(r, w, "예비품구매_2.bpmn", redraw=True); ready(ok and t.settle(r, w, "예비품구매_2.bpmn") and t.publish(r, w, DEPLOY_2), "고친 예비품 구매를 배포하지 못함")
    spare(r, w, "팀장_반려", reset=True, boss=REJECT_BOSS)
    spare(r, w, "A정밀", reset=False, option="sup:a", reason=WHY_A)
    t.s11_rec(r, w)                                                       # 11회차가 여는 화면: 거래 기록 · 지금 기록 · 재고 · 예약


def step_ready(r, w):
    """11회차 대본 03_1의 7 · 13 · 14절과 03_2의 1절."""
    c, t, page = r.c, r.t, r.page
    if not c.ingest_manual(r, "HI-01", "보충 매뉴얼"):
        raise RuntimeError("HI-01을 적재하지 못함")
    w.say("HI-01 적재", json.dumps(c.current_batch(r, "HI-01"), ensure_ascii=False)[:400])
    r.tab("agents"); page.locator('[data-ag-tab="skills"]').click(); page.locator("[data-new-skill]").click()
    for key, value in (("skill_name", SKILL), ("description", SKILL_LINE), ("content", skill_text())):
        page.locator(f'[data-f="{key}"]').fill(value)
    w.shot("스킬_적은뒤", tall=1500); page.locator('[data-ag-form] button[type="submit"]').click()
    mine = r.wait(15, lambda: next((x for x in r.get(f"{r.process}/api/skills") if x["skill_name"] == SKILL), None), every=1)
    if not mine:
        raise RuntimeError(f"스킬이 저장되지 않음: {c.txt(r, '[data-ag-form]')[:400]}")
    w.say("저장된 스킬", json.dumps(mine, ensure_ascii=False)[:1500])
    page.locator('[data-ag-tab="agents"]').click(); page.locator("[data-new-agent]").click(); page.wait_for_timeout(1200)
    box = page.locator(f'[data-f-skill][value="{SKILL}"]')
    if not box.is_visible():
        c.open_fold(box.locator("xpath=ancestor::details[1]"))
    box.check()
    rule = page.locator('[data-f="work_rules"]')
    if not rule.is_visible():
        c.open_fold(rule.locator("xpath=ancestor::details[1]"))
    rule.select_option("hyd-handover"); w.shot("에이전트_적는중", tall=2000)
    error = c.agent_form(r, name=AGENT, goal=GOAL, tools=["neo4j", "enterprise", "hyd-dmn"])
    agent = next((a for a in c.agents(r) if a.get("name") == AGENT), None)
    if error or not agent:
        raise RuntimeError(f"에이전트가 저장되지 않음: {error}")
    w.say("저장된 에이전트", json.dumps(agent, ensure_ascii=False)[:1500])
    file = "교대인수인계.bpmn"
    t.PICKS[file]["tasks"][t.PAIR[file]["t"]]["agent"] = agent["id"]
    _, ok = t.bring(r, w, file)
    if not ok or not t.settle(r, w, file):
        raise RuntimeError("교대 그림을 정하지 못함")
    ok, text, version = c.flow_register(r); w.say(f"등록: {'됨' if ok else '안 됨'} 판본 {version}", text); w.shot("등록한_뒤")
    if not ok:
        raise RuntimeError("교대 그림을 등록하지 못함")


def begin(r, w, asset):
    """「처리 건 시작」 창에 네 칸을 적고 시작한다 → 처리 건 id."""
    c, page = r.c, r.page
    did = next(x["proc_def_id"] for x in r.get(f"{r.process}/api/flows")["drafts"] if ((x.get("mapping") or {}).get("name") or x.get("name")) == "내 교대 인수인계")
    c.flow_open(r, did); known = c.instance_ids(r)
    if not r.wait(20, lambda: page.locator("#flowHead #flowStartOpen").count() > 0, every=.5):
        raise RuntimeError(f"[처리 건 시작]이 없음: {c.txt(r, '#flowHead')}")
    page.click("#flowHead #flowStartOpen")
    box = page.locator("#flowsStart"); f = lambda key: box.locator(f"[data-sv='{key}']"); go = box.locator("[data-go]")      # noqa: E731
    r.wait(20, lambda: go.is_visible() and f("asset").count() > 0, every=.5)
    f("asset").select_option(asset); f("shift_label").fill(SHIFT); f("work_notes").fill(MEMO); page.wait_for_timeout(500)
    w.say("시작 창의 글", c.txt(r, "#flowsStart", 5000)); w.shot("시작_창", tall=1200); go.click()
    inst = c.new_instance(r, known, did, 45)
    if not inst:
        raise RuntimeError(f"처리 건이 열리지 않음: {c.txt(r, '#flowsStart')[:300]}")
    return inst["proc_inst_id"]


def draft_text(v: dict) -> str:
    """인계안을 읽는 글로: 요약 · 네 칸 · 근거."""
    names = {"equipment": "설비 상태", "work_orders": "정비 요청", "parts": "부품과 재고", "work_notes": "작업 메모"}
    marks = {"observed": "확인함", "conflict": "기록이 서로 다름", "needs_check": "확인 필요"}
    out = ["# 요약", "", str(v.get("handover_summary") or ""), ""]
    for x in v.get("checks") or []:
        out += [f"## {names.get(x.get('area'), x.get('area'))} — {marks.get(x.get('state'), x.get('state'))}", "", str(x.get("finding") or ""), "", f"다음에 할 일: {x.get('next_action')}", f"근거 번호: {x.get('evidence_indices')}", ""]
    out.append("## 근거")
    for i, x in enumerate(v.get("evidence") or []):
        out += ["", f"[{i}] {x.get('tool')}", f"  물음: {json.dumps(x.get('query'), ensure_ascii=False)[:900]}", f"  답: {json.dumps(x.get('result'), ensure_ascii=False)[:1200]}"]
    return "\n".join(out) + "\n"


def step_handover(r, w, asset="HYD-02"):
    """11회차 대본 03_2의 2 ~ 7절. 두 번 쓴 인계안을 받은글/ 에 남긴다."""
    c, t = r.c, r.t
    keep = OUT / "받은글" / f"{time.strftime('%m%d_%H%M')}_{'실제AI' if r.ai_mode == 'record' else '다시보기'}_{asset}"; keep.mkdir(parents=True, exist_ok=True)
    pid = begin(r, w, asset); w.say("처리 건", pid); began = time.monotonic()
    for n, step, values in TURNS:
        task = t.approval_view(r, w, pid, step, f"{n}번째_{step}", timeout=900)
        if not task:
            raise RuntimeError(f"{n}번째 {step} 까지 가지 못함")
        if step == "넘기는 사람 검토":
            v = c.vars_of(c.view_of(r, pid)["instance"]); label = "첫글" if n == 1 else "고친글"
            (keep / f"{label}.md").write_text(draft_text(v), encoding="utf-8", newline="\n")
            (keep / f"{label}.json").write_text(json.dumps({k: v.get(k) for k in ("handover_summary", "checks", "evidence", "asset", "shift_label", "as_of", "work_notes")}, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
            w.say(f"{label}: 시작부터 {time.monotonic() - began:.0f}초", draft_text(v)[:6000])
            w.shot(f"{label}_카드_길게", tall=3200)
        w.say(f"{n}번째 {step} 제출", c.h_submit(r, pid, task, values))
        r.wait(120, lambda: any(x["status"] == "IN_PROGRESS" and x["id"] != task["id"] for x in c.view_of(r, pid)["workitems"]) or c.view_of(r, pid)["instance"]["status"] != "RUNNING", every=2)
    c.wait_end(r, pid, 60); view, _ = t.show_end(r, w, pid, "교대")
    (keep / "처리건.txt").write_text(f"{pid}\n끝: {view['instance']['status']} {view['instance'].get('end_event')}\n{t.steps_of(view)}\n", encoding="utf-8", newline="\n")
    w.say("남긴 자리", keep)


STEPS = {"상태": step_state, "준비": step_ready, "교대": step_handover, "교대연습": lambda r, w: step_handover(r, w, "HYD-01")}


def look():
    """포털 없이: 뽑은 글과 그림의 짝."""
    print(f"작업 메모\n{MEMO}\n\n인계할 교대: {SHIFT}\n\n스킬 {SKILL} — {SKILL_LINE}\n{skill_text()}\n에이전트 「{AGENT}」 — {GOAL}\n")
    for n, step, values in TURNS:
        print(n, step, json.dumps(values, ensure_ascii=False))
    portal = PORTAL if (PORTAL / "workspace/개발/scripts/class_round.py").exists() else REPO
    _, t = tools(portal)
    for file in ("정기정비.bpmn", "예비품구매.bpmn", "예비품구매_2.bpmn", "교대인수인계.bpmn"):
        m = t.PICKS[file]; print(file, "단계", len(m["tasks"]), "시계", len(m["timers"]), "갈림 화살표", len(m["flows"]), "인계안 단계", t.PAIR[file].get("t", "-"))


def main(names):
    if names == ["글확인"]:
        return look()
    if not names or [n for n in names if n not in STEPS]:
        sys.exit(__doc__)
    if not (os.environ.get("PORTAL") and os.environ.get("OUT")):
        sys.exit("PORTAL(시험용 포털 폴더)과 OUT(결과를 둘 작업 폴더)을 함께 주세요")
    from playwright.sync_api import sync_playwright
    c, t = tools(PORTAL)
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_context(viewport={"width": 1440, "height": 900}, locale="ko-KR").new_page(); page.set_default_timeout(30_000)
        r = c.Round(page, OUT / "실행", {}); r.c, r.t = c, t
        if PORT not in r.portal:
            sys.exit(f"시험용 포털({PORT})이 아니다: {r.portal}")
        r.ai_mode = (r.get(r.worker + "/healthz") or {}).get("ai_mode")
        want = {"상태": ("replay",), "준비": ("replay",), "교대연습": ("replay",), "교대": ("record", "replay")}
        if any(r.ai_mode not in want[n] for n in names):
            sys.exit(f"지금 방식({r.ai_mode})으로는 {names} 을 돌리지 않는다 — 실제 AI로 앞 단계의 저장된 답까지 바꾸지 않게")
        r.open(); failed = None
        for n in names:
            w = t.Walk(r, n); w.say(f"== {n} · {r.ai_mode} · {r.portal}")
            try:
                STEPS[n](r, w); w.say("걸음 끝")
            except Exception as e:                                       # 어디서 멈췄는지 화면과 함께 남기고 그만둔다
                w.say(f"멈춤: {type(e).__name__}: {e}", traceback.format_exc()[-1800:]); w.shot("멈춘_화면", tall=1600); failed = n
            log = r.logs.get("-")
            if log and (log.console_errors or log.failed_requests):
                w.say("브라우저 오류", json.dumps({"오류": log.console_errors[-8:], "실패한 요청": log.failed_requests[-8:]}, ensure_ascii=False, indent=1)); r.logs.clear()
            if failed:
                break
        b.close()
    sys.exit(f"「{failed}」에서 멈춤" if failed else 0)


if __name__ == "__main__":
    main(sys.argv[1:])
