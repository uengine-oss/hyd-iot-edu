"""보고서를 확인하는 코드의 틀 — 제공 파일, 고치지 않는다. 코드로 볼 것은 app/features/check_report.py가, 글을 읽고 볼 것은 검토자 에이전트(app/features/reviewer/)가 맡는다.

    python run.py review            확인하고, 짚인 곳이 있으면 종합 에이전트가 고쳐 쓰게 한 뒤 다시 확인한다(app/features/reviewer/agent.json의 rounds번까지)
    python run.py review --no-fix   확인만 하고 고치지 않는다 — 일부러 틀리게 쓴 보고서를 넣어 볼 때 쓴다

읽는 것은 output/nights/<밤>/report.json이다. 보고서의 줄은 「미룸 5-1」 · 「오늘 3-1」 · 「정할 것 1」 · 「이어지는 것 1」 · 「확인하지 못한 것 1」처럼 부른다(lines()).
app/features/check_report.py에는 check(report, facts)가 있어야 한다. 짚인 곳의 목록 [{"줄": "오늘 3-1", "무엇이": "…"}, …]을 돌려준다(없으면 []).
    report   report.json 그대로
    facts    {"경보": 그 밤 경보 목록, "사건": 사건 목록, "순서": order.json, "답": answers.json의 답 목록, "이미 등록된 요청": [{"설비", "정비", …}], "줄": {줄 이름: 그 줄의 글}}
검토자 에이전트는 자료를 읽기만 한다. 결과의 「짚은 것」 칸에 [{"줄": "미룸 5-1", "무엇이": "…", "본 자료": "…"}]을 적고, 없으면 []를 적는다. 고치는 것은 종합 에이전트다.
쓰는 것  output/nights/<밤>/review.json — 바퀴마다 코드가 짚은 것과 검토자가 짚은 것
"""
import importlib.util
import json

from app.utils import lab_agent as A
from app.utils import meeting, nights, team

CODE, AGENT, FOUND = 'app/features/check_report.py', 'reviewer', '짚은 것'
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


def facts_of(report):
    _, taken = meeting.crew_hours()
    return {'경보': nights.alarms(), '사건': [{'incident': i['incident'], 'alarms': i['alarms']} for i in team.load_incidents()], '순서': meeting.read_json('order.json', 'order'),
            '답': meeting.read_json('answers.json', 'investigate')['answers'], '이미 등록된 요청': taken, '줄': lines(report)}


def by_code(report):
    p = A.ROOT / CODE
    if not p.is_file():
        return None
    spec = importlib.util.spec_from_file_location('student_check', p)
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
        if not callable(getattr(module, 'check', None)):
            return None
        got = module.check(json.loads(json.dumps(report)), facts_of(report))
    except A.Stop:
        raise
    except Exception as e:
        raise A.Stop(f'{CODE}가 멈췄습니다 — {type(e).__name__}: {e} ({A.where(e)})') from None
    return tidy(got, CODE)


def tidy(got, who):
    if not isinstance(got, list) or any(not isinstance(x, dict) or not x.get('무엇이') for x in got):
        raise A.Stop(f'{who}의 짚은 것이 [{{"줄": "오늘 3-1", "무엇이": "…"}}] 꼴이 아닙니다: {json.dumps(got, ensure_ascii=False)[:200]}')
    return [{'줄': str(x.get('줄', '보고서')), **{k: v for k, v in x.items() if k != '줄'}} for x in got]


def by_reviewer(report, turn, args):
    if not (A.ROOT / 'app/features' / AGENT / 'instructions.md').is_file():
        return None
    A.choose_agent(AGENT)
    text = '\n'.join(f'- {k}: {v}' for k, v in lines(report).items())
    cards = '\n'.join(f'- 사건 {i["incident"]}: ' + ', '.join(f'{r["time"]} {r["asset"]} {r["message"].split(" — ")[0]}' for r in i['rows']) for i in team.load_incidents())
    asked = '\n'.join(f'- 사건 {a["incident"]}에게 「{a["question"]}」 → {a["answer"]}' for a in report['물은 것']) or '- 없음'
    j = team.job(turn, f'회의에 낼 보고서입니다. 줄마다 원래 기록과 뜻이 맞는지 확인해 주세요.\n\n보고서\n{text}\n\n사건과 경보\n{cards}\n\n되물어서 받은 답\n{asked}', f'보고서 검토 {turn}', 'review')
    j['run_name'] = f'{nights.name()}--review-{turn}'
    if A.run_jobs([j], args):
        raise A.Stop('검토자 에이전트가 끝까지 가지 못했습니다.')
    result = (json.loads((A.ROOT / 'output/trace' / f'{j["run_name"]}.json').read_text(encoding='utf-8')).get('result') or {}).get('values') or {}
    got = result.get(FOUND)
    return tidy([] if got in (None, '', '없음', {}) and FOUND in result else got, f'{AGENT} 에이전트')


def fix_message(report, found):
    return ('\n\n앞서 쓴 보고서\n' + '\n'.join(f'- {k}: {v}' for k, v in lines(report).items()) + '\n\n확인하다 짚인 곳\n'
            + '\n'.join(f'- {x["줄"]}: {x["무엇이"]}' + (f' (본 자료: {plain(x["본 자료"])})' if x.get('본 자료') else '') for x in found)
            + '\n\n짚인 줄만 고치고 나머지 줄은 그대로 두어, 보고서의 글을 처음부터 끝까지 다시 내 주세요. 짚인 것이 틀렸으면 고치지 않고 그 까닭을 「확인하지 못한 것」에 적습니다.')


def review(args):
    report = meeting.read_json('report.json', 'report')
    A.choose_agent(AGENT) if (A.ROOT / 'app/features' / AGENT / 'agent.json').is_file() else None
    rounds = min(ROUNDS_LIMIT, int(A.read_settings().get('rounds', 2))) if A.AGENT == AGENT else 1
    log = []
    for turn in range(1, rounds + 1):
        code, agent = by_code(report), by_reviewer(report, turn, args)
        if code is None and agent is None:
            raise A.Stop(f'확인할 것이 아직 없습니다 — {CODE}나 app/features/{AGENT}/를 먼저 채웁니다.')
        log.append({'바퀴': turn, '검사 코드': code, '검토자': agent})
        for who, got in (('검사 코드', code), ('검토자 에이전트', agent)):
            A.say(f'{turn}바퀴 {who} — ' + ('아직 없음' if got is None else f'{len(got)}곳을 짚음' if got else '이상 없음'))
            for x in got or []:
                A.say(f'  {x["줄"]}: {x["무엇이"]}')
        found = (code or []) + (agent or [])
        if not found or args.no_fix or turn == rounds:
            break
        A.say('종합 에이전트가 짚인 곳을 고쳐 씁니다.')
        report = meeting.write(args, fix_message(report, found), f'-fix-{turn}', report['물은 것'])
    left = (log[-1]['검사 코드'] or []) + (log[-1]['검토자'] or [])
    report['검토'] = [f'{len(log)}번 확인했고 이상이 없습니다'] if not left else [f'고치지 못하고 남은 것 — {x["줄"]}: {x["무엇이"]}' for x in left]
    nights.out('review.json').write_text(A.hide(json.dumps(log, ensure_ascii=False, indent=1)) + '\n', encoding='utf-8', newline='\n')
    if args.no_fix:
        A.say('확인만 했습니다 — 보고서는 바꾸지 않았습니다.')
    else:
        A.say(f'보고서: {meeting.keep_report(report)}')
    return 0
