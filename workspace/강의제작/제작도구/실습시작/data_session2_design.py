"""통합반 2회차 설계 랩(06-2)과 그래프 랩(07)이 같이 쓰는 깨끗한 원자료 — 설계안 2절.

설비 · 구성 요소 · 태그 · 정상값 · 한계 · 품번의 사실은 data_session2.py의 정의(ASSETS · MODEL_COMPONENTS · LAB_TAGS · SENSOR_EDITS · PARTS · QUANTITIES —
실습 랩 규모 판 LAB) 한 곳에서 읽고, 이 모듈은 그 가운데 고른 줄을 꼬임 없이 쓰기만 한다. data_session2.write_sources는 그대로 둔다(3회차 설비 모델이 그 출력에 기댄다).

꼬임을 걷은 것: 같은 것의 다른 이름(구성 요소 · 측정항목), 단위 섞임(같은 측정항목은 그 물리량의 기준 단위로 바꿔 적음), 「품명 (품번)」 · 옛 품번 · 제조사 품번(교체부품은 사내 품번만),
떼어 낸 펌프 줄, 통신 없는 예비 파워팩(HYD-07)과 그것만 쓰는 부품, 품번 교차표, 일련번호 · 작성자 · 비고 칸.
남긴 차이(실제 공장이면 어차피 있는 것): 설비마다 같은 이름의 구성 요소 · 같은 태그, 후속 모델(HPP-45B)의 수냉 열교환기 · 쿨러 팬 없음 · 다른 정상값과 한계,
교체 부품이 없는 구동 모터의 빈 교체부품 칸, 한계를 정하지 않은 센서의 빈 한계 칸.

실전반 두 랩이 랩 끝에 더 하는 단계는 나중에 들어온 새 설비 한 대(NEW_UNIT — 같은 모델 설비의 정의를 옮김)의 표 셋과 메모(new_unit_texts)를 쓴다.
그 자료는 실전반 실습 ZIP에만, 랩 맨 위 extra/ 폴더(EXTRA_FOLDER)의 new_unit/에 든다 — 학생은 그 단계에서 처음 연다(사용자 2026-12-15 「이 짜임으로」).
받은 원자료(data/)에 섞지 않는 까닭: 8호기 표를 data/new_unit/에 둔 판에서 Codex가 짠 스키마 초안 기능이 data/ 아래 폴더까지 읽어, 8호기 표가 공통 단계의
초안 부탁에 실린 리허설이 있었다(2회차 실전반 gd113 — 코딩랩 물음 5). data/ 밖 extra/에 두면 data/를 읽는 코드에는 닿지 않는다. 그래도 새어 드는지는 리허설로 잰다.

python data_session2_design.py <새 폴더> [--new-unit]   # 다섯 파일을 쓰고 꼬임 0 시험을 돌린다(--new-unit이면 <새 폴더> 옆 extra/new_unit/에 새 설비 자료도 — 랩의 data/ 옆 자리)
python data_session2_design.py --selftest      # 꼬임 0 시험이 옛 자료(data_session2 통합반 출력)와 일부러 꼰 사본을 실제로 잡는지
"""
from pathlib import Path
import csv
import io

import data_session2 as D

CODES = ('HYD-01', 'HYD-02', 'HYD-03', 'HYD-04')      # 2라인 유압 파워팩 네 대(실습 랩 규모 LAB에서 HYD-07을 뺀 것)
EQUIPMENT_COLS = ['설비코드', '설비명', '구분', '기능위치', '제조사', '모델', '일련번호', '설치일', '상태']
COMPONENT_COLS = ['설비코드', '계통', '구성요소', '교체부품']
SENSOR_COLS = ['설비코드', '태그', '센서명', '설치위치', '측정항목', '단위', '정상값', '한계', '한계구분']
PART_COLS = ['품번', '품명']
SIZE = {'equipment.csv': 4, 'components.csv': 35, 'sensors.csv': 39, 'spare_parts.csv': 10}      # 설계안 2절의 줄 수 — 정의가 바뀌어 수가 달라지면 멈춘다
UNIT_SCALE = {('W', 'kW'): 0.001, ('MPa', 'bar'): 10}      # 적힌 단위 → 기준 단위. 표에 없는 짝이 나오면 멈춘다
REF_DATE = D.REF_DATE


def num(value):
    return ('%g' % value) if isinstance(value, float) else str(value)


def assets():
    rows = [dict(zip(D.ASSET_COLS, a)) for a in D.LAB['ASSETS'] if a[0] in CODES]
    if [r['설비코드'] for r in rows] != list(CODES):
        raise ValueError(f'data_session2.LAB의 설비가 {CODES}가 아닙니다: {[r["설비코드"] for r in rows]}')
    return rows


def model_of(code):
    return next(r['모델'] for r in assets() if r['설비코드'] == code)


def components(code):
    """그 설비 모델의 구성 요소 [(키, 이름, 계통, 사내 품번 또는 None)] — 정비 주기를 두고 관리하는 품목만(LAB)."""
    return D.LAB['MODEL_COMPONENTS'][model_of(code)]


def equipment_rows():
    return [[r[c] for c in EQUIPMENT_COLS] for r in assets()]


def component_rows():
    return [[code, group, name, part or ''] for code in CODES for _, name, group, part in components(code)]


def to_base(code, tag, unit, values, base):
    """적힌 단위를 그 물리량의 기준 단위로 — 값도 함께 바꾼다."""
    if unit == base:
        return unit, values
    scale = UNIT_SCALE.get((unit, base))
    if scale is None:
        raise ValueError(f'{code} {tag}: 단위 {unit}을 기준 단위 {base}로 바꾸는 값이 UNIT_SCALE에 없습니다.')
    return base, [num(float(v) * scale) if v != '' else '' for v in values]


def sensor_rows():
    rows = []
    for code in CODES:
        place = {key: name for key, name, _, _ in components(code)}
        for tag, _, name, comp, what, quantity, unit, _, _, normal, limit, direction, _ in D.LAB_TAGS:
            if comp not in place:
                continue      # 후속 모델(수냉)은 쿨러 팬이 없어 VS1이 없다
            cells = {'센서명': name, '측정항목': what, '단위': unit, '정상값': num(normal), '한계': '' if limit is None else num(limit)}
            cells |= D.SENSOR_EDITS.get(code, {}).get(tag, {})
            base = D.LAB['QUANTITIES'][quantity][1]
            cells['단위'], (cells['정상값'], cells['한계']) = to_base(code, tag, cells['단위'], [cells['정상값'], cells['한계']], base)
            rows.append([code, tag, cells['센서명'], place[comp], cells['측정항목'], cells['단위'], cells['정상값'], cells['한계'], direction if cells['한계'] else ''])
    return rows


def part_rows():
    used = {part for code in CODES for *_, part in components(code) if part}
    return [[p[0], p[1]] for p in D.LAB['PARTS'] if p[0] in used]


# 보전팀 질문 셋 — 현장 메모 끝에 적힌 그대로. 06-2 질문 목록(app/features/questions.md)도 이 글을 받아 쓴다(두 자리가 같은 글).
MEMO_QUESTIONS = ('어느 설비의 어느 구성 요소에 어떤 센서가 붙어 있는가.',
                  '같은 것을 재는 센서를 설비끼리 모아, 설비 모델과 함께 정상값과 한계를 견줄 수 있는가.',
                  '어느 부품을 어느 설비의 어느 구성 요소가 함께 쓰는가. 품번만이 아니라 품명으로도 알고 싶습니다.')
# 질문마다 그래프한테 실제로 물을 말 두 줄 — 바뀌는 값(물을 값)이 하나씩 든다. 같은 질문을 성격이 다른 두 대상으로 묻는다(1호기와 설비 모델이 다른 4호기,
# 한계의 뜻이 반대인 유온과 토출 압력, 네 대가 다 쓰는 부품과 4호기만 쓰는 부품). 06-2가 이 줄마다 답을 원자료에서 찾아 답안지에 적는다.
ASK_LINES = {1: ('1호기(HYD-01)에는 어느 구성 요소에 어떤 센서가 붙어 있어?', '4호기(HYD-04)에는 어느 구성 요소에 어떤 센서가 붙어 있어?'),
             2: ('유온을 재는 센서를 설비마다 모아 설비 모델, 정상값, 한계(상한인지 하한인지까지)를 보여 줘. '
                 '(재는 것이 딱 「유온」인 것만 — 탱크 유온 · 쿨러 출구 유온은 재는 자리가 달라 같은 것이 아님)',
                 '토출 압력을 재는 센서도 똑같이 보여 줘.'),
             3: ('커플링 탄성체는 어느 설비의 어느 구성 요소가 써?', '펌프 축 씰 키트(고온형 FKM)는 어느 설비의 어느 구성 요소가 써?')}
# 질문 목록(questions.md) 맨 윗줄 — 「- 」 줄을 따로 질문처럼 읽은 수업 모델이 물을 말마다 답할 길을 하나씩 지어 답이 두 배로 길어져 잘렸다(06-2 시험 2026-12-09).
QUESTIONS_HEAD = ('# 보전팀 질문마다 「1. 질문 글」 한 줄 — 그 아래 「- 」 줄은 그 질문을 그래프에 실제로 물어볼 말이고(바뀌는 값, 곧 물을 값이 줄마다 하나씩 든다), '
                  '같은 질문을 값만 바꿔 묻는 것이라 답할 길은 「1.」 질문마다 하나다')


# 답안지(expected.csv) 맨 위 안내 — 06-2 랩 빈 표와 07이 받는 강사가 적은 답안지가 같이 쓴다(이름은 사용자 2026-12-09 「답안지」). Codex가 손으로 적는 표라 꼴이 흔들린 자리를 하나씩 짚는다:
# 「맞는 답 하나마다 한 줄」에는 물을 값 하나의 답을 모두 한 칸에 몰아 적었고(v105 시험 ③ — 센서 열 개를 한 칸에), 「답 하나에 한 줄」 한 줄 설명에는
# 물을_값과 답 사이 쉼표를 빼 둘을 |로 한 칸에 이었으며(v106 · v110, 질문 2 · 3), 답을 줄마다 가르려고 물을_값에 센서 태그를 붙였다(v110 「HYD-01 TS1」).
# 「- 」 줄에 든 물을 값」으로 두었더니 「- 」 줄 글 전체를 물을_값에 적었다(v111) — 07이 그 값을 쿼리의 $value로 넣으므로 바뀌는 값 그 글자만이어야 해 예를 든다.
# 근거 칸에 쉼표를 넣으면 읽기는 하지만 화면에 「알아 둘 것」이 뜬다.
# 「원자료 글자 그대로」만 두었더니 날짜 질문의 한계 값에 단위를 붙여 적었다(v124 통합반 08 「65℃ · 130bar」 — 07에서 그래프가 돌려준 65와 어긋난다).
# 첫 줄 끝의 「이 # 줄들은 지우지 않고 …」: 약한 모델(gpt-6-luna)로 쓴 Codex는 이 파일을 지우고 새로 쓰면서 안내를 통째로 빠뜨리곤 했다(현장 2회 리허설, 다시 재니 열다섯 번 가운데 여덟 번).
# 안내 일곱 줄 + 열 이름 한 줄은 수업 말이 기대는 수라(「마지막 답이 40번 줄이면 다 들어온 것」 — 답 서른두 줄) 줄을 더하지 않고 첫 줄에 잇는다. 「이 # 줄들은 그대로 두고 그 아래에 …」로 첫 문장
# 가운데에 끼운 판은 네 번 가운데 두 번 여전히 지웠고, 지우지 말라는 말과 적을 자리를 따로 한 문장으로 잇자 열여덟 번 모두 남았다(2026-12-28). 매핑 표는 같은 말을
# 잇자 통째로 지운 일이 네 번 가운데 두 번에서 스물여섯 번 가운데 네 번으로 줄었다. 안내가 지워져도 표와 실행은 멀쩡하다.
# 규칙 파일(AGENTS.md)에는 이 말을 두지 않는다 — 「파일 맨 위에 #이나 //로 시작하는 줄은 지우거나 바꾸지 않는다」를 더해 보니 두 표는 모두 지켰지만, 매핑 표에 이어 보낸 질문 쿼리 부탁(2-8)이
# 일곱 번 가운데 네 번 틀어졌다(질문 목록의 안내까지 쿼리 파일에 옮겨 적음 · 번호 줄을 빠뜨림 · 채웠다고 답하고 쓰지 않음). 그 줄을 뺀 판은 여덟 번 가운데 두 번이다.
EXPECTED_HEAD = ('# 답안지 — 질문 목록의 「- 」 줄마다, 답이 무엇이어야 하는지 원자료에서 찾아 미리 적어 둔다. 이 # 줄들은 지우지 않고, 답은 맨 아래 열 이름 줄 밑에 이어 적는다\n'
                 '# 답 하나에 한 줄이고, 한 줄은 쉼표로 나눈 네 열이다. 물을 값 하나에 답이 여섯이면 여섯 줄로 나눠 적는다\n'
                 '# 번호 — 질문 번호\n'
                 '# 물을_값 — 「- 」 줄에서 줄마다 바뀌는 값 그 글자만(줄 글 전체가 아니다). 「1호기(HYD-01)에는 …」이면 HYD-01\n'
                 '#   날짜는 2020-01-01 꼴. 답이 여럿이라 나눠 적은 줄들의 물을_값은 모두 같다\n'
                 '# 답 — 그 줄의 답을 이루는 값들. 원자료 글자 그대로 적고 단위는 붙이지 않는다. 여럿이면 |로 잇는다(|는 이 열에서만)\n'
                 '# 근거 — 답을 찾은 파일과, 그 줄을 찾을 수 있는 값. 쉼표 없이 띄어 쓴다')


def questions_md(items):
    """질문 목록 글 — items는 [(질문 글, (물을 말, …))] 차례대로."""
    out = [QUESTIONS_HEAD]
    for n, (question, lines) in enumerate(items, 1):
        out.append(f'{n}. {question}')
        out += [f'   - {line}' for line in lines]
    return '\n'.join(out) + '\n'


def field_notes():
    return f'''# 설비 자료 정리 메모

작성: 설비보전팀 2라인 기계 담당 · {REF_DATE}
받는 사람: 설비 지식 정리 담당

창원1공장 2라인 유압 파워팩 네 대(HYD-01 · 02 · 03 · 04)의 자료를 시스템마다 내려받아 보냅니다. 표마다 나온 곳이 달라 칸도 다릅니다. 기준일은 {REF_DATE}입니다.

## 1. 보낸 파일

| 파일 | 어디서 왔나 | 내용 |
|---|---|---|
| `equipment.csv` | 설비 대장 | 유압 파워팩 네 대 |
| `components.csv` | 정비 담당 목록 | 설비마다 정비하는 품목과 갈아 끼우는 부품 |
| `sensors.csv` | 감시 시스템 태그 목록 | 설비마다 값을 재는 센서 |
| `spare_parts.csv` | 자재 시스템 | 관리하는 예비 부품 |

## 2. 설비에 대해
- HYD-01, HYD-02, HYD-03은 같은 모델(HPP-45A)입니다.
- HYD-04는 같은 회사의 후속 모델(HPP-45B)입니다. 열교환기가 수냉식이라 쿨러 팬이 없고, 냉각 회로 유량 자리(FS2)에서 냉각수 유량을 잽니다.
- 목록에는 정비 주기를 두고 관리하는 품목만 넣었습니다. 구동 모터는 갈아 끼우는 부품을 따로 두지 않아 교체부품 칸이 비어 있습니다.

## 3. 칸 뜻
- `sensors.csv`의 「한계」는 인터록이 걸리는 값이고, 「한계구분」은 위로 넘을 때(상한)인지 아래로 떨어질 때(하한)인지입니다.

## 4. 이 정리로 알고 싶은 것
보전팀에서 자주 받는 물음입니다.
{''.join(f'{n}. {q}' + chr(10) for n, q in enumerate(MEMO_QUESTIONS, 1))}'''


def csv_text(cols, rows):
    buf = io.StringIO(newline='')
    writer = csv.writer(buf, lineterminator='\n')
    writer.writerow(cols)
    writer.writerows(rows)
    return buf.getvalue()


def texts():
    """다섯 파일 {이름: 글}. 줄 수가 설계안과 다르거나 꼬임 0 시험에 걸리면 멈춘다."""
    files = {'equipment.csv': csv_text(EQUIPMENT_COLS, equipment_rows()), 'components.csv': csv_text(COMPONENT_COLS, component_rows()),
             'sensors.csv': csv_text(SENSOR_COLS, sensor_rows()), 'spare_parts.csv': csv_text(PART_COLS, part_rows())}
    sizes = {name: text.count('\n') - 1 for name, text in files.items()}
    if sizes != SIZE:
        raise ValueError(f'깨끗한 자료의 줄 수가 설계안과 다릅니다: {sizes} ≠ {SIZE}')
    found = twists(files)
    if found:
        raise ValueError('깨끗한 자료가 꼬임 0 시험에 걸렸습니다: ' + ' / '.join(f'{n} {m}' for n, m in found))
    return files | {'field_notes.md': field_notes()}


def write(dest):
    """명시한 폴더에만 쓴다. {이름: 데이터 줄 수}를 돌려준다."""
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    files = texts()
    for name, text in files.items():
        (dest / name).write_text(text, encoding='utf-8', newline='')
    return {name: text.count('\n') - (1 if name.endswith('.csv') else 0) for name, text in files.items()}


# ───────────── 나중에 들어온 새 설비 한 대 — 06-2 · 07 실전반 끝 단계가 같이 쓰는 자료 한 벌(설계안 11절) ─────────────
# 설비 고유의 사실(코드 · 이름 · 기능위치 · 일련번호 · 설치일)만 여기 둔다. 구성 요소 · 태그 · 정상값 · 한계 · 교체 부품은 같은 모델(HPP-45B)의 설비 NEW_LIKE의 줄을
# 그대로 옮긴다(같은 모델이면 같은 정의 — 손으로 적지 않는다). 쓰는 부품은 모두 받은 예비 부품 표에 있어 부품 표는 보내지 않는다. 받은 네 대 자료(texts)는 바뀌지 않는다.
NEW_UNIT = {'설비코드': 'HYD-08', '설비명': 'HYD-08 유압 파워팩', '기능위치': 'CW1-L2-HPU-05', '일련번호': 'HP45B-26-0094', '설치일': '2026-11-16'}
NEW_LIKE = 'HYD-04'
NEW_DATE = '2026-11-20'      # 새 설비 메모를 쓴 날(설치일 뒤)
EXTRA_FOLDER = 'extra'      # 랩 끝에 더 하는 단계의 자료를 두는 랩 맨 위 폴더 — 받은 원자료(data/) · app/ 밖(머리말). ZIP 안 이름이라 영어로 둔다
NEW_FOLDER = 'new_unit'      # 새 설비 자료 폴더 — 랩 맨 위 extra/new_unit/(제공 코드 graph_new_unit.py의 add가 같은 자리를 읽는다)
NEW_SIZE = {'equipment.csv': 1, 'components.csv': 8, 'sensors.csv': 9}      # 정의가 바뀌어 수가 달라지면 멈춘다
NEW_QUESTION = '설비마다 냉각 계통에 어떤 구성 요소가 있고, 그 구성 요소에 붙은 센서는 무엇을 재는가.'
NEW_GROUP = '냉각'      # 새 질문이 거는 조건 — components.csv 「계통」 칸의 값
NEW_VALUES = ('HYD-01', NEW_UNIT['설비코드'])      # 새 질문의 물을 값 둘 — 식히는 방식이 다른 두 대(공랭 쿨러 · 수냉 열교환기)


def new_unit_rows():
    """새 설비의 표 셋 {이름: [줄]} — NEW_LIKE의 줄에서 설비코드(와 설비 대장의 고유 칸)만 바꾼다."""
    code = NEW_UNIT['설비코드']
    if code in CODES or model_of(NEW_LIKE) != 'HPP-45B':
        raise ValueError(f'새 설비 {code}가 받은 설비와 겹치거나, 본뜰 설비 {NEW_LIKE}가 후속 모델(HPP-45B)이 아닙니다.')
    like = next(r for r in equipment_rows() if r[0] == NEW_LIKE)
    equipment = [NEW_UNIT.get(col, value) for col, value in zip(EQUIPMENT_COLS, like)]
    day = EQUIPMENT_COLS.index('설치일')
    if not max(r[day] for r in equipment_rows()) < equipment[day] < NEW_DATE:
        raise ValueError('새 설비의 설치일은 받은 설비보다 뒤이고 메모를 쓴 날보다 앞이어야 합니다.')
    return {'equipment.csv': [equipment],
            'components.csv': [[code, *r[1:]] for r in component_rows() if r[0] == NEW_LIKE],
            'sensors.csv': [[code, *r[1:]] for r in sensor_rows() if r[0] == NEW_LIKE]}


def new_unit_notes():
    code = NEW_UNIT['설비코드']
    cooled = sorted({r[0] for r in component_rows() if r[2] == '수냉 열교환기'} | {code})
    return f'''# 새 설비 자료 메모

작성: 설비보전팀 2라인 기계 담당 · {NEW_DATE}
받는 사람: 설비 지식 정리 담당

2라인에 유압 파워팩 한 대({code})를 새로 들여와 {NEW_UNIT['설치일']}부터 돌리고 있습니다. 앞서 보낸 표와 같은 시스템에서 {code} 줄만 같은 칸으로 내려받아 보냅니다.

## 1. 보낸 파일

| 파일 | 어디서 왔나 | 내용 |
|---|---|---|
| `equipment.csv` | 설비 대장 | {code} 한 줄 |
| `components.csv` | 정비 담당 목록 | {code}에서 정비하는 품목과 갈아 끼우는 부품 |
| `sensors.csv` | 감시 시스템 태그 목록 | {code}에서 값을 재는 센서 |

## 2. 설비에 대해
- 새 설비({code})는 {NEW_LIKE}와 같은 후속 모델({model_of(NEW_LIKE)})입니다. 열교환기가 수냉식이라 쿨러 팬이 없습니다.
- 갈아 끼우는 부품은 모두 지금 관리하는 예비 부품이라 예비 부품 표는 바뀌지 않았습니다.

## 3. 이번에 새로 알고 싶은 것
수냉 열교환기로 식히는 설비가 {' · '.join(cooled)} 두 대가 되어, 설비마다 냉각을 무엇으로 보고 있는지 견줘 보려 합니다.
- {NEW_QUESTION}
'''


def new_unit_texts():
    """새 설비 자료 네 파일 {이름: 글}. 줄 수가 NEW_SIZE와 다르거나, 받은 네 대 자료에 붙였을 때 꼬임 0 시험에 걸리면 멈춘다."""
    rows = new_unit_rows()
    files = {name: csv_text(cols, rows[name]) for name, cols in
             (('equipment.csv', EQUIPMENT_COLS), ('components.csv', COMPONENT_COLS), ('sensors.csv', SENSOR_COLS))}
    sizes = {name: text.count('\n') - 1 for name, text in files.items()}
    if sizes != NEW_SIZE:
        raise ValueError(f'새 설비 자료의 줄 수가 설계안과 다릅니다: {sizes} ≠ {NEW_SIZE}')
    base = {k: v for k, v in texts().items() if k.endswith('.csv')}
    joined = {name: text + (files[name].split('\n', 1)[1] if name in files else '') for name, text in base.items()}
    found = twists(joined)
    if found:
        raise ValueError('받은 자료에 새 설비 줄을 붙이면 꼬임 0 시험에 걸립니다: ' + ' / '.join(f'{n} {m}' for n, m in found))
    groups = {code: {r['구성요소'] for _, r in table(joined['components.csv']) if r['설비코드'] == code and r['계통'] == NEW_GROUP} for code in NEW_VALUES}
    sensed = {(r['설비코드'], r['설치위치']) for _, r in table(joined['sensors.csv'])}
    empty = [code for code, names in groups.items() if not names or not all((code, n) in sensed for n in names)]
    if empty:
        raise ValueError(f'새 질문의 물을 값 {empty}에 「{NEW_GROUP}」 계통 구성 요소가 없거나, 센서가 붙지 않은 그 구성 요소가 있습니다 — 새 질문의 답이 「어떤 구성 요소가 있나」를 다 보이지 못합니다.')
    return files | {'field_notes.md': new_unit_notes()}


def write_new_unit(dest):
    """새 설비 자료를 명시한 폴더에만 쓴다(명령줄 --new-unit — 손으로 볼 사본). {이름: 데이터 줄 수}를 돌려준다."""
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    files = new_unit_texts()
    for name, text in files.items():
        (dest / name).write_text(text, encoding='utf-8', newline='')
    return {name: text.count('\n') - (1 if name.endswith('.csv') else 0) for name, text in files.items()}


# ───────────── 꼬임 0 시험(설계안 2절 ①~⑤) — 표 글만 보고 센다(만든 정의를 거치지 않는다) ─────────────
def table(text):
    reader = csv.DictReader(io.StringIO(text))
    return [(n, row) for n, row in enumerate(reader, 2)]


def twists(files):
    """{'equipment.csv' · 'components.csv' · 'sensors.csv' · 'spare_parts.csv': 글} → [(검사 번호, 걸린 곳)]. 빈 목록이면 꼬임 0."""
    eq, comp, sens, parts = (table(files[n]) for n in ('equipment.csv', 'components.csv', 'sensors.csv', 'spare_parts.csv'))
    model = {r['설비코드']: r['모델'] for _, r in eq}
    found = []
    # ① 같은 모델의 설비끼리 구성요소 이름의 모음이 같고, 같은 모델 · 같은 태그의 측정항목 이름이 하나인가
    names = {}
    for _, r in comp:
        names.setdefault(model.get(r['설비코드']), {}).setdefault(r['설비코드'], set()).add(r['구성요소'])
    for m, by in names.items():
        common = set.intersection(*by.values())
        if len({frozenset(v) for v in by.values()}) > 1:
            found.append(('①', f'모델 {m}의 설비마다 구성요소 이름이 다름 — ' + ' / '.join(f'{c}: {sorted(v - common)}' for c, v in sorted(by.items()) if v - common)))
    whats = {}
    for n, r in sens:
        whats.setdefault((model.get(r['설비코드']), r['태그']), {}).setdefault(r['측정항목'], []).append(n)
    for (m, tag), by in sorted(whats.items(), key=str):
        if len(by) > 1:
            found.append(('①', f'모델 {m}의 {tag} 측정항목 이름이 여럿 — ' + ' · '.join(f'{w}(sensors.csv:{lines[0]})' for w, lines in by.items())))
    # ② 같은 측정항목의 단위가 하나인가
    units = {}
    for n, r in sens:
        units.setdefault(r['측정항목'], {}).setdefault(r['단위'], []).append(n)
    for what, by in units.items():
        if len(by) > 1:
            found.append(('②', f'측정항목 {what}의 단위가 여럿 — ' + ' · '.join(f'{u or "(빈칸)"}(sensors.csv:{lines[0]})' for u, lines in by.items())))
    # ③ 교체부품 칸이 빈칸이거나 spare_parts.csv의 품번인가
    known = {r['품번'] for _, r in parts}
    for n, r in comp:
        if r['교체부품'] and r['교체부품'] not in known:
            found.append(('③', f'components.csv:{n} 교체부품 「{r["교체부품"]}」이 예비 부품 표의 품번이 아님'))
    # ④ 설치위치가 같은 설비의 구성요소 이름인가
    own = {(r['설비코드'], r['구성요소']) for _, r in comp}
    for n, r in sens:
        if (r['설비코드'], r['설치위치']) not in own:
            found.append(('④', f'sensors.csv:{n} 설치위치 「{r["설치위치"]}」이 {r["설비코드"]}의 구성요소 이름이 아님'))
    # ⑤ 겹친 줄 — 같은 열쇠(설비코드 · 설비코드+구성요소 · 설비코드+태그 · 품번)가 두 번(같은 줄이 두 번이면 열쇠도 같다)
    for name, rows, key in (('equipment.csv', eq, ('설비코드',)), ('components.csv', comp, ('설비코드', '구성요소')),
                            ('sensors.csv', sens, ('설비코드', '태그')), ('spare_parts.csv', parts, ('품번',))):
        seen = {}
        for n, r in rows:
            seen.setdefault(tuple(r[k] for k in key), []).append(n)
        for k, lines in seen.items():
            if len(lines) > 1:
                found.append(('⑤', f'{name}:{lines[0]} · :{lines[1]} 같은 {"+".join(key)} {" · ".join(k)}'))
    return found


def old_texts():
    """옛 자료 — data_session2의 통합반 출력(꼬임이 든 자료)을 이 시험의 파일 이름으로."""
    with D.for_course('통합반'):
        old = D.source_texts()
    return {'equipment.csv': old['설비_대장.csv'], 'components.csv': old['구성요소_목록.csv'], 'sensors.csv': old['센서_목록.csv'], 'spare_parts.csv': old['예비품_목록.csv']}


def twisted(files, check):
    """깨끗한 자료에 그 검사 하나만 걸릴 꼬임을 하나 넣은 사본(옛 자료가 그 검사를 걸지 않을 때도 검사가 살아 있는지 보려고)."""
    out = dict(files)
    replace = {'①': ('sensors.csv', ',유온,', ',오일 온도,'), '②': ('sensors.csv', ',토출 압력,bar,182,130,', ',토출 압력,MPa,18.2,13,'),
               '③': ('components.csv', ',P-CPL-ELM\n', ',ROTEX-24-98A\n'), '④': ('sensors.csv', ',팬 진동 센서,쿨러 팬,', ',팬 진동 센서,송풍기,'),
               '⑤': ('spare_parts.csv', None, None)}
    name, old, new = replace[check]
    if old is None:
        lines = out[name].splitlines(keepends=True)
        out[name] = ''.join(lines + [lines[1]])
        return out
    if old not in out[name]:
        raise ValueError(f'꼬임 넣을 자리 「{old}」가 {name}에 없습니다')
    out[name] = out[name].replace(old, new, 1)
    return out


def selftest():
    """꼬임 0 시험이 살아 있는가: 깨끗한 자료는 0, 옛 자료는 다섯 가운데 걸리는 것을 세고, 다섯 모두 일부러 꼰 사본(한 군데)을 잡는지 본다.
    {'clean': [...], 'old': {번호: 걸린 수}, 'old_examples': {번호: 첫 걸림}, 'twisted': {번호: 걸린 수}} — 하나라도 못 잡으면 멈춘다."""
    clean = {k: v for k, v in texts().items() if k.endswith('.csv')}
    report = {'clean': twists(clean), 'old': {}, 'old_examples': {}, 'twisted': {}}
    if report['clean']:
        raise AssertionError(report['clean'])
    for no, message in twists(old_texts()):
        report['old'][no] = report['old'].get(no, 0) + 1
        report['old_examples'].setdefault(no, message)
    if not report['old']:
        raise AssertionError('꼬임 0 시험이 옛 자료에서 하나도 걸지 못했습니다')
    for no in '①②③④⑤':
        hits = [m for n, m in twists(twisted(clean, no)) if n == no]
        report['twisted'][no] = len(hits)
        if not hits:
            raise AssertionError(f'꼬임 0 시험 {no}가 일부러 꼰 사본을 잡지 못했습니다')
    return report


if __name__ == '__main__':
    import argparse
    import json
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('dest', nargs='?', type=Path)
    parser.add_argument('--new-unit', action='store_true', help='<새 폴더> 옆(같은 부모 아래) extra/new_unit/에 새 설비 자료도 쓴다')
    parser.add_argument('--selftest', action='store_true')
    args = parser.parse_args()
    if args.selftest:
        print(json.dumps(selftest(), ensure_ascii=False, indent=2))
    elif args.dest:
        for k, v in write(args.dest).items():
            print(f'{k}: {v}줄')
        if args.new_unit:
            for k, v in write_new_unit(args.dest.parent / EXTRA_FOLDER / NEW_FOLDER).items():
                print(f'{EXTRA_FOLDER}/{NEW_FOLDER}/{k}: {v}줄')
    else:
        parser.error('폴더나 --selftest를 줍니다.')
