"""Durable incidents · decisions · audit, one row each. Uncertain in-flight execution needs review, never replay.

save() is called from the event-loop thread (source receipts) and from executor threads
(instance runtime hooks). Two locks: `_lock` guards the shared SQLite connection; machine.STATE_LOCK
(A143) guards the in-memory incidents/book while they are captured — every Incident transition
(machine.on_*) and every decision mutation (decisions, approval_hooks, work_orders) holds the same
lock, so one save is always a consistent picture (one SQLite transaction). The dicts themselves are not
thread-safe outside that lock.

바뀐 것만 저장한다: 전에는 사건 하나가 바뀔 때마다 모든 사건 · 판단 · 감사 기록을 한 덩어리로 다시 썼다 — 사건이 쌓일수록 승인 · 접수처럼 가벼운 일도
함께 느려졌고(판단 하나 8 KB 로 사건 3,000건에 한 번 1.14초), 그동안 STATE_LOCK 을 쥐어 다른 사건의 변화도 기다렸다. 무엇이 바뀌었는지는 이 파일이
가린다(_changed) — 부르는 쪽은 전처럼 persist() 만 부른다.
"""
import json
import hashlib
import sqlite3
import threading
from dataclasses import asdict
from pathlib import Path

from hydcommon.timeutil import now_iso
from . import definition
from .machine import Incident, STATE_LOCK
from .case_projection_store import CaseProjectionStore, canonical, put_case


def _mark(v, depth: int = 2):
    """마지막으로 저장한 모습. 두 겹까지는 값을, 그보다 안쪽 묶음은 그 객체와 길이를 적는다 — 끝난 사건을 저장할 때마다 다시 글로 만들지 않으면서, 거래 한 건의
    상태 · 오류(executions[n].status)나 이력 한 줄이 제자리에서 바뀐 것은 알아본다. 그보다 깊은 곳은 새 객체로 바꿔 끼우는 것만 알아본다."""
    if isinstance(v, dict):
        return (v, len(v)) if depth < 0 else {k: _mark(x, depth - 1) for k, x in v.items()}
    if isinstance(v, list):
        return (v, len(v)) if depth < 0 else [_mark(x, depth - 1) for x in v]
    return v


def _same(mark, v) -> bool:
    if isinstance(mark, tuple):
        return isinstance(v, (dict, list)) and mark[0] is v and mark[1] == len(v)
    if isinstance(v, dict):
        return isinstance(mark, dict) and mark.keys() == v.keys() and all(_same(mark[k], x) for k, x in v.items())
    if isinstance(v, list):
        return isinstance(mark, list) and len(mark) == len(v) and all(_same(m, x) for m, x in zip(mark, v))
    return type(mark) is type(v) and mark == v


class Store(CaseProjectionStore):
    def __init__(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, check_same_thread=False)
        self._lock = threading.Lock()
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("CREATE TABLE IF NOT EXISTS cases (kind TEXT NOT NULL, id TEXT NOT NULL, incident TEXT, body TEXT NOT NULL, PRIMARY KEY (kind, id))")
        self.db.execute("CREATE INDEX IF NOT EXISTS cases_incident ON cases (incident)")      # incident = 그 판단이 난 사건(사건 줄은 비움)
        self.db.execute("CREATE TABLE IF NOT EXISTS audit (seq INTEGER PRIMARY KEY AUTOINCREMENT, body TEXT NOT NULL)")
        self._move_snapshot()
        self._marks: dict[tuple[str, str], dict] = {}      # (종류, id) → 마지막으로 저장한 모습(_mark)
        self._digests: dict[tuple[str, str], str] = {}     # (종류, id) → 마지막으로 저장한 내용의 해시
        self._audit_top = None                             # 마지막으로 저장한 가장 새 감사 기록(객체)
        self.db.execute('CREATE TABLE IF NOT EXISTS decision_reviews (id TEXT PRIMARY KEY, body TEXT NOT NULL, sha256 TEXT NOT NULL)')
        self._init_case_projection()

    def _move_snapshot(self):
        """한 덩어리로 저장하던 판의 파일(표 snapshot 한 줄)을 처음 열 때 줄마다의 표로 옮기고 그 표를 지운다 — 학생 PC 의 사건 · 판단 기록을 잇는다."""
        with self._lock, self.db:
            if not self.db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='snapshot'").fetchone():
                return
            row = self.db.execute("SELECT body FROM snapshot WHERE id=1").fetchone()
            data = json.loads(row[0]) if row else {}
            for kind, sid, value in ([('Incident', i['id'], i) for i in data.get('incidents', [])]
                                     + [('DecisionCase', key, d) for key, d in data.get('book', {}).items()]):
                put_case(self.db, kind, sid, value)
            self.db.executemany("INSERT INTO audit(body) VALUES (?)", [(json.dumps(e, ensure_ascii=False),) for e in reversed(data.get('audit', []))])
            self.db.execute("DROP TABLE snapshot")

    def put_review(self, review):
        body = json.dumps(review,ensure_ascii=False,sort_keys=True,separators=(',', ':'),allow_nan=False)
        digest = hashlib.sha256(body.encode()).hexdigest()
        with self._lock, self.db:
            old = self.db.execute('SELECT body,sha256 FROM decision_reviews WHERE id=?',(review['id'],)).fetchone()
            if old:
                if old != (body,digest):
                    raise ValueError('검토본은 덮어쓸 수 없습니다')
                return
            self.db.execute('INSERT INTO decision_reviews VALUES (?,?,?)',(review['id'],body,digest))

    def get_review(self, review_id):
        with self._lock:
            row = self.db.execute('SELECT body,sha256 FROM decision_reviews WHERE id=?',(review_id,)).fetchone()
        if row is None:
            raise ValueError('저장된 검토본이 없습니다. 다시 예측을 확인하세요')
        body, digest = row
        if hashlib.sha256(body.encode()).hexdigest() != digest:
            raise ValueError('검토본 무결성을 확인할 수 없습니다')
        return json.loads(body)

    def _changed(self, incidents, book) -> dict:
        """마지막 저장 뒤 바뀐 사건 · 판단 {(종류, id): 저장할 값 · 지운 것은 None}. 끝난 사건과 그 판단은 칸의 겉모습(_mark)이 그대로면 넘기고(쌓이는
        것은 이쪽이다), 진행 중인 것은 늘 내용을 통째로 견준다 — 묶음 안쪽만 바뀐 것도 놓치지 않는다."""
        out, live = {}, set()

        def look(kind, sid, fields, settled, value):
            key = (kind, sid)
            live.add(key)
            if settled and _same(self._marks.get(key), fields):
                return
            body = value()
            text = canonical(body)
            digest = hashlib.sha256(text.encode()).hexdigest()
            if self._digests.get(key) != digest:
                out[key] = body
                self._digests[key] = digest
            self._marks[key] = _mark(fields)
        ended = {}
        for inc in incidents.values():
            ended[inc.id] = inc.state in definition.TERMINAL
            look('Incident', inc.id, inc.__dict__, ended[inc.id], lambda inc=inc: asdict(inc))
        for did, d in book.items():
            settled = d.get('state') != 'PENDING_APPROVAL' and ended.get((d.get('origin') or {}).get('incident'), True)
            look('DecisionCase', did, d, settled, lambda d=d: d)
        for key in self._digests.keys() - live:
            out[key] = None
            del self._digests[key]
            self._marks.pop(key, None)
        return out

    def _save_audit(self, audit) -> None:
        """감사 기록(새것이 앞, 부르는 쪽이 줄 수를 자른다)에서 마지막 저장 뒤 앞에 붙은 줄만 더하고, 잘린 만큼 옛 줄을 지운다."""
        fresh = []
        for e in audit:
            if e is self._audit_top:
                break
            fresh.append(e)
        else:
            self.db.execute("DELETE FROM audit")       # 이어진 줄을 못 찾음(처음 저장 · 목록이 통째로 바뀜) — 전부 새로
        self.db.executemany("INSERT INTO audit(body) VALUES (?)", [(json.dumps(e, ensure_ascii=False),) for e in reversed(fresh)])
        self.db.execute("DELETE FROM audit WHERE seq NOT IN (SELECT seq FROM audit ORDER BY seq DESC LIMIT ?)", (len(audit),))

    def save(self, incidents, book, audit):
        # STATE_LOCK first, then the connection lock — the only order used anywhere (reviews/projection take `_lock` alone
        # and never STATE_LOCK inside it), so no cycle. Capture, serialize and write under both: a transition that starts
        # while the capture runs waits (test_store_concurrency.test_snapshot_never_captures_a_half_applied_transition).
        with STATE_LOCK, self._lock:
            digests, marks = dict(self._digests), dict(self._marks)
            try:
                with self.db:
                    changed = self._changed(incidents, book)
                    for (kind, sid), body in changed.items():
                        if body is None:
                            self.db.execute("DELETE FROM cases WHERE kind=? AND id=?", (kind, sid))
                        else:
                            put_case(self.db, kind, sid, body)
                    self._save_audit(audit)
                    self._enqueue_cases(changed)
            except BaseException:
                self._digests, self._marks = digests, marks      # 저장이 되돌려졌다 — 다음 저장이 같은 변화를 다시 쓴다
                raise
            self._audit_top = audit[0] if audit else None

    #: 다시 켜졌을 때 사람 검토로 넘기는 사건 상태 — 명령을 보냈는지 · ACK 가 왔는지 알 수 없는 순간뿐이다. 재관측(RE_OBSERVING)은
    #: 읽기라 재관측 단계가 저장한 마감으로 이어서 판정하고, 회복 판정 뒤(RESOLVED)는 흐름의 작업지시가 이어 간다.
    UNCERTAIN_ON_RESTART = frozenset({"CMD_ISSUED", "AWAITING_ACK"})

    def restore(self):
        with self._lock:
            rows = self.db.execute("SELECT kind, id, body FROM cases ORDER BY rowid").fetchall()
            audit = [json.loads(r[0]) for r in self.db.execute("SELECT body FROM audit ORDER BY seq DESC")]
        incidents = {sid: Incident(**json.loads(body)) for kind, sid, body in rows if kind == 'Incident'}
        book = {sid: json.loads(body) for kind, sid, body in rows if kind == 'DecisionCase'}
        for inc in incidents.values():
            if inc.state in self.UNCERTAIN_ON_RESTART:
                inc.state, inc.reason = "ESCALATED", "PROCESS_RESTART_REVIEW"
                inc.history.append({"state": inc.state, "t": now_iso(), "note": inc.reason})
                inc.closed = now_iso()
        return incidents, book, audit
