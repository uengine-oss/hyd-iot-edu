"""표 읽기와 알림 — 미리 만들어 둔 코드. 고치지 않는다.

app/features/ · data/의 CSV를 읽는다. 맨 윗줄 #은 그 파일에 무엇이 들어가는지 적은 줄이라 건너뛴다.
넣을 수 없는 줄은 버리지 않고 그 자리(파일:줄)와 까닭을 쉬운 말로 모아 알린다.
"""
from pathlib import Path
import csv
import io
import re

ROOT = Path(__file__).resolve().parents[2]
FEATURES = ROOT / 'app' / 'features'
DATA = ROOT / 'data'

# 조치 기준 표 넷의 칸 이름 — 빈 표의 머리 줄과 같다.
COLUMNS = {
    'expected_cases.csv': ['번호', '상황', '운전_모드', '조치', '팬100_연속_시간', '기대_판정', '근거_문장'],
    'sop_table.csv': ['SOP', '칸', '순서', '내용', '근거_문장'],
    'decisions.csv': ['결정', '물음', '입력_데이터', '여러_규칙이_맞을_때'],
    'rules.csv': ['결정', '규칙', '조건', '대상', '판정', '감점액', '근거_문장'],
}

# SOP 표의 칸 — 이 차례로 카드에 보인다. 순서 칸은 수행 단계에만 쓴다.
SLOTS = ['이름', '적용_대상', '구성_요소', '조치_종류', '완화_근본', '없애는_원인', '담당_역할', '작업_전제_조건',
         '안전_조건', '준비사항', '수행_단계', '금지_사항', '완료_확인_기준']
CHOICES = {'조치_종류': ('원격 조치', '정비 요청'), '완화_근본': ('완화', '근본')}

# 결정표가 볼 수 있는 입력과 그 값(글자 값은 고를 수 있는 값, 수 값은 단위)
INPUTS = {'운전_모드': ('원격 자동', '원격 수동', '현장 제어'), '조치_종류': CHOICES['조치_종류'],
          '팬100_연속_시간': 'h', '예상_유온': '℃'}
VERDICTS = ('허용', '제외', '감점')
POLICIES = {'priority': 'Priority', 'collect': 'Collect'}
SOP_ID = re.compile(r'SOP-[A-Z]+-\d+')
CONDITION = re.compile(r'^\s*(\S+)\s*(!=|<=|>=|=|<|>)\s*(.+?)\s*$')


class Stop(Exception):
    """표를 아예 읽을 수 없을 때 — 그 자리와 까닭을 들고 멈춘다."""


def short(path):
    path = Path(path)
    return path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else path.name


def read(path, columns):
    """CSV 하나 → [(줄 번호, {칸: 값})]. 파일이 없거나 칸 이름이 다르면 그 자리를 들고 멈춘다."""
    path = Path(path)
    if not path.exists():
        raise Stop(f'{short(path)} 파일이 없습니다')
    lines = path.read_text(encoding='utf-8-sig').splitlines()
    head = 0
    while head < len(lines) and (lines[head].startswith('#') or not lines[head].strip()):
        head += 1
    if head == len(lines):
        raise Stop(f'{short(path)}에 칸 이름 줄이 없습니다')
    names = [h.strip() for h in next(csv.reader([lines[head]]))]
    if names != columns:
        raise Stop(f'{short(path)}:{head + 1} 칸 이름이 「{", ".join(columns)}」이어야 하는데 「{", ".join(names)}」입니다')
    rows = []
    reader = csv.reader(io.StringIO('\n'.join(lines[head + 1:]) + '\n'))
    for values in reader:
        line = head + 1 + reader.line_num
        if not any(v.strip() for v in values):
            continue
        if len(values) > len(columns):      # 맨 끝 글 칸에 따옴표 없이 쉼표가 들어간 줄 — 그 칸의 글로 이어 읽는다
            values = values[:len(columns) - 1] + [','.join(values[len(columns) - 1:])]
        values = values + [''] * (len(columns) - len(values))
        rows.append((line, {c: v.strip() for c, v in zip(columns, values)}))
    return rows


def number(text):
    try:
        return float(str(text).replace(',', '').strip())
    except ValueError:
        return None


def split(text, mark='|'):
    return [x.strip() for x in str(text).split(mark) if x.strip()]


def parse_condition(text):
    """「입력 연산자 값; …」 → ([(입력, 연산자, 값)], [알릴 말]). 수 입력의 값은 수로 바꾼다. 조건은 모두 맞아야 그 규칙이 맞는다."""
    tests, problems = [], []
    for part in split(text, ';'):
        m = CONDITION.match(part)
        if not m:
            problems.append(f'조건 「{part}」을 「입력 연산자 값」 꼴로 읽지 못했습니다(연산자는 = != < <= > >=)')
            continue
        name, op, value = m.groups()
        kind = INPUTS.get(name)
        if kind is None:
            problems.append(f'조건의 입력 「{name}」을 모릅니다 — 쓸 수 있는 입력: {", ".join(INPUTS)}')
        elif isinstance(kind, tuple):
            if op not in ('=', '!='):
                problems.append(f'「{name}」은 글자 값이라 = 나 != 로만 견줍니다')
            elif value not in kind:
                problems.append(f'「{name}」의 값 「{value}」은 없는 값입니다 — 있는 값: {", ".join(kind)}')
            else:
                tests.append((name, op, value))
        elif number(value) is None:
            problems.append(f'「{name}」은 수로 견주는데 「{value}」은 수가 아닙니다')
        else:
            tests.append((name, op, number(value)))
    if not tests and not problems:
        problems.append('조건이 비어 있습니다')
    return tests, problems


def policy(text):
    return POLICIES.get(str(text).split('(')[0].strip().lower())


def load_criteria(folder):
    """조치 기준 표 넷을 읽고 뜻을 확인한다 → (표 묶음 {파일: [(줄, 줄 값)]}, 알림 [(자리, 까닭)])."""
    folder = Path(folder)
    tables = {name: read(folder / name, cols) for name, cols in COLUMNS.items()}
    at = lambda name, line: f'{short(folder / name)}:{line}'
    problems, seen = [], {}
    for line, r in tables['sop_table.csv']:
        here = at('sop_table.csv', line)
        if not SOP_ID.fullmatch(r['SOP']):
            problems.append((here, f'SOP 「{r["SOP"]}」이 매뉴얼의 SOP 번호 꼴(SOP-COOL-11 같은)이 아닙니다'))
        if r['칸'] not in SLOTS:
            problems.append((here, f'칸 「{r["칸"]}」을 모릅니다 — 칸 이름: {", ".join(SLOTS)}'))
            continue
        if r['칸'] in CHOICES and r['내용'] not in CHOICES[r['칸']]:
            problems.append((here, f'{r["칸"]}은 {" · ".join(CHOICES[r["칸"]])} 가운데 하나입니다 — 「{r["내용"]}」'))
        if r['칸'] == '수행_단계' and not r['순서'].isdigit():
            problems.append((here, '수행 단계에는 순서(1, 2, 3 …)가 있어야 합니다'))
        key = (r['SOP'], r['칸'], r['순서'] if r['칸'] == '수행_단계' else '')
        if key in seen:
            problems.append((here, f'{r["SOP"]}의 {r["칸"]}{" " + key[2] + "단계" if key[2] else ""}이 {seen[key]}에도 있습니다 — 한 줄로 합칩니다'))
        seen.setdefault(key, here)
        if not r['내용']:
            problems.append((here, '내용이 비어 있습니다'))
    decided = {}
    for line, r in tables['decisions.csv']:
        here = at('decisions.csv', line)
        decided[r['결정']] = r
        if not policy(r['여러_규칙이_맞을_때']):
            problems.append((here, f'여러 규칙이 맞을 때는 Priority(제외 먼저) 또는 Collect(맞는 것 모두)입니다 — 「{r["여러_규칙이_맞을_때"]}」'))
        for name in split(r['입력_데이터']):
            if name not in INPUTS:
                problems.append((here, f'입력 데이터 「{name}」을 모릅니다 — 쓸 수 있는 입력: {", ".join(INPUTS)}'))
    sops = {r['SOP'] for _, r in tables['sop_table.csv']}
    for line, r in tables['rules.csv']:
        here = at('rules.csv', line)
        if r['결정'] not in decided:
            problems.append((here, f'결정 「{r["결정"]}」이 decisions.csv에 없습니다'))
        problems += [(here, text) for text in parse_condition(r['조건'])[1]]
        problems += [(here, f'대상 「{s}」이 SOP 표에 없습니다') for s in split(r['대상']) if s not in sops]
        if r['판정'] not in VERDICTS:
            problems.append((here, f'판정은 {" · ".join(VERDICTS)} 가운데 하나입니다 — 「{r["판정"]}」'))
        if r['판정'] == '감점' and number(r['감점액']) is None:
            problems.append((here, '감점 규칙에는 감점액(원)이 수로 있어야 합니다'))
    return tables, problems


def sop_cards(rows):
    """SOP 표 줄 → {SOP: {칸: [줄 값 …]}} (수행 단계는 순서대로)."""
    cards = {}
    for _, r in rows:
        cards.setdefault(r['SOP'], {}).setdefault(r['칸'], []).append(r)
    for card in cards.values():
        if '수행_단계' in card:
            card['수행_단계'].sort(key=lambda r: int(r['순서']) if r['순서'].isdigit() else 999)
    return cards


def first(card, slot):
    """카드에서 그 칸의 내용(여럿이면 · 로 이음, 없으면 빈 글)."""
    return ' · '.join(r['내용'] for r in card.get(slot, []))


def plant_components():
    """받은 설비 자료의 구성 요소 표 → {구성 요소 이름: [설비 코드 …]}."""
    rows = read(DATA / 'plant' / 'components.csv', ['설비코드', '계통', '구성요소', '교체부품'])
    out = {}
    for _, r in rows:
        out.setdefault(r['구성요소'], set()).add(r['설비코드'])
    return {k: sorted(v) for k, v in out.items()}
