# -*- coding: utf-8 -*-
"""원고의 사진마다 상자와 번호를 그려 이어 붙인 그림을 남긴다. 상자가 글자를 지나거나 번호가 단추 글자를 덮는지 브라우저 없이 본다(폭 · 넘침은 가이드검사.py가 잰다). 원고가 쓰지 않는 사진도 끝에 적는다.
  <py> 상자미리보기.py <원고 파일 이름> <나갈 폴더> 2400        마지막 값은 그림 한 장의 높이(px)"""
import importlib.util, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
W = Path(__file__).resolve().parent; sys.path.insert(0, str(W))
sp = importlib.util.spec_from_file_location('m', W / sys.argv[1]); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
import 수업가이드 as K
rec = []; old = K.Guide.shot
def shot(self, name, alt, boxes=(), crop=None, number=True): rec.append((self.n + 1 if self.n else 0, name, alt, list(boxes), crop, number)); return old(self, name, alt, boxes, crop, number)
K.Guide.shot = shot; g = m.guide(); NO = g.no; used = {r[1] for r in rec}
f = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 20); cap = ImageFont.truetype('C:/Windows/Fonts/malgun.ttf', 17); tiles = []
for n, name, alt, boxes, crop, number in rec:
    im = Image.open(W / '장면' / (NO + '/' + name + '.webp' if '/' not in name else name + '.webp')).convert('RGB'); x1, y1, x2, y2 = crop or (0, 0, *im.size); im = im.crop((x1, y1, x2, y2)); shown = min((x2 - x1) * 1.25, 1020) / (x2 - x1); im = im.resize((round(im.width * shown), round(im.height * shown)), Image.LANCZOS); d = ImageDraw.Draw(im)
    for i, b in enumerate(boxes, 1):
        a, t, c, e = [(v - o) * shown for v, o in zip(b[:4], (x1, y1, x1, y1))]; mark = b[4] if len(b) > 4 else i; side = b[5] if len(b) > 5 else 'r' if x2 - b[2] > (x2 - x1) * .05 else 'l' if b[0] - x1 > (x2 - x1) * .05 else 'c'
        d.rounded_rectangle([a, t, c, e], 7, outline=(224, 32, 32), width=3)
        if number and mark:
            my = (t + e) / 2; px, py = {'r': (c + 8, my - 12), 'l': (a - 33, my - 12), 'c': (c - 16, t - 3)}[side[0]]; d.ellipse([px, py, px + 25, py + 25], fill=(224, 32, 32), outline='white'); d.text((px + 7, py - 1), str(mark), fill='white', font=f)
    T = Image.new('RGB', (1030, im.height + 52), 'white'); T.paste(im, (0, 0)); ImageDraw.Draw(T).text((4, im.height + 4), f'[{n}단계] {name}  {alt}'[:95], fill=(40, 60, 120), font=cap); tiles.append(T)
out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True); k = int(sys.argv[3]); page = []; h = 0; no = 0
def flush():
    global page, h, no
    if page:
        no += 1; P = Image.new('RGB', (1030, h), '#dddddd'); y = 0
        for t in page: P.paste(t, (0, y)); y += t.height
        P.save(out / f'미리_{no:02d}.jpg', quality=88); page = []; h = 0
for t in tiles:
    if h + t.height > k: flush()
    page.append(t); h += t.height
flush(); print(no, '장', len(tiles), '사진'); print('안 쓴 사진', sorted(x.stem for x in (W / '장면' / NO).glob('*.webp') if x.stem not in used))
