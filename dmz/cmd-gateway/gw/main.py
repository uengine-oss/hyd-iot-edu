"""cmd-gateway (L3, DMZ): the only path from IT down to OT — and, with the broker rules, the only one that can be.

The gateway does not push into the plant. It puts a validated command on the DMZ broker (dmz/broker/acl: only this service
may publish plant/+/cmd/auto there); the plant-side bridge (ot-bridge), which connects out of the plant, fetches it and is
the only client that may publish that topic on the plant broker (ot/broker/acl). While the bridge is down the link
refuses the publish (hydcommon.mqtt) and the command is rejected as PUBLISH_CHECK — it is not left for a later delivery.

  Kafka action.cmd --validate (7 checks)--> MQTT plant/{a}/cmd/auto   (retain=false)
  Kafka alerts     --alert board (display only)--> MQTT plant/{a}/alert (retain=true: the active alerts of that unit)
  Kafka audit      --process approval ledger records (A148) remembered for check ⑤ (own consumer task, group cmd-gateway-ledger)
  MQTT plant/{a}/status --> remembered so check ⑥ knows the PLC mode (asset from the topic)
  MQTT plant/{a}/alert  --> the retained board, read once after a restart so the active alerts are not forgotten
Every decision is written to Kafka audit: CMD_FORWARDED (with the command, for the actions table) or CMD_REJECTED (check ·
reason · reason_text — process reads its own cmdId's rejection and ends the case with that reason instead of waiting for an
ACK that cannot come). A command whose ledger record has not arrived yet waits up to APPROVAL_GRACE_S in its own task (the
record is published first, but two topics give no cross-topic order) — other commands and alerts are not held up; after
that it is rejected as APPROVAL like any forged command (reason_text says the record did not arrive in time, not that it differs).
"""
import asyncio
import json
import logging
import time
from collections import deque

from hydcommon import schemas, topics
from hydcommon.kafka import Delivery, consumer as make_consumer, producer as make_producer, step_over_poison
from hydcommon.metrics import Registry
from hydcommon.mqtt import Link
from hydcommon.service import make_app, stop_after_loop_end
from hydcommon.timeutil import now, now_iso
from . import validate as gw

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
log = logging.getLogger("cmd-gateway")

schemas.fingerprint_key()          # no key, no gateway: it could not verify a single approval
#: 승인 기록을 기다리는 한도. 명령은 저마다 따로 기다리므로 다른 명령 · 경보를 막지 않는다. process 는 설비 응답을 30초 기다린다(ACK_TIMEOUT_S) — 그 절반
APPROVAL_GRACE_S = 15.0
reg = Registry()
c_dec = reg.counter("gateway_decisions_total", "command decisions by result/check")
c_alerts = reg.counter("gateway_alerts_relayed_total", "alerts relayed to OT")
state = {"kafka": False, "forwarded": 0, "rejected": 0, "alerts_relayed": 0, "alert_relay_failed": 0, "approvals_recorded": 0, "approval_conflicts": 0,
         "malformed": 0, "last_malformed": None}
gstate = gw.GatewayState()
board = gw.AlertBoard()
delivery = Delivery()
decisions: deque = deque(maxlen=200)
boards: dict[str, dict] = {}            # asset -> the display last made (or restored) for it: what the plant board should show now
unsent_boards: dict[str, dict] = {}     # the ones of those the path to the plant did not take yet


def _malformed(where: str, reason) -> None:
    state["malformed"] += 1
    state["last_malformed"] = f"{where}: {reason}"[:200]
    log.warning("malformed %s", state["last_malformed"])


def _on_connect(client):
    client.subscribe([("plant/+/status", 1), ("plant/+/alert", 1)])


def _on_bridge_up(client):
    # 설비로 가는 길(DMZ 브로커 연결 + 공장 쪽 브리지의 두 다리)이 이어질 때마다 설비별 지금 경보판을 다시 올린다. 끊긴 동안 올리지 못한 판
    # (link.publish 는 못 보낸 것을 남겨 두지 않는다)뿐 아니라 이미 올린 판도 — 그 사이 다시 켜진 브로커는 보존해 둔 판을 잃었을 수 있다
    # (DMZ 브로커는 디스크에 남기지 않는다). 경보판은 「지금 상태」라 같은 판을 다시 올려도 달라지는 것이 없다.
    for asset in sorted(boards):
        _publish_board(asset, boards[asset])


def _on_message(client, msg):
    parsed = topics.parse_mqtt(msg.topic)
    if not parsed:
        return
    asset, kind, _ = parsed
    try:
        body = json.loads(msg.payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        _malformed(msg.topic, "payload is not UTF-8 JSON")
        return
    if kind == "status":
        try:
            gstate.last_status[asset] = schemas.status_record(asset, body)
        except schemas.RecordError as exc:
            _malformed(msg.topic, exc)
    elif kind == "alert" and msg.retain and board.restore(asset, body):
        boards.setdefault(asset, body)


link = Link("cmd-gateway", _on_message, on_connect=_on_connect, behind_bridge=True, on_bridge_up=_on_bridge_up)


async def run(prod):
    while True:
        cons = await make_consumer([topics.K_CMD, topics.K_ALERTS], group="cmd-gateway", from_latest=True)
        log.info("consuming action.cmd and alerts")
        try:
            async for rec in cons:
                state.pop("consumer_blocked", None)      # it reads again — an earlier unresolved poison record is behind it
                if rec.topic == topics.K_ALERTS:
                    await relay_alert(rec.value)
                else:
                    asyncio.create_task(handle_command(prod, rec.value)).add_done_callback(_command_done)
        except Exception as e:  # noqa: BLE001 — A148: a fetch that cannot be decoded (unsupported codec, broken batch)
            # used to end this task for good (healthz 503 until a restart). The record is dropped (commands expire in
            # 120 s anyway), the error is counted for /healthz, and the loop resumes behind the poison record.
            state["consumer_errors"] = state.get("consumer_errors", 0) + 1
            state["consumer_last_error"] = repr(e)[:200]
            log.error("consume loop failed (%s); dropping the record and resuming", e)
            await _skip_poison(cons, "consumer_blocked")
        finally:
            await cons.stop()
        await asyncio.sleep(1)


def _command_done(task) -> None:
    """A command task that raised (e.g. the audit record could not be queued) is counted and logged, never lost silently."""
    if task.cancelled() or task.exception() is None:
        return
    state["command_errors"] = state.get("command_errors", 0) + 1
    state["command_last_error"] = repr(task.exception())[:200]
    state["command_last_error_at"] = time.time()
    log.error("command handling failed: %s", state["command_last_error"], exc_info=task.exception())


async def _skip_poison(cons, blocked: str) -> None:
    """Leave the undecodable record behind — only on the partition that holds it (hydcommon.kafka.step_over_poison): the
    other topic of this consumer (a command next to a poison alert, or the reverse) keeps its next record. If that cannot be
    settled, state[blocked] holds why and /healthz is not ok until the loop reads a record again — before, the loop met the
    same record on every restart while /healthz said ok."""
    try:
        stepped = await step_over_poison(cons)
    except Exception as e:  # noqa: BLE001 — shown in /healthz; the loop resumes from the committed position either way
        state[blocked] = repr(e)[:200]
        log.error("could not step over the poison record: %s", e)
        return
    state.pop(blocked, None)
    state["poison_skipped"] = state.get("poison_skipped", 0) + len(stepped)


async def run_ledger():
    """A148: process's approval records (audit topic) feed check ⑤. Its own consumer so a command waiting for its record
    never blocks the record it is waiting for."""
    while True:
        cons = await make_consumer([topics.K_AUDIT], group="cmd-gateway-ledger", from_latest=True)
        log.info("consuming audit for approval ledger records")
        try:
            async for rec in cons:
                state.pop("ledger_blocked", None)
                result = gw.record_approval(gstate, rec.value)
                if result == "kept":
                    state["approvals_recorded"] += 1
                elif result == "conflict":
                    state["approval_conflicts"] += 1
                    log.warning("approval record for %s differs from the one already kept; the first stays",
                                (rec.value.get("detail") or {}).get("cmdId"))
        except Exception as e:  # noqa: BLE001 — 명령 루프(run)와 같은 처리: 읽을 수 없는 기록 하나가 장부 루프를 끝내면 그 뒤 모든 승인 명령이
            # 「승인 기록이 오지 않음」으로 거절된다. 그 기록을 건너뛰고 건강 상태에 센 뒤 이어서 읽는다(그 기록의 명령은 승인 기록 없음으로 거절된다 — 조용히 통과시키지 않는다).
            state["ledger_errors"] = state.get("ledger_errors", 0) + 1
            state["ledger_last_error"] = repr(e)[:200]
            log.error("approval ledger loop failed (%s); dropping the record and resuming", e)
            await _skip_poison(cons, "ledger_blocked")
        finally:
            await cons.stop()
        await asyncio.sleep(1)


def _publish_board(asset: str, display: dict) -> bool:
    """The asset's alert display to plant/{a}/alert (retained). A display the path did not take is kept as unsent; every
    known display goes up again when the path to the plant comes (back) up (_on_bridge_up)."""
    boards[asset] = display
    sent = link.publish(topics.mqtt_alert(topics.asset_key(asset)), json.dumps(display, ensure_ascii=False), qos=1, retain=True)
    if sent:
        unsent_boards.pop(asset, None)
    else:
        unsent_boards[asset] = display
    return sent


async def relay_alert(value) -> None:
    try:
        alert = schemas.alert_record(value)
    except schemas.RecordError as exc:
        _malformed("alerts", exc)
        return
    if alert["asset"] not in topics.ASSETS:
        return                       # 가상 설비 밖(학생 시스템 · 실설비)의 경보 — 공장 표시판(plant/{a}/alert)에는 그 설비가 없다
    display = board.apply(alert)
    if not _publish_board(alert["asset"], display):
        state["alert_relay_failed"] += 1     # 건강(/healthz)에 보인다 — 끊긴 MQTT 는 link 가 503
        log.error("alert %s %s %s was not published to the plant board: DMZ broker not connected or plant-side bridge down", alert["asset"], alert["state"], alert["alertId"])
        return
    c_alerts.inc(state=alert["state"])
    state["alerts_relayed"] += 1
    log.info("alert %s %s %s -> %s", alert["asset"], alert["state"], alert["alertId"], display["display_text"])


async def _await_ledger(cmd_id: str) -> None:
    deadline = time.monotonic() + APPROVAL_GRACE_S
    while cmd_id not in gstate.approvals and time.monotonic() < deadline:
        await asyncio.sleep(0.1)


async def handle_command(prod, v) -> gw.Decision:
    if isinstance(v, dict) and isinstance(v.get("cmdId"), str) and v["cmdId"] not in gstate.approvals:
        await _await_ledger(v["cmdId"])       # the record is published first; this only covers cross-topic reordering
    d = gw.validate(v, gstate, now())
    if d.check == gw.REDELIVERED:               # 이미 넘긴 바로 그 명령이 다시 배달됨 — 다시 넘기지도, 거절로 적지도 않고 센다(gw.REDELIVERED)
        state["redelivered"] = state.get("redelivered", 0) + 1
        log.warning("cmd %s delivered again after it was forwarded; ignored", v["cmdId"])
        return d
    cmd = v if isinstance(v, dict) else {}
    asset = cmd.get("asset") if cmd.get("asset") in topics.ASSETS else None
    entry = {"t": now_iso(), "cmdId": cmd.get("cmdId"), "asset": asset, "incident": cmd.get("incident"),
             "ok": d.ok, "check": d.check, "reason": d.reason}
    key = topics.asset_key(asset) if asset else None
    if d.ok and not link.publish(topics.mqtt_cmd_auto(key), json.dumps(d.mqtt_payload), qos=1):
        d = gw.Decision(False, gw.PUBLISH_CHECK, "the command could not be handed to the plant (DMZ broker not connected, or the plant-side bridge is down)", None)
        entry.update(ok=False, check=d.check, reason=d.reason)
    decisions.appendleft(entry)
    c_dec.inc(result="PASS" if d.ok else "REJECT", check=d.check)
    if d.ok:
        state["forwarded"] += 1
        log.info("cmd %s -> %s PASS %s", cmd["cmdId"], topics.mqtt_cmd_auto(key), d.mqtt_payload["writes"])
        await delivery.send(prod, topics.K_AUDIT, key=key, value={
            "t": now_iso(), "incident": cmd.get("incident"), "asset": asset, "actor": "cmd-gateway", "event": "CMD_FORWARDED",
            "detail": {"cmdId": cmd["cmdId"], "writes": d.mqtt_payload["writes"], "checks": list(gw.CHECKS), "command": cmd}})
    else:
        state["rejected"] += 1
        log.warning("cmd %s REJECTED at %s: %s", entry["cmdId"], d.check, d.reason)
        await delivery.send(prod, topics.K_AUDIT, key=key, value={
            "t": now_iso(), "incident": entry["incident"] if isinstance(entry["incident"], str) else None, "asset": asset,
            "actor": "cmd-gateway", "event": "CMD_REJECTED",
            "detail": {"cmdId": entry["cmdId"] if isinstance(entry["cmdId"], str) else None, "check": d.check,
                       "reason": d.reason, "reason_text": d.text}})
    return d


def health() -> dict:
    recent = time.time() - state.get("command_last_error_at", 0) < 60
    return {**{k: v for k, v in state.items() if k != "command_last_error_at"}, **link.health(), **delivery.health(),
            "ok": link.healthy() and state["kafka"] and delivery.healthy() and not recent and not state.get("consumer_dead", False)
            and not state.get("consumer_blocked") and not state.get("ledger_blocked")}


app = make_app("cmd-gateway (L3 DMZ: validated downlink IT -> OT)", reg, health)


def _watch(task):
    stop_after_loop_end(task, state, log)


async def _main():
    prod = await make_producer()
    state["kafka"] = True
    await asyncio.gather(run(prod), run_ledger())


@app.on_event("startup")
async def _startup():
    link.start()
    asyncio.create_task(_main()).add_done_callback(_watch)


@app.get("/api/gateway/log")
def get_log():
    return list(decisions)


@app.get("/api/gateway/status")
def get_status():
    return {"plc_status": gstate.last_status, "seen_cmd_ids": list(gstate.seen_cmd_ids)[-10:],
            "approvals_known": list(gstate.approvals)[-10:], "alerts_active": board.active, **health()}
