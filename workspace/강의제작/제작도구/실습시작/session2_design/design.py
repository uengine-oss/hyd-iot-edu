"""받은 원자료(data/)와 스키마 표(app/features/)를 읽어 인스턴스와 연결을 만들고, 질문 표의 질문마다 답을 꺼낸다.

데이터베이스에 넣을 때처럼 한다. 원자료 표의 한 줄이 인스턴스 하나가 되고, 식별자가 같은 줄은 같은 인스턴스로 모인다.
관계는 원자료 표의 한 줄이 연결 하나가 되고, 그 줄의 칸으로 시작 · 종료 인스턴스의 식별자를 지어 찾는다.
넣을 수 없는 곳은 그 자리(파일:줄)와 함께 쉬운 말로 알린다 — 표를 읽지 못함 · 식별자가 겹침 · 꼭 있어야 하는 값이 빔 ·
자료형과 다른 값 · 이을 대상이 없음 · 카디널리티를 어김. 하나라도 있으면 아무것도 넣지 않는다(데이터베이스가 한 번에 되돌리듯).
질문의 답은 꺼내서 보일 뿐, 기대 답과 맞는지 가르지 않는다 — 글자 · 차례가 달라도 뜻이 같으면 되므로 사람이 눈으로 본다.

누가 어떤 스키마를 적어도 같은 일을 한다. 특정 클래스 · 칸 이름을 모른다. 미리 만들어 둔 코드 — 고치지 않는다.
"""
from pathlib import Path
import csv
import datetime
import io
import re

ROOT = Path(__file__).resolve().parents[2]
DATA, FEATURES, OUTPUT = ROOT / 'data', ROOT / 'app/features', ROOT / 'output'
SHOW = 3      # 알림마다 예로 보일 자리 수

# 스키마 표마다 읽는 칸 — 칸 이름은 띄어쓰기 · 밑줄을 빼고 견준다(「원자료_표」 = 「원자료 표」)
COLUMNS = {
    'classes.csv': ['클래스', '의미', '원자료_표', '식별자', '까닭'],
    'properties.csv': ['클래스', '속성', '원자료_칸', '자료형', '필수', '까닭'],
    'relations.csv': ['관계', '시작', '종료', '카디널리티', '원자료_표', '시작_식별자', '종료_식별자', '까닭'],
    'questions.csv': ['번호', '질문', '출발', '물을_값', '따라갈_관계', '조건', '볼_것', '까닭'],
    'expected.csv': ['번호', '물을_값', '답', '근거'],
}
NEEDED = {      # 비어 있으면 읽을 수 없는 칸
    'classes.csv': ['클래스', '원자료_표', '식별자'],
    'properties.csv': ['클래스', '속성', '원자료_칸', '자료형', '필수'],
    'relations.csv': ['관계', '시작', '종료', '원자료_표', '시작_식별자', '종료_식별자'],
    'questions.csv': ['번호', '출발', '물을_값', '볼_것'],
    'expected.csv': ['번호', '물을_값', '답'],
}
KINDS = {'글자': '글자', '문자': '글자', '문자열': '글자', '텍스트': '글자', 'text': '글자', 'string': '글자', 'str': '글자',
         '수': '수', '숫자': '수', '정수': '수', '실수': '수', 'number': '수', 'int': '수', 'integer': '수', 'float': '수', 'decimal': '수',
         '날짜': '날짜', 'date': '날짜'}
YES = {'예', '네', '필수', '꼭', 'yes', 'y', 'true', 'o', '○'}
NO = {'아니오', '아니요', '아니', '선택', 'no', 'n', 'false', 'x', '×'}
ID_WORDS = ('id', '식별자')      # 질문 표에서 인스턴스의 식별자를 부르는 이름(클래스.id · 클래스.식별자)
FREE_LAST = ('까닭', '근거')      # 맨 끝에 두는 자유 글 칸 — 큰따옴표 없이 든 쉼표로 칸이 늘면 그 칸의 글로 이어 읽는다
READ_NOTES = []      # 표를 읽으며 뜻으로 맞춘 곳(Problem) — 한 번 실행하는 동안 모아 화면의 「알아 둘 것」에 보인다


class Problem:
    """넣을 수 없는 곳 하나. kind = 무엇이 안 되는지(제목), text = 쉬운 말 설명, places = 예로 보일 자리(파일:줄 · 값)."""

    def __init__(self, kind, text, places=(), total=None):
        self.kind, self.text, self.places = kind, text, list(places)
        self.total = len(self.places) if total is None else total

    def lines(self):
        out = [f'{self.kind}: {self.text}']
        out += [f'    {p}' for p in self.places[:SHOW]]
        if self.total > SHOW:
            out.append(f'    … 모두 {self.total}곳')
        return out


class Stop(Exception):
    """더 진행할 수 없음 — problems를 들고 멈춘다."""

    def __init__(self, problems):
        super().__init__('\n'.join(line for p in problems for line in p.lines()))
        self.problems = problems


def rel(path):
    try:
        return Path(path).resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return Path(path).name


def squash(text):
    """견줄 때 쓰는 꼴 — 띄어쓰기 · 밑줄을 빼고 영어는 소문자로."""
    return re.sub(r'[\s_]+', '', str(text)).casefold()


# ───────────── 표 읽기 ─────────────
class Table:
    """CSV 표 하나. header = 칸 이름들, rows = [(편집기 줄 번호, {칸: 값})]. 맨 위 #으로 시작하는 줄은 설명이라 건너뛴다."""

    def __init__(self, path, header, rows):
        self.path, self.name, self.header, self.rows = Path(path), Path(path).name, header, rows

    def where(self, line):
        return f'{rel(self.path)}:{line}'


HANGUL = re.compile(r'[가-힣]')


def broken_korean(path, pieces):
    """한글이 ?로 바뀌어 저장된 자리가 있으면 그 파일:줄을 짚고 멈춘다. pieces = [(줄 번호, 칸이나 줄의 글)].
    Windows PowerShell이 파이프(|)로 넘긴 글은 한글이 모두 ?로 바뀐다. 그래서 한글은 하나도 없는데 ?가 이어진 글을 깨진 자리로 본다
    (「붙어 있는가?」처럼 한글 뒤에 붙은 ? 하나는 깨진 것이 아니다). 머리 줄 · 설명 줄 · 값 칸을 가리지 않고 본다 — 어디가 깨졌든 그 파일을 쓴 명령이 깨뜨린 것이다."""
    first = {}      # 줄마다 처음 깨진 칸 하나 — 한 줄에 깨진 칸이 여럿이어도 한 곳으로 센다
    for line, text in pieces:
        if '??' in text and not HANGUL.search(text):
            first.setdefault(line, text.strip())
    found = [f'{rel(path)}:{line} — 「{text[:40]}」' for line, text in first.items()]
    if found:
        raise Stop([Problem('한글이 ?로 바뀌어 저장됐어요',
                            f'{rel(path)}에 한글이 있어야 할 자리가 ?로 바뀐 줄이 있어요. Windows PowerShell이 파이프(|)로 넘긴 글의 한글을 ?로 바꾼 것이라, '
                            'Codex에게 이 파일을 파이프 없이 파일로 다시 써 달라고 부탁하세요.', found)])


def read_table(path, free_last=False):
    """free_last = 맨 끝 칸이 자유 글(까닭 · 근거)이면 큰따옴표 없이 든 쉼표로 늘어난 칸을 그 칸의 글로 이어 읽는다(스키마 · 질문 · 기대 답 표).
    그렇게 읽은 줄은 READ_NOTES에 남겨 화면에 밝힌다. 칸이 모자라거나 맨 끝이 자유 글이 아니면 멈춘다.
    한글이 ?로 바뀐 칸이 하나라도 있으면 칸을 맞춰 보기 전에 멈춘다(broken_korean)."""
    path = Path(path)
    try:
        text = path.read_bytes().decode('utf-8-sig')
    except UnicodeDecodeError:
        raise Stop([Problem('표를 읽지 못했어요', f'{rel(path)}이 UTF-8로 저장되어 있지 않아요. UTF-8로 다시 저장합니다.')])
    reader = csv.reader(io.StringIO(text))
    records = [(reader.line_num, record) for record in reader]
    broken_korean(path, [(line, cell) for line, record in records for cell in record])
    header, rows, problems, joined = None, [], [], []
    for line, record in records:
        if not any(cell.strip() for cell in record):
            continue
        if header is None:
            if record[0].lstrip().startswith('#'):
                continue
            header = [cell.strip() for cell in record]
            continue
        if len(record) > len(header) and free_last and squash(header[-1]) in FREE_LAST:
            record = record[:len(header) - 1] + [','.join(record[len(header) - 1:])]
            said, last = record[-1].strip(), header[-1]
            to = '으로' if '가' <= last[-1] <= '힣' and (ord(last[-1]) - 0xAC00) % 28 not in (0, 8) else '로'      # 받침(ㄹ 빼고)이 있으면 「으로」
            joined.append(f'{rel(path)}:{line} — {last}{to} 읽은 글: 「{said[:40]}{"…" if len(said) > 40 else ""}」')
        if len(record) != len(header):
            problems.append(f'{rel(path)}:{line} — 머리 줄은 {len(header)}칸인데 이 줄은 {len(record)}칸')
            continue
        rows.append((line, {h: cell.strip() for h, cell in zip(header, record)}))
    if problems:
        raise Stop([Problem('표를 읽지 못했어요', '칸 수가 머리 줄과 다른 줄이 있어요. 값에 쉼표가 들었으면 그 값을 큰따옴표로 감쌉니다.', problems)])
    if joined:
        READ_NOTES.append(Problem(f'{header[-1]} 칸의 쉼표를 글로 읽었어요',
                                  f'맨 끝 {header[-1]} 칸에 큰따옴표 없이 쉼표가 들어 칸이 늘어난 줄이 있어요. 늘어난 칸은 {header[-1]} 칸의 글로 이어 읽었어요. '
                                  f'그 값을 큰따옴표로 감싸면 이 말은 나오지 않아요.', joined))
    return Table(path, header or [], rows)


def data_tables():
    """data/ 바로 아래의 원자료 표 {파일 이름: Table}."""
    return {p.name: read_table(p) for p in sorted(DATA.glob('*.csv'))}


def feature_table(name, folder=None):
    """스키마 · 질문 · 기대 답 표 하나(기본은 app/features/) → (Table, [(줄 번호, {읽는 칸: 값})]). 읽는 칸이 머리 줄에 없으면 멈춘다."""
    table = read_table((folder or FEATURES) / name, free_last=True)
    by_key = {squash(h): h for h in table.header}
    missing = [c for c in COLUMNS[name] if squash(c) not in by_key and c in NEEDED[name]]
    if missing:
        raise Stop([Problem('표를 읽지 못했어요', f'{rel(table.path)}의 머리 줄에 {", ".join(missing)} 칸이 없어요. 머리 줄은 {", ".join(COLUMNS[name])}입니다.')])
    out = []
    for line, row in table.rows:
        values = {c: row.get(by_key.get(squash(c), ''), '').strip() for c in COLUMNS[name]}
        out.append((line, values))
    return table, out


# ───────────── 스키마 읽기 ─────────────
class Prop:
    def __init__(self, name, column, kind, required, line):
        self.name, self.column, self.kind, self.required, self.line = name, column, kind, required, line


class Klass:
    def __init__(self, name, meaning, table, id_columns, line):
        self.name, self.meaning, self.table, self.id_columns, self.line = name, meaning, table, id_columns, line
        self.props = []

    def prop(self, name):
        key = squash(name)
        return next((p for p in self.props if squash(p.name) == key), None)


class Relation:
    def __init__(self, name, start, end, cardinality, table, start_columns, end_columns, line):
        self.name, self.start, self.end, self.cardinality = name, start, end, cardinality
        self.table, self.start_columns, self.end_columns, self.line = table, start_columns, end_columns, line


class Schema:
    def __init__(self, classes, relations):
        self.classes, self.relations = classes, relations

    def klass(self, name):
        key = squash(name)
        return next((c for c in self.classes if squash(c.name) == key), None)

    def relation(self, name):
        key = squash(name)
        return next((r for r in self.relations if squash(r.name) == key), None)


def columns_in(text, header):
    """적힌 글에서 표의 칸 이름을 앞에서부터 찾는다(긴 이름 먼저 — 「한계구분」 안의 「한계」를 따로 세지 않는다). 칸 사이의 기호 · 낱말은 상관없다."""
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


def parse_kind(text):
    return KINDS.get(squash(text))


def parse_required(text):
    key = squash(text)
    return True if key in YES else False if key in NO else None


def parse_cardinality(text):
    """「1:N」 · 「N:1」 · 「N:M」 · 「1:1」(1 대 N, 1:다 도 읽는다) → (시작 쪽, 종료 쪽) 각각 '1' 또는 'N'. 비었으면 None, 못 읽으면 False."""
    if not text.strip():
        return None
    m = re.search(r'([1nm*다여])\s*(?::|：|대|to)\s*([1nm*다여])', text.strip().casefold())
    if not m:
        return False
    return tuple('1' if x == '1' else 'N' for x in m.groups())


def read_schema(tables, folder=None):
    """스키마 표 셋(기본은 app/features/, 받은 모델이면 그 폴더) → Schema. 읽을 수 없는 곳은 모아서 한 번에 멈춘다."""
    problems = []
    ctable, crows = feature_table('classes.csv', folder)
    classes = []
    for line, row in crows:
        where = ctable.where(line)
        if not any(row.values()):
            continue
        empty = [c for c in NEEDED['classes.csv'] if not row[c]]
        if empty:
            problems.append(f'{where} — {", ".join(empty)} 칸이 비었어요')
            continue
        if any(squash(c.name) == squash(row['클래스']) for c in classes):
            problems.append(f'{where} — 클래스 `{row["클래스"]}`가 두 번 적혔어요')
            continue
        table = find_table(row['원자료_표'], tables)
        if table is None:
            problems.append(f'{where} — 원자료_표 `{row["원자료_표"]}`를 data/에서 찾지 못했어요(있는 표: {", ".join(tables)})')
            continue
        id_columns = columns_in(row['식별자'], table.header)
        if not id_columns:
            problems.append(f'{where} — 식별자 `{row["식별자"]}`에서 {table.name}의 칸 이름을 찾지 못했어요(칸: {", ".join(table.header)})')
            continue
        classes.append(Klass(row['클래스'], row['의미'], table, id_columns, line))
    schema = Schema(classes, [])

    ptable, prows = feature_table('properties.csv', folder)
    for line, row in prows:
        where = ptable.where(line)
        if not any(row.values()):
            continue
        empty = [c for c in NEEDED['properties.csv'] if not row[c]]
        if empty:
            problems.append(f'{where} — {", ".join(empty)} 칸이 비었어요')
            continue
        cls = schema.klass(row['클래스'])
        if cls is None:
            problems.append(f'{where} — 클래스 `{row["클래스"]}`가 classes.csv에 없어요')
            continue
        if cls.prop(row['속성']) or squash(row['속성']) in ID_WORDS:
            problems.append(f'{where} — {cls.name}에 속성 `{row["속성"]}`가 두 번 적혔거나, 식별자를 부르는 이름(id · 식별자)과 같아요')
            continue
        found = columns_in(row['원자료_칸'], cls.table.header)
        if len(found) != 1:
            problems.append(f'{where} — 원자료_칸 `{row["원자료_칸"]}`에서 {cls.table.name}의 칸을 ' + ('찾지 못했어요' if not found else f'{len(found)}개 찾았어요(칸 하나만 적습니다)')
                            + f'(칸: {", ".join(cls.table.header)}). 속성의 값은 그 클래스의 원자료_표에서 옵니다')
            continue
        kind, required = parse_kind(row['자료형']), parse_required(row['필수'])
        if kind is None:
            problems.append(f'{where} — 자료형 `{row["자료형"]}`를 읽지 못했어요(글자 · 수 · 날짜 가운데 하나)')
            continue
        if required is None:
            problems.append(f'{where} — 필수 `{row["필수"]}`를 읽지 못했어요(예 · 아니오 가운데 하나)')
            continue
        cls.props.append(Prop(row['속성'], found[0], kind, required, line))

    rtable, rrows = feature_table('relations.csv', folder)
    for line, row in rrows:
        where = rtable.where(line)
        if not any(row.values()):
            continue
        empty = [c for c in NEEDED['relations.csv'] if not row[c]]
        if empty:
            problems.append(f'{where} — {", ".join(empty)} 칸이 비었어요')
            continue
        if schema.relation(row['관계']):
            problems.append(f'{where} — 관계 `{row["관계"]}`가 두 번 적혔어요')
            continue
        start, end = schema.klass(row['시작']), schema.klass(row['종료'])
        table = find_table(row['원자료_표'], tables)
        bad = [f'시작 클래스 `{row["시작"]}`가 classes.csv에 없어요'] * (start is None) + [f'종료 클래스 `{row["종료"]}`가 classes.csv에 없어요'] * (end is None)
        bad += [f'원자료_표 `{row["원자료_표"]}`를 data/에서 찾지 못했어요(있는 표: {", ".join(tables)})'] * (table is None)
        if bad:
            problems.append(f'{where} — ' + ' · '.join(bad))
            continue
        cardinality = parse_cardinality(row['카디널리티'])
        if cardinality is False:
            problems.append(f'{where} — 카디널리티 `{row["카디널리티"]}`를 읽지 못했어요(1:1 · 1:N · N:1 · N:M 가운데 하나)')
            continue
        ends = []
        for side, cls in (('시작', start), ('종료', end)):
            cols = columns_in(row[side + '_식별자'], table.header)
            if not cols:
                problems.append(f'{where} — {side}_식별자 `{row[side + "_식별자"]}`에서 {table.name}의 칸 이름을 찾지 못했어요(칸: {", ".join(table.header)})')
            elif len(cols) != len(cls.id_columns):
                problems.append(f'{where} — {side} 쪽은 {table.name}의 칸 {len(cols)}개({" · ".join(cols)})로 찾는데, {cls.name}의 식별자는 '
                                f'{cls.table.name}의 칸 {len(cls.id_columns)}개({" · ".join(cls.id_columns)})로 지었어요. 같은 대상을 가리키려면 같은 꼴로 지어야 이어집니다')
            ends.append(cols)
        if len(ends) == 2 and all(ends) and len(ends[0]) == len(start.id_columns) and len(ends[1]) == len(end.id_columns):
            schema.relations.append(Relation(row['관계'], start, end, cardinality, table, ends[0], ends[1], line))
    if problems:
        raise Stop([Problem('표를 읽지 못했어요', '스키마 표에서 읽을 수 없는 줄이 있어요.', problems)])
    if not schema.classes:
        raise Stop([Problem('표를 읽지 못했어요', f'{rel(ctable.path)}에 클래스가 아직 없어요.')])
    return schema


# ───────────── 넣기 — 인스턴스와 연결 만들기 ─────────────
class Instance:
    """인스턴스 하나. lines = 이 인스턴스가 나온 원자료 줄 번호, places = 그 자리(파일:줄)."""

    def __init__(self, ident, props, line, place):
        self.id, self.props, self.lines, self.places = ident, props, [line], [place]


def convert(value, kind):
    """원자료의 글 → 자료형의 값. 못 바꾸면 ValueError."""
    if kind == '수':
        number = float(value.replace(',', ''))
        return int(number) if number.is_integer() else number
    if kind == '날짜':
        return datetime.date.fromisoformat(value).isoformat()
    return value


def show(value):
    """값을 사람이 읽는 글로 — 빈 값은 (빈 값)."""
    return '(빈 값)' if value is None else str(value)


class Graph:
    """넣은 결과. instances[클래스 이름] = {식별자: Instance}, links[관계 이름] = {(시작 식별자, 종료 식별자): [원자료 줄]},
    notes = 넣기는 됐지만 알아 둘 것(같은 식별자로 모인 줄 · 식별자 칸이 비어 건너뛴 줄)."""

    def __init__(self, schema):
        self.schema = schema
        self.instances = {c.name: {} for c in schema.classes}
        self.rows = {c.name: 0 for c in schema.classes}          # 클래스마다 읽은 원자료 줄 수
        self.link_rows = {r.name: 0 for r in schema.relations}   # 관계마다 읽은 원자료 줄 수
        self.links = {r.name: {} for r in schema.relations}
        self.notes = []


def ident_of(row, columns):
    values = [row[c] for c in columns]
    return None if any(v == '' for v in values) else ':'.join(values)


def build(schema, extra=None):
    """스키마대로 넣는다 → Graph. 넣을 수 없는 곳이 하나라도 있으면 그 목록으로 멈춘다(아무것도 넣지 않음).
    extra = {원자료 표 이름: Table} — 받은 표 끝에 이어 붙여 함께 넣을 줄(나중에 받은 자료, 파일은 바꾸지 않는다)."""
    graph, problems = Graph(schema), []
    def rows_of(table):
        more = extra.get(table.name) if extra else None
        return [(table, line, row) for line, row in table.rows] + ([(more, line, row) for line, row in more.rows] if more else [])
    empty_required, wrong_kind, clashes = {}, {}, {}
    for cls in schema.classes:
        table, store, skipped = cls.table, graph.instances[cls.name], []
        for src, line, row in rows_of(table):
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
                    props[p.name] = convert(raw, p.kind)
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
                                       f'{cls.name}: {table.name}의 {graph.rows[cls.name]}줄에서 인스턴스 {len(store)}개 — 식별자가 같은 줄은 같은 인스턴스입니다.',
                                       [f'`{i.id}` ← ' + ' · '.join(i.places) for i in merged], total=len(merged)))
        if skipped:
            graph.notes.append(Problem('식별자 칸이 빈 줄은 건너뛰었어요', f'{cls.name}: 식별자로 쓰는 칸({" · ".join(cls.id_columns)})이 빈 {len(skipped)}줄은 인스턴스를 만들지 않았어요.', skipped))
    for (cname, pname), places in empty_required.items():
        cls = schema.klass(cname)
        problems.append(Problem('꼭 있어야 하는 값이 비었어요',
                                f'{cname}의 {pname}을 필수로 정했는데, {cls.table.name}의 {cls.prop(pname).column} 칸이 빈 줄이 {len(places)}개예요. '
                                '자료에 원래 없는 값이면 필수를 아니오로, 빠뜨린 값이면 자료를 보낸 쪽에 물을 일입니다.', places))
    for (cname, pname, kind), places in wrong_kind.items():
        problems.append(Problem('자료형과 다른 값이에요', f'{cname}의 {pname}을 {kind}(으)로 정했는데, {kind}(으)로 읽히지 않는 값이 {len(places)}개예요'
                                + (' (날짜는 2024-07-08 꼴로 읽어요)' if kind == '날짜' else '') + '.', places))
    for cname, found in clashes.items():
        cls = schema.klass(cname)
        places = []
        for ident, props in found.items():
            inst = graph.instances[cname][ident]
            places.append(f'`{ident}` ← ' + ' · '.join(inst.places) + f' — 값이 다른 속성: {", ".join(sorted(props))}')
        problems.append(Problem('식별자가 겹쳐요', f'{cname}: 식별자가 같은데 속성 값이 다른 줄들이 있어요. 한 식별자는 인스턴스 하나만 가리켜야 합니다 — '
                                f'다른 대상이면 식별자가 하나만 가리키게 고칩니다(지금 식별자: {" · ".join(cls.id_columns)}).', places))
    for r in schema.relations:
        table, store, lost, blank = r.table, graph.links[r.name], [], []
        for src, line, row in rows_of(table):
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
            problems.append(Problem('이을 대상이 없어요', f'관계 {r.name}: {table.name}의 줄로 지은 식별자와 같은 인스턴스가 없는 줄이 {len(lost)}개예요'
                                    + (f'({hint})' if hint else '') + '.', lost))
        if blank:
            graph.notes.append(Problem('빈 칸이라 잇지 않은 줄이 있어요', f'관계 {r.name}: 시작이나 종료를 찾는 칸({" · ".join(r.start_columns + r.end_columns)})이 빈 {len(blank)}줄은 연결을 만들지 않았어요.', blank))
        if r.cardinality:
            for side, (one, by, other) in (('시작', (r.cardinality[0] == '1', 1, r.start)), ('종료', (r.cardinality[1] == '1', 0, r.end))):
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


# ───────────── 질문에 답 꺼내기 ─────────────
class Ref:
    """질문 표에 적힌 「클래스.속성」 하나(속성 대신 id · 식별자도 된다)."""

    def __init__(self, cls, prop):
        self.cls, self.prop = cls, prop      # prop = Prop 또는 None(식별자)

    def kind(self):
        return self.prop.kind if self.prop else '글자'

    def label(self):
        return f'{self.cls.name}.{self.prop.name if self.prop else "id"}'

    def value(self, inst):
        return inst.props.get(self.prop.name) if self.prop else inst.id


def squash_map(text):
    """squash한 글과, 그 글의 자리마다 원래 글의 자리."""
    out, where = [], []
    for i, ch in enumerate(text):
        if ch.isspace() or ch == '_':
            continue
        out.append(ch.casefold())
        where.append(i)
    return ''.join(out), where


def refs_in(text, schema):
    """글에서 「클래스.속성」을 앞에서부터 찾는다 → [(Ref, 원래 글에서 끝 자리)]."""
    names = []
    for c in schema.classes:
        names += [(squash(c.name) + '.' + squash(p.name), Ref(c, p)) for p in c.props]
        names += [(squash(c.name) + '.' + w, Ref(c, None)) for w in ID_WORDS]
    names.sort(key=lambda x: -len(x[0]))
    norm, where = squash_map(text)
    found, i = [], 0
    while i < len(norm):
        hit = next(((n, ref) for n, ref in names if norm.startswith(n, i)), None)
        if hit:
            end = i + len(hit[0])
            found.append((hit[1], where[end - 1] + 1))
            i = end
        else:
            i += 1
    return found


OPERATORS = [('<=', '<='), ('>=', '>='), ('=<', '<='), ('=>', '>='), ('<', '<'), ('>', '>'), ('=', '='),
             ('이하', '<='), ('이상', '>='), ('미만', '<'), ('초과', '>'), ('이전', '<'), ('이후', '>'),
             ('이른', '<'), ('이르', '<'), ('빠른', '<'), ('빠르', '<'), ('먼저', '<'), ('전에', '<'), ('앞', '<'),
             ('늦은', '>'), ('늦', '>'), ('뒤', '>'), ('다음', '>'), ('작은', '<'), ('작', '<'), ('큰', '>'), ('크', '>'), ('같', '=')]


# 출발 칸에 견주는 말이 없을 때 질문 글에서 찾는 말 — 사람 글에서 다른 뜻으로 쓰이기 쉬운 짧은 말(앞 · 뒤 · 다음 · 크)은 뺀다
QUESTION_ORDER = [('이하', '<='), ('이상', '>='), ('미만', '<'), ('초과', '>'), ('이전', '<'), ('이후', '>'), ('먼저', '<'),
                  ('보다 이른', '<'), ('보다 빠른', '<'), ('보다 앞', '<'), ('보다 늦은', '>'), ('보다 뒤', '>'), ('보다 작은', '<'), ('보다 큰', '>')]


def operator_in(text):
    """「보다 이른」 · 「<」 같은 말 → (견주는 법, 그 말을 뺀 나머지 글)."""
    for word, op in OPERATORS:
        if word in text:
            return op, text.replace(word, ' ', 1)
    return '=', text


NOT_EMPTY = r'비어\s*있지\s*않|비지\s*않|없지\s*않|빈\s*값이\s*아니|빈\s*값\s*아님|not\s+null|!=\s*(\'\'|"")|<>\s*(\'\'|"")'
EMPTY = r'비어|비었|없|빈\s*값|\bnull\b|=\s*(\'\'|"")'
FILLED = r'있|적혀|채워'


def presence_in(text):
    """조건의 「값이 있음 · 없음」 말 → 'filled' · 'empty' · None. 부정(「비어 있지 않음」 · IS NOT NULL)을 먼저, 「비어 있음」을 「있음」보다 먼저 본다."""
    text = text.casefold()
    if re.search(NOT_EMPTY, text):
        return 'filled'
    if re.search(EMPTY, text):
        return 'empty'
    if re.search(FILLED, text):
        return 'filled'
    return None


def typed(value, kind, where):
    try:
        return convert(value, kind)
    except ValueError:
        raise ValueError(f'{where}: `{value}`를 {kind}(으)로 읽지 못했어요' + (' (날짜는 2020-01-01 꼴)' if kind == '날짜' else ''))


def test(have, op, want, kind):
    if have is None:
        return False
    if op == '=':
        return have == want
    if kind == '글자':
        raise ValueError('글자로 정한 속성은 크기나 앞뒤를 견줄 수 없어요 — 날짜나 수로 견주려면 그 속성의 자료형을 날짜나 수로 정합니다')
    return {'<': have < want, '<=': have <= want, '>': have > want, '>=': have >= want}[op]


class Question:
    def __init__(self, number, text, line):
        self.number, self.text, self.line = number, text, line
        self.start = self.op = self.op_word = None      # op_word = 출발에 없어 질문 글에서 읽은 견주는 말
        self.values, self.path, self.conditions, self.show, self.problems = [], [], [], [], []


def number_of(text):
    m = re.search(r'\d+', text)
    return int(m.group()) if m else None


def split_values(text):
    return [v.strip().strip('"\'`「」') for v in re.split(r'[|;,]', text) if v.strip()]


def read_questions(schema):
    """질문 표 → [Question]. 읽을 수 없는 질문은 problems를 들고, 다른 질문은 그대로 묻는다."""
    table, rows = feature_table('questions.csv')
    questions = []
    for line, row in rows:
        if not any(row.values()):
            continue
        where = table.where(line)
        q = Question(number_of(row['번호']), row['질문'], line)
        questions.append(q)
        empty = [c for c in NEEDED['questions.csv'] if not row[c]]
        if q.number is None and '번호' not in empty:
            q.problems.append(f'{where} — 번호 `{row["번호"]}`에서 수를 찾지 못했어요')
        if empty:
            q.problems.append(f'{where} — {", ".join(empty)} 칸이 비었어요')
            continue
        start = refs_in(row['출발'], schema)
        if not start:
            q.problems.append(f'{where} — 출발 `{row["출발"]}`에서 「클래스.속성」을 찾지 못했어요(속성 대신 id도 됩니다)')
            continue
        q.start = start[0][0]
        rest = row['출발'][start[0][1]:]
        q.op = operator_in(rest)[0]
        if q.op == '=' and q.start.kind() in ('날짜', '수') and not re.search(r'[=같]', rest):      # 출발에 견주는 말이 없으면 질문 글에서 찾는다
            found = sorted({(w, op) for w, op in QUESTION_ORDER if w in row['질문']})
            if len({op for _, op in found}) == 1:
                q.op, q.op_word = found[0][1], found[0][0]
            elif found:
                q.problems.append(f'{where} — 출발 `{row["출발"]}`에 견주는 말이 없고, 질문 글의 ' + ' · '.join(f'「{w}」' for w, _ in found)
                                  + '가 서로 다른 쪽을 가리켜 어느 쪽으로 견줄지 모르겠어요. 출발에 < 나 >를 붙입니다')
        try:
            q.values = [(v, typed(v, q.start.kind(), f'{where} 물을_값')) for v in split_values(row['물을_값'])]
        except ValueError as e:
            q.problems.append(str(e))
        reached = [q.start.cls]
        wanted = [schema.relation(n) for n in relation_names(row['따라갈_관계'], schema)]
        if row['따라갈_관계'] and not wanted:
            q.problems.append(f'{where} — 따라갈_관계 `{row["따라갈_관계"]}`에서 relations.csv의 관계 이름을 찾지 못했어요')
        while wanted:
            step = next((r for r in wanted if (r.start in reached) != (r.end in reached)), None)
            if step is None:
                left = ', '.join(r.name for r in wanted)
                q.problems.append(f'{where} — 따라갈_관계의 {left}이(가) 출발 {q.start.cls.name}에서 이어지지 않아요'
                                  + (' (이미 지난 두 클래스를 다시 잇는 관계예요)' if all(r.start in reached and r.end in reached for r in wanted) else ''))
                break
            forward = step.start in reached
            q.path.append((step, forward))
            reached.append(step.end if forward else step.start)
            wanted.remove(step)
        for piece in [p for p in re.split(r';|\n|그리고', row['조건']) if p.strip()]:
            found = refs_in(piece, schema)
            if not found:
                q.problems.append(f'{where} — 조건 `{piece.strip()}`에서 「클래스.속성」을 찾지 못했어요')
                continue
            ref, end = found[0]
            rest = piece[end:]
            presence = presence_in(rest)
            if presence:
                q.conditions.append((ref, presence, None, piece.strip()))
            else:
                op, rest = operator_in(rest)
                value = rest.strip().strip('"\'`「」').strip()
                if not value:
                    q.problems.append(f'{where} — 조건 `{piece.strip()}`에 견줄 값이 없어요(값이 있기만 하면 되는 조건은 「있음」)')
                    continue
                try:
                    q.conditions.append((ref, op, typed(value, ref.kind(), f'{where} 조건'), piece.strip()))
                except ValueError as e:
                    q.problems.append(str(e))
        q.show = [ref for ref, _ in refs_in(row['볼_것'], schema)]
        if not q.show:
            q.problems.append(f'{where} — 볼_것 `{row["볼_것"]}`에서 「클래스.속성」을 찾지 못했어요')
        off = sorted({ref.cls.name for ref in q.show + [c[0] for c in q.conditions] if ref.cls not in reached})
        if off:
            q.problems.append(f'{where} — {", ".join(off)}까지 가는 관계가 따라갈_관계에 없어요. 출발 {q.start.cls.name}에서 거기까지 어느 관계를 따라갈지 적습니다')
    return questions


def relation_names(text, schema):
    norm = squash(text)
    names = sorted((squash(r.name), r.name) for r in schema.relations)
    names.sort(key=lambda x: -len(x[0]))
    found, i = [], 0
    while i < len(norm):
        hit = next((n for n in names if norm.startswith(n[0], i)), None)
        if hit:
            if hit[1] not in found:
                found.append(hit[1])
            i += len(hit[0])
        else:
            i += 1
    return found


def answer(question, graph, value):
    """질문 하나를 물을 값 하나로 묻는다 → 답 줄들([값 글자들]). 데이터베이스의 질의처럼 길을 따라 이어진 것만 남긴다."""
    q, ins = question, graph.instances
    adjacency = {}
    for r, forward in q.path:
        table = {}
        for a, b in graph.links[r.name]:
            key, other = (a, b) if forward else (b, a)
            table.setdefault(key, []).append(other)
        adjacency[r.name] = table
    found = []
    for inst in ins[q.start.cls.name].values():
        if test(q.start.value(inst), q.op, value, q.start.kind()):
            found.append({q.start.cls.name: inst})
    for r, forward in q.path:
        here, there = (r.start, r.end) if forward else (r.end, r.start)
        nxt = []
        for binding in found:
            for other in adjacency[r.name].get(binding[here.name].id, []):
                nxt.append({**binding, there.name: ins[there.name][other]})
        found = nxt
    for ref, op, want, _ in q.conditions:
        if op == 'filled':
            found = [b for b in found if ref.value(b[ref.cls.name]) is not None]
        elif op == 'empty':
            found = [b for b in found if ref.value(b[ref.cls.name]) is None]
        else:
            found = [b for b in found if test(ref.value(b[ref.cls.name]), op, want, ref.kind())]
    return sorted([[show(ref.value(b[ref.cls.name])) for ref in q.show] for b in found])


def read_expected():
    """기대 답 표 → {(질문 번호, 물을 값): [(줄 번호, 답, 근거)]}. 적힌 그대로 둔다."""
    table, rows = feature_table('expected.csv')
    out = {}
    for line, row in rows:
        if not any(row.values()):
            continue
        out.setdefault((number_of(row['번호']), row['물을_값'].strip()), []).append((line, row['답'], row['근거']))
    return table, out
