"""검토자에게 줄 묶음: 현장 교재의 장 그림 · 화면 글 · 노트와, 그 교재가 압축한 온라인 회차의 화면 글 · 장 그림.
쓰는 법: <py> 검토묶음.py <나갈 폴더> <벌>=<그림 폴더(wNN.png)> … --온라인=02,03
온라인 장 그림은 영상 도구의 슬라이드 폴더에서 가져온다. 그 회차가 거기 없으면 뽑아 둔 폴더(s-NN.png)를 준다: --온라인=02,08=<폴더>"""
import re
import sys
from pathlib import Path
from PIL import Image
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import 원고 as 원고틀  # noqa: E402
import 글펼치기  # noqa: E402
ROOT = next(p for p in HERE.parents if (p / '.claude/skills/hyd-course-deck').is_dir())
W = ROOT / 'workspace/강의제작/제작도구'
나갈, 벌들 = Path(sys.argv[1]), [a.split('=', 1) for a in sys.argv[2:] if not a.startswith('--')]
온라인 = [x.partition('=')[::2] for a in sys.argv if a.startswith('--온라인=') for x in a[len('--온라인='):].split(',')]
나갈.mkdir(parents=True, exist_ok=True)
for 벌, 폴더 in 벌들:
    (나갈 / 벌).mkdir(exist_ok=True)
    글 = []
    for n, 장, 줄 in 글펼치기.줄들(원고틀.읽기(벌).장들):
        im = Image.open(Path(폴더) / f'w{n:02d}.png').convert('RGB')
        im.resize((1200, 675), Image.LANCZOS).save(나갈 / 벌 / f'{n:02d}.jpg', quality=88)
        글.append(f'\n## {n}장. {장["제목"].replace(" / ", " ")}')
        글 += [f'- {글자}' for k, 글자 in 줄 if not k.startswith('노트 ') and k != '제목']
        글.append('노트:')
        글 += [f'  {글자}' for k, 글자 in 줄 if k.startswith('노트 ')]
    (나갈 / f'{벌}_글.md').write_text('\n'.join(글), encoding='utf-8', newline='')
for n, 그림들 in 온라인:
    s = (W / f'온라인/decks/integrated/day{n}/통합반_{n}일차.md').read_text(encoding='utf-8')
    글 = []
    for b in re.split(r'\n(?=## SLIDE )', s)[1:]:
        머 = b.split('\n', 1)[0].replace('## SLIDE ', '')
        몸 = b.split('### 화면 내용', 1)[1].split('### 화면 구성')[0]
        줄 = []
        for ln in 몸.splitlines():
            if not ln.strip() or re.match(r'- (유형|그림|아이콘|기관|요소|자리|노트)\s*:', ln):
                continue
            줄.append(re.sub(r'\s*\|\s*[-\d.]+,[-\d.]+,[-\d.]+\s*$', '', ln))          # 요소 끝의 자리 숫자는 뺀다
        글.append(f'\n## {머}\n' + '\n'.join(줄))
    (나갈 / f'실제_{int(n)}회차_화면글.md').write_text('\n'.join(글), encoding='utf-8', newline='')
    그림들 = Path(그림들) if 그림들 else W / f'기존제작/tools/video/슬라이드/통합반_{n}일차'
    장 = sorted(그림들.glob('s-*.*'))
    if not 장:
        raise SystemExit(f'멈춤: 온라인 {n}회차 장 그림이 {그림들}에 없다 — bash $W/검사/렌더1.sh <그 회차 PPTX> <새 폴더>로 뽑아 --온라인={n}=<새 폴더>로 준다')
    for k in range(0, len(장), 12):
        시 = Image.new('RGB', (640 * 3 + 20, 370 * 4), '#555')
        for i, p in enumerate(장[k:k + 12]):
            시.paste(Image.open(p).convert('RGB').resize((640, 360), Image.LANCZOS), ((i % 3) * 650, (i // 3) * 370))
        시.save(나갈 / f'실제_{int(n)}회차_장그림{k + 1:02d}-{k + len(장[k:k + 12]):02d}.jpg', quality=86)
for p in sorted(나갈.glob('*')):
    print(p.name, p.stat().st_size // 1000, 'KB')
