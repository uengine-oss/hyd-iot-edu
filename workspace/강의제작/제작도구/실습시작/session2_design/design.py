"""설계 실습의 일반 처리 — 표 읽기, 내 표대로 인스턴스와 연결 만들기, 넣기 전 검증, 모델 파일 쓰기, 길 찾기, 답 모으기, 기대 답과 견주기.

누가 어떤 표를 정해도 같은 일을 한다. 특정 클래스 이름이나 원자료의 칸 이름을 모르고, app/features/의 표가 말하는 대로만 한다.
제공 코드 — 고치지 않는다.
"""
from pathlib import Path
import csv
import datetime
import json
import math
import re

from app.utils.results import Stop, Blank, rel

ROOT = Path(__file__).resolve().parents[2]
DATA, FEATURES, OUTPUT = ROOT / 'data', ROOT / 'app/features', ROOT / 'output'

HEADERS = {
    'classes.csv': ['클래스', '뜻', '원자료_표', '식별자', '까닭'],
    'properties.csv': ['클래스', '속성', '원자료_칸', '자료형', '필수', '까닭'],
    'relations.csv': ['관계', '읽는_말', '시작', '종료', '카디널리티', '적어도_하나', '원자료_표', '시작_식별자', '종료_식별자', '까닭'],
    'questions.csv': ['번호', '질문', '물을_값', '출발', '조건', '볼_것', '까닭'],
    'expected.csv': ['번호', '물을_값', '답', '근거'],
}
MAY_BE_EMPTY = {'questions.csv': {'조건'}}
NAMES = {'클래스': (r'[A-Z][A-Za-z0-9]*', '영어 한 낱말(첫 글자 대문자)'),
         '속성': (r'[a-z][a-z0-9_]*', '영어 소문자와 밑줄'),
         '관계': (r'[A-Z][A-Z0-9_]*', '영어 대문자와 밑줄')}
TYPES = {'글자': 'string', '수': 'number', '날짜': 'date'}
WORD = {'string': '글자', 'number': '수', 'date': '날짜'}
REQUIRED = {'예': True, '아니오': False}
CARDINALITY = ('1:1', '1:N', 'N:1', 'N:M')
AT_LEAST = {'없음': [], '시작마다': ['from'], '종료마다': ['to'], '양쪽': ['from', 'to']}
LIST = ' | '        # 값 여럿(물을 값 · 볼 것 · 답)을 잇는 글자
NONE = '없음'
PIECE = re.compile(r'\{([^{}]*)\}')
COMPARE = {'같다': None, '이르다': 'date', '늦다': 'date', '작다': 'number', '크다': 'number'}


class ShapeErrors(Stop):
    """표 꼴이 어긋난 곳 여럿 — 줄마다 「파일:줄: 할 일」."""

    def __init__(self, items):
        super().__init__('\n'.join(items))
        self.items = items


# ───────────── 표 읽기 ─────────────
def read_csv(path, header=None):
    """→ (열 이름, [(줄 번호, {칸: 값})]). UTF-8로만 읽고, 맨 위 # 줄과 빈 줄은 건너뛴다(줄 번호는 편집기에 보이는 번호).
    UTF-8이 아닌 글자 · 칸 수가 열 이름과 다른 줄 · 받은 빈 틀과 다른 열 이름 줄은 파일:줄로 멈춘다."""
    path = Path(path)
    if not path.is_file():
        raise Stop(f'{rel(path)}: 파일이 없습니다 — 받은 파일을 지우거나 이름을 바꾸지 않습니다.')
    raw = path.read_bytes()
    try:
        text = raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        for n, line in enumerate(raw.split(b'\n'), 1):
            try:
                line.decode('utf-8')
            except UnicodeDecodeError:
                raise Stop(f'{rel(path)}:{n}: UTF-8로 저장되지 않은 글자가 있습니다 — Codex에게 「이 파일을 UTF-8로 다시 저장해 줘」라고 부탁합니다.')
        raise
    head, rows = None, []
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip() or (head is None and line.lstrip().startswith('#')):
            continue
        try:
            cells = [c.strip() for c in next(csv.reader([line], strict=True))]
        except csv.Error as e:
            raise Stop(f'{rel(path)}:{n}: 표의 한 줄로 읽히지 않습니다({e}) — 쉼표가 든 값은 큰따옴표로 감싸고, 한 칸은 한 줄 안에 씁니다.')
        if head is None:
            if header is not None and cells != header:
                raise Stop(f'{rel(path)}:{n}: 열 이름 줄이 「{",".join(cells)}」입니다 — 받은 빈 틀의 열 이름 「{",".join(header)}」을 그대로 둡니다.')
            if '' in cells or len(set(cells)) != len(cells):
                raise Stop(f'{rel(path)}:{n}: 열 이름에 빈 칸이나 같은 이름이 있습니다.')
            head = cells
            continue
        if len(cells) != len(head):
            more = '많습니다 — 값 안에 쉼표가 있으면 그 값을 큰따옴표로 감쌉니다' if len(cells) > len(head) else '적습니다 — 빈 칸도 쉼표로 자리를 둡니다'
            raise Stop(f'{rel(path)}:{n}: 칸 수({len(cells)}칸)가 열 이름({len(head)}칸)보다 {more}.')
        rows.append((n, dict(zip(head, cells))))
    if head is None:
        raise Stop(f'{rel(path)}: 열 이름 줄이 없습니다 — 받은 파일의 열 이름 줄을 지우지 않습니다.')
    return head, rows


def data_tables():
    """data/의 표 전부 {파일 이름: (열 이름, 줄들)} — 파일 이름 차례."""
    tables = {p.name: read_csv(p) for p in sorted(DATA.glob('*.csv'))}
    if not tables:
        raise Stop('data/에 표(.csv)가 없습니다 — 받은 원자료를 지우지 않습니다.')
    return tables


def feature(name):
    return read_csv(FEATURES / name, HEADERS[name])[1]


def norm(value):
    """견줄 때 쓰는 꼴 — 겹친 빈칸을 하나로, 수로 읽히는 글은 같은 수면 같은 글(65 = 65.0)."""
    text = re.sub(r'\s+', ' ', str(value)).strip()
    try:
        number = float(text)
    except ValueError:
        return text
    return ('%g' % number) if math.isfinite(number) else text


def shown(value):
    """모델 값 → 화면 · 답의 글. 없는 값은 「없음」."""
    if value is None or value == '':
        return NONE
    if isinstance(value, float):
        return '%g' % value
    return str(value)


# ───────────── 식별자 꼴 ─────────────
def pattern(text):
    """「{칸}:{칸}」 → (조각 칸 이름들, 사이 글자들) — 사이 글자는 조각 수 + 1개(앞 · 사이 · 끝). 꼴이 아니면 None."""
    pieces = PIECE.findall(text)
    between = PIECE.split(text)[0::2]
    if not pieces or any('{' in x or '}' in x for x in between) or '' in [p.strip() for p in pieces]:
        return None
    return [p.strip() for p in pieces], between


def make_id(pat, row):
    """원자료 한 줄로 지은 식별자. 조각 칸 가운데 빈 칸이 있으면 None(그 줄은 인스턴스 · 연결을 만들지 않는다)."""
    pieces, between = pat
    values = [row[p] for p in pieces]
    if any(v == '' for v in values):
        return None
    return between[0] + ''.join(v + b for v, b in zip(values, between[1:]))


def typed(value, kind):
    """원자료 글 → 모델 값. 자료형에 맞지 않으면 ValueError."""
    if kind == 'number':
        number = float(value.replace(' ', ''))
        if not math.isfinite(number):
            raise ValueError(value)
        return number
    if kind == 'date':
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
            raise ValueError(value)
        datetime.date.fromisoformat(value)
        return value
    return value


# ───────────── 스키마 표 읽기 — 표 꼴 검사 ─────────────
def schema_tables(tables):
    """app/features의 스키마 표 셋 → 스키마. 꼴이 어긋난 곳은 모두 모아 파일:줄로 멈춘다(ShapeErrors)."""
    errs = []
    cpath, ppath, rpath = (FEATURES / n for n in ('classes.csv', 'properties.csv', 'relations.csv'))
    crows, prows, rrows = feature('classes.csv'), feature('properties.csv'), feature('relations.csv')
    if not crows:
        raise Blank('app/features/classes.csv에 클래스를 한 줄 이상 적은 뒤 다시 실행합니다.')

    def filled(path, n, row):
        blank = [k for k, v in row.items() if v == '' and k not in MAY_BE_EMPTY.get(path.name, ())]
        for k in blank:
            errs.append(f'{rel(path)}:{n}: 「{k}」 칸이 비었습니다 — 칸마다 값을 적습니다.')
        return not blank

    def named(path, n, kind, value):
        regex, words = NAMES[kind]
        if re.fullmatch(regex, value):
            return True
        errs.append(f'{rel(path)}:{n}: {kind} 이름 「{value}」은 {words}로 씁니다 — 우리말 뜻은 「{"읽는_말" if kind == "관계" else "뜻"}」 칸에 적습니다.' if kind != '속성'
                    else f'{rel(path)}:{n}: 속성 이름 「{value}」은 {words}로 씁니다.')
        return False

    def columns(table):
        return ', '.join(tables[table][0])

    def id_pattern(path, n, col, text, table):
        pat = pattern(text)
        if pat is None:
            errs.append(f'{rel(path)}:{n}: {col} 「{text}」는 원자료 표의 칸 이름을 중괄호에 넣어 씁니다 — {{칸}} 또는 {{칸}}:{{칸}} 꼴.')
            return None
        missing = [p for p in pat[0] if p not in tables[table][0]]
        if missing:
            errs.append(f'{rel(path)}:{n}: {col}의 {{{missing[0]}}}가 {table}의 칸 이름에 없습니다 — {table}의 칸: {columns(table)}')
            return None
        return pat

    classes = {}
    for n, r in crows:
        if not filled(cpath, n, r) or not named(cpath, n, '클래스', r['클래스']):
            continue
        name, table = r['클래스'], r['원자료_표']
        if name in classes:
            errs.append(f'{rel(cpath)}:{n}: 클래스 {name}이 {classes[name]["line"]}줄에도 있습니다 — 클래스는 한 줄에 하나만 적습니다.')
            continue
        if table not in tables:
            errs.append(f'{rel(cpath)}:{n}: 원자료_표 「{table}」가 data/에 없습니다 — data/의 표: {", ".join(tables)}')
            continue
        pat = id_pattern(cpath, n, '식별자', r['식별자'], table)
        if pat:
            classes[name] = {'line': n, 'meaning': r['뜻'], 'table': table, 'id_text': r['식별자'], 'id': pat, 'props': {}}
    for n, r in prows:
        if not filled(ppath, n, r):
            continue
        cls, prop = r['클래스'], r['속성']
        if cls not in classes:
            errs.append(f'{rel(ppath)}:{n}: 클래스 「{cls}」가 classes.csv에 없습니다 — 클래스 표에 먼저 적습니다.')
            continue
        if not named(ppath, n, '속성', prop):
            continue
        if prop == 'id':
            errs.append(f'{rel(ppath)}:{n}: 「id」는 식별자가 들어가는 자리라 속성 이름으로 쓰지 않습니다.')
            continue
        if prop in classes[cls]['props']:
            errs.append(f'{rel(ppath)}:{n}: {cls}의 속성 {prop}이 {classes[cls]["props"][prop]["line"]}줄에도 있습니다.')
            continue
        table = classes[cls]['table']
        if r['원자료_칸'] not in tables[table][0]:
            errs.append(f'{rel(ppath)}:{n}: 원자료_칸 「{r["원자료_칸"]}」이 {cls}의 원자료 표 {table}에 없습니다 — {table}의 칸: {columns(table)}')
            continue
        if r['자료형'] not in TYPES:
            errs.append(f'{rel(ppath)}:{n}: 자료형 「{r["자료형"]}」 — {" · ".join(TYPES)} 가운데 하나로 적습니다.')
            continue
        if r['필수'] not in REQUIRED:
            errs.append(f'{rel(ppath)}:{n}: 필수 「{r["필수"]}」 — 예 · 아니오 가운데 하나로 적습니다.')
            continue
        classes[cls]['props'][prop] = {'line': n, 'col': r['원자료_칸'], 'type': TYPES[r['자료형']], 'required': REQUIRED[r['필수']]}
    relations = {}
    for n, r in rrows:
        if not filled(rpath, n, r) or not named(rpath, n, '관계', r['관계']):
            continue
        name, table = r['관계'], r['원자료_표']
        if name in relations:
            errs.append(f'{rel(rpath)}:{n}: 관계 {name}이 {relations[name]["line"]}줄에도 있습니다.')
            continue
        bad = [x for x in (r['시작'], r['종료']) if x not in classes]
        if bad:
            errs.append(f'{rel(rpath)}:{n}: {"시작" if bad[0] == r["시작"] else "종료"} 「{bad[0]}」이 classes.csv에 없는 클래스입니다 — 클래스 표에 먼저 적습니다.')
            continue
        if r['카디널리티'] not in CARDINALITY:
            errs.append(f'{rel(rpath)}:{n}: 카디널리티 「{r["카디널리티"]}」 — 「시작 쪽 수:종료 쪽 수」로 {" · ".join(CARDINALITY)} 가운데 하나를 적습니다.')
            continue
        if r['적어도_하나'] not in AT_LEAST:
            errs.append(f'{rel(rpath)}:{n}: 적어도_하나 「{r["적어도_하나"]}」 — {" · ".join(AT_LEAST)} 가운데 하나를 적습니다.')
            continue
        if table not in tables:
            errs.append(f'{rel(rpath)}:{n}: 원자료_표 「{table}」가 data/에 없습니다 — data/의 표: {", ".join(tables)}')
            continue
        ends = {}
        for side, col, cls in (('a', '시작_식별자', r['시작']), ('b', '종료_식별자', r['종료'])):
            pat = id_pattern(rpath, n, col, r[col], table)
            if pat is None:
                continue
            own = classes[cls]['id']
            if len(pat[0]) != len(own[0]) or pat[1] != own[1]:
                errs.append(f'{rel(rpath)}:{n}: {col} 「{r[col]}」의 꼴이 {cls}의 식별자 「{classes[cls]["id_text"]}」와 다릅니다 — '
                            f'조각 수(이 칸 {len(pat[0])}개 · 식별자 {len(own[0])}개)와 잇는 글자가 같아야 {cls}를 찾습니다(칸 이름은 달라도 됩니다).')
                continue
            ends[side] = pat
        if len(ends) == 2:
            relations[name] = {'line': n, 'reads': r['읽는_말'], 'from': r['시작'], 'to': r['종료'], 'card': r['카디널리티'],
                               'least': AT_LEAST[r['적어도_하나']], 'table': table, 'a': ends['a'], 'b': ends['b'],
                               'a_text': r['시작_식별자'], 'b_text': r['종료_식별자']}
    if errs:
        raise ShapeErrors(errs)
    return {'classes': classes, 'relations': relations}


def schema_json(schema):
    """07이 받는 꼴의 schema.json 내용(지금 graph-lab data/model과 같은 열쇠)."""
    classes = {}
    for name, c in schema['classes'].items():
        required = {'id': 'string', **{p: v['type'] for p, v in c['props'].items() if v['required']}}
        optional = {p: v['type'] for p, v in c['props'].items() if not v['required']}
        classes[name] = {'meaning': c['meaning'], 'required': required, 'optional': optional, 'source': {p: v['col'] for p, v in c['props'].items()}}
    relations = {name: {'from': r['from'], 'to': r['to'], 'reads': r['reads'], 'cardinality': r['card'], 'at_least_one': list(r['least'])}
                 for name, r in schema['relations'].items()}
    return {'classes': classes, 'relations': relations, 'identity': {name: c['id_text'] for name, c in schema['classes'].items()}}


# ───────────── 내 표대로 채우기 + 넣기 전 검증 ─────────────
def lines_text(table, lines, limit=6):
    shown_lines = ' · '.join(str(x) for x in lines[:limit]) + (' …' if len(lines) > limit else '')
    return f'{table}:{shown_lines}'


def fill(schema, tables):
    """내 표대로 원자료를 인스턴스 · 연결로. → (graph.json 내용, 검증 보고).
    보고 = {'errors': [(검사, 글)], 'notices': [(검사, 글)], 'classes': {클래스: 셈}, 'relations': {관계: 셈}, 'examples': {클래스: (줄, 원자료 줄, 노드)}}."""
    errors, notices = [], []
    nodes, made = {}, {}
    report = {'errors': errors, 'notices': notices, 'classes': {}, 'relations': {}, 'examples': {}}
    for cls, c in schema['classes'].items():
        head, rows = tables[c['table']]
        found, blank = {}, []
        for n, row in rows:
            key = make_id(c['id'], row)
            if key is None:
                blank.append(n)
                continue
            found.setdefault(key, []).append((n, row))
        made[cls] = {}
        empty, wrong, clash = {}, {}, []
        for key, group in found.items():
            props = {'id': key}
            for prop, p in c['props'].items():
                values = {}
                for n, row in group:
                    value = row[p['col']]
                    if value == '':
                        if p['required']:
                            empty.setdefault(prop, []).append(n)
                        continue
                    try:
                        value = typed(value, p['type'])
                    except ValueError:
                        wrong.setdefault(prop, []).append((n, row[p['col']]))
                        continue
                    values.setdefault(norm(value), (value, []))[1].append(n)
                if len(values) > 1:
                    clash.append((key, prop, values))
                if values:
                    props[prop] = next(iter(values.values()))[0]
            made[cls][key] = {'labels': [cls], 'props': props}
            nodes[(cls, key)] = group
        merged = [(key, group) for key, group in found.items() if len(group) > 1]
        if merged:      # 클래스마다 카드 하나 — 첫 예를 자세히, 나머지는 이름만
            key, group = merged[0]
            differ = [col for col in head if len({row[col] for _, row in group}) > 1]
            say = (f' 이 {len(group)}줄은 {differ[0]} 칸 값이 다릅니다(' + ' · '.join(dict.fromkeys(row[differ[0]] for _, row in group)) + ').') if differ else ' 이 줄들은 칸 값이 모두 같습니다.'
            more = f' 이렇게 여러 줄이 모인 인스턴스가 모두 {len(merged)}개예요(' + ' · '.join(f'`{k}`' for k, _ in merged[:6]) + (' …' if len(merged) > 6 else '') + ').' if len(merged) > 1 else ''
            notices.append(('식별자', f'{cls} `{key}` 하나에 {lines_text(c["table"], [n for n, _ in group])}줄이 모였어요.{say}{more} '
                                    '같은 것이면 그대로 두고, 다른 것이면 식별자가 하나만 가리키게 고치세요.'))
        if blank:
            notices.append(('식별자', f'{cls}: 식별자 칸이 빈 {len(blank)}줄은 인스턴스를 만들지 않았어요({lines_text(c["table"], blank)}).'))
        for key, prop, values in clash:
            parts = ' · '.join(shown(v[0]) for v in values.values())
            where = ' · '.join(f'{c["table"]}:{v[1][0]}' for v in values.values())
            errors.append(('식별자', f'{cls} `{key}` 하나에 {prop} 값 {parts}이 함께 들어오려 해요({where}). 이 값이 누구의 값인지 다시 보세요.'))
        for prop, lines in empty.items():
            errors.append(('필수 여부', f'{cls}의 {prop} 속성이 필수인데 빈 줄이 {len(lines)}개예요(예: {c["table"]}:{lines[0]}). '
                                      '자료에 없는 게 맞으면 필수를 아니오로, 빠진 거라면 자료를 보낸 쪽에 물을 일입니다.'))
        for prop, bad in wrong.items():
            kind = WORD[c['props'][prop]['type']]
            errors.append(('자료형', f'{cls}의 {prop} 속성은 {kind}로 정했는데 {kind}로 읽히지 않는 값이 {len(bad)}줄이에요(예: {c["table"]}:{bad[0][0]} 「{bad[0][1]}」). '
                                    '자료형이 맞는지, 원자료 칸이 맞는지 다시 보세요.'))
        report['classes'][cls] = {'table': c['table'], 'rows': len(rows), 'instances': len(found), 'blank': len(blank),
                                  'merged': sum(len(g) - 1 for _, g in merged), 'empty': sum(map(len, empty.values())),
                                  'wrong': sum(map(len, wrong.values())), 'clash': len(clash)}
        if found:
            key, group = next(iter(found.items()))
            report['examples'][cls] = (group[0][0], group[0][1], made[cls][key])
    rels = []
    for name, r in schema['relations'].items():
        head, rows = tables[r['table']]
        links, blank, lost = {}, [], {'a': [], 'b': []}
        for n, row in rows:
            a, b = make_id(r['a'], row), make_id(r['b'], row)
            if a is None or b is None:
                blank.append(n)
                continue
            miss = [side for side, cls, key in (('a', r['from'], a), ('b', r['to'], b)) if key not in made[cls]]
            for side in miss:
                lost[side].append((n, a if side == 'a' else b))
            if not miss:
                links.setdefault((a, b), []).append(n)
        for side, word, cls in (('a', '시작', r['from']), ('b', '종료', r['to'])):
            if lost[side]:
                n, key = lost[side][0]
                example = next(iter(made[cls]), None)
                like = f' {cls}의 식별자는 `{example}` 꼴인데 이 연결의 {word} 쪽은 `{key}`입니다.' if example else f' {cls} 인스턴스가 하나도 없습니다.'
                errors.append(('관계의 시작 · 종료', f'관계 {name}: {r["table"]} {n}줄에서 {word} `{key}`를 {cls}에서 찾지 못했어요(못 찾은 줄 {len(lost[side])}개).{like}'))
        if blank:
            notices.append(('관계의 시작 · 종료', f'관계 {name}: 식별자 칸이 빈 {len(blank)}줄은 연결을 만들지 않았어요({lines_text(r["table"], blank)}).'))
        twice = [(k, v) for k, v in links.items() if len(v) > 1]
        for (a, b), lines in twice[:3]:
            notices.append(('관계의 시작 · 종료', f'관계 {name}: `{a}` → `{b}`를 잇는 줄 {len(lines)}개가 연결 하나가 됐어요({lines_text(r["table"], lines)}).'))
        broke = 0
        left, right = r['card'].split(':')
        for side_one, other, word_one, word_other in ((left, 'b', r['from'], r['to']), (right, 'a', r['to'], r['from'])):
            if side_one != '1':
                continue
            count = {}
            for (a, b), lines in links.items():
                key = b if other == 'b' else a
                count.setdefault(key, []).append((a if other == 'b' else b, lines[0]))
            over = {k: v for k, v in count.items() if len(v) > 1}
            if over:
                broke += len(over)
                k, v = next(iter(over.items()))
                errors.append(('카디널리티', f'관계 {name}({r["card"]})는 「{word_other} 하나에 {word_one} 하나까지」로 정했는데, `{k}`에 {word_one} {len(v)}개가 이어졌어요'
                                         f'({", ".join(f"`{x}`" for x, _ in v[:4])} — {lines_text(r["table"], [line for _, line in v])}). 이런 곳이 {len(over)}곳이에요.'))
        missing = 0
        for side in r['least']:
            cls, other = (r['from'], r['to']) if side == 'from' else (r['to'], r['from'])
            has = {(a if side == 'from' else b) for a, b in links}
            alone = [key for key in made[cls] if key not in has]
            if alone:
                missing += len(alone)
                where = nodes[(cls, alone[0])][0][0]
                errors.append(('적어도 하나', f'{name} 연결이 하나도 없는 {cls} 인스턴스가 {len(alone)}개예요(예: `{alone[0]}` — {schema["classes"][cls]["table"]}:{where}). '
                                           f'{other}와 적어도 하나 이어져야 한다고 정한 규칙이 자료와 맞는지, 규칙이 너무 센지 정하세요.'))
        report['relations'][name] = {'table': r['table'], 'rows': len(rows), 'links': len(links), 'blank': len(blank),
                                     'lost': len(lost['a']) + len(lost['b']), 'twice': sum(len(v) - 1 for _, v in twice), 'card': broke, 'least': missing}
        rels += [{'type': name, 'a': a, 'b': b, 'props': {}} for (a, b) in links]
    graph = {'nodes': [node for cls in schema['classes'] for node in made[cls].values()], 'rels': rels}
    return graph, report


def write_model(schema_value, graph):
    OUTPUT.mkdir(exist_ok=True)
    for name, value in (('schema.json', schema_value), ('graph.json', graph)):
        (OUTPUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')


def drop_model():
    """검증에 걸린 표로는 모델 파일을 남기지 않는다 — 옛 모델로 묻지 않게."""
    for name in ('schema.json', 'graph.json'):
        (OUTPUT / name).unlink(missing_ok=True)


# ───────────── 모델 파일 구조 검사(묻기 전에) ─────────────
def model_errors(schema, graph):
    """output/의 두 파일이 서로 맞는지 — ID 중복, 끝점 없음, 관계 방향, 스키마에 없는 종류 · 속성, 자료형."""
    out = []
    if not isinstance(schema, dict) or not all(isinstance(schema.get(k), dict) for k in ('classes', 'relations', 'identity')):
        return ['output/schema.json: classes · relations · identity가 없습니다.']
    if not isinstance(graph, dict) or not isinstance(graph.get('nodes'), list) or not isinstance(graph.get('rels'), list):
        return ['output/graph.json: nodes · rels 목록이 없습니다.']
    ids = {cls: set() for cls in schema['classes']}
    for i, n in enumerate(graph['nodes']):
        labels, props = n.get('labels'), n.get('props')
        if not (isinstance(labels, list) and len(labels) == 1 and labels[0] in schema['classes'] and isinstance(props, dict)):
            out.append(f'output/graph.json nodes[{i}]: 종류(labels)가 스키마의 클래스 하나가 아닙니다 — {labels}')
            continue
        cls, key = labels[0], props.get('id')
        spec = schema['classes'][cls]
        if not isinstance(key, str) or not key:
            out.append(f'output/graph.json nodes[{i}]: {cls}의 id가 비었습니다.')
            continue
        if key in ids[cls]:
            out.append(f'output/graph.json nodes[{i}]: {cls} `{key}`가 두 번 있습니다(ID 중복).')
        ids[cls].add(key)
        kinds = {**spec['required'], **spec['optional']}
        for prop in spec['required']:
            if prop not in props:
                out.append(f'output/graph.json nodes[{i}]: {cls} `{key}`에 필수 속성 {prop}이 없습니다.')
        for prop, value in props.items():
            if prop not in kinds:
                out.append(f'output/graph.json nodes[{i}]: {cls} `{key}`의 {prop}은 스키마에 없는 속성입니다.')
            elif not fits(value, kinds[prop]):
                out.append(f'output/graph.json nodes[{i}]: {cls} `{key}`의 {prop} 값 {value!r}이 {WORD.get(kinds[prop], kinds[prop])}가 아닙니다.')
    for i, r in enumerate(graph['rels']):
        spec = schema['relations'].get(r.get('type'))
        if spec is None:
            out.append(f'output/graph.json rels[{i}]: 관계 {r.get("type")}가 스키마에 없습니다.')
            continue
        a_ok, b_ok = r.get('a') in ids.get(spec['from'], ()), r.get('b') in ids.get(spec['to'], ())
        if a_ok and b_ok:
            continue
        flipped = r.get('a') in ids.get(spec['to'], ()) and r.get('b') in ids.get(spec['from'], ())
        if flipped:
            out.append(f'output/graph.json rels[{i}]: {r["type"]}의 시작 `{r["a"]}`와 종료 `{r["b"]}`가 뒤바뀌었습니다(관계 방향 — 스키마는 {spec["from"]} → {spec["to"]}).')
        else:
            missing = [f'{word} `{r.get(side)}`가 {cls}에 없습니다' for side, word, cls, ok in (('a', '시작', spec['from'], a_ok), ('b', '종료', spec['to'], b_ok)) if not ok]
            out.append(f'output/graph.json rels[{i}]: {r["type"]}의 ' + ' · '.join(missing) + '(끝점 없음).')
    return out


def fits(value, kind):
    if kind == 'number':
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if kind == 'date':
        try:
            return isinstance(value, str) and typed(value, 'date') == value
        except ValueError:
            return False
    return isinstance(value, str)


def load_model():
    """output/의 두 파일. 없으면 build부터."""
    values = []
    for name in ('schema.json', 'graph.json'):
        path = OUTPUT / name
        if not path.is_file():
            raise Stop(f'output/{name}이 없습니다 — 먼저 python run.py build로 내 표대로 넣고, 넣기 전 검증을 통과시킵니다.')
        try:
            values.append(json.loads(path.read_text(encoding='utf-8')))
        except json.JSONDecodeError as e:
            raise Stop(f'output/{name}:{e.lineno}: JSON으로 읽히지 않습니다 — output/은 손으로 고치지 않습니다. python run.py build로 다시 씁니다.')
    return values


# ───────────── 질문 표 · 기대 답 표 ─────────────
def target(text):
    m = re.fullmatch(r'([A-Za-z][A-Za-z0-9_]*)\.([A-Za-z][A-Za-z0-9_]*)', text.strip())
    return (m.group(1), m.group(2)) if m else None


def parse_question(n, row):
    """질문 한 줄 → 질문(dict). 꼴이 어긋나면 Stop(파일:줄)."""
    path = rel(FEATURES / 'questions.csv')
    for k, v in row.items():
        if v == '' and k not in MAY_BE_EMPTY['questions.csv']:
            raise Stop(f'{path}:{n}: 「{k}」 칸이 비었습니다.')
    if not row['번호'].isdigit():
        raise Stop(f'{path}:{n}: 번호 「{row["번호"]}」는 숫자만 적습니다.')
    start = re.fullmatch(r'(\S+)(?:\s+(같다|이르다|늦다|작다|크다))?', row['출발'].strip())
    if not start or not target(start.group(1)):
        raise Stop(f'{path}:{n}: 출발 「{row["출발"]}」은 `클래스.속성` 꼴로 적습니다(물을 값과 견주려면 뒤에 이르다 · 늦다 · 작다 · 크다).')
    conditions, through = [], []
    for part in [x.strip() for x in row['조건'].split(';') if x.strip()]:
        m = re.fullmatch(r'(\S+)\s+있음', part) or re.fullmatch(r'(\S+)\s+(같다|이르다|늦다|작다|크다)\s+(.+)', part)
        if m and target(m.group(1)):
            conditions.append((*target(m.group(1)), m.group(2) if m.lastindex > 1 else '있음', m.group(3) if m.lastindex > 2 else None))
            continue
        m = re.fullmatch(r'([A-Z][A-Z0-9_]*)\s+지남', part)
        if m:
            through.append(m.group(1))
            continue
        raise Stop(f'{path}:{n}: 조건 「{part}」 — `클래스.속성 있음` · `클래스.속성 같다 값` 꼴로 적고, 여럿이면 ;로 잇습니다.')
    looks = [target(x) for x in row['볼_것'].split(LIST.strip())]
    if None in looks:
        raise Stop(f'{path}:{n}: 볼_것 「{row["볼_것"]}」 — `클래스.속성`을 ` | `로 잇습니다.')
    values = [x.strip() for x in row['물을_값'].split(LIST.strip()) if x.strip()]
    if not values or len(set(values)) != len(values):
        raise Stop(f'{path}:{n}: 물을_값 「{row["물을_값"]}」 — 물을 값을 ` | `로 잇고, 같은 값을 두 번 적지 않습니다.')
    return {'line': n, 'no': int(row['번호']), 'text': row['질문'], 'values': values, 'start': target(start.group(1)),
            'op': start.group(2) or '같다', 'conditions': conditions, 'through': through, 'looks': looks}


def questions():
    rows = feature('questions.csv')
    if not rows:
        raise Blank('app/features/questions.csv에 질문을 한 줄 이상 적은 뒤 다시 실행합니다.')
    out, seen = [], {}
    for n, row in rows:
        q = parse_question(n, row)
        if q['no'] in seen:
            raise Stop(f'{rel(FEATURES / "questions.csv")}:{n}: 같은 번호({q["no"]})의 질문이 {seen[q["no"]]}줄에도 있습니다 — 번호는 질문마다 하나씩 씁니다.')
        seen[q['no']] = n
        out.append(q)
    return out


def expected_rows():
    path = rel(FEATURES / 'expected.csv')
    out = []
    for n, row in feature('expected.csv'):
        blank = [k for k, v in row.items() if v == '']
        if blank:
            raise Stop(f'{path}:{n}: 「{blank[0]}」 칸이 비었습니다 — 값이 없으면 「없음」을 적습니다.')
        if not row['번호'].isdigit():
            raise Stop(f'{path}:{n}: 번호 「{row["번호"]}」는 숫자만 적습니다.')
        out.append({'line': n, 'no': int(row['번호']), 'value': row['물을_값'].strip(), 'answer': [x.strip() for x in row['답'].split(LIST.strip())],
                    'evidence': row['근거']})
    return out


# ───────────── 길 찾기 · 답 모으기 ─────────────
def all_paths(schema, start, goal):
    """출발 클래스에서 goal까지 관계를 따라가는 길(클래스를 두 번 지나지 않는 것) — 관계는 그은 방향이든 거꾸로든 따라간다.
    길 = [(관계, 지금 클래스, 다음 클래스, 그은 방향이면 True)]."""
    found = []

    def walk(cls, path, seen):
        if cls == goal:
            found.append(path)
            return
        for name, r in schema['relations'].items():
            if r['from'] == r['to']:
                continue
            for here, there, forward in ((r['from'], r['to'], True), (r['to'], r['from'], False)):
                if here == cls and there not in seen:
                    walk(there, path + [(name, here, there, forward)], seen | {there})
    walk(start, [], {start})
    return found


def route(schema, q):
    """질문이 지날 길(출발에서 볼 것 · 조건의 클래스마다) → 나무 꼴의 걸음들. 길이 없거나 둘 이상이면 Stop."""
    goals = list(dict.fromkeys([c for c, _ in q['looks']] + [c for c, *_ in q['conditions']]))
    steps = {}
    for goal in goals:
        if goal == q['start'][0]:
            continue
        options = all_paths(schema, q['start'][0], goal)
        if not options:
            raise Stop(f'{q["start"][0]}에서 {goal}까지 가는 관계가 없어요 — 관계 표에 두 클래스를 잇는 관계가 있어야 따라갈 수 있습니다.')
        if len(options) > 1 and q['through']:
            options = [p for p in options if all(t in [s[0] for s in p] for t in q['through'] if any(t in [s[0] for s in o] for o in options))]
        if len(options) != 1:
            said = ' / '.join(f'{i}) ' + say_path(q['start'][0], p) for i, p in enumerate(options, 1))
            raise Stop(f'{q["start"][0]}에서 {goal}까지 가는 길이 {len(options)}가지예요 — {said}. 조건 칸에 지날 관계를 `관계이름 지남`으로 적어 하나를 고릅니다.')
        for step in options[0]:
            there = step[2]
            if there in steps and steps[there] != step:
                raise Stop(f'{there}에 이르는 길이 둘이에요 — 조건 칸에 지날 관계를 `관계이름 지남`으로 적어 하나를 고릅니다.')
            steps[there] = step
    order, done = [], {q['start'][0]}
    while len(order) < len(steps):
        for there, step in steps.items():
            if there not in done and step[1] in done:
                order.append(step)
                done.add(there)
    return order


def say_path(start, path):
    text = start
    for name, here, there, forward in path:
        text += f' -{name}→ {there}' if forward else f' ←{name}- {there}'
    return text


def check_question(schema, q):
    """질문이 내 스키마로 물을 수 있는지 — 클래스 · 속성 · 견줌이 맞지 않으면 Stop(못 물음)."""
    props = lambda cls: {'id': 'string', **schema['classes'][cls]['required'], **schema['classes'][cls]['optional']}
    used = [q['start']] + q['looks'] + [(c, p) for c, p, *_ in q['conditions']]
    for cls, prop in used:
        if cls not in schema['classes']:
            raise Stop(f'클래스 표에 {cls} 클래스가 없어요 — classes.csv에 없는 클래스입니다.')
        if prop not in props(cls):
            raise Stop(f'{cls}에 {prop} 속성이 없어요 — 속성 표에 없는 속성입니다.')
    for cls, prop, op, value in [(*q['start'], q['op'], None)] + list(q['conditions']):
        kind, need = props(cls)[prop], COMPARE.get(op)
        if need and kind != need:
            if kind == 'string':
                raise Stop(('글자 속성에는 이르다 · 늦다를 쓸 수 없어요' if need == 'date' else '글자 속성에는 작다 · 크다를 쓸 수 없어요') +
                           f' — {cls}.{prop} 속성이 ' + ('날짜라면 속성 표의 자료형을 날짜로 정합니다.' if need == 'date' else '수라면 속성 표의 자료형을 수로 정합니다.'))
            raise Stop(f'{cls}.{prop} 속성은 {WORD[kind]}라서 {op} 대신 ' + ('이르다 · 늦다' if kind == 'date' else '작다 · 크다') + '를 씁니다.')
        for v in ([value] if value is not None else q['values']) if need else []:
            try:
                typed(v, need)
            except ValueError:
                raise Stop(f'{cls}.{prop} 속성과 {op}로 견줄 값 「{v}」가 {WORD[need]} 꼴이 아니에요' + (' — 날짜는 YYYY-MM-DD로 적습니다.' if need == 'date' else '.'))


def passes(value, op, against, kind):
    if op == '있음':
        return value not in (None, '')
    if value in (None, ''):
        return False
    if op == '같다':
        return norm(value) == norm(against)
    a, b = (float(value), float(against)) if kind == 'number' else (str(value), str(against))
    return a < b if op in ('이르다', '작다') else a > b


def answer(schema, graph, q, value):
    """그 물을 값으로 모은 답 줄들(값의 차례는 볼_것 차례) — 관계가 끝까지 이어지는 것만 줄이 된다."""
    props = lambda cls: {'id': 'string', **schema['classes'][cls]['required'], **schema['classes'][cls]['optional']}
    steps = route(schema, q)
    nodes = {}
    for n in graph['nodes']:
        nodes.setdefault(n['labels'][0], {})[n['props']['id']] = n['props']
    ahead, back = {}, {}
    for r in graph['rels']:
        ahead.setdefault(r['type'], {}).setdefault(r['a'], []).append(r['b'])
        back.setdefault(r['type'], {}).setdefault(r['b'], []).append(r['a'])
    cls, prop = q['start']
    kind = props(cls)[prop]
    rows = [{cls: key} for key, p in nodes.get(cls, {}).items() if passes(p.get(prop), q['op'], value, kind)]
    for name, here, there, forward in steps:
        more = []
        for row in rows:
            for key in (ahead if forward else back).get(name, {}).get(row[here], []):
                more.append({**row, there: key})
        rows = more
    for c, p, op, against in q['conditions']:
        rows = [row for row in rows if passes(nodes[c][row[c]].get(p), op, against, props(c)[p])]
    return [tuple(shown(nodes[c][row[c]].get(p)) for c, p in q['looks']) for row in rows], steps


# ───────────── 근거 확인 ─────────────
def id_pieces(value, pat):
    """식별자 값 → 조각 값들(그 클래스의 식별자 꼴의 사이 글자로 나눔). 꼴에 맞지 않거나 사이 글자가 비어 나눌 수 없으면 None."""
    _, between = pat
    if any(sep == '' for sep in between[1:-1]) or not value.startswith(between[0]) or not value.endswith(between[-1]):
        return None
    text, pieces = value[len(between[0]):len(value) - len(between[-1])], []
    for sep in between[1:-1]:
        cut = text.find(sep)
        if cut < 0:
            return None
        pieces.append(text[:cut])
        text = text[cut + len(sep):]
    return pieces + [text]


def id_split(item, looks, identity):
    """근거 확인에 넘길 기대 답 한 줄 — 볼_것이 식별자(`클래스.id`)인 값은 그 클래스의 식별자 꼴로 나눈 조각들로 바꾼다.
    식별자는 원자료 칸 여럿을 이어 지은 값이라 근거 줄에는 조각으로만 있다. 꼴에 맞지 않는 값은 그대로 두어 근거 확인이 그 값을 짚게 한다."""
    answer = []
    for i, v in enumerate(item['answer']):
        look = looks[i] if i < len(looks) else None
        pieces = id_pieces(v, pattern(identity[look[0]])) if look and look[1] == 'id' and look[0] in identity and v != NONE else None
        answer += pieces if pieces else [v]
    return dict(item, answer=answer)


def covers(text, cells):
    """근거 조각 하나(` · ` 사이 글)가 그 줄의 칸 값으로 남김없이 읽히는가 — 칸 값 하나이거나, 칸 값 여럿을 빈칸으로 이은 것(「A-01 앞 문」 = 코드 칸 「A-01」 + 이름 칸 「앞 문」).
    칸 값 안의 빈칸(「앞 문」처럼 낱말이 여럿인 값)은 그 칸 값 그대로 읽힌다. 그 줄의 칸 값이 아닌 말이 하나라도 남으면 읽히지 않는다.
    cells = 그 줄의 칸 값을 norm한 집합."""
    words = norm(text).split(' ')
    reach = [True] + [False] * len(words)      # reach[i] = 앞의 낱말 i개를 그 줄의 칸 값들로 남김없이 나눠 읽었다
    for end in range(1, len(words) + 1):
        reach[end] = any(reach[start] and norm(' '.join(words[start:end])) in cells for start in range(end))
    return reach[-1]


def evidence(item, tables):
    """기대 답 한 줄의 근거(`파일 · 값 · 값`, 표 둘이면 ;로) → 그 줄을 찾아 답의 값이 거기 있는지. 어긋난 곳의 글 목록.
    한 줄을 찾는 값은 ` · `로 나눠 적어도(`표.csv · A-01 · 앞 문`), 사람이 흔히 쓰듯 빈칸으로 이어 적어도(`표.csv · A-01 앞 문`) 읽는다(covers)."""
    out, cells, found = [], set(), []
    path = rel(FEATURES / 'expected.csv')
    for part in [x.strip() for x in item['evidence'].split(';') if x.strip()]:
        bits = [x.strip() for x in re.sub(r'\s+', ' ', part).split(' · ')]
        name, values = bits[0], [b for b in bits[1:] if b]
        if name not in tables:
            out.append(f'{path}:{item["line"]}: 근거의 파일 「{name}」이 data/에 없습니다 — 근거는 `파일 이름 · 그 줄을 찾는 값` 꼴입니다.')
            continue
        if not values:
            out.append(f'{path}:{item["line"]}: 근거 「{part}」에 그 줄을 찾는 값이 없습니다 — 파일 이름 뒤에 ` · 값`을 적습니다.')
            continue
        hits = [(n, row) for n, row in tables[name][1] if all(covers(v, {norm(c) for c in row.values()}) for v in values)]
        if not hits:
            out.append(f'{path}:{item["line"]}: 근거 「{part}」의 값을 모두 가진 줄이 {name}에 없습니다 — 근거에 적은 값이 모두 한 줄의 칸 값이어야 그 줄을 찾습니다.')
        elif len(hits) > 1:
            out.append(f'{path}:{item["line"]}: 근거 「{part}」에 맞는 줄이 {len(hits)}개입니다({lines_text(name, [n for n, _ in hits])}) — 한 줄만 가리키게 값을 더 적습니다.')
        else:
            found.append(f'{name}:{hits[0][0]}')
            cells |= {norm(c) for c in hits[0][1].values()}
    if found and not out:
        for v in item['answer']:
            if v != NONE and norm(v) not in cells:
                out.append(f'{path}:{item["line"]}: 답의 값 「{v}」이 근거 줄({", ".join(found)})에 없습니다 — 원자료 줄을 열어 값을 다시 봅니다.')
    return out


def ask(number=None):
    """질문마다 길을 찾아 답을 모으고 기대 답과 줄 수까지 견준다. → (스키마, 질문 결과 목록, 아직 묻지 않는 기대 답).
    질문마다 verdict(같음 · 다름 · 못 물음)는 결과와 기대 답을 견준 것이고, problems는 기대 답 표에서 볼 곳(꼴 · 근거 확인)이다 — 둘은 따로 보인다.
    아직 묻지 않는 기대 답 = 번호 없이 물었을 때 질문 표에 아직 없는 번호의 기대 답 줄 {'numbers': [번호], 'rows': 줄 수} 또는 None — 걸림이 아니라 알림이다.
    번호를 주어 물으면 그 번호의 줄만 견주고 다른 번호의 줄은 보지 않는다."""
    tables = data_tables()
    mine = schema_json(schema_tables(tables))
    schema, graph = load_model()
    if schema != mine:
        raise Stop('app/features의 스키마 표가 output/schema.json과 다릅니다 — 표를 고친 뒤 아직 넣지 않았어요. python run.py build를 먼저 실행합니다.')
    broken = model_errors(schema, graph)
    if broken:
        raise Stop('output/의 모델 파일이 스키마와 맞지 않습니다(output/은 손으로 고치지 않습니다 — python run.py build로 다시 씁니다). ' + ' / '.join(broken[:5]))
    qs = questions()
    asked = {q['no'] for q in qs}
    if number is not None:
        qs = [q for q in qs if q['no'] == number]
        if not qs:
            raise Stop(f'app/features/questions.csv에 번호 {number}의 질문이 없습니다 — 질문 표에 있는 번호: ' + ' · '.join(str(n) for n in sorted(asked)))
    expected = expected_rows()
    later = [e for e in expected if e['no'] not in asked] if number is None else []
    pending = {'numbers': sorted({e['no'] for e in later}), 'rows': len(later)} if later else None
    results = []
    for q in qs:
        mine_rows = [e for e in expected if e['no'] == q['no']]
        res = {'no': q['no'], 'text': q['text'], 'line': q['line'], 'looks': q['looks'], 'values': [], 'path': None, 'problems': []}
        res['problems'] += [f'{rel(FEATURES / "expected.csv")}:{e["line"]}: 물을 값 「{e["value"]}」이 질문 {q["no"]}의 물을 값({LIST.join(q["values"])})에 없습니다.'
                            for e in mine_rows if e['value'] not in q['values']]
        try:
            check_question(schema, q)
            for value in q['values']:
                got, steps = answer(schema, graph, q, value)
                res['path'] = say_path(q['start'][0], steps)
                res['steps'] = steps
                want = [e for e in mine_rows if e['value'] == value]
                for e in want:
                    if len(e['answer']) != len(q['looks']):
                        res['problems'].append(f'{rel(FEATURES / "expected.csv")}:{e["line"]}: 답의 값이 {len(e["answer"])}개인데 볼_것은 {len(q["looks"])}개예요 — 볼_것 차례대로 ` | `로 잇습니다.')
                    res['problems'] += evidence(id_split(e, q['looks'], schema['identity']), tables)
                exp_count, got_count = count([e['answer'] for e in want]), count(got)
                only_e = {k: (exp_count[k], got_count.get(k, 0)) for k in exp_count if exp_count[k] > got_count.get(k, 0)}
                only_g = {k: (exp_count.get(k, 0), got_count[k]) for k in got_count if got_count[k] > exp_count.get(k, 0)}
                res['values'].append({'value': value, 'expected': len(want), 'got': len(got), 'rows': got,
                                      'only_expected': only_e, 'only_result': only_g, 'no_expected': not want})
            # 판정은 결과 줄과 기대 답 줄을 견준 것만으로 정한다. 기대 답 표의 꼴 · 근거(problems)는 다른 일이라 판정에 섞지 않고 따로 알린다(actions.ask)
            same = all(not v['only_expected'] and not v['only_result'] and not v['no_expected'] for v in res['values'])
            res['verdict'] = '같음' if same else '다름'
        except Stop as exc:
            res['verdict'], res['reason'] = '못 물음', str(exc)
        results.append(res)
    return schema, results, pending


def count(rows):
    out = {}
    for row in rows:
        key = tuple(norm(v) for v in row)
        out[key] = out.get(key, 0) + 1
    return out
