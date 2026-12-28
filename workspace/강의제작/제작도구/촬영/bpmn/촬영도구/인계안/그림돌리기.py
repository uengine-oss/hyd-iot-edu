"""9 · 10 · 11회차 실습 그림을 시험용 포털에서 학생이 누르는 차례대로 돌리고, 걸음마다 화면 글과 사진을 남긴다(키 없음 · 저장된 답).

쓰는 법: PORTAL=<시험용 포털 폴더> OUT=<결과 폴더> PYTHONUTF8=1 <py> 그림돌리기.py <걸음 이름 …>   걸음은 맨 아래 WALKS
그림은 9 ~ 11회차 세션이 bpmn.io에서 학생처럼 눌러 그린 파일(그림/), 단계마다 고를 값은 고를것.json(옛 id로 적혀 있어 as_student가 이 그림의 id로 바꾼다)이다.
화면을 누르는 함수는 시험용 포털 폴더의 class_round.py 것을 그대로 쓴다. 여기 있는 것은 그 함수가 모르는 칸(시간 · 하루 단위 시계, 금액 갈림, 메일 · 제목 · 내용)뿐이다.
"""
import json
import os
import re
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
COPY = Path(os.environ.get("PORTAL") or next(p for p in HERE.parents if (p / "compose.yaml").is_file()))
DRAW = HERE / "그림"
sys.path.insert(0, str(COPY / "workspace/개발/scripts"))
import class_round as c  # noqa: E402

PICKS = {k: v["단계에서 고를 것(mapping)"] for k, v in json.loads((HERE / "고를것.json").read_text(encoding="utf-8")).items()}
NAMES = {k: v["id 이름"] for k, v in json.loads((HERE / "고를것.json").read_text(encoding="utf-8")).items()}
SPAN = {"M": "m", "H": "h", "D": "d"}
STUDENT = {f"{name}.bpmn": DRAW / f"{name}.bpmn" for name in ("쿨러경보", "쿨러경보_2", "정기정비", "예비품구매", "예비품구매_2", "교대인수인계")}
MINE = {"on": False}


def source(file):
    """그림 파일의 글: 만든 그림(그림/) 또는 학생이 눌러 그린 그림(길뚫기/화면/)."""
    return (STUDENT[file] if MINE["on"] and file in STUDENT else DRAW / file).read_text(encoding="utf-8")


def as_student():
    """고를 값은 만든 그림의 id 로 적혀 있다 — 학생 그림의 id 로 바꾼다(요소는 이름과 종류로, 화살표는 양 끝의 이름으로 짝짓는다)."""
    sys.path[:0] = [str(COPY / "it/process"), str(COPY / "common")]
    from procsvc import bpmn_import as B
    MINE["on"] = True
    for file in STUDENT:
        g = B._Graph(B.parse_bpmn(source(file))); names, m = NAMES[file], PICKS[file]
        flat = lambda i: (g.nodes[i].get("name") or "").replace("\n", " ")                                       # noqa: E731
        def like(old):
            t = names[old]; clock = t.startswith("시계 ")
            return [i for i in g.nodes if flat(i) == (t[3:] if clock else t) and (g.nodes[i]["kind"] == "boundary") == clock]
        def spread(picks):      # 이름이 같은 요소가 둘이면(「하루」 시계) 고를 값도 같다 — 다르면 멈춘다
            out = {}
            for k, v in picks.items():
                if not like(k) or any(out.get(i, v) != v for i in like(k)):
                    sys.exit(f"{file}: 만든 그림의 {k}({names[k]})와 짝이 되는 요소가 {len(like(k))}개이거나 고를 값이 갈린다")
                out.update(dict.fromkeys(like(k), v))
            return out
        flows = {}
        for fid, cond in m["flows"].items():
            a, b = names[fid].split(" ")[1].split("→"); hit = [f["id"] for i in g.nodes for f in g.out.get(i, []) if f["source"] in like(a) and f["target"] in like(b)]
            if not hit:
                sys.exit(f"{file}: 화살표 {names[fid]} 의 짝이 없음")
            flows.update(dict.fromkeys(hit, cond))      # 이름이 같은 갈림이 둘인 그림(「승인?」)은 같은 곳으로 가는 화살표의 조건도 같다
        PICKS[file] = {**m, "tasks": spread(m["tasks"]), "timers": spread(m["timers"]), "flows": flows}
        PAIR[file] = {k: like(k)[0] for k in m["tasks"]}


PAIR = {}


def answer(r, sid, want, kinds):
    """class_round.flow_answer 와 같은 일을 하되, 이 그림들이 쓰는 칸까지 답한다."""
    body = r.page.locator("#flowStepBody")
    f = lambda key: body.locator(f"[data-f='{key}']")                     # noqa: E731

    def pick(key, value):
        f(key).wait_for(timeout=15_000)
        if f(key).input_value() != value:
            f(key).select_option(value)

    def fill(key, value):
        f(key).wait_for(state="attached", timeout=15_000)
        if not f(key).is_visible():
            c.open_fold(f(key).locator("xpath=ancestor::details[1]"))
        if f(key).input_value() != value:
            f(key).fill(value); f(key).blur(); r.page.wait_for_timeout(300)

    if sid in want["tasks"]:
        m = want["tasks"][sid]
        c.flow_choose_kind(r, m["part"], kinds[m["part"]])
        for key in ("role", "agent"):
            if m.get(key):
                pick(key, m[key])
        cfg = m.get("config") or {}
        if cfg.get("outcome"):
            pick("cfg.outcome", cfg["outcome"])
        for i, row in enumerate(cfg.get("notify") or []):
            if not f(f"cfg.notify.{i}.role").count():
                body.locator("[data-cfg-add='notify']").click()
            pick(f"cfg.notify.{i}.role", row["role"])
        for key in ("title", "summary"):
            if cfg.get(key):
                fill(f"cfg.{key}", cfg[key])
        for key, value in (cfg.get("mail") or {}).items():
            fill(f"cfg.mail.{key}", value)
    elif sid in want.get("timers", {}):
        n, u = re.fullmatch(r"PT?(\d+)([MHD])", want["timers"][sid]).groups()
        pick("timer.u", SPAN[u])
        fill("timer.n", n)
    elif body.locator("[data-road]").count():
        roads = {n: want["flows"][n] for n in body.locator("[data-road]").evaluate_all("ns => ns.map(n => n.dataset.road)")}
        var = next(x["var"] for x in roads.values() if x.get("var"))
        pick("fork.var", var)
        for fid, x in roads.items():
            if x.get("default"):
                pick(f"flow.{fid}.op" if f(f"flow.{fid}.op").count() else f"flow.{fid}.when", "else")
            elif isinstance(x["value"], (int, float)) and not isinstance(x["value"], bool):
                if f(f"flow.{fid}.when").count():
                    pick(f"flow.{fid}.when", "cond")
                pick(f"flow.{fid}.op", x["op"]); fill(f"flow.{fid}.val", str(x["value"]))
            else:
                pick(f"flow.{fid}.when", json.dumps(x["value"], ensure_ascii=False))
    else:
        f(f"start.kind.{want['start']['kind']}").check()
        for p in want["start"].get("patterns") or []:
            f(f"pattern.{p}").check()


c.flow_answer = answer


class Walk:
    """한 걸음의 기록: 글(기록.txt)과 사진(번호_이름.png)."""

    def __init__(self, r, name):
        self.r, self.dir, self.n = r, HERE / ("실행/실습그림_학생" if MINE["on"] else "실행/실습그림") / name, 0
        self.dir.mkdir(parents=True, exist_ok=True)
        for old in self.dir.glob("*"):
            old.unlink()
        self.log = (self.dir / "기록.txt").open("w", encoding="utf-8", newline="\n")

    def say(self, what, text=""):
        line = f"[{time.strftime('%H:%M:%S')}] {what}" + (f"\n    " + str(text).strip().replace("\n", "\n    ") if str(text).strip() else "")
        print(line[:1500], flush=True); self.log.write(line + "\n"); self.log.flush()

    def shot(self, name, tall=0):
        """tall = 아래로 긴 화면을 한 장에 담을 높이(px). 0이면 학생이 보는 크기 그대로."""
        self.n += 1
        p = self.dir / f"{self.n:02d}_{re.sub(r'[^0-9A-Za-z가-힣_-]+', '_', name)}.png"
        if tall:
            self.r.page.set_viewport_size({"width": 1440, "height": tall}); self.r.page.wait_for_timeout(700)
        self.r.page.screenshot(path=str(p))
        if tall:
            self.r.page.set_viewport_size({"width": 1440, "height": 900}); self.r.page.wait_for_timeout(300)
        return p.name


def bring(r, w, file, redraw=False):
    xml = source(file); did = re.search(r'<bpmn:process id="([^"]+)"', xml).group(1)
    if redraw:
        did = r.did if MINE["on"] else did      # 학생 그림의 고친 파일은 흐름 구분 이름이 앞 파일과 다르다 — 앞서 가져온 흐름의 그림으로 바꾼다
        c.flow_open(r, did)
    text, ok = c.import_flow(r, xml, file, redraw=redraw)
    if not ok and r.page.locator("#flowAsNew").count():      # 앞 그림 파일을 고쳐 그린 그림: 묻는 창에서 [새 흐름으로 가져오기]
        w.say("묻는 창", text); w.shot(f"묻는_창_{file[:-5]}")
        r.page.locator("#flowAsNew").click(); r.page.wait_for_selector("#flowPlan .row"); r.page.wait_for_timeout(1500)
        did = r.page.locator("#flowList [data-open][aria-current='true']").first.get_attribute("data-open"); text, ok = f"새 흐름으로 가져옴({did})\n" + c.txt(r, "#flowNote"), True
    r.did = did
    w.say(f"{file} {'고친 그림으로 ' if redraw else ''}가져오기: {'됨' if ok else '안 됨'}", text)
    w.say("정할 것 줄", "\n".join(f"{x['state']:5} {x['title']} — {x['sub'].strip()}" for x in c.flow_rows(r)) if ok else "")
    w.shot(f"가져온_뒤_{file[:-5]}")
    return did, ok


def settle(r, w, file):
    """남은 단계를 모두 정하고 상태를 적는다. 다 정해졌으면 참."""
    if r.page.locator("#flowHead #flowNext").count():
        c.flow_fill(r, PICKS[file])
    ready, left = c.flow_state(r)
    w.say("고칠 곳 없음" if ready else "고칠 곳 남음", "\n".join(left))
    w.say("정한 뒤 줄", "\n".join(f"{x['state']:5} {x['title']} — {x['sub'].strip()}" for x in c.flow_rows(r)))
    w.shot(f"다_정한_뒤_{file[:-5]}", tall=1700)
    return ready


def publish(r, w, reason):
    """[판본 n 등록] → [판본 n 배포]. 배포한 판본."""
    if r.page.locator("#flowHead #flowRegister").count():
        ok, text, version = c.flow_register(r)
        w.say(f"등록: {'됨' if ok else '안 됨'}", text); w.shot("등록한_뒤")
        if not ok:
            return None
    go = r.page.locator("#flowHead #flowDeployGo")
    if not r.wait(15, lambda: go.count(), every=0.3):
        w.say("배포 단추가 없음(이미 배포된 판본일 수 있음)", c.txt(r, "#flowHead")); return "그대로"
    go.click(); r.page.wait_for_selector("#flowDeploy[open] #flowDeployDo"); r.page.wait_for_timeout(1200); w.shot("배포_창")
    got = c.flow_deploy_window(r, reason)
    w.say(f"배포: {'됨' if got['ok'] else '안 됨'}", f"창의 말: {got['effects']}\n사유 없이 누르면: {got['refused']}\n끝난 글: {got['text']}"); w.shot("배포한_뒤")
    return got["ok"]


def steps_of(view):
    rows = sorted(view["workitems"], key=lambda x: str(x.get("start_date") or ""))
    return " · ".join(f"{x['activity_name']}({x['status']})" for x in rows)


def drawn_end(r, w, name):
    """끝난 건의 [흐름 그림]에 닿은 끝이 보이는지, [전체 흐름]을 한 번 눌러 전체가 보이는지."""
    r.page.locator("#instDetail").get_by_text("흐름 그림", exact=True).first.click(); r.page.wait_for_timeout(2500); w.shot(f"{name}_흐름그림")
    r.page.locator("#instDetail [data-flow-all]").first.click(); r.page.wait_for_selector("dialog.flow-dialog .djs-shape"); r.page.wait_for_timeout(1500); w.shot(f"{name}_전체흐름")
    r.page.locator("dialog.flow-dialog [data-fd-close]").click(); r.page.wait_for_timeout(500)
    r.page.locator("#instDetail").get_by_text("목록", exact=True).first.click(); r.page.wait_for_timeout(500)


def show_end(r, w, pid, name):
    view = c.view_of(r, pid); v = c.vars_of(view["instance"])
    c.select_instance(r, pid); r.page.wait_for_timeout(2500)
    w.say(f"{name}: 끝 상태 {view['instance']['status']} · 끝 이름 {view['instance'].get('end_event')} · 보고 {json.dumps(v.get('result_report'), ensure_ascii=False)[:900]}")
    w.say("단계", steps_of(view))
    w.say("한 건 화면의 글", c.txt(r, "#instDetail", 5000)[:3500])
    w.shot(f"{name}_끝"); w.shot(f"{name}_끝_길게", tall=2000)
    if MINE["on"]:
        drawn_end(r, w, name)
    return view, v


def approval_view(r, w, pid, step, name, timeout=c.SECONDS["agent"]):
    state, why, view = c.wait_step(r, pid, step, timeout)
    w.say(f"{name}: 「{step}」 차례 {state}", why)
    if state != "ready":
        c.select_instance(r, pid); r.page.wait_for_timeout(2000); w.say("단계", steps_of(view)); w.say("화면", c.txt(r, "#instDetail", 5000)[:2500]); w.shot(f"{name}_막힘", tall=1600)
        return None
    task = c.item_named(view, step)
    c.open_task(r, pid, task["id"])
    w.say("승인 화면의 글", c.txt(r, "#todoPanel", 5000)[:2500]); w.shot(f"{name}_승인화면"); w.shot(f"{name}_승인화면_길게", tall=1900)
    return task


def notices(r, w, name):
    r.page.locator("#bell, [data-bell], button[aria-label*='알림']").first.click(); r.page.wait_for_timeout(1200)
    w.shot(f"{name}_알림"); r.page.keyboard.press("Escape"); r.page.wait_for_timeout(300)


def sources(r, w, name):
    """「지식 › 데이터 원천」을 연다."""
    tab = r.page.evaluate("() => [...document.querySelectorAll('#menuList a[data-tab]')].filter(a => a.textContent.includes('데이터 원천')).map(a => a.dataset.tab)[0] || null")
    if not tab:
        w.say("메뉴에 「데이터 원천」이 없음", c.txt(r, "#menuList")); return
    r.tab(tab); r.page.wait_for_timeout(3000)
    w.say(f"데이터 원천({tab}) 화면", c.txt(r, f"#view-{tab}", 5000)[:2500]); w.shot(f"{name}_데이터원천", tall=1700)


def biz_open(r, w, asset, label):
    known = c.instance_ids(r)
    msg = c.unit_button(r, asset, "biz-start"); w.say(f"{asset} [시작] 단추", msg); w.shot(f"{label}_시작_누름")
    inst = c.new_instance(r, known, None, 60)
    if not inst:
        w.say(f"{label}: 처리 건이 열리지 않음"); return None
    w.say(f"{label}: 처리 건 열림 — 흐름 {inst['proc_def_id']} 판본 {inst.get('proc_def_version')}")
    return inst["proc_inst_id"]


def biz_reset(r, w, asset):
    w.say(f"{asset} [업무 데이터 초기화]", c.unit_button(r, asset, "biz-reset"))


def mails(r, w, addr):
    got = c.mail(r, addr); w.say(f"메일함 {addr} {len(got)}통")
    for m in got[:3]:
        full = r.get(f"{r.inbucket}/api/v1/message/{m['ID']}") if m.get("ID") else m
        w.say(f"메일 제목: {m.get('Subject')} · {m.get('Created')}", (full.get("Text") or "")[:1200])


# ---------------------------------------------------------------- 걸음
def s9_1(r, w):
    """가져와 정하기 → 등록 전에 승인을 건너뛴 그림으로 막히는지 → 되돌리면 풀리는지."""
    did, ok = bring(r, w, "쿨러경보.bpmn")
    if not ok or not settle(r, w, "쿨러경보.bpmn"):
        return
    before = r.get(f"{r.process}/api/flows/{did}")["mapping"]
    bring(r, w, "쿨러경보_승인건너뜀.bpmn", redraw=True)
    ready, left = c.flow_state(r)
    w.say(f"승인을 건너뛴 그림: {'막히지 않음' if ready else '막힘'}", "\n".join(left)); w.say("화면의 「그림에서 고칠 곳」", c.txt(r, "#flowFix", 2000)); w.say("머리", c.txt(r, "#flowHead"))
    w.shot("승인건너뜀_막힘"); w.shot("승인건너뜀_막힘_길게", tall=1700)
    after = r.get(f"{r.process}/api/flows/{did}")["mapping"]
    w.say("정해 둔 단계가 그대로 남았나", before["tasks"] == after["tasks"] and before["timers"] == after["timers"] and before["flows"] == {k: v for k, v in after["flows"].items() if k in before["flows"]})
    bring(r, w, "쿨러경보.bpmn", redraw=True)
    ready, left = c.flow_state(r)
    w.say("원래 그림을 다시 넣으면: " + ("풀림" if ready else "아직 막힘"), "\n".join(left)); w.shot("원래그림_다시")


def cool_case(r, w, name):
    if not c.ensure_idle(r):
        w.say("1호기가 대기 상태로 돌아오지 않음"); return None
    pid, msg = c.degrade(r); w.say("[쿨러 열화 주입]", msg); w.shot(f"{name}_주입")
    if not pid:
        w.say("처리 건이 열리지 않음"); return None
    inst = c.view_of(r, pid)["instance"]; w.say(f"처리 건: 흐름 {inst['proc_def_id']} 판본 {inst.get('proc_def_version')}")
    if not approval_view(r, w, pid, "운전원 승인", name):
        return pid
    late = r.wait(180, lambda: c.item_named(c.view_of(r, pid), "생산관리자에게 알림").get("status") == "DONE", every=3)
    view = c.view_of(r, pid)
    w.say(f"1분 뒤 알림: {'감' if late else '안 감'} · 승인은 {c.item_named(view, '운전원 승인').get('status')}")
    c.open_task(r, pid, c.item_named(view, "운전원 승인")["id"]); w.shot(f"{name}_늦은_뒤_승인화면", tall=1600); notices(r, w, name)
    done, said = c.card_decide(r, pid, c.item_named(view, "운전원 승인"), approve=True); w.say(f"[승인]: {'됨' if done else '안 됨'}", said)
    c.wait_end(r, pid, 600); show_end(r, w, pid, name)
    return pid


def s9_3(r, w):
    c.flow_open(r, getattr(r, "did", "Process_cool"))
    if not publish(r, w, "내가 그린 순서로 받으려고"):
        return
    w.pid = cool_case(r, w, "판본1")


def s9_0(r, w):
    """첫 쿨러 그림을 가져와 정하기만 한다(9-4 · 9-5 가 이 흐름의 그림을 고친 파일로 바꾼다)."""
    bring(r, w, "쿨러경보.bpmn"); settle(r, w, "쿨러경보.bpmn")


def s9_4(r, w):
    did, ok = bring(r, w, "쿨러경보_2.bpmn", redraw=True)
    if not ok or not settle(r, w, "쿨러경보_2.bpmn") or not publish(r, w, "명령 뒤에 정말 식었는지 보려고"):
        return
    w.say("[쿨러 복구]", c.restore_and_close(r, None)); w.shot("쿨러_복구")
    pid = cool_case(r, w, "판본2")
    c.restore_and_close(r, pid)
    c.flow_open(r, did); got = c.flow_withdraw(r, "실습을 마쳐 원래 흐름으로 돌려놓음")
    w.say(f"[경보에서 내리기]: {'됨' if got['ok'] else '안 됨'}", got["text"]); w.shot("경보에서_내린_뒤")


def try_fan(r, w, fan, name):
    """승인 카드의 「조치 값 조정 · 미리 보기」에서 팬 값을 바꾸고 [미리 보기]까지 — 승인은 하지 않는다."""
    c.open_fold(r.page.locator("#tdFan").locator("xpath=ancestor::details[1]"))
    r.page.eval_on_selector("#tdFan", "(e, v) => { e.value = v; e.dispatchEvent(new Event('input', {bubbles: true})); e.dispatchEvent(new Event('change', {bubbles: true})); }", str(fan))
    r.page.wait_for_timeout(800); r.page.click("#tdPreview")
    r.wait(60, lambda: r.page.locator("#tdReviewed b").count() > 0 or bool(c.panel_msg(r)), every=1); r.page.wait_for_timeout(1000)
    w.say(f"팬 {fan} % [미리 보기] 뒤 승인 카드의 글", c.txt(r, "#todoPanel", 5000)[:2600]); w.shot(f"{name}_팬{fan}_미리보기", tall=1700)


def close_stuck(r, w):
    """앞의 시험(두 번째 보완 요청)이 멈춰 둔 1호기 교대 건을 닫는다 — 남아 있으면 1호기가 비기를 5분씩 기다린다."""
    for i in c.running_on(r, "HYD-01"):
        wi = next((x for x in c.view_of(r, i["proc_inst_id"])["workitems"] if x["status"] in ("PENDING", "IN_PROGRESS")), None)
        if wi and wi["status"] == "IN_PROGRESS" and "검토" in wi["activity_name"]:              # 사람 차례에서 기다리는 교대 건은 반려로 끝낸다
            w.say(f"기다리던 건을 반려로 끝냄: {i['proc_inst_name']}", c.h_submit(r, i["proc_inst_id"], wi, dict(sender_decision="reject", sender_notes="시험이 남긴 건이라 끝냅니다")))
        else:
            w.say(f"멈춘 건 닫음: {i['proc_inst_name']}", wi and c.close_step(r, i["proc_inst_id"], wi["id"], "시험이 남긴 건이라 닫습니다"))


def s9_5(r, w):
    """고친 그림(새 그림 · 설비보전팀장 알림)에서 팬 70 %로 바꿔 승인하면 「미달」로 끝나고 설비보전팀장에게 알리는가."""
    did, ok = bring(r, w, "쿨러경보_2.bpmn", redraw=True)
    if ok:
        x = PAIR.get("쿨러경보_2.bpmn", {}).get("x", "x"); c.flow_step(r, x); answer(r, x, PICKS["쿨러경보_2.bpmn"], c.flow_kinds(r)); w.shot("미달보고_알릴사람", tall=1300); c.flow_step_close(r)      # 새로 더한 것: 미달 보고를 설비보전팀장에게도
    if not ok or not settle(r, w, "쿨러경보_2.bpmn") or not publish(r, w, "안 식는 경우도 보려고"):
        return
    close_stuck(r, w)
    if not c.ensure_idle(r):
        w.say("1호기가 대기 상태로 돌아오지 않음"); return
    w.say("[쿨러 복구]", c.restore_and_close(r, None)); w.shot("복구한_뒤_설비카드")
    pid, msg = c.degrade(r); w.say("[쿨러 열화 주입]", msg); t0 = time.monotonic()
    task = pid and approval_view(r, w, pid, "운전원 승인", "미달")
    if not task:
        return
    r.page.click("#tdMore"); r.page.wait_for_timeout(1000); w.say("[다른 안 고르기] 뒤", c.txt(r, "#todoPanel", 5000)[:2600]); w.shot("다른안_고르기", tall=1700)
    for fan in (85, 70):                                                # 85 %는 예측만 본다 — 70 %로 승인한다
        try_fan(r, w, fan, "미달")
    go, reason = r.page.locator("#tdGo"), r.page.locator("#tdReason")
    w.say(f"사유 칸 {'있음' if reason.count() else '없음'} · 사유 없이 [승인] {'꺼짐' if go.is_disabled() else '켜짐'}", c.panel_msg(r))
    if go.is_enabled():
        go.click(); r.page.wait_for_timeout(2500)
        w.say("사유 없이 [승인]을 누른 뒤", c.panel_msg(r) or c.item_named(c.view_of(r, pid), "운전원 승인").get("status")); w.shot("사유없이_승인_누름")
    if c.item_named(c.view_of(r, pid), "운전원 승인").get("status") == "IN_PROGRESS":
        reason.fill("전기를 아끼려고 70 %로만 올립니다"); r.page.wait_for_timeout(600); w.shot("사유_적음"); go.click()
    c.wait_end(r, pid, 600); w.say(f"주입에서 끝까지 {time.monotonic() - t0:.0f}초(승인 화면을 읽고 누른 시간이 들어 있음)"); view, _ = show_end(r, w, pid, "미달"); notices(r, w, "미달")
    w.say("단계마다 시각", "\n".join(f"{x['activity_name']}: {str(x.get('start_date'))[11:19]} → {str(x.get('end_date'))[11:19]}" for x in sorted(view["workitems"], key=lambda x: str(x.get("start_date")))))
    w.say("[쿨러 복구]", c.restore_and_close(r, pid))
    c.flow_open(r, did); w.say("[경보에서 내리기]", c.flow_withdraw(r, "실습을 마쳐 원래 흐름으로 돌려놓음")["text"])


def s10_5(r, w):
    biz_reset(r, w, "HYD-02")
    did, ok = bring(r, w, "정기정비.bpmn")
    if not ok or not settle(r, w, "정기정비.bpmn") or not publish(r, w, "내가 그린 정기 정비로 받으려고"):
        return
    sources(r, w, "승인_전")
    pid = biz_open(r, w, "HYD-02", "반려할_건")
    if not pid or not (task := approval_view(r, w, pid, "설비보전팀장 승인", "반려할_건")):
        return
    done, said = c.card_decide(r, pid, task, approve=False, reason="이번 주는 생산이 밀려 세울 수 없습니다"); w.say(f"[반려]: {'됨' if done else '안 됨'}", said)
    c.wait_end(r, pid, 300); show_end(r, w, pid, "반려"); notices(r, w, "반려")
    w.say("반려한 뒤 2호기 표시", c.biz_chip(r, "HYD-02")); w.shot("반려_뒤_설비카드")
    start = r.page.locator("#units .unit[data-asset='HYD-02'] button[data-act='biz-start']").first
    if start.get_attribute("aria-disabled") == "true":
        w.say("반려 뒤 [시작]이 꺼져 있음", start.get_attribute("data-tooltip")); biz_reset(r, w, "HYD-02")
    pid = biz_open(r, w, "HYD-02", "승인할_건")
    if not pid or not (task := approval_view(r, w, pid, "설비보전팀장 승인", "승인할_건")):
        return
    done, said = c.card_decide(r, pid, task, approve=True); w.say(f"[승인]: {'됨' if done else '안 됨'}", said)
    c.wait_end(r, pid, 300); _, v = show_end(r, w, pid, "승인"); w.say("정비 요청 값", json.dumps(v.get("work_order"), ensure_ascii=False)[:1500])
    mails(r, w, "production@hyd.local"); sources(r, w, "승인_뒤")


def buy(r, w, name, *, option=None, late=False, manager=None):
    """3호기 구매 한 건: 추천대로(또는 option) 승인 → 끝까지. late = 승인하고 바로 [공급사 납기 지연]. manager = 구매팀장이 할 일(반려 사유)."""
    biz_reset(r, w, "HYD-03")
    pid = biz_open(r, w, "HYD-03", name)
    if not pid or not (task := approval_view(r, w, pid, "구매 담당 승인", name)):
        return None
    dec = c.decision_of(r, c.view_of(r, pid))
    w.say("안들", "\n".join(f"{'★' if o['id'] == dec.get('recommended') else ' '} {o['id']} {o.get('name')} · 실행 {o.get('feasible')} · {json.dumps((o.get('economicComparison') or {}), ensure_ascii=False)[:260]}" for o in dec.get("options") or []))
    if option:
        want = next((o for o in dec["options"] if (o.get("economicComparison") or {}).get("supplier") == option), None)
        if not want:
            w.say(f"「{option}」 안을 찾지 못함"); return pid
        done, said = c.card_choose(r, pid, task, option=want["id"], reason="가격이 더 싸서 이쪽으로 삽니다")
    else:
        done, said = c.card_decide(r, pid, task, approve=True)
    w.say(f"[승인]{' ' + option if option else ''}: {'됨' if done else '안 됨'}", said)
    if not manager and c.wait_step(r, pid, "구매팀장 승인", 25)[0] == "ready":      # 판본 2: 300만 원이 넘으면 구매팀장도 승인해야 발주가 나간다
        w.say("구매팀장 [승인]", c.card_decide(r, pid, c.item_named(c.view_of(r, pid), "구매팀장 승인"), approve=True))
    if late:
        btn = r.page.locator("#units .unit[data-asset='HYD-03'] button[data-act='biz-event']").first
        r.tab("scenario"); on = r.wait(50, lambda: btn.count() and btn.get_attribute("aria-disabled") != "true", every=1)
        w.say(f"[공급사 납기 지연] 단추 {'켜짐' if on else '꺼짐'}", btn.get_attribute("data-tooltip")); btn.click(); r.page.wait_for_timeout(2500)
        w.say("누른 뒤", r.page.locator("#scenarioMsg").inner_text()); w.shot(f"{name}_납기지연_누름")
    if manager:
        got = approval_view(r, w, pid, "구매팀장 승인", f"{name}_팀장", timeout=60)
        if got:
            done, said = c.card_decide(r, pid, got, approve=False, reason=manager); w.say(f"구매팀장 [반려]: {'됨' if done else '안 됨'}", said)
    c.wait_end(r, pid, 420); _, v = show_end(r, w, pid, name)
    w.say("값", json.dumps({k: v.get(k) for k in ("approved_amount", "received", "purchase_order", "goods_receipt", "chosen_option")}, ensure_ascii=False)[:1800])
    return pid


def s10_6(r, w):
    did, ok = bring(r, w, "예비품구매.bpmn")
    if not ok or not settle(r, w, "예비품구매.bpmn") or not publish(r, w, "내가 그린 예비품 구매로 받으려고"):
        return
    buy(r, w, "추천대로"); sources(r, w, "입고_뒤")
    buy(r, w, "납기지연", late=True); sources(r, w, "지연_뒤")


def s10_7(r, w):
    did, ok = bring(r, w, "예비품구매_2.bpmn", redraw=True)
    if not ok or not settle(r, w, "예비품구매_2.bpmn") or not publish(r, w, "300만 원이 넘으면 구매팀장도 보게 하려고"):
        return
    buy(r, w, "팀장반려", manager="이번 달 예산을 넘습니다")
    buy(r, w, "A공급사", option="sup:a")


def s11(r, w):
    """내 에이전트를 붙인 교대 그림: 메모 셋을 적어 시작 → 넘긴다 → 돌려보낸다 → 다시 넘긴다 → 이어받는다."""
    mine = next((a for a in c.agents(r) if str(a.get("name")).startswith("교대 인수인계 my_shift_handover")), None)
    w.say("붙일 내 에이전트", mine and mine["name"])
    PICKS["교대인수인계.bpmn"]["tasks"][PAIR.get("교대인수인계.bpmn", {}).get("t", "t")]["agent"] = mine["id"]
    did, ok = bring(r, w, "교대인수인계.bpmn")
    if not ok or not settle(r, w, "교대인수인계.bpmn"):
        return
    ok, text, version = c.flow_register(r); w.say(f"등록: {'됨' if ok else '안 됨'}", text); w.shot("등록한_뒤")
    known = c.instance_ids(r)
    r.page.click("#flowHead #flowStartOpen"); r.page.wait_for_timeout(2500); w.shot("시작_창"); r.page.keyboard.press("Escape"); r.page.wait_for_timeout(500)
    c.handover_start(r, version, "2호기 정비 날 잡혔다고 들음\nA정밀에 시킨 씰 키트 일곱 개 다 들어왔다고 들음\n2호기 앞에 쌓아 둔 상자는 치워 놨다고 들음")
    inst = c.new_instance(r, known, did, 30); pid = inst["proc_inst_id"]
    # 적는 글은 11회차 대본 03_2의 것(uc0402 · uc0506 · uc0601 · uc0702)
    said = {(1, "넘기는 사람 검토"): dict(sender_decision="approve", sender_notes="상자는 저도 말로만 들었고 직접 보지는 못했습니다"),
            (1, "받는 사람 확인"): dict(receiver_decision="revise", receiver_notes="2호기를 몇 시간 동안 세우는지 찾아봐 주세요."),
            (2, "넘기는 사람 검토"): dict(sender_decision="approve", sender_notes="다시 찾아본 내용을 확인했습니다"),
            (2, "받는 사람 확인"): dict(receiver_decision="confirm", receiver_notes="상자는 제가 2호기 앞에 가서 직접 보겠습니다. 볼 때까지 2호기에는 손대지 않겠습니다.", communication_only=True)}
    for n in (1, 2):
        for step in ("넘기는 사람 검토", "받는 사람 확인"):
            task = approval_view(r, w, pid, step, f"{n}번째_{step}", timeout=300)
            if not task:
                return
            memo = r.page.locator("#todoPanel").evaluate("p => [...p.querySelectorAll('.rd-sec')].filter(s => s.textContent.includes('작업 메모')).map(s => [...s.querySelectorAll('.rd-lines li')].map(x => x.innerText))")
            w.say("작업 메모가 나뉘어 보이는 줄", json.dumps(memo, ensure_ascii=False)) if n == 1 else None
            w.say(f"{n}번째 {step} 제출", c.h_submit(r, pid, task, said[(n, step)]))
            r.wait(120, lambda: any(x["status"] == "IN_PROGRESS" and x["id"] != task["id"] for x in c.view_of(r, pid)["workitems"]) or c.view_of(r, pid)["instance"]["status"] != "RUNNING", every=2)
    c.wait_end(r, pid, 60); show_end(r, w, pid, "교대")


def tables(r, w, name):
    """「지식 › 데이터 원천」에서 정비가 부품을 잡아 두는 표 둘을 연다."""
    sources(r, w, name)
    for t in ("예비품 재고", "정비 부품 예약"):
        r.page.locator("#view-fabric").get_by_text(t, exact=True).first.click(); r.page.wait_for_timeout(2500)
        w.say(f"표 「{t}」", c.txt(r, "#view-fabric", 5000)[-1800:]); w.shot(f"{name}_{t}", tall=1300)


def s10_5b(r, w):
    """2호기: 승인 앞뒤의 예비품 재고와 정비 부품 예약, 반려한 건의 새 화면."""
    biz_reset(r, w, "HYD-02"); tables(r, w, "승인_전")
    for approve, name in ((False, "반려"), (True, "승인")):
        pid = biz_open(r, w, "HYD-02", name)
        if not pid or not (task := approval_view(r, w, pid, "설비보전팀장 승인", name)):
            return
        done, said = c.card_decide(r, pid, task, approve=approve, reason="" if approve else "이번 주는 생산이 밀려 세울 수 없습니다"); w.say(f"[{name}]: {'됨' if done else '안 됨'}", said)
        c.wait_end(r, pid, 300); show_end(r, w, pid, name)
    tables(r, w, "승인_뒤")


def s10_7b(r, w):
    """승인 앞에서 멈춘 3호기 건을 A공급사로 승인 → 구매팀장을 안 거치는지 → 검수에서 모자라면 「부족 종결」."""
    left = c.running_on(r, "HYD-03")
    for i in left:
        task = c.item_named(c.view_of(r, i["proc_inst_id"]), "구매 담당 승인")
        w.say("멈춰 있던 건을 반려로 닫음", c.card_decide(r, i["proc_inst_id"], task, approve=False, reason="다시 시작합니다")); c.wait_end(r, i["proc_inst_id"], 120)
    buy(r, w, "A공급사", option="sup:a")


def s11_rec(r, w):
    """10회차를 마친 상태의 업무 시스템 기록 · 데이터 원천(교대 메모를 손으로 확인하는 화면)."""
    r.tab("process"); r.page.wait_for_timeout(3000)
    for name in ("거래 기록", "지금 기록"):
        r.page.locator("#bzTabs button, #bzTabs a").filter(has_text=name).first.click(); r.page.wait_for_timeout(2000)
        w.say(f"업무 시스템 기록 › {name}", c.txt(r, "#view-process", 5000)[:3500]); w.shot(f"업무기록_{name}"); w.shot(f"업무기록_{name}_길게", tall=2200)
    r.page.locator("#bzTabs button, #bzTabs a").filter(has_text="거래 기록").first.click(); r.page.wait_for_timeout(1500)
    row = r.page.locator("#txList details.tx").filter(has_text="입고").first
    w.say("펼칠 입고 줄", row.locator(":scope > summary").inner_text()); c.open_fold(row); r.page.wait_for_timeout(1200)
    w.say("펼친 뒤", row.inner_text()[:2500]); row.scroll_into_view_if_needed(); w.shot("거래기록_입고_펼침", tall=1500)
    tables(r, w, "10회차_마친뒤")


def s11_form(r, w):
    """스킬 만들기 · 새 에이전트 창, 문서 등록에서 HI-01을 고른 화면."""
    r.tab("agents"); r.page.locator('[data-ag-tab="skills"]').click(); r.page.locator("[data-new-skill]").click(); r.page.wait_for_timeout(1500)
    w.say("스킬 만들기 창", c.txt(r, "[data-ag-form]", 5000)); w.shot("스킬만들기"); w.shot("스킬만들기_길게", tall=1500)
    r.page.reload(); r.page.wait_for_timeout(2500)
    r.tab("agents"); r.page.locator('[data-ag-tab="agents"]').click(); r.page.locator("[data-new-agent]").click(); r.page.wait_for_timeout(1500)
    w.say("새 에이전트 창", c.txt(r, "[data-ag-form]", 5000)); w.shot("새에이전트"); w.shot("새에이전트_길게", tall=2000)
    r.page.reload(); r.page.wait_for_timeout(2500)
    w.say("HI-01을 고른 뒤", c.preview_file(r, "HI-01")); w.shot("문서등록_HI01"); w.shot("문서등록_HI01_길게", tall=1700)


def s10_6b(r, w):
    """납기가 늦어 「지연」으로 끝난 뒤에도 주문이 열려 있는지(초기화하기 전에 업무 시스템 기록을 본다)."""
    for i in c.running_on(r, "HYD-03"):                                  # 앞 걸음이 구매팀장 승인 앞에서 멈춘 건
        for step in ("구매 담당 승인", "구매팀장 승인"):
            if (t := c.item_named(c.view_of(r, i["proc_inst_id"]), step)).get("status") == "IN_PROGRESS":
                w.say(f"멈춰 있던 건을 「{step}」에서 반려로 닫음", c.card_decide(r, i["proc_inst_id"], t, approve=False, reason="다시 시작합니다")); c.wait_end(r, i["proc_inst_id"], 120)
    buy(r, w, "납기지연", late=True)
    r.tab("process"); r.page.wait_for_timeout(3000); r.page.locator("#bzTabs button, #bzTabs a").filter(has_text="지금 기록").first.click(); r.page.wait_for_timeout(2000)
    w.say("업무 시스템 기록 › 지금 기록", c.txt(r, "#view-process", 5000)[-1500:]); w.shot("지연_뒤_지금기록", tall=2000)


def s10_bring(r, w):
    """정기 정비 파일을 고쳐 만든 예비품 구매 그림(학생이 bpmn.io에서 눌러 만든 파일)을 넣는다: 구분 이름을 안 적으면 묻는지, my_spare 를 적으면 따로 생기는지."""
    made = DRAW; page = r.page
    flows = lambda: {x["proc_def_id"]: (x.get("mapping") or {}).get("name") or x.get("name") for x in (r.get(r.process + "/api/flows") or {}).get("drafts", [])}
    text, ok = c.import_flow(r, (made / "정기정비.bpmn").read_text(encoding="utf-8"), "정기정비.bpmn"); w.say(f"정기정비 가져오기: {'됨' if ok else '안 됨'}", text)
    first = c.flow_rows(r); w.say("지금 흐름", json.dumps(flows(), ensure_ascii=False))
    text, ok = c.import_flow(r, (made / "예비품구매.bpmn").read_text(encoding="utf-8"), "예비품구매.bpmn"); w.say(f"구분 이름 없이 예비품구매 가져오기: {'됨(덮었다)' if ok else '묻는다'}", text); w.shot("묻는_창")
    page.locator("#flowImportCancel").click(); page.wait_for_timeout(600)
    r.tab("flows"); page.locator("#flowImportOpen").click(); page.wait_for_selector("#flowFile", state="attached")
    c.open_fold(page.locator("#flowId").locator("xpath=ancestor::details[1]")); page.fill("#flowId", "my_spare")
    page.set_input_files("#flowFile", files=[{"name": "예비품구매.bpmn", "mimeType": "application/xml", "buffer": (made / "예비품구매.bpmn").read_bytes()}]); w.shot("my_spare_적음"); page.click("#flowImport")
    page.wait_for_selector("#flowPlan .row", timeout=30_000); page.wait_for_timeout(1200); w.say("my_spare 로 가져온 뒤", c.txt(r, "#flowNote")); w.shot("my_spare_가져온_뒤", tall=1500)
    w.say("지금 흐름", json.dumps(flows(), ensure_ascii=False))
    kept = next((k for k in flows() if k.startswith("Process_11suerh")), None); c.flow_open(r, kept)
    w.say(f"먼저 넣은 정기 정비({kept})의 줄이 그대로인가: {'그대로' if [x['title'] for x in c.flow_rows(r)] == [x['title'] for x in first] else '바뀜'}", "\n".join(x["title"] for x in c.flow_rows(r))); w.shot("정기정비_그대로")


def s10_stock(r, w):
    """2호기 정비를 승인하기 전 예비품 재고 화면(현재고와 잡아 둔 수량) — 다 읽힌 뒤에 찍는다."""
    biz_reset(r, w, "HYD-02"); sources(r, w, "승인_전")
    r.page.locator("#view-fabric").get_by_text("예비품 재고", exact=True).first.click()
    ready = r.wait(40, lambda: "P-PMP-SEAL" in c.txt(r, "#view-fabric", 5000), every=1); r.page.wait_for_timeout(1500)
    w.say(f"예비품 재고({'다 읽힘' if ready else '아직 읽는 중'})", c.txt(r, "#view-fabric", 5000)[-1500:]); w.shot("승인_전_예비품_재고", tall=1500)


def s11_receipt(r, w):
    """11회차가 보는 A정밀 입고 줄(불량이 섞여 여섯 개만 들어온 건)을 펼친 화면."""
    r.tab("process"); r.page.wait_for_timeout(2500)
    if r.page.locator("#txList [data-tx-more]").count():
        r.page.locator("#txList [data-tx-more]").click(); r.page.wait_for_timeout(800)
    row = r.page.locator("#txList details.tx").filter(has_text="검수 1개 불합격").first
    w.say("펼칠 입고 줄", row.locator(":scope > summary").inner_text().replace("\n", " | ")); c.open_fold(row); r.page.wait_for_timeout(1200)
    w.say("펼친 뒤", row.inner_text()[:1800]); row.scroll_into_view_if_needed(); w.shot("A정밀_입고_펼침", tall=1300)


def s_look(r, w):
    """이번에 고친 자리를 눈으로 본다: 발주 메일의 「넣을 값」 · 옆 판이 열려 있을 때 뜨는 알림 · 업무 자료와 화면의 상태 이름."""
    page, file = r.page, "예비품구매.bpmn"
    bring(r, w, file); settle(r, w, file); po = next(k for k, v in PICKS[file]["tasks"].items() if v["part"] == "svc:erp-po")
    c.flow_step(r, po); fold = page.locator("#flowStep details.flow-mail"); fold.evaluate("d => { d.open = true; }"); page.wait_for_timeout(500)
    body = page.locator("#flowStep textarea[data-f$='mail.body']"); body.fill("")
    chips = fold.locator(".flow-insert [data-insert]"); w.say("발주 단계의 「넣을 값」 차례", " · ".join(chips.all_inner_texts()))
    for i in range(3):
        chips.nth(i).click(); page.wait_for_timeout(200)
    w.say("앞에서부터 세 개를 차례로 누르면", body.input_value()); chips.first.scroll_into_view_if_needed(); w.shot("발주_넣을값"); c.flow_step_close(r)
    file, kinds = "교대인수인계.bpmn", c.flow_kinds(r); bring(r, w, file); node = PAIR.get(file, {}).get("t", "t"); first = c.flow_rows(r)[0]["id"]
    c.flow_step(r, first); c.flow_answer(r, first, PICKS[file], kinds); c.flow_step_close(r); page.wait_for_timeout(500)
    c.flow_step(r, node); part = PICKS[file]["tasks"][node]["part"]; c.flow_choose_kind(r, part, kinds[part]); page.wait_for_timeout(900)
    seen = page.evaluate("() => [...document.querySelectorAll('.toast')].map(t => { const b = t.getBoundingClientRect(), at = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2); return [t.innerText.trim(), !!at && t.contains(at)]; })")
    w.say("옆 판이 열린 채 뜬 알림(글 · 맨 위에 보이는가)", json.dumps(seen, ensure_ascii=False)); w.shot("옆판_안의_알림"); c.flow_step_close(r)
    r.tab("process"); page.wait_for_timeout(2000); page.click("#bzTabs [data-bz-view='now']"); page.wait_for_timeout(1500)
    w.say("업무 시스템 기록 › 지금 기록", c.txt(r, "#sysBoards", 5000)[:2200]); w.shot("지금기록_상태", tall=1500)
    r.tab("fabric"); page.wait_for_timeout(2500); names = page.locator("#view-fabric").get_by_text("정비 요청", exact=True)
    if names.count():
        names.first.click(); r.wait(40, lambda: "WO-" in c.txt(r, "#view-fabric", 8000), every=1); page.wait_for_timeout(1000)
    w.say("데이터 원천 › 정비 요청 표에서 상태", " · ".join(sorted(set(re.findall(r"배정됨|접수됨|완료|취소", c.txt(r, "#view-fabric", 8000)))))); w.shot("데이터원천_정비요청", tall=1500)


WALKS = {"고친자리": s_look, "9-0": s9_0, "11-입고": s11_receipt, "10-가져오기": s10_bring, "10-재고": s10_stock, "10-6b": s10_6b, "11-기록": s11_rec, "11-창": s11_form, "10-5b": s10_5b, "10-7b": s10_7b, "11": s11, "9-5": s9_5, "9-1": s9_1, "9-3": s9_3, "9-4": s9_4, "10-5": s10_5, "10-6": s10_6, "10-7": s10_7}


def main(names):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_context(viewport={"width": 1440, "height": 900}, locale="ko-KR").new_page()
        page.set_default_timeout(20_000)
        r = c.Round(page, HERE / "실행/실습그림", {})
        mode = (r.get(r.worker + "/healthz") or {}).get("ai_mode")
        if "18088" not in r.portal or mode != "replay":
            sys.exit(f"시험용 포털(18088)의 키 없는 모드가 아님: {r.portal} {mode}")
        r.ai_mode = mode; r.open()
        for n in names:
            w = Walk(r, n); w.say(f"== {n} {(WALKS[n].__doc__ or '').strip()}")
            try:
                WALKS[n](r, w); w.say("걸음 끝")
            except Exception as e:                                       # 어디서 멈췄는지 화면과 함께 남기고 다음 걸음으로 간다
                w.say(f"멈춤: {type(e).__name__}: {e}", traceback.format_exc()[-1500:]); w.shot("멈춘_화면")
            log = r.logs.get("-")
            if log and (log.console_errors or log.failed_requests):
                w.say("브라우저 오류", json.dumps({"오류": log.console_errors[-8:], "실패한 요청": log.failed_requests[-8:]}, ensure_ascii=False, indent=1)); r.logs.clear()
        b.close()


if __name__ == "__main__":
    if not (os.environ.get("PORTAL") and os.environ.get("OUT")) or not sys.argv[1:] or [n for n in sys.argv[1:] if n not in WALKS]:
        sys.exit(f"{__doc__}\n걸음: {' '.join(WALKS)}")
    HERE = Path(os.environ["OUT"]); as_student()
    main(sys.argv[1:])
