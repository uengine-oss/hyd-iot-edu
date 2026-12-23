"""밤새 잰 값의 그림 output/chart.html — 제공 파일, 고치지 않는다(python run.py chart <설비 번호 …>).

센서 하나가 그림 한 줄이고, 함께 보는 설비는 센서마다 같은 눈금으로 그린다.
    세로 점선 · 동그란 번호   그 설비의 경보가 울린 때
    가로 점선 「경보 기준」     감지 기준 표(app/features/detection_rules.csv)에 적힌 값
    가로 실선 「멈추는 값」     설비가 저절로 멈추는 값(data/model/graph.json의 센서에 적힌 limit)
    선의 양 끝에 적힌 숫자     밤이 시작할 때와 끝날 때의 값
"""
import json
import re
from datetime import datetime, timedelta

from app.ui.night_page import NAMES, alarm_chips, day_said, e, page, who
from app.utils import detect, nights

SPAN = {'TS1': 12, 'CE': 16, 'VS1': 0.8, 'TS4': 10, 'PS1': 20, 'FS1': 2, 'EPS1': 0.6, 'TS2': 12, 'FS2': 5}      # 눈금의 가장 좁은 폭 — 거의 그대로인 값이 크게 흔들려 보이지 않게
W, H, LEFT, RIGHT, TOP, FOOT, POINTS = 1160, 140, 150, 76, 26, 22, 420
HALO = 'stroke="#fff" stroke-width="5" paint-order="stroke"'      # 글이 선과 겹쳐도 읽히게
STYLE = '''
svg.plot{display:block;width:100%;height:auto;margin-top:6px;font-family:var(--font)} .flow+svg.plot,.note+svg.plot{margin-top:18px} svg.plot .at{visibility:hidden}
'''
HOVER = '''<script>
const plots=[...document.querySelectorAll('svg.plot')];
plots.forEach(s=>{const line=s.querySelector('polyline').points;s.dots=Array.from({length:line.numberOfItems},(_,k)=>line.getItem(k));
s.onpointermove=ev=>{const box=s.getBoundingClientRect(),x=(ev.clientX-box.left)*%d/box.width;plots.forEach(p=>{const d=p.dataset,a=p.querySelector('.at');
if(!p.dots.length)return;const n=p.dots.reduce((m,q)=>Math.abs(q.x-x)<Math.abs(m.x-x)?q:m),v=d.hi-(n.y-%d)/%d*(d.hi-d.lo),t=new Date(+d.begin+(n.x-%d)/%d*d.span);
a.style.visibility='visible';a.querySelector('line').setAttribute('x1',n.x);a.querySelector('line').setAttribute('x2',n.x);a.querySelector('circle').setAttribute('cx',n.x);a.querySelector('circle').setAttribute('cy',n.y);
const w=a.querySelector('text');w.setAttribute('x',n.x>%d?n.x-10:n.x+10);w.setAttribute('text-anchor',n.x>%d?'end':'start');w.setAttribute('y',n.y<60?n.y+22:n.y-10);
w.textContent=t.toLocaleTimeString('ko-KR',{hour:'2-digit',minute:'2-digit',hour12:false,timeZone:'Asia/Seoul'})+' · '+v.toFixed(d.digits)+' '+d.unit;});};
s.onpointerleave=()=>plots.forEach(p=>p.querySelector('.at').style.visibility='hidden');});
</script>''' % (W, TOP, H - TOP - FOOT, LEFT, W - LEFT - RIGHT, W - 300, W - 300)


def thin(rows):
    """5초마다의 값 → 그림에 찍을 점(1분쯤씩의 평균)."""
    size = max(1, len(rows) // POINTS)
    return [(rows[k][0], sum(r[1] for r in rows[k:k + size]) / len(rows[k:k + size])) for k in range(0, len(rows), size)]


def limits(asset):
    """그 설비의 그림에 가로로 그을 줄 — {센서: [(값, 이름)]}."""
    out, model = {}, nights.units()[asset]['model']
    for r in detect.load_rules():
        for tag, value in re.findall(r'\b([A-Z]{2,3}\d?)\s*[<>]=?\s*([\d.]+)', r['condition']) if r['model'] in ('', model) else ():
            if tag in NAMES and (float(value), '경보 기준') not in out.setdefault(tag, []):
                out[tag].append((float(value), '경보 기준'))
    for n in json.loads((nights.ROOT / 'data/model/graph.json').read_text(encoding='utf-8'))['nodes']:
        p = n['props']
        if str(p.get('id', '')).startswith(f'{asset}:') and p.get('limit') is not None:
            out.setdefault(p['tag'], []).append((float(p['limit']), '멈추는 값'))
    return out


def chart(assets, tags=None):
    begin, end = detect.night_span(nights.folder())
    span = (end - begin).total_seconds()
    x = lambda t: LEFT + (W - LEFT - RIGHT) * (datetime.fromisoformat(t) - begin).total_seconds() / span
    good = {asset: {tag: [r for r in rows if r[2] == 'good'] for tag, rows in nights.tags(asset).items() if tag in (tags or nights.tags(asset))} for asset in assets}
    for tag in tags or ():
        if not any(tag in d for d in good.values()):
            raise nights.NightError(f'값 기록에 {tag}가 없습니다. 있는 센서: {" · ".join(dict.fromkeys(t for a in assets for t in nights.tags(a)))}')
    drawn, lines = {a: {t: thin(rows) for t, rows in d.items()} for a, d in good.items()}, {a: limits(a) for a in assets}
    scale = {}
    for tag in {t for d in drawn.values() for t in d}:
        v = [value for d in drawn.values() for _, value in d.get(tag, [])] + [value for a in assets for value, _ in lines[a].get(tag, [])]
        middle, half = (min(v) + max(v)) / 2, max((max(v) - min(v)) * .56, SPAN.get(tag, 0) / 2)
        scale[tag] = (middle - half, middle + half)
    hours, t = '', begin.replace(minute=0, second=0, microsecond=0)
    while t <= end:
        hours += f'<text x="{x(t.isoformat()):.1f}" y="{H - 5}" font-size="13" fill="#3e4453" text-anchor="middle">{t.hour:02d}시</text>' if t >= begin else ''
        t += timedelta(hours=1)
    body = ''
    for asset in assets:
        mine, plots = [a for a in nights.alarms() if a['asset'] == asset], ''
        for tag in tags or nights.tags(asset):
            name, unit = NAMES.get(tag, (tag, ''))
            plots += plot(tag, name, unit, drawn[asset][tag], good[asset][tag], scale[tag], mine, lines[asset].get(tag, []), x, hours, begin, span) if tag in drawn[asset] else f'<p class="note">{e(name)}({e(tag)}) — 이 설비에는 이 센서가 없습니다.</p>'
        body += f'<div class="card">{who([{"asset": asset, "line": nights.units()[asset]["line"]}])}{alarm_chips(mine) if mine else "<p class=note>이 밤에 울린 경보가 없습니다.</p>"}{plots}</div>'
    p = nights.ROOT / 'output/chart.html'
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(page('밤새 잰 값', f'{day_said(nights.name())} · 동그란 번호가 경보가 울린 때이고, 선의 왼쪽과 오른쪽 끝에 적힌 숫자가 밤이 시작할 때와 끝날 때의 값입니다. 선에 마우스를 올리면 그때 값이 보입니다.', body + HOVER, more=STYLE), encoding='utf-8', newline='\n')
    return p


def plot(tag, name, unit, points, rows, scale, alarms, marks, x, hours, begin, span):
    """센서 하나의 그림."""
    lo, hi = scale
    y = lambda v: TOP + (H - TOP - FOOT) * (1 - (v - lo) / (hi - lo))
    digits = 1 if hi - lo >= 3 else 2
    out = f'<rect x="{LEFT}" y="{TOP}" width="{W - LEFT - RIGHT}" height="{H - TOP - FOOT}" fill="#fafbfd"/><line x1="{LEFT}" x2="{W - RIGHT}" y1="{H - FOOT}" y2="{H - FOOT}" stroke="#d5d9e2"/>'
    for a in alarms:
        at = x(a['time'])
        out += (f'<line x1="{at:.1f}" x2="{at:.1f}" y1="{TOP}" y2="{H - FOOT}" stroke="#13294b" stroke-width="1.2" stroke-dasharray="3 4"/><circle cx="{at:.1f}" cy="13" r="10.5" fill="#13294b"/>'
                f'<text x="{at:.1f}" y="17.5" font-size="12.5" font-weight="700" fill="#fff" text-anchor="middle">{e(a["alarm_id"])}</text>')
    for value, label in marks:
        stop = label == '멈추는 값'
        color, at = '#be123c' if stop else '#b45309', y(value)
        out += (f'<line x1="{LEFT}" x2="{W - RIGHT}" y1="{at:.1f}" y2="{at:.1f}" stroke="{color}" stroke-width="1.5"{"" if stop else " stroke-dasharray=\"6 4\""}/>'
                f'<text x="{LEFT - 10}" y="{at + 4.5:.1f}" font-size="13" font-weight="650" fill="{"#9f1239" if stop else "#8a4b06"}" text-anchor="end">{label} {value:g}</text>')
    line = ' '.join(f'{x(t):.1f},{y(v):.1f}' for t, v in points)
    out += f'<polyline points="{line}" fill="none" stroke="#4f46e5" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>'
    if rows:
        at = y(points[0][1])                                             # 밤이 시작할 때의 값 — 선 위에 적되, 그 자리에 가로줄이 지나가면 아래에 적는다
        crossed = lambda up, down: any(at - up < y(value) < at + down for value, _ in marks)
        under = crossed(23, -1) and not crossed(-1, 24) and at + 19 < H - FOOT
        out += f'<text x="{LEFT + 8}" y="{at + (19 if under else -8):.1f}" font-size="14" font-weight="600" fill="#3e4453" {HALO}>{points[0][1]:.{digits}f}</text>'
        t, v, _ = rows[-1]
        out += f'<circle cx="{x(t):.1f}" cy="{y(v):.1f}" r="4.5" fill="#4f46e5" stroke="#fff" stroke-width="2"/><text x="{x(t) + 10:.1f}" y="{y(v) + 5.5:.1f}" font-size="16" font-weight="750" fill="#141821" {HALO}>{v:.{digits}f}</text>'
    out += f'<g class="at"><line y1="{TOP}" y2="{H - FOOT}" stroke="#141821" stroke-width="1"/><circle r="4.5" fill="#fff" stroke="#4f46e5" stroke-width="2.5"/><text font-size="14.5" font-weight="700" fill="#141821" {HALO}></text></g>'
    return (f'<svg class="plot" viewBox="0 0 {W} {H}" role="img" aria-label="{e(name)}" data-lo="{lo}" data-hi="{hi}" data-begin="{int(begin.timestamp() * 1000)}" data-span="{int(span * 1000)}" data-digits="{digits}" data-unit="{e(unit)}">'
            f'<text x="0" y="17" font-size="16.5" font-weight="750" fill="#141821">{e(name)}</text><text x="{len(name) * 15 + 8 - name.count(" ") * 10}" y="17" font-size="13.5" fill="#3e4453">{e(tag)} · {e(unit)}</text>{out}{hours}</svg>')
