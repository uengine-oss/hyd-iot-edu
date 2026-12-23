"""mcp-prom (read-only): data-trust check before reasoning (v3: '이상이면 추론을 보류하고 데이터 신뢰 불가 카드').

Despite the name this module does not query Prometheus (the `mcp_` prefix names the role — Prometheus is an optional
monitoring profile and no agent tool reads it). Sources: newest tag age in TimescaleDB (end-to-end freshness) + connect-ingest /healthz, whose `ok` is true only
while its MQTT link (to the DMZ broker), the plant-side bridge behind it (both legs) and its Kafka pump are all alive.
"""
import json
import os
import urllib.error
import urllib.request

INGEST_URL = os.getenv("INGEST_URL", "http://connect-ingest:8093/healthz")
MAX_AGE_S = 60.0
# A107 (2026-10-07, agent RUN-0011): the newest row can carry a timestamp a few ms *after* the DB statement clock — plant-sim
# stamps the sample, the sink inserts it, and `now()` is read at a slightly different instant (rows were exactly 1 s apart, no
# row was future-dated, all container clocks equal; age_s came out -0.0). That is not stale data, so a small negative age is
# accepted; a timestamp further in the future than this skew is still a clock fault and reasoning stays withheld.
MAX_SKEW_S = 2.0


#: 수집기에 한 번 물을 때의 한도와, 제때 답하지 않으면 더 묻는 횟수(벽시계). 바쁜 PC 에서 3초를 한 번 넘겼다고 수집기 고장으로 보지 않는다
INGEST_TIMEOUT_S = 3.0
INGEST_TRIES = 3


def _ask_ingest() -> dict:
    """수집기의 /healthz 답. 답을 못 받았으면 {ok False, error, late}: late = 제때 답하지 않음(여러 번 물어도), 아니면 닿지 못함 · 비정상 응답."""
    for _ in range(INGEST_TRIES):
        try:
            with urllib.request.urlopen(INGEST_URL, timeout=INGEST_TIMEOUT_S) as r:
                return json.loads(r.read())
        except Exception as e:  # noqa: BLE001 — 까닭의 종류를 답에 남긴다
            late = isinstance(e, TimeoutError) or isinstance(getattr(e, "reason", None), TimeoutError)
            answered = isinstance(e, (urllib.error.HTTPError, ValueError))
            out = {"ok": False, "error": type(e).__name__, **({"late": True} if late else {} if answered else {"unreached": True})}
            if not late:
                return out
    return out


def freshness(tsdb, asset: str) -> dict:
    value, age = tsdb.latest(asset, "TS1")
    ingest = _ask_ingest()
    ingest = ingest if isinstance(ingest, dict) else {}
    ok = age is not None and -MAX_SKEW_S <= age <= MAX_AGE_S and ingest.get("ok") is True
    # 사유는 처리 기록 · 진단 결과에 그대로 보인다 — 학생이 읽는 말로(검진 G1-10)
    if ok:
        reason = None
    elif ingest.get("late"):
        reason = (f"설비 데이터 수집기(connect-ingest)가 {INGEST_TIMEOUT_S:g}초씩 {INGEST_TRIES}번 물어도 제때 답하지 않았습니다. 고장이 아니라 "
                  "PC가 바쁠 때도 그렇습니다 — 잠시 뒤 다시 하세요")
    elif ingest.get("unreached"):
        reason = "설비 데이터 수집기(connect-ingest)에 닿지 못했습니다 — 시작 파일을 다시 실행한 뒤 다시 하세요"
    elif ingest.get("ok") is not True:
        reason = "설비 데이터 수집기(connect-ingest)가 정상이 아니라고 답해 최신 설비 값을 믿을 수 없습니다"
    elif age is None:
        # 이 검사는 이 시스템이 수집하는 설비(가상 설비 — 유온 TS1 을 1초마다 낸다)의 수집이 살아 있는지를 그 태그로 잰다. 수집하지 않는 설비(문서로 넣은
        # 다른 설비)를 물으면 값이 없다는 사실만으로는 무엇을 하라는지 알 수 없어, 이 서비스가 판단하는 범위와 그 설비의 길을 함께 말한다
        reason = ("이 설비의 유온(TS1) 값이 시계열 DB에 없습니다 — 판단 서비스는 이 시스템이 수집하는 설비의 값으로만 진단합니다. "
                  "이 시스템이 수집하지 않는 설비는 그 설비 시스템을 도구 서버로 연결한 에이전트가 그 값을 읽어 판단합니다")
    elif age < -MAX_SKEW_S:
        reason = f"설비 값의 시각이 지금보다 {-age:.1f}초 앞서 있습니다(허용 {MAX_SKEW_S:g}초) — PC 시계를 확인하세요"
    else:
        reason = f"설비 값이 {age:.0f}초 전 것입니다(허용 {MAX_AGE_S:g}초) — 설비 시뮬레이터와 수집이 도는지 확인하세요"
    return {"ok": ok, "age_s": None if age is None else round(age, 1), "max_age_s": MAX_AGE_S, "max_skew_s": MAX_SKEW_S,
            "latest_ts1": value, "ingest": ingest, "reason": reason}
