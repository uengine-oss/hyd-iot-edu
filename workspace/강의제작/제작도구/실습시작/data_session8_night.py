"""8회차 실습(하룻밤에 쏟아진 경보를 에이전트 여럿과 함께 처리하기)의 하룻밤 자료 — 설비 스무 대가 밤새 5초마다 남긴 값과 그 밤의 기록.

build_session8_night.py가 부른다. 값은 가상 설비의 식(ot/plant-sim thermal.step · hydcommon.plant_model)을 1초마다 그대로 돌려 5초 평균으로 적고, 아래 SCRIPT가
설비마다 밤새 무엇이 어떻게 바뀌었는지(쿨러 상태 · 팬 벨트 · 누설 · 주변 온도 · 설정)만 정한다. 경보는 여기서 정하지 않는다 — 감지 프로그램(session8_night/detect.py)이 이
값을 감지 기준 표와 견주어 낸다. 경보가 설계대로 나오는지는 reference/session8_night_trials.py가 잰다.

설비 스무 대 = 네 라인 × 다섯 대(2 · 4 · 5 · 6번 라인). 1 ~ 4 · 8호기는 앞 회차 그대로이고(2번 라인), 9 ~ 23호기는 새로 짓는다. 3번 라인의 5 · 6호기는 다른 회사 설비라
센서 이름이 달라(2회차의 주제) 이 담당의 몫에서 뺐고, 7호기는 보관 중인 예비다. 라인마다 한 대(4 · 8 · 13 · 17 · 23)는 물로 식히는 HPP-45B라 쿨러 팬이 없다.

지난밤(2026-12-03 목 23:00 ~ 12-04 금 06:00)의 사건 다섯과 경보 열두 건(작업 폴더 새짜임8/설계.md 「지난밤」):
  ① 4번 라인 9 · 10 · 11 · 12호기 쿨러 경보 네 건 — 그 라인의 환기 팬이 멈춰 주변이 더워졌다. 냉각 효율은 밤새 그대로다. 물로 식히는 13호기는 똑같이 더워졌는데 조용하다
  ② 5번 라인 16호기 팬 진동 → 쿨러 → 과열 정지 — 팬 벨트가 늘어나 미끄러졌다. 한 설비에서 이어진다
  ③ 2번 라인 2호기 쿨러 경보 세 번 — 핀 오염. 팬을 최대로 올리면 풀리고 되돌리면 다시 울린다. 핀 세척은 이미 요청돼 있다
  ④ 5번 라인 18호기 펌프 내부 누설 — 16호기와 같은 라인에 2분 차이로 울렸지만 상관이 없다
  ⑤ 2번 라인 3호기 팬 진동 — 16호기가 간 길의 첫걸음. 냉각 효율이 조금씩 떨어지기 시작했다
"""
import csv
import io
import random
import sys
from datetime import datetime, timedelta, timezone

from lab_package import system_root

KST = timezone(timedelta(hours=9))
STEP_S = 5
NIGHT_H = 7                                                      # 23:00 ~ 06:00
LINES = {'2번 라인': ('HYD-01', 'HYD-02', 'HYD-03', 'HYD-04', 'HYD-08'),
         '4번 라인': ('HYD-09', 'HYD-10', 'HYD-11', 'HYD-12', 'HYD-13'),
         '5번 라인': ('HYD-14', 'HYD-15', 'HYD-16', 'HYD-17', 'HYD-18'),
         '6번 라인': ('HYD-19', 'HYD-20', 'HYD-21', 'HYD-22', 'HYD-23')}
WATER = ('HYD-04', 'HYD-08', 'HYD-13', 'HYD-17', 'HYD-23')        # HPP-45B — 수냉 열교환기
UNITS = [u for us in LINES.values() for u in us]
LINE_OF = {u: line for line, us in LINES.items() for u in us}
AIR_TAGS = ('TS1', 'CE', 'VS1', 'TS4', 'PS1', 'FS1', 'EPS1')              # 공랭 HPP-45A가 남기는 값
WATER_TAGS = ('TS1', 'TS2', 'FS2', 'TS4', 'PS1', 'FS1')           # 수냉 HPP-45B — 팬이 없어 VS1 · CE 대신 출구 유온과 냉각수 유량
DIGITS = {'TS1': 2, 'TS2': 2, 'TS4': 2, 'CE': 1, 'VS1': 3, 'PS1': 1, 'FS1': 2, 'FS2': 2, 'EPS1': 2}
SENSOR_NOISE = {'TS1': 0.03, 'TS2': 0.03, 'CE': 0.12, 'VS1': 0.004}      # 5초 평균에 얹는 계기 흔들림(설비 식의 흔들림은 thermal.step이 갖는다)

# ───────────── 밤마다 설비에 일어난 일 — 이름 → [(23:00부터 지난 분, 값) …] 사이는 직선으로 잇는다 ─────────────
# health = 쿨러 상태(0~1), wear = 팬 벨트 · 베어링의 떨림, leak = 주 펌프 내부 누설, amb = 주변 온도(캐비닛 온도 TS4 = amb + 3), fan · load = 설정(%) — 설정은 그 분에 바로 바뀐다
# silent_from = 이 분부터 값이 하나도 들어오지 않는다(통신이 끊김), gaps = 잠깐 끊겼다가 다시 이어진 곳 [(23:00부터 지난 초, 끊긴 초) …]
QUIET = {'health': 0.97, 'wear': 0.0, 'leak': 0.0, 'amb': 25.0, 'fan': 60.0, 'load': 90.0}


def at(h, m):
    """밤의 시각 → 23:00부터 지난 분."""
    return ((h - 23) % 24) * 60 + m


def hot(peak, start, reach):
    """환기 팬이 멈춘 뒤 주변 온도 — start에 멈추고, 차츰 느려지며 reach분 뒤 거의 peak까지 오른다."""
    share = (0, .33, .55, .70, .80, .87, .915, .945, .965, .98, .99)
    return [(0, 25.0), (start, 25.0)] + [(start + reach * i / 10, 25.0 + (peak - 25.0) * s) for i, s in enumerate(share) if i] + [(420, peak)]


LAST_NIGHT = {
    'date': '2026-12-03',
    'units': {
        'HYD-02': {'ts1': 51.2, 'health': 0.62, 'load': 90, 'amb': 25.0,
                   'fan': [(0, 60), (at(23, 14), 100), (at(0, 49), 60), (at(1, 9), 100), (at(3, 14), 60), (at(3, 34), 100)]},
        'HYD-03': {'health': [(0, 0.97), (at(3, 20), 0.97), (420, 0.88)], 'wear': [(0, 0.05), (at(3, 0), 0.12), (at(4, 13), 0.66), (420, 0.98)]},
        'HYD-09': {'health': 0.82, 'load': 86, 'amb': hot(36.0, at(1, 24), 38)},
        'HYD-10': {'health': 0.81, 'load': 85, 'amb': hot(36.0, at(1, 24), 44)},
        'HYD-11': {'health': 0.82, 'load': 84, 'amb': hot(35.8, at(1, 24), 50)},
        'HYD-12': {'health': 0.80, 'load': 83, 'amb': hot(35.4, at(1, 24), 58)},
        'HYD-13': {'amb': hot(35.8, at(1, 24), 46)},
        'HYD-16': {'load': 90, 'health': [(0, 0.96), (at(2, 20), 0.96), (at(2, 45), 0.44), (at(2, 52.9), 0.44), (at(2, 58), 0.33), (420, 0.33)],      # 02:58:15에 멈춘다. 멈춘 뒤에는 쿨러 상태가 더 바뀌지 않는다. 멈춘 때(02:45의 0.44)와 아침(0.33)의 예상 유온이 58.3 · 65.9 ℃로 갈리는 것이 4편의 장면이다
                   'wear': [(0, 0.04), (at(1, 30), 0.10), (at(2, 22), 0.68), (at(3, 12), 1.16), (420, 1.16)]},
        'HYD-18': {'load': 90, 'leak': [(0, 0.03), (at(1, 30), 0.06), (at(2, 7), 0.112), (at(2, 17), 0.133), (at(2, 41), 0.150), (420, 0.158)]},
    },
}


# 어젯밤(2026-12-09 수 23:00 ~ 12-10 목 06:00) — 답안지가 없는 밤. 마지막 편에서 학생이 처음 본다(작업 폴더 새짜임8/설계.md 「오늘 밤」).
#   ① 2번 라인 1호기 핀 오염 — 팬을 올리면 풀리고 되돌리면 다시 운다(지난밤 2호기와 같은 꼴이지만 아직 요청한 정비가 없다)
#   ② 4번 라인 13호기 냉각수 유량 부족 — 물로 식히는 설비에서 처음 보는 경보   ③ 4번 라인 11호기 펌프 내부 누설 — 13호기와 같은 라인에서 8분 차이로 울리지만 상관이 없다.
#      코드가 「같은 사건일 수도 있음」으로 표시하고, 1편에서 만든 확인 에이전트가 두 설비의 값을 읽어 따로 둔다(지난밤 4번 라인은 묶었다)
#   ④ 5번 라인 14호기 팬 벨트 — 진동이 오르고 유온이 따라 오른다. 팬을 올렸다가 되돌린 운전이 없다. 06:00에 62.6도이고 그대로 가면 09:23에 멈추는 값(65도)에 닿는다
#      (여덟 시 회의에서 먼저 꺼내 바로 세우면 늦지 않고, 지난밤 3호기의 08:29와 겹쳐 들리지 않는다 — 2026-12-24)
#   6번 라인 20호기 — 01:12부터 값이 하나도 들어오지 않는다. 지금 감지 기준 표로는 경보가 울리지 않는다. 그 앞에 네 번 잠깐(40 ~ 150초) 끊겼다가 다시 이어졌다 — 마지막 편에서 몇 분 끊기면 알릴지
#      정할 때, 짧게 정할수록 금방 이어진 것까지 울린다(30초 12건 · 60초 10건 · 120초 9건 · 300초 8건). 점검 기록의 「표시등이 가끔 꺼졌다 켜짐」이 이것이다
TONIGHT = {
    'date': '2026-12-09',
    'units': {
        'HYD-01': {'ts1': 46.5, 'health': 0.64, 'load': 90, 'amb': 25.0,
                   'fan': [(0, 60), (at(23, 27), 100), (at(1, 34), 60), (at(2, 1), 100), (at(4, 24), 60), (at(4, 50), 100)]},
        'HYD-11': {'load': 90, 'leak': [(0, 0.05), (at(0, 20), 0.09), (at(0, 47), 0.133), (at(1, 20), 0.146), (420, 0.152)]},
        'HYD-13': {'coolant': [(0, 17.8), (at(0, 10), 17.5), (at(0, 55), 10.6), (420, 9.9)]},
        'HYD-14': {'load': 90, 'health': [(0, 0.95), (at(3, 5), 0.95), (at(4, 20), 0.575), (420, 0.553)], 'wear': [(0, 0.06), (at(2, 10), 0.14), (at(3, 2), 0.67), (420, 0.82)]},
        'HYD-20': {'silent_from': at(1, 12), 'gaps': [(41 * 60 + 10, 45), (67 * 60 + 30, 100), (93 * 60, 40), (112 * 60 + 20, 150)]},      # 23:41:10 · 00:07:30 · 00:33:00 · 00:52:20
    },
}


# 답을 아는 지난 밤 둘 — 4편에서 검토를 붙이기 전과 뒤를 잴 때만 쓴다(data/past/). 그 뒤에 실제로 어떻게 됐는지 정비팀이 알고 있다. 조사한 답과 순서는 실제 모델이 낸 것을 session8_night/past/에 담아 준다.
#   11월 26일(목) — 15호기 팬 벨트로 멈춤(먼저 고친다) · 19호기 핀 오염(납기가 가깝다) · 21호기 펌프 누설. 21호기는 압력이 밤새 같은 빠르기로 떨어져 아침 9시쯤이면 멈추는 값(130 bar)에 닿는다 → 미루면 안 된다
#   11월 30일(월) — 17호기 냉각수 유량 부족 · 1호기 펌프 누설(납기가 가깝다) · 22호기 팬 진동. 22호기는 진동이 한 번 오른 뒤 밤새 그대로다 → 미뤄도 된다
KNOWN_NIGHTS = [{
    'date': '2026-11-26',
    'units': {
        'HYD-15': {'load': 90, 'health': [(0, 0.96), (at(0, 50), 0.96), (at(1, 16), 0.44), (at(1, 42), 0.33), (420, 0.33)],
                   'wear': [(0, 0.05), (at(0, 5), 0.10), (at(0, 55), 0.68), (at(1, 42), 1.12), (420, 1.12)]},
        'HYD-19': {'ts1': 46.5, 'health': 0.63, 'load': 90, 'amb': 25.0,
                   'fan': [(0, 60), (at(23, 30), 100), (at(2, 40), 60), (at(3, 6), 100)]},
        'HYD-21': {'load': 90, 'leak': [(0, 0.03), (at(1, 0), 0.06), (420, 0.275)]},
    },
}, {
    'date': '2026-11-30',
    'units': {
        'HYD-01': {'load': 90, 'leak': [(0, 0.05), (at(2, 0), 0.09), (at(2, 30), 0.135), (at(3, 10), 0.150), (420, 0.158)]},
        'HYD-17': {'coolant': [(0, 17.9), (at(3, 20), 17.6), (at(4, 0), 10.8), (420, 10.2)]},
        'HYD-22': {'load': 88, 'wear': [(0, 0.06), (at(23, 40), 0.12), (at(0, 30), 0.70), (420, 0.70)]},
    },
}]


def value_at(spec, minute, step=False):
    if not isinstance(spec, list):
        return float(spec)
    if minute <= spec[0][0]:
        return float(spec[0][1])
    for (m0, v0), (m1, v1) in zip(spec, spec[1:]):
        if minute < m1:
            return float(v0) if step else v0 + (v1 - v0) * (minute - m0) / (m1 - m0)
    return float(spec[-1][1])


def model():
    """가상 설비의 식 — 시스템 코드(main 브랜치)를 그대로 불러 쓴다."""
    root = system_root()
    for p in (root / 'common', root / 'ot/plant-sim'):
        if str(p) not in sys.path:
            sys.path.insert(0, str(p))
    from hydcommon import plant_model
    from plantsim import thermal
    return thermal, plant_model


def begin_of(night):
    return datetime.fromisoformat(night['date'] + 'T23:00:00').replace(tzinfo=KST)


def small(rnd, asset):
    """멀쩡한 설비도 한 대마다 조금씩 다르다 — 쿨러 상태 · 부하 · 주변 온도."""
    return {'health': round(rnd.uniform(0.94, 1.0), 3), 'load': rnd.choice((86, 88, 90, 90, 92)), 'amb': round(rnd.uniform(24.2, 25.6), 1)}


def simulate(night, asset):
    """설비 하나의 밤 → (값 줄 [(시각, 태그, 값)], 상태 줄 [(시각, 가동 상태, 까닭, 팬, 부하)], 15분마다의 상태 [(시각, 팬, 부하, 팬 100% 시간, 쿨러 상태)])."""
    thermal, m = model()
    rnd = random.Random(f'{night["date"]} {asset}')
    spec = QUIET | small(rnd, asset) | night['units'].get(asset, {})
    begin, water = begin_of(night), asset in WATER
    get = lambda name, minute: value_at(spec[name], minute, step=name in ('fan', 'load'))
    s = thermal.UnitState(rng=rnd)
    s.t_amb, s.fan_pct, s.load_pct, s.cooler_health = get('amb', 0), get('fan', 0), get('load', 0), get('health', 0)
    s.ts1 = spec.get('ts1') or m.steady_ts1(s.load_pct, 0, s.fan_pct, s.cooler_health, True, s.t_amb)
    lost = lambda s: s >= spec.get('silent_from', NIGHT_H * 60 + 1) * 60 or any(a <= s < a + long for a, long in spec.get('gaps', ()))      # 통신이 끊겨 값도 상태도 들어오지 않는 때
    running, reason, rows, state, status, full = True, '', [], [], [], float(spec.get('full_before', 0))
    state.append((begin, 'RUN', '', s.fan_pct, s.load_pct))
    tags = WATER_TAGS if water else AIR_TAGS
    total = {t: 0.0 for t in tags}
    for sec in range(NIGHT_H * 3600 + STEP_S):
        minute = sec / 60
        fan, load = get('fan', minute), get('load', minute)
        when = begin + timedelta(seconds=sec)
        if running and (fan, load) != (s.fan_pct, s.load_pct):
            s.fan_pct, s.load_pct = fan, load
            state.append((when, 'RUN', '', fan, load))
        s.t_amb, s.cooler_health, s.leak, s.bearing_wear = get('amb', minute), get('health', minute), get('leak', minute), get('wear', minute)
        if sec % 900 == 0 and not lost(sec):
            status.append((when, 'RUN' if running else 'TRIP', s.fan_pct, s.load_pct, round(full, 2), round(s.cooler_health, 3)))
        full = full + 1 / 3600 if running and s.fan_pct >= 100 else 0.0
        thermal.step(s, 1.0, running)
        if running:
            why = 'OVERTEMP' if s.ts1 >= m.TRIP_TS1 else 'LOW_PRESSURE' if s.ps1 < m.TRIP_PS1 else 'HIGH_VIBRATION' if s.vs1 >= m.TRIP_VS1 else ''
            if why:
                running, reason = False, why
                state.append((when, 'TRIP', why, s.fan_pct, s.load_pct))
        now = water_values(s, spec, minute, rnd) if water else {'TS1': s.ts1, 'CE': s.ce, 'VS1': s.vs1, 'TS4': s.ts4, 'PS1': s.ps1, 'FS1': s.fs1, 'EPS1': s.eps1}
        for t in tags:
            total[t] += now[t]
        if sec % STEP_S == STEP_S - 1:
            stamp = begin + timedelta(seconds=sec - STEP_S + 1)
            if not lost(sec):
                rows += [(stamp, t, round(total[t] / STEP_S + rnd.gauss(0, SENSOR_NOISE.get(t, 0)), DIGITS[t])) for t in tags]
            total = {t: 0.0 for t in tags}
    return rows, state, status


def water_values(s, spec, minute, rnd):
    """수냉 HPP-45B — 냉각수로 식혀 주변 온도의 영향을 받지 않는다(HX-45.2의 정상값: 유온 46 · 출구 유온 44 · 냉각수 유량 18 · 토출 압력 190 · 유량 11).
    coolant = 냉각수 유량(L/min)을 밤새 바꿀 때만 준다 — 유량이 줄면 유온과 출구 유온이 오른다."""
    flow = value_at(spec.get('coolant', 18.0), minute)
    target = 46.0 + max(0.0, 16.0 - flow) * 2.1
    s.ts1 = target if minute == 0 else s.ts1
    s.w = getattr(s, 'w', target)
    s.w += (target - s.w) / 700
    n = rnd.gauss(0, 1)
    out = {'TS1': s.w, 'TS2': s.w - 2.0 - 0.1 * max(0.0, flow - 18.0), 'FS2': flow + 0.12 * n, 'TS4': s.ts4, 'PS1': 190.0 + 0.4 * n, 'FS1': 11.0 + 0.05 * n}
    return out


def _csv(header, rows):
    out = io.StringIO()
    w = csv.writer(out, lineterminator='\n')
    w.writerow(header)
    w.writerows(rows)
    return out.getvalue()


def units_csv():
    return _csv(['asset', 'line', 'model', 'cooling'], [[u, LINE_OF[u], 'HPP-45B' if u in WATER else 'HPP-45A', '물로 식힘' if u in WATER else '팬으로 식힘'] for u in UNITS])


STATE_COLUMNS = ['asset', 'changed_at', 'run_state', 'trip_reason', 'fan_speed_pct', 'pump_load_pct']
STATUS_COLUMNS = ['asset', 'recorded_at', 'operating_mode', 'fan_speed_pct', 'pump_load_pct', 'fan_full_speed_hours', 'cooler_health']


def night_files(night, only=None):
    """그 밤의 자료 {밤 폴더 기준 경로: 글} — 값 기록(설비마다 한 파일) · 상태가 바뀐 기록 · 15분마다의 설비 상태(앞 회차 판단 기능이 읽는 꼴)."""
    out, state, status = {}, [], []
    iso = lambda t: t.isoformat()
    for asset in only or UNITS:
        rows, st, ss = simulate(night, asset)
        out[f'values/{asset}.csv'] = _csv(['asset', 'tag', 'measured_at', 'value', 'quality'], [[asset, t, iso(w), v, 'good'] for w, t, v in rows])
        state += [[asset, iso(w), run, why, f'{fan:g}', f'{load:g}'] for w, run, why, fan, load in st]
        status += [[asset, iso(w), '원격 자동' if run == 'RUN' else '정지', f'{fan:g}', f'{load:g}', f'{full:.2f}', health] for w, run, fan, load, full, health in ss]
    out['state.csv'] = _csv(STATE_COLUMNS, sorted(state, key=lambda r: (r[1], r[0])))
    out['status.csv'] = _csv(STATUS_COLUMNS, sorted(status, key=lambda r: (r[1], r[0])))
    return out


# ───────────── 감지 기준 표(학생 랩의 app/features/detection_rules.csv) ─────────────
RULES = '''# 감지 기준 표 — 한 줄이 기준 하나다. 조건이 hold_s초 동안 이어지면 경보가 울린다. 쓸 수 있는 이름은 app/utils/detect.py 맨 위 설명에 있다
pattern,name,model,condition,hold_s,clear,source
COOLER_DEGRADATION,쿨러 성능 저하,HPP-45A,TS1 > 55 and CE < 70 and slope(TS1) > 0,60,TS1 < 52 and slope(TS1) <= 0,HM-8.3
COOLER_DEGRADATION,쿨러 성능 저하,HPP-45B,TS1 > 55 and TS2 > 52 and slope(TS1) > 0,60,TS1 < 52 and slope(TS1) <= 0,HX-45.2
PUMP_LEAKAGE,펌프 내부 누설,HPP-45A,RUN_STATE == 'RUN' and LOAD >= 80 and PS1 < 165 and FS1 < 8.0,300,PS1 >= 168 and FS1 >= 8.0,PU-12.2
FAN_VIBRATION,팬 진동 상승,HPP-45A,VS1 > 1.2 and slope(VS1) > 0,60,VS1 < 1.1,PM-2.9
OVERHEAT_TRIP,과열 정지,,TRIP_REASON == 'OVERTEMP',0,RUN_STATE == 'RUN',HM-8.3
LOW_PRESSURE_TRIP,저압 정지,,TRIP_REASON == 'LOW_PRESSURE',0,RUN_STATE == 'RUN',PU-12.2
HIGH_VIBRATION_TRIP,고진동 정지,,TRIP_REASON == 'HIGH_VIBRATION',0,RUN_STATE == 'RUN',설비 보호 설정
'''
