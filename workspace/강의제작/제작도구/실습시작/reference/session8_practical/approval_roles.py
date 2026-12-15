"""승인할 사람을 정하는 코드 — 정비 표준 작업 표(랩 맨 위 extra/standard_work.csv — 추가 단계의 자료)에서 그 정비가 설비를 세워야 하면(설비 정지 시간이 0보다 크면) 설비보전팀장,
세우지 않아도 되면 아침 담당. 표에 없는 정비는 설비를 세울지 모르니 설비보전팀장이 정한다."""
import csv
import re
from pathlib import Path

TABLE = Path(__file__).resolve().parents[2] / 'extra/standard_work.csv'


def _norm(text):
    return re.sub(r'[\s()\[\]·,.:;\-]+', '', str(text or ''))


def who_approves(tool, arguments):
    lines = [x for x in TABLE.read_text(encoding='utf-8').splitlines() if x.strip() and not x.startswith('#')]
    for row in csv.DictReader(lines):
        if _norm(row['정비']) == _norm(arguments.get('task')):
            return '설비보전팀장' if float(row['설비 정지 시간']) > 0 else '아침 담당'
    return '설비보전팀장'
