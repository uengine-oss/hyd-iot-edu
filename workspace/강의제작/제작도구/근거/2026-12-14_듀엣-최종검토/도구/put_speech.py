"""윤문에서 돌아온 말 파일(`[큐 id] 말` 줄)을 실습 대본 표(`| 큐 | 발화 | 조작 |`)의 발화 칸에 넣고, 조작 칸의 짚는 구절이 새 말에 있는지 본다.
사용: python3 put_speech.py <넣을말.md> <대본.md> [--쓰기]
- 큐 id와 차례가 대본과 같아야 한다. 말이 빈 큐(통째로 뺀 줄)는 멈추고 알린다.
- 조작 칸의 「…」에서 꼴 구절이 새 말에 글자 그대로 없으면 큐와 구절을 찍는다(구절을 고치는 것은 사람이 한다).
- --쓰기가 없으면 바뀔 큐 수와 걸린 구절만 찍는다.
"""
import re, sys
from pathlib import Path
ROW = re.compile(r'^(\|\s*([a-z]+\d{4})\s*\|)(.*?)(\|(.*)\|\s*)$')
END = '# 촬영 본문 끝'
src, dst = Path(sys.argv[1]), Path(sys.argv[2])
write = '--쓰기' in sys.argv
new, order = {}, []
for l in src.read_text(encoding='utf-8').splitlines():
    m = re.match(r'\[([a-z]+\d{4})\]\s*(.*)', l)
    if m:
        new[m[1]] = m[2].strip(); order.append(m[1])
text = dst.read_text(encoding='utf-8')
body, sep, tail = text.partition(END)
if not sep: sys.exit('촬영 본문 끝 줄이 없다')
out, ids, changed, miss = [], [], 0, []
for line in body.split('\n'):
    m = ROW.match(line)
    if m:
        cid = m[2]; ids.append(cid)
        if cid not in new: sys.exit(f'{cid}: 넣을 말 파일에 없다')
        s = new[cid]
        if not s: sys.exit(f'{cid}: 말이 비었다')
        if '|' in s: sys.exit(f'{cid}: 말에 | 가 있다')
        if s != m[3].strip(): changed += 1
        for ph in re.findall(r'「([^」]+)」에서', m[5]):
            if ph not in s: miss.append((cid, ph))
        line = f'{m[1]} {s} {m[4]}'
    out.append(line)
if ids != order: sys.exit(f'큐 차례가 다르다: 대본 {len(ids)}개, 말 {len(order)}개')
print(f'큐 {len(ids)}개, 말이 바뀐 큐 {changed}개, 새 말에 없는 짚는 구절 {len(miss)}개')
for c, p in miss: print('  ', c, '「'+p+'」')
if write:
    dst.write_text('\n'.join(out) + sep + tail, encoding='utf-8'); print('썼다:', dst)
