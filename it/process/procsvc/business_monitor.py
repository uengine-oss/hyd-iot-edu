"""업무 경보 계약 — 업무 DB 의 값이 기준을 넘었다는 경보(시나리오 B · C)의 모양. 감지기(det)는 센서만 읽으므로 업무 조건은 여기서 정한다.
  * SPARE_BELOW_MIN (시나리오 C, ERP): 예비품 가용 재고(현재고 − 정비 예약 + 입고 예정) < 재주문점
  * PM_DUE          (시나리오 B, CMMS): 마지막 정기 정비 뒤 운전시간 ≥ 주기 − 사전 알림(2,000 − 50 h)

수업은 포털 [정기 정비 시작] · [예비품 구매 시작] 버튼(scenario_buttons)이 지금 업무 행 하나를 읽어 이 계약의 경보를 만든다(센서 경보 · 사람 입력 경보(B7)와
같은 모양 `alertId · asset · pattern · severity · state=RAISE · t · evidence`, 출처 `source: "erp" | "cmms"`). 같은 원천 접수 경로
(main._admit_alert → source_inbox → 경보 정책 → start_definition → Incident)로 가고, 어느 흐름이 여는지는 경보 정책(flow_deploy.route_definition)이
정한다 — 이 패턴을 받는 배포 흐름이 없으면 기준 흐름의 unsupported → 사람 검토(alert_triage).

업무 값을 스스로 읽어 경보를 여는 감시 루프는 없다(2026-10-30 건강검진 P4-27에서 지움 — 수업 시작 상태가 곧 도래 · 이탈이라 켜면 누르기 전에
처리 건이 열리고, 켜는 길도 쓰는 곳도 없었다). 규칙의 근거 값(evidence)은 버튼 경보의 근거가 된다.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import Callable

from hydcommon.maintenance_policy import PM_PATTERN
from hydcommon.skill_scope import PURCHASE_PATTERN

ERP_SOURCE = "erp"
CMMS_SOURCE = "cmms"
SOURCES = (ERP_SOURCE, CMMS_SOURCE)

# 업무 경보 패턴 계약. policy = 흐름 정의 alertPolicy.patterns 의 회복 계약(alert_policy 머리말). 업무 경보에는 시계열 회복 기준이 없다(전에는 계약을
# 채우려고 시계열에 없는 이탈 표시 태그를 넣었다). 이 경보로 여는 흐름에 효과 확인(재관측)을 두면 흐름 가져오기 사전 검사가 막는다
# (bpmn_import.unobservable_patterns).
# settled = 무엇이 풀림인가: 이 경보의 해제를 보내는 곳은 없다(단추가 만든 경보다) — 업무 시스템의 그 행을 다시 읽어 표시(flag)가 꺼졌으면 풀린 것이다.
# 발주하면 입고 예정이 가용 재고에 더해져 「재고 보충 필요」가 꺼지고, 정기 정비 요청을 등록하면 「정기 점검 도래」가 꺼진다. 사건을 닫는 표
# (machine.closing)가 alert_end 로 읽는다. 전에는 오지 않을 해제를 기다리다 1분 반 뒤 재고 일에 「설비 상태를 확인하세요」라고 했다.
PATTERNS: dict[str, dict] = {
    PURCHASE_PATTERN: {
        "name": "예비품 재고 기준 이탈 (ERP 재고 감시)",
        "severity": "warning",
        "read": "spare_stock", "source": ERP_SOURCE,
        "settled": {"flag": "below_reorder_point", "key": "part_no", "param": "part",
                    "text": "{name} 가용 재고 {available}개, 재주문점 {reorder_point}개"},
        "policy": {"requireClear": True},
    },
    PM_PATTERN: {
        "name": "정기 정비 도래 (CMMS 운전시간 계수기)",
        "severity": "info",
        "read": "pm_status", "source": CMMS_SOURCE,
        "settled": {"flag": "pm_alert", "key": "asset", "param": "asset",
                    "text": "{asset} 정기 점검 도래 표시 {shown}"},
        "policy": {"requireClear": True},
    },
}


def policy_patterns() -> dict[str, dict]:
    """흐름 가져오기의 경보 시작 패턴에 보탤 {패턴: 회복 기준}."""
    return {code: deepcopy(p["policy"]) for code, p in PATTERNS.items()}


def is_business_alert(alert) -> bool:
    return (isinstance(alert, dict) and alert.get("pattern") in PATTERNS
            and alert.get("source") == PATTERNS[alert["pattern"]].get("source", ERP_SOURCE))


def alert_end(alert: dict, read: Callable[[str, dict], dict]) -> dict | None:
    """해제를 보내는 원천이 없는 경보의 끝. 돌려줌:
      {'kind': 'business', 'cleared': bool, 'text': 지금 값} — 업무 경보: 그 업무 행을 지금 다시 읽어 가린다. 읽지 못하면 예외가 그대로 간다(모르는 채 닫지 않는다)
      {'kind': 'person', 'text': 할 일}                     — 사람 입력 경보(오일 분석): 다시 분석해야 안다
      None                                                  — 해제(CLEAR)를 보내는 원천의 경보(감지기 · 내 시스템)
    read(이름, 인자) = 업무 시스템 읽기(instance_mode.enterprise_read)."""
    from . import human_alert
    if human_alert.is_human_alert(alert):
        return {"kind": "person", "text": "나아졌는지는 다시 분석해 확인하세요"}
    if not is_business_alert(alert):
        return None
    pattern = PATTERNS[alert["pattern"]]
    rule = pattern["settled"]
    evidence = alert.get("evidence") or {}
    want = alert.get("asset") if rule["key"] == "asset" else evidence.get(rule["key"])
    if not want:
        raise ValueError(f"경보 {alert.get('alertId')}의 근거에 {rule['key']} 값이 없어 업무 시스템의 지금 값을 찾지 못합니다")
    got = read(pattern["read"], {rule["param"]: want}) or {}
    rows = got.get("records") or ([got["facts"]] if got.get("facts") else [])
    row = next((r for r in rows if isinstance(r, dict) and r.get(rule["key"]) == want), None)
    if row is None or rule["flag"] not in row:
        raise ValueError(f"업무 시스템에 {want}의 지금 값({pattern['read']}.{rule['flag']})이 없습니다")
    on = bool(row[rule["flag"]])
    shown = {k: _plain(v) for k, v in row.items()} | {"shown": "켜짐" if on else "꺼짐", "name": row.get("name") or want}
    return {"kind": "business", "cleared": not on, "text": rule["text"].format_map(shown)}


def _plain(v):
    return int(v) if isinstance(v, float) and v.is_integer() else v


@dataclass(frozen=True)
class MonitorRule:
    pattern: str
    read: str                                         # enterprise_read 이름 (records 목록을 돌려준다)
    evidence: Callable[[dict], dict]                  # 업무 행 하나 → 경보 근거 값


def _spare_evidence(row: dict) -> dict:
    keys = ("part_no", "name", "on_hand", "reserved", "available", "on_order", "spare_gap", "reorder_point", "target_stock", "need_qty",
            "below_since")
    return {k: row.get(k) for k in keys if k in row} | {"spare_below_min": True}


#: 정기 정비 경보의 근거 = 판단에 쓰는 CMMS 계수기 · 계획 값(ent.pm_status 한 행). 에이전트는 같은 값을 보전용 업무 MCP 로 다시 읽는다.
PM_EVIDENCE = ("plan_id", "package", "cycle", "pm_since_h", "pm_interval_h", "pm_tolerance_pct", "pm_notice_h", "pm_due_in_h", "pm_limit_in_h",
               "pm_window_open", "night_window_id", "night_window_at", "night_window_in_h", "night_within_limit", "weekend_within_limit",
               "monthly_within_limit", "bundle_peer", "bundle_peer_since_h", "kit_part_no", "kit_qty", "spare_gap_after_pm",
               "spare_gap_after_bundle", "due_since",
               # 온톨로지 B 판단 입력 이름(scenario_structure.cypher) 그대로
               "hours_since_pm", "hours_at_next_window", "hours_at_following_window", "pm_crew_available", "spare_available")


def _pm_evidence(row: dict) -> dict:
    return {k: row.get(k) for k in PM_EVIDENCE if k in row} | {"pm_due": True}


RULES: tuple[MonitorRule, ...] = (
    MonitorRule(pattern=PURCHASE_PATTERN, read="spare_stock", evidence=_spare_evidence),
    MonitorRule(pattern=PM_PATTERN, read="pm_status", evidence=_pm_evidence),
)
