"""지식 그래프 조회 결과의 시각 값(it/agent/agentsvc/tools/mcp_kg.plain) — Cypher datetime() 으로 넣은 칸(사건 openedAt · closedAt, 판단 사례 decidedAt)을
API 가 ISO 글로 내보낸다. 2026-12-11 전수 점검: 그대로 두면 FastAPI 가 neo4j.time 객체의 속을 「{"_DateTime__date": …}」로 내보내 지식 지도 판의
속성 칸에 그 꼴이 보였고 화면이 사건 시각을 읽지 못했다."""
import json
from datetime import timezone

from fastapi.encoders import jsonable_encoder
from neo4j import time as neo4j_time

from agentsvc.tools.mcp_kg import plain


def test_시각_값은_ISO_글이_되고_다른_값은_그대로다():
    opened = neo4j_time.DateTime(2026, 12, 9, 19, 38, 54, 859000000, tzinfo=timezone.utc)
    row = {'id': 'INC-1', 'props': {'openedAt': opened, 'closedAt': None, 'day': neo4j_time.Date(2026, 12, 10),
                                    'list': [opened], 'n': 3, 'name': '사건', 'span': neo4j_time.Duration(minutes=15)}}
    got = plain(row)
    assert got['props']['openedAt'] == '2026-12-09T19:38:54.859000+00:00'
    assert got['props']['day'] == '2026-12-10' and got['props']['list'] == ['2026-12-09T19:38:54.859000+00:00'] and got['props']['span'] == 'PT15M'
    assert got['props']['closedAt'] is None and got['props']['n'] == 3 and got['props']['name'] == '사건' and got['id'] == 'INC-1'
    assert '_DateTime__' not in json.dumps(jsonable_encoder(got))                     # API 가 내보내는 꼴
    try:                                                                              # 바꾸지 않으면 ISO 글이 나가지 않는다(이 시험이 재는 것) — 드라이버의 시간대
        raw = json.dumps(jsonable_encoder(row))                                       # 객체에 따라 속을 「_DateTime__…」로 내보내거나(스택 실측) 꼴을 못 만든다
    except ValueError:
        raw = None
    assert raw is None or '2026-12-09T19:38:54' not in raw


def test_지식_지도_조회가_시각_값을_ISO_글로_돌려준다():
    """조회 한 곳(KnowledgeGraph._run)이 plain 을 지난다 — 그래프 · 원인 · 조치 조회가 모두 이 길이다. 드라이버만 대역(시스템 밖), 클래스는 실제 것."""
    from agentsvc.tools.mcp_kg import KnowledgeGraph
    opened = neo4j_time.DateTime(2026, 12, 9, 19, 38, 54, 859000000, tzinfo=timezone.utc)

    class Record:
        def data(self):
            return {'id': 'INC-1', 'label': 'Incident', 'props': {'openedAt': opened}}

    class Tx:
        def run(self, q, **params):
            return [Record()]

    class Session:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def execute_read(self, fn): return fn(Tx())

    kg = KnowledgeGraph.__new__(KnowledgeGraph)
    kg.driver, kg._cache = type('D', (), {'session': lambda self: Session()})(), {'t0_graph_nodes': 'MATCH (n) RETURN n'}
    nodes = kg.graph('HYD-01')['nodes']
    assert nodes == [{'id': 'INC-1', 'label': 'Incident', 'props': {'openedAt': '2026-12-09T19:38:54.859000+00:00'}}]
    assert all(hasattr(KnowledgeGraph, m) for m in ('ping', 't1_causes', 'namespaces', 'template_text'))      # 클래스가 통째로 실린다
