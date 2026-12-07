"""그래프 실습의 일반 처리 — 받은 모델 읽기, 쿼리 파일 나누기, 이 폴더의 랩 DB에 쿼리 보내기, 넣은 것을 모델과 짝짓기, 랩 DB 비우기, 질문의 답을 기대 답과 견주기.

누가 어떤 모델을 넣어도 같은 일을 한다. 클래스 · 관계 이름은 data/model/schema.json에서 읽고, 특정 이름을 모른다.
제공 코드 — 고치지 않는다.
"""
from pathlib import Path
import csv
import json
import math
import re
import urllib.error
import urllib.request

from app.utils.results import Stop, Blank, rel
from app.utils import db as local_db

ROOT = Path(__file__).resolve().parents[2]
DATA, MODEL, FEATURES, OUTPUT = ROOT / 'data', ROOT / 'data/model', ROOT / 'app/features', ROOT / 'output'
STATE = ROOT / '.lab_connection.json'
NAME = re.compile(r'[A-Za-z][A-Za-z0-9_]*')      # $이름으로 넘길 수 있는 이름(띄어쓰기 · 우리말이 없는 이름)
KIND = {'string': '글자', 'number': '수', 'date': '날짜'}
STORED = {'STRING': 'string', 'INTEGER': 'number', 'FLOAT': 'number', 'DATE': 'date'}      # 랩 DB의 valueType() → 스키마의 자료형
WIPE = re.compile(r'MATCH\s*\(\s*\w*\s*\)\s*(DETACH\s+)?DELETE', re.I)
PARAM = re.compile(r'\$`?(\w+)`?')
CONSTRAINT = re.compile(r'^\s*CREATE\s+CONSTRAINT\b', re.I)
WRITES = re.compile(r'\b(CREATE|MERGE|SET|DELETE|DETACH|REMOVE|DROP|FOREACH|LOAD\s+CSV)\b', re.I)
QUESTION = re.compile(r'^\s*//\s*질문(.*)$')
VALUE = '값'      # 질문 쿼리가 물을 값을 받는 매개변수 이름

#FROM_DESIGN#


# ───────────── 받은 모델 ─────────────
def model():
    """data/model의 두 파일 → (스키마, 그래프). 꼴이 어긋나면 파일과 까닭으로 멈춘다."""
    values = []
    for name in ('schema.json', 'graph.json'):
        path = MODEL / name
        if not path.is_file():
            raise Stop(f'{rel(path)}이 없습니다 — 모델 파일 두 개(schema.json · graph.json)를 함께 둡니다.')
        try:
            values.append(json.loads(path.read_bytes().decode('utf-8-sig')))
        except UnicodeDecodeError:
            raise Stop(f'{rel(path)}: UTF-8로 저장되지 않았습니다 — 받은 파일이나 설계 실습의 output/ 파일을 그대로 다시 넣습니다.')
        except json.JSONDecodeError as e:
            raise Stop(f'{rel(path)}:{e.lineno}: JSON으로 읽히지 않습니다({e.msg}) — 받은 파일이나 설계 실습의 output/ 파일을 그대로 다시 넣습니다.')
    schema, graph = values
    problems = shape(schema, graph)
    if problems:
        raise Stop(f'{rel(MODEL)}의 두 파일이 서로 맞지 않습니다 — ' + ' / '.join(problems[:5]))
    return schema, graph


def shape(schema, graph):
    if not isinstance(schema, dict) or not all(isinstance(schema.get(k), dict) for k in ('classes', 'relations', 'identity')):
        return ['schema.json에 classes · relations · identity가 없습니다']
    if not isinstance(graph, dict) or not isinstance(graph.get('nodes'), list) or not isinstance(graph.get('rels'), list):
        return ['graph.json에 nodes · rels 목록이 없습니다']
    out = [f'schema.json의 이름 「{n}」은 영어 · 숫자 · 밑줄로만 된 이름이어야 쿼리에서 그대로 씁니다' for n in [*schema['classes'], *schema['relations']] if not NAME.fullmatch(n)]
    out += [f'schema.json에 클래스와 관계가 같은 이름 「{n}」을 씁니다' for n in set(schema['classes']) & set(schema['relations'])]
    for name, r in schema['relations'].items():
        if not isinstance(r, dict) or r.get('from') not in schema['classes'] or r.get('to') not in schema['classes']:
            out.append(f'schema.json 관계 {name}의 from · to가 스키마의 클래스가 아닙니다')
    if out:
        return out
    ids = set()
    for i, n in enumerate(graph['nodes']):
        labels, props = n.get('labels'), n.get('props')
        if not (isinstance(labels, list) and len(labels) == 1 and labels[0] in schema['classes'] and isinstance(props, dict) and isinstance(props.get('id'), str)):
            out.append(f'graph.json nodes[{i}]의 labels가 스키마의 클래스 하나가 아니거나 id가 없습니다')
            continue
        if (labels[0], props['id']) in ids:
            out.append(f'graph.json nodes[{i}] — 식별자가 `{props["id"]}`인 {labels[0]} 노드가 둘입니다(ID 중복)')
        ids.add((labels[0], props['id']))
    for i, r in enumerate(graph['rels']):
        spec = schema['relations'].get(r.get('type'))
        if spec is None:
            out.append(f'graph.json rels[{i}] — 관계 이름 `{r.get("type")}`이 스키마에 없습니다')
        elif (spec['to'], r.get('a')) in ids and (spec['from'], r.get('b')) in ids and ((spec['from'], r.get('a')) not in ids or (spec['to'], r.get('b')) not in ids):
            out.append(f'graph.json rels[{i}] {r["type"]} — 시작 `{r["a"]}` → 종료 `{r["b"]}`로 적혀 시작과 종료가 뒤바뀌었습니다(관계 방향 — 스키마는 {spec["from"]} → {spec["to"]})')
        elif (spec['from'], r.get('a')) not in ids or (spec['to'], r.get('b')) not in ids:
            out.append(f'graph.json rels[{i}] {r.get("type")} — 시작 `{r.get("a")}` → 종료 `{r.get("b")}` 가운데 {spec["from"]} · {spec["to"]} 노드에 없는 쪽이 있습니다(시작 · 종료 노드 없음)')
    return out


def kinds_of(schema, cls):
    c = schema['classes'][cls]
    return {'id': 'string', **c.get('required', {}), **c.get('optional', {})}


def rows_by_name(graph):
    """{클래스 이름: [노드 속성 묶음], 관계 이름: [{'a', 'b', 'props'}]} — 넣는 쿼리에 $이름으로 넘기는 줄."""
    out = {}
    for n in graph['nodes']:
        out.setdefault(n['labels'][0], []).append(n['props'])
    for r in graph['rels']:
        out.setdefault(r['type'], []).append({'a': r['a'], 'b': r['b'], 'props': r.get('props', {})})
    return out


def model_counts(schema, graph):
    lines = rows_by_name(graph)
    return {name: len(lines.get(name, [])) for name in [*schema['classes'], *schema['relations']]}


# ───────────── 이 폴더의 랩 DB ─────────────
class LabDbOff(Stop):
    """랩 DB에 닿지 못함 — 할 일을 말하고 멈춘다."""


_ENDPOINT = None


def endpoint():
    global _ENDPOINT
    if _ENDPOINT:
        return _ENDPOINT
    if not STATE.is_file():
        raise LabDbOff('이 폴더의 랩 DB가 아직 없습니다 — 먼저 python run.py db를 실행합니다.')
    state = json.loads(STATE.read_text(encoding='utf-8'))
    try:
        info = json.loads(local_db.docker('inspect', state['container']))[0]
    except local_db.DockerOff as e:      # Docker Desktop이 꺼져 있다 — 컨테이너가 없는 것과 가른다
        raise LabDbOff(str(e))
    except RuntimeError:
        raise LabDbOff('이 폴더의 랩 DB가 이 PC의 Docker에 없습니다 — Docker Desktop이 켜져 있는지 보고 python run.py db로 다시 준비합니다.')
    if info['Config']['Labels'].get('hyd.practice.id') != state['id']:
        raise Stop('.lab_connection.json이 가리키는 DB가 이 폴더의 랩 DB가 아닙니다 — python run.py db로 다시 준비합니다.')
    if not info['State']['Running']:
        raise LabDbOff('랩 DB가 꺼져 있습니다 — python run.py db로 다시 켭니다.')
    mapping = info['NetworkSettings']['Ports']['7474/tcp'][0]
    if mapping['HostIp'] != '127.0.0.1':
        raise Stop('이 폴더 전용 랩 DB의 포트가 아닙니다.')
    _ENDPOINT = 'http://127.0.0.1:' + mapping['HostPort'] + '/db/neo4j/tx/commit'
    return _ENDPOINT


def send(statements):
    """[(쿼리, 매개변수)]를 한 트랜잭션으로 보낸다 → (결과 목록, 오류 또는 None). 오류가 나면 DB가 그 트랜잭션 전체를 되돌린다."""
    body = json.dumps({'statements': [{'statement': s, 'parameters': p, 'includeStats': True} for s, p in statements]}).encode()
    request = urllib.request.Request(endpoint(), body, {'Content-Type': 'application/json', 'Accept': 'application/json'})
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            data = json.loads(response.read())
    except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
        raise LabDbOff(f'랩 DB에 닿지 못했습니다({e}) — python run.py db로 다시 준비합니다.')
    errors = data.get('errors') or []
    return data.get('results', []), (errors[0] if errors else None)


def run(statements):
    results, error = send(statements)
    if error:
        raise RuntimeError(error.get('message', ''))
    return results


def rows(result):
    return [r['row'] for r in result['data']]


def quoted(name):
    return '`' + name.replace('`', '``') + '`'


def db_counts(schema):
    """{클래스 · 관계 이름: 랩 DB의 개수}, 스키마에 없는 레이블 · 관계 유형의 개수."""
    names = [*schema['classes'], *schema['relations']]
    queries = [(f'MATCH (n:{quoted(c)}) RETURN count(n)', {}) for c in schema['classes']] + \
              [(f'MATCH ()-[r:{quoted(t)}]->() RETURN count(r)', {}) for t in schema['relations']] + \
              [('MATCH (n) UNWIND labels(n) AS l RETURN l, count(*) ORDER BY l', {}), ('MATCH ()-[r]->() RETURN type(r), count(*) ORDER BY type(r)', {}),
               ('MATCH (n) WHERE size(labels(n)) = 0 RETURN count(n)', {})]
    res = run(queries)
    counts = {name: rows(r)[0][0] for name, r in zip(names, res)}
    extra_labels = {l: c for l, c in rows(res[len(names)]) if l not in schema['classes']}
    extra_types = {t: c for t, c in rows(res[len(names) + 1]) if t not in schema['relations']}
    bare_nodes = rows(res[len(names) + 2])[0][0]
    if bare_nodes:
        extra_labels['(레이블 없음)'] = bare_nodes
    return counts, extra_labels, extra_types


def db_total():
    res = run([('MATCH (n) RETURN count(n)', {}), ('MATCH ()-[r]->() RETURN count(r)', {})])
    return rows(res[0])[0][0], rows(res[1])[0][0]


# ───────────── 쿼리 파일 ─────────────
def read(path):
    if not path.is_file():
        raise Stop(f'{rel(path)}: 파일이 없습니다 — 받은 파일을 지우거나 이름을 바꾸지 않습니다.')
    data = path.read_bytes()
    try:
        return data.decode('utf-8-sig')
    except UnicodeDecodeError:
        for n, line in enumerate(data.split(b'\n'), 1):
            try:
                line.decode('utf-8')
            except UnicodeDecodeError:
                raise Stop(f'{rel(path)}:{n}: UTF-8로 저장되지 않은 글자가 있습니다 — Codex에게 「이 파일을 UTF-8로 다시 저장해 줘」라고 부탁합니다.')
        raise


def bare(text):
    """글자 값(따옴표 안)과 // 주석을 걷은 쿼리 — 낱말을 찾을 때 값 속의 낱말에 걸리지 않게."""
    text = re.sub(r"'(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\"", "''", text)
    return re.sub(r'//[^\n]*', '', text)


def statements(path, numbered=None):
    """쿼리 파일 → [(첫 줄 번호, 쿼리)]. 쿼리는 줄 끝 ;로 나뉜다. // 주석 줄과 빈 줄만 있는 곳은 건너뛴다.
    numbered = [(줄 번호, 글)] — 파일의 일부만 나눌 때."""
    lines = numbered if numbered is not None else list(enumerate(read(path).splitlines(), 1))
    parts, buf, start = [], [], None
    for n, line in lines:
        if not buf and (not line.strip() or line.strip().startswith('//')):
            continue
        if start is None:
            start = n
        buf.append(line)
        if bare(line).rstrip().endswith(';'):
            parts.append((start, '\n'.join(buf).rstrip().rstrip(';').rstrip()))
            buf, start = [], None
    if '\n'.join(buf).strip():
        parts.append((start, '\n'.join(buf).rstrip()))
    for n, s in parts:
        if WIPE.search(bare(s)):
            raise Stop(f'{rel(path)}:{n}: 노드를 모두 지우는 쿼리는 이 랩에서 실행하지 않습니다.')
    return parts


def first_line(text):
    return text.strip().splitlines()[0].strip()


# ───────────── 유일 제약 ─────────────
def constraints():
    """app/features/constraints.cypher의 쿼리를 하나씩 실행하고, 랩 DB에 걸린 제약을 클래스마다 짚는다."""
    schema, _ = model()
    path = FEATURES / 'constraints.cypher'
    parts = statements(path)
    if not parts:
        raise Blank(f'{rel(path)}에 유일 제약 쿼리를 적은 뒤 다시 실행합니다.')
    for n, s in parts:
        if not CONSTRAINT.match(s):
            raise Stop(f'{rel(path)}:{n}: 이 파일에는 제약을 거는 쿼리(CREATE CONSTRAINT …)만 둡니다 — 모델을 넣는 쿼리는 load.cypher에 씁니다.')
    done = []
    for k, (n, s) in enumerate(parts):      # 제약은 쿼리마다 따로 건다 — 앞의 것은 걸린 채 남는다
        results, error = send([(s, {})])
        if error:
            raise Stop(f'{rel(path)}:{n}: 이 쿼리에서 DB가 멈췄습니다 — {error.get("message", "")}'
                       + (f' 앞의 쿼리 {k}개는 이미 걸렸습니다.' if k else ''))
        done.append((n, first_line(s), results[0]['stats'].get('constraints_added', 0)))
    have = rows(run([('SHOW CONSTRAINTS YIELD name, type, entityType, labelsOrTypes, properties RETURN name, type, entityType, labelsOrTypes, properties ORDER BY name', {})])[0])
    cover = {}
    for cls in schema['classes']:
        mine = [r for r in have if r[2] == 'NODE' and r[3] == [cls]]
        unique = [r for r in mine if r[1] == 'UNIQUENESS' and r[4] == ['id']]
        cover[cls] = {'unique_id': [r[0] for r in unique], 'other': [f'{r[0]}({r[1]} · {", ".join(r[4])})' for r in mine if r not in unique]}
    stray = [f'{r[0]}({" · ".join(r[3])})' for r in have if not (r[2] == 'NODE' and len(r[3]) == 1 and r[3][0] in schema['classes'])]
    return {'schema': schema, 'done': done, 'cover': cover, 'stray': stray}


# ───────────── 넣기 ─────────────
def load():
    """app/features/load.cypher의 쿼리를 한 트랜잭션으로 실행한다. 쿼리마다 $클래스이름 · $관계이름 자리에 모델의 줄을 넘긴다.
    넣은 뒤 ① 개수 ② 관계의 시작 → 종료 레이블 ③ 속성마다 스키마의 자료형과 DB에 든 값의 종류를 모델과 짝짓는다."""
    schema, graph = model()
    path = FEATURES / 'load.cypher'
    parts = statements(path)
    if not parts:
        raise Blank(f'{rel(path)}에 모델을 넣는 쿼리를 적은 뒤 다시 실행합니다.')
    lines = rows_by_name(graph)
    names = [*schema['classes'], *schema['relations']]
    listed = f'(이 모델의 클래스: {" · ".join(schema["classes"])} / 관계: {" · ".join(schema["relations"])})'
    plan = []
    for n, s in parts:
        if CONSTRAINT.match(s):
            raise Stop(f'{rel(path)}:{n}: 제약을 거는 쿼리는 constraints.cypher에 둡니다.')
        used = list(dict.fromkeys(PARAM.findall(bare(s))))
        if not used:
            raise Stop(f'{rel(path)}:{n}: 이 쿼리는 모델의 줄을 받지 않습니다 — 모델의 줄은 $클래스이름 · $관계이름으로 받습니다{listed}.')
        unknown = [u for u in used if u not in names]
        if unknown:
            raise Stop(f'{rel(path)}:{n}: ${unknown[0]}는 이 모델에 없는 이름입니다 — 이름은 data/model/schema.json에 적힌 그대로 씁니다{listed}.')
        plan.append((n, s, {u: lines.get(u, []) for u in used}))
    before = db_total()
    results, error = send([(s, p) for _, s, p in plan])
    if error:
        n = plan[min(len(results), len(plan) - 1)][0]
        raise Stop(f'{rel(path)}:{n}: 이 쿼리에서 DB가 멈췄습니다 — {error.get("message", "")} '
                   '넣는 쿼리는 한 번에 실행하므로 이번 실행으로 랩 DB에 바뀐 것은 없습니다.')
    done = [(n, first_line(s), ' · '.join(f'${u} {len(p[u])}줄' for u in p), changed(r['stats'])) for (n, s, p), r in zip(plan, results)]
    return {'schema': schema, 'graph': graph, 'done': done, 'before': before, 'after': db_total(), **inside(schema, graph)}


def changed(stats):
    words = {'nodes_created': '노드 생김', 'relationships_created': '관계 생김', 'properties_set': '속성 씀', 'labels_added': '레이블 붙음',
             'nodes_deleted': '노드 지움', 'relationship_deleted': '관계 지움'}
    said = [f'{w} {stats[k]}' for k, w in words.items() if stats.get(k)]
    return ' · '.join(said) or '바뀐 것 없음'


def inside(schema, graph):
    """랩 DB에 들어간 것을 모델과 짝짓는다 — 개수 · 관계의 시작과 종료 레이블 · 속성의 자료형."""
    want = model_counts(schema, graph)
    have, extra_labels, extra_types = db_counts(schema)
    counts = [(name, want[name], have.get(name, 0)) for name in want]
    props = [(cls, p) for cls in schema['classes'] for p in kinds_of(schema, cls)]
    queries = [(f'MATCH (a)-[r:{quoted(t)}]->(b) RETURN labels(a), labels(b), count(*) ORDER BY count(*) DESC', {}) for t in schema['relations']]
    queries += [(f'MATCH (n:{quoted(cls)}) WHERE n.{quoted(p)} IS NOT NULL RETURN valueType(n.{quoted(p)}), count(*) ORDER BY count(*) DESC', {}) for cls, p in props]
    queries += [(f'MATCH (n:{quoted(cls)}) UNWIND keys(n) AS k RETURN k, count(*) ORDER BY k', {}) for cls in schema['classes']]
    res = run(queries)
    ends = []
    for t, r in zip(schema['relations'], res):
        spec = schema['relations'][t]
        for a, b, c in rows(r):
            ends.append({'type': t, 'from': ' · '.join(a) or '(레이블 없음)', 'to': ' · '.join(b) or '(레이블 없음)', 'count': c,
                         'ok': a == [spec['from']] and b == [spec['to']], 'want': f'{spec["from"]} → {spec["to"]}'})
    stored, offset, filled = [], len(schema['relations']), model_values(graph)
    for (cls, p), r in zip(props, res[offset:offset + len(props)]):
        want_kind = kinds_of(schema, cls)[p]
        got = rows(r)
        db_n = sum(c for _, c in got)
        stored.append({'class': cls, 'prop': p, 'schema': KIND.get(want_kind, want_kind), 'db': ' · '.join(f'{word(t)} {c}' for t, c in got) or '값 없음',
                       'db_n': db_n, 'model_n': filled.get((cls, p), 0),
                       'kind_ok': all(STORED.get(raw(t)) == want_kind for t, _ in got), 'count_ok': db_n == filled.get((cls, p), 0)})
    unknown_props = []
    for cls, r in zip(schema['classes'], res[offset + len(props):]):
        known = kinds_of(schema, cls)
        unknown_props += [(cls, k, c) for k, c in rows(r) if k not in known]
    return {'counts': counts, 'extra_labels': extra_labels, 'extra_types': extra_types, 'ends': ends, 'stored': stored, 'unknown_props': unknown_props}


def raw(value_type):
    return value_type.replace(' NOT NULL', '').strip()


def word(value_type):
    t = raw(value_type)
    return KIND.get(STORED.get(t), t)


def model_values(graph):
    """(클래스, 속성) → 모델에서 그 속성에 값이 있는 노드 수."""
    out = {}
    for n in graph['nodes']:
        for k, v in n['props'].items():
            if v is not None and v != '':
                out[(n['labels'][0], k)] = out.get((n['labels'][0], k), 0) + 1
    return out


def surplus(counts, extra_labels, extra_types, ends):
    """받은 모델보다 랩 DB에 더 들어간 것(개수가 많음 · 모델에 없는 이름 · 거꾸로 그은 관계) — 넣는 쿼리를 고쳐 다시 넣어도 랩 DB에 남는다."""
    return [n for n, want, have in counts if have > want] + list(extra_labels) + list(extra_types) + sorted({e['type'] for e in ends if not e['ok']})


# ───────────── 랩 DB 비우기 ─────────────
def clear():
    """이 폴더의 랩 DB에서 노드와 관계를 모두 지운다. 유일 제약은 그대로 둔다 — 넣는 쿼리를 고친 뒤 앞에서 더 들어간 것을 걷고 다시 넣을 때 쓴다."""
    schema, graph = model()
    before = db_total()
    run([('MATCH (n) DETACH DELETE n', {})])
    kept = rows(run([('SHOW CONSTRAINTS YIELD name RETURN count(*)', {})])[0])[0][0]
    return {'schema': schema, 'graph': graph, 'before': before, 'after': db_total(), 'constraints': kept}


# ───────────── 질문 ─────────────
def question_queries():
    """app/features/questions.cypher → {번호: (첫 줄 번호, 쿼리)}. 「// 질문 N」 줄 아래 쿼리 하나씩."""
    path = FEATURES / 'questions.cypher'
    blocks, current = {}, None
    for n, line in enumerate(read(path).splitlines(), 1):
        m = QUESTION.match(line)
        if m:
            number = m.group(1).strip()
            if not number.isdigit():
                raise Stop(f'{rel(path)}:{n}: 질문 머리는 「// 질문 1」처럼 번호를 숫자로만 적습니다(지금: 「{line.strip()}」).')
            if int(number) in blocks:
                raise Stop(f'{rel(path)}:{n}: 질문 {number}이 {blocks[int(number)][0]}줄에도 있습니다 — 질문 하나에 쿼리 하나만 둡니다.')
            current = int(number)
            blocks[current] = (n, [])
            continue
        if current is None:
            if line.strip() and not line.strip().startswith('//'):
                raise Stop(f'{rel(path)}:{n}: 쿼리 위에 「// 질문 번호」 줄이 없습니다 — 쿼리마다 바로 위에 「// 질문 1」처럼 적습니다.')
            continue
        blocks[current][1].append((n, line))
    out = {}
    for number, (head, body) in blocks.items():
        parts = statements(path, body)
        if not parts:
            continue      # 머리만 적고 아직 쿼리가 없다
        if len(parts) > 1:
            raise Stop(f'{rel(path)}:{parts[1][0]}: 질문 {number}에 쿼리가 둘 이상입니다 — 질문 하나에 쿼리 하나만 두고 쿼리 끝에 ;를 붙이며, 다음 질문 앞에는 「// 질문 번호」 줄을 둡니다.')
        out[number] = parts[0]
    return out


NODE = re.compile(r'\(\s*(?P<var>[A-Za-z_]\w*)?\s*(?::\s*`?(?P<label>[A-Za-z_]\w*)`?)?[^()]*\)')
LINK = re.compile(r'^\s*(?P<left><)?-\s*(?:\[\s*(?P<var>[A-Za-z_]\w*)?\s*(?::\s*`?(?P<type>[A-Za-z_]\w*)`?)?[^\[\]]*\])?\s*-(?P<right>>)?\s*$')


def pattern(query):
    """쿼리의 패턴에 적힌 레이블과 관계 → (레이블 목록, [(관계 이름, 왼쪽 레이블, 오른쪽 레이블, 화살표 '→' · '←' · '-')]).
    변수에 붙인 레이블은 쿼리 안의 다른 패턴에서도 그 변수로 이어 읽는다. 읽지 못한 자리는 None."""
    text = bare(query)
    found = list(NODE.finditer(text))
    labels = {}
    for m in found:
        if m.group('var') and m.group('label'):
            labels.setdefault(m.group('var'), m.group('label'))
    label = lambda m: m.group('label') or labels.get(m.group('var'))
    links = []
    for a, b in zip(found, found[1:]):
        between = LINK.match(text[a.end():b.start()])
        if between and between.group('type'):
            way = '→' if between.group('right') and not between.group('left') else '←' if between.group('left') and not between.group('right') else '-'
            links.append((between.group('type'), label(a), label(b), way))
    return list(dict.fromkeys(x for x in (label(m) for m in found) if x)), links


WHERE_PART = re.compile(r'\bWHERE\b(.*?)(?=\b(?:RETURN|WITH|ORDER|MATCH|OPTIONAL|UNWIND|CALL)\b|$)', re.I | re.S)
PROPERTY = re.compile(r'\b([A-Za-z_]\w*)\s*\.\s*`?([A-Za-z_]\w*)`?')


def condition_props(schema, query):
    """쿼리의 WHERE 조건에 쓴 속성 가운데 스키마 자료형이 글자가 아닌 것 → [(레이블, 속성, 스키마 자료형)]. 물을 값($값)은 글자로 넘어오므로 이런 속성과 견주는 곳이 0줄의 까닭일 수 있다."""
    text = bare(query)
    labels = {}
    for m in NODE.finditer(text):
        if m.group('var') and m.group('label'):
            labels.setdefault(m.group('var'), m.group('label'))
    out = []
    for part in WHERE_PART.findall(text):
        for var, prop in PROPERTY.findall(part):
            cls = labels.get(var)
            kind = kinds_of(schema, cls).get(prop) if cls in schema['classes'] else None
            if kind and kind != 'string' and (cls, prop, kind) not in out:
                out.append((cls, prop, kind))
    return out


def stored_kinds(props):
    """[(레이블, 속성, 스키마 자료형)] → 같은 차례로 랩 DB에 든 값의 종류 글(「날짜」 · 「글자 4」 같은 것)."""
    if not props:
        return []
    res = run([(f'MATCH (n:{quoted(cls)}) WHERE n.{quoted(p)} IS NOT NULL RETURN valueType(n.{quoted(p)}), count(*) ORDER BY count(*) DESC', {}) for cls, p, _ in props])
    return [' · '.join(f'{word(t)} {c}' for t, c in rows(r)) or '값 없음' for r in res]


def shown(value):
    """DB가 돌려준 값 → 견줄 글. 값 없음(null)은 「없음」."""
    if value is None or value == '':
        return NONE
    if isinstance(value, bool):
        return str(value).lower()
    if isinstance(value, float):
        return '%g' % value
    if isinstance(value, list):
        return ' · '.join(shown(v) for v in value)
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def ask(number=None):
    """질문마다 쿼리를 물을 값마다 돌려, 결과 줄을 기대 답과 줄 수까지 견준다. 물을 값은 기대 답 표의 물을_값 칸에서 가져온다.
    → (스키마, 질문 결과 목록, 아직 묻지 않는 기대 답). 질문마다 verdict(같음 · 다름 · 못 물음)는 결과와 기대 답을 견준 것이고,
    problems는 기대 답 표에서 볼 곳(꼴 · 근거 확인)이다 — 둘은 따로 보인다.
    아직 묻지 않는 기대 답 = 번호 없이 물었을 때 questions.cypher에 아직 쿼리가 없는 번호의 기대 답 줄 {'numbers': [번호], 'rows': 줄 수} 또는 None — 걸림이 아니라 알림이다.
    번호를 주어 물으면 그 번호의 줄만 견주고 다른 번호의 줄은 보지 않는다(설계 실습의 제공 코드와 같은 꼴)."""
    schema, _ = model()
    path = FEATURES / 'questions.cypher'
    queries = question_queries()
    if not queries:
        raise Blank(f'{rel(path)}에 「// 질문 1」 줄과 그 아래 쿼리를 적은 뒤 다시 실행합니다.')
    asked = set(queries)
    if number is not None:
        if number not in queries:
            raise Stop(f'{rel(path)}에 「// 질문 {number}」 쿼리가 없습니다(있는 번호: {", ".join(map(str, sorted(queries)))}).')
        queries = {number: queries[number]}
    expected = expected_rows()
    tables = data_tables()
    later = [e for e in expected if e['no'] not in asked] if number is None else []
    pending = {'numbers': sorted({e['no'] for e in later}), 'rows': len(later)} if later else None
    results = []
    for no, (line, query) in sorted(queries.items()):
        mine = [e for e in expected if e['no'] == no]
        values = list(dict.fromkeys(e['value'] for e in mine))
        used, links = pattern(query)
        res = {'no': no, 'line': line, 'query': query, 'values': [], 'problems': [], 'labels': used, 'links': links, 'columns': [], 'typed': []}
        try:
            if WRITES.search(bare(query)):
                raise Stop(f'{rel(path)}:{line}: 묻는 쿼리에는 그래프를 바꾸는 절(CREATE · MERGE · SET · DELETE …)을 쓰지 않습니다.')
            params = list(dict.fromkeys(PARAM.findall(bare(query))))
            if params != [VALUE]:
                raise Stop(f'{rel(path)}:{line}: 물을 값은 ${VALUE} 하나로 받습니다' + (f'(지금 쿼리의 매개변수: {", ".join("$" + p for p in params)}).' if params else ' — 지금 쿼리에는 매개변수가 없습니다.'))
            if not values:
                raise Stop(f'{rel(FEATURES / "expected.csv")}에 질문 {no}의 기대 답 줄이 없습니다 — 물을 값은 기대 답 표의 물을_값 칸에서 가져오므로 기대 답부터 적습니다.')
            for value in values:
                got_db, error = send([(query, {VALUE: value})])
                if error:
                    raise Stop(f'{rel(path)}:{line}: 이 쿼리에서 DB가 멈췄습니다 — {error.get("message", "")}')
                res['columns'] = got_db[0]['columns']
                got = [tuple(shown(v) for v in row) for row in rows(got_db[0])]
                want = [e for e in mine if e['value'] == value]
                for e in want:
                    if len(e['answer']) != len(res['columns']):
                        res['problems'].append(f'{rel(FEATURES / "expected.csv")}:{e["line"]}: 답의 값이 {len(e["answer"])}개인데 쿼리는 열 {len(res["columns"])}개를 돌려줍니다 — '
                                               '쿼리가 돌려주는 열의 개수와 차례를 기대 답의 값 차례와 맞춥니다.')
                    res['problems'] += evidence(e, tables)
                exp_count, got_count = count([e['answer'] for e in want]), count(got)
                res['values'].append({'value': value, 'expected': len(want), 'got': len(got), 'rows': got,
                                      'only_expected': {k: (exp_count[k], got_count.get(k, 0)) for k in exp_count if exp_count[k] > got_count.get(k, 0)},
                                      'only_result': {k: (exp_count.get(k, 0), got_count[k]) for k in got_count if got_count[k] > exp_count.get(k, 0)}})
            if any(v['got'] == 0 and v['expected'] for v in res['values']):      # 0줄 — 조건에 쓴 날짜 · 수 속성이 스키마와 랩 DB에서 어떤 종류인지 함께 보인다
                props = condition_props(schema, query)
                res['typed'] = [(cls, p, KIND.get(kind, kind), db) for (cls, p, kind), db in zip(props, stored_kinds(props))]
            # 판정은 결과 줄과 기대 답 줄을 견준 것만으로 정한다. 기대 답 표의 꼴 · 근거(problems)는 다른 일이라 판정에 섞지 않고 따로 알린다(actions.ask)
            same = all(not v['only_expected'] and not v['only_result'] for v in res['values'])
            res['verdict'] = '같음' if same else '다름'
        except Stop as exc:
            res['verdict'], res['reason'] = '못 물음', str(exc)
        results.append(res)
    return schema, results, pending


def unknown_names(schema, labels, links):
    """쿼리에 적힌 레이블 · 관계 이름 가운데 스키마에 없는 것."""
    out = [f'레이블 {l}는 schema.json의 클래스에 없습니다' for l in labels if l not in schema['classes']]
    out += [f'관계 {t}는 schema.json의 관계에 없습니다' for t in dict.fromkeys(t for t, *_ in links) if t not in schema['relations']]
    return out
