"""랩 가이드에 넣는 사진을 다루는 한 벌 — 회차마다 사진 목록(session4_guide_shots · session5_guide_shots …의 SHOTS)이 이 파일의 Shots를 만들어 쓴다.

목록의 꼴: 이름: (장면 폴더 번호, 구간, 프레임, 자르기, [테두리 …], 무슨 화면). 사진은 녹화 프레임 그대로 제작도구/가이드/장면/<번호>/<이름>.webp에 두고, 자르기와 테두리는 원본 좌표로 적는다.
구간이 PC면 실제 PC에서 따로 찍은 것이라 뽑기가 건드리지 않는다. 프레임 = 몇째(정수, -1은 맨 끝) 또는 비율(소수).
  <py> <목록 파일> 뽑기 <촬영 폴더(작업/촬영/vscode)> [이름 앞글자 …]   목록의 프레임을 webp로 옮긴다 — 다시 찍었을 때
  <py> <목록 파일> 보기 <그림.jpg> [이름 앞글자 …]                      자른 자리를 눈금 · 테두리와 함께 늘어놓는다 — 좌표를 고를 때
"""
from pathlib import Path
import sys

SCENES = Path(__file__).resolve().parents[1] / '가이드/장면'
PC = 'PC'
CODEX = (1345, 0, 1908, 0)      # 웹 VS Code 녹화 프레임에서 오른쪽 Codex 칸의 왼쪽 · 오른쪽 끝 — 자르기의 위아래만 바꿔 쓴다


def codex(top, bottom):
    return CODEX[0], top, CODEX[2], bottom


class Shots:
    """prefix = take 폴더 이름 앞머리(5회차 「t5_」). 여럿이면 앞엣것부터 찾는다 — 다시 찍은 구간을 먼저 쓴다(4회차 「t4b_」 · 「t4_」)."""

    def __init__(self, shots, prefix):
        self.shots, self.prefixes = shots, (prefix,) if isinstance(prefix, str) else prefix

    def path(self, name):
        return SCENES / self.shots[name][0] / f'{name}.webp'

    def photo(self, name):
        """가이드 오른쪽 칸에 넣는 사진 한 장(lab_guide.shot)."""
        import lab_guide as L
        _, _, _, crop, boxes, alt = self.shots[name]
        return L.shot(self.path(name), crop, boxes, alt)

    def extract(self, takes, starts=()):
        from PIL import Image
        done = 0
        for name, (_, take, at, *_) in self.shots.items():
            if take == PC or (starts and not name.startswith(tuple(starts))):
                continue
            frames = next(filter(None, (sorted((Path(takes) / f'{p}{take}' / 'frames').glob('*.jpg')) for p in self.prefixes)), None)
            if not frames:
                raise SystemExit(f'{name}: {" · ".join(p + take for p in self.prefixes)}에 프레임이 없습니다')
            source = frames[int(at * (len(frames) - 1)) if isinstance(at, float) else at]
            self.path(name).parent.mkdir(parents=True, exist_ok=True)
            Image.open(source).convert('RGB').save(self.path(name), quality=88)
            done += 1
        print(f'사진 {done}장 → {SCENES}')

    def preview(self, out, starts, wide=760, cols=4):
        """자른 자리마다 원본 좌표 눈금과 테두리를 얹어 한 장에 늘어놓는다."""
        from PIL import Image, ImageDraw
        cells = []
        for name, (_, _, _, crop, boxes, _) in self.shots.items():
            if starts and not name.startswith(tuple(starts)):
                continue
            x1, y1, x2, y2 = crop
            k = wide / (x2 - x1)
            im = Image.open(self.path(name)).convert('RGB').crop(crop).resize((wide, round((y2 - y1) * k)))
            d = ImageDraw.Draw(im)
            for x in range(-(-x1 // 100) * 100, x2, 100):
                d.line([((x - x1) * k, 0), ((x - x1) * k, im.height)], fill=(90, 140, 220))
                d.text(((x - x1) * k + 2, 0), str(x), fill=(220, 0, 180))
            for y in range(-(-y1 // 50) * 50, y2, 50):
                d.line([(0, (y - y1) * k), (wide, (y - y1) * k)], fill=(90, 140, 220))
                d.text((1, (y - y1) * k), str(y), fill=(220, 0, 180))
            for a, b, c, e in boxes:
                d.rectangle([(a - x1) * k, (b - y1) * k, (c - x1) * k, (e - y1) * k], outline=(230, 0, 0), width=3)
            cells.append((name, im))
        rows = [cells[i:i + cols] for i in range(0, len(cells), cols)]
        sheet = Image.new('RGB', (cols * (wide + 10), sum(max(im.height for _, im in r) + 24 for r in rows)), 'white')
        from PIL import ImageFont
        font, y = ImageFont.truetype('malgun.ttf', 15), 0
        for r in rows:
            for i, (name, im) in enumerate(r):
                ImageDraw.Draw(sheet).text((i * (wide + 10) + 4, y + 2), name, fill='red', font=font)
                sheet.paste(im, (i * (wide + 10), y + 22))
            y += max(im.height for _, im in r) + 24
        sheet.save(out, quality=88)
        print(out, sheet.size)

    def main(self, doc):
        if sys.argv[1:2] == ['뽑기'] and len(sys.argv) >= 3:
            self.extract(sys.argv[2], sys.argv[3:])
        elif sys.argv[1:2] == ['보기'] and len(sys.argv) >= 3:
            self.preview(sys.argv[2], sys.argv[3:])
        else:
            raise SystemExit(doc)
