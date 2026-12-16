"""통합반 3회차 두 랩(05 조치 기준 만들기 · 06 판단 기능 만들기)의 자료 — 한 곳에서 쓴다.

- 매뉴얼: main의 포털 수업 문서 HM-8(it/portal/www/samples/HM-8_cooler-fan-manual.md)을 그대로 옮기고 세 곳만 고친다(MANUAL_EDITS).
  고칠 문장이 원문에 꼭 한 번 있어야 하고, 없으면 멈춘다(원문이 바뀌면 여기도 다시 본다).
- 설비 자료: 2회차 원자료(data_session2_design)의 표 넷 그대로 — 2회차에서 받은 같은 공장이다. 현장 메모(field_notes.md)는 2회차 몫이라 뺀다.
- 06 경보 상황 · 업무 값: 값은 main 시스템과 같다 — 설비 모델(common/hydcommon/plant_model.py), 업무 DB 시드(it/supabase/seed.sql의
  설비별 생산 오더 · 정비 프로필). 출처가 다르면 멈춘다(check_system).
- 실전반이 랩 끝에 얹는 단계의 자료(코딩랩 「실전반 덧붙임」): 05는 운전팀의 다음 요청(next_request/ — 팬 진동이 함께 오를 때, 매뉴얼 8.1 · 8.2는 이미 매뉴얼에 있다),
  06은 2호기의 경보 상황과 업무 값(next_alarm/). 실전반 실습 ZIP의 랩 맨 위 extra/ 아래에만 든다(next_request_texts · next_alarm_texts가 글을 내고
  생성기가 넣는다) — data/에 두면 학생의 AI가 공통 단계에서 읽으므로 extra/에 두고, 규칙 파일 끝 줄이 부탁받기 전에는 extra/를 읽지 않게 한다. 2호기 쿨러 상태는 가상 설비의 쿨러 성능 저하 「moderate」 값(ot/plant-sim thermal.MODERATE_HEALTH),
  팬 속도는 평소 운전점(NORMAL_FAN_PCT)이다 — 다르면 멈춘다(check_plant).
"""
from pathlib import Path
import json
import re

import data_session2_design as DD
from lab_package import system_root

MANUAL = 'it/portal/www/samples/HM-8_cooler-fan-manual.md'
MANUAL_NAME = 'manual_hm8_cooler.md'
# (원문, 바꿀 글) — 이 공장의 매뉴얼로 읽히게(교육용 꼬리표 · 축소 기준 설명을 뺌, 공통 C-3) 하고, 8.5의 운전 모드 설명을 이론 16장 뜻에 맞춘다.
MANUAL_EDITS = [
    ('# 유압 파워유닛 쿨러 팬 정비 매뉴얼 (HM-8, 교육용 예시)', '# 유압 파워유닛 쿨러 팬 정비 매뉴얼 (HM-8)'),
    ('아래 값은 교육용 가상 설비의 축소 기준이다(일반 산업 설비의 경보는 보통 80 ℃ 안팎이다). 판정은 부하 90 % 운전 중의 값으로 한다.',
     '판정은 부하 90 % 운전 중의 값으로 한다.'),
    ('현장에서 수동 조작이 들어와 REMOTE_MANUAL이면 원격 조치를 내리지 않는다.',
     '운전 모드가 REMOTE_MANUAL(관제 화면에서 사람이 직접 조작하는 중)이거나 LOCAL(설비 옆 현장 패널에서 조작하는 중)이면 원격 조치를 내리지 않는다.'),
]

OPS_REQUEST = '''# 운전팀 요청 — 쿨러 성능 저하 경보 때 해도 되는 조치

쿨러 성능 저하 경보가 뜨면 무엇을 해도 되는지 사람마다 판단이 다릅니다.
같은 경보에 어떤 날은 팬을 올리고 어떤 날은 부하를 내렸고, 관제 화면에서 사람이 조작하고 있는데 원격 조치를 내리려던 일도 있었습니다.

그래서 앞으로는 경보가 뜨면 프로그램이 조치마다 지금 해도 되는지 판정해서 담당자에게 보여 주게 하려고 합니다.
그런데 조치 기준이 매뉴얼에 글로만 적혀 있어 프로그램이 읽어 쓸 수 없습니다.

HM-8 매뉴얼(`manual_hm8_cooler.md`)의 쿨러 조치 부분을, 프로그램이 읽을 수 있는 표로 옮겨 주세요.
조치마다 어떻게 하는지와, 지금 해도 되는지를 가를 조건이 있으면 됩니다.

## 먼저 알고 싶은 상황

아래 다섯 상황에서 그 조치를 해도 되는지부터 알고 싶습니다. 5번 말고는 팬을 아직 최대로 돌리지 않은 때입니다.

1. 원격 자동일 때 팬 최대 운전
2. 관제 화면에서 사람이 조작하는 중(원격 수동)에 팬 최대 운전
3. 현장 패널에서 조작하는 중(현장 제어)에 부하 70 %와 야간 핀 세척
4. 원격 수동일 때 쿨러 핀 세척을 정비 요청으로 내기
5. 원격 자동일 때 팬을 30시간째 최대로 돌린 채 팬 최대 운전
'''

# 실전반 05 — 운전팀의 다음 요청(next_request/). 매뉴얼 8.4의 셋째 원인(팬 구동 불량)과 8.1 · 8.2의 두 SOP.
OPS_REQUEST_FAN = '''# 운전팀 요청 — 팬 진동이 함께 오를 때의 조치

쿨러 성능 저하 경보가 뜰 때 팬 진동 VS1도 함께 높게 나오는 일이 있습니다. 매뉴얼은 이때 팬 구동 불량을 의심하라고 합니다.
이때 하는 쿨러 팬 점검과 벨트 교체도 앞에서 만든 조치 기준에 같은 꼴로 넣어 주세요.
지금 조치 기준으로 「이 조치 지금 해도 돼?」에 그대로 답할 수 있는지도 알고 싶습니다.

## 먼저 알고 싶은 상황

- 원격 자동일 때 쿨러 팬 점검을 정비 요청으로 내기
- 현장 패널에서 조작하는 중(현장 제어)에 벨트 교체를 정비 요청으로 내기
'''
OPS_REQUEST_FAN_NAME = 'ops_request_fan.md'
NEXT_REQUEST_FOLDER = 'next_request'

# 06 — 경보 상황 한 장(HYD-01). 쿨러 상태는 설비 보고의 값(설비 모델의 cooler_health — 1이 깨끗한 쿨러, 작을수록 막힘).
ALARM_CASE = {
    '설비코드': 'HYD-01',
    '경보': '쿨러 성능 저하',
    '고장_유형': '쿨러 냉각 성능 상실',
    '진단된_원인': '쿨러 핀 오염',
    '운전_모드': '원격 자동',
    '팬100_연속_시간': 30,
    '지금_설정': {'팬_속도': 100, '펌프_부하': 90},
    '유온': 62.0,
    '유온_변화': '오르는 중',
    '주변_온도': 25.0,
    '쿨러_상태': 0.28,
    '야간_정비까지_시간': 8,
    '경보_기준_유온': 55,      # 이 경보의 유온 기준 — 조치 뒤에도 이 값 이상이면 경보가 풀리지 않는다(매뉴얼 8.6, write_case가 대조)
    '단위': {'팬100_연속_시간': 'h', '팬_속도': '%', '펌프_부하': '%', '유온': '℃', '주변_온도': '℃', '쿨러_상태': '1이 깨끗한 쿨러', '야간_정비까지_시간': 'h',
           '경보_기준_유온': '℃'},
    '메모': '경보 때 팬을 최대로 올려 30시간째 버티고 있는데, 핀 오염이 더 쌓여 유온이 다시 오르고 있다.',
}

# 06 — 업무 값. 원 단위로 적는다(시드의 만원 값 × 10000). 설비마다 그 설비의 생산 오더와 정비 기준이다.
# 생산 오더의 남은 주문 수량은 두지 않는다 — 어느 계산에도 쓰이지 않고, 손으로 따라가는 셈의 8시간 2,400개와 부딪혀 보였다(2026-12-17).
def business_rows(unit, order, made, worth, stop, cost):
    return [('시간당_생산량', made, '개/시간', f'MES 생산 오더 {order}(펌프 부하 90 % 운전)'),
            ('시간당_생산_가치', worth, '원/시간', f'MES 생산 오더 {order}'),
            ('핀_세척_정지_시간', stop, '시간', f'CMMS 정비 기준({unit})'),
            ('핀_세척_작업비', cost, '원', f'CMMS 정비 기준({unit})')]


BUSINESS = business_rows('HYD-01', 'MO-0930-0412', 300, 500000, 3, 400000)

# 실전반 06 — 2호기에도 같은 경보가 떴다(next_alarm/). 팬은 평소 운전점, 쿨러 상태는 가상 설비의 「moderate」 쿨러 성능 저하.
NEXT_FOLDER = 'next_alarm'
NEXT_ALARM = {
    '설비코드': 'HYD-02',
    '경보': '쿨러 성능 저하',
    '고장_유형': '쿨러 냉각 성능 상실',
    '진단된_원인': '쿨러 핀 오염',
    '운전_모드': '원격 자동',
    '팬100_연속_시간': 0,
    '지금_설정': {'팬_속도': 60, '펌프_부하': 90},
    '유온': 57.0,          # 이 쿨러 상태 · 팬 60 % · 부하 90 %의 평형 유온(62.5 ℃)으로 오르는 길의 값
    '유온_변화': '오르는 중',
    '주변_온도': 25.0,
    '쿨러_상태': 0.55,
    '야간_정비까지_시간': ALARM_CASE['야간_정비까지_시간'],
    '경보_기준_유온': ALARM_CASE['경보_기준_유온'],      # 같은 모델의 같은 경보라 기준이 같다   # 업무 DB의 야간 정비 시간은 1~3호기가 같은 때다(it/supabase/migrations/20261009000045_c2_execution.sql — first_h 9 · period 24)
    '단위': ALARM_CASE['단위'],
    '메모': '2호기에도 같은 경보가 떴다. 팬은 평소대로 60 %로 돌고 있고, 핀 오염으로 유온이 천천히 오르고 있다.',
}
NEXT_BUSINESS = business_rows('HYD-02', 'MO-0930-0415', 250, 400000, 3, 400000)

# 06 — 조치마다 설비 설정이 어떻게 바뀌는지(SOP 수행 단계의 문장에서). 예상 유온 계산이 이 표를 읽는다.
SETTINGS_COLS = ['조치', '팬_속도', '펌프_부하', '설비_정지', '근거_문장']
SETTINGS = [
    ('SOP-COOL-11', '100', '그대로', '아니오', '팬 속도를 100 %로 올린다.'),
    ('SOP-COOL-12', '100', '80', '아니오', '팬 속도를 100 %로 올린다. / 펌프 부하를 80 %로 낮춘다.'),
    ('SOP-COOL-13', '그대로', '70', '아니오', '펌프 부하를 70 %로 낮춘다. 팬 속도는 그대로 둔다.'),
    ('SOP-COOL-14', '그대로', '그대로', '예', '설비를 정지하고 현장 패널에서 LOCAL로 전환한 뒤 잠금(LOTO)을 건다.'),
    ('SOP-COOL-15', '그대로', '그대로', '아니오', '환기 필터를 청소하고 배기 팬 동작을 점검한다.'),
]


def manual_text():
    text = (system_root() / MANUAL).read_text(encoding='utf-8-sig')
    for old, new in MANUAL_EDITS:
        if text.count(old) != 1:
            raise SystemExit(f'{MANUAL}: 고칠 문장이 원문에 {text.count(old)}번 있습니다(1번이어야 함) — 「{old[:40]}…」. 원문이 바뀌었으면 MANUAL_EDITS를 다시 맞춥니다.')
        text = text.replace(old, new)
    return text


def manual_sentences():
    """랩 판 매뉴얼의 문장 목록 — 근거 문장이 매뉴얼 글자 그대로인지 견주는 데 쓴다(강사 참조 · 생성기 검사)."""
    out = set()
    for line in manual_text().splitlines():
        line = re.sub(r'^(#+\s*|\d+\.\s*|-\s*|\|)', '', line.strip())
        for part in re.split(r'(?<=[.다])\s+', line):
            if part.strip():
                out.add(part.strip())
    return out


def csv_text(columns, rows):
    import csv
    import io
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator='\n')
    w.writerow(columns)
    w.writerows(rows)
    return buf.getvalue()


def write_common(data):
    """두 랩이 같이 받는 것: 매뉴얼 · 설비 자료 표 넷."""
    data = Path(data)
    (data / 'plant').mkdir(parents=True, exist_ok=True)
    (data / MANUAL_NAME).write_text(manual_text(), encoding='utf-8', newline='')
    for name, text in DD.texts().items():
        if name.endswith('.csv'):
            (data / 'plant' / name).write_text(text, encoding='utf-8', newline='')


def write_criteria(data):
    """05가 받는 것 — 두 과정이 같다."""
    write_common(data)
    (Path(data) / 'ops_request.md').write_text(OPS_REQUEST, encoding='utf-8', newline='')


def next_request_texts():
    """실전반 05 추가 단계가 받는 운전팀의 다음 요청 → {next_request/ 안 이름: 글}(실전반 실습 ZIP의 랩 맨 위 extra/next_request/에만 든다)."""
    return {OPS_REQUEST_FAN_NAME: OPS_REQUEST_FAN}


def case_texts(case, business):
    """경보 상황 한 장과 업무 값 → {파일 이름: 글}. 경보 기준 유온이 매뉴얼 8.6 문장과 다르면 멈춘다."""
    recover = f"조치 후 예측 유온이 {case['경보_기준_유온']} ℃ 이상이면 경보 해제에 실패할 수 있으므로"
    if recover not in manual_text():
        raise SystemExit(f'경보 상황의 경보_기준_유온 {case["경보_기준_유온"]} ℃가 매뉴얼 8.6 문장과 다릅니다 — 「{recover}」를 매뉴얼에서 찾지 못했습니다')
    return {'alarm_case.json': json.dumps(case, ensure_ascii=False, indent=2) + chr(10),
            'business_values.csv': csv_text(['항목', '값', '단위', '출처'], business)}


def write_judge(data):
    """06이 받는 것: 매뉴얼 · 설비 자료 · 경보 상황 · 업무 값 · 조치별 설정 — 두 과정이 같다. 05 강사의 마지막 표 넷은 app/features/에 넣는다(학생이 결정표에 줄을 더한다 — 생성기 몫)."""
    data = Path(data)
    write_common(data)
    check_system('HYD-01', 'MO-0930-0412', BUSINESS)
    for name, text in case_texts(ALARM_CASE, BUSINESS).items():
        (data / name).write_text(text, encoding='utf-8', newline='')
    (data / 'action_settings.csv').write_text(csv_text(SETTINGS_COLS, SETTINGS), encoding='utf-8', newline='')


def next_alarm_texts():
    """실전반 06 추가 단계가 받는 2호기의 경보 상황과 업무 값 → {next_alarm/ 안 이름: 글}(실전반 실습 ZIP의 랩 맨 위 extra/next_alarm/에만 든다)."""
    check_system('HYD-02', 'MO-0930-0415', NEXT_BUSINESS)
    check_plant()
    return case_texts(NEXT_ALARM, NEXT_BUSINESS)


def check_system(unit, order_id, rows):
    """06 업무 값이 main 업무 DB 시드와 같은지 본다 — 다르면 멈춘다(값을 손으로 맞추지 않는다)."""
    seed = (system_root() / 'it/supabase/seed.sql').read_text(encoding='utf-8')
    order = re.search(rf"\('{order_id}', '{unit}', .*?, now\(\), \d+, (\d+), (\d+),", seed)
    profile = re.search(rf"\('{unit}', (\d+), (\d+), \d+, \d+, (?:true|false)\)", seed)
    if not order or not profile:
        raise SystemExit(f'it/supabase/seed.sql에서 {unit} 생산 오더 {order_id} · 정비 프로필 줄을 찾지 못했습니다 — 시드 꼴이 바뀌었으면 check_system을 다시 맞춥니다.')
    want = {'시간당_생산량': int(order[1]), '시간당_생산_가치': int(order[2]) * 10000,
            '핀_세척_정지_시간': int(profile[1]), '핀_세척_작업비': int(profile[2]) * 10000}
    have = {name: value for name, value, _, _ in rows}
    wrong = {k: (have.get(k), v) for k, v in want.items() if have.get(k) != v}
    if wrong:
        raise SystemExit(f'06 {unit} 업무 값이 업무 DB 시드와 다릅니다(지금 값, 시드 값): {wrong}')


def check_plant():
    """실전반 2호기 경보의 쿨러 상태 · 팬 속도 · 부하가 가상 설비의 값과 같은지 본다 — 다르면 멈춘다."""
    thermal = (system_root() / 'ot/plant-sim/plantsim/thermal.py').read_text(encoding='utf-8')
    health = re.search(r'^MODERATE_HEALTH = ([0-9.]+)', thermal, re.M)
    normal = re.search(r'^NORMAL_FAN_PCT, NORMAL_LOAD_PCT = ([0-9.]+), ([0-9.]+)', thermal, re.M)
    if not health or not normal:
        raise SystemExit('ot/plant-sim/plantsim/thermal.py에서 MODERATE_HEALTH · NORMAL_FAN_PCT 줄을 찾지 못했습니다 — 꼴이 바뀌었으면 check_plant를 다시 맞춥니다.')
    want = {'쿨러_상태': float(health[1]), '팬_속도': float(normal[1]), '펌프_부하': float(normal[2])}
    have = {'쿨러_상태': NEXT_ALARM['쿨러_상태'], **NEXT_ALARM['지금_설정']}
    wrong = {k: (have[k], v) for k, v in want.items() if float(have[k]) != v}
    if wrong:
        raise SystemExit(f'실전반 2호기 경보 값이 가상 설비와 다릅니다(지금 값, 가상 설비 값): {wrong}')
