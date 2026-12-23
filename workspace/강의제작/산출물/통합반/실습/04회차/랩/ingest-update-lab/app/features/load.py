"""판정을 거친 SOP 줄을 그래프에 넣는 쿼리를 짓는 기능 — python run.py load가 build_statements(rows, links, reviews)를 부른다.

넣을 모양: 고장 유형(FailureMode) -완화된다 · 근본 해결된다 · 예방된다(MITIGATED_BY · REMEDIED_BY · PREVENTED_BY)-> 조치 방법(Skill),
조치 방법 -HAS_STEP-> 순서를 단 작업 단계(Step), 조치 방법 -HAS_ 뒤에 그 이름-> 작업 전제 조건(Precondition) · 안전 조건(SafetyCondition) · 금지 사항(Prohibition) ·
완료 확인 기준(CompletionCriterion) — 보전팀 질문이 묻는 항목이라 저마다 노드로 세운다. 담당 역할 · 준비사항의 글 · 없애는 원인은 그 밖의 항목(OtherItem),
조치 방법 -WORKS_ON-> 구성 요소(개체 연결이 이은 구성 요소 모두 — 설비가 구성 요소를 가진다는 2회차의 HAS_COMPONENT와 뜻이 달라 다른 이름), 조치 방법 -NEEDS_PART-> 부품.
판정에서 이름을 고친 줄은 개체 연결 결과(고치기 전 이름의 노드)가 아니라 판정 표의 그 이름으로 잇는다. 준비사항은 그 이름(뒤에 붙은 수량은 뗀다)의 부품이 그래프에 있으면 그 노드에, 없으면 새로 세운다.
구성 요소는 설비마다 같은 이름이 있으니 개체 연결과 같은 기준(link.py의 norm · scope)으로 그 문서를 쓰는 모델의 설비에서 다시 찾는다(RELINK).
작업 단계 · 항목 노드와 고장 유형을 이은 관계에는 항목 이름(item) · 근거 문장 · 문서 · 판 · 절과 판정 기록(판정 · 까닭 · 판정한 사람 · 때)을 붙인다.
검토하며 근거 문장을 고친 줄은 고친 문장이 실제로 있는 절을 원문에서 찾아 적는다(미리 준 section_of — 같은 문장이 여러 절에 있으면 그 줄을 뽑은 절, 앞서 근거를 찾은 절부터 본다)
— 처음 뽑은 절을 그대로 두면, 그 문장이 있는 절이 바뀔 때 이 지식을 놓친다.
같은 것 기준: 고장 유형은 이름, 조치 방법은 SOP 번호, 작업 단계는 SOP 번호 + 몇 번째 단계 — MERGE라 고쳐서 다시 넣어도 늘지 않는다.
뺄 것: 판정 표에서 제외 · 보류인 줄과 「매뉴얼에 없음」이거나 내용이 빈 줄(넣을 내용이 없다 — 왜 없는지는 뽑은 줄과 판정 표에 남는다). 수정인 줄은 고친 내용으로 넣는다.
"""
import re

from app.features.link import norm, scope
from app.utils.actions import section_of

KIND = {'완화': 'MITIGATED_BY', '근본': 'REMEDIED_BY', '예방': 'PREVENTED_BY'}
ITEMS = {'작업_전제_조건': ('Precondition', 'HAS_PRECONDITION'), '안전_조건': ('SafetyCondition', 'HAS_SAFETY_CONDITION'),
         '금지_사항': ('Prohibition', 'HAS_PROHIBITION'), '완료_확인_기준': ('CompletionCriterion', 'HAS_COMPLETION_CRITERION')}
OTHER = ('OtherItem', 'HAS_OTHER_ITEM')
SKIP = ('제외', '보류')
NONE = '매뉴얼에 없음'
COUNT = re.compile(r'\s*\d.*$')      # 이름 뒤에 붙은 수량 · 규격(숫자부터 끝까지) — 개체 연결과 같은 기준
# 이름을 고친 구성 요소를 다시 찾아 잇는다. 띄어쓰기 · 괄호만 다른 이름은 같은 이름이고, 같은 이름이 없으면 한쪽이 다른 쪽 안에 든 이름을 본다. 설비마다 있는 같은 구성 요소에는 모두 잇는다.
# 서로 다른 구성 요소가 여럿 걸리면 잇지 않고(넣은 뒤 화면이 이어지지 않은 줄로 알린다), 하나도 없으면 새로 세운다 — link.py의 candidates · link_rows가 하는 것과 같다.
RELINK = '''MATCH (p:Skill {id: $sop})
OPTIONAL MATCH (c:Component) WHERE $model = '' OR EXISTS { (c)<-[:HAS_COMPONENT]-(:Asset)-[:HAS_MODEL]->(:Model {id: $model}) }
WITH p, collect({node: c, name: reduce(t = toLower(c.name), x IN [' ', '·', '(', ')'] | replace(t, x, ''))}) AS every
WITH p, [x IN every WHERE x.name = $key] AS same, [x IN every WHERE x.name CONTAINS $key OR $key CONTAINS x.name] AS near
WITH p, CASE WHEN size(same) > 0 THEN same ELSE near END AS found
WITH p, [x IN found | x.node] AS nodes, size(reduce(names = [], x IN found | CASE WHEN x.name IN names THEN names ELSE names + [x.name] END)) AS kinds
FOREACH (c IN CASE WHEN kinds = 1 THEN nodes ELSE [] END | MERGE (p)-[:WORKS_ON]->(c))
FOREACH (_ IN CASE WHEN kinds = 0 THEN [1] ELSE [] END | MERGE (n:Component {id: 'new:' + $name}) SET n.name = $name, n.fromManual = true MERGE (p)-[:WORKS_ON]->(n))'''


def build_statements(rows, links, reviews):
    verdict = {r['줄']: r for r in reviews}
    keep = []
    for row in rows:
        v = verdict.get(row['줄'], {})
        if v.get('판정') in SKIP:
            continue
        if v.get('판정') == '수정' and v.get('고친_내용'):
            quote = v.get('근거_문장') or row['근거_문장']
            home = row.get('근거_절', '') if quote == row['근거_문장'] else section_of(quote, row.get('문서_번호', ''), row.get('판', ''), row.get('절', ''), row.get('근거_절', ''))
            row = dict(row, 내용=v['고친_내용'], 근거_문장=quote, 근거_절=home)
        keep.append((row, v))
    sops = {}
    for row, v in keep:
        sops.setdefault(row['SOP'], []).append((row, v))
    out = []
    for sop, items in sops.items():
        first = lambda item: next((r['내용'] for r, _ in items if r['항목'] == item), '')
        out.append(('MERGE (p:Skill {id: $sop}) SET p.sopId = $sop, p.name = $name, p.actionType = $type, p.doc = $doc, p.rev = $rev',
                    {'sop': sop, 'name': first('이름'), 'type': first('조치_종류'), 'doc': items[0][0].get('문서_번호', ''), 'rev': items[0][0].get('판', '')}))
        kind = KIND.get(first('완화_근본'))
        for row, v in items:
            if not row['내용'].strip() or row['내용'].startswith(NONE):
                continue
            prov = {'item': row['항목'], 'evidence': row['근거_문장'], 'section': row.get('근거_절') or row.get('절', ''), 'doc': row.get('문서_번호', ''), 'rev': row.get('판', ''),
                    'verdict': v.get('판정', ''), 'reason': v.get('까닭', ''), 'reviewer': v.get('판정한_사람', ''), 'reviewedAt': v.get('판정한_때', ''), 'line': row['줄']}
            if row['항목'] == '적용_대상':
                if kind:
                    out.append((f'MERGE (f:FailureMode {{id: $name}}) SET f.name = $name WITH f MATCH (p:Skill {{id: $sop}}) MERGE (f)-[r:{kind}]->(p) SET r.text = $name, r += $prov',
                                {'name': row['내용'], 'sop': sop, 'prov': prov}))
            elif row['항목'] == '수행_단계':
                out.append(('MATCH (p:Skill {id: $sop}) MERGE (k:Step {id: $id}) SET k.order = toInteger($order), k.text = $text, k += $prov MERGE (p)-[:HAS_STEP]->(k)',
                            {'sop': sop, 'id': f'{sop}:{row["순서"]}', 'order': row['순서'] or '0', 'text': row['내용'], 'prov': prov}))
            elif row['항목'] not in ('이름', '구성_요소', '조치_종류', '완화_근본'):
                label, relation = ITEMS.get(row['항목'], OTHER)
                out.append((f'MATCH (p:Skill {{id: $sop}}) MERGE (k:{label} {{id: $id}}) SET k.text = $text, k += $prov MERGE (p)-[:{relation}]->(k)',
                            {'sop': sop, 'id': row['줄'], 'text': row['내용'], 'prov': prov}))
    skipped = {r['줄'] for r in reviews if r.get('판정') in SKIP}
    # 판정에서 이름을 정한 준비사항 줄 — {줄: (SOP, 부품 이름)}. 개체 연결이 못 정했거나 다르게 이었어도 사람이 정한 이름이 앞선다
    named = {r['줄']: (r['SOP'], COUNT.sub('', r['내용']).strip()) for r, v in keep
             if r['항목'] == '준비사항' and v.get('판정') == '수정' and v.get('고친_내용') and not r['내용'].startswith(NONE)}
    # 판정에서 이름을 고친 구성 요소 줄 — {줄: 그 줄(내용은 고친 이름)}
    moved = {r['줄']: r for r, v in keep if r['항목'] == '구성_요소' and v.get('판정') == '수정' and v.get('고친_내용') and not r['내용'].startswith(NONE)}
    for l in links:
        if not l['노드'] or l['줄'] in skipped or l['줄'] in named or l['줄'] in moved:
            continue
        if l['노드'].startswith('new:'):
            out.append((f'MERGE (n:{l["레이블"]} {{id: $id}}) SET n.name = $name, n.fromManual = true', {'id': l['노드'], 'name': l['이름']}))
        if l['항목'] == '구성_요소':
            out.append(('MATCH (p:Skill {id: $sop}), (c:Component {id: $node}) MERGE (p)-[:WORKS_ON]->(c)', {'sop': l['SOP'], 'node': l['노드']}))
        elif l['항목'] == '준비사항':
            out.append(('MATCH (p:Skill {id: $sop}), (n:Part {id: $node}) MERGE (p)-[:NEEDS_PART]->(n)', {'sop': l['SOP'], 'node': l['노드']}))
    for sop, name in named.values():
        out.append(('MATCH (p:Skill {id: $sop}) MERGE (n:Part {name: $name}) ON CREATE SET n.id = $id, n.fromManual = true MERGE (p)-[:NEEDS_PART]->(n)',
                    {'sop': sop, 'name': name, 'id': 'new:' + name}))
    models = scope() if moved else {}
    for r in moved.values():
        out.append((RELINK, {'sop': r['SOP'], 'name': r['내용'].strip(), 'key': norm(r['내용']), 'model': models.get(r.get('문서_번호'), '')}))
    return out
