"""실전반 3회차 VS Code 영상 재료 — 통합반 05 · 06에서 마무리 말을 뺀 앞부분과, 장 번호를 이어 매긴 덧붙임 편.
05: ca1003 안 「그럼 해도 되는 조치가 …」 앞(05덧 첫마디 「그럼 여기서 조치가 두 가지 더 늘어나면」이 그 자리를 잇고, 「다음 시간에는」은 05덧 끝에 있다).
06: cj1103(다음 회차 예고 · 끝인사) 앞. 06덧 끝이 「이번 시간은 여기까지」다.
자르는 시각은 ca1003 음성(40.64초)의 쉼(28.774~29.522초)과 06 자막 50 · 51 사이에서 잰 값이다.
쓰는 법: 저장소 루트에서 `<py> <이 파일> <ffmpeg> <ffprobe>` — `작업/촬영/최종_3회차/`의 두 반 편을 읽어 앞 · 덧 조각(mp4 · 자막 · 장 정보)을
`작업/촬영/최종_3회차/실전반잇기/`에 쓴다. 두 조각은 `join.py`로 잇는다(「영상」 「길」). 2026-12-17 3회차 마지막 정독 때 실전반 두 편을 이렇게 냈다."""
import json, re, subprocess, sys
from pathlib import Path
F = Path('작업/촬영/최종_3회차'); O = F / '실전반잇기'; O.mkdir(exist_ok=True)
ff = sys.argv[1]; fp = sys.argv[2]
JOB = [
  ('05', '통합반_03회차_05_실습_SOP와결정표', '실전반_03회차_05덧_실습_원인이다른SOP더하기', 2754.466 + 29.15,
   ('그럼 해도 되는 조치가', 2754.466 + 28.774)),
  ('06', '통합반_03회차_06_실습_판단기능과성과견주기', '실전반_03회차_06덧_실습_다음경보에같은기능', 2986.15, None),
]
def ts(s):
    h, m, r = s.split(':'); sec, ms = r.split(','); return int(h) * 3600 + int(m) * 60 + int(sec) + int(ms) / 1000
def st(t):
    ms = round(t * 1000); return f'{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}'
def chaps(p):
    j = json.loads(subprocess.run([fp, '-v', 'error', '-show_chapters', '-of', 'json', str(p)], capture_output=True, text=True, encoding='utf-8').stdout)
    return [(float(c['start_time']), float(c['end_time']), c['tags']['title']) for c in j['chapters']]
def meta(path, cs):
    lines = [';FFMETADATA1']
    for a, b, t in cs:
        lines += ['[CHAPTER]', 'TIMEBASE=1/1000', f'START={round(a * 1000)}', f'END={round(b * 1000)}', 'title=' + t.replace('=', '\\=').replace(';', '\\;').replace('#', '\\#')]
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
for key, base, plus, T, part in JOB:
    src = F / (base + '.mp4'); cs = [(a, min(b, T), t) for a, b, t in chaps(src) if a < T]
    meta(O / f'{key}_앞.meta', cs)
    subprocess.run([ff, '-v', 'error', '-y', '-i', str(src), '-i', str(O / f'{key}_앞.meta'), '-t', f'{T:.3f}', '-map', '0:v', '-map', '0:a',
                    '-map_metadata', '1', '-map_chapters', '1', '-c', 'copy', str(O / f'{key}_앞.mp4')], check=True)
    blocks = [b for b in re.split(r'\n\s*\n', (F / (base + '.srt')).read_text(encoding='utf-8').strip()) if b.strip()]
    out = []
    for b in blocks:
        n, tm, *tx = b.split('\n'); a, e = [ts(x.strip()) for x in tm.split('-->')]; tx = '\n'.join(tx)
        if a >= T: continue
        if e > T:
            if not part or part[0] not in tx: sys.exit(f'{key}: 자르는 시각 {T}에 걸린 자막에 「{part and part[0]}」이 없다 — {tx[:60]}')
            tx = tx[:tx.index(part[0])].rstrip(); e = part[1]
        out.append(f'{len(out) + 1}\n{st(a)} --> {st(e)}\n{tx}')
    (O / f'{key}_앞.srt').write_text('\n\n'.join(out) + '\n', encoding='utf-8', newline='\n')
    n0 = len(cs); dc = chaps(F / (plus + '.mp4'))
    meta(O / f'{key}_덧.meta', [(a, b, re.sub(r'^\d+\.', f'{n0 + i + 1}.', t)) for i, (a, b, t) in enumerate(dc)])
    subprocess.run([ff, '-v', 'error', '-y', '-i', str(F / (plus + '.mp4')), '-i', str(O / f'{key}_덧.meta'), '-map', '0:v', '-map', '0:a',
                    '-map_metadata', '1', '-map_chapters', '1', '-c', 'copy', str(O / f'{key}_덧.mp4')], check=True)
    (O / f'{key}_덧.srt').write_bytes((F / (plus + '.srt')).read_bytes())
    print(key, '앞', round(T, 3), '초 · 장', n0, '· 자막', len(out), '| 덧 장', [re.sub(r'^\d+\.', f'{n0 + i + 1}.', t)[:20] for i, (_, _, t) in enumerate(dc)])
