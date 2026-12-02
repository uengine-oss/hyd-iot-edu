"""찍어 둔 실습 영상을 다시 찍지 않고 줄인다 — 대본에서 덜어 낸 큐 · 문장과 말 없는 Codex 기다림을 encode.py의 빼기(CUTS)로 만든다.
언제: 영상이 길이 기준(영상 V-1)을 넘어, 대본에서 덜어 낼 말을 정하고 대본 정본 · 큐 파일을 고친 뒤 · 합성 전에.
사용(Git Bash, 이 폴더에서): FFMPEG=<ffmpeg> PYTHONUTF8=1 <py> 줄이기.py <take 목록 파일> <덜기.json> <새 큐 파일> <CUTS.json 출력> [--holds <holds.json>] [--보관 <폴더>] [--남김 12] [--끝 4] [--dry]
- 덜기.json = [{"cue": "<큐 id>", "drop": "전부" | [문장 번호, …]}] — 문장 번호는 지금 음성 캐시 글을 「. ? !」 뒤 빈칸에서 나눈 차례(1부터)다.
- 큐를 통째로 덜면: 새 큐 파일에 그 큐가 없어야 한다. 빼는 자리는 그 큐 말의 첫머리부터 같은 take의 다음 남는 말 첫머리(없으면 take 끝)까지라, 덜어 낸 큐 앞의 쉼이 그대로 다음 말 앞의 쉼이 된다.
- 문장만 덜면: 새 큐 파일의 그 큐 글이 남는 문장을 빈칸 하나로 이은 글과 같아야 한다. 큐 음성을 이 PC의 받아쓰기(faster-whisper)로 낱말 시각까지 받아
  적어 문장 경계를 찾고, 그 경계 둘레의 가장 긴 쉼 한가운데에서 자른다(첫 문장은 말머리부터, 끝 문장은 음성 끝까지). 자른 음성은 다시 받아 적어
  새 글과 견주고, 글자가 많이 다르면 멈춘다. --dry가 아니면 음성 캐시의 mp3 · json을 바꾸고(원래 것은 --보관 폴더에), json에 cuts(원래 음성에서
  자른 ms와 덜어 낸 글)와 before_cuts(자르기 전 글 · said · 길이)를 남긴다 — encode.py가 이 기록과 빼기 자리를 맞대 본다.
- 말 없는 Codex 기다림: Codex에 부탁한 take(timing result의 codexMs)에서 남는 말 사이(또는 남는 말 끝 ~ take 끝)가 「남김」+3초보다 길면,
  남김(기본 12초 — 앞쪽 남김-끝, 뒤쪽 「끝」(기본 4초) — 답이 다 서는 모습)만 남기고 가운데를 뺀다(빼기에 wait: true — encode.py가 Codex 칸의 진행 줄 바뀜은 견주지 않는다).
  그 사이에서 덜어 낸 큐는 말만 뺀다.
- 경계가 화살표 이동에 걸리면 이동 밖으로 옮긴다. 그 밖의 화면 어긋남(화살표 자리 · 펜 그림 · 남는 강조)은 encode.py가 CUTS_CHECK=1로 모두 찍는다.
- 빼는 길이(녹화 시계)는 0.1초(STEP)의 배수로 내려 적는다 — 장토막.py가 장을 0.1초 격자에서 자르므로, 배수가 아니면 그 뒤 장이 모두 다시 구워진다. 줄이는 몫은 말을 자르지 않는 쪽으로 남긴다:
  문장 덜기는 덜 문장 앞 쉼의 뒤쪽(첫 문장이면 말머리 앞)부터, 모자라면 덜 문장 뒤 쉼의 앞쪽에서 — 음성과 화면을 같이 — 쉼 안에서만(말소리에서 0.02초 떨어져) 옮기고, 쉼이 모자라면 그 큐 id를 대며 멈춘다.
  통째 덜기 · 말 없는 기다림 빼기는 빼는 끝을 당겨(그 자리가 화살표 이동이면 처음을 밀어) 화면만 조금 더 남긴다.
- 큐 파일과 음성 캐시의 글이 다르거나, 문장 수가 said와 다르거나, 경계 둘레에 쉼이 없거나, 덜기.json의 큐가 take에 없거나, 이미 자른 큐의 --보관 원래 음성 기록이
  before_cuts와 다르면(덜어 낸 뒤 문장바꾸기.py가 고쳐 그 기록을 맞춘 큐 — 원래 음성으로 다시 자르면 고친 말이 사라진다) 그 큐 id를 대며 멈춘다."""
import argparse, difflib, json, os, re, shutil, subprocess, sys, wave
from pathlib import Path
import numpy as np
sys.stdout.reconfigure(encoding='utf-8')
from common import WORK, AUDIO, ffmpeg, bare, transcribe

SR = 44100
STEP = 100.0              # ms — 빼는 길이의 단위(장토막.py의 0.1초 격자)
MARGIN = int(0.02 * SR)   # 줄인 몫을 남길 쉼이 말소리에서 떨어질 거리
SENT = re.compile(r'(?<=[.?!])\s+')
norm = lambda s: ' '.join(s.split())

ap = argparse.ArgumentParser()
ap.add_argument('takes'); ap.add_argument('plan'); ap.add_argument('cues'); ap.add_argument('out')
ap.add_argument('--holds'); ap.add_argument('--보관', dest='keep'); ap.add_argument('--남김', dest='keep_s', type=float, default=12)
ap.add_argument('--끝', dest='tail_s', type=float, default=4); ap.add_argument('--dry', action='store_true')
A = ap.parse_args()
FF = ffmpeg()
if not A.dry and not A.keep:
    sys.exit('음성 캐시를 바꾸려면 원래 음성을 둘 --보관 폴더를 준다')
takes = Path(A.takes).read_text(encoding='utf-8').split()
plan = json.loads(Path(A.plan).read_text(encoding='utf-8'))
newcues = {c['id']: c['text'] for c in json.loads(Path(A.cues).read_text(encoding='utf-8'))['cues']}
holds = json.loads(Path(A.holds).read_text(encoding='utf-8')) if A.holds else []
keep_dir = Path(A.keep) if A.keep else None

T = {}   # take 이름 → (timing, 쓰는 끝 ms)
where = {}   # 큐 id → take 이름
for spec in takes:
    seg, _, cut = spec.partition(':')
    t = json.loads((WORK / seg / 'timing.json').read_text(encoding='utf-8'))
    end = float(cut) if cut else ((t.get('result') or {}).get('cut') or t['duration'])
    T[seg] = (t, end)
    for a in t['actions']:
        if a['time'] < end:
            where[a['id']] = seg


def pcm(p):
    b = subprocess.check_output([FF, '-v', 'error', '-i', str(p), '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'])
    return np.frombuffer(b, dtype=np.int16).astype(np.int32)


def silences(x, thr_db=-40, min_s=0.12):
    win = SR // 100
    n = len(x) // win
    db = 20 * np.log10(np.maximum(np.sqrt((x[:n * win].astype(np.float64).reshape(n, win) ** 2).mean(axis=1)) / 32768, 1e-9))
    q, out, i = db < thr_db, [], 0
    while i < n:
        if q[i]:
            j = i
            while j < n and q[j]:
                j += 1
            if (j - i) * win >= min_s * SR:
                out.append((i * win, j * win))
            i = j
        else:
            i += 1
    loud = np.where(~q)[0]
    return out, (loud[0] * win if len(loud) else 0), ((loud[-1] + 1) * win if len(loud) else len(x))


def sentence_times(words, sents):
    """받아 적은 낱말을 문장에 맞대어 문장마다 (첫 낱말 시작, 끝 낱말 끝) 초를 낸다 — 글자를 빈칸 · 문장부호 없이 이어 difflib로 맞춘다."""
    ref = ''.join(bare(s) for s in sents)
    bounds, k = [], 0
    for s in sents:
        k += len(bare(s)); bounds.append(k)
    hyp, owner = '', []
    for i, (w, _, _) in enumerate(words):
        b = bare(w); hyp += b; owner += [i] * len(b)
    sm = difflib.SequenceMatcher(None, ref, hyp, autojunk=False)
    ref2hyp = [None] * len(ref)
    for blk in sm.get_matching_blocks():
        for d in range(blk.size):
            ref2hyp[blk.a + d] = blk.b + d
    out, start = [], 0
    for b in bounds:
        idx = [ref2hyp[i] for i in range(start, b) if ref2hyp[i] is not None]
        if len(idx) < max(2, (b - start) // 3):
            return None, sm.ratio()
        out.append((words[owner[idx[0]]][1], words[owner[idx[-1]]][2]))
        start = b
    return out, sm.ratio()


def to_take(a, y, hs):
    """큐 머리부터 잰 음성 ms y → 녹화 시계 ms. 큐 안의 멈춰 늘리기(음성은 길고 화면은 멈춤)를 거슬러 뺀다."""
    x = a['time'] + y
    for h in sorted(hs, key=lambda h: h['at']):
        if a['time'] < h['at'] < x:
            if x < h['at'] + h['ms']:
                sys.exit(f"{a['id']}: 자를 자리가 멈춰 늘린 자리 안에 든다 — 그 문장은 덜지 않거나 멈춤을 옮긴다")
            x -= h['ms']
    return x


plan_ids = [p['cue'] for p in plan]
if len(set(plan_ids)) != len(plan_ids):
    sys.exit('덜기.json에 같은 큐가 둘 있다')
whole, part = set(), {}
for p in plan:
    cid = p['cue']
    if cid not in where:
        sys.exit(f'{cid}: take 목록의 녹화에 없는 큐')
    meta = json.loads((AUDIO / (cid + '.json')).read_text(encoding='utf-8'))
    text = (meta.get('before_cuts') or meta)['text']
    sents = SENT.split(text)
    if p['drop'] == '전부':
        if cid in newcues:
            sys.exit(f'{cid}: 통째로 덜 큐가 새 큐 파일에 아직 있다 — 대본에서 지우고 큐 파일을 다시 만든다')
        whole.add(cid); continue
    drop = sorted(set(p['drop']))
    if not drop or drop[0] < 1 or drop[-1] > len(sents) or len(drop) == len(sents):
        sys.exit(f'{cid}: 문장 번호가 1~{len(sents)} 밖이거나 전부다(전부면 "전부"로): {p["drop"]}')
    kept = [s for i, s in enumerate(sents, 1) if i not in drop]
    if norm(' '.join(kept)) != norm(newcues.get(cid, '')):
        sys.exit(f'{cid}: 새 큐 파일의 글이 남는 문장을 이은 글과 다르다\n  남는 글: {" ".join(kept)[:200]}\n  큐 파일: {newcues.get(cid, "(없음)")[:200]}')
    part[cid] = (meta, sents, drop)
for cid, text in newcues.items():   # 덜지 않는 큐는 음성 캐시 글과 같아야 한다(대본을 고치다 다른 큐를 건드린 것을 잡는다)
    if cid in part or cid not in where:
        continue
    m = json.loads((AUDIO / (cid + '.json')).read_text(encoding='utf-8'))
    if m.get('before_cuts'):
        sys.exit(f'{cid}: 앞서 문장을 덜어 낸 음성인데 덜기.json에 없다 — 보관 폴더의 원래 mp3 · json으로 되돌린 뒤 돌린다')
    if norm(m['text']) != norm(text):
        sys.exit(f'{cid}: 덜기.json에 없는데 새 큐 파일의 글이 음성 캐시 글과 다르다')

cuts = []
# ── 문장 덜기: 받아쓰기로 경계를 찾고 음성을 자른다 ──
src = {cid: ((keep_dir / (cid + '.mp3')) if (meta.get('before_cuts') and keep_dir and (keep_dir / (cid + '.mp3')).exists()) else (AUDIO / (cid + '.mp3')))
       for cid, (meta, _, _) in part.items()}
for cid, (meta, _, _) in part.items():
    if meta.get('before_cuts') and not (keep_dir and (keep_dir / (cid + '.mp3')).exists()):
        sys.exit(f'{cid}: 이미 자른 음성인데 --보관 폴더에 원래 음성이 없다')
    kept = keep_dir / (cid + '.json') if meta.get('before_cuts') else None   # 보관한 원래 음성이 자르기 전 기록 그대로인가(덜어 낸 뒤 문장바꾸기.py가 고친 큐는 다르다)
    if kept and (not kept.exists() or any(json.loads(kept.read_text(encoding='utf-8')).get(k) != meta['before_cuts'][k] for k in ('text', 'said', 'duration_ms'))):
        sys.exit(f'{cid}: --보관 폴더의 원래 음성 기록({kept.name})이 자르기 전 기록(before_cuts)과 다르다 — 덜어 낸 뒤 문장바꾸기.py로 고친 큐라, 원래 음성으로 다시 자르면'
                 ' 고친 말이 사라진다. 보관한 원래 mp3 · json을 음성 캐시에 되돌려 문장바꾸기.py를 다시 돌린 뒤 던다')
words = transcribe(list(src.values())) if part else {}
report = []
for cid, (meta, sents, drop) in part.items():
    seg = where[cid]; t, end = T[seg]
    a = next(x for x in t['actions'] if x['id'] == cid)
    hs = [h for h in holds if h['segment'] == seg]
    X = pcm(src[cid])
    sil, onset, last = silences(X)
    st, ratio = sentence_times(words[str(src[cid])], sents)
    if st is None:
        sys.exit(f'{cid}: 받아 적은 글을 문장에 맞대지 못함(같음 {ratio:.2f}) — 그 큐는 손으로 자리를 정한다')

    def gap(k):   # 문장 k(0부터)와 k+1 사이의 쉼 — 앞 문장 끝 낱말 끝 ~ 뒤 문장 첫 낱말 시작 둘레에서 가장 긴 쉼의 (한가운데, 처음, 끝)
        lo, hi = (st[k][1] - 0.25) * SR, (st[k + 1][0] + 0.25) * SR
        c = [s for s in sil if s[1] > lo and s[0] < hi]
        if not c:
            sys.exit(f'{cid}: {k + 1}·{k + 2}번 문장 사이({st[k][1]:.2f}~{st[k + 1][0]:.2f}초)에 쉼이 없다')
        s = max(c, key=lambda s: s[1] - s[0])
        return (s[0] + s[1]) // 2, s[0], s[1]
    groups, g = [], []
    for i in drop:
        if g and i == g[-1] + 1:   # 이어진 문장들은 한 번에 자른다
            g.append(i)
        else:
            g = [i]; groups.append(g)
    recs, ranges = [], []
    for g in groups:
        i0, i1 = g[0] - 1, g[-1] - 1
        if i0 == 0:   # 첫 문장은 첫 소리 0.05초 앞(말머리의 숨 · 첫 소리 조각이 남지 않게)
            y0 = max(0, onset - int(0.05 * SR)); room0 = max(0, onset - MARGIN - y0)
        else:
            y0, _, q1 = gap(i0 - 1); room0 = max(0, q1 - MARGIN - y0)
        end = i1 == len(sents) - 1   # 끝 문장: 음성 끝까지 — 녹화 시계로는 그 큐 말 끝까지라 끝은 옮기지 않는다
        if end:
            y1, room1 = len(X), 0
        else:
            y1, q0, _ = gap(i1); room1 = max(0, y1 - (q0 + MARGIN))
        # 빼는 길이(녹화 시계)를 STEP 배수로 내린다 — 줄일 몫을 덜 문장 앞 쉼의 뒤쪽에, 모자라면 덜 문장 뒤 쉼의 앞쪽에 남긴다(음성 · 화면 같이)
        x0, x1 = to_take(a, y0 / SR * 1000, hs), (a['time'] + a['duration'] if end else to_take(a, y1 / SR * 1000, hs))
        r = (x1 - x0) % STEP
        need = 0 if r < 0.05 or STEP - r < 0.05 else int(round(r / 1000 * SR))
        d0 = min(need, room0); d1 = need - d0
        if d1 > room1:
            sys.exit(f'{cid}: 덜 문장 {g} 자리의 빼는 길이 {x1 - x0:.1f}ms를 0.1초 배수로 내릴 쉼이 모자람 — {r:.1f}ms를 줄여야 하는데 둘레 쉼에 남길 자리가 '
                     f'{(room0 + room1) / SR * 1000:.0f}ms뿐(말을 자르게 된다) — 그 문장은 손으로 자리를 정한다')
        y0 += d0; y1 -= d1
        ranges.append((y0, y1))
        recs.append({'from_ms': round(y0 / SR * 1000, 1), 'to_ms': round(y1 / SR * 1000, 1), 'drop': ' '.join(sents[i0:i1 + 1])})
    pieces = [X[b:c].astype(np.float64) for b, c in zip([0] + [r[1] for r in ranges], [r[0] for r in ranges] + [len(X)])]
    f = int(0.005 * SR)   # 잇는 자리마다 5ms 페이드(쉼 한가운데라 소리는 거의 없지만 바닥 잡음의 높낮이 차로 딸깍 소리가 나지 않게)
    for i, x in enumerate(pieces):
        if i > 0 and len(x) > f:
            x[:f] *= np.linspace(0, 1, f)
        if i < len(pieces) - 1 and len(x) > f:
            x[-f:] *= np.linspace(1, 0, f)
    out = np.concatenate(pieces)
    newtext = ' '.join(s for i, s in enumerate(sents, 1) if i not in drop)
    said_s = SENT.split((meta.get('before_cuts') or meta)['said'])
    if len(said_s) != len(sents):
        sys.exit(f'{cid}: said의 문장 수({len(said_s)})가 글의 문장 수({len(sents)})와 달라 said를 맞춰 덜 수 없다')
    newsaid = ' '.join(s for i, s in enumerate(said_s, 1) if i not in drop)
    hsh = lambda x: x + sum(h['ms'] for h in hs if x > h['at'])
    for r in recs:
        x0 = to_take(a, r['from_ms'], hs)
        if r['to_ms'] >= len(X) / SR * 1000 - 1:   # 끝 문장: 음성 끝까지 자르면 녹화 시계로는 그 큐 말 끝까지 — 기록도 그 길이로(encode.py가 맞대 본다)
            x1 = a['time'] + a['duration']
            r['to_ms'] = round(hsh(x1) - hsh(a['time']), 1)
            x1r = round(x1, 1); x0r = round(x1r - STEP * round((x1r - x0) / STEP), 1); moved = abs(x0r - x0)
        else:
            x1 = to_take(a, r['to_ms'], hs)
            x0r = round(x0, 1); x1r = round(x0r + STEP * round((x1 - x0r) / STEP), 1); moved = abs(x1r - x1)
        if moved > 0.5:   # 위에서 음성 자리를 STEP 배수로 내렸으니 반올림 몫만 남아야 한다
            sys.exit(f'{cid}: 빼는 자리 {x0:.1f}~{x1:.1f}ms가 0.1초 배수에서 {moved:.1f}ms 벗어남(줄이기.py 셈 결함)')
        cuts.append({'segment': seg, 'from': x0r, 'to': x1r, 'cue': cid, 'why': f"{cid} 문장 {','.join(map(str, drop))} 덜기"})
    report.append({'cue': cid, 'drop': drop, 'cut_s': round(sum(c - b for b, c in ranges) / SR, 2), 'match': round(ratio, 3)})
    if A.dry:
        continue
    keep_dir.mkdir(parents=True, exist_ok=True)
    if not meta.get('before_cuts'):
        for ext in ('.mp3', '.json'):
            shutil.copy2(AUDIO / (cid + ext), keep_dir / (cid + ext))
    before = meta.get('before_cuts') or {'text': meta['text'], 'said': meta['said'], 'duration_ms': meta['duration_ms'], 'file': (keep_dir / (cid + '.mp3')).as_posix()}
    wav = keep_dir / (cid + '_cut.wav')
    with wave.open(str(wav), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(np.clip(out, -32768, 32767).astype(np.int16).tobytes())
    subprocess.run([FF, '-v', 'error', '-y', '-i', str(wav), '-c:a', 'libmp3lame', '-b:a', '128k', '-ar', str(SR), str(AUDIO / (cid + '.mp3'))], check=True)
    got = len(pcm(AUDIO / (cid + '.mp3')))
    m2 = {k: v for k, v in meta.items() if k not in ('cuts', 'before_cuts')}
    m2.update(text=newtext, said=newsaid, duration_ms=round(got / SR * 1000), cuts=recs, before_cuts=before)
    (AUDIO / (cid + '.json')).write_bytes(json.dumps(m2, ensure_ascii=False, indent=1).encode('utf-8'))   # 줄 끝을 바꾸지 않게 바이트로(CLAUDE.md 6절)

# ── 통째로 덜 큐와 말 없는 Codex 기다림 ──
for seg, (t, end) in T.items():
    acts = sorted([a for a in t['actions'] if a['time'] < end], key=lambda a: a['time'])
    kept = [a for a in acts if a['id'] not in whole]
    gone = [a for a in acts if a['id'] in whole]
    if not gone and not (t.get('result') or {}).get('codexMs'):
        continue
    mot = t['motions']
    def off_motion(x, later):   # 경계가 화살표 이동에 걸리면 이동 밖으로(later면 끝 뒤로, 아니면 시작 앞으로)
        for m in mot:
            if m['start'] < x < m['end']:
                return m['end'] if later else m['start']
        return x
    waits = []
    if (t.get('result') or {}).get('codexMs'):
        pts = [(None, a['time'], a['time'] + a['duration']) for a in kept]
        edges = [(e, (pts[i + 1][1] if i + 1 < len(pts) else end)) for i, (_, _, e) in enumerate(pts)]
        if pts:
            edges = [(0, pts[0][1])] + edges
        for s0, s1 in edges:
            if s1 - s0 > (A.keep_s + 3) * 1000:
                waits.append((s0, s1))
    in_wait = lambda a: any(s0 <= a['time'] and a['time'] + a['duration'] <= s1 for s0, s1 in waits)
    for a in gone:
        if in_wait(a):
            cuts.append({'segment': seg, 'from': a['time'], 'to': a['time'] + a['duration'], 'why': f"{a['id']} 덜기(기다림 사이의 말 — 말만)"})
        else:
            nxt = next((k['time'] for k in kept if k['time'] > a['time']), end)
            cuts.append({'segment': seg, 'from': a['time'], 'to': nxt, 'why': f"{a['id']} 덜기"})
    for s0, s1 in waits:
        spoken = sum(a['duration'] for a in gone if s0 <= a['time'] and a['time'] + a['duration'] <= s1)
        excess = (s1 - s0 - spoken) - A.keep_s * 1000
        if excess < 2000:
            continue
        last_gone = max([a['time'] + a['duration'] for a in gone if s0 <= a['time'] and a['time'] + a['duration'] <= s1], default=s0)
        w1 = off_motion(s1 - A.tail_s * 1000, False)
        w0 = off_motion(max(w1 - excess, last_gone + 300, s0 + 1000), True)
        if w1 - w0 >= 2000:
            cuts.append({'segment': seg, 'from': round(w0, 1), 'to': round(w1, 1), 'wait': True, 'why': f'말 없는 Codex 기다림 {round((s1 - s0 - spoken) / 1000, 1)}초 → {A.keep_s:.0f}초쯤 남김'})
# 같은 take의 이웃한 통째 덜기는 하나로 잇는다(앞 빼기 끝 = 뒤 빼기 처음)
cuts.sort(key=lambda c: (takes.index(next(s for s in takes if s.split(':')[0] == c['segment'])), c['from']))
merged = []
for c in cuts:
    p = merged[-1] if merged else None
    if p and p['segment'] == c['segment'] and c['from'] <= p['to'] + 0.5 and not p.get('cue') and not c.get('cue'):
        p['to'] = max(p['to'], c['to']); p['why'] += ' · ' + c['why']
    else:
        merged.append(dict(c))
# 통째 덜기 · 말 없는 기다림 빼기의 길이를 STEP 배수로 내린다 — 빼는 끝을 당겨(화살표 이동에 걸리면 처음을 밀어) 화면만 조금 더 남긴다(말은 없다). 문장 덜기는 위에서 음성과 함께 맞췄다
for c in merged:
    if c.get('cue'):
        continue
    mot = T[c['segment']][0]['motions']
    inmove = lambda x: any(m['start'] < x < m['end'] for m in mot)
    r = (c['to'] - c['from']) % STEP
    if 0.05 <= r <= STEP - 0.05:
        if not inmove(c['to'] - r):
            c['to'] -= r
        elif not inmove(c['from'] + r):
            c['from'] += r
        else:
            sys.exit(f"{c['segment']} {c['from']:.0f}~{c['to']:.0f}ms: 빼는 길이를 0.1초 배수로 내리면 양 끝이 화살표 이동에 걸린다 — {c['why']}")
    c['from'] = round(c['from'], 1); c['to'] = round(c['from'] + STEP * round((c['to'] - c['from']) / STEP), 1)
Path(A.out).write_bytes(json.dumps(merged, ensure_ascii=False, indent=1).encode('utf-8'))
saved = sum(c['to'] - c['from'] for c in merged) / 60000
print(json.dumps({'cuts': len(merged), 'saved_min': round(saved, 2), 'sentence_cues': report}, ensure_ascii=False, indent=1))
# 자른 음성을 다시 받아 적어 새 글과 견준다(남길 말이 잘려 나가거나 덜 말이 남은 것을 잡는다)
if part and not A.dry:
    back = transcribe([AUDIO / (cid + '.mp3') for cid in part])
    bad = []
    for cid in part:
        hyp = ''.join(bare(w) for w, _, _ in back[str(AUDIO / (cid + '.mp3'))])
        ref = bare(newcues[cid])
        r = difflib.SequenceMatcher(None, ref, hyp, autojunk=False).ratio()
        if r < 0.85:
            bad.append(f'{cid} 같음 {r:.2f}')
    print('자른 음성 다시 받아쓰기:', '모두 새 글과 맞음' if not bad else '다름 — ' + ' · '.join(bad))
    if bad:
        sys.exit(1)
