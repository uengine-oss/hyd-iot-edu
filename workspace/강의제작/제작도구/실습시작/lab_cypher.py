"""이 폴더 전용 랩 DB(lab_db.py가 켠 컨테이너)에 Cypher를 실행하는 도구. 포털 DB에 접속하지 않는다.
사용:
  python lab_cypher.py model                         설비 모델과 조치 기준(SOP 구조 · 조건표) 적재(입출력_계약.md 2절 — 그 파일이 있는 실습만)
  python lab_cypher.py load 결과/<적재 파일>.cypher    적재 파일의 문장마다 머리 주석 `// 넣을 것: <종류 또는 관계>`의 행을 $rows로 넘겨 실행
                                                    (행은 입력/graph.json — 결과/내_모델/graph.json이 있으면 그것)
  python lab_cypher.py run 결과/<파일>.cypher          파일의 문장을 차례로 실행(문장은 줄 끝 ; 로 구분). $ 자리가 있는 문장은 query로
  python lab_cypher.py query 결과/<파일>.cypher [<번호>] [--param 이름=값 …]
                                                    `// 질문 <번호>` 아래 조회 하나(번호 없으면 전부)를 $ 자리에 값을 넣어 실행
                                                    (값은 글 하나 — 여럿을 넘길 때는 쿼리가 빈칸으로 나눠 쓴다: --param "이름=값1 값2")
  python lab_cypher.py count                         전체 · 종류별 노드 수와 관계별 수
  python lab_cypher.py export 결과/<파일>.json         그래프를 graph.json과 같은 꼴로 내보냄(결과/남은_질문.json이 있으면 함께)
  python lab_cypher.py diff 결과/<전>.json 결과/<후>.json  두 내보내기를 견줘 늘어남 · 사라짐 · 속성 바뀜을 보임
전체를 지우는 문장(MATCH (n) DETACH DELETE 꼴)은 실행하지 않는다. 결과/내_입력/에 입력/과 같은 이름의 파일이 있으면 model은 그 파일을 쓴다.
"""
from pathlib import Path
import csv, io, ipaddress, json, re, sys, urllib.parse, urllib.request, urllib.error

HERE = Path(__file__).resolve().parent
STATE = HERE / '랩_연결.json'
_DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))      # 프록시를 거치지 않는 연결(open_url)


def open_url(request, timeout):
    """urllib.request.urlopen과 같되, 이 PC 안(localhost · 127.0.0.0/8 · ::1)으로 가는 요청은 프록시를 거치지 않는다 — 학교 · 회사망의 프록시 설정(HTTP_PROXY · 윈도우 시스템 프록시)은
    로컬 주소까지 프록시로 보내(NO_PROXY가 없으면 127.0.0.1 · localhost도, 윈도우의 <local>은 점 없는 이름만 뺀다) 랩 DB · 이 PC의 서버에 닿지 못하게 한다.
    바깥으로 가는 요청은 그 설정을 그대로 따른다."""
    url = request.full_url if isinstance(request, urllib.request.Request) else str(request)
    host = (urllib.parse.urlsplit(url).hostname or '').lower()
    try:
        local = host == 'localhost' or host.endswith('.localhost') or ipaddress.ip_address(host).is_loopback
    except ValueError:
        local = False
    return (_DIRECT.open if local else urllib.request.urlopen)(request, timeout=timeout)

WIPE = re.compile(r'MATCH\s*\(\s*\w*\s*\)\s*(DETACH\s+)?DELETE', re.I)
PARAM = re.compile(r'\$(\w+)')
TARGET = re.compile(r'^\s*//\s*넣을 것:\s*(\S+)\s*$')
QUESTION = re.compile(r'^\s*//\s*질문\s*(\S+)')
CONSTRAINT = re.compile(r'^\s*CREATE\s+CONSTRAINT\b', re.I)


class LabDbOff(RuntimeError):
    """랩 DB에 닿지 못함 — 결과 화면이 「랩 DB 꺼짐」으로 알린다."""


def source(rel):
    mine = HERE / '결과/내_입력' / rel
    return mine if mine.is_file() else HERE / '입력' / rel


def model_graph():
    """적재할 graph.json — 결과/내_모델/graph.json이 있으면 그것, 없으면 입력/graph.json."""
    mine = HERE / '결과/내_모델/graph.json'
    path = mine if mine.is_file() else HERE / '입력/graph.json'
    return path, json.loads(path.read_text(encoding='utf-8-sig'))


def endpoint():
    if not STATE.is_file():
        raise LabDbOff('랩 DB 꺼짐 — 랩_연결.json이 없습니다. 먼저 python lab_db.py 를 실행하세요.')
    return json.loads(STATE.read_text(encoding='utf-8'))['http'] + '/db/neo4j/tx/commit'


def cypher(statements):
    body = json.dumps({'statements': [{'statement': s, 'parameters': p, 'includeStats': True} for s, p in statements]}).encode()
    req = urllib.request.Request(endpoint(), body, {'Content-Type': 'application/json', 'Accept': 'application/json'})
    try:
        with open_url(req, timeout=60) as r:
            data = json.loads(r.read())
    except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
        raise LabDbOff(f'랩 DB 꺼짐 — 연결하지 못했습니다({e}). python lab_db.py 로 DB를 다시 준비하세요.')
    if data.get('errors'):
        raise RuntimeError('; '.join(e.get('message', '') for e in data['errors']))
    return data['results']


def rows_of(result):
    return result['columns'], [r['row'] for r in result['data']]


def show(result):
    cols, rows = rows_of(result)
    if cols:
        print(' | '.join(cols))
        for row in rows[:50]:
            print(' | '.join(json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v for v in row))
        if len(rows) > 50:
            print(f'… 외 {len(rows) - 50}행')
        print(f'({len(rows)}행)')
    stats = {k: v for k, v in result.get('stats', {}).items() if isinstance(v, int) and v}
    if stats:
        print('변경:', stats)


def table_rows():
    lines = [x for x in source('조건표.csv').read_text(encoding='utf-8-sig').splitlines() if x.strip()]
    return list(csv.DictReader(io.StringIO('\n'.join(lines))))


def model():
    graph = json.loads(source('모델/graph.json').read_text(encoding='utf-8'))
    sop = json.loads(source('sop.json').read_text(encoding='utf-8'))
    stmts = []
    by_label = {}
    for n in graph['nodes']:
        by_label.setdefault(n['labels'][0], []).append(n['props'])
    stmts += [(f'UNWIND $rows AS p MERGE (n:`{label}` {{id:p.id}}) SET n += p', {'rows': rows}) for label, rows in by_label.items()]
    by_type = {}
    for r in graph['rels']:
        by_type.setdefault(r['type'], []).append({'a': r['a'], 'b': r['b'], 'props': r['props']})
    stmts += [(f'UNWIND $rows AS r MATCH (a {{id:r.a}}), (b {{id:r.b}}) MERGE (a)-[x:`{t}`]->(b) SET x += r.props', {'rows': rows}) for t, rows in by_type.items()]
    stmts.append(('UNWIND $rows AS p MERGE (n:FailureMode {id:p.id}) SET n += p', {'rows': sop['failure_modes']}))
    stmts.append(('UNWIND $rows AS p MERGE (n:Cause {id:p.id}) SET n += p', {'rows': sop['causes']}))
    skills, steps, acts, checks = [], [], [], []
    for s in sop['sops']:
        skills.append({'id': s['id'], 'name': s['name'], 'kind': s['kind'], 'codes': s['codes'], 'source': s['source'],
                       'apply_conditions': [x['text'] for x in s['apply_conditions']], 'prohibitions': [x['text'] for x in s['prohibitions']],
                       'completion': [x['text'] for x in s['completion']], 'approval_role': s['approval']['role'], 'approval_source': s['approval']['source']})
        steps += [{'skill': s['id'], 'props': {'id': f'{s["id"]}:{st["order"]}', 'order': st['order'], 'text': st['text'], 'source': st['source']}} for st in s['steps']]
        acts += [{'skill': s['id'], 'to': c} for c in s['model_refs'].get('components', [])]
        checks += [{'skill': s['id'], 'to': c} for c in s['model_refs'].get('sensors', [])]
    stmts.append(('UNWIND $rows AS p MERGE (n:Skill {id:p.id}) SET n += p', {'rows': [{k: v for k, v in x.items() if v is not None} for x in skills]}))
    stmts.append(('UNWIND $rows AS r MATCH (s:Skill {id:r.skill}) MERGE (t:Step {id:r.props.id}) SET t += r.props MERGE (s)-[:HAS_STEP]->(t)', {'rows': steps}))
    stmts.append(('UNWIND $rows AS r MATCH (s:Skill {id:r.skill}), (c {id:r.to}) MERGE (s)-[:ACTS_ON]->(c)', {'rows': acts}))
    stmts.append(('UNWIND $rows AS r MATCH (s:Skill {id:r.skill}), (c {id:r.to}) MERGE (s)-[:CHECKS]->(c)', {'rows': checks}))
    for t in sorted({r['type'] for r in sop['relations']}):
        rows = [{'a': r['from'], 'b': r['to'], 'source': r.get('source')} for r in sop['relations'] if r['type'] == t]
        stmts.append((f'UNWIND $rows AS r MATCH (a {{id:r.a}}), (b {{id:r.b}}) MERGE (a)-[x:`{t}`]->(b) SET x.source = r.source', {'rows': rows}))
    rules, outputs = {}, {}
    for r in table_rows():
        rule = rules.setdefault(r['rule_id'], {'id': r['rule_id'], 'effect': r['result'], 'penalty_manwon': r['penalty_manwon'] or None, 'conditions': {}})
        rule['conditions'].setdefault(r['condition_index'], f'{r["input"]} {r["operator"]} {r["value"]} {r["unit"]}'.strip())
        outputs[(r['rule_id'], r['action'])] = {'rule': r['rule_id'], 'skill': r['action'], 'reason': r['reason'], 'source_section': r['source_section']}
    rows = [{'id': x['id'], 'effect': x['effect'], 'when': ' AND '.join(x['conditions'][k] for k in sorted(x['conditions'])),
             **({'penalty_manwon': float(x['penalty_manwon'])} if x['penalty_manwon'] else {})} for x in rules.values()]
    stmts.append(('UNWIND $rows AS p MERGE (n:Rule {id:p.id}) SET n += p', {'rows': rows}))
    stmts.append(('UNWIND $rows AS r MATCH (a:Rule {id:r.rule}), (b:Skill {id:r.skill}) MERGE (a)-[x:OUTPUTS]->(b) SET x.reason = r.reason, x.source_section = r.source_section',
                  {'rows': list(outputs.values())}))
    cypher(stmts)
    print(f'설비 모델과 조치 기준 적재: 설비 모델 노드 {len(graph["nodes"])}개 · 관계 {len(graph["rels"])}개, SOP {len(skills)}개 · 단계 {len(steps)}개, 규칙 {len(rows)}개 입력(다시 실행해도 늘지 않음)')
    count()


def statements(text):
    """[(첫 줄 번호, 문장, 앞 주석 줄들)]. 문장은 줄 끝 ; 로 나뉘고, 문장 앞 주석(// …)은 그 문장의 머리로 함께 돌려준다."""
    parts, buf, notes, start = [], [], [], None
    for n, line in enumerate(text.splitlines(), 1):
        if line.strip().startswith('//') and not buf:
            notes.append(line)
            continue
        if not buf and not line.strip():
            continue
        if start is None:
            start = n
        buf.append(line)
        if line.rstrip().endswith(';'):
            parts.append((start, '\n'.join(buf).rstrip().rstrip(';'), notes))
            buf, notes, start = [], [], None
    if '\n'.join(buf).strip():
        parts.append((start, '\n'.join(buf), notes))
    return parts


def guard(path, parts):
    for line, s, _ in parts:
        if WIPE.search(s):
            raise RuntimeError(f'{path}:{line}: 전체를 지우는 문장은 이 랩에서 실행하지 않습니다. 필요한 대상만 고치세요.')


def read(path):
    """UTF-8로 저장된 글만 읽는다. 다른 글자표로 저장된 파일은 조용히 바꿔 읽지 않고 그 줄을 짚고 멈춘다."""
    p = Path(path)
    if not p.is_file():
        raise RuntimeError(f'{path}: 파일이 없습니다.')
    data = p.read_bytes()
    try:
        return data.decode('utf-8-sig')
    except UnicodeDecodeError:
        for n, line in enumerate(data.split(b'\n'), 1):
            try:
                line.decode('utf-8')
            except UnicodeDecodeError:
                raise RuntimeError(f'{path}:{n}: UTF-8로 저장되지 않은 글자가 있습니다 — Codex에게 「이 파일을 UTF-8로 다시 저장해 줘」라고 부탁합니다(한글이 다른 글자표로 저장됐습니다).')
        raise


TYPE_NAMES = {'글자': 'string', '수': 'number', '날짜': 'date', '목록': 'list'}
ADDITIONS = '결과/스키마_추가.csv'


def schema_in_use():
    """지금 쓰는 모델의 스키마(schema.json)에, 내가 더하기로 정한 속성(결과/스키마_추가.csv — 그 파일이 있는 랩만)을 얹은 것. 꼴이 어긋난 줄은 파일:줄로 짚고 멈춘다."""
    path, _ = model_graph()
    schema = json.loads(read(path.with_name('schema.json')))
    more = HERE / ADDITIONS
    if not more.is_file():
        return schema
    lines = [(n, x) for n, x in enumerate(read(more).splitlines(), 1) if x.strip() and not x.lstrip().startswith('#')]
    need = ['클래스', '속성', '자료형', '필수', '근거']
    if not lines or [c.strip() for c in next(csv.reader([lines[0][1]]))] != need:
        raise RuntimeError(f'{ADDITIONS}: 열 이름이 ' + ','.join(need) + '이어야 합니다(받은 빈 틀의 열 이름을 바꾸지 않습니다).')
    for n, x in lines[1:]:
        cells = [c.strip() for c in next(csv.reader([x]))]
        if len(cells) != len(need):
            raise RuntimeError(f'{ADDITIONS}:{n}: 칸 수({len(cells)})가 열 이름({len(need)}칸)과 다릅니다 — 값 안에 쉼표가 있으면 그 값을 큰따옴표로 감쌉니다.')
        label, name, kind, required, why = cells
        spec = schema['classes'].get(label)
        if spec is None:
            raise RuntimeError(f'{ADDITIONS}:{n}: 클래스 「{label}」 — 지금 모델의 클래스(레이블)는 {" · ".join(sorted(schema["classes"]))}입니다.')
        if not re.fullmatch(r'[a-z][a-z0-9_]*', name) or name == 'id':
            raise RuntimeError(f'{ADDITIONS}:{n}: 속성 「{name}」 — 속성 이름은 영어 소문자 · 숫자 · 밑줄로 씁니다(id는 식별자 자리라 쓰지 않습니다).')
        if name in spec.get('required', {}) or name in spec.get('optional', {}):
            raise RuntimeError(f'{ADDITIONS}:{n}: {label}에는 속성 「{name}」이 이미 있습니다 — 여기에는 스키마에 없던 속성만 적습니다.')
        if kind not in TYPE_NAMES or required not in ('예', '아니오'):
            raise RuntimeError(f'{ADDITIONS}:{n}: 자료형은 {" · ".join(TYPE_NAMES)} 가운데 하나, 필수는 예 · 아니오 가운데 하나입니다.')
        if not why:
            raise RuntimeError(f'{ADDITIONS}:{n}: 근거 칸이 비었습니다 — 이 속성을 왜 더하는지 적습니다.')
        spec.setdefault('required' if required == '예' else 'optional', {})[name] = TYPE_NAMES[kind]
    return schema


def fits(value, spec):
    """값이 스키마에 적힌 자료형(또는 허용 값 목록)에 맞는가. 값 없음은 맞는 것으로 본다(필수는 구조 검사가 본다)."""
    if value is None:
        return True
    if isinstance(spec, list):
        return value in spec
    kind = 'boolean' if isinstance(value, bool) else 'number' if isinstance(value, (int, float)) else 'string' if isinstance(value, str) else 'list' if isinstance(value, list) else type(value).__name__
    if spec == 'date':
        return kind == 'string' and bool(re.fullmatch(r'\d{4}-\d{2}-\d{2}', value))
    return {'integer': 'number'}.get(spec, spec) == kind and not (spec == 'integer' and isinstance(value, float) and value != int(value))


def against_schema(graph, schema):
    """그래프의 노드 속성을 스키마에 대어 본다 — [(식별자, 속성, 무엇이 어긋났나, 값)]. 어긋남 = 스키마에 없는 속성 · 자료형이 다름 · 목록에 같은 값이 두 번."""
    out = []
    for n in graph['nodes']:
        i = n['props'].get('id')
        for label in n['labels']:
            spec = schema['classes'].get(label)
            if spec is None:
                continue
            types = {'id': 'string', **spec.get('required', {}), **spec.get('optional', {})}
            for k, v in n['props'].items():
                if k not in types:
                    out.append((i, k, '스키마에 없는 속성', v))
                elif not fits(v, types[k]):
                    out.append((i, k, f'자료형이 다름(스키마 {types[k]})', v))
                elif isinstance(v, list) and len(set(map(str, v))) != len(v):
                    out.append((i, k, '목록에 같은 값이 두 번', v))
    return out


def run_file(path):
    """$ 자리 없는 문장들을 차례로 실행한다. [(줄, 결과)]."""
    parts = statements(read(path))
    guard(path, parts)
    for line, s, _ in parts:
        if PARAM.search(s):
            raise RuntimeError(f'{path}:{line}: $ 자리가 있는 문장입니다 — python lab_cypher.py query {path} --param 이름=값 으로 실행합니다.')
    out = []
    for line, s, _ in parts:
        try:
            out.append((line, cypher([(s, {})])[0]))
        except LabDbOff:
            raise
        except RuntimeError as e:
            raise RuntimeError(f'{path}:{line}: 실행 실패 — {e}')
    return out


def constraints_file(path):
    """제약 쿼리 파일 실행. 쿼리는 모두 제약을 거는 쿼리(CREATE CONSTRAINT …)여야 한다. [(줄, 결과)]."""
    parts = statements(read(path))
    guard(path, parts)
    for line, s, _ in parts:
        if not CONSTRAINT.match(s):
            raise RuntimeError(f'{path}:{line}: 이 파일에는 제약을 거는 쿼리(CREATE CONSTRAINT …)만 둡니다. 데이터를 넣는 쿼리는 적재 쿼리 파일에 씁니다.')
    out = []
    for line, s, _ in parts:
        try:
            out.append((line, cypher([(s, {})])[0]))
        except LabDbOff:
            raise
        except RuntimeError as e:
            raise RuntimeError(f'{path}:{line}: 실행 실패 — {e}')
    return out


def constraints():
    """랩 DB에 걸려 있는 제약. [(이름, 종류, 대상, 레이블 또는 관계 유형 목록, 속성 목록)]."""
    return rows_of(cypher([('SHOW CONSTRAINTS YIELD name, type, entityType, labelsOrTypes, properties '
                            'RETURN name, type, entityType, labelsOrTypes, properties ORDER BY name', {})])[0])[1]


def duplicates(labels, key='id'):
    """레이블마다 같은 식별자 값을 가진 노드가 둘 이상인 것. [(레이블, 값, 노드 수)]."""
    quoted = lambda x: '`' + x.replace('`', '``') + '`'
    res = cypher([(f'MATCH (n:{quoted(l)}) WITH n.{quoted(key)} AS v, count(*) AS c WHERE v IS NOT NULL AND c > 1 RETURN v, c ORDER BY toString(v)', {}) for l in labels])
    return [(l, r['row'][0], r['row'][1]) for l, x in zip(labels, res) for r in x['data']]


def try_create_twice(label, value, key='id'):
    """같은 식별자 값으로 노드를 두 번 만드는 것(CREATE)을 한 트랜잭션에서 시도하고, 받아 주든 거절하든 되돌려 랩 DB에 남기지 않는다.
    DB가 거절하면 DB의 답(글)을, 둘 다 받아 주면 None을 돌려준다."""
    quoted = lambda x: '`' + x.replace('`', '``') + '`'
    one = {'statement': f'CREATE (n:{quoted(label)} {{{quoted(key)}: $value}})', 'parameters': {'value': value}}
    headers = {'Content-Type': 'application/json', 'Accept': 'application/json'}
    try:
        opened = urllib.request.Request(endpoint().removesuffix('/commit'), json.dumps({'statements': [one, one]}).encode(), headers)
        with open_url(opened, timeout=60) as r:
            data = json.loads(r.read())
        if data.get('errors'):      # 오류가 난 트랜잭션은 DB가 되돌린다
            return '; '.join(e.get('message', '') for e in data['errors'])
        with open_url(urllib.request.Request(data['commit'].removesuffix('/commit'), headers=headers, method='DELETE'), timeout=60) as r:
            if json.loads(r.read()).get('errors'):
                raise RuntimeError('유일 제약을 시험한 트랜잭션을 되돌리지 못했습니다.')
    except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
        raise LabDbOff(f'랩 DB 꺼짐 — 연결하지 못했습니다({e}). python lab_db.py 로 DB를 다시 준비하세요.')
    return None


def load_file(path, graph=None):
    """적재 파일 실행. 문장마다 머리 주석 `// 넣을 것: <종류 또는 관계>`가 있어야 하고, 그 종류의 노드 props(또는 그 관계의 {a, b, props})를 $rows로 넘긴다.
    [(줄, 대상, 넘긴 행 수, 결과)]."""
    if graph is None:
        _, graph = model_graph()
    nodes, rels = {}, {}
    for n in graph['nodes']:
        nodes.setdefault(n['labels'][0], []).append(n['props'])
    for r in graph['rels']:
        rels.setdefault(r['type'], []).append({'a': r['a'], 'b': r['b'], 'props': r.get('props', {})})
    parts = statements(read(path))
    guard(path, parts)
    plan = []
    for line, s, notes in parts:
        heads = [m.group(1) for m in (TARGET.match(x) for x in notes) if m]
        if len(heads) != 1:
            raise RuntimeError(f'{path}:{line}: 문장 바로 위에 `// 넣을 것: <종류 또는 관계>` 주석이 한 줄 있어야 합니다(있는 종류: {", ".join(sorted(nodes))} / 관계: {", ".join(sorted(rels))}).')
        target = heads[0]
        if target not in nodes and target not in rels:
            raise RuntimeError(f'{path}:{line}: 「{target}」는 graph.json에 없는 종류 · 관계입니다.')
        if '$rows' not in s:
            raise RuntimeError(f'{path}:{line}: 행은 $rows로 받습니다(UNWIND $rows AS row …).')
        plan.append((line, target, s, nodes.get(target) or rels.get(target)))
    out = []
    for line, target, s, rows in plan:
        try:
            out.append((line, target, len(rows), cypher([(s, {'rows': rows})])[0]))
        except LabDbOff:
            raise
        except RuntimeError as e:
            raise RuntimeError(f'{path}:{line}: 실행 실패 — {e}')
    return out


CHANGE = re.compile(r'^\s*//\s*반영할 것:\s*(\S+)\s+(\S+)\s*$')
LITERAL = re.compile(r"'((?:[^'\\]|\\.)*)'|\"((?:[^\"\\]|\\.)*)\"")      # 쿼리 안의 글자 값(작은따옴표 · 큰따옴표)


def raw_rows(name):
    """원자료 표의 줄을 적힌 그대로 — [{열 이름: 값}]. 열 이름과 값은 모두 글자다(숫자 · 빈 칸도 글자)."""
    return [{k: (v or '').strip() for k, v in row.items()} for row in csv.DictReader(io.StringIO(read(HERE / ('입력/자료/' + name))))]


def load_plan(path, graph=None, raw=None):
    """적재 파일 → [(줄, 대상, 쿼리, 넘길 행)]. 쿼리마다 머리 주석 `// 넣을 것: <종류 또는 관계>`가 있어야 하고, 그 종류의 노드 props(또는 그 관계의 {a, b, props})를 $rows로 넘긴다.
    raw = {종류: 원자료 표 이름} — 그 종류의 쿼리에는 모델 파일의 노드 대신 원자료 표의 줄을 적힌 그대로 넘긴다(열 이름 → 속성 짝은 쿼리가 정한다)."""
    if graph is None:
        _, graph = model_graph()
    nodes, rels = {}, {}
    for n in graph['nodes']:
        nodes.setdefault(n['labels'][0], []).append(n['props'])
    for r in graph['rels']:
        rels.setdefault(r['type'], []).append({'a': r['a'], 'b': r['b'], 'props': r.get('props', {})})
    for label, name in (raw or {}).items():
        table = raw_rows(name)
        if label in nodes and len(table) != len(nodes[label]):
            raise RuntimeError(f'입력/자료/{name}: 줄 수({len(table)})가 모델의 {label} 수({len(nodes[label])})와 달라 이 표의 줄을 그대로 넘길 수 없습니다.')
        if label in nodes:
            nodes[label] = table
    parts = statements(read(path))
    guard(path, parts)
    plan = []
    for line, s, notes in parts:
        heads = [m.group(1) for m in (TARGET.match(x) for x in notes) if m]
        if len(heads) != 1:
            raise RuntimeError(f'{path}:{line}: 쿼리 바로 위에 `// 넣을 것: <종류 또는 관계>` 주석이 한 줄 있어야 합니다(있는 종류: {", ".join(sorted(nodes))} / 관계: {", ".join(sorted(rels))}).')
        target = heads[0]
        if target not in nodes and target not in rels:
            raise RuntimeError(f'{path}:{line}: 「{target}」는 graph.json에 없는 종류 · 관계입니다.')
        if '$rows' not in s:
            raise RuntimeError(f'{path}:{line}: 행은 $rows로 받습니다(UNWIND $rows AS row …).')
        plan.append((line, target, s, nodes.get(target) or rels.get(target), target in nodes))
    return plan


def student_targets(schema, student):
    """내 적재 쿼리 몫인 종류 · 관계 이름. student = 종류(레이블) 이름이거나 두 클래스의 짝(스키마 links의 이름 — 그 짝을 잇는 관계 이름은 스키마에서 읽는다)."""
    links = schema.get('links') or {}
    lost = [x for x in student if '-' in x and x not in links]
    if lost:
        path, _ = model_graph()
        raise RuntimeError(f'{path.with_name("schema.json")}: 설계 실습이 쓴 모델 파일의 꼴이 아닙니다 — 관계 이름을 읽을 links에 {" · ".join(lost)}가 없습니다. '
                           '설계 실습 폴더에서 python run.py parts가 쓴 output/schema.json과 graph.json을 고치지 않고 함께 복사했는지 봅니다.')
    return [links[x] if x in links else x for x in student]


def provided_queries(graph, schema, skip):
    """제공 적재 쿼리 — 지금 모델의 종류 · 관계 가운데 내 몫(skip)을 뺀 것을 넣는다. 노드는 모델 파일의 인스턴스 한 줄을 그대로, 관계는 스키마의 시작 · 종료 클래스로 양 끝을 찾아 잇는다."""
    labels = sorted({n['labels'][0] for n in graph['nodes']} - set(skip))
    types = sorted({r['type'] for r in graph['rels']} - set(skip))
    lines = ['// 제공 적재 쿼리 — ' + ' · '.join(labels + types) + '. python run.py load가 내 쿼리(결과/load.cypher)와 함께 실행한 것입니다. 이 파일은 실행할 때마다 다시 쓰입니다.', '']
    for l in labels:
        spec = schema.get('classes', {}).get(l, {})
        dates = sorted(k for k, v in {**spec.get('required', {}), **spec.get('optional', {})}.items() if v == 'date')      # 모델 파일의 날짜는 글자로 적혀 있다 — 스키마가 날짜라고 한 속성은 랩 DB에 날짜로 넣는다
        lines += [f'// 넣을 것: {l}', f'UNWIND $rows AS row MERGE (n:`{l}` {{id: row.id}}) ON CREATE SET n = row' + ''.join(f', n.`{k}` = date(row.`{k}`)' for k in dates) + ';', '']
    for t in types:
        spec = schema.get('relations', {}).get(t, {})
        a, b = (':`' + spec['from'] + '`' if isinstance(spec.get('from'), str) else ''), (':`' + spec['to'] + '`' if isinstance(spec.get('to'), str) else '')
        lines += [f'// 넣을 것: {t}', f'UNWIND $rows AS row MATCH (a{a} {{id: row.a}}), (b{b} {{id: row.b}}) MERGE (a)-[r:`{t}`]->(b) ON CREATE SET r += row.props;', '']
    return '\n'.join(lines).rstrip() + '\n'


def load_files(mine, student, raw=None):
    """내 적재 쿼리(mine)와 제공 적재 쿼리를 함께 실행한다 — 제공 쿼리의 노드 → 내 쿼리(적힌 차례) → 제공 쿼리의 관계. 관계는 양 끝 노드가 먼저 있어야 이어진다.
    제공 쿼리는 내 몫(student_targets)을 뺀 종류 · 관계만 넣고, 실행한 글은 output/load_provided.cypher에 남긴다.
    돌려주는 것: ([(파일, 줄, 대상, 넘긴 행 수, 결과)], 어느 쿼리도 넣지 않은 종류 · 관계)."""
    path, graph = model_graph()
    schema = json.loads(read(path.with_name('schema.json')))
    own = load_plan(mine, graph, raw)
    provided = HERE / 'output/load_provided.cypher'
    provided.parent.mkdir(exist_ok=True)
    provided.write_text(provided_queries(graph, schema, student_targets(schema, student)), encoding='utf-8', newline='\n')
    given = load_plan(provided, graph)
    order = [(provided, x) for x in given if x[4]] + [(mine, x) for x in own] + [(provided, x) for x in given if not x[4]]
    out = []
    for path, (line, target, s, rows, _) in order:
        try:
            out.append((path, line, target, len(rows), cypher([(s, {'rows': rows})])[0]))
        except LabDbOff:
            raise
        except RuntimeError as e:
            raise RuntimeError(f'{path}:{line}: 실행 실패 — {e}')
    every = {n['labels'][0] for n in graph['nodes']} | {r['type'] for r in graph['rels']}
    return out, sorted(every - {target for _, _, target, _, _ in out})


def seek_plan(statement, rows):
    """쿼리를 실행하지 않고, DB가 그 쿼리를 어떻게 처리할지 미리 답한 것(EXPLAIN)에서 노드를 찾는 법의 이름만 뽑는다 — 식별자로 바로 찾는지(…Seek), 하나씩 다 보는지(…Scan)."""
    body = json.dumps({'statements': [{'statement': 'EXPLAIN ' + statement, 'parameters': {'rows': rows[:1]}}]}).encode()
    req = urllib.request.Request(endpoint(), body, {'Content-Type': 'application/json', 'Accept': 'application/json'})
    try:
        with open_url(req, timeout=60) as r:
            data = json.loads(r.read())
    except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
        raise LabDbOff(f'랩 DB 꺼짐 — 연결하지 못했습니다({e}). python lab_db.py 로 DB를 다시 준비하세요.')
    if data.get('errors'):
        raise RuntimeError('; '.join(e.get('message', '').split('\n')[0] for e in data['errors']))
    found = []

    def walk(node):
        name = str(node.get('operatorType', '')).split('@')[0]
        if 'Scan' in name or 'Seek' in name:
            found.append(name)
        for child in node.get('children', []):
            walk(child)
    plan = data['results'][0].get('plan') or {}
    walk(plan.get('root', plan))
    return found


def rolled_back(queries):
    """쿼리들([(쿼리, 넣을 값)])을 한 트랜잭션에서 차례로 실행해 보고, 받아 주든 거절하든 모두 되돌려 랩 DB에 남기지 않는다.
    돌려주는 것: (DB가 돌려준 결과 목록 — 거절된 쿼리 앞까지, DB가 거절하며 한 말 또는 None)."""
    headers = {'Content-Type': 'application/json', 'Accept': 'application/json'}
    body = json.dumps({'statements': [{'statement': s, 'parameters': p, 'includeStats': True} for s, p in queries]}).encode()
    try:
        with open_url(urllib.request.Request(endpoint().removesuffix('/commit'), body, headers), timeout=60) as r:
            data = json.loads(r.read())
        if not data.get('errors'):      # 오류가 난 트랜잭션은 DB가 되돌린다
            with open_url(urllib.request.Request(data['commit'].removesuffix('/commit'), headers=headers, method='DELETE'), timeout=60) as r:
                if json.loads(r.read()).get('errors'):
                    raise RuntimeError('해 본 트랜잭션을 되돌리지 못했습니다.')
    except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
        raise LabDbOff(f'랩 DB 꺼짐 — 연결하지 못했습니다({e}). python lab_db.py 로 DB를 다시 준비하세요.')
    return data['results'], ('; '.join(e.get('message', '').split('\n')[0] for e in data['errors']) or None) if data.get('errors') else None


def tried(queries):
    """rolled_back의 결과를 쿼리마다 {'stats', 'columns', 'rows'}로 — 넣기 전 실험이 쓴다."""
    results, refused = rolled_back(queries)
    done = [{'stats': {k: v for k, v in x.get('stats', {}).items() if isinstance(v, int) and not isinstance(v, bool) and v},
             'columns': x['columns'], 'rows': [d['row'] for d in x['data']]} for x in results]
    return done, refused


def change_rows():
    """수정본 폴더의 표 → {(파일, 변경): [(편집기 줄, {열 이름: 값})]}. 열 이름과 값은 수정본에 적힌 글자 그대로다(숫자도 글자로 온다)."""
    out = {}
    for p in sorted((HERE / '입력/자료_변경분/').glob('*/*.csv')):
        text = p.read_text(encoding='utf-8-sig')
        for n, row in enumerate(csv.DictReader(io.StringIO(text)), 2):
            out.setdefault((p.name, (row.get('변경') or '').strip()), []).append((n, {k: (v or '').strip() for k, v in row.items()}))
    return out


def change_plan(path):
    """수정 쿼리 파일 → ([(쿼리 줄, 수정본 파일, 변경, 쿼리)], 수정본의 줄들). 쿼리마다 머리 주석 `// 반영할 것: <수정본 파일 이름> <변경>`이 있어야 한다."""
    rows = change_rows()
    have = ' / '.join(f'{name} {kind}' for name, kind in sorted(rows))
    parts = statements(read(path))
    guard(path, parts)
    plan = []
    ids = {n['props'].get('id') for n in model_graph()[1]['nodes']} - {None}      # 모델에 있는 대상의 식별자 — 수정본 칸을 이어 붙인 식별자(HYD-01:VS1)를 쿼리에 적어도 같은 결함이다
    for line, s, notes in parts:
        heads = [m.groups() for m in (CHANGE.match(x) for x in notes) if m]
        if len(heads) != 1:
            raise RuntimeError(f'{path}:{line}: 쿼리 바로 위에 `// 반영할 것: <수정본 파일 이름> <변경>` 주석이 한 줄 있어야 합니다(수정본에 있는 것: {have}).')
        if heads[0] not in rows:
            raise RuntimeError(f'{path}:{line}: 「{heads[0][0]} {heads[0][1]}」에 해당하는 수정본 줄이 없습니다(수정본에 있는 것: {have}).')
        if '$rows' not in s:
            raise RuntimeError(f'{path}:{line}: 수정본의 줄은 $rows로 받습니다(UNWIND $rows AS row …). 값을 쿼리에 직접 적지 않습니다.')
        cells = {v for _, row in rows[heads[0]] for k, v in row.items() if k != '변경' and v} | ids
        fixed = sorted({a or b for a, b in LITERAL.findall(re.sub(r'//[^\n]*', '', s))} & cells)
        if fixed:      # $rows를 받으면서도 수정본 줄의 값을 쿼리에 적어 두면, 이번 수정본에서만 맞고 다음 수정본의 다른 줄은 조용히 놓친다
            raise RuntimeError(f'{path}:{line}: 수정본 줄의 값이나 대상의 식별자 {" · ".join(f"「{v}」" for v in fixed)}을 쿼리에 직접 적었습니다 — 이 쿼리는 그 값이 적힌 줄에만 맞고, 다음 수정본에 다른 줄이 오면 놓칩니다. 줄마다 다른 값은 row.<칸 이름>으로 받습니다.')
        plan.append((line, heads[0][0], heads[0][1], s))
    return plan, rows


EXPORT = ['MATCH (n) RETURN labels(n) AS labels, properties(n) AS props', 'MATCH (a)-[r]->(b) RETURN type(r) AS type, a.id AS a, b.id AS b, properties(r) AS props']


def exported(res):
    """EXPORT 두 쿼리의 결과 → graph.json과 같은 꼴(차례를 고정한다 — 노드 · 관계의 차례와 속성이 적히는 차례까지. DB가 돌려주는 속성 차례는 랩 DB마다 달라, 그대로 쓰면 같은 그래프도 바이트가 달라진다)."""
    ordered = lambda props: {k: props[k] for k in sorted(props, key=lambda k: (k != 'id', k))}      # id 먼저, 나머지는 이름 차례
    nodes = sorted(({'labels': sorted(r['row'][0]), 'props': ordered(r['row'][1])} for r in res[0]['data']), key=lambda n: (n['labels'], str(n['props'].get('id'))))
    rels = sorted(({'type': r['row'][0], 'a': r['row'][1], 'b': r['row'][2], 'props': ordered(r['row'][3])} for r in res[1]['data']),
                  key=lambda r: (r['type'], str(r['a']), str(r['b']), json.dumps(r['props'], ensure_ascii=False, sort_keys=True)))
    return {'nodes': nodes, 'rels': rels}


def apply_changes_tried(path):
    """같은 수정 쿼리를 한 번 더 실행하면 그래프가 어떻게 되는지 — 되돌리는 트랜잭션에서 해 보고 랩 DB에는 남기지 않는다. 돌려주는 것: 한 번 더 실행한 뒤의 그래프(내보내기 꼴)."""
    plan, rows = change_plan(path)
    queries = [(s, {'rows': [row]}) for line, name, kind, s in plan for n, row in rows[(name, kind)]]
    results, refused = rolled_back(queries + [(q, {}) for q in EXPORT])
    if refused:
        raise RuntimeError(f'{path}: 같은 수정을 한 번 더 실행하니 DB가 거절했습니다 — {refused}')
    return exported(results[-2:])


def clear():
    """이 폴더 랩 DB의 노드와 관계를 모두 지운다(걸어 둔 제약은 그대로). 제공 코드의 되돌리기 기능만 쓴다 — 쿼리 파일에 적은 전체 삭제는 guard가 막는다."""
    cypher([('MATCH (n) DETACH DELETE n', {})])


def apply_changes(path):
    """수정 쿼리 파일 실행. 쿼리마다 머리 주석 `// 반영할 것: <수정본 파일 이름> <변경>`이 있어야 하고, 그 파일에서 「변경」 칸이 그 값인 줄을 $rows로 넘긴다.
    줄마다 따로 넘겨 DB가 그 줄로 바꾼 것을 받는다. 돌려주는 것: ([(쿼리 줄, 파일, 변경, [(수정본 줄, 행, 바뀐 수)])], 쿼리가 하나도 없는 (파일, 변경))."""
    plan, rows = change_plan(path)
    out = []
    for line, name, kind, s in plan:
        done = []
        for n, row in rows[(name, kind)]:
            try:
                stats = cypher([(s, {'rows': [row]})])[0].get('stats', {})
            except LabDbOff:
                raise
            except RuntimeError as e:
                raise RuntimeError(f'{path}:{line}: 실행 실패({name}:{n} 줄을 넘겼을 때) — {e}')
            done.append((n, row, {k: v for k, v in stats.items() if isinstance(v, int) and not isinstance(v, bool) and v}))
        out.append((line, name, kind, done))
    return out, sorted(k for k in rows if k not in {(name, kind) for _, name, kind, _ in out})


def questions(path):
    """조회 파일 → {번호: (줄, 문장)}. 문장 앞 주석 `// 질문 <번호>`로 질문마다 나눈다."""
    out = {}
    for line, s, notes in statements(read(path)):
        nums = [m.group(1) for m in (QUESTION.match(x) for x in notes) if m]
        if not nums:
            raise RuntimeError(f'{path}:{line}: 조회 위에 `// 질문 <번호>` 주석이 없습니다.')
        out[nums[-1]] = (line, s)
    return out


# 절 이름 — 속성 · 별칭(s.limit, AS limit)은 절이 아니다
CLAUSE = re.compile(r'(?<![.\w$:])(?<!\bAS )(OPTIONAL\s+MATCH|MATCH|WHERE|WITH|RETURN|UNWIND|CALL|ORDER\s+BY|(?:SKIP|LIMIT)(?=\s+[\d$])|UNION|CREATE|MERGE|SET|DELETE|DETACH|REMOVE|FOREACH|LOAD\s+CSV)\b', re.I)
WRITES = {'CREATE', 'MERGE', 'SET', 'DELETE', 'DETACH', 'REMOVE', 'FOREACH', 'LOAD CSV'}
AGGREGATE = re.compile(r'\b(count|collect|sum|avg|min|max|stdevp?|percentile(?:cont|disc))\s*\(', re.I)
INNER = re.compile(r'\{[^{}]*\bMATCH\b|\[\s*(?:\w+\s*=\s*)?\([^()]*\)\s*<?-', re.I)      # 하위 쿼리({ MATCH … }) · 목록 속 패턴([(a)-->(b) | …])


def top_level(text, inside=False):
    """쿼리 글과 같은 길이의 글 — 따옴표 · 주석 · 괄호((), [], {}) 안은 빈칸으로 바꿔, 맨 바깥에 적힌 절 이름과 쉼표만 남긴다. inside = 괄호 안은 남기고 따옴표 · 주석만 지운다."""
    out, depth, i, n = [], 0, 0, len(text)
    while i < n:
        ch = text[i]
        if ch in '\'"`':
            j = i + 1
            while j < n and text[j] != ch:
                j += 2 if text[j] == chr(92) else 1
            out.append(' ' * (min(j, n - 1) - i + 1))
            i = j + 1
        elif text.startswith('//', i):
            j = text.find('\n', i)
            j = n if j < 0 else j
            out.append(' ' * (j - i))
            i = j
        elif text.startswith('/*', i):
            j = text.find('*/', i + 2)
            j = n if j < 0 else j + 2
            out.append(' ' * (j - i))
            i = j
        else:
            if ch in ')]}':
                depth = max(0, depth - 1)
            out.append(ch if inside or depth == 0 and ch not in '([{' or ch == '\n' else ' ')
            if ch in '([{':
                depth += 1
            i += 1
    return ''.join(out)[:n]


def path_query(text):
    """조회 쿼리 → (같은 패턴을 그대로 두고 패턴마다 경로 이름을 붙여 RETURN *로 끝낸 쿼리, 끝의 경로 이름들, 첫 WITH · UNWIND · CALL 앞까지만 자른 쿼리(없으면 None), 뺀 꼬리에 LIMIT · SKIP이 있었는가).
    쿼리가 랩 DB에서 실제로 지난 노드와 관계를 받으려고 쓴다. 학생의 쿼리 파일은 바꾸지 않는다. 읽지 못하는 꼴이면 그 까닭을 말하며 멈춘다.
    WITH는 적지 않은 이름을 버리므로 경로도 함께 넘긴다 — 줄을 묶는 WITH(DISTINCT · count · collect 등)에는 collect(경로)로 넘겨 묶는 기준을 바꾸지 않는다. 그래서 뒤의 조건이 남긴 묶음의 길만 남는다."""
    flat, plain = top_level(text), top_level(text, True)
    marks = [(m.start(), m.end(), re.sub(r'\s+', ' ', m.group(1).upper())) for m in CLAUSE.finditer(flat) if not re.search(r'\b(STARTS|ENDS)\s+$', flat[:m.start()], re.I)]
    wrote = sorted({k for _, _, k in marks if k in WRITES})
    if wrote:
        raise RuntimeError('데이터를 바꾸는 절(' + ' · '.join(wrote) + ')이 있는 쿼리라 길을 보려고 다시 실행하지 않았습니다.')
    if any(k == 'UNION' for _, _, k in marks):
        raise RuntimeError('UNION으로 이은 쿼리는 갈래마다 패턴이 달라 한 그림으로 읽지 못합니다.')
    ends = [i for i, m in enumerate(marks) if m[2] == 'RETURN']
    if not ends:
        raise RuntimeError('맨 바깥에 RETURN이 없어 어디까지가 패턴인지 읽지 못했습니다.')
    out, pos, paths, early = [], 0, [], None      # paths = 패턴마다 [지금 그 길을 담은 이름, WITH로 넘길 때 쓰는 이름]
    for i, (start, end, kind) in enumerate(marks[:ends[-1]]):
        stop = marks[i + 1][0]
        if paths and early is None and kind in ('WITH', 'UNWIND', 'CALL'):
            early = ''.join(out) + text[pos:start] + 'RETURN *'
        if kind in ('MATCH', 'OPTIONAL MATCH'):
            cuts = [end] + [end + k for k, ch in enumerate(flat[end:stop]) if ch == ','] + [stop]
            pieces = []
            for a, b in zip(cuts, cuts[1:]):
                piece, alias = text[a:b].lstrip(','), f'path_for_picture_{len(paths) + 1}'
                own = re.match(r'\s*([^\W\d]\w*)\s*=', flat[a:b].lstrip(','))      # 이미 경로 이름이 있는 패턴
                paths.append([own.group(1) if own else alias, alias])
                pieces.append(piece if own else f' {alias} = ' + piece.lstrip())      # 끝의 줄바꿈은 둔다 — 줄 끝 주석이 다음 절을 삼키지 않게
            out.append(text[pos:end] + ','.join(pieces))
            pos = stop
        elif kind == 'WITH' and paths:
            body = plain[end:stop].strip()
            distinct = re.match(r'DISTINCT\b\s*', body, re.I)
            grouped = bool(distinct or AGGREGATE.search(body))
            if body[distinct.end() if distinct else 0:].startswith('*'):      # 모두 넘기는 WITH는 경로도 넘긴다
                if AGGREGATE.search(body):
                    raise RuntimeError('WITH *와 묶는 함수(count · collect 등)를 함께 쓴 쿼리는 길을 더하면 묶는 기준이 달라져 길을 읽지 않았습니다.')
                continue
            out.append(text[pos:stop] + ''.join(f', collect({now}) AS {alias}' if grouped else f', {now} AS {alias}' for now, alias in paths) + '\n')
            paths = [[alias, alias] for _, alias in paths]
            pos = stop
    if not paths:
        raise RuntimeError('맨 바깥에 MATCH 패턴이 없어 따라간 길을 읽지 못했습니다.')
    tail = flat[marks[ends[-1]][0]:]
    return ''.join(out) + text[pos:marks[ends[-1]][0]] + 'RETURN *', [now for now, _ in paths], early, bool(re.search(r'(?<![.\w])(LIMIT|SKIP)\s+[\d$]', tail, re.I))      # 열 이름 limit(s.limit AS limit)은 절이 아니다


def walked(path, number, params):
    """`// 질문 <번호>` 쿼리의 패턴이 랩 DB에서 실제로 지난 노드와 관계. {'nodes': [{'labels', 'props'}], 'rels': [(유형, 시작 id, 끝 id)], 'cut': LIMIT · SKIP이 있었는가,
    'inner': 그리지 않은 안쪽 패턴이 있는가, 'passed': 끝까지 남은 길은 없지만 앞의 MATCH에 맞는 노드는 있었는가}. 결과 열을 무엇으로 돌려주든(식별자 · 이름) 패턴이 같으면 같은 길이다. 읽지 못하면 까닭을 RuntimeError로 알린다."""
    line, text = questions(path)[str(number)]
    query, names, early, cut = path_query(text)

    def run(statement):
        need = sorted(set(PARAM.findall(statement)))
        body = json.dumps({'statements': [{'statement': statement, 'parameters': {k: params[k] for k in need if k in params}, 'resultDataContents': ['graph']}]}).encode()
        req = urllib.request.Request(endpoint(), body, {'Content-Type': 'application/json', 'Accept': 'application/json'})
        try:
            with open_url(req, timeout=60) as r:
                data = json.loads(r.read())
        except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
            raise LabDbOff(f'랩 DB 꺼짐 — 연결하지 못했습니다({e}). python lab_db.py 로 DB를 다시 준비하세요.')
        if data.get('errors'):
            raise RuntimeError('패턴에 경로 이름을 붙여 다시 실행하니 DB가 받지 않았습니다 — ' + '; '.join(e.get('message', '').split('\n')[0] for e in data['errors']))
        return data['results'][0]

    result = run(query)
    if not set(names) <= set(result['columns']):
        raise RuntimeError('패턴이 지난 길을 쿼리 끝까지 넘기지 못했습니다.')
    nodes, rels, key = {}, [], {}
    for item in result['data']:
        for n in item['graph']['nodes']:
            key[n['id']] = n['properties'].get('id', n['id'])
            nodes[key[n['id']]] = {'labels': sorted(n['labels']), 'props': n['properties']}
    for item in result['data']:
        for r in item['graph']['relationships']:
            if r['startNode'] in key and r['endNode'] in key:
                rels.append((r['type'], key[r['startNode']], key[r['endNode']]))
    passed = not nodes and early is not None and any(item['graph']['nodes'] for item in run(early)['data'])
    return {'nodes': list(nodes.values()), 'rels': list(dict.fromkeys(rels)), 'cut': cut, 'inner': bool(INNER.search(top_level(text, True))), 'passed': passed}


def parse_params(pairs):
    params = {}
    for x in pairs:
        if '=' not in x:
            raise RuntimeError(f'--param 「{x}」: 이름=값 꼴이어야 합니다.')
        k, v = x.split('=', 1)
        params[k.strip()] = v.strip()
    return params


def query(path, number=None, params=None):
    """`// 질문 <번호>` 조회 하나(또는 전부)를 실행. [(번호, 줄, 열, 행)]. 문장의 $ 자리 가운데 params에 없는 것이 있으면 멈춘다."""
    qs = questions(path)
    if number is not None and str(number) not in qs:
        raise RuntimeError(f'{path}: 「// 질문 {number}」 조회가 없습니다(있는 번호: {", ".join(qs)}).')
    params = dict(params or {})
    out = []
    for num, (line, s) in qs.items():
        if number is not None and num != str(number):
            continue
        guard(path, [(line, s, [])])
        need = sorted(set(PARAM.findall(s)))
        missing = [k for k in need if k not in params]
        if missing:
            raise RuntimeError(f'{path}:{line}: 질문 {num}의 $ 자리 {", ".join(missing)}에 넣을 값이 없습니다(--param {missing[0]}=값).')
        try:
            cols, rows = rows_of(cypher([(s, {k: params[k] for k in need})])[0])
        except LabDbOff:
            raise
        except RuntimeError as e:
            raise RuntimeError(f'{path}:{line}: 질문 {num} 실행 실패 — {e}')
        out.append((num, line, cols, rows))
    return out


def counts():
    """{'노드': n, '관계': n, '종류 <레이블>': n, '관계 <유형>': n}."""
    res = cypher([('MATCH (n) RETURN count(n) AS nodes', {}), ('MATCH ()-[r]->() RETURN count(r) AS rels', {}),
                  ('MATCH (n) UNWIND labels(n) AS label RETURN label, count(*) AS n ORDER BY label', {}),
                  ('MATCH ()-[r]->() RETURN type(r) AS t, count(*) AS n ORDER BY t', {})])
    out = {'노드': res[0]['data'][0]['row'][0], '관계': res[1]['data'][0]['row'][0]}
    out.update({f'종류 {r["row"][0]}': r['row'][1] for r in res[2]['data']})
    out.update({f'관계 {r["row"][0]}': r['row'][1] for r in res[3]['data']})
    return out


def count():
    c = counts()
    print(f'전체 노드 {c["노드"]}개, 관계 {c["관계"]}개')
    print('종류별:', ', '.join(f'{k[3:]} {v}' for k, v in c.items() if k.startswith('종류 ')))
    print('관계별:', ', '.join(f'{k[3:]} {v}' for k, v in c.items() if k.startswith('관계 ')))


def export_graph():
    return exported(cypher([(q, {}) for q in EXPORT]))


def export(path):
    out = export_graph()
    questions_file = HERE / '결과/남은_질문.json'
    out['remaining_questions'] = json.loads(questions_file.read_text(encoding='utf-8')) if questions_file.is_file() else []
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(f'{path}: 노드 {len(out["nodes"])}개 · 관계 {len(out["rels"])}개 · 남은 질문 {len(out["remaining_questions"])}개를 내보냈습니다.')


def keyed(graph):
    """내보내기 → ({노드 id: (레이블, props)}, {(유형, a, b, 관계 id): props}). id 없는 노드는 멈춘다."""
    nodes, rels = {}, {}
    for n in graph['nodes']:
        if 'id' not in n['props']:
            raise RuntimeError(f'id 속성이 없는 노드가 있습니다: {n["labels"]} {n["props"]}')
        nodes[n['props']['id']] = (tuple(n['labels']), n['props'])
    for r in graph['rels']:
        key = (r['type'], r['a'], r['b'], r.get('props', {}).get('id'))
        rels.setdefault(key, []).append(r.get('props', {}))
    return nodes, rels


def diff_graphs(before, after):
    """{'늘어난 노드': [...], '사라진 노드': [...], '속성 바뀐 노드': [(id, 속성, 전, 후)], '늘어난 관계': [...], '사라진 관계': [...]}."""
    bn, br = keyed(before)
    an, ar = keyed(after)
    changed = []
    for i in sorted(set(bn) & set(an), key=str):
        p, q = bn[i][1], an[i][1]
        for k in sorted(set(p) | set(q)):
            if p.get(k) != q.get(k):
                changed.append((i, k, p.get(k), q.get(k)))
    fmt = lambda k: f'{k[1]} -{k[0]}-> {k[2]}' + (f' ({k[3]})' if k[3] is not None else '')
    grew = [fmt(k) for k in sorted(set(ar) - set(br), key=str)] + [fmt(k) + ' (하나 더)' for k in sorted(set(ar) & set(br), key=str) if len(ar[k]) > len(br[k])]
    gone = [fmt(k) for k in sorted(set(br) - set(ar), key=str)] + [fmt(k) + ' (하나 줄어듦)' for k in sorted(set(ar) & set(br), key=str) if len(ar[k]) < len(br[k])]
    rel_changed = []
    for k in sorted(set(ar) & set(br), key=str):
        if len(ar[k]) == len(br[k]) == 1:
            p, q = br[k][0], ar[k][0]
            rel_changed += [(fmt(k), x, p.get(x), q.get(x)) for x in sorted(set(p) | set(q)) if p.get(x) != q.get(x)]
    return {'늘어난 노드': sorted(set(an) - set(bn), key=str), '사라진 노드': sorted(set(bn) - set(an), key=str), '속성 바뀐 노드': changed,
            '늘어난 관계': grew, '사라진 관계': gone, '속성 바뀐 관계': rel_changed}


def relation_gap(model, inside):
    """모델과 랩 DB의 관계를 (유형, 시작 노드, 끝 노드)로 견준다 — 유형별 개수가 같아도 화살표가 거꾸로 들어갔거나 다른 노드에 이어졌으면 다르다.
    돌려주는 것: 어긋난 (유형 · 시작 레이블 · 끝 레이블)마다 {'유형', '시작', '끝', '모델'(모델에서 그 꼴의 관계 수), '거꾸로': [(시작, 끝)], '빠짐': [(시작, 끝)]}.
    거꾸로 = 모델의 시작 → 끝이 랩 DB에는 끝 → 시작으로만 있는 관계, 빠짐 = 어느 쪽으로도 없는 관계."""
    label = {n['props'].get('id'): n['labels'][0] for n in model['nodes']}
    want = {(r['type'], r['a'], r['b']) for r in model['rels']}
    have = {(r['type'], r['a'], r['b']) for r in inside['rels']}
    out = {}
    for t, a, b in sorted(want, key=str):
        one = out.setdefault((t, label.get(a, '?'), label.get(b, '?')), {'모델': 0, '거꾸로': [], '빠짐': []})
        one['모델'] += 1
        if (t, a, b) not in have:
            one['거꾸로' if (t, b, a) in have and (t, b, a) not in want else '빠짐'].append((a, b))
    return [dict(유형=t, 시작=x, 끝=y, **v) for (t, x, y), v in out.items() if v['거꾸로'] or v['빠짐']]


def date_gap():
    """스키마에서 자료형이 날짜인 속성이 랩 DB에 날짜가 아닌 자료형으로 들어간 곳 — [(레이블, 속성, 식별자, 랩 DB의 자료형)].
    내보낸 글(JSON)에서는 날짜와 글자가 같은 「2026-10-15」로 보여 가를 수 없으므로 랩 DB에 자료형을 직접 묻는다. 글자로 들어간 날짜는 날짜와 견주는 쿼리에서 오류 없이 빠진다."""
    schema = schema_in_use()
    asks = [(label, k) for label, spec in sorted(schema.get('classes', {}).items())
            for k, v in sorted({**spec.get('required', {}), **spec.get('optional', {})}.items()) if v == 'date']
    if not asks:
        return []
    res = cypher([(f'MATCH (n:`{label}`) WHERE n.`{k}` IS NOT NULL AND NOT n.`{k}` IS :: DATE RETURN n.id AS id, valueType(n.`{k}`) AS kind ORDER BY id', {}) for label, k in asks])
    names = {'STRING': '글자', 'INTEGER': '수', 'FLOAT': '수', 'LOCAL DATETIME': '날짜와 시각', 'ZONED DATETIME': '날짜와 시각'}
    return [(label, k, r['row'][0], names.get(r['row'][1].replace(' NOT NULL', ''), r['row'][1])) for (label, k), one in zip(asks, res) for r in one['data']]


def text_against_date(text):
    """쿼리 글에서 스키마의 날짜 속성을 따옴표로 적은 글자와 바로 견준 곳 — [(속성, 견준 글)]. 랩 DB에 그 속성이 날짜로 들어 있을 때만 돌려준다.
    날짜와 글자는 자료형이 달라 견준 조건이 참이 되지 않으므로, 그 조건에 걸린 줄은 오류 없이 모두 걸러진다. date('…')로 바꿔 견준 곳 · 글자로 바꿔(toString) 견준 곳은 해당 없다."""
    schema = schema_in_use()
    dates = sorted({k for spec in schema.get('classes', {}).values() for k, v in {**spec.get('required', {}), **spec.get('optional', {})}.items() if v == 'date'})
    as_text = {k for _, k, _, _ in date_gap()} if dates else set()
    literal, op = r"""('(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*")""", r'(?:<=|>=|<>|=|<|>)'
    out = []
    for k in dates:
        if k in as_text:
            continue
        prop = r'\.\s*`?' + re.escape(k) + r'`?'
        out += [(k, m.group(1)) for m in re.finditer(prop + r'\s*' + op + r'[\s(]*' + literal, text)]
        out += [(k, m.group(1)) for m in re.finditer(literal + r'[\s)]*' + op + r'\s*\w+' + prop + r'(?![\w`])', text)]
    return out


def diff(a, b):
    load = lambda p: json.loads(Path(p).read_text(encoding='utf-8-sig'))
    d = diff_graphs(load(a), load(b))
    for k, v in d.items():
        print(f'{k}: {len(v)}개')
        for x in v[:30]:
            print('  ', x if not isinstance(x, tuple) else f'{x[0]} {x[1]}: {json.dumps(x[2], ensure_ascii=False)} → {json.dumps(x[3], ensure_ascii=False)}')
        if len(v) > 30:
            print(f'   … 외 {len(v) - 30}개')


def main(argv):
    cmd = argv[:1]
    if cmd == ['model']:
        model()
    elif cmd == ['load'] and len(argv) == 2:
        for line, target, n, res in load_file(argv[1]):
            print(f'-- {argv[1]}:{line} {target} 행 {n}개')
            show(res)
        count()
    elif cmd == ['run'] and len(argv) == 2:
        for line, res in run_file(argv[1]):
            print(f'-- {argv[1]}:{line}')
            show(res)
    elif cmd == ['query'] and len(argv) >= 2:
        rest = argv[2:]
        number = rest.pop(0) if rest and rest[0] != '--param' else None
        pairs = []
        while rest:
            if rest[0] != '--param' or len(rest) < 2:
                raise RuntimeError('query 꼴: python lab_cypher.py query <파일> [<번호>] [--param 이름=값 …]')
            pairs.append(rest[1])
            rest = rest[2:]
        for num, line, cols, rows in query(argv[1], number, parse_params(pairs)):
            print(f'-- 질문 {num} ({argv[1]}:{line})')
            show({'columns': cols, 'data': [{'row': r} for r in rows]})
    elif cmd == ['count']:
        count()
    elif cmd == ['export'] and len(argv) == 2:
        export(argv[1])
    elif cmd == ['diff'] and len(argv) == 3:
        diff(argv[1], argv[2])
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == '__main__':
    for _stream in (sys.stdout, sys.stderr):
        _stream.reconfigure(encoding='utf-8')     # 이 파일을 직접 실행할 때도 출력은 UTF-8 — 한국어 Windows에서 AI가 대신 실행하면 cp949로 써서 「—」 같은 글자에서 멈춘다
    try:
        sys.exit(main(sys.argv[1:]))
    except (OSError, ValueError, KeyError, RuntimeError) as e:
        print('실행 확인 필요: ' + str(e))
        sys.exit(1)
