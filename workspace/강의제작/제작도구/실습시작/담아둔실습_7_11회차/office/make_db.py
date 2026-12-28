"""data 폴더의 표 셋으로 회사 장부(company.db)를 새로 만든다. python make_db.py"""
import csv, sqlite3, sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
HERE = Path(__file__).resolve().parent
db = HERE / 'company.db'; db.unlink(missing_ok=True); c = sqlite3.connect(db)
for name in ('직원', '출장', '규정'):
    rows = list(csv.reader((HERE / 'data' / f'{name}.csv').open(encoding='utf-8-sig'))); head = rows[0]
    c.execute(f'create table "{name}" (' + ', '.join(f'"{h}" text' for h in head) + ')')
    c.executemany(f'insert into "{name}" values (' + ','.join('?' * len(head)) + ')', rows[1:]); print(f'{name}: {len(rows) - 1}줄')
c.execute('create table "정산" ("출장 번호" text primary key, "처리 건" text, "쓴 돈" integer, "규정대로" integer, "올린 때" text)')
c.commit(); c.close(); print('company.db를 만들었습니다.')
