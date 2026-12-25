"""6-6에서 에이전트가 설비 여섯 대를 보고 모은 표(output/fleet.json)를 강사 답 23건(data_session6.FLEET_ANSWER)과 맞대어 센다.
언제: 그 대목(대본 06의 13 ~ 15절)을 다시 찍거나, 점검 기록 · 점검 스킬을 고친 뒤. 학생에게는 주지 않는다.
명령: <py> workspace/강의제작/제작도구/실습시작/reference/session6_fleet_compare.py <fleet.json …>
- 글이 아니라 원문 자리(점검 기록 파일:줄)로 맞춘다 — 에이전트는 같은 일도 돌릴 때마다 다르게 적는다.
- 찍는 것: 찾은 건수, 빠진 일, 강사 답에 없는 줄, 다른 목록에 든 줄. 맞다 · 틀리다는 정하지 않는다(답에 없는 줄은 기록을 열어 보고 가른다).
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import data_session6 as D  # noqa: E402

PLACE = re.compile(r'(HYD-\d{2}_\d{4}-\d{2}-\d{2})(?:\.md)?\s*:\s*(\d+(?:\s*[,~-]\s*\d+(?![\d-]))*)')      # 「파일:줄」 · 「파일:9, 19」 · 「파일:9~10」
LEFT, UNKNOWN = '남은 정비', '끝났는지 모르는 일'


def places(row):
    """표의 한 줄이 근거로 적은 원문 자리 모두 — {(기록 이름, 줄)}."""
    out = set()
    for record, lines in PLACE.findall(json.dumps(row, ensure_ascii=False)):
        for part in re.split(r'\s*,\s*', lines):
            ends = [int(n) for n in re.findall(r'\d+', part)]
            out |= {(record, n) for n in range(ends[0], ends[-1] + 1)}
    return out


def answers():
    """강사 답 — [(설비, 할 일, 원문 자리, 목록)]. 가장 최근 기록 두 건에 나오면 남은 정비, 그 앞에서 말이 끊겼으면 끝났는지 모르는 일이다."""
    D.fleet_expected_csv()      # 강사 답의 줄이 지금 기록에 있는지 먼저 본다(기록을 고쳐 줄이 밀렸으면 여기서 멈춘다)
    days = {}
    for name in D.system_inspections():
        asset, day = name.removesuffix('.md').split('_')
        days.setdefault(asset, []).append(day)
    return [(asset, task, {(f'{asset}_{day}', n) for day, lines in where.items() for n in lines},
             LEFT if set(where) & set(sorted(days[asset])[-2:]) else UNKNOWN) for asset, task, where in D.FLEET_ANSWER]


def compare(rows, expected):
    found, extra, moved = set(), [], []
    for row in rows:
        hit = [i for i, (asset, _, where, _) in enumerate(expected) if asset == row['설비'] and where & places(row)]
        found |= set(hit)
        if not hit:
            extra.append(f"{row['설비']} {row.get('할 일', '')} [{row['목록']}] {sorted(places(row))}")
        moved += [f"{expected[i][0]} {expected[i][1]} → [{row['목록']}]" for i in hit if ('남은' in row['목록']) != (expected[i][3] == LEFT)]
    return found, extra, moved


def main(files):
    if not files:
        raise SystemExit(__doc__)
    expected = answers()
    for file in files:
        rows = json.loads(Path(file).read_text(encoding='utf-8'))['rows']
        found, extra, moved = compare(rows, expected)
        print(f'{file}: 표 {len(rows)}줄')
        for kind in (LEFT, UNKNOWN):
            want = [i for i, x in enumerate(expected) if x[3] == kind]
            print(f'  {kind} {len(found & set(want))}/{len(want)}')
        for title, lines in (('빠진 일', [f'{a} {t}' for i, (a, t, _, _) in enumerate(expected) if i not in found]),
                             ('강사 답에 없는 줄', extra), ('다른 목록에 든 줄', moved)):
            print(f'  {title} {len(lines)}', *lines, sep='\n    ')


if __name__ == '__main__':
    main(sys.argv[1:])
