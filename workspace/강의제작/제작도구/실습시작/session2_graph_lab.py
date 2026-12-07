"""통합반 · 실전반 2회차 그래프 랩(graph-lab) 새 판 — 설계안(작업/2026-12-07_통합2-설계랩-다시짜기/설계안.md) 8 · 11 · 12-2절.

학생은 설계 실습(06-2)처럼 지은 모델 하나(data/model)를 받아, 이 폴더 전용 랩 DB에 유일 제약을 걸고(constraints) · 넣고(load — 개수 · 관계 방향 · 자료형을 모델과 짝지음) ·
Neo4j Browser에서 보고 · 역량 질문을 Cypher 쿼리로 물어(ask) 원자료에서 먼저 적은 기대 답과 견준다. 판단 지점 · 수정본 · 옛 품번 · 포털 기준 지도는 없다.
학생 폴더에는 정답 쿼리 · 기대 답이 없다(코딩랩 K-4). 실전반은 끝에 「부품 활용표」(output/part_usage.csv) 한 단계를 얹는다(코딩랩 K-10).

- 자료: data_session2_design(06-2와 같은 깨끗한 자료)
- 제공 모델: MODEL_TABLES(06-2 표 꼴 한 벌)를 06-2 제공 코드(session2_design_lab.build가 쓰는 학생 폴더의 `python run.py build`)로 돌려 얻은 output/ 두 파일 그대로 —
  06-2를 녹화한 뒤 강사가 마지막에 고른 표로 MODEL_TABLES 한 자리만 바꿔 다시 만든다.
- 제공 코드: session2_graph_design/ 폴더(graphlab.py · actions.py → app/utils/, run.py → 루트, usage.py는 실전반 actions.py 끝에). 기대 답 표 읽기와 근거 확인은
  06-2 제공 코드(session2_design/design.py)의 같은 함수를 그대로 옮겨 쓴다 — 06-2와 같은 꼴 · 같은 검사. 결과 화면 코드는 다른 2회차 랩과 같은 원본(result_sources(strict=True)).
build_session2_projects.build_graph(folder, course)가 build()를 부른다. 3 · 4회차가 기대는 옛 함수는 쓰지 않는다.
"""
from contextlib import redirect_stdout
from pathlib import Path
import ast
import csv
import io
import json
import os
import subprocess
import sys
import tempfile

import data_session2_design as DD
import lab_frame as F
import session2_design_lab as DL
import session2_graph_project as GP
import session2_project_guides as G
import session2_requests as R
from lab_package import ROOT
from project_layout import write_metadata, DB_RULE

HERE = Path(__file__).resolve().parent
PROVIDED = HERE / 'session2_graph_design'
DESIGN = HERE / 'session2_design/design.py'
WORK = ROOT / '작업/검사/session2-projects'
TITLE = '설계한 온톨로지를 그래프 DB에 구현하고 검증하기'
PURPOSE = ('설계 실습처럼 지은 모델 하나를 이 폴더 전용 그래프 DB(랩 DB)에 넣고, 다 들어갔는지 모델과 짝지어 확인한 뒤, 역량 질문을 Cypher 쿼리로 물어 원자료에서 먼저 적어 둔 기대 답과 견줍니다. '
           '온톨로지 → 에이전트 → 프로세스 가운데 첫 단계입니다. 설계 실습에서 만든 내 모델로 바꿔 넣어도 같은 차례로 할 수 있습니다.')

# ───────────── 제공 모델의 표 한 벌(06-2 표 꼴) ─────────────
# 칸은 06-2 제공 코드 HEADERS의 차례대로 적고, 관계 표의 「적어도 하나」 칸은 값 글자 대신 반드시 있어야 할 쪽(('to',) · ('from',) · ())으로 적는다 —
# 06-2가 그 값 글자를 바꿔도 이 표를 고치지 않게 write_tables가 06-2 제공 코드(AT_LEAST)에서 글자를 찾아 쓴다.
# 지금은 06-2 강사 참조 시험(reference/session2_design_trials.py)의 맞는 표 가운데 설계안 7절 · 12-2절의 강사 흐름(설비 모델은 클래스 · 재는 것은 센서의 속성 ·
# 설치일은 날짜 · 필수 · 한계는 필수 아님)에 맞춘 한 벌이다 — ㄱ · ㄴ의 이름과 방향에 ㄷ의 설비 모델 클래스. 06-2 녹화 뒤 강사가 마지막에 고른 표로 이 자리만 바꾼다.
MODEL_TABLES = {
    'classes.csv': [['Asset', '설비 대장에 올린 설비 한 대', 'equipment.csv', '{설비코드}', '설비 대장 한 줄이 설비 하나'],
                    ['Model', '설비의 모델', 'equipment.csv', '{모델}', '질문 2가 모델별로 정상값을 견준다'],
                    ['Component', '설비를 이루는 정비 품목 하나', 'components.csv', '{설비코드}:{구성요소}', '같은 이름이 설비마다 있어 설비코드를 함께'],
                    ['Sensor', '구성 요소에 붙어 값을 재는 센서', 'sensors.csv', '{설비코드}:{태그}', '태그가 설비마다 같아 설비코드를 함께'],
                    ['Part', '갈아 끼우는 예비 부품', 'spare_parts.csv', '{품번}', '품번 하나가 부품 하나']],
    'properties.csv': [['Asset', 'code', '설비코드', '글자', '예', '질문 1의 물을 값'],
                       ['Asset', 'installed', '설치일', '날짜', '예', '이르다를 따지고 비면 답에서 빠진다'],
                       ['Model', 'name', '모델', '글자', '예', '질문 2의 답'],
                       ['Component', 'name', '구성요소', '글자', '예', '질문 1 · 3의 답'],
                       ['Sensor', 'tag', '태그', '글자', '예', '질문 1의 답'],
                       ['Sensor', 'what', '재는것', '글자', '예', '질문 2의 물을 값'],
                       ['Sensor', 'normal', '정상값', '수', '예', '질문 2가 크기를 견준다'],
                       ['Sensor', 'limit', '한계', '수', '아니오', '한계를 정하지 않은 센서가 있다'],
                       ['Part', 'part_no', '품번', '글자', '예', '부품을 가리킨다'],
                       ['Part', 'name', '품명', '글자', '예', '질문 3은 품명으로 묻는다']],
    'relations.csv': [['HAS_COMPONENT', '가진다', 'Asset', 'Component', '1:N', ('to',), 'components.csv', '{설비코드}', '{설비코드}:{구성요소}', '구성 요소는 꼭 어느 설비에'],
                      ['MONITORED_BY', '감시된다', 'Component', 'Sensor', '1:N', ('to',), 'sensors.csv', '{설비코드}:{붙은곳}', '{설비코드}:{태그}', '센서가 없는 구성 요소도 있다'],
                      ['OF_MODEL', '의 모델이다', 'Asset', 'Model', 'N:1', ('from',), 'equipment.csv', '{설비코드}', '{모델}', '설비마다 모델 하나'],
                      ['USES_PART', '쓴다', 'Component', 'Part', 'N:1', (), 'components.csv', '{설비코드}:{구성요소}', '{교체부품}', '구동 모터는 교체 부품이 없다']],
    'questions.csv': [[1, '어느 설비의 어느 구성 요소에 어떤 센서가 붙어 있는가', 'HYD-01 | HYD-04', 'Asset.code', '', 'Component.name | Sensor.tag', '설비에서 센서까지']],
}


def model_role(table, column):
    """MODEL_TABLES에서 원자료 표 table의 칸 column을 속성으로 담은 (클래스, 속성) — 가이드의 Browser 쿼리가 이 이름을 쓴다. 없으면 멈춘다."""
    owners = {c[0] for c in MODEL_TABLES['classes.csv'] if c[2] == table}
    found = [(p[0], p[1]) for p in MODEL_TABLES['properties.csv'] if p[0] in owners and p[2] == column]
    if len(found) != 1:
        raise ValueError(f'MODEL_TABLES에 {table}의 {column} 칸을 담은 속성이 {len(found)}개입니다 — 가이드의 Browser 쿼리를 지을 수 없습니다.')
    return found[0]


def design_constants(*names):
    """06-2 제공 코드(session2_design/design.py)의 맨 위 값(HEADERS · AT_LEAST 같은 것)을 이름으로 읽는다 — 07은 06-2의 칸 이름 · 값 글자를 박지 않는다. 없으면 멈춘다."""
    tree = ast.parse(DESIGN.read_text(encoding='utf-8'))
    found = {t.id: ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign) for t in node.targets
             if isinstance(t, ast.Name) and t.id in names}
    missing = [n for n in names if n not in found]
    if missing:
        raise ValueError(f'session2_design/design.py에 07이 읽는 값 {missing}이 없습니다 — 06-2 제공 코드가 바뀌었으면 session2_graph_lab을 다시 맞춥니다.')
    return found


def write_tables(features, tables):
    """06-2 빈 틀(머리 # 줄 + 열 이름) 아래에 표 줄을 쓴다. 줄의 칸 수는 06-2 HEADERS와 같아야 하고, 튜플 칸(반드시 있어야 할 쪽)은 06-2 AT_LEAST의 값 글자로 바꾼다."""
    const = design_constants('HEADERS', 'AT_LEAST')
    side_word = {tuple(sides): word for word, sides in const['AT_LEAST'].items()}
    for name, lines in tables.items():
        path = features / name
        head = path.read_text(encoding='utf-8').splitlines()[:2]
        width = len(const['HEADERS'][name])
        bad = [i for i, line in enumerate(lines, 1) if len(line) != width]
        if bad:
            raise ValueError(f'{name}의 {bad}번째 줄의 칸 수가 06-2 열 이름({width}칸: {const["HEADERS"][name]})과 다릅니다.')
        lines = [[side_word[cell] if isinstance(cell, tuple) else cell for cell in line] for line in lines]
        buf = io.StringIO(newline='')
        csv.writer(buf, lineterminator='\n').writerows(lines)
        path.write_text('\n'.join(head) + '\n' + buf.getvalue(), encoding='utf-8', newline='')


def provided_model(result_sources, rule, tables=None):
    """제공 모델 두 파일의 바이트 {'schema.json': …, 'graph.json': …} — 06-2 학생 폴더(session2_design_lab.build)에 표 한 벌을 적고 `python run.py build`를 돌려 얻은 output/ 그대로."""
    WORK.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=WORK, prefix='model-') as temp:
        root = Path(temp).resolve()
        assert root.is_relative_to(WORK.resolve()) and root != WORK.resolve()
        folder = root / 'ontology-lab'
        with redirect_stdout(io.StringIO()):      # 06-2 가이드의 사람 환산 줄은 이 랩의 출력이 아니다
            DL.build(folder, result_sources, rule)
        write_tables(folder / 'app/features', tables or MODEL_TABLES)
        run = subprocess.run([sys.executable, '-X', 'utf8', 'run.py', 'build', '--no-open'], cwd=folder, capture_output=True, text=True, encoding='utf-8',
                             env={k: v for k, v in os.environ.items() if k != 'PYTHONUTF8'})
        summary = json.loads((folder / 'output/result.json').read_text(encoding='utf-8')).get('summary', {}) if (folder / 'output/result.json').is_file() else {}
        if run.returncode or not summary.get('passed'):
            raise ValueError('제공 모델의 표 한 벌(session2_graph_lab.MODEL_TABLES)이 06-2 넣기 전 검증을 통과하지 못했습니다:\n' + run.stdout[-1500:] + run.stderr[-800:])
        return {name: (folder / 'output' / name).read_bytes() for name in ('schema.json', 'graph.json')}


# ───────────── 제공 코드 ─────────────
FROM_DESIGN = ('LIST', 'NONE', 'read_csv', 'data_tables', 'feature', 'norm', 'lines_text', 'expected_rows', 'evidence', 'count')


def design_part():
    """06-2 제공 코드(session2_design/design.py)에서 기대 답 표 읽기 · 근거 확인 · 견줄 꼴을 이름으로 옮긴다(06-2와 같은 꼴 · 같은 검사). 이름이 없으면 멈춘다."""
    source = DESIGN.read_text(encoding='utf-8')
    headers = design_constants('HEADERS')['HEADERS']
    found = {}
    for node in ast.parse(source).body:
        name = getattr(node, 'name', None)
        if isinstance(node, ast.Assign):
            name = next((t.id for t in node.targets if isinstance(t, ast.Name)), None)
        if name in FROM_DESIGN:
            found[name] = ast.get_source_segment(source, node)
    missing = [n for n in FROM_DESIGN if n not in found] + ([] if 'expected.csv' in headers else ['HEADERS["expected.csv"]'])
    if missing:
        raise ValueError(f'session2_design/design.py에 07이 옮겨 쓰는 이름이 없습니다: {missing} — 06-2 제공 코드가 바뀌었으면 FROM_DESIGN을 다시 맞춥니다.')
    return ('# ───────────── 기대 답 표 · 근거 확인 — 설계 실습의 제공 코드와 같은 함수 ─────────────\n'
            f"HEADERS = {{'expected.csv': {headers['expected.csv']!r}}}\n" + '\n\n\n'.join(found[n] for n in FROM_DESIGN) + '\n'), headers['expected.csv']


def graphlab_source():
    text = (PROVIDED / 'graphlab.py').read_text(encoding='utf-8')
    if text.count('#FROM_DESIGN#\n') != 1:
        raise ValueError('session2_graph_design/graphlab.py의 #FROM_DESIGN# 자리가 하나가 아닙니다.')
    return text.replace('#FROM_DESIGN#\n', design_part()[0])


DB_TERMS = [('새 DB는 비어 있으니, 저장해 둔 적재 · 수정 파일을 같은 순서로 다시 실행하세요.', '새 DB는 비어 있으니, python run.py constraints → load 차례로 다시 실행하세요.'),
            ('새로 만든 랩 DB라 비어 있습니다. 적재부터 다시 실행하세요.', '새로 만든 랩 DB라 비어 있습니다. python run.py constraints → load 차례로 다시 실행하세요.')]


def db_source():
    """이 폴더 전용 랩 DB 준비 — lab_db.py를 새 구조(.lab_connection.json · python run.py db)로 옮긴 것(session2_graph_project.db_source)에 이 랩의 다시 할 차례만 바꾼다."""
    return GP.renamed(GP.db_source(), DB_TERMS)


# ───────────── 빈 틀 · AI 규칙 ─────────────
EXPECTED_HEAD = ('# 답 한 줄마다 한 줄 — 원자료에서 먼저 찾아 적는 기대 답. 번호 = 질문 번호 · 물을_값 = 그 질문의 물을 값 하나 · 답 = 질문에 나온 차례대로 값을 | 로 이어 적음(빈 값은 「없음」) · '
                 '근거 = 파일 이름과 그 줄을 찾는 값(표 둘이면 ;로 이어 적음)')
TEMPLATES = {
    'constraints.cypher': '// 클래스마다 식별자에 거는 유일 제약 쿼리를 적는다 — 쿼리 하나에 제약 하나, 쿼리 끝은 ;\n',
    'load.cypher': '// 받은 모델을 랩 DB에 넣는 쿼리를 적는다 — 모델의 줄은 $클래스이름 · $관계이름으로 받고(이름은 data/model/schema.json), 쿼리 끝은 ;\n',
    'questions.cypher': '// 물을 질문마다 「// 질문 1」처럼 번호 줄을 하나 두고 그 아래 쿼리 하나를 적는다 — 물을 값은 $값, 돌려주는 열의 차례는 기대 답의 값 차례, 쿼리 끝은 ;\n',
}
USAGE_TEMPLATE = {'part_usage.cypher': '// 부품 활용표를 돌려주는 쿼리 하나를 적는다 — 열은 품번 · 품명 · 설비코드 · 구성요소 차례, 쿼리 끝은 ;\n'}

LAB_RULES = (
    '- `app/features/`의 파일(`constraints.cypher` · `load.cypher` · `questions.cypher` · `expected.csv`)은 한 번에 요청받은 파일 하나만 고치고 멈춘다. '
    '「다 해 줘」처럼 여러 파일을 한꺼번에 부탁받아도 한 파일을 고친 뒤 다음 것을 할지 묻는다.\n'
    '- 쿼리 초안을 부탁받으면 파일은 쓰지 않고 대화에 쿼리로 보이며, 쿼리마다 무엇을 하는지 한 줄씩 붙인다. 학생이 받아들일 쿼리 · 고칠 곳과 까닭을 말하면 그 판을 파일에 적는다. '
    '「알아서 다 해 줘」 · 「추천대로 다 적어」처럼 검토 없이 넘기면 쓰지 않고, 무엇을 정해야 하는지 되묻는다.\n'
    '- 랩 DB를 쓰는 명령(`python run.py db` · `constraints` · `load` · `ask`{usage})은 학생이 자기 터미널에서 실행하고, AI는 학생이 붙여 준 터미널 출력과 결과 화면으로 확인한다. AI가 그 명령을 직접 실행하지 않는다.\n'
    '- `app/features/expected.csv`의 기대 답은 원자료에서 찾아 근거와 함께 적고, 학생이 근거 줄 몇 곳을 열어 확인하게 한다. '
    '쿼리 결과나 `output/`의 답을 옮기지 않고, 결과가 기대와 다르면 기대를 고치기 전에 원인을 원자료 줄로 먼저 보인다.\n'
    '- `data/`(원자료와 `data/model/`의 모델 파일)와 `output/`은 고치지 않는다. 클래스(레이블) · 속성 · 관계의 이름과 방향은 짐작하지 않고 `data/model/schema.json`에서 그대로 읽는다'
    '(`graph.json`은 그 스키마대로 원자료를 옮긴 인스턴스 데이터다).\n'
    '- 검사가 글자 그대로 견주는 모양 약속(무엇을 고를지는 정하지 않는다): 쿼리는 줄 끝 `;`로 나눈다. `constraints.cypher`에는 제약을 거는 쿼리(`CREATE CONSTRAINT …`)만 둔다. '
    '`load.cypher`의 쿼리는 모델의 줄을 `$이름`으로 받는다 — 이름은 `schema.json`의 클래스 이름이나 관계 이름이고, 클래스의 줄 하나는 노드 하나의 속성 묶음(`graph.json` 노드의 `props`), '
    '관계의 줄 하나는 `a`(시작 노드의 식별자) · `b`(종료 노드의 식별자) · `props`다. `questions.cypher`는 질문마다 `// 질문 1`처럼 번호 줄 하나를 두고 그 아래 쿼리 하나를 둔다. '
    '물을 값은 `$값` 하나로 받고 글자로 넘어온다. 쿼리가 돌려주는 열의 개수와 차례는 그 질문 기대 답의 값 차례와 같게 하고, 값이 없으면 null을 돌려준다. '
    '`expected.csv`는 답 한 줄에 한 줄, 답은 질문에 나온 차례대로 값을 ` | `로 잇고 빈 값은 「없음」이며, 근거는 `파일 이름 · 그 줄을 찾는 값 · 값`(한 줄만 가리키게, 표 둘이면 `;`로 이어 적는다)이고 줄 번호는 쓰지 않는다.')
USAGE_RULE = ('- `app/features/part_usage.cypher`(부품 활용표)에는 쿼리 하나만 두고, 열 넷을 품번 · 품명 · 설비코드 · 구성요소 차례로 돌려준다. '
              '결과는 `python run.py usage`가 `output/part_usage.csv`에 쓴다.')


def agents_rules(rule, practical):
    lab = LAB_RULES.replace('{usage}', ' · `usage`' if practical else '')
    return lab + ('\n' + USAGE_RULE if practical else '') + '\n' + DB_RULE + '\n' + DL.utf8_rule(rule)


# ───────────── 질문과 「정답 보기」의 부탁 글 — 설계안 12-2절 07 ─────────────
VALUES = {1: ('HYD-01', 'HYD-04'), 2: ('유온', '토출 압력'), 3: ('커플링 탄성체', '펌프 축 씰 키트(고온형 FKM)'), 4: ('2020-01-01', '2021-01-01')}      # 06-2 부탁 ①과 강사 참조 시험의 물을 값
QUESTIONS = {1: '어느 설비의 어느 구성 요소에 어떤 센서가 붙어 있는가', 2: '같은 것을 재는 센서를 설비끼리 모아, 설비 모델과 함께 정상값과 한계를 견줄 수 있는가',
             3: '어느 부품을 어느 설비의 어느 구성 요소가 함께 쓰는가(품명으로 묻는다)', 4: '어느 날짜보다 먼저 설치한 설비에서 한계가 적혀 있는 센서와 그 한계는 무엇인가'}

EXPECT = R.ask('보전팀 질문을 이번에는 그래프 DB에 쿼리로 물어보려고 해. 쿼리 결과랑 견줄 답을 원자료에서 먼저 찾아서 expected.csv에 적어 줘. '
               'data 폴더 현장 메모 끝에 있는 질문 셋에, 설치한 지 오래된 설비부터 보려고 넷째로 「물을 날짜보다 먼저 설치한 설비에서 한계가 적혀 있는 센서와 그 한계」를 더할게. '
               '물을 값은 설계 실습 때와 같은 두 개씩으로 할게. 질문 1은 HYD-01이랑 HYD-04, 질문 2는 유온이랑 토출 압력, 질문 3은 커플링 탄성체랑 펌프 축 씰 키트(고온형 FKM), 질문 4는 2020-01-01이랑 2021-01-01이야. '
               '답은 질문에 나온 차례대로, 줄마다 찾은 파일이랑 그 줄을 찾을 수 있는 값을 붙여 줘. 몇 줄은 내가 찾아 열어서 맞는지 볼게.',
               [('원자료에서 먼저 찾아서', '쿼리 결과를 보고 적으면 틀린 결과도 맞아 보입니다. 채점하려면 답안지가 먼저 있어야 합니다'),
                ('같은 두 개씩', '하나로 맞춰 보고, 다른 값으로 한 번 더 물어 같은 쿼리로 답이 나오는지 봅니다'),
                ('그 줄을 찾을 수 있는 값', 'AI는 줄 번호를 세다 틀리기 쉽습니다. 설비 코드나 태그 같은 값이면 편집기에서 바로 찾아 열 수 있습니다')],
               note='새 대화를 열고 보냅니다.')
CONSTRAINTS = R.ask('모델을 넣기 전에, 같은 식별자를 가진 노드가 둘 생기지 않게 DB에서 막아 두고 싶어. 스키마 파일에 적힌 클래스마다 식별자에 유일 제약을 거는 쿼리를 constraints.cypher에 적어 줘. '
                    '쿼리마다 무엇을 막는지 한 줄씩 설명해 주고.',
                    [('DB에서 막아 두고 싶어', '저장할 때 DB가 막는 조건이 DB 제약 조건입니다. 식별자가 겹치지 않게 막는 것이 유일 제약입니다'),
                     ('스키마 파일에 적힌 클래스마다', '클래스 이름은 짐작하지 않고 스키마 파일에서 그대로 읽게 합니다')])
LOAD_DRAFT = R.ask('이제 받은 모델을 그래프 DB에 넣으려고 해. 모델은 data/model에 있는 스키마 파일이랑 그래프 파일이야. 클래스마다 노드를, 관계마다 연결선을 넣는 쿼리 초안을 짜 줘. '
                   '레이블이랑 관계 이름은 스키마 파일에 적힌 그대로 쓰고, 쿼리마다 무엇을 넣는지 한 줄씩 붙여 줘. 고르는 건 내가 할게. 아직 파일에는 적지 마.',
                   [('쿼리 초안을 짜 줘', '초안은 대화로 받아 내가 줄마다 따져 본 뒤, 고른 판만 파일에 적습니다'),
                    ('스키마 파일에 적힌 그대로', '그래프 DB에는 클래스 이름이 레이블로 붙습니다. 이름이 다르면 다른 레이블이 됩니다')])
LOAD_PICK = R.ask('관계를 넣는 줄이 CREATE로 돼 있네. 그러면 다시 돌릴 때마다 같은 관계가 한 벌씩 더 생기니까, 있으면 찾고 없을 때만 만드는 MERGE로 바꿔 줘. '
                  '그리고 스키마에 설치일을 날짜라고 적었으니까 넣을 때 날짜로 넣어 줘. 나머지는 초안대로 load.cypher에 적어 줘.',
                  [('MERGE로 바꿔 줘', 'CREATE는 있는지 보지 않고 늘 새로 만들고, MERGE는 있으면 찾고 없을 때만 만듭니다'),
                   ('날짜로 넣어 줘', '모델 파일(JSON)에는 날짜라는 종류가 없어 글자로 담겨 있습니다. 바꿔 넣지 않으면 랩 DB에 글자로 들어갑니다')],
                  note='초안을 보고 고칠 곳을 고른 글입니다. 초안이 처음부터 그렇게 돼 있으면 그대로 받는다고 까닭과 함께 말하고, 내가 본 초안에 맞게 바꿔 보냅니다.')
STUCK_ASK = R.ask('넣고 나서 개수를 보니 구성 요소에서 센서로 가는 관계가 모델에는 39개인데 DB에는 0개야. 노드는 다 들어갔어. 관계를 넣을 때 시작 · 종료 노드를 찾는 속성 이름이 노드를 넣을 때 쓴 이름이랑 다른 것 같아. '
                  '왜 그런지 load.cypher의 그 줄을 짚어서 알려 주고, 고칠 방법을 말해 줘.',
                  note='결과 화면의 짝이 다를 때만 보냅니다. 화면의 말과 내가 본 줄로 바꿉니다.')
STUCK_FIX = R.ask('말한 대로 시작 · 종료 노드를 식별자로 찾게 고쳐 줘.')
Q1 = R.ask('질문 1을 쿼리로 물어보고 싶어. 설비 코드를 받아서 그 설비의 구성 요소마다 붙은 센서를 돌려주는 쿼리를 questions.cypher에 적어 줘. '
           '관계 이름이랑 방향은 스키마 파일 그대로 쓰고, 패턴이 어느 쪽에서 어느 쪽으로 따라가는지 한 줄로 설명해 줘.',
           [('관계 이름이랑 방향은 스키마 파일 그대로', '패턴의 화살표가 저장된 방향과 반대면 아무것도 찾지 못합니다'),
            ('한 줄로 설명해 줘', '「됐습니다」를 믿지 않고, 쿼리가 무엇을 따라가는지 내가 읽어 판단합니다')])
Q2 = R.ask('질문 2도 적어 줘. 재는 것을 받아서, 그걸 재는 센서를 설비마다 모아 설비 모델이랑 정상값 · 한계를 돌려주면 돼.')
Q3 = R.ask('질문 3은 부품에서 출발해서, 품명을 받아 그 부품을 쓰는 설비랑 구성 요소를 돌려주는 쿼리로 적어 줘. 출발이 반대쪽이어도 화살표 방향은 스키마 그대로 써 줘.',
           [('화살표 방향은 스키마 그대로', '패턴은 어느 노드부터 적어도 되지만, 화살표 머리는 저장된 방향대로 둡니다')])
Q4 = R.ask('질문 4는 물을 날짜보다 먼저 설치한 설비에서 한계가 적혀 있는 센서랑 그 한계를 돌려주면 돼. 설치일은 날짜로 견줘 줘.')
STUCK_DIR = R.ask('질문 3을 돌렸더니 0줄이 나왔어. 기대 답에는 네 줄이 있고, 스키마 파일을 보면 이 관계는 구성 요소에서 부품 쪽으로 가는데, 쿼리는 반대로 따라가고 있는 것 같아. 왜 0줄인지 확인하고 방향을 맞춰 고쳐 줘.',
                  note='아래 두 글은 그 일이 생겼을 때만 보냅니다. 화면의 말과 내가 본 줄로 바꿉니다.')
STUCK_DATE = R.ask('질문 4가 기대 답과 달라. 넣기 결과 화면을 보면 설치일이 DB에 글자로 들어가 있는데, 쿼리는 날짜로 견주고 있어. 넣는 쿼리에서 설치일을 날짜로 넣도록 고쳐 주고, 다시 넣으면 되는지 알려 줘.')
USAGE_ASK = R.ask('구매팀에 넘길 부품 활용표를 만들려고 해. 부품마다 품번이랑 품명, 그 부품을 쓰는 설비 코드랑 구성 요소를 한 줄씩 돌려주는 쿼리를 part_usage.cypher에 적어 줘. '
                  '질문 3에서 쓴 패턴을 모든 부품으로 넓히면 돼. 열은 품번, 품명, 설비코드, 구성요소 차례로.',
                  [('질문 3에서 쓴 패턴을 모든 부품으로', '이미 기대 답과 맞춰 본 쿼리에서 출발하면, 넓힌 결과도 그 두 부품의 줄로 맞는지 바로 볼 수 있습니다'),
                   ('열은 품번, 품명, 설비코드, 구성요소 차례로', '받아 쓰는 사람이 읽는 꼴을 정해 두면, 쿼리를 바꿔도 표의 꼴은 그대로입니다')])

DATA_LINE = ('`data/`', '받은 자료. 읽기만 한다. 설비 · 구성 요소 · 센서 · 예비 부품 표 넷과 보전팀 메모(`field_notes.md`), 그리고 이 자료로 지은 모델(`model/`)이 있다')


def tail(step, html):
    return dict(step, body=step['body'] + html)


def browser(query, check):
    return F.block('cypher', query) + '<p class="check">' + F.inline(G.ok(check)) + '</p>'


def my_model():
    return ('<details><summary>설계 실습에서 만든 내 모델로 해 보려면</summary>'
            + G.paragraph('받은 `data/model/`의 두 파일을 다른 폴더에 복사해 둔 뒤, 설계 실습 폴더의 `output/schema.json` · `output/graph.json`을 이 폴더의 `data/model/`에 덮어 넣습니다. 그 뒤로는 모든 명령이 내 모델을 씁니다.')
            + G.paragraph('클래스 · 속성 · 관계 이름이 이 가이드와 달라지므로, 쿼리를 부탁할 때 이름은 내 `schema.json`에서 읽게 합니다. 받은 모델로 돌아가려면 복사해 둔 두 파일을 다시 덮어 넣습니다.')
            + '</details>')


def steps(practical=False):
    """가이드 단계(07 영상의 차례 — 설계안 8절의 여덟 구간). 막혔을 때 볼 부탁 글만 「정답 보기」에 둔다. 실전반은 끝 앞에 부품 활용표 한 단계."""
    S = G.section
    asset = model_role('equipment.csv', '설비코드')[0]
    installed = model_role('equipment.csv', '설치일')[1]
    component = model_role('components.csv', '구성요소')[0]
    classes, relations = len(MODEL_TABLES['classes.csv']), len(MODEL_TABLES['relations.csv'])
    components = DD.SIZE['components.csv']
    out = [
        G.setup('graph-lab', DATA_LINE, '받은 모델의 클래스 · 관계 수와 노드 · 관계 수가', again=True),
        S('랩 DB 준비하고 받은 모델과 견주기', [G.plan(
            '이 폴더에서만 쓰는 그래프 DB(**랩 DB**)를 켜고, 받은 모델과 랩 DB의 개수를 짝지어 본다. 파일에 적어 둔 모델은 미리 만든 코드가 아는 물음에만 답하지만, 그래프 DB에 넣으면 무엇이든 쿼리로 물을 수 있다.',
            ['`data/model/`에 설계 실습처럼 지은 모델 하나가 있다. `schema.json`은 스키마(클래스 · 속성 · 관계), `graph.json`은 그 스키마대로 원자료를 옮긴 인스턴스 데이터다',
             '01단계 결과 화면의 상자는 클래스다. 그래프 DB에서는 노드의 **레이블**이 된다', '랩 DB는 아직 없다'],
            ['Docker Desktop을 켠다', '아래 명령을 실행한다. 처음 한 번은 시간이 좀 걸린다',
             '결과 화면에서 클래스 · 관계마다 「받은 모델」과 「랩 DB」의 개수를 짝지어 보자',
             '결과 화면의 **Neo4j Browser 열기**를 눌러 Browser를 열어 두자. Neo4j 실습에서 쓴 그 화면이다'], ai=False)],
            extra=my_model(), cmd='python run.py db',
            check=G.ok('터미널에 「랩 DB 준비 완료」가 나오고, 결과 화면에 받은 모델과 랩 DB의 개수가 짝지어 보이면 됩니다. 랩 DB 쪽은 모두 0입니다.')),
        S('기대 답 먼저 적기', [G.plan(
            '쿼리를 쓰기 전에, 질문마다 어떤 답이 나와야 하는지 원자료에서 먼저 적어 둔다. 쿼리 결과를 본 뒤에 적으면 틀린 결과도 맞아 보인다.',
            [G.EXPECTED, ('**역량 질문** 넷 — 셋은 `field_notes.md` 맨 아래 보전팀의 물음이고, 넷째는 설치일로 넓힌 질문이다', [f'{n}. {q}' for n, q in QUESTIONS.items()]),
             '질문마다 물어볼 값은 둘이다. 하나로 맞춰 보고, 다른 값으로 한 번 더 물어 같은 쿼리로 답이 나오는지 본다', G.CODEX_PLACE],
            [G.NEW_CHAT, '물어볼 값은 설계 실습 때와 같은 두 개씩으로 하자', '답은 질문에 나온 차례대로 적게 하고, 근거는 줄 번호 말고 그 줄을 찾는 값(설비 코드 · 태그)으로 받자',
             '근거 두셋을 편집기에서 그 값으로 찾아 열어 보자. 다르면 그 줄을 고쳐 달라고 한다']), G.BACKTICK, G.APPROVE_FILES],
            asks=(EXPECT,), check=G.ok('`expected.csv`에 질문마다 물을 값 둘의 답이 있고, 열어 본 근거 줄의 값이 답과 같으면 됩니다.'), ai=1),
        tail(S('유일 제약 걸고 막는 것 보기', [G.plan(
            '넣기 전에 클래스마다 식별자에 **유일 제약**을 걸어, 같은 식별자의 노드가 둘 생기지 않게 랩 DB가 막게 한다. 저장할 때 DB가 막는 조건이 **DB 제약 조건**이다.',
            ['`constraints.cypher`(유일 제약 쿼리를 적는 파일)는 비어 있다', '식별자는 노드마다 `id` 속성에 들어 있다. `schema.json`의 `identity`가 클래스마다 식별자를 어떻게 지었는지 보여 준다'],
            ['클래스마다 식별자에 유일 제약을 거는 쿼리를 부탁하자. 클래스 이름은 `schema.json` 그대로', '쿼리마다 무엇을 막는지 한 줄씩 받아 읽어 보자',
             '아래 명령으로 제약을 걸자', '제약을 건 뒤 Neo4j Browser에서 같은 식별자로 노드를 두 번 만드는 쿼리를 실행해, 랩 DB가 막는 것을 보자'])],
            asks=(CONSTRAINTS,), cmd='python run.py constraints',
            check=G.ok(f'결과 화면 맨 위에 「클래스 {classes}개 모두 식별자(id)에 유일 제약이 걸려 있습니다」가 나오면 됩니다.'), ai=1),
            browser(f"CREATE (:{asset} {{id: 'HYD-01'}}) CREATE (:{asset} {{id: 'HYD-01'}})",
                    f"「already exists with label `{asset}` and property `id` = 'HYD-01'」이 든 오류가 나오면 됩니다. 한 쿼리 안에서 막혔으므로 첫 노드도 남지 않습니다.")
            + browser('MATCH (n) RETURN count(n)', '0이 나오면 됩니다. 랩 DB는 아직 비어 있습니다.')),
        S('넣는 쿼리 초안 받아 다듬기', [G.plan(
            '클래스마다 노드를, 관계마다 연결선을 넣는 쿼리를 Codex에게 초안으로 받아, 내가 줄마다 따져 고친 판만 `load.cypher`에 적게 한다.',
            ['`load.cypher`(모델을 넣는 쿼리를 적는 파일)는 비어 있다',
             f'`python run.py load`는 모델의 줄을 클래스 이름 · 관계 이름마다 나눠, 쿼리 안의 `${asset}`처럼 그 이름의 자리로 넘긴다'],
            ['초안은 파일에 적지 말고 대화로 받자. 레이블과 관계 이름은 `schema.json` 그대로',
             ('초안을 줄마다 따져 보자', ['레이블 · 관계 이름이 `schema.json`과 같은가', '**CREATE**로 넣는가 **MERGE**로 넣는가? 같은 쿼리를 한 번 더 실행하면 어떻게 될까?',
                                      '관계를 넣을 때 시작 · 종료 노드를 무엇으로 찾는가?', '`schema.json`에 날짜라고 적은 속성은 랩 DB에 어떤 종류의 값으로 들어갈까?']),
             '고칠 곳과 까닭을 평소 말로 전하고, 고친 판만 `load.cypher`에 적게 하자'])],
            asks=(LOAD_DRAFT, LOAD_PICK), check=G.ok('고친 판이 `load.cypher`에 적혀 있고, 쿼리마다 무엇을 넣는지 내 말로 말할 수 있으면 됩니다.'), ai=2),
        S('넣고 들어간 것 확인하기', [G.plan(
            '모델을 랩 DB에 넣고, 다 들어갔는지 결과 화면의 세 짝으로 확인한다. 「넣었다」와 「다 들어갔다」는 다르다.',
            ['제약을 걸었고, `load.cypher`에 넣는 쿼리가 있다'],
            ['아래 명령으로 넣자',
             ('결과 화면의 세 짝을 읽자', ['① 클래스 · 관계마다 받은 모델과 랩 DB의 개수가 같은가', '② 관계마다 화살표가 `schema.json`의 시작 → 종료 레이블대로 그어졌는가',
                                       '③ 속성마다 스키마의 자료형과 랩 DB에 든 값의 종류가 같은가']),
             '짝이 다르면 화면의 말을 읽고, 무엇이 다른지와 내가 본 쿼리 줄을 Codex에게 말해 까닭과 고칠 길을 묻자'], ai=False)],
            asks=(STUCK_ASK, STUCK_FIX), cmd='python run.py load',
            check=G.ok('맨 위에 「받은 모델이 랩 DB에 다 들어갔습니다」가 나오면 됩니다. 「받은 모델과 다르게 들어간 곳」이 나오면 카드의 짝을 읽고 고친 뒤 다시 실행합니다.'), ai=0),
        tail(S('Neo4j Browser에서 보고 직접 묻기', [G.plan(
            '넣은 그래프를 Neo4j Browser에서 눈으로 보고, MATCH · RETURN · WHERE 쿼리를 직접 실행해 본다. 결과 화면이 없는 곳에서도 쿼리로 「다 들어갔나」를 확인하는 법이다.',
            ['모델을 랩 DB에 넣었다', 'Browser는 랩 DB 준비 단계 결과 화면의 **Neo4j Browser 열기**로 연다'],
            ['HYD-01에서 이어진 노드를 그림으로 보자', f'구성 요소 노드가 몇 개인지 세어 `components.csv`의 줄 수와 견주자', '설치일이 어떤 종류의 값으로 들어갔는지 `valueType()`으로 보자'], ai=False)]),
            browser(f"MATCH p = (a:{asset})-->() WHERE a.id = 'HYD-01' RETURN p", 'HYD-01 노드와 그 노드에서 나가는 화살표, 화살표가 가리키는 노드들이 그림으로 보이면 됩니다.')
            + browser(f'MATCH (c:{component}) RETURN count(c)', f'{components}이 나오면 됩니다. `components.csv`도 {components}줄입니다.')
            + browser(f'MATCH (a:{asset}) RETURN a.id, a.{installed}, valueType(a.{installed})',
                      '넷째 칸이 넷 모두 `DATE NOT NULL`이면 설치일이 날짜로 들어간 것이고, `STRING NOT NULL`이면 글자로 들어간 것입니다.')),
        S('질문마다 쿼리로 묻고 기대 답과 견주기', [G.plan(
            '역량 질문마다 Cypher 쿼리를 하나씩 받아 돌리고, 먼저 적어 둔 기대 답과 줄 수까지 견준다.',
            ['`questions.cypher`(질문 쿼리를 적는 파일)는 비어 있다. 질문마다 「// 질문 1」 줄 아래 쿼리 하나를 둔다',
             '`python run.py ask`는 기대 답 표의 물을 값을 쿼리의 `$값` 자리에 넣어 돌린다'],
            ['질문 하나씩 부탁하자. 관계 이름과 방향은 `schema.json` 그대로 쓰게 하고, 패턴이 어느 쪽에서 어느 쪽으로 따라가는지 한 줄로 받자',
             '하나 받을 때마다 그 질문 번호로 아래 명령을 실행해 기대 답과 견주자', '0줄이면 쿼리의 화살표 방향과 이름을 `schema.json`과 견줘 보자',
             '다르면 기대에만 있는 줄과 결과에만 있는 줄을 원자료 줄로 열어 어느 쪽이 맞는지 정하자'])],
            asks=(Q1, Q2, Q3, Q4, STUCK_DIR, STUCK_DATE), cmd='python run.py ask 1',
            check=G.ok('질문 1의 물을 값 둘이 모두 「같음」이면 됩니다.'),
            followup=[('python run.py ask 2', G.ok('질문 2가 「같음」이면 됩니다.')), ('python run.py ask 3', G.ok('질문 3이 「같음」이면 됩니다.')),
                      ('python run.py ask 4', G.ok('질문 4가 「같음」이면 됩니다.')), ('python run.py ask', G.ok('맨 위에 「질문 4개 모두 기대 답과 같습니다」가 나오면 됩니다.'))], ai=4),
    ]
    if practical:
        out.append(S('부품 활용표 만들기', [G.plan(
            '구매팀이 받아 볼 꼴로, 부품마다 품명과 그 부품을 쓰는 설비 · 구성 요소를 한 표로 묻는다. 결과는 `output/part_usage.csv`에 남아 구매팀에 건넬 수 있다.',
            ['질문 넷의 답이 기대 답과 같다', '`part_usage.cypher`(부품 활용표 쿼리를 적는 파일)는 비어 있다. 쿼리는 품번 · 품명 · 설비코드 · 구성요소 열 넷을 이 차례로 돌려준다'],
            ['질문 3에서 쓴 쿼리를 모든 부품으로 넓혀 달라고 하자', '아래 명령을 실행하고, 기대 답에 적어 둔 두 부품의 줄이 부품 활용표와 같은지 보자',
             '`output/part_usage.csv`를 열어 구매팀이 읽을 수 있는 꼴인지 보자'])],
            asks=(USAGE_ASK,), cmd='python run.py usage',
            check=G.ok('맨 위에 「부품 활용표를 썼습니다」가 나오고, 「기대 답과 견준 부품」의 두 부품이 모두 같음이면 됩니다.'), ai=1))
    out.append(G.closing(S('다시 넣고 다시 열어 확인하기', [G.plan(
        '같은 넣는 쿼리를 다시 실행해도 노드와 관계가 늘지 않는지 보고, 폴더를 닫았다 다시 열어 같은 결과가 나오는지 본다. 랩 DB는 Docker 안에 남는다.',
        ['질문 넷의 답이 기대 답과 같다'],
        ['넣는 명령을 한 번 더 실행해 「이번 실행으로 늘어난 것」을 보자', 'VS Code를 껐다 켠 다음 이 폴더를 다시 열고, 새 터미널에서 아래 두 명령을 실행하자', G.KEEP], ai=False)],
        cmd='python run.py load', check=G.ok('「이번 실행으로 늘어난 것: 노드 0개 · 관계 0개」면 됩니다. 늘었으면 무엇이 늘었는지 개수 짝을 보고 Codex에게 까닭을 묻습니다.'),
        followup=[('python run.py db', G.ok('「랩 DB 준비 완료」와 함께 받은 모델과 같은 개수가 보이면 됩니다.')), ('python run.py ask', G.ok('닫기 전과 답이 같으면 됩니다.'))]),
        G.paragraph('**내 말로** 넣기 전에 왜 유일 제약을 걸었는지, 넣는 쿼리를 무엇을 보고 다듬었고 다시 실행해도 늘지 않는 까닭이 무엇인지, 질문마다 쿼리가 어느 쪽에서 어느 쪽으로 따라가는지 말해 봅니다.')))
    return out


def build(folder, course, result_sources, rule):
    """학생 폴더 하나를 쓴다. result_sources = build_session2_projects.result_sources, rule = build_session2_projects.UTF8_RULE(순환 import를 피해 부르는 쪽이 넘긴다)."""
    folder = Path(folder)
    practical = course == '실전반'
    DD.write(folder / 'data')
    for name, data in provided_model(result_sources, rule).items():
        target = folder / 'data/model' / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)      # 06-2 output/과 같은 바이트(설계 실습의 두 파일을 덮어 넣어도 같은 꼴)
    for name, head in (TEMPLATES | (USAGE_TEMPLATE if practical else {})).items():
        F.write(folder / 'app/features' / name, head)
    F.write(folder / 'app/features/expected.csv', EXPECTED_HEAD + '\n' + ','.join(design_part()[1]) + '\n')
    utilities, ui = result_sources(strict=True)
    F.write(folder / 'app/utils/results.py', utilities)
    F.write(folder / 'app/ui/render.py', ui)
    F.write(folder / 'app/utils/db.py', db_source())
    F.write(folder / 'app/utils/graphlab.py', graphlab_source())
    actions = (PROVIDED / 'actions.py').read_text(encoding='utf-8')
    F.write(folder / 'app/utils/actions.py', actions + ((PROVIDED / 'usage.py').read_text(encoding='utf-8') if practical else ''))
    run = (PROVIDED / 'run.py').read_text(encoding='utf-8')
    if run.count('#UTF8_OUT#\n') != 1:
        raise ValueError('session2_graph_design/run.py의 #UTF8_OUT# 자리가 하나가 아닙니다.')
    F.write(folder / 'run.py', run.replace('#UTF8_OUT#\n', F.UTF8_OUT))
    write_metadata(folder, TITLE, PURPOSE, extra_rules=agents_rules(rule, practical), readme_file=False)
    lab_steps = steps(practical)
    F.write_guide(folder, G.render(TITLE, PURPOSE, lab_steps), ai_turns=sum(s['ai'] for s in lab_steps))
    return {'title': TITLE, 'kind': 'graph-v2'}, lab_steps
