"""다운로드 폴더 창 사진. 진짜 탐색기 창을 찍은 뒤, 사용자의 폴더 이름이 보이는 자리(왼쪽 바로 가기 · 주소의 앞부분)와 미리 보기 칸을 걷어 「내 PC › 다운로드」의 파일 목록만 남긴다.
파일은 이름과 때만 보이는 것이라 빈 파일로 두지 않고 진짜 그 .bpmn을 복사해 둔다. 파일들 = [(이름, 원본 경로, 고친 때 'YYYY-MM-DD HH:MM')] — 위에 올 것부터."""
import datetime, os, shutil, tempfile
from pathlib import Path
from PIL import ImageDraw, ImageFont
from 창찍기 import 탐색기, 바탕, 붙이기
import time


def 폴더창(파일들, 폭=1100, 줄여백=0, 목록폭=None):
    d = Path(tempfile.mkdtemp(prefix='hyd폴더_')) / '다운로드'; d.mkdir()
    try:
        for 이름, 원본, 때 in 파일들:
            f = d / 이름; shutil.copy(원본, f); t = datetime.datetime.strptime(때, '%Y-%m-%d %H:%M').timestamp(); os.utime(f, (t, t))
        with 탐색기(d, 1700, 620) as w:
            for _ in range(8):      # 창이 막 떴을 때는 제목 줄이 아직 안 그려져 까맣게 찍힌다 — 밝아질 때까지 다시 찍는다
                im = w.찍기()
                if sum(im.getpixel((900, 12))) > 450: break
                w.쉼(.8)
            else: raise SystemExit('탐색기 제목 줄이 까맣다')
    finally: time.sleep(.5); shutil.rmtree(d.parent, ignore_errors=True)
    높 = 200 + 40 * max(3, len(파일들)) + 60; W, 왼 = 폭, 201; 나 = im.crop((0, 0, W, 높)); g = ImageDraw.Draw(나)
    나.paste(im.crop((im.width - 180, 0, im.width, 50)), (W - 180, 0))                                   # 창 단추 셋
    g.rectangle([0, 171, W, 높], fill=(255, 255, 255)); 나.paste(im.crop((왼, 171, min(왼 + W - 40, 1310), 높 - 30)), (24, 171))      # 파일 목록
    줄색 = im.getpixel((246, 82)); g.rectangle([250, 56, W, 108], fill=줄색); f1 = ImageFont.truetype('C:/Windows/Fonts/malgun.ttf', 18)
    g.rounded_rectangle([254, 62, W - 282, 100], 6, fill=(250, 252, 254)); g.text((274, 70), '내 PC   ›   다운로드', fill=(32, 32, 32), font=f1)
    g.rounded_rectangle([W - 270, 62, W - 16, 100], 6, fill=(250, 252, 254)); g.text((W - 254, 70), '다운로드 검색', fill=(110, 110, 110), font=f1)
    g.line([0, 높 - 1, W, 높 - 1], fill=(190, 200, 210)); g.line([0, 0, 0, 높], fill=(190, 200, 210)); g.line([W - 1, 0, W - 1, 높], fill=(190, 200, 210)); return 나
