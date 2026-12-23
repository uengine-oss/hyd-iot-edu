"""Explicit source-backed purchasing domain; legacy Skills remain fault actions.

Supplier classification is graph data, not a display string: `oem` (a Supplier property, carried on each partSuppliers row of
the skill — it/neo4j/templates/t3_skills.cypher) says whether a supplier delivers the maker's genuine part. Renaming a
supplier changes nothing; a partSuppliers row without a true/false oem is an error, never read as "not genuine".
"""
import re
import math
from copy import deepcopy

PURCHASE = 'purchase'
PART_ID = re.compile(r'^part:[a-z0-9]+(?:-[a-z0-9.]+)*$')
PURCHASE_ACTION = 'action:purchase-request'
PURCHASE_SYSTEM = 'sys:erp'
SUPPLIER_POLICIES = ('oem', 'lowest_approved', 'fastest_quote')
PURCHASE_PATTERN = 'SPARE_BELOW_MIN'     # the business alert that starts a purchase decision (business_monitor · scenario C)


def purchase_rule_problem(tests) -> str | None:
    """A purchase candidate rule must fire on the purchase alert (pattern == PURCHASE_PATTERN) — the only alert the
    purchase decision runs on. One check for the graph validator and the manual loader (procsvc.manual_knowledge)."""
    if any(t.get('variable') == 'pattern' and t.get('operator') == '==' and t.get('value') == PURCHASE_PATTERN for t in tests or []):
        return None
    return f'구매 후보 규칙에는 예비품 재고 기준 이탈 경보 조건(pattern == {PURCHASE_PATTERN})이 있어야 합니다 — 구매 판단은 이 경보에서만 돕니다'


class SupplierUnresolved(ValueError):
    """The policy and the quotes are valid, but this policy names no single real supplier for the requested Part (no
    matching quote, a tie, or a supplier without SUPPLIED_BY to the Part). Only that card is impossible; the other policy
    cards are still evaluated (2026-10-23 audit: the cooler core quotes include sup:c, which the graph does not supply,
    and SOP-PUR-13's fastest quote erased SOP-PUR-11 · 12 too). Never replaced by another supplier."""


def resolve_supplier(skill, facts):
    """Bind a source policy to real quotes; never change the stored SOP or quotes."""
    policy = skill.get('supplier_policy')
    if policy is None:
        return deepcopy(skill)
    if policy not in SUPPLIER_POLICIES or skill.get('scope') != PURCHASE or skill.get('executable') is not True:
        raise ValueError('구매 절차에 공급사를 고르는 방법이 올바르게 적혀 있지 않습니다')
    actions = skill.get('actions') or []
    if len(actions) != 1 or actions[0].get('code') != 'PR_CREATE' or actions[0].get('value') is not None:
        raise ValueError('견적으로 공급사를 고르는 구매 절차에는 공급사를 비워 둔 발주 동작이 하나 있어야 합니다')
    quotes = facts.get('spare_quotes')
    if not isinstance(quotes, dict) or not quotes:
        raise ValueError('공급사를 고르려면 이 부품의 견적이 있어야 합니다')
    part = facts.get('purchase_part')
    links = {r.get('supplier'): r for r in skill.get('partSuppliers') or [] if r.get('part') == part}
    if any(type(r.get('oem')) is not bool for r in links.values()):
        raise ValueError('부품 공급 관계에 순정 공급사 여부(oem)가 없습니다 — 지식 그래프의 Supplier.oem을 확인하세요')
    eligible = []
    for supplier, quote in quotes.items():
        if not isinstance(quote, dict) or type(quote.get('avl')) is not bool or any(
                type(quote.get(k)) not in (int, float) or not math.isfinite(quote[k])
                for k in ('price', 'lead_d', 'fail_rate')):
            raise ValueError('부품 견적의 단가 · 리드타임 · 불량률이나 승인 공급사 목록(AVL) 등록 여부를 확인할 수 없습니다')
        if quote['price'] < 0 or quote['lead_d'] < 0 or not 0 <= quote['fail_rate'] <= 1:
            raise ValueError('부품 견적에 있을 수 없는 값이 있습니다(단가 · 리드타임은 0 이상, 불량률은 0~1)')
        genuine = (links.get(supplier) or {}).get('oem') is True
        if policy == 'oem' and not genuine:
            continue
        if policy == 'lowest_approved' and (not quote['avl'] or genuine):
            continue
        eligible.append((supplier, quote))
    if not eligible:
        raise SupplierUnresolved('문서의 공급사 고르는 기준에 맞는 견적이 없습니다')
    if policy == 'oem':
        if len(eligible) != 1:
            raise SupplierUnresolved('순정 공급사의 견적이 하나로 정해지지 않습니다')
        chosen = eligible[0]
    else:
        metric = 'price' if policy == 'lowest_approved' else 'lead_d'
        minimum = min(q[metric] for _, q in eligible)
        winners = [(s, q) for s, q in eligible if q[metric] == minimum]
        if len(winners) != 1:
            raise SupplierUnresolved('조건이 같은 공급사가 둘 이상인데 어느 쪽을 고를지 문서에 없어 정하지 않았습니다')
        chosen = winners[0]
    supplier, quote = chosen
    if supplier not in links:
        raise SupplierUnresolved(f'견적으로 고른 공급사({supplier})가 지식 지도에서 이 부품의 공급사(SUPPLIED_BY)로 이어져 있지 않습니다')
    result = deepcopy(skill)
    result['actions'][0]['value'] = supplier
    result['resolvedSupplier'] = dict(id=supplier, policy=policy, part=part,
                                      partNo=facts.get('spare_part_no'), quote=deepcopy(quote),
                                      quoteSource='/scm/quotes', quoteSet=deepcopy(quotes),
                                      genuine=links[supplier]['oem'])
    return result


def purchase_shape(body, *, source_backed):
    """Validate explicit fields, without inventing missing supplier/role/parts."""
    if not source_backed:
        raise ValueError('구매 절차는 문서를 적재해 검토하는 길로만 만들 수 있습니다(「지식 › 문서 등록」)')
    if body.get('scope') != PURCHASE:
        raise ValueError('고장 유형이 없는 구매 절차에는 scope=purchase가 있어야 합니다')
    if body.get('failureMode') is not None or body.get('relation') is not None or body.get('addresses'):
        raise ValueError('구매 절차에는 고장 유형 · 고장 조치 관계 · 대상 원인을 붙이지 않습니다')
    if body.get('kind') not in (None, 'work_order'):
        raise ValueError('구매 절차의 종류(kind)는 work_order입니다. 설비 제어가 아닙니다')
    parts = body.get('parts')
    if not isinstance(parts, list) or not 1 <= len(parts) <= 20 or any(not isinstance(p, str) or not PART_ID.fullmatch(p) for p in parts):
        raise ValueError('구매 절차에는 문서에 나온 부품이 1~20개 있어야 합니다')
    if len(set(parts)) != len(parts):
        raise ValueError('구매 절차의 부품이 겹칩니다')
    executable = body.get('executable')
    if type(executable) is not bool:
        raise ValueError('구매 절차를 실행 후보로 쓸지(executable)를 참/거짓으로 적으세요')
    actions = body.get('actions') or []
    policy = body.get('supplier_policy')
    if policy is not None and policy not in SUPPLIER_POLICIES:
        raise ValueError('공급사를 고르는 방법은 oem · lowest_approved · fastest_quote 가운데 하나입니다')
    if not isinstance(actions, list):
        raise ValueError('구매 절차의 동작(actions)은 목록이어야 합니다')
    if not executable:
        if actions or policy is not None:
            raise ValueError('참고로만 두는 절차에는 실행할 동작을 붙이지 않습니다')
    else:
        if len(actions) != 1 or not isinstance(actions[0], dict) or actions[0].get('action') != PURCHASE_ACTION:
            raise ValueError('실행할 구매 절차에는 구매 요청(PR_CREATE) 동작이 하나만 있어야 합니다')
        # 승인 역할은 원문이 정한다(구매 담당 · 구매 팀장 · 학생이 만든 구매 역할). 역할이 지식에 있는지는 적재 전 검사가 본다
        # (manual_knowledge PURCHASE_ROLE_NOT_FOUND) — 여기서 한 역할로 고정하면 다른 승인 체계의 구매 문서가 적재되지 않는다
        if not isinstance(body.get('approver'), str) or not body['approver'].startswith('role:'):
            raise ValueError('실행할 구매 절차에는 문서에 적힌 승인 역할(role:… — 발주를 승인하는 역할)이 있어야 합니다')
        value = actions[0].get('value')
        if policy is not None and value is not None:
            raise ValueError('공급사를 견적으로 고르는 방법과 정해 둔 공급사를 함께 적을 수 없습니다')
        if policy is None and (not isinstance(value, str) or not value.startswith('sup:')):
            raise ValueError('실행할 구매 절차의 공급사는 등록된 공급사 id(sup:…)여야 합니다')
    result = dict(scope=PURCHASE, executable=executable, parts=list(parts), kind='work_order',
                  failureMode=None, relation=None)
    if policy is not None:
        result['supplier_policy'] = policy
    return result


def purchase_graph_issues(nodes, relationships):
    """Schema/seed validator's cross-node purchase contract; never writes data."""
    by_id = {n['props'].get('id'): n for n in nodes}
    issues = []
    for n in nodes:
        props = n['props']
        if 'Skill' not in n['labels']:
            continue
        sid = props.get('id')
        outgoing = [r for r in relationships if r['a'] == sid]
        incoming = [r for r in relationships if r['b'] == sid]
        if props.get('scope') != PURCHASE:
            if ('executable' in props and not (props.get('kind') == 'reference' and props.get('executable') is False)) or 'supplier_policy' in props or 'purchase_comparison_policy' in props or any(r['type'] == 'INVOLVES_PART' for r in outgoing):
                issues.append(f'{sid}: 실행 여부(executable)와 다루는 부품은 구매 절차(scope=purchase)에만 둡니다')
            continue
        if props.get('purchase_comparison_policy') is not None:
            try:
                from .purchase_comparison import policy
                contract=policy(props['purchase_comparison_policy'])
                if contract['anchor']['source_id'] != props.get('source_id') or props.get('executable') is not True:
                    raise ValueError('구매 총비용 규정은 같은 문서 판본의 실행할 구매 절차에만 둡니다')
            except ValueError as exc:
                issues.append(f'{sid}: {exc}')
        parts = [r['b'] for r in outgoing if r['type'] == 'INVOLVES_PART']
        roles = [r['b'] for r in outgoing if r['type'] == 'APPROVED_BY']
        actions = [dict(action=r['b'], value=r['props'].get('value')) for r in outgoing if r['type'] == 'CONSISTS_OF']
        fms = [r for r in incoming if r['type'] in ('MITIGATED_BY', 'REMEDIED_BY', 'PREVENTED_BY')]
        addresses = [r['b'] for r in outgoing if r['type'] == 'ADDRESSES']
        try:
            purchase_shape(dict(props, parts=parts, actions=actions, approver=roles[0] if len(roles) == 1 else None,
                                failureMode=fms[0]['a'] if fms else None, addresses=addresses), source_backed=True)
        except ValueError as exc:
            issues.append(f'{sid}: {exc}')
        systems = [r['a'] for r in incoming if r['type'] == 'HAS_SKILL' and 'System' in r['la']]
        if systems != [PURCHASE_SYSTEM]:
            issues.append(f'{sid}: 구매 절차를 수행하는 시스템은 ERP(sys:erp) 하나여야 합니다')
        if len(roles) > 1:
            issues.append(f'{sid}: 구매 절차의 승인 역할이 둘 이상입니다')
        source = props.get('source_id')
        steps = [r['b'] for r in outgoing if r['type'] == 'HAS_STEP']
        if not source or not props.get('citation') or not steps:
            issues.append(f'{sid}: 구매 절차에는 문서 판본 · 인용 · 단계가 있어야 합니다')
        for step_id in steps:
            step = by_id.get(step_id, {}).get('props', {})
            sections = [r['b'] for r in relationships if r['a'] == step_id and r['type'] == 'REFERS_TO']
            if step.get('source_id') != source or not step.get('citation') or not sections:
                issues.append(f'{sid}: 단계 {step_id}에 인용한 문서 문장이 없습니다')
            for section_id in sections:
                section = by_id.get(section_id, {}).get('props', {})
                sources = [r['b'] for r in relationships if r['a'] == section_id and r['type'] == 'PART_OF']
                if section.get('source_id') != source or not any(by_id.get(k, {}).get('props', {}).get('source_id') == source for k in sources):
                    issues.append(f'{sid}: 인용한 절 {section_id}의 문서 판본이 이 절차의 문서 판본과 다릅니다')
        for action in actions:
            target = by_id.get(action['action'], {}).get('props', {})
            if target.get('code') != 'PR_CREATE' or target.get('kind') != 'transaction':
                issues.append(f'{sid}: 구매 절차의 동작은 구매 요청(PR_CREATE) 업무 거래여야 합니다')
            for part in parts:
                if props.get('supplier_policy') is not None:
                    if not any(r['a'] == part and r['type'] == 'SUPPLIED_BY' for r in relationships):
                        issues.append(f'{sid}: {part}의 공급사 관계가 지식 지도에 없습니다')
                    continue
                if not any(r['a'] == part and r['type'] == 'SUPPLIED_BY' and r['b'] == action['value'] for r in relationships):
                    issues.append(f'{sid}: {part}와 {action["value"]}의 SUPPLIED_BY 공급 관계가 없습니다')
    # The candidate table cannot make reference procedures executable or mix
    # purchasing with physical/maintenance outputs through a generic FM rule.
    candidate_rules = {r['b'] for r in relationships if r['type'] == 'HAS_RULE' and r['a'] == 'dt:action-candidates'}
    for rid in candidate_rules:
        outputs = [by_id.get(r['b'], {}).get('props', {}) for r in relationships if r['a'] == rid and r['type'] == 'OUTPUTS']
        purchase = [p for p in outputs if p.get('scope') == PURCHASE]
        if not purchase:
            continue
        if any(p.get('executable') is not True for p in purchase):
            issues.append(f'{rid}: 참고로만 두는 구매 절차는 후보 규칙이 내놓을 수 없습니다')
        if any(p.get('scope') != PURCHASE for p in outputs):
            issues.append(f'{rid}: 한 규칙이 구매 절차와 고장 조치를 함께 내놓을 수 없습니다')
        tests = [dict(variable=by_id.get(r['b'], {}).get('props', {}).get('variable'), operator=r['props'].get('operator'),
                      value=r['props'].get('value')) for r in relationships if r['a'] == rid and r['type'] == 'TESTS']
        problem = purchase_rule_problem(tests)
        if problem:
            issues.append(f'{rid}: {problem}')
    return issues
