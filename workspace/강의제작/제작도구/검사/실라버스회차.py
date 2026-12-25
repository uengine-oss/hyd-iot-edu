"""실라버스 엑셀의 온라인 시트에서 한 회차의 행을 통째로 바꾼다 — 행 수가 달라져도 아래 회차의 자리 · 병합 · 줄 높이 · 합계 식을 함께 옮긴다.
언제: 새로 지은 회차의 덱과 영상이 서서 그 회차의 행(제목 · 글 · 분)을 결과대로 다시 쓸 때(「덱과실라버스」 「행과 결과물」). 셀 몇 개만 고칠 때는 쓰지 않는다.
사용: PYTHONUTF8=1 <py> 실라버스회차.py <행.json> [--실행]      그냥 부르면 바꿀 표(전 → 후)만 찍고, --실행이면 정본 엑셀을 고친다
행.json: {"회차": 8, "주제": "…", "전": ["지금 행 제목", …], "행": [["이론", "제목", "글", 25], …], "실전반": {"3": ["이 문장 앞에", "실전반에만 넣을 문장"]}}
  전      = 고치기 앞의 행 제목. 지금 엑셀과 하나라도 다르면 멈춘다 — 다른 세션이 그 회차를 고친 것이다.
  실전반  = 행 번호(0부터)마다 [자리, 문장] — 실전반 온라인 시트에서만 그 자리 글의 바로 앞에 문장을 넣는다. 나머지는 두 시트가 글자까지 같다.
멈추는 때: 분의 합이 회 합계(240)가 아님, 「전」이 지금 행과 다름, 한 칸에 줄바꿈이 있음. 고친 뒤에는 「덱과실라버스」의 전후 비교 · 합계 검사를 돌린다(오프라인 시트는 건드리지 않는다)."""
import copy
import json
import math
import re
import sys
from pathlib import Path

import openpyxl

sys.stdout.reconfigure(encoding='utf-8')
BOOK = Path(__file__).resolve().parents[2] / '산출물/실라버스/피지컬AI_실라버스_최종본.xlsx'
TOTAL, WIDE = 240, 4      # 온라인 한 회의 분 · 쓰는 칸 수(A ~ D)


def lines(text, width):
    """그 폭(전각 글자 수)의 칸에 이 글이 몇 줄로 놓이나."""
    return math.ceil(sum(1 if ord(c) > 0x2E80 else .55 for c in text) / width)


def moved(formula, at, by):
    """at 아래를 가리키는 칸 번호를 by만큼 옮긴 식."""
    return re.sub(r'([A-D])(\d+)', lambda m: m[1] + str(int(m[2]) + (by if int(m[2]) >= at else 0)), formula)


def change(ws, job, rows):
    text = lambda r, c=1: str(ws.cell(r, c).value or '')
    head = next(r for r in range(1, ws.max_row + 1) if text(r).startswith(f'{job["회차"]:02}회차'))
    first, last = head + 2, next(r for r in range(head, ws.max_row + 1) if text(r) == '회차 합계') - 1
    now = [text(r, 2) for r in range(first, last + 1)]
    if now != job['전']:
        sys.exit(f'{ws.title}: 지금 행이 「전」과 다릅니다 — 지금 {now}')
    print(f'\n== {ws.title}\n머리: {text(head)} → {job["회차"]:02}회차  |  {job["주제"]}')
    for r in range(first, last + 1):
        print(f'  - [{text(r)}] {text(r, 2)} ({text(r, 4)}분)')
    for kind, title, body, minutes in rows:
        print(f'  + [{kind}] {title} ({minutes}분)\n      {body}')
    by, end = len(rows) - (last - first + 1), ws.max_row
    look = [[(copy.copy(ws.cell(r, c)._style), ws.row_dimensions[r].height) for c in range(1, WIDE + 1)] for r in (first, first + 1)]      # 흰 줄과 옅은 줄이 번갈아 선다
    cells = {r: ([(ws.cell(r, c).value, copy.copy(ws.cell(r, c)._style)) for c in range(1, WIDE + 1)], ws.row_dimensions[r].height) for r in range(last + 1, end + 1)}
    merged = [str(m) for m in ws.merged_cells.ranges]
    for m in merged:
        ws.unmerge_cells(m)
    for r in range(first, end + 1 + max(by, 0)):
        for c in range(1, WIDE + 1):
            ws.cell(r, c).value = None
    for r, (row, high) in cells.items():
        for c, (value, style) in enumerate(row, 1):
            ws.cell(r + by, c).value, ws.cell(r + by, c)._style = value, style
        ws.row_dimensions[r + by].height = high
    if by < 0:
        ws.delete_rows(end + by + 1, -by)
        for r in range(end + by + 1, end + 1):
            ws.row_dimensions.pop(r, None)
    for m in merged:
        ws.merge_cells(moved(m, last + 1, by))
    width = {c: ws.column_dimensions['ABCD'[c - 1]].width / 2.05 for c in (2, 3)}
    for k, row in enumerate(rows):
        for c, value in enumerate(row, 1):
            ws.cell(first + k, c).value, ws.cell(first + k, c)._style = value, copy.copy(look[k % 2][c - 1][0])
        ws.row_dimensions[first + k].height = 2.25 + 16.5 * max(2, lines(row[2], width[3]), lines(row[1], width[2]))
    ws.cell(head, 1).value = f'{job["회차"]:02}회차  |  {job["주제"]}'
    for r in range(1, ws.max_row + 1):
        f = ws.cell(r, 4).value
        if isinstance(f, str) and f.startswith('=SUM('):
            ws.cell(r, 4).value = f'=SUM(D{first}:D{first + len(rows) - 1})' if r == first + len(rows) else moved(f, last + 1, by)


def main():
    job = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
    if sum(r[3] for r in job['행']) != TOTAL:
        sys.exit(f'분의 합 {sum(r[3] for r in job["행"])} — {TOTAL}이어야 합니다.')
    if any('\n' in str(c) for r in job['행'] for c in r):
        sys.exit('한 칸에 줄바꿈이 있습니다.')
    wb = openpyxl.load_workbook(BOOK)
    for ws in wb:
        if '온라인' not in ws.title:
            continue
        rows = [list(r) for r in job['행']]
        for k, (at, more) in (job.get('실전반') or {}).items() if ws.title.startswith('실전반') else ():
            body = rows[int(k)][2]
            if body.count(at) != 1:
                sys.exit(f'행 {k}: 「{at}」이 {body.count(at)}번 — 넣을 자리는 한 번 나오는 글로 적습니다.')
            rows[int(k)][2] = body.replace(at, f'{more} {at}')
        change(ws, job, rows)
    if '--실행' in sys.argv:
        wb.save(BOOK)
        print('\n고침', BOOK.name)


if __name__ == '__main__':
    main()
