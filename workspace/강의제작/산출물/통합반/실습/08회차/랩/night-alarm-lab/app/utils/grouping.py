"""경보를 사건으로 묶는 코드의 틀 — 제공 파일, 고치지 않는다. 무엇을 보고 묶을지는 app/features/group.py(코드로 바로 묶는 몫)와 app/features/grouper/(읽고 따져 보는 에이전트)가 정한다.

    python run.py group      묶어서 output/nights/<밤>/incidents.json을 쓰고, 답안지가 있으면 맞대어 groups.html에 보인다

app/features/group.py에는 make_groups(alarms, settings)가 있어야 한다.
    alarms    [{"no": 1, "asset": "HYD-02", "line": "2번 라인", "time": datetime, "pattern": "COOLER_DEGRADATION"}, …] 시각 차례
    settings  app/features/group_settings.json에 적은 것 그대로(숫자를 코드에 박지 않고 여기에 둔다)
    돌려주는 값 {"groups": [{"alarms": [1, 2], "why": "바로 묶은 까닭"}, …], "maybe": [{"groups": [0, 1], "why": "같은 사건일 수도 있는 까닭"}, …]}
        groups — 모든 경보가 꼭 한 번씩 들어간다.  maybe — groups의 차례 번호(0부터)로, 에이전트가 확인할 묶음을 가리킨다(없으면 [])
겹치는 maybe는 이 코드가 하나로 모은 뒤(네 대를 두 대씩 짝지어 표시했어도 넷을 같이 읽어 본다), 하나마다 묶음 확인 에이전트를 한 번 켠다. 묻는 글에서는 확인할 묶음을 1번부터 세어 보이고, 에이전트의 결과 칸(app/features/grouper/result_fields.json)은 이 코드가 읽으므로 이름을 그대로 쓴다.
    함께 묶을 것   그 번호의 목록 — [[1, 2, 3]]이면 셋을 한 사건으로, 빈 목록 []이면 모두 떼어 둔다
    까닭          왜 묶었는지, 왜 떼어 뒀는지 — 확인한 것 하나에 글 하나로, 한두 문장. 묶음이 여럿이어도 짝마다 나눠 적지 않는다
묶음 확인 에이전트의 도구는 app/features/grouper/tools.py에 넣어 둔 것(조사 에이전트와 같은 것)을 그대로 쓴다 — 다시 만들지 않는다. 걸음 한도는 그 옆의 agent.json이다.
답안지 app/features/incident_expected.csv — 한 줄이 사건 하나, 「경보」 열에 경보 번호를 띄어 적는다(예: 2 5).
"""
import importlib.util
import json
import re
from datetime import datetime

from app.utils import lab_agent as A
from app.utils import nights

CODE, SETTINGS, EXPECTED, AGENT = 'app/features/group.py', 'app/features/group_settings.json', 'app/features/incident_expected.csv', 'grouper'
TOGETHER, WHY = '함께 묶을 것', '까닭'


def alarms_in():
    return [{'no': int(a['alarm_id']), 'asset': a['asset'], 'line': a['line'], 'time': datetime.fromisoformat(a['time']), 'pattern': a['pattern'], 'name': a['message'].split(' — ')[0]} for a in nights.alarms()]


def call_student(alarms):
    p, s = A.ROOT / CODE, A.ROOT / SETTINGS
    if not p.is_file():
        raise A.Stop(f'{CODE}가 아직 없습니다.')
    if not s.is_file():
        near = ' · '.join(sorted(x.name for x in s.parent.glob('*.json')))
        raise A.Stop(f'{SETTINGS}{A.josa(SETTINGS, "이가")} 없습니다 — 몇 시간 안, 몇 분 안을 묶을지는 이 파일에 적습니다.' + (f' 다른 이름으로 만들었으면({near}) 이 이름으로 바꿉니다.' if near else ''))
    settings = nights.read_json(s)
    spec = importlib.util.spec_from_file_location('student_group', p)
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
        if not callable(getattr(module, 'make_groups', None)):
            raise A.Stop(f'{CODE}에 make_groups(alarms, settings)가 아직 없습니다 — 꼴은 app/utils/grouping.py 맨 위 설명에 있습니다.')
        got = module.make_groups([dict(a) for a in alarms], settings)
    except A.Stop:
        raise
    except Exception as e:
        raise A.Stop(f'{CODE}가 멈췄습니다 — {type(e).__name__}: {e} ({A.where(e)})') from None
    groups, maybe = (got.get('groups'), got.get('maybe', [])) if isinstance(got, dict) else (None, None)
    if not isinstance(groups, list) or not all(isinstance(g, dict) and isinstance(g.get('alarms'), list) for g in groups) or not isinstance(maybe, list):
        raise A.Stop(f'{CODE}의 make_groups가 돌려준 것이 {{"groups": [{{"alarms": [번호], "why": "…"}}], "maybe": […]}} 꼴이 아닙니다.')
    used, known = sorted(n for g in groups for n in g['alarms']), sorted(a['no'] for a in alarms)
    if used != known:
        raise A.Stop(f'{CODE}: 경보가 꼭 한 번씩 들어가야 합니다 — 빠진 경보 {sorted(set(known) - set(used))}, 두 번 든 경보 {sorted({n for n in used if used.count(n) > 1})}')
    if any(not isinstance(m, dict) or len(set(m.get('groups', []))) < 2 or not set(m['groups']) <= set(range(len(groups))) for m in maybe):
        raise A.Stop(f'{CODE}: maybe의 groups에는 서로 다른 묶음 번호(0 ~ {len(groups) - 1})가 둘 이상 있어야 합니다.')
    return groups, maybe


def joined(maybe):
    """같은 묶음이 든 표시끼리 하나로 모은다 — 짝지어 표시했든 한데 표시했든 에이전트가 같은 것을 같이 읽어 보게."""
    out = []
    for m in maybe:
        mine, why = set(m['groups']), [m.get('why', '')]
        for o in [o for o in out if o['groups'] & mine]:
            out.remove(o)
            mine, why = mine | o['groups'], o['why'] + why
        out.append({'groups': mine, 'why': why})
    return [{'groups': sorted(m['groups']), 'why': ' / '.join(dict.fromkeys(w for w in m['why'] if w))} for m in sorted(out, key=lambda m: min(m['groups']))]


def tried():
    """묶는 코드만 지금 밤의 경보로 돌려 본 것 → (파일, [나온 것 한 줄씩]) | None(아직 없음). run.py try가 부른다."""
    if not (A.ROOT / CODE).is_file():
        return None
    alarms = alarms_in()
    groups, maybe = call_student(alarms)
    units = {a['no']: nights.called(a['asset']) for a in alarms}
    said = lambda g: ' · '.join(dict.fromkeys(units[n] for n in groups[g]['alarms']))
    return CODE, ([f'경보 {len(alarms)}건 → 묶음 {len(groups)}개: ' + ' / '.join(f'{" ".join(map(str, g["alarms"]))}({said(k)})' for k, g in enumerate(groups))]
                  + [f'같은 사건일 수도 있음: {" · ".join(map(said, m["groups"]))} — {m["why"]}' for m in joined(maybe)])


def measured(assets):
    """그 설비들에서 밤새 잰 값의 이름 — 무엇을 재는지 알려 주지 않으면 경보 이름에 든 값만 읽고 답하기도 한다."""
    from app.ui.night_page import NAMES
    return ' · '.join(f'{NAMES[t][0]} {t}' if t in NAMES else t for t in dict.fromkeys(t for a in assets for t in nights.tags(a)))


def question(maybe, groups, by_no):
    lines = []
    for k, g in enumerate(sorted(set(maybe['groups'])), 1):          # 묻는 글마다 1번부터 — 전체 목록의 번호를 그대로 보이면 모델이 앞에서부터 다시 세어 적는다
        rows = [by_no[n] for n in groups[g]['alarms']]
        lines.append(f'묶음 {k}: ' + ', '.join(f'{r["time"].isoformat()} {r["asset"]} {r["name"]}({r["pattern"]})' for r in rows))
    rows = [by_no[n] for g in maybe['groups'] for n in groups[g]['alarms']]
    times = [r['time'] for r in rows]
    return ('같은 사건일 수도 있는 경보 묶음입니다. 서로 같은 원인으로 울렸는지 확인해 주세요.\n' + '\n'.join(lines)
            + f'\n코드가 함께 표시한 까닭: {maybe.get("why", "")}\n첫 경보 {min(times).isoformat()}, 마지막 경보 {max(times).isoformat()}'
            + f'\n이 설비들에서 밤새 잰 값: {measured(dict.fromkeys(r["asset"] for r in rows))}')


def checked(k, maybe, groups, by_no, args):
    """표시된 묶음 하나를 에이전트에게 확인시킨다 → ([[함께 묶을 묶음 번호]], 까닭, 실행 기록, 도구 오류)."""
    from app.utils import review, team
    A.choose_agent(AGENT)
    j = team.job(k + 1, question(maybe, groups, by_no), f'묶음 확인 {k + 1} — ' + ' · '.join(dict.fromkeys(nights.called(by_no[n]['asset']) for g in sorted(set(maybe['groups'])) for n in groups[g]['alarms'])), 'group')
    j['run_name'] = f'{nights.tag()}--group-{k + 1}'
    if A.run_jobs([j], args):
        raise A.Stop(f'묶음 확인 {k + 1}을 끝내지 못했습니다 — 사건 목록을 쓰지 않았습니다.')
    trace = json.loads((A.ROOT / 'output/trace' / f'{j["run_name"]}.json').read_text(encoding='utf-8'))
    result = (trace.get('result') or {}).get('values') or {}
    why = result.get(WHY, '')
    why = '\n'.join(map(review.plain, why)) if isinstance(why, list) else review.plain(why)
    sets, shown = result.get(TOGETHER), dict(enumerate(sorted(set(maybe['groups'])), 1))
    sets = [] if sets in ('없음', None) and TOGETHER in result else sets
    if isinstance(sets, list) and sets and all(isinstance(x, int) for x in sets):
        sets = [sets]
    if not isinstance(sets, list) or any(not isinstance(x, list) or not set(x) <= set(shown) for x in sets):
        raise A.Stop(f'묶음 확인 {k + 1}의 「{TOGETHER}」를 읽지 못했습니다: {json.dumps(sets, ensure_ascii=False)} — [[1, 2]]처럼 묻는 글에 보인 묶음 번호(1 ~ {len(shown)})의 목록이어야 합니다.')
    return [[shown[n] for n in x] for x in sets if len(set(x)) > 1], why, f'output/trace/{j["run_name"]}.json', team.tool_errors(trace)


def group(args):
    alarms, want = alarms_in(), expected()
    groups, maybe = call_student(alarms)
    maybe = joined(maybe)
    from app.utils import team
    if maybe:
        team.need_agent(AGENT, (TOGETHER, WHY))
    by_no = {a['no']: a for a in alarms}
    A.say(f'코드가 경보 {len(alarms)}건을 묶음 {len(groups)}개로 묶었습니다. 같은 사건일 수도 있다고 표시한 것은 {len(maybe)}곳입니다.')
    home, notes = {g: g for g in range(len(groups))}, []

    def top(g):
        while home[g] != g:
            g = home[g]
        return g
    for k, m in enumerate(maybe):
        sets, why, trace, errors = checked(k, m, groups, by_no, args)
        for s in sets:
            for g in s[1:]:
                home[top(g)] = top(s[0])
        members = sorted(set(m['groups']))
        notes.append({'groups': members, 'together': sets, 'why': why, '설비': list(dict.fromkeys(by_no[n]['asset'] for g in members for n in groups[g]['alarms'])), '실행 기록': trace} | ({'tool_errors': errors} if errors else {}))
    merged = {}
    for g in range(len(groups)):
        merged.setdefault(top(g), []).append(g)
    out = []
    for members in merged.values():
        whys = [groups[g].get('why', '') for g in members if len(groups[g]['alarms']) > 1] + [n['why'] for n in notes if len(members) > 1 and set(members) & set(n['groups'])]
        out.append({'alarms': sorted(n for g in members for n in groups[g]['alarms']), 'by': '에이전트' if len(members) > 1 else '코드', 'why': ' / '.join(w for w in whys if w)})
    out.sort(key=lambda i: i['alarms'][0])
    out = [{'incident': k} | i for k, i in enumerate(out, 1)]
    p = nights.out('incidents.json')
    p.write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    (nights.out('group_checks.json')).write_text(json.dumps(notes, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    for i in out:
        A.say(f'  사건 {i["incident"]} — 경보 {" ".join(map(str, i["alarms"]))} · {" · ".join(dict.fromkeys(by_no[n]["asset"] for n in i["alarms"]))} ({i["by"]}가 묶음)')
    for n in notes:
        A.say(f'  에이전트가 확인 — {" · ".join(map(nights.called, n["설비"]))}: ' + ('따로 둠' if not n['together'] else '함께 묶음' if len(n['together'][0]) == len(n['groups']) else '일부만 묶음') + f' · {A.short(n["why"], 160)}')
        if n.get('tool_errors'):
            A.say(f'      {team.errors_said(n["tool_errors"])}')
    A.say(f'경보 {len(alarms)}건 → 사건 {len(out)}개 — {p.relative_to(A.ROOT).as_posix()}')
    match = compare(out, want, by_no)
    from app.ui import night_page
    team.open_page('묶은 결과 화면', night_page.groups(team.load_incidents(), [n | {'함께': bool(n['together']), '까닭': n['why']} for n in notes], len(groups), match), args)
    return 0


def expected():
    """답안지 → [frozenset(경보 번호)] | None(그 밤의 답안지가 없음). LLM을 켜기 전에 읽어, 잘못 적은 줄을 다 기다린 뒤에야 알리지 않게 한다."""
    columns, rows = A.rows_of(EXPECTED)
    if rows and '경보' not in columns:
        raise A.Stop(f'{EXPECTED}에 「경보」 열이 없습니다(경보 번호를 띄어 적는 열).')
    out = []
    for no, r in rows:
        tonight, numbers = nights.same_night(r.get('밤', nights.name())), re.findall(r'\d+', r['경보'])
        if tonight is None:
            raise A.Stop(f'{EXPECTED}:{no} — 「밤」 칸의 「{r["밤"]}」{A.josa(r["밤"], "을를")} 날짜로 읽지 못했습니다. 2026-12-03처럼 적습니다.')
        if not numbers:
            raise A.Stop(f'{EXPECTED}:{no} — 「경보」 칸에 경보 번호가 없습니다. 그 사건에 든 번호를 띄어 적습니다(예: 2 5).')
        out += [frozenset(map(int, numbers))] if tonight else []
    return out or None


def compare(out, want, by_no):
    """답안지와 맞댄 것 {"사건", "같음", "어긋남"} | None(답안지가 없음). want = expected()가 읽은 것."""
    if want is None:
        A.say(f'이 밤의 답안지({EXPECTED})가 없어 맞대지 않았습니다.')
        return None
    got, numbers = [frozenset(i['alarms']) for i in out], lambda g: ' · '.join(map(str, sorted(g)))
    lost = [f'답안지에는 경보 {numbers(w)}{A.josa(max(w), "이가")} 한 사건인데, ' + (f'{numbers(w - set(by_no))}번은 이 밤의 경보 목록에 없습니다' if w - set(by_no) else f'지금 묶음은 {" / ".join(numbers(g) for g in got if g & w)}입니다') for w in want if w not in got]
    A.say(f'답안지의 사건 {len(want)}개 가운데 똑같이 묶은 것 {len(want) - len(lost)}개')
    for x in lost:
        A.say(f'  어긋남 — {x}')
    return {'사건': len(want), '같음': len(want) - len(lost), '어긋남': lost}
