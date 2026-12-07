"""2회차 설계 랩(06-2)에서 강사가 마지막에 고른 스키마 표 — 한 곳에만 둔다.

- 07 그래프 랩은 이 표 셋(classes · properties · relations)을 받은 모델(data/model/)로 그대로 받는다(session2_graph_lab).
- 06-2 가이드의 강사 부탁 글(session2_design_lab)은 이 표의 이름을 모두 말로 짚는다 — 빠진 이름이 있으면 생성기가 멈춘다(names_in).
- 강사 참조 시험(reference/session2_design_trials.py)은 이 표와 질문 표로 실행기를 돌려 원자료의 답과 견준다.
- 3회차부터의 랩이 2회차 설계를 출발점으로 받을 때도 이 표를 쓴다.

표의 차례는 06-2에서 강사가 적어 간 차례다: 질문 1의 표(04) → 질문 2 · 3에 보탠 줄(07) → 넷째 질문으로 넓힌 설치일(08).
한계에는 한계구분(limitType — 상한 · 하한)이 늘 같이 간다: 방향 없는 한계는 「정상 182 · 한계 130」처럼 읽혀 보전팀에게 쓸모가 없다(감독 멈춤 ② 판정, 2026-12-08).
실전반은 06-2 끝 단계에서 구성 요소에 계통(group)을 더 넓힌다(PRACTICAL). 이름은 Neo4j 관례(레이블 PascalCase · 관계 UPPER_SNAKE · 속성 camelCase)를 따른다.
06-2 녹화 뒤에는 강사가 녹화에서 마지막으로 적은 표와 이 표를 견줘, 다르면 이 표를 녹화 쪽으로 고친다(07 · 3회차가 같은 판을 받게).
"""
import data_session2_design as DD

CLASSES = '''클래스,의미,원자료_표,식별자,까닭
Asset,설비 대장에 올려 한 대씩 관리하는 기계,equipment.csv,설비코드,설비마다 하나라 설비코드로 가리킨다
Component,설비를 이루는 기계 하나하나,components.csv,설비코드 + 구성요소,같은 이름이 설비마다 있어 설비코드와 함께 가리킨다
Sensor,설비에서 값을 재는 장치,sensors.csv,설비코드 + 태그,태그가 설비마다 같아 설비코드와 함께 가리킨다
Model,설비의 모델,equipment.csv,모델,질문 2가 모델별로 정상값을 견주니 따로 가리켜 이어 간다
Part,구성 요소에서 닳으면 갈아 끼우는 부품,spare_parts.csv,품번,질문 3이 부품에서 출발해 쓰는 곳을 찾아간다
'''
PROPERTIES = '''클래스,속성,원자료_칸,자료형,필수,까닭
Asset,code,설비코드,글자,예,질문 1의 출발
Component,name,구성요소,글자,예,질문 1의 답
Sensor,tag,태그,글자,예,질문 1의 답
Sensor,measures,재는것,글자,예,질문 2의 출발
Sensor,normal,정상값,수,예,질문 2가 정상값을 견준다
Sensor,limit,한계,수,아니오,한계를 정하지 않은 센서도 있는 게 자료의 사실이다
Sensor,limitType,한계구분,글자,아니오,상한인지 하한인지가 같이 있어야 한계가 뜻이 있고 한계가 있는 센서에만 적혀 있다
Model,name,모델,글자,예,질문 2의 답
Part,partNo,품번,글자,예,부품을 가리키는 번호
Part,name,품명,글자,예,질문 3이 품명으로 묻는다
Asset,installed,설치일,날짜,예,넷째 질문이 설치일의 앞뒤를 견주고 비면 그 설비가 답에서 빠진다
'''
RELATIONS = '''관계,시작,종료,카디널리티,원자료_표,시작_식별자,종료_식별자,까닭
HAS_COMPONENT,Asset,Component,1:N,components.csv,설비코드,설비코드 + 구성요소,설비가 구성 요소를 가진다
HAS_SENSOR,Component,Sensor,1:N,sensors.csv,설비코드 + 붙은곳,설비코드 + 태그,센서는 구성 요소에 붙는다
HAS_MODEL,Asset,Model,N:1,equipment.csv,설비코드,모델,설비는 모델 하나에 속한다
USES_PART,Component,Part,N:1,components.csv,설비코드 + 구성요소,교체부품,구성 요소는 갈아 끼울 부품 하나를 쓴다
'''
PRACTICAL = f'Component,group,계통,글자,예,새 질문이 {DD.NEW_GROUP} 계통인 구성 요소만 본다\n'      # 실전반 06-2 끝 단계에서 넓힌 속성

QUESTIONS = '''번호,질문,출발,물을_값,따라갈_관계,조건,볼_것,까닭
1,어느 설비의 어느 구성 요소에 어떤 센서가 붙어 있는가,Asset.code,HYD-01 | HYD-04,HAS_COMPONENT → HAS_SENSOR,,Component.name | Sensor.tag,설비에서 구성 요소를 거쳐 센서로 간다
2,같은 것을 재는 센서를 설비 모델과 함께 정상값과 한계로 견준다,Sensor.measures,유온 | 토출 압력,HAS_SENSOR → HAS_COMPONENT → HAS_MODEL,,Asset.code | Model.name | Sensor.tag | Sensor.normal | Sensor.limit | Sensor.limitType,센서에서 붙은 구성 요소와 설비를 거슬러 올라가 모델로 간다
3,어느 부품을 어느 설비의 어느 구성 요소가 함께 쓰는가,Part.name,커플링 탄성체 | 펌프 축 씰 키트(고온형 FKM),USES_PART → HAS_COMPONENT,,Asset.code | Component.name,부품에서 쓰는 구성 요소와 설비를 거슬러 올라간다
4,어느 날보다 먼저 설치한 설비에서 한계가 적혀 있는 센서와 그 한계,Asset.installed <,2020-01-01 | 2021-01-01,HAS_COMPONENT → HAS_SENSOR,Sensor.limit 있음,Asset.code | Sensor.tag | Sensor.limit | Sensor.limitType,설치일로 고른 설비에서 구성 요소를 거쳐 센서로 간다
'''
QUESTION_5 = (f'5,"{DD.NEW_QUESTION.rstrip(".")}",Asset.code,{DD.NEW_VALUES[0]} | {DD.NEW_VALUES[1]},HAS_COMPONENT → HAS_SENSOR,'
              f'Component.group = {DD.NEW_GROUP},Component.name | Sensor.tag | Sensor.measures,계통으로 고른 구성 요소에서 센서로 간다\n')


def tables(practical=False):
    """{파일 이름: 글} — 강사의 마지막 스키마 표 셋(실전반은 계통 속성까지)."""
    return {'classes.csv': CLASSES, 'properties.csv': PROPERTIES + (PRACTICAL if practical else ''), 'relations.csv': RELATIONS}


def questions(practical=False):
    return QUESTIONS + (QUESTION_5 if practical else '')


def names(practical=False):
    """표에 적힌 이름들 — 클래스 · 속성 · 관계."""
    out = []
    for name, text in tables(practical).items():
        rows = [line.split(',') for line in text.splitlines()[1:] if line]
        out += [row[1] if name == 'properties.csv' else row[0] for row in rows]
    return list(dict.fromkeys(out))


def names_in(text, practical=False):
    """부탁 글들(text)에 말로 짚지 않은 표의 이름 — 비어야 강사 부탁대로 이 표가 나온다."""
    return [n for n in names(practical) if n not in text]
