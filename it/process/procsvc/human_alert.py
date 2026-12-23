"""B7 (확정 TODO B7) — 사람 입력 경보: 사람이 입력한 분석 결과를 센서 경보와 같은 계약의 경보로 만든다.

작동유 열화에는 실시간 센서가 없다(지식 `sym:oil-analysis-out-of-spec` note — 정기 오일 분석 결과를 사람이 입력한다).
그래서 "오일 분석 결과 입력"(설비 · 분석 항목 · 측정값 · 기준 이탈 여부 · 메모 · 입력자 — 등록된 사람 사용자)을 서버가 감지기 경보와 **같은 모양**
(`alertId · asset · pattern · severity · state=RAISE · t · evidence`, det/cep.py `_alert`)으로 만들고 출처를 표시해
(`source: "human_input"`, `enteredBy`) 기존 경보 경로(원천 접수 → `alert_policy` → `start_definition` → Incident)로 보낸다.

  - 기준 이탈이 아니면 경보를 만들지 않는다(사유를 돌려주고 감사만 남김). 지식의 패턴 검사(`pattern:oil-analysis -TESTS-> in:oil-analysis`
    `== true`)와 같은 조건이다.
  - 어느 흐름이 여는지는 정하지 않는다: 경보 정책(B4 `flow_deploy.route_definition`)이 정한다. OIL_ANALYSIS 를 받는 배포 흐름이 없으면
    기준 흐름의 `unsupported` → 사람 검토(alert_triage). 작동유 흐름은 학생이 만든다(정답을 박지 않음).
  - B3 흐름 가져오기의 "경보 시작" 패턴 목록에 이 패턴을 보탠다(`policy_patterns`). 회복 기준(재관측 기준)은 아래 계약 그대로.

사람 입력 패턴은 이 표에만 있다(흐름 정의 alertPolicy 에 들어갈 명시 계약). 표의 지식 id · 입력 변수는 시드
`it/neo4j/v2/instances.cypher`(이상 패턴 · 입력 절)의 것이다(workspace/개발/tests/test_human_alert.py 가 실제 시드 그래프와 대조한다).

같은 설비 · 같은 종류의 사람 입력 경보가 아직 처리 중이면(사건이 끝나지 않음) 새 입력은 거절한다(409) — 수업 버튼의 「진행 중이면 거절」과 같은
규칙. 두 사람이 같은 이상을 입력해 처리 건 · 사건이 둘 생기지 않게 한다.
"""
from __future__ import annotations

import math
import re
import secrets
from copy import deepcopy
from datetime import datetime, timezone

from hydcommon import topics
from hydcommon.words import particle

HUMAN_SOURCE = "human_input"

# 사람 입력 경보 패턴 계약. items = 분석 항목(지식 sym:oil-analysis-out-of-spec 의 aliases · 교육용 매뉴얼 HM-9.1 표의 항목).
#   criterion = 그 항목이 기준을 벗어나는 때(입력 화면이 항목 옆에 보인다). 값은 지식 pattern:oil-analysis 의 기준(「TAN 2 이상 상승 · 수분 2,500 ppm 초과 · ISO 4406 2단계 악화 ·
#   점도 등급 이탈 중 하나」 — 감시 임계값 회사 설정값)에서 옮긴 것이고, 시험(test_human_alert.py)이 시드의 그 글과 대조한다. 지식에 없는 수(점도의 몇 %)는 지어내지 않고 note 로 없다고 말한다.
#     text = 기준, note = 고를 때 함께 볼 것. above = 측정값이 이 수를 넘으면 기준 이탈 · rise = 이만큼 올랐으면 기준 이탈(측정값 하나로는 오른 폭을 모른다) — 화면이 측정값과
#     사람이 고른 것이 어긋나는지 볼 때 쓴다. 없으면(청정도 · 점도) 측정값만으로 가를 수 없는 항목이다.
#   grade = 측정값이 수가 아니라 등급 코드인 항목(ISO 4406 「18/16/13」, NAS 1638 은 수 하나)의 예시 글.
# policy = 흐름 정의 alertPolicy.patterns 에 들어갈 회복 계약(alert_policy 머리말). 작동유에는 실시간 센서도 해제(CLEAR)를 내는 원천도 없어 시계열
#   회복 기준을 두지 않는다(전에는 계약을 채우려고 유온 TS1 < 55 를 넣었다 — 오일 상태와 무관). 이 경보로 여는 흐름에 효과 확인(재관측)을 두면 흐름
#   가져오기 사전 검사가 그 칸에서 까닭과 함께 막는다(bpmn_import.unobservable_patterns). 회복은 사람이 다시 분석해 확인한다.
PATTERNS: dict[str, dict] = {
    "OIL_ANALYSIS": {
        "name": "오일 분석 기준 이탈 (사람 입력)",
        "knowledge": {"pattern": "pattern:oil-analysis", "symptom": "sym:oil-analysis-out-of-spec", "input": "in:oil-analysis",
                      "variable": "oil_analysis_out_of_spec"},
        "severity": "warning",
        "items": [
            {"key": "tan", "text": "산가 TAN", "unit": "mgKOH/g",
             "criterion": {"text": "2 mgKOH/g 이상 올랐으면 기준 이탈", "note": "지난 분석의 산가와 비교해 고르세요.", "rise": 2}},
            {"key": "water", "text": "수분 함량", "unit": "ppm", "criterion": {"text": "2,500 ppm을 넘으면 기준 이탈", "above": 2500}},
            {"key": "cleanliness", "text": "청정도 (NAS · ISO 4406)", "unit": "등급", "grade": "18/16/13",
             "criterion": {"text": "ISO 4406 등급이 2단계 나빠졌으면 기준 이탈", "note": "지난 분석의 등급과 비교해 고르세요."}},
            {"key": "viscosity", "text": "점도 변화", "unit": "%",
             "criterion": {"text": "점도 등급을 벗어났으면 기준 이탈", "note": "몇 %부터인지는 지식에 없습니다. 분석 보고서의 판정을 보고 고르세요."}},
        ],
        "policy": {"requireClear": True},
    },
}


def policy_patterns() -> dict[str, dict]:
    """B3 가져오기의 경보 시작 패턴에 보탤 {패턴: 회복 기준} (흐름 정의 alertPolicy.patterns 모양)."""
    return {code: deepcopy(p["policy"]) for code, p in PATTERNS.items()}


def form() -> dict:
    """포털 입력 화면이 쓰는 칸 — 패턴 · 이름 · 분석 항목 · 설비."""
    return {"patterns": [{"code": code, "name": p["name"], "items": deepcopy(p["items"]), "knowledge": deepcopy(p["knowledge"])}
                         for code, p in PATTERNS.items()],
            "assets": list(topics.ASSETS)}


def _text(body: dict, key: str, label: str, limit: int, required: bool = True) -> str:
    v = body.get(key)
    if v is None or (isinstance(v, str) and not v.strip()):
        if required:
            raise ValueError(f"{label}{particle(label, '을')} 입력하세요 ({key})")
        return ""
    if not isinstance(v, str):
        raise ValueError(f"{label}{particle(label, '은')} 글이어야 합니다 ({key})")
    v = " ".join(v.split()) if key != "memo" else v.strip()
    if len(v) > limit:
        raise ValueError(f"{label}{particle(label, '은')} {limit}자 이내로 입력하세요 ({key})")
    return v


def entered_by(repo, tenant_id: str, body) -> dict:
    """입력자 = 등록된 사람 사용자 한 명(inbox.require_person — 아니면 PermissionError). 돌려줌 = {id, name}: 이름은 사용자 표에서 읽는다.
    요청이 적어 보낸 이름 · 역할은 받지 않는다 — 경보 근거(enteredBy)와 감사 기록에 확인하지 않은 글이 사람처럼 남지 않게."""
    from . import inbox
    by = body.get("by") if isinstance(body, dict) else None
    return {"id": inbox.require_person(repo, tenant_id, by)["id"], "name": inbox.person_name(repo, tenant_id, by)}


GRADE = re.compile(r"\d{1,2}(?:/\d{1,2}){0,2}")      # 청정도 등급: ISO 4406 「18/16/13」(두 자리 · 두 칸까지 허용) 또는 NAS 1638 의 수 하나


def _value(item: dict, value):
    """측정값: 수. 등급 코드로 적는 항목(grade)은 「18/16/13」 같은 글도 받는다. 비어 있으면 None."""
    if value is None:
        return None
    if isinstance(value, str) and item.get("grade"):
        code = value.replace(" ", "")
        if not GRADE.fullmatch(code):
            raise ValueError(f"{item['text']}의 측정값은 {item['grade']}처럼 등급으로 적으세요 (value)")
        return code
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("측정값은 숫자여야 합니다 (value)")
    return value


def build_alert(body: dict, entered: dict, now: datetime | None = None) -> tuple[dict | None, str]:
    """입력 하나 → (경보 또는 None, 사유). entered = 확인된 입력자 {id, name}(entered_by). 형식이 틀리면 ValueError(칸 이름 포함)."""
    if not isinstance(body, dict):
        raise ValueError("입력은 객체여야 합니다")
    code = _text(body, "pattern", "입력 종류", 64)
    spec = PATTERNS.get(code)
    if spec is None:
        raise ValueError(f"사람 입력 경보로 받지 않는 종류입니다: {code} (pattern)")
    asset = _text(body, "asset", "설비", 32)
    if asset not in topics.ASSETS:
        raise ValueError(f"오일 분석 입력은 가상 설비 {', '.join(topics.ASSETS)}만 받습니다(받은 값: {asset}). 내 설비의 경보는 그 시스템이 경보로 "
                         "보내거나, 그 시스템을 도구 서버로 연결해 다룹니다")
    item_key = _text(body, "item", "분석 항목", 32)
    item = next((i for i in spec["items"] if i["key"] == item_key), None)
    if item is None:
        raise ValueError(f"분석 항목 {item_key}{particle(item_key, '은')} 목록에 없습니다 (item — {', '.join(i['key'] for i in spec['items'])})")
    out_of_spec = body.get("out_of_spec")
    if type(out_of_spec) is not bool:
        raise ValueError("기준 이탈 여부를 예/아니요로 고르세요 (out_of_spec)")
    value = _value(item, body.get("value"))
    memo = _text(body, "memo", "메모", 2000, required=False)
    if not out_of_spec:
        # 서버는 측정값을 기준과 비교하지 않는다 — 기준 넷 가운데 셋이 지난 분석과 비교하는 것이라 값 하나로 가를 수 없고, 고르는 것은 사람이다(값과 어긋나 보이면 입력 화면이 보내기
        # 전에 한 번 묻는다). 「기준 안이라」고 하면 재어 본 것처럼 읽힌다
        return None, (f"{item['text']}의 「기준 이탈」을 「아니요」로 골라 경보를 만들지 않았습니다. 처리 건은 열리지 않습니다. 측정값이 기준을 "
                      "벗어났는지는 사람이 고릅니다")
    clock = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    t = clock.isoformat(timespec="milliseconds").replace("+00:00", "Z")
    alert_id = f"{asset}-{code}-H{clock.strftime('%Y%m%d%H%M%S')}-{secrets.token_hex(2)}"
    # criterion = 그 항목의 기준 글: 받는 사람이 경보 검토 카드에서 측정값과 기준을 함께 본다(taskDetail.js). 진단 도구가 AI 에게 주는 근거(agentsvc card.human_evidence)는 정한 칸만 옮겨 이 칸을 싣지 않는다
    evidence = {"item": item["key"], "item_name": item["text"], "unit": item["unit"], "out_of_spec": True,
                spec["knowledge"]["variable"]: True, "criterion": item["criterion"]["text"]}
    if value is not None:
        evidence["value"] = value
    if memo:
        evidence["memo"] = memo
    alert = {"alertId": alert_id, "asset": asset, "pattern": code, "severity": spec["severity"], "state": "RAISE", "t": t,
             "evidence": evidence, "source": HUMAN_SOURCE,
             "enteredBy": {"id": entered["id"], "name": entered["name"]}}
    return alert, f"{item['text']}의 「기준 이탈」을 「예」로 골라 경보를 보냈습니다"


def is_human_alert(alert) -> bool:
    return isinstance(alert, dict) and alert.get("source") == HUMAN_SOURCE and alert.get("pattern") in PATTERNS


def register(app, *, runtime_factory, admit, open_alerts=lambda: [], audit=lambda *a, **k: None):
    """API 3개. admit(alert) = 기존 경보 경로로 보내는 비동기 함수(main.py 가 원천 접수 경로로 준다).
    open_alerts() = 지금 사건이 있는 경보 목록[(alert, incident 상태)] — dmn-mcp diagnose 가 사람 입력 결과를 서버에서 읽는다."""
    import asyncio

    from fastapi import HTTPException

    def runtime():
        rt = runtime_factory()
        if rt is None:
            from .instances import NOT_READY      # 런타임 모듈 — 이 모듈이 먼저 읽혀도 순환 import 가 되지 않게 여기서
            raise HTTPException(503, NOT_READY)
        return rt

    @app.get("/api/human-alerts/form")
    def human_alert_form():
        """입력 칸: 사람 입력 패턴 · 분석 항목 · 설비."""
        return form()

    @app.post("/api/human-alerts")
    async def raise_human_alert(body: dict):
        """오일 분석 결과 입력 → 기준 이탈이면 센서 경보와 같은 경로(원천 접수 → 경보 정책 → 처리 건 · 사건), 아니면 경보 없음 + 사유."""
        rt = runtime()
        from .inbox import actor_or_400
        loop = asyncio.get_running_loop()
        actor_or_400(body.get("by") if isinstance(body, dict) else None)      # 입력자가 비어 있으면 400(담당자 정보 없음)
        try:
            entered = await loop.run_in_executor(None, entered_by, rt.repo, rt.tenant_id, body)
        except PermissionError as e:
            raise HTTPException(403, str(e)) from e
        except LookupError as e:                  # 사용자 표에 그 사람의 이름이 없다(좌표: 사람 id)
            raise HTTPException(409, str(e)) from e
        try:
            alert, reason = build_alert(body, entered)
        except ValueError as e:
            raise HTTPException(400, str(e)) from e
        if alert is not None:
            # 같은 설비 · 같은 종류의 사람 입력 경보로 연 처리 건이 아직 진행 중인가. 지금 그 경보를 받는 흐름의 건만 본다(takes_repeats) — 받는 흐름이 없어 사람 검토로
            # 간 건이 남아 있어도, 흐름을 배포한 뒤 다시 입력하면 그 흐름이 열린다(앞 건은 새 처리 건이 이어받는다)
            from . import engine
            policy = await loop.run_in_executor(None, rt.alert_policy, alert["pattern"])
            running = await loop.run_in_executor(None, lambda: rt.repo.list_instances("RUNNING", None, rt.tenant_id, asset=alert["asset"]))
            busy = next((i for i in running if is_human_alert(engine.variables(i).get("alert"))
                         and engine.variables(i)["alert"].get("pattern") == alert["pattern"] and rt.takes_repeats(i, policy["target"])), None)
            if busy is not None:
                from fastapi.responses import JSONResponse
                from .scenario_buttons import started_words
                when = started_words(busy)
                # 어느 건인지(시작한 때)를 말하고, 그 건을 칸으로 싣는다(instance · started_at) — 화면이 그 처리 건으로 바로 간다
                return JSONResponse(status_code=409, content={
                    "detail": f"{alert['asset']}의 {PATTERNS[alert['pattern']]['name']} 처리 건이 아직 진행 중입니다" + (f"({when})" if when else "")
                              + " — 같은 이상을 다시 입력하지 않습니다. 처리 건 화면에서 그 처리 건을 끝낸 뒤 새 결과를 입력하세요",
                    "instance": busy["proc_inst_id"],
                    "started_at": busy["start_date"].isoformat() if hasattr(busy.get("start_date"), "isoformat") else busy.get("start_date")})
        if alert is None:
            await loop.run_in_executor(None, lambda: audit(body.get("asset") or "-", entered["id"], "HUMAN_INPUT_IN_SPEC",
                                                           {"pattern": body.get("pattern"), "item": body.get("item"), "reason": reason}))
            return {"raised": False, "reason": reason}
        try:
            await admit(alert)
        except (ValueError, LookupError) as e:
            raise HTTPException(409, f"경보를 접수하지 못했습니다: {e}") from e
        except TimeoutError as e:
            raise HTTPException(503, str(e)) from e
        target = policy["target"]
        inst = await loop.run_in_executor(None, rt.repo.find_event_instance, rt.tenant_id, target["definition"], alert["alertId"])
        try:
            name = (await loop.run_in_executor(None, rt.definition_for, {"proc_def_id": target["definition"], "proc_def_version": target["version"],
                                                                          "tenant_id": rt.tenant_id})).name
        except Exception:  # noqa: BLE001 — 이름은 표시용
            name = None
        from . import engine
        values = engine.variables(inst) if inst is not None else {}
        await loop.run_in_executor(None, lambda: audit(alert["asset"], alert["enteredBy"]["id"], "HUMAN_ALERT_RAISED",
                                                       {"alertId": alert["alertId"], "pattern": alert["pattern"], "route": policy["route"],
                                                        "definition": target}, incident=values.get("incident")))
        return {"raised": True, "reason": reason, "alert": alert,
                "route": policy["route"], "definition": dict(target, name=name),
                "route_text": ("이 경보를 받도록 배포된 흐름입니다" if policy["route"] == "response"
                               else "이 경보를 받는 흐름이 배포되어 있지 않아 사람이 검토합니다"),
                "instance": (inst or {}).get("proc_inst_id"), "incident": values.get("incident")}

    @app.get("/api/human-alerts/current")
    def current_human_alert(asset: str, pattern: str, alert_id: str | None = None):
        """사건이 열려 있는 사람 입력 경보(가장 최근) — 진단 도구가 사람이 입력한 결과를 근거로 읽는다. 없으면 404."""
        rows = [(a, state) for a, state in open_alerts() if is_human_alert(a) and a.get("asset") == asset and a.get("pattern") == pattern
                and (alert_id is None or a.get("alertId") == alert_id)]
        if not rows:
            raise HTTPException(404, f"{asset} 의 {pattern} 사람 입력 경보 중 처리 중인 것이 없습니다")
        alert, state = max(rows, key=lambda r: str(r[0].get("t") or ""))
        return {"alert": alert, "incident_state": state}
