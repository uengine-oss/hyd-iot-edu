"""통합반 · 실전반 2회차 설계 랩(ontology-lab) 강사 참조 시험 — 코딩랩 길 5 · K-14 ②③.

묻는 것 셋(감독 출발 문서 3절 「남는 시험」, 셋째는 12-08 감독 지시):
1. 실행기가 맞는 표로 맞는 답을 내나 — 서로 다른 맞는 표 세 벌(강사의 마지막 표 · 모델을 속성으로 둔 표 · 이름과 방향을 바꾼 표)을 학생 폴더에 적고
   학생 조건으로 build · ask를 돌린 뒤, 실행기가 꺼낸 답을 원자료에서 따로 센 참값과 뜻으로 견준다(칸 차례 · 띄어쓰기는 보지 않는다).
2. 넣을 때 알림을 바르게 내나 — 강사의 표에서 한 곳씩 바꾼 다섯 벌이 실행기의 알림 다섯 가지(식별자 겹침 · 꼭 있는 값 빔 · 이을 대상 없음 · 자료형 · 카디널리티)를
   하나씩 내고, 아무것도 넣지 않는가. 망가뜨린 표를 여럿 만들어 다 잡는지 보는 시험은 하지 않는다.
3. 한글이 ?로 바뀐 표를 알리나 — Windows PowerShell이 파이프로 넘긴 것처럼 한 파일의 한글을 ?로 바꾼 네 벌(기대 답 본문 · 속성 표 본문 · 질문 표 전부 ·
   클래스 표 머리 줄)이 「한글이 ?로 바뀌어 저장됐어요」를 첫 깨진 파일:줄과 함께 내고 멈추는가, 한글과 ?가 함께 든 질문 글에는 그 알림이 없는가.
실전반은 새 설비를 붙인 뒤(add) 넓힌 표로 같은 것을 본다.

python reference/session2_design_trials.py --out 작업/<작업 폴더>/검사/<새 이름>
"""
from pathlib import Path
import argparse
import csv
import io
import json
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import session2_design_lab as DL      # noqa: E402
import session2_schema as SCHEMA      # noqa: E402
from session2_project_trials import command      # noqa: E402

# ───────────── 맞는 표 세 벌 — 이름 · 짜임은 달라도 질문의 답은 같아야 한다 ─────────────
MODEL_AS_PROPERTY = {      # 설비 모델을 클래스가 아니라 설비의 속성으로 둔 판(06 초안의 다른 판)
    'classes.csv': '''클래스,의미,원자료_표,식별자,까닭
Asset,설비,equipment.csv,설비코드,
Component,구성 요소,components.csv,설비코드 + 구성요소,
Sensor,센서,sensors.csv,설비코드 + 태그,
Part,부품,spare_parts.csv,품번,
''',
    'properties.csv': '''클래스,속성,원자료_칸,자료형,필수,까닭
Asset,code,설비코드,글자,예,
Asset,model,모델,글자,예,
Asset,installed,설치일,날짜,예,
Component,name,구성요소,글자,예,
Sensor,tag,태그,글자,예,
Sensor,measures,재는것,글자,예,
Sensor,normal,정상값,수,예,
Sensor,limit,한계,수,아니오,
Sensor,limitType,한계구분,글자,아니오,
Part,partNo,품번,글자,예,
Part,name,품명,글자,예,
''',
    'relations.csv': '''관계,시작,종료,카디널리티,원자료_표,시작_식별자,종료_식별자,까닭
HAS_COMPONENT,Asset,Component,1:N,components.csv,설비코드,설비코드 + 구성요소,
HAS_SENSOR,Component,Sensor,1:N,sensors.csv,설비코드 + 붙은곳,설비코드 + 태그,
USES_PART,Component,Part,N:1,components.csv,설비코드 + 구성요소,교체부품,
''',
    'questions.csv': '''번호,질문,출발,물을_값,따라갈_관계,조건,볼_것,까닭
1,,Asset.code,HYD-01 | HYD-04,"HAS_COMPONENT, HAS_SENSOR",,Component.name | Sensor.tag,
2,,Sensor.measures,유온 | 토출 압력,HAS_SENSOR · HAS_COMPONENT,,Asset.code | Asset.model | Sensor.tag | Sensor.normal | Sensor.limit | Sensor.limitType,
3,,Part.name,커플링 탄성체 | 펌프 축 씰 키트(고온형 FKM),USES_PART · HAS_COMPONENT,,Asset.code | Component.name,
4,,Asset.installed 이전,2020-01-01 | 2021-01-01,HAS_COMPONENT · HAS_SENSOR,Sensor.limit IS NOT NULL,Asset.code | Sensor.tag | Sensor.limit | Sensor.limitType,
''',
    'practical': ('Component,group,계통,글자,예,\n',
                  '5,,Asset.code,{v0} | {v1},HAS_COMPONENT · HAS_SENSOR,Component.group = {g},Component.name | Sensor.tag | Sensor.measures,\n'),
}
RENAMED = {      # 이름을 모두 바꾸고 관계를 거꾸로 그은 판 — 칸 이름은 띄어쓰기로, 볼 것은 다른 차례로, 조건은 「비어 있지 않음」으로 적는다
    'classes.csv': '''클래스,의미,원자료 표,식별자,까닭
Equipment,설비,equipment.csv,설비코드,
Unit,구성 요소,components.csv,설비코드+구성요소,
Sensor,센서,sensors.csv,설비코드+태그,
Model,모델,equipment.csv,모델,
SparePart,부품,spare_parts.csv,품번,
''',
    'properties.csv': '''클래스,속성,원자료 칸,자료형,필수,까닭
Equipment,code,설비코드,글자,예,
Equipment,since,설치일,날짜,예,
Unit,label,구성요소,글자,예,
Sensor,tag,태그,글자,예,
Sensor,kind,재는것,글자,예,
Sensor,normal,정상값,숫자,예,
Sensor,limit,한계,숫자,아니오,
Sensor,direction,한계구분,문자,아니오,
Model,name,모델,글자,예,
SparePart,no,품번,글자,예,
SparePart,title,품명,글자,예,
''',
    'relations.csv': '''관계,시작,종료,카디널리티,원자료 표,시작 식별자,종료 식별자,까닭
PART_OF,Unit,Equipment,N:1,components.csv,설비코드+구성요소,설비코드,
MOUNTED_ON,Sensor,Unit,N:1,sensors.csv,설비코드+태그,설비코드+붙은곳,
OF_MODEL,Equipment,Model,N:1,equipment.csv,설비코드,모델,
NEEDS,Unit,SparePart,N:1,components.csv,설비코드+구성요소,품번,
''',
    'questions.csv': '''번호,질문,출발,물을 값,따라갈 관계,조건,볼 것,까닭
질문 1,,Equipment.code,HYD-01 | HYD-04,PART_OF → MOUNTED_ON,,Sensor.tag | Unit.label,
질문 2,,Sensor.kind,유온 | 토출 압력,MOUNTED_ON → PART_OF → OF_MODEL,,Sensor.tag | Equipment.code | Model.name | Sensor.direction | Sensor.limit | Sensor.normal,
질문 3,,SparePart.title,커플링 탄성체 | 펌프 축 씰 키트(고온형 FKM),NEEDS → PART_OF,,Unit.label | Equipment.code,
질문 4,,Equipment.since 보다 이른,2020-01-01 | 2021-01-01,PART_OF → MOUNTED_ON,Sensor.limit 비어 있지 않음,Sensor.direction | Sensor.limit | Sensor.tag | Equipment.code,
''',
    'practical': ('Unit,system,계통,글자,예,\n',
                  '질문 5,,Equipment.code,{v0} | {v1},PART_OF → MOUNTED_ON,Unit.system = {g},Unit.label | Sensor.tag | Sensor.kind,\n'),
}
NEEDS_FIX = 'NEEDS,Unit,SparePart,N:1,components.csv,설비코드+구성요소,품번,'      # 종료 칸은 components.csv의 「교체부품」 — 아래에서 바로잡는다
RENAMED['relations.csv'] = RENAMED['relations.csv'].replace(NEEDS_FIX, 'NEEDS,Unit,SparePart,N:1,components.csv,설비코드+구성요소,교체부품,')


def instructor():
    return {'classes.csv': SCHEMA.CLASSES, 'properties.csv': SCHEMA.PROPERTIES, 'relations.csv': SCHEMA.RELATIONS, 'questions.csv': SCHEMA.QUESTIONS,
            'practical': (SCHEMA.PRACTICAL, SCHEMA.QUESTION_5)}


VARIANTS = {'강사의 마지막 표': instructor(), '모델을 설비의 속성으로 둔 표': MODEL_AS_PROPERTY, '이름과 방향을 바꾼 표': RENAMED}

# ───────────── 넣을 때 알림 — 강사의 표에서 한 가지 실수만 넣는다: (알림 이름, [(바꿀 파일, 옛 글, 새 글)]) ─────────────
BREAKS = [
    ('식별자가 겹쳐요', [('classes.csv', 'Sensor,설비에서 값을 재는 장치,sensors.csv,설비코드 + 태그,', 'Sensor,설비에서 값을 재는 장치,sensors.csv,태그,'),
                         ('relations.csv', '설비코드 + 붙은곳,설비코드 + 태그,', '설비코드 + 붙은곳,태그,')]),      # 관계도 같은 꼴로 바꿔야 식별자 겹침만 남는다
    ('꼭 있어야 하는 값이 비었어요', [('properties.csv', 'Sensor,limit,한계,수,아니오,', 'Sensor,limit,한계,수,예,')]),
    ('이을 대상이 없어요', [('relations.csv', 'HAS_SENSOR,Component,Sensor,1:N,sensors.csv,설비코드 + 붙은곳,', 'HAS_SENSOR,Component,Sensor,1:N,sensors.csv,설비코드 + 센서명,')]),
    ('자료형과 다른 값이에요', [('properties.csv', 'Asset,installed,설치일,날짜,', 'Asset,installed,설치일,수,')]),
    ('카디널리티를 어겼어요', [('relations.csv', 'HAS_COMPONENT,Asset,Component,1:N,', 'HAS_COMPONENT,Asset,Component,1:1,')]),
]

# ───────────── 한글이 ?로 바뀐 표 — Windows PowerShell이 파이프(|)로 넘긴 글처럼 ASCII 밖의 글자를 모두 ?로 바꾼다 ─────────────
# (이름, 바꿀 파일, 바꿀 자리 — 본문 · 전부 · 머리, 돌릴 명령, 알림이 짚어야 할 첫 줄). 실행기는 어느 자리가 깨졌든 그 파일:줄을 짚고 멈춰야 한다.
PIPE = re.compile(r'[^\x00-\x7f]')
BROKEN_KOREAN = '한글이 ?로 바뀌어 저장됐어요'
BROKEN = [
    ('기대 답 본문', 'expected.csv', '본문', 'ask', 3),      # 06-2 · 06-2덧 녹화에서 실제로 깨진 꼴 — 머리 줄은 그대로이고 Codex가 붙인 줄만 깨짐
    ('속성 표 본문', 'properties.csv', '본문', 'build', 3),
    ('질문 표 전부', 'questions.csv', '전부', 'ask', 1),
    ('클래스 표 머리 줄', 'classes.csv', '머리', 'build', 2),
]
QUESTION_MARKS = ('1,어느 설비의 어느 구성 요소에 어떤 센서가 붙어 있는가,', '1,어느 설비의 어느 구성 요소에 어떤 센서가 붙어 있는가??,')      # 한글이 있는 칸의 ?는 깨진 것이 아니다 — ?를 둘 붙여 「한글이 있나」로 가르는지까지 본다


# ───────────── 참값 — 실행기를 거치지 않고 원자료 CSV에서 따로 센다 ─────────────
def rows(folder, name):
    """data/의 원자료 표 한 장(실전반은 add로 새 설비 줄을 붙인 뒤에 읽는다)."""
    return list(csv.DictReader(io.StringIO((folder / 'data' / name).read_text(encoding='utf-8'))))


def norm(value):
    """견줄 꼴 — 빈 값은 (빈 값), 수는 정수면 정수로, 글은 띄어쓰기를 빼고 소문자로."""
    if value == '':
        return '(빈 값)'
    try:
        number = float(value.replace(',', ''))
        return str(int(number)) if number.is_integer() else str(number)
    except ValueError:
        return re.sub(r'\s+', '', value).casefold()


def key(row):
    return tuple(sorted(norm(v) for v in row))


def truth(folder, practical):
    """{(질문 번호, 물을 값): 정렬한 답 줄들} — 길은 질문 그대로(설비 → 구성 요소 → 센서 등) 원자료의 칸으로 잇는다."""
    eq, comp, sen, part = (rows(folder, n) for n in ('equipment.csv', 'components.csv', 'sensors.csv', 'spare_parts.csv'))
    model = {e['설비코드']: e['모델'] for e in eq}
    installed = {e['설비코드']: e['설치일'] for e in eq}
    comps = {(c['설비코드'], c['구성요소']) for c in comp}
    on = [s for s in sen if (s['설비코드'], s['붙은곳']) in comps and s['설비코드'] in model]
    answers = {}
    for code in ('HYD-01', 'HYD-04'):
        answers[(1, code)] = [(s['붙은곳'], s['태그']) for s in on if s['설비코드'] == code]
    for what in ('유온', '토출 압력'):
        answers[(2, what)] = [(s['설비코드'], model[s['설비코드']], s['태그'], s['정상값'], s['한계'], s['한계구분']) for s in on if s['재는것'] == what]
    for name in ('커플링 탄성체', '펌프 축 씰 키트(고온형 FKM)'):
        numbers = {p['품번'] for p in part if p['품명'] == name}
        answers[(3, name)] = [(c['설비코드'], c['구성요소']) for c in comp if c['교체부품'] in numbers and c['설비코드'] in model]
    for day in ('2020-01-01', '2021-01-01'):
        answers[(4, day)] = [(s['설비코드'], s['태그'], s['한계'], s['한계구분']) for s in on if installed[s['설비코드']] < day and s['한계'] != '']
    if practical:
        group = {(c['설비코드'], c['구성요소']): c['계통'] for c in comp}
        for code in DL.DD.NEW_VALUES:
            answers[(5, code)] = [(s['붙은곳'], s['태그'], s['재는것']) for s in on if s['설비코드'] == code and group[(s['설비코드'], s['붙은곳'])] == DL.DD.NEW_GROUP]
    return {k: sorted(key(r) for r in v) for k, v in answers.items()}


# ───────────── 학생 폴더에 표를 적고 실행기를 돌린다 ─────────────
PROBE = '''import json
from app.utils import design as D
schema = D.read_schema(D.data_tables())
graph = D.build(schema)
out = {}
for q in D.read_questions(schema):
    if q.problems:
        out[str(q.number)] = {'problems': q.problems}
        continue
    out[str(q.number)] = {raw: D.answer(q, graph, value) for raw, value in q.values}
print(json.dumps(out, ensure_ascii=True))
'''


def write_tables(folder, tables, practical):
    """빈 표의 맨 위 # 줄은 두고 그 아래를 이 표로 바꾼다(Codex가 적는 것처럼)."""
    texts = {name: tables[name] for name in ('classes.csv', 'properties.csv', 'relations.csv', 'questions.csv')}
    if practical:
        widen, fifth = tables['practical']
        texts['properties.csv'] += widen
        texts['questions.csv'] += fifth.format(v0=DL.DD.NEW_VALUES[0], v1=DL.DD.NEW_VALUES[1], g=DL.DD.NEW_GROUP)
    for name, text in texts.items():
        path = folder / 'app/features' / name
        head = path.read_text(encoding='utf-8').splitlines()[0]
        path.write_text(head + '\n' + text, encoding='utf-8', newline='\n')


def write_expected(folder, answers):
    """기대 답 표 — 참값을 강사가 적는 꼴(구성 요소 | 태그)로. 근거는 적지 않는다(사람이 열어 보는 칸이라 시험과 상관없다)."""
    path = folder / 'app/features/expected.csv'
    head = path.read_text(encoding='utf-8').splitlines()[:2]
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator='\n')
    for (number, value), found in sorted(answers.items()):
        for row in found:
            writer.writerow([number, value, ' | '.join(row), ''])
    path.write_text('\n'.join(head) + '\n' + buf.getvalue(), encoding='utf-8', newline='\n')


def answers_of(folder):
    output = command(folder, '-c', PROBE)
    data = json.loads(output.strip().splitlines()[-1])
    out, problems = {}, {}
    for number, found in data.items():
        if 'problems' in found:
            problems[int(number)] = found['problems']
            continue
        for value, rows_ in found.items():
            out[(int(number), value)] = sorted(key(r) for r in rows_)
    return out, problems


def fresh(out, name, course):
    folder = out / name / 'ontology-lab'
    if folder.exists():
        raise SystemExit(f'{folder}: 이미 있습니다. 새 --out을 씁니다.')
    DL.build(folder, course)
    return folder


def check_variant(out, course, label, tables):
    practical = course == '실전반'
    folder = fresh(out, f'{course}-{label}', course)
    record = {'과정': course, '표': label, '폴더': str(folder)}
    if practical:
        record['add'] = command(folder, 'run.py', 'add', '--no-open').splitlines()[:6]
    expect = truth(folder, practical)
    write_tables(folder, tables, practical)
    record['build'] = command(folder, 'run.py', 'build', '--no-open').splitlines()[0]
    got, problems = answers_of(folder)
    if label == '강사의 마지막 표':
        write_expected(folder, {k: [r for r in v] for k, v in raw_truth(folder, practical).items()})
    record['ask'] = command(folder, 'run.py', 'ask', '--no-open').splitlines()[0]
    record['못 읽은 질문'] = problems
    record['질문마다'] = {f'{k[0]} · {k[1]}': {'참값 줄': len(v), '꺼낸 줄': len(got.get(k, [])), '뜻이 같음': got.get(k) == v} for k, v in sorted(expect.items())}
    record['통과'] = not problems and all(got.get(k) == v for k, v in expect.items())
    return record


def raw_truth(folder, practical):
    """기대 답에 적을 글 — 참값을 원자료 글자 그대로."""
    eq, comp, sen, part = (rows(folder, n) for n in ('equipment.csv', 'components.csv', 'sensors.csv', 'spare_parts.csv'))
    model = {e['설비코드']: e['모델'] for e in eq}
    comps = {(c['설비코드'], c['구성요소']) for c in comp}
    on = [s for s in sen if (s['설비코드'], s['붙은곳']) in comps]
    out = {(1, code): [(s['붙은곳'], s['태그']) for s in on if s['설비코드'] == code] for code in ('HYD-01', 'HYD-04')}
    out.update({(2, w): [(s['설비코드'], model[s['설비코드']], s['태그'], s['정상값'], s['한계'], s['한계구분']) for s in on if s['재는것'] == w] for w in ('유온', '토출 압력')})
    return out


def check_break(out, kind, edits):
    folder = fresh(out, f'알림-{kind}', '통합반')
    write_tables(folder, instructor(), False)
    for name, old, new in edits:
        path = folder / 'app/features' / name
        text = path.read_text(encoding='utf-8')
        if text.count(old) != 1:
            raise SystemExit(f'{path}: 바꿀 글 「{old}」을 하나로 찾지 못했습니다 — 강사의 표(session2_schema)가 바뀌었으면 BREAKS를 맞춥니다.')
        path.write_text(text.replace(old, new), encoding='utf-8', newline='\n')
    output = command(folder, 'run.py', 'build', '--no-open', ok=False)      # 0이 아닌 끝 코드여야 지나간다
    kinds = re.findall(r'^\[?(식별자가 겹쳐요|꼭 있어야 하는 값이 비었어요|이을 대상이 없어요|자료형과 다른 값이에요|카디널리티를 어겼어요)', output, re.M)
    saved = (folder / 'output/last_build.json').exists()
    return {'알림': kind, '바꾼 곳': [f'{n}: {o} → {w}' for n, o, w in edits], '나온 알림': sorted(set(kinds)), '넣은 것이 남음': saved,
            '첫 줄': output.splitlines()[0], '통과': kind in kinds and not saved, '폴더': str(folder)}


def broken_table(text, part):
    """파이프로 넘긴 것처럼 한글을 ?로 — part = 전부 · 본문(머리 줄 아래만) · 머리(머리 줄만). 머리 줄은 # 설명 줄 다음의 첫 줄이다."""
    lines = text.split('\n')
    head = next(i for i, line in enumerate(lines) if line.strip() and not line.startswith('#'))
    pick = {'전부': range(len(lines)), '본문': range(head + 1, len(lines)), '머리': [head]}[part]
    return '\n'.join(PIPE.sub('?', line) if i in pick else line for i, line in enumerate(lines))


def check_broken(out, label, name, part, action, first):
    """강사의 표(와 기대 답)를 적은 뒤 한 파일의 한글을 ?로 바꾸고 돌린다 — 그 알림이 첫 깨진 줄을 짚고 멈추며 아무것도 넣지 않아야 지나간다."""
    folder = fresh(out, f'한글 깨짐-{label}', '통합반')
    write_tables(folder, instructor(), False)
    write_expected(folder, raw_truth(folder, False))
    path = folder / 'app/features' / name
    path.write_text(broken_table(path.read_text(encoding='utf-8'), part), encoding='utf-8', newline='\n')
    output = command(folder, 'run.py', action, '--no-open', ok=False)
    place = f'app/features/{name}:{first} — '
    said = bool(re.search(rf'^\[?{re.escape(BROKEN_KOREAN)}', output, re.M))
    saved = (folder / 'output/last_build.json').exists()
    return {'표': label, '명령': action, '알림이 나옴': said, '짚은 첫 줄': place if place in output else None, '넣은 것이 남음': saved,
            '통과': said and place in output and not saved, '폴더': str(folder)}


def check_question_marks(out):
    """질문 글에 한글과 ?가 함께 있으면 깨진 것이 아니다 — build · ask가 멈추지 않고 깨짐 알림도 없어야 지나간다."""
    folder = fresh(out, '한글 깨짐-한글 뒤 물음표', '통합반')
    tables = instructor()
    old, new = QUESTION_MARKS
    if tables['questions.csv'].count(old) != 1:
        raise SystemExit(f'강사의 질문 표에서 「{old}」을 하나로 찾지 못했습니다 — session2_schema가 바뀌었으면 QUESTION_MARKS를 맞춥니다.')
    write_tables(folder, {**tables, 'questions.csv': tables['questions.csv'].replace(old, new)}, False)
    write_expected(folder, raw_truth(folder, False))
    output = command(folder, 'run.py', 'build', '--no-open') + command(folder, 'run.py', 'ask', '--no-open')
    return {'표': '한글 뒤 물음표', '깨짐 알림': BROKEN_KOREAN in output, '통과': BROKEN_KOREAN not in output, '폴더': str(folder)}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--out', type=Path, required=True, help='작업/<작업 폴더>/검사/<새 이름>')
    out = parser.parse_args().out.resolve()
    if out.exists():
        raise SystemExit(f'{out}: 이미 있습니다.')
    report = {'맞는 표': [check_variant(out, course, label, tables) for course in ('통합반', '실전반') for label, tables in VARIANTS.items()],
              '넣을 때 알림': [check_break(out, *b) for b in BREAKS],
              '한글이 ?로 바뀐 표': [check_broken(out, *b) for b in BROKEN] + [check_question_marks(out)]}
    (out / 'result.json').write_text(json.dumps(report, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    for r in report['맞는 표']:
        print(f"{'통과' if r['통과'] else '불일치'} — {r['과정']} · {r['표']}: " + ', '.join(f"{k} {v['꺼낸 줄']}/{v['참값 줄']}" for k, v in r['질문마다'].items())
              + (f" · 못 읽은 질문 {r['못 읽은 질문']}" if r['못 읽은 질문'] else ''))
    for r in report['넣을 때 알림']:
        print(f"{'통과' if r['통과'] else '불일치'} — 알림 「{r['알림']}」: 멈춤 · 나온 알림 {r['나온 알림']} · 넣은 것이 남음 {r['넣은 것이 남음']}")
    for r in report['한글이 ?로 바뀐 표']:
        detail = (f"깨짐 알림 {r['깨짐 알림']}" if '깨짐 알림' in r else
                  f"{r['명령']} 멈춤 · 알림 {r['알림이 나옴']} · 짚은 첫 줄 {r['짚은 첫 줄']} · 넣은 것이 남음 {r['넣은 것이 남음']}")
        print(f"{'통과' if r['통과'] else '불일치'} — 한글 깨짐 「{r['표']}」: {detail}")
    print(out / 'result.json')
    if not all(r['통과'] for part in report.values() for r in part):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
