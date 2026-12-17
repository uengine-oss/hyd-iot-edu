"""통합반 · 실전반 4회차 VS Code 랩 셋(ingest-extract · ingest-load · ingest-update)의 자료 — 한 곳에서 쓴다.

- 매뉴얼: main의 포털 수업 문서(it/portal/www/samples/)를 그대로 옮기고, 이 공장의 문서로 읽히게 교육용 꼬리표 · 추출 안내 문장만 고친다(공통 C-3).
  HM-8 2판은 3회차 랩 판(data_session3.manual_text) 그대로라 3회차 SOP 표의 근거 문장이 글자 그대로 들어 있다.
  고칠 문장은 원문에 꼭 한 번 있어야 하고, 없으면 멈춘다(원문이 바뀌면 여기를 다시 본다).
- HM-8 1판(지난 판): 2판과 다른 곳은 SOP-COOL-14 핀 세척 한 곳 — 1판은 고압수 세척을 허용했고 2판이 금지로 고쳤다(실제 개정에서 흔한 고침).
- HM-8 3판(ingest-update): 8.6 첫 문장에 냉각 효율 조건만 더한다. 55 ℃와 15분은 그대로다(5회차 · 3회차 판단 기능이 그 값을 쓴다 — 작업 폴더 흐름 초안 8절).
- 문서 목록: 회사 문서 관리 대장 꼴(문서 번호 · 제목 · 판 · 시행일 · 상태 · 적용 모델 · 파일). 상태는 사용 중 · 지난 판 · 폐기.
  적용 모델을 긴 파일 이름보다 앞에 둔다 — 맨 끝에 두었더니 편집기에서 줄이 오른쪽으로 잘려, 어느 설비에 이을지 정하는 근거가 화면에 안 보였다.
  적용 모델은 그 문서를 쓰는 설비 모델(2회차 그래프의 설비 모델 id) — 정기 점검표 첫머리 「같은 모델의 유압 파워팩 세 대(1~3호기)」처럼 문서마다 쓰는 설비가 정해져 있어,
  개체 연결이 같은 이름의 구성 요소를 그 모델의 설비에만 잇게 한다(4호기 HPP-45B는 수냉 열교환기 설비라 쿨러 매뉴얼 · 정기 점검표 밖).
- 보전팀 메모: 보전팀이 그래프로 답하게 해 달라고 보낸 질문(이론의 역량 질문). 쿨러 고장 조치 · 정기 점검 · 그때 쓰는 부품.
- 3회차 SOP 표: 3회차 05 강사 마지막 표(session3_answers.SOPS)를 항목 뜻 한 줄과 함께.
- 2회차 그래프: 2회차 원자료 표 넷을 2회차 강사 매핑(reference/session2_feature_answers.MAPPING)대로 지은 MERGE 쿼리.
- 추가 단계 자료(extra_files — 실전반이 랩 끝에 더 하는 단계의 자료, 실전반 실습 ZIP의 랩 맨 위 extra/에만 든다): HPP-45B 수냉 열교환기 매뉴얼
  (4호기 · 8호기의 모델 — 값은 2회차 4호기 자료의 수냉 열교환기 P-CLR-PLT · TS1 · TS2 · FS2와 맞춘다), 그 줄이 든 문서 관리 대장, 2회차 실전반 덧붙임에서 들어온
  8호기의 그래프 쿼리, 정기 점검표가 폐기로 바뀐 대장. extra/ 안의 자리는 data/ 안의 같은 자리다 — 추가 단계에서 학생이 Codex에게 지금 쓰는 자리에 넣게 한다.
"""
from pathlib import Path
import csv
import io

import data_session2_design as DD
import data_session3 as D3
import session3_answers as A3
from lab_package import system_root

SAMPLES = 'it/portal/www/samples/'

# ---------------------------------------------------------------- 매뉴얼
def sample(name):
    return (system_root() / SAMPLES / name).read_text(encoding='utf-8-sig')


def edited(text, edits, where):
    for old, new in edits:
        if text.count(old) != 1:
            raise SystemExit(f'{where}: 고칠 문장이 원문에 {text.count(old)}번 있습니다(1번이어야 함) — 「{old[:40]}…」. 원문이 바뀌었으면 data_session4.py를 다시 맞춥니다.')
        text = text.replace(old, new)
    return text


HM8_R1_EDITS = [
    ('2. 압축공기로 핀 바깥쪽에서 안쪽으로 세척한다. 고압수는 쓰지 않는다.',
     '2. 압축공기나 고압수로 핀 바깥쪽에서 안쪽으로 세척한다.'),
]
RECOVER_OLD = '조치 뒤 15분 동안 TS1이 55 ℃ 미만이고 경보가 해제된 상태가 유지되면 완화에 성공한 것이다.'
RECOVER_NEW = '조치 뒤 15분 동안 TS1이 55 ℃ 미만이고 경보가 해제된 상태가 유지되며, 같은 15분 동안 냉각 효율 CE가 조치 전보다 떨어지지 않으면 완화에 성공한 것이다.'
PM02_EDITS = [
    ('# 유압 파워팩 정기 점검표와 시행 기준 (PM-02, 교육용 예시)', '# 유압 파워팩 정기 점검표와 시행 기준 (PM-02)'),
    ('이 문서는 파워팩 제조사(OEM)의 정기 점검표 형식을 본뜬 교육용 예시다. 특정 제조사의 수치가 아니다. 주기 2,000 h, 허용 오차 ±10 %, 정비 인원, 감점액은 교육용 가상 기업의 회사 설정값이다. 금액 단위는 만 원이다.',
     '이 문서는 파워팩 제조사(OEM)의 정기 점검표를 바탕으로 정한 회사 시행 기준이다. 주기 2,000 h, 허용 오차 ±10 %, 정비 인원, 감점액은 회사 설정값이다.'),
]
PR07_EDITS = [
    ('# 예비품 관리 · 구매 기준서 (PR-07, 교육용 예시)', '# 예비품 관리 · 구매 기준서 (PR-07)'),
    ('이 기준서는 교육용 가상 기업의 구매 규정 예시다. 특정 회사의 규정이나 법령 조문이 아니다. 금액 단위는 만 원이다.', '금액 단위는 만 원이다.'),
    ('250만 원으로 본다(교육용 설정).', '250만 원으로 본다.'),
]
HI01_EDITS = [
    ('판본: 1.0 / 수업용 가상 HYD 유압 파워팩 / 2026-10-27\n\n', ''),
    ('이 문서의 절차는 조회와 상태 확인용 참고 절차이며 자동 실행 후보나 새 고장 유형이 아니다.', '이 문서의 절차는 조회와 상태 확인용 참고 절차다.'),
    (' 인계자 검토와 인수자 확인 절차 자체를 SOP나 고장 유형으로 추출하지 않는다.', ''),
]


def hm8(revision):
    """HM-8 쿨러 팬 정비 매뉴얼의 판 — 1 · 2 · 3."""
    text = D3.manual_text()
    if revision == 1:
        return edited(text, HM8_R1_EDITS, 'HM-8 1판')
    if revision == 3:
        return edited(text, [(RECOVER_OLD, RECOVER_NEW)], 'HM-8 3판')
    return text


HX45 = '''# HPP-45B 수냉 열교환기 정비 매뉴얼 (HX-45)

## HX-45.1 적용 범위
이 매뉴얼은 HPP-45B 모델의 유압 파워팩에 쓴다. HPP-45B는 공랭 쿨러 대신 공장 냉각수로 작동유를 식히는 수냉 플레이트 열교환기를 쓴다. 같은 모델이면 설비마다 따로 정하지 않고 이 매뉴얼을 그대로 따른다.

## HX-45.2 냉각 성능 판정 기준
판정은 부하 90 % 운전 중의 값으로 한다.

| 항목 | 정상 | 경보 (냉각 성능 저하) | 인터록 |
|---|---|---|---|
| 유온 TS1 | 50 ℃ 미만 | 55 ℃ 초과이면서 상승 중 | 65 ℃ 이상 (설비 정지) |
| 열교환기 출구 유온 TS2 | 48 ℃ 미만 | 52 ℃ 초과 | — |
| 냉각수 유량 FS2 | 16 L/min 이상 | 12 L/min 미만 | — |

유온이 55 ℃를 넘고 열교환기 출구 유온이 52 ℃를 넘은 채 유온이 계속 오르면 열교환기 냉각 성능 상실로 본다.

## HX-45.3 열교환기 냉각 성능 상실 — 원인과 확인 증거
열교환기 냉각 성능 상실은 수냉 열교환기에서 생기는 고장이며 유온 상승과 출구 유온 상승으로 나타난다. 원인은 아래 두 가지를 순서대로 확인한다.

- 냉각수 유량 부족(냉각수 밸브가 덜 열림 · 냉각수 스트레이너 막힘)은 사전 확률 0.5로 본다. 최근 2분 냉각수 유량 FS2 평균이 12 L/min 미만이면 유량 부족으로 판정한다.
- 플레이트 스케일(냉각수 쪽 플레이트에 물때가 쌓임)은 사전 확률 0.5로 본다. 냉각수 유량 FS2가 정상인데 출구 유온 TS2가 52 ℃를 넘으면 스케일로 판정한다. 관련 부품은 수냉 열교환기 플레이트 팩이다.

## HX-45.4 즉시 완화 조치
원격 조치는 PLC 운전 모드가 REMOTE_AUTO일 때만 한다. 펌프 부하는 60 % 아래로 내리지 않는다(최소 부하 인터록).

### SOP-HX-11 냉각수 밸브 전개
1. PLC 운전 모드가 REMOTE_AUTO인지 확인한다.
2. 냉각수 공급 밸브를 100 %로 연다.
3. 15분 재관측으로 HX-45.5 회복 판정을 한다.

승인: 운전원. 생산은 그대로 유지된다.

### SOP-HX-12 냉각수 밸브 전개와 부하 80 %
1. PLC 운전 모드가 REMOTE_AUTO인지 확인한다.
2. 냉각수 공급 밸브를 100 %로 연다.
3. 펌프 부하를 80 %로 낮춘다.
4. 15분 재관측으로 HX-45.5 회복 판정을 한다.

승인: 운전원. 생산 속도가 줄어든다.

## HX-45.5 회복 판정
조치 뒤 15분 동안 TS1이 55 ℃ 미만이고 출구 유온 TS2가 52 ℃ 이하로 유지되면 완화에 성공한 것이다. 회복하지 않으면 결과 보고에 미달로 적고 HX-45.6 근본 조치로 넘어간다.

## HX-45.6 근본 조치
완화에 성공해도 원인은 남아 있다. 원인에 맞는 근본 조치를 CMMS 작업지시로 발행한다. 승인은 설비보전팀장이 한다.

### SOP-HX-21 냉각수 스트레이너 청소
1. 설비를 정지하고 현장 패널에서 LOCAL로 전환한 뒤 잠금(LOTO)을 건다.
2. 냉각수 공급 밸브와 회수 밸브를 닫는다.
3. 스트레이너 뚜껑을 열고 망을 꺼내 청소한다.
4. 밸브를 다시 열고 냉각수 유량 FS2가 16 L/min 이상인지 확인한다.

### SOP-HX-22 플레이트 팩 세척
1. 설비를 정지하고 현장 패널에서 LOCAL로 전환한 뒤 잠금(LOTO)을 건다.
2. 냉각수 공급 밸브와 회수 밸브를 닫고, 열교환기 안의 냉각수와 작동유를 빼낸다.
3. 플레이트 팩을 풀어 냉각수 쪽 스케일을 약산성 세정제로 닦는다. 와이어 브러시는 쓰지 않는다.
4. 스케일이 닦이지 않거나 플레이트가 휘었으면 수냉 열교환기 플레이트 팩을 새것으로 바꾼다.
5. 재가동 뒤 부하 90 %에서 출구 유온 TS2가 48 ℃ 미만인지 확인한다.

## HX-45.7 금지와 제한
- 원격 조치(SOP-HX-11~12)는 REMOTE_AUTO가 아닐 때 쓰지 않는다.
- 운전 중에 냉각수 회수 밸브를 닫지 않는다. 열교환기 안 압력이 올라 플레이트 개스킷이 상한다.
'''

MANUALS = {      # 파일 이름: (문서 번호, 판, 글을 내는 함수)
    'hm8_cooler_fan_manual_r1.md': ('HM-8', 1, lambda: hm8(1)),
    'hm8_cooler_fan_manual_r2.md': ('HM-8', 2, lambda: hm8(2)),
    'pm02_powerpack_pm_checklist.md': ('PM-02', 1, lambda: edited(sample('PM-02_powerpack-pm-checklist.md'), PM02_EDITS, 'PM-02')),
    'pr07_spare_parts_standard.md': ('PR-07', 1, lambda: edited(sample('PR-07_spare-parts-standard.md'), PR07_EDITS, 'PR-07')),
    'hi01_shift_inspection_supplement.md': ('HI-01', 1, lambda: edited(sample('HI-01_shift-inspection-supplement.md'), HI01_EDITS, 'HI-01')),
}
R3_FILE = 'hm8_cooler_fan_manual_r3.md'
HX_FILE = 'hx45_heat_exchanger_manual.md'

# ---------------------------------------------------------------- 문서 목록
LIST_COLUMNS = ['문서_번호', '제목', '판', '시행일', '상태', '적용_모델', '파일']
TITLES = {'HM-8': '유압 파워유닛 쿨러 팬 정비 매뉴얼', 'PM-02': '유압 파워팩 정기 점검표와 시행 기준',
          'PR-07': '예비품 관리 · 구매 기준서', 'HI-01': '설비 점검·이상 확인 보충 매뉴얼', 'HX-45': 'HPP-45B 수냉 열교환기 정비 매뉴얼'}


def document_list(stage='extract', extra=False):
    """문서 관리 대장 — stage: extract · load(같음) · update(HM-8 3판이 들어와 2판이 지난 판으로).
    extra = 추가 단계에서 새로 온 대장(랩 맨 위 extra/document_list.csv — data/의 대장은 공통 단계 판 그대로다): extract · load는 HX-45 한 줄이 더해지고,
    update는 PM-02가 폐기로 바뀐다."""
    rows = [['HM-8', TITLES['HM-8'], '1', '2025-03-03', '지난 판', 'HPP-45A', 'manuals/hm8_cooler_fan_manual_r1.md'],
            ['HM-8', TITLES['HM-8'], '2', '2026-03-02', '사용 중', 'HPP-45A', 'manuals/hm8_cooler_fan_manual_r2.md'],
            ['PM-02', TITLES['PM-02'], '1', '2025-09-01', '사용 중', 'HPP-45A', 'manuals/pm02_powerpack_pm_checklist.md'],
            ['PR-07', TITLES['PR-07'], '1', '2026-01-05', '사용 중', 'HPP-45A', 'manuals/pr07_spare_parts_standard.md'],
            ['HI-01', TITLES['HI-01'], '1', '2026-10-27', '사용 중', 'HPP-45A', 'manuals/hi01_shift_inspection_supplement.md']]
    if extra and stage in ('extract', 'load'):
        rows.append(['HX-45', TITLES['HX-45'], '1', '2026-11-16', '사용 중', 'HPP-45B', 'manuals/' + HX_FILE])
    if stage == 'update':
        rows[1][4] = '지난 판'
        rows.insert(2, ['HM-8', TITLES['HM-8'], '3', '2026-12-01', '사용 중', 'HPP-45A', 'manuals/' + R3_FILE])
        if extra:
            for row in rows:
                if row[0] == 'PM-02':
                    row[4] = '폐기'
    return csv_text(LIST_COLUMNS, rows)


# ---------------------------------------------------------------- 보전팀 메모 (역량 질문)
QUESTIONS = [
    '쿨러 냉각 성능이 떨어져 경보가 뜨면 바로 할 수 있는 조치는?',
    '팬 최대 운전을 한 뒤 무엇을 보면 완화됐다고 하나?',
    '쿨러 핀 세척 전에 무엇을 해야 하고, 세척할 때 하면 안 되는 것은?',
    '2,000시간 정기 점검에는 어떤 부품이 드나?',
    '주 펌프를 분해 점검하기 전에 무엇을 확인해야 하나?',
    '정기 점검을 마친 뒤 무엇을 보면 끝났다고 하나?',
]
MEMO = '''# 보전팀 요청 — 매뉴얼을 지식 그래프에 넣어 주세요

보전팀에서 데이터 담당께 드립니다.

지난번에 설비 · 부품을 넣어 둔 지식 그래프 덕분에 「이 부품이 어느 설비에 들어가나」는 바로 찾게 됐습니다. 그런데 현장에서 가장 자주 받는 질문은
「이럴 때 무엇을 하나」입니다. 쿨러가 말썽일 때의 조치, 정기 점검, 그리고 그때 쓰는 부품에 대한 질문이 대부분이라,
아래 질문에 그래프가 매뉴얼 근거와 함께 답하게 해 주세요. 지금은 매번 매뉴얼을 뒤져 답하고 있습니다.

{questions}

매뉴얼은 문서 목록(document_list.csv)에 있는 것을 그대로 보냅니다.
'''


def memo():
    return MEMO.format(questions='\n'.join(f'{i}. {q}' for i, q in enumerate(QUESTIONS, 1)))


# ---------------------------------------------------------------- 3회차 SOP 표
SOP_HEAD = ('# 3회차에 AI가 옮기고 사람이 근거 문장과 견주어 확인을 마친 쿨러 SOP 표 — SOP 항목 하나에 한 줄. '
            'SOP: 매뉴얼의 SOP 번호 · 항목: 이름(SOP 제목) · 적용_대상(이 조치가 다루는 고장 유형) · 구성_요소(그 고장이 생기는 설비 부분) · '
            '조치_종류(원격 조치 · 정비 요청) · 완화_근본(완화: 증상을 우선 낮춤 · 근본: 원인을 없앰) · 없애는_원인(근본 조치가 없애는 원인) · '
            '담당_역할(승인하는 사람) · 작업_전제_조건(조치 전에 갖춰져 있어야 할 상태) · 안전_조건(작업 전에 지킬 안전 조치) · '
            '준비사항(챙길 도구 · 부품) · 수행_단계(순서대로 하는 일) · 금지_사항(하면 안 되는 일) · 완료_확인_기준(끝났는지 보는 기준) · '
            '순서: 수행 단계일 때만 몇째 단계 · 내용: 그 항목의 값(매뉴얼에 없으면 「매뉴얼에 없음 — 까닭」) · 근거_문장: 그 내용이 나온 매뉴얼 문장(글자 그대로, 없으면 비움)')


def session3_table():
    return SOP_HEAD + '\n' + A3.tables()['sop_table.csv']


# ---------------------------------------------------------------- 2회차 그래프
def q(value):
    return "'" + str(value).replace('\\', '\\\\').replace("'", "\\'") + "'"


def graph_rows(new_unit=False):
    """2회차 원자료 표 넷 — {파일 이름: [줄 dict]}. new_unit = 2회차 실전반 덧붙임에서 들어온 8호기 줄만(예비 부품 표는 바뀌지 않았다)."""
    texts = DD.new_unit_texts() if new_unit else DD.texts()
    return {name: list(csv.DictReader(io.StringIO(text))) for name, text in texts.items() if name.endswith('.csv')}


def graph_cypher(new_unit=False):
    """2회차 강사 매핑(Asset · Component · Sensor · Model · Part와 관계 넷)대로 지은 MERGE 쿼리 — 노드는 식별자를 id로.
    new_unit = VS Code 2 추가 단계의 8호기 쿼리(실습 ZIP의 extra/graph/new_unit.cypher — python run.py add가 돌아가는 랩 DB에 더한다 — 설비 모델 · 부품은 이미 있어 MERGE가 새로 세우지 않는다)."""
    t = graph_rows(new_unit)
    if new_unit:
        out = ['// 보전팀이 나중에 보낸 8호기(HYD-08) — python run.py add가 돌아가는 랩 DB에 더한다(2회차 그래프와 같은 모양)']
    else:
        out = ['// 2회차에 설비 · 부품을 넣은 지식 그래프 — python run.py db가 비어 있는 그래프 DB에 넣는다',
               'CREATE CONSTRAINT asset_id IF NOT EXISTS FOR (n:Asset) REQUIRE n.id IS UNIQUE;',
               'CREATE CONSTRAINT component_id IF NOT EXISTS FOR (n:Component) REQUIRE n.id IS UNIQUE;',
               'CREATE CONSTRAINT sensor_id IF NOT EXISTS FOR (n:Sensor) REQUIRE n.id IS UNIQUE;',
               'CREATE CONSTRAINT model_id IF NOT EXISTS FOR (n:Model) REQUIRE n.id IS UNIQUE;',
               'CREATE CONSTRAINT part_id IF NOT EXISTS FOR (n:Part) REQUIRE n.id IS UNIQUE;']
    for r in t.get('spare_parts.csv', []):
        out.append(f"MERGE (p:Part {{id: {q(r['품번'])}}}) SET p.partNo = {q(r['품번'])}, p.name = {q(r['품명'])};")
    for r in t['equipment.csv']:
        out.append(f"MERGE (a:Asset {{id: {q(r['설비코드'])}}}) SET a.code = {q(r['설비코드'])}, a.installed = date({q(r['설치일'])});")
        out.append(f"MERGE (m:Model {{id: {q(r['모델'])}}}) SET m.name = {q(r['모델'])};")
        out.append(f"MATCH (a:Asset {{id: {q(r['설비코드'])}}}), (m:Model {{id: {q(r['모델'])}}}) MERGE (a)-[:HAS_MODEL]->(m);")
    for r in t['components.csv']:
        cid = r['설비코드'] + ':' + r['구성요소']
        out.append(f"MERGE (c:Component {{id: {q(cid)}}}) SET c.name = {q(r['구성요소'])};")
        out.append(f"MATCH (a:Asset {{id: {q(r['설비코드'])}}}), (c:Component {{id: {q(cid)}}}) MERGE (a)-[:HAS_COMPONENT]->(c);")
        if r['교체부품']:
            out.append(f"MATCH (c:Component {{id: {q(cid)}}}), (p:Part {{id: {q(r['교체부품'])}}}) MERGE (c)-[:USES_PART]->(p);")
    for r in t['sensors.csv']:
        sid = r['설비코드'] + ':' + r['태그']
        props = [f"s.tag = {q(r['태그'])}", f"s.measures = {q(r['측정항목'])}", f"s.normal = {r['정상값']}"]
        if r['한계']:
            props += [f"s.limit = {r['한계']}", f"s.limitType = {q(r['한계구분'])}"]
        out.append(f"MERGE (s:Sensor {{id: {q(sid)}}}) SET {', '.join(props)};")
        out.append(f"MATCH (c:Component {{id: {q(r['설비코드'] + ':' + r['설치위치'])}}}), (s:Sensor {{id: {q(sid)}}}) MERGE (c)-[:MONITORED_BY]->(s);")
    return '\n'.join(out) + '\n'


# ---------------------------------------------------------------- 쓰기
def csv_text(columns, rows):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator='\n')
    w.writerow(columns)
    w.writerows(rows)
    return buf.getvalue()


def write_text(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8', newline='')


def write(data, stage='extract'):
    """랩 하나의 data/ — stage: extract · load · update. 두 반이 같은 한 벌이다(추가 단계의 자료는 extra_files — data/ 밖 extra/에 둔다)."""
    data = Path(data)
    for name, (_, _, text) in MANUALS.items():
        write_text(data / 'manuals' / name, text())
    if stage == 'update':
        write_text(data / 'manuals' / R3_FILE, hm8(3))
    write_text(data / 'document_list.csv', document_list(stage))
    write_text(data / 'maintenance_request.md', memo())
    write_text(data / 'session3_sop_table.csv', session3_table())
    if stage in ('load', 'update'):
        write_text(data / 'graph' / 'session2_graph.cypher', graph_cypher())


NEW_UNIT_FILE = 'graph/new_unit.cypher'      # VS Code 2 추가 단계의 8호기 — 미리 준 python run.py add가 읽는 자리(data/ 안 — 학생이 extra/에서 넣는다)


def extra_files(stage):
    """추가 단계의 자료 — {extra/ 안 경로(= data/ 안의 같은 자리): 글}. 실전반 실습 ZIP의 랩 맨 위 extra/에만 들고, 공통 단계가 읽는 data/에는
    두지 않는다(코딩랩 물음 5 — 학생의 AI는 폴더 전체를 읽어 공통 단계로 새어 든다). 추가 단계에서 학생이 Codex에게 data/의 같은 자리에 넣게 한다.
    extract: 보전팀이 새로 보낸 열교환기 매뉴얼과 그 줄이 든 문서 관리 대장. load: 그 둘과 나중에 들어온 8호기의 그래프 쿼리
    (앞 실습 추가 단계까지 뽑은 줄은 session4_labs.extra_files가 더한다). update: 정기 점검표가 폐기로 바뀐 문서 관리 대장."""
    if stage == 'update':
        return {'document_list.csv': document_list('update', extra=True)}
    files = {'manuals/' + HX_FILE: HX45, 'document_list.csv': document_list(stage, extra=True)}
    if stage == 'load':
        files[NEW_UNIT_FILE] = graph_cypher(new_unit=True)
    return files


def check():
    """3회차 표의 근거 문장이 2판 글자 그대로 있는지, 1판 · 3판이 바꾼 한 곳 말고는 2판과 같은지 — 어긋나면 멈춘다."""
    A3.check()
    r1, r2, r3 = hm8(1), hm8(2), hm8(3)
    diff = lambda a, b: [x for x, y in zip(a.splitlines(), b.splitlines()) if x != y]
    if len(diff(r1, r2)) != 1 or len(diff(r3, r2)) != 1 or len(r1.splitlines()) != len(r2.splitlines()):
        raise SystemExit('HM-8 판 검사 실패 — 1판 · 3판은 2판과 한 줄씩만 달라야 합니다')
    for name, (_, _, text) in MANUALS.items():
        body = text()
        for word in ('교육용', '수업용', '가상', '추출하지'):
            if word in body:
                raise SystemExit(f'{name}: 학생이 읽는 매뉴얼에 「{word}」가 남았습니다')
    return True


if __name__ == '__main__':
    check()
    print(graph_cypher()[:400])
    print(document_list('update', extra=True))
    print(graph_cypher(new_unit=True))
