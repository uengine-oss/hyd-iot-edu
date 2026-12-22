"""5회차 VS Code 1 랩(원인 후보를 좁히는 에이전트 만들기)의 자료 — 바탕 그래프 위에 얹는 지식 층 · 경보 셋 · 값 기록 · 운전팀 메모.

build_session5_projects.py가 부른다. 바탕 그래프(설비 · 구성 요소 · 센서 · 재는 양 · 부품)는 경로로 따로 받는다 — 지금은 4회차 랩의 그래프이고
(BASE_GRAPH), 4회차 새 판의 마지막 그래프가 오면 그 경로 하나만 바꿔 끼운다(설계 3절). 지식 층은 HM-8.4의 고장 유형 · 원인 · 증상 · 증거와
조치 방법(SOP)을 포털 스키마 이름(it/neo4j/v2/schema.json)과 포털 추출 묶음의 id(it/process/procsvc/course_extractions.json)로 짓는다.
경보 셋의 값은 첫 측정(작업/2026-12-08_통합5-실습-새로짜기/측정/make_data.py)과 같은 씨앗 · 같은 식이라 같은 값이 나온다.
경보마다의 뜻(설계 3절): 경보 1 냉각 효율 낮음 · 팬 진동 정상 · 캐비닛 온도 정상, 경보 2 팬 진동 0.9 mm/s 넘음, 경보 3 그 시간대에 팬 진동 값이 들어오지 않음.
"""
import csv
import io
import json
import random
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BASE_GRAPH = Path(__file__).resolve().parent / 'session5_agent/base_graph.json'      # 설비 · 구성 요소 · 센서 · 재는 양 · 부품(노드 206 · 관계 305) — 5회차가 갖는 사본
MANUAL = 'it/portal/www/samples/HM-8_cooler-fan-manual.md'      # 시스템 루트(lab_package.system_root) 기준 — 그대로 싣는다
KST = timezone(timedelta(hours=9))
ASSET = 'HYD-01'
OIL_COOLER = '오일 쿨러'                                          # HM-8.4 고장 유형이 생기는 구성 요소의 이름(knowledge)


def node(labels, **props):
    return {'labels': labels, 'props': props}


def rel(kind, a, b, **props):
    return {'type': kind, 'a': a, 'b': b, 'props': props}


SOP_HEAD = re.compile(r'^### (SOP-[A-Z]+-\d+) (.+?)\s*$')
STEP = re.compile(r'^(\d+)\. (.+?)\s*$')


def manual_sops(manual_text):
    """매뉴얼의 「### SOP-… 이름」 절마다 (이름, [단계 글 …]) — 단계는 그 절의 「1. …」 줄을 차례 그대로. 번호가 1부터 이어지지 않으면 멈춘다."""
    out, current = {}, None
    for no, line in enumerate(manual_text.splitlines(), 1):
        head = SOP_HEAD.match(line)
        if head:
            current = head.group(1)
            out[current] = (head.group(2), [])
            continue
        step = STEP.match(line)
        if step and current:
            steps = out[current][1]
            if int(step.group(1)) != len(steps) + 1:
                raise ValueError(f'매뉴얼 {no}줄: {current}의 단계 번호 {step.group(1)}가 차례({len(steps) + 1})와 다릅니다.')
            steps.append(step.group(2))
        elif line.startswith('#'):
            current = None
    return out


SECTION = re.compile(r'^## (\S+) ')


def manual_places(manual_text):
    """조치 방법마다 {SOP 번호: (매뉴얼 절 번호, 그 절 첫머리 글)} — 첫머리 글은 「## 절」 제목 바로 아래 문단 그대로(그 조치를 언제 왜 하는지). 그래프의 조치 방법 노드에 원문과
    출처를 함께 두어, 에이전트가 매뉴얼 문장을 근거로 댈 때 지어내지 않고 그래프에서 읽게 한다(2026-12-22 — 매뉴얼 문장이 어디에도 없어 5회차 VS Code 2의 에이전트가 근거를 대지 못했다)."""
    out, no, head = {}, None, ''
    for line in manual_text.splitlines():
        section, sop = SECTION.match(line), SOP_HEAD.match(line)
        if section:
            no, head = section.group(1), ''
        elif sop:
            if not no or not head:
                raise ValueError(f'매뉴얼의 {sop.group(1)} 위에 절 번호(## …)나 그 절의 첫머리 글이 없습니다.')
            out[sop.group(1)] = (no, head)
        elif no and not head and line.strip() and line[0] not in '#|-':
            head = line.strip()
    return out


def knowledge(base_nodes, manual_text):
    """HM-8.3 · 8.4 · 8.1 · 8.5 · 8.7의 지식 — 문장은 매뉴얼 그대로, 숫자는 포털 추출 묶음 그대로. 바탕의 오일 쿨러 구성 요소마다 OCCURS_IN을 잇는다.
    조치 방법의 이름과 작업 단계는 매뉴얼 글에서 그대로 읽는다(일곱 모두 — 일부만 단계를 넣으면 단계가 있는 절차만 그래프에서 찾혀 답이 그쪽으로 기운다)."""
    fm = 'fm:cooler-cooling-loss'
    nodes = [
        node(['FailureMode'], id=fm, name='쿨러 냉각 성능 상실'),
        node(['Symptom'], id='sym:ts1-rise', name='유온 상승'),
        node(['Symptom'], id='sym:ce-drop', name='냉각 효율 저하'),
        node(['Cause'], id='cause:cooler-fin-fouling', name='쿨러 핀 오염', prior=0.6),
        node(['Cause'], id='cause:ambient-temperature-rise', name='주변 온도 상승', prior=0.2),
        node(['Cause'], id='cause:fan-drive-fault', name='팬 구동 불량', prior=0.2),
        node(['Evidence'], id='evd:cooler-fouling-ce-low', name='최근 30초 냉각 효율 평균 저하', tag='CE',
             windowSeconds=30, expect='lt', threshold=70, rule='최근 30초 냉각 효율 CE 평균이 70 % 미만'),
        node(['Evidence'], id='evd:cooler-fouling-vs1-normal', name='최근 2분 팬 진동 평균 정상 범위', tag='VS1',
             windowSeconds=120, expect='lt', threshold=0.9, rule='최근 2분 팬 진동 VS1 평균이 0.9 mm/s 미만(팬은 정상)'),
        node(['Evidence'], id='evd:ambient-temperature-high', name='최근 2분 캐비닛 온도 상승', tag='TS4',
             windowSeconds=120, expect='gte', threshold=35, rule='최근 2분 캐비닛 온도 TS4 평균이 35 ℃ 이상'),
        node(['Evidence'], id='evd:fan-drive-vibration-high', name='최근 2분 팬 진동 평균 상승', tag='VS1',
             windowSeconds=120, expect='gte', threshold=0.9, rule='최근 2분 팬 진동 VS1 평균이 0.9 mm/s 이상이면 HM-8.1 점검으로'),
    ]
    # 조치 종류(actionType)는 3회차 조치 기준 표의 「조치_종류」 칸과 같은 값이다 — HM-8.8 「원격 조치(SOP-COOL-11~13)」, 나머지는 설비를 세우거나
    # 현장에서 하는 작업이라 정비 요청(HM-8.7 「CMMS 작업지시로 발행」). 4회차 강사 판 그래프의 조치 방법도 같은 이름의 칸에 이 값을 담는다
    # (reference/session4_answers.py). 5회차 VS Code 2의 판단 기능이 「지금 해도 되나」를 가를 때 이 값을 쓴다(설계 3절 — SOP 정보는 그래프에서 읽는다).
    kinds = [('SOP-FAN-11', '정비 요청'), ('SOP-FAN-12', '정비 요청'), ('SOP-COOL-11', '원격 조치'), ('SOP-COOL-12', '원격 조치'),
             ('SOP-COOL-13', '원격 조치'), ('SOP-COOL-14', '정비 요청'), ('SOP-COOL-15', '정비 요청')]
    found = manual_sops(manual_text)
    missing = [sid for sid, _ in kinds if sid not in found or not found[sid][1]]
    if missing:
        raise ValueError(f'매뉴얼에 조치 방법 {missing}의 절(### SOP-… 이름)이나 단계(1. …)가 없습니다.')
    sops = [(sid, found[sid][0], kind, found[sid][1]) for sid, kind in kinds]
    places = manual_places(manual_text)
    for sid, name, kind, steps in sops:
        nodes.append(node(['Skill'], id=sid, name=name, actionType=kind, manualSection=places[sid][0], manualText=places[sid][1]))
        for i, text in enumerate(steps, 1):
            nodes.append(node(['Step'], id=f'{sid}:step{i}', order=i, text=text))
    rels = [
        rel('INDICATES', 'sym:ts1-rise', fm), rel('INDICATES', 'sym:ce-drop', fm),
        rel('CAUSES', 'cause:cooler-fin-fouling', fm), rel('CAUSES', 'cause:ambient-temperature-rise', fm),
        rel('CAUSES', 'cause:fan-drive-fault', fm),
        rel('EVIDENCED_BY', 'cause:cooler-fin-fouling', 'evd:cooler-fouling-ce-low'),
        rel('EVIDENCED_BY', 'cause:cooler-fin-fouling', 'evd:cooler-fouling-vs1-normal'),
        rel('EVIDENCED_BY', 'cause:ambient-temperature-rise', 'evd:ambient-temperature-high'),
        rel('EVIDENCED_BY', 'cause:fan-drive-fault', 'evd:fan-drive-vibration-high'),
        rel('MITIGATED_BY', fm, 'SOP-COOL-11'), rel('MITIGATED_BY', fm, 'SOP-COOL-12'), rel('MITIGATED_BY', fm, 'SOP-COOL-13'),
        rel('REMEDIED_BY', fm, 'SOP-COOL-14'), rel('REMEDIED_BY', fm, 'SOP-COOL-15'),
        rel('REMEDIED_BY', fm, 'SOP-FAN-11'), rel('REMEDIED_BY', fm, 'SOP-FAN-12'),
        rel('ADDRESSES', 'SOP-COOL-14', 'cause:cooler-fin-fouling'), rel('ADDRESSES', 'SOP-COOL-15', 'cause:ambient-temperature-rise'),
        rel('ADDRESSES', 'SOP-FAN-11', 'cause:fan-drive-fault'), rel('ADDRESSES', 'SOP-FAN-12', 'cause:fan-drive-fault'),
    ]
    for sid, _, _, steps in sops:
        rels += [rel('HAS_STEP', sid, f'{sid}:step{i}') for i in range(1, len(steps) + 1)]
    # 고장 유형은 오일 쿨러에만 잇는다 — HM-8.4(매뉴얼 32행) 「쿨러 냉각 성능 상실은 오일 쿨러에서 생기는 고장」. 바탕 그래프는 냉각 구성 요소를 모두 id
    # 「…:cooler」로 두고 이름으로 가른다 — 공랭은 「오일 쿨러」(HYD-01~03 · 05 · 06), HPP-45B는 「수냉 열교환기」(HYD-04 — 쿨러 팬이 없다,
    # data_session2_design.py:146 2회차 메모 「열교환기가 수냉식이라 쿨러 팬이 없고」). 수냉 열교환기에 이으면 팬 진동을 볼 수 없는 설비에 핀 오염 · 팬 구동 불량을 다는 틀린 사실이 된다.
    coolers = [n['props']['id'] for n in base_nodes if 'Component' in n['labels'] and n['props'].get('name') == OIL_COOLER]
    if not coolers:
        raise ValueError(f'바탕 그래프에 이름이 「{OIL_COOLER}」인 구성 요소가 없어 고장 유형을 이을 자리가 없습니다.')
    rels += [rel('OCCURS_IN', fm, c) for c in coolers]
    return nodes, rels


def graph(manual_text, base_path=BASE_GRAPH):
    """바탕 그래프 + 지식 층. 바탕과 지식 층에 같은 id가 있거나, 끝이 그래프에 없는 관계가 있으면 멈춘다."""
    base = json.loads(Path(base_path).read_text(encoding='utf-8'))
    add_nodes, add_rels = knowledge(base['nodes'], manual_text)
    nodes = base['nodes'] + add_nodes
    ids = [n['props']['id'] for n in nodes]
    twice = sorted({i for i in ids if ids.count(i) > 1})
    if twice:
        raise ValueError(f'{base_path}: 바탕 그래프와 지식 층에 같은 id가 있습니다 — {twice[:5]}')
    known = set(ids)
    loose = [f'{r["type"]} {r["a"]} → {r["b"]}' for r in base['rels'] + add_rels if r['a'] not in known or r['b'] not in known]
    if loose:
        raise ValueError(f'{base_path}: 끝이 그래프에 없는 관계가 있습니다 — {loose[:5]}')
    return {'nodes': nodes, 'rels': base['rels'] + add_rels}


# 경보 셋: (번호, 경보 시각, 태그마다 (평균, 흔들림) 또는 None(그 시간대에 값이 들어오지 않음))
ALARMS = [
    (1, datetime(2026, 11, 3, 2, 14, 0, tzinfo=KST), {'CE': (65.5, 1.2), 'VS1': (0.62, 0.05), 'TS4': (29.5, 0.6), 'TS1': (57.0, 0.4)}),
    (2, datetime(2026, 11, 10, 1, 40, 0, tzinfo=KST), {'CE': (66.0, 1.1), 'VS1': (1.18, 0.08), 'TS4': (30.2, 0.5), 'TS1': (56.6, 0.4)}),
    (3, datetime(2026, 11, 17, 3, 5, 0, tzinfo=KST), {'CE': (64.8, 1.3), 'VS1': None, 'TS4': (30.8, 0.5), 'TS1': (57.3, 0.4)}),
]
# 경보가 없던 평소 낮 — 준비해 두지 않은 시각을 던져 보는 12단계가 쓴다. 1호기 핀을 세척한 11월 3일의 이틀 뒤(메모 「세척 뒤 냉각 효율이 80 % 위로 돌아왔다」)라
# 값은 설비 모델(ot/plant-sim thermal.py)의 평소 운전점이다 — 쿨러 상태 0.98 · 팬 60 % · 부하 90 % · 주변 26 ℃ → 냉각 효율 82.3 % · 유온 49.4 ℃ · 캐비닛 29 ℃.
# 네 시간을 넣는다 — 학생이 그 사이 아무 시각이나 넣어도 값이 있게(경보 앞 10분만 있으면 어느 시각을 넣어도 「확인하지 못했다」만 나온다).
QUIET = (datetime(2026, 11, 5, 13, 0, 0, tzinfo=KST), datetime(2026, 11, 5, 17, 0, 0, tzinfo=KST),
         {'CE': (82.3, 1.1), 'VS1': (0.60, 0.05), 'TS4': (29.0, 0.5), 'TS1': (49.4, 0.4)})
ALARM_MESSAGE = '유온 55 ℃ 초과 · 냉각 효율 70 % 미만 · 유온 상승 중'


def _csv(header, rows):
    out = io.StringIO()
    w = csv.writer(out, lineterminator='\n')
    w.writerow(header)
    w.writerows(rows)
    return out.getvalue()


def values_csv():
    """경보마다 10분 전부터 경보 시각까지 5초마다 잰 값(설비 · 값 이름 · 잰 시각 · 값 · 품질). 값이 들어오지 않은 태그는 줄이 없다."""
    rnd = random.Random(5)
    rows = []
    for _, at, spec in ALARMS:
        for tag, ms in spec.items():
            if ms is None:
                continue
            mean, jitter = ms
            for k in range(120, -1, -1):
                t = at - timedelta(seconds=5 * k)
                drift = (120 - k) / 120 * (0.8 if tag == 'TS1' else 0)
                rows.append([ASSET, tag, t.isoformat(), round(mean + drift + rnd.uniform(-jitter, jitter), 2), 'good'])
    start, end, spec = QUIET                      # 경보들 뒤에 뽑는다 — 앞 세 경보의 값이 한 글자도 바뀌지 않게
    for tag, (mean, jitter) in spec.items():
        for k in range(int((end - start).total_seconds()) // 5 + 1):
            rows.append([ASSET, tag, (start + timedelta(seconds=5 * k)).isoformat(), round(mean + rnd.uniform(-jitter, jitter), 2), 'good'])
    rows.sort(key=lambda r: (r[2], r[1]))
    return _csv(['asset', 'tag', 'measured_at', 'value', 'quality'], rows)


def alarms_csv():
    return _csv(['alarm_id', 'asset', 'time', 'pattern', 'message'],
                [[no, ASSET, at.isoformat(), 'COOLER_DEGRADATION', ALARM_MESSAGE] for no, at, _ in ALARMS])


# 운전팀 메모 — 경보가 뜬 그날 아침 현장에서 쿨러를 열어 보고 적은 것(설계 3절). 그 밤의 값으로는 알 수 없던 것(경보 3의 실제 사정)도 들어 있다.
MEMO = '''# 운전팀 메모 — 1호기 쿨러 경보가 뜬 날 아침 현장에서 본 것

밤사이 1호기(HYD-01)에 쿨러 경보(COOLER_DEGRADATION)가 뜬 날, 아침 근무 운전팀이 쿨러를 열어 보고 적은 메모입니다.

## 11월 3일(화) 02:14 경보
- 쿨러 핀 사이에 먼지와 기름때가 두껍게 끼어 있었다. 압축공기로 핀을 세척했다.
- 팬은 소리와 떨림이 평소와 같았다.
- 세척 뒤 냉각 효율이 80 % 위로 돌아왔다.

## 11월 10일(화) 01:40 경보
- 팬 벨트가 늘어나 미끄러지고 있었다. 벨트를 새것으로 갈았다.
- 핀은 깨끗했다.
- 벨트를 간 뒤 팬 진동이 정상으로 내려왔다.

## 11월 17일(화) 03:05 경보
- 팬 진동 센서(VS1) 선이 커넥터에서 빠져 있었다. 그래서 밤사이 팬 진동 값이 들어오지 않았다. 선을 다시 끼웠다.
- 다시 끼운 뒤 잰 팬 진동은 정상이었다.
- 핀에 먼지가 끼어 있어 세척했다.
'''


def files(manual_text, base_path=BASE_GRAPH):
    """랩 data/ 아래 파일 {상대 경로: 글}. 매뉴얼 글은 생성기가 시스템 루트의 HM-8 매뉴얼을 읽어 넘긴다."""
    return {'model/graph.json': json.dumps(graph(manual_text, base_path), ensure_ascii=False, indent=1) + '\n',
            'manuals/hm8_manual.md': manual_text,
            'timeseries/values.csv': values_csv(),
            'alarms.csv': alarms_csv(),
            'notes/operations_memo.md': MEMO}
