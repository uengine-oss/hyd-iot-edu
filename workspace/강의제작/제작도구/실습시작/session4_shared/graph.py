"""그래프 DB의 일반 처리 — 쿼리 파일을 쿼리 하나씩 나누기, 이 폴더의 랩 DB에 보내고 Neo4j가 돌려준 것을 그대로 받기, 레이블 · 관계마다 개수 세기,
그래프의 노드 읽기. 특정 레이블 · 관계 이름을 모른다. 미리 만들어 둔 코드 — 고치지 않는다.
"""
import json
import re
import urllib.error
import urllib.request

from app.utils import db as local_db
from app.utils.docs import ROOT, Stop, read_text, rel

STATE = ROOT / '.lab_connection.json'
# Neo4j가 쿼리마다 돌려주는 바뀐 수(stats) 가운데 화면에 보일 것 → 쉬운 말. 노드 · 관계 수만 보이고, 쓴 속성 · 붙인 레이블 · 건 제약 같은
# DB 안쪽 수는 보이지 않는다(넣은 결과는 아래 「넣기 전과 뒤」 표가 보인다 — 영어 이름이 그대로 새어 나와 학생이 읽지 못했다)
STATS = (('nodes_created', '새로 생긴 노드'), ('relationships_created', '새로 생긴 관계'), ('nodes_deleted', '지운 노드'), ('relationships_deleted', '지운 관계'))
QUOTES, NL = '\'"`', '\n'
HANGUL = re.compile('[가-힣]')


class Off(Exception):
    """랩 DB에 닿지 못함 — 할 일을 말하고 멈춘다."""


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


def send(url, query, params=None):
    """쿼리 하나를 보낸다 → (결과 또는 None, Neo4j 오류 또는 None). Neo4j가 돌려준 것을 고치지 않는다."""
    body = json.dumps({'statements': [{'statement': query, 'parameters': params or {}, 'includeStats': True}]}).encode()
    request = urllib.request.Request(url, body, {'Content-Type': 'application/json', 'Accept': 'application/json'})
    try:
        with local_db.open_url(request, timeout=120) as response:      # 랩 DB는 이 PC 안 — 프록시를 거치지 않는다(db.py의 open_url)
            data = json.loads(response.read())
    except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
        raise Off(f'랩 DB에 닿지 못했어요({e}) — python run.py db로 다시 준비합니다.')
    errors = data.get('errors') or []
    if errors:
        return None, errors[0]
    return data['results'][0], None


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


def is_empty(url):
    _, found = rows(url, 'MATCH (n) RETURN count(n) AS n')
    return found[0]['n'] == 0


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
