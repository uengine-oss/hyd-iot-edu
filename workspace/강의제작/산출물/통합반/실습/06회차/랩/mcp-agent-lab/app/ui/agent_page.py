"""에이전트 실행 결과 화면(output/result.html) — 미리 만들어 둔 코드, 고치지 않는다. app/utils/lab_agent.py가 경보를 다 돌린 뒤 page()를 부른다.

순수 HTML · CSS · 작은 바닐라 JS만 쓴다(서버 · 설치 없음 — 글꼴만 웹 글꼴을 받고, 못 받으면 운영체제 글꼴로 그린다). 모양은 app/ui/theme.py(모든 랩이 함께 쓰는
한 벌)이고, 이 화면에만 있는 부품(걸음 상자 · 실행 기록 글 상자) 모양만 아래에 더한다. 맨 위 띠에 돌린 경보가 어떻게 끝났는지, 그 아래 경보마다 결론과 답안지를 나란히,
경보마다 걸음 줄을 나란히 두고, 실행 기록 · 지시 · 도구 목록은 접어 둔다. 대화로 맡긴 실행은 주고받은 말을 오간 차례대로, 걸음 줄은 걸음 하나에 한 줄로 둔다(아래 「대화로 맡긴 실행」).
화면으로 나가는 글은 모두 lab_agent.hide를 지나 키와 절대 경로가 가려진다.
"""
import csv
from datetime import datetime
import html
import json
import re

from app.ui.theme import CSS as THEME, HEAD, TONE
from app.utils.lab_agent import FILES, STATUS_TAG, from_file, hide, josa, tokens_text
from app.utils import lab_agent as _agent

CSS = THEME + '''
.text{white-space:pre-wrap;overflow-wrap:anywhere}
.prose{overflow-wrap:anywhere}.prose p{margin:0 0 8px}.prose p.h{font-weight:750;margin-top:4px}.prose ul,.prose ol{margin:0 0 10px;padding-left:22px}.prose li{margin:3px 0}
ol.vals,ul.vals{margin:0;padding-left:20px;font-size:14px;line-height:1.6;overflow-wrap:anywhere}ol.vals li,ul.vals li{margin:2px 0 6px}ol.vals b,ul.vals b{font-weight:650;color:var(--ink2)}
.prose code.ic{font:13px/1.4 var(--mono);color:var(--ink2);background:#f1f3f6;border-radius:4px;padding:1px 5px;overflow-wrap:anywhere}
.prose table.md{font-size:14px;margin:4px 0 12px;width:auto;min-width:100%}.prose table.md th,.prose table.md td{padding:7px 10px;overflow-wrap:normal;word-break:keep-all}.prose table.md td{min-width:3.5em}
.card h3 .tag{margin-left:8px;vertical-align:1px}
td.half{width:50%} td.half.wide{width:60%} td.half.narrow{width:40%} td.third{width:43%}
.problem{background:var(--bad-soft);color:var(--bad);border-radius:var(--radius-s);padding:8px 12px;margin:6px 0;font-weight:600;font-size:14.5px}
.meta{color:var(--muted);font-size:14px;margin:2px 0 8px}
.call{display:block;margin:0 0 10px}.call b{font-weight:700;color:var(--ink)}
.call code{display:block;color:var(--ink2);font-size:13.5px;line-height:1.6;margin-top:2px}
.call code .v{white-space:nowrap}.call code .v.long{white-space:normal;overflow-wrap:anywhere}
.call .tag{margin-left:6px}
td.n{color:var(--muted);white-space:nowrap;width:1%;font-size:14px}
td.end{color:var(--ok);font-weight:650}
.grid{overflow:auto}
.step{border-left:3px solid var(--accent-soft);padding-left:14px;margin:14px 0}
.step h4{font-size:15.5px;margin:0 0 4px}
.label{font-size:13.5px;color:var(--muted);margin:10px 0 2px}
pre{margin:4px 0 10px;padding:12px 14px;background:#f8f9fb;border:1px solid var(--line);border-radius:var(--radius-s);white-space:pre-wrap;overflow-wrap:anywhere;
  font:13px/1.55 var(--mono);color:var(--ink2);max-height:420px;overflow:auto}
.nw{white-space:nowrap}
.lead a,.say a{color:inherit;text-underline-offset:3px}.talk{display:flex;flex-direction:column;gap:12px}.say{max-width:82%;border-radius:14px;padding:10px 16px}.say.me{align-self:flex-end;background:var(--accent-soft)}.say.bot{align-self:flex-start;background:#f4f5f8}
.say .who{font-size:13.5px;color:var(--muted);margin-bottom:2px}.say .prose>:last-child{margin-bottom:0}
.steps td.tool{white-space:nowrap;width:1%;padding-right:22px}.steps .tag{margin-left:8px;font-size:13px;padding:1px 9px}.tag.read{background:#f1f3f6;color:var(--ink2)}
.steps .v{display:inline-block;max-width:100%;margin-right:16px;overflow-wrap:anywhere}.steps .k{color:var(--muted);font-size:14px;margin-right:6px}.steps .line+.line{margin-top:6px}.steps tr.turn>td{background:#f8f9fb;font-weight:700}
.steps details.long{border:0;border-radius:var(--radius-s);background:#f8f9fb;margin:6px 0 0;padding:0 14px}.steps details.long[open]{padding-bottom:10px}
.steps details.long summary{font-weight:500;font-size:15px;color:var(--ink);padding:7px 0}.steps .more{color:var(--accent);font-size:14px;font-weight:650;margin-left:12px}.steps details[open] .more{display:none}
h2 button{font:inherit;font-size:13.5px;font-weight:650;color:var(--ink2);background:var(--card);border:1px solid var(--line);border-radius:999px;padding:3px 14px;cursor:pointer;margin-left:10px;vertical-align:2px}
'''
JS = ('<script>document.querySelectorAll("button.all").forEach(function(b){b.addEventListener("click",function(){'
      'var open=b.dataset.open!=="1";document.querySelectorAll("details.trace").forEach(function(d){d.open=open});'
      'b.dataset.open=open?"1":"0";b.textContent=open?"모두 접기":"모두 펼치기"})})</script>')
STOP_LABEL = {'answered': '종료 조건 — 도구 요청 없이 답함', 'max_turns': '종료 조건 — 걸음 한도에 닿음', 'relay_error': 'LLM에 보내지 못해 멈춤',
              'truncated': '답이 길이 한도에서 잘려 멈춤', 'no_record': '답 기록에 없는 요청이라 멈춤', 'interrupted': '답을 받는 중에 Ctrl+C로 멈춤'}
STOP_TONE = {'answered': 'ok', 'max_turns': 'warn', 'relay_error': 'bad', 'truncated': 'bad', 'no_record': 'bad', 'interrupted': 'warn'}


def e(x):
    return html.escape(hide(x))


BR = re.compile(r'&lt;br\s*/?&gt;', re.I)      # 이스케이프한 칸 글 속의 <br>
TABLE_RULE = re.compile(r'^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?$')     # 표 머리 아래 가름 줄 |---|:--:|


def md_table(rows):
    """「| 칸 | 칸 |」 줄 묶음 → 표. 둘째 줄이 가름 줄(---)이면 첫 줄을 머리로, 아니면 모두 몸으로. 칸 수가 모자란 줄은 빈 칸으로 채운다."""
    cells = [[BR.sub('<br>', c.strip()) for c in r.strip().strip('|').split('|')] for r in rows]      # 칸 안 줄바꿈 <br>(LLM이 표 칸에 흔히 쓴다)은 글자로 두지 않고 줄을 바꾼다
    head = cells[0] if len(cells) > 1 and TABLE_RULE.match(rows[1].strip()) else None
    body = cells[2:] if head else cells
    width = max(len(r) for r in ([head] if head else []) + body)
    fill = lambda r: r + [''] * (width - len(r))
    th = ''.join(f'<th>{c}</th>' for c in fill(head)) if head else ''
    return ('<div class="grid"><table class="md">' + (f'<thead><tr>{th}</tr></thead>' if th else '')
            + '<tbody>' + ''.join('<tr>' + ''.join(f'<td>{c}</td>' for c in fill(r)) + '</tr>' for r in body) + '</tbody></table></div>')


def prose(text):
    """모델이 쓴 글(결론 · 결과)을 읽기 쉽게: 제목 줄(#)은 굵게, `- ` 줄은 목록, `1. ` 줄은 번호 목록, 「| … |」 줄 묶음은 표, **굵게**는 굵게,
    백틱으로 감싼 글(`evd:…` 같은 이름)은 글자 모양만 바꾼 이름으로(백틱이 글로 남지 않게), 빈 줄은 문단 나눔. ``` 울타리 안(JSON · 코드)은 줄 모양 그대로 한 상자에. 나머지 글자는 그대로 이스케이프해 보인다."""
    out, items, kind, rows, first = [], [], None, [], 1

    def flush():
        nonlocal items, kind, rows, first
        if items:
            out.append(f'<{kind}' + (f' start="{first}"' if kind == 'ol' and first != 1 else '') + '>' + ''.join(f'<li>{x}</li>' for x in items) + f'</{kind}>')
        if rows:
            out.append(md_table(rows))
        items, kind, rows, first = [], None, [], 1

    fence = None                            # ``` 울타리 안의 줄들(JSON · 코드) — 줄마다 문단으로 흩지 않고 줄 모양 그대로 한 상자에
    for raw in e(text).split('\n'):
        if raw.strip().startswith('```'):
            if fence is None:
                flush()
                fence = []
            else:
                out.append('<pre>' + '\n'.join(fence) + '</pre>')
                fence = None
            continue
        if fence is not None:
            fence.append(raw)
            continue
        line = re.sub(r'`([^`]+)`', r'<code class="ic">\1</code>', re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', raw.strip()))
        if line.startswith('|'):            # 표 줄 — 이어진 줄을 모아 한 표로
            if items:
                flush()
            rows.append(line)
            continue
        bullet, numbered = re.match(r'^[-*]\s+', line), re.match(r'^\d+[.)]\s+', line)
        if bullet or numbered:
            want = 'ul' if bullet else 'ol'
            if rows or (items and kind != want):
                flush()
            if numbered and not items:          # 번호 목록의 첫 줄 — 그 번호부터 센다(글 중간에 다시 시작한 「2.」가 1로 보이지 않게)
                first = int(re.match(r'\d+', line)[0])
            kind = want
            items.append(line[(bullet or numbered).end():])
            continue
        flush()
        if line.startswith('#'):
            out.append(f'<p class="h">{line.lstrip("#").strip()}</p>')
        elif line:
            out.append(f'<p>{line}</p>')
    flush()
    if fence is not None:                   # 닫히지 않은 울타리(답이 잘림) — 받은 줄은 그대로 보인다
        out.append('<pre>' + '\n'.join(fence) + '</pre>')
    return '<div class="prose">' + ''.join(out) + '</div>'


def pretty(value):
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return value
    return compact(value)


def compact(value, indent=0, width=96):
    """JSON을 읽기 쉽게: 한 줄에 들어가는 목록 · 객체는 한 줄로 두고, 넘치는 것만 펼친다(값 하나에 한 줄씩 늘어지지 않게)."""
    one = json.dumps(value, ensure_ascii=False)
    if not isinstance(value, (dict, list)) or indent + len(one) <= width:
        return one
    pad = ' ' * (indent + 2)
    if isinstance(value, dict):
        items = [f'{pad}{json.dumps(k, ensure_ascii=False)}: {compact(v, indent + 2, width)}' for k, v in value.items()]
        return '{\n' + ',\n'.join(items) + '\n' + ' ' * indent + '}'
    return '[\n' + ',\n'.join(pad + compact(v, indent + 2, width) for v in value) + '\n' + ' ' * indent + ']'


def tools_source(origins):
    """도구 목록 칸 머리의 출처 — 에이전트 안 도구 파일(있을 때)과 확장이 더한 도구가 온 곳들. 자기 도구 파일이 없는 에이전트(정비팀 에이전트)에 없는 파일을 적지 않는다."""
    own = [FILES['tools']] if (_agent.ROOT / FILES['tools']).is_file() else []
    return ' · '.join(own + sorted(set(origins.values())))


def picked_time(run_id):
    """「HYD-01@2026-11-24T02:00:00+09:00」 → 「HYD-01 · 11월 24일 02:00」(꼴이 다르면 받은 그대로)."""
    m = re.fullmatch(r'(.+)@\d{4}-(\d\d)-(\d\d)T(\d\d:\d\d)(?::\d\d)?.*', run_id)
    return f'{m[1]} · {int(m[2])}월 {int(m[3])}일 {m[4]}' if m else run_id


def run_title(trace):
    if trace['alarm'].get('title'):                  # 경보가 아닌 일(run.py · 확장의 명령이 만든 일) — 그 일의 이름, 다른 에이전트가 맡았으면 그 이름도
        agent = trace['request'].get('agent')
        label = trace['request'].get('agent_label') or (f'{agent} 에이전트' if agent else '')
        title = trace['alarm']['title'] + (f' — {label}' if label else '')
    else:
        title = f'경보 {trace["alarm"]["id"]}' if from_file(trace) else '직접 고른 때 — ' + picked_time(trace['alarm']['id'])
    removed = trace['request']['tools_removed']
    if removed:
        return title + f' — {", ".join(removed)} 뺌'
    if trace.get('_compare'):                        # 도구를 뺀 실행 옆에 둔, 앞서 도구를 다 붙여 돌린 기록 — 언제 돌린 것인지 함께(지시를 고치기 전 기록일 수 있다)
        when = trace['started_at']
        return title + f' — 도구 다 붙임({when[5:7].lstrip("0")}월 {when[8:10].lstrip("0")}일 {when[11:16]}에 돌린 기록)'
    return title


def stop_badge(trace):
    reason = trace['stopped']['reason']
    return f'<span class="tag {STOP_TONE[reason]}">{e(STOP_LABEL[reason])} · 걸음 {len(trace["steps"])}</span>'


def lead(traces, notes):
    """맨 위 띠: 돌린 경보가 어떻게 끝났는지 한 줄. 맞다 · 틀리다는 가르지 않는다(답안지로 채점하는 일은 학생이 눈으로). 도구 오류나 결과 형식 알림이 있으면
    끝까지 답했어도 초록으로 두지 않는다 — 한눈에 보는 자리가 아래 빨간 글과 반대로 말하지 않게."""
    n = len(traces)
    counts = {r: sum(t['stopped']['reason'] == r for t in traces) for r in STOP_LABEL}
    flagged = sum(1 for t in traces if (t.get('result') or {}).get('problems')
                  or any(r['status'] == 'error' for s in t['steps'] for r in s.get('tool_runs', [])))
    gone = sum(1 for t in traces if t.get('notes'))       # 확장이 남긴 알림(쓸 수 없던 서버 같은) — 끝까지 답했어도 초록으로 두지 않는다
    if counts['relay_error'] or counts['truncated'] or counts['no_record'] or notes:
        tone, text = 'stop', '돌리다 멈춘 곳이 있어요 — 위 빨간 상자의 안내를 먼저 보세요'
    elif gone:                # 쓸 수 없던 서버가 먼저다 — 그 탓에 생긴 형식 알림에 가려지지 않게(함께 있으면 둘 다 센다)
        tone, text = 'warn', (f'{n}건 가운데 {gone}건은 쓸 수 없던 서버가 있는 채로 돌았어요' + (f'(도구 오류나 결과 형식 알림 {flagged}건)' if flagged else '')
                              + ' — 아래 빨간 글을 보세요')
    elif flagged:
        tone, text = 'warn', f'{n}건 가운데 {flagged}건에 도구 오류나 결과 형식 알림이 있어요 — 아래 빨간 글을 보세요'
    elif counts['max_turns']:
        tone, text = 'warn', (f'{n}건 가운데 {counts["max_turns"]}건이' if n > 1 else '에이전트가') + ' 걸음 한도에 닿아 답 없이 멈췄어요'
    elif counts['interrupted']:
        tone, text = 'warn', '답을 받는 중에 멈췄어요 — 그 앞까지 주고받은 말은 아래에 있어요'
    elif all(t['alarm'].get('kind') == 'chat' for t in traces):
        tone, text = 'ok', '에이전트가 말마다 답하고 대화를 끝냈어요'
    else:
        tone, text = 'ok', (f'{n}건 모두 에이전트가 도구 요청 없이 답을 내고 끝냈어요' if n > 1 else '에이전트가 도구 요청 없이 답을 내고 끝냈어요')
    ink, bg = TONE[tone]
    sheet = any(has_sheet(t) for t in traces)      # 답안지가 없는 일(그래프에서 부품 찾기 · 답안지를 안 만든 설비)만 돌렸으면 답안지 말을 하지 않는다
    where = '결론 옆에' if any(from_file(t) for t in traces) else '결과 아래에'      # 경보는 칸 표라 옆, 그 밖의 일은 표라 아래(job_block)
    return (f'<div class="lead" style="color:{ink};background:{bg}">{e(text)}'
            + (f'<p>{where} 미리 적어 둔 답안지를 두었어요. 글자가 달라도 가리키는 것이 같으면 같은 답입니다.</p>' if sheet else '')
            + (chat_facts(traces) if traces[0]['alarm'].get('kind') == 'chat' else '') + '</div>')


def answer_object(text):
    """마지막 답이 JSON 객체 글이면 그 dict, 아니면 None — 결과의 형식을 쓰는 랩의 답은 {"이름": 값} 꼴이라 따옴표 · 괄호째 보이지 않고 이름마다 풀어 보인다."""
    try:
        value = json.loads(text) if isinstance(text, str) else None
    except ValueError:
        return None
    return value if isinstance(value, dict) else None


def inline_html(v):
    """값 하나를 한 줄 글로 — 객체는 「이름 값 · 이름 값」, 목록은 쉼표로 잇는다(괄호 · 따옴표 없이). 안에 든 객체는 괄호로 묶는다."""
    if isinstance(v, dict):
        return ' · '.join(f'<b>{e(k)}</b> ' + (f'({inline_html(x)})' if isinstance(x, (dict, list)) and x else inline_html(x)) for k, x in v.items())
    if isinstance(v, list):
        return ', '.join(f'({inline_html(x)})' if isinstance(x, dict) else inline_html(x) for x in v)
    return '없음' if v is None else e(v if isinstance(v, str) else json.dumps(v, ensure_ascii=False))


def value_html(v):
    """결과의 형식 한 칸의 값: 글은 prose, 목록은 번호 목록(항목마다 한 줄), 객체는 「이름 값」 목록 — 학생 코드가 도구 결과를 그대로 옮겨 넣어도 JSON 덩어리로 보이지 않게."""
    if isinstance(v, str):
        return prose(v)
    if isinstance(v, list) and v:
        return '<ol class="vals">' + ''.join(f'<li>{inline_html(x)}</li>' for x in v) + '</ol>'
    if isinstance(v, dict) and v:
        return '<ul class="vals">' + ''.join(f'<li><b>{e(k)}</b> {inline_html(x)}</li>' for k, x in v.items()) + '</ul>'
    return f'<span class="text">{e(pretty(v))}</span>'


def pairs_html(cells):
    return ''.join(f'<p><b>{e(k)}</b><br>{value_html(v)}</p>' for k, v in cells.items())


def conclusion_block(trace, expected):
    """경보 한 건의 끝: 결과의 형식이 있으면 이름마다 에이전트 결과와 답안지를 한 표에 나란히 두고(모델의 답 그대로는 접어 둔다),
    없으면 에이전트의 결론과 답안지를 나란히 둔다. 같은 답을 두 번 늘어놓지 않는다."""
    result, cells, where = trace.get('result'), *(expected or ({}, ''))
    if expected:
        missing = ''
    elif from_file(trace):
        missing = f'<p class="note">{e(FILES["expected"])}에 이 경보의 답이 아직 없습니다.</p>'
    else:
        missing = '<p class="note">기록에 없는 때라 답안지에 이 경보의 답이 없습니다.</p>'
    if trace['final_answer']:
        answer = answer_object(trace['final_answer'])
        left = pairs_html(answer) if answer else prose(trace['final_answer'])
    elif trace['stopped']['reason'] in ('relay_error', 'truncated', 'no_record'):    # 그 까닭은 맨 위 빨간 상자에 이미 있다
        left = '<p class="note">마지막 답 없음 — 멈춘 까닭은 맨 위 빨간 상자에 있습니다.</p>'
    else:
        left = f'<p class="note">마지막 답 없음 — {e(trace["stopped"]["text"])}</p>'
    problems = ''.join(f'<p class="problem">{e(p)}</p>' for p in (result or {}).get('problems', []))
    if result and isinstance(result.get('values'), dict):
        fields = result['fields'] or list(result['values'])
        rows = ''.join(f'<tr><td class="slot">{e(f)}</td><td class="third">{value_html(result["values"].get(f, ""))}</td>'
                       f'<td class="third text">{e(cells.get(f, ""))}</td></tr>' for f in fields)
        rest = {k: v for k, v in cells.items() if k not in fields and v != ''}     # 형식 밖의 답안지 열(답을 가져온 곳 같은 것)
        body = (f'{problems}<div class="grid"><table><thead><tr><th>담은 것</th><th>에이전트 결과</th><th>답안지</th></tr></thead>'
                f'<tbody>{rows}</tbody></table></div>{missing}'
                + ''.join(f'<p class="note"><b>{e(k)}</b> {e(v)}</p>' for k, v in rest.items())
                + (f'<p class="note">답안지 {e(where)}</p>' if where else '')
                + f'<details><summary>LLM의 마지막 답 그대로</summary><pre>{e(trace["final_answer"])}</pre></details>')
    else:
        right = (pairs_html(cells) + f'<p class="note">답안지 {e(where)}</p>') if expected else missing
        body = (f'{problems}<table><thead><tr><th>에이전트의 결론</th><th>답안지</th></tr></thead>'
                f'<tbody><tr><td class="half wide">{left}</td><td class="half narrow">{right}</td></tr></tbody></table>')
    skills = opened_skills(trace)                    # 스킬을 펼친 실행만 — 스킬이 없는 랩의 경보 카드는 그대로
    head = f'<p class="meta">펼친 스킬: {e(", ".join(skills))}</p>' if skills else ''
    return f'<div class="card"><h3>{e(run_title(trace))}{stop_badge(trace)}</h3>{head}{body}</div>'


def rows_table(rows, columns=None):
    """{이름: 값} 줄 목록 → 표 하나(점검 일의 남은 정비 목록 · 답안지처럼 한 일에 여러 줄인 결과). 칸 차례는 columns, 없으면 줄에 나온 차례."""
    columns = columns or list(dict.fromkeys(k for r in rows for k in r if not str(k).startswith('_')))
    head = ''.join(f'<th>{e(c)}</th>' for c in columns)
    # 띄어 쓰지 않은 짧은 값(설비 · 파일:줄 · 요청 번호)은 하이픈에서 쪼개지지 않게 한 줄로 둔다
    whole = lambda v: ' class="nw"' if isinstance(v, str) and v and ' ' not in v and len(v) <= 32 else ''
    # 칸에 다시 {이름: 값} 목록이 들면(묶음 하나에 든 일들) 하나에 한 줄씩, 값만 잇는다
    lines = lambda v: '<br>'.join(' · '.join(inline_html(x) for x in d.values() if x not in ('', None)) for d in v)
    # 한 칸에 파일:줄이 여럿이면 토막마다 한 줄에 둔다 — 그냥 두면 「HYD-」와 「01_2026-11-10.md:20」으로 갈려 어느 기록인지 읽지 못한다
    places = lambda text: re.sub(r'[\w.-]+\.(?:md|csv|json|txt|py):\d+', r'<span class="nw">\g<0></span>', text)
    cell = lambda v: places(lines(v) if isinstance(v, list) and v and all(isinstance(d, dict) for d in v) else inline_html(v))
    body = ''.join('<tr>' + ''.join(f'<td{whole(r.get(c, ""))}>{cell(r.get(c, ""))}</td>' for c in columns) + '</tr>' for r in rows)
    return f'<div class="grid"><table class="md"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def csv_rows(text):
    """첫 줄이 열 이름인 쉼표 글(CSV)이면 {이름: 값} 줄 목록, 아니면 None. 답안지(csv)를 보고 결과의 형식을 쉼표 글로 정한 스킬도 있다 — 그대로 두면 바로 아래 답안지 표와 맞대 읽을 수 없는 글 더미가 된다.
    LLM은 글 속 쉼표를 따옴표로 감싸지 않을 때가 있어, 빈칸으로 시작하는 칸은 앞 칸의 글로 잇는다(「기한 지남, 완료 기록 없음」). 그래도 칸 수가 열 이름과 다른 줄이 있으면 표로 보지 않는다."""
    lines = [r for r in csv.reader(text.strip().splitlines()) if r]
    head = [c.strip() for c in lines[0]] if lines else []
    if len(head) < 3 or len(lines) < 2 or not all(head) or len(set(head)) < len(head):
        return None
    rows = []
    for line in lines[1:]:
        cells = []
        for c in line:
            if cells and c.startswith(' '):
                cells[-1] += ',' + c
            else:
                cells.append(c)
        if len(cells) != len(head):
            return None
        rows.append(dict(zip(head, (c.strip() for c in cells))))
    return rows


def job_value_html(v):
    """경보가 아닌 일의 결과 한 칸: {이름: 값} 줄 목록이나 쉼표 글이면 표로, 아니면 경보와 같은 꼴로."""
    rows = v if isinstance(v, list) and v and all(isinstance(x, dict) for x in v) else csv_rows(v) if isinstance(v, str) else None
    return rows_table(rows) if rows else value_html(v)


def opened_skills(trace):
    """이 실행에서 펼친 스킬 이름(펼친 차례) — 확장이 더한 「스킬」 도구의 기록에서."""
    out = []
    for s in trace['steps']:
        for r in s.get('tool_runs', []):
            args = r['arguments'] if isinstance(r['arguments'], dict) else {}
            if r.get('origin', '').startswith('스킬') and r['status'] == 'ok' and args.get('name') and not args.get('file') and 'script' not in args:
                out += [args['name']] if args['name'] not in out else []
    return out


def has_sheet(trace):
    """화면에 답안지가 실제로 놓이나 — 경보이거나, 맡긴 일의 답안지에 줄이 하나라도 있을 때."""
    return from_file(trace) or bool((trace['alarm'].get('expected') or {}).get('rows'))


def job_block(trace):
    """경보가 아닌 일(점검 기록 · 글로 맡긴 일)의 끝: 맡긴 일, 펼친 스킬, 에이전트 결과(줄 목록은 표로), 그 아래 답안지 표. 경보 칸 표(conclusion_block)와 달리
    결과가 여러 줄이라 위아래로 둔다. 맞다 · 틀리다는 가르지 않는다."""
    result, exp = trace.get('result'), trace['alarm'].get('expected')
    skills = opened_skills(trace)
    head = (f'<p class="meta">펼친 스킬: {e(", ".join(skills))}</p>' if skills else '<p class="meta">펼친 스킬 없음</p>')
    head += ''.join(f'<p class="problem">{e(n)}</p>' for n in trace.get('notes', []))
    problems = ''.join(f'<p class="problem">{e(p)}</p>' for p in (result or {}).get('problems', []))
    if result and isinstance(result.get('values'), dict):
        fields = result['fields'] or list(result['values'])
        mine = ''.join(f'<p><b>{e(f)}</b></p>{job_value_html(result["values"].get(f, ""))}' for f in fields)
        mine += ''.join(f'<p><b>{e(k)}</b></p>{job_value_html(v)}' for k, v in result['values'].items() if k not in fields)
        mine += (f'<p class="note">결과의 형식 {e(result["format_file"])}</p>' if result.get('format_file') else '')
        mine += f'<details><summary>LLM의 마지막 답 그대로</summary><pre>{e(trace["final_answer"])}</pre></details>'
    elif trace['final_answer']:
        answer = answer_object(trace['final_answer'])
        mine = ''.join(f'<p><b>{e(k)}</b></p>{job_value_html(v)}' for k, v in answer.items()) if answer else prose(trace['final_answer'])
    elif trace['stopped']['reason'] in ('relay_error', 'truncated', 'no_record'):
        mine = '<p class="note">마지막 답 없음 — 멈춘 까닭은 맨 위 빨간 상자에 있습니다.</p>'
    else:
        mine = f'<p class="note">마지막 답 없음 — {e(trace["stopped"]["text"])}</p>'
    if exp is None:
        sheet = ''
    elif exp.get('rows'):
        sheet = (f'<h4>답안지</h4>{rows_table(exp["rows"], exp.get("columns"))}'
                 f'<p class="note">답안지 {e(exp["file"])}' + (f' · {e(exp["scope"])}' if exp.get('scope') else '') + '</p>')
    else:
        sheet = f'<p class="note">답안지({e(exp["file"])})에 이 일의 줄이 아직 없습니다' + (f' — {e(exp["scope"])}' if exp.get('scope') else '') + '.</p>'
    return (f'<div class="card"><h3>{e(run_title(trace))}{stop_badge(trace)}</h3>{head}{problems}'
            f'<h4>에이전트 결과</h4>{mine}{sheet}</div>')


# ───────────── 대화로 맡긴 실행(chat) — 주고받은 말과 걸음 줄 ─────────────
# 대화로 부리는 에이전트는 내 노션 · 내 메일 같은 데서 실제로 읽고 쓴다. 그래서 경보 화면과 달리 걸음 하나를 한 줄로 두어 한 일의 차례가 한눈에 보이고, 서버가 도구에 붙인 표시로
# 읽기와 쓰기를 가른다. 넣은 값은 확장이 읽을 말로 풀어 주고(in_words — 번호는 이름으로), 써 넣은 긴 글은 접어 두되 펼치면 줄이 살아 있다. 넣은 값 그대로는 「실행 기록」에 있다.
MINE = re.compile(r'https://(?:[a-z0-9-]+\.)*(?:notion\.com|notion\.so|google\.com)/[^\s<]*[^\s<.,)\]」]')      # 눌러 여는 주소 — 내 노션 · 내 구글만. 남이 쓴 글에서 온 다른 주소는 글자로 둔다
LONG = 80                    # 줄이 여럿이거나 이보다 긴 글은 접는다. 읽기만 하는 도구에 넣은 값(메일을 찾는 조건 같은)은 길어도 접지 않는다 — 무엇을 찾았는지가 볼 것이다


def said_at(step):
    """그 걸음에서 새로 보낸 사람의 말."""
    return [m['content'] for m in step['sent']['new_messages'] if m['role'] == 'user']


def server_tools():
    """연결한 서버의 도구마다 읽기만 하는지(True · False · 표시 없음 None) — 확장의 reads."""
    return {k: v for got in _agent.ext_call('reads') for k, v in got.items()}


def linked(fragment):
    """이미 이스케이프한 글 속의 내 노션 · 구글 주소를 눌러 열 수 있게."""
    return MINE.sub(lambda m: f'<a href="{m[0]}" target="_blank" rel="noopener">{m[0]}</a>', fragment)


def chat_block(trace):
    """사람의 말과 에이전트의 답을 오간 차례대로. 사람과 말을 주고받는 도구(확장의 TALK — 퀴즈 문제를 내는 도구)의 말도 그 자리에 잇는다."""
    agent = trace['request'].get('agent_label') or '에이전트'
    talk = {k: v for ext in _agent.EXTENSIONS for k, v in getattr(ext, 'TALK', {}).items()}
    out, before = '', None

    def say(me, text):
        nonlocal out, before
        who = '' if me == before else f'<div class="who">{"나" if me else e(agent)}</div>'      # 같은 쪽이 이어 말하면 이름을 되풀이하지 않는다
        out, before = out + f'<div class="say {"me" if me else "bot"}">{who}{linked(prose(text)) if text else "<p class=note>(빈 답)</p>"}</div>', me

    for s in trace['steps']:
        for text in said_at(s):
            say(True, text)
        for r in s.get('tool_runs', []):
            for me, text in talk[r['tool']](r) if r['tool'] in talk and r['status'] == 'ok' else ():
                say(me, text)
        if 'received' in s and 'tool_runs' not in s and s['received'].get('finish_reason') != 'length':      # 길이 한도에서 잘린 답은 쓰지 않는다
            say(False, s['received']['text'])
    stop = '' if trace['stopped']['reason'] == 'answered' else f'<p class="note">{e(trace["stopped"]["text"])}</p>'
    result = trace.get('result') or {}
    shaped = ''
    if isinstance(result.get('values'), dict):
        fields = result['fields'] or list(result['values'])
        shaped = '<h4>마지막 답을 결과의 형식에 담은 것</h4>' + ''.join(f'<p><b>{e(f)}</b></p>{job_value_html(result["values"].get(f, ""))}' for f in fields)
    problems = lambda texts: ''.join(f'<p class="problem">{e(x)}</p>' for x in texts)
    return f'<div class="card">{problems(trace.get("notes", []))}<div class="talk">{out}</div>{stop}{problems(result.get("problems", []))}{shaped}</div>'


def value_html_long(name, text):
    """써 넣은 긴 글 — 첫 줄만 보이고 접어 둔다."""
    rows = [x for x in text.splitlines() if x.strip()]
    first = rows[0].strip().lstrip('#-*•').strip()
    return (f'<details class="long"><summary><span class="k">{e(name)}</span>{e(first if len(first) <= 60 else first[:59] + "…")}'
            f'<span class="more">{f"{len(rows)}줄 " if len(rows) > 1 else ""}펼치기</span></summary>{prose(text)}</details>')


def call_values(record, trace, read_only):
    """걸음 줄의 「넣은 값」 — 확장이 풀어 준 줄마다 짧은 값은 이름과 나란히, 긴 글은 그 아래 접어서. 풀어 줄 확장이 없거나 값의 꼴이 틀렸으면 넣은 값 그대로."""
    args = record['arguments']
    if not isinstance(args, dict):
        return e(args)
    told = _agent.ext_call('in_words', record, trace) or [[[(k, v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)) for k, v in args.items()]]]
    out = ''
    for line in told[0]:
        long = [(k, v) for k, v in line if '\n' in v.strip() or (len(v) > LONG and not read_only)]
        short = ''.join('<span class="v">' + (f'<span class="k">{e(k)}</span>' if k and v else '') + (e(v) or f'<b>{e(k)}</b>') + '</span>' for k, v in line if (k, v) not in long)
        out += f'<div class="line">{short}{"".join(value_html_long(k, v) for k, v in long)}</div>'
    return out


def chat_steps(trace):
    """걸음 하나에 한 줄: 걸음 · 도구(온 곳, 읽기 · 쓰기) · 넣은 값. 말이 여럿이면 말마다 그 말을 머리 줄로 둔다."""
    reads, last = server_tools(), trace['steps'][-1]
    several = sum(len(said_at(s)) for s in trace['steps']) > 1
    body = ''
    for s in trace['steps']:
        body += ''.join(f'<tr class="turn"><td colspan="3">나 — {e(x)}</td></tr>' for x in said_at(s) if several)
        runs = s.get('tool_runs', [])
        number = f'<td class="n" rowspan="{max(1, len(runs))}">걸음 {s["step"]}</td>'
        for i, r in enumerate(runs):
            tag = STATUS_TAG.get(r['status'])
            kind = {True: '<span class="tag read">읽기</span>', False: '<span class="tag warn">쓰기</span>'}.get(reads.get(r['tool']), '')
            back = r['result'] if isinstance(r.get('result'), dict) else {}
            if not tag and (back.get('error') or back.get('exit_code') not in (None, 0)):      # 도구는 돌았지만 돌려준 것이 오류 — 에이전트가 읽고 고쳐 다시 부르곤 한다
                tag = '오류를 돌려받음'
            body += (f'<tr>{number if not i else ""}<td class="tool"><b>{e(r["tool"])}</b>' + (f'<span class="tag info">{e(r["origin"])}</span>' if r.get('origin') else '') + kind
                     + (REPLAYED if r.get('replayed') else '') + (f'<span class="tag bad">{e(tag)}</span>' if tag else '') + f'</td><td>{call_values(r, trace, reads.get(r["tool"]))}</td></tr>')
        if not runs:
            answered = 'received' in s and s['received'].get('finish_reason') != 'length'
            text = ('도구 요청 없이 답함 — ' + ('끝' if s is last else '내 다음 말을 기다림') if answered
                    else '답이 길이 한도에서 잘려 멈춤' if 'received' in s else '보냈지만 답을 받지 못해 멈춤')
            body += f'<tr>{number}<td class="{"end" if answered else "note"}" colspan="2">{text}</td></tr>'
        elif s is last and trace['stopped']['reason'] == 'max_turns':
            body += '<tr><td></td><td colspan="2"><span class="tag warn">여기서 걸음 한도에 닿아 멈춤</span></td></tr>'
    return f'<div class="grid"><table class="steps"><thead><tr><th></th><th>도구</th><th>넣은 값</th></tr></thead><tbody>{body}</tbody></table></div>'


def chat_facts(traces):
    """맨 위 띠의 둘째 줄: 연결한 서버에서 몇 번 읽고 몇 번 썼는지. 실제 계정에서 일을 맡긴 뒤 가장 먼저 볼 것이다."""
    reads = server_tools()
    done = [reads[r['tool']] for t in traces for s in t['steps'] for r in s.get('tool_runs', []) if r['status'] == 'ok' and reads.get(r['tool']) is not None
            and not (isinstance(r['result'], dict) and r['result'].get('error'))]      # 오류를 돌려받은 부름은 읽은 것도 쓴 것도 아니다
    if not done:
        return ''
    read, wrote = done.count(True), done.count(False)
    new = [x for t in traces for got in _agent.ext_call('made', t) for x in got]
    cut = lambda name: name if len(name) <= 40 else name[:39].rstrip() + '…'      # 오답 카드의 이름은 문제 글 전체라 길다
    links = ''.join(f'<p>{e(where)}에 새로 생긴 것 — ' + ' · '.join(f'<a href="{e(url)}" target="_blank" rel="noopener">{e(cut(name))}</a>' if MINE.fullmatch(url) else e(cut(name)) for w, name, url in new if w == where) + '</p>'
                    for where in dict.fromkeys(w for w, _, _ in new))
    return (f'<p>연결한 서버에서 {f"{read}번 읽고 " if read else ""}{wrote}번 썼어요. 무엇을 썼는지는 아래 걸음 줄에서 「쓰기」가 붙은 줄을 보세요.</p>{links}' if wrote
            else f'<p>연결한 서버에서 {read}번 읽기만 했어요. 새로 쓰거나 바꾼 것은 없어요.</p>')


REPLAYED = '<span class="tag info">영상 속 도구 결과</span>'      # 키 없이 다시 보일 때 돌리지 않고 기록에서 꺼낸 결과(lab_agent 「키가 없을 때」)


def call_line(record):
    """걸음 상자의 도구 호출 한 줄: 도구 이름, 그 아래 넣은 값. 넣은 값은 자르지 않는다 — 경보마다 보낸 쿼리를 나란히 견주는 자리라 잘린 꼬리에서 길이 갈릴 수 있다.
    식별자 · 시각처럼 띄어 쓰지 않은 짧은 값은 줄 끝에서 하이픈마다 쪼개지지 않게 통째로 다음 줄로 넘기고, 쿼리처럼 긴 값만 상자 안에서 줄을 바꾼다."""
    args = record['arguments']
    values = [v if isinstance(v, str) else json.dumps(v, ensure_ascii=False) for v in args.values()] if isinstance(args, dict) else [str(args)]
    shown = ' · '.join(f'<span class="v{" long" if " " in v or len(v) > 48 else ""}">{e(v)}</span>' for v in values if v != '')
    tag = STATUS_TAG.get(record['status'])
    origin = f'<span class="tag info">{e(record["origin"])}</span>' if record.get('origin') else ''    # 확장이 더한 도구 — 어디서 온 도구인지
    return (f'<span class="call"><b>{e(record["tool"])}</b>{origin}' + (REPLAYED if record.get('replayed') else '')
            + (f'<span class="tag bad">{e(tag)}</span>' if tag else '') + (f'<code>{shown}</code>' if shown else '') + '</span>')


def steps_grid(traces):
    head = '<tr><th></th>' + ''.join(f'<th>{e(run_title(t))}</th>' for t in traces) + '</tr>'
    body = ''
    for i in range(max(len(t['steps']) for t in traces)):
        cells = ''
        for t in traces:
            s = t['steps'][i] if i < len(t['steps']) else None
            last = s is not None and i == len(t['steps']) - 1
            if s is None:
                cells += '<td></td>'
            elif 'tool_runs' in s:
                stop = '<span class="tag warn">여기서 걸음 한도에 닿아 멈춤</span>' if last and t['stopped']['reason'] == 'max_turns' else ''
                cells += '<td>' + ''.join(call_line(r) for r in s['tool_runs']) + stop + '</td>'
            elif 'received' in s:
                cells += '<td class="end">도구 요청 없이 답함 — 끝</td>'
            else:
                cells += '<td class="note">보냈지만 답을 받지 못해 멈춤</td>'
        body += f'<tr><td class="n">걸음 {i + 1}</td>{cells}</tr>'
    return f'<div class="grid"><table><thead>{head}</thead><tbody>{body}</tbody></table></div>'


def as_value(text):
    """JSON 글이면 푼 값, 아니면 글 그대로 — 화면에서 글 안의 글(\\"…\\")로 겹쳐 보이지 않게."""
    try:
        return json.loads(text) if isinstance(text, str) else text
    except ValueError:
        return text


def calls_text(calls):
    return pretty([{'tool': c['tool'], 'arguments': as_value(c['arguments'])} for c in calls])


ROLE_LABEL = {'system': '지시(system)', 'user': '경보를 맡기는 글(user)', 'assistant': 'LLM의 답(assistant)', 'tool': '도구 결과(tool)'}


def message_text(m):
    if m['role'] == 'tool':
        return pretty(m['content'])
    text = m.get('content') or ''
    if m.get('tool_calls'):
        text += ('\n' if text else '') + calls_text([{'tool': c['function']['name'], 'arguments': c['function']['arguments']} for c in m['tool_calls']])
    return text


def number(n):
    return '?' if n is None else f'{n:,}'


def sent_block(s, before, job=False, chat=False):
    """걸음마다 보낸 것. 첫 걸음은 지시와 경보 글(경보가 아닌 일이면 맡긴 일의 글)을 그대로 보이고, 둘째 걸음부터 새로 더한 메시지는 바로 위 걸음에서
    받은 도구 요청과 그 실행 결과라 다시 늘어놓지 않고 그렇다고만 적는다(앞 걸음과 다른 것이 섞였으면 그것만 보인다 — 대화에서는 앞 답과 사람의 다음 말)."""
    sent = s['sent']
    labels = ROLE_LABEL | ({'user': '사람의 말(user)'} if chat else {'user': '맡긴 일(user)'} if job else {})
    if s['step'] == 1:
        return (f'<div class="label">보낸 것 — 대화 메시지 {sent["message_count"]}개와 도구 목록({e(", ".join(sent["tools"]) or "없음")})</div>'
                + ''.join(f'<div class="meta">{e(labels.get(m["role"], m["role"]))}</div><pre>{e(message_text(m))}</pre>' for m in sent['new_messages']))
    runs = before.get('tool_runs', [])
    if [m['role'] for m in sent['new_messages']] == ['assistant'] + ['tool'] * len(runs):
        return (f'<div class="label">보낸 것 — 대화 메시지 {sent["message_count"]}개: 앞 걸음까지의 대화에, 걸음 {before["step"]}에서 받은 도구 요청과 '
                f'그 실행 결과 {len(runs)}개(바로 위)를 더해 다시 보냈습니다.</div>')
    return (f'<div class="label">보낸 것 — 대화 메시지 {sent["message_count"]}개(앞 걸음 뒤에 새로 더한 {len(sent["new_messages"])}개만 아래에)</div>'
            + ''.join(f'<div class="meta">{e((labels if chat else ROLE_LABEL).get(m["role"], m["role"]))}</div><pre>{e(message_text(m))}</pre>' for m in sent['new_messages']))


def trace_block(trace):
    t = trace['totals']
    inner, before = '', {}
    for s in trace['steps']:
        inner += f'<div class="step"><h4>걸음 {s["step"]}</h4>' + sent_block(s, before, bool(trace['alarm'].get('title')), trace['alarm'].get('kind') == 'chat')
        if 'received' in s:
            r = s['received']
            got = (r['text'] or '') + ('\n' if r['text'] and r['tool_calls'] else '') + (calls_text(r['tool_calls']) if r['tool_calls'] else '')
            thought = s['tokens'].get('reasoning')
            kind = ('길이 한도에서 잘린 답 — 쓰지 않고 멈춤' if r.get('finish_reason') == 'length'
                    else 'LLM이 요청한 도구 호출과 넣은 값' if r['tool_calls'] else '도구 요청 없는 답')
            inner += (f'<div class="label">받은 것 — {kind}</div><div class="meta">{s["model_seconds"]}초 걸림 · 토큰 입력 {number(s["tokens"]["input"])} · '
                      f'출력 {number(s["tokens"]["output"])}' + (f'(그 가운데 생각 {number(thought)})' if thought is not None else '')
                      + f'</div><pre>{e(got or "(빈 답)")}</pre>')
        for r in s.get('tool_runs', []):
            tag = STATUS_TAG.get(r['status'])
            inner += (f'<div class="label">{e(r["tool"])}{josa(r["tool"], "이가")} 돌려준 결과' + (f' <span class="tag info">{e(r["origin"])}</span>' if r.get('origin') else '')
                      + (' ' + REPLAYED if r.get('replayed') else '') + (f' <span class="tag bad">{e(tag)}</span>' if tag else '')
                      + f'</div><pre>{e(pretty(r["result"]))}</pre>')
        inner += '</div>'
        before = s
    return (f'<details class="trace"><summary>{e(run_title(trace))} — LLM {t["model_calls"]}번 · 도구 {t["tool_runs"]}번</summary>'
            f'<p class="note">{e(trace["stopped"]["text"])}</p>'
            f'<p class="meta">걸린 시간 {t["seconds"]}초 · {e(tokens_text(t))}<br>기록 파일 output/trace/{e(trace["run"])}.json</p>{inner}</details>')


def page(traces, setup, conf, expected, notes):
    removed = sorted({x for t in traces for x in t['request']['tools_removed']})
    who = '키 없이 다시 보인 실행 — LLM의 답 기록' if conf['answers'] == 'kept' else 'LLM'
    sub = (f'{who} · 도구 {len(setup["all_specs"])}개' + (f'(이번에 뺀 도구 {e(", ".join(removed))})' if removed else '')
           + f' · 걸음 한도 {setup["max_turns"]} · {e(datetime.now().astimezone().strftime("%Y-%m-%d %H:%M"))}')
    chat = traces[0]['alarm'].get('kind') == 'chat'       # 대화는 한 번에 하나다(lab_agent.command_chat)
    finals = ''.join(chat_block(t) if chat else job_block(t) if t['alarm'].get('title')
                     else conclusion_block(t, expected.get(t['alarm']['id']) if from_file(t) else None) for t in traces)
    origins = setup.get('origins') or {}
    tools = ''.join((f'<div class="meta">{e(s["function"]["name"])} — {e(origins.get(s["function"]["name"]) or "에이전트 안 도구(" + FILES["tools"] + ")")}</div>' if origins else '')
                    + f'<pre>{e(compact(s))}</pre>' for s in setup['all_specs'])
    stops = ''.join(f'<div class="card stop"><p class="text">{e(n)}</p></div>' for n in notes)
    return ('<!doctype html><html lang="ko"><head><meta charset="utf-8">' + HEAD
            + f'<title>에이전트 실행 결과</title><style>{CSS}</style></head><body><main><h1>에이전트 실행 결과</h1><p class="sub">{sub}</p>'
            + stops + lead(traces, notes)
            + f'<h2>{"주고받은 말" if chat else "결론과 답안지" if any(has_sheet(t) for t in traces) else "결론"}</h2>{finals}'
            + '<h2>걸음 줄 — 걸음마다 요청한 도구 호출</h2><p class="note">에이전트 루프의 한 걸음은 LLM을 한 번 부르고, LLM이 요청한 도구를 실행한 것입니다. '
              '걸음마다 부른 도구와 그 도구에 넣은 값이 보입니다.'
            + (' 메일 · 페이지 · 파일을 가리키는 번호는 「이름」으로 바꿔 보였고, 넣은 값 그대로는 아래 실행 기록에 있습니다.</p>' + chat_steps(traces[0]) if chat else '</p>' + steps_grid(traces))
            + '<h2>실행 기록<button class="all" type="button">모두 펼치기</button></h2><p class="note">걸음마다 LLM에게 보낸 것과 받은 것, 도구가 돌려준 결과입니다.</p>'
            + ''.join(trace_block(t) for t in traces)
            + f'<details><summary>지시 — 걸음마다 LLM이 함께 받은 글 <span class="note">{e(FILES["instructions"])}'
              + (f' + 결과의 형식({e(FILES["result_fields"])})' if '\n## 결과의 형식 (' in setup['instructions'] else '') + '</span></summary>'
              f'<pre>{e(setup["instructions"])}</pre></details>'
              f'<details><summary>도구 목록 — LLM이 받은 도구 설명 그대로 <span class="note">{e(tools_source(origins))}</span></summary>{tools}</details>'
              '</main>' + JS + '</body></html>')
