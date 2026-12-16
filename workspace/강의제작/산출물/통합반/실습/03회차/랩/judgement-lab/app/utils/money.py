"""성과 계산 — 남은 후보마다 견줄 성과의 양을 세고, 환산값을 곱해 원으로 바꾼다. 미리 만들어 둔 코드 — 고치지 않는다.

산수만 한다. 무엇을 견줄지와 1단위에 몇 원으로 볼지는 app/features/compare_measures.csv가 정한다(환산값이 빈 성과는 원으로 바꾸지 않고 따로 보인다).
이 코드가 할 줄 아는 계산(계산 칸의 이름)과 그 계산이 세는 것:
- 못_만든_개수(개, 잃는 것): 부하를 낮추면 야간 정비 시간까지 시간당 생산량 × (1 − 새 부하 ÷ 지금 부하) × 남은 시간, 설비를 세우면 시간당 생산량 × 세우는 시간.
  개수는 개 단위로 반올림한다.
- 설비_복구_시간(시간, 잃는 것): 설비를 세우는 조치면 세워 두는 시간(업무 값의 핀_세척_정지_시간), 아니면 0
- 정비_작업비(원, 잃는 것): 업무 값의 핀_세척_작업비 — 완화 조치를 골라도 원인(핀 오염)은 남아 쿨러 핀 세척을 정비 요청으로 하므로 어느 후보에나 센다
- 인터록_여유(℃, 얻는 것 — 클수록 좋다): 유온 센서 한계(센서 테이블 sensors.csv의 TS1 상한) − 예상 유온.
  환산값을 적으면 잃는 돈에서 그만큼 뺀다.
환산값 칸에는 원 단위 수를 적거나, 업무 값(business_values.csv)의 항목 이름과 수를 + − × ÷ 와 괄호로 이은 계산식을 적는다
(계산식은 판단하는 경보의 업무 값으로 계산해 원 단위로 반올림한다).
"""
import ast
import csv
import operator
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}

# 계산 이름 → (단위, 잃는 것인가) — 얻는 것은 원으로 바꾸면 잃는 돈에서 뺀다
CALCS = {'못_만든_개수': ('개', True), '설비_복구_시간': ('시간', True), '정비_작업비': ('원', True), '인터록_여유': ('℃', False)}


def business(folder=None):
    """업무 값 {항목: 값} — folder는 경보 상황과 업무 값이 든 폴더(없으면 data/)."""
    with open((folder or ROOT / 'data') / 'business_values.csv', encoding='utf-8-sig', newline='') as f:
        return {r['항목']: float(r['값']) for r in csv.DictReader(f)}


def rate(text, values):
    """환산값의 계산식 글 → 수. 업무 값 이름과 수를 + − × ÷ 와 괄호로 이은 계산식만 받는다 — 계산할 수 없으면 ValueError(쉬운 말)."""
    expr = str(text).replace('÷', '/').replace('×', '*').replace('−', '-').replace(',', '')
    try:
        tree = ast.parse(expr.strip(), mode='eval')
    except SyntaxError:
        raise ValueError('수도 아니고, 업무 값 이름과 수를 + − × ÷ 로 이은 계산식도 아닙니다') from None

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
                raise ValueError(f'업무 값(business_values.csv)에 없는 항목 이름입니다: 「{node.id}」 — 있는 항목: {", ".join(values)}')
            return values[node.id]
        raise ValueError('수도 아니고, 업무 값 이름과 수를 + − × ÷ 로 이은 계산식도 아닙니다')
    return value(tree.body)


def interlock(code):
    with open(ROOT / 'data' / 'plant' / 'sensors.csv', encoding='utf-8-sig', newline='') as f:
        for r in csv.DictReader(f):
            if r['설비코드'] == code and r['태그'] == 'TS1':
                return float(r['한계'])
    raise ValueError(f'센서 테이블(data/plant/sensors.csv)에 {code}의 유온 센서(TS1) 한계가 없습니다')


def unmade(sop, case, settings, values):
    s = settings[sop]
    if s['설비_정지'] == '예':
        return values['시간당_생산량'] * values['핀_세척_정지_시간']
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
    if calc == '설비_복구_시간':
        return values['핀_세척_정지_시간'] if settings[sop]['설비_정지'] == '예' else 0
    if calc == '정비_작업비':
        return values['핀_세척_작업비']
    if calc == '인터록_여유':
        return round(interlock(case['설비코드']) - forecast[sop], 1)
    raise KeyError(calc)
