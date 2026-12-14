"""이론 대본을 덱 원고의 화면 글과 장마다 나란히 놓는다 (읽기용)."""
import re, sys
from pathlib import Path
deck, script, out = map(Path, sys.argv[1:4])
slides = {}
cur = None
for line in deck.read_text(encoding='utf-8').splitlines():
    m = re.match(r'^## SLIDE (\d+) — (.*)', line)
    if m:
        cur = int(m[1]); slides[cur] = {'t': m[2], 'msg': '', 'el': [], 'lay': '', 'typ': ''}; sec = None; continue
    if cur is None: continue
    s = slides[cur]
    if line.startswith('### '): sec = line[4:].strip(); continue
    if sec == '화면 내용':
        if line.startswith('- 메시지:'): s['msg'] = line[6:].strip(); mode = None
        elif line.startswith('- 유형:'): s['typ'] = line[5:].strip(); mode = None
        elif line.startswith('- 요소:'): mode = 'el'; rest = line[5:].strip();  s['el'].append(rest) if rest else None
        elif line.startswith('- 노트:'): mode = None
        elif line.startswith('- '): mode = None; s['el'].append('〔' + line[2:].strip()[:300] + '〕')
        elif line.startswith('  ') and mode == 'el':
            t = re.sub(r'^\s*\d+\.\s*', '', line)
            parts = [p.strip() for p in t.split('|')]
            txt = ' '.join(p for p in parts[:2] if p)
            if txt: s['el'].append(txt)
    elif sec == '화면 구성' and line.strip():
        s['lay'] += line.strip() + ' '
res = []
for line in script.read_text(encoding='utf-8').splitlines():
    m = re.match(r'^## \[SLIDE (\d+)\]', line)
    res.append(line)
    if m:
        s = slides.get(int(m[1]))
        if s:
            res.append(f"  〈화면 {s['typ']}〉 메시지: {s['msg']}")
            res.append('  〈요소〉 ' + ' / '.join(s['el']))
            res.append('  〈구성〉 ' + s['lay'][:500])
out.write_text('\n'.join(res) + '\n', encoding='utf-8')
print(out, len(res))
