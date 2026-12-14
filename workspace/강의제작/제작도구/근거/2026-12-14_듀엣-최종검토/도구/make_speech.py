"""실습 대본(| 큐 | 발화 | 조작 | 표)에서 발화 칸만 절 제목과 `[큐 id] 말` 줄로 잇는다."""
import re, sys
from pathlib import Path
ROW = re.compile(r'^(\|\s*([a-z]+\d{4})\s*\|)(.*?)(\|(.*)\|\s*)$')
END = '# 촬영 본문 끝'
src, dst = Path(sys.argv[1]), Path(sys.argv[2])
text = src.read_text(encoding='utf-8')
assert END in text, 'no end line'
out = []
for line in text.split(END)[0].splitlines():
    m = ROW.match(line)
    if m:
        out.append(f'[{m[2]}] {m[3].strip()}')
    elif line.startswith('#'):
        if out: out.append('')
        out.append(line); out.append('')
dst.parent.mkdir(parents=True, exist_ok=True)
dst.write_text('\n'.join(out).rstrip() + '\n', encoding='utf-8', newline='')
print(dst, sum(1 for l in out if l.startswith('[')), '큐')
