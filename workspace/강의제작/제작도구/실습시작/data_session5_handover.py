"""5회차 VS Code 2 랩(앞에서 만든 에이전트가 원인 다음에 할 일까지 추천해 사람에게 넘기게 키우기 — handover-agent-lab)의 자료.

build_session5_projects.py가 부른다. VS Code 1의 자료(data_session5_agent — 그래프 · 매뉴얼 · 운전팀 메모 · 경보 셋 · 값 기록)를 바이트 그대로 받고, 아래를 더한다(설계 3절).
- 경보 둘(alarms.csv 4 · 5번 줄)과 그 값(values.csv 뒤에 이어 붙인다 — 앞 세 경보의 줄은 바이트 그대로 앞에 남는다):
  · 오늘 밤 경보(4) — 3회차 판단 기능에 넣어 본 경보 상황(data_session3.ALARM_CASE: 원격 자동 · 팬 100 % 30시간째 · 부하 90 % · 쿨러 상태 0.28 ·
    주변 25 ℃)이 오늘 밤 실제로 온 것. 냉각 효율은 설비 모델의 식(ot/plant-sim thermal.py — CE = 100 × 쿨러 상태 × (0.6 + 0.4 × 팬/100))대로 28 % 안팎이고,
    팬 진동 · 캐비닛 온도는 정상이라 원인은 핀 오염이다. 판단 기능은 즉시 완화 셋을 팬 최대 운전 제외(인터록 — 예상 유온 67 ℃) · 팬 최대 운전과 부하 80 % 감점
    (팬 100 % 24시간 넘음) · 부하 70 % 허용으로 가른다. 지금 오더의 납기는 5시간 50분 뒤다.
  · 값을 믿을 수 없는 경보(5) — 경보 25초 전에 냉각 효율이 들어오던 센서 쪽 연결이 끊겼다. 엣지는 마지막 값을 품질 bad로 바꿔 계속 남기고, 출처 시각(measured_at)은
    끊기기 전 그대로다(이론 27장 · OPC UA Part 4 §7.11). 그래서 경보 시각까지 30초 구간에 냉각 효율 줄은 일곱이지만 품질이 good인 것은 둘이다 —
    VS Code 1의 값 도구는 일곱을 그대로 평균 내고, VS Code 2 ⑦의 값 도구는 bad를 빼고 남은 둘이 너무 적어 「확인하지 못했다」를 낸다.
- 설비 상태 기록(plant/status.csv) — 경보마다 그 앞 두 시간을 15분마다(운전 모드 · 팬 · 펌프 부하 설정 · 팬 100 % 연속 시간 · 쿨러 상태).
- 납기 기록(business/orders.csv) — 생산 관리(MES)에서 뽑은 생산 오더(품목 · 고객 · 수량 · 시간당 생산량 · 확정 시각 · 계획 시작 · 납기). 그 시각에 남아 있던 오더 =
  확정 시각 ≤ 그 시각 < 납기. 오늘 밤 1호기는 지금 오더 납기 08:00 뒤 12:00까지 네 시간이 비어 있다(실전반 추가 단계가 핀 세척에 쓸 틈 — 핀 세척의 정지 시간은
  추가 단계 자료인 정비 표준 작업 extra/task_standards.csv, data_session5_practical.task_standards_csv).
- 아침 담당 메모(notes/morning_memo.md) — 아침에 경보를 받을 때 늘 보는 것(결과 칸 여섯의 뜻)을 사람이 쓴 말로.
- 3회차 판단 기능(judge/)은 이 파일이 아니라 생성기가 3회차의 판을 그 자리에서 읽어 짓는다(build_session5_projects.judge_files).
학생이 볼 글(메모 · 자료)에는 경보 번호 이름표를 쓰지 않는다 — alarm_id 칸은 배관이 쓰므로 둔다.
"""
import csv
import io
import random
from datetime import datetime, timedelta

import data_session5_agent as A

KST, ASSET = A.KST, A.ASSET
TONIGHT = datetime(2026, 11, 24, 2, 10, 0, tzinfo=KST)
STALE = datetime(2026, 11, 19, 4, 26, 0, tzinfo=KST)
STALE_LOST_S = 25                 # 값을 믿을 수 없는 경보 — 경보 몇 초 전에 냉각 효율 쪽 연결이 끊겼나(그 뒤 줄은 이 시각 그대로 · 품질 bad)

# 새 경보 둘: (번호, 경보 시각, 태그마다 (평균, 흔들림)). TS1은 앞 경보들처럼 10분 동안 0.8 ℃ 오른다.
NEW_ALARMS = [
    (4, TONIGHT, {'CE': (28.0, 1.0), 'VS1': (0.61, 0.04), 'TS4': (25.0, 0.3), 'TS1': (61.6, 0.4)}),
    (5, STALE, {'CE': (52.0, 1.2), 'VS1': (0.59, 0.04), 'TS4': (28.0, 0.4), 'TS1': (56.4, 0.4)}),
]

# 설비 상태 기록 — 경보마다 (경보 시각, 운전 모드, 팬 %, 펌프 부하 %, 두 시간 앞의 팬 100 % 연속 시간, 두 시간 앞 → 그 시각의 쿨러 상태).
# 지난 경보 셋과 값을 믿을 수 없는 경보는 평소 운전점(팬 60 % · 부하 90 %)이고, 쿨러 상태는 그 밤 냉각 효율(설비 모델의 식)에 맞춘 값이다.
# 오늘 밤은 3회차 경보 상황 그대로 — 그저께 20시부터 팬을 100 %로 올려 두었고, 핀 오염이 쌓여 쿨러 상태가 0.30에서 0.28로 내려왔다.
STATUS = [
    (A.ALARMS[0][1], '원격 자동', 60, 90, 0.0, (0.78, 0.78)),
    (A.ALARMS[1][1], '원격 자동', 60, 90, 0.0, (0.79, 0.79)),
    (A.ALARMS[2][1], '원격 자동', 60, 90, 0.0, (0.77, 0.77)),
    (STALE, '원격 자동', 60, 90, 0.0, (0.62, 0.62)),
    (TONIGHT, '원격 자동', 100, 90, 28.0, (0.30, 0.28)),
]
STATUS_COLUMNS = ['asset', 'recorded_at', 'operating_mode', 'fan_speed_pct', 'pump_load_pct', 'fan_full_speed_hours', 'cooler_health']

# 납기 기록 — (오더, 설비, 품목, 고객, 수량, 시간당 생산량, 확정 시각, 계획 시작, 납기). 품목 · 고객 · 시간당 생산량은 업무 DB 시드(it/supabase/seed.sql)의 이름과 같은 값.
AUTO7, AUTO9, IND3 = 'FG-AUTO-7 (유압 브래킷)', 'FG-AUTO-9 (실린더 블록)', 'FG-IND-3 (산업용 매니폴드)'
OEM, GEN = '가나자동차', '다라산업'


def t(month_day_hour_minute):
    month, day, hour, minute = month_day_hour_minute
    return datetime(2026, month, day, hour, minute, tzinfo=KST)


ORDERS = [
    ('MO-1102-07', 'HYD-01', AUTO7, OEM, 3000, 300, (11, 1, 9, 0), (11, 2, 20, 0), (11, 3, 7, 0)),
    ('MO-1103-02', 'HYD-01', AUTO9, OEM, 2100, 300, (11, 1, 15, 0), (11, 3, 9, 0), (11, 3, 17, 0)),
    ('MO-1109-07', 'HYD-01', AUTO7, OEM, 3300, 300, (11, 8, 10, 0), (11, 9, 20, 0), (11, 10, 8, 0)),
    ('MO-1110-02', 'HYD-01', AUTO7, OEM, 2400, 300, (11, 8, 16, 0), (11, 10, 10, 0), (11, 10, 19, 0)),
    ('MO-1116-07', 'HYD-01', AUTO9, OEM, 3000, 300, (11, 15, 10, 0), (11, 16, 21, 0), (11, 17, 8, 0)),
    ('MO-1117-02', 'HYD-01', AUTO7, OEM, 2100, 300, (11, 15, 16, 0), (11, 17, 10, 0), (11, 17, 18, 0)),
    ('MO-1118-07', 'HYD-01', AUTO7, OEM, 3300, 300, (11, 17, 10, 0), (11, 18, 20, 0), (11, 19, 8, 0)),
    ('MO-1119-02', 'HYD-01', AUTO9, OEM, 2400, 300, (11, 17, 16, 0), (11, 19, 10, 0), (11, 19, 19, 0)),
    ('MO-1123-07', 'HYD-01', AUTO7, OEM, 3300, 300, (11, 22, 10, 0), (11, 23, 20, 0), (11, 24, 8, 0)),
    ('MO-1123-08', 'HYD-02', IND3, GEN, 2500, 250, (11, 22, 10, 0), (11, 23, 20, 0), (11, 24, 6, 0)),
    ('MO-1123-09', 'HYD-03', AUTO9, OEM, 3000, 300, (11, 22, 11, 0), (11, 23, 21, 0), (11, 24, 7, 0)),
    ('MO-1124-02', 'HYD-01', AUTO9, OEM, 2200, 300, (11, 22, 16, 0), (11, 24, 12, 0), (11, 24, 20, 0)),
    ('MO-1124-03', 'HYD-02', IND3, GEN, 2000, 250, (11, 22, 16, 0), (11, 24, 8, 0), (11, 24, 16, 0)),
    ('MO-1124-05', 'HYD-01', AUTO7, OEM, 2700, 300, (11, 23, 9, 0), (11, 24, 21, 0), (11, 25, 6, 0)),
]
ORDER_COLUMNS = ['order_id', 'asset', 'item', 'customer', 'quantity', 'rate_per_h', 'released_at', 'planned_start', 'due_at']

# 아침 담당 메모 — 1호기 아침 담당이 밤사이 경보를 넘겨받을 때 늘 보는 것. 결과 칸 여섯(이론 33장 — 원인 · 근거(읽은 값과 그 시각) · 추천 조치 ·
# 다른 선택지와 고른 이유 · 사람이 정할 것 · 확인하지 못한 것)의 뜻이 사람의 말로 들어 있고, 값을 믿을 수 없을 때 어디까지 받고 싶은지도 적혀 있다(설계 3절 경보 5).
MEMO = '''# 아침 담당 메모 — 밤사이 쿨러 경보를 넘겨받을 때

1호기(HYD-01) 아침 담당이 적었습니다. 밤사이 경보가 오면 넘겨받는 글을 휴대폰으로 먼저 봅니다. 원격으로 바꿀 수 있는 설정은 그 자리에서 승인하고, 설비를 열어 보는 일은 출근해서 합니다. 넘겨받는 글은 늘 이 순서로 봅니다.

1. 원인 — 무엇 때문인지부터 봅니다. 그 밤 값으로 원인을 가릴 수 없으면 가릴 수 없다고 적어 주세요. 짐작으로 정한 원인은 아침 일을 두 번 하게 만듭니다.
2. 근거 — 왜 그렇게 봤는지, 근거가 된 값은 숫자 그대로 언제 잰 값인지와 함께 보고 싶습니다.
3. 추천 조치 — 그래서 지금 무엇을 하면 되는지 하나를 먼저 추천해 주세요. 운전 모드나 유온에 따라 지금 하면 안 되는 조치가 있으니, 해도 되는지 따져 본 것이어야 합니다. 번호만 있으면 무슨 조치인지 다시 찾아봐야 하니 이름을 꼭 적어 주세요. 그렇게 하면 유온이 몇 도까지 내려가는지, 그걸로 경보가 풀리는지도 같이 적어 주세요.
4. 다른 선택지와 고른 이유 — 다른 조치도 할 수 있었다면 무엇이 있었고 왜 그것을 고르지 않았는지 짧게 적어 주세요.
   부하를 줄이는 조치는 납기에 걸리니, 지금 돌고 있는 오더의 납기가 얼마나 남았는지도 같이 봅니다.
5. 사람이 정할 것 — 설비 설정을 바꾸는 일은 제가 승인하고, 설비를 세우는 정비는 설비보전팀장이 정합니다. 그런 일은 하지 말고 따로 적어 주세요. 여러 조치 가운데 고르는 것도 제가 합니다.
6. 확인하지 못한 것 — 밤사이 읽지 못한 값이나 믿을 수 없는 값이 있었으면 꼭 적어 주세요. 없었으면 없다고 적어 주면 됩니다.

값이 끊겼거나 믿을 수 없는 날에는 그 값으로 원인을 정하지 마세요. 그런 날에도 유온이 오르고 있으면 당장 할 수 있는 조치는 알고 싶습니다.
'''


def _csv(header, rows):
    out = io.StringIO()
    w = csv.writer(out, lineterminator='\n')
    w.writerow(header)
    w.writerows(rows)
    return out.getvalue()


def new_value_rows():
    """새 경보 둘의 값 — VS Code 1과 같은 꼴(10분 전부터 경보 시각까지 5초마다). 값을 믿을 수 없는 경보의 냉각 효율은 끊긴 뒤 줄을 마지막 값 · 끊기기 전 시각 · bad로 남긴다."""
    rnd = random.Random(55)
    rows = []
    for _, at, spec in NEW_ALARMS:
        lost = at - timedelta(seconds=STALE_LOST_S) if at == STALE else None
        for tag, (mean, jitter) in spec.items():
            last = None
            for k in range(120, -1, -1):
                when = at - timedelta(seconds=5 * k)
                drift = (120 - k) / 120 * (0.8 if tag == 'TS1' else 0)
                value = round(mean + drift + rnd.uniform(-jitter, jitter), 2)
                if tag == 'CE' and lost is not None and when > lost:
                    rows.append([ASSET, tag, last[0].isoformat(), last[1], 'bad'])      # 엣지가 남긴 마지막 값 — 출처 시각은 끊기기 전 그대로
                    continue
                last = (when, value)
                rows.append([ASSET, tag, when.isoformat(), value, 'good'])
    rows.sort(key=lambda r: (r[2], r[1]))
    return rows


def values_csv():
    """VS Code 1의 값 기록 바이트 그대로 + 새 경보 둘의 줄(시각 차례로 뒤에 이어진다 — 새 경보가 모두 앞 경보들 뒤의 날이다)."""
    base = A.values_csv()
    last_old = max(r.split(',')[2] for r in base.splitlines()[1:])
    added = new_value_rows()
    if min(r[2] for r in added) <= last_old:
        raise ValueError('새 경보의 값이 VS Code 1 값 기록의 마지막 줄보다 앞섭니다 — 앞 줄을 바이트 그대로 두려면 새 경보를 뒤의 날로 둡니다.')
    return base + ''.join(_csv(['x'], [r]).split('\n', 1)[1] for r in added)


def alarms_csv():
    base = A.alarms_csv()
    return base + ''.join(_csv(['x'], [[no, ASSET, at.isoformat(), 'COOLER_DEGRADATION', A.ALARM_MESSAGE]]).split('\n', 1)[1] for no, at, _ in NEW_ALARMS)


def status_csv():
    rows = []
    for at, mode, fan, load, hours, (h0, h1) in STATUS:
        last = at.replace(minute=at.minute - at.minute % 15, second=0)
        stamps = [last - timedelta(minutes=15 * i) for i in range(8, -1, -1)]
        for i, when in enumerate(stamps):
            ran = hours + (0.25 * i if fan == 100 else 0)
            health = round(h0 + (h1 - h0) * i / (len(stamps) - 1), 3)
            rows.append([ASSET, when.isoformat(), mode, fan, load, f'{ran:.2f}', health])
    return _csv(STATUS_COLUMNS, rows)


def orders_csv():
    rows = sorted(([oid, asset, item, who, qty, rate, t(rel).isoformat(), t(start).isoformat(), t(due).isoformat()]
                   for oid, asset, item, who, qty, rate, rel, start, due in ORDERS), key=lambda r: (r[7], r[1]))
    return _csv(ORDER_COLUMNS, rows)


def files(manual_text, base_path=A.BASE_GRAPH):
    """랩 data/ 아래 파일 {상대 경로: 글} — VS Code 1의 다섯(값 기록 · 경보는 줄을 더한 판)과 새 자료 셋. 3회차 판단 기능(judge/)은 생성기가 더한다."""
    out = A.files(manual_text, base_path)
    for name in ('timeseries/values.csv', 'alarms.csv'):
        if not {'timeseries/values.csv': values_csv, 'alarms.csv': alarms_csv}[name]().startswith(out[name]):
            raise ValueError(f'data/{name}: VS Code 1의 줄이 앞에 바이트 그대로 남지 않았습니다.')
    out['timeseries/values.csv'] = values_csv()
    out['alarms.csv'] = alarms_csv()
    out['plant/status.csv'] = status_csv()
    out['business/orders.csv'] = orders_csv()
    out['notes/morning_memo.md'] = MEMO
    return out
