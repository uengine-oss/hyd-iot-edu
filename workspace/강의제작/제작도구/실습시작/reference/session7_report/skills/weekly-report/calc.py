"""주간 실적 셈 — 표준 입력으로 받은 시트 값(get_values가 돌려준 JSON 그대로)에서 칸마다 합계와 하루 평균을 셈한다.
값이 둘이면(목록 [맡은 주, 앞 주]) 지난 주와 견줘 하루 평균이 몇 % 늘고 줄었는지도 셈한다.
숫자가 빈 날은 셈에서 빼고 「빈 날」로 따로 적는다. 찍는 것(JSON 한 줄): 기간 · 칸마다 {합계, 평균, 적힌 날, 빈 날, 출처, 지난 주 대비}."""
import json
import sys

ROUND = 1          # 평균 · 비율의 소수 자리
LETTERS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'


def week(data):
    values = [row for row in data.get('values') or [] if row and str(row[0]).strip()]
    if len(values) < 2:
        sys.exit('시트에 칸 이름 줄과 날짜 줄이 없습니다 — get_values가 돌려준 값을 그대로 넘겼는지 봅니다.')
    head, rows = values[0], values[1:]
    sheet = str(data.get('range', '')).split('!')[0].strip("'")
    cells = {}
    for c, name in enumerate(head[1:], 1):
        filled, blank = [], []
        for row in rows:
            cell = str(row[c]).strip() if c < len(row) else ''
            if cell:
                filled.append(float(cell.replace(',', '')))
            else:
                blank.append(row[0])
        place = f'{LETTERS[c]}2:{LETTERS[c]}{len(rows) + 1}'
        cells[name] = dict(sum=sum(filled), mean=sum(filled) / len(filled) if filled else None, days=len(filled), blank=blank,
                           place=f'{sheet}!{place}' if sheet else place)
    return f'{rows[0][0]} ~ {rows[-1][0]}', cells


given = json.load(sys.stdin)
now, *before = given if isinstance(given, list) else [given]
period, cells = week(now)
out = {'기간': period, '칸': {}}
past = {}
if before:
    out['견준 주'], past = week(before[0])
for name, v in cells.items():
    out['칸'][name] = {'합계': int(v['sum']) if v['sum'].is_integer() else v['sum'], '평균': round(v['mean'], ROUND) if v['days'] else None,
                      '적힌 날': v['days'], '빈 날': v['blank'], '출처': v['place']}
    old = past.get(name)
    if old and old['mean'] and v['days']:
        out['칸'][name]['지난 주 대비'] = f'{round(v["mean"] / old["mean"] * 100 - 100, ROUND):+}%'
print(json.dumps(out, ensure_ascii=False))
