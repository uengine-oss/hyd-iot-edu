"""SQLite source rows (cases) and graph intent share one commit; no network under lock."""
import hashlib
import json
import time

RETRY_MAX_S = 300        # 그래프가 받지 못한 행을 다시 보내는 가장 긴 간격(초)


def canonical(value) -> str:
    """같은 내용이면 같은 글 — 저장 · 그래프 반영이 바뀌었는지 가르는 해시의 바탕."""
    try:
        return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'))
    except TypeError:        # 글 열쇠와 글 아닌 열쇠가 섞인 묶음 — 저장하면 모두 글이 된다
        return json.dumps(json.loads(json.dumps(value,ensure_ascii=False)),ensure_ascii=False,sort_keys=True,separators=(',',':'))


def put_case(db,kind,sid,value):
    """사건 · 판단 하나를 저장한다. 이미 있는 줄은 내용만 바꿔 처음 자리(rowid)를 지킨다 — 다시 켤 때 차례가 같다."""
    incident=(value.get('origin') or {}).get('incident') if kind=='DecisionCase' else None
    db.execute('insert into cases(kind,id,incident,body) values(?,?,?,?) on conflict(kind,id) do update set incident=excluded.incident,body=excluded.body',
               (kind,sid,incident,json.dumps(value,ensure_ascii=False)))


def stored_case(db,kind,sid):
    """저장한 사건 · 판단 하나의 원문(없으면 None)."""
    row=db.execute('select body from cases where kind=? and id=?',(kind,sid)).fetchone()
    return json.loads(row[0]) if row else None


def stored_decisions_of(db,incident):
    """그 사건에서 난 판단 {id: 원문}."""
    return {sid:json.loads(body) for sid,body in db.execute("select id,body from cases where kind='DecisionCase' and incident=?",(incident,))}


class CaseProjectionStore:
    def _init_case_projection(self):
        with self._lock,self.db:
            self.db.execute('''create table if not exists case_projection_source (
                kind text not null, source_id text not null, digest text not null,
                primary key(kind,source_id))''')
            self.db.execute('''create table if not exists case_projection_outbox (
                id integer primary key autoincrement, kind text not null, source_id text not null,
                body text not null, created_at real not null, processed_at real,
                attempts integer not null default 0, last_error text, retry_at real not null default 0)''')
            self.db.execute('''create index if not exists case_projection_pending
                on case_projection_outbox(kind,source_id,id) where processed_at is null''')
            self.db.execute('''create table if not exists knowledge_projection_checkpoint (
                consumer text primary key,digest text not null,queued_at real not null)''')
            self.db.execute('''create table if not exists projection_repairs (
                request_id text primary key,fingerprint text not null,result text not null)''')
            # 옛 판은 그래프가 받은 행을 처리 표시만 하고 남겼다 — 다시 켤 때 지운다(finish_case_projection 참고)
            self.db.execute('delete from case_projection_outbox where processed_at is not null')
            # 저장은 됐는데 반영 대기열에는 없는 것(그 사이 꺼짐 · 옛 판의 파일)을 채운다
            self._enqueue_cases(self._stored_cases())

    def _stored_cases(self):
        """저장한 사건 · 판단 전부 {(종류, id): 원문} + 전에 반영했지만 지금 없는 것(None — 지운 것)."""
        stored={(kind,sid):json.loads(body) for kind,sid,body in self.db.execute('select kind,id,body from cases')}
        gone={(kind,sid):None for kind,sid in self.db.execute('select kind,source_id from case_projection_source')}
        return {**gone,**stored}

    def _enqueue_cases(self,changed,force=False):
        """바뀐 것(changed — {(종류, id): 원문 · 지운 것은 None})을 그래프 반영 대기열에 넣는다. 사건이 바뀌면 그 사건의 판단도 함께(판단 노드가 사건을 잇는다).
        부르는 쪽이 저장과 같은 SQLite 트랜잭션 안에서 부른다 — 대기열의 원문은 방금 저장한 바로 그 내용이다."""
        incidents=[]
        for (kind,sid),value in changed.items():
            body=canonical(value);digest=hashlib.sha256(body.encode()).hexdigest()
            row=self.db.execute('select digest from case_projection_source where kind=? and source_id=?',(kind,sid)).fetchone()
            if not force and row and row[0]==digest:continue
            if kind=='Incident':incidents.append(sid)
            self._enqueue_case(kind,sid,body,digest)
        for incident in [] if force else incidents:
            for sid,value in stored_decisions_of(self.db,incident).items():
                if ('DecisionCase',sid) in changed:continue
                body=canonical(value)
                self._enqueue_case('DecisionCase',sid,body,hashlib.sha256(body.encode()).hexdigest())

    def _enqueue_case(self,kind,sid,body,digest):
        self.db.execute('insert into case_projection_outbox(kind,source_id,body,created_at) values(?,?,?,?)',(kind,sid,body,time.time()))
        self.db.execute('insert or replace into case_projection_source values(?,?,?)',(kind,sid,digest))

    def knowledge_projection_checkpoint(self,consumer):
        with self._lock:
            row=self.db.execute('select digest,queued_at from knowledge_projection_checkpoint where consumer=?',(consumer,)).fetchone()
            return dict(digest=row[0],queued_at=row[1]) if row else None

    def enqueue_knowledge_cases(self,consumer,digest):
        with self._lock,self.db:
            # Includes known deletions; never restore a tombstoned judgment from
            # an old payload merely because the knowledge graph changed.
            self._enqueue_cases(self._stored_cases(),force=True)
            self.db.execute('insert or replace into knowledge_projection_checkpoint values(?,?,?)',(consumer,digest,time.time()))

    def case_projection_batch(self,limit=20):
        with self._lock:
            keys=self.db.execute('''select kind,source_id from case_projection_outbox
                where processed_at is null group by kind,source_id
                having min(retry_at)<=? and max(case when last_error like 'ProjectionConflict:%' then 1 else 0 end)=0
                order by case kind when 'Incident' then 0 else 1 end,min(id) limit ?''',
                (time.time(),limit)).fetchall()
            batch=[]
            for kind,sid in keys:
                rows=self.db.execute('''select id,body from case_projection_outbox
                    where kind=? and source_id=? and processed_at is null order by id''',(kind,sid)).fetchall()
                batch.append({'kind':kind,'source_id':sid,'revision':rows[-1][0],
                              'body':json.loads(rows[-1][1]),'ids':[r[0] for r in rows]})
            return batch

    def finish_case_projection(self,job,error=None):
        # 그래프가 받은 행은 지운다: 받은 행을 다시 읽는 곳이 없고(배치 · 상태 · 수리 조회는 처리 전 행만, 변경 감지는 case_projection_source),
        # 남기면 사건 · 판단이 바뀔 때마다 그 원문 전체가 한 줄씩 끝없이 쌓였다(10-07 실측 8,615행 188 MB). 판번호(id)는 AUTOINCREMENT 라
        # 지워도 다시 나오지 않는다. 실패한 행은 남겨 다음 배치가 다시 보낸다.
        with self._lock,self.db:
            if error is None:
                self.db.executemany('delete from case_projection_outbox where id=? and processed_at is null',[(jid,) for jid in job['ids']])
            else:
                # 다시 보내는 간격은 실패할 때마다 두 배(5초 → 최대 RETRY_MAX_S) — Neo4j 가 오래 멈춰도 5초마다 경고로 로그를 덮지 않는다(P5-07)
                self.db.executemany('''update case_projection_outbox set attempts=attempts+1,
                    last_error=?,retry_at=?+min(?,5*(1<<min(attempts,6))) where id=? and processed_at is null''',
                    [(error,time.time(),RETRY_MAX_S,jid) for jid in job['ids']])

    def case_projection_status(self,limit=100):
        with self._lock:
            pending=self.db.execute('select count(*) from case_projection_outbox where processed_at is null').fetchone()[0]
            rows=self.db.execute('''select kind,source_id,count(*),max(attempts),max(last_error)
                from case_projection_outbox where processed_at is null group by kind,source_id order by min(id) limit ?''',(limit,)).fetchall()
            return {'pending':pending,'items':[dict(zip(('kind','source_id','pending','attempts','last_error'),row)) for row in rows]}
