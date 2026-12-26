"""합본번쩍임.py <영상 …> — 완성본을 처음부터 끝까지 한 장씩 훑어, 앞뒤가 비슷한데 1 ~ 4장(0.13초 안)만 밝기가 튄 자리를 낸다(하얀 번쩍임 · 뒤 화면이 한순간 비침). verify.py는 이런 자리를 재지 않는다. 20분 편에 2분쯤.
   낸 자리는 눈으로 본다 — 그리기 도구가 끄는 동안 바탕색을 바꾸는 것처럼 학생 화면에서도 생기는 것은 흠이 아니다(9회차 9-3).
   시험: 합본번쩍임.py 시험 → 지어낸 화면에 흰 장 하나를 끼워 잡는지, 화면이 통째로 바뀌는 자리는 잡지 않는지 본다"""
import os, subprocess, sys
import numpy as np
from common import ffmpeg
sys.stdout.reconfigure(encoding='utf-8'); W, H, 뜀 = 64, 36, 4


def 튄곳(A):      # A: (장, H*W) float. 앞 장 i-1과 뒤 장 i+k가 서로 가까운데 사이의 장들이 둘 모두에서 멀면 튄 것이다
    n = len(A); d1 = np.abs(A[1:] - A[:-1]).mean(axis=1); out = []; i = 1
    while i < n - 1:
        if d1[i - 1] > 6:
            for k in range(1, 뜀 + 1):
                if i + k >= n: break
                if np.abs(A[i + k] - A[i - 1]).mean() < 0.35 * np.abs(A[i:i + k] - A[i - 1]).mean(axis=1).min(): out.append((i, k, float(np.abs(A[i:i + k] - A[i - 1]).mean()))); i += k; break
        i += 1
    return out


def 재기(f):
    p = subprocess.Popen([ffmpeg(), '-v', 'error', '-threads', '2', '-i', f, '-vf', f'scale={W}:{H}:flags=area', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], stdout=subprocess.PIPE); L = []
    while (b := p.stdout.read(W * H * 3000)): L.append(np.frombuffer(b, dtype=np.uint8).reshape(-1, W * H).astype(np.float32))
    if p.wait(): raise SystemExit(f'{f}: 읽지 못했다')
    return np.concatenate(L)


if sys.argv[1:] == ['시험']:
    r = np.random.default_rng(1); 가, 나 = r.integers(40, 200, W * H).astype(np.float32), r.integers(40, 200, W * H).astype(np.float32); A = np.stack([가] * 30 + [나] * 30); assert not 튄곳(A), '화면이 바뀌는 자리를 잡았다'
    B = A.copy(); B[10] = 245; B[45:48] = 245; got = [(i, k) for i, k, _ in 튄곳(B)]; assert got == [(10, 1), (45, 3)], got; print('시험 통과', got); sys.exit()
if not sys.argv[1:]: raise SystemExit(__doc__)
for f in sys.argv[1:]:
    A = 재기(f); L = 튄곳(A); print(f"{os.path.basename(f)} · {len(A)}장 · 튄 곳 {len(L)} " + ' · '.join(f'{i / 30 // 60:.0f}:{i / 30 % 60:05.2f}({k}장, {v:.0f})' for i, k, v in L[:20]), flush=True)
