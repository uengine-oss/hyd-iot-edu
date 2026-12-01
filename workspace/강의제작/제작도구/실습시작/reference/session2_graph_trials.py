"""통합02 그래프 랩(실습 랩 규모)의 강사 참조 시험 — 실제 별도 랩 DB에서 적재 · 조회 · 수정본 갈래 · 재실행을 판정한다. AI 호출과 촬영을 하지 않는다.

판정: 제공 모델이 생성 정답 구조와 같다. 적재한 그래프가 모델 파일과 같고 다시 적재해도 같다. 조회 셋의 답이 기대 답(제공 모델과 원자료에서)과 같다.
수정본 갈래 남김 · 삭제마다 이름이 바뀐 설비가 같은 식별자로 남고, 불용 설비가 그 갈래대로 남거나 그 설비에만 딸린 대상과 함께 사라지며(남은 설비의 대상 수는 그대로),
한 번 더 반영해도 바뀌지 않는다. 두 갈래의 사용 설비 조회 답이 실제로 다르다. 빈 결정이면 수정본 반영이 그 줄을 짚고 멈춘다.
이 시험이 만든 랩 DB 컨테이너는 라벨을 다시 확인한 뒤 지운다.
사용: python reference/session2_graph_trials.py <graph-lab 폴더>
"""
from contextlib import contextmanager
from pathlib import Path
import argparse
import copy
import json
import re
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import build_labs as B
import data_session2 as D
import session2_answers as A
import session2_project as P
import verify_reference as V
from lab_package import ROOT
from reference.session2_project_trials import command, put, student_condition_selftest, model_answers


def schema_in_use(folder):
    """그 폴더가 지금 쓰는 모델의 스키마 — 내 모델(app/features/model)이 있으면 그것, 없으면 제공 모델."""
    mine = folder / 'app/features/model/schema.json'
    return json.loads((mine if mine.is_file() else folder / 'data/model/schema.json').read_text(encoding='utf-8'))


def fill(folder, change='남김'):
    """강사 참조 답을 빈 틀에 넣는다 — 쿼리는 지금 쓰는 모델의 스키마에서 이름 · 식별자 틀을 읽어 만든다(내 모델이어도 같은 길)."""
    schema = schema_in_use(folder)
    put(folder, {A.CONSTRAINT_FILE: A.constraint_answer(schema), '결과/load.cypher': A.load_student_answer(schema),
                 '결과/update.cypher': A.update_integrated(change, schema),
                 '결과/query.cypher': A.query_text([A.query_integrated(schema)[n] for n in (1, 2, 3)]),
                 '결과/스키마_추가.csv': A.addition_answer(change),
                 '결과/정한_것.csv': B.chosen_text(B.graph_chosen('통합반')[change])}, True)
    expectation(folder)


def finish(folder, change):
    """수정본을 반영한 뒤의 참조 답 — 기대 답을 반영 뒤의 답으로 고치고, 센서를 상태로 남기는 갈래는 질문 1이 센서의 상태도 돌려주게 한다."""
    expectation(folder, after=change)
    put(folder, {'결과/query.cypher': A.query_text([A.query_integrated(schema_in_use(folder), status=change == '남김')[n] for n in (1, 2, 3)])}, True)


def expectation(folder, after=None):
    """기대 답 표. 질문 1은 결과 줄마다 짝을 견준다 — 구성 요소와 센서 태그 · 센서 태그와 물리량(제공 모델에서), 센서 태그와 한계(원자료 센서 목록에서, 한계가 없는 센서는 「없음」).
    after = 수정본을 반영한 갈래(남김 · 삭제)면 불용 설비 · 목록에서 빠진 센서가 걸린 줄을 수정본 줄에서 다시 정하고(제공 모델이 아니라 D.changes에서), 새로 등록된 표기로 물은 줄을 더한다.
    남김 갈래는 질문 1에 센서 태그와 상태의 짝 줄(떼어 낸 센서만 「떼어 냄」)을 더한다."""
    import csv, io
    graph = json.loads((folder / 'data/model/graph.json').read_text(encoding='utf-8'))
    rows = [r for r in B.graph_expect_rows('통합반', graph) if not (r[0] == '1' and r[2] == 'tag')]
    asked = B.GRAPH_ASK['sensors']
    raw = [r for r in csv.DictReader(io.StringIO((folder / 'data/sensors.csv').read_text(encoding='utf-8-sig'))) if r['설비코드'] == asked]
    code, tag, _ = D.LAB_SENSOR_REMOVED
    if after == '삭제' and code == asked:
        raw = [r for r in raw if r['태그'] != tag]
    kept = {r['태그'] for r in raw}
    props = {n['props']['id']: n['props'] for n in graph['nodes']}
    seat = {r['b']: r['a'] for r in graph['rels'] if r['type'] == 'MONITORED_BY'}
    owner = {r['b']: r['a'] for r in graph['rels'] if r['type'] == 'HAS_COMPONENT'}
    measures = {r['a']: r['b'] for r in graph['rels'] if r['type'] == 'OBSERVES'}
    mine = sorted((s for s in seat if owner[seat[s]] == asked and props[s]['tag'] in kept), key=lambda s: props[s]['tag'])
    assert {props[s]['tag'] for s in mine} == kept, (kept, mine)
    where = '입력/자료/센서_목록.csv'
    rows[0:0] = [['1', asked, 'component+tag', ' · '.join(f"{props[seat[s]]['name']}={props[s]['tag']}" for s in mine), where + ' 붙은곳 · 태그 칸'],
                 ['1', asked, 'tag+quantity', ' · '.join(f"{props[s]['tag']}={props[measures[s]]['name']}" for s in mine), where + ' 태그 · 재는것 칸 · 입력/schema.json'],
                 ['1', asked, 'tag+limit', ' · '.join(f"{r['태그']}={r['한계'] or '없음'}" for r in raw), where + ' 태그 · 한계 칸']]
    if after == '남김':
        rows.insert(3, ['1', asked, 'tag+status', ' · '.join(f"{r['태그']}={A.SENSOR_KEPT if (code, tag) == (asked, r['태그']) else '없음'}" for r in raw),
                        f'입력/자료_변경분/{D.CHANGE_DATE}_수정본/센서_변경.csv:3'])
    if after:
        retired, status = D.LAB_RETIRED
        where = B.retired_change_line()
        for row in rows:
            if row[0] != '3' or row[2] not in ('status', 'asset'):
                continue
            parts = V.code_to_parts(row[1])           # 물은 품번 · 표기가 가리키는 사내 품번 — 그 부품을 쓰는 설비는 정답 구조(TRUTH)에서 센다
            assets = sorted(a for a, t in D.TRUTH['assets'].items() if set(parts) & set(t['components'].values()))
            if retired not in assets:
                continue                               # 불용 결정 설비가 쓰지 않는 부품의 줄은 수정본으로 바뀌지 않는다
            kept = [a for a in assets if not (after == '삭제' and a == retired)]
            row[3] = (' · '.join((status if a == retired else '가동') for a in kept) if row[2] == 'status' else ' · '.join(kept)) or '없음'   # 쓰던 설비가 모두 지워진 부품은 조회 한 줄의 빈 칸
            row[4] += ' · ' + where
        part, alias = D.LAB_ALIAS_ADDED[:2]            # 새로 등록된 표기로 물어도 같은 부품의 사용 설비가 나온다
        users = sorted(a for a, t in D.TRUTH['assets'].items() if part in t['components'].values() and not (after == '삭제' and a == retired))
        rows.append(['3', alias, 'asset', ' · '.join(users), f'입력/자료_변경분/{D.CHANGE_DATE}_수정본/품번_교차표_변경.csv:2 · 입력/자료/구성요소_목록.csv 교체부품 칸'])
    put(folder, {'결과/기대_답.csv': B.graph_expect_text(rows, '통합반')}, True)


def docker(*args):
    result = subprocess.run(['docker', *args], capture_output=True, text=True, encoding='utf-8')
    if result.returncode:
        raise RuntimeError(result.stderr)
    return result.stdout.strip()


@contextmanager
def instance(folder):
    """이 시험이 새 폴더에서 만든 컨테이너만 라벨을 재확인한 뒤 정리한다."""
    state_path = folder / '.lab_connection.json'
    if state_path.exists():
        raise ValueError('기존 DB 연결이 있는 폴더를 시험하지 않습니다.')
    try:
        command(folder, 'run.py', 'db', '--no-open')
        yield json.loads(state_path.read_text(encoding='utf-8'))
    finally:
        if state_path.exists():
            state = json.loads(state_path.read_text(encoding='utf-8'))
            info = json.loads(docker('inspect', state['container']))[0]
            assert state['container'] == 'hyd-student-' + state['id']
            assert info['Config']['Labels']['hyd.practice.id'] == state['id']
            docker('rm', '-f', '-v', state['container'])
            assert not docker('ps', '-a', '-q', '--filter', 'name=^/' + state['container'] + '$')
            state_path.unlink()


def result(folder, action):
    command(folder, 'run.py', action, '--no-open')
    return json.loads((folder / 'output/result.json').read_text(encoding='utf-8'))['blocks']


def equal_answers(blocks):
    compare = [b for b in blocks if b['kind'] == 'compare']
    assert compare and all(r['state'] == '같음' for b in compare for r in b['rows']), compare
    return {r['key']: r['cells'][0][1] for b in compare for r in b['rows']}


def normalized(graph):
    return sorted(json.dumps(item, ensure_ascii=False, sort_keys=True) for item in graph['nodes']), sorted(json.dumps(item, ensure_ascii=False, sort_keys=True) for item in graph['rels'])


def per_asset(graph):
    """설비마다 딸린 구성 요소 · 센서 · 실물 수(수정본 반영 뒤 원자료와 다시 세는 값)."""
    label = {n['props']['id']: n['labels'][0] for n in graph['nodes']}
    owner = {r['b']: r['a'] for r in graph['rels'] if r['type'] == 'HAS_COMPONENT'}
    out = {a: {'Component': 0, 'Sensor': 0, 'Unit': 0} for a, l in label.items() if l == 'Asset'}
    for c, a in owner.items():
        out[a]['Component'] += 1
    for r in graph['rels']:
        if r['type'] in ('MONITORED_BY', 'INSTALLED_UNIT') and r['a'] in owner:
            out[owner[r['a']]][label[r['b']]] += 1
    return out


def http(folder, statement):
    """시험이 랩 DB에 직접 보내는 쿼리(제공 코드 밖 — 겹친 노드를 일부러 만들고 지우거나 개수를 따로 세는 데만 쓴다)."""
    import urllib.request
    state = json.loads((folder / '.lab_connection.json').read_text(encoding='utf-8'))
    body = json.dumps({'statements': [{'statement': statement}]}).encode()
    with urllib.request.urlopen(urllib.request.Request(state['http'] + '/db/neo4j/tx/commit', body, {'Content-Type': 'application/json'}), timeout=60) as r:
        data = json.loads(r.read())
    assert not data['errors'], data['errors']
    return [x['row'] for x in data['results'][0]['data']]


def walk_view(folder, action):
    """질문 화면의 「쿼리가 따라간 길」 그림마다 (노드 식별자, 관계, 관계 표시)."""
    return {b['title']: (sorted(n['id'] for n in b['nodes']), sorted((l['text'], l['a'], l['b']) for l in b['links']), sorted({l['mark'] for l in b['links']}))
            for b in result(folder, action) if b['kind'] == 'graph' and b['title'].startswith('쿼리가 따라간 길')}


def walk_trials(folder, graph):
    """질문 화면의 「쿼리가 따라간 길」(리허설 v55 막힘 1) — 쿼리의 패턴이 랩 DB에서 실제로 지난 노드 · 관계만 그리고(쓰지 않은 관계 · 다른 설비의 같은 이름 대상을 칠하지 않는다),
    결과 열을 식별자 대신 이름으로 돌려줘도 세 질문 모두 같은 길이며, 읽지 못하는 쿼리는 그림 없이 까닭을 말한다."""
    import csv, io, re
    query = folder / 'app/features/query.cypher'
    kept = query.read_bytes()
    text = kept.decode('utf-8')
    first = {a: walk_view(folder, a) for a in ('sensors', 'parts', 'usage')}
    assert all(first.values()), first
    rows = [r for r in csv.DictReader(io.StringIO('\n'.join(x for x in (folder / 'app/features/expected.csv').read_text(encoding='utf-8-sig').splitlines() if not x.startswith('#'))))]
    asked = next(r['물을_값'] for r in rows if r['질문'] == '1')
    rels = graph['rels']
    comps = {r['b'] for r in rels if r['type'] == 'HAS_COMPONENT' and r['a'] == asked}
    seen = [('MONITORED_BY', r['a'], r['b']) for r in rels if r['type'] == 'MONITORED_BY' and r['a'] in comps]
    q1 = text[text.index('// 질문 1'):text.index(';', text.index('// 질문 1'))]
    if 'OBSERVES' in q1:
        seen += [('OBSERVES', r['a'], r['b']) for r in rels if r['type'] == 'OBSERVES' and r['a'] in {b for _, _, b in seen}]
    want = sorted(seen + [('HAS_COMPONENT', asked, c) for c in {a for t, a, _ in seen if t == 'MONITORED_BY'}])      # 생성 모델에서 따로 센 질문 1의 길
    (nodes, links, marks), = first['sensors'].values()
    assert links == want and marks == ['hit'] and nodes == sorted({asked} | {x for _, a, b in want for x in (a, b)}), (links[:5], want[:5])
    assert not any(t == 'USES_PART' for t, _, _ in links)
    renamed, count = re.subn(r'\b([ac])\.(name|code) AS (\w+)', r'\1.id AS \3', text)      # 결과 열을 이름 · 설비 코드 대신 식별자로
    assert count >= 3, count
    query.write_text(renamed, encoding='utf-8', newline='\n')
    again = {a: walk_view(folder, a) for a in ('sensors', 'parts', 'usage')}
    assert again == first, '결과 열의 꼴을 바꾸니 따라간 길이 달라졌다'
    body = q1.split('\n', 1)[1]
    query.write_text(text.replace(q1, q1 + '\nUNION\n' + body), encoding='utf-8', newline='\n')
    blocks = result(folder, 'sensors')
    assert not [b for b in blocks if b['kind'] == 'graph'], '읽지 못하는 쿼리에 그림을 그렸다'
    said = [c for b in blocks if b['kind'] == 'cards' for c in b['items'] if c['title'] == '이 쿼리에서 길을 읽지 못했습니다']
    assert said and 'UNION' in said[0]['text'], said
    equal_answers(blocks)
    query.write_bytes(kept)
    return [{'walked_path': 'sensors · parts · usage', 'only_pattern_relations': True, 'same_when_columns_are_names': True, 'unreadable_query_says_why': True}]


def walk_shapes(folder, graph):
    """「쿼리가 따라간 길」이 쿼리를 어떤 꼴로 써도 사실인가(두 반이 같이 쓴다) — 부품에서 설비를 찾는 질문 3을 여러 꼴(WITH로 묶기 · OPTIONAL MATCH · OR · CASE · 줄 끝 주석 · 걸러지는 조건)로 써서 실제로 돌리고,
    꼴마다 그림의 노드 · 관계와 쿼리 결과의 설비가 넣은 모델에서 따로 센 길과 같은지, 「맞는 노드 없음」은 정말 맞는 부품이 없을 때만 나오는지 본다.
    부탁 시험 07 4차: 학생 역 Codex가 쓴 아래 첫 쿼리에 5줄이 나왔는데 화면은 「맞는 노드 없음」이라고 했다(WITH가 길을 버림)."""
    import csv, io
    query, expected = folder / 'app/features/query.cypher', folder / 'app/features/expected.csv'
    kept = query.read_bytes(), expected.read_bytes()
    props, kind = {n['props']['id']: n['props'] for n in graph['nodes']}, {n['props']['id']: n['labels'][0] for n in graph['nodes']}
    ends = lambda t, b: [r['a'] for r in graph['rels'] if r['type'] == t and r['b'] == b]
    roads = {}      # 부품 → [(설비, 구성 요소)]
    for part in (i for i, k in kind.items() if k == 'Part'):
        roads[part] = [(a, c) for c in ends('USES_PART', part) for a in ends('HAS_COMPONENT', c)]
    part = max((i for i in roads if props[i].get('other_codes')), key=lambda i: (len({a for a, _ in roads[i]}), i))
    asks = {props[part]['part_no']: part, props[part]['other_codes'][0]: part, 'NO-SUCH-PART': None}
    assert len({a for a, _ in roads[part]}) >= 3, (part, roads[part])
    way, cond, out = '(a:Asset)-[:HAS_COMPONENT]->(c:Component)-[:USES_PART]->(p:Part)', '(p.part_no = $part_no OR $part_no IN coalesce(p.other_codes, []))', 'RETURN DISTINCT a.code AS 설비'
    back = '(p)<-[:USES_PART]-(c:Component)<-[:HAS_COMPONENT]-(a:Asset)'
    every, first_two, nothing = (lambda xs: xs), (lambda xs: xs[:2]), (lambda xs: [])
    shapes = {      # 꼴 → (쿼리, 끝까지 남는 설비)
        'collect-count-unwind-case': (f"OPTIONAL MATCH (p:Part) WHERE p.part_no = $part_no OR $part_no IN coalesce(p.other_codes, []) OPTIONAL MATCH {back} WITH collect(DISTINCT {{asset: a.code, status: a.status}}) AS assets, count(DISTINCT p) AS parts "
                                      "UNWIND CASE WHEN parts = 0 THEN [null] ELSE assets END AS x RETURN x.asset AS 설비, CASE WHEN parts = 0 THEN '원자료에 없는 품번' ELSE null END AS 설명", every),
        'optional-match-case-in-return': (f"OPTIONAL MATCH (p:Part) WHERE {cond} OPTIONAL MATCH {back} RETURN DISTINCT a.code AS 설비, CASE WHEN p IS NULL THEN '원자료에 없는 품번' END AS 설명", every),
        'with-distinct': (f'MATCH {way} WHERE {cond} WITH DISTINCT a {out}', every),
        'with-filter-then-match': (f'MATCH (p:Part) WITH p WHERE {cond} MATCH {back} {out}', every),
        'grouped-twice': (f'MATCH {way} WHERE {cond} WITH a, p, count(c) AS n WITH p, collect(DISTINCT a) AS assets UNWIND assets AS a {out}', every),
        'group-condition-on-anonymous-pattern': ('MATCH (a:Asset)-[:HAS_COMPONENT]->(:Component)-[:USES_PART]->(p:Part) WITH p, count(*) AS n, collect(DISTINCT a) AS assets '
                                                f'WHERE n >= {len(roads[part])} AND {cond} UNWIND assets AS a {out}', every),
        'case-in-with': (f"MATCH {way} WHERE {cond} WITH a, CASE WHEN p.part_no = $part_no THEN '사내 품번' ELSE '다른 표기' END AS how {out}", every),
        'own-path-name': (f'MATCH road = {way} WHERE {cond} WITH a, length(road) AS n {out}', every),
        'starts-with': (f"MATCH {way} WHERE {cond} AND p.part_no STARTS WITH 'P' WITH a, p {out}", every),
        'comment-after-pattern': (f'MATCH {way} // 설비에서 부품까지\nWHERE {cond} // 품번이나 다른 표기\nWITH a // 설비만\n{out}', every),
        'order-limit': (f'MATCH {way} WHERE {cond} WITH DISTINCT a ORDER BY a.code LIMIT 2 {out}', first_two),
        'group-condition-drops-all': (f'MATCH {way} WHERE {cond} WITH a, count(c) AS n WHERE n > 999 {out}', nothing),
        'empty-unwind': (f'MATCH (p:Part) WHERE {cond} WITH p UNWIND [] AS x RETURN x AS 설비', nothing),
    }
    records = []
    try:
        text = kept[1].decode('utf-8').splitlines()
        rows = [x for x in text if x.startswith('#') or next(csv.reader(io.StringIO(x)), [''])[0] != '3']
        expected.write_text('\n'.join(rows + [f'3,{a},설비,x,x' for a in asks]) + '\n', encoding='utf-8', newline='\n')
        head = kept[0].decode('utf-8')
        head = head[:head.index('// 질문 3')]
        for name, (cypher, left) in shapes.items():
            query.write_text(head + '// 질문 3\n' + cypher + ';\n', encoding='utf-8', newline='\n')
            blocks = result(folder, 'usage')
            for asked, found in asks.items():
                assets = left(sorted({props[a]['code'] for a, _ in roads[found]})) if found else []
                road = [(a, c) for a, c in roads[found] if props[a]['code'] in assets] if found else []
                want = sorted({('HAS_COMPONENT', a, c) for a, c in road} | {('USES_PART', c, found) for _, c in road})
                table = next(b for b in blocks if b['kind'] == 'table' and f'물은 값 「{asked}」' in b['title'])
                got = sorted(x for x in (r[table['columns'].index('설비')] for r in table['rows']) if x in {p.get('code') for p in props.values()})
                assert got == assets, (name, asked, '쿼리 결과의 설비', got, assets)
                shown = next(b for b in blocks if b.get('title', '').startswith('쿼리가 따라간 길') and f'「{asked}」' in b['title'])
                if want:
                    assert shown['kind'] == 'graph', (name, asked, f'결과 {len(got)}줄인데 화면은', shown['items'][0])
                    links = sorted((l['text'], l['a'], l['b']) for l in shown['links'])
                    assert links == want and {n['id'] for n in shown['nodes']} == {x for _, a, b in want for x in (a, b)}, (name, asked, '그림의 길', len(links), len(want))
                else:
                    assert shown['kind'] == 'cards', (name, asked, '남은 길이 없는데 그림을 그림', [n['id'] for n in shown['nodes']][:5])
                    none = shown['items'][0]['badge'] == '맞는 노드 없음'
                    filtered = name in ('with-filter-then-match', 'group-condition-on-anonymous-pattern')      # 물은 값과 상관없이 부품을 다 맞춘 뒤 WITH에서 거르는 꼴 — 앞의 MATCH에는 맞는 노드가 있다
                    assert none == (found is None and not filtered), (name, asked, '맞는 부품이 있는데 「맞는 노드 없음」이거나 그 반대', shown['items'][0])
        records.append({'walk_shapes': sorted(shapes), 'asked': list(asks), 'road_nodes_rels_equal_model': True, 'says_no_match_only_when_none': True})
    finally:
        query.write_bytes(kept[0])
        expected.write_bytes(kept[1])
    return records


def constraint_view(folder):
    blocks = result(folder, 'constraints')
    table = next(b for b in blocks if b['kind'] == 'table' and b['title'].startswith('종류마다'))
    return {row[0]: row for row in table['rows']}, blocks


def constraint_trials(folder, graph, empty='실행할 쿼리가 없습니다', convert=P.convert):
    """유일 제약 걸음(빈 랩 DB에서) — 빈 틀 · 제약이 아닌 쿼리는 멈추고, 건 종류만 DB가 거절하며, 시험이 데이터를 남기지 않고, 다시 걸어도 되고,
    제약이 걸린 뒤 CREATE로 넣는 쿼리는 두 번째 실행에서 DB가 거절한다."""
    out = []
    path = folder / 'app/features/constraints.cypher'
    answer = path.read_text(encoding='utf-8')
    schema = json.loads((folder / 'data/model/schema.json').read_text(encoding='utf-8'))
    labels = sorted(schema['classes'])
    assert sorted({n['labels'][0] for n in graph['nodes']}) == labels, '제공 모델의 종류와 인스턴스의 레이블이 다름'
    count = lambda: http(folder, 'MATCH (n) RETURN count(n)')[0][0]
    constraints = lambda: http(folder, 'SHOW CONSTRAINTS YIELD name RETURN count(*)')[0][0]
    path.write_text(convert(A.CONSTRAINT_BLANK), encoding='utf-8', newline='\n')
    assert empty in command(folder, 'run.py', 'constraints', '--no-open', ok=False)
    path.write_text(answer + "CREATE (:Asset {id: 'X'});\n", encoding='utf-8', newline='\n')
    stopped = command(folder, 'run.py', 'constraints', '--no-open', ok=False)
    assert f'constraints.cypher:{len(labels) + 2}: 이 파일에는 제약을 거는 쿼리' in stopped, stopped[-400:]
    assert count() == 0 and constraints() == 0, '멈춘 실행이 랩 DB를 바꿈'
    out.append({'constraints': 'blank-and-non-constraint-query', 'stopped': True, 'db_untouched': True})
    # 한 종류를 빼고 걸면: 그 종류만 「없음」 · 「받아 줌」이고, 시험한 노드는 남지 않는다
    missing = 'Part'
    lines = answer.splitlines(keepends=True)
    assert sum(f'(n:{missing})' in x for x in lines) == 1
    path.write_text(''.join(x for x in lines if f'(n:{missing})' not in x), encoding='utf-8', newline='\n')
    rows, _ = constraint_view(folder)
    assert sorted(rows) == labels
    assert rows[missing][2] == '없음' and rows[missing][4].startswith('받아 줌'), rows[missing]
    assert all(rows[l][2] != '없음' and rows[l][4].startswith('거절') and 'already exists' in rows[l][4] for l in labels if l != missing), rows
    assert count() == 0, '유일 제약 시험이 노드를 남김'
    out.append({'constraints': 'one-class-left-out', 'unconstrained_accepts_twice': missing, 'others_rejected': len(labels) - 1, 'nodes_left': 0})
    path.write_text(answer, encoding='utf-8', newline='\n')
    rows, blocks = constraint_view(folder)
    assert all(rows[l][2] != '없음' and rows[l][4].startswith('거절') for l in labels), rows
    shown = next(b for b in blocks if b['kind'] == 'table' and 'SHOW CONSTRAINTS' in b['title'])
    assert len(shown['rows']) == len(labels) == constraints()
    again, _ = constraint_view(folder)       # 다시 걸어도 같다(IF NOT EXISTS)
    assert again == rows and count() == 0
    out.append({'constraints': 'all-classes', 'unique_constraints': len(labels), 'rejected': len(labels), 'rerun_same': True, 'nodes_left': 0})
    # 유일 제약이 걸린 뒤: MERGE 대신 CREATE로 넣는 쿼리는 처음에는 들어가고, 다시 넣으면 DB가 거절해 오류로 멈추며 개수는 그대로다(이론 57장)
    load = folder / 'app/features/load.cypher'
    merge = load.read_text(encoding='utf-8')
    import re
    create = re.sub(r'MERGE \(n:(\w+) (\{[^}]*\})\) ON CREATE SET', r'CREATE (n:\1 \2) SET', merge)
    assert create.count('CREATE (n:') == merge.count('MERGE (n:') >= 1      # 학생이 쓴 노드 쿼리(통합반은 설비 하나, 실전반은 종류마다)
    load.write_text(create, encoding='utf-8', newline='\n')
    try:
        result(folder, 'load')
        assert count() == len(graph['nodes'])
        refused = command(folder, 'run.py', 'repeat', '--no-open', ok=False)
        assert 'load.cypher:' in refused and 'already exists' in refused, refused[-500:]
        assert count() == len(graph['nodes']), 'DB가 거절한 다시 넣기가 노드를 늘림'
    finally:
        load.write_text(merge, encoding='utf-8', newline='\n')
    rows, _ = constraint_view(folder)        # 데이터가 들어 있는 랩 DB에서 다시 실행: 첫 CREATE부터 거절되고 개수는 그대로
    assert all(rows[l][4].startswith('거절') for l in labels) and count() == len(graph['nodes'])
    out.append({'constraints': 'create-instead-of-merge', 'first_load_ok': True, 'second_load_rejected_by_db': True, 'nodes_unchanged': count(), 'rerun_on_loaded_db': True})
    return out


def legacy_db_trials(folder, graph):
    """제약 없이 먼저 넣은 랩 DB(앞 판으로 실습하던 폴더)에서 유일 제약 걸음이 도는가 — 겹친 노드가 있으면 종류 · 식별자 · 개수를 짚고 멈추고, 겹침을 정리하면 걸린다."""
    result(folder, 'load')
    labels = sorted({n['labels'][0] for n in graph['nodes']})
    first = next(n['props']['id'] for n in graph['nodes'] if n['labels'] == ['Asset'])
    http(folder, f"CREATE (:Asset {{id: '{first}', lab_trial: true}})")
    stopped = command(folder, 'run.py', 'constraints', '--no-open', ok=False)
    assert f'Asset 「{first}」 2개' in stopped and 'constraints.cypher:' in stopped, stopped[-600:]
    http(folder, 'MATCH (n:Asset {lab_trial: true}) DELETE n')
    rows, _ = constraint_view(folder)
    assert all(rows[l][2] != '없음' and rows[l][4].startswith('거절') for l in labels), rows
    assert http(folder, 'MATCH (n) RETURN count(n)') == [[len(graph['nodes'])]]
    return [{'constraints': 'on-db-loaded-without-constraints', 'duplicate_named_and_stopped': f'Asset {first}', 'after_cleanup_all_constrained': len(labels), 'nodes_unchanged': True}]


def swapped(folder, name, old, new, count=1):
    """빈 틀 파일의 한 곳을 바꾼 사본을 쓰고 원래 바이트를 돌려준다."""
    path = folder / 'app/features' / name
    kept = path.read_bytes()
    text = kept.decode('utf-8')
    assert text.count(old) == count, (name, old, text.count(old))
    path.write_text(text.replace(old, new), encoding='utf-8', newline='\n')
    return path, kept


def cards_of(blocks, title):
    return [c for b in blocks if b['kind'] == 'cards' and b['title'].startswith(title) for c in b['items']]


def wrong_choices_before_update(folder, graph):
    """그럴듯하지만 틀린 선택을 실제로 넣어 돌린다(수정본 반영 전) — 결과(화면 · 답)가 달라지는가. 걸리는 것은 DB의 실제 답뿐이다."""
    out = []
    nodes = lambda: http(folder, 'MATCH (n) RETURN count(n)')[0][0]
    # 넣기 전 실험: 유일 제약이 지키는 둘은 거절, 지키지 못하는 셋은 오류 없이 받아 준다. 실험은 랩 DB에 아무것도 남기지 않는다
    start = nodes()
    cards = cards_of(result(folder, 'probe'), '넣는 쿼리를 이렇게 쓰면')
    said = [c['badge'] for c in cards]
    assert said == ['DB가 거절', 'DB가 거절', '오류 없이 받아 줌', '오류 없이 받아 줌', '오류 없이 받아 줌'], said
    assert 'already exists' in cards[0]['text'] and 'already exists' in cards[1]['text'] and '2개' in cards[2]['text'], [c['text'] for c in cards[:3]]
    assert '만든 관계 1개' in cards[3]['text'] and '물으면 0행, 거꾸로 물으면 1행' in cards[3]['text'] and '만든 관계는 0개' in cards[4]['text'], [c['text'] for c in cards[3:]]
    assert nodes() == start
    out.append({'wrong_choice': 'probe', 'db_answers': said, 'nodes_left_by_probe': 0})
    # 관계 쿼리가 끝 노드를 레이블 없이 식별자만으로 찾으면: 개수는 같지만 DB의 실행 계획이 모든 노드를 훑는다
    path, kept = swapped(folder, 'load.cypher', 'MATCH (a:Component {id: row.a}), (b:Part {id: row.b})', 'MATCH (a {id: row.a}), (b {id: row.b})')
    said = lambda blocks: {r[1]: r[2] for b in blocks if b['kind'] == 'table' and b['title'].startswith('DB가 답한 찾는 법') for r in b['rows']}
    try:
        shown = result(folder, 'load')
        seek = {c['title']: c for c in cards_of(shown, '내 쿼리가 노드를 찾는 법')}
        assert seek['USES_PART']['state'] == 'warn' and seek['USES_PART']['badge'] == '노드를 하나씩 다 봄' and 'AllNodesScan' in said(shown)['USES_PART'], (seek['USES_PART'], said(shown))
        assert seek['Asset']['state'] == 'ok' and seek['HAS_COMPONENT']['state'] == 'ok', seek
    finally:
        path.write_bytes(kept)
    shown = result(folder, 'load')
    seek = cards_of(shown, '내 쿼리가 노드를 찾는 법')
    assert len(seek) == 3 and all(c['state'] == 'ok' for c in seek) and all('Seek' in x for x in said(shown).values()), (seek, said(shown))
    assert not [c for c in seek if '실행 계획' in json.dumps(c, ensure_ascii=False) or '색인' in json.dumps(c, ensure_ascii=False)]
    out.append({'wrong_choice': 'relation-endpoints-without-labels', 'plan_scans_all_nodes': True, 'with_labels_all_seek': 3})
    # 설비 표의 열을 다른 속성에 넣으면: 개수는 같지만 「모델 파일과 값이 다른 노드」로 드러난다(넣은 것을 비우고 다시 넣어 본다)
    path, kept = swapped(folder, 'load.cypher', 'n.name = row.설비명', 'n.name = row.구분')
    try:
        back = result(folder, 'reset')      # 틀린 쿼리로 되돌리면 틀린 그대로 다시 들어간다 — 되돌리기 화면도 넣기 화면과 같은 잣대로 본다(받기 시험 v63 나4)
        assert back[0]['state'] == 'bad' and '값이 다른 노드' in back[0]['text'] and '돌아왔습니다' not in json.dumps(back[0], ensure_ascii=False) and cards_of(back, '모델 파일과 값이 다른 노드'), back[0]
        shown = result(folder, 'load')
        gap = cards_of(shown, '모델 파일과 값이 다른 노드')
        assert shown[0]['state'] == 'bad' and '값이 다른 노드' in shown[0]['text'] and len(gap) == len([n for n in graph['nodes'] if n['labels'] == ['Asset']]), (shown[0], gap)
    finally:
        path.write_bytes(kept)
    out.append({'wrong_choice': 'asset-column-mapped-to-wrong-property', 'nodes_with_different_values': len(gap)})
    # 설비의 식별자를 다른 열로 지으면: 설비와 구성 요소를 잇는 관계가 시작 노드를 찾지 못해 오류 없이 빠진다
    path, kept = swapped(folder, 'load.cypher', 'MERGE (n:Asset {id: row.설비코드})', 'MERGE (n:Asset {id: row.설비명})')
    try:
        shown = result(folder, 'reset')
        assert shown[0]['state'] == 'bad' and '관계 HAS_COMPONENT' in shown[0]['detail'], shown[0]
        short = cards_of(result(folder, 'load'), '모델보다 적게 들어간 관계')
        assert [c['title'] for c in short] == ['관계 HAS_COMPONENT'] and '랩 DB 0개' in short[0]['badge'], short
    finally:
        path.write_bytes(kept)
    out.append({'wrong_choice': 'asset-identifier-from-another-column', 'relations_silently_dropped': short[0]['badge']})
    # 관계 쿼리를 노드 쿼리보다 먼저 적으면: 빈 랩 DB에 처음 넣을 때 끝 노드가 아직 없어 관계가 빠진다
    text = kept.decode('utf-8')
    head, asset, rest = text.split('// 넣을 것: ', 2)[0], '// 넣을 것: ' + text.split('// 넣을 것: ', 2)[1], '// 넣을 것: ' + text.split('// 넣을 것: ', 2)[2]
    assert asset.startswith('// 넣을 것: Asset') and rest.startswith('// 넣을 것: HAS_COMPONENT')
    path.write_text(head + rest.rstrip('\n') + '\n\n' + asset, encoding='utf-8', newline='\n')
    try:
        shown = result(folder, 'reset')
        assert shown[0]['state'] == 'bad' and '관계 HAS_COMPONENT' in shown[0]['detail'], shown[0]
        again = result(folder, 'load')      # 한 번 더 넣으면 그때는 노드가 있어 이어진다 — 처음 넣을 때만 빠진다
        assert again[0]['state'] == 'ok', again[0]
    finally:
        path.write_bytes(kept)
    assert result(folder, 'reset')[0]['state'] == 'ok' and result(folder, 'load')[0]['state'] == 'ok'
    out.append({'wrong_choice': 'relation-query-before-node-query', 'first_load_drops_relations': True, 'second_load_fills_them': True})
    # 질문 3을 힌트대로 짧게(사내 품번으로만 · 알림 열 없이) 만들면: 화면이 멈추지 않고 그 줄만 견주지 못하며, 다른 표기로 물은 줄은 「다름」으로 보인다
    path, kept = swapped(folder, 'query.cypher', ' OR $part IN coalesce(p.other_codes, [])', '')
    try:
        full = path.read_text(encoding='utf-8')
        cut = full[:full.index(",\n       CASE WHEN p IS NULL")] + full[full.index("\nORDER BY part, asset, component;"):]
        assert 'AS note' not in cut and cut != full
        path.write_text(cut, encoding='utf-8', newline='\n')
        shown = result(folder, 'usage')
        rows = [r for b in shown if b['kind'] == 'compare' for r in b['rows']]
        lost = [r for r in rows if r['cells'][0][1].startswith('견줄 수 없음(쿼리 결과에 note 열이 없음')]
        off = [r['key'] for r in rows if r['state'] != '같음']
        card = cards_of(shown, '기대 답의 볼_열이 쿼리 결과에 없습니다')
        assert len(lost) == 1 and len(off) == len(B.GRAPH_ASK['aliases']) + 1 and len(card) == 1 and card[0]['title'].startswith('app/features/expected.csv:'), (off, card)
        # v69 — 결론 줄과 카드가 「값이 아니라 열 이름이 다르다」는 것과 두 쪽의 열 이름, Codex에게 붙일 말을 댄다
        note = next(b['note'] for b in shown if b['kind'] == 'cards' and b['title'].startswith('기대 답의 볼_열이 쿼리 결과에 없습니다'))
        assert '견주지 못한 줄 1줄' in shown[0]['detail'] and '없는 열: note' in shown[0]['detail'] and '쿼리가 돌려준 열: ' in shown[0]['detail'], shown[0]
        assert 'Codex에게 붙여 넣고' in note and 'app/features/query.cypher 질문 3' in note, note
    finally:
        path.write_bytes(kept)
    out.append({'wrong_choice': 'usage-built-small-first', 'screen_does_not_stop': True, 'rows_different': len(off), 'of_rows': len(rows), 'missing_column_named_with_line': card[0]['title']})
    # v69 — 기대 답의 짝 줄에서 왼쪽 값을 한 번만 적으면(「오일 쿨러=TS1 · TS2」): 기대 답 화면이 그 줄을 짚고, 질문 화면에서도 그 줄은 「다름」이다(받아 주지 않는다)
    import csv, io
    path = folder / 'app/features/expected.csv'
    kept = path.read_bytes()
    head, body = kept.decode('utf-8').split('\n', 1)
    table = list(csv.reader(io.StringIO(body)))
    at, row = next((i, r) for i, r in enumerate(table) if i and r and r[0] == '1' and '+' in r[2] and len(set(x.split('=')[0] for x in r[3].split(' · '))) < len(r[3].split(' · ')))
    seen, pieces = set(), []
    for x in row[3].split(' · '):
        left, right = x.split('=')
        pieces.append(right if left in seen else x)
        seen.add(left)
    table[at] = row[:3] + [' · '.join(pieces)] + row[4:]
    buf = io.StringIO()
    csv.writer(buf, lineterminator='\n').writerows(table)
    path.write_text(head + '\n' + buf.getvalue(), encoding='utf-8', newline='\n')
    try:
        shown = result(folder, 'expected')
        card = cards_of(shown, '볼_열과 꼴이 맞지 않는 기대 답 줄')
        assert shown[0]['state'] == 'bad' and len(card) == 1 and card[0]['title'] == f'app/features/expected.csv:{at + 2}' and '「값=값」 짝이 아닙니다' in json.dumps(card[0]['lines'], ensure_ascii=False), (shown[0], card)
        asked = result(folder, 'sensors')
        off = [r['key'] for b in asked if b['kind'] == 'compare' for r in b['rows'] if r['state'] != '같음']
        assert len(off) == 1 and row[2] in off[0] and len(cards_of(asked, '볼_열과 꼴이 맞지 않는 기대 답 줄')) == 1, off
    finally:
        path.write_bytes(kept)
    assert result(folder, 'expected')[0]['state'] == 'info' and not cards_of(result(folder, 'sensors'), '볼_열과 꼴이 맞지 않는 기대 답 줄')
    out.append({'wrong_choice': 'expected-pairs-collapsed', 'expected_screen_points_line': card[0]['title'], 'question_row_still_differs': off[0]})
    # v71 — 기대 답의 질문 칸에 번호 대신 「질문 1」을 적으면(학생 역 리허설 v70의 08단계 막힘): 기대 답 화면이 그 줄들을 파일:줄로 짚고, 질문 화면은 물을 값 없이 쿼리를 돌리지 않고 멈춘다(「질문 1」을 1로 고쳐 받지 않는다)
    kept = path.read_bytes()
    head, body = kept.decode('utf-8').split('\n', 1)
    table = list(csv.reader(io.StringIO(body)))
    marked = [i for i, r in enumerate(table) if i and r and r[0] == '1']
    for i in marked:
        table[i] = ['질문 1'] + table[i][1:]
    buf = io.StringIO()
    csv.writer(buf, lineterminator='\n').writerows(table)
    path.write_text(head + '\n' + buf.getvalue(), encoding='utf-8', newline='\n')
    try:
        shown = result(folder, 'expected')
        card = cards_of(shown, '질문 칸이 번호가 아닌 기대 답 줄')
        assert shown[0]['state'] == 'bad' and '질문 칸이 번호가 아닌 줄' in shown[0]['text'] and 'app/features/expected.csv:' in shown[0]['detail'] and '번호만 숫자로' in shown[0]['detail'], shown[0]
        assert marked and [c['title'] for c in card] == [f'app/features/expected.csv:{i + 2}' for i in marked], (marked, card)
        asked = result(folder, 'sensors')
        assert asked[0]['kind'] == 'verdict' and asked[0]['state'] == 'bad' and '질문 칸이 1인 줄이 없습니다' in asked[0]['text'], asked[0]
        assert len(cards_of(asked, '질문 칸이 번호가 아닌 기대 답 줄')) == len(marked) and not [b for b in asked if b['kind'] in ('compare', 'table')], [b['kind'] for b in asked]
        other = result(folder, 'parts')      # 다른 질문은 그대로 견주고, 어긋난 줄의 카드를 함께 보인다
        assert [r['state'] for b in other if b['kind'] == 'compare' for r in b['rows']] and len(cards_of(other, '질문 칸이 번호가 아닌 기대 답 줄')) == len(marked)
    finally:
        path.write_bytes(kept)
    assert result(folder, 'expected')[0]['state'] == 'info' and not cards_of(result(folder, 'sensors'), '질문 칸이 번호가 아닌 기대 답 줄')
    out.append({'wrong_choice': 'expected-question-not-a-number', 'expected_screen_points_lines': [c['title'] for c in card], 'question_screen_said': asked[0]['text']})
    # v71 — 쿼리 파일의 질문 주석을 「// 질문 ①」로 적으면: 「아직 없습니다」가 아니라 그 줄을 짚고 멈춘다
    qpath, qkept = swapped(folder, 'query.cypher', '// 질문 1', '// 질문 ①')
    try:
        said = command(folder, 'run.py', 'sensors', '--no-open', ok=False)
        assert 'app/features/query.cypher:' in said and '「// 질문 ①」' in said and '숫자만' in said, said
    finally:
        qpath.write_bytes(qkept)
    out.append({'wrong_choice': 'query-question-mark-not-a-number', 'stopped_with': said})
    # 질문 1에서 물리량으로 가는 걸음을 빼고 그 칸에 단위를 돌려주면: 태그와 물리량의 짝 줄이 「다름」이다(값을 모아만 견주던 앞 판에서는 「같음」이었다)
    path, kept = swapped(folder, 'query.cypher', '-[:OBSERVES]->(q:Quantity)\nRETURN c.name AS component, s.tag AS tag, q.name AS quantity,', '\nRETURN c.name AS component, s.tag AS tag, s.unit AS quantity,')
    try:
        rows = [r for b in result(folder, 'sensors') if b['kind'] == 'compare' for r in b['rows']]
        off = [r['key'] for r in rows if r['state'] != '같음']
        assert len(off) == 1 and 'tag+quantity' in off[0], off
    finally:
        path.write_bytes(kept)
    out.append({'wrong_choice': 'sensors-without-quantity-step', 'rows_different': off, 'of_rows': len(rows)})
    # 센서를 붙은 구성 요소가 아니라 다른 것(설비 이름)에 붙여 돌려주면: 구성 요소와 태그의 짝 줄이 「다름」이다
    path, kept = swapped(folder, 'query.cypher', 'RETURN c.name AS component, s.tag AS tag, q.name AS quantity,', 'RETURN a.name AS component, s.tag AS tag, q.name AS quantity,')
    try:
        rows = [r for b in result(folder, 'sensors') if b['kind'] == 'compare' for r in b['rows']]
        off = [r['key'] for r in rows if r['state'] != '같음']
        assert len(off) == 1 and 'component+tag' in off[0], off
    finally:
        path.write_bytes(kept)
    equal_answers(result(folder, 'sensors'))
    out.append({'wrong_choice': 'sensors-attached-to-wrong-thing', 'rows_different': off, 'of_rows': len(rows)})
    # 질문 3을 사내 품번으로만 찾으면: 다른 표기 · 없는 품번으로 물은 줄이 기대 답과 달라진다
    path, kept = swapped(folder, 'query.cypher', ' OR $part IN coalesce(p.other_codes, [])', '')
    try:
        rows = [r for b in result(folder, 'usage') if b['kind'] == 'compare' for r in b['rows']]
        off = [r['key'] for r in rows if r['state'] != '같음']
        assert len(off) == len(B.GRAPH_ASK['aliases']) and all(any(a in k for a in B.GRAPH_ASK['aliases']) for k in off), off
    finally:
        path.write_bytes(kept)
    equal_answers(result(folder, 'usage'))
    out.append({'wrong_choice': 'usage-by-part-number-only', 'rows_different': len(off), 'of_rows': len(rows)})
    # 질문 1에서 없는 한계를 0으로 채우면: 한계 줄이 기대 답(없음)과 달라진다
    path, kept = swapped(folder, 'query.cypher', 's.limit AS limit', 'coalesce(s.limit, 0) AS limit')
    try:
        rows = [r for b in result(folder, 'sensors') if b['kind'] == 'compare' for r in b['rows']]
        off = [r['key'] for r in rows if r['state'] != '같음']
        assert len(off) == 1 and 'limit' in off[0], off
    finally:
        path.write_bytes(kept)
    equal_answers(result(folder, 'sensors'))
    out.append({'wrong_choice': 'missing-limit-filled-with-zero', 'rows_different': 1, 'of_rows': len(rows)})
    # 질문 1의 화살표를 거꾸로 적으면: 0줄
    path, kept = swapped(folder, 'query.cypher', '-[:HAS_COMPONENT]->(c:Component)-[:MONITORED_BY]->', '<-[:HAS_COMPONENT]-(c:Component)-[:MONITORED_BY]->')
    try:
        rows = [r for b in result(folder, 'sensors') if b['kind'] == 'compare' for r in b['rows']]
        assert rows and all(r['state'] != '같음' and r['cells'][0][1] == '0줄' for r in rows), rows
    finally:
        path.write_bytes(kept)
    equal_answers(result(folder, 'sensors'))
    out.append({'wrong_choice': 'query-arrow-reversed', 'answer': '0줄', 'rows_different': len(rows)})
    # 짝지어 견준 값(「TS1=65」 ↔ 랩 DB의 65.0)은 판정이 같음이면 그림도 같은 값으로 그린다 — 다른 값은 여전히 다르게 그린다
    import result_view as V
    page = (folder / 'output/result.html').read_text(encoding='utf-8')
    pairs = [r for b in result(folder, 'sensors') if b['kind'] == 'compare' for r in b['rows'] if '=' in r['cells'][0][0]]
    floats = [r for r in pairs if re.search(r'=\d+\.0\b', r['cells'][0][1]) and not re.search(r'=\d+\.0\b', r['cells'][0][0])]
    assert floats and all(r['state'] == '같음' for r in pairs), pairs      # 기대 답은 65, 랩 DB의 답은 65.0인 줄이 실제로 있다
    assert 'class="chip off"' not in page and 'chip gap' not in page, '같음인 줄에 다른 값 표시가 그려짐'
    left, right = V.aligned('TS1=65 · PS1=130', 'PS1=130.0 · TS1=65.0')
    assert 'off' not in left and 'off' not in right and 'gap' not in right, (left, right)
    left, right = V.aligned('TS1=65 · PS1=130', 'PS1=130.0 · TS1=66.0')
    assert left.count('chip off') == 1 and right.count('chip gap') == 1 and right.count('chip off') == 1, (left, right)
    out.append({'wrong_choice': 'paired-number-shown-as-different', 'rows_with_65_vs_65.0': len(floats), 'drawn_same': True, 'different_pair_still_marked': True})
    # 설비와 구성 요소를 잇는 관계의 화살표를 거꾸로 넣으면: 이름별 개수는 같지만 넣기 화면이 「모델 파일과 다르게 이어진 관계」로 짚는다
    n = sum(1 for r in graph['rels'] if r['type'] == 'HAS_COMPONENT')
    path, kept = swapped(folder, 'load.cypher', 'MERGE (a)-[r:HAS_COMPONENT]->(b)', 'MERGE (b)-[r:HAS_COMPONENT]->(a)')
    try:
        back = result(folder, 'reset')      # 개수는 모델 파일과 같다(아래 넣기 화면의 막대가 확인) — 개수만 보던 앞 판은 여기서 「모델 파일대로 돌아왔습니다」라고 했다
        assert back[0]['state'] == 'bad' and '다르게 이어진 관계' in back[0]['text'] and '돌아왔습니다' not in json.dumps(back[0], ensure_ascii=False), back[0]
        assert [c['title'] for c in cards_of(back, '모델 파일과 다르게 이어진 관계')] == ['HAS_COMPONENT'], back
        shown = result(folder, 'load')
        turned = cards_of(shown, '모델 파일과 다르게 이어진 관계')
        bars = next(b for b in shown if b['kind'] == 'bars')
        assert all(a == c for _, a, c in bars['items']), '거꾸로 넣었는데 개수 막대가 달라짐 — 이 시험의 전제가 깨짐'
        assert shown[0]['state'] == 'bad' and '다르게 이어진 관계' in shown[0]['text'] and [c['title'] for c in turned] == ['HAS_COMPONENT'], (shown[0], turned)
        assert f'거꾸로 {n}개' in json.dumps(turned, ensure_ascii=False) and 'Asset → Component' in json.dumps(turned, ensure_ascii=False), turned
    finally:
        path.write_bytes(kept)
    back = result(folder, 'reset')
    assert back[0]['state'] == 'ok' and '모델 파일대로 돌아왔습니다' in back[0]['detail'] and not cards_of(back, '모델 파일과'), back[0]      # 맞는 쿼리로 되돌리면 그때만 「돌아왔습니다」
    shown = result(folder, 'load')
    assert shown[0]['state'] == 'ok' and '관계의 방향도' in shown[0]['detail'] and not cards_of(shown, '모델 파일과 다르게 이어진 관계'), shown[0]
    out.append({'wrong_choice': 'relation-arrow-reversed-on-load', 'counts_equal': True, 'reversed_relations_pointed': n, 'reset_with_wrong_query_says_restored': False, 'reset_with_right_query_says_restored': True})
    # 스키마가 날짜라고 한 속성을 글자 그대로 넣으면: 내보낸 값은 모델 파일과 같아 보이지만, 넣기 화면이 랩 DB의 자료형을 물어 짚는다
    assets = len([x for x in graph['nodes'] if x['labels'] == ['Asset']])
    path, kept = swapped(folder, 'load.cypher', 'n.installed = date(row.설치일)', 'n.installed = row.설치일')
    try:
        back = result(folder, 'reset')
        assert back[0]['state'] == 'bad' and '글자로 들어간 값' in back[0]['text'] and '돌아왔습니다' not in json.dumps(back[0], ensure_ascii=False), back[0]
        assert [c['title'] for c in cards_of(back, '스키마는 날짜인데 랩 DB에 글자로 들어간 값')] == ['Asset.installed'], back
        shown = result(folder, 'load')
        dated = cards_of(shown, '스키마는 날짜인데 랩 DB에 글자로 들어간 값')
        assert not cards_of(shown, '모델 파일과 값이 다른 노드'), '글자로 넣은 날짜가 값 견줌에서 이미 드러남 — 이 시험의 전제가 깨짐'
        assert shown[0]['state'] == 'bad' and '글자로 들어간 값' in shown[0]['text'] and [(c['title'], c['badge']) for c in dated] == [('Asset.installed', f'{assets}곳')], (shown[0], dated)
        assert http(folder, "MATCH (a:Asset) WHERE a.installed < date('2100-01-01') RETURN count(a)")[0][0] == 0      # 글자로 든 날짜는 날짜와 견주면 오류 없이 다 빠진다
    finally:
        path.write_bytes(kept)
    result(folder, 'reset')
    shown = result(folder, 'load')
    assert shown[0]['state'] == 'ok' and not cards_of(shown, '스키마는 날짜인데'), shown[0]
    assert http(folder, "MATCH (a:Asset) WHERE a.installed < date('2100-01-01') RETURN count(a)")[0][0] == assets
    out.append({'wrong_choice': 'date-property-loaded-as-text', 'nodes_pointed': assets, 'date_comparison_rows_when_text': 0, 'when_date': assets})
    # 날짜로 들어 있는 속성을 따옴표로 적은 글자와 견주는 쿼리: 오류 없이 답만 비므로 질문 화면이 그 조건을 짚는다. 날짜로 바꿔 견준 쿼리 · 글자로 바꿔 견준 쿼리는 걸리지 않는다(받기 시험 가13)
    query, kept = folder / 'app/features/query.cypher', (folder / 'app/features/query.cypher').read_bytes()
    told = lambda: [(c['title'], c['lines']) for c in cards_of(result(folder, 'sensors'), '날짜 속성을 글자와 견준 조건')]
    assert not told(), '참조 쿼리가 걸림'
    try:
        for tail, hit in ((" AND a.installed < '2100-01-01'", ["installed ↔ '2100-01-01'"]), (" AND a.installed < date('2100-01-01')", []), (" AND toString(a.installed) < '2100-01-01'", [])):
            lines = kept.decode('utf-8').splitlines()
            at = next(i for i, x in enumerate(lines) if x.lstrip().upper().startswith('MATCH') and '(a:Asset' in x)
            assert 'WHERE' not in lines[at].upper(), lines[at]
            query.write_text('\n'.join(lines[:at] + [lines[at] + ' WHERE true' + tail] + lines[at + 1:]) + '\n', encoding='utf-8', newline='\n')
            assert [t for t, _ in told()] == hit, (tail, told())
            if hit:      # 글자와 견준 조건은 참이 되지 않아 설비가 하나도 맞지 않는다 — 기대 답과 달라진다
                shown = result(folder, 'sensors')
                assert any(r['state'] != '같음' for b in shown if b['kind'] == 'compare' for r in b['rows'])
                kinds = [b['kind'] for b in shown]      # 카드는 결론 줄 바로 아래(긴 대조 표보다 먼저) — 첫 화면에 보인다(받기 시험 v63 가16 ③)
                assert shown[1]['kind'] == 'cards' and shown[1]['title'] == '날짜 속성을 글자와 견준 조건' and kinds.index('compare') > 1, kinds
                assert 'installed(날짜 속성) ↔' in json.dumps(shown[1], ensure_ascii=False) and 'installed와' not in json.dumps(shown[1], ensure_ascii=False)
            else:
                equal_answers(result(folder, 'sensors'))
    finally:
        query.write_bytes(kept)
    out.append({'wrong_choice': 'date-property-compared-with-text-in-query', 'pointed': "installed ↔ '2100-01-01'", 'not_pointed_when_compared_as_date_or_as_text': 2})
    # 내보내기는 속성이 적히는 차례까지 고정한다 — 랩 DB가 속성을 돌려주는 차례를 일부러 바꿔도(속성을 뗐다가 다시 붙임) 내보낸 파일의 바이트가 같다(받기 시험 가12)
    result(folder, 'export')
    saved = (folder / 'output/graph.json').read_bytes()
    order = lambda: http(folder, 'MATCH (n:Asset) RETURN keys(n) ORDER BY n.id LIMIT 1')[0][0]
    first = order()
    one, props = http(folder, 'MATCH (n:Asset) RETURN n.id, properties(n) ORDER BY n.id LIMIT 1')[0]
    moved = sorted(k for k in first if k != 'id' and isinstance(props[k], str) and k != 'installed')      # 글자 속성들을 모두 뗐다가, 이름 차례로 하나씩 같은 값으로 다시 붙인다
    http(folder, f'MATCH (n:Asset {{id: {json.dumps(one)}}}) REMOVE ' + ', '.join(f'n.`{k}`' for k in moved) + ' RETURN count(n)')
    for k in moved:
        http(folder, f'MATCH (n:Asset {{id: {json.dumps(one)}}}) SET n.`{k}` = {json.dumps(props[k], ensure_ascii=False)} RETURN count(n)')
    assert order() != first and sorted(order()) == sorted(first), ('속성을 뗐다 붙여도 랩 DB가 돌려주는 속성 차례가 그대로 — 이 시험의 전제가 깨짐', first, order())
    assert http(folder, 'MATCH (n:Asset) RETURN properties(n) ORDER BY n.id LIMIT 1')[0][0] == props
    result(folder, 'export')
    assert (folder / 'output/graph.json').read_bytes() == saved, '같은 그래프인데 내보낸 파일의 바이트가 달라짐'
    out.append({'wrong_choice': 'export-bytes-with-other-property-order', 'db_key_order_before': first, 'db_key_order_after': order(), 'same_bytes': True})
    return out


def wrong_choices_after_update(folder, renamed, new_name):
    """수정본을 반영한 뒤에야 드러나는 틀린 선택 — 값을 매번 덮어쓰는 적재 쿼리, 패턴에 이름을 적은 MERGE. 끝나면 정답 쿼리와 수정본 반영으로 되돌린다."""
    out = []
    name = lambda: http(folder, f"MATCH (a:Asset {{id: '{renamed}'}}) RETURN a.name")[0][0]
    assert name() == new_name
    path, kept = swapped(folder, 'load.cypher', 'MERGE (n:Asset {id: row.설비코드}) ON CREATE SET ', 'MERGE (n:Asset {id: row.설비코드}) SET ')
    try:
        again = result(folder, 'repeat')
        back = [c for c in cards_of(again, '한 번 더 넣어서 달라진 것') if c.get('badge') == '값이 바뀜']
        assert again[0]['state'] == 'bad' and renamed in [c['title'] for c in back] and name() != new_name, (again[0], back)
    finally:
        path.write_bytes(kept)
    result(folder, 'update')
    assert name() == new_name and result(folder, 'repeat')[0]['state'] == 'ok'
    out.append({'wrong_choice': 'set-without-on-create', 'reload_reverts_updated_values': len(back), 'on_create_set_keeps_them': True})
    path, kept = swapped(folder, 'load.cypher', 'MERGE (n:Asset {id: row.설비코드}) ON CREATE SET ', 'MERGE (n:Asset {id: row.설비코드, name: row.설비명}) ON CREATE SET ')
    try:
        refused = command(folder, 'run.py', 'repeat', '--no-open', ok=False)
        assert 'load.cypher:' in refused and 'already exists' in refused, refused[-500:]
    finally:
        path.write_bytes(kept)
    assert name() == new_name and result(folder, 'repeat')[0]['state'] == 'ok'
    out.append({'wrong_choice': 'merge-pattern-with-name', 'reload_after_rename_rejected_by_db': True})
    return out


def wrong_update(folder):
    """수정 쿼리의 틀린 선택과, 틀리게 반영한 뒤 고쳐 다시 반영하는 길(랩 DB를 실제로 바꾸므로 이 갈래의 맨 끝에서).
    걸리는 것은 DB에 실제로 들어간 값뿐이다: 삭제 줄을 받는 쿼리 없음 · 글자로 온 수를 그대로 · 새 표기를 매번 덧붙임 · 스키마에 없는 속성."""
    out = []
    update = folder / 'app/features/update.cypher'
    kept = update.read_bytes()
    text = kept.decode('utf-8')
    count = lambda: http(folder, "MATCH (p:Part {id: '%s'}) RETURN p.other_codes" % D.LAB_ALIAS_ADDED[0])[0][0].count(D.LAB_ALIAS_ADDED[1])
    changed = lambda blocks: sorted(c['title'] for c in cards_of(blocks, '바뀐 노드'))
    off = lambda blocks: [(c['title'], c['badge']) for c in cards_of(blocks, '스키마와 맞지 않는 값')]
    five = sorted([D.LAB_RENAMED[0], D.LAB_RETIRED[0], ':'.join(D.LAB_SENSOR_LIMIT[:2]), ':'.join(D.LAB_SENSOR_REMOVED[:2]), D.LAB_ALIAS_ADDED[0]])      # 수정본 다섯 줄이 바꾸는 대상
    head = '// 반영할 것: sensor_changes.csv 삭제\n'
    assert text.count(head) == 1
    a = text.index(head)
    update.write_text(text[:a] + text[text.index('\n// 반영할 것:', a):], encoding='utf-8', newline='\n')
    blocks = result(folder, 'update')
    lost = cards_of(blocks, '아직 쿼리가 없는 수정본 줄')
    assert blocks[0]['state'] == 'warn' and len(lost) == 1 and 'sensor_changes.csv' in lost[0]['title'] and '삭제' in lost[0]['title'], (blocks[0], lost)
    out.append({'wrong_choice': 'no-query-for-deleted-rows', 'rows_not_applied': lost[0]['badge']})
    # ① 넣은 직후에서 틀리게 반영: 한계를 글자 그대로, 새 표기를 조건 없이 덧붙임 → 화면이 둘을 짚는다. 한 번 더 실행해 본 것은 랩 DB에 남지 않는다
    bad = text.replace(' WHERE NOT row.다른표기 IN coalesce(p.other_codes, [])\n', '\n').replace('toFloat(row.한계)', 'row.한계')
    assert bad != text and bad.count('toFloat(row.정상값)') == 1
    assert result(folder, 'reset')[0]['state'] == 'ok'
    update.write_text(bad, encoding='utf-8', newline='\n')
    blocks = result(folder, 'update')
    assert blocks[0]['state'] == 'warn' and '또 바뀝니다' in blocks[0]['detail'] and '스키마와 맞지 않는 값 1개' in blocks[0]['detail'], blocks[0]
    assert changed(blocks) == five and [b for _, b in off(blocks)] == ['자료형이 다름(스키마 number)'] and count() == 1, (changed(blocks), off(blocks), count())
    # ② 쿼리를 고쳐 다시 반영: 경고가 남지 않고, 바뀐 노드 다섯이 그대로 보이고, 구조 검사를 통과한다
    update.write_bytes(kept)
    blocks = result(folder, 'update')
    assert blocks[0]['state'] == 'ok' and changed(blocks) == five and not off(blocks) and count() == 1, (blocks[0], changed(blocks), off(blocks))
    result(folder, 'export')
    command(folder, 'run.py', 'check', '--no-open')
    out.append({'wrong_then_fixed': 'number-kept-as-text-and-alias-appended', 'first': 'warn', 'changed_nodes_shown': len(five), 'after_fix': 'ok', 'check': 'pass', 'alias_count': 1})
    # ③ 틀린 쿼리를 두 번 실제로 실행하면 겹친 표기가 랩 DB에 남는다 → 쿼리를 고쳐도 남아 있어 화면과 구조 검사가 짚고, 넣은 직후로 되돌린 뒤 반영하면 사라진다
    update.write_text(bad, encoding='utf-8', newline='\n')
    result(folder, 'update')
    update.write_bytes(kept)
    blocks = result(folder, 'update')
    assert blocks[0]['state'] == 'warn' and '목록에 같은 값이 두 번' in [b for _, b in off(blocks)] and count() == 2, (blocks[0], off(blocks), count())
    result(folder, 'export')
    failed = command(folder, 'run.py', 'check', '--no-open', ok=False)
    assert '같은 값이 두 번' in failed, failed[-500:]
    assert result(folder, 'reset')[0]['state'] == 'ok'
    blocks = result(folder, 'update')
    assert blocks[0]['state'] == 'ok' and not off(blocks) and count() == 1, (blocks[0], off(blocks))
    result(folder, 'export')
    command(folder, 'run.py', 'check', '--no-open')
    out.append({'wrong_choice': 'wrong-update-run-twice', 'duplicate_left_in_db': 2, 'shown_after_fix': True, 'check_fails': True, 'reset_then_update': 'ok', 'check_after_reset': 'pass'})
    # ④ 센서를 상태로 남기면서 스키마에 그 속성의 자리를 정하지 않으면: 화면이 「스키마에 없는 속성」으로 짚고 구조 검사가 통과하지 못한다
    more = folder / 'app/features/schema_additions.csv'
    filled = more.read_bytes()
    more.write_text('\n'.join(filled.decode('utf-8').rstrip('\n').split('\n')[:2]) + '\n', encoding='utf-8', newline='\n')
    try:
        blocks = result(folder, 'update')
        assert blocks[0]['state'] == 'warn' and off(blocks) == [(':'.join(D.LAB_SENSOR_REMOVED[:2]) + '의 status', '스키마에 없는 속성')], (blocks[0], off(blocks))
        result(folder, 'export')
        failed = command(folder, 'run.py', 'check', '--no-open', ok=False)
        assert '스키마에 정의되지 않은 속성 status' in failed, failed[-500:]
    finally:
        more.write_bytes(filled)
    assert result(folder, 'update')[0]['state'] == 'ok'
    result(folder, 'export')
    command(folder, 'run.py', 'check', '--no-open')
    out.append({'wrong_choice': 'sensor-kept-without-schema-property', 'shown_as': '스키마에 없는 속성', 'check_fails': True, 'with_property_defined': 'pass'})
    return out


def my_model(starter, work):
    """설계 실습에서 만든 내 모델로 같은 랩을 돈다 — 식별자 틀을 모두 달리 지은 설계 랩 참조 사본(session2_answers.OTHER_IDS)의 출력을 app/features/model에 두고,
    유일 제약 · 넣기 · 다시 넣기 · 세 질문 · 수정본 반영 · 구조 검사가 제공 모델과 같은 답(설비 코드 · 품번 · 태그로 묻는 값)으로 서는지 본다. 꼴이 다른 모델 파일은 까닭을 말하고 멈춘다."""
    import build_session2_projects as S
    folder = work / '내모델' / starter.name
    shutil.copytree(starter, folder, ignore=shutil.ignore_patterns('__pycache__', 'output', '.lab_connection.json'))
    schema, graph = S.design_model(B.GRAPH_LAB_INPUT['통합반'], ids=A.OTHER_IDS)
    provided = json.loads((folder / 'data/model/graph.json').read_text(encoding='utf-8'))
    assert not {n['props']['id'] for n in graph['nodes']} & {n['props']['id'] for n in provided['nodes']}, '식별자 틀이 달라지지 않음'
    mine = folder / 'app/features/model'
    mine.mkdir(parents=True)
    (mine / 'graph.json').write_text(json.dumps(graph, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    fill_schema = lambda: (mine / 'schema.json').write_text(json.dumps(schema, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    fill_schema()
    with instance(folder):
        fill(folder, '남김')
        (mine / 'schema.json').write_text(json.dumps({k: v for k, v in schema.items() if k != 'links'}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
        result(folder, 'constraints')
        stopped = command(folder, 'run.py', 'load', '--no-open', ok=False)      # 꼴이 다른 모델 파일(관계 이름을 읽을 links가 없음)은 까닭을 말한다
        assert 'app/features/model/schema.json' in stopped and 'links' in stopped, stopped[-400:]
        fill_schema()
        assert result(folder, 'load')[0]['state'] == 'ok'
        result(folder, 'export')
        assert normalized(json.loads((folder / 'output/graph.json').read_text(encoding='utf-8'))) == normalized(graph)
        assert result(folder, 'repeat')[0]['state'] == 'ok'
        answers = {a: equal_answers(result(folder, a)) for a in ('sensors', 'parts', 'usage')}
        assert result(folder, 'probe')[0]['kind'] == 'verdict'
        assert result(folder, 'update')[0]['state'] == 'ok'
        finish(folder, '남김')
        after = {a: equal_answers(result(folder, a)) for a in ('sensors', 'usage')}
        assert after['usage'] != answers['usage']
        result(folder, 'export')
        command(folder, 'run.py', 'check', '--no-open')
    return [{'my_model': 'design-lab output with other identifier templates', 'identifiers': A.OTHER_IDS, 'wrong_shape_says_why': True, 'loaded_equals_my_model': True,
             'answers_same_rows': {a: len(v) for a, v in answers.items()}, 'update': 'ok', 'check': 'pass'}]


def docker_off(starter, work):
    """v72 — Docker에 닿지 못하는 PC(Docker Desktop이 꺼져 있음)에서 랩 DB를 준비하면: 제공 코드의 줄과 Docker의 영어 오류가 아니라 할 일을 말하고 멈춘다.
    없는 주소를 DOCKER_HOST로 주어 닿지 못하게 한다 — 컨테이너도 연결 파일도 생기지 않는다."""
    import os
    folder = work / 'docker-off' / starter.name
    shutil.copytree(starter, folder, ignore=shutil.ignore_patterns('__pycache__', 'output', '.lab_connection.json'))
    kept = os.environ.get('DOCKER_HOST')
    os.environ['DOCKER_HOST'] = 'npipe:////./pipe/hyd_trial_no_docker_here' if os.name == 'nt' else 'unix:///nonexistent/hyd_trial_no_docker.sock'
    try:
        said = command(folder, 'run.py', 'db', '--no-open', ok=False)
    finally:
        if kept is None:
            del os.environ['DOCKER_HOST']
        else:
            os.environ['DOCKER_HOST'] = kept
    assert 'Docker Desktop이 켜져 있지 않습니다' in said and 'python run.py db를 다시 실행합니다' in said, said
    assert '실행 확인 필요' not in said and 'db.py' not in said and 'failed to connect' not in said, said
    assert not (folder / '.lab_connection.json').exists()
    return [{'docker': 'unreachable', 'said_what_to_do': True, 'no_code_line_or_english_error': True, 'no_connection_file': True}]


def trials(starter, work):
    records, usage, sensors = student_condition_selftest(starter, work, 'sources'), {}, {}
    records += docker_off(starter, work)
    (renamed, new_name), (retired, status) = D.LAB_RENAMED, D.LAB_RETIRED
    truth = D.TRUTH['assets']
    counted = {a: {'Component': len(t['components']), 'Sensor': len(t['sensors']), 'Unit': sum(1 for (x, _) in D.SERIALS if x == a) + (D.REMOVED_PUMP[0] == a)}
               for a, t in truth.items()}      # 생성 정답 구조에서 센 설비별 대상 수
    for change in ('남김', '삭제'):
        folder = work / change / starter.name
        shutil.copytree(starter, folder, ignore=shutil.ignore_patterns('__pycache__', 'output', '.lab_connection.json'))
        graph = json.loads((folder / 'data/model/graph.json').read_text(encoding='utf-8'))
        branch = B.GRAPH_LAB_INPUT['통합반']     # 제공 모델 = 설계 랩 강사 참조 그 갈래(실물을 나눔 · 붙은 자리까지 물리량)
        exp = V.expected('통합반', branch)
        got, _ = model_answers(branch, graph)      # 제공 모델은 설계 랩 그 갈래의 출력 꼴이다
        assert not V.diff({k: exp[k] for k in got}, got)
        assert per_asset(graph) == counted, (per_asset(graph), counted)
        command(folder, 'run.py', '--no-open')
        # 빈 기능을 이미 실행된 결과처럼 보이지 않는다.
        empty = command(folder, 'run.py', 'load', '--no-open', ok=False)
        assert '실행할 쿼리가 없습니다' in empty
        fill(folder, change)
        # 기대 답에 같은 (질문 · 물을_값) 짝을 두 줄 쓰면 그 두 줄을 짚고, 다른 열을 견줄 길(다른 표기로 물은 줄)을 말하며 멈춘다
        expected_file = folder / 'app/features/expected.csv'
        kept = expected_file.read_bytes()
        last = kept.decode('utf-8').rstrip('\n').split('\n')[-2]       # 사용 설비를 묻는 줄 하나를 그대로 한 번 더
        expected_file.write_bytes(kept + (last + '\n').encode('utf-8'))
        twice = command(folder, 'run.py', 'expected', '--no-open', ok=False)
        assert '두 줄입니다' in twice and '볼_열을 바꾼 줄' in twice, twice[-400:]
        expected_file.write_bytes(kept)
        records.append({'same_pair_twice': 'expected', 'stopped_with_way_out': True})
        with instance(folder) as state:
            records += constraint_trials(folder, graph) if change == '남김' else legacy_db_trials(folder, graph)
            result(folder, 'load')
            result(folder, 'export')
            initial = json.loads((folder / 'output/graph.json').read_text(encoding='utf-8'))
            assert normalized(initial) == normalized(graph)
            result(folder, 'repeat')
            result(folder, 'export')
            assert normalized(initial) == normalized(json.loads((folder / 'output/graph.json').read_text(encoding='utf-8')))
            equal_answers(result(folder, 'sensors'))
            equal_answers(result(folder, 'parts'))
            before = equal_answers(result(folder, 'usage'))
            if change == '남김':
                records += walk_trials(folder, graph)
                records += walk_shapes(folder, graph)
                records += wrong_choices_before_update(folder, graph)
            # 빈 결정이면 멈춤: 정한_것.csv 지점 줄이 비어 있으면 그 결정을 쓰는 기능(수정본 반영)이 그 줄을 짚고 멈춘다
            decisions = folder / 'app/features/decisions.csv'
            filled = decisions.read_bytes()
            for i, point in enumerate(B.GRAPH_POINTS['통합반']):
                lines = filled.decode('utf-8').rstrip('\n').split('\n')
                at = next(k for k, x in enumerate(lines) if x.startswith(point + ','))
                decisions.write_text('\n'.join(lines[:at] + [point + ',,,'] + lines[at + 1:]) + '\n', encoding='utf-8', newline='\n')
                out = command(folder, 'run.py', 'update', '--no-open', ok=False)
                assert 'decisions.csv:' in out and point in out, out[-500:]
                records.append({'empty_decision': 'update', 'stopped_on': point})
            decisions.write_bytes(filled)
            update = result(folder, 'update')
            assert any('더 바뀐 것 없음' in str(b.get('text', '')) for b in update)
            shown = {c['title']: c['badge'] for c in cards_of(update, '바뀐 노드')}      # 수정본 다섯 줄이 바꾸는 대상이 모두 보인다(삭제 갈래는 함께 지워진 노드도)
            five = [D.LAB_RENAMED[0], D.LAB_RETIRED[0], ':'.join(D.LAB_SENSOR_LIMIT[:2]), ':'.join(D.LAB_SENSOR_REMOVED[:2]), D.LAB_ALIAS_ADDED[0]]
            assert all(x in shown for x in five) and (sorted(shown) == sorted(five) if change == '남김' else shown[D.LAB_RETIRED[0]] == shown[':'.join(D.LAB_SENSOR_REMOVED[:2])] == '사라짐'), shown
            assert result(folder, 'update')[0]['state'] == 'ok'      # 한 번 더 실행해도 같은 화면(넣은 직후와 견준다)
            assert update[0]['kind'] == 'verdict' and update[0]['state'] == 'ok', update[0]
            assert not [b for b in update if b['kind'] == 'cards' and b['title'].startswith(('아직 쿼리가 없는', 'DB에서 아무것도'))], '처음 반영에서 받지 못했거나 아무것도 바꾸지 않은 수정본 줄이 있음'
            after = json.loads((folder / 'output/after_update.json').read_text(encoding='utf-8'))
            props = {n['props']['id']: n['props'] for n in after['nodes']}
            assert props[renamed]['name'] == new_name                      # 이름이 바뀐 설비는 같은 식별자로 남는다
            kinds = lambda g, label: sorted(n['props']['id'] for n in g['nodes'] if n['labels'] == [label])
            assert kinds(after, 'Part') == kinds(graph, 'Part') and kinds(after, 'Quantity') == kinds(graph, 'Quantity')   # 공용 대상은 어느 갈래에서도 남는다
            (lc, lt, limit, _), (rc, rt, _), (part, alias, *_) = D.LAB_SENSOR_LIMIT, D.LAB_SENSOR_REMOVED, D.LAB_ALIAS_ADDED
            assert props[f'{lc}:{lt}']['limit'] == float(limit) and isinstance(props[f'{lc}:{lt}']['limit'], float)      # 글자로 온 값을 수로 넣었다
            assert props[part]['other_codes'].count(alias) == 1                                                        # 새 표기는 한 번만 더해진다(두 번 반영해도)
            gone = f'{rc}:{rt}'
            if change == '남김':
                assert props[retired]['status'] == status and props[gone]['status'] == A.SENSOR_KEPT
                assert per_asset(after) == counted
                assert len(after['nodes']) == len(graph['nodes']) and len(after['rels']) == len(graph['rels'])
            else:
                assert retired not in props and gone not in props
                left = {a: dict(c, Sensor=c['Sensor'] - (a == rc)) for a, c in counted.items() if a != retired}
                assert per_asset(after) == left, (per_asset(after), left)      # 남은 설비의 대상은 떼어 낸 센서 하나 말고는 사라지지 않는다
                assert len(graph['nodes']) - len(after['nodes']) == 1 + sum(counted[retired].values()) + 1
            if change == '남김':      # 센서를 상태로 남기면 질문 1의 답이 달라져야 한다 — 쿼리가 그 상태를 돌려주게 고치기 전에는 기대 답의 상태 줄을 견주지 못한다(떼어 낸 센서가 붙어 있는 센서처럼 나오는 것을 「같음」으로 두지 않는다)
                expectation(folder, after=change)
                off = [r for b in result(folder, 'sensors') if b['kind'] == 'compare' for r in b['rows'] if r['state'] != '같음']
                assert len(off) == 1 and 'tag+status' in off[0]['key'] and off[0]['cells'][0][1].startswith('견줄 수 없음(쿼리 결과에 status 열이 없음'), off
                records.append({'kept_sensor_in_question_1': 'before the query returns the status', 'row': off[0]['key'], 'answer': off[0]['cells'][0][1]})
            finish(folder, change)
            usage[change] = equal_answers(result(folder, 'usage'))
            sensors[change] = equal_answers(result(folder, 'sensors'))
            if change == '남김':
                kept = ':'.join(D.LAB_SENSOR_REMOVED[:2]).split(':')[1] + '=' + A.SENSOR_KEPT
                assert any('tag+status' in k and kept in v for k, v in sensors[change].items()), sensors[change]
            assert usage[change] != before, (change, '수정본을 반영해도 사용 설비 조회의 답이 그대로')
            records.append({'change': change, 'initial_nodes': len(initial['nodes']), 'after_nodes': len(after['nodes']), 'after_rels': len(after['rels']),
                            'per_asset_after': per_asset(after), 'usage_before': before, 'usage_after': usage[change], 'sensors_after': sensors[change]})
            # 수정본 반영 뒤 모델을 한 번 더 넣으면: 남김은 그대로이고, 삭제는 지운 노드가 모델 파일에서 다시 생긴다(수정본을 다시 반영하면 다시 지워진다)
            again = result(folder, 'repeat')
            if change == '남김':
                assert again[0]['state'] == 'ok', again[0]
                records += wrong_choices_after_update(folder, renamed, new_name)
            else:
                back = [c['title'] for b in again if b['kind'] == 'cards' for c in b['items'] if c.get('badge') == '다시 생김']
                assert again[0]['state'] == 'bad' and retired in back and gone in back, (again[0], back)
                result(folder, 'update')
                result(folder, 'export')
                assert normalized(json.loads((folder / 'output/graph.json').read_text(encoding='utf-8'))) == normalized(after)
                records.append({'reload_after_delete': 'deleted nodes come back from the model file', 'came_back': len(back), 'update_again_restores': True})
            result(folder, 'export')
            result(folder, 'check')
            if change == '남김':
                # 새 프로세스로 DB를 다시 켜도 같은 폴더의 그래프가 유지되는지 확인한다.
                docker('stop', state['container'])
                result(folder, 'db')
                result(folder, 'export')
                saved = (folder / 'output/graph.json').read_bytes()
                assert normalized(json.loads(saved)) == normalized(after)
                for broken in ('duplicate-id', 'missing-endpoint', 'reverse-direction'):
                    damaged = copy.deepcopy(after)
                    if broken == 'duplicate-id':
                        damaged['nodes'].append(copy.deepcopy(damaged['nodes'][0]))
                    elif broken == 'missing-endpoint':
                        damaged['rels'][0]['b'] = 'not-in-graph'
                    else:
                        damaged['rels'][0]['a'], damaged['rels'][0]['b'] = damaged['rels'][0]['b'], damaged['rels'][0]['a']
                    (folder / 'output/graph.json').write_text(json.dumps(damaged), encoding='utf-8')
                    assert '구조 확인 필요' in command(folder, 'run.py', 'check', '--no-open', ok=False)
                    records.append({'broken': broken, 'rejected': True})
                (folder / 'output/graph.json').write_bytes(saved)
                state_path = folder / '.lab_connection.json'
                original = state_path.read_bytes()
                state_path.write_text(json.dumps(state | {'id': 'wrong-owner'}), encoding='utf-8')
                try:
                    assert '이 폴더의 랩 DB가 아닙니다' in command(folder, 'run.py', 'status', '--no-open', ok=False)
                finally:
                    state_path.write_bytes(original)
                records.append({'restart_preserves_graph': True, 'wrong_owner_rejected': True, 'empty_feature_rejected': True})
                records += wrong_update(folder)
        print(change + ' 실행·정리 통과', flush=True)
    records += my_model(starter, work)
    print('내 모델 실행·정리 통과', flush=True)
    assert usage['남김'] != usage['삭제'], '불용 결정 설비의 두 갈래가 같은 답을 냄'
    assert sensors['남김'] != sensors['삭제'], '목록에서 빠진 센서의 두 갈래가 같은 답을 냄'
    records.append({'decision': '목록에서 빠진 센서', 'changed_answers': {k: [sensors['남김'].get(k), sensors['삭제'].get(k)] for k in sensors['남김'] if sensors['남김'][k] != sensors['삭제'].get(k)}})
    records.append({'decision': '불용 결정 설비', 'changed_answers': {k: [usage['남김'].get(k), usage['삭제'].get(k)] for k in usage['남김'] if usage['남김'][k] != usage['삭제'].get(k)}})
    return records


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('folder', type=Path)
    args = parser.parse_args()
    base = ROOT / '작업/검사/session2-projects'
    base.mkdir(parents=True, exist_ok=True)
    with D.for_course('통합반'), tempfile.TemporaryDirectory(prefix='graph-trials-', dir=base) as temp:
        work = Path(temp).resolve()
        assert work.is_relative_to(base.resolve()) and work != base.resolve()
        records = trials(args.folder.resolve(), work)
        (base / 'graph-results.json').write_text(json.dumps({'kind': '실제 별도 DB·강사 참조; 학생 AI 또는 GUI 시험 아님', 'records': records, 'created_containers_removed': True}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'{len(records)}개 검증 통과')


if __name__ == '__main__':
    main()
