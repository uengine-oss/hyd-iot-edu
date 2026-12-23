"""여러 에이전트에게 사건을 나눠 맡기는 코드 — 제공 파일, 고치지 않는다. 무엇을 어떻게 맡길지는 app/features/investigator/의 글이 정하고, 이 파일은 그 글을 사건마다 채워
에이전트를 켜고, 동시에 돌리고, 나온 답을 모은다. 에이전트 하나의 루프는 app/utils/lab_agent.py가 돌린다.

    python run.py each              경보를 한 건씩 차례로 앞 회차까지의 에이전트에게 맡긴다(추천안이 경보마다 한 장)
    python run.py alone             사건 모두를 조사 에이전트 하나에게 한꺼번에 맡긴다 → output/nights/<밤>/alone.json
    python run.py investigate       사건마다 조사 에이전트를 하나씩 켜 동시에 맡긴다 → output/nights/<밤>/answers.json
    python run.py investigate --changed   경보가 그대로인 사건은 앞에서 조사한 답을 쓰고, 달라진 사건만 맡긴다(morning이 쓴다)
    python run.py investigate 2     사건 2만 맡긴다(다시 맡길 때도 같다 — 그 사건의 답만 바뀐다)

읽는 것
    output/nights/<밤>/incidents.json            사건 목록 — [{"incident": 1, "alarms": [3, 4, 5, 6], "why": "묶은 까닭"}, …]. 경보 번호는 그 밤 경보 목록의 번호다
    app/features/investigator/brief.md          맡기는 글 — 사건마다 달라지는 것은 {{…}} 자리에 이 코드가 넣는다:
        {{사건}} 사건 번호   {{경보}} 그 사건의 경보(시각 · 설비 · 이름 한 줄씩)   {{설비}} 설비 코드   {{시간}} 첫 경보 한 시간 앞부터 마지막 경보 한 시간 뒤까지
    app/features/investigator/result_fields.json  답을 적을 칸
    data/business/standard_work.csv             정비 표준 작업 표 — 답의 「정비」 이름을 이 표에서 찾아 시간과 부품을 코드가 붙인다
답 하나의 꼴: {"incident", "status": "답함 | 끝내지 못함", "answer": {칸: 값}, "work": [{정비, 정비 시간, 설비 정지 시간, 부품} | {정비, 표에 없음}], "seconds", "tokens", "trace"}
한 사건이 끝까지 가지 못해도 목록에서 빼지 않는다 — status와 까닭이 남는다.
"""
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

from app.utils import lab_agent as A
from app.utils import nights

AGENT = 'investigator'
FOLDER = f'app/features/{AGENT}'
BRIEF, WORK_FIELD, UNSEEN = f'{FOLDER}/brief.md', '정비', '확인하지 못한 것'
SLOTS = ('사건', '경보', '설비', '시간')
MARGIN = timedelta(hours=1)
TIMEOUT_S = 600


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
    for name, value in slots(incident).items():
        text = text.replace(f'{{{{{name}}}}}', value)
    return text


def standard_work():
    return {r['정비']: r for r in nights.rows(A.ROOT / 'data/business/standard_work.csv')}


def work_of(answer):
    """답의 「정비」 칸에 적힌 이름마다 표준 작업 표의 시간과 부품 — 시간은 에이전트가 아니라 이 코드가 옮긴다."""
    table, names = standard_work(), answer.get(WORK_FIELD) if isinstance(answer, dict) else None
    names = [names] if isinstance(names, str) else [n for n in names or [] if isinstance(n, str)]
    return [{k: table[n][k] for k in ('정비', '설비 정지 시간', '정비 시간', '부품')} if n in table else {'정비': n, '표에 없음': True} for n in names if n.strip() and n.strip() != '없음']


def outcome(number, trace, seconds, answer=None):
    """실행 기록 하나 → 답 하나."""
    stopped, result = trace.get('stopped') or {}, trace.get('result') or {}
    answer = answer if answer is not None else result.get('values')
    done = stopped.get('reason') == 'answered' and isinstance(answer, dict)
    totals = trace.get('totals') or {}
    out = {'incident': number, 'status': '답함' if done else '끝내지 못함', 'answer': answer or {}, 'work': work_of(answer or {}), 'seconds': seconds,
           'tokens': {'input': totals.get('input_tokens'), 'output': totals.get('output_tokens')}, 'model_calls': totals.get('model_calls'), 'trace': f'output/trace/{trace["run"]}.json'}
    problems = result.get('problems') or []
    return out | ({'why': stopped.get('text') or '답을 읽지 못함'} if not done else {}) | ({'problems': problems} if problems else {})


def job(number, message, title, command):
    return {'id': str(number), 'kind': 'incident', 'title': title, 'source': '맡긴 글', 'fields': {'incident': number}, 'message': message, 'command': command,
            'run_name': f'{nights.name()}--{"alone" if number == 0 else f"incident-{number}"}'}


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
    trace_file = A.ROOT / 'output/trace' / f'{nights.name()}--incident-{number}.json'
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
        got = {'incident': number, 'status': '끝내지 못함', 'answer': {}, 'work': [], 'seconds': seconds, 'why': last[0], 'tokens': {'input': None, 'output': None}, 'trace': None}
    A.say(f'  사건 {number} — {got["status"]} · {seconds}초' + (f' · {got["why"]}' if got['status'] != '답함' else ''))
    return got


def save(name, value):
    p = nights.out(name)
    p.write_text(A.hide(json.dumps(value, ensure_ascii=False, indent=1)) + '\n', encoding='utf-8', newline='\n')
    A.say(f'모은 답: {p.relative_to(A.ROOT).as_posix()}')


def sign(incident):
    """사건을 알아보는 표 — 경보 번호는 새 경보가 끼면 밀리므로 설비 · 시각 · 이름으로 견준다."""
    return [f'{r["asset"]} {r["time"]} {r["pattern"]}' for r in incident['rows']]


def carried(incidents, answers):
    """경보가 그대로인 사건의 앞 답을 새 사건 번호로 옮긴다 — 되물을 때 이을 실행 기록도 함께 옮긴다."""
    old = {tuple(a.get('경보') or ()): a for a in answers if a['status'] == '답함' and a.get('trace') and (A.ROOT / a['trace']).is_file()}
    pairs = [(i, old[tuple(sign(i))]) for i in incidents if tuple(sign(i)) in old]
    texts = [(A.ROOT / a['trace']).read_text(encoding='utf-8') for _, a in pairs]          # 번호가 서로 밀릴 수 있어 다 읽은 뒤에 쓴다
    out = []
    for (i, a), text in zip(pairs, texts):
        trace = f'output/trace/{nights.name()}--incident-{i["incident"]}.json'
        (A.ROOT / trace).write_text(text, encoding='utf-8', newline='\n')
        out.append(a | {'incident': i['incident'], 'trace': trace})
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
    show()
    return 0 if all(a['status'] == '답함' for a in answers if a['incident'] in {*picked, *(k['incident'] for k in kept)}) else 1


def show():
    """나온 답을 화면으로 — 한꺼번에 맡긴 답이 있으면 나란히 둔다."""
    from app.ui import night_page
    sets = [json.loads(nights.out(n).read_text(encoding='utf-8')) for n in ('alone.json', 'answers.json') if nights.out(n).is_file()]
    A.say(f'나란히 보기: {night_page.answers(sets, load_incidents()).relative_to(A.ROOT).as_posix()}')


def each(args):
    """경보를 한 건씩 차례로 앞 회차까지의 에이전트에게 맡긴다 — 추천안이 경보마다 한 장씩 나온다."""
    rows = nights.alarms()
    picked = [r for r in rows if not args.targets or r['alarm_id'] in args.targets]
    if not picked:
        raise A.Stop('그 번호의 경보가 없습니다.')
    A.choose_agent('alarm_agent')
    jobs = [{'id': r['alarm_id'], 'kind': 'alarm', 'title': f'경보 {r["alarm_id"]} — {r["time"][11:16]} {r["asset"]}', 'source': '경보 목록', 'fields': {'alarm': r['alarm_id']}, 'command': 'each',
             'message': '경보 한 건입니다.\n' + '\n'.join(f'- {k}: {r[k]}' for k in ('asset', 'time', 'pattern', 'message')), 'run_name': f'{nights.name()}--alarm-{r["alarm_id"]}'} for r in picked]
    return A.run_jobs(jobs, args)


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
    A.load_settings = lambda: min(A.MAX_TURNS_LIMIT, load() * len(incidents))      # 걸음과 답 길이의 한도는 사건 수만큼 넉넉히 준다 — 한도가 아니라 맡기는 방법을 견준다
    A.MAX_TOKENS = min(64000, length * len(incidents))
    begin = time.perf_counter()
    try:
        code = A.run_jobs([job(0, message, f'사건 {len(incidents)}개 한꺼번에', 'alone')], args)
    finally:
        A.load_settings, A.MAX_TOKENS = load, length
    trace = json.loads((A.ROOT / 'output/trace' / f'{nights.name()}--alone.json').read_text(encoding='utf-8'))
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
    show()
    A.say(f'{seconds}초 · 사건 {sum(a["status"] == "답함" for a in answers)}개에 답함')
    return code
