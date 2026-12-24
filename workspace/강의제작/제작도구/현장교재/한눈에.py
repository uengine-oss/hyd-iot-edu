"""한 벌의 장을 차례대로 한 장에 모은다. 쓰는 법: <py> 한눈에.py <벌> <그림 폴더(wNN.png)> <나갈.jpg>"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, str(Path(__file__).resolve().parent))
import 원고 as 원고틀  # noqa: E402
벌, 폴더, 나갈 = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
장들 = 원고틀.읽기(벌).장들
C, W, H, G, 머 = 5, 460, 259, 18, 34
줄 = (len(장들) + C - 1) // C
im = Image.new('RGB', (C * (W + G) + G, 줄 * (H + 머 + G) + G), '#EEF1F5')
d = ImageDraw.Draw(im)
f, 굵 = ImageFont.truetype('C:/Windows/Fonts/malgun.ttf', 17), ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 17)
for i, 장 in enumerate(장들):
    x, y = G + (i % C) * (W + G), G + (i // C) * (H + 머 + G)
    실습 = 장.get('구분') == '실습'
    t = f'{i + 1}. ' + 장['제목'].replace(' / ', ' ')
    while d.textlength(t, font=굵 if 실습 else f) > W - 4:
        t = t[:-2] + '…'
    d.text((x, y + 4), t, font=굵 if 실습 else f, fill='#1B6EC2' if 실습 else '#12284B')
    im.paste(Image.open(폴더 / f'w{i + 1:02d}.png').convert('RGB').resize((W, H), Image.LANCZOS), (x, y + 머))
    d.rectangle((x - 1, y + 머 - 1, x + W, y + 머 + H), outline='#C9D2DC')
im.save(나갈, quality=90)
print(나갈, im.size)
