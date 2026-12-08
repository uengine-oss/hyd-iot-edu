"""성과 셈 — 남은 후보마다 견줄 성과의 양을 세고, 환산값을 곱해 원으로 바꾼다. 미리 만들어 둔 코드 — 고치지 않는다.

산수만 한다. 무엇을 견줄지와 1단위에 몇 원으로 볼지는 app/features/compare_measures.csv가 정한다(환산값이 빈 성과는 원으로 바꾸지 않고 따로 보인다).
이 코드가 셀 줄 아는 성과(셈 칸의 이름):
- 못_만든_개수(개): 부하를 낮추면 야간 정비 시간까지 시간당 생산량 × (1 − 새 부하 ÷ 지금 부하) × 남은 시간, 설비를 세우면 시간당 생산량 × 세우는 시간
- 인터록_여유(℃): 유온 센서 한계(설비 자료 sensors.csv의 TS1 상한) − 예상 유온
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def business():
    with open(ROOT / 'data' / 'business_values.csv', encoding='utf-8-sig', newline='') as f:
        return {r['항목']: float(r['값']) for r in csv.DictReader(f)}


def interlock(code):
    with open(ROOT / 'data' / 'plant' / 'sensors.csv', encoding='utf-8-sig', newline='') as f:
        for r in csv.DictReader(f):
            if r['설비코드'] == code and r['태그'] == 'TS1':
                return float(r['한계'])
    raise ValueError(f'설비 자료 sensors.csv에 {code}의 유온 센서(TS1) 한계가 없습니다')


def unmade(sop, case, settings, values):
    s = settings[sop]
    if s['설비_정지'] == '예':
        return values['시간당_생산량'] * values['핀_세척_정지_시간']
    now = case['지금_설정']['펌프_부하']
    load = now if s['펌프_부하'] == '그대로' else float(s['펌프_부하'])
    return values['시간당_생산량'] * (1 - load / now) * case['야간_정비까지_시간']


CALCS = {'못_만든_개수': '개', '인터록_여유': '℃'}


def amount(calc, sop, case, settings, values, forecast):
    if calc == '못_만든_개수':
        return round(unmade(sop, case, settings, values))
    if calc == '인터록_여유':
        return round(interlock(case['설비코드']) - forecast[sop], 1)
    raise KeyError(calc)
