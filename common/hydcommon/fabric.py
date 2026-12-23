"""A11 데이터 패브릭 미니 — 업무 DB(Supabase `ent`)와 시계열 DB(TimescaleDB)를 읽기 전용으로 한 질문에 묶는다.

"데이터 패브릭은 구현하지 않고 후반 설명만"(회의 L63~67·L447)을 사용자 확정 TODO A11(2026-10-08 밤, "todo 다
구현")에 따라 **가볍게** 구현한 것이다. 새 서비스(MindsDB 등) 없이 이미 있는 두 전용 읽기 계정(hyd_enterprise_reader ·
hyd_timeseries_reader)과 같은 SQL 가드(hydcommon.sql_read)를 쓴다. 참고: ontology-studio의 데이터소스 기반 가상 클래스
(openspec/changes/add-datasource-backed-virtual-classes/design.md — 인스턴스 0건 저장, 질의 시점에 원천을 읽음, 행 제한은 호출자가
아니라 바인더가 붙임)와 ontologic data-fabric(MindsDB 카탈로그). HYD는 원천이 둘뿐이라 카탈로그는 각 DB의 시스템 카탈로그를
직접 읽는다.

  1 원천(SOURCES)     : 업무 DB(ent) · 옛 설비 DB(legacy, 같은 업무 DB 안) · 시계열 DB — 연결 상태 · 표 · 열 · 샘플. 실패는 사람이 읽을 사유(failure_reason)로.
  2 클래스 ↔ 표·열     : 온톨로지 클래스의 식별 키(CLASS_KEYS)와 InputData의 원천 링크(SOURCED_FROM · DDL 적재로 생긴 물리 바인딩)를
                        살아 있는 카탈로그에 대어 OK · MISSING을 판정한다. 이름으로 의미를 추측하지 않는다.
  3 묶어 보기         : 설비 하나 → 두 원천의 연결된 값을 출처(원천 · 표 · 열 · 조건 · 실행 SQL · 관측 시각)와 함께 합침,
                        정의된 교차 조회(CROSS_QUERIES), 에이전트가 쓴 SELECT(원천별 가드). 모두 읽기 전용 트랜잭션 · 5초 · 행 제한.

연결은 주입한다(connect={source: callable}, graph=callable(cypher, **params)). process(포털 API)와 dmn-mcp(fabric_query 도구)가
같은 코드를 쓴다.
"""
from __future__ import annotations

import os
from contextlib import contextmanager
from datetime import date, datetime, time, timezone
from decimal import Decimal
from uuid import UUID

import psycopg

from .enterprise import ReaderRoleRefused, reader_connection
from .pg import DbUnreachable
from .sql_read import MAX_ROWS, TIMESERIES_FUNCTIONS, SqlRejected, guard

from .data_sources import ENT, LEGACY, SOURCES, TS, TS_MEANINGS, TS_TABLES      # 원천 표의 정본(가져올 것이 없는 모듈 — 워커도 읽는다)

#: DDL 적재(업무 데이터 연결)가 입력을 이을 수 있는 원천 = 업무 DB(Supabase) 안의 스키마. 미리보기의 원천 고르기 · DDL 동기화가 이것을 본다.
DDL_SOURCES = (ENT, LEGACY)
SAMPLE_MAX = 20
#: 이 포털의 원천에 없는 표를 만났을 때 할 일(표 정의 올리기 · 지식 지도 ↔ 표 · 열) — 학생 시스템의 값은 원천을 더하지 않고 도구 서버로 읽는다
OWN_SYSTEM = '내 시스템의 값은 「AI 에이전트 › 도구 연결」에서 내 도구 서버를 등록해 읽습니다.'
RECENT = "time > now() - interval '10 minutes'"

# 온톨로지 클래스의 식별 키 ↔ 원천 열. 값(정답)이 아니라 구조(어느 열이 같은 것을 가리키나)다.
CLASS_KEYS = (
    dict(klass='Asset', label='설비', key='code', key_label='설비 코드', source=ENT, table='assets', column='code'),
    dict(klass='Asset', label='설비', key='code', key_label='설비 코드', source=TS, table='tag_1s', column='asset', recent=True),
    dict(klass='Sensor', label='센서', key='tag', key_label='태그', source=TS, table='tag_1s', column='name', recent=True),
    dict(klass='Actuator', label='구동기 설정값', key='resource', key_label='설정값 태그', source=TS, table='tag_1s', column='name', recent=True),
    dict(klass='Part', label='부품', key='partNo', key_label='부품 번호', source=ENT, table='parts', column='part_no'),
    dict(klass='Supplier', label='공급사', key='id', key_label='공급사 식별자', source=ENT, table='suppliers', column='id'),
)
# other: 이 시스템이 운영하는 설비(Asset -HAS_COMPONENT-> 구성 요소)를 재지 않는 센서 — 문서가 새 항목으로 넣은 다른 설비의 센서다(procsvc/manual_knowledge 머리말).
# 그 태그는 이 시스템의 수집 계약 밖이라 시계열 DB에 없고, 그 값은 그 설비 시스템을 연결한 도구 서버가 낸다 — 원천에서 찾지 않고 그 까닭(OTHER_EQUIPMENT)과 함께 따로 싣는다
CLASS_Q = """MATCH (n) WHERE n:Asset OR n:Sensor OR n:Actuator OR n:Part OR n:Supplier
RETURN [l IN labels(n) WHERE l IN ['Asset','Sensor','Actuator','Part','Supplier']][0] AS klass, n.id AS id, n.name AS name,
       n.code AS code, n.tag AS tag, n.unit AS unit, n.resource AS resource, n.partNo AS partNo,
       n:Sensor AND NOT EXISTS { MATCH (:Asset)-[:HAS_COMPONENT]->(:Component)-[:MONITORED_BY]->(n) } AS other
ORDER BY klass, id"""
OTHER_EQUIPMENT = ('다른 설비의 센서라 시계열 DB에 없습니다. 이 시스템은 자기가 운영하는 설비의 값만 모읍니다. '
                   '그 값은 그 설비의 시스템을 연결한 도구 서버로 읽습니다')
def inputs_query() -> str:
    """판단 입력 데이터와 출처 질의 — 정본은 템플릿 it/neo4j/templates/t3_inputs.cypher 하나(agent · dmn-mcp 의 판단 입력 도구와 같은 파일).
    이미지는 /srv/templates(KG_TEMPLATES — process · dmn-mcp · agent Dockerfile 이 같은 폴더를 넣는다). 없으면 그 자리와 함께 실패한다."""
    from pathlib import Path
    path = Path(os.getenv("KG_TEMPLATES", "/srv/templates")) / "t3_inputs.cypher"
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise RuntimeError(f"판단 입력 질의 템플릿이 없습니다: {path} (KG_TEMPLATES — 이미지에 it/neo4j/templates를 넣는다)") from None


# 교차 조회의 기준값 = 그 조회가 이름으로 가리킨 이상 패턴(code)이 그 입력(variable)에 건 상한. 전에는 그 입력을 > 로 검사하는 패턴 가운데 id 차례로
# 첫째를 골라, 같은 입력을 보는 패턴이 하나 더 생기면 기준이 말없이 그 패턴의 값으로 바뀌었다(전수검사 06-14).
LIMIT_Q = """MATCH (p:AnomalyPattern {code: $pattern})-[t:TESTS]->(i:InputData {variable: $variable}) WHERE t.operator IN ['>', '>=']
RETURN p.name AS pattern, t.operator AS operator, t.value AS value, t.unit AS unit ORDER BY t.value"""

# 정의된 교차 조회: 한 질문 = 원천별 SELECT 몇 개(모두 가드 통과) + 그 결과에서 고른 답. 답은 계산하지 않고 원천 값을 그대로 옮긴다.
CROSS_QUERIES = {
    'due-vs-temp': dict(
        title='납기가 걸린 오더와 지금 설비 상태',
        question='이 설비가 돌리는 생산오더의 납기는 얼마나 남았고, 지금 유온과 펌프 부하는 어떤가?',
        parts=[dict(id='orders', source=ENT, purpose='MES 생산오더 — 납기 일시, 남은 시간, 시간당 생산 가치',
                    sql="select order_id, customer, due_at, round(extract(epoch from (due_at - now())) / 3600, 2) as due_in_h, "
                        "hour_value, remaining_qty, status from ent.production_orders where asset = %(asset)s order by due_at"),
               dict(id='contract', source=ENT, purpose='ERP 계약 — 납기 지연 시 시간당 보상과 고객 등급',
                    sql="select sales_order, customer_tier, penalty_per_h from ent.sales_contracts where asset = %(asset)s"),
               dict(id='now', source=TS, purpose='센서 최신값 — 유온(TS1) · 펌프 부하 설정(LoadSP), 최근 10분',
                    sql="select name, value, time from tag_1s where asset = %(asset)s and name in ('TS1', 'LoadSP') "
                        "and " + RECENT + " order by time desc limit 20")],
        answer=[('가장 이른 납기 오더', 'orders', ('first', 'order_id'), None),
                ('납기까지', 'orders', ('first', 'due_in_h'), 'h'),
                ('시간당 생산 가치', 'orders', ('first', 'hour_value'), '만 원'),
                ('지연 시 시간당 보상', 'contract', ('first', 'penalty_per_h'), '만 원'),
                ('지금 유온', 'now', ('latest', 'TS1'), '℃'),
                ('펌프 부하 설정', 'now', ('latest', 'LoadSP'), '%')]),
    'hot-lots-vs-ts1': dict(
        title='고온 구간 로트와 실제 유온 기록',
        question='품질 시스템이 고온 구간으로 기록한 로트와, 시계열에 남은 최근 60분 유온이 기준을 넘은 시간은 어떤가?',
        params={'ts1_limit': ('COOLER_DEGRADATION', 'ts1')},      # 고온 구간의 기준 = 쿨러 성능 저하 패턴의 유온 상한
        parts=[dict(id='lots', source=ENT, purpose='QMS 고온 구간 로트 — 기록된 고온 시간(분), 출하 대기 로트 · 수량 · 클레임 위험',
                    sql="select hot_min, auto_lot, auto_qty, auto_claim, gen_lot, gen_qty from ent.quality_profiles where asset = %(asset)s"),
               dict(id='ts1', source=TS, purpose='TS1이 기준(지식 그래프의 이상 패턴 임계치)을 넘은 분 수 · 최고값, 최근 60분',
                    sql="select count(distinct time_bucket('1 minute', time)) filter (where value > %(ts1_limit)s) as minutes_over, "
                        "max(value) as peak, count(*) as samples from tag_1s where asset = %(asset)s and name = 'TS1' "
                        "and time > now() - interval '60 minutes'")],
        answer=[('QMS 기록 고온 시간', 'lots', ('first', 'hot_min'), '분'),
                ('출하 대기 로트', 'lots', ('first', 'auto_lot'), None),
                ('출하 대기 수량', 'lots', ('first', 'auto_qty'), '개'),
                ('클레임 위험', 'lots', ('first', 'auto_claim'), '만 원'),
                ('시계열: 기준 초과 시간 (최근 60분)', 'ts1', ('first', 'minutes_over'), '분'),
                ('시계열: 최고 유온 (최근 60분)', 'ts1', ('first', 'peak'), '℃')]),
    'maintenance-vs-vibration': dict(
        title='정비 이력과 최근 진동 추세',
        question='이 설비의 최근 정비 작업은 언제 무엇이었고, 최근 30분 팬 진동은 오르고 있는가?',
        parts=[dict(id='history', source=ENT, purpose='CMMS 과거 정비 요청 — 작업 번호 · 내용 · 수행 일시(최근 5건)',
                    sql="select wo, task, performed_at from ent.maintenance_history where asset = %(asset)s order by performed_at desc limit 5"),
               dict(id='vs1', source=TS, purpose='팬 진동(VS1) 5분 평균 · 최고, 최근 30분',
                    sql="select time_bucket('5 minutes', time) as bucket, round(avg(value)::numeric, 3) as vs1_avg, "
                        "round(max(value)::numeric, 3) as vs1_max from tag_1s where asset = %(asset)s and name = 'VS1' "
                        "and time > now() - interval '30 minutes' group by 1 order by 1")],
        answer=[('최근 정비 요청', 'history', ('first', 'wo'), None),
                ('작업 내용', 'history', ('first', 'task'), None),
                ('수행 일시', 'history', ('first', 'performed_at'), None),
                ('진동 5분 평균 (처음 구간)', 'vs1', ('first', 'vs1_avg'), 'mm/s'),
                ('진동 5분 평균 (마지막 구간)', 'vs1', ('last', 'vs1_avg'), 'mm/s')]),
}


class SourceUnavailable(RuntimeError):
    """A source cannot be read; `reason` is the sentence a person reads."""
    def __init__(self, reason: str, detail: str = ''):
        super().__init__(reason)
        self.reason, self.detail = reason, detail


class FabricUnavailable(RuntimeError):
    """Every source a request needed failed: no partial answer exists (never an empty success)."""


def first_line(exc: BaseException) -> str:
    text = str(exc).strip()
    return (text.splitlines()[0] if text else type(exc).__name__)[:200]


#: Server errors by SQLSTATE (the server's own code, not its wording).
SQLSTATE_REASONS = {
    '28P01': '읽기 전용 계정 인증에 실패했습니다 (계정 · 비밀번호 확인)',
    '3D000': '데이터베이스 이름이 없습니다 (연결 주소의 DB 이름 확인)',
    '22023': '읽기 전용 계정이 DB에 없습니다 (읽기 계정을 만드는 초기화 SQL 적용 확인)',     # set role 에 없는 역할
    '57014': '연결 또는 조회 시간이 초과됐습니다 (5초)',
    '42501': '읽기 권한이 없는 표입니다',
    '25006': '읽기 전용 연결이라 쓰기를 거부했습니다',
}
# A connection that never reached a session has no SQLSTATE: psycopg 3 reports it as OperationalError with libpq's or its own
# connect message. Those few fixed phrases are the only text still read, in this one table.
CONNECT_REASONS = (
    (('password authentication failed',), SQLSTATE_REASONS['28P01']),
    (('does not exist',), None),                     # role or database — told apart below
    (('failed to resolve host', 'translate host name', 'name or service not known', 'nodename nor servname'),
     'DB 주소(호스트 이름)를 찾을 수 없습니다'),
    (('timeout expired', 'timed out'), SQLSTATE_REASONS['57014']),
    (('connection refused', 'could not connect', 'connection to server', 'server closed'),
     'DB 서버에 연결할 수 없습니다 (서버가 켜져 있는지 · 주소 · 포트 확인)'),
)


def failure_reason(exc: BaseException) -> str:
    """Connection/read failure → the Korean sentence a person reads (raw text stays in `detail`). Judged by exception type
    and SQLSTATE; only a connection that failed before any session is judged by its connect message (CONNECT_REASONS)."""
    if isinstance(exc, SourceUnavailable):
        return exc.reason
    if isinstance(exc, DbUnreachable) and exc.__cause__ is not None:
        exc = exc.__cause__        # 다시 맺어 봐도 안 된 연결 — 까닭은 마지막 연결 오류의 원문으로 가른다(아래)
    if isinstance(exc, ReaderRoleRefused):
        return '전용 읽기 계정이 아닌 계정으로 연결돼 거부했습니다 (쓰기 권한이 있는 계정은 쓰지 않습니다)'
    state = getattr(exc, 'sqlstate', None)
    if state in SQLSTATE_REASONS:
        return SQLSTATE_REASONS[state]
    if isinstance(exc, psycopg.OperationalError) and state is None:
        low = str(exc).lower()
        for words, reason in CONNECT_REASONS:
            if any(w in low for w in words):
                if reason is None:
                    reason = (SQLSTATE_REASONS['3D000'] if 'database' in low else
                              '읽기 전용 계정이 DB에 없습니다 (읽기 계정을 만드는 초기화 SQL 적용 확인)')
                return reason
    return 'DB 오류: ' + first_line(exc)


def jsonable(value):
    """DB scalar → JSON value. Decimal stays exact when integral, else a float (display); times as ISO text."""
    if value is None or isinstance(value, (bool, int, str, float)):
        return value
    if isinstance(value, Decimal):
        return int(value) if value == value.to_integral_value() else float(value)
    if isinstance(value, (datetime, date, time)):
        return value.isoformat()
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, dict):
        return {k: jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [jsonable(v) for v in value]
    return str(value)


def ident(name: str) -> str:
    if not isinstance(name, str) or not name or '\x00' in name:
        raise ValueError('잘못된 SQL 식별자')
    return '"' + name.replace('"', '""') + '"'


def guard_for(source: str, sql: str, limit: int) -> str:
    """The same read-only SELECT contract per source: ent tables only / the three time-series tables only."""
    if source in DDL_SOURCES:
        return guard(sql, limit, schema=SOURCES[source]['schema'])
    if source == TS:
        return guard(sql, limit, schema='public', tables=frozenset(TS_TABLES), functions=TIMESERIES_FUNCTIONS)
    raise ValueError(f'등록되지 않은 원천: {source}')


def env_connectors(env=None) -> dict:
    env = os.environ if env is None else env

    def make(source):
        names = SOURCES[source]['env']
        def connect():
            dsn = next((env.get(n) for n in names if env.get(n)), None)
            if not dsn:
                raise SourceUnavailable(f"연결 설정이 없습니다 ({' 또는 '.join(names)} 환경변수)")
            return reader_connection(dsn, SOURCES[source]['role'])
        return connect
    return {s: make(s) for s in SOURCES}


# 외래 키는 표에만 걸린다. 읽을 수 없는 표를 대신하는 뷰(ent.production_orders — 센 수량이 든 표는 감추고 지금 잔량을 낸다)는 그 표의 외래 키를 이어받은 것으로
# 본다. 읽을 수 있는 표 위의 뷰(pm_status)는 원래 표가 이미 있으니 이어받지 않는다(같은 값이 두 번 나오지 않게).
# 다른 표가 그 감춘 표를 가리키면 뷰의 이름으로 말한다 — 읽는 사람 · 에이전트가 볼 수 없는 이름을 찾지 않게.
CATALOG_SQL = """select c.relname, obj_description(c.oid, 'pg_class'), c.relkind, a.attname, format_type(a.atttypid, a.atttypmod),
  not a.attnotnull, col_description(c.oid, a.attnum),
  exists(select 1 from pg_constraint k where k.conrelid=c.oid and k.contype='p' and a.attnum = any(k.conkey)),
  (select case when has_table_privilege(fc.oid, 'SELECT') then fc.relname else coalesce((select v.relname from pg_class v
       join pg_rewrite w on w.ev_class=v.oid join pg_depend d on d.classid='pg_rewrite'::regclass and d.objid=w.oid
      where v.relkind='v' and v.relnamespace=fc.relnamespace and d.refclassid='pg_class'::regclass and d.refobjid=fc.oid
        and has_table_privilege(v.oid, 'SELECT') limit 1), fc.relname) end || '.' || fa.attname
     from pg_constraint k join pg_class fc on fc.oid=k.confrelid
     join pg_attribute fa on fa.attrelid=k.confrelid and fa.attnum=k.confkey[1]
     join pg_attribute ka on ka.attrelid=k.conrelid and ka.attnum=k.conkey[1]
   where k.contype='f' and array_length(k.conkey, 1)=1 and ka.attname=a.attname
     and (k.conrelid=c.oid or (c.relkind='v' and not has_table_privilege(k.conrelid, 'SELECT') and exists (
       select 1 from pg_rewrite w join pg_depend d on d.classid='pg_rewrite'::regclass and d.objid=w.oid
        where w.ev_class=c.oid and d.refclassid='pg_class'::regclass and d.refobjid=k.conrelid and d.refobjsubid=ka.attnum))) limit 1)
from pg_class c join pg_namespace n on n.oid=c.relnamespace
  join pg_attribute a on a.attrelid=c.oid and a.attnum>0 and not a.attisdropped
where n.nspname = %(schema)s and c.relkind in ('r','p','v','m') and has_table_privilege(c.oid, 'SELECT')
  and (%(tables)s::text[] is null or c.relname = any(%(tables)s::text[]))
order by c.relname, a.attnum"""


class Fabric:
    def __init__(self, connect: dict | None = None, graph=None):
        self._connect = connect if connect is not None else env_connectors()
        self._graph = graph

    # ------------------------------------------------------------------ connections
    @contextmanager
    def _session(self, source: str):
        if source not in SOURCES:
            raise ValueError(f'등록되지 않은 원천: {source}')
        conn = self._connect[source]()
        try:
            with conn.cursor() as cur:
                cur.execute('set transaction read only')
                cur.execute("set local statement_timeout = '5000ms'")
                cur.execute("set local lock_timeout = '1000ms'")
                yield cur
        finally:
            try:
                conn.rollback()
            finally:
                conn.close()

    @staticmethod
    def _fail(exc) -> dict:
        return {'ok': False, 'reason': failure_reason(exc), 'detail': first_line(exc)}

    def _tables(self, cur, source: str) -> list[dict]:
        s = SOURCES[source]
        cur.execute(CATALOG_SQL, {'schema': s['schema'], 'tables': list(s['tables']) if s.get('tables') else None})
        tables: dict[str, dict] = {}
        for rel, comment, kind, col, typ, nullable, ccomment, pk, fk in cur.fetchall():
            if source == TS:
                comment, columns = TS_MEANINGS[rel]
                ccomment = columns.get(col)
            t = tables.setdefault(rel, {'name': rel, 'comment': comment, 'kind': {'r': '표', 'p': '표', 'v': '뷰', 'm': '집계 뷰'}.get(kind, kind),
                                        'columns': []})
            t['columns'].append({'name': col, 'type': typ, 'nullable': nullable, 'comment': ccomment, 'pk': pk, 'fk': fk})
        return list(tables.values())

    def _graph_rows(self, cypher: str, **params) -> list[dict]:
        if self._graph is None:
            raise SourceUnavailable('지식 그래프 연결이 설정되지 않았습니다')
        return self._graph(cypher, **params)

    # ------------------------------------------------------------------ 1 원천
    def sources(self) -> list[dict]:
        out = []
        for sid, s in SOURCES.items():
            row = {k: s[k] for k in ('id', 'label', 'engine', 'schema', 'role', 'about')}
            try:
                with self._session(sid) as cur:
                    cur.execute("select current_user, current_setting('transaction_read_only'), current_database(), now()")
                    user, ro, db, now = cur.fetchone()
                    tables = self._tables(cur, sid)
                row.update(ok=True, user=user, read_only=ro == 'on', database=db, checked_at=jsonable(now),
                           tables=[{'name': t['name'], 'comment': t['comment'], 'kind': t['kind'], 'columns': len(t['columns'])} for t in tables])
            except (psycopg.Error, RuntimeError, OSError) as e:
                row.update(self._fail(e))
            out.append(row)
        return out

    def tables(self, source: str) -> dict:
        with self._session(source) as cur:
            return {'source': source, 'label': SOURCES[source]['label'], 'schema': SOURCES[source]['schema'],
                    'tables': self._tables(cur, source)}

    def sample(self, source: str, table: str, limit: int = 5) -> dict:
        """Newest rows of one catalog table. The table name must be in the live reader-visible catalog (no free text reaches SQL)."""
        n = _limit(limit, SAMPLE_MAX)
        with self._session(source) as cur:
            known = {t['name']: t for t in self._tables(cur, source)}
            if table not in known:
                raise ValueError(f"{SOURCES[source]['label']}에서 읽을 수 있는 표가 아닙니다: {table}")
            cols = [c['name'] for c in known[table]['columns']]
            order = next((c for c in ('time', 'bucket', 'created_at', 't', 'performed_at') if c in cols), None)
            target = ident(SOURCES[source]['schema']) + '.' + ident(table)
            where = f" where {ident(order)} > now() - interval '1 day'" if source == TS and order else ''
            statement = f"select * from {target}{where}{(' order by ' + ident(order) + ' desc') if order else ''} limit {n}"
            cur.execute(statement)
            columns = [d.name for d in cur.description]
            rows = [[jsonable(v) for v in r] for r in cur.fetchall()]
        return {'source': source, 'label': SOURCES[source]['label'], 'table': table, 'statement': statement,
                'columns': columns, 'rows': rows, 'row_count': len(rows), 'row_limit': n}

    # ------------------------------------------------------------------ 2 클래스 ↔ 표·열
    def links(self) -> dict:
        graph, inputs_q = {'ok': True}, inputs_query()
        try:
            nodes, inputs = self._graph_rows(CLASS_Q), self._graph_rows(inputs_q)
        except Exception as e:  # noqa: BLE001 — neo4j driver errors have no common base we import here
            graph, nodes, inputs = self._fail(e), [], []
        live, keys_found = {}, {}
        own = [n for n in nodes if not n.get('other')]          # 다른 설비의 센서는 원천에서 찾지 않는다(CLASS_Q other)
        for sid in SOURCES:
            try:
                with self._session(sid) as cur:
                    tables = {t['name']: {c['name']: c for c in t['columns']} for t in self._tables(cur, sid)}
                    for b in (b for b in CLASS_KEYS if b['source'] == sid and b['table'] in tables and b['column'] in tables[b['table']]):
                        wanted = sorted({n[b['key']] for n in own if n['klass'] == b['klass'] and n.get(b['key'])})
                        if wanted:
                            recent = f' and {RECENT}' if b.get('recent') else ''
                            cur.execute(f"select distinct {ident(b['column'])} from {ident(SOURCES[sid]['schema'])}.{ident(b['table'])} "
                                        f"where {ident(b['column'])} = any(%(keys)s){recent}", {'keys': wanted})
                            keys_found[(b['klass'], sid, b['table'], b['column'])] = {r[0] for r in cur.fetchall()}
                live[sid] = {'ok': True, 'tables': tables}
            except (psycopg.Error, RuntimeError, OSError) as e:
                live[sid] = self._fail(e)
        classes = []
        for b in CLASS_KEYS:
            src = live[b['source']]
            wanted = [n for n in own if n['klass'] == b['klass'] and n.get(b['key'])]
            other = [{'id': n['id'], 'name': n.get('name'), 'key': n[b['key']]} for n in nodes if n.get('other') and n['klass'] == b['klass'] and n.get(b['key'])]
            row = {'klass': b['klass'], 'label': b['label'], 'key': b['key'], 'key_label': b['key_label'], 'source': b['source'],
                   'source_label': SOURCES[b['source']]['label'], 'table': b['table'], 'column': b['column'],
                   'window': '최근 10분 관측' if b.get('recent') else None, 'instances': len(wanted),
                   **({'other': other, 'other_reason': OTHER_EQUIPMENT} if other else {})}
            if not src['ok']:
                row.update(state='SOURCE_DOWN', reason=src['reason'])
            elif b['table'] not in src['tables'] or b['column'] not in src['tables'][b['table']]:
                row.update(state='MISSING', reason='원천에 이 표나 열이 없습니다')
            else:
                found = keys_found.get((b['klass'], b['source'], b['table'], b['column']), set())
                row.update(state='OK', matched=[{'id': n['id'], 'name': n.get('name'), 'key': n[b['key']]} for n in wanted if n[b['key']] in found],
                           unmatched=[{'id': n['id'], 'name': n.get('name'), 'key': n[b['key']]} for n in wanted if n[b['key']] not in found])
            classes.append(row)
        return {'graph': graph, 'sources': {s: ({'ok': True} if v['ok'] else {k: v[k] for k in ('ok', 'reason', 'detail')}) for s, v in live.items()},
                'classes': classes, 'inputs': [self._input_link(i, live) for i in inputs]}

    @staticmethod
    def _input_link(i: dict, live: dict) -> dict:
        row = {k: i.get(k) for k in ('id', 'name', 'variable', 'source', 'sourceName', 'sourceKind', 'sourceState')}
        if i.get('table') and i.get('column'):
            sid = i.get('datasource')
            row.update(binding='physical', datasource=sid, source_label=SOURCES[sid]['label'] if sid in SOURCES else sid,
                       table=i['table'], column=i['column'], key=i.get('assetColumn'), derive=i.get('derive'), how='업무 DB 표 정의로 연결한 열')
            src = live.get(sid)
            if sid not in DDL_SOURCES or i.get('schema') != SOURCES[sid]['schema']:
                row.update(state='UNREGISTERED', reason=f"등록된 원천({' · '.join(f"{SOURCES[d]['label']} {SOURCES[d]['schema']}" for d in DDL_SOURCES)} 스키마)이 아닌 연결입니다")
            elif not src['ok']:
                row.update(state='SOURCE_DOWN', reason=src['reason'])
            elif i['table'] not in src['tables']:
                row.update(state='MISSING', reason='이 포털이 읽는 DB에 없는 표입니다. ' + OWN_SYSTEM)
            elif i['column'] not in src['tables'][i['table']]:
                row.update(state='MISSING', reason='그 표에서 이 열이 없어졌습니다. 바뀐 표 정의를 「지식 › 문서 등록」에서 다시 적재하세요.')
            else:
                row.update(state='OK' if i.get('sourceState') in (None, 'OK') else i['sourceState'])
        elif i.get('sourceKind') == 'Sensor' and i.get('tag'):
            src = live[TS]
            row.update(binding='sensor', datasource=TS, source_label=SOURCES[TS]['label'], table='tag_1s', column='value', key='asset',
                       where=f"name = '{i['tag']}'", how='센서 태그의 1초 기록')
            row.update(state='OK' if src['ok'] else 'SOURCE_DOWN', **({} if src['ok'] else {'reason': src['reason']}))
        else:
            owner = next((sid for sid, s in SOURCES.items() if i.get('source') in s['systems']), None)
            if owner == ENT:
                row.update(binding='system', datasource=ENT, state='UNBOUND',
                           reason='출처 시스템만 정해져 있습니다. 표와 열은 「지식 › 문서 등록」의 「업무 DB 표 정의」에서 정합니다.')
            elif owner == TS:
                row.update(binding='system', datasource=TS, state='DERIVED', reason='시계열 DB의 여러 값으로 계산합니다. 표 · 열 하나에서 오지 않습니다.')
            else:
                row.update(binding='outside', datasource=None, state='OUTSIDE',
                           reason='DB에 저장해 두지 않고 처리하면서 생기는 값입니다(감지기 · PLC · AI 에이전트 · 흐름).')
        return row

    # ------------------------------------------------------------------ 3 묶어 보기
    def queries(self) -> list[dict]:
        return [{'id': qid, 'title': q['title'], 'question': q['question'],
                 'parts': [{'id': p['id'], 'source': p['source'], 'source_label': SOURCES[p['source']]['label'], 'purpose': p['purpose']}
                           for p in q['parts']]} for qid, q in CROSS_QUERIES.items()]

    def query(self, asset: str, query: str = 'asset', limit: int = 50, sql: dict | None = None) -> dict:
        """One entry for the portal and the MCP tool `fabric_query`.
        query='asset' : the asset's linked values from both sources, merged with provenance.
        query=<id>    : a defined cross query (CROSS_QUERIES).
        query='sql'   : sql={'hyd-enterprise': SELECT, 'hyd-timeseries': SELECT} written by a person/agent; each is guarded for
                        its own source before any connection opens (writes, other schemas, multiple statements → SqlRejected)."""
        if not isinstance(asset, str) or not asset.strip() or len(asset) > 40:
            raise ValueError('설비 코드가 필요합니다 (예: HYD-01)')
        asset, n = asset.strip(), _limit(limit, MAX_ROWS)
        if query == 'asset':
            return self._asset(asset, n)
        if query == 'sql':
            if not isinstance(sql, dict) or not sql or set(sql) - set(SOURCES):
                raise ValueError(f"sql은 원천별 SELECT입니다: {{'{ENT}': '...', '{TS}': '...'}}")
            parts = [dict(id=sid, source=sid, purpose='직접 쓴 SELECT', statement=guard_for(sid, text, n)) for sid, text in sql.items()]
            return self._run('sql', '직접 쓴 SELECT', None, asset, n, parts, [], {'asset': asset})
        if query not in CROSS_QUERIES:
            raise ValueError(f"정의되지 않은 교차 조회입니다: {query} (가능: asset, sql, {', '.join(CROSS_QUERIES)})")
        q = CROSS_QUERIES[query]
        params, notes = {'asset': asset}, []
        for name, (pattern, variable) in (q.get('params') or {}).items():
            rows = self._graph_rows(LIMIT_Q, pattern=pattern, variable=variable)       # the threshold is knowledge, not a code constant
            if len(rows) != 1 or rows[0].get('value') is None:
                raise SourceUnavailable(f'지식 그래프에 이 조회의 기준인 이상 패턴 {pattern}의 {variable} 임계치가 없습니다' if not rows else
                                        f'지식 그래프의 이상 패턴 {pattern}에 {variable} 임계치가 {len(rows)}개라 기준을 정할 수 없습니다')
            params[name] = rows[0]['value']
            notes.append(f"기준값 {rows[0]['operator']} {rows[0]['value']}{rows[0].get('unit') or ''} — 지식 그래프 '{rows[0]['pattern']}' 패턴")
        parts = [dict(p, statement=guard_for(p['source'], p['sql'], n)) for p in q['parts']]
        return self._run(query, q['title'], q['question'], asset, n, parts, q['answer'], params, notes)

    def _run(self, qid, title, question, asset, n, parts, answer_spec, params, notes=()) -> dict:
        results, status = [], {}
        for p in parts:
            out = {'id': p['id'], 'source': p['source'], 'source_label': SOURCES[p['source']]['label'], 'purpose': p['purpose'],
                   'statement': p['statement'], 'params': {k: v for k, v in params.items() if f'%({k})s' in p['statement']}}
            try:
                with self._session(p['source']) as cur:
                    cur.execute(p['statement'], out['params'] or None)
                    out['columns'] = [d.name for d in cur.description]
                    out['rows'] = [[jsonable(v) for v in r] for r in cur.fetchall()]
                out.update(ok=True, row_count=len(out['rows']), row_limit=n, at_row_limit=len(out['rows']) >= n)
                status.setdefault(p['source'], {'ok': True})
            except (psycopg.Error, RuntimeError, OSError) as e:
                out.update(self._fail(e), rows=[], columns=[])
                status[p['source']] = {k: v for k, v in out.items() if k in ('ok', 'reason', 'detail')}
            results.append(out)
        if not any(r['ok'] for r in results):
            raise FabricUnavailable(' / '.join(f"{SOURCES[sid]['label']}: {v['reason']}" for sid, v in status.items()))
        by_id = {r['id']: r for r in results}
        answer = [_pick(label, by_id[part], how, unit) for label, part, how, unit in answer_spec]
        return {'asset': asset, 'query': qid, 'title': title, 'question': question, 'at': datetime.now(timezone.utc).isoformat(),
                'read_only': True, 'row_limit': n, 'partial': not all(r['ok'] for r in results), 'notes': list(notes),
                'sources': status, 'answer': answer, 'parts': results}

    def _asset(self, asset: str, n: int) -> dict:
        """Merged view: business rows whose foreign key points at ent.assets(code) + DDL-bound InputData values (업무 DB) and the
        newest sample of every tag recorded for the asset (시계열 DB). Each value names its class, source, table · column and
        condition. A tag no ontology class claims is shown as such, not dropped."""
        graph, inputs_q = {'ok': True}, inputs_query()
        try:
            nodes, inputs = self._graph_rows(CLASS_Q), self._graph_rows(inputs_q)
        except Exception as e:  # noqa: BLE001
            graph, nodes, inputs = self._fail(e), [], []
        values, parts, status, found = [], [], {}, {}
        # ---- 업무 DB
        try:
            with self._session(ENT) as cur:
                tables = {t['name']: t for t in self._tables(cur, ENT)}
                if 'assets' not in tables:
                    raise SourceUnavailable('업무 DB에 설비 표(ent.assets)가 없습니다')
                cur.execute('select * from ent.assets where code = %(asset)s', {'asset': asset})
                cols, row = [d.name for d in cur.description], cur.fetchone()
                found[ENT] = row is not None
                if row is not None:
                    for c, v in zip(cols, row):
                        values.append(_value('Asset', '설비', c, v, None, ENT, 'assets', c, f"code = '{asset}'", None))
                for t in tables.values():
                    keys = [c['name'] for c in t['columns'] if c['fk'] == 'assets.code']
                    if not keys or t['name'] == 'assets':
                        continue
                    where = ' or '.join(f'{ident(k)} = %(asset)s' for k in keys)
                    statement = f"select * from ent.{ident(t['name'])} where {where} limit {min(n, 5) + 1}"
                    cur.execute(statement, {'asset': asset})
                    rcols, rows = [d.name for d in cur.description], cur.fetchall()
                    if rows:
                        parts.append({'id': 'ent:' + t['name'], 'source': ENT, 'source_label': '업무 DB', 'ok': True,
                                      # 표의 원래 이름으로 적는다 — 에이전트도 읽는 글이라(fabric_query) 표 설명을 고칠 때마다 바뀌지 않게. 화면은 이 이름 옆에 우리말 이름을 붙인다
                                      'purpose': t['name'] + f" — {', '.join(keys)} → 설비 코드(외래키)",
                                      'statement': statement, 'params': {'asset': asset}, 'columns': rcols,
                                      'rows': [[jsonable(v) for v in r] for r in rows[:min(n, 5)]], 'row_count': min(len(rows), min(n, 5)),
                                      'row_limit': min(n, 5), 'at_row_limit': len(rows) > min(n, 5)})
                for i in inputs:
                    if not (i.get('table') and i.get('column')) or i.get('datasource') not in SOURCES:
                        continue      # 표 · 열로 정하지 않은 입력과 등록 안 된 원천의 입력은 연결 표(links — UNBOUND · OUTSIDE · UNREGISTERED)가 상태를 말한다
                    # 표 · 열로 연결된 판단 입력은 설비별 값을 읽지 못해도 빼지 않고 까닭과 함께 넣는다(C8) — 빼면 묶음 머리가 「이어진 값 0개」라고 해 연결이 없는 것처럼 보였다
                    if i['datasource'] != ENT or i.get('schema') != 'ent':
                        values.append(_value('InputData', i['name'], i['variable'], None, None, i['datasource'], i['table'], i['column'], None, None,
                                             state='NOT_IN_VIEW', reason=f"묶어 보기는 업무 DB(ent 스키마)의 표만 설비 코드로 읽습니다 — 이 입력은 "
                                                                         f"{SOURCES[i['datasource']]['label']}({SOURCES[i['datasource']]['schema']} 스키마)의 열입니다"))
                        continue
                    if not i.get('assetColumn'):
                        values.append(_value('InputData', i['name'], i['variable'], None, None, ENT, i['table'], i['column'], None, None, state='NO_ASSET_KEY',
                                             reason='설비 식별 열이 정해지지 않아 설비별 값을 읽지 않습니다 — 「지식 › 문서 등록 › 업무 DB 표 정의」에서 설비 코드를 '
                                                    '가리키는 열이 있는 표 정의로 다시 적재하세요(옛 DB면 「옛 DB 뜻 복원」에서 설비 식별 열을 정합니다)'))
                        continue
                    if i['table'] not in tables:
                        values.append(_value('InputData', i['name'], i['variable'], None, None, ENT, i['table'], i['column'],
                                             f"{i['assetColumn']} = '{asset}'", None, state='MISSING', reason='원천에 이 표가 없습니다'))
                        continue
                    tcols = {c['name'] for c in tables[i['table']]['columns']}
                    if i.get('column') not in tcols or i['assetColumn'] not in tcols:
                        values.append(_value('InputData', i['name'], i['variable'], None, None, ENT, i['table'], i.get('column'),
                                             f"{i['assetColumn']} = '{asset}'", None, state='MISSING', reason='원천에 열이 없습니다'))
                        continue
                    if i.get('sourceState') not in (None, 'OK'):
                        values.append(_value('InputData', i['name'], i['variable'], None, None, ENT, i['table'], i['column'],
                                             f"{i['assetColumn']} = '{asset}'", None, state=i['sourceState'],
                                             reason='업무 DB에서 이 열이 바뀌어 값을 읽지 않습니다. 바뀐 표 정의를 「지식 › 문서 등록」에서 다시 적재하세요.'))
                        continue
                    col = ident(i['column'])
                    hours = f'round((extract(epoch from ({col} - now())) / 3600)::numeric, 2)' if i.get('derive') == 'hours_from_now' else 'null'
                    cur.execute(f"select {col}, {hours} from ent.{ident(i['table'])} where {ident(i['assetColumn'])} = %(asset)s limit 2",
                                {'asset': asset})
                    rows = cur.fetchall()
                    one = len(rows) == 1
                    extra = {} if one else {'state': 'NOT_ONE_ROW', 'reason': f"설비별 행이 {len(rows) if len(rows) < 2 else '2개 이상'}입니다"}
                    if one and i.get('derive') == 'hours_from_now':
                        extra = {'anchor': jsonable(rows[0][0]), 'derive': '저장된 시각을 지금부터 시간(h)으로 환산'}
                    values.append(_value('InputData', i['name'], i['variable'],
                                         (rows[0][1] if i.get('derive') == 'hours_from_now' else rows[0][0]) if one else None,
                                         'h' if i.get('derive') == 'hours_from_now' else None, ENT,
                                         i['table'], i['column'], f"{i['assetColumn']} = '{asset}'", None, **extra))
            status[ENT] = {'ok': True}
        except (psycopg.Error, RuntimeError, OSError) as e:
            status[ENT] = self._fail(e)
        # ---- 시계열 DB
        try:
            with self._session(TS) as cur:
                statement = ("select distinct on (name) name, value, time, extract(epoch from now() - time) from public.tag_1s "
                             f"where asset = %(asset)s and {RECENT} order by name, time desc")
                cur.execute(statement, {'asset': asset})
                rows = cur.fetchall()
                found[TS] = bool(rows)
                by_tag = {}
                for nd in nodes:
                    tag = nd.get('tag') if nd['klass'] == 'Sensor' else nd.get('resource') if nd['klass'] == 'Actuator' else None
                    if tag:
                        by_tag[tag] = nd
                used_by = {}
                for i in inputs:
                    if i.get('sourceKind') == 'Sensor' and i.get('tag'):
                        used_by.setdefault(i['tag'], []).append(i['name'])
                for name, value, at, age in rows:
                    nd = by_tag.get(name)
                    values.append(_value(nd['klass'] if nd else None, nd['name'] if nd else '온톨로지에 연결된 클래스 없음', name, value,
                                         nd.get('unit') if nd else None, TS, 'tag_1s', 'value', f"asset = '{asset}', name = '{name}'",
                                         jsonable(at), age_s=round(float(age), 1), inputs=used_by.get(name, [])))
                parts.append({'id': 'ts:latest', 'source': TS, 'source_label': '시계열 DB', 'ok': True,
                              'purpose': '태그별 최신값 (최근 10분)', 'statement': statement, 'params': {'asset': asset},
                              'columns': ['name', 'value', 'time', 'age_s'], 'rows': [[r[0], jsonable(r[1]), jsonable(r[2]), round(float(r[3]), 1)] for r in rows],
                              'row_count': len(rows), 'row_limit': None, 'at_row_limit': False})
            status[TS] = {'ok': True}
        except (psycopg.Error, RuntimeError, OSError) as e:
            status[TS] = self._fail(e)
        if not any(s['ok'] for s in status.values()):
            raise FabricUnavailable(' / '.join(f"{SOURCES[s]['label']}: {v['reason']}" for s, v in status.items()))
        if all(s['ok'] for s in status.values()) and not any(found.values()):
            raise ValueError(f'설비 코드 {asset}는 업무 DB(ent.assets)에도, 시계열 DB 최근 10분 기록에도 없습니다')
        notes = [f"{SOURCES[s]['label']}에 이 설비 기록이 없습니다" for s, ok in found.items() if not ok]
        return {'asset': asset, 'query': 'asset', 'title': '설비 하나로 두 원천 묶어 보기', 'question': None,
                'at': datetime.now(timezone.utc).isoformat(), 'read_only': True, 'row_limit': n,
                'partial': not all(s['ok'] for s in status.values()), 'notes': notes, 'graph': graph,
                'sources': status, 'answer': values, 'parts': parts}


def _limit(value, cap: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= cap:
        raise ValueError(f'행 제한은 1~{cap} 사이 정수입니다')
    return value


def _value(klass, label, field, value, unit, source, table, column, where, at, **extra) -> dict:
    return {'klass': klass, 'label': label, 'field': field, 'value': jsonable(value), 'unit': unit,
            'source': source, 'source_label': SOURCES[source]['label'],
            'from': f"{SOURCES[source]['schema']}.{table}.{column}" if column else f"{SOURCES[source]['schema']}.{table}",
            'where': where, 'at': at, **extra}


def _pick(label: str, part: dict, how: tuple, unit) -> dict:
    """Copy one value out of a part's rows (first row / last row / newest row of a tag), keeping where it came from."""
    out = {'label': label, 'unit': unit, 'part': part['id'], 'source': part['source'], 'source_label': part['source_label']}
    if not part['ok']:
        return dict(out, value=None, state='SOURCE_DOWN', reason=part['reason'])
    kind, name = how
    cols, rows = part['columns'], part['rows']
    if kind == 'latest':        # rows are (name, value, time) newest first
        row = next((r for r in rows if r[0] == name), None)
        if row is None:
            return dict(out, value=None, state='NO_DATA', reason=f'{name} 최근 기록이 없습니다')
        return dict(out, value=row[1], at=row[2], column='value', where=f"name = '{name}'")
    if name not in cols:
        return dict(out, value=None, state='MISSING', reason=f'결과에 {name} 열이 없습니다')
    if not rows:
        return dict(out, value=None, state='NO_DATA', reason='해당 설비의 행이 없습니다')
    row = rows[0] if kind == 'first' else rows[-1]
    return dict(out, value=row[cols.index(name)], column=name, row=0 if kind == 'first' else len(rows) - 1, rows=len(rows))


__all__ = ['CLASS_KEYS', 'CROSS_QUERIES', 'DDL_SOURCES', 'ENT', 'LEGACY', 'Fabric', 'FabricUnavailable', 'SOURCES', 'SourceUnavailable', 'SqlRejected', 'TS',
           'env_connectors', 'failure_reason', 'guard_for']
