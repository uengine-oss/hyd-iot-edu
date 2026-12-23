"""이 랩의 화면 — 밤새 잰 값의 그림, 나눠 맡긴 답, 회의에 낼 보고서. 제공 파일, 고치지 않는다."""
import html
import json
from datetime import datetime

from app.ui.theme import CSS, HEAD, TONE
from app.utils import nights

NAMES = {'TS1': ('유온', '℃'), 'CE': ('냉각 효율', '%'), 'VS1': ('팬 진동', 'mm/s'), 'TS4': ('캐비닛 온도', '℃'), 'PS1': ('토출 압력', 'bar'), 'FS1': ('유량', 'L/min'),
         'EPS1': ('모터 출력', 'kW'), 'TS2': ('쿨러 출구 유온', '℃'), 'FS2': ('냉각수 유량', 'L/min')}
SPAN = {'TS1': 12, 'CE': 25, 'VS1': 0.8, 'TS4': 10, 'PS1': 20, 'FS1': 2, 'EPS1': 0.6, 'TS2': 12, 'FS2': 5}      # 눈금의 가장 좁은 폭 — 거의 그대로인 값이 크게 흔들려 보이지 않게
W, H, L, POINTS = 1120, 118, 150, 420
e = lambda x: html.escape(str(x))


def page(title, sub, body, more=''):
    return f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>{e(title)}</title>{HEAD}<style>{CSS}{more}</style></head><body><main><h1>{e(title)}</h1><p class="sub">{sub}</p>{body}</main></body></html>\n'


def thin(rows):
    """5초마다의 값 → 그림에 찍을 점(몇 분씩의 평균)."""
    size = max(1, len(rows) // POINTS)
    return [(rows[k][0], sum(r[1] for r in rows[k:k + size]) / len(rows[k:k + size])) for k in range(0, len(rows), size)]


def chart(assets, tags=None):
    """설비마다 밤새 값의 그림 — 센서 하나가 한 줄이고, 경보가 울린 때에 세로선을 긋는다."""
    begin, end = nights_span()
    span = (end - begin).total_seconds()
    x = lambda t: L + (W - L - 20) * (datetime.fromisoformat(t) - begin).total_seconds() / span
    alarms, body = nights.alarms(), ''
    drawn = {asset: {tag: thin([r for r in rows if r[2] == 'good']) for tag, rows in nights.tags(asset).items() if tag in (tags or nights.tags(asset))} for asset in assets}
    for tag in tags or ():
        if not any(tag in d for d in drawn.values()):
            raise nights.NightError(f'값 기록에 {tag}가 없습니다. 있는 센서: {" · ".join(dict.fromkeys(t for a in assets for t in nights.tags(a)))}')
    scale = {}
    for tag in {t for d in drawn.values() for t in d}:                    # 함께 보는 설비는 센서마다 같은 눈금으로 그린다
        v = [x for d in drawn.values() for _, x in d.get(tag, [])]
        middle, half = (min(v) + max(v)) / 2, max((max(v) - min(v)) * .56, SPAN.get(tag, 0) / 2)
        scale[tag] = (middle - half, middle + half)
    for asset in assets:
        have, rows_html = nights.tags(asset), ''
        mine = [a for a in alarms if a['asset'] == asset]
        for tag in tags or have:
            if tag not in have:
                rows_html += f'<p class="note">{e(NAMES.get(tag, (tag,))[0])}({e(tag)}) — 이 설비에는 이 센서가 없습니다.</p>'
                continue
            pts, (lo, hi) = drawn[asset][tag], scale[tag]
            digits = 0 if hi - lo >= 10 else 1
            y = lambda v: 10 + (H - 32) * (1 - (v - lo) / (hi - lo))
            line = ' '.join(f'{x(t):.1f},{y(v):.1f}' for t, v in pts)
            marks = ''.join(f'<line x1="{x(a["time"]):.1f}" x2="{x(a["time"]):.1f}" y1="8" y2="{H - 20}" stroke="#be123c" stroke-width="1.6" stroke-dasharray="4 4"/>' for a in mine)
            hours = ''.join(f'<text x="{x_at:.1f}" y="{H - 4}" font-size="12.5" fill="#6b7280" text-anchor="middle">{h:02d}시</text>' for h, x_at in hour_marks(begin, end, x))
            name, unit = NAMES.get(tag, (tag, ''))
            rows_html += (f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="{e(name)}"><rect x="{L}" y="8" width="{W - L - 20}" height="{H - 28}" fill="#fafbff" stroke="#e7e9ef"/>{marks}'
                          f'<polyline points="{line}" fill="none" stroke="#4f46e5" stroke-width="2"/><text x="0" y="38" font-size="16" font-weight="700" fill="#141821">{e(name)}</text>'
                          f'<text x="0" y="58" font-size="13" fill="#6b7280">{e(tag)} · {e(unit)}</text><text x="{L - 8}" y="22" font-size="12.5" fill="#3e4453" text-anchor="end">{hi:.{digits}f}</text>'
                          f'<text x="{L - 8}" y="{H - 24}" font-size="12.5" fill="#3e4453" text-anchor="end">{lo:.{digits}f}</text>{hours}</svg>')
        said = ' · '.join(f'{a["time"][11:16]} {e(a["message"].split(" — ")[0])}' for a in mine) or '이 밤에 울린 경보가 없습니다'
        body += f'<h2>{e(asset)} · {e(nights.units()[asset]["line"])}</h2><p class="note">붉은 점선이 경보가 울린 때입니다 — {said}</p><div class="figure">{rows_html}</div>'
    p = nights.ROOT / 'output/chart.html'
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(page('밤새 잰 값', f'{nights.name()} 밤, 5초마다 잰 값을 1분쯤씩 묶어 그렸습니다.', body), encoding='utf-8', newline='\n')
    return p


def nights_span():
    from app.utils import detect
    return detect.night_span(nights.folder())


def hour_marks(begin, end, x):
    from datetime import timedelta
    t = begin.replace(minute=0, second=0, microsecond=0)
    while t <= end:
        if t >= begin:
            yield t.hour, x(t.isoformat())
        t += timedelta(hours=1)


def text_of(value):
    if isinstance(value, dict):
        return '<br>'.join(f'<b>{e(k)}</b> {text_of(v)}' for k, v in value.items())
    if isinstance(value, list) and value and not any(isinstance(v, (dict, list)) or len(str(v)) > 12 for v in value):
        return ' · '.join(e(v) for v in value)                          # 사건 번호처럼 짧은 것들은 한 줄에 잇는다
    if isinstance(value, list):
        return '<br>'.join(text_of(v) for v in value) or '없음'
    return e(value).replace('\n', '<br>')


def answers(sets, incidents):
    """나눠 맡긴 답과 한꺼번에 맡긴 답을 사건마다 나란히 — sets = [answers.json | alone.json 의 내용]."""
    head, body = '', ''
    for s in sets:
        done = sum(a['status'] == '답함' for a in s['answers'])
        head += f'<div class="fact"><span class="k">{e(s["how"])}</span> 사건 {done}/{len(s["answers"])}개에 답함 · {s["wall_seconds"]}초</div>'
    for i in incidents:
        cards = ''
        for s in sets:
            a = next((a for a in s['answers'] if a['incident'] == i['incident']), None)
            if a is None:
                continue
            rows = ''.join(f'<tr><th>{e(k)}</th><td>{text_of(v)}</td></tr>' for k, v in a['answer'].items() if k != '정비')
            work = '<br>'.join(f'{e(w["정비"])} <span class="tag info">{e(w["정비 시간"])}시간</span>' if '정비 시간' in w else f'{e(w["정비"])} <span class="tag warn">표준 작업 표에 없음</span>' for w in a['work']) or '없음'
            state = '' if a['status'] == '답함' else f'<p><span class="tag bad">끝내지 못함</span> {e(a.get("why", ""))}</p>'
            cards += f'<div class="card"><h3>{e(s["how"])}</h3>{state}<table class="pairs">{rows}<tr><th>정비</th><td>{work}</td></tr></table></div>'
        who = ' · '.join(dict.fromkeys(r['asset'] for r in i['rows']))
        body += f'<h2>사건 {i["incident"]} — {e(who)}</h2><p class="note">{" · ".join(e(r["time"][11:16] + " " + r["message"].split(" — ")[0]) for r in i["rows"])}</p><div class="side">{cards}</div>'
    color, back = TONE['info']
    p = nights.out('answers.html')
    p.write_text(page('사건마다 받은 답', f'{nights.name()} 밤, 사건 {len(incidents)}개', f'<div class="lead" style="color:{color};background:{back}"><div class="facts">{head}</div></div>{body}',
                      '.side{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:16px}.side .card{margin:0}'), encoding='utf-8', newline='\n')
    return p


def report(r):
    """회의에 낼 보고서 한 장 — r = output/nights/<밤>/report.json. 시간과 순서는 코드가 계산한 것이고, 글은 종합 에이전트가 썼다."""
    part = lambda title, rows: f'<h2>{e(title)}</h2>' + (rows or '<p class="note">없음</p>')
    tag = lambda v: f'<span class="tag {dict(zip(("미뤄도 된다", "미루면 안 된다"), ("ok", "bad"))).get(v, "warn")}">{e(v)}</span> ' if v else ''
    items = lambda values: ''.join(f'<div class="card">{text_of(v)}</div>' for v in values)
    def table(rows, why):
        if not rows:
            return ''
        return ('<table><tr><th>차례</th><th>설비</th><th>정비</th><th>정비 시간</th><th>' + why + '</th></tr>'
                + ''.join(f'<tr><td>{k}</td><td>{" · ".join(f"<span class=nb>{e(u)}</span>" for u in w["설비"].split(" · "))}</td><td><b>{e(w["정비"])}</b></td><td class="nb">{w["정비 시간"]:g}시간</td><td>{tag(w.get("판단"))}{text_of(w.get("까닭", ""))}</td></tr>' for k, w in enumerate(rows, 1)) + '</table>')
    body = (part('회의에서 정할 것', items(r['정할 것'])) + part(f'오늘 할 정비 — 쓸 수 있는 {r["오늘 쓸 수 있는 시간"]:g}시간 가운데 {r["오늘 쓴 시간"]:g}시간', table(r['오늘'], '이 순서인 까닭'))
            + part('다음 근무일로 미룬 정비', table(r['미룸'], '판단과 까닭')) + part('여러 사건을 함께 읽고 알게 된 것', items(r['이어지는 것'])) + part('확인하지 못한 것', items(r['확인하지 못한 것'])))
    if r.get('검토'):
        body += part('확인한 것', items(r['검토']))
    if r['물은 것']:
        body += part('조사 에이전트에게 다시 물은 것', ''.join(f'<div class="card"><b class="k">사건 {a["incident"]}에게 — {e(a["question"])}</b>{text_of(a["answer"])}</div>' for a in r['물은 것']))
    p = nights.out('report.html')
    p.write_text(page('밤사이 경보 보고서', f'{nights.name()} 밤 · 경보 {r["경보"]}건 · 사건 {r["사건"]}개', body), encoding='utf-8', newline='\n')
    return p
