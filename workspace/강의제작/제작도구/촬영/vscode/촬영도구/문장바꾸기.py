"""긴 큐 안의 한 문장만 새 음성으로 바꿔 끼운다(말만 고침 — 바꾼 문장만 사서 원래 음성의 그 자리에).
언제: 찍어 둔 실습 영상의 말 몇 문장을 고칠 때 · 큐 전체를 다시 사지 않고 바뀐 문장만 산 뒤 · 합성 전에(06-2 · 07 화면 대조 고침에서 썼다).
바꿀 문장이 시작하던 시각에 새 문장을 두고, 뒤에 남기는 말은 원래 시각에 그대로 둔다(이미 찍은 강조 · 조작과 어긋나지 않게).
문장 경계는 원래 음성의 쉼(-40 dBFS 아래 0.15초 넘게)에서 고른다 — 글자 차례로 어림한 자리 ±1.5초 안에서 가장 긴 쉼. 큐 첫 문장이면 말머리부터 바꾼다.
새 문장이 원래보다 길어 다음 말과 겹치면 encode.py의 HOLDS로 그 자리 화면을 멈춰 늘린다(촬영준비 길 7). 문장을 덜기만 할 때는 줄이기.py를 쓴다.
사용: python 문장바꾸기.py <음성 폴더> <새 음성 폴더> <큐 파일> <보관 폴더> <ffmpeg> <일감.json>
일감.json = [{"cue", "old"(음성 기록 said 꼴의 옛 문장), "new"(새 음성 id), "to_end": false, "early": 0}]
- 쉼 늘리기(새로 사지 않음): {"cue", "after"(said 꼴의 앞 문장), "pause_ms", "why"} — 그 문장 뒤 쉼 한가운데에 조용함을 넣어, 조작이 말보다 늦게 끝나는 자리에서
  화면이 따라올 틈을 준다. 그 뒤 말이 pause_ms만큼 늦어지므로, 그 큐 안의 뒤 조작은 encode.py HOLDS(같은 ms, 그 조작 직전의 멈춘 화면)로 다시 맞춘다.
- 덜기 기록이 있는 큐(줄이기.py가 문장을 덜어 낸 큐 — 음성 기록의 cuts · before_cuts, encode.py가 빼기 · 멈춤과 맞대 본다)는 두 갈래 모두 그 기록을 함께 맞춘다.
  고친 자리 뒤의 자른 자리(cuts의 from_ms · to_ms — 자르기 전 음성의 ms)는 뒤 말이 밀린 만큼 옮기고(보고 cuts_shift_ms), 자르기 전 길이(before_cuts.duration_ms)는
  이 큐 음성 길이가 바뀐 만큼 바꾸고, 문장을 바꾸면 자르기 전 글 · said의 옛 문장을 새 문장으로 바꾼다. 그래서 밀림을 멈춰 맞추는 HOLDS의 at은 큐 머리 +
  shift_at_before_cuts_s(자르기 전 음성에서 밀림이 시작하는 시각 — 앞에 자른 자리가 있으면 kept_from_s와 다르다. 큐 안 앞쪽 멈춤은 그 ms를 뺀다)다. 덜어 낸 자리가
  바꿀 자리 안에 들거나, 옛 문장이 자르기 전 글 · said에 한 번이 아니거나, 맞춘 글에서 덜어 낸 문장을 빼면 큐 파일 글과 다르면 그 큐 id를 대며 멈춘다.
  before_cuts.file(덜기 전 원래 음성)에는 고친 말이 없으므로, 고친 뒤 그 큐를 다시 덜려면 줄이기.py가 멈추는 대로 원래 음성에 다시 끼운 뒤 던다.
- 두 갈래 모두 길어진 음성이 다음 말 자리를 넘으면 멈춘다(allow_s로 HOLDS가 만든 자리를 준다). dry: true면 파일을 바꾸지 않고 보고만 낸다."""
import json, subprocess, sys, shutil, wave
from pathlib import Path
import numpy as np

AUD, NEW, CUES, KEEP, FF, JOBS = map(Path, sys.argv[1:7])
SR = 44100
cue = {c['id']: c['text'] for c in json.loads(CUES.read_text(encoding='utf-8'))['cues']}
jobs = json.loads(JOBS.read_text(encoding='utf-8'))
norm = lambda s: ' '.join(s.split())


def pcm(p):
    b = subprocess.check_output([str(FF), '-v', 'error', '-i', str(p), '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'])
    return np.frombuffer(b, dtype=np.int16).astype(np.int32)


def db_windows(x):
    win = SR // 100
    n = len(x) // win
    rms = np.sqrt((x[:n * win].astype(np.float64).reshape(n, win) ** 2).mean(axis=1)) / 32768
    return 20 * np.log10(np.maximum(rms, 1e-9)), win


def silences(x, thr_db=-40, min_s=0.15):
    db, win = db_windows(x)
    quiet = db < thr_db
    out, i, n = [], 0, len(db)
    while i < n:
        if quiet[i]:
            j = i
            while j < n and quiet[j]:
                j += 1
            if (j - i) * win >= min_s * SR:
                out.append((i * win, j * win))
            i = j
        else:
            i += 1
    return out


def trim(x, thr_db=-40):
    db, win = db_windows(x)
    loud = np.where(db >= thr_db)[0]
    a, b = max(0, loud[0] * win - win * 3), min(len(x), (loud[-1] + 1) * win + win * 3)
    return x[a:b]


def cap_pauses(x, cap=0.45):
    out, last = [], 0
    for a, b in silences(x, min_s=cap):
        keep = int(cap * SR)
        out += [x[last:a + keep // 2], x[b - keep // 2:b]]
        last = b
    out.append(x[last:])
    return np.concatenate(out)


def near(sil, est):
    win = [s for s in sil if abs((s[0] + s[1]) / 2 - est) <= 1.5 * SR]
    return max(win, key=lambda s: s[1] - s[0]) if win else min(sil, key=lambda s: abs((s[0] + s[1]) / 2 - est))


report = []
KEEP.mkdir(parents=True, exist_ok=True)


def widen(j, meta, A):
    """쉼 늘리기: 문장 after 뒤의 쉼 한가운데에 pause_ms만큼 조용함을 넣는다(새로 사지 않는다). 그 뒤의 말은 pause_ms만큼 늦어진다."""
    cid, after, said_old = j['cue'], j['after'], meta['said']
    if said_old.count(after) != 1:
        raise SystemExit(f'{cid}: 앞 문장 「{after}」이 음성 기록 said에 한 번이 아니다')
    i1 = said_old.index(after) + len(after)
    if i1 >= len(said_old.rstrip()):
        raise SystemExit(f'{cid}: 「{after}」가 큐의 끝 문장이다 — 큐 사이 쉼은 녹화 제어 gap이나 HOLDS로 늘린다')
    s = near([s for s in silences(A) if s[0] > 0 and s[1] < len(A) - SR // 5], len(A) * i1 / len(said_old))
    pos, pad = (s[0] + s[1]) // 2, round(j['pause_ms'] * SR / 1000)
    out = np.concatenate([A[:pos], np.zeros(pad, dtype=np.int32), A[pos:]])
    r = {'cue': cid, 'old_s': round(len(A) / SR, 3), 'new_s': round(len(out) / SR, 3), 'pause_at_s': round(pos / SR, 3),
         'boundary': [round(s[0] / SR, 2), round(s[1] / SR, 2)], 'pause_ms': j['pause_ms']}
    return out, r, said_old, 0, {'from_s': round(pos / SR, 3), 'pause_ms': j['pause_ms'], 'note': j.get('why') or '쉼 늘리기(문장바꾸기.py)'}, (pos, pos, pad), None


def replace(j, meta, A):
    """문장 바꾸기: 옛 문장 old 자리에 새 음성 new를 끼운다(뒤에 남기는 말은 원래 시각 그대로)."""
    cid, old, nid, to_end, early = j['cue'], j['old'], j['new'], j.get('to_end', False), j.get('early', 0)
    said_old = meta['said']
    if said_old.count(old) != 1:
        raise SystemExit(f'{cid}: 옛 문장 「{old}」이 음성 기록 said에 한 번이 아니다')
    N = cap_pauses(trim(pcm(NEW / (nid + '.mp3'))))
    nmeta = json.loads((NEW / (nid + '.json')).read_text(encoding='utf-8'))
    sil = silences(A)
    i0 = said_old.index(old)
    if i0 == 0:   # 큐 첫 문장 — 말머리(첫 소리)부터 바꾼다
        db, win = db_windows(A)
        start = int(np.where(db >= -40)[0][0] * win)
        s0 = (0, start)
    else:
        s0 = near([s for s in sil if s[1] < len(A) - SR // 5], len(A) * i0 / len(said_old))
        start = s0[1]
    old_start = start
    if i0 > 0:
        start = max(s0[0] + int(0.45 * SR), start - int(early * SR))
    if to_end:
        tail_sil = len(A) - (old_start + len(trim(A[old_start:])))
        out = np.concatenate([A[:start], N, np.zeros(max(0, tail_sil), dtype=np.int32)])
        kept, shift, edit = None, 0, (start, len(A) + 1, 0)   # 끝까지 바꾼다 — 음성 끝(끝 문장을 덜어 낸 자리)까지 바뀐 자리다
    else:
        s1 = near([s for s in sil if s[0] > old_start], len(A) * (i0 + len(old)) / len(said_old))
        nxt = s1[1]
        gap = nxt - start - len(N)
        minimum = int(0.30 * SR)
        shift = max(0, minimum - gap)
        out = np.concatenate([A[:start], N, np.zeros(max(gap, minimum), dtype=np.int32), A[nxt:]])
        kept, edit = round(nxt / SR, 3), (start, nxt, shift)
    tail_cut = 0
    if len(out) > len(A) and not j.get('allow_s'):   # 길어진 만큼 끝의 조용한 꼬리를 줄인다(0.05초는 남긴다) — 말 자체는 자르지 않는다
        db, win = db_windows(out)
        last_loud = (int(np.where(db >= -40)[0][-1]) + 1) * win
        tail_cut = max(0, min(len(out) - len(A), len(out) - last_loud - int(0.05 * SR)))
        out = out[:len(out) - tail_cut]
    r = {'cue': cid, 'old_s': round(len(A) / SR, 3), 'new_s': round(len(out) / SR, 3), 'tail_cut_ms': round(tail_cut / SR * 1000), 'start_s': round(start / SR, 3),
         'boundary0': [round(s0[0] / SR, 2), round(s0[1] / SR, 2)], 'old_sentence_s': None if to_end else round((s1[0] - old_start) / SR, 3),
         'new_sentence_s': round(len(N) / SR, 3), 'kept_from_s': kept, 'kept_shift_ms': round(shift / SR * 1000)}
    return (out, r, said_old.replace(old, nmeta['said']), nmeta['credits'], {'from_s': round(start / SR, 3), 'new': nid, 'note': '말만 고침 — 바꾼 문장만 새로 사 원래 음성의 그 자리에 끼움(문장바꾸기.py)'},
            edit, (old, nmeta['said'], nmeta['text']))


def recut(cid, meta, A, out, edit, swap, r):
    """덜기 기록 맞추기(머리말) — 덜기 기록이 없는 큐면 None. edit = (a, b, d): 지금 음성 A의 [0, a)는 제자리, [b, 끝)은 d샘플 뒤로 가고(새 음성 끝을 넘지 않는다),
    그 사이는 바뀐 자리다. swap = (said 꼴 옛 문장, 새 said, 새 글) 또는 None. 돌려주는 cuts · before_cuts의 자르기 전 길이는 음성을 쓴 뒤 맞춘다."""
    if not meta.get('cuts'):
        return None
    if not meta.get('before_cuts'):
        raise SystemExit(f'{cid}: 음성 기록에 cuts는 있는데 before_cuts가 없다 — 줄이기.py가 남긴 덜기 기록이 아니다')
    a, b, d = edit
    cuts, shifts, gone, gone_a = [], [], 0, 0
    for c in sorted(meta['cuts'], key=lambda c: c['from_ms']):
        at = round(c['from_ms'] * SR / 1000) - gone   # 이 자른 자리가 지금 음성에서 이어 붙은 곳
        gone += round((c['to_ms'] - c['from_ms']) * SR / 1000)
        if a < at < b:
            raise SystemExit(f"{cid}: 덜어 낸 「{c['drop'][:40]}」의 자른 자리(지금 음성 {at / SR:.2f}초)가 바꿀 자리 {a / SR:.2f} ~ {min(b, len(A)) / SR:.2f}초 안에 든다"
                             ' — 덜기 기록을 맞출 수 없다. 덜기 전 원래 음성에 바꿔 끼운 뒤 줄이기.py로 다시 던다')
        if at <= a:
            gone_a = gone
        ms = 0 if at <= a else round((min(at + d, len(out)) - at) / SR * 1000)   # 밀린 ms — HOLDS의 ms(보고 kept_shift_ms · pause_ms)와 같은 반올림
        shifts.append(ms)
        cuts.append(dict(c, from_ms=c['from_ms'] + ms, to_ms=c['to_ms'] + ms))
    before = dict(meta['before_cuts'])
    if swap:
        old, said, text = swap
        for k, v in (('text', text), ('said', said)):
            if before[k].count(old) != 1:
                raise SystemExit(f'{cid}: 옛 문장 「{old}」(said 꼴)이 자르기 전 기록 before_cuts.{k}에 한 번이 아니다 — 덜기 기록을 맞출 수 없다')
            before[k] = before[k].replace(old, v)
    left = before['text']
    for c in cuts:   # encode.py가 보는 것: 자르기 전 글에서 덜어 낸 문장을 빼면 큐 파일 글이다
        if left.count(c['drop']) != 1:
            raise SystemExit(f"{cid}: 덜어 낸 문장 「{c['drop'][:40]}」이 맞춘 자르기 전 글에 한 번이 아니다")
        left = left.replace(c['drop'], '', 1)
    if norm(left) != norm(cue[cid]):
        raise SystemExit(f'{cid}: 맞춘 자르기 전 글에서 덜어 낸 문장을 빼면 큐 파일 글과 다르다 — 큐 파일 · 일감의 old · 새 음성 글을 맞춘다')
    r['cuts_shift_ms'] = shifts
    if d:
        r['shift_at_before_cuts_s'] = round((b + gone_a) / SR, 3)
    return {'cuts': cuts, 'before_cuts': before}


for j in jobs:
    cid = j['cue']
    meta = json.loads((AUD / (cid + '.json')).read_text(encoding='utf-8'))
    A = pcm(AUD / (cid + '.mp3'))
    if 'pause_ms' in j:
        out, r, said_new, add_credits, entry, edit, swap = widen(j, meta, A)
    else:
        out, r, said_new, add_credits, entry, edit, swap = replace(j, meta, A)
    rec = recut(cid, meta, A, out, edit, swap, r)
    report.append(r)
    if len(out) > len(A) + max(SR // 10, int(j.get('allow_s', 0) * SR)):   # allow_s = 다음 말 0.3초 전까지 남은 자리(합성 도구 encode.py와 같은 기준) — 모자라면 HOLDS로 화면을 멈춰 자리를 만든다
        raise SystemExit(f'{cid}: 새 음성이 원래보다 0.1초 넘게 김 — {len(out) / SR:.2f}s > {len(A) / SR:.2f}s ({json.dumps(r, ensure_ascii=False)})')
    if j.get('dry'):
        continue
    for ext in ('.mp3', '.json'):
        if not (KEEP / (cid + ext)).exists():
            shutil.copy2(AUD / (cid + ext), KEEP / (cid + ext))
    wav = KEEP / (cid + '_new.wav')
    with wave.open(str(wav), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(np.clip(out, -32768, 32767).astype(np.int16).tobytes())
    subprocess.run([str(FF), '-v', 'error', '-y', '-i', str(wav), '-c:a', 'libmp3lame', '-b:a', '128k', '-ar', str(SR), str(AUD / (cid + '.mp3'))], check=True)
    got = len(pcm(AUD / (cid + '.mp3')))
    old_ms = meta['duration_ms']
    meta.update(text=cue[cid], said=said_new, duration_ms=round(got / SR * 1000), credits=meta.get('credits', 0) + add_credits,
                spliced=(meta.get('spliced') if isinstance(meta.get('spliced'), list) else ([meta['spliced']] if meta.get('spliced') else [])) + [entry])
    if rec:   # 자르기 전 길이도 이 큐 음성 길이가 바뀐 만큼 — encode.py가 「자르기 전 길이 − 자른 길이」를 이 음성 길이와 견준다
        rec['before_cuts']['duration_ms'] += meta['duration_ms'] - old_ms
        meta.update(rec)
    assert meta['text'] == cue[cid], (cid, '큐 파일 글과 다름')
    (AUD / (cid + '.json')).write_bytes(json.dumps(meta, ensure_ascii=False, indent=1).encode('utf-8'))   # 줄 끝을 바꾸지 않게 바이트로 쓴다(CLAUDE.md 6절)
print(json.dumps(report, ensure_ascii=False, indent=1))
