"""주간 실적 셈 — 표준 입력으로 받은 시트 값(get_values가 돌려준 JSON 그대로)에서 칸마다 합계와 하루 평균을 셈한다.
숫자를 적지 않은 날은 셈에서 빼고 「빈 날」로 따로 적는다. 찍는 것(JSON 한 줄): 기간 · 날수 · 칸마다 {합계, 평균, 적힌 날, 빈 날, 출처}."""
import json
import sys

ROUND = 1          # 평균의 소수 자리
LETTERS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'

data = json.load(sys.stdin)
values = [row for row in data.get('values') or [] if row and str(row[0]).strip()]
if len(values) < 2:
    sys.exit('시트에 칸 이름 줄과 날짜 줄이 없습니다 — get_values가 돌려준 값을 그대로 넘겼는지 봅니다.')
head, rows = values[0], values[1:]
sheet = str(data.get('range', '')).split('!')[0].strip("'")
out = {'기간': f'{rows[0][0]} ~ {rows[-1][0]}', '날수': len(rows), '칸': {}}
for c, name in enumerate(head[1:], 1):
    filled, blank = [], []
    for row in rows:
        cell = str(row[c]).strip() if c < len(row) else ''
        if cell:
            filled.append(float(cell.replace(',', '')))
        else:
            blank.append(row[0])
    total = sum(filled)
    out['칸'][name] = {'합계': int(total) if total.is_integer() else total,
                      '평균': round(total / len(filled), ROUND) if filled else None,
                      '적힌 날': len(filled), '빈 날': blank,
                      '출처': f'{sheet}!{LETTERS[c]}2:{LETTERS[c]}{len(rows) + 1}' if sheet else f'{LETTERS[c]}2:{LETTERS[c]}{len(rows) + 1}'}
print(json.dumps(out, ensure_ascii=False))
