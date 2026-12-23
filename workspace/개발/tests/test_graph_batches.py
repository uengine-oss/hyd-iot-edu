"""지식 지도에 쓰는 두 적재(표 정의 · 문서)를 묶어서 쓴다: 한 건씩 쓰면 표 30개(열 420개)에 23초가 걸렸다. 묶어도 결과는 한 건씩 쓰던 것과 같아야 한다 —
적재하고 되돌리면 처음 모습, 두 번 적재한 것을 하나만 되돌리면 앞 적재의 모습, 도중에 실패하면 아무것도 들어가지 않은 모습."""
import pytest
from memory_graph import Graph
from procsvc import graph_ingest as gi, ingest, manual_graph as mg

DDL = ''.join(f"create table t_{n:03} (  -- MES: 표 {n}\n id int primary key, asset text references assets(code), {', '.join(f'c{c} int' for c in range(20))});\n" for n in range(60))


def plan(n=1, systems=None, text=DDL):
    tables = ingest.parse_ddl(text)
    return {k: v for k, v in ingest.plan(tables, filename='big.sql', batch=f'b{n}', systems=systems).items() if k in ('batch', 'filename', 'systems', 'inputs')}


@pytest.fixture
def graph():
    g = Graph(); g.add('System', id='sys:mes', name='MES', zone='IT', source_id='seed'); g.add('System', id='sys:erp', name='ERP', zone='IT', source_id='seed')
    return g


def test_표_60개를_넣고_되돌리면_처음_모습이고_쿼리는_열의_수만큼_늘지_않는다(graph):
    before, p, told = graph.shape(), plan(), []
    out = gi.commit(graph, p, tell=lambda done, total: told.append((done, total)))
    assert out['inputs'] == 1200 and len(graph.nodes) == 2 + 1200 + 1
    assert len(graph.queries) < 60, len(graph.queries)                      # 열 1,200개 × 아홉 번이 아니다
    assert told[0] == (0, 60) and told[-1] == (60, 60) and [d for d, _ in told] == sorted(d for d, _ in told)      # 화면의 「표 40 / 60」
    assert sum(r['type'] == 'SOURCED_FROM' for r in graph.rels.values()) == 1200
    cleared = gi.clear(graph, 'b1')
    assert cleared['deleted'] == 1200 and graph.shape() == before


def test_같은_열을_두_번_적재하고_뒤의_것만_되돌리면_앞_적재의_출처로_돌아간다(graph):
    small = DDL.split('create table t_002')[0]
    first, second = plan(1, text=small), plan(2, systems={'t_000': 'sys:erp', 't_001': 'sys:erp'}, text=small)
    gi.commit(graph, first); one = graph.shape(); gi.commit(graph, second)
    assert {t for _, _, t in graph.shape()[1]} == {'sys:erp'}
    out = gi.clear(graph, 'b2')
    assert out['retained'] >= 40 and [r for r in graph.shape()[1]] == one[1]


def test_넣은_입력을_규칙이_쓰고_있으면_이름으로_말하고_아무것도_지우지_않는다(graph):
    p = plan(text=DDL.split('create table t_001')[0]); gi.commit(graph, p)
    graph.link(graph.add('Rule', id='rule:x'), 'TESTS', graph.find('InputData', p['inputs'][0]['id'])[0])
    before = graph.shape()
    with pytest.raises(gi.Conflict, match='t_000 c0'): gi.clear(graph, 'b1')
    assert graph.shape() == before


def test_출처_시스템이_도중에_지워지면_아무것도_넣지_않는다(graph):
    p = plan(text=DDL.split('create table t_001')[0]); before = graph.shape()
    p['inputs'][3]['represents'] = 'sv:gone'
    with pytest.raises(gi.Conflict, match='sv:gone'): gi.commit(graph, p)
    assert graph.shape() == before


# ---- 문서 적재
def snap(n, tag=''):
    nodes = [{'labels': ['ManualSection'], 'props': {'id': f'sec:{i}', 'title': f'절 {i}{tag}'}} for i in range(n)] + [{'labels': ['Step'], 'props': {'id': f'st:{i}', 'text': f'단계 {i}'}} for i in range(n)]
    return {'nodes': nodes, 'edges': [{'type': 'REFERS_TO', 'from_labels': ['Step'], 'from_id': f'st:{i}', 'to_labels': ['ManualSection'], 'to_id': f'sec:{i}', 'props': {'n': i}} for i in range(n)]}


@pytest.fixture
def quiet(monkeypatch):
    monkeypatch.setattr(mg.manual_references, 'incoming_dependencies', lambda *a: [])
    monkeypatch.setattr(mg, 'detach_history', lambda *a: []); monkeypatch.setattr(mg, 'reattach_history', lambda *a: [])


def test_큰_문서를_넣고_줄여_개정하면_남은_것은_고쳐지고_빠진_것은_지워지며_센_진행이_끝까지_간다(quiet):
    g, told, empty = Graph(), [], {'nodes': [], 'edges': []}
    mg._replace(g, empty, snap(1200), [], tell=lambda d, t: told.append((d, t)))
    assert len(g.nodes) == 2400 and len(g.rels) == 1200 and told[-1] == (3600, 3600) and len(g.queries) < 20
    g.queries.clear(); mg._replace(g, snap(1200), snap(700, ' 고침'), [])
    assert len(g.nodes) == 1400 and len(g.rels) == 700 and all(n['props']['title'].endswith('고침') for n in g.nodes.values() if n['labels'] == ['ManualSection']) and len(g.queries) < 25


def test_지울_연결이_그새_바뀌었으면_멈추고_그_까닭을_말한다(quiet):
    g = Graph(); mg._replace(g, {'nodes': [], 'edges': []}, snap(3), []); g.rels[next(iter(g.rels))]['props'] = {'n': 99}
    with pytest.raises(mg.Conflict, match='아무것도 넣지 않았습니다'): g.execute_write(lambda tx: mg._replace(tx, snap(3), snap(2), []))
    assert len(g.nodes) == 6 and len(g.rels) == 3


def test_다른_문서가_쓰는_절차_번호와_지식에_없는_대상은_이름으로_거절한다(monkeypatch):
    monkeypatch.setattr(mg, '_holder', lambda *a: '다른 문서의')
    g = Graph(); g.add('Skill', id='skill:other', sopId='SOP-1', name='이미 있는 절차')
    mine = {'nodes': [{'labels': ['Skill'], 'props': {'id': 'skill:mine', 'sopId': 'SOP-1', 'name': '새 절차'}}], 'edges': []}
    with pytest.raises(mg.Conflict, match='절차 번호 SOP-1은 다른 문서의 조치 방법이 이미 씁니다'): mg._validate_targets(g, mine, [])
    mine['nodes'][0]['props']['sopId'] = 'SOP-2'; mine['edges'] = [{'type': 'APPROVED_BY', 'from_labels': ['Skill'], 'from_id': 'skill:mine', 'to_labels': ['Role'], 'to_id': 'role:none', 'props': {}}]
    with pytest.raises(mg.Conflict, match='role:none'): mg._validate_targets(g, mine, [])
    g.add('Role', id='role:none'); mg._validate_targets(g, mine, [])
