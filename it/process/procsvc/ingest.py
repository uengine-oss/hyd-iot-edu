"""Ingestion (pure): a company's DB schema (DDL) becomes ontology instances — 회의 2번 (원문2 L253~293).

    "스키마는 경험 있는 자가 만들어 놓고, 인스턴스는 그 회사의 DB 와 SOP 문서로 인제스천한다. 그 과정을 학생에게 알려줘야 한다.
     역으로 인제스천된 것을 빼서 클리어하고 다시 할 수 있어야 한다. DDL 이 있어야 런타임의 T2SQL 도 동작한다."

What the DDL gives the ontology (schema.json, skill layer): one System per source system (MES · ERP · CMMS …, zone IT) and one
InputData per column the lecturer selects, linked InputData -SOURCED_FROM-> System. The InputData's `variable` is the name
the DMN rules test (TESTS), so a rule's threshold can be turned into a SQL query against the very table it came from
(회의 6번, L301~302: "규칙에 해당하는 쿼리를 생성").

This is HYD's limited DDL adapter, not ontology-studio's extraction pipeline.
ontology-studio batch_ingest uses nodes/relationships with _source_id; the
source_id and the graph_ingest ownership journal are HYD conventions. SQLGlot parses PostgreSQL
DDL; physical identity follows datasource/catalog/schema/table/column.
"""
from __future__ import annotations

import re
import hashlib
import json
import uuid
from urllib.parse import quote
from sqlglot import exp
from . import ddl
from .ddl import identifier, quoted, display_identifier
from hydcommon.data_sources import SOURCES
from dataclasses import dataclass, field
from datetime import datetime, timezone

# SQL type → DMN typeRef (InputData.typeRef). A115 (r14 A10): matched on the base type name, not a substring — `interval`
# and `point` contain "int" and were read as numbers. An interval is a duration (no reader accepts it, so a binding to one
# is refused instead of read as a wrong number); an array or json is an object; an unknown type stays a string.
_TYPE_NAMES = {
    "boolean": ("boolean", "bool"),
    "number": ("smallint", "integer", "int", "int2", "int4", "int8", "bigint", "smallserial", "serial", "bigserial", "serial2",
               "serial4", "serial8", "numeric", "decimal", "real", "float", "float4", "float8", "double", "double precision"),
    "date": ("date", "timestamp", "timestamptz", "timestamp with time zone", "timestamp without time zone", "datetime",
             "time", "timetz", "time with time zone", "time without time zone"),
    "object": ("json", "jsonb", "array"),
}
_TYPE_MAP = {name: ref for ref, names in _TYPE_NAMES.items() for name in names}


def type_ref_of(sql_type: str) -> str:
    t = " ".join(re.sub(r"\([^)]*\)", " ", (sql_type or "").lower()).split())
    if t.endswith("[]"):
        return "object"
    if t.startswith("interval"):
        return "duration"
    return _TYPE_MAP.get(t, "string")
# 표 주석 머리의 시스템 이름 → 이미 있는 System(지식의 id 그대로)
_KNOWN_SYSTEMS = (("MES", "sys:mes", "MES"), ("ERP", "sys:erp", "ERP"), ("CMMS", "sys:cmms", "CMMS"), ("QMS", "sys:qms", "QMS"),
                 ("SCM", "sys:scm", "SCM"), ("EMS", "sys:ems", "EMS"), ("SCADA", "sys:scada", "SCADA"), ("HISTORIAN", "sys:historian", "Historian"))
_AUDIT_COLUMNS = {"created_at", "updated_at", "deleted_at", "id", "uuid"}


@dataclass
class Column:
    name: str
    type: str
    nullable: bool = True
    default: str | None = None
    comment: str = ""
    references: str | None = None
    primary_key: bool = False

    @property
    def type_ref(self) -> str:
        return type_ref_of(self.type)


@dataclass
class Table:
    schema: str
    name: str
    comment: str = ""
    columns: list[Column] = field(default_factory=list)

    @property
    def qualified(self) -> str:
        return f"{display_identifier(self.schema)}.{display_identifier(self.name)}" if self.schema else display_identifier(self.name)

    @property
    def system_hint(self) -> tuple[str, str] | None:
        """(system id, name): 표 주석의 머리(「-- MES: 생산 지시」)가 적은 출처 시스템. 알려진 이름은 이미 있는 id 그대로(sys:mes …), 그 밖의 대문자 낱말은 그
        시스템이 된다(「-- WMS: 창고」 → sys:wms · WMS — C18). 표 이름의 글자로는 짐작하지 않는다 — order_items 의 「ems」를 EMS 로 읽고는 알리지도 않았다."""
        head, mark, _ = (self.comment or "").partition(":")
        head = head.strip()
        for key, sid, name in _KNOWN_SYSTEMS:
            if head.upper() == key:
                return sid, name
        if mark and re.fullmatch(r"[A-Z][A-Z0-9]{1,15}", head):
            return "sys:" + head.lower(), head
        return None


# ---------------------------------------------------------------- DDL
def tables_of(source: ddl.Read, default_schema: str = "public") -> list[Table]:
    """읽은 표 정의 → 표. 스키마를 적지 않은 이름은 default_schema 의 것이다 — 그 DDL 의 연결이 이름을 푸는 스키마(ddl_sync.place 가 정한 원천의 스키마)."""
    tables = []
    for tree, comment in source.tables:
        ref = tree.this
        if ref.args.get("catalog"):
            raise ValueError(f"표 이름 {ref.sql(dialect='postgres')} 앞에 데이터베이스 이름이 붙어 있습니다. 「스키마.표」까지만 적으세요.")
        schema = identifier(ref.args["db"]) if ref.args.get("db") else default_schema
        table = Table(schema=schema, name=identifier(ref.this), comment=comment)
        listed = set()
        primary = set()
        for constraint in tree.expressions:
            if isinstance(constraint, exp.PrimaryKey):
                primary.update(identifier(c) for c in constraint.expressions)
            elif isinstance(constraint, exp.Constraint):
                for pk in constraint.find_all(exp.PrimaryKey):
                    primary.update(identifier(c) for c in pk.expressions)
        for node in tree.expressions:
            if not isinstance(node, exp.ColumnDef):
                continue
            name = identifier(node.this)
            if name in listed:
                raise ValueError(f"{table.qualified} 표에 {name} 열이 두 번 적혀 있습니다. 하나만 남기세요.")
            listed.add(name)
            constraints = [c.args["kind"] for c in node.args.get("constraints", [])]
            pk = name in primary or any(isinstance(c, exp.PrimaryKeyColumnConstraint) for c in constraints)
            default = next((c.this.sql(dialect="postgres") for c in constraints if isinstance(c, exp.DefaultColumnConstraint)), None)
            reference = next((c.this.sql(dialect="postgres").replace(" (", "(") for c in constraints if isinstance(c, exp.Reference)), None)
            kind = node.args.get("kind")
            if kind is None:
                raise ValueError(f"{table.qualified} 표의 {name} 열에 데이터 형식이 없습니다.")
            sql_type = kind.sql(dialect="postgres").lower().replace(", ", ",")
            sql_type = sql_type.replace("decimal", "numeric")
            table.columns.append(Column(name, sql_type,
                nullable=not pk and not any(isinstance(c, exp.NotNullColumnConstraint) for c in constraints),
                default=default, references=reference, primary_key=pk,
                comment=" ".join(c.strip() for c in (node.comments or []))))
        tables.append(table)
    by_identity = {(t.schema, t.name): t for t in tables}
    if len(by_identity) != len(tables):      # 「orders」와 「public.orders」처럼 적은 꼴은 다르지만 같은 표
        twice = next(t.qualified for t in tables if by_identity[(t.schema, t.name)] is not t)
        raise ValueError(f"같은 표가 두 번 적혀 있습니다: {twice}. 하나만 남기세요.")
    for schema, name, columns, target in source.keys:
        table = by_identity.get((schema or default_schema, name))
        for column in (table.columns if table else ()):
            if column.name in columns and target is None:
                column.primary_key, column.nullable = True, False
            elif columns == [column.name]:
                column.references = target
    for schema, name, column, comment in source.comments:
        table = by_identity.get((schema or default_schema, name))
        if table is None:
            continue  # Comments for other, existing objects in a migration.
        if column is None:
            table.comment = comment
        else:
            found = next((c for c in table.columns if c.name == column), None)
            if found is None:
                raise ValueError(f"주석(COMMENT ON)이 가리키는 열이 없습니다: {table.qualified}.{column}")
            found.comment = comment
    return tables


def parse_ddl(text: str, default_schema: str = "public") -> list[Table]:
    """표 정의 글 → 표(한 번에). 읽지 못한 표는 빠진다 — 올린 파일을 다루는 길(ddl_api)은 ddl.read 로 뺀 것까지 받아 화면에 말한다."""
    return tables_of(ddl.read(text), default_schema)


# ---------------------------------------------------------------- plan: tables → System · InputData
def default_selection(tables: list[Table]) -> dict[str, list[str]]:
    """Which columns become InputData unless the lecturer edits the preview: business values, not keys or audit stamps."""
    out = {}
    for t in tables:
        cols = [c.name for c in t.columns if not c.primary_key and not c.references and c.name not in _AUDIT_COLUMNS]
        if cols:
            out[t.qualified] = cols
    return out


def new_batch_id(kind: str = "ddl", now: datetime | None = None) -> str:
    return f"ingest:{kind}:{(now or datetime.now(timezone.utc)).strftime('%Y%m%dT%H%M%SZ')}:{uuid.uuid4().hex[:12]}"


def physical_identity(datasource: str, catalog: str, schema: str, table: str, column: str) -> tuple[str, str]:
    parts = (datasource, catalog, schema, table, column)
    if any(not isinstance(p, str) or not p or "\x00" in p for p in parts):
        raise ValueError("원천·데이터베이스·스키마·테이블·열 식별자가 모두 필요합니다")
    canonical = json.dumps(parts, ensure_ascii=False, separators=(",", ":"))
    return "in:db:" + ":".join(quote(p, safe="") for p in parts), "db_" + hashlib.sha256(canonical.encode()).hexdigest()[:24]


def _table_option(options: dict, table: Table, tables: list[Table], default):
    if table.qualified in options:
        return options[table.qualified]
    if table.name in options:
        if sum(t.name == table.name for t in tables) != 1:
            raise ValueError(f"이름이 같은 표가 여럿입니다: {table.name}. 스키마까지 적으세요")
        return options[table.name]
    return default


def plan(tables: list[Table], *, filename: str, batch: str, selection: dict[str, list[str]] | None = None,
         systems: dict[str, str] | None = None, datasource: str = "hyd-enterprise", catalog: str = "postgres") -> dict:
    """Keep physical identity independent of the document and semantic System."""
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_-]*", datasource or "") or not catalog:
        raise ValueError("원천 연결이나 데이터베이스 이름이 비었습니다")
    selection = selection if selection is not None else default_selection(tables)
    systems = systems or {}
    allowed = {t.qualified for t in tables} | {t.name for t in tables}
    if (set(selection) | set(systems)) - allowed:
        raise ValueError("고른 표가 이 파일에 없습니다. 파일을 다시 올리세요.")
    out_systems, inputs, previews, unsure, unkeyed = {}, [], [], [], []
    default_system = "sys:db-" + datasource
    source_name = (SOURCES.get(datasource) or {}).get("label") or datasource
    for t in tables:
        cols = _table_option(selection, t, tables, [])
        if len(cols) != len(set(cols)):
            raise ValueError(f"{t.qualified}: 같은 열을 두 번 골랐습니다")
        hint = t.system_hint
        sid = _table_option(systems, t, tables, hint[0] if hint else default_system)
        previews.append({"table": t.qualified, "schema": t.schema, "name": t.name, "comment": t.comment, "system": sid, "selected": cols,
                         "columns": [{"name": c.name, "comment": c.comment, "type": c.type,
                                      **({"key": "기본 키"} if c.primary_key else {"key": "다른 표를 가리킴"} if c.references else {})} for c in t.columns]})
        if not cols:
            continue
        if not sid or not isinstance(sid, str):
            raise ValueError(f"{t.qualified}: 출처 시스템을 고르세요")
        sname = hint[1] if hint and sid == hint[0] else source_name if sid == default_system else sid.split(":", 1)[-1].upper()
        # 파일에 출처 시스템 표시(표 주석 '-- MES: …')가 없어 원천 연결 이름으로 채운 표만 알린다 — 사람이 출처 시스템을 고른 표는 이미 확인한 것이다
        if not hint and sid == default_system and _table_option(systems, t, tables, None) is None:
            unsure.append(t.qualified)
        out_systems.setdefault(sid, {"id": sid, "name": sname, "zone": "IT", "source_id": f"{filename}#{t.qualified}"})
        by_name = {c.name: c for c in t.columns}
        key_column = asset_column(t)
        if not key_column:
            unkeyed.append(t.qualified)      # 설비마다 한 행을 고를 열이 없으면 데이터 원천의 「두 DB 묶어 보기」가 이 표의 값을 설비별로 읽지 못한다 — 적재 전에 말한다(C8)
        for cname in cols:
            if cname not in by_name:
                raise ValueError(f"고른 열이 이 파일에 없습니다: {t.qualified}.{cname}")
            c = by_name[cname]
            iid, variable = physical_identity(datasource, catalog, t.schema, t.name, c.name)
            item = {"id": iid, "name": input_name(c.comment, t.name, c.name),
                "typeRef": c.type_ref, "variable": variable, "system": sid, "datasource": datasource, "catalog": catalog,
                "schema": t.schema, "table": t.name, "column": c.name, "sqlType": c.type,
                "assetColumn": key_column,
                "source_id": f"{filename}#{t.qualified}.{display_identifier(c.name)}"}
            if is_point_in_time(c.type):
                # A086: a business time (납기 일시 · 출하 일시) reaches the rules as signed hours from now, computed at read
                item.update(typeRef="number", derive=DERIVE_HOURS, name=input_name(c.comment, t.name, c.name, derive=True))
            inputs.append(item)
    return {"batch": batch, "filename": filename, "datasource": datasource, "catalog": catalog,
            "systems": list(out_systems.values()), "inputs": inputs, "unsure": unsure, "unkeyed": unkeyed,
            "warnings": warnings_of(unsure, unkeyed, source_name), "tables": previews}


DERIVE_HOURS = "hours_from_now"
_ASSET_REF = re.compile(r'(?:"?\w+"?\.)?"?assets"?\("?code"?\)', re.I)


NAMED = 5          # 안내 한 줄에 이름을 적는 표의 수 — 나머지는 센다


def names(tables) -> str:
    """안내 문장에 적는 표 이름들 — 대문자 이름을 감싸는 따옴표(legacy."T_EQP00")는 뗀다."""
    return " · ".join(t.replace('"', "") for t in tables[:NAMED]) + (f" 외 {len(tables) - NAMED}개" if len(tables) > NAMED else "")


def warnings_of(unsure, unkeyed, source_name) -> list[str]:
    """적재 전에 사람이 확인할 것 — 같은 까닭은 한 줄로 묶는다(표마다 한 줄씩이면 표 100개에 같은 문장이 200번 나온다)."""
    out = []
    if unsure:
        out.append(f"출처 시스템이 적혀 있지 않은 표 {len(unsure)}개({names(unsure)}): 「{source_name}」로 채워 두었습니다. 아래 「출처 시스템」에서 맞는지 확인하세요.")
    if unkeyed:
        # 옛 DB 뜻 복원이 그 표의 설비 식별 열을 정하면 그 표는 빠진다(legacy_meaning.apply_links)
        out.append(f"설비를 가리키는 열이 없는 표 {len(unkeyed)}개({names(unkeyed)}): 어느 설비의 값인지 알 수 없어 「두 DB 묶어 보기」에 값이 나오지 않습니다. "
                   "설비 코드가 든 열이 있으면 표 정의에서 그 열에 「references assets(code)」를 적어 다시 올리세요. 열 이름이 코드인 옛 DB면 아래 「옛 DB 뜻 복원」에서 정합니다.")
    return out


def asset_column(table) -> str | None:
    """설비별 값을 읽을 열: 설비 표의 코드(assets(code))를 가리키는 외래 키 열, 없으면 이름이 asset 인 열(업무 DB 의 관례).
    전에는 이름이 asset 인 열만 보아, 설비 열 이름이 다른 학생 표(equipment_id → assets(code))의 판단 입력이 묶어 보기에서 말없이 빠졌다(C8)."""
    return next((c.name for c in table.columns if c.references and _ASSET_REF.fullmatch(c.references)), None) or \
        next((c.name for c in table.columns if c.name == "asset"), None)


def input_name(comment: str, table: str, column: str, *, derive: bool = False) -> str:
    """The InputData name an ingestion gives a column: its comment (the business meaning), else "table column"; a time
    column read as hours from now says so. ddl_sync compares it with the live comment (A115 COMMENT_CHANGED)."""
    name = comment or f"{table} {column}"
    return f"{name} (지금부터 h)" if derive else name


def is_point_in_time(sql_type: str) -> bool:
    return "timestamp" in (sql_type or "").lower()


def derived_sql(src: dict) -> str:
    """The SQL expression a rule tests for this input: the column, or for a point in time its signed hours from now."""
    col = quoted(src["column"])
    if src.get("derive") == DERIVE_HOURS:
        return f"round((extract(epoch from ({col} - now())) / 3600)::numeric, 2)"
    if src.get("derive") is not None:
        raise ValueError("지원하지 않는 입력 환산")
    return col


# ---------------------------------------------------------------- commit contract
def validate_plan(p: dict) -> None:
    if not isinstance(p.get("batch"), str) or not p["batch"] or not isinstance(p.get("filename"), str):
        raise ValueError("이 표 정의를 읽은 기록이 없습니다. 파일을 다시 올리세요")
    systems = {}
    for item in p["systems"]:
        if set(item) - {"id", "name", "zone", "source_id"}:
            raise ValueError("허용되지 않은 시스템 속성")
        if not all(isinstance(item.get(k), str) and item[k] for k in ("id", "name", "source_id")) or item.get("zone") not in ("IT", "OT"):
            raise ValueError("시스템 식별자/이름/영역/출처를 확인하세요")
        if item["id"] in systems:
            raise ValueError("중복 시스템")
        systems[item["id"]] = item
    seen = set()
    required = ("id", "name", "typeRef", "variable", "datasource", "catalog", "schema", "table", "column", "sqlType", "source_id", "system")
    for item in p["inputs"]:
        if set(item) - set(required) - {"assetColumn", "derive", "represents", "meaningReview"}:
            raise ValueError("허용되지 않은 입력 속성")
        # A9: REPRESENTS target and the review that approved the meaning (main.py checks the review itself)
        for opt in ("represents", "meaningReview"):
            if opt in item and item[opt] is not None and (not isinstance(item[opt], str) or not item[opt]):
                raise ValueError(f"{opt} 값을 확인하세요")
        if "derive" in item and (item["derive"] != DERIVE_HOURS or not is_point_in_time(item.get("sqlType") or "") or item.get("typeRef") != "number"):
            raise ValueError("시각 열만 '지금부터 시간(h)'으로 환산할 수 있습니다")
        if not all(isinstance(item.get(k), str) and item[k] for k in required):
            raise ValueError("입력 데이터의 필수 속성을 확인하세요")
        if item.get("assetColumn") is not None and (not isinstance(item["assetColumn"], str) or not item["assetColumn"]):
            raise ValueError("자산 식별 열을 확인하세요")
        key, variable = physical_identity(*(item[k] for k in ("datasource", "catalog", "schema", "table", "column")))
        if item["id"] != key or item["variable"] != variable or item["system"] not in systems:
            raise ValueError("읽은 표 정의와 적재할 내용이 다릅니다. 파일을 다시 올리세요")
        if key in seen:
            raise ValueError("중복 입력 데이터")
        seen.add(key)


# ---------------------------------------------------------------- 회의 6번: a rule's threshold tests → the SQL that checks them
def tests_to_sql(tests: list[dict], inputs: dict[str, dict], *, asset_column: str = "asset") -> dict:
    """A parameterized SELECT per physical table/connection, never execute it here."""
    grouped, unmapped = {}, []
    for test in tests:
        src = inputs.get(test.get("variable"))
        if not src or not src.get("table"):
            unmapped.append(test.get("variable"))
            continue
        if not src.get("schema"):
            raise ValueError("원천 스키마가 없는 입력은 다시 적재해야 합니다")
        key = (src.get("datasource"), src.get("catalog"), src["schema"], src["table"])
        if not key[0] or not key[1]:
            raise ValueError("원천 연결/데이터베이스가 없는 입력은 다시 적재해야 합니다")
        grouped.setdefault(key, []).append((src, test))
    queries = []
    for (datasource, catalog, schema, table), rows in grouped.items():
        fields, conditions, params = [], [], {"asset": "<asset>"}
        asset_fields = {src.get("assetColumn", asset_column) for src, _ in rows}
        if len(asset_fields) != 1 or None in asset_fields:
            raise ValueError(f"{schema}.{table}: 자산 식별 열을 명시해야 합니다")
        asset = quoted(asset_fields.pop())
        for src, test in rows:
            col = derived_sql(src)
            fields.append(col)
            op = _sql_op(test.get("operator") or "==")
            value = test.get("value")
            if value is None:
                if op not in ("=", "<>"):
                    raise ValueError("NULL은 같음/다름 연산자만 지원합니다")
                conditions.append(f"{col} IS {'NOT ' if op == '<>' else ''}NULL")
            else:
                if not isinstance(value, (str, bool, int, float)):
                    raise ValueError("SQL 조건 값은 단일 값이어야 합니다")
                param = f"v{len(params) - 1}"
                params[param] = value
                conditions.append(f"{col} {op} %({param})s")
        target = f"{quoted(schema)}.{quoted(table)}"
        selected = ", ".join(dict.fromkeys([asset] + fields))
        queries.append({"datasource": datasource, "catalog": catalog, "schema": schema, "table": table,
            "sql": f"select {selected} from {target} where {asset} = %(asset)s and " + " and ".join(conditions),
            "params": params, "explain": f"{datasource}/{catalog}/{schema}.{table}: 조건 {len(rows)}개를 원천 연결에서 확인"})
    return {"queries": queries, "unmapped": unmapped}


def _sql_op(op: str) -> str:
    ops = {"==": "=", "=": "=", "!=": "<>", "<>": "<>", "<": "<", "<=": "<=", ">": ">", ">=": ">="}
    if op not in ops:
        raise ValueError(f"지원하지 않는 SQL 연산자: {op}")
    return ops[op]
