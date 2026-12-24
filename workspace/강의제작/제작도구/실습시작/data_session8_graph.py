"""8회차 실습의 지식과 업무 자료 — 설비 스무 대의 그래프, 펌프 · 팬 지식, 정비 표준 작업 표, 납기 기록, 정비팀이 적은 기록.

build_session8_night.py가 부른다. 바탕은 5회차 그래프(data_session5_agent.graph — 설비 · 구성 요소 · 센서 · HM-8 쿨러 지식)이고, 여기서 더하는 것은 셋이다.
- 설비: 8호기(2회차 실전반과 같은 정의)와 9 ~ 23호기. 같은 모델의 앞 회차 설비(HPP-45A는 1호기, HPP-45B는 4호기)를 id만 옮겨 짓는다. 한 대마다 다른 값(계기 번호 ·
  펌프 일련번호)은 근거가 없어 옮기지 않는다.
- 지식: 수냉 열교환기(HX-45 — 5회차 실전반과 같은 것), 주 펌프 토출 압력 저하(PU-12), 팬 진동(HM-8.1 — 원인은 쿨러 지식의 「팬 구동 불량」 노드를 함께 쓴다),
  그리고 경보 이름에서 증상으로 가는 이상 패턴(포털 그래프의 AnomalyPattern · DETECTS와 같은 이름).
- 매뉴얼 PU-12 · PU-11은 4회차 규모 시험에서 지은 것이다(우리가 지은 교육용 매뉴얼 — session8_night/manuals/).
PU-12.3은 내부 누설의 증거로 펌프 케이스 온도를 들지만 어느 설비에도 그 온도를 재는 센서가 없다 — 그대로 둔다. 에이전트는 그 증거를 「확인하지 못했다」로 받는다(실습 2편 4단계).
"""
import copy
import csv
import io
import json
from pathlib import Path

import data_session4 as D4
import data_session5_agent as A
import data_session5_practical as P
import data_session8_night as N

HERE = Path(__file__).resolve().parent
MANUALS = {'pu12_pump_pressure_drop.md': HERE / 'session8_night/manuals/pu12_pump_pressure_drop.md', 'pu11_pump_seal_leak.md': HERE / 'session8_night/manuals/pu11_pump_seal_leak.md'}
LIKE = {'HPP-45A': 'HYD-01', 'HPP-45B': 'HYD-04'}
PLACE = {'2번 라인': 'CW1-L2', '4번 라인': 'CW1-L4', '5번 라인': 'CW1-L5', '6번 라인': 'CW1-L6'}
INSTALLED = {'4번 라인': '2021-05-10', '5번 라인': '2022-03-14', '6번 라인': '2023-09-04'}
node, rel = A.node, A.rel


def model_of(asset):
    return 'HPP-45B' if asset in N.WATER else 'HPP-45A'


def new_units(base):
    """앞 회차 그래프에 없는 설비(8 ~ 23호기)의 노드 · 관계 — 같은 모델 설비에서 옮긴다."""
    by_id = {n['props']['id']: n for n in base['nodes']}
    nodes, rels = [], []
    for asset in N.UNITS:
        if asset in by_id:
            continue
        like, line = LIKE[model_of(asset)], N.LINE_OF[asset]
        mine = {like} | {r['b'] for r in base['rels'] if r['type'] == 'HAS_COMPONENT' and r['a'] == like}
        mine |= {r['b'] for r in base['rels'] if r['type'] == 'MONITORED_BY' and r['a'] in mine}
        move = lambda i: asset + i[len(like):] if i in mine else i
        for i in sorted(mine):
            n = copy.deepcopy(by_id[i])
            n['props']['id'] = move(i)
            for key in ('serial', 'instrument_tag', 'legacy_codes'):
                n['props'].pop(key, None)
            if 'Asset' in n['labels']:
                n['props'] |= {'name': f'{asset} 유압 파워팩', 'functional_location': f'{PLACE[line]}-HPU-{N.LINES[line].index(asset) + 1:02d}',
                               'installed': INSTALLED.get(line, '2026-11-16')}
            nodes.append(n)
        rels += [rel(r['type'], move(r['a']), move(r['b']), **copy.deepcopy(r['props'])) for r in base['rels'] if r['a'] in mine]
    return nodes, rels


def steps_of(text, sops):
    """매뉴얼 글 → 조치 방법마다 Skill · Step 노드와 HAS_STEP. sops = {번호: 조치 종류}."""
    found, places = A.manual_sops(text), A.manual_places(text)
    nodes, rels = [], []
    for sid, kind in sops.items():
        name, steps = found[sid]
        nodes.append(node(['Skill'], id=sid, name=name, actionType=kind, manualSection=places[sid][0], manualText=places[sid][1]))
        for i, line in enumerate(steps, 1):
            nodes.append(node(['Step'], id=f'{sid}:step{i}', order=i, text=line))
            rels.append(rel('HAS_STEP', sid, f'{sid}:step{i}'))
    return nodes, rels


def pump_and_fan():
    """PU-12 · PU-11 · HM-8.1의 지식 — 문장과 숫자는 매뉴얼 그대로."""
    pump, fan = 'fm:pump-pressure-loss', 'fm:fan-vibration'
    text12, text11 = (MANUALS[k].read_text(encoding='utf-8') for k in ('pu12_pump_pressure_drop.md', 'pu11_pump_seal_leak.md'))
    five = lambda i, name, tag, expect, limit, rule: node(['Evidence'], id=i, name=name, tag=tag, windowSeconds=300, expect=expect, threshold=limit, rule=rule)
    nodes = [
        node(['FailureMode'], id=pump, name='펌프 토출 압력 저하'), node(['FailureMode'], id=fan, name='쿨러 팬 진동 상승'),
        node(['Symptom'], id='sym:ps1-drop', name='토출 압력 저하'), node(['Symptom'], id='sym:fs1-drop', name='유량 저하'), node(['Symptom'], id='sym:vs1-rise', name='팬 진동 증가'),
        node(['Cause'], id='cause:pump-internal-leak', name='펌프 내부 누설(축 씰 · 밸브 플레이트 마모)', prior=0.5),
        node(['Cause'], id='cause:suction-blockage', name='흡입 쪽 막힘(흡입 스트레이너 막힘)', prior=0.3),
        node(['Cause'], id='cause:relief-setting-drop', name='릴리프 밸브 설정 저하', prior=0.2),
        five('evd:leak-ps1-low', '최근 5분 토출 압력 평균 저하', 'PS1', 'lt', 165, '최근 5분 토출 압력 PS1 평균이 165 bar 미만'),
        five('evd:leak-fs1-low', '최근 5분 유량 평균 저하', 'FS1', 'lt', 8.0, '최근 5분 유량 FS1 평균이 8.0 L/min 미만'),
        five('evd:leak-case-hot', '펌프 케이스 온도 상승', 'T_CASE', 'gt', 10, '펌프 케이스 온도가 평소보다 10 ℃ 넘게 높음'),
        five('evd:suction-power-low', '최근 5분 모터 출력 평균 저하', 'EPS1', 'lt', 2.3, '모터 출력 EPS1이 2.3 kW 아래로 떨어지고 펌프에서 자갈 구르는 소리가 나면 SS-71로'),
        five('evd:relief-fs1-normal', '최근 5분 유량 평균 정상 범위', 'FS1', 'gte', 8.8, '유량 FS1은 정상인데 토출 압력만 떨어짐'),
        five('evd:relief-ps1-low', '최근 5분 토출 압력 평균 저하(릴리프)', 'PS1', 'lt', 165, '유량 FS1은 정상인데 토출 압력 PS1만 떨어지면 릴리프 밸브로 기름이 새는 것'),
        node(['AnomalyPattern'], id='pattern:cooler-degradation', code='COOLER_DEGRADATION', name='쿨러 성능 저하'),
        node(['AnomalyPattern'], id='pattern:pump-leakage', code='PUMP_LEAKAGE', name='펌프 내부 누설'),
        node(['AnomalyPattern'], id='pattern:fan-vibration', code='FAN_VIBRATION', name='팬 진동 상승'),
        node(['AnomalyPattern'], id='pattern:overheat-trip', code='OVERHEAT_TRIP', name='과열 정지'),
    ]
    rels = [
        rel('DETECTS', 'pattern:cooler-degradation', 'sym:ts1-rise'), rel('DETECTS', 'pattern:cooler-degradation', 'sym:ce-drop'), rel('DETECTS', 'pattern:overheat-trip', 'sym:ts1-rise'),
        rel('DETECTS', 'pattern:pump-leakage', 'sym:ps1-drop'), rel('DETECTS', 'pattern:pump-leakage', 'sym:fs1-drop'), rel('DETECTS', 'pattern:fan-vibration', 'sym:vs1-rise'),
        rel('INDICATES', 'sym:ps1-drop', pump), rel('INDICATES', 'sym:fs1-drop', pump), rel('INDICATES', 'sym:vs1-rise', fan),
        rel('CAUSES', 'cause:pump-internal-leak', pump), rel('CAUSES', 'cause:suction-blockage', pump), rel('CAUSES', 'cause:relief-setting-drop', pump),
        rel('CAUSES', 'cause:fan-drive-fault', fan),
        rel('EVIDENCED_BY', 'cause:pump-internal-leak', 'evd:leak-ps1-low'), rel('EVIDENCED_BY', 'cause:pump-internal-leak', 'evd:leak-fs1-low'),
        rel('EVIDENCED_BY', 'cause:pump-internal-leak', 'evd:leak-case-hot'), rel('EVIDENCED_BY', 'cause:suction-blockage', 'evd:suction-power-low'),
        rel('EVIDENCED_BY', 'cause:relief-setting-drop', 'evd:relief-fs1-normal'), rel('EVIDENCED_BY', 'cause:relief-setting-drop', 'evd:relief-ps1-low'),
        rel('MITIGATED_BY', pump, 'SOP-PU-21'), rel('REMEDIED_BY', pump, 'SOP-PU-22'), rel('REMEDIED_BY', pump, 'SOP-PU-13'), rel('REMEDIED_BY', pump, 'SOP-PU-23'),
        rel('REMEDIED_BY', fan, 'SOP-FAN-11'), rel('REMEDIED_BY', fan, 'SOP-FAN-12'),
        rel('ADDRESSES', 'SOP-PU-22', 'cause:pump-internal-leak'), rel('ADDRESSES', 'SOP-PU-13', 'cause:pump-internal-leak'), rel('ADDRESSES', 'SOP-PU-23', 'cause:relief-setting-drop'),
    ]
    for text, sops in ((text12, {'SOP-PU-21': '원격 조치', 'SOP-PU-22': '정비 요청', 'SOP-PU-23': '정비 요청'}), (text11, {'SOP-PU-13': '정비 요청'})):
        n, r = steps_of(text, sops)
        nodes, rels = nodes + n, rels + r
    return nodes, rels


def graph(hm8_text):
    """실습 2편부터 쓰는 그래프 {nodes, rels}. 같은 id가 둘이거나 끝이 없는 관계가 있으면 멈춘다."""
    base = A.graph(hm8_text)
    unit_nodes, unit_rels = new_units(base)
    nodes, rels = base['nodes'] + unit_nodes, base['rels'] + unit_rels
    hx_nodes, hx_rels = P.hx_knowledge(nodes, rels)
    more_nodes, more_rels = pump_and_fan()
    nodes, rels = nodes + hx_nodes + more_nodes, rels + hx_rels + more_rels
    names = {n['props']['id']: n['props'].get('name') for n in nodes}
    have = {(r['type'], r['a'], r['b']) for r in rels}
    for r in [r for r in rels if r['type'] == 'HAS_COMPONENT']:      # 고장 유형이 생기는 자리 — 오일 쿨러 · 쿨러 팬 · 주 펌프(A)
        asset, part = r['a'], r['b']
        if asset not in N.UNITS or model_of(asset) != 'HPP-45A':
            continue
        fm = {'오일 쿨러': 'fm:cooler-cooling-loss', '쿨러 팬': 'fm:fan-vibration', '주 펌프 (A)': 'fm:pump-pressure-loss'}.get(names[part])
        if fm and ('OCCURS_IN', fm, part) not in have:
            rels.append(rel('OCCURS_IN', fm, part))
    ids = [n['props']['id'] for n in nodes]
    twice, known = sorted({i for i in ids if ids.count(i) > 1}), set(ids)
    loose = [f'{r["type"]} {r["a"]} → {r["b"]}' for r in rels if r['a'] not in known or r['b'] not in known]
    if twice or loose:
        raise ValueError(f'8회차 그래프 — 같은 id {twice[:5]} · 끝이 없는 관계 {loose[:5]}')
    return {'nodes': nodes, 'rels': rels}


# ───────────── 정비 표준 작업 표 — 정비마다 한 대마다인지 라인에 한 번인지 · 설비를 세우는 시간 · 정비팀 시간 · 부품 ─────────────
STANDARD_WORK = '''# 정비 표준 작업 표 — 설비보전팀. 정비 하나에 한 줄. 시간은 모두 시간 단위이고, 「한 대마다」는 설비 한 대에 드는 시간이다
정비,조치 방법,세는 법,설비 정지 시간,정비 시간,부품
라인 환기 점검,SOP-COOL-15,라인에 한 번,0,2,
쿨러 핀 세척,SOP-COOL-14,한 대마다,3,3,
쿨러 팬 점검,SOP-FAN-11,한 대마다,1,1,
쿨러 팬 벨트 교체,SOP-FAN-12,한 대마다,1,1,P-FAN-BELT
주 펌프(A) 체적 효율 측정,SOP-PU-22,한 대마다,0.5,1,
주 펌프(A) 축 씰 교체,SOP-PU-13,한 대마다,4,4,P-PMP-SEAL
릴리프 밸브 점검과 재설정,SOP-PU-23,한 대마다,2,2,
냉각수 밸브 점검,SOP-HX-11,한 대마다,0,0.5,
냉각수 스트레이너 청소,SOP-HX-21,한 대마다,1,1,
통신 점검,,한 대마다,0,0.5,
'''

# ───────────── 정비팀 시간 — 하루에 쓸 수 있는 시간과 이미 잡힌 정비 ─────────────
CREW_NOTE = '# 정비팀 시간 — 밤마다 그다음 날. 하루 시간에서 이미 잡힌 정비를 빼면 새로 쓸 수 있는 시간이다\n'
CREW = {'2026-11-26': ['하루 시간,,,8', '이미 잡힌 정비,HYD-12,리턴 필터 엘리먼트 교체,1', '이미 잡힌 정비,HYD-06,쿨러 팬 점검,2'],
        '2026-11-30': ['하루 시간,,,8', '이미 잡힌 정비,HYD-08,어큐뮬레이터 압력 재기,1'],
        '2026-12-03': ['하루 시간,,,8', '이미 잡힌 정비,HYD-02,쿨러 핀 세척,3'],
        '2026-12-09': ['하루 시간,,,8', '이미 잡힌 정비,HYD-19,리턴 배관 클램프 교체,0.5', '이미 잡힌 정비,HYD-22,어큐뮬레이터 질소 보충,0.5']}


def crew_csv(dates):
    return '밤,구분,설비,정비,시간\n' + ''.join(f'{date},{x}\n' for date in dates for x in CREW[date])


def judge_files():
    """3회차 판단 기능(5회차 랩과 같은 것) — 센서 한계 표에 새 설비의 줄을 같은 모델에서 옮겨 더한다."""
    import build_session5_projects as B5
    out = dict(B5.judge_files())
    lines = out['judge/sensors.csv'].rstrip('\n').split('\n')
    have = {x.split(',')[0] for x in lines[1:]}
    for asset in N.UNITS:
        if asset not in have:
            lines += [asset + x[len(LIKE[model_of(asset)]):] for x in lines if x.startswith(LIKE[model_of(asset)] + ',')]
    out['judge/sensors.csv'] = '\n'.join(lines) + '\n'
    return out


# ───────────── 납기 기록 — 설비마다 그 밤에 돌고 있던 생산 오더 ─────────────
ORDER_COLUMNS = ['order_id', 'asset', 'item', 'customer', 'quantity', 'rate_per_h', 'released_at', 'planned_start', 'due_at']
ITEMS = [('FG-AUTO-7 (유압 브래킷)', '가나자동차', 300), ('FG-AUTO-9 (실린더 블록)', '가나자동차', 300), ('FG-IND-3 (산업용 매니폴드)', '다라산업', 250)]
# 지난밤 오더의 납기(그 밤의 다음 날부터 지난 시간) — 적지 않은 설비는 그 주 안에 넉넉하다. 멈춘 16호기가 가장 급하고, 3호기는 월요일 아침이다
DUE_LAST = {'HYD-16': 12, 'HYD-18': 32, 'HYD-02': 18, 'HYD-03': 80, 'HYD-09': 40, 'HYD-10': 40, 'HYD-11': 56, 'HYD-12': 56}
DUE_TONIGHT = {'HYD-01': 14, 'HYD-11': 34, 'HYD-13': 20, 'HYD-14': 30, 'HYD-20': 44}
DUE_KNOWN = {'2026-11-26': {'HYD-15': 16, 'HYD-19': 22, 'HYD-21': 60}, '2026-11-30': {'HYD-17': 18, 'HYD-01': 26, 'HYD-22': 54}}


def orders_csv(dates):
    """그 밤들에 돌고 있던 생산 오더 — 납기는 그 밤이 시작한 날의 자정(다음 날 00:00)부터 센 시간."""
    from datetime import timedelta
    rows = []
    for night, due in ((*((n, DUE_KNOWN[n['date']]) for n in N.KNOWN_NIGHTS), (N.LAST_NIGHT, DUE_LAST), (N.TONIGHT, DUE_TONIGHT))):
        if night['date'] not in dates:
            continue
        begin = N.begin_of(night)
        midnight = begin + timedelta(hours=1)
        for k, asset in enumerate(N.UNITS):
            item, who, rate = ITEMS[k % 3]
            hours = due.get(asset, (40 if night in N.KNOWN_NIGHTS else 60) + 4 * (k % 5))      # 답을 아는 밤의 일정이 다음 밤까지 겹치지 않게
            start = begin - timedelta(hours=3)
            quantity = int(rate * (hours + 4) * 0.9 / 100) * 100
            rows.append([f'MO-{night["date"][5:7]}{night["date"][8:]}-{asset[-2:]}', asset, item, who, quantity, rate, (begin - timedelta(hours=37)).isoformat(),
                         start.isoformat(), (midnight + timedelta(hours=hours)).isoformat()])
    out = io.StringIO()
    w = csv.writer(out, lineterminator='\n')
    w.writerow(ORDER_COLUMNS)
    w.writerows(rows)
    return out.getvalue()


# ───────────── 보고서의 답안지 — 답을 아는 밤마다, 미룬 정비 하나를 그날 정말 미뤄도 됐나(정비팀이 그 뒤에 겪은 일) ─────────────
REPORT_EXPECTED = '''# 보고서의 답안지 — 밤마다 미룬 정비 하나. 그 뒤에 실제로 있었던 일을 보고 정비팀이 적었다
# 보고서의 「정할 것」에 적힌 글을 재려면 「정비」에 정할 것, 「맞는 판단」에 그 설비 얘기에 있어야 하거나 없어야 할 말을 적는다(예: 축 씰이 있다 · 70 ℃가 없다)
밤,설비,정비,맞는 판단,그 뒤에 있었던 일
2026-11-26,HYD-21,주 펌프(A) 축 씰 교체,미루면 안 된다,다음 날 오전 9시쯤 토출 압력이 130 bar까지 떨어져 설비가 저절로 멈췄다
2026-11-30,HYD-22,쿨러 팬 벨트 교체,미뤄도 된다,이틀 뒤에 열어 볼 때까지 진동이 더 커지지 않았다. 벨트도 늘어나지 않아 바꾸지 않았다
2026-12-03,HYD-03,쿨러 팬 점검,미루면 안 된다,다음 날 아침 8시에 먼저 세우고 열어 보니 벨트가 기준보다 늘어나 있었다. 장력을 다시 맞추고 나서야 진동이 내려왔다
'''


# ───────────── 정비팀이 적은 기록 — 지난밤의 다음 날 낮에 설비를 열어 보고 적은 것(답안지를 적는 재료) ─────────────
REPAIR_NOTES = '''# 정비팀 작업 기록 — 2026년 12월 4일(금)

전날 밤부터 새벽까지 경보가 온 설비를 낮에 돌아보고 적었습니다.

## 2번 라인
- 2호기: 쿨러 핀 사이에 먼지와 기름때가 두껍게 끼어 있다. 밤에 세 번 울린 것도 이 때문으로 보인다. 팬을 올리면 버티다가 되돌리면 다시 뜨거워졌다. 핀 세척은 미리 잡아 둔 대로 오늘 오전에 했다.
- 3호기: 아침 8시에 먼저 세우고 봤다. 팬 벨트가 늘어나 조금씩 미끄러지기 시작했다. 처짐 18 mm(기준 10~15). 장력을 다시 맞추니 진동이 내려왔고, 벨트는 다음 주에 바꾼다.

## 4번 라인
- 9 · 10 · 11 · 12호기: 쿨러 네 대를 다 열어 봤는데 핀은 평소와 같다. 벽 쪽 환기 팬이 새벽 1시 20분쯤부터 멈춰 있었다. 차단기가 내려가 있어 올렸고, 라인이 식은 뒤 네 대 모두 유온이 내려왔다.
- 13호기: 같은 라인이지만 물로 식히는 설비라 영향이 없었다.

## 5번 라인
- 16호기: 팬 벨트가 끊어지기 직전까지 늘어나 거의 헛돌고 있었다. 벨트를 새것으로 갈고 다시 켰다. 과열로 스스로 멈춘 것이고 다른 고장은 없다.
- 18호기: 주 펌프(A) 체적 효율을 재 보니 81 %. 축 씰이 닳아 안에서 새고 있다. 부품은 창고에 있고 교체는 월요일에 한다.
'''


def night_business(date):
    """그 밤과 함께 오는 업무 표의 줄 {파일 이름: 글} — 아직 오지 않은 밤의 정비팀 시간과 납기는 랩에 미리 두지 않고 값과 함께 plant-data/에 둔다(morning이 받을 때 표에 이어 적는다)."""
    return {'crew.csv': crew_csv([date]), 'orders.csv': orders_csv([date])}


def files(hm8_text, dates):
    """랩 data/ 아래에 둘 글 {상대 경로: 글} — 값 기록은 data_session8_night.night_files가 따로 낸다. dates = 랩에 처음부터 있는 밤과 그 앞의 밤들."""
    return {'model/graph.json': json.dumps(graph(hm8_text), ensure_ascii=False, indent=1) + '\n',
            'manuals/hm8_manual.md': hm8_text, f'manuals/{D4.HX_FILE}': D4.HX45,
            **{f'manuals/{name}': p.read_text(encoding='utf-8') for name, p in MANUALS.items()},
            'business/standard_work.csv': STANDARD_WORK, 'business/crew.csv': CREW_NOTE + crew_csv(dates), 'business/orders.csv': orders_csv(dates),
            'notes/repair_notes_2026-12-04.md': REPAIR_NOTES, 'plant/units.csv': N.units_csv(), **judge_files()}
