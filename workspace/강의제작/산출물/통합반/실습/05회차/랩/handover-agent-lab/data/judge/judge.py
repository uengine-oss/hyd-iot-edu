"""판단 기능 — 조치 하나를 결정표로 판정한다. 3회차에 Codex와 함께 채운 것이고, 이 폴더의 decide.py가 조치마다 부른다. 고치지 않는다.

받는 것(decide.py가 넘긴다)
- sop: 판정할 조치의 SOP 번호
- facts: 이 조치를 판정할 때 쓰는 입력 값 {입력 이름: 값} — 조치(SOP 번호) · 운전_모드 · 조치_종류 · 팬100_연속_시간 · 예상_유온.
  모르는 값은 들어 있지 않다.
- decisions: 결정 목록 — decisions.csv의 줄 [{'결정', '물음', '입력_데이터', '여러_규칙이_맞을_때', 'policy'}]
  policy는 여러_규칙이_맞을_때에 적힌 Hit Policy를 읽은 값으로 'Unique' · 'Priority' · 'Collect' 가운데 하나다.
- rules: 규칙 목록 — rules.csv의 줄 [{'결정', '규칙', '조건', '판정', '감점액', '근거_문장', 'tests'}]
  감점액은 수다(원 단위, 감점 규칙이 아니면 0).
  tests는 조건을 [(입력 이름, 연산자, 값)]으로 읽어 둔 것이고, 모두 맞아야 그 규칙이 맞는다.
  글자 입력(조치 · 운전_모드 · 조치_종류)의 값은 고를 수 있는 값의 튜플이다 — = 는 facts의 값이 그 가운데 하나면, != 는 어느 것도 아니면 맞는다.
  수 입력(팬100_연속_시간 · 예상_유온)의 값은 수이고 연산자는 = != < <= > >= 가운데 하나다. 「입력 = -」(무엇이든 상관없음)는 tests에 들어 있지 않다.
  예: 조건 「조치_종류 = 원격 조치; 예상_유온 >= 60」의 tests는 [('조치_종류', '=', ('원격 조치',)), ('예상_유온', '>=', 60.0)]이다.

내는 것: 판정 하나를 담은 dict 하나(결정이 여럿이어도 조치 하나에 dict 하나) —
{'판정': 허용 · 제외 · 감점 · 판정할 수 없음 가운데 하나(그 글자 그대로), '감점액': 원 단위 수(판정이 감점이면 맞은 감점 규칙의 감점액을 더한 수, 아니면 0),
 '맞은_규칙': ['결정 이름 규칙 번호', …], '근거_문장': [맞은 규칙의 근거 문장, … — 맞은_규칙과 같은 차례 · 같은 개수], '까닭': 한 줄}
"""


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
