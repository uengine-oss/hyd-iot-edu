"""나온 답을 회의에 낼 보고서 한 장으로 모으는 코드 — 제공 파일, 고치지 않는다.

    python run.py order       정비마다 순서를 계산해 오늘 할 것과 미룰 것으로 나눈다(LLM은 부르지 않는다) → output/nights/<밤>/order.json · order.html
    python run.py report      종합 에이전트에게 답과 순서를 주고 보고서를 쓰게 한다 → output/nights/<밤>/report.json · report.html

순서 — app/features/order.py의 plan(works, hours, rules)가 정한다. rules는 기준 표 app/features/order_rules.csv의 줄 그대로다.
    works  [{"key": "2-1", "사건": 2, "설비": "HYD-07", "정비": "리턴 필터 엘리먼트 교체", "정비 시간": 1.5, "설비 정지 시간": 1.0, "부품": "P-RTN-FLT",
             "멈춰 있나": False, "납기까지 시간": 20.5, "울린 경보 수": 2, "경보가 남아 있나": True}, …]
    hours  오늘 정비팀이 새로 쓸 수 있는 시간(하루 시간에서 이미 잡힌 정비를 뺀 것 — data/business/crew.csv)
           처음부터 다시 돌릴 때 회의에서 이미 정한 정비가 있으면, 이 코드가 오늘 하기로 한 것끼리 먼저 차례를 받고 남은 정비와 남은 시간을 넘긴다. 다른 날 하기로 했거나 반려한 것은 넘기지 않는다
    돌려주는 값 {"today": [{"key": "2-1", "why": "납기까지 20.5시간 · 경보 2건"}, …], "later": [{"key": …, "why": "… · 남은 시간이 1시간이라 들어가지 않는다"}, …]} — 정비마다 꼭 한 번, today의 시간 합은 hours를 넘지 않는다
    why는 순서표의 「이 순서인 까닭」 칸에 그대로 보인다 — 그 정비의 값만 「 · 」로 짧게 잇는다. 기준과 먼저 할 것은 순서표 맨 위에 한 번 보이니, 기준 표에 적힌 까닭을 줄마다 옮겨 적지 않는다
종합 에이전트(app/features/lead/)는 자료를 직접 뒤지지 않는다. 도구는 이 파일이 주는 ask_investigator 하나다 — 그 사건을 조사한 에이전트를 그때의 기록과 함께 다시 켜서 묻는다.
한 사건에 몇 번까지 묻는지는 app/features/lead/agent.json의 asks_per_incident가 정한다.
종합 에이전트의 결과 칸(app/features/lead/result_fields.json) — 이 코드가 읽는 칸이라 이름은 그대로 두고, 무엇을 어떻게 적을지는 칸의 설명으로 정한다.
    정할 것           회의에서 사람이 정할 것의 목록 [하나, 하나, …]. 하나를 글로 적으면 화면에도 글 한 덩이로 보인다. 화면에서 칸을 나누려면 하나하나를 {묻는 말, 까닭, 고를 수 있는 것의 목록}처럼 칸을 나눈 묶음(JSON 객체)으로 받는다 — 글 안에서 줄을 바꾸거나 제목을 달아서는 칸이 나뉘지 않는다. 화면은 묶음의 첫 칸을 제목으로, 목록인 칸을 나란히 놓인 고를 수 있는 것으로 보인다(칸 이름은 무엇이든 된다)
    미룬 정비         {"2-1": {"판단": "미뤄도 된다 · 미루면 안 된다 · 알 수 없다 가운데 하나", "까닭": "…"}, …} — 이름은 미룬 정비마다 적어 보내는 「답에 쓸 번호」다
    함께 읽고 알게 된 것  [{"사건": [1, 4], "알게 된 것": "…"}, …] — 답을 한 장씩 볼 때는 안 보이고 여러 장을 같이 읽어야 보이는 것. 원인이 같은 사건만이 아니다
    확인하지 못한 것   글의 목록
"""
import importlib.util
import json
import os
import re
import subprocess
import sys
import time
from datetime import date, datetime, timedelta

from app.ui.night_page import NAMES
from app.utils import lab_agent as A
from app.utils import nights, team

AGENT, CODE, RULES, CREW = 'lead', 'app/features/order.py', 'app/features/order_rules.csv', 'data/business/crew.csv'
MEETING = '08:00'                                  # 아침 회의가 시작하는 때 — 정비팀은 회의가 끝나야 움직인다. 알려 주지 않으면 회의가 끝나기도 전에 멈출 설비를 두 시간 뒤에 고치자고 쓴다
SETTINGS_KEYS = ('asks_per_incident',)             # lab_agent 확장 — agent.json에서 더 읽을 이름
DECIDE, LINKED, LATER, UNSEEN = '정할 것', '함께 읽고 알게 된 것', '미룬 정비', '확인하지 못한 것'
JOSA = {'과': '와', '이': '가', '은': '는', '을': '를', '으로': '로'}
PAIRS = {x: pair for pair in ('과와', '이가', '은는', '을를') for x in pair}
PARTS = ((6, '새벽'), (12, '오전'), (13, '낮'), (18, '오후'), (24, '밤'))
LATER_ROWS = '미룸'                                 # 보고서(report.json)에서 미룬 정비가 든 칸
VERDICTS = ('미뤄도 된다', '미루면 안 된다', '알 수 없다')      # 미룬 정비마다 종합 에이전트가 고르는 말 — 글로만 받으면 맞았는지 셀 수 없다


def read_json(name, first):
    p = nights.out(name)
    if not p.is_file():
        raise nights.NightError(f'{p.relative_to(A.ROOT).as_posix()}이 아직 없습니다 — 먼저 python run.py {first} 를 실행합니다.')
    return nights.read_json(p, f'Ctrl+Z로 되돌려 저장하거나, python run.py {first} 로 다시 만듭니다.')


def read_report():
    """보고서 — 사람이 손으로 고쳐 볼 수 있는 파일이라, 수를 글로 적은 데가 있으면 어느 줄인지 알린다."""
    report = read_json('report.json', 'report')
    for name in ('오늘', LATER_ROWS):
        for w in report[name]:
            if not isinstance(w.get('정비 시간'), (int, float)):
                raise A.Stop(f'보고서의 「{name} {w["key"]}」 — 「정비 시간」은 따옴표 없이 숫자로만 적습니다(지금 {json.dumps(w.get("정비 시간"), ensure_ascii=False)}).')
    return report


def answered():
    """조사한 답 — 지금 묶음대로 조사한 것인지 보고 돌려준다. 다시 묶으면 사건 번호가 밀리므로, 옛 답을 다른 설비에 붙이지 않는다."""
    answers, incidents = read_json('answers.json', 'investigate')['answers'], {i['incident']: i for i in team.load_incidents()}
    if any(a['incident'] not in incidents for a in answers):
        raise A.Stop('조사한 답과 지금 묶음의 사건 수가 다릅니다 — python run.py investigate 를 다시 실행해 지금 묶음대로 조사합니다.')
    for a in answers:
        if a.get('경보') and a['경보'] != team.sign(incidents[a['incident']]):
            raise A.Stop(f'사건 {a["incident"]}의 답은 지금과 다르게 묶였을 때 조사한 것입니다 — python run.py investigate 를 다시 실행해 지금 묶음대로 조사합니다.')
    return answers


def unanswered(answers):
    """답을 받지 못한 사건 [{"사건", "설비", "까닭"}] — 이 사건의 정비는 순서표에도 보고서에도 들지 않으니, 빠졌다는 것을 맨 위에 적는다."""
    by = {a['incident']: a for a in answers}
    return [{'사건': n, '설비': ' · '.join(dict.fromkeys(r['asset'] for r in i['rows'])), '까닭': by[n].get('why', '') if n in by else '아직 조사를 맡기지 않았습니다'}
            for i in team.load_incidents() for n in [i['incident']] if n not in by or by[n]['status'] != '답함']


def crew_hours():
    """그 밤 다음 날 정비팀이 새로 쓸 수 있는 시간 → (시간, [이미 잡힌 정비])."""
    rows = [r for r in nights.rows(A.ROOT / CREW) if r['밤'] == nights.name()]
    if not rows:
        raise nights.NightError(f'{CREW}에 {nights.name()} 밤의 줄이 없습니다.')
    total, taken = sum(float(r['시간']) for r in rows if r['구분'] == '하루 시간'), [r for r in rows if r['구분'] == '이미 잡힌 정비']
    return total - sum(float(r['시간']) for r in taken), taken


def works():
    """답에 적힌 정비를 순서를 정할 줄로 — 표준 작업 표에 없는 이름은 순서를 정할 수 없어 멈춘다."""
    answers, incidents = answered(), {i['incident']: i for i in team.load_incidents()}
    state, morning = nights.rows(nights.folder() / 'state.csv'), nights.span()[1]      # 납기까지 남은 시간은 모든 설비를 같은 때(그 밤의 끝)부터 센다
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
            due = [o['hours_to_due'] for u in assets for o in deadlines(u, morning)]
            out.append({'key': f'{a["incident"]}-{k}', '사건': a['incident'], '설비': ' · '.join(assets), '정비': w['정비'], '정비 시간': float(w['정비 시간']), '설비 정지 시간': float(w['설비 정지 시간']),
                        '부품': w['부품'], '멈춰 있나': any(v != 'RUN' for v in last.values()), '납기까지 시간': min(due) if due else None, '울린 경보 수': len(rows), '경보가 남아 있나': any(not r['cleared_at'] for r in rows)})
    return out, skipped


def deadlines(asset, now):
    return [{'hours_to_due': round((datetime.fromisoformat(r['due_at']) - now).total_seconds() / 3600, 1)} for r in nights.rows(A.ROOT / 'data/business/orders.csv')
            if r['asset'] == asset and datetime.fromisoformat(r['planned_start']) <= now < datetime.fromisoformat(r['due_at'])]


def unanswered_lines(lost):
    return [f'  답이 없는 사건 {x["사건"]} — {together(x["설비"])}의 정비는 빠져 있습니다({x["까닭"]}) · 다시 맡기기: python run.py investigate {x["사건"]}' for x in lost]


def day_of(text):
    """승인할 때 적은 「언제까지」 — 정비 요청 서버가 등록하며 읽은 것과 같은 꼴이다."""
    return date.fromisoformat(str(text).strip())


def by_meeting(todo):
    """순서를 정할 정비를 회의에서 정한 대로 가른다 → (오늘 하기로 한 것, 오늘 하지 않기로 한 것, 아직 정하지 않은 것). 오늘 하지 않기로 한 것은 오늘 시간을 쓰지 않는다 — 다른 날로 고쳐 승인한 것과 반려한 것이다."""
    done, today = decisions(), date.fromisoformat(nights.name()) + timedelta(days=1)
    kept, moved, left = [], [], []
    for w in todo:
        d = done.get((w['설비'], w['정비']))
        due = day_of(d['values']['due']) if d and d['values'] else None      # 반려한 것에는 등록한 값이 없다
        if not d:
            left.append(w)
        elif due and due <= today:
            kept.append(w)
        else:
            moved.append(w | {'까닭': f'회의에서 {on(due)}까지 하기로 함' if due else '회의에서 반려함'})
    return kept, moved, left


def planned():
    """순서 코드가 지금 답으로 정한 순서 — order.json에 적히는 것."""
    todo, skipped = works()
    hours, _ = crew_hours()
    lost = unanswered(answered())
    kept, moved, left = by_meeting(todo)
    kept_hours = sum(w['정비 시간'] for w in kept)
    free = max(0.0, hours - kept_hours) if kept else hours
    p = A.ROOT / CODE
    if not p.is_file():
        raise A.Stop(f'{CODE}가 아직 없습니다.')
    spec = importlib.util.spec_from_file_location('student_order', p)
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
        if not callable(getattr(module, 'plan', None)):
            raise A.Stop(f'{CODE}에 plan(works, hours, rules)이 아직 없습니다 — 꼴은 app/utils/meeting.py 맨 위 설명에 있습니다.')
        rules = [r for _, r in A.rows_of(RULES)[1]]
        ask = lambda rows, time_left: module.plan([dict(w) for w in rows], time_left, [dict(r) for r in rules])
        first, got = ask(kept, max(hours, kept_hours)) if kept else {'today': [], 'later': []}, ask(left, free)
    except A.Stop:
        raise
    except Exception as e:
        raise A.Stop(f'{CODE}가 멈췄습니다 — {type(e).__name__}: {e} ({A.where(e)})') from None
    by = {w['key']: w for w in kept + left}
    try:
        named = lambda rows: [by[x['key']] | {'까닭': x.get('why', '')} for x in rows]
        settled_today, today, later = named([*first['today'], *first['later']]), named(got['today']), named(got['later'])
    except (KeyError, TypeError):
        raise A.Stop(f'{CODE}의 plan이 돌려준 것이 {{"today": [{{"key", "why"}}], "later": […]}} 꼴이 아니거나, 없는 key가 있습니다.') from None
    keys = sorted(w['key'] for w in settled_today + today + later)
    if keys != sorted(by):
        raise A.Stop(f'{CODE}: 정비마다 꼭 한 번씩 들어가야 합니다 — 빠진 것 {sorted(set(by) - set(keys))}, 두 번 든 것 {sorted({k for k in keys if keys.count(k) > 1})}')
    used = sum(w['정비 시간'] for w in today)
    if used > free + 1e-9:
        raise A.Stop(f'{CODE}: 오늘 할 정비가 {used:g}시간이라 쓸 수 있는 {free:g}시간을 넘습니다.')
    return {'기준': rules, '오늘 쓸 수 있는 시간': hours, '오늘 쓴 시간': kept_hours + used, '할 일을 모두 더하면': sum(w['정비 시간'] for w in todo), '오늘': settled_today + today, '미룸': moved + later, '이미 잡힘': skipped, '답이 없는 사건': lost}


def plan_lines(plan):
    """정한 순서를 터미널에 보일 줄로."""
    return ([f'새로 할 정비 {len(plan["오늘"] + plan["미룸"])}가지, 모두 더하면 {plan["할 일을 모두 더하면"]:g}시간입니다. 오늘 쓸 수 있는 시간은 {plan["오늘 쓸 수 있는 시간"]:g}시간입니다.']
            + [f'  {name} {k}. {w["설비"]} {w["정비"]} {w["정비 시간"]:g}시간 — {w["까닭"]}' for name in ('오늘', '미룸') for k, w in enumerate(plan[name], 1)]
            + [f'  이미 잡힘 — {w["설비"]} {w["정비"]}' for w in plan['이미 잡힘']] + unanswered_lines(plan['답이 없는 사건']))


def tried():
    """순서 코드만 지금 답으로 돌려 본 것 → (파일, [나온 것 한 줄씩]) | None(아직 없음). run.py try가 부른다."""
    return (CODE, plan_lines(planned())) if (A.ROOT / CODE).is_file() else None


def order(args):
    out = planned()
    nights.out('order.json').write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    for line in plan_lines(out):
        A.say(line)
    from app.ui import night_page
    team.open_page('정비 순서 화면', night_page.order(out), args)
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
    trace = A.ROOT / 'output/trace' / f'{nights.tag()}--incident-{incident}.json'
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
    errors = team.tool_errors(json.loads((A.ROOT / got['trace']).read_text(encoding='utf-8'))) if got.get('trace') else []
    got |= {'tool_errors': errors} if errors else {}
    ASKED.append(got | {'answer': got.get('answer') or '답을 받지 못함'})
    return {'incident': incident, 'answer': got['answer']} if got.get('answer') else {'error': '그 에이전트가 답을 끝내지 못했습니다.'}


def tools():
    """lab_agent 확장 — 종합 에이전트에게만 되묻는 도구를 준다."""
    return [(ask_investigator, A.describe(ask_investigator), '되묻기')] if A.AGENT == AGENT and ASKING else []


def again(args):
    """run.py가 켜는 프로세스 — 처음 조사한 대화를 그대로 이어, 질문 하나에 더 답하게 한다(ask_investigator가 부른다)."""
    p = nights.out(f'ask-{int(args.targets[0])}.json')
    asked = json.loads(p.read_text(encoding='utf-8'))
    first = json.loads((A.ROOT / 'output/trace' / f'{nights.tag()}--incident-{asked["incident"]}.json').read_text(encoding='utf-8'))
    span = nights.span()
    messages = [m for s in first['steps'] for m in s['sent']['new_messages']] + [{'role': 'assistant', 'content': first['final_answer']}]
    message = (f'회의에 낼 보고서를 쓰던 종합 에이전트가 물었습니다. 앞에서 조사한 기록은 위에 그대로 있습니다. 모자란 것만 더 찾아보고, 본 값과 때를 넣어 두세 문장으로 답해 주세요. 빠르기와 닿을 시각은 도구가 셈한 값만 적고, 직접 셈하지 않습니다. JSON으로 쓰지 않습니다. '
               f'{nights.workdays()}. 이 밤의 값 기록은 {span[0].isoformat()}부터 {span[1].isoformat()}까지 있습니다.\n\n{asked["question"]}')
    j = team.job(asked['incident'], message, f'사건 {asked["incident"]}에게 다시 물음', 'report')
    j['run_name'] = f'{nights.tag()}--ask-{int(args.targets[0])}'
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


def decisions():
    """이 밤의 정비 가운데 회의에서 이미 정한 것 {(설비, 정비): 결정} — 처음부터 다시 돌려도 정한 것을 또 묻지 않고, 순서도 정한 대로 둔다. 재는 동안에는 회의 전의 보고서를 다시 쓰는 것이라 알려 주지 않는다."""
    from app.utils import approval, registering
    if os.environ.get('LAB_SLOT'):
        return {}
    return {key: e['decisions'][-1] for key, e in registering.already().items() if e['status'] in approval.DECIDED and e.get('decisions')}


def decided():
    """회의에서 정한 것을 보고서에 보일 글로 {(설비, 정비): 결정한 글}."""
    out = {}
    for key, d in decisions().items():
        number = re.search(r'MR-\d+-\d+', json.dumps(d.get('result'), ensure_ascii=False) or '')
        due = next((day_of(c['고친 뒤']) for c in d['changes'] if c['칸'] == 'due'), None)
        out[key] = d['decision'] + (f' · {on(due)}까지' if due else '') + (f' · {number[0]}' if number else '') + (f' · {d["reason"]}' if d.get('reason') else '')
    return out


def decided_lines(done):
    return [f'- {" · ".join(map(nights.called, a.split(" · ")))} {t}: {said}' for (a, t), said in done.items()]


def settled(plan, done):
    """정비를 모두 회의에서 정한 사건의 번호 — 지금 어떻게 할지도 그때 함께 정했으니, 맡기는 글에서 그 칸을 「회의에서 이미 정했다」로 바꿔 넘긴다."""
    works = {}
    for w in plan['오늘'] + plan['미룸']:
        works.setdefault(w['사건'], []).append((w['설비'], w['정비']) in done)
    return {n for n, got in works.items() if all(got)}


def lead_message(answers, plan):
    rows = {i['incident']: i['rows'] for i in team.load_incidents()}
    head = lambda n: ' · '.join(dict.fromkeys(f'{nights.called(r["asset"])}({r["asset"]}, {r["line"]})' for r in rows[n])) + '\n- 울린 경보: ' + ', '.join(f'{r["time"][11:16]} {r["asset"]} {r["message"].split(" — ")[0]}' for r in rows[n])
    done = decided()
    over = settled(plan, done)
    told = lambda a: {k: '회의에서 이미 정했다' if k == '지금 할 조치' and a['incident'] in over else v for k, v in a['answer'].items()}
    cards = [f'사건 {a["incident"]} ({a["status"]}) — {head(a["incident"])}\n' + ('\n'.join(f'- {k}: {json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v}' for k, v in told(a).items()) or f'- {a.get("why", "")}') for a in answers]
    cards += [f'사건 {x["사건"]} (답 없음) — {head(x["사건"])}\n- {x["까닭"]}' for x in unanswered(answers) if x['사건'] not in {a['incident'] for a in answers}]
    names = lambda w: ' · '.join(map(nights.called, w["설비"].split(' · ')))
    line = lambda w: f'- {names(w)} · {w["정비"]} · {w["정비 시간"]:g}시간 — {w["까닭"]}'
    later = lambda w: f'{line(w)} (답에 쓸 번호 {w["key"]})'
    return ('밤사이 사건마다 조사한 답과, 정비 순서를 계산한 결과입니다. 다 읽고 회의에 낼 보고서의 글을 써 주세요. 시간과 순서는 코드가 옮기니 다시 계산하거나 바꾸지 않습니다. 사건 번호는 묶은 차례이지 설비 번호가 아니니, 글에는 사건 번호 대신 설비 이름(○호기)을 씁니다. 정비 요청과 사건 기록은 이 보고서를 확인한 뒤에 따로 맡기니 지금은 올리지 않습니다. '
            + f'{nights.workdays()}. 회의는 오늘 {MEETING}에 시작하고, 정비팀은 회의가 끝나야 움직입니다.\n\n'
            + '\n\n'.join(cards) + '\n\n답에 나오는 센서가 재는 것 — ' + ' · '.join(f'{tag} {name}({unit})' for tag, (name, unit) in NAMES.items()) + '. 유온은 기름의 온도입니다'
            + f'\n\n오늘 할 정비({plan["오늘 쓴 시간"]:g}시간 / 쓸 수 있는 {plan["오늘 쓸 수 있는 시간"]:g}시간)\n' + '\n'.join(map(line, plan['오늘']))
            + '\n\n다음 근무일로 미룬 정비\n' + ('\n'.join(map(later, plan['미룸'])) or '- 없음')
            + (('\n\n회의에서 이미 정한 정비 — 다시 정해 달라고 하지 않습니다. 이 설비를 지금 어떻게 할지(답의 「지금 할 조치」)도 회의에서 함께 정했으니 「정할 것」에 넣지 않습니다\n' + '\n'.join(decided_lines(done))) if done else '')
            + '\n\n이미 오늘 잡혀 있는 정비\n' + ('\n'.join(f'- {names(w)} {w["정비"]}' for w in plan['이미 잡힘']) or '- 없음')
            + ('\n\n앞에서 되물어서 받은 답\n' + '\n'.join(f'- 사건 {a["incident"]}에게 「{a["question"]}」 → {a["answer"]}' for a in ASKED) if ASKED else ''))      # 고쳐 쓸 때도 이 답을 읽어야 되물어 알아낸 것을 지우지 않는다


def ask_lead(extra, suffix, title, keep, args):
    """종합 에이전트에게 보고서를 쓸 때의 글에 덧붙여 한 가지를 더 시키고, 답의 JSON 객체를 받는다(짚인 줄을 고칠 때 review.py가 부른다). keep = 앞에서 되물은 것."""
    global LIMIT
    ASKED[:] = keep
    A.choose_agent(AGENT)
    LIMIT = int(A.read_settings().get('asks_per_incident', 1))
    A.FILES['result_fields'] = f'app/features/{AGENT}/고칠-때는-쓰지-않음.json'      # 답의 꼴은 덧붙인 글이 정한다
    j = team.job(0, lead_message(answered(), read_json('order.json', 'order')) + extra, title, 'review')
    j['run_name'] = f'{nights.tag()}--report{suffix}'
    if A.run_jobs([j], args):
        raise A.Stop('종합 에이전트가 끝까지 가지 못해 보고서를 고치지 않았습니다.')
    got, _ = A.object_in(json.loads((A.ROOT / 'output/trace' / f'{j["run_name"]}.json').read_text(encoding='utf-8')).get('final_answer'))
    if not isinstance(got, dict):
        raise A.Stop('종합 에이전트가 고친 줄을 읽지 못해 보고서를 고치지 않았습니다 — output/result.html에서 답을 봅니다.')
    return got


def judged(v):
    """미룬 정비의 판단 {이름: {판단, 까닭}} — [{"번호": "2-1", "판단": …}, …]처럼 목록으로 적은 답도 같은 꼴로 읽는다."""
    if isinstance(v, list):
        v = {' '.join(str(x) for k, x in one.items() if k not in ('판단', '까닭')): one for one in v if isinstance(one, dict)}
    return {k: x for k, x in v.items() if isinstance(x, dict)} if isinstance(v, dict) else {}


def judgement(said, w):
    """그 정비의 판단 — 보낸 번호로 찾고, 번호 대신 「7호기 리턴 필터 교체」처럼 이름으로 적었으면 설비와 정비가 다 든 이름 하나를 찾는다. 없으면 {}."""
    squeeze = lambda x: re.sub(r'[\s·:,()\-]', '', str(x))
    units = {squeeze(x) for x in (w['설비'], together(w['설비']), ' · '.join(map(nights.called, w['설비'].split(' · '))))}
    hits = ([v for k, v in said.items() if re.search(rf'(?<![\d-]){w["key"]}(?![\d-])', k)]
            or [v for k, v in said.items() if squeeze(w['정비']) in squeeze(k) and any(re.search(rf'(?<!\d){re.escape(u)}', squeeze(k)) for u in units)])
    return hits[0] if len(hits) == 1 else {}


def numbered(item, incidents):
    """함께 읽은 것 하나의 「사건」 — 사건 번호가 아닌 수가 섞였고 모두 그 밤에 경보가 울린 설비의 번호면([3, 16]처럼 호기로 적은 것) 그 설비가 든 사건 번호로 바꾼다."""
    unit = {int(r['asset'][4:]): i['incident'] for i in incidents for r in i['rows'] if re.fullmatch(r'HYD-\d+', r['asset'])}
    known = {i['incident'] for i in incidents}
    fix = lambda v: list(dict.fromkeys(unit[n] for n in v)) if isinstance(v, list) and v and all(isinstance(n, int) for n in v) and not set(v) <= known and set(v) <= set(unit) else v
    return {k: fix(v) for k, v in item.items()} if isinstance(item, dict) else item


def write(args):
    """종합 에이전트에게 보고서의 글을 받는다 → report.json의 내용."""
    global LIMIT
    answers, plan = answered(), read_json('order.json', 'order')
    same = lambda rows: sorted((w['key'], w['설비'], w['정비'], w['정비 시간']) for w in rows)
    if same(works()[0]) != same(plan['오늘'] + plan['미룸']):
        raise A.Stop('정비 순서를 계산한 뒤에 조사한 답이 바뀌었습니다 — python run.py order 로 순서를 다시 계산하고 보고서를 씁니다.')
    team.need_agent(AGENT, (DECIDE, LATER, LINKED, UNSEEN))
    A.choose_agent(AGENT)
    LIMIT = int(A.read_settings().get('asks_per_incident', 1))
    j = team.job(0, lead_message(answers, plan), '회의에 낼 보고서', 'report')
    j['run_name'] = f'{nights.tag()}--report'
    for last in (False, True):                                        # LLM이 긴 JSON에서 따옴표 하나만 빠뜨려도 답을 통째로 읽지 못한다 — 한 번은 다시 맡긴다
        ASKED.clear()
        if A.run_jobs([j], args):
            raise A.Stop('종합 에이전트가 끝까지 가지 못해 보고서를 쓰지 않았습니다.')
        result = (json.loads((A.ROOT / 'output/trace' / f'{j["run_name"]}.json').read_text(encoding='utf-8')).get('result') or {}).get('values')
        if isinstance(result, dict):
            break
        if last:
            raise A.Stop('종합 에이전트의 답을 두 번 다 읽지 못해 보고서를 쓰지 않았습니다 — output/result.html에서 답을 봅니다.')
        A.say('종합 에이전트의 답이 JSON 꼴에서 어긋나 읽지 못했습니다 — 한 번 더 맡깁니다.')
    named = lambda v: isinstance(v, dict) and all(isinstance(x, str) for x in v.values())                      # {"3 · 5": "…"}처럼 이름마다 글 하나
    listed = lambda v: [v] if isinstance(v, str) and v.strip() not in ('', '없음') else [x for x in v if x] if isinstance(v, list) else [f'{k}: {x}' for k, x in v.items()] if named(v) else [v] if isinstance(v, dict) and v else []
    said = judged(result.get(LATER))
    if any(isinstance(x, str) and '\n' in x.strip() for x in listed(result.get(DECIDE))):
        A.say(f'「{DECIDE}」이 줄을 나눈 글로 와서 화면에서는 칸이 나뉘지 않습니다 — 고를 수 있는 것을 나란히 보려면 app/features/{AGENT}/result_fields.json의 「{DECIDE}」 설명에, 하나하나를 칸을 나눈 묶음(JSON 객체)으로 적으라고 합니다.')

    lost = [w for w in plan['미룸'] if not judgement(said, w)]
    if lost:
        A.say(f'「{LATER}」 {len(lost)}가지의 판단을 찾지 못했습니다 — 답에 적힌 이름: {" · ".join(said) or "없음"}. app/features/{AGENT}/result_fields.json의 「{LATER}」 설명에, 이름은 적어 보내는 「답에 쓸 번호」(예: {lost[0]["key"]}) 그대로 쓰라고 합니다.')

    def verdict(w):
        got = judgement(said, w)
        word = got.get('판단')
        return {k: v for k, v in w.items() if k != '까닭'} | {'판단': word if word in VERDICTS else '판단이 적혀 있지 않음', '까닭': str(got.get('까닭') or '까닭이 적혀 있지 않음')}      # 읽는 차례대로 — 판단, 그 까닭
    return {'밤': nights.name(), '경보': len(nights.alarms()), '사건': len(team.load_incidents()), '답이 없는 사건': unanswered(answers), '정할 것': [result[DECIDE]] if isinstance(result.get(DECIDE), dict) and result[DECIDE] else listed(result.get(DECIDE)), '오늘 쓴 시간': plan['오늘 쓴 시간'], '오늘 쓸 수 있는 시간': plan['오늘 쓸 수 있는 시간'],
           '오늘': plan['오늘'], '미룸': [verdict(w) for w in plan['미룸']], '함께 읽고 알게 된 것': [numbered(x, team.load_incidents()) for x in listed(result.get(LINKED))],
           '확인하지 못한 것': listed(result.get(UNSEEN)), '물은 것': list(ASKED)}


def together(assets):
    """HYD-05 · HYD-06 · HYD-07 → 5~7호기."""
    units = assets.split(' · ')
    n = [int(a[4:]) for a in units if re.fullmatch(r'HYD-\d+', a)]
    if len(n) < len(units):
        return ' · '.join(map(nights.called, units))
    return (f'{n[0]}~{n[-1]}' if len(n) > 2 and n == list(range(n[0], n[0] + len(n))) else ' · '.join(map(str, n))) + '호기'


def clock(day, hour, minute):
    """2026-12-04 08:29 → 오늘 오전 8시 29분. 오늘은 이 밤이 끝난 아침이다."""
    night, h = date.fromisoformat(nights.name()), int(hour)
    part = next(name for end, name in PARTS if h < end)
    said = f'{h if h <= 12 else h - 12}시' + (f' {int(minute)}분' if int(minute) else '')
    if day == night:
        return f'어젯밤 {said}' if h >= 18 else f'어제 {part} {said}'
    if day == night + timedelta(days=1):
        return f'{part} {said}' if h < 6 else f'오늘 {part} {said}'
    return f'{on(day)} {part} {said}'


def on(day):
    return f'{day.month}월 {day.day}일({"월화수목금토일"[day.weekday()]})'


def spoken(v, names=None):
    """보고서의 글에 남은 코드와 번호를 사람이 부르는 말로 — HYD-07 → 7호기, 2-1 → 7호기 리턴 필터 교체, 2026-12-04 10:15 → 오늘 오전 10시 15분. 늘 같은 답이 나와야 하는 일이라 에이전트에게 맡기지 않고 코드가 한다.
    names = {정비마다 붙인 번호: (설비, 정비)}. 없으면 설비 코드만 바꾼다."""
    if isinstance(v, (list, dict)):
        return [spoken(x, names) for x in v] if isinstance(v, list) else {k: spoken(x, names) for k, x in v.items()}
    if not isinstance(v, str):
        return v
    v = re.sub(r'(?<!\d)(\d+)호기\s*(?:\(\s*HYD-0?\1(?!\d)\s*\)|HYD-0?\1(?!\d))', r'\1호기', v)
    v = re.sub(r'(?<!\d)(\d+)호기\s*\(\s*HYD-0?\1(?!\d)\s*[,·]\s*', r'\1호기(', v)      # 7호기(HYD-07, 3번 라인) → 7호기(3번 라인)
    v = re.sub(r'HYD-(\d\d(?:·\d\d)+)(?!\d)', lambda m: '·'.join(str(int(x)) for x in m[1].split('·')) + '호기', v)      # HYD-05·06·07 → 5·6·7호기
    v = re.sub(r'HYD-(\d+)', lambda m: f'{int(m[1])}호기', v)
    v = re.sub(r'(\d호기)(과|이|은|을|으로)(?=[\s,.)」]|$)', lambda m: m[1] + JOSA[m[2]], v)      # HYD-07과 → 7호기와
    if names is None:
        return v
    for key, (unit, task) in names.items():
        v = re.sub(rf'\s*\(\s*{key}번?\s*\)', '', v)                # 리턴 필터 교체(2-1) → 리턴 필터 교체
        v = re.sub(rf'(?:{re.escape(unit)}\s*)?(?<![\d.~:-]){key}(?![\d~:-])번?(?:\s*(?:{re.escape(task)}|{re.escape(task.split()[-1])}))?', f'{unit} {task}', v)      # 2-1 교체 결과 → 7호기 리턴 필터 교체 결과
        v = re.sub(rf'({re.escape(unit)} {re.escape(task)})([과와이가은는을를])(?=[\s,.)」]|$)', lambda m: m[1] + A.josa(m[1], PAIRS[m[2]]), v)
    night = date.fromisoformat(nights.name())

    def short(m):
        try:
            day = date(night.year + (int(m[1]) < night.month - 6), int(m[1]), int(m[2]))
        except ValueError:
            return m[0]
        return on(day) if -3 <= (day - night).days <= 31 else m[0]
    v = re.sub(r'(20\d\d-\d\d-\d\d)[T ](\d\d):(\d\d)(?::\d\d)?(?:\+09:00)?', lambda m: clock(date.fromisoformat(m[1]), m[2], m[3]), v)
    v = re.sub(r'(?<![\d.~:-])(\d\d-\d\d)~(\d\d-\d\d)(?![\d~:-])', lambda m: '~'.join(re.sub(r'(\d\d)-(\d\d)', short, x) for x in m.groups()), v)      # 12-08~12-09
    return re.sub(r'(?<![\d.~:/-])(?:20\d\d[-/])?(\d\d)[-/](\d\d)(?![\d~:/-])(?!\s*(?:mm|cm|%|℃|bar|kW|L/|시간|분|초|번))(?:\([월화수목금토일]\))?', short, v)      # 12-09 · 12/09. 10-15 mm처럼 단위가 붙은 것은 날짜가 아니다


def keep_report(out):
    from app.ui import night_page
    done, names = decided(), {w['key']: (together(w['설비']), w['정비']) for w in out['오늘'] + out[LATER_ROWS]}
    out |= {k: spoken(out[k], names) for k in (DECIDE, LINKED, UNSEEN)} | {'오늘': [w | {'결정': done.get((w['설비'], w['정비']), '')} for w in out['오늘']],
                                                                   LATER_ROWS: [w | {'까닭': spoken(w['까닭'], names), '결정': done.get((w['설비'], w['정비']), '')} for w in out[LATER_ROWS]]}
    nights.out('report.json').write_text(A.hide(json.dumps(out, ensure_ascii=False, indent=1)) + '\n', encoding='utf-8', newline='\n')
    return night_page.report(out)


def report(args):
    out = write(args)
    A.say(f'조사한 에이전트에게 되물은 것 {len(ASKED)}번')
    for a in ASKED:
        if a.get('tool_errors'):
            A.say(f'  다시 물은 사건 {a["incident"]} — {team.errors_said(a["tool_errors"])}')
    for line in unanswered_lines(out['답이 없는 사건']):
        A.say(line)
    team.open_page('보고서', keep_report(out), args)
    return 0
