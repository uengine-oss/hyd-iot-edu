"""통합반 · 실전반 2회차 그래프 랩(새 판 — session2_graph_lab) 강사 참조 시험. 설계안(작업/2026-12-07_통합2-설계랩-다시짜기/설계안.md) 8 · 11절.

python reference/session2_graph_design_trials.py <graph-lab 폴더> --out <판정 폴더> [--pair <다른 과정의 graph-lab 폴더>] [--zip <학생 ZIP>]

- 기대 답은 06-2 시험의 독립 계산(reference/session2_design_trials.truth — 자료 생성기의 정의에서 바로 셈)을 그대로 쓴다. 제공 코드나 graph.json을 거치지 않는다.
- 실제 랩 DB 하나(`python run.py db`가 만든 이 폴더 전용 컨테이너)를 모든 사례가 차례로 쓰고, 사례 사이에는 시험이 DB를 비운다(노드 · 제약). 끝에 그 컨테이너를 익명 볼륨째 지운다.
- 맞는 쿼리 한 벌: db → constraints → load → load(다시 — 늘지 않음) → ask(질문 넷 같음). 넣는 쿼리는 모델의 schema.json에서 짓고(이름을 박지 않음), 질문 쿼리는 그 모델의 이름으로 쓴 한 벌이다.
- 06-2 학생 모델 바꿔 넣기: 06-2 제공 코드로 다른 표(다른 클래스 · 관계 이름과 방향, 다른 식별자 꼴, 정상값을 글자로)를 build해 output/ 두 파일을 data/model/에 덮어 넣고 같은 차례로 돈다.
- 막힘: CREATE 두 번(노드는 유일 제약이 막아 멈춤 · 관계는 늘어남), 관계를 거꾸로 넣음, 끝을 찾는 속성 이름이 달라 관계 0개, 모델에 없는 레이블, 설치일을 글자로 넣어 질문 4가 어긋남,
  질문 3의 방향 반대(0줄), 열 차례 다름, 줄 수 다름, 기대 답 근거 틀림, 순서를 건너뛴 명령(랩 DB 전 · 머리 없는 쿼리 · 줄을 받지 않는 넣는 쿼리 · 넣기 전 묻기)이 할 일이나 파일:줄로 멈춤.
  되돌아오기(v81): 관계를 CREATE로 두 번 · 거꾸로 넣은 뒤 쿼리를 고쳐 다시 넣으면 더 들어간 것이 남아 넣기 화면이 clear를 짚고, clear → load로 「다 들어갔습니다」. 질문 4를 물을 값 그대로 견준 0줄은 카드가 조건 속성의 자료형을 보인다.
- Browser 쿼리(v81): 가이드 04 · 07단계 쿼리(session2_graph_lab.browser_checks — 가이드와 같은 한 곳)를 같은 랩 DB에 돌려 가이드가 적은 값과 견준다.
- 검사기 손상(K-14 ②): data/model/graph.json에 ID 중복 · 끝점 없음 · 관계 방향 뒤집음을 넣어 모델 읽기가 잡는지.
- 자가시험: 제공 코드의 검사 하나를 늘 통과로 바꾼 사본에서 그 검사가 맡은 사례가 실패해야 하고(못 잡으면 없는 검사), 글자표 결함을 되살린 사본은 학생 조건에서 걸려야 한다.
- 실전반 폴더(app/features/add_unit.cypher가 있음)면 끝 단계를 본다(unit_cases): 바탕 흐름을 마친 랩 DB에 맞는 더하는 쿼리로 조각을 더해 새 노드만 늘고 함께 쓰는 노드는 그대로인지,
  다시 더해도 늘지 않는지, 기대 답을 고치기 전 기존 질문이 새 설비 줄만 「결과에만」으로 보이는지, 새 설비 몫을 더한 기대 답과 새 질문으로 다섯 질문이 같음인지.
  막힘: 이미 있는 노드를 CREATE(유일 제약이 막고 그대로), 관계를 CREATE로 두 번(clear → load → add로 돌아옴), 설치일을 글자로, 받은 모델을 넣기 전에 더함, 새 질문에 계통 조건 빠짐.
  --pair를 주면 두 과정 폴더의 차이(코딩랩 K-10 — 얹은 단계의 파일과, 받은 모델은 넓힌 속성 하나만)를 센다.
- 모든 랩 명령은 학생 조건(reference/session2_project_trials.STUDENT — UTF-8 모드 꺼짐 · cp949 파이프)으로 돈다.
"""
from pathlib import Path
import argparse
import csv
import filecmp
import io
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
import zipfile

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from reference.session2_project_trials import STUDENT      # noqa: E402
from reference import session2_design_trials as T      # noqa: E402  (06-2 시험의 기대 답 독립 계산 · 물을 값)
import data_session2_design as DD      # noqa: E402

PROVIDED_NAMES = ('Asset', 'Model', 'Component', 'Sensor', 'Part', 'HAS_COMPONENT', 'MONITORED_BY', 'OF_MODEL', 'USES_PART')
# 제공 모델(session2_graph_lab.MODEL_TABLES)의 이름으로 쓴 맞는 질문 쿼리 — MODEL_TABLES를 강사의 마지막 표로 바꾸면 이 한 벌도 그 이름으로 바꾼다
QUERIES = {1: 'MATCH (a:Asset)-[:HAS_COMPONENT]->(c:Component)-[:MONITORED_BY]->(s:Sensor)\nWHERE a.code = $값\nRETURN c.name, s.tag',
           2: 'MATCH (m:Model)<-[:OF_MODEL]-(a:Asset)-[:HAS_COMPONENT]->(:Component)-[:MONITORED_BY]->(s:Sensor)\nWHERE s.what = $값\nRETURN a.code, m.name, s.tag, s.normal, s.limit',
           3: 'MATCH (a:Asset)-[:HAS_COMPONENT]->(c:Component)-[:USES_PART]->(p:Part)\nWHERE p.name = $값\nRETURN a.code, c.name',
           4: 'MATCH (a:Asset)-[:HAS_COMPONENT]->(:Component)-[:MONITORED_BY]->(s:Sensor)\nWHERE a.installed < date($값) AND s.limit IS NOT NULL\nRETURN a.code, s.tag, s.limit'}
# 실전반 끝 단계의 새 질문 — 실전반 모델(session2_graph_lab.practical_tables)이 구성 요소에 넓힌 계통 속성(PRACTICAL_WIDEN의 이름)으로 쓴 맞는 쿼리
QUERIES5 = QUERIES | {5: f"MATCH (a:Asset)-[:HAS_COMPONENT]->(c:Component)-[:MONITORED_BY]->(s:Sensor)\nWHERE a.code = $값 AND c.system = '{DD.NEW_GROUP}'\nRETURN c.name, s.tag, s.what"}

# 06-2 학생이 지었을 법한 다른 표(06-2 표 꼴) — 이름 · 방향 · 식별자 꼴이 제공 모델과 다르고, 정상값은 글자, 설비 모델은 설비의 속성
OTHER_TABLES = {
    'classes.csv': [['Machine', '설비 한 대', 'equipment.csv', '{설비코드}', '대장 한 줄'],
                    ['Piece', '설비의 정비 품목', 'components.csv', '{구성요소}@{설비코드}', '설비마다 같은 이름'],
                    ['Gauge', '값을 재는 센서', 'sensors.csv', '{설비코드}-{태그}', '설비마다 같은 태그'],
                    ['Spare', '예비 부품', 'spare_parts.csv', '{품번}', '품번 하나']],
    'properties.csv': [['Machine', 'code', '설비코드', '글자', '예', '물을 값'], ['Machine', 'model', '모델', '글자', '예', '질문 2'],
                       ['Machine', 'installed', '설치일', '날짜', '예', '넓힘'],
                       ['Piece', 'name', '구성요소', '글자', '예', '질문 1 · 3'], ['Gauge', 'tag', '태그', '글자', '예', '질문 1'], ['Gauge', 'what', '재는것', '글자', '예', '질문 2'],
                       ['Gauge', 'normal', '정상값', '글자', '예', '정상값을 글자로'], ['Gauge', 'limit', '한계', '수', '아니오', '빈 한계'],
                       ['Spare', 'code', '품번', '글자', '예', '부품'], ['Spare', 'name', '품명', '글자', '예', '질문 3']],
    'relations.csv': [['PART_OF', '에 속한다', 'Piece', 'Machine', 'N:1', ('from',), 'components.csv', '{구성요소}@{설비코드}', '{설비코드}', '품목은 꼭 설비 하나에'],
                      ['ATTACHED_TO', '에 붙어 있다', 'Gauge', 'Piece', 'N:1', ('from',), 'sensors.csv', '{설비코드}-{태그}', '{붙은곳}@{설비코드}', '센서는 꼭 품목 하나에'],
                      ['NEEDS', '을 쓴다', 'Piece', 'Spare', 'N:1', (), 'components.csv', '{구성요소}@{설비코드}', '{교체부품}', '빈 교체부품']],
    'questions.csv': [[1, '설비의 구성 요소마다 센서', 'HYD-01 | HYD-04', 'Machine.code', '', 'Piece.name | Gauge.tag', '거꾸로 따라간다']],
}
OTHER_QUERIES = {1: 'MATCH (m:Machine)<-[:PART_OF]-(p:Piece)<-[:ATTACHED_TO]-(g:Gauge)\nWHERE m.code = $값\nRETURN p.name, g.tag',
                 2: 'MATCH (m:Machine)<-[:PART_OF]-(:Piece)<-[:ATTACHED_TO]-(g:Gauge)\nWHERE g.what = $값\nRETURN m.code, m.model, g.tag, g.normal, g.limit',
                 3: 'MATCH (m:Machine)<-[:PART_OF]-(p:Piece)-[:NEEDS]->(s:Spare)\nWHERE s.name = $값\nRETURN m.code, p.name',
                 4: 'MATCH (m:Machine)<-[:PART_OF]-(:Piece)<-[:ATTACHED_TO]-(g:Gauge)\nWHERE m.installed < date($값) AND g.limit IS NOT NULL\nRETURN m.code, g.tag, g.limit'}


# ───────────── 쿼리 파일 짓기 ─────────────
def constraints_text(schema):
    return ''.join(f'CREATE CONSTRAINT {c.lower()}_id IF NOT EXISTS FOR (n:{c}) REQUIRE n.id IS UNIQUE;\n' for c in schema['classes'])


def load_text(schema, node_verb='MERGE', rel_verb='MERGE', dates=True, rel_key=None, reverse=(), label=None, whole=()):
    """schema.json에서 넣는 쿼리를 짓는다. rel_key = {관계: 끝을 찾는 속성}(일부러 다른 이름), reverse = 거꾸로 그을 관계, label = {클래스: 다른 레이블},
    whole = 노드 괄호에 식별자 말고 필수 속성까지 적을 클래스(MERGE 괄호에 속성을 다 넣는 초안)."""
    out = []
    for c, spec in schema['classes'].items():
        dated = [p for p, k in {**spec['required'], **spec['optional']}.items() if k == 'date'] if dates else []
        keys = ', '.join(f'{p}: row.{p}' for p in ['id', *[p for p in spec['required'] if p != 'id']]) if c in whole else 'id: row.id'
        out.append(f'UNWIND ${c} AS row\n{node_verb} (n:{(label or {}).get(c, c)} {{{keys}}})\nSET n += row' + ''.join(f'\nSET n.{p} = date(row.{p})' for p in dated) + ';\n')
    for t, r in schema['relations'].items():
        a_key, b_key = 'id', (rel_key or {}).get(t, 'id')
        arrow = f'(b)-[:{t}]->(a)' if t in reverse else f'(a)-[:{t}]->(b)'
        out.append(f'UNWIND ${t} AS row\nMATCH (a:{r["from"]} {{{a_key}: row.a}})\nMATCH (b:{r["to"]} {{{b_key}: row.b}})\n{rel_verb} {arrow};\n')
    return '\n'.join(out)


def questions_text(queries):
    return ''.join(f'// 질문 {n}\n{q};\n\n' for n, q in sorted(queries.items()))


def expected_text(answers, edit=None, numbers=(1, 2, 3, 4)):
    rows = T.expected_rows(answers, numbers, edit=edit)
    buf = io.StringIO(newline='')
    csv.writer(buf, lineterminator='\n').writerows(rows)
    return buf.getvalue()


def put(folder, name, body, keep_head=True):
    path = folder / 'app/features' / name
    head = path.read_text(encoding='utf-8').splitlines()[:(2 if name.endswith('.csv') else 1)] if keep_head else []
    path.write_text('\n'.join(head) + ('\n' if head else '') + body, encoding='utf-8', newline='')


# ───────────── 학생 조건 실행 · 랩 DB ─────────────
def run(folder, *args):
    """랩 명령 하나를 학생 조건으로 → (종료 코드, 출력, summary, result.json 전부). 글자표 문제가 보이면 실패."""
    result = subprocess.run([sys.executable, 'run.py', *args, '--no-open'], cwd=folder, capture_output=True, env=os.environ | STUDENT)
    raw = result.stdout + result.stderr
    try:
        output = raw.decode('utf-8')
    except UnicodeDecodeError as e:
        raise AssertionError((str(folder), args, f'출력이 UTF-8이 아닙니다({e})', raw[:300]))
    for mark in ('UnicodeEncodeError', 'UnicodeDecodeError', 'EncodingWarning', '�', 'Traceback'):
        if mark in output:
            raise AssertionError((str(folder), args, f'학생 조건에서 문제({mark!r})', output[-1500:]))
    saved = folder / 'output/result.json'
    data = json.loads(saved.read_text(encoding='utf-8')) if saved.exists() else {}
    return result.returncode, output, data.get('summary', {}), data


class LabDb:
    """시험이 만든 랩 DB 하나 — 사례 사이에 비우고(노드 · 제약), 끝에 컨테이너를 익명 볼륨째 지운다."""

    def __init__(self, state_path):
        self.state = json.loads(Path(state_path).read_text(encoding='utf-8'))
        self.url = self.state['http'] + '/db/neo4j/tx/commit'

    def query(self, statement, params=None):
        body = json.dumps({'statements': [{'statement': statement, 'parameters': params or {}}]}).encode()
        with urllib.request.urlopen(urllib.request.Request(self.url, body, {'Content-Type': 'application/json'}), timeout=120) as r:
            data = json.loads(r.read())
        if data.get('errors'):
            raise RuntimeError(data['errors'])
        return [row['row'] for row in data['results'][0]['data']]

    def reset(self):
        self.query('MATCH (n) DETACH DELETE n')
        for (name,) in self.query('SHOW CONSTRAINTS YIELD name RETURN name'):
            self.query(f'DROP CONSTRAINT {name}')
        assert self.query('MATCH (n) RETURN count(n)') == [[0]]

    def remove(self):
        subprocess.run(['docker', 'rm', '-f', '-v', self.state['container']], capture_output=True)
        left = subprocess.run(['docker', 'ps', '-a', '-q', '--filter', f'name=^/{self.state["container"]}$'], capture_output=True, text=True).stdout.strip()
        return not left


def copy(starter, work, name, db_state=None):
    target = work / name
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(starter, target, ignore=shutil.ignore_patterns('__pycache__', 'output', '.lab_connection.json'))
    if db_state:
        shutil.copyfile(db_state, target / '.lab_connection.json')
    return target


# ───────────── 사례 ─────────────
def schema_of(folder):
    return json.loads((folder / 'data/model/schema.json').read_text(encoding='utf-8'))


def correct(folder, db, answers, queries, record_dir=None):
    """맞는 한 벌 — constraints → load → load(다시) → ask. → 기록."""
    schema = schema_of(folder)
    db.reset()
    put(folder, 'constraints.cypher', constraints_text(schema))
    put(folder, 'load.cypher', load_text(schema))
    put(folder, 'questions.cypher', questions_text(queries))
    put(folder, 'expected.csv', expected_text(answers))
    rec = {}
    for step, args in (('constraints', ('constraints',)), ('load', ('load',)), ('load 다시', ('load',)), ('ask', ('ask',))):
        rc, out, s, data = run(folder, *args)
        rec[step] = {'rc': rc, 'summary': s, 'verdict': next((b['text'] for b in data.get('blocks', []) if b['kind'] == 'verdict'), out[-300:])}
        if record_dir:
            shutil.copyfile(folder / 'output/result.html', record_dir / f'result_{step.replace(" ", "_")}.html')
    ok = (rec['constraints']['rc'] == 0 and not rec['constraints']['summary'].get('missing')
          and rec['load']['rc'] == 0 and rec['load 다시']['rc'] == 0 and rec['load 다시']['summary'].get('grew') == [0, 0]
          and rec['ask']['rc'] == 0 and {n: q['verdict'] for n, q in rec['ask']['summary'].get('questions', {}).items()} == {str(n): '같음' for n in queries})
    return ok, rec


def stuck_cases(answers):
    """(이름, 준비(folder, schema) → None, 돌릴 명령들, 볼 것(마지막 결과에서)) — 모두 맞는 한 벌에서 한 곳만 바꾼다."""
    def fabricate(rows):
        i = next(i for i, r in enumerate(rows) if r[0] == 2 and r[1] == '유온' and r[2].startswith('HYD-01 |'))
        rows[i] = [2, '유온', rows[i][2].replace(' | 48 | ', ' | 50 | '), rows[i][3]]
        return rows

    def drop_one(rows):
        i = next(i for i, r in enumerate(rows) if r[0] == 1 and r[1] == 'HYD-01')
        return rows[:i] + rows[i + 1:]

    swapped = dict(QUERIES)
    swapped[1] = QUERIES[1].replace('RETURN c.name, s.tag', 'RETURN s.tag, c.name')
    reversed_q3 = dict(QUERIES)
    reversed_q3[3] = 'MATCH (p:Part)-[:USES_PART]->(c:Component)<-[:HAS_COMPONENT]-(a:Asset)\nWHERE p.name = $값\nRETURN a.code, c.name'
    raw_date_q4 = dict(QUERIES)
    raw_date_q4[4] = QUERIES[4].replace('< date($값)', '< $값')
    fixed = lambda f, s: put(f, 'load.cypher', load_text(s))      # 명령 사이에 넣는 쿼리를 맞게 고친다(학생이 Codex와 고친 뒤)

    def recovered(rc, out, s, history):
        """고친 뒤 그냥 다시 넣으면 더 들어간 것이 남아 카드가 비우기를 짚고, clear → load로 받은 모델과 같아진다."""
        after_fix, cleared = history[-3], history[-2]
        return (after_fix[0] != 0 and after_fix[2].get('surplus') and 'python run.py clear' in after_fix[1]
                and cleared[0] == 0 and cleared[2].get('after') == [0, 0] and cleared[2].get('constraints') == 5
                and rc == 0 and s.get('after') == [90, 109] and not s.get('surplus'))
    return [
        ('관계만 CREATE로 두 번 → MERGE로 고치고 비운 뒤 다시 넣음', lambda f, s: put(f, 'load.cypher', load_text(s, rel_verb='CREATE')),
         [('constraints',), ('load',), ('load',), fixed, ('load',), ('clear',), ('load',)], recovered),
        ('관계를 거꾸로 넣음 → 고치고 비운 뒤 다시 넣음', lambda f, s: put(f, 'load.cypher', load_text(s, reverse=('HAS_COMPONENT',))),
         [('constraints',), ('load',), fixed, ('load',), ('clear',), ('load',)], recovered),
        ('질문 4를 날짜로 바꾸지 않고 견줌 — 0줄 카드에 조건 속성의 자료형', lambda f, s: put(f, 'questions.cypher', questions_text(raw_date_q4)),
         [('constraints',), ('load',), ('ask', '4')],
         lambda rc, out, s, *_: s['questions']['4']['verdict'] == '다름' and all(v['got'] == 0 for v in s['questions']['4']['values'])
         and '조건의 Asset.installed: 스키마 날짜 · 랩 DB에 든 값 날짜' in out and '물을 값($값): 글자로 넘어옵니다' in out),
        ('CREATE 두 번 — 노드는 유일 제약이 막는다', lambda f, s: put(f, 'load.cypher', load_text(s, node_verb='CREATE', rel_verb='CREATE')),
         [('constraints',), ('load',), ('load',)], lambda rc, out, s, *_:rc != 0 and 'already exists with label' in out and '바뀐 것은 없습니다' in out),
        ('관계만 CREATE로 두 번 — 관계가 한 벌 더', lambda f, s: put(f, 'load.cypher', load_text(s, rel_verb='CREATE')),
         [('constraints',), ('load',), ('load',)], lambda rc, out, s, *_:rc != 0 and s.get('grew') == [0, 109] and s['counts']['HAS_COMPONENT'] == [35, 70]),
        ('관계를 거꾸로 넣음', lambda f, s: put(f, 'load.cypher', load_text(s, reverse=('HAS_COMPONENT',))),
         [('constraints',), ('load',)], lambda rc, out, s, *_:rc != 0 and ['HAS_COMPONENT', 'Component', 'Asset', 35] in s.get('turned', [])),
        ('끝을 찾는 속성 이름이 달라 관계 0개', lambda f, s: put(f, 'load.cypher', load_text(s, rel_key={'MONITORED_BY': 'name'})),
         [('constraints',), ('load',)], lambda rc, out, s, *_:rc != 0 and s['counts']['MONITORED_BY'] == [39, 0]),
        ('모델에 없는 레이블', lambda f, s: put(f, 'load.cypher', load_text(s, label={'Asset': 'Equipment'})),
         [('constraints',), ('load',)], lambda rc, out, s, *_:rc != 0 and s.get('extra', {}).get('Equipment') == 4 and s['counts']['Asset'] == [4, 0]),
        ('설치일을 글자로 넣음 — 넣기 화면 ③', lambda f, s: put(f, 'load.cypher', load_text(s, dates=False)),
         [('constraints',), ('load',)], lambda rc, out, s, *_:rc != 0 and ['Asset', 'installed', '날짜', '글자 4'] in s.get('kinds', [])),
        ('설치일을 글자로 넣음 — 질문 4가 어긋남', lambda f, s: put(f, 'load.cypher', load_text(s, dates=False)),
         [('constraints',), ('load',), ('ask', '4')], lambda rc, out, s, *_:s['questions']['4']['verdict'] == '다름' and all(v['got'] == 0 for v in s['questions']['4']['values'])),
        ('질문 3의 방향 반대 — 0줄', lambda f, s: put(f, 'questions.cypher', questions_text(reversed_q3)),
         [('constraints',), ('load',), ('ask', '3')], lambda rc, out, s, *_:s['questions']['3']['verdict'] == '다름' and '0줄이면 쿼리의 화살표 방향' in out and 'USES_PART: Component → Part' in out),
        ('열 차례 다름', lambda f, s: put(f, 'questions.cypher', questions_text(swapped)),
         [('constraints',), ('load',), ('ask', '1')], lambda rc, out, s, *_:s['questions']['1']['verdict'] == '다름'),
        ('줄 수 다름(기대 답 한 줄 빠짐)', lambda f, s: put(f, 'expected.csv', expected_text(answers, edit=drop_one)),
         [('constraints',), ('load',), ('ask', '1')], lambda rc, out, s, *_:s['questions']['1']['verdict'] == '다름' and any(v['only_result'] for v in s['questions']['1']['values'])),
        ('기대 답 근거 틀림(지어낸 값)', lambda f, s: put(f, 'expected.csv', expected_text(answers, edit=fabricate)),
         [('constraints',), ('load',), ('ask', '2')], lambda rc, out, s, *_:s['questions']['2']['verdict'] == '다름' and any('「50」이 근거 줄' in p for p in s['questions']['2']['problems'])),
    ]


def order_cases(starter, work, db_state):
    """순서를 건너뛴 명령 — 할 일이나 파일:줄을 말하고 멈추는가."""
    out = {}
    f = copy(starter, work, 'order-no-db')
    put(f, 'constraints.cypher', constraints_text(schema_of(f)))
    rc, text, _, _ = run(f, 'constraints')
    out['랩 DB 전에 constraints'] = {'rc': rc, 'ok': rc != 0 and '먼저 python run.py db' in text, 'said': next((x for x in text.splitlines() if 'run.py db' in x), '')}
    f = copy(starter, work, 'order', db_state)
    rc, text, _, _ = run(f, 'ask')
    out['빈 질문 파일로 ask'] = {'rc': rc, 'ok': rc != 0 and '아직 비어 있습니다' in text}
    put(f, 'questions.cypher', 'MATCH (n) RETURN n;\n')
    rc, text, _, _ = run(f, 'ask')
    out['「// 질문」 머리 없는 쿼리'] = {'rc': rc, 'ok': rc != 0 and 'questions.cypher:2' in text and '「// 질문 번호」 줄이 없습니다' in text}
    put(f, 'load.cypher', 'MATCH (n) RETURN count(n);\n')
    rc, text, _, _ = run(f, 'load')
    out['모델의 줄을 받지 않는 넣는 쿼리'] = {'rc': rc, 'ok': rc != 0 and 'load.cypher:2' in text and '모델의 줄을 받지 않습니다' in text}
    put(f, 'load.cypher', 'MATCH (n) DETACH DELETE n;\n')
    rc, text, _, _ = run(f, 'load')
    out['노드를 모두 지우는 쿼리'] = {'rc': rc, 'ok': rc != 0 and '모두 지우는 쿼리는 이 랩에서 실행하지 않습니다' in text}
    f = copy(starter, work, 'order-no-db-clear')
    rc, text, _, _ = run(f, 'clear')
    out['랩 DB 전에 clear'] = {'rc': rc, 'ok': rc != 0 and '먼저 python run.py db' in text}
    return out


def browser_cases(starter, work, db, db_state, answers):
    """가이드가 Neo4j Browser에 치게 하는 쿼리(session2_graph_lab.browser_checks — 가이드와 같은 한 곳)를 같은 랩 DB에 돌려 가이드의 확인 값과 견준다(코딩랩 K-15).
    04단계: 제약을 건 뒤 CREATE 두 번 → 둘째만 막혀 노드 하나가 남고, 그 노드는 맞는 넣는 쿼리(MERGE)에 그대로 쓰여 「다 들어갔습니다」. 07단계: 넣은 뒤 쿼리 넷과 직접 고쳐 치는 둘."""
    import session2_graph_lab as GL
    f = copy(starter, work, 'browser', db_state)
    schema = schema_of(f)
    checks = GL.browser_checks(json.loads((f / 'data/model/graph.json').read_text(encoding='utf-8')))
    db.reset()
    put(f, 'constraints.cypher', constraints_text(schema))
    put(f, 'load.cypher', load_text(schema))
    run(f, 'constraints')
    out = {}
    db.query(checks['create'][0])
    try:
        db.query(checks['create'][0])
        second = ''
    except RuntimeError as e:
        second = str(e)
    words = checks['names']
    out['04 둘째 CREATE가 막힘'] = {'ok': f"already exists with label `{words['asset']}` and property `id` = '{words['one']}'" in second, 'said': second[:300]}
    left = db.query(checks['one_left'][0])
    out['04 남은 노드'] = {'ok': left == [[checks['one_left'][1]]], 'got': left}
    # 남은 노드 위에 MERGE 괄호에 속성까지 다 넣은 초안(가이드 05단계 「괄호에 식별자만」)을 돌리면 — 괄호가 남은 노드와 맞지 않아 새로 만들려다 유일 제약에 막히고 아무것도 바뀌지 않는다
    put(f, 'load.cypher', load_text(schema, whole=(words['asset'],)))
    rc, text, s, _ = run(f, 'load')
    out['04 남은 노드 위에 괄호에 속성까지 넣은 MERGE'] = {'ok': rc != 0 and 'already exists' in text and '바뀐 것은 없습니다' in text and db.query(checks['one_left'][0]) == [[1]],
                                                'said': next((x for x in text.splitlines() if 'already exists' in x), '')[:300]}
    put(f, 'load.cypher', load_text(schema))
    rc, text, s, _ = run(f, 'load')
    out['04 남은 노드 위에 넣기'] = {'ok': rc == 0 and s.get('after') == [90, 109] and s.get('grew') == [89, 109], 'grew': s.get('grew'), 'after': s.get('after')}
    for key in ('components', 'sensors', 'has', 'has_reversed'):
        got = db.query(checks[key][0])
        out[f'07 {key}'] = {'ok': got == [[checks[key][1]]], 'got': got, 'want': checks[key][1]}
    got = db.query(checks['installed'][0])
    out['07 installed'] = {'ok': [r[2] for r in got] == checks['installed'][1], 'got': [r[2] for r in got]}
    got = db.query(checks['path'][0])
    out['07 path'] = {'ok': len(got) > 0, 'rows': len(got)}
    return out


def damaged(starter, work):
    """검사기 손상(K-14 ②) — data/model/graph.json을 망가뜨리면 모델 읽기가 잡는가."""
    out = {}
    for name, edit, word in (('ID 중복', lambda g: g['nodes'].append(json.loads(json.dumps(g['nodes'][0]))), 'ID 중복'),
                             ('끝점 없음', lambda g: g['rels'][0].update(b='HYD-99:없는 것'), '시작 · 종료 노드 없음'),
                             ('관계 방향 뒤집음', lambda g: g['rels'][0].update(a=g['rels'][0]['b'], b=g['rels'][0]['a']), '관계 방향')):
        f = copy(starter, work, f'damaged-{len(out)}')
        path = f / 'data/model/graph.json'
        graph = json.loads(path.read_text(encoding='utf-8'))
        edit(graph)
        path.write_text(json.dumps(graph, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
        rc, text, _, _ = run(f)
        out[name] = {'rc': rc, 'caught': rc != 0 and word in text, 'said': next((x for x in text.splitlines() if word in x), '')[:300]}
    return out


def stuck(starter, work, db, db_state, answers):
    results = []
    for name, prepare, commands, check in stuck_cases(answers):
        f = copy(starter, work, 'stuck', db_state)
        schema = schema_of(f)
        db.reset()
        put(f, 'constraints.cypher', constraints_text(schema))
        put(f, 'load.cypher', load_text(schema))
        put(f, 'questions.cypher', questions_text(QUERIES))
        put(f, 'expected.csv', expected_text(answers))
        prepare(f, schema)
        rc, out, s, history = commands_run(f, schema, commands)
        try:
            ok = bool(check(rc, out, s, history))
        except (KeyError, TypeError, StopIteration, IndexError):
            ok = False
        results.append({'name': name, 'ok': ok, 'rc': rc, 'tail': out[-700:]})
    return results


def commands_run(f, schema, commands):
    """명령을 차례로 돌린다. 명령 자리에 함수가 있으면 그 자리에서 파일을 고친다(학생이 Codex와 고친 뒤 다시 실행하는 차례). → 마지막 (rc, 출력, summary)와 명령마다의 기록."""
    rc, out, s, history = 0, '', {}, []
    for args in commands:
        if callable(args):
            args(f, schema)
            continue
        rc, out, s, _ = run(f, *args)
        history.append((rc, out, s))
    return rc, out, s, history


def other_model(starter, work, db, db_state, answers):
    """06-2 제공 코드로 다른 표를 build해 output/ 두 파일을 data/model/에 덮어 넣고 같은 차례로 돈다."""
    import session2_design_lab as DL
    import session2_graph_lab as GL
    import build_session2_projects as B2
    design = work / 'design-other' / 'ontology-lab'
    if design.parent.exists():
        shutil.rmtree(design.parent)
    with __import__('contextlib').redirect_stdout(io.StringIO()):
        DL.build(design, B2.result_sources, B2.UTF8_RULE)
    GL.write_tables(design / 'app/features', OTHER_TABLES)
    rc, out, s, _ = run(design, 'build')
    if rc or not s.get('passed'):
        return {'ok': False, 'build': out[-1200:]}
    f = copy(starter, work, 'other-model', db_state)
    for name in ('schema.json', 'graph.json'):
        shutil.copyfile(design / 'output' / name, f / 'data/model' / name)
    rc_m, out_m, s_m, _ = run(f)
    ok, rec = correct(f, db, answers, OTHER_QUERIES)
    kinds = db.query('MATCH (g:Gauge) RETURN DISTINCT valueType(g.normal)')
    # 바꿔 넣은 학생이 가이드 04단계의 받은 모델 쿼리를 이름을 바꾸지 않고 친 실수 — 넣기 화면이 더 들어간 레이블을 짚고, clear → load로 돌아온다
    db.query("CREATE (:Asset {id: 'HYD-01'})")
    rc_x, _, s_x, _ = run(f, 'load')
    rc_c, _, s_c, _ = run(f, 'clear')
    rc_l, _, s_l, _ = run(f, 'load')
    recover = rc_x != 0 and 'Asset' in s_x.get('surplus', []) and rc_c == 0 and s_c.get('after') == [0, 0] and rc_l == 0 and not s_l.get('surplus')
    return {'ok': ok and rc_m == 0 and recover, 'model_view': s_m, 'steps': {k: {'rc': v['rc'], 'verdict': v['verdict']} for k, v in rec.items()},
            'normal_kind_in_db': kinds, 'kind_mismatch_on_screen': rec['load']['summary'].get('kinds', []),
            '받은 모델 이름으로 친 노드 → clear → load': {'ok': recover, 'surplus': s_x.get('surplus'), 'clear_after': s_c.get('after'), 'load_after': s_l.get('after')}}


def unit_base(starter, work, db, db_state, add_text=None, load=True):
    """실전반 끝 단계의 출발점 — 바탕 흐름을 마친 폴더(제약 · 맞는 넣기 · 질문 넷 · 네 대의 기대 답)에 더하는 쿼리를 적는다. add_text = 스키마 → 쿼리 글(없으면 맞는 MERGE 한 벌)."""
    f = copy(starter, work, 'unit', db_state)
    schema = schema_of(f)
    db.reset()
    put(f, 'constraints.cypher', constraints_text(schema))
    put(f, 'load.cypher', load_text(schema))
    put(f, 'questions.cypher', questions_text(QUERIES))
    put(f, 'expected.csv', expected_text(T.truth()))
    put(f, 'add_unit.cypher', (add_text or load_text)(schema))
    run(f, 'constraints')
    if load:
        run(f, 'load')
    return f, schema


def unit_fresh(folder):
    """조각에서 새로 생길 노드 수 {레이블: 수}와 이미 받은 모델에 있는 노드의 레이블 — 조각과 받은 모델에서 바로 센다(제공 코드를 거치지 않음)."""
    key = lambda n: (n['labels'][0], n['props']['id'])
    model = {key(n) for n in json.loads((folder / 'data/model/graph.json').read_text(encoding='utf-8'))['nodes']}
    piece = json.loads((folder / 'data' / DD.NEW_FOLDER / 'graph.json').read_text(encoding='utf-8'))
    fresh, kept = {}, set()
    for n in piece['nodes']:
        if key(n) in model:
            kept.add(n['labels'][0])
        else:
            fresh[n['labels'][0]] = fresh.get(n['labels'][0], 0) + 1
    rels = {}
    for r in piece['rels']:
        rels[r['type']] = rels.get(r['type'], 0) + 1
    return fresh, kept, rels


def unit_cases(starter, work, db, db_state):
    """실전반 — 돌아가는 랩 DB에 새 설비 조각을 더하고 기존 질문 · 새 질문을 묻는다. 맞는 한 벌과, 한 곳씩 바꾼 막힘."""
    four, five = T.truth(), T.truth(new_unit=True)
    out = {}
    f, schema = unit_base(starter, work, db, db_state)
    fresh, kept, rels = unit_fresh(f)
    rc, text, s, _ = run(f, 'add')
    counts = s.get('counts', {})
    grown = all(counts[n][2] == counts[n][0] + fresh.get(n, 0) for n in schema['classes']) and all(counts[n][2] == counts[n][0] + rels.get(n, 0) for n in schema['relations'])
    same = all(counts[n][2] == counts[n][0] for n in kept)
    rc2, _, s2, _ = run(f, 'add')
    rc_o, _, s_o, _ = run(f, 'ask')
    old = {n: q['verdict'] for n, q in s_o.get('questions', {}).items()}
    only = [x[0] for n in ('2', '3') for v in s_o['questions'][n]['values'] for x in v['only_result']] if s_o.get('questions') else []
    put(f, 'expected.csv', expected_text(five, numbers=(1, 2, 3, 4, 5)))
    put(f, 'questions.cypher', questions_text(QUERIES5))
    rc_a, _, s_a, _ = run(f, 'ask')
    verdicts = {n: q['verdict'] for n, q in s_a.get('questions', {}).items()}
    coupling = next((v['got'] for v in s_a.get('questions', {}).get('3', {}).get('values', []) if v['value'] == '커플링 탄성체'), None)
    out['맞는 더하기 → 기존 질문 · 새 질문'] = {
        'add': {'rc': rc, 'counts': counts, 'grew': s.get('grew'), 'attached': {k: len(v) for k, v in s.get('attached', {}).items()}},
        'add 다시': {'rc': rc2, 'grew': s2.get('grew'), 'attached': {k: len(v) for k, v in s2.get('attached', {}).items()}},
        '기대 답을 고치기 전': {'verdicts': old, '결과에만 있는 줄': only}, '다섯 질문': verdicts, '커플링 탄성체를 쓰는 줄': coupling,
        'ok': (rc == 0 and grown and same and {k: len(v) for k, v in s.get('attached', {}).items()} == DD.NEW_SIZE
               and rc2 == 0 and s2.get('grew') == [0, 0] and not any(s2.get('attached', {}).values())
               and old == {'1': '같음', '2': '다름', '3': '다름', '4': '같음'} and only and all(x.startswith(DD.NEW_UNIT['설비코드'] + ' | ') for x in only)
               and rc_a == 0 and verdicts == {str(n): '같음' for n in (1, 2, 3, 4, 5)} and coupling == 5)}
    # 이미 있는 노드(같은 모델 · 함께 쓰는 부품)를 CREATE로 — 유일 제약이 막고 랩 DB는 그대로, 고쳐 더하면 맞음
    f, schema = unit_base(starter, work, db, db_state, lambda s: load_text(s, node_verb='CREATE'))
    before = db.query('MATCH (n) RETURN count(n)')
    rc, text, s, _ = run(f, 'add')
    after = db.query('MATCH (n) RETURN count(n)')
    put(f, 'add_unit.cypher', load_text(schema))
    rc_f, _, s_f, _ = run(f, 'add')
    out['이미 있는 노드를 CREATE로 → 막힘 → 고쳐 더함'] = {'rc': rc, 'said': next((x for x in text.splitlines() if 'already exists' in x), '')[:300], 'fixed': rc_f,
                                              'ok': rc != 0 and 'already exists with label' in text and '바뀐 것은 없습니다' in text and before == after and rc_f == 0}
    # 관계를 CREATE로 두 번 — 두 번째에 더 들어간 것을 짚고, 고친 뒤 clear → load → add로 돌아온다
    f, schema = unit_base(starter, work, db, db_state, lambda s: load_text(s, rel_verb='CREATE'))
    rc1, _, _, _ = run(f, 'add')
    rc2, text2, s2, _ = run(f, 'add')
    put(f, 'add_unit.cypher', load_text(schema))
    rc_c, _, _, _ = run(f, 'clear')
    rc_l, _, _, _ = run(f, 'load')
    rc_a, _, s_a, _ = run(f, 'add')
    out['관계를 CREATE로 두 번 → 고치고 비운 뒤 다시 넣고 더함'] = {'second': {'rc': rc2, 'surplus': s2.get('surplus')}, 'ok': rc1 == 0 and rc2 != 0 and bool(s2.get('surplus'))
                                                     and 'python run.py clear' in text2 and rc_c == 0 and rc_l == 0 and rc_a == 0 and not s_a.get('surplus')}
    # 설치일을 날짜로 바꾸지 않고 더함 — 새 설비 하나만 글자로 들어가 자료형 짝이 다르다
    f, schema = unit_base(starter, work, db, db_state, lambda s: load_text(s, dates=False))
    rc, text, s, _ = run(f, 'add')
    out['설치일을 날짜로 바꾸지 않고 더함'] = {'rc': rc, 'kinds': s.get('kinds'), 'ok': rc != 0 and any(k[:2] == ['Asset', 'installed'] and '글자 1' in k[3] for k in s.get('kinds', []))}
    # 받은 모델을 넣기 전에 더함 — 할 일(load)을 말하고 멈춘다
    f, schema = unit_base(starter, work, db, db_state, load=False)
    rc, text, s, _ = run(f, 'add')
    out['받은 모델을 넣기 전에 더함'] = {'rc': rc, 'ok': rc != 0 and 'python run.py load로 받은 모델부터' in text and db.query('MATCH (n) RETURN count(n)') == [[0]]}
    # 새 질문 쿼리에 계통 조건이 빠짐 — 냉각이 아닌 구성 요소의 센서까지 나와 다름
    f, schema = unit_base(starter, work, db, db_state)
    run(f, 'add')
    loose = dict(QUERIES5)
    loose[5] = QUERIES5[5].replace(f" AND c.system = '{DD.NEW_GROUP}'", '')
    put(f, 'expected.csv', expected_text(five, numbers=(1, 2, 3, 4, 5)))
    put(f, 'questions.cypher', questions_text(loose))
    rc, text, s, _ = run(f, 'ask', '5')
    q5 = s.get('questions', {}).get('5', {})
    out['새 질문 쿼리에 계통 조건이 빠짐'] = {'verdict': q5.get('verdict'), 'ok': q5.get('verdict') == '다름' and any(v['only_result'] for v in q5.get('values', []))}
    return out


# ───────────── 자가시험 ─────────────
DISABLE = {'관계 방향 짝을 늘 맞음으로': ("'ok': a == [spec['from']] and b == [spec['to']]", "'ok': True", '관계를 거꾸로 넣음'),
           '자료형 짝을 늘 맞음으로': ("'kind_ok': all(STORED.get(raw(t)) == want_kind for t, _ in got)", "'kind_ok': True", '설치일을 글자로 넣음 — 넣기 화면 ③'),
           '근거 확인을 늘 통과로': ('def evidence(item, tables):\n', 'def evidence(item, tables):\n    return []\n', '기대 답 근거 틀림(지어낸 값)'),
           '개수 짝을 늘 같음으로': ("counts = [(name, want[name], have.get(name, 0)) for name in want]", "counts = [(name, want[name], want[name]) for name in want]", '끝을 찾는 속성 이름이 달라 관계 0개'),
           '더 들어간 것을 늘 없음으로': ("    return [n for n, want, have in counts if have > want]", "    return []\n    return [n for n, want, have in counts if have > want]",
                                   '관계만 CREATE로 두 번 → MERGE로 고치고 비운 뒤 다시 넣음'),
           '비우기가 지우지 않게': ("    run([('MATCH (n) DETACH DELETE n', {})])", "    pass", '관계를 거꾸로 넣음 → 고치고 비운 뒤 다시 넣음'),
           '0줄 카드의 조건 속성을 늘 없음으로': ("            if kind and kind != 'string' and (cls, prop, kind) not in out:", "            if False:",
                                         '질문 4를 날짜로 바꾸지 않고 견줌 — 0줄 카드에 조건 속성의 자료형')}


DISABLE_UNIT = {'받은 모델이 덜 들어갔어도 더하게': ('    if short:\n', '    if False:\n', '받은 모델을 넣기 전에 더함')}      # 실전반 actions.py 끝의 add


def selftest_unit(starter, work, db, db_state):
    out = {}
    for name, (old, new, case) in DISABLE_UNIT.items():
        lab = copy(starter, work, 'selftest-unit-lab')
        path = lab / 'app/utils/actions.py'
        body = path.read_text(encoding='utf-8')
        assert body.count(old) == 1, name
        path.write_text(body.replace(old, new), encoding='utf-8', newline='')
        out[name] = {'case': case, 'caught': not unit_cases(lab, work, db, db_state)[case]['ok']}
    return out


def selftest(starter, work, db, db_state, answers):
    out = {}
    cases = {c[0]: c for c in stuck_cases(answers)}
    for name, (old, new, case) in DISABLE.items():
        lab = copy(starter, work, 'selftest-lab')
        path = lab / 'app/utils/graphlab.py'
        body = path.read_text(encoding='utf-8')
        assert body.count(old) == 1, name
        path.write_text(body.replace(old, new), encoding='utf-8', newline='')
        _, prepare, commands, check = cases[case]
        f = copy(lab, work, 'selftest-run', db_state)
        schema = schema_of(f)
        db.reset()
        put(f, 'constraints.cypher', constraints_text(schema))
        put(f, 'load.cypher', load_text(schema))
        put(f, 'questions.cypher', questions_text(QUERIES))
        put(f, 'expected.csv', expected_text(answers))
        prepare(f, schema)
        rc, text, s, history = commands_run(f, schema, commands)
        try:
            still = bool(check(rc, text, s, history))
        except (KeyError, TypeError, StopIteration, IndexError):
            still = False
        out[name] = {'case': case, 'caught': not still}
    import lab_frame as F
    utf = copy(starter, work, 'selftest-utf8')
    body = (utf / 'run.py').read_text(encoding='utf-8')
    assert body.count(F.UTF8_OUT) == 1
    (utf / 'run.py').write_text(body.replace(F.UTF8_OUT, ''), encoding='utf-8', newline='')
    try:
        run(utf)
        caught = False
    except AssertionError:
        caught = True
    out['글자표 결함(UTF8_OUT 지움)'] = {'caught': caught}
    return out


# ───────────── 학생 폴더 경계 · 두 과정 차이 · ZIP ─────────────
def boundaries(starter):
    text = {p.relative_to(starter).as_posix(): p.read_text(encoding='utf-8', errors='replace') for p in starter.rglob('*') if p.is_file() and 'data/' not in p.relative_to(starter).as_posix()}
    grep = lambda pattern, names=None: sorted({f'{name}:{n}' for name, body in text.items() if names is None or name in names
                                               for n, line in enumerate(body.splitlines(), 1) if re.search(pattern, line)})
    shown = [n for n in text if n == 'AGENTS.md' or n.startswith('app/features/')]
    code = [n for n in text if n == 'run.py' or n.startswith('app/utils/')]
    return {'K-4 답 · 강사 자리': grep(r'reference|제작용|강사|정답|해결 로직'),
            'K-13 회 이름': grep(r'[0-9]+회([^차]|$)|[0-9]+일차|첫날'),
            '학생이 정할 것(MERGE · date( · 화살표)이 AGENTS.md · 빈 틀에': grep(r'MERGE|date\(|-\[:|\]->', shown),
            '제공 코드 · AGENTS.md · 빈 틀에 박힌 모델 이름': grep(r'\b(' + '|'.join(PROVIDED_NAMES) + r')\b', shown + code),
            'AGENTS.md 바이트': len((starter / 'AGENTS.md').read_bytes())}


def pair_diff(a, b):
    cmp = filecmp.dircmp(a, b, ignore=['__pycache__', 'output', '.lab_connection.json'])
    out = {'다른 파일': [], '한쪽에만': []}

    def walk(c, prefix=''):
        out['다른 파일'] += [prefix + x for x in c.diff_files]
        out['한쪽에만'] += [prefix + x for x in c.left_only + c.right_only]
        for name, sub in c.subdirs.items():
            walk(sub, prefix + name + '/')
    walk(cmp)
    allowed = {'AGENTS.md', 'run.py', 'app/utils/actions.py', 'app/features/add_unit.cypher', 'data/' + DD.NEW_FOLDER, 'data/model/schema.json', 'data/model/graph.json'}
    out['K-10(얹은 단계의 파일만 다름)'] = set(out['다른 파일'] + out['한쪽에만']) <= allowed and model_widened(a, b)
    return out


def model_widened(a, b):
    """두 과정의 받은 모델이 실전반 끝 단계에서 넓힌 속성 하나(session2_graph_lab.PRACTICAL_WIDEN)만 다른가 — 통합반 07의 모델은 그대로여야 한다."""
    import session2_graph_lab as GL
    load = lambda f, name: json.loads((f / 'data/model' / name).read_text(encoding='utf-8'))
    wide, plain = (b, a) if (b / 'app/features/add_unit.cypher').is_file() else (a, b)      # 실전반 폴더에만 더하는 쿼리 빈 틀이 있다
    (big, gl), (small, gs) = [(load(f, 'schema.json'), load(f, 'graph.json')) for f in (wide, plain)]
    prop = GL.PRACTICAL_WIDEN[2]
    cls = next(c for c, v in big['classes'].items() if prop in {**v['required'], **v['optional']})
    trimmed = json.loads(json.dumps(big))
    for part in ('required', 'optional', 'source'):
        trimmed['classes'][cls][part].pop(prop, None)
    nodes = [dict(n, props={k: v for k, v in n['props'].items() if not (n['labels'][0] == cls and k == prop)}) for n in gl['nodes']]
    return trimmed == small and dict(gl, nodes=nodes) == gs


def zip_start(archive, work):
    target = work / 'zip-start'
    if target.exists():
        shutil.rmtree(target)
    with zipfile.ZipFile(archive) as z:
        z.extractall(target)
    folder = next(p for p in target.iterdir() if p.is_dir())
    rc, out, s, _ = run(folder)
    return {'files': sum(1 for p in folder.rglob('*') if p.is_file()), 'rc': rc, 'ok': rc == 0 and s.get('classes') == 5, 'first_line': out.splitlines()[1] if len(out.splitlines()) > 1 else out}


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('starter', type=Path, help='새로 만든 graph-lab 폴더(--dest 사본)')
    parser.add_argument('--out', type=Path, required=True, help='판정 기록 폴더(작업 폴더 안)')
    parser.add_argument('--pair', type=Path, help='다른 과정의 graph-lab 폴더 — 두 폴더의 차이를 센다(코딩랩 K-10)')
    parser.add_argument('--zip', type=Path, help='학생 ZIP — 새 폴더에 풀어 첫 명령이 도는지')
    args = parser.parse_args()
    starter, out = args.starter.resolve(), args.out.resolve()
    schema = schema_of(starter)
    missing = [n for n in PROVIDED_NAMES if n not in schema['classes'] and n not in schema['relations']]
    if missing:
        raise SystemExit(f'제공 모델에 이 시험의 질문 쿼리가 쓰는 이름 {missing}이 없습니다 — session2_graph_lab.MODEL_TABLES를 바꿨으면 이 시험의 QUERIES · QUERIES5도 그 이름으로 바꿉니다.')
    if (starter / 'app/features/add_unit.cypher').is_file() and 'system' not in schema['classes']['Component']['required']:
        raise SystemExit('실전반 모델의 Component에 계통 속성 system이 없습니다 — session2_graph_lab.PRACTICAL_WIDEN의 이름을 바꿨으면 QUERIES5도 그 이름으로 바꿉니다.')
    work = out / 'work'
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    screens = out / 'screens'
    screens.mkdir(exist_ok=True)
    answers = T.truth()
    report = {'기대 답 줄 수': {n: {v: len(rows) for v, rows in by.items()} for n, by in answers.items()}}
    base = copy(starter, work, 'correct')
    rc, text, s, _ = run(base, 'db')
    if rc:
        raise SystemExit('랩 DB를 띄우지 못했습니다:\n' + text[-1500:])
    report['db'] = {'rc': rc, 'summary': s}
    shutil.copyfile(base / 'output/result.html', screens / 'result_db.html')
    db_state = base / '.lab_connection.json'
    db = LabDb(db_state)
    try:
        rc, text, s, _ = run(base)
        report['모델 보기'] = s
        ok, rec = correct(base, db, answers, QUERIES, screens)
        report['맞는 한 벌'] = {'ok': ok, **{k: {'rc': v['rc'], 'verdict': v['verdict']} for k, v in rec.items()},
                            '질문': {n: [(v['value'], v['expected'], v['got']) for v in q['values']] for n, q in rec['ask']['summary'].get('questions', {}).items()},
                            '다시 넣기의 늘어난 것': rec['load 다시']['summary'].get('grew')}
        report['순서를 건너뛴 명령'] = order_cases(starter, work, db_state)
        report['Browser 쿼리'] = browser_cases(starter, work, db, db_state, answers)
        report['막힘'] = stuck(starter, work, db, db_state, answers)
        report['06-2 학생 모델 바꿔 넣기'] = other_model(starter, work, db, db_state, answers)
        report['검사기 손상'] = damaged(starter, work)
        report['자가시험'] = selftest(starter, work, db, db_state, answers)
        practical = (starter / 'app/features/add_unit.cypher').is_file()
        if practical:
            report['실전반 끝 단계'] = unit_cases(starter, work, db, db_state)
            report['자가시험'] |= selftest_unit(starter, work, db, db_state)
    finally:
        report['랩 DB 지움'] = db.remove()
    report['학생 폴더 경계'] = boundaries(starter)
    if args.pair:
        report['두 과정 차이'] = pair_diff(starter, args.pair.resolve())
    if args.zip:
        report['ZIP 하나로 시작'] = zip_start(args.zip.resolve(), work)
    b = report['학생 폴더 경계']
    passed = {'맞는 한 벌': report['맞는 한 벌']['ok'],
              '순서를 건너뛴 명령': all(v['ok'] for v in report['순서를 건너뛴 명령'].values()),
              'Browser 쿼리': all(v['ok'] for v in report['Browser 쿼리'].values()),
              '막힘': all(r['ok'] for r in report['막힘']),
              '06-2 학생 모델 바꿔 넣기': report['06-2 학생 모델 바꿔 넣기']['ok'],
              '검사기 손상': all(v['caught'] for v in report['검사기 손상'].values()),
              '자가시험': all(v['caught'] for v in report['자가시험'].values()),
              '학생 폴더 경계': not any(b[k] for k in ('K-4 답 · 강사 자리', 'K-13 회 이름', '학생이 정할 것(MERGE · date( · 화살표)이 AGENTS.md · 빈 틀에', '제공 코드 · AGENTS.md · 빈 틀에 박힌 모델 이름')),
              '랩 DB 지움': report['랩 DB 지움']}
    if practical:
        passed['실전반 끝 단계'] = all(v['ok'] for v in report['실전반 끝 단계'].values())
    if args.pair:
        passed['두 과정 차이'] = report['두 과정 차이']['K-10(얹은 단계의 파일만 다름)']
    if args.zip:
        passed['ZIP 하나로 시작'] = report['ZIP 하나로 시작']['ok']
    report['통과'] = passed
    (out / 'session2_graph_design_trials.json').write_text(json.dumps(report, ensure_ascii=False, indent=2, default=sorted) + '\n', encoding='utf-8', newline='\n')
    shutil.rmtree(work, ignore_errors=True)
    print(json.dumps({'통과': passed, '막힘': {r['name']: r['ok'] for r in report['막힘']}, '자가시험': {k: v['caught'] for k, v in report['자가시험'].items()}}, ensure_ascii=False, indent=1))
    return 0 if all(passed.values()) else 1


if __name__ == '__main__':
    sys.exit(main())
