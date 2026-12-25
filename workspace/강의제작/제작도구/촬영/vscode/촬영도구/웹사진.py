"""앱 안 브라우저(Claude 앱의 브라우저 칸)에 뜬 웹 화면을 1920×1080 사진 한 장으로 잇는다 — 노션 · 지메일 · 드라이브처럼 로그인한 화면을 사진엮기.py의 재료로 쓸 때.
왜: 그 브라우저의 화면 사진은 1280×720이 끝이라, 그대로 늘리면 글자가 흐려진다. 화면을 1.5배로 키운 채 네 조각으로 나눠 찍어 이으면 글자가 또렷하다. 사용자의 크롬이나 주 화면을 쓰지 않는다.

찍는 법(그 탭에서 차례로):
  1. resize_window 1280 × 720
  2. javascript_tool — 조각마다 옮김 값만 바꾼다: (0, 0) → (-640, 0) → (0, -360) → (-640, -360)
       const e = document.documentElement; Object.assign(e.style, {transformOrigin: '0 0', width: '1280px', height: '720px', overflow: 'hidden', transform: 'translate(0px, 0px) scale(1.5)'})
  3. computer zoom, region [0, 0, 1280, 720] — 이 길만 PNG로 남는다(screenshot은 JPG라 글자 둘레가 번진다). 남은 파일 이름이 도구 답에 찍힌다
  4. 다 찍으면 e.removeAttribute('style')과 resize_window desktop으로 되돌린다
쓰는 법(저장소 루트):
  <py> …/웹사진.py <출력.png> <왼쪽 위> <오른쪽 위> <왼쪽 아래> <오른쪽 아래> [--가림 x,y,w,h[,#색]] … [--여유 0.006]
  --가림은 1920×1080 사진 px의 네모를 그 색으로 덮는다(색을 비우면 네모 왼쪽 위 바로 바깥 점의 색). 이메일 · 이름 · 다른 메일이 보이는 자리에 쓰고, 덮은 뒤 눈으로 본다.
  --여유는 겹치는 자리가 달라도 되는 비율(기본 0.002). 노션 표의 글자 줄은 조각마다 1픽셀 밀려 그려질 때가 있다(0.4%쯤) — 이음새(y = 360, x = 640)가 글자 줄 사이에 있는 것을 보고 준다.
멈추는 때: 조각이 1280×720이 아님, 겹치는 자리의 화면이 다름(찍는 사이 화면이 바뀜 — 다시 찍는다), 가릴 네모가 화면 밖."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageColor, ImageDraw

sys.stdout.reconfigure(encoding='utf-8')
W, H, w, h = 1920, 1080, 1280, 720
자리 = [(0, 0), (W - w, 0), (0, H - h), (W - w, H - h)]


def 멈춤(m): sys.exit(f'웹 사진 멈춤: {m} (웹사진.py)')


def 잇기(조각들, 여유=.002):
    im, 칠한 = Image.new('RGB', (W, H)), np.zeros((H, W), bool)
    for p, (x, y) in zip(조각들, 자리):
        a = Image.open(p).convert('RGB')
        if a.size != (w, h): 멈춤(f'{Path(p).name} 크기 {a.size} — 1280 × 720으로 다시 찍는다')
        겹침 = 칠한[y:y + h, x:x + w]
        if 겹침.any():
            다름 = np.abs(np.asarray(im, np.int16)[y:y + h, x:x + w] - np.asarray(a, np.int16)).max(axis=2)[겹침]
            if (다름 > 40).mean() > 여유: 멈춤(f'{Path(p).name}이 앞 조각과 겹치는 자리에서 다름({(다름 > 40).mean():.1%}) — 찍는 사이 화면이 바뀌었다')
        im.paste(a, (x, y)); 칠한[y:y + h, x:x + w] = True
    return im


def 가리기(im, 글):
    칸 = 글.split(',')
    if len(칸) not in (4, 5): 멈춤(f'가릴 네모 「{글}」 — x,y,w,h[,#색]')
    x, y, 폭, 높 = map(int, 칸[:4])
    if not (0 <= x and 0 <= y and 폭 > 0 and 높 > 0 and x + 폭 <= W and y + 높 <= H): 멈춤(f'가릴 네모가 화면 밖 — {글}')
    색 = ImageColor.getrgb(칸[4]) if len(칸) == 5 else im.getpixel((max(0, x - 1), max(0, y - 1)))
    ImageDraw.Draw(im).rectangle([x, y, x + 폭 - 1, y + 높 - 1], fill=색)


if __name__ == '__main__':
    a, 가림, 여유 = sys.argv[1:], [], .002
    if '--여유' in a: i = a.index('--여유'); 여유 = float(a[i + 1]); del a[i:i + 2]
    while '--가림' in a: i = a.index('--가림'); 가림.append(a[i + 1]); del a[i:i + 2]
    if len(a) != 5: sys.exit(__doc__)
    im = 잇기(a[1:], 여유)
    for g in 가림: 가리기(im, g)
    Path(a[0]).parent.mkdir(parents=True, exist_ok=True); im.save(a[0]); print(a[0], im.size, f'가린 곳 {len(가림)}')
