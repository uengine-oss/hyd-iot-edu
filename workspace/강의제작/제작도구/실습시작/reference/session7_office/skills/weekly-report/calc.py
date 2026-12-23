"""주간 실적 계산 — 표준 입력으로 받은 시트 값(get_values가 돌려준 JSON 그대로)에서 항목마다 합계와 하루 평균을 낸다.
값이 둘이면(목록 [맡은 주, 앞 주]) 지난주보다 하루 평균이 몇 % 늘고 줄었는지도 낸다.
숫자가 빠진 날은 그 항목의 계산에서 빼고 「빠진 날」로 따로 적는다. 찍는 것(JSON 한 줄): 기간 · 항목마다 {합계, 하루 평균, 며칠치, 빠진 날, 지난주 대비}."""
import json
import sys

ROUND = 1          # 평균 · 비율의 소수 자리


def week(data):
    values = [row for row in data.get('values') or [] if row and str(row[0]).strip()]
    if len(values) < 2:
        sys.exit('시트에 칸 이름 줄과 날짜 줄이 없습니다 — get_values가 돌려준 값을 그대로 넘겼는지 봅니다.')
    head, rows = values[0], values[1:]
    items = {}
    for c, name in enumerate(head[1:], 1):
        cells = {row[0]: str(row[c]).strip() if c < len(row) else '' for row in rows}
        numbers = [float(x.replace(',', '')) for x in cells.values() if x]
        items[name] = dict(sum=sum(numbers), days=len(numbers), missing=[day for day, x in cells.items() if not x])
    return f'{rows[0][0]} ~ {rows[-1][0]}', items


given = json.load(sys.stdin)
now, *before = given if isinstance(given, list) else [given]
period, items = week(now)
out = {'기간': period, '항목': {}}
past = {}
if before:
    out['비교한 주'], past = week(before[0])
for name, v in items.items():
    out['항목'][name] = {'합계': int(v['sum']) if v['sum'].is_integer() else v['sum'], '하루 평균': round(v['sum'] / v['days'], ROUND) if v['days'] else None,
                       '며칠치': v['days'], '빠진 날': v['missing']}
    old = past.get(name)
    if old and old['sum'] and v['days']:
        out['항목'][name]['지난주 대비'] = f'{round((v["sum"] / v["days"]) / (old["sum"] / old["days"]) * 100 - 100, ROUND):+}%'
print(json.dumps(out, ensure_ascii=False))
