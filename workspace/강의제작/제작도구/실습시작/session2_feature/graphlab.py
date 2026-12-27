"""그래프 실습의 일반 처리 — 쿼리 파일을 쿼리 하나씩 나누기, 이 폴더의 랩 DB에 보내고 Neo4j가 돌려준 것을 그대로 받기, 레이블 · 관계마다 개수 세기.
누가 어떤 스키마를 넣어도 같은 일을 한다. 특정 클래스 · 관계 이름을 모른다. 미리 만들어 둔 코드 — 고치지 않는다.
"""
import json
import re
import urllib.error
import urllib.request

from app.utils import db as local_db
from app.utils.tables import ROOT, broken_korean

STATE = ROOT / '.lab_connection.json'


class Off(Exception):
    """랩 DB에 닿지 못함 — 할 일을 말하고 멈춘다."""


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


QUESTION_HEAD = re.compile(r'^\s*//\s*질문\s*(\d+)')


def statements(path):
    """쿼리 파일 → [(시작 줄, 끝 줄, 쿼리)]. 쿼리는 ;로 끝나고, // 뒤는 주석이다. 주석만 있는 조각은 건너뛴다.
    ;를 빠뜨렸어도 다음 「// 질문 N」 줄에서 끝낸다 — 그 줄에서 다음 질문이 시작되는 것이 눈에 보이는데 ;만 기다리면, 하나를 빠뜨린 것으로 뒤의 쿼리가 모두 한 덩어리로 붙는다.
    한글이 ?로 바뀐 줄이 있으면 쿼리를 나누기 전에 멈춘다(tables.broken_korean)."""
    lines = path.read_bytes().decode('utf-8-sig').splitlines()
    broken_korean(path, list(enumerate(lines, 1)))
    out, cur, start, end = [], [], None, None

    def close():
        nonlocal cur, start
        query = NL.join(cur).strip()
        if query:
            out.append((start, end, query))
        cur, start = [], None

    for n, raw in enumerate(lines, 1):
        if QUESTION_HEAD.match(raw):
            close()
        free = outside_quotes(raw)
        cut = next((i for i in range(len(raw) - 1) if free[i] and raw.startswith('//', i)), len(raw))
        line, pieces, last = raw[:cut], [], 0
        for i, ch in enumerate(line):
            if ch == ';' and free[i]:
                pieces.append(line[last:i])
                last = i + 1
        pieces.append(line[last:])
        for k, piece in enumerate(pieces):
            ended = k < len(pieces) - 1      # 이 조각 바로 뒤가 ;다
            if piece.strip():
                start = start or n
            if piece.strip() or ended:
                end = n
            cur.append(piece)
            if ended:
                close()
    close()
    return out


def questions(path):
    """질문 쿼리 파일 → {질문 번호: [(시작 줄, 끝 줄, 쿼리)]}. 「// 질문 1」 같은 줄 아래의 쿼리가 그 질문의 쿼리다. 첫 번호 줄보다 위에 적은 것은 None 아래에 둔다."""
    heads = [(n, int(m.group(1))) for n, line in enumerate(path.read_bytes().decode('utf-8-sig').splitlines(), 1) if (m := QUESTION_HEAD.match(line))]
    out = {}
    for first, last, query in statements(path):
        number = next((q for n, q in reversed(heads) if n <= first), None)
        out.setdefault(number, []).append((first, last, query))
    return out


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
        with local_db.open_url(request, timeout=120) as response:      # 랩 DB는 이 PC 안 — 학교 · 회사망 프록시를 거치지 않는다(db.py의 open_url)
            data = json.loads(response.read())
    except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
        raise Off(f'랩 DB에 닿지 못했어요({e}) — python run.py db로 다시 준비합니다.')
    errors = data.get('errors') or []
    if errors:
        return None, errors[0]
    return data['results'][0], None


# Neo4j가 돌려준 개수의 이름 — 「만든 노드 4개」처럼 개수 앞에 무엇인지를 둔다(「제약 걸음 1」은 걸음(발걸음)으로 읽혔다)
STATS = [('nodes_created', '만든 노드'), ('nodes_deleted', '지운 노드'), ('relationships_created', '만든 관계'), ('relationship_deleted', '지운 관계'),
         ('properties_set', '쓴 속성'), ('labels_added', '붙인 레이블'), ('labels_removed', '뗀 레이블'),
         ('constraints_added', '건 제약'), ('constraints_removed', '없앤 제약'), ('indexes_added', '만든 인덱스'), ('indexes_removed', '지운 인덱스')]


def counts(url):
    """랩 DB에 든 것 — ({레이블: 노드 수}, {관계 이름: 관계 수})."""
    nodes, error = send(url, 'MATCH (n) UNWIND labels(n) AS label RETURN label, count(*) AS n ORDER BY label', {})
    links, error2 = send(url, 'MATCH ()-[r]->() RETURN type(r) AS kind, count(*) AS n ORDER BY kind', {})
    if error or error2:
        raise Off(f'랩 DB에서 개수를 세지 못했어요 — {(error or error2).get("message", "")}')
    return ({row['row'][0]: row['row'][1] for row in nodes['data']}, {row['row'][0]: row['row'][1] for row in links['data']})
