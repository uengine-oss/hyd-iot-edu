"""스키마 — 클래스 · 속성 · 관계와, 질문마다 답할 길. AI의 답(JSON)을 스키마 표 넷으로 옮기고, 그 표를 읽어 꼴과 길을 본다.

스키마 표 넷(초안을 뽑으면 output/schema/에 생기고, 그래프 실습은 같은 꼴을 data/model/로 받는다):
  classes.csv     클래스, 의미, 식별자, 까닭
  properties.csv  클래스, 속성, 자료형(글자 · 수 · 날짜), 필수(예 · 아니오), 까닭
  relations.csv   관계, 시작, 종료, 카디널리티(1:1 · 1:N · N:1 · N:M), 까닭
  paths.csv       번호(질문 번호), 출발(클래스.속성), 따라갈_관계, 조건, 볼_것 — 질문마다 스키마에서 답을 찾아갈 길

꼴을 볼 때는 맞다 · 틀리다를 가르지 않는다. 읽을 수 없는 칸(빈 식별자 · 모르는 자료형 · 없는 클래스를 잇는 관계)과
따라갈 수 없는 길(이어지지 않는 관계 · 없는 속성)만 그 자리와 함께 알린다. 어느 스키마가 좋은지는 질문에 답하는지로 사람이 본다.
특정 클래스 · 속성 이름을 모른다. 미리 만들어 둔 코드 — 고치지 않는다.
"""
from pathlib import Path
import csv
import datetime
import io
import json
import re

from app.utils.tables import Problem, Stop, columns_of, number_of, read_table, read_text, rel, squash

FILES = {
    'classes.csv': ['클래스', '의미', '식별자', '까닭'],
    'properties.csv': ['클래스', '속성', '자료형', '필수', '까닭'],
    'relations.csv': ['관계', '시작', '종료', '카디널리티', '까닭'],
    'paths.csv': ['번호', '출발', '따라갈_관계', '조건', '볼_것'],
}
NEEDED = {'classes.csv': ['클래스', '식별자'], 'properties.csv': ['클래스', '속성', '자료형', '필수'],
          'relations.csv': ['관계', '시작', '종료', '카디널리티'], 'paths.csv': ['번호', '출발', '볼_것']}
# AI의 답(JSON) — 묶음 이름 → (표, {답의 칸: 표의 칸}). 꼴의 정본은 draft.py의 ANSWER_FORMAT이다(부탁 끝에 그대로 붙는다).
REPLY = {'클래스': ('classes.csv', {'이름': '클래스', '의미': '의미', '식별자': '식별자', '까닭': '까닭'}),
         '속성': ('properties.csv', {'클래스': '클래스', '이름': '속성', '자료형': '자료형', '필수': '필수', '까닭': '까닭'}),
         '관계': ('relations.csv', {'이름': '관계', '시작': '시작', '종료': '종료', '카디널리티': '카디널리티', '까닭': '까닭'}),
         '질문': ('paths.csv', {'번호': '번호', '출발': '출발', '따라갈_관계': '따라갈_관계', '조건': '조건', '볼_것': '볼_것'})}
JOIN = {'따라갈_관계': ' → ', '조건': ' ; ', '볼_것': ' | ', '식별자': ' + '}      # 답에서 목록으로 온 값을 표의 한 칸으로 이을 때
KINDS = {'글자': '글자', '글': '글자', '문자': '글자', '문자열': '글자', '텍스트': '글자', 'text': '글자', 'string': '글자', 'str': '글자',
         '수': '수', '숫자': '수', '정수': '수', '실수': '수', 'number': '수', 'int': '수', 'integer': '수', 'float': '수', 'decimal': '수',
         '날짜': '날짜', 'date': '날짜'}
YES = {'예', '네', '필수', '꼭', 'yes', 'y', 'true', 'o', '○'}
NO = {'아니오', '아니요', '아니', '선택', 'no', 'n', 'false', 'x', '×'}
ID_WORDS = ('id', '식별자')      # 길에서 인스턴스의 식별자를 부르는 이름(클래스.id · 클래스.식별자)


def parse_kind(text):
    return KINDS.get(squash(text))


def parse_required(text):
    key = squash(text)
    return True if key in YES else False if key in NO else None


def parse_cardinality(text):
    """「1:N」 · 「N:1」 · 「N:M」 · 「1:1」(1 대 N, 1:다 도 읽는다) → (시작 쪽, 종료 쪽) 각각 '1' 또는 'N'. 못 읽으면 None."""
    m = re.search(r'([1nm*다여])\s*(?::|：|대|to)\s*([1nm*다여])', str(text).strip().casefold())
    return tuple('1' if x == '1' else 'N' for x in m.groups()) if m else None


def card_text(cardinality):
    """(시작 쪽, 종료 쪽) → 화면 글. 양쪽이 다 여럿이면 이론의 이름 그대로 N:M이다 — 「N:N」으로 보이던 판은 스키마 표의 N:M과 다른 말이 됐다."""
    return 'N:M' if tuple(cardinality) == ('N', 'N') else ':'.join(cardinality)


def convert(value, kind):
    """원자료의 글 → 자료형의 값. 못 바꾸면 ValueError."""
    if kind == '수':
        number = float(value.replace(',', ''))
        return int(number) if number.is_integer() else number
    if kind == '날짜':
        return datetime.date.fromisoformat(value).isoformat()
    return value


class Prop:
    def __init__(self, cls, name, kind, required, why, where):
        self.cls, self.name, self.kind, self.required, self.why, self.where = cls, name, kind, required, why, where


class Klass:
    def __init__(self, name, meaning, identifier, why, where):
        self.name, self.meaning, self.identifier, self.why, self.where = name, meaning, identifier, why, where
        self.props = []

    def prop(self, name):
        key = squash(name)
        return next((p for p in self.props if squash(p.name) == key), None)


class Relation:
    def __init__(self, name, start, end, cardinality, why, where):
        self.name, self.start, self.end, self.cardinality, self.why, self.where = name, start, end, cardinality, why, where


class Schema:
    def __init__(self, folder):
        self.folder, self.classes, self.relations, self.path_rows = Path(folder), [], [], []

    def klass(self, name):
        key = squash(name)
        return next((c for c in self.classes if squash(c.name) == key), None)

    def relation(self, name):
        key = squash(name)
        return next((r for r in self.relations if squash(r.name) == key), None)


# ───────────── AI의 답 → 스키마 표 넷 ─────────────
def reply_object(text, where):
    """답 글에서 JSON 하나를 꺼낸다(앞뒤 설명 · ``` 울타리는 건너뛴다). JSON이 아니면 그 자리와 함께 멈춘다."""
    start, end = text.find('{'), text.rfind('}')
    if start < 0 or end < start:
        raise Stop([Problem('답이 정한 꼴이 아니에요', f'LLM의 답에 JSON({{ … }})이 없어요. 답 글은 {where}에 있어요. '
                            '답의 꼴은 보낸 글 끝에 붙였으니, 기준(criteria.md)이나 글의 다른 말이 그 꼴과 부딪히는지 봅니다.')])
    try:
        value = json.loads(text[start:end + 1])
    except json.JSONDecodeError as e:
        raise Stop([Problem('답이 정한 꼴이 아니에요', f'LLM의 답을 JSON으로 읽지 못했어요 — {e.msg}(답의 JSON {e.lineno}번째 줄 {e.colno}번째 글자). '
                            f'답 글은 {where}에 있어요.')])
    if not isinstance(value, dict):
        raise Stop([Problem('답이 정한 꼴이 아니에요', f'답의 JSON이 {{ … }} 묶음이 아니에요. 답 글은 {where}에 있어요.')])
    return value


def cell(value, column):
    """답의 값 하나 → 표의 칸 글. 목록은 그 칸의 이음표로, 참 · 거짓은 예 · 아니오로 잇는다."""
    if isinstance(value, bool):
        return '예' if value else '아니오'
    if isinstance(value, list):
        return JOIN.get(column, ' | ').join(cell(v, column) for v in value)
    return '' if value is None else str(value).strip()


def rows_from_reply(text, where):
    """AI의 답 → {표 이름: [{칸: 글}]}. 묶음이 빠졌거나 묶음이 목록이 아니면 멈춘다."""
    value = reply_object(text, where)
    keys = {squash(k): k for k in value}
    out, problems = {}, []
    for group, (name, columns) in REPLY.items():
        found = keys.get(squash(group))
        items = value.get(found) if found else None
        if not isinstance(items, list):
            problems.append(f'「{group}」 묶음' + ('이 없어요' if found is None else '이 목록([ … ])이 아니에요'))
            continue
        rows = []
        for n, item in enumerate(items, 1):
            if not isinstance(item, dict):
                problems.append(f'「{group}」 {n}번째가 {{ … }} 묶음이 아니에요')
                continue
            by_key = {squash(k): v for k, v in item.items()}
            rows.append({column: cell(by_key.get(squash(field)), column) for field, column in columns.items()})
        out[name] = rows
    if problems:
        raise Stop([Problem('답이 정한 꼴이 아니에요', f'LLM의 답에 정한 묶음(클래스 · 속성 · 관계 · 질문)이 다 있지 않아요. 답 글은 {where}에 있어요.', problems)])
    return out


def write_tables(rows, folder):
    """{표 이름: [{칸: 글}]} → 그 폴더의 스키마 표 넷. 쉼표 · 줄바꿈이 든 칸은 큰따옴표로 감싸 쓴다."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name, columns in FILES.items():
        buf = io.StringIO()
        writer = csv.writer(buf, lineterminator='\n')
        writer.writerow(columns)
        for row in rows.get(name, []):
            writer.writerow([row.get(c, '') for c in columns])
        (folder / name).write_text(buf.getvalue(), encoding='utf-8', newline='\n')


# ───────────── 스키마 표 읽기 — 꼴 ─────────────
def read(folder):
    """스키마 표 넷 → (Schema, [Problem]). 표를 읽지 못하면 멈추고, 읽을 수 없는 줄은 모아 problems로 돌려준다(Schema에는 읽은 줄만 든다)."""
    schema, bad = Schema(folder), []
    tables = {}
    for name, columns in FILES.items():
        table = read_table(Path(folder) / name, free_last=name != 'paths.csv')
        tables[name] = (table, columns_of(table, columns, NEEDED[name]))

    ctable, crows = tables['classes.csv']
    for line, row in crows:
        where = ctable.where(line)
        if not any(row.values()):
            continue
        empty = [c for c in NEEDED['classes.csv'] if not row[c]]
        if empty:
            bad.append(f'{where} — {", ".join(empty)} 칸이 비었어요')
        elif schema.klass(row['클래스']):
            bad.append(f'{where} — 클래스 `{row["클래스"]}`가 두 번 적혔어요')
        else:
            schema.classes.append(Klass(row['클래스'], row['의미'], row['식별자'], row['까닭'], where))

    ptable, prows = tables['properties.csv']
    for line, row in prows:
        where = ptable.where(line)
        if not any(row.values()):
            continue
        empty = [c for c in NEEDED['properties.csv'] if not row[c]]
        cls = schema.klass(row['클래스']) if row['클래스'] else None
        kind, required = parse_kind(row['자료형']), parse_required(row['필수'])
        if empty:
            bad.append(f'{where} — {", ".join(empty)} 칸이 비었어요')
        elif cls is None:
            bad.append(f'{where} — 클래스 `{row["클래스"]}`가 classes.csv에 없어요')
        elif cls.prop(row['속성']) or squash(row['속성']) in ID_WORDS:
            bad.append(f'{where} — {cls.name}에 속성 `{row["속성"]}`가 두 번 적혔거나, 식별자를 부르는 이름(id · 식별자)과 같아요')
        elif kind is None:
            bad.append(f'{where} — 자료형을 읽지 못했어요: `{row["자료형"]}`(글자 · 수 · 날짜 가운데 하나여야 해요)')
        elif required is None:
            bad.append(f'{where} — 필수를 읽지 못했어요: `{row["필수"]}`(예 · 아니오 가운데 하나여야 해요)')
        else:
            cls.props.append(Prop(cls, row['속성'], kind, required, row['까닭'], where))

    rtable, rrows = tables['relations.csv']
    for line, row in rrows:
        where = rtable.where(line)
        if not any(row.values()):
            continue
        empty = [c for c in NEEDED['relations.csv'] if not row[c]]
        start, end = schema.klass(row['시작']), schema.klass(row['종료'])
        cardinality = parse_cardinality(row['카디널리티'])
        if empty:
            bad.append(f'{where} — {", ".join(empty)} 칸이 비었어요')
        elif schema.relation(row['관계']):
            bad.append(f'{where} — 관계 `{row["관계"]}`가 두 번 적혔어요')
        elif start is None or end is None:
            bad.append(f'{where} — ' + ' · '.join([f'시작 클래스 `{row["시작"]}`가 classes.csv에 없어요'] * (start is None)
                                               + [f'종료 클래스 `{row["종료"]}`가 classes.csv에 없어요'] * (end is None)))
        elif cardinality is None:
            bad.append(f'{where} — 카디널리티를 읽지 못했어요: `{row["카디널리티"]}`(1:1 · 1:N · N:1 · N:M 가운데 하나여야 해요)')
        else:
            schema.relations.append(Relation(row['관계'], start, end, cardinality, row['까닭'], where))
    clash = sorted({squash(c.name) for c in schema.classes} & {squash(r.name) for r in schema.relations})
    if clash:
        bad.append(f'{rel(rtable.path)} — 클래스와 관계가 같은 이름을 써요: {", ".join(clash)}')

    ttable, trows = tables['paths.csv']
    schema.path_rows = [(ttable.where(line), row) for line, row in trows if any(row.values())]
    problems = [Problem('스키마 표에서 읽을 수 없는 줄이 있어요', '아래 줄은 읽지 못해 스키마에 넣지 않았어요.', bad)] if bad else []
    if not schema.classes:
        problems.append(Problem('클래스가 없어요', f'{rel(ctable.path)}에 읽을 수 있는 클래스가 하나도 없어요.'))
    return schema, problems


# ───────────── 질문마다 답할 길 ─────────────
class Ref:
    """길에 적힌 「클래스.속성」 하나(속성 대신 id · 식별자도 된다)."""

    def __init__(self, cls, prop):
        self.cls, self.prop = cls, prop      # prop = Prop 또는 None(식별자)

    def kind(self):
        return self.prop.kind if self.prop else '글자'

    def label(self):
        return f'{self.cls.name}.{self.prop.name if self.prop else "id"}'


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


def unknown_refs(text, schema):
    """글에 「이름.이름」 꼴로 적혔는데 스키마에 없는 것 — 길에서 없는 속성을 짚을 때 쓴다."""
    known = {squash(ref.label()) for ref, _ in refs_in(text, schema)} | {squash(f'{c.name}.{w}') for c in schema.classes for w in ID_WORDS}
    return [m for m in re.findall(r'[A-Za-z가-힣_][\w가-힣]*\.[A-Za-z가-힣_][\w가-힣]*', text) if squash(m) not in known]


OPERATORS = [('<=', '<='), ('>=', '>='), ('=<', '<='), ('=>', '>='), ('<', '<'), ('>', '>'), ('=', '='),
             ('이하', '<='), ('이상', '>='), ('미만', '<'), ('초과', '>'), ('이전', '<'), ('이후', '>'),
             ('이른', '<'), ('이르', '<'), ('빠른', '<'), ('빠르', '<'), ('먼저', '<'), ('전에', '<'), ('앞', '<'),
             ('늦은', '>'), ('늦', '>'), ('뒤', '>'), ('다음', '>'), ('작은', '<'), ('작', '<'), ('큰', '>'), ('크', '>'), ('같', '=')]
# 출발 칸에 견주는 말이 없을 때 질문 글에서 찾는 말 — 사람 글에서 다른 뜻으로 쓰이기 쉬운 짧은 말(앞 · 뒤 · 다음 · 크)은 뺀다
QUESTION_ORDER = [('이하', '<='), ('이상', '>='), ('미만', '<'), ('초과', '>'), ('이전', '<'), ('이후', '>'), ('먼저', '<'),
                  ('보다 이른', '<'), ('보다 빠른', '<'), ('보다 앞', '<'), ('보다 늦은', '>'), ('보다 뒤', '>'), ('보다 작은', '<'), ('보다 큰', '>')]
NOT_EMPTY = r'비어\s*있지\s*않|비지\s*않|없지\s*않|빈\s*값이\s*아니|빈\s*값\s*아님|not\s+null|!=\s*(\'\'|"")|<>\s*(\'\'|"")'
EMPTY = r'비어|비었|없|빈\s*값|\bnull\b|=\s*(\'\'|"")'
FILLED = r'있|적혀|채워'


def operator_in(text):
    """「보다 이른」 · 「<」 같은 말 → (견주는 법, 그 말을 뺀 나머지 글)."""
    for word, op in OPERATORS:
        if word in text:
            return op, text.replace(word, ' ', 1)
    return '=', text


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


def relation_names(text, schema):
    norm = squash(text)
    names = sorted(((squash(r.name), r.name) for r in schema.relations), key=lambda x: -len(x[0]))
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


class Path_:
    """질문 하나의 답할 길. problems가 비어야 스키마에서 그 길을 따라갈 수 있다."""

    def __init__(self, number, text, where):
        self.number, self.text, self.where = number, text, where
        self.start = self.op = self.op_word = None
        self.path, self.conditions, self.show, self.problems = [], [], [], []

    def reached(self):
        out = [self.start.cls] if self.start else []
        for r, forward in self.path:
            out.append(r.end if forward else r.start)
        return out


def read_path(row, where, text, schema):
    """paths.csv의 한 줄 → Path_. 따라갈 수 없는 곳은 problems에 모은다."""
    q = Path_(number_of(row['번호']), text, where)
    empty = [c for c in NEEDED['paths.csv'] if not row[c]]
    if empty:
        q.problems.append(f'{where} — {", ".join(empty)} 칸이 비었어요')
        return q
    start = refs_in(row['출발'], schema)
    if not start:
        missing = unknown_refs(row['출발'], schema)
        q.problems.append(f'{where} — 출발 `{row["출발"]}`' + (f'의 {", ".join(missing)}가 스키마에 없어요' if missing else '에서 「클래스.속성」을 찾지 못했어요'))
        return q
    q.start = start[0][0]
    rest = row['출발'][start[0][1]:]
    q.op = operator_in(rest)[0]
    if q.op == '=' and q.start.kind() in ('날짜', '수') and not re.search(r'[=같]', rest):      # 출발에 견주는 말이 없으면 질문 글에서 찾는다
        found = sorted({(w, op) for w, op in QUESTION_ORDER if w in (text or '')})
        if len({op for _, op in found}) == 1:
            q.op, q.op_word = found[0][1], found[0][0]
    reached = [q.start.cls]
    wanted = [schema.relation(n) for n in relation_names(row['따라갈_관계'], schema)]
    if row['따라갈_관계'].strip() and not wanted:
        q.problems.append(f'{where} — 따라갈_관계 `{row["따라갈_관계"]}`에서 relations.csv의 관계 이름을 찾지 못했어요')
    while wanted:
        step = next((r for r in wanted if (r.start in reached) != (r.end in reached)), None)
        if step is None:
            left = ', '.join(r.name for r in wanted)
            q.problems.append(f'{where} — 따라갈_관계의 {left}: 출발 {q.start.cls.name}에서 이어지지 않아요'
                              + (' (이미 지난 두 클래스를 다시 잇는 관계예요)' if all(r.start in reached and r.end in reached for r in wanted) else ''))
            break
        forward = step.start in reached
        q.path.append((step, forward))
        reached.append(step.end if forward else step.start)
        wanted.remove(step)
    for piece in [p for p in re.split(r';|\n|그리고', row['조건']) if p.strip()]:
        found = refs_in(piece, schema)
        if not found:
            missing = unknown_refs(piece, schema)
            q.problems.append(f'{where} — 조건 `{piece.strip()}`' + (f'의 {", ".join(missing)}가 스키마에 없어요' if missing else '에서 「클래스.속성」을 찾지 못했어요'))
            continue
        ref, end = found[0]
        rest = piece[end:]
        presence = presence_in(rest)
        if presence:
            q.conditions.append((ref, presence, None, piece.strip()))
            continue
        op, rest = operator_in(rest)
        value = rest.strip().strip('"\'`「」').strip()
        if not value:
            q.problems.append(f'{where} — 조건 `{piece.strip()}`에 견줄 값이 없어요(값이 있기만 하면 되는 조건은 「있음」)')
            continue
        try:
            q.conditions.append((ref, op, convert(value, ref.kind()), piece.strip()))
        except ValueError:
            q.problems.append(f'{where} — 조건 `{piece.strip()}`의 값 `{value}`를 {ref.kind()} 값으로 읽지 못했어요')
    q.show = [ref for ref, _ in refs_in(row['볼_것'], schema)]
    missing = unknown_refs(row['볼_것'], schema)
    if missing:
        q.problems.append(f'{where} — 볼_것의 {", ".join(missing)}가 스키마에 없어요')
    if not q.show:
        q.problems.append(f'{where} — 볼_것 `{row["볼_것"]}`에서 「클래스.속성」을 찾지 못했어요')
    off = sorted({ref.cls.name for ref in q.show + [c[0] for c in q.conditions] if ref.cls not in reached})
    if off:
        q.problems.append(f'{where} — {", ".join(off)}까지 가는 관계가 따라갈_관계에 없어요. 출발 {q.start.cls.name}에서 거기까지 어느 관계를 따라갈지 적습니다')
    return q


QUESTION_LINE = re.compile(r'^\s*(?:질문\s*)?(\d+)\s*[.)．:]\s*(\S.*)$')


def read_questions(path):
    """질문 목록(questions.md) → [(번호, 질문 글, 자리)]. 「1. 질문 글」처럼 번호를 붙인 줄만 질문으로 읽고, #으로 시작하는 줄은 설명이라 건너뛴다.
    같은 번호가 두 번이면 멈춘다."""
    path = Path(path)
    out, seen = [], {}
    for n, line in enumerate(read_text(path).splitlines(), 1):
        if line.lstrip().startswith('#'):
            continue
        m = QUESTION_LINE.match(line)
        if not m:
            continue
        number = int(m.group(1))
        if number in seen:
            raise Stop([Problem('질문 번호가 겹쳐요', f'{rel(path)}에 질문 {number}번이 두 번 있어요.', [seen[number], f'{rel(path)}:{n}'])])
        seen[number] = f'{rel(path)}:{n}'
        out.append((number, m.group(2).strip(), f'{rel(path)}:{n}'))
    return out


ASK_LINE = re.compile(r'^\s*[-*]\s+(\S.*)$')


def read_asks(path):
    """질문 목록 → {질문 번호: [(그 질문 아래 「- 」 줄의 자리, 그 줄 글)]} — 「- 」 줄은 그 질문을 값만 바꿔 실제로 물을 말이고, 줄마다 물을 값이 하나다."""
    path = Path(path)
    out, number = {}, None
    for n, line in enumerate(read_text(path).splitlines(), 1):
        if line.lstrip().startswith('#'):
            continue
        m = QUESTION_LINE.match(line)
        if m:
            number = int(m.group(1))
            out.setdefault(number, [])
        elif number is not None and (a := ASK_LINE.match(line)):
            out[number].append((f'{rel(path)}:{n}', a.group(1).strip()))
    return out


def paths_for(schema, questions):
    """질문마다 답할 길 → ([Path_], [질문 목록에 없는 번호의 길 자리]). 길이 없는 질문은 그렇다고 problems에 적는다."""
    rows = {}
    for where, row in schema.path_rows:
        rows.setdefault(number_of(row['번호']), []).append((where, row))
    out = []
    for number, text, _ in questions:
        found = rows.get(number)
        if not found:
            q = Path_(number, text, None)
            q.problems.append(f'스키마 초안에 질문 {number}의 길이 없어요 — paths.csv에 이 번호의 줄이 없어요')
            out.append(q)
            continue
        where, row = found[0]
        q = read_path(row, where, text, schema)
        if len(found) > 1:
            q.problems.append(f'질문 {number}의 길이 {len(found)}줄 있어요(' + ' · '.join(w for w, _ in found) + ') — 첫 줄만 봤어요')
        out.append(q)
    asked = {n for n, _, _ in questions}
    extra = [w for n, items in rows.items() if n not in asked for w, _ in items]
    return out, extra


# ───────────── 직전 초안과 달라진 곳 ─────────────
def kind_text(p):
    """속성의 자료형과 필수 — 스키마 그림과 같은 말(「날짜 · 필수」 · 「글자 · 필수 아님」)."""
    return f'{p.kind} · 필수' if p.required else f'{p.kind} · 필수 아님'


def differences(before, after):
    """두 스키마 사이에 새로 생기거나 없어지거나 바뀐 것 → [(무엇, 직전, 이번)]. before가 None이면 빈 목록."""
    if before is None:
        return []
    out = []
    for c in after.classes:
        old = before.klass(c.name)
        if old is None:
            out.append((f'클래스 {c.name}', '없음', f'새로 생김 — 식별자: {c.identifier}'))
            continue
        for p in c.props:
            q = old.prop(p.name)
            if q is None:
                out.append((f'속성 {c.name}.{p.name}', '없음', f'새로 생김 — {kind_text(p)}'))
            elif (q.kind, q.required) != (p.kind, p.required):
                out.append((f'속성 {c.name}.{p.name}', kind_text(q), kind_text(p)))
        out += [(f'속성 {c.name}.{q.name}', kind_text(q), '없어짐') for q in old.props if not c.prop(q.name)]
    out += [(f'클래스 {c.name}', '있었음', '없어짐') for c in before.classes if not after.klass(c.name)]
    for r in after.relations:
        old = before.relation(r.name)
        now = f'{r.start.name} → {r.end.name} {card_text(r.cardinality)}'
        if old is None:
            out.append((f'관계 {r.name}', '없음', f'새로 생김 — {now}'))
        elif (squash(old.start.name), squash(old.end.name), old.cardinality) != (squash(r.start.name), squash(r.end.name), r.cardinality):
            out.append((f'관계 {r.name}', f'{old.start.name} → {old.end.name} {card_text(old.cardinality)}', now))
    out += [(f'관계 {r.name}', f'{r.start.name} → {r.end.name}', '없어짐') for r in before.relations if not after.relation(r.name)]
    return out
