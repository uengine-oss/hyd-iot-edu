"""기한이 지났는지와 며칠 지났는지를 계산한다 — 날짜 셈은 LLM이 글로 하지 않고 이 프로그램이 한다.

사용: python overdue.py <기준일 YYYY-MM-DD> <기한> [<기한> …]
- 기한은 YYYY-MM-DD 또는 M/D(기준일의 해로 본다) 꼴의 날짜가 든 글이다(예: 「11/20」, 「12/8 정기 점검 때」). 날짜가 없는 글(「미정」 같은)은 계산하지 않는다.
- 출력: 기한마다 한 줄씩 JSON — {"기한": 받은 글, "날짜": YYYY-MM-DD 또는 null, "지남": true · false · null, "지난 날수": 정수 또는 null}
"""
import json
import re
import sys
from datetime import date

DATE = re.compile(r'(\d{4})-(\d{1,2})-(\d{1,2})|(?<!\d)(\d{1,2})/(\d{1,2})(?!\d)')


def due_of(text, base):
    m = DATE.search(text)
    if not m:
        return None
    if m.group(1):
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    return date(base.year, int(m.group(4)), int(m.group(5)))


def main(argv):
    if len(argv) < 2:
        print('사용: python overdue.py <기준일 YYYY-MM-DD> <기한> [<기한> …]', file=sys.stderr)
        return 2
    base = date.fromisoformat(argv[0])
    for text in argv[1:]:
        due = due_of(text, base)
        late = (base - due).days if due else None
        print(json.dumps({'기한': text, '날짜': due.isoformat() if due else None,
                          '지남': (late > 0) if due else None, '지난 날수': max(late, 0) if due else None}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
