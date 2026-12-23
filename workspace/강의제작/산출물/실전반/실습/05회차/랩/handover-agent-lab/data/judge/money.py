"""성과 계산 — 남은 후보마다 견줄 성과의 양을 세고, 환산값을 곱해 원으로 바꾼다. 미리 만들어 둔 코드 — 고치지 않는다.

산수만 한다. 무엇을 견줄지와 1단위에 몇 원으로 볼지는 같은 폴더의 compare_measures.csv가 정한다(환산값이 빈 성과는 원으로 바꾸지 않고 따로 보인다).
이 코드가 할 줄 아는 계산(계산 칸의 이름)과 그 계산이 세는 것:
- 못_만든_개수(개, 잃는 것): 부하를 낮추면 시간당 생산량 × (1 − 새 부하 ÷ 지금 부하) × 남은 시간. 개 단위로 반올림한다.
  설비를 세우는 조치(핀 세척 같은 정비)는 몇 시간 세우는지를 받지 않으므로 세지 않고 멈춘다 — 이 판단 기능은 유온부터 낮추는 완화 조치끼리 견준다.
- 인터록_여유(℃, 얻는 것 — 클수록 좋다): 유온 센서 한계(센서 테이블 sensors.csv의 TS1 상한) − 예상 유온.
  환산값을 적으면 잃는 돈에서 그만큼 뺀다.
환산값 칸에는 원 단위 수를 적거나, 시간당_생산량과 수를 + − × ÷ 와 괄호로 이은 계산식을 적는다(원 단위로 반올림한다).
"""
import ast
import csv
import operator
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}

# 계산 이름 → (단위, 잃는 것인가) — 얻는 것은 원으로 바꾸면 잃는 돈에서 뺀다
CALCS = {'못_만든_개수': ('개', True), '인터록_여유': ('℃', False)}


def rate(text, values):
    """환산값의 계산식 글 → 수. values의 이름과 수를 + − × ÷ 와 괄호로 이은 계산식만 받는다 — 계산할 수 없으면 ValueError(쉬운 말)."""
    expr = str(text).replace('÷', '/').replace('×', '*').replace('−', '-').replace(',', '')
    try:
        tree = ast.parse(expr.strip(), mode='eval')
    except SyntaxError:
        raise ValueError('수도 아니고, 쓸 수 있는 이름과 수를 + − × ÷ 로 이은 계산식도 아닙니다') from None

    def value(node):
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            left, right = value(node.left), value(node.right)
            if isinstance(node.op, ast.Div) and right == 0:
                raise ValueError('0으로 나누는 계산식입니다')
            return OPS[type(node.op)](left, right)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -value(node.operand)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.Name):
            if node.id not in values:
                raise ValueError(f'환산값 계산식에 쓸 수 없는 이름입니다: 「{node.id}」 — 쓸 수 있는 이름: {", ".join(values)}')
            return values[node.id]
        raise ValueError('수도 아니고, 쓸 수 있는 이름과 수를 + − × ÷ 로 이은 계산식도 아닙니다')
    return value(tree.body)


def interlock(code):
    with open(Path(__file__).resolve().parent / 'sensors.csv', encoding='utf-8-sig', newline='') as f:
        for r in csv.DictReader(f):
            if r['설비코드'] == code and r['태그'] == 'TS1':
                return float(r['한계'])
    raise ValueError(f'센서 테이블(data/plant/sensors.csv)에 {code}의 유온 센서(TS1) 한계가 없습니다')


def unmade(sop, case, settings, values):
    s = settings[sop]
    if s['설비_정지'] == '예':
        raise ValueError('설비를 세우는 조치는 몇 시간 세우는지를 받지 않아 견주지 않습니다 — 완화 조치만 넣습니다')
    now = case['지금_설정']['펌프_부하']
    load = now if s['펌프_부하'] == '그대로' else float(s['펌프_부하'])
    return values['시간당_생산량'] * (1 - load / now) * case['야간_정비까지_시간']


def unit(calc):
    return CALCS[calc][0]


def loss(calc):
    return CALCS[calc][1]


def amount(calc, sop, case, settings, values, forecast):
    if calc == '못_만든_개수':
        return round(unmade(sop, case, settings, values))
    if calc == '인터록_여유':
        return round(interlock(case['설비코드']) - forecast[sop], 1)
    raise KeyError(calc)
