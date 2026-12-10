"""지식 그래프 서버 — MCP 서버 하나. 5회차에 에이전트 안에 만든 그래프 읽기 도구를 그대로 옮겨, 다른 에이전트도 설정 한 줄로 이어 쓰게 한다.
서버가 약속대로 주고받는 일은 미리 만든 틀(app/utils/mcp_server.py)이 한다. 이 서버는 랩 DB(Docker)에 닿으므로 load로 랩 DB를 켠 뒤에 잇는다.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))      # 랩 폴더 — 미리 만든 틀(app/utils/mcp_server.py)을 읽으려고
from app.utils import graph                                        # noqa: E402
from app.utils.mcp_server import read_only, serve                  # noqa: E402

ROW_LIMIT = 50


def _names():
    labels = graph.run('CALL db.labels() YIELD label RETURN label ORDER BY label', read_only=True)['rows']
    kinds = graph.run('CALL db.relationshipTypes() YIELD relationshipType RETURN relationshipType ORDER BY relationshipType', read_only=True)['rows']
    return [r[0] for r in labels], [r[0] for r in kinds]


@read_only
def run_graph_query(query: str) -> dict:
    """지식 그래프(설비 · 구성 요소 · 센서 · 고장 유형 · 원인 · 증상 · 증거 · 조치 방법과 그 단계)에 읽기 전용 Cypher 쿼리를 보내 결과 줄을 돌려준다.
    원인 후보, 원인마다 확인할 증거와 그 기준, 조치 방법의 단계, 센서가 달린 구성 요소처럼 그래프에 적힌 지식을 찾을 때 쓴다.
    그래프를 바꾸는 쿼리는 실행되지 않는다. 결과가 비었거나 쿼리가 틀리면 그래프에 있는 종류와 관계의 이름을 함께 돌려준다.

    Args:
        query: 보낼 Cypher 읽기 쿼리 한 문장. 노드 종류 · 관계 이름은 그래프에 있는 이름 그대로 쓴다.
    """
    try:
        result = graph.run(query, read_only=True)
    except graph.GraphError as e:
        text = str(e)
        if 'AccessMode' in text or 'read access mode' in text.lower():
            return {'error': '이 도구는 그래프를 읽기만 합니다 — 바꾸는 쿼리(CREATE · MERGE · SET · DELETE …)는 실행하지 않았습니다.'}
        labels, kinds = _names()
        return {'error': f'쿼리를 실행하지 못했습니다: {text}', 'hint': '아래 이름을 보고 쿼리를 고쳐 다시 보내세요.',
                'node_labels': labels, 'relationship_types': kinds}
    columns, rows = result['columns'], result['rows']
    if not rows:
        labels, kinds = _names()
        return {'columns': columns, 'rows': [], 'note': '결과가 비었습니다. 아래 이름을 보고 쿼리를 고쳐 보세요.',
                'node_labels': labels, 'relationship_types': kinds}
    out = {'columns': columns, 'rows': rows[:ROW_LIMIT], 'row_count': len(rows)}
    if len(rows) > ROW_LIMIT:
        out['truncated'] = f'{len(rows)}줄 가운데 앞 {ROW_LIMIT}줄만 돌려줍니다. 더 좁힌 쿼리로 다시 물으세요.'
    return out


if __name__ == '__main__':
    serve(name='knowledge-graph', title='지식 그래프 서버')
