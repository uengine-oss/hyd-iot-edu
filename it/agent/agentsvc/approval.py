"""Read current graph/source facts before authorizing an existing human choice.

No decision submission or execution occurs here. An unknown applicable rule is
not proof of compliance; material changes require a new human-reviewed decision.
"""
from hydcommon.words import particle
from datetime import datetime, timezone
from copy import deepcopy
import hashlib
import json
from hydcommon import topics
from hydcommon.forecast import number
from hydcommon.maintenance_policy import PM_PATTERN
from hydcommon.skill_scope import PURCHASE_PATTERN

from . import cards, decide, forecasting, guardrail


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


#: 승인 보류 사유에 보이는 카드 칸 이름(학생 말 — 검진 G1-10: 「카드의 rankingEvidence 내용이 변경됐습니다」)
CARD_FIELDS = {'sopId': '절차 번호', 'kind': '조치 종류', 'actions': '조치', 'approver': '승인 역할', 'steps': '절차 단계',
               'warnings': '경고', 'penalties': '감점', 'forecast': '예측', 'policy_sha256': '적용 규칙', 'reviewed_choice': '검토한 조치값',
               'rankingEvidence': '순위 근거', 'supplier_policy': '공급사 정책', 'resolvedSupplier': '정한 공급사',
               'maintenancePlan': '정비 계획', 'economicComparison': '총비용 비교'}


#: 운전 모드의 화면 이름(포털 「현장 패널」의 고르는 칸 · plant-sim plc.TEXT 와 같은 말)
MODES = {'REMOTE_AUTO': '원격 자동', 'REMOTE_MANUAL': '원격 수동', 'LOCAL': '현장 제어'}
#: 보호 정지의 까닭(plant-sim plc.TEXT 와 같은 말) — 예측이 걸린다고 한 보호 정지는 코드로 온다
INTERLOCKS = {'OVERTEMP': '유온 높음', 'LOW_PRESSURE': '토출 압력 낮음', 'HIGH_VIBRATION': '팬 진동 높음'}
#: 설비 설정 → 그 설정이 움직이는 상태 변수(지식의 구동부 → 상태 변수, it/neo4j/v2/instances.cypher). 지금 값은 예측 입력(forecast.predict inputs)의 같은 이름이다
PARAM_VARIABLE = {'fan_pct': 'sv:fan-speed', 'load_pct': 'sv:load'}


def redirected(tradeoffs, skill, now):
    """값을 바꾼 안의 성과 지표 영향. 지식의 영향은 문서의 값(팬 100 % — 올린다)이 움직이는 방향이라, 지금 값보다 낮추는 값으로 바꾸면 방향이 거꾸로다
    — 팬을 60 %에서 30 %로 낮추는 안에 「좋아지는 것: 인터록 여유」가 남고 점수도 그만큼 더해졌다. 지금 값과 같은 설정은 아무 지표도 움직이지 않는다.
    now: 지금 설비 설정(예측 입력). 지금 값을 모르거나 어느 상태 변수인지 모르는 설정의 영향은 지식 그대로 둔다."""
    way = {}
    for a in skill.get('actions') or []:
        variable, current = PARAM_VARIABLE.get(a.get('param')), (now or {}).get(a.get('param'))
        if variable and isinstance(current, (int, float)) and isinstance(a.get('value'), (int, float)):
            way[variable] = (a['value'] > current) - (a['value'] < current)
    out = []
    for row in tradeoffs:
        edges = row.get('edges') or []
        sign = way.get(edges[0].get('target')) if edges and row.get('skill') == skill['skillId'] else None
        if sign == 0:
            continue
        if sign is not None and sign != edges[0].get('sign'):
            row = deepcopy(row)
            row['edges'][0].update(sign=sign, note=None)
            row['dir'] = -row['dir']
        out.append(row)
    return out


def exclusion_reasons(option, rules, facts, asset):
    """지금 제외되는 안의 까닭을 학생이 읽는 문장으로. 규칙의 글(「… REMOTE_AUTO가 아니면 원격 조치를 쓰지 않는다」)만으로는 무엇을 풀면 되는지 알 수 없는
    운전 모드는 화면의 이름과 푸는 자리를 말한다."""
    tests = {r['rule']: r.get('tests') or [] for r in rules}
    out = []
    for v in option.get('violations') or []:
        mode = facts.get('plc_mode')
        if mode in MODES and mode != 'REMOTE_AUTO' and any(t.get('variable') == 'plc_mode' for t in tests.get(v.get('rule'), [])):
            where = '포털 「결함 시뮬레이션」 화면의 현장 패널에서' if asset in topics.ASSETS else '설비에서 운전 모드를'
            out.append(f"{asset}의 운전 모드가 지금 「{MODES[mode]}」{particle(MODES[mode], '이라')} 원격 명령을 받지 않습니다. {where} 「{MODES['REMOTE_AUTO']}」으로 바꾼 뒤 승인하세요")
        else:
            text = str(v.get('annotation') or v.get('rule')).strip().rstrip('.')
            for code, name in INTERLOCKS.items():
                text = text.replace(code, name)
            out.append(f'이 조치는 규칙에 걸려 제외됩니다 — {text}')
    return list(dict.fromkeys(out)) or ['지금 규칙으로는 고른 조치를 실행할 수 없습니다']


def unresolved(rule, facts):
    values = [(test.get('variable'), cards.test_ok(test, facts)) for test in rule.get('tests') or []]
    if any(result is False for _, result in values):
        return []
    return [key for key, result in values if result is None]


def _parameterized(skill, parameters):
    # 바꿀 수 있는 값은 이 SOP 의 명령 조치가 범위(min · max)와 함께 밝힌 것뿐이다 — 설정 이름을 여기 적어 두지 않는다(수업 냉각 SOP 의 팬 · 부하만
    # 받던 목록을 2026-11-14 에 지웠다: 다른 설정을 가진 절차도 같은 검사로 받는다)
    if not isinstance(parameters, dict):
        raise ValueError('조치 변경은 {설정 이름: 값} 꼴이어야 합니다')
    effective = deepcopy(skill)
    normalized, names, moved = {}, {}, {}
    for key, value in parameters.items():
        actions = [a for a in effective.get('actions', []) if a.get('kind')=='command' and a.get('param')==key]
        if len(actions) != 1 or any(actions[0].get(k) is None for k in ('min','max')):
            raise ValueError(f'{key}: 이 SOP에 변경 가능한 조치와 명시 범위가 없습니다')
        a = actions[0]
        normalized[key], names[key] = number(value, key, a['min'], a['max']), a.get('name') or key
        if normalized[key] != a.get('value'):
            moved[key] = normalized[key]
        a['value'] = normalized[key]
    if moved:                                     # 값을 그대로 두고 예측만 다시 본 안은 바꾼 안이 아니다 — 이름도 설명도 그대로다
        # 바꾼 값은 그 조치의 이름(지식의 원자 조치 이름 — 「팬 속도 설정」)으로 부른다 — 수업 냉각 SOP 의 설정 이름 사전을 두지 않는다(탐사 N11)
        # 이름은 승인 기록 · 결과에 그대로 들어가 문장 속에서 읽힌다: 「팬 최대 운전(팬 속도 설정 70 %로 바꿈)」. 바꾼 값을 앞에 세우면(「70 %로 바꾼 팬 최대 운전」) 최대 운전이라는 말과 부딪힌다
        changed = ', '.join(f'{names[k]} {v:g}' + (' %' if k.endswith('_pct') else '') for k,v in sorted(moved.items()))
        effective['name'] = f"{skill['name']}({changed}로 바꿈)"
        effective['description'] = '원문 절차의 기본값을 바꿔 검토하는 안입니다. 설비에 실제로 보낼 값은 이 안의 세부 동작에서 확인하세요.'      # 화면 말: Action = 「세부 동작」(UIUX_PLAN 4절 · enterprise.js)
    return effective, normalized


def current_options(kg, tsdb, decision, option_id, parameters=None):
    """Common current-source evaluation for preview and final authorization."""
    origin, prior = decision.get('origin') or {}, decision.get('facts') or {}
    pattern = origin.get('pattern') or (decision.get('scenario') or {}).get('pattern') or prior.get('pattern')
    cause = origin.get('cause') or prior.get('cause')
    failure = origin.get('failureMode') or prior.get('failure_mode')
    purchase = origin.get('cause_route') == 'purchase-part'
    required = (decision.get('asset'), pattern) if purchase else (decision.get('asset'), pattern, cause, failure)
    if not all(isinstance(v, str) and v for v in required):
        raise ValueError('설비·경보·원인·고장 유형의 판단 근거가 없습니다. 다시 판단해야 합니다')
    part = None
    if purchase:
        declared = origin.get('part')
        if pattern != PURCHASE_PATTERN or not isinstance(declared, dict) or not isinstance(declared.get('partNo'), str):
            raise ValueError('이 구매 판단에 어느 부품을 사는지가 올바르게 적혀 있지 않습니다. 다시 판단해야 합니다')
        part = kg.purchase_part(declared['partNo'])
        if part.get('id') != declared.get('id') or cause is not None or failure is not None:
            raise ValueError('구매할 부품이 지금 지식의 부품과 다르거나 고장 원인이 함께 적혀 있습니다. 다시 판단해야 합니다')
    known = dict(pattern=pattern, cause=cause, failure_mode=failure)
    for key in ('failure_mode_name', 'failure_component'):    # 다시 보기도 처음 판단처럼 고장 유형 · 구성 요소를 이름으로(「fm:…」 id 가 아니라)
        if prior.get(key):
            known[key] = prior[key]
    if part is not None:
        known.update(purchase_part=part['id'],purchase_part_no=part['partNo'],purchase_part_name=part.get('name'))
    # 처음 판단과 같은 지식 묶음 · 같은 변수 · 같은 원천(decide.judgment_context) — 원천을 못 읽으면 그 까닭으로 승인 검사가 멈춘다
    ctx = decide.judgment_context(kg, known)
    rules, inputs, skills, tradeoffs = ctx['dmn'], ctx['inputs'], dict(ctx['skills']), ctx['tradeoffs']
    reference = deepcopy(skills.get(option_id))
    reviewed = None
    if parameters is not None:
        if reference is None:
            raise ValueError('고른 조치 방법이 지금 지식에 없습니다. 다시 판단하세요')
        skills[option_id], normalized = _parameterized(reference, parameters)
        reviewed = {'parameters': normalized, 'base_policy_sha256':cards.policy_digest(rules, reference),
                    'reference_name': reference.get('name'), 'reference_actions':reference.get('actions') or []}
    facts, provenance = decide.gather_facts(inputs, decision['asset'], known, tsdb, variables=ctx['variables'], strict=True)
    if pattern == PM_PATTERN:
        facts['pm_context'] = decide.pm_context(decision['asset'])
    compliance = [r for r in rules if r['decision'] == 'dec:compliance']
    timing = cards.option_windows(compliance, skills, facts.get('windows_by_variable'))
    forecasts, contexts = ({}, None) if part is not None else forecasting.candidates(kg, decision['asset'], skills, timing)
    suppliers = kg.suppliers()
    if reviewed is not None and reviewed['parameters']:
        tradeoffs = redirected(tradeoffs, skills[option_id], ((contexts or {}).get(option_id) or {}).get('inputs'))
    result = cards.evaluate(rules, skills, facts, forecasts, tradeoffs, kg.precedents(failure), suppliers, contexts, evaluation_mode='execution')
    current = next((o for o in result['options'] if o['id'] == option_id), None)
    roles = {r['id']: r for r in kg.roles()}
    if current is not None and reviewed is not None:
        current['reviewed_choice'] = reviewed
    return dict(rules=rules,skills=skills,facts=facts,provenance=provenance,forecasts=forecasts,
                suppliers=suppliers,result=result,current=current,roles=roles)


def preview(kg, tsdb, decision, option_id, parameters):
    if not any(o.get('id')==option_id for o in decision.get('options', [])):
        raise ValueError('이 판단에 없는 조치 방법입니다')
    data = current_options(kg, tsdb, decision, option_id, parameters)
    if data['current'] is None:
        raise ValueError('지금 규칙으로는 이 조치가 후보가 아닙니다')
    if data['current']['feasible']:
        violations=guardrail.check_cards({'options':[data['current']],'recommended':option_id})
        if violations:
            raise ValueError('이 조치 후보의 근거가 모자랍니다: '+'; '.join(violations))
    result = deepcopy(decision)
    result.update(options=[data['current']], facts=data['facts'], provenance=data['provenance'],
                  roles=data['roles'], recommended=data['result']['recommended'],
                  explanation=data['result']['explanation'], rankRule=data['result'].get('rankRule'))
    return result


def assess(kg, tsdb, decision, option_id, role, consented_at=None):
    """Reread policy and sources. No supplied fact overrides are trusted."""
    old = next((o for o in decision.get('options', []) if o.get('id') == option_id), None)
    if old is None:
        raise ValueError('고른 조치가 이 판단의 후보에 없습니다')
    from hydcommon.execution_scope import require_decision_option
    require_decision_option(decision, old)
    review = old.get('reviewed_choice')
    if review is not None and (not isinstance(review,dict) or not isinstance(review.get('parameters'),dict)):
        raise ValueError('바꿔 본 조치값의 기록이 올바르지 않습니다. 미리 보기를 다시 하세요')
    data = current_options(kg,tsdb,decision,option_id, review['parameters'] if review is not None else None)
    rules, skills, facts = data['rules'], data['skills'], data['facts']
    provenance, forecasts, suppliers = data['provenance'], data['forecasts'], data['suppliers']
    current, roles = data['current'], data['roles']
    prior = decision.get('facts') or {}
    names = {p['variable']: p.get('name') or p['variable'] for p in [*(decision.get('provenance') or []), *provenance] if p.get('variable')}
    label = lambda key: str(names.get(key, key))   # noqa: E731 — 사유 문장에는 판단 변수 id 대신 지식의 이름(문장이 「」로 감싼다)
    report = dict(allowed=False, needs_new_preview=False, decision=decision['id'], option=option_id,
                  checked_at=datetime.now(timezone.utc).isoformat(), facts=facts, provenance=provenance,
                  current_option=current, reasons=[], unknown=[],
                  policy_sha256=hashlib.sha256(canonical({'rules':rules,'skills':skills,'roles':roles}).encode()).hexdigest())
    reasons = report['reasons']
    if current is None:
        reasons.append('지금 규칙으로는 고른 조치가 후보가 아닙니다')
    elif not current['feasible']:
        reasons.extend(exclusion_reasons(current, rules, facts, decision['asset']))
    if option_id in skills:
        candidate_skill = skills[option_id]
        if candidate_skill.get('supplier_policy'):
            from hydcommon.skill_scope import resolve_supplier
            candidate_skill = resolve_supplier(candidate_skill, facts)
        candidate = cards.candidate_facts(facts, candidate_skill, forecasts, suppliers)
        for rule in rules:
            applicable = (rule['decision'] == 'dec:action-candidates' and option_id in (rule.get('outputs') or [])) or (
                rule['decision'] == 'dec:compliance' and cards.compliance_applies(rule,candidate_skill))
            if applicable:
                missing = unresolved(rule, candidate if rule['decision'] == 'dec:compliance' else facts)
                if missing:
                    report['unknown'].append({'rule': rule['rule'], 'effect':rule['effect'], 'variables': missing})
    if any(row['effect'] != 'WARN' for row in report['unknown']):
        reasons.append('이 조치에 걸리는 규칙이 보는 값을 확인할 수 없습니다')
    if current:
        # 제외된 까닭은 위에서 이미 말했다 — 가드레일에는 나머지(근거 규칙 · 승인 역할 · 단계)만 묻는다. 같은 말을 세 번 하면서 까닭은 없던 거절 글이었다
        reasons.extend(guardrail.check_cards({'options':[dict(current, violations=[], feasible=True)],'recommended':option_id}))
        if forecasting.requires_plant_consent(old.get('actions')) or forecasting.requires_plant_consent(current.get('actions')):
            consent = forecasting.consent_changes(old.get('forecastContext'), current.get('forecastContext'), consented_at=consented_at)
            reasons.extend(consent)
            # 예측이 오래됐거나 바뀐 것은 새 미리 보기로 다시 검토하면 풀린다 — 화면 · 점검은 문장 글자가 아니라 이 칸으로 가린다(검진 G4-16)
            report['needs_new_preview'] = bool(consent)
        # The chosen action, work content and consent context must remain what the
        # human saw. Continuous sensor changes matter through reevaluated rules.
        changed = [CARD_FIELDS.get(key, key) for key in ('sopId', 'kind', 'actions', 'approver', 'steps', 'warnings', 'penalties', 'forecast', 'policy_sha256', 'reviewed_choice', 'rankingEvidence', 'supplier_policy', 'resolvedSupplier', 'maintenancePlan', 'economicComparison')
                   if canonical(old.get(key)) != canonical(current.get(key))]
        if changed:
            reasons.append(f"판단한 뒤로 이 조치 후보의 내용이 바뀌었습니다({' · '.join(changed)})")
        need = current.get('approver') or {}
        actual_role = roles.get(role)
        if not actual_role or (role != need.get('id') and int(actual_role.get('level') or 0) <= int(need.get('level') or 0)):
            reasons.append('이 역할로는 이 조치를 승인할 수 없습니다')
    # A086: a fact computed from a source time (hours until the MES due date) keeps decreasing while the record is
    # unchanged. Its consent context is the source record (provenance anchor); the elapsed time reaches the decision
    # through the re-evaluated rules above (penalties/warnings/feasibility), like continuous sensor values.
    anchors_before = {p['variable']: p['anchor'] for p in decision.get('provenance') or [] if p.get('anchor') is not None}
    anchors_after = {p['variable']: p['anchor'] for p in provenance if p.get('anchor') is not None}

    def unchanged(key):
        if key in anchors_before or key in anchors_after:
            return anchors_before.get(key) is not None and anchors_before.get(key) == anchors_after.get(key) and facts.get(key) is not None
        return prior.get(key) is not None and facts.get(key) is not None and prior.get(key) == facts.get(key)

    economic = bool(current and current.get('economicComparison'))
    for key in (() if economic else ('order_due_h', 'order_penalty_per_h', 'order_customer_tier', 'hot_lot_claim', 'hot_lot_qty')):
        if key in prior or key in facts:
            if not unchanged(key):
                reasons.append(f'판단에 쓴 값 「{label(key)}」{particle(label(key), "이")} 바뀌었거나 확인되지 않습니다')
    # Explicit physical inputs used by current rules are also human consent
    # context. Equal values from a different column/meaning are not equivalent.
    relevant = {t.get('variable') for r in rules for t in r.get('tests') or []
                if r['decision'] == 'dec:rank-actions' or
                (r['decision'] == 'dec:action-candidates' and option_id in (r.get('outputs') or [])) or
                (r['decision'] == 'dec:compliance' and (not r.get('applies') or option_id in r['applies']))}
    before = {p['variable']: p.get('binding') for p in decision.get('provenance') or [] if p.get('binding')}
    ranking_inputs = set() if economic else cards.ranking_variables(rules)
    relevant.update(ranking_inputs)
    for key in sorted(ranking_inputs):
        if key in anchors_before or key in anchors_after:
            changed = not unchanged(key)
        else:
            changed = (key in prior) != (key in facts) or canonical(prior.get(key)) != canonical(facts.get(key))
        if changed:
            reasons.append(f'순위를 정한 값 「{label(key)}」{particle(label(key), "이")} 바뀌었습니다')
    after = {p['variable']: p.get('binding') for p in provenance if p.get('binding')}
    for key in sorted(relevant & (before.keys() | after.keys())):
        if canonical(before.get(key)) != canonical(after.get(key)):
            reasons.append(f'판단에 쓴 값 「{label(key)}」의 업무 DB 자리나 뜻이 바뀌었습니다')
        if not unchanged(key):
            reasons.append(f'판단에 쓴 값 「{label(key)}」{particle(label(key), "이")} 바뀌었거나 확인되지 않습니다')
    report['allowed'] = not reasons
    return report
