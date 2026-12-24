"""여러 에이전트에게 사건을 나눠 맡기는 코드 — 제공 파일, 고치지 않는다. 무엇을 어떻게 맡길지는 app/features/investigator/의 글이 정하고, 이 파일은 그 글을 사건마다 채워
에이전트를 켜고, 동시에 돌리고, 나온 답을 모은다. 에이전트 하나의 루프는 app/utils/lab_agent.py가 돌린다.

    python run.py each              경보를 한 건씩 차례로 앞 회차까지의 에이전트에게 맡긴다 → output/nights/<밤>/each.html(추천안이 경보마다 한 장)
    python run.py alone             사건 모두를 조사 에이전트 하나에게 한꺼번에 맡긴다 → output/nights/<밤>/alone.json
    python run.py investigate       사건마다 조사 에이전트를 하나씩 켜 동시에 맡긴다 → output/nights/<밤>/answers.json
    python run.py investigate --changed   경보가 그대로인 사건은 앞에서 조사한 답을 쓰고, 달라진 사건만 맡긴다(morning이 쓴다)
    python run.py investigate 2     사건 2만 맡긴다(다시 맡길 때도 같다 — 그 사건의 답만 바뀐다)

읽는 것
    output/nights/<밤>/incidents.json            사건 목록 — [{"incident": 1, "alarms": [3, 4, 5, 6], "why": "묶은 까닭"}, …]. 경보 번호는 그 밤 경보 목록의 번호다
    app/features/investigator/brief.md          맡기는 글 — 사건마다 달라지는 것은 {{…}} 자리에 이 코드가 넣는다:
        {{사건}} 사건 번호   {{경보}} 그 사건의 경보(시각 · 설비 · 이름 한 줄씩)   {{설비}} 설비 코드   {{시간}} 첫 경보 한 시간 앞부터 마지막 경보 한 시간 뒤까지
        경보 · 설비 · 시간의 자리가 빠지면 에이전트가 무엇을 맡았는지 알 수 없으므로 켜지 않고 멈춘다
    app/features/investigator/result_fields.json  답을 적을 칸 — 「원인」 · 「근거」 · 「지금 할 조치」 · 「정비」 · 「확인하지 못한 것」은 이 코드와 화면이 읽으므로 이름을 그대로 쓰고, 무엇을 어떻게 적을지는 칸의 설명으로 정한다
    data/business/standard_work.csv             정비 표준 작업 표 — 답의 「정비」 이름을 이 표에서 찾아 시간과 부품을 코드가 붙인다. 한 대마다 하는 정비는 그 사건의 설비 수만큼 정비 시간을 곱한다
답 하나의 꼴: {"incident", "status": "답함 | 끝내지 못함", "answer": {칸: 값}, "work": [{정비, 정비 시간, 설비 정지 시간, 부품, 한 대에(여러 대일 때)} | {정비, 표에 없음}], "seconds", "tokens", "trace"}
한 사건이 끝까지 가지 못해도 목록에서 빼지 않는다 — status와 까닭이 남는다.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

from app.utils import lab_agent as A
from app.utils import nights

AGENT = 'investigator'
FOLDER = f'app/features/{AGENT}'
BRIEF, WORK_FIELD, UNSEEN = f'{FOLDER}/brief.md', '정비', '확인하지 못한 것'
SLOTS, NEEDED = ('사건', '경보', '설비', '시간'), ('경보', '설비', '시간')
MARGIN = timedelta(hours=1)
TIMEOUT_S = 600


def write_record(shown, setup, conf, expected, notes, args):
    """실행 기록 화면(output/result.html)은 쓰기만 하고 열지 않는다 — 단계마다 볼 화면은 그 명령이 연다(app/ui/night_page.py)."""
    from app.ui import agent_page
    (A.ROOT / 'output/result.html').write_text(agent_page.page(shown, setup, conf, expected, notes), encoding='utf-8', newline='\n')
    A.say('실행 기록: output/trace/ — 에이전트가 주고받은 글을 걸음마다 보려면 output/result.html을 엽니다.')


A.write_page = write_record


def load_incidents():
    p = nights.out('incidents.json')
    if not p.is_file():
        raise nights.NightError('사건 목록이 아직 없습니다 — 먼저 경보를 묶습니다(python run.py group).')
    known, got, used = {int(a['alarm_id']): a for a in nights.alarms()}, json.loads(p.read_text(encoding='utf-8')), []
    for i in got:
        lost = [n for n in i['alarms'] if n not in known]
        if lost or not i['alarms']:
            raise nights.NightError(f'사건 {i["incident"]}: 경보 목록에 없는 번호입니다 {lost}')
        used += i['alarms']
    if sorted(used) != sorted(known):
        raise nights.NightError(f'경보가 사건에 한 번씩 들어 있지 않습니다 — 빠진 경보 {sorted(set(known) - set(used))}, 두 번 든 경보 {sorted({n for n in used if used.count(n) > 1})}')
    return [i | {'rows': [known[n] for n in i['alarms']]} for i in got]


def slots(incident):
    rows = incident['rows']
    times = [datetime.fromisoformat(r['time']) for r in rows]
    return {'사건': str(incident['incident']),
            '경보': '\n'.join(f'- {r["time"]} {r["asset"]} {r["message"].split(" — ")[0]}({r["pattern"]})' for r in rows),
            '설비': ' · '.join(dict.fromkeys(r['asset'] for r in rows)),
            '시간': f'{(min(times) - MARGIN).isoformat()} ~ {(max(times) + MARGIN).isoformat()}'}


def brief(incident):
    p = A.ROOT / BRIEF
    text = re.sub(r'<!--.*?-->', '', p.read_text(encoding='utf-8-sig') if p.is_file() else '', flags=re.S).strip()
    if not text:
        raise A.Stop(f'{BRIEF}에 맡기는 글이 아직 없습니다.')
    unknown = sorted(set(re.findall(r'\{\{(.+?)\}\}', text)) - set(SLOTS))
    if unknown:
        raise A.Stop(f'{BRIEF}의 {{{{{unknown[0]}}}}}는 채울 수 없는 자리입니다. 쓸 수 있는 자리: ' + ' · '.join(f'{{{{{s}}}}}' for s in SLOTS))
    lost = [s for s in NEEDED if f'{{{{{s}}}}}' not in text]
    if lost:
        raise A.Stop(f'{BRIEF}에 ' + ' · '.join(f'{{{{{s}}}}}' for s in lost) + ' 자리가 없습니다 — 사건마다 달라지는 것을 코드가 넣는 자리입니다. 맡기는 글(맨 위 설명 줄 아래)에 이 자리를 그대로 적습니다.')
    for name, value in slots(incident).items():
        text = text.replace(f'{{{{{name}}}}}', value)
    return text


def given():
    """맡기는 글과 결과 칸의 지문 — 같은 글로 맡긴 답끼리만 나란히 비교한다."""
    return hashlib.sha256(b''.join(p.read_bytes() for p in (A.ROOT / BRIEF, A.ROOT / FOLDER / 'result_fields.json') if p.is_file())).hexdigest()[:12]


def standard_work():
    return {r['정비']: r for r in nights.rows(A.ROOT / 'data/business/standard_work.csv')}


def work_of(answer, units=1):
    """답의 「정비」 칸에 적힌 이름마다 표준 작업 표의 시간과 부품 — 시간은 에이전트가 아니라 이 코드가 옮긴다. units = 그 사건의 설비 수."""
    squeeze = lambda name: re.sub(r'\s+', '', name)                       # 「주 펌프 (A)」와 「주 펌프(A)」는 띄어쓰기만 다른 같은 이름이다
    table, names = {squeeze(n): r for n, r in standard_work().items()}, answer.get(WORK_FIELD) if isinstance(answer, dict) else None
    names = [names] if isinstance(names, str) else [n for n in names or [] if isinstance(n, str)]

    def one_work(r):
        got = {k: r[k] for k in ('정비', '설비 정지 시간', '정비 시간', '부품')}
        return got if units == 1 or r['세는 법'] != '한 대마다' else got | {'정비 시간': f'{float(r["정비 시간"]) * units:g}', '한 대에': r['정비 시간']}
    return [one_work(table[squeeze(n)]) if squeeze(n) in table else {'정비': n, '표에 없음': True} for n in names if n.strip() and n.strip() != '없음']


def units_of(number):
    return len({r['asset'] for i in load_incidents() if i['incident'] == number for r in i['rows']}) or 1


def outcome(number, trace, seconds, answer=None):
    """실행 기록 하나 → 답 하나."""
    stopped, result = trace.get('stopped') or {}, trace.get('result') or {}
    answer = answer if answer is not None else result.get('values')
    done = stopped.get('reason') == 'answered' and isinstance(answer, dict)
    totals = trace.get('totals') or {}
    out = {'incident': number, 'status': '답함' if done else '끝내지 못함', '맡긴 글': given(), 'answer': answer or {}, 'work': work_of(answer or {}, units_of(number)), 'seconds': seconds,
           'tokens': {'input': totals.get('input_tokens'), 'output': totals.get('output_tokens')}, 'model_calls': totals.get('model_calls'), 'trace': f'output/trace/{trace["run"]}.json'}
    problems = result.get('problems') or []
    return out | ({'why': stopped.get('text') or '답을 읽지 못함'} if not done else {}) | ({'problems': problems} if problems else {})


def job(number, message, title, command):
    return {'id': str(number), 'kind': 'incident', 'title': title, 'source': '맡긴 글', 'fields': {'incident': number}, 'message': message, 'command': command,
            'run_name': f'{nights.tag()}--{"alone" if number == 0 else f"incident-{number}"}'}


def one(args):
    """run.py가 사건마다 켜는 프로세스 하나 — 사건 하나를 조사 에이전트에게 맡기고 실행 기록을 남긴다(investigate가 부른다)."""
    number = int(args.targets[0])
    incident = next((i for i in load_incidents() if i['incident'] == number), None)
    if incident is None:
        raise A.Stop(f'사건 {number}이 사건 목록에 없습니다.')
    return A.run_jobs([job(number, brief(incident), f'사건 {number}', f'investigate {number}')], args)


def start_one(number, no_open=True):
    """사건 하나의 프로세스 — 출력은 output/nights/<밤>/log-<사건>.txt에 남긴다."""
    begin, log = time.perf_counter(), nights.out(f'log-{number}.txt')
    trace_file = A.ROOT / 'output/trace' / f'{nights.tag()}--incident-{number}.json'
    trace_file.unlink(missing_ok=True)
    with open(log, 'w', encoding='utf-8', newline='\n') as f:
        try:
            code = subprocess.run([sys.executable, '-X', 'utf8', 'run.py', 'one', str(number), '--agent', AGENT, '--no-open'], cwd=A.ROOT, stdout=f, stderr=subprocess.STDOUT,
                                  timeout=TIMEOUT_S, env=os.environ | {'LAB_NIGHT': nights.name()}).returncode
        except subprocess.TimeoutExpired:
            code = f'{TIMEOUT_S}초 안에 끝나지 않음'
    seconds = round(time.perf_counter() - begin, 1)
    if trace_file.is_file():
        got = outcome(number, json.loads(trace_file.read_text(encoding='utf-8')), seconds)
    else:
        last = [x for x in log.read_text(encoding='utf-8').splitlines() if x.strip()][-1:] or [f'종료 {code}']
        got = {'incident': number, 'status': '끝내지 못함', '맡긴 글': given(), 'answer': {}, 'work': [], 'seconds': seconds, 'why': last[0], 'tokens': {'input': None, 'output': None}, 'trace': None}
    A.say(f'  사건 {number} — {got["status"]} · {seconds}초' + (f' · {got["why"]}' if got['status'] != '답함' else ''))
    return got


def save(name, value):
    p = nights.out(name)
    p.write_text(A.hide(json.dumps(value, ensure_ascii=False, indent=1)) + '\n', encoding='utf-8', newline='\n')
    A.say(f'모은 답: {p.relative_to(A.ROOT).as_posix()}')


def sign(incident):
    """사건을 알아보는 표 — 경보 번호는 새 경보가 끼면 밀리므로 설비 · 시각 · 이름으로 비교한다."""
    return [f'{r["asset"]} {r["time"]} {r["pattern"]}' for r in incident['rows']]


def carried(incidents, answers):
    """경보가 그대로인 사건의 앞 답을 새 사건 번호로 옮긴다 — 되물을 때 이을 실행 기록도 함께 옮긴다."""
    old = {tuple(a.get('경보') or ()): a for a in answers if a['status'] == '답함' and a.get('trace') and (A.ROOT / a['trace']).is_file()}
    pairs = [(i, old[tuple(sign(i))]) for i in incidents if tuple(sign(i)) in old]
    texts = [(A.ROOT / a['trace']).read_text(encoding='utf-8') for _, a in pairs]          # 번호가 서로 밀릴 수 있어 다 읽은 뒤에 쓴다
    out = []
    for (i, a), text in zip(pairs, texts):
        trace = f'output/trace/{nights.tag()}--incident-{i["incident"]}.json'
        (A.ROOT / trace).write_text(text, encoding='utf-8', newline='\n')
        out.append(a | {'incident': i['incident'], 'trace': trace, 'work': work_of(a['answer'], len({r['asset'] for r in i['rows']}))})      # 시간과 부품은 지금 표에서 다시 옮긴다
    return out


def investigate(args):
    """사건마다 조사 에이전트를 하나씩 켜 동시에 맡기고, 나온 답을 모은다."""
    incidents = load_incidents()
    for i in incidents:
        brief(i)                                                     # 글을 채울 수 없으면 켜기 전에 멈춘다
    picked = [int(t) for t in args.targets] or [i['incident'] for i in incidents]
    lost = sorted(set(picked) - {i['incident'] for i in incidents})
    if lost:
        raise A.Stop(f'사건 목록에 없는 번호입니다: {lost}')
    p, kept = nights.out('answers.json'), []
    if getattr(args, 'changed', False) and p.is_file():
        kept = carried(incidents, json.loads(p.read_text(encoding='utf-8'))['answers'])
        picked = [n for n in picked if n not in {a['incident'] for a in kept}]
        A.say(f'경보가 그대로인 사건 {len(kept)}개는 앞에서 조사한 답을 그대로 씁니다.')
    A.say(f'사건 {len(picked)}개를 조사 에이전트 {len(picked)}개에게 동시에 맡깁니다.' if picked else '새로 조사할 사건이 없습니다.')
    begin = time.perf_counter()
    with ThreadPoolExecutor(max_workers=8) as pool:
        got = list(pool.map(start_one, picked))
    signs = {i['incident']: sign(i) for i in incidents}
    got = [a | {'경보': signs[a['incident']]} for a in got]
    before = kept or (json.loads(p.read_text(encoding='utf-8'))['answers'] if p.is_file() and args.targets else [])
    answers = sorted([a for a in before if a['incident'] not in picked] + got, key=lambda a: a['incident'])
    A.say(f'모두 {round(time.perf_counter() - begin, 1)}초(하나씩 차례로 했으면 {round(sum(a["seconds"] for a in got), 1)}초)')
    save('answers.json', {'night': nights.name(), 'how': '사건마다 하나씩', 'wall_seconds': round(time.perf_counter() - begin, 1), 'answers': answers})
    show(args)
    return 0 if all(a['status'] == '답함' for a in answers if a['incident'] in {*picked, *(k['incident'] for k in kept)}) else 1


def open_page(title, first, page, args):
    """단계마다 볼 화면 — 처음 만들었으면 브라우저로 열고, 다음부터는 열린 화면에서 새로 고친다. first = 만들기 전에 그 화면이 없었나."""
    A.say(f'{title}: {page.relative_to(A.ROOT).as_posix()}' + ('' if first or args.no_open else ' — 열린 화면에서 F5로 새로 고칩니다.'))
    if first and not args.no_open:
        webbrowser.open(page.as_uri())


def show(args):
    """나온 답을 화면으로 — 사건 모두를 같은 글로 두 가지 방법에 맡겼으면 나란히 둔다. 맡기는 글을 고친 뒤에는 새로 받은 답만 보인다."""
    from app.ui import night_page
    first, incidents = not nights.out('answers.html').is_file(), load_incidents()
    alone, one_by_one = (json.loads(p.read_text(encoding='utf-8')) if (p := nights.out(n)).is_file() else None for n in ('alone.json', 'answers.json'))
    now, other = (alone, one_by_one) if args.command == 'alone' else (one_by_one, alone)
    whole = lambda s: {a['incident'] for a in s['answers']} == {i['incident'] for i in incidents}
    same = lambda a, b: {x.get('맡긴 글') for x in a['answers']} == {x.get('맡긴 글') for x in b['answers']}
    sets = [alone, one_by_one] if other and whole(alone) and whole(one_by_one) and same(alone, one_by_one) else [now]
    open_page('받은 답 화면', first, night_page.answers(sets, incidents), args)


def each(args):
    """경보를 한 건씩 차례로 앞 회차까지의 에이전트에게 맡긴다 — 추천안이 경보마다 한 장씩 나온다."""
    rows = nights.alarms()
    picked = [r for r in rows if not args.targets or r['alarm_id'] in args.targets]
    if not picked:
        raise A.Stop('그 번호의 경보가 없습니다.')
    A.choose_agent('alarm_agent')
    jobs = [{'id': r['alarm_id'], 'kind': 'alarm', 'title': f'경보 {r["alarm_id"]} — {r["time"][11:16]} {r["asset"]}', 'source': '경보 목록', 'fields': {'alarm': r['alarm_id']}, 'command': 'each',
             'message': '경보 한 건입니다.\n' + '\n'.join(f'- {k}: {r[k]}' for k in ('asset', 'time', 'pattern', 'message')), 'run_name': f'{nights.tag()}--alarm-{r["alarm_id"]}'} for r in picked]
    code, first = A.run_jobs(jobs, args), not nights.out('each.html').is_file()
    read = lambda r: p if (p := A.ROOT / 'output/trace' / f'{nights.tag()}--alarm-{r["alarm_id"]}.json').is_file() else None
    from app.ui import night_page
    got = [(r, json.loads(p.read_text(encoding='utf-8')) if (p := read(r)) else None) for r in rows]
    open_page('받은 추천안 화면', first, night_page.each([(r, t) for r, t in got if t or r in picked]), args)
    return code


def alone(args):
    """사건 모두를 조사 에이전트 하나에게 한꺼번에 맡긴다 — 같은 맡기는 글을 사건마다 이어 붙이고, 답은 사건 번호마다 하나씩 받는다."""
    incidents = load_incidents()
    form = A.load_format(f'{FOLDER}/result_fields.json')
    if not form:
        raise A.Stop(f'{FOLDER}/result_fields.json에 답을 적을 칸이 아직 없습니다.')
    A.choose_agent(AGENT)
    A.FILES['result_fields'] = f'{FOLDER}/alone에는-쓰지-않음.json'      # 칸은 사건마다 하나씩 받으므로 아래 글로 알린다
    numbers = [str(i['incident']) for i in incidents]
    message = (f'사건 {len(incidents)}개를 한꺼번에 맡깁니다. 사건마다 아래 글대로 조사해 주세요.\n\n' + '\n\n---\n\n'.join(brief(i) for i in incidents) + '\n\n---\n\n'
               + '마지막 답은 사건 번호를 이름으로 둔 JSON 객체 하나로 냅니다(' + ' · '.join(f'"{n}"' for n in numbers) + '). 사건마다 아래 칸을 모두 채웁니다. JSON 앞뒤에 다른 글을 쓰지 않습니다.\n'
               + '\n'.join(f'- {k}: {v}' for k, v in form[0]))
    load, length = A.load_settings, A.MAX_TOKENS
    A.load_settings = lambda: min(A.MAX_TURNS_LIMIT, load() * len(incidents))      # 걸음과 답 길이의 한도는 사건 수만큼 넉넉히 준다 — 한도가 아니라 맡기는 방법을 비교한다
    A.MAX_TOKENS = min(64000, length * len(incidents))
    begin = time.perf_counter()
    try:
        code = A.run_jobs([job(0, message, f'사건 {len(incidents)}개 한꺼번에', 'alone')], args)
    finally:
        A.load_settings, A.MAX_TOKENS = load, length
    trace = json.loads((A.ROOT / 'output/trace' / f'{nights.tag()}--alone.json').read_text(encoding='utf-8'))
    seconds = round(time.perf_counter() - begin, 1)
    try:
        got = json.loads(A.unfence(trace.get('final_answer') or ''))
    except json.JSONDecodeError:
        got = {}
    got = got if isinstance(got, dict) else {}
    answers = []
    for n in numbers:
        value = got.get(n) or got.get(f'사건 {n}')
        a = outcome(int(n), trace, seconds, value if isinstance(value, dict) else {})
        answers.append(a if value else a | {'status': '끝내지 못함', 'why': a.get('why') or '마지막 답에 이 사건이 없음'})
    save('alone.json', {'night': nights.name(), 'how': '하나에게 한꺼번에', 'wall_seconds': seconds, 'model_calls': (trace.get('totals') or {}).get('model_calls'), 'answers': answers})
    show(args)
    A.say(f'{seconds}초 · 사건 {sum(a["status"] == "답함" for a in answers)}개에 답함')
    return code
