"""리허설(TAKE_SHOTS=1)이 큐마다 남긴 화면에 그때 떠 있던 강조를 그려, 그 큐의 말과 함께 모아 본다 — 리허설이 통과해도 엉뚱한 자리를 짚고 있을 수 있어 그림을 말과 하나씩 맞대 본다.
쓰는 법: <py> 리허설보기.py <take 이름> <편> [칸 폭 640]   → <work>/<take>/모음_1.jpg, 모음_2.jpg …(한 장에 열두 칸)
칸마다: 큐 · 강조 뒤에 찍은 것인지 조작이 끝난 뒤인지, 화면, 큐의 말. 강조는 합성기(encode.py)가 그리는 자리에 그대로 그린다 — 전에는 여기서만 네모를 하나씩 그려, 합칠 때 큰 네모 하나로 뭉치는 것을 완성본을 볼 때까지 몰랐다(2026-12-26)."""
import json, sys, textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / '포털' / '촬영도구')); from encode import mark_extent
여기 = Path(__file__).resolve().parent; 일터 = (여기 / json.loads((여기 / 'config.json').read_text(encoding='utf-8'))['work']).resolve(); 배 = 1
take, 편 = sys.argv[1], sys.argv[2]; W = int(sys.argv[3]) if len(sys.argv) > 3 else 640; H = W * 9 // 16; 글높 = 96
말 = {c['id']: c['text'] for c in json.loads((여기.parent / f'{편}_큐.json').read_text(encoding='utf-8'))['cues']}
칸 = json.loads((일터 / take / 'shots.json').read_text(encoding='utf-8')); f, b = ImageFont.truetype('C:/Windows/Fonts/malgun.ttf', 15), ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 17)
for k in range(0, len(칸), 12):
    묶 = 칸[k:k + 12]; 장 = Image.new('RGB', (W * 3 + 40, ((len(묶) + 2) // 3) * (H + 글높 + 14)), 'white'); d = ImageDraw.Draw(장)
    for i, z in enumerate(묶):
        im = Image.open(일터 / take / 'shots' / z['file']).convert('RGB'); s = im.width / json.loads((일터 / take / "pointer-start.json").read_text(encoding="utf-8"))["viewport"][0]; g = ImageDraw.Draw(im, 'RGBA')
        for m in z['marks']:
            for r in mark_extent(m['shape'], m['rects'], s):
                if m['shape'] == 'band': g.rectangle(r, fill=(255, 214, 0, 90))
                elif m['shape'] == 'circle': g.ellipse(r, outline=(229, 57, 53), width=6)
                elif m['shape'] == 'underline': g.rectangle(r, fill=(229, 57, 53))
                else: g.rectangle(r, outline=(229, 57, 53), width=6)
        x, y = (i % 3) * (W + 20), (i // 3) * (H + 글높 + 14); 장.paste(im.resize((W, H), Image.LANCZOS), (x, y + 24)); d.rectangle([x, y + 24, x + W, y + 24 + H], outline=(180, 180, 180)); d.text((x, y), f"{z['cue']} {z['what']}", font=b, fill=(20, 60, 140))
        for j, l in enumerate(textwrap.wrap(말.get(z['cue'], ''), 46)[:4]): d.text((x, y + H + 28 + j * 18), l, font=f, fill=(40, 40, 40))
    나갈 = 일터 / take / f'모음_{k // 12 + 1}.jpg'; 장.save(나갈, quality=82); print(나갈)
