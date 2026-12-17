"""이론 영상의 장마다 화면이 지금 덱의 장 그림과 같은지 맞댄다 — 덱 글 · 그림만 바뀌고 말은 그대로인 장은 낭독만 견주어서는 보이지 않아, 영상에 옛 그림이 남는다(통합반 1회차 6 · 46장, 2026-12-17).
언제: `회차영상.py 고침`이 스스로 부른다 — 시작할 때 낸 영상에서 덱이 바뀐 장을 찾아 다시 만들 장에 더하고, 끝날 때 만든 영상에 옛 그림이 없는지 본다. 낸 영상이 지금 덱과 맞는지만 볼 때는 아래 명령.
명령: <py> 덱그림대조.py <강조까지 입힌 영상.mp4> <대본.md>      # 영상 옆 ../_작업/영상_자막_기록의 시간표를 읽는다. 다른 장이 있으면 장 · 다른 점 % · 자리를 적고 종료 1
재는 법: 장이 시작한 뒤 여러 때(TIMES)의 화면과 장 그림에서 밝기가 60 넘게 다른 점의 비율을 재고 가장 작은 값을 쓴다 — 강조가 떠 있지 않은 때가 골라진다.
  1회차 70장에서 같은 장은 0.001% 이하, 덱이 바뀐 장은 0.66% 이상이었다(20초쯤 걸린다)."""
import io, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
HERE = Path(__file__).resolve().parent
if str(HERE.parent) not in sys.path: sys.path.insert(0, str(HERE.parent))
LIMIT, TIMES = 0.01, (1.0, 1.6, 2.4, 3.5, 5, 7, 10, 14, 19, 25)


def changed(mp4, script):
    """(잰 장 수, [(장, 다른 점 %, (x0, y0, x1, y1))]) — 지금 덱의 장 그림과 다른 장"""
    import 강의영상 as tool, 강조표시 as mark
    mp4 = Path(mp4).resolve(); ff = shutil.which('ffmpeg') or sys.exit('ffmpeg가 PATH에 없다')
    images = {int(p.stem.split('-')[1]): p for p in map(Path, tool.slide_images(tool.deck_of(Path(script))))}
    starts = sorted(mark.read_slides(mp4.parent.parent / '_작업' / '영상_자막_기록' / f'{mp4.stem}_시간표.md').items())
    ends = {a[0]: b[1] for a, b in zip(starts, starts[1:])}

    def one(x):
        no, a = x; want = np.asarray(Image.open(images[no]).convert('L').resize((1920, 1080), Image.LANCZOS), np.int16); best = None
        for t in TIMES:
            if best and a + t > ends.get(no, 1e9) - 0.3: break
            b = subprocess.run([ff, '-v', 'error', '-ss', f'{a + t:.2f}', '-i', str(mp4), '-frames:v', '1', '-f', 'image2pipe', '-c:v', 'png', '-'], capture_output=True).stdout
            if not b: break
            d = np.abs(np.asarray(Image.open(io.BytesIO(b)).convert('L'), np.int16) - want) > 60; r = float(d.mean() * 100)
            if best is None or r < best[0]: ys, xs = np.where(d); best = (r, (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())) if len(xs) else None)
            if r < LIMIT / 4: break
        if best is None: sys.exit(f'{mp4.name}: {no}장의 화면을 뽑지 못했다({a}초)')
        return no, best[0], best[1]
    with ThreadPoolExecutor(3) as ex: res = list(ex.map(one, starts))
    return len(res), [(n, round(r, 3), box) for n, r, box in res if r > LIMIT]


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); video, script = sys.argv[1:3]; sys.argv = sys.argv[:1]
    n, bad = changed(video, script)
    print(f'{Path(video).name}: 장 {n}개를 지금 덱과 맞댐 · 다른 장 {len(bad)}', *(f'\n  {no}장 다른 점 {r}% 자리 {box}' for no, r, box in bad))
    sys.exit(1 if bad else 0)
