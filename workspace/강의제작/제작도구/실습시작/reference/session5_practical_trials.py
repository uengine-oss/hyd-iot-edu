"""5회차 실전반 덧붙임 두 랩의 강사 참조 시험 — 수업 모델 없이(돈이 들지 않는다) 강사 판 도구 함수를 그 자료에 직접 부른다(session5_handover_trials.py의 꼴).

    PYTHONUTF8=1 .venv314/Scripts/python.exe workspace/강의제작/제작도구/실습시작/reference/session5_practical_trials.py \\
        --labs <cause-agent-lab.zip · handover-agent-lab.zip이 든 폴더> --addons <두 「_실전반덧붙임.zip」이 든 폴더> --out <작업 아래 새 폴더>

- 실전반은 통합반과 같은 실습 ZIP을 받고 덧붙임 단계에서 실전반 덧붙임 ZIP을 풀어 넣는다(코딩랩 K-10, build_session5_projects 머리). 학생 ZIP을 --out/student에,
  덧붙임까지 푼 사본을 --out/student-addon에 두고 견준다 — 덧붙임은 정해 둔 새 파일(data_session5_practical.ADDON)뿐이고 학생 폴더의 파일을 하나도 바꾸지
  않는지, 실습 ZIP에 덧붙임 자료가 없는지, 학생 폴더 · 덧붙임에 답이 없는지(K-4). 일부러 깨뜨려 검사가 잡는지도 본다 — 실전반 실습 ZIP에 덧붙임 파일이 새어 들면
  same_zip이, 덧붙임이 학생 파일을 바꿔 넣거나 그래프에 같은 id가 두 번 들면 check_addon이 멈추고, 덧붙임 전 add-unit(두 반 공통 코드)은 자료가 없다며 멈춘다.
  그리고 실전반 강사 판(reference/session5_practical.files)이 통합반 강사 판과 정해 둔 파일(CHANGED)에서만 다른지.
- cause: 통합반 그래프에서 쿨러 고장 유형이 오일 쿨러에만 이어지는지(4호기 수냉 열교환기에는 없음). 학생 ZIP에 실전반 강사 판을 얹어 랩 DB를 띄우고
  ① 덧붙임을 풀기 전에는 1호기 경보 셋의 값 도구 결과와 그래프 쿼리가 통합반과 같고 경보 6을 돌릴 수 없는지, ② 덧붙임 ZIP을 풀어 넣고 python run.py add-unit을
  돌리면 경보 · 값 기록 · 그래프에 8호기가 더해지고 랩 DB에 올라가며 한 번 더 돌려도 파일이 그대로인지, ③ 그 뒤에도 1호기 경보 셋의 값 도구 결과가 그대로인지, ④ 8호기 경보 6에서 강사 판 도구가 무엇을 돌려주는지
  (열교환기 증거 셋 · 1호기 쿨러 증거를 8호기에 견줄 때), 설비로 좁힌 쿼리와 측정 기록의 첫 쿼리(설비로 좁히지 않음)가 무엇을 주는지,
  ⑤ python run.py agent 6이 경보를 찾고 수업 모델을 부르기 전(키 · 답 기록 없음)에서 멈추는지 본다. 지시 글에 1호기에만 맞는 말이 없는지 보고, 일부러 넣으면 잡는지 본다.
- handover: 실전반 강사 판 납기 도구가 남은 오더 사이의 틈과 정비 하나의 정지 시간(정비 표준 작업)이 그 틈에 들어가는지를 경보 시각 기준으로 돌려주는지,
  정지 시간이 없는 정비 · 남은 오더가 없는 때에 짐작하지 않는지, 정지 시간을 바꾸면 고르는 틈이 따라 바뀌는지(그 숫자가 코드에 박히지 않았나 — 코딩랩 길 5 표 ①),
  결과 칸 코드가 보전팀장 칸까지 여덟 칸을 다 채우는지 본다.
- 결과는 --out/결과.json(항목마다 통과 · 실패와 본 값), 도구가 돌려준 값 그대로는 --out/도구결과.json. 띄운 랩 DB 컨테이너는 끝에 docker rm -f -v로 지우고 지워졌는지 본다.
  수업 모델은 부르지 않는다 — 랩 폴더에 .env를 두지 않아 agent는 키가 없다고 멈춘다.
"""
from pathlib import Path
import argparse
import csv
import filecmp
import importlib.util
import io
import json
import re
import shutil
import sys
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import session5_handover_trials as T      # noqa: E402 — 같은 꼴의 도움 함수(py · probe · remove_db · Checks · STUDENT · K4)
import session5_practical as R            # noqa: E402
import data_session5_practical as DP      # noqa: E402
import build_session5_projects as B       # noqa: E402 — 덧붙임 ZIP 이름 꼬리(ADDON)

LABS = {'cause': 'cause-agent-lab', 'handover': 'handover-agent-lab'}
AT = {1: '2026-11-03T02:14:00+09:00', 2: '2026-11-10T01:40:00+09:00', 3: '2026-11-17T03:05:00+09:00', 4: '2026-11-24T02:10:00+09:00',
      5: '2026-11-19T04:26:00+09:00', 6: DP.ALARM_AT.isoformat()}
HM8 = ['evd:cooler-fouling-ce-low', 'evd:cooler-fouling-vs1-normal', 'evd:ambient-temperature-high', 'evd:fan-drive-vibration-high']
HX = ['evd:hx-coolant-flow-low', 'evd:hx-scale-fs2-normal', 'evd:hx-scale-ts2-high']
OIL_COOLERS = ['HYD-01:cooler', 'HYD-02:cooler', 'HYD-03:cooler', 'HYD-05:cooler', 'HYD-06:cooler']     # 바탕 그래프에서 이름이 「오일 쿨러」인 구성 요소
DATA = ['data/alarms.csv', 'data/timeseries/values.csv', 'data/model/graph.json']
# 측정 기록(작업/2026-12-08_통합5-실습-새로짜기/측정/결과/1회/trace/alarm-1.json)에서 수업 모델이 맨 처음 보낸 쿼리 그대로 — 설비로 좁히지 않는다
MEASURED_FIRST = ("MATCH (s:Symptom)-[:INDICATES]->(f:FailureMode) OPTIONAL MATCH (c:Cause)-[:CAUSES]->(f) OPTIONAL MATCH (f)-[:OCCURS_IN]->(comp:Component) "
                  "RETURN s.id, s.name, f.id, f.name, comp.id, collect(DISTINCT c.id + ' ' + c.name) AS causes")
SCOPED = ("MATCH (a:Asset {{id: '{asset}'}})-[:HAS_COMPONENT]->(:Component)<-[:OCCURS_IN]-(f:FailureMode)<-[:CAUSES]-(c:Cause) "
          "RETURN f.id, collect(c.id) ORDER BY f.id")
# 지시 글에서 1호기에만 맞는 말 — 설비 번호 · 1호기 쿨러의 값 이름과 부품 · HM-8의 기준 숫자 · HM-8의 조치 번호. 스키마의 「(id 예: …)」 괄호 속 예시는 뺀다.
ONLY_UNIT1 = re.compile(r'HYD-\d+|(?<![A-Za-z0-9])(?:VS1|CE|TS4)(?![A-Za-z0-9])|팬|핀|냉각 효율|캐비닛|SOP-(?:FAN|COOL)-\d+|(?<![\d.])(?:70|0\.9|35)(?![\d.])')


def unpack(zip_path, dest):
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(dest)
    return dest / Path(zip_path).stem


def tree(folder):
    return {p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file()}


def only_unit1(text):
    """지시 글에서 1호기에만 맞는 말을 찾는다 — 주석 줄과 스키마의 「(id 예: …)」 괄호 속은 뺀다."""
    body = re.sub(r'<!--.*?-->', '', text, flags=re.S)
    body = re.sub(r'\(id 예: [^)]*\)', '', body)
    return sorted({m.group(0) for m in ONLY_UNIT1.finditer(body)})


def occurs(graph):
    """구성 요소 id → 그 구성 요소에 OCCURS_IN으로 이어진 고장 유형 id 묶음."""
    out = {}
    for r in graph['rels']:
        if r['type'] == 'OCCURS_IN':
            out.setdefault(r['b'], set()).add(r['a'])
    return out


def window_results(values_text, asset, tag, at_iso, windows, test):
    """값 기록 글에서 구간마다 평균을 내 test(평균)의 참 · 거짓 — 정하지 못한 구간 · 기준을 어떻게 잡아도 결과가 같은지 본다."""
    from datetime import datetime, timedelta
    end = datetime.fromisoformat(at_iso)
    rows = [r for r in csv.DictReader(io.StringIO(values_text)) if r['asset'] == asset and r['tag'] == tag]
    out = {}
    for w in windows:
        picked = [float(r['value']) for r in rows if end - timedelta(seconds=w) <= datetime.fromisoformat(r['measured_at']) <= end]
        out[w] = (round(sum(picked) / len(picked), 2), test(sum(picked) / len(picked)))
    return out


def unpack_addon(zip_path, parent):
    """덧붙임 ZIP을 실습 ZIP을 풀었던 자리(parent — 랩 폴더의 부모)에 푼다(학생이 하는 그대로 — 같은 이름의 파일은 바뀐다)."""
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(parent)


def kept_in_front(old, new, graph=False):
    """바꾼 판(new)이 통합반 판(old)을 그대로 앞에 두고 뒤에만 이었는가 — 그래프는 노드 · 관계를 차례 그대로, 글은 바이트 그대로."""
    if graph:
        a, b = json.loads(old), json.loads(new)
        return b['nodes'][:len(a['nodes'])] == a['nodes'] and b['rels'][:len(a['rels'])] == a['rels'] and len(b['nodes']) > len(a['nodes'])
    return new.startswith(old) and len(new) > len(old)


def with_reference(student, dest, files):
    shutil.copytree(student, dest, ignore=shutil.ignore_patterns('output'))
    for name, text in files.items():
        (dest / 'app/features' / name).write_text(text, encoding='utf-8', newline='\n')
    return dest


def load_and_probe(folder, plan, c, label):
    """랩 DB를 띄워 그래프를 올리고 도구를 부른 뒤 컨테이너를 지운다."""
    try:
        code, text = T.py(folder, 'run.py', 'load', env=T.STUDENT)
        c(f'{label} — python run.py load(학생 조건)', code == 0 and '그래프를 랩 DB에 올렸습니다' in text, text[-600:])
        seen = T.probe(folder, plan)
    finally:
        gone = T.remove_db(folder)
    c(f'{label} — 띄운 랩 DB 컨테이너를 지움', gone is not None, gone)
    return seen


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def trials(labs_dir, addons_dir, out):
    c = T.Checks()
    seen_all = {}
    print('1. 학생 폴더(실습 ZIP을 그대로 푼 것)와 실전반 덧붙임 ZIP')
    student, addon_zip = {}, {}
    for key, name in LABS.items():
        student['통합반', key] = unpack(labs_dir / (name + '.zip'), out / 'student')
        addon_zip[key] = addons_dir / (name + B.ADDON + '.zip')
        shutil.copytree(student['통합반', key], out / 'student-addon' / name)
        unpack_addon(addon_zip[key], out / 'student-addon')
        student['실전반', key] = out / 'student-addon' / name
    for key, name in LABS.items():
        a, b = student['통합반', key], student['실전반', key]
        ta, tb = tree(a), tree(b)
        want = DP.ADDON[key]
        with zipfile.ZipFile(addon_zip[key]) as z:
            inside = sorted(z.namelist())
        guide = name + B.ADDON + '_guide.html'      # 그 단계의 가이드 — ZIP 맨 위(풀면 랩 폴더 옆, 실습 가이드와 같은 자리)
        c(f'K-10 {key} — 덧붙임 ZIP 안은 {name}/ 아래 정해 둔 새 파일과 맨 위 그 단계의 가이드뿐(풀면 랩 폴더에 합쳐짐)',
          inside == sorted([f'{name}/{n}' for n in want] + [guide]), inside)
        diff = sorted(n for n in ta & tb if not filecmp.cmp(a / n, b / n, shallow=False))
        c(f'K-10 {key} — 덧붙임을 풀어도 학생 폴더의 파일은 하나도 바뀌지 않고 정해 둔 새 파일만 더해짐', not diff and tb - ta == set(want) and not ta - tb,
          (diff, sorted(tb - ta)))
        c(f'K-10 {key} — 실습 ZIP(두 반 같은 한 벌)에 덧붙임 자료가 없음', not any(n in ta for n in want) and not (a / DP.NEW).exists(), sorted(ta)[:5])
        hits = []
        for p in sorted(b.rglob('*')):
            if p.is_file():
                text = p.read_text(encoding='utf-8', errors='replace')
                for said in ('강사에게', '키를 준 강사만'):
                    text = text.replace(said, '')
                hits += [f'{p.relative_to(b).as_posix()}: {w}' for w in T.K4 if w in text]
        c(f'K-4 {key} 실전반 — 학생 폴더에 reference · 제작용 · 강사 · 정답 · 해결 로직이 없다', not hits, hits)
        ref_i = {name: (R.BASE[key] / name).read_text(encoding='utf-8') for name in R.NAMES[key]}
        ref_p = R.files(key)
        changed = sorted(n for n in ref_i if ref_i[n] != ref_p[n])
        c(f'실전반 강사 판 {key} — 통합반 강사 판과 다른 파일은 덧붙임이 바꾸는 것뿐 {list(R.CHANGED[key])}', changed == sorted(R.CHANGED[key]), changed)

    print('1-1. 일부러 깨뜨려 검사가 잡는지 — 두 반 ZIP 견주기 · 덧붙임 검사')
    for key, name in LABS.items():
        zip_i = labs_dir / (name + '.zip')
        twin = out / 'broken' / f'{name}-practical.zip'
        twin.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(zip_i, twin)
        try:
            B.same_zip(twin, zip_i)
            same = ''
        except ValueError as why:
            same = str(why)
        c(f'{key} — 같은 바이트의 실습 ZIP은 same_zip을 지남', same == '', same)
        with zipfile.ZipFile(zip_i) as z, zipfile.ZipFile(twin, 'w') as w:
            for n in z.namelist():
                w.writestr(n, z.read(n))
            w.writestr(f'{name}/{DP.ADDON[key][0]}', 'leaked\n')      # 실전반 실습 ZIP에 덧붙임 자료 한 파일이 새어 든 꼴
        try:
            B.same_zip(twin, zip_i)
            same = ''
        except ValueError as why:
            same = str(why)
        c(f'검사가 잡는지 — {key} 실전반 실습 ZIP에 덧붙임 파일 하나가 새어 들면 same_zip이 그 항목을 대며 멈춤', DP.ADDON[key][0] in same, same[:300])
        data = {p.relative_to(student['통합반', key] / 'data').as_posix(): p.read_text(encoding='utf-8')
                for p in (student['통합반', key] / 'data').rglob('*') if p.is_file()}
        addon = {n.removeprefix(f'{name}/'): zipfile.ZipFile(addon_zip[key]).read(n).decode('utf-8') for n in zipfile.ZipFile(addon_zip[key]).namelist()
                 if n.startswith(f'{name}/')}      # 랩 폴더에 합쳐지는 자료만(맨 위 가이드는 뺀다)
        try:
            B.check_addon(key, data, addon)
            ok = ''
        except ValueError as why:
            ok = str(why)
        c(f'{key} — 지은 덧붙임은 check_addon을 지남', ok == '', ok)
        bad = dict(addon) | {'data/alarms.csv': data['alarms.csv'] + '9,HYD-09,x,y,z\n'}      # 덧붙임이 학생 파일을 바꿔 넣는 꼴(v2의 꼴)
        try:
            B.check_addon(key, data, bad)
            stopped = ''
        except ValueError as why:
            stopped = str(why)
        c(f'검사가 잡는지 — {key} 덧붙임이 학생 폴더의 파일(data/alarms.csv)을 바꿔 넣으면 check_addon이 멈춤', '정해 둔 것과 다릅니다' in stopped or '이미 있습니다' in stopped, stopped[:300])
    cause_addon = {n.removeprefix('cause-agent-lab/'): zipfile.ZipFile(addon_zip['cause']).read(n).decode('utf-8')
                   for n in zipfile.ZipFile(addon_zip['cause']).namelist() if n.startswith('cause-agent-lab/')}
    cdata = {p.relative_to(student['통합반', 'cause'] / 'data').as_posix(): p.read_text(encoding='utf-8')
             for p in (student['통합반', 'cause'] / 'data').rglob('*') if p.is_file()}
    broken_graph = dict(cause_addon)
    g = json.loads(broken_graph[DP.NEW + 'graph.json'])
    g['nodes'].append(json.loads(json.dumps(g['nodes'][0])))      # 같은 id의 노드가 두 번 — add-unit이 더하지 않고 멈춰야 한다
    broken_graph[DP.NEW + 'graph.json'] = json.dumps(g, ensure_ascii=False)
    try:
        B.check_addon('cause', cdata, broken_graph)
        stopped = ''
    except Exception as why:      # noqa: BLE001 — add-unit 계획의 Stop이든 생성기의 ValueError든 멈추기만 하면 된다
        stopped = f'{type(why).__name__}: {why}'
    c('검사가 잡는지 — 덧붙임 그래프에 같은 id의 노드가 두 번 들면 check_addon(add-unit 계획)이 멈춤', '두 번' in stopped, stopped[:300])
    code, text = T.py(student['통합반', 'cause'], 'run.py', 'add-unit', env=T.STUDENT)
    c('덧붙임 전(통합반 그대로) python run.py add-unit은 「나중에 받은 설비 자료가 없습니다」로 멈추고 파일을 바꾸지 않음(두 반 공통 코드)',
      code != 0 and '나중에 받은 설비 자료가 없습니다' in text and not (student['통합반', 'cause'] / DP.NEW).exists()
      and all((student['통합반', 'cause'] / t_).read_text(encoding='utf-8') == (out / 'student-addon' / 'cause-agent-lab' / t_).read_text(encoding='utf-8') for t_ in DATA), text[-400:])

    print('2. cause — 그래프 파일 · 8호기 자료를 랩 DB 없이 본다')
    graph = json.loads((student['통합반', 'cause'] / 'data/model/graph.json').read_text(encoding='utf-8'))
    links = occurs(graph)
    oil = sorted(k for k, v in links.items() if 'fm:cooler-cooling-loss' in v)
    c('통합반 그래프 — 쿨러 고장 유형은 오일 쿨러 다섯에만, 4호기 수냉 열교환기에는 이어진 고장 유형이 없다', oil == OIL_COOLERS and 'HYD-04:cooler' not in links, oil)
    broken = json.loads(json.dumps(graph))
    broken['rels'].append({'type': 'OCCURS_IN', 'a': 'fm:cooler-cooling-loss', 'b': 'HYD-04:cooler', 'props': {}})
    c('검사가 잡는지 — 4호기 수냉 열교환기에 쿨러 고장 유형을 일부러 이으면 위 검사가 다르다고 봄',
      sorted(k for k, v in occurs(broken).items() if 'fm:cooler-cooling-loss' in v) != OIL_COOLERS, sorted(occurs(broken)))
    s = student['통합반', 'cause']
    unit = module(s / 'app/utils/new_unit.py', 'lab_new_unit')
    have = {t_: (s / t_).read_text(encoding='utf-8') for t_ in unit.TARGETS.values()}
    new = {n: cause_addon[f'{unit.FOLDER}/{n}'] for n in unit.TARGETS}
    merged, said = unit.plan(have, new)
    seen_all['add-unit이 알릴 말'] = said
    mg = json.loads(merged['data/model/graph.json'])
    ml = occurs(mg)
    c('더한 그래프 — 8호기 · 4호기 수냉 열교환기에는 열교환기 고장 유형만, 오일 쿨러는 그대로',
      ml.get(f'{DP.UNIT}:cooler') == {'fm:hx-cooling-loss'} and ml.get('HYD-04:cooler') == {'fm:hx-cooling-loss'}
      and sorted(k for k, v in ml.items() if 'fm:cooler-cooling-loss' in v) == OIL_COOLERS, {k: sorted(v) for k, v in ml.items()})
    nodes8 = {n['props']['id']: n for n in mg['nodes'] if n['props']['id'] == DP.UNIT or n['props']['id'].startswith(DP.UNIT + ':')}
    c('더한 그래프 — 8호기 설비 · 구성 요소 · 센서는 4호기와 같은 수, 한 대마다 다른 값(일련번호 · 계기 번호)은 옮기지 않음',
      len(nodes8) == 1 + sum(1 for n in mg['nodes'] if n['props']['id'].startswith(DP.LIKE + ':'))
      and not any('instrument_tag' in n['props'] or ('Component' in n['labels'] and 'serial' in n['props']) for n in nodes8.values())
      and nodes8[DP.UNIT]['props']['serial'] == 'HP45B-26-0094', len(nodes8))
    c('add-unit이 더할 세 파일 — 통합반 줄 · 노드 · 관계를 차례 그대로 앞에 두고 뒤에 8호기를 이음',
      all(kept_in_front(have[t_], merged[t_], t_.endswith('.json')) for t_ in DATA), [t_ for t_ in DATA if not kept_in_front(have[t_], merged[t_], t_.endswith('.json'))])
    mixed = {'data/alarms.csv': merged['data/alarms.csv'], 'data/timeseries/values.csv': have['data/timeseries/values.csv'],
             'data/model/graph.json': have['data/model/graph.json']}
    try:
        unit.plan(mixed, new)
        stopped = ''
    except unit.Stop as why:
        stopped = str(why)
    c('검사가 잡는지 — 경보 파일에만 더해진 반쯤 된 상태면 add-unit이 아무것도 쓰지 않고 멈춤', '아직입니다' in stopped, stopped)
    values = new['values.csv']
    flow = window_results(values, DP.UNIT, 'FS2', AT[6], (30, 60, 120), lambda v: v < 12)
    normal = {th: window_results(values, DP.UNIT, 'FS2', AT[6], (30, 60, 120), lambda v, th=th: v >= th) for th in (12, 16)}
    ts2 = window_results(values, DP.UNIT, 'TS2', AT[6], (30, 60, 120), lambda v: v > 52)
    seen_all['8호기 구간별 평균'] = {'FS2 < 12': flow, 'FS2 정상(12 · 16 이상)': normal, 'TS2 > 52': ts2}
    c('정하지 못한 구간 · 기준을 어떻게 잡아도 8호기 견준 결과가 같다(FS2 30 · 60 · 120초 · 정상 12 · 16, TS2 30 · 60 · 120초)',
      all(v[1] for v in flow.values()) and not any(v[1] for th in normal.values() for v in th.values()) and all(v[1] for v in ts2.values()), seen_all['8호기 구간별 평균'])

    print('3. cause — 지시 글')
    ins_i = (R.BASE['cause'] / 'instructions.md').read_text(encoding='utf-8')
    ins_p = R.files('cause')['instructions.md']
    c('통합반 강사 판 지시 — 1호기에만 맞는 말(설비 번호 · 1호기 값 이름 · 부품 · 기준 숫자 · HM-8 조치 번호)이 없다', not only_unit1(ins_i), only_unit1(ins_i))
    c('실전반 강사 판 지시 — 1호기에만 맞는 말이 없고, 고장 유형을 경보가 온 설비로 좁힌다(OCCURS_IN)', not only_unit1(ins_p) and 'OCCURS_IN으로 이어진 고장 유형' in ins_p, only_unit1(ins_p))
    planted = ins_p.replace('2. 원인 후보마다', '2. 팬 진동 VS1부터 보고, 원인 후보마다', 1)
    c('검사가 잡는지 — 「팬 진동 VS1부터」를 지시에 일부러 넣으면 잡음', only_unit1(planted) == ['VS1', '팬'], only_unit1(planted))

    print('4. cause — 랩 DB를 띄워 강사 판 도구를 직접 부른다(통합반 강사 판 · 실전반 강사 판의 덧붙임 풀기 앞뒤)')
    base_plan = {f'{no}:{e}': ('compare_evidence', {'asset': 'HYD-01', 'alarm_time': AT[no], 'evidence_id': e}) for no in (1, 2, 3) for e in HM8}
    base_plan |= {'scoped:HYD-01': ('run_graph_query', {'query': SCOPED.format(asset='HYD-01')}),
                  'scoped:HYD-04': ('run_graph_query', {'query': SCOPED.format(asset='HYD-04')}),
                  'measured-first': ('run_graph_query', {'query': MEASURED_FIRST})}
    seen_i = load_and_probe(with_reference(student['통합반', 'cause'], out / 'ref' / '통합반' / LABS['cause'], {n: (R.BASE['cause'] / n).read_text(encoding='utf-8') for n in R.NAMES['cause']}),
                            base_plan, c, '통합반 cause')
    after_plan = dict(base_plan)
    after_plan |= {f'6:{e}': ('compare_evidence', {'asset': DP.UNIT, 'alarm_time': AT[6], 'evidence_id': e}) for e in HX + HM8}
    after_plan |= {f'scoped:{DP.UNIT}': ('run_graph_query', {'query': SCOPED.format(asset=DP.UNIT)})}
    after_plan['fs2-where'] = ('run_graph_query', {'query': f"MATCH (c:Component)-[:MONITORED_BY]->(s:Sensor {{id: '{DP.UNIT}:FS2'}}) RETURN c.id, c.name"})
    after_plan['flow-low-remedy'] = ('run_graph_query', {'query': "MATCH (f:FailureMode)-[:REMEDIED_BY]->(s:Skill)-[:ADDRESSES]->(:Cause {id: 'cause:hx-coolant-flow-low'}) RETURN f.id, s.id, s.name, s.actionType"})
    ref = with_reference(student['통합반', 'cause'], out / 'ref' / '실전반' / LABS['cause'], R.files('cause'))
    before_files = {t: (ref / t).read_bytes() for t in DATA}
    runs = {}
    try:
        code, text = T.py(ref, 'run.py', 'load', env=T.STUDENT)
        c('실전반 cause — python run.py load(학생 조건)', code == 0 and '그래프를 랩 DB에 올렸습니다' in text, text[-600:])
        seen_before = T.probe(ref, base_plan)
        runs['agent 6 (덧붙임 앞)'] = T.py(ref, 'run.py', 'agent', '6', '--no-open', env=T.STUDENT)
        unpack_addon(addon_zip['cause'], ref.parent)
        runs['add-unit 첫째'] = T.py(ref, 'run.py', 'add-unit', env=T.STUDENT)
        after_files = {t_: (ref / t_).read_bytes() for t_ in DATA}
        runs['add-unit 둘째'] = T.py(ref, 'run.py', 'add-unit', env=T.STUDENT)
        second_files = {t_: (ref / t_).read_bytes() for t_ in DATA}
        seen_after = T.probe(ref, after_plan)
        runs['agent 6 (덧붙임 뒤)'] = T.py(ref, 'run.py', 'agent', '6', '--no-open', env=T.STUDENT)
    finally:
        gone = T.remove_db(ref)
    c('실전반 cause — 띄운 랩 DB 컨테이너를 지움', gone is not None, gone)
    seen_all |= {'cause 통합반': seen_i, 'cause 실전반 덧붙임 앞': seen_before, 'cause 실전반 덧붙임 뒤': seen_after,
                 '명령 출력': {k: {'끝 코드': v[0], '출력': v[1][-1500:]} for k, v in runs.items()}}
    same = {k: (seen_i[k], seen_before[k]) for k in base_plan if seen_i[k] != seen_before[k]}
    c('덧붙임 앞 — 1호기 경보 셋의 값 도구 결과 12번과 그래프 쿼리 셋(설비로 좁힌 1 · 4호기, 측정 기록의 첫 쿼리)이 통합반과 같다', not same, same)
    code, text = runs['agent 6 (덧붙임 앞)']
    c('덧붙임 앞 — python run.py agent 6은 「경보 6은 data/alarms.csv에 없습니다」로 멈춤(모델을 부르지 않음)', code != 0 and '6은 data/alarms.csv에 없습니다' in text, text[-400:])
    code, text = runs['add-unit 첫째']
    nodes = len(json.loads(merged['data/model/graph.json'])['nodes'])
    c(f'덧붙임을 풀고 python run.py add-unit — 더했다고 알리고({said}) 8호기까지 담은 그래프(노드 {nodes}개)를 랩 DB에 다시 올림',
      code == 0 and f'새 설비 자료를 더했습니다 — {said}' in text and f'노드 {nodes}개' in text, text[-800:])
    c('add-unit 뒤 — 세 파일은 add-unit이 따져 본 결과 그대로(통합반 줄 · 노드가 앞에 남고 8호기가 뒤에)',
      {t_: v.decode('utf-8') for t_, v in after_files.items()} == merged and all(after_files[t_] != before_files[t_] for t_ in DATA), [t_ for t_ in DATA if after_files[t_] == before_files[t_]])
    code, text = runs['add-unit 둘째']
    c('add-unit을 한 번 더 — 이미 더했다고 알리고 세 파일은 바이트 그대로', code == 0 and '이미 더해 두었습니다' in text and second_files == after_files, text[-400:])
    same = {k: (seen_before[k], seen_after[k]) for k in base_plan if k.startswith(('1:', '2:', '3:')) and seen_before[k] != seen_after[k]}
    c('덧붙임 뒤 — 1호기 경보 셋의 값 도구 결과는 그대로', not same, same)
    got6 = {e: seen_after[f'6:{e}'].get('result') for e in HX}
    c('경보 6 — 냉각수 유량 부족 흔적이 있다 · 플레이트 스케일의 「유량 정상」 흔적이 없다 · 「출구 유온 52 ℃ 초과」 흔적이 있다',
      got6 == {HX[0]: '흔적이 있다', HX[1]: '흔적이 없다', HX[2]: '흔적이 있다'}, got6)
    c('경보 6 — 값 도구가 기준을 그래프의 증거에서 읽음(12 · 16 · 52, 구간 120초, 값 25개)',
      [(seen_after[f'6:{e}']['threshold'], seen_after[f'6:{e}']['window_seconds'], seen_after[f'6:{e}']['count']) for e in HX] == [(12, 120, 25), (16, 120, 25), (52, 120, 25)],
      [seen_after[f'6:{e}'] for e in HX])
    errs = {e: seen_after[f'6:{e}'].get('error', '') for e in HM8}
    c('경보 6 — 1호기 쿨러 증거를 8호기에 견주면 값 도구가 견주지 않고 알림(8호기 계측값 기록에 CE · VS1 · TS4 없음)',
      all(f'{DP.UNIT}의 계측값 기록에' in v and '값이 없습니다' in v for v in errs.values()), errs)
    scoped = {a: [[f, sorted(cs)] for f, cs in seen_after[f'scoped:{a}']['rows']] for a in ('HYD-01', 'HYD-04', DP.UNIT)}
    c('설비로 좁힌 쿼리 — 8호기 · 4호기는 열교환기 고장 유형과 원인 둘만', scoped[DP.UNIT] == scoped['HYD-04'] == [['fm:hx-cooling-loss', ['cause:hx-coolant-flow-low', 'cause:hx-plate-scale']]],
      scoped)
    c('설비로 좁힌 쿼리 — 1호기는 쿨러 고장 유형과 원인 셋만(통합반과 같음)',
      scoped['HYD-01'] == [['fm:cooler-cooling-loss', ['cause:ambient-temperature-rise', 'cause:cooler-fin-fouling', 'cause:fan-drive-fault']]], scoped['HYD-01'])
    fms = {when: sorted({row[2] for row in seen[f'measured-first']['rows']}) for when, seen in (('앞', seen_before), ('뒤', seen_after))}
    c('측정 기록의 첫 쿼리(설비로 좁히지 않음) — 덧붙임 앞에는 쿨러 고장 유형 하나, 뒤에는 쿨러 · 열교환기 둘이 함께 옴',
      fms == {'앞': ['fm:cooler-cooling-loss'], '뒤': ['fm:cooler-cooling-loss', 'fm:hx-cooling-loss']}, fms)
    c('8호기 냉각수 유량 센서가 달린 곳 — 수냉 열교환기', seen_after['fs2-where']['rows'] == [[f'{DP.UNIT}:cooler', '수냉 열교환기']], seen_after['fs2-where'])
    c('냉각수 유량 부족을 없애는 조치 — SOP-HX-21 냉각수 스트레이너 청소(정비 요청)',
      seen_after['flow-low-remedy']['rows'] == [['fm:hx-cooling-loss', 'SOP-HX-21', '냉각수 스트레이너 청소', '정비 요청']], seen_after['flow-low-remedy'])
    code, text = runs['agent 6 (덧붙임 뒤)']
    c('덧붙임 뒤 — python run.py agent 6은 경보를 찾고, 수업 모델을 부르기 전 키가 없다고 멈춤(답 기록도 없음)', code == 2 and '키가 없어 LLM을 부르지 않았습니다' in text, text[-400:])
    avg = {e: seen_after[f'6:{e}']['average'] for e in HX}
    row6 = R.CAUSE_ROW
    c('실전반 답안지 6번 줄의 뜻이 도구 결과와 맞음(유량 12 미만 · 출구 유온 52 초과 · 유량 정상 아님)',
      avg[HX[0]] < 12 and avg[HX[2]] > 52 and avg[HX[1]] < 16 and '12 L/min 미만' in row6 and '52 ℃ 초과' in row6, (avg, row6))

    print('5. handover — 랩 DB를 띄워 실전반 강사 판 도구를 직접 부른다')
    href = with_reference(student['통합반', 'handover'], out / 'ref' / '실전반' / LABS['handover'], R.files('handover'))
    c('실전반 handover — 덧붙임 ZIP을 풀기 전에는 정비 표준 작업이 없다(공통 단계에 새지 않음)', not (href / 'data' / DP.TASKS_FILE).exists(), '')
    unpack_addon(addon_zip['handover'], href.parent)
    code, text = T.py(href, 'run.py', 'tools', env=T.STUDENT)
    specs = json.loads((href / 'output/tools.json').read_text(encoding='utf-8')) if code == 0 else []
    names = [s['function']['name'] for s in specs]
    rd = next((s['function']['parameters'] for s in specs if s['function']['name'] == 'read_deadlines'), {})
    c('실전반 handover 강사 판 python run.py tools — 도구 넷 그대로, 납기 도구에 maintenance_sop(넣지 않아도 됨)',
      names == ['run_graph_query', 'compare_evidence', 'judge_actions', 'read_deadlines'] and 'maintenance_sop' in rd.get('properties', {})
      and rd.get('required') == ['asset', 'alarm_time'], (names, rd))
    hplan = {'4': ('read_deadlines', {'asset': 'HYD-01', 'alarm_time': AT[4]}),
             '4:fin': ('read_deadlines', {'asset': 'HYD-01', 'alarm_time': AT[4], 'maintenance_sop': 'SOP-COOL-14'}),
             '4:belt': ('read_deadlines', {'asset': 'HYD-01', 'alarm_time': AT[4], 'maintenance_sop': 'SOP-FAN-12'}),
             '1:fin': ('read_deadlines', {'asset': 'HYD-01', 'alarm_time': AT[1], 'maintenance_sop': 'SOP-COOL-14'}),
             '5:fin': ('read_deadlines', {'asset': 'HYD-01', 'alarm_time': AT[5], 'maintenance_sop': 'SOP-COOL-14'}),
             'none:fin': ('read_deadlines', {'asset': 'HYD-01', 'alarm_time': '2026-12-20T03:00:00+09:00', 'maintenance_sop': 'SOP-COOL-14'}),
             'HYD-02:fin': ('read_deadlines', {'asset': 'HYD-02', 'alarm_time': AT[4], 'maintenance_sop': 'SOP-COOL-14'}),
             'fin-remedy': ('run_graph_query', {'query': "MATCH (f:FailureMode)-[:REMEDIED_BY]->(s:Skill)-[:ADDRESSES]->(:Cause {id: 'cause:cooler-fin-fouling'}) RETURN f.id, s.id, s.name, s.actionType"})}
    seen_h = {}
    try:
        code, text = T.py(href, 'run.py', 'load', env=T.STUDENT)
        c('실전반 handover — python run.py load(학생 조건)', code == 0 and '그래프를 랩 DB에 올렸습니다' in text, text[-600:])
        seen_h = T.probe(href, hplan)
        tasks = href / 'data' / DP.TASKS_FILE
        keep = tasks.read_text(encoding='utf-8')
        tasks.write_text(keep.replace('HYD-01,SOP-COOL-14,쿨러 핀 세척,3', 'HYD-01,SOP-COOL-14,쿨러 핀 세척,5'), encoding='utf-8', newline='\n')
        seen_h['4:fin@5h'] = T.probe(href, {'x': hplan['4:fin']})['x']
        tasks.write_text(''.join(line for line in keep.splitlines(True) if not line.startswith('HYD-01,')), encoding='utf-8', newline='\n')
        seen_h['4:fin@없음'] = T.probe(href, {'x': hplan['4:fin']})['x']
        tasks.write_text(keep, encoding='utf-8', newline='\n')
    finally:
        gone = T.remove_db(href)
    c('실전반 handover — 띄운 랩 DB 컨테이너를 지움', gone is not None, gone)
    seen_all['handover 실전반'] = seen_h
    plain, fin = seen_h['4'], seen_h['4:fin']
    c('납기 — 남은 오더와 남은 시간은 통합반 납기 도구와 같음(MO-1123-07 5.83시간 돌고 있음 · MO-1124-02 · MO-1124-05)',
      [(o['order_id'], o['hours_to_due'], o['running']) for o in plain['orders']] == [('MO-1123-07', 5.83, True), ('MO-1124-02', 17.83, False), ('MO-1124-05', 27.83, False)],
      plain['orders'])
    gaps = [(g['from'][5:16], (g['to'] or '')[5:16], g['hours']) for g in plain['gaps']]
    c('틈 — 오늘 밤: 11-24 08:00~12:00 4시간 · 20:00~21:00 1시간 · 11-25 06:00부터 끝 없음',
      gaps == [('11-24T08:00', '11-24T12:00', 4.0), ('11-24T20:00', '11-24T21:00', 1.0), ('11-25T06:00', '', None)], gaps)
    m = fin.get('maintenance', {})
    c('정비 하나(SOP-COOL-14) — 정비 표준 작업 2줄의 정지 시간 3시간, 들어가는 첫 틈 08:00~12:00(앞 MO-1123-07 · 뒤 MO-1124-02)',
      m.get('stop_hours') == 3.0 and m.get('source') == 'data/business/task_standards.csv 2줄' and m['first_enough_gap']['from'] == '2026-11-24T08:00:00+09:00'
      and m['first_enough_gap']['to'] == '2026-11-24T12:00:00+09:00' and m['first_enough_gap']['after_order'] == 'MO-1123-07'
      and m['first_enough_gap']['before_order'] == 'MO-1124-02' and [g['enough'] for g in fin['gaps']] == [True, False, True], fin)
    c('정지 시간이 정비 표준 작업에 없는 정비(SOP-FAN-12) — 틈에 들어가는지 짐작하지 않고 없다고', 'note' in seen_h['4:belt'].get('maintenance', {})
      and 'first_enough_gap' not in seen_h['4:belt']['maintenance'], seen_h['4:belt'].get('maintenance'))
    c('검사가 잡는지 — 정지 시간을 5시간으로 바꾸면 고르는 틈이 11-25 06:00부터로 바뀜(숫자가 코드에 박히지 않음)',
      seen_h['4:fin@5h']['maintenance']['first_enough_gap']['from'] == '2026-11-25T06:00:00+09:00', seen_h['4:fin@5h'].get('maintenance'))
    c('검사가 잡는지 — 정비 표준 작업에서 1호기 줄을 빼면 정지 시간이 없다고 알림', 'note' in seen_h['4:fin@없음'].get('maintenance', {}), seen_h['4:fin@없음'].get('maintenance'))
    c('경보 1(11-03 02:14) — 07:00~09:00 2시간은 모자라고 17:00부터(그 뒤 잡힌 오더 없음)가 첫 틈',
      seen_h['1:fin']['maintenance']['first_enough_gap']['from'] == '2026-11-03T17:00:00+09:00' and seen_h['1:fin']['gaps'][0]['hours'] == 2.0, seen_h['1:fin'])
    c('경보 5(11-19 04:26) — 08:00~10:00 2시간은 모자라고 19:00부터가 첫 틈',
      seen_h['5:fin']['maintenance']['first_enough_gap']['from'] == '2026-11-19T19:00:00+09:00', seen_h['5:fin'])
    c('남은 오더가 없는 때 — 빈 결과가 아니라 없다고 · 틈은 그 시각부터', seen_h['none:fin']['orders'] == [] and '없습니다' in seen_h['none:fin'].get('note', '')
      and seen_h['none:fin']['maintenance']['first_enough_gap']['from'] == '2026-12-20T03:00:00+09:00', seen_h['none:fin'])
    c('다른 설비(2호기) — 그 설비 오더와 그 설비 정비 기준 줄(3줄)', seen_h['HYD-02:fin']['maintenance'].get('source') == 'data/business/task_standards.csv 3줄'
      and [o['order_id'] for o in seen_h['HYD-02:fin']['orders']] == ['MO-1123-08', 'MO-1124-03'], seen_h['HYD-02:fin'])
    c('핀 오염을 없애는 조치 — 그래프에서 SOP-COOL-14 쿨러 핀 세척(정비 요청)', seen_h['fin-remedy']['rows'] == [['fm:cooler-cooling-loss', 'SOP-COOL-14', '쿨러 핀 세척', '정비 요청']],
      seen_h['fin-remedy'])
    want4 = R.HANDOVER_CELLS['4'][1]
    c('실전반 답안지 4번 줄의 보전팀장 틈이 도구 결과와 같음(08:00 · 12:00 · MO-1123-07 · MO-1124-02 · 정지 3시간 · 4시간)',
      all(s in want4 for s in ('08:00', '12:00', 'MO-1123-07', 'MO-1124-02', '3시간', '4시간')), want4)

    print('6. handover — 결과 칸 코드가 보전팀장 칸까지 다 채우는지(배관의 fill_result)')
    fields = json.loads(R.files('handover')['result_fields.json'])
    keys = [k for k in fields if not k.startswith('_')]
    answer = '```json\n' + json.dumps({k: '…' for k in keys if k != '근거'}, ensure_ascii=False) + '\n```'
    runs = [{'tool': 'read_deadlines', 'arguments': hplan['4:fin'][1], 'status': 'ok', 'result': fin, 'seconds': 0}]
    trace = {'final_answer': answer, 'steps': [{'step': 1, 'tool_runs': runs}]}
    pipe = T.load_pipe(href)
    pipe.fill_result(trace)
    res = trace['result']
    c('결과 칸 — 정해 둔 칸 여덟(아침 담당 여섯 · 보전팀장 둘)을 다 채우고 알림 없음', res['problems'] == [] and set(res['values']) == set(keys) and len(keys) == 8, (keys, res['problems']))
    trace2 = {'final_answer': '```json\n' + json.dumps({k: '…' for k in keys if k not in ('근거', '보전팀장 — 설비를 세울 틈')}, ensure_ascii=False) + '\n```',
              'steps': trace['steps']}
    pipe.fill_result(trace2)
    c('검사가 잡는지 — 보전팀장 틈 칸을 빼면 배관이 칸이 없다고 알림', any('보전팀장 — 설비를 세울 틈' in p for p in trace2['result']['problems']), trace2['result']['problems'])
    (out / '도구결과.json').write_text(json.dumps(seen_all, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    return c.items


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--labs', required=True, type=Path, help='두 실습 ZIP이 든 폴더(두 반 같은 한 벌)')
    parser.add_argument('--addons', required=True, type=Path, help='두 실전반 덧붙임 ZIP이 든 폴더')
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists():
        raise SystemExit(f'{out}가 이미 있습니다 — 새 폴더를 줍니다.')
    out.mkdir(parents=True)
    items = trials(args.labs.resolve(), args.addons.resolve(), out)
    failed = sum(not x['ok'] for x in items)
    (out / '결과.json').write_text(json.dumps({'labs': str(args.labs), 'addons': str(args.addons), 'failed': failed, 'items': items},
                                              ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    print(f'\n실전반 강사 참조 시험: {len(items) - failed}/{len(items)} 통과')
    return 0 if failed == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
