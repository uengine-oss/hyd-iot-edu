"""그래프 실습의 일반 처리 — 받은 모델과 원자료로 넣을 줄 만들기, 쿼리 파일을 쿼리 하나씩 나누기, 이 폴더의 랩 DB에 보내고 Neo4j가 돌려준 것을 그대로 받기.

넣을 줄은 설계 실습과 같은 실행기(app/utils/design.py)가 받은 모델(data/model/의 표 셋)대로 원자료를 엮어 만든다.
쿼리에는 클래스 이름 · 관계 이름의 매개변수로 넘긴다 — $클래스이름은 [{id, 속성…}], $관계이름은 [{from_id, to_id}].
누가 어떤 모델을 넣어도 같은 일을 한다. 특정 클래스 · 관계 이름을 모른다. 미리 만들어 둔 코드 — 고치지 않는다.
"""
import json
import re
import urllib.error
import urllib.request

from app.utils import design as D
from app.utils import db as local_db

MODEL = D.DATA / 'model'
STATE = D.ROOT / '.lab_connection.json'


class Off(Exception):
    """랩 DB에 닿지 못함 — 할 일을 말하고 멈춘다."""


# ───────────── 받은 모델과 넣을 줄 ─────────────
def model(extra=None):
    """(Schema, Graph) — 받은 모델대로 원자료를 엮은 것. extra = 나중에 받은 표(파일은 바꾸지 않고 함께 엮는다)."""
    tables = D.data_tables()
    schema = D.read_schema(tables, MODEL)
    clash = {D.squash(c.name) for c in schema.classes} & {D.squash(r.name) for r in schema.relations}
    if clash:
        raise D.Stop([D.Problem('모델을 읽지 못했어요', f'클래스와 관계가 같은 이름을 써요: {", ".join(sorted(clash))} — 매개변수 이름이 겹칩니다.')])
    return schema, D.build(schema, extra)


def rows(schema, graph, only=None):
    """{매개변수 이름: [줄]} — only = (인스턴스 식별자 묶음, 연결 묶음)이면 그 밖의 것만(새로 생긴 것만) 넘긴다."""
    out = {}
    for c in schema.classes:
        insts = [i for i in graph.instances[c.name].values() if not only or (c.name, i.id) not in only[0]]
        out[c.name] = [{'id': i.id, **i.props} for i in insts]
    for r in schema.relations:
        pairs = [p for p in graph.links[r.name] if not only or (r.name, p) not in only[1]]
        out[r.name] = [{'from_id': a, 'to_id': b} for a, b in pairs]
    return out


def keys(schema):
    """매개변수마다 줄에 든 칸 이름 — 쿼리를 쓸 때 본다."""
    out = {c.name: ['id'] + [p.name for p in c.props] for c in schema.classes}
    out.update({r.name: ['from_id', 'to_id'] for r in schema.relations})
    return out


# ───────────── 쿼리 파일 ─────────────
QUOTES, NL = '\'"`', '\n'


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
    """쿼리 파일 → [(시작 줄, 끝 줄, 쿼리)]. 쿼리는 ;로 끝나고, // 뒤는 주석이다. 주석만 있는 조각은 건너뛴다.
    한글이 ?로 바뀐 줄이 있으면 쿼리를 나누기 전에 멈춘다(D.broken_korean — 설계 실습의 표와 같은 알림)."""
    lines = path.read_bytes().decode('utf-8-sig').splitlines()
    D.broken_korean(path, list(enumerate(lines, 1)))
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


def used_params(query):
    return set(re.findall(r'\$`?([^\s`.,)\]}]+)`?', re.sub(r"'[^']*'|\"[^\"]*\"", '', query)))


# ───────────── 이 폴더의 랩 DB ─────────────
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
    mapping = info['NetworkSettings']['Ports']['7474/tcp'][0]
    return 'http://127.0.0.1:' + mapping['HostPort'] + '/db/neo4j/tx/commit'


def send(url, query, params):
    """쿼리 하나를 보낸다 → (결과 또는 None, Neo4j 오류 또는 None). Neo4j가 돌려준 것을 고치지 않는다."""
    body = json.dumps({'statements': [{'statement': query, 'parameters': params, 'includeStats': True}]}).encode()
    request = urllib.request.Request(url, body, {'Content-Type': 'application/json', 'Accept': 'application/json'})
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            data = json.loads(response.read())
    except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
        raise Off(f'랩 DB에 닿지 못했어요({e}) — python run.py db로 다시 준비합니다.')
    errors = data.get('errors') or []
    if errors:
        return None, errors[0]
    return data['results'][0], None


STATS = [('nodes_created', '노드 만듦'), ('nodes_deleted', '노드 지움'), ('relationships_created', '관계 만듦'), ('relationship_deleted', '관계 지움'),
         ('properties_set', '속성 씀'), ('labels_added', '레이블 붙임'), ('labels_removed', '레이블 뗌'),
         ('constraints_added', '제약 걸음'), ('constraints_removed', '제약 뗌'), ('indexes_added', '인덱스 만듦'), ('indexes_removed', '인덱스 지움')]


def run_file(path, params):
    """파일의 쿼리를 차례로 하나씩 보낸다(Neo4j Browser처럼 쿼리마다 따로 들어간다). Neo4j가 오류를 내면 그 쿼리에서 멈춘다.
    → [(시작 줄, 끝 줄, 결과 또는 None, 오류 또는 None)]."""
    found = statements(path)
    if not found:
        return []
    url = endpoint()
    out = []
    for first, last, query in found:
        names = used_params(query)
        given = {k: v for k, v in params.items() if k in names}
        result, error = send(url, query, given)
        out.append((first, last, result, error))
        if error:
            break
    return out
