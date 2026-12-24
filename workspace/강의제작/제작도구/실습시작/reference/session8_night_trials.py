"""8회차 하룻밤 자료의 시험 — 감지 프로그램이 낸 경보가 설계한 사건 그대로인지, 그 경보마다 매뉴얼의 증거가 맞게 갈리는지, 표 한 줄을 더하면 끊긴 설비가 잡히는지 잰다.

    python reference/session8_night_trials.py <빈 폴더> [지난밤 | 어젯밤]      # 밤마다 20초쯤. 종료 0 = 모두 통과. 돈 · LLM · Docker를 쓰지 않는다
"""
import csv
import sys
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE), str(HERE / 'session8_night')]
import data_session8_night as D  # noqa: E402
import detect  # noqa: E402

COOL, FAN, PUMP, HOT = 'COOLER_DEGRADATION', 'FAN_VIBRATION', 'PUMP_LEAKAGE', 'OVERHEAT_TRIP'
# 밤마다 나와야 하는 경보: (설비, 경보, 이른 끝, 늦은 끝) 시각 차례
EXPECT = {
    '지난밤': (D.LAST_NIGHT, [('HYD-02', COOL, '23:05', '23:15'), ('HYD-02', COOL, '01:00', '01:10'), ('HYD-09', COOL, '01:38', '01:46'), ('HYD-10', COOL, '01:38', '01:50'),
                            ('HYD-11', COOL, '01:40', '01:54'), ('HYD-12', COOL, '01:44', '01:57'), ('HYD-16', FAN, '02:18', '02:23'), ('HYD-18', PUMP, '02:20', '02:25'),
                            ('HYD-16', COOL, '02:36', '02:46'), ('HYD-16', HOT, '02:58', '03:10'), ('HYD-02', COOL, '03:25', '03:34'), ('HYD-03', FAN, '04:08', '04:16')]),
    '어젯밤': (D.TONIGHT, [('HYD-01', COOL, '23:15', '23:30'), ('HYD-11', PUMP, '00:45', '01:00'), ('HYD-13', COOL, '00:55', '01:07'), ('HYD-01', COOL, '01:45', '02:05'),
                         ('HYD-14', FAN, '02:55', '03:10'), ('HYD-14', COOL, '03:30', '04:30'), ('HYD-01', COOL, '04:35', '04:55')]),
}
# 경보 시각의 매뉴얼 증거(HM-8.4 · PU-12.3 · HX-45.3) — (태그, 구간 초, 견줌, 기준)
CHECKS = {'핀 오염: 냉각 효율': ('CE', 30, 'lt', 70), '팬 진동 정상': ('VS1', 120, 'lt', 0.9), '주변 온도 높음': ('TS4', 120, 'gte', 35), '팬 구동 불량': ('VS1', 120, 'gte', 0.9),
          '누설: 토출 압력': ('PS1', 300, 'lt', 165), '누설: 유량': ('FS1', 300, 'lt', 8.0), '냉각수 유량 부족': ('FS2', 120, 'lt', 12), '흡입 막힘: 모터 출력': ('EPS1', 300, 'lt', 2.3), '릴리프: 유량 정상': ('FS1', 300, 'gte', 8.8)}
WANT = {('지난밤', 'HYD-02', COOL): {'핀 오염: 냉각 효율': True, '팬 진동 정상': True, '주변 온도 높음': False},
        **{('지난밤', f'HYD-{n:02d}', COOL): {'핀 오염: 냉각 효율': True, '팬 진동 정상': True, '주변 온도 높음': True} for n in (9, 10, 11, 12)},
        ('지난밤', 'HYD-16', FAN): {'팬 구동 불량': True, '핀 오염: 냉각 효율': False}, ('지난밤', 'HYD-16', COOL): {'팬 구동 불량': True, '핀 오염: 냉각 효율': True, '주변 온도 높음': False},
        ('지난밤', 'HYD-18', PUMP): {'누설: 토출 압력': True, '누설: 유량': True, '흡입 막힘: 모터 출력': False, '릴리프: 유량 정상': False}, ('지난밤', 'HYD-03', FAN): {'팬 구동 불량': True, '핀 오염: 냉각 효율': False},
        ('어젯밤', 'HYD-01', COOL): {'핀 오염: 냉각 효율': True, '팬 진동 정상': True}, ('어젯밤', 'HYD-11', PUMP): {'누설: 토출 압력': True, '누설: 유량': True, '흡입 막힘: 모터 출력': False, '릴리프: 유량 정상': False},
        ('어젯밤', 'HYD-13', COOL): {'냉각수 유량 부족': True}, ('어젯밤', 'HYD-14', FAN): {'팬 구동 불량': True}, ('어젯밤', 'HYD-14', COOL): {'팬 구동 불량': True, '핀 오염: 냉각 효율': True}}
bad = []


def check(ok, text):
    print(('통과 ' if ok else '실패 ') + text)
    if not ok:
        bad.append(text)


def average(night, asset, tag, end, seconds):
    end = datetime.fromisoformat(end)
    lo, hi = (end - timedelta(seconds=seconds)).isoformat(), end.isoformat()
    with open(night / f'values/{asset}.csv', encoding='utf-8') as f:
        v = [float(r['value']) for r in csv.DictReader(f) if r['tag'] == tag and lo <= r['measured_at'] <= hi]
    return sum(v) / len(v) if v else None


def lab(root, night):
    """시험용 랩 자리 — 값은 있으면 다시 만들지 않는다."""
    folder = root / 'data/nights' / night['date']
    if not (folder / 'state.csv').exists():
        for name, text in D.night_files(night).items():
            (folder / name).parent.mkdir(parents=True, exist_ok=True)
            (folder / name).write_text(text, encoding='utf-8', newline='')
    for name, text in (('data/plant/units.csv', D.units_csv()), ('app/features/detection_rules.csv', D.RULES)):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text, encoding='utf-8', newline='')
    return folder


def trial(root, name):
    night, expect = EXPECT[name]
    folder = lab(root, night)
    alarms = detect.detect(folder, root=root)
    for a in alarms:
        print('  ', a['alarm_id'], a['asset'], a['line'], a['time'][11:19], a['pattern'], '풀림', a['cleared_at'][11:19] or '—')
    lines = detect.count_values(folder)
    check(650_000 <= lines <= 690_000, f'{name}: 값 기록 {lines:,}줄')
    got = [(a['asset'], a['pattern']) for a in alarms]
    check(got == [(u, p) for u, p, _, _ in expect], f'{name}: 경보 {len(alarms)}건이 설계한 차례 그대로')
    if got == [(u, p) for u, p, _, _ in expect]:
        late = [f'{a["asset"]} {a["time"][11:16]}' for a, (_, _, lo, hi) in zip(alarms, expect) if not lo <= a['time'][11:16] <= hi]
        check(not late, f'{name}: 울린 시각이 정한 때 안 {late}')
    for a in alarms:
        for what, want in WANT.get((name, a['asset'], a['pattern']), {}).items():
            tag, seconds, how, limit = CHECKS[what]
            v = average(folder, a['asset'], tag, a['time'], seconds)
            hit = {'lt': v < limit, 'gte': v >= limit}[how]
            check(hit == want, f'{name} {a["asset"]} {a["time"][11:16]} {what} {"맞음" if want else "어긋남"}(평균 {v:.2f}, 기준 {limit})')
    if name == '지난밤':
        ce = [average(folder, u, 'CE', f'2026-12-04T{t}:00+09:00', 300) for u in ('HYD-09', 'HYD-10', 'HYD-11', 'HYD-12') for t in ('00:30', '02:30')]
        check(max(abs(x - y) for x, y in zip(ce[::2], ce[1::2])) < 0.3, '4번 라인 네 대: 냉각 효율은 밤새 그대로 ' + ' '.join(f'{x:.1f}' for x in ce))
        amb = {u: (average(folder, u, 'TS4', '2026-12-04T01:00:00+09:00', 300), average(folder, u, 'TS4', '2026-12-04T02:30:00+09:00', 300)) for u in D.LINES['4번 라인']}
        check(all(a < 29 and b > 36 for a, b in amb.values()), '4번 라인 다섯 대: 캐비닛 온도가 함께 뛴다 ' + ' '.join(f'{u[-2:]} {a:.1f}→{b:.1f}' for u, (a, b) in amb.items()))
        after = {r['cooler_health'] for r in csv.DictReader((folder / 'status.csv').open(encoding='utf-8')) if r['asset'] == 'HYD-16' and r['operating_mode'] == '정지'}
        check(after == {'0.33'}, f'16호기: 멈춘 뒤에는 쿨러 상태가 더 바뀌지 않는다 {sorted(after)}')
        others = max(average(folder, u, 'TS4', '2026-12-04T02:30:00+09:00', 300) for u in D.UNITS if D.LINE_OF[u] != '4번 라인')
        check(others < 29.5, f'다른 라인은 더워지지 않았다(가장 높은 캐비닛 온도 {others:.1f})')
        ce3 = [average(folder, 'HYD-03', 'CE', f'2026-12-04T{t}:00+09:00', 300) for t in ('03:00', '04:10', '05:55')]
        check(ce3[0] > ce3[1] > ce3[2] > 72, '3호기: 냉각 효율이 떨어지기 시작했다 ' + ' → '.join(f'{x:.1f}' for x in ce3))
    else:
        rule = root / 'app/features/detection_rules.csv'
        rule.write_text(D.RULES + 'DATA_LOST,값이 끊김,,SILENCE > 300,0,SILENCE < 60,우리가 정함\n', encoding='utf-8', newline='')
        more = [(a['asset'], a['pattern'], a['time'][11:16]) for a in detect.detect(folder, root=root) if a['pattern'] == 'DATA_LOST']
        check(more == [('HYD-20', 'DATA_LOST', '01:17')], f'표에 한 줄을 더하면 20호기만 새로 잡힌다 {more}')
        check(len(detect.detect(folder, root=root)) == len(alarms) + 1, '다른 경보는 그대로다')
        rule.write_text(D.RULES + ''.join(f'DATA_LOST_{s},값이 끊김,,SILENCE > {s},0,SILENCE < 20,우리가 정함\n' for s in (30, 60, 120)), encoding='utf-8', newline='')
        short = [a['pattern'] for a in detect.detect(folder, root=root) if a['asset'] == 'HYD-20']
        check([short.count(f'DATA_LOST_{s}') for s in (30, 60, 120)] == [5, 3, 2], f'짧게 정할수록 금방 다시 이어진 것까지 울린다 — 30초 {short.count("DATA_LOST_30")}건 · 60초 {short.count("DATA_LOST_60")}건 · 120초 {short.count("DATA_LOST_120")}건')
        late = [r['recorded_at'][11:16] for r in csv.DictReader((folder / 'status.csv').open(encoding='utf-8')) if r['asset'] == 'HYD-20']
        check(late[-1] == '01:00', f'20호기: 통신이 끊긴 뒤에는 15분마다의 상태도 들어오지 않는다(마지막 {late[-1]})')
    # 일부러 틀리게 쓴 표를 줄 번호로 알려 주는지
    for line, word in (('X_Y,이름,,TS1 >,0,,', '읽을 수 없습니다'), ('X_Y,이름,,import os,0,,', '읽을 수 없습니다'), ('X_Y,이름,,open > 3 and TS1 > 1,0,,', None), ("X_Y,이름,,RUN_STATE > 3,0,,", '비교합니다'), ('X_Y,이름,,TS1 > 3', '칸이'), ('X_Y,이름,,__import__(1) > 3,0,,', '쓸 수 없는')):
        p = root / 'app/features/틀린표.csv'
        p.write_text(D.RULES + line + '\n', encoding='utf-8')
        try:
            detect.load_rules(p)
            said = None
        except detect.RuleError as e:
            said = str(e)
        check((said is None) == (word is None) and (word is None or (word in said and f'틀린표.csv:{len(D.RULES.splitlines()) + 1}' in said)), f'틀린 기준 「{line[:34]}」 → {said}')


    (root / 'app/features/detection_rules.csv').write_text(D.RULES + 'X_Y,이름,,PRESSURE > 3,0,,\n', encoding='utf-8', newline='')
    try:
        detect.detect(folder, root=root)
        said = None
    except detect.RuleError as e:
        said = str(e)
    check(said and 'PRESSURE' in said and '값 기록에 없는 이름' in said, f'값 기록에 없는 이름을 쓴 기준 → {said}')


if __name__ == '__main__':
    root = Path(sys.argv[1])
    for name in sys.argv[2:] or list(EXPECT):
        trial(root / name, name)
    print('실패', len(bad), *bad, sep='\n  ') if bad else print('모두 통과')
    sys.exit(bool(bad))
