"""랩 DB(이 폴더 전용 그래프 DB)에 쿼리를 보내는 통로 — 미리 만들어 둔 코드, 고치지 않는다.

    from app.utils import graph
    graph.run('MATCH (a:Asset {id: $id}) RETURN a.name', {'id': 'HYD-01'}, read_only=True)
        → {'columns': ['a.name'], 'rows': [['…'], …]}

- run은 쿼리 한 문장을 랩 DB에 보낸다. read_only=True면 읽기 모드로 보내, 그래프를 바꾸는 쿼리(CREATE · MERGE · SET · DELETE …)를 랩 DB가 받지 않고
  GraphError로 돌려준다. 넣지 않으면(기본) 그래프를 바꾸는 쿼리도 그대로 돈다 — 무엇을 막을지는 이 통로를 쓰는 쪽(도구)이 정한다.
- 랩 DB가 쿼리를 받지 않으면 GraphError(랩 DB가 낸 글 그대로)를, 랩 DB가 없거나 꺼져 있으면 LabDbOff를 낸다. 결과 줄은 줄이거나 고치지 않는다.
- replace_all은 python run.py load만 부른다 — 랩 DB를 그래프 파일과 똑같이 맞춘다(빠진 것은 넣고, 바뀐 값은 되돌리고, 파일에 없는 것은 지운다).
"""
from collections import defaultdict
from pathlib import Path
import json
import urllib.error
import urllib.request

from app.utils.db import open_url      # 랩 DB는 이 PC 안 — 프록시를 거치지 않는다

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / '.lab_connection.json'
TIMEOUT_S = 60


class GraphError(Exception):
    """랩 DB가 쿼리를 받지 않았다 — 글은 랩 DB가 낸 그대로(오류 코드: 설명)."""


class LabDbOff(Exception):
    """랩 DB가 없거나 꺼져 있어 쿼리를 보내지 못했다."""


def _endpoint():
    if not STATE.is_file():
        raise LabDbOff('랩 DB가 아직 없습니다 — 터미널에서 python run.py load로 랩 DB를 켜고 그래프를 올린 뒤 다시 실행합니다.')
    return json.loads(STATE.read_text(encoding='utf-8'))['http'] + '/db/neo4j/tx/commit'


def _send(statements, mode):
    body = json.dumps({'statements': [{'statement': s, 'parameters': p or {}} for s, p in statements]}).encode('utf-8')
    request = urllib.request.Request(_endpoint(), body, {'Content-Type': 'application/json', 'Accept': 'application/json', 'access-mode': mode})
    try:
        with open_url(request, timeout=TIMEOUT_S) as response:
            data = json.loads(response.read())
    except (urllib.error.URLError, ConnectionError, TimeoutError) as exc:
        raise LabDbOff(f'랩 DB에 닿지 못했습니다({getattr(exc, "reason", exc)}) — Docker Desktop이 켜져 있는지 보고 python run.py load를 다시 실행합니다.')
    if data.get('errors'):
        raise GraphError('; '.join(f'{e.get("code", "")}: {e.get("message", "")}' for e in data['errors']))
    return data['results']


def run(query, parameters=None, read_only=False):
    """쿼리 한 문장 → {'columns': 열 이름 목록, 'rows': 줄마다 값 목록}. 노드는 속성 묶음(dict)으로 온다. read_only=True면 읽기 모드로 보낸다."""
    result = _send([(query, parameters)], 'READ' if read_only else 'WRITE')[0]
    return {'columns': result['columns'], 'rows': [row['row'] for row in result['data']]}


def replace_all(graph):
    """랩 DB를 그래프({nodes: [{labels, props}], rels: [{type, a, b, props}]})와 똑같이 맞춘다. 맞춘 뒤 센 (노드 수, 관계 수)를 돌려준다.
    파일에 없는 노드 · 관계는 지우고, 빠진 것은 넣고, 있는 것은 속성을 파일 값으로 되돌린다.
    비우고 다시 넣지 않는 까닭: 지웠다 넣으면 그래프 DB가 같은 쿼리의 줄 차례를 올릴 때마다 바꿔 돌려준다(차례를 정하지 않은 쿼리는 그래도 된다).
    그러면 LLM에 가는 글이 달라져, 같은 경보를 다시 돌려 견줄 수도 없고 키 없이 답 기록으로 다시 보는 실행도 멈춘다."""
    nodes = {(n['props']['id'], *sorted(n['labels'])): n for n in graph['nodes']}
    rels = {(r['type'], r['a'], r['b']): r for r in graph['rels']}
    if len(nodes) != len(graph['nodes']) or len(rels) != len(graph['rels']):
        raise GraphError('그래프 파일에 같은 노드나 관계가 두 번 적혀 있어 올리지 않았습니다.')
    in_db = _send([('MATCH (n) RETURN elementId(n), n.id, labels(n)', None),
                   ('MATCH (a)-[r]->(b) RETURN elementId(r), type(r), elementId(a), elementId(b)', None)], 'READ')
    have, linked, ids, extra_nodes, extra_rels = {}, {}, {}, [], []      # ids = 남길 노드의 랩 DB 번호 → id
    for at, name, labels in (row['row'] for row in in_db[0]['data']):
        key = (str(name), *sorted(labels))
        if key in nodes and key not in have:
            have[key], ids[at] = at, key[0]
        else:
            extra_nodes.append(at)
    for at, kind, a, b in (row['row'] for row in in_db[1]['data']):
        key = (kind, ids.get(a), ids.get(b))
        if key in rels and key not in linked:
            linked[key] = at
        else:
            extra_rels.append(at)
    by_label, by_type = defaultdict(list), defaultdict(list)
    for key, n in nodes.items():
        if key not in have:
            by_label[tuple(n['labels'])].append(n['props'])
    for key, r in rels.items():
        if key not in linked:
            by_type[r['type']].append({'a': r['a'], 'b': r['b'], 'props': r.get('props') or {}})
    _send([('MATCH ()-[r]->() WHERE elementId(r) IN $rows DELETE r', {'rows': extra_rels}),
           ('MATCH (n) WHERE elementId(n) IN $rows DETACH DELETE n', {'rows': extra_nodes}),
           ('UNWIND $rows AS r MATCH (n) WHERE elementId(n) = r.at SET n = r.props', {'rows': [{'at': at, 'props': nodes[key]['props']} for key, at in have.items()]}),
           ('UNWIND $rows AS r MATCH ()-[x]->() WHERE elementId(x) = r.at SET x = r.props', {'rows': [{'at': at, 'props': rels[key].get('props') or {}} for key, at in linked.items()]}),
           *[('UNWIND $rows AS p CREATE (n' + ''.join(f':`{x}`' for x in labels) + ') SET n = p', {'rows': rows}) for labels, rows in by_label.items()],
           *[(f'UNWIND $rows AS r MATCH (a {{id: r.a}}), (b {{id: r.b}}) CREATE (a)-[x:`{kind}`]->(b) SET x = r.props', {'rows': rows}) for kind, rows in by_type.items()]], 'WRITE')
    counted = _send([('MATCH (n) RETURN count(n)', None), ('MATCH ()-[r]->() RETURN count(r)', None)], 'READ')
    return counted[0]['data'][0]['row'][0], counted[1]['data'][0]['row'][0]
