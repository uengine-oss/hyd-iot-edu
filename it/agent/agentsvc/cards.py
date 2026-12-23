"""L8 조치 카드 판단 (pure logic): 온톨로지 v2의 DMN 결정표 · 예측 · BSC 상충 · 선례로 조치 가이드 카드(스킬 = SOP)를 고르고 순위를 매긴다.

  1. 후보 선택  dec:action-candidates 규칙(SELECT)의 임계값 검사(TESTS)를 사실에 대어 맞으면 OUTPUTS 스킬이 후보가 된다 (COLLECT).
                원인 한정 스킬(ADDRESSES)은 그 원인일 때만 남긴다.
  2. 규정 판정  dec:compliance 규칙을 후보마다 그 후보의 사실(예측 유온 · 스킬 종류 · 명령 코드 · 공급사 승인 · 공급사 불량률)에 대어
                EXCLUDE(제외) · PENALTY(감점) · WARN(경고)을 정한다. APPLIES_TO가 없는 규칙은 모든 후보에 적용된다.
  3. 순위       dec:rank-actions 규칙의 `rankingPolicy`(검토된 명시 식, A069)로 계산한다. 기본 정책은 BSC 득실 + 예측 유온 여유
                − 경고 − 감점 + 선례 + 납기 긴급도 × 생산 영향 − 품질 클레임 위험이며(회의 2026-10-01 L385~404), 납기·품질·계약·재고 같은
                업무 조건은 이 코드가 아니라 정책 데이터(입력 별칭 + 식)가 담는다 — 새 조건은 DDL 인제스천 + 정책 변경만으로 늘어난다(A078).
LLM 없이 결정론적이다. 같은 그래프 · 같은 사실이면 같은 카드와 순위가 나온다.
"""
from __future__ import annotations
import hashlib
import json
import re
from hydcommon import ranking, bsc
from hydcommon.maintenance_policy import PM_PATTERN, UNSCHEDULED
from hydcommon.skill_scope import PURCHASE_PATTERN, purchase_rule_problem
from hydcommon.words import josa, particle

STOP_MEASURES, REDUCE_MEASURES = {"msr:availability"}, {"msr:throughput", "msr:tp"}
LOAD_DESIGN = 90.0                                                      # 정상 운전 부하 (thermal.py 설계점): 이보다 낮게 설정하면 감산


#: 순위 근거의 「점수 계산 방법」 줄에 그대로 보이는 한 문장(rankingEvidence.conditionMode — 포털 enterprise.js optionDetail). 학생이 읽는 말로 쓴다.
#: tradeoff = 성과 지표 경로의 조건(bsc.evaluate_paths 의 TRUE · FALSE · UNKNOWN — 화면 말은 적용 · 미적용 · 미확인: enterprise.js CHECK_STATUS)을 점수에 어떻게 넣었는가, cost = 구매 비교(견적 총비용), unresolved = 공급사 미정
CONDITION_MODES = {
    'tradeoff': '성과 지표 경로의 조건이 「적용」인 영향만 점수에 넣고 「미적용」은 뺍니다. 「미확인」인 영향은 순위 규칙이 정한 대로 어림해 넣습니다.',
    'cost': '부품 견적으로 계산한 총비용이 낮은 순서입니다. 승인 공급사 목록(AVL) · 납기 규정은 따로 검사합니다.',
    'unresolved': '공급사가 정해지지 않아 순위를 계산하지 않았습니다.',
}


def _num(v):
    if isinstance(v, bool):
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def test_ok(test: dict, facts: dict) -> bool | None:
    """One DMN input entry. None = the fact is unknown (the rule cannot fire)."""
    var, op, want = test.get("variable"), test.get("operator"), test.get("value")
    if var not in facts or facts[var] is None:
        return None
    have = facts[var]
    if isinstance(have, (list, tuple, set)):                       # e.g. skill_code: any command code of the skill
        hit = want in have
        return hit if op == "==" else (not hit) if op == "!=" else None
    if isinstance(want, bool) or isinstance(have, bool):
        return (bool(have) == bool(want)) if op == "==" else (bool(have) != bool(want)) if op == "!=" else None
    a, b = _num(have), _num(want)
    if a is not None and b is not None:
        return {"<": a < b, "<=": a <= b, ">": a > b, ">=": a >= b, "==": a == b, "!=": a != b}.get(op)
    return (str(have) == str(want)) if op == "==" else (str(have) != str(want)) if op == "!=" else None


def rule_fires(rule: dict, facts: dict) -> tuple[bool, list[str]]:
    """A decision-table row fires when every test is true (AND). Returns (fired, unknown variables)."""
    unknown, ok = [], True
    for t in rule.get("tests") or []:
        r = test_ok(t, facts)
        if r is None:
            unknown.append(t.get("variable"))
            ok = False
        elif not r:
            ok = False
    return ok and bool(rule.get("tests")), unknown


# A115 (r14 A11, DMN hit policy): how this code evaluates each table it executes. The graph declares the policy on the
# DecisionTable (instances.cypher); a declaration that differs from the evaluation is refused instead of silently ignored.
# dec:diagnose-cause (the document's diagnosis rules) is evaluated by card.rank_causes: a fired rule puts its cause first (PRIORITY).
EXECUTED_HIT_POLICIES = {"dec:diagnose-cause": "PRIORITY", "dec:action-candidates": "COLLECT", "dec:compliance": "COLLECT",
                         "dec:rank-actions": "UNIQUE"}


def check_hit_policy(rows: list[dict]) -> None:
    for r in rows:
        expected = EXECUTED_HIT_POLICIES.get(r.get("decision"))
        if expected and r.get("hitPolicy") is not None and r["hitPolicy"] != expected:
            raise ValueError(f"{r['decision']} 결정표의 hitPolicy {r['hitPolicy']}는 이 엔진의 평가 방식({expected})과 다릅니다")


def _by_decision(dmn: list[dict]) -> dict[str, list[dict]]:
    check_hit_policy(dmn)
    out: dict[str, list[dict]] = {}
    for r in sorted(dmn, key=lambda r: (r["decision"], r.get("ord") or 0)):
        out.setdefault(r["decision"], []).append(r)
    return out


def _cite(rule: dict) -> dict:
    return {"rule": rule["rule"], "effect": rule["effect"], "when": rule.get("when"), "annotation": rule.get("annotation"),
            "penalty": rule.get("penalty"), "measure": (rule.get("penalizes") or [None])[0], "sources": rule.get("sources") or []}


def candidate_facts(base: dict, skill: dict, forecasts: dict, suppliers: dict) -> dict:
    f = dict(base)
    fc = forecasts.get(skill["skillId"]) or {}
    f["forecast_ts1"] = fc["sv:ts1"]["value"] if fc.get("sv:ts1") else None      # DMN 온도 규칙
    f["forecast_ps1"] = fc["sv:ps1"]["value"] if fc.get("sv:ps1") else None      # DMN 압력 규칙
    f["skill_kind"] = skill.get("kind")
    f["skill_code"] = [a["code"] for a in skill.get("actions") or [] if a.get("code")]
    sup = next((a.get("value") for a in skill.get("actions") or [] if a.get("code") == "PR_CREATE"), None)
    f["supplier_avl"] = suppliers.get(sup, {}).get("avl") if sup else None
    # C2: 구매 카드마다 발주 금액 · 납기 여유(온톨로지 in:po-amount · in:lead-slack-days, 출처 sys:agent = 후보마다 계산) — ERP 필요량 × SCM 견적.
    # 공급사 불량률(in:supplier-fail-rate, 출처 sys:scm)은 그 카드가 고른 공급사의 견적 값이다. 감점은 SOP 번호가 아니라 공급사에 따라간다.
    quote = (base.get("spare_quotes") or {}).get(sup) if sup else None
    if base.get('purchase_part'):
        f['supplier_avl'] = quote.get('avl') if quote else None
    qty, need_by = _num(base.get("need_qty")), _num(base.get("need_by_days"))
    f["supplier_fail_rate"] = _num(quote.get("fail_rate")) if quote else None
    if quote and qty is not None:
        price, lead = _num(quote.get("price")), _num(quote.get("lead_d"))
        f["po_amount"] = round(price * qty, 2) if price is not None else None
        f["lead_slack_days"] = round(need_by - lead, 2) if need_by is not None and lead is not None else None
    elif sup:
        f["po_amount"] = f["lead_slack_days"] = None
    return f


MAINTENANCE_ORDER = "WO_CREATE"      # 정비 작업지시 — 이 동작이 있는 카드만 정비 시점(창 · 즉시 · 미정)을 가진다
#: 다음 예정된 정비 시간(CMMS 정비 계획 · 운전시간 계수기 한 행의 이번 야간 창) — 원문이 예정된 정비 시간에 한다고 적은 카드의 작업지시가 가는 창
NEXT_WINDOW = "hours_at_next_window"
FOLLOWING_WINDOW = "hours_at_following_window"      # 원문이 「그다음 예정된 정비 시간에」라고 적은 때
IMMEDIATE = {"immediate": True, "name": "즉시 (지금 정지하고 시행)", "label": "즉시"}
#: 원문에 설비를 세우는지도 언제 하는지도 없는 정비 — 정한 듯 채우지 않는다. label 은 정비 요청의 시기로 그대로 등록된다(work_orders 도 이 말을 쓴다)
UNDECIDED = {"undecided": True, "name": "정지 여부 미확인 · 시기 미정", "label": UNSCHEDULED}
NO_MAINTENANCE_WINDOW = ("원문은 예정된 정비 시간에 한다고 적었는데 정비 시스템(CMMS)에서 다음 예정된 정비 시간을 찾지 못했습니다. 언제 정비할지 정할 수 없어 "
                         "실행 후보에서 뺍니다")

# 조치가 설비를 세우는지 · 언제 하는지는 지식에 칸이 없다. 있는 사실은 원문 절차의 단계 글뿐이라, 거기에 적힌 것만 읽고 적혀 있지 않으면 미정으로 둔다.
#: 「설비를 정지하고 …」 · 「생산 중인 오더를 멈추고 …」 · 「잠금(LOTO)을 건다」 — 세우고 하는 작업이라고 적은 말(부정 · 「정지 시간」 같은 이름은 아니다)
_STOP_SAID = re.compile(
    r"(?:설비|장비|기계|라인|펌프|모터|생산|가동|운전|오더)(?:을|를|은|는)?\s*(?:완전히\s*|먼저\s*)?"
    r"(?:정지(?:하고|하여|해서|한다|합니다|한\s|시키|시킨|시켜|\s*(?:후|뒤))|멈추고|멈추어|멈춰|멈춘|세우고|세워|세운|끄고|끈\s)"
    r"|LOTO\)?(?:을|를)?\s*(?:건|걸|확인|실시|하고|한다|합니다)")
#: 「야간 예정된 정비 시간에 … 세척한다」 — 정비하는 일 자체를 예정된 때에 한다고 적은 말. 때만 나오는 문장(「다음 정비까지 유온을 기록한다」 · 「다음 점검 때 시료를
#: 다시 채취한다」 · 「야간 점검 때 발견한 누설」 · 「계획 정비 일정에 교체 이력을 적는다」)은 그 정비를 언제 하는지가 아니다
_SCHEDULE_SAID = re.compile(
    r"(?:예정된|다음|야간|주말|월간|계획)\s*(?:예정된\s*)?(?:정기\s*)?(?:정비|정지|점검)\s*(?:시간|창|기간|일정)?\s*(?:에|으로|때)\s"
    r"[^.。]*?(?:정비|교체|교환|세척|청소|수리|보수|분해|조정|보강|작업|시행|실시|수행)(?:을|를)?\s*(?:한|하|합|해|마)"
    r"|(?:예정된|다음|야간|주말|월간|계획)\s*(?:예정된\s*)?(?:정기\s*)?(?:정비|정지|점검)\s*(?:시간|창|기간|일정)?\s*(?:에|으로|때)\s[^.。]*?(?:작업\s*지시|정비\s*요청|오더)(?:을|를)?\s*(?:건|걸|낸|내|발행|등록|잡)")
#: 「정지하고 하는 작업이 아니다」 · 「LOTO 확인 없이 할 수 있다」 — 같은 문장이 뒤에서 부정하면 세운다고 적은 것이 아니다
_DENIED = re.compile(r"아니(?:다|며|고|라)|아닌|않(?:아도|고|는|습|다)|없이|(?:할|될)\s*수\s*없")
#: 「진동이 크면 설비를 정지하고 …」처럼 조건이 붙은 문장은 늘 세운다는 뜻이 아니다
_CONDITIONAL = re.compile(r"(?:으면|하면|되면|이면|크면|높으면|낮으면|경우|필요\s*시|필요할\s*때)(?=[\s,])")


def _said(skill: dict, pattern: re.Pattern) -> str | None:
    """원문 절차의 단계 가운데 그 말을 적은 문장 하나(앞 단계부터). 조건이 붙었거나 뒤에서 부정한 문장은 세지 않는다. 없으면 None."""
    for step in sorted(skill.get("steps") or [], key=lambda s: s.get("order") or 0):
        for sentence in re.split(r"(?<=[.。])\s+", str(step.get("text") or "")):
            hit = pattern.search(sentence)
            if hit and not _CONDITIONAL.search(sentence[:hit.start()]) and not _DENIED.search(sentence[hit.start():]):
                return sentence.strip()
    return None


def _commands(skill: dict) -> list[dict]:
    return [a for a in skill.get("actions") or [] if a.get("code") and a.get("kind", "command") == "command"]


def option_window(compliance: list[dict], sid: str, skill: dict, windows: dict | None) -> dict | None:
    """카드의 정비 작업지시가 언제 시행되는가 — 정비 시점은 이 함수 한 곳이 정하고, 예측(지금 정지) · 생산 영향 · 손익 · 실제 작업지시
    (process 가 승인한 카드의 window 를 CMMS 요청에 싣는다, procsvc/instances._run_work_order)가 모두 이 값을 읽는다(검진 G1-05 · 06).

      ① 이 카드에만 걸린 규정이 시험하는 창 변수(windows_by_variable)가 있으면 그 예정된 정비 시간(C3 정기 정비: 이번 창 · 미룬 창).
      ② 정지 명령(STOP)과 작업지시를 함께 내는 카드는 「설비 정지 명령 뒤 즉시 정비」.
      ③ 원문 단계가 예정된 정비 시간에 한다고 적은 카드(예: SOP-COOL-13 「야간 예정된 정비 시간에 … 핀 세척」)는 그때까지 운전하다
         다음 예정된 정비 시간(NEXT_WINDOW)에 작업한다 — 그 창을 모르면 시점을 지어내지 않고 None(실행 후보에서 빠진다).
      ④ 작업지시만 내고 원문 단계가 설비를 세우고 한다고 적은 카드(SOP-COOL-14 쿨러 핀 세척 「설비를 정지하고 … 잠금(LOTO)을 건다」,
         SOP-PM-12 「… 설비를 정지한다」)는 지금 설비를 세우고 시행한다(즉시). 근거가 된 문장을 said 에 싣는다.
      ⑤ 그 밖(예: SOP-COOL-15 캐비닛 환기 보강 — 필터 청소 · 배기 팬 점검뿐)은 세우는지도 언제인지도 원문에 없다: UNDECIDED. 예측 · 생산 ·
         순위는 정비하기 전 상태로 계산하고, 정비 요청은 「일정 미정」으로 등록된다. 전에는 이런 카드를 모두 「지금 정지」로 채웠다.
    작업지시가 없는 카드(명령만 · 발주만)에는 정비 시점이 없다(None)."""
    windows = windows if isinstance(windows, dict) else {}
    for r in compliance:
        if not (r.get("applies") and sid in r["applies"]):
            continue
        for t in r.get("tests") or []:
            w = windows.get(t.get("variable"))
            if isinstance(w, dict) and w.get("id"):
                return dict(w, basis=t.get("variable"))
    if not any(a.get("code") == MAINTENANCE_ORDER for a in skill.get("actions") or []):
        return None
    commands = _commands(skill)
    if any(a["code"] == "STOP" for a in commands):
        return dict(immediate=True, label="즉시", name="설비 정지 명령 뒤 즉시 정비")
    when = _said(skill, _SCHEDULE_SAID)
    if when:
        basis = FOLLOWING_WINDOW if re.search(r"그\s*다음\s*(?:예정된|정비|정기)", when) else NEXT_WINDOW
        w = windows.get(basis)
        return dict(w, basis=basis) if isinstance(w, dict) and w.get("id") else None
    stop = None if commands else _said(skill, _STOP_SAID)
    return dict(IMMEDIATE, said=stop) if stop else dict(UNDECIDED)


def stops_now(window: dict | None) -> bool:
    """이 카드가 지금 설비를 세우는가(작업지시를 지금 시행) — 예측은 정지한 설비로, 생산 영향은 정지로 본다."""
    return bool(isinstance(window, dict) and window.get("immediate"))


def option_windows(compliance: list[dict], skills: dict[str, dict], windows: dict | None) -> dict[str, dict | None]:
    """후보마다의 정비 시점(카드 id → option_window) — 예측 · 승인 검사 · 시험 실행이 같은 값을 본다."""
    return {sid: option_window(compliance, sid, k, windows) for sid, k in skills.items()}


def undecided(window: dict | None) -> bool:
    """정비를 언제 하는지 · 설비를 세우는지 원문에 없는 카드인가(option_window ⑤)."""
    return bool(isinstance(window, dict) and window.get("undecided"))


#: 카드의 종류(화면 · 처리 건이 읽는다). 지식의 Skill.kind 는 구매 절차도 work_order 라(purchase_shape) 그대로 내면 구매안이 「정비 요청」으로
#: 보인다 — 발주만 내는 카드는 구매다(procsvc/instances.action_kind 와 같은 말). 규칙이 시험하는 사실 skill_kind 는 지식의 값 그대로 둔다.
def card_kind(skill: dict) -> str | None:
    codes = {a.get("code") for a in skill.get("actions") or [] if a.get("code")}
    return "purchase" if skill.get("scope") == "purchase" or codes == {"PR_CREATE"} else skill.get("kind")


def production_effect(o: dict) -> str:
    """What the card does to production: a card that stops the plant now (a STOP command, or a work order done now —
    option_window) = stop, a load set-point under the design load = reduce, any other command = keep. A card without
    commands or work order (a purchase) falls back to its BSC losses (availability loss = stop, throughput loss = reduce).
    A work order whose source does not say whether the plant stops is 'unknown' — neither stop nor keep is claimed.
    Live check 2026-10-04: judging every card by BSC losses marked all three cooler cards 'stop' because each lists
    생산량·가동률 ↓ in its trade-offs. 2026-10-30 검진 G1-05: 「지금 정지하고 세척」 카드가 명령이 없다고 'keep' 이 되어 납기 가점을 받았다."""
    if stops_now(o.get("window")):
        return "stop"
    commands = {a.get("code"): a.get("value") for a in o.get("actions") or [] if a.get("code") and a.get("kind", "command") == "command"}
    if commands:
        if "STOP" in commands:
            return "stop"
        load = _num(commands.get("LOAD_SET"))
        if load is not None and load < LOAD_DESIGN:
            return "reduce"
        return "keep"
    if undecided(o.get("window")):
        return "unknown"
    measures = {l.get("measure") for l in o.get("losses") or []}
    if measures & STOP_MEASURES:
        return "stop"
    if measures & REDUCE_MEASURES:
        return "reduce"
    return "keep"


def score_option(o: dict, facts: dict, policy: dict) -> dict:
    facts = facts or {}
    ts1 = next((x["value"] for x in o["forecast"] if x["variable"] == "sv:ts1"), None)
    features = {'bsc_gain':sum(x['weight'] for x in o['gains'] if not x['conditional']),
        'bsc_conditional_gain':sum(x['weight'] for x in o['gains'] if x['conditional']),
        'bsc_loss':sum(x['weight'] for x in o['losses'] if not x['conditional']),
        'bsc_conditional_loss':sum(x['weight'] for x in o['losses'] if x['conditional']),
        'forecast_ts1':ts1, 'warning_count':len(o['warnings']),
        'penalty_total':sum(ranking.number(p.get('penalty') or 0) for p in o['penalties']),
        'precedent_share':o['precedent']['share'] if o['precedent'] else 0,
        'production':o.get('production') or production_effect(o)}
    # 생산을 멈추는지 모르는 카드: 생산 영향을 보는 항목(납기)은 멈춘다고도 안 멈춘다고도 치지 않고 0점으로 두고, 어느 항목인지 uncounted 로 남긴다
    return ranking.score(policy, features, facts, unknown={'production'} if features['production'] == 'unknown' else ())


def rank_policy(rules, facts):
    check_hit_policy(rules)
    matches = []
    for rule in rules:
        if rule['effect'] != 'RANK':
            raise ValueError(f'순위 결정표에 순위(RANK)가 아닌 규칙 {rule.get("rule")}{particle(rule.get("rule"), "이")} 있습니다 — 지식의 결정표를 확인하세요')
        fired, unknown = rule_fires(rule, facts) if rule.get('tests') else (True, [])
        if unknown and not any(test_ok(t, facts) is False for t in rule['tests']):
            raise ValueError('순위 규칙을 고를 입력값이 미확인입니다: ' + ', '.join(unknown))
        if fired:
            matches.append(rule)
    if len(matches) != 1:
        # UNIQUE (EXECUTED_HIT_POLICIES): two applicable ranking policies are a table error, not a choice
        raise ValueError(f'지금 사실에 맞는 순위 규칙이 정확히 하나여야 하는데 {len(matches)}개입니다 — 지식의 순위 결정표를 확인하세요')
    return matches[0], ranking.validate(matches[0].get('rankingPolicy'))


def ranking_variables(rules):
    return {variable for rule in rules if rule['decision']=='dec:rank-actions'
            for variable in ranking.validate(rule.get('rankingPolicy'))['inputs'].values()}


def compliance_applies(rule, skill):
    if rule.get('applies') and skill['skillId'] not in rule['applies']:
        return False
    physical = {'forecast_ts1', 'forecast_ps1'}
    if skill.get('scope') == 'purchase' and any(t.get('variable') in physical for t in rule.get('tests') or []):
        if rule.get('applies'):
            raise ValueError('구매 절차에 걸린 규정이 예측 유온 · 압력을 봅니다. 구매안에는 설비 예측이 없어 그 규정을 검사할 수 없습니다 — 지식의 규정을 확인하세요')
        return False
    return True


def policy_digest(dmn, skill):
    sid = skill['skillId']
    cost = skill.get('scope') == 'purchase' and bool(skill.get('purchase_comparison_policy'))
    applicable = [r for r in dmn if (r['decision'] == 'dec:rank-actions' and not cost)
        or (r['decision'] == 'dec:action-candidates' and sid in (r.get('outputs') or []))
        or (r['decision'] == 'dec:compliance' and compliance_applies(r,skill))]
    return hashlib.sha256(json.dumps({'skill':skill, 'rules':applicable},
        ensure_ascii=False,sort_keys=True,separators=(',', ':')).encode()).hexdigest()


def with_relation(skills: dict[str, dict], failure_mode: str | None) -> dict[str, dict]:
    """조치 방법마다 이 판단의 고장 유형에 대한 관계(완화 MITIGATED_BY · 근본 조치 REMEDIED_BY · 예방 PREVENTED_BY)를 relation 에 둔다.
    지식 질의(t3_skills)는 (고장 유형, 관계) 짝을 모두 낸다 — 짝 하나를 임의로 골라 내던 때는 고장 유형 둘에 이어진 조치 방법의 관계가 다른 고장
    유형의 것이 될 수 있었다(정기 정비 후보 거름 · 손익의 근본 조치 판정이 그 값을 쓴다, 탐사 N13). 이 고장 유형에 이어지지 않았으면 None."""
    out = {}
    for sid, skill in skills.items():
        pairs = [x for x in skill.get('relations') or [] if x.get('failureModeId') == failure_mode] if failure_mode else []
        kinds = sorted({x['relation'] for x in pairs})
        out[sid] = dict(skill, relation=kinds[0] if len(kinds) == 1 else None, failureModeId=failure_mode if pairs else None)
        if len(kinds) > 1:
            raise ValueError(f"조치 방법 {skill.get('sopId') or sid}이 고장 유형 {failure_mode}에 관계 {', '.join(kinds)}로 함께 이어져 있습니다 — "
                             "한 고장 유형에 한 관계만 둘 수 있습니다(지식 › 조치 방법에서 하나를 지우세요)")
    return out


def scoped_skills(pattern: str, skills: dict[str, dict], purchase_part: str | None = None) -> dict[str, dict]:
    """A spare-parts request may only produce purchasing actions, never a plant remedy.

    This is an execution-domain boundary, not a new candidate/ranking rule.
    The registered DMN must still select the eligible purchase skills.
    """
    if any(s.get('kind') == 'reference' or s.get('executable') is False for s in skills.values()):
        skills = {sid:s for sid,s in skills.items() if s.get('kind') != 'reference' and s.get('executable') is not False}
    if pattern == PM_PATTERN:
        return {sid: skill for sid, skill in skills.items() if skill.get('scope') != 'purchase' and skill.get('relation') == 'PREVENTED_BY'}
    if pattern != PURCHASE_PATTERN:
        if any(k.get('scope') == 'purchase' for k in skills.values()):
            return {sid: skill for sid, skill in skills.items() if skill.get('scope') != 'purchase'}
        return skills
    return {sid: skill for sid, skill in skills.items()
            if skill.get('kind') == 'work_order'
            and (skill.get('scope') == 'purchase' and skill.get('executable') is True and purchase_part in (skill.get('parts') or [])
                 and (bool(skill.get('supplier_policy')) or purchase_part in (skill.get('supplierParts') or []))
                 and bool((skill.get('approver') or {}).get('id'))
                 and skill.get('performers') == ['sys:erp'] and bool(skill.get('source_id'))
                 and bool(skill.get('citation')) and bool(skill.get('steps'))
                 and all(s.get('source_id') == skill['source_id'] and s.get('citation') and s.get('manual') for s in skill['steps'])
                 and all(a.get('id') == 'action:purchase-request' and a.get('kind') == 'transaction' for a in skill.get('actions') or [])
                 if purchase_part is not None else skill.get('scope') != 'purchase')
            and any(a.get('code') == 'PR_CREATE' for a in skill.get('actions') or [])
            and all(a.get('code') == 'PR_CREATE' and a.get('kind') != 'command'
                    for a in skill.get('actions') or [])}


def _known_false(rule: dict, known: dict) -> bool:
    """이미 아는 사실(경보 종류 · 원인 · 고장 유형)로 시험 하나가 거짓이면 이 규칙은 맞을 수 없다(AND)."""
    return any(test_ok(t, known) is False for t in rule.get('tests') or [])


def candidate_skills(dmn: list[dict], skills: dict[str, dict], known: dict) -> dict[str, dict]:
    """이미 아는 사실로 거짓이 아닌 후보 선택 규칙이 내놓을 수 있는 스킬(원인 한정 스킬은 그 원인일 때만) — evaluate 와 같은 거름."""
    tables = _by_decision(dmn)
    scoped = scoped_skills(known.get('pattern'), skills, known.get('purchase_part'))
    out: dict[str, dict] = {}
    for r in tables.get('dec:action-candidates', []):
        if _known_false(r, known):
            continue
        for sid in r.get('outputs') or []:
            k = scoped.get(sid)
            if k is not None and (not k.get('addresses') or known.get('cause') in k['addresses']):
                out[sid] = k
    return out


def needed_variables(dmn: list[dict], skills: dict[str, dict], known: dict) -> set[str]:
    """이 판단이 원천에서 읽어야 하는 판단 변수: 맞을 수 있는 후보 규칙 · 그 후보에 걸리는 규정 · 순위 정책 입력(구매 총비용 비교가 아닐
    때) · 작업지시 카드의 정비 시점(NEXT_WINDOW). 성과 지표 경로의 조건 문장은 사실로 해석하지 않는다(조건부 득실, hydcommon.bsc). 판단이 쓰지 않는 사실은 읽지 않는다 — 냉각 판단 근거에
    펌프 씰 재고가 실리고, 쓰지도 않는 업무 원천이 끊겨도 판단이 멈췄다(검진 G1-24 · H-8)."""
    tables = _by_decision(dmn)
    candidates = candidate_skills(dmn, skills, known)
    need: set[str] = set()
    for r in tables.get('dec:action-candidates', []):
        if not _known_false(r, known):
            need.update(t.get('variable') for t in r.get('tests') or [])
    for r in tables.get('dec:compliance', []):
        if any(compliance_applies(r, k) for k in candidates.values()):
            need.update(t.get('variable') for t in r.get('tests') or [])
    if not known.get('purchase_part'):
        need |= ranking_variables(dmn)
    if any(any(a.get('code') == MAINTENANCE_ORDER for a in k.get('actions') or []) for k in candidates.values()):
        need.add(NEXT_WINDOW)
    need.discard(None)
    return need


def evaluate(dmn: list[dict], skills: dict[str, dict], base_facts: dict, forecasts: dict[str, dict], tradeoffs: list[dict],
             precedents: list[dict], suppliers: dict[str, dict], forecast_contexts: dict | None = None,
             measure_weights: dict[str, float] | None = None, *, evaluation_mode: str = 'rule_analysis') -> dict:
    """dmn: t3_dmn rows. skills: id -> t2/t3 skill row. forecasts: skill -> {variable -> row}. tradeoffs: t3_tradeoffs rows.
    precedents: t3_precedents rows. suppliers: id -> {avl}. Returns options ranked + recommendation + rule trace.
    measure_weights (B5 What-if 시험 실행만): 성과 지표별 중요도 배수 — BSC 득실의 무게에 곱한다. 없으면 지금과 같다."""
    if evaluation_mode not in ('rule_analysis', 'execution'):
        raise ValueError('조치 후보를 계산하는 방식은 규칙 비교(rule_analysis)나 실행 검사(execution)여야 합니다')
    tables = _by_decision(dmn)
    trace = []
    skills = scoped_skills(base_facts.get('pattern'), skills, base_facts.get('purchase_part'))
    cand_ids: list[str] = []
    selected_by: dict[str, list[dict]] = {}
    for r in tables.get("dec:action-candidates", []):
        if base_facts.get('purchase_part') and any(sid in skills for sid in r.get('outputs') or []):
            problem = purchase_rule_problem(r.get('tests'))
            if problem:
                raise ValueError(f"{r['rule']}: {problem}")
        fired, unknown = rule_fires(r, base_facts)
        # 판단 기록의 규칙 줄은 그 규칙의 설명(지식의 Rule.annotation — 규칙에는 이름이 없다)을 싣는다. 화면 「적용한 규칙」 표 · 처리 건이 이 글로
        # 규칙을 부른다 — 전에는 id 만 실어 화면이 고정 이름 사전(names.json — 수업 문서의 규칙만 있다)에서 찾았고, 학생이 올린 문서의 규칙은
        # 「규칙 표시 이름 미등록」이었다(2026-11-24 3회차 실습 04)
        trace.append({"decision": "dec:action-candidates", "rule": r["rule"], "annotation": r.get("annotation"), "when": r.get("when"),
                      "fired": fired, "unknown": unknown})
        if fired and r["effect"] == "SELECT":
            for sid in r.get("outputs") or []:
                if sid not in cand_ids:
                    cand_ids.append(sid)
                selected_by.setdefault(sid, []).append(_cite(r))
    cause = base_facts.get("cause")
    cand_ids = [s for s in cand_ids if s in skills and (not skills[s].get("addresses") or cause in skills[s]["addresses"])]

    # precedents = t3_precedents 행 — 그 템플릿이 지금 지식에 있는 선례(seeded=true)만 센다(승인해도 늘지 않게 고정). 점수식은 그대로.
    total_prec = sum(p["n"] for p in precedents) or 0
    prec_by = {p["skill"]: p for p in precedents}
    options = []
    for sid in cand_ids:
        k = skills[sid]
        unresolved = None
        if k.get('supplier_policy'):
            from hydcommon.skill_scope import SupplierUnresolved, resolve_supplier
            try:
                k = resolve_supplier(k, base_facts)
            except SupplierUnresolved as exc:
                # this policy names no real supplier for the Part: only this card is impossible (no cost, no supplier substituted)
                unresolved = {'rule': 'execution:supplier-policy', 'effect': 'EXCLUDE', 'annotation': str(exc),
                              'sources': [k['source_id']] if k.get('source_id') else []}
        economic = None
        if unresolved is None and k.get('scope') == 'purchase' and (k.get('purchase_comparison_policy') is not None or
                (base_facts.get('purchase_part') and evaluation_mode == 'execution')):
            from hydcommon.purchase_comparison import compare
            economic = compare(k, base_facts)
        cf = candidate_facts(base_facts, k, forecasts, suppliers)
        violations, penalties, warnings = ([unresolved] if unresolved else []), [], []
        forecast_context = (forecast_contexts or {}).get(sid)
        if forecast_contexts is not None and economic is None and unresolved is None:
            if not forecast_context or forecast_context.get('error'):
                violations.append({'rule':'forecast:model-unavailable', 'effect':'EXCLUDE',
                    'annotation':'현재 조치 예측을 확인할 수 없습니다: ' + str((forecast_context or {}).get('error', '예측값이 없습니다')),
                    'sources':['forecast:model-binding']})
            elif forecast_context.get('predicted_interlocks'):
                violations.append({'rule':'forecast:predicted-interlock', 'effect':'EXCLUDE',
                    'annotation':'이 조치대로 운전하면 보호 정지(인터록)에 걸린다고 예측했습니다: ' + ', '.join(forecast_context['predicted_interlocks']),
                    'sources':[forecast_context['model_id']]})
        for r in ([] if unresolved else tables.get("dec:compliance", [])):     # no supplier: every supplier rule would be unknown
            if not compliance_applies(r, k):
                continue
            fired, unknown = rule_fires(r, cf)
            trace.append({"decision": "dec:compliance", "rule": r["rule"], "annotation": r.get("annotation"), "skill": sid, "when": r.get("when"),
                          "fired": fired, "unknown": unknown})
            if not fired:
                # Missing evidence is not a satisfied rule. WARN remains advisory,
                # but the human must see its uncertainty before choosing a card.
                # A known-false AND term makes the remaining unknown irrelevant.
                if unknown and not any(test_ok(t, cf) is False for t in r.get('tests') or []):
                    # 사람이 읽는 문장에는 판단 입력의 이름(지식의 InputData.name — t3_dmn 이 싣는다), 변수 id 는 unknown 칸에
                    named = {t.get('variable'): t.get('name') for t in r.get('tests') or []}
                    pending = dict(_cite(r), unknown=unknown,
                                   annotation='아직 확인되지 않은 값(' + ', '.join(str(named.get(v) or v) for v in unknown) + ')이 있는 조건: '
                                              + (r.get('annotation') or r['rule']))
                    (warnings if r['effect'] == 'WARN' else violations).append(pending)
                continue
            {"EXCLUDE": violations, "PENALTY": penalties, "WARN": warnings}.get(r["effect"], []).append(_cite(r))
        tos = [t for t in tradeoffs if t["skill"] == sid]
        effects, paths = bsc.evaluate_paths(tos, base_facts, forecasts.get(sid) or {})
        if measure_weights:
            effects = [dict(t, baseWeight=t["weight"], weight=round(t["weight"] * measure_weights.get(t["measure"], 1.0), 6)) for t in effects]
        p = prec_by.get(sid)
        o = {"id": sid, "sopId": k.get("sopId"), "name": k.get("name"), "kind": card_kind(k), "description": k.get("description"),
             "source_id": k.get('source_id'), "pattern": base_facts.get('pattern'),
             # 고장이 난 구성 요소(지식 FailureMode -OCCURS_IN-> Component) — 냉각 조치 뒤에 남기는 정비 요청이 「무엇을 손볼지」로 쓴다(procsvc/work_orders)
             "component": base_facts.get('failure_component'),
             "evaluation_mode": evaluation_mode, "execution_checked": evaluation_mode == 'execution',
             "resolvedSupplier": k.get("resolvedSupplier"), "supplier_policy": k.get("supplier_policy"),
             "relation": k.get("relation"), "approver": k.get("approver"), "actions": k.get("actions") or [], "steps": k.get("steps") or [],
             "forecast": [{"variable": v, "name": x["variableName"], "value": x["value"], "unit": x["unit"], "method": x["method"], "id": x["id"]}
                          for v, x in (forecasts.get(sid) or {}).items()],
             "gains": [t for t in effects if t["good"]], "losses": [t for t in effects if not t["good"]],
             "tradeoffEvaluation":paths,
             "violations": violations, "penalties": penalties, "warnings": warnings, "feasible": not violations,
             "selectedBy": selected_by.get(sid, []),
             "precedent": {"n": p["n"], "share": round(p["n"] / total_prec, 2), "reasons": p.get("reasons") or []} if p and total_prec else None,
             "facts": {k2: cf[k2] for k2 in ("forecast_ts1", "forecast_ps1", "skill_kind", "skill_code", "supplier_avl",
                                             "po_amount", "lead_slack_days", "supplier_fail_rate") if k2 in cf}}
        window = option_window(tables.get("dec:compliance", []), sid, k, base_facts.get("windows_by_variable"))
        if window:
            o["window"] = window
        elif any(a.get("code") == MAINTENANCE_ORDER for a in k.get("actions") or []):
            # 원문은 예정된 정비 시간에 한다는데 그 시간을 업무 시스템에서 찾지 못했다. 승인하면 정비 단계가 멈춘다 — 사람이 승인 전에 알고
            # 다른 카드를 고르게 실행 후보에서 뺀다(원문에 때가 아예 없는 카드는 UNDECIDED 라 여기 오지 않는다).
            o["violations"].append({"rule": "execution:maintenance-window", "effect": "EXCLUDE", "annotation": NO_MAINTENANCE_WINDOW,
                                    "sources": [k["source_id"]] if k.get("source_id") else []})
            o["feasible"] = False
        o["production"] = production_effect(o)
        if base_facts.get('pattern') == PM_PATTERN and evaluation_mode == 'execution':
            from hydcommon.maintenance_plan import plan
            try:
                o['maintenancePlan'] = plan(k, base_facts, window, tables.get('dec:compliance', []))
            except ValueError as exc:
                if getattr(exc,'diagnostics',None):
                    o['maintenanceDiagnostics']=exc.diagnostics
                o['violations'].append(dict(rule='execution:pm-plan',effect='EXCLUDE',annotation=str(exc),sources=[k['source_id']] if k.get('source_id') else []))
                o['feasible'] = False
        if forecast_contexts is not None and economic is None and unresolved is None:
            o['forecastContext'] = forecast_context
        o['policy_sha256'] = policy_digest(dmn, k)
        if unresolved is not None:
            # no supplier, so no quote and no cost to rank by; the card stays visible as an excluded alternative
            o['rankingEvidence'] = {'rule': None, 'policy': None, 'policy_sha256': None, 'gains': o['gains'], 'losses': o['losses'],
                                    'paths': bsc.consent_paths(paths), 'conditionMode': CONDITION_MODES['unresolved']}
            o.update(score=None, scoreParts={}, supplierUnresolved=True)
            options.append(o)
            continue
        if economic is None:
            rank_rule, policy = rank_policy(tables.get('dec:rank-actions', []), cf)
        else:
            rank_rule, policy = {'rule':None}, economic['policy']
        o['rankingEvidence'] = {'rule':rank_rule['rule'], 'policy':policy, 'policy_sha256':(hashlib.sha256(json.dumps(policy,sort_keys=True,ensure_ascii=False).encode()).hexdigest() if economic else ranking.fingerprint(policy)),
            'gains':o['gains'], 'losses':o['losses'],
            'paths':bsc.consent_paths(paths),
            'conditionMode':CONDITION_MODES['tradeoff']}
        if economic is not None:
            o['economicComparison'] = economic
            o['forecast'] = []
            o['rankingEvidence'].update(method='source_total_cost', purchase_comparison_policy=economic['policy'],
                economicComparison=economic, conditionMode=CONDITION_MODES['cost'])
            o.update(score=-economic['total_cost'], scoreParts={'purchase_total_cost':-economic['total_cost']})
        else:
            o.update(score_option(o, base_facts, policy))
        options.append(o)
    compared = [o['economicComparison']['policy'] for o in options if o.get('economicComparison')]
    priced = [o for o in options if not o.get('supplierUnresolved')]
    if compared and (len(compared) != len(priced) or any(x != compared[0] for x in compared[1:])):
        raise ValueError('구매 후보마다 총비용을 비교하는 규정이 다르거나 없어 순위를 정할 수 없습니다 — 지식의 구매 절차가 같은 문서 규정을 쓰는지 확인하세요')
    lvl = lambda o: (o.get("approver") or {}).get("level") or 9
    options.sort(key=lambda o: (not o["feasible"], o["score"] is None, -(o["score"] or 0), lvl(o)))
    for i, o in enumerate(options):
        o["rank"] = i + 1
    same_orders(options)
    rec = next((o for o in options if o["feasible"]), None)
    rank_rule = next((r for r in tables.get('dec:rank-actions', []) if rec and r['rule']==rec['rankingEvidence']['rule']), None)
    if rank_rule is None and options:
        rank_rule = next((r for r in tables.get('dec:rank-actions', []) if r['rule']==options[0]['rankingEvidence']['rule']), None)
    return {"options": options, "recommended": rec["id"] if rec else None, "trace": trace,
            "evaluation_mode": evaluation_mode, "execution_checked": evaluation_mode == 'execution',
            "execution_notice": ('규칙으로 비교한 모의 순위입니다. 승인 · 실행할 수 있는 상태인지는 검사하지 않았습니다.' if evaluation_mode == 'rule_analysis'
                                 else '승인하면 실행할 수 있는지까지 검사한 결과입니다. 승인과 실행은 따로 합니다.'),
            "rankRule": dict(_cite(rank_rule), rankingPolicy=ranking.validate(rank_rule['rankingPolicy'])) if rank_rule else None,
            "explanation": explain(options, rec, base_facts,
                                   [t["rule"] for t in trace if t["decision"] == "dec:action-candidates" and t["fired"]])}


def same_orders(options: list[dict]) -> None:
    """2026-10-23 audit 8: two source procedures can bind to the very same real order — for the fan bearing (P-FAN-BRG,
    quotes sup:a 18만원 · 1일 and sup:b OEM) SOP-PUR-12 (lowest approved) and SOP-PUR-13 (fastest quote) both pick sup:a,
    so two cards carried the same supplier, quantity and total cost, told apart only by the rule's listing order. The cards
    stay (PR-07 gives them different steps: 전수 검사 요청 vs 긴급 통지), and each names the cards that are the same order."""
    orders: dict[tuple, list[dict]] = {}
    for o in options:
        e = o.get('economicComparison')
        if e:
            orders.setdefault((e['supplier'], e['quantity'], e['total_cost']), []).append(o)
    for same in orders.values():
        if len(same) > 1:
            for o in same:
                o['sameOrderAs'] = [{'id': x['id'], 'sopId': x.get('sopId')} for x in same if x is not o]


def _clause(text) -> str:
    """이어 붙일 문장 조각: 끝의 마침표를 떼어 「.;」 · 「..」가 생기지 않게 한다(검진 G1-18)."""
    return str(text or '').strip().rstrip('.')


def _names(xs: list[dict], n: int = 3) -> str:
    return ", ".join(f"{x['name']} {'↑' if x['dir'] == 1 else '↓'}" + (f" [{x['owner']}]" if x.get("owner") else "") for x in xs[:n])


def _excluded(options: list[dict]) -> str:
    """제외된 조치 후보와 그 까닭 — 같은 까닭은 한 번만 적는다(같은 규칙이 세 후보를 막으면 그 문장이 세 번 되풀이됐다)."""
    by_reason: dict[str, list[str]] = {}
    for o in options:
        by_reason.setdefault(_clause(o['violations'][0]['annotation']), []).append(f"'{o['name']}'")
    return "; ".join(f"{' · '.join(names)} — {reason}" for reason, names in by_reason.items())


_PRODUCTION = {'keep': '그대로 두는', 'reduce': '줄이는'}


def due_text(hours) -> str:
    """납기 한 마디: 남았으면 「납기까지 5시간 59분」, 지났으면 「납기가 2시간 5분 지났습니다」의 앞말. 남은 시간을 모르면 「납기까지 미확인」."""
    if isinstance(hours, (int, float)) and not isinstance(hours, bool) and hours < 0:
        return f"납기가 {hours_text(-hours)} 지남"
    return f"납기까지 {hours_text(hours)}" if hours is not None else "납기까지 남은 시간 미확인"


def hours_text(hours) -> str:
    """시간 길이(소수 시간)를 사람이 읽는 글로: 5.99 → 「5시간 59분」, 0.75 → 「45분」, 6 → 「6시간」(분에서 반올림). 화면의 값 칸(포털
    UI.hoursText)과 같은 꼴이라, 판단 설명의 「납기까지 …」가 승인 판의 「납기까지」 칸과 같은 글로 읽힌다. 숫자가 아니면 받은 값 그대로에 「시간」."""
    if isinstance(hours, bool) or not isinstance(hours, (int, float)):
        return f"{hours}시간"
    minutes = int(abs(hours) * 60 + 0.5)
    h, m = divmod(minutes, 60)
    return ("−" if hours < 0 and minutes else "") + (f"{h:,}시간" + (f" {m}분" if m else "") if h else f"{m}분")


def explain(options: list[dict], rec: dict | None, facts: dict, fired: list[str] | None = None) -> str:
    """판단 설명 한 문단(사람이 읽는 글 — 화면 용어: 조치 후보 · 권장). 결론 · 숫자 · 근거는 응답의 칸에도 그대로 있다: recommended,
    options[](rank · score · feasible · forecast · gains · losses · violations · precedent · scoreParts · economicComparison · production) —
    화면은 그 칸으로 짜고 이 글은 한 문단으로 보인다. 첫 문장이 결론이다."""
    subject = facts.get('purchase_part_name') or facts.get('purchase_part_no') if facts.get('purchase_part') else facts.get('failure_mode_name') or facts.get('failure_mode')
    if not options:
        if fired:
            # B7: the rule matched but outputs no skill yet (e.g. rule:cand-oil before the oil manual is ingested)
            return (f"{facts.get('failure_mode_name') or facts.get('failure_mode')} — 후보 선택 규칙 {', '.join(fired)}의 조건은 맞았지만 "
                    "그 규칙이 내놓는 조치 방법이 없습니다. 이 고장 유형의 조치 방법이 아직 지식에 없습니다(매뉴얼을 적재해 조치 방법을 고장 유형에 "
                    "연결하면 조치 후보가 됩니다).")
        return "이 고장 유형에 맞는 조치 후보가 없습니다(후보 선택 규칙의 조건이 맞지 않음)."
    head = f"{subject} — 조치 후보 {len(options)}개"
    if not rec:
        return head + " 모두 규정상 제외됐습니다: " + _excluded(options) + "."
    fc = next((x for x in rec["forecast"] if x["variable"] == "sv:ts1"), None)
    label = rec['name'] if str(rec['name']).startswith(str(rec['sopId'])) else f"{rec['sopId']} {rec['name']}"   # 변경안 이름은 절차 번호로 시작한다
    basis = (f"비교 총비용 {rec['economicComparison']['total_cost']:g}만 원" if rec.get('economicComparison')
             else f"점수 {rec['score']:g}")       # 구매 후보의 점수는 총비용의 음수다 — 「점수 -420.0」 대신 그 뜻으로
    quoted = f"'{label}'"
    parts = [f"{head} 가운데 {josa(quoted, '을')} 추천합니다({basis})."]
    if rec.get('economicComparison'):
        e=rec['economicComparison']
        parts.append(f"구매금액 {e['purchase_amount']:g} + 기대 불량비용 {e['expected_failure_cost']:g} + 전수 검사비용 {e['inspection_cost']:g} = 비교 총비용 {e['total_cost']:g}만 원입니다. 총비용이 낮은 안부터 순위를 매겼습니다.")
        told = set()
        for o in options:
            if o.get('sameOrderAs') and o['id'] not in told:
                group = [o['id']] + [x['id'] for x in o['sameOrderAs']]
                told.update(group)
                names = ' · '.join(str(x.get('sopId') or x['id']) for x in options if x['id'] in group)
                parts.append(f"{josa(names, '은')} 같은 공급사({o['economicComparison']['supplier']}) · 같은 수량 · 같은 총비용의 같은 발주입니다"
                             "(절차 단계만 다릅니다). 이 후보들의 순서는 총비용 차이가 아니라 승인 수준과 후보 규칙에 적힌 순서입니다.")
    if fc:
        parts.append(f"예측 유온은 {fc['value']:.1f} {fc['unit']}입니다" + ("(지금 정지한 설비)." if stops_now(rec.get('window')) else
                                                                     "(정비하기 전)." if undecided(rec.get('window')) else "."))
    if undecided(rec.get('window')):
        parts.append("원문에 설비를 세우는지, 언제 하는지가 없어 정비 시기는 정하지 않았습니다. 정비 담당자가 정합니다.")
    if rec["gains"]:
        parts.append("좋아지는 지표: " + _names(sorted(rec["gains"], key=lambda g: -g["weight"])) + ".")
    if rec["losses"]:
        parts.append("나빠지는 지표: " + _names(sorted(rec["losses"], key=lambda g: -g["weight"])) + ".")
    out = [o for o in options if not o["feasible"]]
    if out:
        parts.append("제외한 후보: " + _excluded(out) + ".")
    if rec["precedent"]:
        parts.append(f"같은 고장 유형에서 사람이 이 조치를 고른 선례는 {rec['precedent']['n']}건입니다({int(rec['precedent']['share'] * 100)} % — 지금 지식에 있는 선례만 셉니다. 승인해도 늘지 않습니다).")
    delivery = rec['scoreParts'].get('delivery', 0)
    if delivery:
        tier = f"{facts['order_customer_tier']} " if facts.get("order_customer_tier") else ""
        parts.append(f"납기: {tier}오더 {due_text(facts.get('order_due_h'))}, 늦으면 시간당 {facts.get('order_penalty_per_h')}만 원 — "
                     f"생산을 {_PRODUCTION.get(rec.get('production'), '멈추는')} 조치라 순위 점수에 {delivery:+g}점이 반영됐습니다.")
    if rec.get('uncounted'):
        parts.append("생산을 멈추는지 원문에 없는 조치라 납기는 점수에 넣지 않았습니다.")
    risky = [o for o in options if (o["scoreParts"].get("quality") or 0) < 0]
    if risky:
        parts.append(f"품질: 지난 근무 때 고온으로 기록된 출하 대기 로트 {facts.get('hot_lot_qty')}개(클레임 {facts.get('hot_lot_claim')}만 원)가 있어 "
                     + ", ".join(f"'{o['name']}'" for o in risky) + "의 순위 점수가 낮아졌습니다.")
    return " ".join(parts)
