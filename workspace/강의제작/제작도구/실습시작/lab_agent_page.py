"""에이전트 실행 결과 화면(output/result.html) — 미리 만들어 둔 코드, 고치지 않는다. app/utils/lab_agent.py가 경보를 다 돌린 뒤 page()를 부른다.

순수 HTML · CSS · 작은 바닐라 JS만 쓴다(서버 · 설치 · 인터넷 없음). 경보마다 결론과 기대 답을 나란히, 경보마다 걸음 줄을 나란히,
실행 기록 · 지시 · 도구 목록은 접어서 보인다. 화면으로 나가는 글은 모두 lab_agent.hide를 지나 키와 절대 경로가 가려진다.
"""
from datetime import datetime
import html
import json

from app.utils.lab_agent import FILES, STATUS_TAG, from_file, hide, short, tokens_text

CSS = ('*{box-sizing:border-box}body{margin:0;background:#181b20;color:#e6eaf0;font:17px/1.65 "Malgun Gothic","Apple SD Gothic Neo",sans-serif}'
       'main{max-width:1280px;margin:auto;padding:30px 24px 60px}h1{font-size:28px;margin:4px 0 6px}h2{font-size:22px;margin:0 0 6px}'
       'h3{font-size:18px;margin:0 0 10px}small,.dim{color:#aeb9c8}section{margin:20px 0;padding:22px;background:#232830;border:1px solid #3b424e;border-radius:10px}'
       '.lead{color:#c8d1dd;margin:0 0 16px}.pair{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin:12px 0}'
       '.box{background:#1d2128;border:1px solid #3b424e;border-radius:8px;padding:14px 16px}.box>h3{font-size:15px;color:#aeb9c8;font-weight:600}'
       '.text{white-space:pre-wrap;overflow-wrap:anywhere}dl{margin:0}dt{color:#aeb9c8;font-size:14px}dd{margin:0 0 10px}'
       '.stop{display:inline-block;padding:2px 10px;border-radius:999px;font-size:14px;font-weight:400;background:#2d4a3e;color:#a8ecc9;margin-left:8px}'
       '.stop.max_turns,.stop.relay_error{background:#4a3d22;color:#f3d38a}.alarm+.alarm{border-top:1px solid #3b424e;padding-top:18px;margin-top:18px}'
       '.grid{overflow:auto}table{border-collapse:collapse;width:100%;font-size:15px}'
       'th,td{padding:10px 12px;border:1px solid #3b424e;text-align:left;vertical-align:top}th{background:#303743}'
       'td.n{color:#aeb9c8;white-space:nowrap;width:1%}.call{display:block;margin:0 0 8px}.call b{color:#9fd0ff;font-weight:600}'
       '.call code{color:#d7dde6;font-size:13px;overflow-wrap:anywhere}.call.blocked b,.call.error b,.call.bad_arguments b{color:#ffaaa4}'
       '.tag{font-size:12px;padding:1px 7px;border-radius:5px;background:#5a2f30;color:#ffc9c4;margin-left:6px}.end{color:#a8ecc9}'
       'details{margin:10px 0;background:#1d2128;border:1px solid #3b424e;border-radius:8px}summary{cursor:pointer;padding:12px 16px;font-weight:600}'
       'details .in{padding:0 16px 14px}pre{margin:4px 0 12px;padding:12px;background:#14171b;border-radius:6px;white-space:pre-wrap;overflow-wrap:anywhere;'
       'font:13px/1.55 Consolas,"D2Coding",monospace;color:#d7dde6;max-height:420px;overflow:auto}.step{border-left:3px solid #3f6f9a;padding-left:14px;margin:16px 0}'
       '.label{font-size:14px;color:#aeb9c8;margin:8px 0 0}.err{border-left:4px solid #ff8e88;padding:12px 14px;background:#422b2d;white-space:pre-wrap;margin:10px 0}'
       'button{font:inherit;font-size:14px;color:#e6eaf0;background:#303743;border:1px solid #687589;border-radius:6px;padding:4px 12px;cursor:pointer;margin-left:8px}'
       '@media(max-width:760px){.pair{grid-template-columns:1fr}main{padding:18px 12px}}')
JS = ('<script>document.querySelectorAll("button.all").forEach(function(b){b.addEventListener("click",function(){'
      'var open=b.dataset.open!=="1";b.closest("section").querySelectorAll("details").forEach(function(d){d.open=open});'
      'b.dataset.open=open?"1":"0";b.textContent=open?"모두 접기":"모두 펼치기"})})</script>')
STOP_LABEL = {'answered': '종료 조건 — 도구 요청 없이 답함', 'max_turns': '종료 조건 — 최대 반복에 닿음', 'relay_error': '중계 오류로 멈춤'}


def e(x):
    return html.escape(hide(x))


def pretty(value):
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return value
    return json.dumps(value, ensure_ascii=False, indent=2)


def run_title(trace):
    title = f'경보 {trace["alarm"]["id"]}' if from_file(trace) else f'직접 고른 때 {trace["alarm"]["id"]}'
    removed = trace['request']['tools_removed']
    return title + (f' — {", ".join(removed)} 뺌' if removed else (' — 도구 다 붙임' if trace.get('_compare') else ''))


def stop_badge(trace):
    return f'<span class="stop {e(trace["stopped"]["reason"])}">{e(STOP_LABEL[trace["stopped"]["reason"]])} · 걸음 {len(trace["steps"])}</span>'


def conclusion_block(trace, expected):
    left = (f'<div class="text">{e(trace["final_answer"])}</div>' if trace['final_answer']
            else f'<p class="dim">마지막 답 없음 — {e(trace["stopped"]["text"])}</p>')
    result, cells = trace.get('result'), (expected or ({}, ''))[0]
    if result:
        rows = ''.join(f'<tr><th>{e(f)}</th><td class="text">{e(v if isinstance(v, str) else pretty(v))}</td><td class="text">{e(cells.get(f, ""))}</td></tr>'
                       for f in (result['fields'] or list(result['values'] or {})) for v in [(result['values'] or {}).get(f, '')])
        problems = ''.join(f'<div class="err">{e(p)}</div>' for p in result['problems'])
        left += f'<h3 style="margin-top:16px">결과 칸</h3>{problems}<div class="grid"><table><tr><th>칸</th><th>에이전트 결과</th><th>기대 답</th></tr>{rows}</table></div>'
    if expected:
        right = '<dl>' + ''.join(f'<dt>{e(k)}</dt><dd class="text">{e(v)}</dd>' for k, v in cells.items()) + f'</dl><small>{e(expected[1])}</small>'
    elif from_file(trace):
        right = f'<p class="dim">{e(FILES["expected"])}에 이 경보의 기대 답이 아직 없습니다.</p>'
    else:
        right = '<p class="dim">기록에 없는 때라 미리 정해 둔 기대 답이 없습니다.</p>'
    return (f'<div class="alarm"><h3>{e(run_title(trace))}{stop_badge(trace)}</h3>'
            f'<div class="pair"><div class="box"><h3>에이전트의 결론</h3>{left}</div><div class="box"><h3>기대 답</h3>{right}</div></div></div>')


def call_line(record):
    args = record['arguments']
    shown = ' · '.join(short(v, 80) for v in args.values()) if isinstance(args, dict) else short(args, 80)
    full = args if isinstance(args, str) else json.dumps(args, ensure_ascii=False)
    tag = STATUS_TAG.get(record['status'])
    return (f'<span class="call {e(record["status"])}" title="{e(full)}"><b>{e(record["tool"])}</b>'
            + (f'<span class="tag">{e(tag)}</span>' if tag else '') + (f'<br><code>{e(shown)}</code>' if shown else '') + '</span>')


def steps_grid(traces):
    head = '<tr><th></th>' + ''.join(f'<th>{e(run_title(t))}<br><small>{e(t["started_at"][11:19])}에 돌림</small></th>' for t in traces) + '</tr>'
    body = ''
    for i in range(max(len(t['steps']) for t in traces)):
        cells = ''
        for t in traces:
            s = t['steps'][i] if i < len(t['steps']) else None
            last = s is not None and i == len(t['steps']) - 1
            if s is None:
                cells += '<td></td>'
            elif 'tool_runs' in s:
                stop = '<span class="tag">여기서 최대 반복에 닿아 멈춤</span>' if last and t['stopped']['reason'] == 'max_turns' else ''
                cells += '<td>' + ''.join(call_line(r) for r in s['tool_runs']) + stop + '</td>'
            elif 'received' in s:
                cells += '<td class="end">도구 요청 없이 답함 — 끝</td>'
            else:
                cells += '<td class="dim">보냈지만 답을 받지 못함 — 중계 오류로 멈춤</td>'
        body += f'<tr><td class="n">걸음 {i + 1}</td>{cells}</tr>'
    return f'<div class="grid"><table>{head}{body}</table></div>'


def as_value(text):
    """JSON 글이면 푼 값, 아니면 글 그대로 — 화면에서 글 안의 글(\\"…\\")로 겹쳐 보이지 않게."""
    try:
        return json.loads(text) if isinstance(text, str) else text
    except ValueError:
        return text


def calls_text(calls):
    return pretty([{'tool': c['tool'], 'arguments': as_value(c['arguments'])} for c in calls])


def message_text(m):
    if m['role'] == 'tool':
        return f'tool_call_id {m["tool_call_id"]}\n{pretty(m["content"])}'
    text = m.get('content') or ''
    if m.get('tool_calls'):
        text += ('\n' if text else '') + calls_text([{'tool': c['function']['name'], 'arguments': c['function']['arguments']} for c in m['tool_calls']])
    return text


def trace_block(trace):
    t = trace['totals']
    inner = ''
    for s in trace['steps']:
        sent = s['sent']
        inner += (f'<div class="step"><h3>걸음 {s["step"]}</h3><div class="label">보낸 것 — 대화 메시지 {sent["message_count"]}개'
                  + (f'(앞 걸음 뒤에 새로 더한 {len(sent["new_messages"])}개만 아래에)' if s['step'] > 1 else '')
                  + f' · 도구 목록 {e(", ".join(sent["tools"]) or "없음")}</div>'
                  + ''.join(f'<pre>{e(m["role"])}\n{e(message_text(m))}</pre>' for m in sent['new_messages']))
        if 'received' in s:
            r = s['received']
            got = (r['text'] or '') + ('\n' if r['text'] and r['tool_calls'] else '') + (calls_text(r['tool_calls']) if r['tool_calls'] else '')
            inner += (f'<div class="label">받은 것 — {s["model_seconds"]}초 · 토큰 입력 {s["tokens"]["input"]} · 출력 {s["tokens"]["output"]}'
                      + (' · 모델이 요청한 도구 호출과 넣은 값' if r['tool_calls'] else ' · 도구 요청 없는 답') + f'</div><pre>{e(got or "(빈 답)")}</pre>')
        for r in s.get('tool_runs', []):
            inner += (f'<div class="label">실행한 결과 — {e(r["tool"])} · {e(STATUS_TAG.get(r["status"], "실행함"))} · {r["seconds"]}초</div>'
                      f'<pre>{e(pretty(r["result"]))}</pre>')
        inner += '</div>'
    return (f'<details><summary>{e(run_title(trace))} — 모델 {t["model_calls"]}번 · 도구 {t["tool_runs"]}번 · {e(tokens_text(t))} · {t["seconds"]}초 '
            f'<small>output/trace/{e(trace["run"])}.json</small></summary><div class="in"><p class="dim">{e(trace["stopped"]["text"])}</p>{inner}</div></details>')


def page(traces, setup, conf, expected, notes):
    removed = sorted({x for t in traces for x in t['request']['tools_removed']})
    head = (f'수업 모델 {e(conf["LLM_MODEL"])} · 도구 {len(setup["all_specs"])}개' + (f'(이번에 뺀 도구 {e(", ".join(removed))})' if removed else '')
            + f' · 최대 반복 {setup["max_turns"]} · {e(datetime.now().astimezone().strftime("%Y-%m-%d %H:%M"))}')
    finals = ''.join(conclusion_block(t, expected.get(t['alarm']['id']) if from_file(t) else None) for t in traces)
    tools = ''.join(f'<pre>{e(json.dumps(s, ensure_ascii=False, indent=2))}</pre>' for s in setup['all_specs'])
    return ('<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>에이전트 실행 결과</title><style>{CSS}</style><main><small>{head}</small><h1>에이전트 실행 결과</h1>'
            + ''.join(f'<div class="err">{e(n)}</div>' for n in notes)
            + f'<section><h2>결론과 기대 답</h2><p class="lead">에이전트가 마지막에 낸 답을 미리 정해 둔 기대 답 옆에 둡니다. '
              f'글자가 달라도 가리키는 것이 같으면 같은 답입니다.</p>{finals}</section>'
            + f'<section><h2>걸음 줄 — 걸음마다 요청한 도구 호출</h2><p class="lead">에이전트 루프의 한 걸음은 모델을 한 번 부르고, '
              f'모델이 요청한 도구를 실행한 것입니다. 칸에 마우스를 올리면 넣은 값 전체가 보입니다.</p>{steps_grid(traces)}</section>'
            + f'<section><h2>실행 기록<button class="all">모두 펼치기</button></h2><p class="lead">걸음마다 모델에게 보낸 것과 받은 것, '
              f'도구가 돌려준 결과입니다.</p>{"".join(trace_block(t) for t in traces)}'
              f'<details><summary>지시 — 걸음마다 모델이 받은 시스템 메시지 <small>{e(FILES["instructions"])}</small></summary>'
              f'<div class="in"><pre>{e(setup["instructions"])}</pre></div></details>'
              f'<details><summary>도구 목록 — 모델이 받은 도구 설명 그대로 <small>{e(FILES["tools"])}</small></summary><div class="in">{tools}</div></details>'
              '</section></main>' + JS + '</html>')
