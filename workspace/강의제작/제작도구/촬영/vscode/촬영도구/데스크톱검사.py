"""데스크톱 장면(사진 엮기 · 데스크톱 녹화)이 든 합본 구간에서 두 가지를 잰다 — 붉은 테두리(컴퓨터 조작 표시가 화면에 든 프레임)와 화살표 뜀(촬영준비 「데스크톱 장면」).
사용(Git Bash, 이 폴더에서): FFMPEG=<ffmpeg> PYTHONUTF8=1 <py> 데스크톱검사.py <합본 폴더 이름> <첫 큐> <다음 큐> [--대조 <녹화> <초>] [--출력 <폴더>]
  잴 구간: 첫 큐 바로 앞 큐의 말 끝(첫 큐가 맨 앞이면 0초)부터 다음 큐의 말 시작까지(합성 기록 verification.json의 cue_timeline). 예: 06-1 1 · 2장은 wv0151 wv0351.
붉은 테두리: 프레임 바깥 100px 띠의 붉은 정도 = 평균 max(0, R − (G+B)/2)를 구간의 모든 프레임(30fps)에서 잰다. 같은 척도로 양성 대조(조작 표시의 붉은 빛이 든 녹화 —
  기본 <work>/사진/붉은빛_대조.mkv의 1초)를 재어, 그 절반을 넘는 프레임이 하나라도 있으면 불통과로 끝 코드 1을 낸다.
화살표 뜀: 이웃 프레임 차이(회색 > 40)가 화살표 두 개 몫(5,000점) 아래인 프레임 — 화살표만 움직였을 수 있는 프레임 — 에서, 바뀐 점을 4 × 4 칸으로 묶어 이어진 덩어리로 나누고
  원래 점 60개 이상인 덩어리(화살표만 한 덩어리 — 압축 잡티 · 녹임 중 흩어진 점은 빠진다)만 남겨 상자로 잰다: 뜀 = max(상자 폭 − 23, 상자 높이 − 32).
  80px 넘는 곳은 앞뒤 프레임을 <출력>/뜀_<초>_<px>.png로 남긴다. 펜 획 · 줄 칠함 · 글상자 줄이 늘어나는 프레임도 여기 걸리므로 이 수는 판정이 아니라 볼 곳이다 —
  작업자가 한 장씩 보고 화살표가 앞뒤 프레임에서 같은 자리인지 가른다. 화면이 크게 바뀐 프레임(사진 바뀜 · 녹임)은 따로 세어 시각만 찍는다.
남기는 것: <출력>(기본 <work>/<합본>/데스크톱검사)/뜀_*.png. 멈추는 때: 합본 · 합성 기록 · 큐가 없음, 대조 녹화가 없음, ffmpeg가 끝까지 읽지 못함."""
import json, subprocess, sys
from collections import deque
from pathlib import Path
import numpy as np
from PIL import Image
sys.stdout.reconfigure(encoding='utf-8')
from common import WORK, ffmpeg

W, H, FPS = 1920, 1080, 30
BAND, DIFF, ARROWS2, CELL, CLUMP, JUMP = 100, 40, 5000, 4, 60, 80


def fail(msg):
    sys.exit(f'데스크톱 검사 멈춤: {msg}')


def red(a):                                             # 바깥 100px 띠의 붉은 정도 — 띠만 잘라 센다(프레임 전체를 셈한 뒤 띠를 고른 것과 값 · 차례가 같다)
    parts = [a[:BAND], a[-BAND:], a[BAND:-BAND, :BAND], a[BAND:-BAND, -BAND:]]
    r = [np.clip(p[..., 0].astype(np.float32) - (p[..., 1].astype(np.float32) + p[..., 2].astype(np.float32)) / 2, 0, None).ravel() for p in parts]
    return float(np.concatenate(r).mean())


def frames(src, ss, t):                                 # 한 장씩(메모리를 아낀다)
    p = subprocess.Popen([ffmpeg(), '-v', 'error'] + (['-ss', f'{ss:.3f}'] if ss else []) + ['-t', f'{t:.3f}', '-i', str(src), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                         stdout=subprocess.PIPE)
    n = W * H * 3
    try:
        while True:
            b = p.stdout.read(n)
            if len(b) < n:
                break
            yield np.frombuffer(b, np.uint8).reshape(H, W, 3)
        if p.wait():
            fail(f'ffmpeg가 끝까지 읽지 못했다(끝 코드 {p.returncode}): {src}')
    finally:
        if p.poll() is None:
            p.kill(); p.wait()
        p.stdout.close()


def clump_jump(d):                                      # 화살표만 한 덩어리로 잰 뜀(px)과 상자. 덩어리가 없으면 (0, None)
    ys, xs = np.nonzero(d)                               # 바뀐 점 전체를 칸에 맞춘 상자가 문턱 안이면 그 안의 덩어리 상자도 문턱 안이다 — 덩어리 나누기를 건너뛴다
    x0, y0, x1, y1 = xs.min() // CELL * CELL, ys.min() // CELL * CELL, xs.max() // CELL * CELL + CELL - 1, ys.max() // CELL * CELL + CELL - 1
    whole = max(x1 - x0 + 1 - 23, y1 - y0 + 1 - 32)
    if whole <= JUMP:
        return int(whole), (int(x0), int(y0), int(x1), int(y1))
    cnt = d.reshape(H // CELL, CELL, W // CELL, CELL).sum(axis=(1, 3))
    occ, seen, comps = cnt > 0, np.zeros(cnt.shape, bool), []
    for y, x in zip(*np.nonzero(occ)):
        if seen[y, x]:
            continue
        q, cells = deque([(y, x)]), []
        seen[y, x] = True
        while q:
            cy, cx = q.popleft(); cells.append((cy, cx))
            for ny in (cy - 1, cy, cy + 1):
                for nx in (cx - 1, cx, cx + 1):
                    if 0 <= ny < cnt.shape[0] and 0 <= nx < cnt.shape[1] and occ[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True; q.append((ny, nx))
        if sum(int(cnt[c]) for c in cells) >= CLUMP:
            ys, xs = [c[0] for c in cells], [c[1] for c in cells]
            comps.append((int(min(xs)) * CELL, int(min(ys)) * CELL, int(max(xs)) * CELL + CELL - 1, int(max(ys)) * CELL + CELL - 1))
    if not comps:
        return 0, None
    box = (min(c[0] for c in comps), min(c[1] for c in comps), max(c[2] for c in comps), max(c[3] for c in comps))
    return max(box[2] - box[0] + 1 - 23, box[3] - box[1] + 1 - 32), box


def main(argv):
    opts, rest, i = {}, [], 0
    while i < len(argv):
        if argv[i] == '--대조':
            opts['대조'] = (Path(argv[i + 1]), float(argv[i + 2])); i += 3
        elif argv[i] == '--출력':
            opts['출력'] = Path(argv[i + 1]); i += 2
        else:
            rest.append(argv[i]); i += 1
    if len(rest) != 3:
        sys.exit(__doc__)
    name, first, nxt = rest
    D = WORK / name
    if not (D / 'verification.json').is_file():
        fail(f'합성 기록이 없다: {D / "verification.json"}')
    V = json.loads((D / 'verification.json').read_text(encoding='utf-8'))
    s2 = lambda t: (lambda m, s: int(m) * 60 + float(s))(*t.split(':'))
    tl = [(r['id'], s2(r['speech'][0]), s2(r['speech'][1])) for r in V['cue_timeline']]
    ids = [r[0] for r in tl]
    for c in (first, nxt):
        if c not in ids:
            fail(f'합성 기록에 큐 {c}가 없다')
    k = ids.index(first)
    start, end = (tl[k - 1][2] if k else 0.0), tl[ids.index(nxt)][1]
    if end <= start:
        fail(f'잴 구간이 비었다: {start:.2f} ~ {end:.2f}초')
    ctrl, at = opts.get('대조', (WORK / '사진' / '붉은빛_대조.mkv', 1.0))
    if not ctrl.is_file():
        fail(f'양성 대조 녹화가 없다: {ctrl} — 조작 표시의 붉은 빛이 든 녹화를 --대조 <녹화> <초>로 준다')
    pos = red(next(frames(ctrl, at, 0.05)))
    limit = pos / 2
    out = opts.get('출력', D / '데스크톱검사')
    out.mkdir(parents=True, exist_ok=True)
    print(f'잴 구간: {start:.2f} ~ {end:.2f}초({first} 앞 ~ {nxt} 말 시작). 양성 대조 {ctrl.name} {at}초: 붉은 정도 {pos:.2f} → 문턱 {limit:.2f}')
    reds, jumps, big, prev = [], [], [], None
    for i, f in enumerate(frames(D / V['output'], start, end - start)):
        ts = start + i / FPS
        reds.append((red(f), ts))
        g = (f[..., 0] * 0.299 + f[..., 1] * 0.587 + f[..., 2] * 0.114).astype(np.int16)
        if prev is not None:
            d = np.abs(g - prev) > DIFF
            n = int(d.sum())
            if n >= ARROWS2:
                big.append(ts)
            elif n:
                j, box = clump_jump(d)
                if j > JUMP:
                    jumps.append((j, ts, n, box))
                    Image.fromarray(np.hstack([prev, g]).astype(np.uint8)).resize((1920, 540)).save(out / f'뜀_{ts:07.2f}_{j}px.png')
        prev = g
    if not reds:
        fail('구간에서 프레임을 읽지 못했다')
    over = [r for r in reds if r[0] > limit]
    top = max(reds)
    print(f'붉은 테두리: 프레임 {len(reds)}개, 붉은 정도 최대 {top[0]:.2f}({top[1]:.2f}초) · 가장 작은 값 {min(reds)[0]:.2f}, 문턱 넘은 프레임 {len(over)}'
          + (' — 불통과: ' + ', '.join(f'{t:.2f}초' for _, t in over[:20]) if over else ' — 통과'))
    print(f'화살표 뜀: 화살표만 한 덩어리로 잰 뜀이 {JUMP}px 넘는 곳 {len(jumps)} — 볼 곳(그림 {out}/뜀_*.png, 화살표가 앞뒤에서 같은 자리면 뜀이 아니다)')
    for j, ts, n, box in sorted(jumps, key=lambda x: -x[0])[:15]:
        print(f'   {ts:.2f}초 · {j}px · 바뀐 점 {n} · 상자 {box}')
    print(f'화면이 크게 바뀐 프레임 {len(big)}개(사진 바뀜 · 녹임 — 뜀으로 세지 않음): ' + ', '.join(f'{t:.2f}초' for t in big[:30]) + (' …' if len(big) > 30 else ''))
    sys.exit(1 if over else 0)


if __name__ == '__main__':
    main(sys.argv[1:])
