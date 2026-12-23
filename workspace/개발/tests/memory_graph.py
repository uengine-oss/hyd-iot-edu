"""적재 코드가 보내는 질의만 아는 메모리 그래프 — Neo4j 가 없는 자리에서 묶음 쓰기의 논리(무엇을 몇 번에 어떻게 쓰는가)를 잰다.
질의의 글이 Neo4j 문법으로 맞는지는 재지 못한다(실제 Neo4j 의 test_graph_ingest · test_manual_graph 가 잰다). 모르는 질의는 실패한다."""
import copy, re


class Rows(list):
    def data(self): return [dict(r) for r in self]
    def single(self): assert len(self) <= 1, self; return self[0] if self else None
    def consume(self): return self


class Graph:
    def __init__(self): self.nodes, self.rels, self.queries, self.n, self.known, self.counted = {}, {}, [], 0, -1, None
    # 시험이 직접 만들고 보는 것
    def add(self, labels, **props): self.n += 1; self.nodes[self.n] = {'labels': labels.split(':'), 'props': {k: v for k, v in props.items() if v is not None}}; return self.n
    def link(self, a, kind, b, **props): self.n += 1; self.rels[self.n] = {'type': kind, 'a': a, 'b': b, 'props': props}
    def find(self, labels, value, key='id'):
        if self.known != len(self.nodes) or key != 'id': self.ids, self.known = {}, len(self.nodes); [self.ids.setdefault(n['props'].get(key), []).append(i) for i, n in self.nodes.items()]
        found = [i for i in self.ids.get(value, []) if i in self.nodes and set(labels.split(':')) <= set(self.nodes[i]['labels'])]
        if key != 'id': self.known = -1
        return found
    def ends(self):      # {노드: 닿은 관계} — 관계가 바뀐 뒤에만 다시 센다
        if self.counted != (len(self.rels), self.n):
            self.counted, self.touch = (len(self.rels), self.n), {}
            for k, r in self.rels.items(): self.touch.setdefault(r['a'], []).append(k); self.touch.setdefault(r['b'], []).append(k)
        return self.touch
    def shape(self): return sorted((sorted(n['labels']), sorted(n['props'].items(), key=str)) for n in self.nodes.values() if 'Ingestion' not in n['labels'][0]), sorted((r['type'], self.nodes[r['a']]['props']['id'], self.nodes[r['b']]['props']['id']) for r in self.rels.values())
    # 드라이버의 꼴
    def session(self): return self
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def execute_write(self, fn):
        kept = copy.deepcopy((self.nodes, self.rels))
        try: return fn(self)
        except BaseException: self.nodes, self.rels = kept; self.known, self.counted = -1, None; raise
    def execute_read(self, fn): return fn(self)
    def out(self, i, kinds): return [k for k in self.ends().get(i, []) if k in self.rels and self.rels[k]['a'] == i and self.rels[k]['type'] in kinds]
    def merge(self, i, props):
        for k, v in props.items():
            if v is None: self.nodes[i]['props'].pop(k, None)
            else: self.nodes[i]['props'][k] = v

    def run(self, q, **p):
        self.queries.append(q); q = re.sub(r'\s+', ' ', q).strip(); OWN = ('SOURCED_FROM', 'REPRESENTS')
        for pattern, fn in self.HANDLERS:
            m = re.fullmatch(pattern, q)
            if m: return Rows(fn(self, m, p, OWN) or [])
        raise AssertionError('모르는 질의: ' + q)

    def _constraint(self, m, p, own): pass
    def _read(self, m, p, own): return [{'id': i, 'p': dict(self.nodes[n]['props'])} for i in p['ids'] for n in self.find(m[1], i)]
    def _sources(self, m, p, own): return sorted(({'id': i, 'source': self.nodes[self.rels[k]['b']]['props']['id'], 'labels': self.nodes[self.rels[k]['b']]['labels'], 'props': dict(self.rels[k]['props']), 'rel': self.rels[k]['type']} for i in p['ids'] for n in self.find('InputData', i) for k in self.out(n, own)), key=lambda r: (r['id'], r['rel'] != 'SOURCED_FROM', r['source']))
    def _set(self, m, p, own):
        for row in p['rows']: [self.merge(n, row['props']) for n in self.find(m[1], row['id'])]
    def _cut(self, m, p, own):
        for i in p['ids']:
            for n in self.find('InputData', i): [self.rels.pop(k) for k in self.out(n, own)]
    def _tie(self, m, p, own):
        made = 0
        for row in p['rows']:
            for a in self.find('InputData', row['id']):
                for b in self.find(m[1], row['source']):
                    old = next((k for k in self.out(a, (m[2],)) if self.rels[k]['b'] == b), None)
                    if old is None: self.link(a, m[2], b, **row['props'])
                    else: self.rels[old]['props'] = dict(row['props'])
                    made += 1
        return [{'n': made}]
    def _create(self, m, p, own): [self.add(m[1], id=i) for i in p['ids']]
    def _receipt(self, m, p, own): return [{'fingerprint': n['props'].get('fingerprint'), 'status': n['props']['status']} for n in (self.nodes[i] for i in self.find('IngestionBatch', p['id']))]
    def _batch(self, m, p, own): self.add('IngestionBatch', id=p['id'], filename=p['filename'], fingerprint=p['fingerprint'], status='ACTIVE')
    def _clear(self, m, p, own): [self.merge(i, {'status': 'CLEARED'}) for i in self.find('IngestionBatch', p['id'])]
    def _claimed(self, m, p, own): return sorted(({'id': n['props']['id']} for n in self.nodes.values() if m[1] in n['labels'] and p['batch'] in n['props'].get('_ingest_batches', [])), key=lambda r: r['id'])
    def _more(self, m, p, own): return [{'id': i} for i in p['ids'] for n in self.find(m[1], i) if len(self.nodes[n]['labels']) > 1]
    def _linked(self, m, p, own): return [{'id': i} for i in p['ids'] for n in self.find(m[1], i) if any(n in (r['a'], r['b']) and not (m[2] and r['a'] == n and r['type'] in own) for r in (self.rels[k] for k in self.ends().get(n, []) if k in self.rels))]
    def _drop(self, m, p, own):
        for i in p['ids']:
            for n in self.find(m[1], i):
                assert not any(k in self.rels for k in self.ends().get(n, [])), f'관계가 남은 노드를 지운다: {i}'
                del self.nodes[n]
    def _unset(self, m, p, own):
        for i in p['ids']: [self.merge(n, p['props']) for n in self.find(m[1], i)]
    def _targets(self, m, p, own): return [{'id': i, 'labels': self.nodes[n]['labels']} for i in p['ids'] for n in self.find('StateVariable', i) + self.find('Measure', i)]
    # 문서 적재(manual_graph._replace · _validate_targets)
    def _there(self, m, p, own): return [{'value': v, 'id': self.nodes[n]['props']['id'], 'labels': self.nodes[n]['labels']} for v in p['ids'] for n in self.find(m[1], v, m[2])]
    def _cut_edges(self, m, p, own):
        cut = 0
        for row in p['rows']:
            same = [k for a in self.find(m[1], row['a']) for k in self.out(a, (m[2],)) if self.rels[k]['b'] in self.find(m[3], row['b']) and self.rels[k]['props'] == row['props']]
            for k in same[:row['n']]: del self.rels[k]; cut += 1
        return [{'n': cut}]
    def _overwrite(self, m, p, own):
        done = 0
        for props in p['rows']:
            for n in self.find(m[1], props['id']): self.nodes[n]['props'] = dict(props); done += 1
        return [{'n': done}]
    def _new(self, m, p, own): [self.add(m[1], **props) for props in p['rows']]
    def _new_edges(self, m, p, own):
        made = 0
        for row in p['rows']:
            for a in self.find(m[1], row['a']):
                for b in self.find(m[2], row['b']): self.link(a, m[3], b, **row['props']); made += 1
        return [{'n': made}]
    L = r'([\w:]+)'
    HANDLERS = [
        (r'CREATE CONSTRAINT .*', _constraint), (r'MERGE \(n:IngestionControl .*', _constraint),
        (rf'UNWIND \$ids AS id MATCH \(n:{L} \{{id:id\}}\) SET n.id=n.id RETURN id, properties\(n\) AS p', _read),
        (r'UNWIND \$ids AS id MATCH \(:InputData \{id:id\}\)-\[r:SOURCED_FROM\|REPRESENTS\]->\(s\) RETURN .*', _sources),
        (rf'UNWIND \$rows AS row MATCH \(n:{L} \{{id:row.id\}}\) SET n \+= row.props', _set),
        (r'UNWIND \$ids AS id MATCH \(:InputData \{id:id\}\)-\[r:SOURCED_FROM\|REPRESENTS\]->\(\) DELETE r', _cut),
        (rf'UNWIND \$rows AS row MATCH \(n:InputData \{{id:row.id\}}\), \(s:{L} \{{id:row.source\}}\) MERGE \(n\)-\[r:(\w+)\]->\(s\) SET r = row.props RETURN count\(r\) AS n', _tie),
        (r'UNWIND \$ids AS id MATCH \(x \{id:id\}\) WHERE x:StateVariable OR x:Measure RETURN .*', _targets),
        (rf'UNWIND \$ids AS id CREATE \(n:{L} \{{id:id\}}\)', _create),
        (r'MATCH \(b:IngestionBatch \{id:\$id\}\) RETURN .*', _receipt), (r'CREATE \(b:IngestionBatch .*', _batch), (r'MATCH \(b:IngestionBatch \{id:\$id\}\) SET .*', _clear),
        (rf'MATCH \(n:{L}\) WHERE \$batch IN n._ingest_batches RETURN .*', _claimed),
        (rf'UNWIND \$ids AS id MATCH \(n:{L} \{{id:id\}}\) WHERE size\(labels\(n\)\) > 1 RETURN id', _more),
        (rf'UNWIND \$ids AS id MATCH \(n:{L} \{{id:id\}}\)-\[r\]-\(\) WHERE true (AND NOT .*)?RETURN DISTINCT id', _linked),
        (rf'UNWIND \$ids AS id MATCH \(n:{L} \{{id:id\}}\) DELETE n', _drop),
        (rf'UNWIND \$ids AS id MATCH \(n:{L} \{{id:id\}}\) SET n \+= \$props', _unset),
        (rf'UNWIND \$ids AS value MATCH \(n:{L} \{{(\w+):value\}}\) SET n.id=n.id RETURN value, n.id AS id, labels\(n\) AS labels', _there),
        (rf'UNWIND \$rows AS row MATCH \(a:{L} \{{id:row.a\}}\)-\[r:(\w+)\]->\(b:{L} \{{id:row.b\}}\) WHERE properties\(r\) = row.props WITH row, collect\(r\) AS found UNWIND found\[0..row.n\] AS r DELETE r RETURN count\(\*\) AS n', _cut_edges),
        (rf'UNWIND \$rows AS props MATCH \(n:{L} \{{id:props.id\}}\) SET n=props RETURN count\(n\) AS n', _overwrite),
        (rf'UNWIND \$rows AS props CREATE \(n:{L}\) SET n=props', _new),
        (rf'UNWIND \$rows AS row MATCH \(a:{L} \{{id:row.a\}}\), \(b:{L} \{{id:row.b\}}\) CREATE \(a\)-\[r:(\w+)\]->\(b\) SET r=row.props RETURN count\(r\) AS n', _new_edges)]
