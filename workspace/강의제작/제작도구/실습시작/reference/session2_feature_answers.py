"""2회차 기능 랩(설계 랩 06-2 · 그래프 랩 07)의 강사 참조 — 한 곳에만 둔다.

- 06-2 강사 완성본(shipped_06_2): 스키마 초안 기능(draft_schema.py) · 기준(criteria.md) · 질문 목록(questions.md) · 기대 답(expected.csv)과,
  그 기능이 뽑은 스키마 표 넷. 07 ZIP이 이것을 「06-2에서 받은 것」으로 받아 시작한다(07은 06-2가 낸 바로 그 스키마로 시작 — 흐름 1절).
  녹화 전 판: 스키마 표는 강사가 손으로 쓴 맞는 판이다. 06-2 녹화 뒤에는 녹화에서 Codex가 지은 파일과 그 실행 결과(output/schema/)로 이 글을 바꾼다.
- 07 강사 답(answers_07): 매핑 표 · 질문 쿼리 — 강사 참조 시험만 쓴다. 학생 ZIP에는 넣지 않는다(코딩랩 K-4).
- 참값(truth): 원자료에서 따로 센 질문의 답 — 시험이 랩이 낸 답과 뜻으로 견준다.
실전반은 06-2 덧붙임(새 설비 HYD-08 · 다섯째 질문)까지 마친 판이다.
"""
import csv
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import data_session2_design as DD      # noqa: E402

VALUES = {1: ('HYD-01', 'HYD-04'), 2: ('유온', '토출 압력'), 3: ('커플링 탄성체', '펌프 축 씰 키트(고온형 FKM)'), 4: ('2020-01-01', '2021-01-01'),
          5: DD.NEW_VALUES}
QUESTIONS = {1: '어느 설비의 어느 구성 요소에 어떤 센서가 붙어 있는가.',
             2: '같은 것을 재는 센서를 설비끼리 모아, 설비 모델과 함께 정상값과 한계(상한인지 하한인지까지)를 견줄 수 있는가.',
             3: '어느 부품을 어느 설비의 어느 구성 요소가 함께 쓰는가. 품번만이 아니라 품명으로도 알고 싶다.',
             4: '어느 날보다 먼저 설치한 설비에서 한계가 적혀 있는 센서와 그 한계(상한인지 하한인지까지)는 무엇인가.',
             5: DD.NEW_QUESTION}


def numbers(practical):
    return (1, 2, 3, 4, 5) if practical else (1, 2, 3, 4)


# ───────────── 06-2 강사 완성본 ─────────────
DRAFT_SCHEMA = '''"""스키마 초안을 내는 기능 — 수업 모델에 보낼 부탁을 만든다(python run.py draft가 make_request를 부른다).

data 폴더의 표마다 칸 이름 · 줄 수 · 앞 다섯 줄만 모으고(표가 커져도 쓸 수 있게 원자료를 통째로 보내지 않는다),
questions.md의 질문과 criteria.md의 기준을 붙여, run.py 맨 위 설명에 적힌 스키마 표 꼴(JSON)로 답해 달라고 부탁한다.
"""
import csv
from pathlib import Path

SAMPLE_ROWS = 5      # 표마다 보낼 앞 줄 수

ANSWER_FORM = """{
  "클래스": [{"이름": "클래스 이름", "의미": "어떤 대상이 들어가는지 한 문장", "식별자": "인스턴스 하나만 가리키는 값(속성 하나나 여럿의 짝)", "까닭": "그렇게 정한 까닭"}],
  "속성": [{"클래스": "클래스 이름", "이름": "속성 이름", "자료형": "글자 · 수 · 날짜 가운데 하나", "필수": "예 또는 아니오", "까닭": "그렇게 정한 까닭"}],
  "관계": [{"이름": "관계 이름", "시작": "시작 클래스", "종료": "종료 클래스", "카디널리티": "1:1 · 1:N · N:1 · N:M 가운데 하나", "까닭": "그렇게 정한 까닭"}],
  "질문": [{"번호": 1, "출발": "물을 값과 견줄 클래스.속성(앞뒤를 견주면 뒤에 < 나 >)", "따라갈_관계": ["출발에서 답까지 따라갈 관계 이름"],
           "조건": ["더 거는 조건 — 클래스.속성 있음 · 클래스.속성 = 값"], "볼_것": ["답으로 볼 클래스.속성"]}]
}"""


def table_summary(path):
    """표 하나 — 이름, 줄 수, 칸 이름, 앞 몇 줄."""
    with path.open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f))
    header, body = rows[0], rows[1:]
    sample = '\\n'.join(','.join(row) for row in body[:SAMPLE_ROWS])
    return f'### {path.name} — {len(body)}줄\\n칸: {", ".join(header)}\\n앞 {min(SAMPLE_ROWS, len(body))}줄:\\n{",".join(header)}\\n{sample}'


def make_request(data_folder, features_folder):
    """수업 모델에 보낼 부탁 — [시스템 말, 사용자 말]."""
    tables = '\\n\\n'.join(table_summary(p) for p in sorted(Path(data_folder).glob('*.csv')))
    questions = (Path(features_folder) / 'questions.md').read_text(encoding='utf-8')
    criteria = (Path(features_folder) / 'criteria.md').read_text(encoding='utf-8')
    system = '너는 표로 된 원자료와 질문을 받아 온톨로지 스키마 초안을 짜는 도우미다. 답은 정한 꼴의 JSON 하나로만 한다.'
    user = (f'아래 질문에 답할 수 있는 지식 그래프의 스키마 초안을 짜 줘.\\n\\n## 질문\\n{questions}\\n\\n## 기준\\n{criteria}\\n\\n'
            f'## 원자료 — 표마다 줄 수, 칸 이름, 앞 몇 줄(전체가 아니다)\\n{tables}\\n\\n'
            f'## 답의 꼴\\n아래 꼴의 JSON 하나로만 답해 줘. "질문"에는 질문마다 하나씩, 스키마에서 그 질문의 답을 찾아갈 길을 적어 줘.\\n{ANSWER_FORM}')
    return [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}]
'''

CRITERIA = '''# 스키마 초안을 낼 때 수업 모델에게 줄 기준 — 클래스 · 속성 · 관계 · 식별자를 무엇으로 가를지
- 질문에 나오는 대상은 클래스 후보로 둔다. 질문이 그 대상을 따로 가리켜 다른 대상과 이어 가면 클래스다.
- 그 대상에 붙는 값은 속성으로 둔다. 질문에 쓰이는 값만 넣는다.
- 두 표를 잇는 열은 관계로 본다. 관계는 시작 클래스와 종료 클래스로 방향을 정하고, 양쪽 끝에서 세어 몇 대 몇(1:1 · 1:N · N:1 · N:M)인지 적는다.
- 식별자는 인스턴스 하나만 가리키는 값으로 정한다. 같은 값이 여러 대상에 나오면 다른 값과 짝지어 하나만 가리키게 한다.
- 속성마다 자료형(글자 · 수 · 날짜)과 꼭 있어야 하는지(필수)를 적는다. 빈 칸이 있을 수 있는 값은 필수로 두지 않는다.
- 이름은 그래프 DB 관례대로 짓는다 — 클래스는 대문자로 시작하는 영어 낱말, 관계는 HAS_COMPONENT처럼 대문자와 밑줄, 속성은 소문자로 시작하는 영어.
'''

QUESTIONS_HEAD = '# 질문마다 한 줄 — 「1. 질문 글」처럼 번호를 붙여 적는다'
EXPECTED_HEAD = ('# 기대 답 하나마다 한 줄 — 번호: 질문 번호 · 물을_값: 그 질문의 물을 값 하나 · 답: 답 하나의 값들(원자료 글자 그대로, 여럿이면 |로 이음) · '
                 '근거: 그 답을 찾은 파일과 그 줄을 찾을 수 있는 값')

SCHEMA = {
    'classes.csv': '''클래스,의미,식별자,까닭
Asset,한 대씩 관리하는 설비,설비 코드,설비마다 코드가 하나다
Component,설비를 이루는 구성 요소 하나하나,설비 코드 + 구성 요소 이름,같은 이름의 구성 요소가 설비마다 있어 설비와 함께 가리킨다
Sensor,설비에서 값을 재는 센서,설비 코드 + 태그,같은 태그가 설비마다 있어 설비와 함께 가리킨다
Model,설비의 모델,모델 이름,질문 2가 설비 모델과 함께 견준다
Part,구성 요소에 갈아 끼우는 부품,품번,질문 3이 부품에서 출발한다
''',
    'properties.csv': '''클래스,속성,자료형,필수,까닭
Asset,code,글자,예,질문 1의 출발
Asset,installed,날짜,예,질문 4가 설치일의 앞뒤를 견주고 비면 그 설비가 답에서 빠진다
Component,name,글자,예,질문 1 · 3의 답
Sensor,tag,글자,예,질문 1 · 2의 답
Sensor,measures,글자,예,질문 2의 출발
Sensor,normal,수,예,질문 2가 정상값을 견준다
Sensor,limit,수,아니오,한계를 정하지 않은 센서도 있다
Sensor,limitType,글자,아니오,한계가 상한인지 하한인지 — 한계가 있는 센서에만 적혀 있다
Model,name,글자,예,질문 2의 답
Part,partNo,글자,예,부품을 가리키는 번호
Part,name,글자,예,질문 3이 품명으로 묻는다
''',
    'relations.csv': '''관계,시작,종료,카디널리티,까닭
HAS_COMPONENT,Asset,Component,1:N,설비가 구성 요소를 가진다
HAS_SENSOR,Component,Sensor,1:N,센서는 구성 요소에 붙는다
HAS_MODEL,Asset,Model,N:1,설비는 모델 하나에 속한다
USES_PART,Component,Part,N:1,구성 요소는 갈아 끼울 부품 하나를 쓴다
''',
    'paths.csv': '''번호,출발,따라갈_관계,조건,볼_것
1,Asset.code,HAS_COMPONENT → HAS_SENSOR,,Component.name | Sensor.tag
2,Sensor.measures,HAS_SENSOR → HAS_COMPONENT → HAS_MODEL,,Asset.code | Model.name | Sensor.tag | Sensor.normal | Sensor.limit | Sensor.limitType
3,Part.name,USES_PART → HAS_COMPONENT,,Asset.code | Component.name
4,Asset.installed <,HAS_COMPONENT → HAS_SENSOR,Sensor.limit 있음,Asset.code | Sensor.tag | Sensor.limit | Sensor.limitType
'''}
PRACTICAL_SCHEMA = {'properties.csv': f'Component,group,글자,예,질문 5가 {DD.NEW_GROUP} 계통인 구성 요소만 본다\n',
                    'paths.csv': f'5,Asset.code,HAS_COMPONENT → HAS_SENSOR,Component.group = {DD.NEW_GROUP},Component.name | Sensor.tag | Sensor.measures\n'}


def schema(practical=False):
    """06-2 강사의 마지막 초안 — 스키마 표 넷 {파일 이름: 글}."""
    return {name: text + (PRACTICAL_SCHEMA.get(name, '') if practical else '') for name, text in SCHEMA.items()}


def questions_md(practical=False):
    return QUESTIONS_HEAD + '\n' + ''.join(f'{n}. {QUESTIONS[n]}\n' for n in numbers(practical))


def tables(practical):
    """{표 이름: [{칸: 값}]} — 실전반은 나중에 받은 새 설비 줄을 표 뒤에 잇는다(06-2 덧붙임이 그 줄까지 기대 답을 찾았다)."""
    out = {name: list(csv.DictReader(io.StringIO(text))) for name, text in DD.texts().items() if name.endswith('.csv')}
    if practical:
        for name, text in DD.new_unit_texts().items():
            if name.endswith('.csv'):
                out[name] += list(csv.DictReader(io.StringIO(text)))
    return out


def raw_answers(practical=False):
    """{(질문 번호, 물을 값): [(답 값들, 근거)]} — 원자료 글자 그대로. 길은 질문 그대로 원자료의 칸으로 잇는다."""
    t = tables(practical)
    eq, comp, sen, part = t['equipment.csv'], t['components.csv'], t['sensors.csv'], t['spare_parts.csv']
    model = {e['설비코드']: e['모델'] for e in eq}
    installed = {e['설비코드']: e['설치일'] for e in eq}
    group = {(c['설비코드'], c['구성요소']): c['계통'] for c in comp}
    on = [s for s in sen if (s['설비코드'], s['붙은곳']) in group]
    out = {}
    for code in VALUES[1]:
        out[(1, code)] = [((s['붙은곳'], s['태그']), f'sensors.csv 설비코드 {code} · 태그 {s["태그"]}') for s in on if s['설비코드'] == code]
    for what in VALUES[2]:
        out[(2, what)] = [((s['설비코드'], model[s['설비코드']], s['태그'], s['정상값'], s['한계'], s['한계구분']),
                           f'sensors.csv 설비코드 {s["설비코드"]} · 태그 {s["태그"]}, equipment.csv 설비코드 {s["설비코드"]}') for s in on if s['재는것'] == what]
    for name in VALUES[3]:
        numbers_ = {p['품번'] for p in part if p['품명'] == name}
        out[(3, name)] = [((c['설비코드'], c['구성요소']), f'components.csv 설비코드 {c["설비코드"]} · 구성요소 {c["구성요소"]} · 교체부품 {c["교체부품"]}, spare_parts.csv 품번 {c["교체부품"]}')
                          for c in comp if c['교체부품'] in numbers_]
    for day in VALUES[4]:
        out[(4, day)] = [((s['설비코드'], s['태그'], s['한계'], s['한계구분']), f'equipment.csv 설비코드 {s["설비코드"]} 설치일 {installed[s["설비코드"]]}, sensors.csv 태그 {s["태그"]}')
                         for s in on if installed[s['설비코드']] < day and s['한계'] != '']
    if practical:
        for code in VALUES[5]:
            out[(5, code)] = [((s['붙은곳'], s['태그'], s['재는것']), f'components.csv 설비코드 {code} · 구성요소 {s["붙은곳"]} · 계통 {DD.NEW_GROUP}, sensors.csv 태그 {s["태그"]}')
                              for s in on if s['설비코드'] == code and group[(code, s['붙은곳'])] == DD.NEW_GROUP]
    return out


def expected_csv(practical=False):
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator='\n')
    writer.writerow(['번호', '물을_값', '답', '근거'])
    for (number, value), found in sorted(raw_answers(practical).items(), key=lambda x: (x[0][0], VALUES[x[0][0]].index(x[0][1]))):
        for values, where in found:
            writer.writerow([number, value, ' | '.join(values), where])
    return EXPECTED_HEAD + '\n' + buf.getvalue()


def shipped_06_2(practical=False):
    """07 ZIP이 「06-2에서 받은 것」으로 받는 파일 {랩 폴더 안 경로: 글}."""
    out = {'app/features/draft_schema.py': DRAFT_SCHEMA, 'app/features/criteria.md': CRITERIA,
           'app/features/questions.md': questions_md(practical), 'app/features/expected.csv': expected_csv(practical)}
    out.update({f'data/model/{name}': text for name, text in schema(practical).items()})
    return out


# ───────────── 07 강사 답 — 시험만 쓴다(학생 ZIP에 넣지 않는다) ─────────────
MAPPING_HEAD = ('# 스키마의 클래스마다 식별자 한 줄 · 속성마다 한 줄 · 관계마다 한 줄(스키마에 없는 열은 적지 않는다) — 대상: 클래스.id(식별자) · 클래스.속성 · 관계 이름 / '
                '원자료_표: 한 줄이 인스턴스(관계면 연결) 하나가 되는 data/의 표 / '
                '원자료_열: 값이 오는 열(식별자는 여럿이면 +로 잇고, 관계는 시작 쪽 열 → 종료 쪽 열, 같은 열을 여러 줄에 써도 된다) / 까닭: 그렇게 정한 까닭')
MAPPING = '''대상,원자료_표,원자료_열,까닭
Asset.id,equipment.csv,설비코드,설비마다 하나라 설비코드로 가리킨다
Asset.code,equipment.csv,설비코드,
Asset.installed,equipment.csv,설치일,
Component.id,components.csv,설비코드 + 구성요소,같은 이름이 설비마다 있어 설비코드와 함께 가리킨다
Component.name,components.csv,구성요소,
Sensor.id,sensors.csv,설비코드 + 태그,태그가 설비마다 같아 설비코드와 함께 가리킨다
Sensor.tag,sensors.csv,태그,
Sensor.measures,sensors.csv,재는것,
Sensor.normal,sensors.csv,정상값,
Sensor.limit,sensors.csv,한계,
Sensor.limitType,sensors.csv,한계구분,
Model.id,equipment.csv,모델,모델 이름이 모델 하나를 가리킨다
Model.name,equipment.csv,모델,
Part.id,spare_parts.csv,품번,품번이 부품 하나를 가리킨다
Part.partNo,spare_parts.csv,품번,
Part.name,spare_parts.csv,품명,
HAS_COMPONENT,components.csv,설비코드 → 설비코드 + 구성요소,구성 요소 표 한 줄이 설비와 구성 요소를 잇는다
HAS_SENSOR,sensors.csv,설비코드 + 붙은곳 → 설비코드 + 태그,센서 표의 붙은곳이 구성 요소를 가리킨다
HAS_MODEL,equipment.csv,설비코드 → 모델,설비 표 한 줄이 설비와 모델을 잇는다
USES_PART,components.csv,설비코드 + 구성요소 → 교체부품,구성 요소 표의 교체부품이 품번이다
'''
PRACTICAL_MAPPING = 'Component.group,components.csv,계통,\n'
QUERIES_HEAD = '// 질문마다 「// 질문 1」 같은 줄 아래 쿼리 하나를 적는다 — 물을 값은 $value로 받는다(python run.py ask가 expected.csv의 물을 값을 넘긴다) · 쿼리 끝은 ;'
QUERIES = '''// 질문 1 — 설비에서 구성 요소를 거쳐 센서로
MATCH (a:Asset {code: $value})-[:HAS_COMPONENT]->(c:Component)-[:HAS_SENSOR]->(s:Sensor)
RETURN c.name, s.tag;

// 질문 2 — 센서에서 붙은 구성 요소와 설비를 거슬러 모델로
MATCH (m:Model)<-[:HAS_MODEL]-(a:Asset)-[:HAS_COMPONENT]->(:Component)-[:HAS_SENSOR]->(s:Sensor {measures: $value})
RETURN a.code, m.name, s.tag, s.normal, s.limit, s.limitType;

// 질문 3 — 부품에서 쓰는 구성 요소와 설비로
MATCH (p:Part {name: $value})<-[:USES_PART]-(c:Component)<-[:HAS_COMPONENT]-(a:Asset)
RETURN a.code, c.name;

// 질문 4 — 물을 값보다 먼저 설치한 설비에서 한계가 적힌 센서로
MATCH (a:Asset)-[:HAS_COMPONENT]->(:Component)-[:HAS_SENSOR]->(s:Sensor)
WHERE a.installed < date($value) AND s.limit IS NOT NULL
RETURN a.code, s.tag, s.limit, s.limitType;
'''
PRACTICAL_QUERY = f'''
// 질문 5 — 설비에서 {DD.NEW_GROUP} 계통 구성 요소와 거기 붙은 센서로
MATCH (a:Asset {{code: $value}})-[:HAS_COMPONENT]->(c:Component {{group: '{DD.NEW_GROUP}'}})-[:HAS_SENSOR]->(s:Sensor)
RETURN c.name, s.tag, s.measures;
'''


def answers_07(practical=False):
    """07 강사 답 {app/features/ 안 파일 이름: 글}."""
    return {'mapping.csv': MAPPING_HEAD + '\n' + MAPPING + (PRACTICAL_MAPPING if practical else ''),
            'questions.cypher': QUERIES_HEAD + '\n\n' + QUERIES + (PRACTICAL_QUERY if practical else '')}


def norm(value):
    """견줄 꼴 — 빈 값은 (빈 값), 수는 정수면 정수로, 글은 띄어쓰기를 빼고 소문자로."""
    value = str(value).strip()
    if value in ('', '(빈 값)', 'None', 'null'):
        return '(빈 값)'
    try:
        number = float(value.replace(',', ''))
        return str(int(number)) if number.is_integer() else str(number)
    except ValueError:
        return ''.join(value.split()).casefold()


def truth(practical=False):
    """{(질문 번호, 물을 값): 정렬한 답 줄들(값마다 norm)} — 시험이 랩이 낸 답과 뜻으로 견준다."""
    return {k: sorted(tuple(sorted(norm(v) for v in values)) for values, _ in found) for k, found in raw_answers(practical).items()}
