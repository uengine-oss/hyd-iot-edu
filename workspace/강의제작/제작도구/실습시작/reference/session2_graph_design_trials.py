"""통합반 · 실전반 2회차 그래프 랩(graph-lab) 강사 참조 시험 — 코딩랩 길 5 · K-14 ③. 실제 랩 DB(Neo4j 컨테이너)를 띄워 돌린다.

묻는 것(감독 출발 문서 3절 「남는 시험」):
1. 강사의 쿼리(유일 제약 · MERGE로 넣기 · 질문 넷, 실전반은 새 설비 더하기 · 질문 5)를 받은 모델의 이름으로 적어 학생 조건으로 돌리면
   랩 DB에 원자료만큼 들어가고(받은 모델대로 엮은 수와 같음), 다시 넣어도 늘지 않으며, 질문의 답이 원자료에서 따로 센 참값과 뜻이 같은가.
2. 넣을 때 오류를 바르게 알리나 — 같은 id의 Asset을 CREATE로 넣는 쿼리를 보내면 Neo4j의 유일 제약 오류가 그대로 나오고 그 쿼리에서 멈추는가.
   그리고 한글 주석이 ?로 바뀐 넣는 쿼리 파일은 「한글이 ?로 바뀌어 저장됐어요」를 그 파일:줄과 함께 내고, 랩 DB에 아무것도 보내지 않는가(12-08 감독 지시).
확인 화면은 따로 없으므로(감독 바로잡기 5), 개수 · 방향 · 자료형은 가이드가 Browser에 치게 하는 쿼리 그대로 랩 DB에 물어 본다.
끝나면 이 시험이 띄운 랩 DB 컨테이너를 익명 볼륨째 지운다.

python reference/session2_graph_design_trials.py --out 작업/<작업 폴더>/검사/<새 이름>
"""
from pathlib import Path
import argparse
import json
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import session2_graph_lab as GL      # noqa: E402
import session2_schema as SCHEMA      # noqa: E402
import session2_design_trials as T      # noqa: E402 — 참값(원자료에서 따로 센 답)과 견줄 꼴
from session2_project_trials import command      # noqa: E402

KINDS = {}      # 클래스.속성 → 자료형(강사의 표)
for line in (SCHEMA.PROPERTIES + SCHEMA.PRACTICAL).splitlines()[1:]:
    cls, prop, _, kind, *_ = line.split(',')
    KINDS[(cls, prop)] = kind


def table_rows(text):
    return [line.split(',') for line in text.splitlines()[1:] if line]


def constraints(practical):
    classes = [row[0] for row in table_rows(SCHEMA.tables(practical)['classes.csv'])]
    return ''.join(f'CREATE CONSTRAINT {c.lower()}_id IF NOT EXISTS FOR (n:{c}) REQUIRE n.id IS UNIQUE;\n' for c in classes)


def load(practical):
    """강사의 넣는 쿼리 — 클래스마다 MERGE(패턴에는 id만) + SET, 날짜는 date()로, 관계는 두 끝을 MATCH로 찾아 MERGE."""
    tables = SCHEMA.tables(practical)
    props = {}
    for cls, prop, *_ in table_rows(tables['properties.csv']):
        props.setdefault(cls, []).append(prop)
    out = ['// 클래스마다 MERGE로 넣고, 관계는 두 끝을 찾아 MERGE로 잇는다\n']      # Codex가 흔히 다는 한글 주석 — 아래 「한글이 ?로 바뀐 쿼리」가 이 줄을 깨뜨린다
    for cls, *_ in table_rows(tables['classes.csv']):
        sets = ', '.join(f'n.{p} = ' + (f'date(row.{p})' if KINDS[(cls, p)] == '날짜' else f'row.{p}') for p in props[cls])
        out.append(f'UNWIND ${cls} AS row\nMERGE (n:{cls} {{id: row.id}})\nSET {sets};\n')
    for name, start, end, *_ in table_rows(tables['relations.csv']):
        out.append(f'UNWIND ${name} AS row\nMATCH (a:{start} {{id: row.from_id}})\nMATCH (b:{end} {{id: row.to_id}})\nMERGE (a)-[:{name}]->(b);\n')
    return '\n'.join(out)


QUESTIONS = {
    1: 'MATCH (a:Asset {code: $v})-[:HAS_COMPONENT]->(c:Component)-[:HAS_SENSOR]->(s:Sensor) RETURN c.name, s.tag',
    2: 'MATCH (m:Model)<-[:HAS_MODEL]-(a:Asset)-[:HAS_COMPONENT]->(c:Component)-[:HAS_SENSOR]->(s:Sensor {measures: $v}) RETURN a.code, m.name, s.tag, s.normal, s.limit, s.limitType',
    3: 'MATCH (a:Asset)-[:HAS_COMPONENT]->(c:Component)-[:USES_PART]->(p:Part {name: $v}) RETURN a.code, c.name',
    4: 'MATCH (a:Asset)-[:HAS_COMPONENT]->(c:Component)-[:HAS_SENSOR]->(s:Sensor) WHERE a.installed < date($v) AND s.limit IS NOT NULL RETURN a.code, s.tag, s.limit, s.limitType',
    5: f"MATCH (a:Asset {{code: $v}})-[:HAS_COMPONENT]->(c:Component {{group: '{GL.DD.NEW_GROUP}'}})-[:HAS_SENSOR]->(s:Sensor) RETURN c.name, s.tag, s.measures",
}
VALUES = {1: ('HYD-01', 'HYD-04'), 2: ('유온', '토출 압력'), 3: ('커플링 탄성체', '펌프 축 씰 키트(고온형 FKM)'), 4: ('2020-01-01', '2021-01-01'), 5: GL.DD.NEW_VALUES}
COUNT = ('MATCH (n) WITH labels(n)[0] AS name, count(*) AS n RETURN name, n UNION ALL '
         'MATCH ()-[r]->() WITH type(r) AS name, count(*) AS n RETURN name, n')
BROWSER = {'구성 요소 수': 'MATCH (c:Component) RETURN count(c)', '설치일 값 종류': 'MATCH (a:Asset) RETURN DISTINCT valueType(a.installed)',
           '화살표 거꾸로': "MATCH (c:Component)-[:HAS_COMPONENT]->(a:Asset {code: 'HYD-01'}) RETURN c"}
BAD_LOAD = "UNWIND $Asset AS row\nCREATE (n:Asset {id: row.id})\nSET n.code = row.code;\n"

PROBE = '''import json, sys
from app.utils import graphlab as G
url = G.endpoint()
out = []
for query, params in json.loads(sys.argv[1]):
    result, error = G.send(url, query, params)
    out.append({'rows': [r['row'] for r in result['data']] if result else None, 'error': error})
print(json.dumps(out, ensure_ascii=True))
'''
MODEL_PROBE = '''import json
from app.utils import graphlab as G
schema, graph = G.model()
print(json.dumps({**{c: len(v) for c, v in graph.instances.items()}, **{r: len(v) for r, v in graph.links.items()}}, ensure_ascii=True))
'''


def ask(folder, pairs):
    """[(쿼리, 매개변수)] → [{rows, error}] — 랩 폴더의 제공 코드(graphlab.send)로 랩 DB에 묻는다."""
    return json.loads(command(folder, '-c', PROBE, json.dumps(pairs)).strip().splitlines()[-1])


def counts(folder):
    return {name: n for name, n in ask(folder, [(COUNT, {})])[0]['rows']}


def truth_with_new_unit(folder, out, practical):
    """참값 — 실전반 그래프 랩의 add는 data/ 표를 바꾸지 않으므로, 받은 표 뒤에 data/new_unit/의 줄을 이은 사본으로 센다."""
    copy = out / f'참값-{folder.parent.name}-{"새 설비 포함" if practical else "받은 표만"}'
    (copy / 'data').mkdir(parents=True)
    for path in (folder / 'data').glob('*.csv'):
        text = path.read_text(encoding='utf-8')
        extra = folder / 'data' / GL.DD.NEW_FOLDER / path.name
        if practical and extra.is_file():
            text = text.rstrip('\n') + '\n' + ''.join(extra.read_text(encoding='utf-8').splitlines(True)[1:])
        (copy / 'data' / path.name).write_text(text, encoding='utf-8', newline='\n')
    return T.truth(copy, practical)


def answers(folder, numbers):
    pairs = [(QUESTIONS[n], {'v': v}) for n in numbers for v in VALUES[n]]
    found = ask(folder, pairs)
    keys = [(n, v) for n in numbers for v in VALUES[n]]
    return {k: (sorted(T.key(['' if x is None else str(x) for x in row]) for row in f['rows']) if f['rows'] is not None else f['error']) for k, f in zip(keys, found)}


def container_of(folder):
    state = folder / '.lab_connection.json'
    return json.loads(state.read_text(encoding='utf-8')).get('container') if state.is_file() else None


def run_course(out, course):
    practical = course == '실전반'
    folder = out / course / 'graph-lab'
    GL.build(folder, course)
    record = {'과정': course, '폴더': str(folder)}
    try:
        record['모델 보기'] = command(folder, 'run.py', '--no-open').splitlines()[0]
        record['db'] = command(folder, 'run.py', 'db', '--no-open').splitlines()[-3:]
        (folder / 'app/features/constraints.cypher').write_text(constraints(practical), encoding='utf-8', newline='\n')
        (folder / 'app/features/load.cypher').write_text(load(practical), encoding='utf-8', newline='\n')
        record['constraints'] = command(folder, 'run.py', 'constraints', '--no-open').splitlines()[:8]
        record['load'] = command(folder, 'run.py', 'load', '--no-open').splitlines()[:14]
        built = json.loads(command(folder, '-c', MODEL_PROBE).strip().splitlines()[-1])
        first = counts(folder)
        record['받은 모델대로 엮은 수'] = built
        record['랩 DB에 든 수'] = first
        command(folder, 'run.py', 'load', '--no-open')
        record['다시 넣은 뒤 수'] = counts(folder)
        browser = ask(folder, [(q, {}) for q in BROWSER.values()])
        record['Browser 쿼리'] = {name: (f['rows'], f['error']) for name, f in zip(BROWSER, browser)}
        expect = truth_with_new_unit(folder, out, False)
        got = answers(folder, (1, 2, 3, 4))
        record['질문마다'] = {f'{k[0]} · {k[1]}': {'참값 줄': len(expect[k]), '꺼낸 줄': len(got[k]) if isinstance(got[k], list) else got[k], '뜻이 같음': got[k] == expect[k]}
                           for k in sorted(expect) if k[0] <= 4}
        good = folder / 'app/features/load.cypher'
        saved = good.read_text(encoding='utf-8')
        good.write_text(BAD_LOAD, encoding='utf-8', newline='\n')
        bad = command(folder, 'run.py', 'load', '--no-open', ok=False)
        good.write_text(saved, encoding='utf-8', newline='\n')
        record['CREATE로 넣기'] = [line for line in bad.splitlines() if 'Neo.' in line or '멈췄어요' in line][:3]
        good.write_text(T.PIPE.sub('?', saved), encoding='utf-8', newline='\n')      # Windows PowerShell이 파이프로 넘긴 것처럼 한글 주석이 ?로
        broken = command(folder, 'run.py', 'load', '--no-open', ok=False)
        good.write_text(saved, encoding='utf-8', newline='\n')
        record['한글이 ?로 바뀐 쿼리'] = [line.strip() for line in broken.splitlines() if T.BROKEN_KOREAN in line or 'load.cypher:1 — ' in line][:2]
        record['깨진 쿼리 뒤 수'] = counts(folder)
        ok = (built == first == record['다시 넣은 뒤 수'] == record['깨진 쿼리 뒤 수'] and all(v['뜻이 같음'] for v in record['질문마다'].values())
              and any(T.BROKEN_KOREAN in line for line in record['한글이 ?로 바뀐 쿼리'])
              and any('app/features/load.cypher:1 — ' in line for line in record['한글이 ?로 바뀐 쿼리'])
              and any('ConstraintValidationFailed' in line for line in record['CREATE로 넣기'])
              and record['Browser 쿼리']['구성 요소 수'][0] == [[built['Component']]] and record['Browser 쿼리']['설치일 값 종류'][0] == [['DATE NOT NULL']]
              and record['Browser 쿼리']['화살표 거꾸로'][0] == [])
        if practical:
            (folder / 'app/features/add_unit.cypher').write_text(load(True), encoding='utf-8', newline='\n')
            record['add'] = command(folder, 'run.py', 'add', '--no-open').splitlines()[:14]
            after = counts(folder)
            record['더한 뒤 늘어난 수'] = {k: after.get(k, 0) - first.get(k, 0) for k in sorted(set(after) | set(first))}
            expect = truth_with_new_unit(folder, out, True)
            got = answers(folder, (1, 2, 3, 4, 5))
            record['더한 뒤 질문마다'] = {f'{k[0]} · {k[1]}': {'참값 줄': len(expect[k]), '꺼낸 줄': len(got[k]) if isinstance(got[k], list) else got[k], '뜻이 같음': got[k] == expect[k]}
                                    for k in sorted(expect)}
            grown = record['더한 뒤 늘어난 수']
            ok = ok and all(v['뜻이 같음'] for v in record['더한 뒤 질문마다'].values()) and grown.get('Model') == 0 and grown.get('Part') == 0 \
                and (grown.get('Asset'), grown.get('Component'), grown.get('Sensor')) == (GL.DD.NEW_SIZE['equipment.csv'], GL.DD.NEW_SIZE['components.csv'], GL.DD.NEW_SIZE['sensors.csv'])
        record['통과'] = ok
    finally:
        name = container_of(folder)
        if name:
            subprocess.run(['docker', 'rm', '-f', '-v', name], capture_output=True)
            left = subprocess.run(['docker', 'ps', '-a', '--filter', f'name=^{name}$', '--format', '{{.Names}}'], capture_output=True, text=True).stdout.strip()
            record['컨테이너 지움'] = f'{name} — ' + ('남아 있음' if left else '지움(익명 볼륨째)')
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--course', choices=['통합반', '실전반'], action='append', help='한 과정만(여러 번 줄 수 있음) — 없으면 둘 다')
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists():
        raise SystemExit(f'{out}: 이미 있습니다.')
    report = [run_course(out, c) for c in (args.course or ['통합반', '실전반'])]
    (out / 'result.json').write_text(json.dumps(report, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    for r in report:
        print(f"{'통과' if r.get('통과') else '불일치'} — {r['과정']}: 넣은 수 {r.get('랩 DB에 든 수')} · 다시 넣은 뒤 {r.get('다시 넣은 뒤 수') == r.get('랩 DB에 든 수')} · "
              f"CREATE {r.get('CREATE로 넣기')} · 한글 깨짐 {r.get('한글이 ?로 바뀐 쿼리')} · {r.get('컨테이너 지움')}")
        for part in ('질문마다', '더한 뒤 질문마다'):
            if part in r:
                print(f'    {part}: ' + ', '.join(f"{k} {v['꺼낸 줄']}/{v['참값 줄']}" for k, v in r[part].items()))
        if '더한 뒤 늘어난 수' in r:
            print(f"    더한 뒤 늘어난 수: {r['더한 뒤 늘어난 수']}")
    print(out / 'result.json')
    if not all(r.get('통과') for r in report):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
