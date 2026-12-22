"""5회차 실전반이 랩 끝에 더 하는 단계(추가 단계 — 코딩랩 「실전반 덧붙임」)가 쓰는 입력 — 통합반 자료(data_session5_agent · data_session5_handover)에 더하는 것만 둔다.

build_session5_projects.py가 부른다 — 이 파일이 내는 것은 실전반 실습 ZIP 안 랩 맨 위 extra/에만 담긴다(2026-12-15 extra 짜임 — 2회차 사용자 결정
「이 짜임으로」를 4~8회차로 넓힘 「옮김 (2회차처럼)」, 작업/2026-12-15_통합3-미리세팅. 통합반 실습 ZIP에는 extra/가 없다 — 사용자 「반으로 나누셈」, 2026-12-16). 받은 원자료(data/)와 학생이 채우는 곳(app/)에는 섞지 않는다 —
학생의 AI는 폴더 전체를 읽으므로 공통 단계가 읽는 자리에 두면 공통 단계로 새어 든다(코딩랩 물음 5 — 2회차 실전반이 data/new_unit/을 처음부터 품었다가 공통 단계에서
Codex가 8호기 표까지 LLM에 보냈다). extra/ 밖의 학생 파일은 하나도 바꾸지 않는다 — 학생이 바탕 단계에서 정한 것과 그 결과가 그대로이게(생성기 check_extra · extra_errors가 본다).

VS Code 1 추가 단계(에이전트가 다른 설비에도 통하는지 보기 — 실습흐름.md 「### 실전반 덧붙임」): 8호기(HYD-08) 자료를 extra/new_unit/에 둔다. 실전반 판의
python run.py add-unit(session5_agent/new_unit.py)이 extra/new_unit/의 경보 · 값 기록 · 그래프를 data/의 그 파일 뒤에 더하고 랩 DB에 다시 올린다
(본보기 — 2회차가 고친 꼴, session2_feature/graph_new_unit.py의 add). 매뉴얼과 운전팀 메모는 extra/new_unit/에 그대로 남는다.
앞 판: v1(2026-12-09)은 같은 자료를 실전반 실습 ZIP의 data/new_unit/에 품었고, v2는 덧붙임이 data/ 파일을 바꿔 넣었고, v3 ~ v14는 실습 ZIP 밖 덧붙임 ZIP을
실습 ZIP을 풀었던 자리에 풀어 랩 맨 위 new_unit/에 넣었다.
- 8호기 설비 · 구성 요소 · 센서: 바탕 그래프의 4호기(HYD-04) 노드를 id만 HYD-08로 옮겨 짓는다. 2회차 실전반이 8호기를 「같은 모델(HPP-45B) 설비의 정의를
  옮겨」 지은 그 방법 그대로다(data_session2_design.py:189~192 — NEW_LIKE = 'HYD-04'). 설비 고유의 값(이름 · 기능위치 · 일련번호 · 설치일)은 2회차 정의
  (data_session2_design.NEW_UNIT, 191행)에서 받고, 같은 모델이라도 한 대마다 다른 값(펌프 일련번호 Component.serial, 계기 번호 Sensor.instrument_tag)은
  근거가 없어 옮기지 않는다.
- 지식: 실전반 4회차가 넣은 HPP-45B 수냉 열교환기 매뉴얼(data_session4.HX45 — data_session4.py:71~132)의 HX-45.3 고장 유형 · 원인 · 증거와 HX-45.4 · 45.6
  조치 방법. 고장 유형은 HPP-45B 설비의 수냉 열교환기 둘(4 · 8호기)에 잇는다(HX-45.1 「같은 모델이면 설비마다 따로 정하지 않고 이 매뉴얼을 그대로 따른다」,
  실전반 4회차 덧붙임 「모델 전체에 쓰는 매뉴얼 넣기」 — session4_labs.py의 MODEL 부탁과 그 단계).
- 경보 6(8호기 · 냉각수 유량 부족 — 스트레이너 막힘)과 그 값, 그날 아침 운전팀 메모.
- 매뉴얼 HX-45를 4회차 실전반과 같은 이름 · 같은 바이트로 싣는다(지식을 가져온 원문).

VS Code 2 추가 단계(원인을 없애는 정비를 언제 할지까지 추천하기 — 실습흐름.md 「### 실전반 덧붙임」): 정비 관리(CMMS)의 표준 작업 — 쿨러 핀 세척에 설비를 세우는 시간.
extra/task_standards.csv 한 파일이다(앞 판의 덧붙임 ZIP은 data/business/에 풀었다). 학생의 납기 도구가 추가 단계에서 이 자리를 읽는다.
- 값은 업무 DB 시드의 설비별 정비 기준(it/supabase/seed.sql:34~35 ent.maintenance_profiles.clean_h)을 생성할 때마다 읽는다(손으로 적지 않는다).
  clean_h가 쿨러 핀 세척의 정지 시간이라는 것은 it/supabase/migrations/20261008000037_cmms_task_standards.sql:2 · 5 · 45(「쿨러 핀 세척은 설비별 정비 기준
  (maintenance_profiles)을 그대로 따른다」 · stop_h = clean_h), 3회차 06 랩이 같은 값을 「핀_세척_정지_시간 3시간 · CMMS 정비 기준(HYD-01)」으로 받은
  것은 data_session3.py:86 · 90. 조치 방법 번호는 랩의 매뉴얼 번호(HM-8.7 SOP-COOL-14 — 포털 업무 DB의 SOP-COOL-04와 같은 작업)다.
"""
import copy
import csv
import io
import json
import random
import re
from datetime import datetime, timedelta

import data_session2_design as DD
import data_session4 as D4
import data_session5_agent as A
from lab_package import system_root

UNIT, LIKE = DD.NEW_UNIT['설비코드'], DD.NEW_LIKE            # 'HYD-08' · 'HYD-04'
MODEL = 'HPP-45B'                                           # HX-45.1 적용 범위(data_session4.py:74)
HX_NAME = '수냉 열교환기'                                     # 바탕 그래프 HYD-04:cooler의 이름 · 2회차 components.csv의 구성요소 이름
EXTRA = 'extra/'                                            # 추가 단계 자료의 랩 맨 위 자리 — project_layout.EXTRA_FOLDER(생성기가 같은지 본다)
NEW = EXTRA + 'new_unit/'                                   # 8호기 자료 — 2회차와 같은 이름(extra/new_unit/), 생성기 new_unit.FOLDER와 같다
HX_FILE = NEW + D4.HX_FILE                                  # 랩 폴더 기준 — 이름은 4회차 실전반 랩과 같다
UNIT_ONLY = {'Component': ('serial',), 'Sensor': ('instrument_tag',)}      # 한 대마다 다른 값 — 근거가 없어 옮기지 않는다
ASSET_FROM_2ND = {'name': '설비명', 'functional_location': '기능위치', 'serial': '일련번호', 'installed': '설치일'}

# ───────────── VS Code 1 — 8호기 ─────────────
ALARM_ID = 6                                                # 통합반 VS Code 2의 경보 4 · 5와 겹치지 않게(작업 설계 3절 · 2판 검토 나4 e)
ALARM_AT = datetime(2026, 11, 21, 3, 52, 0, tzinfo=A.KST)  # 8호기 설치(2026-11-16, NEW_UNIT) 뒤 · 1호기 경보 셋(11-03 · 10 · 17) 뒤 — 값 기록이 시각 차례로 이어진다
# 경보 패턴: 1호기와 같은 냉각 성능 저하 경보다 — HX-45.2(data_session4.py:79 「경보 (냉각 성능 저하)」)와 HM-8.3이 같은 경보를 적고,
# 이 랩의 그래프는 수냉 열교환기도 냉각 구성 요소 cooler로 둔다(HYD-04:cooler — build_labs.py:52 NAME_ALIAS 「수냉 열교환기 → cooler」).
ALARM_PATTERN = 'COOLER_DEGRADATION'
# 경보 글: HX-45.2의 판정 문장(data_session4.py:85 — 매뉴얼 15행) 그대로의 조건 — 1호기 경보 글이 HM-8.3 판정 문장의 조건인 것과 같은 꼴
ALARM_MESSAGE = '유온 55 ℃ 초과 · 열교환기 출구 유온 52 ℃ 초과 · 유온 상승 중'
# 그 밤 값(평균, 흔들림) — 냉각수 스트레이너가 막혀 냉각수 유량이 HX-45.2 경보 기준(12 L/min 미만, 정상 16 이상 · 2회차 정상값 18)보다 낮고,
# 그래서 출구 유온이 경보 기준(52 ℃ 초과)을 넘고 유온이 55 ℃를 넘어 오른다(TS1은 1호기 경보들처럼 10분 동안 0.8 ℃ 오른다).
# 값은 10분 내내 기준과 멀리 떨어지게 두어, 매뉴얼이 정하지 않은 증거 구간 · 「유량 정상」의 기준(hx_knowledge 주석)을 어떻게 잡아도 견준 결과가 같다
# (reference/session5_practical_trials.py가 30 · 60 · 120초와 12 · 16 L/min으로 본다).
VALUES = {'FS2': (9.6, 0.3), 'TS2': (53.6, 0.3), 'TS1': (56.4, 0.3)}
VALUES_SEED = 8

# 운전팀 메모 — 1호기 메모(data_session5_agent.MEMO)와 같은 꼴, 8호기 경보 한 건. 그 밤 값으로는 가를 수 없는 것(밸브인지 스트레이너인지)이 들어 있다.
MEMO_FILE = NEW + 'operations_memo.md'                      # 랩 폴더 기준
MEMO = f'''# 운전팀 메모 — 8호기 열교환기 경보가 뜬 날 아침 현장에서 본 것

밤사이 8호기(HYD-08)에 냉각 성능 저하 경보({ALARM_PATTERN})가 뜬 날, 아침 근무 운전팀이 수냉 열교환기 쪽을 열어 보고 적은 메모입니다.

## 11월 21일(토) 03:52 경보
- 냉각수 공급 밸브와 회수 밸브는 끝까지 열려 있었다.
- 냉각수 스트레이너 망에 배관 이물질이 걸려 막혀 있었다. 망을 꺼내 청소했다.
- 청소 뒤 냉각수 유량이 18 L/min 안팎으로 돌아왔고, 출구 유온도 48 ℃ 아래로 내려왔다.
'''


def node(labels, **props):
    return {'labels': labels, 'props': props}


def rel(kind, a, b, **props):
    return {'type': kind, 'a': a, 'b': b, 'props': props}


def unit_copy(base):
    """바탕 그래프의 LIKE(4호기) 설비 · 구성 요소 · 센서와 그 관계를 UNIT(8호기)로 옮긴 (노드, 관계). 센서가 재는 양 · 구성 요소의 부품은 바탕의 노드에 잇는다."""
    ids = {n['props']['id'] for n in base['nodes']}
    if UNIT in ids or any(i.startswith(UNIT + ':') for i in ids):
        raise ValueError(f'바탕 그래프에 이미 {UNIT}이 있습니다 — 실전반 4회차 그래프처럼 8호기를 담은 바탕을 받았으면 unit_copy를 빼고 그 노드를 씁니다.')
    by_id = {n['props']['id']: n for n in base['nodes']}
    if LIKE not in by_id or by_id[LIKE]['props'].get('model') != MODEL:
        raise ValueError(f'바탕 그래프에 {MODEL} 설비 {LIKE}가 없어 {UNIT}을 옮겨 지을 자리가 없습니다.')
    mine = {LIKE} | {r['b'] for r in base['rels'] if r['type'] == 'HAS_COMPONENT' and r['a'] == LIKE}
    mine |= {r['b'] for r in base['rels'] if r['type'] == 'MONITORED_BY' and r['a'] in mine}
    if any(i != LIKE and not i.startswith(LIKE + ':') for i in mine):
        raise ValueError(f'{LIKE}의 구성 요소 · 센서 id가 「{LIKE}:」로 시작하지 않아 이름을 옮길 수 없습니다: {sorted(i for i in mine if not i.startswith(LIKE))[:5]}')
    move = lambda i: UNIT + i[len(LIKE):] if i in mine else i
    nodes = []
    for i in sorted(mine):
        n = copy.deepcopy(by_id[i])
        n['props']['id'] = move(i)
        for label in n['labels']:
            for key in UNIT_ONLY.get(label, ()):
                n['props'].pop(key, None)
        if 'Asset' in n['labels']:
            n['props'] |= {key: DD.NEW_UNIT[col] for key, col in ASSET_FROM_2ND.items()}
        nodes.append(n)
    rels = [rel(r['type'], move(r['a']), move(r['b']), **copy.deepcopy(r['props'])) for r in base['rels'] if r['a'] in mine]
    return nodes, rels


def hx_steps():
    """HX-45 매뉴얼의 SOP 절(### SOP-HX-…)마다 번호 붙은 줄 → 작업 단계 노드와 HAS_STEP 관계. 꼴은 HM-8 지식과 같다(<SOP>:step<N> · order · text)."""
    out, rels, sop = [], [], None
    for line in D4.HX45.split('\n'):
        if line.startswith('#'):
            sop = next((w for w in line.split() if w.startswith('SOP-HX-')), None)
        head, dot, text = line.partition('. ')
        if sop and dot and head.isdigit():
            out.append(node(['Step'], id=f'{sop}:step{head}', order=int(head), text=text.strip()))
            rels.append(rel('HAS_STEP', sop, f'{sop}:step{head}'))
    if {r['a'] for r in rels} != {'SOP-HX-11', 'SOP-HX-12', 'SOP-HX-21', 'SOP-HX-22'}:
        raise ValueError(f'HX-45 매뉴얼에서 작업 단계를 읽은 SOP가 {sorted({r["a"] for r in rels})}입니다 — 네 SOP 모두 번호 붙은 단계가 있어야 합니다.')
    return out, rels


def hx_knowledge(nodes, rels):
    """HX-45.3 고장 유형 · 원인 · 증거와 HX-45.4 · 45.6 조치 방법(매뉴얼 줄은 data_session4.HX45 기준) — HPP-45B 설비의 수냉 열교환기에 잇는다.
    증상 「유온 상승」은 HM-8 지식의 증상 노드(sym:ts1-rise — 같은 양 TS1의 같은 증상)를 함께 쓴다."""
    fm = 'fm:hx-cooling-loss'
    add = [
        node(['FailureMode'], id=fm, name='열교환기 냉각 성능 상실'),                          # 매뉴얼 17행 절 제목
        node(['Symptom'], id='sym:ts2-rise', name='출구 유온 상승'),                           # 18행 「유온 상승과 출구 유온 상승으로 나타난다」
        node(['Cause'], id='cause:hx-coolant-flow-low', name='냉각수 유량 부족', prior=0.5),   # 20행
        node(['Cause'], id='cause:hx-plate-scale', name='플레이트 스케일', prior=0.5),         # 21행
        # 20행 「최근 2분 냉각수 유량 FS2 평균이 12 L/min 미만이면 유량 부족」 — 괄호 속 두 까닭은 원인 이름이 아니라 확인할 곳이라 규칙 글에 남긴다
        node(['Evidence'], id='evd:hx-coolant-flow-low', name='최근 2분 냉각수 유량 평균 저하', tag='FS2',
             windowSeconds=120, expect='lt', threshold=12, rule='최근 2분 냉각수 유량 FS2 평균이 12 L/min 미만(냉각수 밸브가 덜 열림 · 냉각수 스트레이너 막힘)'),
        # 21행 「냉각수 유량 FS2가 정상인데」 — 정상의 기준은 HX-45.2 표의 정상 칸(13행 16 L/min 이상), 구간은 같은 절이 FS2에 쓴 「최근 2분」(20행)
        node(['Evidence'], id='evd:hx-scale-fs2-normal', name='최근 2분 냉각수 유량 평균 정상 범위', tag='FS2',
             windowSeconds=120, expect='gte', threshold=16, rule='최근 2분 냉각수 유량 FS2 평균이 16 L/min 이상(냉각수 유량은 정상)'),
        # 21행 「출구 유온 TS2가 52 ℃를 넘으면」 — 구간은 매뉴얼에 없어 같은 절의 「최근 2분」으로 둔다(보고의 「정해야 할 것」)
        node(['Evidence'], id='evd:hx-scale-ts2-high', name='최근 2분 출구 유온 평균 상승', tag='TS2',
             windowSeconds=120, expect='gt', threshold=52, rule='최근 2분 열교환기 출구 유온 TS2 평균이 52 ℃ 초과'),
        # 조치 종류(actionType)는 HM-8 지식과 같은 값 — HX-45.4 원격 조치(24행), HX-45.6 근본 조치는 정비 요청(45행 「CMMS 작업지시로 발행」 — 장부 이름 「정비 요청」)
        node(['Skill'], id='SOP-HX-11', name='냉각수 밸브 전개', actionType='원격 조치'),              # 26행
        node(['Skill'], id='SOP-HX-12', name='냉각수 밸브 전개와 부하 80 %', actionType='원격 조치'),   # 33행
        node(['Skill'], id='SOP-HX-21', name='냉각수 스트레이너 청소', actionType='정비 요청'),        # 47행
        node(['Skill'], id='SOP-HX-22', name='플레이트 팩 세척', actionType='정비 요청'),              # 52행
    ]
    places = A.manual_places(D4.HX45)      # 조치 방법마다 매뉴얼 절 번호 · 절 첫머리 글(HM-8 지식과 같은 칸)
    for n in add:
        if 'Skill' in n['labels']:
            n['props'] |= dict(zip(('manualSection', 'manualText'), places[n['props']['id']]))
    steps, step_rels = hx_steps()
    add += steps
    known = {n['props']['id'] for n in nodes}
    if 'sym:ts1-rise' not in known:
        raise ValueError('그래프에 HM-8 지식의 증상 sym:ts1-rise(유온 상승)가 없습니다 — 열교환기 고장 유형이 함께 쓸 증상 노드를 찾지 못했습니다.')
    assets = {n['props']['id'] for n in nodes if 'Asset' in n['labels'] and n['props'].get('model') == MODEL}
    names = {n['props']['id']: n['props'].get('name') for n in nodes}
    where = sorted(r['b'] for r in rels if r['type'] == 'HAS_COMPONENT' and r['a'] in assets and names.get(r['b']) == HX_NAME)
    if sorted(assets) != sorted({w.split(':')[0] for w in where}) or not where:
        raise ValueError(f'{MODEL} 설비({sorted(assets)})마다 「{HX_NAME}」 구성 요소가 하나씩 있어야 합니다(찾은 것: {where}).')
    add_rels = [
        rel('INDICATES', 'sym:ts1-rise', fm), rel('INDICATES', 'sym:ts2-rise', fm),
        rel('CAUSES', 'cause:hx-coolant-flow-low', fm), rel('CAUSES', 'cause:hx-plate-scale', fm),
        rel('EVIDENCED_BY', 'cause:hx-coolant-flow-low', 'evd:hx-coolant-flow-low'),
        rel('EVIDENCED_BY', 'cause:hx-plate-scale', 'evd:hx-scale-fs2-normal'),
        rel('EVIDENCED_BY', 'cause:hx-plate-scale', 'evd:hx-scale-ts2-high'),
        rel('MITIGATED_BY', fm, 'SOP-HX-11'), rel('MITIGATED_BY', fm, 'SOP-HX-12'),
        rel('REMEDIED_BY', fm, 'SOP-HX-21'), rel('REMEDIED_BY', fm, 'SOP-HX-22'),
        rel('ADDRESSES', 'SOP-HX-21', 'cause:hx-coolant-flow-low'), rel('ADDRESSES', 'SOP-HX-22', 'cause:hx-plate-scale'),
    ] + step_rels + [rel('OCCURS_IN', fm, w) for w in where]
    return add, add_rels


def unit_graph(integrated_text):
    """통합반 그래프 글(data/model/graph.json) → 더할 그래프 글 {nodes, rels}(8호기 설비 · 구성 요소 · 센서와 열교환기 지식). 더한 그래프에 같은 id가 있거나
    끝이 없는 관계가 있으면 멈춘다."""
    g = json.loads(integrated_text)
    unit_nodes, unit_rels = unit_copy(g)
    hx_nodes, hx_rels = hx_knowledge(g['nodes'] + unit_nodes, g['rels'] + unit_rels)
    nodes, rels = g['nodes'] + unit_nodes + hx_nodes, g['rels'] + unit_rels + hx_rels
    ids = [n['props']['id'] for n in nodes]
    twice = sorted({i for i in ids if ids.count(i) > 1})
    loose = [f'{r["type"]} {r["a"]} → {r["b"]}' for r in rels if r['a'] not in set(ids) or r['b'] not in set(ids)]
    if twice or loose:
        raise ValueError(f'8호기를 더한 그래프 — 같은 id {twice[:5]} · 끝이 없는 관계 {loose[:5]}')
    return json.dumps({'nodes': unit_nodes + hx_nodes, 'rels': unit_rels + hx_rels}, ensure_ascii=False, indent=1) + '\n'


def _csv_rows(rows):
    out = io.StringIO()
    csv.writer(out, lineterminator='\n').writerows(rows)
    return out.getvalue()


def value_rows():
    """경보 6의 값 — 1호기 경보와 같은 꼴(경보 10분 전부터 경보 시각까지 5초마다, 품질 good), 시각 · 값 이름 차례."""
    rnd = random.Random(VALUES_SEED)
    rows = []
    for tag, (mean, jitter) in VALUES.items():
        for k in range(120, -1, -1):
            when = ALARM_AT - timedelta(seconds=5 * k)
            drift = (120 - k) / 120 * (0.8 if tag == 'TS1' else 0)
            rows.append([UNIT, tag, when.isoformat(), round(mean + drift + rnd.uniform(-jitter, jitter), 2), 'good'])
    rows.sort(key=lambda r: (r[2], r[1]))
    return rows


def cause_extra(data):
    """통합반 VS Code 1의 data/ {상대 경로: 글} → 추가 단계 자료 {랩 폴더 기준 경로: 글}: extra/new_unit/에 8호기 자료 다섯 — 경보 · 값 기록은 data/의 그 파일과
    같은 열 이름으로, 그래프는 더할 노드 · 관계만. add-unit이 이것을 data/의 그 파일 뒤에 더한다. 더한 뒤에도 값 기록이 시각 차례로 이어져야 한다."""
    values = data['timeseries/values.csv']
    last = max(line.split(',')[2] for line in values.splitlines()[1:])
    added = value_rows()
    if min(r[2] for r in added) <= last:
        raise ValueError('8호기 경보의 값이 1호기 값 기록의 마지막 줄보다 앞섭니다 — 더한 뒤에도 값 기록이 시각 차례로 이어지게 경보 6을 뒤의 날로 둡니다.')
    head = lambda text: text.split('\n', 1)[0] + '\n'
    return {NEW + 'alarms.csv': head(data['alarms.csv']) + _csv_rows([[ALARM_ID, UNIT, ALARM_AT.isoformat(), ALARM_PATTERN, ALARM_MESSAGE]]),
            NEW + 'values.csv': head(values) + _csv_rows(added),
            NEW + 'graph.json': unit_graph(data['model/graph.json']),
            HX_FILE: D4.HX45,
            MEMO_FILE: MEMO}


# ───────────── VS Code 2 — 정비 관리(CMMS)의 표준 작업 ─────────────
TASKS_FILE = EXTRA + 'task_standards.csv'                   # 랩 폴더 기준
TASKS_COLUMNS = ['asset', 'sop', 'task', 'stop_h']          # 업무 DB ent.task_standards와 같은 뜻(sop · name · stop_h — 「생산을 멈추는 시간(h)」)
FIN_CLEANING = ('SOP-COOL-14', '쿨러 핀 세척')               # HM-8.7(매뉴얼 72행)


def task_standards_csv():
    """설비별 쿨러 핀 세척 정지 시간 — 업무 DB 시드의 ent.maintenance_profiles(asset, clean_h, …) 줄을 그대로 읽는다. 시드 꼴이 바뀌면 멈춘다."""
    seed = (system_root() / 'it/supabase/seed.sql').read_text(encoding='utf-8')
    block = re.search(r'insert into ent\.maintenance_profiles \(asset, clean_h, clean_cost[^)]*\) values\s*(.+?)\s*on conflict', seed, re.S)
    rows = re.findall(r"\('(HYD-\d+)', ([0-9.]+), [0-9.]+, [0-9.]+, [0-9.]+, (?:true|false)\)", block[1]) if block else []
    if not rows:
        raise ValueError('it/supabase/seed.sql에서 ent.maintenance_profiles(asset, clean_h, …) 줄을 찾지 못했습니다 — 시드 꼴이 바뀌었으면 task_standards_csv를 다시 맞춥니다.')
    out = io.StringIO()
    w = csv.writer(out, lineterminator='\n')
    w.writerow(TASKS_COLUMNS)
    w.writerows([asset, *FIN_CLEANING, hours] for asset, hours in rows)
    return out.getvalue()


def handover_extra(data):
    """통합반 VS Code 2의 data/ → 추가 단계 자료 {랩 폴더 기준 경로: 글}(정비 표준 작업 한 파일)."""
    return {TASKS_FILE: task_standards_csv()}


# 추가 단계 자료의 파일(랩 폴더 기준, 모두 extra/ 아래 — 생성기 check_extra가 본다)
FILES = {'cause': [NEW + name for name in ('alarms.csv', 'values.csv', 'graph.json')] + [HX_FILE, MEMO_FILE],
         'handover': [TASKS_FILE]}
# extra/ 밖(학생 폴더의 다른 파일 · 랩 폴더 옆 실습 가이드)에 한 번이라도 나오면 새어 든 것으로 보는 표식 — 그 자료에만 있는 글(생성기 extra_errors).
# cause: 8호기 설비 코드(바탕 그래프 · 1호기 자료에는 없다 — unit_copy가 멈춘다)와 8호기 운전팀 메모의 줄, handover: 정비 표준 작업 표의 열 이름 줄.
MARKS = {'cause': (UNIT, '스트레이너 망에'), 'handover': (','.join(TASKS_COLUMNS),)}
