"""이미 낸 도구 실습 영상의 말이 거의 다 바뀌었을 때, 다시 찍지 않고 화면을 새 말에 맞춘다(몇 큐만 바뀌었으면 쉼넣기.py).
움직이는 프레임(커서 · 입력 · 화면 넘어감)은 모두 그대로 두고, 화면이 가만히 선 프레임만 늘이거나 덜어서 새 말의 그 구절이 나올 때 그 화면 일이 일어나게 한다.
쉼넣기.py는 옛 말 자리에 새 말을 끼우므로 큐가 거의 다 바뀌면 큐마다 어긋난다 — 여기서는 옛 말을 버리고 화면 일과 새 말만으로 시간을 새로 짠다(통합반 1회차 실습 네 편, 2026-12-17).

명령(저장소 루트에서, ffmpeg는 PATH나 환경변수 FFMPEG):
  <py> 다시맞춤.py 만들기 <설정.json> <출력.mp4> [--셈만] [--어림] [--소리만 <구운 영상.mp4>]     # 한 번 인코딩. --소리만: 화면 시각이 같은 구운 영상의 화면을 그대로 옮기고 소리만 새로 얹는다(다르면 멈춘다) · --셈만: 굽지 않고 보고만 · --어림: 사지 않은 음성은 글자 수로 어림(소리 없음, 굽지 않음)
  <py> 다시맞춤.py 보기 <설정.json> <출력.mp4> <판 폴더> [--일 | --문장만] [--큐 a~b|id,…] [--열 6] [--폭 420] [--판 36]
       # 그 말을 할 때 보일 화면을 판으로 모은다. 출력 mp4가 있으면 그 영상에서, 없으면 --셈만의 시각표로 바탕 영상에서 뽑는다 — 굽기 전에 먼저 본다
       # --일: 화면 일마다 그 구절 0.5초 뒤 · --문장만: 일이 없는 문장(앞 말의 강조가 남았는지) · 없으면 문장마다
  <py> 다시맞춤.py 변화 <영상.mp4> <출력.npz>                       # 프레임마다 바뀐 크기(설정의 「변화」)
음성은 먼저 `voice.py <큐.json> --음성 <그 도구의 음성 폴더> --큐 <id,…>`로 산다(사는 때는 일하는방식 6).

차례: 설정 짓기 → 만들기 --셈만 → 보기로 어긋난 구절 고치기 → 굽기 → 보기 --문장만 · verify.py. 한 문장만 다시 고칠 때는 설정의 그 큐 「글」을 바꾸고 음성을 사서 다시 굽는다(「구절」이 남아 있으면 자리는 저절로 찾는다).

설정.json — 경로는 저장소 루트 기준(절대 경로도 된다)
 {"바탕": mp4, "변화": npz(없으면 바탕에서 재어 만든다), "음성": 폴더, "크기": LUFS(바탕에서 잰 값), "문장쉼": 초, "끝여유": 초,
  "큐": [{"id", "글", "쉼": 앞 말 끝 ~ 이 말 시작 초,
         "바탕말": [시작, 끝], "옛글시각": [글자마다 [시작, 끝]](둘 다 바뀌지 않은 큐만 — 바탕의 소리를 그대로 쓴다),
         "일": [{"때": 바탕 초, "구절": 글, "자리": 글 속 글자(같은 구절이 둘일 때 가까운 쪽을 고르는 데도 쓴다), "밀기": 초, "꼴": S | H | C | B | E}]}],
  "뺄구간": [[시작, 끝, 녹임초]](말에서 뺀 강조가 뜬 화면 — 앞뒤 화면을 녹여 잇는다), "둘구간": [[시작, 끝]](기다림 — 선 화면이어도 덜지 않는다),
  "배경구간": [[시작, 끝]](그림이 계속 움직이는 화면 — 일의 앞 1.1초 · 뒤 0.4초만 지키고 나머지는 선 화면처럼 다룬다),
  "덮기": [{"때": [시작, 끝], "자리": [x0, y0, x1, y1](짝수), "원본초": 초}](그 시각 그 자리만 원본초 화면으로 — 화면이 밀리며 엉뚱한 줄에 남은 강조),
  "선문턱": 장(깜빡이는 입력 자리까지 움직임으로 세는 영상은 올린다), "장끝": 마지막 장 이름}
 꼴: S 큐 시작(옛 말 시작 ↔ 새 말 시작) · H 강조가 뜸(구절 시작) · C 누름(구절 끝) · B 화면이 움직임(구절 시작) · E 말이 끝난 뒤.
출력: mp4 · .srt(문장마다) · _시각.json(바탕 → 새 시각, 쉼넣기.Map 꼴) · _보고.json(일마다 나온 초 · 말 초, 말 없는 3초 넘는 자리)."""
import bisect, concurrent.futures, importlib.util, io, json, os, re, shutil, subprocess, sys, wave
from pathlib import Path
import numpy as np
sys.stdout.reconfigure(encoding='utf-8')
TOOL = Path(__file__).resolve().parent; R = TOOL.parents[5]
sys.path.insert(0, str(TOOL)); sys.path.insert(0, str(R / 'workspace/강의제작/제작도구/기존제작/tools/video'))
sp = importlib.util.spec_from_file_location('swn', TOOL / '쉼넣기.py'); K = importlib.util.module_from_spec(sp); sp.loader.exec_module(K)
from 읽는소리 import said_자리
import 끝소리
FPS, SR = 30, 44100
KEEP = 6          # 움직임과 움직임 사이 선 화면에서 적어도 남길 장수(0.2초)
SEE = 20          # 결과가 뜬 뒤 다음 큐 말이 시작하기까지 적어도 남길 장수(0.67초, 바탕에 그만큼 있을 때)
FF = os.environ.get('FFMPEG') or shutil.which('ffmpeg')


path = lambda s: Path(s) if Path(s).is_absolute() else R / s


def settings(p):
    """설정을 읽고, 글을 고친 큐는 구절이 나오는 자리를 다시 찾는다"""
    cfg = json.loads(Path(p).read_text(encoding='utf-8'))
    for c in cfg['큐']:
        for o in c['일']:
            w, t = o.get('구절') or '', c['글']
            if o['꼴'] == 'E': o['자리'] = len(t) - 1
            elif o['꼴'] != 'S' and w and t[o['자리']:o['자리'] + len(w)] != w:
                at = [m.start() for m in re.finditer(re.escape(w), t)]
                if not at: raise SystemExit(f"{c['id']}: 구절 「{w}」가 글에 없다 — 설정의 그 일을 새 글의 구절로 고친다")
                o['자리'] = min(at, key=lambda q: abs(q - o['자리']))
    return cfg


def change(src, dst, W=480, H=270):
    """프레임마다 앞 프레임에서 바뀐 점의 수(480×270 회색, 차이 12 넘는 점)를 잰다 — 글자 한 자 입력 · 커서 이동까지 잡힌다"""
    p = subprocess.Popen([FF, '-v', 'error', '-threads', '3', '-i', str(src), '-map', '0:v:0', '-fps_mode', 'passthrough', '-vf', f'scale={W}:{H}:flags=area,format=gray', '-f', 'rawvideo', '-'], stdout=subprocess.PIPE, bufsize=W * H * 8)
    n, prev = [], None
    while len(b := p.stdout.read(W * H)) == W * H:
        a = np.frombuffer(b, np.uint8).astype(np.int16); n.append(0 if prev is None else int((np.abs(a - prev) > 12).sum())); prev = a
    if p.wait(): raise SystemExit(f'{src}: 디코드 실패')
    np.savez_compressed(dst, n=np.array(n, np.int32)); print(dst, len(n), '프레임 · 바뀐 프레임', sum(v > 0 for v in n))



def voice(c, folder, guess, base_audio):
    """큐의 소리(float32) · 글자마다 (시작, 끝) 초 · 말 끝 초 · 문장 사이 [(글자 자리, 자를 초, 원래 쉼)] · 쉼표 자리 [(글자 자리, 자를 초)] · 걸린 것"""
    t, note = c['글'], []
    ss = K.sentences(t); starts, p = [], 0
    for s in ss: p = t.index(s, p); starts.append(p); p += len(s)
    if c.get('바탕말'):
        a, z = c['바탕말']; x = base_audio[int((a - 0.05) * SR):int((z + 0.15) * SR)].copy()
        st = [q[0] - a + 0.05 for q in c['옛글시각']]; en = [q[1] - a + 0.05 for q in c['옛글시각']]
        f = int(0.02 * SR); x[:f] *= np.linspace(0, 1, f); x[-f:] *= np.linspace(1, 0, f)
        off = en[-1]; runs = silence(x)
    else:
        mp3, meta = folder / f"{c['id']}.mp3", folder / f"{c['id']}.json"
        m = json.loads(meta.read_text(encoding='utf-8')) if meta.exists() else None
        if m is None or m['text'] != t:
            if not guess: raise SystemExit(f"{c['id']}: 지금 글의 음성이 없다")
            d = len(t) * 0.128 + 0.3; st = [0.1 + i * (d - 0.3) / len(t) for i in range(len(t))]; en = st[1:] + [d - 0.2]
            return None, st, en, en[-1], [(q, st[q], 0.35) for q in starts[1:]], [(m.end(), st[min(m.end(), len(t) - 1)]) for m in re.finditer(r', ', t)], ['어림']
        x, on, off, gaps = K.voice_info(str(mp3), SR, c['id']); x = np.asarray(x, np.float32)
        if 'alignment' not in m:      # 12-15에 다른 도구로 산 음성(글자 시각 없음) — 문장 자리는 파형 무음으로, 문장 안은 글자 수 비례
            blocks = [(a, b, g) for (a, b), g in zip(K.split_times(on, off, gaps, ss, c['id'], str(mp3)), ss)]; st, en = [], []; q = 0
            for (a, b, g), p in zip(blocks, starts):
                while len(st) < p: st.append(a); en.append(a)
                u = (b - a) / len(g); st += [a + k * u for k in range(len(g))]; en += [a + (k + 1) * u for k in range(len(g))]
            while len(st) < len(t): st.append(off); en.append(off)
            m = None
        if m: s, pos = said_자리(t, '실습', read_as=m.get('read_as') or {}, comma_pause=bool(m.get('comma_pause')))
        if m:
            al = m['alignment']
            if ''.join(al['characters']) != s: raise SystemExit(f"{c['id']}: 글자 시각이 보낸 글과 다르다")
            a, b = al['character_start_times_seconds'], al['character_end_times_seconds']; st, en = [None] * len(t), [None] * len(t)
            for i, (p, q) in enumerate(pos):
                for j in range(p, q):
                    if st[j] is None: st[j] = a[i]
                    en[j] = b[i]
            last = 0.0
            for j in range(len(t)):
                if st[j] is None: st[j] = en[j] = last
                last = en[j]
        새어든 = 끝소리.찾기(np.clip(x, -32768, 32767).astype(np.int16), m['alignment']) if m else None      # 말끝 뒤에 새어 든 다음 말의 첫소리 — 시각은 두고 소리만 뺀다
        x = x[:int(min(off + 0.12, 새어든[1] - 0.01 if 새어든 else 1e9) * SR)].copy(); f = int(0.04 * SR); x[-f:] *= np.linspace(1, 0, f); runs = silence(x)
        en[-1] = min(en[-1], off)
    cuts = []
    for q in starts[1:]:
        e = en[max(i for i in range(q) if t[i].strip())]; s0 = st[q]
        near = [r for r in runs if r[1] > e - 0.5 and r[0] < s0 + 0.5]
        if near:
            r = max(near, key=lambda r: min(r[1], s0 + 0.5) - max(r[0], e - 0.5)); cuts.append((q, (r[0] + r[1]) / 2, r[1] - r[0]))
            if abs(s0 - r[1]) > 0.35: note.append(f'문장 {starts.index(q)} 글자 시각 {s0:.2f} · 소리 {r[1]:.2f}')
            for j in range(q, len(t)):      # 문장 머리 글자 시각을 소리가 다시 나는 때로
                if st[j] < r[1] - 0.02: st[j] = r[1]
                else: break
        else: cuts.append((q, (e + s0) / 2, max(0.0, s0 - e))); note.append(f'문장 {starts.index(q)} 앞에 무음이 없다')
    if any(b[1] <= a[1] for a, b in zip(cuts, cuts[1:])): raise SystemExit(f"{c['id']}: 문장 자리가 거꾸로다 {cuts}")
    commas = []
    for m in re.finditer(r', ', t):
        s0, w = st[m.end()] if m.end() < len(t) else None, None
        if s0 is None: continue
        near = [r for r in runs if r[1] > s0 - 0.35 and r[0] < s0 + 0.15]
        if near: r = max(near, key=lambda r: r[1] - r[0]); commas.append((m.end(), (r[0] + r[1]) / 2))
    return x, st, en, off, cuts, commas, note


def load_move(p):
    """프레임마다 바뀐 크기 — change()의 npz거나, 쉼넣기가 영상 옆에 남긴 _움직임.npy(96×54 평균 차이 — 그 선 화면 문턱 0.004가 npz의 3과 맞게 늘린다)"""
    d = np.load(p)
    return d['n'] if str(p).endswith('.npz') else d * 750


def silence(x, least=0.08):
    d = K.db10(x, SR); thr = K.speech_thr(d) - 5; out, k = [], 0
    while k < len(d):
        if d[k] <= thr:
            j = k
            while j < len(d) and d[j] <= thr: j += 1
            if (j - k) / 100 >= least: out.append((k / 100, j / 100))
            k = j
        else: k += 1
    return out


def make(cfgp, out, guess=False, only=False, sound=None):
    out = Path(out).resolve(); cfg = settings(cfgp); base, folder = path(cfg['바탕']), path(cfg['음성'])
    if not path(cfg['변화']).exists(): change(base, path(cfg['변화']))
    n = load_move(path(cfg['변화'])); NF = len(n); still = n < cfg.get('선문턱', 3)      # 깜빡이는 글자 자리까지 움직임으로 세는 영상은 문턱을 올린다
    drop, hold = np.zeros(NF, bool), np.zeros(NF, bool)
    melt = {}
    for a, b, *m in cfg.get('뺄구간', []):
        drop[round(a * FPS):round(b * FPS)] = True
        if m: melt[round(b * FPS)] = round(m[0] * FPS)
    back = np.zeros(NF, bool); when_all = [o['때'] for c in cfg['큐'] for o in c['일'] if o['꼴'] != 'S']
    for a, b in cfg.get('배경구간', []): back[round(a * FPS):round(b * FPS)] = n[round(a * FPS):round(b * FPS)] < 750 * 0.2
    for w in when_all: back[max(0, round((w - 1.1) * FPS)):round((w + 0.4) * FPS)] = False
    still = still | back
    for a, b in cfg.get('둘구간', []): hold[round(a * FPS):round(b * FPS)] = True
    A = np.asarray(K.decode_audio(str(base), SR), np.float32) if any(c.get('바탕말') for c in cfg['큐']) else None
    seq, cur_b, cur_o = [], 0, 0      # 나갈 차례 [(바탕 프레임, 장수)]

    def runs_of(b_to):
        """바탕 cur_b ~ b_to에서 뺄 프레임을 뺀 목록과, 그 안에서 덜 수 있는 선 자리 [(i, j)]"""
        idx = [f for f in range(cur_b, b_to) if not drop[f]]; rr, i = [], 0
        while i < len(idx):
            if still[idx[i]] and not hold[idx[i]]:
                j = i
                while j < len(idx) and still[idx[j]] and not hold[idx[j]]: j += 1
                rr.append((i, j)); i = j
            else: i += 1
        return idx, rr

    def least(b_to, see):
        """바탕 cur_b ~ b_to를 가장 짧게 줄였을 때의 장수"""
        idx, rr = runs_of(b_to); m = len(idx)
        for i, j in rr: m -= max(0, (j - i) - (see if j == len(idx) and see else KEEP))
        return m

    def render(b_to, o_to, see=0):
        nonlocal cur_b, cur_o
        idx, rr = runs_of(b_to); cnt = np.ones(len(idx), int); d = len(idx) - (o_to - cur_o); added = 0
        low = {r: (see if r[1] == len(idx) and see else KEEP) for r in rr}
        if d > 0:        # 긴 자리부터 같은 높이로 던다(한 자리만 바싹 줄이지 않게)
            room = sum(max(0, (j - i) - low[(i, j)]) for i, j in rr)
            lo, hi = 0, max([j - i for i, j in rr], default=0)
            while lo < hi:
                mid = (lo + hi) // 2
                if sum(max(0, (j - i) - max(mid, low[(i, j)])) for i, j in rr) > d: lo = mid + 1
                else: hi = mid
            left = min(d, room)
            for q, cap in ((r, max(lo, low[r])) for r in sorted(rr, key=lambda r: r[0] - r[1])):
                i, j = q; k = min(left, max(0, (j - i) - cap))
                if k: a = (i + j - k) // 2; cnt[a:a + k] = 0; left -= k
            for i, j in sorted(rr, key=lambda r: r[0] - r[1]):     # 반올림 몫
                if left <= 0: break
                have = int(cnt[i:j].sum()); k = min(left, have - low[(i, j)])
                if k > 0:
                    z = [x for x in range(i, j) if cnt[x]]; m = (len(z) - k) // 2
                    for x in z[m:m + k]: cnt[x] = 0
                    left -= k
            late = max(0, d - room)
        else:
            late = 0
            if d < 0:
                added = -d
                if rr:
                    big = max(j - i for i, j in rr); i, j = [r for r in rr if r[1] - r[0] >= 0.5 * big][-1]; L = j - i; cnt[i:j] += added // L; cnt[i + (np.arange(added % L) * L) // max(1, added % L)] += 1
                elif idx: cnt[min(range(len(idx)), key=lambda q: n[idx[q]])] += added
                else: seq.append((max(0, cur_b - 1), added))
        for f, c in zip(idx, cnt):
            if c: seq.append((f, int(c)))
        cur_b = b_to; cur_o = o_to + late
        return late

    speech, srt, rep, notes, prev_end = [], [], [], [], 0.0
    for ci, c in enumerate(cfg['큐']):
        x, st, en, off, cuts, commas, note = voice(c, folder, guess, A); t = c['글']
        if note and note != ['어림']: notes.append(f"{c['id']}: " + ' · '.join(note))
        add = {q: max(0.0, (cfg.get('문장쉼', 0.5) if not c.get('바탕말') else 0.0) - L) for q, _, L in cuts}      # 글자 자리 → 더한 쉼
        tc = {q: w for q, w, _ in cuts}; lack_add = {}
        shift = lambda p: sum(g for q, g in add.items() if q <= p)
        s = prev_end + c['쉼'] if ci else c['쉼']
        lastp = -1; rest = [o['때'] for o in c['일'] if o['꼴'] != 'S']      # 옛 말 시작보다 먼저 일어난 일이 있으면 큐 시작 자리를 그 앞으로 당긴다
        things = [dict(o, 때=min([o['때']] + [w - 0.3 for w in rest])) if o['꼴'] == 'S' else o for o in c['일']]
        for oi, o in enumerate(sorted(things, key=lambda o: (o['때'], o['꼴'] != 'S'))):
            b = min(NF, round(o['때'] * FPS)); p = min(max(0, o['자리']), len(t) - 1)
            if b < cur_b:
                if o['꼴'] != 'S': rep.append({'차': 9, '큐': c['id'], '구절': o.get('구절', ''), '걸림': f"앞일보다 이르다({o['때']})"})
                continue

            def when():
                if o['꼴'] == 'S': return s
                if o['꼴'] == 'E': return s + en[-1] + shift(len(t)) + o.get('밀기', 0)
                if o['꼴'] == 'C': return s + shift(p) + en[min(p + len(o['구절']) - 1, len(t) - 1)] + o.get('밀기', 0.1)
                return s + shift(p) + st[p] + o.get('밀기', 0.05)
            see = SEE if o['꼴'] == 'S' else 0
            need = (cur_o + least(b, see)) / FPS - when()
            if need > 0.02 and o['꼴'] == 'S': s += need
            elif need > (0.1 if lastp < 0 else 0.25) and o['꼴'] != 'E':
                q = [q for q in tc if max(0, lastp) < q <= p]
                if q: add[max(q)] += need; lack_add[max(q)] = round(need, 2)
                else:
                    cm = [(q, w) for q, w in commas if lastp < q <= p]
                    if cm and need <= 2.6: q, w = cm[-1]; tc[q] = w; add[q] = add.get(q, 0) + need; lack_add[q] = round(need, 2)
                    elif lastp < 0: s += need
            tgt = max(round(when() * FPS), cur_o); render(b, tgt, see)
            rep.append({'큐': c['id'], '꼴': o['꼴'], '구절': o.get('구절') or t[p:p + 14], '바탕': round(o['때'], 2), '나온': round(cur_o / FPS, 2), '말': round(when(), 2), '차': round(cur_o / FPS - when(), 2)})
            if o['꼴'] not in 'SE': lastp = max(lastp, p)
        order = sorted(tc.items()); pts = [0.0] + [w for _, w in order] + [None]; acc = 0.0
        if x is not None:
            for i in range(len(pts) - 1):
                y = x[int(pts[i] * SR):(int(pts[i + 1] * SR) if pts[i + 1] is not None else None)].copy(); f = min(len(y) // 2, int(0.008 * SR))
                if i: y[:f] *= np.linspace(0, 1, f)
                if i < len(pts) - 2: y[-f:] *= np.linspace(1, 0, f)
                speech.append((s + pts[i] + acc, y, ci)); acc += add[order[i][0]] if i < len(order) else 0
        ss = K.sentences(t); q = 0
        for u in ss:
            a = t.index(u, q); q = a + len(u); z = a + len(u) - 1
            srt.append([s + shift(a) + st[a], s + shift(z) + en[z], u, c['id']])
        for k, v in lack_add.items():
            if v > 1.0: notes.append(f"{c['id']}: 「{t[k:k + 12]}」 앞 말을 {v}초 쉼")
        prev_end = s + en[-1] + shift(len(t))
    tail = round((prev_end + cfg.get('끝여유', 2.0)) * FPS); left = [f for f in range(cur_b, NF) if not drop[f]]
    if len(left) >= tail - cur_o: render(left[max(0, tail - cur_o - 1)] + 1, tail)
    else: render(NF, tail)
    N = sum(k for _, k in seq); T = N / FPS
    for a, b in zip(srt, srt[1:]):
        if b[0] < a[1]: a[1] = max(a[0] + 0.1, b[0] - 0.01)
    used = {}
    for f, k in seq: used[f] = used.get(f, 0) + k
    cut, ins, k = [], [], 0
    while k < NF:
        if k not in used:
            j = k
            while j < NF and j not in used: j += 1
            cut.append((k, j)); k = j
        else:
            if used[k] > 1: ins.append((k, used[k] - 1))
            k += 1
    M = K.Map(cut, ins); out.parent.mkdir(parents=True, exist_ok=True)
    if sound:
        sound = Path(sound).resolve(); old = json.loads(sound.with_name(sound.stem + '_시각.json').read_text(encoding='utf-8'))
        if sound == out: raise SystemExit('소리만 바꾼 영상은 다른 이름으로 낸다')
        if old != json.loads(json.dumps(M.dump())): raise SystemExit(f'{sound.name}: 화면 시각이 지금 설정 · 음성과 달라 소리만 바꿀 수 없다 — 만들기로 다시 굽는다')
    tcf = lambda v: '%02d:%02d:%06.3f' % (int(v // 3600), int(v % 3600 // 60), v % 60)
    out.with_suffix('.srt').write_text('\n\n'.join(f'{i + 1}\n{tcf(a)} --> {tcf(b)}\n{g}'.replace('.', ',', 0) for i, (a, b, g, _) in enumerate(srt)) + '\n', encoding='utf-8')
    txt = out.with_suffix('.srt').read_text(encoding='utf-8'); txt = re.sub(r'(\d\d:\d\d:\d\d)\.(\d{3})', r'\1,\2', txt); out.with_suffix('.srt').write_text(txt, encoding='utf-8', newline='\n')
    out.with_name(out.stem + '_시각.json').write_text(json.dumps(M.dump()), encoding='utf-8')
    quiet = [(round(a[1], 1), round(b[0] - a[1], 1), a[3], b[3]) for a, b in zip(srt, srt[1:]) if b[0] - a[1] > 3]
    bad = [r for r in rep if '걸림' in r or abs(r['차']) > 0.6]
    long = sorted(((v, k) for k, v in used.items() if v > 45), reverse=True)
    info = {'길이': round(T, 1), '바탕': round(NF / FPS, 1), '던 초': round(sum(b - a for a, b in cut) / FPS, 1), '늘린 초': round(sum(v for _, v in ins) / FPS, 1), '어긋남': bad, '말 없는 3초 넘는 자리': quiet, '알림': notes, '일': rep,
            '큐': [[c['id'], round(next(r[0] for r in srt if r[3] == c['id']), 2), round([r[1] for r in srt if r[3] == c['id']][-1], 2)] for c in cfg['큐']]}
    out.with_name(out.stem + '_보고.json').write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps({k: (v if k not in ('일', '큐', '어긋남', '알림', '말 없는 3초 넘는 자리') else len(v)) for k, v in info.items()}, ensure_ascii=False))
    if only or guess: return
    # 소리: 큐마다 들리는 크기를 바탕 크기에 맞춘 뒤 최고점을 누른다
    y = np.zeros(int(T * SR) + SR, np.float32); target = cfg['크기']; gains = {}
    for ci in sorted({i for _, _, i in speech}):
        whole = np.concatenate([z for _, z, i in speech if i == ci]); gains[ci] = 10 ** ((target - K.loudness(np.tile(whole, 1 + int(3 * SR // max(1, len(whole)))), SR, cfg['큐'][ci]['id'])) / 20)
    for a, z, ci in speech: i = int(a * SR); y[i:i + len(z)] += z * gains[ci]
    y = np.clip(K.limit(y[:int(T * SR)], SR), -32768, 32767).astype(np.int16); wav = out.with_suffix('.tmp.wav')
    with wave.open(str(wav), 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(y.tobytes())
    if sound:      # 화면은 그대로 옮기고 소리만 새로 얹는다
        subprocess.run([FF, '-v', 'error', '-y', '-i', str(sound), '-i', str(wav), '-map', '0:v', '-map', '1:a', '-map_chapters', '0', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-movflags', '+faststart', str(out)], check=True)
        wav.unlink(); print(f'소리만 바꿈 {out.name} · {T:.1f}초'); return
    ch = K.chapters(str(base)); extra = []
    if ch:
        cc = [(M(a), M(b), t) for a, b, t in ch]; cc = [c for c in cc if c[1] - c[0] >= 1.0]
        if cfg.get('장끝'): cc = cc[:[c[2] for c in cc].index(cfg['장끝']) + 1]      # 이 장이 영상 끝까지 간다(뒤의 이름은 이 편에 없는 장면)
        cc[-1] = (cc[-1][0], T, cc[-1][2]); K.write_chapters(out.with_suffix('.chap.txt'), cc)
        extra = ['-i', str(out.with_suffix('.chap.txt')), '-map', '0:v', '-map', '1:a', '-map_chapters', '2']
    v, _, _ = K.probe(base); W, H = int(v['width']), int(v['height']); size = W * H * 3 // 2
    dec = subprocess.Popen([FF, '-v', 'error', '-i', str(base), '-map', '0:v:0', '-fps_mode', 'passthrough', '-f', 'rawvideo', '-pix_fmt', 'yuv420p', '-'], stdout=subprocess.PIPE, bufsize=size)
    enc = subprocess.Popen([FF, '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'yuv420p', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', str(wav), *extra, '-c:v', 'libx264', '-preset', os.environ.get('PRESET', 'medium'), '-crf', '17', '-pix_fmt', 'yuv420p',
                            '-threads', os.environ.get('X264_THREADS', '4'), '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-movflags', '+faststart', str(out)], stdin=subprocess.PIPE)
    k, buf, prev, left, total = -1, b'', None, 0, 0
    cover = []
    for q in cfg.get('덮기', []):
        src = subprocess.check_output([FF, '-v', 'error', '-ss', f"{q['원본초']:.3f}", '-i', str(base), '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'yuv420p', '-']); cover.append((round(q['때'][0] * FPS), round(q['때'][1] * FPS), q['자리'], src))

    def planes(b): a = np.frombuffer(b, np.uint8); return a[:W * H].reshape(H, W), a[W * H:W * H * 5 // 4].reshape(H // 2, W // 2), a[W * H * 5 // 4:].reshape(H // 2, W // 2)
    for f, c in seq:
        while k < f: buf = dec.stdout.read(size); k += 1
        if len(buf) < size: raise SystemExit(f'바탕 프레임 {f}를 읽지 못했다')
        now = buf
        for a, z, (x0, y0, x1, y1), src in cover:
            if a <= f < z:
                m = bytearray(now); d, s_ = planes(m), planes(src); d[0][y0:y1, x0:x1] = s_[0][y0:y1, x0:x1]
                for q in (1, 2): d[q][y0 // 2:y1 // 2, x0 // 2:x1 // 2] = s_[q][y0 // 2:y1 // 2, x0 // 2:x1 // 2]
                now = bytes(m)
        start = [m for b, m in melt.items() if prev_f < b <= f] if prev is not None else []
        if prev is not None and not start and f - prev_f > 8 and back[prev_f + 1:f].mean() > 0.5: start = [6]
        if start: left = total = max(start); ghost = np.frombuffer(prev, np.uint8).astype(np.float32)
        for _ in range(c):
            if left: w = left / (total + 1); enc.stdin.write((ghost * w + np.frombuffer(now, np.uint8) * (1 - w) + 0.5).astype(np.uint8).tobytes()); left -= 1
            else: enc.stdin.write(now)
        prev, prev_f = now, f
    enc.stdin.close(); dec.kill()
    if enc.wait(): raise SystemExit('인코딩 실패')
    wav.unlink(); out.with_suffix('.chap.txt').unlink(missing_ok=True)
    g = [20 * np.log10(v) for v in gains.values()]; print(f'구움 {out.name} · {T:.1f}초 · 소리 이득 {min(g):.1f} ~ {max(g):.1f} dB')


def view(cfgp, out, folder, opt, has):
    """그 말을 할 때의 화면을 판으로 모은다"""
    from PIL import Image, ImageDraw, ImageFont
    cfg, out, folder = settings(cfgp), Path(out).resolve(), Path(folder); folder.mkdir(parents=True, exist_ok=True)
    cols, w, per, only = int(opt('--열', 6)), int(opt('--폭', 420)), int(opt('--판', 36)), opt('--큐', ''); h = w * 9 // 16
    rep = json.loads(out.with_name(out.stem + '_보고.json').read_text(encoding='utf-8')); m = json.loads(out.with_name(out.stem + '_시각.json').read_text(encoding='utf-8'))
    src, at = (out, lambda t: t) if out.exists() else (path(cfg['바탕']), None)
    if at is None:      # 아직 굽지 않음 — 새 시각을 바탕 시각으로 되돌린다
        ins, cut, tab, o, f, c = dict(map(tuple, m['멈춤(프레임 뒤에 장수)'])), m['잘라낸 프레임'], [], 0, 0, 0
        while f < int(rep['바탕'] * FPS) + 2:
            if c < len(cut) and f >= cut[c][0]: f = cut[c][1]; c += 1; continue
            tab.append((o, f)); o += 1 + ins.get(f, 0); f += 1
        keys = [x[0] for x in tab]; at = lambda t: tab[max(0, bisect.bisect_right(keys, int(t * FPS)) - 1)][1] / FPS
    ids = [c['id'] for c in cfg['큐']]; keep = set(ids[ids.index(only.split('~')[0]):ids.index(only.split('~')[1]) + 1]) if '~' in only else set(only.split(',')) if only else set(ids)
    act = [(max(r['말'], r['나온']) + 0.5, r['큐'], f"{r['꼴']}「{r['구절']}」") for r in rep['일'] if '나온' in r and r['꼴'] != 'S']
    if has('--일'): R_ = act
    else:
        say = [(a, b, t, next((c for c, p, q in rep['큐'] if p - 0.2 <= a <= q + 0.2), '')) for a, b, t in K.read_srt(out.with_suffix('.srt'))]
        R_ = [(a + 0.6 * (b - a), c, t) for a, b, t, c in say if not has('--문장만') or not any(a <= q <= b for q, _, _ in act)]
    R_ = [r for r in R_ if r[1] in keep]; font = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 14)

    def wrap(s):
        L, cur = [], ''
        for ch in s:
            if font.getlength(cur + ch) > w - 6: L.append(cur); cur = ch
            else: cur += ch
        return (L + [cur])[:3]

    def one(r):
        b = subprocess.run([FF, '-v', 'error', '-ss', f'{at(r[0]):.3f}', '-i', str(src), '-frames:v', '1', '-vf', f'scale={w}:{h}', '-f', 'image2pipe', '-c:v', 'png', '-'], capture_output=True).stdout
        c = Image.new('RGB', (w, h + 54), 'black'); d = ImageDraw.Draw(c)
        if b: c.paste(Image.open(io.BytesIO(b)), (0, 54))
        for i, l in enumerate(wrap(f'{r[0]:.0f}초 {r[1]} {r[2]}')): d.text((3, 1 + 17 * i), l, fill='yellow', font=font)
        return c
    with concurrent.futures.ThreadPoolExecutor(4) as ex: ims = list(ex.map(one, R_))
    for s in range(0, len(ims), per):
        part = ims[s:s + per]; S = Image.new('RGB', (cols * w, (len(part) + cols - 1) // cols * (h + 54)), 'white')
        for i, im in enumerate(part): S.paste(im, (i % cols * w, i // cols * (h + 54)))
        S.save(folder / f'판_{s // per + 1:02d}.jpg', quality=80)
    print(len(ims), '장면 ·', (len(ims) + per - 1) // per, '판 ·', '구운 영상' if src == out else '바탕 영상(굽기 전)')


if __name__ == '__main__':
    a = sys.argv[1:]; has = a.__contains__; opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    if len(a) >= 3 and a[0] == '만들기': make(a[1], a[2], has('--어림'), has('--셈만'), opt('--소리만', None))
    elif len(a) >= 4 and a[0] == '보기': view(a[1], a[2], a[3], opt, has)
    elif len(a) == 3 and a[0] == '변화': change(path(a[1]), path(a[2]))
    else: raise SystemExit(__doc__)
