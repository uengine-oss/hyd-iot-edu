"""실전반 VS Code 영상 네 편(2-5 · 2-8 · 3-4 · 3-7)을 한 편으로 서게 고친다 — 실전반 내용 앞의 정리를 빼고, 그 영상에서 한 일 전체를 돌아보는 정리를 맨 끝에 한 번 둔다.
언제: 이미 낸 실전반 영상(공통 편에 덧붙임을 이은 판)의 중간 · 끝 말을 고칠 때. 바뀌는 이음매와 끝부분만 새로 인코딩하고 나머지 화면은 그대로 복사한다(편마다 1분 안팎).
쓰는 법: 저장소 루트에서 `PYTHONUTF8=1 FFMPEG=<ffmpeg> <py> <이 파일> <출력 폴더> [25 28 34 37] [--소리만]`(소리만: 이미 만든 판의 화면은 두고 소리만 다시) — 입력은 `작업/촬영/최종_2회차/` · `작업/촬영/최종_3회차/실전반_이은판/`(2026-12-18에 낸 판)과 산 음성(`../음성/`).
말은 문장째로만 옮긴다: 낸 영상에 있는 문장은 그 소리를, 없는 문장은 산 음성(mp3)을 그 영상 크기에 맞춰 쓴다. 자를 시각은 자막의 큐 시작 + 음성 기록의 글자 시각이다.
내는 것: <이름>.mp4 · .srt · _장.txt, 이음매마다 앞뒤 그림 <이름>_이음매.jpg. 끝에 프레임 수 · 시각 간격 · 머리 정보(SPS)를 대고 다르면 멈춘다."""
import json, os, re, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
sys.stdout.reconfigure(encoding='utf-8')
ROOT = Path(__file__).resolve().parents[6]; ff = os.environ['FFMPEG']; fp = str(Path(ff).with_name('ffprobe' + Path(ff).suffix))
VOICE = Path(__file__).resolve().parents[1] / '음성'; FILM = ROOT / '작업/촬영'; FPS, SR = 30, 48000
TAKE = FILM / 'vscode/p1217-xa-02d/frames'   # 3-4 끝 상태의 결과 화면(강조 없는 녹화 그림)
run = lambda *c, **k: subprocess.run([str(x) for x in c], check=True, capture_output=True, **k)
sec = lambda x: (lambda h, m, r: int(h) * 3600 + int(m) * 60 + float(r.replace(',', '.')))(*x.split(':'))
def stamp(t):
    ms = round(t * 1000); return f'{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}'
def pcm(p, *af): return np.frombuffer(run(ff, '-v', 'error', '-i', p, *(('-af', ','.join(af)) if af else ()), '-ac', '1', '-ar', SR, '-f', 'f32le', '-').stdout, '<f4').copy()


class 편:
    def __init__(s, src, out):
        s.src, s.out = src, out; s.name = src.stem; s.pcm = pcm(src)
        s.sub = [(lambda l: [*(sec(x.strip()) for x in l[1].split('-->')), '\n'.join(l[2:])])(b.split('\n')) for b in re.split(r'\n\s*\n', src.with_suffix('.srt').read_text(encoding='utf-8-sig').strip())]
        s.ch = [(float(c['start_time']), c['tags']['title']) for c in json.loads(run(fp, '-v', 'error', '-show_chapters', '-of', 'json', src).stdout)['chapters']]
        s.key = [round(float(l.split(',')[0]) * FPS) for l in run(fp, '-v', 'error', '-select_streams', 'v', '-show_entries', 'packet=pts_time,flags', '-of', 'csv=p=0', src).stdout.decode().split() if 'K' in l.split(',')[1]]
        P = np.array(sorted(round(float(x.strip(',')) * FPS) for x in run(fp, '-v', 'error', '-select_streams', 'v', '-show_entries', 'packet=pts_time', '-of', 'csv=p=0', src).stdout.decode().split()))
        s.n = int(P[-1]) + 1; s.hole = sorted(set(range(s.n)) - set(P.tolist()))   # 낸 영상에 원래 빠져 있던 프레임(이은 자리) — 복사한 자리에 그대로 남는다
        s.v, s.a, s.subs, s.marks, s.t = [], [], [], [], 0.0   # 화면 조각 · 소리 조각 · 자막 · 장 · 지금 시각
        s.gain = None
    def rec(s, c): return json.loads((VOICE / f'{c}.json').read_text(encoding='utf-8'))
    def at(s, c):   # 낸 영상에서 그 큐가 시작하는 시각(없으면 None)
        t = s.rec(c)['text'][:24]; L = [a for a, _, x in s.sub if x.startswith(t)]
        assert len(L) < 2, c; return L[0] if L else None
    def cut(s, c, 첫='', 끝=''):   # 큐 안 문장의 시각(말 첫 글자 ~ 말 끝 글자)과 글
        d = s.rec(c); al = d['alignment']; t = ''.join(al['characters']); S, E = al['character_start_times_seconds'], al['character_end_times_seconds']
        i = t.index(첫) if 첫 else 0; j = t.index(끝, i) + len(끝) if 끝 else len(t); k = j - 1
        while t[k] in ' .?!,\n': k -= 1
        x = d['text']; a = x.index(첫) if 첫 else 0; b = x.index(끝, a) + len(끝) if 끝 else len(x)
        return S[i], E[k], x[a:b], (S, t)
    def 크기(s, c):   # 산 음성을 이 영상 크기로 맞출 배율 — 이 영상에 이미 있는 큐로 잰다
        x = pcm(VOICE / f'{c}.mp3'); t = round(s.at(c) * SR); y = s.pcm[t:t + len(x)]; w = np.abs(x) > .02
        s.gain = float(np.sqrt((y[w[:len(y)]] ** 2).mean() / (x[:len(y)][w[:len(y)]] ** 2).mean())); print(f'  산 음성 배율 {20 * np.log10(s.gain):.1f} dB')
    def 그대로(s, t0, t1):   # 낸 영상 [t0, t1)을 화면 · 소리 · 자막 · 장까지 그대로
        f0, f1 = round(t0 * FPS), round(t1 * FPS); t0, t1 = f0 / FPS, f1 / FPS
        s.v.append(('src', f0, f1)); s.a.append((s.t, s.pcm[round(t0 * SR):round(t1 * SR)]))
        for a, b, x in s.sub:
            if t0 - .01 <= a < t1: assert b <= t1 + .05, x[:30]; s.subs.append((a - t0 + s.t, b - t0 + s.t, x))
        s.marks += [(a - t0 + s.t, n) for a, n in s.ch if t0 - .05 <= a < t1 - .05]; s.t += (f1 - f0) / FPS
    def 말(s, gap, c, 첫='', 끝=''):   # 앞말이 끝난 뒤 gap초 쉬고 이 문장을 둔다 → (시작, 글자 시각 찾기)
        a, b, x, (S, t) = s.cut(c, 첫, 끝); st = s.end + gap; T = s.at(c); pre, post = .06, .22
        if T is not None: y = s.pcm[round((T + a - pre) * SR):round((T + b + post) * SR)]
        else: y = pcm(VOICE / f'{c}.mp3', f'aresample={SR}', f'volume={20 * np.log10(s.gain):.2f}dB', 'alimiter=limit=0.841:attack=5:release=50:level=false')[round(max(0, a - pre) * SR):round((b + post) * SR)]; pre = min(pre, a)   # 튀는 꼭대기만 눌러 크기를 맞춘다 — 문장째 줄이면 그 문장만 4 ~ 5 dB 작아진다
        n = round(.012 * SR); y = y.copy(); y[:n] *= np.linspace(0, 1, n); y[-n:] *= np.linspace(1, 0, n)
        s.a.append((st - pre, y)); s.subs.append((st, st + b - a, x)); s.end = st + b - a
        return lambda p: st + S[t.index(p)] - a
    def 멈춤(s, im, until, 강조=(), 녹임=False):   # 그림 im을 until까지 세운다. 강조 = (시작, 끝, 꼴, 칸)
        n = round((until - s.t) * FPS); s.v.append(('still', im, n, [(round((a - s.t) * FPS), round((b - s.t) * FPS), k, r) for a, b, k, r in 강조], 녹임)); s.t += n / FPS
    def 화면(s, t0, t1): f0, f1 = round(t0 * FPS), round(t1 * FPS); s.v.append(('src', f0, f1)); s.t += (f1 - f0) / FPS   # 화면만
    def 그림(s, t): return 판(s.src, t)

    def 소리만(s):   # 화면이 통과한 판에 소리만 다시 넣는다
        o = s.out / f'{s.name}.mp4'; W = s.out / f'_{s.name}.f32'; N = o.with_suffix('.새.mp4'); y = np.zeros(round(s.t * SR), 'f4')
        for t, x in s.a: i = round(t * SR); x = x[:len(y) - i]; y[i:i + len(x)] += x
        W.write_bytes(y.tobytes()); run(ff, '-v', 'error', '-y', '-i', o, '-f', 'f32le', '-ar', SR, '-ac', '1', '-i', W, '-map', '0:v', '-map', '1:a', '-map_chapters', '0', '-c:v', 'copy', '-af', 'alimiter=limit=0.794:attack=5:release=50:level=false', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', N)
        W.unlink(); N.replace(o); print(s.name, '소리만 다시 넣음'); return True
    def 굽기(s, 장이름):
        W = s.out / f'_{s.name}'; W.mkdir(parents=True, exist_ok=True); [p.unlink() for p in W.iterdir()]
        enc = ['-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuvj420p', '-color_range', 'pc', '-video_track_timescale', '15360']
        need = []   # 복사할 자리(키프레임 ~ 키프레임)
        for v in s.v:
            if v[0] != 'src': continue
            k0 = next((k for k in s.key if k >= v[1]), None); k1 = max([k for k in s.key if k <= v[2]] + ([s.n] if v[2] >= s.n else []))
            need.append((k0, k1) if k0 is not None and k1 > k0 else None)
        edges = sorted({k for r in need if r for k in r if 0 < k < s.n}); segs = {}
        run(ff, '-v', 'error', '-y', '-i', s.src, '-map', '0:v', '-c', 'copy', '-f', 'segment', '-segment_times', ','.join(f'{k / FPS:.4f}' for k in edges), '-segment_time_delta', '0.01', '-reset_timestamps', '1', W / 'c%02d.mp4')
        for i, a in enumerate([0] + edges): segs[a] = W / f'c{i:02}.mp4'
        parts, last, it = [], None, iter(need)
        def enc_src(f0, f1, p): run(ff, '-v', 'error', '-y', '-ss', f'{max(0, f0 / FPS - .004):.4f}', '-i', s.src, '-map', '0:v', '-frames:v', f1 - f0, *enc, p); parts.append((p, f1 - f0))
        for i, v in enumerate(s.v):
            if v[0] == 'src':
                r = next(it); f0, f1 = v[1:3]
                if not r: enc_src(f0, f1, W / f'p{i:02}a.mp4'); continue
                if r[0] > f0: enc_src(f0, r[0], W / f'p{i:02}a.mp4')
                for a in [x for x in [0] + edges if r[0] <= x < r[1]]: parts.append((segs[a], min([e for e in edges + [s.n] if e > a]) - a))
                if f1 > r[1]: enc_src(r[1], f1, W / f'p{i:02}b.mp4')
                last = None; tail = f1
            else:
                _, im, n, hi, mix = v; prev = (last if last is not None else s.그림((tail - 1) / FPS)) if mix else None; p = W / f'p{i:02}.mp4'
                memo, seq = {}, []   # 같은 그림은 한 장만 두고 시각 목록으로 세운다
                for f in range(n):
                    on = tuple(j for j, (a, b, _, _) in enumerate(hi) if a <= f < b); m = min(10, f + 1) if mix and f < 10 else 10
                    if (on, m) not in memo:
                        g = im
                        for j in on: g = 칠(g, *hi[j][2:])
                        if m < 10: g = np.rint(prev + (g.astype('f4') - prev) * (m / 10)).astype('u1')
                        memo[on, m] = W / f'p{i:02}_{len(memo):02}.y4m'; memo[on, m].write_bytes(b'YUV4MPEG2 W1920 H1080 F30:1 Ip A1:1 C420jpeg XCOLORRANGE=FULL\nFRAME\n' + g.tobytes())
                    if seq and seq[-1][0] == memo[on, m]: seq[-1][1] += 1
                    else: seq.append([memo[on, m], 1])
                (W / f'p{i:02}.txt').write_text(''.join(f"file '{q.as_posix()}'\nduration {c / FPS:.6f}\n" for q, c in seq) + f"file '{seq[-1][0].as_posix()}'\n", encoding='utf-8', newline='\n')
                run(ff, '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', W / f'p{i:02}.txt', '-vf', 'fps=30,setparams=range=pc:colorspace=bt470bg,setsar=1', '-frames:v', n, *enc, p); parts.append((p, n)); last = im
        (W / 'list.txt').write_text(''.join(f"file '{p.as_posix()}'\nduration {n / FPS:.6f}\n" for p, n in parts), encoding='utf-8', newline='\n')
        sps = {run(fp, '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=extradata_hash', '-show_data_hash', 'md5', '-of', 'csv=p=0', p).stdout for p, _ in parts}
        total = sum(n for _, n in parts); assert abs(total / FPS - s.t) < .04, (total / FPS, s.t)
        y = np.zeros(round(total / FPS * SR), 'f4')
        for t, x in s.a: i = round(t * SR); x = x[:len(y) - i]; y[i:i + len(x)] += x
        (W / 'a.f32').write_bytes(y.tobytes())
        M = [';FFMETADATA1']; s.marks = sorted(s.marks); assert len(s.marks) == len(장이름), (s.marks, 장이름)
        for i, ((t, old), n) in enumerate(zip(s.marks, 장이름)): M += ['[CHAPTER]', 'TIMEBASE=1/1000', f'START={round(t * 1000)}', f'END={round((s.marks[i + 1][0] if i + 1 < len(s.marks) else s.t) * 1000)}', 'title=' + re.sub(r'([=;#\\])', r'\\\1', f'{i + 1}. ' + (n or re.sub(r'^\d+\. ', '', old)))]
        (s.out / f'{s.name}_장.txt').write_text('\n'.join(M) + '\n', encoding='utf-8', newline='\n'); o = s.out / f'{s.name}.mp4'
        run(ff, '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', W / 'list.txt', '-f', 'f32le', '-ar', SR, '-ac', '1', '-i', W / 'a.f32', '-i', s.out / f'{s.name}_장.txt', '-map', '0:v', '-map', '1:a', '-map_chapters', '2', '-c:v', 'copy', '-af', 'alimiter=limit=0.794:attack=5:release=50:level=false', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', o)
        o.with_suffix('.srt').write_text('\n\n'.join(f'{i}\n{stamp(a)} --> {stamp(b)}\n{x}' for i, (a, b, x) in enumerate(sorted(s.subs), 1)) + '\n', encoding='utf-8', newline='\n')
        pts = sorted(float(x.strip(',')) for x in run(fp, '-v', 'error', '-select_streams', 'v', '-show_entries', 'packet=pts_time', '-of', 'csv=p=0', o).stdout.decode().split()); gap = np.diff(pts)
        seams = np.cumsum([n for _, n in parts])[:-1] / FPS; sheet = Image.new('RGB', (1288, 366 * len(seams)), 'white')
        for k, t in enumerate(seams):
            for j, d in enumerate((-.1, .1)):
                g = Image.open(__import__('io').BytesIO(run(ff, '-v', 'error', '-ss', f'{t + d:.3f}', '-i', o, '-frames:v', '1', '-vf', 'scale=640:-1', '-f', 'image2', '-c:v', 'png', '-').stdout)); sheet.paste(g, (j * 648, k * 366))
        sheet.save(s.out / f'{s.name}_이음매.jpg', quality=82)
        빠짐 = total - len(pts); 본디 = sum(any(v[0] == 'src' and v[1] <= h < v[2] for v in s.v) for h in s.hole); 튐 = int((gap > .034).sum())
        ok = 빠짐 == 본디 and 튐 <= 본디 and gap.max() < .068 and gap.min() > .033 and len(sps) == 1
        print(f'{s.name}: {s.t // 60:.0f}:{s.t % 60:04.1f} · 프레임 {len(pts)}/{total}(낸 영상부터 빠진 {본디}) · 머리 정보 {len(sps)}가지 · 자막 {len(s.subs)} · 장 {len(s.marks)} · {"통과" if ok else "걸림"}')
        if ok: [p.unlink() for p in W.iterdir()]; W.rmdir()
        return ok


def 판(p, t=None):   # 한 장면의 화면 값(YUV 4:2:0)을 바꾸지 않고 읽는다 — RGB를 거치면 반올림으로 배경이 한 단계 달라진다
    return np.frombuffer(run(ff, '-v', 'error', *(('-ss', f'{t:.3f}') if t is not None else ()), '-i', p, '-frames:v', '1', '-pix_fmt', 'yuvj420p', '-f', 'rawvideo', '-').stdout, 'u1')

def 칠(g, 꼴, r):   # 강조가 닿는 화소만 바꾼다
    H, N = 1080, 1920 * 1080; Y, C = g[:N].reshape(H, 1920).astype('f4'), [g[N + k * N // 4:N + (k + 1) * N // 4].reshape(540, 960).astype('f4') for k in (0, 1)]
    if 꼴 == '띠':   # 노란 형광펜(255, 237, 148) — 글은 그대로 비친다
        M = np.zeros((H, 1920), 'f4'); M[r[1]:r[3], r[0]:r[2]] = 1; y, u, v = 232.2, 80.5, 144.3; m = M[::2, ::2]; k = Y[::2, ::2] / 255
        Y = np.where(M > 0, Y * y / 255, Y); C = [np.where(m > 0, c + (w - 128) * k, c) for c, w in zip(C, (u, v))]
    else:
        im = Image.new('L', (3840, 2160)); d = ImageDraw.Draw(im); q = [2 * x for x in r]
        d.line([(q[0], q[3]), (q[2], q[3])], fill=255, width=10) if 꼴 == '밑줄' else d.rounded_rectangle(q, 16, outline=255, width=10)
        M = np.asarray(im.resize((1920, 1080), Image.BOX), 'f4') / 255; m = np.asarray(im.resize((960, 540), Image.BOX), 'f4') / 255; y, u, v = 107.9, 99.0, 214.4   # 빨강(229, 57, 53)
        Y = Y + (y - Y) * M; C = [c + (w - c) * m for c, w in zip(C, (u, v))]
    return np.concatenate([np.clip(np.rint(x), 0, 255).astype('u1').ravel() for x in (Y, *C)])


def 편25(s):   # 2-5: 끝에 전체 정리(wd0901)를 앞세우고 지금 끝말을 잇는다
    s.그대로(0, 2964.2); s.end = s.sub[-2][1]; s.크기('xd0401'); im = s.그림(3000); s.marks = [m for m in s.marks if not m[1].startswith('4. 맺음')]
    s.marks.append((s.t, '마무리')); s.말(1.9, 'wd0901'); q = s.말(1.4, 'xd0401'); a = q('적을 자리가 없었어요'); b = q('여러분 자료로')
    s.멈춤(im, s.end + 1, [(a, b, '칸', (790, 662, 1001, 740))])
    return [None] * 8 + ['새로 들여온 설비의 자료 보기', None, None, None]

def 편28(s):   # 2-8: 중간의 「끝으로 …」 한 문장을 바꾸고, 끝에 전체 정리를 넣는다
    T = s.at('wn0801'); a, b, x, (S, t) = s.cut('wn0801', '', '넣어 볼게요.'); 다음 = T + S[t.index('나중에 보전팀에서')]
    s.그대로(0, 1772.4); s.end = s.t - 1772.4 + 1771.203; s.크기('xg0504'); s.말(2.0, 'zg0004'); s.멈춤(s.그림(1772.4), s.end + .95 - .1)
    old = s.sub; s.sub = [[다음, z, w[len(x):].strip()] if y == T else [y, z, w] for y, z, w in old]; s.그대로(다음 - .1, 2641.4); s.sub = old
    s.end = s.t - 2641.4 + 2640.731; s.marks.append((s.t, '마무리')); s.말(1.9, 'zg0001'); s.말(.85, 'wn0803', '이번에 매핑 표를', '봤고요.'); s.말(1.1, 'zg0002'); q = s.말(.85, 'xg0504', '그런데 이번에 매핑', '더하면 됐죠.')
    강 = (q('딱 한 줄이었어요'), q('8호기를 더할 때가'), '칸', (1352, 760, 1600, 800))
    s.말(1.2, 'wn0803', '나중에 여러분'); s.말(.85, 'zg0003'); s.말(.85, 'xg0504', '새 설비 자료가'); s.화면(2641.4, 2652.4); s.멈춤(s.그림(2652.4), s.end + 1, [강])
    return [None] * 6 + ['같은 원자료를 다시 넣어 보기', '새로 받은 자료 보기', None, None, None, '질문 다섯을 다시 묻기', None]

def 편34(s):   # 3-4: 중간 정리(ca1001 ~ ca1003 앞)를 빼고 끝으로 옮긴다
    M = s.at('ca1001'); N = s.at('ca1002'); s.그대로(0, 2670.4); s.그대로(2783.7, 3921.9); s.end = s.t - 3921.9 + 3921.047; s.marks = [m for m in s.marks if not m[1].startswith('10. 오늘')]
    g = lambda n: 판(TAKE / f'{n}.jpg'); s.크기('xa0214')
    s.말(1.3, 'xa0214', '그럼 이제', '있겠죠.'); q = s.말(.95, 'xa0214', '지금 정비', '시작하시면 됩니다.'); s.멈춤(g('000093'), s.end + .9, [(q('그리고 쿨러 팬'), q('나중에 VS Code'), '띠', (351, 978, 1569, 1058))], True)
    s.marks.append((s.t, '마무리')); s.말(1.9, 'za0001'); q = s.말(.9, 'ca1001'); 카드 = s.cut('ca1001', '팬 최대 운전은 우리가')[0] + 1.0
    시작 = q('팬 최대 운전은 우리가') - s.cut('ca1001', '팬 최대 운전은 우리가')[0]; s.멈춤(g('000019'), 시작 + 카드, [(q('팬을 30시간째'), q('미리 답을'), '띠', (351, 756, 1569, 852))], True)
    s.화면(M + 카드, M + 42.0); s.멈춤(s.그림(M + 42.0), s.end + .9 + s.cut('xa0214', '쿨러 팬', '옮겼어요.')[1] - s.cut('xa0214', '쿨러 팬', '옮겼어요.')[0] + .9)
    s.말(.9, 'xa0214', '쿨러 팬', '옮겼어요.'); s.end = s.t - .0; b = s.cut('ca1002', '', '정했고요.')[1]; s.말(0, 'ca1002', '', '정했고요.'); s.화면(N, N + b + .3)
    s.말(1.1, 'ca1003', '매뉴얼에 글로만', '나오겠죠.'); s.말(.9, 'xa0214', '그럼 다음 시간에는'); s.멈춤(s.그림(2765), s.end + 1)
    return [None] * 12

def 편37(s):   # 3-7: 중간 정리(cj1101 · cj1102)를 빼고 끝으로 옮긴다 — 1호기 화면을 짚던 말은 새 문장으로
    s.그대로(0, 2871.9); s.그대로(2986.2334, 3594.0); s.end = s.t - 3594.0 + 3593.211; s.marks = [m for m in s.marks if not m[1].startswith('11. 오늘')]; s.크기('xj0112')
    s.말(1.3, 'xj0112', '', '요청을 해야 합니다.'); 장 = s.end + .9; s.말(1.9, 'zj0001'); s.말(.8, 'cj1101', '코드는 Codex가'); s.말(1.0, 'zj0002'); s.말(.85, 'cj1102', '생산 차질은', '확인했고요.'); s.말(.85, 'zj0003')
    q = s.말(1.2, 'xj0112', '이번에 2호기', '적어 두시면 됩니다.'); s.말(1.6, 'cj1103'); s.marks.append((장, '마무리'))
    s.멈춤(s.그림(3650), s.end + 1, [(q('손본 건'), q('여러분도 다른'), '밑줄', (869, 806, 1135, 832))])
    return [None] * 12

if __name__ == '__main__':
    소리 = '--소리만' in sys.argv; sys.argv = [x for x in sys.argv if x != '--소리만']; O = Path(sys.argv[1]).resolve(); O.mkdir(parents=True, exist_ok=True); want = sys.argv[2:] or ['25', '28', '34', '37']; bad = 0
    P = {'25': '최종_2회차/실전반_02회차_06_2덧_실습_새설비넓히기', '28': '최종_2회차/실전반_02회차_07덧_실습_새설비더하기', '34': '최종_3회차/실전반_이은판/실전반_03회차_05덧_실습_원인이다른SOP더하기', '37': '최종_3회차/실전반_이은판/실전반_03회차_06덧_실습_다음경보에같은기능'}
    for k in want: s = 편(FILM / (P[k] + '.mp4'), O); 이름 = globals()['편' + k](s); bad += not (s.소리만() if 소리 else s.굽기(이름))
    sys.exit(bool(bad))
