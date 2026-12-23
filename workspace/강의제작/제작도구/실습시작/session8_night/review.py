"""보고서를 확인하는 코드의 틀 — 제공 파일, 고치지 않는다. 코드로 볼 것은 app/features/check_report.py가, 글을 읽고 볼 것은 검토자 에이전트(app/features/reviewer/)가 맡는다.

    python run.py review            확인하고, 짚인 곳이 있으면 종합 에이전트가 고쳐 쓰게 한 뒤 다시 확인한다(app/features/reviewer/agent.json의 rounds번까지)
    python run.py review --no-fix   확인만 하고 고치지 않는다 — 일부러 틀리게 쓴 보고서를 넣어 볼 때 쓴다

읽는 것은 output/nights/<밤>/report.json이다. 보고서의 줄은 「미룸 5-1」 · 「오늘 3-1」 · 「정할 것 1」 · 「이어지는 것 1」 · 「확인하지 못한 것 1」처럼 부른다(lines()).
app/features/check_report.py에는 check(report, facts)가 있어야 한다. 짚인 곳의 목록 [{"줄": "오늘 3-1", "무엇이": "…"}, …]을 돌려준다(없으면 []).
    report   report.json 그대로
    facts    {"경보": 그 밤 경보 목록, "사건": 사건 목록, "순서": order.json, "답": answers.json의 답 목록, "이미 등록된 요청": [{"설비", "정비", …}], "줄": {줄 이름: 그 줄의 글}, "검토자가 본 자료": [글, …]}
검토자 에이전트는 자료를 읽기만 한다. 보고서의 줄마다 하나씩 동시에 켜서 그 줄만 맡긴다 — 하나에게 보고서를 통째로 맡기면 읽을 것이 쌓여 느리고, 답이 길이 한도에 닿아 잘리기도 한다.
    맡기는 줄은 에이전트가 판단한 「미룸」과 「이어지는 것」이다. 결과에는 「판정」(맞다 · 다르다)과 「짚은 것」(다르면 무엇이 다른지) 칸이 있어야 하고, 「본 자료」 칸이 있으면 함께 남긴다.
고치는 것은 종합 에이전트다. 짚인 줄과, 그 줄이 바뀌면 달라지는 「정할 것」만 다시 쓰고, 나머지 줄은 이 코드가 그대로 둔다.
쓰는 것  output/nights/<밤>/review.json — 바퀴마다 코드가 짚은 것과 검토자가 짚은 것
"""
import importlib.util
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from app.utils import lab_agent as A
from app.utils import detect, meeting, nights, team

CODE, AGENT = 'app/features/check_report.py', 'reviewer'
VERDICT, FOUND, SEEN = '판정', '짚은 것', '본 자료'
SAME, DIFFERENT = '맞다', '다르다'
SETTINGS_KEYS = ('rounds',)
ROUNDS_LIMIT = 3


def add_arguments(parser):
    parser.add_argument('--no-fix', action='store_true', help='review: 확인만 하고 고쳐 쓰게 하지 않는다')


def plain(v):
    return v if isinstance(v, str) else ' '.join(f'{k}: {plain(x)}' for k, x in v.items()) if isinstance(v, dict) else ' · '.join(map(plain, v)) if isinstance(v, list) else str(v)


def lines(report):
    """보고서의 줄마다 부르는 이름과 글."""
    out = {}
    for name in ('오늘', '미룸'):
        for w in report[name]:
            out[f'{name} {w["key"]}'] = f'{w["설비"]} {w["정비"]} {w["정비 시간"]:g}시간 — ' + (f'{w["판단"]}. ' if w.get('판단') else '') + w['까닭']
    for name in ('정할 것', '이어지는 것', '확인하지 못한 것'):
        for k, v in enumerate(report[name], 1):
            out[f'{name} {k}'] = plain(v)
    return out


def facts_of(report, seen=()):
    _, taken = meeting.crew_hours()
    return {'경보': nights.alarms(), '사건': [{'incident': i['incident'], 'alarms': i['alarms']} for i in team.load_incidents()], '순서': meeting.read_json('order.json', 'order'),
            '답': meeting.read_json('answers.json', 'investigate')['answers'], '이미 등록된 요청': taken, '줄': lines(report), '검토자가 본 자료': list(seen)}


def by_code(report, seen=()):
    p = A.ROOT / CODE
    if not p.is_file():
        return None
    spec = importlib.util.spec_from_file_location('student_check', p)
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
        if not callable(getattr(module, 'check', None)):
            return None
        got = module.check(json.loads(json.dumps(report)), facts_of(report, seen))
    except A.Stop:
        raise
    except Exception as e:
        raise A.Stop(f'{CODE}가 멈췄습니다 — {type(e).__name__}: {e} ({A.where(e)})') from None
    return tidy(got, CODE)


def tidy(got, who):
    if not isinstance(got, list) or any(not isinstance(x, dict) or not x.get('무엇이') for x in got):
        raise A.Stop(f'{who}의 짚은 것이 [{{"줄": "오늘 3-1", "무엇이": "…"}}] 꼴이 아닙니다: {json.dumps(got, ensure_ascii=False)[:200]}')
    return [{'줄': str(x.get('줄', '보고서')), **{k: v for k, v in x.items() if k != '줄'}} for x in got]


def job_of(number, name, text, report):
    """줄 하나를 검토자에게 맡기는 글."""
    cards = '\n'.join(f'- 사건 {i["incident"]}: ' + ', '.join(f'{r["time"]} {r["asset"]} {r["message"].split(" — ")[0]}' for r in i['rows']) for i in team.load_incidents())
    asked = '\n'.join(f'- 사건 {a["incident"]}에게 「{a["question"]}」 → {a["answer"]}' for a in report['물은 것']) or '- 없음'
    span = detect.night_span(nights.folder())
    j = team.job(number, f'회의에 낼 보고서의 한 줄입니다. 이 줄이 원래 기록과 맞는지 확인해 주세요. 다른 줄은 다른 검토자가 봅니다.\n\n「{name}」 줄\n{text}\n\n{nights.workdays()}. '
                 f'이 밤의 값 기록은 {span[0].isoformat()}부터 {span[1].isoformat()}까지 있습니다.\n\n사건과 경보\n{cards}\n\n종합 에이전트가 되물어서 받은 답\n{asked}', f'검토 — {name}', 'review')
    j['run_name'] = f'{nights.name()}--review-{number}'
    return j


def look(args):
    """run.py가 줄마다 켜는 프로세스 하나 — 보고서의 줄 하나를 검토자에게 맡긴다(review가 부른다)."""
    number, item = int(args.targets[0]), json.loads(nights.out('review_lines.json').read_text(encoding='utf-8'))
    name, text = item['줄'][number % 100 - 1]
    return A.run_jobs([job_of(number, name, text, item['보고서'])], args)


def by_reviewer(report, turn, only=None):
    """보고서의 줄마다 검토자를 하나씩 켜 동시에 맡긴다 → 짚은 것의 목록. only = 이 줄들만(고쳐 쓴 뒤에는 고친 줄만 다시 본다)."""
    if not (A.ROOT / 'app/features' / AGENT / 'instructions.md').is_file():
        return None
    rows = [(k, v) for k, v in lines(report).items() if k.startswith(('미룸', '이어지는 것'))]
    rows = [r for r in rows if only is None or r[0] in only]
    nights.out('review_lines.json').write_text(json.dumps({'줄': rows, '보고서': report}, ensure_ascii=False), encoding='utf-8')
    if rows:
        A.say(f'{turn}바퀴 — 줄 {len(rows)}개를 검토자 {len(rows)}개에게 동시에 맡깁니다.')
    with ThreadPoolExecutor(max_workers=10) as pool:
        got = list(pool.map(lambda k: one_line(turn * 100 + k, rows[k - 1][0]), range(1, len(rows) + 1)))
    return [x for x in got if x]


def one_line(number, name):
    trace, log = A.ROOT / 'output/trace' / f'{nights.name()}--review-{number}.json', nights.out(f'log-review-{number}.txt')
    trace.unlink(missing_ok=True)
    with open(log, 'w', encoding='utf-8', newline='\n') as f:
        try:
            subprocess.run([sys.executable, '-X', 'utf8', 'run.py', 'look', str(number), '--agent', AGENT, '--no-open'], cwd=A.ROOT, stdout=f, stderr=subprocess.STDOUT, timeout=team.TIMEOUT_S,
                           env=os.environ | {'LAB_NIGHT': nights.name()})
        except subprocess.TimeoutExpired:
            pass
    got = json.loads(trace.read_text(encoding='utf-8')) if trace.is_file() else {}
    values = (got.get('result') or {}).get('values') or {}
    if (got.get('stopped') or {}).get('reason') != 'answered' or values.get(VERDICT) not in (SAME, DIFFERENT):      # 확인하지 못한 줄을 이상 없음으로 넘기지 않는다
        return {'줄': name, '무엇이': '검토자가 이 줄의 확인을 끝내지 못했다', '끝내지 못함': True}
    return None if values[VERDICT] == SAME else {'줄': name, '무엇이': plain(values.get(FOUND) or '무엇이 다른지 적지 않음'), SEEN: plain(values.get(SEEN) or '')}


def fixed(report, found, turn, args):
    """짚인 줄만 종합 에이전트에게 다시 쓰게 한다 → (고친 보고서, 글이 달라진 줄의 이름)."""
    now, names = lines(report), {x['줄'] for x in found}
    message = ('\n\n앞서 쓴 보고서\n' + '\n'.join(f'- {k}: {v}' for k, v in now.items()) + '\n\n확인하다 짚인 곳\n'
               + '\n'.join(f'- {x["줄"]}: {x["무엇이"]}' + (f' (본 자료: {x["본 자료"]})' if x.get('본 자료') else '') for x in found)
               + '\n\n짚인 줄만 고쳐 주세요. 짚은 것이 맞는지 답과 비교해 보고, 맞으면 그 줄을 다시 쓰고, 짚은 것이 틀렸으면 그 줄은 빼고 냅니다. 고친 것 때문에 「정할 것」의 줄이 달라져야 하면 그 줄도 함께 냅니다. 마지막 답은 줄 이름을 이름으로 둔 JSON 객체 하나로 냅니다. '
               '「미룸」 줄은 {"판단": "' + ' · '.join(meeting.VERDICTS) + ' 가운데 하나", "까닭": "한두 문장"}, 「이어지는 것」 줄은 {"사건": [번호], "알게 된 것": "한두 문장"}, 다른 줄은 글로 적습니다. '
               '지워야 할 줄은 null로 적습니다. JSON 앞뒤에 다른 글을 쓰지 않습니다.')
    got = meeting.ask_lead(message, f'-fix-{turn}', '짚인 줄 고쳐 쓰기', report['물은 것'], args)
    out = json.loads(json.dumps(report))
    for name, value in got.items():
        kind, _, key = name.rpartition(' ')
        if name not in now or kind == '오늘' or (name not in names and kind != '정할 것'):
            continue                                                     # 짚지 않은 줄과 코드가 옮긴 줄은 바꾸지 않는다
        if kind == '미룸':
            w = next(w for w in out['미룸'] if w['key'] == key)
            if isinstance(value, dict) and value.get('판단') in meeting.VERDICTS and value.get('까닭'):
                w |= {'판단': value['판단'], '까닭': str(value['까닭'])}
        else:
            out[kind][int(key) - 1] = value or None
    for kind in ('정할 것', '이어지는 것', '확인하지 못한 것'):
        out[kind] = [x for x in out[kind] if x]
    out['물은 것'] = list(meeting.ASKED)
    return out, {k for k, v in lines(out).items() if v not in now.values()}      # 줄을 지우면 번호가 당겨지므로 글로 견준다


def said(got):
    lost = sum(bool(x.get('끝내지 못함')) for x in got)
    return (f'{len(got) - lost}곳을 짚음' if len(got) > lost else '짚은 곳 없음' if lost else '이상 없음') + (f' · 확인을 끝내지 못한 줄 {lost}개' if lost else '')


def review(args):
    report = meeting.read_json('report.json', 'report')
    A.choose_agent(AGENT) if (A.ROOT / 'app/features' / AGENT / 'agent.json').is_file() else None
    rounds = min(ROUNDS_LIMIT, int(A.read_settings().get('rounds', 2))) if A.AGENT == AGENT else 1
    log, only, seen = [], None, list(report.get(SEEN, []))      # 앞 검토가 찾은 값으로 고쳐 쓴 줄을 「없는 숫자」로 잡지 않게 이어 준다
    for turn in range(1, rounds + 1):
        code, agent = by_code(report, seen), by_reviewer(report, turn, only)
        seen += [x[SEEN] for x in agent or [] if x.get(SEEN)]
        if code is None and agent is None:
            raise A.Stop(f'확인할 것이 아직 없습니다 — {CODE}나 app/features/{AGENT}/를 먼저 채웁니다.')
        log.append({'바퀴': turn, '검사 코드': code, '검토자': agent})
        for who, got in (('검사 코드', code), ('검토자 에이전트', agent)):
            A.say(f'{turn}바퀴 {who} — ' + ('아직 없음' if got is None else said(got)))
            for x in got or []:
                A.say(f'  {x["줄"]}: {x["무엇이"]}')
        found = [x for x in (code or []) + (agent or []) if not x.get('끝내지 못함')]
        if not found or args.no_fix or turn == rounds:
            break
        A.say('종합 에이전트가 짚인 줄만 고쳐 씁니다.')
        report, only = fixed(report, found, turn, args)
    report[SEEN] = list(dict.fromkeys(seen))
    left = (log[-1]['검사 코드'] or []) + (log[-1]['검토자'] or [])
    report['검토'] = [f'{len(log)}번 확인했고 이상이 없습니다'] if not left else [f'고치지 못하고 남은 것 — {x["줄"]}: {x["무엇이"]}' for x in left]
    nights.out('review.json').write_text(A.hide(json.dumps(log, ensure_ascii=False, indent=1)) + '\n', encoding='utf-8', newline='\n')
    if args.no_fix:
        A.say('확인만 했습니다 — 보고서는 바꾸지 않았습니다.')
    else:
        A.say(f'보고서: {meeting.keep_report(report)}')
    return 0
