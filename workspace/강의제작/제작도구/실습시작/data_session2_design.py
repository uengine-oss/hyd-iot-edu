"""통합반 2회차 설계 랩(06-2)과 그래프 랩(07)이 같이 쓰는 깨끗한 원자료 — 설계안 2절.

설비 · 구성 요소 · 태그 · 정상값 · 한계 · 품번의 사실은 data_session2.py의 정의(ASSETS · MODEL_COMPONENTS · LAB_TAGS · SENSOR_EDITS · PARTS · QUANTITIES —
실습 랩 규모 판 LAB) 한 곳에서 읽고, 이 모듈은 그 가운데 고른 줄을 꼬임 없이 쓰기만 한다. data_session2.write_sources는 그대로 둔다(3회차 설비 모델이 그 출력에 기댄다).

꼬임을 걷은 것: 같은 것의 다른 이름(구성 요소 · 재는것), 단위 섞임(같은 재는것은 그 물리량의 기준 단위로 바꿔 적음), 「품명 (품번)」 · 옛 품번 · 제조사 품번(교체부품은 사내 품번만),
떼어 낸 펌프 줄, 통신 없는 예비 파워팩(HYD-07)과 그것만 쓰는 부품, 품번 교차표, 일련번호 · 작성자 · 비고 칸.
남긴 차이(실제 공장이면 어차피 있는 것): 설비마다 같은 이름의 구성 요소 · 같은 태그, 후속 모델(HPP-45B)의 수냉 열교환기 · 쿨러 팬 없음 · 다른 정상값과 한계,
교체 부품이 없는 구동 모터의 빈 교체부품 칸, 한계를 정하지 않은 센서의 빈 한계 칸.

python data_session2_design.py <새 폴더>       # 다섯 파일을 쓰고 꼬임 0 시험을 돌린다
python data_session2_design.py --selftest      # 꼬임 0 시험이 옛 자료(data_session2 통합반 출력)와 일부러 꼰 사본을 실제로 잡는지
"""
from pathlib import Path
import csv
import io

import data_session2 as D

CODES = ('HYD-01', 'HYD-02', 'HYD-03', 'HYD-04')      # 2라인 유압 파워팩 네 대(실습 랩 규모 LAB에서 HYD-07을 뺀 것)
EQUIPMENT_COLS = ['설비코드', '설비명', '구분', '기능위치', '제조사', '모델', '일련번호', '설치일', '상태']
COMPONENT_COLS = ['설비코드', '계통', '구성요소', '교체부품']
SENSOR_COLS = ['설비코드', '태그', '센서명', '붙은곳', '재는것', '단위', '정상값', '한계', '한계구분']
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
            cells = {'센서명': name, '재는것': what, '단위': unit, '정상값': num(normal), '한계': '' if limit is None else num(limit)}
            cells |= D.SENSOR_EDITS.get(code, {}).get(tag, {})
            base = D.LAB['QUANTITIES'][quantity][1]
            cells['단위'], (cells['정상값'], cells['한계']) = to_base(code, tag, cells['단위'], [cells['정상값'], cells['한계']], base)
            rows.append([code, tag, cells['센서명'], place[comp], cells['재는것'], cells['단위'], cells['정상값'], cells['한계'], direction if cells['한계'] else ''])
    return rows


def part_rows():
    used = {part for code in CODES for *_, part in components(code) if part}
    return [[p[0], p[1]] for p in D.LAB['PARTS'] if p[0] in used]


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
1. 어느 설비의 어느 구성 요소에 어떤 센서가 붙어 있는가.
2. 같은 것을 재는 센서를 설비끼리 모아, 설비 모델과 함께 정상값과 한계를 견줄 수 있는가.
3. 어느 부품을 어느 설비의 어느 구성 요소가 함께 쓰는가. 품번만이 아니라 품명으로도 알고 싶습니다.
'''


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


# ───────────── 꼬임 0 시험(설계안 2절 ①~⑤) — 표 글만 보고 센다(만든 정의를 거치지 않는다) ─────────────
def table(text):
    reader = csv.DictReader(io.StringIO(text))
    return [(n, row) for n, row in enumerate(reader, 2)]


def twists(files):
    """{'equipment.csv' · 'components.csv' · 'sensors.csv' · 'spare_parts.csv': 글} → [(검사 번호, 걸린 곳)]. 빈 목록이면 꼬임 0."""
    eq, comp, sens, parts = (table(files[n]) for n in ('equipment.csv', 'components.csv', 'sensors.csv', 'spare_parts.csv'))
    model = {r['설비코드']: r['모델'] for _, r in eq}
    found = []
    # ① 같은 모델의 설비끼리 구성요소 이름의 모음이 같고, 같은 모델 · 같은 태그의 재는것 이름이 하나인가
    names = {}
    for _, r in comp:
        names.setdefault(model.get(r['설비코드']), {}).setdefault(r['설비코드'], set()).add(r['구성요소'])
    for m, by in names.items():
        common = set.intersection(*by.values())
        if len({frozenset(v) for v in by.values()}) > 1:
            found.append(('①', f'모델 {m}의 설비마다 구성요소 이름이 다름 — ' + ' / '.join(f'{c}: {sorted(v - common)}' for c, v in sorted(by.items()) if v - common)))
    whats = {}
    for n, r in sens:
        whats.setdefault((model.get(r['설비코드']), r['태그']), {}).setdefault(r['재는것'], []).append(n)
    for (m, tag), by in sorted(whats.items(), key=str):
        if len(by) > 1:
            found.append(('①', f'모델 {m}의 {tag} 재는것 이름이 여럿 — ' + ' · '.join(f'{w}(sensors.csv:{lines[0]})' for w, lines in by.items())))
    # ② 같은 재는것의 단위가 하나인가
    units = {}
    for n, r in sens:
        units.setdefault(r['재는것'], {}).setdefault(r['단위'], []).append(n)
    for what, by in units.items():
        if len(by) > 1:
            found.append(('②', f'재는것 {what}의 단위가 여럿 — ' + ' · '.join(f'{u or "(빈칸)"}(sensors.csv:{lines[0]})' for u, lines in by.items())))
    # ③ 교체부품 칸이 빈칸이거나 spare_parts.csv의 품번인가
    known = {r['품번'] for _, r in parts}
    for n, r in comp:
        if r['교체부품'] and r['교체부품'] not in known:
            found.append(('③', f'components.csv:{n} 교체부품 「{r["교체부품"]}」이 예비 부품 표의 품번이 아님'))
    # ④ 붙은곳이 같은 설비의 구성요소 이름인가
    own = {(r['설비코드'], r['구성요소']) for _, r in comp}
    for n, r in sens:
        if (r['설비코드'], r['붙은곳']) not in own:
            found.append(('④', f'sensors.csv:{n} 붙은곳 「{r["붙은곳"]}」이 {r["설비코드"]}의 구성요소 이름이 아님'))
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
    parser.add_argument('--selftest', action='store_true')
    args = parser.parse_args()
    if args.selftest:
        print(json.dumps(selftest(), ensure_ascii=False, indent=2))
    elif args.dest:
        for k, v in write(args.dest).items():
            print(f'{k}: {v}줄')
    else:
        parser.error('폴더나 --selftest를 줍니다.')
