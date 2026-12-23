"""Transactional DDL ownership journal; never detach-delete another writer's data.

The small teaching deployment serializes ingestion with one Neo4j write lock.
Other graph writers do not take that lock: owned-field drift is checked and a
conflict requires reconciliation, rather than silently overwriting their edits.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone

from .ingest import names, validate_plan

INPUT_FIELDS = ('name', 'typeRef', 'variable', 'datasource', 'catalog', 'schema',
                'table', 'column', 'sqlType', 'assetColumn', 'derive', 'source_id', 'ingested_at')
SYSTEM_FIELDS = ('name', 'zone', 'source_id')
JOURNAL_FIELDS = ('_ingest_base', '_ingest_history', '_ingest_batches', '_ingest_created')
# A087: observations the DDL source sync records on a binding — system state, not someone's edit of the input
SYNC_FIELDS = ('sourceState', 'sourceLiveType', 'sourceLiveComment', 'sourceBaseComment', 'sourceCheckedAt')
# A9: the journal owns the input's outgoing SOURCED_FROM and (when a person approved a meaning) REPRESENTS. An entry without
# 'rel' is SOURCED_FROM, so histories written before A9 compare equal.
OWNED_RELS = ('SOURCED_FROM', 'REPRESENTS')


class Conflict(ValueError):
    pass


def _json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def _lock(tx):
    # Unique constraint is installed by ensure_schema before transactions begin.
    tx.run("MERGE (n:IngestionControl {id:'ingestion:ddl'}) "
           "ON CREATE SET n.sequence=0 "
           "SET n.name=coalesce(n.name,'DDL ingestion transaction lock'), n.sequence=coalesce(n.sequence,0)+1").consume()   # A092: schema requires name; older lock nodes had none


def ensure_schema(session):
    for label in ('IngestionControl', 'IngestionBatch', 'InputData', 'System'):
        session.run(f'CREATE CONSTRAINT ingest_{label.lower()}_id IF NOT EXISTS '
                    f'FOR (n:{label}) REQUIRE n.id IS UNIQUE').consume()


CHUNK = 500          # 한 쿼리에 싣는 항목 수. 한 건씩 쓰면 항목마다 쿼리가 아홉 번이라 표 30개(열 420개)에 23초가 걸렸다


def _chunks(rows, size=CHUNK):
    rows = list(rows)
    return (rows[i:i + size] for i in range(0, len(rows), size))


def _fields(label):
    return INPUT_FIELDS if label == 'InputData' else SYSTEM_FIELDS


def _read(tx, label, ids) -> dict:
    """{id: (속성, 이 일지가 갖는 상태)} — 없는 항목은 빠진다.
    Hold the node write locks through validation/restoration. A concurrent property writer cannot slip between our comparison and DELETE/SET."""
    out = {}
    for part in _chunks(ids):
        for row in tx.run(f'UNWIND $ids AS id MATCH (n:{label} {{id:id}}) SET n.id=n.id RETURN id, properties(n) AS p', ids=part).data():
            out[row['id']] = (dict(row['p']), {'props': {k: row['p'].get(k) for k in _fields(label)}, 'sources': []})
        if label == 'InputData':
            for r in tx.run('UNWIND $ids AS id MATCH (:InputData {id:id})-[r:SOURCED_FROM|REPRESENTS]->(s) '
                            'RETURN id, s.id AS source, labels(s) AS labels, properties(r) AS props, type(r) AS rel '
                            'ORDER BY id, rel DESC, source', ids=part).data():
                entry = {'id': r['source'], 'labels': r['labels'], 'props': r['props']}
                if r['rel'] == 'REPRESENTS':
                    entry['rel'] = 'REPRESENTS'
                out[r['id']][1]['sources'].append(entry)
    return out


def _apply(tx, label, states, extra=None):
    """states = {id: 상태} — 항목의 속성과 나가는 출처 관계를 그 상태로. extra = {id: 함께 적을 속성(일지)}."""
    for part in _chunks(states):
        tx.run(f'UNWIND $rows AS row MATCH (n:{label} {{id:row.id}}) SET n += row.props',
               rows=[{'id': nid, 'props': {**states[nid]['props'], **(extra or {}).get(nid, {})}} for nid in part]).consume()
        if label == 'InputData':
            tx.run('UNWIND $ids AS id MATCH (:InputData {id:id})-[r:SOURCED_FROM|REPRESENTS]->() DELETE r', ids=part).consume()
    if label != 'InputData':
        return
    by_kind = {}
    for nid, state in states.items():
        for source in state['sources']:
            rel, labels = source.get('rel', 'SOURCED_FROM'), source['labels']
            # Source identity includes its label; unrelated nodes can share an id.
            if rel not in OWNED_RELS or not labels or any(not l.replace('_', '').isalnum() for l in labels):
                raise Conflict('적재 기록을 읽을 수 없어 바꾸지 않았습니다(기록에 모르는 연결이 있습니다).')
            by_kind.setdefault((rel, ':'.join(labels)), []).append({'id': nid, 'source': source['id'], 'props': source['props']})
    for (rel, pattern), rows in by_kind.items():
        for part in _chunks(rows):
            made = tx.run(f'UNWIND $rows AS row MATCH (n:InputData {{id:row.id}}), (s:{pattern} {{id:row.source}}) '
                          f'MERGE (n)-[r:{rel}]->(s) SET r = row.props RETURN count(r) AS n', rows=part).single()['n']
            if made != len(part):
                raise Conflict('입력 데이터의 출처(시스템 · 상태 변수 · 성과 지표)가 지식에서 지워졌거나 둘 이상이라 넣지 않았습니다. 지식 지도에서 확인하세요.')


def _represent_labels(tx, targets) -> dict:
    """A9: the REPRESENTS target must be exactly one StateVariable or Measure of the graph."""
    rows = {}
    for r in tx.run('UNWIND $ids AS id MATCH (x {id:id}) WHERE x:StateVariable OR x:Measure RETURN id, labels(x) AS labels', ids=sorted(targets)).data() if targets else ():
        rows.setdefault(r['id'], []).append(list(r['labels']))
    lost = [t for t in sorted(targets) if len(rows.get(t, [])) != 1]
    if lost:
        raise Conflict(f"연결할 상태 변수 · 성과 지표가 지식에 없거나 둘 이상입니다: {' · '.join(lost)}")
    return {t: r[0] for t, r in rows.items()}


def _history(props, current):
    history = json.loads(props.get('_ingest_history', '[]'))
    if history and current != history[-1]['state']:
        raise Conflict(f"적재한 뒤에 「{props.get('name') or props.get('id')}」의 내용이나 출처가 지식 지도에서 따로 바뀌어 덮어쓰지 않았습니다. "
                       '바뀐 것을 원래대로 돌린 뒤 다시 하세요.')
    return history


def _claim(tx, label, items, batch, at):
    """항목들을 이 배치의 것으로 적는다 — 없으면 만들고, 있으면 앞 상태를 일지에 남기고 새 상태로 바꾼다."""
    items = {i['id']: i for i in items}
    held = _read(tx, label, items)
    fresh = [nid for nid in items if nid not in held]
    for part in _chunks(fresh):
        tx.run(f'UNWIND $ids AS id CREATE (n:{label} {{id:id}})', ids=part).consume()
    held.update(_read(tx, label, fresh))
    represents = _represent_labels(tx, {i['represents'] for i in items.values() if i.get('represents')})
    states, journals = {}, {}
    for nid, item in items.items():
        props, current = held[nid]
        created, history = nid in fresh, _history(props, current)
        base = props.get('_ingest_base', _json(current))
        # Existing semantic Systems retain their properties; DDL only claims usage.
        if label == 'System' and not created:
            state = current
        else:
            state = {'props': {k: dict(item, ingested_at=at).get(k) for k in _fields(label)}, 'sources': []}
            if label == 'InputData':
                state['sources'] = [{'id': item['system'], 'labels': ['System'], 'props': {}}]
                if item.get('represents'):
                    state['sources'].append({'id': item['represents'], 'labels': represents[item['represents']], 'props': {}, 'rel': 'REPRESENTS'})
        history.append({'batch': batch, 'state': state})
        states[nid] = state
        journals[nid] = {'_ingest_base': base, '_ingest_created': props.get('_ingest_created', created),
                         '_ingest_history': _json(history), '_ingest_batches': [h['batch'] for h in history]}
        if label == 'InputData':
            # A115: a reviewed (re-)ingestion is the new meaning; the next DDL sync records a fresh live-comment baseline
            journals[nid]['sourceBaseComment'] = None
    _apply(tx, label, states, journals)


def commit(session, plan, tell=lambda done, total: None):
    """검토한 계획을 한 거래로 쓴다(도중에 실패하면 아무것도 들어가지 않는다). tell(쓴 표, 쓸 표)은 표 몇 개를 쓸 때마다 부른다."""
    validate_plan(plan)
    payload = {k: plan[k] for k in ('batch', 'filename', 'systems', 'inputs')}
    # Order in the preview is not part of the content identity.
    payload.update(systems=sorted(payload['systems'], key=lambda i: i['id']),
                   inputs=sorted(payload['inputs'], key=lambda i: i['id']))
    fingerprint = hashlib.sha256(_json(payload).encode()).hexdigest()
    at = datetime.now(timezone.utc).isoformat()
    ensure_schema(session)

    def run(tx):
        _lock(tx)
        old = tx.run('MATCH (b:IngestionBatch {id:$id}) RETURN b.fingerprint AS fingerprint, b.status AS status',
                     id=plan['batch']).single()
        out = {'batch': plan['batch'], 'filename': plan['filename'],
               'systems': len(plan['systems']), 'inputs': len(plan['inputs']), 'replayed': bool(old)}
        if old:
            if old['fingerprint'] != fingerprint or old['status'] != 'ACTIVE':
                raise Conflict('이 표 정의는 이미 적재했거나 되돌린 것입니다. 파일을 다시 올려 적재하세요.')
            return out
        _claim(tx, 'System', payload['systems'], plan['batch'], at)
        tables = {}
        for item in payload['inputs']:
            tables.setdefault((item['schema'], item['table']), []).append(item)
        tell(0, len(tables))
        waiting = []
        for number, columns in enumerate(tables.values(), 1):      # 표 하나의 열은 함께 — 묶음이 차거나 마지막이면 쓴다
            waiting += columns
            if len(waiting) >= CHUNK or number == len(tables):
                _claim(tx, 'InputData', waiting, plan['batch'], at)
                waiting = []
                tell(number, len(tables))
        tx.run('CREATE (b:IngestionBatch {id:$id, name:$filename, filename:$filename, '
               'fingerprint:$fingerprint, status:"ACTIVE", createdAt:$at})',
               id=plan['batch'], filename=plan['filename'], fingerprint=fingerprint, at=at).consume()
        return out
    return session.execute_write(run)


def clear(session, batch):
    ensure_schema(session)

    def run(tx):
        _lock(tx)
        receipt = tx.run('MATCH (b:IngestionBatch {id:$id}) RETURN b.status AS status', id=batch).single()
        out = {'batch': batch, 'deleted': 0, 'restored': 0, 'retained': 0, 'replayed': False}
        if receipt is None:
            raise KeyError(batch)
        if receipt['status'] == 'CLEARED':
            return dict(out, replayed=True)
        for label in ('InputData', 'System'):
            ids = [r['id'] for r in tx.run(f'MATCH (n:{label}) WHERE $batch IN n._ingest_batches '
                                          'RETURN n.id AS id ORDER BY id', batch=batch)]
            held = _read(tx, label, ids)
            rest = {nid: [h for h in _history(*held[nid]) if h['batch'] != batch] for nid in ids}
            older = [nid for nid in ids if rest[nid]]                                  # 다른 배치도 쓰는 항목 — 남은 배치의 마지막 상태로
            _apply(tx, label, {nid: rest[nid][-1]['state'] for nid in older},
                   {nid: {'_ingest_history': _json(rest[nid]), '_ingest_batches': [h['batch'] for h in rest[nid]]} for nid in older})
            out['retained'] += len(older)
            mine = [nid for nid in ids if not rest[nid] and held[nid][0]['_ingest_created']]
            before = [nid for nid in ids if not rest[nid] and not held[nid][0]['_ingest_created']]      # 적재 전부터 있던 항목 — 적재 전 상태로
            _apply(tx, label, {nid: json.loads(held[nid][0]['_ingest_base']) for nid in before})
            out['restored'] += len(before)
            known = set(_fields(label)) | set(JOURNAL_FIELDS) | set(SYNC_FIELDS) | {'id'}
            extended = {nid for nid in mine if set(held[nid][0]) - known}
            linked = set()
            for part in _chunks(mine):
                extended |= {r['id'] for r in tx.run(f'UNWIND $ids AS id MATCH (n:{label} {{id:id}}) WHERE size(labels(n)) > 1 RETURN id', ids=part).data()}
                own = 'AND NOT (type(r) IN ["SOURCED_FROM","REPRESENTS"] AND startNode(r)=n) ' if label == 'InputData' else ''
                linked |= {r['id'] for r in tx.run(f'UNWIND $ids AS id MATCH (n:{label} {{id:id}})-[r]-() WHERE true {own}RETURN DISTINCT id', ids=part).data()}
            if label == 'InputData' and (linked or extended):
                stuck = [held[nid][0].get('name') or nid for nid in mine if nid in linked or nid in extended]
                raise Conflict(f"규칙이나 다른 지식이 쓰고 있는 입력 데이터가 있어 되돌리지 않았습니다: {names(stuck)}. 지식 지도에서 그 항목을 쓰는 곳을 먼저 정리하세요.")
            gone = [nid for nid in mine if nid not in linked and nid not in extended]
            for part in _chunks(gone):
                if label == 'InputData':
                    tx.run('UNWIND $ids AS id MATCH (:InputData {id:id})-[r:SOURCED_FROM|REPRESENTS]->() DELETE r', ids=part).consume()
                tx.run(f'UNWIND $ids AS id MATCH (n:{label} {{id:id}}) DELETE n', ids=part).consume()
            out['deleted'] += len(gone)
            stay = [nid for nid in mine if nid in linked or nid in extended]            # A generated System adopted by other data is preserved.
            out['retained'] += len(stay)
            for part in _chunks([*stay, *before]):
                tx.run(f'UNWIND $ids AS id MATCH (n:{label} {{id:id}}) SET n += $props', ids=part, props={k: None for k in JOURNAL_FIELDS}).consume()
        tx.run('MATCH (b:IngestionBatch {id:$id}) SET b.status="CLEARED", b.clearedAt=$at',
               id=batch, at=datetime.now(timezone.utc).isoformat()).consume()
        return out
    return session.execute_write(run)


BATCHES_Q = '''
MATCH (b:IngestionBatch {status:'ACTIVE'}), (n)
WHERE b.id IN n._ingest_batches
RETURN b.id AS batch, labels(n)[0] AS label, count(n) AS nodes, b.filename AS source
'''
