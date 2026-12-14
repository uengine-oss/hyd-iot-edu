"""노션 표지 새 판 — 홈 하나 · 회차 열하나(1500x600 PNG). 회차 번호를 크게, 그림은 회차마다 자란다. 글자는 번호뿐(제목은 쪽 제목이 맡는다).
노션은 쪽 위에서 가운데 띠만, 카드에서 거의 다 보이므로 볼 것은 세로 150~450 안에 둔다. 사용: <py> 표지만들기.py"""
import subprocess, sys
from pathlib import Path
H = Path(__file__).resolve().parent / 'assets/v2'
P = dict(k=('#0E5A50', '#8FE3D3'), a=('#3A2FA3', '#C3BCFF'), p=('#86380F', '#FFC594'), h=('#171C26', '#FFFFFF'))
def line(x1, y1, x2, y2, c, w=3, o=1): return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{w}" opacity="{o}"/>'
def dot(x, y, r, f, s=None): return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{f}"' + (f' stroke="{s}" stroke-width="3"' if s else '') + '/>'
def box(x, y, w, h, f, s=None, r=10): return f'<rect x="{x-w/2}" y="{y-h/2}" width="{w}" height="{h}" rx="{r}" fill="{f}"' + (f' stroke="{s}" stroke-width="3"' if s else '') + '/>'
NODES = [(960, 300), (1080, 215), (1090, 385), (1210, 290), (1225, 180), (1235, 405), (850, 200), (845, 400), (1340, 235), (1350, 350)]
EDGES = [(0, 1), (0, 2), (1, 3), (2, 3), (1, 4), (2, 5), (0, 6), (0, 7), (3, 8), (3, 9), (5, 9), (4, 8)]
def graph(n, bg, c, path=()):
    e = ''.join(line(*NODES[a], *NODES[b], c, 7 if (a, b) in path else 3, 1 if (a, b) in path else .45) for a, b in EDGES if a < n and b < n)
    on = {i for p in path for i in p}
    return e + ''.join(dot(*NODES[i], 20 if i in on or i == 0 else 14, c if i in on or i == 0 else bg, c) for i in range(n))
def loop(x, y, r, bg, c, k=3):
    import math
    s = f'<circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="{c}" stroke-width="3" opacity=".5"/>' + dot(x, y, r * .26, c)
    for i in range(k):
        t = -math.pi / 2 + 2 * math.pi * i / k; s += dot(x + r * math.cos(t), y + r * math.sin(t), r * .13, bg, c)
    return s
def flow(y, xs, bg, c, gate=None):
    s = ''.join(line(a, y, b, y, c, 3, .5) for a, b in zip(xs, xs[1:]))
    for i, x in enumerate(xs):
        s += (f'<rect x="{x-24}" y="{y-24}" width="48" height="48" fill="{c}" transform="rotate(45 {x} {y})"/>' if i == gate else dot(x, y, 18, bg, c) if i in (0, len(xs) - 1) else box(x, y, 92, 58, bg, c))
    return s
def art(n, bg, c):
    if n == 1: return graph(4, bg, c)
    if n == 2: return graph(7, bg, c)
    if n == 3: return graph(8, bg, c, ((0, 1), (1, 3)))
    if n == 4: return graph(10, bg, c, ((0, 2), (2, 5), (5, 9)))
    if n == 5: return loop(1120, 300, 128, bg, c, 3)
    if n == 6: return loop(1120, 300, 128, bg, c, 3) + ''.join(line(1248, 300, 1330, y, c, 3, .5) + box(1360, y, 60, 46, bg, c) for y in (215, 300, 385))
    if n == 7: return line(910, 300, 992, 300, c, 3, .5) + box(870, 300, 84, 110, bg, c) + ''.join(line(845, y, 895, y, c, 3) for y in (275, 300, 325)) + loop(1120, 300, 128, bg, c, 4)
    if n == 8: return line(1010, 300, 1200, 300, c, 3, .5) + loop(920, 300, 92, bg, c, 3) + loop(1290, 300, 92, bg, c, 3) + dot(1105, 300, 22, c)
    if n == 9: return flow(300, [860, 970, 1100, 1230, 1340], bg, c, 3)
    if n == 10: return flow(225, [860, 970, 1100, 1230, 1340], bg, c, 3) + flow(375, [860, 970, 1100, 1230, 1340], bg, c, 2)
    s = flow(300, [1040, 1150, 1270, 1370], bg, c, 2)
    return line(905, 300, 1022, 300, c, 3, .5) + loop(840, 300, 70, bg, c, 3) + s
def page(body, bg): return f'<!DOCTYPE html><meta charset="utf-8"><style>*{{margin:0}}body{{width:1500px;height:600px;background:{bg};overflow:hidden}}</style><svg width="1500" height="600" viewBox="0 0 1500 600">{body}</svg>'
def shot(name, doc):
    f = H / f'{name}.html'; f.write_text(doc, encoding='utf-8')
    subprocess.run([r'C:\Program Files\Google\Chrome\Application\chrome.exe', '--headless=new', '--disable-gpu', '--hide-scrollbars', '--window-size=1500,600', f'--screenshot={H / (name + ".png")}', f.as_uri()], check=True, capture_output=True)
    f.unlink()
for n in range(1, 12):
    bg, c = P['k' if n <= 4 else 'a' if n <= 8 else 'p']
    ticks = ''.join(f'<rect x="{116 + i * 34}" y="412" width="24" height="6" rx="3" fill="{c}" opacity="{1 if i < n else .25}"/>' for i in range(11))
    shot(f'{n:02d}', page(f'<text x="104" y="372" font-family="Bahnschrift" font-weight="600" font-size="230" fill="#fff">{n:02d}</text>{ticks}{art(n, bg, c)}', bg))
bg = P['h'][0]
shot('home', page('<g transform="translate(-660 0)">' + graph(7, bg, P['k'][1]) + '</g>' + line(590, 300, 640, 300, '#fff', 3, .35)
                  + '<g transform="translate(-330 0)">' + loop(1120, 300, 118, bg, P['a'][1], 3) + '</g>' + line(930, 300, 972, 300, '#fff', 3, .35)
                  + '<g transform="translate(150 0)">' + flow(300, [850, 955, 1070, 1160], bg, P['p'][1], 2) + '</g>', bg))
print(sorted(p.name for p in H.glob('*.png')))
