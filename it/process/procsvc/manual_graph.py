"""Atomic, source-owned SOP graph replacement with checked, latest-first undo.

Originals and extraction coordinates live in ManualSources. Graph batches retain
the reviewed before/after snapshots. An externally edited graph is never silently
replaced; its owner must reconcile that conflict first.

Execution history (F-2): the case projection records which SOP a person chose and which cause an incident
was diagnosed as by pointing at document-owned nodes (HISTORY_RELATIONS). That history is an audit record, not part of the
document's graph: it is split off before the drift check, and a revision updates surviving nodes in place so it stays attached.
A revision or rollback that drops a node it points at does not stop on it: the record (its source is the process store, the
graph node is a projection) keeps the dropped node's id in its own property and only the edge goes; when a later batch brings a
node with that id back, the edge is put back (detach_history · reattach_history — the same rule as deleting a screen-made skill,
skill_graph.remove). So a document can be emptied and refilled after people decided cases on it.

Ownership (C1): which nodes a document owns is the document's journal (ManualIngestionDocument.snapshot = the reviewed
after-state of its head batch). The original four labels (KnowledgeSource · ManualSection · Skill · Step) and their edges
still carry `_manual_document` because schema v2 declares it there and other readers use it (admin skill edit, AFFECTS).
The knowledge labels added by C1 (FailureMode · Cause · Evidence · Rule) and the new items a person chose to put in (Component ·
Symptom · Sensor of the document's own equipment — manual_knowledge.NEW_KINDS) and their relationships carry no extra property —
schema v2 stays unchanged — and are owned through the journal only. The snapshot of a document is every owned node and
every relationship touching one except listed execution history and exact references owned by another active document.
Unjournaled foreign references are still drift; a referenced node cannot be dropped until its dependent document is reviewed.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone

from hydcommon.words import particle

from .manual_review import canonical, document_key
from .kgadmin import skill_id
from . import kgadmin, manual_knowledge, manual_references


class Conflict(ValueError):
    pass


CHUNK = 500          # 한 쿼리에 싣는 노드 · 관계 수. 한 건씩 쓰면 300쪽 문서에 쿼리가 만 번을 넘는다


def _chunks(rows, size=CHUNK):
    rows = list(rows)
    return (rows[i:i + size] for i in range(0, len(rows), size))


def _by_kind(edges):
    """관계를 (양 끝 종류, 관계 이름)마다 묶는다 — 쿼리는 종류와 이름을 글로 적어야 해서 묶음마다 한 쿼리다."""
    out = {}
    for e in edges:
        out.setdefault((':'.join(e['from_labels']), e['type'], ':'.join(e['to_labels'])), []).append(e)
    return out.items()


TAGGED_LABELS = ('KnowledgeSource', 'ManualSection', 'Skill', 'Step')          # carry _manual_document (schema-declared)
KNOWLEDGE_LABELS = ('FailureMode', 'Cause', 'Evidence', 'Rule',                # C1: owned through the journal
                    'Component', 'Symptom', 'Sensor')                          # 새 항목 제안(manual_knowledge.NEW_KINDS) — 사람이 넣기를 고른 것
LABELS = TAGGED_LABELS + KNOWLEDGE_LABELS
TAGGED_RELATIONS = ('PART_OF', 'HAS_STEP', 'REFERS_TO', 'REMEDIED_BY', 'MITIGATED_BY', 'PREVENTED_BY', 'APPROVED_BY', 'HAS_SKILL', 'OUTPUTS',
                    'AFFECTS', 'DOCUMENTS')
KNOWLEDGE_RELATIONS = ('OCCURS_IN', 'INDICATES', 'LEADS_TO', 'CAUSES', 'INVOLVES_PART', 'DISTURBS', 'EVIDENCED_BY', 'ADDRESSES',
                       'CONSISTS_OF', 'HAS_RULE', 'TESTS', 'APPLIES_TO', 'PENALIZES', 'DERIVED_FROM', 'MONITORED_BY', 'OBSERVED_BY')
RELATIONS = TAGGED_RELATIONS + KNOWLEDGE_RELATIONS
# Execution history the case projection attaches to document-owned nodes (procsvc/case_projection.py DECISION_CASE_Q ·
# INCIDENT_Q): (outside label, relation, owned label, the record's own property holding the target id — the projection sets it
# on every write). Only these are kept across revisions; any other foreign edge is drift.
HISTORY_RELATIONS = (('DecisionCase', 'CHOSE', 'Skill', 'chosenSkill'), ('Incident', 'DIAGNOSED_AS', 'Cause', 'diagnosedCause'))
# labels a document's edges may point at outside the document (existing structure or another source's knowledge)
TARGET_LABELS = LABELS + ('Role', 'System', 'StateVariable', 'Measure', 'Part', 'Action', 'DecisionTable', 'InputData')
#: 거절 문장에서 노드 종류를 부르는 이름 — 지식 지도 화면(it/portal/www/enterprise.js LABEL_KO)과 같은 이름이다(시험 test_manual_graph 가 두 사전을 견준다)
LABEL_KO = {'KnowledgeSource': '지식 출처', 'ManualSection': '매뉴얼 절', 'Skill': '조치 방법', 'Step': '절차 단계', 'FailureMode': '고장 유형',
            'Cause': '원인', 'Evidence': '증거', 'Rule': '규칙', 'Role': '역할', 'System': '시스템', 'StateVariable': '상태 변수', 'Measure': '성과 지표',
            'Component': '구성 요소', 'Symptom': '증상', 'Sensor': '센서', 'Part': '부품', 'Action': '세부 동작', 'DecisionTable': '결정표',
            'InputData': '입력 데이터'}


def ensure_schema(session):
    for label in (*TAGGED_LABELS, 'ManualIngestionDocument', 'ManualIngestionBatch', 'IngestionControl'):
        session.run(f'CREATE CONSTRAINT manual_{label.lower()}_id IF NOT EXISTS '
                    f'FOR (n:{label}) REQUIRE n.id IS UNIQUE').consume()
    # Existing SOP authoring already promises one skill per SOP number. Enforce it
    # for writers which do not participate in the ingestion lock too.
    session.run('CREATE CONSTRAINT manual_skill_sop IF NOT EXISTS '
                'FOR (n:Skill) REQUIRE n.sopId IS UNIQUE').consume()


def _lock(tx):
    tx.run("MERGE (n:IngestionControl {id:'ingestion:manual'}) "
           "ON CREATE SET n.sequence=0 "
           "SET n.name=coalesce(n.name,'manual ingestion transaction lock'), n.sequence=coalesce(n.sequence,0)+1").consume()   # A092: schema requires name


def _sort(snapshot):
    return {key: sorted(value, key=canonical) for key, value in snapshot.items()}


def owned_keys(snapshot):
    """(label, id) of every node a journal snapshot owns."""
    return sorted({(n['labels'][0], n['props']['id']) for n in (snapshot or {}).get('nodes') or []})


def _is_history(edge, from_owned, to_owned):
    return not from_owned and to_owned and any(
        out in edge['from_labels'] and kind == edge['type'] and own in edge['to_labels'] for out, kind, own, _ in HISTORY_RELATIONS)


def detach_history(tx, label, nid):
    """The history edges into (label, nid) are removed and each record keeps nid in its own property (HISTORY_RELATIONS).
    Called before that node is deleted. Returns [{from_labels, from_id, type, to_labels, to_id}] of the removed edges."""
    out = []
    for source, kind, own, prop in HISTORY_RELATIONS:
        if own != label:
            continue
        out += [dict(r, from_labels=sorted(r['from_labels']), to_labels=[label], to_id=nid, type=kind) for r in tx.run(
            f'MATCH (x:{source})-[r:{kind}]->(n:{own} {{id:$id}}) SET x.{prop}=n.id '
            'WITH x, r, labels(x) AS from_labels, x.id AS from_id DELETE r RETURN from_labels, from_id', id=nid).data()]
    return out


def reattach_history(tx, label, nid):
    """A node (label, nid) that has just been created again gets back the history edges of the records that kept its id
    (detach_history, or a case projected while the node was absent). Returns the restored edges like detach_history."""
    out = []
    for source, kind, own, prop in HISTORY_RELATIONS:
        if own != label:
            continue
        out += [dict(r, from_labels=sorted(r['from_labels']), to_labels=[label], to_id=nid, type=kind) for r in tx.run(
            f'MATCH (n:{own} {{id:$id}}) MATCH (x:{source}) WHERE x.{prop} = $id AND NOT (x)-[:{kind}]->(n) '
            f'MERGE (x)-[:{kind}]->(n) RETURN labels(x) AS from_labels, x.id AS from_id', id=nid).data()]
    return out


def _foreign_references(tx, document, owned):
    """Only an exact edge owned by another active document is a managed dependency.
    Unknown/ad-hoc edges still remain drift; no foreign ownership is inferred from a label alone.
    """
    mine = set(owned)
    result = []
    for row in tx.run('MATCH (d:ManualIngestionDocument) WHERE d.id <> $document AND d.head IS NOT NULL '
                      'RETURN d.id AS document, d.snapshot AS snapshot', document=document).data():
        try:
            snapshot = json.loads(row['snapshot'])
            theirs = set(owned_keys(snapshot))
        except (ValueError, TypeError, KeyError, AttributeError):
            continue    # no trustworthy ownership; touching edges remain drift
        for edge in snapshot.get('edges') or []:
            if not isinstance(edge, dict) or not {'type','from_labels','from_id','to_labels','to_id','props'} <= edge.keys():
                continue
            if edge['type'] == 'DOCUMENTS':
                continue     # stronger source-section/contract validation belongs to manual_references
            source = (':'.join(edge['from_labels']), edge['from_id'])
            target = (':'.join(edge['to_labels']), edge['to_id'])
            if (source in mine and target in theirs) or (target in mine and source in theirs):
                result.append(dict(document=row['document'], edge=edge))
    return result


def _snapshot(tx, document, owned=(), foreign=None, journal=None):
    """The current graph state of what the document owns, as (graph, history, screen).

    graph: its journal-owned nodes (plus any node still tagged with the document, so a tagged node missing from the journal
    shows up as drift) and every relationship touching one of them, except history: the HISTORY_RELATIONS edges that come
    from outside the document into an owned node, and screen: edges between an owned node and a skill made on the skill screen
    (C4 — skill_graph links it to the document's failure mode and candidate rules) that the journal does not record. Managed
    cross-document edges are preserved separately."""
    by_label = {}
    for label, nid in owned:
        by_label.setdefault(label, []).append(nid)
    rows = {}
    for label, ids in by_label.items():
        if label not in LABELS:
            raise Conflict(UNREADABLE)
        for r in tx.run(f'MATCH (n:{label}) WHERE n.id IN $ids SET n.id=n.id '
                        'RETURN elementId(n) AS eid, labels(n) AS labels, properties(n) AS props', ids=ids).data():
            rows[r['eid']] = r
    for r in tx.run('MATCH (n) WHERE n._manual_document=$document SET n.id=n.id '
                    'RETURN elementId(n) AS eid, labels(n) AS labels, properties(n) AS props', document=document).data():
        rows[r['eid']] = r
    nodes = [dict(labels=sorted(r['labels']), props=r['props']) for r in rows.values()]
    found = tx.run('MATCH (a)-[r]->(b) WHERE elementId(a) IN $e OR elementId(b) IN $e '
                   'RETURN elementId(a) AS from_eid, labels(a) AS from_labels, a.id AS from_id, '
                   'elementId(b) AS to_eid, labels(b) AS to_labels, b.id AS to_id, '
                   'a:Skill AND a._manual_document IS NULL AS from_screen, b:Skill AND b._manual_document IS NULL AS to_screen, '
                   'type(r) AS type, properties(r) AS props', e=list(rows)).data() if rows else []
    edges, history, screen = [], [], []
    managed = {canonical(r['edge']) for r in (_foreign_references(tx, document, owned) if foreign is None else foreign)}
    recorded = {canonical(e) for e in (journal or {}).get('edges') or []}      # 문서 자신이 그은 관계(규칙이 기존 skill:… 을 가리키는 OUTPUTS 등)는 화면 관계가 아니다
    for edge in found:
        from_owned, to_owned = edge.pop('from_eid') in rows, edge.pop('to_eid') in rows
        from_screen, to_screen = edge.pop('from_screen'), edge.pop('to_screen')
        edge['from_labels'].sort()
        edge['to_labels'].sort()
        if ((from_owned and not to_owned and to_screen) or (to_owned and not from_owned and from_screen)) and canonical(edge) not in recorded:
            # 조치 방법 화면에서 만든 조치 방법(문서 소유가 아닌 Skill — skill_graph.write)이 이 문서의 고장 유형 · 후보 규칙에 그은 관계: 그 화면이 관리하는
            # 바깥 참조다(다른 문서의 참조와 같은 갈래). 일지 대조에서 빼고 제자리에 둔다 — 이어진 노드를 이 판이 지우면 _replace 가 길을 말하며 거절한다
            screen.append(edge)
            continue
        if canonical(edge) in managed:
            managed.remove(canonical(edge))   # a duplicate edge is drift, not another exempt dependency
            continue
        if not from_owned and to_owned and edge['type'] == 'DOCUMENTS' and manual_references.provenance(tx, edge):
            # Verified source dependency is not execution HISTORY. Keep it in
            # place; _replace separately refuses deletion/contract changes.
            continue
        (history if _is_history(edge, from_owned, to_owned) else edges).append(edge)
    return _sort({'nodes': nodes, 'edges': edges}), sorted(history, key=canonical), screen


def _node_text(labels, nid):
    return f"{':'.join(labels)} {nid}"


def _named(labels, nid, props=None):
    """학생에게 가는 거절 문장의 노드 이름: 「원인 「팬 구동 불량」」. 이름이 없으면(이 판에도 지금 지식에도 없는 노드) 그 id 를 그대로 둔다."""
    kind = ' · '.join(LABEL_KO.get(label, label) for label in labels)
    name = (props or {}).get('name') or (props or {}).get('title') or (props or {}).get('sopId')
    return f"{kind} 「{name}」" if name else f"{kind} {nid}"


def _document_name(tx, document):
    """문서의 그래프 열쇠(manual_review.document_key — 테넌트 해시:uuid)를 화면에서 부르는 이름으로: 그 문서의 지금 판을 적재한 파일 이름."""
    row = tx.run('MATCH (d:ManualIngestionDocument {id:$id}) OPTIONAL MATCH (b:ManualIngestionBatch {id:d.head}) RETURN b.receipt AS receipt',
                 id=document).single()
    try:
        name = json.loads(row['receipt']).get('filename') if row and row['receipt'] else None
    except (TypeError, ValueError):
        name = None
    return f"「{name}」" if name else '(적재 기록을 읽지 못한 문서)'


def _holder(tx, label, nid):
    """이미 지식에 있는 노드를 가진 쪽을 거절 문장에서 부르는 말: 그 노드를 적재 기록(일지)에 가진 문서(「다른 문서 「파일 이름」의」), 어느 문서의 것도
    아니면 기본 제공 지식이나 조치 방법 화면에서 만든 것이다."""
    for row in tx.run('MATCH (d:ManualIngestionDocument) WHERE d.head IS NOT NULL RETURN d.id AS id, d.snapshot AS snapshot').data():
        try:
            mine = (label, nid) in set(owned_keys(json.loads(row['snapshot'])))
        except (ValueError, TypeError, KeyError, AttributeError):
            continue      # 읽지 못한 일지로 소유를 짐작하지 않는다(_foreign_references 와 같다)
        if mine:
            return f"다른 문서 {_document_name(tx, row['id'])}의"
    return '기본 제공 지식이나 「지식 › 조치 방법」 화면의'


def _node_props(tx, labels, nid):
    row = tx.run(f"MATCH (n:{':'.join(labels)} {{id:$id}}) RETURN properties(n) AS p", id=nid).single()
    return row['p'] if row else None


def _spoken(labels, nid):
    """거절 문장의 항목 하나: 종류 이름과 id(이름이 바뀌었을 수 있어 id 로 짚는다)."""
    return f"{' · '.join(LABEL_KO.get(label, label) for label in labels)} {nid}"


DRIFT_SHOWN = 5          # items named per kind in a drift refusal; the rest are counted


def _drift(expected, current):
    """What differs between the journal and the graph, named, for the refusal message ('' when equal)."""
    def keyed(snapshot):
        return {(tuple(n['labels']), n['props'].get('id')): n['props'] for n in snapshot['nodes']}
    want, have = keyed(expected), keyed(current)
    want_edges = [canonical(e) for e in expected['edges']]
    have_edges = [canonical(e) for e in current['edges']]
    extra = [e for e in current['edges'] if have_edges.count(canonical(e)) > want_edges.count(canonical(e))]
    missing = [e for e in expected['edges'] if want_edges.count(canonical(e)) > have_edges.count(canonical(e))]
    parts = []
    for title, items in (('기록에 없는 항목', [_spoken(*k) for k in have if k not in want]),
                         ('사라진 항목', [_spoken(*k) for k in want if k not in have]),
                         ('내용이 바뀐 항목', [_spoken(*k) for k in want if k in have and want[k] != have[k]]),
                         ('기록에 없는 연결', sorted({f"{_spoken(e['from_labels'], e['from_id'])} → {_spoken(e['to_labels'], e['to_id'])}" for e in extra})),
                         ('사라지거나 바뀐 연결', sorted({f"{_spoken(e['from_labels'], e['from_id'])} → {_spoken(e['to_labels'], e['to_id'])}" for e in missing}))):
        if items:
            more = f' 외 {len(items) - DRIFT_SHOWN}건' if len(items) > DRIFT_SHOWN else ''
            parts.append(f"{title} {len(items)}건: {', '.join(items[:DRIFT_SHOWN])}{more}")
    return '; '.join(parts)


def _check_unchanged(expected, current, message):
    """Equality with the journal is the rule; _drift only names what differs."""
    expected = _sort(expected)
    if current != expected:
        drift = _drift(expected, current)
        raise Conflict(f'{message} — {drift}' if drift else message)


def _history_summary(history):
    """History per owned node and relation type, e.g. [{node: 'Skill skill:sop-pur-13', type: 'CHOSE', count: 3}]."""
    counts = {}
    for edge in history:
        key = (_node_text(edge['to_labels'], edge['to_id']), edge['type'])
        counts[key] = counts.get(key, 0) + 1
    return [dict(node=node, type=kind, count=n) for (node, kind), n in sorted(counts.items())]


def _history_receipt(history, detached, reattached):
    """Receipt fields: history_kept (still attached to a node the batch kept), history_detached (the node went — the record
    keeps its id), history_reattached (a node came back and got its records' edges again)."""
    gone = {canonical(dict(from_labels=e['from_labels'], from_id=e['from_id'], type=e['type'], to_labels=e['to_labels'], to_id=e['to_id']))
            for e in detached}
    kept = [e for e in history if canonical({k: e[k] for k in ('from_labels', 'from_id', 'type', 'to_labels', 'to_id')}) not in gone]
    return dict(history_kept=_history_summary(kept), history_detached=_history_summary(detached),
                history_reattached=_history_summary(reattached))


def candidate_joins(plan):
    """A075: 이 문서의 조치 방법이 이어 붙는 기존 후보 규칙 {절차 번호: [규칙 id, …]} — 실제로 OUTPUTS 를 잇는 것만(빈 목록은 싣지 않는다).
    절차 번호(p['id'])로 묶는 것은 적재 화면이 검토한 절차의 이름을 그 번호로 찾기 때문이다.
    plan['candidate_rules'](고장 유형만으로 고르는 규칙 — manual_api 가 적재 직전에 읽는다)에서, 문서가 스스로 후보 규칙을 적은 조치 방법 ·
    그 문서의 규칙 · 바로잡는 관계가 아닌 조치(예방 · 참고 절차)를 뺀다. 그래프 쓰기(desired)와 적재 영수증(_receipt)이 이 한 판정을 쓴다."""
    own_candidates, own_rules = manual_knowledge.own_candidate_outputs(plan, skill_id)
    joins = {}
    for p in plan['procedures']:
        if p.get('kind') == 'reference' or skill_id(p['id']) in own_candidates or p.get('relation') not in kgadmin.CORRECTIVE_RELATIONS:
            continue
        rules = [rule for rule in (plan.get('candidate_rules') or {}).get(p['failureMode'], []) if rule not in own_rules]
        if rules:
            joins[p['id']] = rules
    return joins


def desired(plan):
    document = plan['document']
    prefix = 'manual:' + document + ':' + plan['sha256']
    nodes, edges = [], []

    def node(label, nid, **props):
        tag = {'_manual_document': document} if label in TAGGED_LABELS else {}
        nodes.append({'labels': [label], 'props': dict(id=nid, **tag, **props)})
        return label, nid

    def edge(a, kind, b, tagged=None, **props):
        # tagged=False: a C1 knowledge edge of a type the A075/A079 paths also write tagged (OUTPUTS) — schema v2 declares no
        # _manual_document on it, so the document's own rule outputs stay untagged and are owned through the journal.
        tag = {'_manual_document': document} if (kind in TAGGED_RELATIONS if tagged is None else tagged) else {}
        edges.append(dict(from_labels=[a[0]], from_id=a[1], to_labels=[b[0]], to_id=b[1],
                          type=kind, props={**tag, **props}))

    source = node('KnowledgeSource', 'ks:' + prefix, name=plan['filename'], kind='manual',
                  source_id=plan['source_id'], document_id=plan['document_id'], sha256=plan['sha256'],
                  extractor=plan['extractor'])
    sections = {}
    for s in plan['sections']:
        key = hashlib.sha256(s['ref'].encode()).hexdigest()
        sections[s['ref']] = node('ManualSection', prefix + ':section:' + key, ref=s['ref'],
                       title=s['title'], excerpt=s['excerpt'], source_id=plan['source_id'],
                       citation=canonical(s['anchor']))
        edge(sections[s['ref']], 'PART_OF', source)
    fms, causes = manual_knowledge.desired(plan, node, edge, sections, skill_id)
    joins = candidate_joins(plan)
    # 절차의 수행 시스템은 의미 검사(manual_knowledge.check_graph → performers)가 지금 그래프의 설비 구조로 정한 값만 쓴다 — 여기서 절차 종류만 보고 CMMS · SCADA 를
    # 채우면 다른 설비(학생 설비)의 절차도 이 시스템의 업무 시스템이 수행한다고 지식 지도에 적혔다
    performers = plan.get('performers')
    if not isinstance(performers, dict):
        raise ValueError('절차의 수행 시스템이 정해지지 않았습니다(check_graph를 먼저 거쳐야 합니다)')
    for p in plan['procedures']:
        if p.get('kind') == 'reference':
            manual_references.reference_shape(p['id'], p)
            existing = p.get('existing_skill_id')
            target = ('Skill', existing) if existing else node('Skill', skill_id(p['id']), name=p['name'], sopId=p['id'],
                kind='reference', executable=False, description=f"문서 {plan['filename']}의 참고 절차(실행하지 않음)",      # 학생이 올린 문서도 같은 판이라 「제공 문서」라 하지 않는다
                source_id=plan['source_id'], citation=canonical(p['anchor']))
            for step in p['steps']:
                # Source version identity is distinct from stable active Step.
                step_key = hashlib.sha256(p['id'].encode()).hexdigest()
                st = node('Step', prefix + ':reference:' + step_key + ':' + str(step['order']),
                          order=step['order'], text=step['text'], source_id=plan['source_id'], citation=canonical(step['anchor']))
                edge(st, 'REFERS_TO', sections[step['manual']])
                edge(st, 'DOCUMENTS', target) if existing else edge(target, 'HAS_STEP', st)
            continue
        skill = node('Skill', skill_id(p['id']), name=p['name'], sopId=p['id'], kind=p['kind'],
                     description=f"문서 {plan['filename']}에서 검토해 넣은 조치 방법", source_id=plan['source_id'],
                     citation=canonical(p['anchor']), **{k: p[k] for k in ('scope', 'executable', 'supplier_policy') if k in p},
                     **({'maintenance_policy':canonical(p['maintenance_policy'])} if p.get('maintenance_policy') else {}),
                     **({'purchase_comparison_policy':canonical(p['purchase_comparison_policy'])} if p.get('purchase_comparison_policy') else {}))
        if p.get('scope') == 'purchase':
            for part in p['parts']:
                edge(skill, 'INVOLVES_PART', ('Part', part))
        else:
            edge(fms.get(p['failureMode'], ('FailureMode', p['failureMode'])), p['relation'], skill)
        for rule in joins.get(p['id'], []):
            edge(('Rule', rule), 'OUTPUTS', skill)          # A075: the reviewed SOP joins the failure mode's candidate rules(candidate_joins)
        if p.get('approver'):
            edge(skill, 'APPROVED_BY', ('Role', p['approver']))
        for a in p.get('affects') or []:            # A079: reviewed impact → the SOP reaches the BSC like seeded skills
            edge(skill, 'AFFECTS', (a['label'], a['target']), sign=a['sign'], **({'note': a['note']} if a['note'] else {}))
        for seq, a in enumerate(p.get('actions') or [], 1):          # C1: atomic actions with their values (card · execution)
            edge(skill, 'CONSISTS_OF', ('Action', a['action']), seq=seq, **({'value': a['value']} if a['value'] is not None else {}))
        for c in p.get('addresses') or []:                           # C1: the cause this SOP fixes
            edge(skill, 'ADDRESSES', causes.get(c, ('Cause', c)))
        if p['id'] not in performers:
            raise ValueError(f"{p['id']}: 이 절차의 수행 시스템이 정해지지 않았습니다(check_graph를 먼저 거쳐야 합니다)")
        if performers[p['id']]:
            edge(('System', performers[p['id']]), 'HAS_SKILL', skill)
        for step in p['steps']:
            st = node('Step', skill[1] + ':' + str(step['order']), order=step['order'], text=step['text'],
                      source_id=plan['source_id'], citation=canonical(step['anchor']))
            edge(skill, 'HAS_STEP', st)
            edge(st, 'REFERS_TO', sections[step['manual']])
    return _sort(dict(nodes=nodes, edges=edges))


def sop_conflicts(session, document, sop_ids):
    """Which proposed SOP ids are already a Skill owned by someone else (another manual document or admin knowledge)."""
    if not sop_ids:return []
    def read(tx):
        rows=tx.run('MATCH (k:Skill) WHERE k.sopId IN $ids RETURN k.sopId AS sop, k.id AS id, k._manual_document AS owner',ids=list(sop_ids)).data()
        return [dict(sop=r['sop'],skill=r['id'],owner=r['owner'] or 'admin',kind='other_document' if r['owner'] else 'admin_knowledge')
                for r in rows if r['owner']!=document]
    return session.execute_read(read)


def _validate_targets(tx, snapshot, owned, before=None):
    """Every node the snapshot creates is free or already this document's; every edge end outside it exists exactly once and is not
    a node this batch drops (owned by the document now, absent from the snapshot — 검토에서 뺀 원인을 증거가 가리키는 꼴, C3).
    before = the document graph being replaced (the names of dropped nodes come from it). One refusal names every such end."""
    owned = set(owned)
    mine = {(n['labels'][0], n['props']['id']) for n in snapshot['nodes']}
    props = {(n['labels'][0], n['props']['id']): n['props'] for n in (*((before or {}).get('nodes') or []), *snapshot['nodes'])}
    def there(label, ids, key='id'):
        """지금 그래프에 있는 {값: [(id, 종류들), …]} — 읽은 노드는 이 적재가 끝날 때까지 다른 쓰기가 바꾸지 못하게 잡는다(SET)."""
        found = {}
        for part in _chunks(sorted(ids)):
            for r in tx.run(f'UNWIND $ids AS value MATCH (n:{label} {{{key}:value}}) SET n.id=n.id RETURN value, n.id AS id, labels(n) AS labels', ids=part).data():
                found.setdefault(r['value'], []).append((r['id'], sorted(r['labels'])))
        return found
    # 절차 번호의 겹침을 먼저 본다 — 겹친 조치 방법의 단계(id 가 그 조치 방법 id 로 시작한다)가 먼저 걸려 「절차 단계 …」로 말하지 않게
    skills = [n['props'] for n in snapshot['nodes'] if n['labels'][0] == 'Skill']
    numbers = there('Skill', {k['sopId'] for k in skills}, 'sopId')
    by_label = {}
    for label, nid in mine:
        by_label.setdefault(label, set()).add(nid)
    existing = {label: there(label, ids) for label, ids in by_label.items()}
    for skill in skills:
        nid, number = skill['id'], skill['sopId']
        user = next((found for found, _ in numbers.get(number, [])), None)
        held = user if user and (user != nid or ('Skill', user) not in owned) else nid if nid in existing['Skill'] and ('Skill', nid) not in owned else None
        if held:
            raise Conflict(f"절차 번호 {number}{particle(number, '은')} {_holder(tx, 'Skill', held)} 조치 방법이 이미 씁니다. {NUMBER_TAKEN}")
    for node in snapshot['nodes']:
        label, nid = node['labels'][0], node['props']['id']
        if nid in existing[label] and (label, nid) not in owned:
            what = _named([label], nid, node['props'])
            # 지식 후보 · 새 항목은 검토 화면에서 뺄 수 있다. 그 밖(절 · 단계 · 출처)은 이 문서의 원문 판본에서만 생기는 id 라 겹치면 바깥에서 고친 것이다
            how = ('검토 화면에서 이 항목을 적재에서 제외하세요. 이 문서의 다른 항목은 이미 있는 그 항목을 가리킵니다' if label in KNOWLEDGE_LABELS
                   else '지식 지도를 바깥에서 고쳤는지 확인하세요')
            raise Conflict(f"{what}{particle(what, '은')} {_holder(tx, label, nid)} 같은 항목이 이미 지식에 있어 덮어쓰지 않았습니다 — {how}")
    outside, dangling = {}, {}
    for edge in snapshot['edges']:
        for side in ('from', 'to'):
            labels, nid = edge[side + '_labels'], edge[side + '_id']
            if (labels[0], nid) not in mine and (labels[0], nid) not in owned:
                outside.setdefault(':'.join(labels), set()).add(nid)
    targets = {pattern: there(pattern, ids) for pattern, ids in outside.items()}
    for edge in snapshot['edges']:
        for side, other in (('from', 'to'), ('to', 'from')):
            labels, nid = edge[side + '_labels'], edge[side + '_id']
            if (labels[0], nid) in mine:
                continue
            gone = '이 판에서 빠지는데'
            if (labels[0], nid) not in owned:
                rows = targets[':'.join(labels)].get(nid, [])
                if len(rows) == 1 and rows[0][1] == labels:
                    continue
                gone = '이 검토본에도 지금 지식 지도에도 없는데'
            pointer = _named(edge[other + '_labels'], edge[other + '_id'], props.get((edge[other + '_labels'][0], edge[other + '_id'])))
            dangling.setdefault((tuple(labels), nid, gone), []).append(pointer)
    if dangling:
        def says(labels, nid, why, pointers):
            node, who = _named(list(labels), nid, props.get((labels[0], nid))), ' · '.join(dict.fromkeys(pointers))
            return f"{node}{particle(node, '은')} {why} {who}{particle(who, '이')} 가리킵니다 — 가리키는 항목도 함께 빼거나 이 항목을 남기세요"
        raise Conflict(' / '.join(says(labels, nid, why, pointers) for (labels, nid, why), pointers in dangling.items()))


def _node_key(node):
    label = node['labels'][0]
    if label not in LABELS or len(node['labels']) != 1:
        raise Conflict(UNREADABLE)
    return label, node['props']['id']


#: 쓰는 도중에 어긋난 것 — 이 거래(transaction)는 통째로 되돌아가므로 지식 지도는 적재 전 그대로다
NEWER_VERSION = '문서를 연 뒤에 이 문서의 다른 판본이 적재됐습니다. 문서를 다시 열어 검토하세요.'
CHANGED_MEANWHILE = '적재하는 동안 지식 지도가 바뀌어 아무것도 넣지 않았습니다. 다시 적재하세요.'
UNREADABLE = '이 문서의 적재 기록을 읽을 수 없어 바꾸지 않았습니다(기록에 모르는 항목이나 관계가 있습니다).'
#: 절차 번호가 다른 문서와 겹칠 때 할 일 — 적재 전 검사(manual_preflight)와 적재가 같은 말을 한다
NUMBER_TAKEN = ('덮어쓰지 않습니다. 같은 문서를 다시 올린 것이면 그 문서의 개정으로 올리고, 다른 문서면 검토 화면의 「절차 번호」 칸에서 '
                '겹치지 않는 번호로 바꾸세요.')


def _replace(tx, current, target, history, foreign=(), screen=(), tell=lambda done, total: None):
    """Turn the document graph `current` into `target` in place → (provenance kept, history detached, history reattached).

    Caller verified `current` equals the journal, so every relationship in it is the document's own; each is removed by its
    identity and the target's are created. A node kept by the target (same label and id) is updated in place, so the execution
    history pointing at it (`history`) stays attached. A node the target drops is deleted; the history pointing at it is
    detached first (detach_history — the record keeps the id), and a node the target creates gets back the history that kept its
    id (reattach_history). No DETACH DELETE is used: an unexpected foreign reference makes the node delete fail and the whole
    transaction roll back."""
    have = {_node_key(n) for n in current['nodes']}
    keep = {_node_key(n) for n in target['nodes']}
    dropped = have - keep
    names = {_node_key(n): n['props'] for n in current['nodes']}
    for dependency in foreign:
        edge = dependency['edge']
        ends = {(':'.join(edge['from_labels']), edge['from_id']), (':'.join(edge['to_labels']), edge['to_id'])}
        if dropped & ends:
            label, nid = sorted(dropped & ends)[0]
            node, other = _named([label], nid, names.get((label, nid))), _document_name(tx, dependency['document'])
            raise Conflict(f"{node}{particle(node, '은')} 다른 문서 {other}{particle(other, '이')} 가리키고 있어 이 판에서 뺄 수 없습니다 — "
                           "그 문서를 먼저 되돌리거나, 그 문서가 가리키지 않게 개정한 뒤 다시 하세요")
    for edge in screen:
        owned_end, other = ('from', 'to') if (edge['from_labels'][0], edge['from_id']) in have else ('to', 'from')
        key = (edge[owned_end + '_labels'][0], edge[owned_end + '_id'])
        if key in dropped:
            skill = _named(edge[other + '_labels'], edge[other + '_id'], _node_props(tx, edge[other + '_labels'], edge[other + '_id']))
            raise Conflict(f"「지식 › 조치 방법」에서 만든 {skill}{particle(skill, '이')} 이 판에서 빠지는 {_named([key[0]], key[1], names.get(key))}에 이어져 있습니다 — "
                           "「지식 › 조치 방법」에서 그 조치 방법을 먼저 지우거나 다른 고장 유형으로 옮긴 뒤 다시 하세요")
    referenced_skills = [nid for label, nid in have if label == 'Skill']
    dependencies = manual_references.incoming_dependencies(tx, referenced_skills)
    for item in dependencies:
        dependency = item['verified']
        if not dependency:
            raise Conflict('이 문서의 조치 방법을 가리키는 다른 문서의 기록을 확인하지 못해 바꾸지 않았습니다. 그 문서를 먼저 되돌리거나 다시 적재하세요.')
        sid = dependency['skill']
        if ('Skill', sid) in dropped:
            node, other = _named(['Skill'], sid, names.get(('Skill', sid))), _document_name(tx, dependency['document'])
            raise Conflict(f"{node}{particle(node, '은')} 다른 문서 {other}{particle(other, '이')} 원문 참조로 가리키고 있어 이 판에서 뺄 수 없습니다 — "
                           "그 문서를 먼저 되돌린 뒤 다시 하세요")
        # Contract includes active graph edges. Comparing owned nodes/edges is
        # conservative; source-only incoming DOCUMENTS was already split off.
        before_contract = [n for n in current['nodes'] if _node_key(n) == ('Skill', sid)]
        after_contract = [n for n in target['nodes'] if _node_key(n) == ('Skill', sid)]
        before_edges = [e for e in current['edges'] if e['from_id'] == sid or e['to_id'] == sid]
        after_edges = [e for e in target['edges'] if e['from_id'] == sid or e['to_id'] == sid]
        if before_contract != after_contract or before_edges != after_edges or current != target:
            node, other = _named(['Skill'], sid, names.get(('Skill', sid))), _document_name(tx, dependency['document'])
            raise Conflict(f"{node}{particle(node, '은')} 다른 문서 {other}{particle(other, '이')} 검토한 실행 내용(절차 · 연결)을 가리키고 있어 바꿀 수 없습니다 — "
                           "그 문서를 먼저 되돌린 뒤 다시 하세요")
    if any(e['type'] not in RELATIONS for e in [*current['edges'], *target['edges']]) or \
            any(label not in TARGET_LABELS for e in target['edges'] for label in e['from_labels'] + e['to_labels']):
        raise Conflict(UNREADABLE)
    total, written = len(current['edges']) + len(target['nodes']) + len(target['edges']), 0

    def wrote(count):
        nonlocal written
        written += count
        tell(written, total)
    for (a, kind, b), edges in _by_kind(current['edges']):
        # 똑같은 관계가 둘이면 둘 다 지운다 — 같은 것끼리 세어 그 수만큼
        same = {}
        for e in edges:
            same.setdefault(canonical([e['from_id'], e['to_id'], e['props']]), dict(a=e['from_id'], b=e['to_id'], props=e['props'], n=0))['n'] += 1
        for part in _chunks(same.values()):
            row = tx.run(f'UNWIND $rows AS row MATCH (a:{a} {{id:row.a}})-[r:{kind}]->(b:{b} {{id:row.b}}) WHERE properties(r) = row.props '
                         'WITH row, collect(r) AS found UNWIND found[0..row.n] AS r DELETE r RETURN count(*) AS n', rows=part).single()
            if row['n'] != sum(r['n'] for r in part):
                raise Conflict(CHANGED_MEANWHILE)
            wrote(row['n'])
    detached, reattached = [], []
    dropped_ids = {}
    for label, nid in sorted(dropped):
        detached += detach_history(tx, label, nid)
        dropped_ids.setdefault(label, []).append(nid)
    for label, ids in dropped_ids.items():
        for part in _chunks(ids):
            tx.run(f'UNWIND $ids AS id MATCH (n:{label} {{id:id}}) DELETE n', ids=part).consume()
    fresh, kept = {}, {}
    for node in target['nodes']:
        label, nid = _node_key(node)
        (kept if (label, nid) in have else fresh).setdefault(label, []).append(node['props'])
    for label, rows in kept.items():
        for part in _chunks(rows):
            row = tx.run(f'UNWIND $rows AS props MATCH (n:{label} {{id:props.id}}) SET n=props RETURN count(n) AS n', rows=part).single()
            if row['n'] != len(part):
                raise Conflict(CHANGED_MEANWHILE)
            wrote(len(part))
    for label, rows in fresh.items():
        for part in _chunks(rows):
            tx.run(f'UNWIND $rows AS props CREATE (n:{label}) SET n=props', rows=part).consume()
            wrote(len(part))
        for props in rows:
            reattached += reattach_history(tx, label, props['id'])
    for (a, kind, b), edges in _by_kind(target['edges']):
        for part in _chunks(edges):
            row = tx.run(f'UNWIND $rows AS row MATCH (a:{a} {{id:row.a}}), (b:{b} {{id:row.b}}) CREATE (a)-[r:{kind}]->(b) SET r=row.props RETURN count(r) AS n',
                         rows=[dict(a=e['from_id'], b=e['to_id'], props=e['props']) for e in part]).single()
            if row['n'] != len(part):
                raise Conflict(CHANGED_MEANWHILE)
            wrote(len(part))
    return [item['verified'] for item in dependencies], detached, reattached


def _receipt(plan, at, replayed=False):
    k = plan.get('knowledge') or {}
    return dict(batch=plan['batch'], document_id=plan['document_id'], source_id=plan['source_id'],
                filename=plan['filename'], by=plan['by'], t=at, status='ACTIVE', replayed=replayed,
                **({'review_method': plan['review_method']} if plan.get('review_method') else {}),
                **({'review_scope': plan['review_scope']} if plan.get('review_scope') else {}),
                **({'provided_revision': plan['provided_revision']} if plan.get('provided_revision') else {}),
                sections=len(plan['sections']), procedures=len(plan['procedures']),
                steps=sum(len(p['steps']) for p in plan['procedures']),
                knowledge={kind: [i['id'] for i in k.get(kind) or []] for kind in manual_knowledge.ALL_KINDS
                           if kind in manual_knowledge.KINDS or k.get(kind)},      # 새 항목은 있을 때만(없는 문서의 영수증은 그대로)
                actions=sum(len(p.get('actions') or []) for p in plan['procedures']),
                candidate_activation=candidate_joins(plan), extraction=plan.get('extraction'),
                references=plan.get('references') or {},
                source_value_warnings=manual_knowledge.source_value_warnings(plan),
                reference_procedures=[p['id'] for p in plan['procedures'] if p.get('kind') == 'reference'],
                skills={p['id']: dict(skill=p.get('existing_skill_id') or skill_id(p['id']), failureMode=p['failureMode'], relation=p['relation'],
                                     **{k: p[k] for k in ('scope', 'executable', 'parts', 'supplier_policy') if k in p})
                        for p in plan['procedures']})


def removed_nodes(before, after):
    """Exact node removals, including replaced source-version nodes.

    Display names are taken from the prior journal, never guessed from new text.
    """
    remaining = set(owned_keys(after))
    return [dict(id=n['props']['id'], labels=n['labels'],
                 name=n['props'].get('name') or n['props'].get('title') or n['props'].get('text') or n['props']['id'])
            for n in before.get('nodes') or [] if (n['labels'][0], n['props']['id']) not in remaining]


def revision_preview(session, plan):
    # desired() renders Rule.when from resolved input variables, just as commit
    # does. A valid extracted rule has InputData IDs, not trusted variable names.
    manual_knowledge.check_graph(session, plan, skill_id)
    row = session.run('MATCH (d:ManualIngestionDocument {id:$id, tenant:$tenant}) '
                      'RETURN d.head AS head, d.snapshot AS snapshot', id=plan['document'], tenant=plan['tenant']).single()
    if (row['head'] if row else None) != plan['previous_batch']:
        raise Conflict(NEWER_VERSION)
    before = json.loads(row['snapshot']) if row else {'nodes': [], 'edges': []}
    return dict(previous_batch=plan['previous_batch'], removed=removed_nodes(before, desired(plan)))


def commit(session, plan, tell=lambda done, total: None):
    """검토한 계획을 한 거래로 쓴다(도중에 실패하면 아무것도 들어가지 않는다). tell(쓴 수, 쓸 수)은 묶음 하나를 쓸 때마다 부른다."""
    ensure_schema(session)
    fingerprint = hashlib.sha256(canonical(plan).encode()).hexdigest()
    after = desired(plan)
    at = datetime.now(timezone.utc).isoformat()

    def run(tx):
        _lock(tx)
        try:
            references = manual_references.check_plan(tx, plan)
        except ValueError as exc:
            raise Conflict(str(exc)) from exc
        if references != (plan.get('references') or {}):
            raise Conflict('검토한 뒤에 연결한 등록 절차가 바뀌었습니다. 문서를 다시 열어 검토하세요.')
        old = tx.run('MATCH (b:ManualIngestionBatch {id:$id}) RETURN properties(b) AS b', id=plan['batch']).single()
        if old:
            old = old['b']
            if old['tenant'] != plan['tenant'] or old['fingerprint'] != fingerprint or old['status'] != 'ACTIVE':
                raise Conflict('이 검토본은 이미 적재했거나 되돌린 것입니다. 문서를 다시 열어 새로 검토하세요.')
            current = tx.run('MATCH (d:ManualIngestionDocument {id:$id}) RETURN d.head AS head',
                             id=plan['document']).single()
            is_current = bool(current and current['head'] == plan['batch'])
            return dict(json.loads(old['receipt']), replayed=True, current=is_current,
                        status='ACTIVE' if is_current else 'SUPERSEDED')
        if any(p.get('scope') == 'purchase' for p in plan['procedures']):
            # Recheck external ERP/Part/Supplier/Role/Action contracts under the
            # same write lock. Never silently rebuild the reviewed snapshot.
            class ReadView:
                def execute_read(self, fn):
                    return fn(tx)
            checked, issues = manual_knowledge.graph_semantics(plan, manual_knowledge.catalog(ReadView()))
            if issues:
                raise ValueError(' / '.join(i['message'] for i in issues))
            if checked != plan:
                raise Conflict('검토한 뒤에 구매 규칙이 읽는 값의 정의가 바뀌었습니다. 문서를 다시 열어 검토하세요.')
        head = tx.run('MATCH (d:ManualIngestionDocument {id:$id}) RETURN d.head AS head, d.snapshot AS snapshot',
                      id=plan['document']).single()
        if (head['head'] if head else None) != plan['previous_batch']:
            raise Conflict(NEWER_VERSION)
        expected = json.loads(head['snapshot']) if head else {'nodes': [], 'edges': []}
        foreign = _foreign_references(tx, plan['document'], owned_keys(expected))
        before, history, screen = _snapshot(tx, plan['document'], owned_keys(expected), foreign, expected)
        _check_unchanged(expected, before, '적재한 뒤에 이 문서의 지식이 지식 지도에서 따로 바뀌어 덮어쓰지 않았습니다. 바뀐 것을 원래대로 돌린 뒤 다시 하세요')
        _validate_targets(tx, after, owned_keys(before), before)
        provenance_kept, detached, reattached = _replace(tx, before, after, history, foreign, screen, tell)
        receipt = dict(_receipt(plan, at), removed=removed_nodes(before, after), provenance_kept=provenance_kept,
                       **_history_receipt(history, detached, reattached))
        tx.run('CREATE (b:ManualIngestionBatch) SET b=$props', props=dict(id=plan['batch'], tenant=plan['tenant'],
               document=plan['document'], previous=plan['previous_batch'], fingerprint=fingerprint, status='ACTIVE',
               before=canonical(before), after=canonical(after), plan=canonical(plan), receipt=canonical(receipt), createdAt=at)).consume()
        tx.run('MERGE (d:ManualIngestionDocument {id:$id}) SET d.head=$head, d.snapshot=$snapshot, d.tenant=$tenant',
               id=plan['document'], head=plan['batch'], snapshot=canonical(after), tenant=plan['tenant']).consume()
        return receipt
    return session.execute_write(run)


def rollback(session, tenant, batch, by):
    if not isinstance(by, str) or not by.strip():
        raise ValueError('담당자 정보가 없어 되돌리지 않았습니다. 화면을 새로 고친 뒤 다시 하세요.')
    ensure_schema(session)

    def run(tx):
        _lock(tx)
        row = tx.run('MATCH (b:ManualIngestionBatch {id:$id, tenant:$tenant}) RETURN properties(b) AS b',
                     id=batch, tenant=tenant).single()
        if not row:
            raise KeyError(batch)
        record = row['b']
        if record['status'] == 'ROLLED_BACK':
            return dict(batch=batch, status='ROLLED_BACK', replayed=True)
        document = record['document']
        head = tx.run('MATCH (d:ManualIngestionDocument {id:$id}) RETURN d.head AS head', id=document).single()
        if not head or head['head'] != batch:
            raise Conflict('가장 최근에 적재한 판본부터 차례로 되돌리세요.')
        after = json.loads(record['after'])
        try:
            manual_references.check_plan(tx, json.loads(record['plan']))
        except ValueError as exc:
            raise Conflict(str(exc)) from exc
        foreign = _foreign_references(tx, document, owned_keys(after))
        current, history, screen = _snapshot(tx, document, owned_keys(after), foreign, after)
        _check_unchanged(after, current, '적재한 뒤에 이 문서의 지식이 지식 지도에서 따로 바뀌어 되돌리지 않았습니다. 바뀐 것을 원래대로 돌린 뒤 다시 하세요')
        before = json.loads(record['before'])
        if record.get('previous'):
            prior = tx.run('MATCH (b:ManualIngestionBatch {id:$id,tenant:$tenant}) RETURN b.plan AS plan',
                           id=record['previous'], tenant=tenant).single()
            if not prior:
                raise Conflict('되돌아갈 이전 판본의 기록이 없어 되돌리지 않았습니다.')
            try:
                manual_references.check_plan(tx, json.loads(prior['plan']))
            except ValueError as exc:
                raise Conflict(str(exc)) from exc
        _validate_targets(tx, before, owned_keys(current), current)
        provenance_kept, detached, reattached = _replace(tx, current, before, history, foreign, screen)
        tx.run('MATCH (d:ManualIngestionDocument {id:$id}) SET d.head=$head, d.snapshot=$snapshot',
               id=document, head=record.get('previous'), snapshot=record['before']).consume()
        tx.run('MATCH (b:ManualIngestionBatch {id:$id}) SET b.status="ROLLED_BACK", b.rolledBackBy=$by, b.rolledBackAt=$at',
               id=batch, by=by.strip(), at=datetime.now(timezone.utc).isoformat()).consume()
        return dict(batch=batch, status='ROLLED_BACK', replayed=False, restored_batch=record.get('previous'),
                    provenance_kept=provenance_kept, **_history_receipt(history, detached, reattached))
    return session.execute_write(run)


def history(session, tenant):
    rows = session.run('MATCH (b:ManualIngestionBatch {tenant:$tenant}) '
                       'OPTIONAL MATCH (d:ManualIngestionDocument {id:b.document}) '
                       'RETURN b.receipt AS receipt, b.status AS status, d.head=b.id AS current '
                       'ORDER BY b.createdAt DESC', tenant=tenant).data()
    return [dict(_plain_by(json.loads(r['receipt'])), status=('SUPERSEDED' if r['status'] == 'ACTIVE' and not r['current'] else r['status']),
                 current=r['current']) for r in rows]


#: 앞 판의 시작 스크립트가 기본 제공 판의 담당자 칸에 적던 글(「강사 검토본(<묶음 판>)」)과 지금 적는 글(scripts/class_knowledge.PROVIDED_BY).
#: 적재 기록(receipt)은 고치지 않는 기록이라, 이미 쓰던 PC의 옛 기록은 읽을 때 지금 글로 보인다 — 문서 등록 이력의 담당자 칸에 「강사」가 나왔다.
LEGACY_PROVIDED_BY, PROVIDED_BY = '강사 검토본(', '기본 제공'


def _plain_by(receipt: dict) -> dict:
    if receipt.get('review_method') and str(receipt.get('by') or '').startswith(LEGACY_PROVIDED_BY):
        return dict(receipt, by=PROVIDED_BY)
    return receipt


def head(session, tenant, document_id):
    row = session.run('MATCH (d:ManualIngestionDocument {id:$id, tenant:$tenant}) RETURN d.head AS head',
                      id=document_key(tenant, document_id), tenant=tenant).single()
    return row['head'] if row else None


def _loaded_of(receipt):
    """적재 기록(receipt) 한 건 → 화면이 「이미 적재됨」을 말하는 데 쓰는 칸."""
    receipt = _plain_by(receipt)
    return {'batch': receipt['batch'], 'at': receipt.get('t'), 'by': receipt.get('by'), 'source_id': receipt.get('source_id'),
            'filename': receipt.get('filename'), 'sections': receipt.get('sections'), 'procedures': receipt.get('procedures'),
            'steps': receipt.get('steps'), 'provided': bool(receipt.get('provided_revision')),
            'extraction': (receipt.get('extraction') or {}).get('instance') if isinstance(receipt.get('extraction'), dict) else None}


def loaded(session, tenant, document_id):
    """이 문서의 지금 적재된 판(없으면 None): 적재 기록(receipt)에서 화면이 「이미 적재됨」을 말하는 데 쓰는 칸만.
    문서를 다시 열었을 때 「아직 AI가 문서를 읽기 전」으로 보이지 않게 하는 사실이다 — source_id 는 그 판을 만든 원문(다시 연 원문과 같은지
    화면이 견준다), extraction 은 그 판이 AI 추출 결과에서 왔으면 그 처리 건, provided 는 시작할 때 넣은 기본 제공 판인가."""
    row = session.run('MATCH (d:ManualIngestionDocument {id:$id, tenant:$tenant}) WHERE d.head IS NOT NULL '
                      'MATCH (b:ManualIngestionBatch {id:d.head, tenant:$tenant}) RETURN b.receipt AS receipt',
                      id=document_key(tenant, document_id), tenant=tenant).single()
    return _loaded_of(json.loads(row['receipt'])) if row else None


def loaded_documents(session, tenant) -> set[str]:
    """지금 적재된 판이 있는 문서의 그래프 열쇠(manual_review.document_key) 모음."""
    return {row['id'] for row in session.run('MATCH (d:ManualIngestionDocument {tenant:$tenant}) WHERE d.head IS NOT NULL RETURN d.id AS id', tenant=tenant)}


def loaded_original(session, tenant, sha256, *, other_than):
    """같은 원본 파일(sha256)로 만든 판이 지금 적재돼 있는 **다른** 문서(없으면 None). 원문 id 는 `manual:<문서>:<원본 sha256>` 이다(manual_sources).
    이미 적재한 파일을 「새 문서 등록」으로 다시 올리면 새 문서가 생기는데, 그대로 검토 · 적재하면 절차 번호가 먼저 적재한 문서의 것과 겹쳐 적재가
    「다른 원천/기존 지식이 소유합니다」로 끝난다 — 올린 직후에 그 사실과 개정할 문서(document_id)를 말하게 하는 칸이다."""
    rows = session.run('MATCH (d:ManualIngestionDocument {tenant:$tenant}) WHERE d.head IS NOT NULL '
                       'MATCH (b:ManualIngestionBatch {id:d.head, tenant:$tenant}) RETURN b.receipt AS receipt ORDER BY b.createdAt DESC',
                       tenant=tenant).data()
    for row in rows:
        receipt = json.loads(row['receipt'])
        if str(receipt.get('source_id') or '').endswith(':' + sha256) and receipt.get('document_id') != other_than:
            return dict(_loaded_of(receipt), document_id=receipt.get('document_id'))
    return None
