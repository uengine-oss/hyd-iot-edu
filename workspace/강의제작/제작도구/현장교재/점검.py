"""찍지 않고 하는 가벼운 점검: 장마다 그림 함수를 불러 보고, 그림의 번호와 노트의 번호가 짝이 아닌 장, 설명이 넘친 장, 그림 밖으로 나간 글, 그림 가장자리에서 잘리는 도형을 알린다(파워포인트는 그림 밖을 잘라 낸다 — 미리보기.py에는 보이지 않는다). 쓰는 법: <py> 점검.py [<벌> …](없으면 모두)"""
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import 틀  # noqa: E402
import 원고 as 원고틀  # noqa: E402
나쁨 = 0
찍힌, 원래 = [], 틀.아이콘


def 엿듣기(이름, *a, **k):          # 번호()가 그림에 찍는 번호를 모은다 — 노트의 [1]과 짝인지 보려고
    if str(이름).startswith('number-'):
        찍힌.append(int(str(이름)[7:]))
    return 원래(이름, *a, **k)


틀.아이콘 = 엿듣기


def 잘림(e, dx=0.0, dy=0.0, s=1.0):
    """동그라미와 네모 가운데 그림(1200 × 511) 밖으로 나간 것. 흰 테두리는 잘려도 보이지 않아 세지 않는다."""
    for m in re.finditer(r'(translate|scale)\(([^)]*)\)', e.get('transform', '')):
        v = [float(a) for a in re.split(r'[ ,]+', m[2].strip())]
        if m[1] == 'translate':
            dx, dy = dx + v[0] * s, dy + (v[1] if len(v) > 1 else 0) * s
        else:
            s *= v[0]
    수 = lambda k: float(e.get(k, 0))      # noqa: E731
    k, b = e.tag, None
    if k == 'circle':
        b = 수('cx') - 수('r'), 수('cy') - 수('r'), 수('cx') + 수('r'), 수('cy') + 수('r')
    elif k == 'rect':
        b = 수('x'), 수('y'), 수('x') + 수('width'), 수('y') + 수('height')
    테 = float(e.get('stroke-width', 0)) * s / 2 if e.get('stroke', 'none') != 'none' else 0
    if b and (테 or e.get('fill', 'none').upper() not in ('#FFFFFF', 'NONE')):
        밖 = max(-(b[0] * s + dx - 테), -(b[1] * s + dy - 테), b[2] * s + dx + 테 - 틀.W, b[3] * s + dy + 테 - 틀.H)
        if 밖 > .6:
            yield k, round(b[0] * s + dx), round(b[1] * s + dy), 밖
    for c in e:
        yield from 잘림(c, dx, dy, s)


for 벌 in sys.argv[1:] or 원고틀.벌들():
    원, 그 = 원고틀.읽기(벌), 원고틀.그림(벌)
    for n, 장 in enumerate(원.장들, 1):
        if 장.get('꼴'):
            continue
        if not 장.get('그림'):
            나쁨 += 1
            print(f'{벌} {n}장 「{장["제목"]}」: 아직 지은 것이 없다(꼴도 그림도 안 적힘)')
            continue
        찍힌.clear()
        f = getattr(그, 장['그림'])(장)
        노 = [int(x) for x in re.findall(r'\[(\d)\]', ' '.join(장['노트']))]
        if set(찍힌) != set(노) or 노 != sorted(노):
            나쁨 += 1
            print(f'{벌} {n}장 {장["그림"]}: 번호가 짝이 아니다 — 그림 {sorted(set(찍힌))}, 노트 {노}')
        for k, x, y, 밖 in 잘림(ET.fromstring('<g>' + '\n'.join(f.body) + '</g>')):
            나쁨 += 1
            print(f'{벌} {n}장 {장["그림"]}: 그림 가장자리에서 {밖:.1f}칸 잘림 — {k} ({x}, {y})')
        for s, (t, d, al, *_) in zip(f.items, f.styles):
            글, 자리 = s.rsplit(' | ', 1)
            x, y, w = map(float, 자리.split(','))
            제, 설 = (글.split(' | ') + [''])[:2] if ' | ' in 글 else (글.strip(' |'), '')
            아래 = y / 100 * 틀.H + 5 + (제.count(' // ') + 1 if 제.strip() else 0) * 틀.줄높이(t) + (설.count(' / ') + 1 if 설.strip() else 0) * 틀.줄높이(d)
            if x + w / 2 > 101.5 or x - w / 2 < -1.5 or 아래 > 틀.H + 6:
                나쁨 += 1
                print(f'{벌} {n}장 {장["그림"]}: 밖으로 나감 — {글.strip()[:50]} (x {x - w / 2:.0f}~{x + w / 2:.0f}%, 아래 {아래:.0f})')
for s in 틀.넘침:
    print('넘침', s)
print('나쁨', 나쁨 + len(틀.넘침))
