"""표 읽기 — 받은 원자료(data/)와 사람이 적은 표(app/features/)를 읽는다. 읽을 수 없는 곳은 그 자리(파일:줄)와 함께 쉬운 말로 알리고 멈춘다.

맨 위 #으로 시작하는 줄은 그 표의 설명이라 건너뛴다. 칸 이름은 띄어쓰기 · 밑줄을 빼고 견준다(「물을_값」 = 「물을 값」).
특정 표 · 칸 이름을 모른다. 미리 만들어 둔 코드 — 고치지 않는다.
"""
from pathlib import Path
import csv
import io
import re

ROOT = Path(__file__).resolve().parents[2]
DATA, FEATURES, OUTPUT = ROOT / 'data', ROOT / 'app/features', ROOT / 'output'
SHOW = 3      # 알림마다 예로 보일 자리 수
FREE_LAST = ('까닭', '근거')      # 맨 끝에 두는 자유 글 칸 — 큰따옴표 없이 든 쉼표로 칸이 늘면 그 칸의 글로 이어 읽는다
READ_NOTES = []      # 표를 읽으며 뜻으로 맞춘 곳(Problem) — 한 번 실행하는 동안 모아 화면의 「알아 둘 것」에 보인다
EXPECTED = 'expected.csv'
# 수업 모델 요청마다 답의 길이 상한 — 중계의 수업 모델은 답을 쓰기 전에 생각하는 몫까지 여기에 세어, 기본 4,000이면 스키마 초안 답이
# 생각만 하다 잘려 빈 답이 왔고(생각 4,000 · 답 0), 16,000에서도 생각 10,815 · 답 5,185에서 잘렸다(06-2 시험 2026-12-09). 상한이라 실제로 쓴 만큼만 든다.
# run.py가 llm_client.configure(…, max_tokens=)로 준다.
ANSWER_TOKENS = 32_000
EXPECTED_COLUMNS = ['번호', '물을_값', '답', '근거']      # 맞는 답 표 — 앞 셋은 비면 읽지 못한다


class Problem:
    """안 되는 곳 하나. kind = 무엇이 안 되는지(제목), text = 쉬운 말 설명, places = 예로 보일 자리(파일:줄 · 값)."""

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


class Table:
    """CSV 표 하나. header = 칸 이름들, rows = [(편집기 줄 번호, {칸: 값})]."""

    def __init__(self, path, header, rows):
        self.path, self.name, self.header, self.rows = Path(path), Path(path).name, header, rows

    def where(self, line):
        return f'{rel(self.path)}:{line}'


HANGUL = re.compile(r'[가-힣]')


def broken_korean(path, pieces):
    """한글이 ?로 바뀌어 저장된 자리가 있으면 그 파일:줄을 짚고 멈춘다. pieces = [(줄 번호, 칸이나 줄의 글)].
    Windows PowerShell이 파이프(|)로 넘긴 글은 한글이 모두 ?로 바뀐다. 그래서 한글은 하나도 없는데 ?가 이어진 글을 깨진 자리로 본다
    (「붙어 있는가?」처럼 한글 뒤에 붙은 ? 하나는 깨진 것이 아니다)."""
    first = {}      # 줄마다 처음 깨진 칸 하나
    for line, text in pieces:
        if '??' in text and not HANGUL.search(text):
            first.setdefault(line, text.strip())
    found = [f'{rel(path)}:{line} — 「{text[:40]}」' for line, text in first.items()]
    if found:
        raise Stop([Problem('한글이 ?로 바뀌어 저장됐어요',
                            f'{rel(path)}에 한글이 있어야 할 자리가 ?로 바뀐 줄이 있어요. Windows PowerShell이 파이프(|)로 넘긴 글의 한글을 ?로 바꾼 것이라, '
                            'Codex에게 이 파일을 파이프 없이 파일로 다시 써 달라고 부탁하세요.', found)])


def read_text(path):
    """글 파일 하나 — 없거나 UTF-8이 아니면 멈춘다."""
    path = Path(path)
    if not path.is_file():
        raise Stop([Problem('파일이 없어요', f'{rel(path)}가 없어요.')])
    try:
        return path.read_bytes().decode('utf-8-sig')
    except UnicodeDecodeError:
        raise Stop([Problem('파일을 읽지 못했어요', f'{rel(path)}이 UTF-8로 저장되어 있지 않아요. UTF-8로 다시 저장합니다.')])


def read_table(path, free_last=False):
    """free_last = 맨 끝 칸이 자유 글(까닭 · 근거)이면 큰따옴표 없이 든 쉼표로 늘어난 칸을 그 칸의 글로 이어 읽는다.
    그렇게 읽은 줄은 READ_NOTES에 남겨 화면에 밝힌다. 칸이 모자라거나 맨 끝이 자유 글이 아니면 멈춘다."""
    path = Path(path)
    reader = csv.reader(io.StringIO(read_text(path)))
    records = [(reader.line_num, record) for record in reader]
    broken_korean(path, [(line, cell) for line, record in records for cell in record])
    header, rows, joined = None, [], []
    short, long = [], []      # 칸이 모자란 줄(칸 사이 쉼표가 빠짐) · 남는 줄(값에 든 쉼표로 칸이 늚)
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
            (short if len(record) < len(header) else long).append(f'{rel(path)}:{line} — 머리 줄은 {len(header)}칸인데 이 줄은 {len(record)}칸')
            continue
        rows.append((line, {h: cell.strip() for h, cell in zip(header, record)}))
    problems = ([Problem('표를 읽지 못했어요', '칸이 머리 줄보다 모자란 줄이 있어요. 칸 사이 쉼표가 빠져 두 칸의 값이 한 칸에 붙었는지 봅니다.', short)] if short else []) + \
               ([Problem('표를 읽지 못했어요', '칸이 머리 줄보다 많은 줄이 있어요. 값에 쉼표가 들었으면 그 값을 큰따옴표로 감쌉니다.', long)] if long else [])
    if problems:
        raise Stop(problems)
    if joined:
        READ_NOTES.append(Problem(f'{header[-1]} 칸의 쉼표를 글로 읽었어요',
                                  f'맨 끝 {header[-1]} 칸에 큰따옴표 없이 쉼표가 들어 칸이 늘어난 줄이 있어요. 늘어난 칸은 {header[-1]} 칸의 글로 이어 읽었어요. '
                                  f'그 값을 큰따옴표로 감싸면 이 말은 나오지 않아요.', joined))
    return Table(path, header or [], rows)


def data_tables(folder=None):
    """받은 원자료 표 {파일 이름: Table} — 기본은 data/ 바로 아래."""
    return {p.name: read_table(p) for p in sorted((folder or DATA).glob('*.csv'))}


def columns_of(table, columns, needed):
    """표의 줄들을 정한 칸 이름으로 → [(줄 번호, {칸: 값})]. needed 칸이 머리 줄에 없으면 멈춘다."""
    by_key = {squash(h): h for h in table.header}
    missing = [c for c in needed if squash(c) not in by_key]
    if missing:
        raise Stop([Problem('표를 읽지 못했어요', f'{rel(table.path)}의 머리 줄에 {", ".join(missing)} 칸이 없어요. 머리 줄은 {", ".join(columns)}입니다.')])
    return [(line, {c: row.get(by_key.get(squash(c), ''), '').strip() for c in columns}) for line, row in table.rows]


def number_of(text):
    m = re.search(r'\d+', str(text))
    return int(m.group()) if m else None


def read_expected(folder=None):
    """맞는 답 표 → (Table, {(질문 번호, 물을 값): [(줄 번호, 답, 근거)]}). 적힌 그대로 둔다."""
    table = read_table((folder or FEATURES) / EXPECTED, free_last=True)
    out = {}
    for line, row in columns_of(table, EXPECTED_COLUMNS, EXPECTED_COLUMNS[:3]):
        if not any(row.values()):
            continue
        out.setdefault((number_of(row['번호']), row['물을_값'].strip()), []).append((line, row['답'], row['근거']))
    return table, out
