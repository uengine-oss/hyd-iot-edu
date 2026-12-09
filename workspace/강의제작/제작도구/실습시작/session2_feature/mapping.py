"""매핑 표(app/features/mapping.csv)와 스키마로 원자료를 넣을 줄을 엮고, 그 줄을 랩 DB에 넣을 Cypher 쿼리를 만든다.

매핑 표는 스키마의 클래스마다 식별자 한 줄 · 속성마다 한 줄 · 관계마다 한 줄이다(스키마에 없는 원자료 열은 넣지 않으니 적지 않는다) —
대상(클래스.id = 식별자 · 클래스.속성 · 관계 이름), 원자료_표(한 줄이 인스턴스나 연결 하나가 되는 data/의 표),
원자료_열(식별자는 여럿이면 +로 잇고, 관계는 「시작 쪽 열 → 종료 쪽 열」, 같은 열을 여러 줄에 써도 된다), 까닭.
넣기 전에 데이터베이스처럼 검사한다 — 식별자가 겹침 · 꼭 있어야 하는 값이 빔 · 자료형과 다른 값 · 이을 대상이 없음 · 카디널리티를 어김.
하나라도 걸리면 아무것도 넣지 않고 그 자리(파일:줄)와 함께 알린다. 만든 쿼리는 노드마다 식별자(id)에 유일 제약을 걸고 MERGE로 넣는다 —
다시 넣어도 같은 것이 한 벌 더 생기지 않는다. 특정 클래스 · 열 이름을 모른다. 미리 만들어 둔 코드 — 고치지 않는다.
"""
import re

from app.utils import schema as S
from app.utils.tables import FEATURES, Problem, Stop, columns_of, read_table, rel, squash

MAPPING = FEATURES / 'mapping.csv'
COLUMNS = ['대상', '원자료_표', '원자료_열', '까닭']
NEEDED = ['대상', '원자료_표', '원자료_열']
ARROW = re.compile(r'→|->|=>')


class BoundProp:
    def __init__(self, name, column, kind, required):
        self.name, self.column, self.kind, self.required = name, column, kind, required


class BoundClass:
    """넣을 클래스 하나 — 원자료 표 한 줄이 인스턴스 하나, 식별자는 id_columns의 값을 :로 이은 것."""

    def __init__(self, name, table, id_columns, where):
        self.name, self.table, self.id_columns, self.where, self.props = name, table, id_columns, where, []

    def prop(self, name):
        key = squash(name)
        return next((p for p in self.props if squash(p.name) == key), None)


class BoundRelation:
    def __init__(self, name, start, end, cardinality, table, start_columns, end_columns):
        self.name, self.start, self.end, self.cardinality = name, start, end, cardinality
        self.table, self.start_columns, self.end_columns = table, start_columns, end_columns


class Bound:
    def __init__(self):
        self.classes, self.relations, self.notes = [], [], []

    def klass(self, name):
        key = squash(name)
        return next((c for c in self.classes if squash(c.name) == key), None)


def columns_in(text, header):
    """적힌 글에서 표의 열 이름을 앞에서부터 찾는다(긴 이름 먼저 — 「한계구분」 안의 「한계」를 따로 세지 않는다). 열 사이의 기호 · 낱말은 상관없다."""
    norm, found, i = squash(text), [], 0
    names = sorted(header, key=lambda h: -len(squash(h)))
    while i < len(norm):
        hit = next((h for h in names if squash(h) and norm.startswith(squash(h), i)), None)
        if hit:
            found.append(hit)
            i += len(squash(hit))
        else:
            i += 1
    return found


def find_table(text, tables):
    """적힌 글에 든 원자료 표 이름(.csv는 있어도 없어도 된다)으로 표를 찾는다. 긴 이름부터 본다."""
    key = squash(text)
    for name in sorted(tables, key=lambda n: -len(n)):
        if squash(name).removesuffix('.csv') in key:
            return tables[name]
    return None


def target_of(text, schema):
    """매핑 표의 대상 → ('id', 클래스) · ('prop', 속성) · ('relation', 관계) · None."""
    rel_hit = schema.relation(text.strip())
    if rel_hit:
        return 'relation', rel_hit
    if '.' in text:
        head, tail = text.strip().split('.', 1)
        cls = schema.klass(head)
        if cls and squash(tail) in S.ID_WORDS:
            return 'id', cls
        if cls and cls.prop(tail):
            return 'prop', cls.prop(tail)
    return None


def bind(schema, tables):
    """스키마 + 매핑 표 → Bound. 읽을 수 없거나 빠진 곳은 모아 한 번에 멈춘다. 매핑하지 않은 필수 아닌 속성은 값 없이 넣고 notes에 남긴다."""
    table = read_table(MAPPING, free_last=True)
    rows = [(table.where(line), row) for line, row in columns_of(table, COLUMNS, NEEDED) if any(row.values())]
    if not rows:
        raise Stop([Problem('매핑 표가 비었어요', f'{rel(MAPPING)}에 원자료 열을 어디에 넣을지 적은 줄이 아직 없어요.')])
    problems, bound = [], Bound()
    ids, props, links = {}, {}, {}
    for where, row in rows:
        empty = [c for c in NEEDED if not row[c]]
        if empty:
            problems.append(f'{where} — {", ".join(empty)} 값이 비었어요')
            continue
        found = target_of(row['대상'], schema)
        if found is None:
            problems.append(f'{where} — 대상 `{row["대상"]}`를 스키마에서 찾지 못했어요(클래스.id · 클래스.속성 · 관계 이름 가운데 하나)')
            continue
        kind, thing = found
        store = {'id': ids, 'prop': props, 'relation': links}[kind]
        key = (thing.cls.name, thing.name) if kind == 'prop' else thing.name
        if key in store:
            problems.append(f'{where} — 대상 `{row["대상"]}`가 {store[key][0]}에도 적혔어요(한 대상은 한 줄)')
            continue
        store[key] = (where, row)
    for c in schema.classes:
        if c.name not in ids:
            problems.append(f'{rel(MAPPING)} — 클래스 {c.name}의 식별자(대상 {c.name}.id)를 어느 표의 어느 열로 지을지 없어요')
            continue
        where, row = ids[c.name]
        t = find_table(row['원자료_표'], tables)
        if t is None:
            problems.append(f'{where} — 원자료_표 `{row["원자료_표"]}`를 data/에서 찾지 못했어요(있는 표: {", ".join(tables)})')
            continue
        cols = columns_in(row['원자료_열'], t.header)
        if not cols:
            problems.append(f'{where} — 원자료_열 `{row["원자료_열"]}`에서 {t.name}의 열 이름을 찾지 못했어요(열: {", ".join(t.header)})')
            continue
        bound.classes.append(BoundClass(c.name, t, cols, where))
    skipped = []
    for c in schema.classes:
        b = bound.klass(c.name)
        for p in c.props:
            if (c.name, p.name) not in props:
                if p.required:
                    problems.append(f'{rel(MAPPING)} — {c.name}.{p.name}은(는) 필수인데 어느 열에서 올지 없어요')
                else:
                    skipped.append(f'{c.name}.{p.name}')
                continue
            if b is None:
                continue
            where, row = props[(c.name, p.name)]
            if find_table(row['원자료_표'], {b.table.name: b.table}) is None:
                problems.append(f'{where} — {c.name}.{p.name}의 원자료_표 `{row["원자료_표"]}`가 {c.name}의 식별자를 만든 표({b.table.name})와 달라요. '
                                '속성의 값은 그 클래스의 인스턴스가 되는 표의 같은 줄에서 옵니다')
                continue
            cols = columns_in(row['원자료_열'], b.table.header)
            if len(cols) != 1:
                problems.append(f'{where} — 원자료_열 `{row["원자료_열"]}`에서 {b.table.name}의 열을 ' + ('찾지 못했어요' if not cols else f'{len(cols)}개 찾았어요(속성은 열 하나)')
                                + f'(열: {", ".join(b.table.header)})')
                continue
            b.props.append(BoundProp(p.name, cols[0], p.kind, p.required))
    if skipped:
        bound.notes.append(Problem('매핑하지 않은 속성은 값 없이 넣어요', '아래 속성은 매핑 표에 없어 값을 넣지 않아요(필수가 아니라 넣을 수는 있어요).', skipped))
    for r in schema.relations:
        if r.name not in links:
            problems.append(f'{rel(MAPPING)} — 관계 {r.name}을(를) 어느 표의 어느 열로 이을지 없어요')
            continue
        where, row = links[r.name]
        start, end = bound.klass(r.start.name), bound.klass(r.end.name)
        if start is None or end is None:
            continue      # 그 클래스의 식별자 줄에서 이미 알렸다
        t = find_table(row['원자료_표'], tables)
        if t is None:
            problems.append(f'{where} — 원자료_표 `{row["원자료_표"]}`를 data/에서 찾지 못했어요(있는 표: {", ".join(tables)})')
            continue
        sides = ARROW.split(row['원자료_열'])
        if len(sides) != 2:
            problems.append(f'{where} — 관계의 원자료_열은 「시작 쪽 열 → 종료 쪽 열」 꼴로 적어요(지금: `{row["원자료_열"]}`)')
            continue
        ends = []
        for side, cls, text in (('시작', start, sides[0]), ('종료', end, sides[1])):
            cols = columns_in(text, t.header)
            if not cols:
                problems.append(f'{where} — {side} 쪽 `{text.strip()}`에서 {t.name}의 열 이름을 찾지 못했어요(열: {", ".join(t.header)})')
            elif len(cols) != len(cls.id_columns):
                problems.append(f'{where} — {side} 쪽은 {t.name}의 열 {len(cols)}개({" + ".join(cols)})로 찾는데, {cls.name}의 식별자는 '
                                f'{cls.table.name}의 열 {len(cls.id_columns)}개({" + ".join(cls.id_columns)})로 만들어요. 같은 대상을 가리키려면 같은 꼴로 만들어야 이어집니다')
            ends.append(cols)
        if all(ends) and len(ends[0]) == len(start.id_columns) and len(ends[1]) == len(end.id_columns):
            bound.relations.append(BoundRelation(r.name, start, end, r.cardinality, t, ends[0], ends[1]))
    if problems:
        raise Stop([Problem('매핑 표를 읽지 못했어요', '매핑 표에서 넣을 수 없는 곳이 있어요. 아래를 고친 뒤 다시 실행합니다(아무것도 넣지 않았어요).', problems)])
    return bound


# ───────────── 넣기 전 검증 — 인스턴스와 연결 엮기 ─────────────
class Instance:
    """인스턴스 하나. lines = 이 인스턴스가 나온 원자료 줄 번호, places = 그 자리(파일:줄)."""

    def __init__(self, ident, props, line, place):
        self.id, self.props, self.lines, self.places = ident, props, [line], [place]


class Graph:
    """엮은 결과. instances[클래스] = {식별자: Instance}, links[관계] = {(시작 식별자, 종료 식별자): [자리]},
    notes = 넣을 수는 있지만 알아 둘 것(같은 식별자로 모인 줄 · 식별자 열이 비어 건너뛴 줄)."""

    def __init__(self, bound):
        self.instances = {c.name: {} for c in bound.classes}
        self.rows = {c.name: 0 for c in bound.classes}
        self.link_rows = {r.name: 0 for r in bound.relations}
        self.links = {r.name: {} for r in bound.relations}
        self.notes = []


def ident_of(row, columns):
    values = [row[c] for c in columns]
    return None if any(v == '' for v in values) else ':'.join(values)


def build(bound, extra=None):
    """원자료를 엮는다 → Graph. 넣을 수 없는 곳이 하나라도 있으면 그 목록으로 멈춘다(아무것도 넣지 않음).
    extra = {원자료 표 이름: Table} — 받은 표 뒤에 이어 함께 엮을 줄(나중에 받은 자료, 파일은 바꾸지 않는다)."""
    graph, problems = Graph(bound), []

    def rows_of(table):
        more = extra.get(table.name) if extra else None
        return [(table, line, row) for line, row in table.rows] + ([(more, line, row) for line, row in more.rows] if more else [])

    empty_required, wrong_kind, clashes = {}, {}, {}
    for cls in bound.classes:
        store, skipped = graph.instances[cls.name], []
        for src, line, row in rows_of(cls.table):
            graph.rows[cls.name] += 1
            ident = ident_of(row, cls.id_columns)
            if ident is None:
                skipped.append(src.where(line))
                continue
            props = {}
            for p in cls.props:
                raw = row[p.column]
                if raw == '':
                    props[p.name] = None
                    if p.required:
                        empty_required.setdefault((cls.name, p.name), []).append(f'{src.where(line)} ({ident})')
                    continue
                try:
                    props[p.name] = S.convert(raw, p.kind)
                except ValueError:
                    props[p.name] = None
                    wrong_kind.setdefault((cls.name, p.name, p.kind), []).append(f'{src.where(line)} ({ident}) — `{raw}`')
            if ident in store:
                inst = store[ident]
                inst.lines.append(line)
                inst.places.append(src.where(line))
                differ = [p.name for p in cls.props if inst.props.get(p.name) != props.get(p.name)]
                if differ:
                    clashes.setdefault(cls.name, {}).setdefault(ident, set()).update(differ)
            else:
                store[ident] = Instance(ident, props, line, src.where(line))
        merged = sorted((i for i in store.values() if len(i.lines) > 1), key=lambda i: i.lines[0])
        if merged:
            graph.notes.append(Problem('같은 식별자의 줄을 하나로 모았어요',
                                       f'{cls.name}: {cls.table.name}의 {graph.rows[cls.name]}줄에서 인스턴스 {len(store)}개 — 식별자가 같은 줄은 같은 인스턴스입니다.',
                                       [f'`{i.id}` ← ' + ' · '.join(i.places) for i in merged], total=len(merged)))
        if skipped:
            graph.notes.append(Problem('식별자 열이 빈 줄은 건너뛰었어요', f'{cls.name}: 식별자로 쓰는 열({" + ".join(cls.id_columns)})이 빈 {len(skipped)}줄은 인스턴스를 만들지 않았어요.', skipped))
    for (cname, pname), places in empty_required.items():
        cls = bound.klass(cname)
        problems.append(Problem('꼭 있어야 하는 값이 비었어요',
                                f'{cname}의 {pname}은(는) 필수인데, {cls.table.name}의 {cls.prop(pname).column} 열이 빈 줄이 {len(places)}개예요. '
                                '자료에 원래 없는 값이면 스키마에서 필수를 아니오로, 빠뜨린 값이면 자료를 보낸 쪽에 물을 일입니다.', places))
    for (cname, pname, kind), places in wrong_kind.items():
        problems.append(Problem('자료형과 다른 값이에요', f'{cname}의 {pname}은(는) {kind}인데, {kind}(으)로 읽히지 않는 값이 {len(places)}개예요'
                                + (' (날짜는 2024-07-08 꼴로 읽어요)' if kind == '날짜' else '') + '.', places))
    for cname, found in clashes.items():
        cls = bound.klass(cname)
        places = [f'`{ident}` ← ' + ' · '.join(graph.instances[cname][ident].places) + f' — 값이 다른 속성: {", ".join(sorted(props))}' for ident, props in found.items()]
        problems.append(Problem('식별자가 겹쳐요', f'{cname}: 식별자가 같은데 속성 값이 다른 줄들이 있어요. 한 식별자는 인스턴스 하나만 가리켜야 합니다 — '
                                f'다른 대상이면 식별자가 하나만 가리키게 고칩니다(지금 식별자: {" + ".join(cls.id_columns)}).', places))
    for r in bound.relations:
        store, lost, blank = graph.links[r.name], [], []
        for src, line, row in rows_of(r.table):
            graph.link_rows[r.name] += 1
            a, b = ident_of(row, r.start_columns), ident_of(row, r.end_columns)
            if a is None or b is None:
                blank.append(src.where(line))
                continue
            missing = [f'시작 {r.start.name} `{a}`'] * (a not in graph.instances[r.start.name]) + [f'종료 {r.end.name} `{b}`'] * (b not in graph.instances[r.end.name])
            if missing:
                lost.append(f'{src.where(line)} — ' + ' · '.join(missing) + '이(가) 없어요')
                continue
            store.setdefault((a, b), []).append(src.where(line))
        if lost:
            sample = {c.name: next(iter(graph.instances[c.name]), None) for c in (r.start, r.end)}
            hint = ' · '.join(f'{name}의 식별자는 `{ident}` 꼴' for name, ident in sample.items() if ident)
            problems.append(Problem('이을 대상이 없어요', f'관계 {r.name}: {r.table.name}의 줄로 만든 식별자와 같은 인스턴스가 없는 줄이 {len(lost)}개예요'
                                    + (f'({hint})' if hint else '') + '.', lost))
        if blank:
            graph.notes.append(Problem('빈 열이라 잇지 않은 줄이 있어요', f'관계 {r.name}: 시작이나 종료를 찾는 열({" + ".join(r.start_columns + r.end_columns)})이 빈 {len(blank)}줄은 연결을 만들지 않았어요.', blank))
        for one, by, other in ((r.cardinality[0] == '1', 1, r.start), (r.cardinality[1] == '1', 0, r.end)):
            if not one:
                continue
            count = {}
            for pair in store:
                count.setdefault(pair[by], set()).add(pair[1 - by])
            over = sorted((k, v) for k, v in count.items() if len(v) > 1)
            if over:
                here = r.end if by == 1 else r.start
                problems.append(Problem('카디널리티를 어겼어요',
                                        f'관계 {r.name}을(를) {r.cardinality[0]}:{r.cardinality[1]}(으)로 정했으니 {here.name} 하나에 이어지는 {other.name}은(는) 많아야 하나예요. '
                                        f'둘 이상 이어진 {here.name}: {len(over)}개.',
                                        [f'{here.name} `{k}` ← {other.name} ' + ' · '.join(f'`{x}`' for x in sorted(v)) for k, v in over]))
    if problems:
        stop = Stop(problems)
        stop.notes = graph.notes      # 같은 식별자로 모인 줄 같은 것 — 걸린 까닭을 찾는 실마리라 함께 보인다
        raise stop
    return graph


def rows(bound, graph, only=None):
    """{클래스 · 관계 이름: [줄]} — 노드 줄은 {id, 속성…}, 연결 줄은 {from_id, to_id}. only = (인스턴스 묶음, 연결 묶음)이면 그 밖의 것(새로 생긴 것)만."""
    out = {}
    for c in bound.classes:
        out[c.name] = [{'id': i.id, **i.props} for i in graph.instances[c.name].values() if not only or (c.name, i.id) not in only[0]]
    for r in bound.relations:
        out[r.name] = [{'from_id': a, 'to_id': b} for a, b in graph.links[r.name] if not only or (r.name, (a, b)) not in only[1]]
    return out


# ───────────── 넣는 쿼리 만들기 ─────────────
def name(text):
    """Cypher의 이름 — 영어 · 숫자 · 밑줄이 아니면 `로 감싼다."""
    return text if re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', text) else '`' + text.replace('`', '``') + '`'


def queries(bound):
    """[(설명, 쿼리, 넘길 줄의 이름 또는 None)] — 클래스마다 유일 제약, 노드 MERGE, 관계마다 연결 MERGE. 넘길 줄은 쿼리 안에서 $rows로 받는다."""
    out = []
    for c in bound.classes:
        out.append((f'{c.name} — 식별자(id)가 같은 노드는 하나만', f'CREATE CONSTRAINT {name(c.name + "_id")} IF NOT EXISTS FOR (n:{name(c.name)}) REQUIRE n.id IS UNIQUE', None))
    for c in bound.classes:
        sets = [f'n.{name(p.name)} = ' + (f'date(row.{name(p.name)})' if p.kind == '날짜' else f'row.{name(p.name)}') for p in c.props]
        query = f'UNWIND $rows AS row\nMERGE (n:{name(c.name)} {{id: row.id}})' + ('\nSET ' + ', '.join(sets) if sets else '')
        out.append((f'{c.name} — {c.table.name}의 줄마다 노드 하나', query, c.name))
    for r in bound.relations:
        query = (f'UNWIND $rows AS row\nMATCH (a:{name(r.start.name)} {{id: row.from_id}})\nMATCH (b:{name(r.end.name)} {{id: row.to_id}})\n'
                 f'MERGE (a)-[:{name(r.name)}]->(b)')
        out.append((f'{r.name} — {r.table.name}의 줄마다 {r.start.name} → {r.end.name} 연결 하나', query, r.name))
    return out


def cypher_text(found):
    """만든 쿼리를 파일 하나의 글로 — 쿼리마다 설명 주석과 끝의 ;."""
    return '\n\n'.join(f'// {note}\n{query};' for note, query, _ in found) + '\n'
