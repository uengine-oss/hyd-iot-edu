"""강사 참조 — 3회차 06 판단 기능의 강사 판과 견줄 성과 표. 학생 폴더에 넣지 않는다(코딩랩 K-4).

JUDGE는 app/features/judge.py 자리에 그대로 넣는 글이고, MEASURES는 compare_measures.csv의 줄이다(NEXT_MEASURES는 실전반 끝 단계에서 환산값을 업무 값의 계산식으로 바꾼 줄).
다른 맞는 판(ALT_JUDGE)은 같은 뜻을 다른 짜임으로 쓴 것 — 제공 코드가 판이 달라도 같은 판정을 보이는지 시험 ①에 쓴다.
규칙의 tests에서 글자 입력(운전_모드 · 조치 · 조치_종류)의 값은 튜플이다 — = 는 그 가운데 하나면, != 는 어느 것도 아니면 맞는다.
"""

JUDGE = '''"""판단 기능 — 조치 하나를 결정표로 판정한다(강사 판)."""


def holds(op, actual, value):
    """조건 하나 — 글자 입력의 값은 튜플(그 가운데 하나면 = 가 맞는다), 수 입력은 수."""
    if isinstance(value, tuple):
        return actual in value if op == '=' else actual not in value
    return {'=': lambda: actual == value, '!=': lambda: actual != value, '<': lambda: actual < value,
            '<=': lambda: actual <= value, '>': lambda: actual > value, '>=': lambda: actual >= value}[op]()


RANK = {'제외': 0, '감점': 1, '허용': 2}      # Priority의 순위 — 빈 표 머리 줄과 같다


def judge(sop, facts, decisions, rules):
    picked, unknown, gaps = [], [], []
    for d in decisions:
        matched = []
        for r in [r for r in rules if r['결정'] == d['결정']]:
            if not all(holds(op, facts[name], value) for name, op, value in r['tests'] if name in facts):
                continue      # 아는 값으로 이미 어긋난 규칙은 모르는 값이 있어도 안 맞는다
            missing = [name for name, _, _ in r['tests'] if name not in facts]
            if missing:
                unknown.append(f"{d['결정']} {r['규칙']}({', '.join(missing)})")
                continue
            matched.append(r)
        if d['policy'] == 'Unique' and len(matched) > 1:
            gaps.append(f"「{d['결정']}」은 Unique인데 규칙이 {len(matched)}개 맞았다")
            continue
        if d['policy'] == 'Priority':
            matched = sorted(matched, key=lambda r: RANK[r['판정']])[:1]
        if d['policy'] != 'Collect' and not matched:      # 답을 하나 내는 결정에 맞는 규칙이 없다 — 누락
            gaps.append(f"「{d['결정']}」에 맞는 규칙이 없다")
        picked += matched
    excluded = [r for r in picked if r['판정'] == '제외']
    if excluded:
        return {'판정': '제외', '감점액': 0, '맞은_규칙': [f"{r['결정']} {r['규칙']}" for r in excluded],
                '근거_문장': [r['근거_문장'] for r in excluded], '까닭': '안 된다는 규칙이 맞았다'}
    if unknown or gaps:
        why = ('모르는 값이 있어 판정하지 않았다: ' + ', '.join(unknown)) if unknown else ' · '.join(gaps)
        return {'판정': '판정할 수 없음', '감점액': 0, '맞은_규칙': [], '근거_문장': [], '까닭': why}
    names = [f"{r['결정']} {r['규칙']}" for r in picked]
    sources = [r['근거_문장'] for r in picked]
    amount = sum(r['감점액'] for r in picked if r['판정'] == '감점')
    if amount:
        return {'판정': '감점', '감점액': amount, '맞은_규칙': names, '근거_문장': sources, '까닭': '해도 되지만 손해를 안고 한다'}
    return {'판정': '허용', '감점액': 0, '맞은_규칙': names, '근거_문장': sources, '까닭': '해도 된다는 규칙이 맞았다'}
'''

ALT_JUDGE = '''"""판단 기능 — 다른 맞는 판(규칙마다 맞음 · 안 맞음 · 모름을 먼저 매기고, 판정의 무게 차례로 고른다)."""
import operator

COMPARE = {'=': operator.eq, '!=': operator.ne, '<': operator.lt, '<=': operator.le, '>': operator.gt, '>=': operator.ge}
WEIGHT = {'제외': 0, '감점': 1, '허용': 2}


def check(rule, facts):
    """규칙 하나가 facts에 맞나 — True · False, 아는 값으로는 어긋나지 않았는데 모르는 입력이 있으면 그 이름 목록."""
    for name, op, value in rule['tests']:
        if name not in facts:
            continue
        ok = (facts[name] in value) == (op == '=') if isinstance(value, tuple) else COMPARE[op](facts[name], value)
        if not ok:
            return False
    names = [name for name, _, _ in rule['tests'] if name not in facts]
    return names or True


def judge(sop, facts, decisions, rules):
    picked, missing, gaps = [], [], []
    for decision in decisions:
        hits = []
        for rule in [r for r in rules if r['결정'] == decision['결정']]:
            got = check(rule, facts)
            if isinstance(got, list):
                missing.append(f"{rule['결정']} {rule['규칙']}: {', '.join(got)}")
            elif got:
                hits.append(rule)
        if decision['policy'] == 'Unique' and len(hits) > 1:
            gaps.append(f"「{decision['결정']}」은 Unique인데 규칙이 둘 넘게 맞았다")
            hits = []
        elif decision['policy'] == 'Priority':
            hits = sorted(hits, key=lambda r: WEIGHT[r['판정']])[:1]
        if not hits and decision['policy'] != 'Collect':
            gaps.append(f"「{decision['결정']}」에 맞는 규칙이 없다")
        picked += hits
    verdicts = {r['판정'] for r in picked}
    if '제외' in verdicts:
        picked = [r for r in picked if r['판정'] == '제외']
        verdict, why = '제외', '안 된다는 규칙이 맞았다'
    elif missing or gaps:
        why = ('모르는 값이 있어 판정하지 않았다: ' + ' / '.join(missing)) if missing else ' · '.join(gaps)
        return {'판정': '판정할 수 없음', '감점액': 0, '맞은_규칙': [], '근거_문장': [], '까닭': why}
    elif '감점' in verdicts:
        verdict, why = '감점', '해도 되지만 손해를 안고 한다'
    else:
        verdict, why = '허용', '해도 된다는 규칙이 맞았다'
    amount = sum(r['감점액'] for r in picked if r['판정'] == '감점')
    return {'판정': verdict, '감점액': amount, '맞은_규칙': [f"{r['결정']} {r['규칙']}" for r in picked],
            '근거_문장': [r['근거_문장'] for r in picked], '까닭': why}
'''

# 가이드 부탁 그대로 시험(v15c 통합반 06)에서 Codex가 만든 판 — 판정할 수 없음에도 맞은 규칙을 함께 낸다.
# v18에서 판단 기능이 받는 결정 줄에 읽은 Hit Policy(policy)가 들어오고 「맞는 규칙이 없을 때」를 결정 이름이 아니라 Hit Policy로 가르게 되어, 그 두 자리만 새 계약대로 고쳤다.
# 강사 판 · 다른 판은 판정할 수 없음이면 맞은 규칙을 비워, 결과 화면이 이 꼴에서 까닭을 숨겨도 시험이 잡지 못했다.
CODEX_JUDGE = '''"""판단 기능 — 다른 맞는 판(Codex가 만든 꼴: 모르는 값이 든 규칙을 따로 모으고, 판정할 수 없음에도 맞은 규칙을 낸다)."""


def judge(sop, facts, decisions, rules):
    # 조건을 평가할 수 없는 규칙도 기록한다. 다른 조건이 이미 거짓이면
    # 그 규칙은 맞을 수 없으므로, 거짓이 판단 불가보다 우선한다.
    matched_by_decision = {}
    unknowns = []
    rank = {'제외': 0, '감점': 1, '허용': 2}

    for decision in decisions:
        name = decision.get('결정', '')
        policy = decision.get('policy')
        decision_rules = []
        for rule in rules:
            if rule.get('결정') != name:
                continue
            tests = rule.get('tests', ())
            failed = False
            missing = []
            for input_name, op, expected in tests:
                if input_name not in facts or facts[input_name] is None:
                    if input_name not in missing:
                        missing.append(input_name)
                    continue
                actual = facts[input_name]
                if isinstance(expected, tuple):
                    values = expected
                    ok = actual in values if op == '=' else actual not in values
                else:
                    try:
                        left, right = float(actual), float(expected)
                    except (TypeError, ValueError):
                        failed = True
                        break
                    ok = {'=': left == right, '!=': left != right,
                          '<': left < right, '<=': left <= right,
                          '>': left > right, '>=': left >= right}.get(op, False)
                if not ok:
                    failed = True
                    break
            if failed:
                continue
            if missing:
                unknowns.append(f"{name} {rule.get('규칙', '')}번 규칙: {', '.join(missing)} 값을 몰라 맞는지 판단할 수 없습니다")
                continue
            decision_rules.append(rule)

        if policy == 'Priority' and decision_rules:
            winner = min(decision_rules, key=lambda r: rank.get(r.get('판정'), 99))
            decision_rules = [winner]
        elif policy == 'Unique' and len(decision_rules) > 1:
            unknowns.append(f'{name}: Unique 결정에 맞는 규칙이 {len(decision_rules)}개입니다')
            decision_rules = []
        matched_by_decision[name] = decision_rules

    selected = [r for group in matched_by_decision.values() for r in group]
    excluded = [r for r in selected if r.get('판정') == '제외']
    penalties = [r for r in selected if r.get('판정') == '감점']
    no_permission_hit = [d.get('결정') for d in decisions
                         if d.get('policy') != 'Collect' and not matched_by_decision.get(d.get('결정'))]

    if excluded:
        verdict = '제외'
    elif unknowns or no_permission_hit:
        verdict = '판정할 수 없음'
    elif penalties:
        verdict = '감점'
    else:
        verdict = '허용'

    amount = sum(float(r.get('감점액') or 0) for r in penalties) if verdict == '감점' else 0
    names = [f"{r.get('결정', '')} {r.get('규칙', '')}".strip() for r in selected]
    evidence = [r.get('근거_문장', '') for r in selected]
    if excluded:
        reason = '제외 규칙이 맞아 제외합니다.'
    elif unknowns:
        reason = ' '.join(unknowns)
    elif no_permission_hit:
        reason = f"「{'」 · 「'.join(no_permission_hit)}」에서 맞는 규칙이 없어 안전을 위해 판정할 수 없습니다."
    elif penalties:
        reason = f'감점 규칙이 맞아 감점액 {amount:g}원을 적용합니다.'
    else:
        reason = '맞는 제외·감점 규칙이 없어 허용합니다.'
    return {'판정': verdict, '감점액': amount, '맞은_규칙': names,
            '근거_문장': evidence, '까닭': reason}
'''

REMOTE_RULE = '원격 조치(SOP-COOL-11~13)는 REMOTE_AUTO가 아닐 때 쓰지 않는다.'
INTERLOCK = '이 상태로 두면 인터록 65 ℃에서 설비가 서고, 고온 운전은 씰과 작동유 수명을 줄인다.'

# 다른 맞는 05 표(학생이 자기 05 결과로 바꿔 넣는 경우): 결정 차례를 바꾸고(불리한 점은 없나를 먼저), 「원격 자동이 아니면 제외」를
# 운전 모드마다 두 줄로 나눈 판. 판단 기능은 결정의 차례나 줄 나눔에 기대지 않아야 하므로 맞는 답 여섯이 강사 표와 같은 판정이어야 한다.
ALT_DECISIONS = [
    ('불리한 점은 없나', '해도 되는 조치 가운데 손해를 안고 해야 하는 것은?', '조치|팬100_연속_시간', 'Collect(맞는 것 모두)'),
    ('지금 해도 되나', '이 조치를 지금 해도 되는가?', '운전_모드|조치_종류', 'Priority(제외 먼저)'),
]
ALT_RULE2_SPLIT = [
    ('지금 해도 되나', '2', '운전_모드 = 원격 수동; 조치_종류 = 원격 조치', '제외', '', REMOTE_RULE),
    ('지금 해도 되나', '5', '운전_모드 = 현장 제어; 조치_종류 = 원격 조치', '제외', '', REMOTE_RULE),
]

INTERLOCK_RULE = ('지금 해도 되나', '4', '예상_유온 >= 65', '제외', '', INTERLOCK)
# 인터록 규칙을 더하기 전에 먼저 적는 맞는 답 — 예상 유온 칸(1~6은 인터록과 먼 FAR ℃)과 7번
INTERLOCK_CASE = ('7', '팬을 30시간째 최대로 돌린 채 팬 최대 운전과 부하 80 %, 예상 유온 67 ℃', '원격 자동', 'SOP-COOL-12 팬 최대 운전과 부하 80 %',
                  '30', '제외', '', INTERLOCK, '67')
FAR = '50'
# 값을 모를 때 — 학생이 정한 「모르면 판정하지 않음」이 도는지 보는 맞는 답
UNKNOWN_CASE = ('8', '팬을 30시간째 최대로 돌린 채 팬 최대 운전과 부하 80 %, 예상 유온을 모름', '원격 자동', 'SOP-COOL-12 팬 최대 운전과 부하 80 %',
                '30', '판정할 수 없음', '', '', '')

MEASURES = [
    ('생산 차질', '내부 프로세스', '못_만든_개수', '1667', '한 개를 못 만들면 그 개의 생산 가치를 잃는다 — 시간당 생산 가치 50만 원 ÷ 시간당 생산량 300개'),
    ('안전(인터록 여유)', '내부 프로세스', '인터록_여유', '',
     '넘으면 안 되는 인터록 선은 판단 규칙으로 이미 걸렀고, 남은 여유는 ℃당 몇 원으로 칠 근거가 없어 원으로 바꾸지 않고 따로 본다'),
]

# 실전반 끝 단계(코딩랩 K-10) — 2호기 경보에도 맞게 환산값을 업무 값의 계산식으로 바꾼 표. 다른 줄은 그대로다(NEXT_FIX).
NEXT_RATE = '시간당_생산_가치 ÷ 시간당_생산량'
NEXT_MEASURES = [
    ('생산 차질', '내부 프로세스', '못_만든_개수', NEXT_RATE,
     '한 개를 못 만들면 그 개의 생산 가치를 잃는다 — 그 설비의 시간당 생산 가치 ÷ 시간당 생산량, 설비마다 그 설비의 업무 값으로 계산한다'),
    MEASURES[1],
]
