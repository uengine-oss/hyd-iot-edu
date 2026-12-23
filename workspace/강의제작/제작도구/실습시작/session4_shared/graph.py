"""그래프 DB의 일반 처리 — 쿼리 파일을 쿼리 하나씩 나누기, 이 폴더의 랩 DB에 보내고 Neo4j가 돌려준 것을 그대로 받기, 레이블 · 관계마다 개수 세기,
그래프의 노드 읽기. 특정 레이블 · 관계 이름을 모른다. 미리 만들어 둔 코드 — 고치지 않는다.
"""
import json
import re
import urllib.error
import urllib.request

from app.utils import db as local_db
from app.utils.docs import OUTPUT, ROOT, Stop, read_text, rel

STATE = ROOT / '.lab_connection.json'
SHAPE_FILE = OUTPUT / 'graph_shape.txt'      # 지금 랩 DB에 든 그래프의 짜임 — 랩 DB에 닿지 못하는 AI가 쿼리를 쓰기 전에 본다
# Neo4j가 쿼리마다 돌려주는 바뀐 수(stats) 가운데 화면에 보일 것 → 쉬운 말. 노드 · 관계 수만 보이고, 쓴 속성 · 붙인 레이블 · 건 제약 같은
# DB 안쪽 수는 보이지 않는다(넣은 결과는 아래 「넣기 전과 뒤」 표가 보인다 — 영어 이름이 그대로 새어 나와 학생이 읽지 못했다)
STATS = (('nodes_created', '새로 생긴 노드'), ('relationships_created', '새로 생긴 관계'), ('nodes_deleted', '지운 노드'), ('relationships_deleted', '지운 관계'))
QUOTES, NL = '\'"`', '\n'
HANGUL = re.compile('[가-힣]')


class Off(Exception):
    """랩 DB에 닿지 못함 — 할 일을 말하고 멈춘다."""
    head = '랩 DB에 닿지 못했어요'


class Empty(Off):
    """랩 DB는 켜져 있는데 그래프가 들어 있지 않음."""
    head = '랩 DB가 비어 있어요'


def outside_quotes(line):
    """줄에서 따옴표 밖의 자리마다 True — 따옴표 안의 ; · //는 쿼리의 끝이나 주석이 아니다."""
    out, quote = [], None
    for ch in line:
        if quote:
            out.append(False)
            if ch == quote:
                quote = None
        else:
            out.append(ch not in QUOTES)
            if ch in QUOTES:
                quote = ch
    return out


def statements(path):
    """쿼리 파일 → [(시작 줄, 끝 줄, 쿼리)]. 쿼리는 ;로 끝나고, // 뒤는 주석이다. 한글이 ?로 바뀐 줄이 있으면 멈춘다."""
    lines = read_text(path).splitlines()
    broken = [f'{rel(path)}:{n}' for n, line in enumerate(lines, 1) if '??' in line and not HANGUL.search(line)]
    if broken:
        raise Stop([(at, '한글이 ?로 바뀐 줄이 있어요 — Windows PowerShell이 파이프(|)로 넘긴 글이라, 파이프 없이 파일로 다시 씁니다') for at in broken])
    out, cur, start, n = [], [], None, 0
    for n, raw in enumerate(lines, 1):
        free = outside_quotes(raw)
        cut = next((i for i in range(len(raw) - 1) if free[i] and raw.startswith('//', i)), len(raw))
        line, pieces, last = raw[:cut], [], 0
        for i, ch in enumerate(line):
            if ch == ';' and free[i]:
                pieces.append(line[last:i])
                last = i + 1
        pieces.append(line[last:])
        for k, piece in enumerate(pieces):
            if piece.strip() and start is None:
                start = n
            cur.append(piece)
            if k < len(pieces) - 1:
                query = NL.join(cur).strip()
                if query:
                    out.append((start, n, query))
                cur, start = [], None
    query = NL.join(cur).strip()
    if query:
        out.append((start, n, query))
    return out


QUESTION_HEAD = re.compile(r'^\s*//\s*질문\s*(\d+)')


def questions(path):
    """질문 쿼리 파일 → {질문 번호: [(시작 줄, 끝 줄, 쿼리)]}. 「// 질문 1」 같은 줄 아래의 쿼리가 그 질문의 쿼리다."""
    heads = [(n, int(m.group(1))) for n, line in enumerate(read_text(path).splitlines(), 1) if (m := QUESTION_HEAD.match(line))]
    out = {}
    for first, last, query in statements(path):
        number = next((q for n, q in reversed(heads) if n <= first), None)
        out.setdefault(number, []).append((first, last, query))
    return out


def endpoint():
    if not STATE.is_file():
        raise Off('이 폴더의 랩 DB가 아직 없어요 — 먼저 python run.py db를 실행합니다.')
    state = json.loads(STATE.read_text(encoding='utf-8'))
    try:
        info = json.loads(local_db.docker('inspect', state['container']))[0]
    except local_db.DockerOff as e:
        raise Off(str(e))
    except RuntimeError:
        raise Off('이 폴더의 랩 DB가 이 PC의 Docker에 없어요 — Docker Desktop이 켜져 있는지 보고 python run.py db로 다시 준비합니다.')
    if info['Config']['Labels'].get('hyd.practice.id') != state['id']:
        raise Off('.lab_connection.json이 가리키는 DB가 이 폴더의 랩 DB가 아니에요 — python run.py db로 다시 준비합니다.')
    if not info['State']['Running']:
        raise Off('랩 DB가 꺼져 있어요 — python run.py db로 다시 켭니다.')
    return 'http://127.0.0.1:' + info['NetworkSettings']['Ports']['7474/tcp'][0]['HostPort'] + '/db/neo4j/tx/commit'


def post(url, statements, method='POST'):
    """Neo4j에 요청 하나를 보내고 돌려준 것을 그대로 받는다. statements: [(쿼리, 값 dict), …]"""
    body = json.dumps({'statements': [{'statement': q, 'parameters': v or {}, 'includeStats': True} for q, v in statements]}).encode()
    request = urllib.request.Request(url, body, {'Content-Type': 'application/json', 'Accept': 'application/json'}, method=method)
    try:
        with local_db.open_url(request, timeout=120) as response:      # 랩 DB는 이 PC 안 — 프록시를 거치지 않는다(db.py의 open_url)
            return json.loads(response.read())
    except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
        raise Off(f'랩 DB에 닿지 못했어요({e}) — python run.py db로 다시 준비합니다.')


def send(url, query, params=None):
    """쿼리 하나를 보낸다 → (결과 또는 None, Neo4j 오류 또는 None). Neo4j가 돌려준 것을 고치지 않는다."""
    data = post(url, [(query, params)])
    errors = data.get('errors') or []
    if errors:
        return None, errors[0]
    return data['results'][0], None


# 노드를 찾거나 넣는 쿼리의 첫 낱말 — 제약 · 색인을 거는 쿼리 같은 것은 찾은 줄을 세지 않는다
COUNTED = re.compile(r'(?:\s|//[^\n]*\n)*(?:OPTIONAL\s+MATCH|MATCH|MERGE|UNWIND|WITH|CREATE(?!\s+(?:OR\s+REPLACE|CONSTRAINT|\w*\s*INDEX)))\b', re.I)


# 그래프의 짜임(제약 · 색인)을 바꾸는 쿼리 — Neo4j는 이것을 노드 · 관계를 넣는 쿼리와 한 묶음으로 받지 않는다
SCHEMA = re.compile(r'(?:\s|//[^\n]*\n)*(?:CREATE|DROP)\s+(?:OR\s+REPLACE\s+)?(?:CONSTRAINT|(?:\w+\s+)?INDEX)\b', re.I)


def found_rows(result):
    """PROFILE이 돌려준 실행 계획에서 마지막 걸음이 다룬 줄 수 — 쿼리가 몇 줄을 찾아 일했나."""
    step = (result.get('plan') or {}).get('root') or {}
    while step.get('operatorType', '').split('@')[0] in ('ProduceResults', 'EmptyResult') and len(step.get('children') or []) == 1:
        step = step['children'][0]
    found = step.get('Rows', (step.get('args') or {}).get('Rows'))
    return None if found is None else int(found)


QUOTED = re.compile(r"""'(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*"|//[^\n]*""")


def unsent(query, params):
    """쿼리에 $이름으로 쓰고 값 dict에는 넣지 않은 이름들 — Neo4j는 실행할 때에야 하나씩 알려 준다."""
    return sorted(set(re.findall(r'\$(\w+)', QUOTED.sub('', query))) - set(params or {}))


def check(url, queries):
    """쿼리를 하나도 실행하지 않고 쓴 글이 맞는지 모두 검사한다 → [(차례, 오류)]. 하나 고치면 다음 것에서 또 멈추지 않게 틀린 곳을 한꺼번에 찾는다."""
    bad, seen = [], {}      # 값만 다르고 글이 같은 쿼리는 한 번만 검사한다
    for i, (query, params) in enumerate(queries, 1):
        if names := unsent(query, params):
            bad.append((i, {'message': f'쿼리에 쓴 값을 넘기지 않았어요({", ".join("$" + n for n in names)}) — 함께 돌려주는 값 dict에 그 이름이 없어요'}))
            continue
        if query in seen:
            if seen[query]:
                bad.append((i, seen[query]))
            continue
        _, error = send(url, 'EXPLAIN ' + query, params)
        seen[query] = None
        if error:      # 오류 자리(몇째 줄 몇째 글자)가 쓴 쿼리 그대로 나오게, 저장하지 않는 묶음에 쓴 글 그대로 다시 보낸다
            opened = post(url.removesuffix('/commit'), [(query, params)])
            if not opened.get('errors'):
                post(opened['commit'].removesuffix('/commit'), [], 'DELETE')
            seen[query] = (opened.get('errors') or [error])[0]
            bad.append((i, seen[query]))
    return bad


class Held(Exception):
    """묶음을 보냈지만 넣기로 한 줄이 빠져 되돌렸다 — blocks에 빠진 줄이 있다. 그래프는 넣기 전 그대로다."""
    def __init__(self, blocks):
        super().__init__()
        self.blocks = blocks


def send_all(url, queries, missing=None):
    """쿼리 목록 [(쿼리, 값 dict), …]을 한 묶음으로 보낸다 → ([(결과, 찾은 줄 수 — 세지 못하는 쿼리면 None)], 멈춘 (차례, 오류) 또는 None).
    하나라도 멈추면 앞에서 보낸 것까지 모두 없던 일이 된다 — 반쯤 들어간 그래프가 남지 않는다.
    MATCH가 아무것도 찾지 못하면 Neo4j는 오류 없이 지나가서, 이으려던 관계가 하나도 안 생겨도 조용하다. 새로 생긴 수만 보면 이미 있어서 안 생긴 것과
    갈리지 않으니, 쿼리마다 몇 줄을 찾았는지 PROFILE로 함께 센다.
    missing(묶음 주소): 확정하기 앞에 그 묶음 안에서 빠진 줄을 보는 함수 — 빠진 줄 블록이 있으면 묶음을 되돌리고 Held로 알린다."""
    out, tx = [None] * len(queries), url.removesuffix('/commit')
    order = sorted(range(len(queries)), key=lambda i: not SCHEMA.match(queries[i][0]))      # 제약 · 색인을 먼저(따로) 건다
    for i in order:
        query, params = queries[i]
        if SCHEMA.match(query):
            result, error = send(url, query, params)
            if error:
                return out, (i + 1, error)
            out[i] = (result, None)
            continue
        counted = COUNTED.match(query)
        data = post(tx, [(('PROFILE ' if counted else '') + query, params)])
        if data.get('errors'):      # 오류가 나면 Neo4j가 묶음을 스스로 되돌린다
            return out, (i + 1, data['errors'][0])
        tx = data['commit'].removesuffix('/commit')
        out[i] = (data['results'][0], found_rows(data['results'][0]) if counted else None)
    if tx != url.removesuffix('/commit'):
        if missing and (blocks := missing(tx)):
            post(tx, [], 'DELETE')
            raise Held(blocks)
        data = post(tx + '/commit', [])
        if data.get('errors'):
            return out, (len(queries), data['errors'][0])
    return out, None


def rows(url, query, params=None):
    """쿼리 하나의 결과 → (칸 이름 목록, [줄 dict]). Neo4j 오류면 멈춘다."""
    result, error = send(url, query, params)
    if error:
        raise Stop([('쿼리', error.get('message', ''))])
    columns = result['columns']
    return columns, [dict(zip(columns, r['row'])) for r in result['data']]


def counts(url):
    """랩 DB에 든 것 — ({레이블: 노드 수}, {관계 이름: 관계 수})."""
    _, nodes = rows(url, 'MATCH (n) UNWIND labels(n) AS label RETURN label, count(*) AS n ORDER BY label')
    _, links = rows(url, 'MATCH ()-[r]->() RETURN type(r) AS kind, count(*) AS n ORDER BY kind')
    return {r['label']: r['n'] for r in nodes}, {r['kind']: r['n'] for r in links}


def nodes(url):
    """그래프의 노드 — {레이블: [속성 dict(id 포함)]}. 개체 연결 기능이 견줄 대상이다.
    구성 요소에는 그것을 가진 설비 id를 'asset'에, 설비에는 그 설비 모델 id를 'model'에 더해 준다 — 문서가 쓰이는 설비에만 잇으려면
    구성 요소가 어느 설비 것인지 알아야 하는데, 속성만으로는 관계(HAS_COMPONENT · HAS_MODEL)가 보이지 않아서다."""
    _, found = rows(url, 'MATCH (n) RETURN elementId(n) AS key, labels(n) AS labels, properties(n) AS props')
    out, by_key = {}, {}
    for r in found:
        by_key[r['key']] = r['props']
        for label in r['labels']:
            out.setdefault(label, []).append(r['props'])
    for query, field in (('MATCH (a:Asset)-[:HAS_COMPONENT]->(c:Component) RETURN elementId(c) AS key, a.id AS value', 'asset'),
                         ('MATCH (a:Asset)-[:HAS_MODEL]->(m:Model) RETURN elementId(a) AS key, m.id AS value', 'model')):
        _, pairs = rows(url, query)
        for r in pairs:
            if r['key'] in by_key:
                by_key[r['key']][field] = r['value']
    return out


def write_shape(url):
    """지금 랩 DB에 든 그래프의 짜임 — 노드의 레이블과 속성 이름, 관계가 무엇과 무엇을 잇는지 — 을 output/graph_shape.txt에 적는다.
    AI는 랩 DB에 닿지 못해, 이것이 없으면 속성이 노드에 있는지 관계에 있는지, 이름이 무엇인지 짐작으로 쿼리를 쓴다 — 쿼리는 오류 없이 0줄을 찾는다."""
    labels, links = counts(url)
    _, keys = rows(url, 'MATCH (x) UNWIND labels(x) AS label UNWIND keys(x) AS key '
                        'RETURN label, key, count(*) AS n, left(toStringOrNull(head(collect(x[key]))), 30) AS one ORDER BY label, key')
    _, ends = rows(url, 'MATCH (a)-[r]->(b) RETURN labels(a)[0] AS a, type(r) AS kind, labels(b)[0] AS b, count(*) AS n ORDER BY kind, a, b')
    _, props = rows(url, 'MATCH ()-[r]->() UNWIND keys(r) AS key RETURN DISTINCT type(r) AS kind, key ORDER BY kind, key')
    def listed(label, n):
        return ['    ' + r['key'] + (f' = {" ".join(r["one"].split())}' if (r['one'] or '').strip() else '') + ('' if r['n'] == n else f' ({r["n"]}개에만)') for r in keys if r['label'] == label]
    out = ['# 지금 랩 DB에 든 그래프의 짜임 — 그래프를 바꾸는 명령(python run.py db · load 같은)을 돌릴 때마다 새로 적힌다', '', '[노드] 레이블과 개수 · 속성 이름 = 보기 하나']
    for label, n in labels.items():
        out += [f'{label} {n}개'] + listed(label, n)
    out += ['', '[관계] 무엇에서 무엇으로 · 관계에 붙은 속성 이름']
    for kind in links:
        names = ', '.join(r['key'] for r in props if r['kind'] == kind) or '없음'
        out += [f'({r["a"]})-[:{kind}]->({r["b"]}) {r["n"]}개 · 속성 {names}' for r in ends if r['kind'] == kind]
    OUTPUT.mkdir(exist_ok=True)
    SHAPE_FILE.write_text(NL.join(out) + NL, encoding='utf-8', newline='')


def is_empty(url):
    _, found = rows(url, 'MATCH (n) RETURN count(n) AS n')
    return found[0]['n'] == 0


def ready():
    """그래프가 든 랩 DB의 주소 — DB가 늦게 켜져 첫 그래프도 안 들어간 채면 멈춘다. 빈 DB에 물으면 오류 없이 0줄이 나와, 쿼리가 틀린 것처럼 보인다."""
    url = endpoint()
    if is_empty(url):
        raise Empty('켜져 있지만 아직 그래프가 들어 있지 않아요 — python run.py db를 한 번 더 실행해 그래프부터 넣습니다.')
    return url


def run_file(url, path):
    """쿼리 파일 하나를 차례로 보낸다 — 오류가 난 쿼리는 그 줄을 짚어 멈춘다. 돌려주는 것: 보낸 쿼리 수."""
    sent = 0
    for first, last, query in statements(path):
        _, error = send(url, query)
        if error:
            raise Stop([(f'{rel(path)}:{first}', error.get('message', ''))])
        sent += 1
    return sent


def run_all(url, queries, where):
    """쿼리 목록을 차례로 보낸다 → 바뀐 개수 합 {만듦 · 씀 …}. 오류가 난 쿼리는 그 차례와 앞부분을 짚어 멈춘다."""
    total = {}
    for i, query in enumerate(queries, 1):
        result, error = send(url, query)
        if error:
            raise Stop([(f'{where}의 {i}번째 쿼리', f'{error.get("message", "")} — 쿼리 앞부분: {query[:120]}')])
        for key, value in (result.get('stats') or {}).items():
            if isinstance(value, int) and not isinstance(value, bool) and value:      # contains_updates(참 · 거짓)는 세지 않는다
                total[key] = total.get(key, 0) + value
    return total
