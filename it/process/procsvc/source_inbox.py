"""Durable source receipts used by the instance-mode Kafka/HTTP delivery path.

Kafka coordinates identify a delivery; business identity identifies the event.
경보(RAISE · CLEAR) · 명령 응답(ACK) · 명령 관문의 거절(REJECT — audit 의 cmd-gateway CMD_REJECTED, 명령마다 한 번) · 잘못 들어온
수신(INVALID)은 원문과 함께 접수 기록으로 남는다. 그 밖의 감사 기록(AUDIT — process 자신의 감사 등)은 행 없이 받은 것으로 지나간다. 설비 상태(STATUS)는 설비별
최신 상태 한 줄만 갱신한다(A-01). 상태 수신마다 다시 실려 오는 같은 명령 응답(PLC 가 마지막 응답을 붙여 보낸다)도 행을 만들지 않고
최신 상태만 고친다. Duplicate and conflicting deliveries never replace the first event's payload or its pinned execution policy.
"""
from copy import deepcopy
import base64
from datetime import datetime, timezone
import hashlib
import json
import uuid

from hydcommon import topics

_DECODED = object()


def digest(value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)
    return hashlib.sha256(raw.encode('utf-8')).hexdigest()


#: 명령 응답(ACK)이 같은 응답인지 가르는 칸 — PLC 가 그 뒤 상태 수신마다 다시 싣는 응답은 센서 값 · 상태 시각만 다르다
ACK_FIELDS = ('asset', 'cmdId', 'result', 'reason', 'interlock')


def semantic_of(kind, stored):
    """같은 사건인지 견주는 업무 내용 — 접수 행에 남기는 원문(stored)에서 지금 규칙으로 뽑는다. 경보는 보낸 때(t)를 뺀 전부(원천 프로그램이 다시
    켜지거나 재시도하면 보낸 때만 다르다 — 2026-11-23 학생 대역 실측), 명령 응답은 ACK_FIELDS, 그 밖(관문 거절 · 무효 · 상태)은 원문 그대로다."""
    if kind in ('RAISE', 'CLEAR'):
        return {k: v for k, v in stored.items() if k != 't'}
    if kind == 'ACK':
        return {k: stored.get(k) for k in ACK_FIELDS}
    return stored


def same_event(first, record) -> bool:
    """새로 온 원천 사건(record)이 같은 사건 id 로 처음 받은 행(first)과 업무 내용이 같은가 — 처음 행의 원문으로 지금 규칙의 해시를 다시 계산해
    견준다. 행에 남은 semantic_sha 는 그 행을 받은 때의 규칙이라, 규칙이 바뀌면(경보에서 보낸 때 t 를 뺌) 바꾸기 전에 받은 경보를 다시 보낸 것이
    「충돌 — 다른 칸: 없음」이 됐다. 원문(payload)은 사건마다 처음 받은 그대로 남으므로 다시 계산하면 규칙이 바뀌어도 같은 답이다."""
    return digest(semantic_of(first['kind'], first['payload'])) == record['semantic_sha']


def source_record(topic, partition, offset, payload, *, source='kafka', wire=_DECODED):
    if topic not in (topics.K_ALERTS, topics.K_STATUS, topics.K_AUDIT):
        raise ValueError('unsupported source topic')
    if source not in ('kafka','http'):
        raise ValueError('unsupported source transport')
    if source=='kafka' and any(type(v) is not int or v < 0 for v in (partition, offset)):
        raise ValueError('Kafka partition and offset must be nonnegative integers')
    if source=='http' and (topic!=topics.K_ALERTS or partition is not None or offset is not None):
        raise ValueError('HTTP alarm receipts must not invent Kafka coordinates')
    if not isinstance(payload, dict):
        raise ValueError('source payload must be the decoded object, including malformed _raw values')
    value = deepcopy(payload)
    asset = value.get('asset')
    asset = asset if isinstance(asset, str) and asset.strip() else None
    origin = [source,topic,partition,offset] if source=='kafka' else [source,topic,digest(value)]
    kind, identity, semantic, error = 'STATUS', ['delivery', *origin], value, None
    stored = value
    if topic == topics.K_AUDIT:
        kind = 'AUDIT'
        if value.get('event') == 'CMD_REJECTED' and value.get('actor') == 'cmd-gateway':
            detail = value.get('detail') if isinstance(value.get('detail'), dict) else {}
            cmd_id = detail.get('cmdId')
            stored = {'asset': asset, 'cmdId': cmd_id, 'check': detail.get('check'), 'reason_text': detail.get('reason_text')}
            if asset and isinstance(cmd_id, str) and cmd_id:
                kind, identity, semantic = 'REJECT', ['command-reject', cmd_id], stored
            else:
                kind, error = 'INVALID', '명령 관문의 거절 기록에 설비(asset)나 명령 번호(cmdId)가 없습니다'
    elif topic == topics.K_ALERTS:
        aid, state = value.get('alertId'), value.get('state')
        if asset and isinstance(aid, str) and aid.strip() and state in ('RAISE', 'CLEAR'):
            kind, identity = state, ['alert', aid, state]
            # 같은 경보인지는 업무 내용(설비 · 경보 종류 · 이름 · 심각도 · 상태 · 근거)으로 가린다 — 보낸 때(t)는 뺀다(semantic_of). 처음 받은 경보가
            # 정본으로 남으므로 「언제 났는가」는 처음 것 그대로다
            semantic = semantic_of(kind, value)
        else:
            kind, error = 'INVALID', '경보에는 설비(asset) · 경보 번호(alertId) · 상태(state — 발생 RAISE 또는 해제 CLEAR)가 있어야 합니다'
    elif not asset or '_raw' in value:
        kind, error = 'INVALID', '설비 상태에 설비(asset)가 없거나 JSON 객체가 아닙니다'
    elif isinstance(value.get('cmdId'), str) and value['cmdId'] and value.get('result') in ('DONE', 'REJECTED'):
        kind, identity = 'ACK', ['command-ack', value['cmdId']]
        # The PLC repeats its retained ACK in later heartbeats. Changing sensor
        # values or heartbeat timestamps does not change that command's result.
        semantic = semantic_of(kind, value)
    if wire is _DECODED:
        wire_kind='decoded';wire_bytes=json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    elif wire is None:
        wire_kind='tombstone';wire_bytes=b''
    elif isinstance(wire,bytes):
        wire_kind='bytes';wire_bytes=wire
    else:raise ValueError('wire input must be bytes or a Kafka tombstone')
    return dict(source=source,delivery_key=digest(origin),topic=topic, partition_no=partition, offset_no=offset, asset=asset, kind=kind,
                event_key=json.dumps(identity, ensure_ascii=False, separators=(',', ':')),
                payload=stored, payload_sha=digest(stored), semantic_sha=digest(semantic), error=error,
                wire_kind=wire_kind,wire_base64=base64.b64encode(wire_bytes).decode('ascii'),
                wire_sha=hashlib.sha256(wire_bytes).hexdigest())


def kafka_record(record):
    """Must receive bytes before a Kafka value deserializer loses information."""
    raw=record.value
    if raw is not None and not isinstance(raw,bytes):raise ValueError('raw Kafka consumer required')
    try:
        value=json.loads(raw.decode('utf-8')) if raw is not None else {'_raw':None}
        if not isinstance(value,dict):raise ValueError('source JSON must be an object')
        digest(value)
    except (UnicodeDecodeError,ValueError):
        value={'_raw':raw.decode('utf-8',errors='replace') if raw is not None else None}
    return source_record(record.topic,record.partition,record.offset,value,wire=raw)


def conflict_sentence(first, again, kind) -> str:
    """같은 사건 id 로 업무 내용이 다른 원천 사건이 왔을 때 원천(바깥 프로그램 · 설비)에게 돌려주는 문장 — 어느 칸이 다른지와 할 일."""
    first, again = (v if isinstance(v, dict) else {} for v in (first, again))
    differ = sorted(k for k in set(first) | set(again) if k != 't' and first.get(k) != again.get(k))
    what = f"경보 {again.get('alertId')}의 {again.get('state')}" if kind in ('RAISE', 'CLEAR') else f'원천 사건({kind})'
    return (f"{what}를 이미 받았는데 이번에 온 것은 내용이 다릅니다(다른 칸: {', '.join(differ) or '없음'}) — 처음 받은 것을 그대로 둡니다. "
            '같은 사건을 다시 보낼 때는 같은 내용으로, 새 사건이면 새 경보 id(alertId)로 보내세요')


def source_time(payload):
    try:
        t=datetime.fromisoformat(payload['t'].replace('Z','+00:00'))
        return t.astimezone(timezone.utc) if t.tzinfo is not None else None
    except (KeyError,TypeError,AttributeError,ValueError):return None


class PgSourceInbox:
    """Uses the existing PgRepo connection contract; each receipt commits alone.

The caller may acknowledge its Kafka offset only after receive() returns. This
class does not execute a process, issue a command or declare business completion.
"""
    def __init__(self, repo, tenant_id='hyd'):
        self.repo, self.tenant_id = repo, tenant_id

    def receive(self, record, policy=None):
        if getattr(self.repo._local, 'connection', None) is not None:
            raise RuntimeError('source receipt requires its own committed transaction')
        with self.repo._conn() as c:
            return self._receive_on(c, record, policy)

    def receive_many(self, items):
        """A080: deliveries in order on ONE connection, still one committed transaction per receipt. Stops at the first
        failure so the caller never acknowledges past a missing event. Returns (rows, error, states): rows are the receipts
        stored (a prefix of items), error the first failure or None, states the latest plant states if any stored row was a
        status. The live stack at 20x produced ~3.6 status/s while one-connection-per-receipt consumed ~2.4/s and the lag
        only grew."""
        if getattr(self.repo._local, 'connection', None) is not None:
            raise RuntimeError('source receipt requires its own committed transaction')
        rows, error = [], None
        with self.repo._conn() as c:
            for record, policy in items:
                try:
                    rows.append(self._receive_on(c, record, policy))
                except Exception as exc:  # noqa: BLE001 — reported to the caller, which retries this delivery
                    error = exc
                    break
            states = self._latest_states_on(c) if any(r['topic'] == topics.K_STATUS for r, _ in items[:len(rows)]) else None
        return rows, error, states

    def _receive_on(self, c, record, policy):
        record = deepcopy(record)
        if record['kind'] == 'RAISE' and not isinstance(policy, dict):
            raise ValueError('RAISE requires the policy selected at receipt time')
        pinned = deepcopy(policy)
        digest(pinned)  # JSON validity, including no non-finite policy numbers.
        observed_at = source_time(record['payload']) if record['topic'] == topics.K_STATUS else None
        if record['kind'] == 'AUDIT':
            # G3b-9: audit 토픽에서 원천 사건은 관문 거절(REJECT)뿐이다 — 다른 감사 기록(process 자신의 감사 등, 양이 많다)은 행을 만들지 않는다
            return {'id': None, 'topic': record['topic'], 'kind': 'AUDIT', 'asset': record['asset'], 'status': 'NOT_A_SOURCE_EVENT'}
        if record['kind'] == 'STATUS' and observed_at is not None:
            # A-01: 설비 상태 수신의 목적은 「최신 상태」다 — 최신 상태 표만 갱신하고 접수 기록은 남기지 않는다(20배속에서 초당 약 3.6건이
            # 영구 접수 행 + 원문으로 쌓여 학생 PC의 DB 가 끝없이 커졌다). 같은 수신이 다시 와도 시각 비교라 결과가 같다.
            with c.transaction():
                self._keep_latest_state(c, record, observed_at, None)
            return {'id': None, 'topic': record['topic'], 'kind': 'STATUS', 'asset': record['asset'], 'status': 'STATE_ONLY',
                    'source_time': observed_at.isoformat()}
        with c.transaction():
            origin = [self.tenant_id,record['delivery_key']]
            c.execute('select pg_advisory_xact_lock(hashtextextended(%s,0))',
                      (json.dumps(['source-origin', *origin]),))
            prior = c.execute('''select * from process_source_inbox
                where tenant_id=%s and delivery_key=%s for update''', origin).fetchone()
            if prior:
                if any(prior[k]!=record[k] for k in ('payload_sha','wire_kind','wire_sha')):
                    raise ValueError('same Kafka coordinates contain a different payload')
                return self.repo._row(prior)
            c.execute('select pg_advisory_xact_lock(hashtextextended(%s,0))',
                      (json.dumps(['source-event', self.tenant_id, record['event_key']]),))
            first = c.execute('''select * from process_source_inbox
                where tenant_id=%s and event_key=%s and parent_id is null for update''',
                (self.tenant_id, record['event_key'])).fetchone()
            if first and record['kind'] == 'ACK':
                # PLC 는 마지막 명령 응답을 그 뒤 모든 상태 수신(초마다)에 다시 싣는다 — 같은 응답(같은 명령 · 같은 결과)을 이미 받았으면
                # 접수 행을 새로 만들지 않고 최신 상태만 고친다(STATUS 와 같은 규칙). 같은 명령의 다른 결과(CONFLICT)는 내용마다 한 번만 남긴다.
                seen = first if same_event(first, record) else c.execute(
                    '''select id from process_source_inbox where tenant_id=%s and event_key=%s and semantic_sha=%s limit 1''',
                    (self.tenant_id, record['event_key'], record['semantic_sha'])).fetchone()
                if seen:
                    if observed_at is not None:
                        self._keep_latest_state(c, record, observed_at, first['id'])
                    return {'id': None, 'topic': record['topic'], 'kind': 'ACK', 'asset': record['asset'], 'status': 'STATE_ONLY',
                            'receipt_id': seen['id'], 'source_time': observed_at.isoformat() if observed_at else None}
            status, parent, error = ('INVALID' if record['kind'] == 'INVALID' else 'PENDING'), None, record['error']
            if record['kind']=='STATUS':          # 시각 없는 상태만 여기 온다 — 무엇이 잘못 들어왔는지 접수 기록으로 남긴다
                status,error='INVALID','설비 상태에 시간대가 있는 관측 시각(t)이 없습니다'
            if first:
                parent = first['id']
                status = 'DUPLICATE' if same_event(first, record) else 'CONFLICT'
                pinned = first['policy']
                if status == 'CONFLICT':
                    error = conflict_sentence(first['payload'], record['payload'], record['kind'])
            row = c.execute('''insert into process_source_inbox
                (tenant_id,source,delivery_key,topic,partition_no,offset_no,event_key,asset,kind,payload,payload_sha,
                 semantic_sha,policy,status,parent_id,error,wire_kind,wire_base64,wire_sha)
                values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) returning *''',
                (self.tenant_id,record['source'],record['delivery_key'],record['topic'], record['partition_no'], record['offset_no'],
                 record['event_key'], record['asset'], record['kind'], self.repo._Jsonb(record['payload']),
                 record['payload_sha'], record['semantic_sha'], self.repo._Jsonb(pinned), status, parent, error,
                 record['wire_kind'],record['wire_base64'],record['wire_sha'])).fetchone()
            if record['kind']=='ACK' and observed_at is not None:
                self._keep_latest_state(c, record, observed_at, row['id'])
            return self.repo._row(row)

    def _keep_latest_state(self, c, record, observed_at, receipt_id):
        """설비별 최신 상태 한 줄 — 더 새 원천 시각일 때만 바꾼다. receipt_id 는 ACK 접수(상태만 온 수신은 없음)."""
        c.execute('''insert into process_source_state(tenant_id,asset,source_time,receipt_id,payload)
            values(%s,%s,%s,%s,%s) on conflict(tenant_id,asset) do update set
            source_time=excluded.source_time,receipt_id=excluded.receipt_id,payload=excluded.payload
            where process_source_state.source_time<excluded.source_time''',
            (self.tenant_id,record['asset'],observed_at,receipt_id,self.repo._Jsonb(record['payload'])))

    def latest_states(self):
        with self.repo._conn() as c:
            return self._latest_states_on(c)

    def _latest_states_on(self, c):
        return {r['asset']:r['payload'] for r in c.execute(
            'select asset,payload from process_source_state where tenant_id=%s',(self.tenant_id,)).fetchall()}

    def get(self, receipt_id):
        with self.repo._conn() as c:
            return self.repo._row(c.execute('select * from process_source_inbox where tenant_id=%s and id=%s',
                                           (self.tenant_id, receipt_id)).fetchone())

    def list(self, *, before_id=None, limit=100, status=None):
        """최근 접수부터. before_id 를 주면 그보다 앞선 것부터 이어서 — 전에는 처음 접수부터 줘, 방금 온 경보를 보려면 끝까지 넘겨야 했다."""
        if type(limit) is not int or not 1 <= limit <= 500:
            raise ValueError('limit은 1~500 사이여야 합니다')
        if before_id is not None and (type(before_id) is not int or before_id < 1):
            raise ValueError('before_id는 1 이상의 접수 번호여야 합니다')
        if status is not None and status not in {'PENDING','CLAIMED','HANDLED','WAITING','FAILED','DUPLICATE','CONFLICT','INVALID'}:
            raise ValueError(f'접수 상태에 없는 값입니다: {status}')
        with self.repo._conn() as c:
            return [self.repo._row(r) for r in c.execute('''select * from process_source_inbox
                where tenant_id=%s and (%s::bigint is null or id<%s) and (%s::text is null or status=%s) order by id desc limit %s''',
                (self.tenant_id,before_id,before_id,status,status,limit)).fetchall()]

    def _standalone(self):
        if getattr(self.repo._local, 'connection', None) is not None:
            raise RuntimeError('source processing requires its own committed transaction')

    @staticmethod
    def _seconds(value):
        if type(value) is not int or not 1 <= value <= 3600:
            raise ValueError('duration must be an integer between 1 and 3600 seconds')
        return value

    def claim(self, owner, *, lease_s=60, max_failures=3):
        """One live receipt per asset; unrelated assets may run concurrently.

        WAITING does not block a later RAISE that can satisfy an unmatched CLEAR.
        Lease expiry is a failed attempt, never evidence of successful handling.
        """
        self._standalone();self._seconds(lease_s)
        if not isinstance(owner,str) or not owner.strip():
            raise ValueError('claim owner required')
        if type(max_failures) is not int or not 1 <= max_failures <= 100:
            raise ValueError('max_failures must be between 1 and 100')
        with self.repo._conn() as c, c.transaction():
            # Serialize only the short scheduling decision, not business work.
            # SKIP LOCKED alone cannot exclude another pending row of one asset.
            c.execute('select pg_advisory_xact_lock(hashtextextended(%s,0))',
                      (json.dumps(['source-scheduler',self.tenant_id]),))
            c.execute('''update process_source_inbox set
                status=case when failures+1 >= %s then 'FAILED' else 'PENDING' end,
                failures=failures+1,owner=null,claim_token=null,lease_until=null,
                error='처리하던 중에 끊겨 다시 처리합니다',next_attempt_at=now(),
                history=history || jsonb_build_array(jsonb_build_object(
                    'event','lease_expired','at',now(),'owner',owner,'token',claim_token,'attempt',attempts))
                where tenant_id=%s and status='CLAIMED' and lease_until<=now()''',
                (max_failures,self.tenant_id))
            row=c.execute('''select r.id from process_source_inbox r
                where r.tenant_id=%s and r.status in ('PENDING','WAITING') and r.next_attempt_at<=now()
                  and not exists(select 1 from process_source_inbox live
                    where live.tenant_id=r.tenant_id and live.asset is not distinct from r.asset
                      and live.status='CLAIMED' and live.lease_until>now())
                order by r.id limit 1 for update of r''',(self.tenant_id,)).fetchone()
            if row is None:return None
            token=str(uuid.uuid4())
            return self.repo._row(c.execute('''update process_source_inbox set status='CLAIMED',
                owner=%s,claim_token=%s,lease_until=now()+(%s*interval '1 second'),attempts=attempts+1,
                history=history || jsonb_build_array(jsonb_build_object(
                    'event','claimed','at',now(),'owner',%s::text,'token',%s::text,'attempt',attempts+1))
                where tenant_id=%s and id=%s returning *''',
                (owner,token,lease_s,owner,token,self.tenant_id,row['id'])).fetchone())

    def _owned(self, receipt, assignments, params):
        self._standalone()
        with self.repo._conn() as c:
            return self.repo._row(c.execute('update process_source_inbox set '+assignments+'''
                where tenant_id=%s and id=%s and status='CLAIMED' and owner=%s
                  and claim_token=%s and lease_until>now() returning *''',
                (*params,self.tenant_id,receipt['id'],receipt['owner'],receipt['claim_token'])).fetchone())

    def renew(self, receipt, *, lease_s=60):
        self._seconds(lease_s)
        return self._owned(receipt,"lease_until=now()+(%s*interval '1 second')",(lease_s,))

    def finish(self, receipt, result):
        if not isinstance(result,dict):raise ValueError('observed handling result required')
        digest(result)
        return self._owned(receipt,'''status='HANDLED',result=%s,handled_at=now(),error=null,
            history=history || jsonb_build_array(jsonb_build_object('event','handled','at',now(),
                'owner',owner,'token',claim_token,'attempt',attempts)),
            owner=null,claim_token=null,lease_until=null''',(self.repo._Jsonb(result),))

    def defer(self, receipt, reason, *, delay_s=5, result=None):
        """An unmatched CLEAR/ACK waits visibly without consuming failure budget."""
        self._seconds(delay_s)
        if not isinstance(reason,str) or not reason.strip():raise ValueError('waiting reason required')
        digest(result)
        return self._owned(receipt,'''status='WAITING',error=%s,result=%s,
            next_attempt_at=now()+(%s*interval '1 second'),
            history=history || jsonb_build_array(jsonb_build_object('event','waiting','at',now(),
                'owner',owner,'token',claim_token,'reason',%s::text)),
            owner=null,claim_token=null,lease_until=null''',
            (reason,self.repo._Jsonb(result),delay_s,reason))

    def fail(self, receipt, error, *, delay_s=5, max_failures=3):
        self._seconds(delay_s)
        if not isinstance(error,str) or not error.strip():raise ValueError('failure evidence required')
        if type(max_failures) is not int or not 1<=max_failures<=100:raise ValueError('invalid failure limit')
        return self._owned(receipt,'''status=case when failures+1 >= %s then 'FAILED' else 'PENDING' end,
            failures=failures+1,error=%s,next_attempt_at=now()+(%s*interval '1 second'),
            history=history || jsonb_build_array(jsonb_build_object('event','failed_attempt','at',now(),
                'owner',owner,'token',claim_token,'error',%s::text,'attempt',attempts)),
            owner=null,claim_token=null,lease_until=null''',(max_failures,error,delay_s,error))

    def retry_failed(self, receipt_id, *, by, reason):
        self._standalone()
        if any(not isinstance(v,str) or not v.strip() for v in (by,reason)):
            raise ValueError('explicit retry actor and reason required')
        with self.repo._conn() as c:
            return self.repo._row(c.execute('''update process_source_inbox set status='PENDING',
                failures=0,next_attempt_at=now(),
                history=history || jsonb_build_array(jsonb_build_object('event','explicit_retry',
                    'at',now(),'by',%s::text,'reason',%s::text,'prior_failures',failures))
                where tenant_id=%s and id=%s and status='FAILED' returning *''',
                (by,reason,self.tenant_id,receipt_id)).fetchone())
