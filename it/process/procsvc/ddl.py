"""PostgreSQL 표 정의(CREATE TABLE · COMMENT ON)를 읽는다. 올린 SQL은 실행하지 않는다.

읽기는 한 번이다(read): 글을 문장으로 가르고, 표를 만드는 문장과 주석 문장만 sqlglot으로 읽는다. 어느 스키마의 표인지는 부른 쪽이 정하므로(ddl_sync.place)
여기서는 적힌 그대로(적지 않았으면 None) 돌려준다. 읽지 못한 표는 파일을 통째로 거절하지 않고 까닭과 함께 뺀 것(skipped)으로 돌려준다.
다른 DB의 표 정의(MySQL · Oracle · SQL Server)는 문법이 조금 달라 우연히 읽히거나 엉뚱한 자리에서 틀렸다 — 먼저 알아보고 그 이름으로 거절한다.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError
from sqlglot.tokens import TokenType


def identifier(node: exp.Identifier) -> str:
    return node.name if node.args.get('quoted') else node.name.lower()


def quoted(name: str) -> str:
    if not isinstance(name, str) or not name or '\x00' in name:
        raise ValueError('비어 있거나 잘못된 SQL 식별자')
    return '"' + name.replace('"', '""') + '"'


def display_identifier(name: str) -> str:
    return name if re.fullmatch(r'[a-z_][a-z0-9_]*', name) else quoted(name)


def syntax_error(error: SqlglotError) -> str:
    """sqlglot 오류 → 학생이 읽는 한 마디(몇째 줄 · 몇째 칸 · 그 자리의 글자). 토큰 덤프 · 터미널 색 코드는 싣지 않는다(P1-25)."""
    errors = getattr(error, 'errors', None) or []
    if errors:
        e = errors[0]
        near = (e.get('highlight') or '').strip()
        return f"{e.get('line')}번째 줄 {e.get('col')}번째 칸" + (f"의 「{near[:40]}」" if near else '')
    return '따옴표나 괄호가 닫히지 않은 곳'


#: 다른 DB에만 있는 문법 — 글자와 주석을 지운 글에서 찾는다
OTHER_DATABASES = (
    ('SQL Server', re.compile(r'^\s*GO\s*$|\bCREATE\s+TABLE\s+\[|\bIDENTITY\s*\(\s*\d|\bNVARCHAR\s*\(|\[dbo\]', re.I | re.M)),
    ('MySQL', re.compile(r'\bENGINE\s*=|\bAUTO_INCREMENT\b|\bCREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?`', re.I)),
    ('Oracle', re.compile(r'\bN?VARCHAR2\b|\bNUMBER\s*\(\s*\d|\bSEGMENT\s+CREATION\b|\bPCTFREE\b', re.I)),
)
LITERAL_OR_COMMENT = re.compile(r"'(?:[^']|'')*'|--[^\n]*|/\*.*?\*/", re.S)
COPY_ROWS = re.compile(r'^COPY\s[^\n]*\sFROM\s+stdin;[^\n]*\n(?:.*?\n)??\\\.[^\n]*$', re.I | re.M | re.S)


def other_database(text: str) -> str | None:
    bare = LITERAL_OR_COMMENT.sub(' ', text)
    return next((name for name, sign in OTHER_DATABASES if sign.search(bare)), None)


def without_rows(text: str) -> tuple[str, int]:
    """pg_dump가 표 정의 사이에 섞어 둔 데이터(COPY … \\.)를 뺀 글과 뺀 묶음 수. 줄 번호는 그대로 둔다."""
    return COPY_ROWS.subn(lambda m: '\n' * m.group().count('\n'), text)


@lru_cache(maxsize=1)      # 같은 글을 표 · 주석 · 표본 행(legacy_meaning)이 이어서 읽는다 — 가르는 일은 한 번만
def _groups(text: str):
    """Token boundaries preserve semicolons inside literals and quoted names."""
    groups, current = [], []
    for token in sqlglot.tokenize(text, read='postgres'):
        if token.token_type == TokenType.SEMICOLON:
            if current:
                groups.append(tuple(current))
            current = []
        else:
            current.append(token)
    if current:
        groups.append(tuple(current))
    return tuple(groups)


def statement_groups(text: str):
    try:
        return _groups(text)
    except SqlglotError as error:
        raise ValueError(f'이 파일을 읽지 못했습니다. {syntax_error(error)}이 있습니다. 표 정의(CREATE TABLE) 문장을 확인하세요.') from error


@dataclass
class Read:
    """파일에서 읽은 것. tables = [(sqlglot 표, 괄호 앞 주석)] · comments = [(스키마 | None, 표, 열 | None, 글)] · keys = [(스키마 | None, 표, 열들, 가리키는 곳 | None)]
    (표를 만든 뒤 ALTER TABLE로 더한 기본 키 · 외래 키 — pg_dump가 이렇게 적는다) · skipped = [{table, line, why}]."""
    tables: list = field(default_factory=list)
    comments: list = field(default_factory=list)
    keys: list = field(default_factory=list)
    skipped: list = field(default_factory=list)


NAME = r'(?:"(?:[^"]|"")+"|[\w$]+)'
KEY = re.compile(rf'^ALTER\s+TABLE\s+(?:IF\s+EXISTS\s+)?(?:ONLY\s+)?(?:({NAME})\s*\.\s*)?({NAME})\s+ADD\s+(?:CONSTRAINT\s+{NAME}\s+)?'
                 rf'(?:PRIMARY\s+KEY\s*\(([^)]*)\)|FOREIGN\s+KEY\s*\(([^)]*)\)\s*REFERENCES\s+((?:{NAME}\s*\.\s*)?{NAME}\s*\([^)]*\)))', re.I)


def _plain(name: str | None) -> str | None:
    if name is None:
        return None
    return name[1:-1].replace('""', '"') if name.startswith('"') else name.lower()


def _creates_table(group) -> bool:
    # CREATE [TEMPORARY|UNLOGGED] TABLE. Other CREATE types are irrelevant.
    return group[0].token_type == TokenType.CREATE and 'TABLE' in [t.text.upper() for t in group[:4]]


def _table_name(group) -> str:
    words = [t.text for t in group]
    start = next(i for i, w in enumerate(words) if w.upper() == 'TABLE') + 1
    if [w.upper() for w in words[start:start + 3]] == ['IF', 'NOT', 'EXISTS']:
        start += 3
    end = next((i for i in range(start, len(words)) if words[i] in ('(', '') or words[i].upper() in ('AS', 'PARTITION', 'OF')), len(words))
    return ''.join(words[start:end])[:80] or '이름 없는 표'


def _why_not(group) -> str | None:
    words = ' '.join(t.text.upper() for t in group[:12])
    if ' PARTITION OF ' in f' {words} ':
        return '다른 표를 나눈 조각(PARTITION OF)이라 열이 적혀 있지 않습니다'
    if ' AS SELECT ' in f' {words} ' or ' AS WITH ' in f' {words} ':
        return '조회 결과로 만드는 표(AS SELECT)라 열이 적혀 있지 않습니다'
    return None


def read(text: str, tell=lambda done, total: None) -> Read:
    """표 정의 글 → 표 · 주석 · 키. tell(읽은 표, 전체 표)은 표를 하나 읽을 때마다 부른다. 다른 DB의 파일이거나 문장을 가를 수 없으면 ValueError."""
    database = other_database(text)
    if database:
        raise ValueError(f'{database}의 표 정의입니다. 지금은 PostgreSQL의 표 정의만 읽습니다. {database}에 있는 값은 「AI 에이전트 › 도구 연결」에서 '
                         '내 도구 서버를 등록해 읽습니다.')
    groups, out = statement_groups(text), Read()
    total, done, seen = sum(map(_creates_table, groups)), 0, set()
    tell(0, total)
    for group in groups:
        source = text[group[0].start:group[-1].end + 1]
        if _creates_table(group):
            done += 1
            name, why = _table_name(group), _why_not(group)
            if not why:
                try:
                    tree = sqlglot.parse_one(source, read='postgres')
                    if not isinstance(tree, exp.Create) or not isinstance(tree.this, exp.Schema) or not isinstance(tree.this.this, exp.Table):
                        why = '열 정의를 읽지 못했습니다'
                    elif not any(isinstance(node, exp.ColumnDef) for node in tree.this.expressions):
                        why = '열이 적혀 있지 않습니다'
                    elif tree.this.this.sql() in seen:
                        why = '같은 이름의 표가 앞에 이미 있습니다'
                    else:
                        seen.add(tree.this.this.sql())
                        header = next((t.comments for t in group if t.token_type == TokenType.L_PAREN), [])
                        out.tables.append((tree.this, ' '.join(c.strip() for c in header)))
                except SqlglotError as error:
                    # sqlglot 의 줄 번호는 이 문장 안의 것이다 — 파일의 줄 번호로 옮긴다
                    for e in getattr(error, 'errors', None) or []:
                        e['line'] = (e.get('line') or 1) + group[0].line - 1
                    why = f'{syntax_error(error)}{"을" if error.errors else "이 있어"} 읽지 못했습니다'
            if why:
                out.skipped.append({'table': name, 'line': group[0].line, 'why': why})
            tell(done, total)
        elif group[0].token_type == TokenType.COMMENT and len(group) > 2 and group[2].text.upper() in ('TABLE', 'COLUMN'):
            out.comments.append(_comment(source, group, text))
        elif group[0].text.upper() == 'ALTER':
            key = KEY.match(source)
            if key:
                schema, table, primary, foreign, target = key.groups()
                columns = [_plain(c.strip()) for c in (primary or foreign).split(',')]
                out.keys.append((_plain(schema), _plain(table), columns, target and re.sub(r'\s+', '', target)))
    return out


def _comment(source, group, text):
    """Explicit PostgreSQL COMMENT ON TABLE/COLUMN, including clear (IS NULL)."""
    clear = group[-1].token_type == TokenType.NULL
    # SQLGlot 27.24.2 rejects valid COMMENT ... IS NULL. Parse the same
    # target with an empty literal, then retain the explicit clear marker.
    if clear:
        source = text[group[0].start:group[-1].start] + "''"
    try:
        tree = sqlglot.parse_one(source, read='postgres')
    except SqlglotError as error:
        raise ValueError(f'{group[0].line}번째 줄의 주석(COMMENT ON)을 읽지 못했습니다. 문장을 확인하세요.') from error
    value = tree.args.get('expression')
    if not isinstance(tree, exp.Comment) or not isinstance(value, exp.Literal) or not value.is_string:
        raise ValueError(f'{group[0].line}번째 줄의 주석(COMMENT ON)에 따옴표로 감싼 글이 없습니다. 문장을 확인하세요.')
    target = tree.this
    if target.args.get('catalog'):
        raise ValueError(f'{group[0].line}번째 줄: 이름 앞에 데이터베이스 이름이 붙어 있습니다. 「스키마.표」까지만 적으세요.')
    kind = tree.args['kind'].upper()
    return (identifier(target.args['db']) if target.args.get('db') else None, identifier(target.this if kind == 'TABLE' else target.args['table']),
            identifier(target.this) if kind == 'COLUMN' else None, '' if clear else value.this)
