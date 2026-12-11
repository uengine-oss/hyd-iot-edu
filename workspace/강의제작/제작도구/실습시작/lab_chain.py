"""에이전트 잇기 — 만드는 에이전트(작성자)가 사람 승인 대기에 올리려는 초안을, 사람에게 가기 전에 검사 스크립트과 검토자 에이전트가 먼저 대 보고,
짚은 자리를 작성자에게 돌려 고치게 하는 배관(미리 만들어 둔 코드, 고치지 않는다). 파이썬 3.13 이상 표준 라이브러리만 쓴다.
작성자와 검토자, 두 에이전트가 한 일을 나눠 맡는 짜임이다. 사람 승인 배관(app/utils/approval.py)이 함께 있어야 돈다.

설정 — 작성자 에이전트 설정 파일(app/features/agent.json)의 "chain":
    "chain": {
        "checker": "<랩 폴더 기준 .py>",       (있으면) 초안을 코드로 대 보는 검사 스크립트
        "reviewer": "<에이전트 이름>",          (있으면) 초안을 원문과 대 보는 검토자 에이전트 — run.py가 아는 에이전트 이름(예: reviewer)
        "findings": "<칸 이름>",               검토자 결과(결과의 형식)에서 짚은 자리가 든 칸의 이름 — reviewer가 있으면 꼭
        "rounds": 2                            검사 · 검토를 몇 번까지 돌리나(1~3). 짚은 자리가 남아도 이 횟수가 되면 멈춘다
    }
    checker · reviewer 가운데 하나는 있어야 한다. 이 설정이 있으면 작성자에게 일을 맡기는 명령(ask)이 아래 차례로 돈다.

차례
    1. 작성자가 맡은 일을 한다. 사람 승인이 필요한 도구(needs_approval)를 부른 것이 초안이다 — 이때는 승인 대기에 올리지 않고 모아 둔다.
    2. 검사 스크립트: python <checker> '<초안 목록 JSON>'으로 돌린다(랩 폴더에서, 60초 안). 초안 목록은 [{"초안": 1, "도구": "<이름>", "값": {…}}, …].
       스크립트는 짚은 자리 목록을 JSON으로 표준 출력에 쓴다 — [{"초안": <번호>, …}, …](번호 밖의 이름은 스크립트가 정한다), 짚을 것이 없으면 [].
       끝 코드가 0이 아니거나 출력이 JSON 목록이 아니면 그 까닭으로 멈춘다.
    3. 검토자: 맡은 일과 초안 목록을 글로 받아 돈다. 결과의 "findings" 칸이 짚은 자리다 — 목록이면 항목 하나가 짚은 자리 하나(항목에 「초안」 번호가 있으면
       그 초안에 붙는다), 빈 목록 · 「짚을 것 없음」 · 「없음」이면 짚을 것이 없다. 그 칸을 읽지 못하면 더 돌지 않고 그렇다고 남긴다.
       검토자의 도구에 작성자의 승인이 필요한 도구가 있으면 돌리지 않고 멈춘다 — 검토자는 읽기만 한다.
    4. 짚은 자리가 있고 rounds에 닿지 않았으면, 작성자에게 맡은 일 · 앞 초안 · 짚은 자리를 글로 주어 초안을 일 하나에 하나씩 모두 다시 올리게 하고
       (새로 올린 초안이 앞 초안을 모두 대신한다 — 짚인 초안은 고친 판만) 2로 간다.
    5. 짚을 것이 없거나 rounds에 닿으면 멈추고, 마지막 초안을 승인 대기에 올린다 — 초안마다 남은 짚은 자리 · 고친 곳(앞 초안과 달라진 칸) · 함께 보일 것.
       검토자가 짚을 것 없다고 해도 사람 승인은 그대로 거친다.

쓰는 파일
    output/trace/<실행 이름>.json · <실행 이름>--review-<n>.json · <실행 이름>--fix-<n>.json   걸음마다의 실행 기록(작성자 · 검토자 · 작성자 고침)
    output/chain/<실행 이름>.json   잇기 기록 — 차례마다 초안 · 짚은 자리(어디서) · 고친 곳 · 멈춘 까닭
    output/result.html              결과 화면 — 이 잇기의 실행 기록을 차례대로 나란히
다른 배관이 쓰는 자리: cycle(일, args, submit=False) — 채점(app/utils/evaluate.py)이 승인 대기에 올리지 않고 마지막 초안만 받는다.
"""
from contextlib import contextmanager
from copy import copy
from datetime import datetime
import json
import re
import subprocess
import sys

from app.utils import approval
from app.utils import lab_agent as A

SETTINGS_KEYS = ('chain',)
RECORDS = 'output/chain'
KEYS = ('checker', 'reviewer', 'findings', 'rounds')
ROUNDS_LIMIT = 3
CHECK_TIMEOUT_S = 60
NOTHING = ('짚을 것 없음', '짚을것없음', '없음', '')


def read_chain(settings=None):
    """지금 고른 에이전트 설정의 chain — 없으면 None. 꼴이 틀리면 그 자리를 대며 멈춘다."""
    value = (settings if settings is not None else A.read_settings()).get('chain')
    if value is None:
        return None
    where = A.FILES['settings']
    if not isinstance(value, dict):
        raise A.Stop(f'{where}의 chain은 {{"checker": …, "reviewer": …, "findings": …, "rounds": 2}} 꼴이어야 합니다.')
    unknown = [k for k in value if k not in KEYS and not k.startswith('_')]
    if unknown:
        raise A.Stop(f'{where} chain의 {", ".join(unknown)} — 읽지 않는 이름입니다(읽는 이름: {" · ".join(KEYS)}).')
    if not value.get('checker') and not value.get('reviewer'):
        raise A.Stop(f'{where} chain — checker(검사 스크립트)와 reviewer(검토자 에이전트) 가운데 하나는 적습니다.')
    checker = value.get('checker')
    if checker is not None:
        if not (isinstance(checker, str) and checker.endswith('.py')):
            raise A.Stop(f'{where} chain.checker는 랩 폴더 기준 .py 파일 자리입니다(예: "app/features/skills/<스킬>/scripts/<스크립트>.py").')
        if not (A.ROOT / checker).is_file():
            raise A.Stop(f'{where} chain.checker {checker} — 그 파일이 없습니다.')
    reviewer = value.get('reviewer')
    if reviewer is not None:
        if reviewer not in A.AGENTS:
            raise A.Stop(f'{where} chain.reviewer {reviewer!r} — 이 랩에 없는 에이전트입니다. 있는 에이전트: {", ".join(A.AGENTS) or "없음"}.')
        if not (isinstance(value.get('findings'), str) and value['findings'].strip()):
            raise A.Stop(f'{where} chain.findings — 검토자 결과에서 짚은 자리가 든 칸의 이름을 적습니다(검토자 결과의 형식에 있는 이름).')
    rounds = value.get('rounds', 1)
    if not isinstance(rounds, int) or isinstance(rounds, bool) or not 1 <= rounds <= ROUNDS_LIMIT:
        raise A.Stop(f'{where} chain.rounds는 1부터 {ROUNDS_LIMIT}까지의 정수입니다(지금 {rounds!r}).')
    return value | {'rounds': rounds}


# ───────────── 에이전트 하나를 한 번 ─────────────
def run_one(job, args, command):
    """에이전트 하나에게 일 하나를 맡긴다(lab_agent.run_jobs의 한 칸과 같다 — 실행 기록을 쓰고, 결과의 형식을 채운다) → (실행 기록, setup, conf).
    command = 이 답 기록을 받은 명령(키 없는 학생이 다시 칠 명령 — 잇기 · 채점은 처음 친 명령 하나로 다시 보인다)."""
    setup, _, conf, who = A.begin(args)
    conf['command'] = command
    A.say(job['title'] + (f' — {A.AGENT_LABEL or A.AGENT + " 에이전트"}' if A.AGENT else '') + f' — {who} · 도구 {len(setup["specs"])}개'
          + f' · 걸음 한도 {setup["max_turns"]}')
    try:
        trace = A.run_agent(job, setup, conf)
    except A.Stop as stop:
        if stop.trace is not None:
            A.write_json(A.ROOT / 'output/trace' / f'{job["run_name"]}.json', stop.trace)
        raise
    A.fill_result(trace)
    A.show_end(trace)
    A.write_json(A.ROOT / 'output/trace' / f'{job["run_name"]}.json', trace)
    return trace, setup, conf


@contextmanager
def as_agent(name, args):
    """잠깐 다른 에이전트로 — 지금 에이전트의 이은 서버를 끄고, 그 에이전트의 설정으로 확장을 다시 띄운다. 끝나면 되돌린다.
    그 에이전트는 이번 명령의 --without · --without-server 없이 제 설정대로 돈다."""
    saved = (dict(A.FILES), A.AGENT, A.AGENT_LABEL, A.OWN_TOOLS_OPTIONAL)
    A.ext_call('finish')
    clean = copy(args)
    clean.without, clean.without_server = [], []
    try:
        A.choose_agent(name)
        A.ext_call('start', clean, name)
        try:
            yield clean
        finally:
            A.ext_call('finish')
    finally:
        A.FILES.clear()
        A.FILES.update(saved[0])
        A.AGENT, A.AGENT_LABEL, A.OWN_TOOLS_OPTIONAL = saved[1:]
        A.ext_call('start', args, A.AGENT)


# ───────────── 초안 글 · 짚은 자리 ─────────────
def drafts_text(drafts):
    return '\n'.join(f'초안 {i} — {d["tool"]}: {json.dumps(d["arguments"], ensure_ascii=False)}' for i, d in enumerate(drafts, 1))


def finding_text(f):
    rest = {k: v for k, v in f.items() if k != 'by'}
    return f'- ({f.get("by", "")}) ' + json.dumps(rest, ensure_ascii=False)


def review_message(task, drafts):
    return (f'작성자 에이전트가 맡은 일:\n{task}\n\n'
            f'작성자가 사람 승인 대기에 올리려는 초안 {len(drafts)}건입니다. 초안마다 번호 · 부르려는 도구 · 넣은 값입니다.\n{drafts_text(drafts)}')


def fix_message(task, drafts, found):
    return (f'{task}\n\n'
            f'앞에서 올린 초안 {len(drafts)}건을 사람에게 가기 전에 대 본 결과, 짚인 자리가 있습니다. 짚인 자리를 보고 초안을 고쳐, 사람 승인 대기에 올릴 초안을 '
            '모두 다시 올린다 — 이번에 올린 초안이 앞 초안을 모두 대신하고, 일 하나에 초안 하나다. 짚인 초안은 고친 판 하나만 올리고(고치기 전 판은 올리지 않는다), '
            '짚이지 않은 초안은 그대로 한 번 다시 올리고, 걸지 않기로 한 초안은 올리지 않는다. 짚인 자리가 맞지 않다고 보면 그 초안은 고치지 않은 채 한 번 올리고 '
            '까닭을 마지막 답에 적는다.\n\n'
            f'앞 초안:\n{drafts_text(drafts)}\n\n짚인 자리:\n' + '\n'.join(finding_text(f) for f in found))


def numbered(item):
    """짚은 자리 하나 — 「초안」을 번호(정수)로 맞춘다(「초안 2」 · "2"도 읽는다). 글 하나면 {"짚은 것": 글}."""
    if not isinstance(item, dict):
        item = {'짚은 것': item}
    item = dict(item)
    raw = item.get('초안')
    if raw is not None and not isinstance(raw, int):
        m = re.search(r'\d+', str(raw))
        item['초안'] = int(m.group()) if m else raw
    return item


def run_checker(relative, drafts):
    """검사 스크립트을 초안 목록으로 돌린다 → 짚은 자리 목록. 실패하면 멈춘다(조용히 넘기지 않는다)."""
    items = [{'초안': i, '도구': d['tool'], '값': d['arguments']} for i, d in enumerate(drafts, 1)]
    command = [sys.executable, '-X', 'utf8', str(A.ROOT / relative), json.dumps(items, ensure_ascii=False)]
    try:
        done = subprocess.run(command, cwd=A.ROOT, capture_output=True, timeout=CHECK_TIMEOUT_S, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        raise A.Stop(f'검사 스크립트 {relative}가 {CHECK_TIMEOUT_S}초 안에 끝나지 않아 멈췄습니다.')
    out = done.stdout.decode('utf-8', 'replace').strip()
    err = done.stderr.decode('utf-8', 'replace').strip()
    if done.returncode:
        raise A.Stop(f'검사 스크립트 {relative}가 끝 코드 {done.returncode}로 끝났습니다 — 초안을 승인 대기에 올리지 않았습니다.\n{A.hide(err[-1500:] or out[-800:])}')
    try:
        value = json.loads(out)
    except ValueError:
        raise A.Stop(f'검사 스크립트 {relative}의 출력이 JSON이 아닙니다(짚은 자리 목록 [ … ]을 표준 출력에 씁니다) — 「{A.hide(out[:300])}」')
    if not isinstance(value, list):
        raise A.Stop(f'검사 스크립트 {relative}의 출력은 짚은 자리의 목록([ … ])이어야 합니다(받은 것: {type(value).__name__}).')
    return [numbered(x) | {'by': '검사 스크립트'} for x in value]


def reviewer_findings(trace, key):
    """검토자 결과의 그 칸 → (짚은 자리 목록, 읽지 못했으면 그 까닭)."""
    values = (trace.get('result') or {}).get('values')
    if not isinstance(values, dict):
        try:
            values = json.loads(A.unfence(trace.get('final_answer') or ''))
        except ValueError:
            values = None
    if not isinstance(values, dict) or key not in values:
        return [], f'검토자의 마지막 답에서 「{key}」 칸을 읽지 못했습니다 — 검토가 끝나지 않은 초안입니다. 사람이 원문과 직접 대 봅니다.'
    v = values[key]
    if v is None or (isinstance(v, str) and re.sub(r'\s', '', v).strip('.') in [re.sub(r'\s', '', x) for x in NOTHING]):
        return [], None
    if isinstance(v, str):
        return [{'짚은 것': v, 'by': '검토자'}], None
    if isinstance(v, list):
        return [numbered(x) | {'by': '검토자'} for x in v], None
    return [numbered(v) | {'by': '검토자'}], None


# ───────────── 고친 곳 ─────────────
def same_fields(a, b):
    return sum(1 for k in set(a) | set(b) if a.get(k) == b.get(k) and not approval.blank(a.get(k)))


def pair_up(old, new):
    """앞 초안과 새 초안을 짝짓는다(같은 칸이 가장 많은 짝부터) → {새 번호: 앞 번호}."""
    pairs, used_old, used_new = {}, set(), set()
    scored = sorted(((same_fields(o['arguments'], n['arguments']), j, i) for i, o in enumerate(old) for j, n in enumerate(new)), reverse=True)
    for score, j, i in scored:
        if score >= 1 and i not in used_old and j not in used_new:
            pairs[j] = i
            used_old.add(i)
            used_new.add(j)
    return pairs


# ───────────── 잇기 한 번 ─────────────
def cycle(job, args, submit=True):
    """작성자 → 검사 · 검토 → (고침 → 검사 · 검토) … → 멈춤 → (submit이면) 승인 대기. → (마지막 초안, 실행 기록 목록, 잇기 기록, 작성자 setup · conf)."""
    gate = approval.gate_of()
    if gate is None:
        raise A.Stop('잇기는 사람 승인 배관(app/utils/approval.py)과 함께 돕니다 — run.py가 approval.around(…)를 넘겨야 합니다.')
    spec = read_chain()
    command = job['command']
    traces = []
    record = {'run': job['run_name'], 'task': job['message'], 'started_at': datetime.now().astimezone().isoformat(timespec='seconds'),
              'chain': spec, 'rounds': []}
    with gate.hold() as held:
        trace, setup, conf = run_one(job, args, command)
    traces.append(trace)
    need = list(gate.settings.get('needs_approval', []))
    drafts = list(held)
    lineage = [[] for _ in drafts]                   # 초안마다 지금까지 고친 곳
    round_no, found, stopped = 0, [], None
    while True:
        round_no += 1
        if not drafts:
            stopped = '초안 없음 — 작성자가 사람 승인이 필요한 도구를 부르지 않았습니다'
            break
        found, broken = [], None
        if spec.get('checker'):
            A.say(f'검사 {round_no}번째 — 검사 스크립트 {spec["checker"]}(초안 {len(drafts)}건)')
            got = run_checker(spec['checker'], drafts)
            A.say(f'  짚은 자리 {len(got)}곳' if got else '  짚을 것 없음')
            found += got
        if spec.get('reviewer'):
            rjob = {'id': job['id'], 'kind': 'review', 'source': '잇기', 'fields': {'task': job['message']}, 'message': review_message(job['message'], drafts),
                    'title': f'검토 {round_no}번째 「{approval.short(job["message"], 30)}」', 'run_name': f'{job["run_name"]}--review-{round_no}'}
            with as_agent(spec['reviewer'], args) as clean:
                names = [s['function']['name'] for s in A.prepare([])['specs']]
                writing = [n for n in names if n in need]
                if writing:
                    raise A.Stop(f'검토자 에이전트({spec["reviewer"]})에게 {", ".join(writing)} 도구가 있습니다 — 검토자는 읽기만 합니다. '
                                 f'검토자 설정({A.FILES["settings"]})의 서버 허용 목록에서 뺍니다.')
                rtrace, _, _ = run_one(rjob, clean, command)
            traces.append(rtrace)
            got, broken = reviewer_findings(rtrace, spec['findings'])
            A.say(f'  검토자가 짚은 자리 {len(got)}곳' if got else ('  ' + broken if broken else '  검토자 — 짚을 것 없음'))
            found += got
        record['rounds'].append({'round': round_no, 'drafts': [d['arguments'] for d in drafts], 'findings': found,
                                 'traces': [t['run'] for t in traces[-(2 if spec.get('reviewer') else 1):]], 'review_unread': broken})
        if broken:                                   # 검토가 끝나지 않았다 — 짚을 것이 없다고 보지 않고, 그렇다는 것을 남은 짚은 자리으로 사람에게 올린다
            found.append({'by': '검토자', '짚은 것': broken})
            stopped = '검토자의 답을 읽지 못해 멈춤 — 남은 짚은 자리과 함께 올림'
            break
        if not found:
            stopped = '짚을 것 없음'
            break
        if round_no >= spec['rounds']:
            stopped = f'정한 횟수({spec["rounds"]}번)에 닿음 — 남은 짚은 자리과 함께 올림'
            break
        fjob = {'id': job['id'], 'kind': job.get('kind', 'ask'), 'source': job['source'], 'fields': job['fields'], 'message': fix_message(job['message'], drafts, found),
                'title': f'고침 {round_no}번째 「{approval.short(job["message"], 30)}」', 'run_name': f'{job["run_name"]}--fix-{round_no}'}
        if job.get('expected') is not None:
            fjob['expected'] = job['expected']
        with gate.hold() as held:
            ftrace, setup, conf = run_one(fjob, args, command)
        traces.append(ftrace)
        new = list(held)
        pairs = pair_up(drafts, new)
        lineage = [(lineage[pairs[j]] if j in pairs else []) + (
            [{'칸': k, '고치기 전': drafts[pairs[j]]['arguments'].get(k), '고친 뒤': n['arguments'].get(k), 'round': round_no}
             for k in dict.fromkeys(list(drafts[pairs[j]]['arguments']) + list(n['arguments']))
             if drafts[pairs[j]]['arguments'].get(k) != n['arguments'].get(k)] if j in pairs else
            [{'칸': '(새 초안)', '고치기 전': None, '고친 뒤': approval.draft_text(n['arguments']), 'round': round_no}]) for j, n in enumerate(new)]
        record['rounds'][-1]['dropped'] = [drafts[i]['arguments'] for i in range(len(drafts)) if i not in pairs.values()]
        drafts = new
    record |= {'stopped': stopped, 'final': [d['arguments'] for d in drafts]}
    seen = {}                                        # 이 잇기에서 도구가 돌려준 원문 모두 — 고침 차례의 작성자가 기록을 다시 읽지 않아도 근거 줄을 찾는다
    for t in traces:
        for s in t.get('steps', []):
            for r in s.get('tool_runs', []):
                if r.get('status') == 'ok':
                    approval.originals_in(r.get('result'), seen)
    for d in drafts:                                 # 승인 대기의 맥락은 처음 맡긴 일과 이 잇기의 실행 이름(고침 차례의 글이 아니라)
        d['context'] = dict(d.get('context') or {}) | {'task': job['message'], 'chain': True}      # 실행 이름 · 걸음은 그 초안을 부른 실행(첫 작성자 또는 고침)의 것 그대로
        merged = {f: dict(lines) for f, lines in seen.items()}
        for f, lines in (d.get('originals') or {}).items():
            merged.setdefault(f, {}).update(lines)
        d['originals'] = merged
    A.write_json(A.ROOT / RECORDS / f'{job["run_name"]}.json', record)
    extra = [{'stopped': stopped, 'rounds': round_no, 'record': f'{RECORDS}/{job["run_name"]}.json',
              'remaining': [f for f in found if f.get('초안') in (i, None) or not isinstance(f.get('초안'), int)],
              'changes': lineage[i - 1]} for i in range(1, len(drafts) + 1)]
    A.say(f'잇기 끝 — {stopped} · 검사 · 검토 {round_no}번 · 마지막 초안 {len(drafts)}건')
    if submit and drafts:
        numbers = gate.submit(drafts, extra)
        record['pending'] = numbers
        A.write_json(A.ROOT / RECORDS / f'{job["run_name"]}.json', record)
    return drafts, traces, record, setup, conf


def run(job, args):
    """run.py의 ask가 부른다 — 작성자 설정에 chain이 있으면 잇기로, 없으면 그대로(lab_agent.run_jobs) 돈다. 돌려주는 값은 종료 코드."""
    if read_chain() is None:
        return A.run_jobs([job], args)
    no_open, args.no_open = args.no_open, True
    try:
        drafts, traces, record, setup, conf = cycle(job, args, submit=True)
    except A.Stop as stop:
        A.say(stop.message)
        return stop.code
    finally:
        args.no_open = no_open
    A.write_page(traces, setup, conf, {}, [], args)
    A.say(f'잇기 기록: {RECORDS}/{job["run_name"]}.json')
    return 0
