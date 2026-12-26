"""이 랩의 화면 — 제공 파일, 고치지 않는다. 화면마다 그때 볼 것 하나가 맨 위에서 먼저 읽히고, 근거와 도구 호출은 그 아래나 접은 자리에 있다.

    output/nights/<밤>/each.html      경보마다 받은 추천안 — 한 줄이 한 장이다
    output/nights/<밤>/groups.html    경보 → 사건 — 어느 경보가 한 사건으로 모였나, 에이전트가 왜 묶고 왜 떼었나
    output/nights/<밤>/answers.html   사건마다 받은 답 — 같은 사건을 두 방법으로 맡겼으면 나란히 둔다
    output/nights/<밤>/order.html     정비 순서 — 할 일과 오늘 쓸 수 있는 시간을 같은 자로 잰다
    output/nights/<밤>/report.html    회의에 낼 보고서
    output/approvals.html            승인 화면 — 왼쪽이 초안, 오른쪽이 원래 기록
    output/measure.html              검토를 붙이기 전과 붙인 뒤
밤새 잰 값의 그림(output/chart.html)은 app/ui/night_chart.py가 그린다.
맨 위 줄은 하룻밤을 처리하는 일곱 단계이고, 지금 보는 단계에 색이 있다. 이미 만든 화면은 눌러서 건너간다.
에이전트가 쓴 글은 화면에서만 설비 · 센서 · 경보의 코드를 부르는 이름으로, 시각을 시:분으로 바꿔 보인다(easy). 파일(json)에 든 글은 그대로다.
"""
import difflib
import html
import json
import re
from datetime import date, timedelta
from functools import lru_cache
from itertools import groupby

from app.ui.theme import CSS, HEAD, TONE
from app.utils import nights

NAMES = {'TS1': ('유온', '℃'), 'CE': ('냉각 효율', '%'), 'VS1': ('팬 진동', 'mm/s'), 'TS4': ('캐비닛 온도', '℃'), 'PS1': ('토출 압력', 'bar'), 'FS1': ('유량', 'L/min'),
         'EPS1': ('모터 출력', 'kW'), 'TS2': ('쿨러 출구 유온', '℃'), 'FS2': ('냉각수 유량', 'L/min')}
WRITTEN = {'TS1': '유온', 'TS2': '(?:쿨러 )?출구 ?유온', 'TS4': '(?:캐비닛|주변) ?온도', 'FS1': '(?:토출 )?유량'}      # 에이전트가 센서 코드 옆에 붙여 쓰는 이름
TOOLS = {'judge_actions': '판단 기능', 'compare_evidence': '흔적을 비교하는 도구', 'read_values': '값 기록', 'read_settings_log': '설정 기록', 'read_deadlines': '납기 기록', 'run_graph_query': '지식 그래프',
         'ask_investigator': '되묻는 도구', 'REMOTE_AUTO': '원격 자동', 'OVERTEMP': '과열', 'TRIP': '정지', 'RUN': '가동', 'FanSpeedSP': '팬 속도 설정'}      # 에이전트가 답에 그대로 옮겨 적는 도구와 상태의 이름
SAME = ((r'(?:(?:펌프 )?케이스 온도\s*\(?\s*T_CASE\s*\)?|T_CASE\s*\(\s*(?:펌프 )?케이스 온도\s*\)|T_CASE)', '펌프 케이스 온도'), (r'(?:유온\s*\(?T_OIL\)?|T_OIL\s*\(유온\)|T_OIL)', '매뉴얼의 유온'), (r'정지\s*\(\s*과열\s*\)', '과열 정지'), (r'\s*\((?:lower|upper)\)', ''),
        (r'(?:설비가 )?(?:자동 ?정지|저절로 멈추는|멈춤|정지) ?값', '멈추는 값'), (r'(?:자동 ?정지|정지) (?:한계|기준)(?: ?값)?(?! 표)', '멈추는 값'), (r'멈추는 값 값', '멈추는 값'), (r'과열 과열', '과열'), (r'([가-힣][가-힣 ]{1,18}[가-힣])\s*\(\1\)', r'\1'))      # 같은 것을 부르는 여러 말을 화면의 이름 하나로
STEPS = (('경보', 'each.html'), ('사건', 'groups.html'), ('조사', 'answers.html'), ('정비 순서', 'order.html'), ('보고서', 'report.html'), ('확인', 'report.html#checked'), ('정비 요청', '../../approvals.html'))
TRAIL = re.compile(r'<nav class="steps" data-now="(\d)">.*?</nav>', re.S)
REQUEST = {'request_id': '요청 번호', 'task': '할 일', 'requested_at': '요청한 날', 'status': '상태', 'due': '언제까지'}      # 정비 요청 서버의 표에서 승인할 때 볼 칸
STAMP = re.compile(r'(20\d\d-\d\d-\d\d)[T ](\d\d:\d\d)(?::\d\d)?(?:\+09:00)?')
MORE = '''
.steps{display:flex;flex-wrap:wrap;align-items:center;gap:6px 4px;margin:0 0 26px;font-size:14.5px;color:var(--muted)}
.steps a,.steps span{display:inline-flex;align-items:center;gap:7px;padding:3px 13px 3px 4px;border-radius:999px;color:var(--muted);text-decoration:none;border:1px solid transparent}
.steps b{display:inline-grid;place-items:center;width:23px;height:23px;border-radius:999px;background:#e2e5ec;font-size:13px} .steps i{width:14px;height:1px;background:#c9cedb}
.steps a,.steps .done{color:var(--ink)} .steps a{background:#fff;border-color:var(--line)} .steps a:hover{border-color:var(--accent)} .steps .now{background:var(--accent);color:#fff;font-weight:700} .steps .now b{background:#fff;color:var(--accent)}
.who{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 10px;margin:0 0 10px} .who .no{background:var(--accent-soft);color:#3730a3;border-radius:999px;padding:1px 12px;font-size:14px;font-weight:700}
.who b{font-size:20px;letter-spacing:-.02em} .who small{color:var(--ink2);font-size:14.5px} .who .tag{align-self:center}
.flow{display:flex;flex-wrap:wrap;align-items:center;gap:6px 8px;font-size:15px} .flow>i{font-style:normal;color:#9aa1af}
.al{display:inline-flex;align-items:center;gap:7px;background:#f4f5f8;border:1px solid var(--line);border-radius:9px;padding:3px 11px 3px 4px;white-space:nowrap}
.al b{display:inline-grid;place-items:center;min-width:23px;height:23px;padding:0 5px;border-radius:999px;background:#13294b;color:#fff;font-size:13px} .al.stop{background:var(--bad-soft);border-color:#f6ccd5;color:#9f1239}
.big{font-size:18px;font-weight:650;line-height:1.6;letter-spacing:-.015em;margin:14px 0} .big ul.facts{margin:0}
.rows{display:grid;grid-template-columns:132px minmax(0,1fr);gap:12px 18px;border-top:1px solid var(--line);margin:0;padding-top:14px} .rows dt{color:var(--ink2);font-weight:700;font-size:14.5px;padding-top:1px} .rows dd{margin:0}
ul.facts{margin:0;padding-left:18px} .card ul.facts{margin:0;padding-left:18px} ul.facts li{margin:3px 0} .soft{background:var(--warn-soft);border-radius:10px;padding:9px 14px}
.jobs{display:flex;flex-wrap:wrap;gap:7px} .job{border:1px solid var(--line);border-radius:9px;padding:4px 12px;font-weight:650;background:#fff} .job small{font-weight:500;color:var(--ink2);font-size:14.5px;margin-left:7px}
.card details+details{margin-top:4px} .card details,td details{border:0;padding:0;margin:12px 0 0;background:none;box-shadow:none} .card summary,td summary{padding:4px 0;font-size:14.5px} td details{margin-top:6px} td .rows{grid-template-columns:52px minmax(0,1fr);gap:8px 12px;font-size:14.5px}
.two{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:28px;margin-top:16px} .two h4{margin:0;font-size:14.5px;color:var(--ink2)} .two>div+div{border-left:1px solid var(--line);padding-left:28px} .two .big{font-size:17px;margin:6px 0 12px} .two .rows{grid-template-columns:minmax(0,1fr);gap:4px;padding-top:8px} .two .rows dd{margin-bottom:10px}
.vs{display:grid;grid-template-columns:150px minmax(0,1fr) minmax(0,1fr);gap:16px 32px;align-items:center} .vs .h{font-weight:750;font-size:17px} .vs .k{color:var(--ink2);font-weight:650;font-size:15px}
.vs .v{font-weight:750;font-size:19px;letter-spacing:-.02em} .vs .t{height:10px;border-radius:0 5px 5px 0;background:#eef0f5;margin-top:6px} .vs .t i{display:block;height:100%;border-radius:0 4px 4px 0;background:var(--accent)}
.ask{display:grid;grid-template-columns:30px minmax(0,1fr);gap:0 14px} .ask>b{display:grid;place-items:center;width:30px;height:30px;border-radius:999px;background:var(--accent);color:#fff} .ask .big{margin:1px 0 6px}
.ways{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:12px;margin-top:12px} .way{border:1px solid #d9dcfd;background:#f8f9ff;border-radius:12px;padding:12px 16px} .way b{display:block;margin-bottom:2px}
.plan p{margin:0 0 7px;font-weight:700} .plan p small{font-weight:500;color:var(--ink2);font-size:15px;margin-left:8px} .plan+.plan{margin-top:22px} .hours{display:flex;gap:3px}
.hours span{display:grid;place-content:center;text-align:center;min-width:0;height:58px;border-radius:6px;font-size:14px;line-height:1.35;white-space:nowrap} .hours b{font-size:14.5px}
.hours .on{background:var(--accent);color:#fff} .hours .off{background:#dfe2fb;color:var(--ink)} .hours .none{background:#eef0f5;color:var(--ink2)}
.why{display:flex;flex-wrap:wrap;gap:5px} .why span{background:#f4f5f8;border-radius:7px;padding:1px 9px;font-size:14.5px;white-space:nowrap} .why .no{background:none;padding:1px 0;color:var(--ink2);white-space:normal}
del{background:#fde4e9;color:#9f1239;text-decoration:none;border-radius:4px;padding:0 2px} ins{background:#dff5ea;color:#065f46;text-decoration:none;border-radius:4px;padding:0 2px}
.draft{display:grid;grid-template-columns:340px minmax(0,1fr);gap:26px;margin-top:12px} .draft h4{margin:0 0 8px;font-size:15.5px} .draft .side{background:#f8f9fb;border-radius:12px;padding:16px 18px;align-self:start} .draft .side h4.said{margin:18px 0 4px;padding-top:14px;border-top:1px solid var(--line)} .draft .side p{margin:0}
.pair{display:grid;grid-template-columns:100px minmax(0,1fr);gap:9px 12px;margin:0} .pair dt{color:var(--ink2);font-size:14.5px;padding-top:1px} .pair dd{margin:0;font-weight:650} .pair .empty,td.empty{background:var(--warn-soft);color:#8a4b06;font-weight:650} .pair .empty{border-radius:8px;padding:0 10px}
.draft table{font-size:14.5px;margin:0 0 18px} .draft table+table{margin-top:-8px} .draft th,.draft td{padding:7px 12px} .card ul.old{margin:0 0 18px;padding:0;list-style:none} .card .old .unit{font-weight:700;padding-top:12px} .card .old li{margin:0;padding:4px 0;border-bottom:1px solid var(--line);font-size:15px} .card .old li:last-child{border:0} .old .at{color:var(--ink2);font-size:14px;margin-right:8px} .old .left{font-weight:650}
.cmd{font:14px/1.8 var(--mono);color:var(--ink2);background:#f1f3f6;border-radius:var(--radius-s);padding:8px 14px;margin:16px 0 0} td a,.who a{color:#3730a3}
@media(max-width:820px){.two,.draft,.vs,.rows{grid-template-columns:minmax(0,1fr)}.two>div+div{border:0;padding:0}.rows{gap:4px}.rows dd{margin-bottom:8px}}
'''
e = lambda x: html.escape(str(x))


# ───────────── 화면의 틀 ─────────────
def page(title, sub, body, trail='', more=''):
    return (f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>{e(title)}</title>{HEAD}<style>{CSS}{MORE}{more}</style></head>'
            f'<body><main>{trail}<h1>{e(title)}</h1><p class="sub">{sub}</p>{body}</main></body></html>\n')


def headline(text, more='', tone='info'):
    """맨 위 띠 — 이 화면에서 먼저 읽을 한 줄."""
    color, back = TONE[tone]
    return f'<div class="lead" style="color:{color};background:{back}">{e(text)}{f"<p>{e(more)}</p>" if more else ""}</div>'


def day_said(night):
    d = date.fromisoformat(night)
    return f'{d.month}월 {d.day}일({"월화수목금토일"[d.weekday()]}) 밤'


def made(folder):
    """단계마다 건너갈 주소 — 아직 만들지 않은 화면은 빈 글."""
    from app.utils import registering
    report = folder / 'report.html'
    have = {'report.html#checked': report.is_file() and 'id="checked"' in report.read_text(encoding='utf-8'), '../../approvals.html': (folder / '../../approvals.html').is_file() and bool(registering.already())}
    return [file if have.get(file, (folder / file).is_file()) else '' for _, file in STEPS]


def trail(now, links, up=''):
    """일곱 단계 줄 — 지금은 now번째. up = 그 밤의 폴더까지 가는 길(승인 화면은 밤 폴더 밖에 있다)."""
    here, out = STEPS[now - 1][1].split('#')[0], []
    for k, ((name, _), link) in enumerate(zip(STEPS, links), 1):
        inside = f'<b>{k}</b>{name}'
        out.append(f'<span class="now">{inside}</span>' if k == now else f'<a href="{up}{link}">{inside}</a>' if link and link.split('#')[0] != here else f'<span{" class=done" if link else ""}>{inside}</span>')
    return f'<nav class="steps" data-now="{now}">' + '<i></i>'.join(out) + '</nav>'


def join_up(folder):
    """앞서 만든 화면들의 맨 위 줄에서도 새 화면으로 건너갈 수 있게 고쳐 쓴다."""
    links = made(folder)
    for q in folder.glob('*.html'):
        text = q.read_text(encoding='utf-8')
        if m := TRAIL.search(text):
            q.write_text(text[:m.start()] + trail(int(m[1]), links) + text[m.end():], encoding='utf-8', newline='\n')


def keep(name, title, sub, body, now):
    p = nights.out(name)
    p.write_text(page(title, sub, body, trail(now, [''] * len(STEPS))), encoding='utf-8', newline='\n')
    join_up(p.parent)
    return p


def last_page():
    """이 밤에 만든 화면 가운데 가장 뒤 단계의 것."""
    folder = nights.out('x').parent
    link = next((x for x in reversed(made(folder)) if x), None)
    return (folder / link.split('#')[0]).resolve() if link else None


# ───────────── 에이전트가 쓴 글을 읽기 좋게 ─────────────
@lru_cache(maxsize=1)
def added_tools():
    """조사 에이전트의 도구 파일에 새로 더한 도구 — 이름을 무엇으로 지었든 화면에서는 「새로 만든 도구」로 부른다."""
    p = nights.ROOT / 'app/features/investigator/tools.py'
    return dict.fromkeys((n for n in re.findall(r'(?m)^def ([A-Za-z]\w*)\(', p.read_text(encoding='utf-8-sig')) if n not in TOOLS), '새로 만든 도구') if p.is_file() else {}


PARTICLE = r'(?:(?P<note>\([^()]*\))?(?P<tail>으로|로|이라|라|[과와이가은는을를])(?=서?(?![가-힣])))?'


def swap(text, pattern, name):
    """낱말을 바꾸고, 옛 낱말에 맞춰 쓴 조사도 바꾼 낱말에 맞춘다 — 「TRIP으로」 → 「정지로」, 「정지 한계는」 → 「멈추는 값은」."""
    from app.utils import meeting
    from app.utils.lab_agent import josa
    end = (ord(name[-1]) - 0xAC00) % 28 if '가' <= name[-1] <= '힣' else 0          # 받침의 번호 — 0은 없음, 8은 ㄹ

    def fit(tail):
        return ('로' if end in (0, 8) else '으로') if tail in ('으로', '로') else ('이라' if end else '라') if tail in ('이라', '라') else josa(name, meeting.PAIRS[tail])
    return re.sub(f'(?:{pattern}){PARTICLE}', lambda m: name + ((m['note'] or '') + fit(m['tail']) if m['tail'] else ''), text)


def easy(text):
    from app.utils import detect, meeting
    from app.utils.lab_agent import josa
    night, s = date.fromisoformat(nights.name()), str(text)
    for r in detect.load_rules():
        s = swap(s, re.escape(r['pattern']), r['name'])

    def when(m):
        d = date.fromisoformat(m[1])
        return m[2] if d in (night, night + timedelta(days=1)) else f'{d.month}월 {d.day}일 {m[2]}'
    s = re.sub(r'(?<![\d:])(\d\d:\d\d):\d\d(?![\d:])', r'\1', STAMP.sub(when, s))
    for tag, (name, _) in NAMES.items():
        written = WRITTEN.get(tag, name)
        s = re.sub(rf'(?:{written}\s*)?(?<![A-Za-z0-9_(:]){tag}(?![A-Za-z0-9_)])(?:\s*\({written}\)|\s+{written})?', f'{name}({tag})', s)
        s = re.sub(rf'\({tag}(?=[ ,])', f'({name}', s)                 # (CE 70 % 미만) → (냉각 효율 70 % 미만)
        for pair in ('은는', '이가', '을를', '과와'):      # 센서 코드에 맞춰 쓴 조사를 앞에 붙인 이름에 맞춘다 — CE는 → 냉각 효율(CE)은
            s = re.sub(rf'{name}\({tag}\)[{pair}](?![가-힣])', f'{name}({tag}){josa(name, pair)}', s)
        head, at, rest = s.partition(f'{name}({tag})')        # 한 줄에서 코드는 처음 나올 때만 붙인다
        s = head + at + rest.replace(at, name) if at else s
    for code, name in (TOOLS | added_tools()).items():
        s = swap(s, rf'(?<![A-Za-z0-9_])`?{code}`?(?![A-Za-z0-9_])', name)
    for pattern, name in SAME:
        s = re.sub(pattern, name, s) if name in ('', r'\1') else swap(s, pattern, name)
    return meeting.spoken(re.sub(r'묶음 \d+\s*\(([^()]*호기|HYD-\d+)\)', r'\1', s))      # 묶음 1(7호기) → 7호기


def facts(value):
    """여러 사실이 든 칸 → 사실 하나에 한 줄."""
    if isinstance(value, dict):
        rows = [f'{k}: {v}' for k, v in value.items()]
    elif isinstance(value, list):
        rows = [x if isinstance(x, str) else ' · '.join(map(str, x.values())) if isinstance(x, dict) else str(x) for x in value]
    else:
        rows = str(value).split('\n')
    rows = [y for x in rows for y in (re.split(r'(?<=[가-힣)])\.\s+', x) if len(x) > 110 else [x])]
    return [y for x in rows if (y := re.sub(r'^\s*(?:[-·•]|\(\d\)|\d\))\s*', '', x).strip().rstrip('.'))]


def listed(value):
    rows = facts(value)
    return f'<ul class="facts">{"".join(f"<li>{e(easy(x))}</li>" for x in rows)}</ul>' if len(rows) > 1 else e(easy(rows[0])) if rows else '없음'


def first(text):
    """글 → (첫 문장, 나머지)."""
    m = re.match(r'(.+?(?<=[가-힣)])[.?!])\s+(.+)', str(text).strip(), re.S)
    return (m[1], m[2]) if m else (str(text).strip(), '')


def choice(text):
    """고를 수 있는 것 하나를 글로 적었을 때 → (무엇을 하나, 그러면) — 「…한다 — …이 밀린다」처럼 줄표로 이었으면 거기서, 아니면 첫 문장에서 나눈다."""
    does, dash, then = str(text).partition(' — ')
    return (does, then) if dash else first(text)


def text_of(value):
    if isinstance(value, dict):
        return '<br>'.join(f'<b>{e(k)}</b> {text_of(v)}' for k, v in value.items())
    if isinstance(value, list):
        return '<br>'.join(text_of(v) for v in value) or '없음'
    return e(value).replace('\n', '<br>')


# ───────────── 설비 · 경보 · 사건을 보이는 꼴 ─────────────
def named(assets):
    """[HYD-05, HYD-06] → 5 · 6호기."""
    assets = assets.split(' · ') if isinstance(assets, str) else assets
    return ' · '.join(nights.called(a).removesuffix('호기') for a in assets) + '호기' if all(re.fullmatch(r'HYD-\d+', a) for a in assets) else ' · '.join(assets)


def assets_of(rows):
    return list(dict.fromkeys(r['asset'] for r in rows))


def lines_of(rows):
    return ' · '.join(dict.fromkeys(r['line'] for r in rows))


def who(rows, number=None, more=''):
    return '<div class="who">' + (f'<span class="no">사건 {number}</span>' if number else '') + f'<b>{e(named(assets_of(rows)))}</b><small>{e(lines_of(rows))}</small>{more}</div>'


def alarm_chip(r, asset=False):
    return (f'<span class="al{" stop" if r["pattern"].endswith("_TRIP") else ""}"><b>{e(r["alarm_id"])}</b>{e(r["time"][11:16])} '
            + (f'{e(nights.called(r["asset"]))} ' if asset else '') + f'{e(r["message"].split(" — ")[0])}</span>')


def alarm_chips(rows):
    """경보가 울린 차례 — 한 설비에서 이어서 울렸으면 화살표로 잇고, 여러 설비면 설비 이름을 붙인다."""
    many = len(assets_of(rows)) > 1
    return '<div class="flow">' + ('' if many else '<i>→</i>').join(alarm_chip(r, many) for r in rows) + '</div>'


def stopped_tools(errors):
    """멈춘 도구와 까닭 — 에이전트는 도구가 멈춰도 남은 것만으로 답을 쓰니, 답 옆에 함께 보인다."""
    return f'<p class="soft"><span class="tag bad">도구 오류 {len(errors)}번</span> 에이전트가 이 도구의 값을 받지 못한 채 답했습니다.<br>' + '<br>'.join(e(x) for x in dict.fromkeys(errors)) + '</p>' if errors else ''


def walked(trace):
    """걸음 줄 — 에이전트가 도구를 불러 무엇을 찾아봤나."""
    p = nights.ROOT / str(trace)
    if not trace or not p.is_file():
        return ''
    rows = [(k, r['tool'], r.get('arguments') or {}, r['result'] if r.get('status') == 'error' else '') for k, s in enumerate(json.loads(p.read_text(encoding='utf-8'))['steps'], 1) for r in s.get('tool_runs', [])]
    seen = lambda a: f'<span class="mono">{e(" ".join(str(a["query"]).split()))}</span>' if 'query' in a else e(easy(' · '.join(str(v) for v in a.values())))      # 쿼리는 고치지 않고 그대로
    return (f'<details><summary>걸음 줄 — 에이전트가 도구로 찾아본 것 {len(rows)}번</summary><table><tr><th>걸음</th><th>부른 도구</th><th>넣은 값</th></tr>'
            + ''.join(f'<tr><td>{k}</td><td class="nb mono">{e(t)}</td><td>{seen(a)}' + (f'<span class="sub-line">{e(why)}</span>' if why else '') + '</td></tr>' for k, t, a, why in rows) + '</table></details>') if rows else ''


# ───────────── 경보마다 받은 추천안 ─────────────
def each(got):
    """got = [(경보, 실행 기록 | None), …]."""
    rows, done = '', 0
    for a, trace in got:
        v = ((trace or {}).get('result') or {}).get('values') or {}
        done += bool(v)
        cause, more_cause = first(v.get('원인', ''))
        todo, more_todo = first(v.get('추천 조치', ''))
        rest = {k: x for k, x in {'원인': more_cause, '조치': more_todo, '근거': v.get('근거'), '정비': v.get('정비')}.items() if x}
        rows += (f'<tr><td>{alarm_chip(a)}</td><td class="nb"><b>{e(nights.called(a["asset"]))}</b><span class="sub-line">{e(a["line"])}</span></td>'
                 + (f'<td>{e(easy(cause))}</td><td>{e(easy(todo))}' + (f'<details><summary>이 추천안의 나머지</summary><dl class="rows">{"".join(f"<dt>{k}</dt><dd>{listed(x)}</dd>" for k, x in rest.items())}</dl></details>' if rest else '') + '</td>'
                    if v else '<td colspan="2"><span class="tag bad">끝내지 못함</span></td>') + '</tr>')
    return keep('each.html', '경보마다 받은 추천안', day_said(nights.name()), headline(f'경보 {len(got)}건을 한 건씩 맡겨 추천안 {done}장을 받았습니다', '한 줄이 추천안 한 장입니다. 저마다 자기가 맡은 경보 한 건만 보고 썼습니다.')
                + f'<table><tr><th>경보</th><th>설비</th><th>원인</th><th>추천 조치</th></tr>{rows}</table>', 1)


# ───────────── 경보 → 사건 ─────────────
def which(check):
    """묶음마다 설비가 한 대면, 에이전트가 쓴 「묶음 2」 「묶음 1과 2」를 그 설비의 이름으로 바꾼다 — 화면의 「묶음 확인 2」와 헷갈린다."""
    from app.utils.lab_agent import josa
    units, text = check['설비'], check['까닭']
    if len(units) != len(check.get('groups') or units) or not isinstance(text, str):
        return text
    unit = lambda n: nights.called(units[int(n) - 1]) if 0 < int(n) <= len(units) else n
    own = r'(?:\s*\([^()]*(?:호기|HYD-\d+)\))?'
    more = rf'((?:\s*(?:과|와|,|·|~|및)\s*(?:묶음 ?)?\d+번?(?!\d|[.:]\d|\s?[℃%]){own})*)'      # 「묶음 1과 2」 「묶음 1 · 2 · 3」 — 뒤에 이어 적은 번호도 함께
    text = re.sub(rf'묶음 ?(\d+)번?{own}{more}', lambda m: unit(m[1]) + re.sub(rf'(?:묶음 ?)?(\d+)번?{own}', lambda n: unit(n[1]), m[2]), text)
    return re.sub(r'(\d호기)(은|이|을|과)(?=[\s,.)]|$)', lambda m: m[1] + josa(m[1], {'은': '은는', '이': '이가', '을': '을를', '과': '과와'}[m[2]]), text)


def groups(incidents, checks, start, match):
    """incidents = 사건마다 {"incident", "by", "rows"}, checks = 에이전트가 확인한 것 [{"설비", "함께", "까닭", "실행 기록"}], start = 코드가 묶은 묶음의 수,
    match = 답안지와 맞댄 것 {"사건", "같음", "어긋남": [글]} | None."""
    count = sum(len(i['rows']) for i in incidents)
    said = '' if match is None else f'답안지에 적은 사건 {match["사건"]}개와 모두 똑같이 묶였습니다.' if match['같음'] == match['사건'] else f'답안지에 적은 사건 {match["사건"]}개 가운데 {match["같음"]}개가 똑같이 묶였습니다.'
    by = lambda i: '<span class="note">한 건뿐</span>' if len(i['rows']) == 1 else f'<span class="tag {"info" if i["by"] == "에이전트" else "ok"}">{e(i["by"])}가 묶음</span>'
    table = ''.join(f'<tr><td><b>{i["incident"]}</b></td><td class="nb"><b>{e(named(assets_of(i["rows"])))}</b><span class="sub-line">{e(lines_of(i["rows"]))}</span></td><td>{alarm_chips(i["rows"])}</td><td>{by(i)}</td></tr>' for i in incidents)
    body = (headline(f'경보 {count}건이 사건 {len(incidents)}개가 됐습니다', said, 'info' if match is None else 'ok' if match['같음'] == match['사건'] else 'warn')
            + f'<table><tr><th>사건</th><th>설비</th><th>한 사건으로 모인 경보</th><th>누가 묶었나</th></tr>{table}</table>')
    if match and match['어긋남']:
        body += '<h2>답안지와 다르게 묶인 곳</h2>' + ''.join(f'<div class="card stop">{e(x)}</div>' for x in match['어긋남'])
    if checks:
        body += f'<h2>에이전트가 확인한 것</h2><p class="note">코드가 경보를 묶음 {start}개로 묶고, 설비가 서로 달라 같은 사건인지 알 수 없는 {len(checks)}곳을 에이전트에게 넘겼습니다.</p>' + ''.join(
            f'<div class="card"><div class="who"><span class="no">묶음 확인 {k}</span><b>{e(named(c["설비"]))}</b><span class="tag {"info" if c["함께"] else "warn"}">{"한 사건으로 묶음" if c["함께"] else "따로 둠"}</span></div>'
            f'{listed(which(c))}{stopped_tools(c.get("tool_errors"))}{walked(c.get("실행 기록"))}</div>' for k, c in enumerate(checks, 1))
    return keep('groups.html', '경보를 사건으로 묶은 결과', day_said(nights.name()), body, 2)


# ───────────── 사건마다 받은 답 ─────────────
def jobs(works):
    return '<div class="jobs">' + ''.join(
        f'<span class="job">{e(w["정비"])}<small>{e(w["정비 시간"])}시간' + (f'(한 대에 {e(w["한 대에"])}시간씩)' if w.get('한 대에') else '') + '</small></span>' if '정비 시간' in w
        else f'<span class="job">{e(w["정비"])} <span class="tag warn">표준 작업 표에 없음</span></span>' for w in works) + '</div>' if works else '없음'


def answer_rows(a, names=None):
    """답의 칸마다 한 줄 — 원인과 정비는 따로 보인다. names = 이 칸들만."""
    out = ''
    for k, v in a['answer'].items():
        if k not in ('원인', '정비') and (names is None or k in names):
            text = listed(v)
            out += f'<dt>{e(k)}</dt><dd>' + (f'<div class="soft">{text}</div>' if k == '확인하지 못한 것' and text != '없음' else text) + '</dd>'
    return out


def compared(sets):
    """두 방법으로 맡긴 것을 같은 자로 — 답한 사건 · 걸린 시간 · 읽은 글 · LLM을 부른 횟수."""
    def total(s, get):
        runs = {a.get('trace') or a['incident']: a for a in s['answers']}      # 한꺼번에 맡긴 답은 실행 하나를 같이 쓴다
        return sum(get(a) or 0 for a in runs.values())
    rows = (('답을 다 받기까지', [s['wall_seconds'] for s in sets], lambda v: f'{v:.0f}초'),
            ('LLM이 읽은 글', [total(s, lambda a: (a.get('tokens') or {}).get('input')) for s in sets], lambda v: f'{v / 10000:.0f}만 토큰' if v >= 10000 else f'{v:,}토큰'),
            ('LLM을 부른 횟수', [total(s, lambda a: a.get('model_calls')) for s in sets], lambda v: f'{v}번'))
    out = '<div></div>' + ''.join(f'<div class="h">{e(s["how"])}</div>' for s in sets) + '<div class="k">답한 사건</div>' + ''.join(f'<div class="v">{len(s["answers"])}개 가운데 {sum(a["status"] == "답함" for a in s["answers"])}개</div>' for s in sets)
    for name, values, say in rows:
        out += f'<div class="k">{name}</div>' + ''.join(f'<div><div class="v">{say(v)}</div><div class="t"><i style="width:{max(1, v / (max(values) or 1) * 100):.0f}%"></i></div></div>' for v in values)
    return f'<div class="card"><div class="vs">{out}</div></div>'


def answers(sets, incidents):
    """sets = [answers.json | alone.json 의 내용]. 둘이면 사건마다 나란히 둔다."""
    lost = lambda a: f'<p><span class="tag bad">끝내지 못함</span> {e(a.get("why", ""))}</p>' if a['status'] != '답함' else ''
    cause = lambda a: lost(a) + (f'<div class="big">{listed(a["answer"].get("원인", ""))}</div>' if a['answer'] else '') + (stopped_tools(a.get('tool_errors')) if a.get('경보') else '')
    if len(sets) > 1:
        body = compared(sets)
    else:
        s, done = sets[0], sum(a['status'] == '답함' for a in sets[0]['answers'])
        whole = done == len(s['answers'])
        body = headline(f'사건 {len(s["answers"])}개' + ('의 답을 모두 받았습니다' if whole else f' 가운데 {done}개의 답을 받았습니다'), f'{s["how"]} 맡겨 {s["wall_seconds"]:.0f}초 걸렸습니다.', 'ok' if whole else 'warn')
    for i in incidents:
        mine = [(s, a) for s in sets for a in s['answers'] if a['incident'] == i['incident']]
        if not mine:
            continue
        head = who(i['rows'], i['incident']) + alarm_chips(i['rows'])
        if len(sets) > 1:
            pair = lambda draw: '<div class="two">' + ''.join(f'<div><h4>{e(s["how"])}</h4>{draw(a)}</div>' for s, a in mine) + '</div>'
            body += f'<div class="card">{head}' + pair(lambda a: cause(a) + jobs(a['work'])) + '<details><summary>근거까지 보기</summary>' + pair(lambda a: f'<dl class="rows" style="border:0">{answer_rows(a)}</dl>{walked(a.get("trace")) if a.get("경보") else ""}') + '</details></div>'
        else:
            a, seen = mine[0][1], ('근거',)
            basis = answer_rows(a, seen)
            body += (f'<div class="card">{head}{cause(a)}<dl class="rows"><dt>정비</dt><dd>{jobs(a["work"])}</dd>{answer_rows(a, [k for k in a["answer"] if k not in seen])}</dl>'
                     + (f'<details><summary>근거 — 어떤 값을 보고 그렇게 답했나</summary><dl class="rows" style="border:0;padding-top:6px">{basis}</dl></details>' if basis else '') + f'{walked(a.get("trace")) if a.get("경보") else ""}</div>')
    return keep('answers.html', '사건마다 받은 답', f'{day_said(nights.name())} · 사건 {len(incidents)}개', body, 3)


# ───────────── 정비 순서 ─────────────
def hours_bar(plan):
    """할 일과 오늘 쓸 수 있는 시간을 같은 자로 — 칸의 너비가 정비 시간이다. 너비가 좁아 글이 들어가지 않는 칸은 비워 두고 아래 표에 맡긴다."""
    have, later = plan['오늘 쓸 수 있는 시간'], sum(w['정비 시간'] for w in plan['미룸'])
    longest = max(have, later, 1)

    def block(w, on):
        wide, name = w['정비 시간'] / longest * 1160, named(w['설비'])
        lines = {nights.units()[a]['line'] for a in w['설비'].split(' · ')}
        name = next(iter(lines)) if ' · ' in w['설비'] and wide < len(name) * 10 and len(lines) == 1 else name
        return f'<span class="{on}" style="flex:{w["정비 시간"]:g} 0 0" title="{e(name)} {e(w["정비"])} {w["정비 시간"]:g}시간">' + (f'<b>{e(name)}</b>{w["정비 시간"]:g}시간' if wide >= len(name) * 10 + 8 else '') + '</span>'
    free = have - plan['오늘 쓴 시간']
    bar = lambda title, note, rows, on, total, more='': f'<div class="plan"><p>{title}<small>{note}</small></p><div class="hours" style="width:{total / longest * 100:.1f}%">{"".join(block(w, on) for w in rows)}{more}</div></div>'
    return (bar('오늘', f'쓸 수 있는 {have:g}시간 가운데 {plan["오늘 쓴 시간"]:g}시간', plan['오늘'], 'on', have, f'<span class="none" style="flex:{free:g} 0 0" title="남는 시간 {free:g}시간">{"남음" if free / longest * 1160 > 44 else ""}</span>' if free > 1e-9 else '')
            + (bar('다음 근무일로 미룸', f'{later:g}시간', plan['미룸'], 'off', later) if plan['미룸'] else ''))


def why_chips(text):
    parts = [x.strip() for x in str(text).split(' · ') if x.strip()]
    return '<div class="why">' + ''.join(f'<span{" class=no" if len(x) > 16 else ""}>{e(x)}</span>' for x in parts) + '</div>'


def work_table(rows, why, draw):
    done = lambda w: f'<span class="sub-line">회의에서 정함 — {e(w["결정"])}</span>' if w.get('결정') else ''
    return (f'<table><tr><th>차례</th><th>설비</th><th>정비</th><th>정비 시간</th><th>{why}</th></tr>'
            + ''.join(f'<tr><td>{k}</td><td class="nb"><b>{e(named(w["설비"]))}</b></td><td>{e(w["정비"])}{done(w)}</td><td class="nb">{w["정비 시간"]:g}시간</td><td>{draw(w)}</td></tr>' for k, w in enumerate(rows, 1)) + '</table>') if rows else '<p class="note">없음</p>'


def left_out(lost):
    """답을 받지 못한 사건 — 아래 어디에도 그 설비의 정비가 없으니 맨 위에 적는다."""
    return ''.join(f'<div class="card stop"><b>{e(named(x["설비"]))}의 정비는 빠져 있습니다</b><br>사건 {x["사건"]}의 답을 받지 못했습니다. {e(x["까닭"])}</div>' for x in lost or [])


def order(plan):
    everything = plan['할 일을 모두 더하면']
    rules = ' · '.join(f'{k}. {e(r.get("기준", ""))} — {e(r.get("먼저 할 것", ""))}' for k, r in enumerate(plan['기준'], 1))
    body = (headline(f'새로 할 정비는 {everything:g}시간인데, 오늘 쓸 수 있는 시간은 {plan["오늘 쓸 수 있는 시간"]:g}시간입니다' if everything > plan['오늘 쓸 수 있는 시간'] else f'새로 할 정비 {everything:g}시간이 오늘 쓸 수 있는 {plan["오늘 쓸 수 있는 시간"]:g}시간 안에 다 들어갑니다')
            + f'<p class="note">순서를 정한 기준: {rules}</p>' + left_out(plan.get('답이 없는 사건')) + f'<div class="card">{hours_bar(plan)}</div><h2>오늘 할 정비</h2>' + work_table(plan['오늘'], '이 순서인 까닭', lambda w: why_chips(w['까닭']))
            + '<h2>다음 근무일로 미룬 정비</h2>' + work_table(plan['미룸'], '이 순서인 까닭', lambda w: why_chips(w['까닭'])))
    if plan['이미 잡힘']:
        body += '<h2>이미 오늘 잡혀 있는 정비</h2><p class="note">' + ' / '.join(e(f'{named(w["설비"])} {w["정비"]}') for w in plan['이미 잡힘']) + '</p>'
    return keep('order.html', '정비 순서', day_said(nights.name()), body, 4)


# ───────────── 보고서 ─────────────
def decision(k, v):
    """「정할 것」 하나 — 나눠 적었으면 첫 칸을 제목으로, 목록인 칸을 고를 수 있는 것으로, 나머지를 까닭으로 보인다(칸 이름은 무엇이든 된다). 글이면 첫 문장이 제목이다."""
    if isinstance(v, dict) and v:
        (_, head), *rest = v.items()
        many = [x for _, x in rest if isinstance(x, (list, dict)) and x]
        ways = [w for x in many for w in (x.items() if isinstance(x, dict) else [tuple(o.values()) if isinstance(o, dict) else choice(o) for o in x])]
        body = '<br>'.join(text_of(x) for _, x in rest if x and x not in many)
        body += '<div class="ways">' + ''.join(f'<div class="way"><b>{text_of(w[0])}</b>{"<br>".join(text_of(x) for x in w[1:] if x)}</div>' for w in ways) + '</div>' if ways else ''
    else:
        head, body = first(v) if isinstance(v, str) else (v, '')
        body = text_of(body)
    return f'<div class="card ask"><b>{k}</b><div><p class="big">{text_of(head)}</p>{body}</div></div>'


def report(r):
    """회의에 낼 보고서 한 장 — r = output/nights/<밤>/report.json. 시간과 순서는 코드가 계산한 것이고, 글은 종합 에이전트가 썼다."""
    from app.utils import team
    part = lambda title, rows: f'<h2>{e(title)}</h2>' + (rows or '<p class="note">없음</p>')
    tag = lambda v: f'<span class="tag {dict(zip(("미뤄도 된다", "미루면 안 된다"), ("ok", "bad"))).get(v, "warn")}">{e(v)}</span>' if v else ''
    assets = {i['incident']: assets_of(i['rows']) for i in team.load_incidents()}
    name = lambda n: named(assets[n]) if n in assets else f'사건 {n}'

    def linked(v):
        if not isinstance(v, dict):
            return f'<div class="card">{text_of(v)}</div>'
        numbers = [n for x in v.values() if isinstance(x, list) for n in x if isinstance(n, int)]
        said = '<br>'.join(text_of(x) for x in v.values() if not isinstance(x, list))
        return '<div class="card">' + (f'<div class="who"><b>{e(" · ".join(map(name, numbers)))}</b></div>' if numbers else '') + f'{said}</div>'
    body = (left_out(r.get('답이 없는 사건')) + part('회의에서 정할 것', ''.join(decision(k, v) for k, v in enumerate(r['정할 것'], 1)))
            + part('오늘 할 정비', f'<div class="card">{hours_bar(r)}</div>' + work_table(r['오늘'], '이 순서인 까닭', lambda w: why_chips(w['까닭'])))
            + part('다음 근무일로 미룬 정비', work_table(r['미룸'], '판단과 까닭', lambda w: f'{tag(w.get("판단"))}<div>{text_of(w.get("까닭", ""))}</div>'))
            + part('여러 사건을 함께 읽고 알게 된 것', ''.join(map(linked, r['함께 읽고 알게 된 것'])))
            + part('확인하지 못한 것', '<div class="card"><ul class="facts">' + ''.join(f'<li>{text_of(v)}</li>' for v in r['확인하지 못한 것']) + '</ul></div>' if r['확인하지 못한 것'] else ''))
    if r.get('검토'):
        body += '<h2 id="checked">확인한 것</h2><div class="card"><ul class="facts">' + ''.join(f'<li>{text_of(v)}</li>' for v in r['검토']) + '</ul></div>'
    if r['물은 것']:
        body += part('조사 에이전트에게 다시 물은 것', ''.join(f'<div class="card"><div class="who"><b>{e(name(a["incident"]))}</b><small>조사한 에이전트에게</small></div><dl class="rows"><dt>물은 것</dt><dd>{e(easy(a["question"]))}</dd><dt>돌아온 답</dt><dd>{listed(a["answer"])}{stopped_tools(a.get("tool_errors"))}</dd></dl></div>' for a in r['물은 것']))
    return keep('report.html', '밤사이 경보 보고서', f'{day_said(nights.name())} · 경보 {r["경보"]}건 · 사건 {r["사건"]}개', body, 6 if r.get('검토') else 5)


# ───────────── 검토를 붙이기 전과 붙인 뒤 ─────────────
def changed(before, after):
    """바뀐 낱말에 색을 입힌 두 글."""
    a, b = (re.findall(r'\S+\s*', x) for x in (before, after))
    old = new = ''
    for op, i, j, u, v in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        was, now = e(''.join(a[i:j])), e(''.join(b[u:v]))
        old += was if op == 'equal' else f'<del>{was}</del>' if was else ''
        new += now if op == 'equal' else f'<ins>{now}</ins>' if now else ''
    return old, new


def measured(p, table, done, got):
    """밤마다 몇 번 가운데 몇 번 맞았나, 그때마다 보고서가 뭐라고 했나."""
    tone = lambda n, of: 'ok' if of and n == of else 'bad' if not n else 'warn'
    said = lambda words: ' · '.join(f'「{w}」 {words.count(w)}번' if words.count(w) > 1 else f'「{w}」' for w in dict.fromkeys(words))
    cell = lambda t, side: f'<td><span class="tag {tone(t[side]["맞음"], t["번"])}">{t["번"]}번 가운데 {t[side]["맞음"]}번 맞음</span><span class="sub-line">{e(said(t[side]["말"]))}</span></td>'
    rows = ''.join(f'<tr><td class="nb">{day_said(t["밤"])}</td><td><b>{e(nights.called(t["설비"]))}</b> {e(t["정비"])}</td>{cell(t, "전")}{cell(t, "뒤")}<td><b>{e(t["맞는 판단"])}</b><span class="sub-line">{e(t["그 뒤에 있었던 일"])}</span></td></tr>' for t in table)
    mean = lambda k: round(sum(g[k] for g in done) / len(done)) if done else 0
    times, right = sum(t['번'] for t in table), {side: sum(t[side]['맞음'] for t in table) for side in ('전', '뒤')}
    cards, clean = '', []
    for (night, slot), g in got.items():
        title = f'{day_said(night)} · {slot[1:]}번째 보고서'
        if g and not g['짚은 것']:
            clean.append(title)
        for k, x in enumerate(g['짚은 것'] if g else ()):
            old, new = changed(x['처음 글'], x['고친 글'])
            cards += (f'<h3>{title}</h3>' if not k else '') + (f'<div class="card"><p class="big"><span class="tag info">{e(x["누가"])}</span> {e(easy(x["무엇이"]))}</p><dl class="rows"><dt>처음 글</dt><dd>{old}</dd>'
                                                               f'<dt>고친 글</dt><dd>{new if x["고친 글"] != x["처음 글"] else "그대로 두었습니다"}</dd></dl></div>')
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(page('검토를 붙이기 전과 붙인 뒤', '밤마다 조사한 답은 그대로 두고, 보고서를 쓰는 데부터 여러 번 다시 했습니다.',
                      headline(('미뤄도 되는지 판단' if all(t['정비'] != '정할 것' for t in table) else '답안지와 맞춰 본 것') + f' — 붙이기 전 {times}번 가운데 {right["전"]}번, 붙인 뒤 {right["뒤"]}번 맞음',
                               f'보고서 {len(done)}장에서 검토가 짚은 줄은 {sum(len(g["짚은 것"]) for g in done)}줄입니다. 한 장 쓰는 데 {mean("쓰는 데")}초가 걸렸고, 확인하고 고치는 데 {mean("확인하는 데")}초가 더 걸렸습니다.')
                      + f'<table><tr><th>밤</th><th>미룬 정비</th><th>붙이기 전</th><th>붙인 뒤</th><th>답안지</th></tr>{rows}</table><h2>검토가 짚은 줄</h2>'
                      + (f'<p class="note">짚은 줄이 없는 보고서: {e(", ".join(clean))}</p>' if clean else '') + cards), encoding='utf-8', newline='\n')
    return p


# ───────────── 승인 화면 ─────────────
def record(v):
    """승인할 때 함께 보일 기록 하나 — 기록에서 옮긴 그대로다."""
    from app.utils import approval
    tool = v.get('tool')
    if v.get('problem') or tool not in ('night_values', 'inspection_lines', 'list_requests', 'production_orders'):
        return approval.view_html(v)
    rows = approval.table_rows(v.get('value')) or []
    cols = [k for k in dict.fromkeys(k for r in rows for k in r) if any(not approval.blank(r.get(k)) for r in rows)]
    if tool == 'list_requests':
        cols = [k for k in REQUEST if k in cols]
    elif len({r.get('설비') for r in rows}) == 1:                          # 카드의 제목에 설비가 있으니 한 대뿐이면 되풀이하지 않는다
        cols = [c for c in cols if c != '설비']
    if not rows:
        body = '<ul class="old"><li>없음</li></ul>'
    elif tool == 'inspection_lines':
        whose = lambda r: (r.get('자리') or '').split('_')[0]
        part, unit, body, many = None, None, '', len({whose(r) for r in rows}) > 1
        for r in rows:
            if many and whose(r) != unit:                                    # 여러 대를 한 번에 정할 때는 어느 설비의 기록인지 앞에 적는다
                part, unit = None, whose(r)
                body += f'<li class="unit">{e(nights.called(unit))}</li>'
            where = r.get('적은 곳') or ''
            body += f'<li{" class=left" if where == "남은 일" else ""}>' + (f'<span class="at">{e(where)}</span>' if where and where != part else '') + e(r.get('적힌 글', '')) + '</li>'
            part = where
        body = f'<ul class="old">{body}</ul>'
    else:
        body = ''
        for have, part in groupby(rows, key=lambda r: [c for c in cols if c in r]):      # 칸이 다른 줄(값을 잰 센서와 설비의 상태)은 표를 나눈다
            body += '<table><tr>' + ''.join(f'<th>{e(REQUEST.get(c, c))}</th>' for c in have) + '</tr>' + ''.join('<tr>' + ''.join(f'<td>{e(nights.called(r[c]) if c == "설비" else r[c])}</td>' for c in have) + '</tr>' for r in part) + '</table>'
    return f'<h4>{e(v["name"])}</h4>{body}'


def draft(entry):
    """초안의 칸마다 (부르는 이름, 값, 꼭 채워야 하는데 비었나)."""
    from app.utils import approval
    props, need, given = entry['parameters'].get('properties', {}), entry['parameters'].get('required', []), entry['arguments']
    unit, out = {'hours': '시간', 'stop_hours': '시간'}, []
    for k in [*props, *(k for k in given if k not in props)]:
        v = given.get(k)
        if not approval.blank(v) or k in need:
            out.append((approval.field_label(k, props.get(k)), '(빈 칸)' if approval.blank(v) else named(str(v)) if k == 'asset' else f'{v}{unit.get(k, "")}', approval.blank(v)))
    return out


def outcome(entry):
    """정한 것 하나 → (마지막 결정, 등록 번호 · 고친 칸 · 까닭)."""
    from app.utils import approval
    d = (entry.get('decisions') or [{}])[-1]
    number = re.search(r'MR-\d+-\d+', json.dumps(d.get('result'), ensure_ascii=False) or '')
    label = lambda k: approval.field_label(k, entry['parameters'].get('properties', {}).get(k))
    edits = ' · '.join(f'{label(c["칸"])} {c["고치기 전"] or "(빈 칸)"} → {c["고친 뒤"]}' for c in d.get('changes') or [])
    return d, ' · '.join(x for x in (number[0] if number else '', edits, d.get('reason') or '') if x)


def approvals():
    """승인 화면 — 터미널의 pending · approve · edit · reject가 부른다(app/utils/registering.py)."""
    from app.utils import approval, registering
    found = approval.entries()
    waiting, done = ([x for x in found if x['status'] in s] for s in (approval.WAITING, approval.DECIDED))
    given = lambda x, k: x['arguments'].get(k)
    title = lambda x: f'{named(str(given(x, "asset")))} {given(x, "task")}' if given(x, 'task') else str(x.get('title') or x['tool'])
    roles = any(x.get('approver') for x in waiting)
    who = lambda x: x.get('approver') or (registering.ROLE if roles else '')      # 자리를 가르는 코드가 이름을 돌려주지 않은 초안은 아침 담당자가 정한다
    index =''.join(f'<tr><td><a href="#n{x["number"]}"><b>{x["number"]}번</b></a></td><td><a href="#n{x["number"]}">{e(title(x))}</a></td>'
                    + ('<td class="empty">(빈 칸)</td>' if approval.blank(given(x, 'due')) else f'<td>{e(given(x, "due"))}</td>') + f'<td>{e(given(x, "stop_hours") if given(x, "stop_hours") is not None else 0)}시간</td>'
                    + (f'<td>{e(who(x))}</td>' if roles else '') + '</tr>' for x in waiting)
    cards = ''
    for x in waiting:
        n, role = x['number'], approval.as_role(x['approver']) if x.get('approver') else ''
        rows = ''.join(f'<dt>{e(name)}</dt><dd{" class=empty" if empty else ""}>{e(value)}</dd>' for name, value, empty in draft(x))
        cards += (f'<div class="card" id="n{n}"><div class="who"><span class="no">{n}번</span><b>{e(title(x))}</b>' + (f'<span class="tag warn">정할 사람 {e(who(x))}</span>' if roles else '') + '</div>'
                  + (f'<p><span class="tag bad">실행 실패</span> {e(x["decisions"][-1]["failed"])}</p>' if x['status'] == '실행 실패' and x.get('decisions') else '')
                  + f'<div class="draft"><div class="side"><h4>에이전트가 올린 초안</h4><dl class="pair">{rows}</dl>{f"<h4 class=said>에이전트의 설명</h4><p>{e(easy(why))}</p>" if (why := (x.get("context") or {}).get("why")) else ""}</div><div>{"".join(map(record, x.get("view", []))) or "<p class=note>함께 보일 기록을 아직 정하지 않았습니다.</p>"}</div></div>'
                  + f'<p class="cmd">python run.py approve {n} --by 이름{e(role)}<br>python run.py edit {n} 칸=값 --by 이름{e(role)}<br>python run.py reject {n} --reason "까닭" --by 이름{e(role)}</p></div>')
    log = ''.join(f'<tr><td>{x["number"]}번</td><td>{e(title(x))}</td><td><span class="tag {"warn" if x["status"] == "반려" else "ok"}">{e(x["status"])}</span></td><td>{e(d.get("by") or "")}<span class="sub-line">{e(d.get("role") or "")}</span></td><td>{e(more)}</td></tr>'
                  for x in reversed(done) for d, more in [outcome(x)])
    body = (headline(f'승인을 기다리는 정비 요청이 {len(waiting)}건 있습니다' if waiting else '승인을 기다리는 정비 요청이 없습니다', '승인하거나 고쳐서 승인한 것만 정비팀에 등록됩니다.' if waiting else '', 'info' if waiting else 'ok')
            + (f'<table class="fit"><tr><th>번호</th><th>할 일</th><th>언제까지</th><th>설비 정지</th>{"<th>정할 사람</th>" if roles else ""}</tr>{index}</table>' if waiting else '') + cards
            + (f'<h2>이미 정한 것</h2><table><tr><th>번호</th><th>할 일</th><th>결정</th><th>누가</th><th>등록 번호 · 고친 칸 · 까닭</th></tr>{log}</table>' if done else ''))
    p, here = nights.ROOT / approval.PAGE, nights.out('x').parent
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(page('승인 화면', '정비 요청은 등록되면 정비팀이 사람과 부품을 잡기 시작합니다', body, trail(7, made(here), f'nights/{here.name}/')), encoding='utf-8', newline='\n')
    join_up(here)
    return p
