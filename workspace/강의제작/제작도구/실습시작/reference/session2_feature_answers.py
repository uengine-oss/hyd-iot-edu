"""2회차 기능 랩(설계 랩 06-2 · 그래프 랩 07)의 강사 참조 — 한 곳에만 둔다.

- 06-2 강사 완성본(shipped_06_2): 스키마 초안 기능(draft_schema.py) · 기준(criteria.md) · 질문 목록(questions.md) · 맞는 답(expected.csv)과,
  그 기능이 뽑은 스키마 표 넷. 07 ZIP이 이것을 「06-2에서 받은 것」으로 받아 시작한다(07은 06-2가 낸 바로 그 스키마로 시작 — 흐름 1절).
  녹화 전 판: 스키마 표는 강사가 손으로 쓴 맞는 판이다. 06-2 녹화 뒤에는 녹화에서 Codex가 지은 파일과 그 실행 결과(output/schema/)로 이 글을 바꾼다.
- 07 강사 답(answers_07): 매핑 표 · 질문 쿼리 — 강사 참조 시험만 쓴다. 학생 ZIP에는 넣지 않는다(코딩랩 K-4).
- 참값(truth): 원자료에서 따로 센 질문의 답 — 시험이 랩이 낸 답과 뜻으로 견준다.
실전반은 06-2 이어서(새 설비 HYD-08 · 다섯 번째 질문)까지 마친 판이다 — 07 랩의 extra/에 넓힌 판으로 든다(session2_graph_lab.extra_files).
"""
import csv
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import data_session2_design as DD      # noqa: E402

VALUES = {1: ('HYD-01', 'HYD-04'), 2: ('유온', '토출 압력'), 3: ('커플링 탄성체', '펌프 축 씰 키트(고온형 FKM)'), 4: ('2020-01-01', '2021-01-01'),
          5: DD.NEW_VALUES}
QUESTIONS = {**dict(enumerate(DD.MEMO_QUESTIONS, 1)),      # 1~3은 현장 메모 끝의 보전팀 질문 그대로(06-2 질문 목록이 처음부터 담는 글)
             4: '어느 날보다 먼저 설치한 설비에서 한계가 적혀 있는 센서와 그 한계(상한인지 하한인지까지)는 무엇인가.',
             5: DD.NEW_QUESTION}
# 질문마다 그래프한테 물을 말 — 1~3은 랩이 처음부터 담는 줄, 4 · 5는 06-2 강사가 더한 몫
ASK_LINES = {**DD.ASK_LINES, 4: ('2020년 1월 1일 전에 설치한 설비', '2021년 1월 1일 전에 설치한 설비'),
             5: ('공기로 식히는 1호기(HYD-01)', '물로 식히는 8호기(HYD-08)')}


def numbers(practical):
    return (1, 2, 3, 4, 5) if practical else (1, 2, 3, 4)


# ───────────── 06-2 강사 완성본 ─────────────
DRAFT_SCHEMA = '''"""스키마 초안을 내는 기능 — LLM에 보낼 부탁을 만든다(python run.py draft가 make_request를 부른다).

data 폴더의 표마다 칸 이름 · 줄 수 · 앞 다섯 줄만 모으고(표가 커져도 쓸 수 있게 원자료를 통째로 보내지 않는다),
questions.md의 질문과 criteria.md의 기준을 붙인다. 답의 꼴(JSON)은 미리 들어 있는 코드가 이 부탁 끝에 그대로 붙여 보낸다.
"""
import csv
from pathlib import Path

SAMPLE_ROWS = 5      # 표마다 보낼 앞 줄 수


def table_summary(path):
    """표 하나 — 이름, 줄 수, 칸 이름, 앞 몇 줄."""
    with path.open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f))
    header, body = rows[0], rows[1:]
    sample = '\\n'.join(','.join(row) for row in body[:SAMPLE_ROWS])
    return f'### {path.name} — {len(body)}줄\\n칸: {", ".join(header)}\\n앞 {min(SAMPLE_ROWS, len(body))}줄:\\n{",".join(header)}\\n{sample}'


def make_request(data_folder, features_folder):
    """LLM에 보낼 부탁 — [시스템 말, 사용자 말]."""
    tables = '\\n\\n'.join(table_summary(p) for p in sorted(Path(data_folder).glob('*.csv')))
    questions = (Path(features_folder) / 'questions.md').read_text(encoding='utf-8')
    criteria = (Path(features_folder) / 'criteria.md').read_text(encoding='utf-8')
    system = '너는 표로 된 원자료와 질문을 받아 온톨로지 스키마 초안을 짜는 도우미다. 답은 정한 꼴의 JSON 하나로만 한다.'
    user = (f'아래 질문에 답할 수 있는 지식 그래프의 스키마 초안을 짜 줘.\\n\\n## 질문\\n{questions}\\n\\n## 기준\\n{criteria}\\n\\n'
            f'## 원자료 — 표마다 줄 수, 칸 이름, 앞 몇 줄(전체가 아니다)\\n{tables}')
    return [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}]
'''

CRITERIA = '''# 스키마 초안을 낼 때 LLM에게 줄 기준 — 클래스 · 속성 · 관계 · 식별자를 무엇으로 가를지
- 질문에 나오는 대상은 클래스 후보로 둔다. 질문이 그 대상을 따로 가리켜 다른 대상과 이어 가면 클래스다.
- 그 대상에 붙는 값은 속성으로 둔다. 질문에 쓰이는 값만 넣는다.
- 두 표를 잇는 열은 관계로 본다. 관계는 시작 클래스와 종료 클래스로 방향을 정하고, 양쪽 끝에서 세어 몇 대 몇(1:1 · 1:N · N:1 · N:M)인지 적는다.
- 식별자는 인스턴스 하나만 가리키는 값으로 정한다. 같은 값이 여러 대상에 나오면 다른 값과 짝지어 하나만 가리키게 한다.
- 속성마다 자료형(글자 · 수 · 날짜)과 꼭 있어야 하는지(필수)를 적는다. 빈 칸이 있을 수 있는 값은 필수로 두지 않는다.
- 이름은 그래프 DB 관례대로 짓는다 — 클래스는 대문자로 시작하는 영어 낱말, 관계는 HAS_COMPONENT처럼 대문자와 밑줄, 속성은 소문자로 시작하는 영어.
'''

QUESTIONS_HEAD = DD.QUESTIONS_HEAD
EXPECTED_HEAD = DD.EXPECTED_HEAD      # 맞는 답 표 맨 위 안내 — 한 곳(data_session2_design)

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
MONITORED_BY,Component,Sensor,1:N,구성 요소는 붙어 있는 센서로 감시된다
HAS_MODEL,Asset,Model,N:1,설비는 모델 하나에 속한다
USES_PART,Component,Part,N:M,구성 요소 하나가 부품을 여러 개 쓸 수 있고 한 부품을 여러 구성 요소가 쓴다
''',
    'paths.csv': '''번호,출발,따라갈_관계,조건,볼_것
1,Asset.code,HAS_COMPONENT → MONITORED_BY,,Component.name | Sensor.tag
2,Sensor.measures,MONITORED_BY → HAS_COMPONENT → HAS_MODEL,,Asset.code | Model.name | Sensor.tag | Sensor.normal | Sensor.limit | Sensor.limitType
3,Part.name,USES_PART → HAS_COMPONENT,,Asset.code | Component.name
4,Asset.installed <,HAS_COMPONENT → MONITORED_BY,Sensor.limit 있음,Asset.code | Sensor.tag | Sensor.limit | Sensor.limitType
'''}
# 구성 요소의 계통 속성 이름 — 06-2 이어서 시험의 초안이 지은 이름(system)에 07 이어서도 맞춘다(사용자가_짚은곳 「남은 어긋남」, 2026-12-15 — 앞 판은 group)
SYSTEM = 'system'
PRACTICAL_SCHEMA = {'properties.csv': f'Component,{SYSTEM},글자,예,질문 5가 {DD.NEW_GROUP} 계통인 구성 요소만 본다\n',
                    'paths.csv': f'5,Asset.code,HAS_COMPONENT → MONITORED_BY,Component.{SYSTEM} = {DD.NEW_GROUP},Component.name | Sensor.tag | Sensor.measures\n'}


def schema(practical=False):
    """06-2 강사의 마지막 초안 — 스키마 표 넷 {파일 이름: 글}."""
    return {name: text + (PRACTICAL_SCHEMA.get(name, '') if practical else '') for name, text in SCHEMA.items()}


def questions_md(practical=False):
    return DD.questions_md([(QUESTIONS[n], ASK_LINES[n]) for n in numbers(practical)])


def tables(practical):
    """{표 이름: [{칸: 값}]} — 실전반은 나중에 받은 새 설비 줄을 표 뒤에 잇는다(06-2 덧붙임이 그 줄까지 맞는 답을 찾았다)."""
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
    on = [s for s in sen if (s['설비코드'], s['설치위치']) in group]
    out = {}
    for code in VALUES[1]:
        out[(1, code)] = [((s['설치위치'], s['태그']), f'sensors.csv 설비코드 {code} · 태그 {s["태그"]}') for s in on if s['설비코드'] == code]
    for what in VALUES[2]:
        out[(2, what)] = [((s['설비코드'], model[s['설비코드']], s['태그'], s['정상값'], s['한계'], s['한계구분']),
                           f'sensors.csv 설비코드 {s["설비코드"]} · 태그 {s["태그"]}, equipment.csv 설비코드 {s["설비코드"]}') for s in on if s['측정항목'] == what]
    for name in VALUES[3]:
        numbers_ = {p['품번'] for p in part if p['품명'] == name}
        out[(3, name)] = [((c['설비코드'], c['구성요소']), f'components.csv 설비코드 {c["설비코드"]} · 구성요소 {c["구성요소"]} · 교체부품 {c["교체부품"]}, spare_parts.csv 품번 {c["교체부품"]}')
                          for c in comp if c['교체부품'] in numbers_]
    for day in VALUES[4]:
        out[(4, day)] = [((s['설비코드'], s['태그'], s['한계'], s['한계구분']), f'equipment.csv 설비코드 {s["설비코드"]} 설치일 {installed[s["설비코드"]]}, sensors.csv 태그 {s["태그"]}')
                         for s in on if installed[s['설비코드']] < day and s['한계'] != '']
    if practical:
        for code in VALUES[5]:
            out[(5, code)] = [((s['설치위치'], s['태그'], s['측정항목']), f'components.csv 설비코드 {code} · 구성요소 {s["설치위치"]} · 계통 {DD.NEW_GROUP}, sensors.csv 태그 {s["태그"]}')
                              for s in on if s['설비코드'] == code and group[(code, s['설치위치'])] == DD.NEW_GROUP]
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
# 첫 줄 끝의 「이 # 줄들은 지우지 않고 …」는 답안지와 같은 까닭이다(data_session2_design.EXPECTED_HEAD) — 안내 일곱 줄 + 열 이름 한 줄 + 매핑 스무 줄이라 「맨 아래 글이 28번 줄」이라는 수업 말이 선다
MAPPING_HEAD = ('# 스키마의 클래스마다 식별자 한 줄 · 속성마다 한 줄 · 관계마다 한 줄을 적는다. 스키마에 없는 열은 적지 않는다. 이 # 줄들은 지우지 않고, 매핑은 맨 아래 열 이름 줄 밑에 이어 적는다\n'
                '# 대상 — 클래스.id(식별자) · 클래스.속성 · 관계 이름 가운데 하나\n'
                '# 원자료_표 — 한 줄이 인스턴스(관계면 연결) 하나가 되는 data/의 표\n'
                '# 원자료_열 — 값이 오는 열. 같은 열을 여러 줄에 써도 된다\n'
                '#   식별자: 스키마의 클래스 표에 적힌 대로 만들고, 열이 여럿이면 +로 잇는다\n'
                '#   관계: 시작 쪽 열 → 종료 쪽 열. 양쪽은 그 끝 클래스의 식별자와 같은 꼴로 적는다\n'
                '# 까닭 — 그렇게 정한 까닭')
MAPPING = '''대상,원자료_표,원자료_열,까닭
Asset.id,equipment.csv,설비코드,설비마다 하나라 설비코드로 가리킨다
Asset.code,equipment.csv,설비코드,
Asset.installed,equipment.csv,설치일,
Component.id,components.csv,설비코드 + 구성요소,같은 이름이 설비마다 있어 설비코드와 함께 가리킨다
Component.name,components.csv,구성요소,
Sensor.id,sensors.csv,설비코드 + 태그,태그가 설비마다 같아 설비코드와 함께 가리킨다
Sensor.tag,sensors.csv,태그,
Sensor.measures,sensors.csv,측정항목,
Sensor.normal,sensors.csv,정상값,
Sensor.limit,sensors.csv,한계,
Sensor.limitType,sensors.csv,한계구분,
Model.id,equipment.csv,모델,모델 이름이 모델 하나를 가리킨다
Model.name,equipment.csv,모델,
Part.id,spare_parts.csv,품번,품번이 부품 하나를 가리킨다
Part.partNo,spare_parts.csv,품번,
Part.name,spare_parts.csv,품명,
HAS_COMPONENT,components.csv,설비코드 → 설비코드 + 구성요소,구성 요소 표 한 줄이 설비와 구성 요소를 잇는다
MONITORED_BY,sensors.csv,설비코드 + 설치위치 → 설비코드 + 태그,센서 표의 설치위치가 구성 요소를 가리킨다
HAS_MODEL,equipment.csv,설비코드 → 모델,설비 표 한 줄이 설비와 모델을 잇는다
USES_PART,components.csv,설비코드 + 구성요소 → 교체부품,구성 요소 표의 교체부품이 품번이다
'''
PRACTICAL_MAPPING = f'Component.{SYSTEM},components.csv,계통,\n'
QUERIES_HEAD = ('// 질문마다 「// 질문 1」처럼 번호를 적은 줄을 두고, 그 아래에 쿼리를 하나씩 적는다\n'
                '// 물을 값은 $value로 받는다. python run.py ask가 답안지(expected.csv)의 물을 값을 넘긴다\n'
                '// 이름(레이블 · 관계)과 화살표 방향은 data/model/의 스키마에 적힌 대로 쓴다. 다르면 아무것도 안 나온다\n'
                '// 돌려받을 값은 답안지에 적힌 답과 같은 순서로 적는다\n'
                '// 날짜 속성은 날짜끼리 비교한다. 글자와 비교하면 아무것도 안 나온다\n'
                '// 설명은 //로 시작하는 줄에 적는다. #로 시작하는 줄은 Cypher가 읽지 못한다\n'
                '// 쿼리 끝에는 ;를 붙인다')
QUERIES = '''// 질문 1 — 설비에서 구성 요소를 거쳐 센서로
MATCH (a:Asset {code: $value})-[:HAS_COMPONENT]->(c:Component)-[:MONITORED_BY]->(s:Sensor)
RETURN c.name, s.tag;

// 질문 2 — 센서에서 붙은 구성 요소와 설비를 거슬러 모델로
MATCH (m:Model)<-[:HAS_MODEL]-(a:Asset)-[:HAS_COMPONENT]->(:Component)-[:MONITORED_BY]->(s:Sensor {measures: $value})
RETURN a.code, m.name, s.tag, s.normal, s.limit, s.limitType;

// 질문 3 — 부품에서 쓰는 구성 요소와 설비로
MATCH (p:Part {name: $value})<-[:USES_PART]-(c:Component)<-[:HAS_COMPONENT]-(a:Asset)
RETURN a.code, c.name;

// 질문 4 — 물을 값보다 먼저 설치한 설비에서 한계가 적힌 센서로
MATCH (a:Asset)-[:HAS_COMPONENT]->(:Component)-[:MONITORED_BY]->(s:Sensor)
WHERE a.installed < date($value) AND s.limit IS NOT NULL
RETURN a.code, s.tag, s.limit, s.limitType;
'''
PRACTICAL_QUERY = f'''
// 질문 5 — 설비에서 {DD.NEW_GROUP} 계통 구성 요소와 거기 붙은 센서로
MATCH (a:Asset {{code: $value}})-[:HAS_COMPONENT]->(c:Component {{{SYSTEM}: '{DD.NEW_GROUP}'}})-[:MONITORED_BY]->(s:Sensor)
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


def sensor_aka(practical=False):
    """{norm(태그): {norm(센서명) …}} — 학생의 AI가 맞는 답 표에 센서를 태그(TS1) 대신 이름(유온 센서)으로 적어도 같은 센서다.
    참값은 센서를 태그로 적으므로, 맞는 답 표를 뜻으로 견주는 시험(session2_guide_requests_trial.compare)이 이것으로 이름도 받는다 —
    v116 실전 시험에서 Codex가 질문 5를 센서 이름으로 적어, 같은 센서인데 「뜻이 같음」이 거짓으로 나왔다."""
    out = {}
    for s in tables(practical)['sensors.csv']:
        out.setdefault(norm(s['태그']), set()).add(norm(s['센서명']))
    return out
