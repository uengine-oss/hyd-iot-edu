"""표 읽기와 알림 — 미리 만들어 둔 코드. 고치지 않는다.

app/features/ · data/의 CSV를 읽는다. 맨 윗줄 #은 그 파일에 무엇이 들어가는지 적은 줄이라 건너뛴다.
넣을 수 없는 줄은 버리지 않고 그 자리(파일:줄)와 까닭을 쉬운 말로 모아 알린다.
적은 꼴이 조금 달라도 뜻이 분명하면 그 뜻으로 읽고, 어떻게 읽었는지를 「알아 둘 것」으로 알린다:
- 조치 칸과 조건의 조치 값은 SOP 번호(SOP-COOL-11 같은)로 읽는다 — 값마다 이름을 함께 적어도 된다.
- 빈 입력 칸은 모름이다(시간 칸도 — 돌리지 않았으면 0을 적는다). 「30시간」 · 「30 h」처럼 단위를 붙여도 그 수로 읽는다.
- 조건은 「입력 연산자 값」이고 여럿이면 ;로 잇는다(모두 맞아야 그 규칙이 맞는다). 「그리고」 · and · &로 이어도,
  == · ≥ · ≤ · ≠로 써도, 값에 따옴표나 단위(h · 시간 · ℃)를 붙여도 같은 뜻으로 읽는다.
- 결정표 한 칸에 값을 여럿 적은 것(「원격 수동, 현장 제어」)은 「그 가운데 하나」(또는)로, 「-」는 그 입력이 무엇이든 상관없다는 뜻으로 읽는다.
- 따옴표 없이 쉼표가 든 글 칸(조건 · 상황 · 근거 문장)은 판정 · 운전 모드 칸을 기준으로 칸이 밀리지 않게 이어 읽는다.
  맨 끝 글 칸(근거 문장 · 까닭)은 쉼표 뒤가 띄어 쓰였거나 숫자 사이의 천 단위 쉼표일 때만 글 속 쉼표로 보고 이어 읽는다. 띄어 쓰지 않은 값이
  넘치는 줄(칸을 새로 더하고 칸 이름 줄에는 적지 않았거나, 칸 사이에 쉼표가 하나 더 든 줄)은 넣을 수 없는 줄로 알린다.
- 수 칸(감점액 · 시간 · 유온 · 환산값)에 천 단위 쉼표를 따옴표 없이 적어 칸이 갈린 것(「200,000」이 「200」과 「000」으로)은 한 수로 이어 읽는다.
그 밖에 뜻이 둘로 읽히거나 표끼리 어긋나는 것(같은 결정 · 같은 규칙이 두 줄, 결정의 입력 데이터에 없는 입력을 보는 규칙, 0 이하의 감점액)은
짐작으로 읽지 않고 넣을 수 없는 줄로 알린다 — 판정은 넣을 수 없는 줄이 하나도 없을 때만 한다.
"""
from pathlib import Path
import csv
import io
import re

ROOT = Path(__file__).resolve().parents[2]
FEATURES = ROOT / 'app' / 'features'
DATA = ROOT / 'data'

# 05에서 채우는 표 네 개(답안지 · SOP · 결정 · 규칙)의 칸 이름 — 빈 표의 머리 줄과 같다.
COLUMNS = {
    'expected_cases.csv': ['번호', '상황', '운전_모드', '조치', '팬100_연속_시간', '판정', '감점액', '근거_문장'],
    'sop_table.csv': ['SOP', '항목', '순서', '내용', '근거_문장'],
    'decisions.csv': ['결정', '물음', '입력_데이터', '여러_규칙이_맞을_때'],
    'rules.csv': ['결정', '규칙', '조건', '판정', '감점액', '근거_문장'],
}
# 있어도 되고 없어도 되는 열(맨 뒤에) — 답안지에 예상 유온을 적을 때
OPTIONAL = {'expected_cases.csv': ['예상_유온']}

# SOP에 들어가는 항목(항목 열의 값) — 이 차례로 카드에 보인다. 순서 열은 수행 단계에만 쓴다.
SLOTS = ['이름', '적용_대상', '구성_요소', '조치_종류', '완화_근본', '없애는_원인', '담당_역할', '작업_전제_조건',
         '안전_조건', '준비사항', '수행_단계', '금지_사항', '완료_확인_기준']
CHOICES = {'조치_종류': ('원격 조치', '정비 요청'), '완화_근본': ('완화', '근본')}
# SOP마다 한 줄만 두는 항목 — 나머지(작업_전제_조건 · 안전_조건 · 준비사항 · 금지_사항 · 완료_확인_기준)는 여럿이면 한 줄에 하나씩, 수행 단계는 순서마다 한 줄
SINGLE = ('이름', '적용_대상', '구성_요소', '조치_종류', '완화_근본', '없애는_원인', '담당_역할')

# 결정표가 볼 수 있는 입력과 그 값(글자 값은 고를 수 있는 값, 조치는 SOP 번호, 수 값은 단위)
INPUTS = {'운전_모드': ('원격 자동', '원격 수동', '현장 제어'), '조치': 'SOP', '조치_종류': CHOICES['조치_종류'],
          '팬100_연속_시간': 'h', '예상_유온': '℃'}
VERDICTS = ('허용', '제외', '감점')
ANSWERS = VERDICTS + ('판정할 수 없음',)      # 답안지 · 판단 기능이 낼 수 있는 판정
# 따옴표 없이 쉼표가 든 글 칸을 바로잡을 기준 — (글 칸, 기준 칸, 기준 칸에 올 수 있는 값). 조건 칸은 이론대로 「원격 수동, 현장 제어」처럼 쉼표를 쓴다
REALIGN = {'rules.csv': [('조건', '판정', VERDICTS)],
           'expected_cases.csv': [('상황', '운전_모드', INPUTS['운전_모드'])]}
# 수 칸 — 천 단위 쉼표를 따옴표 없이 적어 칸이 갈려도 한 수로 잇는다
NUMBERS = {'rules.csv': ('감점액',), 'expected_cases.csv': ('팬100_연속_시간', '감점액', '예상_유온')}
POLICIES = {'unique': 'Unique', 'priority': 'Priority', 'collect': 'Collect'}
ANY = ('-', '—', '상관없음', '아무거나')       # 결정표에서 「이 입력은 무엇이든 상관없다」
VALUES = re.compile(r'\s*(?:,|\||또는|\sor\s)\s*')    # 한 칸에 적은 여러 값(그 가운데 하나)
SOP_ID = re.compile(r'SOP-[A-Z]+-\d+')
CONDITION = re.compile(r'^\s*(\S+?)\s*(!=|<=|>=|=|<|>)\s*(.+?)\s*$')
JOINS = re.compile(r'\s*(?:;|&&|&|\s그리고\s|\sand\s|\sAND\s)\s*')     # 조건 여럿을 잇는 말
SAME_OPS = [('==', '='), ('≠', '!='), ('≥', '>='), ('≤', '<=')]       # 같은 뜻의 다른 연산자 글자
UNITS = re.compile(r'\s*(시간|h|H|℃|°C|도)\s*$')
THOUSANDS_HEAD = re.compile(r'\s*\d{1,3}(?:,\d{3})*')    # 단위가 붙기 전까지 이은 수(「1」 · 「1,234」) — fullmatch로 쓴다
THOUSANDS_TAIL = re.compile(r'^\d{3}(?!\d)')        # 천 단위 쉼표 뒤 토막(「667원/개」 · 「000」)


class Stop(Exception):
    """표를 아예 읽을 수 없을 때 — 그 자리와 까닭을 들고 멈춘다."""


def josa(word, pair):
    """알림 글에 넣은 값 뒤의 조사를 그 값의 끝 글자 받침으로 고른다 — pair는 '은는' · '이가' · '을를' 가운데 하나."""
    last = str(word).strip()[-1:]
    code = ord(last) - 0xAC00 if last else -1
    final = code % 28 != 0 if 0 <= code < 11172 else (last in '013678' or last.lower() in 'lmnr')
    return pair[0] if final else pair[1]


def short(path):
    path = Path(path)
    return path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else path.name


def read(path, columns, optional=(), realign=(), tail=None, numbers=()):
    """CSV 하나 → [(줄 번호, {칸: 값})]. 파일이 없거나 칸 이름이 다르면 그 자리를 들고 멈춘다. optional은 맨 뒤에 있어도 되는 칸(없으면 빈 값).
    따옴표 없이 쉼표가 든 글 칸 때문에 칸 수가 많은 줄은 뜻으로 바로잡는다 — realign [(글 칸, 기준 칸, 기준 칸에 올 수 있는 값)]은
    기준 칸이 그 값이 될 때까지 글 칸을 이어 붙이고, numbers [수 칸]은 천 단위 쉼표에서 갈린 수(「1」 · 「667원/개」)를 한 수로 잇고,
    그래도 남는 칸은 글 속 쉼표가 분명할 때만(쉼표 뒤가 띄어 쓰였거나 숫자 사이 천 단위 쉼표) tail 칸(없으면 맨 끝 칸)의 글로 이어 읽는다.
    그렇지 않은 줄은 짐작으로 읽지 않고 줄 값에 '_못읽음'(까닭)만 남긴다 — 부르는 쪽은 unreadable로 떼어 넣을 수 없는 줄로 알린다.
    읽은 꼴은 줄 값의 '_꼴'에 남긴다 — 부르는 쪽은 그 말을 「알아 둘 것」으로 보인다.
    줄 끝에 쉼표를 더 찍어 칸 수보다 많아진 빈 칸은 담긴 글이 없으니 그냥 뺀다(알리지 않는다)."""
    path = Path(path)
    if not path.exists():
        raise Stop(f'{short(path)} 파일이 없습니다')
    raw = path.read_bytes()
    try:
        lines = raw.decode('utf-8-sig').splitlines()
    except UnicodeDecodeError as e:
        line = raw[:e.start].count(b'\n') + 1
        raise Stop(f'{short(path)}:{line} 파일이 UTF-8이 아닌 글자표로 저장됐습니다 — Codex에게 이 파일을 UTF-8로 다시 써 달라고 합니다') from None
    broken = next((i for i, text in enumerate(lines) if '??' in text), None)
    if broken is not None:
        raise Stop(f'{short(path)}:{broken + 1} 한글이 「?」로 바뀌어 저장됐습니다. Windows PowerShell이 파이프(|)로 넘긴 글의 한글을 ?로 바꾼 것입니다 — '
                   'Codex에게 이 파일을 파이프 없이 다시 써 달라고 합니다')
    head = 0
    while head < len(lines) and (lines[head].startswith('#') or not lines[head].strip()):
        head += 1
    if head == len(lines):
        raise Stop(f'{short(path)}에 칸 이름 줄이 없습니다')
    names = [h.strip() for h in next(csv.reader([lines[head]]))]
    extra = names[len(columns):]
    if names[:len(columns)] != columns or extra != list(optional[:len(extra)]):
        more = f' (맨 뒤에 {", ".join(optional)}를 더해도 됩니다)' if optional else ''
        raise Stop(f'{short(path)}:{head + 1} 칸 이름 줄이 다릅니다 — 있어야 할 칸: {", ".join(columns)}{more} / 적힌 칸: {", ".join(names)}')
    columns = names
    rows = []
    reader = csv.reader(io.StringIO('\n'.join(lines[head + 1:]) + '\n'))
    for values in reader:
        line = head + 1 + reader.line_num
        if not any(v.strip() for v in values):
            continue
        said = []
        while len(values) > len(columns) and not values[-1].strip():      # 줄 끝에 쉼표를 하나 더 찍어 생긴 빈 칸 — 담긴 글이 없어 그냥 뺀다
            values = values[:-1]
        for free, anchor, allowed in realign:      # 글 칸에 따옴표 없이 쉼표가 들어간 줄 — 기준 칸이 맞는 값이 될 때까지 그 칸의 글로 이어 읽는다
            at_free, at_anchor, tried = columns.index(free), columns.index(anchor), values
            while len(tried) > len(columns) and tried[at_anchor].strip() not in allowed:
                tried = tried[:at_free] + [tried[at_free] + ',' + tried[at_free + 1]] + tried[at_free + 2:]
            if tried is not values and tried[at_anchor].strip() in allowed:      # 기준 칸이 맞는 값이 되지 않으면 이 칸의 쉼표가 아니다 — 되돌린다
                values = tried
                said.append(f'{free} 칸의 글에 따옴표 없이 쉼표가 있어, {anchor} 칸 앞까지를 {free} 칸 하나로 이어 읽었습니다 — 그 칸을 큰따옴표로 감싸면 표 편집기에서도 칸이 맞습니다')
        for name in [n for n in numbers if n in columns]:      # 수 칸의 천 단위 쉼표를 따옴표 없이 적어 칸이 갈린 줄 — 뒤 토막이 세 자리 수로 시작하는 동안 한 수로 잇는다(맨 뒤 선택 칸은 있을 때만)
            at, joined = columns.index(name), False
            while len(values) > len(columns) and THOUSANDS_HEAD.fullmatch(values[at]) and THOUSANDS_TAIL.match(values[at + 1]):
                values = values[:at] + [values[at] + ',' + values[at + 1]] + values[at + 2:]
                joined = True
            if joined:
                number_said = values[at].strip()
                said.append(f'{name} 칸의 수 「{number_said}」{josa(number_said, "을를")} 따옴표 없이 적어 쉼표에서 칸이 갈렸습니다 — 천 단위 쉼표로 보고 '
                            '한 수로 이어 읽었습니다. 그 칸을 큰따옴표로 감싸거나 쉼표 없이 적으면 표 편집기에서도 칸이 맞습니다')
        if len(values) > len(columns):      # 남은 쉼표 — tail 칸(근거 문장 같은 뒤쪽 글 칸)의 글 속 쉼표가 분명할 때만 그 칸의 글로 이어 읽는다
            at_tail, extra = (columns.index(tail) if tail in columns else len(columns) - 1), len(values) - len(columns)
            pieces = values[at_tail:at_tail + extra + 1]
            prose = all(piece.strip() and (piece[:1].isspace() or (before.rstrip()[-1:].isdigit() and THOUSANDS_TAIL.match(piece)))
                        for before, piece in zip(pieces, pieces[1:]))      # 글 속 쉼표는 뒤가 띄어 쓰이고, 칸을 가르는 쉼표는 다음 값이 바로 붙는다
            if not prose:      # 띄어 쓰지 않은 값이 넘친다 — 칸을 더하고 칸 이름 줄에는 적지 않았거나 칸 사이에 쉼표가 하나 더 든 줄이다. 짐작으로 읽지 않는다
                rows.append((line, {'_못읽음': f'칸이 칸 이름 줄보다 {extra}개 많습니다(칸 이름 {len(columns)}개 · 이 줄 {len(values)}개) — '
                                                 '칸을 새로 더하고 맨 윗줄 칸 이름 줄에는 적지 않았거나, 칸 사이에 쉼표가 하나 더 들어간 줄입니다. '
                                                 '글에 쉼표가 들었으면 그 칸을 큰따옴표로 감쌉니다', '_꼴': said}))
                continue
            values = values[:at_tail] + [','.join(pieces)] + values[at_tail + extra + 1:]
            said.append(f'{columns[at_tail]} 칸의 글에 따옴표 없이 쉼표가 있어 한 칸으로 이어 읽었습니다')
        values = values + [''] * (len(columns) - len(values))
        rows.append((line, {**{c: '' for c in optional}, **{c: v.strip() for c, v in zip(columns, values)}, '_꼴': said}))
    return rows


def unreadable(rows, where):
    """read가 짐작으로 읽지 않은 줄을 떼어 낸다 → (읽은 줄, 넣을 수 없는 줄 [(파일:줄, 까닭)])."""
    return ([(line, r) for line, r in rows if '_못읽음' not in r],
            [(f'{where}:{line}', r['_못읽음']) for line, r in rows if '_못읽음' in r])


def number(text):
    try:
        return float(UNITS.sub('', str(text).replace(',', '').strip()))
    except ValueError:
        return None


def split(text, mark='|'):
    return [x.strip() for x in str(text).split(mark) if x.strip()]


def sop_ids(text):
    """조치 칸 · 조건의 조치 값에서 SOP 번호만 차례대로(겹치면 한 번)."""
    return list(dict.fromkeys(SOP_ID.findall(str(text))))


def sop_values(value):
    """조건의 조치 값 → (SOP 번호 목록, 알릴 말). 값마다(쉼표 · 또는으로 나눈 것) SOP 번호가 하나 있어야 한다 — 이름은 함께 적어도 된다.
    SOP 번호가 없는 값(「예상_유온 >= 65」처럼 조건을 ;가 아닌 것으로 이은 것)이나 범위(SOP-COOL-11~13)는 읽지 않고 알린다."""
    ids, problems = [], []
    for piece in [p for p in VALUES.split(value) if p.strip()]:
        found = SOP_ID.findall(piece)
        if '~' in piece:
            problems.append(f'조치 값 「{piece.strip()}」{josa(piece, "은는")} 범위로 적었습니다 — SOP 번호를 하나씩 쉼표로 이어 적습니다')
        elif len(found) != 1:
            problems.append(f'조치 값 「{piece.strip()}」에서 SOP 번호(SOP-COOL-11 같은)를 하나 찾아야 하는데 {len(found)}개입니다 — 조건 여럿은 ;로 잇습니다')
        else:
            ids.append(found[0])
    return list(dict.fromkeys(ids)), problems


def unquote(value):
    return value.strip().strip('"\'「」“”‘’').strip()


def parse_condition(text):
    """조건 글 → ([(입력, 연산자, 값)], [알릴 말], 다르게 적은 꼴을 읽은 표준 꼴 또는 빈 글). 조건은 모두 맞아야 그 규칙이 맞는다.
    글자 입력(운전_모드 · 조치 · 조치_종류)의 값은 고를 수 있는 값의 튜플 — = 는 그 가운데 하나면, != 는 어느 것도 아니면 맞는다. 수 입력의 값은 수.
    값이 「-」인 조건은 그 입력이 무엇이든 상관없다는 뜻이라 tests에 넣지 않는다."""
    tests, problems, canon = [], [], []
    for part in [p for p in JOINS.split(f' {text} ') if p.strip()]:
        for other, same in SAME_OPS:
            part = part.replace(other, same)
        m = CONDITION.match(part)
        if not m:
            problems.append(f'조건 「{part.strip()}」{josa(part, "을를")} 「입력 연산자 값」 꼴로 읽지 못했습니다(연산자는 = != < <= > >=)')
            continue
        name, op, value = m[1], m[2], unquote(m[3])
        kind = INPUTS.get(name)
        if kind is None:
            problems.append(f'조건의 입력 「{name}」{josa(name, "을를")} 모릅니다 — 쓸 수 있는 입력: {", ".join(INPUTS)}')
        elif value in ANY:
            if op == '=':
                canon.append(f'{name} = {value}')
            else:
                problems.append(f'「{name}」의 「{value}」(무엇이든 상관없음)는 = 로 적습니다 — 지금 「{part.strip()}」')
        elif isinstance(kind, tuple) or kind == 'SOP':
            values, sop_said = sop_values(value) if kind == 'SOP' else ([unquote(v) for v in VALUES.split(value) if v.strip()], [])
            odd = [] if kind == 'SOP' else [v for v in values if v not in kind]
            if op not in ('=', '!='):
                problems.append(f'「{name}」{josa(name, "은는")} 글자 값이라 = 나 != 로만 견줍니다')
            elif sop_said:
                problems += sop_said
            elif odd:
                problems.append(f'「{name}」의 값 「{odd[0]}」{josa(odd[0], "은는")} 없는 값입니다 — 있는 값: {", ".join(kind)}')
            else:
                tests.append((name, op, tuple(values)))
                canon.append(f'{name} {op} {", ".join(values)}')
        elif number(value) is None:
            problems.append(f'「{name}」{josa(name, "은는")} 수로 견주는데 「{value}」{josa(value, "은는")} 수가 아닙니다')
        else:
            tests.append((name, op, number(value)))
            canon.append(f'{name} {op} {number(value):g}')
    if not canon and not problems:
        problems.append('조건이 비어 있습니다 — 어느 입력이든 상관없는 규칙이면 「입력 = -」로 적습니다')
    plain = re.sub(r'\s+', ' ', str(text)).strip()
    read_as = '; '.join(canon)
    return tests, problems, ('' if problems or read_as.replace(' ', '') == plain.replace(' ', '') else read_as)


SAY_NUMBER = {'팬100_연속_시간': ('팬 100 % 연속', '시간'), '예상_유온': ('예상 유온', ' ℃')}
SAY_OP = {'>': ' 넘음', '>=': ' 이상', '<': ' 미만', '<=': ' 이하', '=': '', '!=': ' 아님'}


def rule_words(rule):
    """규칙 한 줄 → 그 조건과 판정을 읽은 말(「원격 자동 · 원격 조치 → 허용」처럼). 결과 화면의 맞은 규칙 칸에 쓴다.
    「-」(상관없음)인 입력은 말하지 않는다 — 적힌 조건만 맞으면 되는 규칙이라서. 읽지 못한 조건은 적힌 글 그대로 둔다(그 줄은 넣을 수 없는 줄로 따로 알린다)."""
    said = []
    for part in [p for p in JOINS.split(f' {rule["조건"]} ') if p.strip()]:
        for other, same in SAME_OPS:
            part = part.replace(other, same)
        m = CONDITION.match(part)
        if not m:
            said.append(part.strip())
            continue
        name, op, value = m[1], m[2], unquote(m[3])
        if value in ANY:
            continue
        if name in SAY_NUMBER:
            label, unit = SAY_NUMBER[name]
            n = number(value)
            said.append(f'{label} {"딱 " if op == "=" else ""}{f"{n:g}" if n is not None else value}{unit}{SAY_OP[op]}')
        else:
            values = sop_ids(value) if INPUTS.get(name) == 'SOP' else [unquote(v) for v in VALUES.split(value) if v.strip()]
            said.append(' 또는 '.join(values) + (' 아님' if op == '!=' else ''))
    won = number(rule.get('감점액', ''))
    verdict = rule['판정'] + (f' {won:,.0f}원' if rule['판정'] == '감점' and won else '')
    return f'{" · ".join(said)} → {verdict}' if said else verdict


def policy(text):
    """결정의 여러_규칙이_맞을_때 글(「Priority(제외 먼저)」처럼 괄호 풀이가 붙어도 된다) → 'Unique' · 'Priority' · 'Collect' 가운데 하나, 모르는 글이면 None."""
    return POLICIES.get(str(text).split('(')[0].strip().lower())


def won_of(text):
    """감점액 칸 → 수(비우면 0), 읽을 수 없으면 None."""
    return 0.0 if not str(text).strip() else number(str(text).replace('원', ''))


def load_criteria(folder):
    """답안지 · SOP · 결정 · 규칙 표 네 개를 읽고 뜻을 확인한다 → (표 묶음 {파일: [(줄, 줄 값)]}, 알림 [(자리, 까닭)], 알아 둘 것 [(자리, 읽은 꼴)]).
    답안지 줄에는 읽은 SOP 번호(_sop) · 시간(_h) · 감점액(_won) · 예상 유온(_t)을 — 빈 입력 칸은 모름(None) —, 결정 줄에는 읽은 Hit Policy(policy)와
    입력 이름(_inputs)을, 규칙 줄에는 읽은 조건(tests — parse_condition)과 읽은 감점액(_won, 감점이 아니면 0)을 더해 둔다."""
    folder = Path(folder)
    tables = {name: read(folder / name, cols, OPTIONAL.get(name, ()), REALIGN.get(name, ()), '근거_문장', NUMBERS.get(name, ()))
              for name, cols in COLUMNS.items()}
    at = lambda name, line: f'{short(folder / name)}:{line}'
    problems, seen = [], {}
    for name in tables:      # 칸 수가 맞지 않아 읽지 못한 줄 — 짐작한 값으로 판정하지 않는다
        tables[name], bad = unreadable(tables[name], short(folder / name))
        problems += bad
    notes = [(at(name, line), said) for name, rows in tables.items() for line, r in rows for said in r['_꼴']]
    numbered = {}
    for line, r in tables['expected_cases.csv']:
        here = at('expected_cases.csv', line)
        if r['번호'].strip() and r['번호'].strip() in numbered:     # 판정에는 지장이 없지만 결과 표에서 어느 상황인지 헷갈린다
            notes.append((here, f'번호 {r["번호"].strip()}{josa(r["번호"].strip(), "이가")} {numbered[r["번호"].strip()]}에도 있습니다 — 상황마다 다른 번호를 씁니다'))
        numbered.setdefault(r['번호'].strip(), here)
        ids = sop_ids(r['조치'])
        r['_sop'] = ids[0] if len(ids) == 1 else ''
        if len(ids) != 1:
            problems.append((here, f'조치 칸에서 SOP 번호(SOP-COOL-11 같은)를 하나 찾아야 하는데 {len(ids)}개입니다 — 「{r["조치"]}」'))
        if r['운전_모드'] not in INPUTS['운전_모드']:
            problems.append((here, f'운전_모드에는 {" · ".join(INPUTS["운전_모드"])} 가운데 하나를 적습니다 — 지금 「{r["운전_모드"]}」'))
        if r['판정'] not in ANSWERS:
            problems.append((here, f'판정에는 {" · ".join(ANSWERS)} 가운데 하나를 적습니다 — 지금 「{r["판정"]}」'))
        for name, key, unit in (('팬100_연속_시간', '_h', '시간'), ('예상_유온', '_t', '℃')):      # 빈 칸은 모름
            raw = r[name].strip()
            r[key] = number(raw) if raw else None
            if raw and r[key] is None:
                problems.append((here, f'{name} 「{raw}」{josa(raw, "을를")} {unit} 수로 읽지 못했습니다(모르면 비워 둡니다)'))
            elif raw and (UNITS.search(raw) or ',' in raw):
                notes.append((here, f'{name} 「{raw}」 → {r[key]:g}{unit}으로 읽었습니다'))
        r['_won'] = won_of(r['감점액'])
        if r['판정'] == '감점' and not (r['_won'] or 0) > 0:
            problems.append((here, f'감점이면 감점액에 매뉴얼이 정한 원을 0보다 큰 수로 적습니다 — 지금 「{r["감점액"]}」'))
        elif r['판정'] != '감점' and r['_won'] != 0:
            problems.append((here, f'감점이 아니면 감점액을 비워 둡니다 — 지금 「{r["감점액"]}」'))
    for line, r in tables['sop_table.csv']:
        here = at('sop_table.csv', line)
        if not SOP_ID.fullmatch(r['SOP']):
            problems.append((here, f'SOP 칸에는 매뉴얼의 SOP 번호(SOP-COOL-11 같은)를 적습니다 — 지금 「{r["SOP"]}」'))
        if r['항목'] not in SLOTS:
            problems.append((here, f'항목 「{r["항목"]}」{josa(r["항목"], "을를")} 모릅니다 — SOP의 항목: {", ".join(SLOTS)}'))
            continue
        if r['항목'] in CHOICES and r['내용'] not in CHOICES[r['항목']]:
            problems.append((here, f'{r["항목"]}에는 {" · ".join(CHOICES[r["항목"]])} 가운데 하나를 적습니다 — 지금 「{r["내용"]}」'))
        if r['항목'] == '수행_단계' and not r['순서'].isdigit():
            problems.append((here, '수행 단계에는 순서(1, 2, 3 …)가 있어야 합니다'))
        key = (r['SOP'], r['항목'], r['순서'] if r['항목'] == '수행_단계' else '')
        if key in seen and (r['항목'] in SINGLE or r['항목'] == '수행_단계'):
            what = f'{r["항목"]} {key[2]}단계' if key[2] else r['항목']
            problems.append((here, f'{r["SOP"]}의 {what}{josa(what, "이가")} {seen[key]}에도 있습니다 — 한 줄로 합칩니다'))
        seen.setdefault(key, here)
        if not r['내용']:
            problems.append((here, '내용이 비어 있습니다'))
    decided = {}
    for line, r in tables['decisions.csv']:
        here = at('decisions.csv', line)
        if r['결정'] in decided:
            problems.append((here, f'결정 「{r["결정"]}」{josa(r["결정"], "이가")} {decided[r["결정"]]["_at"]}에도 있습니다 — 결정마다 한 줄입니다'))
            continue
        r['_at'] = here
        decided[r['결정']] = r
        r['policy'] = policy(r['여러_규칙이_맞을_때'])
        if not r['policy']:
            problems.append((here, f'여러 규칙이 맞을 때는 Unique(하나만 맞음) · Priority(제외 먼저) · Collect(맞는 것 모두) 가운데 하나입니다 — 「{r["여러_규칙이_맞을_때"]}」'))
        r['_inputs'] = [name for name in re.split(r'\s*[|,·/]\s*', r['입력_데이터'].strip()) if name]
        for name in r['_inputs']:
            if name not in INPUTS:
                problems.append((here, f'입력 데이터 「{name}」{josa(name, "을를")} 모릅니다 — 쓸 수 있는 입력: {", ".join(INPUTS)}'))
    sops = {r['SOP'] for _, r in tables['sop_table.csv']}
    ruled = {}
    for line, r in tables['rules.csv']:
        here = at('rules.csv', line)
        key = (r['결정'], r['규칙'].strip())
        if key in ruled:
            problems.append((here, f'「{r["결정"]}」 규칙 {r["규칙"].strip()}{josa(r["규칙"].strip(), "이가")} {ruled[key]}에도 있습니다 — 규칙마다 다른 번호를 씁니다'))
        ruled.setdefault(key, here)
        if r['결정'] not in decided:
            problems.append((here, f'결정 「{r["결정"]}」{josa(r["결정"], "이가")} decisions.csv에 없습니다'))
        tests, said, read_as = parse_condition(r['조건'])
        problems += [(here, text) for text in said]
        if read_as:
            notes.append((here, f'조건 「{r["조건"]}」{josa(r["조건"], "을를")} 이렇게 읽었습니다 — 「{read_as}」'))
        r['tests'] = tests
        named = [s for name, _, values in tests if name == '조치' for s in values]
        problems += [(here, f'조건의 조치 {s}{josa(s, "이가")} SOP에 없습니다') for s in named if s not in sops]
        if r['결정'] in decided:
            unlisted = sorted({name for name, _, _ in tests} - set(decided[r['결정']]['_inputs']))
            problems += [(here, f'규칙이 보는 입력 「{name}」{josa(name, "이가")} 결정 「{r["결정"]}」의 입력 데이터에 없습니다 — 입력 데이터에 더합니다')
                         for name in unlisted]
        if r['판정'] not in VERDICTS:
            problems.append((here, f'판정 칸에는 {" · ".join(VERDICTS)} 가운데 하나를 적습니다 — 지금 「{r["판정"]}」'))
        r['_won'] = won_of(r['감점액'])
        if r['판정'] == '감점' and not (r['_won'] or 0) > 0:
            problems.append((here, f'감점 규칙에는 감점액(원)을 0보다 큰 수로 적습니다 — 지금 「{r["감점액"]}」'))
        elif r['판정'] in ('허용', '제외') and r['_won'] != 0:
            problems.append((here, f'{r["판정"]} 규칙에는 감점액을 비워 둡니다 — 지금 「{r["감점액"]}」'))
    return tables, problems, notes


def sop_cards(rows):
    """SOP 줄 → {SOP: {항목: [줄 값 …]}} (수행 단계는 순서대로)."""
    cards = {}
    for _, r in rows:
        cards.setdefault(r['SOP'], {}).setdefault(r['항목'], []).append(r)
    for card in cards.values():
        if '수행_단계' in card:
            card['수행_단계'].sort(key=lambda r: int(r['순서']) if r['순서'].isdigit() else 999)
    return cards


def missing(card):
    """카드에 한 줄도 없는 항목 — 매뉴얼에 없으면 「매뉴얼에 없음」과 까닭을 적는 약속이라, 줄이 아예 없으면 빠뜨린 것인지 알 수 없다.
    없애는 원인은 근본 조치에만 묻는다."""
    root = '근본' in first(card, '완화_근본')
    return [s for s in SLOTS if s not in card and (s != '없애는_원인' or root)]


def first(card, slot):
    """카드에서 그 칸의 내용(여럿이면 · 로 이음, 없으면 빈 글)."""
    return ' · '.join(r['내용'] for r in card.get(slot, []))


def plant_components():
    """받은 설비 자료의 구성 요소 표 → {구성 요소 이름: [설비 코드 …]}."""
    rows, bad = unreadable(read(DATA / 'plant' / 'components.csv', ['설비코드', '계통', '구성요소', '교체부품']), short(DATA / 'plant' / 'components.csv'))
    if bad:
        raise Stop(f'{bad[0][0]} {bad[0][1]}')
    out = {}
    for _, r in rows:
        out.setdefault(r['구성요소'], set()).add(r['설비코드'])
    return {k: sorted(v) for k, v in out.items()}
