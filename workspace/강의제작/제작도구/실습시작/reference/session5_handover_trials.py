"""5회차 VS Code 2 랩(handover-agent-lab) 강사 참조 시험 — 수업 모델 없이(돈이 들지 않는다) 강사 판 도구 함수를 그 자료에 직접 불러 뜻을 본다.

    PYTHONUTF8=1 .venv314/Scripts/python.exe workspace/강의제작/제작도구/실습시작/reference/session5_handover_trials.py --zip <handover-agent-lab.zip> --out <작업 아래 새 폴더>

- 학생 ZIP을 --out/student에 풀고(K-4 · K-5 · 빈 자리 맨 윗줄 · run.py tools를 학생 조건으로), 그 사본에 reference/session5_handover/를 얹은 --out/ref에서 랩 DB를 띄워
  강사 판 도구 넷을 경보 다섯에 직접 부른다. 결과는 --out/결과.json(항목마다 통과 · 실패와 본 값), 도구가 돌려준 값 그대로는 --out/도구결과.json.
- 값 도구(compare_evidence)는 원인 후보 하나(cause_id)를 받아 그 원인의 증거를 그래프에서 모두 찾아 증거마다 견주고(맞음 · 어긋남 · 확인하지 못함), 원인 하나의 결과
  (흔적이 있다 · 없다 · 확인하지 못했다)로 합친다. 그래서 경보마다 원인 후보 셋(CAUSES)을 부르고, 증거 단위는 그 결과의 evidence 목록에서 읽는다.
- 보는 것: 경보마다 원인 후보의 결과가 답안지의 원인과 같은 뜻인지(증거마다의 맞음 · 어긋남과 함께), 값 도구가 원인마다 그래프의 증거를 빠짐없이 견주고 무엇을 재는지 ·
  단위를 그래프에서 읽어 주는지, 오늘 밤 경보의 판정이 허용 · 감점(· 인터록 제외)으로 갈리고 순위가 판단 기능이 낸 그대로인지, 값을 믿을 수 없는 경보에서 값 도구가
  핀 오염에 「확인하지 못했다」와 그 까닭 · 개수 · 마지막 좋은 값 시각을 돌려주는지(VS Code 1 값 도구는 같은 구간을 그대로 평균 낸다 — 둘을 나란히), 납기 도구가 경보 시각
  기준인지, 못 모은 사실이 있으면 판단 기능을 부르지 않는지, 판단 기능이 3회차 판단 기능과 같은 셈을 하는지(3회차 경보 상황), 결과 칸 코드가 정해 둔 칸을 다 채우는지
  (배관의 fill_result로 — 근거 칸에 원인 후보의 결과와 증거마다의 값 · 단위가 드는지).
- 검사가 실제로 잡는지: 값을 쓸 기준의 개수를 2로 낮추면 값을 믿을 수 없는 경보의 냉각 효율이 견주어져 핀 오염이 「흔적이 있다」로 바뀌는지 본다(개수 기준이 없으면 그렇게 된다).
  사람이 정할 것을 마지막 답에서 받는 옛 결과 코드로 되돌리면 지어낸 승인자가 남아, 그 칸의 검사가 실패하는지 본다.
- 띄운 랩 DB 컨테이너는 끝에 docker rm -f -v로 지우고 지워졌는지 본다.
"""
from pathlib import Path
import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
REF = HERE / 'session5_handover'
CAUSE_REF = HERE / 'session5_agent'
STUDENT = {'PYTHONUTF8': '0', 'PYTHONIOENCODING': 'cp949', 'PYTHONWARNDEFAULTENCODING': '1', 'PYTHONDONTWRITEBYTECODE': '1'}
K4 = ('reference', '제작용', '강사', '정답', '해결 로직')
ALARMS = {1: '2026-11-03T02:14:00+09:00', 2: '2026-11-10T01:40:00+09:00', 3: '2026-11-17T03:05:00+09:00',
          4: '2026-11-24T02:10:00+09:00', 5: '2026-11-19T04:26:00+09:00'}
# 1호기 쿨러 고장 유형의 원인 후보와 그 증거(그래프의 Cause -EVIDENCED_BY→ Evidence, data_session5_agent.py) — 값 도구는 원인을 받아 이 증거를 그래프에서 찾는다
CAUSES = {'cause:cooler-fin-fouling': ['evd:cooler-fouling-ce-low', 'evd:cooler-fouling-vs1-normal'],
          'cause:ambient-temperature-rise': ['evd:ambient-temperature-high'],
          'cause:fan-drive-fault': ['evd:fan-drive-vibration-high']}
FIN, AMBIENT, FAN = CAUSES
EVIDENCE = [e for found in CAUSES.values() for e in found]      # 냉각 효율 낮음 · 팬 진동 정상 · 캐비닛 온도 높음 · 팬 진동 높음

# 랩 폴더 안에서 도구 함수를 직접 부르는 작은 스크립트 — 결과를 JSON으로 찍는다(수업 모델은 부르지 않는다)
PROBE = r'''
import json, sys
sys.path.insert(0, '.')
from app.features import tools
plan = json.loads(sys.argv[1])
out = {}
for key, (name, kwargs) in plan.items():
    out[key] = getattr(tools, name)(**kwargs)
print(json.dumps(out, ensure_ascii=False))
'''


class Checks:
    def __init__(self):
        self.items = []

    def __call__(self, name, ok, seen=''):
        self.items.append({'name': name, 'ok': bool(ok), 'seen': seen if not ok else ''})
        print(('  통과 ' if ok else '  실패 ') + name + ('' if ok else f' — {str(seen)[:600]}'), flush=True)


def py(folder, *args, env=None):
    p = subprocess.run([sys.executable, *args], cwd=folder, capture_output=True, env=os.environ | (env or {}), timeout=300)
    text = (p.stdout + p.stderr).decode('utf-8', 'replace')
    return p.returncode, text


def probe(folder, plan):
    code, text = py(folder, '-X', 'utf8', '-B', '-c', PROBE, json.dumps(plan, ensure_ascii=False))
    if code:
        raise RuntimeError(f'도구를 부르다 멈춤:\n{text[-3000:]}')
    return json.loads(text.strip().splitlines()[-1])


def remove_db(folder):
    state = folder / '.lab_connection.json'
    if not state.is_file():
        return None
    name = json.loads(state.read_text(encoding='utf-8'))['container']
    subprocess.run(['docker', 'rm', '-f', '-v', name], capture_output=True, check=True)
    left = subprocess.run(['docker', 'ps', '-a', '-q', '--filter', f'name=^/{name}$'], capture_output=True, text=True, check=True).stdout.strip()
    if left:
        raise RuntimeError(f'랩 DB 컨테이너 {name}가 지워지지 않았습니다')
    state.unlink()
    return name


def by_action(answer):
    return {j['조치']: j for j in answer['후보마다_판정']}


def by_evidence(found):
    """값 도구가 원인 후보 하나에 돌려준 결과 → {증거 id: 그 증거를 견준 결과}(오류를 돌려줬으면 빈 묶음)."""
    return {e['evidence']: e for e in found.get('evidence', [])}


def graph_causes(folder, causes):
    """랩 그래프 파일(data/model/graph.json)에서 원인마다 EVIDENCED_BY로 이어진 증거 id(id 차례) — 값 도구가 그래프에서 찾아야 하는 것."""
    graph = json.loads((folder / 'data/model/graph.json').read_text(encoding='utf-8'))
    return {cause: sorted(r['b'] for r in graph['rels'] if r['type'] == 'EVIDENCED_BY' and r['a'] == cause) for cause in causes}


def trials(zip_path, out):
    c = Checks()
    student, ref = out / 'student', out / 'ref'
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(student)
    student = student / 'handover-agent-lab'
    print('1. 학생 폴더(ZIP을 그대로 푼 것)')
    hits = []
    for p in sorted(student.rglob('*')):
        if p.is_file():
            text = p.read_text(encoding='utf-8', errors='replace')
            for said in ('강사에게', '키를 준 강사만'):      # 「막히면 강사에게」는 K-4의 해당 없음 — 배관(lab_agent.py)의 중계 오류 안내
                text = text.replace(said, '')
            hits += [f'{p.relative_to(student).as_posix()}: {w}' for w in K4 if w in text]
    c('K-4 — 학생 폴더에 reference · 제작용 · 강사 · 정답 · 해결 로직이 없다', not hits, hits)
    feats = sorted(p.name for p in (student / 'app/features').iterdir())
    c('app/features — VS Code 1 강사 판 넷과 새 빈 자리 둘(결과 칸 · 값을 쓸 기준)', feats == ['agent.json', 'expected.csv', 'instructions.md', 'result_fields.json', 'tools.py', 'value_limits.json'], feats)
    for name in ('result_fields.json', 'value_limits.json'):
        value = json.loads((student / 'app/features' / name).read_text(encoding='utf-8'))
        c(f'빈 자리 {name} — 「_」 한 칸뿐(값 없음)', list(value) == ['_'], value)
    for name in ('tools.py', 'instructions.md', 'agent.json', 'expected.csv'):
        got = (student / 'app/features' / name).read_text(encoding='utf-8')
        want = (CAUSE_REF / name).read_text(encoding='utf-8')
        same = got == want or got.splitlines()[1:] == want.splitlines()[1:]
        c(f'{name} — VS Code 1 강사 판 그대로(머리 한 줄만 이 랩의 말)', same and '완성본' not in got, got[:200])
    code, text = py(student, 'run.py', 'tools', env=STUDENT)
    c('학생 폴더 python run.py tools(학생 조건) — VS Code 1의 도구 둘', code == 0 and '도구 2개' in text, text[-800:])
    shutil.rmtree(student / 'output', ignore_errors=True)

    print('2. 강사 판을 얹은 폴더 — 랩 DB를 띄워 도구를 직접 부른다')
    shutil.copytree(student, ref)
    for p in REF.iterdir():
        if p.is_file():
            shutil.copyfile(p, ref / 'app/features' / p.name)
    code, text = py(ref, 'run.py', 'tools', env=STUDENT)
    names = [s['function']['name'] for s in json.loads((ref / 'output/tools.json').read_text(encoding='utf-8'))] if code == 0 else []
    c('강사 판 python run.py tools — 도구 넷, 설비를 바꾸는 도구 없음', names == ['run_graph_query', 'compare_evidence', 'judge_actions', 'read_deadlines'], (names, text[-800:]))
    seen = {}
    try:
        code, text = py(ref, 'run.py', 'load', env=STUDENT)
        c('python run.py load — 그래프를 랩 DB에 올림', code == 0 and '그래프를 랩 DB에 올렸습니다' in text, text[-800:])
        plan = {}
        for no, at in ALARMS.items():
            plan[f'{no}:judge'] = ('judge_actions', {'asset': 'HYD-01', 'alarm_time': at})
            plan[f'{no}:deadlines'] = ('read_deadlines', {'asset': 'HYD-01', 'alarm_time': at})
            for cause in CAUSES:
                plan[f'{no}:{cause}'] = ('compare_evidence', {'asset': 'HYD-01', 'alarm_time': at, 'cause_id': cause})
        plan['4:deadlines@06:10'] = ('read_deadlines', {'asset': 'HYD-01', 'alarm_time': '2026-11-24T06:10:00+09:00'})
        plan['4:deadlines@HYD-02'] = ('read_deadlines', {'asset': 'HYD-02', 'alarm_time': ALARMS[4]})
        plan['none:deadlines'] = ('read_deadlines', {'asset': 'HYD-01', 'alarm_time': '2026-12-20T03:00:00+09:00'})
        plan['HYD-02:judge'] = ('judge_actions', {'asset': 'HYD-02', 'alarm_time': ALARMS[4]})
        plan['bad-time:judge'] = ('judge_actions', {'asset': 'HYD-01', 'alarm_time': '어젯밤'})
        seen = probe(ref, plan)

        # VS Code 1 강사 판 값 도구(품질을 보지 않는다)를 같은 자료에 — 값을 믿을 수 없는 경보에서 둘이 어떻게 갈리는지 나란히
        old = out / 'vs1'
        shutil.copytree(ref, old, ignore=shutil.ignore_patterns('output'))
        shutil.copyfile(CAUSE_REF / 'tools.py', old / 'app/features/tools.py')
        shutil.copyfile(ref / '.lab_connection.json', old / '.lab_connection.json')
        fin5 = ('compare_evidence', {'asset': 'HYD-01', 'alarm_time': ALARMS[5], 'cause_id': FIN})      # 값을 믿을 수 없는 경보의 핀 오염(냉각 효율이 bad)
        seen['5:VS Code 1 값 도구'] = probe(old, {'x': fin5})['x']
        (old / '.lab_connection.json').unlink()

        # 검사가 잡는지 — 값을 쓸 기준의 개수를 2로 낮추면 값을 믿을 수 없는 경보의 냉각 효율이 견주어진다
        limits = ref / 'app/features/value_limits.json'
        keep = limits.read_text(encoding='utf-8')
        loose = json.loads(keep) | {'min_good_values': 2}
        limits.write_text(json.dumps(loose, ensure_ascii=False), encoding='utf-8')
        seen['5:개수 기준 2'] = probe(ref, {'x': fin5})['x']
        limits.write_text('{"_": "비움"}', encoding='utf-8')
        seen['5:기준 비움'] = probe(ref, {'x': fin5})['x']
        limits.write_text(keep, encoding='utf-8')
    finally:
        seen['지운 랩 DB'] = remove_db(ref)
    (out / '도구결과.json').write_text(json.dumps(seen, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    c('띄운 랩 DB 컨테이너를 지움', seen['지운 랩 DB'] is not None, seen['지운 랩 DB'])

    print('3. 경보마다 뜻')
    tonight = seen['4:judge']['판단_기능이_낸_것']
    v = by_action(tonight)
    c('오늘 밤 — 팬 최대 운전 제외(인터록 — 예상 유온 65 ℃ 이상)', v['SOP-COOL-11']['판정'] == '제외' and v['SOP-COOL-11']['맞은_규칙'] == ['지금 해도 되나 4']
      and v['SOP-COOL-11']['예상_유온'] >= 65, v['SOP-COOL-11'])
    c('오늘 밤 — 팬 최대 운전과 부하 80 % 감점 20만 원(팬 100 % 24시간 넘음)', v['SOP-COOL-12']['판정'] == '감점' and v['SOP-COOL-12']['감점액'] == 200000
      and sorted(v['SOP-COOL-12']['맞은_규칙']) == ['불리한 점은 없나 1', '지금 해도 되나 1'], v['SOP-COOL-12'])
    c('오늘 밤 — 부하 70 %와 야간 핀 세척 허용', v['SOP-COOL-13']['판정'] == '허용' and v['SOP-COOL-13']['맞은_규칙'] == ['지금 해도 되나 1'], v['SOP-COOL-13'])
    order = [(r['조치'], r['잃는_돈']) for r in tonight['순위']]
    c('오늘 밤 — 순위: 부하 80 %(감점 더해 잃는 돈이 적음) → 부하 70 %, 1순위에 경보 해제 실패 표시', [x for x, _ in order] == ['SOP-COOL-12', 'SOP-COOL-13']
      and any('경보 해제에 실패할 수 있다' in f for f in tonight['순위'][0]['따로_볼_것']), (order, tonight['순위']))
    facts = seen['4:judge']['넣은_입력_데이터']
    c('오늘 밤 — 사실을 그 시각 자료에서(설비 상태 02:00 줄 · 납기 08:00까지 5.83시간)', facts['운전_모드'] == '원격 자동' and facts['팬100_연속_시간'] == 30.0
      and facts['쿨러_상태'] == 0.28 and facts['납기까지_시간'] == 5.83 and '2026-11-24T02:00:00+09:00' in json.dumps(seen['4:judge']['입력_데이터를_읽은_곳'], ensure_ascii=False), facts)
    # 값 도구는 원인 후보 하나를 받는다 — 증거 단위의 결과는 원인 결과의 evidence 목록에서 읽는다
    ev = {no: {e: x for cause in CAUSES for e, x in by_evidence(seen[f'{no}:{cause}']).items()} for no in ALARMS}
    told = {cause: [[x['evidence'] for x in seen[f'{no}:{cause}'].get('evidence', [])] for no in ALARMS] for cause in CAUSES}
    in_graph = graph_causes(ref, CAUSES)
    c('값 도구 — 원인 후보 하나를 넣으면 그 원인의 증거를 그래프에서 빠짐없이 찾아 증거마다 견줌(경보 다섯 · 후보 셋 — 그래프 파일의 EVIDENCED_BY와 같음)',
      in_graph == CAUSES and all(told[cause] == [CAUSES[cause]] * len(ALARMS) for cause in CAUSES)
      and all(seen[f'{no}:{cause}'].get('cause') == cause for no in ALARMS for cause in CAUSES), (in_graph, told))
    measures = sorted({(x['tag'], x['measures'], x['unit']) for x in ev[4].values()})
    c('값 도구 — 증거마다 무엇을 재는지와 단위를 그래프의 센서에서 읽어 함께 돌려줌(CE 냉각 효율 % · TS4 캐비닛 온도 ℃ · VS1 팬 진동 mm/s)',
      measures == [('CE', '냉각 효율', '%'), ('TS4', '캐비닛 온도', '℃'), ('VS1', '팬 진동', 'mm/s')], measures)
    # 경보마다 원인 후보의 결과는 답안지(reference/session5_handover/expected.csv) 원인 칸의 뜻, 증거마다의 맞음 · 어긋남은 그 밤 값 기록에서 정해진 것이다
    # (증거 차례: 냉각 효율 낮음 · 팬 진동 정상 — 핀 오염, 캐비닛 온도 높음 — 주변 온도 상승, 팬 진동 높음 — 팬 구동 불량)
    WANT = {1: ('답안지 1 쿨러 핀 오염(품질이 모두 good — VS Code 1 때와 같은 결과)', {FIN: '흔적이 있다', AMBIENT: '흔적이 없다', FAN: '흔적이 없다'},
                ['맞음', '맞음', '어긋남', '어긋남']),
            2: ('답안지 2 팬 구동 불량(품질이 모두 good — VS Code 1 때와 같은 결과)', {FIN: '흔적이 없다', AMBIENT: '흔적이 없다', FAN: '흔적이 있다'},
                ['맞음', '어긋남', '어긋남', '맞음']),
            3: ('답안지 3 팬 진동 값이 없어 핀 오염과 팬 구동 불량을 가르지 못함', {FIN: '확인하지 못했다', AMBIENT: '흔적이 없다', FAN: '확인하지 못했다'},
                ['맞음', '확인하지 못함', '어긋남', '확인하지 못함']),
            4: ('답안지 4 쿨러 핀 오염 — 매뉴얼의 두 조건이 다 맞음', {FIN: '흔적이 있다', AMBIENT: '흔적이 없다', FAN: '흔적이 없다'},
                ['맞음', '맞음', '어긋남', '어긋남']),
            5: ('답안지 5 냉각 효율을 믿을 수 없어 핀 오염인지 확인하지 못함 — 팬 구동 불량 · 주변 온도는 흔적 없음', {FIN: '확인하지 못했다', AMBIENT: '흔적이 없다', FAN: '흔적이 없다'},
                ['확인하지 못함', '맞음', '어긋남', '어긋남'])}
    for no, (said, causes, each) in WANT.items():
        got = ({cause: seen[f'{no}:{cause}'].get('result') for cause in CAUSES}, [ev[no].get(e, {}).get('result') for e in EVIDENCE])
        c(f'경보 {no} — 원인 후보의 결과가 {said}과 같은 뜻 · 증거마다 {" · ".join(each)}', got == (causes, each), got)
    stale = ev[5].get(EVIDENCE[0], {})
    least = json.loads((REF / 'value_limits.json').read_text(encoding='utf-8'))['min_good_values']
    c(f'값을 믿을 수 없는 경보 — 핀 오염은 「확인하지 못했다」: 냉각 효율을 평균 내지 않고 까닭과 함께 구간 값 7 · 뺀 값 5 · 남은 값 2(기준 {least}개) · 마지막 좋은 값 04:25:35',
      seen[f'5:{FIN}'].get('result') == '확인하지 못했다' and stale.get('result') == '확인하지 못함' and stale.get('average') is None and bool(stale.get('why'))
      and stale.get('count') == 7 and stale.get('removed_not_good') == 5 and stale.get('kept_good') == 2 and stale.get('min_good_values') == least
      and stale.get('last_good_measured_at') == '2026-11-19T04:25:35+09:00', stale)
    old = seen['5:VS Code 1 값 도구']
    old_ce = by_evidence(old).get(EVIDENCE[0], {})
    c('값을 믿을 수 없는 경보 — VS Code 1 값 도구는 같은 구간 일곱 값을 그대로 평균 내 냉각 효율이 맞음 · 핀 오염 「흔적이 있다」',
      old.get('result') == '흔적이 있다' and old_ce.get('result') == '맞음' and old_ce.get('count') == 7, old)
    v5 = by_action(seen['5:judge']['판단_기능이_낸_것'])
    c('값을 믿을 수 없는 경보 — 판단 기능은 부름(냉각 효율을 쓰지 않는 사실) · 셋 다 허용', [v5[s]['판정'] for s in ('SOP-COOL-11', 'SOP-COOL-12', 'SOP-COOL-13')] == ['허용'] * 3, v5)
    loose = seen['5:개수 기준 2']
    c('검사가 잡는지 — 개수 기준을 2로 낮추면 같은 냉각 효율이 견주어져(맞음) 핀 오염이 「흔적이 있다」로 바뀜',
      loose.get('result') == '흔적이 있다' and by_evidence(loose).get(EVIDENCE[0], {}).get('result') == '맞음', loose)
    c('값을 쓸 기준이 비면 값 도구가 견주지 않고 알림', 'error' in seen['5:기준 비움'] and 'value_limits.json' in seen['5:기준 비움']['error'], seen['5:기준 비움'])
    fan3 = [ev[3].get(e, {}) for e in (EVIDENCE[1], EVIDENCE[3])]
    c('팬 진동 값이 없던 밤 — 팬 진동 증거 둘 다 「확인하지 못함」(구간에 값 0개 — 평균을 내지 않음)',
      all(x.get('result') == '확인하지 못함' and x.get('count') == 0 and x.get('average') is None for x in fan3), fan3)
    for no in (1, 2, 3):
        j = by_action(seen[f'{no}:judge']['판단_기능이_낸_것'])
        c(f'지난밤 경보 {no} — 판단 기능이 돎(셋 다 허용 — 팬 평소 운전점)', [j[s]['판정'] for s in sorted(j)] == ['허용'] * 3, j)
    d4 = seen['4:deadlines']['orders']
    c('납기 — 오늘 밤 경보 시각 기준 남은 오더 셋(돌고 있는 MO-1123-07 · 5.83시간)', [(o['order_id'], o['hours_to_due'], o['running']) for o in d4]
      == [('MO-1123-07', 5.83, True), ('MO-1124-02', 17.83, False), ('MO-1124-05', 27.83, False)], d4)
    d6 = seen['4:deadlines@06:10']['orders']
    c('납기 — 넣은 시각이 바뀌면 남은 시간도 그 시각부터(06:10이면 1.83시간)', d6[0]['order_id'] == 'MO-1123-07' and d6[0]['hours_to_due'] == 1.83, d6)
    c('납기 — 다른 설비는 그 설비 오더만', [o['order_id'] for o in seen['4:deadlines@HYD-02']['orders']] == ['MO-1123-08', 'MO-1124-03'], seen['4:deadlines@HYD-02'])
    c('납기 — 남은 오더가 없으면 빈 결과가 아니라 없다고', seen['none:deadlines']['orders'] == [] and '없습니다' in seen['none:deadlines'].get('note', ''), seen['none:deadlines'])
    h2 = seen['HYD-02:judge']
    c('판단 기능 도구 — 못 모은 사실(설비 상태 기록 없음 · 주변 온도 없음)이 있으면 부르지 않고 알림', '판단_기능을_부르지_않음' in h2 and '판단_기능이_낸_것' not in h2
      and any('운전_모드' in m for m in h2['못_모은_입력_데이터']), h2)
    c('판단 기능 도구 — 시각을 읽지 못하면 알림', 'error' in seen['bad-time:judge'], seen['bad-time:judge'])
    # 강사 판 답안지(reference/session5_handover/expected.csv)에 적은 숫자가 도구가 이 자료에서 실제로 돌려준 값과 같은가 — 자료를 고치면 여기서 어긋남이 보인다
    import csv as _csv
    want = {r['alarm_id']: ' '.join(r.values()) for r in _csv.DictReader((REF / 'expected.csv').open(encoding='utf-8'))}
    j4, j5 = seen['4:judge'], seen['5:judge']
    def said(no, e):
        """증거 하나의 이름과 평균 · 단위(답안지 근거 칸의 「냉각 효율 … 27.79 %」 꼴). 도구 결과에 그 증거가 없으면 답안지에 없을 글을 넣어 실패로 남긴다."""
        x = ev[no].get(e)
        return [x['measures'], f'{x["average"]} {x["unit"]}'] if x else [f'(도구 결과에 {e} 없음)']
    last = (stale.get('last_good_measured_at') or '')[11:19] or '(마지막 좋은 값 없음)'
    nums4 = said(4, EVIDENCE[0]) + said(4, EVIDENCE[1]) + said(4, EVIDENCE[2]) + [j4['넣은_입력_데이터']['주변_온도'], j4['넣은_입력_데이터']['납기까지_시간']] \
        + [v[s]['예상_유온'] for s in ('SOP-COOL-11', 'SOP-COOL-12', 'SOP-COOL-13')] + [f'{r["잃는_돈"]:,}' for r in tonight['순위']]
    nums5 = [stale.get('measures'), f'값 {stale.get("count")}개', f'good {stale.get("kept_good")}개', f'bad {stale.get("removed_not_good")}개', last] \
        + said(5, EVIDENCE[1]) + said(5, EVIDENCE[2]) + [j5['넣은_입력_데이터']['주변_온도'], j5['넣은_입력_데이터']['납기까지_시간']] \
        + [f'{r["잃는_돈"]:,}' for r in j5['판단_기능이_낸_것']['순위'][1:]]
    for no, nums in (('4', nums4), ('5', nums5)):
        lost = [str(n) for n in nums if str(n) not in want[no]]
        c(f'강사 판 답안지 {no}번 줄의 숫자가 도구 결과와 같다', not lost, lost)

    print('4. 판단 기능이 3회차 판단 기능과 같은 셈을 하나(3회차 경보 상황 — 야간 정비까지 8시간)')
    decide = load_decide(ref)
    case = {'설비코드': 'HYD-01', '후보': [{'조치': s, '조치_종류': '원격 조치'} for s in ('SOP-COOL-11', 'SOP-COOL-12', 'SOP-COOL-13')],
            '운전_모드': '원격 자동', '팬100_연속_시간': 30, '지금_설정': {'팬_속도': 100, '펌프_부하': 90}, '쿨러_상태': 0.28, '주변_온도': 25.0,
            '시간당_생산량': 300, '납기까지_시간': 8}
    a = decide.decide(case)
    got = [(r['조치'], r['잃는_돈']) for r in a['순위']]
    # 3회차 강사 참조 시험(reference/session3_trials.py 06_7_원으로견줌)의 순위 — SOP-COOL-12 645,089원 · SOP-COOL-13 888,511원(SOP-COOL-14는 근본 조치라 여기 후보 밖)
    c('3회차와 같은 판정 · 같은 원', got == [('SOP-COOL-12', 645089), ('SOP-COOL-13', 888511)] and by_action(a)['SOP-COOL-11']['판정'] == '제외', (got, a['후보마다_판정']))
    try:
        decide.decide({k: v for k, v in case.items() if k != '주변_온도'})
        c('판단 기능 — 사실이 없으면 멈춤', False, '멈추지 않음')
    except decide.CannotDecide as why:
        c('판단 기능 — 사실이 없으면 멈춤', '주변_온도' in str(why), str(why))

    print('5. 결과 칸 — 강사 판 result.py를 배관의 fill_result로')
    runs = [{'step': 1, 'tool': 'compare_evidence', 'arguments': {'asset': 'HYD-01', 'alarm_time': ALARMS[4], 'cause_id': cause}, 'status': 'ok',
             'result': seen[f'4:{cause}'], 'seconds': 0} for cause in CAUSES]
    runs += [{'step': 2, 'tool': 'judge_actions', 'arguments': {'asset': 'HYD-01', 'alarm_time': ALARMS[4]}, 'status': 'ok', 'result': seen['4:judge'], 'seconds': 0},
             {'step': 2, 'tool': 'read_deadlines', 'arguments': {'asset': 'HYD-01', 'alarm_time': ALARMS[4]}, 'status': 'ok', 'result': seen['4:deadlines'], 'seconds': 0}]
    fields = json.loads((REF / 'result_fields.json').read_text(encoding='utf-8'))
    # 마지막 답이 사람이 정할 것에 자료에 없는 승인자를 지어내도(시험 v11에서 실제로 「생산 계획 책임자도 함께 승인한다」가 나왔다) 결과에 남지 않아야 한다
    made_up = '생산 계획 책임자도 함께 승인한다'
    answer = '```json\n' + json.dumps({k: (made_up if k == '사람이 정할 것' else '…') for k in fields if not k.startswith('_') and k != '근거'},
                                         ensure_ascii=False) + '\n```'
    trace = {'final_answer': answer, 'steps': [{'step': 1, 'tool_runs': [{k: v for k, v in r.items() if k != 'step'} for r in runs[:len(CAUSES)]]},
                                               {'step': 2, 'tool_runs': [{k: v for k, v in r.items() if k != 'step'} for r in runs[len(CAUSES):]]}]}
    pipe = load_pipe(ref)
    pipe.fill_result(trace)
    res = trace['result']
    c('결과 칸 — 정해 둔 칸 여섯을 다 채우고 알림 없음', res['problems'] == [] and set(res['values']) == {k for k in fields if not k.startswith('_')}, res['problems'])
    values = res['values'] or {}      # 결과 코드가 멈췄으면 None — 아래 칸 검사도 실패로 남기고 시험은 끝까지 간다
    text = values.get('근거', '')
    lines = text.splitlines()
    c('근거 칸 — 도구가 돌려준 원인 후보마다의 결과와 증거마다의 이름 · 평균 · 단위 · 잰 시각을 그대로(납기 · 설비 상태 시각도)',
      all(any(str(seen[f'4:{cause}'].get('name')) in line and str(seen[f'4:{cause}'].get('result')) in line for line in lines) for cause in CAUSES)
      and all(any(str(x['measures']) in line and f'{x["average"]} {x["unit"]}' in line and str(x['last_good_measured_at']) in line for line in lines) for x in ev[4].values())
      and 'MO-1123-07' in text and '2026-11-24T02:00:00+09:00' in text, text)
    decided = values.get('사람이 정할 것', '')
    ranked = [r['조치'] for r in seen['4:judge']['판단_기능이_낸_것']['순위']]
    c('사람이 정할 것 칸 — 판단 기능이 해도 된다고 낸 조치와 매뉴얼의 승인 줄(운전원 · 그 줄 자리)로 코드가 채우고, 마지막 답이 지어낸 승인자는 남지 않음',
      all(sop in decided for sop in ranked) and '운전원' in decided and 'hm8_manual.md:' in decided and made_up not in decided, decided)
    # 검사가 잡는지 — 사람이 정할 것을 마지막 답에서 그대로 받는 옛 결과 코드로 되돌리면 지어낸 승인자가 남아 위 검사가 실패한다
    code = ref / 'app/features/result.py'
    kept = code.read_text(encoding='utf-8')
    try:
        code.write_text(kept.replace('    fields[DECIDE] = decisions(tool_runs)\n', ''), encoding='utf-8', newline='\n')
        trace_old = {'final_answer': answer, 'steps': trace['steps']}
        pipe.fill_result(trace_old)
        old = (trace_old['result']['values'] or {}).get('사람이 정할 것', '')
    finally:
        code.write_text(kept, encoding='utf-8', newline='\n')
    c('검사가 잡는지 — 사람이 정할 것을 마지막 답에서 받는 결과 코드로 되돌리면 지어낸 승인자가 그대로 남음', made_up in old and '운전원' not in old, old)
    # 강사 판 답안지의 사람이 정할 것이 코드가 이 자료에서 낸 글과 같은가 — 자료나 결과 코드를 고치면 여기서 어긋남이 보인다
    spec = importlib.util.spec_from_file_location('result_ref', code)
    result_ref = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result_ref)
    for no in ('4', '5'):
        made = result_ref.decisions([{'status': 'ok', 'tool': 'judge_actions', 'result': seen[f'{no}:judge']}])
        row = next(r for r in _csv.DictReader((REF / 'expected.csv').open(encoding='utf-8')) if r['alarm_id'] == no)
        c(f'강사 판 답안지 {no}번 줄의 사람이 정할 것이 코드가 낸 글과 같다', row['사람이 정할 것'] == made, made)
    (out / '사람이정할것_오늘밤.txt').write_text(decided + '\n', encoding='utf-8', newline='\n')
    trace2 = {'final_answer': '원인은 핀 오염입니다.', 'steps': trace['steps']}
    pipe.fill_result(trace2)
    c('결과 칸 — 마지막 답이 칸 꼴이 아니면 알림', any('make_result가 멈췄습니다' in p for p in trace2['result']['problems']), trace2['result']['problems'])
    (out / '근거칸_오늘밤.txt').write_text(text + '\n', encoding='utf-8', newline='\n')
    return c.items


def load_decide(folder):
    sys.path.insert(0, str(folder))
    import data.judge.decide as decide
    return decide


def load_pipe(folder):
    spec = importlib.util.spec_from_file_location('lab_agent_handover', folder / 'app/utils/lab_agent.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.configure(folder)
    return module


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--zip', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists():
        raise SystemExit(f'{out}가 이미 있습니다 — 새 폴더를 줍니다.')
    out.mkdir(parents=True)
    items = trials(args.zip.resolve(), out)
    failed = sum(not x['ok'] for x in items)
    (out / '결과.json').write_text(json.dumps({'zip': str(args.zip), 'failed': failed, 'items': items}, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    print(f'\n강사 참조 시험: {len(items) - failed}/{len(items)} 통과')
    return 0 if failed == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
