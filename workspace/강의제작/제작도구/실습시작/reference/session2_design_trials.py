"""통합반 2회차 설계 랩(새 판 — session2_design_lab) 강사 참조 시험. 설계안(작업/2026-12-07_통합2-설계랩-다시짜기/설계안.md) 5절.

python reference/session2_design_trials.py <ontology-lab 폴더> --out <판정 폴더> [--pair <다른 과정의 ontology-lab 폴더>]

- 기대 답은 자료 생성기의 정의(data_session2_design의 줄 목록)에서 바로 센다 — 제공 코드나 graph.json을 거치지 않는다.
- 맞는 스키마 세 벌(ㄱ 다섯 클래스 · ㄴ 재는 것을 센서의 속성으로 · ㄷ 이름과 방향을 바꾸고 모델을 클래스로)이 넣기 전 검증을 통과하고 질문 1~4의 답이 독립 계산과 같아야 한다(넷째는 넓힌 뒤).
  세 벌 모두 센서와 구성 요소를 잇는 관계의 구성 요소 쪽 식별자를 센서 표의 「붙은곳」 칸으로 짓는다(칸 이름이 다른 식별자).
- 가이드 차례 그대로의 첫 바퀴(기대 답 셋 · 질문 표 한 줄)에서 `ask 1`이 맞음 · 종료 코드 0이고, 번호 없이 물으면 질문 표에 없는 질문의 기대 답은 알림 한 줄이어야 한다.
- 볼_것에 식별자(`클래스.id`)를 둔 맞는 표 · 기대 답이 지나가야 하고, 넓힌 뒤 build 화면에 이미 있던 인스턴스의 넓히기 전 → 뒤가 보여야 한다.
- 일부러 깨뜨린 스키마 · 기대 열일곱(①~⑰)과 덧붙인 다섯이 저마다 정해 둔 말로 걸려야 한다. 검사기 손상(ID 중복 · 끝점 없음 · 방향 뒤집음)도 잡아야 한다.
- 자가시험: 검증 하나를 늘 통과로 바꾼 사본으로 같은 시험을 돌려 적어도 하나가 실패해야 하고, 글자표 결함을 되살린 사본은 학생 조건에서 걸려야 한다.
- 모든 랩 명령은 학생 조건(reference/session2_project_trials.STUDENT — UTF-8 모드 꺼짐 · cp949 파이프)으로 돈다.
- 다른 자료(작은 도서 표)로도 build · ask가 돌고, 제공 코드에 이 자료의 이름이 박혀 있지 않은지 본다.
- 실전반 폴더(data/new_unit/가 있음)면 끝 단계를 맞는 세 벌마다 돈다(practical_cases): add → 내 표 그대로 build → 기대 답을 고치기 전 ask(새 설비 줄만 결과에만) →
  새 설비 몫을 더한 기대 답으로 ask(넷 같음) → 다섯째 질문(계통이 있는 표는 바로 같음, 없는 표는 「속성이 없어요」로 멈춘 뒤 넓혀 같음). add의 멈춤 셋도 본다.
  --pair를 주면 두 과정 폴더의 차이(코딩랩 K-10 — 얹은 단계의 파일만)를 센다.
"""
from pathlib import Path
import argparse
import csv
import io
import json
import os
import re
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import data_session2_design as DD      # noqa: E402
from reference.session2_project_trials import STUDENT      # noqa: E402

FEATURE_NAMES = ('classes.csv', 'properties.csv', 'relations.csv', 'questions.csv', 'expected.csv')
VALUES = {1: ['HYD-01', 'HYD-04'], 2: ['유온', '토출 압력'], 3: ['커플링 탄성체', '펌프 축 씰 키트(고온형 FKM)'], 4: ['2020-01-01', '2021-01-01'], 5: list(DD.NEW_VALUES)}
QUESTION_TEXT = {1: '어느 설비의 어느 구성 요소에 어떤 센서가 붙어 있는가', 2: '같은 것을 재는 센서를 설비끼리 모아 설비 모델과 함께 정상값과 한계를 견줄 수 있는가',
                 3: '어느 부품을 어느 설비의 어느 구성 요소가 함께 쓰는가(품명으로)', 4: '2020년보다 먼저 설치한 설비에서 한계가 적혀 있는 센서와 그 한계',
                 5: DD.NEW_QUESTION}


# ───────────── 기대 답 — 생성기 정의에서 바로 셈 ─────────────
def truth(new_unit=False):
    """new_unit = 실전반 끝 단계 — 받은 네 대에 새 설비 한 대(data_session2_design.new_unit_rows)를 더한 자료로 질문 1~4를 다시 세고, 새 질문(5)을 더한다."""
    rows = {'equipment.csv': DD.equipment_rows(), 'components.csv': DD.component_rows(), 'sensors.csv': DD.sensor_rows()}
    if new_unit:
        rows = {name: lines + DD.new_unit_rows()[name] for name, lines in rows.items()}
    eq = [dict(zip(DD.EQUIPMENT_COLS, r)) for r in rows['equipment.csv']]
    comp = [dict(zip(DD.COMPONENT_COLS, r)) for r in rows['components.csv']]
    sens = [dict(zip(DD.SENSOR_COLS, r)) for r in rows['sensors.csv']]
    parts = [dict(zip(DD.PART_COLS, r)) for r in DD.part_rows()]
    model = {e['설비코드']: e['모델'] for e in eq}
    installed = {e['설비코드']: e['설치일'] for e in eq}
    part_no = {p['품명']: p['품번'] for p in parts}
    out = {1: {}, 2: {}, 3: {}, 4: {}} | ({5: {}} if new_unit else {})
    for v in VALUES[1]:
        out[1][v] = [((s['붙은곳'], s['태그']), f'sensors.csv · {s["설비코드"]} · {s["태그"]}') for s in sens if s['설비코드'] == v]
    for v in VALUES[2]:
        out[2][v] = [((s['설비코드'], model[s['설비코드']], s['태그'], s['정상값'], s['한계'] or '없음'), f'sensors.csv · {s["설비코드"]} · {s["태그"]}; equipment.csv · {s["설비코드"]}')
                     for s in sens if s['재는것'] == v]
    for v in VALUES[3]:
        out[3][v] = [((c['설비코드'], c['구성요소']), f'components.csv · {c["설비코드"]} · {c["구성요소"]}') for c in comp if c['교체부품'] == part_no[v]]
    for v in VALUES[4]:
        out[4][v] = [((s['설비코드'], s['태그'], s['한계']), f'sensors.csv · {s["설비코드"]} · {s["태그"]}') for s in sens if installed[s['설비코드']] < v and s['한계']]
    four = sorted((a[0], a[1]) for a, _ in out[4]['2020-01-01'])
    assert four == sorted((c, t) for c in ('HYD-01', 'HYD-02') for t in ('TS1', 'PS1', 'VS1')), four      # 설계안 7절 8장 — HYD-01 · 02의 TS1 · PS1 · VS1 여섯 줄
    if new_unit:      # 새 질문 — 계통이 NEW_GROUP인 구성 요소에 붙은 센서(구성 요소 이름 · 태그 · 재는 것)
        group = {(c['설비코드'], c['구성요소']): c['계통'] for c in comp}
        for v in VALUES[5]:
            out[5][v] = [((s['붙은곳'], s['태그'], s['재는것']), f'sensors.csv · {v} · {s["태그"]}; components.csv · {v} · {s["붙은곳"]}')
                         for s in sens if s['설비코드'] == v and group[(v, s['붙은곳'])] == DD.NEW_GROUP]
    return out


def expected_rows(answers, numbers=(1, 2, 3), edit=None):
    rows = [[n, v, ' | '.join(a), ev] for n in numbers for v in VALUES[n] for a, ev in answers[n][v]]
    return edit(rows) if edit else rows


# ───────────── 스키마 세 벌 ─────────────
def schema_g(installed=None):
    """ㄱ — 설비 · 구성 요소 · 센서 · 재는 것 · 부품 다섯 클래스. installed = None(넓히기 전) · '날짜' · '글자' · '수'."""
    classes = [['Asset', '설비 대장에 올린 설비 한 대', 'equipment.csv', '{설비코드}', '설비 대장 한 줄이 설비 하나'],
               ['Component', '설비를 이루는 정비 품목 하나', 'components.csv', '{설비코드}:{구성요소}', '같은 이름이 설비마다 있어 설비코드를 함께'],
               ['Sensor', '구성 요소에 붙어 값을 재는 센서', 'sensors.csv', '{설비코드}:{태그}', '태그가 설비마다 같아 설비코드를 함께'],
               ['Quantity', '센서가 재는 것', 'sensors.csv', '{재는것}', '같은 것을 재는 센서를 모은다'],
               ['Part', '갈아 끼우는 예비 부품', 'spare_parts.csv', '{품번}', '품번 하나가 부품 하나']]
    props = [['Asset', 'code', '설비코드', '글자', '예', '질문 1의 물을 값'], ['Asset', 'model', '모델', '글자', '예', '질문 2가 모델을 견준다'],
             ['Component', 'name', '구성요소', '글자', '예', '질문 1 · 3의 답'], ['Component', 'group', '계통', '글자', '예', '네 대 모두 있음'],
             ['Sensor', 'tag', '태그', '글자', '예', '질문 1의 답'], ['Sensor', 'unit', '단위', '글자', '예', '값을 읽으려면 단위'],
             ['Sensor', 'normal', '정상값', '수', '예', '질문 2가 크기를 견준다'], ['Sensor', 'limit', '한계', '수', '아니오', '한계를 정하지 않은 센서가 있다'],
             ['Quantity', 'name', '재는것', '글자', '예', '질문 2의 물을 값'],
             ['Part', 'part_no', '품번', '글자', '예', '부품을 가리킨다'], ['Part', 'name', '품명', '글자', '예', '질문 3은 품명으로 묻는다']]
    if installed:
        props.insert(2, ['Asset', 'installed', '설치일', installed, '예', '이르다를 따지고 비면 답에서 빠진다'])
    rels = [['HAS_COMPONENT', '가진다', 'Asset', 'Component', '1:N', '종료마다', 'components.csv', '{설비코드}', '{설비코드}:{구성요소}', '구성 요소는 꼭 어느 설비에'],
            ['MONITORED_BY', '감시된다', 'Component', 'Sensor', '1:N', '종료마다', 'sensors.csv', '{설비코드}:{붙은곳}', '{설비코드}:{태그}', '센서가 없는 구성 요소도 있다'],
            ['MEASURES', '잰다', 'Sensor', 'Quantity', 'N:1', '시작마다', 'sensors.csv', '{설비코드}:{태그}', '{재는것}', '센서마다 재는 것 하나'],
            ['USES_PART', '쓴다', 'Component', 'Part', 'N:1', '없음', 'components.csv', '{설비코드}:{구성요소}', '{교체부품}', '구동 모터는 교체 부품이 없다']]
    questions = [[1, QUESTION_TEXT[1], ' | '.join(VALUES[1]), 'Asset.code', '', 'Component.name | Sensor.tag', '설비에서 센서까지'],
                 [2, QUESTION_TEXT[2], ' | '.join(VALUES[2]), 'Quantity.name', '', 'Asset.code | Asset.model | Sensor.tag | Sensor.normal | Sensor.limit', '재는 것에서 모델까지'],
                 [3, QUESTION_TEXT[3], ' | '.join(VALUES[3]), 'Part.name', '', 'Asset.code | Component.name', '품명에서 설비까지']]
    return {'classes.csv': classes, 'properties.csv': props, 'relations.csv': rels, 'questions.csv': questions}


Q4 = {'g': [4, QUESTION_TEXT[4], ' | '.join(VALUES[4]), 'Asset.installed 이르다', 'Sensor.limit 있음', 'Asset.code | Sensor.tag | Sensor.limit', '설치일로 넓힘'],
      'n': [4, QUESTION_TEXT[4], ' | '.join(VALUES[4]), 'Asset.installed 이르다', 'Sensor.limit 있음', 'Asset.code | Sensor.tag | Sensor.limit', '설치일로 넓힘'],
      'd': [4, QUESTION_TEXT[4], ' | '.join(VALUES[4]), 'Machine.installed 이르다', 'Gauge.limit 있음', 'Machine.code | Gauge.tag | Gauge.limit', '설치일로 넓힘']}


def schema_n(installed=None):
    """ㄴ — 재는 것은 센서의 속성, 부품은 클래스(넷)."""
    s = schema_g(installed)
    s['classes.csv'] = [c for c in s['classes.csv'] if c[0] != 'Quantity']
    s['properties.csv'] = [p for p in s['properties.csv'] if p[0] != 'Quantity'] + [['Sensor', 'what', '재는것', '글자', '예', '질문 2의 물을 값']]
    s['relations.csv'] = [r for r in s['relations.csv'] if r[0] != 'MEASURES']
    s['questions.csv'][1] = [2, QUESTION_TEXT[2], ' | '.join(VALUES[2]), 'Sensor.what', '', 'Asset.code | Asset.model | Sensor.tag | Sensor.normal | Sensor.limit', '센서에서 모델까지']
    return s


def schema_d(installed=None):
    """ㄷ — 이름과 방향을 바꾼 판(센서 → 구성 요소 N:1, 구성 요소 → 설비 N:1), 설비 모델을 클래스로."""
    classes = [['Machine', '설비 한 대', 'equipment.csv', '{설비코드}', '대장 한 줄'],
               ['Model', '설비 모델', 'equipment.csv', '{모델}', '같은 모델의 설비가 모인다'],
               ['Piece', '설비의 정비 품목', 'components.csv', '{설비코드}:{구성요소}', '설비마다 같은 이름'],
               ['Gauge', '값을 재는 센서', 'sensors.csv', '{설비코드}:{태그}', '설비마다 같은 태그'],
               ['Spare', '예비 부품', 'spare_parts.csv', '{품번}', '품번 하나']]
    props = [['Machine', 'code', '설비코드', '글자', '예', '물을 값'], ['Model', 'name', '모델', '글자', '예', '질문 2'],
             ['Piece', 'name', '구성요소', '글자', '예', '질문 1 · 3'], ['Gauge', 'tag', '태그', '글자', '예', '질문 1'], ['Gauge', 'what', '재는것', '글자', '예', '질문 2'],
             ['Gauge', 'normal', '정상값', '수', '예', '질문 2'], ['Gauge', 'limit', '한계', '수', '아니오', '빈 한계'],
             ['Spare', 'code', '품번', '글자', '예', '부품'], ['Spare', 'name', '품명', '글자', '예', '질문 3']]
    if installed:
        props.insert(1, ['Machine', 'installed', '설치일', installed, '예', '넓힘'])
    rels = [['PART_OF', '에 속한다', 'Piece', 'Machine', 'N:1', '시작마다', 'components.csv', '{설비코드}:{구성요소}', '{설비코드}', '품목은 꼭 설비 하나에'],
            ['ATTACHED_TO', '에 붙어 있다', 'Gauge', 'Piece', 'N:1', '시작마다', 'sensors.csv', '{설비코드}:{태그}', '{설비코드}:{붙은곳}', '센서는 꼭 품목 하나에'],
            ['OF_MODEL', '의 모델이다', 'Machine', 'Model', 'N:1', '시작마다', 'equipment.csv', '{설비코드}', '{모델}', '설비마다 모델 하나'],
            ['NEEDS', '을 쓴다', 'Piece', 'Spare', 'N:1', '없음', 'components.csv', '{설비코드}:{구성요소}', '{교체부품}', '빈 교체부품']]
    questions = [[1, QUESTION_TEXT[1], ' | '.join(VALUES[1]), 'Machine.code', '', 'Piece.name | Gauge.tag', '거꾸로 따라간다'],
                 [2, QUESTION_TEXT[2], ' | '.join(VALUES[2]), 'Gauge.what', '', 'Machine.code | Model.name | Gauge.tag | Gauge.normal | Gauge.limit', '센서에서 모델까지'],
                 [3, QUESTION_TEXT[3], ' | '.join(VALUES[3]), 'Spare.name', '', 'Machine.code | Piece.name', '품명에서 설비까지']]
    return {'classes.csv': classes, 'properties.csv': props, 'relations.csv': rels, 'questions.csv': questions}


SCHEMAS = {'ㄱ': ('g', schema_g), 'ㄴ': ('n', schema_n), 'ㄷ': ('d', schema_d)}
# 실전반 끝 단계의 다섯째 질문 — ㄱ · ㄴ은 계통을 이미 구성 요소의 속성(group)으로 두었고, ㄷ은 없어 넓힌다(WIDEN5)
Q5 = {'g': [5, QUESTION_TEXT[5], ' | '.join(VALUES[5]), 'Asset.code', f'Component.group 같다 {DD.NEW_GROUP}', 'Component.name | Sensor.tag | Quantity.name', '새 질문'],
      'n': [5, QUESTION_TEXT[5], ' | '.join(VALUES[5]), 'Asset.code', f'Component.group 같다 {DD.NEW_GROUP}', 'Component.name | Sensor.tag | Sensor.what', '새 질문'],
      'd': [5, QUESTION_TEXT[5], ' | '.join(VALUES[5]), 'Machine.code', f'Piece.system 같다 {DD.NEW_GROUP}', 'Piece.name | Gauge.tag | Gauge.what', '새 질문']}
WIDEN5 = {'d': ['Piece', 'system', '계통', '글자', '예', '새 질문이 냉각 계통을 묻는다']}


def first_tables():
    """가이드 04단계 그대로의 첫 바퀴 표 — 질문 1에 쓰는 클래스 셋 · 관계 둘 · 이름과 코드 속성, 질문 표는 질문 1 한 줄."""
    g = schema_g()
    return {'classes.csv': g['classes.csv'][:3], 'properties.csv': [p for p in g['properties.csv'] if p[1] in ('code', 'tag') or (p[0], p[1]) == ('Component', 'name')],
            'relations.csv': g['relations.csv'][:2], 'questions.csv': [g['questions.csv'][0]]}


def id_look(base):
    """질문 1의 볼_것을 식별자 둘(`Component.id | Sensor.id`)로 둔 맞는 표 — 사람마다 달라도 되는 다른 꼴."""
    s = {k: [list(r) for r in v] for k, v in base.items()}
    s['questions.csv'][0] = [1, QUESTION_TEXT[1], ' | '.join(VALUES[1]), 'Asset.code', '', 'Component.id | Sensor.id', '식별자로 답을 본다']
    return s


def id_expected(answers, fake=False):
    """id_look의 기대 답 — 질문 1은 식별자 값(설비코드:구성요소 · 설비코드:태그), 질문 2 · 3은 그대로. fake = 한 줄의 구성 요소 이름을 지어낸 값으로(근거 확인이 조각을 실제로 보는지)."""
    rows = []
    for n in (1, 2, 3):
        for v in VALUES[n]:
            for a, ev in answers[n][v]:
                rows.append([n, v, f'{v}:{a[0]} | {v}:{a[1]}' if n == 1 else ' | '.join(a), ev])
    if fake:
        i = next(i for i, r in enumerate(rows) if r[0] == 1)
        rows[i][2] = rows[i][2].split(' | ')[0].split(':')[0] + ':없는 것 | ' + rows[i][2].split(' | ')[1]
    return rows


def first_lap(starter, work, answers):
    """가이드 차례 그대로의 첫 바퀴 — 03에서 기대 답 셋을 다 적고, 04에서 질문 표에 질문 1만 적은 채 05의 build → ask 1.
    ask 1은 질문 1만 견주어 결론이 맞음 · 종료 코드 0이어야 하고, 번호 없이 물으면 질문 2 · 3의 기대 답은 걸림이 아니라 알림 한 줄이어야 한다."""
    folder = copy(starter, work, 'first-lap')
    write_tables(folder, first_tables() | {'expected.csv': expected_rows(answers)})
    rc_b, out_b, s_b, _ = run(folder, 'build')
    rc1, out1, s1, _ = run(folder, 'ask', '1')
    rc0, out0, s0, _ = run(folder, 'ask')
    later = sum(len(answers[n][v]) for n in (2, 3) for v in VALUES[n])
    notice = f'질문 표에 아직 없는 질문 2 · 3의 기대 답 {later}줄 — 질문 표에 더하면 견줍니다'
    record = {'build': {'rc': rc_b, 'passed': s_b.get('passed')},
              'ask 1': {'rc': rc1, 'verdicts': {n: q['verdict'] for n, q in s1.get('questions', {}).items()}, 'pending': s1.get('pending'), 'first_line': out1.splitlines()[1:2]},
              'ask': {'rc': rc0, 'pending': s0.get('pending'), 'notice_shown': notice in out0}}
    record['ok'] = (rc_b == 0 and s_b.get('passed') and rc1 == 0 and record['ask 1']['verdicts'] == {'1': '같음'} and s1.get('pending') is None
                    and '질문 2' not in out1 and rc0 == 0 and s0.get('pending') == {'numbers': [2, 3], 'rows': later} and record['ask']['notice_shown'])
    return record


def id_answer(starter, work, answers):
    """볼_것에 식별자(`클래스.id`)를 둔 맞는 표 · 맞는 기대 답 — 근거 확인이 식별자를 조각으로 나눠 보므로 지나가야 한다."""
    folder = copy(starter, work, 'id-answer')
    write_tables(folder, id_look(schema_g()) | {'expected.csv': id_expected(answers)})
    rc_b, out_b, s_b, _ = run(folder, 'build')
    rc, out, s, _ = run(folder, 'ask', '1')
    q = s.get('questions', {}).get('1', {})
    return {'build': rc_b, 'rc': rc, 'verdict': q.get('verdict'), 'problems': q.get('problems', [])[:3],
            'ok': rc_b == 0 and rc == 0 and q.get('verdict') == '같음'}


# ───────────── 랩 사본 · 표 쓰기 · 학생 조건 실행 ─────────────
def copy(starter, work, name):
    target = work / name
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(starter, target, ignore=shutil.ignore_patterns('__pycache__', 'output'))
    return target


def write_tables(folder, tables):
    for name, rows in tables.items():
        path = folder / 'app/features' / name
        lines = path.read_text(encoding='utf-8').splitlines()
        head = [x for x in lines if x.startswith('#')][:1] + [next(x for x in lines if not x.startswith('#'))]
        buf = io.StringIO(newline='')
        csv.writer(buf, lineterminator='\n').writerows(rows)
        path.write_text('\n'.join(head) + '\n' + buf.getvalue(), encoding='utf-8', newline='')


def run(folder, *args):
    """랩 명령 하나를 학생 조건(STUDENT)으로. → (종료 코드, 출력, result.json의 summary). 글자표 문제가 보이면 실패."""
    result = subprocess.run([sys.executable, 'run.py', *args, '--no-open'], cwd=folder, capture_output=True, env=os.environ | STUDENT)
    raw = result.stdout + result.stderr
    try:
        output = raw.decode('utf-8')
    except UnicodeDecodeError as e:
        raise AssertionError((str(folder), args, f'출력이 UTF-8이 아닙니다({e})', raw[:300]))
    for mark in ('UnicodeEncodeError', 'UnicodeDecodeError', 'EncodingWarning', '�', 'Traceback'):
        if mark in output:
            raise AssertionError((str(folder), args, f'학생 조건에서 문제({mark!r})', output[-1500:]))
    saved = folder / 'output/result.json'
    data = json.loads(saved.read_text(encoding='utf-8')) if saved.exists() else {}
    return result.returncode, output, data.get('summary', {}), data


# ───────────── 맞는 세 벌 ─────────────
def correct(starter, work, answers, label):
    key, make = SCHEMAS[label]
    folder = copy(starter, work, f'correct-{key}')
    write_tables(folder, make() | {'expected.csv': expected_rows(answers)})
    record = {}
    rc, out, s, _ = run(folder, 'build')
    assert rc == 0 and s.get('passed'), (label, 'build', out[-1500:])
    record['build'] = {'notices': len(s['notices']), 'classes': {c: v['instances'] for c, v in s['classes'].items()}, 'relations': {r: v['links'] for r, v in s['relations'].items()}}
    rc, out, s, _ = run(folder, 'ask')
    verdicts = {n: q['verdict'] for n, q in s['questions'].items()}
    assert rc == 0 and verdicts == {'1': '같음', '2': '같음', '3': '같음'}, (label, verdicts, out[-2000:])
    record['ask_1_3'] = {n: [(v['value'], v['expected'], v['got']) for v in q['values']] for n, q in s['questions'].items()}
    write_tables(folder, {'questions.csv': make()['questions.csv'] + [Q4[key]], 'expected.csv': expected_rows(answers, (1, 2, 3, 4))})
    run(folder, 'build')
    rc, out, s, _ = run(folder, 'ask', '4')
    assert s['questions']['4']['verdict'] == '못 물음' and 'installed 속성이 없어요' in s['questions']['4']['reason'], (label, s, out[-1500:])
    record['ask_4_before'] = s['questions']['4']['reason']
    write_tables(folder, {'properties.csv': make('날짜')['properties.csv']})
    rc, out, s, _ = run(folder, 'build')
    assert rc == 0 and s.get('passed'), (label, 'build after widen', out[-1500:])
    filled = f'{"Machine" if key == "d" else "Asset"} 4개 가운데 4개에 installed 값이 채워졌습니다'      # 08 넓히기 — 이미 있던 인스턴스에도 새 값이 들어간 것이 화면에 보인다
    assert filled in out and '넓히기 전 → 뒤' in out, (label, 'widen before → after', out[-2000:])
    record['widen_shown'] = filled
    rc, out, s, _ = run(folder, 'ask')
    verdicts = {n: q['verdict'] for n, q in s['questions'].items()}
    assert rc == 0 and verdicts == {str(n): '같음' for n in (1, 2, 3, 4)}, (label, verdicts, out[-2000:])
    record['ask_1_4'] = {n: [(v['value'], v['expected'], v['got']) for v in q['values']] for n, q in s['questions'].items()}
    return folder, record


# ───────────── 깨뜨린 것 — (이름, 바꿀 표, 볼 것) ─────────────
def broken_cases(answers):
    g = schema_g()

    def with_rows(base, name, change):
        out = {k: [list(r) for r in v] for k, v in base.items()}
        out[name] = change(out[name])
        return out

    def comp_name_only(card):
        s = with_rows(g, 'classes.csv', lambda rows: [r if r[0] != 'Component' else ['Component', r[1], r[2], '{구성요소}', '이름 하나로'] for r in rows])
        s['relations.csv'] = [['HAS_COMPONENT', '가진다', 'Asset', 'Component', card, '종료마다', 'components.csv', '{설비코드}', '{구성요소}', '이름으로'],
                              ['MONITORED_BY', '감시된다', 'Component', 'Sensor', '1:N', '종료마다', 'sensors.csv', '{붙은곳}', '{설비코드}:{태그}', '붙은곳으로'],
                              ['MEASURES', '잰다', 'Sensor', 'Quantity', 'N:1', '시작마다', 'sensors.csv', '{설비코드}:{태그}', '{재는것}', ''],
                              ['USES_PART', '쓴다', 'Component', 'Part', 'N:M' if card == 'N:M' else 'N:1', '없음', 'components.csv', '{구성요소}', '{교체부품}', '']]
        s['relations.csv'][2][9] = s['relations.csv'][3][9] = '까닭'
        return s

    two = comp_name_only('N:M')
    two['properties.csv'].append(['Sensor', 'code', '설비코드', '글자', '예', '설비코드로 거른다'])
    two['questions.csv'][0] = [1, QUESTION_TEXT[1], ' | '.join(VALUES[1]), 'Sensor.code', '', 'Component.name | Sensor.tag', '센서에서 출발']
    flat = {'classes.csv': [['Sensor', '센서', 'sensors.csv', '{설비코드}:{태그}', '센서 표만']],
            'properties.csv': [['Sensor', c, k, t, '예' if c != 'limit' else '아니오', '칸 그대로'] for c, k, t in
                               (('code', '설비코드', '글자'), ('place', '붙은곳', '글자'), ('tag', '태그', '글자'), ('what', '재는것', '글자'), ('normal', '정상값', '수'), ('limit', '한계', '수'))],
            'relations.csv': [],
            'questions.csv': [[1, QUESTION_TEXT[1], ' | '.join(VALUES[1]), 'Sensor.code', '', 'Sensor.place | Sensor.tag', '센서 표만으로'],
                              [2, QUESTION_TEXT[2], ' | '.join(VALUES[2]), 'Sensor.what', '', 'Asset.code | Asset.model | Sensor.tag | Sensor.normal | Sensor.limit', '센서 표만으로'],
                              [3, QUESTION_TEXT[3], ' | '.join(VALUES[3]), 'Part.name', '', 'Asset.code | Component.name', '센서 표만으로']]}
    first = {'classes.csv': g['classes.csv'][:3], 'properties.csv': [p for p in g['properties.csv'] if p[1] in ('code', 'tag') or (p[0], p[1]) == ('Component', 'name')],
             'relations.csv': g['relations.csv'][:2],
             'questions.csv': [g['questions.csv'][0], [2, QUESTION_TEXT[2], ' | '.join(VALUES[2]), 'Sensor.what', '', 'Asset.code | Asset.model | Sensor.tag | Sensor.normal | Sensor.limit', '첫 바퀴 표로 묻기']]}
    part_text = with_rows(g, 'classes.csv', lambda rows: [r for r in rows if r[0] != 'Part'])
    part_text['properties.csv'] = [p for p in g['properties.csv'] if p[0] != 'Part'] + [['Component', 'part', '교체부품', '글자', '아니오', '부품을 글자로']]
    part_text['relations.csv'] = [r for r in g['relations.csv'] if r[0] != 'USES_PART']

    def fabricate(rows):
        i = next(i for i, r in enumerate(rows) if r[0] == 2 and r[1] == '유온' and r[2].startswith('HYD-01 |'))
        rows[i] = [2, '유온', rows[i][2].replace(' | 48 | ', ' | 50 | '), rows[i][3]]
        return rows

    def drop_one(rows):
        i = next(i for i, r in enumerate(rows) if r[0] == 1 and r[1] == 'HYD-01')
        return rows[:i] + rows[i + 1:]

    def spaced(rows):
        """근거의 찾는 값을 ` · ` 대신 빈칸으로 이어 적은 꼴(사람이 흔히 쓰는 `sensors.csv · HYD-01 TS1` — 06-2 녹화 전 시험에서 Codex가 쓴 꼴). 값 안의 빈칸(「오일 쿨러」)은 그대로."""
        def part(text):
            name, *values = [x.strip() for x in text.split(' · ')]
            return f'{name} · ' + ' '.join(values)
        return [[*r[:3], '; '.join(part(p) for p in r[3].split(';') if p.strip())] for r in rows]

    four = lambda s, cond='Sensor.limit 있음', kind='날짜': (s | {'properties.csv': schema_g(kind)['properties.csv'],
                                                              'questions.csv': s['questions.csv'] + [[*Q4['g'][:4], cond, *Q4['g'][5:]]]})
    exp = expected_rows(answers)
    exp4 = expected_rows(answers, (1, 2, 3, 4))
    bad = lambda check, word: ('build', check, word)
    return [
        ('①', comp_name_only('1:N') | {'expected.csv': exp}, [bad('카디널리티', '관계 HAS_COMPONENT(1:N)는 「Component 하나에 Asset 하나까지」로 정했는데, `오일 쿨러`에 Asset 3개가 이어졌어요'), ('notice', '식별자', '`오일 쿨러` 하나에 components.csv:2 · 11 · 20줄')]),
        ('②', two | {'expected.csv': exp}, [('ask', '1', '같음'), ('ask', '2', '다름'), ('rows', '2', 'only_result')]),
        ('③', with_rows(g, 'properties.csv', lambda rows: [r if r[:2] != ['Sensor', 'limit'] else [*r[:4], '예', r[5]] for r in rows]) | {'expected.csv': exp},
         [bad('필수 여부', '빈 줄이 28개')]),
        ('④', with_rows(g, 'relations.csv', lambda rows: [r if r[0] != 'USES_PART' else [*r[:5], '시작마다', *r[6:]] for r in rows]) | {'expected.csv': exp},
         [bad('적어도 하나', 'USES_PART 연결이 하나도 없는 Component 인스턴스가 4개')]),
        ('⑤', with_rows(g, 'relations.csv', lambda rows: [r if r[0] != 'MONITORED_BY' else [*r[:5], '양쪽', *r[6:]] for r in rows]) | {'expected.csv': exp},
         [bad('적어도 하나', 'MONITORED_BY 연결이 하나도 없는 Component 인스턴스가 8개')]),
        ('⑥', with_rows(g, 'properties.csv', lambda rows: [r for r in rows if r[:2] != ['Sensor', 'normal']] + [['Quantity', 'normal', '정상값', '수', '예', '재는 것의 값']]) | {'expected.csv': exp},
         [bad('식별자', '`유온` 하나에 normal 값 48 · 46')]),
        ('⑦', with_rows(g, 'relations.csv', lambda rows: [r if r[0] != 'MONITORED_BY' else [*r[:7], '{붙은곳}', *r[8:]] for r in rows]) | {'expected.csv': exp},
         [('shape', '시작_식별자 「{붙은곳}」의 꼴이 Component의 식별자')]),
        ('⑧', with_rows(g, 'properties.csv', lambda rows: [r if r[:2] != ['Sensor', 'unit'] else ['Sensor', 'unit', '단위명', *r[3:]] for r in rows]) | {'expected.csv': exp},
         [('shape', '원자료_칸 「단위명」이 Sensor의 원자료 표 sensors.csv에 없습니다')]),
        ('⑨', with_rows(g, 'relations.csv', lambda rows: [r if r[0] != 'USES_PART' else [*r[:3], 'Spare', *r[4:]] for r in rows]) | {'expected.csv': exp},
         [('shape', '종료 「Spare」이 classes.csv에 없는 클래스입니다')]),
        ('⑩', with_rows(g, 'relations.csv', lambda rows: [r for r in rows if r[0] != 'USES_PART']) | {'expected.csv': exp},
         [('ask', '3', '못 물음'), ('reason', '3', 'Part에서 Asset까지 가는 관계가 없어요')]),
        ('⑪', g | {'expected.csv': expected_rows(answers, edit=fabricate)}, [('ask', '2', '다름'), ('problem', '2', '답의 값 「50」이 근거 줄(sensors.csv:2, equipment.csv:2)에 없습니다')]),
        ('⑫', g | {'expected.csv': expected_rows(answers, edit=drop_one)}, [('ask', '1', '다름'), ('rows', '1', 'only_result')]),
        ('⑬', part_text | {'expected.csv': exp}, [('ask', '3', '못 물음'), ('reason', '3', '클래스 표에 Part 클래스가 없어요')]),
        ('⑭', flat | {'expected.csv': exp}, [('ask', '1', '같음'), ('ask', '2', '못 물음'), ('ask', '3', '못 물음'), ('reason', '2', '클래스 표에 Asset 클래스가 없어요')]),
        ('⑮', four(g, kind='글자') | {'expected.csv': exp4}, [('ask', '4', '못 물음'), ('reason', '4', '글자 속성에는 이르다 · 늦다를 쓸 수 없어요')]),
        ('⑯', four(g, cond='') | {'expected.csv': exp4}, [('ask', '4', '다름'), ('rows', '4', 'only_result')]),
        ('⑰', first | {'expected.csv': exp}, [('ask', '1', '같음'), ('ask', '2', '못 물음'), ('reason', '2', 'Sensor에 what 속성이 없어요 — 속성 표에 없는 속성입니다')]),
        ('덧-자료형', four(g, kind='수') | {'expected.csv': exp4}, [bad('자료형', 'installed 속성은 수로 정했는데')]),
        ('덧-시작 못 찾음', with_rows(g, 'relations.csv', lambda rows: [r if r[0] != 'MONITORED_BY' else [*r[:7], '{설비코드}:{센서명}', *r[8:]] for r in rows]) | {'expected.csv': exp},
         [bad('관계의 시작 · 종료', '시작 `HYD-01:유온 센서`를 Component에서 찾지 못했어요')]),
        ('덧-식별자 지어냄', id_look(g) | {'expected.csv': id_expected(answers, fake=True)}, [('ask', '1', '다름'), ('problem', '1', '답의 값 「없는 것」이 근거 줄')]),
        ('덧-근거 여러 줄', g | {'expected.csv': expected_rows(answers, edit=lambda rows: [r if not (r[0] == 1 and r[1] == 'HYD-01' and '· TS1' in r[3]) else [*r[:3], 'sensors.csv · TS1'] for r in rows])},
         [('ask', '1', '같음'), ('problem', '1', '맞는 줄이 4개입니다')]),      # 근거를 못 찾은 것은 기대 답 표에서 볼 곳이지 답이 다른 것이 아니다
        ('덧-근거 빈칸으로 이음', g | {'expected.csv': expected_rows(answers, edit=spaced)},
         [('ask', '1', '같음'), ('ask', '2', '같음'), ('ask', '3', '같음'), ('clean', '1', ''), ('clean', '2', ''), ('clean', '3', '')]),
        ('덧-넣지 않고 물음', None, [('stale', '', '표를 고친 뒤 아직 넣지 않았어요')]),
    ]


def check_case(folder, name, tables, wants, base=None):
    """한 사례를 돌려 볼 것마다 맞는지. → (맞음 여부, 기록)."""
    record = {'name': name, 'checks': []}
    if tables is None:      # 맞는 ㄱ으로 넣은 뒤 표만 고치고 넣지 않은 채 묻는다
        shutil.rmtree(folder)
        shutil.copytree(base, folder, ignore=shutil.ignore_patterns('__pycache__'))
        path = folder / 'app/features/properties.csv'
        path.write_text(path.read_text(encoding='utf-8').replace(',단위,글자,예,', ',단위,글자,아니오,'), encoding='utf-8', newline='')
        rc, out, s, data = run(folder, 'ask')
        ok = rc != 0 and wants[0][2] in out
        record['checks'].append({'want': wants[0], 'ok': ok})
        return ok, record
    write_tables(folder, tables)
    rc, out, s, _ = run(folder, 'build')
    record['build'] = {'rc': rc, 'passed': s.get('passed'), 'errors': s.get('errors'), 'shape': s.get('shape'), 'notices': s.get('notices')}
    asked = None
    if s.get('passed') and any(w[0] in ('ask', 'reason', 'rows', 'problem', 'clean') for w in wants):
        rc2, out2, asked, _ = run(folder, 'ask')
        record['ask'] = asked
        if 'questions' not in asked:      # 묻기 자체가 멈췄다 — 그 글을 남기고 이 사례는 실패로
            record['ask_stopped'] = out2[-800:]
            asked = None
    all_ok = True
    for want in wants:
        kind = want[0]
        if kind == 'build':
            ok = not s.get('passed') and any(c == want[1] and want[2] in text for c, text in s.get('errors') or [])
        elif kind == 'notice':
            ok = any(c == want[1] and want[2] in text for c, text in s.get('notices') or [])
        elif kind == 'shape':
            ok = not s.get('passed') and any(want[1] in x for x in s.get('shape') or [])
        elif asked is None:
            ok = False
        elif kind == 'ask':
            ok = asked['questions'][want[1]]['verdict'] == want[2]
        elif kind == 'reason':
            ok = want[2] in asked['questions'][want[1]]['reason']
        elif kind == 'rows':
            ok = any(v[want[2]] for v in asked['questions'][want[1]]['values'])
        elif kind == 'problem':
            ok = any(want[2] in x for x in asked['questions'][want[1]]['problems'])
        elif kind == 'clean':      # 기대 답 표에서 볼 곳이 하나도 없다(근거를 모두 찾음)
            ok = not asked['questions'][want[1]]['problems']
        else:
            raise ValueError(kind)
        record['checks'].append({'want': list(want), 'ok': ok})
        all_ok &= ok
    return all_ok, record


def broken(starter, work, answers, base):
    folder = copy(starter, work, 'broken')
    results = []
    for name, tables, wants in broken_cases(answers):
        fresh = copy(starter, work, 'broken')
        ok, record = check_case(fresh, name, tables, wants, base)
        record['ok'] = ok
        results.append(record)
    shutil.rmtree(folder, ignore_errors=True)
    return results


# ───────────── 검사기 손상(K-14 ②) ─────────────
def damaged(base, work):
    out = {}
    for name, edit, word in (('ID 중복', lambda g: g['nodes'].append(json.loads(json.dumps(g['nodes'][0]))), 'ID 중복'),
                             ('끝점 없음', lambda g: g['rels'][0].update(b='HYD-99:없는 것'), '끝점 없음'),
                             ('방향 뒤집음', lambda g: g['rels'][0].update(a=g['rels'][0]['b'], b=g['rels'][0]['a']), '관계 방향')):
        folder = work / f'damaged-{len(out)}'
        if folder.exists():
            shutil.rmtree(folder)
        shutil.copytree(base, folder, ignore=shutil.ignore_patterns('__pycache__'))
        path = folder / 'output/graph.json'
        graph = json.loads(path.read_text(encoding='utf-8'))
        edit(graph)
        path.write_text(json.dumps(graph, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
        rc, text, _, _ = run(folder, 'ask')
        out[name] = {'rc': rc, 'caught': rc != 0 and word in text, 'said': next((x for x in text.splitlines() if word in x), '')[:300]}
    return out


# ───────────── 다른 자료로도 도는가 · 박아 넣은 이름 ─────────────
def other_domain(starter, work):
    folder = copy(starter, work, 'other-domain')
    for p in (folder / 'data').iterdir():
        shutil.rmtree(p) if p.is_dir() else p.unlink()      # 실전반 폴더의 data/new_unit/도
    (folder / 'data/books.csv').write_text('책번호,제목,저자번호,펴낸해\nB1,바다,A1,2001\nB2,산,A1,2005\nB3,강,A2,1999\n', encoding='utf-8', newline='')
    (folder / 'data/authors.csv').write_text('저자번호,이름,나라\nA1,김바다,한국\nA2,이강,일본\n', encoding='utf-8', newline='')
    write_tables(folder, {'classes.csv': [['Book', '책 한 권', 'books.csv', '{책번호}', '책번호'], ['Author', '지은이', 'authors.csv', '{저자번호}', '저자번호']],
                          'properties.csv': [['Book', 'title', '제목', '글자', '예', '답'], ['Book', 'year', '펴낸해', '수', '예', '견줌'], ['Author', 'name', '이름', '글자', '예', '물을 값']],
                          'relations.csv': [['WRITTEN_BY', '이 썼다', 'Book', 'Author', 'N:1', '시작마다', 'books.csv', '{책번호}', '{저자번호}', '책마다 지은이 하나']],
                          'questions.csv': [[1, '지은이의 책', '김바다 | 이강', 'Author.name', 'Book.year 크다 1990', 'Book.title', '거꾸로 따라감']],
                          'expected.csv': [[1, '김바다', '바다', 'books.csv · B1'], [1, '김바다', '산', 'books.csv · B2'], [1, '이강', '강', 'books.csv · B3']]})
    rc1, out1, s1, _ = run(folder, 'build')
    rc2, out2, s2, _ = run(folder, 'ask')
    words = ['HYD', '설비', '센서', '구성', '부품', '보전', 'equipment', 'components', 'sensors', 'spare', 'Asset', 'Component', 'Sensor', 'Part', 'Quantity', '재는것', '붙은곳', '품번']
    planted = {f: [w for w in words if w in (folder / f).read_text(encoding='utf-8')] for f in ('run.py', 'app/utils/design.py', 'app/utils/actions.py')}
    return {'build': {'rc': rc1, 'passed': s1.get('passed')}, 'ask': {'rc': rc2, 'verdict': s2.get('questions', {}).get('1', {}).get('verdict')},
            'planted_names': planted, 'ok': rc1 == 0 and rc2 == 0 and not any(planted.values())}


# ───────────── 학생 폴더 경계 · 모델 꼴 ─────────────
def boundaries(starter):
    text = {p.relative_to(starter).as_posix(): p.read_text(encoding='utf-8', errors='replace') for p in starter.rglob('*') if p.is_file()}
    grep = lambda pattern: sorted({f'{name}:{n}' for name, body in text.items() for n, line in enumerate(body.splitlines(), 1) if re.search(pattern, line)})
    agents = (starter / 'AGENTS.md').read_bytes()
    return {'K-4 답 · 강사 자리': grep(r'reference|제작용|강사|정답|해결 로직'), '범위 밖 낱말(상속 · 영역 · Cypher …)': grep(r'(?i)상속|하위 클래스|영역|cypher|\bmatch\b(?!\()|neo4j'),
            'K-13 회 이름': grep(r'[0-9]+회([^차]|$)|[0-9]+일차|첫날'), 'AGENTS.md 바이트': len(agents),
            '빈 틀 머리 # 줄 수': {n: sum(x.startswith('#') for x in (starter / 'app/features' / n).read_text(encoding='utf-8').splitlines()) for n in FEATURE_NAMES}}


def model_shape(base):
    """06-2 output 꼴 = 07이 받는 꼴(지금 graph-lab data/model과 같은 열쇠 — links는 옛 07 코드의 우리말 짝 찾기라 넣지 않는다)."""
    mine = json.loads((base / 'output/schema.json').read_text(encoding='utf-8'))
    graph = json.loads((base / 'output/graph.json').read_text(encoding='utf-8'))
    old_root = HERE.parents[1] / '산출물/통합반/실습/02회차/랩/graph-lab/data/model'
    old = json.loads((old_root / 'schema.json').read_text(encoding='utf-8'))
    old_graph = json.loads((old_root / 'graph.json').read_text(encoding='utf-8'))
    keys = lambda d: sorted(d)
    return {'schema 열쇠': keys(mine), '지금 07 schema 열쇠': keys(old),
            '클래스 열쇠 같음': all(keys(v) == keys(next(iter(old['classes'].values()))) for v in mine['classes'].values()),
            '관계 열쇠': sorted({k for v in mine['relations'].values() for k in v}), '지금 07 관계 열쇠': sorted({k for v in old['relations'].values() for k in v}),
            'graph 열쇠 같음': keys(graph) == keys(old_graph) and keys(graph['nodes'][0]) == keys(old_graph['nodes'][0]) and keys(graph['rels'][0]) == keys(old_graph['rels'][0])}


# ───────────── 자가시험 ─────────────
DISABLE = {'근거 확인을 늘 통과로': ("def evidence(item, tables):\n", "def evidence(item, tables):\n    return []\n"),
           '근거의 빈칸으로 이은 값을 읽지 않게': ("    words = norm(text).split(' ')\n", "    return norm(text) in cells\n    words = norm(text).split(' ')\n"),
           '카디널리티 검사를 늘 통과로': ("            if side_one != '1':\n", "            if True:\n"),
           '모델 구조 검사를 늘 통과로': ("def model_errors(schema, graph):\n", "def model_errors(schema, graph):\n    return []\n")}


def selftest(starter, work, answers):
    """검증 하나를 늘 통과로 바꾼 사본으로 같은 시험을 돌려, 적어도 하나가 실패해야 한다(못 잡으면 없는 검사). 글자표 결함 사본은 학생 조건에서 걸려야 한다."""
    out = {}
    for name, (old, new) in DISABLE.items():
        broken_lab = copy(starter, work, 'selftest-lab')
        path = broken_lab / 'app/utils/design.py'
        body = path.read_text(encoding='utf-8')
        assert body.count(old) == 1, name
        path.write_text(body.replace(old, new), encoding='utf-8', newline='')
        base, _ = correct(broken_lab, work / 'selftest', answers, 'ㄱ')
        failed = [r['name'] for r in broken(broken_lab, work / 'selftest', answers, base) if not r['ok']]
        damage = damaged(base, work / 'selftest')
        failed += [f'손상 {k}' for k, v in damage.items() if not v['caught']]
        out[name] = {'failed': failed, 'caught': bool(failed)}
    utf = copy(starter, work, 'selftest-utf8')
    import lab_frame as F
    body = (utf / 'run.py').read_text(encoding='utf-8')
    assert body.count(F.UTF8_OUT) == 1
    (utf / 'run.py').write_text(body.replace(F.UTF8_OUT, ''), encoding='utf-8', newline='')
    try:
        run(utf, 'build')
        caught = False
    except AssertionError as e:
        caught, said = True, str(e)[:200]
    out['글자표 결함(UTF8_OUT 지움)'] = {'caught': caught}
    return out


# ───────────── 실전반 끝 단계 ─────────────
def practical_cases(starter, work):
    """맞는 세 벌마다 넓힌 판(질문 넷 같음)에서 실전반 끝 단계를 가이드 차례대로 돈다. 그리고 add가 멈출 자리 셋(열 이름 다름 · 일부만 붙음 · 표 없음)에서 data/를 바꾸지 않는지."""
    four, five = truth(), truth(new_unit=True)
    code = DD.NEW_UNIT['설비코드']
    out = {}
    for label, (key, make) in SCHEMAS.items():
        folder, _ = correct(starter, work, four, label)
        rec = {}
        rc, text, s, _ = run(folder, 'add')
        rec['add'] = {'rc': rc, 'attached': {k: len(v) for k, v in s.get('attached', {}).items()}}
        rc2, _, s2, _ = run(folder, 'add')
        rec['add 다시'] = {'rc': rc2, 'attached': {k: len(v) for k, v in s2.get('attached', {}).items()}}
        rc_b, text_b, s_b, _ = run(folder, 'build')
        table_of = {c: v['table'] for c, v in s_b.get('classes', {}).items()}
        rec['build'] = {'rc': rc_b, 'passed': s_b.get('passed'), 'instances': {c: v['instances'] for c, v in s_b.get('classes', {}).items()},
                        '지난 넓히기 카드': '넓히기 전 → 뒤' in text_b}
        grown = all(s_b['classes'][c]['instances'] == len(DD.equipment_rows()) + 1 for c, t in table_of.items() if t == 'equipment.csv' and s_b['classes'][c]['rows'] == s_b['classes'][c]['instances'])
        rc_o, _, s_o, _ = run(folder, 'ask')
        old = {n: q['verdict'] for n, q in s_o.get('questions', {}).items()}
        only = [x[0] for n in ('2', '3') for v in s_o['questions'][n]['values'] for x in v['only_result']] if s_o.get('questions') else []
        missing = [x for n in ('2', '3') for v in s_o['questions'][n]['values'] for x in v['only_expected']] if s_o.get('questions') else []
        rec['기대 답을 고치기 전'] = {'verdicts': old, '결과에만 있는 줄': only}
        write_tables(folder, {'expected.csv': expected_rows(five, (1, 2, 3, 4))})
        rc_n, _, s_n, _ = run(folder, 'ask')
        coupling = next(v['got'] for v in s_n['questions']['3']['values'] if v['value'] == '커플링 탄성체')
        rec['새 설비 몫을 더한 기대 답'] = {'rc': rc_n, 'verdicts': {n: q['verdict'] for n, q in s_n['questions'].items()}, '커플링 탄성체를 쓰는 줄': coupling}
        write_tables(folder, {'questions.csv': make('날짜')['questions.csv'] + [Q4[key], Q5[key]], 'expected.csv': expected_rows(five, (1, 2, 3, 4, 5))})
        rc5, _, s5, _ = run(folder, 'ask', '5')
        rec['ask 5'] = {'rc': rc5, 'verdict': s5['questions']['5']['verdict'], 'reason': s5['questions']['5'].get('reason', '')}
        widened = None
        if key in WIDEN5:
            write_tables(folder, {'properties.csv': make('날짜')['properties.csv'] + [WIDEN5[key]]})
            rc_w, text_w, s_w, _ = run(folder, 'build')
            cls = WIDEN5[key][0]
            widened = f'{cls} {len(DD.component_rows()) + DD.NEW_SIZE["components.csv"]}개 가운데 {len(DD.component_rows()) + DD.NEW_SIZE["components.csv"]}개에 system 값이 채워졌습니다' in text_w
            rc5, _, s5, _ = run(folder, 'ask', '5')
            rec['넓힌 뒤 ask 5'] = {'build': rc_w, '넓히기 전 → 뒤': widened, 'verdict': s5['questions']['5']['verdict']}
        rc_all, _, s_all, _ = run(folder, 'ask')
        rec['ask 다섯'] = {n: q['verdict'] for n, q in s_all['questions'].items()}
        rec['ok'] = (rc == 0 and rec['add']['attached'] == DD.NEW_SIZE and rc2 == 0 and not any(rec['add 다시']['attached'].values())
                     and rc_b == 0 and s_b.get('passed') and grown and not rec['build']['지난 넓히기 카드']
                     and old == {'1': '같음', '2': '다름', '3': '다름', '4': '같음'} and only and all(x.startswith(code + ' | ') for x in only) and not missing
                     and rc_n == 0 and set(rec['새 설비 몫을 더한 기대 답']['verdicts'].values()) == {'같음'} and coupling == 5
                     and (rec['ask 5']['verdict'] == '같음' if key not in WIDEN5 else
                          rec['ask 5']['verdict'] == '못 물음' and 'system 속성이 없어요' in rec['ask 5']['reason'] and widened and rec['넓힌 뒤 ask 5']['verdict'] == '같음')
                     and rc_all == 0 and rec['ask 다섯'] == {str(n): '같음' for n in (1, 2, 3, 4, 5)})
        out[label] = rec
    stops = {}
    first_row = lambda name: DD.csv_text(DD.COMPONENT_COLS, DD.new_unit_rows()[name]).splitlines()[1] if name == 'components.csv' else None
    for name, edit, word in (('열 이름 다름', lambda d: (d / 'new_unit/sensors.csv').write_bytes((d / 'new_unit/sensors.csv').read_bytes().replace('태그'.encode(), 'tag'.encode(), 1)), '열 이름이'),
                             ('일부만 붙음', lambda d: (d / 'components.csv').write_bytes((d / 'components.csv').read_bytes() + (first_row('components.csv') + '\n').encode()), '이미 붙어 있습니다'),
                             ('표 없음', lambda d: [p.unlink() for p in (d / 'new_unit').glob('*.csv')], '나중에 받은 표(.csv)가 없습니다')):
        folder = copy(starter, work, 'practical-stop')
        edit(folder / 'data')
        before = {p.name: p.read_bytes() for p in (folder / 'data').glob('*.csv')}
        rc, text, _, _ = run(folder, 'add')
        after = {p.name: p.read_bytes() for p in (folder / 'data').glob('*.csv')}
        stops[name] = {'rc': rc, 'said': next((x for x in text.splitlines() if word in x), '')[:300], 'ok': rc != 0 and word in text and before == after}
    out['add 멈춤'] = stops
    return out


def pair_diff(a, b):
    import filecmp
    cmp = filecmp.dircmp(a, b, ignore=['__pycache__', 'output'])
    out = {'다른 파일': [], '한쪽에만': []}

    def walk(c, prefix=''):
        out['다른 파일'] += [prefix + x for x in c.diff_files]
        out['한쪽에만'] += [prefix + x for x in c.left_only + c.right_only]
        for name, sub in c.subdirs.items():
            walk(sub, prefix + name + '/')
    walk(cmp)
    out['K-10(얹은 단계의 파일만 다름)'] = set(out['다른 파일'] + out['한쪽에만']) <= {'AGENTS.md', 'run.py', 'app/utils/actions.py', 'data/' + DD.NEW_FOLDER}
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('starter', type=Path, help='새로 만든 ontology-lab 폴더(--dest 사본)')
    parser.add_argument('--out', type=Path, required=True, help='판정 기록 폴더(작업 폴더 안)')
    parser.add_argument('--pair', type=Path, help='다른 과정의 ontology-lab 폴더 — 두 폴더의 차이를 센다(코딩랩 K-10)')
    args = parser.parse_args()
    starter, out = args.starter.resolve(), args.out.resolve()
    work = out / 'work'
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    answers = truth()
    report = {'기대 답 줄 수': {n: {v: len(rows) for v, rows in by.items()} for n, by in answers.items()}}
    report['자가시험'] = selftest(starter, work, answers)
    report['꼬임 0 시험'] = DD.selftest()
    report['맞는 세 벌'] = {}
    base = None
    for label in SCHEMAS:
        folder, record = correct(starter, work, answers, label)
        report['맞는 세 벌'][label] = record
        if label == 'ㄱ':
            base = work / 'base-g'
            shutil.copytree(folder, base, ignore=shutil.ignore_patterns('__pycache__'))
    report['첫 바퀴(가이드 차례)'] = first_lap(starter, work, answers)
    report['식별자를 볼_것으로'] = id_answer(starter, work, answers)
    report['깨뜨린 것'] = broken(starter, work, answers, base)
    report['검사기 손상'] = damaged(base, work)
    report['다른 자료'] = other_domain(starter, work)
    report['학생 폴더 경계'] = boundaries(starter)
    report['모델 꼴'] = model_shape(base)
    practical = (starter / 'data' / DD.NEW_FOLDER).is_dir()
    if practical:
        report['실전반 끝 단계'] = practical_cases(starter, work)
    if args.pair:
        report['두 과정 차이'] = pair_diff(starter, args.pair.resolve())
    passed = {'자가시험': all(v['caught'] for v in report['자가시험'].values()),
              '첫 바퀴(가이드 차례)': report['첫 바퀴(가이드 차례)']['ok'],
              '식별자를 볼_것으로': report['식별자를 볼_것으로']['ok'],
              '깨뜨린 것': all(r['ok'] for r in report['깨뜨린 것']),
              '검사기 손상': all(v['caught'] for v in report['검사기 손상'].values()),
              '다른 자료': report['다른 자료']['ok'],
              '학생 폴더 경계': not any(report['학생 폴더 경계'][k] for k in ('K-4 답 · 강사 자리', '범위 밖 낱말(상속 · 영역 · Cypher …)', 'K-13 회 이름')),
              '모델 꼴': report['모델 꼴']['클래스 열쇠 같음'] and report['모델 꼴']['graph 열쇠 같음']}
    if practical:
        passed['실전반 끝 단계'] = all(v['ok'] for k, v in report['실전반 끝 단계'].items() if k != 'add 멈춤') and all(v['ok'] for v in report['실전반 끝 단계']['add 멈춤'].values())
    if args.pair:
        passed['두 과정 차이'] = report['두 과정 차이']['K-10(얹은 단계의 파일만 다름)']
    report['통과'] = passed
    (out / 'session2_design_trials.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    shutil.rmtree(work, ignore_errors=True)
    print(json.dumps({'통과': passed, '깨뜨린 것': {r['name']: r['ok'] for r in report['깨뜨린 것']}, '자가시험': report['자가시험'],
                      '검사기 손상': {k: v['caught'] for k, v in report['검사기 손상'].items()}}, ensure_ascii=False, indent=1))
    return 0 if all(passed.values()) else 1


if __name__ == '__main__':
    sys.exit(main())
