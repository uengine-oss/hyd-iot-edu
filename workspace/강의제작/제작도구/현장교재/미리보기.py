"""자리를 잡는 동안 쓰는 가벼운 미리보기 — 그림(SVG)에 글을 얹어 헤드리스 크롬으로 한 번에 찍는다(파워포인트는 마지막에 본다).
쓰는 법: <py> 미리보기.py <벌> <나갈 폴더> [--장=3,5]   그림 장마다 pNN.png(1467 × 825). 표지 · 간지처럼 공용 빌더가 그리는 장은 찍지 않고 번호를 알린다"""
import re
import sys
import html
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import 틀  # noqa: E402
import 원고 as 원고틀  # noqa: E402
새꼴, B = sys.modules['새꼴'], 틀.B
벌, 나갈 = sys.argv[1], Path(sys.argv[2])
볼장 = {int(x) for a in sys.argv if a.startswith('--장=') for x in a[4:].split(',')} or None
원고, 그림 = 원고틀.읽기(벌), 원고틀.그림(벌)
(나갈 / 'figures').mkdir(parents=True, exist_ok=True)
S = 110                                    # 1인치 = 110칸 → 13.333 × 7.5인치가 1467 × 825
pt = lambda v: v / 72 * S                  # noqa: E731
LH = B.LINE_SPACING


def 글(s):
    s = html.escape(s)
    return re.sub(r'\*\*(.+?)\*\*', r'<b class="b">\1</b>', s)


쪽, 건너 = [], []
for 번, 장 in enumerate(원고.장들, 1):
    if 볼장 and 번 not in 볼장:
        continue
    if not 장.get('그림'):          # 표지 · 목차 · 간지 · 설명 장 · 퀴즈는 공용 빌더가 그린다
        건너.append(번)
        continue
    f = getattr(그림, 장['그림'])(장)
    f.write(나갈 / 'figures')
    svg = (나갈 / 'figures' / f.name).read_text(encoding='utf-8')
    top = 1.74
    o = [f'<div class="s"><div class="t">{글(장["제목"])}</div><div class="m">{글(장["메시지"])}</div><div class="h"></div>']
    if 장.get('자리'):
        for i, t in enumerate(원고.눈금):
            o.append(f'<div class="n{" on" if i + 1 in 장["자리"] else ""}" style="left:{(B.MX + B.CW - (len(원고.눈금) * 1.06 - .06) + i * 1.06) * S:.1f}px">{t}</div>')
    pw = B.CW
    o.append(f'<div style="position:absolute;left:{B.MX * S:.1f}px;top:{top * S:.1f}px;width:{pw * S:.1f}px">' + svg.replace('<svg ', f'<svg style="width:{pw * S:.1f}px;height:{pw * S * 새꼴.H / 새꼴.W:.1f}px;overflow:visible" ', 1) + '</div>')
    for 줄_, (t, d, a, tc, dc) in zip(f.items, f.styles):
        제, 설, 자 = re.split(r'\s*\|\s*', 줄_)
        nx, ny, nw = map(float, 자.split(','))
        w = pw * nw / 100
        x, y = B.MX + pw * nx / 100 - w / 2, top + pw * 새꼴.H / 새꼴.W * ny / 100
        조각 = ''
        if 제.strip():
            조각 += f'<div style="font-size:{pt(t):.1f}px;font-weight:700;color:{tc or 새꼴.NAVY}">' + 글(제.strip()).replace(' // ', '<br>') + '</div>'
        if 설.strip():
            조각 += f'<div style="font-size:{pt(d):.1f}px;color:{dc or (새꼴.MUTED if 제.strip() else 새꼴.NAVY)}">' + 글(설.strip()).replace(' / ', '<br>') + '</div>'
        mono = ';font-family:Consolas,&quot;Malgun Gothic&quot;' if 틀.코드꼴.match(제.strip().replace('**', '')) else ''
        o.append(f'<div class="l" style="left:{x * S:.1f}px;top:{y * S:.1f}px;width:{w * S:.1f}px;text-align:{dict(c="center", l="left", r="right")[a]}{mono}">{조각}</div>')
    쪽.append((번, '\n'.join(o) + '</div>'))
page = f'''<meta charset="utf-8"><style>body{{margin:0;font-family:"Malgun Gothic";color:{새꼴.NAVY}}} .s{{position:relative;width:1467px;height:825px;background:#fff;overflow:hidden;margin-bottom:10px}}
.t{{position:absolute;left:{(B.MX + .02) * S}px;top:42px;font-size:{pt(28):.1f}px;font-weight:700;white-space:nowrap}} .m{{position:absolute;left:{(B.MX + .02) * S}px;top:112px;font-size:{pt(15):.1f}px;color:{새꼴.MUTED};white-space:nowrap}}
.h{{position:absolute;left:{B.MX * S}px;top:158px;width:{B.CW * S}px;height:2px;background:{새꼴.GREY}}} .l{{position:absolute;box-sizing:border-box;padding:{.05 * S}px {.1 * S}px;line-height:{LH * 1.0};white-space:pre-wrap;word-break:keep-all}}
.l div{{line-height:{LH}}} b.b{{font-weight:700;color:#1B6EC2}} .n{{position:absolute;top:58px;width:110px;text-align:center;font-size:{pt(12):.1f}px;color:{새꼴.MUTED};border-bottom:6px solid {새꼴.GREY};padding-bottom:6px}} .on{{color:#1B6EC2;font-weight:700;border-color:#1B6EC2}}</style>''' + '\n'.join(h for _, h in 쪽)
p = 나갈 / f'미리_{벌}.html'
p.write_text(page, encoding='utf-8')
from playwright.sync_api import sync_playwright  # noqa: E402
with sync_playwright() as pw_:
    br = pw_.chromium.launch()
    pg = br.new_page(viewport={'width': 1467, 'height': 900})
    pg.goto(p.resolve().as_uri())
    for (번, _), el in zip(쪽, pg.query_selector_all('.s')):
        el.screenshot(path=str(나갈 / f'p{번:02d}.png'))
    br.close()
print('장', len(쪽), '넘침', 틀.넘침)
if 건너:
    print('찍지 않은 장(그림 장이 아니다):', 건너, '— 이 장들은 짓기.py로 지어 파워포인트에서 본다')
