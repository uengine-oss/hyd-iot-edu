"""나온 답을 회의에 낼 보고서 한 장으로 모으는 코드 — 제공 파일, 고치지 않는다.

    python run.py order       정비마다 순서를 계산해 오늘 할 것과 미룰 것으로 나눈다(LLM은 부르지 않는다) → output/nights/<밤>/order.json
    python run.py report      종합 에이전트에게 답과 순서를 주고 보고서를 쓰게 한다 → output/nights/<밤>/report.json · report.html

순서 — app/features/order.py의 plan(works, hours, rules)가 정한다. rules는 기준 표 app/features/order_rules.csv의 줄 그대로다.
    works  [{"key": "3-1", "사건": 3, "설비": "HYD-16", "정비": "쿨러 팬 벨트 교체", "정비 시간": 1.0, "설비 정지 시간": 1.0, "부품": "P-FAN-BELT",
             "멈춰 있나": True, "납기까지 시간": 9.7, "울린 경보 수": 3, "경보가 남아 있나": True}, …]
    hours  오늘 정비팀이 새로 쓸 수 있는 시간(하루 시간에서 이미 잡힌 정비를 뺀 것 — data/business/crew.csv)
    돌려주는 값 {"today": [{"key": "3-1", "why": "…"}, …], "later": [{"key": …, "why": …}, …]} — 정비마다 꼭 한 번, today의 시간 합은 hours를 넘지 않는다
종합 에이전트(app/features/lead/)는 자료를 직접 뒤지지 않는다. 도구는 이 파일이 주는 ask_investigator 하나다 — 그 사건을 조사한 에이전트를 그때의 기록과 함께 다시 켜서 묻는다.
한 사건에 몇 번까지 묻는지는 app/features/lead/agent.json의 asks_per_incident가 정한다.
"""
import importlib.util
import json
import os
import subprocess
import sys
import time
from datetime import datetime

from app.utils import lab_agent as A
from app.utils import detect, nights, team

AGENT, CODE, RULES, CREW = 'lead', 'app/features/order.py', 'app/features/order_rules.csv', 'data/business/crew.csv'
SETTINGS_KEYS = ('asks_per_incident',)             # lab_agent 확장 — agent.json에서 더 읽을 이름
DECIDE, LINKED, LATER, UNSEEN = '정할 것', '이어지는 것', '미룬 정비', '확인하지 못한 것'
VERDICTS = ('미뤄도 된다', '미루면 안 된다', '알 수 없다')      # 미룬 정비마다 종합 에이전트가 고르는 말 — 글로만 받으면 맞았는지 셀 수 없다


def read_json(name, first):
    p = nights.out(name)
    if not p.is_file():
        raise nights.NightError(f'{p.relative_to(A.ROOT).as_posix()}이 아직 없습니다 — 먼저 python run.py {first} 를 실행합니다.')
    return json.loads(p.read_text(encoding='utf-8'))


def crew_hours():
    """그 밤 다음 날 정비팀이 새로 쓸 수 있는 시간 → (시간, [이미 잡힌 정비])."""
    rows = [r for r in nights.rows(A.ROOT / CREW) if r['밤'] == nights.name()]
    if not rows:
        raise nights.NightError(f'{CREW}에 {nights.name()} 밤의 줄이 없습니다.')
    total, taken = sum(float(r['시간']) for r in rows if r['구분'] == '하루 시간'), [r for r in rows if r['구분'] == '이미 잡힌 정비']
    return total - sum(float(r['시간']) for r in taken), taken


def works():
    """답에 적힌 정비를 순서를 정할 줄로 — 표준 작업 표에 없는 이름은 순서를 정할 수 없어 멈춘다."""
    answers, incidents = read_json('answers.json', 'investigate')['answers'], {i['incident']: i for i in team.load_incidents()}
    state = nights.rows(nights.folder() / 'state.csv')
    _, taken = crew_hours()
    out, skipped = [], []
    for a in answers:
        rows = incidents[a['incident']]['rows']
        assets = list(dict.fromkeys(r['asset'] for r in rows))
        for k, w in enumerate(a['work'], 1):
            if '정비 시간' not in w:
                raise A.Stop(f'사건 {a["incident"]}의 정비 「{w["정비"]}」는 정비 표준 작업 표에 없는 이름이라 순서를 정할 수 없습니다 — 그 사건을 다시 맡기거나 이름을 맞춥니다.')
            if any(t['설비'] in assets and t['정비'] == w['정비'] for t in taken):
                skipped.append({'사건': a['incident'], '설비': ' · '.join(assets), '정비': w['정비'], '까닭': '이미 오늘 잡혀 있는 정비'})
                continue
            last = {u: [s for s in state if s['asset'] == u][-1]['run_state'] for u in assets}
            due = [o['hours_to_due'] for u in assets for o in deadlines(u, rows[-1]['time'])]
            out.append({'key': f'{a["incident"]}-{k}', '사건': a['incident'], '설비': ' · '.join(assets), '정비': w['정비'], '정비 시간': float(w['정비 시간']), '설비 정지 시간': float(w['설비 정지 시간']),
                        '부품': w['부품'], '멈춰 있나': any(v != 'RUN' for v in last.values()), '납기까지 시간': min(due) if due else None, '울린 경보 수': len(rows), '경보가 남아 있나': any(not r['cleared_at'] for r in rows)})
    return out, skipped


def deadlines(asset, at):
    now = datetime.fromisoformat(at)
    return [{'hours_to_due': round((datetime.fromisoformat(r['due_at']) - now).total_seconds() / 3600, 1)} for r in nights.rows(A.ROOT / 'data/business/orders.csv')
            if r['asset'] == asset and datetime.fromisoformat(r['planned_start']) <= now < datetime.fromisoformat(r['due_at'])]


def order(args=None):
    todo, skipped = works()
    hours, _ = crew_hours()
    p = A.ROOT / CODE
    if not p.is_file():
        raise A.Stop(f'{CODE}가 아직 없습니다.')
    spec = importlib.util.spec_from_file_location('student_order', p)
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
        if not callable(getattr(module, 'plan', None)):
            raise A.Stop(f'{CODE}에 plan(works, hours, rules)이 아직 없습니다 — 꼴은 app/utils/meeting.py 맨 위 설명에 있습니다.')
        got = module.plan([dict(w) for w in todo], hours, [r for _, r in A.rows_of(RULES)[1]])
    except A.Stop:
        raise
    except Exception as e:
        raise A.Stop(f'{CODE}가 멈췄습니다 — {type(e).__name__}: {e} ({A.where(e)})') from None
    by = {w['key']: w for w in todo}
    try:
        today, later = ([by[x['key']] | {'까닭': x.get('why', '')} for x in got[name]] for name in ('today', 'later'))
        today, later = list(today), list(later)
    except (KeyError, TypeError):
        raise A.Stop(f'{CODE}의 plan이 돌려준 것이 {{"today": [{{"key", "why"}}], "later": […]}} 꼴이 아니거나, 없는 key가 있습니다.') from None
    keys = sorted(w['key'] for w in today + later)
    if keys != sorted(by):
        raise A.Stop(f'{CODE}: 정비마다 꼭 한 번씩 들어가야 합니다 — 빠진 것 {sorted(set(by) - set(keys))}, 두 번 든 것 {sorted({k for k in keys if keys.count(k) > 1})}')
    used = sum(w['정비 시간'] for w in today)
    if used > hours + 1e-9:
        raise A.Stop(f'{CODE}: 오늘 할 정비가 {used:g}시간이라 쓸 수 있는 {hours:g}시간을 넘습니다.')
    out = {'오늘 쓸 수 있는 시간': hours, '오늘 쓴 시간': used, '할 일을 모두 더하면': sum(w['정비 시간'] for w in todo), '오늘': today, '미룸': later, '이미 잡힘': skipped}
    nights.out('order.json').write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    A.say(f'새로 할 정비 {len(todo)}가지, 모두 더하면 {out["할 일을 모두 더하면"]:g}시간입니다. 오늘 쓸 수 있는 시간은 {hours:g}시간입니다.')
    for name, rows in (('오늘', today), ('미룸', later)):
        for k, w in enumerate(rows, 1):
            A.say(f'  {name} {k}. {w["설비"]} {w["정비"]} {w["정비 시간"]:g}시간 — {w["까닭"]}')
    for w in skipped:
        A.say(f'  이미 잡힘 — {w["설비"]} {w["정비"]}')
    return 0


# ───────────── 되묻기 — 종합 에이전트의 도구 하나 ─────────────
ASKED, LIMIT, ASKING = [], 1, True                  # ASKING — 정비 요청을 올리는 동안(registering.py)에는 되묻는 도구를 주지 않는다


def ask_investigator(incident: int, question: str) -> dict:
    """사건 하나를 조사한 에이전트에게 다시 묻는다. 그 에이전트는 처음에 조사한 기록을 함께 받아, 모자란 것만 더 찾아보고 답한다.
    답에 적혀 있지 않아 판단할 수 없는 것이 있을 때만 쓴다. 무엇을 알고 싶은지 콕 집어 묻는다.

    Args:
        incident: 물어볼 사건의 번호.
        question: 물어볼 것 한 가지.
    """
    before = sum(a['incident'] == incident for a in ASKED)
    if before >= LIMIT:
        return {'error': f'사건 {incident}에는 이미 {before}번 물었습니다. 한 사건에 {LIMIT}번까지만 묻습니다. 모르는 채로 남은 것은 「{UNSEEN}」에 적으세요.'}
    trace = A.ROOT / 'output/trace' / f'{nights.name()}--incident-{incident}.json'
    if not trace.is_file():
        return {'error': f'사건 {incident}을 조사한 기록이 없습니다.'}
    k = len(ASKED) + 1
    nights.out(f'ask-{k}.json').write_text(json.dumps({'incident': incident, 'question': question}, ensure_ascii=False), encoding='utf-8')
    begin = time.perf_counter()
    with open(nights.out(f'log-ask-{k}.txt'), 'w', encoding='utf-8', newline='\n') as f:
        subprocess.run([sys.executable, '-X', 'utf8', 'run.py', 'again', str(k), '--agent', team.AGENT, '--no-open'], cwd=A.ROOT, stdout=f, stderr=subprocess.STDOUT, timeout=team.TIMEOUT_S,
                       env=os.environ | {'LAB_NIGHT': nights.name()})
    got = json.loads(nights.out(f'ask-{k}.json').read_text(encoding='utf-8'))
    got['seconds'] = round(time.perf_counter() - begin, 1)
    ASKED.append(got | {'answer': got.get('answer') or '답을 받지 못함'})
    return {'incident': incident, 'answer': got['answer']} if got.get('answer') else {'error': '그 에이전트가 답을 끝내지 못했습니다.'}


def tools():
    """lab_agent 확장 — 종합 에이전트에게만 되묻는 도구를 준다."""
    return [(ask_investigator, A.describe(ask_investigator), '되묻기')] if A.AGENT == AGENT and ASKING else []


def again(args):
    """run.py가 켜는 프로세스 — 처음 조사한 대화를 그대로 이어, 질문 하나에 더 답하게 한다(ask_investigator가 부른다)."""
    p = nights.out(f'ask-{int(args.targets[0])}.json')
    asked = json.loads(p.read_text(encoding='utf-8'))
    first = json.loads((A.ROOT / 'output/trace' / f'{nights.name()}--incident-{asked["incident"]}.json').read_text(encoding='utf-8'))
    span = detect.night_span(nights.folder())
    messages = [m for s in first['steps'] for m in s['sent']['new_messages']] + [{'role': 'assistant', 'content': first['final_answer']}]
    message = (f'회의에 낼 보고서를 쓰던 종합 에이전트가 물었습니다. 앞에서 조사한 기록은 위에 그대로 있습니다. 모자란 것만 더 찾아보고, 본 값과 때를 넣어 두세 문장으로 답해 주세요. JSON으로 쓰지 않습니다. '
               f'{nights.workdays()}. 이 밤의 값 기록은 {span[0].isoformat()}부터 {span[1].isoformat()}까지 있습니다.\n\n{asked["question"]}')
    j = team.job(asked['incident'], message, f'사건 {asked["incident"]}에게 다시 물음', 'report')
    j['run_name'] = f'{nights.name()}--ask-{int(args.targets[0])}'
    setup, _, conf, _ = A.begin(args)
    conf['command'] = 'report'
    trace = A.new_trace(j, setup, conf)
    messages.append({'role': 'user', 'content': message})
    if A.run_turn(trace, messages, setup, conf, {'sent': 0}):
        trace['final_answer'] = trace['steps'][-1]['received']['text'] or ''
        A.finish(trace, 'answered', '답함')
    else:
        A.finish(trace, 'max_turns', '걸음 한도에 닿음')
    A.write_json(A.ROOT / 'output/trace' / f'{j["run_name"]}.json', trace)
    p.write_text(A.hide(json.dumps(asked | {'answer': trace['final_answer'], 'trace': f'output/trace/{j["run_name"]}.json'}, ensure_ascii=False)), encoding='utf-8')
    return 0


def lead_message(answers, plan):
    rows = {i['incident']: i['rows'] for i in team.load_incidents()}
    head = lambda n: ' · '.join(dict.fromkeys(f'{r["asset"]}({r["line"]})' for r in rows[n])) + '\n- 울린 경보: ' + ', '.join(f'{r["time"][11:16]} {r["asset"]} {r["message"].split(" — ")[0]}' for r in rows[n])
    cards = [f'사건 {a["incident"]} ({a["status"]}) — {head(a["incident"])}\n' + ('\n'.join(f'- {k}: {json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v}' for k, v in a['answer'].items()) or f'- {a.get("why", "")}') for a in answers]
    line = lambda w: f'- {w["key"]} · 사건 {w["사건"]} · {w["설비"]} · {w["정비"]} · {w["정비 시간"]:g}시간 — {w["까닭"]}'
    return ('밤사이 사건마다 조사한 답과, 정비 순서를 계산한 결과입니다. 다 읽고 회의에 낼 보고서의 글을 써 주세요. 시간과 순서는 코드가 옮기니 다시 계산하거나 바꾸지 않습니다. '
            + f'{nights.workdays()}.\n\n'
            + '\n\n'.join(cards) + f'\n\n오늘 할 정비({plan["오늘 쓴 시간"]:g}시간 / 쓸 수 있는 {plan["오늘 쓸 수 있는 시간"]:g}시간)\n' + '\n'.join(map(line, plan['오늘']))
            + '\n\n다음 근무일로 미룬 정비\n' + ('\n'.join(map(line, plan['미룸'])) or '- 없음')
            + '\n\n이미 오늘 잡혀 있는 정비\n' + ('\n'.join(f'- {w["설비"]} {w["정비"]}' for w in plan['이미 잡힘']) or '- 없음'))


def ask_lead(extra, suffix, title, keep, args):
    """종합 에이전트에게 보고서를 쓸 때의 글에 덧붙여 한 가지를 더 시키고, 답의 JSON 객체를 받는다(짚인 줄을 고칠 때 review.py가 부른다). keep = 앞에서 되물은 것."""
    global LIMIT
    ASKED[:] = keep
    A.choose_agent(AGENT)
    LIMIT = int(A.read_settings().get('asks_per_incident', 1))
    A.FILES['result_fields'] = f'app/features/{AGENT}/고칠-때는-쓰지-않음.json'      # 답의 꼴은 덧붙인 글이 정한다
    j = team.job(0, lead_message(read_json('answers.json', 'investigate')['answers'], read_json('order.json', 'order')) + extra, title, 'review')
    j['run_name'] = f'{nights.name()}--report{suffix}'
    if A.run_jobs([j], args):
        raise A.Stop('종합 에이전트가 끝까지 가지 못해 보고서를 고치지 않았습니다.')
    try:
        got = json.loads(A.unfence(json.loads((A.ROOT / 'output/trace' / f'{j["run_name"]}.json').read_text(encoding='utf-8')).get('final_answer') or ''))
    except json.JSONDecodeError:
        got = None
    if not isinstance(got, dict):
        raise A.Stop('종합 에이전트가 고친 줄을 읽지 못해 보고서를 고치지 않았습니다 — output/result.html에서 답을 봅니다.')
    return got


def write(args):
    """종합 에이전트에게 보고서의 글을 받는다 → report.json의 내용."""
    global LIMIT
    answers, plan = read_json('answers.json', 'investigate')['answers'], read_json('order.json', 'order')
    ASKED.clear()
    A.choose_agent(AGENT)
    LIMIT = int(A.read_settings().get('asks_per_incident', 1))
    j = team.job(0, lead_message(answers, plan), '회의에 낼 보고서', 'report')
    j['run_name'] = f'{nights.name()}--report'
    if A.run_jobs([j], args):
        raise A.Stop('종합 에이전트가 끝까지 가지 못해 보고서를 쓰지 않았습니다.')
    result = (json.loads((A.ROOT / 'output/trace' / f'{j["run_name"]}.json').read_text(encoding='utf-8')).get('result') or {}).get('values')
    if not isinstance(result, dict):
        raise A.Stop('종합 에이전트의 답을 읽지 못해 보고서를 쓰지 않았습니다 — output/result.html에서 답을 봅니다.')
    listed = lambda v: [v] if isinstance(v, str) and v.strip() not in ('', '없음') else [x for x in v or [] if x] if isinstance(v, list) else [f'{k}: {x}' for k, x in v.items()] if isinstance(v, dict) else []
    said = result.get(LATER) if isinstance(result.get(LATER), dict) else {}

    def verdict(w):
        got = said.get(w['key'])
        got = got if isinstance(got, dict) else {}
        word = got.get('판단')
        return w | {'판단': word if word in VERDICTS else '판단이 적혀 있지 않음', '까닭': str(got.get('까닭') or '까닭이 적혀 있지 않음')}
    return {'밤': nights.name(), '경보': len(nights.alarms()), '사건': len(answers), '정할 것': listed(result.get(DECIDE)), '오늘 쓴 시간': plan['오늘 쓴 시간'], '오늘 쓸 수 있는 시간': plan['오늘 쓸 수 있는 시간'],
           '오늘': plan['오늘'], '미룸': [verdict(w) for w in plan['미룸']], '이어지는 것': listed(result.get(LINKED)),
           '확인하지 못한 것': listed(result.get(UNSEEN)), '물은 것': list(ASKED)}


def keep_report(out):
    from app.ui import night_page
    nights.out('report.json').write_text(A.hide(json.dumps(out, ensure_ascii=False, indent=1)) + '\n', encoding='utf-8', newline='\n')
    return night_page.report(out).relative_to(A.ROOT).as_posix()


def report(args):
    out = write(args)
    A.say(f'되물은 것 {len(ASKED)}번 · 보고서: {keep_report(out)}')
    return 0
