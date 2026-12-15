"""채점 — 같은 과제를 정한 횟수만큼 에이전트에게 맡겨, 사람 승인 앞에서 멈춘 초안을 답안지와 대 보고 과제마다 몇 번 맞았는지 · 걸린 시간 ·
LLM을 부른 횟수를 재는 코드(미리 만들어 둔 것, 고치지 않는다). 파이썬 3.13 이상 표준 라이브러리만 쓴다.
채점은 초안까지만 본다 — 승인 대기에 올리지 않고, 아무것도 실행 · 등록하지 않는다(사람 승인 코드가 초안을 모아 둘 뿐이다). 작성자 설정에 잇기(chain)가
있으면 잇기를 거친 마지막 초안을 본다.

run.py가 넘긴다(답안지의 자리와, 그 답안지에서 읽을 열 이름 · 값은 run.py가 정한다):
    evaluate.Eval(sheet='app/features/<답안지>.csv', task='<맡길 글 열>', decide=('<초안 열>', '<나와야 함 값>', '<나오지 않아야 함 값>'), fill='<사람이 채울 칸 표시>')

    python run.py eval                       답안지의 과제(첫 열의 값)마다 정한 횟수(기본 3번)씩 돌려 채점한다
    python run.py eval <과제> … --repeats 5   그 과제만, 그 횟수만큼(1~10)

답안지(CSV, # 줄은 건너뛴다) — 한 줄이 한 과제의 한 일이다.
    첫 열            과제(같은 과제의 줄은 같은 값)
    맡길 글 열        그 과제를 에이전트에게 맡길 글(같은 과제의 줄은 같은 글) — 「이 일이 오면」
    초안 열           그 줄이 초안으로 나와야 하는지(나와야 함 값 · 나오지 않아야 함 값 둘 가운데 하나). 다른 값이면 그 줄을 대며 멈춘다
    초안의 칸 이름 열   승인이 필요한 도구의 넣을 값 이름과 같은 이름의 열 — 나와야 할 초안의 그 칸 값. 빈 칸은 대 보지 않고, 사람이 채울 칸 표시면
                     초안의 그 칸이 비어 있어야 맞다. 그 밖의 열(할 일 · 까닭 같은)은 사람이 읽는 몫이라 대 보지 않는다.
칸을 견주는 법(값의 꼴로 가른다)
    「파일:줄」이 든 값      초안의 「파일:줄」 묶음이 답안지 묶음 안에 들어야 같다(답안지에 둘이면 초안은 그 가운데 하나 · 둘)
    수                      수로 같아야 같다
    띄어 쓴 데가 없는 값     (날짜 · 코드 · 이름 같은) 앞뒤 공백 · 대소문자만 빼고 글자가 같아야 같다
    띄어 쓴 글              띄어쓰기 · 문장 부호를 뺀 뒤 초안이 답안지 글을 품어야 같다(덧붙인 말은 괜찮고, 줄여 쓴 글은 다르다)
한 번이 「맞음」이려면: 나와야 할 줄마다 그 줄과 맞는 초안이 하나씩 있고(빠진 초안 없음), 대 본 칸이 모두 같고, 남는 초안이 없어야 한다.
    초안과 줄은 같은 칸이 가장 많은 짝부터 맺는다(대 보는 칸의 절반 넘게 같아야 짝이다). 짝이 없는 초안은 나오지 않아야 할 초안이고, 다른 초안과 같은 일로
    보이면(승인 대기의 「같은 일로 보이는 초안」과 같은 잣대) 그 초안 번호를, 나오지 않아야 할 줄의 글과 같으면 그 줄의 까닭을 함께 보인다.
    맞음이어도 어느 초안이 어느 줄과 짝지어졌는지를 보인다.

쓰는 파일
    output/eval/<때>.json     채점 한 번 — 그때의 설정(승인이 필요한 도구 · 잇기) · 과제마다 회차별 초안 · 짝 · 맞음 여부 · 다른 곳 · 걸린 초 · LLM 부른 횟수 · 실행 기록 이름
    output/eval.html          채점 화면 — 지금까지의 채점을 나란히(왼쪽이 먼저 한 것). 붙이기 전 · 뒤를 같은 답안지로 견준다
    output/trace/eval-<때>-<과제>-<n>[…].json   회차마다의 실행 기록(채점마다 따로 남는다)
키 없이 다시 보이면 같은 요청의 답 기록이 하나뿐이라 회차마다 같은 답이 나온다 — 화면에 그렇다고 적는다(그때의 숫자는 녹화 때 채점 기록에서 본다).
"""
from datetime import datetime
import html
import json
import re
import time

from app.utils import approval
from app.utils import chain as C
from app.utils import lab_agent as A

FOLDER = 'output/eval'
PAGE = 'output/eval.html'
REPEATS_LIMIT = 10
REF = re.compile(r'([^\s:·,;()「」]+\.[A-Za-z0-9]+):(\d+)')
DROP = re.compile(r'[\s()\[\]「」『』"\'.,·:;~\-_/]+')
UNSET = ('미정', '모름', '없음', '-', '?')       # 답안지에 적힌 이 값은 「사람이 채울 칸」 표시가 아니다 — 빈 초안과 어긋나면 그 뜻을 알린다


def norm(v):
    return DROP.sub('', '' if v is None else str(v)).lower()


def number(v):
    try:
        return float(str(v).strip())
    except ValueError:
        return None


def same(expected, got, fill):
    """답안지 칸 하나와 초안 칸 하나가 같은가(머리 설명의 규칙). 답안지 칸이 비었으면 None(대 보지 않음)."""
    expected = '' if expected is None else str(expected).strip()
    if not expected:
        return None
    if expected == fill:
        return approval.blank(got)
    if approval.blank(got):
        return False
    refs = set(REF.findall(expected))
    if refs:
        mine = set(REF.findall(str(got)))
        return bool(mine) and mine <= refs
    a, b = number(expected), number(got)
    if a is not None and b is not None:
        return abs(a - b) < 1e-9
    if ' ' not in expected:
        return ''.join(expected.split()).lower() == ''.join(str(got).split()).lower()
    return norm(expected) in norm(got)


def grade(drafts, rows, fields, decide, fill, skip=()):
    """초안들 ↔ 과제의 답안지 줄들 → {'matched', 'pairs', 'missing', 'extra', 'wrong', 'problems', 'notes'}."""
    column, yes, _ = decide
    skip = (column, *skip)                           # 줄 이름 · 까닭을 고를 때 뺄 열(초안 열 · 맡길 글)
    want = [r for r in rows if r[column].strip() == yes]
    dont = [r for r in rows if r not in want]
    compared = [f for f in fields if any((r.get(f) or '').strip() for r in want)] or fields
    need = max(1, len(compared) // 2 + 1) if len(compared) > 1 else 1

    def score(d, r):
        return sum(1 for f in compared if same(r.get(f), d['arguments'].get(f), fill))

    pairs, used_d, used_r = [], set(), set()
    for s, i, j in sorted(((score(d, r), i, j) for i, d in enumerate(drafts) for j, r in enumerate(want)), reverse=True):
        if s >= need and i not in used_d and j not in used_r:
            pairs.append((i, j))
            used_d.add(i)
            used_r.add(j)
    wrong, problems, notes, shown = [], [], [], []
    for i, j in sorted(pairs, key=lambda p: p[1]):
        r, d = want[j], drafts[i]
        shown.append({'초안': i + 1, '줄': label(r, skip)})
        bad = [(f, r.get(f), d['arguments'].get(f)) for f in compared if same(r.get(f), d['arguments'].get(f), fill) is False]
        if bad:
            wrong.append({'초안': i + 1, '줄': r, '다른 칸': [{'칸': f, '답안지': e, '초안': g} for f, e, g in bad]})
            problems.append(f'초안 {i + 1}(「{label(r, skip)}」): ' + ' · '.join(f'{f} — 답안지 {e} · 초안 {"(빈 칸)" if approval.blank(g) else g}' for f, e, g in bad))
            notes += [f'답안지 {f}의 「{e}」는 값으로 견줍니다 — 사람이 채울 칸이면 「{fill}」로 적어야 빈 초안과 같다고 봅니다.'
                      for f, e, g in bad if str(e).strip() in UNSET and approval.blank(g)]
    missing = [want[j] for j in range(len(want)) if j not in used_r]
    for r in missing:
        problems.append('빠진 초안: ' + label(r, skip))
    extra = []
    for i, d in enumerate(drafts):
        if i in used_d:
            continue
        values = [v for v in d['arguments'].values() if not approval.blank(v)]
        why = next((r for r in dont for k, c in r.items() if k not in (*skip, first_key(r)) and c and len(norm(c)) >= 4
                    and any(same(c, v, fill) or same(v, c, fill) for v in values)), None)
        # 같은 일의 초안이 한 번 더 올라온 것이면 그렇다고 — 답안지 줄을 뒤지기 전에 어디서 생긴 초안인지가 먼저 보이게(승인 대기의 「같은 일로 보이는 초안」과 같은 잣대)
        twin = next((j + 1 for j, o in enumerate(drafts) if j != i and approval.alike(d['arguments'], o['arguments'])), None)
        extra.append({'초안': i + 1, '값': d['arguments'], '나오지 않아야 할 줄': why, '같은 일의 초안': twin})
        problems.append(f'나오지 않아야 할 초안 {i + 1}: {approval.draft_text(d["arguments"])}'
                        + (f' — 초안 {twin}{A.josa(twin, "과와")} 같은 일로 보입니다(같은 일이 한 번 더 올라옴)' if twin else '')
                        + (f' — 답안지 「{label(why, skip)}」: {why_text(why, skip)}' if why else ''))
    return {'matched': not (wrong or missing or extra), 'pairs': shown, 'missing': missing, 'extra': extra, 'wrong': wrong,
            'problems': problems, 'notes': list(dict.fromkeys(notes)), 'compared': compared}


def first_key(row):
    return next(iter(row))


def label(row, skip):
    """답안지 줄 하나를 사람이 알아볼 이름 — 과제 · 초안 열 · 맡길 글을 뺀 첫 글 칸(할 일 같은)."""
    values = [v for k, v in row.items() if k not in (*skip, first_key(row)) and v and len(v) < 60]
    return values[0] if values else first_key(row)


def why_text(row, skip):
    rest = [v for k, v in row.items() if k not in (*skip, first_key(row)) and v][1:]
    return ' · '.join(rest[-1:]) or '나오지 않아야 함'


class Eval:
    """확장 하나 — 채점 명령(eval). 답안지 자리와 열 이름 · 값은 run.py가 정한다(머리 설명)."""

    def __init__(self, sheet, task, decide, fill):
        self.sheet, self.task, self.decide, self.fill = sheet, task, tuple(decide), fill
        self.COMMANDS = {'eval': ('같은 과제를 정한 횟수만큼 돌려 초안을 답안지와 대 본다(등록하지 않음)', self.command_eval, 'args')}

    def add_arguments(self, parser):
        parser.add_argument('--repeats', type=int, default=3, metavar='횟수', help='eval: 과제마다 몇 번 돌리나(1~10, 기본 3)')

    def command_eval(self, args):
        """확장의 명령이라 lab_agent가 확장들의 start · finish를 거치지 않는다 — 에이전트를 돌리니 이은 서버를 스스로 잇고 끈다."""
        A.ext_call('start', args, A.AGENT)
        try:
            return self.evaluate(args)
        finally:
            A.ext_call('finish')

    def read_sheet(self, fields_of):
        """답안지 → (과제 열, {과제: (맡길 글, [줄])}, 대 볼 열). 읽을 수 없는 꼴이면 그 파일:줄을 대며 멈춘다."""
        column, yes, no = self.decide
        columns, rows = A.rows_of(self.sheet)
        if not columns:
            raise A.Stop(f'{self.sheet}에 답안지가 아직 없습니다 — 첫 열은 과제, 「{self.task}」 · 「{column}」 열과 초안의 칸 이름 열을 적습니다.')
        for name, what in ((self.task, '과제마다 에이전트에게 맡길 글'), (column, f'줄마다 초안으로 {yes} · {no}')):
            if name not in columns:
                raise A.Stop(f'{self.sheet}에 「{name}」 열이 없습니다(있는 열: {", ".join(columns)}) — {what}을 적는 열입니다.')
        fields = [c for c in columns if c in fields_of]
        if not fields:
            raise A.Stop(f'{self.sheet}에 초안의 칸과 같은 이름의 열이 없어 대 볼 것이 없습니다 — 답안지 열: {", ".join(columns)} · 초안의 칸: {", ".join(dict.fromkeys(fields_of))}.')
        key, tasks = columns[0], {}
        for line, r in rows:
            if r[column].strip() not in (yes, no):
                raise A.Stop(f'{self.sheet}:{line} — 「{column}」 칸의 「{r[column]}」을 읽지 못했습니다. {yes} · {no} 가운데 하나로 적습니다.')
            if not r.get(key):
                raise A.Stop(f'{self.sheet}:{line} — 첫 열(과제 {key})이 비어 있습니다.')
            message, kept = tasks.get(r[key], (None, []))
            text = (r.get(self.task) or '').strip()
            if not text:
                raise A.Stop(f'{self.sheet}:{line} — 「{self.task}」 칸이 비어 있습니다(과제 {r[key]}를 에이전트에게 맡길 글).')
            if message is not None and text != message:
                raise A.Stop(f'{self.sheet}:{line} — 과제 {r[key]}의 「{self.task}」가 앞 줄과 다릅니다(한 과제는 맡길 글 하나).')
            tasks[r[key]] = (text, kept + [r])
        return key, tasks, fields

    def evaluate(self, args):
        gate = approval.gate_of()
        if gate is None:
            raise A.Stop('채점은 사람 승인 코드(app/utils/approval.py)와 함께 돕니다 — 초안을 승인 앞에서 모아야 합니다.')
        if not 1 <= args.repeats <= REPEATS_LIMIT:
            raise A.Stop(f'--repeats는 1부터 {REPEATS_LIMIT}까지입니다(지금 {args.repeats}).')
        setup = A.prepare(args.without)
        need = gate.settings.get('needs_approval', [])
        if not need:
            raise A.Stop(f'{A.FILES["settings"]}에 needs_approval이 없어 승인 앞에서 멈출 초안이 없습니다 — 채점은 그 초안을 답안지와 대 봅니다.')
        props = [p for s in setup['all_specs'] if s['function']['name'] in need for p in s['function']['parameters'].get('properties', {})]
        key, tasks, fields = self.read_sheet(props)
        unknown = [t for t in args.targets if t not in tasks]
        if unknown:
            raise A.Stop(f'{", ".join(unknown)}{A.josa(unknown[-1], "은는")} 답안지({self.sheet})의 과제가 아닙니다. 과제: {", ".join(tasks) or "없음"}.')
        chosen = list(dict.fromkeys(args.targets)) or list(tasks)
        spec = C.read_chain()
        done = [r for r in approval.read_log() if r.get('결정') in ('승인', '고쳐서 승인')]
        notes = []
        if done:
            notes.append(f'결정 기록에 실제로 실행된 승인이 {len(done)}건 있습니다(번호 {", ".join(r["번호"] for r in done)}) — 채점은 지금 시스템의 상태를 읽으니, '
                         '답안지를 적을 때와 이미 걸린 일이 달라졌을 수 있습니다.')
            A.say(notes[-1])
        stamp = datetime.now().astimezone()
        tag = stamp.strftime('%Y%m%d-%H%M%S')
        config = {'needs_approval': need, 'chain': spec, 'agent': A.AGENT, 'sheet': self.sheet, 'fields': fields, 'repeats': args.repeats}
        out = {'at': stamp.isoformat(timespec='seconds'), 'config': config, 'notes': notes, 'tasks': {}}
        command = 'eval ' + ' '.join(chosen) + f' --repeats {args.repeats}'
        no_open, args.no_open = args.no_open, True
        answers = None
        try:
            for t in chosen:
                message, expected = tasks[t]
                runs = []
                for i in range(1, args.repeats + 1):
                    job = {'id': t, 'kind': 'eval', 'source': '채점', 'fields': {'task': t, 'repeat': i}, 'message': message,
                           'title': f'채점 {t} · {i}번째', 'run_name': f'eval-{tag}-{A.safe(t)}-{i}', 'command': command}
                    started = time.monotonic()
                    if spec:
                        drafts, traces, record, _, conf = C.cycle(job, args, submit=False)
                    else:
                        with gate.hold() as held:
                            trace, _, conf = C.run_one(job, args, command)
                        drafts, traces, record = list(held), [trace], None
                    answers = conf['answers']
                    seconds = round(time.monotonic() - started, 1)
                    result = grade(drafts, expected, fields, self.decide, self.fill, skip=(self.task,))
                    calls = sum(x['totals']['model_calls'] for x in traces)
                    runs.append({'repeat': i, 'matched': result['matched'], 'pairs': result['pairs'], 'problems': result['problems'], 'notes': result['notes'],
                                 'drafts': [d['arguments'] for d in drafts], 'seconds': seconds, 'model_calls': calls, 'traces': [x['run'] for x in traces],
                                 'chain': {'stopped': record['stopped'], 'rounds': len(record['rounds'])} if record else None})
                    A.say(f'  → {t} {i}번째: ' + ('맞음' if result['matched'] else '틀림 — ' + ' / '.join(result['problems'])) + f' · {seconds}초 · LLM {calls}번')
                    for n in result['notes']:
                        A.say('     ' + n)
                out['tasks'][t] = {'message': message, 'expected': expected, 'runs': runs}
        except A.Stop as stop:
            A.say(stop.message)
            out['stopped'] = stop.message
            out['answers'] = answers
            save(out, tag)
            return stop.code
        finally:
            args.no_open = no_open
        out['answers'] = answers
        save(out, tag)
        A.say('')
        A.say(f'채점 — {chain_label(spec)} · 과제마다 {args.repeats}번')
        for t, v in out['tasks'].items():
            ok = sum(r['matched'] for r in v['runs'])
            A.say(f'  {t}: {len(v["runs"])}번 가운데 {ok}번 맞음 · 평균 {avg(r["seconds"] for r in v["runs"])}초 · LLM 평균 {avg(r["model_calls"] for r in v["runs"])}번')
        if answers == 'kept':
            A.say('  키 없이 다시 보인 채점이라 실행마다 같은 답 기록이 나옵니다 — 실행 사이의 차이는 영상 속 채점 결과에서 봅니다.')
        A.say(f'채점 화면: {PAGE} · 기록: {FOLDER}/{tag}.json')
        return 0


def avg(values):
    values = list(values)
    return round(sum(values) / len(values), 1) if values else 0


def chain_label(spec):
    if not spec:
        return '잇기 없음'
    parts = (['검사 스크립트'] if spec.get('checker') else []) + ([f'검토자({spec["reviewer"]})'] if spec.get('reviewer') else [])
    return ' → '.join(parts) + f' · {spec["rounds"]}번까지'


def save(out, tag):
    A.write_json(A.ROOT / FOLDER / f'{tag}.json', out)
    write_page()


def e_(x):
    return html.escape(A.hide(x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)))


def write_page():
    from app.ui.theme import CSS, HEAD, TONE
    folder = A.ROOT / FOLDER
    done = [json.loads(p.read_text(encoding='utf-8')) for p in sorted(folder.glob('*.json'))] if folder.is_dir() else []
    tasks = list(dict.fromkeys(t for d in done for t in d['tasks']))
    head = '<tr><th>과제</th>' + ''.join(
        f'<th>{e_(d["at"][5:19].replace("T", " "))}<br><span class="note">{e_(chain_label(d["config"]["chain"]))}'
        + (' · 키 없이 다시 보임' if d.get('answers') == 'kept' else '') + '</span></th>' for d in done) + '</tr>'
    body = ''
    for t in tasks:
        cells = ''
        for d in done:
            v = d['tasks'].get(t)
            if not v:
                cells += '<td class="note">—</td>'
                continue
            ok, n = sum(r['matched'] for r in v['runs']), len(v['runs'])
            tone = 'ok' if ok == n else ('bad' if ok == 0 else 'warn')
            cells += (f'<td><span class="tag {tone}">{n}번 가운데 {ok}번 맞음</span><br><span class="meta">평균 {avg(r["seconds"] for r in v["runs"])}초 · '
                      f'LLM 평균 {avg(r["model_calls"] for r in v["runs"])}번</span></td>')
        body += f'<tr><td class="slot">{e_(t)}</td>{cells}</tr>'
    details = ''
    for d in reversed(done):
        inner = ''.join(f'<p class="note">{e_(n)}</p>' for n in d.get('notes', []))
        if d.get('stopped'):
            inner += f'<p class="problem">채점이 중간에 멈춤 — {e_(d["stopped"])}</p>'
        for t, v in d['tasks'].items():
            inner += f'<h3>{e_(t)}</h3><p class="meta">맡긴 글: {e_(v.get("message", ""))}</p>'
            for r in v['runs']:
                text = '맞음' if r['matched'] else '틀림'
                inner += (f'<div class="run"><p><span class="tag {"ok" if r["matched"] else "bad"}">{r["repeat"]}번째 — {text}</span> '
                          f'<span class="meta">{r["seconds"]}초 · LLM {r["model_calls"]}번' + (f' · 잇기 {e_(r["chain"]["stopped"])}' if r.get('chain') else '')
                          + f' · 실행 기록 {e_(", ".join("output/trace/" + x + ".json" for x in r["traces"]))}</span></p>'
                          + ''.join(f'<p class="problem">{e_(p)}</p>' for p in r['problems'])
                          + ''.join(f'<p class="note">{e_(n)}</p>' for n in r.get('notes', []))
                          + '<p class="label">마지막 초안</p>'
                          + (''.join(f'<p class="draft">초안 {i}: {e_(approval.draft_text(x))}'
                                     + ''.join(f' <span class="pair">↔ 답안지 「{e_(p["줄"])}」</span>' for p in r.get('pairs', []) if p['초안'] == i) + '</p>'
                                     for i, x in enumerate(r['drafts'], 1)) or '<p class="note">초안 없음</p>')
                          + '</div>')
        details += (f'<details><summary>{e_(d["at"][:19].replace("T", " "))} 채점 — {e_(chain_label(d["config"]["chain"]))} · 과제마다 {d["config"]["repeats"]}번'
                    f' · 대 본 칸 {e_(", ".join(d["config"]["fields"]))}</summary>{inner}</details>')
    kept = any(d.get('answers') == 'kept' for d in done)
    ink, bg = TONE['info']
    lead = (f'<div class="lead" style="color:{ink};background:{bg}">채점 {len(done)}번 — 같은 과제 · 같은 횟수로 나란히 견줘요'
            '<p>한 번이 맞음이려면 나와야 할 초안이 다 있고, 대 본 칸이 답안지와 같고, 나오지 않아야 할 초안이 없어야 해요. 채점은 초안까지만 보고 아무것도 등록하지 않아요.</p>'
            + ('<p>키 없이 다시 보인 채점은 실행마다 같은 답 기록이 나와, 실행 사이의 차이를 재지 못해요.</p>' if kept else '') + '</div>')
    css = ('td.slot{font-weight:700;white-space:nowrap} .meta{color:var(--ink2);font-size:14.5px} .note{color:var(--muted);font-size:14.5px}'
           '.problem{background:var(--bad-soft);color:var(--bad);border-radius:var(--radius-s);padding:6px 10px;margin:4px 0;font-weight:600;font-size:14.5px}'
           '.label{font-size:14.5px;font-weight:700;color:var(--ink2);margin:8px 0 2px} .draft{font-size:14.5px;line-height:1.6;color:var(--ink2);margin:2px 0}'
           '.pair{font-family:var(--font);color:var(--ok);font-weight:650}'
           '.run{border-left:3px solid var(--accent-soft);padding-left:14px;margin:10px 0} details{margin:10px 0} summary{cursor:pointer;font-weight:650}'
           '.grid{overflow:auto}')
    page = ('<!doctype html><html lang="ko"><head><meta charset="utf-8">' + HEAD + f'<title>채점 결과</title><style>{CSS}{css}</style></head><body><main>'
            f'<h1>채점 결과</h1><p class="sub">{e_(datetime.now().astimezone().strftime("%Y-%m-%d %H:%M"))} · {FOLDER}/</p>{lead}'
            f'<h2>과제마다 맞은 수</h2><div class="grid"><table><thead>{head}</thead><tbody>{body}</tbody></table></div>'
            f'<h2>실행마다 — 어디서 틀렸나</h2>{details}</main></body></html>')
    p = A.ROOT / PAGE
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(page, encoding='utf-8', newline='\n')
