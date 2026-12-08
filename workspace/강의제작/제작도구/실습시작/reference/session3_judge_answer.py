"""강사 참조 — 3회차 06 판정 기능의 강사 판과 견줄 성과 표. 학생 폴더에 넣지 않는다(코딩랩 K-4).

JUDGE는 app/features/judge.py 자리에 그대로 넣는 글이고, MEASURES는 compare_measures.csv의 줄이다.
다른 맞는 판(ALT_JUDGE)은 같은 뜻을 다른 짜임으로 쓴 것 — 제공 코드가 판이 달라도 같은 판정을 보이는지 시험 ①에 쓴다.
"""

JUDGE = '''"""판정 기능 — 조치 하나를 결정표로 판정한다(강사 판)."""
OPS = {'=': lambda a, b: a == b, '!=': lambda a, b: a != b, '<': lambda a, b: a < b,
       '<=': lambda a, b: a <= b, '>': lambda a, b: a > b, '>=': lambda a, b: a >= b}


def judge(sop, facts, decisions, rules):
    excluded, penalties, allowed, unknown = [], [], [], []
    for d in decisions:
        mine = [r for r in rules if r['결정'] == d['결정'] and (not r['대상'] or sop in [x.strip() for x in r['대상'].split('|')])]
        matched = []
        for r in mine:
            missing = [name for name, _, _ in r['tests'] if name not in facts]
            if missing:
                unknown.append(f"{d['결정']} {r['규칙']}({', '.join(missing)})")
                continue
            if all(OPS[op](facts[name], value) for name, op, value in r['tests']):
                matched.append(r)
        policy = d['여러_규칙이_맞을_때'].split('(')[0].strip().lower()
        if policy == 'priority':
            chosen = [r for r in matched if r['판정'] == '제외'][:1] or matched[:1]
            if d['결정'] == '지금 해도 되나' and not chosen:
                return {'판정': '판정할 수 없음', '감점액': 0, '맞은_규칙': [], '근거_문장': [],
                        '까닭': '모르는 값이 있어 판정하지 않았다: ' + ', '.join(unknown) if unknown else f"「{d['결정']}」에 맞는 규칙이 없다"}
        else:
            chosen = matched
        for r in chosen:
            {'제외': excluded, '감점': penalties, '허용': allowed}[r['판정']].append(r)
    if unknown and not excluded:
        return {'판정': '판정할 수 없음', '감점액': 0, '맞은_규칙': [], '근거_문장': [], '까닭': '모르는 값이 있어 판정하지 않았다: ' + ', '.join(unknown)}
    hit = excluded or penalties + allowed
    names = [f"{r['결정']} {r['규칙']}" for r in hit]
    sources = [r['근거_문장'] for r in hit]
    if excluded:
        return {'판정': '제외', '감점액': 0, '맞은_규칙': names, '근거_문장': sources, '까닭': '안 된다는 규칙이 맞았다'}
    amount = sum(float(r['감점액'] or 0) for r in penalties)
    if penalties:
        return {'판정': '감점', '감점액': amount, '맞은_규칙': names, '근거_문장': sources, '까닭': '해도 되지만 손해를 안고 한다'}
    return {'판정': '허용', '감점액': 0, '맞은_규칙': names, '근거_문장': sources, '까닭': '해도 된다는 규칙이 맞았다'}
'''

ALT_JUDGE = '''"""판정 기능 — 다른 맞는 판(규칙마다 맞음 · 안 맞음 · 모름을 먼저 매기고, 판정의 무게 차례로 고른다)."""
import operator

COMPARE = {'=': operator.eq, '!=': operator.ne, '<': operator.lt, '<=': operator.le, '>': operator.gt, '>=': operator.ge}
WEIGHT = {'제외': 0, '감점': 1, '허용': 2}


def check(rule, facts):
    """규칙 하나가 facts에 맞나 — True · False, 모르는 입력이 있으면 그 이름 목록."""
    names = [name for name, _, _ in rule['tests'] if name not in facts]
    if names:
        return names
    return all(COMPARE[op](facts[name], value) for name, op, value in rule['tests'])


def judge(sop, facts, decisions, rules):
    picked, missing = [], []
    for decision in decisions:
        targets = lambda r: not r['대상'] or sop in [x.strip() for x in r['대상'].split('|')]
        hits = []
        for rule in [r for r in rules if r['결정'] == decision['결정'] and targets(r)]:
            got = check(rule, facts)
            if isinstance(got, list):
                missing.append(f"{rule['결정']} {rule['규칙']}: {', '.join(got)}")
            elif got:
                hits.append(rule)
        if decision['여러_규칙이_맞을_때'].lower().startswith('priority'):
            hits = sorted(hits, key=lambda r: WEIGHT[r['판정']])[:1]
            if not hits and decision['결정'] == '지금 해도 되나':
                why = ('모르는 값이 있어 판정하지 않았다: ' + ' / '.join(missing)) if missing else '「지금 해도 되나」에 맞는 규칙이 없다'
                return {'판정': '판정할 수 없음', '감점액': 0, '맞은_규칙': [], '근거_문장': [], '까닭': why}
        picked += hits
    verdicts = {r['판정'] for r in picked}
    if '제외' in verdicts:
        picked = [r for r in picked if r['판정'] == '제외']
        verdict, why = '제외', '안 된다는 규칙이 맞았다'
    elif missing:
        return {'판정': '판정할 수 없음', '감점액': 0, '맞은_규칙': [], '근거_문장': [], '까닭': '모르는 값이 있어 판정하지 않았다: ' + ' / '.join(missing)}
    elif '감점' in verdicts:
        verdict, why = '감점', '해도 되지만 손해를 안고 한다'
    else:
        verdict, why = '허용', '해도 된다는 규칙이 맞았다'
    amount = sum(float(r['감점액'] or 0) for r in picked if r['판정'] == '감점')
    return {'판정': verdict, '감점액': amount, '맞은_규칙': [f"{r['결정']} {r['규칙']}" for r in picked],
            '근거_문장': [r['근거_문장'] for r in picked], '까닭': why}
'''

# 다른 맞는 05 표(학생이 자기 05 결과로 바꿔 넣는 경우): 결정 차례를 바꾸고(불리한 점을 먼저), 「원격 자동이 아니면 제외」를
# 운전 모드마다 두 줄로 나눈 판. 판정 기능은 결정의 차례나 줄 나눔에 기대지 않아야 하므로 정답 상황 여섯이 강사 표와 같은 판정이어야 한다.
ALT_DECISIONS = [
    ('불리한 점', '해도 되는 조치 가운데 손해를 안고 해야 하는 것은?', '팬100_연속_시간', 'Collect(맞는 것 모두)'),
    ('지금 해도 되나', '이 조치를 지금 운전 모드에서 해도 되는가?', '운전_모드|조치_종류', 'Priority(제외 먼저)'),
]
ALT_RULE2_SPLIT = [
    ('지금 해도 되나', '2', '운전_모드 = 원격 수동; 조치_종류 = 원격 조치', '', '제외', '', '원격 조치(SOP-COOL-11~13)는 REMOTE_AUTO가 아닐 때 쓰지 않는다.'),
    ('지금 해도 되나', '5', '운전_모드 = 현장 제어; 조치_종류 = 원격 조치', '', '제외', '', '원격 조치(SOP-COOL-11~13)는 REMOTE_AUTO가 아닐 때 쓰지 않는다.'),
]

INTERLOCK_RULE = ('지금 해도 되나', '4', '예상_유온 >= 65', '', '제외', '',
                  '이 상태로 두면 인터록 65 ℃에서 설비가 서고, 고온 운전은 씰과 작동유 수명을 줄인다.')

MEASURES = [
    ('생산 차질', '내부 프로세스', '못_만든_개수', '1667', '원/개', '한 개를 못 만들면 그 개의 생산 가치를 잃는다 — 시간당 생산 가치 50만 원 ÷ 시간당 생산량 300개'),
    ('인터록 여유', '내부 프로세스', '인터록_여유', '', '℃', '인터록 한계까지의 거리는 안전이라 돈과 맞바꾸지 않고 따로 본다'),
]
