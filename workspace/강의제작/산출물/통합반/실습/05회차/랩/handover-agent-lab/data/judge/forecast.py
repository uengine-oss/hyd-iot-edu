"""예상 유온 — 조치마다 그 설정을 그대로 두면 유온이 어디까지 가는지(평형 유온) 계산한다. 미리 만들어 둔 코드 — 고치지 않는다.

이 공장 설비 모델의 식을 그대로 쓴다.
    평형 유온 = 주변 온도 + 발열 ÷ 냉각
    발열 = (펌프 부하 / 100)²
    냉각 = 0.005 + 0.05036 × (팬 속도 / 100) × 쿨러 상태      (쿨러 상태: 1이 깨끗한 쿨러, 작을수록 막힘)
설비를 세우면 펌프가 돌지 않아 발열이 없으므로 유온은 주변 온도로 식는다. 몇 분 뒤의 값은 계산하지 않는다 — 설정을 바꾸지 않고 두면 결국 닿는 값이다.
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SETTINGS = Path(__file__).resolve().parent / 'action_settings.csv'
K_HEAT = 1.0
K_BASE = 0.005
K_COOL = 0.05036


def steady(load_pct, fan_pct, health, t_amb, running=True):
    if not running:
        return t_amb
    return t_amb + K_HEAT * (load_pct / 100) ** 2 / (K_BASE + K_COOL * (fan_pct / 100) * health)


def settings():
    """같은 폴더의 action_settings.csv → {SOP 번호: {'팬_속도', '펌프_부하', '설비_정지', '근거_문장'}} — 「그대로」는 지금 설정을 그대로 둔다는 뜻."""
    with open(SETTINGS, encoding='utf-8-sig', newline='') as f:
        return {r['조치']: r for r in csv.DictReader(f)}


def forecast(case):
    """경보 상황 하나 → ({SOP 번호: 예상 유온 ℃}, 지금 설정 그대로 둘 때의 평형 유온)."""
    now = case['지금_설정']
    health, t_amb = case['쿨러_상태'], case['주변_온도']
    keep = lambda value, current: current if value == '그대로' else float(value)
    out = {}
    for sop, s in settings().items():
        out[sop] = round(steady(keep(s['펌프_부하'], now['펌프_부하']), keep(s['팬_속도'], now['팬_속도']), health, t_amb,
                                running=s['설비_정지'] != '예'), 1)
    return out, round(steady(now['펌프_부하'], now['팬_속도'], health, t_amb), 1)
