"""산 실습 음성의 맨 끝에 새어 든 「다음 말의 첫소리」를 걷어 낸다. 음성을 다시 사지 않는다.
왜: ElevenLabs는 next_text(뒤 글)를 함께 받으면 그 큐를 다 읽고 조용해진 뒤, 뒤 글의 첫소리를 0.01 ~ 0.2초 내다가 끊은 채로 줄 때가 있다. 글자 시각의 끝은 파일 끝까지라
  합치는 도구가 이것을 말의 일부로 알고 그대로 얹어, 영상에서 말이 끝난 뒤 「ㄱ」 같은 토막 소리가 들린다(2026-12-17 2회차 — 목소리 1PdAO…로 산 실습 337큐 가운데 185큐.
  이론 새 70구획은 0, 옛 목소리로 낸 판은 드묾).
언제: voice.py가 큐를 사자마자 부른다(고침). 이 도구가 생기기 전에 산 폴더는 아래 명령으로 한 번 돌린다.
명령: FFMPEG=<ffmpeg> <py> 끝소리.py <음성 폴더 …> [--큐 <큐 파일.json>] [--시험]     # --시험: 고치지 않고 걸린 큐만 찍는다. --큐: 그 큐 파일에 있는 id만 본다
      <py> 끝소리.py --자가시험                                                     # 만든 소리로 판정과 자르기를 시험한다(돈 · 네트워크 없음, ffmpeg만)
찾기: 파일의 마지막 소리 앞에 조용한 틈(−50 dBFS 아래로 0.12초 넘게)이 있고, 그 소리가 0.25초 이하이며, 마지막 말 글자의 시각이 그 소리보다 0.15초 넘게 앞설 때만
  새어 든 소리로 본다(진짜 말끝이면 마지막 글자가 그 소리 안에 있다. 184큐를 재니 틈은 모두 0.22초, 마지막 글자와는 0.31초 넘게 떨어져 있었다). 이 목소리의 글자 시각은 실제 소리보다 0.1 ~ 0.2초 늦게 적힐 때가 많아 글자 자리만으로는 가르지 않는다.
  마지막 글자 둘레(앞 0.5초)에 소리가 하나도 없으면 글자 시각이 실제 말과 어긋난 것이니 자르지 않고 「글자시각어긋남」으로 알린다 — 그 큐는 들어 보고 다시 산다.
자르기: mp3를 다시 인코딩하지 않고 조용한 틈 안에서 프레임째(26ms) 던다. 남은 소리는 앞 판과 표본까지 같다. <큐 id>.json의 duration_ms와 글자 시각의 끝을 새 길이에 맞추고,
  "끝소리": {"앞_길이_ms", "새어든_시작_ms"}를 남긴다(있으면 이미 고친 것이지만, 다시 돌려도 해가 없다)."""
import json, os, struct, subprocess, sys
from pathlib import Path
import numpy as np

SR, STEP = 44100, 441          # 10ms 칸
QUIET, GAP, LONGEST, AHEAD = -50.0, 12, 25, 15


class 어긋남(RuntimeError):
    """마지막 글자 둘레에 소리가 없다 — 자르면 말끝이 잘릴 수 있다."""


def _풀기(mp3, ff):
    return np.frombuffer(subprocess.check_output([ff, '-v', 'error', '-i', str(mp3), '-f', 's16le', '-ac', '1', '-ar', str(SR), '-']), np.int16)


def _세기(x):
    n = len(x) // STEP; y = x[:n * STEP].astype(float).reshape(n, STEP)
    return 20 * np.log10((np.sqrt((y ** 2).mean(axis=1)) + 1e-3) / 32768)


def 찾기(x, al):
    """(말 끝 초, 새어 든 소리 시작 초) 또는 None. x는 44.1kHz 한 줄 소리, al은 받은 글자 시각."""
    ch = al['characters']; i = len(ch) - 1
    while i > 0 and not ch[i].isalnum(): i -= 1
    db = _세기(x); n = len(db); a = min(int(al['character_start_times_seconds'][i] * 100), n)
    last = n
    while last > 0 and db[last - 1] < QUIET: last -= 1   # 마지막 소리의 끝
    j = last; run = 0
    while j > 0 and run < GAP:
        j -= 1; run = run + 1 if db[j] < QUIET else 0
    if run < GAP: return None
    stub = j + GAP; k = j
    while k > 0 and db[k - 1] < QUIET: k -= 1
    if last - stub > LONGEST or stub - a < AHEAD: return None
    if not (db[max(0, a - 50):k] >= QUIET).any(): raise 어긋남(f'마지막 글자 「{ch[i]}」 둘레({a / 100:.2f}초)에 소리가 없다')
    return k / 100, stub / 100


BITRATE = (0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320)


def _프레임(b):
    """MPEG-1 Layer III 44.1kHz 프레임의 (시작, 끝) — 그 밖의 꼴이면 멈춘다."""
    p = 0
    if b[:3] == b'ID3': p = 10 + ((b[6] & 127) << 21 | (b[7] & 127) << 14 | (b[8] & 127) << 7 | b[9] & 127)
    out = []
    while p + 4 <= len(b):
        h = struct.unpack('>I', b[p:p + 4])[0]
        if h >> 21 != 0x7FF or (h >> 17) & 15 != 0b1101 or (h >> 10) & 3: raise ValueError(f'mp3 프레임 꼴이 아니다({p}바이트)')
        size = 144000 * BITRATE[(h >> 12) & 15] // SR + ((h >> 9) & 1)
        out.append((p, min(p + size, len(b)))); p += size
    return out


def _던판(b, sec):
    """b의 앞 sec초까지만 남긴 mp3 바이트. 첫 프레임이 길이를 적은 머리(Info · Xing)이면 소리가 아니므로 셈에서 빼고, 그 프레임 수 · 바이트 수 · 끝 여백을 새 길이로 고쳐 적는다."""
    fr = _프레임(b); p = max(b.find(t, fr[0][0], fr[0][1]) for t in (b'Info', b'Xing')); head = p >= 0
    skip = 0
    if head:
        flags = struct.unpack('>I', b[p + 4:p + 8])[0]; q = p + 8 + 4 * bool(flags & 1) + 4 * bool(flags & 2) + 100 * bool(flags & 4) + 4 * bool(flags & 8)   # q = 인코더 이름 자리
        delay = (b[q + 21] << 4 | b[q + 22] >> 4) if q + 24 <= fr[0][1] else 0; skip = delay + 529 if delay else 0   # 푸는 쪽이 앞에서 버리는 표본
    n = min(int((sec * SR + skip) / 1152), len(fr) - head); new = bytearray(b[:fr[head + n - 1][1]])
    if head:
        if flags & 1: new[p + 8:p + 12] = struct.pack('>I', n)
        if flags & 2: new[p + 8 + 4 * bool(flags & 1):p + 12 + 4 * bool(flags & 1)] = struct.pack('>I', len(new) - fr[0][0])
        if delay: new[q + 22] &= 0xF0; new[q + 23] = 0
    return bytes(new), (n * 1152 - skip) / SR


def 고침(mp3, meta, ff, write=True):
    """새어 든 소리가 있으면 걷어 내고 던 ms를, 없으면 0을 돌려준다. write=False면 재기만 한다."""
    mp3, meta = Path(mp3), Path(meta); m = json.loads(meta.read_text(encoding='utf-8')); al = m.get('alignment')
    if not al: return 0
    x = _풀기(mp3, ff); hit = 찾기(x, al)
    if not hit: return 0
    end, stub = hit; was = round(len(x) / SR * 1000); new, left = _던판(mp3.read_bytes(), max(end + 0.05, stub - 0.03))
    if not write: return was - round(left * 1000)
    tmp = mp3.with_suffix('.끝소리.mp3'); tmp.write_bytes(new); y = _풀기(tmp, ff); same = len(y) - 1152
    if len(y) > len(x) or abs(len(y) / SR - left) > 0.03 or not np.array_equal(x[:same], y[:same]) or not end <= len(y) / SR < stub:
        tmp.unlink(); raise RuntimeError(f'{mp3.name}: 자른 소리가 앞 판과 다르거나 새어 든 소리가 남았다 — 고치지 않았다')
    dur = len(y) / SR
    for k in ('character_start_times_seconds', 'character_end_times_seconds'): al[k] = [min(t, round(dur, 3)) for t in al[k]]
    m['duration_ms'] = round(dur * 1000); m['끝소리'] = {'앞_길이_ms': was, '새어든_시작_ms': round(stub * 1000)}
    os.replace(tmp, mp3); meta.write_text(json.dumps(m, ensure_ascii=False), encoding='utf-8')
    return was - m['duration_ms']


def _자가시험(ff):
    import tempfile
    def 소리(parts):
        out = []
        for sec, amp in parts:
            t = np.arange(int(sec * SR)) / SR; out.append(amp * np.sin(2 * np.pi * 220 * t) if amp else np.random.default_rng(1).normal(0, 4, len(t)))
        return np.concatenate(out).astype(np.int16)
    def al(*ts): return {'characters': list('말요.')[:len(ts)], 'character_start_times_seconds': list(ts), 'character_end_times_seconds': list(ts[1:]) + [9.0]}
    말 = (1.0, 8000)
    # 꼬리가 0보다 크면 그만큼을 프레임째 잘라, 받은 음성처럼 소리가 난 채로 끊기게 한다(인코더는 끝에 조용한 자리를 붙인다)
    cases = [('새어 든 소리', [말, (0.5, 0), (0.4, 6000)], al(0.2, 0.8, 1.0), True, 1.6),
             ('작고 짧은 새어 든 소리', [말, (0.3, 0), (0.4, 300)], al(0.2, 0.8, 1.0), True, 1.36),
             ('글자 시각이 0.2초 늦음', [말, (0.5, 0), (0.4, 6000)], al(0.2, 1.15, 1.3), True, 1.6),
             ('조용히 끝남', [말, (0.5, 0)], al(0.2, 0.8, 1.0), False, 0),
             ('틈 없이 끝까지 말', [(1.4, 8000)], al(0.2, 0.8, 1.0), False, 1.0),
             ('뒤 소리가 길다(말일 수 있음)', [말, (0.3, 0), (0.8, 6000)], al(0.2, 0.8, 1.0), False, 1.9),
             ('마지막 글자가 뒤 소리 안에 있음(진짜 말끝)', [말, (0.3, 0), (0.4, 6000)], al(0.2, 1.3, 1.45), False, 1.48),
             ('뒤 소리가 잦아들며 끝남', [말, (0.3, 0), (0.1, 6000), (0.2, 0)], al(0.2, 0.8, 1.0), True, 0),
             ('말 사이 짧은 틈', [말, (0.06, 0), (0.15, 6000), (0.2, 0)], al(0.2, 0.6, 1.2), False, 0),
             ('마지막 글자 둘레에 소리가 없음', [말, (1.5, 0), (0.4, 6000)], al(0.2, 2.0, 2.2), 어긋남, 2.6)]
    bad = 0
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        for n, (머리, (name, parts, a, want, 끊음)) in enumerate((h, c) for h in '01' for c in cases):   # 길이를 적은 머리 프레임이 없는 mp3와 있는 mp3(받은 음성은 있다)
            a = json.loads(json.dumps(a))
            mp3, meta = d / f'c{n}.mp3', d / f'c{n}.json'; x = 소리(parts)
            subprocess.run([ff, '-y', '-v', 'error', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'libmp3lame', '-b:a', '128k', '-write_xing', 머리, '-id3v2_version', '4' if 머리 == '1' else '0', str(mp3)], input=x.tobytes(), check=True)
            if 끊음: raw = mp3.read_bytes(); mp3.write_bytes(raw[:_프레임(raw)[int(끊음 * SR / 1152)][1]])
            t = len(_풀기(mp3, ff)) / SR; a['character_end_times_seconds'][-1] = t
            meta.write_text(json.dumps({'id': name, 'duration_ms': round(t * 1000), 'alignment': a}, ensure_ascii=False), encoding='utf-8'); before = mp3.read_bytes()
            try:
                got = 고침(mp3, meta, ff); m = json.loads(meta.read_text(encoding='utf-8')); y = len(_풀기(mp3, ff)) / SR
                ok = (got > 0) == want and abs(m['duration_ms'] / 1000 - y) < 0.002 and m['alignment']['character_end_times_seconds'][-1] <= y + 0.001 and (want or mp3.read_bytes() == before) and 고침(mp3, meta, ff) == 0 and (not want or y >= 1.04)
            except 어긋남: ok, got = want is 어긋남 and mp3.read_bytes() == before, '알림'
            bad += not ok; print('통과' if ok else '실패', f'머리 {머리}', name, got)
    print(f'통과 {2 * len(cases) - bad} / {2 * len(cases)}'); return 1 if bad else 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); args = sys.argv[1:]; ff = os.environ.get('FFMPEG') or 'ffmpeg'
    if args == ['--자가시험']: sys.exit(_자가시험(ff))
    dry = '--시험' in args; args = [a for a in args if a != '--시험']; ids = None
    if '--큐' in args:
        i = args.index('--큐'); ids = {c['id'] for c in json.loads(Path(args[i + 1]).read_text(encoding='utf-8'))['cues']}; del args[i:i + 2]
    if not args or [a for a in args if a.startswith('--')]: sys.exit(__doc__)
    off = 0
    for d in map(Path, args):
        if not d.is_dir(): sys.exit(f'{d}: 음성 폴더가 없다')
        seen, cut = 0, []
        for meta in sorted(d.glob('*.json')):
            mp3 = meta.with_suffix('.mp3')
            if (ids is not None and meta.stem not in ids) or not mp3.exists(): continue
            seen += 1
            try: ms = 고침(mp3, meta, ff, write=not dry)
            except 어긋남 as e: off += 1; print(f'  글자시각어긋남 {meta.stem}: {e} — 자르지 않았다. 들어 보고 다시 산다'); continue
            if ms: cut.append(f'{meta.stem}({ms})')
        print(f'{d}: 본 큐 {seen} · {"걸린" if dry else "걷어 낸"} 큐 {len(cut)}' + (f' — {" ".join(cut)}' if cut else ''))
    sys.exit(1 if off else 0)
