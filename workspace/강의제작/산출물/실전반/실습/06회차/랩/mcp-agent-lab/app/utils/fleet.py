"""설비마다 같은 일을 맡기고 한 표로 모은다 — 미리 만들어 둔 코드, 고치지 않는다. run.py의 fleet 명령과 ask --with-table이 부른다.

- 설비 목록은 정비 시스템의 점검 기록 폴더(maintenance-system/inspections/)에 있는 설비 모두다. 설비마다 에이전트를 따로 한 번씩 돌린다.
- 모으는 것: 결과의 형식에 담긴 목록의 줄 — 끝나서 뺀 일 · 사람이 정할 것의 목록은 두고, 「확인하지 못한 …」 목록에서는 점검 기록의 자리(파일:줄)를 가리키는
  줄만 가져온다(읽지 못한 기록 · 정비 요청의 까닭은 정비가 아니다). 목록마다 표 하나이고, 이름은 스킬이 정한 그대로 둔다.
- 차례와 번호: 목록 안에서는 오래된 일부터(줄에 적힌 날 가운데 가장 오래된 날), 목록끼리는 말이 먼저 끊긴 것부터(목록에 적힌 날 가운데 가장 최근 날) 놓아 번호를
  단다 — 그래서 기록에서 사라진 일의 목록이 맨 위에 온다. 모은 표 · 에이전트에게 주는 표 · 회의 자료의 번호가 모두 같다.
- 설비를 골라 맡기면(fleet "…" 5) 모아 둔 표에서 그 설비의 줄만 바꾼다. 모아 둔 표가 없거나 맡긴 일이 다르면 고른 설비만으로 새로 쓴다.
- 쓰는 것: output/fleet.html(모은 표) · output/fleet.json. 설비마다의 실행 기록과 결과는 output/result.html · output/trace/에 있다.
- ask에 --with-table을 붙이면 모은 표를 맡기는 글 뒤에 붙여 주고(with_table), 회의에서 볼 한 장을 쓴다(output/meeting.html — 표는 코드가 그대로 옮기고,
  에이전트가 찾은 것을 첫 표 바로 아래에 둔다).
"""
import html
import json
import re

from app.ui.agent_page import CSS, job_value_html, rows_table
from app.ui.theme import HEAD
from app.utils import lab_agent

TABLE = 'output/fleet.json'
PAGE, MEETING = 'output/fleet.html', 'output/meeting.html'
RECORDS = 'maintenance-system/inspections'
PLACE = re.compile(r'HYD-\d{2}_\d{4}-\d{2}-\d{2}(?:\.md)?\s*:\s*\d+(?:, \d+)*')      # 점검 기록의 자리 — 파일:줄
WHOLE = re.compile(PLACE.pattern + r'|MR-\d{4}-\d{3}|\d{4}-\d{2}-\d{2}')            # 좁은 칸에서도 두 줄로 갈리면 안 되는 토막 — 기록의 자리 · 요청 번호 · 날짜
NOT_LEFT = ('뺀', '정할')          # 이 말이 든 이름의 목록은 남은 정비가 아니다
UNREAD = '확인'                    # 이 말이 든 이름의 목록(확인하지 못한 것 …)은 기록의 자리를 가리키는 줄만 가져온다
LIST = '목록'
# 모은 표는 칸이 열 개를 넘어, 이 파일이 쓰는 두 화면만 창을 넓게 쓴다. 긴 칸 이름은 두 줄로 꺾고, 셋째 칸(할 일)과 끝의 두 칸(정비 요청)은 좁아지지 않게 둔다.
WIDE = 'main{max-width:1720px;padding:40px 24px 80px} .card{padding:16px} th{white-space:normal} th,td{padding:12px 10px} td:nth-child(3){min-width:8em} td:nth-last-child(-n+2){min-width:6.4em}'


def assets_of(root):
    """정비 시스템에 점검 기록이 있는 설비들(파일 이름의 앞부분)."""
    return sorted({p.stem.rsplit('_', 1)[0] for p in (root.parent / RECORDS).glob('*_*.md')})


def left_items(asset, values):
    """한 설비의 결과에서 모을 줄들 — 무엇을 가져오는지는 머리 설명."""
    return [{LIST: name, '설비': asset} | {k: v for k, v in item.items() if k != '설비'}
            for name, listed in values.items() if isinstance(listed, list) and not any(w in name for w in NOT_LEFT)
            for item in listed if isinstance(item, dict) and (UNREAD not in name or PLACE.search(json.dumps(item, ensure_ascii=False)))]


def days(value):
    """줄이나 목록에 적힌 날들(오래된 것부터). 날이 없으면 맨 뒤로 가게 한다."""
    return sorted(re.findall(r'\d{4}-\d{2}-\d{2}', json.dumps(value, ensure_ascii=False))) or ['9999-99-99']


def tables(rows):
    """모은 줄들을 차례대로 번호를 달아 목록마다 나눈다 → [(목록 이름, 줄들)]."""
    lists = {}
    for row in sorted(rows, key=lambda r: (days(r)[0], r['설비'])):
        lists.setdefault(row[LIST], []).append({k: v for k, v in row.items() if k != LIST})
    out, no = [], 0
    for name, listed in sorted(lists.items(), key=lambda x: days(x[1])[-1]):
        out.append((name, [{'번호': no + i} | row for i, row in enumerate(listed, 1)]))
        no += len(listed)
    return out


def table_html(name, rows):
    return f'<h2>{html.escape(name)} {len(rows)}건</h2><div class="card">{rows_table(rows)}</div>'


def document(title, sub, body):
    e = html.escape
    return ('<!doctype html><html lang="ko"><head><meta charset="utf-8">' + HEAD + f'<title>{e(title)}</title><style>{CSS}{WIDE}</style></head><body><main>'
            f'<h1>{e(title)}</h1><p class="sub">{e(sub)}</p>' + WHOLE.sub(lambda m: f'<span class="nb">{m[0]}</span>', ''.join(body)) + '</main></body></html>')


def gather(root, work, agent, runs, say):
    """설비마다의 실행 기록 [(설비, 기록 파일)]에서 남은 정비를 모아 표를 쓴다 → output/fleet.json · fleet.html."""
    path, picked = root / TABLE, [asset for asset, _ in runs]
    kept = json.loads(path.read_text(encoding='utf-8')) if path.is_file() and picked != assets_of(root) else None
    if kept and kept['work'] != work:
        kept = None
    rows = [r for r in kept['rows'] if r['설비'] not in picked] if kept else []
    missing = [m for m in kept['not_gathered'] if m.split(' — ')[0] not in picked] if kept else []
    assets = sorted({*picked, *(kept['assets'] if kept else [])})
    for asset, path in runs:
        values = (json.loads(path.read_text(encoding='utf-8')).get('result') or {}).get('values')
        if isinstance(values, dict):
            rows += left_items(asset, values)
        else:
            missing.append(f'{asset} — 결과를 형식에 담지 못해 표에 넣지 못했습니다. 까닭은 result.html의 그 설비 칸에 있습니다.')
    (root / TABLE).write_text(json.dumps({'work': work, 'agent': agent, 'assets': assets, 'rows': rows, 'not_gathered': missing},
                                         ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    for m in missing:
        say('  ' + m)
    lists = tables(rows)
    if kept:
        say(f'모아 둔 표에서 {" · ".join(picked)}의 줄만 바꿨습니다.')
    say(f'모은 정비 {len(rows)}건 — 설비 {len(assets) - len(missing)}대' + ''.join(f' · {name} {len(listed)}건' for name, listed in lists))
    body = [f'<div class="card stop"><p class="text">{html.escape(m)}</p></div>' for m in missing] + [table_html(*x) for x in lists]
    body += ([] if rows else ['<div class="card"><p>모은 일이 없습니다.</p></div>']) + ['<p class="note">설비마다의 결과와 실행 기록은 result.html에 있습니다.</p>']
    out = root / PAGE; again = out.exists()
    out.write_text(document('설비마다 맡겨 모은 표', f'맡긴 일 「{work}」 · {agent} · 설비 {len(assets) - len(missing)}대에서 {len(rows)}건', body), encoding='utf-8', newline='\n')
    say(f'모은 표: {PAGE}' + again * ' — 열린 화면에서 F5로 새로 고침합니다.')
    return out


def add_arguments(parser):
    parser.add_argument('--with-table', action='store_true', help=f'ask: fleet이 모은 표({TABLE})를 맡기는 글 뒤에 붙여 준다')


def kept_tables(root):
    """fleet이 모아 둔 표 — 표가 없거나 설비가 다 모이지 않았으면 그 까닭으로 멈춘다."""
    path = root / TABLE
    if not path.is_file():
        raise ValueError(f'모은 표({TABLE})가 없습니다 — python run.py fleet "…"으로 먼저 모읍니다.')
    kept = json.loads(path.read_text(encoding='utf-8'))
    lacking = [f'{a} — 맡기지 않았습니다.' for a in assets_of(root) if a not in kept['assets']] + kept['not_gathered']
    if lacking:
        raise ValueError('모은 표에 빠진 설비가 있습니다. python run.py fleet "…"으로 다시 모읍니다.\n' + '\n'.join('  ' + x for x in lacking))
    return tables(kept['rows'])


def with_table(root, text):
    """맡기는 글 뒤에 모은 표를 붙인 글."""
    out = [text, '', f'## 설비마다 맡겨 모은 표({TABLE}) — 코드가 회의 자료에 그대로 옮겨 넣는다']
    for name, rows in kept_tables(root):
        out += ['', f'### {name} {len(rows)}건'] + [json.dumps(row, ensure_ascii=False) for row in rows]
    return '\n'.join(out)


def write_meeting(root, trace_file, say):
    """--with-table로 받은 결과와 모은 표로 회의에서 볼 한 장을 쓴다 → output/meeting.html. 결과가 형식에 담기지 않았으면 쓰지 않고 None."""
    result = json.loads(trace_file.read_text(encoding='utf-8')).get('result') or {}
    values = result.get('values')
    if not isinstance(values, dict):
        say('결과를 형식에 담지 못해 회의 자료를 쓰지 않았습니다 — 까닭은 output/result.html에 있습니다.')
        return None
    lists = [(f'{name} {len(rows)}건', table_html(name, rows)) for name, rows in kept_tables(root)]
    found = [(str(name), f'<h2>{html.escape(str(name))}</h2><div class="card">{job_value_html(value)}</div>') for name, value in values.items()
             if not result.get('fields') or name in result['fields']]      # 형식에 없는 이름(표를 다시 옮겨 적은 것 같은)은 넣지 않는다
    parts = lists[:1] + found + lists[1:]
    out = root / MEETING; again = out.exists()
    out.write_text(document('정비 회의 자료', ' · '.join(name for name, _ in parts), [part for _, part in parts]), encoding='utf-8', newline='\n')
    say(f'회의 자료: {MEETING}' + again * ' — 열린 화면에서 F5로 새로 고침합니다.')
    return out
